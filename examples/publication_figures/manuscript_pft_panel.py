"""Three-row manuscript figure: sensors by PFT, PFTs by sensor, four S/I tables."""

from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
from matplotlib.transforms import Bbox
import numpy as np
import pandas as pd

from landsat_pft_panel import (
    BANDS,
    CATEGORIES,
    LABEL,
    PALETTE,
    band_columns,
    summarize_spectra,
    tint,
)
from manuscript_pft_evidence import OUTPUT, ROOT, SOURCES, prepare
from spectralbridge.drone_campaign_inputs import file_sha256

SENSORS = {
    "HLS L30 NBAR": "#3366CC",
    "AOP OLI-like": "#990099",
    "Drone OLI-like": "#0099C6",
}
COLORS = dict(
    zip(
        CATEGORIES, ["#E69F00", "#0072B2", "#56B4E9", "#CC79A7", "#000000"], strict=True
    )
)
# Sensors retain G10 colors; PFTs use an Okabe-Ito subset without red/green.
# https://plotly.com/python/discrete-color/ ; https://jfly.uni-koeln.de/color/
PRODUCT_LABELS = {
    "HLS L30 NBAR": "Landsat\n(HLS L30 NBAR)",
    "AOP OLI-like": "NEON AOP Landsat-like\n(OLI translation)",
    "Drone OLI-like": "MicaSense drone Landsat-like\n(OLI translation)",
}
TITLE_SIZE = 11
LINE_WIDTH = 0.8
SENSOR_MARKERS = dict.fromkeys(SENSORS, "o")
PFT_MARKERS = dict.fromkeys(CATEGORIES, "o")
PFT_LINESTYLES = dict.fromkeys(CATEGORIES, "-")
DISPLAY_SCALE = 10_000.0

REPRESENTATIONS = ["AOP full spectra", "AOP OLI-like", "Drone", "Drone OLI-like"]


def load_plot_inputs():
    old = (
        ROOT
        / "publication/figure_4_plant_functional_types/data/spectral_observations_by_footprint.csv"
    )
    hls = (
        pd.read_csv(old)
        .query("sensor == 'HLS L30 NBAR'")
        .rename(columns={"category": LABEL})
    )
    if hls.empty or hls.footprint_id.duplicated().any():
        raise ValueError("Require the current distinct HLS reference cells")
    spectra = {"HLS L30 NBAR": hls}
    for name in ["AOP OLI-like", "Drone OLI-like"]:
        frame, columns, _ = prepare(SOURCES[name], aop=name.startswith("AOP"))
        expected = [443.0, 482.0, 561.0, 655.0, 865.0]
        if name.startswith("AOP"):
            expected += [1609.0, 2201.0]
        waves = [float(c.split("_wl")[1][:-2]) for c in columns]
        if waves != expected:
            raise ValueError("Unexpected OLI-like wavelength support")
        spectra[name] = band_columns(frame, columns)
    return spectra, old


def category_gaps(item):
    """Ten within-sensor PFT median differences, with missing bands retained."""
    return np.stack(
        [
            (item.median.loc[a, BANDS] - item.median.loc[b, BANDS])
            .abs()
            .to_numpy(float)
            for a, b in combinations(CATEGORIES, 2)
        ]
    )


def sensor_gaps(summary):
    """Between-product differences in the same normalized units as the curves."""
    spectra = list(summary.values())
    return np.stack(
        [
            (spectra[i].median - spectra[j].median).abs().to_numpy(float)
            for i, j in [(0, 2), (1, 2), (0, 1)]
        ],
        axis=1,
    )


