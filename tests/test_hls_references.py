"""Offline contracts for manifest-driven HLS reference screening."""

import json

import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely import box
from shapely.geometry import mapping

from spectralbridge.hls_references import run


def fixture_manifest(tmp_path):
    transform = from_origin(499800, 4400200, 30, 30)

    def raster(name, values, nodata):
        path = tmp_path / name
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            height=20,
            width=20,
            count=1,
            dtype=values.dtype,
            crs="EPSG:32613",
            transform=transform,
            nodata=nodata,
        ) as dst:
            dst.write(values, 1)
        return name

    qa = raster("qa.tif", np.zeros((20, 20), dtype="uint8"), 255)
    bands = {
        f"B{i}": raster(f"b{i}.tif", np.full((20, 20), i * 1000, dtype="int16"), -9999)
        for i in range(1, 8)
    }
    spec = dict(
        schema_version=1,
        references=[
            dict(
                reference_id="photo-1",
                category="Herbaceous",
                patch_group_id="patch-1",
                reference_source="invented aerial reference",
                epsg=32613,
                easting=500000,
                northing=4400000,
                aerial_date="2023-08-20",
                seasonal_anchor="2023-08-20",
                target_geometry=mapping(box(499940, 4399940, 500060, 4400060)),
            )
        ],
        granules=[dict(id="test-hls", date="2023-08-21", fmask=qa, bands=bands)],
    )
    path = tmp_path / "inputs.json"
    path.write_text(json.dumps(spec))
    return path, spec


def test_offline_run_reuses_and_repairs_outputs(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    output = tmp_path / "results"
    result = run(manifest, output)
    assert result["complete"] and result["retained_cells"] > 0
    csv = output / "hls_l30_nominal_95pct_observations.csv"
    table = pd.read_csv(csv)
    assert table.nominal_target_fraction.ge(0.95).all()
    assert not table.pft_purity_verified.any()
    np.testing.assert_allclose(table.B7, 0.7)
    assert len(
        pd.read_csv(output / "hls_l30_strict_source_support_95pct_observations.csv")
    ) < len(table)
    before = csv.stat().st_mtime_ns
    assert run(manifest, output) == result
    assert csv.stat().st_mtime_ns == before
    csv.write_text("corrupt")
    assert run(manifest, output) == result
    assert pd.read_csv(csv).equals(table)


def test_changed_input_rejects_restart(tmp_path):
    manifest, spec = fixture_manifest(tmp_path)
    output = tmp_path / "results"
    run(manifest, output)
    spec["references"][0]["category"] = "Woody shrub"
    manifest.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="changed"):
        run(manifest, output)


@pytest.mark.parametrize("change", ["cloud", "aerosol", "date", "fill"])
def test_excluded_observations_remain_auditable(tmp_path, change):
    manifest, spec = fixture_manifest(tmp_path)
    if change == "date":
        spec["granules"][0]["date"] = "2024-08-21"
        manifest.write_text(json.dumps(spec))
    else:
        value = {"cloud": 2, "aerosol": 192, "fill": 255}[change]
        with rasterio.open(tmp_path / "qa.tif", "r+") as dst:
            dst.write(np.full((20, 20), value, dtype="uint8"), 1)
    result = run(manifest, tmp_path / "results")
    assert result["retained_cells"] == 0
    audit = pd.read_csv(tmp_path / "results/hls_qa_audit.csv")
    assert len(audit) and not audit.eligible_observation.any()


