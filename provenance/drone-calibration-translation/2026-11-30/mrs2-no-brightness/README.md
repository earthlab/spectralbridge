# MRS2 no-brightness calibration baseline

**Processing and upload complete: all ten BRDF bands valid; all 45 uploaded objects verified by checksum readback.**

The BRDF failure came from invalid transparent bright pixels entering through a legacy export that lost its alpha role. The road is retained. A fresh source prepared from the original declared alpha, before interpolation, completed topo/BRDF, OLI/OLI2 translations, full Parquets and QA with no brightness correction and no dark-pixel mask. No QA threshold was relaxed. Original images and failed trials remain unchanged.

See [the diagnosis](diagnosis/REPORT.md), [comparison figure](diagnosis/brdf_source_comparison.png), original_alpha_contract.json, preparation_history.json and alpha-aware-execution/. Source decoding is required unit interpretation and is not a brightness calibration. Native decoding is in its ENVI header; translated outputs store fraction×1000.

The camera scenario retains caution about unknown actual mosaic contributors and independent height/field accuracy. Passing the numerical BRDF checks does not independently validate physical correction efficacy. Scene heterogeneity, including the road, remains a scientific limitation of a global mosaic fit.

The explicit original-source recipe can be run on the VM via the appended MRS2 cell in examples/drone_cyverse_production.ipynb. No hand-written gain/offset or inferred eleventh-channel role is used. The original alpha must be declared; it is not guessed from its index or numeric distribution.

Delivery: `i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/mrs2_no_brightness_20261130_calibration_baseline_018b7a23750a5420`. See [upload receipt](datastore_upload_complete.json) and [completion record](campaign_complete.json).
