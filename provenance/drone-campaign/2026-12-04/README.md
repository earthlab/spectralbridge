# Drone campaign readiness — 2026-12-04

Current status: all43 attempted locally,38 complete and five failed. The [failure investigation](failure-investigation/README.md) identifies two source-camera mismatches and three model-conditioning rejections. The original full-manifest run remains incomplete; prepared contracts alone do not establish correct source association. The user-selected [successful 38-flight subset](SUCCESSFUL_SUBSET.md) has now completed bulk/library assembly and verified Data Store delivery.

All 43 manifest flights have prepared source-bound contracts. Each retains its own original raster CRS/grid, H5 wavelengths, camera metadata, terrain and byte hashes. Processing uses the common configured NIWO-derived five-band OLI brightness adjustment; NIWO metadata is not copied to other flights.

Use the focused `examples/drone_cyverse_all_flights.ipynb` from this matching checkout on the production VM. Set WORK to persistent storage, enable REMOTE_READS, then PREPARE_CONTRACTS. Run the configured Goldhill pilot and inspect its correction/model and translation QA. Enable PILOT_QA_REVIEWED after inspection, then RUN_ALL. The notebook completes all flights before compact bulk analysis, crown library assembly and automatic verified delivery (`DELIVER_COMPLETE_CAMPAIGN=True`). All execution switches initially remain False.

The local prepared snapshot is `/private/tmp/spectralbridge-drone-campaign-20261204/execution`. It is temporary local storage, not a deployed VM. `refresh_from_staged.py` rebuilds contracts from the authenticated downloaded bytes; `run_current_pilot.py` runs the real pilot and `verify_current_pilot.py` independently checks it. Production preparation is provided by `scripts/drone_vm_prepare.py`; bulk/library closeout by `scripts/drone_vm_closeout.py`.

## Verified evidence

- `prepared_flight_contracts.json`: all 43 flights; 17 originals EPSG:26913 and 26 EPSG:5070.
- `standard_processing_policies.json`: explicit source decoding, camera scenario and hash-bound metadata interpretations.
- `current_pilot_evidence/verification.json`: Goldhill passed all five bands over 6,177,148 valid pixels each; maximum absolute physical-reflectance discrepancy below 0.000002. All ten BRDF fits VALID. Scientific QA remains caution.
- Native and OLI polygon tables each contain 143,105 independently checked rows. Actual completed pilot products pass bulk preflight. Offline regression tests cover full producer→library→compact bulk→summary and verified-delivery gates.
- Combined AOP/UAS half-diameter sources contain 7,393 disjoint crowns with source hashes and original attributes. MRS1, MRS2 and CW1 have no supplied crown overlap; no spectra are invented for those flights.

## Completion and limitations

A subsequent local run attempted all 43 flights: **38 completed and five failed scientific/source checks**. The user subsequently selected the 38 successful flights; their bulk/library assembly and verified Data Store delivery are complete in a separate cohort. See [local run details](LOCAL_RUN.md). The prepared workflow delivers individual products, bulk results, both intentional native/OLI spectral libraries and exact input metadata. It verifies uploaded objects and writes the completion receipt last. It never uploads raw staging as processed products.

The declared Metashape decoding, nearest-camera geometry, zero added height offset and dark-pixel proxy mask remain explicit operational assumptions. Mosaic contributors, vertical-datum accuracy and independent cross-site calibration accuracy remain unverified. Numerical application checks do not establish empirical calibration accuracy. Native QA display limitations remain tracked in the work queue.
