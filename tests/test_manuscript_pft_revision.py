"""Identity and validation contracts for the four-representation manuscript revision."""

import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def evidence(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "examples/publication_figures")
    )
    return importlib.import_module("manuscript_pft_evidence")


def test_repeated_years_are_one_identity_and_missing_channels_not_imputed(
    tmp_path, evidence
):
    source = tmp_path / "compact.parquet"
    pd.DataFrame(
        dict(
            GlobalID=["a", "a", "b"],
            cover_category=["Evergreen"] * 3,
            site=["s"] * 3,
            corr_wl444nm=[1.0, 3.0, 5.0],
            corr_wl560nm=[2.0, 4.0, 6.0],
            corr_wl650nm=[np.nan] * 3,
        )
    ).to_parquet(source)
    before = source.read_bytes()
    frame, columns, dropped = evidence.prepare(source, aop=True)
    assert frame.GlobalID.tolist() == ["a", "b"]
    assert frame.loc[0, "corr_wl444nm"] == 2
    assert columns == ["corr_wl444nm", "corr_wl560nm"] and dropped == ["corr_wl650nm"]
    assert source.read_bytes() == before


def test_no_mixed_domains_means_no_separability_estimate(evidence):
    frame = pd.DataFrame(
        dict(
            GlobalID=[str(i) for i in range(24)],
            cover_category=["Evergreen"] * 12 + ["Herbaceous"] * 12,
            domain=["a"] * 12 + ["b"] * 12,
            raw_wl444nm=np.arange(24),
            raw_wl862nm=np.arange(24) + 1,
        )
    )
    pairs = evidence.separate(frame, ["raw_wl444nm", "raw_wl862nm"], permutations=19)
    assert len(pairs) == 10 and pairs.p_npc_holm.isna().all()
    assert pairs.status.eq("insufficient_support").all()


def test_paired_representations_have_identical_identity_holdouts(evidence):
    rng = np.random.default_rng(9)
    rows = []
    for j, label in enumerate(evidence.CATEGORIES):
        for i in range(15):
            rows.append(
                dict(
                    GlobalID=f"{j}_{i:02d}",
                    cover_category=label,
                    domain=str(i % 3),
                    raw_wl444nm=j + rng.normal(0, 0.1),
                    raw_wl862nm=j + rng.normal(0, 0.1),
                )
            )
    frame = pd.DataFrame(rows)
    left = evidence.identify(frame, ["raw_wl444nm", "raw_wl862nm"])
    right = evidence.identify(frame, ["raw_wl444nm"])
    for scheme in left:
        pd.testing.assert_frame_equal(
            left[scheme]["memberships"], right[scheme]["memberships"]
        )
        assert len(left[scheme]["predictions"]) == 75
        for _, fold in left[scheme]["memberships"].groupby("fold"):
            assert set(fold[fold.role.eq("train")].identity).isdisjoint(
                fold[fold.role.eq("test")].identity
            )


def test_within_sensor_contrasts_are_ten_pairs_by_band_with_missing_swir(evidence):
    panel = importlib.import_module("manuscript_pft_panel")
    values = np.repeat(np.arange(5.0)[:, None], 7, axis=1)
    values[:, 5:] = np.nan
    median = pd.DataFrame(values, index=evidence.CATEGORIES, columns=panel.BANDS)
    from types import SimpleNamespace

    item = SimpleNamespace(median=median)
    original = median.copy(deep=True)
    gaps = panel.category_gaps(item)
    assert gaps.shape == (10, 7)
    np.testing.assert_allclose(gaps[0, :5], 100.0)
    np.testing.assert_allclose(gaps[-1, :5], 100.0)
    assert np.isnan(gaps[:, 5:]).all()
    assert np.isfinite(gaps[:, :5]).all()
    pd.testing.assert_frame_equal(original, item.median)
