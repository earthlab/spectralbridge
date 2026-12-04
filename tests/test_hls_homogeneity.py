"""Spatial consistency responds to mixtures, brightness, missing support and peers."""

import numpy as np
import pandas as pd
import pytest

from spectralbridge.hls_homogeneity import (
    HomogeneityConfig,
    gaussian_kernel,
    neighborhood_consistency,
    patch_consistency,
    spectral_comparison,
    diagnose_hls_consistency,
)


def test_uniform_composite_spectrum_is_consistent_without_being_an_extreme():
    mixture = np.array([0.03, 0.05, 0.08, 0.07, 0.35, 0.18, 0.12])
    cube = np.broadcast_to(mixture, (5, 5, 7)).copy()
    result = neighborhood_consistency(cube, np.ones((5, 5), dtype=bool))
    assert result["local_status"] == "assessed_full_neighborhood"
    assert result["local_neighbor_count"] == 24
    assert result["local_valid_weight_fraction"] == pytest.approx(1)
    assert result["local_gaussian_rmsd"] == pytest.approx(0, abs=1e-15)
    assert result["local_gaussian_loo_rmsd"] == pytest.approx(0, abs=1e-15)
    assert result["local_loo_sam_deg"] == pytest.approx(0, abs=1e-10)


def test_brightness_and_spectral_shape_are_reported_separately():
    reference = np.array([0.05, 0.1, 0.2, 0.4, 0.3, 0.2, 0.1])
    cube = np.broadcast_to(reference, (5, 5, 7)).copy()
    cube[2, 2] = reference * 1.5
    result = neighborhood_consistency(cube, np.ones((5, 5), bool))
    assert result["local_relative_brightness_diff"] == pytest.approx(0.5)
    assert result["local_loo_sam_deg"] == pytest.approx(0, abs=1e-10)
    assert result["local_gaussian_loo_rmsd"] > 0
    center_weight = gaussian_kernel()[2, 2]
    assert result["local_gaussian_rmsd"] == pytest.approx(
        (1 - center_weight) * result["local_gaussian_loo_rmsd"]
    )
    assert result["local_gaussian_l2"] == pytest.approx(
        np.sqrt(7) * result["local_gaussian_rmsd"]
    )


def test_spectral_boundary_has_nonzero_shape_and_residual():
    cube = np.broadcast_to([0.05, 0.1, 0.05, 0.1, 0.5, 0.2, 0.1], (5, 5, 7)).copy()
    cube[:, :2] = [0.2, 0.2, 0.3, 0.4, 0.3, 0.4, 0.5]
    result = neighborhood_consistency(cube, np.ones((5, 5), bool))
    assert result["local_gaussian_rmsd"] > 0
    assert result["local_loo_sam_deg"] > 0


def test_common_finite_and_qa_mask_renormalizes_weights():
    cube = np.ones((5, 5, 7)) * 0.2
    cube[0, 0] = 100  # QA-excluded observation must have no influence.
    cube[0, 1, 0] = np.nan  # One missing band excludes the whole observation.
    clear = np.ones((5, 5), bool)
    clear[0, 0] = False
    result = neighborhood_consistency(cube, clear)
    assert result["local_neighbor_count"] == 22
    assert result["local_status"] == "assessed_partial_neighborhood"
    assert 0 < result["local_valid_weight_fraction"] < 1
    assert result["local_gaussian_rmsd"] == pytest.approx(0, abs=1e-15)


def test_no_neighbors_does_not_create_false_zero_residual():
    clear = np.zeros((5, 5), bool)
    clear[2, 2] = True
    result = neighborhood_consistency(np.ones((5, 5, 7)), clear)
    assert result["local_status"] == "insufficient_valid_neighbors"
    assert np.isnan(result["local_gaussian_rmsd"])
    assert np.isnan(result["local_loo_sam_deg"])


def test_zero_vectors_and_negative_reflectance_are_not_silently_repaired():
    comparison = spectral_comparison(np.zeros(7), np.ones(7))
    assert (
        np.isnan(comparison["sam_deg"]) and comparison["relative_brightness_diff"] == -1
    )
    comparison = spectral_comparison(np.ones(7), np.zeros(7))
    assert np.isnan(comparison["relative_brightness_diff"])
    cube = np.broadcast_to([-0.1, 0.2, 0.3, 0.4, 0.5, 0.2, 0.1], (5, 5, 7)).copy()
    result = neighborhood_consistency(cube, np.ones((5, 5), bool))
    assert result["local_gaussian_rmsd"] == pytest.approx(0, abs=1e-15)
    assert result["local_gaussian_reference_B1"] < 0


