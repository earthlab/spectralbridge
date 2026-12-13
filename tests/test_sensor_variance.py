"""Exact descriptive decomposition and normalization contracts."""
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"examples/publication_figures"))
    return importlib.import_module("sensor_variance")


def test_nested_unbalanced_ss_identity(module):
    f = pd.DataFrame({"site": ["a"]*5+["b"]*2,
                      "unit": ["a1"]*2+["a2"]*3+["b1"]*2})
    for b in module.BANDS:
        f[b] = [0, 2, 3, 4, 5, 8, 12]
    result = module.decompose(f).query("band == 'B1'")
    assert result.fraction.sum() == pytest.approx(1)
    assert result.variance_contribution.sum() == pytest.approx(f.B1.var())
    assert result.set_index("component").loc["within_units", "sum_squares"] == pytest.approx(12)


def test_scale_invariance_and_negative_preservation(module):
    f = pd.DataFrame({b: [-.1, 1., np.nan] if b == "B1" else [.3, 2., 1.]
                      for b in module.BANDS})
    a, excluded = module.transform(f, True)
    b, _ = module.transform(f*10000, True)
    np.testing.assert_allclose(a, b)
    assert a.B1.iloc[0] < 0
    assert excluded == 1
    np.testing.assert_allclose(a.sum(axis=1), 1)


def test_singleton_variance_unavailable_and_cross_site_rejected(module):
    f = pd.DataFrame({"site": ["a", "b"], "unit": ["same", "same"],
                      **{b: [1., 2.] for b in module.BANDS}})
    with pytest.raises(ValueError, match="nested"):
        module.decompose(f)
    assert module.summary(f.iloc[:1], []).variance.isna().all()


def test_float32_sources_accumulated_in_float64(module):
    f = pd.DataFrame({"site": ["a"]*4+["b"]*3,
                      "unit": ["a1"]*2+["a2"]*2+["b1"]*3})
    for band in module.BANDS:
        f[band] = np.array([.01, .03, 1000, 2001, 2, 13, 91], dtype=np.float32)
    converted, _ = module.transform(f, False)
    assert converted.B1.dtype == np.float64
    result = module.decompose(converted).query("band == 'B1'")
    assert result.variance_contribution.sum() == pytest.approx(converted.B1.var())
