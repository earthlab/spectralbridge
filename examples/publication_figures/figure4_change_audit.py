"""Audit archived Figure 4 cohorts, mappings and B3–B4 transitions."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from figure4_without_drone_brightness import COEFFICIENTS, reverse_gains
from landsat_pft_panel import BANDS, CATEGORIES, LABEL, ROOT, summarize_spectra
from manuscript_pft_panel import load_plot_inputs
from page_width_pft_figure import draw_page_width
from sensor_variance import markdown_table

OUTPUT = ROOT / "output/pdf/figure4_sample_units_audit_20261210"
OLD = ROOT / "output/pdf/researcher_evidence/drone_library_tests/polygon_spectra.csv"
OLD_SUMMARY = ROOT / "output/pdf/researcher_evidence/landsat_mode_pft_panel_summaries.csv"
CURRENT = ROOT / "output/drone_library_qa_20261204/pft"
SHARED = BANDS[:5]


def identity(series):
    return series.str.lower().str.strip("{}")


def transition(frame):
    """Difference of category medians, exactly the plotted segment endpoints."""
    values = frame[SHARED].astype(float)
    valid = np.isfinite(values).all(axis=1) & values.sum(axis=1).gt(0)
    values = values.loc[valid].div(values.loc[valid].sum(axis=1), axis=0)
    values[LABEL] = frame.loc[valid, LABEL]
    groups = values.groupby(LABEL)
    med = groups[SHARED].median()
    med["n"] = groups.size()
    med["B4_minus_B3"] = med.B4-med.B3
    return med.reset_index()


def verify_summary(actual, expected, sensor, *, archive_rounding=False):
    for field in ["median", "q25", "q75"]:
        pivot = expected.query("sensor == @sensor").pivot(index="category", columns="band", values=field)
        np.testing.assert_allclose(getattr(actual, field), pivot.reindex(index=CATEGORIES, columns=BANDS),
                                   rtol=3e-7 if archive_rounding else 1e-10,
                                   atol=3e-8 if archive_rounding else 1e-12, equal_nan=True)
    count = expected.query("sensor == @sensor").groupby("category").n.first().reindex(CATEGORIES)
    np.testing.assert_array_equal(actual.count, count)


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(OLD)
    native = pd.read_parquet(CURRENT/"native_polygon_spectra.parquet")
    translated = pd.read_parquet(CURRENT/"oli_polygon_spectra.parquet")
    native = native.rename(columns=dict(zip(
        [f"raw_wl{w}nm" for w in [444, 475, 560, 668, 862]], SHARED, strict=True)))
    translated = translated.rename(columns=dict(zip(
        [f"micasense_wl{w}nm" for w in [443, 482, 561, 655, 865]], SHARED, strict=True)))
    for frame in [old, native, translated]:
        frame["id"] = identity(frame.GlobalID)
        if frame.id.duplicated().any():
            raise ValueError("Duplicate polygon identity")
    matched = old.merge(native, on="id", suffixes=("_old", "_new"), validate="one_to_one")
    assert matched.cover_category_old.eq(matched.cover_category_new).all()
    matched[["id", "site", "flight_id", "cover_category_old"]].to_csv(OUTPUT/"matched_identities.csv", index=False)
    coeff = json.loads(COEFFICIENTS.read_text())
    before_brightness = reverse_gains(translated, coeff)
    stages = {
        "1_old_Ruby_Goldhill_native": old,
        "2_old_matched_Goldhill_native": old[old.id.isin(matched.id)],
        "3_current_matched_Goldhill_native": native[native.id.isin(matched.id)],
        "4_current_all_native": native,
        "5_current_all_translated_without_brightness": before_brightness,
        "6_current_all_translated_with_brightness": translated,
    }
    stage_table = pd.concat([transition(frame).assign(stage=name) for name, frame in stages.items()], ignore_index=True)
    stage_table.to_csv(OUTPUT/"stage_transitions.csv", index=False)
    old_saved = pd.read_csv(OLD_SUMMARY)
    old_summary = summarize_spectra({"old": old}, CATEGORIES)["old"]
    # Old spectra were archived through CSV from float32; tolerate that rounding.
    verify_summary(old_summary, old_saved, "Drone → OLI/OLI-2-like", archive_rounding=True)
    spectra, hls_path = load_plot_inputs()
    corrected = summarize_spectra(spectra, CATEGORIES)
    frozen = pd.read_csv(ROOT/"output/pdf/manuscript_pft_20261205/plot_summaries.csv")
    for name, item in corrected.items():
        verify_summary(item, frozen, name)
    spectra["Drone OLI-like"] = before_brightness
    unadjusted = summarize_spectra(spectra, CATEGORIES)
    frozen_without = pd.read_csv(ROOT/"output/pdf/figure4_without_drone_brightness_20261207/plot_summaries.csv")
    for name, item in unadjusted.items():
        verify_summary(item, frozen_without, name)
    similarities = []
    for stage, frame in stages.items():
        med = transition(frame).set_index(LABEL)
        for category, row in med.iterrows():
            for target in ["HLS L30 NBAR", "AOP OLI-like"]:
                reference = corrected[target].median.loc[category]
                similarities.append(dict(stage=stage, category=category, target=target,
                    endpoint_distance=float(np.hypot(row.B3-reference.B3, row.B4-reference.B4)),
                    transition_distance=float(abs(row.B4_minus_B3-(reference.B4-reference.B3)))))
    pd.DataFrame(similarities).to_csv(OUTPUT/"B3_B4_similarity.csv", index=False)
    # OLS here audits a deterministic affine implementation, not calibration.
    pairs = native.merge(translated, on=["id", "flight_id"], suffixes=("_native", "_translated"), validate="one_to_one")
    affine = []
    for band in SHARED:
        x = pairs[band+"_native"].to_numpy(float)
        y = pairs[band+"_translated"].to_numpy(float)
        slope, intercept = np.polyfit(x, y, 1)
        residual = y-(slope*x+intercept)
        affine.append(dict(band=band, n=len(x), slope=slope, intercept=intercept,
                           max_absolute_residual=float(abs(residual).max()),
                           residual_rmse=float(np.sqrt(np.mean(residual**2)))))
    pd.DataFrame(affine).to_csv(OUTPUT/"native_to_translated_affine_audit.csv", index=False)
    compositions = []
    for name, frame in [("old", old), ("current", native)]:
        domain = "site" if name == "old" else "flight_id"
        compositions.append(frame.groupby([LABEL, domain]).size().rename("n").reset_index()
                            .rename(columns={domain: "domain"}).assign(cohort=name))
    pd.concat(compositions).to_csv(OUTPUT/"cohort_composition.csv", index=False)
    hls = pd.read_csv(hls_path).query("sensor == 'HLS L30 NBAR'")
    units = []
    for sensor, frame, unit in [("Landsat HLS", hls, "pixels"),
                                ("AOP", spectra["AOP OLI-like"], "polygons"),
                                ("Drone", native, "polygons")]:
        col = "category" if sensor == "Landsat HLS" else LABEL
        for category, group in frame.groupby(col):
            units.append(dict(sensor=sensor, category=category, n=len(group), unit=unit,
                              patches=group.patch_group_id.nunique() if sensor == "Landsat HLS" else None))
    units = pd.DataFrame(units)
    units.to_csv(OUTPUT/"sample_units.csv", index=False)
    for variant, summary in [("with_brightness", corrected), ("without_brightness", unadjusted)]:
        folder = OUTPUT/variant
        folder.mkdir(exist_ok=True)
        draw_page_width(summary, folder)
    table = stage_table.pivot(index=LABEL, columns="stage", values="B4_minus_B3")
    table.columns = [name.split("_", 1)[0] for name in table.columns]
    table = table.map(lambda x: "NA" if pd.isna(x) else f"{x:+.5f}").reset_index()
    counts = units.pivot(index="category", columns="sensor", values="n").reset_index()
    report = """# Figure 4 sample-unit and B3–B4 change audit

