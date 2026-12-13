# Figure 4 without drone post-translation brightness

Generated 2026-12-07. Same 7.2-inch-wide layout, minimum 11 pt type, palette,
axes, shared heatmap scale and sample cohort as the corrected Figure 4.
Only the five-band MicaSense OLI-like product changes. Each retained polygon
band is divided by the original float32 multiplier (1 + percent/100), then
B1-B5-sum normalization, category medians, IQR and absolute contrasts are
recomputed. Coefficients removed: 4.04203, 0.627942, 7.314622, 11.266579,
0.290718 percent in OLI B1-B5 order. Persisted float32 rounding is not reversible
bit-for-bit; this is a numerical reconstruction of the pre-gain summaries.

The fixed positive gain commutes with polygon averaging/quantiles. The same
retained identities and masks are used; no raw raster or full bulk rerun is
needed for this descriptive figure. Translation coefficients and preceding
corrections are retained. AOP/HLS results are unchanged, and the original
corrected plot summaries are reproduced before gain reversal as a check.

Values are spectral-shape-normalized reflectance times 10,000, not restored
absolute physical reflectance. Shading is category interquartile range (IQR).
Heatmaps show absolute category-median gaps in the same plotted units; pair keys
use the line colors. Missing drone SWIR bands remain missing. Counts use legend
order. Inference and SI tables were not rerun or reinterpreted for this variant.

Reproduce from repository root:
MPLCONFIGDIR=/tmp/spectralbridge-mpl-cache .venv/bin/python examples/publication_figures/figure4_without_drone_brightness.py

The manifest binds inputs, coefficient JSON, plot summaries, contrasts and artwork.
The corrected Figure 4 remains in output/pdf/manuscript_pft_split_20261207/.
