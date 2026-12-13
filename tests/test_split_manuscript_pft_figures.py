"""Readable recall labels preserve the distinct frozen validation units."""

import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def split(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "examples/publication_figures")
    )
    return importlib.import_module("split_manuscript_pft_figures")


def test_recall_percentages_have_separate_polygon_and_domain_columns(split):
    frame = pd.DataFrame(
        dict(
            category=split.CATEGORIES,
            supported_pairs=[3] * 5,
            tested_pairs=[4] * 5,
            unseen_polygon_recall=[0.8] * 5,
            held_out_domain_recall=[0.6] * 5,
        )
    ).set_index("category")
    header, rows = split.table_rows(frame)
    assert (
        header[2] == "New polygons\ncorrect (%)"
        and header[3] == "New sites\ncorrect (%)"
    )
    assert rows[0][1:] == ["3 of 4", "80%", "60%"]
    drone_header, _ = split.table_rows(frame, drone=True)
    assert drone_header[3] == "New flights\ncorrect (%)"
    assert all("/" not in cell for row in rows for cell in row)


def hls_fixture(split):
    return pd.DataFrame(
        dict(
            researcher_category=split.CATEGORIES,
            supported_pairs=[4] * 5,
            tested_pairs=[4] * 5,
            reference_status=["provisional"] * 5,
            identifiability_status=["available"] * 5,
            held_patches=[10] * 5,
            supported_test_patches=[10] * 5,
            correct_supported_patches=[9] * 5,
            held_patch_recall=[0.9] * 5,
        )
    )


def test_real_landsat_keeps_patch_recall_and_unavailable_region_score(split):
    frame = split.validate_hls(hls_fixture(split))
    header, rows = split.table_rows(frame, real_landsat=True)
    assert (
        header[2] == "New patches\ncorrect (%)"
        and header[3] == "New regions\ncorrect (%)"
    )
    assert rows[0][2:] == ["90% (9 of 10)", "Not available"]
    bad = hls_fixture(split)
    bad.loc[0, "supported_test_patches"] = 9
    with pytest.raises(ValueError, match="Unsupported"):
        split.validate_hls(bad)
    bad = hls_fixture(split)
    bad.loc[0, "held_patch_recall"] = 0.99
    with pytest.raises(ValueError, match="counts"):
        split.validate_hls(bad)


def test_plot_summary_reader_preserves_unavailable_swir(tmp_path, split):
    rows = []
    for category in split.CATEGORIES:
        for i, band in enumerate(split.BANDS):
            value = 0.1 * i if i < 5 else np.nan
            rows.append(
                dict(
                    sensor="Drone OLI-like",
                    category=category,
                    band=band,
                    n=12,
                    median=value,
                    q25=value - 0.01,
                    q75=value + 0.01,
                )
            )
    path = tmp_path / "summary.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    item = split.summary_from_csv(path)["Drone OLI-like"]
    assert item.count.eq(12).all() and item.median.iloc[:, 5:].isna().all().all()
    assert item.median.iloc[0, 4] == 0.4


def test_standard_axes_unscaled_gaps_and_shared_blue_heatmaps(
    tmp_path, split, monkeypatch
):
    from types import SimpleNamespace
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure
    import manuscript_pft_panel as panel

    summaries = {}
    for i, name in enumerate(panel.SENSORS):
        median = pd.DataFrame(
            0.1 + i * 0.05, index=panel.CATEGORIES, columns=panel.BANDS
        )
        if i == 2:
            median.loc[:, ["B6", "B7"]] = np.nan
        summaries[name] = SimpleNamespace(
            median=median,
            q25=median - 0.01,
            q75=median + 0.01,
            count=pd.Series(12, index=panel.CATEGORIES),
        )
    gaps = panel.sensor_gaps(summaries)
    np.testing.assert_allclose(gaps[:, 0, :5], 0.1)
    assert np.isnan(gaps[:, :2, 5:]).all()
    monkeypatch.setattr(Figure, "savefig", lambda *args, **kwargs: None)
    close = plt.close
    monkeypatch.setattr(plt, "close", lambda *args: None)
    panel.draw(summaries, {}, tmp_path, plots_only=True)
    fig = plt.gcf()
    spectral_axes = [ax for ax in fig.axes if len(ax.lines) >= 3]
    assert len(spectral_axes) == 8
    assert all(line.get_linewidth() == 0.8 for ax in spectral_axes for line in ax.lines)
    assert {line.get_marker() for ax in spectral_axes for line in ax.lines} == {"o"}
    assert {line.get_linestyle() for ax in spectral_axes for line in ax.lines} == {"-"}
    assert all(
        any(t.get_text() == "n = 12 / 12 / 12 / 12 / 12" for t in ax.texts)
        for ax in spectral_axes[5:]
    )
    assert all(
        ax.title.get_fontsize() == 11 and ax.title.get_fontweight() == "normal"
        for ax in spectral_axes[5:]
    )
    category_titles = [t for t in fig.texts if t.get_text() in panel.CATEGORIES]
    assert len(category_titles) == 5
    assert all(
        t.get_fontsize() == 11 and t.get_fontweight() == "normal"
        for t in category_titles
    )
    assert all(ax.get_ylim() == (0.0, 10000.0) for ax in spectral_axes)
    images = [ax.images[0] for ax in fig.axes if ax.images]
    assert "Normalized" in spectral_axes[0].get_ylabel()
    np.testing.assert_allclose(images[0].get_array()[0, :5], 1000.0)
    assert len(images) == 8
    assert all(im.norm is images[0].norm for im in images)
    for ax in [ax for ax in fig.axes if ax.images]:
        cells = ax.xaxis.get_minor_ticks() + ax.yaxis.get_minor_ticks()
        assert cells
        assert all(
            t.gridline.get_visible()
            and t.gridline.get_color() == "white"
            and t.gridline.get_linewidth() == 0.4
            for t in cells
        )
    assert len(fig.legends) == 2
    assert all(
        t.get_fontsize() == 13 for legend in fig.legends for t in legend.get_texts()
    )

    assert {im.cmap.name for im in images} == {"sensor_gap"}
    assert len(fig.axes) == 17  # Eight spectra, eight heatmaps, one colorbar.
    assert len({(im.norm.vmin, im.norm.vmax) for im in images}) == 1
    assert set(panel.SENSORS.values()).isdisjoint(panel.COLORS.values())
    assert len(set([*panel.SENSORS.values(), *panel.COLORS.values()])) == 8
    assert spectral_axes[5].get_title() == "Landsat\n(HLS L30 NBAR)"
    assert "NEON AOP Landsat-like" in spectral_axes[6].get_title()
    assert "MicaSense drone Landsat-like" in spectral_axes[7].get_title()
    assert all("(OLI translation)" in ax.get_title() for ax in spectral_axes[6:])
    assert not any(
        "Pairwise gap:" in t.get_text() or "Heatmaps:" in t.get_text()
        for t in fig.texts
    )
    np.testing.assert_allclose(spectral_axes[0].lines[0].get_ydata(), 1000.0)
    close(fig)
