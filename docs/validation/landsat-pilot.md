# Landsat HLS references, pure pixels and independent comparisons

**Updated 20 November 2026.** The current PFT reference study uses **Landsat HLS
L30 NBAR, version 2**, not the earlier Collection 2 surface-reflectance dataset.
The independent R10C sensor-comparison pilot below remains a separate historical
experiment; its scene, scaling and findings have not been relabelled as HLS.

## Which Landsat product are we using?

| Property | Current PFT reference dataset | Earlier independent sensor pilot |
| --- | --- | --- |
| Product | NASA Harmonized Landsat–Sentinel-2 **L30 v2 NBAR**, Landsat-derived | Landsat 8 Collection 2 Level-2 surface reflectance |
| Observations | Landsat 8/9 OLI-family observations on the HLS 30 m grid; nine selected 2023/2024 granules | One next-day Landsat 8 acquisition at R10C |
| Directional correction | HLS c-factor BRDF normalization to nadir and its recorded solar reference | No HLS NBAR normalization |
| Stored-value conversion | Valid reflectance DN × **0.0001**; −9999 is fill | Valid SR DN × **0.0000275 − 0.2** |
| Research role | Provisional high-cover PFT references and patch-level tests | Actual-sensor agreement after common-grid aggregation |

L30 denotes the **Landsat-derived** product; S30 is Sentinel-2-derived and is not
substituted in this dataset. The seven reflective bands used here are B1 coastal,
B2 blue, B3 green, B4 red, B5 near-infrared, B6 SWIR1 and B7 SWIR2. These are the
seven channels in this analysis, not a claim that Landsat has only seven bands.
The drone has only five analogous channels; no drone SWIR values are invented.

