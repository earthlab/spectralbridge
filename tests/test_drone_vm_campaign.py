"""Offline datastore transfers and completion publication order."""
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from spectralbridge.remote import RemoteEntry, remote_join


@pytest.fixture
def vm(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    return importlib.import_module('drone_vm_campaign')


class Backend:
    executable = 'fake-gocmd'

    def __init__(self):
        self.objects = {}
        self.downloads = []
        self.corrupt = None

    def list_directory(self, path):
        prefix = path.rstrip('/') + '/'
        return [RemoteEntry(key, key[len(prefix):], False, len(value))
                for key, value in self.objects.items() if key.startswith(prefix) and '/' not in key[len(prefix):]]

    def download_file(self, remote, local):
        self.downloads.append(remote)
        Path(local).write_bytes(b'corrupt' if remote == self.corrupt else self.objects[remote])


def test_auxiliary_restart_and_changed_remote_identity(tmp_path, vm):
    backend = Backend()
    backend.objects['i:/source/surface.tif'] = b'first'
    path = tmp_path / 'surface.tif'
    vm.stage_auxiliary(backend, 'i:/source/surface.tif', path)
    stamp = path.stat().st_mtime_ns
    vm.stage_auxiliary(backend, 'i:/source/surface.tif', path)
    assert len(backend.downloads) == 1 and path.stat().st_mtime_ns == stamp
    path.write_bytes(b'damage')
    vm.stage_auxiliary(backend, 'i:/source/surface.tif', path)
    assert path.read_bytes() == b'first'
    backend.objects['i:/source/surface.tif'] = b'new-data'
    vm.stage_auxiliary(backend, 'i:/source/surface.tif', path)
    assert path.read_bytes() == b'new-data'


def delivery(tmp_path, label='run1'):
    root = tmp_path / label / 'signature'
    products = root / 'flight_products' / 'flight'
    products.mkdir(parents=True)
    (products / 'product.img').write_bytes(b'synthetic processed bytes')
    report = dict(status='complete', signature='a' * 64, scope='pilot', run_root=str(root),
                  flight_products=str(root / 'flight_products'), flights={'one': dict(status='complete')})
    (root / 'run_configuration.json').write_text('{}')
    (root / 'campaign_result.json').write_text(json.dumps(report))
    return report


@pytest.mark.parametrize('label', ['run1', 'mrs2_unmasked_null_10k', 'mrs2_masked10_null_10k'])
def test_upload_receipt_is_last_and_requires_full_readback(tmp_path, vm, monkeypatch, label):
    backend = Backend()
    uploads = []

    def put(folder, parent, executable):
        assert executable == backend.executable
        remote = remote_join(parent, folder.name)
        uploads.append(folder.name)
        for path in folder.rglob('*'):
            if path.is_file():
                backend.objects[remote_join(remote, str(path.relative_to(folder)))] = path.read_bytes()
        return remote

    monkeypatch.setattr(vm, 'upload_tree', put)
    report = delivery(tmp_path, label=label)
    receipt = vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    assert receipt['destination'].startswith(f'i:/processed/{label}_pilot_')
    assert uploads == ['flight_products', 'delivery_metadata', 'completion']
    assert backend.downloads[-1] == receipt['completion_receipt']
    saved = json.loads(backend.objects[receipt['completion_receipt']])
    assert saved['verification'] == 'full remote SHA256 readback'
    assert len(saved['objects']) == receipt['verified_objects'] == 3
    original = receipt['destination']
    (Path(report['flight_products']) / 'flight/product.img').write_bytes(b'changed QA or data')
    changed = vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    assert changed['destination'] != original
    assert receipt['completion_receipt'] in backend.objects


def test_corrupt_readback_and_incomplete_runs_never_publish_completion(tmp_path, vm, monkeypatch):
    backend = Backend()
    uploads = []

    def put(folder, parent, executable):
        remote = remote_join(parent, folder.name)
        uploads.append(folder.name)
        for path in folder.rglob('*'):
            if path.is_file():
                target = remote_join(remote, str(path.relative_to(folder)))
                backend.objects[target] = path.read_bytes()
                if path.suffix == '.img':
                    backend.corrupt = target
        return remote

    monkeypatch.setattr(vm, 'upload_tree', put)
    report = delivery(tmp_path)
    with pytest.raises(RuntimeError, match='Remote readback mismatch'):
        vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    assert uploads == ['flight_products']
    assert not any('campaign_complete.json' in key for key in backend.objects)
    report['status'] = 'incomplete'
    with pytest.raises(ValueError, match='Incomplete'):
        vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')


def test_no_large_transfers_without_complete_reviewed_contracts(tmp_path, vm):
    backend = Backend()
    inventory = SimpleNamespace(discovery_complete=True,
                                eligible_packages=[SimpleNamespace(remote_package_path='i:/missing', package_name='missing')])
    with pytest.raises(KeyError):
        vm.run_vm_campaign(inventory, {}, work=tmp_path, run_id='test', backend=backend,
                           manifest=tmp_path / 'manifest.csv', polygons=None,
                           translation_registry=tmp_path / 'registry.json')
    assert backend.downloads == []


@pytest.mark.parametrize("identity_mode", [False, True, "baseline", "baseline_original", "post_translation"])
def test_vm_pilot_from_datastore_through_real_producer_and_resume(tmp_path, vm, identity_mode):
    """No producer/QA doubles: only the remote service is replaced by a byte store."""
    from tests.test_drone_campaign_inputs import inputs, WAVES
    from spectralbridge.pipelines.drone import convert_drone_tiff_to_h5, derive_drone_flight_stem
    from spectralbridge.drone_campaign_inputs import file_sha256

    source, geometry, mask, calibration = inputs(tmp_path)
    original_h5 = tmp_path / 'original.h5'
    convert_drone_tiff_to_h5(
        source, output_h5_path=original_h5, wavelengths_nm=WAVES, fwhm_nm=[10] * 10,
        radiometry=dict(scale=.0001, offset=0, status='VALID', provenance='Synthetic source'),
        solar_zenith_deg=35, solar_azimuth_deg=145, sensor_zenith_deg=0, sensor_azimuth_deg=0)
    package_path = 'i:/rasters/TEST-08-14-23-ExportPackage'
    camera_collection = 'i:/original/TEST-08-14-23-ExportPackage'
    backend = Backend()
    backend.objects[package_path + '/original.h5'] = original_h5.read_bytes()
    backend.objects[package_path + '/aligned_orthomosaic.tif'] = source.read_bytes()
    for name in ['aligned_slope.tif', 'aligned_aspect.tif']:
        # The recipe validates grid placement; this pilot explicitly requests no
        # terrain/BRDF stage. Those stages are covered by the full science pilot.
        backend.objects[package_path + '/' + name] = Path(geometry['surface']).read_bytes()
    camera_name = 'TEST-camera-locations.csv'
    backend.objects[camera_collection + '/' + camera_name] = Path(geometry['camera_locations']).read_bytes()
    for role, path in [('surface', geometry['surface']), ('camera_index', geometry['camera_index']), ('processing_mask', mask['path'])]:
        backend.objects[f'i:/auxiliary/{role}.tif'] = Path(path).read_bytes()
    package = SimpleNamespace(remote_package_path=package_path, package_name='TEST-08-14-23-ExportPackage',
                              h5_name='original.h5', year=2023, flight_stem=derive_drone_flight_stem(source))
    inventory = SimpleNamespace(discovery_complete=True, eligible_packages=[package])
    calibration['source_sha256'] = file_sha256(original_h5)
    if identity_mode is True:
        from spectralbridge.drone_campaign_inputs import identity_test_brightness
        calibration = identity_test_brightness(flight_id=package.flight_stem,
                                             source_sha256=file_sha256(original_h5), wavelengths_nm=WAVES)
    provider = tmp_path / 'brightness.json'
    provider.write_text(json.dumps(calibration))
    manifest = tmp_path / 'manifest.csv'
    manifest.write_text('Plot,Day of data collection,Mean Time of data collection (24 hr clock)\nTEST,2023-08-14,18:00:00\n')
    from tests.test_drone_translation import _write_coefficients
    registry = _write_coefficients(tmp_path / 'registry.parquet')
    contract = dict(source_sha256=file_sha256(original_h5), wavelengths_nm=WAVES,
                    source_radiometry=dict(scale=.0001, offset=0, status='VALID', provenance='Synthetic source'),
                    brightness_json=str(provider), camera_collection=camera_collection,
                    camera_geometry=geometry, processing_mask=mask,
                    auxiliary_sources={role: f'i:/auxiliary/{role}.tif' for role in ['surface', 'camera_index', 'processing_mask']},
                    pipeline=dict(apply_topo=False, apply_brdf=False, extraction_mode='full', parquet_chunk_size=32))
    storage_factor = 10000.0 if identity_mode in {'baseline', 'baseline_original'} else 1000.0
    options = dict(output_scale_factor=storage_factor, work=tmp_path / 'vm', run_id='pilot', backend=backend, manifest=manifest,
                   polygons=None, translation_registry=registry, targets=('Landsat_8_OLI',), scope='calibration_baseline' if identity_mode in {'baseline', 'baseline_original'} else 'integration_test' if identity_mode else 'pilot')
    if identity_mode in {'baseline', 'baseline_original'}:
        contract.update(brightness_mode='none', brightness_json=None)
    if identity_mode == 'post_translation':
        import geopandas as gpd
        import rasterio
        from shapely.geometry import box
        with rasterio.open(source) as raster:
            polygons = gpd.GeoDataFrame({'species': ['Synthetic_species'], 'polygon_id': [1]},
                                       geometry=[box(*raster.bounds)], crs=raster.crs)
        polygon_path = tmp_path / 'crowns.geojson'
        polygons.to_file(polygon_path, driver='GeoJSON')
        contract['pipeline']['extraction_mode'] = 'polygon'
        options['polygons'] = polygon_path
        contract.update(brightness_mode='post_translation', brightness_json=None,
                        translation_brightness_system_pair='micasense_to_hls_niwo_20230814_masked',
                        translation_brightness_provenance='Synthetic masked pilot tests the supplied percent application, not empirical applicability.')
        options['scope'] = 'pilot'
    if identity_mode == 'baseline_original':
        import numpy as np
        import rasterio
        from rasterio.enums import ColorInterp
        original_vendor = tmp_path / 'vendor.tif'
        with rasterio.open(source) as src:
            profile = dict(src.profile, count=11)
            data = src.read()
        with rasterio.open(original_vendor, 'w', **profile) as dst:
            dst.write(data, indexes=list(range(1, 11)))
            dst.write(np.full(data.shape[1:], 255, 'float32'), 11)
            dst.colorinterp = (ColorInterp.gray,) + (ColorInterp.undefined,) * 9 + (ColorInterp.alpha,)
        backend.objects['i:/vendor/source.tif'] = original_vendor.read_bytes()
        contract.update(source_sha256=file_sha256(original_vendor), vendor_original=dict(
            remote='i:/vendor/source.tif', spectral_bands=list(range(1, 11)), fwhm_nm=[10] * 10,
            source_radiometry=contract['source_radiometry'], storage_multiplier=1))
    report = vm.run_vm_campaign(inventory, {package_path: contract}, **options)
    assert report['status'] == 'complete', report
    if identity_mode == 'baseline_original':
        prepared = Path(options['work']) / 'prepared_sources/original_alpha/2023/TEST-08-14-23-ExportPackage'
        assert (prepared / 'aligned_slope.tif').is_file()
        assert (prepared / 'aligned_aspect.tif').is_file()
    flight = Path(report['flights'][package_path]['flight_dir'])
    image = next(flight.glob('*micasense_translated_to_*.img'))
    from spectralbridge.envi import hdr_to_dict
    from spectralbridge.radiometry import Radiometry
    target_header = hdr_to_dict(image.with_suffix('.hdr'))
    assert float(target_header['reflectance scale factor']) == storage_factor
    assert Radiometry.from_header(target_header).require_valid().scale == 1 / storage_factor
    stamp = image.stat().st_mtime_ns
    transfers = len(backend.downloads)
    repeated = vm.run_vm_campaign(inventory, {package_path: contract}, **options)
    assert repeated['status'] == 'complete', repeated
    assert repeated['run_root'] == report['run_root']
    assert image.stat().st_mtime_ns == stamp
    assert len(backend.downloads) == transfers
    if identity_mode in {'baseline', 'baseline_original'}:
        pipeline = json.loads((flight.parent / 'pipeline_result.json').read_text())
        assert not pipeline['qa_summary']['files'][0]['flags']['brightness_applied']
        assert pipeline['qa_summary']['brightness_adjustment_applied'] is False
        status = json.loads((flight / 'campaign_provenance/brightness_status.json').read_text())
        assert status['mode'] == 'none' and status['applied'] is False
        assert not (flight / 'campaign_provenance/provider_brightness.json').exists()
        assert not (flight / 'campaign_provenance/execution_brightness.json').exists()
        with pytest.raises(ValueError, match='requires explicit brightness_mode'):
            vm.run_vm_campaign(inventory, {package_path: dict(contract, brightness_json=str(provider))}, **options)
        return
    if identity_mode == 'post_translation':
        archived = Path(report['run_root']) / 'input_metadata'
        assert vm.file_sha256(archived / 'flight_manifest.csv') == vm.file_sha256(manifest)
        assert vm.file_sha256(archived / 'translation_registry.parquet') == vm.file_sha256(registry)
        assert (archived / 'micasense_to_hls_niwo_20230814_masked.json').is_file()
        evidence = json.loads((flight / 'campaign_provenance/post_translation_brightness.json').read_text())
        assert evidence['status'] == 'DRAFT'
        pipeline = json.loads((flight.parent / 'pipeline_result.json').read_text())
        assert pipeline['qa_summary']['files'][0]['flags']['brightness_requested']
        assert pipeline['qa_summary']['brightness_adjustment_requested']
        status = json.loads((flight / 'campaign_provenance/brightness_status.json').read_text())
        assert status['mode'] == 'post_translation' and status['applied']
        pilot_options = dict(manifest=manifest, polygons=options['polygons'], translation_registry=registry,
                             targets=('Landsat_8_OLI',), naming_style='micasense', output_scale_factor=storage_factor)
        vm.require_current_pilot(report, {package_path: contract}, **pilot_options)
        changed = dict(contract, translation_brightness_provenance='Changed applicability declaration')
        with pytest.raises(ValueError, match='Pilot is stale'):
            vm.require_current_pilot(report, {package_path: changed}, **pilot_options)
        result_path = flight.parent / 'pipeline_result.json'
        result = json.loads(result_path.read_text())
        result['qa_summary']['files'][0]['translation_products'][0]['brightness_adjustment']['sha256'] = 'wrong'
        with pytest.raises(RuntimeError, match='provenance differs'):
            vm.verify_flight(result, options['targets'], storage_factor, evidence)
        # Exercise real canonical discovery, polygon merge, compact bulk and reports.
        from drone_vm_closeout import finalize_vm_campaign
        campaign = dict(report, scope='campaign')
        configuration_path = Path(report['run_root']) / 'run_configuration.json'
        configuration = json.loads(configuration_path.read_text())
        configuration['scope'] = 'campaign'
        vm.write_json_atomic(configuration_path, configuration)
        campaign['signature'] = vm._identity(configuration)
        closed = finalize_vm_campaign(campaign, make_figures=False)
        assert closed['bulk_status'] == 'complete'
        import pyarrow.parquet as pq
        library = Path(closed['spectral_libraries']['oli'])
        assert pq.ParquetFile(library).metadata.num_rows > 0
        before = library.stat().st_mtime_ns
        assert finalize_vm_campaign(campaign, make_figures=False)['bulk_status'] == 'complete'
        assert library.stat().st_mtime_ns == before
        # Explicitly selected partial cohort: preserve immutable sources and failure evidence.
        from drone_vm_subset import finalize_successful_subset
        failed_key = 'i:/source/failed-export'
        configuration['contracts'][failed_key] = {}
        vm.write_json_atomic(configuration_path, configuration)
        parent = dict(campaign, status='incomplete', signature=vm._identity(configuration),
                      flights={**campaign['flights'], failed_key: {'status': 'blocked_or_failed', 'error': 'Synthetic unsupported fit'}})
        subset = finalize_successful_subset(parent, excluded_packages=[failed_key], reason='Synthetic explicit user subset',
                                            work=tmp_path / 'subset', make_figures=False)
        assert subset['cohort']['included_count'] == 1 and subset['cohort']['excluded_count'] == 1
        assert subset['bulk_status'] == 'complete' and parent['status'] == 'incomplete'
        assert pq.ParquetFile(subset['spectral_libraries']['oli']).metadata.num_rows > 0
        delivered = Path(subset['flight_products'])
        copied_image = next(delivered.rglob('*micasense_translated_to_*.img'))
        assert copied_image.read_bytes() == image.read_bytes() and image.stat().st_mtime_ns == stamp
        assert (Path(subset['run_root']) / 'input_metadata/cohort_membership.json').is_file()
        # A changed bound metadata file must fail before scientific production.
        staged = Path(options['work']) / 'staged_sources/2023_TEST-08-14-23-ExportPackage'
        source_ids = json.loads((staged / 'source_inventory.json').read_text())['sources']
        source_ids['original.h5'] = '0' * 64
        for metadata, reason in [({'source_files': source_ids}, 'Source bytes changed'),
                                 ({'camera': {'source_sha256': '0' * 64}}, 'Camera bytes changed'),
                                 ({'surface_sha256': '0' * 64}, 'surface bytes changed')]:
            damaged = dict(contract, source_metadata=metadata)
            failed = vm.run_vm_campaign(inventory, {package_path: damaged}, **options)
            assert failed['status'] == 'incomplete'
            assert reason in failed['flights'][package_path]['error']
        return
    assert (flight / 'campaign_provenance/provider_brightness.json').exists()
    original_receipt = json.loads((flight / 'campaign_provenance/provider_brightness.json').read_text())
    assert original_receipt['source_sha256'] == file_sha256(original_h5)
    pilot_options = dict(manifest=manifest, polygons=None, translation_registry=registry,
                         targets=('Landsat_8_OLI',), naming_style='micasense', output_scale_factor=1000.0)
    if identity_mode:
        with pytest.raises(ValueError, match='completed one-flight VM pilot'):
            vm.require_current_pilot(report, {package_path: contract}, **pilot_options)
        for scope in ['pilot', 'campaign']:
            with pytest.raises(ValueError, match='restricted to integration_test'):
                vm.run_vm_campaign(inventory, {package_path: contract}, **dict(options, scope=scope))
        return
    vm.require_current_pilot(report, {package_path: contract}, **pilot_options)
    calibration['bands'][0]['gain'] += .02
    provider.write_text(json.dumps(calibration))
    with pytest.raises(ValueError, match='Pilot is stale'):
        vm.require_current_pilot(report, {package_path: contract}, **pilot_options)
    changed = vm.run_vm_campaign(inventory, {package_path: contract}, **options)
    assert changed['status'] == 'complete', changed
    assert changed['run_root'] != report['run_root']
    assert image.exists()  # Previous calibrated products are preserved.


def test_production_notebook_is_portable_clean_and_requires_explicit_execution():
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / 'examples/drone_cyverse_production.ipynb').read_text())
    sources = []
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            compile(source, 'VM production cell', 'exec')
            assert cell['execution_count'] is None and cell['outputs'] == []
            sources.append(source)
    code = '\n'.join(sources)
    for flag in ['REMOTE_READS', 'STAGE_PILOT_INPUTS', 'RUN_PILOT', 'RUN_ALL', 'UPLOAD']:
        assert f'{flag} = False' in code
    assert '/Users/' not in code
    assert 'PILOT_QA_REVIEWED' in code and 'upload_verified_campaign' in code
    assert 'aop_derived_micasense_to_landsat_fractional_reflectance_registry.json' in code


