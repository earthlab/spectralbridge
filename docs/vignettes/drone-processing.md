# Module vignette 6: process drone imagery

**Notebook:** [View the drone notebook in the repository](https://github.com/earthlab/spectralbridge/blob/main/docs/vignettes/notebooks/06_drone_pipeline.ipynb). GitHub displays the cells; clone or download the file to run them.

Use this module for local drone TIFF packages or HDF5 inputs. Discovery is
recursive, the original package remains traceable, and TIFF inputs enter shared HDF5/ENVI machinery. Corrections run only when their
physical-unit and geometry requirements are satisfied. Start with
[correction eligibility](../concepts/correction-eligibility.md) and the
[three-flight findings](../validation/drone-findings.md).

!!! note "November 2026 calibration research is a separate experimental branch"
    The camera-position correction, relative-visible10% shade mask, audited
    fractional translation and unmasked diagnostic runs are documented in
    [current calibration findings](../validation/drone-findings.md#camera-position-correction-and-translation-update-20-november-2026).
    Those three-site products retain experimental/unverified-radiometry status;
    their upload and model QA do not change normal production eligibility.

## Start here: reuse the established settings

For the CyVerse 2023/2024 campaign, start with the
[VM production notebook](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_production.ipynb)
or the [four-flight identity test](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_identity_test.ipynb).
The earlier investigations already implemented the following solutions. You do
not need to repeat the calibration research to configure a known source.

| Setting | Established behavior | What a new flight needs |
| --- | --- | --- |
| Acquisition clock | Field-manifest times use **UTC**; `drone_manifest_timezone="UTC"` is already the producer default | Reuse UTC for this manifest; configure another zone only for a different documented time convention |
| Reflectance decoding | Typed encodings convert calibrated DN, fixed-range historical values, fractions and reflectance ×10,000 at one affine boundary | Associate the actual source with the matching declaration, embedded metadata, checksum sidecar or known fingerprint |
| Camera geometry | `camera_geometry` already supports a reviewed camera-index raster or an explicitly acknowledged nearest-camera scenario | Associate the CSV and aligned surface; reuse the applicable assignment policy and record its height interpretation |
| Source geometry | The working-copy bridge repairs supported spatial/solar metadata; original files stay unchanged | Retain the source grid, manifest association and ancillary alignment checks |
| Brightness correction | Per-band gain/offset composes **after** source decoding | Use measured coefficients when available; identity stand-ins belong to the isolated software-test scope |

“Encoding verified” means the stored-number conversion is established. It does
**not** mean independent field accuracy has been demonstrated. Recovered
Ruby/Goldhill calibrated products have verified encodings; older experimental
Gordon/Goldhill/Ruby correction runs retain their original experimental status.
Do not treat an old research report's unverified label as evidence that the
implemented encoding conversion is still missing.

An unmarked legacy H5 can be numerically correct but lack its source declaration.
In that case the fix is to **attach the established configuration**, not invent a
new calibration or infer units from the filename. See the
[encoding table and sidecar example](#drone-radiometric-calibration-and-scaling)
below. The fixed-range historical encoding is different from an earlier per-band
min/max stretch: choose the representation actually used for that file.

A nearest-camera scenario does not require recovering the exact contributors to
every blended mosaic pixel. Its UNKNOWN-contributors label records that limitation
without prohibiting the implemented scenario. Likewise, `height_datum_provenance`
records the camera/surface height interpretation or explicitly stated scenario;
a successful CSV read alone does not establish it. Do not copy Goldhill's
source-specific CRS override to unrelated flights.

The intake helper accepts existing per-flight execution JSON through `contracts=`
(or CLI `--contracts`). It uses the same source resolver and wavelength checks as
the producer and applies supplied camera CRS overrides. `needs_configuration`
means an association/policy has not been supplied; `blocked` identifies an actual
failed input check. `intake_ready` is an intake result, not a completed pipeline
or a claim of independent physical accuracy. UTC is never reported missing just
because a contract omits the optional timezone field.

## Scientific branches

```text
DRONE
TIFF + ancillary + manifest
  -> working H5 -> ENVI -> eligible or explicitly omitted corrections -> native MicaSense
  -> affine cross-sensor translation -> Landsat-like raster
  -> full or polygon spectral library -> QA

NORMAL NEON
NEON H5 -> ENVI -> topo/BRDF -> corrected hyperspectral
  -> spectral convolution -> Landsat-like raster
  -> full or polygon spectral library -> QA

OPTIONAL VALIDATION
actual Landsat
            \
drone-like --- actual-Landsat grid -> pairwise QA
            /
NEON-like
```

The paths are shared through corrected ENVI and then diverge. Drone data use
reviewed affine coefficients derived by the independent bulk workflow. NEON
hyperspectral data use spectral convolution. The corrected native MicaSense
raster remains a first-class output and is never overwritten. A translated
product is Landsat-like; it is not an actual Landsat observation.

## Reuse the current calibration experiments deliberately

The November 19 run uses camera-position-derived geometry from the stability
investigation, rather than reprocessing all original photographs. It applies
conditioned topography then BRDF on its declared mask, followed by a separate
fractional AOP-derived affine registry. It is not the November 13 brightness
baseline, and it does not replace the unchanged packaged registry.

The [translation tutorial](../tutorials/micasense-to-landsat.md#explicit-experimental-raster-translation-and-storage-scale)
records the explicit experimental arguments, unit guards, metadata and research
scripts. `experimental_input=True` and a documented provenance record are
required; failed-BRDF nulls additionally require their explicit failed-QA research
option and evidence. Do not copy those exceptions into ordinary production.
The output remains experimental and is not admitted to approved libraries.

Native prepared values decode by 0.0001999969482421875 for these particular
conditional inputs; translated delivery values decode by 0.001 (stored × 1,000).
Neither number is a universal MicaSense input convention. The
[scale-chain and delivery explanation](../validation/drone-findings.md#keep-the-reflectance-scales-explicit)
shows the boundaries, filenames and verified datastore collections.
For an ordinary new flight, use authoritative calibration as described below.

## Prepare inputs and coefficients

Place valid drone HDF5 files or reflectance TIFF packages under one input
directory. TIFF packages may include aligned terrain/view sidecars and are
matched to the bundled field manifest unless `drone_manifest_path` overrides
it. See the [detailed tutorial](../tutorials/micasense-to-landsat.md) for the
complete TIFF contract.

The TIFF bridge preserves axis-aligned, east-right, north-up grids in a valid
projected CRS, including non-square pixels. South-up, west-going, rotated and
sheared inputs fail explicitly; the pipeline does not guess a flip or resample
them. Conflicting HDF5 map information also blocks processing. Updated spatial
stage signatures refresh affected per-flight extraction products on restart.
Terrain/view sidecars require the same shape and CRS. Affine alignment is checked
at all four outer corners with a budget of eight float64 coordinate ULPs, allowing
only arithmetic/serialization roundoff. Real grid shifts still fail; ancillary
arrays are never resampled or numerically changed by this validation.
Spatial correction QA computes exact per-pixel medians and linear 90th
percentiles in bounded pixel blocks, grouping columns by non-NaN band count.
This avoids a Python percentile call per pixel without sampling or changing
the reported statistics.
See the [spatial integrity investigation](../dev/drone-spatial-integrity-investigation.md)
for source-comparison diagnostics, historical-output limitations and recovery.

Production translation consumes a static, versioned registry generated from
the completed compact bulk output. It does not fit coefficients. The production
weighting is fixed to `site_balanced`, reflecting intended transfer to new
flightlines and sites rather than optimization of the pooled pixel fit.
SpectralBridge validates equation direction, sensor identities, the exact 18
physical pair-band mappings, wavelengths, finite coefficients, confidence, and
bulk-run provenance before writing a translated product.

## Run it

```python
import json
from pathlib import Path
from spectralbridge import run_drone_pipeline

# Configuration template: requires independently verified calibration and inputs.
calibration = json.loads(Path("reviewed_flight_calibration.json").read_text())
results = run_drone_pipeline(
    input_h5_dir="drone_inputs",
    output_dir="drone_outputs",
    polygon_path="plots.geojson",
    extraction_mode="polygon",
    radiometry=calibration,
    apply_topo=False,  # Enable only after terrain/illumination validation.
    apply_brdf=False,  # Current three investigated mosaics are unsupported.
    apply_translation=False,  # Requires compatible, reviewed coefficients.
    translation_strict=False,
    drone_manifest_timezone="UTC",
)

print(results["processed"])
print(results["translation_outputs"])
print(results["matched_source_outputs"])
```

`run_drone_pipeline()` now treats missing requested products as an incomplete
run, rather than returning a successful-looking result. It validates the
working H5, raw and corrected ENVI pairs, requested full or polygon Parquet,
every requested translated target and library, stage/provenance JSON, flight QA,
and the final report. Requested topo and BRDF corrections must actually be
applied. A failure raises `DronePipelineIncompleteError`; its `results`
attribute and `drone_qa_summary.json` retain per-flight reasons. Set
`raise_on_incomplete=False` only when intentionally collecting a structured
partial batch result. A polygon run with no intersecting pixels is incomplete,
not a successful extraction. Optional actual-Landsat comparison remains
non-blocking when no acceptable observation is available. Flights whose
required scientific geometry cannot be validated or safely repaired are
reported separately in `results["blocked"]`; they are not mislabeled as
software failures.

Use `extraction_mode="full"` for all corrected pixels. Omitting
`extraction_mode` preserves the earlier behavior: polygon extraction when a
polygon is supplied, otherwise raster and QA outputs only. Translation remains
opt-in and uses the packaged site-balanced registry by default. It checks
corrected input values against the bulk fit's numeric domain before writing;
apparently fractional input is refused rather than silently rescaled. Normal
mode writes `caution`
bands with warnings, while `translation_strict=True` refuses them. A `reject`
coefficient is never applied.

## Standalone and comparison QA

Every translated run produces per-target translation JSON and PNG diagnostics
without NEON or network access. They show band mapping, coefficient evidence,
corrected-versus-translated values, reflectance shifts, valid fractions,
nodata preservation, and unusual translated values.

Set `landsat_qa=True` to request an overlapping Landsat Collection 2 Level 2
scene from Microsoft Planetary Computer. Install this optional support with:

```bash
python -m pip install -e ".[landsat]"  # from the source checkout
```

Alternatively, use `landsat_product="landsat_stack.tif"` to supply an
analysis-ready multiband raster or a previously cached observation manifest.
The comparison selects the closest acceptable scene within
`landsat_search_days`, applies the Landsat QA pixel mask, and aggregates the
translated drone product onto the actual Landsat grid using valid-aware area
averaging. Failed searches, cloud rejection, or insufficient overlap are
recorded as optional-QA limitations and do not fail the core drone run.

Add `comparison_neon_product="neon_landsat_like.img"` to compare an existing
normal-pipeline NEON product on the same Landsat support. The three reported
pairs are drone-like versus actual, NEON-like versus actual, and drone-like
versus NEON-like. NEON is optional and is never processed by drone code.

## Restart and outputs

Solar geometry deserves a separate review before accepting corrected products.
The original HDF5 or TIFF package is authoritative and read-only. Discovery
ignores generated `__working.h5` files. Every run starts from the original
source, then reuses or rebuilds the derived working copy according to its stage
signature. Passing a working H5 as a source is rejected because it loses the
provenance needed to decide whether a repair remains valid.

For HDF5 input, the working-copy stage compares embedded solar arrays with an
independent scene-center position computed from the acquisition datetime and
georeference. A valid array is preserved. A missing or materially inconsistent
array is replaced **only in the working copy** when the datetime has an explicit
timezone, scene coordinates are valid, the expected sun is above the horizon,
and manifest provenance authorizes the repair. The canonical
`Solar_Zenith_Angle` and `Solar_Azimuth_Angle` datasets are then used by
topographic/BRDF correction. The source H5 fingerprint is verified before and
after repair. If those conditions are not met, the flight is
`blocked_scientific` instead of being silently corrected with questionable
geometry.

For TIFF input, aligned solar rasters take precedence over explicit scalar
angles, which take precedence over manifest-derived geometry. Naive manifest
times are localized with `drone_manifest_timezone` (default `"UTC"`); pass a
verified IANA zone when the campaign used local civil time. Ambiguous DST
times, malformed dates, missing coordinates, conflicting duplicate manifest
rows, and below-horizon solutions block the affected flight while the campaign
continues.

Each flight audit records source and UTC-normalized acquisition time, timezone,
coordinate source and scene center, embedded and expected angle summaries,
zenith and circular-azimuth residuals, validation status, geometry actually
used, repair decision/reason, and source fingerprint. The calculation reuses the package's
approximate [NOAA-style solar-position equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF),
not a precise ephemeris. The 5° validation tolerance is inclusive and applies
to zenith plus circular azimuth residuals. These are workflow validation bounds,
not universal calibration limits, and the code never substitutes
`90 - angle` as an undocumented repair.

On a production VM, inspect existing working H5 files without rerunning
corrections or rewriting products:

```bash
PYTHONPATH=src python scripts/diagnose_drone_solar_geometry.py \
  /home/jovyan/data-store/SpectralBridge_Drone_2023_2024_Production/flight_outputs \
  --output /home/jovyan/data-store/SpectralBridge_Drone_2023_2024_Production/solar_validation/solar_geometry.csv \
  --candidate-timezone UTC --candidate-timezone America/Denver
```

The two timezone candidates in the CSV are hypothetical interpretations until
the field manifest's convention is independently verified. Review source
dataset units, scale/fill attributes, collection date, scene CRS, and circular
residuals together. A filename/manifest date mismatch requires provenance
review because a package filename need not be the acquisition date.

Valid working H5, corrected ENVI, translated ENVI, and translated Parquet
products are reused when their inputs and translation signatures match.
Legacy H5 sun-angle arrays under `Reflectance/Metadata`, including nested
`to-sun_*` datasets, are exposed through lightweight links in the *working*
copy; source H5 files are not changed. Continue a campaign by rerunning the
same command against the original input root and same output root. Missing or
signature-invalid stages resume from the first incomplete stage. Do not set
`overwrite=True` for an ordinary continuation.

Each completed flight directory contains `spectralbridge_flightline.json` and
matched native-MicaSense/Landsat-like ENVI pairs. Consequently
`run_bulk_pipeline(drone_outputs, ..., input_mode="auto")` discovers completed
drone flights directly; no manual rename or campaign-wide pixel merge is
needed. Per-flight Parquets remain authoritative. Set `merge_extractions=True`
only when a legacy consumer explicitly requires the optional run-level merged
tables.

Start bulk work with `preflight_only=True`. Bulk inventories the per-flight
Parquet footers, schemas, row counts, sizes, QA state, sensors, and translation
availability without scanning pixels or writing into the drone tree. The
translated Landsat-like products are applications of an existing coefficient
registry, not independent Landsat observations, so the ordinary drone campaign
is analyzed as `derived_application_verification`. Bulk writes compact fits and
LOSO outputs to verify application consistency, with coefficient metadata marked
`diagnostic_application_verification_only`. Do not feed those circular
diagnostics back into the registry or interpret them as empirical calibration.
The canonical shared-band contracts are 4 bands for TM/ETM+ and 5 for
OLI/OLI-2; the 6/7-band contracts remain specific to NEON convolution products.

With full extraction, the six canonical per-flight analysis tables are the
native corrected `__full.parquet`, four sensor-specific
`__landsat_like_<target>_translated_envi.parquet` tables, and the optional
combined Landsat-like table used by validated production packaging. Polygon
extraction uses the corresponding `__polygons.parquet` forms. Every translated
table carries the translation pair, source/target sensor, coefficient hash, and
evidence-boundary columns; bulk validates these fields from the Parquet schema.

| Artifact | Role | Regeneration rule |
| --- | --- | --- |
| Original H5/TIFF package | Authoritative immutable input | Never generated or modified |
| `__working.h5` | Derived, restartable bridge and repair target | Reuse only when source/config/solar signature matches |
| ENVI, translation, extraction, and QA outputs | Derived scientific products | Reuse only when their stage contracts validate |
| `spectralbridge_flightline.json` and stage/provenance JSON | Identity and audit contract | Required and deterministic |

Optional Landsat failure does not invalidate or recompute core products. See
[outputs and naming](../pipeline/outputs.md) for the complete contract, and
review every QA JSON before treating a coefficient application as trustworthy.

## Continue

- [Review QA outputs](qa-and-analysis.md)
- [Extract polygon spectra](polygon-extraction.md)
- [Detailed MicaSense tutorial](../tutorials/micasense-to-landsat.md)
- [Package architecture](../dev/architecture.md)

See the [API Reference for drone call signatures](../api/generated/pipelines-drone.md) for current signatures, defaults, inputs and outputs.

## Required calibration and mosaic BRDF limitations

Drone correction now requires an authoritative affine calibration record. Supply
it to `run_drone_pipeline(..., radiometry=record)` or
`convert_drone_tiff_to_h5(..., radiometry=record)`. An existing H5 can carry the
same JSON record in the reflectance dataset's `spectralbridge_radiometry`
attribute; the pipeline writes supplied calibration only to its derived working
copy. The record has `scale`, `offset`, `status="VALID"`, and a nonempty
`provenance` describing the calibration document or source metadata. Its equation
is `physical = scale * stored + offset`. Do not copy a calibration from a
different flight or infer one from the pixel histogram.

```python
import json
from pathlib import Path
from spectralbridge import run_drone_pipeline

# Prepared from authoritative calibration records, not a guessed divisor.
record = json.loads(Path("reviewed_flight_calibration.json").read_text())
result = run_drone_pipeline(
    "source-flight/",
    output_dir="fresh-reviewed-output/",
    radiometry=record,
    apply_topo=False,  # Topographic scientific approval is separate.
    apply_brdf=False,  # Explicitly unnormalized mosaic; status NOT_REQUESTED.
    apply_translation=False,
)
```

The example explicitly omits BRDF because constant-nadir mosaic angles cannot
identify a three-coefficient Ross–Li fit. It does not establish that all source
mosaics have valid calibration or terrain/solar geometry. A missing calibration
still blocks physical correction. `apply_brdf=True` requires independent angular
support and a validated shared model; it cannot fabricate viewing variation.

New corrected headers record physical scale/offset/provenance and BRDF status.
Unsupported requested BRDF is scientifically blocked, with native/topographic-only
products retained where appropriate. Existing spatial repairs remain necessary
but do not establish radiometric validity. Legacy translation registries and
unmarked historical tables require review before joining approved spectral
libraries. See [the common contract](../pipeline.md#physical-reflectance-and-correction-validity).

## Complete drone measurement workflow

![Drone photographs through photogrammetry, encoding, spatial checks and eligible processing to a reviewed library](../images/drone-validation/workflow.svg)

*Actual stage order and evidence boundaries. Spectral translation is optional;
a library can retain native bands. Upstream photogrammetry is outside
SpectralBridge. The [provenance investigation](../dev/photogrammetry-metadata-investigation.md)
traces what the inspected files actually preserve.*

| Measurement state | Meaning |
| --- | --- |
| Original camera observation | One exposure with its own time, direction, calibration and footprint |
| Orthomosaic pixel | A selected or blended ground-grid value; not all contributing exposures |
| Calibrated reflectance | Physical reflectance established by source calibration and encoding records |
| Numerically normalized value | A number transformed to a chosen range; physical units may remain unknown |
| Recovered source DN | Inverse-normalized numerical representation; not original native-resolution samples |
| Topographically corrected measurement | Terrain/illumination-adjusted value, conditional on input and model validity |
| BRDF-normalized reflectance | Supported directional model evaluated at a recorded reference geometry |
| Spectrally translated product | Configured sensor-like values; not an independent target-sensor observation |

Photogrammetry reconstructs camera/ground geometry and mosaics observations.
Radiometric encoding establishes how stored numbers relate to source values;
only calibration evidence establishes physical units. Spatial validation protects
which ground location each value represents. H5 conversion carries spectral and
ancillary metadata into the shared correction machinery. Eligible corrections
precede optional wavelength-matched affine translation. Polygon extraction then
attaches researcher identities to validated pixels; library review evaluates
spectra, labels, masks and the intended scientific domain together.

## Check spatial correspondence before extraction

The Gordon/Goldhill/Ruby upstream H5s stored a signed negative Y map size where
ENVI expects a pixel-size magnitude, placed TIFF corner coordinates in a legacy
center-reference field, and mixed NAD83 WKT with a WGS84 map-info datum. The old
native ENVI export reflected their geographic row direction; the center/corner
error also introduced a half-pixel shift in the reader. Arrays themselves were
unchanged. A plausible image or bounding-box overlap cannot certify polygon
membership.

Current TIFF ingestion accepts valid projected, axis-aligned east-right/north-up
grids; it rejects conflicting H5 conventions and unsupported orientation instead
of guessing a flip. It marks TIFF corner references, writes standard WKT,
preserves precision, checks ancillary shape/CRS/outer-corner alignment and
invalidates dependent extraction when spatial backing changes. NEON's legacy
center convention is unchanged. See the [spatial report](../dev/drone-spatial-integrity-investigation.md)
for the eight-coordinate-ULP roundoff allowance and regression evidence.

Before extracting, compare an independently sourced TIFF against the actual
stages and polygons. From a source checkout, adapt these paths to one flight:

```bash
python scripts/diagnose_drone_spatial_integrity.py \
  --source-tiff source/aligned_orthomosaic.tif \
  --source-bands 1,2,3,4,5,6,7,8,9,10 \
  --h5 flight/AOP_Ruby_20230814__working.h5 \
  --native flight/AOP_Ruby_20230814__envi.img \
  --polygons Datasets/niwot_aop_polygons_2023_12_8_23_analysis_ready_half_diam.gpkg \
  --id-column GlobalID --output artifacts/spatial_check
```

Declare bands only after verifying their identity. Original packages have ten
spectral bands plus an alpha band; the package does not silently trim an unknown
extra band. Check the diagnostic's CRS, affine, corner/center control points,
orientation, spectral correspondence and polygon memberships. Supply corrected,
final and Parquet paths as shown in the full report to test downstream stages.
Exit 0 covers only supplied comparisons; exit 2 means missing required evidence,
and exit 1 reports discrepancies. Source agreement is not surveyed field accuracy.
Spatial repair does not resolve radiometric or acquisition-time uncertainty.

## Numerical scaling is not physical calibration

The inspected exports independently mapped each band's observed range to
0–10,000. For band `b`, with recorded original extrema, the verified equation is:

```text
S_b  = 10000 * (DN_b - min_b) / (max_b - min_b)
DN_b = min_b + S_b * (max_b - min_b) / 10000
```

Here `S_b` is stored normalized data and `DN_b` is the source numerical
representation. These are code-form equations so they remain readable without
a browser mathematics plugin. The paired 25 cm comparison checked 24,387,540
finite values with maximum discrepancy below 0.000781 normalized units. Evidence
supports the same mapping for current 10 cm inputs, but exact exporter/interpolation
history and rare large border residuals remain unresolved. Neither the reason
for choosing this normalization nor its exact implementing script was recovered.

| Flight | Original minima in spectral order | Original maxima |
| --- | --- | --- |
| Gordon | All zero | All 65,535 |
| Goldhill | Band 10 / NIR = 174; others zero | All 65,535 |
| Ruby | Bands 1, 2, 10 / NIR = 4, 3, 297; others zero | All 65,535 |

Keep each band's source identity, minimum, maximum, mask and band order. Do not
recompute extrema on a crop: that defines a different mapping. Offsets alter
band relationships and spectral indices. Recovered DN preserves the documented
numeric representation of resampled pixels; it does not establish physical
reflectance or exactly reconstruct native camera pixels.

The shared contract is `physical = scale * stored + offset`. A valid record
requires finite scalar values, positive scale, `status="VALID"`, the exact
convention and nonempty authoritative provenance. A source H5 may carry JSON in
`spectralbridge_radiometry`; TIFF identity scale tags alone remain unsupported.
Unknown inputs carry `UNSUPPORTED` radiometry with absent scale/offset, rather
than an invented divisor. `Radiometry` currently accepts a **scalar** mapping;
the three-flight band-specific inverse is not an automatic production ingest
feature. Do not pass a vector of minima as its offset.

Physical interpretation needs panel images/certificates or justified irradiance
calibration, exposure/gain and sensor records, band sensitivity and actual
photogrammetry/export settings. A vendor's 32,768 encoding applies only when
those project conventions are established. **Neither recovered DN / 32,768 nor
normalized data / 10,000 is verified reflectance for these flights.**
See [paired evidence](https://github.com/earthlab/spectralbridge/blob/main/provenance/drone-scale-confirmation/2026-10-30/README.md)
and [inverse-recovery limits](../dev/drone-radiometric-recovery-experiment.md).

## Photogrammetry and directional information

![Documented camera geometry, omitted contributors, placeholder views and recomputed solar](../images/drone-validation/metadata-provenance.webp)

*Verified file/code lineage and unresolved project-to-export links.
[Full provenance investigation](../dev/photogrammetry-metadata-investigation.md).*

Overlapping photographs can see the same target from different directions.
Photogrammetry estimates camera positions, orientations and lens parameters;
terrain and visibility connect image rays to ground targets. Orthomosaicking
selects or blends observations into a ground-grid pixel. That output generally
cannot recover its separate source measurements or one uniquely physical view.
Assigned nadir angles do not reconstruct the original rays.

The three Metashape 1.8.3 reports document geometric estimates. The matching
machine-readable projects, poses and contributor exports were not found in the
bounded search; this does not prove they were discarded or are lost. Archived
`tiff_to_h5` code explicitly writes zero sensor-angle matrices. The October 29
recipe copied their constant values into scalar inputs; the current writer did
not invent a zero default. The reader broadcasts supplied scalars and raises
when angles are absent. All three current designs have rank 1 of 3 and 0/10
supported bands under scene-solar RossThick/LiDenseR. Original overlapping
photographs might support a different fit, but overlap counts alone do not
establish sufficient angular coverage.

Upstream panel, irradiance, exposure, vignette, camera radiometric, color/brightness,
block-adjustment and BRDF operation states remain **unknown**. Mosaic blending
and geometric lens calibration do not prove physical calibration or balancing.
No duplicated upstream correction has been established. Recover actual settings
before adding another correction. The old solar grids reproduce mixed-unit
PyEphem errors; the rebuilt grids are manifest-derived NOAA calculations.
Conflicting acquisition dates, especially Ruby, remain unverified despite the
new calculations' numerical plausibility.

The [UAV literature comparison](../reference/literature.md#uav-radiometry-and-directional-correction)
describes image-level block adjustment, anisotropy, irradiance/vignette and
planned multi-angle methods. These generally need calibrated repeated
same-target observations before final mosaicking. Empirical post-mosaic fitting
still requires valid units and supported geometry; our current mosaics fail that
gate. Published methods have not been validated on these flights. Recover the
matching project/settings and a small calibrated overlap subset before deciding
between retaining calibrated no-extra-BRDF mosaics, image-level block adjustment
or a supported angular model. NEON instrument geometry is different evidence;
every NEON flight must still satisfy the shared computational and scientific gates.

Last updated: 2026-11-02

## Using the JSON runner

Copy `examples/config/drone_pipeline.example.json`, edit its input/output paths,
and run `python examples/run_drone_pipeline.py --config my_drone.json --check`.
This validates structure/options only; it does not inspect rasters or certify
calibration. Run again without `--check` to process supported inputs.

The runner accepts the existing API's `radiometry`, `drone_manifest_timezone`
and `solar_qa_timezone` fields when explicit declarations are needed. A
radiometry record must contain authoritative physical `scale`, `offset`,
`status` and `provenance`; do not infer them from a 0–10,000 range. Timezone
choices must match the source clock convention. These declarations do not
reconstruct camera contributors or relax correction acceptance.

The console summary separates processed, blocked and failed flights and gives
the QA JSON path. Scientifically blocked/incomplete runs exit nonzero, including
when `raise_on_incomplete` is false. Read the audit before using any outputs.

## Read supplied Metashape camera locations

The advanced `spectralbridge.drone_view_geometry.read_metashape_camera_locations()`
reader accepts the explicit `CRS,<EPSG>`, `# Cameras (N)` and `# PhotoID,...`
CSV preamble. It validates row counts, unique photo IDs, finite XYZ/angles,
proper rotation matrices and projected metre units, returning the photo table
and a source-hashed metadata record. Repeated positions across band photographs
remain separate records; they are not independent ground observations.

The reader preserves the declared CRS. A different interpretation requires both
`crs_override` and explicit `crs_override_provenance`; this never transforms or
edits source coordinates automatically. Compare positions with authoritative
raster/project metadata before adopting an interpretation. Camera files may lack
timestamps; an unambiguous PhotoID join to original photo metadata is a separate
step. Clock zone, vertical datum, matrix convention and actual mosaic contributors
remain scientific requirements, even after a file passes structural checks.

This reader does not silently activate reconstruction in `run_drone_pipeline`.
The [three-site camera rerun](https://github.com/earthlab/spectralbridge/blob/main/DRONE_CAMERA_RERUN_REPORT.md)
records the current explicit experimental route and its supported/rejected outcomes.

## Drone Radiometric Calibration and Scaling

MicaSense raw sensor DN are measurements that require black-level, exposure,
sensitivity and vignetting calibration to radiance. Panel reflectance and/or
irradiance information then support reflectance calibration. Those operations
belong upstream of an already calibrated Metashape orthomosaic; applying them
again would double calibrate it. See the [sensor calibration model](https://support.micasense.com/hc/en-us/articles/115000351194-Radiometric-Calibration-Model-for-MicaSense-Sensors)
and [Metashape RedEdge workflow](https://agisoft.freshdesk.com/support/solutions/articles/31000148780-micasense-rededge-mx-processing-workflow-including-reflectance-calibration-in-agisoft-metashape-pro).

SpectralBridge uses one affine boundary:

```text
physical reflectance = stored value * scale + offset
```

A range such as 0–10,000 does **not** identify the encoding. The verified recovered
Ruby/Goldhill calibrated integer orthomosaics encode 100% reflectance as 32,768.
This is a calibrated export convention, not a rule for raw sensor DN or every
MicaSense export. Encoding verification does not independently establish absolute
physical reflectance accuracy.

| Typed input encoding | Physical conversion | Meaning |
| --- | --- | --- |
| `raw_micasense_sensor_dn` | Unsupported until calibrated | Raw DN; never divide blindly by 32768 |
| `metashape_micasense_reflectance_uint16_v1` | `DN / 32768` | Verified calibrated integer export |
| `metashape_micasense_65535_to_10000_v1` | `S * 65535 / (10000 * 32768)` | Verified fixed-range historical export |
| `reflectance_fraction` | `S` | Already physical fraction |
| `reflectance_times_10000` | `S * 0.0001` | Physical fraction multiplied by 10,000 |
| `explicit_calibrated_affine` | Declared scalar or per-band scale and offset | Other independently documented representation |

For example, calibrated `DN=8192` means reflectance **0.25**. Rescaling that DN
by `10000/65535` stores about **1250.019**. Dividing that historical value by
10,000 incorrectly gives about **0.125002**; the correct affine recovers 0.25.
A newly prepared reflectance-times-10,000 product instead stores **2500**.
Earlier per-band min/max stretches are a separate representation: recovery needs
the original per-band affine offsets and scales. The fixed-range preset must not
be applied to them.

Recognition uses explicit verified metadata, a checksum-bound sidecar, or an exact
packaged source fingerprint. It never uses filename, model name or numeric range.
TIFF tags and H5 reflectance-dataset attributes can contain JSON under
`spectralbridge_source_encoding`. A declaration is also accepted through the
existing `radiometry=` argument:

```python
encoding = {
    "schema_version": 1,
    "input_encoding": "reflectance_times_10000",
    "verification_status": "VERIFIED_ENCODING",
    "processing_state": "calibrated_reflectance",
    "provenance": "Document the actual calibration and export here",
    "wavelengths_nm": [444, 475, 531, 560, 650, 668, 705, 717, 740, 842],
}
# Only use these wavelengths for a verified matching sensor configuration.
# convert_drone_tiff_to_h5(path, radiometry=encoding)
```

A sidecar named `<source filename>.radiometry.json` contains
`{"source_sha256": "<full SHA-256 of source bytes>", "declaration": encoding}`.
It is suitable for immutable legacy H5 files: the production working copy receives
the resolved contract and the source remains unchanged. Contradictory declarations,
unknown typed encodings, double-calibration requests and conflicting wavelengths
raise errors. Unrecognized legacy inputs retain unsupported radiometry until a
validated declaration is supplied; they cannot silently become corrected data.
The known recovered sensor has NIR **842 nm**; this is source-specific metadata,
not a global change to unrelated inputs.

TIFF-to-H5 and H5-to-ENVI preserve stored values, affine calibration, source identity,
spatial transform, band identity and validity information. The ENVI full radiometry
record is authoritative; a compatible scalar zero-offset divisor is also written
for legacy readers. Scientific calculations and polygon Parquet extraction convert
to physical reflectance once. Parquet records `physical_reflectance_v1` and source
radiometry metadata. Source-encoding changes invalidate relevant restart signatures.
Finite zeros, negative values and values above one (above 10,000 in the corresponding
storage representation) are preserved unless explicitly declared NoData or saturation.

To check a product, inspect its encoding provenance and known stored/physical pixel
pairs, verify 842 nm only where appropriate, and read Parquet reflectance-unit
metadata. A plausible-looking histogram alone cannot verify calibration. The small
checksum-protected Ruby fixture in `tests/data/drone_radiometry/` checks the production
TIFF → H5 → ENVI → polygon Parquet path without accessing a full project or network.

## Full CyVerse VM campaign (November 2026)

Use [drone_cyverse_production.ipynb](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_production.ipynb)
from the matching checkout inside the VM. It inventories the manifest, stages one
package at a time, binds reviewed source/calibration/camera contracts, runs the
public drone producer through translation, extraction and QA, and uploads only a
complete population. Start with a one-flight pilot. The separate
[readiness notebook](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_readiness.ipynb)
helps inventory camera tables and prepare declarations. Historical notebooks and
original sources remain preserved.

`run_drone_pipeline` accepts these additive, per-flight options:

- `brightness_calibration`: reviewed JSON path or record with source SHA-256,
  flight ID, wavelength order, calibration identity/provenance and per-band gain
  and offset. The equation is `calibrated = gain * decoded + offset`; offsets
  are fractional reflectance. Source decoding composes once on a working copy.
  The legacy `apply_brightness_adjustment` flag alone is not a JSON hook.
- `camera_geometry`: camera CSV, same-grid surface and explicit assignment policy,
  height-datum provenance and maximum view zenith. `reviewed_index` uses a raster
  of original zero-based camera rows (`-1` unknown). An explicitly acknowledged
  `nearest_camera_scenario` uses positions only and keeps an UNKNOWN-contributors
  warning. CRS overrides require independent evidence. Invalid geometry is
  excluded, never replaced with nadir angles.
- `processing_mask`: same-grid mask with explicit keep value, allowed codes and
  provenance. It affects fitting and application, retaining original pixels and
  source validity separately. No shade threshold is selected automatically.
- `translation_target_sensors`, `translation_naming_style` and
  `translation_output_scale_factor`: select a reviewed registry subset, existing
  naming helper and storage multiplier. Legacy naming and fractional storage
  remain the public defaults; the VM notebook explicitly selects OLI/OLI2,
  `micasense` names and fractional reflectance multiplied by1000.

The camera geometry and mask are written in bounded rows to derived H5 metadata;
new-mode correction application uses bounded strips. The existing producer still
loads one flight's reflectance cube in memory, so VM RAM must accommodate it plus
correction and QA arrays. Changed coefficients/camera/masks invalidate downstream
stages; changed fit identities preserve prior model JSON in separate model
folders. The VM runner gives changed declarations/implementation fresh output
roots, preserving old calibrated products. Normal bulk analysis is not invoked
and no pixel-scale bulk cache is introduced.

The notebook stages original camera files from explicitly associated original-year
collections, separately from 10cm/10k raster derivatives. It checks the original
H5 SHA-256 and exact retained TIFF/H5 values; the execution calibration records
that unchanged-value source derivation. Provider files are preserved. Use the established UTC manifest convention and the supplied camera-assignment/height interpretation. Actual mosaic contributors and independent pose/height certification remain distinct limitations of the chosen geometry scenario. Goldhill CRS overrides are source-specific; camera coverage is recorded in the dated location catalog. The
existing approved correction/model gates remain in force; frozen experimental
adapters and the three-site10% mask are not silently promoted to production.

Uploads use dedicated identity-named collections under `spectralbridge_processed`.
Every payload file receives transfer checksum verification and a full remote
SHA-256 readback, one temporary object at a time on persistent VM storage. Only
then is `completion/campaign_complete.json` uploaded and itself read back. Changed
payloads receive different destinations, so an old completion marker cannot
certify partially replaced data. Pilot scope, caution statuses and failed flights
remain explicit; byte verification does not establish scientific accuracy.

### Data Store locations verified 2026-11-30

Live authenticated listings confirmed all 43 configured year-package locations:
17 from 2023 and 26 from 2024. Raster/H5/terrain inputs are under
`output/summer-{year}-10cm-10k/<ExportPackage>/`; each camera CSV is under
`output/summer-{year}/<same ExportPackage>/`, beneath
`i:/iplant/home/shared/earthlab/macrosystems/field-data/`.
The existing notebook roots are correct. Its template now records exact camera
filenames and per-package file paths from the dated catalog
`provenance/drone-datastore-locations/2026-11-30/notebook_paths.json`.

CW1's folder is dated August 8 while its camera filename says August 16; review
association and timing before use. The located `aligned_dem.tif` is not thereby
validated as a physical-height surface. The notebook still selects the repository
Niwot AOP polygon layer; separate UAS polygon candidates are available in the
Data Store's `analysis_ready_polygons` collection and need deliberate selection
for campaign-wide polygon extraction. The additional Table Mountain collection
under `output/other-10cm-10k` is outside the default 2023/2024 mapping. Detailed
listings, scope notes and reproduction commands are saved beside the catalog.

## Four-flight identity-brightness integration test

Use [the CyVerse identity-test notebook](https://github.com/earthlab/spectralbridge/blob/main/examples/drone_cyverse_identity_test.ipynb)
for the user-selected four available region/year combinations: SPR1 (Southern
Rockies 2023), Kremmling 2 (Southern Rockies 2024), MTST 13 (Northern Rockies
2024), and Sisters Ranger 14 (Cascades 2024). The configured manifest has no
Northern Rockies or Cascades flights in 2023.

The notebook stages immutable sources on persistent VM storage, audits exact
TIFF/H5 retained values and ancillary grids, and writes per-flight identity
brightness JSONs: gain 1 and offset 0 at every actual source wavelength. Their
`REVIEWED` status describes the deliberate identity operation; their explicit
`SOFTWARE_INTEGRATION_TEST_ONLY` purpose states that they are not measured
calibration. The purpose survives native radiometry metadata.

Run those records only with `run_vm_campaign(..., scope='integration_test')`.
They cannot count as the required production pilot or be uploaded as a verified
campaign. Source-unit, geometry, correction and translation QA guards still
apply. An identity operation cannot establish an unknown input reflectance scale.

The November 30 four-flight real-data test **completed locally using actual
CyVerse input bytes**: both topographic and BRDF corrections, OLI/OLI-2
translations, native and translated full-flight Parquets, and all required QA
artifacts. There were zero blocked or failed stages. The same notebook is wired
for the VM; a Linux VM execution is a separate deployment check.

The notebook now loads the source-hash-bound four-flight settings automatically,
binds per-flight identity JSONs, and selects the audited fractional translation
registry. No manual execution JSON or guessed universal scale is needed for
these exact inputs. Original vendor mosaics were retrieved to measure the
historical per-band normalization: SPR1 and the first two MTST bands require
nonzero decoding offsets. The source-lineage evidence preserves residuals,
including historical SPR1 boundary discrepancies; no upstream pixels were repaired.

Camera geometry uses the explicitly recorded nearest-position, same-package
DEM/camera-height scenario with zero added vertical offset. Scientific QA retains
`caution` because exact mosaic contributors are unknown. The QA renderer also
reports extreme-delta warnings; software completion does not erase them or
establish independent calibration accuracy. These are isolated identity tests,
not production calibration products, and none were uploaded. Full extraction
avoids applying the old Niwot-only polygon file to other regions.

All translated finite pixels and their NoData masks were checked independently
against native decoding and registry arithmetic; source hashes and restart reuse
were checked. The retained source H5 metadata say862nm for the last band;
no undocumented wavelength change is introduced. Existing wavelength matching
and its tolerance are recorded in the translation provenance.
See the [execution report and reproducible settings](https://github.com/earthlab/spectralbridge/tree/main/provenance/drone-identity-integration/2026-11-30).
These four exact-source settings are not automatically applied to the other39
campaign packages.

## Source alpha is not a dark-pixel mask

The November30 MRS2 investigation found a separate source-validity defect in a
legacy `10cm-10k` export. Its original vendor TIFF explicitly declared an alpha
channel; the derivative retained the scaled channel but lost its alpha role.
Finite transparent white background then entered correction fitting. Exact
TIFF/H5 equality confirmed that both copies contained the same values; it did
not establish a valid measurement footprint.

Independent controls kept the same angles, kernels, estimator and QA thresholds.
For475nm, the legacy source produced1,034,898unresolved topographic-plus-BRDF
predictions. Keeping only the original fully opaque footprint produced zero;
regenerating from the original with alpha handled before interpolation also
produced zero. The bright road remained in both controls. These are measured
MRS2 observations, not universal package constants. Dark-pixel masks11–80% did
not cure the contaminated source.

Use `prepare_alpha_aware_vendor_reference()` in `scripts/drone_cloud_workflow.py`
when explicitly preparing a new product from an authoritative original with a
**declared** alpha channel. It masks transparent input before bilinear
interpolation, writes a fresh source on the requested grid, preserves a typed
unit decoder and internal footprint mask, and records source hashes/recipe.
`link_reference_terrain()` strictly checks the unchanged aligned terrain grids.
No legacy pixels, original files, reflectance thresholds or QA gates are changed.
An unclassified eleventh channel is never guessed to be alpha. Opaque bright
features (including roads), valid darkness and zero reflectance are preserved.

The VM runner supports the explicit per-flight `vendor_original` source recipe:
remote original path, selected spectral band identities, source radiometry,
storage multiplier and FWHMs. `source_sha256` then identifies the original vendor
mosaic; the legacy raster supplies only the requested destination grid. Other
flights need their own source association and footprint review, not an MRS2 name
exception. The source recipe and normal restart signatures separate these new
products from the preserved legacy runs.

For a single calibration delivery without a brightness correction, use
`scope='calibration_baseline'` with `brightness_mode='none'` and
`brightness_json=None`. The producer receives `brightness_calibration=None`;
it does not generate or compose identity gains/offsets. Required source-unit
decoding, topo/BRDF, translation and QA remain enabled. This baseline cannot
satisfy the ordinary production pilot gate. The source settings/recipe and the
MRS2 report are under
[the dated calibration evidence](https://github.com/earthlab/spectralbridge/tree/main/provenance/drone-calibration-translation/2026-11-30/mrs2-no-brightness).

All ten MRS2 BRDF bands pass after the alpha-aware source preparation, without a
dark-pixel mask or brightness correction. This establishes computational support;
weak scene-wide angular relationships and assumed camera contributors still do
not demonstrate independent physical BRDF accuracy or remove road/vegetation
heterogeneity. The original mask trials and their failures remain recorded.

### MRS2 matched null deliveries and normalized 10K target storage

The current VM production notebook explicitly selects translated target storage
`OUTPUT_SCALE_FACTOR = 10000.0`: stored = fractional reflectance ×10000,
with decoder 0.0001 and zero offset in the ENVI header. This is storage encoding,
not brightness calibration. Native corrected MicaSense products retain their
source-specific affine decoder; do not apply the target decoder to them.
USGS Landsat Collection 2 native DN instead uses scale 0.0000275 and offset −0.2;
normalize those observations to fractional reflectance before comparing.
Historical 1K deliveries remain valid with their own declared 0.001 decoder.

MRS2 `unmasked_null` and `masked10_null` refer to no brightness calibration;
the latter applies the existing fixed relative-visible threshold of 10% of
pre-correction positive-mean p95. It does not remove the darkest 10% of pixels.
Both use original declared alpha before interpolation and identical geometry,
translation coefficients and target units. The earlier invalid legacy-source
mask trials remain recorded separately.

The full-flight Parquet reflectance columns remain physical fractions (their
`spectralbridge.reflectance_units` metadata is `physical_reflectance_v1`).
The 10K multiplier applies to translated ENVI raster storage, not those tables.

## NIWO masked MicaSense-to-HLS brightness values

Added **2026-12-03**: the supplied, unchanged
`micasense_to_hls_niwo_20230814_masked.json` is packaged under
`src/spectralbridge/data/brightness/`. The provider describes these as **draft**
median percent adjustments from 23 ROIs (115 ROI-band pairs), comparing the
2023-08-14 shade-masked MicaSense-to-OLI product with
`HLS_L30_NIWO_08202023`. The filename's acquisition date is not its addition date.
On **2026-12-03**, the user clarified that NIWO is the calibration site and
these values are intended as the **general brightness correction across drone
analyses**, including other sites and dates, for this five-band MicaSense-to-OLI
relationship. NIWO in the filename records calibration provenance; it is not a
site restriction. This intended application scope does not by itself establish
independent cross-site validation. The supplied draft JSON is preserved unchanged.

Opt in through the existing drone translation workflow:

```python
result = spectralbridge.run_drone_pipeline(
    input_h5_dir="data/drone", output_dir="output/drone-niwo-brightness",
    apply_translation=True,
    translation_target_sensors=["Landsat_8_OLI"],
    translation_brightness_system_pair="micasense_to_hls_niwo_20230814_masked",
    # Supply the usual reviewed translation coefficients/weighting and input metadata.
)
```

The five entries follow the five-band OLI target order: coastal, blue, green,
red, NIR (OLI B1–B5), with gains **4.04203%, 0.627942%, 7.314622%,
11.266579%, 0.290718%**. The consumer checks target wavelengths and band
identities. It applies `translated_value *= (1 + percent / 100)` after the
affine translation and before optional storage scaling. Positive values brighten;
no inverse-ratio formula is substituted. NoData is preserved, and native
MicaSense products remain unchanged. This option does not create a shade mask:
record the processing-mask provenance for each flight. The campaign runner
requires an explicit mask for this masked-product correction.
It is separate from the pre-correction `brightness_calibration` input and the
legacy `apply_brightness_adjustment` flag.

The default remains off. Translation header metadata and its JSON sidecar retain
the complete supplied configuration, draft status, application stage and SHA-256;
the restart signature includes them so a changed selection cannot reuse an
unadjusted product. Use a separate output directory to retain both comparisons.
