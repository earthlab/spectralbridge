"""Split immutable Figure 4 evidence into spectra and readable supplementary tables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

from landsat_pft_panel import BANDS, CATEGORIES, PALETTE, ROOT, SpectrumSummary, tint
from manuscript_pft_panel import (
    DISPLAY_SCALE,
    SENSOR_MARKERS,
    PFT_MARKERS,
    PFT_LINESTYLES,
    LINE_WIDTH,
    SENSORS,
    COLORS,
    REPRESENTATIONS,
    category_gaps,
    sensor_gaps,
)
from spectralbridge.drone_campaign_inputs import file_sha256
from page_width_pft_figure import draw_page_width, PAGE_WIDTH, PAGE_HEIGHT, MIN_FONT

SOURCE = ROOT / "output/pdf/manuscript_pft_20261205"
HLS = ROOT / "publication/figure_4_plant_functional_types/evidence"
OUTPUT = ROOT / "output/pdf/manuscript_pft_split_20261207"


def summary_from_csv(path):
    frame = pd.read_csv(path)
    if frame.duplicated(["sensor", "category", "band"]).any():
        raise ValueError("Duplicate plot summary coordinates")
    result = {}
    for name, group in frame.groupby("sensor", sort=False):
        if group.groupby("category").n.nunique().ne(1).any():
            raise ValueError("Inconsistent per-category support")
        values = [
            group.pivot(index="category", columns="band", values=c).reindex(
                index=CATEGORIES, columns=BANDS
            )
            for c in ["median", "q25", "q75"]
        ]
        count = group.groupby("category").n.first().reindex(CATEGORIES)
        if count.isna().any() or count.le(0).any():
            raise ValueError("Missing category support")
        result[name] = SpectrumSummary(values[0], count, values[1], values[2])
    return result


def validate_hls(frame):
    if set(frame.researcher_category) != set(CATEGORIES) or len(frame) != 5:
        raise ValueError("Expected one real-Landsat row per researcher category")
    if not (
        frame.reference_status.eq("provisional")
        & frame.identifiability_status.eq("available")
    ).all():
        raise ValueError("HLS reference/held-patch support changed")
    if not frame.held_patches.eq(frame.supported_test_patches).all():
        raise ValueError("Unsupported held-out patch predictions cannot become recall")
    if not np.allclose(
        frame.held_patch_recall, frame.correct_supported_patches / frame.held_patches
    ):
        raise ValueError("HLS recall disagrees with archived patch counts")
    return frame.set_index("researcher_category").reindex(CATEGORIES)


def table_rows(frame, *, real_landsat=False, drone=False):
    """One meaning per recall column; never map patch scores onto polygon scores."""
    if real_landsat:
        header = [
            "Researcher category",
            "Supported\nPFT contrasts",
            "New patches\ncorrect (%)",
            "New regions\ncorrect (%)",
        ]
    else:
        header = [
            "Researcher category",
            "Supported\nPFT contrasts",
            "New polygons\ncorrect (%)",
            "New flights\ncorrect (%)" if drone else "New sites\ncorrect (%)",
        ]
    rows = []
    for category in CATEGORIES:
        row = frame.loc[category]
        if real_landsat:
            first = f"{row.held_patch_recall:.0%} ({int(row.correct_supported_patches)} of {int(row.held_patches)})"
            second = "Not available"
        else:
            first = f"{row.unseen_polygon_recall:.0%}"
            second = f"{row.held_out_domain_recall:.0%}"
        rows.append(
            [
                category,
                f"{int(row.supported_pairs)} of {int(row.tested_pairs)}",
                first,
                second,
            ]
        )
    return header, rows


def draw_tables(tables, hls, output, *, include_landsat):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Serif",
            "font.size": 11,
            "pdf.fonttype": 42,
            "text.color": PALETTE["ink"],
        }
    )
    nrows = 3 if include_landsat else 2
    fig = plt.figure(figsize=(16, 11 if include_landsat else 8.2), facecolor="white")
    fig.text(
        0.04, 0.955, "PFT separability and identifiability", fontsize=21, weight="bold"
    )
    fig.text(
        0.04,
        0.915,
        "With real Landsat reference results"
        if include_landsat
        else "AOP and drone representations",
        fontsize=12,
        color=PALETTE["muted"],
    )
    grid = fig.add_gridspec(
        nrows, 2, left=0.04, right=0.96, top=0.87, bottom=0.19, hspace=0.28, wspace=0.09
    )
    panels = [(n, tables[n], False) for n in REPRESENTATIONS]
    if include_landsat:
        panels.append(("Real Landsat: HLS L30 NBAR", hls, True))
    colors = ["#263e56", "#237d83", "#8160a0", "#b56a4c", "#556872"]
    for i, (name, frame, real) in enumerate(panels):
        ax = fig.add_subplot(grid[i // 2, :] if real else grid[i // 2, i % 2])
        ax.axis("off")
        color = colors[i]
        ax.add_patch(
            FancyBboxPatch(
                (0, 0.87),
                1,
                0.13,
                boxstyle="round,pad=0.002,rounding_size=0.01",
                transform=ax.transAxes,
                facecolor=color,
                lw=0,
            )
        )
        title = "Drone native" if name == "Drone" else name
        ax.text(
            0.02,
            0.935,
            title,
            va="center",
            color="white",
            weight="bold",
            fontsize=13,
            transform=ax.transAxes,
        )
        header, rows = table_rows(
            frame, real_landsat=real, drone=name.startswith("Drone")
        )
        table = ax.table(
            cellText=rows,
            colLabels=header,
            cellLoc="center",
            colWidths=[0.31, 0.20, 0.245, 0.245],
            bbox=[0, 0, 1, 0.85],
        )
        table.auto_set_font_size(False)
        table.set_fontsize(10.5 if not real else 11)
        for (r, c), cell in table.get_celld().items():
            cell.set_edgecolor("white")
            cell.set_facecolor(
                tint(color, 0.13 if r == 0 else (0.04 if r % 2 else 0.08))
            )
            if r == 0:
                cell.set_text_props(weight="bold", fontsize=9.5 if not real else 11)
            if c == 0:
                cell.set_text_props(ha="left", weight="bold")
    notes = [
        "Percentages are class recall: the percentage of held-out observations in that category correctly identified.",
        "New polygons: five-fold polygon holdout. New sites (AOP) and new flights (drone): leave one site or flight out.",
        "Supported PFT contrasts: Holm-supported comparisons out of tested comparisons against the other four categories.",
        "Different cohorts and holdout units; these percentages are not controlled comparisons of sensor performance.",
    ]
    if include_landsat:
        notes += [
            "Real Landsat: leave-one-patch-out recall from 61 patches; counts are correct of tested patches. New-region recall is not supplied.",
            "Landsat cover labels are provisional. Its pooled separability protocol differs from the within-domain AOP/drone tests.",
        ]
    start = 0.155
    for j, line in enumerate(notes):
        fig.text(
            0.04,
            start - j * (0.021 if include_landsat else 0.028),
            line,
            fontsize=10,
            color=PALETTE["muted"],
        )
    stem = "si_with_real_landsat" if include_landsat else "si_without_real_landsat"
    for ext in ["pdf", "png", "svg"]:
        fig.savefig(output / f"{stem}.{ext}", dpi=220)
    plt.close(fig)


def draw_palette(output):
    """A reusable color/marker key; row 2 uses an Okabe-Ito subset."""
    entries = [*SENSORS.items(), *COLORS.items()]
    fig, axes = plt.subplots(2, 4, figsize=(12, 3.4))
    for ax, (label, color) in zip(axes.flat, entries, strict=True):
        ax.plot(
            [0.05, 0.5, 0.95],
            [0.65, 0.65, 0.65],
            color=color,
            linewidth=LINE_WIDTH,
            marker=SENSOR_MARKERS[label] if label in SENSORS else PFT_MARKERS[label],
            linestyle="-" if label in SENSORS else PFT_LINESTYLES[label],
            markersize=4,
        )
        ax.fill_between([0.05, 0.95], 0.48, 0.82, color=color, alpha=0.15)
        ax.text(0.5, 0.3, label, ha="center", va="center", fontsize=10)
        ax.text(0.5, 0.08, color, ha="center", va="center", fontsize=10)
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(output / "line_palette_preview.png", dpi=160)
    plt.close(fig)
    (output / "line_palette.json").write_text(
        json.dumps(
            dict(
                name="G10 sensors and accessible Okabe-Ito PFT subset",
                source={
                    "sensors": "https://plotly.com/python/discrete-color/",
                    "pfts": "https://jfly.uni-koeln.de/color/",
                },
                sensor_markers=SENSOR_MARKERS,
                pft_markers=PFT_MARKERS,
                pft_linestyles=PFT_LINESTYLES,
                sensors=SENSORS,
                pfts=COLORS,
            ),
            indent=2,
        )
        + "\n"
    )


def run(output=OUTPUT, *, plots_only=False):
    output.mkdir(parents=True, exist_ok=True)
    hashes = {}
    plot = SOURCE / "plot_summaries.csv"
    expected = dict(
        line.split("  ", 1)[::-1]
        for line in (SOURCE / "SHA256SUMS.txt").read_text().splitlines()
    )
    if file_sha256(plot) != expected["plot_summaries.csv"]:
        raise ValueError("Changed plot summaries")
    hashes[str(plot)] = file_sha256(plot)
    summaries = summary_from_csv(plot)
    tables = {}
    for name in REPRESENTATIONS:
        directory = (
            SOURCE / "evidence" / name.lower().replace(" ", "_").replace("-", "_")
        )
        path = directory / "class_summary.csv"
        manifest = json.loads((directory / "manifest.json").read_text())
        if file_sha256(path) != manifest["outputs"][path.name]:
            raise ValueError("Changed S/I evidence")
        tables[name] = pd.read_csv(path).set_index("category").reindex(CATEGORIES)
        hashes[str(path)] = file_sha256(path)
    path = HLS / "landsat_hls_figure_table_summary.csv"
    manifest_path = HLS / "landsat_hls_analysis_manifest.json"
    record = json.loads(manifest_path.read_text())
    if (
        file_sha256(path)
        != record["output_sha256"]["nominal_primary/figure_table_summary.csv"]
    ):
        raise ValueError("Changed frozen HLS results")
    hashes[str(path)] = file_sha256(path)
    hashes[str(manifest_path)] = file_sha256(manifest_path)
    hls = validate_hls(pd.read_csv(path))
    draw_page_width(summaries, output)
    draw_palette(output)
    if not plots_only:
        for include in [False, True]:
            draw_tables(tables, hls, output, include_landsat=include)
        frames = [
            frame.reset_index().assign(representation=name)
            for name, frame in tables.items()
        ]
        frames.append(
            hls.reset_index()
            .rename(columns={"researcher_category": "category"})
            .assign(representation="Real Landsat: HLS L30 NBAR")
        )
        pd.concat(frames, ignore_index=True).to_csv(
            output / "si_numerical_evidence.csv", index=False
        )
    from itertools import combinations

    contrasts = []
    for name, item in summaries.items():
        gaps = category_gaps(item)
        for i, (a, b) in enumerate(combinations(CATEGORIES, 2)):
            for j, band in enumerate(BANDS):
                contrasts.append(
                    dict(
                        scope="within_sensor",
                        sensor=name,
                        category=None,
                        a=a,
                        b=b,
                        band=band,
                        gap=gaps[i, j],
                    )
                )
    gaps = sensor_gaps(summaries)
    names = list(summaries)
    for i, category in enumerate(CATEGORIES):
        for j, (left, right) in enumerate([(0, 2), (1, 2), (0, 1)]):
            for k, band in enumerate(BANDS):
                contrasts.append(
                    dict(
                        scope="between_sensors",
                        sensor=None,
                        category=category,
                        a=names[left],
                        b=names[right],
                        band=band,
                        gap=gaps[i, j, k],
                    )
                )
    pd.DataFrame(contrasts).assign(
        units="normalized_reflectance",
        display_gap=lambda frame: frame.gap * DISPLAY_SCALE,
        display_scale=DISPLAY_SCALE,
        display_units="normalized_reflectance_times_10000",
    ).to_csv(output / "plot_contrasts.csv", index=False)
    (output / "manifest.json").write_text(
        json.dumps(
            dict(
                date="2026-12-07",
                source_sha256=hashes,
                builder_sha256=file_sha256(Path(__file__)),
                plot_builder_sha256=file_sha256(
                    Path(__file__).with_name("manuscript_pft_panel.py")
                ),
                inference_rerun=False,
                print_width_inches=PAGE_WIDTH,
                print_height_inches=PAGE_HEIGHT,
                minimum_font_points=MIN_FONT,
                page_width_builder_sha256=file_sha256(
                    Path(__file__).with_name("page_width_pft_figure.py")
                ),
                display_scale=DISPLAY_SCALE,
                display_units="normalized_reflectance_times_10000",
                source_results_unchanged=all(
                    file_sha256(p) == h for p, h in hashes.items()
                ),
                outputs={
                    p.name: file_sha256(p)
                    for p in sorted(output.iterdir())
                    if p.suffix in [".pdf", ".png", ".svg", ".csv"]
                },
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--plots-only",
        action="store_true",
        help="Preserve supplementary artwork and redraw the main figure only",
    )
    args = parser.parse_args()
    run(args.output, plots_only=args.plots_only)