def test_identity_test_products_cannot_publish_campaign(tmp_path, vm):
    report = delivery(tmp_path)
    report['scope'] = 'integration_test'
    backend = Backend()
    with pytest.raises(ValueError, match='Identity test products'):
        vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    assert backend.downloads == []


def test_scientific_block_reason_is_preserved_in_vm_error(vm):
    result = dict(status='incomplete', blocked=1, qa_summary=dict(files=[dict(
        correction_failure_reason='BRDF INVALID: application predictions unresolved')]))
    with pytest.raises(RuntimeError, match='BRDF INVALID: application predictions unresolved'):
        vm.verify_flight(result, ['Landsat_8_OLI'], 1000)


@pytest.mark.parametrize('change,targets,match', [
    ({'brightness_json': 'affine.json'}, ('Landsat_8_OLI',), 'double application'),
    ({'translation_brightness_system_pair': 'landsat_to_micasense'}, ('Landsat_8_OLI',), 'Unsupported'),
    ({}, ('Landsat_8_OLI', 'Landsat_9_OLI-2'), 'only Landsat_8_OLI'),
    ({'processing_mask': None}, ('Landsat_8_OLI',), 'processing_mask'),
    ({'translation_brightness_provenance': ' '}, ('Landsat_8_OLI',), 'applicability'),
    ({'brightness_mode': 'none'}, ('Landsat_8_OLI',), 'brightness_mode'),
])
def test_post_translation_contract_fails_before_transfer(vm, tmp_path, change, targets, match):
    contract = dict(brightness_mode='post_translation', brightness_json=None,
                    translation_brightness_system_pair='micasense_to_hls_niwo_20230814_masked',
                    translation_brightness_provenance='Explicit synthetic applicability declaration',
                    processing_mask={'path': str(tmp_path / 'mask.tif')})
    with pytest.raises(ValueError, match=match):
        vm._post_translation_brightness(dict(contract, **change), targets)


