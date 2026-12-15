"""Pixel pooling must not silently give polygons equal weight."""
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"examples/publication_figures"))
    return importlib.import_module("pixel_pooled_figure4")


def test_all_pixels_contribute_with_unequal_polygon_sizes(module):
    rows = []
    for category in module.CATEGORIES:
        for polygon, values in [("large", [.1, .1, .1]), ("small", [.8])]:
            for value in values:
                rows.append(dict(cover_category=category, GlobalID=polygon,
                                 B1=value, B2=(1-value)/4, B3=(1-value)/4,
                                 B4=(1-value)/4, B5=(1-value)/4))
    item, support = module.pixel_summary(pd.DataFrame(rows))
    assert item.count.eq(4).all()
    assert np.allclose(item.median.B1, .1)
    assert not np.isclose(item.median.B1.iloc[0], (.1+.8)/2)
    assert support.plotted_pixels.eq(4).all()


def test_normalize_each_pixel_before_category_summary(module):
    rows = []
    for category in module.CATEGORIES:
        rows.extend([dict(cover_category=category, B1=1., B2=1., B3=1., B4=1., B5=1.),
                     dict(cover_category=category, B1=90., B2=2.5, B3=2.5, B4=2.5, B5=2.5)])
    item, _ = module.pixel_summary(pd.DataFrame(rows))
    assert np.allclose(item.median.B1, .55)
    assert not np.isclose(item.median.B1.iloc[0], 45.5/52.5)


def test_reject_polygon_source_hash_substitution(module, tmp_path):
    p = tmp_path/"median.parquet"
    pd.DataFrame({"cover_category": ["Evergreen"]}).to_parquet(p)
    with pytest.raises(ValueError, match="established cohort"):
        module.drone_pixels(p, {"source_sha256": "wrong"})


def test_large_pixel_counts_have_readable_nonoverlapping_labels(module):
    from types import SimpleNamespace
    import matplotlib.pyplot as plt
    from matplotlib.offsetbox import AnchoredOffsetbox
    from matplotlib.text import Text
    import page_width_pft_figure as renderer

    summaries = {}
    for i, sensor in enumerate(renderer.SENSORS):
        median = pd.DataFrame(.15, index=module.CATEGORIES, columns=module.BANDS)
        if i == 2:
            median[["B6", "B7"]] = np.nan
        summaries[sensor] = SimpleNamespace(median=median, q25=median-.02, q75=median+.02,
            count=pd.Series([100001+i*1000+j for j in range(5)], index=module.CATEGORIES))
    fig = renderer.make_page_figure(summaries, pixel_pooled=True)
    try:
        canvas = fig.canvas.get_renderer()
        labels = [x for x in fig.findobj(AnchoredOffsetbox)
                  if (x.get_gid() or "").startswith("sample-counts:")]
        assert len(labels) == 15
        boxes = [x.get_window_extent(canvas) for x in labels]
        for i, box in enumerate(boxes):
            assert all(not box.overlaps(other) for other in boxes[i+1:])
        texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
        assert min(t.get_fontsize() for t in texts) >= 11
        assert sum(t.get_text() == "n: pixels (see A)" for t in texts) == 3
        for t in texts:
            box = t.get_window_extent(canvas)
            assert box.x0 >= -1 and box.x1 <= fig.bbox.width+1
            assert box.y0 >= -1 and box.y1 <= fig.bbox.height+1
    finally:
        plt.close(fig)


def test_digest_matches_sha256_on_python310(module, tmp_path, monkeypatch):
    import hashlib

    monkeypatch.delattr(hashlib, "file_digest", raising=False)
    source = tmp_path / "source.bin"
    source.write_bytes(b"pixel source")
    assert module.digest(source) == hashlib.sha256(b"pixel source").hexdigest()
