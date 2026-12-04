"""Rerun the frozen HLS cohort without new interpretation or source selection.

Stages original HLS COG windows, exports explicit saved reference inputs, runs
shared screening/PPI and prepares the complete pixel inspection deliverables.
Network access is needed only to stage missing HLS windows. No AI service runs.
"""

import argparse
import importlib
import json
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window, from_bounds, intersection
from shapely.geometry import mapping

from spectralbridge.bulk.provenance import signature_sha256, write_json_atomic
from spectralbridge.hls_references import _sha, run
from spectralbridge.hls_ppi import PPIConfig

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "provenance/landsat-pure-pixels/2026-11-19/team-validation"
COHORT = (
    ROOT
    / "provenance/landsat-pure-pixels/2026-11-18/expanded-search/round-2/power-directed-expansion/review-batch-2/hls-combined"
)


def source_path(value, root=ROOT):
    path = Path(value)
    if path.exists():
        return path.resolve()
    marker = "/spectralbridge/"
    relative = value.split(marker, 1)[-1] if marker in value else value
    return (root / relative).resolve()


def frozen_sources(review_path=REVIEW / "review_manifest.json"):
    """Verify the archived evidence before exporting any reference proposals."""
    manifest = json.loads(Path(review_path).read_text())
    sources = {}
    for index, (name, expected) in enumerate(manifest["sources"].items(), 1):
        path = source_path(name)
        if not path.is_file() or _sha(path) != expected:
            raise ValueError(f"Archived evidence missing or changed: {path}")
        sources[str(path)] = expected
        if index % 25 == 0:
            print(
                f"Archive verification {index}/{len(manifest['sources'])}", flush=True
            )
    return manifest, sources


def normalize_geometry(geometry):
    """Normalize serialization defects without changing measured polygon area."""
    if geometry.is_valid and geometry.geom_type in {"Polygon", "MultiPolygon"}:
        return geometry, {"method": "unchanged", "area_change_m2": 0.0}
    result = geometry.buffer(0)
    delta = float(result.area - geometry.area)
    if result.is_empty or not result.is_valid or abs(delta) > 1e-6:
        raise ValueError(
            "Archived geometry needs scientific revision; area-preserving normalization failed"
        )
    return result, {
        "method": "zero-width topology normalization; area-preserving",
        "area_change_m2": delta,
    }


def archive_references(manifest, output):
    """Use saved geometries and lidar arrays, never fresh image interpretation."""
    directory = ROOT / "examples/publication_figures"
    sys.path.insert(0, str(directory))
    try:
        review = importlib.import_module("prepare_landsat_pixel_review")
    finally:
        sys.path.remove(str(directory))
    obs, covers, qa, geometries, policies, _ = review.load_sources()
    contexts = {c["context_patch_id"]: c for c in manifest["contexts"]}
    references = []
    for key in sorted(contexts):
        context = contexts[key]
        group = obs.loc[obs.context_patch_id.eq(key)]
        first = group.iloc[0]
        meta = context["meta"]
        ref = dict(
            reference_id=key,
            category=context["target"],
            patch_group_id=first.patch_group_id,
            region=context["region"],
            reference_source=meta["naip_id"],
            interpretation=context["interpretation"],
            source_image_sha256=meta["image_sha256"],
            epsg=int(meta["landsat_epsg"]),
            easting=float(meta["easting"]),
            northing=float(meta["northing"]),
            aerial_date=meta["naip_datetime"][:10],
            seasonal_anchor=meta["scene_datetime"][:10],
        )
        if context["structural"]:
            project = first.structural_project
            candidates = [
                review.ROUND / "evergreen-pointcloud" / f"{key}-{project}.npy",
                review.POWER / "pointcloud-cascades" / f"{key}-{project}.npy",
            ]
            path = next(p for p in candidates if p.exists())
            intervals = context["structural_metadata"]["source_intervals"]
            ref.update(
                structural_array=os.path.relpath(path, output),
                structural_project=project,
                structural_date=max(
                    x.get("end_datetime") or x.get("datetime") for x in intervals
                )[:10],
            )
        else:
            target, normalization = normalize_geometry(geometries[key]["target"])
            ref["target_geometry"] = mapping(target)
            ref["geometry_normalization"] = normalization
        references.append(ref)
    return references, obs, covers, qa, geometries


