# Landsat, AOP and drone variance — 2026-12-10

## Cohort and estimand

Descriptive finite-cohort variation, not measurement noise or causal sensor effects. Primary summaries give equal weight to 61 Landsat HLS patch medians (five regions), 3,639 AOP polygon spectra (three sites), or 2,739 drone polygon spectra (four retained site domains). AOP years are averaged within polygon, matching the manuscript. Drone NIWO/RMNP remains a combined domain. Cohorts, resolutions, acquisitions, category proportions and corrections differ; these are not matched sensor comparisons. Drone brightness is retained as supplied; AOP uses undarkened OLI-like products.

All three sensors share B1–B5 (443, 482, 561, 655, 865 nm nominal OLI-like centers). Shape divides each spectrum by its B1–B5 sum; HLS cells are normalized before patch medians. Complete finite spectra and positive sums are required; finite negative channels remain. No spectra were excluded. Variance uses ddof=1; SD is its square root. No inference or independent-sample claim is made for spatial pixels.

## Overall normalized-shape variance, by band

| sensor | B1 | B2 | B3 | B4 | B5 |
| --- | --- | --- | --- | --- | --- |
| AOP OLI-like | 0.001312 | 0.001064 | 0.000894 | 0.002410 | 0.018845 |
| Drone OLI-like | 0.001398 | 0.001447 | 0.001889 | 0.004513 | 0.021812 |
| Landsat HLS | 0.000863 | 0.001164 | 0.001154 | 0.003989 | 0.020880 |

## Within-site normalized-shape dispersion

Trace variance is the sum of the five band variances, i.e. squared multivariate dispersion; it does not mix between-wavelength means. It is not an average variance or a variance percentage.

| sensor | site | n | trace_variance |
| --- | --- | --- | --- |
| AOP OLI-like | NIWO | 1631 | 0.019059 |
| AOP OLI-like | WREF | 947 | 0.027071 |
| AOP OLI-like | YELL | 1061 | 0.026411 |
| Drone OLI-like | NIWO | 215 | 0.009665 |
| Drone OLI-like | NIWO/RMNP | 941 | 0.028507 |
| Drone OLI-like | WREF | 857 | 0.034915 |
| Drone OLI-like | YELL | 726 | 0.022447 |
| Landsat HLS | california_shrublands | 16 | 0.009731 |
| Landsat HLS | cascades | 13 | 0.020537 |
| Landsat HLS | front_range | 6 | 0.010492 |
| Landsat HLS | gunnison_aspen | 17 | 0.027544 |
| Landsat HLS | yellowstone | 9 | 0.024915 |

## Between-site and within-site shares

Exact sums of squares, summed across B1–B5 and divided by the total, with primary units weighted equally. Within-site means variation among polygon/patch spectra around site means, not pixels inside polygons. These are descriptive shares, not fitted random-effects components. Equal-site weighting and category standardization have not been applied.

| sensor | between_sites | between_units_within_sites |
| --- | --- | --- |
| AOP OLI-like | 5.1% | 94.9% |
| Drone OLI-like | 11.8% | 88.2% |
| Landsat HLS | 35.5% | 64.5% |

## Within-polygon/patch spatial dispersion

Pooled residual SD = sqrt(sum of within-unit SS / sum(n_unit−1)), calculated separately per band. AOP units are polygon × flightline; this avoids treating repeat acquisitions as spatial pixels. HLS units are reference patches; their cells are not independent biological replicates. Single-cell units contribute no residual degrees of freedom and do not establish zero spatial variance. Drone within-polygon spatial variance is unavailable: only polygon medians are retained locally; archived pixel-library paths no longer exist.

| sensor | B1 | B2 | B3 | B4 | B5 |
| --- | --- | --- | --- | --- | --- |
| AOP OLI-like | 0.006569 | 0.005439 | 0.006839 | 0.009037 | 0.023947 |
| Landsat HLS | 0.006271 | 0.006147 | 0.007347 | 0.012161 | 0.028605 |

## Physical reflectance and retained-value results

Retained-value per-band variances follow; variance units are the square of the labeled input units. These rows must not be compared without resolving calibration and sampling support.

| sensor | units | B1 | B2 | B3 | B4 | B5 |
| --- | --- | --- | --- | --- | --- | --- |
| AOP OLI-like | stored_AOP_units_unverified_scale | 46560.1 | 58180.2 | 98343.8 | 145929 | 1.71428e+06 |
| Drone OLI-like | retained_fractional_reflectance | 0.0182699 | 0.0179412 | 0.0297431 | 0.0239067 | 0.0725557 |
| Landsat HLS | physical_reflectance | 0.000558763 | 0.000783439 | 0.00114272 | 0.00244738 | 0.0021343 |

`overall.csv`, `within_site.csv`, `within_category_site.csv` and `within_polygon_or_patch.csv` include retained-value variance, SD, mean, median and IQR as well as shape results. HLS values are physical reflectance; drone values are retained fractional reflectance with existing calibration/correction limitations. The historical AOP table has no calibration metadata; its absolute results remain in explicitly labeled stored units. No /10000 scaling was guessed. A calibrated physical AOP comparison requires the source calibration declaration. Normalized shape is invariant to a common positive scale, but not to band-specific scales or offsets.

`decomposition.csv` contains exact per-band SS contributions; `support.csv` records denominators and availability; `manifest.json` records source/code hashes. No source rasters or libraries were changed. Pixel-weighted decomposition and equal-polygon primary decomposition are separate sampling designs. Large dispersion may reflect ecological composition, acquisition, processing or extreme spectra; it cannot by itself identify sensor error. The within-category/site table supports checking composition without claiming category-adjusted effects.
