"""Standard policies bind each flight's own source/grid/camera/spectral metadata."""
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import rasterio
from rasterio.enums import ColorInterp
from rasterio.transform import from_origin


@pytest.fixture
def prepare(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    return importlib.import_module('drone_vm_prepare')


def test_two_flights_keep_distinct_crs_wavelengths_and_embedded_radiometry(tmp_path, prepare):
    from tests.test_drone_vm_campaign import Backend
    from spectralbridge.pipelines.drone import convert_drone_tiff_to_h5

    backend = Backend()
    packages, catalog, live = [], [], []
    for index, epsg in enumerate([26913, 26914]):
        name = f'SITE{index}-08-14-23-ExportPackage'
        folder = tmp_path / name
        folder.mkdir()
        root = f'i:/rasters/{name}'
        original_root = f'i:/original/{name}'
        waves = [444, 475, 531, 560, 650, 668, 705, 717, 740, 842 + 20 * index]
        image = folder / 'aligned_orthomosaic.tif'
        profile = dict(driver='GTiff', width=8, height=6, count=10, dtype='uint16',
                       transform=from_origin(450000, 4430000, 1, 1), crs=f'EPSG:{epsg}')
        with rasterio.open(image, 'w', **profile) as dst:
            dst.write(np.full((10, 6, 8), 2000, dtype='uint16'))
        h5 = folder / 'original.h5'
        convert_drone_tiff_to_h5(image, output_h5_path=h5, wavelengths_nm=waves,
                                 fwhm_nm=[10] * 10, radiometry=dict(scale=.0001, offset=0, status='VALID', provenance='Synthetic H5'),
                                 solar_zenith_deg=30, solar_azimuth_deg=180, sensor_zenith_deg=0, sensor_azimuth_deg=0)
        for filename, value in [('aligned_slope.tif', 1), ('aligned_aspect.tif', 0), ('aligned_dem.tif', 2700)]:
            with rasterio.open(folder / filename, 'w', **dict(profile, count=1)) as dst:
                dst.write(np.full((1, 6, 8), value, dtype='uint16'))
        original = folder / 'M300_ORTHO.tif'
        with rasterio.open(original, 'w', **dict(profile, count=11)) as dst:
            dst.write(np.full((10, 6, 8), 2000, dtype='uint16'), indexes=list(range(1, 11)))
            dst.write(np.full((6, 8), 65535, dtype='uint16'), 11)
            dst.colorinterp = (ColorInterp.gray,) + (ColorInterp.undefined,) * 9 + (ColorInterp.alpha,)
            dst.update_tags(**{'radiometry status': 'VALID', 'physical reflectance multiplier': str(.0001 * (index + 1)),
                               'physical reflectance offset': '0', 'radiometry provenance': 'Synthetic per-source metadata'})
        camera = folder / 'camera.csv'
        fields = 'PhotoID,X,Y,Z,Omega,Phi,Kappa,' + ','.join(f'r{i}{j}' for i in range(1, 4) for j in range(1, 4))
        camera.write_text(f'CRS,{epsg}\n# Cameras (1)\n# {fields}\nphoto,450004,4429997,2800,0,0,0,1,0,0,0,1,0,0,0,1\n')
        for path in [image, h5, *[folder / n for n in ['aligned_slope.tif', 'aligned_aspect.tif', 'aligned_dem.tif']]]:
            backend.objects[root + '/' + path.name] = path.read_bytes()
        backend.objects[original_root + '/camera.csv'] = camera.read_bytes()
        backend.objects[original_root + '/M300_ORTHO.tif'] = original.read_bytes()
        packages.append(SimpleNamespace(remote_package_path=root, package_name=name, year=2023,
                                        h5_name='original.h5', flight_stem=f'SITE{index}_20230814', manifest_id=f'SITE{index}'))
        catalog.append(dict(raster_package=root, package_name=name, year=2023,
                            camera_collection=original_root, camera_filename='camera.csv',
                            raster_files={'dem_candidate': root + '/aligned_dem.tif'}))
        live.append(dict(raster_package=root, package=name, year=2023, blockers=[],
                         original_mosaics=[{'Name': 'M300_ORTHO.tif', 'remote': original_root + '/M300_ORTHO.tif'}]))
    geometry = dict(assignment_policy='nearest_camera_scenario', max_view_zenith_deg=85,
                    height_datum_provenance='Synthetic consistent heights', provenance='Synthetic declared scenario',
                    assumption_acknowledgement='Unknown actual contributors')
    plan = prepare.build_campaign_plan(dict(packages=catalog), dict(packages=live),
                                       original_radiometry=dict(scale=1 / 32768, offset=0, status='VALID', provenance='Configured fallback'),
                                       camera_policy=geometry)
    inventory = SimpleNamespace(eligible_packages=packages, discovery_complete=True)
    result = prepare.prepare_vm_contracts(inventory, plan, backend=backend, work=tmp_path / 'work')
    assert result['complete'], result
    contracts = json.loads(Path(result['contracts']).read_text())
    for index, package in enumerate(packages):
        contract = contracts[package.remote_package_path]
        assert contract['source_metadata']['derived']['crs'] == f'EPSG:{26913 + index}'
        assert contract['source_metadata']['camera']['adopted_crs'] == f'EPSG:{26913 + index}'
        assert contract['wavelengths_nm'][-1] == 842 + 20 * index
        assert contract['vendor_original']['source_radiometry']['scale'] == pytest.approx(.0001 * (index + 1))
        assert contract['source_sha256']
        assert Path(contract['processing_mask']['path']).is_file()
    repeated = prepare.prepare_vm_contracts(inventory, plan, backend=backend, work=tmp_path / 'work')
    assert repeated['complete']


def test_source_binding_rejects_incomplete_inventory_without_transfers(tmp_path, prepare):
    from tests.test_drone_vm_campaign import Backend
    backend = Backend()
    with pytest.raises(ValueError, match='Complete nonempty'):
        prepare.prepare_vm_contracts(SimpleNamespace(discovery_complete=False, eligible_packages=[]),
                                     {'flights': {}}, backend=backend, work=tmp_path)
    assert backend.downloads == []


def test_campaign_crowns_preserve_disjoint_sources_and_reject_conflicts(tmp_path, prepare):
    import geopandas as gpd
    from shapely.geometry import box
    a, b = tmp_path / 'a.geojson', tmp_path / 'b.geojson'
    gpd.GeoDataFrame({'species': ['invented_a'], 'GlobalID': ['id_a']}, geometry=[box(0, 0, 1, 1)], crs=26913).to_file(a, driver='GeoJSON')
    gpd.GeoDataFrame({'species': ['invented_b'], 'GlobalID': ['id_b']}, geometry=[box(2, 0, 3, 1)], crs=26913).to_file(b, driver='GeoJSON')
    output = prepare.assemble_campaign_crowns({'AOP': a, 'UAS': b}, tmp_path / 'combined.geojson')
    result = gpd.read_file(output)
    assert result['GlobalID'].tolist() == ['id_a', 'id_b']
    assert result['source_polygon_dataset'].tolist() == ['AOP', 'UAS']
    assert result.geometry.area.tolist() == [1., 1.]
    stamp = output.stat().st_mtime_ns
    prepare.assemble_campaign_crowns({'AOP': a, 'UAS': b}, output)
    assert output.stat().st_mtime_ns == stamp
    with pytest.raises(ValueError, match='overlap'):
        prepare.assemble_campaign_crowns({'duplicate_a': a, 'duplicate_b': a}, tmp_path / 'conflict.geojson')
