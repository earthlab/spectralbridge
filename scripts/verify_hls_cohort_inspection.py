"""Independently verify full-cohort inspection tables, images and PPI counts."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from pyproj import Transformer
import rasterio

from spectralbridge.bulk.provenance import write_json_atomic
from spectralbridge.hls_references import _sha


def projection_oracle(values, iterations, seed, threshold):
    """Independent vectorized oracle; no production PPI helper is called."""
    values = np.asarray(values, dtype=float)
    if len(values) < 2 or not np.any(values != values[0]):
        return np.zeros(len(values), dtype="uint64")
    centered = values - values.mean(axis=0)
    vectors = np.random.Generator(np.random.PCG64(seed)).standard_normal(
        (iterations, values.shape[1])
    )
    vectors /= np.linalg.norm(vectors, axis=1)[:, None]
    counts = np.zeros(len(values), dtype="uint64")
    for start in range(0, iterations, 250):
        projected = centered @ vectors[start : start + 250].T
        low = projected.min(axis=0)
        high = projected.max(axis=0)
        active = high > low
        counts += (
            ((projected <= low + threshold) | (projected >= high - threshold)) & active
        ).sum(axis=1, dtype="uint64")
    return counts


def verify(output):
    output = Path(output).resolve()
    ledger = pd.read_csv(output / "pixel_ledger.csv")
    state = json.loads((output / "screening/run.json").read_text())
    report = json.loads((output / "report_manifest.json").read_text())
    delivery = json.loads((output / "delivery_manifest.json").read_text())
    spec = json.loads((output / "inputs.json").read_text())
    for path, expected in delivery["outputs"].items():
        if _sha(Path(path)) != expected:
            raise ValueError(f"Delivery hash mismatch: {path}")
    for name, expected in state["outputs"].items():
        if _sha(output / "screening" / name) != expected:
            raise ValueError(f"Screening output changed: {name}")
    if (
        _sha(Path(report["pdf"])) != report["pdf_sha256"]
        or _sha(output / "pixel_ledger.csv") != report["ledger_sha256"]
    ):
        raise ValueError("PDF or ledger source changed")
    if ledger.candidate_id.duplicated().any() or len(ledger) != report["pixel_count"]:
        raise ValueError("Pixel ledger identity mismatch")
    if set(ledger.review_id) != set(r["review_id"] for r in report["pixel_pages"]):
        raise ValueError("PDF pixel-page ledger mismatch")
    if ledger.human_review_accepted.any() or ledger.pft_purity_verified.any():
        raise ValueError(
            "This unreviewed delivery cannot claim human or purity approval"
        )
    np.testing.assert_allclose(
        ledger.target_or_tall_fraction
        + ledger.other_or_low_fraction
        + ledger.unknown_fraction,
        1,
        atol=1e-8,
        rtol=0,
    )
    for epsg, rows in ledger.groupby("landsat_epsg"):
        lon, lat = Transformer.from_crs(int(epsg), 4326, always_xy=True).transform(
            rows.easting.to_numpy(), rows.northing.to_numpy()
        )
        np.testing.assert_allclose(lon, rows.centre_longitude, atol=1e-10, rtol=0)
        np.testing.assert_allclose(lat, rows.centre_latitude, atol=1e-10, rtol=0)
    np.testing.assert_allclose(
        ledger.pixel_width_m * ledger.pixel_height_m,
        ledger.pixel_area_m2,
        atol=1e-10,
        rtol=0,
    )
    original_review = (
        Path(__file__).resolve().parents[1]
        / "provenance/landsat-pure-pixels/2026-11-19/team-validation/team_pixel_review.csv"
    )
    original = pd.read_csv(original_review)
    joined = ledger.merge(
        original, on="review_id", validate="one_to_one", suffixes=("", "_old")
    )
    for field in [
        "shift3_min_fraction",
        "shift5_min_fraction",
        "nominal_target_fraction",
        "source_kernel_target_fraction",
    ]:
        np.testing.assert_allclose(
            joined[field], joined[field + "_old"], atol=1e-8, rtol=0
        )
    for index, (name, expected) in enumerate(delivery["images"].items(), 1):
        path = output / name
        if _sha(path) != expected:
            raise ValueError(f"Image content changed: {name}")
        with Image.open(path) as image:
            if image.size != (450, 450):
                raise ValueError("Incorrect individual inspection image size")
            image.verify()
        if index % 500 == 0:
            print(f"Image integrity {index}/{len(delivery['images'])}", flush=True)
    background = pd.read_csv(output / "screening/ppi_background_scores.csv")
    config = state["ppi_config"]
    results = []
    for item in spec["granules"]:
        rows = background.loc[background.hls_item_id.eq(item["id"])]
        columns = []
        for band in [f"B{i}" for i in range(1, 8)]:
            with rasterio.open((output / item["bands"][band]).resolve()) as src:
                values = np.asarray(
                    [x[0] for x in src.sample(zip(rows.easting, rows.northing))],
                    dtype=float,
                )
                columns.append(np.where(values == -9999, np.nan, values * 0.0001))
        matrix = np.asarray(columns).T
        if not np.isfinite(matrix).all():
            raise ValueError("PPI background contains missing bands")
        counts = projection_oracle(
            matrix, config["iterations"], config["seed"], config["threshold"]
        )
        np.testing.assert_array_equal(counts, rows.ppi_extreme_count.to_numpy())
        results.append(
            dict(
                hls_item_id=item["id"],
                background_pixels=len(rows),
                projection_count=config["iterations"],
                independent_counts="PASS",
            )
        )
        print(f"Independent PPI {item['id']}: {len(rows)} pixels PASS", flush=True)
    matched = ledger.merge(
        background,
        on=["candidate_id", "aerial_year", "hls_item_id"],
        validate="one_to_one",
        suffixes=("", "_background"),
    )
    if len(matched) != len(ledger):
        raise ValueError("Candidate PPI scores absent from background")
    np.testing.assert_array_equal(
        matched.ppi_extreme_count, matched.ppi_extreme_count_background
    )
    result = dict(
        status="PASS",
        cells=len(ledger),
        images=len(delivery["images"]),
        pdf_pages=report["pages"],
        unique_pdf_pixel_ids=report["pixel_count"],
        composition_partitions="PASS",
        projection_and_area="PASS",
        old_cover_and_shift_reproduction="PASS",
        image_integrity="PASS",
        independent_ppi=results,
        ppi_nonzero_candidates=int(ledger.ppi_extreme_count.gt(0).sum()),
        human_accepted_cells=0,
        verifier_sha256=_sha(Path(__file__)),
        biological_purity_validated=False,
    )
    write_json_atomic(output / "verification.json", result)
    print(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    verify(args.input)


if __name__ == "__main__":
    main()
