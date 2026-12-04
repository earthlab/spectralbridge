# Four real drone flight tests — 2026-11-30

**Status: all four completed; zero blocked or failed stages.**

Executed locally with actual checksum-bound CyVerse source files through the same public producer called by the VM notebook. Linux VM execution remains a deployment check. All original sources were preserved; no remote outputs were written.

| Flight | Region/year | Native rows (each translated table has the same count) | Result |
|---|---|---:|---|
| SPR1-06-28-23-ExportPackage | Southern Rockies2023 | 1,978,781 | complete |
| kremmling_2-06-05-24-ExportPackage | Southern Rockies2024 | 1,196,476 | complete |
| mtst_13-07-16-24-ExportPackage | Northern Rockies2024 | 1,196,516 | complete |
| sistersRanger_14-06-25-24-ExportPackage | Cascades2024 | 1,194,253 | complete |

Each flight completed identity brightness, camera geometry, topographic correction, BRDF correction, both OLI/OLI-2 translations, three full-flight Parquets and required PNG/JSON QA. The eight translated ENVI products use the existing `*_micasense_translated_to_{oli,oli2}_envi` names and stored fraction×1000 convention.

**Independent verification:** all55,660,260 finite translated band values match native decoding plus registry affine arithmetic within float32 tolerance; all translated NoData masks and native grids match. Original staged source hashes remain unchanged. Rerunning all four reuses corrected/translated core images with unchanged SHA-256 and modification times. See `execution_summary.json`, `execution/independent_verification.json` and per-flight execution evidence.

**Configuration fix:** settings are now shipped in `four_flight_test_settings.json` and bound by `scripts/drone_test_settings.py`. Original vendor mosaics were downloaded to measure the historical per-band min/max normalization. SPR1 has nonzero offsets in all ten bands; MTST has nonzero offsets in its first two bands. Those inverse coefficients precede the established calibrated Metashape DN/32768 interpretation, then gain1/offset0 brightness. This does not assume a universal division by10000.

The declared source convention reuses the earlier source-encoding decisions; independent field accuracy remains unverified. Full residual distributions and original file SHA/remote identities are retained in `source-lineage/`. SPR1 retains historical resampling/alpha-boundary discrepancies; upstream files were not repaired or relabelled.

**Geometry and QA:** the explicit nearest-position camera scenario uses same-package DEM/camera-Z heights with zero added vertical offset. Actual mosaic contributors and independent datum certification remain unverified; QA correctly reports `caution`, not an absence of these limitations. The existing QA renderer warned about extreme deltas (SPR14030, Kremmling25, MTST7, Sisters66 excluded from that plot). The full rasters remain unchanged and these warnings are not erased by software completion. Source H5 wavelength labels including862nm are retained; actual source-to-registry mappings/tolerances are recorded in translation provenance.

**Run on the VM:** open `examples/drone_cyverse_identity_test.ipynb` from the matching checkout at repo root. Set persistent `WORK` and the authenticated `gocmd` executable. The cells stage exact inputs, verify every configured source SHA, automatically bind JSONs and execute all four real flightlines. The fractional registry path is supplied. Full extraction avoids the Niwot-only polygon file. Re-run unchanged cells to resume; test products cannot approve a production pilot or publish a verified campaign.

For a previously staged local mirror:

```bash
python scripts/run_drone_identity_test.py \
  --catalog provenance/drone-datastore-locations/2026-11-30/notebook_paths.json \
  --staging /path/to/staged-package-folders \
  --settings provenance/drone-identity-integration/2026-11-30/four_flight_test_settings.json \
  --work /path/to/persistent-test-work \
  --manifest src/spectralbridge/data/drone_field_manifest.csv \
  --registry provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json
```

Large local rasters/Parquets are outside the repository at `/private/tmp/spectralbridge-four-flight-execution-20261130`; temporary local storage is not an archive. The compact evidence/settings here persist with the checkout. The four exact-source settings do not automatically approve or configure the remaining39 packages.

Earlier intake and reconciliation files are retained as history; this execution report supersedes their incomplete status.
