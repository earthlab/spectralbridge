# Investigation of five failed drone flights — 2026-12-04

The five failures have two different causes. Two supplied camera exports do not match the multispectral mosaics; the other three fail the existing numerical BRDF conditioning policy under the configured nearest-camera scenario. No production source, source coordinate, height, scientific threshold, correction coefficient or product was changed. The 38 completed flights remain preserved. No partial cohort was silently adopted.

## Camera/source associations

### Beartooth Manual 1

The original raster and its own mission KML agree on the plot near longitude -109.8529, latitude 44.9905. The supplied camera positions are approximately 26 km away, near Manual 7's plot. The camera table contains 2,720 rows; its own M300 report has 2,760 aligned cameras. Manual 7's run2 report has 2,720 aligned cameras, reinforcing a different-project/run association, but not proving which project produced the CSV. The current Manual 7 CSV has 2,750 rows; the two CSV photo-ID sets are not identical. Do not simply rename or substitute that table. Reused photo labels do not establish flight identity.

The bad coordinates are present in the current Data Store camera object: a fresh download reproduces its bound SHA256 exactly. This is not a local file-copy error. The known M300 raster belongs at Manual 1's plot; shifting the image toward the cameras would contradict its original field boundary.

### Kremmling 10

The CSV declares EPSG:5070 but stores X/Y near (-106.2755,40.0779): geographic longitude/latitude. Interpreting those coordinates as EPSG:4326 puts the cameras near the raster (nearest camera approximately 11 m from its center), rather than 2,127 km away. This is a useful diagnostic, **not an approved repair**.

The table has 178 rows named `DJI_…`, whereas the source M300 report describes ten RedEdge spectral cameras and 2,740 aligned cameras. The available export is therefore not verified as the M300 mosaic's camera table and strongly resembles an RGB/Mini export. Both platforms are listed in the package metadata. Merely changing the CRS would hide the geometry failure while leaving the source-flight/sensor association unresolved. The fresh Data Store download matches the staged SHA256 exactly.

### Required source exports

Obtain aligned-camera exports from the exact Metashape projects/chunks that produced:

- `beartoothManual_1-08-01-24_M300_ORTHO.tif`
- `kremmling_10-07-11-24_M300_ORTHO.tif`

For each, retain original photo labels, estimated XYZ positions, the actual CRS/WKT and height convention, and the existing Omega/Phi/Kappa and r11…r33 schema. Export the M300 multispectral images, not a Mini/RGB mission or another repeat flight. Include project/chunk and mosaic identity and acquisition timestamps with timezone evidence. Do not infer exposure dates from processing-report creation dates.

Validate spatial overlap, source photo/sensor identity and heights against the matching raster/terrain before rebuilding contracts. A corrected camera table may expose further BRDF limitations; camera repair alone does not guarantee final acceptance. Save reviewed replacements with new provenance; do not overwrite original Data Store inputs as a side effect of investigation.

## Three BRDF failures

The matching camera tables have counts consistent with their reports (Ruby 5,070, Kremmling 22 2,750, MTST 5 2,800), matching coordinate systems and plausible camera-to-terrain heights. This is supporting evidence, not proof of actual orthomosaic contributors or independent calibration. Diagnostic sampled heights are approximately 106–138 m, 103–118 m and 110–128 m respectively, consistent in scale with the report flying heights 114 m, 112 m and 120 m. No gross vertical-offset error was found.

The actual assigned nearest-camera viewing angles are tightly concentrated near nadir. Replay of the actual source-valid, radiometrically eligible first-band fitting population gives:

| Flight | Eligible pixels | Numerical rank | Condition number | Above existing limit | Maximum assigned view zenith |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ruby | 1,620,675 | 3 |3064.268876 |5.7991% |2.9865° |
| Kremmling 22 | 1,178,076 | 3 |2949.599998 |1.8400% |3.4329° |
| MTST 5 | 1,196,484 | 3 |2898.040987 |0.0598% |2.8414° |

The production limit is `1/sqrt(eps_float32)` ≈ 2896.309326. Each matrix has full ordinary numerical rank 3, but only two singular directions pass this conditioning criterion. This is a policy rejection of a poorly conditioned fit, not an assertion that BRDF is physically absent or that there are too few pixels. Millions of mosaic pixels are not independent multi-angle observations of the same targets.

