from __future__ import annotations

from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

import json

import duckdb
import pytest
import numpy as np
import pandas as pd
import spectralbridge.qa_plots as qa_plots

from spectralbridge.envi import hdr_to_dict
from spectralbridge.corrections import BRDF_KERNEL_MATH_VERSION, BRDF_VALIDATION_POLICY
from spectralbridge.pipelines import run_drone_pipeline
from spectralbridge.drone_production import validate_bulk_ready_flightline
from spectralbridge.pipelines.drone import (
    DRONE_TARGET_BANDS,
    DroneCorrectionUnavailableError,
    DronePipelineIncompleteError,
    _build_drone_tiff_map_info,
    _discover_drone_input_sources,
    _enrich_drone_polygon_parquet_with_index,
    _export_csv_copy_from_parquet,
    _prepare_drone_source_working_h5,
    _expected_h5_scene_center_solar,
    _drone_stage_signature,
    _write_drone_stage_record,
    apply_drone_corrections,
    build_drone_output_paths,
    collect_drone_spatial_diagnostics,
    convert_drone_tiff_to_h5,
    _prepare_drone_h5_working_copy,
    clean_name,
    derive_drone_flight_stem,
    load_drone_manifest,
    lookup_flight_datetime,
    resolve_band_map,
    required_drone_outputs,
    save_drone_overlay_debug_plot,
    summarize_drone_h5_solar_geometry,
)
from spectralbridge.neon_cube import NeonCube
from spectralbridge.utils.paths import get_package_data_path
from spectralbridge.qa_plots import (
    _classify_drone_scene,
    _correction_report,
    _deterministic_drone_valid_sample,
    _summarize_full_diff,
    _summarize_sample_support,
    _render_drone_band_fidelity,
    _render_drone_correction_magnitude,
    _render_delta,
    _render_drone_merged_preview,
    render_drone_panel,
)

h5py = pytest.importorskip("h5py")
geopandas = pytest.importorskip("geopandas")
rasterio = pytest.importorskip("rasterio")
shapely_geometry = pytest.importorskip("shapely.geometry")
from_origin = rasterio.transform.from_origin
Polygon = shapely_geometry.Polygon


class _FakeCube:
    def __init__(self, h5_path: str | Path):
        self.h5_path = Path(h5_path)
        self.wavelengths = [440.0, 561.0, 649.0, 861.5]
        self.fwhm = [10.0, 10.0, 10.0, 10.0]
        self.no_data = -9999.0
        from spectralbridge.radiometry import Radiometry
        self.radiometry = Radiometry(1., 0., "VALID", "Synthetic orchestration double")
        self.scale_factor = 1.0
        self.lines = 2
        self.columns = 2
        self.bands = 4
        self.wavelength_units = "nanometers"
        self.transform = (0.0, 1.0, 0.0, 2.0, 0.0, -1.0)
        self.projection_wkt = "EPSG:32613"

    def build_envi_header(self):
        return {"samples": self.columns, "lines": self.lines, "bands": self.bands, "data type":4, "byte order":0, "interleave":"bsq", "map info":["UTM",1,1,0,2,1,1,13,"North","WGS-84"], "projection":self.projection_wkt, "wavelength":self.wavelengths, "wavelength units":"Nanometers", **self.radiometry.header(), "brdf status":"NOT_REQUESTED"}

    def chunk_count(self, *, chunk_y: int, chunk_x: int) -> int:
        return 1

    def iter_chunks(self, *, chunk_y: int, chunk_x: int):
        yield 0, self.lines, 0, self.columns, [
            [[0.1, 0.2, 0.3, 0.4], [0.2, 0.3, 0.4, 0.5]],
            [[0.3, 0.4, 0.5, 0.6], [0.4, 0.5, 0.6, 0.7]],
        ]

    def get_ancillary(self, name: str, radians: bool = True):
        return [[1.0, 1.0], [1.0, 1.0]]


class _RecordingCube(_FakeCube):
    def __init__(self, h5_path: str | Path):
        super().__init__(h5_path)
        self.chunk_args: list[tuple[int, int]] = []

    def chunk_count(self, *, chunk_y: int, chunk_x: int) -> int:
        self.chunk_args.append((chunk_y, chunk_x))
        return 1

    def iter_chunks(self, *, chunk_y: int, chunk_x: int):
        self.chunk_args.append((chunk_y, chunk_x))
        yield from super().iter_chunks(chunk_y=chunk_y, chunk_x=chunk_x)


class _FakeWriter:
    last_header = None
    last_chunks = None

    def __init__(self, stem, header):
        self.stem = Path(stem)
        self.stem.with_suffix(".hdr").write_text(json.dumps(header), encoding="utf-8")
        self._chunks = []
        type(self).last_header = header
        type(self).last_chunks = self._chunks

    def write_chunk(self, chunk, ys: int, xs: int):
        self._chunks.append((ys, xs, chunk))

    def close(self):
        self.stem.with_suffix(".img").write_bytes(b"fake-img")


class _FakeReporter:
    def __init__(self, *args, **kwargs):
        pass

    def update(self, *_args, **_kwargs):
        return None

    def close(self):
        return None


class _FakeTable:
    def auto_set_font_size(self, *_args, **_kwargs):
        return None

    def set_fontsize(self, *_args, **_kwargs):
        return None

    def scale(self, *_args, **_kwargs):
        return None


class _FakeAxes:
    transAxes = object()

    def axis(self, *_args, **_kwargs):
        return None

    def set_title(self, *_args, **_kwargs):
        return None

    def text(self, *_args, **_kwargs):
        return None

    def table(self, *args, **kwargs):
        return _FakeTable()


def _write_envi_pair(base_path: Path, data: np.ndarray, wavelengths: list[float]) -> None:
    data = np.asarray(data, dtype=np.float32)
    img_path = base_path.with_suffix(".img")
    hdr_path = base_path.with_suffix(".hdr")
    data.tofile(img_path)
    header_lines = [
        "ENVI",
        f"samples = {data.shape[2]}",
        f"lines = {data.shape[1]}",
        f"bands = {data.shape[0]}",
        "data type = 4",
        "interleave = bsq",
        "byte order = 0",
        "wavelength units = Nanometers",
        "fwhm = {" + ", ".join("10" for _ in wavelengths) + "}",
        "wavelength = {" + ", ".join(f"{w}" for w in wavelengths) + "}",
    ]
    hdr_path.write_text("\n".join(header_lines), encoding="utf-8")


def _validated_model_double(out_dir):
    # No scientific fit is mocked as evidence: these tests isolate orchestration.
    p = Path(out_dir)/"coeffs.json"
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({"schema_version":2,"kernel_math_version":BRDF_KERNEL_MATH_VERSION,"validation_policy":BRDF_VALIDATION_POLICY,"validation":{"status":"VALID"}}))
    return p


def _patch_basic_drone_runtime(monkeypatch) -> None:
    from dataclasses import replace
    from spectralbridge.drone_translation import load_drone_translation_plans
    def plans(*args, **kwargs):
        return [replace(p, reflectance_units="physical_reflectance_v1", coefficient_set_version=None,
                        bands=tuple(replace(b, slope=1., intercept=0., x_mean=None, coefficient_set_version=None) for b in p.bands))
                for p in load_drone_translation_plans(*args, **kwargs)]
    monkeypatch.setattr("spectralbridge.pipelines.drone.load_drone_translation_plans", plans)
    from spectralbridge.drone_radiometry import DroneSourceResolution
    monkeypatch.setattr("spectralbridge.pipelines.drone._resolve_drone_h5_source_encoding", lambda path, record: DroneSourceResolution(None, None, "TEST_ORCHESTRATION_DOUBLE"))
    # These orchestration doubles use literal b"fake-h5" rather than spatial files.
    # Real metadata validation is covered by test_drone_spatial_integrity.
    monkeypatch.setattr("spectralbridge.pipelines.drone._validate_drone_h5_spatial_metadata", lambda path: None)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._prepare_drone_h5_working_copy",
        lambda path, *, working_path, overwrite=False: (Path(path), False),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._ensure_drone_working_h5_solar_aliases",
        lambda path: None,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._invalid_drone_outputs",
        lambda requirements: [],
    )
    monkeypatch.setattr("spectralbridge.pipelines.drone.NeonCube", _FakeCube)
    monkeypatch.setattr("spectralbridge.pipelines.drone.EnviWriter", _FakeWriter)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.TileProgressReporter", _FakeReporter
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._has_required_ancillary",
        lambda cube, names: True,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_topo_correct",
        lambda cube, chunk, ys, ye, xs, xe: np.asarray(chunk, dtype=np.float32),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_brdf_correct",
        lambda cube, chunk, ys, ye, xs, xe, coeff_path=None: np.asarray(
            chunk, dtype=np.float32
        ),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.fit_and_save_brdf_model",
        lambda cube, out_dir: _validated_model_double(out_dir),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.is_valid_envi_pair",
        lambda img, hdr: img.exists() and hdr.exists(),
    )
    monkeypatch.setattr(
        "spectralbridge.qa_plots.render_drone_panel",
        _fake_render_drone_panel,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.summarize_drone_h5_solar_geometry",
        lambda h5_path: {
            "solar_geometry_source": "raster",
            "acquisition_datetime_used": None,
            "solar_zenith_mean": 45.0,
            "solar_zenith_min": 45.0,
            "solar_zenith_max": 45.0,
            "solar_azimuth_mean": 180.0,
            "solar_azimuth_min": 180.0,
            "solar_azimuth_max": 180.0,
            "solar_geometry_validation": {
                "solar_geometry_validation_status": "VALIDATED",
                "correction_eligible": True,
                "solar_geometry_repaired": False,
            },
        },
    )


def _fake_render_drone_panel(**kwargs):
    output_png = Path(kwargs["output_png"])
    output_png.write_text("png", encoding="utf-8")
    output_png.with_suffix(".json").write_text("{}", encoding="utf-8")
    return output_png, {
        "nodata": {"raw_nodata_pct": 1.0, "corrected_nodata_pct": 2.0},
        "polygon": {"path": str(kwargs.get("polygon_path")) if kwargs.get("polygon_path") else None},
        "merged_preview": {"path": str(kwargs.get("merged_path")) if kwargs.get("merged_path") else None},
    }


