"""Run local HLS reference screening from frozen, explicit inputs.

Run ``python -m spectralbridge.hls_references --help``. No AI service, catalogue
search, biological interpretation or spectral-based reference selection occurs.
"""

import argparse
from contextlib import ExitStack
from datetime import date
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from shapely import box
from shapely.geometry import shape

from spectralbridge.bulk.provenance import (
    signature_sha256,
    write_json_atomic,
    write_text_atomic,
)
from spectralbridge.hls_reference_review import apply_review, proposals, export_template
from spectralbridge.hls_ppi import PPIConfig, diagnose_hls_ppi
from spectralbridge.hls_reference_screening import (
    fmask_clear,
    photo_fraction,
    scale_hls,
    source_kernel,
    structural_fraction,
)

BANDS = [f"B{i}" for i in range(1, 8)]
POLICY = {
    "product": "HLS L30 v2 NBAR",
    "nominal_cover_threshold": 0.95,
    "structural_height_m": 5,
    "seasonal_window_days": 21,
    "aerial_max_gap_days": 45,
    "context_pixels": 5,
    "source_support": "unweighted 4x4 native source bounding area; sensitivity only",
    "labels": "supplied provisional interpretations; not independently validated",
}


def _sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load(manifest):
    manifest = Path(manifest).resolve()
    spec = json.loads(manifest.read_text())
    if (
        set(spec) != {"schema_version", "references", "granules"}
        or spec["schema_version"] != 1
    ):
        raise ValueError("Expected schema_version 1, references and granules")
    if not spec["references"] or not spec["granules"]:
        raise ValueError("Supply nonempty references and granules")
    inputs = {str(manifest): _sha(manifest)}
    for collection, identity in [("references", "reference_id"), ("granules", "id")]:
        ids = [item[identity] for item in spec[collection]]
        if len(set(ids)) != len(ids):
            raise ValueError(f"Duplicate {identity}")
    for ref in spec["references"]:
        epsg = ref["epsg"]
        if not (32601 <= epsg <= 32660 or 32701 <= epsg <= 32760):
            raise ValueError("References require a projected UTM EPSG")
        if (
            not ref["category"]
            or not ref["patch_group_id"]
            or not ref["reference_source"]
        ):
            raise ValueError("Supply category, patch_group_id and reference_source")
        date.fromisoformat(ref["aerial_date"])
        date.fromisoformat(ref["seasonal_anchor"])
        if ("target_geometry" in ref) == ("structural_array" in ref):
            raise ValueError("Supply exactly one target_geometry or structural_array")
        if "target_geometry" in ref:
            geometry = shape(ref["target_geometry"])
            if (
                geometry.geom_type not in {"Polygon", "MultiPolygon"}
                or geometry.is_empty
                or not geometry.is_valid
            ):
                raise ValueError("Target geometry must be a valid projected polygon")
        else:
            if not ref.get("structural_date") or not ref.get("structural_project"):
                raise ValueError(
                    "Structural references require date and project provenance"
                )
    for item in spec["granules"]:
        date.fromisoformat(item["date"])
        if set(item["bands"]) != set(BANDS):
            raise ValueError("Supply exactly B1 through B7")
    for item in spec["granules"]:
        for key, value in [("fmask", item["fmask"]), *item["bands"].items()]:
            path = (manifest.parent / value).resolve()
            inputs[str(path)] = _sha(path)
            if key == "fmask":
                item[key] = str(path)
            else:
                item["bands"][key] = str(path)
    for ref in spec["references"]:
        if "structural_array" in ref:
            path = (manifest.parent / ref["structural_array"]).resolve()
            inputs[str(path)] = _sha(path)
            ref["structural_array"] = str(path)
    for ref in spec["references"]:
        ref["reference_sha256"] = signature_sha256(
            dict(
                reference=ref,
                structural_sha256=inputs.get(ref.get("structural_array")),
            )
        )
    return spec, inputs


