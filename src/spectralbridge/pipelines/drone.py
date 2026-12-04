from __future__ import annotations

import inspect
import hashlib
import json
import logging
import re
import shutil
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import duckdb
import h5py
import numpy as np
import pandas as pd

from spectralbridge import __version__
from spectralbridge.corrections import (
    BRDF_KERNEL_MATH_VERSION,
    BRDF_VALIDATION_POLICY,
    HYTOOLS_BRDF_KERNEL_CONFIG,
    NDVIBinningConfig,
    apply_brdf_correct,
    apply_topo_correct,
    fit_and_save_brdf_model,
)
from spectralbridge.envi_writer import EnviWriter, finalize_scientific_header
from spectralbridge.radiometry import Radiometry, require_radiometry
from spectralbridge.envi import hdr_to_dict, memmap_bsq
from spectralbridge.neon_cube import NeonCube
from spectralbridge.io.neon import _map_info_core, _prepare_map_info
from spectralbridge.drone_translation import (
    apply_drone_translation,
    ensure_matched_source_product,
    enrich_translated_spectral_library,
    load_drone_translation_plans,
    matched_source_output_stem,
    translated_output_stem,
)
from spectralbridge.drone_translation_registry import (
    PRODUCTION_TRANSLATION_WEIGHTING,
    packaged_drone_translation_coefficients_path,
)
from spectralbridge.polygons import (
    _describe_parquet_columns,
    _quote_identifier,
    _quote_path,
    _write_dataframe_parquet,
    extract_polygon_parquet_from_envi,
    validate_coordinate_match,
)
from spectralbridge.progress_utils import TileProgressReporter
from spectralbridge.parquet_export import parquet_exists_and_valid
from spectralbridge.utils.paths import get_package_data_path
from spectralbridge.utils_checks import is_valid_envi_pair, is_valid_json

from cross_sensor_cal.exports.schema_utils import ensure_coord_columns

LOGGER = logging.getLogger(__name__)

try:  # pragma: no cover - tqdm is optional in minimal environments
    from tqdm.auto import tqdm
except Exception:  # pragma: no cover - fallback handled locally
    tqdm = None

DRONE_TARGET_BANDS: dict[str, int] = {
    "blue": 444,
    "green": 560,
    "red": 650,
    "nir": 862,
}

_RECOGNISED_NODATA_ATTRS = (
    "Data_Ignore_Value",
    "_FillValue",
    "NoData",
    "no_data",
)
_DRONE_NODATA_PATCH_ATTRS = (
    "Data_Ignore_Value",
    "_FillValue",
    "NoData",
    "NoDataValue",
    "nodata",
    "no_data",
    "missing_value",
    "fill_value",
)
_DRONE_FALLBACK_NODATA = np.float32(-9999.0)
_DRONE_PACKAGE_DATE_RE = re.compile(
    r"(?P<month>\d{1,2})[-_](?P<day>\d{1,2})[-_](?P<year>\d{2}|\d{4})$"
)
_DRONE_TIFF_DEFAULT_WAVELENGTHS_NM = (
    444.0,
    475.0,
    531.0,
    560.0,
    650.0,
    668.0,
    705.0,
    717.0,
    740.0,
    862.0,
)
_DRONE_TIFF_DEFAULT_FWHM_NM = (
    28.0,
    32.0,
    14.0,
    27.0,
    16.0,
    14.0,
    10.0,
    12.0,
    18.0,
    57.0,
)
_DRONE_TIFF_ANCILLARY_KEYWORDS = {
    "slope": (("slope",),),
    "aspect": (("aspect",),),
    "sensor_zenith": (("sensor", "zenith"), ("view", "zenith")),
    "sensor_azimuth": (("sensor", "azimuth"), ("view", "azimuth")),
    "solar_zenith": (("solar", "zenith"), ("sun", "zenith")),
    "solar_azimuth": (("solar", "azimuth"), ("sun", "azimuth")),
}
_DRONE_STATUS_SUCCESS_EXTRACTED = "success_extracted"
_DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP = "success_qa_only_no_polygon_overlap"
_DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS = "success_qa_only_no_polygons"
_DRONE_STATUS_BLOCKED_SCIENTIFIC = "blocked_scientific"
_DRONE_STATUS_FAILED_OTHER = "failed_other"
_DRONE_NO_OVERLAP_REASONS = (
    "No pixels intersected the supplied polygons",
    "zero intersected pixels",
)
_ANSI_RESET = "\033[0m"
_ANSI_GREEN = "\033[32m"
_ANSI_YELLOW = "\033[33m"
_ANSI_RED = "\033[31m"
_DRONE_MANIFEST_ID_COLUMN = "Plot"
_DRONE_MANIFEST_DATE_COLUMN = "Day of data collection"
_DRONE_MANIFEST_TIME_COLUMN = "Mean Time of data collection (24 hr clock)"
_DRONE_DEFAULT_MANIFEST_FILENAME = "drone_field_manifest.csv"
_DRONE_DEFAULT_MANIFEST_ALIASES = {
    _DRONE_DEFAULT_MANIFEST_FILENAME,
    "Drone Field Data Macrosystems - UAS Data Processing For Extraction.csv",
}
_DRONE_SUPPORTED_INPUT_EXTENSIONS = (".h5", ".tif", ".tiff")
_DRONE_WORKING_H5_SUFFIX = "__working.h5"
_DRONE_SOLAR_VALIDATION_ATTR = "solar_geometry_validation_json"
DRONE_SOLAR_ZENITH_TOLERANCE_DEG = 5.0
DRONE_SOLAR_AZIMUTH_TOLERANCE_DEG = 5.0
_DRONE_SOLAR_REPAIR_ALGORITHM_VERSION = 1
_DRONE_SOLAR_GEOMETRY_ATTRS = (
    "solar_geometry_source",
    "acquisition_datetime_used",
    "solar_zenith_mean",
    "solar_zenith_min",
    "solar_zenith_max",
    "solar_azimuth_mean",
    "solar_azimuth_min",
    "solar_azimuth_max",
)


class DroneCorrectionUnavailableError(RuntimeError):
    """Raised when a requested drone correction cannot produce a valid output."""

    def __init__(self, message: str, audit: dict[str, Any]):
        super().__init__(message)
        self.audit = dict(audit)


class DronePipelineIncompleteError(RuntimeError):
    """A run did not satisfy its requested scientific output contract."""

    def __init__(self, message: str, results: dict[str, Any]):
        super().__init__(message)
        self.results = results


@dataclass(frozen=True)
class DroneInputSource:
    """Describe one supported discovered drone HDF5/TIFF source and its provenance."""

    source_path: Path
    source_type: str
    flight_stem: str


@dataclass(frozen=True)
class DroneOutputRequirement:
    """Describe one canonical product required by a selected drone extraction/translation workflow."""

    name: str
    kind: str
    paths: tuple[Path, ...]


def _normalise_drone_manifest_id(value: Any) -> str:
    """Normalize manifest/package identifiers for tolerant flight matching."""

    if value is None or pd.isna(value):
        return ""
    normalized = re.sub(r"[^A-Za-z0-9]+", "_", str(value or "").strip().upper())
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized


def _compact_drone_manifest_id(value: str) -> str:
    """Return an alphanumeric-only key for separator-tolerant matching."""

    return re.sub(r"[^A-Z0-9]+", "", value.upper())


def _strip_trailing_manifest_date(value: str) -> str:
    """Remove a trailing date token used in derived drone flight stems."""

    return re.sub(r"[_-]?\d{8}$", "", value).strip("_-")


def _find_manifest_column(columns: Sequence[str], expected: str) -> str | None:
    expected_norm = re.sub(r"[^a-z0-9]+", "", expected.lower())
    for column in columns:
        column_norm = re.sub(r"[^a-z0-9]+", "", str(column).lower())
        if column_norm == expected_norm:
            return str(column)
    return None


def load_drone_manifest(manifest_path: str | Path) -> dict[str, datetime]:
    """Load drone flight acquisition datetimes from a CSV manifest.

    The manifest is expected to include ``Plot``, ``Day of data collection``,
    and ``Mean Time of data collection (24 hr clock)`` columns. Flight
    identifiers are normalized to uppercase underscore-separated tokens such as
    ``AOP_GOLDHILL``. Rows with missing identifiers or malformed datetimes are
    skipped with warnings so a partially messy field manifest can still support
    valid flights.
    """

    manifest_path = Path(manifest_path)
    frame = pd.read_csv(manifest_path)
    plot_col = _find_manifest_column(frame.columns, _DRONE_MANIFEST_ID_COLUMN)
    date_col = _find_manifest_column(frame.columns, _DRONE_MANIFEST_DATE_COLUMN)
    time_col = _find_manifest_column(frame.columns, _DRONE_MANIFEST_TIME_COLUMN)
    missing = [
        label
        for label, column in (
            (_DRONE_MANIFEST_ID_COLUMN, plot_col),
            (_DRONE_MANIFEST_DATE_COLUMN, date_col),
            (_DRONE_MANIFEST_TIME_COLUMN, time_col),
        )
        if column is None
    ]
    if missing:
        raise ValueError(
            "Drone manifest is missing required column(s): "
            + ", ".join(missing)
            + f" in {manifest_path}"
        )

    manifest: dict[str, datetime] = {}
    ambiguous_ids: set[str] = set()
    for row_number, row in frame.iterrows():
        flight_id = _normalise_drone_manifest_id(row.get(plot_col))
        if not flight_id:
            LOGGER.warning(
                "[drone] Skipping manifest row %s with missing Plot value in %s",
                row_number + 2,
                manifest_path,
            )
            continue

        date_value = str(row.get(date_col, "")).strip()
        time_value = str(row.get(time_col, "")).strip()
        parsed = pd.to_datetime(
            f"{date_value} {time_value}",
            errors="coerce",
        )
        if pd.isna(parsed):
            LOGGER.warning(
                "[drone] Skipping manifest row %s for %s with malformed "
                "acquisition datetime: %r %r",
                row_number + 2,
                flight_id,
                date_value,
                time_value,
            )
            continue

        acquisition_datetime = parsed.to_pydatetime()
        if flight_id in ambiguous_ids:
            continue
        if flight_id in manifest:
            if manifest[flight_id] != acquisition_datetime:
                LOGGER.warning(
                    "[drone] Ambiguous manifest flight id %s in %s has conflicting "
                    "acquisition datetimes %s and %s; excluding the flight id",
                    flight_id,
                    manifest_path,
                    manifest[flight_id].isoformat(),
                    acquisition_datetime.isoformat(),
                )
                manifest.pop(flight_id)
                ambiguous_ids.add(flight_id)
                continue
            LOGGER.warning(
                "[drone] Duplicate manifest flight id %s in %s repeats datetime %s",
                flight_id,
                manifest_path,
                manifest[flight_id].isoformat(),
            )
            continue
        manifest[flight_id] = acquisition_datetime

    return manifest


def _resolve_drone_manifest_path(
    manifest_path: str | Path | None,
    *,
    input_path: str | Path,
) -> Path:
    """Resolve a drone manifest path with notebook-friendly relative fallbacks."""

    bundled_manifest = get_package_data_path(_DRONE_DEFAULT_MANIFEST_FILENAME)
    if manifest_path is None:
        return bundled_manifest

    requested = Path(manifest_path)
    input_path = Path(input_path)
    if requested.is_absolute():
        candidates = [requested]
    else:
        cwd = Path.cwd()
        input_candidates = (
            [input_path, cwd / input_path]
            if not input_path.is_absolute()
            else [input_path]
        )
        input_bases: list[Path] = []
        for candidate in input_candidates:
            input_bases.append(candidate)
            input_bases.append(candidate.parent)
        candidates = [cwd / requested, requested]
        for base in input_bases:
            candidates.append(base / requested)
        if requested.name in _DRONE_DEFAULT_MANIFEST_ALIASES:
            candidates.append(bundled_manifest)

    checked: list[Path] = []
    for candidate in candidates:
        candidate = candidate.expanduser()
        if candidate in checked:
            continue
        checked.append(candidate)
        if candidate.exists():
            return candidate.resolve()

    checked_text = "\n".join(f"  - {path}" for path in checked)
    raise FileNotFoundError(
        "Drone manifest CSV not found. Pass an absolute path or place/upload "
        "the manifest into the notebook working directory or drone input "
        f"folder.\nRequested: {manifest_path}\nChecked:\n{checked_text}"
    )


