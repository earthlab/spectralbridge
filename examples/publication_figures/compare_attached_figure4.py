"""Compare the exact November 19 attachment with current frozen Figure 4 data."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

from sensor_variance import ROOT, markdown_table

ARCHIVE = ROOT / "publication/figure_4_plant_functional_types_2026-11-19_496_cells.zip"
ATTACHED = Path("/Users/tuff/Downloads/figure_4_plant_functional_types.pdf")
OUTPUT = ROOT / "output/pdf/figure4_exact_attachment_comparison_20261210"
PREFIX = "figure_4_plant_functional_types/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(sensor):
    if sensor.startswith("HLS"):
        return "Landsat HLS"
    if "Drone" in sensor:
        return "Drone"
    if "NEON" in sensor or "AOP" in sensor:
        return "AOP"
    raise ValueError(sensor)


def transitions(table):
    result = table.pivot(index=["sensor", "category", "n"], columns="band", values="median").reset_index()
    result["B4_minus_B3"] = result.B4-result.B3
    return result


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        pdf = archive.read(PREFIX+"figure_4_plant_functional_types.pdf")
        assert sha(pdf) == sha(ATTACHED.read_bytes()), "Attachment differs from archived PDF"
        old_bytes = archive.read(PREFIX+"data/spectral_medians_and_interquartile_ranges.csv")
        old = pd.read_csv(io.BytesIO(old_bytes))
        observations = pd.read_csv(io.BytesIO(archive.read(PREFIX+"data/spectral_observations_by_footprint.csv")))
        caption = archive.read(PREFIX+"figure_4_caption.md").decode()
    assert "not newly convolved or empirically translated" in caption
    (OUTPUT/"old_exact_caption.md").write_text(caption)
    old["sensor"] = old.sensor.map(canonical)
    tables = [old.assign(version="old_exact_Nov19")]
    inputs = [ARCHIVE, ATTACHED, Path(__file__)]
    for version, path in [
        ("new_with_brightness", ROOT/"output/pdf/manuscript_pft_20261205/plot_summaries.csv"),
        ("new_without_brightness", ROOT/"output/pdf/figure4_without_drone_brightness_20261207/plot_summaries.csv"),
    ]:
        new = pd.read_csv(path)
        new["sensor"] = new.sensor.map(canonical)
        tables.append(new.assign(version=version))
        inputs.append(path)
        before = old.query("sensor == 'AOP'").sort_values(["category", "band"])
        after = new.query("sensor == 'AOP'").sort_values(["category", "band"])
        np.testing.assert_array_equal(before.n, after.n)
        np.testing.assert_allclose(before[["median", "q25", "q75"]], after[["median", "q25", "q75"]],
                                   rtol=1e-12, atol=1e-14)
    all_tables = pd.concat(tables, ignore_index=True)
    all_tables.to_csv(OUTPUT/"exact_old_and_new_band_summaries.csv", index=False)
    results = pd.concat([transitions(t).assign(version=t.version.iloc[0]) for t in tables])
    results.to_csv(OUTPUT/"B3_B4_transitions.csv", index=False)
    counts = results.pivot(index=["sensor", "category"], columns="version", values="n").reset_index()
    counts.to_csv(OUTPUT/"sample_counts.csv", index=False)
    comparison = results.pivot(index="category", columns=["sensor", "version"], values="B4_minus_B3")
    display = pd.DataFrame(index=comparison.index)
    for label, key in [
        ("Old drone", ("Drone", "old_exact_Nov19")),
        ("New drone, no brightness", ("Drone", "new_without_brightness")),
        ("Old Landsat", ("Landsat HLS", "old_exact_Nov19")),
        ("New Landsat", ("Landsat HLS", "new_without_brightness")),
        ("AOP, unchanged", ("AOP", "old_exact_Nov19")),
    ]:
        display[label] = comparison[key].map(lambda x: f"{x:+.5f}")
    hls = observations[observations.sensor.map(canonical).eq("Landsat HLS")]
    hls_units = {"pixels": len(hls), "patches": int(hls.patch_group_id.nunique()) if "patch_group_id" in hls else None}
    report = """# Exact attached Figure 4 versus current Figure 4

