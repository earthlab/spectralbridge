# Local campaign run — 2026-12-04

All 43 manifest flights were attempted locally. **38 completed; five did not pass the configured scientific/source checks.** The campaign remains incomplete. Full bulk/library closeout and Data Store delivery were correctly withheld. No incomplete campaign was delivered as complete.

The successful outputs occupy approximately 17 GiB together with retained failed-flight artifacts at:

`/private/tmp/spectralbridge-drone-campaign-20261204/execution/drone_2023_2024_calibrated_v1/90a2a872b2796d70`

The completed 35 crown-overlapping flights contain 320,663 native rows and 320,663 OLI rows in their individual polygon products. MRS1, MRS2 and CW1 completed with explicit no-crown-overlap status, retaining raster/QA products without invented crown spectra. These counts describe per-flight tables; merged libraries have not been assembled.

## Independent application verification

All 38 completed flights pass independent row-window checks of native→affine OLI translation→supplied percent brightness gain→stored decoding, including exact finite/NoData support. All available native and OLI crown rows match their backing raster coordinates in physical reflectance within the recorded tolerance. Checked 374,007,295 pixel-band observations; maximum absolute physical-reflectance discrepancy 7.8210021e-06. This verifies implementation, not independent calibration accuracy. Scientific QA cautions remain.

## Failures retained

| Flight | Cause |
| --- | --- |
| Ruby (2023) | Insufficiently conditioned BRDF angular design; condition approximately 3064.27, stable rank 2. |
| Kremmling 22 (2024) | Insufficiently conditioned BRDF angular design; condition approximately 2949.60, stable rank 2. |
| MTST 5 (Montana State Trust lands) (2024) | Insufficiently conditioned BRDF angular design; condition approximately 2898.04, stable rank 2. |
| Beartooth Manual 1 (2024) | Declared camera positions are 26.18–26.33 km horizontally from raster pixels. All candidate zenith angles exceed the configured 85° maximum. |
| Kremmling 10 (2024) | Declared camera positions are 2127.13–2127.27 km horizontally from raster pixels. All candidate zenith angles exceed the configured 85° maximum. |

No source coordinates, vertical offsets, masks, BRDF thresholds or coefficients were changed to force acceptance. Failed-flight original/native/topographic artifacts and model diagnostics are retained. Compact evidence is under `local_failure_evidence/`; full details and source hashes are in `local_execution_summary.json`.

## Workflow fix and restart

The initial attempt exposed strict final-output reconciliation rejecting documented no-crown flights. The campaign now explicitly opts into `allow_no_polygon_overlap=True`; public default remains strict. Missing rasters/QA, failed requested corrections and unsupported models still fail. Four targeted completion regressions and the two real-producer integration cases passed. The updated real pilot passed independent checks before the final campaign attempt. Earlier attempts remain preserved.

## Investigation follow-up

The [five-flight investigation](failure-investigation/README.md) traces two failures to source camera associations and reproduces the other three conditioning rejections. A CRS-only repair is not sufficient for Kremmling10 because the camera/sensor export remains mismatched. The user requested investigation; the user subsequently selected the successful 38-flight cohort.

## Resume

`run_local_campaign.py --work /private/tmp/spectralbridge-drone-campaign-20261204/execution` reuses valid source/processing checkpoints. Resolve the actual camera/source associations and supported BRDF strategy before promoting a full campaign. Any source/scientific changes require rebound contracts and a current pilot. The user explicitly selected the successful 38-flight subset on 2026-12-04. Its bulk/library assembly and verified delivery are complete; see [successful cohort](SUCCESSFUL_SUBSET.md). The original 43-flight attempt remains preserved and incomplete.
