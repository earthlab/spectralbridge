"""Restart-safe VM orchestration using existing drone processing and transfer APIs.

One ExportPackage is staged/processed at a time; raw sources are never uploaded
as processed results. Output roots are immutable configuration identities. Actual
camera/clock/calibration declarations belong to each flight, not global guesses.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from spectralbridge.bulk.provenance import write_json_atomic
from spectralbridge.drone_campaign_inputs import (
    brightness_record, compose_brightness_calibration, file_sha256, IDENTITY_TEST_PURPOSE,
)
from spectralbridge.remote import remote_join, remote_parent

from drone_cloud_workflow import download_sources, prepare_reference, prepare_alpha_aware_vendor_reference, link_reference_terrain, upload_tree
from drone_vm_readiness import camera_entry, stage_camera


def _identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()



def _post_translation_brightness(contract, targets):
    """Resolve explicit NIWO-derived percent gains, separately from source decoding."""
    selection = contract.get('translation_brightness_system_pair')
    if contract.get('brightness_mode') != 'post_translation':
        if selection is not None:
            raise ValueError('Translation brightness requires brightness_mode=post_translation')
        return None
    if contract.get('brightness_json') is not None:
        raise ValueError('Post-translation mode requires brightness_json=None; no affine double application')
    if selection != 'micasense_to_hls_niwo_20230814_masked':
        raise ValueError('Unsupported post-translation brightness system pair')
    if tuple(targets) != ('Landsat_8_OLI',):
        raise ValueError('NIWO post-translation brightness requires only Landsat_8_OLI')
    if not contract.get('processing_mask'):
        raise ValueError('Masked NIWO brightness requires an explicit processing_mask')
    if not str(contract.get('translation_brightness_provenance', '')).strip():
        raise ValueError('Post-translation brightness requires per-flight applicability provenance')
    from importlib import resources
    raw = resources.files('spectralbridge.data.brightness').joinpath(selection + '.json').read_bytes()
    return dict(system_pair=selection, sha256=hashlib.sha256(raw).hexdigest(),
                configuration=json.loads(raw), stage='post_affine_translation', status='DRAFT')


def _brightness_contract_identity(contract, targets):
    record = brightness_record(contract['brightness_json']) if contract['brightness_json'] is not None else None
    identity = dict(contract, brightness_record=record)
    post = _post_translation_brightness(contract, targets)
    if post is not None:
        identity['translation_brightness_record'] = post
        mask = contract.get('processing_mask', {}).get('path')
        if mask and Path(mask).is_file():
            identity['translation_brightness_mask_sha256'] = file_sha256(mask)
    return identity

def stage_auxiliary(backend, remote, destination):
    """Resume one auxiliary transfer against remote identity and local SHA-256."""
    parent, name = remote_parent(remote), remote.rsplit('/', 1)[-1]
    if name in {'', '.', '..'}:
        raise ValueError('Auxiliary source must name a remote file')
    entries = [e for e in backend.list_directory(parent) if not e.is_collection and e.name == name]
    if len(entries) != 1 or not entries[0].size_bytes:
        raise ValueError(f'Expected one sized auxiliary: {remote}')
    entry = entries[0]
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    receipt = destination.with_name(destination.name + '.transfer.json')
    previous = json.loads(receipt.read_text()) if receipt.exists() else {}
    if destination.is_file() and previous.get('remote') == entry.to_dict() and previous.get('sha256') == file_sha256(destination):
        return destination
    temporary = destination.with_name(destination.name + '.part')
    try:
        backend.download_file(entry.path, temporary)
        if temporary.stat().st_size != entry.size_bytes:
            raise ValueError(f'Incomplete auxiliary transfer: {remote}')
        digest = file_sha256(temporary)
        if destination.is_file() and file_sha256(destination) == digest:
            temporary.unlink()
        else:
            temporary.replace(destination)
        write_json_atomic(receipt, dict(remote=entry.to_dict(), sha256=digest))
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def verify_flight(result, targets, output_scale_factor, translation_brightness=None):
    """Require produced rasters and QA, not a successful function return alone."""
    from spectralbridge.envi import hdr_to_dict
    from spectralbridge.radiometry import library_radiometry
    from spectralbridge.utils_checks import is_valid_envi_pair

    if result.get('failed') or result.get('blocked') or result.get('status') != 'complete':
        reasons = [a.get('correction_failure_reason') or a.get('status', 'unknown stage failure')
                   for a in result.get('qa_summary', {}).get('files', [])]
        detail = '; '.join(str(r) for r in reasons)
        raise RuntimeError('Flight has failed or scientifically blocked stages' + (': ' + detail if detail else ''))
    files = result['qa_summary']['files']
    if len(files) != 1 or result['qa_summary'].get('qa_render_error'):
        raise RuntimeError('Expected one flight with completed QA rendering')
    audit = files[0]
    products = audit['translation_products']
    if sorted(p['target_sensor'] for p in products) != sorted(targets):
        raise RuntimeError('Missing, duplicate or unexpected translation targets')
    required = [audit['qa_plot_path'], audit['qa_json_path'], result['qa_summary_path']]
    required += audit.get('translation_qa_paths', [])
    if len(audit.get('translation_qa_paths', [])) != 2 * len(products):
        raise RuntimeError('Every translation requires PNG and JSON QA')
    for product in products:
        image, header = Path(product['output_img']), Path(product['output_hdr'])
        if not is_valid_envi_pair(image, header):
            raise RuntimeError(f'Invalid translation pair: {image}')
        radiometry = library_radiometry(image)
        if radiometry.scale != 1.0 / output_scale_factor or radiometry.offset != 0.0:
            raise RuntimeError('Translation storage/physical unit contract differs from request')
        metadata = hdr_to_dict(header)
        if float(metadata['reflectance scale factor']) != output_scale_factor:
            raise RuntimeError('Translation divisor metadata differs from request')
        if translation_brightness is not None:
            persisted = json.loads(Path(product['provenance_json']).read_text())
            embedded = json.loads(str(metadata['translation metadata']).removeprefix('json:'))
            if any(record.get('brightness_adjustment') != translation_brightness
                   for record in (product, persisted, embedded)):
                raise RuntimeError('Post-translation brightness provenance differs from request')
            if not audit.get('flags', {}).get('brightness_applied'):
                raise RuntimeError('Post-translation brightness missing from flight audit')
        required.extend([str(image), str(header), product['provenance_json']])
    for path in required:
        path = Path(path)
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f'Missing required product/QA artifact: {path}')
    return Path(audit['flight_dir'])


def require_current_pilot(pilot, contracts, *, manifest, polygons, translation_registry,
                          targets, naming_style, output_scale_factor):
    """Reject a prior pilot when reviewed inputs, delivery or implementation change."""
    if pilot is None or pilot.get('scope') != 'pilot' or pilot.get('status') != 'complete' or len(pilot.get('flights', {})) != 1:
        raise ValueError('A completed one-flight VM pilot is required before campaign execution')
    root = Path(pilot['run_root'])
    configuration = json.loads((root / 'run_configuration.json').read_text())
    if _identity(configuration) != pilot['signature']:
        raise ValueError('Pilot configuration integrity mismatch')
    for key, previous in configuration['contracts'].items():
        contract = contracts.get(key)
        if contract is None or _brightness_contract_identity(contract, targets) != previous:
            raise ValueError('Pilot is stale: source/calibration/geometry contract changed')
    expected = dict(manifest_sha256=file_sha256(manifest),
                    polygon_sha256=file_sha256(polygons) if polygons is not None else None,
                    registry_sha256=file_sha256(translation_registry), targets=list(targets),
                    naming_style=naming_style, output_scale_factor=output_scale_factor)
    if any(configuration.get(key) != value for key, value in expected.items()):
        raise ValueError('Pilot is stale: manifest, registry or delivery contract changed')
    repo = Path(__file__).resolve().parents[1]
    for path, digest in configuration['implementation'].items():
        if file_sha256(repo / path) != digest:
            raise ValueError('Pilot is stale: processing implementation changed')
    crown_sources = Path(polygons).with_suffix('.sources.json') if polygons is not None else None
    crown_sources_sha = file_sha256(crown_sources) if crown_sources is not None and crown_sources.is_file() else None
    if configuration.get('polygon_sources_sha256') != crown_sources_sha:
        raise ValueError('Pilot is stale: crown source provenance changed')
    registry = Path(translation_registry)
    companion = registry.with_suffix('.json')
    companion_sha = file_sha256(companion) if companion != registry and companion.is_file() else None
    if configuration.get('registry_companion_sha256') != companion_sha:
        raise ValueError('Pilot is stale: translation registry metadata changed')
    for status in pilot['flights'].values():
        result = json.loads((Path(status['flight_dir']).parent / 'pipeline_result.json').read_text())
        verify_flight(result, targets, output_scale_factor,
                      configuration['contracts'][next(iter(configuration['contracts']))].get('translation_brightness_record'))


def run_vm_campaign(inventory, contracts, *, work, run_id, backend, manifest, polygons,
                    translation_registry, targets=('Landsat_8_OLI', 'Landsat_9_OLI-2'),
                    naming_style='micasense', output_scale_factor=1000.0, scope='campaign', pilot=None):
    """Execute explicit per-flight contracts, recording failures while others continue.

    Contracts supply source SHA256, source radiometry, provider brightness JSON,
    camera collection/geometry/auxiliary paths and explicit topo/BRDF choices.
    A missing contract fails before any large raster transfer. Changed provider
    JSON/registry/policies create a fresh output identity; prior results survive.
    """
    from spectralbridge.pipelines.drone import run_drone_pipeline, derive_drone_flight_stem
    from spectralbridge.drone_radiometry import radiometry_from_source_encoding
    from spectralbridge.radiometry import Radiometry
    from spectralbridge.drone_translation import load_drone_translation_plans

    if scope not in {'campaign', 'pilot', 'integration_test', 'calibration_baseline'} or (scope in {'pilot', 'calibration_baseline'} and len(inventory.eligible_packages) != 1):
        raise ValueError('Scope must be campaign, integration_test or exactly one pilot/calibration_baseline flight')
    if not inventory.discovery_complete or not inventory.eligible_packages:
        raise ValueError('Manifest inventory is incomplete or empty')
    if not targets or len(set(targets)) != len(targets):
        raise ValueError('Explicit unique translation targets required')
    # Validate the entire selected population before committing raster bandwidth.
    identity_contracts = {}
    for package in inventory.eligible_packages:
        key = package.remote_package_path
        contract = contracts[key]
        for required in ['source_sha256', 'source_radiometry', 'brightness_json', 'camera_collection', 'camera_geometry', 'pipeline']:
            if required not in contract:
                raise ValueError(f'{key} lacks {required}')
        for flag in ['apply_topo', 'apply_brdf']:
            if not isinstance(contract['pipeline'].get(flag), bool):
                raise ValueError(f'{key} requires explicit {flag}')
        allowed = {'apply_topo', 'apply_brdf', 'extraction_mode', 'parquet_chunk_size', 'drone_manifest_timezone'}
        if set(contract['pipeline']) - allowed:
            raise ValueError('Unsupported campaign pipeline options; never override source/QA gates')
        geometry = contract['camera_geometry']
        auxiliary = contract.get('auxiliary_sources', {})
        for field in ['assignment_policy', 'height_datum_provenance', 'max_view_zenith_deg', 'provenance']:
            if geometry.get(field) is None or not str(geometry[field]).strip():
                raise ValueError(f'{key}: missing camera policy {field}')
        roles = ['surface'] + (['camera_index'] if geometry['assignment_policy'] == 'reviewed_index' else [])
        for role in roles:
            if not auxiliary.get(role) and not geometry.get(role):
                raise ValueError(f'{key}: missing explicit {role} backing source')
        if geometry['assignment_policy'] == 'nearest_camera_scenario' and not geometry.get('assumption_acknowledgement'):
            raise ValueError(f'{key}: nearest-camera scenario acknowledgement required')
        post_brightness = _post_translation_brightness(contract, targets)
        if post_brightness is not None:
            if scope == 'integration_test' or scope == 'calibration_baseline':
                raise ValueError('Post-translation brightness requires pilot or campaign scope')
            record = None
        elif scope == 'calibration_baseline':
            if contract.get('brightness_mode') != 'none' or contract['brightness_json'] is not None:
                raise ValueError('Calibration baseline requires explicit brightness_mode=none and no brightness JSON')
            record = None
        else:
            if contract['brightness_json'] is None:
                raise ValueError('Only calibration_baseline scope permits no brightness JSON')
            record = brightness_record(contract['brightness_json'])
            if scope == 'integration_test' and record.get('purpose') != IDENTITY_TEST_PURPOSE:
                raise ValueError('Integration tests require explicitly marked identity stand-ins')
            if scope != 'integration_test' and record.get('purpose') == IDENTITY_TEST_PURPOSE:
                raise ValueError('Identity stand-ins are restricted to integration_test scope')
            if record.get('source_sha256') != contract['source_sha256']:
                raise ValueError(f'{key}: coefficient/source identity conflict')
            if record.get('status') != 'REVIEWED':
                raise ValueError(f'{key}: incoming brightness coefficients are not reviewed')
        declared_waves = contract['wavelengths_nm']
        base = contract['source_radiometry']
        base = radiometry_from_source_encoding(base).record() if 'input_encoding' in base else base
        Radiometry.from_record(base).require_valid()
        if record is not None:
            compose_brightness_calibration(record, flight_id=package.flight_stem,
                                           source_sha256=contract['source_sha256'],
                                           wavelengths_nm=declared_waves, source_radiometry=base)
        load_drone_translation_plans(translation_registry, source_wavelengths_nm=declared_waves, target_sensors=targets)
        identity_contracts[key] = _brightness_contract_identity(contract, targets)
    configuration = dict(schema_version=1, run_id=run_id, scope=scope, allow_no_polygon_overlap=True,
                         contracts=identity_contracts, manifest_sha256=file_sha256(manifest),
                         polygon_sha256=file_sha256(polygons) if polygons is not None else None,
                         registry_sha256=file_sha256(translation_registry), targets=list(targets),
                         naming_style=naming_style, output_scale_factor=output_scale_factor,
                         # Never reuse checkpoints from a different implementation.
                         implementation={str(p.relative_to(Path(__file__).resolve().parents[1])): file_sha256(p)
                                         for p in [Path(__file__), Path(__file__).parent / 'drone_cloud_workflow.py',
                                                   Path(run_drone_pipeline.__code__.co_filename),
                                                   *[Path(__file__).resolve().parents[1] / 'src/spectralbridge' / name
                                                     for name in ['drone_campaign_inputs.py', 'corrections.py', 'topographic.py',
                                                                  'drone_translation.py', 'drone_view_geometry.py', 'radiometry.py',
                                                                  'drone_radiometry.py', 'neon_cube.py', 'io/neon.py',
                                                                  'envi_writer.py', 'qa_plots.py', 'drone_qa.py']]]})
    registry = Path(translation_registry)
    companion = registry.with_suffix('.json')
    configuration['registry_companion_sha256'] = file_sha256(companion) if companion != registry and companion.is_file() else None
    crown_sources = Path(polygons).with_suffix('.sources.json') if polygons is not None else None
    configuration['polygon_sources_sha256'] = file_sha256(crown_sources) if crown_sources is not None and crown_sources.is_file() else None
    if scope == 'campaign':
        require_current_pilot(pilot, contracts, manifest=manifest, polygons=polygons,
                              translation_registry=translation_registry, targets=targets,
                              naming_style=naming_style, output_scale_factor=output_scale_factor)
    signature = _identity(configuration)
    work = Path(work)
    root = work / run_id / signature[:16]
    root.mkdir(parents=True, exist_ok=True)
    write_json_atomic(root / 'run_configuration.json', configuration)
    inputs = root / 'input_metadata'
    inputs.mkdir(exist_ok=True)
    shutil.copy2(manifest, inputs / 'flight_manifest.csv')
    shutil.copy2(registry, inputs / ('translation_registry' + registry.suffix))
    if polygons is not None:
        polygon_file = Path(polygons)
        shutil.copy2(polygon_file, inputs / ('crown_polygons' + polygon_file.suffix))
        if file_sha256(inputs / ('crown_polygons' + polygon_file.suffix)) != configuration['polygon_sha256']:
            raise ValueError('Crown polygons changed during run initialization')
        polygon_sources = polygon_file.with_suffix('.sources.json')
        if polygon_sources.is_file():
            shutil.copy2(polygon_sources, inputs / 'crown_sources.json')
            if file_sha256(inputs / 'crown_sources.json') != configuration['polygon_sources_sha256']:
                raise ValueError('Crown source provenance changed during initialization')
            for source in json.loads(polygon_sources.read_text()).get('sources', {}).values():
                path = Path(source['path']).resolve()
                if not path.is_relative_to(polygon_file.parent.resolve()) or path.suffix != '.geojson' or file_sha256(path) != source['sha256']:
                    raise ValueError('Original crown source is outside input ownership or changed')
                (inputs / 'original_crowns').mkdir(exist_ok=True)
                shutil.copy2(path, inputs / 'original_crowns' / path.name)

    if file_sha256(inputs / 'flight_manifest.csv') != configuration['manifest_sha256'] or file_sha256(inputs / ('translation_registry' + registry.suffix)) != configuration['registry_sha256']:
        raise ValueError('Manifest or registry changed during run initialization')
    if configuration['registry_companion_sha256'] is not None:
        shutil.copy2(companion, inputs / 'translation_registry.json')
        if file_sha256(inputs / 'translation_registry.json') != configuration['registry_companion_sha256']:
            raise ValueError('Translation registry metadata changed during initialization')
    from importlib import resources
    for contract in identity_contracts.values():
        post = contract.get('translation_brightness_record')
        if post is not None:
            raw = resources.files('spectralbridge.data.brightness').joinpath(post['system_pair'] + '.json').read_bytes()
            if hashlib.sha256(raw).hexdigest() != post['sha256']:
                raise ValueError('Brightness resource changed during initialization')
            (inputs / (post['system_pair'] + '.json')).write_bytes(raw)
    write_json_atomic(inputs / 'acquisition_overrides.json', {
        key: contract['acquisition_override'] for key, contract in identity_contracts.items()
        if contract.get('acquisition_override')})

    statuses = {}
    report = dict(status='incomplete', scope=scope, signature=signature, run_root=str(root),
                  flight_products=str(root / 'flight_products'), flights=statuses,
                  targets=list(targets), output_scale_factor=output_scale_factor)
    for index, package in enumerate(inventory.eligible_packages, 1):
        key = package.remote_package_path
        contract = contracts[key]
        label = f'{package.year}_{package.package_name}'
        print(f'[VM drone] {index}/{len(inventory.eligible_packages)} {label}', flush=True)
        staging = work / 'staged_sources' / label
        prepared_base = work / 'prepared_sources'
        if contract.get('vendor_original'):
            prepared_base = prepared_base / 'original_alpha'
        prepared = prepared_base / str(package.year) / package.package_name
        output = root / 'flight_products' / label
        try:
            camera = camera_entry(backend, contract['camera_collection'], explicit_name=contract.get('camera_filename'))
            camera_meta = stage_camera(backend, camera, staging / 'camera',
                                       crs_override=contract['camera_geometry'].get('crs_override'),
                                       crs_override_provenance=contract['camera_geometry'].get('crs_override_provenance'),
                                       allow_duplicate_photo_ids=contract['camera_geometry']['assignment_policy'] == 'nearest_camera_scenario')
            expected_camera = contract.get('source_metadata', {}).get('camera', {}).get('source_sha256')
            if expected_camera and expected_camera != camera_meta['source_sha256']:
                raise ValueError('Camera bytes changed since per-flight metadata binding')
            download_sources(package, staging, backend,
                             bound_sources=contract.get("source_metadata", {}).get("source_files"))
            vendor = contract.get('vendor_original')
            if vendor is not None:
                original = stage_auxiliary(backend, vendor['remote'], staging / 'original_vendor_mosaic.tif')
                if file_sha256(original) != contract['source_sha256']:
                    raise ValueError('Original vendor source SHA256 does not match declaration')
                reference, derived_base = prepare_alpha_aware_vendor_reference(
                    original, staging / 'aligned_orthomosaic.tif', prepared,
                    spectral_bands=vendor['spectral_bands'],wavelengths_nm=contract['wavelengths_nm'],
                    source_radiometry=vendor['source_radiometry'],storage_multiplier=vendor['storage_multiplier'],
                    validity_policy=vendor.get('validity_policy', 'require_declared_alpha'))
                link_reference_terrain(reference,staging,prepared)
                declared_base = contract['source_radiometry']
                declared_base = radiometry_from_source_encoding(declared_base).record() if 'input_encoding' in declared_base else declared_base
                import numpy as np
                if (not np.allclose(derived_base['scale'],declared_base['scale'],rtol=1e-12,atol=0)
                        or not np.allclose(derived_base['offset'],declared_base['offset'],rtol=0,atol=1e-12)):
                    raise ValueError('Prepared original radiometry differs from execution declaration')
                tiff_options = dict(tiff_wavelengths_nm=contract['wavelengths_nm'],tiff_fwhm_nm=vendor['fwhm_nm'])
            else:
                actual_source = staging / package.h5_name
                if file_sha256(actual_source) != contract['source_sha256']:
                    raise ValueError('Actual downloaded source does not match reviewed calibration SHA256')
                reference, tiff_options = prepare_reference(staging, package.h5_name, prepared, use_legacy_view=False)
            flight_id = derive_drone_flight_stem(reference)
            record = brightness_record(contract['brightness_json']) if contract['brightness_json'] is not None else None
            base = contract['source_radiometry']
            if 'input_encoding' in base:
                base = radiometry_from_source_encoding(base).record()
            else:
                base = Radiometry.from_record(base).require_valid().record()
            adapted = None
            if record is not None:
                compose_brightness_calibration(record, flight_id=flight_id, source_sha256=contract['source_sha256'],
                                               wavelengths_nm=tiff_options['tiff_wavelengths_nm'], source_radiometry=base)
                # The derived TIFF has exactly the source H5's retained numeric values.
                # Bind the execution copy to those bytes while preserving the original
                # provider declaration and its source derivation in provenance.
                adapted = dict(record, source_sha256=file_sha256(reference),
                               source_derivation=dict(original_source_sha256=contract['source_sha256'],
                                                      provider_declaration_sha256=_identity(record),
                                                      recipe_sha256=file_sha256(prepared / 'source_recipe.json')))
            geometry = dict(contract['camera_geometry'], camera_locations=camera_meta['path'])
            mask = dict(contract['processing_mask']) if contract.get('processing_mask') else None
            for field, remote in contract.get('auxiliary_sources', {}).items():
                path = stage_auxiliary(backend, remote, staging / 'auxiliary' / field / remote.rsplit('/', 1)[-1])
                if field == 'processing_mask':
                    if mask is None:
                        raise ValueError('Mask auxiliary supplied without an explicit mask policy')
                    mask['path'] = str(path)
                elif field in {'surface', 'camera_index'}:
                    expected = contract.get('source_metadata', {}).get(field + '_sha256')
                    if expected and file_sha256(path) != expected:
                        raise ValueError(f'{field} bytes changed since per-flight metadata binding')
                    geometry[field] = str(path)
                else:
                    raise ValueError(f'Unknown auxiliary role: {field}')
            result = run_drone_pipeline(
                reference, polygon_path=polygons, output_dir=output, radiometry=base,
                brightness_calibration=adapted, camera_geometry=geometry, processing_mask=mask,
                drone_manifest_path=manifest, require_solar_geometry=True,
                apply_translation=True, translation_coefficients=translation_registry,
                translation_target_sensors=targets, translation_naming_style=naming_style,
                translation_output_scale_factor=output_scale_factor,
                **({"translation_brightness_system_pair": contract["translation_brightness_system_pair"]}
                   if contract.get("brightness_mode") == "post_translation" else {}),
                merge_extractions=False, overwrite=False, raise_on_incomplete=False, allow_no_polygon_overlap=True,
                **contract['pipeline'], **tiff_options)
            write_json_atomic(output / 'pipeline_result.json', result)
            post_brightness = identity_contracts[key].get('translation_brightness_record')
            flight_dir = verify_flight(result, targets, output_scale_factor, post_brightness)
            provenance = flight_dir / 'campaign_provenance'
            provenance.mkdir(exist_ok=True)
            shutil.copy2(camera_meta['path'], provenance / Path(camera_meta['path']).name)
            shutil.copy2(prepared / 'source_recipe.json', provenance / 'source_recipe.json')
            if record is not None:
                write_json_atomic(provenance / 'provider_brightness.json', record)
                write_json_atomic(provenance / 'execution_brightness.json', adapted)
            if post_brightness is not None:
                write_json_atomic(provenance / 'post_translation_brightness.json', post_brightness)
            write_json_atomic(provenance / 'brightness_status.json', dict(
                mode='post_translation' if post_brightness is not None else 'none' if record is None else 'provider_affine',
                requested=record is not None or post_brightness is not None,
                applied=record is not None or post_brightness is not None,
                independent_brightness_calibration=False if post_brightness is not None or record is None else None))
            write_json_atomic(provenance / 'flight_contract.json', contract)
            write_json_atomic(provenance / 'camera_audit.json', camera_meta)
            for receipt in staging.rglob('*.transfer.json'):
                destination = provenance / 'transfers' / receipt.relative_to(staging)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(receipt, destination)
            statuses[key] = dict(status='complete', flight_dir=str(flight_dir))
        except Exception as exc:
            statuses[key] = dict(status='blocked_or_failed', error=f'{type(exc).__name__}: {exc}')
            print(f'[VM drone] {label}: {statuses[key]["error"]}', flush=True)
        write_json_atomic(root / 'campaign_result.json', report)
    if all(s['status'] == 'complete' for s in statuses.values()) and len(statuses) == len(inventory.eligible_packages):
        report['status'] = 'complete'
    write_json_atomic(root / 'campaign_result.json', report)
    return report


def upload_verified_campaign(report, *, backend, remote_results_parent):
    """Publish a complete run, read back SHA256 per object, then publish its receipt.

    Readback uses one temporary file at a time. Original/raw staging directories
    are outside this root. Changed configurations receive distinct destinations.
    """
    if report.get('scope') == 'integration_test':
        raise ValueError('Identity test products cannot be published as a verified campaign')
    if report.get('status') != 'complete' or not report.get('flights') or any(s.get('status') != 'complete' for s in report['flights'].values()):
        raise ValueError('Incomplete/empty campaign cannot be uploaded as complete')
    if report.get('scope') == 'campaign' and (report.get('bulk_status') != 'complete' or not report.get('bulk_products')):
        raise ValueError('Campaign upload requires completed bulk analysis and spectral libraries')
    root = Path(report['run_root']).resolve()
    products = Path(report['flight_products']).resolve()
    if not products.is_relative_to(root) or any(p.is_symlink() for p in root.rglob('*')):
        raise ValueError('Delivery must contain only durable run-owned files')
    folders = [products]
    if report.get('bulk_products'):
        bulk = Path(report['bulk_products']).resolve()
        if not bulk.is_relative_to(root) or not (bulk / 'bulk_manifest.json').is_file():
            raise ValueError('Missing or non-owned bulk product tree')
        manifest = json.loads((bulk / 'bulk_manifest.json').read_text())
        if manifest.get('campaign_signature') != report['signature']:
            raise ValueError('Bulk manifest belongs to another campaign')
        for name, saved in manifest.get('products', {}).items():
            path = (bulk / name).resolve()
            if not path.is_relative_to(bulk) or not path.is_file() or path.stat().st_size != saved['bytes'] or file_sha256(path) != saved['sha256']:
                raise ValueError(f'Bulk product changed or missing: {name}')
        folders.append(bulk)
    if (root / 'input_metadata').is_dir():
        folders.append(root / 'input_metadata')
    # Upload all processed individual and bulk/library products, never source staging.
    metadata = root / 'delivery_metadata'
    metadata.mkdir(exist_ok=True)
    for name in ['run_configuration.json', 'campaign_result.json']:
        shutil.copy2(root / name, metadata / name)
    folders.append(metadata)
    payload = {str(path.relative_to(root)): dict(bytes=path.stat().st_size, sha256=file_sha256(path))
               for folder in folders for path in sorted(folder.rglob('*'))
               if path.is_file() and path.name != 'upload_manifest.json'}
    delivery_identity = _identity(dict(signature=report['signature'], payload=payload))
    destination = remote_join(remote_results_parent, f'{root.parent.name}_{report["scope"]}_{delivery_identity[:16]}')
    largest_object = max((item['bytes'] for item in payload.values()), default=0)
    if shutil.disk_usage(root).free < largest_object:
        raise OSError('Persistent VM disk needs room for one largest-object verification readback')
    verified = []
    for folder in folders:
        remote = upload_tree(folder, destination, backend.executable)
        with tempfile.TemporaryDirectory(prefix='drone-upload-readback-', dir=root) as scratch:
            for path in sorted(folder.rglob('*')):
                if not path.is_file():
                    continue
                key = str(path.relative_to(folder))
                remote_path = remote_join(remote, key)
                print(f"[VM drone] verify readback {remote_path} ({path.stat().st_size:,} bytes)", flush=True)
                snapshot = payload.get(str(path.relative_to(root)))
                local_hash = snapshot['sha256'] if snapshot else file_sha256(path)
                expected_bytes = snapshot['bytes'] if snapshot else path.stat().st_size
                copy = Path(scratch) / 'object'
                backend.download_file(remote_path, copy)
                if copy.stat().st_size != expected_bytes or file_sha256(copy) != local_hash:
                    raise RuntimeError(f'Remote readback mismatch: {remote_path}')
                copy.unlink()
                verified.append(dict(path=remote_path, bytes=path.stat().st_size, sha256=local_hash))
    receipt = dict(status='complete', scope=report['scope'], signature=report['signature'],
                   verification='full remote SHA256 readback', objects=verified)
    receipt_dir = root / 'completion'
    receipt_dir.mkdir(exist_ok=True)
    write_json_atomic(receipt_dir / 'campaign_complete.json', receipt)
    # Last object group is the completion marker, only after all payload reads.
    final_remote = upload_tree(receipt_dir, destination, backend.executable)
    with tempfile.TemporaryDirectory(prefix='drone-receipt-readback-', dir=root) as scratch:
        copy = Path(scratch) / 'receipt.json'
        backend.download_file(remote_join(final_remote, 'campaign_complete.json'), copy)
        if file_sha256(copy) != file_sha256(receipt_dir / 'campaign_complete.json'):
            raise RuntimeError('Completion receipt readback mismatch')
    return dict(destination=destination, completion_receipt=remote_join(final_remote, 'campaign_complete.json'),
                verified_objects=len(verified), signature=report['signature'])
