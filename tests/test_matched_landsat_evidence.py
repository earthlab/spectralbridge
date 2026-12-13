"""Synthetic contracts for patch independence and held-domain support."""

import importlib
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def module(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "examples/publication_figures")
    )
    return importlib.import_module("matched_landsat_evidence")


def test_region_support_requires_all_training_classes(module):
    frame = pd.DataFrame(
        {
            "GlobalID": ["a", "b", "c", "d"],
            module.LABEL: ["A", "B", "B", "B"],
            "domain": ["unique", "unique", "other", "other"],
        }
    )
    support = module.domain_support(frame).set_index("held_domain")
    assert not support.loc["unique", "eligible"]
    assert support.loc["unique", "missing_training_classes"] == "A"
    assert support.loc["other", "eligible"]


def test_duplicate_patches_rejected_and_bands_preserved(module):
    frame = pd.DataFrame(
        {
            "patch_group_id": ["x"],
            "researcher_category": ["Deciduous"],
            "region": ["r"],
            **{f"B{i}": [i / 10] for i in range(1, 8)},
        }
    )
    clean, columns = module.prepare(frame)
    assert clean[columns].iloc[0].tolist() == [i / 10 for i in range(1, 8)]
    with pytest.raises(ValueError, match="one nonmissing independent patch"):
        module.prepare(pd.concat([frame, frame]))


def test_unavailable_contrasts_are_not_zero_evidence(module):
    import journal_pft_table as table

    row = {"protocol": "matched_five_fold", "supported_pairs": 0, "tested_pairs": 0}
    assert table.contrast_display(row) == "NA"
    row["tested_pairs"] = 4
    assert table.contrast_display(row) == "0/4"
