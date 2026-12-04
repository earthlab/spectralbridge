"""Test cohort identities and blocked real-file intake contracts."""
import importlib
from pathlib import Path

import pytest


@pytest.fixture
def cohort(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    return importlib.import_module('drone_integration_cohort')


def test_exact_cohort_never_fabricates_coverage(cohort):
    packages = [dict(package_name=n) for n in cohort.DEFAULT_TEST_PACKAGES]
    assert len(cohort.select_cohort(dict(packages=packages))) == 4
    with pytest.raises(ValueError, match='unique'):
        cohort.select_cohort(dict(packages=packages), ['same', 'same'])
    with pytest.raises(ValueError, match='Expected one'):
        cohort.select_cohort(dict(packages=packages[:-1]))


def test_missing_inputs_are_reported_without_completion(tmp_path, cohort):
    package = dict(package_name='missing', year=2024, camera_path='i:/missing/camera.csv',
                   camera_filename='camera.csv', raster_files=dict(source_h5='i:/missing/source.h5'))
    result = cohort.audit_staged_cohort([package], tmp_path / 'staging', tmp_path / 'reports')
    assert result['status'] == 'blocked' and not result['end_to_end_completed']
    errors = result['flights']['missing']['blockers']
    assert any('Missing staged source_h5' in e for e in errors)
    assert any('Camera:' in e for e in errors)
    assert any('Preparation:' in e for e in errors)


def test_vm_identity_notebook_is_clean_and_isolated():
    import json
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / 'examples/drone_cyverse_identity_test.ipynb').read_text())
    sources = []
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            compile(source, 'identity test VM cell', 'exec')
            assert cell['execution_count'] is None and cell['outputs'] == []
            assert '/Users/' not in source
            sources.append(source)
    assert 'run_identity_tests(' in '\n'.join(sources)
    assert 'bind_identity_test_contracts(' in '\n'.join(sources)
    assert 'REGISTRY = None' not in '\n'.join(sources)
    assert 'upload_verified_campaign(' not in '\n'.join(sources)


@pytest.fixture
def staged_flight(tmp_path):
    import shutil
    from tests.test_drone_campaign_inputs import inputs, WAVES
    from spectralbridge.pipelines.drone import convert_drone_tiff_to_h5
    from spectralbridge.drone_campaign_inputs import file_sha256
    source, geometry, _, _ = inputs(tmp_path)
    folder = source.parent
    for name in ['aligned_dem.tif', 'aligned_slope.tif', 'aligned_aspect.tif']:
        shutil.copy2(geometry['surface'], folder / name)
    shutil.copy2(source, folder / 'aligned_orthomosaic.tif')
    h5 = folder / 'source.h5'
    base = dict(scale=.0001, offset=0, status='VALID', provenance='Synthetic verified decoding')
    convert_drone_tiff_to_h5(source, output_h5_path=h5, wavelengths_nm=WAVES, fwhm_nm=[10] * 10,
                           radiometry=base, solar_zenith_deg=35, solar_azimuth_deg=145,
                           sensor_zenith_deg=0, sensor_azimuth_deg=0)
    remote = 'i:/year/' + folder.name
    package = dict(package_name=folder.name, year=2023, raster_package=remote, camera_collection=remote,
                   camera_path=remote + '/camera.csv', camera_filename='camera.csv',
                   raster_files=dict(source_h5=remote + '/source.h5', dem_candidate=remote + '/aligned_dem.tif',
                                     orthomosaic=remote + '/aligned_orthomosaic.tif'))
    contract = dict(source_sha256=file_sha256(h5), source_radiometry=base,
                    camera_geometry=geometry, pipeline={})
    return package, contract, folder.parent


def test_existing_contracts_clear_false_geometry_and_clock_blockers(tmp_path, cohort, staged_flight):
    package, contract, staging = staged_flight
    report = cohort.audit_staged_cohort([package], staging, tmp_path / 'reports',
                                        contracts={package['raster_package']: contract})
    flight = report['flights'][package['package_name']]
    assert report['status'] == 'intake_ready', flight
    assert not flight['configuration_needed'] and not flight['blockers']
    assert flight['acquisition_timezone'] == 'UTC'
    assert flight['source_radiometry']['scale'] == .0001
    assert not report['end_to_end_completed']