def _fake_csv_export(parquet_path, csv_path=None, *, overwrite=False):
    target = Path(csv_path) if csv_path is not None else Path(parquet_path).with_suffix(".csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("csv", encoding="utf-8")
    return target


def _fake_polygon_enrichment(parquet_path, polygon_index_path, *, overwrite=True):
    return Path(parquet_path)


def _write_test_raster(
    path: Path,
    *,
    crs: str = "EPSG:32613",
    transform=None,
    nodata: float = -9999.0,
) -> Path:
    transform = transform or from_origin(500000.0, 4100000.0, 10.0, 10.0)
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=4,
        width=4,
        count=1,
        dtype="float32",
        crs=crs,
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(np.ones((4, 4), dtype="float32"), 1)
    return path


def _write_test_multiband_raster(
    path: Path,
    *,
    count: int = 10,
    crs: str = "EPSG:32613",
    transform=None,
    nodata: float = -9999.0,
) -> Path:
    transform = transform or from_origin(500000.0, 4100000.0, 10.0, 10.0)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.stack(
        [
            np.full((4, 4), 0.1 + idx * 0.01, dtype="float32")
            for idx in range(count)
        ],
        axis=0,
    )
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=4,
        width=4,
        count=count,
        dtype="float32",
        crs=crs,
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(data)
    return path


def _write_test_polygons(path: Path, *, crs: str, polygons: list[Polygon]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    gdf = geopandas.GeoDataFrame(
        {"name": [f"poly_{idx}" for idx in range(len(polygons))]},
        geometry=polygons,
        crs=crs,
    )
    gdf.to_file(path, driver="GeoJSON")
    return path


def test_resolve_band_map_is_wavelength_driven() -> None:
    band_map = resolve_band_map([441.0, 558.0, 652.0, 860.0], DRONE_TARGET_BANDS)
    assert band_map["blue"]["index"] == 0
    assert band_map["green"]["index"] == 1
    assert band_map["red"]["index"] == 2
    assert band_map["nir"]["index"] == 3


def test_clean_name_preserves_provenance_minimally() -> None:
    assert clean_name("Drone Flight #01") == "Drone_Flight_01"
    assert clean_name("drone.flight-01") == "drone.flight-01"


def test_derive_drone_flight_stem_uses_parent_package_folder() -> None:
    inner_name = "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    h5_a = (
        Path("/tmp")
        / "SPR1-06-28-23-ExportPackage"
        / inner_name
    )
    h5_b = (
        Path("/tmp")
        / "SPR2-06-28-23-ExportPackage"
        / inner_name
    )

    assert derive_drone_flight_stem(h5_a) == "SPR1_20230628"
    assert derive_drone_flight_stem(h5_b) == "SPR2_20230628"
    assert derive_drone_flight_stem(h5_a) != derive_drone_flight_stem(h5_b)


@pytest.mark.parametrize(
    ("package", "expected"),
    [
        (
            "kremmling_10-07-11-24-ExportPackage",
            "kremmling_10_20240711",
        ),
        (
            "beartoothManual_3-08-01-2024-ExportPackage",
            "beartoothManual_3_20240801",
        ),
        ("SPR1-06-28-23-ExportPackage", "SPR1_20230628"),
    ],
)
def test_derive_drone_flight_stem_uses_trailing_package_date(
    package: str, expected: str
) -> None:
    assert derive_drone_flight_stem(Path(package) / "source.h5") == expected


def test_drone_tiff_map_info_recognizes_rasterio_utm_wkt() -> None:
    crs_wkt = rasterio.crs.CRS.from_epsg(32613).to_wkt()
    map_info = _build_drone_tiff_map_info(
        from_origin(500000, 4100000, 10, 10), crs_wkt
    )
    assert map_info.startswith("UTM, 1.000, 1.000")
    assert ", 13, North, WGS-84" in map_info


def test_build_drone_output_paths_isolates_per_flight_outputs(tmp_path: Path) -> None:
    paths_a = build_drone_output_paths(tmp_path / "out", flight_stem="SPR1_20230628")
    paths_b = build_drone_output_paths(tmp_path / "out", flight_stem="SPR2_20230628")

    assert paths_a["flight_dir"] != paths_b["flight_dir"]
    assert paths_a["working_h5"] != paths_b["working_h5"]
    assert paths_a["polygon_parquet"] != paths_b["polygon_parquet"]
    assert paths_a["qa_png"] != paths_b["qa_png"]
    assert paths_a["flight_dir"] == tmp_path / "out" / "SPR1_20230628"
    assert paths_b["flight_dir"] == tmp_path / "out" / "SPR2_20230628"


def test_discover_drone_input_sources_prefers_h5_and_skips_ancillary_tiffs(
    tmp_path: Path,
) -> None:
    package = tmp_path / "input" / "SPR1-06-28-23-ExportPackage"
    package.mkdir(parents=True, exist_ok=True)
    h5_path = package / "aligned_orthomosaic.h5"
    tif_path = package / "aligned_orthomosaic.tif"
    slope_path = package / "slope.tif"
    h5_path.write_bytes(b"fake-h5")
    tif_path.write_bytes(b"fake-tif")
    slope_path.write_bytes(b"fake-slope")

    sources = _discover_drone_input_sources(tmp_path / "input")

    assert len(sources) == 1
    assert sources[0].source_type == "h5"
    assert sources[0].source_path == h5_path
    assert sources[0].flight_stem == "SPR1_20230628"


def test_discover_drone_input_sources_excludes_derived_working_h5(
    tmp_path: Path,
) -> None:
    package = tmp_path / "input" / "SPR1-06-28-23-ExportPackage"
    package.mkdir(parents=True)
    original = package / "aligned_orthomosaic.h5"
    working = package / "SPR1_20230628__working.h5"
    original.write_bytes(b"original")
    working.write_bytes(b"derived")

    sources = _discover_drone_input_sources(tmp_path / "input")

    assert [source.source_path for source in sources] == [original]


def test_run_drone_pipeline_reports_empty_input_discovery(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    input_dir = tmp_path / "empty_inputs"
    input_dir.mkdir()
    output_dir = tmp_path / "out"

    results = run_drone_pipeline(
        input_h5_dir=input_dir,
        output_dir=output_dir,
        apply_topo=False,
        apply_brdf=False,
        raise_on_incomplete=False,
    )

    captured = capsys.readouterr()
    summary = results["qa_summary"]
    assert "No supported drone inputs discovered" in captured.err
    assert summary["discovered_total"] == 0
    assert summary["attempted_total"] == 0
    assert summary["input_discovery_status"] == "no_supported_drone_inputs_found"
    assert summary["input_source_path"] == str(input_dir)
    assert summary["input_source_path_exists"] is True
    assert summary["input_source_path_type"] == "directory"
    assert summary["supported_input_extensions"] == [".h5", ".tif", ".tiff"]
    assert "input_h5_dir" in summary["skip_reason"]

    qa_summary = json.loads(Path(results["qa_summary_path"]).read_text())
    assert qa_summary["input_discovery_status"] == "no_supported_drone_inputs_found"
    assert qa_summary["input_source_path_resolved"] == str(input_dir.resolve())


def test_run_drone_pipeline_skips_polygons_cleanly(tmp_path: Path, monkeypatch) -> None:
    h5_path = (
        tmp_path
        / "input"
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"fake-h5")

    _patch_basic_drone_runtime(monkeypatch)

    results = run_drone_pipeline(
        tmp_path / "input", output_dir=tmp_path / "out", apply_topo=False
    )

    assert results["platform"] == "drone"
    assert results["processed"] == [str(h5_path)]
    assert results["outputs"] == []
    assert results["merged"] is None
    qa_summary = results["qa_summary"]
    assert qa_summary["platform"] == "drone"
    assert qa_summary["spectral_branch"] == "affine_cross_sensor_translation"
    file_summary = qa_summary["files"][0]
    assert file_summary["flight_stem"] == "SPR1_20230628"
    assert file_summary["status"] == "success_qa_only_no_polygons"
    assert file_summary["resolved_band_map"]["nir"]["index"] == 3
    assert file_summary["working_h5_filename"] == "SPR1_20230628__working.h5"
    assert file_summary["working_raster"] == "SPR1_20230628__envi.img"
    assert file_summary["corrected_raster"] == "SPR1_20230628__corrected.img"
    assert file_summary["polygon_filename"] is None
    assert file_summary["qa_plot_filename"] == "SPR1_20230628__qa.png"
    assert file_summary["qa_json_filename"] == "SPR1_20230628__qa.json"
    assert file_summary["flags"]["topo_requested"] is False
    assert file_summary["flags"]["brdf_requested"] is True
    assert file_summary["flags"]["brdf_applied"] is True
    assert file_summary["polygon_extraction_attempted"] is False
    assert file_summary["polygon_extraction_ran"] is False
    assert file_summary["polygon_extraction_skipped_reason"] == "no polygons provided"
    assert Path(file_summary["flight_dir"]) == tmp_path / "out" / "SPR1_20230628"
    assert Path(results["qa_summary_path"]).exists()
    assert qa_summary["success_count"] == 1
    assert qa_summary["success_qa_only_no_polygons_count"] == 1


def test_run_drone_pipeline_explicit_full_extraction(tmp_path: Path, monkeypatch) -> None:
    h5_path = (
        tmp_path
        / "input"
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"fake-h5")

    _patch_basic_drone_runtime(monkeypatch)
    extraction_calls: list[tuple[Path, Path, Path, int]] = []

    def _fake_full_extract(img, hdr, output, *, chunk_size, num_cpus=None):
        del num_cpus
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("parquet", encoding="utf-8")
        extraction_calls.append((Path(img), Path(hdr), output, chunk_size))
        return output

    def _fake_merge(outputs, output_path, overwrite=False):
        del overwrite
        output_path.write_text("\n".join(outputs), encoding="utf-8")
        return output_path

    parquet_export = import_module("spectralbridge.parquet_export")
    monkeypatch.setattr(parquet_export, "ensure_parquet_from_envi", _fake_full_extract)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._merge_drone_polygon_outputs",
        _fake_merge,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._export_csv_copy_from_parquet",
        _fake_csv_export,
    )

    results = run_drone_pipeline(
        tmp_path / "input",
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
        extraction_mode="full",
        parquet_chunk_size=8,
        merge_extractions=True,
    )

    expected = (
        tmp_path
        / "out"
        / "SPR1_20230628"
        / "SPR1_20230628__full.parquet"
    )
    assert extraction_calls == [
        (
            expected.with_name("SPR1_20230628__corrected.img"),
            expected.with_name("SPR1_20230628__corrected.hdr"),
            expected,
            8,
        )
    ]
    assert results["outputs"] == [str(expected)]
    assert results["merged"] == str(tmp_path / "out" / "drone_merged.parquet")
    file_summary = results["qa_summary"]["files"][0]
    assert file_summary["extraction_mode"] == "full"
    assert file_summary["full_extraction_ran"] is True
    assert file_summary["status"] == "success_extracted"


def test_run_drone_pipeline_accepts_tiff_sources(tmp_path: Path, monkeypatch) -> None:
    tif_path = (
        tmp_path
        / "input"
        / "SPR1-06-28-23-ExportPackage"
        / "aligned_orthomosaic.tif"
    )
    tif_path.parent.mkdir(parents=True, exist_ok=True)
    tif_path.write_bytes(b"fake-tif")
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text(
        "Plot,Day of data collection,Mean Time of data collection (24 hr clock)\n"
        "SPR1,2023-06-28,19:53:07\n",
        encoding="utf-8",
    )

    _patch_basic_drone_runtime(monkeypatch)

    created_paths: list[Path] = []
    prepare_kwargs: list[dict[str, object]] = []

    def _fake_prepare(
        source_path,
        *,
        source_type,
        working_path,
        overwrite=False,
        **_kwargs,
    ):
        prepared = Path(working_path)
        prepared.parent.mkdir(parents=True, exist_ok=True)
        prepared.write_bytes(b"fake-h5")
        created_paths.append(prepared)
        prepare_kwargs.append(dict(_kwargs))
        return prepared, False

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._prepare_drone_source_working_h5",
        _fake_prepare,
    )

    results = run_drone_pipeline(
        tmp_path / "input",
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
        drone_manifest_path=manifest_path,
    )

    assert created_paths == [tmp_path / "out" / "SPR1_20230628" / "SPR1_20230628__working.h5"]
    assert prepare_kwargs[0]["acquisition_datetime"] == datetime(
        2023, 6, 28, 19, 53, 7, tzinfo=timezone.utc
    )
    assert prepare_kwargs[0]["require_solar_geometry"] is False
    assert results["processed"] == [str(tif_path)]
    file_summary = results["qa_summary"]["files"][0]
    assert file_summary["input_source_type"] == "tiff"
    assert file_summary["input_source_filename"] == "aligned_orthomosaic.tif"
    assert file_summary["manifest_flight_datetime"] == "2023-06-28T19:53:07+00:00"
    assert file_summary["solar_geometry_source"] == "raster"
    assert results["qa_summary"]["drone_manifest_path"] == str(manifest_path)
    assert file_summary["prepared_h5_filename"] == "SPR1_20230628__working.h5"
    assert file_summary["status"] == "success_qa_only_no_polygons"


def test_apply_drone_corrections_uses_full_scene_chunk(
    tmp_path: Path, monkeypatch
) -> None:
    cube = _RecordingCube(tmp_path / "fake.h5")
    raw_img = tmp_path / "raw.img"
    raw_hdr = tmp_path / "raw.hdr"
    raw_img.write_bytes(b"raw")
    raw_hdr.write_text("hdr", encoding="utf-8")

    monkeypatch.setattr("spectralbridge.pipelines.drone.EnviWriter", _FakeWriter)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.TileProgressReporter", _FakeReporter
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._has_required_ancillary",
        lambda cube, names: True,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_topo_correct",
        lambda cube, chunk, ys, ye, xs, xe: np.asarray(chunk, dtype=np.float32),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_brdf_correct",
        lambda cube, chunk, ys, ye, xs, xe, coeff_path=None: np.asarray(
            chunk, dtype=np.float32
        ),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.fit_and_save_brdf_model",
        lambda cube, out_dir: _validated_model_double(out_dir),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.is_valid_envi_pair",
        lambda img, hdr: img.exists() and hdr.exists(),
    )

    corrected_img, corrected_hdr, audit = apply_drone_corrections(
        cube=cube,
        envi_img=raw_img,
        envi_hdr=raw_hdr,
        corrected_stem=tmp_path / "corrected",
        apply_topo=True,
        apply_brdf=True,
    )

    assert corrected_img.exists()
    assert corrected_hdr.exists()
    assert audit["topo_applied"] is True
    assert audit["brdf_applied"] is True
    assert cube.chunk_args == [(cube.lines, cube.columns), (cube.lines, cube.columns)]
    from spectralbridge.envi import hdr_to_dict
    corrected_header = hdr_to_dict(corrected_hdr)
    assert corrected_header["data ignore value"] == pytest.approx(-9999.0)
    assert corrected_header["reflectance scale factor"] == pytest.approx(1.0)


def test_apply_drone_corrections_reverts_topo_chunk_when_it_becomes_all_nodata(
    tmp_path: Path, monkeypatch
) -> None:
    cube = _RecordingCube(tmp_path / "fake.h5")
    raw_img = tmp_path / "raw.img"
    raw_hdr = tmp_path / "raw.hdr"
    raw_img.write_bytes(b"raw")
    raw_hdr.write_text("hdr", encoding="utf-8")

    monkeypatch.setattr("spectralbridge.pipelines.drone.EnviWriter", _FakeWriter)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.TileProgressReporter", _FakeReporter
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._has_required_ancillary",
        lambda cube, names: True,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_topo_correct",
        lambda cube, chunk, ys, ye, xs, xe: np.asarray(chunk, dtype=np.float32),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_brdf_correct",
        lambda cube, chunk, ys, ye, xs, xe, coeff_path=None: np.asarray(
            chunk, dtype=np.float32
        ),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.fit_and_save_brdf_model",
        lambda cube, out_dir: _validated_model_double(out_dir),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.is_valid_envi_pair",
        lambda img, hdr: img.exists() and hdr.exists(),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_topo_correct",
        lambda cube, chunk, ys, ye, xs, xe: np.full_like(
            np.asarray(chunk, dtype=np.float32), cube.no_data, dtype=np.float32
        ),
    )

    with pytest.raises(
        DroneCorrectionUnavailableError,
        match="reverted because it collapsed valid reflectance to no-data",
    ) as exc_info:
        apply_drone_corrections(
            cube=cube,
            envi_img=raw_img,
            envi_hdr=raw_hdr,
            corrected_stem=tmp_path / "corrected",
            apply_topo=True,
            apply_brdf=False,
        )

    audit = exc_info.value.audit
    assert audit["topo_applied"] is False
    assert audit["topo_fallback_due_to_nodata"] is True
    assert not (tmp_path / "corrected.img").exists()
    assert not (tmp_path / "corrected.hdr").exists()


def test_apply_drone_corrections_reuses_matching_stage_record(
    tmp_path: Path, monkeypatch
) -> None:
    flight_dir = tmp_path / "SPR1_20230628"
    flight_dir.mkdir()
    cube = _RecordingCube(flight_dir / "fake.h5")
    raw_img = flight_dir / "SPR1_20230628__envi.img"
    raw_hdr = flight_dir / "SPR1_20230628__envi.hdr"
    raw_img.write_bytes(b"raw")
    raw_hdr.write_text(f"ENVI\nradiometry status = VALID\nbrdf status = VALID\nbrdf model schema = 2\nbrdf kernel math version = {BRDF_KERNEL_MATH_VERSION}\nbrdf validation policy = {BRDF_VALIDATION_POLICY}\n", encoding="utf-8")
    corrected_stem = flight_dir / "SPR1_20230628__corrected"
    corrected_stem.with_suffix(".img").write_bytes(b"corr")
    corrected_stem.with_suffix(".hdr").write_text(f"ENVI\nradiometry status = VALID\nbrdf status = VALID\nbrdf model schema = 2\nbrdf kernel math version = {BRDF_KERNEL_MATH_VERSION}\nbrdf validation policy = {BRDF_VALIDATION_POLICY}\n", encoding="utf-8")
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._has_required_ancillary",
        lambda cube, names: True,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.is_valid_envi_pair",
        lambda img, hdr: img.exists() and hdr.exists(),
    )
    signature, payload = _drone_stage_signature(
        "corrected_envi",
        inputs=[raw_img, raw_hdr],
        configuration={
            "algorithm_version": 2,
            "brdf_kernel_math_version": BRDF_KERNEL_MATH_VERSION,
            "brdf_validation_policy": BRDF_VALIDATION_POLICY,
            "radiometry": cube.radiometry.record(),
            "apply_topo": True,
            "apply_brdf": True,
            "use_ndvi_brdf_bins": False,
            "topo_ready": True,
            "brdf_ready": True,
            "brightness_adjustment": False,
            "cloud_mask": False,
        },
    )
    _write_drone_stage_record(
        corrected_stem.with_name(corrected_stem.name + "__correction.stage.json"),
        signature=signature,
        payload={
            **payload,
            "audit": {
                "topo_applied": True,
                "brdf_applied": True,
                "topo_fallback_due_to_nodata": False,
                "brdf_fallback_due_to_nodata": False,
            },
        },
        outputs=[corrected_stem.with_suffix(".img"), corrected_stem.with_suffix(".hdr")],
    )

    corrected_img, corrected_hdr, audit = apply_drone_corrections(
        cube=cube,
        envi_img=raw_img,
        envi_hdr=raw_hdr,
        corrected_stem=corrected_stem,
        apply_topo=True,
        apply_brdf=True,
        overwrite=False,
    )

    assert corrected_img == corrected_stem.with_suffix(".img")
    assert corrected_hdr == corrected_stem.with_suffix(".hdr")
    assert audit["reused_existing_corrected"] is True
    assert audit["correction_status_source"] == "correction_stage_record"
    assert audit["topo_applied"] is True
    assert audit["brdf_applied"] is True


