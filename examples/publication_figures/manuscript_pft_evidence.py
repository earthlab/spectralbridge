"""Identity-balanced four-representation S/I evidence for the revised Figure 4."""

from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from landsat_pft_panel import CATEGORIES, LABEL, ROOT
from spectralbridge.drone_campaign_inputs import file_sha256
from spectralbridge.library_analysis import evaluate_identifiability
from spectralbridge.pft_method_audit import AuditConfig, method_statistics
from spectralbridge.plant_pft_statistics import holm

OUTPUT = ROOT / "output/pdf/manuscript_pft_20261205"
AOP = ROOT / "artifacts/plant_spectral_atlas/sensor_pft_transfer/compact"
DRONE = ROOT / "output/drone_library_qa_20261204/pft"
SOURCES = {
    "AOP full spectra": AOP / "corr_polygon_year.parquet",
    "AOP OLI-like": AOP / "olioli_undarkened_polygon_year.parquet",
    "Drone": DRONE / "native_polygon_spectra.parquet",
    "Drone OLI-like": DRONE / "oli_polygon_spectra.parquet",
}
SEED = 20261205


def prepare(source, *, aop):
    """One curve per identity, shared finite channels; no scale inference/imputation."""
    frame = pd.read_parquet(source)
    columns = sorted(
        [c for c in frame if re.search(r"_wl[\d.]+nm$", c)],
        key=lambda c: float(c.split("_wl")[1][:-2]),
    )
    if not columns or not frame[LABEL].isin(CATEGORIES).all():
        raise ValueError("Require canonical labels and declared wavelength columns")
    if frame.groupby("GlobalID")[LABEL].nunique().gt(1).any():
        raise ValueError("Conflicting labels for repeated identity")
    domain = "site" if aop else "flight_id"
    if frame.groupby("GlobalID")[domain].nunique().gt(1).any():
        raise ValueError("Cross-domain identities require an explicit coupled design")
    # AOP repeats are averaged once within polygon, as in the prior manuscript.
    frame = frame.groupby(["GlobalID", LABEL, domain], as_index=False)[columns].mean()
    frame = (
        frame.rename(columns={domain: "domain"})
        .sort_values("GlobalID")
        .reset_index(drop=True)
    )
    complete = np.isfinite(frame[columns]).all(axis=0)
    retained = [c for c in columns if complete[c]]
    if len(retained) < 2:
        raise ValueError("Insufficient complete common spectral support")
    return (
        frame[["GlobalID", LABEL, "domain", *retained]],
        retained,
        [c for c in columns if not complete[c]],
    )


def separate(frame, columns, *, full=False, permutations=9999):
    """Ten planned class pairs; whole-identity label exchangeability within domains."""
    waves = np.array([float(c.split("_wl")[1][:-2]) for c in columns])
    rows = []
    for i, (a, b) in enumerate(combinations(CATEGORIES, 2)):
        pair = frame[frame[LABEL].isin([a, b])].copy()
        mixed = pair.groupby("domain")[LABEL].nunique()
        pair = pair[pair.domain.isin(mixed[mixed.eq(2)].index)]
        na, nb = int(pair[LABEL].eq(a).sum()), int(pair[LABEL].eq(b).sum())
        row = dict(
            a=a,
            b=b,
            n_a=na,
            n_b=nb,
            mixed_domains=pair.domain.nunique(),
            p_npc=np.nan,
            status="insufficient_support",
        )
        print(f"  S {i + 1}/10 {a} / {b}: {na}/{nb}", flush=True)
        if min(na, nb) >= 10:
            with threadpool_limits(limits=1):
                result = method_statistics(
                    pair[columns],
                    pair[LABEL].eq(a).astype(int),
                    pair.domain,
                    waves,
                    config=AuditConfig(permutations=permutations, seed=SEED + i),
                    integration_weights=None if full else np.ones(len(columns)),
                )
            row.update(
                status="tested",
                p_npc=result["p"]["npc"],
                retained_bands=len(result["columns"]),
                standardized_rms_contrast=float(
                    np.sqrt(np.mean((result["curves"][0] / result["scale"]) ** 2))
                ),
            )
        rows.append(row)
    table = pd.DataFrame(rows)
    # Include every planned contrast in the family, including unavailable tests.
    table["p_npc_holm"] = holm(table.p_npc.fillna(1))
    table.loc[table.p_npc.isna(), "p_npc_holm"] = np.nan
    return table