def test_missing_declaration_is_configuration_not_new_scientific_failure(tmp_path, cohort, staged_flight):
    import h5py
    package, _, staging = staged_flight
    h5 = staging / package['package_name'] / 'source.h5'
    with h5py.File(h5, 'r+') as h:
        def remove_encoding(name, obj):
            for field in ['spectralbridge_source_encoding', 'spectralbridge_radiometry']:
                if field in obj.attrs:
                    del obj.attrs[field]
        h.visititems(remove_encoding)
    report = cohort.audit_staged_cohort([package], staging, tmp_path / 'reports')
    flight = report['flights'][package['package_name']]
    assert report['status'] == 'needs_configuration', flight
    assert not flight['blockers']
    assert len(flight['configuration_needed']) == 2
    assert flight['acquisition_timezone'] == 'UTC'


def test_contract_cannot_bypass_source_identity(tmp_path, cohort, staged_flight):
    package, contract, staging = staged_flight
    contract['source_sha256'] = '0' * 64
    report = cohort.audit_staged_cohort([package], staging, tmp_path / 'reports',
                                        contracts={package['raster_package']: contract})
    assert report['status'] == 'blocked'
    assert any('SHA256 differs' in e for e in report['flights'][package['package_name']]['blockers'])


def test_embedded_encoding_reused_without_redeclaring_conversion(tmp_path, cohort, staged_flight):
    package, contract, staging = staged_flight
    del contract['source_radiometry']
    report = cohort.audit_staged_cohort([package], staging, tmp_path / 'reports',
                                        contracts={package['raster_package']: contract})
    flight = report['flights'][package['package_name']]
    assert report['status'] == 'intake_ready', flight
    assert flight['source_recognition'] in {'EMBEDDED_TYPED_ENCODING', 'EMBEDDED_AFFINE_RADIOMETRY'}


def test_notebook_template_preserves_established_utc_and_uses_source_resolver():
    import json
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / 'examples/drone_cyverse_production.ipynb').read_text())
    source = '\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code')
    assert "'drone_manifest_timezone': 'UTC'" in source
    assert "'drone_manifest_timezone': None" not in source
    assert '_resolve_drone_h5_source_encoding(original, declared)' in source


def test_measured_minmax_inverse_preserves_band_offsets(tmp_path, monkeypatch):
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from drone_test_settings import verify_legacy_lineage
    profile = dict(driver='GTiff', width=8, height=8, count=10, dtype='uint16',
                   crs='EPSG:26913', transform=from_origin(450000, 4430000, 1, 1))
    original, derivative = tmp_path / 'original.tif', tmp_path / 'derivative.tif'
    values = np.stack([np.linspace(100 + i * 7, 65535, 64).reshape(8, 8).astype('uint16') for i in range(10)])
    with rasterio.open(original, 'w', **profile) as dst:
        dst.write(values)
    lower = values.min(axis=(1, 2))
    normalized = ((values.astype('float32') - lower[:, None, None]) * 10000 / (65535 - lower[:, None, None])).astype('float32')
    with rasterio.open(derivative, 'w', **dict(profile, dtype='float32')) as dst:
        dst.write(normalized)
    proof = verify_legacy_lineage(original, derivative, calibrated_dn_divisor=32768)
    for i, band in enumerate(proof['bands']):
        assert band['offset'] == pytest.approx(lower[i] / 32768)
        assert band['scale'] * 10000 + band['offset'] == pytest.approx(65535 / 32768)
        assert band['absolute_residual_p50_p90_p99_max'][3] < .002
    with rasterio.open(derivative, 'r+') as dst:
        dst.write(normalized / 2)
    with pytest.raises(ValueError, match='recipe not supported'):
        verify_legacy_lineage(original, derivative, calibrated_dn_divisor=32768)


