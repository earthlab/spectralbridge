# Run a remote drone campaign through bulk production

!!! note "Current camera-aware VM entry point"
    Use [the VM production notebook](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_production.ipynb)
    for the current camera/brightness/translation workflow, or its isolated
    [four-flight identity test](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_identity_test.ipynb).
    Begin with [established settings](drone-processing.md#start-here-reuse-the-established-settings):
    UTC manifest timing, typed source decoding and camera geometry policies
    already exist. Older research runs retain their recorded experimental
    status; they do not imply those features are unimplemented.


Use this workflow when the authoritative drone ExportPackages live in a remote
collection and the goal is one complete, restartable campaign plus compact bulk
results. SpectralBridge owns remote inventory, H5 staging, per-flight producer
checkpoints, producer-to-bulk validation, population analysis, interpretation,
closeout packaging, and optional verified upload.

The default CyVerse adapter uses the existing `gocmd` configuration. Install and
authenticate `gocmd` before starting; SpectralBridge does not collect passwords
or run interactive credential setup inside scientific functions.

## Historical cloud notebook and bulk workflow

The preserved root `Drone_2023_2024_Cloud_Production.ipynb` works with
`scripts/drone_cloud_workflow.py` for the historical recovery workflow on `summer-2023-10cm-10k` and
`summer-2024-10cm-10k` collections. It inventories both years, downloads each
package's original TIFF/H5/terrain, verifies ten retained TIFF bands against
all H5 values in bounded windows, runs the individual producer, gates bulk on
complete readiness, summarizes compact results, and optionally uploads both
flight products and compact bulk outputs with transfer checksum verification.

Copy the repaired repository checkout with the notebook to your container and
install it into the notebook kernel. The notebook checks for the drone spatial
repair before processing. A checkout without that repair is intentionally
blocked. The earlier spatial repair has been recovered from the GitHub Desktop stash;
transfer or commit/push these local changes before using a fresh cloud clone.

Review the configuration cell before setting `RUN=True`; uploads default off.
For a one-flight integration check, set `TEST_PACKAGE` to the exact package
name (for example `AOP-Ruby-08-14-23-ExportPackage`) and use a separate run ID.
This explicit subset is recorded as a test; return `TEST_PACKAGE=None` for the
complete two-year campaign.

Keep the run ID and persistent work directory fixed on restart. Inputs remain
local by default to preserve checkpoint fingerprints; optional cleanup trades
storage for renewed downloads/preparation. Source files are never edited.
Uploads resume only within the run's dedicated result collection and may
replace changed files there. Source collections are separate.

This explicit ten-band recipe does not identify an omitted eleventh channel or
resolve package/manifest acquisition-date differences. It records those
limitations with source hashes and preserves existing terrain masks. Variable
view angles, unmatched retained values or ancillary grid mismatches stop the
flight rather than receive guessed repairs. Review scientific QA before
promoting recovered results.

## Production call

```python
from spectralbridge import run_drone_bulk_production

result = run_drone_bulk_production(
    source=(
        "i:/iplant/home/shared/earthlab/macrosystems/field-data/output/"
        "summer-2023-10cm-10k"
    ),
    years=[2023, 2024],
    work_dir="/home/jovyan/data-store/SpectralBridge_Drone_2023_2024",
    upload_results=True,
)

result.summary()
```

Inventory alone does not download an H5:

```python
from spectralbridge import inspect_drone_collection

inventory = inspect_drone_collection(
    "i:/iplant/home/shared/earthlab/macrosystems/field-data/output/"
    "summer-2023-10cm-10k",
    years=[2023, 2024],
    inventory_output_dir="campaign_state",
)
print(inventory.to_dict()["counts"])
```

The inventory recursively identifies ExportPackages, requires one source H5 per
package, preserves the package path, derives the producer flight stem, resolves
the bundled field manifest with separator-tolerant identifiers such as `SPR-1`,
`SPR1`, and `SPR_1`, and records local/bulk readiness. Arbitrary outer batch
directory names never become scientific identity.

Requested years control discovery, not merely filtering. A source without a
standalone year token is treated as a campaign root and scanned recursively. A
year-specific source such as `summer-2023-10cm-10k` deterministically resolves
the corresponding sibling name for every requested year and records unavailable
siblings instead of silently dropping that year. When collection names do not
follow that convention, bind them explicitly in Python:

```python
sources = {
    2023: "i:/.../reviewed-2023-exports",
    2024: "i:/.../second-season-final",
}

result = run_drone_bulk_production(
    source=sources,
    years=[2023, 2024],
    work_dir="/home/jovyan/data-store/SpectralBridge_Drone_2023_2024",
)
```

Inventory JSON records the requested source, resolved source roots, resolution
strategy, manifest flights, discovered and eligible packages, and missing
expected identities for each year.

## Producer-to-bulk gate

After each `run_drone_pipeline()` call, the campaign invokes
`validate_bulk_ready_flightline()`. That function calls the same
`discover_completed_flightlines()` implementation used by `run_bulk_pipeline()`.
The flight is complete only when discovery finds exactly one canonical identity,
classifies it as accepted, finds a requested translation pair, and marks that
pair regression-eligible. Missing `spectralbridge_flightline.json`, invalid
products, duplicate identity, incompatible bands, and incomplete pairs fail at
the producer boundary rather than hours later in population analysis.

The default completeness policy is strict. For each requested year,
SpectralBridge requires every valid dated manifest flight to have one eligible
remote package and one canonically validated bulk-ready result. An unresolved
collection, an entirely undiscovered expected year, a missing H5, a duplicate,
or a failed flight makes that year and the campaign incomplete. A year is
legitimately empty only when the selected manifest contains no valid dated
flight for it. The per-year state remains in the inventory and campaign result
even when strict mode raises before bulk. Set
`require_complete_campaign=False` only for a deliberately partial analysis.

## Restart and disk behavior

Each remote package has an independently persisted state under `work_dir/state`.
On restart, a flight that still passes the canonical bulk gate is reused. A
failed flight is retried from its valid staged H5 and any restart-safe producer
stages. No duplicate canonical flight is created.

Expanding a run from one year to multiple years does not invalidate earlier
outputs. The newly resolved inventory points each earlier package at the same
`flight_outputs/<flight_stem>` directory, and reuse occurs only after that
directory passes the current canonical bulk validation. New-year packages alone
are downloaded and processed. Before population analysis, bulk discovery must
recover exactly the combined set of validated reused and newly processed
identities.

By default the runner stages one H5, validates its remote size (and checksum when
available), processes it, proves the completed flight is bulk-ready, and removes
only that exact staged source H5. Its canonical output retains the restartable
working H5 and scientific products. Failed flights keep their staged source for
diagnosis and retry. Use `DroneCampaignConfig(cleanup_inputs=False)` for local
raw retention.

## Bulk and result semantics

The normal campaign calls `run_bulk_pipeline()` with no spectral library and
with spectral-library plotting disabled. It then calls
`summarize_bulk_results(..., config=BulkResultsConfig(), make_figures=True,
make_report=True)` for normal compact bulk interpretation. The similarly named
`make_summary_plots` bulk argument belongs only to the optional polygon
spectral-library workflow.

Drone Landsat-like products remain same-source coefficient applications. Their
fits and LOSO artifacts are application-verification diagnostics, not independent
empirical calibration, and must not be fed back into the production registry.

After local analysis succeeds, `work_dir/results/` receives a deterministic,
versioned closeout directory. It contains campaign inventory/status, package and
Git provenance, bulk catalogs, census, sufficient statistics, coefficients,
per-flight/per-site/balanced/LOSO results, figures, reports, and a SHA-256
manifest. It excludes downloaded H5s, temporary data, DuckDB scratch/cache data,
and diagnostic pixel samples. With `upload_results=True`, that one directory is
uploaded beneath the campaign root or common parent of resolved year
collections. Existing remote destinations are never
overwritten; an equivalent package is verified and reused, while a mismatch
fails closed.

Local closeout reuse also verifies a deterministic campaign-identity digest,
including requested years, resolved sources, manifest expectations, and the
bulk-ready flight set. If an earlier incomplete-year run used the same result
name, its valid package is preserved with a `.stale-<timestamp>` suffix and a
new combined package is built. Remote mismatches remain fail-closed and are not
renamed or overwritten.

## Command line

```bash
spectralbridge-drone-production inventory \
  i:/iplant/home/shared/earthlab/macrosystems/field-data/output/summer-2023-10cm-10k \
  --years 2023 2024 --output-dir campaign_state

spectralbridge-drone-production bulk \
  i:/iplant/home/shared/earthlab/macrosystems/field-data/output/summer-2023-10cm-10k \
  --years 2023 2024 \
  --work-dir /home/jovyan/data-store/SpectralBridge_Drone_2023_2024 \
  --upload-results
```

Use `campaign` instead of `bulk` to stop after canonical per-flight production.
`--keep-inputs` retains staged H5s and `--allow-partial` explicitly opts into a
partial population.

### Radiometric readiness before campaign processing

The October 30 shared correction contract supersedes treating a readable raster
or a spatially correct completed folder as scientific readiness. Campaign resume
and bulk discovery now reject missing radiometric provenance or unsupported BRDF
status. Provide authoritative calibration through the individual-flight API;
review per-flight source provenance before campaign promotion. Constant-nadir
mosaics ordinarily cannot support independent three-term BRDF estimation.

Historical 2023/2024 outputs and count-scale translation coefficients must be
reviewed before a fresh processing campaign. No automatic divisor is assigned
from `10k`/`rescale` collection names. An explicit choice to omit BRDF is recorded
as `NOT_REQUESTED`; a failed requested correction is not silently converted into
that alternative. See [the shared contract](../pipeline.md#physical-reflectance-and-correction-validity)
and [drone calibration requirements](drone-processing.md#required-calibration-and-mosaic-brdf-limitations).

Last updated: 2026-11-02

### NIWO post-translation brightness pilot (2026-12-03)

The production notebook now appends an isolated MRS2/NIWO masked pilot for the
supplied draft percent table. In a per-flight VM contract, select
`brightness_mode='post_translation'`, `brightness_json=None`,
`translation_brightness_system_pair='micasense_to_hls_niwo_20230814_masked'`,
an explicit `processing_mask`, and `translation_brightness_provenance` describing
why that exact flight/mask was selected. Request only `Landsat_8_OLI`.
This applies the five gains after translation; it does not reinterpret them as
ten-band source calibration or extend them to OLI-2.

The runner validates these choices before raster transfers, includes the full
percent JSON/hash and locally available mask hash in its immutable run identity,
and verifies the brightness record in the translation result, header and
sidecar. Existing per-flight affine calibration and no-brightness baseline
contracts retain their separate paths. Changed declarations invalidate a prior
pilot. Draft status and the original source/camera/model gates are retained.
See [the coefficient scope and equation](drone-processing.md#niwo-masked-micasense-to-hls-brightness-values).

The user clarified on **2026-12-03** that NIWO is the calibration site and the
coefficients are intended generally across drone analyses, including other
sites/dates. The campaign notebook now puts the same coefficient selection and
that shared applicability declaration into every generated flight contract.
The general applicability decision is settled; it does not need to be requested
again per flight. Exact source decoding, camera/terrain settings, masks and
correction choices remain per-flight inputs. The single-flight pilot and normal
campaign completeness/QA gates still apply. The configured target is OLI;
coefficients for other sensor relationships are not inferred from this table.

Translation QA now decodes both native and translated values into fractional
reflectance when both radiometry declarations are valid. Stored target values
at ×10,000 therefore produce the same physical medians and relative shifts as
unscaled storage. The QA JSON records comparison units and per-band brightness
percent, and the plot names the extra draft brightness gain explicitly.

## Complete campaign preparation, library and delivery (2026-12-04)

The production notebook combines the campaign AOP and UAS **half-diameter crown**
GeoJSONs, preserving source attributes and hashes. The supplied datasets contain
7,393 disjoint crowns. MRS1, MRS2 and CW1 have no crown overlap; they still
produce flight products and contribute to raster-based bulk analysis. It pairs
every exact location-catalog package with its original M300/M210 multispectral
mosaic, original-year camera CSV and same-package terrain. MINI RGB mosaics are
separate products and are not substituted for multispectral input.

`drone_vm_prepare.py` generates the standardized plan and binds one source at a
time. Each execution contract records its own original SHA-256, original and
processing CRS/grid, H5 wavelength/FWHM axis, camera CRS/hash, terrain hash,
radiometric interpretation and processing mask. Explicit valid radiometric
metadata from that original takes precedence over the configured established
UInt16 Metashape DN/32768 convention. The latter remains a declared source
interpretation, not independent evidence of absolute physical accuracy.
Goldhill's documented CRS interpretation and the recovered three-site photo
midpoints are retained only for the exact matching camera hashes. Source
files, declared CRSs and filename identities are never edited.

The process is standardized; source metadata is not copied from NIWO. In the
explicit nearest-camera scenario, repeated photo labels retain every original
CSV row and position with stable original row order. Labels are not deduplicated
or renamed. Other camera loading remains strict about unique labels. Actual
blended-mosaic contributors and vertical-datum accuracy remain unverified.

Preparation writes `campaign_plan.json`, `flight_contracts.prepared.json` and
`preparation_status.json` under the configured `WORK`. Unsupported originals,
ambiguous source associations, changed camera/terrain bytes or grid mismatches
remain per-flight blockers. Contracts become ready for the pilot only when the
whole requested manifest population is bound. Hash-verified source-preparation
checkpoints reuse a valid derived TIFF without reprojecting it again; changed
source/sidecar/decoding/grid identity or output corruption invalidates reuse.

In the notebook:

1. Set `WORK` to persistent VM storage and enable `REMOTE_READS` to inventory and
   stage the selected polygon source.
2. Enable `PREPARE_CONTRACTS` to bind every flight's own metadata, or reuse the
   completed preparation report. Inspect any exact per-flight blockers.
3. Run the configured one-flight pilot and review its actual correction/model,
   polygon and translation QA. The existing current-pilot checks remain active.
4. Enable `RUN_ALL`. After all expected flights complete, the same cell runs
   library/bulk closeout and the authorized verified delivery when
   `DELIVER_COMPLETE_CAMPAIGN=True` (the configured default).

### What bulk closeout assembles

`finalize_vm_campaign()` first checks that the configuration, completed-flight
ledger and canonical bulk discovery describe exactly the same population. It
selects the actual OLI translation pair explicitly. This avoids interpreting
missing unrequested TM/ETM+/OLI-2 relationships as incomplete production.
Delivery-style OLI raster/full/polygon filenames are recognized alongside the
existing legacy names. Polygon spatial indexes have no reflectance values and
are validated as indexes; spectral tables still require physical-unit metadata.

The closeout then writes two intentional scientific datasets under
`bulk_products/spectral_library/`:

- `drone_native_polygon_spectral_library.parquet`: native corrected polygon
  spectra, preserving the source-specific wavelength columns and provenance.
  Different native wavelength schemas are retained, not silently interpolated.
- `drone_oli_polygon_spectral_library.parquet`: the common five-band OLI-like,
  brightness-adjusted polygon spectra. Species and original crown attributes
  are retained. A source/hash/row-count coverage ledger records every flight,
  including valid flights with no crown overlap, which contribute no invented
  rows.

The merge reuses the established physical-table utility through an atomic
output and source/output/implementation-hash checkpoint. This merged polygon
library is the requested dataset, not a computational cache. Normal bulk
analysis still reads completed rasters in bounded windows, saves compact
sufficient-statistic checkpoints, and uses `materialize_observations=False`.
`run_bulk_pipeline()` reads the OLI polygon library in place for compact library
summaries; full trace reports are disabled. `summarize_bulk_results()` reads
only compact completed outputs. The resulting fits describe application of
existing translation/brightness coefficients and must not be fed back into the
production registry as new empirical calibration.

### Delivery and restart guarantees

After closeout, `upload_verified_campaign()` uploads the entire run-owned
`flight_products/` and `bulk_products/` trees plus configuration/result metadata.
This includes individual rasters, native/translated polygon products, source
and correction provenance, models and QA, merged libraries, compact bulk
checkpoints/results, figures and reports. Original downloaded source staging
is outside the delivery root. No successful campaign upload can omit bulk or
library completion; changed/missing bulk-manifest files are rejected first.
Every uploaded object is read back and checked by SHA-256. The completion
receipt is uploaded and read back **last**. Interrupted transfers can resume,
while changed payloads use a new identity-named destination. No full-campaign
completion is published for a failed/incomplete flight, library or bulk stage.

The standalone preparation CLI and fresh pairing/source evidence are retained
under `provenance/drone-campaign/2026-12-04/`; the notebook uses the same helpers.

Source validity is also per-file metadata. The MRS2 source has a separate,
explicit alpha channel. Sisters Ranger 14 instead has a ten-band M210 original
with no alpha, nodata or external validity mask declared. The preparer records
`validity_policy='respect_source_masks'` for a fully selected no-alpha source:
it honors any source masks and finite support, preserves opaque zero, and does
not invent an alpha channel or a missing quality mask. The configured dark-pixel
processing mask remains a separate subsequent operation. Unknown unused extra
channels remain unsupported. Existing strict alpha-only callers keep their
previous default.

The delivery also contains `input_metadata/`: the exact manifest actually used,
registry and companion metadata, original supplied brightness JSON bytes, and
source-bound acquisition-time override records. The per-flight contracts pin
the H5/TIFF/sidecar file set and SHA-256 identities as well as camera and terrain;
a changed file set or changed source bytes blocks execution until re-binding.

### Explicit handling of flights without crown overlap

The campaign runner requests `allow_no_polygon_overlap=True`. Such a flight
retains the distinct `success_qa_only_no_polygon_overlap` status after all
requested corrected/translated raster, model and QA artifacts pass validation.
It contributes to raster-based bulk statistics and the coverage ledger, with no
invented crown observations. The public `run_drone_pipeline()` default remains
`False`, so callers requesting strict polygon extraction retain that contract.
Missing raster/QA products and scientifically blocked corrections still fail.

### Explicitly selected successful-flight subsets

After the user chooses to exclude failed flights, `scripts/drone_vm_subset.py`
provides `finalize_successful_subset()`. Supply the original campaign report,
exact failed-package keys, the selection reason and a separate work/run ID.
It rejects missing/extra exclusions, incomplete selected flights and changed
source population/configuration identities. The original full campaign remains
incomplete; the new report is complete only for its explicitly selected subset.

The helper verifies the selected products, requires canonical bulk acceptance to
match that exact population, and reads the original rasters/tables in place.
Bulk uses its existing `on_invalid='exclude'` reporting, compact sufficient
statistics and no ordinary pixel Parquet cache. Both intentional native and OLI
crown libraries retain source provenance, and the coverage ledger retains
successful flights without crown overlap. The subset membership and all failure
reasons are archived alongside the source campaign configuration/report.

After analysis, byte-identical individual-product copies are prepared only for
the requested delivery. Their original source paths remain authoritative
analytical provenance. Existing upload verification delivers those products,
the libraries, bulk results and subset metadata; its completion receipt denotes
completion of the selected subset, not the original full manifest. Scientific
QA cautions and the distinction between application verification and empirical
calibration remain unchanged.

### PFT reports and complete visual QA

`scripts/build_drone_pft_report.py` reads the selected cohort's native and
OLI polygon libraries in place. It uses the recorded `cover_category` labels,
reduces pixel records to polygon medians, and reports nominal imagery years
separately. Whole-curve permutations are blocked within mixed-category flights;
Holm-adjusted NPC comparisons and exact pair-specific support are exported with
compact summaries. Native spectra are primary; OLI is a translated sensitivity
representation of the same observations. `Non-vegetated & dead` is a cover
comparator. These conditional observational comparisons do not establish
classification accuracy, independent calibration or universal PFT differences.

`scripts/build_drone_qa_gallery.py` reads the original attempt, selected cohort,
source contracts and local work directory. It exposes existing per-flight QA
PDFs as verified byte-identical copies and generates wavelength-selected,
physical-unit source/native/OLI RGB comparisons on each flight's own grid.
All attempted flights remain visible, including explicitly excluded attempts
with unavailable or retained topographic-only outputs. Per-flight source-derived
RGB stretches are shared across panels; thumbnails cannot establish cross-flight
brightness agreement. `scripts/render_drone_library_reports.py` renders the
compact results and images into printable reports using ReportLab. Report
outputs belong outside the signed delivered cohort; no source library or product
is modified. The 2026-12-04 report bundle is indexed under
`output/drone_library_qa_20261204/README.md`.