def lookup_flight_datetime(
    flight_id: str,
    manifest: dict[str, datetime] | None,
) -> datetime | None:
    """Return a manifest datetime for a derived drone flight identifier.

    Matching rules are deliberately conservative and deterministic:

    - identifiers are compared after uppercasing and collapsing separators to
      underscores;
    - an exact match wins first;
    - a trailing ``YYYYMMDD`` token is ignored, so ``AOP_GOLDHILL_20230814``
      matches manifest row ``AOP_GOLDHILL``;
    - if needed, separators are ignored for compact matching, so ``SPR1``
      matches manifest row ``SPR-1``;
    - if neither rule matches, the longest manifest key that prefixes the
      derived flight stem wins.
    """

    if not manifest:
        return None

    normalized = _normalise_drone_manifest_id(flight_id)
    if normalized in manifest:
        return manifest[normalized]

    without_date = _strip_trailing_manifest_date(normalized)
    if without_date in manifest:
        return manifest[without_date]

    compact_without_date = _compact_drone_manifest_id(without_date)
    for candidate, acquisition_datetime in sorted(
        manifest.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        if compact_without_date == _compact_drone_manifest_id(candidate):
            return acquisition_datetime

    for candidate in sorted(manifest, key=len, reverse=True):
        if normalized.startswith(f"{candidate}_"):
            return manifest[candidate]
    return None


def clean_name(name: str) -> str:
    """Normalise a source name minimally for filesystem-safe output filenames."""

    safe = "".join(
        ch if ch.isalnum() or ch in {"-", "_", "."} else "_" for ch in str(name)
    )
    while "__" in safe:
        safe = safe.replace("__", "_")
    return safe.strip("._") or "drone"


def _drone_file_fingerprint(path: str | Path) -> dict[str, Any]:
    candidate = Path(path).expanduser().resolve()
    stat = candidate.stat()
    return {
        "path": str(candidate),
        "size_bytes": int(stat.st_size),
        "modified_time_ns": int(stat.st_mtime_ns),
    }


def _drone_stage_signature(
    stage: str,
    *,
    inputs: Sequence[str | Path],
    configuration: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    payload = {
        "schema_version": 1,
        "stage": stage,
        "inputs": [_drone_file_fingerprint(path) for path in inputs if Path(path).is_file()],
        "configuration": configuration,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest(), payload


def _write_drone_stage_record(
    path: Path,
    *,
    signature: str,
    payload: dict[str, Any],
    outputs: Sequence[Path],
    status: str = "complete",
) -> Path:
    record = {
        **payload,
        "status": status,
        "stage_signature_sha256": signature,
        "outputs": [str(output) for output in outputs],
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
    temporary = path.with_suffix(path.suffix + ".tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)
    return path


def _drone_stage_matches(path: Path, signature: str) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if record.get("status") != "complete":
        return None
    if record.get("stage_signature_sha256") != signature:
        return None
    return record


def _drone_package_dir(h5_path: str | Path) -> Path:
    """Return the nearest drone export package folder, or the direct parent."""

    path = Path(h5_path)
    for parent in path.parents:
        if "exportpackage" in parent.name.lower():
            return parent
    return path.parent


def derive_drone_flight_stem(h5_path: str | Path) -> str:
    """Derive a drone flight stem from the package folder rather than the inner HDF5."""

    package_name = _drone_package_dir(h5_path).name
    package_core = re.sub(r"(?i)(?:[-_\s]*exportpackage)$", "", package_name).strip(
        "-_ "
    )

    date_match = _DRONE_PACKAGE_DATE_RE.search(package_core)
    if date_match:
        prefix = clean_name(
            package_core[: date_match.start()].strip("-_ ").replace("-", "_")
        )
        year = date_match.group("year")
        year = f"20{year}" if len(year) == 2 else year
        date_token = (
            f"{year}"
            f"{int(date_match.group('month')):02d}"
            f"{int(date_match.group('day')):02d}"
        )
        stem = "_".join(part for part in (prefix, date_token) if part)
        return stem or date_token

    stem = clean_name(package_core.replace("-", "_"))
    return stem or clean_name(package_name.replace("-", "_"))


def build_drone_output_paths(
    output_root: str | Path,
    *,
    flight_stem: str,
) -> dict[str, Path]:
    """Return per-flight drone paths under a dedicated flight directory."""

    flight_dir = Path(output_root) / flight_stem
    return {
        "flight_dir": flight_dir,
        "working_h5": flight_dir / f"{flight_stem}__working.h5",
        "envi_stem": flight_dir / f"{flight_stem}__envi",
        "corrected_stem": flight_dir / f"{flight_stem}__corrected",
        "full_parquet": flight_dir / f"{flight_stem}__full.parquet",
        "polygon_parquet": flight_dir / f"{flight_stem}__polygons.parquet",
        "polygon_index": flight_dir / f"{flight_stem}__polygon_index.parquet",
        "overlay_debug_png": flight_dir / f"{flight_stem}__overlay_debug.png",
        "qa_png": flight_dir / f"{flight_stem}__qa.png",
        "qa_json": flight_dir / f"{flight_stem}__qa.json",
        "identity_manifest": flight_dir / "spectralbridge_flightline.json",
    }


def _write_drone_flightline_identity(
    path: Path,
    *,
    flight_stem: str,
    acquisition_datetime: datetime | None,
    source_path: Path,
    source_type: str,
) -> Path:
    """Write the generic scientific identity contract consumed by bulk."""

    site = _strip_trailing_manifest_date(_normalise_drone_manifest_id(flight_stem))
    payload = {
        "schema_version": 1,
        "flightline_id": flight_stem,
        "site": site or None,
        "acquisition_date": (
            acquisition_datetime.astimezone(timezone.utc).date().isoformat()
            if acquisition_datetime is not None
            else None
        ),
        "platform": "drone",
        "authoritative_source_path": str(source_path.resolve()),
        "authoritative_source_type": source_type,
    }
    return _write_json(path, payload)


def required_drone_outputs(
    path_map: dict[str, Path],
    *,
    extraction_mode: str,
    translation_targets: Sequence[str] = (),
    translation_naming_style: str = "legacy",
    include_report: bool = False,
) -> tuple[DroneOutputRequirement, ...]:
    """Describe the per-flight artifacts required by the requested workflow.

    The same contract drives final validation and orchestration tests. Optional
    actual-Landsat comparison is excluded because scene availability is external.
    """

    stem = path_map["flight_dir"].name
    envi_stem = path_map["envi_stem"]
    corrected_stem = path_map["corrected_stem"]
    requirements = [
        DroneOutputRequirement(
            "flight_identity", "json", (path_map["identity_manifest"],)
        ),
        DroneOutputRequirement("working_h5", "h5", (path_map["working_h5"],)),
        DroneOutputRequirement(
            "working_stage", "stage", (path_map["working_h5"].with_suffix(".stage.json"),)
        ),
        DroneOutputRequirement(
            "envi", "envi", (envi_stem.with_suffix(".img"), envi_stem.with_suffix(".hdr"))
        ),
        DroneOutputRequirement(
            "envi_stage", "stage",
            (envi_stem.with_name(envi_stem.name + "__export.stage.json"),),
        ),
        DroneOutputRequirement(
            "corrected_native", "envi",
            (corrected_stem.with_suffix(".img"), corrected_stem.with_suffix(".hdr")),
        ),
        DroneOutputRequirement(
            "correction_stage", "stage",
            (corrected_stem.with_name(corrected_stem.name + "__correction.stage.json"),),
        ),
        DroneOutputRequirement("flight_qa", "files", (path_map["qa_png"],)),
        DroneOutputRequirement("flight_qa_json", "json", (path_map["qa_json"],)),
    ]
    if extraction_mode == "full":
        requirements.append(
            DroneOutputRequirement("full_library", "parquet", (path_map["full_parquet"],))
        )
    elif extraction_mode == "polygon":
        requirements.extend(
            (
                DroneOutputRequirement("polygon_index", "parquet", (path_map["polygon_index"],)),
                DroneOutputRequirement("polygon_library", "parquet", (path_map["polygon_parquet"],)),
            )
        )
    elif extraction_mode != "qa_only":
        raise ValueError(f"Unsupported drone extraction mode: {extraction_mode}")
    matched_sources: set[str] = set()
    for target in translation_targets:
        source_sensor = (
            "MicaSense_to-match_TM_and_ETM+"
            if target in {"Landsat_5_TM", "Landsat_7_ETM+"}
            else "MicaSense_to-match_OLI_and_OLI-2"
        )
        if source_sensor not in matched_sources:
            source_stem = matched_source_output_stem(
                path_map["flight_dir"], stem, source_sensor
            )
            requirements.append(
                DroneOutputRequirement(
                    f"matched_source_{source_sensor}",
                    "envi",
                    (source_stem.with_suffix(".img"), source_stem.with_suffix(".hdr")),
                )
            )
            matched_sources.add(source_sensor)
        target_stem = translated_output_stem(path_map["flight_dir"], stem, target, naming_style=translation_naming_style)
        requirements.extend(
            (
                DroneOutputRequirement(
                    f"translated_{target}", "envi",
                    (target_stem.with_suffix(".img"), target_stem.with_suffix(".hdr")),
                ),
                DroneOutputRequirement(
                    f"translation_provenance_{target}", "json",
                    (target_stem.with_name(target_stem.name + "__translation.json"),),
                ),
                DroneOutputRequirement(
                    f"translation_qa_{target}", "files",
                    (target_stem.with_name(target_stem.name + "__translation_qa.png"),),
                ),
                DroneOutputRequirement(
                    f"translation_qa_json_{target}", "json",
                    (target_stem.with_name(target_stem.name + "__translation_qa.json"),),
                ),
                DroneOutputRequirement(
                    f"translation_publication_{target}", "files",
                    (
                        path_map["flight_dir"] / "qa_publication" /
                        (target_stem.name + "__translation_quality.png"),
                        path_map["flight_dir"] / "qa_publication" /
                        (target_stem.name + "__translation_quality.pdf"),
                    ),
                ),
            )
        )
        if extraction_mode in {"full", "polygon"}:
            suffix = ".parquet" if extraction_mode == "full" else "__polygons.parquet"
            library = (
                target_stem.with_suffix(suffix)
                if extraction_mode == "full"
                else target_stem.with_name(target_stem.name + suffix)
            )
            requirements.append(
                DroneOutputRequirement(f"translated_library_{target}", "parquet", (library,))
            )
    if include_report:
        root = path_map["flight_dir"].parent
        requirements.extend(
            (
                DroneOutputRequirement("qa_report_pdf", "pdf", (root / "qa_summary.pdf",)),
                DroneOutputRequirement(
                    "qa_summary_png", "files", (root / "qa" / "summary" / "drone_qa_summary.png",)
                ),
                DroneOutputRequirement(
                    "qa_summary_json", "json", (root / "qa" / "summary" / "drone_qa_summary.json",)
                ),
                DroneOutputRequirement(
                    "qa_report_stage", "stage", (root / "qa" / "report.stage.json",)
                ),
            )
        )
    return tuple(requirements)


def _invalid_drone_outputs(
    requirements: Sequence[DroneOutputRequirement],
) -> list[str]:
    invalid: list[str] = []
    for requirement in requirements:
        paths = requirement.paths
        if requirement.kind == "envi":
            valid = is_valid_envi_pair(paths[0], paths[1])
            if valid:
                try:
                    cube = memmap_bsq(paths[0], hdr_to_dict(paths[1]))
                    valid = cube.size > 0
                    del cube
                except (OSError, ValueError, KeyError, RuntimeError, TypeError):
                    valid = False
        elif requirement.kind == "h5":
            try:
                with h5py.File(paths[0], "r") as h5_file:
                    _find_drone_reflectance_dataset(h5_file)
                valid = True
            except (OSError, KeyError):
                valid = False
        elif requirement.kind == "parquet":
            valid = parquet_exists_and_valid(paths[0])
        elif requirement.kind == "pdf":
            try:
                with paths[0].open("rb") as stream:
                    valid = stream.read(4) == b"%PDF"
            except OSError:
                valid = False
        elif requirement.kind in {"json", "stage"}:
            valid = is_valid_json(paths[0])
            if valid and requirement.kind == "stage":
                try:
                    valid = json.loads(paths[0].read_text(encoding="utf-8")).get("status") == "complete"
                except (OSError, ValueError):
                    valid = False
        else:
            valid = all(path.is_file() and path.stat().st_size > 0 for path in paths)
        if not valid:
            invalid.append(f"{requirement.name}: {', '.join(str(path) for path in paths)}")
    return invalid


def _drone_path_matches_keywords(path: Path, keyword_groups: Sequence[Sequence[str]]) -> bool:
    stem_lower = path.stem.lower()
    return any(all(token in stem_lower for token in group) for group in keyword_groups)


def _is_drone_ancillary_tiff(path: str | Path) -> bool:
    candidate = Path(path)
    return any(
        _drone_path_matches_keywords(candidate, keyword_groups)
        for keyword_groups in _DRONE_TIFF_ANCILLARY_KEYWORDS.values()
    )


def _discover_drone_input_sources(input_path: str | Path) -> list[DroneInputSource]:
    root = Path(input_path)
    if root.is_file():
        candidates = [root]
    elif root.exists():
        tif_candidates = sorted(root.rglob("*.tif")) + sorted(root.rglob("*.tiff"))
        candidates = sorted(root.rglob("*.h5")) + tif_candidates
    else:
        return []

    sources_by_stem: dict[str, DroneInputSource] = {}
    for candidate in candidates:
        suffix = candidate.suffix.lower()
        if suffix == ".h5":
            if candidate.name.lower().endswith(_DRONE_WORKING_H5_SUFFIX):
                LOGGER.info(
                    "[drone] Ignoring derived working H5 during source discovery: %s",
                    candidate,
                )
                continue
            source_type = "h5"
        elif suffix in {".tif", ".tiff"}:
            if _is_drone_ancillary_tiff(candidate):
                continue
            source_type = "tiff"
        else:
            continue

        flight_stem = derive_drone_flight_stem(candidate)
        existing = sources_by_stem.get(flight_stem)
        if existing is not None:
            if existing.source_type == "h5":
                continue
            if source_type == "h5":
                sources_by_stem[flight_stem] = DroneInputSource(
                    source_path=candidate,
                    source_type=source_type,
                    flight_stem=flight_stem,
                )
                continue
            raise ValueError(
                "Duplicate drone flight stem derived within one run: "
                f"{flight_stem} from {existing.source_path} and {candidate}. "
                "Package-folder naming must remain unique per flight."
            )

        sources_by_stem[flight_stem] = DroneInputSource(
            source_path=candidate,
            source_type=source_type,
            flight_stem=flight_stem,
        )

    return sorted(
        sources_by_stem.values(),
        key=lambda item: (str(_drone_package_dir(item.source_path)), item.source_path.name),
    )


def _find_drone_tiff_ancillary(package_dir: Path, key: str) -> Path | None:
    keyword_groups = _DRONE_TIFF_ANCILLARY_KEYWORDS[key]
    for candidate in sorted(package_dir.glob("*.tif")) + sorted(package_dir.glob("*.tiff")):
        if _drone_path_matches_keywords(candidate, keyword_groups):
            return candidate
    return None


def _normalise_tiff_spectral_vector(
    values: Sequence[float] | np.ndarray | None,
    *,
    field_name: str,
    band_count: int,
    default_values: Sequence[float],
) -> np.ndarray:
    if values is None:
        if band_count != len(default_values):
            raise ValueError(
                f"TIFF source has {band_count} bands but no explicit {field_name} were provided. "
                f"Default {field_name} are only available for {len(default_values)}-band sources."
            )
        values = default_values

    array = np.asarray(values, dtype=np.float32).reshape(-1)
    if array.size != band_count:
        raise ValueError(
            f"TIFF {field_name} length {array.size} does not match reflectance band count {band_count}."
        )
    return array


def _read_drone_tiff_raster(path: str | Path) -> tuple[np.ndarray, str, Any, float | None]:
    try:
        import rasterio
    except Exception as exc:  # pragma: no cover - optional dependency guard
        raise RuntimeError(
            "rasterio is required for TIFF-backed drone inputs."
        ) from exc

    with rasterio.open(path) as src:
        data = src.read()
        crs_wkt = src.crs.to_wkt() if src.crs is not None else ""
        transform = src.transform
        nodata = src.nodata
    return np.asarray(data, dtype=np.float32), crs_wkt, transform, nodata


def _drone_grid_transforms_match(reference: Any, candidate: Any, shape: tuple[int, int]) -> bool:
    """Accept only coordinate-roundoff differences on an otherwise identical grid.

    Four outer corners bound affine displacement everywhere in the raster.
    Eight float64 coordinate ULPs allow arithmetic/geotransform serialization
    roundoff, not a pixel-based registration tolerance. Arrays are never warped.
    Shape and CRS equality are checked separately by the caller.
    """
    height, width = shape
    corners = ((0, 0), (width, 0), (0, height), (width, height))
    expected = np.asarray([reference * corner for corner in corners], dtype=np.float64)
    actual = np.asarray([candidate * corner for corner in corners], dtype=np.float64)
    if not np.isfinite(expected).all() or not np.isfinite(actual).all():
        return False
    budget = 8 * np.maximum(np.spacing(np.abs(expected)), np.spacing(np.abs(actual)))
    return bool(np.all(np.abs(expected - actual) <= budget))


def _validate_drone_tiff_ancillary_alignment(
    reflectance_path: Path,
    reflectance_shape: tuple[int, int],
    reflectance_transform: Any,
    reflectance_crs_wkt: str,
    ancillary_path: Path,
) -> np.ndarray:
    try:
        import rasterio
    except Exception as exc:  # pragma: no cover - optional dependency guard
        raise RuntimeError(
            "rasterio is required for TIFF-backed drone inputs."
        ) from exc

    with rasterio.open(ancillary_path) as src:
        array = src.read(1)
        if array.shape != reflectance_shape:
            raise ValueError(
                f"Ancillary TIFF {ancillary_path} has shape {array.shape} which does not match "
                f"reflectance TIFF {reflectance_path} shape {reflectance_shape}."
            )
        if not _drone_grid_transforms_match(reflectance_transform, src.transform, reflectance_shape):
            raise ValueError(
                f"Ancillary TIFF {ancillary_path} transform does not match reflectance TIFF {reflectance_path}."
            )
        ancillary_crs_wkt = src.crs.to_wkt() if src.crs is not None else ""
        if ancillary_crs_wkt != reflectance_crs_wkt:
            raise ValueError(
                f"Ancillary TIFF {ancillary_path} CRS does not match reflectance TIFF {reflectance_path}."
            )
        return np.asarray(array, dtype=np.float32)


def _build_drone_tiff_map_info(transform: Any, crs_wkt: str) -> str:
    # This contract stores axis-aligned, east-right / north-up grids only.
    # Reject unsupported geometry rather than detaching arrays from locations.
    if not np.isfinite(tuple(transform)[:6]).all():
        raise ValueError("Drone TIFF spatial transform must be finite.")
    if transform.b != 0 or transform.d != 0:
        raise ValueError("Drone TIFF rotation/shear is unsupported; provide a validated north-up source.")
    if transform.a <= 0 or transform.e >= 0:
        raise ValueError("Drone TIFF must be east-right and north-up (a > 0, e < 0); no automatic flips are applied.")
    from rasterio.crs import CRS

    if not crs_wkt or not CRS.from_wkt(crs_wkt).is_projected:
        raise ValueError("Drone TIFF requires a valid projected CRS.")
    xres = float(transform.a)
    yres = abs(float(transform.e))
    ulx = float(transform.c)
    uly = float(transform.f)
    zone = 0
    hemisphere = "North"

    epsg: int | None = None
    try:
        from rasterio.crs import CRS

        epsg = CRS.from_wkt(crs_wkt).to_epsg()
    except Exception:
        epsg_match = re.search(r"EPSG\",\"(\d+)\"", crs_wkt) or re.search(
            r"ID\[\"EPSG\",\s*(\d+)\]", crs_wkt
        )
        if epsg_match:
            epsg = int(epsg_match.group(1))
    if epsg is not None:
        if 32601 <= epsg <= 32660:
            zone = epsg - 32600
            hemisphere = "North"
        elif 32701 <= epsg <= 32760:
            zone = epsg - 32700
            hemisphere = "South"

    if zone > 0:
        return (
            f"UTM, 1.000, 1.000, {ulx:.17g}, {uly:.17g}, {xres:.17g}, {yres:.17g}, "
            f"{zone}, {hemisphere}, WGS-84, units=Meters"
        )

    return f"Arbitrary, 1.000, 1.000, {ulx:.17g}, {uly:.17g}, {xres:.17g}, {yres:.17g}"


def _coerce_acquisition_datetime(value: datetime | str | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    parsed = pd.to_datetime(str(value), errors="coerce")
    if pd.isna(parsed):
        raise ValueError(f"Could not parse acquisition datetime: {value!r}")
    return parsed.to_pydatetime()


def _resolve_acquisition_datetime_timezone(
    value: datetime | str | None,
    *,
    naive_timezone: str | None,
) -> datetime | None:
    """Return an aware acquisition time without guessing a missing timezone."""

    acquired = _coerce_acquisition_datetime(value)
    if acquired is None or acquired.tzinfo is not None:
        return acquired
    if naive_timezone is None:
        return None
    zone = ZoneInfo(naive_timezone)
    first = acquired.replace(tzinfo=zone, fold=0)
    second = acquired.replace(tzinfo=zone, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise ValueError(
            "Acquisition datetime is an ambiguous daylight-saving wall time; "
            "supply an explicitly offset timestamp."
        )
    return first


def _datetime_to_utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _drone_pixel_lon_lat(
    *,
    transform: Any,
    crs_wkt: str,
    shape: tuple[int, int],
) -> tuple[np.ndarray, np.ndarray]:
    """Return per-pixel longitude/latitude arrays from a raster transform/CRS."""

    try:
        import rasterio.transform
        from rasterio.crs import CRS
        from rasterio.warp import transform as warp_transform
    except Exception as exc:  # pragma: no cover - rasterio is a runtime dependency
        raise RuntimeError(
            "rasterio is required to compute manifest-derived drone solar geometry."
        ) from exc

    rows, cols = np.indices(shape, dtype=np.float64)
    xs, ys = rasterio.transform.xy(transform, rows, cols, offset="center")
    x_flat = np.asarray(xs, dtype=np.float64).ravel()
    y_flat = np.asarray(ys, dtype=np.float64).ravel()

    if not crs_wkt:
        raise ValueError(
            "Cannot compute manifest-derived solar geometry because the "
            "reflectance TIFF has no CRS."
        )
    source_crs = CRS.from_wkt(crs_wkt)
    lon_flat, lat_flat = warp_transform(source_crs, "EPSG:4326", x_flat, y_flat)
    lon = np.asarray(lon_flat, dtype=np.float64).reshape(shape)
    lat = np.asarray(lat_flat, dtype=np.float64).reshape(shape)
    return lon, lat


def _compute_solar_geometry_arrays(
    *,
    acquisition_datetime: datetime,
    longitude: np.ndarray,
    latitude: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute approximate solar zenith/azimuth rasters for a UTC acquisition time."""

    dt_utc = _datetime_to_utc_naive(acquisition_datetime)
    day_of_year = dt_utc.timetuple().tm_yday
    fractional_hour = (
        dt_utc.hour
        + dt_utc.minute / 60.0
        + dt_utc.second / 3600.0
        + dt_utc.microsecond / 3_600_000_000.0
    )
    gamma = 2.0 * np.pi / 365.0 * (day_of_year - 1.0 + (fractional_hour - 12.0) / 24.0)
    declination = (
        0.006918
        - 0.399912 * np.cos(gamma)
        + 0.070257 * np.sin(gamma)
        - 0.006758 * np.cos(2.0 * gamma)
        + 0.000907 * np.sin(2.0 * gamma)
        - 0.002697 * np.cos(3.0 * gamma)
        + 0.00148 * np.sin(3.0 * gamma)
    )
    equation_of_time = 229.18 * (
        0.000075
        + 0.001868 * np.cos(gamma)
        - 0.032077 * np.sin(gamma)
        - 0.014615 * np.cos(2.0 * gamma)
        - 0.040849 * np.sin(2.0 * gamma)
    )
    minutes_utc = fractional_hour * 60.0
    true_solar_time = (minutes_utc + equation_of_time + 4.0 * longitude) % 1440.0
    hour_angle = np.deg2rad(true_solar_time / 4.0 - 180.0)
    lat_rad = np.deg2rad(latitude)

    cos_zenith = (
        np.sin(lat_rad) * np.sin(declination)
        + np.cos(lat_rad) * np.cos(declination) * np.cos(hour_angle)
    )
    zenith = np.rad2deg(np.arccos(np.clip(cos_zenith, -1.0, 1.0)))
    azimuth = (
        np.rad2deg(
            np.arctan2(
                np.sin(hour_angle),
                np.cos(hour_angle) * np.sin(lat_rad)
                - np.tan(declination) * np.cos(lat_rad),
            )
        )
        + 180.0
    ) % 360.0
    return zenith.astype(np.float32), azimuth.astype(np.float32)


def _solar_geometry_stats(
    solar_zenith: np.ndarray | float,
    solar_azimuth: np.ndarray | float,
) -> dict[str, float]:
    zenith = np.asarray(solar_zenith, dtype=np.float32)
    azimuth = np.asarray(solar_azimuth, dtype=np.float32)
    return {
        "solar_zenith_mean": float(np.nanmean(zenith)),
        "solar_zenith_min": float(np.nanmin(zenith)),
        "solar_zenith_max": float(np.nanmax(zenith)),
        "solar_azimuth_mean": float(np.nanmean(azimuth)),
        "solar_azimuth_min": float(np.nanmin(azimuth)),
        "solar_azimuth_max": float(np.nanmax(azimuth)),
    }


def _write_solar_geometry_attrs(
    metadata_group: h5py.Group,
    *,
    source: str,
    acquisition_datetime: datetime | None,
    solar_zenith: np.ndarray | float,
    solar_azimuth: np.ndarray | float,
) -> None:
    stats = _solar_geometry_stats(solar_zenith, solar_azimuth)
    metadata_group.attrs["solar_geometry_source"] = source
    metadata_group.attrs["acquisition_datetime_used"] = (
        _datetime_to_utc_naive(acquisition_datetime).isoformat()
        if acquisition_datetime is not None
        else ""
    )
    for key, value in stats.items():
        metadata_group.attrs[key] = value


def _drone_h5_metadata_group(h5_file: h5py.File) -> h5py.Group | None:
    reflectance = _find_drone_reflectance_dataset(h5_file)
    metadata = h5_file.get(f"{reflectance.parent.name}/Metadata")
    return metadata if isinstance(metadata, h5py.Group) else None


def _find_drone_solar_dataset(
    metadata: h5py.Group, *, angle: str
) -> h5py.Dataset | None:
    aliases = (
        f"solar_{angle}_angle",
        f"to_sun_{angle}_angle",
        f"mean_solar_{angle}_angle",
    )
    found: dict[str, h5py.Dataset] = {}

    def visit(name: str, item: h5py.Group | h5py.Dataset) -> None:
        if isinstance(item, h5py.Dataset):
            key = name.rsplit("/", 1)[-1].lower().replace("-", "_")
            if key in aliases:
                found.setdefault(key, item)

    metadata.visititems(visit)
    return next((found[name] for name in aliases if name in found), None)


def _summarize_h5_angle(dataset: h5py.Dataset) -> tuple[float, float, float] | None:
    """Calculate descriptive angle statistics without loading a full raster."""

    count = 0
    total = 0.0
    minimum = float("inf")
    maximum = float("-inf")
    if dataset.ndim == 0:
        chunks = (dataset[()],)
    else:
        values_per_row = int(np.prod(dataset.shape[1:], dtype=np.int64))
        rows_per_chunk = max(1, min(256, 1_000_000 // max(1, values_per_row)))
        chunks = (
            dataset[start : start + rows_per_chunk]
            for start in range(0, dataset.shape[0], rows_per_chunk)
        )
    for chunk in chunks:
        values = np.asarray(chunk, dtype=np.float64)
        finite = values[np.isfinite(values)]
        if finite.size:
            count += int(finite.size)
            total += float(np.sum(finite, dtype=np.float64))
            minimum = min(minimum, float(np.min(finite)))
            maximum = max(maximum, float(np.max(finite)))
    if not count:
        return None
    return total / count, minimum, maximum


def _ensure_drone_working_h5_solar_aliases(path: Path) -> None:
    """Expose supported legacy sun-angle names in a run-owned working H5.

    HDF5 hard links add no raster copy and leave the original input untouched.
    This also upgrades valid working files from interrupted older runs in place.
    """

    links: dict[str, str] = {}
    metadata_path: str | None = None
    with h5py.File(path, "r") as h5_file:
        metadata = _drone_h5_metadata_group(h5_file)
        if metadata is None:
            return
        metadata_path = metadata.name
        for angle in ("zenith", "azimuth"):
            canonical = f"Solar_{angle.capitalize()}_Angle"
            if canonical in metadata:
                continue
            source = _find_drone_solar_dataset(metadata, angle=angle)
            if source is not None and source.name.rsplit("/", 1)[-1] != canonical:
                links[canonical] = source.name
    if not links:
        return
    with h5py.File(path, "r+") as h5_file:
        metadata = h5_file[metadata_path]
        for canonical, source_path in links.items():
            metadata[canonical] = h5_file[source_path]


def summarize_drone_h5_solar_geometry(h5_path: str | Path) -> dict[str, Any]:
    """Return solar geometry provenance and summary stats for a drone working H5."""

    h5_path = Path(h5_path)
    summary: dict[str, Any] = {
        "solar_geometry_source": "missing",
        "acquisition_datetime_used": None,
        "solar_zenith_mean": None,
        "solar_zenith_min": None,
        "solar_zenith_max": None,
        "solar_azimuth_mean": None,
        "solar_azimuth_min": None,
        "solar_azimuth_max": None,
    }

    try:
        h5_file_context = h5py.File(h5_path, "r")
    except OSError as exc:
        LOGGER.warning(
            "[drone] Could not read solar geometry summary from %s: %s",
            h5_path,
            exc,
        )
        return summary

    with h5_file_context as h5_file:
        metadata_group = _drone_h5_metadata_group(h5_file)
        if metadata_group is None:
            return summary

        source = metadata_group.attrs.get("solar_geometry_source")
        if isinstance(source, bytes):
            source = source.decode("utf-8")
        acquisition = metadata_group.attrs.get("acquisition_datetime_used")
        if isinstance(acquisition, bytes):
            acquisition = acquisition.decode("utf-8")
        summary["solar_geometry_source"] = str(source or "missing")
        summary["acquisition_datetime_used"] = str(acquisition or "") or None
        validation = metadata_group.attrs.get(_DRONE_SOLAR_VALIDATION_ATTR)
        if isinstance(validation, bytes):
            validation = validation.decode("utf-8")
        if validation:
            try:
                summary["solar_geometry_validation"] = json.loads(str(validation))
            except json.JSONDecodeError:
                summary["solar_geometry_validation"] = {
                    "solar_geometry_validation_status": "INVALID",
                    "blocking_reason_code": "invalid_solar_validation_metadata",
                }

        zenith = _find_drone_solar_dataset(metadata_group, angle="zenith")
        azimuth = _find_drone_solar_dataset(metadata_group, angle="azimuth")
        zenith_stats = _summarize_h5_angle(zenith) if zenith is not None else None
        azimuth_stats = _summarize_h5_angle(azimuth) if azimuth is not None else None
        if zenith_stats is not None and azimuth_stats is not None:
            for angle, stats in (("zenith", zenith_stats), ("azimuth", azimuth_stats)):
                for label, value in zip(("mean", "min", "max"), stats, strict=True):
                    summary[f"solar_{angle}_{label}"] = value
            if summary["solar_geometry_source"] == "missing":
                summary["solar_geometry_source"] = "raster"
        else:
            for key in _DRONE_SOLAR_GEOMETRY_ATTRS[2:]:
                if key in metadata_group.attrs:
                    summary[key] = float(metadata_group.attrs[key])

    return summary


def _circular_angle_difference(left: float, right: float) -> float:
    """Signed smallest difference in degrees, including the 0/360 boundary."""

    return (left - right + 180.0) % 360.0 - 180.0


def _circular_mean_h5_angle(dataset: h5py.Dataset | None) -> float | None:
    """Read azimuth in bounded chunks and average directions, not numbers."""

    if dataset is None:
        return None
    sine = cosine = 0.0
    count = 0
    values_per_row = int(np.prod(dataset.shape[1:], dtype=np.int64)) if dataset.ndim else 1
    rows_per_chunk = max(1, min(256, 1_000_000 // max(1, values_per_row)))
    chunks = (
        (dataset[()],) if dataset.ndim == 0 else
        (dataset[start : start + rows_per_chunk] for start in range(0, dataset.shape[0], rows_per_chunk))
    )
    for chunk in chunks:
        values = np.asarray(chunk, dtype=np.float64)
        finite = np.deg2rad(values[np.isfinite(values)])
        sine += float(np.sum(np.sin(finite), dtype=np.float64))
        cosine += float(np.sum(np.cos(finite), dtype=np.float64))
        count += int(finite.size)
    if not count or np.hypot(sine, cosine) / count < 1e-6:
        return None
    mean = float(np.rad2deg(np.arctan2(sine, cosine)) % 360.0)
    return 0.0 if np.isclose(mean, 360.0, atol=1e-10) else mean


def _drone_h5_scene_center(h5_file: h5py.File) -> tuple[float, float]:
    """Get scene-center (longitude, latitude) without reading image pixels."""

    from rasterio.crs import CRS
    from rasterio.warp import transform as warp_transform

    reflectance = _find_drone_reflectance_dataset(h5_file)
    coordinate = h5_file.get(f"{reflectance.parent.name}/Metadata/Coordinate_System")
    if not isinstance(coordinate, h5py.Group):
        raise ValueError("H5 Coordinate_System metadata is missing")
    map_dataset = coordinate.get("Map_Info")
    crs_dataset = coordinate.get("Coordinate_System_String")
    if not isinstance(map_dataset, h5py.Dataset) or not isinstance(crs_dataset, h5py.Dataset):
        raise ValueError("H5 Map_Info or Coordinate_System_String is missing")
    map_info = _prepare_map_info(map_dataset[()])
    ref_x, ref_y, easting, northing, pixel_x, pixel_y = _map_info_core(map_info)
    crs_value = crs_dataset[()]
    crs_text = crs_value.decode("utf-8") if isinstance(crs_value, bytes) else str(crs_value)
    crs = CRS.from_user_input(crs_text)
    lines, columns = reflectance.shape[:2]
    x = easting + (((columns - 1) / 2.0 + 1.0) - ref_x) * pixel_x
    y = northing - (((lines - 1) / 2.0 + 1.0) - ref_y) * abs(pixel_y)
    lon, lat = warp_transform(crs, "EPSG:4326", [x], [y])
    return float(lon[0]), float(lat[0])


def _h5_angle_metadata(dataset: h5py.Dataset | None) -> dict[str, Any] | None:
    if dataset is None:
        return None
    return {
        "path": dataset.name,
        "dtype": str(dataset.dtype),
        "shape": list(dataset.shape),
        "attributes": {str(key): str(value) for key, value in dataset.attrs.items()},
    }


def diagnose_drone_h5_solar_geometry(
    h5_path: str | Path,
    *,
    acquisition_datetime: datetime | str | None = None,
    naive_timezone: str | None = None,
    candidate_timezones: Sequence[str] = ("UTC",),
    solar_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare source H5 angles with scene-center solar position, read-only.

    Naive timestamps have unknown provenance unless ``naive_timezone`` is
    explicitly supplied. Candidate interpretations are informational only.
    Thresholds (5/20 degrees) are deliberately provisional review bands, not
    a calibration or permission to replace supplied correction geometry.
    """

    h5_path = Path(h5_path)
    diagnostic: dict[str, Any] = {
        **(solar_summary if solar_summary is not None else summarize_drone_h5_solar_geometry(h5_path)),
        "h5_path": str(h5_path),
        "acquisition_datetime": None,
        "datetime_timezone_interpretation": None,
        "scene_center_latitude": None,
        "scene_center_longitude": None,
        "source_solar_zenith": None,
        "source_solar_azimuth": None,
        "expected_solar_zenith_deg": None,
        "expected_solar_azimuth_deg": None,
        "solar_zenith_difference_deg": None,
        "solar_azimuth_difference_deg": None,
        "supplied_solar_azimuth_circular_mean_deg": None,
        "candidate_positions": {},
        "solar_geometry_consistency_status": "NOT_EVALUATED",
        "solar_geometry_consistency_reason": None,
    }
    with h5py.File(h5_path, "r") as h5_file:
        metadata = _drone_h5_metadata_group(h5_file)
        if metadata is None:
            diagnostic["solar_geometry_consistency_reason"] = "H5 reflectance metadata is missing"
            return diagnostic
        zenith = _find_drone_solar_dataset(metadata, angle="zenith")
        azimuth = _find_drone_solar_dataset(metadata, angle="azimuth")
        diagnostic["source_solar_zenith"] = _h5_angle_metadata(zenith)
        diagnostic["source_solar_azimuth"] = _h5_angle_metadata(azimuth)
        diagnostic["supplied_solar_azimuth_circular_mean_deg"] = _circular_mean_h5_angle(azimuth)
        # Working-H5 canonical names may be hard links to original Logs arrays.
        logs = metadata.get("Logs")
        if isinstance(logs, h5py.Group):
            for angle, selected in (("zenith", zenith), ("azimuth", azimuth)):
                candidate = logs.get(f"Solar_{angle.capitalize()}_Angle")
                if isinstance(candidate, h5py.Dataset) and selected is not None and candidate.id == selected.id:
                    diagnostic[f"source_solar_{angle}"]["original_path"] = candidate.name
        try:
            longitude, latitude = _drone_h5_scene_center(h5_file)
        except (KeyError, ValueError, RuntimeError) as exc:
            diagnostic["solar_geometry_consistency_reason"] = f"Scene georeference unavailable: {exc}"
            return diagnostic
    diagnostic["scene_center_longitude"] = longitude
    diagnostic["scene_center_latitude"] = latitude
    if diagnostic["solar_zenith_mean"] is None or diagnostic["supplied_solar_azimuth_circular_mean_deg"] is None:
        diagnostic["solar_geometry_consistency_reason"] = "Supplied solar geometry is missing"
        return diagnostic
    if (
        diagnostic["solar_zenith_min"] < 0.0
        or diagnostic["solar_zenith_max"] > 180.0
        or diagnostic["solar_azimuth_min"] < 0.0
        or diagnostic["solar_azimuth_max"] > 360.0
    ):
        diagnostic["solar_geometry_consistency_reason"] = (
            "Source solar arrays contain values outside physical angular ranges; "
            "inspect fill, scale, and units metadata before comparing means"
        )
        return diagnostic
    value = acquisition_datetime or diagnostic["acquisition_datetime_used"]
    if not value:
        diagnostic["solar_geometry_consistency_reason"] = "Acquisition datetime is missing"
        return diagnostic
    try:
        acquired = _coerce_acquisition_datetime(value)
    except ValueError as exc:
        diagnostic["solar_geometry_consistency_reason"] = str(exc)
        return diagnostic
    if acquired is None:  # pragma: no cover - guarded above
        return diagnostic
    diagnostic["acquisition_datetime"] = acquired.isoformat()
    interpretations: list[tuple[str, datetime]] = []
    if acquired.tzinfo is not None:
        interpretations.append(("timezone-aware", acquired))
    elif naive_timezone is not None:
        zone = ZoneInfo(naive_timezone)
        first = acquired.replace(tzinfo=zone, fold=0)
        second = acquired.replace(tzinfo=zone, fold=1)
        if first.utcoffset() != second.utcoffset():
            diagnostic["solar_geometry_consistency_reason"] = "Ambiguous daylight-saving wall time"
            return diagnostic
        interpretations.append((naive_timezone, first))
    else:
        for timezone_name in candidate_timezones:
            zone = ZoneInfo(timezone_name)
            interpretations.append((timezone_name, acquired.replace(tzinfo=zone)))
    for label, interpreted in interpretations:
        zen, az = _compute_solar_geometry_arrays(
            acquisition_datetime=interpreted,
            longitude=np.asarray([longitude]),
            latitude=np.asarray([latitude]),
        )
        expected_zenith, expected_azimuth = float(zen[0]), float(az[0])
        diagnostic["candidate_positions"][label] = {
            "datetime_utc": interpreted.astimezone(timezone.utc).isoformat(),
            "zenith_deg": expected_zenith,
            "azimuth_deg": expected_azimuth,
            "zenith_difference_deg": float(diagnostic["solar_zenith_mean"]) - expected_zenith,
            "azimuth_difference_deg": _circular_angle_difference(float(diagnostic["supplied_solar_azimuth_circular_mean_deg"]), expected_azimuth),
        }
    if acquired.tzinfo is None and naive_timezone is None:
        diagnostic["solar_geometry_consistency_reason"] = "Acquisition timezone is unspecified; candidate positions are not validated"
        return diagnostic
    label, _ = interpretations[0]
    candidate = diagnostic["candidate_positions"][label]
    diagnostic["datetime_timezone_interpretation"] = label
    diagnostic["expected_solar_zenith_deg"] = candidate["zenith_deg"]
    diagnostic["expected_solar_azimuth_deg"] = candidate["azimuth_deg"]
    diagnostic["solar_zenith_difference_deg"] = candidate["zenith_difference_deg"]
    diagnostic["solar_azimuth_difference_deg"] = candidate["azimuth_difference_deg"]
    maximum_difference = max(abs(candidate["zenith_difference_deg"]), abs(candidate["azimuth_difference_deg"]))
    if (
        abs(candidate["zenith_difference_deg"])
        <= DRONE_SOLAR_ZENITH_TOLERANCE_DEG + 1e-5
        and abs(candidate["azimuth_difference_deg"])
        <= DRONE_SOLAR_AZIMUTH_TOLERANCE_DEG + 1e-5
    ):
        status = "PASS"
    elif maximum_difference <= 20.0:
        status = "WARN"
    else:
        status = "FAIL"
    diagnostic["solar_geometry_consistency_status"] = status
    diagnostic["solar_geometry_consistency_reason"] = (
        f"Provisional scene-center comparison: maximum angular residual {maximum_difference:.2f} degrees "
        "(review bands 5/20 degrees; correction geometry unchanged)"
    )
    return diagnostic


def _expected_h5_scene_center_solar(
    h5_path: str | Path,
    *,
    acquisition_datetime: datetime,
) -> dict[str, float]:
    with h5py.File(h5_path, "r") as h5_file:
        longitude, latitude = _drone_h5_scene_center(h5_file)
    zenith, azimuth = _compute_solar_geometry_arrays(
        acquisition_datetime=acquisition_datetime,
        longitude=np.asarray([longitude], dtype=np.float64),
        latitude=np.asarray([latitude], dtype=np.float64),
    )
    return {
        "scene_center_longitude": longitude,
        "scene_center_latitude": latitude,
        "expected_solar_zenith": float(zenith[0]),
        "expected_solar_azimuth": float(azimuth[0]),
    }


def _write_repaired_h5_solar_geometry(
    h5_path: Path,
    *,
    acquisition_datetime: datetime,
) -> dict[str, float]:
    """Write calculated solar arrays into a run-owned working H5 in chunks."""

    from rasterio.crs import CRS
    from rasterio.warp import transform as warp_transform

    with h5py.File(h5_path, "r+") as h5_file:
        reflectance = _find_drone_reflectance_dataset(h5_file)
        metadata = _drone_h5_metadata_group(h5_file)
        if metadata is None:
            raise ValueError("H5 reflectance metadata is missing")
        coordinate = h5_file.get(f"{reflectance.parent.name}/Metadata/Coordinate_System")
        if not isinstance(coordinate, h5py.Group):
            raise ValueError("H5 Coordinate_System metadata is missing")
        map_dataset = coordinate.get("Map_Info")
        crs_dataset = coordinate.get("Coordinate_System_String")
        if not isinstance(map_dataset, h5py.Dataset) or not isinstance(crs_dataset, h5py.Dataset):
            raise ValueError("H5 Map_Info or Coordinate_System_String is missing")
        map_info = _prepare_map_info(map_dataset[()])
        ref_x, ref_y, easting, northing, pixel_x, pixel_y = _map_info_core(map_info)
        crs_value = crs_dataset[()]
        crs_text = crs_value.decode("utf-8") if isinstance(crs_value, bytes) else str(crs_value)
        source_crs = CRS.from_user_input(crs_text)
        lines, columns = reflectance.shape[:2]
        chunk_rows = max(1, min(256, int(lines)))
        chunk_shape = (chunk_rows, max(1, min(256, int(columns))))
        dataset_names = {
            "zenith": "Solar_Zenith_Angle",
            "azimuth": "Solar_Azimuth_Angle",
        }
        outputs: dict[str, h5py.Dataset] = {}
        for angle, name in dataset_names.items():
            if name in metadata:
                del metadata[name]
            outputs[angle] = metadata.create_dataset(
                name,
                shape=(lines, columns),
                dtype=np.float32,
                chunks=chunk_shape,
                compression="gzip",
                compression_opts=1,
            )
            outputs[angle].attrs["Units"] = "degrees"
            outputs[angle].attrs["source"] = "manifest_computed_repair"
        accumulators = {
            "zenith": {"sum": 0.0, "count": 0, "min": float("inf"), "max": float("-inf")},
            "azimuth": {"sum": 0.0, "count": 0, "min": float("inf"), "max": float("-inf")},
        }
        for row_start in range(0, int(lines), chunk_rows):
            row_stop = min(int(lines), row_start + chunk_rows)
            row_indices = np.arange(row_start, row_stop, dtype=np.float64)[:, None]
            column_indices = np.arange(int(columns), dtype=np.float64)[None, :]
            x = easting + ((column_indices + 1.0) - ref_x) * pixel_x
            y = northing - ((row_indices + 1.0) - ref_y) * abs(pixel_y)
            x = np.broadcast_to(x, (row_stop - row_start, int(columns)))
            y = np.broadcast_to(y, (row_stop - row_start, int(columns)))
            lon, lat = warp_transform(
                source_crs,
                "EPSG:4326",
                x.ravel().tolist(),
                y.ravel().tolist(),
            )
            zenith, azimuth = _compute_solar_geometry_arrays(
                acquisition_datetime=acquisition_datetime,
                longitude=np.asarray(lon, dtype=np.float64).reshape(x.shape),
                latitude=np.asarray(lat, dtype=np.float64).reshape(x.shape),
            )
            outputs["zenith"][row_start:row_stop, :] = zenith
            outputs["azimuth"][row_start:row_stop, :] = azimuth
            for angle, values in (("zenith", zenith), ("azimuth", azimuth)):
                finite = np.asarray(values, dtype=np.float64)
                finite = finite[np.isfinite(finite)]
                if not finite.size:
                    continue
                accumulator = accumulators[angle]
                accumulator["sum"] += float(np.sum(finite, dtype=np.float64))
                accumulator["count"] += int(finite.size)
                accumulator["min"] = min(accumulator["min"], float(np.min(finite)))
                accumulator["max"] = max(accumulator["max"], float(np.max(finite)))
        metadata.attrs["solar_geometry_source"] = "manifest_computed_repair"
        metadata.attrs["acquisition_datetime_used"] = acquisition_datetime.astimezone(
            timezone.utc
        ).isoformat()
        stats: dict[str, float] = {}
        for angle, accumulator in accumulators.items():
            if not accumulator["count"]:
                raise ValueError(f"Calculated solar {angle} array has no finite values")
            stats[f"solar_{angle}_mean"] = accumulator["sum"] / accumulator["count"]
            stats[f"solar_{angle}_min"] = accumulator["min"]
            stats[f"solar_{angle}_max"] = accumulator["max"]
        for key, value in stats.items():
            metadata.attrs[key] = float(value)
    return stats


def _validate_and_repair_drone_working_h5_solar_geometry(
    working_path: str | Path,
    *,
    source_path: str | Path,
    acquisition_datetime: datetime | str | None,
    acquisition_timezone: str | None,
    acquisition_datetime_source: str | None,
    allow_repair: bool,
) -> dict[str, Any]:
    """Validate embedded geometry and conservatively repair only a working H5."""

    working_path = Path(working_path)
    source_path = Path(source_path)
    source_before = _drone_file_fingerprint(source_path)
    embedded = summarize_drone_h5_solar_geometry(working_path)
    audit: dict[str, Any] = {
        "source_h5": str(source_path),
        "source_h5_fingerprint": source_before,
        "acquisition_datetime_used": None,
        "acquisition_timezone": acquisition_timezone,
        "acquisition_datetime_source": acquisition_datetime_source,
        "coordinate_source": "h5_coordinate_system",
        "embedded_solar_zenith_summary": {
            key.removeprefix("solar_zenith_"): embedded.get(key)
            for key in ("solar_zenith_mean", "solar_zenith_min", "solar_zenith_max")
        },
        "embedded_solar_azimuth_summary": {
            key.removeprefix("solar_azimuth_"): embedded.get(key)
            for key in ("solar_azimuth_mean", "solar_azimuth_min", "solar_azimuth_max")
        },
        "expected_solar_zenith": None,
        "expected_solar_azimuth": None,
        "zenith_difference": None,
        "circular_azimuth_difference": None,
        "solar_geometry_validation_status": "NOT_EVALUATED",
        "solar_geometry_source": embedded.get("solar_geometry_source", "missing"),
        "solar_geometry_repaired": False,
        "solar_geometry_repair_reason": None,
        "geometry_actually_used": embedded.get("solar_geometry_source", "missing"),
        "repair_allowed": False,
        "correction_eligible": False,
        "blocking_reason_code": None,
    }

    def persist_audit() -> dict[str, Any]:
        try:
            with h5py.File(working_path, "r+") as h5_file:
                metadata = _drone_h5_metadata_group(h5_file)
                if metadata is not None:
                    metadata.attrs[_DRONE_SOLAR_VALIDATION_ATTR] = json.dumps(
                        audit, sort_keys=True
                    )
        except OSError:
            pass
        return audit

    try:
        aware_datetime = _resolve_acquisition_datetime_timezone(
            acquisition_datetime,
            naive_timezone=acquisition_timezone,
        )
    except (ValueError, ZoneInfoNotFoundError) as exc:
        audit["solar_geometry_validation_status"] = "AMBIGUOUS"
        audit["blocking_reason_code"] = "ambiguous_acquisition_timezone"
        audit["solar_geometry_repair_reason"] = str(exc)
        return persist_audit()
    if aware_datetime is None:
        audit["solar_geometry_validation_status"] = "AMBIGUOUS"
        audit["blocking_reason_code"] = (
            "missing_acquisition_datetime"
            if acquisition_datetime is None
            else "missing_acquisition_timezone"
        )
        audit["solar_geometry_repair_reason"] = (
            "Authoritative acquisition datetime and explicit timezone are required."
        )
        return persist_audit()
    audit["acquisition_datetime_used"] = aware_datetime.astimezone(timezone.utc).isoformat()
    try:
        expected = _expected_h5_scene_center_solar(
            working_path,
            acquisition_datetime=aware_datetime,
        )
    except (OSError, KeyError, ValueError, RuntimeError) as exc:
        audit["solar_geometry_validation_status"] = "INVALID"
        audit["blocking_reason_code"] = "invalid_scene_coordinates"
        audit["solar_geometry_repair_reason"] = str(exc)
        return persist_audit()
    audit.update(expected)
    if not 0.0 <= expected["expected_solar_zenith"] <= 90.0:
        audit["solar_geometry_validation_status"] = "INVALID"
        audit["blocking_reason_code"] = "implausible_expected_solar_position"
        audit["solar_geometry_repair_reason"] = (
            "Expected solar zenith places the sun below the horizon."
        )
        return persist_audit()
    embedded_zenith = embedded.get("solar_zenith_mean")
    embedded_azimuth = embedded.get("solar_azimuth_mean")
    if embedded_zenith is None or embedded_azimuth is None:
        audit["solar_geometry_validation_status"] = "MISSING"
        audit["solar_geometry_repair_reason"] = "Embedded solar geometry is missing."
    else:
        audit["zenith_difference"] = float(embedded_zenith) - expected["expected_solar_zenith"]
        audit["circular_azimuth_difference"] = _circular_angle_difference(
            float(embedded_azimuth), expected["expected_solar_azimuth"]
        )
        if (
            abs(audit["zenith_difference"])
            <= DRONE_SOLAR_ZENITH_TOLERANCE_DEG + 1e-5
            and abs(audit["circular_azimuth_difference"])
            <= DRONE_SOLAR_AZIMUTH_TOLERANCE_DEG + 1e-5
        ):
            audit["solar_geometry_validation_status"] = "VALIDATED"
            audit["solar_geometry_source"] = "embedded_validated"
            audit["geometry_actually_used"] = "embedded_validated"
            audit["correction_eligible"] = True
            with h5py.File(working_path, "r+") as h5_file:
                metadata = _drone_h5_metadata_group(h5_file)
                if metadata is not None:
                    metadata.attrs["solar_geometry_source"] = "embedded_validated"
                    metadata.attrs["acquisition_datetime_used"] = audit[
                        "acquisition_datetime_used"
                    ]
                    metadata.attrs["acquisition_timezone"] = str(acquisition_timezone)
                    metadata.attrs[_DRONE_SOLAR_VALIDATION_ATTR] = json.dumps(
                        audit, sort_keys=True
                    )
            return persist_audit()
        audit["solar_geometry_validation_status"] = "REPAIR_REQUIRED"
        audit["solar_geometry_repair_reason"] = (
            "Embedded solar geometry is inconsistent with independently calculated "
            "geometry beyond the configured tolerances."
        )
    audit["repair_allowed"] = bool(acquisition_datetime_source and allow_repair)
    if not audit["repair_allowed"]:
        audit["blocking_reason_code"] = "solar_geometry_repair_not_authorized"
        return persist_audit()
    _write_repaired_h5_solar_geometry(
        working_path,
        acquisition_datetime=aware_datetime,
    )
    audit["solar_geometry_source"] = "manifest_computed_repair"
    audit["solar_geometry_repaired"] = True
    audit["geometry_actually_used"] = "manifest_computed_repair"
    audit["correction_eligible"] = True
    with h5py.File(working_path, "r+") as h5_file:
        metadata = _drone_h5_metadata_group(h5_file)
        if metadata is not None:
            metadata.attrs["acquisition_timezone"] = str(acquisition_timezone)
            metadata.attrs[_DRONE_SOLAR_VALIDATION_ATTR] = json.dumps(audit, sort_keys=True)
    source_after = _drone_file_fingerprint(source_path)
    if source_after != source_before:
        raise RuntimeError("Authoritative source H5 changed during working-copy solar repair")
    return persist_audit()


def _declared_drone_radiometry(record):
    """Allow explicitly unverified encodings at ingestion, never at correction."""
    from spectralbridge.drone_radiometry import radiometry_from_source_encoding
    calibration = (radiometry_from_source_encoding(record) if "input_encoding" in record else Radiometry.from_record(record))
    if calibration.status == "VALID":
        calibration.require_valid()
    return calibration


def _read_drone_reflectance_tiff(path, *, source_declaration=None):
    """Read declared spectral bands/alpha without guessing unnamed extra bands."""
    import rasterio
    from rasterio.enums import ColorInterp
    with rasterio.open(path) as src:
        alpha = [i for i, role in enumerate(src.colorinterp, 1) if role == ColorInterp.alpha]
        spectral = [i for i in range(1, src.count + 1) if i not in alpha]
        if source_declaration and "spectral_band_indices" in source_declaration:
            spectral = source_declaration["spectral_band_indices"]
            declared_alpha = source_declaration.get("alpha_band_indices", [])
            if (set(spectral) & set(declared_alpha) or sorted(spectral + declared_alpha) != list(range(1, src.count + 1))):
                raise ValueError("Verified spectral/alpha layout conflicts with TIFF bands")
            alpha = declared_alpha
        if not spectral:
            raise ValueError("Drone TIFF has no declared spectral bands")
        data = src.read(spectral).astype(np.float32)
        nodata = src.nodata
        if source_declaration is not None and "nodata" in source_declaration:
            declared_nodata = float(source_declaration["nodata"])
            if nodata is not None and not (nodata == declared_nodata or (np.isnan(nodata) and np.isnan(declared_nodata))):
                raise ValueError("Typed source NoData conflicts with TIFF metadata")
            nodata = declared_nodata
        fill = _DRONE_FALLBACK_NODATA if nodata is None else nodata
        # Keep validity temporaries at one spatial plane, not another full cube.
        footprint = np.zeros(data.shape[1:], dtype=bool)
        for index, band in enumerate(spectral):
            valid = (src.read_masks(band) > 0) & np.isfinite(data[index])
            if nodata is not None:
                valid &= data[index] != nodata
            data[index][~valid] = fill
            footprint |= valid
        for band in alpha:
            footprint &= src.read(band) > 0
        data[:, ~footprint] = fill
        return data, src.crs.to_wkt() if src.crs else "", src.transform, nodata, footprint, spectral, alpha


def convert_drone_tiff_to_h5(
    reflectance_tiff_path: str | Path,
    *,
    output_h5_path: str | Path,
    wavelengths_nm: Sequence[float] | np.ndarray | None = None,
    fwhm_nm: Sequence[float] | np.ndarray | None = None,
    sensor_zenith_tiff: str | Path | None = None,
    sensor_azimuth_tiff: str | Path | None = None,
    slope_tiff: str | Path | None = None,
    aspect_tiff: str | Path | None = None,
    solar_zenith_tiff: str | Path | None = None,
    solar_azimuth_tiff: str | Path | None = None,
    solar_zenith_deg: float | None = None,
    solar_azimuth_deg: float | None = None,
    sensor_zenith_deg: float | None = None,
    sensor_azimuth_deg: float | None = None,
    acquisition_datetime: datetime | str | None = None,
    require_solar_geometry: bool = False,
    radiometry: dict[str, Any] | None = None,
    overwrite: bool = False,
) -> Path:
    """Convert a georeferenced reflectance TIFF to the drone HDF5 contract.

    Radiometry accepts an explicit affine record or verified typed source
    encoding. Embedded declarations, checksum-bound sidecars and exact known
    source fingerprints are resolved automatically, never inferred by range.
    Stored pixels remain unchanged; the contract supplies physical units.
    """

    reflectance_tiff_path = Path(reflectance_tiff_path)
    output_h5_path = Path(output_h5_path)
    import rasterio
    from spectralbridge.drone_radiometry import resolve_drone_source, validate_source_wavelengths
    with rasterio.open(reflectance_tiff_path) as source:
        resolution = resolve_drone_source(reflectance_tiff_path, metadata=source.tags(), explicit=radiometry)
    if resolution.radiometry is not None:
        radiometry = resolution.radiometry.record()
    if resolution.declaration and resolution.declaration.get("wavelengths_nm") is not None:
        if wavelengths_nm is not None:
            validate_source_wavelengths(resolution.declaration, wavelengths_nm)
        wavelengths_nm = resolution.declaration["wavelengths_nm"]
    if output_h5_path.exists() and not overwrite:
        _validate_drone_h5_spatial_metadata(output_h5_path)
        with h5py.File(output_h5_path, "r") as existing:
            ds = _find_drone_reflectance_dataset(existing)
            convention = ds.parent["Metadata/Coordinate_System"].attrs.get("spatial_reference_convention")
            if ds.attrs.get("spectralbridge_source_validity_version") != 1:
                raise ValueError("Cached TIFF H5 lacks source-validity provenance; preserve it and use a fresh output directory")
            if convention != "envi_corner_v1":
                raise ValueError("Cached TIFF-derived H5 lacks the spatial contract; rebuild from the original TIFF with overwrite=True.")
        if radiometry is not None:
            from spectralbridge.radiometry import dataset_radiometry
            expected = _declared_drone_radiometry(radiometry)
            with h5py.File(output_h5_path, "r") as h:
                actual = dataset_radiometry(_find_drone_reflectance_dataset(h))
            if not actual.matches_declaration(expected):
                raise ValueError("Cached TIFF H5 radiometry differs; rebuild a derived copy from the source TIFF.")
        return output_h5_path

    reflectance_raw, crs_wkt, transform, nodata, source_valid, source_bands, alpha_bands = _read_drone_reflectance_tiff(reflectance_tiff_path, source_declaration=resolution.declaration)
    if reflectance_raw.ndim != 3:
        raise ValueError(
            f"Reflectance TIFF must be a multiband raster; received shape {reflectance_raw.shape}."
        )

    map_info = _build_drone_tiff_map_info(transform, crs_wkt)
    reflectance_cube = np.moveaxis(reflectance_raw, 0, 2).astype(np.float32, copy=False)
    lines, columns, band_count = reflectance_cube.shape
    nodata_value = np.float32(_DRONE_FALLBACK_NODATA if nodata is None else nodata)
    wavelengths_arr = _normalise_tiff_spectral_vector(
        wavelengths_nm,
        field_name="wavelengths_nm",
        band_count=band_count,
        default_values=_DRONE_TIFF_DEFAULT_WAVELENGTHS_NM,
    )
    fwhm_arr = _normalise_tiff_spectral_vector(
        fwhm_nm,
        field_name="fwhm_nm",
        band_count=band_count,
        default_values=_DRONE_TIFF_DEFAULT_FWHM_NM,
    )

    reflectance_shape = (lines, columns)
    ancillary_arrays: dict[str, np.ndarray | float] = {}
    optional_tiffs = {
        "slope": slope_tiff,
        "aspect": aspect_tiff,
        "sensor_zenith": sensor_zenith_tiff,
        "sensor_azimuth": sensor_azimuth_tiff,
    }
    scalar_fallbacks = {
        "sensor_zenith": sensor_zenith_deg,
        "sensor_azimuth": sensor_azimuth_deg,
    }

    for key, ancillary in optional_tiffs.items():
        if ancillary is not None:
            ancillary_arrays[key] = _validate_drone_tiff_ancillary_alignment(
                reflectance_tiff_path,
                reflectance_shape,
                transform,
                crs_wkt,
                Path(ancillary),
            )
        elif scalar_fallbacks.get(key) is not None:
            ancillary_arrays[key] = float(scalar_fallbacks[key])

    acquisition_dt = _coerce_acquisition_datetime(acquisition_datetime)
    solar_geometry_source = "missing"
    if solar_zenith_tiff is not None and solar_azimuth_tiff is not None:
        ancillary_arrays["solar_zenith"] = _validate_drone_tiff_ancillary_alignment(
            reflectance_tiff_path,
            reflectance_shape,
            transform,
            crs_wkt,
            Path(solar_zenith_tiff),
        )
        ancillary_arrays["solar_azimuth"] = _validate_drone_tiff_ancillary_alignment(
            reflectance_tiff_path,
            reflectance_shape,
            transform,
            crs_wkt,
            Path(solar_azimuth_tiff),
        )
        solar_geometry_source = "raster"
    elif solar_zenith_deg is not None and solar_azimuth_deg is not None:
        ancillary_arrays["solar_zenith"] = float(solar_zenith_deg)
        ancillary_arrays["solar_azimuth"] = float(solar_azimuth_deg)
        solar_geometry_source = "scalar"
    elif acquisition_dt is not None:
        longitude, latitude = _drone_pixel_lon_lat(
            transform=transform,
            crs_wkt=crs_wkt,
            shape=reflectance_shape,
        )
        solar_zenith, solar_azimuth = _compute_solar_geometry_arrays(
            acquisition_datetime=acquisition_dt,
            longitude=longitude,
            latitude=latitude,
        )
        ancillary_arrays["solar_zenith"] = solar_zenith
        ancillary_arrays["solar_azimuth"] = solar_azimuth
        solar_geometry_source = "manifest_computed"
    else:
        if solar_zenith_tiff is not None or solar_azimuth_tiff is not None:
            LOGGER.warning(
                "[drone] Incomplete solar geometry TIFF pair for %s; both "
                "zenith and azimuth are required.",
                reflectance_tiff_path,
            )
        if solar_zenith_deg is not None or solar_azimuth_deg is not None:
            LOGGER.warning(
                "[drone] Incomplete scalar solar geometry for %s; both zenith "
                "and azimuth are required.",
                reflectance_tiff_path,
            )
        if require_solar_geometry:
            raise RuntimeError(
                "Drone TIFF conversion requires solar geometry for requested correction, "
                "but no complete solar geometry TIFF pair, scalar solar angles, or "
                "manifest acquisition datetime was available."
            )

    output_h5_path.parent.mkdir(parents=True, exist_ok=True)
    site_group_name = clean_name(_drone_package_dir(reflectance_tiff_path).name) or "DRONE"

    with h5py.File(output_h5_path, "w") as h5_file:
        site_group = h5_file.create_group(site_group_name)
        reflectance_group = site_group.create_group("Reflectance")
        metadata_group = reflectance_group.create_group("Metadata")
        coordinate_group = metadata_group.create_group("Coordinate_System")
        # Explicitly scope GDAL/ENVI corner coordinates to this TIFF bridge.
        # Unmarked NEON H5s retain their established center convention.
        coordinate_group.attrs["spatial_reference_convention"] = "envi_corner_v1"
        spectral_group = metadata_group.create_group("Spectral_Data")
        ancillary_group = metadata_group.create_group("Ancillary_Imagery")

        reflectance_ds = reflectance_group.create_dataset(
            "Reflectance_Data",
            data=reflectance_cube,
            dtype=np.float32,
        )
        reflectance_ds.attrs["Data_Ignore_Value"] = nodata_value
        reflectance_ds.attrs["_FillValue"] = nodata_value
        reflectance_ds.attrs["NoData"] = nodata_value
        reflectance_ds.attrs["no_data"] = nodata_value
        reflectance_ds.attrs["Scale_Factor"] = np.float32(1.0)
        calibration = (_declared_drone_radiometry(radiometry) if radiometry is not None else
                       Radiometry(None, None, "UNSUPPORTED", "TIFF scales/offsets do not establish physical units"))
        source_mask = metadata_group.create_dataset("Source_Valid_Mask", data=source_valid, dtype=np.bool_)
        reflectance_ds.attrs["spectralbridge_valid_mask_path"] = source_mask.name
        reflectance_ds.attrs["spectralbridge_source_validity_version"] = 1
        from dataclasses import replace
        encoding = dict(calibration.encoding or {"kind": "scaled_physical_reflectance" if calibration.status == "VALID" else "unknown"})
        encoding.update(source_spectral_band_indices=source_bands, source_alpha_band_indices=alpha_bands,
                        source_valid_mask_path=source_mask.name,
                        quality_mask={"status": "DOCUMENTED", "provenance": "TIFF per-band GDAL masks and declared alpha; finite source samples", "convention": "true means valid"})
        calibration = replace(calibration, encoding=encoding)
        reflectance_ds.attrs["spectralbridge_radiometry"] = json.dumps(calibration.record())
        reflectance_ds.attrs["spectralbridge_encoding_recognition"] = resolution.recognition
        if resolution.declaration is not None:
            reflectance_ds.attrs["spectralbridge_source_encoding"] = json.dumps(resolution.declaration)

        wavelength_ds = spectral_group.create_dataset(
            "Wavelength",
            data=wavelengths_arr,
            dtype=np.float32,
        )
        wavelength_ds.attrs["Units"] = "nanometers"
        fwhm_ds = spectral_group.create_dataset(
            "FWHM",
            data=fwhm_arr,
            dtype=np.float32,
        )
        fwhm_ds.attrs["Units"] = "nanometers"

        str_dtype = h5py.string_dtype(encoding="utf-8")
        coordinate_group.create_dataset(
            "Coordinate_System_String",
            data=crs_wkt,
            dtype=str_dtype,
        )
        coordinate_group.create_dataset("Map_Info", data=map_info, dtype=str_dtype)

        ancillary_group.create_dataset(
            "Path_Length",
            data=np.ones(reflectance_shape, dtype=np.float32),
            dtype=np.float32,
        )
        if "slope" in ancillary_arrays:
            ancillary_group.create_dataset("Slope", data=ancillary_arrays["slope"], dtype=np.float32)
        if "aspect" in ancillary_arrays:
            ancillary_group.create_dataset("Aspect", data=ancillary_arrays["aspect"], dtype=np.float32)
        if "sensor_zenith" in ancillary_arrays:
            metadata_group.create_dataset("to-sensor_Zenith_Angle", data=ancillary_arrays["sensor_zenith"])
        if "sensor_azimuth" in ancillary_arrays:
            metadata_group.create_dataset("to-sensor_Azimuth_Angle", data=ancillary_arrays["sensor_azimuth"])
        if "solar_zenith" in ancillary_arrays:
            metadata_group.create_dataset("Solar_Zenith_Angle", data=ancillary_arrays["solar_zenith"])
        if "solar_azimuth" in ancillary_arrays:
            metadata_group.create_dataset("Solar_Azimuth_Angle", data=ancillary_arrays["solar_azimuth"])
        if "solar_zenith" in ancillary_arrays and "solar_azimuth" in ancillary_arrays:
            _write_solar_geometry_attrs(
                metadata_group,
                source=solar_geometry_source,
                acquisition_datetime=acquisition_dt,
                solar_zenith=ancillary_arrays["solar_zenith"],
                solar_azimuth=ancillary_arrays["solar_azimuth"],
            )

    return output_h5_path


def _resolve_drone_h5_source_encoding(source_path, radiometry):
    """Inspect authoritative encoding before staging; never alter source metadata."""
    from spectralbridge.drone_radiometry import resolve_drone_source, validate_source_wavelengths
    with h5py.File(source_path, "r") as source_h5:
        dataset = _find_drone_reflectance_dataset(source_h5)
        resolution = resolve_drone_source(source_path, metadata=dict(dataset.attrs), explicit=radiometry)
        if resolution.declaration is not None:
            spectral = dataset.parent.get("Metadata/Spectral_Data/Wavelength")
            if spectral is not None:
                validate_source_wavelengths(resolution.declaration, spectral[:])
    return resolution


def _prepare_drone_source_working_h5(
    source_path: str | Path,
    *,
    source_type: str,
    working_path: str | Path,
    radiometry: dict[str, Any] | None = None,
    overwrite: bool = False,
    brightness_calibration: dict[str, Any] | str | Path | None = None,
    camera_geometry: dict[str, Any] | None = None,
    processing_mask: dict[str, Any] | None = None,
    tiff_wavelengths_nm: Sequence[float] | np.ndarray | None = None,
    tiff_fwhm_nm: Sequence[float] | np.ndarray | None = None,
    tiff_solar_zenith_deg: float | None = None,
    tiff_solar_azimuth_deg: float | None = None,
    tiff_sensor_zenith_deg: float | None = None,
    tiff_sensor_azimuth_deg: float | None = None,
    acquisition_datetime: datetime | str | None = None,
    acquisition_timezone: str | None = None,
    acquisition_datetime_source: str | None = None,
    repair_solar_geometry: bool = False,
    require_solar_geometry: bool = False,
) -> tuple[Path, bool]:
    from spectralbridge.drone_campaign_inputs import (
        campaign_input_identity, apply_campaign_inputs, apply_working_brightness, brightness_record,
    )
    campaign_identity = campaign_input_identity(camera_geometry, processing_mask)
    brightness = brightness_record(brightness_calibration) if brightness_calibration is not None else None
    extra_configuration = {}
    if campaign_identity:
        extra_configuration['campaign_inputs'] = campaign_identity
    if brightness is not None:
        extra_configuration['brightness_calibration'] = brightness

    def enrich(prepared):
        if brightness is not None:
            apply_working_brightness(prepared, source_path, flight_id=derive_drone_flight_stem(source_path), calibration=brightness)
        apply_campaign_inputs(prepared, camera_geometry=camera_geometry, processing_mask=processing_mask)

    source_path = Path(source_path)
    working_path = Path(working_path)
    stage_record = working_path.with_suffix(".stage.json")
    if source_type == "h5":
        _validate_drone_h5_spatial_metadata(source_path)
        resolution = _resolve_drone_h5_source_encoding(source_path, radiometry)
        if resolution.radiometry is not None:
            radiometry = resolution.radiometry.record()
        if source_path.resolve() == working_path.resolve():
            raise ValueError(
                "A derived *__working.h5 file cannot be used as authoritative "
                "drone source data. Provide the original H5 or supported TIFF source."
            )
        signature, signature_payload = _drone_stage_signature(
            "working_h5",
            inputs=[source_path],
            configuration={
                "algorithm_version": 3,
                **extra_configuration,
                "source_encoding_contract_version": 1,
                "source_type": "h5",
                "radiometry": radiometry,
                "fallback_nodata": float(_DRONE_FALLBACK_NODATA),
                "acquisition_datetime": (
                    str(acquisition_datetime)
                    if acquisition_datetime is not None
                    else None
                ),
                "acquisition_timezone": acquisition_timezone,
                "acquisition_datetime_source": acquisition_datetime_source,
                "repair_solar_geometry": bool(repair_solar_geometry),
                "require_solar_geometry": bool(require_solar_geometry),
                "solar_repair_algorithm_version": _DRONE_SOLAR_REPAIR_ALGORITHM_VERSION,
                "solar_zenith_tolerance_deg": DRONE_SOLAR_ZENITH_TOLERANCE_DEG,
                "solar_azimuth_tolerance_deg": DRONE_SOLAR_AZIMUTH_TOLERANCE_DEG,
            },
        )
        if not overwrite and _drone_stage_matches(stage_record, signature) and working_path.is_file():
            try:
                with h5py.File(working_path, "r") as h5_file:
                    _find_drone_reflectance_dataset(h5_file)
            except Exception:
                pass
            else:
                _ensure_drone_working_h5_solar_aliases(working_path)
                LOGGER.info("[drone] working H5: reused (%s)", working_path.name)
                return working_path, False
        prepared, patched = _prepare_drone_h5_working_copy(
            source_path,
            working_path=working_path,
            overwrite=overwrite or working_path.exists(),
        )
        if radiometry is not None:
            calibration = _declared_drone_radiometry(radiometry)
            with h5py.File(prepared, "r+") as h:
                dataset = _find_drone_reflectance_dataset(h)
                if "spectralbridge_radiometry" in dataset.attrs:
                    dataset.attrs["spectralbridge_previous_radiometry"] = dataset.attrs["spectralbridge_radiometry"]
                dataset.attrs["spectralbridge_radiometry"] = json.dumps(calibration.record())
                dataset.attrs["spectralbridge_encoding_recognition"] = resolution.recognition
                if resolution.declaration is not None:
                    dataset.attrs["spectralbridge_source_encoding"] = json.dumps(resolution.declaration)
        _ensure_drone_working_h5_solar_aliases(prepared)
        solar_validation = _validate_and_repair_drone_working_h5_solar_geometry(
            prepared,
            source_path=source_path,
            acquisition_datetime=acquisition_datetime,
            acquisition_timezone=acquisition_timezone,
            acquisition_datetime_source=acquisition_datetime_source,
            allow_repair=repair_solar_geometry,
        )
        enrich(prepared)
        _write_drone_stage_record(
            stage_record,
            signature=signature,
            payload={**signature_payload, "solar_geometry_validation": solar_validation},
            outputs=[prepared],
        )
        LOGGER.info("[drone] working H5: complete (%s)", prepared.name)
        return prepared, patched
    if source_type != "tiff":
        raise ValueError(f"Unsupported drone source_type: {source_type}")

    package_dir = _drone_package_dir(source_path)
    ancillary = {
        name: _find_drone_tiff_ancillary(package_dir, name)
        for name in _DRONE_TIFF_ANCILLARY_KEYWORDS
    }
    from spectralbridge.drone_radiometry import source_registry_identity
    inputs = [source_path, *(path for path in ancillary.values() if path is not None)]
    sidecar = source_path.with_suffix(source_path.suffix + ".radiometry.json")
    if sidecar.exists():
        inputs.append(sidecar)
    signature, signature_payload = _drone_stage_signature(
        "tiff_to_working_h5",
        inputs=inputs,
        configuration={
            "algorithm_version": 5,
            **extra_configuration,
            "source_encoding_contract_version": 1,
            "source_encoding_registry_identity": source_registry_identity(),
            "wavelengths_nm": (
                [float(value) for value in tiff_wavelengths_nm]
                if tiff_wavelengths_nm is not None
                else None
            ),
            "fwhm_nm": (
                [float(value) for value in tiff_fwhm_nm]
                if tiff_fwhm_nm is not None
                else None
            ),
            "radiometry": radiometry,
            "solar_zenith_deg": tiff_solar_zenith_deg,
            "solar_azimuth_deg": tiff_solar_azimuth_deg,
            "sensor_zenith_deg": tiff_sensor_zenith_deg,
            "sensor_azimuth_deg": tiff_sensor_azimuth_deg,
            "acquisition_datetime": str(acquisition_datetime) if acquisition_datetime is not None else None,
            "acquisition_timezone": acquisition_timezone,
            "acquisition_datetime_source": acquisition_datetime_source,
            "require_solar_geometry": bool(require_solar_geometry),
        },
    )
    if not overwrite and _drone_stage_matches(stage_record, signature) and working_path.is_file():
        try:
            with h5py.File(working_path, "r") as h5_file:
                _find_drone_reflectance_dataset(h5_file)
        except Exception:
            pass
        else:
            LOGGER.info("[drone] TIFF → working H5: reused (%s)", working_path.name)
            return working_path, False
    prepared_path = convert_drone_tiff_to_h5(
        source_path,
        output_h5_path=working_path,
        radiometry=radiometry,
        wavelengths_nm=tiff_wavelengths_nm,
        fwhm_nm=tiff_fwhm_nm,
        slope_tiff=ancillary["slope"],
        aspect_tiff=ancillary["aspect"],
        sensor_zenith_tiff=ancillary["sensor_zenith"],
        sensor_azimuth_tiff=ancillary["sensor_azimuth"],
        solar_zenith_tiff=ancillary["solar_zenith"],
        solar_azimuth_tiff=ancillary["solar_azimuth"],
        solar_zenith_deg=tiff_solar_zenith_deg,
        solar_azimuth_deg=tiff_solar_azimuth_deg,
        sensor_zenith_deg=tiff_sensor_zenith_deg,
        sensor_azimuth_deg=tiff_sensor_azimuth_deg,
        acquisition_datetime=acquisition_datetime,
        require_solar_geometry=require_solar_geometry,
        overwrite=overwrite or working_path.exists(),
    )
    enrich(prepared_path)
    _write_drone_stage_record(
        stage_record,
        signature=signature,
        payload=signature_payload,
        outputs=[prepared_path],
    )
    LOGGER.info("[drone] TIFF → working H5: complete (%s)", prepared_path.name)
    return prepared_path, False


def _find_drone_reflectance_dataset(h5_file: h5py.File) -> h5py.Dataset:
    """Locate the reflectance cube for drone staging without relaxing NEON readers.

    The drone pipeline prepares a run-owned working copy before instantiating
    ``NeonCube`` so that the standard NEON reader can remain strict elsewhere.
    """

    explicit_candidates = (
        "NIWO/Reflectance/Reflectance_Data",
        "Reflectance/Reflectance_Data",
    )
    for candidate in explicit_candidates:
        dataset = h5_file.get(candidate)
        if isinstance(dataset, h5py.Dataset):
            return dataset

    best_path: str | None = None
    best_score: tuple[int, int, int] | None = None

    def _visitor(name: str, obj: h5py.Dataset) -> None:
        nonlocal best_path, best_score
        if not isinstance(obj, h5py.Dataset):
            return

        name_lower = name.lower()
        keyword_score = 0
        for idx, needle in enumerate(("reflectance_data", "reflectance", "reflect")):
            if needle in name_lower:
                keyword_score = 3 - idx
                break
        if keyword_score == 0:
            return

        shape_score = min(int(obj.ndim), 3)
        size_score = int(obj.size > 0)
        score = (keyword_score, shape_score, size_score)
        if best_score is None or score > best_score:
            best_path = name
            best_score = score

    h5_file.visititems(_visitor)
    if best_path is None:
        raise KeyError("Could not locate a reflectance-like dataset in the drone HDF5.")

    dataset = h5_file.get(best_path)
    if not isinstance(dataset, h5py.Dataset):  # pragma: no cover - defensive
        raise KeyError(f"Resolved reflectance path is not a dataset: {best_path}")
    return dataset


def _dataset_has_recognised_nodata(dataset: h5py.Dataset) -> bool:
    return any(attr_name in dataset.attrs for attr_name in _RECOGNISED_NODATA_ATTRS)


def _prepare_drone_h5_working_copy(
    h5_path: str | Path,
    *,
    working_path: str | Path,
    overwrite: bool = False,
) -> tuple[Path, bool]:
    """Prepare a drone-owned HDF5 copy with fallback no-data metadata if needed.

    This compatibility shim is intentionally local to the drone pipeline. It
    never mutates the original source HDF5 and exists only to bridge drone
    orthomosaics into the existing strict NEON reader stack.
    """

    source_path = Path(h5_path)
    prepared_path = Path(working_path)
    prepared_path.parent.mkdir(parents=True, exist_ok=True)

    if overwrite or not prepared_path.exists():
        shutil.copy2(source_path, prepared_path)

    with h5py.File(prepared_path, "r+") as h5_file:
        reflectance_ds = _find_drone_reflectance_dataset(h5_file)
        if _dataset_has_recognised_nodata(reflectance_ds):
            return prepared_path, False

        for attr_name in _DRONE_NODATA_PATCH_ATTRS:
            reflectance_ds.attrs[attr_name] = _DRONE_FALLBACK_NODATA

    return prepared_path, True


def resolve_band_map(
    wavelengths: list[float] | np.ndarray, targets: dict[str, int]
) -> dict[str, dict[str, float | int]]:
    """Map conceptual drone band names to nearest wavelength coordinates, recording selected indices and distances."""

    wavelengths_arr = np.asarray(wavelengths, dtype=float)
    if wavelengths_arr.ndim != 1 or wavelengths_arr.size == 0:
        raise ValueError("wavelengths must be a non-empty 1-D array")

    band_map: dict[str, dict[str, float | int]] = {}
    for name, target_wl in targets.items():
        idx = int(np.argmin(np.abs(wavelengths_arr - float(target_wl))))
        band_map[name] = {
            "index": idx,
            "wavelength": float(wavelengths_arr[idx]),
        }
    return band_map


def validate_drone_h5_metadata(h5_path: str | Path) -> dict[str, Any]:
    """Validate minimally required drone H5 metadata and return a structured summary."""

    cube = NeonCube(h5_path=h5_path)
    return _validate_drone_cube_metadata(cube, h5_path)


def _validate_drone_cube_metadata(cube, h5_path):
    wavelengths = np.asarray(cube.wavelengths, dtype=np.float32).reshape(-1)
    if wavelengths.size == 0:
        raise ValueError(f"Drone H5 has no wavelength metadata: {h5_path}")

    fwhm = getattr(cube, "fwhm", None)
    fwhm_arr = (
        np.asarray(fwhm, dtype=np.float32).reshape(-1) if fwhm is not None else None
    )
    if fwhm_arr is not None and fwhm_arr.size != wavelengths.size:
        raise ValueError(
            f"Drone H5 FWHM length {fwhm_arr.size} does not match wavelengths length {wavelengths.size}: {h5_path}"
        )

    no_data = getattr(cube, "no_data", None)
    if no_data is None:
        raise ValueError(f"Drone H5 is missing a usable no-data value: {h5_path}")

    return {
        "wavelengths": wavelengths.tolist(),
        "fwhm": fwhm_arr.tolist() if fwhm_arr is not None else None,
        "nodata": float(no_data),
        "scale_factor": float(getattr(cube, "scale_factor", 1.0) or 1.0),
        "lines": int(cube.lines),
        "samples": int(cube.columns),
        "bands": int(cube.bands),
        "wavelength_units": getattr(cube, "wavelength_units", None),
        "has_transform": getattr(cube, "transform", None) is not None,
        "has_projection": bool(getattr(cube, "projection_wkt", "")),
    }


def _validate_drone_h5_spatial_metadata(h5_path: str | Path) -> None:
    """Block ambiguous upstream conversions; never guess a compensating flip."""
    from rasterio.crs import CRS

    with h5py.File(h5_path, "r") as h5_file:
        ds = _find_drone_reflectance_dataset(h5_file)
        coord = ds.parent["Metadata/Coordinate_System"]
        info = _prepare_map_info(coord["Map_Info"][()])
        core = _map_info_core(info)
        if not np.isfinite(core).all() or core[4] <= 0 or core[5] <= 0:
            raise ValueError(
                "Drone H5 spatial metadata conflict: Map_Info requires positive ENVI pixel sizes. "
                "The H5 reader assumes north-up, while a negative Y map size exports south-up. "
                "Rebuild from the authoritative TIFF; do not flip or relabel this H5 by guessing."
            )
        if any("rotation" in token.lower() and float(token.split("=")[-1]) != 0 for token in info[7:]):
            raise ValueError("Drone H5 Map_Info rotation is unsupported by the spatial contract.")
        raw = coord["Coordinate_System_String"][()]
        crs = CRS.from_string(raw.decode() if isinstance(raw, bytes) else str(raw))
        if not crs.is_projected:
            raise ValueError("Drone H5 spatial metadata requires a projected CRS.")
        if info[0].strip().lower() == "utm":
            # UTM zone/datum metadata must not disagree with the preserved WKT.
            try:
                zone = int(info[7])
                hemisphere = info[8].strip().lower()
                from pyproj import CRS as ProjectionCRS

                projection = ProjectionCRS.from_wkt(crs.to_wkt())
                expected_zone = f"{zone}{'N' if hemisphere == 'north' else 'S'}"
                if zone not in range(1, 61) or hemisphere not in {"north", "south"} or projection.utm_zone != expected_zone:
                    raise ValueError
                if len(info) > 9 and info[9].strip().upper() in {"WGS-84", "WGS84"}:
                    if "1984" not in projection.geodetic_crs.datum.name:
                        raise ValueError
            except (ValueError, IndexError) as exc:
                raise ValueError("Drone H5 spatial CRS conflicts with UTM Map_Info; recover the authoritative TIFF.") from exc


def _drone_envi_header(cube: NeonCube) -> dict[str, Any]:
    """Serialize the cube's established corner transform using ENVI's convention.

    Legacy H5 reference coordinates are interpreted as centers by the reader;
    copying them verbatim into an ENVI corner reference moves every pixel.
    This adaptation is drone-only and never changes array order or NEON exports.
    """
    from rasterio.crs import CRS

    header = cube.build_envi_header()
    if getattr(cube, "campaign_inputs", None):
        header["drone campaign inputs"] = "json:" + json.dumps(cube.campaign_inputs, sort_keys=True)
        geometry = cube.campaign_inputs["inputs"].get("camera_geometry")
        if geometry:
            header["camera assignment policy"] = geometry["assignment_policy"]
            header["camera contributor interpretation"] = cube.campaign_inputs["actual_mosaic_contributors"]
    header["coordinate system string"] = CRS.from_string(cube.projection_wkt).to_wkt()
    if header.get("map info"):
        info = _prepare_map_info(header["map info"]) if isinstance(header["map info"], str) else list(header["map info"])
        t = cube.transform  # GDAL order: corner x, dx, shear, corner y, shear, dy
        info[1:7] = ["1", "1", repr(t[0]), repr(t[3]), repr(t[1]), repr(-t[5])]
        header["map info"] = info
    calibration = getattr(cube, "radiometry", None)
    if calibration is not None and (calibration.encoding or {}).get("input_encoding") and calibration.status == "VALID":
        if np.ndim(calibration.scale) == 0 and calibration.offset == 0:
            header["reflectance scale factor"] = 1.0 / calibration.scale
    return header


def export_h5_to_envi(
    h5_path: str | Path,
    *,
    output_stem: str | Path,
    brightness_offset: float = 0.0,
    overwrite: bool = False,
    cube: NeonCube | None = None,
) -> tuple[Path, Path]:
    """Export a local H5 cube to ENVI using a drone-native filename stem."""

    _validate_drone_h5_spatial_metadata(h5_path)
    output_stem = Path(output_stem)
    output_img = output_stem.with_suffix(".img")
    output_hdr = output_stem.with_suffix(".hdr")
    stage_record = output_stem.with_name(output_stem.name + "__export.stage.json")
    output_img.parent.mkdir(parents=True, exist_ok=True)
    signature, signature_payload = _drone_stage_signature(
        "h5_to_envi",
        inputs=[h5_path],
        configuration={
            "algorithm_version": 3,
            "brightness_offset": float(brightness_offset),
            "output_semantics": "drone_native_reflectance_envi",
        },
    )

    if (
        not overwrite
        and is_valid_envi_pair(output_img, output_hdr)
        and _drone_stage_matches(stage_record, signature)
    ):
        LOGGER.info(
            "[drone] H5 → ENVI: reused (%s / %s)", output_img.name, output_hdr.name
        )
        return output_img, output_hdr

    cube = cube or NeonCube(h5_path=h5_path)
    header = _drone_envi_header(cube)
    header["description"] = "Drone hyperspectral reflectance exported to ENVI"
    header.setdefault("reflectance scale factor", float(getattr(cube, "scale_factor", 1.0)))
    if hasattr(cube, "no_data"):
        header.setdefault("data ignore value", float(getattr(cube, "no_data")))
    writer = EnviWriter(output_stem, header)

    offset_value = np.float32(brightness_offset)
    chunk_y = 100
    chunk_x = 100
    reporter = TileProgressReporter(
        stage_name="Drone ENVI export",
        total_tiles=cube.chunk_count(chunk_y=chunk_y, chunk_x=chunk_x),
        interactive_mode=False,
        log_every=25,
    )
    try:
        for ys, ye, xs, xe, raw_chunk in cube.iter_chunks(
            chunk_y=chunk_y, chunk_x=chunk_x
        ):
            chunk = np.asarray(raw_chunk, dtype=np.float32)
            if brightness_offset != 0.0:
                chunk = chunk + offset_value
            writer.write_chunk(chunk, ys, xs)
            reporter.update(1)
    finally:
        writer.close()
        reporter.close()

    if not is_valid_envi_pair(output_img, output_hdr):
        raise RuntimeError(
            f"Drone ENVI export failed for {h5_path}: {output_img} / {output_hdr}"
        )

    _write_drone_stage_record(
        stage_record,
        signature=signature,
        payload=signature_payload,
        outputs=[output_img, output_hdr],
    )
    LOGGER.info("[drone] H5 → ENVI: complete (%s)", output_img.name)

    return output_img, output_hdr


def build_drone_config(
    *,
    h5_path: Path,
    envi_img: Path,
    envi_hdr: Path,
    corrected_img: Path,
    corrected_hdr: Path,
    wavelengths: list[float],
    fwhm: list[float] | None,
    band_map: dict[str, dict[str, float | int]],
    apply_topo: bool,
    apply_brdf: bool,
    use_ndvi_brdf_bins: bool,
) -> dict[str, Any]:
    """Build the explicit local drone correction configuration from existing paths, wavelengths and correction flags."""

    return {
        "platform": "drone",
        "h5_path": str(Path(h5_path)),
        "raw_img_path": str(envi_img),
        "raw_hdr_path": str(envi_hdr),
        "out_img_path": str(corrected_img),
        "out_hdr_path": str(corrected_hdr),
        "wavelength_nm": list(wavelengths),
        "fwhm_nm": list(fwhm) if fwhm is not None else None,
        "band_map": band_map,
        "apply_topo": bool(apply_topo),
        "apply_brdf": bool(apply_brdf),
        "use_ndvi_brdf_bins": bool(use_ndvi_brdf_bins),
        "brightness_offset": 0.0,
        "apply_brightness_adjustment": False,
        "apply_cloud_mask": False,
    }


def _has_required_ancillary(cube: NeonCube, names: tuple[str, ...]) -> bool:
    for name in names:
        try:
            values = cube.get_ancillary(name, radians=True)
        except Exception:
            return False
        if values is None or np.asarray(values).size == 0:
            return False
    return True


def _chunk_has_any_valid_reflectance(
    chunk: np.ndarray,
    *,
    no_data_value: float | None,
) -> bool:
    valid = np.isfinite(chunk)
    if no_data_value is not None and np.isfinite(no_data_value):
        valid &= ~np.isclose(chunk, float(no_data_value), atol=1e-6)
    return bool(np.any(valid))


def _load_existing_drone_correction_flags(corrected_stem: Path) -> dict[str, bool]:
    """Best-effort recovery of prior correction flags for reused drone outputs."""

    corrected_stem = Path(corrected_stem)
    flight_dir = corrected_stem.parent
    qa_json_path = flight_dir / f"{flight_dir.name}__qa.json"
    if not qa_json_path.exists():
        return {}

    try:
        payload = json.loads(qa_json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return {}

    audit = payload.get("audit")
    if not isinstance(audit, dict):
        return {}
    flags = audit.get("flags")
    if not isinstance(flags, dict):
        return {}

    flag_names = (
        "topo_applied",
        "brdf_applied",
        "topo_fallback_due_to_nodata",
        "brdf_fallback_due_to_nodata",
    )
    return {
        name: bool(flags.get(name, False))
        for name in flag_names
        if name in flags
    }


def _call_with_supported_kwargs(func, /, *args, **kwargs):
    """Call ``func`` after dropping kwargs it does not declare.

    The drone tests monkeypatch BRDF helpers with small lambdas that keep the
    historical signatures. Production helpers accept richer keyword options, so
    we filter here to preserve backward compatibility for test doubles and other
    lightweight call sites.
    """

    try:
        signature = inspect.signature(func)
    except (TypeError, ValueError):
        return func(*args, **kwargs)

    if any(
        parameter.kind == inspect.Parameter.VAR_KEYWORD
        for parameter in signature.parameters.values()
    ):
        return func(*args, **kwargs)

    supported_kwargs = {
        name: value for name, value in kwargs.items() if name in signature.parameters
    }
    return func(*args, **supported_kwargs)


def apply_drone_corrections(
    *,
    cube: NeonCube,
    envi_img: Path,
    envi_hdr: Path,
    corrected_stem: Path,
    apply_topo: bool,
    apply_brdf: bool,
    use_ndvi_brdf_bins: bool = False,
    overwrite: bool = False,
    topographic_model: dict | None = None,
    brdf_fitting_mask: np.ndarray | None = None,
    brdf_fitting_provenance: dict | None = None,
    brdf_uncertainty_groups: np.ndarray | None = None,
) -> tuple[Path, Path, dict[str, Any]]:
    """Apply optional topo/BRDF corrections to a drone ENVI export.

    ``run_drone_pipeline`` now requests both topo and BRDF correction by
    default. Physical corrections require authoritative radiometry. Requested
    BRDF additionally requires a validated shared model; unsupported fitting or
    invalid predictions cannot be silently accepted as an identity correction.
    Retained topographic diagnostics do not approve a failed BRDF request.
    """

    corrected_img = corrected_stem.with_suffix(".img")
    corrected_hdr = corrected_stem.with_suffix(".hdr")
    audit = {
        "requested_topo": bool(apply_topo),
        "requested_brdf": bool(apply_brdf),
        "topo_applied": False,
        "brdf_applied": False,
        "topo_fallback_due_to_nodata": False,
        "brdf_fallback_due_to_nodata": False,
        "brightness_applied": False,
        "cloud_mask_applied": False,
        "reused_existing_corrected": False,
        "correction_status_source": "live_run",
        "ndvi_brdf_bins_enabled": bool(use_ndvi_brdf_bins),
    }
    correction_requested = bool(apply_topo or apply_brdf)
    if topographic_model is not None and not apply_topo:
        raise ValueError("A topographic model requires the topographic stage")
    import hashlib
    experimental_configuration = {}
    if topographic_model is not None:
        experimental_configuration["topographic_model_sha256"] = hashlib.sha256(json.dumps(topographic_model, sort_keys=True, allow_nan=False).encode()).hexdigest()
    for name, values in (("fitting_mask", brdf_fitting_mask), ("uncertainty_groups", brdf_uncertainty_groups)):
        if values is not None:
            experimental_configuration[name + "_sha256"] = hashlib.sha256(np.ascontiguousarray(values).tobytes()).hexdigest()
    if brdf_fitting_provenance is not None:
        experimental_configuration["fitting_provenance"] = brdf_fitting_provenance
    if experimental_configuration:
        audit["scientific_validation_status"] = "EXPERIMENTAL"
        audit["experimental_configuration"] = experimental_configuration
    audit["radiometry"] = getattr(cube, "radiometry", Radiometry(None, None, "UNSUPPORTED", "Missing calibration")).record()
    audit["brdf_status"] = "UNSUPPORTED" if apply_brdf else "NOT_REQUESTED"
    if correction_requested:
        try:
            require_radiometry(cube)
        except ValueError as exc:
            raise DroneCorrectionUnavailableError(str(exc), audit) from exc
    if corrected_hdr.exists() and not overwrite:
        old_header = hdr_to_dict(corrected_hdr)
        if old_header.get("radiometry status") != "VALID" or (apply_brdf and (
            old_header.get("brdf status") != "VALID"
            or old_header.get("brdf kernel math version") != BRDF_KERNEL_MATH_VERSION
            or old_header.get("brdf validation policy") != BRDF_VALIDATION_POLICY
        )):
            raise DroneCorrectionUnavailableError("Existing corrected product lacks validated scientific provenance; use a fresh output directory.", audit)

    topo_ready = apply_topo and _has_required_ancillary(
        cube, ("slope", "aspect", "solar_zn", "solar_az")
    )
    brdf_ready = apply_brdf and _has_required_ancillary(
        cube, ("solar_zn", "solar_az", "sensor_zn", "sensor_az")
    )

    audit["topo_ready"] = topo_ready
    audit["brdf_ready"] = brdf_ready

    stage_record = corrected_stem.with_name(
        corrected_stem.name + "__correction.stage.json"
    )
    stage_signature, stage_payload = _drone_stage_signature(
        "corrected_envi",
        inputs=[envi_img, envi_hdr],
        configuration={
            "algorithm_version": 2,
            **({"brdf_kernel_math_version": BRDF_KERNEL_MATH_VERSION} if apply_brdf else {}),
            **({"brdf_validation_policy": BRDF_VALIDATION_POLICY} if apply_brdf else {}),
            "radiometry": audit["radiometry"],
            "apply_topo": bool(apply_topo),
            "apply_brdf": bool(apply_brdf),
            "use_ndvi_brdf_bins": bool(use_ndvi_brdf_bins),
            "topo_ready": bool(topo_ready),
            "brdf_ready": bool(brdf_ready),
            "brightness_adjustment": False,
            "cloud_mask": False,
            **experimental_configuration,
        },
    )

    existing_stage = _drone_stage_matches(stage_record, stage_signature)
    if (
        not overwrite
        and is_valid_envi_pair(corrected_img, corrected_hdr)
        and existing_stage is not None
    ):
        existing_flags = existing_stage.get("audit")
        if not isinstance(existing_flags, dict):
            existing_flags = _load_existing_drone_correction_flags(corrected_stem)
        if existing_flags:
            audit.update(existing_flags)
            audit["correction_status_source"] = "correction_stage_record"
        else:
            audit["correction_status_source"] = "stage_signature"
        audit["brdf_status"] = old_header.get("brdf status", "UNSUPPORTED")
        audit["reused_existing_corrected"] = True
        LOGGER.info("[drone] corrected ENVI: reused (%s)", corrected_img.name)
        return corrected_img, corrected_hdr, audit

    if not topo_ready and not brdf_ready:
        if correction_requested:
            _cleanup_envi_pair(corrected_img, corrected_hdr)
            raise DroneCorrectionUnavailableError(
                "Requested drone correction could not run because the required ancillary geometry was unavailable.",
                audit,
            )
        shutil.copy2(envi_img, corrected_img)
        shutil.copy2(envi_hdr, corrected_hdr)
        _write_drone_stage_record(
            stage_record,
            signature=stage_signature,
            payload={**stage_payload, "audit": audit},
            outputs=[corrected_img, corrected_hdr],
        )
        LOGGER.info("[drone] corrected ENVI: complete (uncorrected copy)")
        return corrected_img, corrected_hdr, audit

    coeff_path: Path | None = None
    topographic_c = None
    if brdf_ready:
        fit_kwargs: dict[str, Any] = {
            "brdf_kernel_config": HYTOOLS_BRDF_KERNEL_CONFIG,
            "apply_topography": bool(topo_ready),
        }
        if use_ndvi_brdf_bins:
            fit_kwargs["ndvi_config"] = NDVIBinningConfig(enabled=True)
        for name, value in (("topographic_model", topographic_model), ("fitting_mask", brdf_fitting_mask), ("fitting_provenance", brdf_fitting_provenance), ("uncertainty_groups", brdf_uncertainty_groups)):
            if value is not None:
                fit_kwargs[name] = value
        model_dir = corrected_stem.parent
        if getattr(cube, 'campaign_inputs', None) or (cube.radiometry.encoding or {}).get('brightness_calibration_id'):
            # Changed reviewed inputs get a fresh fit identity. Preserve prior
            # coefficients instead of weakening the stale/historical-model gate.
            model_dir = model_dir / 'correction_models' / stage_signature[:16]
            model_dir.mkdir(parents=True, exist_ok=True)
        coeff_path = _call_with_supported_kwargs(
            fit_and_save_brdf_model,
            cube,
            model_dir,
            **fit_kwargs,
        )

    if coeff_path is not None:
        model = json.loads(Path(coeff_path).read_text())
        audit["brdf_model_path"] = str(coeff_path)
        audit["brdf_status"] = model.get("validation", {}).get("status", "UNSUPPORTED")
        if audit["brdf_status"] == "VALID" and model.get("kernel_math_version") != BRDF_KERNEL_MATH_VERSION:
            raise DroneCorrectionUnavailableError("BRDF UNSUPPORTED: incompatible kernel mathematics; use a fresh output directory.", audit)
        if audit["brdf_status"] == "VALID" and model.get("validation_policy") != BRDF_VALIDATION_POLICY:
            raise DroneCorrectionUnavailableError("BRDF UNSUPPORTED: incompatible validation policy; use a fresh output directory.", audit)
        if "topographic_c" in model:
            topographic_c = np.asarray(model["topographic_c"], np.float32)
        brdf_ready = brdf_ready and audit["brdf_status"] == "VALID"
    header = _drone_envi_header(cube)
    if experimental_configuration:
        header["scientific validation status"] = "EXPERIMENTAL"
    if topographic_model is not None:
        header["topographic validation policy"] = topographic_model["policy_version"]
        header["topographic model digest"] = experimental_configuration["topographic_model_sha256"]
    header["brdf status"] = "INCOMPLETE" if brdf_ready else audit["brdf_status"]
    header["brdf model schema"] = 2
    if brdf_ready:
        header["brdf kernel math version"] = BRDF_KERNEL_MATH_VERSION
        header["brdf validation policy"] = BRDF_VALIDATION_POLICY
    header["description"] = f"Drone reflectance; topo requested={apply_topo}; BRDF status={audit['brdf_status']}"
    header.setdefault("reflectance scale factor", float(getattr(cube, "scale_factor", 1.0)))
    if hasattr(cube, "no_data"):
        header.setdefault("data ignore value", float(getattr(cube, "no_data")))
    writer = EnviWriter(corrected_stem, header)
    # Drone scenes are already fully loaded into memory via ``NeonCube``.
    # Fit across the selected footprint once. Campaign application uses bounded
    # strips with that same model; legacy callers retain their full-scene chunk.
    campaign_mode = bool(getattr(cube, 'campaign_inputs', None))
    if campaign_mode and topo_ready and topographic_c is None and topographic_model is None:
        from spectralbridge.corrections import fit_scs_c_coefficients
        topographic_c = fit_scs_c_coefficients(cube)
    chunk_y = min(128, cube.lines) if topographic_model is not None or campaign_mode else cube.lines
    chunk_x = cube.columns
    reporter = TileProgressReporter(
        stage_name="Drone correction",
        total_tiles=cube.chunk_count(chunk_y=chunk_y, chunk_x=chunk_x),
        interactive_mode=False,
        log_every=25,
    )
    no_data_value = (
        float(getattr(cube, "no_data")) if hasattr(cube, "no_data") else None
    )
    try:
        for ys, ye, xs, xe, raw_chunk in cube.iter_chunks(
            chunk_y=chunk_y, chunk_x=chunk_x
        ):
            chunk = np.asarray(raw_chunk, dtype=np.float32)
            if topo_ready:
                topo_input = chunk
                topo_kwargs = {"scs_c": topographic_c} if topographic_model is None else {"conditioned_model": topographic_model}
                topo_candidate = _call_with_supported_kwargs(apply_topo_correct, cube, chunk, ys, ye, xs, xe, **topo_kwargs)
                if _chunk_has_any_valid_reflectance(
                    topo_input,
                    no_data_value=no_data_value,
                ) and not _chunk_has_any_valid_reflectance(
                    topo_candidate,
                    no_data_value=no_data_value,
                ):
                    if topographic_model is not None:
                        chunk = topo_candidate
                        audit["topo_unsupported_chunks"] = audit.get("topo_unsupported_chunks", 0) + 1
                    else:
                        LOGGER.warning(
                            "[drone] Topographic correction collapsed valid reflectance to no-data for %s; "
                            "reverting to the pre-topo chunk.",
                            corrected_stem.name,
                        )
                        audit["topo_fallback_due_to_nodata"] = True
                        chunk = topo_input
                else:
                    chunk = topo_candidate
                    audit["topo_applied"] = True
            if brdf_ready:
                brdf_input = chunk
                brdf_kwargs: dict[str, Any] = {
                    "coeff_path": coeff_path,
                    "input_stage": "topographic_only" if (audit["topo_applied"] or (topographic_model is not None and topo_ready)) else "uncorrected",
                    "brdf_kernel_config": HYTOOLS_BRDF_KERNEL_CONFIG,
                }
                if use_ndvi_brdf_bins:
                    brdf_kwargs["ndvi_config"] = NDVIBinningConfig(enabled=True)
                brdf_candidate = _call_with_supported_kwargs(
                    apply_brdf_correct,
                    cube,
                    chunk,
                    ys,
                    ye,
                    xs,
                    xe,
                    **brdf_kwargs,
                )
                if _chunk_has_any_valid_reflectance(
                    brdf_input,
                    no_data_value=no_data_value,
                ) and not _chunk_has_any_valid_reflectance(
                    brdf_candidate,
                    no_data_value=no_data_value,
                ):
                    LOGGER.warning(
                        "[drone] BRDF correction collapsed valid reflectance to no-data for %s; "
                        "reverting to the pre-BRDF chunk.",
                        corrected_stem.name,
                    )
                    audit["brdf_fallback_due_to_nodata"] = True
                    chunk = brdf_input
                else:
                    chunk = brdf_candidate
                    audit["brdf_applied"] = True
            writer.write_chunk(chunk, ys, xs)
            reporter.update(1)
    finally:
        writer.close()
        reporter.close()

    if not is_valid_envi_pair(corrected_img, corrected_hdr):
        _cleanup_envi_pair(corrected_img, corrected_hdr)
        raise RuntimeError(
            f"Drone correction stage failed to produce a valid ENVI pair: {corrected_img} / {corrected_hdr}"
        )

    if correction_requested and not audit["topo_applied"] and not audit["brdf_applied"]:
        _cleanup_envi_pair(corrected_img, corrected_hdr)
        if audit["topo_fallback_due_to_nodata"] or audit["brdf_fallback_due_to_nodata"]:
            raise DroneCorrectionUnavailableError(
                "Requested drone correction was attempted but reverted because it collapsed valid reflectance to no-data.",
                audit,
            )
        raise DroneCorrectionUnavailableError(
            "Requested drone correction did not produce a corrected output.",
            audit,
        )

    if audit["brdf_applied"]:
        finalize_scientific_header(corrected_hdr, header, brdf_status="VALID")

    if apply_brdf and not audit["brdf_applied"] and audit["brdf_status"] == "VALID":
        audit["brdf_status"] = "INVALID"
        finalize_scientific_header(corrected_hdr, header, brdf_status="INVALID")
    if apply_brdf and audit["brdf_status"] != "VALID":
        raise DroneCorrectionUnavailableError(
            "BRDF " + audit["brdf_status"] + ": retained native/topographic-only products; approved downstream processing is blocked.", audit)

    _write_drone_stage_record(
        stage_record,
        signature=stage_signature,
        payload={**stage_payload, "audit": audit},
        outputs=[corrected_img, corrected_hdr],
    )
    LOGGER.info("[drone] corrected ENVI: complete (%s)", corrected_img.name)

    return corrected_img, corrected_hdr, audit


def _write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def _remove_file_if_exists(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except FileNotFoundError:
        return


def _cleanup_envi_pair(img_path: Path, hdr_path: Path) -> None:
    _remove_file_if_exists(img_path)
    _remove_file_if_exists(hdr_path)


def _write_drone_audit_json(file_audit: dict[str, Any]) -> Path:
    qa_json_path = Path(str(file_audit["qa_json_path"]))
    payload = {
        "platform": "drone",
        "status": file_audit.get("status"),
        "error": file_audit.get("error"),
        "qa_rendered": False,
        "audit": file_audit,
    }
    return _write_json(qa_json_path, payload)


def _normalise_bounds(bounds: Any) -> list[float] | None:
    if bounds is None:
        return None
    values = [float(value) for value in bounds]
    return values if len(values) == 4 else None


def _normalise_transform(transform: Any) -> list[float] | None:
    if transform is None:
        return None
    try:
        return [float(value) for value in tuple(transform)[:6]]
    except Exception:
        return None


def _crs_to_string(crs: Any) -> str | None:
    if crs is None:
        return None
    if hasattr(crs, "to_string"):
        try:
            return crs.to_string()
        except Exception:
            pass
    return str(crs)


def collect_drone_spatial_diagnostics(
    *,
    raster_img: Path,
    polygons_path: Path,
) -> dict[str, Any]:
    """Collect drone-only raster/polygon overlay diagnostics before extraction."""

    geopandas = __import__("geopandas")
    rasterio = __import__("rasterio")
    from shapely.geometry import box

    polygons = geopandas.read_file(polygons_path)
    if polygons.empty:
        raise ValueError(f"No polygons were found in {polygons_path}")

    with rasterio.open(raster_img) as src:
        raster_crs = src.crs
        raster_bounds = src.bounds
        raster_transform = src.transform
        raster_width = src.width
        raster_height = src.height
        raster_nodata = src.nodata

    polygon_crs = polygons.crs
    polygon_total_bounds = _normalise_bounds(polygons.total_bounds)
    reprojected_polygons = polygons
    reprojected = False
    if polygon_crs is None and raster_crs is not None:
        reprojected_polygons = polygons.set_crs(raster_crs)
        reprojected = True
    elif raster_crs is not None and polygon_crs != raster_crs:
        reprojected_polygons = polygons.to_crs(raster_crs)
        reprojected = True

    raster_bounds_poly = box(*raster_bounds)
    reprojected_polygon_total_bounds = _normalise_bounds(reprojected_polygons.total_bounds)
    overlap_after_reproject = False
    if reprojected_polygon_total_bounds is not None:
        overlap_after_reproject = bool(
            box(*reprojected_polygon_total_bounds).intersects(raster_bounds_poly)
        )
    intersecting_polygon_count = int(
        reprojected_polygons.geometry.intersects(raster_bounds_poly).sum()
    )

    return {
        "raster_path": str(raster_img),
        "raster_crs": _crs_to_string(raster_crs),
        "raster_bounds": _normalise_bounds(raster_bounds),
        "raster_transform": _normalise_transform(raster_transform),
        "raster_width": int(raster_width),
        "raster_height": int(raster_height),
        "raster_nodata": None if raster_nodata is None else float(raster_nodata),
        "polygon_path": str(polygons_path),
        "polygon_crs": _crs_to_string(polygon_crs),
        "polygon_total_bounds": polygon_total_bounds,
        "polygon_count": int(len(polygons)),
        "reprojected_polygon_crs": _crs_to_string(reprojected_polygons.crs),
        "reprojected_polygon_total_bounds": reprojected_polygon_total_bounds,
        "polygon_reprojected": reprojected,
        "bounds_overlap_after_reproject": overlap_after_reproject,
        "intersecting_polygon_count": intersecting_polygon_count,
    }


def save_drone_overlay_debug_plot(
    *,
    polygons_path: Path,
    raster_bounds: list[float] | tuple[float, float, float, float],
    raster_crs: str | None,
    output_path: Path,
) -> Path:
    """Write a lightweight overlay PNG for drone polygon/raster diagnostics."""

    geopandas = __import__("geopandas")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    polygons = geopandas.read_file(polygons_path)
    if polygons.empty:
        raise ValueError(f"No polygons were found in {polygons_path}")

    if raster_crs is not None:
        if polygons.crs is None:
            polygons = polygons.set_crs(raster_crs)
        elif _crs_to_string(polygons.crs) != raster_crs:
            polygons = polygons.to_crs(raster_crs)

    minx, miny, maxx, maxy = [float(value) for value in raster_bounds]
    width = max(maxx - minx, 1.0)
    height = max(maxy - miny, 1.0)

    fig, ax = plt.subplots(figsize=(4, 4))
    ax.add_patch(
        Rectangle(
            (minx, miny),
            width,
            height,
            fill=False,
            linewidth=2.0,
            edgecolor="tab:blue",
            label="raster bounds",
        )
    )
    polygons.boundary.plot(ax=ax, color="tab:orange", linewidth=1.0, label="polygons")
    pad_x = width * 0.05
    pad_y = height * 0.05
    ax.set_xlim(minx - pad_x, maxx + pad_x)
    ax.set_ylim(miny - pad_y, maxy + pad_y)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("Drone overlay debug")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.legend(loc="best")
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    return output_path


def _build_polygon_pixel_index_for_raster(
    *,
    raster_img: Path,
    raster_hdr: Path,
    polygons_path: Path,
    output_path: Path,
    flight_id: str,
    overwrite: bool = False,
) -> Path:
    if output_path.exists() and not overwrite:
        return output_path

    geopandas = __import__("geopandas")
    rasterio = __import__("rasterio")
    from rasterio.features import rasterize
    from rasterio.transform import xy

    polygons = geopandas.read_file(polygons_path)
    if polygons.empty:
        raise ValueError(f"No polygons were found in {polygons_path}")

    is_valid, message = validate_coordinate_match(
        polygons, raster_img, raster_hdr, tolerance_m=50000.0
    )
    if not is_valid:
        LOGGER.warning("[drone-polygons] Coordinate validation warning: %s", message)

    with rasterio.open(raster_img) as src:
        transform = src.transform
        width = src.width
        height = src.height
        dataset_crs = src.crs
        crs_epsg = dataset_crs.to_epsg() if dataset_crs else None

    if polygons.crs is None and dataset_crs is not None:
        polygons = polygons.set_crs(dataset_crs)
    elif dataset_crs is not None and polygons.crs != dataset_crs:
        polygons = polygons.to_crs(dataset_crs)

    polygons = polygons.reset_index(drop=True).copy()
    if "polygon_id" in polygons and polygons["polygon_id"].is_unique:
        polygons["polygon_id"] = polygons["polygon_id"].astype("int64", copy=False)
    else:
        polygons["polygon_id"] = np.arange(1, len(polygons) + 1, dtype="int64")

    shapes = [
        (geom, int(pid))
        for geom, pid in zip(polygons.geometry, polygons["polygon_id"])
        if geom is not None and not geom.is_empty
    ]
    if not shapes:
        raise ValueError("All polygons were empty; nothing to index")

    polygon_grid = rasterize(
        shapes,
        out_shape=(height, width),
        transform=transform,
        fill=0,
        dtype="int32",
        all_touched=False,
    )
    mask = polygon_grid > 0
    if not mask.any():
        raise ValueError("No pixels intersected the supplied polygons")

    rows, cols = np.nonzero(mask)
    xs, ys = xy(transform, rows, cols, offset="center")
    df = pd.DataFrame(
        {
            "pixel_id": rows.astype("int64") * width + cols.astype("int64"),
            "row": rows.astype("int32"),
            "col": cols.astype("int32"),
            "x": np.asarray(xs, dtype="float64"),
            "y": np.asarray(ys, dtype="float64"),
            "polygon_id": polygon_grid[rows, cols].astype("int64", copy=False),
            "flight_id": flight_id,
            "polygon_source": str(polygons_path),
            "reference_product": raster_img.stem,
        }
    )
    if dataset_crs is not None:
        df["raster_crs"] = dataset_crs.to_string()
    if crs_epsg is not None:
        df["epsg"] = pd.Series(crs_epsg, index=df.index, dtype="Int64")

    df = ensure_coord_columns(df, transform=transform, crs_epsg=crs_epsg or 0)

    attribute_columns = [
        col for col in polygons.columns if col != polygons.geometry.name
    ]
    polygon_attrs = polygons[attribute_columns].copy()
    polygon_attrs["polygon_geometry_wkb"] = polygons.geometry.to_wkb()
    df = df.merge(polygon_attrs, on="polygon_id", how="left")

    _write_dataframe_parquet(df, output_path)
    return output_path


def _merge_drone_polygon_outputs(
    outputs: list[str], output_path: Path, overwrite: bool = False
) -> Path:
    from spectralbridge.radiometry import require_physical_table
    for source in outputs:
        require_physical_table(source)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not overwrite:
        require_physical_table(output_path)
        return output_path
    if not outputs:
        raise ValueError("No polygon parquet outputs were provided for drone merge")

    con = duckdb.connect()
    try:
        files = ", ".join(
            ["'" + str(Path(path)).replace("'", "''") + "'" for path in outputs]
        )
        con.execute(
            "COPY (SELECT * FROM read_parquet(["
            + files
            + "], union_by_name=true)) TO ? (FORMAT PARQUET, COMPRESSION ZSTD, KV_METADATA {'spectralbridge.reflectance_units': 'physical_reflectance_v1'})",
            [str(output_path)],
        )
    finally:
        con.close()
    return output_path


def _enrich_drone_polygon_parquet_with_index(
    polygon_parquet_path: Path,
    polygon_index_path: Path,
    *,
    overwrite: bool = True,
) -> Path:
    """Attach polygon index metadata to each extracted drone pixel row.

    The raw ENVI extraction step writes only the pixel-level spectral fields.
    For downstream CSV review and modeling we want each pixel row to also carry
    the polygon identifier and all non-geometry polygon attributes from the
    index parquet. This helper rewrites the polygon parquet in-place so the
    enriched schema propagates to both the per-flight CSV and the merged output.
    """

    from spectralbridge.radiometry import require_physical_table
    require_physical_table(polygon_parquet_path)
    polygon_parquet_path = Path(polygon_parquet_path)
    polygon_index_path = Path(polygon_index_path)
    if not polygon_parquet_path.exists():
        raise FileNotFoundError(polygon_parquet_path)
    if not polygon_index_path.exists():
        raise FileNotFoundError(polygon_index_path)

    temp_path = polygon_parquet_path.with_name(
        f"{polygon_parquet_path.stem}__enriched_tmp.parquet"
    )
    if temp_path.exists():
        temp_path.unlink()

    con = duckdb.connect()
    try:
        index_columns = _describe_parquet_columns(con, polygon_index_path)
        pixel_columns = _describe_parquet_columns(con, polygon_parquet_path)
        if not overwrite and set(index_columns).issubset(pixel_columns):
            return polygon_parquet_path
        select_terms = [
            f"idx.{_quote_identifier(col)} AS {_quote_identifier(col)}"
            for col in index_columns
        ]
        seen_columns = set(index_columns)
        for col in pixel_columns:
            if col == "pixel_id" or col in seen_columns:
                continue
            select_terms.append(
                f"px.{_quote_identifier(col)} AS {_quote_identifier(col)}"
            )
            seen_columns.add(col)

        copy_sql = (
            "COPY (SELECT "
            + ", ".join(select_terms)
            + " FROM read_parquet('"
            + _quote_path(polygon_index_path)
            + "') idx INNER JOIN read_parquet('"
            + _quote_path(polygon_parquet_path)
            + "') px USING (pixel_id)) TO '"
            + _quote_path(temp_path)
            + "' (FORMAT PARQUET, COMPRESSION ZSTD, KV_METADATA {'spectralbridge.reflectance_units': 'physical_reflectance_v1'})"
        )
        con.execute(copy_sql)
    finally:
        con.close()

    if polygon_parquet_path.exists():
        polygon_parquet_path.unlink()
    temp_path.replace(polygon_parquet_path)
    return polygon_parquet_path


def _export_csv_copy_from_parquet(
    parquet_path: Path,
    csv_path: Path | None = None,
    *,
    overwrite: bool = False,
) -> Path:
    """Write a CSV sidecar from an existing Parquet table for portability."""

    parquet_path = Path(parquet_path)
    csv_path = Path(csv_path) if csv_path is not None else parquet_path.with_suffix(".csv")
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    if csv_path.exists() and not overwrite:
        return csv_path
    if not parquet_path.exists():
        raise FileNotFoundError(f"Cannot export CSV sidecar; missing parquet: {parquet_path}")
    if csv_path.exists():
        csv_path.unlink()

    parquet_literal = str(parquet_path).replace("'", "''")
    csv_literal = str(csv_path).replace("'", "''")
    con = duckdb.connect()
    try:
        con.execute(
            "COPY (SELECT * FROM read_parquet('"
            + parquet_literal
            + "')) TO '"
            + csv_literal
            + "' (FORMAT CSV, HEADER)"
        )
    finally:
        con.close()
    return csv_path


def _try_export_csv_copy_from_parquet(
    parquet_path: Path,
    csv_path: Path | None = None,
    *,
    overwrite: bool = False,
    context_label: str,
) -> tuple[Path | None, str | None]:
    """Attempt CSV sidecar export without blocking the main drone outputs."""

    try:
        return (
            _export_csv_copy_from_parquet(
                parquet_path,
                csv_path=csv_path,
                overwrite=overwrite,
            ),
            None,
        )
    except Exception as exc:
        LOGGER.warning(
            "[drone] CSV sidecar export failed for %s (%s): %s",
            parquet_path,
            context_label,
            exc,
        )
        return None, str(exc)


def _drone_status_color(status: str) -> str | None:
    if status in {
        _DRONE_STATUS_SUCCESS_EXTRACTED,
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP,
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS,
    }:
        return _ANSI_GREEN
    if status == _DRONE_STATUS_FAILED_OTHER:
        return _ANSI_RED
    return None


def _supports_ansi(stream: Any) -> bool:
    return bool(getattr(stream, "isatty", lambda: False)())


def _colorize_drone_message(message: str, *, status: str | None = None) -> str:
    if status is None:
        return message
    color = _drone_status_color(status)
    if color is None or not _supports_ansi(sys.stderr):
        return message
    return f"{color}{message}{_ANSI_RESET}"


def _drone_emit(message: str, *, status: str | None = None) -> None:
    rendered = _colorize_drone_message(message, status=status)
    if tqdm is not None:
        try:  # pragma: no cover - tqdm.write is a thin wrapper
            tqdm.write(rendered, file=sys.stderr)
            return
        except Exception:
            pass
    print(rendered, file=sys.stderr)


def _format_elapsed(seconds: float) -> str:
    if seconds < 60.0:
        return f"{seconds:.1f}s"
    minutes, secs = divmod(seconds, 60.0)
    if minutes < 60.0:
        return f"{int(minutes)}m {secs:.1f}s"
    hours, minutes = divmod(int(minutes), 60)
    return f"{hours}h {minutes}m {secs:.1f}s"


def _format_eta(elapsed_samples: list[float], remaining: int) -> str | None:
    if len(elapsed_samples) < 2 or remaining <= 0:
        return None
    avg_seconds = sum(elapsed_samples) / len(elapsed_samples)
    return _format_elapsed(avg_seconds * remaining)


def _classify_drone_exception(exc: Exception) -> tuple[str, str]:
    reason = str(exc).strip() or exc.__class__.__name__
    if isinstance(exc, DroneCorrectionUnavailableError) or (isinstance(exc, ValueError) and str(exc).startswith(("BRDF ", "Radiometry ", "Translation UNSUPPORTED"))):
        return _DRONE_STATUS_BLOCKED_SCIENTIFIC, reason
    return _DRONE_STATUS_FAILED_OTHER, reason


def _scientific_qa_status(file_audit: Mapping[str, Any]) -> str:
    """Separate scientific caution from successful pipeline execution."""

    solar = file_audit.get("solar_geometry_validation")
    if isinstance(solar, Mapping) and solar.get("solar_geometry_repaired"):
        return "caution"
    if file_audit.get("qa_warnings"):
        return "caution"
    products = file_audit.get("translation_products")
    if isinstance(products, list) and any(
        isinstance(product, Mapping) and product.get("caution_target_bands")
        for product in products
    ):
        return "caution"
    return "eligible"


def _has_drone_qa_inputs(file_audit: dict[str, Any]) -> bool:
    raw_img = Path(str(file_audit.get("working_raster_path", "")))
    corrected_img = Path(str(file_audit.get("corrected_raster_path", "")))
    return raw_img.exists() and corrected_img.exists()


def _reconcile_drone_completion(
    results: dict[str, Any],
    *,
    output_dir: Path,
    extraction_mode: str,
    apply_topo: bool,
    apply_brdf: bool,
    apply_translation: bool,
    report_valid: bool | None,
    allow_no_polygon_overlap: bool = False,
) -> dict[str, int]:
    """Demote flights missing requested artifacts before counting success."""

    successful = {
        _DRONE_STATUS_SUCCESS_EXTRACTED,
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP,
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS,
    }
    for audit in results["qa_summary"]["files"]:
        if audit.get("status") not in successful:
            continue
        paths = build_drone_output_paths(
            output_dir, flight_stem=str(audit["flight_stem"])
        )
        targets = audit.get("expected_translation_sensors", [])
        contract = required_drone_outputs(
            paths,
            extraction_mode=extraction_mode,
            translation_targets=targets,
            translation_naming_style=str(audit.get("translation_naming_style", "legacy")),
            include_report=report_valid is not None,
        )
        no_overlap_allowed = (allow_no_polygon_overlap and extraction_mode == "polygon"
                              and audit["status"] == _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP)
        if no_overlap_allowed:
            contract = tuple(item for item in contract if item.name not in {"polygon_index", "polygon_library"}
                             and not item.name.startswith("translated_library_"))
        missing = _invalid_drone_outputs(contract)
        audit["allow_no_polygon_overlap"] = allow_no_polygon_overlap
        audit["required_output_contract"] = [item.name for item in contract]
        if apply_translation and not targets:
            missing.append("translation: no target plans were produced")
        for correction, requested in (("topo", apply_topo), ("brdf", apply_brdf)):
            if requested and not audit["flags"].get(f"{correction}_applied", False):
                missing.append(f"{correction}: requested correction was not applied")
        if audit["status"] == _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP and not no_overlap_allowed:
            missing.append("polygon: requested extraction had no overlapping pixels")
        if report_valid is False:
            missing.append("report: final QA summary PDF is absent or empty")
        if missing:
            audit["missing_required_outputs"] = missing
            audit["status"] = _DRONE_STATUS_FAILED_OTHER
            audit["execution_status"] = "failed"
            audit["scientific_qa_status"] = "not_evaluated"
            audit["error"] = "Requested drone output contract incomplete: " + "; ".join(missing)
            results["failed"].append(
                {"input": audit["input_source_path"], "error": audit["error"]}
            )
            _write_drone_audit_json(audit)

    results["processed"] = [
        str(audit["input_source_path"])
        for audit in results["qa_summary"]["files"]
        if audit.get("status") in {
            _DRONE_STATUS_SUCCESS_EXTRACTED,
            _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP,
            _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS,
        }
    ]
    status_counts = {
        status: sum(
            audit.get("status") == status for audit in results["qa_summary"]["files"]
        )
        for status in (
            _DRONE_STATUS_SUCCESS_EXTRACTED,
            _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP,
            _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS,
            _DRONE_STATUS_BLOCKED_SCIENTIFIC,
            _DRONE_STATUS_FAILED_OTHER,
        )
    }
    summary = results["qa_summary"]
    summary["brightness_adjustment_applied"] = any(audit.get("flags", {}).get("brightness_applied", False) for audit in summary["files"])
    summary["status_counts"] = status_counts
    summary["success_count"] = len(results["processed"])
    summary["success_extracted_count"] = status_counts[_DRONE_STATUS_SUCCESS_EXTRACTED]
    summary["success_qa_only_no_polygon_overlap_count"] = status_counts[_DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP]
    summary["success_qa_only_no_polygons_count"] = status_counts[
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS
    ]
    summary["skipped_no_polygon_overlap_count"] = sum(
        any(
            marker in str(audit.get("polygon_extraction_skipped_reason", ""))
            for marker in _DRONE_NO_OVERLAP_REASONS
        )
        for audit in summary["files"]
    )
    summary["failed_other_count"] = status_counts[_DRONE_STATUS_FAILED_OTHER]
    summary["blocked_scientific_count"] = status_counts[
        _DRONE_STATUS_BLOCKED_SCIENTIFIC
    ]
    summary["execution_status"] = (
        "completed_with_failures"
        if status_counts[_DRONE_STATUS_FAILED_OTHER]
        else "completed"
    )
    file_scientific_statuses = {
        str(audit.get("scientific_qa_status")) for audit in summary["files"]
    }
    summary["scientific_qa_status"] = (
        "blocked"
        if status_counts[_DRONE_STATUS_BLOCKED_SCIENTIFIC]
        else "caution"
        if "caution" in file_scientific_statuses
        else "not_evaluated"
        if status_counts[_DRONE_STATUS_FAILED_OTHER]
        else "eligible"
    )
    results["status"] = (
        "complete"
        if not results["failed"] and not results.get("blocked")
        else "incomplete"
    )
    summary["status"] = results["status"]
    return status_counts


def run_drone_pipeline(
    input_h5_dir: str | Path,
    polygon_path: str | Path | None = None,
    output_dir: str | Path = ".",
    apply_topo: bool = True,
    apply_brdf: bool = True,
    use_ndvi_brdf_bins: bool = False,
    apply_brightness_adjustment: bool = False,
    overwrite: bool = False,
    tiff_wavelengths_nm: Sequence[float] | np.ndarray | None = None,
    tiff_fwhm_nm: Sequence[float] | np.ndarray | None = None,
    tiff_solar_zenith_deg: float | None = None,
    tiff_solar_azimuth_deg: float | None = None,
    tiff_sensor_zenith_deg: float | None = None,
    tiff_sensor_azimuth_deg: float | None = None,
    drone_manifest_path: str | Path | None = None,
    drone_manifest_timezone: str | None = "UTC",
    require_solar_geometry: bool = True,
    extraction_mode: str | None = None,
    parquet_chunk_size: int = 2048,
    merge_extractions: bool = False,
    apply_translation: bool = False,
    translation_coefficients: str | Path | None = None,
    translation_weighting: str | None = None,
    translation_strict: bool = False,
    landsat_qa: bool = False,
    landsat_product: str | Path | None = None,
    landsat_search_days: int = 16,
    comparison_neon_product: str | Path | None = None,
    raise_on_incomplete: bool = True,
    solar_qa_timezone: str | None = None,
    radiometry: dict[str, Any] | None = None,
    brightness_calibration: dict[str, Any] | str | Path | None = None,
    camera_geometry: dict[str, Any] | None = None,
    processing_mask: dict[str, Any] | None = None,
    translation_target_sensors: Sequence[str] | None = None,
    translation_naming_style: str = "legacy",
    translation_output_scale_factor: float = 1.0,
    translation_brightness_system_pair: str | None = None,
    allow_no_polygon_overlap: bool = False,
) -> dict[str, Any]:
    """Run the drone pipeline from local HDF5 or reflectance TIFF sources.

    Parameters
    ----------
    input_h5_dir : str | Path
        Existing local supported HDF5/TIFF file or directory; discovery recurses through source packages.
    polygon_path : str | Path | None, default=None
        Existing polygon vector dataset for extraction; coordinates are handled by the established polygon workflow.
    output_dir : str | Path, default='.'
        Directory for generated products; bulk outputs must be outside the read-only input tree.
    apply_topo : bool, default=True
        Request topographic correction with verified physical radiometry and required terrain/solar geometry. Applied status is not independent physical validation.
    apply_brdf : bool, default=True
        Request BRDF correction with verified radiometry and supported angular rank, conditioning and predictions. Unsupported requests are scientifically blocked; False explicitly records NOT_REQUESTED.
    use_ndvi_brdf_bins : bool, default=False
        Opt into the existing NDVI-stratified BRDF fitting behavior rather than the default fit.
    apply_brightness_adjustment : bool, default=False
        Opt into the established brightness adjustment; does not change the packaged coefficients.
    radiometry : dict[str, Any] | None, default=None
        Authoritative affine record or verified typed source encoding. Embedded declarations, checksum-bound sidecars and exact known source fingerprints are recognized automatically; value ranges and identity TIFF scale tags are insufficient. Source H5 records remain immutable; provide different flight calibrations in separate calls.
    overwrite : bool, default=False
        Replace existing requested products; False preserves reusable products or rejects a conflicting destination.
    tiff_wavelengths_nm : Sequence[float] | np.ndarray | None, default=None
        Explicit per-band center wavelengths in nanometers for TIFF inputs lacking embedded spectral metadata; must match band order/count.
    tiff_fwhm_nm : Sequence[float] | np.ndarray | None, default=None
        Per-band full widths at half maximum in nanometers, aligned with TIFF bands; None uses supported metadata.
    tiff_solar_zenith_deg : float | None, default=None
        Explicit TIFF solar zenith in degrees when valid embedded metadata are unavailable.
    tiff_solar_azimuth_deg : float | None, default=None
        Explicit TIFF solar azimuth in degrees when valid embedded metadata are unavailable.
    tiff_sensor_zenith_deg : float | None, default=None
        Explicit TIFF view zenith in degrees when valid embedded metadata are unavailable.
    tiff_sensor_azimuth_deg : float | None, default=None
        Explicit TIFF view azimuth in degrees when valid embedded metadata are unavailable.
    drone_manifest_path : str | Path | None, default=None
        Existing flight manifest providing acquisition identity/time; None uses supported discovery or embedded metadata.
    drone_manifest_timezone : str | None, default='UTC'
        Timezone used to interpret manifest acquisition times; the default is UTC.
    require_solar_geometry : bool, default=True
        Require scientifically usable solar geometry before correction rather than silently proceeding without it.
    extraction_mode : str | None, default=None
        'full' writes pixel Parquet, 'polygon' requires polygons; None preserves the entry point's documented default extraction behavior.
    parquet_chunk_size : int, default=2048
        Positive pixel/window processing budget for bounded extraction; the default and interpretation follow the selected producer.
    merge_extractions : bool, default=False
        Explicit opt-in to legacy campaign-wide pixel-table merging; normal bulk consumers use separate completed flights.
    apply_translation : bool, default=False
        Create separate Landsat-like application products using the reviewed coefficient registry; does not overwrite corrected native MicaSense.
    translation_coefficients : str | Path | None, default=None
        Optional reviewed registry JSON path; None uses the packaged static coefficient set.
    translation_weighting : str | None, default=None
        Optional reviewed weighting selection; normal production uses the predetermined site-balanced weighting.
    translation_strict : bool, default=False
        Treat unsupported/flagged translation conditions as blocking rather than returning the configured non-strict status.
    landsat_qa : bool, default=False
        Enable actual Landsat comparison QA for translated products; requires apply_translation=True and appropriate data/dependencies.
    landsat_product : str | Path | None, default=None
        Optional existing actual Landsat product for independent comparison; None permits the documented search path.
    landsat_search_days : int, default=16
        Nonnegative acquisition-date search radius in days for actual Landsat comparison.
    comparison_neon_product : str | Path | None, default=None
        Optional independent NEON product for common-support comparison QA.
    allow_no_polygon_overlap : bool, default=False
        Explicitly permit completed raster/QA products with no overlapping crown pixels.
        Records the no-overlap status and writes no invented polygon spectra.
        All other output and scientific requirements remain mandatory.
    raise_on_incomplete : bool, default=True
        Raise DronePipelineIncompleteError when flights fail or are scientifically blocked; its results attribute retains structured status.
    brightness_calibration : dict or path, optional
        Reviewed per-flight gain/offset JSON bound to source SHA-256 and wavelengths. Composes source decoding once; original source bytes are unchanged.
    camera_geometry : dict, optional
        Explicit camera CSV, same-grid surface, assignment policy, height datum and provenance. Nearest-camera scenarios require acknowledgement and remain labelled as assumptions.
    processing_mask : dict, optional
        Same-grid categorical exclusion mask with explicit keep value/codes and provenance; applies to fitting and application without changing source pixels.
    translation_brightness_system_pair : str, optional
        Explicit draft NIWO percent table applied after OLI translation; defaults off.
    translation_target_sensors : sequence of str, optional
        Explicit complete target subset from the reviewed translation registry.
    translation_naming_style : str, default='legacy'
        Existing legacy or opt-in MicaSense delivery naming helper.
    translation_output_scale_factor : float, default=1.0
        Positive storage multiplier for translated fractional reflectance; physical units remain explicit in headers.
    solar_qa_timezone : str | None, default=None
        Optional timezone override for solar-geometry QA; None follows the existing metadata/timezone resolution.

    Returns
    -------
    dict[str, Any]
        Per-flight processed/reused/failed/blocked outcomes and QA/output paths; incomplete runs normally raise with this payload attached.

    Raises
    ------
    DroneCorrectionUnavailableError
        If scientifically required correction inputs cannot be validated.
    DronePipelineIncompleteError
        If any requested flight is incomplete and raise_on_incomplete is True; inspect the attached results.
    ValueError
        If the supplied options, dimensions, support or provenance violate the input contract.

    Notes
    -----
    ``extraction_mode="full"`` writes a full-pixel Parquet table from the
    corrected drone ENVI product. ``"polygon"`` uses ``polygon_path`` and the
    existing polygon extraction path. The default preserves historical
    behavior: polygon mode when polygons are supplied, otherwise QA-only.
    Per-flight extraction products remain separate by default;
    ``merge_extractions=True`` opts into legacy campaign-wide pixel-table
    materialization. Bulk analysis does not require that merge.
    Translation is opt-in and consumes a versioned packaged registry by default,
    or an explicitly supplied reviewed bulk artifact. The predetermined
    production weighting is site-balanced. It creates separate Landsat-like
    products; corrected native MicaSense is never overwritten.
    By default an incomplete run raises :class:`DronePipelineIncompleteError`
    with the structured result available as ``exc.results``.

    See Also
    --------
    spectralbridge.pipelines.pipeline.process_one_flightline : Related source-derived API contract.

    Examples
    --------
    Requires an existing supported source tree with usable spectral/spatial/solar metadata. Choose a separate output directory.

    >>> from spectralbridge import run_drone_pipeline
    >>> result = run_drone_pipeline(input_h5_dir=source_dir, output_dir=output_dir)  # doctest: +SKIP
    """

    run_started = time.monotonic()
    input_h5_dir = Path(input_h5_dir)
    output_dir = Path(output_dir)
    polygon_path = Path(polygon_path) if polygon_path is not None else None
    output_dir.mkdir(parents=True, exist_ok=True)
    if parquet_chunk_size < 1:
        raise ValueError("parquet_chunk_size must be at least 1")
    if landsat_search_days < 0:
        raise ValueError("landsat_search_days must be non-negative")
    if translation_brightness_system_pair is not None and not apply_translation:
        raise ValueError("Translation brightness requires apply_translation=True")
    if apply_translation:
        if translation_coefficients is None:
            translation_coefficients = packaged_drone_translation_coefficients_path()
        if translation_weighting is None:
            translation_weighting = PRODUCTION_TRANSLATION_WEIGHTING
    if (landsat_qa or landsat_product is not None or comparison_neon_product is not None) and not apply_translation:
        raise ValueError(
            "Landsat/NEON comparison QA requires apply_translation=True"
        )
    landsat_qa = bool(landsat_qa or landsat_product is not None)
    if extraction_mode is None:
        actual_extraction_mode = "polygon" if polygon_path is not None else "qa_only"
    else:
        actual_extraction_mode = str(extraction_mode).strip().lower()
        if actual_extraction_mode not in {"full", "polygon"}:
            raise ValueError("extraction_mode must be 'full', 'polygon', or None")
    if actual_extraction_mode == "polygon" and polygon_path is None:
        raise ValueError("extraction_mode='polygon' requires polygon_path")
    drone_manifest_path = _resolve_drone_manifest_path(
        drone_manifest_path,
        input_path=input_h5_dir,
    )
    drone_manifest = load_drone_manifest(drone_manifest_path)
    effective_manifest_timezone = (
        solar_qa_timezone
        if solar_qa_timezone is not None
        else drone_manifest_timezone
    )

    results: dict[str, Any] = {
        "platform": "drone",
        "processed": [],
        "blocked": [],
        "failed": [],
        "outputs": [],
        "translation_outputs": [],
        "matched_source_outputs": [],
        "translated_libraries": [],
        "merged": None,
        "merged_csv": None,
        "translated_merged": None,
        "qa_summary": {
            "platform": "drone",
            "execution_status": "processing",
            "scientific_qa_status": "pending",
            "spectral_branch": "affine_cross_sensor_translation",
            "brightness_offset": 0.0,
            "brightness_adjustment_requested": bool(apply_brightness_adjustment or brightness_calibration is not None or translation_brightness_system_pair is not None),
            "brightness_adjustment_applied": False,
            "cloud_mask_applied": False,
            "ndvi_brdf_bins_enabled": bool(use_ndvi_brdf_bins),
            "drone_manifest_path": (
                str(drone_manifest_path) if drone_manifest_path is not None else None
            ),
            "drone_manifest_timezone": effective_manifest_timezone,
            "require_solar_geometry": bool(require_solar_geometry),
            "extraction_mode": actual_extraction_mode,
            "parquet_chunk_size": int(parquet_chunk_size),
            "merge_extractions": bool(merge_extractions),
            "translation_requested": bool(apply_translation),
            "translation_coefficient_path": (
                str(translation_coefficients)
                if translation_coefficients is not None
                else None
            ),
            "translation_weighting": translation_weighting,
            "translation_strict": bool(translation_strict),
            "translation_target_sensors": list(translation_target_sensors) if translation_target_sensors is not None else None,
            "translation_naming_style": translation_naming_style,
            "translation_output_scale_factor": float(translation_output_scale_factor),
            "translation_brightness_system_pair": translation_brightness_system_pair,
            "landsat_qa_requested": bool(landsat_qa),
            "landsat_product": (
                str(landsat_product) if landsat_product is not None else None
            ),
            "landsat_search_days": int(landsat_search_days),
            "comparison_neon_product": (
                str(comparison_neon_product)
                if comparison_neon_product is not None
                else None
            ),
            "files": [],
        },
    }

    input_sources = _discover_drone_input_sources(input_h5_dir)
    if any(value is not None for value in (brightness_calibration, camera_geometry, processing_mask)) and len(input_sources) != 1:
        raise ValueError("Per-flight calibration/camera/mask contracts require exactly one authoritative input per call")
    if translation_naming_style not in {"legacy", "micasense"}:
        raise ValueError("translation_naming_style must be legacy or micasense")
    if not np.isfinite(translation_output_scale_factor) or translation_output_scale_factor <= 0:
        raise ValueError("translation_output_scale_factor must be finite and positive")
    run_input_paths: list[Path] = [source.source_path for source in input_sources]
    run_input_paths.extend(
        path
        for path in (
            polygon_path,
            drone_manifest_path,
            Path(translation_coefficients) if translation_coefficients is not None else None,
            Path(landsat_product) if landsat_product is not None else None,
            Path(comparison_neon_product) if comparison_neon_product is not None else None,
        )
        if path is not None and path.is_file()
    )
    from spectralbridge.drone_campaign_inputs import campaign_input_identity, brightness_record
    campaign_run_configuration = {}
    if brightness_calibration is not None:
        campaign_run_configuration['brightness_calibration'] = brightness_record(brightness_calibration)
    if camera_geometry is not None or processing_mask is not None:
        campaign_run_configuration['campaign_inputs'] = campaign_input_identity(camera_geometry, processing_mask)
    run_id, run_payload = _drone_stage_signature(
        "drone_pipeline",
        inputs=run_input_paths,
        configuration={
            **campaign_run_configuration,
            "apply_topo": bool(apply_topo),
            "apply_brdf": bool(apply_brdf),
            **({"brdf_validation_policy": BRDF_VALIDATION_POLICY} if apply_brdf else {}),
            "use_ndvi_brdf_bins": bool(use_ndvi_brdf_bins),
            "extraction_mode": actual_extraction_mode,
            "merge_extractions": bool(merge_extractions),
            "translation_requested": bool(apply_translation),
            "translation_brightness_system_pair": translation_brightness_system_pair,
            "translation_weighting": translation_weighting,
            "translation_strict": bool(translation_strict),
            "translation_target_sensors": list(translation_target_sensors) if translation_target_sensors is not None else None,
            "translation_naming_style": translation_naming_style,
            "translation_output_scale_factor": float(translation_output_scale_factor),
            "landsat_qa": bool(landsat_qa),
            "landsat_search_days": int(landsat_search_days),
            "require_solar_geometry": bool(require_solar_geometry),
        },
    )
    results["qa_summary"].update(
        {
            "schema_version": 2,
            "run_id": run_id,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "spectralbridge_version": __version__,
            "source_fingerprints": run_payload["inputs"],
            "configuration": run_payload["configuration"],
        }
    )
    input_path_exists = input_h5_dir.exists()
    input_path_type = (
        "file"
        if input_h5_dir.is_file()
        else "directory"
        if input_h5_dir.is_dir()
        else "missing"
    )
    results["qa_summary"]["discovered_total"] = len(input_sources)
    results["qa_summary"]["attempted_total"] = len(input_sources)
    results["qa_summary"]["run_root"] = str(output_dir)
    results["qa_summary"]["polygon_path"] = (
        str(polygon_path) if polygon_path is not None else None
    )
    results["qa_summary"]["input_source_path"] = str(input_h5_dir)
    results["qa_summary"]["input_source_path_resolved"] = str(
        input_h5_dir.expanduser().resolve(strict=False)
    )
    results["qa_summary"]["input_source_path_exists"] = bool(input_path_exists)
    results["qa_summary"]["input_source_path_type"] = input_path_type
    results["qa_summary"]["supported_input_extensions"] = list(
        _DRONE_SUPPORTED_INPUT_EXTENSIONS
    )
    if not input_sources:
        results["qa_summary"]["input_discovery_status"] = (
            "no_supported_drone_inputs_found"
        )
        results["qa_summary"]["skip_reason"] = (
            "No supported drone inputs were found under input_h5_dir. "
            "Expected local .h5, .tif, or .tiff files; ancillary-only TIFFs such "
            "as slope/aspect/sensor geometry are not treated as flight inputs."
        )
        results["qa_summary"]["execution_status"] = "failed"
        results["qa_summary"]["scientific_qa_status"] = "not_evaluated"
        _drone_emit(
            "[drone] No supported drone inputs discovered under "
            f"{input_h5_dir!s} (exists={input_path_exists}, "
            f"type={input_path_type}). Expected extensions: "
            f"{', '.join(_DRONE_SUPPORTED_INPUT_EXTENSIONS)}."
        )
        qa_path = _write_json(
            output_dir / "drone_qa_summary.json", results["qa_summary"]
        )
        results["qa_summary_path"] = str(qa_path)
        results["status"] = "incomplete"
        if raise_on_incomplete:
            raise DronePipelineIncompleteError(
                "No supported drone inputs were discovered.", results
            )
        return results

    total_flights = len(input_sources)
    _drone_emit(
        "[drone] Starting batch: "
        f"{total_flights} discovered | {total_flights} to process | "
        f"polygon={polygon_path if polygon_path is not None else 'None'} | "
        f"run_root={output_dir}"
    )
    batch_bar = (
        tqdm(
            total=total_flights,
            desc="[drone] flights",
            unit="flight",
            dynamic_ncols=True,
            leave=True,
            file=sys.stderr,
        )
        if tqdm is not None
        else None
    )
    completed_flight_times: list[float] = []
    status_counts = {
        _DRONE_STATUS_SUCCESS_EXTRACTED: 0,
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP: 0,
        _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS: 0,
        _DRONE_STATUS_BLOCKED_SCIENTIFIC: 0,
        _DRONE_STATUS_FAILED_OTHER: 0,
    }

    for index, source in enumerate(input_sources, start=1):
        source_path = source.source_path
        flight_stem = source.flight_stem
        path_map = build_drone_output_paths(output_dir, flight_stem=flight_stem)
        prepared_h5_path = path_map["working_h5"]
        envi_stem = path_map["envi_stem"]
        corrected_stem = path_map["corrected_stem"]
        full_output_path = path_map["full_parquet"]
        polygon_output_path = path_map["polygon_parquet"]
        polygon_index_path = path_map["polygon_index"]
        overlay_debug_path = path_map["overlay_debug_png"]
        package_dir = _drone_package_dir(source_path)
        manifest_datetime = lookup_flight_datetime(flight_stem, drone_manifest)
        acquisition_datetime = _resolve_acquisition_datetime_timezone(
            manifest_datetime,
            naive_timezone=effective_manifest_timezone,
        )
        acquisition_datetime_used = (
            acquisition_datetime.astimezone(timezone.utc).isoformat()
            if acquisition_datetime is not None
            else None
        )
        flight_started = time.monotonic()
        if batch_bar is not None:
            batch_bar.set_postfix_str(
                f"{index}/{total_flights} {flight_stem} | preparing {source.source_type}"
            )
        _drone_emit(
            f"[drone] [{index}/{total_flights}] {flight_stem} | source={package_dir} "
            f"| type={source.source_type} | stage=preparing working H5"
        )
        file_audit: dict[str, Any] = {
            "platform": "drone",
            "flight_stem": flight_stem,
            "flight_dir": str(path_map["flight_dir"]),
            "source_package": package_dir.name,
            "source_package_path": str(package_dir),
            "input_source_type": source.source_type,
            "input_source_filename": source_path.name,
            "input_source_path": str(source_path),
            "drone_manifest_path": (
                str(drone_manifest_path) if drone_manifest_path is not None else None
            ),
            "manifest_flight_datetime": acquisition_datetime_used,
            "acquisition_timezone": effective_manifest_timezone,
            "acquisition_datetime_source": (
                "drone_manifest" if manifest_datetime is not None else None
            ),
            "input_h5_filename": source_path.name if source.source_type == "h5" else None,
            "input_h5_path": str(source_path) if source.source_type == "h5" else None,
            "base_name": flight_stem,
            "flags": {
                "topo_requested": bool(apply_topo),
                "brdf_requested": bool(apply_brdf),
                "ndvi_brdf_bins_enabled": bool(use_ndvi_brdf_bins),
                "topo_ready": False,
                "brdf_ready": False,
                "correction_failed": False,
                "brightness_requested": bool(apply_brightness_adjustment or brightness_calibration is not None or translation_brightness_system_pair is not None),
                "brightness_applied": False,
                "cloud_applied": False,
                "translation_requested": bool(apply_translation),
                "translation_applied": False,
            },
            "working_h5_filename": prepared_h5_path.name,
            "working_h5_path": str(prepared_h5_path),
            "working_raster": str(envi_stem.with_suffix(".img").name),
            "working_raster_path": str(envi_stem.with_suffix(".img")),
            "corrected_raster": str(corrected_stem.with_suffix(".img").name),
            "corrected_raster_path": str(corrected_stem.with_suffix(".img")),
            "polygon_filename": (
                polygon_output_path.name if polygon_path is not None else None
            ),
            "polygon_path": str(polygon_output_path) if polygon_path is not None else None,
            "polygon_csv_filename": None,
            "polygon_csv_path": None,
            "polygon_csv_error": None,
            "polygon_index_filename": polygon_index_path.name if polygon_path is not None else None,
            "polygon_index_path": str(polygon_index_path) if polygon_path is not None else None,
            "overlay_debug_filename": (
                overlay_debug_path.name if polygon_path is not None else None
            ),
            "overlay_debug_path": str(overlay_debug_path) if polygon_path is not None else None,
            "qa_plot_filename": path_map["qa_png"].name,
            "qa_json_filename": path_map["qa_json"].name,
            "qa_plot_path": str(path_map["qa_png"]),
            "qa_json_path": str(path_map["qa_json"]),
            "merged_filename": None,
            "merged_csv_filename": None,
            "merged_csv_path": None,
            "merged_csv_error": None,
            "correction_failure_reason": None,
            "correction_status_source": "live_run",
            "polygon_extraction_attempted": False,
            "polygon_extraction_ran": False,
            "polygon_extraction_skipped_reason": None,
            "full_extraction_filename": (
                full_output_path.name if actual_extraction_mode == "full" else None
            ),
            "full_extraction_path": (
                str(full_output_path) if actual_extraction_mode == "full" else None
            ),
            "full_extraction_csv_filename": None,
            "full_extraction_csv_path": None,
            "full_extraction_csv_error": None,
            "extraction_mode": actual_extraction_mode,
            "translation_products": [],
            "matched_source_products": [],
            "translated_library_paths": [],
            "translation_qa_paths": [],
            "publication_figure_paths": [],
            "status": None,
        }
        translation_runs: list[tuple[Any, dict[str, Any]]] = []
        try:
            _write_drone_flightline_identity(
                path_map["identity_manifest"],
                flight_stem=flight_stem,
                acquisition_datetime=acquisition_datetime,
                source_path=source_path,
                source_type=source.source_type,
            )
            prepared_h5_path, nodata_patched = _prepare_drone_source_working_h5(
                source_path,
                source_type=source.source_type,
                working_path=prepared_h5_path,
                overwrite=overwrite,
                radiometry=radiometry,
                **({"brightness_calibration": brightness_calibration} if brightness_calibration is not None else {}),
                **({"camera_geometry": camera_geometry} if camera_geometry is not None else {}),
                **({"processing_mask": processing_mask} if processing_mask is not None else {}),
                tiff_wavelengths_nm=tiff_wavelengths_nm,
                tiff_fwhm_nm=tiff_fwhm_nm,
                tiff_solar_zenith_deg=tiff_solar_zenith_deg,
                tiff_solar_azimuth_deg=tiff_solar_azimuth_deg,
                tiff_sensor_zenith_deg=tiff_sensor_zenith_deg,
                tiff_sensor_azimuth_deg=tiff_sensor_azimuth_deg,
                acquisition_datetime=acquisition_datetime,
                acquisition_timezone=effective_manifest_timezone,
                acquisition_datetime_source=(
                    "drone_manifest" if manifest_datetime is not None else None
                ),
                repair_solar_geometry=(
                    source.source_type == "h5"
                    and bool(require_solar_geometry)
                    and (bool(apply_topo) or bool(apply_brdf))
                ),
                require_solar_geometry=bool(require_solar_geometry)
                and (bool(apply_topo) or bool(apply_brdf)),
            )
            file_audit["prepared_h5_filename"] = prepared_h5_path.name
            file_audit["prepared_h5_path"] = str(prepared_h5_path)
            file_audit["nodata_patch_applied"] = bool(nodata_patched)
            solar_geometry_summary = summarize_drone_h5_solar_geometry(prepared_h5_path)
            file_audit.update(solar_geometry_summary)
            solar_validation = solar_geometry_summary.get(
                "solar_geometry_validation"
            )
            if isinstance(solar_validation, dict):
                file_audit["solar_geometry_validation"] = solar_validation
            try:
                file_audit["solar_geometry_consistency"] = diagnose_drone_h5_solar_geometry(
                    prepared_h5_path,
                    acquisition_datetime=acquisition_datetime,
                    naive_timezone=effective_manifest_timezone,
                    solar_summary=solar_geometry_summary,
                )
            except Exception as exc:
                # This read-only diagnostic must not change correction inputs or
                # invalidate a resumable scientific stage.
                file_audit["solar_geometry_consistency"] = {
                    "solar_geometry_consistency_status": "NOT_EVALUATED",
                    "solar_geometry_consistency_reason": f"Diagnostic unavailable: {exc}",
                }
            consistency = file_audit["solar_geometry_consistency"]
            if consistency["solar_geometry_consistency_status"] in {"WARN", "FAIL"}:
                file_audit.setdefault("qa_warnings", []).append(
                    "Supplied solar geometry differs from independently calculated "
                    f"scene-center geometry ({consistency['solar_geometry_consistency_status']}); "
                    "review timezone and source provenance before interpreting corrections."
                )
            if (
                bool(require_solar_geometry)
                and (bool(apply_topo) or bool(apply_brdf))
                and source.source_type == "h5"
                and (
                    not isinstance(solar_validation, dict)
                    or not solar_validation.get("correction_eligible", False)
                )
            ):
                blocking_reason = (
                    solar_validation.get("blocking_reason_code")
                    if isinstance(solar_validation, dict)
                    else "solar_geometry_not_validated"
                )
                raise DroneCorrectionUnavailableError(
                    "Drone correction blocked during scientific preflight because "
                    "embedded solar geometry could not be validated or safely repaired "
                    f"({blocking_reason}).",
                    {"solar_geometry_validation": solar_validation or {}},
                )

            cube = NeonCube(h5_path=prepared_h5_path)
            from spectralbridge.drone_campaign_inputs import bind_campaign_cube
            campaign_audit = bind_campaign_cube(cube) if (camera_geometry is not None or processing_mask is not None) else None
            if campaign_audit is not None:
                file_audit["campaign_inputs"] = campaign_audit
                file_audit["flags"]["camera_geometry_applied"] = camera_geometry is not None
                file_audit["flags"]["processing_mask_applied"] = processing_mask is not None
                if campaign_audit["actual_mosaic_contributors"] == "UNKNOWN" and camera_geometry is not None:
                    file_audit.setdefault("qa_warnings", []).append("Camera positions use a declared assignment scenario; actual mosaic contributors are unknown.")
            if brightness_calibration is not None:
                file_audit["brightness_calibration_applied"] = True
                file_audit["flags"]["brightness_applied"] = True
            meta = (_validate_drone_cube_metadata(cube, prepared_h5_path)
                    if campaign_audit is not None or brightness_calibration is not None
                    else validate_drone_h5_metadata(prepared_h5_path))
            file_audit["translation_naming_style"] = translation_naming_style
            file_audit["radiometry"] = cube.radiometry.record()
            band_map = resolve_band_map(meta["wavelengths"], DRONE_TARGET_BANDS)
            file_audit["resolved_band_map"] = band_map
            file_audit["metadata"] = {
                "lines": meta["lines"],
                "samples": meta["samples"],
                "bands": meta["bands"],
                "wavelength_units": meta["wavelength_units"],
                "nodata": meta["nodata"],
            }

            if batch_bar is not None:
                batch_bar.set_postfix_str(
                    f"{index}/{total_flights} {flight_stem} | converting to ENVI"
                )
            envi_img, envi_hdr = export_h5_to_envi(
                prepared_h5_path,
                output_stem=envi_stem,
                brightness_offset=0.0,
                overwrite=overwrite,
                cube=cube,
            )
            config = build_drone_config(
                h5_path=prepared_h5_path,
                envi_img=envi_img,
                envi_hdr=envi_hdr,
                corrected_img=corrected_stem.with_suffix(".img"),
                corrected_hdr=corrected_stem.with_suffix(".hdr"),
                wavelengths=meta["wavelengths"],
                fwhm=meta["fwhm"],
                band_map=band_map,
                apply_topo=apply_topo,
                apply_brdf=apply_brdf,
                use_ndvi_brdf_bins=use_ndvi_brdf_bins,
            )
            if batch_bar is not None:
                batch_bar.set_postfix_str(
                    f"{index}/{total_flights} {flight_stem} | correcting"
                )
            corrected_img, corrected_hdr, correction_audit = apply_drone_corrections(
                cube=cube,
                envi_img=envi_img,
                envi_hdr=envi_hdr,
                corrected_stem=corrected_stem,
                apply_topo=bool(config["apply_topo"]),
                apply_brdf=bool(config["apply_brdf"]),
                use_ndvi_brdf_bins=bool(config["use_ndvi_brdf_bins"]),
                overwrite=overwrite,
            )
            file_audit["flags"].update(
                {
                    "topo_ready": bool(correction_audit.get("topo_ready", False)),
                    "brdf_ready": bool(correction_audit.get("brdf_ready", False)),
                    "topo_applied": bool(correction_audit.get("topo_applied", False)),
                    "brdf_applied": bool(correction_audit.get("brdf_applied", False)),
                    "reused_existing_corrected": bool(
                        correction_audit.get("reused_existing_corrected", False)
                    ),
                    "topo_fallback_due_to_nodata": bool(
                        correction_audit.get("topo_fallback_due_to_nodata", False)
                    ),
                    "brdf_fallback_due_to_nodata": bool(
                        correction_audit.get("brdf_fallback_due_to_nodata", False)
                    ),
                    "brightness_applied": brightness_calibration is not None,
                    "cloud_applied": False,
                }
            )
            file_audit["brdf_model_path"] = correction_audit.get("brdf_model_path")
            file_audit["brdf_status"] = correction_audit.get("brdf_status", "UNSUPPORTED")
            file_audit["correction_status_source"] = str(
                correction_audit.get("correction_status_source", "live_run")
            )
            missing_corrections = [
                name
                for name, requested in (("topo", apply_topo), ("brdf", apply_brdf))
                if requested and not correction_audit.get(f"{name}_applied", False)
            ]
            if missing_corrections:
                raise DroneCorrectionUnavailableError(
                    "Requested drone correction(s) did not apply: "
                    + ", ".join(missing_corrections),
                    correction_audit,
                )
            if correction_audit.get("reused_existing_corrected", False):
                _drone_emit(
                    f"[drone] [{index}/{total_flights}] {flight_stem} "
                    "reusing previously corrected output.",
                    status=None,
                )
            elif not correction_audit.get("topo_applied", False) and not correction_audit.get(
                "brdf_applied", False
            ):
                _drone_emit(
                    f"[drone] [{index}/{total_flights}] {flight_stem} "
                    "no correction was applied; reusing raw reflectance because the "
                    "required ancillary geometry was unavailable.",
                    status=None,
                )
            file_audit["corrected_raster"] = corrected_img.name
            file_audit["corrected_raster_path"] = str(corrected_img)

            # Extraction helpers historically reused a readable file without
            # tracking its raster geometry. Refresh only this flight's dependent
            # products when their spatial backing changes; commit after success.
            spatial_record = path_map["flight_dir"] / "spatial_dependencies.stage.json"
            spatial_signature, spatial_payload = _drone_stage_signature(
                "spatial_dependencies", inputs=[corrected_img, corrected_hdr, *([polygon_path] if polygon_path else [])],
                configuration={"algorithm_version": 1},
            )
            dependent_overwrite = overwrite or not _drone_stage_matches(spatial_record, spatial_signature)
            file_audit["spatial_dependencies_refreshed"] = bool(dependent_overwrite)

            if apply_translation:
                if batch_bar is not None:
                    batch_bar.set_postfix_str(
                        f"{index}/{total_flights} {flight_stem} | translating"
                    )
                plans = load_drone_translation_plans(
                    Path(translation_coefficients),
                    weighting=str(translation_weighting),
                    source_wavelengths_nm=meta["wavelengths"],
                    strict=translation_strict,
                    **({"target_sensors": translation_target_sensors} if translation_target_sensors is not None else {}),
                )
                file_audit["expected_translation_sensors"] = [
                    plan.target_sensor for plan in plans
                ]
                matched_source_runs: dict[str, dict[str, Any]] = {}
                for plan in plans:
                    if plan.source_sensor not in matched_source_runs:
                        matched_source = ensure_matched_source_product(
                            corrected_img,
                            corrected_hdr,
                            output_stem=matched_source_output_stem(
                                path_map["flight_dir"],
                                flight_stem,
                                plan.source_sensor,
                            ),
                            plan=plan,
                            overwrite=dependent_overwrite,
                        )
                        matched_source_runs[plan.source_sensor] = matched_source
                        results["matched_source_outputs"].append(
                            matched_source["output_img"]
                        )
                        file_audit["matched_source_products"].append(
                            matched_source
                        )
                    translated_stem = translated_output_stem(
                        path_map["flight_dir"], flight_stem, plan.target_sensor,
                        **({"naming_style": translation_naming_style} if translation_naming_style != "legacy" else {})
                    )
                    translation_result = apply_drone_translation(
                        corrected_img,
                        corrected_hdr,
                        output_stem=translated_stem,
                        plan=plan,
                        **({"brightness_system_pair": translation_brightness_system_pair} if translation_brightness_system_pair is not None else {}),
                        overwrite=dependent_overwrite,
                        **({"output_scale_factor": translation_output_scale_factor} if translation_output_scale_factor != 1.0 else {}),
                        **({"translation_metadata": {"campaign_inputs": campaign_audit}} if campaign_audit is not None else {}),
                    )
                    if translation_result.get("brightness_adjustment") is not None:
                        file_audit["flags"]["brightness_applied"] = True
                    translation_runs.append((plan, translation_result))
                    results["translation_outputs"].append(
                        translation_result["output_img"]
                    )
                    file_audit["translation_products"].append(translation_result)
                file_audit["flags"]["translation_applied"] = bool(translation_runs)

            if actual_extraction_mode == "full":
                if batch_bar is not None:
                    batch_bar.set_postfix_str(
                        f"{index}/{total_flights} {flight_stem} | full extraction"
                    )
                from spectralbridge.parquet_export import ensure_parquet_from_envi

                file_audit["full_extraction_attempted"] = True
                if dependent_overwrite and full_output_path.exists():
                    from spectralbridge.parquet_export import build_parquet_from_envi

                    build_parquet_from_envi(corrected_img, corrected_hdr, full_output_path,
                                            chunk_size=parquet_chunk_size)
                full_parquet = ensure_parquet_from_envi(
                    corrected_img,
                    corrected_hdr,
                    full_output_path,
                    chunk_size=parquet_chunk_size,
                )
                full_csv, full_csv_error = _try_export_csv_copy_from_parquet(
                    full_parquet,
                    overwrite=dependent_overwrite,
                    context_label=f"{flight_stem} full parquet",
                )
                results["outputs"].append(str(full_parquet))
                file_audit["full_extraction_ran"] = True
                file_audit["full_extraction_filename"] = full_parquet.name
                file_audit["full_extraction_path"] = str(full_parquet)
                file_audit["full_extraction_csv_filename"] = (
                    full_csv.name if full_csv is not None else None
                )
                file_audit["full_extraction_csv_path"] = (
                    str(full_csv) if full_csv is not None else None
                )
                file_audit["full_extraction_csv_error"] = full_csv_error
                for plan, translation_result in translation_runs:
                    translated_img = Path(translation_result["output_img"])
                    translated_hdr = Path(translation_result["output_hdr"])
                    translated_parquet = translated_img.with_suffix(".parquet")
                    if translation_result["status"] == "created" or overwrite:
                        translated_parquet.unlink(missing_ok=True)
                    translated_parquet = ensure_parquet_from_envi(
                        translated_img,
                        translated_hdr,
                        translated_parquet,
                        chunk_size=parquet_chunk_size,
                    )
                    translated_parquet = enrich_translated_spectral_library(
                        translated_parquet,
                        plan=plan,
                        translation_result=translation_result,
                        source_package_path=str(package_dir),
                        working_h5_path=str(prepared_h5_path),
                        corrected_micasense_path=str(corrected_img),
                        acquisition_datetime=acquisition_datetime_used,
                        overwrite=dependent_overwrite,
                    )
                    results["translated_libraries"].append(str(translated_parquet))
                    file_audit["translated_library_paths"].append(
                        str(translated_parquet)
                    )
                file_audit["status"] = _DRONE_STATUS_SUCCESS_EXTRACTED
            elif actual_extraction_mode == "polygon":
                if batch_bar is not None:
                    batch_bar.set_postfix_str(
                        f"{index}/{total_flights} {flight_stem} | polygon extraction"
                    )
                spatial_diagnostics = collect_drone_spatial_diagnostics(
                    raster_img=corrected_img,
                    polygons_path=polygon_path,
                )
                file_audit["spatial_diagnostics"] = spatial_diagnostics
                _drone_emit(
                    f"[drone] [{index}/{total_flights}] {flight_stem} "
                    f"raster_crs={spatial_diagnostics.get('raster_crs')} "
                    f"polygon_crs={spatial_diagnostics.get('polygon_crs')} "
                    f"reprojected={spatial_diagnostics.get('polygon_reprojected')} "
                    f"overlap_after_reproject={spatial_diagnostics.get('bounds_overlap_after_reproject')} "
                    f"intersecting_polygons={spatial_diagnostics.get('intersecting_polygon_count')}"
                )
                try:
                    save_drone_overlay_debug_plot(
                        polygons_path=polygon_path,
                        raster_bounds=spatial_diagnostics["raster_bounds"],
                        raster_crs=spatial_diagnostics["raster_crs"],
                        output_path=overlay_debug_path,
                    )
                except Exception as plot_exc:
                    LOGGER.warning(
                        "[drone] Overlay debug plot failed for %s: %s",
                        source_path,
                        plot_exc,
                    )
                    file_audit["overlay_debug_error"] = str(plot_exc)
                file_audit["polygon_extraction_attempted"] = True
                try:
                    index_path = _build_polygon_pixel_index_for_raster(
                        raster_img=corrected_img,
                        raster_hdr=corrected_hdr,
                        polygons_path=polygon_path,
                        output_path=polygon_index_path,
                        flight_id=flight_stem,
                        overwrite=dependent_overwrite,
                    )
                    polygon_parquet = extract_polygon_parquet_from_envi(
                        corrected_img,
                        corrected_hdr,
                        index_path,
                        polygon_output_path,
                        overwrite=dependent_overwrite,
                    )
                    polygon_parquet = _enrich_drone_polygon_parquet_with_index(
                        polygon_parquet,
                        index_path,
                        overwrite=dependent_overwrite,
                    )
                    polygon_csv, polygon_csv_error = _try_export_csv_copy_from_parquet(
                        polygon_parquet,
                        overwrite=dependent_overwrite,
                        context_label=f"{flight_stem} polygon parquet",
                    )
                    results["outputs"].append(str(polygon_parquet))
                    file_audit["polygon_extraction_ran"] = True
                    file_audit["polygon_filename"] = polygon_parquet.name
                    file_audit["polygon_path"] = str(polygon_parquet)
                    file_audit["polygon_csv_filename"] = (
                        polygon_csv.name if polygon_csv is not None else None
                    )
                    file_audit["polygon_csv_path"] = (
                        str(polygon_csv) if polygon_csv is not None else None
                    )
                    file_audit["polygon_csv_error"] = polygon_csv_error
                    file_audit["polygon_index_filename"] = index_path.name
                    file_audit["polygon_index_path"] = str(index_path)
                    for plan, translation_result in translation_runs:
                        translated_img = Path(translation_result["output_img"])
                        translated_hdr = Path(translation_result["output_hdr"])
                        translated_parquet = translated_img.with_name(
                            translated_img.stem + "__polygons.parquet"
                        )
                        translated_parquet = extract_polygon_parquet_from_envi(
                            translated_img,
                            translated_hdr,
                            index_path,
                            translated_parquet,
                            chunk_size=parquet_chunk_size,
                            overwrite=(
                                dependent_overwrite
                                or translation_result["status"] == "created"
                            ),
                        )
                        translated_parquet = enrich_translated_spectral_library(
                            translated_parquet,
                            plan=plan,
                            translation_result=translation_result,
                            source_package_path=str(package_dir),
                            working_h5_path=str(prepared_h5_path),
                            corrected_micasense_path=str(corrected_img),
                            acquisition_datetime=acquisition_datetime_used,
                            overwrite=dependent_overwrite,
                        )
                        results["translated_libraries"].append(
                            str(translated_parquet)
                        )
                        file_audit["translated_library_paths"].append(
                            str(translated_parquet)
                        )
                    file_audit["status"] = _DRONE_STATUS_SUCCESS_EXTRACTED
                except Exception as polygon_exc:
                    _, polygon_reason = _classify_drone_exception(polygon_exc)
                    if any(marker in polygon_reason for marker in _DRONE_NO_OVERLAP_REASONS):
                        file_audit["status"] = _DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP
                        file_audit["polygon_extraction_skipped_reason"] = polygon_reason
                        file_audit["polygon_filename"] = None
                        file_audit["polygon_path"] = None
                        file_audit["polygon_csv_filename"] = None
                        file_audit["polygon_csv_path"] = None
                        file_audit["polygon_csv_error"] = None
                        LOGGER.warning(
                            "[drone] No polygon overlap for %s: raster_crs=%s polygon_crs=%s overlap_after_reproject=%s intersecting_polygons=%s reason=%s",
                            source_path,
                            spatial_diagnostics.get("raster_crs"),
                            spatial_diagnostics.get("polygon_crs"),
                            spatial_diagnostics.get("bounds_overlap_after_reproject"),
                            spatial_diagnostics.get("intersecting_polygon_count"),
                            polygon_reason,
                        )
                    else:
                        raise polygon_exc
            else:
                file_audit["polygon_filename"] = None
                file_audit["polygon_path"] = None
                file_audit["polygon_csv_filename"] = None
                file_audit["polygon_csv_path"] = None
                file_audit["polygon_csv_error"] = None
                file_audit["polygon_extraction_skipped_reason"] = "no polygons provided"
                file_audit["status"] = _DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS

            if translation_runs:
                from spectralbridge.drone_qa import (
                    render_common_support_comparison,
                    render_drone_translation_publication,
                    render_drone_translation_qa,
                )

                for plan, translation_result in translation_runs:
                    translation_qa_png = Path(
                        str(translation_result["output_img"])
                    ).with_name(
                        Path(str(translation_result["output_img"])).stem
                        + "__translation_qa.png"
                    )
                    try:
                        _, translation_qa_json, translation_qa_payload = render_drone_translation_qa(
                            corrected_img=corrected_img,
                            translated_img=translation_result["output_img"],
                            plan=plan,
                            translation_result=translation_result,
                            output_png=translation_qa_png,
                        )
                        file_audit["translation_qa_paths"].extend(
                            [str(translation_qa_png), str(translation_qa_json)]
                        )
                        publication = render_drone_translation_publication(
                            translation_qa_payload,
                            output_stem=(
                                path_map["flight_dir"]
                                / "qa_publication"
                                / (
                                    Path(str(translation_result["output_img"])).stem
                                    + "__translation_quality"
                                )
                            ),
                        )
                        file_audit["publication_figure_paths"].extend(
                            [publication["png"], publication["pdf"]]
                        )
                    except Exception as translation_qa_exc:
                        LOGGER.exception(
                            "[drone] Translation QA rendering failed for %s",
                            flight_stem,
                        )
                        file_audit.setdefault("qa_warnings", []).append(
                            f"translation QA unavailable: {translation_qa_exc}"
                        )

                if landsat_qa:
                    file_audit["landsat_comparison"] = {
                        "status": "unavailable",
                        "reason": None,
                    }
                    try:
                        from spectralbridge.landsat_validation import (
                            acquire_landsat_observation,
                            compare_landsat_common_support,
                            load_supplied_landsat_observation,
                            raster_acquisition_datetime,
                            raster_bounds_wgs84,
                        )

                        target_sensors = [
                            plan.target_sensor for plan, _ in translation_runs
                        ]
                        if landsat_product is not None:
                            observation = load_supplied_landsat_observation(
                                landsat_product,
                                target_sensors=target_sensors,
                            )
                        elif acquisition_datetime_used is None:
                            observation = None
                            file_audit["landsat_comparison"]["reason"] = (
                                "drone acquisition datetime unavailable for scene search"
                            )
                        else:
                            observation = acquire_landsat_observation(
                                bounds_wgs84=raster_bounds_wgs84(corrected_img),
                                acquisition_datetime=acquisition_datetime_used,
                                search_days=landsat_search_days,
                                target_sensors=target_sensors,
                                output_dir=output_dir / "landsat_cache",
                            )
                        if observation is None:
                            file_audit["landsat_comparison"]["reason"] = (
                                file_audit["landsat_comparison"].get("reason")
                                or "no acceptable overlapping Landsat scene was found"
                            )
                        else:
                            matching = [
                                (plan, result)
                                for plan, result in translation_runs
                                if plan.target_sensor == observation.target_sensor
                            ]
                            if len(matching) != 1:
                                raise ValueError(
                                    "Actual Landsat sensor does not resolve to exactly one "
                                    "translated drone product"
                                )
                            plan, translation_result = matching[0]
                            comparison = compare_landsat_common_support(
                                translated_img=translation_result["output_img"],
                                plan=plan,
                                observation=observation,
                                output_dir=path_map["flight_dir"] / "qa_common_support",
                                neon_product=comparison_neon_product,
                                drone_acquisition_datetime=acquisition_datetime_used,
                                neon_acquisition_datetime=(
                                    raster_acquisition_datetime(
                                        comparison_neon_product
                                    )
                                    if comparison_neon_product is not None
                                    else None
                                ),
                            )
                            comparison_png = path_map["flight_dir"] / (
                                f"{flight_stem}__landsat_common_support_qa.png"
                            )
                            comparison_png, comparison_json = (
                                render_common_support_comparison(
                                    comparison, output_png=comparison_png
                                )
                            )
                            file_audit["landsat_comparison"] = {
                                **comparison,
                                "status": "ok",
                                "qa_png": str(comparison_png),
                                "qa_json": str(comparison_json),
                                "qa_pdf": str(comparison_png.with_suffix(".pdf")),
                            }
                            file_audit["publication_figure_paths"].extend(
                                [str(comparison_png), str(comparison_png.with_suffix(".pdf"))]
                            )
                    except Exception as landsat_exc:
                        LOGGER.warning(
                            "[drone] Optional Landsat comparison unavailable for %s: %s",
                            flight_stem,
                            landsat_exc,
                        )
                        file_audit["landsat_comparison"] = {
                            "status": "unavailable",
                            "reason": str(landsat_exc),
                        }

            _write_drone_stage_record(spatial_record, signature=spatial_signature,
                                      payload=spatial_payload, outputs=[])
            results["processed"].append(str(source_path))
            if file_audit["status"] is None:
                file_audit["status"] = _DRONE_STATUS_SUCCESS_EXTRACTED
            file_audit["execution_status"] = "completed"
            file_audit["scientific_qa_status"] = _scientific_qa_status(file_audit)
            elapsed = time.monotonic() - flight_started
            file_audit["elapsed_seconds"] = round(elapsed, 3)
            completed_flight_times.append(elapsed)
            status_counts[str(file_audit["status"])] += 1
            eta = _format_eta(completed_flight_times, total_flights - index)
            eta_suffix = f" | eta={eta}" if eta else ""
            _drone_emit(
                f"[drone] [{index}/{total_flights}] {flight_stem} -> "
                f"{file_audit['status']} ({_format_elapsed(elapsed)}){eta_suffix}",
                status=str(file_audit["status"]),
            )
        except Exception as exc:
            status, reason = _classify_drone_exception(exc)
            elapsed = time.monotonic() - flight_started
            if isinstance(exc, DroneCorrectionUnavailableError):
                correction_audit = exc.audit
                file_audit["radiometry"] = correction_audit.get("radiometry", {})
                file_audit["brdf_status"] = correction_audit.get("brdf_status", "UNSUPPORTED")
                file_audit["flags"].update(
                    {
                        "topo_ready": bool(correction_audit.get("topo_ready", False)),
                        "brdf_ready": bool(correction_audit.get("brdf_ready", False)),
                        "topo_applied": bool(correction_audit.get("topo_applied", False)),
                        "brdf_applied": bool(correction_audit.get("brdf_applied", False)),
                        "reused_existing_corrected": bool(
                            correction_audit.get("reused_existing_corrected", False)
                        ),
                        "topo_fallback_due_to_nodata": bool(
                            correction_audit.get("topo_fallback_due_to_nodata", False)
                        ),
                        "brdf_fallback_due_to_nodata": bool(
                            correction_audit.get("brdf_fallback_due_to_nodata", False)
                        ),
                        "correction_failed": True,
                    }
                )
                file_audit["correction_status_source"] = str(
                    correction_audit.get("correction_status_source", "live_run")
                )
                file_audit["correction_failure_reason"] = reason
            file_audit["status"] = status
            file_audit["error"] = reason
            if status == _DRONE_STATUS_BLOCKED_SCIENTIFIC:
                file_audit["execution_status"] = "completed"
                file_audit["scientific_qa_status"] = "blocked"
            else:
                file_audit["execution_status"] = "failed"
                file_audit["scientific_qa_status"] = "not_evaluated"
            file_audit["elapsed_seconds"] = round(elapsed, 3)
            status_counts[status] += 1
            LOGGER.exception("[drone] FAILED for %s", source_path)
            failure_record = {"input": str(source_path), "error": reason}
            if status == _DRONE_STATUS_BLOCKED_SCIENTIFIC:
                results["blocked"].append(failure_record)
            else:
                results["failed"].append(failure_record)
            eta = _format_eta(completed_flight_times, total_flights - index)
            eta_suffix = f" | eta={eta}" if eta else ""
            suffix = f": {reason}" if reason else ""
            _drone_emit(
                f"[drone] [{index}/{total_flights}] {flight_stem} -> "
                f"{status}{suffix} ({_format_elapsed(elapsed)}){eta_suffix}",
                status=status,
            )
        finally:
            if batch_bar is not None:
                batch_bar.update(1)
                batch_bar.set_postfix_str(
                    f"{index}/{total_flights} {flight_stem} | finished"
                )
        _write_drone_audit_json(file_audit)
        results["qa_summary"]["files"].append(file_audit)

    if batch_bar is not None:
        batch_bar.close()

    merge_refresh = overwrite or any(f.get("spatial_dependencies_refreshed", False) for f in results["qa_summary"]["files"])
    if merge_extractions and results["outputs"]:
        merged_path = _merge_drone_polygon_outputs(
            results["outputs"],
            output_dir / "drone_merged.parquet",
            overwrite=merge_refresh,
        )
        merged_csv_path, merged_csv_error = _try_export_csv_copy_from_parquet(
            merged_path,
            overwrite=merge_refresh,
            context_label="drone merged parquet",
        )
        results["merged"] = str(merged_path)
        results["merged_csv"] = str(merged_csv_path) if merged_csv_path is not None else None
        if merged_csv_error is not None:
            results["qa_summary"]["merged_csv_error"] = merged_csv_error
        for file_audit in results["qa_summary"]["files"]:
            file_audit["merged_filename"] = merged_path.name
            file_audit["merged_csv_filename"] = (
                merged_csv_path.name if merged_csv_path is not None else None
            )
            file_audit["merged_csv_path"] = (
                str(merged_csv_path) if merged_csv_path is not None else None
            )
            file_audit["merged_csv_error"] = merged_csv_error
    else:
        results["merged"] = None
        results["merged_csv"] = None

    if merge_extractions and results["translated_libraries"]:
        translated_merged = _merge_drone_polygon_outputs(
            results["translated_libraries"],
            output_dir / "drone_landsat_like_merged.parquet",
            overwrite=merge_refresh,
        )
        results["translated_merged"] = str(translated_merged)
        results["qa_summary"]["translated_merged_path"] = str(translated_merged)
    else:
        results["translated_merged"] = None

    try:
        from spectralbridge.qa_plots import render_drone_panel

        for file_audit in results["qa_summary"]["files"]:
            if not _has_drone_qa_inputs(file_audit):
                continue
            raw_img = Path(str(file_audit["working_raster_path"]))
            corrected_img = Path(str(file_audit["corrected_raster_path"]))
            qa_png = Path(str(file_audit["qa_plot_path"]))
            _, qa_payload = render_drone_panel(
                raw_path=raw_img,
                corrected_path=corrected_img,
                output_png=qa_png,
                band_map=file_audit.get("resolved_band_map"),
                polygon_path=polygon_path,
                merged_path=Path(results["merged"]) if results["merged"] else None,
                qa_summary=file_audit,
                save_json=True,
            )
            file_audit["qa_plot_filename"] = qa_png.name
            file_audit["qa_json_filename"] = qa_png.with_suffix(".json").name
            file_audit["qa_plot_path"] = str(qa_png)
            file_audit["qa_json_path"] = str(qa_png.with_suffix(".json"))
            file_audit["qa_preview"] = {
                "nodata": qa_payload.get("nodata", {}),
                "polygon": qa_payload.get("polygon", {}),
                "merged_preview": qa_payload.get("merged_preview", {}),
            }
    except Exception as exc:
        LOGGER.exception("[drone] QA rendering failed")
        results["qa_summary"]["qa_render_error"] = str(exc)

    total_wall_time = time.monotonic() - run_started
    avg_success_time = (
        round(sum(completed_flight_times) / len(completed_flight_times), 3)
        if completed_flight_times
        else None
    )
    results["qa_summary"]["total_wall_time_seconds"] = round(total_wall_time, 3)
    results["qa_summary"]["average_successful_flight_seconds"] = avg_success_time
    results["qa_summary"]["merged_path"] = results["merged"]
    results["qa_summary"]["translated_merged_path"] = results[
        "translated_merged"
    ]
    status_counts = _reconcile_drone_completion(
        results,
        output_dir=output_dir,
        extraction_mode=actual_extraction_mode,
        apply_topo=apply_topo,
        apply_brdf=apply_brdf,
        apply_translation=apply_translation,
        report_valid=None,
        allow_no_polygon_overlap=allow_no_polygon_overlap,
    )
    qa_path = _write_json(output_dir / "drone_qa_summary.json", results["qa_summary"])
    results["qa_summary_path"] = str(qa_path)
    try:
        from spectralbridge.utils.qa_summary import build_drone_qa_summary

        report_pdf = build_drone_qa_summary(output_dir)
        results["qa_summary"]["qa_summary_pdf"] = str(report_pdf)
        results["qa_summary"]["qa_summary_pdf_filename"] = report_pdf.name
        results["qa_summary"]["qa_summary_figure"] = str(
            output_dir / "qa" / "summary" / "drone_qa_summary.png"
        )
        results["qa_summary"]["qa_report_stage"] = "complete"
        results["qa_summary_pdf"] = str(report_pdf)
        _write_json(qa_path, results["qa_summary"])
        _drone_emit("[drone] report: complete")
    except Exception as exc:
        LOGGER.exception("[drone] Final QA report rendering failed")
        results["qa_summary"]["qa_report_error"] = str(exc)
        _write_json(qa_path, results["qa_summary"])

    report_path = Path(results["qa_summary_pdf"]) if results.get("qa_summary_pdf") else None
    report_valid = bool(
        report_path is not None
        and report_path.is_file()
        and report_path.stat().st_size > 0
    )
    status_counts = _reconcile_drone_completion(
        results,
        output_dir=output_dir,
        extraction_mode=actual_extraction_mode,
        apply_topo=apply_topo,
        apply_brdf=apply_brdf,
        apply_translation=apply_translation,
        report_valid=report_valid,
        allow_no_polygon_overlap=allow_no_polygon_overlap,
    )
    _write_json(qa_path, results["qa_summary"])
    _drone_emit(
        "[drone] Complete: "
        f"{total_flights} total | "
        f"{results['qa_summary']['success_count']} success_total | "
        f"{status_counts[_DRONE_STATUS_SUCCESS_EXTRACTED]} success_extracted | "
        f"{status_counts[_DRONE_STATUS_SUCCESS_QA_ONLY_NO_OVERLAP]} success_qa_only_no_polygon_overlap | "
        f"{status_counts[_DRONE_STATUS_SUCCESS_QA_ONLY_NO_POLYGONS]} success_qa_only_no_polygons | "
        f"{status_counts[_DRONE_STATUS_BLOCKED_SCIENTIFIC]} blocked_scientific | "
        f"{status_counts[_DRONE_STATUS_FAILED_OTHER]} failed_other | "
        f"{_format_elapsed(total_wall_time)} total | "
        f"run_root={output_dir} | qa_summary={qa_path} | "
        f"merged={results['merged'] if results['merged'] else 'None'}"
    )
    if results["status"] == "incomplete" and raise_on_incomplete:
        raise DronePipelineIncompleteError(
            "Drone run incomplete: "
            f"{len(results['failed'])} failed and {len(results['blocked'])} scientifically blocked "
            f"of {total_flights} flight(s); "
            f"see {qa_path}",
            results,
        )
    return results


__all__ = [
    "DRONE_TARGET_BANDS",
    "DronePipelineIncompleteError",
    "required_drone_outputs",
    "build_drone_output_paths",
    "build_drone_config",
    "clean_name",
    "collect_drone_spatial_diagnostics",
    "convert_drone_tiff_to_h5",
    "derive_drone_flight_stem",
    "export_h5_to_envi",
    "load_drone_manifest",
    "lookup_flight_datetime",
    "resolve_band_map",
    "run_drone_pipeline",
    "save_drone_overlay_debug_plot",
    "summarize_drone_h5_solar_geometry",
    "diagnose_drone_h5_solar_geometry",
    "validate_drone_h5_metadata",
]
