# Successful drone cohort bulk run — 2026-12-04

Bulk analysis and both intentional half-diameter crown spectral libraries are complete for the user-selected **38 successful flights from the original 43-flight attempt**. The five failed flights are excluded explicitly; the original incomplete run and its source products remain unchanged. **Data Store delivery is complete and verified.** All 2,073 product/metadata objects passed full remote SHA256 readback; the completion receipt was uploaded and independently read back last.

## Results

- Bulk accepted 38 flights, recorded 5 rejected sources and processed 74,801,459 raster observations using bounded reads and compact sufficient statistics.
- Native and OLI crown spectral libraries each contain 320,663 rows from 35 crown-overlapping flights. MRS1, MRS2 and CW1 remain in raster analysis and the coverage ledger without invented crown observations.
- All 15 global candidate fits reproduce the supplied registry coefficients composed with NIWO-derived brightness gains within the recorded verification tolerance. These are application-verification diagnostics, not independent empirical calibration or evidence of sensor interchangeability. The bulk site fields retain canonical plot identities, not newly inferred regional groupings.
- Normal bulk produced no pixel-scale Parquet cache. The largest compact analysis Parquet has 2,828 rows. The merged polygon libraries are intentional scientific datasets.
- Existing source/scenario scientific QA cautions and finite reflectance extremes are retained. No correction threshold, mask, source CRS or height assumption was changed to force acceptance.

## Excluded flights

| Flight | Exclusion reason |
| --- | --- |
| Ruby 2023 | BRDF conditioning unsupported |
| Beartooth Manual 1 | Source camera/raster association mismatch; no eligible geometry pixels |
| Kremmling 10 | Source camera CRS/sensor association mismatch; no eligible geometry pixels |
| Kremmling 22 | BRDF conditioning unsupported |
| MTST 5, Montana State Trust lands | BRDF conditioning unsupported |

See [failure investigation](failure-investigation/README.md) for source evidence and unresolved metadata dates.

## Local products

Selected cohort signature: `7e506408727faa7ce0fb7a4e690c607b2102b85d7c9a096657e98e981f5e4d2c`.

Run directory:

`/private/tmp/spectralbridge-drone-campaign-20261204/execution/drone_2023_2024_successful38_of43/7e506408727faa7c`

- `bulk_products/spectral_library/drone_native_polygon_spectral_library.parquet`
- `bulk_products/spectral_library/drone_oli_polygon_spectral_library.parquet`
- `bulk_products/spectral_library/flightline_coverage.json`
- `bulk_products/analysis/`: compact statistics, pooled/balanced/per-flight/per-site/LOSO evidence, spectral-library summaries and QA/reports.
- `flight_products/`: durable byte-identical individual-product delivery copies. Bulk read the immutable original sources; historical source paths remain provenance.
- `input_metadata/cohort_membership.json`: user selection, all exclusions and parent 43-flight identity.
- `input_metadata/subset_verification.json`: actual population, table and affine-equation checks.

## Data Store delivery

Destination:

`i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/drone_2023_2024_successful38_of43_campaign_294e99eebca23e98`

Planned payload: 2,069 objects / 17,363,479,318 bytes, plus generated transfer manifests and the completion receipt. Every object is checksum-uploaded and read back for local SHA256 comparison. Completion is certified only when `completion/campaign_complete.json` is uploaded and independently read back. This delivery passed those checks. The final certificate is saved in `successful_subset_delivery.json`; `successful_subset_remote_receipt.json` preserves the full verified object list.

## Reproduce or resume

From the matching repository and environment:

```bash
MPLCONFIGDIR=/private/tmp/spectralbridge-mpl-cache .venv/bin/python provenance/drone-campaign/2026-12-04/run_successful_subset.py --work /private/tmp/spectralbridge-drone-campaign-20261204/execution
```

For an interrupted delivery, use `--upload-only --client /tmp/spectralbridge-gocmd-20261130/gocmd` with the same command; do not rerun analysis while delivery is active. The delivery helper reuses identical remote files and requires full readback before publishing completion.

Eleven focused subset/post-translation tests pass, including real producer→selected cohort→bulk/library and byte-identical delivery preparation. Independent actual-output checks confirm 38 accepted / 5 excluded, 35 library-source flights, 320,663 rows per library and all 15 candidate affine relations. Ruff and documentation links pass. See `successful_subset_result.json`, `successful_subset_verification.json` and the final delivery and remote-receipt records.

Completion receipt:

`i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/drone_2023_2024_successful38_of43_campaign_294e99eebca23e98/completion/campaign_complete.json`
