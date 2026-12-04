> **Current status: all four real full-chain tests completed locally, including restart verification.** See [the execution report](EXECUTION_REPORT.md). The earlier intake-only observations below are retained as history. The VM notebook now binds shipped settings automatically.

> Correction after tracing prior work: the blanket clock/geometry/calibration
> blocker wording below describes the initial incomplete audit, not missing
> algorithms. UTC was already established; source decoding and camera scenarios
> are implemented. See [the reconciliation](prior_work_reconciliation.md) and
> [corrected intake](reconciled-intake/cohort_intake.json). The remaining task is
> binding these four legacy files to the applicable existing settings. No full
> real-flight completion is claimed.

# Four-flight identity-brightness test — 2026-11-30

Status: **real intake passed; full real-flight run blocked before corrections**.
No translation, Parquet or final QA success is claimed. No remote files changed.

The user selected one flight per available region/year combination:

| Region/year | Source package | Camera rows |
|---|---|---:|
| Southern Rockies 2023 | SPR1-06-28-23-ExportPackage | 1950 |
| Southern Rockies 2024 | kremmling_2-06-05-24-ExportPackage | 2650 |
| Northern Rockies 2024 | mtst_13-07-16-24-ExportPackage | 2730 |
| Cascades 2024 | sistersRanger_14-06-25-24-ExportPackage | 960 |

See `cohort_intake.json` for measured camera counts, original remote paths,
SHA-256 hashes and sizes. Per-flight source recipes record the complete retained
TIFF/H5 equality check, wavelength/FWHM metadata and strict slope/aspect grids.
All four preparations passed. Camera CSVs passed the existing CRS/count/rotation
parser; that parser explicitly does not certify height datum or actual mosaic
contributors. Source inputs were downloaded using authenticated GoCommands
v0.12.5 with checksum verification and were not edited. Large local sources and
prepared rasters remain outside the repository under `/private/tmp` and are not
persistent VM assets; the notebook stages its own persistent copies.

Each `identity_brightness.json` is bound to its original H5 SHA-256 and actual
wavelength order. Gains are 1 and offsets 0. `REVIEWED` refers to the deliberately
selected identity operation, **not** measured calibration; `purpose` is
`SOFTWARE_INTEGRATION_TEST_ONLY` and this status survives native radiometry
metadata. The VM runner requires `scope='integration_test'`, rejects these
stand-ins for ordinary pilots/campaigns, and prohibits publishing test reports
as verified campaigns.

All four source encodings remain UNRECOGNIZED by the existing typed/sidecar/
checksum registry. Identity brightness cannot establish their physical scale or
recover historical per-band normalization. Existing three-site normalization
research is not automatically transferable to these four flights. Explicit
camera assignment, shared height-datum evidence and acquisition-clock conventions
also remain execution-contract requirements. The retained source wavelength
metadata include 862 nm; no wavelength was silently relabeled.

Reproduce intake from repo root after staging original basenames in package
folders:

```bash
python scripts/drone_integration_cohort.py \
  --catalog provenance/drone-datastore-locations/2026-11-30/notebook_paths.json \
  --staging /path/to/staged \
  --output /path/to/intake
```

Run `examples/drone_cyverse_identity_test.ipynb` on the VM to stage, audit and,
once evidence-backed source/geometry/clock contracts are supplied, execute the
four isolated full-chain tests. A controlled synthetic full-chain regression
separately checks identity brightness, topo/BRDF, both translations, full Parquet,
QA, naming, physical-unit arithmetic and restart behavior. It does not replace
real-flight completion.
