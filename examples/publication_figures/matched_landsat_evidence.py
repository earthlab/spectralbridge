"""Apply the manuscript S/I protocol to independent frozen HLS patch medians."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from journal_pft_table import ROOT, SOURCE, records, sha
from manuscript_pft_evidence import CATEGORIES, LABEL, SEED, separate
from spectralbridge.library_analysis import evaluate_identifiability

OUTPUT = ROOT / "output/pdf/manuscript_pft_matched_landsat_20261207"
EVIDENCE = ROOT / "publication/figure_4_plant_functional_types/evidence"


def prepare(frame):
    if frame.patch_group_id.isna().any() or frame.patch_group_id.duplicated().any():
        raise ValueError("Require one nonmissing independent patch per spectrum")
    if (
        frame.region.isna().any()
        or not frame.researcher_category.isin(CATEGORIES).all()
    ):
        raise ValueError("Require recorded regions and canonical categories")
    bands = [f"B{i}" for i in range(1, 8)]
    columns = [f"hls_wl{w}nm" for w in [443, 482, 561, 655, 865, 1609, 2201]]
    if not np.isfinite(frame[bands]).all().all():
        raise ValueError("Require complete finite seven-band reflectance")
    result = frame.rename(
        columns=dict(zip(bands, columns))
        | {
            "patch_group_id": "GlobalID",
            "researcher_category": LABEL,
            "region": "domain",
        }
    )
    return result.sort_values("GlobalID").reset_index(drop=True), columns


def domain_support(frame):
    """Audit the exact full-class training requirement of the public classifier."""
    rows = []
    classes = set(frame[LABEL])
    for domain in sorted(frame.domain.unique()):
        test = frame[frame.domain.eq(domain)]
        train = frame[~frame.GlobalID.isin(test.GlobalID)]
        missing = sorted(classes - set(train[LABEL]))
        rows.append(
            dict(
                held_domain=domain,
                training_patches=len(train),
                test_patches=len(test),
                missing_training_classes=";".join(missing),
                eligible=bool(len(train) and len(test) and not missing),
            )
        )
    return pd.DataFrame(rows)


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    source = EVIDENCE / "landsat_exploratory_patch_median_spectra.csv"
    frozen = EVIDENCE / "landsat_hls_analysis_manifest.json"
    expected = json.loads(frozen.read_text())["output_sha256"][
        "nominal_primary/patch_median_reflectance.csv"
    ]
    if sha(source) != expected:
        raise ValueError("Frozen HLS patch medians changed")
    frame, columns = prepare(pd.read_csv(source))
    pairs = separate(frame, columns)
    pairs.to_csv(OUTPUT / "separability.csv", index=False)
    support = domain_support(frame)
    support.to_csv(OUTPUT / "held_region_support.csv", index=False)
    with threadpool_limits(limits=1):
        result = evaluate_identifiability(
            frame[columns],
            frame[LABEL],
            frame.GlobalID,
            folds=5,
            regularization=(1,),
            seed=SEED,
            class_order=CATEGORIES,
        )
    for _, fold in result["memberships"].groupby("fold"):
        assert set(fold[fold.role.eq("train")].identity).isdisjoint(
            fold[fold.role.eq("test")].identity
        )
    for field in [
        "predictions",
        "memberships",
        "class_metrics",
        "metrics",
        "confusion",
    ]:
        result[field].to_csv(
            OUTPUT / f"five_fold_{field}.csv", index=field == "confusion"
        )
    # Exercise the identical public held-domain path; preserve its explicit refusal.
    try:
        evaluate_identifiability(
            frame[columns],
            frame[LABEL],
            frame.GlobalID,
            domains=frame.domain,
            folds=5,
            regularization=(1,),
            seed=SEED,
            class_order=CATEGORIES,
        )
    except ValueError as error:
        if support.eligible.all() or "every class must be supported" not in str(error):
            raise
        domain_status = dict(status="unavailable", reason=str(error))
    else:
        raise ValueError(
            "Current table contract expects unsupported held-region design"
        )
    old_source = SOURCE / "si_numerical_evidence.csv"
    if (
        sha(old_source)
        != json.loads((SOURCE / "manifest.json").read_text())["outputs"][
            old_source.name
        ]
    ):
        raise ValueError("Frozen AOP/drone summary changed")
    with old_source.open() as f:
        data = records(list(csv.DictReader(f)))
    recall = result["class_metrics"].set_index("class").recall
    for row in data:
        row["protocol"] = "matched_five_fold"
        if row["n_unit"] != "patches":
            continue
        category = row["category"]
        selected = pairs[pairs.a.eq(category) | pairs.b.eq(category)]
        value = float(recall[category])
        correct = round(value * row["n"])
        row.update(
            first_recall=value,
            first_display=f"{value:.0%}".replace("%", "") + f" ({correct}/{row['n']})",
            correct_patches=correct,
            supported_pairs=int(selected.p_npc_holm.le(0.05).sum()),
            tested_pairs=int(selected.p_npc.notna().sum()),
            domain="region (unavailable)",
        )
    with (OUTPUT / "table_s1_values.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    (OUTPUT / "table_data.json").write_text(json.dumps(data, indent=2) + "\n")
    identity = dict(
        source=str(source),
        source_sha256=sha(source),
        frozen_manifest_sha256=sha(frozen),
        unchanged_aop_drone_summary_sha256=sha(old_source),
        seed=SEED,
        folds=5,
        permutations=9999,
        minimum_per_class=10,
        domains="region",
        sampling_unit="patch median",
        model="Training-only StandardScaler; balanced logistic C=1; no tuning",
        held_region=domain_status,
        code_sha256={
            str(p.relative_to(ROOT)): sha(p)
            for p in [
                Path(__file__),
                ROOT / "examples/publication_figures/manuscript_pft_evidence.py",
                ROOT / "src/spectralbridge/library_analysis.py",
                ROOT / "src/spectralbridge/pft_method_audit.py",
            ]
        },
        outputs={
            p.name: sha(p)
            for p in OUTPUT.iterdir()
            if p.suffix == ".csv" or p.name == "table_data.json"
        },
    )
    (OUTPUT / "analysis_manifest.json").write_text(
        json.dumps(identity, indent=2) + "\n"
    )
    print(result["class_metrics"].to_string(index=False))
    print(support.to_string(index=False))


if __name__ == "__main__":
    run()
