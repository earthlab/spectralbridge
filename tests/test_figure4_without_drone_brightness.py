"""Gain reversal must precede normalization and preserve independent-unit metadata."""

import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "examples/publication_figures")
    )
    return importlib.import_module("figure4_without_drone_brightness")


def test_inverse_gain_roundtrip_and_no_mutation(module):
    raw = pd.DataFrame({f"B{i}": [i / 20, -i / 30, np.nan] for i in range(1, 6)})
    raw["identity"] = ["a", "b", "c"]
    coefficients = {"bands": {str(i): i * 2 for i in range(1, 6)}}
    adjusted = raw.copy()
    for i in range(1, 6):
        adjusted[f"B{i}"] *= float(np.float32(1 + i * 2 / 100))
    snapshot = adjusted.copy(deep=True)
    result = module.reverse_gains(adjusted, coefficients)
    pd.testing.assert_frame_equal(result, raw)
    pd.testing.assert_frame_equal(adjusted, snapshot)
    columns = [f"B{i}" for i in range(1, 6)]
    expected = raw[columns].iloc[0] / raw[columns].iloc[0].sum()
    actual = result[columns].iloc[0] / result[columns].iloc[0].sum()
    np.testing.assert_allclose(actual, expected)
    # Reversing an already normalized row without renormalizing is incorrect.
    wrong = module.reverse_gains(
        adjusted.assign(
            **{c: adjusted[c] / adjusted[columns].sum(axis=1) for c in columns}
        ),
        coefficients,
    )
    assert not np.isclose(wrong[columns].iloc[0].sum(), 1)


def test_invalid_gain_configuration_rejected(module):
    frame = pd.DataFrame({f"B{i}": [0.1] for i in range(1, 6)})
    with pytest.raises(ValueError, match="B1-B5"):
        module.reverse_gains(frame, {"bands": {"1": 1}})
    with pytest.raises(ValueError, match="positive gain"):
        module.reverse_gains(frame, {"bands": {str(i): -100 for i in range(1, 6)}})
