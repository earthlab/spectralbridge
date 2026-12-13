"""Exact-version comparison preserves labels and transition arithmetic."""
import importlib
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"examples/publication_figures"))
    return importlib.import_module("compare_attached_figure4")


def test_canonical_labels_do_not_confuse_aop_and_drone(module):
    assert module.canonical("Drone → OLI/OLI-2-like") == "Drone"
    assert module.canonical("NEON AOP → OLI/OLI-2-like") == "AOP"
    assert module.canonical("AOP OLI-like") == "AOP"
    with pytest.raises(ValueError):
        module.canonical("unknown")


def test_transition_sign_and_count_preserved(module):
    table = pd.DataFrame({"sensor": ["Drone"]*2, "category": ["Evergreen"]*2,
                          "n": [5, 5], "band": ["B3", "B4"], "median": [.2, .1]})
    row = module.transitions(table).iloc[0]
    assert row.n == 5
    assert row.B4_minus_B3 == pytest.approx(-.1)