def test_neighbourhood_aerosol_is_separate_from_core_aerosol(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    with rasterio.open(tmp_path / "qa.tif", "r+") as dst:
        values = dst.read(1)
        values[5, 5] = 192
        dst.write(values, 1)
    run(manifest, tmp_path / "results")
    audit = pd.read_csv(tmp_path / "results/hls_qa_audit.csv")
    assert audit.context_150m_clear.all()
    assert (~audit.core_qa_clear).any()


def test_band_grid_mismatch_fails_without_completion(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    with rasterio.open(tmp_path / "b7.tif", "r+") as dst:
        dst.transform = from_origin(499815, 4400200, 30, 30)
    with pytest.raises(ValueError, match="grids"):
        run(manifest, tmp_path / "results")
    assert not json.loads((tmp_path / "results/run.json").read_text())["complete"]


def test_conflicting_reference_labels_excluded(tmp_path):
    manifest, spec = fixture_manifest(tmp_path)
    spec["references"].append(
        spec["references"][0] | dict(reference_id="photo-2", category="Evergreen")
    )
    manifest.write_text(json.dumps(spec))
    assert run(manifest, tmp_path / "results")["retained_cells"] == 0


def test_structural_reference_runs_without_photo_interpretation_service(tmp_path):
    manifest, spec = fixture_manifest(tmp_path)
    ref = spec["references"][0]
    del ref["target_geometry"]
    np.save(tmp_path / "heights.npy", np.full((240, 240), 10.0))
    ref.update(
        structural_array="heights.npy",
        structural_date="2018-06-01",
        structural_project="invented-lidar",
        category="Evergreen",
    )
    manifest.write_text(json.dumps(spec))
    run(manifest, tmp_path / "results")
    table = pd.read_csv(tmp_path / "results/hls_l30_nominal_95pct_observations.csv")
    assert len(table) and table.nominal_target_fraction.eq(1).all()
    assert not table.pft_purity_verified.any()
    assert table.reference_basis.str.contains("provisional").all()


def test_nonfinite_selected_band_stays_in_selection_audit(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    with rasterio.open(tmp_path / "b7.tif", "r+") as dst:
        dst.write(np.full((20, 20), -9999, dtype="int16"), 1)
    assert run(manifest, tmp_path / "results")["retained_cells"] == 0
    table = pd.read_csv(tmp_path / "results/selected_observation_audit.csv")
    assert len(table) and not table.all_bands_finite.any()


def test_interrupted_run_reuses_verified_granule_checkpoint(tmp_path, monkeypatch):
    from spectralbridge import hls_references as workflow

    manifest, _ = fixture_manifest(tmp_path)
    output = tmp_path / "results"
    original = workflow.scale_hls
    monkeypatch.setattr(
        workflow,
        "scale_hls",
        lambda _: (_ for _ in ()).throw(RuntimeError("interrupted")),
    )
    with pytest.raises(RuntimeError, match="interrupted"):
        run(manifest, output)
    assert (output / "granule-00001.json").is_file()
    assert not json.loads((output / "run.json").read_text())["complete"]
    monkeypatch.setattr(workflow, "scale_hls", original)
    monkeypatch.setattr(
        workflow,
        "_cells",
        lambda *_: (_ for _ in ()).throw(AssertionError("QA should be reused")),
    )
    assert run(manifest, output)["retained_cells"] > 0


def test_human_acceptance_requires_explicit_recorded_decisions(tmp_path):
    from spectralbridge.hls_reference_review import export_template

    manifest, spec = fixture_manifest(tmp_path)
    spec["references"][0]["interpretation"] = (
        "AI proposal: continuous meadow; provisional."
    )
    manifest.write_text(json.dumps(spec))
    candidate_run = tmp_path / "candidates"
    result = run(manifest, candidate_run)
    assert result["human_accepted_cells"] == 0
    review_path = export_template(candidate_run, tmp_path / "human-decisions.csv")
    review = pd.read_csv(review_path, keep_default_na=False)
    assert review.decision.eq("pending").all()
    assert review.original_description.str.startswith("AI proposal:").all()
    review.loc[0, ["decision", "reviewer", "reviewed_on"]] = [
        "accept",
        "Reviewer A",
        "2026-12-03",
    ]
    review.loc[1, ["decision", "reviewer", "reviewed_on", "notes"]] = [
        "reject",
        "Reviewer A",
        "2026-12-03",
        "Mixed woody cover.",
    ]
    review.loc[
        2, ["decision", "reviewer", "reviewed_on", "notes", "suggested_category"]
    ] = ["revise", "Reviewer A", "2026-12-03", "Growth form uncertain.", "Woody shrub"]
    review.to_csv(review_path, index=False)
    output = tmp_path / "reviewed"
    result = run(manifest, output, review_decisions=review_path)
    accepted = pd.read_csv(output / "hls_l30_human_accepted_95pct_observations.csv")
    assert result["human_accepted_cells"] == len(accepted) == 1
    assert accepted.human_review_accepted.all()
    assert not accepted.pft_purity_verified.any()
    assert (
        accepted.original_description.iloc[0] == spec["references"][0]["interpretation"]
    )
    candidates = pd.read_csv(output / "hls_l30_nominal_95pct_observations.csv")
    assert len(candidates) == len(review)
    assert set(candidates.review_decision) == {"accept", "reject", "revise", "pending"}
    before = review_path.read_bytes()
    with pytest.raises(FileExistsError):
        export_template(candidate_run, review_path)
    assert review_path.read_bytes() == before
    assert run(manifest, output, review_decisions=review_path) == result
    review.loc[0, "notes"] = "Amended review."
    review.to_csv(review_path, index=False)
    with pytest.raises(ValueError, match="changed"):
        run(manifest, output, review_decisions=review_path)


@pytest.mark.parametrize(
    "problem",
    [
        "missing_reviewer",
        "stale",
        "duplicate",
        "changed_label",
        "changed_description",
        "silent_revision",
    ],
)
def test_invalid_human_decisions_fail_without_acceptance(tmp_path, problem):
    from spectralbridge.hls_reference_review import export_template

    manifest, _ = fixture_manifest(tmp_path)
    candidate_run = tmp_path / "candidates"
    run(manifest, candidate_run)
    review_path = export_template(candidate_run, tmp_path / "reviews.csv")
    review = pd.read_csv(review_path, keep_default_na=False)
    review.loc[0, ["decision", "reviewer", "reviewed_on"]] = [
        "accept",
        "Reviewer A",
        "2026-12-03",
    ]
    if problem == "missing_reviewer":
        review.loc[0, "reviewer"] = ""
    elif problem == "stale":
        review.loc[0, "proposal_sha256"] = "stale"
    elif problem == "duplicate":
        review = pd.concat([review, review.iloc[:1]], ignore_index=True)
    elif problem == "changed_label":
        review.loc[0, "researcher_category"] = "Evergreen"
    elif problem == "changed_description":
        review.loc[0, "original_description"] = "Different interpretation."
    elif problem == "silent_revision":
        review.loc[0, "suggested_category"] = "Woody shrub"
    review.to_csv(review_path, index=False)
    with pytest.raises(ValueError):
        run(manifest, tmp_path / "reviewed", review_decisions=review_path)
    assert not json.loads((tmp_path / "reviewed/run.json").read_text())["complete"]


def test_partial_review_keeps_unreviewed_cells_pending(tmp_path):
    from spectralbridge.hls_reference_review import export_template

    manifest, _ = fixture_manifest(tmp_path)
    run(manifest, tmp_path / "candidates")
    review_path = export_template(tmp_path / "candidates", tmp_path / "reviews.csv")
    review = pd.read_csv(review_path, keep_default_na=False).iloc[:1]
    review.loc[0, ["decision", "reviewer", "reviewed_on"]] = [
        "accept",
        "Reviewer A",
        "2026-12-03",
    ]
    review.to_csv(review_path, index=False)
    result = run(manifest, tmp_path / "reviewed", review_decisions=review_path)
    assert result["human_accepted_cells"] == 1
    table = pd.read_csv(tmp_path / "reviewed/human_review_audit.csv")
    assert table.review_decision.eq("pending").sum() == len(table) - 1


def test_geometry_change_invalidates_previous_human_review(tmp_path):
    from spectralbridge.hls_reference_review import export_template

    manifest, spec = fixture_manifest(tmp_path)
    run(manifest, tmp_path / "candidates")
    review_path = export_template(tmp_path / "candidates", tmp_path / "reviews.csv")
    spec["references"][0]["target_geometry"] = mapping(
        box(499930, 4399930, 500070, 4400070)
    )
    manifest.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="Stale"):
        run(manifest, tmp_path / "new-geometry", review_decisions=review_path)


def test_ppi_uses_cover_rejected_background_and_preserves_selection(tmp_path):
    from spectralbridge.hls_ppi import PPIConfig

    manifest, _ = fixture_manifest(tmp_path)
    # The candidate area remains spectrally interior to the surrounding context.
    # QA and dated cover acceptance are unchanged by these invented spectra.
    for band in range(1, 8):
        with rasterio.open(tmp_path / f"b{band}.tif", "r+") as dst:
            values = np.full((20, 20), 2000, dtype="int16")
            values[:, :4] = 1000
            values[:, 8:] = 3000
            dst.write(values, 1)
    output = tmp_path / "results"
    config = PPIConfig(iterations=257, seed=7, report_every=100)
    state = run(manifest, output, ppi_config=config)
    selected = pd.read_csv(output / "hls_l30_nominal_95pct_observations.csv")
    background = pd.read_csv(output / "ppi_background_scores.csv")
    assert len(background) > len(selected) > 0
    assert selected.ppi_extreme_count.eq(0).all()
    assert selected.ppi_status.eq("assessed").all()
    assert background.ppi_extreme_count.max() == 257
    assert not selected.pft_purity_verified.any()
    assert not selected.human_review_accepted.any()
    assert state["ppi_policy"]["role"] == "diagnostic_only_no_acceptance_cutoff"
    before = (output / "ppi_candidate_diagnostics.csv").read_bytes()
    (output / "ppi_candidate_diagnostics.csv").write_text("corrupt")
    assert run(manifest, output, ppi_config=config) == state
    assert (output / "ppi_candidate_diagnostics.csv").read_bytes() == before
    # A changed seed or threshold must not silently reuse a completed run.
    with pytest.raises(ValueError, match="changed"):
        run(manifest, output, ppi_config=PPIConfig(iterations=257, seed=8))


def test_ppi_constant_spectra_are_unassessable_not_pure(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    output = tmp_path / "results"
    run(manifest, output)
    selected = pd.read_csv(output / "ppi_candidate_diagnostics.csv")
    assert selected.ppi_status.eq("no_spectral_variation").all()
    assert selected.ppi_extreme_fraction.isna().all()
    assert selected.ppi_extreme_count.isna().all()
    assert selected.ppi_effective_iterations.eq(0).all()


def test_ppi_background_excludes_invalid_bands_and_duplicate_contexts(tmp_path):
    from spectralbridge.hls_ppi import PPIConfig

    manifest, spec = fixture_manifest(tmp_path)
    spec["references"].append(spec["references"][0] | dict(reference_id="photo-2"))
    manifest.write_text(json.dumps(spec))
    with rasterio.open(tmp_path / "b7.tif", "r+") as dst:
        values = dst.read(1)
        values[3, 3] = -9999
        dst.write(values, 1)
    output = tmp_path / "results"
    run(manifest, output, ppi_config=PPIConfig(iterations=10))
    scores = pd.read_csv(output / "ppi_background_scores.csv")
    summary = pd.read_csv(output / "ppi_population_summary.csv")
    assert not scores.duplicated(["candidate_id", "hls_item_id"]).any()
    assert summary.finite_excluded.iloc[0] == 1
    assert summary.population_size.iloc[0] == len(scores)


def test_ppi_populations_stay_separate_by_granule_and_year(tmp_path):
    from spectralbridge.hls_ppi import PPIConfig

    manifest, spec = fixture_manifest(tmp_path)
    spec["references"].append(
        spec["references"][0]
        | dict(
            reference_id="photo-2024",
            aerial_date="2024-08-20",
            seasonal_anchor="2024-08-20",
        )
    )
    second_bands = {}
    for band in range(1, 8):
        path = tmp_path / f"b{band}.tif"
        with rasterio.open(path, "r+") as src:
            first = np.tile(np.arange(20, dtype="int16") * 100 + 1000, (20, 1))
            src.write(first, 1)
            profile = src.profile
        second_path = tmp_path / f"second-b{band}.tif"
        with rasterio.open(second_path, "w", **profile) as dst:
            dst.write(first + 4000, 1)
        second_bands[f"B{band}"] = second_path.name
    spec["granules"].append(
        dict(id="second-hls", date="2024-08-21", fmask="qa.tif", bands=second_bands)
    )
    manifest.write_text(json.dumps(spec))
    output = tmp_path / "results"
    run(manifest, output, ppi_config=PPIConfig(iterations=151, seed=2))
    scores = pd.read_csv(output / "ppi_background_scores.csv")
    first = scores.loc[scores.hls_item_id.eq("test-hls")].sort_values("candidate_id")
    second = scores.loc[scores.hls_item_id.eq("second-hls")].sort_values("candidate_id")
    np.testing.assert_array_equal(first.ppi_extreme_count, second.ppi_extreme_count)
    assert first.aerial_year.eq(2023).all() and second.aerial_year.eq(2024).all()
    summary = pd.read_csv(output / "ppi_population_summary.csv")
    assert len(summary) == 2 and summary.status.eq("assessed").all()


def test_ppi_checkpoint_reused_after_later_output_interruption(tmp_path, monkeypatch):
    from spectralbridge import hls_ppi, hls_references
    from spectralbridge.hls_ppi import PPIConfig

    manifest, _ = fixture_manifest(tmp_path)
    output = tmp_path / "results"
    original = hls_references.write_text_atomic
    monkeypatch.setattr(
        hls_references,
        "write_text_atomic",
        lambda *_: (_ for _ in ()).throw(RuntimeError("after PPI")),
    )
    with pytest.raises(RuntimeError, match="after PPI"):
        run(manifest, output, ppi_config=PPIConfig(iterations=19))
    assert (output / "ppi-granule-00001.json").exists()
    monkeypatch.setattr(hls_references, "write_text_atomic", original)
    monkeypatch.setattr(
        hls_ppi,
        "pixel_purity_index",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("PPI should be reused")
        ),
    )
    assert run(manifest, output, ppi_config=PPIConfig(iterations=19))["complete"]


def test_corrupt_ppi_checkpoint_is_recomputed(tmp_path):
    from spectralbridge.hls_ppi import PPIConfig

    manifest, _ = fixture_manifest(tmp_path)
    output = tmp_path / "results"
    config = PPIConfig(iterations=17)
    result = run(manifest, output, ppi_config=config)
    # A damaged derived CSV forces output repair; an invalid checkpoint must
    # not prevent rebuilding the diagnostic from the unchanged source inputs.
    (output / "ppi_background_scores.csv").write_text("damaged")
    (output / "ppi-granule-00001.json").write_text("[]")
    assert run(manifest, output, ppi_config=config) == result
