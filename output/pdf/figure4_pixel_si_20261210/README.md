# Pixel-level Figure 4 SI table

`table_s1_pixel_pft.pdf` is the new journal table. `table_s1_pixel_pft.csv` retains full-precision numerical results; `.tex` is editable LaTeX source (not compiled in this environment). The delivered PDF is rendered directly with Matplotlib at 7.2 inches wide, minimum 11-point text. `METHODS.md` specifies the pixel-weighted statistics and parent-cluster randomization/holdout design. Existing polygon-level tables remain unchanged.

Reproduce from repository root:

```bash
MPLCONFIGDIR=/private/tmp/spectralbridge-mpl-cache .venv/bin/python examples/publication_figures/pixel_pft_table.py
```

The two source drone libraries are hash-verified downloads in `output/source_cache/drone_successful38_20261204/`. No Data Store objects were edited or deleted. Per-representation completed evidence checkpoints verify source, method, dependency and output hashes before reuse. Prediction Parquets and parent-membership CSVs retain held-out pixel predictions and leakage-auditable groups. `parent_encoding_equivalence.json` records exact AOP membership equivalence for a computational encoding optimization; completed fits and predictions were preserved. `environment.json` records numerical library versions. Unsupported HLS region validation and minimum-parent test support remain unavailable, not zero-valued scores.