def test_post_translation_mask_bytes_participate_in_identity(vm, tmp_path):
    mask = tmp_path / 'mask.tif'
    mask.write_bytes(b'synthetic mask bytes')
    contract = dict(brightness_mode='post_translation', brightness_json=None,
                    translation_brightness_system_pair='micasense_to_hls_niwo_20230814_masked',
                    translation_brightness_provenance='Explicit synthetic applicability declaration',
                    processing_mask={'path': str(mask)})
    first = vm._brightness_contract_identity(contract, ('Landsat_8_OLI',))
    mask.write_bytes(b'changed synthetic mask bytes')
    changed = vm._brightness_contract_identity(contract, ('Landsat_8_OLI',))
    assert first['translation_brightness_mask_sha256'] != changed['translation_brightness_mask_sha256']
    assert first['translation_brightness_record'] == changed['translation_brightness_record']


def test_campaign_template_shares_general_niwo_calibration_across_sites(tmp_path, vm):
    import ast

    notebook = json.loads((Path(__file__).resolve().parents[1] / 'examples/drone_cyverse_production.ipynb').read_text())
    code = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
    settings = next(s for s in code if "BRIGHTNESS_SYSTEM_PAIR =" in s)
    names = {'BRIGHTNESS_SYSTEM_PAIR', 'BRIGHTNESS_APPLICATION_PROVENANCE', 'TARGETS'}
    shared = {node.targets[0].id: ast.literal_eval(node.value)
              for node in ast.parse(settings).body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id in names}
    catalog = tmp_path / 'catalog.json'
    catalog.write_text(json.dumps(dict(verification_date='2026-12-03', summary={}, packages=[])))
    reviewed = tmp_path / 'reviewed.json'
    reviewed.write_text('Preserve reviewed contracts')
    packages = [SimpleNamespace(remote_package_path=f'i:/rasters/{site}', year=year)
                for site, year in [('OTHER_SITE_2023', 2023), ('ANOTHER_SITE_2024', 2024)]]
    env = dict(shared, json=json, VERIFIED_PATH_CATALOG=catalog,
               inventory=SimpleNamespace(eligible_packages=packages), WORK=tmp_path,
               RUN_ID='campaign', CAMERA_SOURCES={2023: 'i:/cameras/2023', 2024: 'i:/cameras/2024'},
               CONTRACTS_JSON=reviewed, write_json_atomic=vm.write_json_atomic)
    for package in packages:
        package.package_name = package.remote_package_path.rsplit('/', 1)[-1]
    exec(compile(next(s for s in code if 'template = {}' in s), 'campaign template', 'exec'), env)
    assert shared['TARGETS'] == ('Landsat_8_OLI',)
    assert len(env['template']) == 2
    for contract in env['template'].values():
        assert contract['brightness_json'] is None
        assert contract['brightness_mode'] == 'post_translation'
        assert contract['translation_brightness_system_pair'] == 'micasense_to_hls_niwo_20230814_masked'
        assert contract['translation_brightness_provenance'] == shared['BRIGHTNESS_APPLICATION_PROVENANCE']
        assert 'intended generally' in contract['translation_brightness_provenance']
        assert contract['source_radiometry'] is None and contract['processing_mask'] is None
    assert reviewed.read_text() == 'Preserve reviewed contracts'