def patch_table():
    frame = pd.DataFrame(
        dict(
            candidate_id=["a", "b", "single", "other-date"],
            reference_id=["patch"] * 4,
            hls_item_id=["scene", "scene", "single-scene", "different-date"],
            aerial_year=[2023] * 4,
        )
    )
    for i, value in enumerate([0.01, 0.02, 0.04, 0.03, 0.3, 0.2, 0.1], 1):
        frame[f"B{i}"] = [value, value * 2, value * 3, value * 4]
    return frame


def test_patch_comparisons_leave_candidate_out_and_never_cross_dates():
    result = patch_consistency(patch_table())
    assert result.patch_peer_count.tolist() == [1, 1, 0, 0]
    assert result.patch_loo_sam_deg[:2].abs().max() < 1e-10
    assert result.patch_avg_cosine[:2].tolist() == pytest.approx([1, 1])
    assert result.patch_loo_reference_B5.iloc[0] == pytest.approx(0.6)
    assert result.patch_loo_reference_B5.iloc[1] == pytest.approx(0.3)
    assert result.patch_loo_sam_deg[2:].isna().all()
    assert result.patch_avg_cosine[2:].isna().all()


def test_patch_avgpi_is_cosine_not_pearson_correlation():
    frame = patch_table().iloc[:2].copy()
    first = np.arange(1, 8, dtype=float)
    second = first[::-1]
    frame.loc[0, [f"B{i}" for i in range(1, 8)]] = first
    frame.loc[1, [f"B{i}" for i in range(1, 8)]] = second
    result = patch_consistency(frame)
    expected = (
        first
        @ ((first + second) / 2)
        / (np.linalg.norm(first) * np.linalg.norm((first + second) / 2))
    )
    assert result.patch_avg_cosine.tolist() == pytest.approx([expected, expected])


@pytest.mark.parametrize(
    "config",
    [
        HomogeneityConfig(radius_pixels=0),
        HomogeneityConfig(radius_pixels=True),
        HomogeneityConfig(sigma_pixels=0),
        HomogeneityConfig(sigma_pixels=np.nan),
    ],
)
def test_invalid_configuration_fails(config):
    with pytest.raises(ValueError):
        gaussian_kernel(config)


def test_real_raster_contract_cache_and_quality_exclusion(tmp_path):
    import json
    import rasterio
    from rasterio.transform import from_origin

    transform = from_origin(499700, 4400300, 30, 30)
    paths = {}
    for band in ["fmask"] + [f"B{i}" for i in range(1, 8)]:
        values = (
            np.zeros((20, 20), dtype="uint8")
            if band == "fmask"
            else np.full((20, 20), 2000, dtype="int16")
        )
        if band == "fmask":
            values[9, 9] = 192  # High aerosol is excluded from local reference.
        path = tmp_path / f"{band}.tif"
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            width=20,
            height=20,
            count=1,
            dtype=values.dtype,
            crs="EPSG:32613",
            transform=transform,
            nodata=255 if band == "fmask" else -9999,
        ) as dst:
            dst.write(values, 1)
        paths[band] = path.name
    manifest = tmp_path / "inputs.json"
    manifest.write_text(
        json.dumps(
            dict(
                granules=[
                    dict(
                        id="scene",
                        fmask=paths["fmask"],
                        bands={k: v for k, v in paths.items() if k != "fmask"},
                    )
                ]
            )
        )
    )
    table = pd.DataFrame(
        [
            dict(
                candidate_id="cell",
                reference_id="patch",
                aerial_year=2023,
                hls_item_id="scene",
                easting=500015,
                northing=4399985,
                epsg=32613,
                **{f"B{i}": 0.2 for i in range(1, 8)},
            )
        ]
    )
    result, state = diagnose_hls_consistency(table, manifest, tmp_path / "metrics")
    assert result.local_neighbor_count.iloc[0] == 23
    assert result.local_status.iloc[0] == "assessed_partial_neighborhood"
    cached, cached_state = diagnose_hls_consistency(
        table, manifest, tmp_path / "metrics"
    )
    assert state == cached_state
    np.testing.assert_allclose(result.local_gaussian_rmsd, cached.local_gaussian_rmsd)
    (tmp_path / "metrics/pixel_consistency.csv").write_text("corrupt")
    repaired, _ = diagnose_hls_consistency(table, manifest, tmp_path / "metrics")
    np.testing.assert_allclose(result.local_gaussian_rmsd, repaired.local_gaussian_rmsd)
    with pytest.raises(ValueError, match="changed"):
        diagnose_hls_consistency(
            table, manifest, tmp_path / "metrics", HomogeneityConfig(sigma_pixels=2)
        )
