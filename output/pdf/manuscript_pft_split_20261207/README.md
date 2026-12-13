# Split manuscript figures — 2026-12-07

- `figure_4_pft_spectra.pdf`: main figure containing both spectral plot rows, subtle A/B panel markers and contrast heatmaps.
- `si_without_real_landsat.pdf`: supplementary S/I tables for four AOP/drone representations.
- `si_with_real_landsat.pdf`: the same supplementary tables plus frozen real HLS Landsat results.

Each figure has a vector SVG, full-resolution PNG and PDF-rendered preview. All PDFs are below 100 KiB.

The percentage pair is replaced with separate, explicitly labeled recall columns. AOP reports new polygons and new sites; drone reports new polygons and new flights. Real Landsat reports new patches with correct/tested counts; its new-region column is explicitly unavailable. Full captions, validation-unit definitions and scientific limits are in `methods_and_captions.md`. `si_numerical_evidence.csv` retains full-precision original fields.

Reproduce with `python examples/publication_figures/split_manuscript_pft_figures.py`. It reads compact frozen evidence, verifies source hashes and does not rerun inference or modify previous figures. The output manifest and checksum list record exact inputs and deliverables.

## Current Figure 4 display settings

All spectral axes span 0–10,000. Source curves remain normalized by their own
B1–B5 sum; plotted medians/IQR and gaps are multiplied by 10,000 for display.
The axis explicitly says normalized reflectance ×10,000: this is not absolute
physical reflectance recovered by rescaling. Line/ribbon palettes and the single
shared blue heatmap palette are retained. `plot_contrasts.csv` keeps unscaled
normalized values in `gap` and displayed values in `display_gap`, with explicit
unit and display-scale fields. The external caption describes the conversion.

Use `python examples/publication_figures/split_manuscript_pft_figures.py --plots-only`
to regenerate main artwork while preserving the supplementary files byte-for-byte.

## Bright line palette and product names

The three sensor colors retain the [G10 palette](https://plotly.com/python/discrete-color/).
Row 2 uses an [Okabe–Ito subset](https://jfly.uni-koeln.de/color/) without red/green
contrasts: orange, blue, sky blue, reddish purple and black. All curves and legends use solid lines and circle markers. All curves are 0.8 pt with
smaller markers; all category/product titles are 11 pt and regular weight.
`line_palette.json` and `line_palette_preview.png` preserve the current colors,
circle markers, solid-line styles and attribution. No claim of universal color-vision or grayscale
accessibility is made. Row 2 headings use the requested two-line product names;
its sample-count strings follow the five-category PFT legend order (HLS cells,
AOP/drone polygons).

The latest layout adds 0.4 inches of vertical separation between rows, while
retaining the current palette, 0.8-pt lines, regular titles and sample counts.

Both heatmap rows now use identical 0.4-pt white cell dividers and the same
normalization object for their shared colorbar. Both line legends are 13 pt;
the row B PFT legend is raised for more separation from product titles.

## Actual print width and minimum type size

The main figure is now exported at **7.2 × 9.5 inches**, with every printed font
at least **11 pt** at 7.2-inch placement. Unlike the former 16-inch export, it
must not be reduced further if the 11 pt minimum is required. A direct PDF font
and page-dimension audit is recorded in `print_font_audit.json`.

Titles/counts wrap to retain readable type; top-row labels show alternate bands
while all band values remain plotted. The full heatmap pair key is in the
caption; the compact heatmaps have paired colored line-and-dot keys matching the legends.
`page_width_pft_figure.py` provides the physical-inch layout; the usual split
renderer calls it. The numerical inputs, palettes, scaled-normalized units and
supplementary figures are preserved. This print-size guarantee applies to the
main Figure 4, not to supplementary artwork rendered at different widths.

Curve stacking is explicit: the first legend entry is in front, and subsequent
entries sit progressively behind it. In row B, deciduous is frontmost and the
black non-vegetated/dead curve is backmost. All IQR fills are below all lines;
this changes rendering order only, never spectral values.

## Restored visual hierarchy

The rejected colorbar text label has been removed. Line panels are now about
50% taller and heatmaps less than half their previous height. Titles use 12 pt
regular type; counts and axes retain 11 pt with subdued supporting color.
The source spectra, IQR, all heatmap cells and shared numerical scale are
unchanged. See `methods_and_captions.md` for the complete heatmap row key.

## Current vertical order and heatmap keys

Row A: PFT title → line plot → shared sensor legend → heatmap → per-PFT sample sizes. Row B: product title → subtitle → line plot → shared PFT legend →
heatmap → per-product sample sizes → centered shared colorbar. Both rows carry y-axis
labels and ticks at every 1,000, still using scaled normalized reflectance.
Paired line-and-dot symbols to the left of each heatmap row identify the two
compared series; they apply across all heatmaps in that panel row. The caption
also retains a full text comparison key. All displayed fonts remain >=11 pt
at 7.2-inch placement; numerical evidence and supplementary figures are preserved.

Sample-size numbers now match their series colors: sensors in A, PFTs in B.
The n= prefix and separators remain neutral; order and count values are unchanged.

The latest sample-size groups are single-line, individually colored numbers
below each heatmap. One neutral n= prefix is shared by each row to avoid crowding
the five narrow top panels; count values/order and the 11-pt minimum are retained.
Both y-axis labels are explicitly regular weight, and the shared colorbar is
centered on the full page width.