Production kernel evaluation already uses float64. A diagnostic also performs angular conversions in float64; the resulting conditions remain 3064.268842, 2949.599941 and 2898.040895. All still exceed the unchanged limit. A simple precision-switch/retry does not solve these failures. MTST 5 is marginal, but near-threshold status alone is not scientific approval.

### Defensible next steps

1. Recover actual source-image contributors/selection/blend information and matching poses from Metashape, then evaluate whether trustworthy view geometry supports the intended model. Nearest-camera assignment is an explicit operational scenario; it is not recovered contributor identity. Unknown blend contributors cannot be reconstructed from a report plot or mission KML.
2. If that information is unavailable, review the drone BRDF strategy explicitly: a scientifically assessed lower-complexity model, a reviewed numerical-policy change with sensitivity/uncertainty evidence, or consistently omitting unsupported BRDF. These are scientific changes, not automatic input repairs. No alternative was approved or applied here.
3. Do not silently combine topographic-only failures with topo+BRDF completed products under the same treatment label. Any alternate cohort/treatment must be identified in the library and bulk provenance.

These current rank 3 camera-scenario results supersede neither the historical rank1 zero-placeholder investigation nor the need for empirical validation. The older [identifiability investigation](../../../../docs/dev/drone-brdf-identifiability-investigation.md) and [metadata investigation](../../../../docs/dev/photogrammetry-metadata-investigation.md) explain why photo counts, mission plans and inferred view maps cannot certify a blended mosaic's angular observations.

## Additional metadata issues

- Kremmling 10/22 folder names and `Metadata.txt` say June 5; their original M300 product names say July 11. Beartooth1/7 folders say July 29, while original products say August 1. These are unresolved source-date conflicts; no date was silently changed. Obtain original exposure times from the matching project/images or flight log. The linked field spreadsheet could not be accessed through the web tool.
- `mtst_5` is **Montana State Trust lands**, according to its own `Metadata.txt`. The previous local run report's expansion to Mount St. Helens was incorrect and has been corrected.

## Evidence and bounded search

- `findings.json`, `all_flight_position_audit.json`, `original_boundary_audit.json`, `height_audit.json`, `beartooth_1_vs_7_cameras.json`, `brdf_conditioning_replay.json`.
- `fresh_camera_receipts.json` and `fresh_camera_exports/`: independent re-downloads of the two suspect Data Store camera objects, with matching SHA256.
- `report_receipts.json`, `reports/`, `metadata_receipts.json`, `metadata/`: six original reports and small original flight metadata/KML/available SD-card CSVs. Report page 2 of Kremmling 10 and Manual 1 was rendered and visually checked.
- Original-year paired camera listings and original-package inventories each expose only the known suspect camera table; no replacement was found in the inspected source/Metadata/output collections. Root/nearby collection listings are retained. This does not prove the correct project/export is unavailable elsewhere.

Source reports: [Manual 1](reports/beartoothManual_1-07-29-24-ExportPackage/beartoothManual_1-08-01-2024_M300_report.pdf), [Manual 7](reports/beartoothManual_7-07-29-24-ExportPackage/beartoothManual_7-08-01-24_M300_run2_report.pdf), [Kremmling 10](reports/kremmling_10-06-05-24-ExportPackage/kremmling_10-07-11-24_M300_report.pdf), [Kremmling 22](reports/kremmling_22-06-05-24-ExportPackage/kremmling_22_2-07-11-2024_M300_report.pdf), [MTST 5](reports/mtst_5-07-17-24-ExportPackage/mtst_5-07-17-24_M300.pdf), [Ruby](reports/AOP-Ruby-08-14-23-ExportPackage/AOP-RUBY-08-14-23_report.pdf).

Reproduce read-only local diagnostics from the repository root with the project Python and `MPLCONFIGDIR=/private/tmp/spectralbridge-mpl-cache`: run `audit_positions.py`, `audit_heights.py` and `replay_brdf_conditioning.py` in this directory as scripts. They use the retained local staged snapshot; they do not run production corrections or write Data Store objects.
