# Revised manuscript Figure 4 — 2026-12-05

Open `figure_4_pft_three_rows.pdf` (vector artwork) or the PNG preview. An editable
SVG is also supplied. `figure_4_caption.md` describes the methods, populations
and limits; retain it with the artwork.

- Row A: three Landsat-mode products within each researcher category, retaining
  median/IQR spectra and pairwise band-gap strips.
- Row B: the same spectra reorganized as PFTs within each product, with ten pairwise PFT contrast rows by band beneath each plot. Both plot rows share a contrast color scale; black means unavailable bands.
- Row C: newly run S/I results for AOP full available spectra, AOP OLI-like,
  drone native and drone OLI-like. No real-Landsat statistical column.

S = supported / tested comparisons against other categories (ten planned unique
pairs per representation, 9,999 conditional permutations, Holm adjusted).
I = unseen-polygon / held-domain class recall. AOP domains are three sites;
drone domains are 35 flights. These are different holdout populations.

`four_representation_table.csv` contains full numerical precision and support.
`plot_summaries.csv` backs both plot rows. `evidence/` contains every pair test,
polygon identity, fold membership, held-out prediction, confusion table and
per-class/per-fold metric. Manifest hashes bind all results to exact sources,
method/classifier code and seeds. No source pixel library is copied.

Reproduce in the project scientific environment:

```bash
python examples/publication_figures/manuscript_pft_evidence.py
python examples/publication_figures/manuscript_pft_panel.py
```

The tests require the original compact AOP inputs and completed drone compact
medians at their manifest paths. The plotting stage uses those inputs plus
archived HLS observations and the compact S/I outputs. Full AOP retains 360
finite common channels; no missing-band imputation or assumed physical scaling
is introduced. Previous figure artifacts and the signed drone cohort remain
unchanged. The figure is small enough for ordinary Git; large drone review
media remain separately ignored.

`within_sensor_pft_contrasts.csv` backs the row B heatmaps. These are descriptive absolute normalized median gaps × 100, not significance probabilities. The heatmap revision reuses the verified S/I results without refitting.
