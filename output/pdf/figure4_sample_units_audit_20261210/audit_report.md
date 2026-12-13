# Figure 4 sample-unit and B3–B4 change audit

## Finding

The change is not a sample-size-only comparison. The historical drone plot used 243 native-band polygon medians at Ruby and Goldhill; the expanded plot uses 2,739 polygons from 35 flights, translated to OLI-like bands and, in one version, brightness-adjusted. Only deciduous had fewer than ten polygons (5 then, 109 now). Other old/new category counts were evergreen 159/878, herbaceous 31/592, shrub 32/742 and non-vegetated/dead 16/418.

The historical native proxies were 444/475/560/668/842 nm; the current native compact table declares 444/475/560/668/862 nm, while its translated product declares 443/482/561/655/865 nm. The NIR channel contributes to five-band normalization, but changing a wavelength label alone does not change arithmetic. Source records document 842 nm for Goldhill/Ruby and historical production metadata retained a different declaration. This discrepancy requires source-metadata reconciliation; it is not evidence of an observed resampling or a demonstrated cause of the B3–B4 shift.

## What n means

| category | AOP | Drone | Landsat HLS |
| --- | --- | --- | --- |
| Deciduous | 442 | 109 | 165 |
| Evergreen | 1363 | 878 | 364 |
| Herbaceous | 677 | 592 | 288 |
| Non-vegetated & dead | 414 | 418 | 85 |
| Woody shrub | 743 | 742 | 339 |

Landsat n counts 1,241 unique HLS pixels nested within 61 reference patches, not 1,241 independent reference patches. AOP n counts 3,639 unique polygons after averaging available year summaries; drone n counts 2,739 unique polygons, each represented by a pixel-median spectrum. Underlying pixel counts are not AOP/drone plotted n. The figure now states these units explicitly. HLS inferential patch counts in the SI are intentionally different from Figure 4 pixel counts.

## Quantified transition

Entries are median(normalized B4) minus median(normalized B3), exactly the segment endpoints plotted; negative means a green-to-red decrease. Multiply by 10,000 for plotted units. This is not median(B4−B3).

Stages: 1 = archived two-flight native baseline; 2 = same baseline restricted to 157 matching Goldhill identities; 3 = current native spectra for those identities; 4 = all current native spectra; 5 = all current translated spectra with fixed brightness gains reversed; 6 = supplied translated/brightness-adjusted spectra.

| cover_category | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Deciduous | -0.04566 | -0.04566 | -0.04561 | -0.05626 | -0.00889 | -0.00525 |
| Evergreen | -0.05698 | -0.05570 | -0.05379 | -0.05656 | -0.01515 | -0.01185 |
| Herbaceous | -0.03418 | -0.03327 | -0.03438 | -0.01642 | +0.00826 | +0.01478 |
| Non-vegetated & dead | +0.00495 | NA | NA | +0.03350 | +0.05561 | +0.06529 |
| Woody shrub | -0.04875 | -0.04866 | -0.04346 | -0.05543 | +0.00525 | +0.01048 |

For deciduous, the original five Goldhill polygons change only from −0.04566 to −0.04561 on matched current native data. Expanding the current native cohort to 109 polygons gives −0.05626; translating those same 109 polygons gives −0.00889 without brightness and −0.00525 with brightness. HLS is −0.01239 and AOP −0.04168. Thus the translated representation, rather than larger n alone, is decisive for this category. The effect is category-dependent; B3–B4 endpoint distance and transition-only distance are both archived in `B3_B4_similarity.csv` rather than treating visual resemblance as one universal metric.

Stages are a diagnostic sequence, not an additive causal decomposition: category medians and normalization are nonlinear; matched processing and cohort changes interact. There is no matched non-vegetated/dead Goldhill category. The 86 Ruby identities are absent from the current cohort; Ruby is blocked for unsupported BRDF in the campaign QA. Goldhill is retained with topography, camera geometry, BRDF, processing mask, translation and brightness applied, whereas the historical baseline deferred those operations.

On the same expanded identities, comparing stage 4 with stages 5–6 isolates the net native-to-translated transformation at compact-spectrum level. This changes B3–B4 even without increasing n. Comparing 3 with 4 changes the sampled cohort while retaining the current native representation. Comparing 2 with 3 exposes changed processing/metadata on matched polygons. These comparisons rule out attributing the visual change solely to sampling precision.

## Implementation checks and remaining limits

Archived old drone medians/IQR/counts reproduce within float32/CSV archive rounding (rtol 3e-7, atol 3e-8); all current corrected and no-brightness medians/IQR/counts reproduce at tight numerical tolerance (rtol 1e-10, atol 1e-12) from retained source tables. AOP and HLS frozen curves remain unchanged across these revisions. Unique identities and category labels match for the 157 overlapping polygons. All five current native-to-translated bands were checked for deterministic affine relationships; coefficients and numerical residuals are archived. B3 maps from native green (560 nm), and B4 from native red (668 nm); there is no observed green/red swap in this relationship. This checks implementation consistency, not independent physical accuracy or coefficient suitability.

No evidence was found of a Figure 4 aggregation/counting error causing the shift. A substantive comparison problem was found: old native-proxy and new translated/corrected spectra were previously liable to be read as a sample-size-only update. Translation was derived from AOP synthetic relationships, not independent drone/Landsat calibration; agreement with Landsat-shaped curves is not external validation. Current correction and radiometric cautions remain, and unavailable original current pixel archives prevent a full pixel-to-source replay. The changed 842/862 nm metadata and changed source/processing cohort remain explicit audit limits.

Recommended manuscript treatment: identify native versus translated curves and brightness variant; label n as pixels or polygons; describe the expanded cohort and upstream processing changes; do not attribute increased Landsat resemblance solely to larger n or claim it proves accuracy. A strict sample-size experiment would require the same processing, band definitions and acquisition population with only the selected polygons varied.
