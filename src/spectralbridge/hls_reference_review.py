"""Explicit human review records for AI-assisted HLS reference proposals.

Reviewer identity and decisions are supplied by people; this module neither
creates approvals nor treats visual acceptance as measured material purity.
"""

from datetime import date
import math
from pathlib import Path

import pandas as pd

KEYS = ["candidate_id", "aerial_year", "reference_id", "proposal_sha256"]
EVIDENCE = [
    "researcher_category",
    "original_description",
    "reference_source",
    "reference_basis",
    "aerial_date",
    "easting",
    "northing",
    "epsg",
    "footprint_wkt",
    "nominal_target_fraction",
    "source_kernel_target_fraction",
]
DECISIONS = ["decision", "reviewer", "reviewed_on", "notes", "suggested_category"]


def proposals(table):
    """Build an editable template; every decision starts pending."""
    result = table[KEYS + EVIDENCE].copy()
    result["decision"] = "pending"
    for column in DECISIONS[1:]:
        result[column] = ""
    return result


def apply_review(table, review_path=None):
    """Validate recorded decisions against exact current proposals; never relabel."""
    result = table.copy()
    result["review_decision"] = "pending"
    result["human_review_accepted"] = False
    for column in DECISIONS[1:]:
        result[f"review_{column}"] = ""
    if review_path is None:
        return result
    review = pd.read_csv(review_path, dtype=str, keep_default_na=False)
    required = set(KEYS + EVIDENCE + DECISIONS)
    if not required.issubset(review.columns):
        raise ValueError("Review table is missing template columns")
    if review.proposal_sha256.duplicated().any():
        raise ValueError("Duplicate human review proposals")
    current = proposals(table).astype(str).set_index("proposal_sha256")
    positions = dict(zip(table.proposal_sha256, table.index))
    for record in review.to_dict("records"):
        token = record["proposal_sha256"]
        if token not in current.index:
            raise ValueError(
                "Stale or unknown human review proposal; export a new template"
            )
        expected = current.loc[token]
        for column in KEYS[:-1] + EVIDENCE:
            # Numeric CSV serialization may vary in its last decimal digits.
            if column in {
                "easting",
                "northing",
                "nominal_target_fraction",
                "source_kernel_target_fraction",
            }:
                try:
                    matches = math.isclose(
                        float(record[column]),
                        float(expected[column]),
                        rel_tol=0,
                        abs_tol=1e-12,
                    )
                except ValueError:
                    matches = False
            else:
                matches = record[column] == expected[column]
            if not matches:
                raise ValueError(
                    f"Review evidence changed: {column}; create a revised reference version"
                )
        decision = record["decision"]
        if decision not in {"pending", "accept", "reject", "revise"}:
            raise ValueError(
                "Review decision must be pending, accept, reject or revise"
            )
        if decision != "pending":
            if not record["reviewer"].strip() or not record["reviewed_on"].strip():
                raise ValueError(
                    "Completed human decisions require reviewer and reviewed_on"
                )
            if (
                date.fromisoformat(record["reviewed_on"]).isoformat()
                != record["reviewed_on"]
            ):
                raise ValueError("reviewed_on must use YYYY-MM-DD")
        if decision in {"reject", "revise"} and not record["notes"].strip():
            raise ValueError("Rejected/revised proposals require explanatory notes")
        if decision == "accept" and record["suggested_category"].strip():
            raise ValueError(
                "Category revisions require revise, a new reference version and fresh review"
            )
        index = positions[token]
        result.loc[index, "review_decision"] = decision
        result.loc[index, "human_review_accepted"] = decision == "accept"
        for column in DECISIONS[1:]:
            result.loc[index, f"review_{column}"] = record[column]
    return result


def export_template(run_directory, destination):
    """Copy the verified run's blank template without overwriting reviewer work."""
    import json
    from spectralbridge.hls_references import _sha

    run_directory, destination = Path(run_directory), Path(destination)
    state = json.loads((run_directory / "run.json").read_text())
    name = "human_review_proposals.csv"
    source = run_directory / name
    if not state.get("complete") or _sha(source) != state["outputs"][name]:
        raise ValueError(
            "Review templates require verified completed screening outputs"
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as stream:
        stream.write(source.read_text())
    return destination
