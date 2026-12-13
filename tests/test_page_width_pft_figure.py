"""Printed figure text remains >=11 points at the confirmed 7.2-inch width."""

import importlib
from pathlib import Path
from types import SimpleNamespace

import matplotlib.pyplot as plt
from matplotlib.text import Text
import numpy as np
import pandas as pd


def test_page_width_fonts_and_text_bounds(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "examples/publication_figures")
    )
    module = importlib.import_module("page_width_pft_figure")
    summary = {}
    for i, name in enumerate(module.SENSORS):
        median = pd.DataFrame(
            0.1 + i * 0.02, index=module.CATEGORIES, columns=module.BANDS
        )
        if i == 2:
            median.loc[:, ["B6", "B7"]] = np.nan
        summary[name] = SimpleNamespace(
            median=median,
            q25=median - 0.01,
            q75=median + 0.01,
            count=pd.Series([165, 1363, 592, 743, 418], index=module.CATEGORIES),
        )
    fig = module.make_page_figure(summary)
    try:
        assert fig.get_size_inches()[0] == 7.2
        texts = [
            t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()
        ]
        assert texts and min(t.get_fontsize() for t in texts) >= 11
        assert any(t.get_text() == "Sample size n: Landsat pixels; AOP and drone polygons."
                   for t in texts)
        assert sum(t.get_text() == "polygons" for t in texts) == 2
        assert sum(t.get_text() == "pixels" for t in texts) == 1
        assert not any(
            t.get_text().startswith("Absolute difference between medians")
            for t in texts
        )
        renderer = fig.canvas.get_renderer()
        outside = []
        for text in texts:
            box = text.get_window_extent(renderer)
            if (
                box.x0 < -1
                or box.y0 < -1
                or box.x1 > fig.bbox.width + 1
                or box.y1 > fig.bbox.height + 1
            ):
                outside.append(text.get_text())
        assert outside == []
        spectra = [ax for ax in fig.axes if len(ax.lines) >= 3 and not ax.images]
        assert len(spectra) == 8 and all(ax.get_ylim() == (0, 10000) for ax in spectra)
        for ax in spectra:
            levels = [line.get_zorder() for line in ax.lines]
            assert all(a > b for a, b in zip(levels, levels[1:]))
            assert max(fill.get_zorder() for fill in ax.collections) < min(levels)
        assert [line.get_color() for line in spectra[5].lines] == list(
            module.COLORS.values()
        )
        assert spectra[5].lines[-1].get_color() == "#000000"
        images = [ax.images[0] for ax in fig.axes if ax.images]
        assert len(images) == 8 and all(im.norm is images[0].norm for im in images)
        assert len(fig.axes) == 17
        assert all(
            np.array_equal(ax.get_yticks(), np.arange(0, 10001, 1000)) for ax in spectra
        )
        assert all(spectra[i].get_ylabel() for i in [0, 5])
        assert all(spectra[i].yaxis.label.get_fontweight() == "normal" for i in [0, 5])
        bar_box = fig.axes[-1].get_position()
        assert np.isclose(bar_box.x0 + bar_box.width / 2, 0.5)
        sensor_colors = list(module.SENSORS.values())
        assert [line.get_color() for line in images[0].axes.lines] == [
            sensor_colors[i] for pair in [(0, 2), (1, 2), (0, 1)] for i in pair
        ]
        from itertools import combinations

        expected = [
            module.COLORS[name]
            for pair in combinations(module.CATEGORIES, 2)
            for name in pair
        ]
        assert [line.get_color() for line in images[5].axes.lines] == expected
        # Row legends follow their plots, then counts, then heatmaps in physical layout.
        assert fig.legends[0].get_bbox_to_anchor().y0 < spectra[0].bbox.y0
        assert fig.legends[1].get_bbox_to_anchor().y0 < spectra[5].bbox.y0
        from matplotlib.offsetbox import AnchoredOffsetbox

        count_labels = [
            a
            for a in fig.findobj(AnchoredOffsetbox)
            if (a.get_gid() or "").startswith("sample-counts:")
        ]
        assert len(count_labels) == 8
        for group, heat, legend in [
            (count_labels[:5], images[0], fig.legends[0]),
            (count_labels[5:], images[5], fig.legends[1]),
        ]:
            for label in group:
                box = label.get_window_extent(renderer)
                assert box.y1 < heat.axes.bbox.y0
                assert heat.axes.bbox.y1 < legend.get_window_extent(renderer).y0
        for group in count_labels:
            texts = [
                t
                for t in group.findobj(Text)
                if t.get_text() and t.get_text()[0].isdigit()
            ]
            colors = (
                list(module.SENSORS.values())
                if ":A:" in group.get_gid()
                else list(module.COLORS.values())
            )
            assert [t.get_color() for t in texts] == colors
            assert all("\n" not in t.get_text() for t in texts)
            baselines = [t.get_window_extent(renderer).y0 for t in texts]
            assert max(baselines) - min(baselines) < 1

    finally:
        plt.close(fig)