def test_bound_settings_reject_changed_actual_bytes(tmp_path, monkeypatch, staged_flight):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from drone_test_settings import bind_identity_test_contracts
    from spectralbridge.drone_campaign_inputs import file_sha256
    from tests.test_drone_campaign_inputs import WAVES
    package, contract, staging = staged_flight
    ids = {role: dict(sha256=file_sha256(staging / package['package_name'] / remote.rsplit('/', 1)[-1]))
           for role, remote in dict(package['raster_files'], camera=package['camera_path']).items()}
    settings = dict(purpose='SOFTWARE_INTEGRATION_TEST_ONLY', flights={package['package_name']: dict(
        source_identities=ids, source_radiometry=contract['source_radiometry'],
        wavelengths_nm=WAVES, camera_geometry=contract['camera_geometry'])})
    bound = bind_identity_test_contracts([package], staging, settings, tmp_path / 'bound')
    assert bound[package['raster_package']]['pipeline']['apply_brdf'] is True
    assert bound[package['raster_package']]['pipeline']['apply_topo'] is True
    assert bound[package['raster_package']]['pipeline']['drone_manifest_timezone'] == 'UTC'
    assert bound[package['raster_package']]['pipeline']['extraction_mode'] == 'full'
    ids['source_h5']['sha256'] = '0' * 64
    with pytest.raises(ValueError, match='source identity changed'):
        bind_identity_test_contracts([package], staging, settings, tmp_path / 'rejected')


def test_reviewed_clock_override_preserves_manifest_and_is_unambiguous(tmp_path, monkeypatch):
    import csv
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from drone_test_settings import reviewed_manifest_for_flight
    original = tmp_path / 'manifest.csv'
    original.write_text('Plot,Day of data collection,Mean Time of data collection (24 hr clock)\nTEST,2023-08-16,19:00:00\nOTHER,2024-06-25,20:52:43\n')
    before = original.read_bytes()
    override = dict(datetime_utc='2023-08-15T18:53:05.500000+00:00', provenance='Synthetic matched-photo evidence', camera_sha256='a'*64)
    output = reviewed_manifest_for_flight(original, 'test', override, tmp_path / 'derived.csv')
    rows = list(csv.DictReader(output.open()))
    assert rows[0]['Day of data collection'] == '2023-08-15'
    assert rows[0]['Mean Time of data collection (24 hr clock)'] == '18:53:05.500000'
    assert rows[1]['Day of data collection'] == '2024-06-25'
    assert original.read_bytes() == before
    stamp = output.stat().st_mtime_ns
    reviewed_manifest_for_flight(original, 'test', override, output)
    assert output.stat().st_mtime_ns == stamp
    with pytest.raises(ValueError, match='exactly one'):
        reviewed_manifest_for_flight(original, 'missing', override, output)
    with pytest.raises(ValueError, match='timezone-aware'):
        reviewed_manifest_for_flight(original, 'test', dict(override, datetime_utc='2023-08-15T18:53:05'), output)


@pytest.mark.parametrize('count', [2, 6, 43])
def test_runner_attempts_every_explicit_package_and_retains_failure(tmp_path, monkeypatch, cohort, count):
    from types import SimpleNamespace
    import spectralbridge
    import run_drone_identity_test as runner
    names = [f'SITE-{i}-ExportPackage' for i in range(count)]
    packages = [dict(package_name=n, raster_package=f'i:/year/{n}', year=2024) for n in names]
    contracts = {p['raster_package']: {} for p in packages}
    monkeypatch.setattr(spectralbridge, 'inspect_drone_collection', lambda *a, **k: object())
    monkeypatch.setattr(runner, 'select_inventory', lambda inventory, name: SimpleNamespace(eligible_packages=[SimpleNamespace(manifest_id=name)]))
    attempts = []
    def execute(inventory, contracts, **options):
        name = inventory.eligible_packages[0].manifest_id
        attempts.append(name)
        assert options['scope'] == 'integration_test'
        if name == names[0]:
            raise RuntimeError('Synthetic one-flight failure')
        return dict(status='complete')
    monkeypatch.setattr(runner, 'run_vm_campaign', execute)
    report = runner.run_identity_tests(dict(packages=packages), contracts, backend=None,
                                      work=tmp_path, manifest=tmp_path/'manifest.csv', registry=None, package_names=names)
    assert attempts == names
    assert report['expected_flights'] == count and report['selected_packages'] == names
    assert report['status'] == 'incomplete' and len(report['flights']) == count
    assert 'Synthetic one-flight failure' in report['flights'][names[0]]['error']


