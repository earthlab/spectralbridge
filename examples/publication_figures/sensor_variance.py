"""Descriptive variance on retained manuscript cohorts; no source modifications."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "output/sensor_variance_20261210"
BANDS = [f"B{i}" for i in range(1, 6)]
HLS = ROOT / "publication/figure_4_plant_functional_types/data/spectral_observations_by_footprint.csv"
AOP = ROOT / "artifacts/plant_spectral_atlas/sensor_pft_transfer/compact/olioli_undarkened_polygon_year.parquet"
DRONE = ROOT / "output/drone_library_qa_20261204/pft/oli_polygon_spectra.parquet"
AOP_PIXELS = ROOT / "Aug_2026_all_polygons_merged_pixel_extraction.parquet"


def transform(frame, normalized):
    """Keep complete finite spectra; positive sums required only for shape."""
    result = frame.copy()
    result[BANDS] = result[BANDS].astype(np.float64)
    valid = np.isfinite(result[BANDS]).all(axis=1)
    if normalized:
        sums = result[BANDS].sum(axis=1)
        valid &= np.isfinite(sums) & sums.gt(0)
        result[BANDS] = result[BANDS].div(sums, axis=0)
    return result.loc[valid].copy(), int((~valid).sum())


def summary(frame, keys):
    rows = []
    groups = frame.groupby(keys, dropna=False, sort=True) if keys else [((), frame)]
    for key, group in groups:
        if not isinstance(key, tuple):
            key = (key,)
        for band in BANDS:
            values = group[band].to_numpy(dtype=float)
            variance = float(np.var(values, ddof=1)) if len(values) > 1 else np.nan
            rows.append(dict(zip(keys, key, strict=True)) | dict(
                band=band, n=len(values), mean=float(np.mean(values)),
                variance=variance, sd=float(np.sqrt(variance)),
                median=float(np.median(values)),
                iqr=float(np.quantile(values, .75)-np.quantile(values, .25)),
            ))
    return pd.DataFrame(rows)


def decompose(frame):
    """Exact observed SS split; descriptive, observation-weighted, not REML."""
    if frame.groupby("unit").site.nunique().gt(1).any():
        raise ValueError("Unit identities must be nested within sites")
    rows = []
    for band in BANDS:
        values = frame[band].to_numpy(dtype=float)
        grand = values.mean()
        total = float(np.sum((values-grand)**2))
        between_site = between_unit = within_unit = 0.
        for _, site in frame.groupby("site"):
            site_mean = site[band].mean()
            between_site += len(site)*(site_mean-grand)**2
            for _, unit in site.groupby("unit"):
                unit_mean = unit[band].mean()
                between_unit += len(unit)*(unit_mean-site_mean)**2
                within_unit += float(np.sum((unit[band]-unit_mean)**2))
        np.testing.assert_allclose(total, between_site+between_unit+within_unit,
                                   rtol=1e-10, atol=1e-12)
        for name, ss in [("between_sites", between_site),
                         ("between_units_within_sites", between_unit),
                         ("within_units", within_unit)]:
            rows.append(dict(band=band, component=name, sum_squares=ss,
                             fraction=ss/total if total > 0 else np.nan,
                             variance_contribution=ss/(len(values)-1)
                             if len(values) > 1 else np.nan,
                             n=len(values), sites=frame.site.nunique(),
                             units=frame.unit.nunique()))
    return pd.DataFrame(rows)


def sources():
    hls = pd.read_csv(HLS).query("sensor == 'HLS L30 NBAR'").copy()
    if hls.footprint_id.duplicated().any():
        raise ValueError("Repeated HLS cell")
    hls["unit"] = hls.patch_group_id
    hls["category"] = hls.category
    aop = pd.read_parquet(AOP)
    cols = [f"olioli_undarkened_wl{w}nm" for w in [443, 482, 561, 655, 865]]
    aop = aop.rename(columns=dict(zip(cols, BANDS, strict=True)))
    # Preserve the manuscript's equal-year averaging within polygon.
    aop = aop.groupby(["GlobalID", "site", "cover_category"], as_index=False)[BANDS].mean()
    aop = aop.rename(columns={"GlobalID": "unit", "cover_category": "category"})
    drone = pd.read_parquet(DRONE)
    cols = [f"micasense_wl{w}nm" for w in [443, 482, 561, 655, 865]]
    drone = drone.rename(columns=dict(zip(cols, BANDS, strict=True)) | {
        "GlobalID": "unit", "aop_site": "site", "cover_category": "category"})
    if drone.unit.duplicated().any() or aop.unit.duplicated().any():
        raise ValueError("Expected one retained spectrum per polygon")
    # Physical calibration is not inferred for the historical AOP archive.
    return {"Landsat HLS": (hls, "physical_reflectance", True),
            "AOP OLI-like": (aop, "stored_AOP_units_unverified_scale", False),
            "Drone OLI-like": (drone, "retained_fractional_reflectance", False)}


def markdown_table(frame):
    """Render without optional tabulate dependency."""
    return "\n".join(["| " + " | ".join(frame.columns) + " |",
                      "| " + " | ".join(["---"]*len(frame.columns)) + " |",
                      *["| " + " | ".join(map(str, row)) + " |"
                        for row in frame.itertuples(index=False, name=None)]])


def write_report():
    overall = pd.read_csv(OUTPUT/"overall.csv")
    normalized = overall.query("representation == 'B1_B5_sum_normalized'")
    absolute = overall.query("representation == 'retained_values'").pivot(
        index=["sensor", "units"], columns="band", values="variance")
    absolute = absolute.map(lambda x: f"{x:.6g}").reset_index()
    table = normalized.pivot(index="sensor", columns="band", values="variance")
    table = table.map(lambda x: f"{x:.6f}").reset_index()
    site = pd.read_csv(OUTPUT/"within_site.csv").query("representation == 'B1_B5_sum_normalized'")
    site_table = site.groupby(["sensor", "site"]).agg(n=("n", "first"),
                    trace_variance=("variance", "sum")).reset_index()
    site_table["trace_variance"] = site_table.trace_variance.map(lambda x: f"{x:.6f}")
    components = pd.read_csv(OUTPUT/"decomposition.csv")
    parts = components.query("representation == 'B1_B5_sum_normalized' and sampling == 'one_spectrum_per_polygon_or_patch'")
    fractions = parts.groupby(["sensor", "component"]).sum_squares.sum().unstack()
    fractions = fractions.div(fractions.sum(axis=1), axis=0)*100
    fractions = fractions.map(lambda x: f"{x:.1f}%").reset_index()
    spatial = pd.read_csv(OUTPUT/"within_polygon_or_patch.csv")
    spatial = spatial.query("representation == 'B1_B5_sum_normalized'").copy()
    spatial["residual_ss"] = spatial.variance*(spatial.n-1)
    spatial["df"] = np.maximum(spatial.n-1, 0)
    pooled = spatial.groupby(["sensor", "band"])[["residual_ss", "df"]].sum()
    pooled["pooled_within_unit_sd"] = np.sqrt(pooled.residual_ss/pooled.df)
    pooled = pooled.reset_index().pivot(index="sensor", columns="band", values="pooled_within_unit_sd")
    pooled = pooled.map(lambda x: f"{x:.6f}").reset_index()
    text = """# Landsat, AOP and drone variance — 2026-12-10

