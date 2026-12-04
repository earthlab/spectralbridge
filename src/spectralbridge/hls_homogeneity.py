"""Local and patch spectral consistency diagnostics for frozen HLS references.

Inspired by Zhang and Liu (2024), sections 3.1.1-3.1.2, DOI
10.1016/j.isprsjprs.2024.02.018. This is a documented adaptation on seven direct
NBAR bands and saved reference patches, without SLIC, fuzzy clustering or
unmixing. No metric is a biological purity fraction or an acceptance cutoff.
"""

from contextlib import ExitStack
from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

from spectralbridge.bulk.provenance import (
    signature_sha256,
    write_json_atomic,
    write_text_atomic,
)
from spectralbridge.hls_references import _sha
from spectralbridge.hls_reference_screening import fmask_clear, scale_hls

KEYS = ["candidate_id", "aerial_year", "hls_item_id"]
BANDS = [f"B{i}" for i in range(1, 8)]


@dataclass(frozen=True)
class HomogeneityConfig:
    """Explicit spatial parameters in HLS pixels; no acceptance thresholds."""

    radius_pixels: int = 2
    sigma_pixels: float = 1.0

    def validate(self):
        if (
            isinstance(self.radius_pixels, bool)
            or not isinstance(self.radius_pixels, int)
            or self.radius_pixels < 1
        ):
            raise ValueError("Gaussian radius must be a positive integer")
        if not np.isfinite(self.sigma_pixels) or self.sigma_pixels <= 0:
            raise ValueError("Gaussian sigma must be positive and finite")


def gaussian_kernel(config=None):
    """Return a normalized, explicitly truncated spatial Gaussian kernel."""
    config = config or HomogeneityConfig()
    config.validate()
    axis = np.arange(-config.radius_pixels, config.radius_pixels + 1, dtype=float)
    squared = axis[:, None] ** 2 + axis[None, :] ** 2
    weights = np.exp(-squared / (2 * config.sigma_pixels**2))
    return weights / weights.sum()


def spectral_comparison(spectrum, reference):
    """RMSD, spectral angle and relative vector magnitude, preserving signed data.

    Angle uses a stable half-angle formula. It is undefined for either zero
    vector. Relative brightness is (norm(spectrum)-norm(reference))/norm(reference)
    and is undefined for a zero reference. No epsilon substitutes missing values.
    """
    spectrum, reference = (
        np.asarray(spectrum, dtype=float),
        np.asarray(reference, dtype=float),
    )
    rmsd = float(np.sqrt(np.mean((spectrum - reference) ** 2)))
    norm, ref_norm = np.linalg.norm(spectrum), np.linalg.norm(reference)
    angle = cosine = np.nan
    if norm > 0 and ref_norm > 0:
        first, second = spectrum / norm, reference / ref_norm
        angle = float(
            np.degrees(
                2
                * np.arctan2(
                    np.linalg.norm(first - second), np.linalg.norm(first + second)
                )
            )
        )
        cosine = float(np.clip(first @ second, -1, 1))
    relative = float((norm - ref_norm) / ref_norm) if ref_norm > 0 else np.nan
    return dict(
        rmsd=rmsd, sam_deg=angle, cosine=cosine, relative_brightness_diff=relative
    )


def neighborhood_consistency(cube, clear, config=None):
    """Compare a central spectrum to QA/finite-mask-renormalized Gaussian means.

    cube is row x column x band in fractional reflectance; clear is its Boolean
    QA support. Inclusive RMSD follows the paper's smoothing convention; the
    printed equation's root-sum form is also supplied as local_gaussian_l2.
    Leave-center-out references provide an additional self-influence sensitivity.
    Any unsupported score remains NaN; no valid neighbors never produces zero.
    """
    config = config or HomogeneityConfig()
    weights = gaussian_kernel(config)
    cube, clear = np.asarray(cube, dtype=float), np.asarray(clear, dtype=bool)
    if (
        cube.ndim != 3
        or cube.shape[:2] != weights.shape
        or clear.shape != weights.shape
        or cube.shape[2] == 0
    ):
        raise ValueError("Neighborhood dimensions must match the configured kernel")
    radius = config.radius_pixels
    valid = clear & np.isfinite(cube).all(axis=2)
    if not valid[radius, radius]:
        raise ValueError(
            "The retained central pixel must have valid QA and finite bands"
        )
    peers = valid.copy()
    peers[radius, radius] = False
    count = int(peers.sum())
    result = dict(
        local_neighbor_count=count,
        local_valid_weight_fraction=float(weights[valid].sum()),
        local_status="insufficient_valid_neighbors",
        local_angle_status="insufficient_valid_neighbors",
        local_brightness_status="insufficient_valid_neighbors",
        local_gaussian_rmsd=np.nan,
        local_gaussian_l2=np.nan,
        local_gaussian_loo_rmsd=np.nan,
        local_loo_sam_deg=np.nan,
        local_relative_brightness_diff=np.nan,
    )
    for prefix in ["local_gaussian_reference", "local_loo_reference"]:
        for band in range(cube.shape[2]):
            result[f"{prefix}_B{band + 1}"] = np.nan
    if count == 0:
        return result
    inclusive = (
        np.sum(cube[valid] * weights[valid, None], axis=0) / weights[valid].sum()
    )
    leave_out = (
        np.sum(cube[peers] * weights[peers, None], axis=0) / weights[peers].sum()
    )
    center = cube[radius, radius]
    included_metrics = spectral_comparison(center, inclusive)
    metrics = spectral_comparison(center, leave_out)
    result.update(
        local_status="assessed_full_neighborhood"
        if count == peers.size - 1
        else "assessed_partial_neighborhood",
        local_gaussian_rmsd=included_metrics["rmsd"],
        local_gaussian_l2=float(np.linalg.norm(center - inclusive)),
        local_gaussian_loo_rmsd=metrics["rmsd"],
        local_loo_sam_deg=metrics["sam_deg"],
        local_relative_brightness_diff=metrics["relative_brightness_diff"],
        local_angle_status="assessed"
        if np.isfinite(metrics["sam_deg"])
        else "undefined_zero_norm",
        local_brightness_status="assessed"
        if np.isfinite(metrics["relative_brightness_diff"])
        else "undefined_zero_reference_norm",
    )
    for prefix, values in [
        ("local_gaussian_reference", inclusive),
        ("local_loo_reference", leave_out),
    ]:
        result.update(
            {f"{prefix}_B{i + 1}": float(value) for i, value in enumerate(values)}
        )
    return result


