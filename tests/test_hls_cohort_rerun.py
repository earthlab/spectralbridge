"""Frozen cohort reruns preserve source support, identities and review evidence."""

import importlib
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from PIL import Image
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely import MultiPolygon, Polygon, box

DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(DIRECTORY))
rerun = importlib.import_module("rerun_hls_cohort")
inspection = importlib.import_module("hls_cohort_inspection")
sys.path.remove(str(DIRECTORY))


def test_staged_snapshot_preserves_native_grid_values_and_fill(tmp_path):
    source = tmp_path / "source.tif"
    transform = from_origin(499700, 4400300, 30, 30)
    values = np.full((20, 20), 128, dtype="uint8")
    with rasterio.open(
        source,
        "w",
        driver="GTiff",
        width=20,
        height=20,
        count=1,
        dtype="uint8",
        crs="EPSG:32613",
        transform=transform,
        nodata=255,
    ) as dst:
        dst.write(values, 1)
    item = dict(id="invented", assets={"Fmask": {"href": str(source)}})
    references = [dict(reference_id="a", epsg=32613, easting=500000, northing=4400000)]
    path = rerun.stage_asset(
        item, "Fmask", references, tmp_path / "cache", opener=rasterio.open
    )
    with rasterio.open(path) as result:
        assert result.transform == transform and result.shape == (20, 20)
        assert result.crs.to_epsg() == 32613
        assert result.read(1)[10, 10] == 128
        assert (
            result.read(1)[0, 0] == 255
        )  # Never an implicit clear zero outside snapshots.
    before = path.stat().st_mtime_ns
    assert (
        rerun.stage_asset(
            item,
            "Fmask",
            references,
            tmp_path / "cache",
            opener=lambda _: (_ for _ in ()).throw(AssertionError("should reuse")),
        )
        == path
    )
    assert path.stat().st_mtime_ns == before


def test_snapshot_rejects_unknown_source_contract(tmp_path):
    path = tmp_path / "bad.tif"
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=3,
        height=3,
        count=1,
        dtype="uint8",
        crs="EPSG:32613",
        transform=from_origin(0, 90, 30, 30),
        nodata=0,
    ) as dst:
        dst.write(np.zeros((3, 3), dtype="uint8"), 1)
    with pytest.raises(ValueError, match="source contract"):
        rerun.stage_asset(
            dict(id="bad", assets={"Fmask": {"href": str(path)}}),
            "Fmask",
            [dict(reference_id="a", epsg=32613, easting=30, northing=30)],
            tmp_path / "cache",
            opener=rasterio.open,
        )


def test_topology_normalization_preserves_area_and_footprint_fractions():
    original = MultiPolygon([box(0, 0, 1, 1), box(1, 0, 2, 1)])
    assert not original.is_valid
    normalized, audit = rerun.normalize_geometry(original)
    assert normalized.is_valid and normalized.area == original.area
    assert audit["area_change_m2"] == 0
    assert normalized.intersection(box(0.5, 0, 1.5, 1)).area == 1
    with pytest.raises(ValueError, match="scientific revision"):
        rerun.normalize_geometry(Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)]))


def cohort():
    values = dict(
        candidate_id=["cell-a"],
        aerial_year=[2023],
        hls_item_id=["scene-a"],
        nominal_target_fraction=[0.98],
        source_kernel_target_fraction=[0.8],
    )
    values.update({f"B{i}": [0.1 * i] for i in range(1, 8)})
    return pd.DataFrame(values)


@pytest.mark.parametrize("change", ["membership", "source", "fraction", "band"])
def test_cohort_comparison_fails_on_changed_contract(change):
    original = cohort()
    changed = original.copy()
    column, value = {
        "membership": ("candidate_id", "cell-b"),
        "source": ("hls_item_id", "scene-b"),
        "fraction": ("nominal_target_fraction", 0.9),
        "band": ("B7", 0.9),
    }[change]
    changed.loc[0, column] = value
    with pytest.raises(ValueError):
        rerun.compare_cohort(original, changed)
    assert rerun.compare_cohort(original, original)["membership"] == "PASS"


