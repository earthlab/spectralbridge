# SpectralBridge Publication Checklist

> Living document for preparing the project for packaging and public release. Update
> the status boxes and notes as tasks are completed.

## Release configuration review (2026-12-15)

- [x] Check the [local artifact matrix](provenance/release/2026-12-15/artifact-checks.json)
  for commit `362b6957`. The macOS checks cover that commit only.
- [x] Confirm the release workflow uses OIDC, the `pypi` environment and the
  previously tested distributions. GitHub reports that the environment exists.
- [x] Protect the [GitHub environment](https://github.com/earthlab/spectralbridge/settings/environments).
  GitHub confirmed one tag rule (`v*.*.*`) and no allowed branches. Required reviewers remain disabled.
- [x] Configure the [pending PyPI publisher](https://pypi.org/manage/account/publishing/)
  for `earthlab-spectralbridge`, owner `earthlab`, repository `spectralbridge`,
  workflow `release.yml`, environment `pypi`. PyPI confirmed registration and displayed the matching repository, workflow and environment.
- [x] GitHub Actions settings allow all actions and reusable workflows with read/write workflow permissions.
- [x] All [release jobs](https://github.com/earthlab/spectralbridge/actions/runs/49656966687)
  passed for [v2.3.0rc1](https://github.com/earthlab/spectralbridge/releases/tag/v2.3.0rc1)
  at `34a82850`. Both [PyPI files](https://pypi.org/project/earthlab-spectralbridge/2.3.0rc1/#files)
  matched the GitHub checksums. A clean Python 3.12 installation passed `pip check`
  and imported version `2.3.0rc1`. Use the published files for independent testing.
- [x] All [RC2 release jobs](https://github.com/earthlab/spectralbridge/actions/runs/49670487613)
  passed for [v2.3.0rc2](https://github.com/earthlab/spectralbridge/releases/tag/v2.3.0rc2)
  at `a324719e`. Both [PyPI files](https://pypi.org/project/earthlab-spectralbridge/2.3.0rc2/#files)
  matched the release checksums. A clean Python 3.12.8 installation passed
  `pip check`, the visible-only projection check and the offline lesson.

## Previous editorial status (2026-10-19)

The [final publication audit](PUBLICATION_READINESS_AUDIT.md),
[true blockers](PUBLICATION_BLOCKERS.md) and
[human decisions](HUMAN_DECISIONS_REQUIRED.md) supersede older readiness wording.
The checkboxes below remain dated preparation records, not fresh certification.
Current authorship/citation declarations and archive/version decisions are open;
no release or JOSS submission was made by this audit.

## Previous status boundary (2026-10-13)

Repository metadata targets `2.3.0rc1`; a version string is not evidence that a
release has been published. The dated [RC audit](provenance/release/2026-10-13/RC_READINESS.md)
records source and exact-artifact checks for its candidate. It records no tag,
push, release, publication or deployment. Subsequent working-tree edits need
applicable gates rerun before release; the checked boxes below are recorded
preparation evidence, not certification of later source or artifacts.

The documentation pass corrects the Parquet row/native-grid model and clarifies
scientific products, evidence and citation status. Paper sources are prepared;
authors still need to complete the [submission checklist](paper/SUBMISSION_CHECKLIST.md).
Current archive DOI verification and public review-source selection remain open.
Older dated build counts and remaining tasks below retain their historical scope.

## 2.3.0rc1 release-candidate gate (2026-09-08)

Repository preparation:

- [x] Synchronize `2.3.0rc1` across project, package, citation, changelog, and lock metadata.
- [x] Check both `CITATION.cff` version fields and repository citation metadata.
- [x] Use the strict PEP 440 tag `v2.3.0rc1` and validate it automatically.
- [x] Curate the changelog from implemented normal, drone, bulk, results, and spectral-library behavior.
- [x] Rewrite the PyPI README around installation, major workflows, QA, compact bulk analysis, and support boundaries.
- [x] Update `AGENTS.md` with durable bulk, scientific-validity, scaling, spectral-library, and release rules.
- [x] Migrate packaging metadata to the `GPL-3.0-or-later` SPDX expression while preserving the repository license.
- [x] Audit runtime dependencies; retain the current set for the RC and defer speculative slimming to a separate tested change.
- [x] Include package data, console scripts, the external RC check, license, README, and citation metadata in intended artifacts.

Local source and artifact gates:

- [x] Ruff passes for release-scoped source, tests, scripts, and examples.
- [x] Full pytest suite passes.
- [x] AI-transparency and validation artifacts are current.
- [x] Documentation links and `mkdocs build --strict` pass.
- [x] `python -m build` creates one wheel and one sdist.
- [x] `python -m twine check dist/*` passes.
- [x] Wheel contents and sdist contents have been inspected.
- [x] Exact wheel passes installed smoke on Python 3.10, 3.11, and 3.12.
- [x] Exact sdist passes installed smoke on Python 3.10.
- [x] `pip check` passes in all four exact-artifact environments.
- [x] Installed artifacts expose all release-critical public APIs, primary console scripts, and runtime package data.
- [x] Installed smoke imports from isolated site-packages outside the source checkout.

External/manual gates before tagging:

- [x] Confirm the pending PyPI `earthlab-spectralbridge` project and trusted publisher for
  `earthlab/spectralbridge`, workflow `release.yml`, environment `pypi`.
- [ ] Create/confirm the protected GitHub `pypi` environment and desired reviewers.
- [ ] Push the preparation commit and confirm branch CI.
- [ ] Create and push `v2.3.0rc1` only after the two configuration checks above.

Post-tag verification:

- [ ] GitHub Actions reused the single candidate artifact through every smoke and publish job.
- [ ] GitHub release is marked as a prerelease and includes wheel, sdist, and checksums.
- [ ] PyPI shows `earthlab-spectralbridge==2.3.0rc1`; a fresh external install succeeds.
- [ ] External tester check and representative workflow feedback are recorded.
- [ ] Zenodo/citation integration is verified if enabled for this repository.

## JOSS manuscript preparation (2026-10-12)

- [x] Prepare Markdown paper, separate SI, bibliography and original figure assets.
- [x] Include complete SI, editable tables and downloadable sources in website documentation.
- [x] Check current JOSS sections, metadata, length, citations and source contracts.
- [x] Normalize references against DOI registry/publisher metadata.
- [x] Compile and inspect a local preview with the official JOSS renderer.
- [x] Add a pinned JOSS paper workflow and focused contract tests.
- [ ] Obtain final funding, sponsor-role, COI, author-consent and AI declarations.
- [ ] Select the review source/version and publish the reviewed submission files.
- [ ] Confirm public-history and research-use evidence, then complete the JOSS form.

See `paper/SUBMISSION_CHECKLIST.md` for evidence and remaining actions.
These checks do not supersede the distinct release-candidate gates above.

## 1. Package Structure & Metadata
- [x] Confirm the canonical identities (`SpectralBridge` scientific project,
  `earthlab-spectralbridge` distribution, `spectralbridge` import package) and
  document legacy `cross_sensor_cal` compatibility.
- [x] Replace the minimal `setup.py` with a `pyproject.toml` using PEP 621 metadata (name, version, description, authors, URLs, keywords, classifiers). Keep `setup.py` as a compatibility shim only.
- [x] Add `__init__.py` exports and package-level documentation so users can discover public APIs easily. Common orchestration helpers are now lazy top-level exports.
- [x] Decide on versioning scheme (CalVer or SemVer) and document it in CONTRIBUTING along with release tagging conventions.
- [x] Keep `pyproject.toml`, `src/spectralbridge/__init__.py`, `CITATION.cff`, `CHANGELOG.md`, and the release tag synchronized for every release. The release metadata gate now accepts final and strict PEP 440 prerelease tags.
- [x] Audit repository for large data or notebooks that should be excluded from source distributions. `MANIFEST.in` excludes root staging data, deprecated archives, generated docs reports, and container-only helpers.

## 2. Dependencies & Environment
- [x] Inventory required runtime dependencies, including Ray, separately from truly optional integrations. Ray is documented as required/default.
- [x] Translate core dependencies into `pyproject.toml` dependency groups (`tests`, `docs`, `dev`, `full`) and keep `requirements-dev.txt` aligned for contributors.
- [ ] Provide a lightweight sample dataset or clearly document external data requirements so users can run example pipelines after installing from PyPI.
- [x] Add a `requirements-dev.txt` or equivalent to unify tooling for contributors (formatters, linters, docs builders).

## 3. Code Quality, Testing & Tooling
- [x] Expand automated test coverage beyond `tests/test_file_sort.py` to cover public function import/signature smoke, Ray/default engine behavior, QA, pipeline, drone, polygon, and docs browser smoke paths.
- [ ] Configure continuous integration to run unit tests, linting, static type checking, coverage, and documentation builds on each push/PR. Tests, Ruff, coverage artifacts, MkDocs, and Playwright are configured; a static type checker is not yet configured.
- [ ] Decide whether to add Black/isort. Ruff is installed, documented, and run in CI.
- [ ] Evaluate adding type hints and optional static typing checks to critical modules for maintainability.
- [x] Ensure `pytest` configuration (`pyproject.toml`/`pytest.ini`) ignores heavyweight data paths and sets up necessary environment variables for tests.

## 4. Documentation & Community Files
- [x] Finish filling placeholders in `README.md`, `CITATION.cff`, and MkDocs pages. Include feature overview, supported sensors, and end-to-end workflow diagrams.
- [x] Verify that documentation builds cleanly with `mkdocs build --strict` and publish instructions (`mkdocs gh-deploy` or Read the Docs) as part of release workflow. The strict build passed on 2026-08-14; it reports 25 pages outside the configured navigation for maintainer review.
- [x] Add usage examples demonstrating both library API calls and CLI entry points, ideally with runnable Jupyter notebooks linked from docs.
- [ ] Update `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (create if missing), and issue/PR templates to guide external contributors once the package is public. *(Contributing guide and Code of Conduct refreshed; templates still needed.)*
- [x] Provide citation and acknowledgement guidance consistent across README, docs, and metadata.
- [x] Add a maintainer-facing publication and software-citation tracker. `docs/dev/software-citation.md` now records preferred citation language, versioned release citation policy, and publication placeholders.

## 5. Distribution Artifacts & QA
- [x] Build the sdist/wheel and inspect contents (ensure no unnecessary files, confirm console scripts are installed). `uv build` succeeded for 2.2.0 on 2026-08-14; package data and primary CLI commands were present.
- [x] Execute `twine check` to validate metadata and install the wheel in a clean virtual environment for smoke tests. Both artifacts passed and the clean Python 3.12 install imported successfully on 2026-08-14; repeat on Python 3.10/Linux before tagging.
- [x] Migrate deprecated setuptools license metadata to the SPDX expression `GPL-3.0-or-later` and retain `LICENSE` in distributions.
- [x] Document hardware/software prerequisites (GDAL, PROJ) and include troubleshooting tips for installation on Linux/macOS/Windows.
- [ ] Automate changelog generation (`CHANGELOG.md`) per release with notable features and breaking changes.
- [x] Establish release checklist (tagging, GitHub release notes, PyPI upload) and capture in this document or `RELEASING.md`. `docs/dev/releasing.md` now documents the maintainer sequence, and `.github/workflows/release.yml` packages tagged releases and publishes GitHub release artifacts.
- [ ] Verify the Zenodo release record after each GitHub release (title, version, DOI target, and badge target). See `docs/dev/doi-zenodo.md`.

## 6. Licensing & Governance
- [x] Complete a fixed-revision technical code-provenance audit of HyTools
  relationships, package contents, source notices, and manuscript wording.
- [ ] Obtain maintainer/legal review of the HyTools audit and notice sufficiency
  before the final public-release decision or any license change.
- [ ] Complete a provenance/legal review before changing the repository from GPLv3 to any future Apache 2.0 target. Current repo text still references GPL-derived HyTools adaptations.
- [ ] Ensure all third-party code, data, and documentation comply with the chosen license and attribution requirements.
- [ ] Identify maintainers and add contact information/support policy in README and docs.
- [ ] Decide whether an Apache 2.0 migration is legally feasible for the current codebase or whether a future reimplementation is required for non-GPL distribution.

## 7. Post-Release Follow-up
- [ ] Monitor initial PyPI release install stats/issues and iterate on documentation gaps.
- [ ] Announce release channels (EarthLab blog, mailing lists) and track feedback for roadmap planning.
- [ ] Schedule periodic dependency and security audits (Dependabot, `pip-audit`) and plan for long-term maintenance.

## 8. AI Transparency
- [x] Maintain a verbatim prompt log for AI-assisted repository work.
- [x] Generate aggregate, machine-readable AI-use statistics and public figures without reproducing prompt text.
- [x] Verify generated AI-transparency artifacts in CI when the prompt log changes.
- [ ] Define a maintainer-approved retention/privacy policy for verbatim prompts and review the log before each public release.
- [ ] Record model metadata prospectively when the execution environment exposes it; do not infer missing historical model names.

---
_Last updated: 2026-09-09_
