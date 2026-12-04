"""Production contracts for the independent bulk population pipeline."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import rasterio
from rasterio.transform import from_origin

from spectralbridge import build_harmonized_dataset, run_bulk_pipeline
from spectralbridge.bulk.catalog import (
    build_bulk_catalog,
    canonical_identity_from_product,
    discover_bulk_sources,
)
from spectralbridge.bulk.flightline_outputs import (
    ProductValidationError,
    discover_completed_flightlines,
    find_canonical_flightline_directories,
)
from spectralbridge.bulk.registry import (
    DEFAULT_PRODUCT_REGISTRY,
    AnalysisProfile,
    ProductDescriptor,
    ProductRegistry,
    TranslationPair,
)
from spectralbridge.bulk.streaming import BivariateStatistics
from spectralbridge.cli.bulk_cli import _build_parser
from spectralbridge.sensor_pairs import (
    sensor_band_identity,
    wavelength_matched_band_pairs,
)


MS_OLI = "MicaSense_to-match_OLI_and_OLI-2_band_1"
LS8 = "Landsat_8_OLI_band_1"
LS8_ERROR = "Landsat_8_OLI_band_1_error"
R10C_1 = "NEON_D10_R10C_DP1_L001-1_20210915_directional_reflectance"
R10C_2 = "NEON_D10_R10C_DP1_L002-1_20210915_directional_reflectance"
NIWO_1 = "NEON_D13_NIWO_DP1_L001-1_20230815_directional_reflectance"
JORN_1 = "NEON_D14_JORN_DP1_L001-1_20220701_directional_reflectance"
YELL_1 = "NEON_D12_YELL_DP1_L099-1_20230715_directional_reflectance"


GENERIC_PAIR = TranslationPair(
    key="sensor_a_to_sensor_b",
    source_sensor="Sensor_A",
    target_sensor="Sensor_B",
    matching_group="visible_match",
    band_pairs=((1, 1),),
    expected_source_bands=1,
    expected_target_bands=1,
)
UNRELATED_PAIR = TranslationPair(
    key="sensor_c_to_sensor_d",
    source_sensor="Sensor_C",
    target_sensor="Sensor_D",
    matching_group="unrelated_match",
    band_pairs=((1, 1),),
)
GENERIC_REGISTRY = ProductRegistry(
    products=(
        ProductDescriptor(
            key="sensor_a_product",
            product_role="target_sensor",
            sensor_name="Sensor_A",
            matching_group="visible_match",
            filename_patterns=(r"^sensor_a(?:_copy)?\.img$",),
            processing_stage="sensor_translation",
            expected_band_count=1,
        ),
        ProductDescriptor(
            key="sensor_b_product",
            product_role="target_sensor",
            sensor_name="Sensor_B",
            matching_group="visible_match",
            filename_patterns=(r"^sensor_b\.img$",),
            processing_stage="sensor_translation",
            expected_band_count=1,
        ),
        ProductDescriptor(
            key="sensor_c_product",
            product_role="target_sensor",
            sensor_name="Sensor_C",
            matching_group="unrelated_match",
            filename_patterns=(r"^sensor_c\.img$",),
            processing_stage="sensor_translation",
            expected_band_count=1,
        ),
        ProductDescriptor(
            key="sensor_d_product",
            product_role="target_sensor",
            sensor_name="Sensor_D",
            matching_group="unrelated_match",
            filename_patterns=(r"^sensor_d\.img$",),
            processing_stage="sensor_translation",
            expected_band_count=1,
        ),
    ),
    translation_pairs=(GENERIC_PAIR, UNRELATED_PAIR),
)


def test_bulk_runtime_dependencies_and_cli_are_packaged() -> None:
    project = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    runtime_dependencies = project.split("[project.optional-dependencies]", 1)[0]

    for dependency in ('"pyarrow"', '"rasterio"', '"duckdb>=1.0.0"'):
        assert dependency in runtime_dependencies
    assert (
        'spectralbridge-bulk = "spectralbridge.cli.bulk_cli:main"' in project
    )
    assert (
        'spectralbridge-drone-production = '
        '"spectralbridge.cli.drone_production_cli:main"' in project
    )


def test_default_registry_classifies_realistic_micasense_filenames() -> None:
    stem = "NEON_D13_NIWO_DP1_L019-1_20230815_directional_reflectance"
    cases = {
        f"{stem}_micasense_to_match_tm_etm+_envi.img": (
            "micasense_matched_tm_etm",
            "MicaSense_to-match_TM_and_ETM+",
            4,
        ),
        f"{stem}_micasense_to_match_oli_oli2_envi.img": (
            "micasense_matched_oli",
            "MicaSense_to-match_OLI_and_OLI-2",
            5,
        ),
    }

    for filename, expected in cases.items():
        descriptor = DEFAULT_PRODUCT_REGISTRY.recognize(filename)
        assert descriptor is not None
        assert (
            descriptor.key,
            descriptor.sensor_name,
            descriptor.expected_band_count,
        ) == expected


def _merged(directory: Path, flightline_id: str, *, polygon: bool = False) -> Path:
    suffix = (
        "_polygons_merged_pixel_extraction.parquet"
        if polygon
        else "_merged_pixel_extraction.parquet"
    )
    return directory / f"{flightline_id}{suffix}"


def _write_parquet(
    path: Path,
    x: list[float],
    y: list[float],
    *,
    extra: dict[str, list[object]] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns: dict[str, list[object]] = {
        "pixel_id": [f"p{index}" for index in range(len(x))],
        MS_OLI: x,
        LS8: y,
        LS8_ERROR: [0] * len(x),
    }
    columns.update(extra or {})
    pq.write_table(pa.table(columns).replace_schema_metadata({b"spectralbridge.reflectance_units":b"physical_reflectance_v1"}), path)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(64 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_envi(path: Path, values: np.ndarray, *, nodata: float = -9999.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    array = np.asarray(values, dtype="float32")
    if array.ndim == 2:
        array = array[np.newaxis, :, :]
    with rasterio.open(
        path,
        "w",
        driver="ENVI",
        width=array.shape[2],
        height=array.shape[1],
        count=array.shape[0],
        dtype="float32",
        crs="EPSG:32613",
        transform=from_origin(500000, 4420000, 1, 1),
        nodata=nodata,
    ) as dataset:
        dataset.write(array)
    with path.with_suffix(".hdr").open("a") as header:
        header.write("\nradiometry status = VALID\nphysical reflectance multiplier = 1\nphysical reflectance offset = 0\nradiometry provenance = Synthetic bulk fixture\nbrdf status = NOT_REQUESTED\n")
    return path


def _write_realistic_drone_table(
    path: Path,
    *,
    rows: int = 4,
    translated_sensor: str | None = None,
) -> Path:
    """Write the coordinate, spectrum, and provenance shape emitted by drone export."""

    path.parent.mkdir(parents=True, exist_ok=True)
    columns: dict[str, pa.Array] = {
        "row": pa.array(range(rows), type=pa.int32()),
        "col": pa.array(range(rows), type=pa.int32()),
        "pixel_id": pa.array(range(rows), type=pa.int64()),
        "source_image": pa.array([path.stem + ".img"] * rows),
        "epsg": pa.array([32613] * rows, type=pa.int64()),
        "crs": pa.array([None] * rows, type=pa.string()),
        "x": pa.array(np.arange(rows, dtype=np.float64)),
        "y": pa.array(np.arange(rows, dtype=np.float64)),
        "lon": pa.array(np.linspace(-105.0, -104.9, rows)),
        "lat": pa.array(np.linspace(40.0, 40.1, rows)),
        "fwhm_nm": pa.array([None] * rows, type=pa.string()),
    }
    if translated_sensor is not None:
        band_schema = {
            "Landsat_5_TM": ("tmtm", (485, 575, 660, 838)),
            "Landsat_7_ETM+": ("etm+etm+", (482, 565, 660, 838)),
            "Landsat_8_OLI": ("olioli", (443, 482, 561, 655, 865)),
            "Landsat_9_OLI-2": ("olioli", (443, 482, 561, 654, 865)),
        }
        prefix, wavelengths = band_schema[translated_sensor]
        for index, wavelength in enumerate(wavelengths, start=1):
            columns[f"{prefix}_b{index:03d}_wl{wavelength:04d}nm"] = pa.array(
                np.linspace(0.1 * index, 0.1 * index + 0.3, rows),
                type=pa.float32(),
            )
        source_sensor = (
            "MicaSense_to-match_OLI_and_OLI-2"
            if "OLI" in translated_sensor
            else "MicaSense_to-match_TM_and_ETM+"
        )
        columns.update(
            {
                "drone_platform": pa.array(["drone"] * rows),
                "translated_product_semantics": pa.array(
                    ["landsat_like_translated"] * rows
                ),
                "translation_target_sensor": pa.array(
                    [translated_sensor] * rows
                ),
                "translation_source_sensor": pa.array([source_sensor] * rows),
                "translation_pair": pa.array(
                    [f"{source_sensor}__to__{translated_sensor}"] * rows
                ),
                "translation_coefficient_sha256": pa.array(["abc123"] * rows),
                "translation_evidence_boundary": pa.array(
                    ["derived application-verification fixture"] * rows
                ),
                "translation_equation": pa.array(["target = slope*x + intercept"] * rows),
                "translation_analysis_run_id": pa.array(["fixture-run"] * rows),
                "translation_weighting": pa.array(["pixel_pooled"] * rows),
                "translation_coefficient_path": pa.array(["coefficients.json"] * rows),
                "translation_coefficient_set_version": pa.array(["fixture"] * rows),
                "translation_coefficient_statuses_json": pa.array(["{}"] * rows),
                "translation_source_band_names_json": pa.array(["[]"] * rows),
                "translation_target_band_names_json": pa.array(["[]"] * rows),
                "translation_band_mapping_json": pa.array(["[]"] * rows),
                "source_package_path": pa.array(["source-package"] * rows),
                "working_h5_path": pa.array(["working.h5"] * rows),
                "corrected_micasense_path": pa.array(["corrected.img"] * rows),
                "translated_product_path": pa.array([path.stem + ".img"] * rows),
                "acquisition_datetime": pa.array(["2023-07-11T12:00:00"] * rows),
            }
        )
    else:
        for index, wavelength in enumerate(
            (444, 475, 531, 560, 650, 668, 705, 717, 740, 862), start=1
        ):
            columns[f"raw_b{index:03d}_wl{wavelength:04d}nm"] = pa.array(
                np.linspace(0.1 * index, 0.1 * index + 0.3, rows),
                type=pa.float32(),
            )
    pq.write_table(pa.table(columns).replace_schema_metadata({b"spectralbridge.reflectance_units":b"physical_reflectance_v1"}), path)
    return path


def _completed_flightline(
    root: Path,
    outer: str,
    flightline_id: str,
    *,
    micasense: np.ndarray | None = None,
    landsat: np.ndarray | None = None,
    qa: bool = True,
) -> Path:
    directory = root / outer / flightline_id
    values = np.asarray(
        micasense
        if micasense is not None
        else [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
        dtype="float32",
    )
    target = np.asarray(
        landsat if landsat is not None else values * 2.0 + 0.1,
        dtype="float32",
    )
    micasense_cube = np.stack(
        [
            np.where(values == -9999.0, -9999.0, values + 0.01 * index)
            for index in range(5)
        ]
    )
    landsat_cube = np.stack(
        [
            np.where(target == -9999.0, -9999.0, target + 0.02 * index)
            for index in range(7)
        ]
    )
    _write_envi(
        directory / f"{flightline_id}_brdfandtopo_corrected_envi.img",
        values,
    )
    _write_envi(directory / f"{flightline_id}_envi.img", values)
    _write_envi(
        directory / f"{flightline_id}_micasense_to_match_oli_oli2_envi.img",
        micasense_cube,
    )
    _write_envi(
        directory / f"{flightline_id}_landsat_oli_envi.img",
        landsat_cube,
    )
    if qa:
        qa_path = directory / "qa" / "stages" / "04_spectral_convolution" / "stage_qa.json"
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(json.dumps({"status": "PASS"}), encoding="utf-8")
    return directory


def _generic_flightline(
    root: Path,
    relative: str,
    flightline_id: str,
    *,
    sensor_a: bool = True,
    sensor_b: bool = True,
    qa: bool = False,
) -> Path:
    directory = root / relative
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": flightline_id,
                "site": "SITE_GENERIC",
                "acquisition_date": "2024-06-15",
            }
        ),
        encoding="utf-8",
    )
    values = np.asarray([[0.1, 0.2], [0.3, 0.4]], dtype="float32")
    if sensor_a:
        _write_envi(directory / "sensor_a.img", values)
    if sensor_b:
        _write_envi(directory / "sensor_b.img", values * 3.0 + 0.2)
    if qa:
        qa_path = directory / "qa" / "stage_qa.json"
        qa_path.parent.mkdir(parents=True, exist_ok=True)
        qa_path.write_text(json.dumps({"status": "PASS"}), encoding="utf-8")
    return directory


def _target_only_default_flightline(
    root: Path,
    outer: str,
    flightline_id: str,
) -> Path:
    """Write the six target families used by the production staging contract."""

    directory = root / outer / flightline_id
    base = np.asarray([[0.1, 0.2], [0.3, 0.4]], dtype="float32")
    micasense_tm = np.stack([base + index * 0.01 for index in range(4)])
    micasense_oli = np.stack([base + index * 0.01 for index in range(5)])
    landsat_tm = np.stack(
        [
            *(micasense_tm[index] * 2.0 + 0.1 for index in range(4)),
            base + 0.5,
            base + 0.6,
        ]
    )
    landsat_oli = np.stack(
        [
            *(micasense_oli[index] * 2.0 + 0.1 for index in range(5)),
            base + 0.5,
            base + 0.6,
        ]
    )
    products = {
        "landsat_tm": landsat_tm,
        "landsat_etm+": landsat_tm,
        "landsat_oli": landsat_oli,
        "landsat_oli2": landsat_oli,
        "micasense_to_match_tm_etm+": micasense_tm,
        "micasense_to_match_oli_oli2": micasense_oli,
    }
    for suffix, values in products.items():
        _write_envi(directory / f"{flightline_id}_{suffix}_envi.img", values)
    return directory


def _run(input_root: Path, output: Path, **kwargs: object) -> dict[str, object]:
    return run_bulk_pipeline(
        input_root,
        output,
        threads=1,
        memory_limit="1GB",
        **kwargs,
    )


def test_identity_comes_from_product_not_outer_folder(tmp_path: Path) -> None:
    product = _merged(
        tmp_path / "machine-77" / "collision-safe-copy-name",
        R10C_1,
    )
    _write_parquet(product, [0.1, 0.2], [0.3, 0.5])

    identity = canonical_identity_from_product(product)
    sources, flightlines = build_bulk_catalog(tmp_path)

    assert identity == {
        "canonical_flightline_id": R10C_1,
        "identity_source": "canonical_product_filename",
        "site": "R10C",
        "acquisition_date": "2021-09-15",
    }
    assert sources[0].relative_path.startswith("machine-77/")
    assert flightlines[0].canonical_flightline_id == R10C_1
    assert flightlines[0].site == "R10C"


def test_generic_merged_product_can_use_parent_identity_manifest(
    tmp_path: Path,
) -> None:
    directory = tmp_path / "arbitrary" / "scientific_unit"
    directory.mkdir(parents=True)
    (directory / "spectralbridge_flightline.json").write_text(
        json.dumps({"flightline_id": "flight-generic"}),
        encoding="utf-8",
    )
    product = directory / "analysis_merged_pixel_extraction.parquet"
    _write_parquet(product, [0.1, 0.2], [0.3, 0.5])

    identity = canonical_identity_from_product(product)
    _, flightlines = build_bulk_catalog(tmp_path)

    assert identity["canonical_flightline_id"] == "flight-generic"
    assert identity["identity_source"] == "spectralbridge_flightline_manifest"
    assert flightlines[0].status == "accepted"


def test_sister_runs_stay_independent_and_true_duplicates_are_excluded(
    tmp_path: Path,
) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "machine_a" / "sister_one", R10C_1), [1, 2], [3, 5])
    _write_parquet(_merged(root / "machine_a" / "sister_two", R10C_2), [1, 2], [3, 5])
    _write_parquet(_merged(root / "machine_b" / "copy_one", NIWO_1), [1, 2], [3, 5])
    _write_parquet(_merged(root / "machine_c" / "copy_two", NIWO_1), [1, 2], [3, 5])

    sources, flightlines = build_bulk_catalog(root)
    by_id: dict[str, list[object]] = {}
    for record in flightlines:
        by_id.setdefault(record.canonical_flightline_id or "", []).append(record)

    assert [item.status for item in by_id[R10C_1]] == ["accepted"]
    assert [item.status for item in by_id[R10C_2]] == ["accepted"]
    assert {item.status for item in by_id[NIWO_1]} == {"duplicate_excluded"}
    assert all(item.duplicate_candidate_count == 2 for item in by_id[NIWO_1])
    assert sum(source.status == "accepted" for source in sources) == 2
    assert sum(source.status == "duplicate_excluded" for source in sources) == 2


def test_virtual_union_is_default_and_preserves_provenance_and_sources(
    tmp_path: Path,
) -> None:
    root = tmp_path / "staging"
    one = _merged(root / "arbitrary_001", R10C_1)
    two = _merged(root / "arbitrary_002", NIWO_1)
    _write_parquet(one, [0.1, 0.2], [0.3, 0.5])
    _write_parquet(
        two,
        [0.3, 0.4],
        [0.7, 0.9],
        extra={"source_specific_column": [1, 2]},
    )
    hashes = {one: _sha256(one), two: _sha256(two)}

    result = _run(root, tmp_path / "bulk")

    assert result["status"] == "created"
    assert result["input_mode"] == "merged_parquet"
    assert result["accepted_flightline_count"] == 2
    assert result["row_count"] == 4
    assert result["materialized_observations"] is None
    assert not (tmp_path / "bulk" / "database" / "bulk_observations.parquet").exists()
    assert {path: _sha256(path) for path in hashes} == hashes
    with duckdb.connect(str(result["database"]), read_only=True) as con:
        assert con.execute("SELECT COUNT(*) FROM bulk_observations").fetchone()[0] == 4
        assert (
            con.execute(
                "SELECT COUNT(source_specific_column) FROM bulk_observations"
            ).fetchone()[0]
            == 2
        )
        assert {
            row[0]
            for row in con.execute(
                "SELECT DISTINCT bulk_flightline_id FROM bulk_observations"
            ).fetchall()
        } == {R10C_1, NIWO_1}
        sql = con.execute(
            "SELECT sql FROM duckdb_views() WHERE view_name = 'bulk_observations_virtual'"
        ).fetchone()[0]
        assert "read_parquet" in sql


def test_polygon_is_cataloged_but_excluded_unless_requested(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    full = _merged(root / "run", R10C_1)
    polygon = _merged(root / "run", R10C_1, polygon=True)
    _write_parquet(full, [0.1, 0.2], [0.3, 0.5])
    _write_parquet(polygon, [0.4], [0.9])

    default = _run(root, tmp_path / "default")
    both = _run(root, tmp_path / "both", input_kind="both")

    assert len(discover_bulk_sources(root)) == 2
    assert default["row_count"] == 2
    assert both["row_count"] == 3
    with duckdb.connect(str(default["database"]), read_only=True) as con:
        assert con.execute(
            "SELECT DISTINCT bulk_source_kind FROM bulk_observations"
        ).fetchall() == [("full",)]


def test_optional_materialization_and_restart_invalidation(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    source = _merged(root / "run", R10C_1)
    _write_parquet(source, [0.1, 0.2], [0.3, 0.5])
    output = tmp_path / "bulk"

    first = _run(root, output, materialize_observations=True)
    observation = Path(str(first["materialized_observations"]))
    first_manifest = json.loads(Path(str(first["manifest"])).read_text())
    first_mtime = observation.stat().st_mtime_ns
    reused = _run(root, output, materialize_observations=True)
    assert reused["status"] == "reused"
    assert observation.stat().st_mtime_ns == first_mtime

    _write_parquet(source, [0.1, 0.2, 0.3], [0.3, 0.5, 0.7])
    rebuilt = _run(root, output, materialize_observations=True)
    second_manifest = json.loads(Path(str(rebuilt["manifest"])).read_text())
    assert rebuilt["status"] == "created"
    assert rebuilt["row_count"] == 3
    assert (
        first_manifest["input_signature_sha256"]
        != second_manifest["input_signature_sha256"]
    )


def test_harmonized_dataset_builder_is_explicit_materialization_boundary(
    tmp_path: Path,
) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "run", R10C_1), [0.1, 0.2], [0.3, 0.5])

    result = build_harmonized_dataset(
        root,
        tmp_path / "harmonized",
        threads=1,
        memory_limit="1GB",
    )

    assert Path(result["materialized_observations"]).is_file()
    assert result["preflight"]["materialized_pixel_dataset"] is True


def test_incomplete_run_reuses_completed_analysis_modules(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "r10c", R10C_1), [0.1, 0.2], [0.3, 0.5])
    _write_parquet(_merged(root / "niwo", NIWO_1), [0.1, 0.2], [0.3, 0.5])
    output = tmp_path / "bulk"

    first = _run(root, output)
    translation = output / "analyses" / "sensor_translation" / "pixel_pooled.parquet"
    loso = output / "analyses" / "leave_one_site_out" / "leave_one_site_out.parquet"
    mtimes = (translation.stat().st_mtime_ns, loso.stat().st_mtime_ns)
    manifest_path = Path(str(first["manifest"]))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["status"] = "building"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    resumed = _run(root, output)

    assert resumed["status"] == "created"
    assert (translation.stat().st_mtime_ns, loso.stat().st_mtime_ns) == mtimes
    assert json.loads(manifest_path.read_text(encoding="utf-8"))["status"] == "complete"


def test_census_reports_duplicates_rejections_and_configuration_state(
    tmp_path: Path,
) -> None:
    root = tmp_path / "staging"
    accepted = _merged(root / "accepted", R10C_1)
    _write_parquet(accepted, [0.1, 0.2], [0.3, 0.5])
    qa = accepted.parent / "qa" / "stages" / "04_spectral_convolution" / "stage_qa.json"
    qa.parent.mkdir(parents=True)
    qa.write_text(
        json.dumps(
            {
                "parameters": {
                    "brightness_coefficient_source": "landsat_to_micasense.json",
                    "brdf_apply_mode": "scene",
                }
            }
        ),
        encoding="utf-8",
    )
    for directory in ("duplicate_a", "duplicate_b"):
        _write_parquet(_merged(root / directory, NIWO_1), [0.1, 0.2], [0.3, 0.5])
    corrupt = _merged(root / "corrupt", JORN_1)
    corrupt.parent.mkdir(parents=True)
    corrupt.write_text("not parquet", encoding="utf-8")

    result = _run(root, tmp_path / "bulk", preflight_only=True)
    census = json.loads(
        (
            tmp_path
            / "bulk"
            / "analyses"
            / "dataset_census"
            / "dataset_census.json"
        ).read_text()
    )
    flightlines = pq.read_table(str(result["flightlines"])).to_pylist()
    accepted_record = next(
        row for row in flightlines if row["canonical_flightline_id"] == R10C_1
    )

    assert census["observation_scan_performed"] is False
    assert census["accepted_canonical_flightlines"] == 1
    assert census["duplicate_candidates"] == 2
    assert census["rejected_flightline_records"] == 3
    assert census["accepted_observation_rows"] == 2
    assert "brightness_coefficient_source" in accepted_record["brightness_state_json"]
    assert "brdf_apply_mode" in accepted_record["correction_state_json"]


def test_translation_levels_balancing_and_loso_are_correct(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    _write_parquet(
        _merged(root / "r10c_large", R10C_1),
        [1, 2, 3, 4],
        [3, 5, 7, 9],
    )
    _write_parquet(
        _merged(root / "r10c_small", R10C_2),
        [1, 4],
        [5, 17],
    )
    _write_parquet(
        _merged(root / "niwo", NIWO_1),
        [1, 2, 3],
        [3, 5, 7],
    )
    result = _run(root, tmp_path / "bulk")

    with duckdb.connect(str(result["database"]), read_only=True) as con:
        pooled = con.execute(
            "SELECT slope, sample_count, flightline_count, site_count "
            "FROM translation_pixel_pooled"
        ).fetchone()
        per_flight = con.execute(
            "SELECT flightline_id, slope FROM translation_per_flightline "
            "ORDER BY flightline_id"
        ).fetchall()
        per_site = con.execute(
            "SELECT site, slope FROM translation_per_site ORDER BY site"
        ).fetchall()
        balanced = con.execute(
            "SELECT slope, replicate_count FROM translation_flightline_balanced"
        ).fetchone()
        loso = con.execute(
            "SELECT held_out_site, status, training_slope, held_out_sample_count, "
            "held_out_flightline_count FROM translation_leave_one_site_out "
            "ORDER BY held_out_site"
        ).fetchall()

    assert pooled[1:] == (9, 3, 2)
    assert dict(per_flight)[R10C_1] == pytest.approx(2.0)
    assert dict(per_flight)[R10C_2] == pytest.approx(4.0)
    assert {site for site, _ in per_site} == {"NIWO", "R10C"}
    assert balanced[1] == 3
    assert balanced[0] != pytest.approx(pooled[0])
    assert len(loso) == 2
    assert all(row[1] == "ok" for row in loso)
    assert {row[4] for row in loso} == {1, 2}


def test_translation_and_loso_exact_relationship_across_sites(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    for directory, flightline in (
        ("r10c", R10C_1),
        ("niwo", NIWO_1),
        ("jorn", JORN_1),
    ):
        _write_parquet(
            _merged(root / directory, flightline),
            [0.1, 0.2, 0.4],
            [0.3, 0.5, 0.9],
        )

    result = _run(root, tmp_path / "bulk")
    with duckdb.connect(str(result["database"]), read_only=True) as con:
        for table in (
            "translation_pixel_pooled",
            "translation_per_flightline",
            "translation_per_site",
            "translation_flightline_balanced",
            "translation_site_balanced",
        ):
            rows = con.execute(
                f"SELECT status, slope, intercept, rmse FROM {table}"
            ).fetchall()
            assert rows
            assert all(row[0] == "ok" for row in rows)
            assert all(row[1] == pytest.approx(2.0) for row in rows)
            assert all(row[2] == pytest.approx(0.1) for row in rows)
            assert all(row[3] == pytest.approx(0.0, abs=1e-12) for row in rows)
        loso = con.execute(
            "SELECT status, training_slope, training_intercept, held_out_rmse, "
            "held_out_mae, held_out_bias FROM translation_leave_one_site_out"
        ).fetchall()
    assert len(loso) == 3
    assert all(row[0] == "ok" for row in loso)
    assert all(row[1] == pytest.approx(2.0) for row in loso)
    assert all(row[2] == pytest.approx(0.1) for row in loso)
    assert all(row[3] == pytest.approx(0.0, abs=1e-12) for row in loso)
    assert all(row[4] == pytest.approx(0.0, abs=1e-12) for row in loso)
    assert all(row[5] == pytest.approx(0.0, abs=1e-12) for row in loso)


def test_loso_reports_insufficient_sites_without_crashing(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "only", R10C_1), [1, 2], [3, 5])

    result = _run(root, tmp_path / "bulk")
    with duckdb.connect(str(result["database"]), read_only=True) as con:
        row = con.execute(
            "SELECT status, training_site_count FROM translation_leave_one_site_out"
        ).fetchone()
    assert row == ("insufficient_sites", 0)


def test_constant_predictor_is_reported_as_insufficient_data(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "only", R10C_1), [0.2, 0.2], [0.3, 0.5])

    result = _run(root, tmp_path / "bulk")
    with duckdb.connect(str(result["database"]), read_only=True) as con:
        status, slope = con.execute(
            "SELECT status, slope FROM translation_pixel_pooled"
        ).fetchone()
    assert status == "insufficient_data"
    assert slope is None


def test_rejected_source_does_not_block_valid_population(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "valid", R10C_1), [1, 2], [3, 5])
    corrupt = _merged(root / "corrupt", NIWO_1)
    corrupt.parent.mkdir(parents=True)
    corrupt.write_text("broken", encoding="utf-8")

    result = _run(root, tmp_path / "bulk")

    assert result["accepted_flightline_count"] == 1
    assert result["rejected_source_count"] == 1
    rejected = pq.read_table(str(result["rejected_sources"])).to_pylist()
    assert rejected[0]["canonical_flightline_id"] == NIWO_1
    assert "Parquet" in rejected[0]["rejection_reason"]


def test_output_must_be_fresh_and_outside_read_only_source(tmp_path: Path) -> None:
    root = tmp_path / "staging"
    _write_parquet(_merged(root / "valid", R10C_1), [1, 2], [3, 5])
    occupied = tmp_path / "occupied"
    occupied.mkdir()
    (occupied / "unrelated.txt").write_text("keep", encoding="utf-8")

    with pytest.raises(ValueError, match="outside"):
        _run(root, root / "bulk")
    with pytest.raises(FileExistsError, match="fresh"):
        _run(root, occupied)
    assert (occupied / "unrelated.txt").read_text(encoding="utf-8") == "keep"


def test_cli_requires_clean_output_and_defaults_to_virtual_full_data() -> None:
    parser = _build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["processed_data"])
    args = parser.parse_args(
        ["processed_data", "--output-dir", "bulk_output"]
    )
    assert args.input_mode == "auto"
    assert args.input_kind == "full"
    assert args.materialize_observations is False
    assert args.preflight_only is False
    assert args.allow_no_translation is False
    assert args.analysis == "translation"
    assert args.sensors is None
    assert args.translation_pairs is None
    assert args.on_invalid == "exclude"
    assert args.diagnostic_sample_size == 0
    assert args.diagnostic_seed == 0
    assert args.spectral_library is None
    assert args.make_summary_plots is False
    assert args.make_full_spectral_reports is False
    assert args.species_sort == "count_desc"
    assert args.spectral_panels_per_page == 4
    assert args.spectral_trace_batch_size == 2_000
    assert args.spectral_max_traces_per_group is None
    assert args.spectral_y_scale == "global_robust"
    assert args.spectral_plot_y_quantiles == (0.005, 0.995)
    assert args.spectral_plot_minimum_reflectance is None
    assert args.spectral_nodata_value is None
    assert args.spectral_nodata_tolerance == 0.01
    assert args.spectral_max_extreme_spectra_per_species == 100

    selected = parser.parse_args(
        [
            "processed_data",
            "--output-dir",
            "bulk_output",
            "--sensor",
            "Sensor_A",
            "--sensor",
            "Sensor_B",
            "--translation-pair",
            "sensor_a_to_sensor_b",
            "--on-invalid",
            "error",
            "--spectral-library",
            "library.parquet",
            "--make-full-spectral-reports",
            "--spectral-stage",
            "corr",
            "--species-sort",
            "alphabetical",
            "--spectral-y-scale",
            "per_group_robust",
            "--spectral-plot-y-quantiles",
            "0.01",
            "0.99",
            "--spectral-plot-minimum-reflectance",
            "-0.1",
            "--spectral-nodata-value",
            "-32768",
            "--spectral-max-extreme-spectra-per-species",
            "25",
        ]
    )
    assert selected.sensors == ["Sensor_A", "Sensor_B"]
    assert selected.translation_pairs == ["sensor_a_to_sensor_b"]
    assert selected.on_invalid == "error"
    assert selected.spectral_library == Path("library.parquet")
    assert selected.make_full_spectral_reports is True
    assert selected.spectral_stage == "corr"
    assert selected.species_sort == "alphabetical"
    assert selected.spectral_y_scale == "per_group_robust"
    assert selected.spectral_plot_y_quantiles == [0.01, 0.99]
    assert selected.spectral_plot_minimum_reflectance == -0.1
    assert selected.spectral_nodata_value == [-32768.0]
    assert selected.spectral_max_extreme_spectra_per_species == 25


def test_completed_archive_discovery_ignores_outer_batch_names(tmp_path: Path) -> None:
    root = tmp_path / "Aug_2026_Processed_Flightlines"
    niwo = _completed_flightline(root, "NIWO_a01", NIWO_1)
    _completed_flightline(root, "NIWO_a02", R10C_1)
    _completed_flightline(root, "worker_73", YELL_1)
    qa_path = next((niwo / "qa").rglob("stage_qa.json"))
    qa_path.write_text(
        json.dumps({"status": "WARN", "metrics": {"no_data_fraction": 0.125}}),
        encoding="utf-8",
    )

    directories = find_canonical_flightline_directories(root)
    sources, flightlines = discover_completed_flightlines(root)

    assert len(directories) == 3
    assert {item.canonical_flightline_id for item in flightlines} == {
        NIWO_1,
        R10C_1,
        YELL_1,
    }
    assert {item.site for item in flightlines} == {"NIWO", "R10C", "YELL"}
    assert all(item.identity_source == "canonical_neon_directory" for item in flightlines)
    assert all(item.translation_eligible for item in flightlines)
    assert all(item.status == "accepted" for item in flightlines)
    niwo_record = next(item for item in flightlines if item.site == "NIWO")
    assert niwo_record.qa_status == "warn"
    assert "no_data_fraction" in niwo_record.stage_qa_status_json
    assert {item.product_role for item in sources} == {
        "raw_hyperspectral",
        "corrected_hyperspectral",
        "target_sensor",
    }


def test_target_only_six_family_archive_completes_all_default_pairs(
    tmp_path: Path,
) -> None:
    root = tmp_path / "minimal_targets"
    directory = _target_only_default_flightline(
        root,
        "arbitrary_storage_folder",
        R10C_1,
    )

    sources, flightlines = discover_completed_flightlines(root)
    record = flightlines[0]
    source_by_sensor = {source.sensor_name: source for source in sources}
    eligibility = json.loads(record.analysis_eligibility_json)
    expected_sensors = {
        "Landsat_5_TM",
        "Landsat_7_ETM+",
        "Landsat_8_OLI",
        "Landsat_9_OLI-2",
        "MicaSense_to-match_TM_and_ETM+",
        "MicaSense_to-match_OLI_and_OLI-2",
    }

    assert directory.is_dir()
    assert len(sources) == 6
    assert set(source_by_sensor) == expected_sensors
    assert all(source.status == "available" for source in sources)
    assert source_by_sensor["MicaSense_to-match_TM_and_ETM+"].column_count == 4
    assert source_by_sensor["MicaSense_to-match_OLI_and_OLI-2"].column_count == 5
    assert source_by_sensor["MicaSense_to-match_TM_and_ETM+"].header_path == str(
        directory / f"{R10C_1}_micasense_to_match_tm_etm+_envi.hdr"
    )
    assert source_by_sensor["MicaSense_to-match_OLI_and_OLI-2"].header_path == str(
        directory / f"{R10C_1}_micasense_to_match_oli_oli2_envi.hdr"
    )
    assert json.loads(record.available_sensors_json) == sorted(expected_sensors)
    assert eligibility == {
        pair.key: True for pair in DEFAULT_PRODUCT_REGISTRY.translation_pairs
    }
    assert record.translation_eligible is True
    assert record.status == "accepted"
    assert record.processing_completeness == "minimal_analysis_archive"
    assert json.loads(record.corrected_product_json) == {}
    assert not any(source.product_role == "raw_hyperspectral" for source in sources)

    result = _run(root, tmp_path / "bulk", extraction_chunk_size=1)
    with duckdb.connect(str(result["database"]), read_only=True) as con:
        completed_pairs = {
            row[0]
            for row in con.execute(
                "SELECT DISTINCT translation_pair "
                "FROM translation_pixel_pooled WHERE status = 'ok'"
            ).fetchall()
        }

    assert result["accepted_flightline_count"] == 1
    assert completed_pairs == {
        pair.key for pair in DEFAULT_PRODUCT_REGISTRY.translation_pairs
    }


def test_builtin_band_pairs_use_spectral_identity_not_equal_band_number() -> None:
    assert wavelength_matched_band_pairs("Landsat_5_TM", "Landsat_8_OLI") == (
        (1, 2),
        (2, 3),
        (3, 4),
        (4, 5),
        (5, 6),
        (6, 7),
    )

    for pair in DEFAULT_PRODUCT_REGISTRY.translation_pairs:
        assert pair.band_pairs == wavelength_matched_band_pairs(
            pair.source_sensor, pair.target_sensor
        )
        for source_band, target_band in pair.band_pairs:
            source = sensor_band_identity(pair.source_sensor, source_band)
            target = sensor_band_identity(pair.target_sensor, target_band)
            assert source is not None
            assert target is not None
            assert source.spectral_identity == target.spectral_identity


def test_completed_archive_duplicate_ids_are_all_excluded(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    _completed_flightline(root, "batch_A", NIWO_1)
    _completed_flightline(root, "batch_B", NIWO_1)

    sources, flightlines = discover_completed_flightlines(root)

    assert len(flightlines) == 2
    assert {item.status for item in flightlines} == {"duplicate_excluded"}
    assert all(item.duplicate_candidate_count == 2 for item in flightlines)
    assert {item.status for item in sources} == {"duplicate_excluded"}


def test_completed_archive_incomplete_products_are_classified(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    no_qa = _completed_flightline(root, "batch", NIWO_1, qa=False)
    missing_corrected = _completed_flightline(root, "batch", R10C_1)
    for path in missing_corrected.glob("*brdfandtopo_corrected_envi.*"):
        path.unlink()
    missing_micasense = _completed_flightline(root, "batch", YELL_1)
    for path in missing_micasense.glob("*micasense_to_match_oli_oli2_envi.*"):
        path.unlink()
    broken_header = _completed_flightline(root, "batch", JORN_1)
    header = next(broken_header.glob("*landsat_oli_envi.hdr"))
    header.write_text("not an ENVI header", encoding="utf-8")

    _, flightlines = discover_completed_flightlines(root)
    by_id = {item.canonical_flightline_id: item for item in flightlines}

    assert by_id[NIWO_1].status == "accepted"
    assert by_id[NIWO_1].qa_status == "missing"
    assert Path(by_id[NIWO_1].source_directory) == no_qa
    assert by_id[R10C_1].status == "accepted"
    assert by_id[R10C_1].processing_completeness == "partial"
    assert by_id[YELL_1].status == "rejected"
    assert "no requested compatible" in (by_id[YELL_1].rejection_reason or "")
    assert by_id[JORN_1].status == "rejected"
    assert "landsat_8_oli" in by_id[JORN_1].missing_products_json


def test_flightline_output_mode_preflight_is_metadata_only(tmp_path: Path) -> None:
    root = tmp_path / "Aug_2026_Processed_Flightlines"
    _completed_flightline(root, "NIWO_a01", NIWO_1)
    output = tmp_path / "Aug_2026_Bulk_Analysis"

    result = _run(root, output, preflight_only=True)
    census = json.loads(
        (output / "analyses" / "dataset_census" / "dataset_census.json").read_text()
    )

    assert result["input_mode"] == "flightline_outputs"
    assert result["accepted_flightline_count"] == 1
    assert census["observation_scan_performed"] is False
    assert census["candidate_outer_batch_folders"] == 1
    assert census["raw_products_found"] == 1
    assert census["estimated_analysis_cache_bytes"] > 0
    assert result["preflight"]["estimated_analysis_output_bytes"] > 0
    assert result["preflight"]["estimated_diagnostic_sample_bytes"] == 0
    assert result["preflight"]["estimated_temporary_disk_bytes"] == 0
    assert result["preflight"]["materialized_pixel_dataset"] is False
    assert not list((output / "cache").rglob("*.parquet"))
    assert not (output / "statistics" / "translation_sufficient_statistics.parquet").exists()
    products = pq.read_table(result["source_products"]).to_pylist()
    assert {item["product_role"] for item in products} == {
        "raw_hyperspectral",
        "corrected_hyperspectral",
        "target_sensor",
    }


def test_tiny_chunked_flightline_statistics_create_no_pixel_cache_and_restart(
    tmp_path: Path,
) -> None:
    root = tmp_path / "Aug_2026_Processed_Flightlines"
    micasense = np.asarray([[0.1, 0.2, -9999.0], [0.4, 0.5, 0.6]], dtype="float32")
    landsat = np.where(micasense == -9999.0, -9999.0, micasense * 2.0 + 0.1)
    source_dir = _completed_flightline(
        root,
        "NIWO_a01",
        NIWO_1,
        micasense=micasense,
        landsat=landsat,
    )
    source_hashes = {path: _sha256(path) for path in source_dir.rglob("*") if path.is_file()}
    output = tmp_path / "Aug_2026_Bulk_Analysis"

    first = _run(root, output, extraction_chunk_size=2)
    statistics = (
        output
        / "statistics"
        / "flightlines"
        / NIWO_1
        / "sufficient_statistics.parquet"
    )
    metadata = json.loads(
        (
            output
            / "statistics"
            / "flightlines"
            / NIWO_1
            / "statistics_metadata.json"
        ).read_text()
    )
    first_mtime = statistics.stat().st_mtime_ns
    table = pq.read_table(statistics)
    reused = _run(root, output, extraction_chunk_size=2)

    assert first["input_mode"] == "flightline_outputs"
    assert first["row_count"] == 5
    assert table.num_rows == 5
    assert set(("n", "sum_x", "sum_y", "sum_x2", "sum_y2", "sum_xy")) <= set(
        table.column_names
    )
    assert set(table.column("n").to_pylist()) == {5}
    assert metadata["validity"]["finite"] is True
    assert metadata["validity"]["exclude_sensor_pixel_if_any_band_is_nodata"] is True
    assert metadata["chunk_count"] > 1
    assert metadata["source_directory"] == source_dir.as_posix()
    assert reused["status"] == "reused"
    assert statistics.stat().st_mtime_ns == first_mtime
    assert not list((output / "cache").rglob("*.parquet"))
    assert not (output / "database" / "bulk_observations.parquet").exists()
    assert not (output / "statistics" / "diagnostic_sample.parquet").exists()
    assert {path: _sha256(path) for path in source_hashes} == source_hashes
    with duckdb.connect(str(first["database"]), read_only=True) as con:
        slope = con.execute("SELECT slope FROM translation_pixel_pooled").fetchone()[0]
        stats_count = con.execute(
            "SELECT COUNT(*) FROM translation_sufficient_statistics"
        ).fetchone()[0]
    assert slope == pytest.approx(2.0)
    assert stats_count == 5


def test_flightline_extraction_failure_isolated_from_other_sources(
    tmp_path: Path,
    monkeypatch,
) -> None:
    root = tmp_path / "archive"
    _completed_flightline(root, "batch_a", NIWO_1)
    _completed_flightline(root, "batch_b", R10C_1)
    from spectralbridge.pipelines import bulk as bulk_module

    real_extract = bulk_module.compute_flightline_statistics

    def fail_one(item, *args, **kwargs):
        if item.canonical_flightline_id == NIWO_1:
            raise RuntimeError("synthetic extraction failure")
        return real_extract(item, *args, **kwargs)

    monkeypatch.setattr(bulk_module, "compute_flightline_statistics", fail_one)
    result = _run(root, tmp_path / "bulk", extraction_chunk_size=2)
    records = pq.read_table(result["flightlines"]).to_pylist()

    assert result["accepted_flightline_count"] == 1
    failed = next(item for item in records if item["canonical_flightline_id"] == NIWO_1)
    assert failed["extraction_status"] == "statistics_failure"
    assert "synthetic extraction failure" in failed["rejection_reason"]


def test_streaming_statistics_match_legacy_materialized_regressions(
    tmp_path: Path,
) -> None:
    root = tmp_path / "archive"
    fixtures = (
        ("one", R10C_1, np.asarray([[0.1, 0.2], [0.3, 0.5]], dtype="float32")),
        ("two", NIWO_1, np.asarray([[0.2, 0.4], [0.6, 0.9]], dtype="float32")),
        ("three", JORN_1, np.asarray([[0.15, 0.25], [0.45, 0.8]], dtype="float32")),
    )
    for outer, flightline_id, source in fixtures:
        noise = np.asarray([[0.01, -0.02], [0.015, -0.005]], dtype="float32")
        _completed_flightline(
            root,
            outer,
            flightline_id,
            micasense=source,
            landsat=source * 1.7 + 0.08 + noise,
        )

    streaming = _run(root, tmp_path / "streaming", extraction_chunk_size=1)
    legacy = _run(
        root,
        tmp_path / "materialized",
        extraction_chunk_size=1,
        materialize_observations=True,
    )
    tables = (
        "translation_pixel_pooled",
        "translation_per_flightline",
        "translation_per_site",
        "translation_flightline_balanced",
        "translation_site_balanced",
    )
    order = "translation_pair, band_index, COALESCE(flightline_id, ''), COALESCE(site, '')"
    columns = (
        "sample_count, slope, intercept, r2, rmse, mae, bias, correlation, "
        "x_min, x_max, x_mean, y_min, y_max, y_mean"
    )
    with duckdb.connect(streaming["database"], read_only=True) as new_db, duckdb.connect(
        legacy["database"], read_only=True
    ) as old_db:
        for table in tables:
            new_rows = new_db.execute(
                f"SELECT {columns} FROM {table} ORDER BY {order}"
            ).fetchall()
            old_rows = old_db.execute(
                f"SELECT {columns} FROM {table} ORDER BY {order}"
            ).fetchall()
            assert len(new_rows) == len(old_rows)
            for new, old in zip(new_rows, old_rows):
                assert new[0] == old[0]
                assert np.asarray(new[1:], dtype=float) == pytest.approx(
                    np.asarray(old[1:], dtype=float), rel=1e-10, abs=1e-10
                )
        new_loso = new_db.execute(
            "SELECT training_sample_count, training_slope, training_intercept, "
            "training_correlation, held_out_sample_count, held_out_r2, "
            "held_out_rmse, held_out_mae, held_out_bias, held_out_correlation, "
            "observed_vs_predicted_slope, observed_vs_predicted_intercept "
            "FROM translation_leave_one_site_out "
            "ORDER BY translation_pair, band_index, held_out_site"
        ).fetchall()
        old_loso = old_db.execute(
            "SELECT training_sample_count, training_slope, training_intercept, "
            "training_correlation, held_out_sample_count, held_out_r2, "
            "held_out_rmse, held_out_mae, held_out_bias, held_out_correlation, "
            "observed_vs_predicted_slope, observed_vs_predicted_intercept "
            "FROM translation_leave_one_site_out "
            "ORDER BY translation_pair, band_index, held_out_site"
        ).fetchall()
    assert len(new_loso) == len(old_loso)
    for new, old in zip(new_loso, old_loso):
        assert new[0] == old[0]
        assert np.asarray(new[1:], dtype=float) == pytest.approx(
            np.asarray(old[1:], dtype=float), rel=1e-10, abs=1e-10
        )


def test_streaming_checkpoint_reuses_only_unchanged_flightline(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    unchanged = _generic_flightline(root, "one", "flight-one")
    changed = _generic_flightline(root, "two", "flight-two")
    output = tmp_path / "bulk"
    kwargs = {
        "product_registry": GENERIC_REGISTRY,
        "translation_pairs": [GENERIC_PAIR.key],
        "extraction_chunk_size": 1,
    }
    _run(root, output, **kwargs)
    one_metadata = output / "statistics" / "flightlines" / "flight-one" / "statistics_metadata.json"
    two_metadata = output / "statistics" / "flightlines" / "flight-two" / "statistics_metadata.json"
    first_one = json.loads(one_metadata.read_text())
    first_two = json.loads(two_metadata.read_text())

    _write_envi(changed / "sensor_b.img", np.asarray([[0.5, 0.8], [1.1, 1.4]]))
    _run(root, output, **kwargs)
    second_one = json.loads(one_metadata.read_text())
    second_two = json.loads(two_metadata.read_text())
    records = {
        row["canonical_flightline_id"]: row
        for row in pq.read_table(output / "catalog" / "flightlines.parquet").to_pylist()
    }

    assert first_one["checkpoint_signature_sha256"] == second_one["checkpoint_signature_sha256"]
    assert first_two["checkpoint_signature_sha256"] != second_two["checkpoint_signature_sha256"]
    assert records["flight-one"]["extraction_status"] == "statistics_reused"
    assert records["flight-two"]["extraction_status"] == "statistics_success"
    assert unchanged.is_dir()


def test_loso_stable_subtraction_matches_direct_training_fit() -> None:
    site_a = BivariateStatistics()
    site_b = BivariateStatistics()
    site_a.update(np.asarray([1.0e8 + 1, 1.0e8 + 2]), np.asarray([2.0, 4.0]))
    site_b.update(
        np.asarray([1.0e8 + 3, 1.0e8 + 5, 1.0e8 + 8]),
        np.asarray([6.1, 10.2, 16.3]),
    )
    pooled = site_a.copy().merge(site_b)

    recovered = pooled.subtract(site_a)

    assert recovered.n == site_b.n
    assert recovered.mean_x == pytest.approx(site_b.mean_x, rel=1e-14)
    assert recovered.mean_y == pytest.approx(site_b.mean_y, rel=1e-14)
    assert recovered.m2_x == pytest.approx(site_b.m2_x, rel=1e-12)
    assert recovered.m2_y == pytest.approx(site_b.m2_y, rel=1e-12)
    assert recovered.c_xy == pytest.approx(site_b.c_xy, rel=1e-12)


def test_diagnostic_sample_is_global_bounded_and_reproducible(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    _generic_flightline(root, "one", "flight-one")
    _generic_flightline(root, "two", "flight-two")
    kwargs = {
        "product_registry": GENERIC_REGISTRY,
        "translation_pairs": [GENERIC_PAIR.key],
        "extraction_chunk_size": 1,
        "diagnostic_sample_size": 3,
        "diagnostic_seed": 42,
    }
    first = _run(root, tmp_path / "first", **kwargs)
    second = _run(root, tmp_path / "second", **kwargs)
    first_rows = pq.read_table(first["diagnostic_sample"]).to_pylist()
    second_rows = pq.read_table(second["diagnostic_sample"]).to_pylist()

    assert len(first_rows) <= 3
    assert first_rows == second_rows
    assert {row["sample_label"] for row in first_rows} == {
        "deterministic_bounded_diagnostic_sample"
    }


def test_generic_manifest_identity_and_target_only_archive_are_analysis_ready(
    tmp_path: Path,
) -> None:
    root = tmp_path / "generic_archive"
    _generic_flightline(root, "storage_one/flight_alpha", "flight-alpha")
    _generic_flightline(root, "storage_one/flight_beta", "flight-beta")
    _generic_flightline(
        root,
        "nested/any/layout/flight_gamma",
        "flight-gamma",
        qa=True,
    )

    result = _run(
        root,
        tmp_path / "generic_bulk",
        analysis="translation",
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
        extraction_chunk_size=1,
    )
    records = pq.read_table(result["flightlines"]).to_pylist()

    assert result["accepted_flightline_count"] == 3
    assert {item["canonical_flightline_id"] for item in records} == {
        "flight-alpha",
        "flight-beta",
        "flight-gamma",
    }
    assert {item["processing_completeness"] for item in records} == {
        "minimal_analysis_archive"
    }
    assert all(item["identity_source"] == "spectralbridge_flightline_manifest" for item in records)
    assert result["preflight"]["analysis_profile"] == "translation"
    assert result["preflight"]["census"]["selected_source_bytes"] > 0
    assert result["preflight"]["discovered_flightlines"] == 3
    assert result["preflight"]["available_sensors"] == ["Sensor_A", "Sensor_B"]
    assert result["spectralbridge_version"]
    products = pq.read_table(result["source_products"]).to_pylist()
    target = next(item for item in products if item["sensor_name"] == "Sensor_A")
    assert target["matching_group"] == "visible_match"
    assert target["processing_stage"] == "sensor_translation"
    assert target["dtype"] == "float32"
    assert json.loads(target["dimensions_json"])["bands"] == 1
    with duckdb.connect(result["database"], read_only=True) as con:
        row = con.execute(
            "SELECT source_sensor, target_sensor, slope "
            "FROM translation_pixel_pooled"
        ).fetchone()
    assert row[:2] == ("Sensor_A", "Sensor_B")
    assert row[2] == pytest.approx(3.0)


def test_canonical_drone_translation_products_run_directly_through_bulk(
    tmp_path: Path,
) -> None:
    root = tmp_path / "drone_outputs"
    flight = root / "JC1_20230711"
    flight.mkdir(parents=True)
    (flight / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": "JC1_20230711",
                "site": "JC1",
                "acquisition_date": "2023-07-11",
                "platform": "drone",
            }
        ),
        encoding="utf-8",
    )
    base = np.asarray([[100.0, 200.0], [300.0, 400.0]], dtype="float32")
    matched = np.stack([base + index for index in range(4)])
    translated = np.stack([base * 1.5 + 10.0 + index for index in range(4)])
    _write_envi(
        flight / "JC1_20230711__micasense_to_match_tm_etm+_envi.img",
        matched,
    )
    _write_envi(
        flight / "JC1_20230711__landsat_like_landsat_tm_translated_envi.img",
        translated,
    )
    before = {
        path.relative_to(root).as_posix(): _sha256(path)
        for path in root.rglob("*")
        if path.is_file()
    }

    result = _run(
        root,
        tmp_path / "bulk_outputs",
        input_mode="auto",
        analysis="translation",
        translation_pairs=[
            "MicaSense_to-match_TM_and_ETM+__to__Landsat_5_TM"
        ],
        extraction_chunk_size=1,
    )

    assert result["accepted_flightline_count"] == 1
    assert result["source_count"] == 1
    assert result["row_count"] == 4
    assert result["translation_pair_count"] == 4
    assert Path(result["coefficients_parquet"]).is_file()
    assert result["input_mode"] == "flightline_outputs"
    with duckdb.connect(result["database"], read_only=True) as con:
        slopes = {
            row[0]
            for row in con.execute(
                "SELECT slope FROM translation_pixel_pooled WHERE status = 'ok'"
            ).fetchall()
        }
    assert len(slopes) == 1
    assert next(iter(slopes)) == pytest.approx(1.5)
    assert {
        path.relative_to(root).as_posix(): _sha256(path)
        for path in root.rglob("*")
        if path.is_file()
    } == before


def test_default_registry_recognizes_canonical_drone_tabular_products_once() -> None:
    names = {
        "flight__full.parquet": "drone_corrected_native_full",
        "flight_micasense_translated_to_oli_envi.parquet": "drone_landsat_8_oli_full",
        "flight_micasense_translated_to_oli_envi__polygons.parquet": "drone_landsat_8_oli_polygon",
        "flight__polygons.parquet": "drone_corrected_native_polygon",
        "flight__landsat_like_combined.parquet": "drone_landsat_like_combined",
        "flight__landsat_like_landsat_tm_translated_envi.parquet": (
            "drone_landsat_5_tm_full"
        ),
        "flight__landsat_like_landsat_etm+_translated_envi.parquet": (
            "drone_landsat_7_etmplus_full"
        ),
        "flight__landsat_like_landsat_oli_translated_envi.parquet": (
            "drone_landsat_8_oli_full"
        ),
        "flight__landsat_like_landsat_oli2_translated_envi.parquet": (
            "drone_landsat_9_oli_2_full"
        ),
    }

    for name, key in names.items():
        descriptor = DEFAULT_PRODUCT_REGISTRY.recognize_tabular(name)
        assert descriptor is not None
        assert descriptor.key == key
        assert sum(
            candidate.matches(name)
            for candidate in DEFAULT_PRODUCT_REGISTRY.tabular_products
        ) == 1


def test_default_registry_separates_drone_translation_from_neon_convolution() -> None:
    cases = {
        "flight__micasense_to_match_tm_etm+_envi.img": (
            "drone_micasense_matched_tm_etm",
            "matched_native_application_input",
            "affine_cross_sensor_translation_input",
            4,
        ),
        "flight__landsat_like_landsat_tm_translated_envi.img": (
            "drone_landsat_like_5_tm",
            "landsat_like_translated",
            "affine_cross_sensor_translation",
            4,
        ),
        "flight_landsat_tm_envi.img": (
            "landsat_5_tm",
            "synthetic_convolution",
            "spectral_convolution",
            6,
        ),
        "flight_landsat_oli_envi.img": (
            "landsat_8_oli",
            "synthetic_convolution",
            "spectral_convolution",
            7,
        ),
    }

    for name, expected in cases.items():
        descriptor = DEFAULT_PRODUCT_REGISTRY.recognize(name)
        assert descriptor is not None
        assert (
            descriptor.key,
            descriptor.product_semantics,
            descriptor.processing_stage,
            descriptor.expected_band_count,
        ) == expected
        assert sum(
            candidate.matches(name)
            for candidate in DEFAULT_PRODUCT_REGISTRY.products
        ) == 1


def test_invalid_canonical_drone_raster_band_schema_is_excluded(tmp_path: Path) -> None:
    root = tmp_path / "drone"
    flight = root / "invalid"
    flight.mkdir(parents=True)
    (flight / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": "INVALID_20230711",
                "site": "INVALID",
                "acquisition_date": "2023-07-11",
            }
        ),
        encoding="utf-8",
    )
    values = np.ones((2, 2), dtype="float32")
    _write_envi(
        flight / "invalid__micasense_to_match_tm_etm+_envi.img",
        np.stack([values] * 4),
    )
    _write_envi(
        flight / "invalid__landsat_like_landsat_tm_translated_envi.img",
        np.stack([values] * 6),
    )

    result = _run(root, tmp_path / "bulk", preflight_only=True)
    exclusions = pq.read_table(result["exclusions"]).to_pylist()

    assert result["accepted_flightline_count"] == 0
    assert {item["reason_code"] for item in exclusions} >= {
        "incompatible_band_schema",
        "incomplete_translation_pair",
    }


def test_invalid_canonical_drone_tabular_schema_is_cataloged_as_exclusion(
    tmp_path: Path,
) -> None:
    root = tmp_path / "drone"
    flight = root / "invalid_table"
    flight.mkdir(parents=True)
    (flight / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": "TABLE_20230711",
                "site": "TABLE",
                "acquisition_date": "2023-07-11",
            }
        ),
        encoding="utf-8",
    )
    values = np.ones((2, 2), dtype="float32")
    _write_envi(
        flight / "table__micasense_to_match_tm_etm+_envi.img",
        np.stack([values] * 4),
    )
    _write_envi(
        flight / "table__landsat_like_landsat_tm_translated_envi.img",
        np.stack([values] * 4),
    )
    bad_table = pa.table(
        {
            "pixel_id": ["p1"],
            "tmtm_b001_wl0485nm": [0.1],
            "tmtm_b002_wl0575nm": [0.2],
        }
    )
    pq.write_table(
        bad_table,
        flight / "table__landsat_like_landsat_tm_translated_envi.parquet",
    )

    result = _run(root, tmp_path / "bulk", preflight_only=True)
    exclusions = pq.read_table(result["exclusions"]).to_pylist()
    table_exclusion = next(
        item
        for item in exclusions
        if item["offending_files_json"].endswith(
            'table__landsat_like_landsat_tm_translated_envi.parquet"]'
        )
    )

    assert result["accepted_flightline_count"] == 0
    assert table_exclusion["reason_code"] == "invalid_schema"
    assert "missing required column" in table_exclusion["detail"]


def test_production_shaped_drone_catalog_and_application_verification_fit(
    tmp_path: Path,
) -> None:
    root = tmp_path / "campaign"
    flight = root / "batch_A" / "arbitrary_name"
    flight.mkdir(parents=True)
    flight_id = "GOLDHILL_20230711"
    (flight / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": flight_id,
                "site": "GOLDHILL",
                "acquisition_date": "2023-07-11",
                "platform": "drone",
            }
        ),
        encoding="utf-8",
    )
    base = np.asarray([[100.0, 200.0], [300.0, 400.0]], dtype="float32")
    _write_envi(
        flight / f"{flight_id}__micasense_to_match_tm_etm+_envi.img",
        np.stack([base + index for index in range(4)]),
    )
    _write_envi(
        flight / f"{flight_id}__micasense_to_match_oli_oli2_envi.img",
        np.stack([base + index for index in range(5)]),
    )
    target_specs = (
        ("landsat_tm", "Landsat_5_TM", 4),
        ("landsat_etm+", "Landsat_7_ETM+", 4),
        ("landsat_oli", "Landsat_8_OLI", 5),
        ("landsat_oli2", "Landsat_9_OLI-2", 5),
    )
    for slug, sensor, bands in target_specs:
        stem = flight / f"{flight_id}__landsat_like_{slug}_translated_envi"
        _write_envi(
            stem.with_suffix(".img"),
            np.stack([base * 1.5 + 10.0 + index for index in range(bands)]),
        )
        _write_realistic_drone_table(
            stem.with_suffix(".parquet"), translated_sensor=sensor
        )
    _write_realistic_drone_table(flight / f"{flight_id}__full.parquet")
    _write_realistic_drone_table(
        flight / f"{flight_id}__landsat_like_combined.parquet", rows=16
    )
    before = {
        path.relative_to(root).as_posix(): _sha256(path)
        for path in root.rglob("*")
        if path.is_file()
    }

    preflight = _run(
        root,
        tmp_path / "bulk_preflight",
        input_mode="auto",
        preflight_only=True,
    )

    assert preflight["input_mode"] == "flightline_outputs"
    assert preflight["accepted_flightline_count"] == 1
    assert preflight["preflight"]["tabular_products"] == 6
    assert preflight["preflight"]["tabular_product_rows"] == 36
    assert preflight["preflight"]["missing_tabular_product_instances"] == 0
    assert preflight["preflight"]["translation_available_flightlines"] == 1
    assert preflight["preflight"]["regression_eligible_flightlines"] == 1
    assert preflight["preflight"]["application_verification_flightlines"] == 1
    flightline = pq.read_table(preflight["flightlines"]).to_pylist()[0]
    assert flightline["canonical_flightline_id"] == flight_id
    assert flightline["identity_source"] == "spectralbridge_flightline_manifest"
    assert flightline["scientific_status"] == "derived_application_verification"
    products = pq.read_table(preflight["source_products"]).to_pylist()
    tables = [item for item in products if item["storage_format"] == "parquet"]
    assert len(tables) == 6
    assert all(not item["product_key"].startswith("unregistered") for item in tables)
    translated_tables = [
        item for item in tables if item["product_role"] == "translated_tabular"
    ]
    assert {item["column_count"] for item in translated_tables} == {36, 37}
    assert {item["extraction_mode"] for item in translated_tables} == {"full"}
    assert {item["product_semantics"] for item in translated_tables} == {
        "landsat_like_translated"
    }
    assert {
        path.relative_to(root).as_posix(): _sha256(path)
        for path in root.rglob("*")
        if path.is_file()
    } == before

    full = _run(root, tmp_path / "bulk_full", input_mode="auto")
    assert full["accepted_flightline_count"] == 1
    assert full["source_count"] == 1
    assert full["row_count"] == 4
    assert full["translation_pair_count"] == 18
    assert Path(full["coefficients_parquet"]).is_file()
    assert full["analyses_intentionally_not_run"] == []
    assert Path(full["campaign_summary"]).is_file()
    assert "not independent sensor calibration evidence" in Path(
        full["campaign_summary"]
    ).read_text(encoding="utf-8")
    coefficient_metadata = json.loads(Path(full["coefficients_json"]).read_text())
    assert coefficient_metadata["candidate_status"] == (
        "diagnostic_application_verification_only"
    )
    assert coefficient_metadata["evidence_classes"] == [
        "derived_application_verification"
    ]
    assert coefficient_metadata["pair_count"] == 18
    assert len(coefficient_metadata["candidate_coefficients"]) > 0
    resumed = _run(root, tmp_path / "bulk_full", input_mode="auto")
    assert resumed["status"] == "reused"
    assert resumed["translation_pair_count"] == 18

    second = root / "batch_B" / "different_outer_name"
    shutil.copytree(flight, second)
    (second / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": "GOLDHILL_20230712",
                "site": "GOLDHILL",
                "acquisition_date": "2023-07-12",
                "platform": "drone",
            }
        ),
        encoding="utf-8",
    )
    (second / f"{flight_id}__landsat_like_combined.parquet").unlink()
    incomplete = _run(
        root,
        tmp_path / "bulk_missing_product_preflight",
        input_mode="auto",
        preflight_only=True,
    )
    assert incomplete["preflight"]["missing_tabular_product_instances"] == 1
    missing = pq.read_table(incomplete["missing_products"]).to_pylist()
    assert missing == [
        {
            "canonical_flightline_id": "GOLDHILL_20230712",
            "source_directory": second.as_posix(),
            "product_key": "drone_landsat_like_combined",
            "product_role": "combined_translated_tabular",
            "sensor_name": None,
            "product_semantics": "landsat_like_translated_collection",
            "reason_code": "missing_tabular_product",
            "detail": (
                "Canonical tabular product is present elsewhere in the accepted "
                "campaign but absent from this flight."
            ),
        }
    ]


def test_mixed_neon_and_drone_campaign_preserves_product_semantics(
    tmp_path: Path,
) -> None:
    root = tmp_path / "mixed"
    _completed_flightline(root, "neon_batch", NIWO_1)
    drone = root / "drone_batch" / "DRONE_20230711"
    drone.mkdir(parents=True)
    (drone / "spectralbridge_flightline.json").write_text(
        json.dumps(
            {
                "flightline_id": "DRONE_20230711",
                "site": "DRONE",
                "acquisition_date": "2023-07-11",
                "platform": "drone",
            }
        ),
        encoding="utf-8",
    )
    values = np.asarray([[0.1, 0.2], [0.3, 0.4]], dtype="float32")
    _write_envi(
        drone / "DRONE_20230711__micasense_to_match_oli_oli2_envi.img",
        np.stack([values + index * 0.01 for index in range(5)]),
    )
    _write_envi(
        drone / "DRONE_20230711__landsat_like_landsat_oli_translated_envi.img",
        np.stack([values * 1.2 + index * 0.01 for index in range(5)]),
    )

    preflight = _run(root, tmp_path / "bulk", preflight_only=True)
    flightlines = {
        item["canonical_flightline_id"]: item
        for item in pq.read_table(preflight["flightlines"]).to_pylist()
    }
    products = pq.read_table(preflight["source_products"]).to_pylist()

    assert preflight["accepted_flightline_count"] == 2
    assert flightlines[NIWO_1]["scientific_status"] == "regression_eligible"
    assert flightlines["DRONE_20230711"]["scientific_status"] == (
        "derived_application_verification"
    )
    assert {
        (item["product_semantics"], item["processing_stage"])
        for item in products
        if item["sensor_name"] == "Landsat_8_OLI"
    } == {
        ("synthetic_convolution", "spectral_convolution"),
        ("landsat_like_translated", "affine_cross_sensor_translation"),
    }

    full = _run(root, tmp_path / "bulk_full")
    decision = json.loads(Path(full["analysis_decisions"]).read_text())
    assert full["coefficients_parquet"] is None
    assert decision["status"] == "intentionally_not_run"
    assert decision["evidence_class"] == "mixed_not_pooled"
    assert "not pooled" in decision["reason"]


@pytest.mark.parametrize(
    ("mutation", "reason_code"),
    (
        ("missing_target", "incomplete_translation_pair"),
        ("missing_header", "missing_sidecar"),
        ("zero_byte", "zero_byte_file"),
        ("malformed_header", "unreadable_metadata"),
        ("duplicate_target", "duplicate_product"),
    ),
)
def test_generic_required_product_failures_have_structured_reason_codes(
    tmp_path: Path,
    mutation: str,
    reason_code: str,
) -> None:
    root = tmp_path / "archive"
    directory = _generic_flightline(root, "container/flight", "flight-one")
    if mutation == "missing_target":
        for path in directory.glob("sensor_b.*"):
            path.unlink()
    elif mutation == "missing_header":
        (directory / "sensor_b.hdr").unlink()
    elif mutation == "zero_byte":
        (directory / "sensor_b.img").write_bytes(b"")
    elif mutation == "malformed_header":
        (directory / "sensor_b.hdr").write_text("invalid header", encoding="utf-8")
    elif mutation == "duplicate_target":
        _write_envi(directory / "sensor_a_copy.img", np.ones((2, 2), dtype="float32"))

    result = _run(
        root,
        tmp_path / f"bulk_{mutation}",
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
        preflight_only=True,
    )
    exclusions = pq.read_table(result["exclusions"]).to_pylist()

    assert result["accepted_flightline_count"] == 0
    assert reason_code in {item["reason_code"] for item in exclusions}
    assert Path(result["exclusions_json"]).is_file()
    assert Path(result["exclusions_csv"]).is_file()
    assert not list((tmp_path / f"bulk_{mutation}" / "cache").rglob("*.parquet"))


def test_invalid_flightline_is_excluded_while_valid_population_continues(
    tmp_path: Path,
) -> None:
    root = tmp_path / "archive"
    _generic_flightline(root, "same_parent/valid", "valid-flight")
    invalid = _generic_flightline(root, "same_parent/invalid", "invalid-flight")
    (invalid / "sensor_b.img").write_bytes(b"")

    result = _run(
        root,
        tmp_path / "bulk",
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
        extraction_chunk_size=1,
    )
    exclusions = pq.read_table(result["exclusions"]).to_pylist()

    assert result["accepted_flightline_count"] == 1
    assert result["row_count"] == 4
    assert {item["canonical_flightline_id"] for item in exclusions} == {
        "invalid-flight"
    }
    assert {item["reason_code"] for item in exclusions} >= {
        "zero_byte_file",
        "incomplete_translation_pair",
    }


def test_requested_pair_does_not_require_unrelated_registered_sensors(
    tmp_path: Path,
) -> None:
    root = tmp_path / "archive"
    _generic_flightline(root, "arbitrary/flight", "selected-pair-flight")

    result = _run(
        root,
        tmp_path / "bulk",
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
        preflight_only=True,
    )
    record = pq.read_table(result["flightlines"]).to_pylist()[0]

    assert record["status"] == "accepted"
    assert json.loads(record["analysis_eligibility_json"]) == {
        GENERIC_PAIR.key: True
    }
    assert json.loads(record["missing_products_json"]) == []
    assert result["selected_translation_pairs"] == [GENERIC_PAIR.key]


def test_duplicate_generic_identity_is_explicit_and_on_invalid_can_error(
    tmp_path: Path,
) -> None:
    root = tmp_path / "archive"
    _generic_flightline(root, "copy_a/flight", "duplicate-flight")
    _generic_flightline(root, "copy_b/flight", "duplicate-flight")
    output = tmp_path / "bulk"

    result = _run(
        root,
        output,
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
        preflight_only=True,
    )
    assert result["duplicate_count"] == 2
    assert {
        item["reason_code"]
        for item in pq.read_table(result["exclusions"]).to_pylist()
    } == {"duplicate_scientific_identity"}

    with pytest.raises(ValueError, match="excluded"):
        _run(
            root,
            tmp_path / "bulk_error",
            product_registry=GENERIC_REGISTRY,
            translation_pairs=[GENERIC_PAIR.key],
            preflight_only=True,
            on_invalid="error",
        )


def test_invalid_duplicate_candidates_keep_both_reason_codes(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    for relative in ("copy_a/flight", "copy_b/flight"):
        directory = _generic_flightline(root, relative, "duplicate-invalid")
        (directory / "sensor_b.img").write_bytes(b"")

    result = _run(
        root,
        tmp_path / "bulk",
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
        preflight_only=True,
    )
    reason_codes = {
        item["reason_code"]
        for item in pq.read_table(result["exclusions"]).to_pylist()
    }

    assert result["duplicate_count"] == 2
    assert {"duplicate_scientific_identity", "zero_byte_file"} <= reason_codes


def test_on_invalid_error_ignores_invalid_optional_product(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    directory = _generic_flightline(root, "one/flight", "valid-flight")
    (directory / "raw.img").write_bytes(b"")
    registry = ProductRegistry(
        products=(
            *GENERIC_REGISTRY.products,
            ProductDescriptor(
                key="optional_raw",
                product_role="raw_hyperspectral",
                filename_patterns=(r"^raw\.img$",),
            ),
        ),
        translation_pairs=GENERIC_REGISTRY.translation_pairs,
    )

    result = _run(
        root,
        tmp_path / "bulk",
        product_registry=registry,
        translation_pairs=[GENERIC_PAIR.key],
        preflight_only=True,
        on_invalid="error",
    )

    assert result["accepted_flightline_count"] == 1
    assert {
        item["reason_code"]
        for item in pq.read_table(result["exclusions"]).to_pylist()
    } == {"zero_byte_file"}


def test_transient_disappearance_becomes_a_product_exclusion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "archive"
    _generic_flightline(root, "container/flight", "transient-flight")
    from spectralbridge.bulk import flightline_outputs as outputs_module

    real_metadata = outputs_module._raster_metadata

    def disappear(path, header, **kwargs):
        if path.name == "sensor_b.img":
            path.unlink()
            raise ProductValidationError(
                "transient_source_disappeared",
                "source disappeared during discovery",
            )
        return real_metadata(path, header, **kwargs)

    monkeypatch.setattr(outputs_module, "_raster_metadata", disappear)
    sources, flightlines = discover_completed_flightlines(
        root,
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
    )

    assert flightlines[0].status == "rejected"
    assert "incomplete_translation_pair" in flightlines[0].exclusion_reason_codes_json
    assert "transient_source_disappeared" in {
        source.reason_code for source in sources
    }


def test_profile_can_require_qa_without_requiring_hyperspectral_sources(
    tmp_path: Path,
) -> None:
    root = tmp_path / "archive"
    _generic_flightline(root, "without_qa", "without-qa")
    _generic_flightline(root, "with_qa", "with-qa", qa=True)
    profile = AnalysisProfile(
        name="translation_with_qa",
        required_product_roles=("target_sensor",),
        require_translation_pair=True,
        require_qa=True,
    )

    _, records = discover_completed_flightlines(
        root,
        analysis_profile=profile,
        product_registry=GENERIC_REGISTRY,
        translation_pairs=[GENERIC_PAIR.key],
    )
    by_id = {item.canonical_flightline_id: item for item in records}

    assert by_id["with-qa"].status == "accepted"
    assert by_id["with-qa"].processing_completeness == "minimal_analysis_archive"
    assert by_id["without-qa"].status == "rejected"
    assert "missing_required_product" in by_id["without-qa"].exclusion_reason_codes_json
