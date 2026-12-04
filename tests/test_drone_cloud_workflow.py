"""Offline checks of the root cloud notebook's explicit recovery recipe."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import h5py
import numpy as np
import pytest
import rasterio
from affine import Affine

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("drone_cloud_workflow", ROOT / "scripts/drone_cloud_workflow.py")
workflow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workflow)


def sources(tmp_path):
    directory = tmp_path / "original"
    directory.mkdir()
    values = np.arange(11 * 3 * 5, dtype="float32").reshape(11, 3, 5)
    values[:, 0, 0] = np.nan
    profile = dict(driver="GTiff", height=3, width=5, count=11, dtype="float32",
                   crs="EPSG:26913", transform=Affine(.1, 0, 450000, 0, -.1, 4430000))
    with rasterio.open(directory / "aligned_orthomosaic.tif", "w", **profile) as dst:
        dst.write(values)
    profile.update(count=1)
    for name in ["aligned_slope.tif", "aligned_aspect.tif"]:
        with rasterio.open(directory / name, "w", **profile) as dst:
            dst.write(np.zeros((1, 3, 5), dtype="float32"))
    with h5py.File(directory / "original.h5", "w") as h:
        group = h.create_group("NIWO/Reflectance")
        group.create_dataset("Reflectance_Data", data=np.moveaxis(values[:10], 0, 2))
        for field, angle in [("Zenith", 0.), ("Azimuth", 25.)]:
            group.create_dataset(f"Metadata/to-sensor_{field}_Angle", data=np.full((3, 5), angle))
        group.create_dataset("Metadata/Spectral_Data/Wavelength", data=np.arange(10) + 450.)
        group.create_dataset("Metadata/Spectral_Data/FWHM", data=np.full(10, 20.))
    return directory, values


def test_reference_preserves_grid_values_and_restart(tmp_path):
    directory, values = sources(tmp_path)
    original_hash = workflow.sha256(directory / "original.h5")
    reference, options = workflow.prepare_reference(directory, "original.h5", tmp_path / "prepared")
    with rasterio.open(reference) as dst, rasterio.open(directory / "aligned_orthomosaic.tif") as src:
        np.testing.assert_array_equal(dst.read(), values[:10])
        assert dst.transform == src.transform and dst.crs == src.crs
    before = reference.stat().st_mtime_ns
    workflow.prepare_reference(directory, "original.h5", tmp_path / "prepared")
    assert reference.stat().st_mtime_ns == before
    assert workflow.sha256(directory / "original.h5") == original_hash
    assert options["tiff_sensor_azimuth_deg"] == 25
    assert json.loads((reference.parent / "source_recipe.json").read_text())["omitted_bands_unclassified"] == [11]


@pytest.mark.parametrize("damage", ["reflectance", "view", "terrain"])
def test_bad_source_stops_before_publishing(tmp_path, damage):
    directory, _ = sources(tmp_path)
    if damage == "terrain":
        with rasterio.open(directory / "aligned_slope.tif", "r+") as dst:
            dst.transform = Affine(.1, 0, 450001, 0, -.1, 4430000)
    else:
        with h5py.File(directory / "original.h5", "r+") as h:
            key = "Reflectance_Data" if damage == "reflectance" else "Metadata/to-sensor_Zenith_Angle"
            ds = h[f"NIWO/Reflectance/{key}"]
            if damage == "reflectance":
                ds[1, 1, 0] = 900
            else:
                ds[1, 1] = 5
    with pytest.raises(ValueError):
        workflow.prepare_reference(directory, "original.h5", tmp_path / "prepared")
    assert not (tmp_path / "prepared/verified_reflectance.tif").exists()


def test_json_listing_and_completeness():
    rows = [{"data": [{"Path": "/source", "Type": "collection"}]},
            {"data": [{"Name": "flight", "Type": "collection", "Size": ""},
                      {"Name": "file.h5", "Type": "data-object", "Size": "123"}]}]
    entries = workflow.parse_listing(json.dumps(rows), "i:/source")
    assert entries[1].path == "i:/source/file.h5" and entries[1].size_bytes == 123
    inventory = SimpleNamespace(discovery_complete=True,
                                eligible_packages=[SimpleNamespace(remote_package_path="flight")])
    workflow.require_complete(inventory, {"flight": {"bulk_ready": True}})
    for statuses in [{}, {"flight": {"bulk_ready": False}},
                     {"flight": {"bulk_ready": True}, "stale": {"bulk_ready": True}}]:
        with pytest.raises(RuntimeError, match="incomplete"):
            workflow.require_complete(inventory, statuses)
    inventory.discovery_complete = False
    with pytest.raises(RuntimeError):
        workflow.require_complete(inventory, {"flight": {"bulk_ready": True}})


def test_upload_checksums_and_excludes_symlinks(tmp_path, monkeypatch):
    folder = tmp_path / "flight_products"
    folder.mkdir()
    (folder / "corrected.img").write_bytes(b"processed")
    commands = []
    monkeypatch.setattr(workflow.subprocess, "run", lambda argv, **kw: commands.append(argv))
    remote = workflow.upload_tree(folder, "i:/results/run1", "gocmd")
    assert remote == "i:/results/run1/flight_products"
    assert "--verify_checksum" in commands[-1] and "--diff" in commands[-1]
    manifest = json.loads((folder / "upload_manifest.json").read_text())
    assert manifest["files"]["corrected.img"]["sha256"] == workflow.sha256(folder / "corrected.img")
    (folder / "source_link").symlink_to(folder / "corrected.img")
    with pytest.raises(ValueError, match="symlinks"):
        workflow.upload_tree(folder, "i:/results/run1", "gocmd")


def test_notebook_clean_and_code_compiles():
    notebook = json.loads((ROOT / "Drone_2023_2024_Cloud_Production.ipynb").read_text())
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [] and cell["execution_count"] is None
            compile("".join(cell["source"]), f"cell {index}", "exec")
    source = "\n".join("".join(c["source"]) for c in notebook["cells"])
    assert 'RUN = False' in source and 'UPLOAD = False' in source
    assert 'materialize_observations=False' in source
    assert source.index('require_complete(inventory, statuses)') < source.index('preflight = run_bulk_pipeline')


def test_explicit_test_population_does_not_weaken_production_gate():
    from dataclasses import dataclass

    @dataclass(frozen=True)
    class Year:
        year: int
        expected_manifest_flights: tuple
        source_status: str = "resolved"

    @dataclass(frozen=True)
    class Inventory:
        packages: tuple
        year_sources: tuple
        requested_years: tuple

        @property
        def eligible_packages(self):
            return self.packages

    ruby = SimpleNamespace(package_name="Ruby", manifest_matched=True,
                           manifest_id="AOP_Ruby", year=2023)
    other = SimpleNamespace(package_name="Other", manifest_matched=True,
                            manifest_id="AOP_Other", year=2024)
    original = Inventory((ruby, other), (Year(2023, ("AOP_Ruby", "missing")),
                                       Year(2024, ("AOP_Other",))), (2023, 2024))
    assert workflow.select_inventory(original) is original
    selected = workflow.select_inventory(original, "Ruby")
    assert selected.packages == (ruby,) and selected.requested_years == (2023,)
    assert selected.year_sources[0].expected_manifest_flights == ("AOP_Ruby",)
    assert original.year_sources[0].expected_manifest_flights == ("AOP_Ruby", "missing")
    with pytest.raises(ValueError):
        workflow.select_inventory(original, "absent")


def test_source_download_reuses_receipt_and_rejects_partial(tmp_path):
    names = ["source.h5", "aligned_orthomosaic.tif", "aligned_slope.tif", "aligned_aspect.tif"]
    package = SimpleNamespace(remote_package_path="i:/source/flight", h5_name="source.h5",
                              package_name="flight")

    class Backend:
        downloads = 0
        partial = False
        modified = None

        def list_directory(self, path):
            return [workflow.RemoteEntry(path + "/" + n, n, False, 3, modified=self.modified) for n in names]

        def download_file(self, path, local):
            self.downloads += 1
            local.write_bytes(b"x" if self.partial else b"abc")

    backend = Backend()
    workflow.download_sources(package, tmp_path, backend)
    workflow.download_sources(package, tmp_path, backend)
    assert backend.downloads == 4
    (tmp_path / "source.h5").write_bytes(b"bad")
    workflow.download_sources(package, tmp_path, backend)
    assert backend.downloads == 5
    timestamps = {name: (tmp_path / name).stat().st_mtime_ns for name in names}
    backend.modified = "new listing metadata"
    workflow.download_sources(package, tmp_path, backend)
    assert backend.downloads == 9
    assert timestamps == {name: (tmp_path / name).stat().st_mtime_ns for name in names}
    backend.partial = True
    with pytest.raises(ValueError, match="Incomplete transfer"):
        workflow.download_sources(package, tmp_path / "partial", backend)
    assert not (tmp_path / "partial/source.h5").exists()


def test_retained_value_recipe_preserves_declared_alpha_mask(tmp_path):
    directory, values = sources(tmp_path)
    image = directory / 'aligned_orthomosaic.tif'
    values[:10, 0, 0] = 12345  # finite transparent numbers must remain excluded
    values[10] = 255
    values[10, 0, 0] = 0
    with rasterio.open(image, 'r+') as out:
        out.write(values)
    image.with_suffix('.tif.aux.xml').write_text(
        '<PAMDataset><PAMRasterBand band="11"><ColorInterp>Alpha</ColorInterp></PAMRasterBand></PAMDataset>')
    with h5py.File(directory / 'original.h5', 'r+') as h:
        h['NIWO/Reflectance/Reflectance_Data'][0, 0, :] = 12345
    reference, options = workflow.prepare_reference(directory, 'original.h5', tmp_path / 'prepared', use_legacy_view=False)
    with rasterio.open(reference) as out:
        np.testing.assert_array_equal(out.read(), values[:10])
        assert out.dataset_mask()[0, 0] == 0
        assert out.dataset_mask()[1, 1] == 255
    assert 'tiff_sensor_zenith_deg' not in options
    assert not list(reference.parent.glob('*.msk'))  # Mask is internal and moves atomically with TIFF.


def test_alpha_before_interpolation_excludes_only_declared_transparency(tmp_path, monkeypatch):
    from rasterio.enums import ColorInterp
    original = tmp_path/'vendor.tif'
    grid = tmp_path/'grid.tif'
    profile=dict(driver='GTiff',height=2,width=2,count=2,dtype='uint16',crs='EPSG:26913',
                 transform=Affine(1,0,450000,0,-1,4430000))
    with rasterio.open(original,'w',**profile) as dst:
        dst.write(np.array([[65535,65535],[65535,8000]],'uint16'),1)
        dst.write(np.array([[0,0],[0,65535]],'uint16'),2)
        dst.colorinterp=(ColorInterp.gray,ColorInterp.alpha)
    with rasterio.open(grid,'w',**dict(profile,count=1,height=4,width=4,dtype='float32',
                                      transform=Affine(.5,0,450000,0,-.5,4430000))) as dst:
        dst.write(np.ones((1,4,4),'float32'))
    digest=workflow.sha256(original)
    kwargs=dict(spectral_bands=(1,),wavelengths_nm=[475],storage_multiplier=1,
                source_radiometry=dict(scale=1/32768,offset=0,status='VALID',provenance='Synthetic declared calibrated DN'))
    output,_=workflow.prepare_alpha_aware_vendor_reference(original,grid,tmp_path/'new',**kwargs)
    with rasterio.open(output) as src:
        values=src.read(1)
        assert np.isfinite(values).any()
        assert np.all(values[np.isfinite(values)]==8000)
    assert workflow.sha256(original)==digest
    stamp=output.stat().st_mtime_ns
    with monkeypatch.context() as patch:
        patch.setattr('rasterio.warp.reproject', lambda *a, **kw: pytest.fail('Valid source checkpoint must not reproject'))
        workflow.prepare_alpha_aware_vendor_reference(original,grid,tmp_path/'new',**kwargs)
    assert output.stat().st_mtime_ns==stamp
    # A bright opaque feature must survive: alpha is not a brightness filter.
    with rasterio.open(original,'r+') as dst:
        dst.write(np.full((2,2),65535,'uint16'),1)
        dst.write(np.full((2,2),65535,'uint16'),2)
    output,_=workflow.prepare_alpha_aware_vendor_reference(original,grid,tmp_path/'bright',**kwargs)
    with rasterio.open(output) as src:
        assert np.all(src.read(1)==65535)
    with rasterio.open(original,'r+') as dst:
        dst.colorinterp=(ColorInterp.gray,ColorInterp.undefined)
    with pytest.raises(ValueError,match='explicitly declare'):
        workflow.prepare_alpha_aware_vendor_reference(original,grid,tmp_path/'unclassified',**kwargs)


def test_explicit_no_alpha_contract_respects_declared_masks_without_channel_guessing(tmp_path):
    original, grid = tmp_path / 'ten_band.tif', tmp_path / 'grid.tif'
    profile = dict(driver='GTiff', width=2, height=2, count=2, dtype='uint16',
                   crs='EPSG:26913', transform=Affine(1, 0, 450000, 0, -1, 4430000))
    with rasterio.open(original, 'w', **profile) as dst:
        dst.write(np.array([[[0, 100], [200, 300]], [[0, 400], [500, 600]]], dtype='uint16'))
    with rasterio.open(grid, 'w', **dict(profile, count=1)) as dst:
        dst.write(np.ones((1, 2, 2), dtype='uint16'))
    kwargs = dict(spectral_bands=[1, 2], wavelengths_nm=[475, 842], storage_multiplier=1,
                  source_radiometry=dict(scale=.0001, offset=0, status='VALID', provenance='Synthetic no-alpha source'))
    with pytest.raises(ValueError, match='explicitly declare'):
        workflow.prepare_alpha_aware_vendor_reference(original, grid, tmp_path / 'strict', **kwargs)
    output, _ = workflow.prepare_alpha_aware_vendor_reference(
        original, grid, tmp_path / 'supported', validity_policy='respect_source_masks', **kwargs)
    with rasterio.open(original) as before, rasterio.open(output) as after:
        np.testing.assert_array_equal(before.read(), after.read())  # Opaque finite zero is retained.
    with pytest.raises(ValueError, match='no channel guessing'):
        workflow.prepare_alpha_aware_vendor_reference(
            original, grid, tmp_path / 'unclassified', **dict(kwargs, spectral_bands=[1], wavelengths_nm=[475]),
            validity_policy='respect_source_masks')
