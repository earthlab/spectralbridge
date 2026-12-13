# Exact attached Figure 4 versus current Figure 4

The attached PDF is byte-identical to the PDF in `figure_4_plant_functional_types_2026-11-19_496_cells.zip` (SHA-256 008e3d7191d948ab5c1f7a3bc7eb6fbeff5f341a33d2308fe52d16175fad348f). This report uses that archive's numerical tables and caption, not a later replacement with the same filename.

## Correction to the previous comparison

The old legend does say “Drone → OLI/OLI-2-like.” Its exact archived caption, however, defines that label as native MicaSense [444, 475, 560, 668, 842] nm proxies and explicitly says they are not newly convolved or empirically translated OLI-2 reflectance. The native-proxy provenance is therefore confirmed for this exact attachment, although the arrow label alone misleadingly suggests a fitted translation. The present drone product is an affine translated OLI-like representation from a larger corrected campaign. These are not the same transformation with additional samples.

The previous audit compared a later intermediate figure with the expanded HLS cohort. For this exact attachment Landsat changed too: 496 pixels in 24 patches became 1,241 pixels in 61 patches. The old/current category counts are deciduous 77/165, evergreen 110/364, herbaceous 99/288, shrub 165/339 and non-vegetated/dead 45/85. Drone changed from 243 polygons (5/159/31/32/16) to 2,739 (109/878/592/742/418). AOP retains exactly the same 3,639 polygons and band medians/IQRs. Only the old drone deciduous category had fewer than ten observations.

## B3–B4 transitions

Values are median(normalized B4) minus median(normalized B3), not differences of physical reflectance or median individual-polygon differences. Negative indicates a decrease. Current no-brightness values match the latest sensitivity figure; the separate CSV includes brightness-retained values as well. Current figures display these values multiplied by 10,000.

| category | Old drone | New drone, no brightness | Old Landsat | New Landsat | AOP, unchanged |
| --- | --- | --- | --- | --- | --- |
| Deciduous | -0.04566 | -0.00889 | -0.00362 | -0.01239 | -0.04168 |
| Evergreen | -0.05698 | -0.01515 | -0.04651 | -0.04704 | -0.03522 |
| Herbaceous | -0.03418 | +0.00826 | +0.02734 | +0.00335 | -0.03687 |
| Non-vegetated & dead | +0.00495 | +0.05561 | +0.04398 | +0.04961 | +0.02442 |
| Woody shrub | -0.04875 | +0.00525 | +0.00031 | -0.00029 | -0.03795 |

Both moving curves must be considered. For deciduous the old Landsat transition is almost flat while old drone and AOP decrease; current drone and Landsat both decrease slightly. For herbaceous, both curves change; for shrub, drone changes from a decrease to an almost flat/slightly increasing segment while Landsat remains almost flat. AOP's unchanged curve provides a stable reference. Visual similarity is category- and metric-dependent, not a universal sensor ranking.

## What can explain the change

The prior matched-polygon audit remains relevant for drone: 157 Goldhill identities overlap; Ruby's 86 old identities are absent from the current campaign. The same five deciduous Goldhill polygons have native transitions −0.04566 historically and −0.04561 currently. Expanding current native data to 109 polygons gives −0.05626; translating those same 109 gives −0.00889 without brightness and −0.00525 with brightness. Thus larger n alone does not reproduce the new drone transition. Changed Landsat reference sampling additionally changes the comparator in this exact PDF.

No numerical evidence here indicates a Figure 4 counting error, accidental green/red swap, or AOP curve change. The old presentation did contain ambiguous representation labeling, and the old/new revisions change both sampling populations and processing. More Landsat-like appearance does not independently validate the drone translation. The documented 842/862 nm native NIR declaration discrepancy and current correction/calibration limitations remain unresolved; changing that label alone does not change arithmetic. Original current pixel sources are unavailable locally for a complete acquisition-to-figure replay.

Sample units remain Landsat pixels nested in reference patches versus AOP/drone polygons. Inferential patch counts must not be substituted for the displayed Landsat pixel counts. The updated labeled Figure 4 copies remain in `../figure4_sample_units_audit_20261210/`.
