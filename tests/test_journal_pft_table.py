"""The unified SI table preserves unit-specific recalls and unavailable scores."""

import importlib
from pathlib import Path

import pytest


@pytest.fixture
def table(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "examples/publication_figures")
    )
    return importlib.import_module("journal_pft_table")


def fixture_rows(module):
    result = []
    for key, _, unit in module.GROUPS:
        for i, category in enumerate(module.CATEGORIES):
            n = 10 + i
            result.append(
                dict(
                    representation=key,
                    category=category,
                    n=str(n) if unit == "polygons" else "",
                    supported_pairs="2",
                    tested_pairs="4",
                    unseen_polygon_recall=".5" if unit == "polygons" else "",
                    held_out_domain_recall=".4" if unit == "polygons" else "",
                    held_patches=str(n),
                    supported_test_patches=str(n),
                    correct_supported_patches=str(n - 2),
                    held_patch_recall=str((n - 2) / n),
                    reference_status="provisional",
                )
            )
    return result


def test_records_keep_unit_semantics_and_patch_counts(table):
    result = table.records(fixture_rows(table))
    assert len(result) == 25 and len({r["representation"] for r in result}) == 5
    assert result[0]["n_unit"] == "polygons" and result[0]["first_display"] == "50"
    landsat = result[20]
    assert landsat["n"] == 10 and landsat["n_unit"] == "patches"
    assert landsat["first_display"] == "80 (8/10)" and landsat["domain_display"] == "—"
    assert landsat["domain_recall"] is None


def test_landsat_domain_score_is_never_inferred(table):
    rows = fixture_rows(table)
    rows[20]["held_out_domain_recall"] = ".9"
    with pytest.raises(ValueError, match="Do not infer"):
        table.records(rows)


def test_inconsistent_patch_support_or_incomplete_table_fails(table):
    rows = fixture_rows(table)
    rows[20]["held_patch_recall"] = ".99"
    with pytest.raises(ValueError, match="mismatch"):
        table.records(rows)
    with pytest.raises(ValueError, match="five categories"):
        table.records(rows[:-1])