def context_windows(src, references, margin=195):
    """Bound each read to a reference context plus its QA halo."""
    result = []
    for ref in references:
        if src.crs.to_epsg() != ref["epsg"]:
            continue
        x, y = ref["easting"], ref["northing"]
        raw = from_bounds(x - margin, y - margin, x + margin, y + margin, src.transform)
        window = Window(
            int(np.floor(raw.col_off)),
            int(np.floor(raw.row_off)),
            int(np.ceil(raw.col_off + raw.width)) - int(np.floor(raw.col_off)),
            int(np.ceil(raw.row_off + raw.height)) - int(np.floor(raw.row_off)),
        )
        if (
            window.col_off >= src.width
            or window.row_off >= src.height
            or window.col_off + window.width <= 0
            or window.row_off + window.height <= 0
        ):
            continue
        window = intersection(window, Window(0, 0, src.width, src.height))
        record = [
            int(window.col_off),
            int(window.row_off),
            int(window.width),
            int(window.height),
        ]
        if record not in result:
            result.append(record)
    return result


def stage_asset(item, band, references, cache, opener=None):
    """Create a sparse, native-grid snapshot; unwritten pixels remain source fill."""
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"{item['id']}.{band}.tif"
    meta_path = target.with_suffix(".source.json")
    identity = signature_sha256(
        dict(
            item=item,
            band=band,
            contexts=[
                {k: r[k] for k in ["reference_id", "epsg", "easting", "northing"]}
                for r in references
            ],
            staging_contract=1,
            margin_m=195,
        )
    )
    if target.exists() and meta_path.exists():
        saved = json.loads(meta_path.read_text())
        if saved.get("identity") == identity and _sha(target) == saved.get("sha256"):
            print(f"  Reusing verified {band}", flush=True)
            return target
    if opener is None:
        import planetary_computer

        def opener(asset):
            return rasterio.open(planetary_computer.sign(asset))

    temporary = target.with_suffix(".partial.tif")
    href = item["assets"][band]["href"]
    with rasterio.Env(
        GDAL_HTTP_TIMEOUT=30,
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        GDAL_HTTP_MAX_RETRY=2,
    ):
        with opener(href) as src:
            expected = 255 if band == "Fmask" else -9999
            if src.nodata != expected or src.count != 1 or src.res != (30, 30):
                raise ValueError("Unexpected raw HLS source contract")
            windows = context_windows(src, references)
            if not windows:
                raise ValueError(f"No source support for {item['id']}")
            profile = dict(
                driver="GTiff",
                height=src.height,
                width=src.width,
                count=1,
                dtype=src.dtypes[0],
                crs=src.crs,
                transform=src.transform,
                nodata=src.nodata,
                tiled=True,
                blockxsize=128,
                blockysize=128,
                compress="deflate",
                SPARSE_OK=True,
            )
            print(f"  Reading {band}: {len(windows)} bounded windows", flush=True)
            with rasterio.open(temporary, "w", **profile) as dst:
                for record in windows:
                    window = Window(*record)
                    dst.write(src.read(1, window=window), 1, window=window)
            source = dict(
                crs=str(src.crs),
                transform=list(src.transform),
                shape=list(src.shape),
                nodata=src.nodata,
            )
    temporary.replace(target)
    write_json_atomic(
        meta_path,
        dict(
            identity=identity,
            sha256=_sha(target),
            source_item_id=item["id"],
            band=band,
            source_href=href.split("?")[0],
            native_grid=source,
            copied_windows=windows,
            outside_windows="source fill; not a full-scene download",
            code_sha256=_sha(Path(__file__)),
        ),
    )
    return target