## Finding

The change is not a sample-size-only comparison. The historical drone plot used 243 native-band polygon medians at Ruby and Goldhill; the expanded plot uses 2,739 polygons from 35 flights, translated to OLI-like bands and, in one version, brightness-adjusted. Only deciduous had fewer than ten polygons (5 then, 109 now). Other old/new category counts were evergreen 159/878, herbaceous 31/592, shrub 32/742 and non-vegetated/dead 16/418.

The historical native proxies were 444/475/560/668/842 nm; the current native compact table declares 444/475/560/668/862 nm, while its translated product declares 443/482/561/655/865 nm. The NIR channel contributes to five-band normalization, but changing a wavelength label alone does not change arithmetic. Source records document 842 nm for Goldhill/Ruby and historical production metadata retained a different declaration. This discrepancy requires source-metadata reconciliation; it is not evidence of an observed resampling or a demonstrated cause of the B3–B4 shift.

## What n means

""" + markdown_table(counts) + """

Landsat n counts 1,241 unique HLS pixels nested within 61 reference patches, not 1,241 independent reference patches. AOP n counts 3,639 unique polygons after averaging available year summaries; drone n counts 2,739 unique polygons, each represented by a pixel-median spectrum. Underlying pixel counts are not AOP/drone plotted n. The figure now states these units explicitly. HLS inferential patch counts in the SI are intentionally different from Figure 4 pixel counts.

