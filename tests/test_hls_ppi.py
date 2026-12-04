"""Geometric and reproducibility contracts for diagnostic PPI."""

from dataclasses import replace

import numpy as np
import pytest

from spectralbridge.hls_ppi import PPIConfig, pixel_purity_index


def test_exact_linear_mixtures_never_replace_endpoints_as_extrema():
    values = np.repeat(np.array([[-0.1], [0.1], [0.3]]), 7, axis=1)
    result = pixel_purity_index(values, PPIConfig(iterations=1024, report_every=256))
    assert result["status"] == "assessed"
    assert result["effective_iterations"] == 1024
    np.testing.assert_array_equal(result["counts"], [1024, 0, 1024])
    assert [row["iterations"] for row in result["convergence"]] == [256, 512, 768, 1024]
    assert result["convergence"][-1]["new_extreme_pixels"] == 0
    assert result["convergence"][-1]["mean_absolute_rate_change"] == 0


def test_tied_endpoints_are_all_counted_and_order_independent():
    values = np.array([[0.0, 0.0], [1.0, 1.0], [1.0, 1.0], [0.5, 0.5]])
    config = PPIConfig(iterations=251, seed=41)
    result = pixel_purity_index(values, config)
    np.testing.assert_array_equal(result["counts"], [251, 251, 251, 0])
    order = [2, 0, 3, 1]
    permuted = pixel_purity_index(values[order], config)
    np.testing.assert_array_equal(permuted["counts"], result["counts"][order])


def test_threshold_is_absolute_and_overlapping_tails_count_once():
    values = np.array([[0.0], [0.01], [0.5], [0.99], [1.0]])
    config = PPIConfig(iterations=101, threshold=0.02)
    np.testing.assert_array_equal(
        pixel_purity_index(values, config)["counts"], [101, 101, 0, 101, 101]
    )
    np.testing.assert_array_equal(
        pixel_purity_index(values, replace(config, threshold=2))["counts"], [101] * 5
    )


def test_chunked_result_matches_independent_full_matrix_projection_oracle():
    values = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [0.2, 0.2], [0.3, 0.1]])
    config = PPIConfig(iterations=719, seed=9, report_every=100)
    vectors = np.random.Generator(np.random.PCG64(9)).standard_normal((719, 2))
    vectors /= np.linalg.norm(vectors, axis=1)[:, None]
    # This deliberately materializes the full projection matrix only for a tiny oracle.
    projected = (values - values.mean(axis=0)) @ vectors.T
    expected = (
        (projected == projected.min(axis=0)) | (projected == projected.max(axis=0))
    ).sum(axis=1)
    first = pixel_purity_index(values, config)
    np.testing.assert_array_equal(first["counts"], expected)
    assert first["counts"][3] == first["counts"][4] == 0
    assert (first["counts"][:3] > 0).all()
    second = pixel_purity_index(
        values, replace(config, row_batch=2, projection_batch=11)
    )
    np.testing.assert_array_equal(first["counts"], second["counts"])
    assert first["convergence"] == second["convergence"]


def test_local_rng_does_not_change_global_numpy_state():
    np.random.seed(193)
    expected = np.random.get_state()
    pixel_purity_index([[0.0, 1.0], [1.0, 0.0]], PPIConfig(iterations=13))
    actual = np.random.get_state()
    assert actual[0] == expected[0]
    np.testing.assert_array_equal(actual[1], expected[1])
    assert actual[2:] == expected[2:]


@pytest.mark.parametrize(
    "values,status",
    [
        ([], "insufficient_population"),
        ([1.0], "insufficient_population"),
        ([1.0, 1.0], "no_spectral_variation"),
    ],
)
def test_degenerate_populations_are_not_marked_verified(values, status):
    result = pixel_purity_index(
        np.array(values).reshape(-1, 1), PPIConfig(iterations=10)
    )
    assert result["status"] == status
    assert result["effective_iterations"] == 0
    assert not result["counts"].any()
    assert result["convergence"] == []


@pytest.mark.parametrize(
    "config",
    [
        PPIConfig(iterations=0),
        PPIConfig(iterations=True),
        PPIConfig(seed=-1),
        PPIConfig(threshold=-0.1),
        PPIConfig(threshold=np.nan),
        PPIConfig(row_batch=0),
    ],
)
def test_invalid_projection_config_fails(config):
    with pytest.raises(ValueError):
        pixel_purity_index([[0.0], [1.0]], config)


@pytest.mark.parametrize(
    "values", [[[np.nan]], [[np.inf]], [1.0, 2.0], np.empty((2, 0))]
)
def test_invalid_spectra_fail(values):
    with pytest.raises(ValueError, match="finite observations"):
        pixel_purity_index(values)