The attached PDF is byte-identical to the PDF in `figure_4_plant_functional_types_2026-11-19_496_cells.zip` (SHA-256 008e3d7191d948ab5c1f7a3bc7eb6fbeff5f341a33d2308fe52d16175fad348f). This report uses that archive's numerical tables and caption, not a later replacement with the same filename.

## Correction to the previous comparison

The old legend does say “Drone → OLI/OLI-2-like.” Its exact archived caption, however, defines that label as native MicaSense [444, 475, 560, 668, 842] nm proxies and explicitly says they are not newly convolved or empirically translated OLI-2 reflectance. The native-proxy provenance is therefore confirmed for this exact attachment, although the arrow label alone misleadingly suggests a fitted translation. The present drone product is an affine translated OLI-like representation from a larger corrected campaign. These are not the same transformation with additional samples.

The previous audit compared a later intermediate figure with the expanded HLS cohort. For this exact attachment Landsat changed too: 496 pixels in 24 patches became 1,241 pixels in 61 patches. The old/current category counts are deciduous 77/165, evergreen 110/364, herbaceous 99/288, shrub 165/339 and non-vegetated/dead 45/85. Drone changed from 243 polygons (5/159/31/32/16) to 2,739 (109/878/592/742/418). AOP retains exactly the same 3,639 polygons and band medians/IQRs. Only the old drone deciduous category had fewer than ten observations.

## B3–B4 transitions

Values are median(normalized B4) minus median(normalized B3), not differences of physical reflectance or median individual-polygon differences. Negative indicates a decrease. Current no-brightness values match the latest sensitivity figure; the separate CSV includes brightness-retained values as well. Current figures display these values multiplied by 10,000.

""" + markdown_table(display.reset_index()) + """

Both moving curves must be considered. For deciduous the old Landsat transition is almost flat while old drone and AOP decrease; current drone and Landsat both decrease slightly. For herbaceous, both curves change; for shrub, drone changes from a decrease to an almost flat/slightly increasing segment while Landsat remains almost flat. AOP's unchanged curve provides a stable reference. Visual similarity is category- and metric-dependent, not a universal sensor ranking.

## What can explain the change

The prior matched-polygon audit remains relevant for drone: 157 Goldhill identities overlap; Ruby's 86 old identities are absent from the current campaign. The same five deciduous Goldhill polygons have native transitions −0.04566 historically and −0.04561 currently. Expanding current native data to 109 polygons gives −0.05626; translating those same 109 gives −0.00889 without brightness and −0.00525 with brightness. Thus larger n alone does not reproduce the new drone transition. Changed Landsat reference sampling additionally changes the comparator in this exact PDF.

No numerical evidence here indicates a Figure 4 counting error, accidental green/red swap, or AOP curve change. The old presentation did contain ambiguous representation labeling, and the old/new revisions change both sampling populations and processing. More Landsat-like appearance does not independently validate the drone translation. The documented 842/862 nm native NIR declaration discrepancy and current correction/calibration limitations remain unresolved; changing that label alone does not change arithmetic. Original current pixel sources are unavailable locally for a complete acquisition-to-figure replay.

Sample units remain Landsat pixels nested in reference patches versus AOP/drone polygons. Inferential patch counts must not be substituted for the displayed Landsat pixel counts. The updated labeled Figure 4 copies remain in `../figure4_sample_units_audit_20261210/`.
"""
    (OUTPUT/"comparison_report.md").write_text(report)
    record = dict(attachment_matches_archive=True, old_hls_support=hls_units,
                  aop_summary_unchanged=True, old_summary_sha256=sha(old_bytes),
                  source_sha256={str(p): sha(p.read_bytes()) for p in inputs},
                  outputs={p.name: sha(p.read_bytes()) for p in OUTPUT.iterdir() if p.is_file() and p.name != "manifest.json"})
    (OUTPUT/"manifest.json").write_text(json.dumps(record, indent=2)+"\n")
    print(display.to_string())
    print(hls_units)


if __name__ == "__main__":
    run()