## Cohort and estimand

Descriptive finite-cohort variation, not measurement noise or causal sensor effects. Primary summaries give equal weight to 61 Landsat HLS patch medians (five regions), 3,639 AOP polygon spectra (three sites), or 2,739 drone polygon spectra (four retained site domains). AOP years are averaged within polygon, matching the manuscript. Drone NIWO/RMNP remains a combined domain. Cohorts, resolutions, acquisitions, category proportions and corrections differ; these are not matched sensor comparisons. Drone brightness is retained as supplied; AOP uses undarkened OLI-like products.

All three sensors share B1–B5 (443, 482, 561, 655, 865 nm nominal OLI-like centers). Shape divides each spectrum by its B1–B5 sum; HLS cells are normalized before patch medians. Complete finite spectra and positive sums are required; finite negative channels remain. No spectra were excluded. Variance uses ddof=1; SD is its square root. No inference or independent-sample claim is made for spatial pixels.

## Overall normalized-shape variance, by band

""" + markdown_table(table) + """

## Within-site normalized-shape dispersion

Trace variance is the sum of the five band variances, i.e. squared multivariate dispersion; it does not mix between-wavelength means. It is not an average variance or a variance percentage.

""" + markdown_table(site_table) + """

## Between-site and within-site shares

Exact sums of squares, summed across B1–B5 and divided by the total, with primary units weighted equally. Within-site means variation among polygon/patch spectra around site means, not pixels inside polygons. These are descriptive shares, not fitted random-effects components. Equal-site weighting and category standardization have not been applied.

""" + markdown_table(fractions) + """

## Within-polygon/patch spatial dispersion

Pooled residual SD = sqrt(sum of within-unit SS / sum(n_unit−1)), calculated separately per band. AOP units are polygon × flightline; this avoids treating repeat acquisitions as spatial pixels. HLS units are reference patches; their cells are not independent biological replicates. Single-cell units contribute no residual degrees of freedom and do not establish zero spatial variance. Drone within-polygon spatial variance is unavailable: only polygon medians are retained locally; archived pixel-library paths no longer exist.

""" + markdown_table(pooled) + """

## Physical reflectance and retained-value results

Retained-value per-band variances follow; variance units are the square of the labeled input units. These rows must not be compared without resolving calibration and sampling support.

""" + markdown_table(absolute) + """

