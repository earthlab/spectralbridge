# NIWO masked post-OLI brightness pilot — 2026-12-03

**Pilot completed and independently verified.** Execution used real staged
CyVerse source bytes on the local host through `run_vm_campaign()` and its real
producer, correction, extraction and QA stages. This was not a remote VM run.
No full campaign, remote upload or publication was performed.

The selected flight is `AOP_MRS2_20230814`, from
`AOP-MRS2-08-14-23-ExportPackage`. It uses the established original-vendor alpha
recipe, explicit DN/32768 physical decoding, original-year camera scenario,
same-package surface, preserved 10% relative-visible dark-pixel mask and
fractional AOP-derived affine registry. The supplied JSON is unchanged; gains
apply after OLI translation, before ×10,000 raster storage. Parquet values are
fractional reflectance. Native corrected pixels are byte-identical to the
November 30 matched masked no-brightness baseline.

Final run signature:
`ea6db6b95c808886a2f3e03ea35066dedba2324c41413a94dca4a6d7ef4dc5cb`.
Full raster/table outputs remain at the absolute local `run_root` recorded in
[evidence/campaign_result.json](evidence/campaign_result.json); only compact
records and QA figures are copied here.

## Verification

- All ten BRDF fits have `VALID` numerical status; topographic and BRDF correction,
  camera geometry, processing mask and requested brightness application are
  recorded as applied. Overall scientific QA remains **caution**, not approval.
- All **3,093,847 valid pixels in each of five target bands** match independent
  double-precision evaluation of the affine translation followed by the supplied
  percent gain. Maximum absolute fractional error: **1.12e-7**. Every validity
  mask and NaN NoData location matches the baseline; no clipping is introduced.
- Every one of the **3,093,847 unique, ordered Parquet rows** agrees with its
  raster location after decoding ×10,000 storage; maximum fractional error
  **4.47e-8**. The raster's native correction hash matches the masked baseline.
- A second execution reused correction and translation. Modification times and
  sizes of all six raster/table artifacts stayed unchanged. See
  [restart verification](restart_verification.json).
- Header, sidecar and returned brightness records agree; current-pilot gates
  verify implementation, source/calibration/mask declarations and registry.
- **62 focused tests pass**, including real-producer mocked-datastore pilot/reuse,
  invalid contracts, mask identity, brightness arithmetic, QA storage-scale
  invariance, QA summaries and notebook compilation. Ruff, docs links, API
  generation and AI-transparency generation pass.

The translation QA figure was visually inspected after correcting its native /
×10,000 target unit mismatch. Both axes and comparison summaries now use
fractional reflectance, and the additional draft brightness gain is explicit.
The pre-existing native QA panel still displays stored native numeric values
under generic reflectance labels and has annotation overlap; a follow-up is
recorded in the work queue. Use the decoded translation QA and independent
verification for physical-unit interpretation of this pilot.

## Limits and full-campaign decision

The provider labels the values **draft**, derived from 23 NIWO ROIs, and this
pilot does not independently validate agreement with HLS or establish validity
at other sites/dates. The 10% mask is a dark-pixel proxy, not verified shade.
Unknown actual camera contributors, the operational vertical-datum scenario
and existing affine-registry cautions remain visible. Only OLI is selected;
OLI-2 does not silently inherit these gains. A full campaign still needs an
explicit applicability choice and complete per-flight source/geometry/mask
contracts, followed by its existing pilot/completeness gates.

## Reproduce with the existing local staging

Run from the checkout root:

```bash
MPLCONFIGDIR=/private/tmp/spectralbridge-mpl-cache .venv/bin/python \
  provenance/drone-calibration-translation/2026-12-03/niwo-brightness-pilot/run_pilot.py \
  --staging /private/tmp/spectralbridge-mrs2-baseline-20261130/staged \
  --original /private/tmp/spectralbridge-mrs2-baseline-20261130/originals/AOP-MRS2-08-14-23-ExportPackage/AOP-MRS2-8-14-23-M300_ORTHO_georef.tif \
  --mask /private/tmp/spectralbridge-mrs2-pair-20261130/masks/relative-visible-10pct.tif \
  --masked-baseline /private/tmp/spectralbridge-mrs2-pair-20261130/execution/masked10_null_result.json \
  --work /private/tmp/spectralbridge-mrs2-pair-20261130/execution

MPLCONFIGDIR=/private/tmp/spectralbridge-mpl-cache .venv/bin/python \
  provenance/drone-calibration-translation/2026-12-03/niwo-brightness-pilot/verify_pilot.py \
  --report /private/tmp/spectralbridge-mrs2-pair-20261130/execution/niwo_brightness_pilot_result.json \
  --baseline /private/tmp/spectralbridge-mrs2-pair-20261130/execution/masked10_null_result.json \
  --output provenance/drone-calibration-translation/2026-12-03/niwo-brightness-pilot/evidence
```

The production notebook appends the corresponding portable VM pilot cell,
using its configured `WORK`, authenticated backend and inventory. Original
source and mask bytes must be available; no fallback source repair is performed.

## Subsequent applicability clarification — 2026-12-03

After this pilot, the user clarified: NIWO is the calibration site and the
brightness values are intended generally across drone analyses. This resolves
the application-scope decision above. The campaign notebook now carries that
shared selection/declaration across flight templates. The frozen pilot records
retain their original wording and hashes; independent validation, supported
sensor/band mapping, per-flight source/mask contracts and QA remain distinct
from intended general use.
