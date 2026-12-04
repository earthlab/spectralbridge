"""Path confirmation uses exact remote package names and flags missing evidence."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('drone_location_catalog', ROOT / 'scripts/build_drone_location_catalog.py')
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


def fixture(tmp_path):
    package = 'TEST_6-08-08-24-ExportPackage'
    index = []
    for root in ['summer-2024', 'summer-2024-10cm-10k']:
        filename = root + '.json'
        index.append(dict(root=root, package=package, path=f'i:/source/{root}/{package}',
                          returncode=0, listing_file=filename))
        names = (['TEST_6_08_08_24-camera-locations.csv'] if root == 'summer-2024'
                 else ['source.h5', 'aligned_orthomosaic.tif', 'aligned_slope.tif', 'aligned_aspect.tif', 'aligned_dem.tif'])
        (tmp_path / filename).write_text(json.dumps([{'data': [dict(Name=name, Type='data-object', Size=100) for name in names]}]))
    (tmp_path / 'package_index.json').write_text(json.dumps(index))
    return tmp_path


def test_exact_camera_name_and_complete_derivative_paths(tmp_path):
    data = catalog.build_catalog(fixture(tmp_path), 'synthetic-audit-date')
    assert data['summary']['2024']['packages'] == 1
    assert data['summary']['2024']['cameras'] == 1
    assert data['summary']['2024']['complete_raster_packages'] == 1
    entry = data['packages'][0]
    assert entry['camera_filename'] == 'TEST_6_08_08_24-camera-locations.csv'
    assert entry['camera_path'].startswith('i:/source/summer-2024/TEST_6-08-08-24-ExportPackage/')
    assert entry['raster_files']['source_h5'].endswith('/source.h5')
    assert not entry['surface_geometry_verified'] and not entry['warnings']
    assert not data['imagery_downloaded'] and not data['remote_writes']


def test_missing_raster_and_ambiguous_camera_never_become_complete(tmp_path):
    folder = fixture(tmp_path)
    original = folder / 'summer-2024.json'
    rows = json.loads(original.read_text())
    rows[0]['data'].append(dict(Name='another-camera-locations.csv', Type='data-object', Size=200))
    original.write_text(json.dumps(rows))
    derivative = folder / 'summer-2024-10cm-10k.json'
    rows = json.loads(derivative.read_text())
    rows[0]['data'] = [row for row in rows[0]['data'] if row['Name'] != 'aligned_slope.tif']
    derivative.write_text(json.dumps(rows))
    data = catalog.build_catalog(folder, 'synthetic-audit-date')
    assert data['summary']['2024']['cameras'] == 0
    assert data['summary']['2024']['complete_raster_packages'] == 0
    assert data['packages'][0]['missing_raster_roles'] == ['slope']
    assert data['packages'][0]['camera_path'] is None


def test_filename_date_mismatch_is_reported_without_changing_association(tmp_path):
    folder = fixture(tmp_path)
    original = folder / 'summer-2024.json'
    rows = json.loads(original.read_text())
    rows[0]['data'][0]['Name'] = 'TEST_6-08-16-24-camera-locations.csv'
    original.write_text(json.dumps(rows))
    data = catalog.build_catalog(folder, 'synthetic-audit-date')
    entry = data['packages'][0]
    assert entry['package_filename_date'] == '2024-08-08'
    assert entry['camera_filename_date'] == '2024-08-16'
    assert len(entry['warnings']) == 1
    assert entry['camera_path'].endswith('/TEST_6-08-16-24-camera-locations.csv')
    assert catalog.filename_date('AOP-8-14-2023-camera-locations.csv') == '2023-08-14'


def test_saved_catalog_reproduces_its_listing_evidence():
    directory = ROOT / 'provenance/drone-datastore-locations/2026-11-30'
    saved = json.loads((directory / 'notebook_paths.json').read_text())
    rebuilt = catalog.build_catalog(directory / 'listings', saved['verification_date'])
    assert rebuilt == saved