def test_render_drone_panel_includes_correction_status(tmp_path: Path) -> None:
    raw_base = tmp_path / "SPR1_20230628__envi"
    corrected_base = tmp_path / "SPR1_20230628__corrected"
    wavelengths = [490.0, 560.0, 660.0, 820.0]
    raw = np.full((4, 4, 4), 0.2, dtype=np.float32)
    corrected = raw * np.float32(0.92) + np.float32(0.01)
    _write_envi_pair(raw_base, raw, wavelengths)
    _write_envi_pair(corrected_base, corrected, wavelengths)

    output_png, qa_payload = render_drone_panel(
        raw_path=raw_base.with_suffix(".img"),
        corrected_path=corrected_base.with_suffix(".img"),
        output_png=tmp_path / "SPR1_20230628__qa.png",
        qa_summary={
            "flags": {
                "topo_requested": True,
                "brdf_requested": True,
                "topo_applied": True,
                "brdf_applied": True,
                "reused_existing_corrected": False,
            },
            "correction_status_source": "live_run",
        },
        save_json=True,
    )

    assert output_png.exists()
    assert qa_payload["correction"]["topo_requested"] is True
    assert qa_payload["correction"]["brdf_requested"] is True
    assert qa_payload["correction"]["topo_applied"] is True
    assert qa_payload["correction"]["brdf_applied"] is True
    assert qa_payload["correction"]["status_source"] == "live_run"
    assert qa_payload["correction"]["observed_change"] is True
    assert qa_payload["merged_preview"]["path"] is None
    assert qa_payload["polygon"]["path"] is None

    saved_payload = json.loads(output_png.with_suffix(".json").read_text(encoding="utf-8"))
    assert saved_payload["correction"]["topo_applied"] is True
    assert saved_payload["correction"]["observed_change"] is True


def test_render_drone_panel_logs_sampling_debug_and_writes_debug_payload(
    tmp_path: Path, caplog
) -> None:
    raw_base = tmp_path / "SPR1_20230628__envi"
    corrected_base = tmp_path / "SPR1_20230628__corrected"
    wavelengths = [490.0, 560.0, 660.0, 820.0]
    raw = np.full((4, 4, 4), 0.2, dtype=np.float32)
    corrected = raw.copy()
    corrected[0, :, :] = np.float32(-9999.0)
    corrected[1, 0, 0] = np.float32(0.25)
    corrected[2, 1, 1] = np.float32(1.6)
    _write_envi_pair(raw_base, raw, wavelengths)
    _write_envi_pair(corrected_base, corrected, wavelengths)

    with caplog.at_level("INFO", logger="spectralbridge.qa_plots"):
        _, qa_payload = render_drone_panel(
            raw_path=raw_base.with_suffix(".img"),
            corrected_path=corrected_base.with_suffix(".img"),
            output_png=tmp_path / "SPR1_20230628__qa.png",
            qa_summary={"flags": {}, "correction_status_source": "live_run"},
            save_json=False,
        )

    debug_sampling = qa_payload["debug_sampling"]
    assert debug_sampling["scene_id"] == "SPR1_20230628"
    assert debug_sampling["raw_cube_shape"] == [4, 4, 4]
    assert debug_sampling["corr_cube_shape"] == [4, 4, 4]
    assert debug_sampling["sample_shape"] == [4, 16]
    assert debug_sampling["total_pixels"] == 16
    assert debug_sampling["eligible_pixels_for_sampling"] == 16
    assert debug_sampling["sampled_pixels"] == 16
    assert debug_sampling["min_valid_band_fraction_for_sampling"] == pytest.approx(0.25)
    assert debug_sampling["bands_with_any_sample_support"] == 3
    assert debug_sampling["bands_with_gt10_support"] >= 1
    assert debug_sampling["band_support_pct"]["any"] == pytest.approx(75.0)
    assert debug_sampling["support_wavelength_ranges_nm"]["any"].startswith("560.0-820.0")
    assert debug_sampling["fraction_above_change_threshold"] >= 0.0
    assert "scene_classification" in qa_payload["correction"]
    assert "sample_valid_counts_summary" in qa_payload["correction"]
    assert "polygon parquet rows are not the direct source" in caplog.text
    assert "sampling eligible=" in caplog.text
    assert "sample support counts_per_band=" in caplog.text


def test_render_drone_panel_uses_larger_default_sampling_cap(
    tmp_path: Path, monkeypatch
) -> None:
    raw_path = tmp_path / "SPR1_20230628__envi.img"
    corrected_path = tmp_path / "SPR1_20230628__corrected.img"
    raw_path.write_bytes(b"raw")
    corrected_path.write_bytes(b"corr")

    large_raw = np.full((4, 600, 600), 0.2, dtype=np.float32)
    large_corr = large_raw * np.float32(0.95) + np.float32(0.01)
    wavelengths = np.array([490.0, 560.0, 660.0, 820.0], dtype=np.float32)
    sample_calls: list[int] = []

    monkeypatch.setattr(qa_plots, "hdr_to_dict", lambda path: {"data ignore value": -9999.0})
    monkeypatch.setattr(
        qa_plots,
        "read_envi_cube",
        lambda path, hdr: large_raw if Path(path) == raw_path else large_corr,
    )
    monkeypatch.setattr(
        qa_plots,
        "wavelengths_from_hdr",
        lambda hdr: (wavelengths, "header"),
    )

    def _recording_sample(cube, mask, n_sample):
        sample_calls.append(int(n_sample))
        bands = cube.shape[0]
        return (
            np.full((bands, 8), 0.2, dtype=np.float32),
            np.ones((bands, 8), dtype=bool),
            {
                "total_pixels": int(cube.shape[1] * cube.shape[2]),
                "eligible_pixels_for_sampling": 8,
                "eligible_pixel_pct": 1.0,
                "sampled_pixels": 8,
                "sampled_vs_eligible_pct": 100.0,
                "min_valid_band_fraction_for_sampling": 0.25,
            },
        )

    monkeypatch.setattr(qa_plots, "_deterministic_drone_valid_sample", _recording_sample)

    output_png, _ = render_drone_panel(
        raw_path=raw_path,
        corrected_path=corrected_path,
        output_png=tmp_path / "SPR1_20230628__qa.png",
        qa_summary={"flags": {}, "correction_status_source": "live_run"},
        save_json=False,
    )

    assert output_png.exists()
    assert sample_calls == [250_000, 250_000]


def test_render_drone_panel_honors_safe_sampling_override(
    tmp_path: Path, monkeypatch
) -> None:
    raw_path = tmp_path / "SPR1_20230628__envi.img"
    corrected_path = tmp_path / "SPR1_20230628__corrected.img"
    raw_path.write_bytes(b"raw")
    corrected_path.write_bytes(b"corr")

    large_raw = np.full((4, 600, 600), 0.2, dtype=np.float32)
    large_corr = large_raw.copy()
    wavelengths = np.array([490.0, 560.0, 660.0, 820.0], dtype=np.float32)
    sample_calls: list[int] = []

    monkeypatch.setattr(qa_plots, "hdr_to_dict", lambda path: {"data ignore value": -9999.0})
    monkeypatch.setattr(
        qa_plots,
        "read_envi_cube",
        lambda path, hdr: large_raw if Path(path) == raw_path else large_corr,
    )
    monkeypatch.setattr(
        qa_plots,
        "wavelengths_from_hdr",
        lambda hdr: (wavelengths, "header"),
    )

    def _recording_sample(cube, mask, n_sample):
        sample_calls.append(int(n_sample))
        bands = cube.shape[0]
        return (
            np.full((bands, 8), 0.2, dtype=np.float32),
            np.ones((bands, 8), dtype=bool),
            {
                "total_pixels": int(cube.shape[1] * cube.shape[2]),
                "eligible_pixels_for_sampling": 8,
                "eligible_pixel_pct": 1.0,
                "sampled_pixels": 8,
                "sampled_vs_eligible_pct": 100.0,
                "min_valid_band_fraction_for_sampling": 0.25,
            },
        )

    monkeypatch.setattr(qa_plots, "_deterministic_drone_valid_sample", _recording_sample)

    output_png, _ = render_drone_panel(
        raw_path=raw_path,
        corrected_path=corrected_path,
        output_png=tmp_path / "SPR1_20230628__qa.png",
        qa_summary={"flags": {}, "correction_status_source": "live_run"},
        save_json=False,
        qa_max_samples=12_345,
    )

    assert output_png.exists()
    assert sample_calls == [12_345, 12_345]


def test_drone_scene_classification_detects_effective_noop() -> None:
    wavelengths = np.array([490.0, 560.0, 660.0, 820.0], dtype=np.float32)
    full_diff = np.full((4, 3, 3), 1e-6, dtype=np.float32)
    sample_mask = np.ones((4, 12), dtype=bool)

    diff_summary = _summarize_full_diff(full_diff, wavelengths)
    support_summary = _summarize_sample_support(wavelengths, sample_mask)
    flags = _classify_drone_scene(diff_summary, support_summary)

    assert "effective_noop_correction" in flags
    assert "outlier_dominated_correction" not in flags


def test_drone_scene_classification_detects_outlier_dominated() -> None:
    wavelengths = np.array([490.0, 560.0, 660.0, 820.0], dtype=np.float32)
    full_diff = np.full((4, 8, 8), 0.001, dtype=np.float32)
    full_diff[2, 0, 0] = 20.0
    full_diff[3, 1, 1] = 5.0
    sample_mask = np.ones((4, 200), dtype=bool)

    diff_summary = _summarize_full_diff(full_diff, wavelengths)
    support_summary = _summarize_sample_support(wavelengths, sample_mask)
    flags = _classify_drone_scene(diff_summary, support_summary)

    assert "outlier_dominated_correction" in flags
    assert diff_summary["n_abs_diff_gt_10"] >= 1


def test_drone_support_summary_detects_support_collapse() -> None:
    wavelengths = np.array([490.0, 560.0, 660.0, 820.0], dtype=np.float32)
    sample_mask = np.array(
        [
            [True, False, False, False],
            [False, False, False, False],
            [True, False, False, False],
            [False, False, False, False],
        ],
        dtype=bool,
    )

    support_summary = _summarize_sample_support(wavelengths, sample_mask)
    diff_summary = _summarize_full_diff(np.zeros((4, 2, 2), dtype=np.float32), wavelengths)
    flags = _classify_drone_scene(diff_summary, support_summary)

    assert support_summary["bands_with_any_support"] == 2
    assert support_summary["bands_with_gt10_support"] == 0
    assert "band_support_collapsed" in flags


def test_deterministic_drone_valid_sample_avoids_nodata_edges() -> None:
    cube = np.zeros((4, 8, 8), dtype=np.float32)
    mask = np.zeros((4, 8, 8), dtype=bool)
    mask[:, 2:6, 2:6] = True

    sample_a, sample_mask_a, diagnostics_a = _deterministic_drone_valid_sample(
        cube,
        mask,
        12,
    )
    sample_b, sample_mask_b, diagnostics_b = _deterministic_drone_valid_sample(
        cube,
        mask,
        12,
    )

    assert sample_a.shape == (4, 12)
    assert np.array_equal(sample_a, sample_b)
    assert np.array_equal(sample_mask_a, sample_mask_b)
    assert np.all(sample_mask_a)
    assert diagnostics_a == diagnostics_b
    assert diagnostics_a["total_pixels"] == 64
    assert diagnostics_a["eligible_pixels_for_sampling"] == 16
    assert diagnostics_a["sampled_pixels"] == 12
    assert diagnostics_a["min_valid_band_fraction_for_sampling"] == pytest.approx(0.25)


def test_deterministic_drone_valid_sample_falls_back_to_any_valid_pixel() -> None:
    cube = np.zeros((4, 4, 4), dtype=np.float32)
    mask = np.zeros((4, 4, 4), dtype=bool)
    mask[0, 1, 1] = True
    mask[1, 1, 1] = True

    sample, sample_mask, diagnostics = _deterministic_drone_valid_sample(cube, mask, 4)

    assert sample.shape[1] == 1
    assert sample_mask.shape[1] == 1
    assert diagnostics["eligible_pixels_for_sampling"] == 1
    assert diagnostics["sampled_pixels"] == 1


def test_render_drone_panel_places_invalid_maps_on_bottom_row(
    tmp_path: Path, monkeypatch
) -> None:
    plt = pytest.importorskip("matplotlib.pyplot")

    raw_base = tmp_path / "SPR1_20230628__envi"
    corrected_base = tmp_path / "SPR1_20230628__corrected"
    wavelengths = [490.0, 560.0, 660.0, 820.0]
    raw = np.full((4, 4, 4), 0.2, dtype=np.float32)
    corrected = raw * np.float32(0.92) + np.float32(0.01)
    _write_envi_pair(raw_base, raw, wavelengths)
    _write_envi_pair(corrected_base, corrected, wavelengths)

    captured: dict[str, object] = {}
    original_subplots = qa_plots.plt.subplots

    def _capture_subplots(*args, **kwargs):
        fig, axes = original_subplots(*args, **kwargs)
        captured["fig"] = fig
        captured["axes"] = axes
        return fig, axes

    monkeypatch.setattr(qa_plots.plt, "subplots", _capture_subplots)
    monkeypatch.setattr(qa_plots.plt, "close", lambda fig=None: None)

    output_png, _ = render_drone_panel(
        raw_path=raw_base.with_suffix(".img"),
        corrected_path=corrected_base.with_suffix(".img"),
        output_png=tmp_path / "SPR1_20230628__qa.png",
        qa_summary={"flags": {}, "correction_status_source": "live_run"},
        save_json=False,
    )

    assert output_png.exists()
    axes = captured["axes"]
    assert axes[0, 0].get_title().startswith("Raw Reflectance RGB Preview")
    assert axes[0, 1].get_title() == "Median Spectra And Sampled Pixel Traces"
    assert axes[1, 0].get_title() == "Correction Distribution By Wavelength"
    assert axes[1, 1].get_title() == "Spatial Median Absolute Correction Across Bands"
    assert axes[2, 0].get_title() == "Polygon Overlay On Corrected Raster"
    assert axes[2, 1].get_title() == "Merged Polygon Parquet Preview"
    assert axes[3, 0].get_title() == "Raw Invalid / NoData Band Fraction"
    assert axes[3, 1].get_title() == "Corrected Invalid / NoData Band Fraction"
    assert all(ax.get_title() != "% changed" for ax in captured["fig"].axes)

    plt.close(captured["fig"])


