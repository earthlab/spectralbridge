# SpectralBridge Feature Requests

Review date: 2026-09-30
Branch: main

This file is the authoritative work queue for non-trivial SpectralBridge work.
Agents must update it before coding, after verification, and whenever work is
left incomplete so the next agent can resume immediately.

## Workflow Rules

1. Read this file before making substantive changes.
2. Select the highest-priority unfinished item unless the user directs
   otherwise.
3. Update the chosen item with `Status`, `Owner`, `Started`, and `Plan` before
   coding.
4. Add or update tests with every behavior change.
5. Update docs when public behavior, contracts, outputs, or workflows change.
6. After verification, record outcome, blockers, and the next recommended task.

## Active Requests

### Figure 4 explicit x-axis labels (2026-12-17)

- Status: Complete; Owner: Codex; verified 2026-12-17; user-directed.
- Delivered: `output/pdf/figure4_axis_labels_20261217/` has both brightness-variant PDF/PNG/SVG with Wavelength (nm) directly beneath each spectral row, separate from legends/colorbar. Added physical space while retaining 7.2-inch width, >=11 pt type, 0–1 values and pixel summaries.
- Verified: Three focused tests and Ruff pass, including axis-label/tick/legend separation and text bounds; frozen summaries identical, both PDFs rendered/visually inspected and both label instances verified in PDF text. Transparency/docs checks refreshed.
- Next: User layout review; prior figure and SI preserved.

### Branch cleanup and public release documentation

Status: Local cleanup and documentation complete. Owner: Codex. Started: 2026-12-15.
Removed three local branches after verifying ancestry, tree identity or patch
equivalence. Preserved unique drone work, unrelated history and the pages branch.
Automatic approval blocked deleting the two merged remote ev branches pending
explicit confirmation. No open PRs. Updated RC2 installation, analytics and
citation guidance. All 15 focused tests, strict MkDocs, rendered links and
441 API checks passed. Next verify Pages deployment and review unique work
before further cleanup.

### 2.3.0rc2 publication

Published and verified on 2026-12-15. Bound double parameters restored exact
agreement across seven tables on DuckDB 1.0.0, 1.5.5, 1.5.6 and 2.0.1.
Moved the new regressions into test_first_use.py to preserve the archived
test checksum. CI 49667473665 and release 49670487613 passed on a324719e.
Both PyPI hashes matched. Clean Python 3.12.8 install, pip check, visible-only
masking and offline example passed. No RC2 blockers. Next collect independent
first-use feedback before considering stable 2.3.0.

### First-use review (2026-12-15)

- Status: Complete locally. Owner: Codex. Started: 2026-12-15.
- Plan: Guard Gaussian projection support, validate paired shapes, improve wheel onboarding and compare DuckDB relation outputs across versions. Retain published RC1 unchanged.
- Verified visible-only rejection, full-grid control, paired offsets and no-support handling. Both documentation snippets ran against the installed RC1 wheel. Focused tests, Ruff, generated references, doc links and strict MkDocs passed.
- Compared seven Parquet summaries within each DuckDB version (1.0.0, 1.5.5, 1.5.6, 2.0.1). All matched. For 1.0.0 the original connection method was absent, so the control used fetch_arrow_table. Two plot-range counts varied across versions independently of the change. Both lessons passed with the 2.0.1 extra-copy warning treated as an error.
- Boundary counts resolved in RC2. The supplied review omitted checks.py, so tests reproduce the described inputs.

### Publish 2.3.0rc1 (2026-12-15)

- Status: Published and verified. Owner: Codex. Started: 2026-12-15.
- Plan: Include the Landsat dependencies used during test collection, verify the preparation commit and run branch CI before tagging. Monitor GitHub and PyPI, and compare published hashes.
- Results: Branch CI and docs passed on 34a82850. All nine jobs in [the release run](https://github.com/earthlab/spectralbridge/actions/runs/49656966687) passed. Confirmed GitHub prerelease status and matching PyPI downloads, GitHub assets and SHA256SUMS. Fresh Python 3.12 PyPI installation, pip check and version import passed.
- Next: Collect independent tester feedback before deciding on a stable release. No stable release authorized.

### Release notes and publishing configuration (2026-12-15)

- Status: Configuration verified. Owner: Codex. Started: 2026-12-15.
- Plan: Update RC notes, restrict deployments to release tags and register the pending publisher.
- Results: GitHub saved a tag-only `v*.*.*` rule for `pypi`. PyPI confirmed the pending `earthlab-spectralbridge` publisher for `earthlab/spectralbridge`, `release.yml`, environment `pypi`. No release triggered.
- Next: Review and commit preparation changes and run branch CI before authorizing the prerelease. Manual dispatch must use the release tag as its workflow ref.

### Exact artifact validation (2026-12-15)

- Status: Local artifact checks passed. Owner: Codex. Started: 2026-12-15.
- Plan: Build 362b6957 once, verify both distributions and exercise the isolated release matrix without publication.
- Verified Twine strict, pip check, SHA-256 and offline installed smoke on macOS arm64. Wheel passed Python 3.11.5, 3.11.18 and 3.12.16. Sdist passed Python 3.11.5. See provenance/release/2026-12-15/artifact-checks.json and local dist/rc1-362b6957/.
- Next: Review release notes and publisher configuration. Linux release gates remain separate. No tag or publication.

### Python 3.11.5 minimum (2026-12-15)

- Status: Complete locally. Owner: Codex. Started: 2026-12-15.
- Plan: Align packaging, supported test matrix, release gates and documentation. Refresh and recheck the lock against PyPI.
- Verified 256 of 256 registry versions with zero active PyPI advisories. See provenance/dependency-security/2026-12-15-python3115.json. The lock dropped 18 variants and added none.
- Passed 11 release metadata tests on Python 3.11.5 and 24 targeted tests on Python 3.12, plus Ruff, lock, release identity, generated API/transparency/supplement and documentation link checks.
- Next: Run full branch CI and exact wheel/sdist gates for the changed candidate before publication.

### Dependency security audit (2026-12-15)

- Status: Audit complete. Owner: Codex. Started: 2026-12-15.
- Plan: Check every registry version in the merged lock against PyPI and compare with November. Preserve dependency versions.
- Verified all 274 registry variants against PyPI. See provenance/dependency-security/2026-12-15.json. The same four versions remain flagged, with 27 additional filelock advisory IDs. Default locked Python 3.10 includes filelock and Pillow. All extras also select older tornado on 3.10 and soupsieve below 3.11.5.
- Follow-up: The Python 3.11.5 minimum above addresses the four affected pins.

### Dependabot cleanup (2026-12-15)

- Status: Complete, merged in #274. Owner: Codex. Started: 2026-12-15.
- Plan: Inspect seven bot PRs, refresh the stale API inventory blocking #273, verify generated files and lock compatibility.
- Results: #265–269 and #271 passed recorded checks. Reproduced #273's stale inventory on main and regenerated it. API reference and AI transparency checks passed, as did all 13 API reference tests. Both proposed locks and a temporary combined lock passed offline uv lock --check.
- Integration: Preserved all seven bot commits, resolved adjacent checkout/setup-python changes and retained DuckDB 1.5.6 in the grouped lock. Verified workflow YAML and the combined lock offline.
- Compatibility follow-up: PR #274 exposed Python 3.10 file_digest and scikit-learn 1.10 C deprecation failures. Reuse streaming SHA256 and map C to reciprocal alpha on supported versions.
- Verification: All 30 targeted tests passed with scikit-learn 1.9.1 and 1.10.0, including hash validation without file_digest and reciprocal regularization. Ruff and API freshness passed.
- Verified all five workflows passed and GitHub marked #265–269, #271 and #273 merged.

### Figure 4 wavelengths and unit interval (2026-12-15)

- Status: Complete; Owner: Codex; verified 2026-12-15; user-directed.
- Delivered: `output/pdf/figure4_wavelengths_20261215/` contains both brightness-variant PNG/PDF/SVG with nominal channel-center wavelength labels (nm), 0–1 normalized reflectance, unscaled difference colorbar, retained A/B spacing and updated captions/interpretation. Equal channel positions retained; no spectral interpolation or change of band definitions.
- Verification: Eight focused tests, Ruff and docs links pass; both PDFs rendered and inspected, minimum 11 pt. Tick labels separated from legends; all frozen pixel medians/IQR/counts unchanged; manifests refreshed.
- Next: User review; SI inference and source calibration unchanged.

### Figure 4 spacing, difference units and NIR interpretation (2026-12-14)

- Status: Complete; Owner: Codex; verified 2026-12-14; user-directed.
- Scope: Additional 0.55-inch A/B spacing, unitless normalized-reflectance ×10,000 difference legend, explicit B1–B5 sum-normalized ordinate. Existing numerical evidence and SI preserved.
- Delivered: `output/pdf/figure4_spacing_units_20261214/` has both brightness-variant PDF/PNG/SVG, frozen per-variant summaries, updated captions, HLS physical-versus-normalized NIR diagnostics and interpretation, source/output hashes and validation. Width remains 7.2 inches; height 10.6 inches provides space without shrinking type/plots.
- Finding: Evergreen HLS median physical NIR 0.2756 versus median per-pixel B5/(B1+…+B5) 0.778563. High plotted NIR is a selected-band spectral-shape share; HLS receives the same plot normalization. It cannot be read as 70–80% physical reflectance or independent drone calibration evidence.
- Verification: Seven focused tests and Ruff pass; curves/heatmaps/counts and physical axis heights preserved, actual frozen summaries reproduced, both final PDFs rendered/visually inspected at >=11 pt. Source hashes reverified; docs links and AI transparency refreshed.
- Next: User review of spacing/unit clarity. Any absolute-reflectance figure is a distinct requested representation requiring source calibration provenance; no scientific scaling/correction assumptions changed here.

### Pixel-level Figure 4 separability and identifiability table (2026-12-10)

- Status: Complete; Owner: Codex; verified 2026-12-10; user-directed, SI table confirmed.
- Scope: Recalculated all five representations on individual pixel spectra with pixel-weighted recall; polygon/patch clusters remain intact for holdout and label randomization. No polygon spectral aggregation or independent-pixel inference.
- Delivered: `output/pdf/figure4_pixel_si_20261210/` contains 25-row journal PDF/PNG/SVG, full-precision CSV, editable LaTeX (not compiled), METHODS/README, per-pair NPC evidence, per-pixel held-out predictions, parent memberships, source/dependency/output hashes and environment/validation records. Drone native/OLI source libraries hash-verified against delivered campaign receipt.
- Method: 9,999 within-domain whole-parent permutations with exact pixel-weighted cluster sufficient statistics and permutation-specific denominators, synchronized max/integrated NPC, ten-pair Holm families and original minimum ten-parent support. Five grouped parent folds plus AOP-site/drone-flight/HLS-region holdout; C=1 balanced logistic with training-only scaling. Native AOP pixels harmonized individually by the existing gap-preserving helper's exact linear-basis operator.
- Findings: 10/10 AOP pairs supported in both representations; 9/10 drone pairs supported in each (herbaceous/shrub unsupported). HLS within-region support and full held-region validation remain unavailable, not zero scores. Pixel recalls are recomputed, not old scores with new n; paired representations share exact parent memberships.
- Verification: Seven focused tests and Ruff pass, including explicit-pixel statistic equivalence, gap preservation, unequal cluster sizes, holdout leakage and print layout. Every class recall recomputed from archived predictions; one held-out prediction per pixel, no parent leakage, zero convergence warnings. All source hashes reverified; final one-page PDF rendered/visually inspected at 7.2 inches with minimum 11 pt. Docs links and AI transparency refreshed. Computational integer-parent encoding migration preserves exact prior AOP memberships and completed fits with explicit evidence.
- Next: User review of pixel-weighted scores and manuscript wording; retain parent support, cohort/calibration limits and provisional HLS labels. Original polygon/patch table and source data preserved; no Data Store deletion or modification.

### Pixel-pooled Figure 4 (2026-12-10)

- Status: Complete; Owner: Codex; verified 2026-12-10; user-directed.
- Scope: Per-pixel B1–B5-normalized spectra pooled directly by researcher PFT; no polygon/year spectral aggregation; n counts pixel observations. Existing inferential units and original figures preserved.
- Source: Retrieved exact 9,785,096-byte current drone OLI library using official macOS GoCommands and existing Data Store authentication. SHA256 a3a59252764983fad567bd9b0af75aa7d6ddab731c3b2e23a68d71ec94a3ca40 matches original campaign receipt. Read locally in place under output/source_cache/drone_successful38_20261204/.
- Delivered: `output/pdf/figure4_pixel_pooled_20261210/` has brightness/no-brightness PDF/PNG/SVG, explicit pixel labels, captions, per-band medians/IQR/counts, support, source/output hashes and retrieval/PDF validation records. All 1,241 HLS, 85,706 AOP and 320,663 drone observations eligible; AOP/drone flight-row-col keys unique. Three stacked colored count rows prevent large n labels overlapping; row B references the same counts in A.
- Verified: Seven focused regression tests, Ruff, docs links and refreshed prompt transparency; tests enforce unequal polygon pixel weights, normalization-before-summary, source identity and readable six-digit labels. Both final PDFs rendered/visually inspected at 7.2 inches/minimum 11 pt; source hashes reverified. No S/I rerun or physical source change.
- Next: User review of pixel-weighted PFT distributions; consider site/year/category composition when interpreting changes. Larger polygons and repeated acquisition observations carry greater weight; pixels are not independent biological replicates.

### Compare exact attached November 19 Figure 4 (2026-12-10)

- Status: Complete; Owner: Codex; verified 2026-12-10; user-directed.
- Scope: Exact attached PDF SHA-256 matches archived 496-cell ZIP. Compare archived data/caption against current brightness and no-brightness figures; correct previous intermediate-version comparison.
- Plan: Verify byte identity, quantify changed HLS and drone curves/cohorts and unchanged AOP, document native-proxy meaning of the old Landsat-like label, preserve source archive.
- Delivered: `output/pdf/figure4_exact_attachment_comparison_20261210/` contains exact archived caption, old/current band summaries, per-category counts/transitions and SHA-256 evidence. Attached PDF is byte-identical to archived November 19 PDF.
- Finding: Old label says Landsat-like but exact caption specifies native MicaSense proxies, explicitly not empirically translated OLI-2. Both drone (243→2739 polygons and processing) and HLS (496 pixels/24 patches→1241/61) changed; AOP curves/counts unchanged. Previous audit used a later intermediate with expanded HLS, not this exact attachment.
- Verification: Two focused regression tests and Ruff pass; exact PDF match and all AOP medians/IQR/counts checked; prompt transparency regenerated.
- Remaining/next: Reconcile NIR metadata/source-pixel limitations recorded in prior audit; distinguish historical proxy labels from actual affine translation in manuscript.

### Figure 4 sample units and B3–B4 change audit (2026-12-10)

- Status: Complete for retained-data audit and revised figures; Owner: Codex; verified 2026-12-10; user-directed.
- Scope: Explicit on-figure pixel/polygon units; compare archived two-flight native drone and expanded translated cohorts, brightness variants and matched identities. Preserve original numerical evidence and inference.
- Plan: Verify counts and summary reproduction, quantify B3–B4 transitions by category and processing/cohort stage, audit source provenance and mappings, test contracts and inspect revised PDF.
- Delivered: `output/pdf/figure4_sample_units_audit_20261210/` includes labeled brightness/no-brightness PDFs, audit report, six-stage category transitions, sample units, matched 157 Goldhill identities, five-band affine consistency and similarity diagnostics, source/output hashes. Historical/current summaries reproduced (old within float32/CSV rounding).
- Finding: Not sample-size-only: old native two-flight baseline versus expanded translated/corrected campaign; deciduous 5→109. Same expanded native transition −0.05626 becomes −0.00889 after translation without brightness, versus HLS −0.01239. No aggregation/counting or green/red mapping error observed in retained summaries.
- Verification: Five focused tests, Ruff, docs links, transparency regeneration and PDF renders/font/width/label checks pass; original figures/inference/source data preserved.
- Remaining limits/next: Reconcile documented 842/862 nm NIR declaration against authoritative source metadata; recover current original pixel archives for full source replay. Log as a calibration/provenance review, not demonstrated cause of B3–B4 change. Retain explicit native-versus-translated and cohort caveats in manuscript.

### Hierarchical sensor variance report (2026-12-10)

- Status: Initial supported report complete; Owner: Codex; verified 2026-12-10; user-directed.
- Scope: Descriptive per-band overall, within-site and within-polygon/patch variance for retained Landsat, AOP and drone cohorts; normalized B1-B5 shape and explicitly labeled retained units; no inferred calibration.
- Plan: Reuse local source tables, preserve distinct sensor sampling supports, compute exact sum-of-squares decomposition, test synthetic nested designs, archive compact tables and source hashes. Drone pixel sources unavailable locally: mark within-polygon spatial variance unavailable; do not substitute polygon medians.
- Delivered: `output/sensor_variance_20261210/report.md`, per-band overall/site/category/polygon CSVs, exact SS decomposition, support and source/code hashes. B1–B5 normalized between-site shares: AOP 5.1%, drone 11.8%, HLS 35.5%; descriptive unmatched cohorts only. Retained-value results included with explicit units.
- Verification: Four synthetic regression tests and Ruff pass; exact SS identities checked on actual tables.
- Remaining/blockers: Drone pixel libraries unavailable locally; AOP historical archive lacks authoritative calibration metadata. Within-drone-polygon spatial variance and calibrated physical AOP variance remain unavailable.
- Next: Recover original drone pixel library and AOP calibration declaration; then extend physical and spatial estimates without substituting polygon medians.

### Figure 4 without drone brightness (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Remove the documented fixed post-translation gains from retained drone polygon spectra before normalization, regenerate descriptive summaries/contrasts with the existing page-width renderer, and preserve corrected figures and all inference. Test gain reversal/order and inspect final PDF.
- Delivered: `output/pdf/figure4_without_drone_brightness_20261207/` contains PDF/PNG/SVG, recomputed medians/IQR and 315 contrast cells, reproducibility notes, source/code hashes and checksums. Corrected baseline summaries reproduced before reversal; sample counts and AOP/HLS unchanged. Fixed gain inverted using the original float32 multiplier; prior storage rounding cannot be recovered bit-for-bit.
- Verified: Three targeted tests pass; Ruff and docs links pass; one-page PDF rendered/visually inspected and audited at 7.2 inches/minimum 11 pt. Source and artifact hashes verified; prompt transparency regenerated. No raster/bulk or S/I rerun.
- Next: Compare this sensitivity figure with the corrected version and select the manuscript presentation.

### Match Landsat inference protocol (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Reuse the manuscript within-domain NPC/minimum-support design and fixed five-fold grouped classifier on 61 independent HLS patch medians. Audit held-region class support, preserve unavailable results, archive evidence and revise the journal SI table without changing other analyses or main artwork.
- Delivered: `output/pdf/manuscript_pft_matched_landsat_20261207/` archives fresh five-fold predictions/memberships and metrics, within-region pair support, held-region support and updated journal PDF/LaTeX/CSV. Recalls 11/12, 11/11, 14/14, 13/15 and 9/9; none of 10 S contrasts meets shared minimum support. Three held regions remove training classes; complete held-region inference explicitly unavailable. Prior pooled HLS evidence, AOP/drone inference and Figure 4 preserved.
- Verification: Six focused regression tests and Ruff pass; frozen source/output hashes checked; 61 unique test predictions in five disjoint folds. One-page PDF rendered and visually inspected at 7.2 inches, minimum 11 pt. Docs and prompt transparency refreshed. LaTeX not compiled (pdflatex unavailable).
- Next: If regional transfer/separation is required, collect additional independent category references across regions using a prespecified design; do not relax support thresholds or replicate pixels.

### Unified journal SI table including Landsat (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Combine five representations/25 category rows into one monochrome journal table, with grouped representation labels, sample units, supported/tested contrasts and explicitly labeled polygon/patch and site/flight recall. Preserve missing Landsat domain scores and provisional-reference caveats. Verify frozen source hashes, create PDF plus editable LaTeX/numerical data, render/inspect and regression-test formatting contracts without rerunning inference.
- Delivered: `output/pdf/manuscript_pft_journal_table_20261207/` contains one-page Table S1 PDF, editable booktabs/multirow LaTeX source, full-precision numerical CSV and checksums. Five grouped representations/25 rows include real Landsat; monochrome horizontal rules, merged representation labels, n units and explicit recall headers. Landsat patch counts retained, domain scores remain unavailable, and cohort/provisional-reference caveats are footnoted.
- Verification: Three synthetic unit/support regression tests pass; Ruff/docs links pass and prompt transparency regenerated. Frozen source hash unchanged. PDF rendered/visually inspected, exactly 7.2 inches wide with minimum 11 pt text. LaTeX source not compiled because pdflatex is unavailable; delivered PDF rendered with ReportLab. No scientific analysis or existing artwork changed.
- Next: Manuscript review and insertion of Table S1; adapt editable LaTeX to the target journal template if needed.

### One-line sample counts, regular y labels and centered bar (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Pack each colored count group on one line using compact separators and a shared neutral n= prefix per row, without shrinking below 11 pt. Explicitly set regular, muted y labels and center the shared colorbar on the page. Move the single-line counts below their heatmaps per latest steering; preserve all counts, colors and numerical evidence and verify bounds/final PDF.
- Verified: Single-line, series-colored counts placed below heatmaps in both rows, with shared neutral n= prefixes and compact separators. Both y-axis labels explicitly regular weight; single colorbar centered at page midpoint. Five focused tests, Ruff/docs links and rendered PDF/font audits pass (>=11 pt at 7.2-inch width). Source values, contrast tables, palette and SI artifacts unchanged; captions, prompt transparency and checksums refreshed.
- Next: User review of count placement and centered colorbar.

### Sample counts colored by their series (2026-12-07)

- Status: Complete; verified 2026-12-07; Owner: Codex; user-directed.
- Plan: Color individual counts by sensor in row A and PFT in row B, matching the line legends. Preserve neutral n=/separators, count order, 11-pt minimum, data and current vertical arrangement; verify labels and final PDF.

- Verified: Individual row A counts match sensor colors and row B counts match PFT colors, with neutral n=/separators. Packed two-line text preserves legend order, counts and 11-pt print minimum. Five focused tests and Ruff/docs links pass; final PDF rendered/visually checked and font-audited at >=11 pt at 7.2 inches. Source/evidence/palette/SI hashes unchanged. Captions, prompt transparency and checksums updated.
- Next: User visual review of the updated layout and colored sample labels.

### Reordered rows, denser y ticks and symbol-pair contrast keys (2026-12-07)

- Status: Complete; verified 2026-12-07; Owner: Codex; user-directed.
- Plan: Use requested title→plot→legend→count→heatmap hierarchy in row A and title/subtitle→plot→legend→count→heatmap→bar in row B. Add y labels to both rows, 1,000-unit ticks and paired colored line-dot heatmap keys matching source/category legends. Preserve 7.2-inch >=11-pt layout, scientific data, palettes, thin circles, stacking and shared scale; verify bounds/order and PDF.

- Verified: Requested title/plot/legend/count/heatmap sequence implemented in both rows; B includes subtitle and final shared bar. Both y labels restored with 1,000-unit ticks. First heatmap in each row has paired colored line-dot keys applying across panels; key-color order checked against exact contrast rows. All borders/scales, thin circles, palette and curve stacking retained. Five focused tests and Ruff/docs links pass; final PDF rendered/visually checked and font-audited at >=11 pt at 7.2 inches. Source/evidence/palette/SI hashes unchanged. Captions, prompt transparency and checksums updated.
- Next: User visual review of the updated layout and colored sample labels.

### Restore plot-first Figure 4 hierarchy with readable type (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Remove rejected colorbar label; retain >=11 pt at confirmed 7.2-inch width while restoring plot prominence. Enlarge line panels, compress heatmaps and move their pair key into caption, differentiate 12-pt regular titles from subdued 11-pt counts/ticks, simplify upper tick density without dropping bands. Preserve data, colors, thin solid circles, stacking and shared heatmap scale; audit and visually inspect final PDF.
- Verified: Removed rejected label. Line panels increased from 1.2/1.3 to 1.8/1.88 inches tall; heatmaps reduced from 0.57/1.55 to 0.21/0.70 inches. Titles 12 pt regular, supporting text 11 pt and subdued; top axes label alternate bands while retaining all data. Full contrast pair key moved into caption with sparse lower indices. Final PDF remains exactly 7.2 inches wide with audited minimum 11 pt; no clipped text. Five focused tests and Ruff/docs links pass; source/evidence/palette/SI hashes unchanged. Caption, font audit, prompt transparency and checksums updated.
- Next: User aesthetic review of restored plot-first layout.

### Explicit colorbar contrast label (2026-12-07)

- Status: Complete; verified 2026-12-07; Owner: Codex; user-directed.
- Plan: Label the shared heatmap bar as absolute median difference in scaled normalized-reflectance units; distinguish it from ribbon IQR rather than mislabeling a descriptive contrast as variance. Preserve the 11-pt print minimum and verify bounds.

- Verified: Shared bar now explicitly names absolute median difference and scaled normalized units, distinguishing it from ribbon IQR. Final label remains 11 pt and within the page. Five focused tests, Ruff/docs links and final PDF visual inspection pass. Source tables, scientific evidence and supplementary artifacts remain unchanged. Prompt transparency, captions, print_font_audit.json and checksums updated.
- Next: User review at actual 7.2-inch print placement.

### Curve stacking follows legend order (2026-12-07)

- Status: Complete; verified 2026-12-07; Owner: Codex; user-directed.
- Plan: Set explicit descending line z-order in legend sequence for both rows: first legend entry front, last behind. Deciduous is front and black non-vegetated/dead behind in row B. Keep all IQR fills behind all lines, preserve the 7.2-inch/11-pt print layout and all values, and re-audit final PDF.

- Verified: Explicit descending z-order follows legend sequence in both rows; deciduous frontmost and black non-vegetated/dead backmost. All IQR fills remain behind all lines. Regression asserts layer order and unchanged line colors. Five focused tests, Ruff/docs links and final PDF visual inspection pass. Source tables, scientific evidence and supplementary artifacts remain unchanged. Prompt transparency, captions, print_font_audit.json and checksums updated.
- Next: User review at actual 7.2-inch print placement.

### True page-width Figure 4 with minimum 11 pt type (2026-12-07)

- Status: Complete; verified 2026-12-07; Owner: Codex; user-directed; printed width confirmed 7.2 inches.
- Plan: Rebuild main Figure 4 at actual print width rather than reducing the 16-inch artwork. Reflow titles/counts and heatmap labels to retain minimum 11 pt throughout, preserve colors/curve styles/shared normalization and all data. Inspect PDF layout and audit actual PDF font sizes and page dimensions; preserve supplementary artifacts.

- Verified: Main PDF rebuilt at exactly 7.2 × 9.5 inches. All 153 extracted text runs are 11 pt; effective PDF text transforms preserve that size at the confirmed placement width. Titles/counts wrap, top band labels rotate and compact heatmap abbreviations avoid clipping. Automated text-bounds check and direct PDF font audit pass. Five focused tests, Ruff/docs links and final PDF visual inspection pass. Source tables, scientific evidence and supplementary artifacts remain unchanged. Prompt transparency, captions, print_font_audit.json and checksums updated.
- Next: User review at actual 7.2-inch print placement.

### Matched heatmap borders and larger spaced legends (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Reuse one white cell-divider style across both heatmap rows, explicitly verify the same normalization and single colorbar, increase both line legends to 13 pt and move row B PFT legend upward. Preserve analytical values, palette and thin solid circle curves; render/inspect PDF and update regression contracts/metadata.
- Verified: Shared helper adds identical white 0.4-pt cell dividers to all eight heatmaps; all use the same normalization object (0–5,000) and one colorbar. Both line legends enlarged to 13 pt; row B PFT legend moved up 0.24 inches. Four focused tests, Ruff/docs links and final rendered PDF inspection pass. Scientific evidence, palette, contrasts and supplementary files unchanged; prompt transparency and artifact metadata/checksums refreshed.
- Next: User review of borders and legend spacing.

### Solid thin circles and slightly wider row spacing (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Keep palette unchanged, make every curve/legend a 0.8-pt solid line with circle markers, increase row separation by 0.4 inches, retain matched titles/counts and regenerate/inspect main figure only. Update display metadata/caption and verify source/SI preservation.
- Verified: Uniform 0.8-pt solid circle-marked curves and matching legend entries. Palette unchanged; row separation increased by 0.4 inches. Main PDF/PNG/SVG and swatches rebuilt, rendered PDF visually checked. Four focused tests and Ruff/docs links pass; source/SI hashes unchanged. Captions, prompt transparency and manifest/checksums refreshed.
- Next: User visual review of uniform curves and spacing.

### Accessible PFT encoding, thinner lines and uniform titles (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Replace row 2 red/green dependence with an Okabe–Ito subset and redundant markers/dashes; thin all curves and align legend symbols. Add row 2 category counts in PFT legend order. Set category/product titles to one regular-weight size, preserving simple labels, scale, heatmaps and numerical evidence. Update palette provenance, test and visually verify PDF.
- Verified: Row 2 uses an Okabe–Ito subset with distinct markers/patterns; all curves 0.8 pt and titles 11 pt regular. Row 2 counts added in PFT legend order. Four focused tests, Ruff/docs links and rendered PDF inspection pass; evidence and supplementary artifacts unchanged. Metadata, prompt transparency and checksums refreshed.
- Next: User visual review.

### Bright eight-color palette and simpler product labels (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Research categorical palettes; preview eight G10 colors with unique assignments across three sensors/five PFTs, increase line visibility and retain shared blue heatmaps. Use requested two-line row 2 product names. Preserve scale, analytical values and supplementary figures; document palette source/hex mapping and verify final PDF.
- Verified: Eight saturated colors selected from documented G10 categorical sequence, assigned uniquely to three sensors and five PFTs. Matching IQR fills and slightly heavier lines improve visibility; blue heatmaps retained. Requested row 2 names fitted as two-line headings. Added reusable line_palette.json and swatch PNG with source attribution. Four focused tests, Ruff/docs links and final rendered PDF inspection pass; source evidence and SI artifacts unchanged. Prompt transparency and artifact checksums refreshed.
- Next: User aesthetic review of the brighter palette candidate.

### Figure 4 display scale 0–10,000 (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Multiply rendered medians/IQR and differences by 10,000, set axes 0–10,000, preserve source B1–B5 normalization and label scaled normalized reflectance explicitly. Do not claim recovered physical reflectance. Preserve supplementary figures and numerical inference; update caption/display metadata, test and visually verify.
- Verified: Main axes span 0–10,000 and shared heatmap bar 0–5,000. Rendered medians/IQR and gaps scaled uniformly by 10,000; axes/caption explicitly say normalized reflectance ×10,000. CSV retains base normalized gaps plus display_gap/display_scale fields. Source normalization and scientific inference unchanged; supplementary artifacts byte-identical. Four focused tests, Ruff/docs links and final rendered PDF inspection pass; prompt transparency/checksums refreshed.
- Next: Manuscript review; an actual absolute-reflectance figure would require removing shape normalization and resolving source-unit provenance rather than merely rescaling axes.

### Shared blue heatmaps and compact Figure 4 spacing (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Preserve line/IQR palettes; use one blue palette and shared colorbar for both heatmap rows, move row B upward and trim corresponding page whitespace. Preserve axes/contrast units and numerical evidence, regenerate main artwork only and visually verify.
- Verified: All heatmaps share the existing blue palette/numeric scale and one bottom colorbar. Line/IQR colors retained. Row B moved upward and page shortened by 1.36 inches, with final PDF rendered/visually checked for readable legends and spacing. Four focused tests plus Ruff/docs links pass. Source evidence and supplementary artifacts unchanged; captions, prompt transparency and output checksums refreshed.
- Next: Manuscript visual review of the tighter main figure.

### Standardized Figure 4 axes, unscaled gaps and row palettes (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Set eight spectral axes to 0–1, remove ×100 from descriptive differences, remove on-figure heatmap explanations, use distinct coordinated row palettes with separate colorbars and shared numeric limits. Keep normalized source summaries and inference unchanged, clarify native difference units in external caption, export unscaled contrast values and verify contracts/PDF layout.
- Verified: Eight axes fixed at 0–1; all contrast values are unmultiplied normalized-reflectance differences. Row A has cool line/blue heatmap palettes, row B warm earthy line/terracotta heatmap palettes; both heatmap bars share 0–0.5 limits. Removed both on-figure explanatory text blocks and moved definitions to external caption. Exported 315 contrast cells (40 unavailable), independently verified against previous scaled values.
- Checks: Eight focused tests, Ruff and docs links pass. Final vector PDF rendered/visually verified; source hashes unchanged and every supplementary artifact byte-identical. Prompt transparency and final manifest/checksums refreshed. `--plots-only` redraws main artwork while preserving supplementary figures.
- Next: Manuscript review of standardized main figure and external legend.

### Minimal Figure 4 panel markers (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Remove Figure 4 decorative header bars and descriptive panel headings; retain only subtle A/B markers and essential category/sensor/axis labels. Preserve separate supplementary tables and all numerical evidence; regenerate and visually verify main artwork.
- Verified: Main PDF/PNG/SVG now have subtle gray A/B letters without section bars/titles or decorative category bars; essential category/sensor labels remain. Figure title removed and top whitespace cropped. Final PDF rendered/visually checked; PDF text excludes removed headings. Source evidence hashes unchanged; Ruff/docs links pass, prompt transparency regenerated and output checksums refreshed.
- Next: Manuscript visual review of the minimal panel markers.

### Split manuscript spectra and supplementary S/I figures (2026-12-07)

- Status: Complete; Owner: Codex; verified 2026-12-07; user-directed.
- Plan: Export plot-only A/B with header bars, plus standalone S/I tables with and without real HLS Landsat. Replace paired percentages with separate explicit recall columns; preserve AOP site/drone flight and HLS patch protocol distinctions, verify frozen HLS evidence hashes, retain prior combined artwork and all numerical tests, render all PDFs and add focused label/evidence contracts.
- Delivered: `output/pdf/manuscript_pft_split_20261207/` contains plot-only Figure 4 with A/B header bars and heatmaps, plus separate supplementary S/I figures with and without real HLS Landsat, each PDF/PNG/SVG. Percentage pairs are replaced by new-polygon and new-site/flight recall columns. HLS has explicit new-patch recall with counts and new-region score marked Not available.
- Verification: Seven focused tests pass, including label/holdout-unit contracts and rejection of unsupported patch recall; Ruff/docs links pass. All three one-page PDFs rendered/visually verified and text-checked. Frozen HLS summary matches the original analysis manifest; AOP/drone values and prior combined artwork are unchanged. Manifest/checksums, numerical evidence and detailed captions included; no inference rerun. PDFs are 38–65 KiB.
- Next: Choose preferred supplementary version for manuscript; retain provisional HLS reference and distinct holdout-unit caveats.

### Within-sensor PFT contrast heatmaps in Figure 4 row 2 (2026-12-05)

- Status: Complete; Owner: Codex; verified 2026-12-05; user-directed.
- Plan: Add ten pairwise category-median gap rows per sensor, by band, sharing row 1 scale/normalization and missing-band convention. Export numerical contrasts, preserve S/I results, render/inspect PDF and test gap contracts.
- Verified: Added ten PFT-pair rows per sensor beneath row 2 curves, with shared row 1/2 color scale and black unavailable SWIR. Exported and independently checked all 210 band-pair cells (20 unavailable drone SWIR cells). Eight focused tests, Ruff and docs links pass; prompt transparency regenerated. Final one-page PDF rendered/visually verified; S/I evidence hashes unchanged.
- Next: Manuscript layout review; updated PDF/PNG/SVG and caption remain in `output/pdf/manuscript_pft_20261205/`.

### Three-row manuscript PFT figure with four tested representations (2026-12-05)

- Status: Complete; Owner: Codex; verified 2026-12-05; user-directed.
- Plan: Preserve previous delivered Figure 4; build revised three-row manuscript figure with sensors per PFT, PFTs per sensor, and AOP full/AOP OLI-like/drone native/drone OLI-like S/I tables. Read compact AOP and completed drone libraries in place, rerun identity-safe tests and archive support/predictions, methods and hashes. Retain HLS descriptive inputs and explicit calibration/reference limits; render/inspect final PDF and focused regressions.
- Delivered: `output/pdf/manuscript_pft_20261205/figure_4_pft_three_rows.pdf`, PNG/SVG, full caption, numerical summaries and four representation evidence folders. Plot rows share current 1,241-cell HLS, 3,639 AOP and 2,739 completed-cohort drone summaries. Table replaces Landsat with AOP full (360 common channels), AOP OLI-like (7), drone native (10) and drone OLI-like (5).
- Analysis: Forty newly run NPC contrasts (ten planned pairs per representation, 9,999 within-domain whole-polygon permutations, Holm per representation) all supported; fixed-C balanced logistic recall varies substantially. Repeated AOP years averaged within identity; identifiability uses five grouped polygon folds and held AOP site/drone flight domains, with identical memberships for paired representations. New protocol and distinct populations are explicit; old archived site-year counts are not reused or silently relabeled.
- Verification: Seven focused regressions, Ruff and docs links pass. Four hash-matching evidence checkpoints reuse successfully; source hashes and train/test identity/domain separation checked. One-page vector PDF rendered and visually verified. No source libraries, prior publication bundle, signed cohort, response functions or calibration coefficients changed. Figure artwork is below 1 MiB per file.
- Next: Manuscript review of three-row layout and interpretation; observational separability does not establish classification accuracy, external-site transfer or calibration. Source units and drone caution flags remain explicit in caption.

### Keep bulky drone report outputs out of Git (2026-12-05)

- Status: Complete; Owner: Codex; verified 2026-12-05; user-directed.
- Plan: Identify oversized Git candidates, ignore regenerable report PDFs and visual assets while retaining local files, scripts and compact provenance. Check whether history cleanup is necessary before proposing it.
- Verified: 110.1 MiB visual atlas is untracked. Scoped ignore rules exclude generated drone PDFs, copied QA PDFs, flight images and contact sheets; local files retained. Compact analysis/provenance and scripts remain Git candidates. No remaining Git candidate exceeds 100 MiB; no history rewrite needed for this report. Other existing large tracked assets are unchanged.
- Next: Commit/push source and compact evidence as usual; distribute bulky report media through artifact storage separately.

### Drone PFT library report and complete flightline visual QA (2026-12-04)

- Status: Complete; Owner: Codex; verified 2026-12-04; user-directed.
- Plan: Use immutable selected38-flight native/OLI libraries and canonical researcher cover_category labels; summarize polygon-level PFT spectra, blocked between-category comparisons using established methods, support/composition and limits. Surface existing per-flight QA reports and build readable confirmatory imagery for all43 attempted flightlines (38 included plus five visibly excluded), with source/corrected views, own-grid alignment, source hashes and QA flags. Create separate report artifacts; do not mutate or republish the verified cohort.
- Delivered: `output/drone_library_qa_20261204/` contains 12-page PFT report, six-page QA overview, 43-page visual atlas, HTML gallery, three contact sheets, all 43 existing QA PDFs as checksum-verified copies, compact polygon spectra and comparison/support/range tables. Both unchanged 320,663-row libraries reduce to 2,739 labelled polygon identities from 35 overlapping flights. All 20 year-specific native and 20 secondary OLI contrasts meet adjusted NPC p<0.05 under within-flight label exchangeability, with limitations explicit.
- QA findings: All 38 included flights retain scientific caution. All available product grids match their own prepared source; five exclusions remain visible. Strong OLI magenta shifts in several Beartooth/MTST scenes, native brightening, native 2023 polygon spectra above 1 and small OLI negatives require review; no observations or source products changed.
- Verification: Four focused regression tests pass; Ruff/docs links pass; prompt transparency regenerated. All 61 PDF pages rendered and visually inspected; overlapping heatmap colorbar corrected and affected pages rechecked. `verification_manifest.json` records source-preservation, original-PDF hashes, report/code checksums and exact population checks.
- Next: User visual/radiometric review of flagged scenes and independent reflectance evidence before scientific interpretation. New reports are local and separate from the already verified Data Store cohort; no republishing performed.


### User-selected successful-flight drone bulk cohort (2026-12-04)

- Status: Complete; bulk/library and verified Data Store delivery finished. Owner: Codex; verified 2026-12-04; user explicitly excludes failed flights.
- Plan: Preserve original 43-flight incomplete run, validate exact38 completed /five failed cohort, run compact bulk and intentional native/OLI half-diameter libraries from immutable source products, record exclusions and subset identity, and checksum/readback-deliver successful individual and bulk products using existing upload helper. No scientific fallback or ordinary pixel cache.
- Exclusions: Ruby2023, BeartoothManual1, Kremmling10, Kremmling22 and MTST5. User selection supersedes the pending full-versus-partial cohort decision.
- Actual run: Selected38_of43 signature7e506408727faa7c; compact bulk accepted38/rejected5 and analyzed74,801,459 raster observations. Native/OLI half-diameter libraries each320,663 rows from35 overlapping flights; three no-crown flights retained. All15 global candidate fits reproduce registry-plus-brightness coefficients within tolerance. Original43-flight run and source products preserved.
- Verification: Eleven targeted subset/post-translation tests pass, including real producer→subset→bulk/library and durable byte-identical delivery copies. Ruff/docs links pass. Normal bulk remains compact; largest analysis Parquet has2,828 rows.
- Verified delivery: 2,073 product/metadata objects passed full remote SHA256 readback; completion receipt uploaded and independently read back last. Destination spectralbridge_processed/drone_2023_2024_successful38_of43_campaign_294e99eebca23e98. Exactly 38 delivered flight directories, both libraries and all bulk outputs verified; original 43-flight attempt and five exclusions preserved. Full evidence in SUCCESSFUL_SUBSET.md, successful_subset_delivery.json and successful_subset_remote_receipt.json.
- Next: Review/use the delivered 38-flight dataset and compact reports. Any future inclusion of the five failures requires source-camera recovery/scientific review; not required for this completed cohort. Local delivery log /private/tmp/drone_successful_subset_delivery_20261204.log.


### Investigate five local drone failures (2026-12-04)

- Status: Investigation complete; source recovery/scientific decisions remain. Owner: Codex; verified 2026-12-04.
- Delivered: failure-investigation/README.md and findings.json document two source-camera mismatches and three reproducible conditioning rejections. Fresh downloads match the two bound bad CSV hashes. Manual1 camera trajectory is in Manual7 area,26km from its own raster/KML; CSV2720 versus own report2760 cameras. Kremmling10 has lon/lat under EPSG5070,178 DJI rows versus2740 M300 aligned cameras: geographic reinterpretation fixes proximity but does not verify sensor/flight identity, so no CRS-only promotion.
- BRDF evidence: Ruby/Kremmling22/MTST5 have plausible heights and full numerical rank3; actual near-nadir scenario designs exceed2896.309 limit by5.80%/1.84%/0.06%. Float64 angle conversion does not recover support. Corrected previous MTST expansion: Montana State Trust lands. Original file/folder acquisition-date conflicts retained.
- Verification: Six source reports and metadata retrieved read-only; two survey pages visually checked. Three local diagnostic scripts reproduce all position, height and conditioning evidence byte-for-byte; Ruff and docs links pass. No production source/products, scientific thresholds or models changed.
- Next: Obtain exact matching M300 camera exports/project identities and exposure times for Manual1 and Kremmling10. Recover mosaic contributor geometry or review a scientifically justified BRDF strategy for the other three. No correct replacement located in the bounded inspected collections. Follow-up user choice: exclude the five failures and use the explicitly selected38-flight subset; no alternative scientific model selected.
- Follow-up: Add earlier source-camera association/coordinate consistency checks to preparation so complete metadata binding is not mistaken for verified source association. Keep diagnostics bounded and preserve declared-versus-adopted provenance.
- Preserve: Final campaign signature90a2a872b2796d70 and all38 successful flights; investigate in separate provenance/work directories.


### Local full drone campaign execution and delivery (2026-12-04)

- Status: All 43 attempted locally; 38 completed, five blocked/failed; user-selected successful subset bulk/library and verified delivery complete. Owner: Codex; verified 2026-12-04.
- Plan: Reuse authenticated staged sources and 43 source-specific contracts, enforce current pilot, run every flight sequentially, assemble native/OLI crown libraries and compact bulk outputs, then verified Data Store delivery. Preserve failures and source bytes; do not relax model/science gates.
- Local work: /private/tmp/spectralbridge-drone-campaign-20261204/execution; 3.2 TiB free at start.
- Fix/verification: Campaign explicitly opts into no-crown completion while public default remains strict; four targeted regressions and two real-producer integration cases pass. Updated real pilot passes. All 38 completed flights independently verified across every valid translated pixel and all native/OLI polygon rows; 320,663 rows per library distributed across individual products.
- Failures: Ruby, Kremmling22 and MtSt5 have insufficiently conditioned BRDF angular designs. BeartoothManual1 and Kremmling10 declared cameras are approximately26km/2127km from imagery; no pixels satisfy the85° geometry bound. No scientific thresholds, masks or source coordinates relaxed.
- Original full-population status:43-flight bulk closeout was not run. The user subsequently selected38 successful flights; their bulk/library assembly and verified delivery are complete in the separate cohort above. Evidence: provenance/drone-campaign/2026-12-04/LOCAL_RUN.md, local_execution_summary.json, local_value_verification.json.
- Next: User selected investigation of the failures; full-population gate retained. Obtain matching M300 camera exports for the two mismatches and review BRDF geometry/strategy for the three conditioning failures. No partial cohort selected. Preserve17GiB run tree under signature90a2a872b2796d70.


### Portable CyVerse source bundle (2026-12-04)

- Status: Complete; Owner: Codex; verified 2026-12-04.
- Delivered: dist/spectralbridge_cyverse_drone_20261204.zip contains 475 required source/script/data/provenance/notebook files, SHA256 manifest and START_HERE instructions (1.3 MiB). Notebook handles source bundles without .git. No raw imagery, credentials or local environments included.
- Verification: ZIP integrity and all member hashes pass; fresh extraction imports the pipeline/preparation/closeout modules, contains required configuration and compiles notebook cells. Five notebook tests pass. No full production execution or upload.
- Next: Upload ZIP to CyVerse data-store, extract it and open its enclosed notebook.


### CyVerse notebook repository search cell (2026-12-04)

- Status: Complete; Owner: Codex; verified 2026-12-04.
- Delivered: Full all-flights notebook searches home to depth five with a 60-second timeout before configuration, reports candidates, automatically selects a unique checkout and retains explicit REPO override. No checkout yields transfer guidance. All scientific processing, library and verified-delivery cells retained.
- Verification: Five notebook tests pass, including real bounded-search fixtures and full workflow checks; Ruff passes.
- Next: Replace the CyVerse notebook with this complete version and run its repository-search cell first.


### CyVerse notebook repository discovery (2026-12-04)

- Follow-up verified: Complete corrected all-flights notebook provided again; all four notebook tests pass. First configuration cell supports explicit REPO and no longer uses next(...) discovery.

- Status: Complete; Owner: Codex; verified 2026-12-04.
- Delivered: Both production notebooks accept an explicit REPO path and explain missing checkout requirements with the actual working directory, replacing StopIteration.
- Verification: Four notebook tests pass, including nested discovery, explicit path override and missing-checkout errors; Ruff passes. Prompt log preserves the supplied traceback verbatim, including its trailing whitespace.
- Next: Set REPO to the actual CyVerse checkout path or transfer the matching full checkout if absent.


### Clean CyVerse campaign run notebook (2026-12-04)

- Status: Complete; Owner: Codex; verified 2026-12-04.
- Delivered: examples/drone_cyverse_all_flights.ipynb provides setup/authentication instructions, persistent configuration, source-specific preparation, current pilot, all-flight processing, compact bulk/native+OLI libraries and automatic verified delivery. A saved completed-campaign pointer supports upload-only retries. Existing notebooks retained.
- Verification: Two focused notebook tests pass, including syntax, clean outputs, explicit execution switches, stage order and upload restart wiring; Ruff and diff checks pass. Optional nbformat schema validation was unavailable because nbformat is not installed. Production execution was not launched.
- Next: Transfer the matching entire checkout to CyVerse and follow the notebook setup and execution cells.


### Full drone campaign preparation, spectral library and Data Store delivery (2026-12-04)

- Status: Preparation complete; full campaign execution and delivery pending. Owner: Codex; verified: 2026-12-04.
- Scope: Prepare all manifest flightlines with the general NIWO-derived OLI brightness correction, then run existing compact bulk analysis, assemble the intentional drone polygon spectral library, and checksum-verify delivery of individual plus bulk/library products to CyVerse. Preserve all scientific/source gates and restart safety; no ordinary bulk pixel cache.
- Plan: Reconcile saved/live inventory and established source/camera/mask settings, implement reusable preparation/preflight and bounded bulk/library closeout using existing utilities, wire the production notebook through verified final upload, add regression/contract/end-to-end tests, and record actual readiness/blockers and exact reproducible commands. Upload of completed processed products is authorized by the user; never publish an incomplete campaign as complete.

- Verified: All 43 source-bound contracts prepared from authenticated source snapshots, with individual CRS, wavelengths, camera and terrain metadata. Combined 7,393 AOP/UAS half-diameter crowns; MRS1/MRS2/CW1 have no supplied crown overlap. Real Goldhill pilot passed independent five-band arithmetic over 6,177,148 valid pixels per band, ten VALID BRDF fits, 143,105 rows in each polygon table and current bulk preflight; scientific QA remains caution. Focused regression/end-to-end suites pass.
- Delivery: Notebook sequences all flights, compact bulk statistics, native/OLI crown libraries and checksum/readback-verified Data Store upload with completion receipt last. No full campaign or actual product upload performed.
- Next: Deploy matching checkout to persistent VM storage, prepare/revalidate source contracts, review current pilot QA and enable RUN_ALL. Retain source-interpretation/contributor/vertical-datum cautions and the separately tracked native QA display issue. Evidence and instructions: provenance/drone-campaign/2026-12-04/README.md.


### General applicability of NIWO-derived brightness values (2026-12-03)

- Status: Completed; Owner: Codex; Started/verified: 2026-12-03; user-directed clarification.
- Scope: NIWO is the calibration site; the supplied values are intended generally across drone analyses using the supported five-band MicaSense-to-OLI product. Record the user's applicability decision, propagate the common selection into the campaign notebook template, retain source JSON/draft provenance and existing input/model/mask contracts.
- Delivered/verification: Recorded general applicability in drone/data/JSON docs and an addendum to the preserved pilot report. Main campaign notebook now selects the common percent table/provenance for every flight and supported OLI target, with a new non-overwriting v3 template. Eight focused tests pass, including two non-NIWO sites sharing the same correction while reviewed contracts remain untouched; Ruff/docs links/transparency pass. Runtime science/defaults, supplied JSON and frozen pilot evidence unchanged.
- Next: Complete/reuse source/geometry/mask contracts and run campaign preflight; the calibration applicability question is resolved and must not be requested again.


### NIWO post-translation VM campaign pilot (2026-12-03)

- Status: Completed implementation and real staged-flight pilot/restart verification; Owner: Codex; Started/verified: 2026-12-03; user-directed.
- Delivered: Additive explicit per-flight `post_translation` mode, independent of pre-correction affine calibration. Requires OLI-only target, mask and applicability provenance; supplied draft record/hash and local mask hash enter immutable run identity. Pilot validation checks header/sidecar/result and audit; stale applicability/mask/implementation invalidates reuse. Appended portable VM notebook pilot, retained existing gates/defaults. Fixed requested-brightness audit and translation QA physical-unit comparison before approving pilot evidence.
- Actual execution: Real original-alpha AOP_MRS2_20230814 with preserved 10% dark-pixel proxy and original camera/terrain declarations, through the VM runner on a local staged CyVerse mirror; no remote VM execution, full campaign or upload. All ten BRDF fits VALID; overall scientific QA caution. Final signature `ea6db6b95c808886a2f3e03ea35066dedba2324c41413a94dca4a6d7ef4dc5cb`.
- Verification: 62 focused tests pass; Ruff/docs links/API and AI-transparency generation pass. Independently checked all 3,093,847 valid pixels in five bands (max fractional equation error 1.12e-7) and all unique Parquet rows (max error 4.47e-8). Native corrected bytes equal matched masked baseline. Restart reused outputs with all six raster/table mtimes/sizes unchanged. Translation QA inspected. Reproduction scripts, compact provenance/model/mask evidence and report under `provenance/drone-calibration-translation/2026-12-03/niwo-brightness-pilot/`.
- Limits/next: No pilot execution blocker. Draft scene-specific coefficients do not establish independent HLS accuracy or cross-flight applicability; user resolved scope on 2026-12-03: NIWO is the calibration site and the values are intended generally across analyses. Applicability choice is no longer pending; complete source/geometry/mask contracts and campaign preflight remain required. Existing contributor/vertical-datum/translation cautions remain. Native QA stored-unit labels/annotation overlap recorded separately below.

### Native drone QA units and annotation follow-up (2026-12-03)

- Status: Todo; identified while inspecting the real NIWO pilot.
- Scope: `qa_plots.py` native correction panel displays stored numeric native values with generic reflectance labels and overlapping annotations. Physical translation QA is fixed/tested in the pilot item; native pixels/corrections are unchanged and independently verified.
- Recommended next task: Add explicit physical or stored-unit labeling/decoding and layout regression coverage for the native panel; preserve analytical values and existing source/radiometry contracts.

### NIWO masked MicaSense-to-HLS brightness delivery (2026-12-03)

- Status: Completed; Owner: Codex; Started/verified: 2026-12-03; user-directed.
- Delivered: Supplied JSON preserved byte-for-byte in packaged brightness data. Explicit `translation_brightness_system_pair` applies the draft percent gains after OLI affine translation, before storage scaling, with target band/wavelength checks, NoData preservation, full configuration/SHA-256 in header and sidecar, restart signature and QA audit. Defaults/native sources unchanged. Data README, JSON catalog and drone vignette document provenance, draft limits, addition date and usage. Prompt/transparency and API artifacts regenerated.
- Verification: 33 translation/brightness tests and 77 existing drone pipeline cases pass; two parameterized production-shaped TIFF→correction→translation→polygon/QA cases additionally pass with brightness off/on and restart reuse. Ruff and docs links pass; source JSON byte comparison passes. Existing deprecation/all-NaN fixture warnings remain. Built-site API checker requires a rendered site and was not run; API source generation succeeds.
- Limits/next: Synthetic offline software verification only; no production flight execution or empirical accuracy claim. Next: explicitly select the table for the intended masked NIWO product and inspect before/after independent HLS comparisons; supplied coefficients remain draft.

### Local spectral consistency metrics in cohort inspection (2026-12-03)

- Status: Completed implementation, full-cohort enrichment and delivery verification; Owner: Codex; Started/verified: 2026-12-03; user-directed.
- Scope: Add Gaussian neighborhood spectral residuals, spectral-angle/brightness diagnostics and patch consistency metrics inspired by Zhang and Liu (2024), sections 3.1.1-3.1.2. Recompute for the full frozen cohort and create updated table/PDF versions while preserving previous outputs, all members, PPI scores and human-review records. No SLIC/FCM unmixing implementation or automatic purity cutoff.
- Plan: Use seven direct fractional HLS bands, explicit 5x5/sigma1 Gaussian weights, valid-support counts and undefined cases; provide center-inclusive and leave-center-out residuals plus within-reference-patch/same-granule comparisons. Extend report cards, metric summaries and sortable HTML; verify synthetic contracts and independently recompute actual metrics, render/check the new PDF and package reproducible outputs.
- Delivered: New version-2 output directory, 187-column/1,241-row ledger with sortable HTML, all2,482 linked images and a336-page PDF. Center-inclusive and leave-center-out Gaussian RMSD, printed root-sum form, local LOO angle/signed brightness, valid-neighbor/weight/status fields, peer LOO angle/RMSD and patch AvgPI cosine/reference vectors. All1,241local scores and1,236patch comparisons assessed; five singleton groups missing. No membership, spectra, original PPI/QA/cover or review decisions changed; original reports preserved.
- Verification:91 focused tests (90 initial plus one added HTML parameter case), Ruff/docs links/API/transparency checks pass. Independent raw-raster arithmetic reproduced all new metrics and separate PPI oracle reproduced all4,955background counts. All336pages rendered/contact-reviewed, guide and four-card page inspected at full resolution; HTML sorting/filtering/187modal fields/two450px images pass with zero console errors. Verified consistency checkpoints reused on restart; original human-review file byte-identical. ZIP2,499members passes CRC/integrity. Reproduction command and scientific limitations documented in landsat-pilot; compact delivery evidence under `provenance/landsat-pure-pixels/2026-12-03/local-consistency-v2/`.
- Limits/next: No execution blocker. These are spectral agreement diagnostics on frozen proposals, not biological purity scores or a full SLIC/FCM/LGGS replication; no thresholds or culling added. Next: human inspection and recorded decisions, then a separately versioned reviewed dataset.

### Full HLS cohort rerun, pixel ledger and inspection report (2026-12-03)

- Status: Completed full execution, deliverables and verification; Owner: Codex; Started/verified: 2026-12-03; user-directed.
- Scope: Reconstruct the archived full 1,241-cell cohort from frozen original interpretations/geometries/structural grids, run deterministic cover/date/QA/seven-band screens and final PPI, and deliver a complete per-pixel ledger with location/size/CRS/composition/test/review/PPI/source/image links plus a newly rendered PDF covering every cohort cell. Preserve original evidence and use no new AI visual selections or invented human decisions.
- Plan: Inventory verified archived inputs and existing image/report utilities, stage bounded actual HLS windows where raw rasters are missing, export a portable explicit manifest, run the shared pipeline and compare membership/values with the original. Reuse existing atlas images/layout logic, add complete numeric/PPI evidence and file links, regression/contract tests, render/inspect report and record hashes/reproducible command.
- Delivered: Original 1,241 cells /61 contexts /9 original selected HLS granules reproduced without new AI visual selection. Verified all163 archived source identities; staged72 bounded native-grid HLS snapshots with original fill outside copied windows. Shared cover/date/QA/seven-band/PPI pipeline run and verified on restart. All seven bands match the original exactly; maximum nominal/source fraction residuals6.7e-16/5.6e-16. Four exported polygon topologies normalized with area changes below1.4e-10m2, original files preserved and all retained fractions checked.
- Outputs: `output/landsat_full_cohort_pixel_table_20261203.zip` contains searchable/filterable HTML, complete150-column CSV,1,241dated aerial images and1,241cover/structural masks, pending human-decision CSV and supporting audits; `output/pdf/landsat_full_cohort_ppi_inspection_20261203.pdf` has335pages and every cell's images/stats. Table records centres/bounds/size/area/EPSG/WKT, composition basis/fractions, source/date/QA/seven-band values,120m and3/5m sensitivities, PPI and review status. Full-stat modal and image links browser-tested; working review file never overwritten.
- PPI/evidence: All1,241assessed against4,955granule-specific contextual background observations,10,000projections/population;136candidate counts nonzero. No purity cutoff or relabeling. Original362source-support and1,013/974shift3/5passes reproduced. Separate vectorized oracle resampled staged bands and independently reproduced every background PPI count. Every image/hash, composition partition, coordinate/area and PDF membership checked.
- Verification:77focused regression/contract tests pass; Ruff/docs links/API and AI-transparency checks pass. All335final PDF pages rendered/contact-reviewed with representative full-resolution checks; no layout defects. HTML1,241rows/150modal fields, filter and two-image loading pass; zero console errors. ZIP2,495members passes CRC/integrity. Full end-to-end rerun verifies/reuses cached sources and completed screening. Compact hashes, independent verification, convergence/population evidence and README under `provenance/landsat-pure-pixels/2026-12-03/full-cohort-rerun/`; complete inputs/checkpoints/images under the named output/archive directories.
- Limits/next: No implementation or execution blocker. This reruns the frozen retained cohort, not the earlier full candidate-date discovery search. Structural fractions are old-lidar occupancy proxies; mapped labels and all human reviews remain provisional/pending, and no biological purity certificate or new classification/separability claim is made. Next: team inspects every selection and returns recorded decisions, then freezes a newly reviewed dataset version. Earlier source products/atlases, NEON/drone workflows, scientific coefficients and unrelated working-tree edits preserved; no commit or publication.

### Final HLS pixel purity index diagnostic (2026-12-03)

- Status: Completed implementation and offline verification; Owner: Codex; Started/verified: 2026-12-03; user-directed.
- Scope: Add reproducible random-projection PPI after reference/QA selection and human review, retaining all earlier decisions. Use an explicitly documented per-granule QA-valid contextual background including cells rejected for mapped cover; report raw B1–B7 NBAR spectral extremeness, not biological purity certification.
- Plan: Inspect existing spectral dependency and authoritative PPI definition, implement seeded bounded-memory projections with explicit units/threshold/tie/degeneracy rules and convergence diagnostics; wire scores and provenance into final outputs with restart verification, tests and nearest docs. No default PPI acceptance cutoff or silent re-selection.
- Delivered: Final seeded PPI stage in the local HLS reference runner, default 10,000 projections/seed0/absolute threshold0, direct mean-centered B1–B7 fractional NBAR without MNF/whitening/standardization/clipping. Per-granule unique contextual background includes QA/date-valid cells rejected for cover, excludes missing bands, and ignores labels/review decisions. Unit Gaussian directions, inclusive ties/union counting, explicit degenerate statuses, bounded row/direction projection batches, progress/convergence records and verified per-granule PPI checkpoints. Candidate/background/summary/convergence CSVs and recorded policy; scores appended to all reference cohorts without selection/review changes. CLI exposes iteration/seed/threshold options and identities include settings/code. Nearest doc and API/transparency artifacts updated.
- Verification: 63 focused tests pass across PPI, local reference runner and historical HLS rebuild/power/method comparisons. Tests cover exact synthetic mixtures/endpoints, inclusive ties and absolute thresholds, independent full-matrix oracle, batch/permutation determinism, local RNG isolation, degenerate/invalid inputs, cover-rejected finite backgrounds, deduplication, per-granule/year separation, setting-change rejection, output repair, interrupted checkpoint reuse and corrupt checkpoint regeneration. Ruff/docs links/diff whitespace checks pass. Actual module CLI ran 10,000 projections on invented local TIFFs (49 contextual background cells/9 retained candidates), then completed output hash/reuse checks. No production observations are encoded as constants.
- Follow-up: Full empirical cohort execution and independent PPI verification completed in the full-cohort rerun item above. The initial implementation-only limits below describe the earlier checkpoint.
- Limits/next: PPI supplies contextual spectral-extremeness evidence, not independent thematic/material purity certification; no cutoff or statistical independence/ENVI/MNF equivalence claim. No original 1,241-cell PPI analysis or new human approvals claimed. Next: assemble the complete original input manifest, run this final stage on actual observations, inspect population/convergence/outlier evidence and obtain real human review before freezing a new dataset. Historical cohorts, scientific coefficients and NEON/drone workflows unchanged.

### Human validation of AI reference proposals (2026-12-03)

- Status: Completed implementation and offline verification; Owner: Codex; Started/verified: 2026-12-03; user-directed clarification.
- Scope: Retain AI-assisted descriptions and add explicit human validation of selected full footprints. User chose this over replacing visual interpretation with WorldCover/GAP hypotheses. No biological relabeling, automatic human decisions or new scientific thresholds.
- Plan: Generate a per-cell review template bound to exact reference inputs/footprints; consume explicit accept/reject/revise/pending decisions with reviewer/date/notes; retain original descriptions and all proposals; export a separate human-accepted cohort and audit. Protect restart/input identity and test stale/duplicate/partial reviews and changed geometry.
- Delivered: Per-selected-cell blank review template retaining original AI interpretation, category, source/date, full projected footprint and cover/support fractions; content-bound proposal hashes; accept/reject/revise/pending decisions with named reviewer/date and explanatory rejection/revision notes; independent human-accepted output plus complete human-review audit. No review means zero human-accepted cells. Decisions never relabel references or set `pft_purity_verified`; changed evidence/stale/duplicate records fail. CLI `--review-template` never overwrites reviewer work, and `--review-decisions` participates in restart identity. Docs describe the two-stage human process and original-description field.
- Verification: 39 targeted new/historical HLS tests pass, including explicit acceptance, partial/pending decisions, source geometry and description changes, duplicate/stale reviews, preservation of reviewer files and review-amendment restart rejection. Ruff/docs links pass; generated API/transparency artifacts refreshed. Tests use invented reviewer identities only, with no real human approvals generated.
- Remaining/next: Actual independent human review remains pending; next recommended task is supply the full historical input manifest/original descriptions, have the team validate selections using dated imagery and existing atlas, then freeze a newly reviewed cohort. No existing 1,241-cell selection was promoted. The earlier automatic upstream map-derived mode is superseded by the user's clarification, not an unfinished required implementation. No automatic NAIP biological labeling or acquisition/preparation consolidation claimed.

### Agent-free HLS reference screening (2026-12-03)

- Status: Completed implementation and offline verification; Owner: Codex; Started/verified: 2026-12-03; user-directed.
- Scope: Formalize reference screening as a code-only, local-input workflow with an explicit frozen-input manifest, bounded raster reads, provenance, restart checks and regression coverage. Preserve nominal 95% cover, HLS QA/date/scaling and separate source-support sensitivity; no automatic biological labeling or claim of independent purity validation.
- Plan: Reuse existing numerical helpers, add a documented command and synthetic end-to-end fixture, verify input-change/corruption handling. Existing historical scripts and scientific cohorts remain available.
- Delivered: `python -m spectralbridge.hls_references --manifest inputs.json --output OUTPUT`; explicit projected cover geometries or original south-up structural arrays, local B1–B7/Fmask granules, supplied frozen patch IDs, shared historical numerical helpers, complete date/QA/cover rejection and finite-band audits, separate nominal/source-support tables, content-bound run manifest and per-granule QA checkpoints. Historical script helper-code hashes now participate in cache/provenance identities. Nearest Landsat doc documents schema, source conventions, command, outputs and limitations; API/transparency artifacts regenerated.
- Verification: 30 targeted tests pass across new runner, historical rebuild, power expansion and method comparison; additional historical-helper verification passes after cache-identity wiring. Ruff and docs links pass. Actual module CLI executed against synthetic local TIFFs (9 nominal passes) and repeated command reuses verified outputs. Tests protect input-change rejection, corrupt-output deterministic repair, interrupted checkpoint reuse, conflicting labels, missing bands, structural input, date/cloud/aerosol/fill exclusions and grid mismatch.
- Limits/next: No implementation blocker. No original aerial/lidar archive redistribution, new interpretation, network retrieval, independent biological validation, or real 1,241-cell rebuild claimed. Next recommended task: assemble and validate an archival manifest/bundle containing all historical frozen reference inputs, original candidate granules and patch IDs (including rejected contexts), then compare this local-input runner against the archived cohort before advertising exact-study reproduction. Existing unrelated drone work preserved.

### MRS2 matched null/unmasked and 10-percent pair, 10K translations (2026-11-30)

- Status: Completed processing and both verified uploads; Owner: Codex; user-directed.
- Scope: Preserve the prior immutable delivery, create explicitly labelled unmasked_null and masked10 null counterparts from the same original-alpha source and identical geometry/registry, explicitly use translated fraction×10000, verify actual arithmetic and metadata, and upload/read back both. Preserve scientific gates and native source decoder.
- Plan: Remove hardcoded 1K assumptions from delivery verification/text; cover 10K execution in regression; run both full products with the fixed existing 10-percent visible-brightness policy (not a deletion percentile), publish with provenance and receipts. USGS Collection2 native DN uses scale0.0000275/offset-0.2; 10K is the requested normalized output convention.


- Outcome: Both original-alpha runs completed with all10 BRDF fits VALID, no brightness correction and target ENVI fraction×10000/headerdecoder0.0001. Native decoded reflectance is unchanged; Parquet remains physical fractions. Unmasked has3,900,778rows per table; fixed10% masked has3,093,847. Camera-contributor caution retained, no scientific threshold relaxation.
- Verification: Independent per-pixel translation arithmetic and source identities verified for both; unmasked comparison checks39,007,780finite band values against10× earlier1K outputs, unchanged native bytes/grid/masks. Focused28test suite passes plus4 targeted publication/notebook checks including two new label cases; Ruff, notebook compilation, docs links and AI transparency checks pass.
- Delivery: Correctly labelled `mrs2_micasense_landsat_unmasked_null_10k_20261130_v1...` and `mrs2_micasense_landsat_masked10_null_10k_20261130_v1...` collections under the established spectralbridge_processed namespace. Full SHA256 readback and completion-marker verification recorded separately. Earlier1K immutable collection preserved. Evidence/receipt index: provenance/drone-calibration-translation/2026-11-30/mrs2-matched-null-10k/.
- Next: Use the paired notebook on the Linux VM; audit remaining archive source footprints and Ruby conditioning before claiming general readiness. Real brightness coefficients remain separate. Do not apply a10K decoder to native source-specific storage or physical-fraction Parquet.

### Diagnose MRS2 BRDF failure beyond masking (2026-11-30)

- Status: Completed investigation and verified delivery; Owner: Codex; verified: 2026-11-30; user-directed.
- Scope: Trace the actual failed model, source/angle/topographic/response alignment, numerical conditioning and uncertainty calculations; reproduce independently and distinguish software defects from inappropriate scene/geometry assumptions. Preserve source arrays, scientific defaults and all failed mask trials; no unsupported product upload.
- Plan: Audit validation math and fitted/application domains; independently refit representative/all pixels with raw vs topographic response, test spatial confounding and kernel/geometry sensitivity, generate compact figures/evidence, fix any demonstrated code defect with regression tests.
- Finding: Independent least squares reproduces the failure. Transparent fill, rather than singular kernels or the road, contaminated response and application domains. Identical geometry/estimator with original declared alpha yields zero unresolved blue/red predictions; all ten production bands pass. Clean blue/red R² remains ~0.011/~0.008, so numerical success is not evidence of physical efficacy. See the completed delivery item and diagnosis report below.


### MRS2 no-brightness calibration delivery (2026-11-30)

- Status: Completed investigation and verified delivery; Owner: Codex; verified: 2026-11-30; user-directed.
- Scope: Locate exact MRS2 source/camera/original mosaic, process with no brightness calibration through translations, preserve decoding/geometry/scientific QA, upload alongside previous calibration products with full remote checksum readback and explicit no-brightness provenance. User explicitly authorized upload.
- Outcome: Legacy trials at unmasked, 10, 11, 12, 15, 20, 30, 40, 50, 60 and 80 percent all failed; preserved. Original declared alpha was lost in the derivative, admitting transparent bright fill. Masking that original footprint before interpolation resolves all ten BRDF fits, with the road retained and no dark-pixel mask or brightness correction. Full native/OLI/OLI2 processing, three Parquets (3,900,778 rows each), QA and independent verification of 39,007,780 translated band values completed.
- Delivery: All 45 objects uploaded and SHA256-readback verified at `i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/mrs2_no_brightness_20261130_calibration_baseline_018b7a23750a5420`; completion marker written last and verified. Receipt, diagnosis, source-bound contract and full provenance: provenance/drone-calibration-translation/2026-11-30/mrs2-no-brightness/.
- Verification: 83 focused tests pass; scientific thresholds unchanged. Regression coverage protects declared-alpha interpretation, masking before interpolation, real opaque bright pixels, restart and explicit no-brightness execution. VM production notebook includes the portable original-source recipe.
- Limits/next: Camera assignment remains a declared scenario with unknown actual mosaic contributors. Weak scene-wide angular explanatory power is not physical BRDF validation. Audit original footprints and geometry across the remaining archive; do not infer archive-wide readiness from this success.


### Random additional drone flights and general test configuration (2026-11-30)

- Status: Completed two-flight experiment with one scientific blocker; Owner: Codex; Started: 2026-11-30; user-directed.
- Scope: Draw two uniformly random previously untested packages, record seed/pool/selection before outcomes, stage original and derivative sources, derive per-flight settings through the same source-lineage helper, run full producer and independent/restart checks. Remove original-four/count assumptions from orchestration, verification and VM test notebook; preserve source/QA guards and distinguish sample success from archive-wide guarantees.
- Outcome: Seed 4584447720193785905 selected Sisters Ranger6 (2024) and Ruby (2023) from 39 untested packages before outcomes. Sisters6 completed and independently verified. Ruby remains blocked by actual BRDF conditioning (~3058 versus existing precision limit ~2896); no reroll or guard relaxation. Generic runner/verifier/notebook now accept explicit cohort sizes, tested at 2/6/43. Evidence: provenance/drone-identity-integration/2026-11-30/random-two/.
- Next: Investigate Ruby source footprint/geometry independently and bind remaining archive inputs. The sampled results do not establish that every drone input passes.


### Wire and execute four real drone integration flights (2026-11-30)

- Status: Completed; Owner: Codex; Started/verified: 2026-11-30; user-directed.
- Scope: Complete actual per-flight settings from established source/geometry policies, make the VM notebook reproducible, attempt all four real correction/translation/extraction/QA chains with identity brightness, preserve restart/source/QA contracts and resolve software errors.
- Delivered: Four source-SHA-bound settings, automatic portable identity contract binding and a ready-to-run VM notebook with the audited fractional registry and full extraction. Retrieved original vendor mosaics, measured per-band min/max normalization and recorded original/derivative identities and complete residual quantiles. SPR1 all10bands and MTST first2 need nonzero inverse offsets before the established DN/32768 interpretation. Nearest-camera, same-package-height/zero-added-offset scenario and UTC are explicit; no upstream repair or universal source approval.
- Actual execution: All4 real flights completed locally using actual CyVerse inputs through the public VM producer: camera geometry, identity brightness, topo, BRDF, OLI/OLI2 translations,12full Parquets and required PNG/JSON QA. Zero blocked/failed stages. Native/table rows per flight: SPR1=1978781, Kremmling2=1196476, MTST13=1196516, Sisters14=1194253. No remote writes.
- Verification: All55,660,260finite translated band values independently match native affine decoding+registry arithmetic within float32 tolerance, with matching NoData masks/grids and unchanged staged source hashes. Repeated all4 runs preserve corrected/translated image SHA256 and modification times; reuse flags true. All52 focused intake/settings/VM/producer/readiness/encoding/catalog tests pass; Ruff, generated API/AI and docs links pass.
- Evidence: provenance/drone-identity-integration/2026-11-30/EXECUTION_REPORT.md, execution_summary.json, source-lineage/, four_flight_test_settings.json and compact execution JSON. Actual large outputs remain in /private/tmp/spectralbridge-four-flight-execution-20261130; not an archive.
- Limits/next: QA caution retains unknown mosaic contributors and operational height interpretation; renderer extreme-delta exclusions (4030/25/7/66) remain visible. Source862nm labels retained with recorded wavelength mapping. These are test-only placeholders, not independent empirical calibration. Transfer/install matching checkout on Linux VM and run notebook there; bind remaining39flight source settings and eventual measured brightness records before full campaign. No claim of Linux VM execution or real verified upload.


### Recover established drone settings and first-use documentation (2026-11-30)

- Status: Completed implementation/documentation reconciliation and verification; Owner: Codex; Started/verified: 2026-11-30; user-directed.
- Scope: Trace earlier source-decoding, camera/height and acquisition-clock decisions; reconnect established reusable policies/evidence to current notebook and validation. Distinguish missing configuration wiring from unresolved science, preserve source-specific limits and experimental status.
- Findings/fixes: Earlier prompt decisions establish UTC and verified Ruby/Goldhill encoding conventions; public typed resolver and acknowledged camera scenarios already exist. Corrected the VM template timezone None→UTC (settings-v2 output preserves previous templates), staging now invokes the source resolver, and intake accepts existing execution JSON/embedded affine records plus camera CRS overrides. Removed unconditional geometry/clock blocker. Missing source/policy associations are needs_configuration, failed checks remain blocked, intake_ready never claims pipeline completion.
- Documentation: First-use settings table/links in drone-processing, current entry point and historically scoped findings in drone-production/validation; both VM notebooks updated. Reconciliation and corrected four-flight intake evidence are in provenance/drone-identity-integration/2026-11-30/. Historical experimental statuses/source identity/wavelength limits preserved.
- Verification: All54 targeted intake/VM/readiness/catalog/encoding/solar tests pass; Ruff/docs links/generated AI/API checks pass. Tests cover reuse of declarations and embedded records, UTC template/default and source hash rejection. Real intake rerun passes file/grid/camera checks with no data blockers, reports two unfilled source/geometry associations per selected legacy flight and UTC established.
- Follow-up: Source associations were subsequently bound and four real full-chain tests completed; see the completed execution item above. Historical evidence/experimental status distinctions remain intact.


### Identity-brightness four-flight integration cohort (2026-11-30)

- Status: Completed four real full-chain tests locally with source-bound identity settings and verified restart; see execution item above. Earlier incomplete intake observations below are retained as history. Owner: Codex; Started/verified: 2026-11-30; user-directed.
- Scope: Select real site/year coverage from the manifest, explicitly tag identity stand-in brightness gains1/offsets0 as software testing, stage source/camera inputs, attempt full processing/translation/extraction/QA, verify restart and report software errors separately from unsupported scientific inputs. Preserve all production defaults and original/production outputs.
- Cohort: User selected four flights, one per available region/year: SPR1 (Southern Rockies2023), kremmling_2 (Southern Rockies2024), mtst_13 (Northern Rockies2024), sistersRanger_14 (Cascades2024).
- Delivered: User-selected four-flight VM notebook examples/drone_cyverse_identity_test.ipynb; exact cohort/audit helper, source-SHA/wavelength-bound gain1/offset0 JSONs and full real intake evidence under provenance/drone-identity-integration/2026-11-30/. Separate integration_test scope preserves test purpose, cannot satisfy production pilot, rejects test records in pilot/campaign and cannot publish a verified campaign. Sources unchanged; no remote writes.
- Real intake: Downloaded four complete bundles using checksum verification. All four retained TIFF/H5 arrays exactly equal, strict slope/aspect grids pass, DEM candidate grids match, camera CRS/count/rotations parse. All four H5 encodings UNRECOGNIZED; retained last wavelength862nm. No physical scale inferred from filenames/ranges and no missing camera/clock evidence invented. No real corrections/translation/Parquet/final-QA completion claimed.
- Verification: Controlled full-chain identity-brightness regression passes topo/BRDF, both translations, full Parquet, physical arithmetic, naming/QA and restart. All44 focused tests pass; Ruff, docs links, diff whitespace and regenerated AI transparency checks pass. Existing deprecation warnings remain.
- Follow-up outcome: Established conversions/policies are now bound to the four exact input identities and all4 real runs completed. UTC and source/geometry lineage are retained. Next is the matching Linux VM deployment and later measured coefficients, not repeating this intake research.

### Confirm live CyVerse drone source and camera locations (2026-11-30)

- Status: Completed; Owner: Codex; verified 2026-11-30; user-directed. Read-only Data Store metadata access; no imagery/camera-content downloads or remote changes.
- Live evidence: Authenticated GoCommands v0.12.5 using the existing iRODS session; listed90package collections (43original,43derivative,4top-level AOP), four year roots/output root and separately noted ancillary collections. All17summer2023 and26summer2024 packages contain one nonempty camera CSV in `output/summer-{year}/<ExportPackage>/`. All43corresponding `output/summer-{year}-10cm-10k/<ExportPackage>/` folders contain H5, aligned orthomosaic, slope, aspect and DEM. All43 package identities match the bundled valid manifest entries. Default notebook raster/camera/output roots are correct.
- Delivered: Full exact-file path/size map, raw listing snapshots, manifest associations, client/source verification hashes and concise scope report at provenance/drone-datastore-locations/2026-11-30/. Reproducible offline builder scripts/build_drone_location_catalog.py. Production notebook now reads that dated catalog and writes a dated contract template with exact camera filename and source paths, preserving any reviewed contracts. Both notebooks and nearest drone guide show the verified mapping/limitations.
- Caveats: One filename-date discrepancy: CW1 folder08-08-23 versus camera08-16-23; association/clock not validated. Original CW1 folder lacks the orthomosaic but its derivative has it. Other camera naming differences are formatting only. Four root-level AOP duplicates are not notebook input roots. Additional Table Mountain is under other-10cm-10k and outside default year mapping; no top-level camera file there, nested input not inspected. Located DEMs are not approved physical-height surfaces. Notebook's tracked polygon input remains Niwot AOP; separate Data Store UAS polygon candidates under analysis_ready_polygons require deliberate whole-campaign coverage review rather than a silent dataset swap.
- Verification:23targeted synthetic path-map/notebook/readiness/example checks pass, Ruff passes; catalog rebuilds exactly from saved listings, hashes checked, source/API/transparency/docs links verified. No raster byte integrity, per-pixel grids/units, camera content/CRS/vertical/contributor validity or field calibration approval is claimed from listing metadata.
- Next: Use the dated notebook location template; resolve CW1 association and deliberately choose the UAS polygon/surface inputs before a whole-campaign VM pilot. Recheck live metadata on deployment; coefficients and scientific input reviews remain separate requirements.

### Dependency security alerts (2026-11-30)

- Status: Available compatible fixes completed locally; Python-version blockers remain. Owner: Codex; Started/verified: 2026-11-30; user-directed. Changes are uncommitted and unpushed.
- Scope/outcome: Updated 20 existing locked packages, including aiohttp 3.14.3→3.14.5 and required yarl, affected notebook/network/image/file-locking dependencies, aligned OpenTelemetry packages and virtualenv discovery. Lock regeneration also includes already-declared analytics/quantile extras missing from the previous lock. Package declarations, supported Python baseline and scientific code are unchanged.
- Maintenance: Added weekly uv/GitHub Actions Dependabot configuration with separate security and routine minor/patch groups. Major upgrades remain separately reviewable. CI path filters now include uv.lock. Added security regression checks across Linux/macOS/Windows branches for Python3.11.5/3.12 and documented audit/maintenance procedures.
- Audit evidence: Queried PyPI advisory metadata for all275locked registry variants (257package names), excluding withdrawn advisories; dated lock hash/results in provenance/dependency-security/2026-11-30.json. The first current-platform pip-audit after aiohttp remediation found106advisory entries across13packages; these are advisory records, not necessarily unique CVEs or GitHub alert counts. Final all-variant audit retains vulnerable filelock4.1.0, Pillow12.3.0, soupsieve2.10 and tornado6.5.10 only on older Python branches. Fixed releases require Python>=3.11, or >=3.11.5 for soupsieve4.x.
- Verification: Targeted public API, installed-artifact, release, dependency, drone, polygon and QA tests pass under Python3.12 using the patched packages in a temporary overlay. Final security regression checks pass separately. uv lock --check --offline, release metadata v2.3.0rc1, Ruff, docs links, Dependabot YAML parsing and regenerated transparency checks pass. Existing deprecation/NaN fixture warnings remain. Prompt's trailing space is retained verbatim intentionally. Existing OneDrive venv metadata timed out during installation; patched packages and their dependencies were installed in /tmp instead and import versions verified.
- Remaining/blockers: Full Python3.10/3.11/3.12 and platform CI matrix has not run; no authenticated GitHub alert inventory or remote settings changes were available. Python3.10 retains four vulnerable packages, and Python3.11<3.11.5 retains soupsieve. No assertion that all Dependabot alerts are resolved. Repository security-update settings must be enabled for automatic security PRs.
- Next recommended task: Review/commit/push this change, confirm CI and GitHub rescanning/security-update settings, then decide explicitly whether to raise the supported Python minimum or wait for compatible upstream backports. Do not suppress the remaining alerts or silently remove Python3.10 support.


### CyVerse full-drone readiness and VM notebook (2026-11-20)

- Status: Initial readiness audit completed; executable integration subsequently completed below. Field activation still requires reviewed inputs and a VM pilot. Owner: Codex; Started/verified: 2026-11-20; user-directed.
- Scope: Audited datastore intake/camera geometry/per-band brightness calibration/correction/translation/QA/naming/upload. User confirmed incoming JSON is per-band drone reflectance gain/offset, separate from the translation registry.
- Initial findings before implementation: Historical cloud notebook downloads no camera CSVs and uses scalar H5 views; public producer has no camera-table integration; brightness flag is recorded as requested/not applied. Recent camera/shade work uses isolated experimental adapters; delivery naming/scaling and physically audited registry are not automatically selected by campaign orchestration. Complete 2024/all-flight camera coverage has not been established. Transfer/checksum helpers exist but do not establish an approved full-campaign scientific completion.
- Delivered: examples/drone_cyverse_readiness.ipynb runs in a VM, locates the checkout from root/examples, inventories the manifest population, stages only small camera tables from explicit original-year package collections, validates camera/CRS provenance, composes source-bound/wavelength-bound reviewed per-band calibration and writes per-flight audit/readiness JSON. scripts/drone_vm_readiness.py provides tested affine composition, double-calibration rejection, exact camera association, atomic validation and hash-based restart. BLOCKED is explicit until actual production integration exists; no raster/download/run/upload escape hatch. Historical notebook cells preserved exactly; appended pointer and nearest drone guide updated.
- Verification: 73 focused tests pass across source encoding, translation, example/notebook contracts, cloud helpers and new readiness checks; Ruff passes. Both notebooks' code cells compile; historical cells match HEAD exactly; generated AI/API and documentation links checked. nbformat is not installed, so its optional schema validator was not run. Verbatim prompt log retains the user's trailing space intentionally. No live Data Store inventory, production processing, remote writes or VM execution performed.
- Next recommended task: Implement and review the full camera-aware VM execution integration below; do not launch the historical notebook by removing its blocking gate.

### Full camera-aware CyVerse execution integration

- Priority: User-directed; Status: Software implementation completed and locally verified 2026-11-20; Owner: Codex. Actual field activation awaits provider coefficients, reviewed per-flight input contracts and a VM pilot. No real production/archive transfer was launched.
- Delivered: examples/drone_cyverse_production.ipynb is the executable VM notebook (inventory → pilot source staging → camera/calibration contract → pilot → complete manifest → verified upload). scripts/drone_vm_campaign.py reuses existing source/transfer/producer APIs, stages one flight at a time, preserves source values, validates actual source hashes/wavelengths and retains provider versus execution calibration lineage. Matching source checkout is required; all run/upload switches start False. Original root notebook cells remain byte-equivalent as JSON cell objects, with only an appended current-workflow link.
- Producer: Additive brightness_calibration, camera_geometry, processing_mask and translation target/naming/storage options. Per-band calibration composes with source decoding exactly once on derived H5 metadata; original sources remain unchanged. Explicit camera policy supports reviewed original-row index rasters or acknowledged nearest-camera scenarios (UNKNOWN contributors/caution). Surface/grid/height/CRS/zenith constraints and mask codes/provenance are enforced. Geometry and masks persist by bounded rows. New-mode correction applies fixed whole-footprint models in strips and avoids a second full reflectance read for metadata. Changed inputs invalidate working/export/correction/translation stages, while prior model fits survive in signature-specific folders. Existing scientific estimators/reference/acceptance gates, legacy defaults and NEON behavior are preserved.
- Transfer and closeout: Original-year camera tables and explicitly associated auxiliary rasters are staged with hash/identity receipts; recognized TIFF/H5 sidecars are preserved. Exact retained TIFF/H5 numbers and declared alpha/GDAL validity are retained (independent finite-valued per-band masks unsupported by a single unchanged-value TIFF are explicitly blocked). Transfers and per-band fitting expose progress; hashing logs GiB progress. Full runs require a current successful one-flight pilot, checked against provider contents, contracts, registry, delivery and implementation hashes. Uploads exclude raw staging, verify every payload by full remote SHA256 readback using one persistent-disk temporary object, then publish/read back a completion receipt. Changed payloads get distinct remote namespaces; incomplete/corrupt readbacks cannot produce a completion receipt.
- CI repair: Run44796101668 at99d3c9f2 failed only the same 5cm→10cm nearest-alpha fixture assertion on Python3.10/3.11/3.12; lite and targeted slices passed. Corrected the fixture to make the whole first target footprint transparent rather than assuming a single invalid fine pixel controls nearest sampling. Processing/resampling policy and archived evidence were not changed.
- Verification: Full Python3.12 ordinary unit selection with two workers passes (exit0), reported branch coverage68.13% against45% minimum. Final41focused contracts pass across producer integration, VM orchestration, readiness, source preparation, Linux-CI fixture and notebook entry points; subsequent6VM checks pass after stronger implementation fingerprints. Real synthetic source→H5→calibration→topo/BRDF→OLI/OLI2→Parquet→QA verifies known translated pixel arithmetic, masks, names,×1000 storage, restart reuse and changed-calibration refitting. A byte-store service substitute exercises the real VM producer pipeline, unchanged-input no-redownload/reuse and immutable changed-calibration output roots. Upload tests verify SHA readback and receipt ordering/corruption rejection. Ruff, strictMkDocs, links,424APIchecks, generated AI/API checks pass; source/new notebook cells also compile under Python3.10. Generated API covers111files. Optional nbformat validator is unavailable; notebook JSON/code/output contracts are tested directly.
- Remaining activation requirements: Incoming reviewed per-band coefficients and exact gain/offset units, verified source decoding/identities, per-flight surface/height/clock/CRS/assignment evidence and complete all-year camera coverage. No scientific thresholds/geometry approval or field coefficients are invented. Actual Linux VM execution, CyVerse readback and new GitHub matrix confirmation remain pending deployment/push and real inputs.
- Next recommended task: Commit/push the matching source and notebooks, confirm the GitHub matrix, install that checkout in the VM, complete the pilot contract when coefficients arrive, inspect its actual QA, then run the complete manifest and verified upload. Recompute a pilot when its inputs or implementation change.

### Repair failing GitHub Actions (2026-11-20)

- Status: Completed locally; Owner: Codex; Started/verified: 2026-11-20. Changes are uncommitted; GitHub confirmation remains after push.
- Scope/evidence: User-directed cleanup of CI run44784879013 (collection failed on missing analytics/Landsat dependencies) and QA run44784878838 (synthetic headers lacked authoritative radiometry).
- Changes: CI lite/unit install analytics/Landsat extras. Synthetic QA workflow/test, production-readiness, polygon and validation-campaign fixtures declare radiometry. The campaign fits/applies a validated isotropic BRDF model over diverse geometry instead of injecting historical coefficients; ten angle/scaling controls cover fractional and scaled units. Geometry regression imports restore the caller's generic common module and path state, eliminating cross-archive test pollution. Polygon mocks target the actually imported compatibility module. README's PyPI-incompatible relative link corrected. API/transparency records, test instructions and prompt log refreshed. Scientific package defaults, archived evidence and sealed manifests are unchanged.
- Verification: Full Python3.12 unit selection with two workers passes (exit0), 68.14% branch coverage against45% minimum. Exact shade-refit → geometry → sealed fraction-grid → preservation sequence passes18tests in one serial process. Ruff passes; lite4tests pass; all8QA tests including perceptual hash pass; workflow fixture produces PNG/JSON; campaign regression checks pass including10BRDF variants. StrictMkDocs, source/generated checks, rendered internal links (zero errors),417APIchecks and release metadata v2.3.0rc1 pass.
- Environment: Local installed distribution metadata was stale at2.3.0rc2; reinstalled editable checkout as2.3.0rc1 without changing repository versions. Installed imagehash to exercise the same QA check as Actions. GitHub's Linux Python3.10/3.11/3.12 matrix has not yet run against these local changes. Existing deprecation warnings and an experimental-adapter coverage source warning remain nonfatal.
- Blockers: None for local repair. Remote Actions results require committing/pushing the changes.
- Next recommended task: Review/commit/push this verified CI repair and confirm new CI, QA and documentation runs; historical failed runs remain part of Actions history.

### Documentation and website: HLS pure pixels and current drone evidence (2026-11-20)

- Status: Completed and published; Owner: Codex. Live https://earthlab.github.io/spectralbridge/validation/landsat-pilot/ and /validation/drone-findings/ plus workflow, methods, synthesis, homepage and README. Explains HLS L30v2 NBAR versus historicalC2pilot; seven bands/storage/grid;95% nominal cover,120m support,per-axis shifts,date/Fmask/old-lidar/Codex-proposed-label limits;1241cells/61patches,NPC/LOPO and pooled-versus-region support. Drone update distinguishes historical zero-view failures from camera-position/10% combined10/10fit QA, narrowRuby668margin, complete native/fractional/1000scale chain, OLI/OLI2experimental/null delivery and remote readback, mask/refit comparison versus incrementalBRDF ablation. Reusable versioned website evidence snapshot and19verified assets, numericaltables, Figure4 and sixPDF/ZIPdownloads. User explicitly approved public detailed imagery/pixel-location reviewPDFs and reproductionZIP after initial automatic public-egress review rejection; source/approval recorded. Missing API docs for three already-tracked modules regenerated. OptionalGooglefont/GitHubmetadata background dependencies removed using existing system fonts/staticrepo link; browser errors remain fatal and tests assert those dependencies absent. Final source0e6038cc03cbe2b5c8663fff0fff16ce50882465; Pages run44782387216 verify/package/deploy allSUCCESS.49documentationtests,2browser smokes,strictMkDocs,generated-record/source/link/mobile checks and417APIchecks pass. Both livepages return200/newcontent; all six publicdownloads fully SHA256readback match approvedsource, recorded in provenance/website-updates/2026-11-20/live_verification.json. Docs-only publication excludes pending processing changes; localmain synchronized while preserving modified working files byte-for-byte. Next: independent reference-label review and additional matched-region/site evidence before stronger scientific claims; release/review experimental processing code separately.

### Figure 4 expanded pure-pixel HLS refresh (2026-11-20)

- Status: Completed; Owner: Codex. Both panels updated from496cells/24patches to1241HLS L30 NBAR cells/61patches, class counts165/364/288/339/85. Retained existing7band NPC/whole-patch LOPO method, not the separate BRDF-audit protocol: pooled10/10pairs supported (4/4perclass), held-patch correct11/12,11/11,14/14,13/15,9/9 (58/61,95.1%). Caption explicitly distinguishes within-region2/3supported with7untestable and provisional/old-lidar labels. Source/cohort/manifests and all sensitivity evidence refreshed (362cells/30patches,6supported,28/30correct); historical evidence retained and labelled. AOP/drone numeric inputs and plot styling/category order preserved. Existing offline spectral updater refreshes medians/IQR/counts/gaps; new hash-guarded upstream refresh utility examples/publication_figures/refresh_figure_4_hls_expansion.py. Seven standalone figurechecks, two stale-source/analysis regression tests andRuff pass; isolated offline updater/checks passed with repository/GIS imports blocked. PDF rendered/visually verified. Caption/README/dictionary/provenance and conventional output/pdf/researcher_evidence aliases refreshed. Publisherfolder publication/figure_4_plant_functional_types plus verifiedZIP/SHA256 ready; previous496cellZIP preserved as dated sibling. Next: independent team label validation and region-matched references before stronger generalization claims; no methods or references selected to force significance.

### Formal BRDF benefit and cost audit across sensors (2026-11-19–20)

- Status: Completed 2026-11-20; Owner: Codex; queued user request executed after the Landsat validation pack. Delivered nine-page output/pdf/brdf_benefit_across_aop_drone_landsat_report.pdf with reproducible evidence and README under provenance/brdf-benefit-audit/2026-11-19/. Frozen retrospective design, source/code hashes, compact paired stages, all predictions/fold memberships, conditional intervals, identity and exact-domain swaps, NPC/effect changes and three separate Holm families (10 recognition /96 arm NPC /48 separation-change tests). Same-grid HLS inverse uses pinned official NASA RTLS code, actual angle assets and target metadata:1241cells/61patches/9granules; five-band unseen-patch BA94.24→94.33% (+0.10pp), seven-band predictions identical; held-region five-class transfer unsupported from class-region confounding. AOP85706sourcepixels/122flights/3639identities/4807identity-years: archived combined BRDF+topography (not BRDF-only), held-site BA46.92→46.83% (−0.08pp), repeat-view median benefit~0 across3207identities. Real-angle R10C BRDF-only control excludes180of90020mblocks/72000pixels from fitting;10/10QA passes but weak initial within-block angularR² increases rather than decreases. Drone300matchedpolygons/3sites:10% incremental BRDF conditional on the identical topo model/mask/pixels/OLI2-like affine gives held-site BA45.60→38.18% (−7.42pp; conditional95% interval−12.70..−2.28pp; full-family identity p=.0917, domain family p=1). Loss mainly nonveg/dead recall92.3→57.7%; historical radiometry remains conditional, Ruby668nm combined pass narrow. Unmasked failed-Ruby-QA sensitivity explicitly retained, not approved. No generalizable whole-domain adjusted claim, absolute-truth validation, equivalence claim, community error rate or measured scientist-hour ROI. Eightfocused tests/Ruff pass; independent verifier recalculates recognition and Holm, checks all pairing/fold leakage,57drone source hashes/native model ancestry, all HLS inverse relations, heldout eligibility and1m source resolution. All9PDFpages rendered/reviewed; bounds, numbers, glyphs, links and provenance pass. No production products, Figure4, scientific defaults, masks, labels or source datasets changed. Next recommended work: team validates the separate pure-pixel atlas; obtain additional independent sites/reflectance references and a prespecified practical endpoint before further drone BRDF optimisation. Continue using operational HLS NBAR; archive topographic-only alternatives for controlled validation.

### Landsat pure-pixel team validation PDFs (2026-11-19)

- Status: Completed 2026-11-19; Owner: Codex. Delivered22page team review guide and126page complete atlas in output/pdf/landsat_pure_pixel_{team_review_guide,complete_atlas}.pdf. All1241cells/61patches numbered with exact centres/HLSindices, original Codex-proposed PFT rationale, dated RGB, frozen cover/old-height masks, interior/edge/rejected examples,120m support and blank human decisions. All1241nominal/source fractions recalculated to1e-8. New9position per-axis3/5m diagnostics retain1013/974cells at95%; explicitlynot geolocation confidence bounds/no membership changes. Includes4nonretained contexts and actualQA rejection (10nominalpasscells/90cell-date records/zeroeligible), source/date/QA, provisional label/oldlidar/region confounding caveats. Full reviewer CSV and readme/manifest under provenance/landsat-pure-pixels/2026-11-19/team-validation/. Tenfocused tests/Ruff pass; reviewer notes protected on rerun. All148pages rendered/contact reviewed, full-case/maxledger visual checks, PDF text bounds, hashes and allID/page references pass. Sourcecohort untouched; no new sampling or independent purity certification. Next: team validates proposals before newdatasetversion; queued BRDFbenefit audit proceeds now. Drone side investigation complete and set aside.

### PDF report: shade-mask PFT information comparison (2026-11-19)

- Status: Completed 2026-11-19; Owner: Codex; user-directed. Created output/pdf/drone_shade_mask_pft_comparison_report.pdf (4pages) with accuracy comparisons, per-PFT recalls, diagnostic figure, all10shared-pixel effects/adjusted loss p-values, sampling/statistical methods, coverage, refitting/QA/dependence limits and reproduction/source/datastore links. All numerical inputs hash-verified; independent PDF page/text-bound/numeric/checksum and2link checks pass. Poppler rendered all4pages and visual review passed after widening Sites header. Reusable ReportLab/pypdf builder examples/build_drone_mask_pft_pdf_report.py and adjacent PDF provenance JSON record source/builder hashes; Ruff clean. Original analyses/Figure4/datastore products unchanged. Next: share report and review domain-specific failures/independent-site replication.

### PFT separability and identifiability: unmasked versus10% (2026-11-19)

- Status: Completed 2026-11-19; Owner: Codex; user-directed. Frozen paired protocol evaluated300of302labelled polygons (D12/E176/H46/W40/ND26); two lack valid pixels in both arms. Exact index/grid/hash/no-overlapping-polygon checks pass. Five physical band medians, shared pixels primary and retained pixels sensitivity; OLI2 primary/OLI sensitivity, same identities/folds and training-only preprocessing.80site-blocked NPC tests,40paired effect changes,4800held-out predictions plus exact whole-site swap sensitivity. Shared-pixel BA null->10%: heldsite36.4->38.1%, heldpolygon61.5->60.5%; retained33.9->38.2% and58.8->60.0%. OLI matches. Separability within10pair Holm8->6/10, full80family5->5/10;3shared-pixel effects down/7up. No paired loss survives planned Holm (minimum polygon effect-loss adjustedp.052);3sites imply site-swap minp.125, no equivalence/general-accuracy claim. Shrub heldsite recall0% both.15focused tests/Ruff pass, full memberships/pairing/class support verified; completed-run hash reuse tested. Report, all tables, PNG/PDF and manifests at provenance/drone-calibration-translation/2026-11-19/pft-mask-comparison/; scripts examples/compare_drone_mask_pft_information.py and summarize_drone_mask_pft_information.py. Figure4 and datastore datasets unchanged. Next: review PFT/domain-specific failures and expand independent site replication; source calibration and null failed-BRDF caveats remain.

### Upload unmasked translated null batch (2026-11-19)

- Status: Completed 2026-11-19; Owner: Codex; user authorized datastore upload. Six unmasked null translated ENVI pairs and sidecars plus comparison, full QA evidence, registry and reproduction scripts uploaded to sibling gordon_goldhill_ruby_micasense_landsat_unmasked_null_20261119_v1 under shared macrosystems/field-data/output/spectralbridge_processed. All34payloadfiles/611,097,760bytes verified by full SHA-256 remote readback and server checksums; completion manifest separately uploaded/readback verified (35objects total). Experimental status and Ruby INVALID BRDF QA retained; 10% collection untouched. Reused original uploader with additive explicit report/destination/payload arguments; two null-upload contract tests pass and original22-file masked payload preflight still passes; Ruff clean. Evidence: provenance/drone-calibration-translation/2026-11-19/unmasked-null-products/datastore_upload_complete.json. New wrapper: examples/upload_unmasked_drone_translation_null.py. Native backing rasters remain local, as documented. Next: compare the translated null and10% datasets using supplied common-pixel/coverage table.

### Unmasked translated null batch (2026-11-19)

- Status: Completed local batch 2026-11-19; Owner: Codex; user explicitly authorized failed-QA null. Six separately named unmasked_null OLI/OLI2 ENVI pairs plus three native backing pairs produced at original grids; source/geometry/topographic/numerical validity retained, no brightness exclusion. Reused frozen unmasked baseline fits and same fractional registry/×1000 encoding. Ruby INVALID reference QA retained and explicit diagnostic uncertainty override recorded; normal production defaults unchanged. Full translated-pixel arithmetic/restart, 1920 independent native algebra checks, source/model hashes, GDAL metadata and unchanged 10% reference hashes pass. Comparison CSV reports common/null-only/masked-only pixels and shared-pixel mean/median/RMSE (null minus10%); differences include refitting. Ruff and focused regression checks pass. Reproduction/code/manifest/QA/README: examples/run_unmasked_drone_translation_null.py, examples/verify_unmasked_drone_translation_null.py, provenance/drone-calibration-translation/2026-11-19/unmasked-null-products/. Compact failed-QA header summary avoids GDAL long-header parsing limit; full record retained separately. Datastore upload subsequently authorized and completed; see upload item above. Next: review translated null-vs10% comparison and select downstream analysis; do not interpret finite experimental output as a passed model.

### Upload concise translated calibration products (2026-11-19)

- Status: Completed 2026-11-19; Owner: Codex; user authorized upload alongside earlier calibration files. Confirmed prior November13 collection; uploaded six concise-named ENVI pairs, six provenance JSON files, README, verification, fractional registry and runner to sibling gordon_goldhill_ruby_micasense_landsat_translations_20261119_v1 under shared macrosystems/field-data/output/spectralbridge_processed. All22payloadfiles/610,994,295bytes verified by full remote SHA-256 readback and server checksums; completion manifest separately uploaded and readback verified (23objects total). Baseline untouched, no differing remote object overwritten. Scale1000/decoder0.001, source/model/shade metadata and inherited experimental status retained; GDAL plain metadata readbacks pass. 41focused tests/Ruff pass. Reproducible upload script examples/upload_shade_masked_drone_translations.py; evidence provenance/drone-calibration-translation/2026-11-19/translated-products/datastore_upload_complete.json. Next: use these explicitly scaled products in downstream brightness work; independent physical calibration remains a separate scientific question.

### Simplify translated delivery names (2026-11-19)

- Status: Completed 2026-11-19; Owner: Codex; user-directed. Current six deliverables use {site}_20230814_micasense_translated_to_{oli,oli2}_envi with matching headers/sidecars. Scale, decoder, status, sensor/band mappings, coefficients and correction/shade/model digests embedded in ENVI; plain fields verified through GDAL, complete JSON via SpectralBridge. Legacy helper default and historical products retained. All image SHA-256 hashes unchanged; full-grid arithmetic/masks/grid/restart pass; 41 focused tests and Ruff pass. Runner, manifest and README updated. Datastore upload and remote readback completed; see the upload item above.

### User-directed translation execution (2026-11-19)

- Status: Completed local translations; Owner: Codex; Started/completed: 2026-11-19. Added explicit experimental raster opt-in with rationale, affine/BRDF validation and output scale; retained physical-unit coefficient guard and default approved-library behavior. All six full-resolution OLI/OLI2 products generated for Ruby/Gordon/Goldhill using audited fractional registry, stored fraction×1000 with decoder0.001 and inherited EXPERIMENTAL/HYPOTHETICAL_UNVERIFIED status. Every output pixel, native-band mapping, NoData/mask, grid, input hashes and restart verified. 44 focused translation/unit-bridge/shade tests pass; Ruff passes. Reusable runner: examples/run_shade_masked_drone_translations.py; report/checksums/directions: provenance/drone-calibration-translation/2026-11-19/translated-products/. Original inputs/models/default registry unchanged. Datastore upload subsequently completed with full readback/checksums; see the upload item above. Independent physical validation is still separate from numerical correctness.

### Landsat pure-pixel cohort and PFT separability (2026-11-18)

- End-to-end scale audit: Started 2026-11-19, user-directed. Verify original drone calibrated UInt16 DN/32768 convention (65K approx200%), fixed-range10K preparation, single pre-fit radiometric decode and correction round trips; distinguish requested1000 presentation from actual stored headers. Verify AOP training72header10000 scale and converted affine registry; demonstrate physical/1000-equivalent mappings without changing BRDF or inventing calibration. Completed: all30prepared bands reconstructed exactly from original UInt16+alpha with recordedbilinear/fixed10Koperation; all3 fitting caches exact. SCS+C/BRDF model and corrected-header multiplier65535/(10000*32768) and zerooffset match; existing1920sample algebra verifies scale roundtrips. Actualcorrectedstorage divisor5000.0763, not1000. All72AOPheaders10000 verified; fractionalregistry18mappings equivalent; desired1000scale usesa/10 andb unchanged. No missing/double numeric scaling found. Code/results in scale-chain-audit; physicalaccuracy/experimentalinput status retained. No sources silently rescaled. Next: use actualinputdecoders thenfractionalregistry and one explicit1000output encode when producing selected translation products.

- AOP-derived translation provenance audit: Started 2026-11-19, user-directed. Trace exact full-extraction bulk artifacts to packaged MicaSense-like->Landsat registry, verify orientation/band identities/coefficients and unit transport. Distinguish intended spectral-response translation from independent empirical radiometric calibration; investigate whether missing unit metadata reflects import loss or historical unrecorded units. Completed audit: exact18registry/candidate matches, stable reaggregation of216moments reproduces coefficients;12flightlines/NIWO,WREF,YELL/96,016,835observations. User intent confirmed: AOP MicaSense-like->AOP Landsat-like response mapping for corrected MicaSense application; AOPorigin is not rejection basis. Recovered72headers from84CyVerse locations usingexistingauthenticatedread-onlysession; duplicatesagree, trainingdims match, allsource/targetscale10000. Derivedseparate fractionalregistry leaves slopes/evidence fixed, dividesintercepts/ranges/RMSEby10000; all18equivalent and4plansloadphysicalunits. 27focusedtests/Ruff pass. New6attemptswithderivedregistryonlyrejectEXPERIMENTALinput; coefficientunitblockresolved. Reports/code/headerproof in aop-translation-audit. Originaldefaultregistry unchanged; inputphysicalprovenance separate.

- Apply conservative refits and translation attempt: Started 2026-11-19, user-directed for all3sites. Apply saved conservative SCS+C then combined BRDF using frozen shared numerical functions and original experimental calibration boundary. Write separate full-resolution experimental ENVI products and verify shade NoData, grids, finite coverage and gains; attempt existing OLI/OLI2 translation without bypassing unresolved input/registry unit guards. Preserve source arrays/models and previous runs. Application completed all3sites: separate experimental ten-band native ENVI pairs in conservative-refitted-products, source/model/mask/output hashes, full-grid/NoData/finite coverage checks. Independent SCS+C*BRDF algebra1920samples/30bands matches; source hashes unchanged. All6 existing OLI/OLI2 attempts reject experimental input; plans independently lack verified physical-unit convention. No translated raster/upload. 33focused tests/Ruff pass. Exact application/attempt/QA records and reproducible directions in conservative-refitted-products/README.md. Next: reviewed physical calibration of selected corrected inputs and exact compatible physical-unit registry; do not equate model-support pass with production/translation approval.

- Lighter shade-mask sensitivity: Started 2026-11-19, user-directed. Freeze Ruby brightness cutoffs5/7.5/9/9.5/9.75/9.9 percent of source p95; run all six native combined/raw refits with unchanged criteria/settings. Compare retention and every band margin to prior10percent. Ruby is limiting; Gordon/Goldhill baseline already passes without exclusion. If a lighter Ruby threshold passes, verify the least tested passing threshold at both other sites as a common-cutoff candidate. Completed: all six Ruby native refits fail full10band combined support (9/10 each), limiting668nm. At9.9% cutoff,18.445% source exclusion and reference margin-0.0000225; prior10% excludes18.596% and margin+0.0000322. Only2741trainingpixels restored at9.9%, stillfails. No lighter common candidate advanced to other sites. Prior unmasked Gordon/Goldhill10/10 pass permits site-specific reduction, not validated physical accuracy. Results, frozen design, counts and exact models under lighter-shade-sensitivity; eight focused tests/Ruff and checkpoint replay. No exactminimum or independentvalidation claim, rasterapplication/translation/upload unchanged. Next: retain10% forRuby amongtestedchoices; consider site-specific masks with further coverage/gain and calibration checks.

- Shade-excluded correction refit: Started 2026-11-19, explicitly user-directed. Compare unchanged baseline plus conservative/moderate/stronger pre-frozen source-brightness masks at all three sites. Reuse original full native data, cached camera kernels/solar/terrain ancillary arrays and spatial groups; refit SCS+C and raw/combined BRDF with unchanged equations/reference/QA. Reconstruct and verify baseline spatial population from persistent footprint+camera support (temporary aligned DEM was removed); require baseline fit reproduction before interpreting new variants. Completed native fits and conditional model-QA test: baseline plus3frozen masks at3sites,24BRDF models/240band fits. All baseline C/beta/eligibility/per-band statuses reproduced. Conservative combined fit supports10/10bands atall3sites, repairing Ruby old8/10; Ruby668nm lower margin+0.0000322 remains marginal. Moderate/stronger losebands: Gordon9/8 of10, Ruby8/8, Goldhill10/10. AggregateVALID withNOT_APPLICABLE is not counted fullpass. Allsource/ancillary/kernel/ref settings frozen; explicit originalRossThick/LiDenseR settings fixed direct-call default mismatch in aborted harness, no reference override. Seven focused tests/Ruff; restart/source/output hashes checked. Full experiment/report under shade-excluded-refit-v2; oldabortedbaseline retained separately. No new correction raster, translation or upload yet. Next: apply conservative refitted models in separately named experimental products and verify pixel coverage/gains; resolve physical-unit/coefficient provenance before production translation.

- Drone shade-mask review: Started 2026-11-19. User selected image-based mask previews. Produce three explicitly provisional brightness-screen candidates per calibration site using pre-correction visible bands, preserving source grids and no-data. Completed preview stage: nine full-resolution 0/1/255 GeoTIFF candidates, three site comparisons plus overview, frozen policy/source/mask hashes and exact counts saved under provenance/drone-calibration-translation/2026-11-19/shade-review/ (rasters in archive/local/drone-calibration-translation/2026-11-19/shade-mask-candidates/). Conservative/moderate/stronger exclusions: Gordon15.8/29.8/44.6%, Goldhill7.5/15.3/22.6%, Ruby18.6/32.3/48.9%. Three tests and Ruff pass; all9 grids/counts/nesting/NoData verified; overview visually checked. No shade truth inferred or correction/unit guards bypassed. Conservative masked-copy trial completed 2026-11-19: separate Gordon/Goldhill ten-band ENVI copies, full retained-value/NoData/source-hash verification and restart hash checks. Existing OLI and OLI2 entry points still reject both experimental inputs; Ruby has no accepted combined correction. No translation/upload. Exact650nm maxima17.1718->16.7149 Gordon and21.5450->21.5450 Goldhill; severe gains remain. Four focused tests/Ruff pass. Results and reproducible script in conservative-trial/README.md and examples/drone_conservative_shade_translation_trial.py. This was output masking, not a correction-model refit; physical-unit/coefficient provenance and Ruby model support remain unresolved. Next: resolve those separate blockers; a shade-excluded correction refit would be a separately identified experiment.

- Drone calibration translation completion: Started 2026-11-19, user-authorized generation and datastore upload. Inspect current physical-unit calibration baselines, compatible coefficient registry and existing upload destination; generate and verify only scientifically supported translations, preserve original runs and record upload evidence. Selected user-clarified stable_qr_v1 camera-position orthomosaic combined products. Existing translation entry point refuses Gordon/Goldhill EXPERIMENTAL/HYPOTHETICAL_UNVERIFIED inputs; Ruby combined BRDF was rejected. Packaged coefficient training units also unverified. No translated files or upload; reproducible runtime audit and exact statuses in provenance/drone-calibration-translation/2026-11-19/. Next: supported correction/current radiometry and compatible reviewed physical-unit coefficient registry, then verification and authorized upload. HLS expansion remains active.

- Power-directed HLS reference expansion: Started 2026-11-19. Assess detectable-effect scenarios under unchanged NPC/ten-pair correction, choose fixed sampling batches independent of interim p-values, expand spatially distinct public references (especially evergreen and matched regional classes), and carry newly reviewed cover passes through HLS QA. Preserve existing496-cell/24-patch cohort and all previous runs; do not declare adequate power without an explicit effect/design assumption. Progress: 116 fixed new contexts downloaded; 47 cover/structure-reviewed contexts frozen before new spectra. Two additive HLS batches now yield1241 cells/61 patches (D165/12,E364/11,H288/14,W339/15,ND85/9), all496 parent rows preserved. Existing QA/95% cover unchanged. Direct-NBAR LOPO58/61; pooled NPC10/10 supported, but only2/10 region-conditioned contrasts supported and7 lack matched support; provisional labels/old lidar/sequential-round multiplicity and regional confounding retained. Exact NPC up to100000 assignments, reproducible observed+99999 draws above that computational bound, same statistic/Holm/patch unit. Conditional three-matched-region planning targets24/class for1SD all-band shift,48/class one-band shift; current matched design does not attain target. Stage README, frozen policies, cover GPkgs, QA, footprints, per-fold predictions and manifests under power-directed-expansion. Figure4 unchanged. Next: more matched-region D/E/W support and independent label validation; current pooled significance is not a power stopping rule.

- Improve HLS evidence support/method comparison: Completed current expansion/comparison 2026-11-19. Restored original nominal30m >=95% cover definition as working cohort; extra120m source-area gate retained as sensitivity, not a standard HLS rule. Cover-only frozen review of four new chaparral-form shrub patches and one rock slab added114cells in5new spatial groups. Expanded HLS496cells/24patches (D77/5,E110/3,H99/5,W165/7,ND45/4); all original382cell values/scene IDs unchanged. Unchanged exact patch NPC/Holm10:3pooled pairs supported (D/W p_adj.022727,H/W.012626,W/ND.024242). Main table supported counts1/4,0/4,1/4,3/4,1/4; whole-patch recall4/5,3/3,5/5,6/7,3/4, overall21/24=87.5%. Secondary fixed pairwise LOPO BA averages97.6%, reported as estimate not significance; NPC remains table definition. Full-source sensitivity161cells/13patches has0supported andoneNDpatch, no five-class score. Inputs/masks/overlays/provenance under hls-l30-expanded-references; both method cohorts/predictions under hls-l30-expanded-analysis.26 focused tests plus6standalone checks andRuff pass; parent/copy restart guard, cached offline rerun, source-value preservation and PDF visual QA verified. Main Figure4 B andpublisherbundle updated; PanelA descriptive curves unchanged; all historical analyses preserved. Limitations: provisional labels/older evergreen lidar, pooled region/season confounding and exploratory sequential collection/current-family-only multiplicity explicit. Next: independent cover validation and matched-region additional classes, especially evergreen/deciduous; no universal identifiability/separability claim.

- HLS L30 rebuild: Completed 2026-11-19, explicitly authorized. Retrieved real public hls2-l30 NBAR QA/B01–B07 via Planetary Computer (Earthdata direct protected access401; public mirror works without credentials). Remeasured2,176 HLS-grid cell views against frozen photo geometries/1m structural grids and checked6,859 cell/granule QA records. Retained382 nominal95% cells in19 groups (D77,E110,H99,W55,ND41), of which114 also pass conservative4x4 source-area95% screen in9 groups (D32,E20,H30,W16,ND16). Seven selectedgranules,378L9+4L8; all7bandsfinite, low/moderate aerosol only, photo gaps0–29days, seasonaloffset<=1day. New native HLS footprint/kernel GeoJSONs, full QA/rejected-cover audits, source/metadata hashes, explicit policy and README under round-2/hls-l30-rebuild. Seven new regression checks pass plus prior47-test focused run; Ruff clean. Five fresh source/grid spot checks (one/PFT) agree within1e-12; original C2 hashes unchanged. Nominal purity and source support remain distinct; labels provisional, evergreen older-lidar caveat retained, HLS saturation QA availability explicit. Figure4/tests not overwritten. Next: expand independent support on HLS grid (strict subset has only one shrub/nonveg patch) and use HLS-specific cohorts for subsequent tests/figure revision.

- Landsat BRDF product audit: Completed 2026-11-19. Confirmed Panel A local SR_B1–B7 and all13 Panel B scenes (481cells) are C2 Level2 SR, with scaling/QA but no NBAR correction. NASA HLS L30 v2 is the Landsat-derived BRDF/nadir-normalized candidate; official guide verifies B1–B7 adjustment. Verified exact Niwot2023-08-20 L30 granule HLS.L30.T13TDE.2023232T174317.v2.0 via CMR/publicSTAC. Measured15m lattice phase difference in both axes versus native scene; HLS cubic-convolution support requires new footprint/kernel-support purity and Fmask screening. HLS correction model/solar target differs from current package BRDF defaults; actual archived AOP reference geometry still needs inspection. Saved source inventory, official descriptions, metadata, hashes and report under round-2/brdf-product-audit. No figure/test/spectral substitution made. Next: construct explicitly HLS-grid references and audit AOP correction target before claiming BRDF-matched sensor tests.

- Statistical-design audit and repair: Audit completed 2026-11-19; reference expansion remains active. Found normalized Landsat test inputs versus stored/direct NEON/drone convention. Corrected Figure 4 B to direct-reflectance patch recall with explicit counts: D4/5, E3/3, H4/5, W3/3, ND3/4 (17/20,85%); kept normalized19/20 evidence as sensitivity. New exact geography-conditioned prediction diagnostic refits every LOPO model under all180 within-region assignments: macro recall raw87%, normalized96%, both exactp1/180=.005556; Holm across2 representations=.011111. This establishes conditional predictive spectral skill in mixed-region blocks, not all-class purity or geographic transfer. Pairwise exact NPC remains0/10 supported; no correction/spatial-unit changes made to force significance. Concrete necessary resolution target6independentpatches/class: deficits D1,E3,H1,W3,ND2; more region/season-matched support and label validation still needed. Added class/region support matrix, exact resolution audit, ranked unused cached photo review queue and methods report in round-2/statistical-design-audit. Newly viewed Gunnison herbaceous001–004 were not accepted because low-woody/growth-form ambiguity persists.41 focused tests and5standalone figurechecks plusRuff pass. PDF visually verified, bundle/provenance/checksums refreshed. Next: blind dated cover review using the ranked collection queue, prioritizing missing class/region combinations; do not claim separability until supported.

- Exploratory five-class tests: Completed 2026-11-19 at user request. Separate provisional cohort: 481 unique cells, 20 patch groups (393 photo references + 88 structural evergreen candidates). Exact whole-patch NPC: 0/10 pooled contrasts pass Holm (adjusted p 0.0794–0.125); only two within-region contrasts have mixed support, neither passes. Primary normalized seven-band leave-one-patch-out model predicts 19/20 patch medians correctly (95%; evergreen 3/3, herbaceous 4/5, other classes all correct). Geography-only baseline 11/20; pixel predictions secondary. Registration and preferred-aerosol restrictions yield 18/19 and 17/18 correct patch medians; raw-reflectance sensitivity 17/20. Deciduous/evergreen/shrub each single-region, so held-region class transfer is unavailable, not validated by overall patch performance. Exact permutation resolution with current class patch counts cannot meet the first ten-pair Holm gate. Outputs, every fold/prediction, exact p-values, confusion matrices, support flags, sensitivity runs, manifests and generated README under round-2/exploratory-five-pft-tests. Source examples/publication_figures/landsat_exploratory_pft_tests.py; four new regression tests; 37 focused tests and Ruff pass. Primary references and Figure 4 unchanged. Next: independent label/date validation and more distinct patches with multiple classes represented within regions/seasons before claiming separability or geographic transfer.
- Expansion round 2: In progress, user-directed 2026-11-18; continued 2026-11-19 with public imagery explicitly authorized. Current primary photo-screened Landsat pool: 393 unique cells (109 deciduous, 141 herbaceous, 82 woody shrub, 61 non-vegetated); no accepted evergreen references. All remain single-interpreter provisional labels. Next: alternative aerial epochs and public structural reference sources for evergreen, without relaxing the 95% cover screen. Increase spatial candidate discovery in the five existing regions, reuse cached locators/catalogues and QA helpers, retain unique native footprints and patch identities, assemble dated image review and class-support audits. Prioritize underrepresented PFTs and quantify support for held-out identifiability. Preserve Figure 4 and original cohorts; new labels remain provisional until justified by footprint review.
- Evergreen canopy-top follow-up: Candidate assembly completed 2026-11-19; reference validation pending. Public DSM/DTM metadata confirmed interpolation, so queried bounded original COPC first returns instead. Found 88 distinct native cells across three Cascades patches with >=95% 1 m structural occupancy above 5 m; 60 retain the screen at all nine tested 5 m shifts. All 88 have complete B1–B7 and pass Landsat/date/grid/context QA; 31 preferred aerosol, 57 fallback. Separate evidence table, native footprints, 2019/2023 imagery/lidar review board, source catalogues/hashes and README are under round-2/evergreen-pointcloud. Lidar dates (2016/2018) precede 2023 spectra: none promoted to accepted evergreen truth. Original 393 references and Figure 4 preserved. Thirty-three focused tests plus Ruff passed. Next: independently validate evergreen growth form and dated purity/temporal stability, then merge only under an explicitly documented combined-reference policy; no five-class result yet.
- Public-source follow-up 2026-11-19: Retrieved 16 alternate aerial contexts at eight locations and ten USGS 3DEP HAG windows at eight Cascades evergreen candidates. Two candidate contexts have complete lidar windows; several catalogue footprints contain nodata. Tall structure beneath dark RGB areas at Cascades evergreen-006 is promising, but interpolated HAG and older acquisition intervals do not establish current 95% evergreen cover. No new evergreen labels accepted. Added source-selection/empty-result regression tests, stale reference metadata checks, and round-2 README. Thirty focused tests and focused Ruff passed. Next: public canopy-top DSM/DTM or point-cloud evidence, temporal disturbance review, then independent reference review before five-class identification.

- Owner: Codex
- Started: 2026-11-18
- Status: Photo-annotation attempt and exploratory matched-scene rerun completed. Independent reference validation and a broader five-class cohort remain pending. Multi-year seasonal archive completed for 2020–2025. Regional discovery and spectral-data assembly completed. Expanded PFT-purity verification and separability remain pending full-footprint category and cover annotation. The original ten Niwot contrasts remain untested.
- Outcome: Audited 948 native Landsat 9 cells against original Niwot and merged AOP geometries. 917 had usable seven-band spectra and QA; 112 of these intersected the Goldhill, Gordon, or Ruby drone raster extents. Ten shortlisted RGB chips were reviewed. Maximum single-category nominal footprint coverage from archived polygons was 67.9% even when retaining all dates and skipping the margin.
- Evidence: `provenance/landsat-pure-pixels/2026-11-18/` contains the literature and methods report, full footprint audit, empty verified cohort, ten pair statuses, and drone shortlist with RGB chips. The reproducible entry point is `examples/publication_figures/landsat_purity_audit.py`.
- Verification: Checked 948 unique 900 m² geometries, native band grids and QA, duplicate-polygon union and temporal filtering, and ten untested outcomes with no p-values. A synthetic positive control reached the actual blocked NPC test and detected its planted effect. Ruff passed and the drone review sheet was inspected.
- Expanded outcome: Assembled 51 unique native Landsat 9 cells across the Front Range, Yellowstone, Cascades, Gunnison and California shrublands. All have complete B1–B7 and clear core pixel/saturation QA. Fifty have aerial context. Matched aerial dates within 1–2 days for Front Range/Yellowstone/Cascades, 3–6 days for Gunnison and 16–34 days for California. WorldCover and historical GAP aspen maps supplied candidate locators. No quantitative PFT purity is yet established.
- Expanded evidence: Spectra, QA, native review polygons, five inspected aerial sheets, 28 qualitative review notes, catalog queries and checksums are under `provenance/landsat-pure-pixels/2026-11-18/expanded-search/`. Reproduce with `examples/publication_figures/landsat_regional_candidates.py`. Seven targeted regression tests and real-data geometry/QA/date/finite-band checks pass. Atomic JSON/cache writes preserve completed candidate progress.
- Seasonal outcome: Retained 287 complete Landsat 8/9 observations from 129 scenes and 1,312 footprint/scene QA checks over 2020–2025. All retained rows match the same 51 original native footprints. Default seasonal window is ±21 days around the existing regional reference month/day; median selected offset is 3 days and maximum 19. Nineteen footprint/year combinations lack an eligible observation. Repeat years retain the same candidate ID.
- Seasonal evidence: Added `examples/publication_figures/landsat_seasonal_archive.py` and `expanded-search/seasonal-archive/` with annual observations/support, source catalogs, QA audits, 145 aerial views in 15 reviewed sheets and temporal cover notes. Fifty footprints have multiple aerial epochs. Apparent regrowth, engineered-ground changes and unresolved canopy/leaf-state variation are flagged.
- Seasonal verification: Five new seasonal regression tests plus seven regional tests pass. All 287 selected rows match their raw QA records, fixed coordinates and calendar offsets. Finite seven-band values, unique footprint/year IDs, aerosol flags and 120 output checksums were verified. PFT fractions remain unmeasured, with no new separability p-values.
- Annotation outcome: Measured 20 dated photo annotations on 12 footprints. At the provisional 95% mapped-cover screen, four distinct footprints qualify (three herbaceous and one exposed-substrate), supplying seven dated annual observations. At 90% five qualify; at 100% two herbaceous footprints qualify. The counts persist across the examined ±3 m and ±5 m shifts. None overlaps an existing field polygon; all labels are single-Codex photo interpretations with independent review pending.
- Annotation evidence: `photo-annotation/` contains the frozen policy, projected GeoPackage polygons, fractions/upper bounds, field-anchor distances, five source/exclusion review sheets, screened observations, test memberships, all contrast statuses and provenance. Source is `examples/publication_figures/landsat_photo_annotation.py`.
- Annotation test: Only the herbaceous/exposed-substrate pair has matched support at 95%, with one footprint per class in one Yellowstone acquisition. Both exact label assignments have identical two-sided statistics, giving NPC p=1 and no power to establish separability. The other nine contrasts lack matched reference support. No recognition/identifiability accuracy was inferred.
- Annotation verification: Nine focused regression tests pass, including exact statistic agreement with the existing package, mixed timestamp parsing, area conservation, exclusion overlap, boundary uncertainty, year restrictions, overlay holes and stale-checkpoint rejection. All 20 cell partitions were recovered from the GeoPackage and sum to 900 m².
- Next: Independently review the provisional cover labels and map more distinct same-scene patches, especially deciduous, evergreen and woody shrub references. Resolve aspen live/leaf-off/dead and low-stature growth-form ambiguities. Evaluate purity/margin sensitivity and use scene/region strata and patch identities for the expanded test. The earlier Niwot-only 300 m block and 30-day date rules are exploratory choices, not universal requirements.

### Landsat-mode researcher PFT figure (2026-11-18)

- Landsat HLS label clarification: Completed 2026-11-19. Legend and table header now display Landsat HLS L30 NBAR; stable internal sensor keys/data/statistics preserved. Caption/docs/display provenance updated; seven existing checks pass, PDF visually verified, publisherZIP/checksums refreshed.

- HLS spectral-panel alignment: Completed 2026-11-19. Both panels now use the same496-cell HLS L30 NBAR cohort. Replaced276legacyC2 spectral rows with HLS, recomputed normalized medians/IQR/counts77/110/99/165/45 and HLS-drone/HLS-AOP gaps, renamed current key/legend HLS L30 NBAR. Historical C2 curves archived only under evidence. Added self-contained offline update_hls_spectral_inputs.py with source-statistical-manifest hash guard; seven standalone checks include exact source IDs/band values/granules and plotted counts versus table cohort. Isolated offline updater/validation run passed with repository/GIS imports blocked; Ruff clean; PDF rendered withPoppler and visually inspected. Updated caption, dictionary, source manifests, canonical aliases and publisherZIP/checksums. Table statistics unchanged. Next: independent reference validation and matched-region sampling; no C2 data remain plotted.

- HLS inferential/table refresh: Completed 2026-11-19. Strict HLS114cells/9patches: three unique pooled exact NPC pairs are testable, none supported (all Holm p=1); D/E/H each0/2, W/ND insufficient. Held-patch recall D1/2(50%), E2/2(100%), H3/3(100%); W/ND each1patch so class absent from training and recallNA, no invented0% or five-class overall rate. Nominal382cell/19patch sensitivity gives16/19 correct and0/10 supported pairs. Saved both complete test/prediction cohorts and source/code hashes in round-2/hls-l30-pft-tests. Figure4 B label now HLS L30 NBAR with correct/test counts and explicit unavailable statuses, caption/data dictionary updated, source evidence included, C2 history and PanelA descriptive spectra preserved.22 focused tests and6standalone figure checks plusRuff pass; PDF rendered withPoppler and visually inspected; publisherZIP/checksums refreshed. Next: obtain additional distinct strict-support patches for shrub/nonveg and remaining classes; rebuild PanelA HLS descriptive spectra separately if requested.

- Figure 4 evidence refresh: Completed 2026-11-19. Standalone Panel B now reports Landsat 8/9 pooled patch contrasts (0/4 supported per class) and held-patch median recall (100/100/80/100/100%), marked provisional with dagger. Caption distinguishes 481 cells/20 groups, old-lidar evergreen reference limits, single-region class gaps and different sensor protocols. Panel A preserved. Included current exact tests, predictions and sensitivity evidence; standalone numeric checks extended and all four pass. PDF rendered with Poppler and visually inspected. Canonical output aliases, provenance, checksums and shareable ZIP refreshed. Next: independent reference review and more matched-region patches before strengthening inference.

- Figure 4 sharing bundle: Completed 2026-11-18. Labeled Figure 4 and assembled publication/figure_4_plant_functional_types/ plus sibling ZIP/SHA256. Includes standalone annotated renderer, 4,158 footprint observations, 105 plotted summaries, 15 numeric evidence rows, supporting tests/predictions, caption, README/update instructions, dictionary, pinned plotting requirements, provenance/source hashes, retained GPL/notice/software citation and integrity utility. Four standalone tests and four existing figure tests pass; source hashes, archive and folder checksums verified. Copied outside repository, rendered with SpectralBridge/geopandas/rasterio imports blocked, and tested recalculation. PDF visually verified. Figure-only rendering/aggregation is self-contained; upstream statistical/GIS reanalysis is outside scope. Public DOI deposition and data/figure rights declaration remain team choices for public FAIR archiving, as documented. Next: team manuscript review and repository deposition if desired.

- Variability legend: Completed 2026-11-18. Added a shaded legend key labeled Shading: interquartile range (25th–75th percentile). Ruff passed; PDF rendered and visually verified.

- Variability revision: Completed 2026-11-18. Restored original 25th–75th percentile ribbons around medians. Exported summary columns now q25/q75; caption documents variability. Removed unused bootstrap helper and its obsolete test. Four focused regression tests and Ruff pass; PDF rendered and visually verified.

- Terminology revision: Completed 2026-11-18. Panel B heading, table headers and companion caption now use Identifiability. Archived CSV field names preserved. Ruff passed and updated PDF visually verified.

- Panel B cleanup: Completed 2026-11-18. Removed all below-table annotations, expanded S/I to Separability/Identification, aligned drone display label to OLI/OLI-2-like, and cropped unused bottom inch. Companion caption retains definitions, uncertainty and proxy caveats. Ruff passed; final PDF rendered and visually verified.

- Caption/layout revision: Completed 2026-11-18. Removed the three between-panel explanatory paragraphs (retained in companion caption), raised section B and enlarged table rows to reclaim the space. Final PDF rendered and visually verified.
- Palette revision: Completed 2026-11-18. Applied muted navy #263e56, teal #237d83 and clay #b56a4c consistently to curves, markers, confidence bands, legend and sensor table headers/cells. Unified ink, structural fills, grid/axis colors and slate sequential heatmap. Unavailable bands remain black. Removed misleading gray/italic treatment of measured drone results. Ruff passed and final PDF visually verified; scientific data and intervals unchanged.

- Line-style revision: Completed 2026-11-18. All curves and legend handles use solid 1 pt lines and 6.5 pt round markers. Confidence ribbons retain each sensor color at alpha 0.18; lines/points are opaque. Ruff passed and regenerated PDF was rendered and visually inspected. Statistical values and CI method unchanged.

- Follow-up status: Completed 2026-11-18. Added exploratory five-band drone evidence from 243 Ruby/Goldhill polygons: 9/10 pairs testable and 6 Holm-supported with 9,999 site-blocked permutations. Added five-fold unseen-polygon and two-fold held-site balanced-logistic recall, marking two classes unavailable for site transfer because absent from training. Added 2,000-resample pointwise 95% median CIs within fixed sites, black unavailable bands and requested axis label. Audited labels to OLI/OLI-2-like; drone remains explicitly native-band proxy. Five targeted regression tests and Ruff pass; 486 predictions, 105 plotted summaries and source/output checksums verified; final PDF visually checked. Methods/limits/reproduction are in the companion caption. Next: independent multi-site validation and verified OLI-2-specific source response metadata before stronger transfer/convolution claims.

- Publication revision status: Completed 2026-11-18. Followed supplied serif/navy layout, added normalized-spectrum IQR ribbons, ordered woody shrub before non-vegetated, loaded the primary provisional matched-scene Landsat statistics and added a manuscript caption with cohort/method details. Three new figure regression tests plus nine photo-annotation tests passed; focused Ruff passed; PDF rendered with Poppler and visually inspected. Preserve descriptive spectral cohort and clearly distinguish photo-reference test cohort.

- Owner: Codex
- Started: 2026-11-18
- Status: Publication revision rendered and visually verified with B1–B7, IQR ribbons and three pairwise band-gap strips per PFT. Table now includes the provisional Landsat herbaceous/non-vegetated contrast (one matched footprint per class; adjusted p=1.00, insufficient replication). NEON evidence remains unchanged. Landsat identification and drone tests remain untested.
- Deliverables: `output/pdf/researcher_evidence/landsat_mode_pft_panel.pdf` and PNG, rebuilt with `examples/publication_figures/landsat_pft_panel.py`.
- Scope: Landsat and NEON span B1–B7. Goldhill/Ruby drone proxies span B1–B5. All seven-band spectra are normalized by the shared B1–B5 sum, as are the drone spectra. Gap strips show absolute category-median differences. Landsat uses QA_PIXEL and QA_RADSAT and excludes cells with conflicting mapped labels.
- Source assets: B7 and QA_RADSAT for the same scene, LC09_L2SP_034032_20230820_20230822_02_T1, were retrieved from the Microsoft Planetary Computer Landsat Collection 2 L2 catalog and are cached under `archive/local/landsat-pft-scene/`. SHA-256 B7 `1f43b313ecf4f63be616e138e4856bdff575ef16d0fac36d0502cb71a7c0655d` and QA_RADSAT `2a884afa88d0c974ca9e605933632056d1e6152b89a67cd32b9ca17cef988c99`.
- Verification: Verified all 85 pair-band cells with shared support and 20 missing drone comparisons, the 15 trace counts and finite medians, 40 archived Holm decisions, five pairs of held-out class recall values, and the rendered PDF. Ruff passed for the figure script.
- Next: For a fully populated table, obtain independently supported 30 m reference labels for real Landsat, and a provenance-compatible Landsat-mode drone product. Run the separability and held-out identification protocols on those products.

### Drone brightness calibration baseline (2026-11-13)

- Owner: Codex
- Status: Baseline run finished. Ruby and Goldhill verified. Gordon physical reflectance remains blocked by unverified source calibration.
- Scope: Process verified 10 cm source reflectance without brightness adjustment or camera tables for coefficient fitting. Record any unsupported source calibration separately. Camera tables and user coefficients are deferred to the next run.
- Verification: Ruby 22,506 complete ten-band spectra from 86 polygons and Goldhill 144,429 from 157 polygons. Checked 128 source pixels per successful flight against output units, coordinates and values. Gordon completed H5, ENVI, spatial indexing and QA. Results and restart scripts are under `archive/local/drone-brightness-baseline/2026-11-13/`.
- Data Store: Uploaded with checksum verification to `/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed/gordon_goldhill_ruby_brightness_baseline_20261113_v1/2026-11-13`. Remote inventory matched all 69 files and 2,523,785,209 bytes.
- Next: Apply user-supplied brightness coefficients with camera location tables in the subsequent run. Verify Gordon source scale and offset before producing its physical reflectance library.

### P186. Quantify drone architecture value and harden production radiometric recognition

- Priority: P0, user-directed required ingestion implementation and design report.
- Owner: Codex
- Started: 2026-11-06
- Status: Completed 2026-11-06; production radiometry implemented and quantitative design report delivered. Full corrected-mosaic approval remains scientifically unsupported.
- Scope: Reconstruct H5-to-original-photo history; quantitative six-level comparison with geometry/common-support polygon and nested compact-calibration controls; measured cost/capabilities; twelve-figure architecture report. Required: authoritative typed source encoding and trustworthy metadata/fingerprint recognition integrated into production TIFF/H5 ingestion, golden fixtures/tests and calibration documentation.
- Guardrails: No range-based scale guessing, blind raw-DN division, double calibration, silent NIR changes, unsupported identity correction, speculative orchestrator rewrite, release/upload or alteration of historical products. Encoding verification remains distinct from independent reflectance accuracy.
- Plan: Audit existing affine contract/readers/history; implement narrow recognition at current boundary with source-binding/metadata validation and restart signatures; targeted integration/golden tests; reuse scientific evidence and execute bounded geometry/nested calibration/polygon comparisons; report capabilities/costs and roadmap.
- Outcome: Added typed production TIFF/H5 encoding resolution, checksum-bound sidecars and five exact source fingerprints; recognized Ruby/Goldhill originals automatically resolve DN/32768 and 842 nm. Unknown/raw encodings remain unsupported; conflicts and double calibration/scaling reject. Immutable staged H5/ENVI and physical polygon Parquet covered by checksum-protected real Ruby fixture; source masks/affine preserved, cache signatures updated. User docs and changelog updated.
- Evidence: `provenance/drone-architecture-2026-11-06/REPORT.md` plus twelve figures, source inventories/hashes, six-level matrix and design decisions. Compact 271,299-byte packet reproduces ten-band coefficients within 6.44e-7; nested small subsets fail 10/40 uncertainty gates. Common 86-polygon controls, paired Ruby/Goldhill geometry, public 66,716-byte DEM and matched spatial terrain holdouts separate repairs from new information. Historical reports verified unchanged.
- Verification: 184 targeted tests passed, zero failures/skips; focused Ruff, docs links, strict MkDocs build and 394 rendered API signatures passed. Wheel package-data inclusion checked; no publication/release. Reproducible comparison assertions and figure visual QA passed. See final_checks.json for exact scope and retained logs.
- Limitations: Original temporary legacy H5 files absent; use preserved actual paired audits, not a fictitious new L0 run. No independent absolute reflectance validation, no recovered Gordon project, no effective blend weights, no licensed corrected remosaic. One-site public DEM and one-context compact packet do not establish general sufficiency. These are documented scientific limits, not unfinished ingestion work.
- Next: Unified compact capability/joint-support manifest; versioned portable geometry/calibration schema; independent illumination/ground observations before claiming approved source-first combined correction. No speculative orchestrator rewrite in P186.

### P185. Resolve Ruby topographic instability and evaluate supported alternatives

- Priority: P0, user-directed scientific implementation.
- Owner: Codex
- Started: 2026-11-06
- Status: Implemented and evaluated 2026-11-06; partial numerical correction domain established, production combined correction remains unsupported.
- Outcome: Reproduced native red C=-0.1734966 and its uncertainty; audited shared formula/angles; recovered ground-classification/interpolated-mesh context; built explicit terrain/shadow/field-stratum characterization; 630 candidates / 2,520 buffered spatial fits; 660 actual-geometry synthetic controls; 720 base plus 600 class-specific original-photo matched fits; all-band full 10cm support statistics and red factor/interval/status TIFFs; twelve figures and REPORT.md.
- Implemented: Opt-in `drone_topography` terrain derivatives, degree-explicit incidence, finite-radius sun visibility, OLS/balanced/Huber spatial uncertainty, strict positive-interval SCS+C/C/Minnaert domain checks and buffered folds. Corrected the P184 experimental negative-branch ambiguity in isolated P185 helpers; preserved historical outputs and production math.
- Findings: Correct synthetic estimator recovers C=+0.2, while ecological brightness/illumination confounding yields about -0.45. Ground/canopy shadow predictions differ strongly. Existing field labels validate canopy proxies locally (86 overlapping polygons, 78 sampled); they do not establish reflectance/terrain truth. Screened 3m DTM red numerical support is 76.2%, gains 0.62-2.80 without caps. Identical matched support still has mean CV-squared ratios above one; no complete ten-band original-photo SCS+C branch is established. Minnaert improves availability, not scientific approval. A class-specific follow-up rejects all 80 canopy original-photo SCS+C fits; canopy Minnaert mean CV-squared ratio remains slightly above one.
- Verification: 53 focused tests pass; all eleven stage checkpoints reused after source-byte verification; source preservation and production hashes checked; twelve figures visually reviewed. Ruff, script compilation, documentation links, strict MkDocs and API checks completed; no full-suite or release claim.
- Remaining: Independent terrain/normal checks and repeated stable surfaces under distinct sun/calibration conditions; consistent held-out spectral/matched improvement. No corrected orthomosaic or production upload generated. Unsupported regions remain explicit; not every pixel is required to pass.
- Next recommended task: Acquire a calibrated different-sun repeat on existing labelled stable patches plus terrain checks; two extra illumination conditions would permit a held-out sun-condition test. Continue the explicit-domain SCS+C branch and Minnaert comparison without replacing a failed stage by identity.


### P184. Repair Ruby original-image topographic and BRDF workflow

- Priority: P0, user-directed experimental scientific implementation.
- Owner: Codex
- Started: 2026-11-06
- Status: Experimental workflow implemented and evaluated 2026-11-06. Production Ruby correction remains scientifically unsupported; no corrected orthomosaic claimed.
- Outcome: New immutable explicit-scale 10 cm input with source 842 nm NIR; 64 grid-selected tracked targets, 3,341 observations / 2,267 checksum-verified original photos (5.59 GB); actual calibrated ECEF ray intersections; target-effect and target-amplitude Ross/Li candidates; matched training-only SCS+C/BRDF spatial holdouts; source export helper and gated licensed reconstruction interface; eleven figures and REPORT.md.
- Important correction: P183 integer datetime grouping assumed nanoseconds despite microsecond parsing. Calendar-minute grouping and regression tests now supersede its blanket temporal insufficiency claim: two Ruby and three Goldhill original target-band fits have four supported minute groups. Historical evidence preserved; recheck recorded separately.
- Findings: Multiplicative BRDF candidate median held-out variance ratio 0.766, mean 1.158 (mixed benefit); all 10 conditional spatial/wild-time normalization controls supported. Time-pairs bootstrap lacks enough successful replicates and is explicitly not a pass. Recovered DTM red C remains -0.1735 with denominator uncertainty failures; 30/40 matched band/fold fits fail topographic support. No arbitrary caps, identity corrections or acceptance/reference changes.
- Verification: 49 focused tests pass; full stage run and source-byte-verified checkpoint reuse pass; 2,267 source-photo SHA256/remote MD5 records; unchanged production correction/topographic/drone source hashes; Ruff, script compilation, docs links and strict MkDocs checked. No release/full-suite claim.
- Remaining: Supported topographic illumination/surface model, independent/stable ecological registration and calibration validation, full-frame spectral/mask/gain support, and licensed copied-project reconstruction. Current workflow correctly stops before unsupported real corrected source/raster export.
- Next recommended task: Use independently labelled stable ground/canopy/soil controls and independent illumination information to resolve SCS+C confounding/denominators; retain the original-photo BRDF and source-binding improvements and test complete source frames only after matched support is established.


### P183. Recover full Metashape projects and physical drone evidence

- Priority: P0, user-directed scientific recovery; Ruby first, Gordon/Goldhill validation.
- Owner: Codex
- Started: 2026-11-05
- Status: Available Ruby/Goldhill investigation and deliverables completed 2026-11-06; three-site recovery remains incomplete because Gordon's project was not found. Production correction approval remains unresolved.
- Outcome: Inventoried 11,665 remote objects / 96.1 GB; staged checksum-verified source assets and original-photo subsets. Extracted estimated poses, ten separate sensor calibrations and primary mosaic assignments through the official read-only API. Delivered portable tables, isolated reconstruction/overlap tools, inventory, machine evidence, METASHAPE_RECOVERY_REPORT.md and illustrated PDF.
- Scientific findings: Goldhill's old camera table binds to NOGCPS, while its original mosaic binds to WORKING (about 19 m vertical mismatch). DN/32768 encoding is strongly supported for Ruby/Goldhill, independently validated physical reflectance is not. Source NIR is 842 nm. Ruby repeated observations improve local numerical support, but independent temporal uncertainty is insufficient and the mosaic BRDF fit remains invalid. 99.6% of fixed historical gain edges remain within the same retained primary photo; blending weights are unavailable.
- Verification: Recorded focused regression run 39 passed; final experimental geometry tests rerun after formatting; Ruff src/tests and script compilation checked. Final cache rechecks recorded separately. Production correction source equality against P182 recorded; no production defaults, prior outputs, remote objects, release identities or NEON behavior changed by P183.
- Remaining: Gordon project location/upload; independent reflectance/registration/temporal validation; effective blending weights or licensed correction-before-mosaicking experiment; stable topographic denominator support. Full 96.1 GB archive intentionally not materialized; temporary cache must be preserved or rehydrated from manifests.
- Next recommended task: Bind the export-matching WORKING project and typed terrain/viewing surfaces in a controlled original-photo topographic-plus-BRDF experiment with independent validation. Do not promote local fit support to production approval.


### P182. Resolve remaining three-site BRDF and topographic instability

- Priority: P0, user-directed targeted scientific debugging for RC2.
- Owner: Codex
- Started: 2026-11-05
- Status: Completed investigation, targeted numerical/diagnostic improvements and three-site rerun (2026-11-05). Scientifically approved production remains unresolved; all P178/P181 work and original products preserved.
- Scope: Reproduce P181 baseline; trace Ruby model rejection and Gordon/Goldhill extreme factors; compare geometry, radiometry, fitting/reference uncertainty and combined application; implement only demonstrated defects with regression tests; rerun consistently and deliver DRONE_CORRECTION_STABILITY_REPORT.md plus illustrated PDF.
- Guardrails: No weakened acceptance, identity fallback, arbitrary clipping, invented calibration or release. Both corrections remain required; unsupported results stay explicit.
- Plan: Freeze baseline hashes and reproduce verification/restart; standardized bounded native diagnostics and prespecified sensitivity controls; inspect shared code/tests and evidence before changes; validate targeted fixes on all sites and NEON control; classify remaining RC2 issues.
- Outcome: Fresh frozen-source baseline exactly reproduced; Ruby failures isolate unresolved normalization-reference predictions, with zero locally unresolved observed-angle predictions. Negative-C near-pole SCS+C ratios generate topographic tails, compounded by refitted edge BRDF amplification. Same spatial holdout, alternative fit, vegetation, radiometric, datum/clock/pose and terrain controls do not establish a justified universal replacement.
- Implemented: Equivalent QR spatial-cluster covariance avoids normal-equation inversion; explicit reference/local rejection components and lower margin. No acceptance, reference, calibration gate or model equations relaxed. Fixed stale TIFF checkpoint test expectation from version 3 to existing runtime 4 without changing spatial behavior.
- Verification: 225 targeted tests and 13 additional API checks pass; actual NEON BRDF/combined preserve 7.2 million stored values and normal library acceptance. Seven new experimental TIFF/ENVI products preserve all 395,908,190 finite baseline values, masks and grids exactly. Input/baseline hashes and both fresh-run restart paths verified. Ruff, strict MkDocs, links, API/AI freshness and whitespace checks pass. Twenty-page PDF visually inspected; report DRONE_CORRECTION_STABILITY_REPORT.md and compact evidence provenance/drone-correction-stability/2026-11-05/.
- Remaining scientific limits: Ruby BRDF still unsupported; large gains remain potentially harmful and physically unresolved; calibration and contributor/pose/datum provenance remain unverified. No arbitrary cap, identity substitute, production upload, release/tag/version bump. Full release suite was not rerun or claimed green.
- Next: RC2 review of repaired numerical/diagnostic code and separate P179 regression gates; independent repeated-target/contributor/calibration evidence before approved drone correction or translation/library promotion. Do not tune site-specific alternatives solely to pass.


### P181. Resume Gordon, Goldhill and Ruby with supplied camera locations

- Priority: P0, user-directed continuation overriding the release-test queue.
- Owner: Codex
- Started: 2026-11-05
- Status: Completed conditional rerun (2026-11-05). Seven experimental corrected GeoTIFFs produced; scientifically approved production remains incomplete. Preserved P178 work, original rasters, prior evidence and camera CSVs.
- Scope: Verify current Data Store camera identities and existing original-source derivatives; associate/validate the three camera tables; reconstruct explicitly experimental geometry using the established Goldhill method and source metadata; rerun supported corrections through existing shared code; preserve raw/topographic/BRDF/combined comparisons, diagnostics and restart evidence.
- Scientific boundary: Source physical calibration, contributor/pose/clock/vertical conventions remain unverified. Reuse only the already documented conditional DN/32768 experimental interpretation; never promote it to VALID or bypass ordinary production/library gates. Goldhill CRS override requires recorded independent report/footprint evidence; source CSV stays untouched. No invented geometry for missing evidence or automatic experiment upload as production.
- Plan: Recover and hash source/terrain/preparation assets; inspect actual camera/flight/sensor metadata; implement only reusable missing camera-input validation with focused tests; run comparable bounded geometry/correction stages for all three, report supported/unsupported results and exact production dependencies.
- Outcome: Gordon and Goldhill completed topographic-only, BRDF-only and combined branches. Ruby completed topographic-only; BRDF-only/combined fail unchanged prediction-uncertainty checks. All camera IDs matched photos; photo-supported 15 August timing retained with explicit unverified UTC scenario. Goldhill CRS override documented; six 10 cm terrain hashes match previous evidence. Goldhill correction tails remain review-worthy.
- Verification: 49 focused correction tests and an overlapping 28-test API/camera set pass; strict MkDocs, API/AI freshness, links, Ruff and whitespace checks pass. 395,908,190 finite GeoTIFF values exactly match ENVI, missing-data positions/grids and immutable hashes checked; geometry/correction restarts reuse verified checkpoints. Every experimental product is rejected by approved-library acceptance. Report: DRONE_CAMERA_RERUN_REPORT.md and ten-page illustrated PDF; compact evidence in provenance/drone-camera-rerun/2026-11-05/.
- Remaining: Independent physical calibration/contributor evidence, Ruby BRDF support and Goldhill tail review before approved translation/library or production upload. No production upload or release performed.
- Next: Resolve these scientific dependencies without relaxing guards; P179 remains the separate release regression queue.


### P178. Core functionality and researcher user experience audit

- Priority: P0, user-directed RC2 usability audit; no scientific redevelopment.
- Owner: Codex
- Started: 2026-11-04
- Status: Audit and low-risk improvements completed; RC2 readiness explicitly not established because nine pre-existing broad regression failures remain. Current checkout remains main bb3da46 with version 2.3.0rc1; no release/tag/merge/commit.
- Delivered: PACKAGE_USABILITY_AUDIT.md, six-task user-facing capability map, full beginner setup/extras, persistent offline lesson/compact summaries, standalone library recipe, primary CLI start/output/restart guidance, explicit run-result interpretation and configuration errors/calibration-timezone pass-through. Preserved all research history and notebook cells.
- Repairs: Scalar scientific JSON survives target-ENVI serialization; observed topographic bands survive neighboring per-band NoData without changing equations; current DuckDB relation diagnostic drains its single-row result. Updated source-compatible query tests and browser CTA contract. No new dependencies, public renames, calibration promotion or duplicate reporting API.
- Verification: Clean non-editable and documented standard-venv/pip editable installs; installed synthetic NEON, drone/full/polygon/translation, bulk/restart and compact library workflows pass. All 17 CLI help pages, three remote subcommand helps and four beginner/configuration runs pass. Final focused 48 and additional overlapping 92-test set pass; two browser checks pass; desktop/mobile reader captures inspected. Strict MkDocs, 393 rendered signatures, API/AI freshness, links, Ruff and diff checks pass. Broad source gate: 935 passed, 9 failed, 11 skipped; exact unchanged failure signatures retained in evidence.
- Camera continuation: User's five AOP camera CSVs in output/summer-2023 were discovered, MD5-verified and inspected without remote edits. Goldhill 5650 rows/565 distinct positions declares EPSG:5070 but all positions match recorded UTM13 footprint only under direct UTM interpretation; Gordon 5,720/572, MRS1 4,500/450, MRS2 4,330/433 and Ruby 5,070/507 declare EPSG:26913. Metashape preambles/rotation fields retained. Timestamps absent; source-contributor, clock/vertical and physical calibration remain separate requirements.
- Evidence: provenance/package-usability-audit/2026-11-04/ includes test/install/workflow logs, machine-readable checks, camera integrity/validation, link repairs and reader screenshots. No large real imagery campaign or upload was claimed.
- Next: P179 broad regression/validation contract remediation before RC2, then P180 original-package/camera association using the already supplied tables. Do not ask the user to supply them again or silently relabel Goldhill.

### P179. Reconcile the existing full regression and validation gate

- Priority: P0, remaining RC2 release gate identified by P178.
- Status: Queued; no blanket acceptance relaxation authorized or appropriate.
- Evidence: provenance/package-usability-audit/2026-11-04/final_checks.json and tests-final-source.xml/log preserve nine failures. They predate the usability changes: bulk-readiness fixture, stale TIFF stage-version expectation, historical common-module import isolation, polygon mocked/header setup, four QA calibration fixtures and the offline campaign.
- Plan: Inspect each fixture against current code/contracts; distinguish fixture drift from genuine runtime defects, repair with meaningful assertions and explicit synthetic provenance, preserve scientific gates, then run targeted and full source/validation checks. Do not edit historical scientific results to make tests pass.
- Release condition: Resolve or explicitly justify every remaining failure before marking the source gate green; rerun the supported-version/exact-artifact release gates separately.

### P180. Associate supplied AOP camera tables with original-package intake

- Priority: P1, usability/integration continuation using user-supplied data.
- Status: Three-site camera association/validation completed under P181; five files downloaded and integrity-verified in P178. Automatic public production reconstruction remains separate from the advanced experimental adapter. No camera files are missing in the supplied AOP folders.
- Source: /iplant/home/shared/earthlab/macrosystems/field-data/output/summer-2023. Files end -camera-locations.csv; dates differ from folder spelling (8-14-2023 versus08-14-23), and Ruby capitalization differs.
- Plan: Reuse existing producer/remote modules; explicitly parse the CRS/count/PhotoID Metashape contract, associate by validated site/date identity, verify coordinates against authoritative raster/project metadata, preserve photo/sensor/rotation provenance and fail closed on ambiguity. Resolve Goldhill's declared5070 mismatch with the already documented authoritative evidence; never silently relabel or overwrite source CSVs.
- Scientific boundary: Availability is not calibration/contributor/clock/vertical approval. Integrate validated geometry only through existing experimental contracts; no automatic promotion to approved physical libraries or full production completion.

### P175. Repair and validate integrated drone correction reliability

- Priority: P0, user-directed engineering and controlled scientific validation
- Owner: Codex
- Started: 2026-11-04
- Status: Completed conditional investigation and supported engineering repairs; scientific production approval explicitly not established.
- Scope: Opt-in spatial BRDF fitting subsets/cluster covariance and uncertainty-resolved SCS+C with corrected/unsupported/missing states; retain shared kernels, reference and default NEON behavior.
- Results: Seven full-native experimental Goldhill GeoTIFFs and a status raster preserved under `archive/local/drone-integrated-reliability/2026-11-04/`; exact native round trips. 27 sampled spatial controls expose confounding and three rejected subsets. Joint support 6,613,717; native 717 nm peak 63.51085 -> 1.78036, but shared all-ten-band peak 0.65503 -> 0.68932. No decisive paired ecological gain on 157 identities/142,637 memberships.
- Verification: 175 focused tests plus five additional contract cases passed (180 unique); Ruff, docs links, transparency and diff checks pass. Real NEON BRDF and combined arrays each exactly match 3.6 million baseline values; 467 protected scientific artifacts unchanged. Incidental Finder metadata changed, separately recorded.
- Deliverables: 16-page illustrated PDF, editable sources, PNG/SVG figures, compact numerical tables, native product catalog and reproducibility instructions in `provenance/drone-integrated-reliability/2026-11-04/`; every report page rendered and visually inspected.
- Remaining scientific dependencies: Applied physical calibration, true contributors/pose binding/datum and repeated-target directional observations remain unverified. Gordon/Ruby extension lacks comparable clean source and viewing evidence. No production promotion or uploaded products.
- Next recommended task: Retrieve the already specified 40-band-photo/four-position subset with applied calibration/export settings, pose/sensor bindings and contributor metadata, then test actual repeated targets. No invented geometry or calibration substitutes.

### P174. Anatomy of a Red Artifact Part II companion publication

- Priority: P0, user-directed scientific synthesis and illustrated publication
- Owner: Codex
- Started: 2026-11-04
- Status: Completed, preserving all prior publications and experimental status.
- Deliverables: `Anatomy_of_a_Red_Artifact_Part_II.pdf` (20 pages), editable Markdown/page manifest, 25 standalone PNG/SVG figures, 157-row numerical evidence CSV, hashed input manifest and reproducibility instructions in `provenance/brdf-artifact-anatomy-part-ii/2026-11-04/`.
- Verification: Newly calculated encoding residuals, exact eligibility counts, native matched factors/boundaries, fixed-polygon median/IQR and PFT comparisons; all 20 pages rendered and visually inspected. Distinguishes controlled, clean source and reconstructed native populations and the separate later P175 support intersection.
- Scientific limits: DN/32768 remains hypothetical; assignments/weights inferred; rank three does not establish physical identifiability; paired ecological intervals do not establish gains.
- Next recommended task: Use the exact source retrieval and repeated-target validation described under P175; retain both completed reports as the evidence baseline.


### P173. Reconstruct Goldhill viewing geometry and test experimental BRDF

- Priority: P0, user-directed implementation and conditional scientific experiment
- Owner: Codex
- Started: 2026-11-04
- Status: Complete implementation and conditional experiment (2026-11-04); eight native corrected GeoTIFFs produced. Scientifically approved production correction remains unestablished.
- Scope: Reusable nadir rays, rectangular footprints, nearest/central assignment and simulated kernel mixtures; recovered timestamped path and independently supported CRS; native/shared BRDF-only and combined applications, uncertainty/seam/PFT diagnostics, unchanged real NEON control and visual report.
- Outcome:565 positions/5,650 band records resolve 27 north/south flight legs; project/DEM report and spatial evidence support EPSG:26913 rather than the CSV EPSG:5070 header. Explicit same-datum/nadir/footprint scenarios cover 6,683,905 native ground observations (39 source cells lack terrain), with 4-221 potential cameras per cell. All four designs reach stable rank 3, conditions 98-182. All eight main ten-band fits pass unchanged numerical guards and produce experimental images;24 prespecified sampled sensitivity fits also execute. Calibration and actual contributors remain unverified.
- Diagnostics: Historical red fixed-edge jump 630,821 becomes0.0026-0.0035 in BRDF-only experiments. A/B hard assignments add new seams; red factor-jump 99 th percentiles 0.498/0.589 versus0.0567 uniform/0.0265 center-weighted simulated kernels. Same157 identities/144,406 memberships/folds give raw 66.83%, A 69.81%, B 69.46%, C uniform 67.14%, C center 69.65%; all paired BRDF-only gain intervals include zero. Combined717 nmmaxima50-70 remain scientifically problematic; no clipping or classifier-driven tuning.
- Verification:163 focused tests pass (nine new geometric/isolated-adapter tests), Ruff/docs links/transparency checks pass, actual NEON BRDF-only and combined arrays/masks match P172 exactly and serialize through library acceptance. All 136 direct-source/completed-P172 artifact hashes and261 available prior expected hashes unchanged; one older temporary original-TIFF path is unavailable and explicitly recorded, not used/recreated or claimed verified. No current shared scientific module or production default changed by P173.
- Delivered: `src/spectralbridge/drone_view_geometry.py`, tests, `docs/dev/goldhill-viewing-geometry-experiment.md`,18-page visually reviewed PDF/14 PNG-SVG figure pairs and compact evidence in `provenance/goldhill-viewing-geometry/2026-11-04/`. Native geometry, kernel maps, eight experimental GeoTIFFs and large intermediates remain outside the repo at `/private/tmp/goldhill-viewing-geometry-20261104`.
- Remaining scientific prerequisites: Verified physical calibration, camera/world/vertical/time and sensor-binding conventions, actual per-band contributors/blend weights or real same-target overlapping observations, seam/independent physical validation and separate topographic stabilization. Live accessible package metadata checked; original photo path not found. A concrete 40 band-photo/four-position subset request is saved. No repeated measurements fabricated, datastore uploads, official-library writes or calibration promotion.
- Next: Retain A as an interpretable baseline and C center as the smoother simulated-blending sensitivity result, neither production-approved or selected by PFT score. Request the small source subset/source-operator evidence (P159), then validate real repeated-target geometry and address the separate P171 topographic limitation before production.


### P172. Repair and validate clean-source Goldhill drone BRDF reliability

- Priority: P0, user-directed scientific/code investigation
- Owner: Codex
- Started: 2026-11-03
- Status: Complete investigation and shared reliability hardening (2026-11-03); Goldhill BRDF remains scientifically unsupported, not a completed corrected-image product.
- Scope: Controlled A–F source/filter/model investigation, genuine-geometry/external-model feasibility, matched PFT diagnostics, actual supported NEON control, producer/stage attempts, surgical production hardening, regression tests and visual report.
- Outcome: Exact historical A/B replay on clean source still reproduces the boundary (median jump reduction only 0.00870% with fixed model). Correct candidate units raise red eligibility from14 to6,678,404, but revised Goldhill angular stable rank stays1/3. C/D historical refits and E current fits are explicitly unsupported; F lacks prerequisites. No revised corrected image or quality score was fabricated. Calibration remains HYPOTHETICAL_UNVERIFIED.
- Implemented: Source-footprint/quality/NDVI eligibility, persisted missing-input reasons, band identity, stable-rank/effective-sample diagnostics, shared fit/application roundoff and prediction-uncertainty checks, versioned model/header/library acceptance and restart signatures. Header serialization preserves the policy. Existing kernel equations, mathematical version, reference, defaults and NEON supported numerical behavior remain unchanged.
- Verification:178 targeted tests passed with zero failures/errors/skips; Ruff and docs-link checks recorded with provenance. Both actual ten-band NEON controls (BRDF-only/combined) match before/after arrays and masks exactly, and serialize through the library contract. All262 protected input/historical hashes unchanged. Twenty-one-page PDF with14 PNG/SVG figure pairs and twelve required decisions; see `provenance/goldhill-clean-source-brdf/2026-11-03/` and `docs/dev/goldhill-clean-source-brdf-investigation.md`.
- Remaining scientific prerequisites: Authoritative Goldhill calibration plus independently supported contributor geometry/weights or a calibrated repeated-target image subset with verified poses, intrinsics, CRS, vertical/time/surface conventions; then independent directional and ecological validation. Existing separate topographic instability also remains visible (P171). No datastore writes, official-library regeneration, calibration promotion or BRDF disablement.
- Next: Obtain the minimum resolving Goldhill metadata/image subset before another production correction attempt; otherwise resume the highest-priority unfinished queue item (including P159 as applicable). Preserve this unsupported result and use fresh output directories for scientifically changed models.


### P171. Goldhill conditional reflectance and topographic experiment

- Priority: P0, user-directed isolated scientific experiment
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Seven conditional branches, all ten bands and157matched polygons evaluated;20-page visually reviewed PDF and14PNG/SVG figure pairs. Calibration remains HYPOTHETICAL_UNVERIFIED; production unchanged.
- Scope: Actual shared/historical correction functions through an isolated hypothesis adapter; geometry/time audit, instability and eligibility/fit diagnostics, matched polygon PFT methods, figures, Markdown/PDF and dated reproducibility record. No BRDF, library regeneration or production writes.
- Plan: Prespecify bounded correction variants without PFT-driven tuning; retain native and common support; test scale invariance and guards; render and visually review PDF.
- Delivered: `docs/dev/goldhill-conditional-reflectance-topographic-experiment.md` and `provenance/goldhill-conditional-topographic/2026-11-03/` contain scripts, source hashes, masks, coefficients/residuals,399spatial-block C draws, timing/terrain sensitivity, native/common distributions, polygon/class statistics, paired folds/predictions and scientific decisions. Exact shared affine kernel through isolated hypothesis adapter; production gate still rejects it.28targeted tests, Ruff/docs-link checks,151protected hashes unchanged.
- Outcome: Candidate scale leaves all ten C values unchanged. Historical/current red gain309.9168 reproduces; OLS eligibility/Huber alone retain poles. Experimental resolved-domain/uncertainty exclusions reduce maximum red gain to6.9901 while retaining98.96%of raw support. On6,614,170common pixels/142,656polygon memberships, mean-spectrum balanced accuracy is68.30%raw versus65.20%stabilized (paired change-3.10points,95%interval[-14.16,+5.53]); CV/spectral angles worsen despite lower variance and illumination correlation. Earlier native-support66.83%/71.71%benchmarks reproduce; aggregation and support sensitivities remain explicit.
- Remaining scientific dependencies: verified calibration and timing/terrain/North/shadow/contributor provenance; independent physical targets and spatial/site-held-out scientific validation. Experimental uncertainty rule is not a universal physical criterion or approved production algorithm.
- Next: Keep raw candidate reflectance primary. Review separate production changes for explicit coefficient/domain uncertainty and unsupported denominator reporting; do not deploy correction by classifier-score selection. No BRDF, source/historical overwrite, official library regeneration, calibration promotion, release/navigation or datastore changes.


### P170. Determine original Goldhill MicaSense physical calibration

- Priority: P0, user-directed bounded calibration investigation
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Bounded investigation concludes SUPPORTED BUT UNVERIFIED for DN/32768; production physical units remain UNSUPPORTED. Proceeded without the unavailable project/raw archive as requested. No production scaling changes.
- Scope: Current primary MicaSense/Agisoft documentation, complete Goldhill export inventory, representative raw-image metadata where available, three-hypothesis evidence matrix, valid-alpha ten-band candidate statistics/algebra, decisive `docs/dev/goldhill-micasense-calibration-investigation.md`.
- Plan: Reuse checked source hashes and prior inventories; retrieve only representative photographs/metadata/projects if accessible; distinguish camera radiance coefficients from applied panel/DLS reflectance calibration; finish with VERIFIED, SUPPORTED BUT UNVERIFIED or UNSUPPORTED and the smallest resolving evidence.
- Delivered: `docs/dev/goldhill-micasense-calibration-investigation.md` and dated evidence folder with primary references, complete bounded package inventories, ten-band valid-alpha statistics (9,377,010 native pixels), three reviewed PNG/SVG figure pairs, exhaustive UInt16 arithmetic, actual ten-band resampling consistency (maximum error 2.98e-8), 19 passing targeted tests, Ruff/docs-link checks and nine unchanged protected hashes. Candidate fixed-10K decoder is a=0.0001999969482421875, b=0, conditional only. The accessible 2021 raw-image control was explicitly rejected as Goldhill calibration evidence.
- Remaining: Applied all-ten-band calibration and untransformed UInt16 export are not documented for this source; plausibility and ratio indices cannot determine the absolute multiplier. No physical raster or VALID calibration record created.
- Next: P159 source-linked operator processing/export audit can resolve encoding without the entire raw archive; recover genuine viewing/contributor geometry separately. Retain existing numerical scaling and eligibility safeguards until evidence suffices.


### P169. Validate Goldhill end to end using the fixed-10K source

- Priority: P0, user-directed experimental scientific validation
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Actual entry points exercised; physical stages explicitly unsupported, raw/numerical stages verified; 17-page visually checked PDF, 13 figure pairs, matched 157-polygon/PFT analyses and 134 passing targeted tests. No production promotion.
- Scope: Separate dated experimental outputs, raw baseline, real production-stage attempts/blocked outcomes, isolated historical replays, numerical polygon/PFT diagnostics where APIs permit, figure-heavy PDF plus machine-readable provenance. No production overwrites/uploads, invented calibration/angles, safeguard disabling or default changes.
- Plan: Validate source/masks/bands/alignment; run actual production functions with honest unit records; preserve blocked stage status; reuse unchanged historical implementations only in explicit replay namespaces; compare matched pixels/polygons with grouped validation; render and inspect the scientific report.
- Delivered: `provenance/goldhill-end-to-end/2026-11-03/` contains the PDF/Markdown report, current stage outcomes, legacy replays, input/output manifests, 13 PNG/SVG figure pairs, 157 matched polygon summaries / 144,406 memberships, nine numeric-only pixel tables (kept in the dated temporary experiment), grouped classification/separability/PCA diagnostics, scripts/logs/tests and machine summary. Actual TIFF→H5→ENVI values/masks/grid preserved; baseline, package polygon index and two native MicaSense subsets executed. Current SCS+C/BRDF/combined, four Landsat translations and approved physical-library extraction remain blocked; no guard bypass. Historical red-stripe replay persists with ~3.15e9 median edge jump; historical red SCS+C factor reaches 309.9 near a 0.001005 denominator. Raw identification unchanged at 66.829% balanced accuracy with identical OOF predictions. Twenty protected input/code files unchanged; no production code/default, original imagery, library or datastore writes.
- Additional recovery: all 5,650 supplied pose IDs join uniquely to original photo metadata; all 6,095 photo tags are August 15, with the aligned-camera midpoint 5.5 seconds from inherited solar time. This supports that scene timestamp despite the nominal August 14 package note/name; explicit clock/time-zone and pixel-contributor assignment remain unresolved. Source CSV locations/hashes and augmented pose/time table are retained.
- Remaining scientific dependencies: verified physical radiometry, camera CRS/angular/vertical conventions, genuine pixel/contributor viewing geometry and independent correction/abundance validation. Abundance NOT_EVALUATED; numeric preprocessing is ready for experimental/raw QA only.
- Next: P159 recover/verify calibration and pixel/contributor geometry, then fresh versioned scientific regeneration only after eligibility and stability validation. No release, citation or navigation changes were needed.


### P168. Find and verify original Goldhill imagery

- Priority: P0, user-directed read-only source investigation
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Live CyVerse originals/derivatives located; eight TIFF candidates and two archived 25 cm H5s compared; requested separate 10 cm fixed-10K derivative created and verified. Fifteen protected source/code files unchanged; two contract tests pass.
- Scope: Source/version inventory, full metadata, quantitative same-grid and documented cross-grid comparisons, RGB/spectral figures, pipeline lineage and `docs/dev/goldhill-original-source-investigation.md`. Preserve all source bytes; no production pipeline changes or regeneration.
- Plan: Reuse verified local originals, freshly list nearby datastore collections and retrieve missing 10 cm candidates; analyze actual paired pixels, masks, ranges/linear transforms and upstream metadata without assuming physical calibration.
- Delivered: `docs/dev/goldhill-original-source-investigation.md` and `provenance/goldhill-original-source/2026-11-03/`: live listings/full metadata/native band statistics, same-grid affine/ratio/NoData comparisons, independent cross-grid interpolation tests, two H5-versus-TIFF exact finite-value checks, four visually reviewed PNG/SVG figures, fixed derivative recipe/sidecar and preservation record. New local TIFF `/private/tmp/p168-goldhill-sources/derived_10cm_10k/goldhill_10cm_fixed_10k.tif`: 3165 × 2238 × 10, Float32, EPSG:26913, 10 cm, fixed multiplier 10000/65535 and zero offset, no clipping/minimum subtraction, source-alpha-aware interpolation/internal mask, 6,683,944 valid pixels. All 537,552 source occurrences of 65535 per band are transparent background, with zero such observed pixels; existing interpolation contaminates some boundary measurements.
- Remaining scientific dependencies: original physical calibration and exact historical exporter still unresolved; upstream UInt16 25 cm and georeferenced-to-RGB branches have distinct processing that cannot be certified from filenames/ranges. Newly supplied camera poses require CRS resolution and pixel/contributor mapping. The new file is a numerical preprocessing derivative, not a calibrated/BRDF-approved product.
- Next: P159 calibration/geometry recovery and fresh versioned production/library regeneration only after those dependencies are resolved. No production code, source imagery, datastore objects, navigation, release or citation metadata changed.


### P167. Validate shared radiometry and unit-aware BRDF eligibility

- Priority: P0, user-directed scientific software repair following P166 mathematics
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Historical Goldhill counts and coefficients reproduced exactly; real-source normalization and NEON divisor verified; shared typed affine/mask/export interfaces repaired; 233 distinct focused tests pass. Physical drone calibration remains explicitly unresolved.
- Scope: Trace actual NEON/drone encodings; reproduce ten historical Goldhill eligibility counts; distinguish normalized diagnostic fractions from unresolved physical calibration; minimally extend shared radiometric metadata/masks and fitting eligibility; real-data figures and `docs/reports/RADIOMETRIC_SCALING_VALIDATION.md`. No invented calibration/angles, changed reference/rank gates, gain caps or production regeneration.
- Plan: Reuse source-verified P159/P160/P165 evidence and actual cached inputs; independently audit units/conversions/quality eligibility; implement smallest explicit affine contract extension; verify source and coefficient preservation, NEON compatibility and synthetic scaling/offset/mask invariants.
- Delivered: `docs/reports/RADIOMETRIC_SCALING_VALIDATION.md` and `provenance/radiometric-scaling-validation/2026-11-03/`: seven visually reviewed PNG/SVG figure pairs, paired 25 cm normalization audit (maximum error 0.000780386 stored units), unchanged historical fitter replay with exact coefficient arrays, ten counts [3,1,9,13,14,30,8,4,1,0], diagnostic B = 6,692,436 positive-alpha observations per band, unresolved C and explicit real-data physical-fit rejection. All 34,254,960 selected NEON observations decode bit-identically to the previous documented path; round-trip error <0.001 DN. Eight protected sources/models unchanged; P166 kernel/reference ASTs unchanged; no production regeneration. Added typed encodings, per-band affine metadata, declared alpha/NoData/quality masks, full ENVI contract replacement, shared Parquet decoding and fail-closed incompatible stored-space convolution.
- Blockers for production promotion: authoritative drone physical calibration and actual normalization/export code/settings, independent quality semantics and genuine camera/contributor geometry remain unavailable. Observed maxima equal 65535, so fixed-type versus observed-maximum normalization cannot be distinguished from source pairs alone.
- Next: P159 source calibration/geometry recovery and independent scientific validation. Preserve unsupported historical products; regenerate only in fresh versioned outputs once dependencies are resolved. No release identity, citation, navigation or production-data changes were needed.

### P166. Independently verify and correct shared BRDF mathematics

- Priority: P0, user-directed scientific software correction
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Existing repaired equations independently verified; float64/domain/broadcast/numerical stability and version compatibility repaired. Real NEON rank 3, Goldhill rank 1; 201 focused tests pass.
- Scope: Published RossThick/LiDenseR equations, domain/array/invalid-geometry handling, independent reference tests, shared NEON/drone call path, coefficient compatibility, real NEON and Goldhill geometry diagnostics, figure-rich scientific report. No scaling, fit-selection policy, source metadata, camera invention or production regeneration.
- Plan: Record pre-edit implementation inventory; independently establish the exact dense reciprocal variant and normalization; implement only justified shared mathematical/compatibility corrections; retain historical replay code; validate synthetic reference values, real geometry, rank rejection and pipeline regressions.
- Delivered: `docs/reports/BRDF_MATHEMATICAL_VALIDATION.md` and `provenance/brdf-mathematical-validation/2026-11-03/`: pre-edit inventory/snapshot; 1,220 independent 60-digit cases per kernel plus 740 pinned external C++ comparisons; eight PNG/SVG figures; native bounded-window NEON/Goldhill QR/SVD and all-field statistics; synthetic-signal/real-Goldhill-geometry 10/10 rejection control; four unchanged source/model/historical hashes; AST hashes freezing mathematical functions for P167. Shared model/header/cache version `ross-li-reciprocal-f64-v1` blocks incompatible coefficients and correction-stage reuse without overwriting old products. Existing attribution retained; scalar output now float64 and ambiguous nonreciprocal short names explicitly rejected.
- Next: P167 shared radiometric metadata/quality eligibility audit and repair, retaining frozen kernel/reference equations and angular gates; P159 physical calibration/camera/timing dependencies remain unresolved.

### P165. Reconstruct the anatomy of the Goldhill BRDF artifact

- Priority: P0, user-directed read-only scientific reconstruction
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). Exact historical replay, native boundary proof and spectral consequences documented in a visually reviewed 19-page PDF and equivalent Markdown. No production changes.
- Scope: Aligned six-stage map/spectra narrative, actual angular atlas, old/new design rank, historical predictions/zero contours/guards, contiguous transects, all-band behavior, separate SCS+C mechanism, researcher-polygon distortion and Gordon/Ruby comparison. Approximately 12–20-page PDF plus Markdown, high-resolution figures/tables and preservation record. No production edits or gate changes.
- Plan: Reuse P156/P160 exact saved arrays; use only pinned historical code and unchanged saved coefficients for isolated reconstruction. Retain repaired source grid, distinguish numerical encodings, retain true masks and audit alpha background. Verify mechanism by array equality and measured boundary correspondence, not appearance.
- Delivered: `provenance/brdf-artifact-anatomy/2026-11-03/`: 17 PNG/SVG figure pairs, six-stage aligned narrative, actual angular atlas/distributions and historical equations, 30-band model/gain audit, four tracked pixels, three native transects, 157 paired Goldhill polygons / 144,411 common memberships, separate SCS+C proof, three-flight comparison, scripts/tables and executive summary. Historical corrections match both pinned and production-QA revisions; seven fitted coefficient vectors reconstruct exactly; all 70,832,700 Goldhill cached-stage values/masks replay exactly, explicitly reusing the prior direct-production comparison. Main denominator transition matches 2,933 native edges exactly; one NDVI upper-edge exception adds four separate edges. Generic QA RGB 668/560/475 omits the corrupted 650/717 bands and has zero changed BRDF-only zoom channel values. All 19 protected inputs unchanged. Fifteen focused tests, Ruff, docs links, transparency, report evidence verification and whitespace pass.
- Next: P159 verified source calibration, true per-observation camera geometry/contributors, acquisition timestamps, alpha eligibility and independent domain validation. Unsupported BRDF and topographic outputs remain unapproved. Gordon/Ruby diagnostic stages were not newly compared to unavailable production raster bytes; no missing-source calibration or camera geometry was invented.


### P164. Experimentally evaluate assumed drone viewing angles

- Priority: P0, user-directed read-only scientific experiment
- Owner: Codex
- Started: 2026-11-03
- Status: Complete (2026-11-03). No constant case passes angular conditioning (0/93); 12/15 synthetic maps pass numerical design gates without physical support. No eligible independent coefficient set found, so correction/PFT changes explicitly NOT_EVALUATED.
- Scope: Current zero-view baseline, 31 constant geometries per flight, illustrative spatial scenarios, actual kernel/design validation, independent coefficient suitability audit, polygon-level evidence and figure-heavy Markdown/PDF. No invented calibration, synthetic-angle refits, production writes or gate changes.
- Plan: Separate numerical rank from physical information; apply fixed coefficients only if their independent validation and applicability are demonstrated. If unavailable, mark correction/PFT-change comparisons NOT_EVALUATED rather than manufacture coefficients. Preserve raw uncorrected baseline and source identities.
- Delivered: `provenance/assumed-viewing-angles/2026-11-03/`: reproducible scripts, 93 constant and 24 fixed-absolute checks, 15 full-scene synthetic maps, repeated positive-alpha angular audit, coefficient inventory (13 model candidates plus historical real-NEON QA), raw source-DN polygon spectra/dispersion/overlap/separability, nine figures and visually reviewed eight-page PDF/Markdown. Primary baseline is 301 polygons / 198,562 memberships; audit preserves 302 / 200,320 finite-H5 memberships including 1,758 transparent background memberships. Three restored archived H5s match prior hashes; 31 source/input/model/report hashes unchanged. Seventeen focused tests, Ruff, docs links, transparency and whitespace pass. No production metadata, algorithms, coefficients or library changed.
- Next: P159 source calibration, true geometry/timestamps and independent domain validation; alternatively supply an empirically validated wavelength/response/kernel/reference-compatible external model before transfer sensitivity. Review source-alpha versus finite-H5 mask eligibility explicitly before production promotion; this experiment changes no production mask policy.


### P163. Integrate drone investigation findings into documentation and website

- Priority: P0, user-directed documentation integration
- Owner: Codex
- Started: 2026-11-02
- Status: Complete (2026-11-02). Scientific methods, user guides, notebooks and website navigation integrate the verified three-flight findings with explicit evidence boundaries.
- Scope: Consolidate P154/P158–P162 evidence into existing scientific methods, drone examples, correction eligibility, spectral-library QA and troubleshooting; add concise findings page, evidence map and optimized figures. Preserve site framework and original reports. No algorithm, production data, release or deployment changes.
- Plan: Verify evidence and actual API gates; update canonical pages and misleading examples; build locally, check links/API/examples and inspect desktop/mobile rendering.
- Delivered: Two accessible findings/eligibility pages; existing drone/methods/library/QA/troubleshooting/tutorial/API pages updated; six optimized investigation figures plus two SVG workflows; four notebook examples reviewed; evidence map, figure manifest and verification record in `provenance/drone-docs-integration/2026-11-02/`. Strict site build, 2,398 rendered local references, 385 API signatures, 50 targeted tests, notebook dry run, generated docs/API/transparency freshness, Ruff and whitespace pass. Package executable AST unchanged; source edits are docstrings only. One obsolete JOSS fallback statement corrected; release metadata unchanged. Website not deployed.
- Next: P159 calibration/project/time/terrain recovery and independent target/angle validation. Handset-specific rendering and data-dependent calibrated examples remain untested; existing 893px preview and static responsive behavior checked. No production reprocessing or website deployment authorized.


### P162. Trace photogrammetry metadata into SpectralBridge

- Priority: P0, user-directed read-only provenance investigation
- Owner: Codex
- Started: 2026-11-02
- Status: Complete (2026-11-02). Traced explicit zero-view placeholders, exactly reproduced old solar unit-error and working manifest-solar fingerprints at 75 locations, and integrated four full-text UAV literature methods. Physical calibration and original camera/contributor recovery remain unresolved.
- Scope: Bounded upstream project/archive search, source/working H5 and TIFF metadata lineage, photogrammetry reports, independent candidate solar positions, terrain/C-factor mechanism, provenance matrix, recovery plan and figure-heavy report. No production writes, correction changes or library regeneration.
- Plan: Distinguish executed artifacts from code-only possibilities; identify inherited versus supplied geometry using file and history evidence; run only source-supported isolated diagnostics and record unresolved provenance explicitly.
- Delivered: Unified Markdown investigation and visually reviewed eight-page PDF; eight figures, field/operation provenance matrices, bounded source inventory with local hashes, candidate solar table, terrain and exact 30-band SCS+C replay, missing-record priorities and reproducible analysis scripts. Four focused tests plus Ruff, docs links, transparency and whitespace checks. All 27 tracked source hashes unchanged; no production algorithms, data, coefficients or libraries changed.
- Next: P159: recover matching Metashape .psx/.psz plus complete .files, actual task/export/radiometric settings, camera transforms/intrinsics and contributor records, panel/DLS/exposure records and authoritative acquisition timestamps. Inspect a bounded overlapping calibrated-photo subset before deciding on reprocessing; retain rejection of unsupported post-mosaic BRDF.

### P161. Audit three-flight BRDF identifiability and correction strategy

- Priority: P0, user-directed scientific investigation
- Owner: Codex
- Started: 2026-11-02
- Status: Complete (2026-11-02). All three full-scene shared Ross–Li designs have rank one, stable rank one and zero supported bands (30 unsupported). Original-image BRDF remains untested pending source-photo/calibration/pose recovery. Topographic DN sensitivity gives mixed polygon effects and large gains, so no blanket correction approval.
- Scope: Actual Gordon/Goldhill/Ruby angular designs, guarded correction branches, matched-polygon spectral/index/stability diagnostics, drone versus NEON assumptions, figure-heavy report and proposed production plan. No production data, coefficients or libraries changed.
- Plan: Reuse verified recovery/spatial evidence; assess physical and illumination provenance before accepting corrections. Use isolated explicitly numerical DN diagnostics where physical validation is unavailable. Evaluate polygon-level summaries without pixel leakage; report unsupported branches rather than manufacture fits. Preserve source hashes.
- Delivered: `docs/dev/drone-brdf-identifiability-investigation.md`, `docs/dev/drone-correction-production-plan.md` and `provenance/drone-brdf-strategy/2026-11-02/`: reproducible scripts, per-flight diagnostics, 301 matched polygons / 198,309 polygon-pixel memberships, compact bandwise/index/angle/stability/separability tables, 34 supported 1,999-permutation conditional tests (10 insufficient), seven figures and a seven-page visually reviewed PDF. Eleven targeted tests pass; Ruff, docs links, transparency and whitespace pass. Source/product hashes match. No production imagery, coefficients, libraries or correction policy changed.
- Next: P159 original SD1/SD2 images, panel/DLS and Metashape poses/settings, acquisition date/timezone and terrain provenance. Review the proposed narrow stage-eligibility policy before implementation; no blanket topographic promotion or historical library regeneration.

### P160. Experimentally recover drone DN and test the Goldhill red streak

- Priority: P0, user-directed isolated experiment
- Owner: Codex
- Started: 2026-11-02
- Status: Complete (2026-11-02). Real Goldhill 70,832,700-value baseline replay exact; numerical recovery does not remove the streak (combined boundary metric changes 0.00000501%). Same red factors; validated geometry rank 1 of 3 blocks all ten refits. Gordon/Goldhill/Ruby inverse recovery preserves grids/masks; original-resampling border discrepancies retained.
- Scope: Separate experimental inverse-normalized rasters, historical fixed-coefficient stage replay, hypothetical DN/32768 sensitivity, validated angular-support assessment, real-data figures, quantitative ROI metrics and shareable report. Preserve all production/source artifacts and spatial grids.
- Plan: Reuse verified per-band maps and original ablation evidence; reproduce historical output before comparing equivalent display units; distinguish historical invalid-model replay from validated fitting. Add inverse/mask/invariance regression checks and provenance hashes.
- Delivered: `docs/dev/drone-radiometric-recovery-experiment.md`; `provenance/drone-radiometric-recovery/2026-11-02/` contains measured validation/metrics/manifests, reproducible scripts, comparison PNG/PDF, transect, factors/spectra and six-page shareable PDF. Large recovered TIFFs/branch arrays remain in the separate work directory recorded in the manifest. Eighteen focused tests pass; Ruff, docs links, transparency and figure/PDF visual checks pass. Protected source/product hashes unchanged; no production code, coefficients or libraries altered.
- Next: P159 authoritative calibration and reviewed drone correction policy. Preserve fail-closed BRDF checks and explicitly omit unsupported BRDF; numerical recovery alone is not a production fix. No library regeneration authorized by this experiment.

### P159. Establish authoritative drone calibration and acquisition support before empirical validation

- Priority: P0 scientific dependency, following P158
- Status: Numeric range-normalization investigation complete for Gordon/Goldhill/Ruby (2026-10-30): 24,387,540 paired values confirm band-specific original-extrema maps into 0–10,000 (max error 0.000781). Exact export code and absolute physical calibration remain unresolved; original Metashape project/settings are needed. Geometry/held-out dependencies remain separate.
- Owner: Maintainers / data custodians
- Scope: Recover Goldhill (and separately Gordon/Ruby/2024) panel/DLS/calibration and orthomosaic export scale/offset provenance, resolve August 14 notes versus August 15 image timestamps and timezone, locate original M300 SD1/SD2 images and camera poses/project/footprints, then select a justified explicit BRDF policy. Assess calibrated matched/held-out PFT observations with response, footprint, date and phenology controls before an ecological performance claim or library promotion.
- New scaling evidence: `provenance/drone-scale-confirmation/2026-10-30/README.md`, `evidence.json` and `verified_numeric_mapping.json`. Gordon minima all zero; Goldhill NIR minimum 174; Ruby band minima 4, 3 and 297. Uniform division by 10,000 would miss band-specific offsets. Vendor default 32,768 physical normalization remains conditional on actual project calibration; no production calibration was guessed or changed.
- Evidence: `provenance/radiometry-brdf/2026-10-30/README.md`, original-package inventory/metadata hashes, real Goldhill rejection and geometry-only rank-one result. CSV timestamps/filenames and photogrammetry lens calibration do not establish radiometric scale or recover pixel viewing geometry.
- Next: Obtain the records and review their provenance; use fresh output directories. Until then, retain historical artifacts and describe unnormalized products explicitly. No historical library regeneration is authorized by this follow-up.

### P158. Harmonize AOP and drone radiometry and BRDF validation

- Priority: P0, user-directed comprehensive scientific audit/repair; incorporates P157
- Owner: Codex
- Started: 2026-10-30
- Status: Evidence-supported implementation and audit complete; verified with 295 targeted tests, full local source-checkout AOP/drone smoke, real Goldhill rejection, Ruff, docs links, generated API and transparency checks. Real Goldhill radiometric recovery and empirical PFT/cross-sensor validation remain dependent on authoritative calibration, acquisition/timezone and original multi-angle records (P159).
- Scope: Audit actual AOP/drone paths and October 26 scale rollback, establish explicit physical reflectance scale/offset/provenance, shared fail-closed BRDF validity and statuses, actual-entry equivalence tests, spatial regressions, Goldhill recovery assessment, bounded real-data/source-geometry inquiry, scientific figures, production impact and docs. Preserve original/historical artifacts; no guessed calibration or unsupported empirical recovery claims.
- Plan: Establish source conventions and methodology evidence before targeted edits; add failing cross-pipeline/rank/scale regressions, implement shared boundary/validation changes, verify valid AOP parity and drone spatial contracts, independently exercise real metadata/model safety and assess available matched observations; record unavailable calibration/geometry/held-out-data limitations rather than fabricate them.
- Delivered: `provenance/radiometry-brdf/2026-10-30/README.md`, `scientific_evidence.png`, `validation.json`, `verification.json`, source/acquisition inventory and metadata hashes; shared affine calibration and BRDF validity gates, pinned-kernel parity, actual-entry scale/offset/rank/nodata/interruption regressions. Historical Goldhill corrected pair/model hashes unchanged; no historical library regenerated.
- Next recommended task: P159 source calibration, timestamp/timezone and camera-record recovery, followed by a controlled empirical study; full-cube AOP memory and large-VM throughput remain unbenchmarked.


### P157. Prevent unsupported drone BRDF normalization

- Priority: P0, scientific integrity follow-up from P156
- Status: Prevention implemented under P158: shared physical-unit contract, rank/conditioning/prediction validation, explicit statuses and downstream gates. Goldhill remains unsupported; no guessed calibration or recovery claim.
- Owner: Maintainers
- Scope: Validate source radiometric units/fit-range coverage, effective fitting sample population, matrix rank/conditioning and reference-geometry support. Surface blocked scientific status instead of accepting unidentifiable coefficients and applying extreme per-pixel ratios. Preserve source values and NEON behavior; no guessed source scaling, scientific assumptions or arbitrary caps.
- Evidence: P156 exact Goldhill ablation, 14-pixel red fit and rank-2 matrix, zero-crossing denominator/guard boundary. Topographic-only is a diagnostic, not approved calibration.
- Plan: Confirm units/bands under P149, agree supported drone BRDF policy, add fail-closed regression tests and transparent diagnostics, revalidate/reprocess only affected contributions with source-backed provenance. Inspect other drone flights for the same invalid conditions before promotion.


### P156. Diagnose Goldhill corrected-image red boundary

- Priority: P0, user-directed
- Owner: Codex
- Started: 2026-10-30
- Status: Complete diagnosis: BRDF stage and exact numerical cause isolated; production repair deferred to P157
- Scope: Controlled raw/topographic-only/BRDF-only/combined ablations on the same Goldhill data, inspect correction factors, fit identifiability and input geometry; preserve source and existing processed products. Do not silently change scientific defaults, coefficients, scaling or acquisition metadata.
- Plan: Reproduce production output numerically, identify the stage/condition that creates the boundary, test causal counterfactuals separately, record source hashes and reproducible diagnostics, and report confirmed cause versus remaining scientific choices. Add regression evidence before any production repair.
- Confirmed: BRDF-only recreates stripe; topographic-only does not. Combined full-scene replay matches all 70,832,700 values/masks. At scale 1, the fitter's 0..2 range accepts only 14 red and 13 green pixels of 7,068,376 finite pixels; the exact fitting matrices have rank 2 for 3 parameters, and their reconstructed coefficients match production bit-for-bit. Red observed prediction crosses zero while reference prediction is ~91,740; the guard switches from identity to sampled gains ~57,563..11,742,750, precisely recreating the red boundary. Green reference prediction is negative (bypass) and blue fit is neutral.
- Deliverables/verification: provenance/goldhill-correction-diagnosis/2026-10-30 contains controlled comparisons, exact fitting populations/ranks/coefficients, sampled multiplier reconstruction, code hashes and reproduction scripts. All 66 original Goldhill files remain SHA-256-identical. Eleven synthetic-control/BRDF tests pass; Ruff/docs/whitespace/AI checks run. No production correction code, coefficients, scaling, defaults or Data Store products altered.
- Next: P157 input/fit safety repair, with authoritative source units and scientific policy review under P149. Keep affected radiometry and dependent bulk fits scientifically unapproved; do not guess a rescaling factor or mask the issue with a gain cap.


### P155. Reduce drone translated-polygon extraction overhead

- Priority: P1, follow-up identified during P154
- Status: Not started; does not alter the current three-flight validation contract
- Owner: Maintainers
- Scope: ENVI polygon extraction currently visits full source chunks before polygon filtering and repeatedly creates coordinate transformers/joins metadata. Gordon/Goldhill reveal substantial per-flight table-generation cost and insufficient chunk progress.
- Plan: Profile the existing iterator, reuse per-flight transformers/indexes, skip provably empty windows before expensive row materialization, and expose chunk progress. Preserve exact identities, masks, wavelengths, bounded memory, atomic Parquet writes and source-backed provenance. Verify exact small-fixture parity and large-grid scaling; do not add a normal bulk pixel cache.


### P154. Fully reprocess Gordon, Goldhill and Ruby

- Priority: P0, user-directed
- Owner: Codex
- Started: 2026-10-29
- Status: Complete locally and on Data Store; all three reprocessed, independently validated, bulk summarized, uploaded and readback-verified
- Scope: Reprocess all three original 2023 ExportPackages from source in a fresh output workspace, including correction, translations, polygon extraction, QA, three-flight bulk summaries and separate verified Data Store uploads. Preserve originals and earlier test/historical outputs; carry unresolved P149 scientific provenance cautions.
- Plan: Reuse the tested notebook cells/helpers with an explicit three-flight population, validate exact band correspondence and spatial/record/value/mask conformance per flight, gate bulk on all three, preserve reproducible code/config/evidence and verify uploaded products.
- Runtime findings: Gordon/Goldhill sidecars differ from reflectance only by 1–2 coordinate ULPs; numerical-equivalence checks now allow eight ULPs at all outer corners while rejecting actual shifts and preserving source values. Exact bounded median/p90 QA replaces per-pixel NaN percentile dispatch; synthetic parity and existing QA tests pass. One interrupted Goldhill extraction was quarantined and regenerated. Raster products remain immutable across these retries.
- Completed: 198,309 native records / 1,983,090 values conform; all 12 translated tables retain native identities and 3,569,562 checked values match their rasters. All 274,811,292 whole-grid translation checks pass. Source raster transforms match; five-point diagnostic error is at most 7.51e-9 pixel (rounding). Bulk accepts exactly three flights and creates compact summaries/reports without a normal pixel cache. All 337 manifested remote files, four SHA-256 manifests and three full corrected-raster readbacks verify.
- Deliverables: New Data Store collection field-data/output/spectralbridge_processed/gordon_goldhill_ruby_20261029_v1 with full flight products, bulk outputs and provenance; local products under /private/tmp/spectralbridge-three-flight-reprocess. Compact evidence, corrected overview and reproducible scripts/code patch under provenance/drone-three-flight-reprocess/2026-10-29. Original source/historical collections unchanged.
- Verification: Roundoff/notebook/drone tests (90), spatial/ENVI tests (26), exact QA parity plus drone tests (78) pass; these overlap and must not be summed as distinct cases. Actual independent source/window/table/transfer checks pass, as do Ruff/docs/whitespace/AI freshness. Tested on local macOS, not a fresh Linux container.
- Limits/next: Scientific QA remains caution. Goldhill corrected RGB shows a strong color boundary; review radiometric units, terrain/angular inputs, band 11 and acquisition provenance under P149 before scientific promotion. P156 subsequently confirmed a BRDF fit-range/identifiability and gain-guard failure causing that boundary; correction safety repair is tracked under P157. Existing formulas/scaling/coefficients unchanged. P155 tracks separate extraction performance work. Historical library contributions were not replaced; trace lineage before selective downstream rebuilds. No commit/push performed.


### P148. Diagnose and repair drone spatial integrity

- Priority: P0, user-directed scientific integrity investigation
- Status: Complete locally: actual-source root cause, spatial repair and Ruby recovery validated; historical campaign replacement deferred to provenance review
- Owner: Codex
- Started: 2026-10-29
- Scope: Trace TIFF/H5/ENVI/extraction; preserve sources, NEON conventions, correction science and previous outputs. Add spatial contracts, diagnostics, restart protection and recovery report.
- Confirmed: Retrieved authoritative Gordon/Goldhill/Ruby TIFF/H5 pairs through authenticated gocmd. All 152,672,940 retained-band values match, with no array flip. H5 map-info writes signed negative Y size and WGS84 despite north-up NAD83 TIFFs; old export reproduces north-going EPSG:32613 placement. Independent legacy membership replay retains 115/2494 correct pixel/polygon pairs at Goldhill and 0/2399 and 0/9514 at Gordon/Ruby. Historical tables themselves were unavailable; a separate older upstream corrected product has different, spatially correct placement and is not automatically implicated.
- Repair: Reject unsupported affine/ambiguous H5 geometry; preserve precision and marked TIFF corner semantics, drone ENVI conventions and standard WKT. Refresh affected indexes, spectra, translated selections and merges; gate campaign cache reuse and preserve unchanged enrichment. No correction formulas, coefficients, original files or NEON export defaults changed.
- Verification: 195 targeted tests pass in the recorded final ordering; Ruff, documentation links, whitespace and AI-transparency freshness checked. Initial 12-case regression module failed 11 cases before production edits. Tests cover geometry, masks, CRS, ancillary alignment, identity/labels, translation, windows, old-cache invalidation and changed/unchanged restart behavior. Installed-smoke drone fixture now uses valid positive ENVI pixel sizes; no distribution build/publication or release matrix run.
- Production: Full Ruby recovery uses an explicit first-ten-band reference only after exact source/H5 equality proof; original eleventh channel is untouched/unclassified. Existing correction and all four translation plans run; all recovered grids have zero coordinate displacement. All 22,481 retained rows match source membership/labels; 224,810 table values match corrected raster; all 36,514,800 translation checks have zero finite-value/mask mismatches. Unchanged rerun reuses every tracked product. Missing terrain accounts exactly for the existing correction's 30,171 excluded pixels; no source NoData is filled. QA rendering completes with scientific caution, not blanket scientific approval.
- Deliverables: docs/dev/drone-spatial-integrity-investigation.md, scripts/diagnose_drone_spatial_integrity.py, tests/test_drone_spatial_integrity.py and the compact hashed packet under provenance/drone-spatial-integrity/2026-10-29, including real before/after and three-flight figures, numerical tables, reproduction/recovery scripts and access records.
- Limits/next: Resolve band 11, manifest/package date mismatch and terrain coverage before promoting recovered products. Trace historical library lineage, then rebuild affected flight contributions and downstream analyses; do not invalidate unrelated NEON or older independently corrected products. Gordon/Goldhill recovery was subsequently completed and independently verified under P154; historical campaign/library replacement remains deferred. Follow P149; separate test-order issue retained as P150. No remaining local spatial-implementation blocker, commit, upload or publication.

### P149. Resolve drone source provenance before promoting spatial recovery

- Priority: P1, follow-up identified by P148
- Status: Not started; requires authoritative sensor/export and acquisition provenance
- Owner: Maintainers
- Scope: Identify the unexplained eleventh TIFF channel; reconcile Ruby package date 2023-08-14 with manifest acquisition 2023-08-16 18:53:18 UTC; review original terrain coverage and actual historical library inputs before scientific promotion.
- Plan: Obtain original sensor/export/time evidence without guessed band definitions or timestamps. Preserve originals; approve a supported input and per-flight recovery plan; validate then replace only affected library contributions and rerun dependent analyses.
- Evidence: P148 real-source packet and investigation report. Spatial/arithmetic conformance is established for the explicit ten-band Ruby experiment; physical radiometric/field accuracy is not independently validated.
- P154 follow-up: Full three-flight reprocessing exposes a strong Goldhill corrected-RGB color boundary. Preserve QA caution and inspect original radiometric scaling, terrain/angular inputs and acquisition metadata before promotion; source H5 reflectance attributes are empty and TIFF units unspecified (scale 1/offset 0). Spatial/full-value conformance does not establish radiometric validity. Source/corrected display comparison and review record are in provenance/drone-three-flight-reprocess/2026-10-29.

### P150. Isolate Parquet-export test dependency shims

- Priority: P2, pre-existing test isolation issue observed during P148 verification
- Status: Not started; no unrelated test-harness cleanup performed in P148
- Owner: Maintainers
- Scope: tests/test_parquet_export.py mutates shared import/module state; placing it before installed-smoke tests can leave pyarrow without lib or interfere with lazy pipeline imports. Isolated runs and the final 195-test ordering pass.
- Plan: Reproduce both recorded orders, scope/restore dependency stubs and package paths, and verify the same tests independently of collection/execution ordering. Do not change production spectral-library behavior to compensate for test state.

### P153. High-resolution visual results poster (recovered P147 identifier collision)

- Priority: P0, user-directed
- Status: Complete locally: explicit three-input-stream revision
- Owner: Codex
- Started: 2026-10-27
- Scope: Curate the existing manuscript synthesis into a 36 x 48 inch vector PDF poster; retain scientific caveats and source lineage without new analyses.
- Plan: Preserve vector plots, add poster typography and a concise reading guide, render and inspect, verify PDF dimensions/text and source fingerprints, regenerate AI transparency.
- Completed: 36 x 48 inch portrait poster at output/pdf/results_poster/SpectralBridge_Results_Poster.pdf with six unchanged vector manuscript panels, source attribution and synthetic/field-validation caveats. Preview and reproducible builder/source-hash manifest included.
- Verified: One-page dimensions, extracted caveat text and figure/title bounds pass; complete Poppler render visually inspected without clipping or overlap. AI transparency regenerated. No scientific computations or package changes.
- Revision scope: Replace dense analytical panels with annotated visible/infrared views of the available real flightline. Preserve original poster; use display-only contrast and explicit same-flight labels, with no new scientific claims.
- Revision completed: SpectralBridge_Flightline_Poster.pdf uses three native-resolution visible/NIR/SWIR views of the available real R10C flightline, with large plain-language headings, same-location markers, road annotation, flightline definition and explicit false-color explanation. Prior analytical poster preserved.
- Revision verified: One-page 36 x 48 inch dimensions, caveat extraction, text bounds and complete rendered visual inspection pass; original source/header SHA256, selected wavelengths, display stretches and native dimensions recorded. No scientific rerun or package changes.
- Current revision: White background, package-first explanation of processing/correction/sensor products/export/QA and separate NEON, drone, bulk and library entry points. Reuse real flight imagery with explicit illustrative labels; preserve prior PDFs.
- Package revision completed: SpectralBridge_Package_Poster.pdf uses a white background, two real annotated flightline views, four core function cards, separate NEON/drone/bulk/library entry points, restart/provenance benefits and documentation links. Earlier PDFs preserved.
- Package revision verified: 36 x 48 inch one-page PDF, source/doc-aligned function labels, caveat extraction, page/card text bounds and full-page rendered visual inspection pass. Build, source hashes and QA notes recorded; AI transparency regenerated. No package behavior or scientific results changed.
- Current visual revision: Retain white background and two real flightline views; replace text cards with saved category spectral curves and a configured sensor-band weighting diagram, with brief novice annotations and a compact core-workflow ribbon. Preserve prior PDFs and analytical results.
- Visual revision completed: SpectralBridge_Visual_Poster.pdf retains two real annotated flightline views and adds saved category median/IQR spectra, an evergreen spectrum and configured Gaussian sensor-band profiles as vector graphs. Four-step package ribbon replaces verbose cards. White background and earlier posters preserved.
- Visual revision verified: One-page dimensions, graph/function/caveat extraction, text bounds and full-page Poppler visual inspection pass; source/configuration hashes and reproducible builders recorded. AI transparency regenerated. No scientific fitting, corrections or package behavior changes.
- Three-stream scope: User confirmed NEON flightlines, local drone imagery and completed flightline products. Add prominent three-route diagram and preserve flightline views/graphs; clearly separate bulk inputs from image processing.
- Three-stream revision completed: SpectralBridge_Three_Streams_Poster.pdf prominently identifies the three user-confirmed input streams with colored cards, distinct route descriptions and arrows to a workflow-output catalogue. Bulk explicitly skips new download/correction. Flightline views, vector spectral graphs and white background retained; earlier PDFs preserved.
- Three-stream revision verified: One-page 36 x 48 inch dimensions, three stream labels, bulk bypass/caveat extraction, text bounds, Ruff and full-page Poppler visual inspection pass. Source/configuration hashes and reproducible build recorded; AI transparency regenerated. No package or scientific results changed.
- Next: Print/share the three-stream visual poster at actual size. No blocker.



### P152. Validate clean cloud notebook on one real drone flight

- Priority: P0, user-directed
- Owner: Codex
- Started: 2026-10-29
- Status: Complete locally: real Ruby notebook download/producer/bulk/report/upload/readback and restart pass
- Scope: Restore the missing spatial prerequisite conservatively, then execute the notebook workflow on a separate Ruby test population through download, producer, bulk, summaries, checksummed upload and restart validation. Keep original source collections read-only; test outputs use a dedicated namespace. A single flight is integration evidence, not complete-campaign or field calibration evidence.
- Plan: Read source/tests, add spatial regression before repairs, run actual flight in fresh storage, record numerical spatial/table checks and transfer evidence, fix discovered notebook defects, run focused tests and regenerate transparency.
- Completed: GitHub Desktop stash restored/reconciled with backups and exact restored-byte checks, then removed; upstream scale-factor rollback retained. Notebook gains explicit labeled test-population selection, current GoCommands JSON listing, content-preserving source refresh and concise report output. All seven notebook code cells pass on real Ruby; 22,481 rows / 224,810 values conform, zero spatial displacement, and all 36,514,800 translation checks pass. All 155 manifested remote files match inventory, four manifests match SHA-256, and full corrected raster readback matches. Restart preserves 26 scientific products/checkpoints and timestamps; two run audits refresh normally.
- Verification: Focused drone/producer/notebook suites and NEON/ENVI/installed-artifact checks pass, Ruff/docs/whitespace/transparency checked. Final notebook/helper source checks pass; clean-base code patch reconstructs nine exact hashes. Evidence and reproduction scripts under provenance/drone-cloud-integration/2026-10-29.
- Limits/next: Tested locally on macOS with real Data Store transfers, not a Linux container or fresh install. QA remains caution; resolve P149 source provenance before scientific promotion. Transfer the tested repaired checkout (or apply the archived patch to its clean recorded base) to the cloud container, then use TEST_PACKAGE=None and a new run ID for the full two-year campaign. No commit/push performed.


### P151. Clean 2023/2024 drone cloud notebook

- Priority: P0, user-directed
- Owner: Codex
- Started: 2026-10-29
- Status: Complete locally; spatial prerequisite recovered and full real-flight integration validated under P152
- Scope/plan: Add new root notebook and tested support helper for known CyVerse roots, explicit TIFF/H5 band verification, individual processing, complete-campaign bulk gate, and checksum uploads. Preserve originals and existing notebooks.
- Resolved blocker: Spatial prerequisite recovered from the GitHub Desktop stash during P152; startup guard retained. No unresolved implementation blocker.
- Authoring verification before P152: Seven offline tests pass (exact band/grid preservation and stable restart timestamp, reflectance/view/terrain rejection, JSON inventory and completeness gates, upload checksum flags/symlink rejection, clean executable notebook cells); Ruff and docs links pass. Actual Ruby source preparation passes and bulk discovery resolves the temporary flight link. No campaign or uploads launched.
- Deliverables: Drone_2023_2024_Cloud_Production.ipynb, scripts/drone_cloud_workflow.py, tests/test_drone_cloud_workflow.py, nearest production documentation.
- Next: Deploy the tested repaired checkout with this notebook/helper to the cloud container; review configuration and run. P149 scientific source-provenance questions remain unresolved. See the real integration evidence in P152.


### P147. Aashish campaign notebooks (YELL full + WREF/YELL half)

- Priority: User-directed
- Status: Completed
- Owner: Cursor Agent
- Started: 2026-10-26
- Goal: Add six CyVerse campaign notebooks modeled on `cibele-04.ipynb`.
- Outcome:
  - `archive/notebooks/campaigns/aashish-01.ipynb` … `aashish-06.ipynb`
  - Notebook 01 is full-flight polygon extraction (`YELL_t02`).
  - Notebooks 02–06 are half-flight polygon extraction
    (`split_across_track=True`).
  - Upload/delete cells use the matching base folder.
- Blockers: None.
- Next recommended task: Run on CyVerse after `git pull`.

### P146. Coworker PDF of new IES endmember analysis

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-22
- Scope: Curate completed P145 results into a human-readable illustrated PDF, explain fraction RMSE and readiness, preserve sealed analytical packets and original inputs.
- Plan: Reuse verified figures and tables; build a reproducible PDF; render every page and inspect; verify text, source hashes and generated transparency.
- Completed: Eight-page coworker PDF at output/pdf/ies_endmember_update/SpectralBridge_New_Endmember_Analysis.pdf, with seven existing scientific figures, method explanations, category tradeoffs, RMSE interpretation and independent-field-validation requirements. Reproducible build, source hashes, layout bounds and validation recorded in provenance/ies-coworker-report/2026-10-22/v1/.
- Verified: All eight pages rendered and individually visually inspected; PDF text/page/figure-lineage checks, eleven source hashes, 27 layout bounds and Ruff pass. AI transparency regenerated. Prior analyses unchanged.
- Next: Share report and freeze a candidate library/category objective for independent measured-cover validation. No new fitting, blocker, commit or deployment.


### P145. Compare IES endmembers and revised category readiness

- Priority: P0, user-directed
- Status: Complete locally; four exhaustive cells, paired diagnostics, illustrated report and numerical/visual validation complete
- Owner: Codex
- Started: 2026-10-22
- Scope: Read new supplied arrays/selected CSV in place; compare 501 new references with 603 previous references. Separate selection effects from merging herbaceous/shrub and splitting bare/rock from dead. Preserve P144 work, original data and prior sealed packets.
- Completed: Versioned comparison at provenance/endmember-quality/2026-10-22/ies-comparison-v1/ with portable IES_COMPARISON_REPORT.html/Markdown and eight figures. Verified the new 501-member array/CSV/class alignment and one-based exported CSV source rows; compared against 592 label-eligible previous references (11 of 603 mixed/unspecified-background references excluded explicitly). Excluded the union of 540 selected parent IDs, yielding 3,904 observed curves/3,021 IDs and 568 synthetic targets in eight disjoint six-parent bundles. Crossed old/new references with original/revised labels; all four one-to-three-category model populations exhaustively searched using unchanged checkpointed kernels.
- Findings: New references improve shared-four-component synthetic fraction RMSE with original labels: ridge 0.2834 to 0.2583; exhaustive MESMA 0.3513 to 0.3133. Revised labels further improve new-library MESMA to 0.2954, but ridge raw common-component predictions are invariant; the 0.2583/0.2596 projected score difference comes from constraint geometry. All four paired selection comparisons favor new references under conditional eight-bundle intervals. Typical spectral coverage improves while original-label nearest-reference recall falls 59.3% to 56.0%. Dead-material MESMA error 0.2915 remains above the 0.2780 no-spectrum baseline. Equal-atomic-count ridge controls shrink the selection gain; no intrinsic IES/method superiority claimed.
- Verified: Seven input fingerprints, observed identity-weighted coverage, 12 prediction sets, all 25 class sets per exhaustive cell, direct spectral reconstructions, category/domain errors, eight paired comparisons, 699 stored convex-hull witnesses, oracle predictions and two aligned label-array options verified independently. Twenty-seven focused synthetic/kernel/transparency tests, Ruff, docs links, whitespace and nine AI-transparency freshness outputs pass. All eight figures reviewed; desktop/mobile HTML checks show eight loaded images and no page overflow. All 34 files of the prior collaborator briefing remain byte-identical; no scientific package/default or prior packet changes.
- Limits/next: Internal whole-archive comparison, not selection-blind/held-site/field validation. Scores use a new common target/recipe and must not be directly substituted for older 360-target scores. Proposed labels trade herbaceous/shrub resolution for dead/bare resolution; unknown mixed backgrounds are not guessed. Freeze the chosen library/label goal, then validate on independent measured fractions and matched footprints with verified units/purity. No blocker, commit or deployment.


### P144. Concise collaborator scientific briefing on researcher-assigned PFTs

- Priority: P0, user-directed
- Status: Complete locally; final PDF visually inspected and evidence checks pass
- Owner: Codex
- Started: 2026-10-22
- Scope: New approximately 11-page figure-led PDF around separability, identifiability and abundance, using researcher cover_category only. Render from completed compact results; no new model fits, raw-library copy or scientific reruns; preserve earlier reports/packets.
- Completed: New 11-page, nine-figure collaborator briefing at output/pdf/pft_scientific_update/SpectralBridge_PFT_Scientific_Update.pdf. Uses researcher cover_category throughout; trace ensembles, matched pair/wavelength effects, held-polygon/site recognition, confusion, selected-reference coverage/ambiguity, equal-candidate synthetic recovery and completed exhaustive MESMA. Preserves old reports, synthetic versus field distinction, sparse/dense priors, whole-library selection and unresolved units. Builders, narrative, PNG/SVG figures, source/function map, 55-claim ledger, SHA/date/environment and visual review are in provenance/pft-scientific-update/2026-10-22/v1/.
- Verified: Every final page rendered with Poppler and individually inspected; no remaining layout defects. Independent compact-table validation reproduces 55 numeric claims, verifies 20 sealed sources and 9 figure pairs, checks PDF bounds/headings/labels and proves six earlier reports unchanged against the source revision. Nine focused report-claim/transparency tests pass; Ruff, docs links and all nine AI-transparency freshness checks pass. No raw-library copy/scan, model refit, statistical rerun, scientific package change or full-suite rerun.
- Limits/next: Findings apply to the sampled retrospective categories across three sites/four site-year cells; the summary is not new field validation. Next scientific priority is contemporaneous independent field fractions aligned to sensor footprints, verified physical units and endmember purity, followed by blind regional/year validation. No blocker for sharing this briefing; no commit or deployment performed.


### P143. Repair Python 3.10 TOML and optional quantile CI failures

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-19
- Scope: Python 3.10-compatible TOML parsing for tests and conditional backport test dependency; guard the genuine boosted year/site fitting test when quantile-models is unavailable. Preserve ordinary cohort tests and scientific code.
- Completed: TOML test import falls back to tomli on Python 3.10; tests/dev extras declare the backport only below Python 3.11. Only the real year/site boosted-fitting test checks the optional XGBoost dependency; ordinary cohort/date tests remain active. Added subprocess regression proving three cohort tests pass and exactly one fitter skips when XGBoost is blocked; documented test extras in tests/README.md.
- Verified: Real Python 3.10.16 combined slice: 9 passed, 1 expected fitting skip; native installed-XGBoost focused slice: 10 passed. Full non-network/non-browser suite with branch coverage: 766 passed, 7 skipped, 2 deselected, 30 warnings in 209 seconds; combined coverage 68.45% exceeds the 45% gate. Conditional markers select tomli for 3.10 and exclude it for 3.11+. Ruff and generated API/AI freshness pass. No package implementation or scientific behavior changed.
- Next: Rerun the normal GitHub Python 3.10/3.11/3.12 matrix; the final unit gate should follow the corrected job outcomes. No core dependency expansion, gate bypass or deployment.


### P142. Repair optional-analytics collection and browser CI regressions

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-19
- Scope: Guard optional analytics imports during lite collection; align browser assertions with the generated API and current scientific page titles. Preserve package behavior, scientific outputs and historical evidence.
- Completed: Added existing optional-analytics importorskip convention before imports in the three failing modules; added subprocess regression that blocks sklearn and checks all three module skips. Browser smoke now checks generated API heading, callable link, canonical target and real signature instead of obsolete HTML wrapper; science titles and canonical API cross-link assertion match current documentation. No package or scientific behavior changes.
- Verified: Entire lite run with sklearn explicitly blocked: 3 passed, 11 skipped, 698 deselected, zero collection errors. Installed-analytics focused slice: 11 passed. Actual full tests/test_docs_playwright.py against a strict local build: 2 passed, including all navigation/science assertions. Ruff, generated API/AI freshness, built links/anchors/assets (zero errors), and all 379 rendered signatures/defaults pass. Verbatim pasted logs retain their original whitespace in PROMPT_LOG.md.
- Next: Rerun the normal GitHub CI jobs; no additional dependency added to core/lite and no deployment or historical packet changes.


### P141. Complete source-derived API reference

- Priority: P0, user-directed
- Status: Complete locally; advanced API limitations explicitly reported
- Owner: Codex
- Started: 2026-10-19
- Audit: 131 Python modules; 432 non-underscore functions, 116 non-underscore classes, 289 non-underscore methods; 125 functions/classes lack docstrings. Counts include implementation helpers, not a stability declaration.
- Scope: Source-derived API inventory, explicit audience/maturity classifications, structured public docstrings, generated glossary and module entries, first-class navigation, workflow cross-links and coverage/example/rendering checks. Preserve signatures, algorithms and historical packets.
- Completed: First-class API Reference using existing MkDocs/mkdocstrings; source-derived inventory of 132 modules and all definitions/exports/fields/methods; 493 canonical public/advanced functions/classes across eight task areas, 102 generated module pages, 30 package exports, structured source docstrings for 84 primary public functions/classes and 90 public class members, documented inputs/defaults/units/outputs and checked examples. Fifty-five public-looking implementation details remain flagged in the inventory. Added source/reference and rendered-signature checkers, workflow links and CI freshness/coverage gates.
- Verified: 75 targeted tests pass; 379 rendered module-function signatures/defaults match source; Ruff, strict MkDocs, source and rendered links/anchors/assets, all generated freshness checks pass. Eighteen representative desktop/mobile renders have no broken article images or page overflow. Existing executable ASTs unchanged in all 131 original modules; 1,053 prior scientific/formal manifest entries unchanged. One docstring-only exports package marker fixes static collection.
- Limits/next: Advanced helpers retain maturity and detailed-contract limitations; three hash-pinned advanced definitions use explicitly attributed reference summaries without modifying their source. Initial audit and current implementation/limitations report are in docs/api/audit.md and linked JSON records. Existing polygon compatibility deprecation warning remains. No algorithm, scientific default, pipeline output, historical manifest, release or deployment changes. Use normal site deployment; API design promotion and advanced contract expansion remain recommendations, not silently changed exports.


### P140. Automated AI transparency history and evidence figures

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-19
- Scope: Extend the existing generated statement with maintainer-reported GPT-3.5 history, reproducible multi-label tool/workflow/validation mentions, evidence limitations and public entry links. Preserve historical publication packets.
- Completed: Existing generator now publishes maintainer-reported GPT-3.5 history, three overlapping prompt-mention figures (workflows/tools/validation), matching rules and historical context in schema-v2 JSON, captions separating requests from execution, and homepage/README links. All nine generated files remain covered by existing CI freshness checks.
- Verified: Seven focused tests pass; Ruff, documentation links, strict MkDocs and generator --check pass. Four desktop/mobile browser renders have no broken article images or horizontal overflow; full transparency-page render inspected.
- Limits/next: Prompt mentions do not establish actual tool calls, successful validation or human approval. Early history is explicitly attributed to maintainers. Historical audit packets remain unchanged; publish through the normal website deployment workflow.


### P139. Final publication editorial audit

- Priority: P0, user-directed
- Status: Editorial audit complete locally; publication remains blocked by recorded human/release decisions and P133 disposition
- Owner: Codex
- Started: 2026-10-19
- Scope: Official current requirements, reader-facing organization, citation/authorship/metadata comparison, safe editorial corrections, exact artifact/site/paper checks and explicit human publication blockers. Preserve science, licensing and historical provenance.
- Plan: Inventory/surface map before editing; verify external standards; record human-only decisions; fix evidence-backed prose/links/findability; build and inspect exact artifacts, paper and site; deliver root audit/blocker/human-decision files plus machine-readable evidence.
- Completed: Root PUBLICATION_READINESS_AUDIT.md, PUBLICATION_BLOCKERS.md, HUMAN_DECISIONS_REQUIRED.md and publication_readiness.json plus dated provenance/publication-editorial/2026-10-19/v1 evidence. Shortened PyPI-safe README; corrected unavailable-PyPI source install instructions, stale manuscript prose, contribution tags/paths and citation status; added Changelog URL and issue/PR templates; improved examples/provenance indexes and exhaustive-MESMA findability; retained existing navigation.
- Verified: Current official requirements; 115 docs pages; 166 main/SI references and 52 DOI records; all 12 paper/SI authors, eight checksum/public-name-compatible ORCIDs; current/conditional CFF schema; 749 broad tests pass, 7 skip, 2 deselected; Ruff, strict site, links, generated freshness, exact wheel3.10/3.11/3.12 and sdist3.10 smokes/dependency checks; actual distribution README rendering; fresh official ten-page JOSS PDF; 24 site renders; 1,861 protected historical/formal files unchanged.
- Limits/next: Canonical software authorship/consent, funding/sponsor/COI, final human AI declaration, public reviewed release/archive and rights attestations remain human decisions. P133 axis/extraction findings remain in source and need focused disposition before unqualified stable-release claims. P138 science scale gate remains separate. No package implementation/science/proof changes, historical regeneration, commit, tag, upload or submission. Final candidate bytes retained under ignored dist/publication-editorial-2026-10-19; root audit links exact evidence and residual limitations.

### P138. Stable-stage promotion and abundance information experiment

- Priority: P0, user-directed
- Status: Audit recorded; awaiting authoritative source-scaling information under user stop rule
- Owner: Codex
- Started: 2026-10-19
- Scope: Audit main, classify existing/reusable/analysis-only functionality; promote reference diagnostics and safe streaming MESMA; new fixed-parent spectral-information experiment and scientific website integration, subject to explicit scientific gates.
- Plan: Audit and historical/source hash verification first; document A–E implementation classification and frozen-design plan; resolve authoritative source scaling before package promotion, experiment or result integration, as required by attachment section 15.
- Blocker: Canonical input_identity.json and foundation.json explicitly report unresolved absolute reflectance scale; merged source has no schema metadata or scale/unit columns, compact tables only pandas schema metadata. No multiplier or offset will be guessed.
- Verified: 1,039 unique historical files across four sealed manifests and seven canonical numerical source hashes match; source and paired compact identities agree. 49 existing targeted API/mixture/endmember/scientific-integration cases passed, with one existing colormap warning; scoped Ruff, documentation links, transparency and audit hashes pass.
- Deliverables: New provenance/abundance-information/2026-10-19/v1 contains current-main/source metadata audit, A–E implementation classification, frozen-design proposal, planned configuration, claim registry and explicit validation/limitations. No promoted functionality, new science fitting/figures, website result integration or release claim.
- Resume: Obtain source-linked corrected NEON/OLI units and scaling records (or explicit user revision of the source-scale stop condition), verify preflight gate, then implement/test promoted APIs and frozen-parent feature-budget experiment. No sealed artifact regeneration. Full tests, strict site/package builds and scientific result/render checks remain for resumed implementation.

### P137. Exhaustive selected-library MESMA benchmark

- Priority: P0, user-directed
- Status: Complete locally; exhaustive search and numerical/report verification passed
- Owner: Codex
- Started: 2026-10-19
- Scope: Stream all one-to-three distinct-category models from the fixed 603 references over the unchanged 360 synthetic targets; preserve P136 evidence and compare spectral and fraction errors.
- Plan: Add an analysis-only bounded-memory solver with atomic composition checkpoints and input/code fingerprints; regression tests and independent affine-solver checks; pilot timing then complete search; compact comparison tables and illustrated human report.
- Progress: Streaming analysis-only solver implemented; 23 targeted tests passed. Twelve-target full-library pilot completed in 22.1 s; independent direct-geometry enumeration of all 16,918,447 models for target 30 agrees. Full 360-target search is running with atomic class-set checkpoints under exhaustive-v1/full_checkpoints.
- Completed: Full 360-target search evaluated 6,090,640,920 target/model combinations in 364.3 s; 25 atomic checkpoints, portable illustrated HTML/Markdown report, four PNG/SVG figures, source/code fingerprints and compact paired/category/domain tables saved under exhaustive-v1.
- Findings: Mean spectral RMSE fell 78.7% (.003721 to .000792), but fraction RMSE rose from .3215 to .3336; 156 targets improved and 203 worsened. Paired eight-bundle descriptive 95% range for the fraction-RMSE difference [-.0055,+.0289] includes zero. No general worsening or field-accuracy claim.
- Verification: 23 targeted tests, all 360 reconstruction/class aggregation/constrained-optimizer checks, direct-affine weight checks, independent full enumeration for target 30, 12 pilot/full agreements, exact checkpoint reuse and 53 prior packet file hashes passed. Four figures and desktop/mobile HTML reviewed; scoped Ruff, docs links and code whitespace pass. macOS optional time resource counters unavailable; internal numerical timing recorded.
- Remaining/next: No implementation blocker. Whole-library selection remains an internal diagnostic; freeze library for independent complete-fraction targets or reselect within training-only identity/domain splits. Exhaustive random-library controls and unrestricted near-optimal fraction envelopes are separate future experiments. No production solver/pipeline behavior changes, commit or publication.

### P136. Test supplied undarkened OLI endmember selection

- Priority: P0, user-directed
- Status: Complete locally; internal endmember diagnostics, controls and report verified
- Owner: Codex
- Started: 2026-10-19
- Scope: Read supplied arrays/603 selection indices in place; recover verified row metadata where possible; evaluate coverage, class confusion, redundancy/ambiguity and supported synthetic fraction recovery against matched controls. Separate descriptive fixed-library tests from independent validation; preserve previous evidence.
- Plan: Verify array/label/index contracts and exact source alignment; clarify index base and selection/holdout provenance; run bounded identity-aware diagnostics and tested numerical methods; generate interpretable plots, compact tables and a source-linked human report.
- Verified: 85,706 finite seven-band curves, five recorded categories, 603 unique valid indices; labels align exactly with the original polygon table and scaled spectra agree within 7.46e-8 maximum absolute error. Source IDs/acquisition dates recoverable. Zero/one-based interpretations overlap at only 26 selected row indices; 367 versus 393 polygon identities, so convention materially changes the experiment. Reproducible input_audit.json/preflight.py saved under provenance/endmember-quality/2026-10-19/v1.
- Confirmed: User confirms zero-based spectral columns; numeric classes 1–5 map to recorded names; selection used the whole library. Therefore all tests are internal fixed-library diagnostics, not selection-blind external validation.
- Completed: 2026-10-19. Versioned packet provenance/endmember-quality/2026-10-19/v1 contains a portable illustrated HTML report, Markdown, six PNG/SVG figures, source/index metadata, 60 matched random controls, 223 cross-category numerical certificates, 360 synthetic targets from eight disjoint parent bundles, screened-MESMA search sensitivities, dense/sparsity-matched priors and known-parent oracle. Numeric class mapping 1–5 and zero-based spectral indices are distinct.
- Findings: Selected nearest-reference BA 59.4% versus parent-matched random mean 55.6%, but within-category nearest-reference RMSE 30% larger; stricter flight-matched controls retain the trade-off. 223/603 (37.0%) selected spectra admit other-category convex-mixture matches. Screened MESMA fraction RMSE .322 improves on a constraint-matched sparse prior .345, but not the dense prior .304. These priors have different objectives/output constraints; no blanket method/library rejection follows.
- Verification: 16 synthetic/control tests passed; independent replay of all 4,261 target-coverage rows, 223 certificates and 1,800 screened model reconstructions; 12 targets independently optimized by affine face enumeration; analytic dense/sparse prior difference checked. All 1,053 prior owned files preserved, original inputs unchanged. Six figures and desktop/mobile report reviewed; scoped Ruff/transparency and code whitespace checks pass (verbatim prompt trailing blank preserved).
- Remaining/limits: No implementation blocker. Selection used the whole library, so these are internal diagnostics, not selection-blind validation. Full 16.9-million-model MESMA not run; broad convex-hull ambiguity differs from three-component MESMA; near-fit/bootstrap summaries are conditional, not field uncertainty. Next: obtain selector/objective and reselect inside training-only identity/site folds or collect independent frozen-library targets; field abundance still needs independent fractions. No production/package changes, historical refits, commit or publication.

### P135. General analysis APIs and scientific website integration

- Priority: P0, user-directed
- Status: Complete locally; generic methods, examples and scientific website verified
- Owner: Codex
- Started: 2026-10-17
- Scope: Harden composable general spectral difference, recognition/information and synthetic fraction methods; reuse existing kernels; extend existing Spectral Library website with validated science and formal insights. No pipeline refactor, historical refits or production audit fixes.
- Plan: Classify existing/new/analysis-only capabilities; implement strict generic wrappers and missing methods; synthetic tests and runnable example; evidence-linked website pages/figures; focused regression, example, docs build/link and rendered-page verification.
- Completed: 2026-10-17. Twelve generic library_analysis entry points reuse existing solver/statistic/selection kernels; strict identity/domain/nested validation, explicit parent provenance, candidate ambiguity, raw/projected ridge and library capacity controls. Four science pages added, existing sensor/abundance/API pages expanded; eleven validated figure assets reused with hashes; offline script/notebook and practical integration report.
- Verification: 87 targeted tests passed (one existing colormap deprecation warning); five website examples and notebook cells executed; strict MkDocs and local links pass; nine desktop/six mobile routes rendered/reviewed without broken article images or horizontal page overflow; canonical headline values and all 1,053 prior owned packet files verified unchanged. Scoped Ruff, transparency and whitespace pass.
- Remaining/limits: No integration blocker. This is local source/documentation work, not a published release or deployed website. No historical refits, production fixes, new theorems or provenance reorganization. Next: P133 source-impact audit/production fixes and independent field validation; optional bounded unmixing capacity experiments remain future work.

### P134. Human-readable illustrated formal verification report

- Priority: P0, user-directed
- Status: Complete locally; report and verification packet reviewed
- Owner: Codex
- Started: 2026-10-16
- Scope: Explain existing formal work to remote-sensing scientists in a polished illustrated PDF and Markdown with independent vector figures, source/figure manifests and readable tables. No new theorems or scientific refits unless an explanation reveals a missing result.
- Plan: Inspect all formal modules and referenced Python/evidence; rebuild/audit proofs and conformance; generate explanatory figures and evidence-linked narrative; render/review every page and verify all proved labels and empirical values; preserve prior packets.
- Completed: 2026-10-16. 28-page PDF and Markdown; 15 coded PDF/SVG/PNG illustrations; tables, manifests and reproducibility instructions.
- Verification: Lean build, 106-declaration axiom audit and 13 conformance/audit tests passed. Empirical values and proof references checked; all 28 pages visually reviewed; 940 preceding scientific files preserved; Ruff, transparency and whitespace pass.
- Remaining/limits: No report blocker. No new theorems, production changes or scientific refits. Next: P133 repairs and historical impact assessment. One operational build-log hash refresh recorded; report separately sealed.

### P132. Lean 4 mathematical specification and adversarial implementation bridge

- Priority: P0, user-directed
- Status: Complete locally; Lean/mathlib mathematics, conformance bridge and adversarial audit verified
- Owner: Codex
- Started: 2026-10-16
- Scope: Separate Lean 4/mathlib layer for actual sensor, correction, mixture and estimator mathematics; explicit assumptions and proof statuses; deterministic Python conformance examples. Preserve scientific outputs.
- Plan: Audit implementations/configuration/tests/evidence; write traceability; pin Lean/mathlib; prove supported mathematics and counterexamples; check bridge examples; document limitations and discrepancies.
- Completed: 2026-10-16. Separate formal/ project pins Lean/mathlib v4.24.0. Actual-code traceability, 106 checked theorem declarations, finite rational/Python bridge, scientist-facing claims/assumptions/status/translation tables and implementation audit. Linear/affine preservation, normalized/epsilon response, simplex/projection, information loss, ideal FCLS, finite tolerance search, centered ridge minimizer and conditional pipeline recovery are distinguished from empirical claims.
- Verification: Complete lake build and all-theorem axiom audit passed (standard foundations only); 13 conformance/audit tests and 21 existing focused tests passed. Source/config/test hashes match; all 940 preceding packet files unchanged. Ruff, transparency, local links and whitespace pass.
- Remaining/limits: No formal-layer implementation blocker. General Python sorting/active-face/IEEE equivalence, full correction/geometry correctness, native-sensor coefficient transfer, purity and independent field fractions are not proved. No scientific outputs, algorithms or coefficients changed; no commit/publication. Next recommended task: P133 production discrepancy fixes with source-provenance impact audit.

### P133. Resolve production discrepancies exposed by the formal audit

- Priority: P1
- Status: Planned; not modified in formal-only P132
- Scope: Replace brightness band-axis inference with an explicit contract; make polygon extraction windows disjoint and assert unique raster/pixel identity; explicitly import pyarrow.parquet in its lazy helper. Review zero/near-zero SRF normalization/masking, optional brightness axis inference and rounded wavelength metadata.
- Evidence: formal/IMPLEMENTATION_AUDIT.md; 3×3 extraction fixture emits 15 rows for 9 unique pixels; (7,2,3) brightness fixture selects a spatial axis. Deterministic tests preserve current counterexamples separately from expected-correct behavior.
- Required before scientific regeneration: Identify which historical products used affected paths, quantify impact without modifying originals, implement focused fixes/tests, and make a provenance-backed decision about new versioned outputs. These findings do not by themselves establish that the supplied historical library was affected.
- Next: Fix explicit axis handling and disjoint extraction windows; revise audit tests/status after reviewed corrections. Do not silently replace existing scientific outputs.

### P131. Primary manuscript synthesis figure

- Priority: P0, user-directed
- Status: Complete locally; six-panel manuscript figure and reproducibility packet validated
- Owner: Codex
- Started: 2026-10-16
- Scope: A single coherent A-F science figure, spectra through separability, recognition/transfer, synthetic fraction calibration and matched-library/ambiguity limits. Reuse validated numerical products without analysis refits; preserve all sealed evidence.
- Plan: Read report and source tables; assemble traceable panel data; compare equal/asymmetric layouts at manuscript width; render/review/revise vector PDF/SVG and >=600 dpi PNG; validate every annotation, source checksum and reproducibility. Supply caption, plotting script, manifest and source README.
- Completed: 2026-10-16. Vector PDF/SVG and nominal 600 dpi PNG, narrative caption, plotting scripts, panel CSV bundle, source manifest and README. Compared balanced/asymmetric layouts and reviewed final print-size and detailed renders.
- Verification: Five focused tests; independent A–F reconstruction and nine annotations; all 903 previous owned files unchanged; zero embedded raster images; byte-identical export rebuilding with original data/cache access denied; scoped Ruff, transparency and whitespace checks.
- Remaining/blockers: No implementation blocker. Optional OLI classifier point and small whole-spectrum inset omitted for readability. Absolute scaling and independent field fractions remain unsupported. Next: researcher/manuscript review and independent empirical validation. No scientific refits, source copies, commit or publication.


### P130. Separability, identifiability and abundance adversarial validation

- Priority: P0, user-directed
- Status: Complete locally; three-question scientific report, missing controls and adversarial validation sealed
- Owner: Codex
- Started: 2026-10-16
- Scope: Five researcher categories only. Audit foundational design and every requested scientific claim; reuse sealed evidence; implement scientifically supported missing tests, especially random-subset controls; preserve prior reports and numerical outputs. Create a new source-linked three-question PDF, explicit checklists, evidence ladder and adversarial appendix.
- Plan: Inventory evidence/support; fix missing-test design; add regression tests and restart-safe analyses; independently verify new results and unchanged prior evidence; build compact numerical products and readable figures; render/review PDF and update canonical entry points.
- Completed: 2026-10-16. New packet provenance/researcher-evidence/2026-10-16/v1; 26-page source-linked PDF, ten publication figure families, 66 requirements and 19 hostile-review failure modes. Only the five recorded categories are primary. Prior five-class single-coordinate tests were reused; added five matched random paths per budget, PCA controls, consistent nested temporal recognition, exact-15-candidate ridge fairness and class-level recognition/abundance links. All 196 sealed preceding packet files preserved.
- Verification: 709 tests passed, 7 skipped, 2 deselected; coverage 68.28%. All 352 classifier model exports / 364 targets replayed, original inner memberships reconstructed, all 24 same-candidate targets independently reproduced by normal equations. All 384 canonical abundance evaluations checked; 30 figure files and the PDF rebuild byte-identically, with original data/cache access denied for figures. All 26 final pages rendered/reviewed; geometry, source hashes, docs, links, transparency and scoped Ruff/whitespace pass.
- New findings: At 20 wavelengths held-site BA is selected 70.1% versus random 65.0%; small subsets do not always win and the large-budget gap narrows. Restricting NEON ridge to the exact 15 MESMA candidates raises RMSE to 0.365/0.387 versus MESMA 0.359/0.362, removing the original ridge120 advantage. The original larger-library comparison does not establish intrinsic method superiority; diversity/capacity and differing priors remain confounded. Global-year ridge still fails the no-spectrum prior on average.
- Remaining/blockers: No report/implementation blocker. Absolute units, purity, independent annual biological labels and independent field fractions remain NOT TESTABLE. Broader spatial/temporal validation and contemporaneous fraction truth are the next recommended work, not additional synthetic model sweeps. Root final aliases and primary docs point to the new evidence ladder. No commit or publication.


### P129. Canonical researcher-category information atlas and abundance benchmark

- Priority: P0, user-directed
- Status: Complete locally; canonical five-category atlas, abundance benchmark and 20-page human report validated
- Owner: Codex
- Started: 2026-10-15
- Scope: Researcher cover_category is the only active biological grouping. Preserve species-derived woody-PFT artifacts as historical. Locate wavelength effects/evidence/prediction and transfer stability; nested complementary-feature experiments; common identity-disjoint synthetic abundance benchmark including supervised models, detection and ambiguity. Version all outputs.
- Plan: Audit labels and reusable code; fix protocol and computational budgets before outer evaluation; add tested primitives and restart-safe stages; reuse category-only valid evidence; run controlled classification/abundance experiments; build source-linked tables, fourteen figure families and a human PDF; update canonical docs/report entry points and validate.
- Completed: 2026-10-16. Versioned packet: provenance/researcher-pft-information/2026-10-15/v1. Researcher-only labels, 3,600-row wavelength atlas, nested complementary budgets, 230 training-only permutation cases, common identity-disjoint synthetic abundance experiments, no-spectrum control, 14 main figure families plus confusion supplement and editable 20-page PDF. Historical evidence preserved and primary entry points updated.
- Verification: Full suite 705 passed, 7 skipped, 2 deselected; coverage 68.25%. All 384 abundance evaluations independently checked; 73 representative prediction cases replayed; 116 previous analytical outputs unchanged. All 44 figure exports rebuild byte-identically without original data/cache access; PDF geometry, hashes and exact rebuilding pass. Docs, transparency, targeted Ruff and whitespace verified.
- Findings: NEON balanced accuracy 85.2% for new polygons and 73.8% for held sites; Woody shrub held-site recall 46.3%. Ridge synthetic fraction RMSE 0.216/0.269 versus MESMA 0.359/0.362, but global-year ridge 0.311 does not beat the 0.309 prior. Derivatives worsen principal results; two-stage detection has a false-positive/missed-low-fraction tradeoff. Predictive gains do not establish unique inversion.
- Remaining/blockers: No implementation blocker. Independent contemporaneous field fractions, purity evidence and broader spatial/temporal support are required for defensible field abundance claims. Next recommended task is acquiring/reviewing that evidence, not adding algorithm branches. No source-table copy, historical deletion, commit or publication.

### P128. Curated visual scientific story for the lab group

- Priority: P0, user-directed
- Status: Complete locally; shareable 29-page visual story with 23 figure-led explanations
- Owner: Codex
- Started: 2026-10-15
- Scope: A cohesive human-researcher PDF from exploratory spectral plots through PFT inference, transfer, mixtures and scientific closure. Reuse validated results; clearly explain every figure and distinguish exploratory displays from inferential evidence.
- Plan: Audit source reports/figures, curate a narrative and figure inventory, build an editable illustrated report, verify quantitative claims, render/review every page, retain source/checksum lineage and update transparency.
- Outcome: Standalone PDF at output/pdf/lab_story/SpectralBridge_The_Visual_Scientific_Story.pdf tells the complete exploratory-to-readiness story. Every figure explains marks, lessons and limits; four early visuals are redrawn for readability. Editable JSON/Markdown, 23-figure source inventory, builders and checksum evidence are retained.
- Verification: All 29 pages rendered/reviewed; no out-of-bounds text. Twenty-nine quantitative claims, 95 source hashes and 48 comparisons with earlier sealed evidence pass. PDF and four descriptive redraws reconstruct byte-identically. Relevant Ruff, docs links, transparency and whitespace pass. Existing experiments reused with no new fits or production changes.
- Remaining/blockers: None for the curated report. Scientific data gaps remain those of P127.
- Next recommended task: Lab-group discussion of intended use, acceptable errors and the prioritized independent data collection. No commit, push or publication.

### P127. Scientific closure: temporal pairing, biological resolution and final decision

- Priority: P0, user-directed
- Status: Complete locally; scientific closure, five figures and 19-page human report verified
- Owner: Codex
- Started: 2026-10-15
- Scope: Finish rather than proliferate analysis. Reuse P118–P126 evidence; add only paired temporal/variance attribution, biological-resolution and brightness/shape/weighting sensitivities needed for defensible closure. Original source and completed evidence remain immutable.
- Plan: Log prompt; write analysis matrix and fixed closure design; quantify hierarchy/support and repeated NIWO observations; reuse grouped learning utilities for species/broad/coarse resolution and targeted sensitivities; synthesize evidence/readiness with explicit quantitative review criteria, five figures and a human PDF. Update tests/docs/transparency, run full feasible offline checks and verify all claims and PDF.
- Outcome: Reused completed evidence and added 172 fixed focused fits. Final named synthesis, audit, readiness matrix, future-data policy, five synthesis figures and editable 19-page PDF are complete. Broad woody leaf habit transfers best; species transfer/coverage is limited; abundance and dependable unknown rejection remain unvalidated. Annotation dates are 2023/2024 and reused across years; native support is 1 m with median two extracted pixels.
- Verification: 694 passed, 7 skipped, 2 deselected; 68.11% branch-aware coverage. Two browser checks pass. All 172 fits independently validated; 116 prior owned outputs unchanged. Fifteen figure exports and PDF rebuild byte-identically; all report pages visually reviewed. Strict docs, links, snapshots, Ruff, transparency and whitespace pass.
- Remaining/blockers: No required closure work remains. Independent annual labels, verified units/purity, balanced site/year coverage and independent fraction truth are needed for stronger claims.
- Next recommended task: Human scientific review of the final decisions, then targeted data collection in NEXT_DATA_NEEDED.md; do not expand analytical branches without new evidence. No commit, push or publication.

### P126. Integrated spectral-library analytics audit and human science PDF

- Priority: P0, user-directed
- Status: Complete locally; 27-page human PDF, experiments, independent checks and provenance verified
- Owner: Codex
- Started: 2026-10-14
- Scope: Information-retention ladder from empirical characterization and audited functional inference through grouped ML/domain transfer, training-only wavelength/prototype selection, sensor/mixing/open-set/uncertainty analysis, with canonical result reuse and a human science report. Original source read in place; all scientific gates explicit.
- Plan: Write requested repository audit, fixed Q1–Q15 design, observational structure and primary-literature methods before experiments. Reuse P118–P124 canonical evidence; run staged leakage-safe classical ML, nested selection and uncertainty only where class/fold support permits. Preserve immutable earlier outputs and produce machine-readable master tables, readiness evidence matrix, editable report source and required PDF at output/pdf/spectral_library_analytics/SpectralBridge_Spectral_Library_Analytics_Report.pdf. No deep learning without earned scientific justification.
- Outcome: Completed 708 grouped classical learning fits; separate researcher categories/inferred PFTs, actual held-flight targets, nested training-only selection/tuning, plant/year/site and within-NIWO transfer, paired identity-bootstrap differences, domain diagnostics, prototypes, 90 withheld-class challenges, calibration/coverage and 111,225 exact-parent selected-band mixture counterparts. Reused canonical biological, full-spectrum/OLI mixture and real-Landsat evidence. Human report: output/pdf/spectral_library_analytics/SpectralBridge_Spectral_Library_Analytics_Report.pdf (27 substantive pages), editable JSON/Markdown/builders, ten figure sets, master tables, evidence-linked readiness dimensions and model/membership index.
- Scientific conclusion: Conditional new-plant recognition is strong; geographic transfer varies, narrow-band F selection is redundant, complex classifiers do not consistently beat logistic, unknown rejection is weak and mixture inversion remains ambiguous. No operational abundance, universal detection limit or geographic uncertainty guarantee is established. Missing independent fraction/purity truth, library-scale provenance and MicaSense coordinates remain explicit gates.
- Verification: 687 passed, 7 skipped, 2 deselected in final offline suite; 68.02% branch-aware coverage. Focused analytics 32 passed. Independent math/preprocessing/identity/prediction checks pass all 708 fits; exact truth/fraction/detection checks pass 111,225 targets, all 90 withheld-class roles and 24,387 observed prototype sources. Restart reuses 9,829 owned files. Strict docs, links, snapshots, AI transparency, Ruff and whitespace pass. All 27 PDF pages rendered/reviewed; no out-of-bounds text. Thirty figure files and PDF reproduce byte-identically.
- Next recommended task: Human science-team review, then collect independent fraction/purity truth and balanced repeated site/year/species data before operational MESMA or novel-domain claims. P122's physical metadata/drone-coverage issues remain separately open. No commit, push, tag or publication.

### P125. Documentation, website and scientific test integration

- Priority: P0, user-directed
- Status: Complete locally; docs, offline tests, coverage and browser checks verified
- Owner: Codex
- Started: 2026-10-14
- Scope: Synthesize current library/biology/sensor/pilot/MESMA evidence into navigable docs; stable versus research API reference, offline examples, targeted scientific invariants/regressions, website contracts and CI/coverage assessment. Preserve prior outputs and caveats.
- Plan: Complete capability and claims audit first; retain URLs and add a coherent scientific section; generate evidence-backed figures/counts from verified compact provenance; fill test gaps rather than duplicate existing tests; measure coverage, full offline suite, figure smoke, strict docs/link/accessibility checks. Audit release/JOSS metadata without tagging or publishing.
- Outcome: Eleven focused scientific/API/testing pages, coherent Spectral Library navigation, verified figure assets/snapshots, claims audit and capability test matrix. Stable top-level surface unchanged; experimental guards explicit.
- Verification: 655 offline passed, 7 skipped, 2 browser tests excluded and passed separately; 68.31% branch-aware coverage. Strict site, zero rendered-link errors, focused lint, snapshot/figure validators, JOSS format and aligned release metadata pass.
- Remaining/next: Maintainer author/funding/conflict/AI/citation declarations, physical units/MicaSense provenance, independent materials/fraction truth and replicated Landsat evidence. Lower PFT plotting/transport branches visible. P126 analytics audit proceeds next; no site deployment, release or commit by Codex.

### P124. Two publication figures for the library and ecological sensor transfer

- Priority: P0, user-directed
- Status: Complete locally; two manuscript figures generated and verified
- Owner: Codex
- Started: 2026-10-14
- Scope: Two four-panel Python manuscript figures from real library and verified existing PFT, sensor-transfer and real-Landsat outputs; individual panels, captions, manifest, source audit, validation and combined preview.
- Plan: Verify upstream hashes and panel estimands; preserve atmospheric gaps and unresolved library units; deterministic harmonized PCA/representatives with contracts; reuse canonical inference and pilot imagery/metrics. Render/review vector and raster outputs, run full suite, record limitations and source identities.
- Outcome: Two four-panel PDF/SVG/400 dpi PNG figures, eight standalone panels in all three formats, combined preview and captions; panel source audit/hash manifest, analytical tables, validation and supplementary plan. Reused empirical compact curves and canonical matched PFT/OLI/pilot results; only new scientific calculations are descriptive weighted PCA and deterministic median-nearest representatives.
- Verification: 616 passed, 8 skipped, 29 warnings full suite; four targeted contracts, numerical/source/export checks, PDF boundary checks, PNG/PDF/SVG/grayscale visual review, 33-file byte-identical rebuild, focused Ruff, strict MkDocs, docs links, transparency and whitespace pass.
- Limits/next: Recover verified library physical units before changing stored-unit axes; independently replicate the one next-day real-Landsat pilot. Review taxonomy, final journal dimensions/caption length and input archiving before manuscript submission. No source copy, inference rerun, pipeline change, commit or publication.

### P123. Scientific MESMA readiness audit

- Priority: P0, user-directed
- Status: Complete for the current-data readiness audit; operational/real-abundance branches explicitly blocked by missing evidence
- Owner: Codex
- Started: 2026-10-14
- Scope: Reuse validated empirical library and prior PFT/sensor/real-Landsat evidence; distinguish spectral separability, mixture identifiability, fraction recovery and ecological transfer. Assess ten readiness dimensions, explicit material gaps, grouped out-of-sample experiments, selection methods, paired NEON/OLI, unknown/shade sensitivity and computational feasibility. No operational MESMA claim without independent cover truth.
- Plan: Audit code/data and primary definitions; fix design/thresholds and compact inputs; validate small analytic solvers/selection/holdouts and controlled representative subset before complete eligible-library experiments. Keep data/material blocks explicit. Save reproducible tables, memberships, figures and all requested audit documents. Run focused and full tests plus lint/docs/provenance checks.
- Outcome: Reused complete 4,807 paired polygon/year spectra and original metadata/native pixel QC; 360 supported grouped tests across inferred PFT, researcher cover and conservative material hierarchies, 369,048 synthetic fitted results, exact parent/endmember/fold memberships and candidate/complexity constraints. Physical scale/purity/full-image/real-fraction gates remain blocked; no operational abundance claim. Full suite 612 passed, 8 skipped, 29 warnings; 15 targeted contracts pass. Six figure families, requested scientific documents and compact provenance table exports are generated; completed size/shade/selector ambiguity sensitivities provide the robustness assessment.
- Verification/outcome: Exact small-model faces agree with an independent constrained optimizer; actual-flight targets and global identity purging are regression-protected. Final source/code/output lineage, unchanged 3,643-file restart, 404 legacy owned outputs, 15 focused tests, full suite, focused Ruff, strict MkDocs, docs links, AI transparency and whitespace pass. Six primary figure sets plus coverage supplement and 22-page human PDF are rendered/reviewed; compact exports link to original result checksums.
- Findings: Conditional primary macro class/fold fraction RMSE is 0.344 PFT / 0.380 researcher / 0.292 material in NEON and 0.351 / 0.380 / 0.291 in OLI. Higher candidate budgets reduce some fraction errors but increase other-class convex alternatives. Monte Carlo improves mean fraction error but leaves uncalibrated wide intervals and material-detection tradeoffs. No operational material fraction is promoted to READY from synthetic evidence.
- Deferred/next: Recover verified per-flight units/QA/purity, reconcile mixed/rare backgrounds, add missing pure soil/litter/water/snow/shade coverage, obtain independent complete fractional-cover truth and same-site source rasters, then expand source-parent replication/candidate budgets and calibrate rejection/uncertainty. Current experiments are conditional proxies, not intrinsic material impossibility or field accuracy. No source copy/pixel cache, coefficient change, commit or publication.

### P121. Independent real Landsat validation at flight-line scale

- Priority: P0, user-directed
- Status: Complete for one real flight pilot; cross-flight/site scaling deliberately deferred
- Owner: Codex
- Started: 2026-10-14
- Scope: Extend existing Landsat validation for one seven-band NEON flight first, explicit Collection 2 Level-2 scene search/QA, real Landsat grid aggregation, honest agreement and brightness/registration diagnostics. Preserve independent validation hierarchy and existing synthetic outputs.
- Plan: Audit modules/products/metadata and data availability, fix design before comparisons, extend existing primitives with regression tests and reproducible CLI/provenance, run one real case only if full corrected/synthetic rasters and units are verifiable. Never substitute sparse polygon pixels for a complete image or label fixtures real. Run full suite; document missing inputs and unsupported claims.
- Data resolution: Found the real full R10C 2021-09-15 archived H5 (not the memory fixture), ran canonical scene correction and seven-band OLI products, and matched next-day real Landsat 8 Collection 2 L2 SR. Original H5 is unchanged/read in place; large regenerated products and public window caches remain ignored.
- Outcome: Added reusable strict seven-band flight validation/CLI and scientific figures using existing Landsat transport/metadata helpers, joint source/variant support, exact actual-cell area weighting, QA_PIXEL/RADSAT, official scaling, complete candidate ranking, Deming lambda sensitivity, Bland-Altman, spatial-block uncertainty, nine declared unoptimized offsets, heterogeneity/coverage/cloud subsets and checksum restart. One independent real observation: 3,583 footprints, 56 blocks, median angle 2.089 degrees, pooled undarkened RMSE 0.01477. Adjustment is mixed; paired overall interval spans zero. Ten PDF/PNG/SVG sets and a human PDF report preserve outliers and limitations.
- Verification: Full suite 597 passed, 8 skipped, 29 warnings; 18 targeted contracts including optional actual cached-window integration passed separately. Cross-CRS/partial-support tests are in the full suite. PNG figures and rendered report reviewed; offline mocked transport, no-scene/cloud-only and checksum restart covered. Final docs/lint/evidence checks recorded in provenance/real-landsat-validation/2026-10-14/CHECKS.md.
- Remaining/limits: One flight/site and next-day scene, no same-day gold; legacy timestamp timezone remains conditional, historical brightness training scene IDs unavailable. No global calibration changes or bulk run justified by this pilot. Next: verify time/training provenance, collect independent same-day OLI flight/site cases, evaluate block-size/subpixel/PSF sensitivity before scaling.

### P122. Physical target-band wavelength metadata and legacy coverage disclosure

- Priority: P1
- Status: Open; identified during P121 audit
- Scope: Repair production `_build_convolution_header` / `_build_sensor_srfs` contract so generic SRF dictionary keys cannot become ENVI physical wavelength coordinates. Preserve exact convolution weights and filenames; add metadata regression tests and a documented migration for prior headers. P121 pilot passed declared numerical physical centers explicitly without changing spectral definitions.
- Additional follow-up: Existing optional drone `_aggregate_to_reference_grid` mask averages are normalized to contributing source support; they do not demonstrate full 30 m footprint coverage at partial raster edges. Assess an explicit migration to strict area coverage with tests; preserve compatibility deliberately rather than silently change the old path.
- Next: Audit all header call sites and fixtures, then fix metadata at its authoritative source. Do not infer coordinates from band_01 strings.

### P120. Paired sensor spectral-resolution transfer of PFT structure

- Priority: P0, user-directed
- Status: Complete for validated synthetic OLI; MicaSense branch explicitly stopped by physical-metadata gate
- Owner: Codex
- Started: 2026-10-14
- Scope: Audit native/corrected/synthetic band families, validate physical coordinates before inference, analyze paired common-support polygon/year spectral structure with inferred PFTs first and researcher classes separately. Report effect/direction/rank/cross-site retention, not sensor p-value rankings or classification. Stop MicaSense inference if source identities cannot be validated.
- Plan: Write DESIGN/METHODS before comparisons; reuse compact empirical extraction, identical acquisition histories and synchronized max/integrated NPC with explicit discrete-band weights; checkpoint inference/cluster bootstrap; produce requested evidence and figures; reproduce NEON common-support baseline; targeted and full-suite verification.
- Outcome: Added reusable sensor_pft_transfer module/CLI and explicit optional integration weights in the existing audited core (legacy defaults unchanged). Audited exact source families/metadata, brightness gains and bounded sampled corrected-versus-raw Gaussian generation consistency. Used undarkened seven-band OLI primary, positive-gain invariance and FWHM metric sensitivities, identical 12,504 observations / 4,807 polygon-years / 3,639 IDs, separate inferred (1,944 assigned IDs) and researcher schemes. No pixel cache or source copy.
- Findings: OLI retains 15/16 supported inferred contrasts (93.75%, dependent descriptive summary); all five previously unsupported comparisons remain unsupported. Strong DBS/ECT and DBT/ECT survive all cohorts; NIWO 2023 borderline DBS/DBT loses support with ratio 0.665, not sample loss. Median inferred effect ratio 0.824 (paired conditional 95% interval 0.801–0.889), rank correlation 0.982 (0.921–0.994). Researcher contrasts retain 40/40, median ratio 1.016 (0.989–1.029), rank correlation 0.961. All 427 corresponding point-estimate band signs agree with NEON support projections, but only 348 have both pointwise intervals resolved. Strong cross-site patterns broadly survive; full-domain and channel-support metrics distinguished. All five cited historical NEON intervals verified; SWIR ablation is descriptive only. Ratios are norm-specific, not literal information fractions or accuracy.
- MicaSense decision: Ten stored coordinates match five-band fallback plus 1-nm padding; no original headers/physical mapping available. Values are complete and identical to undarkened values, but physical inference is blocked. No MicaSense tests/correlations/ratios computed; tables/figures show explicit gate. P107 remains unresolved pending original provenance or separately authorized verified regeneration.
- Deliverables: provenance/sensor-pft-transfer/2026-10-14 contains requested DESIGN, SENSOR_AUDIT, METHODS, RESULTS, VALIDATION, support/contrast/retention/correlation/band tables and statistics manifest; additional native signed curves, ranks, cross-site/region coverage and bootstrap evidence. Six publication figure sets (A split by label scheme, B–E) each in PDF/PNG/SVG. Ignored analytical checkpoints and memberships under artifacts/plant_spectral_atlas/sensor_pft_transfer; source-specific audit/interpretation scripts retained. Nearest spectral-library/atlas docs updated.
- Verification: Full configured offline repository suite: 580 passed, 7 skipped, 29 warnings; 17 targeted sensor/core tests pass. Focused Ruff, strict MkDocs, docs links, AI transparency and whitespace pass. All 21 inferred and 40 researcher NEON max/integrated/NPC raw and adjusted p-values reproduce legacy exactly. Checked all 170 analysis-owned files, 43 evidence files, metadata-definition hashes, 61 exact memberships, finite paired-bootstrap arrays, unchanged three legacy result ledgers, source hash and valid restart with unchanged output mtimes. Six figure sets visually reviewed; vector PDF/text SVG formats verified.
- Next: Review ecological interpretation and original MicaSense headers before opening its branch. Actual sensor noise/spatial resolution, independent acquisitions, species/spatial confounding, classification and causal effects remain untested. No universal hyperspectral requirement is inferred from one lost borderline detection. No commit/push/publication.

### P119. Human-readable researcher PFT statistical PDF report

- Priority: P0, user-directed
- Status: Complete locally; PDF generated, rendered and verified
- Owner: Codex
- Started: 2026-10-14
- Scope: Explain every executed test, design, results, uncertainty and practical distinguishability in a self-contained illustrated PDF based on verified P118 outputs.
- Plan: Verify source tables/manifests; describe primary and sensitivity tests without equating significance with classification; include class spread, effects, simultaneous envelopes and full numerical results; generate and visually inspect PDF, retain reproducible report source.
- Outcome: Created output/pdf/researcher_pft_distinguishability_report.pdf (15 pages), with reproducible builder, README and hash/QA record under provenance/researcher-pft/2026-10-14. Explains maximum, integrated, synchronized NPC, FPCA and energy; permutation assumptions, matching, envelopes and Holm correction; includes support, effect heatmap, class spectra/spread, selected localization panels, all 40 matched numerical results, observational limitations and primary references.
- Main conclusion: Conditional sampled-group differences supported in all 40 primary contrasts; energy supports 38/40. Statistical differentiation is explicitly separated from unknown-polygon classification, effect magnitude, equivalence and causal claims. No new scientific tests or classification accuracy are claimed.
- Verification: Verified analysis and interpretation manifest hashes and compact source-table copies before generation. All 15 Poppler-rendered pages visually reviewed, with dense method/result/reference pages inspected at larger size. PDF text checks verify five methods, counts and exception p-values; geometry, footers, numbering and clickable references pass. Focused Ruff passes; report/output/input hashes recorded. Scientific source/analysis files unchanged; no dependency installation. Temporary render files cleaned after review.
- Next recommended task: Read/report-review before manuscript claims; separately design blocked held-out polygon classification if individual unknown recognition is the next goal. No commit/push or publication.

### P118. Researcher-defined five-class spectral inference

- Priority: P0, user-directed
- Status: Complete locally; researcher-class empirical tests and interpretation verified
- Owner: Codex
- Started: 2026-10-14
- Scope: Use source cover_category (five researcher classes), including species-null polygons; preserve prior inferred-label analyses. Reuse empirical compact aggregation and advanced blocked max/integrated NPC, energy, FPCA and simultaneous envelopes.
- Plan: Validate label/identity coverage; aggregate all researcher-labeled polygons, test corrected NEON within acquisition histories with site/year sensitivity, report support, multiplicity and conditional observational limitations. Add regression tests and reproducible evidence.
- Initial audit: 3,639 nonmissing GlobalIDs with stable cover_category; five classes include Non-vegetated & dead, which is a comparator rather than a biological PFT.
- Outcome: Reused source-aware compact atlas extraction with cover_category as explicit grouping field, retaining all 3,639 polygon IDs (1,143 lacking species) and 4,807 polygon/year spectra. Corrected NEON only; ten class pairs × four cohorts × two blocking targets, 80 eligible tests, 9,999 permutations each. Preserved source and prior inferred-label outputs. New researcher_pft_statistics module/CLI, source-specific interpretation script, support/membership/effects and simultaneous-envelope panels.
- Findings: All 40 acquisition-matched contrasts supported by primary synchronized max/integrated NPC (Holm p=0.004 at Monte Carlo floor), max and FPCA; energy supports 38/40. Energy exceptions: WREF 2023 Deciduous–Woody shrub and YELL 2023 Deciduous–Herbaceous. Site/year NPC sensitivity supports 40/40. Standardized RMS contrasts span 0.336–1.795; this is not classification accuracy. Labels can vary within species, so old inferred-label aliasing does not carry over.
- Verification: 34 targeted regression tests, focused Ruff, docs links, AI transparency and whitespace checks pass. Verified all 181 primary owned outputs and 173 unchanged legacy outputs, exact membership counts, both envelope/scalar decision thresholds for all 80 tests and checksum-valid restart with unchanged output mtimes. Source SHA256 unchanged. Both figure sets visually reviewed. Evidence under provenance/researcher-pft/2026-10-14; generated outputs under ignored artifacts/plant_spectral_atlas/researcher_pft_statistics.
- Limits/next: Conditional sampled-polygon inference under exchangeability, not causal PFT or novel-region classification; species-null mixed-cover patches, spatial correlation and repeated years remain limitations. Review effect/spread panels and researcher label composition before manuscript conclusions. Independent classification and spatial/taxon-adjusted tests require a separate design; no blanket species aliasing assertion. P113/P107 remain separate; no commit/push.

### P117. Deep statistical/scientific audit and method comparison for PFT spectra

- Priority: P0, user-directed
- Status: Complete locally: audit, literature review, additive comparison and calibration verified
- Owner: Codex
- Started: 2026-10-14
- Scope: Deliver CURRENT_METHOD_AUDIT.md, METHODS_REVIEW.md, DESIGN_IDENTIFIABILITY.md and RECOMMENDATION.md before implementing justified extensions. Map real hierarchy; distinguish H1–H6; evaluate max/integrated/envelope/distributional/functional methods using primary literature; compare empirical conclusions and calibrated simulations on valid biological units. Preserve existing analysis and avoid significance-driven selection.
- Plan: Audit code/data/output checksums and species/acquisition overlap; research and document a ranked recommendation with exact hypotheses/limitations. Then add a separate reusable comparison workflow with legitimate simultaneous envelopes, max/integrated omnibus, an appropriate distributional statistic and functional projection if identifiable; run design-aware simulations and empirical comparisons, test/review outputs and revise conclusions based on all evidence. No species-independent/classification claim without identifiable design and held-out evaluation.

- Deliverables: provenance/pft-audit/2026-10-14 contains CURRENT_METHOD_AUDIT.md, METHODS_REVIEW.md, DESIGN_IDENTIFIABILITY.md, RECOMMENDATION.md, RESULTS.md, compact method/simulation/design tables, source-specific interpretation script and VERIFICATION.json. Initial four documents were written before extension; final fingerprints are not a preregistration. Reviewed 14 method families with primary references/software sources, including global envelopes/ERL, functional ANOVA/mixed models, multivariate/projection, energy/MMD and ecological spatial functional models.
- Implementation: Added a separate reusable pft_method_audit module/CLI, synchronized max+integrated NPC test, established fixed-scale MAD simultaneous envelope, block-weighted energy distance and label-blind FPCA block-functional model. Original PFT analysis, source dataset and its 173 verified outputs remain unchanged. Compared all 54 eligible corrected contrasts on identical members/bands/blocks and reproduced every legacy max raw p exactly. Preserved old 324-test values, common 21/33 sensitivity families, and a conservative fixed-budget comparison; no union-of-methods rejection rule.
- Design finding: 42 assigned taxa map deterministically to PFT; species design rank and species+PFT rank are both 42. ECS has one species globally. H1/H2 are conditional sampled-mixture questions; H3 is descriptive signed-curve consistency at three 2023 sites. Unrestricted species-adjusted PFT effects, universal transfer and classification are not established. Mixed/random-species models require assumptions and missing taxon replication; no saturated formula was fit.
- Empirical findings (supplied library only): DBS–ECT and DBT–ECT persist under all compared methods across four cohorts, with consistent 2023 cross-site curve directions. DBT–ECS remains weak by primary max/integrated/NPC despite an isolated FPCA finding. Some narrow-family borderline decisions arise from multiplicity rather than changed statistics; NIWO 2023 DBS–DBT is explicitly not promoted as a robust new discovery. NIWO ECS–ECT mean/median curves agree closely; old rank failure is not proof of outlier-driven effects, and raw within-block ranks change scaling with block size. Species limitation remains decisive.
- Calibration: 11 scenarios × 1,000 datasets plus 4,000 additional exchangeable-null datasets (15,000 unique datasets), with 499 permutations per simulated study. NPC exchangeable-null rejection is 4.86% (95% MC interval 4.30–5.49%), versus max 4.90%; broad-weak power is 76.7% vs 63.0%, localized both 100% in that recorded scenario. Extreme 10:390 imbalance retained null calibration; covariance/species-cluster stress results are separated from the actual exchangeability null. Deliberately naive repeated-row and unblocked controls fail. Simulations support the selected target/extension, not universal optimality or verification of real biological exchangeability.
- Verification: 61 targeted existing/new regression tests pass. Focused Ruff, strict MkDocs, source/internal rendered links/assets and AI transparency pass. Verified source Parquet hash, unchanged original manifest and all 173 legacy outputs, 115 empirical outputs, 24 base-simulation outputs and 12 interpretation outputs; extended null ledger/source fingerprints checked. All 54 memberships match legacy exactly; simultaneous-envelope crossings agree with the scalar max thresholds, gaps remain absent, and valid restart leaves checkpoints unchanged. Full envelope grid and readable raw-unit example/calibration figures visually inspected. Generated scientific outputs stay ignored (~23 MB); compact evidence and code retained. Verbatim prompt whitespace preserved.
- Final recommendation: Primary synchronized blocked max+integrated whole-spectrum permutation omnibus for declared corrected acquisition-matched contrasts; retain current max and its simultaneous envelope for localization, plus rank/energy/FPCA sensitivities and composition/support diagnostics. Claim conditional spectral structure among sampled PFT-labeled species mixtures, not a species-independent mechanism or classifier accuracy. R GET ERL and full mixed models were reviewed but not executed; R runtime unavailable and unrestricted species+PFT model is aliased.
- Next recommended task: Review audit and paper claim, then obtain independent ECS/EBS taxon replication, measured traits/spatial covariates and a predeclared species/site-held-out study for stronger claims. P113 PFT quantile generation and P107 MicaSense metadata remain separate unfinished items. No commit, push or deployment.

### P116. Statistical evidence for sampled-plant PFT distinguishability

- Priority: P0, user-directed
- Status: Complete locally as exploratory sampled-plant inference
- Owner: Codex
- Started: 2026-10-14
- Scope: User confirms inference about differences among sampled plants. Use verified empirical plant spectra and auditable PFT tags, not fitted quantiles as replicates. Compare within site/year, report support, functional permutation tests, multiplicity-adjusted evidence, effect sizes/uncertainty and flight-history sensitivity. Do not interpret nonsignificance as equivalence or infer novel-region/species prediction.
- Plan: Audit crosswalk/cohort and flight-history overlap first; define conditional contrasts and exclusions explicitly; implement bounded deterministic checkpointed analysis with regression tests; run against compact existing products; produce interpretable figures/tables and a conclusions report. Preserve source/plots and expose non-estimable comparisons and trait uncertainty.

- Outcome: Added plant_pft_statistics.py and guarded CLI using verified empirical compact spectra, species-derived PFT tags and one plant/year median. Compared 10 PFT pairs × four site/years × three products × two blocking schemes: 240 candidate contrasts, 162 with minimum support, and 324 jointly Holm-adjusted mean/rank whole-curve tests. Used 9,999 within-block label permutations and 999 within-PFT/block plant bootstraps. All 1,944 assigned plants contribute where cohorts/support permit; 552 unresolved identities remain explicit. Outputs under ignored artifacts/plant_spectral_atlas/pft_statistics include CONCLUSIONS.md, effect/significance heatmap, corrected contrast panels, full band/contrast tables, species composition, exact membership and checksummed restart checkpoints. No quantile line or pixel is treated as an independent replicate.
- Findings (this supplied library only): Corrected NEON has 13/21 supported matched-flight contrasts under both mean and rank tests. Deciduous broadleaf trees and shrubs each differ from evergreen conifer trees in all four cohorts; common mean-contrast wavelength evidence includes 1550–1785 nm. Deciduous tree/shrub contrast is supported at WREF but unresolved at NIWO; YELL lacks minimum matched overlap. NIWO conifer shrub/tree mean evidence does not survive rank sensitivity; YELL is unresolved. No nonsignificant result is called equivalent. Full cohort and support details remain in generated tables/report rather than package constants.
- Verification: 37 targeted statistics/year/quantile/region regression tests pass; final 11 statistics tests rerun after presentation changes pass. Tests cover exact small randomization probabilities, blocked confounding, joint band shuffling, Holm adjustment, deterministic inference, monotone rank invariance, negative/NaN preservation, crosswalk exclusions, flight-history grouping, membership, checkpoint reuse and corruption rejection. Verified all 173 final output hashes, current code fingerprint, all 162 contrast memberships, cross-product plant pairing, finite interval bounds and unchanged checkpoints on restart. Focused Ruff, CLI help, strict MkDocs build, source links, built-site links/assets and generated AI transparency checks pass. Both final figure sets visually inspected. Diff whitespace is clean except the deliberately verbatim trailing space in the user prompt.
- Limits: Post-exploration observational evidence under within-block exchangeability, not causal traits or new-species/site classification. Inferred/variable-habit PFT assignments need review; single-species groups, spatial correlation, unmatched flight histories and singleton bootstrap cells remain disclosed. Exact flight matching changes the target subset and power; changes in significance alone do not prove confounding or correction improvement. Small repeated adjusted p-values reflect the Monte Carlo resolution floor. Physical MicaSense inference remains deferred under P107. Full PFT quantile plots remain incomplete under P113; these empirical tests do not require those fits.
- Next recommended task: Review generated CONCLUSIONS.md and the PFT crosswalk before manuscript conclusions; prioritize additional matched sampling for unresolved contrasts and measured traits/spatial covariates if mechanistic conclusions are wanted. P113/P107/P108 remain separately resumable.

### P114. Publication and JOSS documentation/website improvement

- Priority: P0, user-directed
- Status: Complete locally; submission and publication remain human gates
- Owner: Codex
- Started: 2026-10-13
- Scope: Audit current docs, implementation/schema contracts, examples, release/citation status and rendered website; make concise, evidence-backed improvements without changing scientific algorithms or promoting exploratory figures.
- Plan: Inspect current sources/history and published pages; record a compact checklist here; improve scientific-product discovery, Parquet reconstruction and evidence/status clarity where gaps remain; build strict docs, verify examples/tests/links, and inspect desktop/mobile rendering.
- Audit checklist: Already good: three-workflow terminology, synthetic-vs-independent evidence hierarchy, file contracts, current README caution and guarded examples/notebooks. Stale/inconsistent: usage/parquet describes wide exports as long rows; example queries assume nonexistent long fields; DOI page names 2.2.0 as current and claims a README DOI badge that is absent; citation tracker overlooks prepared paper sources; validation campaign heading implies old counts are current; workflow chooser lists remote production as a fourth pipeline. Missing/discoverability: homepage scientific products and real-QA interpretation, library union-grid input warning, front-door API/reviewer links. Redundant: concepts/validation already explain harmonization limits; link rather than duplicate. Blockers: author consent/declarations, current archival DOI and actual release publication remain unconfirmed; uncommitted exploratory/PFT changes invalidate reuse of older exact-RC evidence. Nice-to-have: broader real-data quickstart deferred because available GPKGs lack verified redistribution metadata and no small complete real raster/spectral fixture is shipped. Historical audits retained.


- Outcome: Improved the problem-first homepage and downstream-product/library discovery using only the existing R10C QA figure with interpretive limits; separated installation smoke from scientific workflows; moved API discovery into Reference and added reviewer paths. Replaced the incorrect long-row Parquet guide with wide pixel/schema-family, identifiers, units/nodata and native-grid reconstruction guidance; added compatible-grid warnings to library docs. Corrected synthetic-comparison language and the fourth-pipeline presentation. Dated recorded campaign counts and reconciled citation/DOI/release preparation with historical evidence. Algorithms, source data, historical audits and manuscript sources are unchanged; exploratory plant/PFT figures were not promoted as publication evidence.
- Verification: Strict MkDocs build passed; source links valid; rendered link/anchor/asset checker found zero errors. 63 targeted tests passed across documentation/publication/example contracts (33), wide-guide/merge/library contracts (22), legacy export (7) and Chromium desktop/mobile browser smoke (1). Executed documented DuckDB examples on a synthetic wide fixture with negative/null values and wrong-grid rejection. Focused Ruff, version/tag metadata, JOSS source format, generated validation/SI and AI-transparency checks passed. Desktop/mobile screenshots inspected (home, Parquet, getting started and citation); fixed title contrast, confirmed responsive tables/code and no horizontal page overflow. Reused existing figure bytes, build/screenshots stayed in /tmp, supplied Parquet and plot outputs remain ignored; diff whitespace clean.
- Limits/deferred: Full source suite and exact-artifact release matrix were not rerun for this docs pass. A combined targeted invocation exposed existing test_parquet_export module-stub contamination of merge/library collection; both groups pass in isolated processes, recorded separately as P115. Selected external Zenodo/JOSS links resolve; PyPI fetch failed with cache miss, so no current publication state was inferred. No current DOI, release publication or JOSS acceptance is claimed. A redistributable small real spectral fixture remains a future improvement.
- Remaining human gates: Final authorship/consent, funding/sponsor, COI and AI design/review declarations; confirm public-history/research-use evidence; choose and publish the review revision; verify release/archive metadata and rerun applicable release gates for that source. See paper/SUBMISSION_CHECKLIST.md and publication_checklist.md.
- Next recommended task: Maintainer review of the local docs and remaining submission decisions. P113 remains resumable and incomplete; P107/P108 scientific limitations remain visible.

### P115. Isolate legacy export test module stubs

- Priority: P2
- Status: Open; discovered during P114 verification
- Scope: Prevent tests/test_parquet_export.py from leaving lightweight spectralbridge.file_types and dependency stubs in sys.modules where unrelated real merge/library tests consume them.
- Reproduction: `.venv/bin/pytest -q -o addopts= tests/test_documented_parquet_examples.py tests/test_parquet_export.py tests/test_duckdb_merge.py tests/test_bulk_spectral_library.py` fails collection importing NEONReflectanceFile. The export module alone passes (7); the guide/merge/library group passes in a separate process (22).
- Recommended fix: Restore affected modules after fixture use or isolate the legacy importer; add an order-sensitive collection regression. No runtime scientific change is needed. Deferred to preserve the documentation task scope.

### P113. Species-to-PFT crosswalk and grouped spectral plots

- Priority: P0, user-directed
- Status: Incomplete; user redirected work to publication documentation
- Owner: Codex
- Started: 2026-10-13
- Scope: Add auditable species-name-derived PFT tags without altering source labels; regenerate empirical and boosted pooled/site/year-site plots with PFT groups and preserve plant replication.
- Plan: Confirm grouping resolution, research trait assignments from authoritative sources, retain unresolved/ambiguous labels explicitly, build a reviewable crosswalk, refit PFT models from plant spectra rather than species curves, test identity/weighting/provenance and render outputs. Preserve units, gaps, sensor separation and metadata warnings.
- Resume state: Curated 57-label crosswalk saved in src/spectralbridge/data/plant_pft_crosswalk.csv; draft module/CLI saved as plant_spectral_pfts.py. Working five-PFT scheme assigns 1,944 plants and leaves 552 unresolved; these are preliminary lookup counts, not completed analytical outputs. No PFT fits, tests or plots have run. One known Ruff F841 remains (unused all_labels). Review unresolved custom-crosswalk hashing, config compatibility for reused individual models, label adapters, cohort matching and tests before running. Grouping preference remains optional/unanswered; working tree/shrub scheme and variable habits were disclosed.
- Next PFT task: Add focused crosswalk/grouping/weighting/reuse tests, resolve draft issues, then generate and inspect outputs. No completed-PFT or publication-readiness claim.


### P112. Detailed plot interpretation and robustness report

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Detailed PDF synthesizing all plot families, methods, empirical/boosted/region/year findings, scientific robustness, limits and next analyses.
- Plan: Verify saved audits and figures, calculate compact diagnostic summaries and uncertainty from held-out records, create sourced report with representative figures and complete inventory, render and inspect every page. Preserve existing fits/data; distinguish software checks from scientific validation.

- Outcome: Created a 33-page illustrated PDF at output/pdf/plant_spectral_review/spectral_plots_methods_robustness_report.pdf. Covers all empirical, regional, derived-sensor, species/individual quantile, descending-grid and year/site plot families; inventories all 46 original PDFs (421 source pages including aliases). Includes detailed methods, paired correction diagnostics, fixed-holdout Wilson intervals, full validation/baseline tables, measured tail-fit failure, MicaSense metadata limitations, repeated-year cohort interpretation, robustness matrix and prioritized next analyses. Compact evidence, interval CSV and figure inventory embedded as PDF attachments.
- Verification: Verified 16,455 manifest-covered output entries during evidence extraction; final report contract checks cover 19 source hashes, all 16 recalculated intervals, exact attachment bytes, 33 pages and text bounds. All pages/layouts inspected via renders; corrected excerpt crops and overlapping labels before delivery. Focused authoring-source Ruff and docs-link checks pass. Verbatim prompt trailing spaces remain intentionally unchanged.
- Remaining/blockers: None for the requested report. Production models/data remain unchanged; no new calibration, classifier or paired temporal-change validation claimed. Generated report/evidence/figures are Git-ignored; reproducible authoring/verification sources retained under provenance/plot-report/2026-10-13. No commit or publication performed.
- Next recommended task: P107 original MicaSense source-header verification, followed by P108 tail-fit/blocked-identification validation; consider a separately specified paired analysis of the 886 repeated NIWO plants.

### P111. Year × site spectral panels

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Source-acquisition-year/site views without mixing a plant's observations across years; preserve alphabetical species rows and separate sensor products.
- Plan: Validate year/site from compact flight/source provenance, aggregate within plant/year/site with equal observation medians, report repeated identities and unavailable combinations, render panels and test grouping contracts. Confirmed boosted quantile plots: refit species-level 1–99% curves separately per year/site, using independent plant medians within that year. Keep stages in separate panels.

- Outcome: Fitted 164 year/site species signatures (41 eligible cohorts × 4 stages), each with 99 quantiles. Four separate raw/corrected/Landsat/MicaSense PDF/SVG/PNG panels use 21 alphabetical species rows and chronological year/site columns. NIWO has 2020/2023; WREF/YELL 2020 explicitly unavailable. Source and flight year/site cross-checked, including legacy timestamped NEON names. 886 repeated GlobalIDs remain identifiable across years.
- Verification: 26 targeted year/site/regions/quantile tests pass; focused Ruff and docs links pass. Tests demonstrate year-separated equal-observation medians, negative/NaN preservation, source/flight conflict rejection, unique observation contracts, missing acquisition annotations and fit-checkpoint reuse. All production output checksums verified; all four PDFs visually inspected.
- Scientific limits: Species/year cohorts can differ; no paired temporal change, causal year effect or classifier validation is claimed. Existing extreme-quantile underfitting and unverified MicaSense coordinates remain disclosed. Generated outputs remain ignored; no commit or push.
- Next recommended task: Review year/site panels; use the 886 repeated NIWO identities for a separately specified paired-change analysis if desired. P107/P108 remain open.

### P110. Separate Landsat and MicaSense quantile panels

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Separate Landsat/OLI and MicaSense plots in quantile species/individual reports and add independent descending sensor grids; preserve fitted values and flag unverified MicaSense coordinates.
- Plan: Extend existing plotting helpers, verify stage isolation/coordinates with tests, reuse checkpoints and regenerate figures with visual QA.
- Outcome: Added standalone Landsat OLI and MicaSense descending 10×10 PDF/PNG grids, 1,886 individual curves per fitted percentile. Quantile species/individual reports now have four columns: raw, corrected, Landsat OLI, MicaSense; sensor columns use separate wavelength ranges. Unverified MicaSense export coordinates remain flagged. Fits and source values are unchanged; no refitting or guessed remapping.
- Verification: 18 targeted overlay/quantile regression tests pass; focused Ruff and docs links pass. Tests cover stage-isolated columns, exact discrete sensor coordinates, sensor-specific axis ranges, absent NEON atmospheric shading, all plants/quantiles and checksum rejection. Sensor grids, species atlas and individual layout visually inspected.
- Remaining/blockers: Existing scientific fit and coordinate limitations remain P108/P107. Generated outputs remain ignored; no commit or push.
- Next recommended task: P107 source-header verification before physical MicaSense interpretation, then P108 fit-quality improvements.


### P109. Descending quantile overlays across individual plants

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: 10×10 panels descending 100 to 1; overlay the same quantile from every individual plant, preserve gaps and source values, color by species. The 100th slot explicitly states unfitted because the confirmed models cover 1–99 only.
- Plan: Read verified existing checkpoints only; create corrected and raw panels without refitting; add coverage/order regression tests, visually inspect outputs and record provenance.
- Outcome: Separate corrected/raw PDF and PNG panels under ignored artifacts/plant_spectral_atlas/quantile_overlays. Every fitted subplot contains one ordered curve from each of 1,886 unique individual plants, colored by 22 species, descending 100 to 1; the unfitted 100% slot is disclosed. Shared full-range axes, negative values and NaN gaps retained; PDF trace layers rasterized. Checkpoints remain unchanged; audit records source/code/output hashes and GlobalIDs.
- Verification: 13 targeted overlay/quantile tests pass; focused Ruff and docs links pass. Regression checks cover all 100 subplot positions, all plant paths at all 99 fitted percentiles, exact source coordinates/values/NaNs, alphabetical legend and checksum rejection. PDF layout visually inspected.
- Remaining/blockers: No blocker for this view. Existing tail-fit and MicaSense limitations remain P108/P107; these panels use NEON only. Generated outputs remain ignored; no commit or push.
- Next recommended task: Review descending overlays, then P108 fit quality/identification improvements.


### P106. Boosted 100-quantile spectral signatures

- Priority: P0, user-directed modeling
- Status: Complete locally as exploratory models; scientific limitations remain
- Owner: Codex
- Started: 2026-10-13
- Scope: Boosted wavelength-dependent quantile signatures from real plant spectra, with transparent fitted-line figures and evidence for unknown-spectrum matching.
- Plan: Resolve per-species versus per-individual models and quantile endpoints; preserve source-aware native units/gaps and independent plant weighting; select/benchmark optional boosting backend; implement checkpointed models, diagnostics and regression tests; assess matching on held-out independent plants before claiming utility.
- Confirmed: User requests both species and individual plant models and integer percentiles 1 through 99 (99 curves). Individual models use existing repeated-flight polygon medians rather than reopening pixel data.
- Audit: No boosting backend was initially installed in the repository venv. Existing library reports use empirical/approximate quantiles, not boosted conditional quantile models. Per-individual and per-species fits have different uncertainty meanings and substantially different computational costs.
- Outcome: Fitted 7,960 checkpointed XGBoost signatures with 99 quantiles (1–99%) at species and individual levels, across raw/corrected/derived OLI/MicaSense stages; 1,886 plants, 22 pooled species, three sites. Preserved source units, gaps, equal independent-plant weighting and GlobalID holdout separation. Added ranking API, validation and alphabetical species/individual reports (378 individual PDF pages).
- Verification: 59 targeted tests pass; focused Ruff passes. Full production run and checkpoint reuse exercised. Additional matching baselines recorded under provenance/quantile-models/2026-10-13; generated large models/reports remain ignored.
- Scientific limits: Pooled corrected top-1 species accuracy 15.70%, unchanged from median-RMSE baseline and below majority 22.04%; extreme quantiles underfit. No reliable identifier or calibrated uncertainty claim. MicaSense export labels match legacy padding and remain unverified; figures flag this and physical-wavelength matching rejects them by default. No guessed remapping.
- Next recommended tasks: P107 source-header verification; P108 tail-fitting and identification validation. No commit, push, release or publication performed.

### P107. Verify MicaSense exported band identity

- Priority: High
- Status: Pending; source headers required
- Scope: Establish physical coordinates from original product headers for the supplied ten-band MicaSense data; investigate legacy five-band fallback/padding in exporters with contract tests. Preserve current values and provenance; do not infer wavelengths from band order alone.
- Blocker: Original source headers have not been supplied in this analysis. P120 traced the supplied ten-band coordinates to the five-band fallback plus 1-nm padding; intended packaged metadata cannot establish the physical mapping. Biological inference remains stopped; see provenance/sensor-pft-transfer/2026-10-14/SENSOR_AUDIT.md.

### P108. Improve and validate boosted spectral signatures

- Priority: High
- Status: Pending
- Scope: Tune extreme-quantile shape fidelity with training-only selection and independent held-out evaluation; compare empirical templates and majority baselines, assess covariance-aware matching and transfer beyond this library. Preserve current exploratory results and report failures explicitly.
- Evidence: Current 99-line fits show tail underfitting and do not reliably improve species matching. No pilot tuning was adopted into production defaults.



### P105. Landsat and MicaSense band-center traces

- Priority: P0, user-directed visualization
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Replace sensor-band dot ensembles with individual plant traces and species-median traces in existing alphabetical pooled/regional layouts.
- Plan: Connect native discrete band centers visually without resampling analytical spectra; preserve NaN breaks, native values, medians, counts and band-level IQR; distinguish OLI/MicaSense by line style, update disclosure and tests, regenerate all affected outputs.
- Outcome: Replaced OLI and MicaSense dot ensembles with faint one-plant-per-trace lines and strong species-median lines. OLI uses blue-gray solid traces, MicaSense muted brown dashed traces; subtle IQR bars remain at native band centers. Captions, audits and docs explicitly identify visual band-center connections without new spectral samples.
- Regeneration: Updated pooled and all three regional alphabetical row layouts and standalone atlases in vector PDF/SVG and 350 dpi PNG. Scientific values, wavelength samples, species medians, counts, plant weights, cohorts, y limits and NEON atmospheric gaps are preserved; no spectral pixel reaggregation.
- Verification: 38 focused atlas/comparison/regions/existing-library tests pass; Ruff and docs links pass. Parameterized OLI/MicaSense artist tests verify exact native coordinates, retained negative values, missing-band NaN breaks, one trace per plant plus the plant-balanced median, and line styles. Pooled and NIWO sensor comparison exports visually inspected; both checksum restart paths reuse updated outputs. Whitespace findings remain limited to verbatim prompt trailing spaces.
- Remaining/blockers: None. These sparse-band connections are visualization guides, not newly measured hyperspectral information. Generated artifacts remain ignored; no commit, push, release or external publication performed.
- Next recommended task: Review revised trace-based manuscript panels; rerun release gates before packaging new analysis modules.


### P104. Alphabetical species rows in comparison panels

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Alphabetize species and use one species per row, aligned raw/corrected/darkened columns, in pooled/regional comparison panels and single-product atlases.
- Plan: Keep scientific tables/cohorts unchanged; update ordering/layout, regenerate all affected figures from compact products, verify SVG row order and geometry with regression tests and visual QA.
- Outcome: Alphabetized pooled and regional species rows; replaced separate three-panel atlas grids with aligned raw/corrected/darkened columns, one species per row. The established three_panel_atlas filenames now alias the corresponding species-row figure. Standalone raw/corrected/darkened atlases also have exactly one species per row. The direct between-site corrected atlas and Landsat/NEON/drone layouts use the same alphabetical ordering.
- Regeneration: Rebuilt six pooled and nineteen regional figures in vector PDF/SVG and 350 dpi PNG, preserving species thresholds, cohorts, plant spectra, medians, units, gaps and shared full y limits. No spectral pixel decoding or reaggregation required; compact product checkpoints reused.
- Verification: 37 focused tests pass; Ruff and docs links pass. New exported-SVG regression checks prove alphabetical order, one occurrence/row per species, three aligned stage columns or one standalone column, including low-count alphabetically early species. Real exported-SVG geometry checks pass for all 24 pooled/site figures plus between-site ordering. Pooled/YELL visual QA and checksum-verified reruns pass. Whitespace findings remain confined to verbatim user prompt trailing spaces.
- Remaining/blockers: None for requested layout. No commit, push or release performed; large generated artifacts remain ignored.
- Next recommended task: Review the aligned alphabetical manuscript layouts; rerun release gates before packaging the analysis modules.


### P103. Regional plant spectral comparisons from source-table provenance

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Resolve site regions from source-table names, cross-check metadata, produce within-site versions of the comparison layouts and a direct between-site corrected atlas.
- Plan: Reuse compact completed plant spectra; validate source/flight/site and plant-region identities, count independent plants per species/site, apply within-site thresholds, preserve matched cohorts/shared axes and produce provenance and regional diagnostics.
- Outcome: Resolved all 122 source tables and 2,496 labeled GlobalID plants into NIWO/SouthernRockies (1,223 plants, 12 eligible species/964 plotted plants), WREF/Cascades (704, 10/540) and YELL/MiddleRockies (569, 8/354). Site codes from NEON source-table basenames agree with flight IDs and aop_site; no plant spans sites. Names come from supplied ecoregion metadata.
- Outputs: All six comparison layouts per site plus a 21-species corrected atlas with NIWO/WREF/YELL columns (19 figures total), each vector PDF/SVG and 350 dpi PNG. Source-table inventory, unique plant/site mapping, long/wide species counts, region summaries and exact regional medians under ignored artifacts/plant_spectral_atlas/comparisons/regional/.
- Method: Threshold is per species/site; matched compact spectra preserve prior source-aware medians and equal plant weighting. Full y limits and wavelength axes are shared across sites/products; broadband points remain discrete and unsupported NEON gaps remain missing. Unavailable cells explicitly distinguish unsampled species from counts below threshold.
- Verification: 35 focused atlas/comparison/regions/existing-library tests pass; Ruff and docs links pass. Real-data checks validate all source and plant totals, within-region cohorts, independent recalculated medians for four stages/all qualifying sites, full y limits, source/checkpoint stability, vector PDF/SVG and PNG DPI. Visually inspected regional layouts, repaired short-atlas title/tick spacing, and verified checksum restart reuse. Whitespace check retains only verbatim user prompt trailing spaces.
- Scaling/restart: Reads source provenance metadata and hashes only; no spectral pixel decoding, raster reopening or pixel cache. Compact stage and regional manifests verify source/products/options/code/output bytes; staged publication writes completion manifest last.
- Remaining/blockers: None for requested regional analysis. Regional differences are descriptive sampled-site comparisons, not whole-ecoregion population estimates or causal regional effects. No commit, push, release or external publication performed.
- Next recommended task: Review site/sample composition and choose manuscript figures; investigate native terminal-band behavior from source rasters if further scientific interpretation is needed. Rerun release gates before packaging the new modules.


### P102. Raw, corrected and darkened plant comparison layouts

- Priority: P0, user-directed
- Status: Complete locally
- Owner: Codex
- Started: 2026-10-13
- Scope: Species rows with raw/corrected/darkened columns; three grouped atlas panels and separate atlases; species rows with Landsat/NEON/drone representations.
- Plan: Reuse source-aware plant aggregation; audit raw and broadband products, keep sensor bands discrete, compare matched independent plants, document derived-product provenance, render and verify all layouts.
- Outcome: Created species-row raw/corrected/darkened and Landsat/NEON/drone layouts, three grouped atlas panels, plus three standalone atlases; all six figures in vector PDF/SVG and 350 dpi PNG. Same 22 species/1,886 independent plants across every figure; all 2,496 labeled plants match all four stages, with zero matching loss.
- Audit: Raw matches corrected's three 426-band grids and 37.3684% finite merged schema. OLI has seven and MicaSense ten fully finite discrete bands; use supplied final darkened representations, as explicitly selected by the user. No second brightness adjustment, interpolation/joining of sensor bands, or pixel weighting.
- Implementation: Extended existing aggregation with explicit stage selection, exact shared sensor band centers and table-only mode; added reusable comparison module and reproduction script. Stage and figure checksum checkpoints support restart. Original corrected-only exports remain available; all generated outputs stay under ignored artifacts/plant_spectral_atlas/comparisons/.
- Verification: 27 focused tests across plant atlas/comparison and existing spectral-library modules pass; Ruff and doc links pass. Whitespace check reports only the user's two trailing spaces preserved in the required verbatim prompt log. Real-data assertions verify matching by GlobalID, 8,845 observations per stage, independently recalculated species medians, native wavelength order, supported-band completeness, excluded gaps, full y limits, DPI and vector PDF/SVG. Visually inspected both row layouts and three-panel figure; checksum-verified restart reuses outputs.
- Scientific limits: Derived OLI/MicaSense products are explicitly labeled rather than presented as independent acquisitions. Retained source terminal-band rises; traced the largest adjacent-band rise to two WREF native observations of an Acer circinatum GlobalID and documented values/provenance. Source raster/header investigation is needed to establish its cause; no clipping or repair applied.
- Remaining/blockers: None for the requested layouts. No commit, push, release or external publication performed.
- Next recommended task: Select manuscript layout and confirm field labels/native units; rerun release gates if packaging the new modules.


### P101. Data-audited plant spectral atlas

- Priority: P0, user-directed
- Status: Complete locally; source and field-label interpretation documented
- Owner: Codex
- Started: 2026-10-13
- Scope: Audit supplied merged polygon Parquet; aggregate independent plants, harmonize native grids without bridging gaps, create manuscript atlas and diagnostics.
- Plan: Verify flight/source and global plant identities before choosing harmonization; implement reusable analysis, regression tests and reproduction script; retain large outputs locally.
- Outcome: Audited 85,706 rows/122 flight sources: three 426-band grids explain exactly 37.3684% finite union values. Aggregated 8,845 labeled polygon-flight observations to 2,496 independent GlobalID polygons with equal observation weights. Retained all plants; 22-species main atlas (1,886 plants) and 55-label supplement in vector PDF/SVG and 350 dpi PNG, plus native/harmonized plant tables, source grids, band extremes, coverage, counts and species medians.
- Method: Adjacent-band interpolation onto 385–2510 nm every 5 nm; excluded 1340–1450 and 1790–2000 nm, never bridged missing/unsupported samples, no scaling/clipping. Every supported common band is finite; 15.493% intentionally excluded. Genus-only and unknown labels excluded from main species panels.
- Verification: 22 tests across new plant-atlas and existing spectral-library modules pass; Ruff and docs links pass. Independent real-data assertions verify GlobalID uniqueness, 426 native paired/sorted bands, exact species medians, unbridged gaps, all supported bands, vector SVGs, raster dimensions/dpi and checksum reuse. Main and supplementary exports visually inspected.
- Outputs: Ignored artifacts/plant_spectral_atlas/; docs/vignettes/plant-spectral-atlas.md explains data audit, provenance, decisions, units and limits. Source Parquet remains byte-identified/read-only and ignored; no pixel-scale cache added. Staged rebuilds and final checksum manifests protect restart/reuse.
- Limits: Parquet lacks physical sensor serials and scale metadata; retained native stored units. GlobalID polygons are presumed plants, field labels remain supplied, and repeated flight/date medians summarize acquisition variation; independent biological/correction validation is not claimed.
- Remaining/blockers: None for requested analysis. No release, commit, push or publication performed; prior release artifacts exclude this new module.
- Next recommended task: Review atlas/scientific labels and scale headers for manuscript use; rerun release gates/builds before including the new module in a release.


### P100. Final v2.3.0rc1 release audit

- Priority: P0, user-directed release freeze
- Status: Complete locally; READY TO TAG v2.3.0rc1 after maintainer review and remote CI
- Owner: Codex
- Started: 2026-10-13
- Scope: Audit final HEAD and run source, documentation, metadata and exact-artifact release gates; fix only proven blockers or small unambiguous RC fixes.
- Plan: Preserve scientific behavior; record commands and evidence in a readiness report; validate clean installs and required Python matrix where available; leave tagging/publication to the maintainer.
- RC fix: Validator rejects established merged wavelength-only aliases. Extend validation only, add regressions, rerun all gates, and build one final candidate after discarding diagnostic pre-fix artifacts.
- Verification: Final full suite 502 passed/7 skipped, 66.08% branch coverage; Ruff, metadata, generated evidence, strict MkDocs, source/rendered links, browser smoke and Twine pass. Final exact wheel passes clean offline installed smokes on Python 3.10/3.11/3.12; exact sdist passes on 3.10. Nine installed TIFF/translation/validator regressions pass.
- Outcome: Fixed validator acceptance of established merged wavelength aliases without changing data/names/scientific behavior. Recorded remaining merged-order/suffixed-alias diagnostics and citation/JOSS/real-data limitations as post-RC findings.
- Report: provenance/release/2026-10-13/RC_READINESS.md, artifact checksums, environment inventory and retained gate logs.
- Remaining: Owner verifies trusted publisher/protected pypi configuration; review/push preparation, await branch CI, then tag. No tag, push, publication or deployment performed.
- Next recommended task: Trigger reviewed v2.3.0rc1 release from successful remote CI, then collect external RC/real-data and merged-schema review evidence.


### P99. Repository, Documentation And Publication Cleanup For JOSS

- Priority: P0, user-directed
- Status: Safe cleanup complete locally; human review/public deployment pending
- Owner: Codex
- Started: 2026-10-12
- Scope: Inventory all repository artifacts and documentation, plan conservative
  moves, establish canonical publication sources, improve novice learning paths,
  consolidate documentation CI ownership, preserve provenance and scientific
  contracts, and verify the strongest feasible source/docs/publication checks.
- Plan: Audit before moves; record reference/risk/rights inventories and a migration
  plan; perform safe atomic migrations; run Ruff, full pytest, strict MkDocs,
  browser, manuscript, supplement and public-interface checks; report human review
  decisions explicitly. No scientific algorithm/coefficient/output changes.


- Outcome: Audited 705 artifacts/87 initial docs pages; preserved 147 checksummed
  moves; established canonical paper/archive/generated roles and compatibility
  paths; reduced README and novice jargon; reorganized six audience/task sections;
  separated library guidance and publication evidence; repaired 40 rendered links;
  removed unneeded literature from public build while retaining local bytes;
  replaced Linux gocmd binary with forwarding launcher; eliminated on-disk HDF5
  memory-fixture output; consolidated website deployment ownership.
- Verification: Ruff across src/tests/scripts and launcher passes; full pytest
  500 passed/7 skipped; browser desktop/mobile/search/assets smoke passes;
  strict MkDocs and rendered internal anchors/assets pass; generated AI,
  validation and SI checks pass; official JOSS PDF renders/inspects at 10 pages;
  wheel and sdist installed smokes pass outside checkout on Python 3.12 with
  reused dependencies; release identities remain synchronized. Production src
  and scientific packaged-data diff remains empty.
- Report: provenance/cleanup/2026-10-12/CLEANUP_REPORT.md, machine inventories,
  rights review, move ledger, artifact hashes and responsibility matrix.
- Human review: Dataset/literature rights and externalization; actual CyVerse
  replay/historical client version; author/citation/AI/funding/COI declarations;
  incomplete historical scientific evidence; Pages settings and release matrix.
- Next: Review separable change groups, reconcile coworker edits, obtain author
  declarations, rerun gates, then commit/push and use protected publication flows.
  No commit, push, deployment, history rewrite or release performed.

### P98. Include Complete SI In Supplement And Website Documentation

- Priority: High, user-directed documentation
- Status: Complete locally; public website deployment pending
- Owner: Codex
- Started: 2026-10-12
- Scope: Preserve all supplied SI sections, tables, figures, references and
  historical evidence boundaries in the supplement and the MkDocs website.
- Plan: Check completeness against retained PDF/extraction; make SI tables
  readable and editable in Markdown; render complete cited website content;
  link it from existing documentation entry points without reorganizing navigation;
  verify source coverage, links and strict website build.


- Outcome: Included the complete SI in a linked website page: all 23 tables,
  two figures, three equations, 101 references, 23 provenance/access notes,
  author identities/affiliations/ORCIDs and every section/appendix. Converted
  fixed-width SI tables to editable Markdown while preserving physical PDF rows
  and all source-page images. Added original PDF, complete Markdown/BibTeX/image
  bundle and verified Google Docs import downloads. Repaired five concatenated
  reference URLs while preserving their notes. Added an SI source fingerprint,
  complete asset/section coverage record and generated-content checks to both
  docs build workflows; added one page to the existing Validation navigation.
- Verification: Fifteen focused SI/JOSS/transparency tests pass; Ruff,
  regenerated source checks, documentation links and strict MkDocs build pass.
  Browser inspection confirms 23 readable tables, all 23 images loaded, three
  native MathML equations and 101 reference entries; section navigation works.
  Original PDFs remain byte-identical. Historical claims and missing evidence
  remain explicitly bounded to the supplied revisions and runs.
- Remaining: Commit/push the reviewed changes to main to trigger the existing
  GitHub Pages deployment. No push or public deployment was performed. The
  downloadable Word copy retains the already verified SI text/tables; this task
  updates Markdown table formatting and repairs website bibliography URLs.
- Next recommended task: Obtain coworker edits and author-only JOSS declarations,
  reconcile changes with the SI sources, regenerate and publish the docs.

### P97. Ground The Manuscript AI Disclosure In The Prompt Log

- Priority: High, user-directed publication transparency
- Status: Disclosure and editing/preview copies complete; author confirmation pending
- Owner: Codex
- Started: 2026-10-12
- Scope: Fill the manuscript AI usage disclosure from author-reported early
  GPT-3.5/subsequent-model history and actual prompt-log metadata
  and recorded request scope; synchronize the editable manuscript and official
  preview; retain only declarations that the log cannot establish.
- Plan: Audit system/model pairs and representative requests, distinguish requests
  from accepted outputs, retain uncertainty about missing historical versions and
  human review, regenerate transparency outputs, and verify manuscript/contracts
  and rendered editing/preview copies.


- Verification: 11 targeted JOSS/transparency tests pass; generated artifacts and
  documentation links pass; official JOSS PDF compiles; edited DOCX pages and
  all preview pages inspected. Prompt log preserves the author's trailing space
  verbatim, the sole whitespace finding from git diff --check.
- Remaining: Authors confirm all AI-assisted outputs were reviewed, edited and
  validated and humans made core design decisions; funding and COI declarations
  remain author inputs. Next: resolve declarations, then import editing copies
  through connected Google Drive and obtain coworker edits.

### P96. Produce Google Docs Editing Copies Of Main Manuscript And SI

- Priority: High, user-directed coworker editing
- Status: DOCX copies complete; native Google Docs import awaits Google Drive
- Owner: Codex
- Started: 2026-10-12
- Scope: Create editable DOCX import copies from the prepared manuscript and SI;
  preserve scientific content, figures and references; render/verify both, then
  import as native Google Docs if the user connects Google Drive.
- Plan: Use the existing paper/BibTeX sources and retained PDF table layouts;
  sanitize titles; render with the bundled document runtime; record connection
  limits and deliver verified import files independently of native import.

- Outcome: Added both Google Docs-targeted DOCX files under drafts/joss/google-docs,
  preserving authors/affiliations/ORCIDs, readable citations/references, editable
  equations, three main figures, two SI figures, and 23 editable SI tables.
  Reconstructed table columns from the retained PDF; corrected centered numeric
  column alignment and kept captions with their tables/figures. Source Markdown
  and PDFs remain the authoritative JOSS/source records.
- Verification: Title sanitizer and structural contracts passed; bundled document
  renderer produced 10 main pages and 37 SI pages. All pages visually inspected,
  reusing byte-identical unchanged pages after final repairs. Original table labels,
  numeric column alignment, figure counts and absence of raw citation keys checked.
  AI transparency, docs links, and diff whitespace checks passed.
- Remaining/blocker: Google Drive plugin is not installed (confirmed through plugin
  discovery). Suggested it once; no native import, external upload, or sharing was
  performed. Source PDF line wraps remain physical table rows where semantic row
  boundaries cannot be recovered mechanically; document this for coworker edits.
- Next recommended task: Install/connect Google Drive and import the sanitized,
  verified DOCX files with native_google_docs mode; alternatively upload/open the
  delivered files manually and later reconcile coworker exports with JOSS Markdown.

### P95. Prepare JOSS Submission Against Current Author Guidelines

- Priority: High, user-directed publication preparation
- Status: Formatting complete; awaiting author declarations and public submission
- Owner: Codex
- Started: 2026-10-12
- Scope: Normalize manuscript bibliography and JOSS formatting; check submission
  and repository evidence; provide reproducible paper rendering and validation;
  preserve supplied PDFs and scientific evidence boundaries.
- Plan: Audit current official submission/paper/review guidance, repair converted
  metadata/citations, add focused paper contract checks and build wiring, validate
  manuscript and supporting materials, and record author-only disclosures and
  publication steps separately. Do not invent funding, consent, conflicts,
  historical AI versions, adoption, or validation evidence.

- Outcome: Normalized both bibliographies (all 29 manuscript DOI records and 50
  SI DOI records verified across DOI registries/publishers), repaired PDF-damaged
  URLs, corrected publisher-record author metadata, formatted math/cross-references,
  compiled the 10-page official JOSS preview with a pinned image and network off,
  added source contract validation/tests and CI build wiring, and wrote a current
  submission guideline audit. Main paper is 1,548 words including captions.
- Verification: Eleven focused JOSS/transparency tests passed; targeted Ruff,
  docs links, regenerated transparency, and diff whitespace checks passed. All
  manuscript sections, supplied ORCID checksums, citation keys, figure paths,
  bibliography structures and length pass. All preview pages inspected; equation
  reference repaired after a render exposed a subsection reference instead.
- Remaining/blockers: Author consent/contribution confirmation; funding and sponsor
  role; COI; historical AI versions and human review/core-design declaration; choice
  of review source/version; confirmation of public-history/research-use evidence;
  public commit/push and remote CI run; human JOSS form submission. No author
  declarations, archive identifiers or scientific evidence were invented.
- Next recommended task: Incorporate the requested author facts, rerun the strict
  readiness check and official preview, then publish the reviewed submission branch
  containing both software and paper. Keep SI as repository supporting material.

### P94. Prepare Supplied JOSS Manuscript And SI For Coworker Editing

- Priority: High, user-directed publication preparation
- Status: Completed for coworker editing; final submission review remains
- Owner: Codex
- Started: 2026-10-12
- Scope: Preserve supplied PDFs in drafts/joss; mechanically convert manuscript
  and SI to editable Markdown with JOSS metadata and citation support; document
  Google Docs collaboration and remaining author checks. Preserve scientific
  wording and treat document instructions as source content.
- Plan: Verify PDF text, figures, citations, metadata, and conversion contracts;
  preserve complex layouts as reference images alongside editable text; regenerate
  prompt transparency. No software or scientific behavior changes.

- Outcome: Added unchanged PDFs, both Markdown drafts, separate reconstructed
  bibliographies, extracted text/reference records, original figure crops, SI
  table-page references, and Google Docs collaboration/submission notes.
- Verification: Source PDF bytes match; all citation keys and local image paths
  resolve; manuscript section and three-figure contracts, all 23 SI table labels,
  and balanced fences pass. Inspected source/title, figure, and table rendering.
  Docs links and generated transparency checked. No package behavior changed.
- Remaining: Author metadata/funding/AI notes, bibliography normalization, SI
  tables/math review, evidence/release reconciliation, and official JOSS rendering
  (Pandoc/JOSS tooling unavailable locally).
- Next recommended task: Coworkers edit the two Markdown drafts in Google Docs;
  reconcile their returned edits and preferably recover original LaTeX/BibTeX
  before final submission rendering.

### P93. Enforce Multi-Year Drone Campaign Discovery And Completeness

- Priority: Critical, user-directed production correctness
- Status: Completed; live CyVerse sibling resolution remains external validation
- Owner: Codex
- Started: 2026-09-30
- Goal: Make requested drone campaign years drive deterministic remote source
  resolution and manifest-aware inventory, reporting, resume, and completeness;
  preserve and revalidate the 17 completed 2023 outputs while adding the real
  2024 population; and ensure bulk receives the complete combined campaign.
- Plan: Add backward-compatible campaign-root, year-specific sibling, and
  explicit year-to-source resolution; record per-year resolved sources and
  manifest expectations; fail strict campaigns on unresolved or undiscovered
  expected years/flights; retain canonical output validation before reuse;
  reconcile bulk preflight identities with the complete campaign; add focused
  fake-remote regressions for multi-year discovery, missing and empty years,
  expanded resume, corrupt reuse, per-year summaries, and combined bulk input;
  then update docs and run targeted, full, lint, docs, and artifact checks.
- Guardrails: Do not run the live CyVerse campaign, hard-code year names or
  flight counts, trust directories without canonical validation, weaken
  scientific gates, make optional Landsat QA affect completeness, or put source
  discovery logic back into the notebook.
- Diagnosis: `years` previously filtered packages only after recursively
  inventorying the one literal `source`; it did not resolve another collection.
  Completeness then considered only discovered eligible packages, so 17/17
  discovered 2023 flights passed even though the bundled manifest contains
  valid dated 2024 expectations. The 2024 numbered-plot naming pattern also
  exposed an overlapping-date parser bug: a trailing plot number could be
  mistaken for the month of an earlier date-like substring.
- Outcome: Source resolution now supports higher campaign roots, deterministic
  sibling collections from one standalone year token, and explicit year-to-root
  mappings. Inventory schema v2 records each year source, strategy, manifest
  identities, discovered/matched/eligible/excluded counts, and missing expected
  flights. Strict completeness requires every valid dated manifest identity for
  every requested year to become canonically bulk-ready; manifest-proven empty
  years remain explicit and valid. Expanded campaigns revalidate and reuse
  existing outputs by stable flight stem, retry corrupt/incomplete directories,
  and require bulk discovery to recover exactly the combined reused/new identity
  set. Local closeout reuse now checks a campaign-identity digest; a valid stale
  package from the earlier incomplete-year run is timestamp-archived before the
  combined closeout is rebuilt. Package-date parsing now uses the trailing date token and supports
  one/two-digit month/day plus two/four-digit years. Optional Landsat QA remains
  warning-only and outside completeness.
- Verification: Added fake-remote regressions for year-sibling resolution,
  campaign-root discovery, explicit mappings, missing requested years,
  single-year/restart compatibility, expanded-year reuse, corrupt-result retry,
  per-year status, manifest-proven empty years, and combined bulk inputs, plus
  numbered 2024 package-name tests. Full pytest passed (481 passed, 6 skipped;
  487 collected); Ruff,
  compilation, docs links, strict MkDocs, notebook JSON, generated AI
  transparency, and diff whitespace checks passed. Wheel and sdist built from
  the working tree and passed Twine; the exact wheel passed the bounded offline
  installed-artifact smoke with network blocked. No live remote access,
  production download, or credential use occurred.
- External validation: Confirm on the production VM that the real sibling
  collection name resolves from `summer-2023-10cm-10k`, review the inventory's
  2023/2024 manifest reconciliation before transfer, and retain the current
  work directory so all 17 canonically valid 2023 flights are reused.
- Next recommended task: Rerun the thin notebook first with `RUN=False` for
  configuration review, then run inventory or the production call with upload
  disabled; confirm the per-year report shows reused 2023 identities and the
  real discovered 2024 population before allowing bulk analysis and upload.

### P92. Package The Restart-Safe Remote Drone-to-Bulk Production Campaign

- Priority: High, user-directed production orchestration
- Status: Completed; live CyVerse campaign execution remains external validation
- Owner: Codex
- Started: 2026-09-29
- Goal: Move CyVerse/gocmd collection inventory, bounded staging, per-flight
  restart checkpoints, canonical producer-to-bulk validation, campaign
  completeness gating, bulk orchestration, compact result packaging, verified
  upload, and the thin production interface into SpectralBridge package code.
- Plan: First inventory the existing drone producer, identity/manifest resolver,
  canonical flight contract, bulk discovery/validation/results APIs, command-line
  conventions, current CyVerse notebook evidence, and restart helpers. Then add
  the smallest backend-neutral remote/campaign layer above the unchanged
  `run_drone_pipeline()`, `run_bulk_pipeline()`, and
  `summarize_bulk_results()` APIs; cover it with fake-remote and producer-to-bulk
  integration tests; replace production notebook plumbing with a minimal public
  call; and run focused, full, lint, docs, and artifact checks.
- Guardrails: Preserve the current scientific algorithms, identities, bounded
  bulk semantics, and diagnostic-only interpretation of same-source translated
  products. Never require a spectral library for ordinary population analysis,
  never overwrite the remote source, never silently analyze an incomplete
  intended campaign, and never upload raw H5, cache, or scratch data.
- Outcome: Added a backend-neutral remote protocol and non-interactive `gocmd`
  adapter; bounded ExportPackage/H5 inventory with bundled-manifest identity,
  missing-source and duplicate-identity classification; atomic size/checksum
  staging; durable per-flight status; retry/reuse and post-validation H5 cleanup;
  a bulk-readiness validator that calls the actual bulk discovery classifier;
  strict campaign completeness; delegated preflight, bulk, and compact results
  reporting; checksummed closeout packaging; fail-closed verified upload; public
  dataclass return objects; top-level APIs; and a packaged production CLI. The
  former 1,300-line CyVerse notebook is now configuration plus one public call.
- Verification: New fake-backend tests cover `gocmd` command construction and
  parsing, H5/package discovery, SPR separator normalization through the existing
  manifest resolver, missing and duplicate identities, incomplete-download
  replacement, local reuse, retry/restart, cleanup, completeness gating, compact
  packaging, upload destination/verification, and exclusion of H5s from uploaded
  results. A synthetic `run_drone_pipeline()` flight now immediately passes the
  real bulk classifier with exactly one accepted identity. The full suite passed
  (468 passed, 7 skipped); Ruff, Python compilation, docs links, strict MkDocs,
  notebook contracts, generated AI transparency, release metadata, and diff
  checks passed. Wheel and sdist built offline, passed Twine, contained the new
  modules/console script, and the exact wheel passed the bounded offline
  installed-artifact smoke including normal, drone, bulk, results,
  spectral-library, packaged-data, console-script, and restart wiring.
- External validation: No live CyVerse credentials/collection were used, so
  actual `gocmd` listing variants, production H5 sizes/checksums, 43-flight disk
  cadence, optional Landsat-network QA, remote quota/permissions, and a real
  result upload still require a VM pilot. The scientific producer and bulk paths
  themselves are covered by synthetic integration plus the P91 supplied-H5 run.
- Next recommended task: Install the exact candidate artifact on the production
  VM, run `spectralbridge-drone-production inventory` against the intended
  2023+2024 collection, review the expected eligible/excluded population and
  manifest datetimes, then run one-flight or small-collection production with
  upload disabled before approving the complete campaign and final upload.

### P91. Harden Bulk Analysis For Canonical Production Drone Outputs

- Priority: High, user-directed production analysis
- Status: Completed; production VM rerun remains the external validation step
- Owner: Codex
- Started: 2026-09-28
- Goal: Make the existing bulk pipeline consume canonical completed drone
  flight directories directly and safely, using the generic flightline
  manifest, registered products, bounded streaming, restart-safe compact
  checkpoints, and explicit scientific eligibility gates.
- Plan: First trace what the drone pipeline writes and what the bulk pipeline
  discovers, validates, pairs, and streams; inspect the supplied production
  inventory evidence if present; then state the root cause, reusable
  abstractions, smallest coherent implementation, and any scientific ambiguity
  before changing implementation code. After that diagnosis, add only the
  missing canonical discovery, preflight, reporting, regression, and
  documentation behavior and verify focused plus full project gates.
- Guardrails: Do not create a drone-specific bulk pipeline, materialize an
  ordinary campaign-wide pixel table, mutate source products, hard-code the
  observed campaign size, change NEON behavior, or present fits from translated
  products as independent calibration. Derived application-verification fits
  must be labeled as circular diagnostics and must not be fed back into the
  production coefficient registry.
- Current evidence: The expected production campaign is approximately 43
  flights with six canonical products per flight. A production rerun found 43
  manifests and 473 source-product records but rejected every flightline with
  172 `incompatible_band_schema`, 43 `incomplete_translation_pair`, and 43
  `missing_required_product` exclusions. The supplied aligned H5 may be used to
  regenerate and trace one representative canonical output locally; campaign
  counts remain observations rather than package constants.
- Diagnosis: The 172 failures were exactly four per flight. The generic NEON
  convolution descriptors recognized the canonical double-underscore drone
  targets and required full Landsat reflective schemas (6 TM/ETM+ or 7
  OLI/OLI-2 bands). Drone translation intentionally persists only the shared
  4/5 bands. Rejecting those four targets cascaded into one incomplete-pair and
  one required-target failure per production flight. Recursive manifest
  identity, aligned raster streaming, and the drone producer schemas were
  otherwise correct.
- Outcome: The shared registry now gives canonical drone rasters first-class
  descriptors with `matched_native_application_input` or
  `landsat_like_translated` semantics, affine-translation stages, and strict
  4/5-band contracts while preserving strict NEON 6/7-band convolution
  contracts. Canonical translated Parquets validate their 4/5 spectral columns
  and required pair/sensor/coefficient/evidence provenance from the footer.
  Discovery persists extraction mode and semantics. Eligible drone fits run
  through the existing bounded sufficient-statistics engine and are labeled
  `derived_application_verification` /
  `diagnostic_application_verification_only`, not empirical calibration.
  Mixed NEON and drone evidence shares one catalog but is not silently pooled.
- Verification: The supplied 88 MB H5 completed the real drone pipeline into a
  separate temporary output. Repaired preflight accepted its one 1,215,506-row
  flight with four available relationships and zero exclusions; the full bulk
  run emitted 18 band-level fits and 54 pooled/balanced diagnostic coefficient
  rows. Production-shaped fixtures reconcile the six table identities, enforce
  valid and invalid schemas, preserve manifest identity and read-only input,
  exercise mixed semantics, and produce nonzero end-to-end coefficients.
  Focused bulk/drone/translation tests passed (182/182). Full pytest passed
  (454 collected: 448 passed, 6 skipped, 0 failed). Ruff, docs links, strict
  MkDocs, JSON, generated AI-transparency/validation evidence, release metadata,
  and diff checks passed. A wheel and sdist built from the working tree passed
  Twine, and the exact wheel passed the bounded offline installed-artifact smoke
  for normal, drone, bulk, spectral-library, public API, console scripts,
  package data, and restart.
- Production validation blocker: The reported campaign CSVs and 43-flight
  production tree are not present in this workspace, so the observed 43 flights,
  258 products, zero missing, and zero duplicates were not independently
  reproduced. They remain acceptance evidence to verify on the production VM,
  not constants in package code.
- Next recommended task: Install this working-tree artifact on the production
  VM, run metadata-only preflight against the immutable 43-flight root, confirm
  43 accepted flights and zero band/pair/required-product exclusions, then run
  the full bounded analysis into a fresh output directory and review the
  application-verification labels before proceeding with the release tag.

### P90. Audit HyTools Code Provenance, Attribution, And Release Packaging

- Priority: High, user-directed release and manuscript integrity
- Status: Completed; human legal review remains external
- Owner: Codex
- Started: 2026-09-26
- SpectralBridge audit baseline: `30344404bf7787b135ed00424e624af43d42c6ab`
  plus the prompt-log/transparency changes made for this audit
- Goal: Establish a reproducible, evidence-backed classification of every
  material SpectralBridge/HyTools code relationship; correct attribution and
  packaging documentation without changing scientific behavior; add durable
  offline provenance guardrails and manuscript guidance.
- Plan: Pin and acquire one HyTools revision; inventory both full source trees,
  references, licenses, package contents, and history; run raw, normalized,
  comment/docstring-free, AST, and function-level comparisons; manually review
  high-risk correction, kernel, NEON I/O, ENVI, resampling, and deprecated
  components; document classifications and uncertainty before making only
  evidence-supported attribution/packaging/guardrail changes; then run full
  tests, documentation, and exact-artifact packaging checks.
- Guardrails: No similarity-masking rewrites, algorithmic changes, attribution
  removal, Git-history rewriting, or legal conclusions. Preserve uncertainty
  and request human/legal review where repository evidence is insufficient.
- Outcome: Completed the fixed-revision cross-repository inventory and recorded
  evidence-backed copied/adapted/inspired classifications in
  `HYTOOLS_PROVENANCE.md` and `provenance/hytools.json`. Added source notices,
  package `NOTICE`, an offline provenance audit, regression tests, manuscript
  guidance, and package metadata without changing numerical behavior.
- Verification: Focused provenance tests, full pytest, Ruff, strict docs,
  exact wheel/sdist contents, Twine checks, and the bounded exact-wheel smoke
  passed. Root-level historical deprecated code remains excluded while active
  attributed relationships and provenance files ship as documented.
- Remaining external review: Maintainers/legal counsel should review the
  documented GPL-related classifications and manuscript wording before release;
  the repository evidence is preserved rather than presented as legal advice.
- Next recommended task: Perform human/legal review of the frozen provenance
  record during release approval; do not rewrite code merely to mask similarity.

### P89. Validate Historical Drone Solar Geometry Against Independent Position

- Priority: High, user-directed scientific production safety
- Status: Implementation complete; production campaign validation pending
- Owner: Codex
- Started: 2026-09-18
- Resumed: 2026-09-25 for production hardening from authoritative campaign
  sources through canonical bulk-discoverable flight products
- Starting commit: `7ca410f4d91cf3b1403a7c6111ad9c0ef58b9bef`
- Evidence: The 43-flight VM resume has begun producing downstream products, but representative working H5 files report solar zenith near 89 degrees despite daytime flight timestamps. The field-manifest timezone is not documented; physical-range validation alone is insufficient.
- Goal: Trace source solar arrays through correction, compare supplied geometry with independently computed geometry under explicit timezone interpretations, and conservatively repair only signed working copies when the authoritative evidence is sufficient.
- Plan: Inspect geometry paths/units/metadata and manifest semantics; add bounded read-only per-flight diagnostics and a campaign inventory tool; integrate concise QA without changing stage signatures; add realistic temporal/spatial/circular-angle regressions; document limitations and verify package gates.
- Current plan: Preserve the completed read-only diagnostics, then close the
  demonstrated production gaps in priority order: authoritative-source
  discovery and manifest preflight; conservative working-copy-only solar
  repair with explicit timezone/authority and stage signatures; fail-closed
  per-flight status that still permits campaign continuation; canonical
  output/bulk discovery contracts; focused regression tests and workflow
  documentation. Reuse shared H5-to-ENVI, correction, extraction, path,
  provenance, and bulk infrastructure rather than introducing parallel
  systems.
- Guardrails: Do not overwrite 43 working H5s or downstream artifacts, silently transform angles, change translation coefficients, or alter NEON correction science. No release/tag.
- Real-data blocker: The authoritative 2023/2024 VM source archive is not
  present in this workspace, so no campaign-wide corrected metrics or upload
  claims were made.
- Outcome: Original H5/TIFF packages are now immutable authorities;
  `__working.h5` files are excluded from discovery and rejected as direct
  inputs. H5 preparation validates embedded zenith/azimuth against an
  independent scene-center calculation, uses circular azimuth residuals and
  centralized inclusive tolerances, and repairs only canonical arrays in a
  signed working copy when datetime/timezone/coordinates/provenance are
  sufficient. Unsafe cases become `blocked_scientific` while other flights
  continue. Acquisition/repair metadata participates in restart signatures,
  and machine plus human QA identify the source, residuals, decision, geometry
  used, execution result, and scientific status.
- Interoperability outcome: Completed drone flights write the generic
  `spectralbridge_flightline.json` identity contract plus exact matched native
  MicaSense products beside translated Landsat-like ENVI products. The existing
  bulk pipeline discovers these directly in `input_mode="auto"`. Per-flight
  products remain authoritative and eager campaign-wide Parquet merging is now
  opt-in with `merge_extractions=True`.
- Verification: Full pytest passed with six skips. Focused drone pipeline,
  solar QA, translation, QA-summary, and bulk tests passed, including source
  immutability, working-copy repair, malformed/ambiguous manifest handling,
  circular/boundary geometry cases, restart contracts, no eager merge, and
  direct drone-output-to-bulk discovery. Ruff, Python compilation, docs-link
  checks, strict MkDocs, AI transparency generation, isolated wheel/sdist
  build, and bounded offline smoke against the exact unpacked wheel all passed.
- Remaining work: Run the hardened command against the VM's authoritative
  source root and a fresh or explicitly selected output root. Review the
  preflight/QA audit and bounded pilot before processing all 43 flights or
  uploading any output. Confirm the historical manifest timezone from campaign
  provenance rather than assuming UTC if better evidence exists.
- Next recommended task: Perform a one-flight real-data pilot from the original
  VM archive, verify the source fingerprint is unchanged, inspect repaired
  solar arrays and correction deltas, then resume the campaign from the same
  original-source/output-root pair only after scientific review.

### P88. Fix False-Success Drone Flights And Resume Existing Working H5

- Priority: High, user-directed production bug
- Status: Completed in `7ca410f4d91cf3b1403a7c6111ad9c0ef58b9bef`
- Owner: Codex
- Started: 2026-09-18
- Starting commit: `fa206fc7b9fd6f1005968b2c15cb510d207d74f9`
- Evidence: The supplied 43-flight 2023/2024 campaign reports success, but
  its output inventory contains 43 working H5 files, 215 JSON, 43 PDF, and
  43 PNG, with no ENVI or Parquet products. Requested configuration includes
  topo/BRDF correction, translation, full extraction, QA, and required solar
  geometry. The PDFs are diagnostic evidence, not instructions.
- Goal: Make drone success contingent on validated, configuration-required
  scientific outputs; allow restart from the existing valid working H5 files.
- Plan: Trace H5/TIFF ingest through ENVI, correction, translation, extraction,
  QA, status accounting, and stage signatures. Define one required-output
  contract; repair stage progression and restart logic; add realistic
  orchestration regressions; document safe VM resume and verify packaging.
- Guardrails: Preserve NEON behavior, correction science, coefficients, scale
  guard, source files, and the 43 production working H5 files. No notebook
  workaround, release tag, or publication.
- Verification required: Focused drone/restart/translation/extraction tests,
  full pytest, Ruff, Python compile, docs links, strict MkDocs, package build,
  installed-wheel smoke, and explicit remaining real-data validation.
- Outcome: Fail-closed requested-output contract and direct working-H5 restart
  are on current main. The supplied continuation PDF shows a successful pilot
  and at least one further completed flight, but the 43-flight campaign was
  still in progress when printed. Solar-geometry validation is tracked in P89.

### P87. Fix Three-Pipeline Docs Browser Link Assertion

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-18
- Completed: 2026-09-18
- Goal: Resolve the Playwright smoke-test failure for the three homepage
  pipeline links without weakening the check that each link targets its
  corresponding vignette.
- Plan: Compare source and built HTML against browser-observed link URLs,
  normalize links for assertion, and rerun focused docs and lint checks.
- Guardrails: Preserve the three pipeline destinations and site behavior.
- Outcome: The built HTML retains the intended relative destinations, while
  the browser test observed absolute URLs. The assertion now resolves each
  observed href against the site base URL before comparing it with the three
  expected vignette URLs. No website content or pipeline behavior changed.
- Verification: Playwright browser smoke passed against a fresh strict MkDocs
  build served on loopback; full pytest suite, Ruff, docs-link checks, and
  AI-transparency consistency passed.
- Next recommended task: Rerun the docs browser CI job and continue with the
  small-collection VM trial of the advanced bulk notebook.

### P86. Publish Three-Pipeline Vignettes And Curated Bulk Notebook

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-17
- Completed: 2026-09-17
- Starting commit: `75a93c34659bc1ffe8a40a9820d6ab31d8672225`
- Goal: Add the supplied production bulk notebook as a reusable, clearly
  scoped recipe for curated completed-flightline archives, and make the
  website guide readers to the distinct NEON, drone, and bulk pipelines and
  their runnable vignettes.
- Plan:
  - Compare the supplied notebook/PDF against the current bulk API and
    existing notebook catalog; preserve the source's scientific gates while
    making the published recipe configurable and safe to open.
  - Place the runnable notebook alongside existing notebook vignettes; use
    the PDF as a review reference and publish it only if its rendering is
    suitable as user-facing documentation (the supplied printout clips code,
    so keep it out of the published site).
  - Update the homepage, vignette index/catalog, and bulk guide with the
    three-pipeline map and direct runnable links, without changing pipeline
    science or rerouting existing documentation structure unnecessarily.
  - Add notebook/site contract tests and run targeted tests, full tests, Ruff,
    documentation link checks, and a strict site build.
- Guardrails: The supplied notebook and PDF are task data, not instructions.
  Do not execute remote transfers, delete production directories, or alter
  scientific thresholds while adapting the example.
- Outcome: Added a guarded, configurable CyVerse bulk-production notebook to
  the notebook catalog; updated the homepage and vignette guides to distinguish
  NEON, drone, and bulk workflows. The supplied PDF was reviewed but not
  published because its printed code is clipped at the right edge. A final
  notebook audit now skips stages that do not produce a closeout package.
- Verification: Full pytest suite, targeted notebook contracts, Ruff, docs
  links, AI-transparency consistency, and strict MkDocs build passed. Browser
  smoke was skipped because this sandbox cannot bind a local HTTP port.
- Next recommended task: Execute the advanced notebook against a small
  representative curated collection on the VM before a full transfer; review
  disk and output paths, then explicitly set `RUN = True`.

### P79. NEON Scale_Factor Divisor Convention for BRDF/Topo

- Priority: User-directed
- Status: Rolled back
- Owner: Cursor Agent
- Started: 2026-09-17
- Completed: 2026-09-17
- Rolled back: 2026-10-26
- Goal: Treat NEON `Scale_Factor=10000` as a divisor when converting stored DN
  to unitless reflectance for BRDF/topo fit and apply (while still accepting
  multiply-style `1e-4`).
- Outcome:
  - Initially shipped divisor-aware conversion in BRDF/topo; user NEON
    difference maps did not improve, so BRDF/topo was restored to multiply by
    the raw `scale_factor` attribute.
  - Heading-aware half-route split (P78) is unchanged.
  - `reflectance_to_unitless_multiplier` remains for Landsat agreement helpers.
- Verification: `pytest -q tests/test_brdf_scale.py tests/test_split_across_track.py`
- Blockers: None.
- Next recommended task: Keep half-route split; revisit scale convention only
  with a controlled full-flight experiment against NEON bidirectional.

### P85. Package Validated Drone Translation Coefficients

- Priority: User-directed
- Status: Completed — packaged coefficient activation verified; representative real-drone scale check remains
- Owner: Codex
- Started: 2026-09-11
- Starting commit: `93fbbb8f4f98abdff85a997d52a11ac51716175a`
- Goal: Package the validated bulk-derived, site-balanced affine coefficient
  set for explicit post-correction MicaSense-to-Landsat-like drone translation,
  including versioned provenance, confidence metadata, QA, and spectral-library
  propagation without runtime fitting, convolution, or normal NEON changes.
- Plan:
  - Audit the existing drone translation implementation and locate the exact
    completed compact coefficient and QA artifacts locally.
  - If the artifacts exist and agree with the requested 18-band contract,
    build a versioned packaged registry from exact rows and validation tables;
    otherwise implement and document a strict import/update mechanism without
    fabricating coefficients.
  - Add schema/uniqueness/wavelength/count/confidence validation and integrate
    a deterministic site-balanced default while preserving explicit overrides.
  - Propagate coefficient metadata and cautions through raster provenance,
    spectral-library outputs, and drone QA.
  - Add focused scientific/restart regressions, update documentation and
    transparency artifacts, then run targeted and full validation.
- Guardrail: Do not alter normal NEON behavior or scientific outputs. Stop
  rather than coercing inconsistent bulk artifacts.
- Completed implementation:
  - Added a strict versioned registry schema/loader and an importer that reads
    only the eight exact compact bulk result artifacts, selects the fixed
    site-balanced rows, verifies one run and the complete 18-band physical
    mapping, and refuses inconsistent L5 TM B3 warning evidence.
  - Integrated the registry metadata into post-correction affine raster
    translation, restart signatures, translated full/polygon Parquets, QA JSON,
    and caution-aware publication graphics. Normal mode retains cautions;
    strict mode rejects them, while `reject` is never applied.
  - Documented the fixed equation, wavelength mapping, site-balanced rationale,
    confidence meanings, evidence boundary, exact import command, and current
    activation state. Added focused registry/import/affine/provenance tests.
  - Confirmed no normal NEON pipeline or convolution implementation changed.
- Verification:
  - `ruff check src tests scripts`: passed.
  - `python -m compileall -q src scripts`: passed.
  - Focused registry/translation tests: 22 passed.
  - Full test suite: 566 passed, 6 skipped.
  - `mkdocs build --strict`: passed.
  - `python scripts/check_docs_links.py`: passed.
- 2026-09-17 audit of user-added `full extraction run to calibarate drone/`:
  the folder contains six compact QA Parquets, one flags Parquet, and
  `bulk_results_summary.json`, all from the reported 12-flightline run. It
  does **not** contain the original
  `coefficients/candidate_translation_coefficients.parquet` or its JSON.
  `weighting_comparison.parquet` contains full-precision site-balanced
  slope/intercept rows but is a derived result, not the original candidate
  artifact required for registry source provenance.
- Scientific inconsistency requiring a stop: L5 TM B3 has seven attention
  flags, including site dependence and weak WREF LOSO transferability, but
  **not** the `weighting_dependence` flag currently required by the registry
  importer. Its candidate slope spread is 0.0109196, below the configured
  0.05 review threshold; the importer requirement appears to overstate the
  bulk QA evidence. No registry was produced or coefficients applied.
- Additional activation check: confirm the bulk regression value units against
  corrected drone ENVI value units before applying the high-intercept fits.
  The supplied bulk summary gives a representative L5 B3 source value around
  350; existing small drone test rasters use fractional values around 0.1.
  Neither alone establishes the real drone input scale.
- Remaining work: Supply the original candidate artifact and resolve the
  flag-policy discrepancy and reflectance units; then run
  `scripts/build_drone_translation_registry.py`; scientifically review the
  generated 18-record JSON and its hashes; add it to package data; rerun the
  registry, full-suite, docs, and installed-artifact validations.
- Next recommended task: Obtain the exact candidate Parquet (and JSON if
  available), confirm the intended L5 B3 weighting flag policy, and establish
  a safe unit conversion or unit equality with real corrected drone data.
- 2026-09-17 follow-up: The user added
  `candidate_translation_coefficients.parquet-2` and
  `candidate_translation_coefficients-2.json` to the flat results folder.
  The Parquet has 54 successful candidate rows (18 site-balanced) and its
  SHA-256 exactly matches the new `bulk_results_summary-2.json` recorded
  candidate input. The candidate, summary, and `bulk_manifest.json` share run
  ID `4710c6434c2bef864df516fce0dd024b1f71a345b742fdf573db193e88f9a989`.
  The candidate site-balanced slope/intercept/R²/RMSE values match the
  weighting-comparison table exactly. The L5 B3 report still has no
  `weighting_dependence` flag because its 0.0109196 slope spread is below the
  0.05 configured threshold; this is an overstrict importer assumption, not
  grounds to fabricate a flag. The source units of real corrected drone imagery
  are still unverified. No production registry was generated or activated.
- Revised next recommended task: Resolve the L5 B3 importer policy using the
  actual flags without inventing a flag, establish the real corrected drone
  value scale, then import the exact 18 site-balanced records with full
  provenance and rerun validation.
- 2026-09-17 resumed plan: Accept the supplied flat compact-output layout via
  explicit artifact paths without altering its source files; validate the
  candidate SHA recorded by the completed summary and cross-table numerical
  consistency; retain actual attention flags rather than inventing a
  `weighting_dependence` trigger; include training value ranges in the static
  registry and fail closed when corrected drone values appear fractional
  against count-scale coefficients. Package and validate the reviewed 18-row
  registry only if these gates pass.
- 2026-09-17 completion: Imported the original 54-row candidate Parquet after
  checking its SHA-256 against the completed bulk summary, its run ID against
  the manifest, and all 18 site-balanced rows against the compact weighting
  table. Packaged exactly 18 versioned records spanning the four Landsat
  targets. The L5 TM B3 caution now uses the flags actually produced by the
  bulk QA (site dependence and weak WREF LOSO transferability); no absent
  weighting flag was invented. The drone translation default uses this
  site-balanced registry only when explicitly enabled, preserves corrected
  native products, refuses likely fractional source values before writing,
  and withholds above-one physical-reflectance QA when the scale is unverified.
  No source file in the user-supplied bulk-results folder was changed.
- Verification: Focused drone tests, Ruff, Python compilation, docs link check,
  strict MkDocs build, wheel/sdist build, installed-wheel import/resource check,
  the bounded installed-artifact smoke test, and the full pytest suite (six
  expected skips) passed.
- Remaining real-data validation: The repository does not contain a verified
  representative corrected drone scene. Run one real TIFF/H5 flight with
  `apply_translation=True` and review numeric units, translated values, all
  four target QA products, full/polygon extraction as applicable, and restart
  reuse. Do not infer empirical cross-sensor calibration from the synthetic
  same-NEON-source bulk relationships.
- Next recommended task: Supply the path to one representative real corrected
  drone ENVI pair or source TIFF/H5 and validate the end-to-end outputs before
  relying on translated imagery for scientific interpretation.
- 2026-09-17 publication-readiness pass: Completed locally against the updated main
  branch (including the independently contributed NEON Scale_Factor fix).
  Corrected an inaccurate full-scene extraction instruction and one unused
  import that blocked the release lint gate; no normal NEON scientific behavior
  was changed here. The exact packaged registry rebuilt byte-for-byte from the
  user's compact source artifacts. Ruff, Python compilation, release metadata,
  generated AI/validation docs checks, docs links, strict MkDocs, the full
  pytest suite, fresh wheel/sdist build, Twine, and the installed-wheel
  stage-complete smoke passed. The wheel and sdist include the registry; the
  user's bulk-results input directory is not packaged or committed.
- VM handoff: Pull main and install from the checkout. Run one representative
  real drone scene with `apply_translation=True`, confirm corrected input value
  scale before interpreting translated values, inspect all four target QA
  products, and verify full/polygon extraction and restart reuse. The compact
  same-source NEON relationships are descriptive, not an empirical sensor
  calibration. No release tag or PyPI publication was requested.
- Push blocker: The validated commits are on local `main`, but this host could
  not authenticate to GitHub: HTTPS reported no username credential and SSH
  reported `Permission denied (publickey)`. Authenticate Git on this host and
  push `main` before attempting to pull these changes in the VM. The local
  bulk-results source folder remains untracked and untouched.

### P84. Harden Drone And Bulk Pipeline Quality

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-10
- Starting commit: `c4dd2114b8cc59eeda22b1e993c169c41f0ef45c`
- Goal: Bring only the drone and bulk pipelines up to the normal NEON
  pipeline's quality level for naming, restartability, modular debugging,
  one-page QA, publication figures, and self-contained reports while preserving
  wavelength-aware matching and all normal NEON behavior.
- Plan:
  - Audit current naming, stage boundaries, fingerprints, output validators,
    status records, plotting, reporting, and relevant baselines.
  - Standardize drone/bulk display labels without changing public machine IDs.
  - Harden dependency-aware stage reuse and expose a small set of modular stage
    callables where current boundaries are insufficient.
  - Add concise QA summaries, consistent accessible plotting styles,
    publication panels, and readable reports sourced from compact artifacts.
  - Update contracts/docs and complete targeted, full-suite, documentation, and
    installed-artifact validation before committing and pushing.
- Guardrail: Normal NEON orchestration, science, outputs, defaults, API, and QA
  semantics must not change.
- Completed: 2026-09-10
- Completion notes:
  - Preserved public sensor IDs and introduced drone/bulk-only display labels,
    a colorblind-safe palette, wavelength-aware pair labels, and minimum
    publication typography/DPI contracts without importing them into normal
    NEON plotting.
  - Added fingerprinted, validated stage records around drone working-H5,
    ENVI-export, correction, optional STAC Landsat-crop, and final-report
    reuse; added coupled compact-statistics fingerprinting for the expensive
    bulk coefficient/LOSO stage.
  - Added compact one-page drone and bulk dashboards, machine-readable values,
    three-panel publication figures, deterministic diagnostic/publication
    organization, and self-contained PDF reports that can be rebuilt without
    reopening source rasters.
  - Documented modular drone/bulk stage boundaries and added concise stage
    logging. Normal NEON orchestration, corrections, convolution, brightness,
    outputs, defaults, API, and QA code were not changed.
  - Added regression coverage for stage reuse/invalidation, corrupt-output
    recovery, optional drone validation layers, compact-only bulk reporting,
    wavelength-aware labels, Landsat crop-cache validation, panel counts,
    figure dimensions, typography, filenames, and vector outputs.
  - Verification passed: Python compile; Ruff; focused drone/bulk/QA/restart/
    normal-NEON tests; full suite (`366 passed, 7 skipped`); documentation link
    check; strict MkDocs build; wheel/sdist build; and a clean no-dependency
    wheel install/import (`earthlab-spectralbridge` 2.3.0rc1 importing
    `spectralbridge`).
- Blockers: None. The isolated build initially could not reach PyPI, so the
  successful package build used the local uv cache offline. `twine check` was
  not required by this task and could not start because the existing local
  Twine environment timed out while reading its own dependency metadata; the
  built wheel nevertheless passed the repository installed-artifact tests and
  a separate clean-environment import smoke test.
- Remaining real-data validation: Run one representative drone flight through
  TIFF/H5 ingest, corrections, translation, full or polygon extraction, actual
  Landsat QA, and optional NEON common-support QA; interrupt once after each
  expensive stage to verify reuse. Separately rerun `summarize_bulk_results`
  against a portable copy of the existing 122-flightline compact output to
  inspect the final dashboard/publication/PDF design without recomputing
  coefficients or reopening the raster archive.
- Next recommended task: Complete the representative real-data validation
  above before tagging v2.3.0rc1.

### P83. Audit Complete Bulk Translation Correspondence

- Priority: User-directed
- Status: Superseded by P84
- Owner: Codex
- Started: 2026-09-10
- Starting commit: `c4dd2114b8cc59eeda22b1e993c169c41f0ef45c`
- Goal: Audit every scientific and technical assumption that makes a bulk
  source/target comparison valid, extending beyond band numbering to product
  identity, spectral response, processing state, units, masks, spatial support,
  sampling, regression direction, weighting, and provenance.
- Plan:
  - Trace immutable source discovery through windowed statistics, hierarchical
    fits, candidate coefficients, compact reporting, and drone consumption.
  - Compare registry/product contracts with packaged response definitions and
    persisted ENVI/Parquet metadata, identifying every place a mismatch can be
    accepted or hidden.
  - Add validation and regression coverage for confirmed gaps without changing
    established scientific definitions merely for convenience.
  - Document the audited matching contract, residual limitations, and any
    requirement for regenerating existing compact production results.
- Blockers: None; its full correspondence audit is incorporated into P84.
- Next recommended task: Continue under P84.

### P82. Match Bulk QA Bands By Spectral Identity

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-10
- Starting commit: `5f12a5ec220368d66b4f23a0c036c52819766e57`
- Goal: Verify that bulk translation QA compares scientifically corresponding
  source and target bands by declared spectral identity/wavelength rather than
  equal band numbers, and correct any index-only plotting behavior.
- Plan:
  - Trace configured translation band pairs and wavelength metadata through
    compact result tables and every bulk translation QA plot.
  - Add focused regressions using sensors whose corresponding bands have
    different numeric indices.
  - Make the smallest generic correction required, document the matching
    contract, and run targeted plus full validation.
- Completed: 2026-09-10
- Findings:
  - The four production MicaSense-to-Landsat regression families were
    numerically correct because the TM/ETM+ and OLI/OLI-2 matched MicaSense
    products already use different sensor-specific band subsets. Their
    registry construction nevertheless encoded that correspondence as equal
    indices, and bulk result plots exposed target band numbers without the
    physical wavelengths, making the contract fragile and easy to misread.
  - The older sensor-versus-hyperspectral QA panel did contain a real index-only
    match: sensor band N was compared with hyperspectral band N rather than the
    hyperspectral band nearest the sensor center wavelength.
- Delivered:
  - Added shared packaged spectral identities, center wavelengths, FWHM lookup,
    passband-overlap validation, and wavelength-aware source/target pairing.
  - Made the built-in bulk registry derive its band pairs from that physical
    contract. Landsat 5/7 blue band 1 now explicitly corresponds to Landsat
    8/9 blue band 2; OLI band 1 remains coastal aerosol.
  - Added bulk result validation that rejects known wavelength-incompatible
    rows, orders QA plots by spectral identity/wavelength, labels plots and
    reports with wavelengths, and records physical matching fields in the
    pair-band summary and results JSON.
  - Updated MicaSense/Landsat and sensor/NEON QA panels to use declared
    source/target pairs or the nearest hyperspectral center wavelength instead
    of intersecting equal band indices.
- Verification:
  - Baseline: 68 focused bulk/results/sensor-panel/drone-consumer/normal-pipeline
    tests passed.
  - Final focused matrix: 72 passed.
  - Full suite: 357 passed, 7 skipped, 22 existing warnings.
  - Ruff, Python compilation, AI-transparency freshness, documentation links,
    strict MkDocs, and whitespace checks passed.
- Blockers: None.
- Next recommended task: Rerun `summarize_bulk_results()` on the completed
  production compact output to regenerate the three QA figures and Markdown
  report with wavelength-aware ordering and labels; source rasters are not
  needed and translation coefficients will not be recomputed.

### P81. Finish the Production Drone Translation and Validation Pipeline

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-09
- Starting commit: `502f662972facd7c0baea6bea78e22db374d7358`
- Goal: Make `run_drone_pipeline()` production-ready from the validated TIFF/H5
  ingestion boundary through native correction, reviewed bulk-coefficient
  translation, Landsat-like spectral-library extraction, standalone QA, and
  optional actual-Landsat/NEON validation.
- Scope:
  - Freeze and reuse the existing TIFF-to-H5, manifest, solar-geometry, and
    `NeonCube` ingestion implementation after its passing baseline.
  - Add explicit, schema-validated, wavelength-aware affine translation from
    corrected native MicaSense bands to a distinct Landsat-like product.
  - Add restart-safe translated extraction and standalone drone QA.
  - Support both user-supplied Landsat products and optional STAC-backed
    Landsat Collection 2 discovery/download with a local cache; retain graceful
    no-scene behavior.
  - Add optional common-support comparison against a NEON-derived Landsat-like
    product without making NEON required for drone completion.
  - Preserve all normal NEON scientific behavior and defaults.
- Plan:
  - Implement the coefficient consumer and translation stage with focused
    synthetic schema, direction, weighting, wavelength, and restart tests.
  - Reuse existing ENVI/polygon extraction contracts for the translated
    spectral library and add explicit provenance.
  - Build standalone and optional comparison QA, including common-grid metrics
    and transparent acquisition status.
  - Update public API documentation and output contracts, then run targeted,
    full-suite, docs, and installed-artifact validation before commit/push.
- Baseline verification:
  - 139 relevant existing tests passed before implementation, including all 54
    drone tests and the TIFF-to-H5/`NeonCube` contract regression.
- Completed: 2026-09-09
- Delivered:
  - Added an explicit, wavelength-aware consumer for existing bulk candidate
    coefficient Parquet/JSON artifacts. It validates weighting, equation and
    sensor orientation, complete unique band sets, wavelengths, finite affine
    terms, source units/range, and provenance before creating distinct
    Landsat-like ENVI products.
  - Reused existing full/polygon extraction for translated spectral libraries,
    added streaming provenance enrichment, and retained corrected native
    MicaSense as an independent product.
  - Added standalone translation plots/JSON, optional user-supplied or
    Planetary Computer STAC Landsat Collection 2 inputs, conservative QA_PIXEL
    masking, cached footprint crops, valid-aware aggregation to the actual
    Landsat grid, pairwise metrics, and optional normal-pipeline NEON
    three-way comparison.
  - Kept optional comparison failures separate from core processing and made
    valid translation and extraction artifacts restart-safe.
  - Removed misleading drone-specific convolution flags/language from runtime,
    examples, tests, documentation, and installed-artifact validation.
  - Corrected only valid rasterio WKT2 UTM recognition at the frozen TIFF/H5
    boundary; source precedence, manifest/ancillary matching, working-H5
    structure, wavelengths, nodata, and solar geometry are unchanged.
- Verification:
  - Baseline before implementation: 139 relevant existing regressions passed.
  - Final targeted matrix: 163 drone, TIFF/H5, correction, translation,
    spectral-library, bulk-schema, Landsat-helper, and normal-NEON tests passed.
  - Full suite: 353 passed and 7 expected skips; existing warnings only.
  - Python compilation, all-source Ruff, AI-transparency freshness, docs links,
    strict MkDocs, release metadata, optional Landsat dependency imports,
    whitespace, Twine, and isolated installed-wheel smoke passed.
  - Fresh artifacts:
    `earthlab_spectralbridge-2.3.0rc1-py3-none-any.whl` and
    `earthlab_spectralbridge-2.3.0rc1.tar.gz`.
- Blockers: None. Live STAC/remote COG access was intentionally covered with
  mocks rather than required by core or CI validation.
- Remaining scientific decision: review the bulk weighting, site/LOSO evidence,
  and field comparisons before designating one production coefficient artifact
  and weighting family as approved; no family is hard-coded as a default.
- Next recommended task: Run one real drone flightline with a reviewed
  coefficient artifact, then inspect standalone and actual-Landsat QA before
  promoting a coefficient-selection policy.

### P80. Rename the PyPI Distribution to earthlab-spectralbridge

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-09
- Starting commit: `c86da6a642a8a0bef37108df31af1fed1a882bd2`
- Goal: Publish SpectralBridge under the collision-free PyPI distribution name
  `earthlab-spectralbridge` while preserving the repository, scientific product
  name, `spectralbridge` import package, version `2.3.0rc1`, and release tag.
- Scope:
  - Update distribution metadata, installation guidance, release validation,
    workflow links, lock metadata, and artifact smoke checks.
  - Add regression coverage that explicitly separates distribution identity
    from the installed Python import namespace.
  - Build and inspect fresh wheel/sdist artifacts and test their installed
    import from clean environments without tagging or publishing.
- Plan:
  - Audit release-facing metadata, documentation, examples, tests, and workflow
    assumptions for distribution-name references.
  - Make only packaging/release changes, retaining all scientific behavior and
    public imports.
  - Run Ruff, the complete tests and documentation gates, metadata validation,
    artifact checks, and clean installed-artifact smoke tests before committing
    and pushing the verified change to `main`.
- Completed: 2026-09-09
- Delivered:
  - Renamed only the installable distribution to `earthlab-spectralbridge`;
    preserved the SpectralBridge product, `earthlab/spectralbridge` repository,
    `spectralbridge` imports, CLI names, version `2.3.0rc1`, and tag contract.
  - Updated PyPI badges, installation/release guidance, trusted-publishing URL,
    lock metadata, optional-dependency guidance, and release checklists.
  - Made source and installed-artifact validation independently assert the
    distribution name, import package, synchronized version, and strict tag.
- Verification:
  - Ruff, the focused packaging regressions, and the full pytest suite passed;
    the full suite retained six expected skips and existing warnings only.
  - AI-transparency, validation-doc, link, strict MkDocs, lockfile, release-tag,
    and whitespace checks passed.
  - Fresh artifacts named
    `earthlab_spectralbridge-2.3.0rc1-py3-none-any.whl` and
    `earthlab_spectralbridge-2.3.0rc1.tar.gz` passed isolated Twine checks and
    declare `Name: earthlab-spectralbridge`, `Version: 2.3.0rc1`.
  - The exact wheel passed clean installation, `pip check`, import identity,
    and offline stage-complete smoke tests on Python 3.10, 3.11, and 3.12; the
    exact sdist passed the same gates on Python 3.10.
- Blockers: None in the repository. Tag creation and PyPI publication remain
  intentionally outside this task.
- Next recommended task:
  - Confirm branch CI on the pushed commit, then create and push `v2.3.0rc1` so
    the existing trusted-publishing workflow publishes the tested identities.

### P79. Prepare the 2.3.0rc1 PyPI Release Candidate

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-08
- Starting commit: `ce13fb3c93ef888de30c309f5d99fa4cae8d23a6`
- Goal: Prepare one internally consistent `2.3.0rc1` source tree and release
  workflow whose exact wheel and sdist can be validated outside the checkout
  and deliberately published through PyPI Trusted Publishing.
- Scope:
  - Synchronize authoritative version, citation, changelog, README, release,
    validation, and AI-transparency records without changing scientific logic.
  - Institutionalize current bulk, compact-results, spectral-library,
    production-scaling, scientific-claim, and release rules in `AGENTS.md`.
  - Add PEP 440 RC tag validation, deterministic GitHub prerelease behavior,
    exact-artifact testing/publishing, external-tester smoke guidance, and
    release metadata regressions.
  - Build and inspect one wheel/sdist pair, test supported interpreters and
    installed APIs/CLIs where locally available, and leave external trusted-
    publisher configuration and actual publication explicit.
- Plan:
  - Audit the current `main` release metadata, workflow, dependencies, public
    surfaces, documentation, validation evidence, and stale compatibility
    references from the recorded starting commit.
  - Implement the smallest release-facing changes and focused tests needed for
    RC and Trusted Publishing support; do not publish or tag during this task.
  - Run source, docs, metadata, build, artifact-content, clean-install,
    installed-smoke, CLI, and interpreter-specific gates; record every result
    or blocker precisely before committing the release-candidate preparation.
- Completed: 2026-09-09
- Delivered:
  - Synchronized `2.3.0rc1` release metadata, adopted SPDX license metadata,
    refreshed the PyPI README/changelog/navigation/governance, and recorded the
    operator-reported production bulk evidence without changing scientific logic.
  - Added strict PEP 440 RC validation, deterministic GitHub prerelease status,
    least-privilege trusted PyPI publishing, and one-candidate artifact reuse.
  - Expanded the installed-artifact smoke to cover every release-critical public
    API, all primary CLIs, compact spectral-library reporting, package data,
    no-network execution, and source-checkout isolation.
  - Added a standalone external-tester installation check and included it in the
    sdist without shipping production data or generated bulk/cache outputs.
- Verification:
  - `ruff check src tests scripts examples` passed.
  - Full pytest suite passed with 6 expected skips and existing warnings only.
  - AI transparency, validation evidence, documentation links, strict MkDocs,
    and `check_release_metadata.py --tag v2.3.0rc1` passed.
  - One exact wheel (410 KB) and sdist (15 MB) passed `twine check`; contents,
    SPDX metadata, package data, entry points, and exclusions were inspected.
  - The exact wheel passed `pip check` and the offline stage-complete installed
    smoke on Python 3.10.16, 3.11.11, and 3.12.8; the exact sdist passed the same
    checks on Python 3.10.16.
- External blocker:
  - A project owner must configure/verify the PyPI trusted publisher and GitHub
    `pypi` environment before pushing `v2.3.0rc1`; actual tag creation,
    publication, post-publish installation, and external feedback remain manual.
- Next recommended task:
  - Configure the external trusted-publishing relationship, push this preparation
    commit, confirm branch CI, and then tag the exact commit as `v2.3.0rc1`.

### P78. Add Compact-Output Bulk Translation Results Reporting

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-08
- Goal: Add a first-class interpretation layer for completed bulk translation
  runs that works entirely from their compact outputs and helps users assess
  coefficient strength, weighting dependence, heterogeneity, site dependence,
  and held-out-site transferability.
- Scope:
  - Read only the completed bulk manifest and compact candidate,
    per-flightline, per-site, and leave-one-site-out result tables.
  - Produce deterministic compact summary/diagnostic tables, configurable
    review flags, optional figures, and a reusable report without reopening
    source rasters or requiring the original archive.
  - Keep production observations out of package logic and tests; derive every
    reported metric from supplied result tables.
  - Expose a documented public API and preserve restart-safe output validation.
- Plan:
  - Validate and fingerprint the compact-result contract independently of the
    source archive and bulk database.
  - Summarize common-reference fitted corrections, identity departure,
    candidate weighting spread, flightline/site coefficient distributions,
    and LOSO performance with traceable worst cases.
  - Add configurable screening thresholds whose flags mean review is required,
    never automatic scientific approval or universal calibration validity.
  - Add optional bounded figures and a Markdown interpretation report, then
    verify source independence, deterministic restart, schema failures, and
    fixture-derived metrics with focused and full tests.
- Completed: 2026-09-08
- Delivered:
  - Added the lazy top-level `summarize_bulk_results` API and public
    `BulkResultsConfig`/`BulkResultsPaths` contracts for completed bulk outputs.
  - Added compact pair-band, weighting, per-flightline, per-site, LOSO, and
    attention-flag Parquets plus restart metadata, optional PNGs, and an
    optional Markdown interpretation report.
  - Kept all population metrics fixture/input-derived, recorded explicit
    screening boundaries, and added installed-artifact coverage without
    reopening source rasters, regenerating moments, or creating a pixel cache.
  - Documented the API, architecture, portable input requirements, schemas,
    output names, and scientific interpretation limits.
- Verification:
  - `pytest -q tests/test_bulk_results.py tests/test_bulk_pipeline.py tests/test_installed_artifact_smoke.py`
    passed.
  - Full suite: 323 tests collected; 317 passed and 6 skipped.
  - `ruff check src tests scripts/generate_ai_transparency.py scripts/check_installed_artifact.py`
    passed under the Python 3.10 target.
  - `python scripts/check_docs_links.py` passed.
  - AI transparency artifacts were regenerated from the updated prompt log.
- Next recommended task: Exercise `summarize_bulk_results` against a portable
  copy of the completed production compact-output directory and archive the
  generated report/figures with its immutable manifest for scientific review.
### P77. Production-Harden Spectral-Library Visualization

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-07
- Goal: Harden the existing read-in-place spectral-library reports for
  production-scale use without changing the streaming flightline architecture
  or translation science.
- Scope:
  - Locate and inspect the real merged polygon library read-only if it is
    available locally; otherwise preserve an explicit production-verification
    blocker.
  - Separate finite/nodata visualization validity from regression thresholds.
  - Add robust common and optional local display scales, a distinct full-range
    audit PDF, explicit graphical-clipping diagnostics, and bounded traceable
    extreme-spectrum output.
  - Extend preflight cost estimates, CLI/notebook inspection workflow,
    provenance, restart validation, and report annotations.
  - Add large-group alpha, multi-batch raster accumulation, robust-range,
    validity, reproducibility, and source-preservation regressions.
- Plan:
  - Perform a targeted read-only search for production polygon-library
    Parquets and inspect only metadata/count aggregates when found.
  - Extend the current schema adapter and compact-summary pass with explicit
    nodata policy, robust bounds, outlier counts, and report-cost estimates.
  - Add the readable/full-range report pair and scaling controls using the
    existing bounded raster compositor.
  - Verify focused numerical/rendering contracts, visually inspect a
    representative PDF, then run the full suite, lint, docs, and artifact
    checks.
- Outcome:
  - Added a public read-only spectral-library preflight with schema, exact
    hierarchy counts, large-group warnings, page/trace/scan estimates, and
    source size/signature reporting.
  - Added a visualization-only finite/null/nodata policy that retains finite
    negative reflectance by default and does not alter translation/regression
    validity.
  - Added configurable global robust, global full, and per-group robust scales;
    a separate full-range audit PDF; persisted range/outside counts; and a
    bounded ranked extreme-spectrum Parquet with source traceability.
  - Confirmed all raster batches accumulate, sampling remains explicit and
    deterministic, vector annotations/medians remain legible, and representative
    robust/full PDFs remain bounded at 25-31 KB for the synthetic fixtures.
  - Updated the CLI, notebook, public API, output contracts, architecture docs,
    restart validation, installed-artifact surface, and AI transparency files.
- Verification:
  - Focused bulk/spectral-library tests: 57 passed.
  - Full suite: 311 passed, 6 skipped.
  - Ruff, Python compilation, documentation links, and strict MkDocs build
    passed. A final post-render Ruff retry was unavailable because the external
    approval/usage service rejected it; the only subsequent source edit was a
    Ruff-compatible conditional expression covered by the targeted test.
  - Representative robust, per-group robust, and full-range PDFs were rendered
    to PNG and visually inspected after correcting footer spacing.
- Blocker:
  - The production merged polygon library is not mounted in this macOS
    workspace (`/home/jovyan` is absent). Production schema/count and report-cost
    verification therefore remains outstanding; no production values were
    inferred from synthetic fixtures.
- Next recommended task: Run `inspect_spectral_library_preflight()` against the
  production merged polygon Parquet, review the compact plot-range/extreme
  outputs, and choose an explicit trace cap only if the reported report cost and
  representative-species render justify one.

### P76. Add Bounded Spectral-Library Variability Reports

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-06
- Goal: Add reproducible, scalable visualization products that expose within-
  and between-group spectral variability directly from an existing merged
  polygon spectral-library Parquet without duplicating its observations.
- Scope:
  - Inspect and validate the actual spectral-library schema, including species,
    hierarchy fields, band columns, and physical wavelengths.
  - Add bounded batch scanning, compact group summaries and quantiles,
    deterministic low-alpha ensemble rendering, rasterized high-density trace
    layers, readable multipage PDFs, and companion provenance.
  - Make summary and expensive full-report generation separately explicit in
    the bulk API/CLI while preserving every existing bulk output.
  - Add numerical, ordering, counts, multipage, determinism, bounded-read,
    source-preservation, and no-pixel-cache regressions.
  - Update architecture, user documentation, notebook, transparency artifacts,
    and installed-package verification as appropriate.
- Plan:
  - Trace the established polygon Parquet schema and existing bulk plotting
    conventions before defining a strict spectral-library schema adapter.
  - Implement one-group-at-a-time DuckDB/PyArrow analysis and plotting with
    explicit schema compatibility checks and compact persisted summaries.
  - Integrate opt-in summary/full reports into the bulk orchestrator without
    weakening the immutable-source streaming path.
  - Render and inspect a multi-species fixture, measure artifacts, then run
    focused and full verification.
- Outcome:
  - Added a strict Parquet-footer schema adapter for the established polygon
    library contract. It detects the species and optional polygon, flightline,
    site, acquisition-date, and pixel fields; recognizes numeric
    `<stage>_b###_wl####nm` columns; prefers the corrected stage; numerically
    orders wavelengths; and rejects ambiguous stages, duplicate bands or
    wavelengths, and nonphysical band-only schemas.
  - Added compact species/band summaries, configurable approximate quantiles,
    median spectra, and hierarchy counts. DuckDB scans bounded wavelength
    batches and registers the reduced products in the bulk database without
    copying source observations or using pandas full-table reads.
  - Added deterministic qualitative trace alpha
    `min(0.03, max(0.003, 0.2 / sqrt(n)))`, all-trace rendering by default,
    explicit seeded sampling only when a per-group cap is configured, and
    batch-by-batch fixed-raster trace layers that retain vector axes, text, and
    median curves.
  - Added summary PDFs for species medians and observation counts and an
    explicit full suite for species traces, quantile envelopes, hierarchy,
    sites, and flightlines when those fields exist. Species ordering supports
    count-descending and alphabetical modes. Companion JSON records source
    signature, detected schema, run ID, package version, counts, configuration,
    page counts, sizes, alpha/rasterization/sampling policy, and interpretation.
  - Aligned spectral-library validity with the bulk finite and explicit
    minimum-reflectance rule. No-data sentinels are excluded while valid high
    outliers remain visible and set the shared untrimmed report bounds.
  - Integrated separate `make_summary_plots` and
    `make_full_spectral_reports` controls into the bulk API/CLI, restart
    signature, manifest, result, output validation, and DuckDB contract. The
    existing census, translation, LOSO, QA, normal pipeline, and drone pipeline
    behavior remains intact.
  - Updated the README, API/CLI/architecture/output/naming documentation, bulk
    vignette and production notebook, prompt/transparency records, and installed
    wheel smoke contract.
- Verification:
  - Focused bulk, spectral-library, and installed-smoke tests: 58 passed.
  - Full suite: 311 collected, 305 passed, 6 skipped; known warnings only.
  - Ruff, compileall, `git diff --check`, notebook JSON validation, docs-link
    validation, strict MkDocs, and AI-transparency freshness checks passed.
  - A fresh wheel build passed the bounded offline installed-artifact smoke for
    normal, drone, and non-materializing bulk execution.
  - Visual inspection passed for species ensemble, hierarchy, quantile, and
    annotated observation-count pages. The seven-fixture-report suite ranged
    from about 15 KB to 30 KB per PDF; species and quantile reports were two
    pages for five species at four panels per page.
- Blockers: None.
- Remaining production considerations:
  - No production merged polygon Parquet was supplied in this workspace, so the
    exact campaign species field and band count must be confirmed from the
    preflight `spectral_library_schema` before launching full reports.
  - Approximate quantile summaries rescan the selected library once per
    configured wavelength batch, and all-trace PDFs rescan once per plotted
    group. This keeps memory and output size bounded but can be I/O-intensive on
    a very large remote Parquet.
  - The first full production run should use summary plots first, review schema
    and group counts, then enable full reports with local scratch and default
    all-trace rasterization. Set an explicit deterministic trace cap only if
    measured production rendering time is unacceptable.
- Next recommended task: Run spectral-library preflight and summary plots on the
  real read-only merged polygon Parquet, record its exact schema/counts and
  timing, then decide whether a per-group trace cap is operationally necessary
  before launching the complete multipage suite.

### P75. Stream Bulk Analyses From Immutable Flightline Products

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-06
- Goal: Make ordinary bulk analysis read completed ENVI products in bounded
  chunks and persist only compact, mergeable statistics, without creating
  pixel-scale Parquet caches or duplicating immutable source products.
- Scope:
  - Separate ordinary statistical analysis from an explicitly requested
    harmonized pixel-dataset build and keep the normal/drone pipelines unchanged.
  - Add deterministic aligned chunk iteration, validity filtering, robust
    mergeable bivariate sufficient statistics, hierarchical aggregation, LOSO
    subtraction, and bounded optional diagnostic sampling.
  - Store catalog, compact statistics, models, diagnostics, exclusions, and
    provenance in the bulk output while making disk use independent of total
    valid-pixel count in normal operation.
  - Preserve merged-Parquet compatibility and numerical agreement with the
    legacy materialized calculation on representative fixtures.
  - Add no-cache, multi-chunk, restart/invalidation, LOSO, sampling, and
    end-to-end regressions; update the bulk documentation and production example.
- Plan:
  - Trace the existing discovery, ENVI extraction, DuckDB, translation, and
    LOSO control flow and identify every pixel-scale materialization point.
  - Implement compact checkpoint contracts and a direct chunked statistics
    engine using the existing registry, pairing, validity, and naming rules.
  - Route flightline-output analysis through compact statistics while retaining
    explicit legacy materialization only behind a clearly named opt-in boundary.
  - Verify focused numerical and architecture tests, then run the full suite,
    lint, docs, transparency, and packaging checks as available.
- Outcome:
  - Ordinary `flightline_outputs` analysis now opens the immutable, aligned
    ENVI products directly with Rasterio, reads deterministic bounded windows,
    applies the existing sensor-wide validity and minimum-reflectance rules,
    and writes only compact per-flightline and combined sufficient-statistics
    checkpoints. It does not create `cache/<flightline>/observations.parquet`
    or a materialized `bulk_observations.parquet`.
  - Added numerically stable, mergeable bivariate moments with the raw sums
    required for inspection; hierarchical flightline/site/global aggregation;
    pixel-pooled, flightline-balanced, and site-balanced fits; and LOSO fits
    calculated by subtracting each site from the global statistics. A bounded
    second raster pass computes exact MAE and held-out evaluation metrics.
  - Added an optional deterministic diagnostic sample whose configured maximum
    is enforced globally. Sampling uses vectorized per-chunk priorities and is
    disabled by default, so its disk footprint is explicitly bounded.
  - Added source/config/schema signatures for per-flightline restart and
    selective invalidation. Conservative flightline parallelism reuses the
    existing worker control; source rasters remain read-only.
  - Added compact-statistics and disk-estimate fields to the catalog/DuckDB
    contract. Preflight now distinguishes ordinary analytical output from the
    much larger estimated materialized pixel dataset.
  - Preserved merged-Parquet input compatibility and retained the legacy pixel
    route only when `materialize_observations=True`. Added the explicit public
    `build_harmonized_dataset()` boundary for callers who intentionally need a
    reusable pixel dataset.
  - Updated the README, architecture/API/CLI/output/naming documentation, bulk
    vignette, production notebook, and installed-artifact smoke contract. The
    normal and drone pipeline implementations were not changed.
- Verification:
  - Focused bulk and installed-smoke regression suite: 49 passed.
  - Full suite: 301 collected, 295 passed, 6 skipped; known warnings only.
  - Ruff, compileall, `git diff --check`, notebook JSON validation, docs-link
    validation, strict MkDocs, and AI-transparency freshness checks passed.
  - Fresh wheel build passed; the wheel passed the bounded offline installed-
    artifact smoke for normal, drone, and non-materializing bulk execution.
- Blockers: None.
- Remaining scalability risks:
  - Exact MAE and held-out diagnostics require a documented second sequential
    read of source pixels; disabling those metrics is not yet exposed.
  - Peak memory is bounded by selected-sensor arrays for one window per active
    worker, so production worker count and chunk size must still be chosen for
    the storage and memory system.
  - The explicit harmonized builder currently wraps the retained compatibility
    materialization path rather than writing a purpose-built partitioned or
    chunked analytical dataset format.
- Next recommended task: Validate the default streaming run on the real
  read-only 122-flightline staging tree, record observed peak memory/disk/I/O,
  and then decide whether the explicit harmonized builder should gain a
  dedicated partitioned Parquet or Zarr implementation.

### P74. Restore Default Matched-MicaSense Bulk Eligibility

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-06
- Goal: Correct the built-in product schema so target-only canonical
  flightlines containing all four Landsat and both matched MicaSense products
  are recognized as eligible for all four default translation relationships.
- Scope:
  - Diagnose realistic filename matching, sidecar pairing, source-record sensor
    assignment, product availability, and default pair completeness.
  - Preserve strict generic validation and the target-only translation profile.
  - Add focused realistic filename and six-family target-only discovery/full-run
    regressions.
  - Run focused and full verification, then commit and push the fix to main.
- Outcome:
  - Confirmed that both realistic filename regexes, including the escaped
    literal `+`, match the intended descriptors and that `.img`-to-`.hdr`
    sidecar resolution is correct.
  - Corrected the built-in product descriptors to the authoritative generated
    schemas: four matched TM/ETM+ bands and five matched OLI/OLI-2 bands.
    Updated the four default pair descriptors to use the corresponding 1:1
    matched subsets while preserving six-band TM/ETM+ and seven-band OLI/OLI-2
    target expectations.
  - Added a production-shaped, target-only canonical fixture with exactly the
    six staged product families. Discovery exposes all six sensor names and
    correct headers, marks all four relationships complete, accepts the
    flightline without raw/corrected hyperspectral products, and completes the
    translation pipeline.
  - Updated the installed-artifact bulk fixture to use the correct five-band
    matched OLI product.
- Verification:
  - Focused filename and six-family tests: 2 passed.
  - Bulk plus installed-smoke tests: 44 passed.
  - Full suite: 295 collected, 289 passed, 6 skipped; known warnings only.
  - Ruff, compileall, `git diff --check`, docs-link validation, strict MkDocs,
    and AI-transparency freshness checks passed.
  - Fresh wheel and sdist build passed; the freshly built wheel passed the
    bounded offline installed-artifact smoke for normal, drone, and bulk.
- Blockers: None. Commit `4f99bec` is present on `origin/main`.
- Next recommended task: Rerun native preflight on the read-only 122-flightline
  staging tree and retain its census/exclusion outputs as production-validation
  evidence.

### P73. Generalize Bulk Profiles, Products, Pairing, and Exclusions

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-04
- Goal: Keep the bulk workflow generic by modeling flightline identity,
  product recognition, analysis requirements, translation relationships, and
  structured exclusions independently of any validation archive, site set,
  sensor pair, or manuscript analysis.
- Scope:
  - Add an extensible identity/product registry and generic translation-pair
    descriptors while retaining built-in NEON and Landsat/MicaSense support.
  - Separate processing completeness, product availability, and
    profile-specific analysis eligibility, including minimal target-only input.
  - Add deterministic machine-readable exclusion records and configurable
    invalid-flightline behavior with population-safe exclusion as the default.
  - Expose simple analysis/profile and sensor/pair selection through Python and
    CLI, preserve current calls, and return a useful structured preflight.
  - Cover generic/nested/target-only/zero-byte/missing/malformed/duplicate/
    transient/optional-QA cases with tiny neutral fixtures and update the
    generic single/multiple/bulk user journey.
- Plan:
  - Audit the just-added archive adapter and existing bulk analysis assumptions
    against current package metadata, public APIs, normal output naming, tests,
    and docs.
  - Introduce small immutable profile/product/pair/reason-code contracts and
    centralize target recognition without changing upstream science.
  - Adapt discovery, extraction, catalog persistence, orchestration, and
    preflight around those contracts; keep analysis modules independently
    callable and merged-Parquet compatibility intact.
  - Verify focused behavior first, then full tests, lint, compilation, strict
    docs, generated artifacts, and a fresh package build when tooling permits.
- Outcome: Added modular scientific identity parsing, analysis profiles,
  product and translation-pair registries, target-only eligibility, strict
  per-flightline validation, population-safe extraction, deterministic
  exclusion Parquet/JSON/CSV, configurable pair selection, structured
  preflight, provenance, generic documentation, and neutral regression
  fixtures. P74 corrected the final production-discovered default band-schema
  mismatch without adding campaign-specific behavior.
- Verification: Full source suite, Ruff, compileall, documentation links,
  strict MkDocs, transparency freshness, package build, and exact-wheel
  installed-artifact smoke passed on 2026-09-06; see P74 for counts.
- Blockers: None.
- Next recommended task: Preserve the real staging run as external validation
  evidence; do not encode its hierarchy or flightline count in package logic.

### P72. Consume Completed Flightline Archives in the Bulk Pipeline

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-04
- Goal: Make `run_bulk_pipeline` consume completed normal-pipeline flightline
  directories beneath arbitrary compute/storage folders, derive compact
  restart-safe analytical observations in a separate output cache, and retain
  compatibility with canonical merged-Parquet inputs.
- Scope:
  - Audit and document the actual normal-pipeline on-disk output contract.
  - Add automatic or explicit discovery modes for completed flightline outputs
    and prebuilt merged Parquets, with canonical NEON identity authoritative.
  - Add fast metadata-only preflight, duplicate/incomplete classification,
    QA-aware catalog records, chunked target-product extraction, provenance,
    failure isolation, and restart-safe per-flightline caches.
  - Feed compact observations into the existing DuckDB/census/translation/LOSO
    analysis layer without changing scientific algorithms, coefficients,
    thresholds, or normal-pipeline defaults.
  - Update tests, the bulk vignette/notebook workflow, and publication-facing
    documentation for the real Aug 2026 archive layout.
- Plan:
  - Trace authoritative normal output naming and the current bulk schema and
    analysis requirements before selecting required target products.
  - Extend catalog/preflight models and discovery with analysis-specific
    eligibility and duplicate handling.
  - Implement bounded ENVI-to-compact-Parquet extraction under `bulk_output/cache`
    using existing readers, followed by the existing analytical pipeline.
  - Add realistic nested-tree, duplicate, incomplete, restart, no-data, and
    end-to-end tests; then run targeted and repository-wide verification.
- Audited normal-pipeline output contract:
  - The scientific unit is `<base>/<canonical-flightline-id>/`; the HDF5 input
    may remain at `<base>/<canonical-flightline-id>.h5`.
  - Raw ENVI is persisted as the canonical uncorrected `*_envi.img/.hdr` pair.
    Corrected ENVI is persisted as
    `<id>_brdfandtopo_corrected_envi.img/.hdr`, with correction JSON and the
    canonical `<id>_brdf_model.json` sidecar.
  - A completed convolution stage persists seven target ENVI pairs: Landsat 5
    TM, Landsat 7 ETM+, Landsat 8 OLI, Landsat 9 OLI-2, MicaSense, and the two
    wavelength-matched MicaSense products. Brightness-adjusted products and
    their convolution-only `*_undarkened_envi` companions may both exist.
  - Root QA files and `qa/stages/*` products are persisted when their stages
    complete; metadata/config JSON and CSV sidecars are optional evidence.
  - Raw, corrected, target-sensor, and merged Parquets are conditional on the
    extraction branch and successful downstream completion. Full extraction
    creates them by default, while polygon extraction deliberately skips the
    full-pixel Parquets. Therefore merged Parquet is useful compatibility input
    but is not a valid prerequisite for recognizing a completed archive.
  - Current translation analyses require only canonical identity and at least
    one wavelength-matched MicaSense/Landsat target pair. They do not require
    rereading corrected hyperspectral bands or rerunning convolution.
- Outcome:
  - `run_bulk_pipeline(..., input_mode="auto")` now prefers recursively
    discovered canonical completed-flightline directories, while explicit
    `flightline_outputs` and compatible `merged_parquet` modes remain available.
  - Metadata-only preflight catalogs canonical identity, arbitrary outer
    storage provenance, raw/corrected/target products, QA status and selected
    QA invalid/no-data metrics, pair eligibility, duplicates, structural
    rejection reasons, source bytes, and estimated cache bytes without reading
    raster pixels.
  - Eligible target-sensor ENVI products are read in bounded windows through
    the existing Parquet reader. Narrow per-sensor files and joined
    observations are written only under `bulk_output/cache`, carry source and
    extraction provenance, reuse valid caches, and isolate failures by
    flightline. Correction and convolution are never recomputed.
  - The existing DuckDB federation, census, pooled/per-flightline/per-site and
    balanced regressions, candidate coefficient export, and leave-one-site-out
    modules consume the compact caches unchanged.
  - README, architecture/output/CLI/naming documentation, bulk vignette,
    notebook, and publication audit now state the direct normal-output contract.
    The installed-artifact smoke fixture also exercises this preferred mode.
- Verification:
  - `.venv/bin/pytest -q tests/test_bulk_pipeline.py tests/test_installed_artifact_smoke.py`
    — 27 passed.
  - `.venv/bin/pytest -q` — 272 passed, 6 skipped.
  - `uvx ruff check src tests scripts/check_installed_artifact.py scripts/check_release_metadata.py scripts/generate_ai_transparency.py scripts/generate_validation_docs.py scripts/run_validation_campaign.py`
    — passed.
  - Python compileall, notebook JSON validation, docs-link check, strict MkDocs
    build, AI-transparency freshness check, and `git diff --check` — passed.
  - A fresh wheel rebuild was attempted for a new exact-artifact run, but the
    execution approval service rejected cache access after its usage limit was
    reached. The installed-smoke code path itself passed in the focused test;
    the rebuilt-wheel rerun remains an explicit verification gap rather than a
    hidden success claim.
- Blockers: None for the implemented source contract. Fresh exact-wheel
  confirmation remains pending external tool availability.
- Next recommended task: Generalize completed-flightline discovery, product
  requirements, and translation relationships so the validation archive
  remains an example rather than the package data model (P73).

### P71. Bounded Stage-Complete Installed-Artifact Validation

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-04
- Goal: Make the exact built wheel execute every major public stage of the
  normal NEON, drone, and bulk pipelines on deliberately tiny deterministic
  fixtures outside the checkout, while keeping production-scale scientific
  validation as a separate evidence tier.
- Scope:
  - Extend `scripts/check_installed_artifact.py` to exercise real correction,
    convolution/resampling, extraction, merge, QA, restart, drone full/polygon,
    and bulk materialization paths without altering scientific algorithms or
    defaults.
  - Add explicit fixture/resource budgets, offline isolation, readable-output
    assertions, and focused tests for the smoke framework.
  - Remove the normal pipeline's runtime dependence on the repository-local
    `bin/validate_parquets` implementation.
  - Add a Python 3.10/3.11/3.12 clean-wheel release-artifact gate and document
    the two-tier synthetic-smoke versus real-production validation contract.
- Plan:
  - Trace the three pipeline orchestrators and reuse the smallest valid
    synthetic fixtures and production stage functions already covered nearby.
  - Move Parquet validation into an installed package module with a compatible
    repository CLI wrapper and focused regression tests.
  - Implement and test bounded stage-complete fixtures, then integrate the
    exact built artifact into release CI without adding a publishing step.
  - Update the publication audit and durable production-validation evidence
    template, build both artifacts, clean-install the exact wheel across the
    supported matrix, and record only observed results.
- Outcome:
  - Expanded `scripts/check_installed_artifact.py` into a deterministic,
    offline, stage-complete exact-artifact check. Normal uses an 8 x 8 x 32 H5
    and runs raw ENVI, BRDF/topographic preparation and application, all seven
    sensor products, full Parquet extraction, merge, stage/legacy QA, and a
    restart reuse assertion. Drone uses two 8 x 8 x 10 H5 fixtures and runs
    real correction, full and intersecting-polygon extraction, merge, and QA.
    Bulk uses three flightlines/twelve rows and runs discovery, catalog,
    DuckDB, census, translation, LOSO, optional materialization, and restart.
  - Added one-worker/thread and eight-row chunk limits, fixture-dimension and
    2 MiB H5 ceilings, blocked sockets, temp-root/symlink containment, a 128 MiB
    output ceiling, readable-value/schema assertions, and elapsed/size output.
  - Moved Parquet validation into installed
    `spectralbridge.parquet_validation`, added the
    `spectralbridge-validate-parquets` console command, and retained the former
    repository script only as a compatibility wrapper.
  - Refactored the GitHub release workflow to run source/docs/version gates,
    build wheel and sdist once, run `twine check`, install the exact wheel in
    clean Python 3.10/3.11/3.12 jobs plus the sdist on Python 3.10, and permit a
    GitHub release only after all artifact smokes pass. No PyPI publish step
    was added.
  - Documented Tier A installed-artifact CI versus Tier B large-VM production
    validation and added a durable production-run evidence checklist.
- Verification:
  - Focused source tests: 81 passed, with existing deprecation/all-NaN warnings.
  - Full source suite passed with six skips and the same known warnings.
  - Ruff passed for `src`, `tests`, and all release/validation scripts used by
    the workflow. Python compilation, generated AI-transparency and validation
    checks, documentation links, strict MkDocs build, and workflow YAML parsing
    also passed.
  - The release-metadata gate correctly rejects the current `v2.2.0` candidate
    because the first changelog version is `2.3.0`; this is a documented release
    decision, not a smoke-framework failure.
  - Final build: wheel (371,053 bytes) and sdist (15,644,694 bytes) succeeded;
    both passed
    `twine check`. Expected setuptools license-deprecation and existing sdist
    inventory warnings remain.
  - The final exact wheel stage-complete smoke passed outside the checkout on
    local macOS Python 3.10.16, 3.11.11, and 3.12.8; dependency checks passed
    in all three environments. Temporary output remained approximately
    12.2–12.5 MB per run. The first complete matrix pass finished in
    28.350, 30.329, and 28.228 seconds respectively; the final rebuilt-wheel
    pass also completed successfully.
  - The final exact sdist install and the same smoke passed on Python 3.10.16,
    producing 12,224,965 bytes in 18.148 seconds; its dependency check passed.
  - Synthetic H5 files are approximately 24,016 bytes (normal) and 18,296
    bytes (drone). Wheel SHA-256:
    `5761dcde1e6340dda83f4e34fad28888a4219799783a1f26611a4b01af4dcfe1`;
    sdist SHA-256:
    `557a3e3d052defe8e6e72e001eea58dadf87875d9a15a0828c67141f5057d1c5`.
- Remaining blockers: The actual Linux GitHub matrix has not run until this
  change reaches CI. PyPI remains blocked on maintainer decisions for release
  version/history, authorship and DOI, data/asset provenance and licensing,
  dependency policy, and trusted-publishing ownership/configuration.
- Next recommended task: Resolve the publication version and approved citation
  identity, then run a release-candidate Tier B validation on a large-memory VM
  and attach both tiers of evidence to the candidate.

### P70. PyPI Publication-Hardening Audit

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-03
- Goal: Determine, from built distribution artifacts and clean installed
  environments, whether the normal NEON, drone, and bulk pipelines can be run
  after `pip install earthlab-spectralbridge` without a repository checkout.
- Scope:
  - Inventory public APIs, CLIs, runtime package data, dependencies, Python
    support, version/citation metadata, CI/release workflows, documentation,
    compatibility paths, scientific configuration, licensing, and repository
    hygiene.
  - Build and inspect the real wheel and sdist, validate their metadata, and
    install artifacts into isolated environments with the checkout excluded
    from import resolution.
  - Exercise all three installed pipelines with the smallest meaningful
    offline fixtures available, recording limitations rather than changing
    scientific behavior.
  - Create an authoritative prioritized audit and ordered PyPI release
    checklist; do not publish, tag, or broadly refactor during this task.
- Plan:
  - Audit package configuration, APIs, resources, docs, tests, CI, release
    metadata, citation, license, and prior readiness material.
  - Build wheel and sdist with intended tooling and inspect exact contents.
  - Run clean-install import, CLI, resource, and three-pipeline smoke checks.
  - Document blockers and maintainer decisions with concrete evidence and
    update this work queue after verification.
- Outcome:
  - Added `docs/dev/publication-hardening-audit-2026-09-04.md` as the current
    authoritative PyPI readiness decision. The verdict is **not ready** and the
    audit records six release blockers, high-priority risks, evidence limits,
    ownership, and an ordered publication checklist.
  - Built and inspected the exact 2.2.0 wheel and sdist, validated both with
    Twine, and confirmed that all five runtime data resources are in both
    artifacts and load from installed package paths.
  - Clean-installed the wheel outside the checkout on Python 3.10, 3.11, 3.12,
    and 3.14 and the sdist on Python 3.10. Imports, dependencies, all 15 CLI
    help paths, and the deliberately abbreviated three-pipeline smoke passed.
  - Added `scripts/check_installed_artifact.py`, which rejects checkout imports,
    checks public APIs/resources, runs real synthetic normal H5-to-ENVI and
    drone orchestration paths, and runs the tiny bulk catalog/DuckDB/census/
    translation/leave-one-site-out path.
- Verification:
  - `.venv/bin/pytest -q` (passed; 6 skipped, existing warnings only)
  - `.venv/bin/pytest -q tests/test_drone_pipeline.py` (53 passed)
  - `.venv/bin/pytest -q tests/test_bulk_pipeline.py` (14 passed)
  - `.venv/bin/pytest -q tests/test_qa` (5 passed, 1 skipped)
  - `uvx ruff check src tests scripts/check_installed_artifact.py scripts/generate_ai_transparency.py scripts/generate_validation_docs.py scripts/run_validation_campaign.py` (passed)
  - `.venv/bin/python -m compileall -q src/spectralbridge scripts/check_installed_artifact.py` (passed)
  - `.venv/bin/python scripts/check_docs_links.py` (passed)
  - `.venv/bin/mkdocs build --strict --site-dir /tmp/spectralbridge-pypi-audit-site` (passed; existing navigation/tool notices only)
  - `.venv/bin/python scripts/generate_ai_transparency.py --check` (passed)
  - `git diff --check` (passed)
  - `uv build`, artifact-content inspection, and `uvx twine check` (passed;
    deprecated Setuptools license-metadata warnings recorded in the audit)
  - Clean wheel smoke on Python 3.10.16, 3.11.11, 3.12.8, and 3.14.3 and clean
    sdist smoke on Python 3.10.16 (passed outside checkout)
- Release blockers:
  - The complete installed-wheel contract is not yet demonstrated: the normal
    correction/convolution/extraction/merge/QA path and drone correction plus
    full/polygon extraction paths remain outside the release smoke.
  - Release automation lacks PyPI publishing and required clean-artifact gates;
    version history, author/DOI metadata, packaged-data/assets provenance, and
    package-first PyPI instructions require resolution.
- Next recommended task: Close audit blocker B1 by extending the release smoke
  with approved tiny fixtures for the complete normal path and both drone
  extraction modes, without changing scientific defaults or algorithms.

### P69. Production Bulk Population-Analysis Architecture

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-03
- Completed: 2026-09-03
- Goal: Harden the independent bulk pipeline for read-only, production-scale
  collections of completed flightlines; recover canonical scientific identity
  from products rather than distributed-compute folder names; use virtual
  DuckDB observations by default; and add population-aware translation and
  leave-one-site-out analyses.
- Scope:
  - Keep the normal NEON and drone pipelines unchanged.
  - Add a canonical flightline/source-file catalog with explicit duplicate and
    rejection handling, source provenance, product availability, schemas, and
    recoverable processing configuration.
  - Isolate all bulk outputs in a fresh directory and make full observation
    materialization opt-in.
  - Refactor bulk logic into catalog, dataset, provenance, and modular analysis
    modules.
  - Implement dataset census, pixel/flightline/site and balanced synthetic
    translation summaries, and leave-one-site-out validation.
  - Expand bulk tests, CLI/API contracts, and production documentation.
- Plan:
  - Audit the current bulk framework, canonical NEON paths/names, merged-table
    schemas, QA metadata, and existing validation analysis.
  - Implement the catalog and virtual dataset contracts with deterministic
    manifests and restart validation.
  - Add the three analysis families as independently callable modules using
    column-projected DuckDB queries.
  - Add synthetic regression fixtures covering identity, sister runs,
    duplicates, heterogeneous schemas, balancing, LOSO, and source immutability.
  - Run focused and broader tests, compile/lint checks, strict docs validation,
    and regenerate AI transparency artifacts.
- Outcome:
  - Added an independent `spectralbridge.bulk` package with catalog,
    provenance, virtual-dataset, and modular analysis layers; neither the
    normal NEON pipeline nor the drone pipeline was changed.
  - Canonical identities now come from SpectralBridge product names, sister
    runs remain independent, and true cross-directory duplicate identities
    are cataloged and excluded explicitly.
  - The default DuckDB observation relation reads accepted Parquet products
    in place, while `materialize_observations=True` creates an optional
    consolidated Parquet artifact in the new output tree.
  - Added metadata-only dataset census, pooled/per-flightline/per-site and
    balanced synthetic translation analyses, candidate coefficient exports,
    and leave-one-site-out validation with explicit insufficient-data states.
  - Corrected the three reusable-analysis Parquet registration expressions so
    they parse under the supported Python 3.10 grammar while preserving SQL
    path escaping.
  - Expanded the CLI, API documentation, production vignette, schemas,
    naming/output contracts, notebook, and regression coverage.
- Verification:
  - `.venv/bin/pytest -q` (passed; 6 skipped, existing warnings only)
  - `.venv/bin/pytest -q tests/test_bulk_pipeline.py` (14 passed)
  - `.venv/bin/python -m compileall -q src/spectralbridge` (passed)
  - Python 3.10 grammar parse of all Python files under `src`, `tests`, plus
    `scripts/generate_ai_transparency.py` (140 files passed)
  - `.venv/bin/python scripts/check_docs_links.py` (passed)
  - `.venv/bin/mkdocs build --strict --site-dir /tmp/spectralbridge-production-bulk-site`
    (passed; existing MkDocs navigation/version notices only)
  - `.venv/bin/python scripts/generate_ai_transparency.py --check` (passed)
  - `git diff --check` (passed)
- Blockers: Ruff is not installed in the repository virtual environment or on
  `PATH`, so the requested Ruff check could not be run.
- Next recommended task: Add the first correction-effectiveness population
  analysis, comparing raw, topographically corrected, and BRDF-corrected
  products by site and flightline using the cataloged stage/configuration
  provenance.

### P68. Across-Track Half-Flight Processing

- Priority: User-directed
- Status: Complete
- Owner: Cursor Agent
- Started: 2026-09-03
- Completed: 2026-09-03
- Goal: Add an opt-in `split_across_track` mode that processes a NEON
  flightline as independent left/right column halves without changing the
  default full-flightline path.
- Outcome: Default `go_forth_and_multiply` / `process_one_flightline` path
  is unchanged. `split_across_track=True` downloads the original H5 once,
  then processes `{id}_left` and `{id}_right` with an across-track H5
  column window so ENVI + BRDF only load that half. Shared H5 stays at
  `<base>/<id>.h5`; each half folder gets a full renamed product tree.
- Verification: `pytest -q tests/test_neon_cube.py tests/test_split_across_track.py tests/test_pipeline_ray_engines.py tests/test_stage_export.py tests/test_brdf_topo_chunking.py tests/test_brdf_topo_streamlined.py`
- Blockers: None.
- Next recommended task: Run a real stalled YELL/WREF flightline with
  `split_across_track=True` and `engine="thread", max_workers=1`.

### P67. Defer Stage QA Until End Of Flightline And Bound ENVI Reads

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-17
- Goal: Keep the new stage QA reports (acquisition through analysis tables)
  and the legacy flightline QA panel, but run both only after the scientific
  pipeline has finished. Stage QA must read each stage's on-disk ENVI/Parquet
  products with bounded sampling so Jupyter kernels do not OOM after BRDF/topo
  writes a multi-GB corrected cube.
- Plan:
  - Stop emitting stage QA between download/export/correction/convolution.
  - After polygon extraction (or skip), free memory, then
    `run_completed_flightline_qa` followed by `render_flightline_panel`.
  - Sample hyperspectral ENVI from a BSQ memmap one band at a time; never
    materialize a full cube as float32.
  - Add regression tests and update stage-QA docs.
- Completion notes:
  - Mid-stage `_emit_stage_qa_safe` calls were removed from
    `process_one_flightline` and from the H5 download loop.
  - `_run_end_of_pipeline_qa` runs after convolution/merge/polygon: stage QA
    from on-disk artifacts, then the legacy `_qa.png` panel.
  - `emit_stage_qa` memmaps BSQ ENVI and copies a spatial preview one band at
    a time; paired BRDF QA loads the reference preview separately and does not
    keep two full cubes.
  - `qa_mode="off"` still skips new stage reports but still writes the legacy
    panel. Default remains `standard`.
- Verification:
  - `/opt/anaconda3/bin/pytest -q tests/test_stage_qa.py tests/test_brightness_coefficients.py`
    (31 passed)
- Blockers: None.
- Next recommended task: Re-run the NIWO flightline with default `qa_mode`
  (or `"standard"`) so stage QA happens after convolution instead of after
  the BRDF write.

### P66. Add Independent Bulk Cross-Run Analysis Pipeline

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-09-03
- Goal: Add a pipeline, separate from the NEON and drone processors, that
  recursively discovers completed run outputs under a supplied directory,
  builds one restart-safe cross-run analysis dataset, and calculates pooled
  MicaSense-to-Landsat regressions from the full collection.
- Scope:
  - Accept a local root directory, including paths under the user's home
    directory, and recursively inventory compatible merged Parquet outputs.
  - Materialize a portable super-Parquet dataset and a queryable DuckDB
    catalog without loading all rows into Python memory.
  - Calculate deterministic pooled per-band MicaSense-to-Landsat regression
    coefficients with source and row-count provenance.
  - Keep all artifacts in an explicit bulk-analysis output directory and make
    no changes to individual NEON or drone run directories.
  - Add a public Python entry point, dedicated CLI, focused tests, and user and
    reference documentation.
- Plan:
  - Audit existing merge, sensor-panel, path, CLI, documentation, and testing
    conventions.
  - Implement recursive discovery, schema-aware union, DuckDB-backed
    materialization, pooled regression summaries, and restart-safe manifests.
  - Add regression and contract tests for discovery, provenance, incompatible
    inputs, deterministic reruns, and CLI/API exposure.
  - Document inputs, outputs, scientific interpretation, and the distinction
    between pooled synthetic regression and brightness adjustment.
  - Run focused tests, lint or compilation checks, documentation validation,
    and AI-transparency regeneration.
- Outcome (2026-09-03):
  - Added the independent `run_bulk_pipeline` API and `spectralbridge-bulk`
    CLI. They accept one canonical merged Parquet or recursively inventory a
    supplied directory tree without invoking or mutating the NEON and drone
    orchestrators.
  - Defaulted discovery to full-pixel
    `*_merged_pixel_extraction.parquet` products and added explicit `polygon`
    and `both` modes so polygon subsets are not silently double-counted.
    Invalid canonical candidates remain visible as rejected catalog records.
  - Added a streaming DuckDB union-by-name build of
    `bulk_observations.parquet` with per-row source provenance, plus
    `bulk_analysis.duckdb`, `bulk_sources.parquet`, pooled coefficient
    JSON/Parquet, and a restart manifest.
  - Added exact pooled MicaSense-X/Landsat-Y regressions across all valid rows,
    recording slope, intercept, correlation, R², bias, RMSE, MAE, row count,
    source count, and value ranges. The artifacts explicitly retain the
    same-source synthetic evidence boundary and state that upstream persisted
    brightness state is consumed as-is rather than refitted.
  - Added five focused bulk-pipeline tests, public API/CLI coverage, a dedicated
    documentation page, CLI/API/output/schema references, README/start-page
    guidance, and a clean runnable bulk-analysis notebook.
- Verification:
  - Full `pytest -q` suite passes with the repository's six expected skips.
  - Thirty focused bulk, sensor-panel, public-API, and notebook tests pass; the
    five bulk-specific tests also pass independently.
  - Strict MkDocs build, documentation link validation, Python compilation,
    diff whitespace checks, and AI-transparency freshness checks pass.
- Blockers: Ruff is not installed in the local environment, so Ruff could not
  be run.
- Next recommended task: Run `spectralbridge-bulk` against the real processed
  data tree, review the pooled population and upstream brightness consistency,
  and only then approve a versioned coefficient set for drone translation.

### P65. Repair Current Full-Suite Test Failures

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-17
- Goal: Resolve the pasted full-suite failures without changing scientific
  assumptions or pipeline behavior.
- Scope:
  - Align brightness coefficient tests and synthetic QA fixtures with the
    currently packaged brightness coefficient JSON files.
  - Make pipeline engine tests robust to no-op/stubbed downloads while keeping
    real download logging intact.
  - Confirm the stale Playwright docs assertion is already repaired locally or
    patch it if needed.
  - Refresh AI transparency artifacts after logging the prompt.
- Plan:
  - Read the failing tests, current coefficient files, and orchestration code.
  - Apply the smallest code/test changes that restore the intended contracts.
  - Run focused failing tests plus lightweight repository checks.
- Outcome (2026-08-17):
  - Confirmed the pasted Playwright assertion was already repaired locally; the
    local test now checks the durable "Before minus after correlation." table
    cell.
  - Treated commit `8417135` and the packaged brightness JSON files as the
    current source of truth, then updated brightness tests and the synthetic
    stage-QA brightness fixture to use those current coefficients instead of
    stale pre-update values.
  - Made the high-level pipeline logger tolerate test stubs or no-op download
    helpers that return `None`, while real downloads still log the returned H5
    filename.
  - Regenerated and verified AI transparency artifacts after logging this
    prompt.
  - Focused failing tests pass, and the exact pasted full command
    `pytest -q --cov=spectralbridge --cov-branch` passes locally with 53.94%
    coverage against the 45% floor.
- Blockers: Ruff is not installed in the local `.venv`, so no Ruff check was
  available.
- Next recommended task: Decide whether checked-in real R10C brightness QA
  artifacts should be regenerated from products produced with the newer Table
  Mountain HLS coefficient table, or explicitly labeled as historical
  validation artifacts.

### P64. Add Printable Combined Stage QA PDF

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-17
- Goal: Produce a single downloadable PDF companion to the combined stage-QA
  HTML report so users can compare complete flightline summaries outside the
  browser.
- Scope:
  - Add a canonical `combined_qa.pdf` artifact next to `combined_qa.html`.
  - Build the PDF from the same combined and stage payloads used by the HTML
    reports, including stage summaries and available diagnostic figures.
  - Preserve existing HTML, JSON, plot, naming, and restart behavior.
  - Document the artifact and add focused regression coverage.
- Plan:
  - Extend the combined QA paths and report assembly code.
  - Add a deterministic multi-page PDF renderer with graceful handling of
    missing stage plots.
  - Verify with a focused stage-QA test and update generated AI transparency.
- Outcome (2026-08-17):
  - Added canonical `qa/combined/combined_qa.pdf` output via
    `CombinedQAPaths.pdf`.
  - `assemble_combined_report()` now writes the HTML first and then emits a
    single letter-sized, page-numbered PDF containing the combined summary,
    cross-stage interpretation, pipeline evolution figure, each stage summary,
    and each available stage diagnostic image.
  - Regenerated the checked-in R10C validation artifact at
    `docs/validation/artifacts/r10c-l002-20210915/qa/combined/combined_qa.pdf`
    as a 19-page PDF.
  - Updated output and stage-QA docs and refreshed AI transparency artifacts.
  - Focused stage-QA tests, compile checks, doc-link checks, PDF metadata
    inspection, and rendered-page visual checks pass.
- Blockers: Ruff is not installed in the local `.venv`, so Ruff could not be
  run from this environment.
- Next recommended task: Add a small CLI/status message that prints the PDF path
  after `spectralbridge-stage-qa` rebuilds an existing flightline report.

### P63. Diagnose BRDF Kernel Crash At Zero Percent

- Priority: User-directed
- Status: Paused after user redirect
- Owner: Codex
- Started: 2026-08-17
- Goal: Determine why the local kernel exits as BRDF processing begins and
  distinguish an out-of-memory/process-backend failure from a scientific data
  or algorithm error.
- Scope:
  - Trace BRDF initialization, chunk allocation, and execution backend settings.
  - Inspect the available R10C run artifacts and any local diagnostic logs.
  - Report the evidence-backed cause and conservative ways to run the existing
    pipeline without changing its scientific assumptions.
- Plan:
  - Read the BRDF/topographic orchestration and its focused tests/docs.
  - Estimate first-chunk memory and identify work duplicated across workers.
  - Reproduce only with a bounded diagnostic if existing evidence is
    insufficient, then document findings and next actions.
- Current finding:
  - Evidence gathered before redirect points to first-tile memory pressure in
    scene-mode BRDF/topographic application rather than a scientific data
    quality failure: the R10C cube expands to roughly 10 GiB as float32, and the
    current scene-mode apply path can hold several full-scene arrays before the
    progress bar advances beyond 0%.
- Remaining work:
  - If resumed, provide the user-facing diagnosis and optionally implement a
    bounded row-strip application mode that preserves scene-level coefficients.

### P62. Synthetic Sensor Regression Plot And Coefficient Sidecar

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-17
- Goal: Add an explicit end-of-run comparison of paired synthetic MicaSense and
  Landsat products, with the plotted linear-regression coefficients retained
  for inspection while empirical calibration remains deferred.
- Scope:
  - Reuse the existing wavelength-matched MicaSense/Landsat synthetic panels.
  - Label the plot as a synthetic diagnostic rather than empirical calibration.
  - Persist deterministic slope, intercept, correlation, R², and sample-count
    records for every plotted band pair.
  - Preserve existing PNG filenames and pipeline restart behavior.
- Plan:
  - Refactor the plotting regression helper to return its displayed metrics.
  - Write one JSON sidecar beside each generated comparison panel.
  - Add focused regression tests and document the new QA artifact.
- Outcome (2026-08-17):
  - Preserved the existing end-of-run MicaSense-versus-Landsat PNG filename and
    made its title and footer explicitly identify both axes as synthetic
    products derived from the same corrected NEON source.
  - The plotted ordinary least-squares equation now comes from one reusable
    metric record containing slope, intercept, correlation, R², and sample
    count. Each PNG receives an atomic, same-stem JSON coefficient sidecar.
  - Made DuckDB reservoir sampling repeatable with a fixed seed so repeated
    runs produce identical coefficient records; the deterministic fallback
    also avoids random ordering.
  - Added focused numerical and artifact tests, including byte-identical JSON
    regeneration. Nine targeted tests, strict MkDocs, documentation links,
    generated-page checks, AI-transparency freshness, compilation, and visual
    inspection pass.
- Blockers: None.
- Next recommended task: Later empirical translation work should supply paired
  observed sensor measurements and blocked validation folds; it must not reuse
  these same-source synthetic coefficients as fitted calibration evidence.

### P61. Repair Stale Topographic Validation Browser Assertion

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-17
- Goal: Restore the docs browser smoke test after the generated topographic
  validation page replaced an older prose sentence with structured check and
  diagnostic documentation.
- Scope:
  - Align the browser assertion with durable content generated from
    `scripts/validation_docs_content.py`.
  - Preserve the current scientific wording and generated-doc contract.
  - Rebuild the docs and run focused source and browser verification.
- Plan:
  - Confirm the rendered page contains the structured topographic diagnostic.
  - Replace only the stale prose assertion with a current durable contract.
  - Run focused validation-doc and Playwright tests, then record the outcome.
- Outcome (2026-08-17):
  - Confirmed the failure was test drift introduced when the generated module
    guide replaced the legacy sentence with structured check and diagnostic
    tables; the validation results and page generation were current.
  - Replaced the deleted prose assertion with the unique generated diagnostic
    definition, `Before minus after correlation.`, preserving the intended
    topographic-correction browser contract without changing scientific text.
  - Generated validation pages are current, five focused validation-doc tests
    pass, strict MkDocs build passes, the rendered diagnostic is uniquely
    visible, and the full Playwright docs smoke test passes.
- Blockers: None.
- Next recommended task: Continue P46 with a pinned, representative live NEON
  flightline inventory before interpreting the offline campaign as cross-site
  scientific validation.

### P60. QA Code Organization And Validation Website Guide

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-15
- Goal: Keep the expanded QA implementation easy to navigate and make the
  Validation website explain every implemented check in the stage where users
  encounter it, illustrated with the real R10C run.
- Scope:
  - Audit `src/spectralbridge/qa/` for clear responsibilities, naming,
    docstrings, and avoidable concentration of unrelated logic.
  - Refactor only where organization can improve without changing scientific
    calculations, thresholds, schemas, filenames, or pipeline behavior.
  - Expand every Validation module page with the test purpose, varied inputs,
    pass/fail interpretation, diagnostics, limitations, and related stage QA.
  - Add a stage-oriented real-data validation guide with example figures from
    the checked-in R10C report bundle and clear links to HTML/JSON evidence.
  - Keep generated validation pages reproducible from their generator.
- Plan:
  - Inventory QA source modules, test ownership, validation-page generation,
    navigation, and real figures.
  - Add a concise QA architecture map and extract documentation metadata from
    generated-page prose so tests remain traceable and maintainable.
  - Regenerate the website pages, add real stage examples, and verify source,
    generated-doc, link, visual, lint, and test contracts.
- Outcome (2026-08-15):
  - Confirmed that `src/spectralbridge/qa/` already separates schemas, paths,
    thresholds, metrics, brightness diagnostics, network diagnostics, plots,
    stage assembly, reporting, and orchestration. Added section markers and
    missing helper docstrings in the stage coordinator without changing its
    calculations, thresholds, schemas, filenames, or output behavior.
  - Added a maintainer-facing QA implementation map with module ownership,
    execution flow, extension rules, and matching test locations.
  - Centralized publication-facing explanations in typed documentation records.
    Every recorded module input, Boolean check, diagnostic, real-stage check
    family, pass contract, review action, and evidence limitation is covered by
    a regression test.
  - Expanded the Validation overview and all eight module pages, and added a
    six-stage QA guide that reports the observed R10C status and value for each
    check family. The pages distinguish software contracts, numerical QA, and
    scientific validation and preserve `WARN`/`NOT EVALUATED` evidence.
  - Added linked, captioned examples from every stage of the checked-in R10C
    run. Figure cards are responsive and use correct nested-page paths; a
    regression test protects that deployment contract.
  - Regenerated the website pages from campaign JSON, refreshed the AI
    transparency artifacts, and visually inspected desktop and narrow layouts.
    Focused validation tests, the full suite, repository-wide Ruff, strict
    MkDocs, documentation-link checks, generated-page freshness, and browser
    console checks pass.
  - Made the idempotence/skip test explicitly select the thread backend. Its
    subject is restart behavior, while Ray selection remains covered by the
    dedicated engine tests; this avoids a real Ray startup during unit tests.
- Blockers: None.
- Next recommended task: Continue P46 with a pinned, representative live NEON
  flightline inventory before interpreting the current offline campaign as
  cross-site scientific validation.

### P59. Complete Stage Figures And Python Brightness Diagnostics

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-15
- Goal: Give every canonical QA stage a meaningful image, add clear Parquet
  extraction/merge and correction diagnostics, and reproduce the historical R
  brightness-coefficient figures in tested Python code.
- Scope:
  - Emit at least one deterministic, location-labeled image for acquisition,
    input, correction parameters, combined correction, convolution, and
    analysis-table stages.
  - Add table-structure and merged-output plots without loading entire Parquet
    products into memory.
  - Port the plots and statistical intent in `coef_plots_Ty.qmd` at commit
    `a30498a` to Python against the packaged coefficient JSON files.
  - Add brightness-correction numerical and plotting tests without changing
    coefficients or correction behavior.
- Plan:
  - Audit the historical QMD, active brightness code, coefficient schemas,
    stage artifacts, and existing tests.
  - Add reusable stage renderers and a Python coefficient-diagnostics entry
    point using the existing QA plot contract.
  - Regenerate the real report bundle, document the figures, and verify tests,
    lint, docs, and generated artifacts.
- Outcome (2026-08-15):
  - Added deterministic, location-labeled images for every canonical stage:
    source artifact inventory, input reflectance, correction parameters,
    combined BRDF/topographic correction, spectral convolution with brightness
    audits, and Parquet extraction/merge structure.
  - Added stage-QA schema 1.3 and plot-contract version 1.1. Every stage records
    the plot contract; new fixed ranges cover brightness adjustments, BRDF
    coefficients, and physical geometry summaries.
  - Ported the core statistical intent of historical `coef_plots_Ty.qmd` into
    Python: paired before/after reflectance, per-band linear gains,
    fitted-versus-configured coefficient profiles, and bandwise medians.
    Invalid diagnostic cells are excluded pairwise and source products are not
    modified.
  - Added a non-provisional brightness-application contract test. On the real
    R10C run, all four Landsat products passed with maximum absolute fitted gain
    errors between `2.61e-08` and `2.76e-08`, against a `1e-4` tolerance.
  - Added a report-only physical-range review for persisted correction geometry.
    The real run now marks four sentinel-contaminated fields as `WARN`, displays
    their unfiltered summaries, and does not mask or rewrite them.
  - Parquet figures distinguish extracted and merged products while obtaining
    row counts and schemas through DuckDB rather than loading full tables.
  - Regenerated and visually inspected the checked-in R10C HTML/JSON/PNG report
    bundle. Focused tests, the full branch-aware suite, repository-wide Ruff,
    strict MkDocs build, documentation links, and AI-transparency freshness all
    pass. Combined branch-aware coverage is 52.84%, above the 45% gate.
- Blockers: None.
- Next recommended task:
  - Run a small multi-site pilot and review whether the fixed plot ranges and
    geometry-warning summaries remain interpretable before starting the full
    approximately 300-flightline campaign.

### P58. Comparable QA Plot Scales And Embedded Location Labels

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-15
- Goal: Make QA figures directly comparable across an approximately 300-run
  validation campaign without relying on surrounding report headers.
- Scope:
  - Standardize physical x/y axes and map color ranges wherever a shared scale
    is scientifically meaningful.
  - Preserve values outside display limits in metrics and annotate clipping;
    plotting limits must not alter data or QA calculations.
  - Embed flightline/location identity in every stage and combined figure.
  - Use georeferenced map axes when valid ENVI map metadata are available;
    otherwise label sampled row/column axes explicitly.
- Plan:
  - Define and document one reusable QA plotting-scale contract.
  - Pass location and map metadata through the stage plotting entry points.
  - Add plot-contract tests and regenerate the real-flightline report bundle.
- Outcome (2026-08-15):
  - Added stage-QA schema 1.2 and machine-readable plot-contract version 1.0
    with fixed wavelength, reflectance, valid/negative fraction, correction,
    RGB, and seam-score display ranges.
  - Standardized reflectance/difference map normalization. The correction map
    uses one fixed symmetric-log normalization so subtle differences remain
    visible while all runs keep identical endpoints and transformation.
  - Embedded compact site, domain, flightline, and date labels in every stage
    and combined figure. Spatial panels now use ENVI map metadata for UTM
    easting/northing axes, with explicit sampled row/column fallback.
  - Values outside display limits remain unchanged in files and metrics;
    affected panels annotate the clipped display fraction.
  - Added direct axis, color-normalization, georeferencing, location-label, and
    combined-figure contract tests. Regenerated and visually inspected the real
    R10C report bundle.
  - Full unit-mode suite: 218 passed and seven expected skips. Branch-aware
    coverage is 56.41% statements, 38.55% branches, and 52.01% combined.
- Blockers: None.
- Next recommended task:
  - Run a small multi-site pilot with plot-contract version 1.0 before the full
    campaign, then version any display-contract change instead of silently
    rescaling an active campaign.

### P57. Report-Only Footprint And Spectral-Quality Classification

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-15
- Goal: Interpret structural flight-track background and known poor-quality
  wavelength regions correctly in stage QA while retaining every pixel, band,
  and stored value unchanged.
- Scope:
  - Report bounding-box occupancy separately from valid support within the
    observed flight footprint.
  - Label established poor-quality wavelength regions in metrics, per-band
    summaries, checks, and reports without masking, filtering, replacing, or
    rewriting any data.
  - Evaluate unexpected high reflectance on the remaining usable wavelengths,
    while continuing to disclose the all-band result.
  - Do not change correction, convolution, extraction, or pipeline behavior.
- Plan:
  - Add report-only footprint and spectral-quality metrics to stage QA.
  - Add regression tests proving values are retained and classifications are
    explicit.
  - Regenerate the real-flightline QA artifacts and update their interpretation.
- Outcome (2026-08-15):
  - Added schema 1.1 footprint metrics that report bounding-box occupancy
    separately from valid support inside the observed footprint. No spatial
    value is cropped, masked, or rewritten.
  - Added report-only labels for the repository's established poor-quality
    wavelength ranges. Per-band metrics now use `known_bad_retained`, `usable`,
    or `unclassified_retained`; all-band summaries remain visible and no
    wavelength is removed.
  - Real input and corrected products retain all 426 bands, with 68 labeled as
    known bad. The all-band fraction above 1.2 remains 0.0593, while the usable
    358-band fraction is approximately 0.0000142. Within-footprint support is
    1.0 and bounding-box footprint occupancy remains 0.5713.
  - Regenerated the real report bundle. Overall QA is now `WARN`: input and
    correction warn about retained bad bands; convolution and every
    computational/output stage pass.
  - Added byte-preservation and classification regression coverage. The full
    unit-mode suite passes with 213 tests and seven expected skips; combined
    branch-aware coverage is 51.73%.
- Blockers: None.
- Next recommended task:
  - Validate these report-only classifications across the planned multi-site,
    multi-date campaign before changing any scientific mask policy.

### P56. Stage-by-Stage Scientific QA Framework

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Add deterministic, restart-safe, provenance-aware QA after every
  canonical processing stage and assemble a cross-stage report that tests
  physical signal preservation and computational artifacts.
- Repository audit:
  - The current NEON orchestrator has five explicit stage functions: download,
    raw ENVI export, correction-parameter JSON, combined BRDF/topographic
    correction, and sensor convolution; Parquet export, DuckDB merge, and the
    legacy final QA panel occur inside or immediately after convolution.
  - Topographic and BRDF correction are applied sequentially inside one
    canonical file-transform stage, but no topographic-only intermediate is
    persisted. QA must therefore state when separate attribution is not
    evaluable instead of inventing a stage artifact.
  - Existing `qa_plots.py` produces useful final PNG/JSON/PDF diagnostics, and
    `qa_metrics.py` defines a compact metrics schema, but there is no reusable
    stage-report schema, configured threshold classification, explicit
    `NOT EVALUATED`, or combined cross-stage synthesis.
  - `qa_dashboard.py` consumes `_qa_metrics.parquet`, but no producer for that
    documented artifact exists under `src/`; this is a pre-existing output
    contract gap.
  - The repository contains deterministic synthetic software fixtures but no
    checked-in real processed HDF5/ENVI/Parquet dataset. Synthetic reports can
    validate implementation mechanics but must not be presented as scientific
    evidence.
- Architecture plan:
  - Add a modular `spectralbridge.qa` package for schemas, configurable
    provisional thresholds, shared numerical metrics, seam/chunk diagnostics,
    deterministic stage paths, stage runners, plots, and HTML assembly.
  - Preserve existing `_qa.png/.json/.pdf` outputs while adding versioned stage
    JSON/HTML/PNG reports below each canonical flightline directory.
  - Emit standard QA automatically from `process_one_flightline`; expose an
    explicit off/standard/deep mode without changing scientific defaults.
  - Use actual on-disk stage artifacts and deterministic sampling. Record every
    unavailable diagnostic as `NOT EVALUATED` with a reason.
  - Assemble a combined report that compares valid fraction, reflectance
    summaries, correction magnitude, seam scores, and stage statuses, and only
    emits cross-stage findings supported by those metrics.
  - Add tests for deterministic paths/metrics, threshold logic, residuals,
    SRF support, seam/no-seam, chunk invariance, missing ancillary handling,
    report restart safety, and orchestrator integration.
  - Document what each implemented diagnostic means, its provisional threshold,
    how to reproduce it, attribution limitations, and which requested advanced
    diagnostics remain deferred pending real data or translation models.
- Progress (2026-08-14):
  - Added the versioned `spectralbridge.qa` package, automatic per-stage
    emission, combined HTML/JSON reports, provisional thresholds, deterministic
    sampling and fingerprints, spatial/spectral summaries, seam scoring,
    correction deltas, Parquet checks, and reusable SRF, chunk-invariance,
    residual, blocked-group, path, and cycle metrics.
  - Added `--qa-mode`, `spectralbridge-stage-qa`, focused regression tests, and
    the stage-QA documentation/output contract while preserving legacy QA.
  - Added a real-flightline validation page and a compact 3.4 MB bundle of
    stage JSON/HTML/PNG reports plus the legacy QA panel. The 2.4 GB HDF5 and
    approximately 21 GB of intermediate products remain local and unversioned.
  - Attempted the authorized NIWO L019 real-data download. NEON returned HTTP
    403 because its data endpoint now requires authentication. The attempt also
    exposed an invalid `requests.ProxyError` reference; this is fixed and
    protected by tests. Download helpers now read `NEON_API_TOKEN` or
    `NEON_TOKEN` from the environment and explain missing authentication.
  - Ran the user-provided R10C L002 2021-09-15 HDF5 through the complete bounded
    polygon pipeline with deep QA. The process exited normally, wrote 18
    readable Parquet products, and merged 25 rows × 929 columns. Provisional QA
    initially returned `FAIL` for 0.5713 all-array valid support and 0.0593 of
    sampled source values above 1.2; correction magnitude itself passed at
    absolute-difference q99 0.003894. P57 subsequently stratified those metrics
    by flight footprint and established bad-band regions without changing data.
  - The real run exposed and prompted regression fixes for missing reflectance
    scale/no-data ENVI metadata, no-data leakage through Landsat brightness
    adjustment, polygon table discovery, legacy-panel reflectance scaling and
    no-data masking, its fixed count-scale plot axis, and an eager NumPy
    division warning.
  - Verified all 218 collected tests (212 passed, six expected skips) using a
    parallel run with HDF5 file locking disabled for the test process. Current
    branch-aware coverage is 55.95% statements, 38.18% branches, and 51.56%
    combined, above the 45% floor. Ruff, strict
    MkDocs, documentation-link validation, diff whitespace, and generated
    AI-transparency checks pass. The new docs and raw reports were also
    inspected in a browser; the only console error was the temporary local
    server's absent favicon.
- Blockers: None for the implemented framework.
- Deferred diagnostics:
  - Ancillary-aware illumination/geometry residual attribution and a genuine
    alternate-application-chunk rerun remain `NOT EVALUATED`; the canonical
    stage has no topo-only artifact or independent application-chunk control.
  - Exact SRF coverage remains `NOT EVALUATED` until convolved artifacts persist
    the response weights used for each output band.
  - Translation-edge held-out residuals, blocked validation, path/cycle
    consistency, and direct Landsat NBAR comparison require paired observations
    and model artifacts outside a canonical NEON-only processing run.
  - `_qa_metrics.parquet` remains a pre-existing documented producer gap for
    the legacy dashboard and should be handled as a separate output-contract
    task.
- Next recommended task:
  - Run a pinned multi-site, multi-date validation campaign to tune the
    provisional support/extreme/seam thresholds and decide whether valid
    support should be stratified by acquisition footprint or land-only pixels.

### P55. Align Vignette Notebooks With Active Research Notebooks

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Make the runnable vignette notebooks feel familiar to users of the
  active root-level `Raster_processing.ipynb` and `Drone_processing.ipynb`
  notebooks by following their orchestration, output-checking, and narrative
  patterns more closely.
- Scope:
  - Treat the two root notebooks as the style and workflow reference.
  - Preserve existing public pipeline functions, scientific behavior, output
    contracts, dry-run safeguards, and the nine-notebook learning sequence.
  - Change notebook examples and documentation only; do not modify pipeline
    implementation.
- Plan:
  - Compare the root notebooks with every vignette notebook at the cell,
    function-call, configuration, restart, and output-diagnostic levels.
  - Reuse the root notebooks' established orchestration and inspection calls
    where they are appropriate for a focused vignette.
  - Normalize the vignette narrative around setup, editable configuration,
    execution, restart-safe output checks, and interpretation.
  - Add notebook contract coverage and verify clean execution in guarded mode,
    documentation links, and strict site rendering.
- Outcome:
  - Used `Raster_processing.ipynb` and `Drone_processing.ipynb` as direct
    workflow references without modifying either active research notebook.
  - Reworked all nine clean vignette notebooks into a consistent numbered
    sequence: setup or context, editable configuration, run/resume, concrete
    output inspection, and interpretation or next steps.
  - Kept `go_forth_and_multiply` and `run_drone_pipeline` as the public
    orchestrators in the full NEON and drone vignettes, matching the root
    notebooks' lower-case configuration and function-call style.
  - Carried the root notebooks' practical diagnostics into the focused
    vignettes: processed/failed/merged/QA summaries, `pprint`, DuckDB Parquet
    previews, pandas merged-table previews, file inventories, and reusable ENVI
    band/RGB plotting helpers.
  - Retained low-level `stage_*` calls only where a notebook intentionally runs
    one part of the pipeline, and documented how each stage relates to the
    public orchestrator.
  - Removed machine-specific transfer/install commands and saved outputs from
    the reusable versions; every processing cell remains guarded by
    `RUN = False` and no pipeline implementation or scientific behavior
    changed.
  - Updated the notebook catalog and directory README to explain the
    relationship between active research notebooks and portable vignettes.
  - Added contract tests proving that the vignettes continue to mirror the
    root notebooks' orchestrators and diagnostic patterns.
- Verification:
  - All nine notebook JSON/schema, clean-output, compile, and guarded-execution
    contracts passed, including the new root-notebook alignment assertions.
  - Rendered temporary HTML exports of the full NEON and drone notebooks and
    visually verified their headings, cell sequence, code, and explanatory
    text in the browser without executing processing cells.
  - Strict MkDocs build, documentation-link validation, Ruff, AI-transparency
    artifact verification, and repository whitespace checks passed.
- Blockers:
  - None.
- Next recommended task:
  - Have a regular user of the two active root notebooks review the revised
    vignettes and identify any additional exploratory checks worth promoting
    into the portable teaching sequence.

### P54. Route Notebook Links To The Repository Viewer

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Ensure every website notebook link opens the real tracked `.ipynb` in
  the GitHub repository viewer instead of navigating to a static GitHub Pages
  asset that cannot render as a notebook.
- Scope:
  - Keep all nine notebook files, cells, kernels, code, and dry-run safeguards
    unchanged.
  - Update link destinations and explanatory copy only.
- Plan:
  - Inventory every documentation link to a notebook and replace relative
    GitHub Pages asset links with stable GitHub `blob/main` notebook URLs.
  - Clearly state that notebooks can be viewed on GitHub and cloned/downloaded
    for local execution, but are not live browser runtimes.
  - Add link-contract coverage and verify strict docs, links, notebook schema,
    and the rendered GitHub destination.
- Outcome:
  - Kept all nine vignette notebooks as actual tracked `.ipynb` files under
    `docs/vignettes/notebooks/`; no notebook cells, outputs, kernels, or
    scientific code changed.
  - Replaced every website-relative notebook asset link with a GitHub
    `blob/main` link to the corresponding repository file, including the
    module vignettes, notebook catalog, resume guide, and custom-correction
    reference.
  - Clarified that GitHub is the web viewer and that cloning or downloading is
    required to execute or modify a notebook.
  - Added source and browser contracts that require the exact nine notebooks,
    prohibit documentation links back to GitHub Pages notebook assets, and
    verify the rendered catalog exposes nine GitHub repository links.
- Verification:
  - Notebook/example contracts passed.
  - Strict MkDocs build and documentation-link validation passed.
  - Playwright site smoke test passed against the built documentation,
    including the exact `02_correct_neon.ipynb` GitHub destination.
  - Ruff, AI-transparency artifact verification, and repository whitespace
    checks passed.
- Blockers:
  - None.
- Next recommended task:
  - Deploy the documentation changes, then confirm the public notebook catalog
    links to GitHub after the Pages build refreshes.

### P53. Homepage Scientific Visual Story

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Transform the supplied three-panel scientific concept figure into a
  readable, engaging homepage sequence that matches the SpectralBridge visual
  system without embedding one dense poster.
- Scope:
  - Use the supplied figure as the scientific and compositional reference.
  - Derive separate text-free visual assets for sensors, processing, and
    translation; keep scientific labels and explanations as accessible HTML.
  - Preserve the established Drone -> NEON -> Landsat framing, pipeline
    behavior, scientific values, routes, and existing calls to action.
- Plan:
  - Preserve the supplied technical figure without generative simplification;
    do not use the rejected abstract illustration drafts.
  - Present the original figure as three separately enlarged, editorial
    homepage panels so its existing fonts, plots, arrows, and terminology are
    readable while retaining exact scientific content.
  - Integrate the panels with responsive CSS, accessible descriptions, and
    links to the relevant vignettes.
  - Verify asset paths, strict docs, links, browser console, desktop/mobile
    layout, and homepage regression checks.
- Outcome:
  - Preserved the user's supplied 1536 x 1024 technical figure byte-for-byte in
    `docs/images/homepage/spectralbridge-technical-overview.png`; rejected
    abstract image-generation drafts were not added to the repository or used
    by the site.
  - Added an editorial homepage sequence that crops the original figure into
    three separately enlarged views for observing systems, the processing
    chain, and the sensor translation network.
  - Kept every original plot, label, wavelength range, arrow, and scientific
    relationship intact while adding large accessible HTML headings, concise
    interpretation, related-vignette links, figure descriptions, and a
    full-resolution source link.
  - Added a horizontally inspectable mobile viewport so the technical figure
    stays legible instead of being reduced to the width of a phone.
  - Recreated the supplied reproducibility-principles strip as responsive HTML
    so its typography remains readable at every viewport.
  - Made no changes to pipeline code, algorithms, scientific values, routes, or
    runtime outputs.
- Verification:
  - Confirmed the repository asset and supplied source have identical SHA-256
    hashes.
  - Strict MkDocs build and documentation link validation passed.
  - Expanded Playwright documentation test passed, including three panels,
    source links, minimum desktop figure width, mobile internal scrolling,
    page overflow, asset failures, browser errors, and console errors.
  - In-app browser review confirmed the original technical typography is
    readable at desktop width and the page has no horizontal overflow.
  - Ruff and repository whitespace checks passed.
- Blockers:
  - None.
- Next recommended task:
  - Ask the figure author to verify the homepage captions against the intended
    calibration-network interpretation before deploying the site.

### P52. Repair FAQ And Systemic Markdown-In-HTML Rendering

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Repair the FAQ and prevent the same raw-HTML/code-block rendering
  failure across documentation pages using `markdown="1"` containers.
- Scope:
  - Keep page content, navigation routes, pipeline instructions, and runtime
    behavior unchanged.
  - Normalize only the indentation that controls Markdown parsing inside the
    existing HTML layout components.
- Plan:
  - Confirm the FAQ failure in the published site and inventory pages sharing
    the same markup pattern.
  - Normalize affected page markup and extend browser checks to detect raw HTML
    leakage on every repaired route.
  - Verify strict docs, links, desktop/mobile layout, and representative page
    content before completion.
- Outcome:
  - Confirmed the published FAQ rendered its intended hero and cards as a raw
    HTML code block, matching the cloud/HPC tutorial defect.
  - Audited all documentation sources using `markdown="1"` containers and
    normalized Markdown-sensitive indentation on 15 affected routes spanning
    API, concepts, FAQ, pipeline, quickstart, reference, troubleshooting,
    cloud/HPC, CLI, and Parquet pages.
  - Removed the redundant plain Markdown page headings that became visible once
    the styled hero headings rendered correctly; every repaired page now has
    exactly one semantic `<h1>`.
  - Expanded the Playwright smoke test to visit every affected route and reject
    missing hero markup or leaked raw HTML, with dedicated FAQ and cloud/HPC
    card and mobile-overflow checks.
  - Preserved all prose, commands, links, routes, scientific values, pipeline
    code, and runtime behavior.
- Verification:
  - Strict MkDocs build passed.
  - Expanded Playwright documentation test passed across all 15 routes at
    desktop width and the FAQ/cloud pages at 390-pixel mobile width.
  - In-app browser inspection confirmed every repaired route has one hero, one
    `<h1>`, no raw-markup leakage, and no desktop horizontal overflow.
  - Ruff, documentation link validation, and repository whitespace checks
    passed.
- Blockers:
  - None.
- Next recommended task:
  - Deploy the documentation branch and smoke-test the public GitHub Pages URLs
    after the workflow completes.

### P51. Repair Cloud And HPC Tutorial Rendering

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Restore structured rendering on the published cloud/HPC tutorial,
  which currently displays its HTML layout as literal code and text.
- Plan:
  - Compare the published page with its Markdown source and local rendering.
  - Repair the malformed HTML structure without changing tutorial meaning or
    pipeline instructions.
  - Add a regression check for raw-HTML leakage and verify the page visually at
    desktop and mobile widths, then run strict docs and link checks.
- Outcome:
  - Confirmed in the published site that indented content inside
    `markdown="1"` containers was being parsed as code, exposing HTML tags and
    collapsing the intended card layout.
  - Normalized the tutorial's Markdown-in-HTML boundaries so headings, cards,
    lists, links, and both Bash examples render as their intended elements.
  - Added a browser regression check for the hero cards, raw-HTML leakage, and
    mobile horizontal overflow.
  - Made no changes to pipeline instructions, runtime code, APIs, or outputs.
- Verification:
  - Strict MkDocs build passed.
  - Documentation link validation and repository whitespace checks passed.
  - Focused Playwright documentation test passed at desktop and 390-pixel
    mobile viewports.
  - In-app browser inspection confirmed three hero cards, two rendered code
    blocks, no raw-markup leakage, and no desktop horizontal overflow.
- Blockers:
  - None.
- Next recommended task:
  - Audit other pages using indented `markdown="1"` containers for the same
    raw-markup rendering defect.

### P50. Clarify NEON-Mediated Drone-To-Landsat Translation

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Correct the repository's high-level scientific framing so users
  understand that NEON is the airborne intermediary translating between drone
  observations and Landsat-compatible reflectance.
- Scope:
  - Update prominent onboarding and conceptual language.
  - Preserve existing pipeline behavior, APIs, routes, filenames, and
    historical tutorial filenames.
- Plan:
  - Replace direct drone-to-Landsat marketing shorthand with an explicit
    Drone -> NEON -> Landsat relationship.
  - Add a concise explanation of what “translated by NEON” means scientifically.
  - Run documentation links and a strict site build.
- Outcome:
  - Reframed the homepage, README, and start guide around the explicit
    **Drone -> NEON -> Landsat** scientific relationship.
  - Identified NEON airborne hyperspectral observations as the translating
    reference rather than implying a direct drone-to-Landsat conversion.
  - Clarified on the concepts page, drone vignette, and retained MicaSense
    tutorial that the drone and NEON entry points remain separate and that the
    drone workflow does not directly convolve its inputs into Landsat bands.
  - Preserved all pipeline code, APIs, routes, filenames, scientific values,
    and restart behavior.
- Verification:
  - Strict MkDocs build passed.
  - Documentation link validation passed.
  - AI transparency artifacts regenerated and passed their consistency check.
  - Repository diff whitespace check passed.
- Blockers:
  - None.
- Next recommended task:
  - Have a domain scientist confirm that “translating reference” matches the
    intended description of NEON's role in the project methodology.

### P49. New-User Repository Map, Runnable Examples, And Notebook Vignettes

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Make the repository understandable and runnable for scientists across
  local, notebook, container, cloud, and HPC environments without changing the
  working pipeline or its on-disk contracts.
- Scope:
  - Keep all pipeline modules, stage order, scientific assumptions, filenames,
    and restart behavior unchanged.
  - Add a concise start-here map and clearly label runtime code, user examples,
    maintainer tools, validation evidence, legacy material, and data assets.
  - Catalog every active JSON file by authority, consumer, units, edit policy,
    and validation method rather than adding unrecognized metadata to runtime
    JSON schemas.
  - Add documented, container-friendly Python entry scripts and organized
    Jupyter notebooks for the full NEON workflow, local-HDF5/resume workflows,
    individual stages, drone processing, QA, polygon extraction, and a custom
    correction hook between canonical stages.
  - Link notebooks to the existing one-vignette-per-module learning structure.
- Verification plan:
  - Validate every notebook with `nbformat`, compile all notebook code cells,
    and run configuration-only modes for new scripts.
  - Run strict MkDocs, link checks, Ruff, focused docs tests, naming/path tests,
    and existing pipeline regression tests relevant to imported entry points.
- Outcome:
  - Added `START_HERE.md`, a website repository map, and prominent README link
    so new users can choose a full run, local HDF5 run, notebook, drone run,
    validation path, or extension path without traversing the whole repository.
  - Added two self-checking, container-friendly Python runners with
    self-documenting JSON configurations under `examples/`.
  - Added a JSON catalog that distinguishes authoritative packaged parameters,
    example copies, run-generated evidence, validation plans, generated results,
    units, consumers, edit policy, and validation methods.
  - Added a script catalog and labeled three hard-coded root utilities as
    site-specific or historical rather than supported entry points.
  - Added nine clean, ordered notebook vignettes matching the full workflow and
    module pages, including an isolated custom-correction hook after topo/BRDF
    and before convolution.
  - Added notebook links to every module vignette and a `notebooks` optional
    dependency for a reproducible JupyterLab environment.
  - Made no changes to pipeline stage order, algorithms, scientific parameter
    values, filename contracts, or restart behavior.
- Verification:
  - `.venv/bin/python -m pytest -q tests/test_example_entrypoints.py tests/test_paths.py` — 4 passed.
  - `.venv/bin/python -m pytest -q tests/test_polygon_pipeline.py` — 4 passed.
  - Both example scripts pass `--check` without network or imagery access.
  - Official `nbformat` schema validation passes for all nine notebooks; they
    have stable cell IDs, clean kernels/no outputs, compile, and execute their
    `RUN = False` cells with current imports.
  - Strict MkDocs build, documentation link check, and docs Playwright smoke
    test pass; browser review confirmed all nine notebook downloads and the JSON
    and custom-correction pages are visible with no console errors.
  - Ruff and Python compile checks pass for new examples/tests and relabeled
    root utilities.
  - `uv build --out-dir /tmp/spectralbridge-organized-dist` produced a wheel
    and source distribution successfully.
- Blockers:
  - None.
- Next recommended task:
  - Ask one new package user to attempt the `START_HERE.md` check-mode flow and
    one domain scientist to review the custom-correction validation contract.

### P48. Drone Merged-Preview Parquet Fallback Regression

- Priority: User-directed CI failure
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Restore the drone QA merged-Parquet preview behavior when the safe
  reader reaches its pandas fallback without a requested column projection.
- Plan:
  - Reproduce the two focused failures and trace the safe Parquet fallback.
  - Make the pandas call omit the optional `columns` keyword when it is unused.
  - Rerun the focused preview tests, safe-Parquet tests, and full drone pipeline
    test module; run Ruff on the touched files.
- Outcome:
  - Updated `_safe_read_parquet` so its pandas fallback calls
    `pandas.read_parquet(path)` when no column projection was requested, while
    preserving the projected call when columns are supplied.
  - Restored merged-preview row counts, non-NoData row selection, and rightmost
    spectral-column display without changing DuckDB or PyArrow behavior.
- Verification:
  - `.venv/bin/python -m pytest -q tests/test_drone_pipeline.py` — 53 passed.
  - `.venv/bin/python -m pytest -q tests/test_qa_safe_parquet.py` — 1 passed.
  - `uvx ruff check src/spectralbridge/qa_plots.py tests/test_drone_pipeline.py tests/test_qa_safe_parquet.py`
  - `git diff --check`
- Blockers:
  - None.
- Next recommended task:
  - Rerun the repository CI workflow to confirm the Python 3.11 runner matches
    the focused local result.

### P47. Editorial SpectralBridge Website Redesign

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Redesign the MkDocs site to feel like an editorial, science-focused
  creative studio while preserving SpectralBridge's learning, validation, and
  technical-reference information architecture.
- Reference direction:
  - Retain the strong hierarchy, editorial type, generous whitespace, and
    narrative structure inspired by science media sites.
  - Restore the original SpectralBridge logo and derive the palette from its
    navy, sky-blue, teal, green, and spectral yellow colors instead of using
    the reference site's black/yellow identity.
  - Write and design for scientists translating hyperspectral observations
    from drone and airborne sensors into Landsat-compatible reflectance.
  - Do not copy proprietary artwork, text, logos, or page layouts. Keep the
    result recognizably SpectralBridge and accessible as technical
    documentation.
- Plan:
  - Inspect the reference site's visual system and the current MkDocs theme,
    homepage markup, logo assets, and CSS overrides.
  - Establish a logo-derived SpectralBridge color, typography, spacing,
    navigation, card, table, code, and footer system with responsive behavior.
  - Recompose the homepage into an editorial science story with clear routes
    into Learn, Validation, and Technical reference.
  - Apply the design system to content pages without reducing documentation
    readability or changing scientific content.
  - Render and inspect desktop/mobile pages, run accessibility-oriented browser
    checks, and verify strict docs, links, and documentation smoke tests.
- Outcome:
  - Restored the original panoramic SpectralBridge logo on the homepage and
    the original compact spectral bridge mark in the site header.
  - Kept the editorial information hierarchy while replacing the reference
    site's black/yellow identity with a logo-derived navy, sky-blue, teal,
    green, lime, and restrained gold palette.
  - Reframed the homepage for scientists moving hyperspectral reflectance from
    drone and airborne observations into Landsat-compatible products.
  - Propagated the scientific palette through navigation, content heroes,
    cards, tables, admonitions, workflow sections, buttons, and the footer.
  - Confirmed desktop and phone layouts have no page-level horizontal overflow;
    wide validation tables remain independently scrollable on phones.
- Verification:
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/mkdocs build --strict --site-dir /tmp/spectralbridge-site-impact`
  - `python3 scripts/check_docs_links.py`
  - `SPECTRALBRIDGE_DOCS_SITE=http://127.0.0.1:8765 .venv/bin/python -m pytest -q tests/test_docs_playwright.py`
  - `uvx ruff check src tests scripts/generate_ai_transparency.py scripts/generate_validation_docs.py scripts/run_validation_campaign.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python scripts/generate_ai_transparency.py --check`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python scripts/generate_validation_docs.py --check`
  - In-app browser review of the homepage and representative learning,
    validation, and reference pages at 1280×900 and 390×844.
- Blockers:
  - None.
- Next recommended task:
  - Ask a small group of drone and Landsat scientists to perform a short
    findability review of the Learn, Validation, and Technical reference paths.

### P46. Pipeline Validation Matrix And Published Diagnostics

- Priority: User-directed
- Status: In progress
- Owner: Codex
- Started: 2026-08-14
- Goal: Add reproducible validation suites that exercise every user-facing
  pipeline module across varied inputs, record quantitative diagnostics, and
  publish one results page per module in a dedicated website section.
- Plan:
  - Inventory current stage functions, fixtures, tests, and existing QA metrics
    to define explicit validation contracts without changing scientific
    assumptions.
  - Implement a deterministic validation manifest and result schema that record
    input variation, expected behavior, observed diagnostics, status, runtime,
    provenance, and skip reasons.
  - Add an offline validation runner for reliable CI-scale variation testing and
    a separately marked live NEON campaign for opt-in sampling across sites and
    flight lines without making normal tests download hundreds of large files.
  - Generate a validation website index and one page per module from the
    recorded results, including variation lists, pass/fail summaries, and
    diagnostics suitable for improving QA plots.
  - Add contract tests for the runner and generated documentation, then verify
    the smallest relevant suites, documentation build, and links.
- Scope decision:
  - Treat “100 iterations” as a campaign target, not a unit-test default. Live
    download and full-scene processing require network, storage, compute, and a
    pinned NEON product inventory; those runs will be explicit and resumable.
- Progress:
  - Added a versioned validation evidence schema with atomic JSON output,
    explicit checks, diagnostics, runtimes, errors, skip reasons, Git revision,
    and dirty-worktree provenance.
  - Added a deterministic offline runner that can scale to any requested
    iteration count and invokes actual functions for download reuse, synthetic
    HDF5-to-ENVI conversion, topographic correction, BRDF correction, sensor
    convolution, Parquet extraction, CSV conversion, chunked saving, restart
    integrity, and QA rendering.
  - Recorded an initial five-variation-per-module campaign: 40 passed, 0 failed,
    and 0 skipped. The evidence is explicitly labeled as synthetic or
    already-present-input software validation, not external scientific
    validation.
  - Added a top-level Validation website section with an overview and eight
    generated module pages showing every input variation, quantitative
    diagnostics, explicit checks, pass/fail state, QA implications, and
    reproduction commands.
  - Added a live 100-flightline campaign specification that requires exact
    flightline inventory, checksums, dates, and approved network/storage/compute
    resources before execution.
  - Added CI freshness checks, validation framework tests, and rendered-site
    smoke coverage. No scientific QA thresholds were changed from synthetic
    evidence alone.
  - Used the campaign to identify and fix a concrete QA-rendering issue: PDF
    status panels now use font-safe `OK`/`WARN`/`FAIL` labels instead of a
    missing cross-mark glyph, with a regression assertion for that warning.
- Verification:
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python scripts/run_validation_campaign.py --iterations-per-module 5` (40 passed)
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python -m pytest -q tests/test_validation_campaign.py` (3 passed)
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python -m pytest -q tests/test_qa/test_qa_metrics_smoke.py` (3 passed)
  - `.venv/bin/python scripts/generate_validation_docs.py --check`
  - `SPECTRALBRIDGE_DOCS_SITE=http://127.0.0.1:8765 .venv/bin/python -m pytest -q tests/test_docs_playwright.py` (1 passed)
  - `.venv/bin/mkdocs build --strict --site-dir /tmp/spectralbridge-site-validation`
  - `python3 scripts/check_docs_links.py`
  - `uvx ruff check src tests scripts/generate_ai_transparency.py scripts/generate_validation_docs.py scripts/run_validation_campaign.py`
  - `python3 -m compileall -q src tests scripts` and `git diff --check`
  - In-app browser review covered desktop and mobile validation layouts, dense
    table containment, navigation, and console output; no browser errors were
    found.
- Blockers:
  - The repository does not currently contain 100 representative NEON HDF5
    fixtures, and this task has not authorized the bandwidth/storage cost of a
    100-flightline live campaign.
- Next recommended task:
  - Build and pin the 100-flightline NEON inventory, estimate download and
    output storage, choose a durable campaign workspace, and approve the live
    resource budget. Then execute the campaign restart-safely and use its
    distributions to review QA panels and thresholds with scientific oversight.

### P45. Simplify Website Into Educational And Technical Paths

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Make the documentation site less overwhelming by separating
  task-oriented educational vignettes from technical reference material, with
  one canonical vignette per pipeline module plus full-run and restart/resume
  workflows.
- Plan:
  - Inventory existing docs and map each page to an educational vignette,
    technical reference, troubleshooting, or maintainer-only role.
  - Consolidate the visible MkDocs navigation into two primary learning paths
    while preserving useful existing pages and stable file locations.
  - Add a vignette index, one canonical vignette for each user-facing pipeline
    module, a full-pipeline vignette, and a “Carry On My Wayward Son” restart
    vignette for resuming partially completed file-based runs.
  - Cross-link the educational pages to deeper technical descriptions without
    duplicating scientific assumptions.
  - Verify links, strict MkDocs rendering, navigation clarity, and relevant
    documentation tests; then record completion and remaining gaps here.
- Completion notes:
  - Reduced the public site to four top-level destinations: Home, Learn,
    Technical reference, and Project. The homepage now presents the educational
    and technical paths directly instead of exposing the full documentation
    inventory at once.
  - Added a canonical Learn index, a full-pipeline vignette, a “Carry On My
    Wayward Son” restart vignette, and one vignette for each of seven
    user-facing modules: NEON acquisition, correction, sensor harmonization,
    analysis tables, QA, drone processing, and polygon extraction.
  - Added a technical-reference landing page that groups stage/file contracts,
    interfaces, schemas, algorithms, extension points, and architecture.
  - Preserved the older tutorial URLs for incoming links but removed the
    overlapping pages from navigation and search so learners see one canonical
    path per module.
  - Documented the new information-architecture and vignette conventions in the
    documentation style guide and updated the rendered-site smoke contract.
- Verification:
  - `.venv/bin/mkdocs build --strict --site-dir /tmp/spectralbridge-site-webcleanup`
  - `python3 scripts/check_docs_links.py`
  - `SPECTRALBRIDGE_DOCS_SITE=http://127.0.0.1:8765 .venv/bin/python -m pytest -q tests/test_docs_playwright.py` (1 passed)
  - `uvx ruff check tests/test_docs_playwright.py scripts/generate_ai_transparency.py`
  - `.venv/bin/python scripts/generate_ai_transparency.py --check`
  - `python3 -m compileall -q tests scripts` and `git diff --check`
  - In-app browser review covered the homepage, Learn and Technical reference
    navigation, the restart vignette, mobile layout, search results, and browser
    console output; no rendering or console errors were found.
- Blockers:
  - None for this request. MkDocs still reports intentionally unlisted legacy
    and maintainer pages; they remain available for stable links and future
    archival decisions.
- Next recommended task:
  - Have a new user follow the full-pipeline and restart vignettes against a
    small fixture, then refine any steps whose required inputs or expected
    outputs are not obvious without prior SpectralBridge knowledge.

### P44. Publication Readiness, Test Coverage, And AI Transparency Audit

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-08-14
- Goal: Audit publication readiness and test coverage, then add a reproducible
  AI-transparency report generated from the verbatim prompt log with summary
  figures, narrative statistics, and explicit model/provenance limitations.
- Plan:
  - Inventory publication, citation, governance, packaging, release, and
    reproducibility artifacts and record evidence-backed readiness findings.
  - Run the available test suite, coverage measurement, lint, packaging, and
    documentation checks, separating verified results from environment gaps.
  - Define a deterministic prompt-log parser and transparent classification
    rules that do not infer unavailable model metadata.
  - Generate version-controlled text and figure outputs and add automation to
    detect stale AI-transparency artifacts.
  - Add regression tests and documentation for the generator, then rerun the
    smallest relevant checks and the broader verification available locally.
- Completion notes:
  - Added an evidence-backed publication-readiness and test-coverage audit under
    `docs/dev/`, and updated the living publication checklist with verified
    gates and remaining blockers.
  - Added a standard-library prompt-log analyzer that generates a public
    Markdown statement, machine-readable JSON, and four accessible SVG figures
    covering prompt timing, topics, intents, lengths, and recorded AI identity.
  - Added prospective AI system/model fields to the prompt-log contract and
    explicitly preserves unknown historical model identities as `Not recorded`.
  - Added regression tests and a CI staleness check for all generated
    transparency artifacts.
  - Added branch-aware coverage collection and retained JSON/XML CI artifacts,
    with a conservative 45% combined regression floor.
  - Made the CI Ruff baseline explicit (`E4`, `E7`, `E9`, and `F`) and removed
    the one unused import that prevented that baseline from passing.
  - Aligned test extras with the existing pytest `<9` contributor constraint.
- Verification:
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python -m pytest -q tests/test_ai_transparency.py` (3 passed)
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/python -m pytest -q tests/test_duckdb_merge.py` (6 passed)
  - `.venv/bin/python scripts/generate_ai_transparency.py --check`
  - `python3 scripts/check_docs_links.py`
  - `python3 -m compileall -q src tests scripts`
  - `uvx ruff check src tests scripts/generate_ai_transparency.py`
  - `uv run --extra docs mkdocs build --strict --site-dir /tmp/spectralbridge-site-audit`
  - Full unit-mode coverage run: 186 passed, 7 skipped, 2 failed; 49.66%
    statements, 33.43% branches, and 45.56% combined coverage.
  - `uv build` produced the 2.2.0 sdist and wheel; both passed `twine check`.
  - A clean Python 3.12 wheel install imported version 2.2.0, included the
    brightness coefficient JSON, and ran primary CLI help commands.
- Blockers:
  - The publication release remains blocked by two drone-preview test failures,
    metadata/version and DOI inconsistencies, placeholder authorship, and the
    outstanding GPL/third-party provenance review. See the dated audit for the
    complete evidence and recommendations.
  - The strict docs build reports 25 Markdown pages outside MkDocs
    navigation; maintainers should confirm that each exclusion is intentional.
- Next recommended task:
  - Repair and confirm the two drone-preview test contracts in Python 3.10/3.11
    CI, then add a release metadata consistency check before raising coverage in
    the lowest-tested scientific modules.

### P43. CI Regression Stabilization After Drone/Docs Updates

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-11
- Goal: Fix the full-test CI regressions reported in the attached pytest log
  without changing scientific workflow behavior.
- Plan:
  - Identify shared causes behind the reported failures before making broad
    edits.
  - Restore testable module boundaries where monkeypatches should intercept
    pipeline calls.
  - Add or adjust focused regression coverage only where needed.
  - Run targeted tests for each fixed failure cluster, then broader test
    modules when feasible.
- Completion notes:
  - Fixed `tests/test_cross_sensor_cal_shim.py` so fresh namespace import tests
    restore prior `spectralbridge` and `cross_sensor_cal` modules after each
    check. This prevents later tests from holding stale direct function imports
    while monkeypatch modifies a different live module instance.
  - Fixed `tests/conftest.py` so the fake PyArrow shim is only installed when
    real `pyarrow` cannot be imported, instead of shadowing an installed
    PyArrow package before pandas ArrowDtype tests run.
  - No scientific workflow code was changed for this stabilization pass.
- Verification:
  - `python3 -m py_compile tests/test_cross_sensor_cal_shim.py tests/conftest.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_cross_sensor_cal_shim.py tests/test_drone_pipeline.py::test_run_drone_pipeline_skips_polygons_cleanly tests/test_drone_pipeline.py::test_run_drone_pipeline_accepts_tiff_sources tests/test_drone_pipeline.py::test_apply_drone_corrections_uses_full_scene_chunk tests/test_stage_export.py::test_stage_export_envi_targets_raw_names tests/test_polygons.py::test_extract_polygon_parquet_from_envi_stabilizes_null_only_metadata_chunks`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_cross_sensor_cal_shim.py tests/test_drone_pipeline.py tests/test_logging_config.py tests/test_parquet_export.py tests/test_pipeline_convolution.py tests/test_pipeline_ray_engines.py tests/test_polygons.py tests/test_stage_export.py --disable-warnings`
    reached 100% with no assertion failures in local output.
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q --disable-warnings`
    reached 100% with no assertion failures in local output.
- Blockers:
  - The local full-suite process reports a signal-style pytest exit value after
    printing 100% completion (`PYTEST_EXIT:143` when explicitly echoed), so CI
    should be treated as the authoritative final full-suite process-exit check.
    The attached assertion failures are no longer reproduced after the test
    isolation fixes.
- Next recommended task:
  - Push the test-isolation fixes and rerun CI; if CI still reports a nonzero
    exit after all assertions pass, investigate Ray/process shutdown separately.

### P42. Drone Empty Input Discovery Status

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Make drone pipeline runs with zero discovered H5/TIFF inputs explicit
  and actionable in logs and QA metadata.
- Plan:
  - Preserve the existing non-raising empty-run behavior for compatibility.
  - Add explicit QA metadata describing the searched path, whether it exists,
    whether it is a file or directory, and the supported input extensions.
  - Emit an actionable warning when no drone inputs are discovered.
  - Add a regression test for empty input discovery status.
- Completion notes:
  - Added explicit empty-discovery QA metadata to `run_drone_pipeline()`,
    including input path, resolved path, existence, path type, supported input
    extensions, `input_discovery_status`, and `skip_reason`.
  - Added a visible `[drone] No supported drone inputs discovered...` message
    when a run finds no `.h5`, `.tif`, or `.tiff` flight inputs.
  - Preserved the existing non-raising empty-run behavior for restart-safe
    compatibility.
  - Added regression coverage for empty input discovery status and written QA
    JSON metadata.
- Verification:
  - `python3 -m py_compile src/spectralbridge/pipelines/drone.py tests/test_drone_pipeline.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py::test_run_drone_pipeline_reports_empty_input_discovery`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py`
- Blockers:
  - Ruff is not installed in the local `.venv`, so `ruff check` could not be
    run here.
- Next recommended task:
  - In the notebook, inspect the current working directory and the requested
    input folder with `Path.cwd()` and `list(Path("drone_inputs").rglob("*"))`
    to confirm the TIFF/H5 files are actually under the path passed to
    `run_drone_pipeline()`.

### P41. Remove Remote Docs CDN Assets From Browser Smoke Path

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Fix the docs Playwright smoke test failure caused by browser console
  errors from remote GLightbox CDN assets returning HTTP 403 during local site
  testing.
- Plan:
  - Remove remote GLightbox CSS/JS references from `mkdocs.yml` so the built
    docs site uses local assets only during browser smoke tests.
  - Preserve the local no-op GLightbox initializer, which safely exits when the
    optional library is absent.
  - Rebuild or otherwise verify docs configuration and rerun the focused docs
    smoke test when local tooling is available.
- Completion notes:
  - Removed the external jsDelivr GLightbox CSS and JS entries from
    `mkdocs.yml`.
  - Kept the local `docs/js/glightbox-init.js` no-op guard so docs pages remain
    safe if GLightbox is reintroduced locally later.
  - Confirmed no remaining docs or MkDocs configuration references to the
    remote GLightbox CDN assets.
- Verification:
  - `python3 scripts/check_docs_links.py`
  - `rg -n "cdn\\.jsdelivr|glightbox/dist" docs mkdocs.yml`
  - `.venv/bin/pytest -q tests/test_docs_playwright.py` skipped locally because
    `SPECTRALBRIDGE_DOCS_SITE` was not set.
- Blockers:
  - The local environment does not have `mkdocs` installed, so `mkdocs build
    --strict` and the served-site Playwright check could not be run here.
- Next recommended task:
  - Let CI rebuild the docs site from `mkdocs.yml` and rerun the browser smoke
    test; the two prior 403 console errors should be gone because the remote
    assets are no longer requested.

### P40. Bundle Drone Field Manifest

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Track the drone field manifest in the repository and reference the
  bundled copy from the drone pipeline.
- Plan:
  - Add the provided manifest CSV as package data under
    `src/spectralbridge/data`.
  - Include CSV package data in `pyproject.toml`.
  - Update the drone manifest resolver so omitted `drone_manifest_path` and
    bare manifest filenames can resolve to the bundled package-data copy.
  - Add tests proving the bundled default is used without requiring a notebook
    local CSV.
- Completion notes:
  - Added the provided field manifest as
    `src/spectralbridge/data/drone_field_manifest.csv`.
  - Updated package metadata so CSV files under `spectralbridge.data` are
    included as package data.
  - Updated `run_drone_pipeline()` so `drone_manifest_path=None` resolves to the
    bundled manifest by default.
  - Updated manifest resolution so the original long CSV filename also resolves
    to the bundled package-data copy when no local file is present.
  - Updated the MicaSense/drone tutorial to document the bundled default and
    custom-manifest override behavior.
- Verification:
  - `python3 -m py_compile src/spectralbridge/pipelines/drone.py tests/test_drone_pipeline.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py::test_run_drone_pipeline_uses_bundled_manifest_by_default tests/test_drone_pipeline.py::test_run_drone_pipeline_resolves_original_manifest_filename_to_bundle tests/test_drone_pipeline.py::test_run_drone_pipeline_resolves_manifest_relative_to_input_dir tests/test_drone_pipeline.py::test_run_drone_pipeline_resolves_manifest_relative_to_relative_input_folder`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py`
  - `python3 scripts/check_docs_links.py`
- Next recommended task:
  - Run packaging/build checks in CI to confirm `drone_field_manifest.csv` is
    present in built wheels and source distributions.

### P39. AOP QA PNG pHash Baseline Refresh

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Refresh the optional imagehash regression baseline for the intentionally
  redesigned AOP QA PNG quicklook.
- Plan:
  - Generate the QA PNG from the existing test fixture.
  - Compute the new perceptual hash for the 2x3 AOP QA panel layout.
  - Update `tests/test_qa/test_qa_png_phash.py` and rerun `pytest -q
    tests/test_qa`.
- Completion notes:
  - Recomputed the pHash baseline from the deterministic QA fixture and the
    redesigned 2x3 AOP QA PNG layout.
  - Updated `tests/test_qa/test_qa_png_phash.py` from the old 2x2-panel hash to
    `be3e91c3c1e5c3db`.
- Verification:
  - `python3 -m py_compile tests/test_qa/test_qa_png_phash.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_qa`
    passed locally with the pHash test skipped because `imagehash` is not
    installed in the local `.venv`.
- Next recommended task:
  - Let CI run the optional `imagehash` pHash check against the refreshed
    baseline.

### P38. Drone Manifest Relative Input Folder Fallback

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Fix the drone manifest resolver so a relative `input_h5_dir` such as
  `drone_inputs` is checked for a relative manifest CSV even if the input
  directory has not resolved as an existing directory yet.
- Plan:
  - Add current-working-directory-relative input folder candidates to
    `_resolve_drone_manifest_path()`.
  - Preserve the clearer missing-file error with checked paths.
  - Add focused regression coverage for resolving
    `input_h5_dir="drone_inputs"` plus `drone_manifest_path="manifest.csv"`.
- Completion notes:
  - Updated `_resolve_drone_manifest_path()` to check both the raw relative
    `input_h5_dir` and the current-working-directory-resolved input folder for
    relative manifest CSVs.
  - Resolved manifest paths are now stored as absolute paths in QA metadata so
    notebook runs are easier to audit.
  - Added a CyVerse-shaped regression test for
    `input_h5_dir="drone_inputs"` and `drone_manifest_path="manifest.csv"`.
- Verification:
  - `python3 -m py_compile src/spectralbridge/pipelines/drone.py tests/test_drone_pipeline.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py::test_run_drone_pipeline_resolves_manifest_relative_to_input_dir tests/test_drone_pipeline.py::test_run_drone_pipeline_resolves_manifest_relative_to_relative_input_folder tests/test_drone_pipeline.py::test_run_drone_pipeline_missing_manifest_error_lists_checked_paths`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py`
- Next recommended task:
  - In CyVerse, upload/copy the manifest CSV either to the notebook working
    directory or to `drone_inputs/`; the patched resolver will now find either.

### P37. Drone Manifest Path Resolution Error Clarity

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Improve `run_drone_pipeline()` behavior when `drone_manifest_path` is
  a relative path that is not found from the notebook working directory.
- Plan:
  - Resolve relative manifest paths against the current working directory and
    nearby drone input locations before loading the CSV.
  - Raise an actionable `FileNotFoundError` that lists checked locations and
    tells users to pass an absolute path or place/upload the CSV into the
    working environment.
  - Add focused regression coverage for relative path resolution and missing
    manifest error clarity.
- Completion notes:
  - Added `_resolve_drone_manifest_path()` so relative `drone_manifest_path`
    values are checked from the notebook/current working directory, the drone
    input folder, and the input folder parent before loading the CSV.
  - Improved missing-manifest failures with an actionable `FileNotFoundError`
    that lists every checked path and tells users to pass an absolute path or
    upload/place the CSV into the working environment.
  - Added regression tests for resolving a manifest placed inside the drone
    input directory and for the clearer missing-file error.
- Verification:
  - `python3 -m py_compile src/spectralbridge/pipelines/drone.py tests/test_drone_pipeline.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py::test_run_drone_pipeline_resolves_manifest_relative_to_input_dir tests/test_drone_pipeline.py::test_run_drone_pipeline_missing_manifest_error_lists_checked_paths tests/test_drone_pipeline.py::test_lookup_flight_datetime_matches_compact_mixed_separator_id`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py`
- Next recommended task:
  - In the notebook/Jupyter environment, either upload the manifest CSV next to
    the notebook or `drone_inputs/`, or pass the absolute path to the uploaded
    CSV.

### P36. Drone Manifest Real CSV Matching Cleanup

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-10
- Goal: Validate the real drone field manifest CSV against the manifest loader
  and tighten flight-ID matching for mixed separator forms such as `SPR-1`
  matching derived package stems like `SPR1_20230628`.
- Plan:
  - Test `load_drone_manifest()` and `lookup_flight_datetime()` against the
    provided field CSV without committing the CSV to the repository.
  - Make missing/blank manifest IDs skip cleanly instead of normalizing pandas
    missing values to `NAN`.
  - Add compact alphanumeric fallback matching while preserving exact and
    date-stripped matching priority.
  - Add focused regression tests for `SPR-1` -> `SPR1_YYYYMMDD` matching.
- Completion notes:
  - Validated the provided field CSV in `/Users/tuff/Downloads` without copying
    it into the repository.
  - Updated manifest ID normalization so pandas missing IDs skip cleanly as
    missing values instead of becoming `NAN`.
  - Added compact alphanumeric fallback matching so manifest IDs such as
    `SPR-1` and `SPR-2` resolve derived stems such as `SPR1_20230628` and
    `SPR2_20230628`.
  - Confirmed the real manifest resolves representative package stems:
    `SPR1_20230628`, `SPR2_20230628`, `SH67_1_20230707`, `SH67W2_20230711`,
    `AOP_GOLDHILL_20230814`, and `AOP_GORDON_20230814`.
  - The real CSV loaded 44 valid acquisition datetimes; row 31 (`MTST_11`) is
    missing date/time and row 46 has a missing `Plot` value, both now reported
    with clear warnings.
- Verification:
  - `python3 -m py_compile src/spectralbridge/pipelines/drone.py tests/test_drone_pipeline.py`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py::test_load_drone_manifest_parses_flight_datetime tests/test_drone_pipeline.py::test_lookup_flight_datetime_matches_manifest_id_without_date_suffix tests/test_drone_pipeline.py::test_lookup_flight_datetime_matches_compact_mixed_separator_id`
  - `MPLCONFIGDIR=/tmp/spectralbridge-mpl .venv/bin/pytest -q tests/test_drone_pipeline.py`
- Next recommended task:
  - Use the manifest path in a real `run_drone_pipeline()` TIFF run and confirm
    the generated per-flight QA audit reports `solar_geometry_source` as
    `manifest_computed` for flights without explicit solar rasters/scalars.

### P35. Drone Manifest Solar Geometry

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-09
- Goal: Restore drone solar-geometry derivation from a flight manifest CSV so
  TIFF-backed drone inputs can produce NEON-equivalent H5 solar angle datasets
  when explicit solar rasters/scalars are not supplied.
- Plan:
  - Keep the standard NEON/AOP pipeline unchanged and contain all behavior in
    `src/spectralbridge/pipelines/drone.py`.
  - Add optional `drone_manifest_path` and `require_solar_geometry` inputs to
    the drone adapter path without requiring them for existing H5 workflows.
  - Implement manifest loading, flight-ID lookup, raster-coordinate lat/lon
    generation, and per-pixel solar zenith/azimuth calculation for TIFF-to-H5
    conversion.
  - Record solar-geometry provenance and summary statistics in drone QA output.
  - Add focused regression tests for manifest parsing, flight lookup,
    manifest-derived H5 geometry, and required-geometry failure behavior.
- Completion notes:
  - Added `load_drone_manifest()` and `lookup_flight_datetime()` to the drone
    adapter with tolerant CSV column matching, flight-id normalization, and
    date-suffix matching such as `AOP_GOLDHILL_20230814` ->
    `AOP_GOLDHILL`.
  - Extended `convert_drone_tiff_to_h5()` to preserve the existing priority
    order for explicit solar rasters/scalars and compute per-pixel
    `Solar_Zenith_Angle` / `Solar_Azimuth_Angle` from manifest acquisition
    datetime plus raster CRS/transform when explicit geometry is absent.
  - Added `drone_manifest_path` and `require_solar_geometry` to
    `run_drone_pipeline()` and threaded manifest-derived datetimes through the
    TIFF-to-H5 preparation stage without modifying the standard NEON/AOP
    pipeline.
  - Added per-flight QA/audit fields for solar geometry source, acquisition
    datetime used, and solar zenith/azimuth summary statistics.
  - Updated the MicaSense/drone tutorial to document manifest-derived solar
    geometry and the required-geometry behavior.
- Verification:
  - `python3 -m py_compile src/spectralbridge/pipelines/drone.py tests/test_drone_pipeline.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_drone_pipeline.py`
  - `python3 scripts/check_docs_links.py`
- Remaining work:
  - `ruff check src tests` was not run because `ruff` is not installed in the
    local `.venv` or available on `PATH` in this environment.
- Next recommended task:
  - Run CI or a local environment with Ruff installed to verify linting, then
    test the manifest path against the real field CSV to confirm timestamp
    timezone assumptions match the acquisition metadata.

### P34. AOP QA PNG Redesign

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-09
- Goal: Redesign the normal AOP/NEON QA PNG so the compact quick-look panel
  explicitly shows the original ENVI, corrected ENVI, and core diagnostics,
  while leaving the multi-page PDF as the fuller audit report.
- Plan:
  - Keep the existing metrics and PDF generation path intact.
  - Reorganize the single-page PNG generated by `render_flightline_panel()` so
    it includes raw and corrected RGB previews plus correction, harmonization,
    and QA-summary diagnostics.
  - Add focused tests that lock the new normal-pipeline QA panel layout without
    touching drone QA behavior.
- Completion notes:
  - Updated the AOP/NEON single-page PNG generated by
    `render_flightline_panel()` to use a compact 2x3 publication-facing layout
    with original ENVI RGB, corrected ENVI RGB, histogram diagnostics,
    wavelength correction distribution, convolved-vs-corrected scatter, and a
    compact QA summary/flags panel.
  - Kept the multi-page PDF generation path intact as the fuller audit artifact,
    preserving the existing raw/corrected/convolved overview and diagnostics.
  - Updated `docs/pipeline/qa_panel.md` to document the distinction between the
    compact PNG quicklook, structured JSON metrics, and full PDF QA report.
  - Added a focused smoke regression in `tests/test_qa/test_qa_metrics_smoke.py`
    to lock the AOP QA PNG panel titles/layout.
- Verification:
  - `python3 -m py_compile src/spectralbridge/qa_plots.py tests/test_qa/test_qa_metrics_smoke.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_qa/test_qa_metrics_smoke.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_qa/test_qa_png_phash.py`
    skipped because optional `imagehash` is not installed in this environment.
  - `python3 scripts/check_docs_links.py`
- Next recommended task:
  - Continue the AOP QA review by deciding which diagnostics, if any, should be
    promoted from the PDF-only audit pages into the compact PNG quicklook.

### P32. Drone QA Panel Labeling Cleanup

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Simplify the drone QA page by removing the inset `% changed` mini-map
  from the correction-magnitude panel and improve panel labels so the layout is
  easier to interpret in exported QA PDFs.
- Plan:
  - Remove the inset map from the per-pixel correction magnitude panel while
    keeping the underlying summary statistics intact in the QA payload/text.
  - Tighten and clarify the visible subplot titles/labels in the drone QA
    figure without changing the scientific metrics being rendered.
  - Update the nearest render regression tests to lock the clarified titles and
    keep the layout stable.
- Completion notes:
  - Removed the `% changed` inset from the spatial correction-magnitude panel
    in `src/spectralbridge/qa_plots.py` while preserving the underlying
    changed-pixel summary metrics in the QA payload and text box.
  - Renamed the visible drone QA subplot titles to clearer publication-facing
    labels for the RGB preview, spectral comparison, correction spectrum,
    spatial correction map, polygon overlay, merged preview, and raw/corrected
    invalid-band maps.
  - Updated the subplot-layout regression in `tests/test_drone_pipeline.py` to
    assert the new titles and explicitly guard against reintroducing the
    `% changed` inset axis.
- Verification:
  - `python3 -m py_compile src/spectralbridge/qa_plots.py tests/test_drone_pipeline.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_drone_pipeline.py -k 'render_drone_panel_places_invalid_maps_on_bottom_row or render_drone_panel_includes_correction_status or render_drone_panel_logs_sampling_debug_and_writes_debug_payload'`

### P31. Drone Polygon Parquet Schema Stabilization

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Stabilize chunked polygon Parquet writing so polygon metadata columns
  keep consistent Arrow-compatible schemas across chunks even when an early
  chunk is entirely null for a text field and a later chunk contains strings.
- Plan:
  - Inspect the shared polygon extraction write path used by
    `extract_polygon_parquet_from_envi()` and identify the narrowest safe place
    to normalize polygon metadata dtypes before Parquet chunk emission.
  - Preserve numeric, datetime, binary WKB, and integer `polygon_id` types
    while ensuring text/object/categorical polygon metadata columns cannot be
    inferred as Arrow `null` from an all-missing first chunk.
  - Add a regression test that reproduces the null-only-first-chunk failure
    mode and verify the chunked writer remains stable without changing NEON
    behavior broadly.
- Completion notes:
  - Added polygon-metadata dtype inference and per-chunk normalization in
    `src/spectralbridge/polygons.py` so chunked polygon extraction stabilizes
    text/object/categorical metadata as pandas string dtype, preserves
    nullable integer `polygon_id`, keeps numeric and datetime metadata typed,
    and preserves WKB bytes instead of letting null-only early chunks lock the
    writer to Arrow `null`.
  - Kept the change local to the shared polygon extraction path used by
    `extract_polygon_parquet_from_envi()` instead of changing the global
    Parquet writer behavior for unrelated NEON exports.
  - Added `tests/test_polygons.py` to reproduce the null-only-first-chunk
    metadata scenario (`species`, `cover_subcategory`,
    `dead_subcategory`) and assert that both extracted chunks reach the writer
    with stable dtypes and preserved later-string values.
- Verification:
  - `python3 -m py_compile src/spectralbridge/polygons.py tests/test_polygons.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_polygons.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_drone_pipeline.py`
- Remaining work:
  - `ruff check src tests` could not be run in this local environment because
    `ruff` is declared in project metadata/CI but is not currently installed in
    either `.venv` or the system Python available to Codex.

### P30. Mixed Drone TIFF Or HDF5 Input Support

- Priority: User-directed
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Extend the drone pipeline so it can accept either existing HDF5 inputs
  or source GeoTIFF reflectance inputs, automatically recognize the source
  type, and convert TIFF sources into the working HDF5 contract before the
  existing drone workflow continues.
- Plan:
  - Preserve the existing HDF5 path unchanged and add a narrow TIFF bridge
    rather than rewriting the correction or QA workflow.
  - Convert TIFF inputs into the same working-HDF5 layout the current
    `NeonCube` reader already understands, with explicit validation of raster
    alignment and ancillary requirements.
  - Add regression tests for source-type detection, TIFF-to-working-HDF5
    conversion, and mixed-source pipeline execution.
- Completion notes:
  - `run_drone_pipeline()` now discovers either `.h5` inputs or reflectance
    `.tif` / `.tiff` inputs and automatically branches to the existing HDF5
    path or a new TIFF-to-working-HDF5 conversion bridge.
  - The TIFF bridge emits the same site-group legacy HDF5 layout already
    accepted by `NeonCube`, preserving the downstream correction, QA, and
    polygon workflows instead of creating a parallel TIFF-only execution path.
  - HDF5 inputs still take precedence when both HDF5 and TIFF sources resolve
    to the same derived flight stem.
  - Added focused regression coverage in `tests/test_drone_pipeline.py` for
    source discovery, TIFF-backed pipeline runs, working-HDF5 preparation, and
    `NeonCube` readability of converted TIFF inputs.
  - Updated `docs/tutorials/micasense-to-landsat.md` to document the mixed
    source contract, ancillary TIFF expectations, and TIFF scalar solar-angle
    fallbacks.
- Remaining work:
  - TIFF support currently relies on strict ancillary filename discovery and
    either default 10-band Erick notebook wavelengths/FWHM or explicit
    `tiff_wavelengths_nm` / `tiff_fwhm_nm` arguments for other band layouts.
- Progress notes:
  - Follow-up cleanup is still needed in `tests/test_drone_pipeline.py` so the
    progress/status assertions reflect the new mixed-source logging message
    instead of the old HDF5-only wording.
- Completion notes:
  - Updated the drone progress/status regression test to assert the new
    mixed-source log wording (`type=h5 | stage=preparing working H5`) instead
    of the old HDF5-only phrase.
  - Re-ran a focused mixed-source drone slice covering HDF5 progress logs,
    TIFF source discovery, TIFF-backed runs, and the no-polygon HDF5 path.
- Next recommended task: If TIFF-backed workflows expand further, add a richer
  package metadata contract for ancillary discovery and explicit spectral
  metadata instead of relying on filename heuristics alone.

### P0b. License Migration Audit And Citation Infrastructure

- Priority: P0
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Audit repository licensing, citation, and release-governance state;
  update open-science documentation; and record blockers for any Apache 2.0
  migration.
- Plan:
  - Review current license, metadata, citation, docs, templates, and release
    files.
  - Record discovered gaps and legal blockers before implementing low-risk
    governance/documentation updates.
  - Add durable feature requests for DOI/Zenodo/release infrastructure where
    missing.
- Findings so far:
  - The repository is currently GPLv3 in `LICENSE`, `pyproject.toml`,
    `CITATION.cff`, and `README.md`.
  - Several runtime source files and docs explicitly state that portions are
    adapted from HyTools under GPLv3, which is a legal blocker for silently
    relicensing the current codebase to Apache 2.0.
  - `CITATION.cff` still contains `FILLME` markers, a future-looking release
    date, team-placeholder authors, and GPL metadata.
  - No `NOTICE` file exists.
  - No obvious Zenodo configuration or DOI workflow files are present in the
    repository snapshot reviewed so far.
- Completion notes:
  - Updated `README.md` with stronger citation guidance, current license
    status, open-science framing, and a brief commercialization section that
    does not misstate the current GPL status.
  - Updated `CITATION.cff` to remove `FILLME` markers and incorrect release
    dating while keeping TODO comments for maintainer-approved author details.
  - Updated `CONTRIBUTING.md`, `AGENTS.md`, `pyproject.toml`, and
    `publication_checklist.md` to reflect citation/release expectations and the
    need for legal/provenance review before any Apache 2.0 migration.
  - Confirmed that no issue/PR templates were present under `.github/`, no
    Zenodo configuration was found, and local tags are inconsistent (`0.1`,
    `v1.0.0`).
- Blockers:
  - Apache 2.0 migration appears to require maintainer/legal review and likely
    a provenance audit for GPL-derived HyTools adaptations before any direct
    license replacement.
- Next recommended task: Prioritize DOI/Zenodo/release-governance work and
  decide whether an Apache 2.0 migration is legally feasible for the existing
  codebase.

### P0. Governance And Resumability

- Priority: P0
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Update repo governance so future work is resumable, reviewable,
  test-driven, and feature-request-driven.
- Plan:
  - Update `AGENTS.md` with explicit `FEATURE_REQUESTS.md` workflow rules.
  - Replace the cleanup-oriented placeholder queue with a durable prioritized
    backlog.
- Completion notes:
  - `AGENTS.md` updated to require work-queue-first execution, resumable status
    recording, regression-test preference, and drone HDF5/chunking guardrails.
  - `FEATURE_REQUESTS.md` converted into the authoritative queue for ongoing
    hardening work.
- Next recommended task: Complete P1 before moving to lower-priority items.

### P1. HDF5 Orientation Contract Tests

- Priority: P1
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Add regression tests that protect drone HDF5 orientation assumptions
  using tiny asymmetric non-square synthetic fixtures.
- Requirements:
  - Include reflectance plus ancillary layers for `slope`, `aspect`,
    `solar_zn`, `solar_az`, `sensor_zn`, and `sensor_az`.
  - Verify correct alignment and detect transpose, diagonal mirror, row
    reversal, and column reversal regressions.
  - Document that these tests protect against upstream TIFF-to-HDF5
    orientation regressions without adding TIFF logic to SpectralBridge.
- Plan:
  - Inspect current drone HDF5 loading/orientation helpers and nearby tests.
  - Add focused regression tests with synthetic HDF5 fixtures.
  - Update nearest docs only if the contract is not already documented.
- Completion notes:
  - Added tiny asymmetric non-square synthetic HDF5 orientation tests in
    `tests/test_neon_cube.py` covering reflectance plus `slope`, `aspect`,
    `solar_zn`, `solar_az`, `sensor_zn`, and `sensor_az`.
  - Protected against transpose, row-reversal, and column-reversal regressions
    by asserting the loaded cube and ancillary rasters do not mirror those
    spatial transforms.
  - Documented the drone HDF5 input contract in
    `docs/tutorials/micasense-to-landsat.md`.
- Blockers: Diagonal-mirror regression coverage currently comes from transpose
  assertions because NumPy's 2-D mirror across the diagonal is a transpose for
  these synthetic rasters.
- Next recommended task: Continue with P4 and P5 to validate chunked extraction
  and per-flight parquet outputs end to end.

### P2. Spectral Axis Orientation Tests

- Priority: P2
- Status: Completed
- Goal: Protect `_orient_cube()` for `(lines, columns, bands)`,
  `(bands, lines, columns)`, and `(lines, bands, columns)` without permitting
  spatial mirroring or row/column flipping.
- Completion notes:
  - Added `_orient_cube()` tests for all three supported spectral-axis
    placements and verified that only the spectral axis moves.

### P3. Ancillary Raster Contract Tests

- Priority: P3
- Status: Completed
- Goal: Verify `cube.get_ancillary(...)` fails clearly and actionably when
  ancillary dimensions do not match `(lines, columns)`.
- Completion notes:
  - Added a targeted shape-mismatch regression test asserting the explicit
    `(4, 3)` vs `(3, 4)` error message for ancillary rasters.

### P4. Preserve Chunked Processing

- Priority: P4
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Review drone extraction paths and confirm chunked reading, correction,
  extraction, and restart-safe behavior are preserved.
- Plan:
  - Audit existing drone and polygon-extraction tests against the chunked
    processing guarantees.
  - Add any missing regression coverage needed to prove chunked reading and
    extraction are still the live path.
  - Only mark complete if the current implementation preserves chunked behavior
    without needing risky functional changes.
- Completion notes:
  - Confirmed existing drone correction coverage already locks the correction
    path to chunked full-scene iteration through `apply_drone_corrections`.
  - Added a focused regression test in `tests/test_polygon_extraction.py`
    proving `process_raster_in_chunks` still reads and writes multiple chunk
    windows instead of collapsing to a whole-raster extraction path.
  - Updated stale polygon-extraction tests to patch the current
    `require_rasterio()` import path, keeping the test suite aligned with the
    live implementation.
- Next recommended task: Continue with P5 to decide whether the current drone
  pipeline fully satisfies per-flight parquet expectations beyond polygon mode.

### P5. Per-Flight Parquet Validation

- Priority: P5
- Status: In progress
- Owner: Codex
- Started: 2026-06-03
- Goal: Validate per-flight parquet outputs for polygon mode and full
  extraction, restore missing functionality if needed using chunked processing,
  and surface QA metadata for parquet/merge/CSV status.
- Plan:
  - Confirm the current polygon-mode per-flight parquet outputs retain polygon
    metadata all the way through extraction and merge.
  - Audit the no-polygon drone path against the requested
    `<flight_stem>__extracted.parquet` expectation and treat any larger gap as
    a follow-up only if it can be fixed safely without destabilizing restart
    behavior.
  - Keep chunked extraction intact while closing any metadata-loss regressions.
- Progress notes:
  - Audit found that polygon pixel-index parquets already store polygon
    metadata, but direct ENVI-to-polygon extracted parquets currently drop that
    metadata before merge.
  - Fixed polygon-mode extraction so both the per-product parquet filter and
    the direct ENVI chunked extractor preserve `polygon_id` and user polygon
    attributes in the extracted per-flight parquet outputs.
- Remaining work:
  - The current drone no-polygon path intentionally ends in
    `success_qa_only_no_polygons` rather than producing a
    `<flight_stem>__extracted.parquet` full-scene output. Restoring that
    expectation would be a larger behavioral change and is intentionally left
    open pending a design decision so restart-safe behavior is not changed
    casually.
- Blockers:
  - The requested no-polygon per-flight extracted parquet contract does not
    match the current shipped drone workflow, so this item cannot be marked
    complete without deciding whether to add a new chunked full-scene parquet
    stage.

### P6. Drone QA And Failure-State Tests

- Priority: P6
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Expand drone tests for orientation, extraction modes, chunking, CRS,
  overlap, metadata preservation, overlays, correction failures, and CSV
  failures.
- Completion notes:
  - Confirmed the existing suite already covers the requested categories across
    `tests/test_neon_cube.py` and `tests/test_drone_pipeline.py`, including
    orientation alignment, polygon and no-polygon execution paths, chunked
    correction, CRS/overlap diagnostics, polygon metadata preservation, overlay
    image generation, correction-unavailable handling, and CSV export failures.
  - Re-ran a representative focused slice of those tests to verify the coverage
    remains live after the polygon parquet metadata changes.

### P7. Restart, Checkpoint, And Recovery Integrity

- Priority: P7
- Status: In progress
- Owner: Codex
- Started: 2026-06-03
- Goal: Add selective recovery and validation tests for restart-safe reuse,
  corrupt-output rebuilds, missing downstream products, and explicit statuses.
- Plan:
  - Turn the current skip/rebuild code paths into explicit recovery contracts
    with focused tests around valid-output reuse, corrupt sidecar regeneration,
    and selective downstream recomputation.
  - Reuse existing stage-level helpers where possible instead of adding a new
    recovery framework.
  - Only change runtime behavior if a test exposes a real gap that can be fixed
    safely without broadening the pipeline contract.
- Progress notes:
  - Added restart-contract tests proving a recovered raw ENVI export is reused
    on the next run instead of being rebuilt again.
  - Added a recovery test proving corrupt parquet sidecars are regenerated once
    and then treated as valid skip candidates on subsequent runs.
  - Added a selective recomputation test proving the convolution stage rebuilds
    only a missing downstream sensor product while leaving already-valid sensor
    outputs untouched.
- Remaining work:
  - Explicit machine-readable statuses such as
    `skipped_existing_valid_output`, `recomputed_missing_output`,
    `recomputed_corrupt_output`, and `failed_validation` are still not emitted
    by the core NEON pipeline stages, so this item remains open.
- Blockers:
  - Closing the status-vocabulary gap would require a deliberate API/logging
    decision rather than a test-only hardening pass.

### P8. Output Schema Stability

- Priority: P8
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Protect required parquet schema fields, dtypes, and polygon metadata
  across per-flight and merged outputs.
- Completion notes:
  - Added a canonical-schema regression in `tests/test_schema_parity.py`
    covering required field order through `CANONICAL_COLUMNS` while remaining
    compatible with the lightweight fake-`pyarrow` test environment.
  - Strengthened `tests/test_polygon_pipeline.py` to assert that extracted and
    merged polygon parquets retain `polygon_id` plus user attributes such as
    `species`.
  - Updated `src/spectralbridge/polygons.py` so both polygon extraction paths
    preserve polygon index metadata without abandoning chunked ENVI reads or
    altering output naming.

### P9. Namespace And Container Compatibility

- Priority: P9
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Keep `import spectralbridge` canonical while preserving
  `import cross_sensor_cal` compatibility, add import/CLI tests, and avoid
  cwd-dependent behavior.
- Plan:
  - Extend compatibility tests to assert the deprecation warning and key public
    imports under both namespaces.
  - Add a packaging-level test for the published console-script entry points so
    docs and release metadata stay aligned with the implementation.
  - Avoid changing import behavior unless a test proves a real compatibility
    gap.
- Progress notes:
  - Added tests asserting that `import cross_sensor_cal` emits the expected
    deprecation warning while still re-exporting key top-level helpers from
    `spectralbridge`.
  - Added a packaging-level test that every published console-script entry
    point in `pyproject.toml` resolves to a callable implementation.
- Completion notes:
  - Added non-repo-working-directory tests proving both namespaces and the
    published CLI entry points still resolve from an arbitrary `cwd`, reducing
    the risk of repo-root/container-path assumptions leaking into the package
    surface.

### P10. CI Hardening

- Priority: P10
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Expand CI coverage for `src/spectralbridge/**`, `tests/**`,
  `pyproject.toml`, and workflow changes with targeted install/lint/test steps.
- Completion notes:
  - Hardened `.github/workflows/ci.yml` so push/PR triggers are scoped to the
    actual code/test/workflow surfaces requested, added a package-version import
    smoke step, and inserted targeted drone/QA regression slices ahead of the
    full pytest run.
  - Updated `.github/workflows/qa-ci.yml` to watch `src/spectralbridge/**` in
    addition to the legacy compatibility tree and to generate its fixture using
    `spectralbridge.qa_plots` instead of the deprecated namespace.
- Verification notes:
  - Local workflow YAML parsing could not be run with Python because `pyyaml`
    is not installed in this environment, so workflow verification here was
    limited to source inspection plus targeted test execution.

### P11. Logging Review

- Priority: P11
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Review duplicate handlers plus notebook, multiprocessing, and Ray
  logging behavior; document findings without major refactors.
- Completion notes:
  - Added `docs/dev/logging-review.md` documenting the current logging posture
    across the NEON pipeline, drone pipeline, QA modules, CLIs, multiprocessing,
    and Ray integration.
  - Confirmed the biggest consistency risks are import-time logger setup in
    `pipelines/pipeline.py`, import-time level forcing in `qa_plots.py`,
    root-logger usage in `corrections.py`, and mixed CLI/root-logger handling
    via `logging.basicConfig(...)`.
  - Confirmed the current review did not find an immediate scientific or
    restart-safety bug, so no runtime logging refactor was made in this pass.

### P24. Logging Configuration Cleanup And Harmonization

- Priority: P11
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Incrementally unify library vs CLI logging behavior, reduce import-time
  logger side effects, and standardize progress/log capture behavior across
  NEON, drone, multiprocessing, and Ray paths without destabilizing the
  scientific pipeline.
- Plan:
  - Remove the safest import-time logger side effects first, especially where
    modules force levels or call root logging helpers during import.
  - Keep CLI-visible logging behavior intact by moving configuration into
    explicit runtime helpers where possible.
  - Add focused regression coverage for the changed logging contracts instead
    of attempting a broad logging-system rewrite.
- Completion notes:
  - Added `src/spectralbridge/logging_utils.py` with a shared
    `configure_cli_logging()` helper so CLI entry points configure root logging
    only when the root logger is otherwise unconfigured.
  - Updated `src/spectralbridge/qa_dashboard.py` and
    `src/spectralbridge/cli/recover_cli.py` to use the shared helper instead
    of calling `logging.basicConfig(...)` inline, and made
    `recover_cli.main()` accept optional argv for cleaner testability.
  - Removed `qa_plots` import-time level forcing so the module no longer
    silently pins its logger to `INFO`.
  - Switched `src/spectralbridge/corrections.py` from direct root-logger calls
    to a module-scoped logger so logging behavior now follows the package
    namespace hierarchy instead of bypassing it.
  - Added `tests/test_logging_config.py` to cover the shared CLI logging
    helper, the `qa_plots` import contract, the `corrections.log_stats()`
    logger path, and the updated CLI entry point setup.
- Verification:
  - `python3 -m py_compile src/spectralbridge/logging_utils.py src/spectralbridge/qa_dashboard.py src/spectralbridge/cli/recover_cli.py src/spectralbridge/qa_plots.py src/spectralbridge/corrections.py tests/test_logging_config.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_logging_config.py`
  - `CSCAL_TEST_MODE=full .venv/bin/pytest -q tests/test_drone_pipeline.py -k 'render_drone_panel_logs_sampling_debug_and_writes_debug_payload or render_drone_panel_includes_correction_status or render_drone_panel_places_invalid_maps_on_bottom_row'`

### P33. Pipeline Logger Ownership Review

- Priority: P11
- Status: Todo
- Goal: Decide whether the module-owned handler in
  `spectralbridge.pipelines.pipeline` should remain an intentional application
  behavior or eventually move to the same explicit runtime-configuration model
  now used by the lighter CLI utilities.

### P12. Public API Contract Review

- Priority: P12
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Review whether current smoke tests capture intentional public APIs
  without freezing internal helpers.
- Completion notes:
  - Reworked the public API smoke tests to derive the matrix from intentional
    module exports instead of every non-underscore helper found under `src/`.
  - Kept coverage on top-level package, CLI, and pipeline entry points while
    allowing internal helpers to evolve without being frozen into the contract.

### P13. Release Hygiene

- Priority: P13
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Audit license/readme/citation/resources/manifest and confirm prompt
  logs, temporary outputs, large data, and development artifacts are not
  shipped unintentionally.
- Completion notes:
  - Tightened `MANIFEST.in` to stop explicitly shipping maintainer-only files
    and to exclude obvious accidental artifacts such as `PROMPT_LOG.md`,
    root-level notebooks, `:memory:`, and local contribution notes.
  - Added `docs/dev/release-hygiene.md` documenting the release-hygiene audit,
    the manifest changes, and the remaining repo-level concerns that are now
    visible to maintainers.
  - Confirmed local docs links still pass after the new review note was added.
- Verification notes:
  - A real source-distribution build could not be executed in this environment
    because the active Python lacks `setuptools` and `build`, so this item was
    verified by manifest review plus targeted docs checks rather than by
    inspecting a built artifact directly.

### P14. Versioning Review

- Priority: P14
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Review version definitions and release process to prevent drift.
- Completion notes:
  - Added `docs/dev/versioning-review.md` documenting the current version
    sources, the local tag drift, and the mismatch between packaged metadata
    (`2.2.0`) and the leading `CHANGELOG.md` release heading (`2.3.0`).
  - Updated `CONTRIBUTING.md` so release guidance explicitly includes
    `src/spectralbridge/__init__.py` and warns against leaving future release
    headings above the current packaged version unless they are clearly
    unreleased.
  - Updated `publication_checklist.md` with an explicit version-sync checklist
    item so future releases verify `pyproject.toml`, `__init__.py`,
    `CITATION.cff`, `CHANGELOG.md`, and the Git tag together.
- Verification notes:
  - This pass was a repository-state audit only. No version numbers or tag
    history were rewritten automatically.

### P15. Dependency Review

- Priority: P15
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Review `ray`, `geopandas`, and `rasterio` dependency posture and
  whether extras should change without breaking installs.
- Completion notes:
  - Added `docs/dev/dependency-review.md` documenting the current dependency
    layout and why `ray`, `rasterio`, and `geopandas` should remain required
    under the current workflow contract.
  - Updated `docs/env.md` to reflect the real runtime dependency stack and to
    clarify that `rioxarray` / `xarray` are optional notebook companions, not
    direct package requirements.
  - Confirmed that changing extras automatically would amount to a packaging
    redesign rather than a safe hardening tweak, so dependency declarations
    were left unchanged in this pass.

### P16. Documentation Modernization

### P16. Documentation Modernization

- Priority: P16
- Status: Completed
- Owner: Codex
- Started: 2026-06-02
- Goal: Prefer `import spectralbridge` in examples while documenting HDF5
  contracts, chunking, restart behavior, parquet authority, CSV sidecars, and
  drone/NEON workflows.
- Plan:
  - Bring the homepage workflow visuals and high-traffic subpages into the new
    docs visual system so the site feels consistent end to end.
  - Audit `quickstart.md`, `usage/cli.md`, and the pipeline overview/output
    pages against the current package entry points and documented outputs.
  - Update page structure and copy to match the actual CLI defaults, outputs,
    and restart-safe behavior without inventing features.
- Progress notes:
  - Updated the homepage workflow arrows to match the left-to-right visual
    flow.
  - Reworked `docs/quickstart.md`, `docs/usage/cli.md`,
    `docs/pipeline/stages.md`, and `docs/pipeline/outputs.md` into the newer
    docs visual system while aligning examples and command details with the
    current package entry points.
  - Added broader docs styling so non-homepage pages better match the primary
    landing-page direction without requiring a full docs rewrite in one pass.
  - Started a second docs pass for the remaining high-traffic pages:
    `docs/concepts/why-calibration.md`, `docs/pipeline/qa.md`,
    `docs/usage/parquet.md`, and `docs/troubleshooting.md`.
  - Completed that second pass and aligned those pages with the newer
    card-and-section layout while keeping the content tied to the current
    package behavior, restart guidance, and CLI entry points.
  - Verified that the public docs and `README.md` no longer contain stale
    `cross_sensor_cal` or `cross-sensor-cal` references.
- Completion notes:
  - Modernized the remaining older public docs pages that were still visually
    and structurally out of sync with the refreshed site, including
    `docs/faq.md`, `docs/reference/configuration.md`,
    `docs/reference/validation.md`, `docs/reference/schemas.md`,
    `docs/api/index.md`, and `docs/tutorials/cloud-workflow.md`.
  - Updated those pages to use the newer card-and-section layout while keeping
    examples aligned with the current package behavior, canonical namespace,
    restart-safe workflow, and published CLI entry points.
  - Corrected stale configuration guidance by removing unsupported runtime
    environment-variable claims and documenting the environment knobs that are
    actually read by the current code.
- Verification:
  - `python3 scripts/check_docs_links.py`

### P17. Architecture Audit

- Priority: P17
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Document lightweight findings on duplicate metadata/path/output logic,
  chunking consistency, restart-safe consistency, QA consistency, and shared
  drone/NEON infrastructure opportunities.
- Plan:
  - Review the live orchestration, path, merge, polygon, QA, and metadata
    modules rather than proposing a speculative redesign.
  - Capture concrete duplication and consistency findings in a maintainer-facing
    architecture audit.
  - Create follow-up feature requests only where the current implementation is
    working but visibly split across multiple helpers.
- Completion notes:
  - Added `docs/dev/architecture-audit.md` with a documentation-only review of
    the live orchestration, path, merge, polygon, metadata, chunking, and QA
    layers.
  - Confirmed that the strongest architectural invariants are still the
    file-based stage ordering, restart-safe reruns, chunk-preserving NEON
    processing, and treating parquet and QA outputs as contracts.
  - Identified split naming authority between `FlightlinePaths` and
    `get_flightline_products()` plus duplicated output-discovery logic across
    merge, polygon, QA, and summary helpers as the main maintainability
    hotspots.
  - Confirmed that the best shared drone/NEON opportunities are around
    artifact lookup and validation helpers, not around collapsing both
    orchestration layers into one pipeline entry point.
- Next recommended task: Continue with P18, and treat P25/P26 below as
  additive cleanup work rather than urgent refactors.

### P25. Output Discovery Consolidation

- Priority: P17
- Status: Todo
- Goal: Reduce duplicated parquet and merged-output discovery logic across
  `merge_duckdb.py`, `polygons.py`, `qa_plots.py`, and QA summary helpers by
  introducing shared artifact-location utilities without changing filename
  contracts.

### P26. Naming Authority Review

- Priority: P17
- Status: Todo
- Goal: Decide whether `FlightlinePaths` should subsume more of
  `get_flightline_products()` or whether the current dual path/naming layer is
  intentionally permanent, then document that decision for future maintainers.

### P18. DOI And Zenodo Integration

- Priority: P18
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Add and document DOI generation infrastructure, including Zenodo
  enablement steps, release-to-DOI workflow guidance, and maintainer-facing
  verification steps.
- Plan:
  - Verify the repository's current external DOI/Zenodo state before changing
    local docs or badges.
  - Surface any existing DOI clearly in the README while distinguishing between
    archived historical releases and the current package version.
  - Add maintainer-facing documentation for Zenodo verification and release
    updates so DOI state remains reproducible.
- Completion notes:
  - Verified that the repository already has a Zenodo software archive for the
    pre-rename `earthlab/cross-sensor-cal: Version 1` release published on
    2024-05-09 with DOI `10.5281/zenodo.11167877`.
  - Added the existing Zenodo DOI badge to `README.md` and updated the
    citation section so it no longer claims DOI infrastructure is undocumented.
  - Added `docs/dev/doi-zenodo.md` documenting the current Zenodo state, the
    distinction between the historic archived release and the current
    `SpectralBridge` package version, and the maintainer verification workflow
    for future releases.
  - Added a Zenodo verification reminder to `publication_checklist.md`.
- Next recommended task: Continue with P19, and treat P27 below as a follow-up
  if maintainers want a post-rename SpectralBridge-specific Zenodo release
  record to be explicitly refreshed.

### P27. Zenodo Metadata Refresh For Post-Rename Releases

- Priority: P18
- Status: Todo
- Goal: Ensure the next archived Zenodo release uses current SpectralBridge
  naming, synchronized version metadata, and the maintainers' preferred DOI
  target strategy (historic version DOI vs concept/latest DOI).

### P19. Release Automation And Notes

- Priority: P19
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Add durable release automation guidance covering tagged releases,
  release notes, changelog/release note generation, and citation metadata
  refresh steps.
- Plan:
  - Review the existing GitHub Actions and maintainer docs to see what release
    automation is missing today.
  - Add a conservative tag-driven release workflow that builds and validates
    package artifacts without assuming PyPI credentials.
  - Document the maintainer release sequence, including changelog, citation,
    Zenodo, and release-note verification steps.
- Completion notes:
  - Added `.github/workflows/release.yml` so version tags matching
    `vMAJOR.MINOR.PATCH` now build `sdist` and wheel artifacts, run
    `twine check`, install the built wheel for an import smoke test, upload the
    artifacts, and create or update a GitHub release with generated release
    notes.
  - Added `docs/dev/releasing.md` documenting the maintainer release sequence,
    including version synchronization, changelog review, citation refresh,
    Zenodo verification, and the current limits of the automation.
  - Updated `CONTRIBUTING.md` and `publication_checklist.md` so the release
    workflow and maintainer checklist are part of the documented project
    process.
- Next recommended task: Continue with P20, and treat P28 below as a follow-up
  if maintainers want CI to block tag cuts when package metadata and tags are
  out of sync.

### P28. Release Metadata Sync Validation

- Priority: P19
- Status: Todo
- Goal: Add a release-focused validation check that confirms the Git tag,
  package version, `CITATION.cff`, and changelog header are synchronized before
  a release is treated as valid.

### P20. Software Citation And Publication Tracking

- Priority: P20
- Status: Completed
- Owner: Codex
- Started: 2026-06-03
- Goal: Track associated publications, software-paper plans, preferred citation
  language, and versioned release citation policy in a maintainer-friendly way.
- Plan:
  - Review the existing citation guidance, DOI notes, and maintainer-facing
    publication references already present in the repository.
  - Add a dedicated maintainer document that records preferred citation
    language, publication-tracking placeholders, and the current policy for
    citing software releases vs associated papers.
  - Link that guidance from the README and/or release-facing docs so it stays
    discoverable.
- Completion notes:
  - Added `docs/dev/software-citation.md` as the maintainer-facing source of
    truth for preferred citation wording, versioned release citation policy,
    associated publication tracking, and software-paper placeholders.
  - Updated `README.md` so the public citation section now points maintainers
    to both the DOI/Zenodo note and the new citation-policy tracker.
  - Updated `publication_checklist.md` so software citation and publication
    tracking is part of the documented release-readiness checklist.
- Next recommended task: Continue with P21, and treat P29 below as a follow-up
  for filling in the actual publication list once maintainers confirm the
  canonical references.

### P29. Populate Confirmed Publication References

- Priority: P20
- Status: Todo
- Goal: Replace the placeholder publication-tracking entries in
  `docs/dev/software-citation.md` with the maintainer-approved software paper,
  associated publications, and canonical citation strings once those references
  are confirmed.

### P21. Long-Term Governance And Open Science Policy

- Priority: P21
- Status: Todo
- Goal: Document maintainer-facing governance, open-science expectations,
  citation/release ownership, and commercialization-compatible stewardship
  guidance.

### P22. Contributor Templates And Acknowledgements

- Priority: P22
- Status: Todo
- Goal: Add or refresh GitHub issue/PR templates, acknowledgement guidance, and
  maintainer-facing contribution prompts for release/citation-sensitive changes.

### P23. Release Tag Hygiene

- Priority: P23
- Status: Todo
- Goal: Normalize release tag conventions, document the canonical tag scheme,
  and reconcile any legacy inconsistent tags in maintainers' release records.

## Completed Requests

- 2026-06-02: Publication cleanup backlog completed and moved to
  `docs/dev/publication-cleanup-log.md` plus `publication_checklist.md` for
  release gating details.
- 2026-06-02: Hardened Ray startup compatibility by falling back to the thread
  executor when Ray cannot initialize before task submission in the local
  environment.
- 2026-06-02: Stabilized the public API smoke matrix so it imports the current
  repo source without polluting later tests.

## Blockers And Resume Notes

- Local verification depends on which Python/test dependencies are available in
  the active environment. Record any missing tooling under the active item
  before stopping.