def _cells(ref, transform):
    """Whole cells inside the historical 240 m reference context."""
    x, y = ref["easting"], ref["northing"]
    c0 = int(np.ceil((x - 120 - transform.c) / 30))
    c1 = int(np.floor((x + 120 - transform.c) / 30))
    r0 = int(np.ceil((transform.f - y - 120) / 30))
    r1 = int(np.floor((transform.f - y + 120) / 30))
    grid = None
    if "structural_array" in ref:
        grid = np.load(ref["structural_array"], mmap_mode="r", allow_pickle=False)
        if grid.shape != (240, 240):
            raise ValueError(
                "Structural array must be a south-up 240x240 grid of 1 m bins"
            )
    target = shape(ref["target_geometry"]) if grid is None else None
    for row in range(r0, r1):
        for col in range(c0, c1):
            cx, cy = transform * (col + 0.5, row + 0.5)
            cell = box(cx - 15, cy - 15, cx + 15, cy + 15)
            support = source_kernel(cx, cy, ref)
            if grid is None:
                nominal, source = (
                    photo_fraction(target, cell),
                    photo_fraction(target, support),
                )
            else:
                nominal = structural_fraction(grid, cell, ref)[0]
                source = structural_fraction(grid, support, ref)[0]
            yield dict(
                candidate_id=f"hls-epsg{ref['epsg']}-e{cx:.0f}-n{cy:.0f}",
                reference_id=ref["reference_id"],
                patch_group_id=ref["patch_group_id"],
                researcher_category=ref["category"],
                easting=cx,
                northing=cy,
                epsg=ref["epsg"],
                aerial_year=int(ref["aerial_date"][:4]),
                hls_row=row,
                hls_col=col,
                nominal_target_fraction=nominal,
                source_kernel_target_fraction=source,
                nominal_95pct=nominal >= 0.95 - 1e-12,
                strict_support_95pct=source >= 0.95 - 1e-12,
                pft_purity_verified=False,
                reference_source=ref["reference_source"],
                original_description=ref.get("interpretation", ""),
                aerial_date=ref["aerial_date"],
                footprint_wkt=cell.wkt,
                proposal_sha256=signature_sha256(
                    dict(
                        reference_sha256=ref["reference_sha256"],
                        epsg=ref["epsg"],
                        easting=cx,
                        northing=cy,
                        aerial_year=int(ref["aerial_date"][:4]),
                        nominal=nominal,
                        source_support=source,
                    )
                ),
                reference_basis="dated_photo_cover"
                if grid is None
                else "older_lidar_structure_and_provisional_evergreen_identity",
            )


def _audit(ref, cell, item, qa):
    row, col = cell["hls_row"], cell["hls_col"]
    inside = 2 <= row < qa.height - 2 and 2 <= col < qa.width - 2
    q, context = 255, False
    if inside:
        window = qa.read(1, window=Window(col - 2, row - 2, 5, 5))
        q = int(window[2, 2])
        context = bool(((window != 255) & ((window & 63) == 0)).all())
    clear, aerosol = fmask_clear(q)
    observed, photo = (
        date.fromisoformat(item["date"]),
        date.fromisoformat(ref["aerial_date"]),
    )
    anchor = date.fromisoformat(ref["seasonal_anchor"]).replace(year=photo.year)
    gap, offset = abs((observed - photo).days), abs((observed - anchor).days)
    reasons = []
    for passed, reason in [
        (cell["nominal_95pct"], "cover"),
        (bool(clear), "core_qa"),
        (context, "context_qa"),
        (observed.year == photo.year and gap <= 45, "reference_date"),
        (offset <= 21, "season"),
    ]:
        if not passed:
            reasons.append(reason)
    return cell | dict(
        hls_item_id=item["id"],
        acquisition_date=item["date"],
        fmask=q,
        aerosol_level=int(aerosol),
        aerosol_climatology=int(aerosol) == 0,
        aerial_gap_days=gap,
        season_offset_days=offset,
        core_qa_clear=bool(clear),
        context_150m_clear=context,
        eligible_observation=not reasons,
        rejection_reasons=";".join(reasons),
    )


def _read_spectra(item, rows):
    """Sample seven decoded bands using the same strict QA-grid contract."""
    values = np.empty((len(rows), len(BANDS)), dtype=float)
    with ExitStack() as stack:
        qa = stack.enter_context(rasterio.open(item["fmask"]))
        for index, band in enumerate(BANDS):
            src = stack.enter_context(rasterio.open(item["bands"][band]))
            if (
                src.crs != qa.crs
                or src.transform != qa.transform
                or src.shape != qa.shape
                or src.nodata != -9999
                or src.count != 1
            ):
                raise ValueError("HLS band and QA grids/fill differ")
            samples = [v[0] for v in src.sample(zip(rows.easting, rows.northing))]
            values[:, index] = scale_hls(samples)
    return values