def test_existing_dark_pixel_policy_uses_precorrection_units_and_preserves_sources(tmp_path, monkeypatch, staged_flight):
    import rasterio
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from drone_test_settings import build_dark_pixel_mask
    from spectralbridge.drone_campaign_inputs import file_sha256
    from tests.test_drone_campaign_inputs import WAVES
    package, contract, staging = staged_flight
    source = staging / package['package_name'] / 'aligned_orthomosaic.tif'
    with rasterio.open(source, 'r+') as dst:
        cube = dst.read()
        cube[:, 0, 0] = 20
        cube[:, 0, 1] = -9999
        dst.write(cube)
    digest = file_sha256(source)
    path = tmp_path / 'dark_mask.tif'
    policy = build_dark_pixel_mask(source, WAVES, contract['source_radiometry'], path, threshold_fraction=.10)
    with rasterio.open(path) as src:
        mask = src.read(1)
        assert mask[0, 0] == 1 and mask[0, 1] == 255 and mask[1, 1] == 0
    assert policy['keep_value'] == 0 and policy['allowed_values'] == [0, 1, 255]
    assert file_sha256(source) == digest
    stamp = path.stat().st_mtime_ns
    build_dark_pixel_mask(source, WAVES, contract['source_radiometry'], path, threshold_fraction=.10)
    assert path.stat().st_mtime_ns == stamp


def test_no_brightness_binding_does_not_generate_identity_coefficients(tmp_path, monkeypatch, staged_flight):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from drone_test_settings import bind_identity_test_contracts
    from spectralbridge.drone_campaign_inputs import file_sha256
    from tests.test_drone_campaign_inputs import WAVES
    package, contract, staging = staged_flight
    settings = dict(purpose='CALIBRATION_BASELINE_NO_BRIGHTNESS', flights={package['package_name']: dict(
        source_identities={role: dict(sha256=file_sha256(staging/package['package_name']/remote.rsplit('/',1)[-1]))
                           for role, remote in dict(package['raster_files'],camera=package['camera_path']).items()},
        source_radiometry=contract['source_radiometry'], wavelengths_nm=WAVES, camera_geometry=contract['camera_geometry'])})
    bound = bind_identity_test_contracts([package], staging, settings, tmp_path/'bound', brightness_mode='none')
    actual = bound[package['raster_package']]
    assert actual['brightness_json'] is None and actual['brightness_mode'] == 'none'
    assert not list((tmp_path/'bound').rglob('identity_brightness.json'))


def test_mask_sweep_stops_at_first_pass_and_records_retention(tmp_path, monkeypatch, cohort):
    import json
    import run_drone_mask_sweep as sweep
    attempts = []
    def mask(source, waves, radiometry, destination, *, threshold_fraction):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.with_suffix('.policy.json').write_text(json.dumps(dict(counts={'0':80,'1':20,'255':0})))
        attempts.append(threshold_fraction)
        return dict(path=str(destination))
    monkeypatch.setattr(sweep, 'build_dark_pixel_mask', mask)
    monkeypatch.setattr(sweep, 'run_baseline', lambda *a,**k: dict(status='complete' if len(attempts)==2 else 'incomplete'))
    result = sweep.run_sweep({},dict(flights={'flight':dict(wavelengths_nm=[475,560,668],source_radiometry={})}),
                             package_name='flight',source=None,staging=None,work=tmp_path,manifest=None,registry=None,
                             thresholds=[.11,.12,.15])
    assert attempts == [.11,.12] and result['selected_threshold'] == .12
    assert result['brightness_applied'] is False and len(result['attempts']) == 2
    assert result['attempts'][0]['pixel_counts']['1'] == 20
