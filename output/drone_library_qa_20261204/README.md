# Drone library and flightline review — 2026-12-04

Start with [the PFT report](Drone_PFT_Report.pdf), [the QA overview](Drone_QA_Report.pdf),
and [the interactive flightline gallery](qa/flightline_gallery.html).
[The visual atlas](Flightline_Visual_Atlas.pdf) contains one page per attempted flight.
The gallery links all 43 existing generated QA PDFs, preserved byte-for-byte.

## Population and main findings

- 43 attempts: 38 included and five explicitly excluded. All 38 included flights retain scientific QA caution.
- Native and OLI libraries each contain 320,663 pixel records, reduced to 2,739 labelled polygons from 35 flights with supplied half-diameter crown overlap. Three other included flights have no crown observations.
- Recorded categories: Deciduous, Evergreen, Herbaceous, Woody shrub, Non-vegetated & dead. The last is a heterogeneous cover comparator, not a biological PFT. Species labels do not determine or filter categories.
- Equal polygon weight; nominal imagery years analyzed separately; whole-curve label permutations within mixed-category flights, 9,999 draws, seed 20261204. All 20 eligible native year/pair contrasts have Holm-adjusted NPC p <0.05; all 20 secondary OLI contrasts also do. These are conditional observational differences in this library, not classification accuracy or universal PFT separation. OLI uses the same observations and is not independent replication.
- Native 2023 polygon-median spectra include 136 polygons with at least one band above 1. Some translated 2024 polygon medians are negative. Values remain in the analysis; range audits, full-range plots and source-pixel extreme records make them reviewable.
- Visual review shows strong OLI red/magenta shifts in several Beartooth and Montana State Trust (MTST) scenes, and substantial brightening in some native corrections (for example GAH2). These warrant radiometric review. Shared source stretches can clip colors for display; gray means NoData. These images do not validate cross-site calibration.

## Files and provenance

`pft/` contains native/OLI band summaries, exact comparison support, NPC and sensitivity statistics, per-band contrasts, range audits, compact polygon medians and atlas provenance. The supplied pixel-scale libraries were read in place and not copied. `pft/pft_results.json` records source library SHA-256 values, source cohort identity and method/code hashes.

`qa/flightline_qa_catalog.csv` and `qa/qa_results.json` index all 43 attempts, processing flags, grid checks, preview display limits and original QA PDF hashes. `qa/flight_images/` contains source/native/OLI comparisons; yellow outlines show supplied half-diameter crowns. Excluded BRDF failures show retained topographic-only diagnostics; geometry failures show unavailable outputs explicitly. Every available product matches its prepared source's own CRS/grid within the existing roundoff rule. This is alignment to the supplied grid, not independent geolocation validation.

Existing native QA plots retain a known stored-unit labeling/annotation limitation and are preserved unchanged. The new RGB images decode physical units. All fitted bulk target comparisons remain application checks of an affine-derived target; they are not independent calibration evidence. Nominal year groups are not longitudinal samples; spatial, taxonomic and acquisition confounding remain.

`verification_manifest.json` records final checksums and source-preservation checks. This bundle is separate from the signed delivered cohort (`7e506408727faa7c`); it does not change its population or Data Store receipt. New report files are local outputs and have not been uploaded.

## Reproduction

Use the project scientific environment for `scripts/build_drone_pft_report.py --help` and `scripts/build_drone_qa_gallery.py --help`; pass the archived successful subset/attempt reports and the original local campaign work/contracts. Use a Python environment with ReportLab and Pillow for `scripts/render_drone_library_reports.py --root output/drone_library_qa_20261204`. Exact original source paths/hashes are in the JSON evidence. The compact PFT figures and printable reports can be regenerated from this bundle without reopening rasters; rebuilding RGB previews requires the source rasters.

## Git storage policy

Generated report PDFs, full flightline images, contact sheets and copied original QA PDFs are ignored by Git and preserved locally. The visual atlas alone is approximately 110 MiB. Scripts, compact tables and checksum evidence remain versionable; a checkout does not contain the ignored media. Use the reproduction instructions above to rebuild them. No history rewrite or source-data deletion was performed.