def run(manifest, output, review_decisions=None, ppi_config=None):
    """Screen frozen local inputs; return a content-verified completed-run manifest."""
    ppi_config = ppi_config or PPIConfig()
    ppi_config.validate()
    spec, inputs = _load(manifest)
    if review_decisions is not None:
        review_decisions = Path(review_decisions).resolve()
        inputs[str(review_decisions)] = _sha(review_decisions)
    output = Path(output).resolve()
    if any(path == output or output in path.parents for path in map(Path, inputs)):
        raise ValueError("Output must not contain source inputs")
    code = {
        p.name: _sha(p)
        for p in [
            Path(__file__),
            Path(__file__).with_name("hls_reference_screening.py"),
            Path(__file__).with_name("hls_reference_review.py"),
            Path(__file__).with_name("hls_ppi.py"),
        ]
    }
    identity = signature_sha256(
        dict(inputs=inputs, code=code, policy=POLICY, ppi=vars(ppi_config))
    )
    output.mkdir(parents=True, exist_ok=True)
    state = output / "run.json"
    if state.exists():
        saved = json.loads(state.read_text())
        if saved["identity"] != identity:
            raise ValueError(
                "Inputs/code/policy changed; choose a new output directory"
            )
        if saved.get("complete") and all(
            (output / p).is_file() and _sha(output / p) == h
            for p, h in saved["outputs"].items()
        ):
            print("Reusing verified completed HLS reference run", flush=True)
            return saved
    elif any(output.iterdir()):
        raise ValueError("Output directory must be empty or belong to this workflow")
    state_data = dict(
        identity=identity,
        inputs=inputs,
        code=code,
        policy=POLICY,
        ppi_config=vars(ppi_config),
        complete=False,
    )
    write_json_atomic(state, state_data)
    audit_rows, layouts = [], {}
    for index, item in enumerate(spec["granules"], 1):
        print(f"HLS granule {index}/{len(spec['granules'])}: {item['id']}", flush=True)
        checkpoint = output / f"granule-{index:05d}.json"
        if checkpoint.exists():
            try:
                cached = json.loads(checkpoint.read_text())
                if (
                    cached["identity"] == identity
                    and cached["granule_id"] == item["id"]
                    and signature_sha256(cached["records"]) == cached["records_sha256"]
                ):
                    audit_rows.extend(cached["records"])
                    phase = tuple(cached["phase"])
                    epsg = cached["epsg"]
                    if layouts.setdefault(epsg, phase) != phase:
                        raise ValueError("Inconsistent HLS lattice phases")
                    print("  Reusing verified granule QA checkpoint", flush=True)
                    continue
            except (KeyError, json.JSONDecodeError):
                pass
        granule_rows = []
        with rasterio.open(item["fmask"]) as qa:
            t = qa.transform
            if (
                qa.crs is None
                or qa.nodata != 255
                or qa.count != 1
                or qa.dtypes[0] != "uint8"
                or (t.a, t.b, t.d, t.e) != (30, 0, 0, -30)
            ):
                raise ValueError("Unexpected HLS Fmask grid/fill/type")
            epsg = qa.crs.to_epsg()
            phase = (t.c % 30, t.f % 30)
            if layouts.setdefault(epsg, phase) != phase:
                raise ValueError("Inconsistent HLS lattice phases")
            for ref in spec["references"]:
                if ref["epsg"] == epsg:
                    for cell in _cells(ref, t):
                        granule_rows.append(_audit(ref, cell, item, qa))
        write_json_atomic(
            checkpoint,
            dict(
                identity=identity,
                granule_id=item["id"],
                epsg=epsg,
                phase=phase,
                records=granule_rows,
                records_sha256=signature_sha256(granule_rows),
            ),
        )
        audit_rows.extend(granule_rows)
    if not audit_rows:
        raise ValueError("No reference/granule CRS matches")
    audit = pd.DataFrame(audit_rows, columns=sorted(audit_rows[0]))
    keys = ["candidate_id", "aerial_year"]
    nominal = audit.loc[audit.nominal_95pct].copy()
    conflicts = nominal.groupby(keys).researcher_category.nunique()
    bad = set(conflicts[conflicts > 1].index)
    # Resolve cover identities before scene QA, as in the historical workflow.
    preferred = nominal.sort_values(
        ["source_kernel_target_fraction", "nominal_target_fraction", "reference_id"],
        ascending=[False, False, True],
        kind="stable",
    ).drop_duplicates(keys)
    preferred_ids = set(
        zip(preferred.candidate_id, preferred.aerial_year, preferred.reference_id)
    )
    for index, row in audit.iterrows():
        reason = None
        if (row.candidate_id, row.aerial_year) in bad:
            reason = "conflicting_reference_labels"
        elif (
            row.nominal_95pct
            and (row.candidate_id, row.aerial_year, row.reference_id)
            not in preferred_ids
        ):
            reason = "duplicate_reference"
        if reason:
            audit.loc[index, "eligible_observation"] = False
            prior = audit.loc[index, "rejection_reasons"]
            audit.loc[index, "rejection_reasons"] = ";".join(
                filter(None, [prior, reason])
            )
    eligible = audit.loc[audit.eligible_observation].copy()
    chosen = (
        eligible.sort_values(
            [
                "aerosol_climatology",
                "season_offset_days",
                "aerial_gap_days",
                "hls_item_id",
            ],
            kind="stable",
        )
        .drop_duplicates(keys)
        .copy()
    )
    for band in BANDS:
        chosen[band] = np.nan
    for item in spec["granules"]:
        rows = chosen.loc[chosen.hls_item_id.eq(item["id"])]
        if rows.empty:
            continue
        chosen.loc[rows.index, BANDS] = _read_spectra(item, rows)
    chosen["all_bands_finite"] = np.isfinite(chosen[BANDS]).all(axis=1)
    selected = chosen.loc[chosen.all_bands_finite].copy()
    selected["product"] = POLICY["product"]
    template = proposals(selected)
    selected = apply_review(selected, review_decisions)
    selected, ppi_tables, ppi_policy = diagnose_hls_ppi(
        selected,
        audit,
        spec["granules"],
        ppi_config,
        _read_spectra,
        output,
        identity,
    )
    tables = {
        "human_review_proposals.csv": template,
        "human_review_audit.csv": selected[
            [
                "candidate_id",
                "aerial_year",
                "reference_id",
                "proposal_sha256",
                "human_review_accepted",
                "review_decision",
                "review_reviewer",
                "review_reviewed_on",
                "review_notes",
                "review_suggested_category",
            ]
        ],
        "hls_l30_human_accepted_95pct_observations.csv": selected.loc[
            selected.human_review_accepted
        ],
        "hls_qa_audit.csv": audit,
        "selected_observation_audit.csv": chosen,
        "hls_l30_nominal_95pct_observations.csv": selected,
        "hls_l30_strict_source_support_95pct_observations.csv": selected.loc[
            selected.strict_support_95pct
        ],
    }
    tables.update(ppi_tables)
    # Verify sources did not change during the run before declaring completion.
    if any(_sha(p) != h for p, h in inputs.items()):
        raise ValueError("Source inputs changed during screening")
    for name, table in tables.items():
        write_text_atomic(output / name, table.to_csv(index=False))
    result = state_data | dict(
        complete=True,
        outputs={name: _sha(output / name) for name in tables},
        retained_cells=len(selected),
        human_accepted_cells=int(selected.human_review_accepted.sum()),
        review_decisions_supplied=review_decisions is not None,
        ppi_policy=ppi_policy,
    )
    write_json_atomic(state, result)
    print(f"Completed: {len(selected)} nominal high-cover cells", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--review-decisions",
        type=Path,
        help="Human-edited review CSV; changed reviews require a new output",
    )
    parser.add_argument(
        "--review-template",
        type=Path,
        help="Export a blank human review CSV; never overwrite an existing file",
    )
    parser.add_argument("--ppi-iterations", type=int, default=10000)
    parser.add_argument("--ppi-seed", type=int, default=0)
    parser.add_argument(
        "--ppi-threshold",
        type=float,
        default=0.0,
        help="Absolute extreme-distance threshold in fractional reflectance units",
    )
    args = parser.parse_args()
    run(
        args.manifest,
        args.output,
        review_decisions=args.review_decisions,
        ppi_config=PPIConfig(
            iterations=args.ppi_iterations,
            seed=args.ppi_seed,
            threshold=args.ppi_threshold,
        ),
    )
    if args.review_template:
        export_template(args.output, args.review_template)


if __name__ == "__main__":
    main()
