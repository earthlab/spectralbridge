# MRS2 BRDF failure: source alpha was lost

The legacy10cm export lost the original declared alpha designation. Its unclassified eleventh channel is numerically the warped alpha (p99error0, maximum0.0009766 on the0–10000 scale), but its spectral channels retain bright transparent background.125620of126375near-maximum all-band bright pixels are transparent in the original.86965transparent pixels entered the camera/geometry-valid application domain.

This small contaminated population distorted the global reflectance/angular relationship. The legacy475nm topographic fit produces1024458negative predictions and1034898unresolved predictions. Independent least squares exactly reproduces the saved reference prediction, RMSE and rejection count. The design is full rank with condition219, well within the unchanged precision gate; covariance/roundoff is not the primary cause. The same failure occurs without topographic correction.

| Source/domain | 475nm topographic fit RMSE | Unresolved475nm predictions | Unresolved668nm predictions |
|---|---:|---:|---:|
| Legacy input |0.203445|1034898|572430|
| Same legacy values, original fully-opaque footprint only |0.023776|0|0|
| Original alpha applied before interpolation |0.023776|0|0|

Angles, kernels, reference geometry and estimator are unchanged. The road remains in the opaque-footprint and alpha-aware controls; it is a real bright feature, not the transparent white border. Increasing a dark-pixel threshold keeps the contaminated bright border and therefore does not fix it. Trials11–80% all failed; none is selected.

The full production calculation on a fresh alpha-aware original-source product passes all10BRDFbands with no dark-pixel mask or brightness correction, and completes both translations/full extraction/QA. No source files or QA thresholds were changed. The generic original-source preparation utility requires an explicitly declared alpha channel; it never guesses that any eleventh channel is alpha and never removes an opaque pixel merely because it is bright. Regression tests preserve a genuine bright opaque feature.

This is a source-quality/nodata correction, not independent validation of physical BRDF accuracy. The clean475/668nm scene-wide fits explain only about1% of the reflectance variation; road/vegetation heterogeneity and the assumed camera assignments remain limitations. Passing positivity/conditioning does not demonstrate that this single global mosaic fit identifies a land-cover-independent BRDF.

See diagnosis.json, source_alpha_audit.json, independent_fits.json, brdf_source_comparison.png and the source/production contract for exact metrics, hashes and reproduction. Original inputs and failed mask models are retained.
