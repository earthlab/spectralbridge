"""Wavelength-aware application of reviewed bulk translation coefficients.

This module is deliberately downstream of drone correction and downstream of
bulk coefficient estimation.  It never fits coefficients and never performs
spectral convolution.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd
import duckdb

from spectralbridge import __version__
from spectralbridge.bulk.registry import DEFAULT_PRODUCT_REGISTRY, TranslationPair
from spectralbridge.drone_translation_registry import (
    PRODUCTION_TRANSLATION_WEIGHTING,
    load_drone_translation_coefficients,
    packaged_drone_translation_coefficients_path,
)
from spectralbridge.envi import hdr_to_dict, memmap_bsq
from spectralbridge.envi_writer import EnviWriter
from spectralbridge.sensor_pairs import sensor_band_identity
from spectralbridge.utils.paths import get_package_data_path
from spectralbridge.utils_checks import is_valid_envi_pair


TRANSLATION_EQUATION = "target = slope * source + intercept"
SUPPORTED_WEIGHTINGS = (
    "pixel_pooled",
    "flightline_balanced",
    "site_balanced",
)

_PARAMETER_SENSOR_NAMES = {
    "MicaSense_to-match_TM_and_ETM+": "MicaSense-to-match TM and ETM+",
    "MicaSense_to-match_OLI_and_OLI-2": "MicaSense-to-match OLI and OLI-2",
    "Landsat_5_TM": "Landsat 5 TM",
    "Landsat_7_ETM+": "Landsat 7 ETM+",
    "Landsat_8_OLI": "Landsat 8 OLI",
    "Landsat_9_OLI-2": "Landsat 9 OLI-2",
}

_TARGET_SLUGS = {
    "Landsat_5_TM": "landsat_tm",
    "Landsat_7_ETM+": "landsat_etm+",
    "Landsat_8_OLI": "landsat_oli",
    "Landsat_9_OLI-2": "landsat_oli2",
}
_SOURCE_SLUGS = {
    "MicaSense_to-match_TM_and_ETM+": "micasense_to_match_tm_etm+_envi",
    "MicaSense_to-match_OLI_and_OLI-2": "micasense_to_match_oli_oli2_envi",
}


@dataclass(frozen=True)
class DroneTranslationBand:
    """One validated source-band to target-band affine relationship."""

    translation_pair: str
    source_sensor: str
    target_sensor: str
    coefficient_band_index: int
    coefficient_source_band_index: int
    native_source_band_index: int
    target_band_index: int
    source_spectral_identity: str
    target_spectral_identity: str
    source_wavelength_nm: float
    native_source_wavelength_nm: float
    target_wavelength_nm: float
    target_fwhm_nm: float
    slope: float
    intercept: float
    x_min: float | None
    x_max: float | None
    x_mean: float | None
    r2: float | None
    rmse: float | None = None
    fitted_correction_percent: float | None = None
    flightline_slope_iqr: float | None = None
    site_slope_range: float | None = None
    worst_loso_r2: float | None = None
    worst_loso_rmse: float | None = None
    worst_loso_site: str | None = None
    attention_flags: tuple[str, ...] = ()
    coefficient_status: str | None = None
    coefficient_warnings: tuple[str, ...] = ()
    coefficient_set_version: str | None = None


@dataclass(frozen=True)
class DroneTranslationPlan:
    """Validated coefficients and band mapping for one Landsat target sensor."""

    analysis_run_id: str
    analysis_level: str
    weighting_description: str
    source_sensor: str
    target_sensor: str
    translation_pair: str
    coefficient_path: str
    coefficient_sha256: str
    evidence_boundary: str | None
    candidate_status: str | None
    bands: tuple[DroneTranslationBand, ...]
    coefficient_set_version: str | None = None
    reflectance_units: str | None = None

    @property
    def output_slug(self) -> str:
        return _TARGET_SLUGS[self.target_sensor]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _optional_number(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _load_parameter_definitions() -> dict[str, dict[str, list[float]]]:
    path = get_package_data_path("landsat_band_parameters.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _load_coefficient_rows(path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"Translation coefficient artifact not found: {path}")
    suffix = path.suffix.lower()
    metadata: dict[str, Any] = {}
    if suffix == ".parquet":
        frame = pd.read_parquet(path)
        metadata_path = path.with_suffix(".json")
        if metadata_path.is_file():
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError(
                    f"Adjacent coefficient provenance JSON is unreadable: {metadata_path}"
                ) from exc
    elif suffix == ".json":
        try:
            metadata = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Translation coefficient JSON is invalid: {path}"
            ) from exc
        if isinstance(metadata.get("records"), list):
            metadata = load_drone_translation_coefficients(path)
            rows = [
                {
                    "analysis_run_id": row["bulk_analysis_run_id"],
                    "analysis_level": row["weighting_strategy"],
                    "weighting": row["weighting_description"],
                    "translation_pair": row["translation_pair_key"],
                    "source_sensor": row["source_sensor"],
                    "target_sensor": row["target_sensor"],
                    "source_band_index": row["source_band"],
                    "target_band_index": row["target_band"],
                    "band_index": row["band_index"],
                    "equation": metadata["equation"],
                    "reflectance_units": row.get("reflectance_units"),
                    "status": row["fit_status"],
                    "slope": row["slope"],
                    "intercept": row["intercept"],
                    "r2": row["r2"],
                    "rmse": row["rmse"],
                    "x_min": row["x_min"],
                    "x_max": row["x_max"],
                    "x_mean": row["x_mean"],
                    "fitted_correction_percent": row["fitted_correction_percent"],
                    "flightline_slope_iqr": row["flightline_slope_iqr"],
                    "site_slope_range": row["site_slope_range"],
                    "worst_loso_r2": row["worst_loso_r2"],
                    "worst_loso_rmse": row["worst_loso_rmse"],
                    "worst_loso_site": row["worst_loso_site"],
                    "attention_flags": row["attention_flags"],
                    "coefficient_status": row["status"],
                    "coefficient_warnings": row["warnings"],
                    "coefficient_set_version": row["coefficient_set_version"],
                }
                for row in metadata["records"]
            ]
        else:
            rows = metadata.get("candidate_coefficients")
        if not isinstance(rows, list):
            raise ValueError(
                "Translation coefficient JSON must contain records or a "
                "candidate_coefficients list"
            )
        frame = pd.DataFrame(rows)
    else:
        raise ValueError(
            "Translation coefficients must be a .parquet or .json artifact"
        )
    return frame, metadata


def _registry_pairs() -> dict[str, TranslationPair]:
    return {pair.key: pair for pair in DEFAULT_PRODUCT_REGISTRY.translation_pairs}


def _nearest_native_band(
    source_wavelengths: np.ndarray,
    expected_wavelength: float,
    expected_fwhm: float,
) -> tuple[int, float]:
    distances = np.abs(source_wavelengths - expected_wavelength)
    if not np.isfinite(distances).all():
        raise ValueError("Drone source wavelengths must all be finite")
    index = int(np.argmin(distances))
    nearest = float(source_wavelengths[index])
    tolerance = max(5.0, float(expected_fwhm) / 2.0)
    if float(distances[index]) > tolerance:
        raise ValueError(
            "No drone band matches the coefficient source wavelength "
            f"{expected_wavelength:g} nm within {tolerance:g} nm; nearest is "
            f"band {index + 1} at {nearest:g} nm"
        )
    tied = np.flatnonzero(np.isclose(distances, distances[index], atol=1e-6))
    if tied.size != 1:
        raise ValueError(
            f"Drone band identity is ambiguous around {expected_wavelength:g} nm"
        )
    return index + 1, nearest


def _validate_required_columns(frame: pd.DataFrame) -> None:
    required = {
        "analysis_run_id",
        "analysis_level",
        "weighting",
        "translation_pair",
        "source_sensor",
        "target_sensor",
        "source_band_index",
        "target_band_index",
        "band_index",
        "equation",
        "status",
        "slope",
        "intercept",
    }
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(
            "Translation coefficient artifact is missing required column(s): "
            + ", ".join(missing)
        )


def load_drone_translation_plans(
    coefficient_path: str | Path | None = None,
    *,
    weighting: str = PRODUCTION_TRANSLATION_WEIGHTING,
    source_wavelengths_nm: Sequence[float] | np.ndarray,
    target_sensors: Iterable[str] | None = None,
    strict: bool = False,
) -> tuple[DroneTranslationPlan, ...]:
    """Load and scientifically validate bulk coefficients for drone application.

    ``weighting`` selects the bulk ``analysis_level`` and defaults to the fixed
    production policy, ``site_balanced``. When ``coefficient_path`` is omitted,
    the packaged versioned production registry is used. When ``target_sensors``
    is omitted, every complete built-in target present in the artifact is
    returned; the function never dynamically chooses a sensor or weighting.
    """

    path = (
        packaged_drone_translation_coefficients_path()
        if coefficient_path is None
        else Path(coefficient_path).expanduser().resolve()
    )
    requested_weighting = str(weighting).strip().lower().replace("-", "_")
    if requested_weighting not in SUPPORTED_WEIGHTINGS:
        raise ValueError(
            "translation_weighting must be one of " + ", ".join(SUPPORTED_WEIGHTINGS)
        )
    source_wavelengths = np.asarray(source_wavelengths_nm, dtype=np.float64).reshape(-1)
    if source_wavelengths.size == 0:
        raise ValueError("Corrected drone product has no source wavelengths")

    frame, metadata = _load_coefficient_rows(path)
    _validate_required_columns(frame)
    selected = frame.loc[
        frame["analysis_level"].astype(str) == requested_weighting
    ].copy()
    if selected.empty:
        raise ValueError(
            f"Coefficient artifact has no rows for weighting {requested_weighting!r}"
        )
    selected = selected.loc[selected["status"].astype(str) == "ok"].copy()
    if selected.empty:
        raise ValueError(
            f"Coefficient artifact has no usable status='ok' rows for {requested_weighting!r}"
        )

    requested_targets = set(target_sensors or ())
    if requested_targets:
        selected = selected.loc[
            selected["target_sensor"].isin(requested_targets)
        ].copy()
        missing_targets = requested_targets - set(selected["target_sensor"].astype(str))
        if missing_targets:
            raise ValueError(
                "Coefficient artifact lacks requested target sensor(s): "
                + ", ".join(sorted(missing_targets))
            )

    definitions = _load_parameter_definitions()
    registry_pairs = _registry_pairs()
    coefficient_sha256 = _sha256(path)
    evidence_by_pair = {
        str(item.get("key")): item.get("evidence_boundary")
        for item in metadata.get("translation_pairs", [])
        if isinstance(item, dict)
    }
    for row in selected.itertuples(index=False):
        pair = registry_pairs.get(str(row.translation_pair))
        if pair is None:
            raise ValueError(
                "Unsupported translation_pair in coefficient artifact: "
                f"{row.translation_pair}"
            )
        if pair.source_sensor != str(row.source_sensor) or pair.target_sensor != str(
            row.target_sensor
        ):
            raise ValueError(
                "Coefficient pair orientation does not match registry definition "
                f"for {row.translation_pair}"
            )
    plans: list[DroneTranslationPlan] = []
    group_columns = ["translation_pair", "source_sensor", "target_sensor"]
    for (pair_key, source_sensor, target_sensor), group in selected.groupby(
        group_columns, sort=True, dropna=False
    ):
        pair_key = str(pair_key)
        source_sensor = str(source_sensor)
        target_sensor = str(target_sensor)
        pair = registry_pairs.get(pair_key)
        if pair is None:
            raise ValueError(
                f"Unsupported translation_pair in coefficient artifact: {pair_key}"
            )
        if pair.source_sensor != source_sensor or pair.target_sensor != target_sensor:
            raise ValueError(
                f"Coefficient pair orientation does not match registry definition for {pair_key}"
            )
        equations = set(group["equation"].astype(str))
        if equations != {TRANSLATION_EQUATION}:
            raise ValueError(
                f"Coefficient equation/orientation is unsupported for {pair_key}: {sorted(equations)}"
            )
        run_ids = set(group["analysis_run_id"].astype(str))
        if len(run_ids) != 1:
            raise ValueError(
                f"Coefficient rows mix analysis_run_id values for {pair_key}"
            )
        weighting_descriptions = set(group["weighting"].astype(str))
        if len(weighting_descriptions) != 1:
            raise ValueError(
                f"Coefficient rows mix weighting descriptions for {pair_key}"
            )

        expected_pairs = tuple(pair.band_pairs)
        found_pairs = [
            (int(row.source_band_index), int(row.target_band_index))
            for row in group.itertuples(index=False)
        ]
        if len(found_pairs) != len(set(found_pairs)):
            raise ValueError(f"Duplicate source/target band coefficient for {pair_key}")
        if set(found_pairs) != set(expected_pairs):
            raise ValueError(
                f"Coefficient bands for {pair_key} are incomplete or unexpected; "
                f"expected {expected_pairs}, found {tuple(sorted(found_pairs))}"
            )

        source_definition = definitions[_PARAMETER_SENSOR_NAMES[source_sensor]]
        target_definition = definitions[_PARAMETER_SENSOR_NAMES[target_sensor]]
        source_centers = source_definition["wavelengths"]
        source_fwhms = source_definition["fwhms"]
        target_centers = target_definition["wavelengths"]
        target_fwhms = target_definition["fwhms"]
        bands: list[DroneTranslationBand] = []
        for row in group.sort_values("target_band_index").itertuples(index=False):
            source_band_index = int(row.source_band_index)
            target_band_index = int(row.target_band_index)
            slope = float(row.slope)
            intercept = float(row.intercept)
            if not math.isfinite(slope) or not math.isfinite(intercept):
                raise ValueError(
                    f"Non-finite slope/intercept for {pair_key} band {row.band_index}"
                )
            coefficient_status = getattr(row, "coefficient_status", None)
            if coefficient_status == "reject":
                raise ValueError(
                    f"Coefficient {pair_key} target B{target_band_index} is marked reject"
                )
            if strict and coefficient_status == "caution":
                raise ValueError(
                    "Strict translation policy rejects caution coefficient "
                    f"{pair_key} target B{target_band_index}"
                )
            source_identity = sensor_band_identity(source_sensor, source_band_index)
            target_identity = sensor_band_identity(target_sensor, target_band_index)
            assert source_identity is not None and target_identity is not None
            expected_source_wavelength = float(source_centers[source_band_index - 1])
            native_band_index, native_wavelength = _nearest_native_band(
                source_wavelengths,
                expected_source_wavelength,
                float(source_fwhms[source_band_index - 1]),
            )
            bands.append(
                DroneTranslationBand(
                    translation_pair=pair_key,
                    source_sensor=source_sensor,
                    target_sensor=target_sensor,
                    coefficient_band_index=int(row.band_index),
                    coefficient_source_band_index=source_band_index,
                    native_source_band_index=native_band_index,
                    target_band_index=target_band_index,
                    source_spectral_identity=source_identity.spectral_identity,
                    target_spectral_identity=target_identity.spectral_identity,
                    source_wavelength_nm=expected_source_wavelength,
                    native_source_wavelength_nm=native_wavelength,
                    target_wavelength_nm=float(target_centers[target_band_index - 1]),
                    target_fwhm_nm=float(target_fwhms[target_band_index - 1]),
                    slope=slope,
                    intercept=intercept,
                    x_min=_optional_number(getattr(row, "x_min", None)),
                    x_max=_optional_number(getattr(row, "x_max", None)),
                    x_mean=_optional_number(getattr(row, "x_mean", None)),
                    r2=_optional_number(getattr(row, "r2", None)),
                    rmse=_optional_number(getattr(row, "rmse", None)),
                    fitted_correction_percent=_optional_number(
                        getattr(row, "fitted_correction_percent", None)
                    ),
                    flightline_slope_iqr=_optional_number(
                        getattr(row, "flightline_slope_iqr", None)
                    ),
                    site_slope_range=_optional_number(
                        getattr(row, "site_slope_range", None)
                    ),
                    worst_loso_r2=_optional_number(getattr(row, "worst_loso_r2", None)),
                    worst_loso_rmse=_optional_number(
                        getattr(row, "worst_loso_rmse", None)
                    ),
                    worst_loso_site=(
                        str(value)
                        if (value := getattr(row, "worst_loso_site", None)) is not None
                        and not pd.isna(value)
                        else None
                    ),
                    attention_flags=tuple(getattr(row, "attention_flags", None) or ()),
                    coefficient_status=coefficient_status,
                    coefficient_warnings=tuple(
                        getattr(row, "coefficient_warnings", None) or ()
                    ),
                    coefficient_set_version=getattr(
                        row, "coefficient_set_version", None
                    ),
                )
            )
        native_indices = [band.native_source_band_index for band in bands]
        if len(native_indices) != len(set(native_indices)):
            raise ValueError(
                f"Multiple coefficient bands map to the same native drone band for {pair_key}"
            )
        plans.append(
            DroneTranslationPlan(
                reflectance_units=(
                    "physical_reflectance_v1"
                    if "reflectance_units" in group
                    and set(group["reflectance_units"]) == {"physical_reflectance_v1"}
                    else None
                ),
                analysis_run_id=next(iter(run_ids)),
                analysis_level=requested_weighting,
                weighting_description=next(iter(weighting_descriptions)),
                source_sensor=source_sensor,
                target_sensor=target_sensor,
                translation_pair=pair_key,
                coefficient_path=str(path),
                coefficient_sha256=coefficient_sha256,
                evidence_boundary=evidence_by_pair.get(pair_key)
                or pair.evidence_boundary,
                candidate_status=metadata.get("candidate_status"),
                bands=tuple(bands),
                coefficient_set_version=metadata.get("coefficient_set_version"),
            )
        )
    if not plans:
        raise ValueError("No complete supported translation pairs were selected")
    return tuple(plans)


def translated_output_stem(
    flight_dir: str | Path,
    flight_stem: str,
    target_sensor: str,
    *,
    naming_style: str = "legacy",
) -> Path:
    """Return a target-specific stem; opt into concise MicaSense delivery names."""

    try:
        slug = _TARGET_SLUGS[target_sensor]
    except KeyError as exc:
        raise ValueError(
            f"Unsupported translated target sensor: {target_sensor}"
        ) from exc
    if naming_style == "micasense":
        target = slug.removeprefix("landsat_")
        return Path(flight_dir) / f"{flight_stem}_micasense_translated_to_{target}_envi"
    if naming_style != "legacy":
        raise ValueError("naming_style must be legacy or micasense")
    return Path(flight_dir) / f"{flight_stem}__landsat_like_{slug}_translated_envi"


def matched_source_output_stem(
    flight_dir: str | Path,
    flight_stem: str,
    source_sensor: str,
) -> Path:
    """Return the canonical matched-MicaSense product stem used by bulk."""

    try:
        slug = _SOURCE_SLUGS[source_sensor]
    except KeyError as exc:
        raise ValueError(f"Unsupported matched source sensor: {source_sensor}") from exc
    return Path(flight_dir) / f"{flight_stem}__{slug}"


def ensure_matched_source_product(
    corrected_img: str | Path,
    corrected_hdr: str | Path,
    *,
    output_stem: str | Path,
    plan: DroneTranslationPlan,
    overwrite: bool = False,
    chunk_lines: int = 256,
) -> dict[str, Any]:
    """Persist the plan's wavelength-selected source bands for bulk analysis.

    This is a distinct scientific product, not a copy for staging: it is the
    exact source-side band subset paired with the translated Landsat-like
    raster by the existing bulk translation registry.
    """

    corrected_img = Path(corrected_img)
    corrected_hdr = Path(corrected_hdr)
    output_stem = Path(output_stem)
    output_img = output_stem.with_suffix(".img")
    output_hdr = output_stem.with_suffix(".hdr")
    provenance_path = output_stem.with_name(output_stem.name + "__source.json")
    native_indices = [band.native_source_band_index for band in plan.bands]
    if len(set(native_indices)) != len(native_indices):
        raise ValueError(
            f"Matched source plan contains duplicate native bands: {plan.source_sensor}"
        )
    signature_payload = {
        "schema_version": 1,
        "product_type": "matched_micasense_source",
        "source_sensor": plan.source_sensor,
        "translation_pair": plan.translation_pair,
        "native_source_band_indices": native_indices,
        "source": _source_fingerprint(corrected_img, corrected_hdr),
    }
    signature = hashlib.sha256(
        json.dumps(signature_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if (
        not overwrite
        and is_valid_envi_pair(output_img, output_hdr)
        and provenance_path.is_file()
    ):
        try:
            previous = json.loads(provenance_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous = {}
        if previous.get("source_product_signature_sha256") == signature:
            return {
                **previous,
                "status": "reused",
                "output_img": str(output_img),
                "output_hdr": str(output_hdr),
                "provenance_json": str(provenance_path),
            }

    header = hdr_to_dict(corrected_hdr)
    wavelengths = np.asarray(header.get("wavelength"), dtype=np.float64).reshape(-1)
    fwhm = np.asarray(
        header.get("fwhm", np.zeros(wavelengths.size)), dtype=np.float64
    ).reshape(-1)
    if wavelengths.size != int(header["bands"]):
        raise ValueError(
            "Corrected drone ENVI wavelength count does not match band count"
        )
    if fwhm.size != wavelengths.size:
        fwhm = np.zeros(wavelengths.size, dtype=np.float64)
    zero_based = np.asarray(native_indices, dtype=np.int64) - 1
    source = memmap_bsq(corrected_img, header)
    output_header = dict(header)
    output_header.update(
        {
            "bands": len(native_indices),
            "wavelength": [float(wavelengths[index]) for index in zero_based],
            "fwhm": [float(fwhm[index]) for index in zero_based],
            "description": (
                "Corrected native MicaSense band subset selected by wavelength "
                f"for {plan.source_sensor}; paired with {plan.target_sensor}"
            ),
        }
    )
    writer = EnviWriter(output_stem, output_header)
    lines = int(header["lines"])
    try:
        for row_start in range(0, lines, max(1, int(chunk_lines))):
            row_stop = min(lines, row_start + max(1, int(chunk_lines)))
            chunk = np.stack(
                [
                    np.asarray(source[index, row_start:row_stop, :], dtype=np.float32)
                    for index in zero_based
                ],
                axis=-1,
            )
            writer.write_chunk(chunk, row_start, 0)
    finally:
        writer.close()
    if not is_valid_envi_pair(output_img, output_hdr):
        output_img.unlink(missing_ok=True)
        output_hdr.unlink(missing_ok=True)
        raise RuntimeError(f"Matched source export failed: {output_img}")
    payload = {
        **signature_payload,
        "status": "created",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "spectralbridge_version": __version__,
        "source_product_signature_sha256": signature,
        "output_img": str(output_img),
        "output_hdr": str(output_hdr),
    }
    provenance_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {**payload, "provenance_json": str(provenance_path)}


def _source_fingerprint(img_path: Path, hdr_path: Path) -> dict[str, Any]:
    return {
        "image": str(img_path.resolve()),
        "image_size": img_path.stat().st_size,
        "image_mtime_ns": img_path.stat().st_mtime_ns,
        "header": str(hdr_path.resolve()),
        "header_sha256": _sha256(hdr_path),
    }


def _translation_signature(
    plan: DroneTranslationPlan,
    source_img: Path,
    source_hdr: Path,
    application_policy: dict[str, Any] | None = None,
) -> str:
    payload = {
        "schema_version": 1,
        "equation": TRANSLATION_EQUATION,
        "plan": asdict(plan),
        "source": _source_fingerprint(source_img, source_hdr),
    }
    if application_policy:
        payload["application_policy"] = application_policy
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _range_compatibility(
    source: np.ndarray,
    band: DroneTranslationBand,
    valid: np.ndarray,
) -> dict[str, Any]:
    values = source[valid]
    if values.size == 0:
        return {"status": "no_valid_source_values"}
    observed_min = float(np.min(values))
    observed_max = float(np.max(values))
    result: dict[str, Any] = {
        "observed_min": observed_min,
        "observed_max": observed_max,
        "training_min": band.x_min,
        "training_max": band.x_max,
        "status": "not_evaluated",
    }
    if band.x_min is None or band.x_max is None:
        return result
    overlap = max(observed_min, band.x_min) <= min(observed_max, band.x_max)
    result["status"] = "overlap" if overlap else "no_overlap"
    if not overlap:
        raise ValueError(
            "Corrected drone values do not overlap the coefficient training range "
            f"for {band.translation_pair} target band {band.target_band_index}: "
            f"observed [{observed_min:g}, {observed_max:g}], training "
            f"[{band.x_min:g}, {band.x_max:g}]. Check reflectance units/scale."
        )
    return result


def apply_drone_translation(
    corrected_img: str | Path,
    corrected_hdr: str | Path,
    *,
    output_stem: str | Path,
    plan: DroneTranslationPlan,
    overwrite: bool = False,
    chunk_lines: int = 256,
    experimental_input: bool = False,
    experimental_input_provenance: str | None = None,
    output_scale_factor: float = 1.0,
    translation_metadata: dict[str, Any] | None = None,
    experimental_failed_brdf_qa: bool = False,
    brightness_system_pair: str | None = None,
) -> dict[str, Any]:
    """Apply a physical-unit affine plan, optionally storing fraction × scale.

    Experimental input requires an explicit rationale and declared affine units;
    its uncertainty is inherited, never promoted to approved library status.
    Default processing retains the approved-library input guard.
    """

    from .radiometry import library_radiometry, Radiometry

    if not math.isfinite(output_scale_factor) or output_scale_factor <= 0:
        raise ValueError("output_scale_factor must be finite and positive")
    header = hdr_to_dict(Path(corrected_hdr))
    if experimental_failed_brdf_qa and (
        not experimental_input or not (translation_metadata or {}).get("failed_brdf_qa")
    ):
        raise ValueError(
            "Failed-BRDF null requires experimental input and recorded failed_brdf_qa"
        )
    if experimental_input:
        from .corrections import BRDF_KERNEL_MATH_VERSION, BRDF_VALIDATION_POLICY

        if (
            not experimental_input_provenance
            or not experimental_input_provenance.strip()
        ):
            raise ValueError("Experimental translation requires explicit provenance")
        if (
            str(header.get("scientific validation status", "")).upper()
            != "EXPERIMENTAL"
        ):
            raise ValueError("Experimental opt-in requires an EXPERIMENTAL input")
        if (
            header.get("brdf status")
            not in ({"VALID", "INVALID"} if experimental_failed_brdf_qa else {"VALID"})
            or header.get("brdf kernel math version") != BRDF_KERNEL_MATH_VERSION
            or header.get("brdf validation policy") != BRDF_VALIDATION_POLICY
            or int(header.get("brdf model schema", 2)) != 2
        ):
            raise ValueError(
                "Experimental translation requires supported BRDF mathematics and validation"
            )
        calibration = Radiometry.from_header(header)
        if (
            calibration.status not in {"VALID", "HYPOTHETICAL_UNVERIFIED"}
            or not calibration.provenance.strip()
            or calibration.convention != "physical = scale * stored + offset"
            or (calibration.encoding or {}).get("scale_direction", "multiplier")
            != "multiplier"
            or (calibration.encoding or {}).get("kind")
            in {"raw_dn", "range_normalized_dn"}
        ):
            raise ValueError(
                "Experimental translation requires a declared physical affine hypothesis"
            )
        for name, parameter in (
            ("scale", calibration.scale),
            ("offset", calibration.offset),
        ):
            if parameter is None:
                raise ValueError(
                    "Experimental translation requires finite affine parameters"
                )
            array = np.asarray(parameter, dtype=float)
            if (
                array.ndim > 1
                or array.size not in {1, int(header["bands"])}
                or not np.isfinite(array).all()
                or (name == "scale" and not np.all(array > 0))
            ):
                raise ValueError(
                    "Experimental translation requires finite positive scale and compatible affine parameters"
                )
    else:
        calibration = library_radiometry(corrected_img)
    if plan.reflectance_units != "physical_reflectance_v1":
        raise ValueError(
            "Translation UNSUPPORTED: coefficient training units are unverified; historical count-scale coefficients require independent review"
        )
    brightness = None
    brightness_gains = {}
    if brightness_system_pair is not None:
        from importlib import resources
        from .brightness_config import load_brightness_coefficients

        if brightness_system_pair != "micasense_to_hls_niwo_20230814_masked":
            raise ValueError("Unsupported drone brightness system pair")
        if plan.target_sensor != "Landsat_8_OLI" or sorted(
            band.target_band_index for band in plan.bands
        ) != [1, 2, 3, 4, 5]:
            raise ValueError("NIWO brightness requires OLI bands 1-5 (coastal through NIR)")
        # Validate wavelength identities as well as indices; never map native bands by position.
        expected = {1: 443, 2: 482, 3: 561.4, 4: 654.6, 5: 864.7}
        if any(abs(b.target_wavelength_nm - expected[b.target_band_index]) > 1 for b in plan.bands):
            raise ValueError("NIWO brightness target wavelengths differ from OLI")
        resource = resources.files("spectralbridge.data.brightness").joinpath(
            brightness_system_pair + ".json"
        )
        raw = resource.read_bytes()
        brightness = dict(system_pair=brightness_system_pair,
                          sha256=hashlib.sha256(raw).hexdigest(),
                          configuration=json.loads(raw),
                          stage="post_affine_translation", status="DRAFT")
        brightness_gains = {
            index: 1 + percent / 100
            for index, percent in load_brightness_coefficients(brightness_system_pair).items()
        }
    corrected_img = Path(corrected_img)
    corrected_hdr = Path(corrected_hdr)
    output_stem = Path(output_stem)
    output_img = output_stem.with_suffix(".img")
    output_hdr = output_stem.with_suffix(".hdr")
    provenance_path = output_stem.with_name(output_stem.name + "__translation.json")
    policy = None
    if experimental_input or output_scale_factor != 1.0 or translation_metadata or brightness is not None:
        policy = dict(
            experimental_input=experimental_input,
            experimental_input_provenance=experimental_input_provenance,
            output_scale_factor=output_scale_factor,
            translation_metadata=translation_metadata,
            experimental_failed_brdf_qa=experimental_failed_brdf_qa,
        )
    if brightness is not None:
        policy["brightness"] = brightness
    signature = _translation_signature(plan, corrected_img, corrected_hdr, policy)
    if (
        not overwrite
        and is_valid_envi_pair(output_img, output_hdr)
        and provenance_path.is_file()
    ):
        try:
            previous = json.loads(provenance_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous = {}
        if previous.get("translation_signature_sha256") == signature:
            return {
                **previous,
                "status": "reused",
                "output_img": str(output_img),
                "output_hdr": str(output_hdr),
                "provenance_json": str(provenance_path),
            }

    header = hdr_to_dict(corrected_hdr)
    wavelengths = np.asarray(header.get("wavelength"), dtype=np.float64).reshape(-1)
    if wavelengths.size != int(header["bands"]):
        raise ValueError(
            "Corrected drone ENVI wavelength count does not match band count"
        )
    source = memmap_bsq(corrected_img, header)
    nodata_raw = header.get("data ignore value", -9999.0)
    if isinstance(nodata_raw, list):
        nodata_raw = nodata_raw[0]
    nodata = float(nodata_raw)
    value_scale_checks: dict[str, Any] = {}
    if plan.coefficient_set_version is not None:
        for band in plan.bands:
            if band.x_mean is None or band.x_mean < 20.0:
                continue
            valid_count = 0
            above_fractional_count = 0
            for row_start in range(0, int(header["lines"]), max(1, int(chunk_lines))):
                row_stop = min(
                    int(header["lines"]), row_start + max(1, int(chunk_lines))
                )
                values = np.asarray(
                    source[band.native_source_band_index - 1, row_start:row_stop, :],
                    dtype=np.float32,
                )
                valid = np.isfinite(values)
                if not math.isnan(nodata):
                    valid &= ~np.isclose(values, nodata, atol=1e-6)
                valid_count += int(np.count_nonzero(valid))
                above_fractional_count += int(np.count_nonzero(valid & (values > 2.0)))
            above_fraction = (
                above_fractional_count / valid_count if valid_count else None
            )
            value_scale_checks[str(band.target_band_index)] = {
                "training_source_mean": band.x_mean,
                "valid_pixel_count": valid_count,
                "fraction_above_two": above_fraction,
                "status": "compatible_numeric_range",
            }
            if valid_count and above_fraction is not None and above_fraction < 0.01:
                raise ValueError(
                    "Corrected drone values appear fractional (at least 99% are <=2) "
                    "but the bulk coefficient was fitted to count-scale source values "
                    f"(training mean {band.x_mean:g}) for {plan.target_sensor} "
                    f"B{band.target_band_index}. No translation was written; verify "
                    "reflectance units before applying these coefficients."
                )
    output_header = dict(header)
    output_header.update(
        {
            "bands": len(plan.bands),
            "wavelength": [band.target_wavelength_nm for band in plan.bands],
            "fwhm": [band.target_fwhm_nm for band in plan.bands],
            "description": (
                "Landsat-like translated reflectance derived from corrected native "
                f"MicaSense using {plan.analysis_level} bulk coefficients; not an "
                f"actual Landsat observation; target={plan.target_sensor}; "
                "coefficient_set="
                f"{plan.coefficient_set_version or 'external_unversioned'}"
            ),
        }
    )
    output_stem.parent.mkdir(parents=True, exist_ok=True)
    output_radiometry = Radiometry(
        1.0 / output_scale_factor,
        0.0,
        calibration.status,
        (
            "Experimental affine translation; inherited input: "
            + calibration.provenance
            + "; application rationale: "
            + experimental_input_provenance
        )
        if experimental_input
        else "Affine translation in verified physical-reflectance units",
    )
    output_header.update(output_radiometry.header())
    output_header["reflectance scale factor"] = output_scale_factor
    if experimental_input:
        output_header["scientific validation status"] = "EXPERIMENTAL"
        output_header["description"] += "; EXPERIMENTAL: inherited input uncertainty"

    embedded_metadata = {
        "schema_version": 1,
        "brightness_adjustment": brightness,
        "product_type": "MicaSense translated to Landsat-like reflectance",
        "is_actual_landsat_observation": False,
        "source_corrected_image": str(corrected_img),
        "source_header_sha256": _sha256(corrected_hdr),
        "target_sensor": plan.target_sensor,
        "equation_in_fractional_reflectance": TRANSLATION_EQUATION,
        "output_stored_units": "fractional reflectance multiplied by output_scale_factor",
        "output_scale_factor": output_scale_factor,
        "input_radiometry": calibration.record(),
        "output_radiometry": output_radiometry.record(),
        "experimental_input": experimental_input,
        "experimental_failed_brdf_qa": experimental_failed_brdf_qa,
        "experimental_input_provenance": experimental_input_provenance,
        "coefficient_path": plan.coefficient_path,
        "coefficient_sha256": plan.coefficient_sha256,
        "coefficient_set_version": plan.coefficient_set_version,
        "evidence_boundary": plan.evidence_boundary,
        "bands": [asdict(band) for band in plan.bands],
        "run_metadata": translation_metadata or {},
    }
    # Plain fields remain accessible to GDAL readers that skip prefixed JSON.
    output_header.update(
        {
            "translation source sensor": "MicaSense",
            "translation target sensor": plan.target_sensor,
            "translation coefficient sha256": plan.coefficient_sha256,
            "translation coefficient version": plan.coefficient_set_version
            or "external_unversioned",
            "translation source image": str(corrected_img),
            "translation stored units": "fractional reflectance times reflectance scale factor",
            "translation native source bands": [
                b.native_source_band_index for b in plan.bands
            ],
            "translation slopes": [b.slope for b in plan.bands],
            "translation intercepts": [b.intercept for b in plan.bands],
        }
    )
    details = translation_metadata or {}
    for key in ("correction_order", "shade_mask_policy", "acquisition_date", "site"):
        if key in details:
            output_header["translation " + key.replace("_", " ")] = details[key]
    identity = details.get("source_application_identity", {})
    for key in ("mask_sha256", "topo_sha256", "brdf_sha256"):
        if key in identity:
            output_header["translation " + key.replace("_", " ")] = identity[key]
    # A prefixed JSON string survives our ENVI parser without ambiguous brace lists.
    output_header["translation metadata"] = "json:" + json.dumps(
        embedded_metadata,
        separators=(",", ":"),
        allow_nan=False,
    )
    writer = EnviWriter(output_stem, output_header)
    range_bounds: dict[str, list[float]] = {}
    value_summaries: list[dict[str, Any]] = []
    lines = int(header["lines"])
    samples = int(header["samples"])
    try:
        for row_start in range(0, lines, max(1, int(chunk_lines))):
            row_stop = min(lines, row_start + max(1, int(chunk_lines)))
            translated = np.full(
                (row_stop - row_start, samples, len(plan.bands)),
                np.float32(nodata),
                dtype=np.float32,
            )
            for output_index, band in enumerate(plan.bands):
                values = np.asarray(
                    source[band.native_source_band_index - 1, row_start:row_stop, :],
                    dtype=np.float32,
                )
                valid = np.isfinite(values)
                if math.isnan(nodata):
                    valid &= ~np.isnan(values)
                else:
                    valid &= ~np.isclose(values, nodata, atol=1e-6)
                if experimental_input:
                    # Explicit conditional computation; do not relabel the hypothesis VALID.
                    values = calibration._affine(
                        values,
                        calibration.scale,
                        calibration.offset,
                        band_index=band.native_source_band_index - 1,
                    )
                else:
                    values = calibration.to_physical(
                        values, band_index=band.native_source_band_index - 1
                    )
                key = str(band.target_band_index)
                if np.any(valid):
                    valid_values = values[valid]
                    observed_min = float(np.min(valid_values))
                    observed_max = float(np.max(valid_values))
                    if key not in range_bounds:
                        range_bounds[key] = [observed_min, observed_max]
                    else:
                        range_bounds[key][0] = min(range_bounds[key][0], observed_min)
                        range_bounds[key][1] = max(range_bounds[key][1], observed_max)
                target = np.float32(band.slope) * values + np.float32(band.intercept)
                target = target * np.float32(brightness_gains.get(band.target_band_index, 1.0))
                target = target * np.float32(output_scale_factor)
                translated[..., output_index] = np.where(
                    valid, target, np.float32(nodata)
                )
            writer.write_chunk(translated, row_start, 0)
    finally:
        writer.close()

    range_checks: dict[str, Any] = {}
    try:
        for band in plan.bands:
            key = str(band.target_band_index)
            if key not in range_bounds:
                range_checks[key] = {"status": "no_valid_source_values"}
                continue
            bounds = np.asarray(range_bounds[key], dtype=np.float32)
            range_checks[key] = _range_compatibility(
                bounds,
                band,
                np.ones(bounds.shape, dtype=bool),
            )
    except Exception:
        output_img.unlink(missing_ok=True)
        output_hdr.unlink(missing_ok=True)
        provenance_path.unlink(missing_ok=True)
        raise

    if not is_valid_envi_pair(output_img, output_hdr):
        output_img.unlink(missing_ok=True)
        output_hdr.unlink(missing_ok=True)
        raise RuntimeError(
            f"Translation failed to create a valid ENVI pair: {output_img}"
        )

    translated_cube = memmap_bsq(output_img, hdr_to_dict(output_hdr))
    for index, band in enumerate(plan.bands):
        values = np.asarray(translated_cube[index])
        valid = np.isfinite(values)
        if not math.isnan(nodata):
            valid &= ~np.isclose(values, nodata, atol=1e-6)
        selected = values[valid]
        value_summaries.append(
            {
                "target_band_index": band.target_band_index,
                "target_wavelength_nm": band.target_wavelength_nm,
                "valid_fraction": float(valid.mean()),
                "minimum": float(np.min(selected)) if selected.size else None,
                "median": float(np.median(selected)) if selected.size else None,
                "maximum": float(np.max(selected)) if selected.size else None,
            }
        )
    coefficient_warnings = sorted(
        {
            warning
            for band in plan.bands
            for warning in band.coefficient_warnings
            if warning
        }
    )
    if brightness is not None:
        coefficient_warnings.append(
            "Draft NIWO-derived post-translation brightness applied for configured general use; "
            "independent cross-site validation remains unverified."
        )
    caution_bands = [
        band.target_band_index
        for band in plan.bands
        if band.coefficient_status == "caution"
    ]
    payload = {
        "schema_version": 1,
        "status": "created",
        "product_type": "landsat_like_translated",
        "brightness_adjustment": brightness,
        "is_actual_landsat_observation": False,
        "equation": TRANSLATION_EQUATION,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "spectralbridge_version": __version__,
        "translation_signature_sha256": signature,
        "source_corrected_img": str(corrected_img),
        "source_corrected_hdr": str(corrected_hdr),
        "source_fingerprint": _source_fingerprint(corrected_img, corrected_hdr),
        "coefficient_path": plan.coefficient_path,
        "coefficient_sha256": plan.coefficient_sha256,
        "coefficient_set_version": plan.coefficient_set_version,
        "analysis_run_id": plan.analysis_run_id,
        "analysis_level": plan.analysis_level,
        "weighting": plan.weighting_description,
        "translation_pair": plan.translation_pair,
        "source_sensor": plan.source_sensor,
        "target_sensor": plan.target_sensor,
        "candidate_status": plan.candidate_status,
        "coefficient_statuses": {
            str(band.target_band_index): band.coefficient_status for band in plan.bands
        },
        "caution_target_bands": caution_bands,
        "evidence_boundary": plan.evidence_boundary,
        "bands": [asdict(band) for band in plan.bands],
        "training_range_checks": range_checks,
        "value_scale_checks": value_scale_checks,
        "translated_value_summaries": value_summaries,
        "embedded_translation_metadata": embedded_metadata,
        "summary_units": "stored values; divide by output_scale_factor for reflectance",
        "output_scale_factor": output_scale_factor,
        "input_radiometry": calibration.record(),
        "output_radiometry": output_radiometry.record(),
        "experimental_input": experimental_input,
        "experimental_input_provenance": experimental_input_provenance,
        "scientific_validation_status": "EXPERIMENTAL"
        if experimental_input
        else header.get("scientific validation status", "NOT_DECLARED"),
        "output_img": str(output_img),
        "output_hdr": str(output_hdr),
        "provenance_json": str(provenance_path),
        "warnings": [
            warning
            for warning in (
                "EXPERIMENTAL: inherited input radiometry/correction uncertainty; not approved for spectral-library ingestion."
                if experimental_input
                else None,
                plan.evidence_boundary,
                (
                    f"Coefficient candidate status is {plan.candidate_status}."
                    if plan.candidate_status
                    else (
                        "Coefficient artifact did not provide candidate_status metadata."
                        if plan.coefficient_set_version is None
                        else None
                    )
                ),
                *coefficient_warnings,
                (
                    "One or more production coefficients are marked caution; "
                    "review band-level validation evidence."
                    if caution_bands
                    else None
                ),
            )
            if warning
        ],
    }
    provenance_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def coefficient_rows_for_parquet(plan: DroneTranslationPlan) -> list[dict[str, Any]]:
    """Return compact band-level provenance records for table enrichment."""

    return [
        {
            "translation_pair": band.translation_pair,
            "translation_source_sensor": band.source_sensor,
            "translation_target_sensor": band.target_sensor,
            "translation_source_band": band.native_source_band_index,
            "translation_target_band": band.target_band_index,
            "translation_source_spectral_identity": band.source_spectral_identity,
            "translation_target_spectral_identity": band.target_spectral_identity,
            "translation_source_wavelength_nm": band.native_source_wavelength_nm,
            "translation_target_wavelength_nm": band.target_wavelength_nm,
            "translation_slope": band.slope,
            "translation_intercept": band.intercept,
            "translation_r2": band.r2,
            "translation_rmse": band.rmse,
            "translation_fitted_correction_percent": (band.fitted_correction_percent),
            "translation_flightline_slope_iqr": band.flightline_slope_iqr,
            "translation_site_slope_range": band.site_slope_range,
            "translation_worst_loso_r2": band.worst_loso_r2,
            "translation_worst_loso_rmse": band.worst_loso_rmse,
            "translation_worst_loso_site": band.worst_loso_site,
            "translation_attention_flags": list(band.attention_flags),
            "translation_coefficient_status": band.coefficient_status,
            "translation_coefficient_warnings": list(band.coefficient_warnings),
            "translation_coefficient_set_version": band.coefficient_set_version,
            "translation_analysis_run_id": plan.analysis_run_id,
            "translation_weighting": plan.analysis_level,
            "translation_coefficient_sha256": plan.coefficient_sha256,
        }
        for band in plan.bands
    ]


def enrich_translated_spectral_library(
    parquet_path: str | Path,
    *,
    plan: DroneTranslationPlan,
    translation_result: dict[str, Any],
    source_package_path: str,
    working_h5_path: str,
    corrected_micasense_path: str,
    acquisition_datetime: str | None,
    overwrite: bool = False,
) -> Path:
    """Attach constant translation/provenance fields without loading pixel rows."""

    from .radiometry import require_physical_table

    require_physical_table(parquet_path)
    parquet_path = Path(parquet_path)
    if not parquet_path.is_file():
        raise FileNotFoundError(parquet_path)
    provenance_path = parquet_path.with_suffix(".provenance.json")
    signature_payload = {
        "translation_signature_sha256": translation_result[
            "translation_signature_sha256"
        ],
        "source_package_path": source_package_path,
        "working_h5_path": working_h5_path,
        "corrected_micasense_path": corrected_micasense_path,
        "acquisition_datetime": acquisition_datetime,
    }
    signature = hashlib.sha256(
        json.dumps(signature_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if not overwrite and provenance_path.is_file():
        try:
            previous = json.loads(provenance_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous = {}
        if previous.get("library_signature_sha256") == signature:
            return parquet_path

    def literal(value: Any) -> str:
        if value is None:
            return "NULL"
        return "'" + str(value).replace("'", "''") + "'"

    mapping_json = json.dumps(
        coefficient_rows_for_parquet(plan), sort_keys=True, separators=(",", ":")
    )
    constants = {
        "drone_platform": "drone",
        "translated_product_semantics": "landsat_like_translated",
        "translation_equation": TRANSLATION_EQUATION,
        "translation_pair": plan.translation_pair,
        "translation_source_sensor": plan.source_sensor,
        "translation_target_sensor": plan.target_sensor,
        "translation_analysis_run_id": plan.analysis_run_id,
        "translation_weighting": plan.analysis_level,
        "translation_coefficient_path": plan.coefficient_path,
        "translation_coefficient_sha256": plan.coefficient_sha256,
        "translation_coefficient_set_version": plan.coefficient_set_version,
        "translation_coefficient_statuses_json": json.dumps(
            {
                str(band.target_band_index): band.coefficient_status
                for band in plan.bands
            },
            sort_keys=True,
        ),
        "translation_source_band_names_json": json.dumps(
            {
                str(band.target_band_index): band.source_spectral_identity
                for band in plan.bands
            },
            sort_keys=True,
        ),
        "translation_target_band_names_json": json.dumps(
            {
                str(band.target_band_index): band.target_spectral_identity
                for band in plan.bands
            },
            sort_keys=True,
        ),
        "translation_evidence_boundary": plan.evidence_boundary,
        "translation_band_mapping_json": mapping_json,
        "source_package_path": source_package_path,
        "working_h5_path": working_h5_path,
        "corrected_micasense_path": corrected_micasense_path,
        "translated_product_path": translation_result["output_img"],
        "acquisition_datetime": acquisition_datetime,
    }
    temp_path = parquet_path.with_name(parquet_path.stem + "__provenance_tmp.parquet")
    temp_path.unlink(missing_ok=True)
    source_literal = literal(parquet_path.as_posix())
    target_literal = literal(temp_path.as_posix())
    select_constants = ", ".join(
        f'{literal(value)} AS "{name}"' for name, value in constants.items()
    )
    con = duckdb.connect()
    try:
        con.execute(
            f"COPY (SELECT *, {select_constants} FROM read_parquet({source_literal})) "
            f"TO {target_literal} (FORMAT PARQUET, COMPRESSION ZSTD, KV_METADATA {{'spectralbridge.reflectance_units': 'physical_reflectance_v1'}})"
        )
    finally:
        con.close()
    temp_path.replace(parquet_path)
    provenance_payload = {
        "schema_version": 1,
        "spectralbridge_version": __version__,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "library_signature_sha256": signature,
        **signature_payload,
        **constants,
    }
    provenance_path.write_text(
        json.dumps(provenance_payload, indent=2), encoding="utf-8"
    )
    return parquet_path


__all__ = [
    "DroneTranslationBand",
    "DroneTranslationPlan",
    "SUPPORTED_WEIGHTINGS",
    "TRANSLATION_EQUATION",
    "apply_drone_translation",
    "coefficient_rows_for_parquet",
    "ensure_matched_source_product",
    "enrich_translated_spectral_library",
    "load_drone_translation_plans",
    "matched_source_output_stem",
    "translated_output_stem",
]
