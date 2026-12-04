"""Bind the selected real-flight identity test to measured source lineage.

This is an explicit integration-test configuration, not a new production default.
Legacy min/max normalization is inverted per band before the user-established
calibrated Metashape DN/32768 conversion. Camera heights use the recorded
same-package, zero-vertical-offset operational scenario; contributors remain unknown.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from spectralbridge.drone_campaign_inputs import file_sha256, identity_test_brightness
from spectralbridge.radiometry import Radiometry
from drone_cloud_workflow import write_json


def verify_legacy_lineage(original, derivative, *, calibrated_dn_divisor):
    """Measure original extrema and check the established min/max export recipe.

    The divisor is an explicit source-convention declaration, never inferred from
    measured extrema. Comparisons report all residual quantiles: historical edge
    artifacts are not repaired, hidden or relabelled as exact reconstruction.
    Only one original band and one target band are materialized at a time.
    """
    import rasterio
    from rasterio.warp import reproject, Resampling
    if not np.isfinite(calibrated_dn_divisor) or calibrated_dn_divisor <= 0:
        raise ValueError('Explicit positive calibrated DN divisor required')
    bands = []
    with rasterio.open(original) as src, rasterio.open(derivative) as dst:
        if src.count < 10 or dst.count < 10 or any(d != 'uint16' for d in src.dtypes[:10]):
            raise ValueError('Expected ten original UInt16 orthomosaic bands')
        alpha = [i for i, role in enumerate(src.colorinterp, 1) if role.name == 'alpha']
        mask = src.read(alpha[0]) > 0 if alpha else None
        for i in range(1, 11):
            print(f'[lineage] {Path(original).name}: band {i}/10', flush=True)
            raw = src.read(i, out_dtype='float32')
            lower, upper = float(raw.min()), float(raw.max())
            if not upper > lower:
                raise ValueError('Degenerate original band range')
            if mask is not None:
                raw[~mask] = np.nan
            warped = np.full(dst.shape, np.nan, dtype='float32')
            reproject(raw, warped, src_transform=src.transform, src_crs=src.crs, src_nodata=np.nan,
                      dst_transform=dst.transform, dst_crs=dst.crs, dst_nodata=np.nan,
                      resampling=Resampling.bilinear, num_threads=1)
            actual = dst.read(i)
            valid = np.isfinite(warped) & np.isfinite(actual) & (dst.read_masks(i) > 0)
            residual = np.abs((warped[valid] - lower) * (10000 / (upper - lower)) - actual[valid])
            if not residual.size:
                raise ValueError('No paired original/derivative observations')
            quantiles = np.quantile(residual, [.5, .9, .99, 1]).tolist()
            if quantiles[0] > 1:
                raise ValueError(f'Legacy recipe not supported for band {i}: median error {quantiles[0]} stored units')
            bands.append(dict(band=i, original_min=lower, original_max=upper,
                              paired_pixels=int(valid.sum()), absolute_residual_p50_p90_p99_max=quantiles,
                              scale=(upper-lower)/(10000*calibrated_dn_divisor),
                              offset=lower/calibrated_dn_divisor))
    return dict(original_sha256=file_sha256(original), derivative_sha256=file_sha256(derivative),
                calibrated_dn_divisor=calibrated_dn_divisor,
                normalization='S = 10000 * (DN - band_min) / (band_max - band_min)', bands=bands,
                limitations='Original-band affine encoding verified numerically; historical resampling/alpha edge discrepancies retained. Independent field accuracy is unverified.')


def build_identity_test_settings(packages, staging, originals, destination, *,
                                 calibrated_dn_divisor, camera_geometry_policy,
                                 camera_evidence=None):
    """Prepare any explicit cohort from actual source lineage, not site constants.

    ``originals`` maps exact package names to local vendor mosaics/remote identity.
    A camera-SHA keyed evidence map can carry an established CRS or clock fix;
    it never transfers a fix by similar site name to a different camera export.
    """
    import h5py
    from spectralbridge.pipelines.drone import _find_drone_reflectance_dataset
    destination = Path(destination)
    settings = dict(schema_version=1, purpose='SOFTWARE_INTEGRATION_TEST_ONLY', flights={})
    for package in packages:
        name = package['package_name']
        folder = Path(staging) / name
        source_ids = {}
        for role, remote in dict(package['raster_files'], camera=package['camera_path']).items():
            path = folder / remote.rsplit('/', 1)[-1]
            source_ids[role] = dict(remote=remote, bytes=path.stat().st_size, sha256=file_sha256(path))
        proof = verify_legacy_lineage(originals[name]['path'], folder / 'aligned_orthomosaic.tif',
                                      calibrated_dn_divisor=calibrated_dn_divisor)
        proof['original_remote'] = originals[name]['remote']
        proof_path = destination / 'source-lineage' / name / 'numeric_encoding.json'
        write_json(proof_path, proof)
        h5_path = folder / package['raster_files']['source_h5'].rsplit('/', 1)[-1]
        with h5py.File(h5_path) as h:
            data = _find_drone_reflectance_dataset(h)
            waves = data.parent['Metadata/Spectral_Data/Wavelength'][:].tolist()
        geometry = dict(camera_geometry_policy)
        known = (camera_evidence or {}).get(source_ids['camera']['sha256'], {})
        for field in ['crs_override', 'crs_override_provenance']:
            if field in known:
                geometry[field] = known[field]
        base = Radiometry(
            [b['scale'] for b in proof['bands']], [b['offset'] for b in proof['bands']], 'VALID',
            f'Explicit software-test source declaration: reuse established calibrated Metashape DN/{calibrated_dn_divisor:g} convention after this exact source original-band min/max inverse. Source lineage SHA256 {file_sha256(proof_path)}. Independent field accuracy is unverified; historical residuals retained.',
            encoding=dict(kind='scaled_physical_reflectance', scale_direction='multiplier',
                          physical_calibration_status='DECLARED_BY_AFFINE_RECORD',
                          independent_physical_accuracy='UNVERIFIED',
                          source_interpretation_purpose='SOFTWARE_INTEGRATION_TEST_ONLY',
                          normalization_evidence_sha256=file_sha256(proof_path))).require_valid().record()
        flight = dict(source_identities=source_ids, wavelengths_nm=waves,
                      source_radiometry=base, camera_geometry=geometry)
        if known.get('acquisition_override'):
            flight['acquisition_override'] = dict(known['acquisition_override'],
                                                  camera_sha256=source_ids['camera']['sha256'])
        settings['flights'][name] = flight
        write_json(destination / 'test_settings.json', settings)
    return settings


def reviewed_manifest_for_flight(manifest, manifest_id, override, destination):
    """Apply one evidence-backed acquisition override to a derived CSV only."""
    if override is None:
        return Path(manifest)
    import csv
    import io
    from datetime import datetime, timezone
    from spectralbridge.pipelines.drone import _normalise_drone_manifest_id
    if not override.get('provenance') or not override.get('camera_sha256'):
        raise ValueError('Acquisition override requires camera identity and provenance')
    when = datetime.fromisoformat(override['datetime_utc'])
    if when.tzinfo is None:
        raise ValueError('Acquisition override must be timezone-aware')
    when = when.astimezone(timezone.utc)
    with Path(manifest).open(newline='') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    matches = [r for r in rows if _normalise_drone_manifest_id(r['Plot']) == _normalise_drone_manifest_id(manifest_id)]
    if len(matches) != 1:
        raise ValueError('Acquisition override must match exactly one manifest flight')
    row = matches[0]
    previous = dict(row)
    row['Day of data collection'] = when.date().isoformat()
    row['Mean Time of data collection (24 hr clock)'] = when.time().isoformat()
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists() or destination.read_text() != stream.getvalue().replace('\r\n', '\n'):
        destination.write_text(stream.getvalue())
    write_json(destination.with_suffix('.provenance.json'), dict(
        source_manifest_sha256=file_sha256(manifest), derived_manifest_sha256=file_sha256(destination),
        manifest_id=manifest_id, previous_row=previous, override=override))
    return destination


def bind_identity_test_contracts(packages, staging, settings, destination, *, brightness_mode="identity_test"):
    """Verify exact input identities and bind portable, fully populated contracts."""
    from spectralbridge.pipelines.drone import derive_drone_flight_stem
    if brightness_mode not in {'identity_test', 'none'}:
        raise ValueError('Brightness mode must be identity_test or none')
    contracts = {}
    destination = Path(destination)
    for package in packages:
        name = package['package_name']
        source = Path(staging) / name
        reviewed = settings['flights'][name]
        expected_purpose = 'SOFTWARE_INTEGRATION_TEST_ONLY' if brightness_mode == 'identity_test' else 'CALIBRATION_BASELINE_NO_BRIGHTNESS'
        if settings['purpose'] != expected_purpose:
            raise ValueError('Settings purpose differs from requested brightness mode')
        for role, expected in reviewed['source_identities'].items():
            remote = package['camera_path'] if role == 'camera' else package['raster_files'][role]
            actual = source / remote.rsplit('/', 1)[-1]
            if file_sha256(actual) != expected['sha256']:
                raise ValueError(f'{name}: source identity changed for {role}')
        h5 = source / package['raster_files']['source_h5'].rsplit('/', 1)[-1]
        base = Radiometry.from_record(reviewed['source_radiometry']).require_valid().record()
        if brightness_mode == 'identity_test':
            record = identity_test_brightness(flight_id=derive_drone_flight_stem(h5), source_sha256=file_sha256(h5),
                                              wavelengths_nm=reviewed['wavelengths_nm'])
            brightness_path = destination / name / 'identity_brightness.json'
            write_json(brightness_path, record)
        else:
            brightness_path = None
        contracts[package['raster_package']] = dict(
            source_sha256=file_sha256(h5), wavelengths_nm=reviewed['wavelengths_nm'],
            source_radiometry=base, brightness_json=str(brightness_path) if brightness_path is not None else None,
            camera_collection=package['camera_collection'], camera_filename=package['camera_filename'],
            camera_geometry=reviewed['camera_geometry'],
            auxiliary_sources=dict(surface=package['raster_files']['dem_candidate']),
            pipeline=dict(apply_topo=True, apply_brdf=True, extraction_mode='full',
                          parquet_chunk_size=2048, drone_manifest_timezone='UTC'))
        if reviewed.get('processing_mask'):
            contracts[package['raster_package']]['processing_mask'] = dict(reviewed['processing_mask'])
        if brightness_mode == 'none':
            contracts[package['raster_package']]['brightness_mode'] = 'none'
        if reviewed.get('acquisition_override'):
            override = reviewed['acquisition_override']
            if override.get('camera_sha256') != reviewed['source_identities']['camera']['sha256']:
                raise ValueError('Acquisition override camera identity mismatch')
            contracts[package['raster_package']]['acquisition_override'] = override
    filename = 'flight_contracts.identity-test.json' if brightness_mode == 'identity_test' else 'flight_contracts.no-brightness.json'
    write_json(destination / filename, contracts)
    return contracts



def build_dark_pixel_mask(source, wavelengths_nm, radiometry, destination, *, threshold_fraction):
    """Apply the previously frozen visible-brightness mask before corrections.

    Reuses the existing reviewed classification and wavelength matching helpers.
    The normalization is deterministic sampled p95, not a chosen deletion rate.
    """
    import importlib.util
    import rasterio
    from rasterio.windows import Window
    module_path = Path(__file__).resolve().parents[1] / 'examples/drone_shade_mask_preview.py'
    spec = importlib.util.spec_from_file_location('drone_shade_mask_preview_policy', module_path)
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    if not 0 < threshold_fraction < 1:
        raise ValueError('Explicit brightness threshold fraction must be between zero and one')
    indices = policy.visible_indices(wavelengths_nm)
    decoder = Radiometry.from_record(radiometry).require_valid()
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix('.part.tif')
    with rasterio.open(source) as src:
        if src.count != len(wavelengths_nm):
            raise ValueError('Mask wavelength identities differ from source')
        stride = max(1, int(np.ceil(np.sqrt(src.width * src.height / 200000))))
        def physical(window):
            values = src.read(window=window, masked=True, out_dtype='float32').filled(np.nan)
            return np.moveaxis(decoder.to_physical(np.moveaxis(values, 0, -1)), -1, 0)
        positives = []
        for row in range(0, src.height, 128):
            win = Window(0, row, src.width, min(128, src.height-row))
            cube = physical(win)
            sample = cube[:, np.arange(row, row+int(win.height)) % stride == 0, ::stride]
            valid = np.isfinite(sample).all(axis=0)
            mean = np.mean(sample[indices].astype('float64'), axis=0)
            positives.append(mean[valid & (mean > 0)])
        positive = np.concatenate(positives)
        if not positive.size:
            raise ValueError('No valid positive brightness normalizer')
        normalizer = float(np.percentile(positive, 95))
        profile = src.profile.copy()
        profile.update(count=1, dtype='uint8', nodata=255)
        counts = {0: 0, 1: 0, 255: 0}
        with rasterio.open(temporary, 'w', **profile) as dst:
            for row in range(0, src.height, 128):
                win = Window(0, row, src.width, min(128, src.height-row))
                mask, _ = policy.classify(physical(win), indices, normalizer, threshold_fraction)
                dst.write(mask, 1, window=win)
                for code in counts:
                    counts[code] += int(np.count_nonzero(mask == code))
        if destination.exists() and file_sha256(destination) == file_sha256(temporary):
            temporary.unlink()
        else:
            temporary.replace(destination)
    provenance = dict(source_sha256=file_sha256(source), policy_sha256=file_sha256(module_path),
                      policy=policy.POLICY, threshold_fraction=threshold_fraction,
                      normalizer_p95=normalizer, systematic_stride=stride, counts=counts,
                      radiometry=decoder.record(), selection='Previously specified fixed policy; no threshold tuning')
    write_json(destination.with_suffix('.policy.json'), provenance)
    return dict(path=str(destination), keep_value=0, allowed_values=[0, 1, 255],
                provenance=f'Existing fixed relative-visible brightness exclusion at {threshold_fraction:g} of pre-correction positive-mean p95; candidate dark pixels, not verified shade. Policy SHA256 {file_sha256(module_path)}; source SHA256 {provenance["source_sha256"]}')


if __name__ == '__main__':
    import argparse
    from drone_integration_cohort import select_cohort
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--staging', type=Path, required=True)
    parser.add_argument('--settings', type=Path, help='Existing source-bound test settings')
    parser.add_argument('--originals-manifest', type=Path, help='Package-keyed vendor mosaic path/remote identity JSON for preparing new settings')
    parser.add_argument('--calibrated-dn-divisor', type=float, help='Explicit previously established source convention, e.g.32768')
    parser.add_argument('--camera-policy', type=Path, help='Explicit camera scenario JSON used when preparing new settings')
    parser.add_argument('--camera-evidence', type=Path, help='Optional camera-SHA keyed established CRS/clock fixes')
    parser.add_argument('--package', action='append', dest='packages', help='Exact package name; repeat for any explicit cohort')
    parser.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    if bool(args.settings) == bool(args.originals_manifest):
        parser.error('Supply either existing --settings or new --originals-manifest')
    catalog = json.loads(args.catalog.read_text())
    if args.settings:
        settings = json.loads(args.settings.read_text())
        names = args.packages or list(settings['flights'])
        packages = select_cohort(catalog, names)
    else:
        if args.calibrated_dn_divisor is None or args.camera_policy is None:
            parser.error('New settings require --calibrated-dn-divisor and --camera-policy')
        originals = json.loads(args.originals_manifest.read_text())
        packages = select_cohort(catalog, args.packages or list(originals))
        settings = build_identity_test_settings(
            packages, args.staging, originals, args.destination,
            calibrated_dn_divisor=args.calibrated_dn_divisor,
            camera_geometry_policy=json.loads(args.camera_policy.read_text()),
            camera_evidence=json.loads(args.camera_evidence.read_text()) if args.camera_evidence else None)
    bind_identity_test_contracts(packages, args.staging, settings, args.destination / 'contracts')

