"""Layout-only Figure 4 revision with source-bound HLS NIR interpretation."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from page_width_pft_figure import draw_page_width
from pixel_pooled_figure4 import HLS, ROOT, digest
from split_manuscript_pft_figures import summary_from_csv

SOURCE = ROOT/"output/pdf/figure4_pixel_pooled_20261210"
OUTPUT = ROOT/"output/pdf/figure4_axis_labels_20261217"


def nir_diagnostics(hls):
    rows = []
    for category, group in hls.groupby("category"):
        ratio = group.B5/group[[f"B{i}" for i in range(1, 6)]].sum(axis=1)
        rows.append(dict(category=category, pixels=len(group), physical_nir_median=group.B5.median(),
                         physical_nir_q25=group.B5.quantile(.25), physical_nir_q75=group.B5.quantile(.75),
                         normalized_nir_median=ratio.median()))
    return pd.DataFrame(rows)


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    source_manifest = json.loads((SOURCE/"manifest.json").read_text())
    plot = SOURCE/"plot_summaries.csv"
    assert digest(plot) == source_manifest["outputs"]["plot_summaries.csv"]
    assert digest(HLS) == source_manifest["source_sha256"][str(HLS)]
    table = pd.read_csv(plot)
    for variant in ["with_brightness", "without_brightness"]:
        folder = OUTPUT/variant
        folder.mkdir(exist_ok=True)
        table[table.variant.eq(variant)].to_csv(folder/"plot_summaries.csv", index=False)
        summary = summary_from_csv(folder/"plot_summaries.csv")
        draw_page_width(summary, folder, pixel_pooled=True, section_gap_inches=.55, difference_units=True, wavelength_labels=True, row_xlabels=True)
        previous = (SOURCE/variant/"caption.md").read_text()
        (folder/"caption.md").write_text(previous.replace("All spectral values and absolute median-gap heatmaps are displayed ×10,000.", "All spectral values and absolute median-gap heatmaps are displayed in unitless normalized-reflectance units, without ×10,000.")+"\nLayout revision: A and B separated by an additional 0.55 inches; physical plot dimensions and minimum 11-point text retained. The shared colorbar measures absolute differences of category medians in unitless B1-B5-sum-normalized reflectance, displayed without multiplicative scaling. Each spectral row has an explicit Wavelength (nm) axis label. Tick labels are nominal target-channel centers 443, 482, 561, 655, 865, 1609 and 2201 nm, equally spaced by channel rather than proportional wavelength. Drone has no SWIR observations. Y limits are 0–1 normalized reflectance, not physical percent reflectance.\n")
    diagnostics = nir_diagnostics(pd.read_csv(HLS).query("sensor == 'HLS L30 NBAR'"))
    diagnostics.to_csv(OUTPUT/"hls_nir_physical_vs_normalized.csv", index=False)
    (OUTPUT/"NIR_interpretation.md").write_text(
        "# NIR interpretation\n\nEach pixel is displayed as rho_band / sum(rho_B1...rho_B5). "
        "The NIR peak is its share of the selected-band sum, not percent physical reflectance. "
        "For the retained evergreen HLS pixels, median physical NIR is 0.2756 (27.56%); median per-pixel normalized NIR is approximately 0.77856 (displayed 0.77856). "
        "These are separately computed medians, not a ratio of medians. The all-category physical HLS NIR medians range from 0.2403 to 0.30935. "
        "A 40–60% expectation for physical reflectance cannot be compared directly with this normalized ordinate. "
        "The similar HLS peak follows the same plotting normalization and does not independently validate drone radiometry or corrections. "
        "Only layout and labeling change; frozen pixel medians, IQRs, sample counts, masks, spectral mappings and SI inference remain unchanged.\n")
    (OUTPUT/"manifest.json").write_text(json.dumps(dict(
        source_sha256={str(p):digest(p) for p in [plot,HLS,Path(__file__),Path(__file__).with_name("page_width_pft_figure.py")]},
        additional_section_gap_inches=.55, page_width_inches=7.2, page_height_inches=11.3,
        minimum_font_points=11, numerical_evidence_unchanged=True,
        outputs={str(p.relative_to(OUTPUT)):digest(p) for p in OUTPUT.rglob("*") if p.is_file() and p.name!="manifest.json"}),indent=2)+"\n")
    print(diagnostics.to_string(index=False))


if __name__ == "__main__":
    run()