def identify(frame, columns):
    """Reuse the public grouped classifier; identical splits for paired representations."""
    results = {}
    for scheme, domains in [
        ("unseen_polygon", None),
        ("held_out_domain", frame.domain),
    ]:
        print(
            f"  I {scheme}: {frame.domain.nunique()} domains; {len(columns)} channels",
            flush=True,
        )
        with threadpool_limits(limits=1):
            result = evaluate_identifiability(
                frame[columns],
                frame[LABEL],
                frame.GlobalID,
                domains=domains,
                folds=5,
                regularization=(1,),
                seed=SEED,
                class_order=CATEGORIES,
            )
        for _, fold in result["memberships"].groupby("fold"):
            assert set(fold[fold.role.eq("train")].identity).isdisjoint(
                fold[fold.role.eq("test")].identity
            )
        results[scheme] = result
    return results


def run(output=OUTPUT, permutations=9999):
    output.mkdir(parents=True, exist_ok=True)
    identities = {}
    for name, source in SOURCES.items():
        slug = name.lower().replace(" ", "_").replace("-", "_")
        dest = output / "evidence" / slug
        dest.mkdir(parents=True, exist_ok=True)
        identity = dict(
            source=str(source),
            source_sha256=file_sha256(source),
            builder_sha256=file_sha256(Path(__file__)),
            statistics_sha256=file_sha256(Path(method_statistics.__code__.co_filename)),
            classifier_sha256=file_sha256(
                ROOT / "src/spectralbridge/library_analysis.py"
            ),
            permutations=permutations,
            seed=SEED,
        )
        manifest = dest / "manifest.json"
        if manifest.exists():
            old = json.loads(manifest.read_text())
            if old["identity"] == identity and all(
                file_sha256(dest / f) == h for f, h in old["outputs"].items()
            ):
                print("Reusing verified " + name, flush=True)
                identities[name] = old
                continue
        print("Running " + name, flush=True)
        frame, columns, dropped = prepare(source, aop=name.startswith("AOP"))
        pairs = separate(
            frame, columns, full=name == "AOP full spectra", permutations=permutations
        )
        pairs.to_csv(dest / "separability.csv", index=False)
        results = identify(frame, columns)
        frame[["GlobalID", LABEL, "domain"]].to_csv(
            dest / "identities.csv", index=False
        )
        summary = []
        for scheme, result in results.items():
            for field in [
                "predictions",
                "memberships",
                "class_metrics",
                "metrics",
                "confusion",
            ]:
                result[field].to_csv(
                    dest / f"{scheme}_{field}.csv", index=field == "confusion"
                )
        for category in CATEGORIES:
            selected = pairs[pairs.a.eq(category) | pairs.b.eq(category)]
            recalls = [
                float(r["class_metrics"].set_index("class").loc[category, "recall"])
                for r in results.values()
            ]
            summary.append(
                dict(
                    category=category,
                    n=int(frame[LABEL].eq(category).sum()),
                    supported_pairs=int(selected.p_npc_holm.le(0.05).sum()),
                    tested_pairs=int(selected.p_npc.notna().sum()),
                    unseen_polygon_recall=recalls[0],
                    held_out_domain_recall=recalls[1],
                )
            )
        pd.DataFrame(summary).to_csv(dest / "class_summary.csv", index=False)
        assert file_sha256(source) == identity["source_sha256"]
        record = dict(
            identity=identity,
            n=len(frame),
            domains=frame.domain.nunique(),
            columns=columns,
            dropped_columns=dropped,
            domain_unit="AOP site" if name.startswith("AOP") else "drone flight",
            source_units="Stored AOP library units, no physical-scale claim"
            if name.startswith("AOP")
            else "physical reflectance fraction",
            outputs={p.name: file_sha256(p) for p in dest.glob("*.csv")},
        )
        manifest.write_text(json.dumps(record, indent=2) + "\n")
        identities[name] = record
    for left, right in [
        ("AOP full spectra", "AOP OLI-like"),
        ("Drone", "Drone OLI-like"),
    ]:
        a = (
            output
            / "evidence"
            / left.lower().replace(" ", "_").replace("-", "_")
            / "identities.csv"
        )
        b = (
            output
            / "evidence"
            / right.lower().replace(" ", "_").replace("-", "_")
            / "identities.csv"
        )
        pd.testing.assert_frame_equal(pd.read_csv(a), pd.read_csv(b))
    (output / "analysis_manifest.json").write_text(
        json.dumps(identities, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--permutations", type=int, default=9999)
    args = parser.parse_args()
    run(args.output, args.permutations)
