# Verified drone Data Store locations — 2026-11-30

Authenticated, read-only GoCommands listings confirmed the paths below. No imagery or camera contents were downloaded and no remote objects were changed.

Base collection: `i:/iplant/home/shared/earthlab/macrosystems/field-data/output`

| Year | Raster/H5/terrain collection | Camera CSV collection | Packages | Cameras located |
| --- | --- | --- | ---: | ---: |
| 2023 | `summer-2023-10cm-10k/<ExportPackage>/` | `summer-2023/<same ExportPackage>/` | 17 | 17 |
| 2024 | `summer-2024-10cm-10k/<ExportPackage>/` | `summer-2024/<same ExportPackage>/` | 26 | 26 |

All 43 derivative packages have nonempty files at these exact per-package names:

- `NEON_D13_NIWO_test_aligned_orthomosaic.h5`
- `aligned_orthomosaic.tif`
- `aligned_slope.tif`
- `aligned_aspect.tif`
- `aligned_dem.tif` (located candidate; physical height/grid/datum not validated)

The exact 43 camera filenames and complete remote paths for every file are in `notebook_paths.json`. Camera tables are in the original-year collections; none are in the 10cm/10k derivative package listings. All 43 package identities also match valid entries in the bundled acquisition manifest (see `manifest_matches.json`). This is a location/manifest-association result, not calibration or camera-content validation.

## Exceptions and scope

- `CW1-08-08-23-ExportPackage` contains `CW1-8-16-23-camera-locations.csv`: the folder date is `2023-08-08` while the camera filename date is `2023-08-16`. Verify association/timing; neither name supplies an authoritative acquisition clock.
- The original `summer-2023/CW1-08-08-23-ExportPackage/` lacks `aligned_orthomosaic.tif`; its derivative package **does** contain it. Keep the notebook raster root on `summer-2023-10cm-10k`.
- Camera spelling/case/date formatting varies (for example Ruby capitalization and underscores in beartooth6/7 names). The catalog records exact filenames; do not construct them by changing the folder suffix.
- Four AOP packages also exist directly under `output/`. They contain terrain/orthomosaics, including `main_dtm.tif`, but no top-level camera CSV or H5 in these listings. They are not the default notebook raster/camera roots.
- `other-10cm-10k/Table_mountain-ExportPackage/` contains another H5/orthomosaic/terrain set. It is outside the notebook's 2023/2024 source mapping; no top-level camera CSV was found there. Nested `input/` contents were not inspected.

Processed output parent exists: `i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/`.

## Polygon and local notebook assets

The notebook currently selects the tracked repository asset `Datasets/niwot_aop_polygons_2023_12_8_23_analysis_ready_half_diam.gpkg`, the tracked `src/spectralbridge/data/drone_field_manifest.csv`, and the tracked physical-unit registry `provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json`.

The configured polygon layer is the Niwot AOP layer. The Data Store also contains campaign UAS polygon candidates under `i:/iplant/home/shared/earthlab/macrosystems/field-data/analysis_ready_polygons/`, including `uas_polygons_4_22_2025_analysis_ready_meb_manual_fix_2024_half_diam_poll_IDs.gpkg` and related GeoJSON files. These are different datasets; their coverage/equivalence was not checked, and the notebook polygon selection was not silently changed. Review the appropriate UAS layer before whole-campaign polygon extraction.

## Reproduce the offline catalog

```bash
python3 scripts/build_drone_location_catalog.py \
  provenance/drone-datastore-locations/2026-11-30/listings \
  provenance/drone-datastore-locations/2026-11-30/notebook_paths.json \
  --verification-date 2026-11-30
```

The listing snapshots cover 90 package collections (43 original, 43 derivative, 4 top-level AOP), four year roots, the output root, and the separately noted additional collections. Their SHA-256 hashes and client version are recorded in `verification_manifest.json`. Listing presence does not establish byte integrity, input science validity, CRS, alignment, vertical datum, or approved processing policy.
