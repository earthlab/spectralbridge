# MRS2 matched null pair, normalized 10K target storage

Both variants use the same original declared-alpha source, camera scenario,
topographic/BRDF corrections and fractional translation registry. Neither applies
brightness gain/offset calibration. `unmasked_null` has no dark-pixel mask;
`masked10_null` uses the fixed existing visible-mean threshold at 10% of positive
visible-mean p95, with classification and counts retained in its policy record.
This threshold is not a 10-percent deletion rate.

Translated OLI/OLI2 ENVI storage is fraction×10000, decoded with 0.0001 and zero
offset in the headers. Native corrected MicaSense retains its source-specific
affine header, not the target decoder. Parquet metadata retains its declared units.
These synthetic-response translations are not independent Landsat observations.
Actual USGS Collection2 surface-reflectance DN instead has scale 0.0000275 and
offset -0.2; compare decoded physical reflectance.

`storage_comparison.json` checks all 39,007,780 finite translated band values:
the unmasked 10K products are ten times the historical 1K products within float32
rounding. Native corrected bytes, target grid and masks are unchanged. The earlier
1K immutable delivery remains available with its original 0.001 target decoder.

Camera contributor uncertainty and weak scene-wide BRDF angular explanatory
power remain visible; successful numerical guards do not prove correction efficacy.
The road remains in the source domain. See the sibling mrs2-no-brightness diagnosis.

The production notebook includes the explicit paired runner and verified uploader,
with execution/upload switches disabled by default. Target 10K is explicit there;
package API defaults and historical artifacts are unchanged.

Both deliveries are complete. Every uploaded object passed full SHA256 readback,
and each completion marker was uploaded last and verified. See [paired receipt index](pair_delivery.json).

The full-flight Parquet reflectance columns remain physical fractions (their
`spectralbridge.reflectance_units` metadata is `physical_reflectance_v1`).
The 10K multiplier applies to translated ENVI raster storage, not those tables.

## Verified Data Store locations

- **unmasked_null** (39 verified objects): `i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/mrs2_micasense_landsat_unmasked_null_10k_20261130_v1_calibration_baseline_cd50fcfef81d108e`
- **masked10_null** (41 verified objects): `i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/mrs2_micasense_landsat_masked10_null_10k_20261130_v1_calibration_baseline_cd9db12d3440baa1`