def test_campaign_upload_includes_bulk_libraries_and_rejects_corruption(tmp_path, vm, monkeypatch):
    backend = Backend()
    report = delivery(tmp_path)
    report.update(scope='campaign')
    with pytest.raises(ValueError, match='completed bulk'):
        vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    bulk = Path(report['run_root']) / 'bulk_products'
    bulk.mkdir()
    library = bulk / 'library.parquet'
    library.write_bytes(b'synthetic intentional library')
    (bulk / 'bulk_manifest.json').write_text(json.dumps(dict(campaign_signature=report['signature'], products={
        'library.parquet': dict(bytes=library.stat().st_size, sha256=vm.file_sha256(library))})))
    report.update(bulk_status='complete', bulk_products=str(bulk))
    uploads = []

    def put(folder, parent, executable):
        remote = remote_join(parent, folder.name)
        uploads.append(folder.name)
        for path in folder.rglob('*'):
            if path.is_file():
                backend.objects[remote_join(remote, str(path.relative_to(folder)))] = path.read_bytes()
        return remote

    monkeypatch.setattr(vm, 'upload_tree', put)
    receipt = vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    assert uploads == ['flight_products', 'bulk_products', 'delivery_metadata', 'completion']
    assert backend.downloads[-1] == receipt['completion_receipt']
    assert any('/bulk_products/library.parquet' in path for path in backend.downloads)
    library.write_bytes(b'corrupt')
    uploads.clear()
    with pytest.raises(ValueError, match='changed or missing'):
        vm.upload_verified_campaign(report, backend=backend, remote_results_parent='i:/processed')
    assert not uploads


