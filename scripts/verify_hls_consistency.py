"""Independent arithmetic oracle for the delivered local/patch consistency metrics."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

from spectralbridge.bulk.provenance import write_json_atomic
from spectralbridge.hls_references import _sha


def verify(output):
    output = Path(output).resolve()
    table = pd.read_csv(output / "pixel_ledger.csv")
    manifest = output / "inputs.json"
    spec = json.loads(manifest.read_text())
    bands = [f"B{i}" for i in range(1, 8)]
    count = 0
    for item in spec["granules"]:
        rows = table[table.hls_item_id.eq(item["id"])]
        with rasterio.open(manifest.parent / item["fmask"]) as qa:
            handles = [rasterio.open(manifest.parent / item["bands"][b]) for b in bands]
            try:
                for row in rows.itertuples():
                    r, c = qa.index(row.easting, row.northing)
                    win = Window(c - 2, r - 2, 5, 5)
                    q = qa.read(1, window=win)
                    raw = np.stack([h.read(1, window=win) for h in handles], axis=-1)
                    valid = (
                        (q != 255)
                        & ((q & 63) == 0)
                        & ((q >> 6) != 3)
                        & (raw != -9999).all(axis=-1)
                    )
                    values = raw.astype(float) * 0.0001
                    weights = np.array(
                        [
                            [
                                math.exp(-((i - 2) ** 2 + (j - 2) ** 2) / 2)
                                for j in range(5)
                            ]
                            for i in range(5)
                        ]
                    )
                    original_sum = weights.sum()
                    weights *= valid
                    n = int(valid.sum()) - 1
                    assert n == row.local_neighbor_count
                    np.testing.assert_allclose(
                        weights.sum() / original_sum,
                        row.local_valid_weight_fraction,
                        atol=1e-12,
                    )
                    if n:
                        ref = (
                            sum(
                                weights[i, j] * values[i, j]
                                for i in range(5)
                                for j in range(5)
                            )
                            / weights.sum()
                        )
                        x = values[2, 2]
                        rms = math.sqrt(sum((x - ref) ** 2) / 7)
                        np.testing.assert_allclose(
                            rms, row.local_gaussian_rmsd, atol=1e-12
                        )
                        np.testing.assert_allclose(
                            rms * math.sqrt(7), row.local_gaussian_l2, atol=1e-12
                        )
                        weights[2, 2] = 0
                        ref = (
                            sum(
                                weights[i, j] * values[i, j]
                                for i in range(5)
                                for j in range(5)
                            )
                            / weights.sum()
                        )
                        np.testing.assert_allclose(
                            math.sqrt(sum((x - ref) ** 2) / 7),
                            row.local_gaussian_loo_rmsd,
                            atol=1e-12,
                        )
                        angle = math.degrees(
                            math.acos(
                                float(
                                    np.clip(
                                        np.dot(x, ref)
                                        / (np.linalg.norm(x) * np.linalg.norm(ref)),
                                        -1,
                                        1,
                                    )
                                )
                            )
                        )
                        np.testing.assert_allclose(
                            angle, row.local_loo_sam_deg, atol=1e-8
                        )
                        np.testing.assert_allclose(
                            np.linalg.norm(x) / np.linalg.norm(ref) - 1,
                            row.local_relative_brightness_diff,
                            atol=1e-12,
                        )
                    else:
                        assert math.isnan(row.local_gaussian_rmsd)
                    count += 1
            finally:
                for h in handles:
                    h.close()
    patch_count = 0
    for _, group in table.groupby(["reference_id", "hls_item_id", "aerial_year"]):
        values = group[bands].to_numpy()
        mean = values.mean(axis=0)
        avg = np.mean(
            [
                np.dot(x, mean) / (np.linalg.norm(x) * np.linalg.norm(mean))
                for x in values
            ]
        )
        for i, row in enumerate(group.itertuples()):
            assert row.patch_peer_count == len(group) - 1
            if len(group) > 1:
                ref = np.delete(values, i, axis=0).mean(axis=0)
                x = values[i]
                angle = math.degrees(
                    math.acos(
                        float(
                            np.clip(
                                np.dot(x, ref)
                                / (np.linalg.norm(x) * np.linalg.norm(ref)),
                                -1,
                                1,
                            )
                        )
                    )
                )
                np.testing.assert_allclose(angle, row.patch_loo_sam_deg, atol=1e-7)
                np.testing.assert_allclose(avg, row.patch_avg_cosine, atol=1e-12)
                np.testing.assert_allclose(
                    np.sqrt(np.mean((x - ref) ** 2)), row.patch_loo_rmsd, atol=1e-12
                )
            else:
                assert math.isnan(row.patch_avg_cosine) and math.isnan(
                    row.patch_loo_sam_deg
                )
            patch_count += 1
    assert count == patch_count == len(table)
    result = dict(
        status="PASS",
        local_pixels=count,
        patch_pixels=patch_count,
        ledger_sha256=_sha(output / "pixel_ledger.csv"),
        independent_oracle=True,
    )
    write_json_atomic(output / "consistency_verification.json", result)
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    verify(parser.parse_args().input)
