!!! note "Historical / exploratory workflow sections"
    Species-derived grouping examples on this page are retained for historical
    reproduction. The primary analysis now uses only recorded researcher
    `cover_category` labels; see [the canonical label policy](../spectral-library/labels.md).

# How do the whole-spectrum tests work?

The [biological analysis](../spectral-library/biological-variation.md) compares
sampled group curves under conditional label exchangeability. Tests validate an
explicit null and sampling design; they do not remove species, spatial or
unrecorded acquisition confounding.

| Method | Question / statistic | Interpretation limit |
|---|---|---|
| Maximum | Largest absolute standardized contrast across supported wavelengths | Sensitive to a localized excursion; null envelope is not an effect confidence band |
| Integrated | Weighted sum of squared standardized contrasts | Sensitive to distributed differences; atmospheric gaps have no area |
| NPC | Synchronized Tippett combination of maximum and integrated permutation probabilities | Calibrated against the joint ensemble, not an uncorrected minimum p |
| Rank sensitivity | Rank-based contrast comparison in the earlier framework | Different estimand; robust ordering is not automatically a mean effect |
| Energy sensitivity | Within-block multivariate distribution-distance statistic | Can detect distribution/dispersion changes without a mean shift |
| FPCA sensitivity | Test in a fixed label-independent spectral principal-component subspace | Retained rank/variance choices can affect power; not proof from a PCA picture |

## Current five-category HLS and drone studies

