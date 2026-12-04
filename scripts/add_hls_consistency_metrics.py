"""Enrich the completed frozen cohort without rerunning selection or overwriting it."""

import argparse
import json
from pathlib import Path
import shutil

import pandas as pd

from spectralbridge.hls_homogeneity import diagnose_hls_consistency
from spectralbridge.hls_references import _sha
from spectralbridge.bulk.provenance import write_json_atomic
from hls_cohort_inspection import build_inspection

ROOT = Path(__file__).resolve().parents[1]


def enrich(source, output, pdf, report_python):
    source, output = Path(source).resolve(), Path(output).resolve()
    if source == output:
        raise ValueError("Use a new output directory to preserve the original report")
    if source.parent != output.parent:
        raise ValueError(
            "Source and output must be siblings for manifest-relative paths"
        )
    delivery = json.loads((source / "delivery_manifest.json").read_text())
    for path, expected in delivery["outputs"].items():
        if _sha(path) != expected:
            raise ValueError(f"Original delivery changed: {path}")
    for relative, expected in delivery["images"].items():
        if _sha(source / relative) != expected:
            raise ValueError(f"Original image changed: {relative}")
    ledger = pd.read_csv(source / "pixel_ledger.csv")
    output.mkdir(parents=True, exist_ok=True)
    for name in ["inputs.json", "cohort_comparison.json"]:
        shutil.copy2(source / name, output / name)
    for name in ["screening", "pixel_images"]:
        shutil.copytree(source / name, output / name, dirs_exist_ok=True)
    review_path = output / "human_review_decisions.csv"
    if not review_path.exists():
        shutil.copy2(source / review_path.name, review_path)
    annotated, state = diagnose_hls_consistency(
        ledger, source / "inputs.json", output / "consistency"
    )
    pd.testing.assert_frame_equal(annotated[ledger.columns], ledger)
    for field, relative in [
        ("image_url", "image_path"),
        ("mask_image_url", "mask_image_path"),
    ]:
        annotated[field] = annotated[relative].map(lambda x: (output / x).as_uri())
    summary = json.loads((source / "review_inputs.json").read_text())
    run = json.loads((source / "screening/run.json").read_text())
    build_inspection(
        output,
        summary,
        ledger,
        ledger,
        {},
        run,
        report_python=report_python,
        prepared_ledger=annotated,
        consistency_policy=state["policy"],
        pdf_path=pdf,
    )
    write_json_atomic(
        output / "consistency_enrichment.json",
        dict(
            source=str(source),
            source_ledger_sha256=_sha(source / "pixel_ledger.csv"),
            cells=len(ledger),
            original_fields_preserved=True,
            source_review_sha256=_sha(source / "human_review_decisions.csv"),
            selection_rerun=False,
            consistency_identity=state["identity"],
        ),
    )
    return annotated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=ROOT / "output/landsat_cohort_review_20261203"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "output/landsat_cohort_review_20261203_consistency_v2",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=ROOT
        / "output/pdf/landsat_full_cohort_consistency_inspection_20261203_v2.pdf",
    )
    parser.add_argument("--report-python", required=True)
    args = parser.parse_args()
    enrich(args.source, args.output, args.pdf, args.report_python)


if __name__ == "__main__":
    main()