`overall.csv`, `within_site.csv`, `within_category_site.csv` and `within_polygon_or_patch.csv` include retained-value variance, SD, mean, median and IQR as well as shape results. HLS values are physical reflectance; drone values are retained fractional reflectance with existing calibration/correction limitations. The historical AOP table has no calibration metadata; its absolute results remain in explicitly labeled stored units. No /10000 scaling was guessed. A calibrated physical AOP comparison requires the source calibration declaration. Normalized shape is invariant to a common positive scale, but not to band-specific scales or offsets.

`decomposition.csv` contains exact per-band SS contributions; `support.csv` records denominators and availability; `manifest.json` records source/code hashes. No source rasters or libraries were changed. Pixel-weighted decomposition and equal-polygon primary decomposition are separate sampling designs. Large dispersion may reflect ecological composition, acquisition, processing or extreme spectra; it cannot by itself identify sensor error. The within-category/site table supports checking composition without claiming category-adjusted effects.
"""
    (OUTPUT/"report.md").write_text(text)


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    tables = {k: [] for k in ["overall", "within_site", "within_category_site",
                              "within_polygon_or_patch", "decomposition"]}
    support = []
    for sensor, (frame, units, cells) in sources().items():
        for normalized in [False, True]:
            pixels, excluded = transform(frame, normalized)
            # HLS patches receive equal weight in primary overall/site summaries.
            primary = (pixels.groupby(["unit", "site", "category"], as_index=False)[BANDS].median()
                       if cells else pixels)
            tag = dict(sensor=sensor, representation="B1_B5_sum_normalized" if normalized else "retained_values",
                       units="dimensionless" if normalized else units)
            for name, keys in [("overall", []), ("within_site", ["site"]),
                               ("within_category_site", ["site", "category"])]:
                tables[name].append(summary(primary, keys).assign(**tag))
            tables["decomposition"].append(decompose(primary).query("component != 'within_units'").assign(**tag, sampling="one_spectrum_per_polygon_or_patch"))
            if cells:
                tables["within_polygon_or_patch"].append(
                    summary(pixels, ["site", "unit"]).assign(**tag, sampling="HLS_cells_within_reference_patch"))
                tables["decomposition"].append(decompose(pixels).assign(**tag, sampling="HLS_cells_nested_in_patches"))
            support.append(tag | dict(n=len(primary), sites=primary.site.nunique(),
                                      excluded_spectra=excluded,
                                      within_polygon_status="available_for_reference_patches" if cells else "unavailable_from_polygon_medians"))
    # AOP source pixels support a separate spatial analysis per polygon/acquisition.
    columns = [f"olioli_undarkened_b{i:03d}_wl{w:04d}nm"
               for i, w in enumerate([443, 482, 561, 655, 865], 1)]
    raw = pd.read_parquet(AOP_PIXELS, columns=["GlobalID", "aop_site", "flight_id", *columns])
    raw = raw.rename(columns=dict(zip(columns, BANDS, strict=True)) | {"aop_site": "site"})
    raw["unit"] = raw.GlobalID.astype(str)+"|"+raw.flight_id.astype(str)
    for normalized in [False, True]:
        frame, excluded = transform(raw, normalized)
        tag = dict(sensor="AOP OLI-like", representation="B1_B5_sum_normalized" if normalized else "retained_values",
                   units="dimensionless" if normalized else "stored_AOP_units_unverified_scale")
        tables["within_polygon_or_patch"].append(summary(frame, ["site", "unit"]).assign(
            **tag, sampling="AOP_pixels_within_polygon_flight"))
        tables["decomposition"].append(decompose(frame).assign(
            **tag, sampling="AOP_pixels_nested_in_polygon_flights"))
        support.append(tag | dict(n=len(frame), sites=frame.site.nunique(), excluded_spectra=excluded,
                                  within_polygon_status="available_separate_pixel_cohort"))
    for name, parts in tables.items():
        pd.concat(parts, ignore_index=True).to_csv(OUTPUT/f"{name}.csv", index=False)
    pd.DataFrame(support).to_csv(OUTPUT/"support.csv", index=False)
    inputs = [HLS, AOP, DRONE, AOP_PIXELS, Path(__file__)]
    manifest = {"sha256": {str(p.relative_to(ROOT)): hashlib.file_digest(p.open('rb'), 'sha256').hexdigest() for p in inputs},
                "design": "Descriptive finite-cohort sample variance (ddof=1); SS decomposition uses observation weights; no inferential p-values or noise estimates.",
                "normalization": "Row-wise B1-B5 sum; retain finite negative channels; exclude nonpositive/nonfinite sums. HLS normalize cells before patch median.",
                "brightness": "Retain supplied drone brightness and AOP undarkened product; no sensitivity reversal.",
                "site_limit": "Drone NIWO/RMNP is retained as a combined domain; HLS regions are not matched AOP/drone sites.",
                "physical_limit": "AOP archive lacks calibration metadata; no guessed /10000 conversion. Drone values retain existing correction/calibration limitations.",
                "missing": "Drone pixel-level source libraries referenced by retained manifests are unavailable locally."}
    (OUTPUT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    write_report()
    print(OUTPUT)


if __name__ == "__main__":
    run()
