"""Audit metrics retain plotted endpoint and identity semantics."""
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"examples/publication_figures"))
    return importlib.import_module("figure4_change_audit")


def test_uuid_normalization_preserves_polygon_matching(module):
    result = module.identity(pd.Series(["{AB-CD}", "ab-cd"]))
    assert result.tolist() == ["ab-cd", "ab-cd"]


def test_transition_uses_plotted_medians_and_filters_invalid_spectra(module):
    frame = pd.DataFrame({"cover_category": ["Evergreen"]*4,
                          "B1": [.1, .1, .1, np.nan],
                          "B2": [.1, .1, .1, .1],
                          "B3": [.1, .2, .3, .1],
                          "B4": [.2, .1, .2, .1],
                          "B5": [.5, .5, .3, .6]})
    row = module.transition(frame).iloc[0]
    assert row.n == 3
    assert row.B4_minus_B3 == pytest.approx(0)
    assert np.median(frame.B4.iloc[:3]-frame.B3.iloc[:3]) != pytest.approx(row.B4_minus_B3)
