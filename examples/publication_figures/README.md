# Two manuscript figures (local, source-specific example)

From the repository root, with the existing development environment:

```bash
MPLCONFIGDIR=/tmp/spectralbridge-mpl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  .venv/bin/python -m examples.publication_figures.build_spectral_library_figures
```

Required inputs are the original merged polygon library **in place** and the
completed canonical sensor-PFT-transfer, PFT-method-audit and real-Landsat pilot
outputs under `artifacts/`. These are local scientific inputs, not bundled data.
The builder checks upstream owned-file manifests before reading analytical data;
it fails on missing/changed inputs. It never regenerates previous inference or
copies the source library. No external downloads are performed.

`figure_data.py` verifies inputs and calculates only the new descriptive weighted
PCA and median-nearest representative selection. `figure_panels.py` supplies eight
reusable plot functions. The builder composes/exports the two figures, eight
standalone panels (each PDF/PNG/SVG), 400 dpi combined preview, captions, compact
analytical tables, and per-panel file/hash manifest. Running it again overwrites
only these new figure outputs; canonical analytical products are immutable.

Outputs: `output/pdf/publication_figures/`.
Evidence: `provenance/publication-figures/2026-10-14/`.

Read FIGURE_SOURCE_AUDIT.md and FIGURE_VALIDATION.md before interpreting them.
The unresolved physical scale of library values is explicit; a 0–1 reflectance
axis must wait for recovered source-unit provenance. The separate real-Landsat
pilot has verified SR scaling, but is one next-day acquisition pair and does not
validate the exact library polygons. The PFT results are sampled-mixture,
acquisition-conditioned associations, not causal mechanisms or classification
accuracy. The figures deliberately do not imply successful fraction recovery.

Four regression tests cover the only new scientific calculations, gap handling
and upstream checksum rejection. Full-suite results and visual QA are retained
in the evidence directory. No production pipeline or stable package API changes.

## Three-row Figure 4 revision (2026-12-05)

Run from the repository root with the local compact source libraries present:

```bash
python examples/publication_figures/manuscript_pft_evidence.py
python examples/publication_figures/manuscript_pft_panel.py
```

The evidence builder reads AOP compact polygon-year tables and the completed
drone report's compact polygon medians in place. It computes four-representation
S/I evidence, verifies identical identities within paired representations and
reuses complete hash-matching results on restart. The renderer uses the latest
manuscript HLS observations, adds PFTs per sensor between the existing rows and
exports PDF/PNG/SVG plus numerical plot/table CSVs. It does not download data or
modify previous publication artifacts. Outputs and the detailed caption are in
`output/pdf/manuscript_pft_20261205/`. The caption distinguishes the new unified
polygon-level analysis from the previous table's archived site-year protocols.

### Split main and supplementary figures (2026-12-07)

`python examples/publication_figures/split_manuscript_pft_figures.py` reads verified
compact plot summaries and frozen S/I results, without reopening source libraries
or refitting models. It exports the two spectral rows with A/B header bars plus
standalone supplementary tables with and without real Landsat. Recall columns
explicitly distinguish new polygons, AOP sites, drone flights and Landsat patches;
no held-region score is inferred. Outputs, captions and hashes are in
`output/pdf/manuscript_pft_split_20261207/`. The earlier combined figure remains
available.

The main figure now uses `page_width_pft_figure.py`: it exports at the confirmed
7.2-inch manuscript width with >=11 pt type and a 9.5-inch height. Text wrapping,
sparse top-row tick labels and an external heatmap pair key support the minimum
without altering analysis. `split_manuscript_pft_figures.py --plots-only` calls
this layout and preserves supplementary artifacts. Export uses the full canvas
rather than tight cropping, so intended physical width remains exact.

### Unified journal supplementary table

`journal_pft_table.py` reads the frozen 25-row SI summary and combines the five
representations, including real Landsat, into one monochrome journal table. Use
a Python environment with ReportLab to render the PDF; editable LaTeX and a
full-precision CSV are also exported. The script validates polygon/patch units,
Landsat correct/tested support and unavailable domain scores, without inference
reruns. Outputs are in `output/pdf/manuscript_pft_journal_table_20261207/`.

### Matching real Landsat to the manuscript analysis

Run `MPLCONFIGDIR=/tmp/spectralbridge-mpl-cache .venv/bin/python examples/publication_figures/matched_landsat_evidence.py`
from the repository root. Then use a ReportLab-enabled Python to run
`examples/publication_figures/journal_pft_table.py --matched-evidence output/pdf/manuscript_pft_matched_landsat_20261207`.
The new folder supersedes the earlier journal table for the matched-protocol
comparison. Five-fold patch holdout uses the same public classifier as AOP/drone;
within-region contrasts are NA because none meets the shared minimum support.
Held-region scores remain unavailable under the shared training-class requirement.
See `docs/validation/pft-methods.md` for scientific limits. The original pooled
HLS analysis and earlier figures are preserved.

### Figure 4 without drone brightness

`figure4_without_drone_brightness.py` makes a separate descriptive sensitivity
figure in `output/pdf/figure4_without_drone_brightness_20261207/`. It reverses
only the documented fixed post-translation drone gains on retained polygon
spectra **before** B1-B5-sum normalization, then recalculates medians, IQR and
heatmap gaps. It first verifies reproduction of the corrected plot summaries;
AOP/HLS values and all category counts must remain unchanged. PDF/PNG/SVG,
numerical summaries, contrasts and a hash manifest are exported with the same
page-width layout. Float32 rounding cannot be undone bit-for-bit. Existing
corrected artwork, flightline products and S/I inference remain unchanged.