The [HLS pure-pixel study](landsat-pilot.md#which-tests-verify-what) and
[drone calibration comparisons](drone-findings.md#did-masking-reduce-pft-information)
use the recorded five researcher categories. Their sampling units and families
are study-specific; they do not inherit the historical 21 inferred-PFT family
below. A significant difference is a lower evidential requirement than accurate
recognition, but the actual finite-sample tests and power need not be nested.
They can give different outcomes without a contradiction.

For Figure 4 HLS, seven direct-reflectance patch medians feed whole-patch NPC
and fixed-classifier LOPO. Cells in the same patch do not become independent
replicates. Holm covers ten planned pairs; exact enumeration is used up to
100,000 assignments, otherwise observed + 99,999 reproducible assignments. Pooled and
within-region support are reported separately; missing mixed-region support
cannot be fixed by changing a p-value threshold.

The masked/null drone study uses five translated channels, original polygon
identities, site blocking and paired folds. The separate BRDF-benefit audit uses
identity-grouped histories and matched stage comparisons, with separate Holm
families of 10 recognition, 96 arm-specific NPC and 48 separation-change contrasts.
Conditional identity-bootstrap intervals keep fitted models fixed; whole-site
swaps separately expose the limited independent-site count. No significance,
failed-class score or independent validation is manufactured for unsupported
comparisons. Full protocols accompany each linked study.

The following exact-history/species-derived account remains a historical method
record; it is not the definition of the current five-category Figure 4 table.

## Permute the right unit

Labels move as whole polygon/year curves within exact flight/source-history
blocks. This preserves wavelength covariance and block membership. It assumes
exchangeability conditional on the block, not merely equal means under arbitrary
covariance differences. Single-class histories do not supply within-block
contrasts. Pixel duplication must not create extra independent plants; the
atlas aggregates before inference. Repeated GlobalIDs across years are coupled
in the cluster bootstrap rather than resampled as unrelated plants.

The primary family contains 21 eligible inferred-PFT contrasts in this dataset.
Holm-adjusted scalar probabilities control that declared family. The plotted
maximum-component localization uses a fixed Bonferroni family envelope, which can
be more conservative than Holm. An NPC-supported curve need not cross the
maximum envelope if support is distributed. Pointwise bootstrap intervals are
uncertainty aids, not simultaneous evidence across all bands.

## Why the audit matters

Strong repeated DBS–ECT and DBT–ECT contrasts survive several checks. Weak
DBT–ECS and borderline DBS–DBT findings should not be rewritten as universal
separability. The inferred PFTs are attached to species; the design concerns the
sampled mixtures of taxa, not a species-independent functional mechanism.
Biological replicate counts, missing support, exact histories and multiplicity
families are retained in the numerical tables.

[Full method review and simulations](https://github.com/earthlab/spectralbridge/tree/main/provenance/pft-audit/2026-10-14)
· [Module contracts](../api/scientific-analysis.md)
· [Scientific testing philosophy](../dev/scientific-testing.md)

## Three-row manuscript figure revision

The 2026-12-05 revision is an explicitly separate analysis of recorded researcher
`cover_category` labels. `examples/publication_figures/manuscript_pft_evidence.py`
compares AOP full available common spectra, AOP OLI-like, completed-cohort drone
native and drone OLI-like. AOP repeat years are averaged within polygon before
testing; each identity contributes once. NPC uses within-site AOP or within-flight
drone permutations and a ten-pair Holm family per representation. These are not
the archived exact-history/site-year tests described above.

The public grouped identifiability workflow uses fixed C=1 balanced logistic
regression and training-only scaling. Five-fold unseen-polygon and held-domain
recall use identical memberships for each sensor's paired representations.
AOP holds out sites; drone holds out flights, which do not establish new-site
transfer. The companion caption records cohorts, retained spectral channels,
source-unit limits, conditional exchangeability and spatial/composition caveats.
`manuscript_pft_panel.py` adds a middle row of PFTs per Landsat-mode product and
removes real Landsat from the S/I table. HLS remains descriptive in both plot
rows. Row 2 also shows ten within-sensor PFT-pair median gaps by band on
the same descriptive contrast scale as row 1; these are not significance maps. Outputs and numerical evidence are under
`output/pdf/manuscript_pft_20261205/`; the earlier delivered figure is preserved.

The 2026-12-07 presentation split uses
`examples/publication_figures/split_manuscript_pft_figures.py` to retain spectral
panels A/B in the main figure and export supplementary S/I versions with and
without frozen real HLS Landsat evidence. Separate percentage columns mean
recall for new polygons versus held-out sites (AOP) or flights (drone). Real
Landsat reports patch recall with counts, and marks new-region recall unavailable.
This renderer reads compact evidence only, verifies hashes and does not refit
statistics. It never substitutes patch scores into polygon or site columns.

Figure 4's current main-figure presentation scales the existing normalized
category medians, IQR and absolute differences by 10,000 for display, with axes
0–10,000. It is explicitly scaled normalized reflectance, not absolute physical
reflectance recovered from the B1–B5-normalized spectra.
Cool/warm line and IQR palettes distinguish the rows; heatmaps share one blue
palette and a single colorbar.
These display changes do not alter source normalization, summary values or S/I
inference. The split renderer exports `plot_contrasts.csv` with explicit units;
`--plots-only` preserves existing supplementary artwork.

The main print layout is `page_width_pft_figure.py`, exported at the user-confirmed
7.2-inch width with minimum 11 pt type. It reflows text rather than shrinking
the previous 16-inch artwork; a PDF font/page-dimension audit accompanies the
figure. Further reduction below 7.2 inches would reduce the printed type size.

### Matched-protocol Landsat rerun (2026-12-07)

`examples/publication_figures/matched_landsat_evidence.py` applies the manuscript
AOP/drone protocol to the 61 frozen HLS patch medians (seven direct NBAR bands,
one independent identity per patch; no pixel replication or plot normalization).
It reuses the manuscript `separate()` helper: whole-identity permutations within
regions containing both categories, minimum 10 identities per category after
restriction, 9,999 permutations when eligible, and Holm adjustment across all
10 planned contrasts. None meets support; NA means untestable, not a null result.
No permutation p-values are fabricated for untestable contrasts.

Identifiability reuses the public five-fold StratifiedGroupKFold classifier with
seed 20261205, training-only StandardScaler, balanced logistic C=1 and no tuning.
Recall is 11/12 deciduous, 11/11 evergreen, 14/14 herbaceous, 13/15 shrub and 9/9
non-vegetated/dead. These happen to match the earlier leave-one-patch-out scores,
but come from freshly archived five-fold predictions and disjoint memberships.
Held-region validation is unavailable under the same full-training-class contract:
holding out California shrublands removes all shrub training patches, Cascades
removes all evergreen training patches, and Gunnison removes all deciduous
training patches. The two remaining regions satisfy that support check but do
not constitute a complete five-region validation. No partial score replaces it.
Patch holdout can exploit region-associated spectra and does not establish
transfer to new regions. References remain provisional and cohorts differ.

Outputs in `output/pdf/manuscript_pft_matched_landsat_20261207/` contain per-pair
support, fold predictions/memberships, class metrics/confusion, held-region support,
source/code hashes and an updated journal table. Existing pooled HLS results,
AOP/drone inference, earlier table versions and main Figure 4 are preserved.