def patch_consistency(table):
    """Same-reference, same-granule/year comparisons; no class-wide prototype.

    Patch AvgPI analogue is mean cosine similarity to the inclusive patch mean
    (not Pearson correlation). Singleton groups are unassessable. Individual
    angles/RMSDs use other retained pixels only, never the candidate itself.
    """
    result = table.copy()
    result["patch_peer_count"] = 0
    result["patch_status"] = "insufficient_patch_peers"
    result["patch_avg_cosine_status"] = "insufficient_patch_peers"
    for column in ["patch_loo_rmsd", "patch_loo_sam_deg", "patch_avg_cosine"] + [
        f"patch_loo_reference_B{i}" for i in range(1, 8)
    ]:
        result[column] = np.nan
    for _, group in result.groupby(
        ["reference_id", "hls_item_id", "aerial_year"], sort=True
    ):
        count = len(group)
        result.loc[group.index, "patch_peer_count"] = count - 1
        if count < 2:
            continue
        values = group[BANDS].to_numpy(dtype=float)
        mean = values.mean(axis=0)
        similarities = [spectral_comparison(value, mean)["cosine"] for value in values]
        if np.isfinite(similarities).all():
            result.loc[group.index, "patch_avg_cosine"] = float(np.mean(similarities))
            result.loc[group.index, "patch_avg_cosine_status"] = "assessed"
        else:
            result.loc[group.index, "patch_avg_cosine_status"] = "undefined_zero_norm"
        for position, index in enumerate(group.index):
            other = np.delete(values, position, axis=0).mean(axis=0)
            metrics = spectral_comparison(values[position], other)
            result.loc[index, "patch_loo_rmsd"] = metrics["rmsd"]
            result.loc[index, "patch_loo_sam_deg"] = metrics["sam_deg"]
            result.loc[index, "patch_status"] = (
                "assessed"
                if np.isfinite(metrics["sam_deg"])
                else "angle_undefined_zero_norm"
            )
            for band, value in enumerate(other, 1):
                result.loc[index, f"patch_loo_reference_B{band}"] = value
    return result


def _read_window(src, row, col, radius, fill):
    window = Window(col - radius, row - radius, radius * 2 + 1, radius * 2 + 1)
    inside = radius <= row < src.height - radius and radius <= col < src.width - radius
    return src.read(1, window=window, boundless=not inside, fill_value=fill)