def export_manifest(output, cache):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    saved_review, sources = frozen_sources()
    references, obs, covers, qa, geometries = archive_references(saved_review, output)
    needed = set(obs.hls_item_id)
    items = {}
    for path in sorted(COHORT.glob("*-catalogue.json")):
        for item in json.loads(path.read_text())["features"]:
            if item["id"] in needed:
                if item["id"] in items and items[item["id"]] != item:
                    # Cached regional responses can differ in non-scientific links.
                    for key in [
                        "B01",
                        "B02",
                        "B03",
                        "B04",
                        "B05",
                        "B06",
                        "B07",
                        "Fmask",
                    ]:
                        if (
                            items[item["id"]]["assets"][key]["href"]
                            != item["assets"][key]["href"]
                        ):
                            raise ValueError(
                                "Conflicting archived HLS asset identities"
                            )
                items[item["id"]] = item
        sources[str(path)] = _sha(path)
    if set(items) != needed:
        raise ValueError("Missing original granule catalogue identities")
    granules = []
    for index, item_id in enumerate(sorted(items), 1):
        item = items[item_id]
        print(f"HLS source {index}/{len(items)}: {item_id}", flush=True)
        staged = {
            band: stage_asset(item, band, references, cache)
            for band in ["Fmask"] + [f"B{i:02}" for i in range(1, 8)]
        }
        granules.append(
            dict(
                id=item_id,
                date=item["properties"]["datetime"][:10],
                fmask=os.path.relpath(staged["Fmask"], output),
                bands={
                    f"B{i}": os.path.relpath(staged[f"B{i:02}"], output)
                    for i in range(1, 8)
                },
            )
        )
    payload = dict(schema_version=1, references=references, granules=granules)
    path = output / "inputs.json"
    if not path.exists() or json.loads(path.read_text()) != payload:
        write_json_atomic(path, payload)
    write_json_atomic(
        output / "archive_inputs.json",
        dict(
            sources=sources,
            review_manifest=str(REVIEW / "review_manifest.json"),
            original_cohort_count=len(obs),
            context_count=len(references),
            selected_granules=sorted(needed),
            scope="Frozen retained contexts and original selected granules; no new temporal/source search. Original full candidate-date audit is retained separately.",
            code_sha256=_sha(Path(__file__)),
        ),
    )
    return path, saved_review, obs, covers, qa, geometries


def compare_cohort(original, selected):
    """Fail on changed membership/source identity; report exact numeric residuals."""
    keys = ["candidate_id", "aerial_year"]
    joined = original.merge(
        selected,
        on=keys,
        how="outer",
        suffixes=("_old", "_new"),
        indicator=True,
        validate="one_to_one",
    )
    if not joined["_merge"].eq("both").all():
        delta = joined.loc[~joined["_merge"].eq("both"), keys + ["_merge"]]
        raise ValueError(
            f"Frozen cohort membership changed: {delta.head(10).to_dict('records')}"
        )
    if not joined.hls_item_id_old.eq(joined.hls_item_id_new).all():
        raise ValueError("Selected HLS acquisition changed")
    residuals = {
        column: float(np.abs(joined[column + "_old"] - joined[column + "_new"]).max())
        for column in ["nominal_target_fraction", "source_kernel_target_fraction"]
        + [f"B{i}" for i in range(1, 8)]
    }
    if any(value > 1e-8 for value in residuals.values()):
        raise ValueError(f"Original cohort numerical mismatch: {residuals}")
    return dict(
        membership="PASS",
        acquisition_identity="PASS",
        cells=len(joined),
        maximum_absolute_residuals=residuals,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "output/landsat_cohort_review_20261203"
    )
    parser.add_argument(
        "--cache",
        type=Path,
        default=ROOT / "archive/local/landsat-cohort-rerun-20261203",
    )
    parser.add_argument("--stage-only", action="store_true")
    parser.add_argument("--ppi-iterations", type=int, default=10000)
    parser.add_argument("--report-python", type=Path)
    args = parser.parse_args()
    path, review, obs, covers, qa, geometries = export_manifest(args.output, args.cache)
    if args.stage_only:
        return
    result = run(
        path,
        args.output / "screening",
        ppi_config=PPIConfig(iterations=args.ppi_iterations),
    )
    selected = pd.read_csv(
        args.output / "screening/hls_l30_nominal_95pct_observations.csv"
    )
    comparison = compare_cohort(obs, selected)
    write_json_atomic(args.output / "cohort_comparison.json", comparison)
    from hls_cohort_inspection import build_inspection

    build_inspection(
        args.output, review, obs, selected, geometries, result, args.report_python
    )


if __name__ == "__main__":
    main()