def test_composition_distinguishes_mapped_cover_from_structure():
    cell = box(0, 0, 30, 30)
    classes = dict(
        target=box(0, 0, 15, 30),
        other=box(15, 0, 30, 15),
        uncertain=box(15, 15, 30, 30),
    )
    assert inspection.composition(classes, cell) == (0.5, 0.25, 0.25)
    grid = np.full((240, 240), np.nan)
    grid[120:135, 120:150] = 10
    grid[135:150, 120:135] = 0
    assert inspection.composition({}, cell, grid, dict(easting=0, northing=0)) == (
        0.5,
        0.25,
        0.25,
    )


def test_review_crop_marks_exact_central_30m_without_rotating_source():
    pixels = np.zeros((240, 240, 3), dtype="uint8")
    pixels[:120, :] = [200, 100, 50]
    pixels[120:, :] = [50, 100, 200]
    image = Image.fromarray(pixels)
    result = inspection.crop_review_image(
        image, 0, 0, dict(easting=0, northing=0), "P01-C01", "2023-08-20"
    )
    array = np.asarray(result)
    np.testing.assert_array_equal(array[150, 150], [0, 255, 255])
    assert array[100, 225, 0] > array[100, 225, 2]  # North remains at top.
    assert array[350, 225, 2] > array[350, 225, 0]


def test_independent_production_verifier_identifies_only_linear_endpoints():
    sys.path.insert(0, str(DIRECTORY))
    try:
        verifier = importlib.import_module("verify_hls_cohort_inspection")
    finally:
        sys.path.remove(str(DIRECTORY))
    counts = verifier.projection_oracle(
        np.repeat(np.array([[0.0], [0.25], [0.75], [1.0]]), 7, axis=1), 1007, 3, 0
    )
    np.testing.assert_array_equal(counts, [1007, 0, 0, 1007])


@pytest.mark.parametrize("with_consistency", [False, True])
def test_html_inspector_preserves_complete_stats_and_escapes_descriptions(
    tmp_path, with_consistency
):
    from html.parser import HTMLParser
    import json

    record = dict(
        review_id="P01-C01",
        researcher_category="Herbaceous",
        region="test",
        candidate_id="cell-1",
        context_patch_id="invented-context",
        centre_latitude=40.0,
        centre_longitude=-105.0,
        crs_epsg="EPSG:32613",
        pixel_area_m2=900.0,
        composition_basis="provisional_aerial_cover_interpretation",
        aerial_date="2023-08-20",
        acquisition_date="2023-08-21",
        test_core_qa="PASS",
        test_context_qa="PASS",
        test_seven_bands="PASS",
        target_or_tall_fraction=0.96,
        other_or_low_fraction=0.01,
        unknown_fraction=0.03,
        source_kernel_target_fraction=0.8,
        shift3_min_fraction=0.95,
        shift5_min_fraction=0.94,
        ppi_extreme_count=0,
        ppi_extreme_fraction=0.0,
        ppi_population_size=50,
        human_validation_status="PENDING",
        image_path="pixel_images/P01-C01.jpg",
        mask_image_path="pixel_images/P01-C01_mask.png",
        original_ai_description='Proposed <meadow> & uncertain "edge".',
        optional_value=np.nan,
    )
    if with_consistency:
        record.update(
            local_gaussian_rmsd=0.01,
            local_gaussian_loo_rmsd=0.02,
            local_loo_sam_deg=1.5,
            local_relative_brightness_diff=-0.03,
            local_neighbor_count=23,
            local_status="assessed_partial_neighborhood",
            patch_loo_sam_deg=np.nan,
            patch_avg_cosine=np.nan,
            patch_peer_count=0,
        )
    inspection.write_html(
        pd.DataFrame([record]), tmp_path, dict(ppi_nonzero_candidates=0)
    )

    class Buttons(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stats = []

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if tag == "button" and "data-stats" in attributes:
                self.stats.append(json.loads(attributes["data-stats"]))

    parser = Buttons()
    parser.feed((tmp_path / "pixel_ledger.html").read_text())
    assert parser.stats[0]["pixel_area_m2"] == 900
    assert (
        parser.stats[0]["original_ai_description"] == record["original_ai_description"]
    )
    assert parser.stats[0]["optional_value"] is None
    assert "<meadow>" not in (tmp_path / "pixel_ledger.html").read_text()

    if with_consistency:
        assert parser.stats[0]["patch_loo_sam_deg"] is None
        assert parser.stats[0]["local_neighbor_count"] == 23
        page = (tmp_path / "pixel_ledger.html").read_text()
        assert 'id="sort"' in page and "Gaussian RMSD: low to high" in page
        assert "-3.00%" in page