def diagnose_hls_consistency(table, manifest, output, config=None):
    """Compute content-bound local metrics with bounded 5x5 raster reads.

    The input and output retain every member. Source granules are read from the
    existing manifest; no download, new label or spectral selection occurs.
    """
    config = config or HomogeneityConfig()
    config.validate()
    manifest, output = Path(manifest).resolve(), Path(output).resolve()
    spec = json.loads(manifest.read_text())
    sources = {str(manifest): _sha(manifest)}
    for item in spec["granules"]:
        for name, value in [("fmask", item["fmask"]), *item["bands"].items()]:
            path = (manifest.parent / value).resolve()
            sources[str(path)] = _sha(path)
            if name == "fmask":
                item["fmask"] = str(path)
            else:
                item["bands"][name] = str(path)
    if table.duplicated(KEYS).any() or not np.isfinite(table[BANDS]).all().all():
        raise ValueError("Consistency metrics require unique finite retained spectra")
    identity = signature_sha256(
        dict(
            sources=sources,
            selection=table[
                KEYS + ["reference_id", "easting", "northing"] + BANDS
            ].to_dict("records"),
            config=asdict(config),
            code=_sha(Path(__file__)),
            screening_code=_sha(Path(__file__).with_name("hls_reference_screening.py")),
        )
    )
    state_path, scores_path = output / "run.json", output / "pixel_consistency.csv"
    if state_path.exists():
        saved = json.loads(state_path.read_text())
        if saved["identity"] != identity:
            raise ValueError(
                "Consistency inputs/settings/code changed; use a new stage output"
            )
        if (
            saved.get("complete")
            and scores_path.exists()
            and _sha(scores_path) == saved["scores_sha256"]
        ):
            print("Reusing verified local/patch consistency metrics", flush=True)
            scores = pd.read_csv(scores_path)
            return table.merge(
                scores, on=KEYS, how="left", validate="one_to_one"
            ), saved
    output.mkdir(parents=True, exist_ok=True)
    write_json_atomic(state_path, dict(identity=identity, complete=False))
    records = []
    for number, item in enumerate(spec["granules"], 1):
        rows = table.loc[table.hls_item_id.eq(item["id"])]
        if rows.empty:
            continue
        print(
            f"Consistency granule {number}/{len(spec['granules'])}: {item['id']}; {len(rows)} pixels",
            flush=True,
        )
        with ExitStack() as stack:
            qa = stack.enter_context(rasterio.open(item["fmask"]))
            bands = [
                stack.enter_context(rasterio.open(item["bands"][b])) for b in BANDS
            ]
            if (
                qa.crs is None
                or qa.nodata != 255
                or qa.count != 1
                or (qa.transform.a, qa.transform.b, qa.transform.d, qa.transform.e)
                != (30, 0, 0, -30)
            ):
                raise ValueError("Unexpected HLS QA grid contract")
            if any(
                src.crs != qa.crs
                or src.transform != qa.transform
                or src.shape != qa.shape
                or src.nodata != -9999
                or src.count != 1
                for src in bands
            ):
                raise ValueError("HLS band and QA grids/fill differ")
            for row in rows.itertuples():
                r, c = qa.index(row.easting, row.northing)
                if qa.crs.to_epsg() != int(row.epsg) or not np.allclose(
                    qa.xy(r, c), [row.easting, row.northing], atol=1e-6, rtol=0
                ):
                    raise ValueError("Candidate does not match the source pixel grid")
                cube = np.stack(
                    [
                        scale_hls(_read_window(src, r, c, config.radius_pixels, -9999))
                        for src in bands
                    ],
                    axis=2,
                )
                np.testing.assert_allclose(
                    cube[config.radius_pixels, config.radius_pixels],
                    np.array([getattr(row, b) for b in BANDS]),
                    atol=1e-12,
                    rtol=0,
                )
                quality = _read_window(qa, r, c, config.radius_pixels, 255)
                clear, _ = fmask_clear(quality)
                metrics = neighborhood_consistency(cube, clear, config)
                records.append({key: getattr(row, key) for key in KEYS} | metrics)
    local = pd.DataFrame(records)
    if len(local) != len(table):
        raise ValueError("Missing granule support for retained candidates")
    annotated = patch_consistency(
        table.merge(local, on=KEYS, how="left", validate="one_to_one")
    )
    columns = [
        column
        for column in annotated
        if column.startswith("local_")
        or column.startswith("patch_loo_")
        or column
        in [
            "patch_peer_count",
            "patch_status",
            "patch_avg_cosine",
            "patch_avg_cosine_status",
        ]
    ]
    scores = annotated[KEYS + columns]
    if any(_sha(path) != expected for path, expected in sources.items()):
        raise ValueError("Source input changed during consistency calculations")
    write_text_atomic(scores_path, scores.to_csv(index=False))
    policy = asdict(config) | dict(
        bands=BANDS,
        units="direct fractional HLS NBAR; no scaling beyond source decode, whitening or indices",
        local_qa="all seven finite, no fill/lower six Fmask flags/high aerosol; common-band mask; renormalize valid weights",
        inclusive_gaussian="center included; RMSD is sqrt(mean squared band residual); root-sum also supplied for printed equation 3",
        leave_center_out="center excluded and weights renormalized; no neighbors -> missing, never zero",
        angles="degrees; undefined for zero vectors; relative brightness (norm(pixel)-norm(reference))/norm(reference)",
        patch_group="reference_id x hls_item_id x aerial_year; other retained candidates only for leave-one-out",
        avgpi="mean cosine to inclusive patch mean, not Pearson correlation; singleton groups unassessable",
        interpretation="spectral/spatial consistency; no biological purity certification or automatic rejection",
        adaptation="frozen reference patches and seven direct bands, not a full SLIC/FCM/LGGS replication",
        reference="Zhang and Liu (2024), sections 3.1.1-3.1.2; DOI 10.1016/j.isprsjprs.2024.02.018",
    )
    result = dict(
        identity=identity,
        complete=True,
        scores_sha256=_sha(scores_path),
        policy=policy,
        sources=sources,
        code_sha256=_sha(Path(__file__)),
    )
    write_json_atomic(state_path, result)
    return annotated, result