def style_heatmap_cells(ax, rows):
    """Identical thin white dividers for both descriptive heatmap rows."""
    ax.set_xticks(np.arange(len(BANDS) + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(rows + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=0.4)
    ax.tick_params(which="both", length=0)


def draw(summary, tables, output, *, plots_only=False):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Serif",
            "font.size": 10,
            "pdf.fonttype": 42,
            "text.color": PALETTE["ink"],
            "axes.labelcolor": PALETTE["ink"],
        }
    )
    fig = plt.figure(figsize=(16, 16), facecolor="white")
    row_b_shift = 0.060 if plots_only else 0.0

    def box(x, y, w, h, color):
        fig.add_artist(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.002,rounding_size=0.004",
                transform=fig.transFigure,
                linewidth=0,
                facecolor=color,
                zorder=0,
            )
        )

    def section(y, letter, title):
        if plots_only:
            fig.text(
                0.045,
                0.885 if letter == "A" else 0.514 + row_b_shift,
                letter,
                va="center",
                fontsize=12,
                color=PALETTE["muted"],
            )
            return
        box(0.035, y, 0.93, 0.031, PALETTE["section"])
        box(0.035, y, 0.032, 0.031, PALETTE["navy"])
        fig.text(
            0.051,
            y + 0.0155,
            letter,
            ha="center",
            va="center",
            color="white",
            weight="bold",
            fontsize=16,
        )
        fig.text(0.080, y + 0.0155, title, va="center", weight="bold", fontsize=15)

    def style(ax, first):
        ax.set(xlim=(-0.5, 6.5), ylim=(0, DISPLAY_SCALE))
        ax.set_yticks(np.linspace(0, DISPLAY_SCALE, 6))
        ax.set_xticks(range(7), BANDS, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(PALETTE["axis"])
        ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        ax.tick_params(labelleft=first, labelsize=9)
        if first:
            ax.set_ylabel("Normalized reflectance (×10,000)", fontsize=10)

    def curve(ax, item, category, color, *, marker="o", linestyle="-"):
        x = np.arange(7)
        ax.fill_between(
            x,
            item.q25.loc[category].to_numpy(float) * DISPLAY_SCALE,
            item.q75.loc[category].to_numpy(float) * DISPLAY_SCALE,
            color=color,
            alpha=0.15,
            lw=0,
        )
        ax.plot(
            x,
            item.median.loc[category] * DISPLAY_SCALE,
            color=color,
            marker=marker,
            linestyle=linestyle,
            ms=3.5,
            lw=LINE_WIDTH,
        )

    if not plots_only:
        fig.text(
            0.04,
            0.965,
            "Figure 4. Plant functional types across sensors and spectral representations",
            weight="bold",
            fontsize=19,
        )
    section(0.913, "A", "Sensors within each PFT: Landsat-mode spectral shape")
    handles = [
        Line2D(
            [],
            [],
            color=color,
            marker=SENSOR_MARKERS[name],
            lw=LINE_WIDTH,
            ms=3.5,
            label=name,
        )
        for name, color in SENSORS.items()
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(0.5, 0.885),
        ncol=3,
        frameon=False,
        fontsize=13,
    )
    gap = sensor_gaps(summary) * DISPLAY_SCALE
    cmap = LinearSegmentedColormap.from_list(
        "sensor_gap", ["#F1F6FB", "#91B6D0", "#24476B"]
    ).with_extremes(bad="black")
    within = {
        name: category_gaps(item) * DISPLAY_SCALE for name, item in summary.items()
    }
    maximum_gap = max(np.nanmax(gap), *(np.nanmax(x) for x in within.values()))
    step = 0.05 * DISPLAY_SCALE
    norm = Normalize(0, max(step, step * np.ceil(maximum_gap / step)))
    grid = fig.add_gridspec(
        1, 5, left=0.108, right=0.962, top=0.811, bottom=0.660, wspace=0.16
    )
    for i, category in enumerate(CATEGORIES):
        ax = fig.add_subplot(grid[0, i])
        pos = ax.get_position()
        if not plots_only:
            box(pos.x0, 0.839, pos.width, 0.027, PALETTE["navy"])
        fig.text(
            pos.x0 + pos.width / 2,
            0.8525,
            category,
            ha="center",
            va="center",
            color=PALETTE["ink"] if plots_only else "white",
            fontsize=TITLE_SIZE,
            weight="normal",
        )
        counts = " / ".join(f"{s.count[category]:,}" for s in summary.values())
        fig.text(
            pos.x0 + pos.width / 2,
            0.824,
            "n = " + counts,
            ha="center",
            fontsize=8.5,
            style="italic",
        )
        for sensor, color in SENSORS.items():
            curve(ax, summary[sensor], category, color, marker=SENSOR_MARKERS[sensor])
        style(ax, i == 0)
        strip = fig.add_axes([pos.x0, 0.598, pos.width, 0.039])
        strip.imshow(gap[i], aspect="auto", cmap=cmap, norm=norm, interpolation="none")
        strip.set_xticks([])
        strip.set_yticks(
            range(3),
            ["HLS–drone", "AOP–drone", "HLS–AOP"] if i == 0 else [""] * 3,
            fontsize=8,
        )
        style_heatmap_cells(strip, 3)
        strip.spines[:].set_visible(False)
    section(0.519, "B", "PFTs within each sensor: the same normalized spectra")
    handles = [
        Line2D(
            [],
            [],
            color=c,
            marker=PFT_MARKERS[name],
            linestyle=PFT_LINESTYLES[name],
            ms=3.5,
            lw=LINE_WIDTH,
            label=name,
        )
        for name, c in COLORS.items()
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(0.52, 0.514 + row_b_shift),
        ncol=5,
        frameon=False,
        fontsize=13,
    )
    grid = fig.add_gridspec(
        1,
        3,
        left=0.108,
        right=0.962,
        top=0.449 + row_b_shift,
        bottom=0.340 + row_b_shift,
        wspace=0.18,
    )
    for i, (name, item) in enumerate(summary.items()):
        ax = fig.add_subplot(grid[0, i])
        for category, color in COLORS.items():
            curve(
                ax,
                item,
                category,
                color,
                marker=PFT_MARKERS[category],
                linestyle=PFT_LINESTYLES[category],
            )
        ax.set_title(PRODUCT_LABELS[name], fontsize=TITLE_SIZE, weight="normal", pad=22)
        counts = " / ".join(f"{item.count[category]:,}" for category in CATEGORIES)
        ax.text(
            0.5,
            1.015,
            "n = " + counts,
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=8.5,
            style="italic",
        )
        style(ax, i == 0)
        position = ax.get_position()
        heat = fig.add_axes([position.x0, 0.228 + row_b_shift, position.width, 0.082])
        pft_hm = heat.imshow(
            within[name], aspect="auto", cmap=cmap, norm=norm, interpolation="none"
        )
        short = {
            "Deciduous": "Decid.",
            "Evergreen": "Evergr.",
            "Herbaceous": "Herb.",
            "Woody shrub": "Shrub",
            "Non-vegetated & dead": "Nonveg.",
        }
        labels = [short[a] + "–" + short[b] for a, b in combinations(CATEGORIES, 2)]
        heat.set_yticks(range(10), labels if i == 0 else [""] * 10, fontsize=7.5)
        heat.set_xticks([])
        style_heatmap_cells(heat, 10)
        heat.tick_params(which="both", pad=3)
        heat.spines[:].set_visible(False)
    pft_bar = fig.colorbar(
        pft_hm,
        cax=fig.add_axes([0.765, 0.209 + row_b_shift, 0.195, 0.009]),
        orientation="horizontal",
    )
    pft_bar.set_ticks([0, norm.vmax / 2, norm.vmax])
    pft_bar.ax.tick_params(labelsize=8, length=2)
    pft_bar.outline.set_visible(False)
    if plots_only:
        for suffix in ["pdf", "png", "svg"]:
            fig.savefig(
                output / f"figure_4_pft_spectra.{suffix}",
                dpi=240,
                bbox_inches=Bbox.from_bounds(
                    0, 3.00 + 16 * row_b_shift, 16, 11.65 - 16 * row_b_shift
                ),
            )
        plt.close(fig)
        return
    section(
        0.175,
        "C",
        "Separability (S) and held-out identifiability (I): four spectral representations",
    )
    tax = fig.add_axes([0.035, 0.041, 0.93, 0.122])
    tax.axis("off")
    widths = [0.20] + [0.09, 0.11] * 4
    edges = np.r_[0, np.cumsum(widths)]
    for i, (name, color) in enumerate(
        zip(REPRESENTATIONS, ["#263e56", "#237d83", "#8160a0", "#b56a4c"], strict=True)
    ):
        start = 1 + 2 * i
        left, right = edges[start], edges[start + 2]
        tax.add_patch(
            FancyBboxPatch(
                (left, 0.85),
                right - left,
                0.15,
                boxstyle="round,pad=0",
                facecolor=tint(color, 0.18),
                lw=0,
            )
        )
        tax.text(
            (left + right) / 2,
            0.925,
            name,
            ha="center",
            va="center",
            weight="bold",
            fontsize=11,
            color=color,
        )
    rows = []
    for category in CATEGORIES:
        row = [category]
        for name in REPRESENTATIONS:
            r = tables[name].set_index("category").loc[category]
            row += [
                f"{int(r.supported_pairs)}/{int(r.tested_pairs)}",
                f"{r.unseen_polygon_recall:.0%} / {r.held_out_domain_recall:.0%}",
            ]
        rows.append(row)
    table = tax.table(
        cellText=rows,
        colLabels=["Researcher category"] + ["S", "I"] * 4,
        colWidths=widths,
        bbox=[0, 0, 1, 0.84],
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("white")
        cell.set_facecolor(
            PALETTE["section"] if r == 0 else ("#f1f4f5" if r % 2 else "#f8f9fa")
        )
        if c == 0:
            cell.set_text_props(ha="left", weight="bold")
        if r == 0:
            cell.set_text_props(weight="bold")
    fig.text(
        0.04,
        0.024,
        "S: Holm-supported / tested category pairs. I: unseen-polygon / held-domain recall (AOP: site; drone: flight).",
        fontsize=10,
    )
    fig.text(
        0.04,
        0.010,
        "Distinct observational cohorts; rates are not controlled sensor comparisons. Full methods, sample counts and QA limits accompany this figure.",
        fontsize=9,
        color=PALETTE["muted"],
    )
    for suffix in ["pdf", "png", "svg"]:
        fig.savefig(output / f"figure_4_pft_three_rows.{suffix}", dpi=240)
    plt.close(fig)


def run(output=OUTPUT):
    spectra, source = load_plot_inputs()
    summary = summarize_spectra(spectra, CATEGORIES)
    tables = {
        name: pd.read_csv(
            output
            / "evidence"
            / name.lower().replace(" ", "_").replace("-", "_")
            / "class_summary.csv"
        )
        for name in REPRESENTATIONS
    }
    output.mkdir(exist_ok=True, parents=True)
    draw(summary, tables, output)
    rows = []
    for sensor, s in summary.items():
        for category in CATEGORIES:
            for band in BANDS:
                rows.append(
                    dict(
                        sensor=sensor,
                        category=category,
                        band=band,
                        n=int(s.count[category]),
                        median=s.median.loc[category, band],
                        q25=s.q25.loc[category, band],
                        q75=s.q75.loc[category, band],
                    )
                )
    pd.DataFrame(rows).to_csv(output / "plot_summaries.csv", index=False)
    contrasts = []
    for sensor, item in summary.items():
        gaps = category_gaps(item)
        for i, (a, b) in enumerate(combinations(CATEGORIES, 2)):
            for j, band in enumerate(BANDS):
                contrasts.append(
                    dict(sensor=sensor, a=a, b=b, band=band, gap=gaps[i, j])
                )
    pd.DataFrame(contrasts).to_csv(
        output / "within_sensor_pft_contrasts.csv", index=False
    )

    pd.concat([t.assign(representation=n) for n, t in tables.items()]).to_csv(
        output / "four_representation_table.csv", index=False
    )
    manifest = dict(
        hls_plot_source=str(source),
        hls_plot_source_sha256=file_sha256(source),
        builder_sha256=file_sha256(Path(__file__)),
        counts={
            n: {c: int(s.count[c]) for c in CATEGORIES} for n, s in summary.items()
        },
        source_analysis_manifest_sha256=file_sha256(output / "analysis_manifest.json"),
        outputs={
            p.name: file_sha256(p) for p in output.glob("figure_4_pft_three_rows.*")
        },
    )
    (output / "figure_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    run(parser.parse_args().output)
