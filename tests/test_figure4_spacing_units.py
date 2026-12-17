"""Layout changes preserve plotted evidence and expose normalization units."""
import importlib
from pathlib import Path
from types import SimpleNamespace

import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnchoredOffsetbox
from matplotlib.text import Text
import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"examples/publication_figures"))
    return importlib.import_module("figure4_spacing_units")


def test_spacing_units_and_identical_curves(module):
    import page_width_pft_figure as renderer
    summaries = {}
    for i, name in enumerate(renderer.SENSORS):
        median = pd.DataFrame(.1+i*.02, index=renderer.CATEGORIES, columns=renderer.BANDS)
        if i == 2:
            median[["B6", "B7"]] = np.nan
        summaries[name] = SimpleNamespace(median=median, q25=median-.01, q75=median+.01,
            count=pd.Series([100001+i+j for j in range(5)], index=renderer.CATEGORIES))
    base = renderer.make_page_figure(summaries, pixel_pooled=True)
    revised = renderer.make_page_figure(summaries, pixel_pooled=True, section_gap_inches=.55, difference_units=True)
    try:
        assert revised.get_size_inches() == pytest.approx([7.2, 10.6])
        def gap(fig):
            canvas = fig.canvas.get_renderer()
            labels = [x for x in fig.findobj(AnchoredOffsetbox) if (x.get_gid() or "").startswith("sample-counts:A:")]
            title = next(t for t in fig.texts if t.get_text() == "Landsat")
            return (min(x.get_window_extent(canvas).y0 for x in labels)-title.get_window_extent(canvas).y1)/fig.dpi
        assert gap(revised)-gap(base) == pytest.approx(.55, abs=.001)
        for before, after in zip(base.axes, revised.axes, strict=True):
            assert before.get_position().height*base.get_figheight() == pytest.approx(after.get_position().height*revised.get_figheight())
            for a, b in zip(before.lines, after.lines, strict=True):
                np.testing.assert_allclose(a.get_ydata(), b.get_ydata(), equal_nan=True)
            for a, b in zip(before.images, after.images, strict=True):
                np.testing.assert_allclose(a.get_array(), b.get_array(), equal_nan=True)
        assert "unitless normalized reflectance ×10,000" in revised.axes[-1].get_xlabel()
        canvas = revised.canvas.get_renderer()
        for item in revised.findobj(Text):
            if item.get_visible() and item.get_text().strip():
                assert item.get_fontsize() >= 11
                box = item.get_window_extent(canvas)
                assert box.x0 >= -1 and box.x1 <= revised.bbox.width+1
                assert box.y0 >= -1 and box.y1 <= revised.bbox.height+1
    finally:
        plt.close(base)
        plt.close(revised)


def test_nir_is_normalized_per_pixel_not_physical_percent(module):
    frame = pd.DataFrame(dict(category=["test", "test"], B1=[.1, 1.], B2=[.1, 1.],
                              B3=[.1, 1.], B4=[.1, 1.], B5=[.5, .5]))
    result = module.nir_diagnostics(frame).iloc[0]
    assert result.physical_nir_median == .5
    assert result.normalized_nir_median == pytest.approx((.5/.9+.5/4.5)/2)
    assert result.normalized_nir_median != pytest.approx(.5/frame[[f"B{i}" for i in range(1,6)]].sum(axis=1).median())


def test_wavelength_labels_and_unit_interval_preserve_data(module):
    import page_width_pft_figure as renderer
    summary = {}
    for name in renderer.SENSORS:
        median = pd.DataFrame(.25, index=renderer.CATEGORIES, columns=renderer.BANDS)
        summary[name] = SimpleNamespace(median=median, q25=median-.01, q75=median+.01,
            count=pd.Series(123456, index=renderer.CATEGORIES))
    fig = renderer.make_page_figure(summary, pixel_pooled=True, section_gap_inches=.55,
                                    difference_units=True, wavelength_labels=True, row_xlabels=True)
    try:
        spectra = [ax for ax in fig.axes if len(ax.lines)>=3 and not ax.images]
        assert len(spectra)==8
        for ax in spectra:
            assert ax.get_ylim()==(0,1)
            assert all(t.get_text() in ["443","482","561","655","865","1609","2201"] for t in ax.get_xticklabels())
            for line in ax.lines:
                np.testing.assert_allclose(line.get_ydata(), .25)
        assert "10,000" not in fig.axes[-1].get_xlabel()
        assert "unitless normalized reflectance" in fig.axes[-1].get_xlabel()
        labels = [t for t in fig.texts if t.get_text()=="Wavelength (nm)"]
        assert len(labels)==2
        renderer_=fig.canvas.get_renderer()
        for axes_group, label, legend in [(spectra[:5],labels[0],fig.legends[0]),(spectra[5:],labels[1],fig.legends[1])]:
            assert label.get_window_extent(renderer_).y0 > legend.get_window_extent(renderer_).y1
            assert label.get_window_extent(renderer_).y1 < min(t.get_window_extent(renderer_).y0 for ax in axes_group for t in ax.get_xticklabels())
        for axes_group, legend in [(spectra[:5], fig.legends[0]), (spectra[5:], fig.legends[1])]:
            for ax in axes_group:
                assert min(t.get_window_extent(renderer_).y0 for t in ax.get_xticklabels()) > legend.get_window_extent(renderer_).y1
        for t in fig.findobj(Text):
            if t.get_visible() and t.get_text().strip():
                b=t.get_window_extent(renderer_)
                assert t.get_fontsize()>=11
                assert b.x0>=-1 and b.x1<=fig.bbox.width+1
                assert b.y0>=-1 and b.y1<=fig.bbox.height+1
    finally:
        plt.close(fig)