HLS uses globally fixed BRDF coefficients, not the locally fitted drone model.
NBAR does not establish identical angular/topographic processing across sensors.
The HLS grid differs from the native Collection 2 grid: the inspected grid phase
differs by 15 m in each axis. We rebuilt footprints and cover fractions on the
**actual HLS grid** rather than copying older native-Landsat pixel selections.
See [NASA's BRDF description](https://hls.gsfc.nasa.gov/brdf-adjustment/), the
[HLS L30 v2 product DOI](https://doi.org/10.5067/HLS/HLSL30.002) and
[the HLS v2 dataset paper](https://doi.org/10.1016/j.rse.2025.114723).

## How the reference search works

![Evidence workflow from reference proposals through footprint screening, HLS quality checks and independent patch-level analysis.](../images/validation-updates/pure-pixel-workflow.jpg)

1. **Propose reference areas without choosing by their spectra.** Public land-cover
   products locate candidates; they do not certify PFT identity. Dated aerial
   imagery supports frozen mapped-cover interpretations. The PFT categories are
   researcher-defined; initial reference interpretations were proposed with Codex
   assistance and still require independent human review. Mixed, shadowed,
   ambiguous and unreviewed areas remain unknown/excluded rather than being
   assigned to the preferred class.
2. **Use the entire 30 × 30 m cell.** Intersect its projected HLS footprint with
   mapped target cover. The main rule is at least **95% nominal mapped cover**,
   not a pure-looking centre point. Save the cell centre, CRS, HLS row/column,
   patch identity, cover geometry, fractions and source imagery identity.
3. **Retain structural uncertainty.** Evergreen screening also uses no-fill,
   first-return height occupancy above 5 m. The lidar is from 2016/2018, before
   the 2023 reference imagery. Tall structure is not direct proof of current
   evergreen PFT cover, species, canopy fraction or temporal stability.
4. **Match place, season and reference date.** The search allows multiple years
   at the same location/season, rather than restricting itself to drone flight
   dates. The recorded search window is ±21 days around the seasonal anchor;
   selected HLS scenes must be in the aerial-reference year and within 45 days
   of its date. Repeated years are not automatically new independent patches.
5. **Screen HLS quality before retaining spectra.** Reject fill and all lower-six
   Fmask flags: cirrus, cloud, cloud/shadow adjacency, shadow, snow/ice and water.
   Reject high aerosol; retain the aerosol category explicitly, including
   climatological aerosol when present. Require the cell and its 5 × 5-pixel
   (150 m-wide) neighbourhood to pass, matching grid/date, and seven finite
   decoded bands. HLS Fmask is not Collection 2 QA_PIXEL/QA_RADSAT; we do not
   claim an unavailable per-band saturation check was performed.
6. **Group nearby cells into spatial patches before inference.** Retain all
   reviewed passes under the fixed policy. Neither spectral similarity nor a
   favourable classifier result promotes a candidate to a pure reference.

### Run the screening without an AI agent

The manifest-driven local workflow runs with ordinary Python and requires no AI
account, API key, or agent. It consumes **frozen reference interpretations**;
it does not infer biological labels or recreate the initial visual review.
Historical research scripts remain available in `examples/publication_figures/`.
The shared numerical screens are now in
`src/spectralbridge/hls_reference_screening.py`; the local orchestration is in
`src/spectralbridge/hls_references.py`.

From a source checkout with SpectralBridge installed:

```bash
python -m pip install -e .
python -m spectralbridge.hls_references --manifest inputs.json --output output/hls-references-v1
```

The manifest has `schema_version: 1`, a nonempty `references` array and a nonempty
`granules` array. Paths resolve relative to the manifest, not the working directory.
This abbreviated example shows the complete field structure; replace its invented
reference and paths with frozen scientific inputs:

```json
{
  "schema_version": 1,
  "references": [{
    "reference_id": "photo-001",
    "category": "Herbaceous",
    "patch_group_id": "patch-001",
    "reference_source": "dated aerial image ID and frozen interpretation provenance",
    "epsg": 32613,
    "easting": 500000,
    "northing": 4400000,
    "aerial_date": "2023-08-20",
    "seasonal_anchor": "2023-08-20",
    "target_geometry": {
      "type": "Polygon",
      "coordinates": [[[499940,4399940],[500060,4399940],[500060,4400060],[499940,4400060],[499940,4399940]]]
    }
  }],
  "granules": [{
    "id": "local-HLS-L30-v2-granule",
    "date": "2023-08-21",
    "fmask": "rasters/Fmask.tif",
    "bands": {
      "B1": "rasters/B01.tif", "B2": "rasters/B02.tif",
      "B3": "rasters/B03.tif", "B4": "rasters/B04.tif",
      "B5": "rasters/B05.tif", "B6": "rasters/B06.tif",
      "B7": "rasters/B07.tif"
    }
  }]
}
```

`target_geometry` uses **projected coordinates in the supplied UTM EPSG**, despite
using GeoJSON geometry syntax. It is the frozen target-cover geometry after all
unknown/shadow/boundary exclusions; the command does not apply those exclusions
again. The easting/northing anchor defines the original native-source pixel
centre and the 240 m reference context, not an arbitrary HLS cell centre.
Candidate whole HLS footprints are enumerated inside that context.
`seasonal_anchor` records the historical seasonal reference date; its month/day
is applied in the aerial-reference year. Supply original, unscaled HLS L30 v2
files with their native fill values. The caller supplies granules explicitly;
this command performs no catalogue discovery or downloads.

For structural references, replace `target_geometry` with `structural_array`,
`structural_date` and `structural_project`. The array is the historical 240 × 240
NumPy height grid: 1 m bins, x increasing eastward, rows increasing northward
(south-up), originating at anchor minus 120 m in each axis. Missing observations
remain NaN. Supply dates as ISO `YYYY-MM-DD` strings. Historical lidar remains
structural evidence rather than current PFT truth. Supply frozen
`patch_group_id` values to preserve spatial sampling units; the command does
not regroup patches or treat repeated years as independent patches.

The output contains:

- `hls_qa_audit.csv`: every enumerated reference-cell/granule combination,
  cover/support fractions, date/QA results, conflicting-label and duplicate-reference
  exclusions, and rejection reasons.
- `selected_observation_audit.csv`: date/QA-ranked choices, seven decoded bands
  and finite-band flags, including choices subsequently excluded for nonfinite data.
- `hls_l30_nominal_95pct_observations.csv`: retained nominal-cover references.
- `hls_l30_strict_source_support_95pct_observations.csv`: the separate 120 m
  source-support sensitivity subset.
- `run.json`: policy, source/code SHA-256 identities, output hashes and completion.
- `granule-*.json`: verified per-granule QA checkpoints for interrupted runs.

The selection preserves the existing ranking: reject conflicting category
proposals before QA, resolve duplicate references by descending source-support
fraction then nominal fraction and stable reference ID, and prefer
non-climatological aerosol followed by seasonal offset, aerial-date gap and
granule ID. Source-support fraction is a historical duplicate tie-breaker,
not an additional primary acceptance threshold. A chosen observation with missing
bands is excluded without searching for a spectrally favourable replacement.
High aerosol is rejected at the central cell; the surrounding 5 × 5 context
requires no fill or lower-six-bit flags, without an additional aerosol threshold.

Rerunning the same command reuses a completed run only after verifying its output
hashes. Interrupted runs reuse valid granule QA checkpoints; corrupt derived
outputs are regenerated. Changed inputs, policy or code require a new output
directory. Source hashing reads each supplied file in bounded blocks (and thus
adds full file reads); pixel extraction itself uses small windows and point
samples. Inputs are never rewritten. Empty retained cohorts are explicit valid
screening outcomes, not evidence of purity or a reason to relax thresholds.

This interface is tested end to end using offline synthetic rasters. It does not
by itself distribute the historical aerial/lidar inputs or promise that a new
manifest reproduces the published 1,241-cell cohort. Exact historical reproduction
also requires the complete original reference inputs, candidate granules and
frozen patch identities, including rejected contexts. Biological interpretations
remain supplied inputs requiring independent review.

### Human validation of AI-assisted selections

AI-assisted cover descriptions are retained as **proposals**. Human review is a
separate recorded stage; neither the program nor an agent fills in approvals.
The candidate-cover and QA tables remain available regardless of review status.
Only explicit human `accept` decisions populate the separate human-accepted
cohort. An absent review file or an unanswered row produces no human approval.

First run the screening and export a review template:

```bash
python -m spectralbridge.hls_references --manifest inputs.json --output output/hls-candidates-v1 --review-template reviews/hls-v1.csv
```

Include the original AI-assisted interpretation in each manifest reference's
optional `interpretation` field. The review CSV preserves that description, the
proposed category, source identity, aerial date, projected full footprint and
nominal/source-support fractions. A proposal hash binds the decision to the
reference metadata, geometry or structural-array content, and exact footprint.
References lacking an archived description have a blank description; the
pipeline does not invent one. Use the dated source imagery and the existing
pixel atlas to inspect each **whole footprint**, its cover exclusions and growth
form; for evergreen references inspect structural evidence and its acquisition
date as well. This is visual reference validation, not validation by a
favourable Landsat spectrum or classifier result.

A person edits only `decision`, `reviewer`, `reviewed_on`, `notes` and
`suggested_category` in the CSV:

- `pending`: no completed decision; this is the default.
- `accept`: accept the current proposal without changing its label/geometry.
- `reject`: exclude it from the human-accepted cohort and explain why in `notes`.
- `revise`: request a revised label or boundary, explain the change in `notes`
  and optionally supply `suggested_category`. Revision does not relabel a
  reference or authorize the existing proposal.

Completed decisions require a named reviewer and an ISO `YYYY-MM-DD` date.
Partial review files are allowed; omitted proposals remain pending. All evidence
columns must remain unchanged. To revise a reference, create a new manifest
version and a new review rather than editing the evidence in the CSV. Stale,
unknown, duplicate or evidence-altered decisions fail explicitly. The template
export never overwrites an existing file containing reviewer work.

Consume the recorded decisions in a **new** output directory:

```bash
python -m spectralbridge.hls_references --manifest inputs.json --output output/hls-reviewed-v1 --review-decisions reviews/hls-v1.csv
```

`human_review_proposals.csv` is the owned blank proposal template;
`human_review_audit.csv` records all retained candidates' current human decisions.
`hls_l30_human_accepted_95pct_observations.csv` contains only human-accepted
candidates that also passed the numerical screens. The original nominal table
retains rejected, revision-requested and pending candidates with their review
statuses, preserving the selection history. Review-file hashes are part of run
identity; amended decisions require a new output version.

`human_review_accepted` records the supplied visual acceptance;
`pft_purity_verified` remains false. Reviewer names are recorded attestations,
not authenticated identity checks. This workflow does not establish an
independent field measurement, blinded validation or inter-reviewer agreement.
No historical proposals have been automatically promoted to human-validated
references. The current implemented route retains AI-assisted proposals and
adds human review; it does not replace them with automatic NAIP PFT labeling.

### Final spectral check: pixel purity index (PPI)

The local reference workflow appends a **pixel purity index** diagnostic after
cover/date/QA screening and consumption of any supplied human decisions. PPI
projects spectra onto many random directions and counts how often each pixel
falls at a projection extreme. This is the random-projection method described
in the [ENVI PPI documentation](https://www.nv5geospatialsoftware.com/docs/pixelpurityindex.html).
The package implements its own explicit seeded and batched variant: the
installed Spectral Python helper uses global random state and different tie
handling, so it is not used for these restart-sensitive diagnostics.

For each HLS granule supplying a retained candidate, the comparison population
contains **all unique core/context-QA- and date-valid, seven-band-finite cells
within the supplied 240 m reference contexts**, including cells that failed
the 95% mapped-cover screen. Repeated/overlapping reference contexts do not
multiply a physical pixel. No category or human decision selects background
membership. This is a **context-relative** PPI, not a whole-scene PPI: extremes
outside these contexts are not searched. Unused granules are reported as
`no_selected_candidates` rather than needlessly reading their bands again.

The spectral inputs are the seven direct fractional HLS NBAR bands, B1–B7.
They are mean-centered, without per-band standardization, brightness
normalization, whitening, MNF transformation or clipping negative reflectance.
This differs from an ENVI workflow on noise-normalized MNF components. No noise
model is inferred from the aerial imagery or historical lidar.

The explicit defaults are **10,000 projections, seed 0 and threshold 0.0**:

```bash
python -m spectralbridge.hls_references --manifest inputs.json --output output/hls-with-ppi-v1 --ppi-iterations 10000 --ppi-seed 0 --ppi-threshold 0.0
```

Independent Gaussian vectors are normalized to unit length using a local PCG64
random generator. For projection \(k\), pixel \(i\) is counted when its projected
value lies at or within `threshold` of either endpoint of that population's
projection. The threshold is an **absolute distance in fractional-reflectance
projection units**, not a percentage, cover fraction, standardized noise unit,
or native Landsat DN. A positive threshold includes nearby spectra. At zero,
all exact endpoint ties are counted. A pixel is counted at most once per
direction, including overlapping endpoint intervals. These tie and counting
rules are recorded rather than assumed to match proprietary ENVI output.

`ppi_extreme_count` is the number of hits; `ppi_extreme_fraction` divides it by
the number of effective (nonconstant) projections. The latter is an extremeness
frequency, **not percent material purity**. Constant populations, populations
with fewer than two spectra, and zero-range projections do not supply evidence
of purity. Unassessable candidates have an explicit status and blank count/rate
rather than an apparent passing score. A zero count in an assessed population
means the pixel was not an endpoint for these directions, not proof that its
biological label is wrong. In particular, a pure but spectrally redundant class
need not form an extreme of the chosen population, while noise or an anomalous
spectrum can form an extreme.

Outputs add:

- `ppi_candidate_diagnostics.csv`: every retained candidate, original/review
  information, score, status, background size and projection settings.
- `ppi_background_scores.csv`: the exact background pixel identities,
  coordinates/CRS, grid indices and scores, without a cached reflectance cube.
- `ppi_population_summary.csv`: per-granule status, QA/date-valid population,
  exclusions for missing bands, effective iterations and nonzero-count totals.
- `ppi_convergence.csv`: cumulative effective iterations, number of pixels ever
  counted, newly counted pixels, and mean absolute change in hit frequencies at
  each 1,000-projection checkpoint and the final iteration. The first change is
  measured against zero. These records permit convergence inspection; no plateau
  or convergence is automatically asserted.
- `ppi-granule-*.json`: content-verified per-granule projection checkpoints.

PPI fields are also appended to the nominal, strict-support and human-accepted
reference tables. Counts are conditional on their recorded granule/population;
they are not directly interchangeable across different backgrounds. Changing
PPI settings requires a new output version. Complete runs verify output hashes,
and incomplete runs can reuse valid granule PPI checkpoints.

The final check is **diagnostic**: no PPI cutoff is imposed, no original
selection or human decision is changed, and `pft_purity_verified` stays false.
A future numerical acceptance cutoff would require a separately declared policy
and evaluation; selecting references for favourable spectra would also change
the interpretation of subsequent separability tests. PPI itself does not
independently confirm PFT identity, canopy cover or the correctness of the
AI-assisted interpretation.

Projection work is batched in both pixels and directions, with temporary arrays
bounded by the configured batch sizes rather than pixels × all projections.
The final stage adds one point-sampling pass over the contextual background;
source-file hashing retains the existing full-file verification passes.
Persistent score/checkpoint storage scales with the supplied context cells,
not the full HLS scene. Projection progress is printed at report boundaries.
Implementation tests use synthetic endpoints, mixtures, ties and anomalous or
missing inputs. The [3 December full-cohort rerun](#full-cohort-rerun-and-inspection-deliverables)
records actual PPI results for the archived study; the implementation tests remain
synthetic fixtures.

### Full-cohort rerun and inspection deliverables

On 3 December 2026 the frozen **1,241 cells / 61 contexts / nine original selected
HLS granules** were rerun without new AI interpretation or new reference/source
selection. The saved NAIP arrays, annotation geometries, structural grids and
original source identities were hash-verified. Bounded actual HLS windows were
staged on each source's original grid, with source fill outside the copied
windows. This is a complete rerun of the retained cohort, not a new expansion or
repeat of the original full candidate-date discovery search.

The deterministic entry point is:

```bash
python -m pip install -e '.[landsat]' reportlab pypdf 'Pillow>=10.1'
python scripts/rerun_hls_cohort.py
python scripts/verify_hls_cohort_inspection.py --input output/landsat_cohort_review_20261203
python scripts/package_hls_inspection.py --input output/landsat_cohort_review_20261203
```

The first run needs network access to stage public Planetary Computer HLS COG
windows. Subsequent runs verify and reuse those snapshots. The saved NAIP and
lidar arrays must be present in the archived source locations; no agent is
called to recreate missing interpretations. `--stage-only` stages inputs without
running analysis. `--report-python /path/to/python` allows the PDF renderer to
use a separate environment containing ReportLab, Pillow and pypdf. Scientific
computation stays in the environment running the main command.

The two inspection deliverables are:

1. `output/landsat_cohort_review_20261203/pixel_ledger.html` and its complete
   `pixel_ledger.csv`: all cells, stable review IDs, geographic/projected centres,
   exact footprint bounds/size/area, EPSG and projection WKT, proposed category,
   disjoint composition fractions and their evidence basis, source identities,
   acquisition dates, seven-band reflectance, quality tests, 120 m and shifted
   footprint sensitivities, PPI settings/counts/frequencies/populations, review
   status and links to dated per-cell photo/mask images. The HTML supports
   filtering and full-statistic image inspection; the CSV retains full precision.
2. `output/pdf/landsat_full_cohort_ppi_inspection_20261203.pdf`: a new complete
   human inspection report with all cells' images, composition and test/PPI
   statistics, original descriptions, source/date caveats and a patch index.

`human_review_decisions.csv` starts pending, includes matching review/image IDs,
and is never overwritten on rerun. It can be consumed with the documented
`--review-decisions` workflow into a new version. The inspection HTML's relative
image paths remain portable when its `pixel_images` folder is kept alongside
it; absolute `image_url` fields are conveniences for the originating workstation.
The inspection ZIP groups the table, images, blank review template and explanatory
metadata. It is an inspection package, not a redistribution of the full original
scientific source archive.

The rerun reproduces original membership and acquisition assignments; all seven
bands agree exactly. The maximum retained nominal-cover difference is below
7 x 10^-16 and source-support difference below 6 x 10^-16. Four serialized source
polygons required an explicitly recorded zero-width topology normalization;
original source files were preserved, total area change was below 1.4 x 10^-10
m2, and retained-cell cover/support fractions were checked against the archive.
No biological boundary was reinterpreted. The 120 m subset remains 362 cells;
3 m and 5 m sensitivity results are recomputed and checked against the earlier
review ledger.

PPI is assessed for all 1,241 candidates using 4,955 granule-specific background
observations and 10,000 projections per population. **136 candidates have at
least one extreme hit**. This is a spectral-extremeness diagnostic, not an
estimate that only 136 candidates are biologically pure. No PPI cutoff changes
the cohort; human acceptance remains pending. The verifier independently
recalculates PPI from the staged raw bands using a separate vectorized oracle,
checks composition partitions and projections, reproduces earlier cover/shift
metrics, and checks every image and report membership identity.

Machine-readable evidence lives beside the ledger (`cohort_comparison.json`,
`verification.json`, `report_manifest.json`, `delivery_manifest.json`,
`archive_inputs.json`, explicit `inputs.json`, source-window metadata and the
shared `screening/` audits). The dated compact provenance index is under
`provenance/landsat-pure-pixels/2026-12-03/full-cohort-rerun/`.

### What does “pure” mean here?

It means **passing a declared reference screen**, not independently proven
material purity. Nominal mapped cover, resampling support, georegistration
sensitivity, image quality and correct biological labels are different questions.

![Diagram distinguishing nominal 30 metre cover, the conservative 120 metre source-support area and the separate quality neighbourhood.](../images/validation-updates/pixel-support-definitions.jpg)

The additional **120 × 120 m** bounding area of 4 × 4 native source pixels is a
conservative, unweighted resampling-support sensitivity. It is not the optical
point-spread function, signed cubic-convolution weights, a standard HLS purity
requirement or a confidence bound. Unknown area can lower its score without
proving contamination. It is distinct from the 150 m Fmask neighbourhood.

Nine tested Cartesian shifts at −d, 0, +d in each axis provide another diagnostic:
1,013 current cells retain 95% cover at all tested 3 m shifts, and 974 at all
tested 5 m shifts. Those are **per-axis** shifts; diagonals reach about 4.2 m and
7.1 m. They are not measured registration errors, continuous worst-case bounds
or confidence intervals, and do not silently change the main cohort.

## Current expansion and Figure 4

The dated working cohort contains **1,241 cells in 61 patches**, expanded from
496 cells in 24 patches. Labels remain provisional; no independent purity
confirmations were recorded at the review checkpoint.

| Category | HLS cells | Spatial patches | Pooled supported contrasts | Correct held patches |
| --- | ---: | ---: | ---: | ---: |
| Deciduous | 165 | 12 | 4/4 | 11/12 |
| Evergreen | 364 | 11 | 4/4 | 11/11 |
| Herbaceous | 288 | 14 | 4/4 | 14/14 |
| Woody shrub | 339 | 15 | 4/4 | 13/15 |
| Non-vegetated & dead | 85 | 9 | 4/4 | 9/9 |

![Figure 4 showing five PFT spectral panels and the current sensor-specific separability and held-out identifiability table.](../images/validation-updates/figure-4.png)

Both rows use the same expanded HLS cells. Panel A normalizes each cell by its
B1–B5 sum, then plots category medians and interquartile ranges; it does not plot
confidence intervals or squared-unit variance. Panel B uses seven-band **direct
NBAR patch medians**, without that plot normalization. Other sensors use their
recorded cohorts/protocols; the rates are not a controlled comparison of sensor
accuracy. Figure 4's older drone reference table is separate from the new
three-site translated calibration experiments below.

## Which tests verify what?

| Check | Evidence supplied | What it does not establish |
| --- | --- | --- |
| Geometry and source identity | Recomputed nominal/source fractions for all 1,241 cells agree within 10⁻⁸; IDs, grid, dates, seven-band completeness and stored-source hashes are checked | Independent PFT truth or perfect physical registration |
| Retention/rejection audit | All candidates/date QA, source footprints and excluded/unknown areas are retained; a cover-pass cell can still fail HLS quality | That a high cover fraction overrides cloud/shadow or date problems |
| Separability | Whole-patch synchronized maximum/integrated NPC, equal band weights, Holm across ten planned PFT pairs | Reliable classification, causal PFT mechanisms or universal geographic separation |
| Identifiability | Fixed training-only StandardScaler and balanced logistic regression, C = 1; leave one entire patch out | Independent new-region accuracy or independently validated labels |
| Sensitivity and human review | Separate 120 m/shift screens, pooled versus within-region tests, and cell-by-cell review materials | A reason to choose whichever cohort produces the strongest result |

NPC enumerates assignments exactly up to 100,000; larger spaces use the observed
assignment plus 99,999 reproducible random whole-patch assignments. All ten
**pooled** pairs pass the current Holm family. Within-region tests support only
**two of three testable pairs**; seven have no mixed-region support. PFT and
region remain strongly confounded. Collection/analysis has been exploratory
across rounds; the ten-pair adjustment does not control every historical look.

Whole-patch identification is **58/61 correct (95.1%)**. That is accuracy for
these labelled held patches, not a 95.1% estimate of reference purity or arbitrary
new-region performance. Increasing adjacent-cell counts does not create new
independent patches or resolve a missing class in training. The 120 m sensitivity
contains 362 cells/30 patches, six supported pooled pairs and 28/30 correct
held-patch predictions. Its different result remains visible.

The [whole-spectrum methods guide](pft-methods.md) defines the statistics; the
[BRDF/drone findings](drone-findings.md#does-brdf-improve-the-result) discuss the
separate correction-benefit audit. That audit uses a different declared
five-band/five-fold protocol and must not replace Figure 4's seven-band LOPO
numbers.

## Review and reuse the evidence

- [Team review guide — 22 pages, approximately 5 MB](../downloads/landsat-pure-pixel-review-guide.pdf): definitions, easy and problematic cases, rejection examples and review directions.
- [Complete pixel atlas — 126 pages, approximately 27 MB](../downloads/landsat-pure-pixel-complete-atlas.pdf): every retained cell, dated source imagery, proposed label/rationale, exact centre/grid and evidence ledger. Proposals are not independent confirmations.
- [Figure 4 PDF](../downloads/figure-4.pdf), [full caption](recent-evidence/figure-4-caption.md) and [standalone code/data ZIP](../downloads/figure-4-reproduction.zip).
- Machine-readable [class summary](recent-evidence/hls_class_summary.csv), [all pairwise tests](recent-evidence/hls_pairwise_tests.csv), [held-patch predictions](recent-evidence/hls_held_patch_predictions.csv) and [cohort comparison](recent-evidence/hls_cohort_comparison.csv).
- [Dated website source identities and SHA-256 hashes](recent-evidence/manifest.json).

The team review CSV in the source work bundle has stable IDs and blank reviewer,
decision, revised-PFT, confidence and issue fields. Review decisions are recorded
separately; they do not automatically edit original acceptance flags. Freeze a
new reviewed cohort after resolving disagreements. The atlas is not a blinded
validation experiment and does not replace contemporaneous ground observations.

---

## Historical independent sensor pilot: Collection 2, not HLS


!!! warning "Current empirical scope: one next-day acquisition pair"
    One R10C NEON flight from 15 September 2021 was independently compared with
    Landsat 8 on 16 September. This is not multisite real-sensor validation and
    is separate from the library polygon observations.

## The reusable workflow

Corrected NEON → undarkened synthetic OLI → area-weighted aggregation to actual
Landsat footprints → Collection 2 Level-2 surface reflectance → joint QA and
coverage → agreement diagnostics. Brightness-adjusted synthetic OLI is evaluated
as a paired secondary variant, not silently substituted for the primary result.

1. Inspect all scene candidates and their temporal/footprint/QA suitability.
   Rank usable scenes using the recorded policy; retain rejected candidates.
   Same-day ETM+ is not automatically a compatible seven-band OLI reference.
2. Decode QA_PIXEL fill, dilated cloud, cirrus, cloud, shadow and snow flags;
   reject relevant QA_RADSAT band saturation and terrain occlusion.
3. Use official SR scaling: DN × 0.0000275 − 0.2 on valid stored values.
   Finite negative SR is not automatically clipped. NEON scaling must be
   independently declared or verified from source metadata, never guessed.
4. Aggregate corrected/synthetic data to the actual north-up projected 30 m
   grid using source-cell area intersections. The primary valid-coverage
   threshold is 90% of the **whole** Landsat footprint, not only its overlap
   with available high-resolution pixels. Require joint support across variants
   and all seven bands. Cross-CRS calculations transform source cell geometry.
5. Retain original registration and all accepted cells for primary metrics;
   inspect nine declared ±30 m offsets as sensitivity, not an optimized fit.

The [module reference](../api/scientific-analysis.md) documents
`FlightValidationInput`, `FlightValidationConfig` and
`compare_flight_to_real_landsat`. The
[example](https://github.com/earthlab/spectralbridge/blob/main/examples/real_landsat_validation.py)
accepts explicit source paths and times. STAC discovery needs the optional
`landsat` extra/network; normal numerical tests use offline fixtures/mocks.

## What the pilot shows

![Synthetic OLI and real Landsat imagery plus NIR residual maps and agreement diagnostics for the one R10C pilot.](../images/spectral-library/real-landsat-pilot.png)

[Open the pilot comparison at full resolution](../images/spectral-library/real-landsat-pilot.png)

*The recorded comparison uses a common grid, spatial extent, valid mask and fixed
0–0.4 RGB stretch. Maps and residuals are empirical; no synthetic landscape is
invented. [Open the retained comparison and methods](https://github.com/earthlab/spectralbridge/tree/main/provenance/real-landsat-validation/2026-10-14).*

The primary undarkened comparison has 3,583 footprints in 56 spatial blocks:
pooled seven-band RMSE 0.01477 reflectance, median spectral angle 2.089°, and
bandwise Pearson r 0.810–0.945. Correlation measures association; it is not
radiometric agreement. Bias, MAE/RMSE, identity/Deming fits, Bland–Altman residuals
and spectral angle measure different aspects of agreement.

The nominal lag is +22.37 h, conditional on a legacy NEON timestamp interpreted
as UTC; its suffix does not independently verify timezone. Original alignment
is best among the nine offsets. Higher subpixel heterogeneity accompanies larger
errors. Brightness adjustment gives mixed bandwise changes; the paired overall
uncertainty interval spans zero. Spatial-block intervals preserve local
clustering; individual cells are not independent field replicates.

Before broader claims: resolve time/coefficient-training provenance, add
independent flights/sites, and assess PSF, subpixel alignment and block-size
sensitivity. This pilot does not validate actual PFT abundance maps.

### Local spectral consistency inspection (December 2026)

The version-2 frozen-cohort inspection adds diagnostics using
`spectralbridge.hls_homogeneity`, without new AI image interpretation or selection.
All 1,241 original cells and their previous PPI, composition and QA fields remain.
The comparison uses direct B1–B7 fractional HLS NBAR, without whitening, band
standardization, indices or clipping finite negative reflectance.

For pixel spectrum x, the normalized truncated 5 × 5 Gaussian kernel has sigma
1 pixel (30 m). The center-inclusive weighted mean g gives
`local_gaussian_rmsd = sqrt(mean((x-g)**2))` across seven bands.
`local_gaussian_l2 = sqrt(sum((x-g)**2))` is also recorded: the printed equation 3
in Zhang and Liu (2024), DOI 10.1016/j.isprsjprs.2024.02.018, uses this root-sum
form despite calling it RMSD. The two differ by sqrt(7).

A second mean excludes the center and renormalizes weights. It supplies
leave-center-out RMSD, spectral angle in degrees and signed relative brightness
`(norm(x)-norm(g))/norm(g)`. Common valid support requires seven finite bands,
no fill, no lower-six Fmask flags and no high aerosol. The table records valid
neighbors out of 24, original valid Gaussian weight and partial/full statuses.
No other valid neighbor yields missing metrics, not zero. Zero norms make
angles or relative brightness undefined.

Patch groups are `reference_id × hls_item_id × aerial_year`, using only retained
pixels. Each pixel is compared with its other peers' mean. `patch_avg_cosine`
is the group's average cosine to its inclusive mean, following the paper's
AvgPI formula; it is not Pearson correlation. Singletons have missing patch
scores. These frozen patches replace SLIC regions in this adaptation; fuzzy
clustering, endmember pruning, unmixing and the full LGGS method are not run.
Lower residuals/angles and higher cosine mean spectral agreement with the
specified reference, which can itself be a mixture. None certifies biological
purity or changes membership. Interpret scores with their support counts.

Reproduce the enrichment from the completed original run (no agent required):

```bash
python scripts/add_hls_consistency_metrics.py --report-python /path/to/pdf/python
python scripts/verify_hls_consistency.py --input output/landsat_cohort_review_20261203_consistency_v2
python scripts/verify_hls_cohort_inspection.py --input output/landsat_cohort_review_20261203_consistency_v2
python scripts/package_hls_inspection.py --input output/landsat_cohort_review_20261203_consistency_v2 --output output/landsat_full_cohort_pixel_table_20261203_consistency_v2.zip
```

The source and output directories should be siblings so copied manifest-relative
archive paths resolve unchanged. The PDF Python needs ReportLab, pypdf and Pillow;
the scientific Python needs the package's geospatial dependencies. The stage binds
source hashes, config, selection and code identity, reusing verified completed
scores and rejecting changed inputs/settings in an existing stage directory.
Each pixel reads a bounded 5 × 5 window; no new scene-sized pixel cache is created.
Original reports remain unchanged. The new 336-page PDF and sortable HTML/CSV
include all cells; 1,241 local and 1,236 patch scores are available, with five
singleton groups explicitly missing. Human review is still pending.
