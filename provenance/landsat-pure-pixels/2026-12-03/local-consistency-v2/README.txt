Local consistency v2: all 1,241 original members retained.
Reproduce: python scripts/add_hls_consistency_metrics.py --report-python /path/to/pdf/python
Verify: scripts/verify_hls_consistency.py and scripts/verify_hls_cohort_inspection.py --input output/landsat_cohort_review_20261203_consistency_v2
New PDF/table ZIP are identified by inspection_package.json; original artifacts preserved.
No new agent image interpretation, unmixing, purity threshold or human approval.
