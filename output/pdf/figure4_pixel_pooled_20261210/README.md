# Pixel-pooled Figure 4

Status: complete.

Each retained pixel spectrum is normalized by its own B1–B5 sum, then grouped directly by recorded PFT for median and linear IQR. No per-polygon or per-year mean/median is taken first. n counts plotted pixel observations; larger polygons and more sampled acquisitions therefore contribute more weight. AOP uses all retained flightline pixel observations, not unique ground locations across dates. Landsat pixels remain nested within reference patches. Existing S/I inference is not rerun or relabeled as independent-pixel inference. Brightness variants reverse only the established fixed drone gain before per-pixel normalization.

Both three-sensor figures generated. Larger counts are stacked in three rows in A, in sensor legend/color order; B refers to those same counts. Reproduce with `.venv/bin/python examples/publication_figures/pixel_pooled_figure4.py`.