def test_render_drone_merged_preview_prefers_non_nodata_rows(
    tmp_path: Path, monkeypatch
) -> None:
    merged_path = tmp_path / "merged.parquet"
    merged_path.write_text("placeholder", encoding="utf-8")
    df = pd.DataFrame(
        {
            "flight_id": ["SPR1_20230628", "SPR1_20230628"],
            "pixel_id": [1, 2],
            "row": [0, 1],
            "col": [0, 1],
            "corr_b001_wl0440nm": [-9999.0, 0.12],
            "corr_b002_wl0560nm": [-9999.0, 0.23],
            "corr_b003_wl0650nm": [-9999.0, 0.34],
        }
    )
    monkeypatch.setattr(pd, "read_parquet", lambda path: df.copy())

    summary = _render_drone_merged_preview(_FakeAxes(), merged_path, "SPR1_20230628")

    assert summary["rows_total"] == 2
    assert summary["rows_previewed"] == 1
    assert "non-nodata spectral rows" in str(summary["filter_applied"])


def test_render_drone_merged_preview_explains_missing_extraction() -> None:
    fake_ax = _FakeAxes()
    summary = _render_drone_merged_preview(
        fake_ax,
        None,
        "SPR1_20230628",
        qa_summary={"status": "success_qa_only_no_polygon_overlap"},
    )

    assert summary["path"] is None


def test_render_drone_merged_preview_prioritizes_rightmost_columns(
    tmp_path: Path, monkeypatch
) -> None:
    merged_path = tmp_path / "merged.parquet"
    merged_path.write_text("placeholder", encoding="utf-8")
    df = pd.DataFrame(
        {
            "flight_id": ["SPR1_20230628"],
            "pixel_id": [1],
            "row": [0],
            "col": [1],
            "x": [100.0],
            "y": [200.0],
            "left_a": [10.0],
            "left_b": [20.0],
            "corr_b001_wl0440nm": [0.12],
            "corr_b002_wl0560nm": [0.23],
            "corr_b003_wl0650nm": [0.34],
            "corr_b004_wl0862nm": [0.45],
        }
    )
    monkeypatch.setattr(pd, "read_parquet", lambda path: df.copy())

    summary = _render_drone_merged_preview(_FakeAxes(), merged_path, "SPR1_20230628")

    assert summary["rows_previewed"] == 1
    assert "pixel_id" in summary["columns_previewed"]
    assert "row" in summary["columns_previewed"]
    assert "col" in summary["columns_previewed"]
    assert "corr_b004_wl0862nm" in summary["columns_previewed"]
    assert "corr_b003_wl0650nm" in summary["columns_previewed"]


def test_render_drone_band_fidelity_suppresses_display_spikes() -> None:
    plt = pytest.importorskip("matplotlib.pyplot")

    fig, ax = plt.subplots()
    try:
        wavelengths = np.array([440.0, 560.0, 650.0, 862.0], dtype=np.float32)
        raw = np.array([110.0, 260.0, 180.0, 950.0], dtype=np.float32)
        corrected = np.array([112.0, 255.0, 15000.0, 960.0], dtype=np.float32)

        _render_drone_band_fidelity(ax, wavelengths, raw, corrected, band_map=None)

        _, ymax = ax.get_ylim()
        assert ymax < 2_000.0
    finally:
        plt.close(fig)


def test_render_drone_band_fidelity_adds_sampled_traces() -> None:
    plt = pytest.importorskip("matplotlib.pyplot")

    wavelengths = np.array([440.0, 560.0, 650.0, 862.0], dtype=np.float32)
    raw = np.array([0.10, 0.20, 0.30, 0.40], dtype=np.float32)
    corrected = np.array([0.11, 0.19, 0.31, 0.39], dtype=np.float32)
    raw_sample = np.array(
        [
            [0.08, 0.12, -9999.0],
            [0.18, 0.22, 0.21],
            [0.28, 0.33, 0.29],
            [0.38, 0.42, 0.41],
        ],
        dtype=np.float32,
    )
    corr_sample = raw_sample + np.array([[0.01], [-0.01], [0.02], [-0.02]], dtype=np.float32)
    sample_mask = np.array(
        [
            [True, True, False],
            [True, True, True],
            [True, True, True],
            [True, True, True],
        ],
        dtype=bool,
    )

    fig_plain, ax_plain = plt.subplots()
    fig_cloud, ax_cloud = plt.subplots()
    try:
        _render_drone_band_fidelity(ax_plain, wavelengths, raw, corrected, band_map=None)
        _render_drone_band_fidelity(
            ax_cloud,
            wavelengths,
            raw,
            corrected,
            band_map=None,
            raw_sample=raw_sample,
            corr_sample=corr_sample,
            sample_mask=sample_mask,
            max_traces=3,
        )

        assert len(ax_cloud.lines) > len(ax_plain.lines)
        assert len(ax_plain.lines) == 2
        assert len(ax_cloud.lines) >= 4
    finally:
        plt.close(fig_plain)
        plt.close(fig_cloud)


def test_correction_report_and_delta_render_handle_distribution_stats() -> None:
    plt = pytest.importorskip("matplotlib.pyplot")

    raw_sample = np.array(
        [
            [0.10, 0.20, -9999.0, 0.40],
            [0.20, 0.30, 0.40, 0.50],
            [0.30, 0.40, 0.50, 2000.0],
        ],
        dtype=np.float32,
    )
    corr_sample = np.array(
        [
            [0.12, 0.18, 0.50, 0.41],
            [0.19, 0.28, 0.45, 0.48],
            [0.36, 0.35, 0.55, -9999.0],
        ],
        dtype=np.float32,
    )
    sample_mask = np.array(
        [
            [True, True, True, True],
            [True, True, True, True],
            [True, True, True, True],
        ],
        dtype=bool,
    )

    report = _correction_report(raw_sample, corr_sample, sample_mask)

    assert len(report.delta_q10) == 3
    assert len(report.delta_q25) == 3
    assert len(report.delta_q75) == 3
    assert len(report.delta_q90) == 3
    assert len(report.delta_abs_median) == 3
    assert all(np.isfinite(np.array(report.delta_abs_median, dtype=float)))

    fig, ax = plt.subplots()
    try:
        _render_delta(ax, np.array([440.0, 560.0, 650.0], dtype=np.float32), report)
        assert len(ax.lines) >= 3
        assert len(ax.collections) >= 2
    finally:
        plt.close(fig)


def test_render_drone_correction_magnitude_returns_richer_spatial_summary() -> None:
    plt = pytest.importorskip("matplotlib.pyplot")

    raw_cube = np.array(
        [
            [[0.10, 0.10], [0.10, -9999.0]],
            [[0.20, 0.20], [0.20, -9999.0]],
            [[0.30, 0.30], [0.30, -9999.0]],
        ],
        dtype=np.float32,
    )
    corr_cube = np.array(
        [
            [[0.12, 0.11], [0.09, -9999.0]],
            [[0.24, 0.19], [0.23, -9999.0]],
            [[0.34, 0.27], [0.31, -9999.0]],
        ],
        dtype=np.float32,
    )
    valid_mask = (raw_cube > -9990.0) & (corr_cube > -9990.0)
    full_diff = np.where(valid_mask, corr_cube - raw_cube, np.nan)

    fig, ax = plt.subplots()
    try:
        summary = _render_drone_correction_magnitude(
            ax,
            full_diff,
            {"scene_classification": ["outlier_dominated_correction"]},
        )
    finally:
        plt.close(fig)

    assert summary["spatial_abs_delta_median"] >= 0.0
    assert np.isfinite(summary["spatial_abs_delta_p95"])
    assert np.isfinite(summary["spatial_abs_delta_p90"])
    assert np.isfinite(summary["spatial_abs_delta_max"])
    assert np.isfinite(summary["pixels_above_change_threshold_pct"])
    assert np.isfinite(summary["spatial_changed_frac_median"])
    assert np.isfinite(summary["median_valid_bands_per_pixel"])
    assert summary["change_threshold"] > 0.0


def test_export_csv_copy_from_parquet_writes_csv_sidecar(tmp_path: Path) -> None:
    parquet_path = tmp_path / "demo.parquet"
    csv_path = tmp_path / "demo.csv"
    con = duckdb.connect()
    try:
        con.execute(
            "COPY (SELECT * FROM (VALUES "
            "(1, 0.1, 'a'), "
            "(2, 0.2, 'b')) AS t(pixel_id, band_1, label)) "
            "TO ? (FORMAT PARQUET)",
            [str(parquet_path)],
        )
    finally:
        con.close()

    written_csv = _export_csv_copy_from_parquet(parquet_path, overwrite=True)

    assert written_csv == csv_path
    assert csv_path.exists()
    round_trip = pd.read_csv(csv_path)
    assert round_trip["pixel_id"].tolist() == [1, 2]
    assert round_trip["label"].tolist() == ["a", "b"]


def test_enrich_drone_polygon_parquet_with_index_duplicates_polygon_metadata(
    tmp_path: Path,
) -> None:
    polygon_parquet = tmp_path / "pixels.parquet"
    polygon_index = tmp_path / "index.parquet"

    con = duckdb.connect()
    try:
        con.execute(
            "COPY (SELECT * FROM (VALUES "
            "(1001, 10.0, 20.0), "
            "(1002, 11.0, 21.0)) AS t(pixel_id, raw_b001_wl0444nm, raw_b002_wl0560nm)) "
            "TO ? (FORMAT PARQUET)",
            [str(polygon_parquet)],
        )
        con.execute(
            "COPY (SELECT * FROM (VALUES "
            "(1001, 7, 'PIPO', 'tree_a'), "
            "(1002, 7, 'PIPO', 'tree_a')) AS t(pixel_id, polygon_id, species, stem_tag)) "
            "TO ? (FORMAT PARQUET)",
            [str(polygon_index)],
        )
    finally:
        con.close()

    import pyarrow.parquet as pq
    t = pq.read_table(polygon_parquet)
    pq.write_table(t.replace_schema_metadata({**(t.schema.metadata or {}), b"spectralbridge.reflectance_units":b"physical_reflectance_v1"}), polygon_parquet)
    enriched = _enrich_drone_polygon_parquet_with_index(
        polygon_parquet,
        polygon_index,
    )

    con = duckdb.connect()
    try:
        df = con.execute("SELECT * FROM read_parquet(?)", [str(enriched)]).df()
    finally:
        con.close()
    assert "polygon_id" in df.columns
    assert "species" in df.columns
    assert "stem_tag" in df.columns
    assert df["polygon_id"].tolist() == [7, 7]
    assert df["species"].tolist() == ["PIPO", "PIPO"]
    assert df["stem_tag"].tolist() == ["tree_a", "tree_a"]
    assert df["raw_b001_wl0444nm"].tolist() == [10.0, 11.0]


