# Earlier decisions reconciled with first-use configuration

The first November 30 summary overstated missing settings as unresolved science.
The source conversions and camera policies already exist. Manifest UTC was
explicitly established and is the public producer default. The new template's
`drone_manifest_timezone: null` accidentally cleared that default; it now records
UTC. New templates use a settings-v2 filename to preserve earlier files and any
reviewed contracts.

| Topic | Prior evidence / implementation | Current behavior |
|---|---|---|
| Field-manifest clock | PROMPT_LOG.md, earlier “PART 18 — DATETIME AND TIMEZONE HANDLING”: “The acquisition times we validated were UTC.”; src/spectralbridge/pipelines/drone.py run_drone_pipeline timezone default | Omitted setting resolves to UTC. Only explicitly cleared configuration requires a timezone choice. Separate photo-midpoint scenario clocks retain their original evidence boundary. |
| Source decoding | Earlier “PART VI — PERMANENTLY FIX RADIOMETRIC SCALING” distinguishes verified Ruby/Goldhill DN/32768, fixed-range10K and genuine reflectance×10K; src/spectralbridge/drone_radiometry.py implements these typed conversions and source identity/sidecar resolution | Reuse the applicable existing declaration and source association. The audit now reads execution contracts and embedded affine records through the producer source resolver. It does not infer a global scale from a folder name or transfer three-site approval to unrelated files. |
| Camera geometry / heights | src/spectralbridge/drone_campaign_inputs.py implements reviewed_index and acknowledged nearest_camera_scenario; provenance/drone-correction-stability/2026-11-05/site_inputs.json records prior surfaces, camera heights, assignment and site-specific CRS evidence | Audit supplied policies instead of unconditionally demanding a new contract. Camera CRS overrides are honored. Geometry scenario assumptions remain recorded; exact mosaic contributors or independent vertical certification are not claimed. |
| Current source wavelength | The established recovered Ruby/Goldhill correction is842nm, scoped to matching sensor/source evidence; typed source validation rejects conflicting wavelengths | Four selected unmarked legacy H5s still say862nm. Their metadata was not silently replaced; source association remains required to choose an applicable encoding/band declaration. |

`reconciled-intake/cohort_intake.json` is the corrected intake observation for the
four existing staged flights. All file/preparation checks pass, UTC is recorded,
and no input-check blockers occur. With no execution declarations supplied,
status is `needs_configuration`: source associations and geometry policy are not
populated for those four packages. This is not an end-to-end run result.

Regression fixtures demonstrate that supplying existing declarations/policies or
valid embedded encoding clears these configuration requests. Hash contradictions
remain blocked. Independent field calibration accuracy is distinct from numerical
encoding verification; older experimental products retain their status.
