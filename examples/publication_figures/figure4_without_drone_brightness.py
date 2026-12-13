"""Figure 4 sensitivity: reverse fixed drone OLI brightness before normalization."""

from __future__ import annotations

from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pandas as pd

from landsat_pft_panel import BANDS, CATEGORIES, ROOT, summarize_spectra
from manuscript_pft_evidence import SOURCES
from manuscript_pft_panel import (
    DISPLAY_SCALE,
    category_gaps,
    load_plot_inputs,
    sensor_gaps,
)
from page_width_pft_figure import draw_page_width
from spectralbridge.drone_campaign_inputs import file_sha256
from split_manuscript_pft_figures import summary_from_csv

OUTPUT = ROOT / "output/pdf/figure4_without_drone_brightness_20261207"
COEFFICIENTS = (
    ROOT
    / "src/spectralbridge/data/brightness/micasense_to_hls_niwo_20230814_masked.json"
)
BASELINE = ROOT / "output/pdf/manuscript_pft_20261205/plot_summaries.csv"
DRONE = "Drone OLI-like"


def reverse_gains(frame, coefficients):
    """Reverse the float32 post-translation multiplier; leave metadata untouched."""
    result = frame.copy(deep=True)
    if set(coefficients["bands"]) != {str(i) for i in range(1, 6)}:
        raise ValueError("Require the documented OLI B1-B5 correction")
    for i in range(1, 6):
        band = f"B{i}"
        gain = np.float32(1 + float(coefficients["bands"][str(i)]) / 100)
        if not np.isfinite(gain) or gain <= 0:
            raise ValueError("Require finite positive gain")
        result[band] = result[band] / float(gain)
    return result


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    spectra, hls_source = load_plot_inputs()
    paths = [
        hls_source,
        SOURCES["AOP OLI-like"],
        SOURCES[DRONE],
        BASELINE,
        COEFFICIENTS,
        ROOT / "output/drone_library_qa_20261204/pft/pft_results.json",
    ]
    hashes = {str(p): file_sha256(p) for p in paths}
    # Check that the compact inputs reproduce the current corrected artwork.
    baseline = summary_from_csv(BASELINE)
    corrected = summarize_spectra(spectra, CATEGORIES)
    for sensor, item in corrected.items():
        for field in ["median", "q25", "q75", "count"]:
            np.testing.assert_allclose(
                getattr(item, field),
                getattr(baseline[sensor], field),
                rtol=1e-11,
                atol=1e-13,
                equal_nan=True,
            )
    coefficients = json.loads(COEFFICIENTS.read_text())
    spectra[DRONE] = reverse_gains(spectra[DRONE], coefficients)
    summary = summarize_spectra(spectra, CATEGORIES)
    for sensor in summary:
        np.testing.assert_array_equal(summary[sensor].count, corrected[sensor].count)
        if sensor != DRONE:
            for field in ["median", "q25", "q75"]:
                np.testing.assert_allclose(
                    getattr(summary[sensor], field),
                    getattr(corrected[sensor], field),
                    equal_nan=True,
                )
    draw_page_width(summary, OUTPUT)
    rows = []
    for sensor, item in summary.items():
        for category in CATEGORIES:
            for band in BANDS:
                rows.append(
                    dict(
                        sensor=sensor,
                        category=category,
                        band=band,
                        n=int(item.count[category]),
                        **{
                            field: getattr(item, field).loc[category, band]
                            for field in ["median", "q25", "q75"]
                        },
                    )
                )
    pd.DataFrame(rows).to_csv(OUTPUT / "plot_summaries.csv", index=False)
    contrasts = []
    for sensor, item in summary.items():
        gaps = category_gaps(item)
        for i, (a, b) in enumerate(combinations(CATEGORIES, 2)):
            for j, band in enumerate(BANDS):
                contrasts.append(
                    dict(
                        scope="within_sensor",
                        sensor=sensor,
                        category=None,
                        a=a,
                        b=b,
                        band=band,
                        gap=gaps[i, j],
                    )
                )
    gaps = sensor_gaps(summary)
    names = list(summary)
    for i, category in enumerate(CATEGORIES):
        for j, (a, b) in enumerate([(0, 2), (1, 2), (0, 1)]):
            for k, band in enumerate(BANDS):
                contrasts.append(
                    dict(
                        scope="between_sensors",
                        sensor=None,
                        category=category,
                        a=names[a],
                        b=names[b],
                        band=band,
                        gap=gaps[i, j, k],
                    )
                )
    pd.DataFrame(contrasts).assign(
        display_gap=lambda x: x.gap * DISPLAY_SCALE,
        units="normalized_reflectance",
        display_units="normalized_reflectance_times_10000",
    ).to_csv(OUTPUT / "plot_contrasts.csv", index=False)
    assert all(file_sha256(Path(p)) == h for p, h in hashes.items())
    code = [
        Path(__file__),
        Path(__file__).with_name("page_width_pft_figure.py"),
        Path(__file__).with_name("manuscript_pft_panel.py"),
        Path(__file__).with_name("landsat_pft_panel.py"),
    ]
    manifest = dict(
        date="2026-12-07",
        variant="without drone post-translation brightness",
        operation="Each retained drone polygon B1-B5 divided by original float32 (1 + percent/100) BEFORE B1-B5-sum normalization; medians/IQR recomputed",
        numerical_limit="Inverse of persisted float32 multiplication; original rounding cannot be recovered bit-for-bit",
        unchanged="AOP, HLS, masks, polygon cohort, translation coefficients, corrections before translation and all S/I inference",
        source_sha256=hashes,
        code_sha256={str(p): file_sha256(p) for p in code},
        correction=coefficients,
        baseline_reproduction_verified=True,
        cohort_counts_unchanged=True,
        inference_rerun=False,
        print_width_inches=7.2,
        minimum_font_points=11,
        display_units="B1-B5-sum-normalized reflectance times 10000, not absolute reflectance",
        outputs={
            p.name: file_sha256(p)
            for p in OUTPUT.iterdir()
            if p.suffix in [".pdf", ".png", ".svg", ".csv"]
        },
    )
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(OUTPUT / "figure_4_pft_spectra.pdf")


if __name__ == "__main__":
    run()
