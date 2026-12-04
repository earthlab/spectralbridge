FULL HLS COHORT RERUN - 03 DECEMBER 2026

Completed the original 1,241-cell, 61-context, nine-original-granule rerun with
no new AI reference interpretation or source selection. Original membership and
acquisition IDs match; all seven reflectance bands match exactly. Nominal/source
fractions differ by less than 7e-16/6e-16, respectively. Four exported geometries
received area-preserving zero-width topology normalization; original source files
were not edited. All earlier 3 m/5 m sensitivity fractions reproduce.

PPI: all 1,241 candidates assessed against 4,955 granule-specific contextual
background observations, 10,000 seeded projections per population. 136 candidates
have nonzero hits. Independent vectorized recalculation of every background
count passes. No PPI acceptance cutoff or biological purity certification.
Human review remains pending; no approvals created.

Deliverables:
output/landsat_full_cohort_pixel_table_20261203.zip
output/pdf/landsat_full_cohort_ppi_inspection_20261203.pdf
The ZIP includes a searchable HTML table, full 150-column CSV, all 2,482 image
files, blank human decision template and supporting statistics/audits. PDF covers
all cells in 335 pages. All pages rendered/contact-reviewed, representative full
resolution checks passed. HTML filter, image loading and all 150 fields tested;
no browser console errors. 77 focused regression/contract tests pass, Ruff and
documentation checks pass. No unrelated drone changes or production archives edited.

Run from the checkout with the original cached source arrays present:
python scripts/rerun_hls_cohort.py
python scripts/verify_hls_cohort_inspection.py --input output/landsat_cohort_review_20261203
python scripts/package_hls_inspection.py --input output/landsat_cohort_review_20261203
PDF dependencies: reportlab, Pillow and pypdf. A separate renderer Python can be
provided with --report-python. Initial HLS staging needs public-network access;
subsequent runs verify/reuse snapshots and completed shared screening/PPI.

This folder contains compact immutable evidence and hashes. Detailed explicit
inputs, source-window snapshots, ledger, images, review template, screening/PPI
checkpoints and the full source inventory remain under the named output/archive
folders. The frozen retained cohort was rerun, not the full earlier candidate-date
discovery search. The ZIP is an inspection package, not a full raw-data archive.
