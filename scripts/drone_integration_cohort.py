"""Real-file intake audit and identity stand-ins for a separately scoped VM test.

No calibration, height datum, clock or mosaic contributor declaration is guessed.
The audit is not an end-to-end success report; use run_vm_campaign with reviewed
contracts and scope='integration_test' for correction/translation/extraction/QA.
"""
from __future__ import annotations

import json
from pathlib import Path

from spectralbridge.drone_campaign_inputs import file_sha256, identity_test_brightness
from drone_cloud_workflow import prepare_reference, write_json

DEFAULT_TEST_PACKAGES = (
    'SPR1-06-28-23-ExportPackage', 'kremmling_2-06-05-24-ExportPackage',
    'mtst_13-07-16-24-ExportPackage', 'sistersRanger_14-06-25-24-ExportPackage',
)


def select_cohort(catalog, names=DEFAULT_TEST_PACKAGES):
    """Require exact unique package identities; never fabricate missing coverage."""
    if not names or len(set(names)) != len(names):
        raise ValueError('Test cohort must contain unique explicit package names')
    packages = []
    for name in names:
        found = [p for p in catalog['packages'] if p['package_name'] == name]
        if len(found) != 1:
            raise ValueError(f'Expected one catalog package: {name}')
        packages.append(found[0])
    return packages