def test_library_checkpoint_repairs_corruption_without_rewriting_valid_data(tmp_path, vm):
    from drone_vm_closeout import _merge_library
    import pyarrow as pa
    import pyarrow.parquet as pq
    source = tmp_path / 'source.parquet'
    table = pa.table({'species': ['invented'], 'micasense_b001_wl0443nm': [.2]})
    table = table.replace_schema_metadata({b'spectralbridge.reflectance_units': b'physical_reflectance_v1'})
    pq.write_table(table, source)
    destination = tmp_path / 'library.parquet'
    _merge_library([source], destination)
    stamp = destination.stat().st_mtime_ns
    destination.with_suffix('.sources.json').write_text('{broken')
    _merge_library([source], destination)
    assert destination.stat().st_mtime_ns == stamp
    destination.write_bytes(b'broken dataset')
    _merge_library([source], destination)
    assert pq.read_table(destination)['micasense_b001_wl0443nm'].to_pylist() == [.2]


def test_all_flights_notebook_preserves_campaign_order_and_upload_restart():
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / 'examples/drone_cyverse_all_flights.ipynb').read_text())
    sources = []
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            compile(source, 'CyVerse all-flights notebook', 'exec')
            assert cell['execution_count'] is None and cell['outputs'] == []
            sources.append(source)
    code = '\n'.join(sources)
    assert '/Users/' not in code and '/private/tmp/' not in code
    for flag in ['REMOTE_READS', 'PREPARE_CONTRACTS', 'RUN_PILOT', 'RUN_ALL', 'UPLOAD']:
        assert f'{flag} = False' in code
    assert 'PILOT_QA_REVIEWED = False' in code
    assert 'DELIVER_COMPLETE_CAMPAIGN = True' in code
    assert code.index('prepare_vm_contracts(inventory') < code.index("scope='pilot'")
    assert code.index("scope='campaign'") < code.index('campaign = finalize_vm_campaign(')
    assert code.index('campaign = finalize_vm_campaign(') < code.index("'completed_campaign.json'")
    assert code.index("'completed_campaign.json'") < code.index('campaign_delivery = upload_verified_campaign(')
    assert "campaign.get('bulk_status') == 'complete'" in code
    assert "Path(saved['run_root']) / 'campaign_result.json'" in code
    assert 'AOP_half_diameter' in code and 'UAS_half_diameter' in code
    assert 'RUN_MRS2' not in code and 'RUN_NIWO_BRIGHTNESS_PILOT' not in code


