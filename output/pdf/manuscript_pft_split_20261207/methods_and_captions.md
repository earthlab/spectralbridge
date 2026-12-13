# Split manuscript figures: captions and label guide (2026-12-07)

## Main figure: spectral comparisons

Plant functional types across Landsat-mode products. **A**, sensors within each recorded researcher cover category. **B**, researcher categories within each sensor. Lines show medians and ribbons show between-footprint interquartile ranges. Every footprint is first normalized by its own B1–B5 sum, as in the original analysis. For display, medians, ribbons and absolute median differences are then multiplied by 10,000. All eight spectral axes span 0–10,000; the shared heatmap colorbar spans 0–5,000 for this cohort. Thus a displayed spectral value of 2,000 corresponds to a normalized value of 0.2, and a displayed contrast of 1,000 corresponds to a normalized difference of 0.1. This is **scaled normalized reflectance**, not recovered absolute physical reflectance: multiplying by 10,000 does not undo the B1–B5 normalization or verify the AOP source-unit provenance. Missing drone SWIR channels are not reconstructed; black denotes unavailable bands. Sensor lines retain three G10 colors; PFT lines and their matching IQR ribbons use five colors from the Okabe–Ito scheme (orange, blue, sky blue, reddish purple and black), avoiding red/green contrasts in row B. Curves are stacked front-to-back in left-to-right legend order; in row B, deciduous is in front and non-vegetated/dead (black) is behind. All IQR fills remain behind every line. All curves and legend entries use thin 0.8-pt solid lines with circle markers; the selected colors and matching IQR fills are retained. The rows have slightly more vertical separation. Row 2 titles are Landsat (HLS L30 NBAR), NEON AOP Landsat-like (OLI translation), and MicaSense drone Landsat-like (OLI translation). Palette sources: [Plotly categorical color sequences](https://plotly.com/python/discrete-color/) and [Okabe–Ito Color Universal Design](https://jfly.uni-koeln.de/color/). Exact hex assignments and a swatch preview accompany the artwork. All heatmaps use one blue palette, identical thin white cell dividers and a single shared colorbar, with exactly the same numerical normalization in both rows. Panel A compares products within category; panel B compares categories within product. The gaps are descriptive contrasts between distinct observational cohorts, not significance maps or matched-sensor calibration estimates. Counts in row A follow the sensor legend order and each number uses its sensor color; counts in row B follow the PFT legend order and each number uses its category color. The n= prefix and separators remain neutral. Each panel’s colored counts occupy one line beneath its heatmap, with a shared n= prefix at the left of each row. HLS counts are cells; AOP and drone counts are polygons. Subtle A/B markers identify the rows; the S/I table is separate. The figure is supplied at 7.2 inches wide and 9.5 inches high with minimum 11 pt type at that placement. Line panels are taller and the contrast strips are compact. Titles are 12 pt regular; counts, legends and ticks are 11 pt, with subdued supporting text. Panel A labels alternate OLI band positions B1/B3/B5/B7 for readability; all available bands remain plotted. Paired colored line-and-dot symbols label the heatmap rows, matching the line legends. The left-hand keys apply across all heatmaps in the same panel row. Both rows have y-axis labels and ticks every 1,000. Row A is ordered title, plot, sensor legend, heatmap, sample sizes; row B is ordered product title, subtitle, plot, PFT legend, heatmap, sample sizes and centered shared colorbar.

## Heatmap row key

Heatmaps retain every original contrast and use one blue scale and white cell
dividers. Their compact geometry changes no values. Read rows from top to bottom.
Panel A rows are HLS–drone, AOP–drone and HLS–AOP, respectively, within each PFT.
Panel B has ten PFT contrasts. Each row is keyed by the two corresponding
colored line-and-dot symbols; this full text key provides an alternative:

1. Deciduous vs Evergreen
2. Deciduous vs Herbaceous
3. Deciduous vs Woody shrub
4. Deciduous vs Non-vegetated & dead
5. Evergreen vs Herbaceous
6. Evergreen vs Woody shrub
7. Evergreen vs Non-vegetated & dead
8. Herbaceous vs Woody shrub
9. Herbaceous vs Non-vegetated & dead
10. Woody shrub vs Non-vegetated & dead

## Supplementary figure: without real Landsat

Separability and identifiability for AOP full available spectra, AOP OLI-like, drone native and drone OLI-like. Each representation is presented as its own table. Supported PFT contrasts are Holm-supported comparisons out of tested comparisons against the other four categories. New polygons correct (%) is class recall under five-fold polygon holdout. New sites correct (%) is recall when an entire AOP site is withheld. New flights correct (%) is recall when an entire drone flight is withheld. Thus the former percentage pair has been replaced with two labeled columns: for example, 78% / 52% means 78% recall for new polygons and 52% for withheld AOP sites. The second drone metric concerns withheld flights, not necessarily independent new ecological sites.

## Supplementary figure: with real Landsat

The AOP/drone panels are identical to the no-Landsat version. An additional real-Landsat panel uses the frozen expanded 1,241-cell / 61-patch HLS L30 NBAR reference analysis. New patches correct (%) is leave-one-patch-out class recall, accompanied by correct/tested patch counts. New regions correct (%) is marked Not available because no corresponding score is supplied in this frozen summary; the patch score is never substituted into a polygon or region column. Labels remain provisional. Landsat's pooled patch-exchangeability separability protocol differs from within-domain AOP/drone tests. The panels do not establish controlled comparisons among sensors, independent PFT purity certification or external-site transfer.

## Numerical results and preservation

This is a presentation-only split. All previous AOP/drone S/I numerical evidence is reused unchanged. The HLS summary was verified against its frozen analysis-manifest SHA-256 before inclusion. `si_numerical_evidence.csv` retains the original distinct metric fields and support counts. `manifest.json` binds source tables, rendering code and output hashes. All three PDFs have PNG and editable SVG companions; the earlier combined figure is retained in its original directory.

## Reproduction

Run from the repository root in the project environment:

```bash
MPLCONFIGDIR=/private/tmp/spectralbridge-mpl-cache .venv/bin/python examples/publication_figures/split_manuscript_pft_figures.py
```

Only compact plot summaries and frozen statistical outputs are read. No raw rasters or pixel-scale libraries are needed and no statistical models are refitted. The following inherited detailed methods explain the underlying analyses; references to the former combined panel C refer to these standalone supplementary tables.

## Cohorts and spectral support

The AOP compact library contains 4,807 polygon-year observations from nominal 2020/2023 imagery at NIWO, WREF and YELL. Repeat years are averaged once within GlobalID, yielding 3,639 polygons (442 deciduous, 1,363 evergreen, 677 herbaceous, 743 woody shrub, 414 non-vegetated/dead). This follows the previous figure's one-polygon descriptive reduction and prevents repeated years becoming independent identities. Full spectra retain 360 common finite channels from the supplied 5 nm-grid compact representation; the term full means all available common channels, not a reconstruction of masked atmospheric gaps or original detector resolution. Missing channels are omitted explicitly, without imputation; retained/dropped coordinates are archived. AOP OLI-like retains seven nominal centers [443, 482, 561, 655, 865, 1609, 2201] nm. Source AOP stored units are retained for tests; their unresolved physical-scale provenance is not replaced by an assumed conversion. Plot normalization cancels a common multiplicative scale but does not independently verify band calibration.

The drone library is the completed, explicitly selected 38-of-43 flight cohort, with half-diameter crowns: 320,663 source pixel records reduced to 2,739 unique polygon medians from 35 overlapping flights (109 deciduous, 878 evergreen, 592 herbaceous, 742 woody shrub, 418 non-vegetated/dead). Three included flights without crown overlap do not contribute invented observations. Five failed attempts remain excluded. Native corrected physical reflectance has ten channels [444, 475, 531, 560, 650, 668, 705, 717, 740, 862] nm; OLI-like has five translated channels at nominal [443, 482, 561, 655, 865] nm. The native `raw` column prefix is a schema convention, not uncorrected DN. OLI-like is the pipeline's affine-derived, NIWO-brightness-adjusted target, not an independent Landsat observation or a new spectral convolution. It replaces the earlier Ruby/Goldhill five-native-band proxy used in this figure. All 38 included flights retain scientific QA caution; large corrections, high/negative finite values and several strong color shifts require review. No range threshold excludes finite values from these tests.

Real-Landsat curves retain the latest manuscript's expanded 1,241-cell / 61-patch HLS L30 reference cohort: 165 deciduous, 364 evergreen, 288 herbaceous, 339 shrub and 85 non-vegetated/dead cells. Labels remain provisional photo/structure-based references, not independent field verification of pure PFT cover. This revision does not rerun Landsat inference or reinstate historical Collection 2 Niwot curves. Its plotted units are individual cells; this is distinct from polygon units in AOP/drone. Shared-band normalization requires finite channels and a strictly positive B1–B5 sum; plotted inclusion counts are exported separately from unnormalized analytical support.

## New separability protocol

One spectrum per unique polygon is tested on the original representation, without plot normalization. Each of ten planned category pairs retains only domains containing both categories and requires at least ten polygons in each category. Domains are AOP sites or drone flights (a flight also fixes nominal year). Whole polygon labels are permuted within those domains with 9,999 reproducible draws using the package's synchronized maximum-plus-integrated nonparametric combination (NPC) method. AOP full spectra use disconnected wavelength quadrature; discrete AOP/drone channels use equal band weights. Holm correction covers all ten planned pairs within each representation; unavailable pairs contribute p=1 to adjustment and are displayed as unavailable. The four representations have separate families and are not independent replications. Class rows share pairwise tests and must not be counted as independent evidence.

This is a new harmonized analysis, replacing the previous table's archived site-year counts and differing classifier protocols; denominators should not be compared directly with the old 16-contrast AOP rows or two-site drone results. Whole-curve conditional label exchangeability is an assumption. Blocking does not remove spatial dependence, species composition, microenvironment or all acquisition confounding. AOP averaging of available repeat years does not create longitudinal inference; paired drone representations are transformations of the same observations. Significant conditional differences are neither universal PFT mechanisms nor proof of sensor interchangeability. Non-vegetated & dead is a heterogeneous cover comparator, not a biological PFT. Species labels neither define nor filter the recorded categories.

## New identifiability protocol

The public `evaluate_identifiability()` workflow fits StandardScaler and class-balanced multinomial logistic regression using only training polygons, with fixed C=1, seed 20261205 and no tuning on held-out outcomes. Unseen-polygon recall uses five stratified grouped folds; the second recall leaves one AOP site or one drone flight out at a time. Whole identities remain disjoint between training and test sets, and each identity receives exactly one prediction per scheme. Class recall is pooled over held-out polygon identities; exact predictions, memberships, confusion matrices and supports are archived. The paired representations share the same folds. Three AOP sites and 35 drone flights are different holdout populations: a new flight is not necessarily a new ecological site, and random polygon holdout can retain spatially nearby training examples. These results do not establish external-site validation, mixture identifiability, fraction recovery or probability calibration.

Source hashes, retained wavelengths, sample counts, seeds, test support and output hashes are archived beside the figure. The source libraries, previous figure and signed drone cohort remain unchanged.