def audit_staged_cohort(packages, staging, output, *, contracts=None):
    """Hash original inputs, check real contracts and write test-only JSON per flight.

    Staging layout is <staging>/<ExportPackage>/<original basename>. Each check
    records its own failure so one bad conversion cannot hide other flight errors.
    Geometry approval remains an explicit execution-contract requirement.
    """
    import h5py
    import rasterio
    from spectralbridge.drone_campaign_inputs import campaign_input_identity
    from spectralbridge.drone_view_geometry import read_metashape_camera_locations
    from spectralbridge.pipelines.drone import (
        derive_drone_flight_stem, _drone_grid_transforms_match, _resolve_drone_h5_source_encoding,
    )

    output = Path(output)
    report = dict(scope='integration_test', status='needs_configuration',
                  end_to_end_completed=False, flights={})
    for package in packages:
        name = package['package_name']
        print(f'[integration intake] {name}', flush=True)
        source = Path(staging) / name
        destination = output / name
        destination.mkdir(parents=True, exist_ok=True)
        contract = (contracts or {}).get(package.get('raster_package'), {})
        geometry = contract.get('camera_geometry', {})
        result = dict(package=name, year=package['year'], blockers=[], configuration_needed=[], checks={},
                      acquisition_timezone=contract.get('pipeline', {}).get('drone_manifest_timezone', 'UTC'),
                      timezone_provenance='Established field-manifest UTC convention; run_drone_pipeline default')
        report['flights'][name] = result
        h5_name = package['raster_files']['source_h5'].rsplit('/', 1)[-1]
        for role, remote in dict(package['raster_files'], camera=package['camera_path']).items():
            path = source / remote.rsplit('/', 1)[-1]
            if not path.is_file():
                result['blockers'].append(f'Missing staged {role}: {path.name}')
                continue
            result['checks'][role] = dict(remote=remote, bytes=path.stat().st_size,
                                         sha256=file_sha256(path))
        try:
            _, camera = read_metashape_camera_locations(
                source / package['camera_filename'], crs_override=geometry.get('crs_override'),
                crs_override_provenance=geometry.get('crs_override_provenance'))
            result['camera'] = camera
        except Exception as exc:
            result['blockers'].append(f'Camera: {type(exc).__name__}: {exc}')
        try:
            with rasterio.open(source / 'aligned_orthomosaic.tif') as image, rasterio.open(source / 'aligned_dem.tif') as surface:
                if (image.shape != surface.shape or image.crs != surface.crs or surface.count != 1
                        or not _drone_grid_transforms_match(image.transform, surface.transform, image.shape)):
                    raise ValueError('DEM candidate differs from imagery grid')
                result['surface_candidate'] = dict(grid_matches=True, crs=str(surface.crs),
                                                   units=list(surface.units), vertical_datum='UNVERIFIED')
        except Exception as exc:
            result['blockers'].append(f'Surface candidate: {type(exc).__name__}: {exc}')
        try:
            with h5py.File(source / h5_name) as h:
                groups = [g['Reflectance'] for g in h.values()
                          if isinstance(g, h5py.Group) and 'Reflectance' in g]
                if len(groups) != 1:
                    raise ValueError('Expected one reflectance group')
                group = groups[0]
                data = group['Reflectance_Data']
                waves = group['Metadata/Spectral_Data/Wavelength'][()].tolist()
                result['h5_shape'] = list(data.shape)
                result['wavelengths_nm'] = waves
                embedded_affine = data.attrs.get('spectralbridge_radiometry')
                if embedded_affine is not None:
                    embedded_affine = json.loads(embedded_affine)
            if contract.get('source_sha256') is not None and contract['source_sha256'] != result['checks']['source_h5']['sha256']:
                raise ValueError('Execution contract source SHA256 differs from staged H5')
            explicit = contract.get('source_radiometry')
            resolution = _resolve_drone_h5_source_encoding(source / h5_name, explicit if explicit is not None else embedded_affine)
            result['source_recognition'] = ('EMBEDDED_AFFINE_RADIOMETRY'
                                            if explicit is None and embedded_affine is not None
                                            and resolution.recognition == 'EXPLICIT_USER_DECLARATION'
                                            else resolution.recognition)
            if resolution.radiometry is None:
                result['configuration_needed'].append('Bind this legacy source to its established encoding using source_radiometry or a checksum-bound sidecar; see the encoding table in docs/vignettes/drone-processing.md. This is missing source configuration, not an unimplemented conversion.')
            else:
                result['source_radiometry'] = resolution.radiometry.require_valid().record()
            record = identity_test_brightness(
                flight_id=derive_drone_flight_stem(source / h5_name),
                source_sha256=result['checks']['source_h5']['sha256'], wavelengths_nm=waves)
            write_json(destination / 'identity_brightness.json', record)
        except Exception as exc:
            result['blockers'].append(f'Source: {type(exc).__name__}: {exc}')
        try:
            reference, options = prepare_reference(source, h5_name, destination / 'prepared', use_legacy_view=False)
            result['prepared_reference'] = str(reference)
            result['spectral_options'] = options
        except Exception as exc:
            result['blockers'].append(f'Preparation: {type(exc).__name__}: {exc}')
        if geometry:
            try:
                local_geometry = dict(geometry, camera_locations=str(source / package['camera_filename']))
                surface_remote = contract.get('auxiliary_sources', {}).get('surface')
                if surface_remote and surface_remote == package['raster_files'].get('dem_candidate'):
                    local_geometry['surface'] = str(source / surface_remote.rsplit('/', 1)[-1])
                result['camera_configuration'] = campaign_input_identity(local_geometry)['camera_geometry']
            except (ValueError, OSError) as exc:
                result['configuration_needed'].append(f'Camera configuration: {exc}')
        else:
            result['configuration_needed'].append('Select the implemented reviewed_index or acknowledged nearest_camera_scenario policy and record the surface/height interpretation in camera_geometry; no new camera algorithm is required')
        if result['acquisition_timezone'] is None:
            result['configuration_needed'].append('Timezone was explicitly cleared; use established UTC for this field manifest')
        result['status'] = ('blocked' if result['blockers'] else
                            'needs_configuration' if result['configuration_needed'] else 'intake_ready')
        write_json(destination / 'intake_result.json', result)
        write_json(output / 'cohort_intake.json', report)
    flights = list(report['flights'].values())
    report['status'] = ('blocked' if not flights or any(f['blockers'] for f in flights) else
                        'needs_configuration' if any(f['configuration_needed'] for f in flights) else 'intake_ready')
    write_json(output / 'cohort_intake.json', report)
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--staging', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--contracts', type=Path, help='Existing per-flight execution JSON; reuses established declarations')
    args = parser.parse_args()
    result = audit_staged_cohort(select_cohort(json.loads(args.catalog.read_text())), args.staging, args.output,
                                 contracts=json.loads(args.contracts.read_text()) if args.contracts else None)
    print(json.dumps({name: dict(status=item['status'], blockers=item['blockers'], configuration_needed=item['configuration_needed'])
                      for name, item in result['flights'].items()}, indent=2))