## Quantified transition

Entries are median(normalized B4) minus median(normalized B3), exactly the segment endpoints plotted; negative means a green-to-red decrease. Multiply by 10,000 for plotted units. This is not median(B4−B3).

Stages: 1 = archived two-flight native baseline; 2 = same baseline restricted to 157 matching Goldhill identities; 3 = current native spectra for those identities; 4 = all current native spectra; 5 = all current translated spectra with fixed brightness gains reversed; 6 = supplied translated/brightness-adjusted spectra.

""" + markdown_table(table) + """

For deciduous, the original five Goldhill polygons change only from −0.04566 to −0.04561 on matched current native data. Expanding the current native cohort to 109 polygons gives −0.05626; translating those same 109 polygons gives −0.00889 without brightness and −0.00525 with brightness. HLS is −0.01239 and AOP −0.04168. Thus the translated representation, rather than larger n alone, is decisive for this category. The effect is category-dependent; B3–B4 endpoint distance and transition-only distance are both archived in `B3_B4_similarity.csv` rather than treating visual resemblance as one universal metric.

Stages are a diagnostic sequence, not an additive causal decomposition: category medians and normalization are nonlinear; matched processing and cohort changes interact. There is no matched non-vegetated/dead Goldhill category. The 86 Ruby identities are absent from the current cohort; Ruby is blocked for unsupported BRDF in the campaign QA. Goldhill is retained with topography, camera geometry, BRDF, processing mask, translation and brightness applied, whereas the historical baseline deferred those operations.

On the same expanded identities, comparing stage 4 with stages 5–6 isolates the net native-to-translated transformation at compact-spectrum level. This changes B3–B4 even without increasing n. Comparing 3 with 4 changes the sampled cohort while retaining the current native representation. Comparing 2 with 3 exposes changed processing/metadata on matched polygons. These comparisons rule out attributing the visual change solely to sampling precision.

## Implementation checks and remaining limits

Archived old drone medians/IQR/counts reproduce within float32/CSV archive rounding (rtol 3e-7, atol 3e-8); all current corrected and no-brightness medians/IQR/counts reproduce at tight numerical tolerance (rtol 1e-10, atol 1e-12) from retained source tables. AOP and HLS frozen curves remain unchanged across these revisions. Unique identities and category labels match for the 157 overlapping polygons. All five current native-to-translated bands were checked for deterministic affine relationships; coefficients and numerical residuals are archived. B3 maps from native green (560 nm), and B4 from native red (668 nm); there is no observed green/red swap in this relationship. This checks implementation consistency, not independent physical accuracy or coefficient suitability.

No evidence was found of a Figure 4 aggregation/counting error causing the shift. A substantive comparison problem was found: old native-proxy and new translated/corrected spectra were previously liable to be read as a sample-size-only update. Translation was derived from AOP synthetic relationships, not independent drone/Landsat calibration; agreement with Landsat-shaped curves is not external validation. Current correction and radiometric cautions remain, and unavailable original current pixel archives prevent a full pixel-to-source replay. The changed 842/862 nm metadata and changed source/processing cohort remain explicit audit limits.

Recommended manuscript treatment: identify native versus translated curves and brightness variant; label n as pixels or polygons; describe the expanded cohort and upstream processing changes; do not attribute increased Landsat resemblance solely to larger n or claim it proves accuracy. A strict sample-size experiment would require the same processing, band definitions and acquisition population with only the selected polygons varied.
"""
    (OUTPUT/"audit_report.md").write_text(report)
    inputs = [OLD, OLD_SUMMARY, CURRENT/"native_polygon_spectra.parquet", CURRENT/"oli_polygon_spectra.parquet",
              hls_path, COEFFICIENTS, Path(__file__), Path(__file__).with_name("page_width_pft_figure.py"),
              ROOT/"output/drone_library_qa_20261204/qa/flightline_qa_catalog.csv"]
    def digest(p):
        with p.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = dict(source_sha256={str(p): digest(p) for p in inputs},
                    old_and_current_summaries_reproduced=True, matching_polygons=len(matched),
                    hls_pixels=len(hls), hls_patches=hls.patch_group_id.nunique(),
                    outputs={str(p.relative_to(OUTPUT)): digest(p) for p in OUTPUT.rglob("*") if p.is_file() and p.name != "manifest.json"})
    (OUTPUT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(OUTPUT)


if __name__ == "__main__":
    run()