def test_run_drone_pipeline_with_polygons_and_merge(
    tmp_path: Path, monkeypatch
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    h5_a = (
        input_dir
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_b = (
        input_dir
        / "SPR2-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_a.parent.mkdir(parents=True, exist_ok=True)
    h5_b.parent.mkdir(parents=True, exist_ok=True)
    h5_a.write_bytes(b"a")
    h5_b.write_bytes(b"b")
    polygon_path = tmp_path / "plots.geojson"
    polygon_path.write_text("{}", encoding="utf-8")

    _patch_basic_drone_runtime(monkeypatch)

    def _fake_build_index(**kwargs):
        path = kwargs["output_path"]
        path.write_text("index", encoding="utf-8")
        return path

    def _fake_extract(
        envi_img, envi_hdr, polygon_index_path, output_parquet_path, overwrite=False
    ):
        output_parquet_path.write_text(output_parquet_path.stem, encoding="utf-8")
        return output_parquet_path

    def _fake_merge(outputs, output_path, overwrite=False):
        output_path.write_text("\n".join(outputs), encoding="utf-8")
        return output_path

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._build_polygon_pixel_index_for_raster",
        _fake_build_index,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.extract_polygon_parquet_from_envi",
        _fake_extract,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._merge_drone_polygon_outputs", _fake_merge
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._enrich_drone_polygon_parquet_with_index",
        _fake_polygon_enrichment,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._export_csv_copy_from_parquet",
        _fake_csv_export,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.collect_drone_spatial_diagnostics",
        lambda *, raster_img, polygons_path: {
            "raster_crs": "EPSG:32613",
            "polygon_crs": "EPSG:4326",
            "polygon_reprojected": True,
            "bounds_overlap_after_reproject": True,
            "intersecting_polygon_count": 1,
            "raster_bounds": [0.0, 0.0, 10.0, 10.0],
        },
    )

    def _fake_overlay_plot(**kwargs):
        output_path = Path(kwargs["output_path"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"png")
        return output_path

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.save_drone_overlay_debug_plot",
        _fake_overlay_plot,
    )
    results = run_drone_pipeline(
        input_dir,
        polygon_path=polygon_path,
        output_dir=tmp_path / "out",
        apply_topo=False,
        merge_extractions=True,
        raise_on_incomplete=False,
    )

    assert len(results["processed"]) == 2
    assert len(results["outputs"]) == 2
    assert results["merged"] == str(tmp_path / "out" / "drone_merged.parquet")
    assert results["merged_csv"] == str(tmp_path / "out" / "drone_merged.csv")
    assert Path(results["merged"]).exists()
    assert Path(results["merged_csv"]).exists()
    qa_files = results["qa_summary"]["files"]
    assert {entry["polygon_filename"] for entry in qa_files} == {
        "SPR1_20230628__polygons.parquet",
        "SPR2_20230628__polygons.parquet",
    }
    assert {entry["polygon_csv_filename"] for entry in qa_files} == {
        "SPR1_20230628__polygons.csv",
        "SPR2_20230628__polygons.csv",
    }
    assert {entry["merged_filename"] for entry in qa_files} == {"drone_merged.parquet"}
    assert {entry["merged_csv_filename"] for entry in qa_files} == {"drone_merged.csv"}
    assert {entry["qa_plot_filename"] for entry in qa_files} == {
        "SPR1_20230628__qa.png",
        "SPR2_20230628__qa.png",
    }
    assert {Path(entry["flight_dir"]).name for entry in qa_files} == {
        "SPR1_20230628",
        "SPR2_20230628",
    }
    assert {entry["status"] for entry in qa_files} == {"success_extracted"}


def test_run_drone_pipeline_still_renders_qa_when_csv_export_fails(
    tmp_path: Path, monkeypatch
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    h5_path = (
        input_dir
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"a")
    polygon_path = tmp_path / "plots.geojson"
    polygon_path.write_text("{}", encoding="utf-8")

    _patch_basic_drone_runtime(monkeypatch)

    def _fake_build_index(**kwargs):
        path = kwargs["output_path"]
        path.write_text("index", encoding="utf-8")
        return path

    def _fake_extract(
        envi_img, envi_hdr, polygon_index_path, output_parquet_path, overwrite=False
    ):
        output_parquet_path.write_text(output_parquet_path.stem, encoding="utf-8")
        return output_parquet_path

    def _fake_merge(outputs, output_path, overwrite=False):
        output_path.write_text("\n".join(outputs), encoding="utf-8")
        return output_path

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._build_polygon_pixel_index_for_raster",
        _fake_build_index,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.extract_polygon_parquet_from_envi",
        _fake_extract,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._merge_drone_polygon_outputs", _fake_merge
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._enrich_drone_polygon_parquet_with_index",
        _fake_polygon_enrichment,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._export_csv_copy_from_parquet",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("csv export boom")),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.collect_drone_spatial_diagnostics",
        lambda *, raster_img, polygons_path: {
            "raster_crs": "EPSG:32613",
            "polygon_crs": "EPSG:4326",
            "polygon_reprojected": True,
            "bounds_overlap_after_reproject": True,
            "intersecting_polygon_count": 1,
            "raster_bounds": [0.0, 0.0, 10.0, 10.0],
        },
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.save_drone_overlay_debug_plot",
        lambda **kwargs: Path(kwargs["output_path"]).write_bytes(b"png")
        or Path(kwargs["output_path"]),
    )

    results = run_drone_pipeline(
        input_dir,
        polygon_path=polygon_path,
        output_dir=tmp_path / "out",
        apply_topo=False,
        merge_extractions=True,
    )

    assert results["processed"] == [str(h5_path)]
    assert results["failed"] == []
    assert results["merged"] == str(tmp_path / "out" / "drone_merged.parquet")
    assert results["merged_csv"] is None
    file_summary = results["qa_summary"]["files"][0]
    assert file_summary["status"] == "success_extracted"
    assert file_summary["polygon_csv_filename"] is None
    assert file_summary["polygon_csv_error"] == "csv export boom"
    assert file_summary["merged_csv_filename"] is None
    assert file_summary["merged_csv_error"] == "csv export boom"
    assert Path(file_summary["qa_plot_path"]).exists()
    assert Path(file_summary["qa_json_path"]).exists()


def test_collect_drone_spatial_diagnostics_records_raster_and_polygon_metadata(
    tmp_path: Path,
) -> None:
    raster_path = _write_test_raster(tmp_path / "flight.tif")
    polygon_path = _write_test_polygons(
        tmp_path / "plots.geojson",
        crs="EPSG:32613",
        polygons=[
            Polygon(
                [
                    (500005.0, 4099995.0),
                    (500020.0, 4099995.0),
                    (500020.0, 4099980.0),
                    (500005.0, 4099980.0),
                ]
            )
        ],
    )

    diagnostics = collect_drone_spatial_diagnostics(
        raster_img=raster_path,
        polygons_path=polygon_path,
    )

    assert diagnostics["raster_path"] == str(raster_path)
    assert diagnostics["raster_crs"] == "EPSG:32613"
    assert diagnostics["raster_bounds"] == [
        500000.0,
        4099960.0,
        500040.0,
        4100000.0,
    ]
    assert diagnostics["raster_transform"] == [
        10.0,
        0.0,
        500000.0,
        0.0,
        -10.0,
        4100000.0,
    ]
    assert diagnostics["raster_nodata"] == pytest.approx(-9999.0)
    assert diagnostics["polygon_crs"] == "EPSG:32613"
    assert diagnostics["polygon_count"] == 1
    assert diagnostics["polygon_total_bounds"] == [
        500005.0,
        4099980.0,
        500020.0,
        4099995.0,
    ]
    assert diagnostics["bounds_overlap_after_reproject"] is True
    assert diagnostics["intersecting_polygon_count"] == 1


def test_collect_drone_spatial_diagnostics_reprojects_before_overlap_check(
    tmp_path: Path,
) -> None:
    raster_path = _write_test_raster(tmp_path / "flight.tif")
    polygon_path = _write_test_polygons(
        tmp_path / "plots.geojson",
        crs="EPSG:4326",
        polygons=[
            Polygon(
                [
                    (-105.00001, 37.04618),
                    (-104.99990, 37.04618),
                    (-104.99990, 37.04605),
                    (-105.00001, 37.04605),
                ]
            )
        ],
    )

    diagnostics = collect_drone_spatial_diagnostics(
        raster_img=raster_path,
        polygons_path=polygon_path,
    )

    assert diagnostics["polygon_crs"] == "EPSG:4326"
    assert diagnostics["polygon_reprojected"] is True
    assert diagnostics["reprojected_polygon_crs"] == "EPSG:32613"
    assert diagnostics["polygon_total_bounds"] != diagnostics["reprojected_polygon_total_bounds"]
    assert diagnostics["bounds_overlap_after_reproject"] is True
    assert diagnostics["intersecting_polygon_count"] == 1


def test_save_drone_overlay_debug_plot_writes_png(tmp_path: Path) -> None:
    polygon_path = _write_test_polygons(
        tmp_path / "plots.geojson",
        crs="EPSG:32613",
        polygons=[
            Polygon(
                [
                    (500005.0, 4099995.0),
                    (500020.0, 4099995.0),
                    (500020.0, 4099980.0),
                    (500005.0, 4099980.0),
                ]
            )
        ],
    )
    output_path = tmp_path / "overlay.png"

    written = save_drone_overlay_debug_plot(
        polygons_path=polygon_path,
        raster_bounds=[500000.0, 4099960.0, 500040.0, 4100000.0],
        raster_crs="EPSG:32613",
        output_path=output_path,
    )

    assert written == output_path
    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_prepare_drone_h5_working_copy_patches_only_working_copy(tmp_path: Path) -> None:
    source_h5 = tmp_path / "source.h5"
    working_h5 = tmp_path / "prepared" / "source__working.h5"

    with h5py.File(source_h5, "w") as h5_file:
        dataset = h5_file.create_group("NIWO").create_group("Reflectance").create_dataset(
            "Reflectance_Data",
            data=[[[0.1, 0.2]]],
        )
        assert "Data_Ignore_Value" not in dataset.attrs

    prepared_path, patched = _prepare_drone_h5_working_copy(
        source_h5,
        working_path=working_h5,
    )

    assert prepared_path == working_h5
    assert patched is True
    assert prepared_path.exists()

    with h5py.File(source_h5, "r") as h5_file:
        source_attrs = h5_file["NIWO/Reflectance/Reflectance_Data"].attrs
        assert "Data_Ignore_Value" not in source_attrs
        assert "_FillValue" not in source_attrs

    with h5py.File(prepared_path, "r") as h5_file:
        attrs = h5_file["NIWO/Reflectance/Reflectance_Data"].attrs
        assert float(attrs["Data_Ignore_Value"]) == pytest.approx(-9999.0)
        assert float(attrs["_FillValue"]) == pytest.approx(-9999.0)
        assert float(attrs["NoData"]) == pytest.approx(-9999.0)
        assert float(attrs["no_data"]) == pytest.approx(-9999.0)
        assert float(attrs["nodata"]) == pytest.approx(-9999.0)


def _write_legacy_solar_drone_h5(
    path: Path,
    *,
    include_solar: bool = True,
    solar_zenith: float = 30.0,
    solar_azimuth: float = 175.0,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    wavelengths = np.array(
        [444, 475, 531, 560, 650, 668, 705, 717, 740, 862],
        dtype=np.float32,
    )
    with h5py.File(path, "w") as h5_file:
        reflectance = h5_file.create_group("NIWO").create_group("Reflectance")
        dataset = reflectance.create_dataset(
            "Reflectance_Data",
            data=np.full((4, 4, 10), 300.0, dtype=np.float32),
        )
        dataset.attrs["Data_Ignore_Value"] = np.float32(-9999.0)
        dataset.attrs["spectralbridge_radiometry"] = json.dumps({"scale":1.,"offset":0.,"status":"VALID","provenance":"Synthetic solar fixture"})
        metadata = reflectance.create_group("Metadata")
        spectral = metadata.create_group("Spectral_Data")
        wavelength_ds = spectral.create_dataset("Wavelength", data=wavelengths)
        wavelength_ds.attrs["Units"] = "Nanometers"
        spectral.create_dataset("FWHM", data=np.full(10, 10, dtype=np.float32))
        coords = metadata.create_group("Coordinate_System")
        coords.create_dataset(
            "Map_Info",
            data=np.array(
                ["UTM", "1", "1", "500000", "4100000", "20", "20", "13", "North", "WGS-84"],
                dtype="S",
            ),
        )
        coords.create_dataset("Coordinate_System_String", data=np.bytes_("EPSG:32613"))
        ancillary = metadata.create_group("Ancillary_Imagery")
        for name, value in (
            ("Slope", 5.0),
            ("Aspect", 180.0),
            ("Sensor_Zenith_Angle", 2.0),
            ("Sensor_Azimuth_Angle", 180.0),
        ):
            ancillary.create_dataset(name, data=np.full((4, 4), value, dtype=np.float32))
        if include_solar:
            ancillary.create_dataset(
                "to-sun_Zenith_Angle",
                data=np.full((4, 4), solar_zenith, dtype=np.float32),
            )
            ancillary.create_dataset(
                "to-sun_Azimuth_Angle",
                data=np.full((4, 4), solar_azimuth, dtype=np.float32),
            )
    return path


def test_legacy_h5_solar_arrays_survive_working_copy_and_restart(tmp_path: Path) -> None:
    source = _write_legacy_solar_drone_h5(tmp_path / "source.h5")
    working = tmp_path / "flight" / "flight__working.h5"
    first, _ = _prepare_drone_source_working_h5(
        source, source_type="h5", working_path=working
    )
    assert first == working
    summary = summarize_drone_h5_solar_geometry(working)
    assert summary["solar_geometry_source"] == "raster"
    assert summary["solar_zenith_mean"] == pytest.approx(30.0)
    assert summary["solar_azimuth_mean"] == pytest.approx(175.0)
    np.testing.assert_allclose(
        NeonCube(working).get_ancillary("solar_zn", radians=False),
        np.full((4, 4), 30.0),
    )
    with h5py.File(source, "r") as h5_file:
        assert "Solar_Zenith_Angle" not in h5_file["NIWO/Reflectance/Metadata"]
    with h5py.File(working, "r+") as h5_file:
        del h5_file["NIWO/Reflectance/Metadata/Solar_Zenith_Angle"]
        del h5_file["NIWO/Reflectance/Metadata/Solar_Azimuth_Angle"]
    second, _ = _prepare_drone_source_working_h5(
        source, source_type="h5", working_path=working
    )
    assert second == working
    assert summarize_drone_h5_solar_geometry(working)["solar_zenith_mean"] == pytest.approx(30.0)


def test_legacy_h5_solar_is_repaired_only_in_signed_working_copy(
    tmp_path: Path,
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "JC1-07-11-23-ExportPackage" / "source.h5",
        solar_zenith=89.56,
        solar_azimuth=60.23,
    )
    source_before = source.read_bytes()
    working = tmp_path / "out" / "JC1_20230711" / "JC1_20230711__working.h5"
    acquired = datetime(2023, 7, 11, 21, 24, 34, tzinfo=timezone.utc)

    prepared, _ = _prepare_drone_source_working_h5(
        source,
        source_type="h5",
        working_path=working,
        acquisition_datetime=acquired,
        acquisition_timezone="UTC",
        acquisition_datetime_source="drone_manifest",
        repair_solar_geometry=True,
        require_solar_geometry=True,
    )

    assert source.read_bytes() == source_before
    summary = summarize_drone_h5_solar_geometry(prepared)
    validation = summary["solar_geometry_validation"]
    assert validation["solar_geometry_validation_status"] == "REPAIR_REQUIRED"
    assert validation["solar_geometry_repaired"] is True
    assert validation["geometry_actually_used"] == "manifest_computed_repair"
    assert validation["embedded_solar_zenith_summary"]["mean"] == pytest.approx(89.56)
    assert validation["embedded_solar_azimuth_summary"]["mean"] == pytest.approx(60.23)
    expected = _expected_h5_scene_center_solar(
        prepared,
        acquisition_datetime=acquired,
    )
    assert summary["solar_zenith_mean"] == pytest.approx(
        expected["expected_solar_zenith"], abs=0.1
    )
    assert summary["solar_azimuth_mean"] == pytest.approx(
        expected["expected_solar_azimuth"], abs=0.1
    )
    stage = json.loads(working.with_suffix(".stage.json").read_text(encoding="utf-8"))
    assert stage["configuration"]["acquisition_timezone"] == "UTC"
    assert stage["configuration"]["solar_repair_algorithm_version"] == 1


def test_changed_acquisition_metadata_invalidates_working_h5_stage(
    tmp_path: Path,
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "source.h5",
        solar_zenith=89.56,
        solar_azimuth=60.23,
    )
    working = tmp_path / "out" / "flight__working.h5"
    first_time = datetime(2023, 7, 11, 20, 0, tzinfo=timezone.utc)
    second_time = datetime(2023, 7, 11, 21, 0, tzinfo=timezone.utc)

    _prepare_drone_source_working_h5(
        source,
        source_type="h5",
        working_path=working,
        acquisition_datetime=first_time,
        acquisition_timezone="UTC",
        acquisition_datetime_source="drone_manifest",
        repair_solar_geometry=True,
        require_solar_geometry=True,
    )
    stage_path = working.with_suffix(".stage.json")
    first_stage = json.loads(stage_path.read_text(encoding="utf-8"))

    _prepare_drone_source_working_h5(
        source,
        source_type="h5",
        working_path=working,
        acquisition_datetime=second_time,
        acquisition_timezone="UTC",
        acquisition_datetime_source="drone_manifest",
        repair_solar_geometry=True,
        require_solar_geometry=True,
    )
    second_stage = json.loads(stage_path.read_text(encoding="utf-8"))
    validation = second_stage["solar_geometry_validation"]

    assert first_stage["stage_signature_sha256"] != second_stage["stage_signature_sha256"]
    assert validation["acquisition_datetime_used"] == second_time.isoformat()
    assert validation["solar_geometry_repaired"] is True


def test_working_h5_cannot_become_its_own_authoritative_source(
    tmp_path: Path,
) -> None:
    working = _write_legacy_solar_drone_h5(tmp_path / "flight__working.h5")

    with pytest.raises(ValueError, match="cannot be used as authoritative"):
        _prepare_drone_source_working_h5(
            working,
            source_type="h5",
            working_path=working,
        )


def test_legacy_h5_solar_repair_refuses_naive_time_without_timezone(
    tmp_path: Path,
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "JC1-07-11-23-ExportPackage" / "source.h5",
        solar_zenith=89.56,
        solar_azimuth=60.23,
    )
    working = tmp_path / "out" / "JC1_20230711__working.h5"

    prepared, _ = _prepare_drone_source_working_h5(
        source,
        source_type="h5",
        working_path=working,
        acquisition_datetime=datetime(2023, 7, 11, 21, 24, 34),
        acquisition_timezone=None,
        acquisition_datetime_source="drone_manifest",
        repair_solar_geometry=True,
        require_solar_geometry=True,
    )

    validation = summarize_drone_h5_solar_geometry(prepared)[
        "solar_geometry_validation"
    ]
    assert validation["solar_geometry_validation_status"] == "AMBIGUOUS"
    assert validation["blocking_reason_code"] == "missing_acquisition_timezone"
    assert validation["solar_geometry_repaired"] is False


def test_required_drone_output_contract_includes_native_translation_and_full_library(
    tmp_path: Path,
) -> None:
    paths = build_drone_output_paths(tmp_path, flight_stem="flight")
    requirements = required_drone_outputs(
        paths,
        extraction_mode="full",
        translation_targets=("Landsat_8_OLI", "Landsat_9_OLI-2"),
    )
    names = {requirement.name for requirement in requirements}
    assert {"working_h5", "envi", "corrected_native", "full_library", "flight_qa"} <= names
    assert "translated_Landsat_8_OLI" in names
    assert "translated_Landsat_9_OLI-2" in names
    assert "translated_library_Landsat_8_OLI" in names
    assert "translated_library_Landsat_9_OLI-2" in names


def test_h5_missing_solar_and_manifest_time_is_scientifically_blocked(
    tmp_path: Path,
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "UNKNOWN-06-28-23-ExportPackage" / "source.h5",
        include_solar=False,
    )
    output = tmp_path / "out"
    with pytest.raises(DronePipelineIncompleteError) as captured:
        run_drone_pipeline(
            source,
            output_dir=output,
            apply_topo=True,
            apply_brdf=True,
            extraction_mode="full",
            require_solar_geometry=True,
        )
    result = captured.value.results
    assert result["status"] == "incomplete"
    assert result["processed"] == []
    assert result["failed"] == []
    assert len(result["blocked"]) == 1
    paths = build_drone_output_paths(output, flight_stem="UNKNOWN_20230628")
    assert paths["working_h5"].is_file()
    assert paths["identity_manifest"].is_file()
    assert not paths["envi_stem"].with_suffix(".img").exists()
    assert not paths["full_parquet"].exists()
    assert result["qa_summary"]["success_count"] == 0


def test_h5_resume_completes_correction_all_translations_and_full_extraction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "SPR1-06-28-23-ExportPackage" / "source.h5"
    )
    output = source.parent / "out"
    drone_module = import_module("spectralbridge.pipelines.drone")
    real_export = drone_module.export_h5_to_envi

    def interrupted_export(*args, **kwargs):
        raise RuntimeError("simulated interruption after working H5")

    monkeypatch.setattr(drone_module, "export_h5_to_envi", interrupted_export)
    with pytest.raises(DronePipelineIncompleteError):
        run_drone_pipeline(
            source,
            output_dir=output,
            apply_topo=True,
            apply_brdf=True,
            apply_translation=True,
            extraction_mode="full",
            parquet_chunk_size=2,
        )
    paths = build_drone_output_paths(output, flight_stem="SPR1_20230628")
    working_mtime = paths["working_h5"].stat().st_mtime_ns
    monkeypatch.setattr(drone_module, "export_h5_to_envi", real_export)
    monkeypatch.setattr(
        drone_module,
        "fit_and_save_brdf_model",
        lambda cube, output_dir, **kwargs: _validated_model_double(output_dir),
    )
    monkeypatch.setattr(
        drone_module,
        "apply_topo_correct",
        lambda cube, chunk, ys, ye, xs, xe: np.asarray(chunk, dtype=np.float32),
    )
    monkeypatch.setattr(
        drone_module,
        "apply_brdf_correct",
        lambda cube, chunk, ys, ye, xs, xe, **kwargs: np.asarray(chunk, dtype=np.float32),
    )

    from dataclasses import replace
    from spectralbridge.drone_translation import load_drone_translation_plans
    monkeypatch.setattr(drone_module, "load_drone_translation_plans", lambda *a, **kw: [replace(p,
        reflectance_units="physical_reflectance_v1", coefficient_set_version=None,
        bands=tuple(replace(b, slope=1., intercept=0., x_mean=None, coefficient_set_version=None) for b in p.bands))
        for p in load_drone_translation_plans(*a, **kw)])
    result = run_drone_pipeline(
        source,
        output_dir=output,
        apply_topo=True,
        apply_brdf=True,
        apply_translation=True,
        extraction_mode="full",
        parquet_chunk_size=2,
    )
    assert result["status"] == "complete"
    assert result["failed"] == []
    assert result["processed"] == [str(source)]
    assert paths["working_h5"].stat().st_mtime_ns == working_mtime
    assert paths["envi_stem"].with_suffix(".img").is_file()
    assert paths["corrected_stem"].with_suffix(".img").is_file()
    assert hdr_to_dict(paths["corrected_stem"].with_suffix(".hdr"))["brdf kernel math version"] == BRDF_KERNEL_MATH_VERSION
    assert paths["full_parquet"].is_file()
    assert len(result["translation_outputs"]) == 4
    assert len(result["matched_source_outputs"]) == 2
    assert len(result["translated_libraries"]) == 4
    assert all(Path(path).is_file() for path in result["translated_libraries"])
    assert result["merged"] is None
    assert result["translated_merged"] is None
    audit = result["qa_summary"]["files"][0]
    assert audit["flags"]["topo_applied"] is True
    assert audit["flags"]["brdf_applied"] is True
    assert audit["solar_geometry_consistency"]["solar_geometry_consistency_status"] == "PASS"
    assert audit["solar_geometry_validation"]["correction_eligible"] is True
    assert paths["identity_manifest"].is_file()
    assert len(audit["expected_translation_sensors"]) == 4
    assert audit.get("missing_required_outputs") is None
    bulk_validation = validate_bulk_ready_flightline(paths["flight_dir"])
    assert bulk_validation.bulk_ready is True
    assert bulk_validation.accepted_count == 1
    assert bulk_validation.canonical_flightline_id == "SPR1_20230628"
    reusable = [
        paths["working_h5"],
        paths["envi_stem"].with_suffix(".img"),
        paths["corrected_stem"].with_suffix(".img"),
        paths["full_parquet"],
        *(Path(path) for path in result["translation_outputs"]),
        *(Path(path) for path in result["translated_libraries"]),
    ]
    mtimes = {path: path.stat().st_mtime_ns for path in reusable}

    source_based_resume = run_drone_pipeline(
        source,
        output_dir=output,
        apply_topo=True,
        apply_brdf=True,
        apply_translation=True,
        extraction_mode="full",
        parquet_chunk_size=2,
    )
    assert source_based_resume["status"] == "complete"
    assert paths["working_h5"].stat().st_mtime_ns == working_mtime
    assert {path: path.stat().st_mtime_ns for path in reusable} == mtimes

    target_img = Path(result["translation_outputs"][0])
    real_render = qa_plots.render_drone_panel

    def render_then_remove_target(**kwargs):
        rendered = real_render(**kwargs)
        target_img.unlink()
        return rendered

    monkeypatch.setattr(qa_plots, "render_drone_panel", render_then_remove_target)
    with pytest.raises(DronePipelineIncompleteError) as captured:
        run_drone_pipeline(
            source,
            output_dir=output,
            apply_topo=True,
            apply_brdf=True,
            apply_translation=True,
            extraction_mode="full",
            parquet_chunk_size=2,
        )
    assert any(
        "translated_" in missing and str(target_img) in missing
        for missing in captured.value.results["qa_summary"]["files"][0]["missing_required_outputs"]
    )
    monkeypatch.setattr(qa_plots, "render_drone_panel", real_render)
    recovered = run_drone_pipeline(
        source,
        output_dir=output,
        apply_topo=True,
        apply_brdf=True,
        apply_translation=True,
        extraction_mode="full",
        parquet_chunk_size=2,
    )
    assert recovered["status"] == "complete"
    assert target_img.is_file()
    assert paths["working_h5"].stat().st_mtime_ns == working_mtime


def test_full_library_removed_after_qa_is_not_counted_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "SPR1-06-28-23-ExportPackage" / "source.h5"
    )
    output = tmp_path / "out"
    paths = build_drone_output_paths(output, flight_stem="SPR1_20230628")
    real_render = qa_plots.render_drone_panel

    def render_then_remove_library(**kwargs):
        rendered = real_render(**kwargs)
        paths["full_parquet"].unlink()
        return rendered

    monkeypatch.setattr(qa_plots, "render_drone_panel", render_then_remove_library)
    with pytest.raises(DronePipelineIncompleteError) as captured:
        run_drone_pipeline(
            source,
            output_dir=output,
            apply_topo=False,
            apply_brdf=False,
            extraction_mode="full",
            parquet_chunk_size=2,
        )
    result = captured.value.results
    assert result["status"] == "incomplete"
    assert result["processed"] == []
    assert result["qa_summary"]["success_count"] == 0
    assert paths["qa_png"].is_file()
    assert Path(result["qa_summary_pdf"]).is_file()
    assert any(
        "full_library" in missing
        for missing in result["qa_summary"]["files"][0]["missing_required_outputs"]
    )
    working_mtime = paths["working_h5"].stat().st_mtime_ns
    monkeypatch.setattr(qa_plots, "render_drone_panel", real_render)
    resumed = run_drone_pipeline(
        source,
        output_dir=output,
        apply_topo=False,
        apply_brdf=False,
        extraction_mode="full",
        parquet_chunk_size=2,
    )
    assert resumed["status"] == "complete"
    assert paths["full_parquet"].is_file()
    assert paths["working_h5"].stat().st_mtime_ns == working_mtime


def test_qa_render_failure_does_not_leave_scientific_run_successful(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _write_legacy_solar_drone_h5(
        tmp_path / "SPR1-06-28-23-ExportPackage" / "source.h5"
    )

    def fail_qa(**kwargs):
        raise RuntimeError("simulated QA renderer failure")

    monkeypatch.setattr(qa_plots, "render_drone_panel", fail_qa)
    with pytest.raises(DronePipelineIncompleteError) as captured:
        run_drone_pipeline(
            source,
            output_dir=tmp_path / "out",
            apply_topo=False,
            apply_brdf=False,
            extraction_mode="full",
            parquet_chunk_size=2,
        )
    result = captured.value.results
    assert result["status"] == "incomplete"
    assert result["processed"] == []
    assert result["qa_summary"]["success_count"] == 0
    assert "simulated QA renderer failure" in result["qa_summary"]["qa_render_error"]
    assert any(
        "flight_qa" in missing
        for missing in result["qa_summary"]["files"][0]["missing_required_outputs"]
    )


def test_convert_drone_tiff_to_h5_creates_neoncube_readable_working_file(
    tmp_path: Path,
) -> None:
    from spectralbridge.neon_cube import NeonCube

    package = tmp_path / "SPR1-06-28-23-ExportPackage"
    reflectance_tif = _write_test_multiband_raster(package / "aligned_orthomosaic.tif")
    slope_tif = _write_test_raster(package / "slope.tif")
    aspect_tif = _write_test_raster(package / "aspect.tif")
    sensor_zenith_tif = _write_test_raster(package / "sensor_zenith.tif")
    sensor_azimuth_tif = _write_test_raster(package / "sensor_azimuth.tif")
    output_h5 = tmp_path / "out" / "SPR1_20230628__working.h5"

    written = convert_drone_tiff_to_h5(
        reflectance_tif,
        output_h5_path=output_h5,
        slope_tiff=slope_tif,
        aspect_tiff=aspect_tif,
        sensor_zenith_tiff=sensor_zenith_tif,
        sensor_azimuth_tiff=sensor_azimuth_tif,
        solar_zenith_deg=88.9,
        solar_azimuth_deg=287.69,
    )

    assert written == output_h5
    assert output_h5.exists()

    cube = NeonCube(h5_path=output_h5)
    assert cube.lines == 4
    assert cube.columns == 4
    assert cube.bands == 10
    np.testing.assert_allclose(
        cube.wavelengths,
        np.array([444, 475, 531, 560, 650, 668, 705, 717, 740, 862], dtype=np.float32),
    )
    np.testing.assert_allclose(cube.get_ancillary("slope", radians=False), np.ones((4, 4), dtype=np.float32))
    np.testing.assert_allclose(cube.get_ancillary("solar_zn", radians=False), np.full((4, 4), 88.9, dtype=np.float32))


@pytest.mark.parametrize("brightness_pair", [None, "micasense_to_hls_niwo_20230814_masked"])
def test_production_shaped_tiff_correction_translation_polygon_and_qa(
    tmp_path: Path,
    brightness_pair,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package = tmp_path / "SPR1-06-28-23-ExportPackage"
    reflectance = _write_test_multiband_raster(package / "aligned_orthomosaic.tif")
    _write_test_raster(package / "slope.tif")
    _write_test_raster(package / "aspect.tif")
    polygons = _write_test_polygons(
        tmp_path / "plots.geojson",
        crs="EPSG:32613",
        polygons=[
            Polygon(
                [
                    (500000, 4099960),
                    (500040, 4099960),
                    (500040, 4100000),
                    (500000, 4100000),
                ]
            )
        ],
    )
    source_sensor = "MicaSense_to-match_OLI_and_OLI-2"
    target_sensor = "Landsat_8_OLI"
    pair = f"{source_sensor}__to__{target_sensor}"
    coefficient_rows = [
        {
            "reflectance_units": "physical_reflectance_v1",
            "analysis_run_id": "smoke-run",
            "analysis_level": "site_balanced",
            "weighting": "each site has equal total weight",
            "translation_pair": pair,
            "source_sensor": source_sensor,
            "target_sensor": target_sensor,
            "source_band_index": index,
            "target_band_index": index,
            "band_index": index,
            "equation": "target = slope * source + intercept",
            "status": "ok",
            "slope": 1.1,
            "intercept": 0.01,
            "x_min": 0.0,
            "x_max": 2.0,
            "x_mean": 0.3,
            "r2": 0.99,
        }
        for index in range(1, 6)
    ]
    coefficients = tmp_path / "candidate_translation_coefficients.parquet"
    pd.DataFrame(coefficient_rows).to_parquet(coefficients, index=False)
    coefficients.with_suffix(".json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "candidate_status": "review_required",
                "translation_pairs": [
                    {
                        "key": pair,
                        "source_sensor": source_sensor,
                        "target_sensor": target_sensor,
                        "evidence_boundary": "synthetic fixture evidence",
                    }
                ],
                "candidate_coefficients": coefficient_rows,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "spectralbridge.landsat_validation.acquire_landsat_observation",
        lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("offline fixture")),
    )

    result = run_drone_pipeline(
        reflectance,
        radiometry={"scale":1.,"offset":0.,"status":"VALID","provenance":"Synthetic production-shaped TIFF"},
        polygon_path=polygons,
        output_dir=tmp_path / "out",
        apply_topo=True,
        apply_brdf=False,
        tiff_solar_zenith_deg=30.0,
        tiff_solar_azimuth_deg=180.0,
        apply_translation=True,
        translation_coefficients=coefficients,
        translation_weighting="site_balanced",
        translation_brightness_system_pair=brightness_pair,
        landsat_qa=True,
        merge_extractions=True,
    )

    assert result["failed"] == []
    assert result["qa_summary"]["files"][0]["flags"]["brightness_applied"] == (brightness_pair is not None)
    assert len(result["translation_outputs"]) == 1
    assert len(result["translated_libraries"]) == 1
    assert Path(result["translated_merged"]).is_file()
    translated_img = Path(result["translation_outputs"][0])
    assert translated_img.is_file()
    assert translated_img.with_suffix(".hdr").is_file()
    corrected = (
        tmp_path / "out" / "SPR1_20230628" / "SPR1_20230628__corrected.img"
    )
    assert corrected.is_file()
    assert corrected.read_bytes() != translated_img.read_bytes()
    translated_library = pd.read_parquet(result["translated_libraries"][0])
    assert set(
        [
            "translation_target_sensor",
            "translation_weighting",
            "translation_coefficient_sha256",
            "translation_coefficient_set_version",
            "translation_coefficient_statuses_json",
            "translation_source_band_names_json",
            "translation_target_band_names_json",
            "translation_evidence_boundary",
            "corrected_micasense_path",
            "translated_product_path",
        ]
    ).issubset(translated_library.columns)
    file_audit = result["qa_summary"]["files"][0]
    assert file_audit["flags"]["translation_applied"] is True
    assert all(Path(path).is_file() for path in file_audit["translation_qa_paths"])
    assert file_audit["landsat_comparison"] == {
        "status": "unavailable",
        "reason": "offline fixture",
    }

    corrected_mtime = corrected.stat().st_mtime_ns
    translated_mtime = translated_img.stat().st_mtime_ns
    actual_landsat = tmp_path / "actual_landsat.tif"
    with rasterio.open(
        actual_landsat,
        "w",
        driver="GTiff",
        width=2,
        height=2,
        count=5,
        dtype="float32",
        crs="EPSG:32613",
        transform=from_origin(500000, 4100000, 20, 20),
        nodata=-9999.0,
    ) as destination:
        destination.write(np.full((5, 2, 2), 0.25, dtype=np.float32))
        destination.update_tags(
            target_sensor="Landsat_8_OLI", product_id="LC08_smoke"
        )

    comparison_result = run_drone_pipeline(
        reflectance,
        radiometry={"scale":1.,"offset":0.,"status":"VALID","provenance":"Synthetic production-shaped TIFF"},
        polygon_path=polygons,
        output_dir=tmp_path / "out",
        apply_topo=True,
        apply_brdf=False,
        tiff_solar_zenith_deg=30.0,
        tiff_solar_azimuth_deg=180.0,
        apply_translation=True,
        translation_coefficients=coefficients,
        translation_weighting="site_balanced",
        translation_brightness_system_pair=brightness_pair,
        landsat_qa=True,
        landsat_product=actual_landsat,
        comparison_neon_product=actual_landsat,
    )
    comparison_audit = comparison_result["qa_summary"]["files"][0]
    assert comparison_audit["landsat_comparison"]["status"] == "ok"
    assert comparison_audit["landsat_comparison"]["actual_landsat"][
        "source"
    ] == "user_supplied"
    assert comparison_audit["landsat_comparison"]["comparison_neon_product"] == str(
        actual_landsat
    )
    assert corrected.stat().st_mtime_ns == corrected_mtime
    assert translated_img.stat().st_mtime_ns == translated_mtime


def test_load_drone_manifest_parses_flight_datetime(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text(
        " Plot , Day of data collection , Mean Time of data collection (24 hr clock) \n"
        " AOP_GOLDHILL , 2023-08-15 , 19:53:07 \n",
        encoding="utf-8",
    )

    manifest = load_drone_manifest(manifest_path)

    assert manifest["AOP_GOLDHILL"] == datetime(2023, 8, 15, 19, 53, 7)


def test_load_drone_manifest_excludes_nan_malformed_and_conflicting_rows(
    tmp_path: Path,
) -> None:
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text(
        "Plot,Day of data collection,Mean Time of data collection (24 hr clock)\n"
        "MISSING,nan,nan\n"
        "MALFORMED,not-a-date,not-a-time\n"
        "AMBIGUOUS,2023-07-11,21:24:34\n"
        "AMBIGUOUS,2023-07-11,22:24:34\n",
        encoding="utf-8",
    )

    manifest = load_drone_manifest(manifest_path)

    assert manifest == {}


def test_run_drone_pipeline_resolves_manifest_relative_to_input_dir(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    manifest_path = input_dir / "manifest.csv"
    manifest_path.write_text(
        "Plot,Day of data collection,Mean Time of data collection (24 hr clock)\n"
        "SPR-1,2023-06-28,17:30:21\n",
        encoding="utf-8",
    )

    results = run_drone_pipeline(
        input_dir,
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
        drone_manifest_path="manifest.csv",
        raise_on_incomplete=False,
    )

    assert results["processed"] == []
    assert results["qa_summary"]["drone_manifest_path"] == str(manifest_path)


def test_run_drone_pipeline_uses_bundled_manifest_by_default(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    results = run_drone_pipeline(
        input_dir,
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
        raise_on_incomplete=False,
    )

    assert results["processed"] == []
    assert results["qa_summary"]["drone_manifest_path"] == str(
        get_package_data_path("drone_field_manifest.csv")
    )


def test_run_drone_pipeline_resolves_original_manifest_filename_to_bundle(
    tmp_path: Path,
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    results = run_drone_pipeline(
        input_dir,
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
        drone_manifest_path="Drone Field Data Macrosystems - UAS Data Processing For Extraction.csv",
        raise_on_incomplete=False,
    )

    assert results["processed"] == []
    assert results["qa_summary"]["drone_manifest_path"] == str(
        get_package_data_path("drone_field_manifest.csv")
    )


def test_run_drone_pipeline_resolves_manifest_relative_to_relative_input_folder(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work_dir = tmp_path / "work"
    input_dir = work_dir / "drone_inputs"
    input_dir.mkdir(parents=True)
    manifest_path = input_dir / "manifest.csv"
    manifest_path.write_text(
        "Plot,Day of data collection,Mean Time of data collection (24 hr clock)\n"
        "SPR-1,2023-06-28,17:30:21\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(work_dir)

    results = run_drone_pipeline(
        "drone_inputs",
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
        drone_manifest_path="manifest.csv",
        raise_on_incomplete=False,
    )

    assert results["processed"] == []
    assert results["qa_summary"]["drone_manifest_path"] == str(manifest_path)


def test_run_drone_pipeline_missing_manifest_error_lists_checked_paths(
    tmp_path: Path,
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    with pytest.raises(FileNotFoundError, match="Drone manifest CSV not found") as excinfo:
        run_drone_pipeline(
            input_dir,
            output_dir=tmp_path / "out",
            apply_topo=False,
            apply_brdf=False,
            drone_manifest_path="missing_manifest.csv",
        )

    message = str(excinfo.value)
    assert "Pass an absolute path" in message
    assert str(input_dir / "missing_manifest.csv") in message


def test_lookup_flight_datetime_matches_manifest_id_without_date_suffix() -> None:
    manifest = {"AOP_GOLDHILL": datetime(2023, 8, 15, 19, 53, 7)}

    acquisition_datetime = lookup_flight_datetime("AOP_GOLDHILL_20230814", manifest)

    assert acquisition_datetime == datetime(2023, 8, 15, 19, 53, 7)


def test_lookup_flight_datetime_matches_compact_mixed_separator_id() -> None:
    manifest = {"SPR_1": datetime(2023, 6, 28, 17, 30, 21)}

    acquisition_datetime = lookup_flight_datetime("SPR1_20230628", manifest)

    assert acquisition_datetime == datetime(2023, 6, 28, 17, 30, 21)


def test_convert_drone_tiff_to_h5_computes_manifest_solar_geometry(
    tmp_path: Path,
) -> None:
    package = tmp_path / "AOP_GOLDHILL_20230814"
    reflectance_tif = _write_test_multiband_raster(package / "aligned_orthomosaic.tif")
    output_h5 = tmp_path / "out" / "AOP_GOLDHILL_20230814__working.h5"

    written = convert_drone_tiff_to_h5(
        reflectance_tif,
        output_h5_path=output_h5,
        acquisition_datetime=datetime(2023, 8, 15, 19, 53, 7),
        require_solar_geometry=True,
    )

    assert written == output_h5
    with h5py.File(output_h5, "r") as h5_file:
        metadata = h5_file["AOP_GOLDHILL_20230814/Reflectance/Metadata"]
        solar_zenith = metadata["Solar_Zenith_Angle"][()]
        solar_azimuth = metadata["Solar_Azimuth_Angle"][()]
        assert solar_zenith.shape == (4, 4)
        assert solar_azimuth.shape == (4, 4)
        assert np.isfinite(solar_zenith).all()
        assert np.isfinite(solar_azimuth).all()
        assert metadata.attrs["solar_geometry_source"] == "manifest_computed"
        assert metadata.attrs["acquisition_datetime_used"] == "2023-08-15T19:53:07"

    summary = summarize_drone_h5_solar_geometry(output_h5)
    assert summary["solar_geometry_source"] == "manifest_computed"
    assert summary["acquisition_datetime_used"] == "2023-08-15T19:53:07"
    assert summary["solar_zenith_mean"] is not None


def test_convert_drone_tiff_to_h5_requires_solar_geometry_when_requested(
    tmp_path: Path,
) -> None:
    package = tmp_path / "AOP_GOLDHILL_20230814"
    reflectance_tif = _write_test_multiband_raster(package / "aligned_orthomosaic.tif")

    with pytest.raises(RuntimeError, match="requires solar geometry"):
        convert_drone_tiff_to_h5(
            reflectance_tif,
            output_h5_path=tmp_path / "out" / "missing_geometry.h5",
            require_solar_geometry=True,
        )


def test_prepare_drone_source_working_h5_converts_tiff_sources(tmp_path: Path) -> None:
    package = tmp_path / "SPR1-06-28-23-ExportPackage"
    reflectance_tif = _write_test_multiband_raster(package / "aligned_orthomosaic.tif")
    _write_test_raster(package / "slope.tif")
    _write_test_raster(package / "aspect.tif")
    _write_test_raster(package / "sensor_zenith.tif")
    _write_test_raster(package / "sensor_azimuth.tif")
    working_h5 = tmp_path / "prepared" / "SPR1_20230628__working.h5"

    prepared_path, patched = _prepare_drone_source_working_h5(
        reflectance_tif,
        source_type="tiff",
        working_path=working_h5,
        tiff_solar_zenith_deg=88.9,
        tiff_solar_azimuth_deg=287.69,
    )

    assert prepared_path == working_h5
    assert patched is False
    assert prepared_path.exists()


def test_run_drone_pipeline_prepares_working_copy_before_neoncube(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr("spectralbridge.pipelines.drone._validate_drone_h5_spatial_metadata", lambda path: None)
    from spectralbridge.drone_radiometry import DroneSourceResolution
    monkeypatch.setattr("spectralbridge.pipelines.drone._resolve_drone_h5_source_encoding", lambda path, record: DroneSourceResolution(None, None, "TEST_ORCHESTRATION_DOUBLE"))
    h5_path = (
        tmp_path
        / "input"
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"fake-h5")

    prepared_path = tmp_path / "out" / "SPR1_20230628" / "SPR1_20230628__working.h5"
    helper_calls: list[tuple[Path, Path, bool]] = []
    cube_calls: list[Path] = []

    def _fake_prepare(path, *, working_path, overwrite=False):
        helper_calls.append((Path(path), Path(working_path), overwrite))
        prepared_path.parent.mkdir(parents=True, exist_ok=True)
        prepared_path.write_bytes(b"prepared-h5")
        return prepared_path, True

    class _RecordingCube(_FakeCube):
        def __init__(self, h5_path: str | Path):
            cube_calls.append(Path(h5_path))
            super().__init__(h5_path)

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._prepare_drone_h5_working_copy",
        _fake_prepare,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._ensure_drone_working_h5_solar_aliases",
        lambda path: None,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._invalid_drone_outputs",
        lambda requirements: [],
    )
    monkeypatch.setattr("spectralbridge.pipelines.drone.NeonCube", _RecordingCube)
    monkeypatch.setattr("spectralbridge.pipelines.drone.EnviWriter", _FakeWriter)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.TileProgressReporter", _FakeReporter
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._has_required_ancillary",
        lambda cube, names: True,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_topo_correct",
        lambda cube, chunk, ys, ye, xs, xe: np.asarray(chunk, dtype=np.float32),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.apply_brdf_correct",
        lambda cube, chunk, ys, ye, xs, xe, coeff_path=None: np.asarray(
            chunk, dtype=np.float32
        ),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.fit_and_save_brdf_model",
        lambda cube, out_dir: _validated_model_double(out_dir),
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.is_valid_envi_pair",
        lambda img, hdr: img.exists() and hdr.exists(),
    )
    monkeypatch.setattr(
        "spectralbridge.qa_plots.render_drone_panel",
        _fake_render_drone_panel,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.summarize_drone_h5_solar_geometry",
        lambda h5_path: {
            "solar_geometry_source": "raster",
            "acquisition_datetime_used": None,
            "solar_zenith_mean": 45.0,
            "solar_zenith_min": 45.0,
            "solar_zenith_max": 45.0,
            "solar_azimuth_mean": 180.0,
            "solar_azimuth_min": 180.0,
            "solar_azimuth_max": 180.0,
        },
    )

    results = run_drone_pipeline(
        h5_path.parent,
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
    )

    assert results["processed"] == [str(h5_path)]
    assert helper_calls == [(h5_path, prepared_path, False)]
    assert cube_calls
    assert all(call == prepared_path for call in cube_calls)
    assert all(call != h5_path for call in cube_calls)
    file_summary = results["qa_summary"]["files"][0]
    assert file_summary["flight_stem"] == "SPR1_20230628"
    assert Path(file_summary["flight_dir"]) == tmp_path / "out" / "SPR1_20230628"
    assert Path(file_summary["qa_plot_path"]) == (
        tmp_path / "out" / "SPR1_20230628" / "SPR1_20230628__qa.png"
    )


def test_run_drone_pipeline_reports_progress_and_statuses(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    for stem in ("SPR1-06-28-23-ExportPackage", "SPR2-06-28-23-ExportPackage"):
        h5_path = input_dir / stem / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
        h5_path.parent.mkdir(parents=True, exist_ok=True)
        h5_path.write_bytes(stem.encode("utf-8"))

    _patch_basic_drone_runtime(monkeypatch)

    run_drone_pipeline(input_dir, output_dir=tmp_path / "out", apply_topo=False)

    captured = capsys.readouterr()
    assert "[drone] Starting batch: 2 discovered | 2 to process" in captured.err
    assert "[drone] [1/2] SPR1_20230628 | source=" in captured.err
    assert "| type=h5 | stage=preparing working H5" in captured.err
    assert "[drone] [2/2] SPR2_20230628 -> success_qa_only_no_polygons (" in captured.err
    assert "[drone] Complete: 2 total | 2 success_total | 0 success_extracted | 0 success_qa_only_no_polygon_overlap | 2 success_qa_only_no_polygons | 0 blocked_scientific | 0 failed_other" in captured.err


def test_completed_execution_can_report_scientific_caution(
    tmp_path: Path, monkeypatch
) -> None:
    h5_path = (
        tmp_path
        / "input"
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"fixture")
    _patch_basic_drone_runtime(monkeypatch)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.summarize_drone_h5_solar_geometry",
        lambda path: {
            "solar_geometry_source": "manifest_computed_repair",
            "solar_geometry_validation": {
                "solar_geometry_validation_status": "REPAIR_REQUIRED",
                "solar_geometry_repaired": True,
                "geometry_actually_used": "manifest_computed_repair",
                "correction_eligible": True,
            },
        },
    )

    results = run_drone_pipeline(
        h5_path.parent,
        output_dir=tmp_path / "out",
        apply_topo=False,
        apply_brdf=False,
    )

    audit = results["qa_summary"]["files"][0]
    assert audit["execution_status"] == "completed"
    assert audit["scientific_qa_status"] == "caution"
    assert audit["status"] == "success_qa_only_no_polygons"
    assert results["qa_summary"]["execution_status"] == "completed"
    assert results["qa_summary"]["scientific_qa_status"] == "caution"


def test_run_drone_pipeline_builds_qa_summary_pdf(
    tmp_path: Path, monkeypatch
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    h5_path = (
        input_dir
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"a")

    _patch_basic_drone_runtime(monkeypatch)

    summary_calls: list[Path] = []

    def _fake_build_summary(base_dir: Path, output_html=None, pattern="*__qa.png"):
        summary_calls.append(Path(base_dir))
        html_path = Path(base_dir) / "qa_summary.pdf"
        html_path.write_bytes(b"%PDF-1.4\nfixture")
        summary_dir = Path(base_dir) / "qa" / "summary"
        summary_dir.mkdir(parents=True, exist_ok=True)
        (summary_dir / "drone_qa_summary.png").write_bytes(b"png")
        (summary_dir / "drone_qa_summary.json").write_text("{}", encoding="utf-8")
        (Path(base_dir) / "qa" / "report.stage.json").write_text(
            json.dumps({"status": "complete"}), encoding="utf-8"
        )
        return html_path

    monkeypatch.setattr(
        "spectralbridge.utils.qa_summary.build_drone_qa_summary",
        _fake_build_summary,
    )

    results = run_drone_pipeline(
        input_dir,
        output_dir=tmp_path / "out",
        apply_topo=False,
    )

    assert summary_calls == [tmp_path / "out"]
    assert results["qa_summary_pdf"] == str(tmp_path / "out" / "qa_summary.pdf")
    assert results["qa_summary"]["qa_summary_pdf"] == str(
        tmp_path / "out" / "qa_summary.pdf"
    )
    assert results["qa_summary"]["qa_summary_pdf_filename"] == "qa_summary.pdf"


def test_run_drone_pipeline_writes_audit_json_when_correction_unavailable(
    tmp_path: Path, monkeypatch
) -> None:
    h5_path = (
        tmp_path
        / "input"
        / "SPR1-06-28-23-ExportPackage"
        / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
    )
    h5_path.parent.mkdir(parents=True, exist_ok=True)
    h5_path.write_bytes(b"fake-h5")

    _patch_basic_drone_runtime(monkeypatch)
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._has_required_ancillary",
        lambda cube, names: False,
    )

    results = run_drone_pipeline(
        h5_path.parent,
        output_dir=tmp_path / "out",
        apply_topo=True,
        apply_brdf=True,
        raise_on_incomplete=False,
    )

    assert results["processed"] == []
    assert results["failed"] == []
    assert len(results["blocked"]) == 1
    file_summary = results["qa_summary"]["files"][0]
    assert file_summary["status"] == "blocked_scientific"
    assert file_summary["execution_status"] == "completed"
    assert file_summary["scientific_qa_status"] == "blocked"
    assert file_summary["flags"]["correction_failed"] is True
    assert file_summary["flags"]["topo_ready"] is False
    assert file_summary["flags"]["brdf_ready"] is False
    assert "required ancillary geometry was unavailable" in str(
        file_summary["correction_failure_reason"]
    )
    assert not Path(file_summary["corrected_raster_path"]).exists()
    qa_json_path = Path(file_summary["qa_json_path"])
    assert qa_json_path.exists()
    qa_payload = json.loads(qa_json_path.read_text(encoding="utf-8"))
    assert qa_payload["qa_rendered"] is False
    assert qa_payload["status"] == "blocked_scientific"
    assert "required ancillary geometry was unavailable" in str(qa_payload["error"])
    assert qa_payload["audit"]["flags"]["correction_failed"] is True


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"landsat_qa": True}, "requires apply_translation=True"),
        (
            {"comparison_neon_product": "neon.img"},
            "requires apply_translation=True",
        ),
    ],
)
def test_run_drone_pipeline_requires_explicit_translation_configuration(
    tmp_path: Path,
    kwargs: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        run_drone_pipeline(tmp_path / "inputs", output_dir=tmp_path / "out", **kwargs)


def test_run_drone_pipeline_uses_fixed_site_balanced_production_default(
    tmp_path: Path, monkeypatch
) -> None:
    registry = tmp_path / "drone_translation_coefficients_v1.json"
    registry.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.packaged_drone_translation_coefficients_path",
        lambda: registry,
    )

    result = run_drone_pipeline(
        tmp_path / "missing-inputs",
        output_dir=tmp_path / "out",
        apply_translation=True,
        raise_on_incomplete=False,
    )

    assert result["qa_summary"]["translation_weighting"] == "site_balanced"
    assert result["qa_summary"]["translation_coefficient_path"] == str(registry)
    assert result["qa_summary"]["translation_strict"] is False


def test_run_drone_pipeline_classifies_no_overlap_and_other_errors_and_continues(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    package_names = (
        "SPR1-06-28-23-ExportPackage",
        "SPR2-06-28-23-ExportPackage",
        "SPR3-06-28-23-ExportPackage",
    )
    for package in package_names:
        h5_path = input_dir / package / "NEON_D13_NIWO_test_aligned_orthomosaic.h5"
        h5_path.parent.mkdir(parents=True, exist_ok=True)
        h5_path.write_bytes(package.encode("utf-8"))
    polygon_path = tmp_path / "plots.geojson"
    polygon_path.write_text("{}", encoding="utf-8")

    _patch_basic_drone_runtime(monkeypatch)
    diagnostics_by_flight = {
        "SPR1_20230628__corrected": {
            "raster_crs": "EPSG:32613",
            "polygon_crs": "EPSG:4326",
            "polygon_reprojected": True,
            "bounds_overlap_after_reproject": True,
            "intersecting_polygon_count": 1,
            "raster_bounds": [0.0, 0.0, 10.0, 10.0],
        },
        "SPR2_20230628__corrected": {
            "raster_crs": "EPSG:32613",
            "polygon_crs": "EPSG:4326",
            "polygon_reprojected": True,
            "bounds_overlap_after_reproject": False,
            "intersecting_polygon_count": 0,
            "raster_bounds": [0.0, 0.0, 10.0, 10.0],
        },
        "SPR3_20230628__corrected": {
            "raster_crs": "EPSG:32613",
            "polygon_crs": "EPSG:4326",
            "polygon_reprojected": True,
            "bounds_overlap_after_reproject": True,
            "intersecting_polygon_count": 1,
            "raster_bounds": [0.0, 0.0, 10.0, 10.0],
        },
    }

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.collect_drone_spatial_diagnostics",
        lambda *, raster_img, polygons_path: diagnostics_by_flight[Path(raster_img).stem],
    )

    def _fake_overlay_plot(**kwargs):
        output_path = Path(kwargs["output_path"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"png")
        return output_path

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.save_drone_overlay_debug_plot",
        _fake_overlay_plot,
    )

    def _fake_build_index(**kwargs):
        output_path = kwargs["output_path"]
        flight_id = kwargs["flight_id"]
        if flight_id == "SPR2_20230628":
            raise ValueError("No pixels intersected the supplied polygons")
        if flight_id == "SPR3_20230628":
            raise RuntimeError("unexpected correction issue")
        output_path.write_text("index", encoding="utf-8")
        return output_path

    def _fake_extract(
        envi_img, envi_hdr, polygon_index_path, output_parquet_path, overwrite=False
    ):
        output_parquet_path.write_text("ok", encoding="utf-8")
        return output_parquet_path

    def _fake_merge(outputs, output_path, overwrite=False):
        output_path.write_text("\n".join(outputs), encoding="utf-8")
        return output_path

    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._build_polygon_pixel_index_for_raster",
        _fake_build_index,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone.extract_polygon_parquet_from_envi",
        _fake_extract,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._merge_drone_polygon_outputs", _fake_merge
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._enrich_drone_polygon_parquet_with_index",
        _fake_polygon_enrichment,
    )
    monkeypatch.setattr(
        "spectralbridge.pipelines.drone._export_csv_copy_from_parquet",
        _fake_csv_export,
    )

    results = run_drone_pipeline(
        input_dir,
        polygon_path=polygon_path,
        output_dir=tmp_path / "out",
        apply_topo=False,
        merge_extractions=True,
        raise_on_incomplete=False,
    )

    captured = capsys.readouterr()
    assert "SPR2_20230628 -> success_qa_only_no_polygon_overlap" in captured.err
    assert "SPR3_20230628 -> failed_other: unexpected correction issue" in captured.err
    assert "Complete: 3 total | 1 success_total | 1 success_extracted | 0 success_qa_only_no_polygon_overlap | 0 success_qa_only_no_polygons | 0 blocked_scientific | 2 failed_other" in captured.err

    statuses = {
        entry["flight_stem"]: entry["status"]
        for entry in results["qa_summary"]["files"]
    }
    assert statuses == {
        "SPR1_20230628": "success_extracted",
        "SPR2_20230628": "failed_other",
        "SPR3_20230628": "failed_other",
    }
    assert len(results["processed"]) == 1
    assert len(results["failed"]) == 2
    assert len(results["outputs"]) == 1
    assert results["merged"] == str(tmp_path / "out" / "drone_merged.parquet")
    assert results["merged_csv"] == str(tmp_path / "out" / "drone_merged.csv")
    assert results["qa_summary"]["success_count"] == 1
    assert results["qa_summary"]["success_extracted_count"] == 1
    assert results["qa_summary"]["success_qa_only_no_polygon_overlap_count"] == 0
    assert results["qa_summary"]["success_qa_only_no_polygons_count"] == 0
    assert results["qa_summary"]["skipped_no_polygon_overlap_count"] == 1
    assert results["qa_summary"]["failed_other_count"] == 2
    assert results["qa_summary"]["status_counts"] == {
        "success_extracted": 1,
        "success_qa_only_no_polygon_overlap": 0,
        "success_qa_only_no_polygons": 0,
        "blocked_scientific": 0,
        "failed_other": 2,
    }
    file_entries = {
        entry["flight_stem"]: entry for entry in results["qa_summary"]["files"]
    }
    assert file_entries["SPR2_20230628"]["spatial_diagnostics"] == diagnostics_by_flight[
        "SPR2_20230628__corrected"
    ]
    assert file_entries["SPR2_20230628"]["polygon_extraction_attempted"] is True
    assert file_entries["SPR2_20230628"]["polygon_extraction_ran"] is False
    assert "No pixels intersected" in str(
        file_entries["SPR2_20230628"]["polygon_extraction_skipped_reason"]
    )
    assert file_entries["SPR2_20230628"]["spatial_diagnostics"][
        "bounds_overlap_after_reproject"
    ] is False
    assert file_entries["SPR2_20230628"]["overlay_debug_filename"] == (
        "SPR2_20230628__overlay_debug.png"
    )
    assert Path(file_entries["SPR2_20230628"]["qa_plot_path"]).exists()
    assert Path(file_entries["SPR3_20230628"]["qa_plot_path"]).exists()
    assert file_entries["SPR2_20230628"]["qa_preview"]["polygon"]["path"] == str(
        polygon_path
    )
    assert file_entries["SPR3_20230628"]["qa_preview"]["polygon"]["path"] == str(
        polygon_path
    )
    assert file_entries["SPR1_20230628"]["polygon_csv_filename"] == (
        "SPR1_20230628__polygons.csv"
    )
    assert file_entries["SPR1_20230628"]["merged_csv_filename"] == "drone_merged.csv"


@pytest.mark.parametrize("version", [None, "obsolete-kernel"])
def test_drone_rejects_incompatible_completed_brdf_without_overwriting(tmp_path, monkeypatch, version):
    cube = _RecordingCube(tmp_path / "source.h5")
    raw = tmp_path / "raw.img"
    raw.write_bytes(b"raw")
    raw_hdr = tmp_path / "raw.hdr"
    raw_hdr.write_text("ENVI\n")
    stem = tmp_path / "corrected"
    img = stem.with_suffix(".img")
    hdr = stem.with_suffix(".hdr")
    img.write_bytes(b"preserved historical pixels")
    hdr.write_text("ENVI\nradiometry status = VALID\nbrdf status = VALID\n" +
                   (f"brdf kernel math version = {version}\n" if version else ""))
    before = (img.read_bytes(), hdr.read_bytes())
    monkeypatch.setattr("spectralbridge.pipelines.drone.EnviWriter", lambda *a,**kw: pytest.fail("must reject before writer creation"))
    with pytest.raises(DroneCorrectionUnavailableError,match="provenance"):
        apply_drone_corrections(cube=cube,envi_img=raw,envi_hdr=raw_hdr,corrected_stem=stem,
                                apply_topo=False,apply_brdf=True,overwrite=False)
    assert (img.read_bytes(),hdr.read_bytes()) == before


@pytest.mark.parametrize('allow,missing_raster,expected', [
    (False, False, 'failed_other'),
    (True, False, 'success_qa_only_no_polygon_overlap'),
    (True, True, 'failed_other'),
])
def test_no_crown_completion_is_explicit_and_preserves_other_requirements(
    tmp_path, monkeypatch, allow, missing_raster, expected
):
    drone = import_module('spectralbridge.pipelines.drone')
    audit = dict(status='success_qa_only_no_polygon_overlap', flight_stem='TEST_20230814',
                 input_source_path='source.tif', expected_translation_sensors=['Landsat_8_OLI'],
                 flags={'topo_applied': True, 'brdf_applied': True})
    results = dict(qa_summary={'files': [audit]}, processed=[], failed=[], blocked=[])
    seen = []

    def invalid(contract):
        names = {item.name for item in contract}
        seen.append(names)
        missing = sorted(names & {'polygon_index', 'polygon_library', 'translated_library_Landsat_8_OLI'})
        return missing + (['corrected_native'] if missing_raster else [])

    monkeypatch.setattr(drone, '_invalid_drone_outputs', invalid)
    monkeypatch.setattr(drone, '_write_drone_audit_json', lambda audit: None)
    drone._reconcile_drone_completion(
        results, output_dir=tmp_path, extraction_mode='polygon', apply_topo=True,
        apply_brdf=True, apply_translation=True, report_valid=True, allow_no_polygon_overlap=allow,
    )
    assert audit['status'] == expected
    assert 'corrected_native' in seen[0] and 'translated_Landsat_8_OLI' in seen[0]
    assert ('polygon_library' in seen[0]) is (not allow)
    assert results['qa_summary']['success_count'] == int(expected != 'failed_other')
    assert results['qa_summary']['success_qa_only_no_polygon_overlap_count'] == int(expected != 'failed_other')