@pytest.mark.parametrize('filename', ['drone_cyverse_all_flights.ipynb', 'drone_cyverse_production.ipynb'])
def test_notebook_repository_discovery_has_override_and_actionable_error(tmp_path, monkeypatch, filename):
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / 'examples' / filename).read_text())
    source = next(''.join(c['source']) for c in notebook['cells']
                  if c['cell_type'] == 'code' and 'def find_repository' in ''.join(c['source']))
    # Execute the actual notebook resolver without running configuration or I/O stages.
    namespace = {'Path': Path}
    start = source.index('def find_repository')
    end = source.index('\nREPO = find_repository(REPO)')
    exec(source[start:end], namespace)
    find = namespace['find_repository']
    checkout = tmp_path / 'checkout'
    (checkout / 'src/spectralbridge').mkdir(parents=True)
    (checkout / 'pyproject.toml').write_text('[project]\n')
    (checkout / 'examples').mkdir()
    monkeypatch.chdir(checkout / 'examples')
    assert find() == checkout
    monkeypatch.chdir(tmp_path)
    assert find(checkout) == checkout
    with pytest.raises(FileNotFoundError, match='Set REPO above'):
        find()
    with pytest.raises(FileNotFoundError, match='transfer the matching full checkout'):
        find(tmp_path / 'missing')


def test_all_flights_notebook_search_finds_only_checkouts_and_bounds_work(tmp_path):
    import subprocess

    notebook = json.loads((Path(__file__).resolve().parents[1] /
                           'examples/drone_cyverse_all_flights.ipynb').read_text())
    source = next(''.join(c['source']) for c in notebook['cells']
                  if c['cell_type'] == 'code' and 'def search_repositories' in ''.join(c['source']))
    namespace = {}
    exec(source[:source.index("print('Notebook working directory:")], namespace)
    search = namespace['search_repositories']
    assert search(tmp_path) == []
    unrelated = tmp_path / 'unrelated'
    unrelated.mkdir()
    (unrelated / 'pyproject.toml').touch()
    checkout = tmp_path / 'spectralbridge'
    (checkout / 'src/spectralbridge').mkdir(parents=True)
    (checkout / 'pyproject.toml').touch()
    assert search(tmp_path) == [checkout]
    assert search(tmp_path, max_depth=1) == []
    assert 'timeout=60' in source and 'except subprocess.TimeoutExpired' in source
    assert namespace['subprocess'] is subprocess
