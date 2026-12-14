"""Cluster compression must equal explicit pixels without splitting parents."""
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"examples/publication_figures"))
    return importlib.import_module("pixel_pft_table")


def test_compressed_statistics_equal_explicit_unequal_pixel_clusters(module):
    rng = np.random.default_rng(11)
    parents = np.repeat(np.arange(6), [2, 5, 3, 4, 7, 2])
    domains = np.where(parents < 3, "a", "b")
    cluster_labels = np.array([0, 1, 1, 0, 0, 1.])
    x = rng.normal(size=(len(parents), 4))
    z, blocks, counts, centered, scale = module.cluster_design(x, cluster_labels[parents], parents, domains)
    assignments = np.array([z, [1, 0, 1, 0, 1, 0]])
    weights = np.full(4, .25)
    actual = module.cluster_statistics(assignments, blocks, counts, centered, scale, weights)
    expected = []
    for assignment in assignments:
        labels = assignment[parents].copy()
        yc = x.copy()
        for block in np.unique(domains):
            ix = domains == block
            labels[ix] -= labels[ix].mean()
            yc[ix] -= yc[ix].mean(axis=0)
        local_scale = np.sqrt(np.sum(yc**2, axis=0)/(len(x)-2))
        t = labels @ yc/local_scale/np.sqrt(labels @ labels)
        expected.append([abs(t).max(), (t*t) @ weights])
    np.testing.assert_allclose(actual, expected, rtol=1e-12)


def test_conflicting_parent_labels_rejected(module):
    with pytest.raises(ValueError, match="conflict"):
        module.cluster_design(np.ones((4, 2)), [0, 1, 0, 1], ["a", "a", "b", "b"], ["s"]*4)


def test_parent_holdout_never_leaks_pixels(module, tmp_path):
    rows = []
    rng = np.random.default_rng(1)
    for category in module.CATEGORIES:
        for parent in range(10):
            for _ in range(2+parent % 3):
                rows.append(dict(parent=category+str(parent), domain="site", cover_category=category,
                                 x=rng.normal(), y=rng.normal()))
    f = pd.DataFrame(rows)
    result = module.identify(f, ["x", "y"], tmp_path)
    assert result["status"] == "complete"
    memberships = pd.read_csv(tmp_path/"parent_memberships.csv")
    for _, fold in memberships.groupby("fold"):
        assert set(fold.query("role == 'train'").parent).isdisjoint(fold.query("role == 'test'").parent)
    predictions = pd.read_parquet(tmp_path/"pixel_predictions.parquet")
    assert len(predictions) == len(f)
    for i, category in enumerate(module.CATEGORIES):
        test = predictions[predictions.truth.eq(i)]
        assert result["recall"][category] == pytest.approx(test.prediction.eq(i).mean())


def test_pixels_do_not_replace_minimum_parent_support(module):
    rows = []
    for category, offset in zip(module.CATEGORIES[:2], [0, 1], strict=True):
        for parent in range(2):
            for pixel in range(30):
                rows.append(dict(parent=category+str(parent), domain="site", cover_category=category,
                                 x=pixel+offset, y=pixel-offset))
    result = module.separate(pd.DataFrame(rows), ["x", "y"], np.array([500, 600]), permutations=19)
    assert result.status.eq("insufficient_parent_support").all()
    assert result.p_npc.isna().all()


def test_pixel_harmonization_matches_shared_helper_and_preserves_gaps(module):
    waves = np.array([500, 505, 510, 530, 535, 1340, 1345, 1455, 1460.])
    target = np.array([500, 502, 507, 515, 530, 532, 1340, 1342, 1457, 1500.])
    values = np.random.default_rng(7).normal(size=(4, len(waves)))
    actual = module.harmonize_complete_pixels(values, waves, target)
    expected = np.stack([module.harmonize_spectrum(waves, row, target) for row in values])
    np.testing.assert_allclose(actual, expected, atol=1e-14, equal_nan=True)
    assert np.isnan(actual[:, [3, 6, 7, 9]]).all()


def test_integer_parent_encoding_preserves_exact_grouped_splits(module):
    parents = np.repeat([f"p{i:02}" for i in range(20)], np.arange(20) % 4+2)
    codes = np.unique(parents, return_inverse=True)[1]
    labels = np.array(["A" if int(p[1:]) % 2 else "B" for p in parents])
    domains = np.array(["one" if int(p[1:]) < 10 else "two" for p in parents])
    x = np.ones((len(parents), 2))
    for d in [None, domains]:
        original = list(module._splits(x, labels, parents, 5, module.SEED, d))
        encoded = list(module._splits(x, labels, codes, 5, module.SEED, d))
        for (name_a, tr_a, te_a), (name_b, tr_b, te_b) in zip(original, encoded, strict=True):
            assert name_a == name_b
            np.testing.assert_array_equal(tr_a, tr_b)
            np.testing.assert_array_equal(te_a, te_b)


def test_print_table_labels_are_readable_and_do_not_overlap(module, monkeypatch):
    import matplotlib.pyplot as plt
    from matplotlib.text import Text
    captured = []
    monkeypatch.setattr(plt.Figure, "savefig", lambda self, *args, **kwargs: captured.append(self))
    rows = []
    for name in ["AOP full spectra", "AOP OLI-like", "Drone native", "Drone OLI-like", "Landsat HLS"]:
        for category in module.CATEGORIES:
            rows.append(dict(representation=name, category=category, pixels=110001, parents=1001,
                             supported=4, tested=4, parent_recall=.93, domain_recall=.83))
    module.draw_table(pd.DataFrame(rows))
    fig = captured[0]
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    FigureCanvasAgg(fig)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    assert min(t.get_fontsize() for t in texts) >= 11
    boxes = [t.get_window_extent(renderer) for t in texts]
    for i, box in enumerate(boxes):
        assert box.x0 >= -1 and box.x1 <= fig.bbox.width+1
        assert box.y0 >= -1 and box.y1 <= fig.bbox.height+1
        assert all(not box.overlaps(other) for other in boxes[i+1:])
