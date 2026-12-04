SPECTRALBRIDGE - FULL HLS PIXEL INSPECTION
03 December 2026

Open pixel_ledger.html in a browser. Keep pixel_images/ beside it. Filter by
review ID, category, region or candidate ID. Inspect opens both the dated aerial
image and frozen composition/structural mask; expand the statistics section for
every recorded field. pixel_ledger.csv is the full-precision machine-readable
version. Absolute image_url fields refer to the originating workstation; the
HTML uses portable relative image paths.

Coverage: 1,241 original cells, 61 contexts,
9 original selected HLS granules. Complete PDF: 336
pages, supplied separately as landsat_full_cohort_consistency_inspection_20261203_v2.pdf.

Composition: photo references describe provisional target/other/unknown mapped
cover. Evergreen references instead describe above-5 m / observed low / unknown
lidar occupancy. These are distinct evidence types. Old lidar does not establish
current evergreen identity. All footprints are 30 x 30 m (900 m2); EPSG, full WKT,
exact bounds and geographic/projected centres are recorded in the CSV.

PPI: 1,241 candidates assessed;
136 have at least one extreme hit. Raw B1-B7
fractional NBAR, 10,000 seeded projections per
granule population, seed 0, absolute threshold
0.0. Backgrounds include QA/date-valid context
cells rejected for mapped cover. A PPI fraction is NOT percent material purity.
Zero hits do not prove a wrong label. No PPI cutoff changes cohort membership.

Human review: 0 accepted. The human review CSV is a
blank working template, not an approval record. Edit only decision, reviewer,
reviewed_on, notes and suggested_category. Use accept/reject/revise/pending;
completed decisions need a reviewer/date, rejection or revision needs notes.
Revised labels/boundaries require a new reference version and new review.
Existing reviewer files are never overwritten by the generator.

Test columns record numerical/QA checks and separate sensitivity results;
BELOW_95_SENSITIVITY does not mean failure of the primary nominal rule. No
biological purity certificate or new separability/classification result is made.

Reproduction requires the SpectralBridge checkout and archived scientific inputs:
  python scripts/rerun_hls_cohort.py
  python scripts/verify_hls_cohort_inspection.py --input output/landsat_cohort_review_20261203
  python scripts/package_hls_inspection.py --input output/landsat_cohort_review_20261203
A separate PDF Python environment can be set with --report-python. First-time
HLS staging needs public-network access. This ZIP is an inspection package; it
does not redistribute the original full NAIP/lidar/HLS scientific archive.

Original source hashes, snapshots, input manifest and complete screening audits
are retained in the originating run directory. The copied summaries and
verification records identify this inspection package and separate PDF.

LOCAL CONSISTENCY: 5x5 Gaussian RMSD (sigma 1 pixel), leave-center-out RMSD, spectral angle, signed relative brightness, valid neighbor counts; same-patch/acquisition peer angle and AvgPI cosine. Missing support is explicit. These measure agreement, not biological purity. Sort metrics in the HTML viewer. Reproduce with scripts/add_hls_consistency_metrics.py; see consistency/run.json for exact policy and source hashes.
