"""Pair exact flight locations and bind source-specific VM execution contracts.

A plan uses the location catalog, not a shared CRS/wavelength axis. Binding stages
one package at a time, validates its own metadata, and preserves original bytes.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from spectralbridge.bulk.provenance import write_json_atomic
from spectralbridge.drone_campaign_inputs import file_sha256
from drone_vm_campaign import stage_auxiliary
from drone_vm_readiness import camera_entry, stage_camera
from drone_cloud_workflow import download_sources, prepare_alpha_aware_vendor_reference, link_reference_terrain

PAIR = 'micasense_to_hls_niwo_20230814_masked'
APPLICATION = 'User clarification 2026-12-03: NIWO is the calibration site; the supplied brightness values are intended generally across drone analyses. Draft provider metadata retained.'


def build_campaign_plan(catalog, live_inventory, *, original_radiometry, camera_policy, overrides=None):
    """Pair each source/camera/terrain by exact package and year; keep ambiguity explicit."""
    overrides = overrides or {}
    live = {p['raster_package']: p for p in live_inventory['packages']}
    if len(live) != len(live_inventory['packages']):
        raise ValueError('Duplicate remote package in live inventory')
    plans = {}
    for package in catalog['packages']:
        key = package['raster_package']
        evidence = live[key]
        if evidence['package'] != package['package_name'] or evidence['year'] != package['year']:
            raise ValueError('Live and location-catalog flight identities differ')
        candidates = evidence.get('original_mosaics', [])
        # MINI RGB and M300 multispectral are different products, never aliases.
        multispectral = [p for p in candidates if 'm300' in p['Name'].lower()]
        selected = multispectral if len(multispectral) == 1 else candidates
        blockers = list(evidence.get('blockers', []))
        if len(selected) != 1:
            blockers.append('Original multispectral mosaic selection is ambiguous')
        source = selected[0]['remote'] if len(selected) == 1 else None
        plans[key] = dict(package_name=package['package_name'], year=package['year'],
                          original_remote=source, camera_collection=package['camera_collection'],
                          camera_filename=package['camera_filename'],
                          surface_remote=package['raster_files']['dem_candidate'],
                          original_radiometry=copy.deepcopy(original_radiometry),
                          camera_geometry=copy.deepcopy(camera_policy),
                          brightness_mode='post_translation', translation_brightness_system_pair=PAIR,
                          translation_brightness_provenance=APPLICATION,
                          mask_threshold_fraction=0.10, blockers=blockers)
        plans[key].update(copy.deepcopy(overrides.get(key, {})))
    if len(plans) != len(catalog['packages']):
        raise ValueError('Duplicate package in location catalog')
    if set(live) != set(plans):
        raise ValueError('Live inventory and requested location population differ')
    return dict(schema_version=1, flights=plans,
                semantics='Standard processing policies; every flight binds its own source hash, CRS, wavelengths, camera and terrain metadata')



def assemble_campaign_crowns(sources, destination, *, source_remotes=None):
    """Combine disjoint supplied crown datasets without deleting/renaming source records."""
    import geopandas as gpd
    import pandas as pd
    destination = Path(destination)
    source_records = {name: dict(path=str(Path(path).resolve()), sha256=file_sha256(path),
                                 remote=(source_remotes or {}).get(name))
                      for name, path in sources.items()}
    marker = destination.with_suffix('.sources.json')
    implementation = file_sha256(Path(__file__))
    try:
        previous = json.loads(marker.read_text()) if marker.is_file() else {}
    except (OSError, json.JSONDecodeError):
        previous = {}
    if (destination.is_file() and previous.get('sources') == source_records
            and previous.get('implementation_sha256') == implementation
            and previous.get('output_sha256') == file_sha256(destination)):
        return destination
    frames = []
    for name, path in sources.items():
        frame = gpd.read_file(path)
        if frame.empty or frame.crs is None or frame.geometry.isna().any() or not frame.geometry.is_valid.all():
            raise ValueError(f'Invalid or empty crown source: {name}; no geometry repairs are performed')
        if any(c.startswith('source_polygon_') for c in frame.columns):
            raise ValueError('Reserved crown provenance columns already present')
        if frames and frame.crs != frames[0].crs:
            frame = frame.to_crs(frames[0].crs)
        for prior in frames:
            shared = gpd.sjoin(prior[['geometry']], frame[['geometry']], predicate='intersects')
            for index, row in shared.iterrows():
                if prior.geometry.loc[index].intersection(frame.geometry.loc[row['index_right']]).area > 0:
                    raise ValueError('Crown source datasets overlap; explicit resolution is required')
        frame['source_polygon_dataset'] = name
        frame['source_polygon_sha256'] = source_records[name]['sha256']
        frame['source_polygon_record_index'] = range(len(frame))
        frames.append(frame)
    if not frames:
        raise ValueError('At least one crown source required')
    merged = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs=frames[0].crs)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.stem + '.partial.geojson')
    try:
        merged.to_file(temporary, driver='GeoJSON', index=False)
        if destination.is_file() and file_sha256(destination) == file_sha256(temporary):
            temporary.unlink()
        else:
            temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    write_json_atomic(marker, dict(sources=source_records, implementation_sha256=implementation,
                                  output_sha256=file_sha256(destination), features=len(merged),
                                  policy='Supplied half-diameter geometry and attributes retained; no cross-source overlaps or invented crowns'))
    return destination

def prepare_vm_contracts(inventory, plan, *, backend, work):
    """Bind complete per-flight contracts before the normal producer runs.

    No source CRS, wavelengths, alpha role, camera table or terrain geometry is
    copied from a pilot. Unknown source contracts or mismatched grids block only
    that flight and remain explicit in the population preparation report.
    """
    import h5py
    import rasterio
    from spectralbridge.pipelines.drone import _find_drone_reflectance_dataset
    from spectralbridge.radiometry import Radiometry
    from spectralbridge.drone_translation import load_drone_translation_plans
    from drone_test_settings import build_dark_pixel_mask

    if not inventory.discovery_complete or not inventory.eligible_packages:
        raise ValueError("Complete nonempty manifest inventory required before source binding")
    work = Path(work)
    contracts, states = {}, {}
    effective_manifest = Path(plan["manifest"]) if plan.get("manifest") else None
    if set(plan['flights']) != {p.remote_package_path for p in inventory.eligible_packages}:
        raise ValueError('Plan and manifest inventory populations differ')
    for index, package in enumerate(inventory.eligible_packages, 1):
        key = package.remote_package_path
        item = plan['flights'][key]
        print(f'[VM prepare] {index}/{len(inventory.eligible_packages)} {package.package_name}', flush=True)
        folder = work / 'staged_sources' / f'{package.year}_{package.package_name}'
        prepared = work / 'prepared_sources/original_alpha' / str(package.year) / package.package_name
        try:
            if item.get('blockers'):
                raise ValueError('; '.join(item['blockers']))
            geometry = dict(item['camera_geometry'])
            entry = camera_entry(backend, item['camera_collection'], explicit_name=item['camera_filename'])
            camera = stage_camera(backend, entry, folder / 'camera',
                                  crs_override=geometry.get('crs_override'),
                                  crs_override_provenance=geometry.get('crs_override_provenance'),
                                  allow_duplicate_photo_ids=geometry['assignment_policy'] == 'nearest_camera_scenario')
            if item.get("expected_camera_sha256") and item["expected_camera_sha256"] != camera["source_sha256"]:
                raise ValueError("Known camera/clock declaration belongs to different source bytes")
            download_sources(package, folder, backend)
            with h5py.File(folder / package.h5_name) as h5:
                ds = _find_drone_reflectance_dataset(h5)
                spectral = ds.parent['Metadata/Spectral_Data']
                waves = spectral['Wavelength'][:].astype(float).tolist()
                widths = spectral['FWHM'][:].astype(float).tolist()
            original = stage_auxiliary(backend, item['original_remote'], folder / 'original_vendor_mosaic.tif')
            base = Radiometry.from_record(item["original_radiometry"]).require_valid().record()
            with rasterio.open(original) as src:
                if len(waves) != 10 or src.count < len(waves):
                    raise ValueError('Expected ten source-declared spectral bands in original multispectral mosaic')
                declared = Radiometry.from_header(src.tags())
                if declared.status == 'VALID':
                    base = declared.require_valid().record()
                elif any(src.dtypes[i] != 'uint16' for i in range(10)):
                    raise ValueError('Original lacks radiometric metadata and is not the declared UInt16 Metashape source type')
                validity_policy = 'require_declared_alpha' if any(c.name == 'alpha' for c in src.colorinterp) else 'respect_source_masks'
                original_metadata = dict(validity_policy=validity_policy, mask_flags=[[f.name for f in flags] for flags in src.mask_flag_enums], crs=str(src.crs), transform=list(src.transform), shape=list(src.shape), dtypes=list(src.dtypes),
                                         spectral_bands=list(range(1, 11)), color_interpretations=[c.name for c in src.colorinterp])
            reference, decoded = prepare_alpha_aware_vendor_reference(
                original, folder / 'aligned_orthomosaic.tif', prepared,
                spectral_bands=list(range(1, 11)), wavelengths_nm=waves,
                source_radiometry=base, storage_multiplier=10000 / 65535, validity_policy=validity_policy)
            link_reference_terrain(reference, folder, prepared)
            surface = stage_auxiliary(backend, item['surface_remote'], folder / 'surface.tif')
            # The producer validates this source's actual CRS/grid/height support.
            with rasterio.open(reference) as image, rasterio.open(surface) as dem:
                from spectralbridge.pipelines.drone import _drone_grid_transforms_match
                if image.crs is None or dem.crs != image.crs or dem.count != 1 or dem.shape != image.shape or not _drone_grid_transforms_match(image.transform, dem.transform, image.shape):
                    raise ValueError('Flight-specific terrain grid differs from source imagery')
                derived_metadata = dict(crs=str(image.crs), transform=list(image.transform), shape=list(image.shape))
            mask = build_dark_pixel_mask(reference, waves, decoded, work / 'masks' / f'{package.flight_stem}.tif',
                                         threshold_fraction=item['mask_threshold_fraction'])
            contract = dict(source_sha256=file_sha256(original), source_radiometry=decoded, wavelengths_nm=waves,
                            brightness_mode='post_translation', brightness_json=None,
                            translation_brightness_system_pair=item['translation_brightness_system_pair'],
                            translation_brightness_provenance=item['translation_brightness_provenance'],
                            camera_collection=item['camera_collection'], camera_filename=item['camera_filename'],
                            camera_geometry=geometry, processing_mask=mask,
                            auxiliary_sources=dict(surface=item['surface_remote']),
                            pipeline=dict(apply_topo=True, apply_brdf=True, extraction_mode='polygon',
                                          parquet_chunk_size=2048, drone_manifest_timezone='UTC'),
                            vendor_original=dict(remote=item['original_remote'], spectral_bands=list(range(1, 11)),
                                                 fwhm_nm=widths, source_radiometry=base, storage_multiplier=10000 / 65535, validity_policy=validity_policy),
                            source_metadata=dict(original=original_metadata, derived=derived_metadata, camera=camera,
                                                 surface_sha256=file_sha256(surface),
                                                 source_files=json.loads((folder / "source_inventory.json").read_text())["sources"],
                                                 wavelength_authority=str(folder / package.h5_name)))
            if item.get('acquisition_override'):
                contract['acquisition_override'] = copy.deepcopy(item['acquisition_override'])
                from drone_test_settings import reviewed_manifest_for_flight
                override = item['acquisition_override']
                if override.get('camera_sha256') != camera['source_sha256'] or effective_manifest is None:
                    raise ValueError('Acquisition override lacks exact camera/manifest identity')
                effective_manifest = reviewed_manifest_for_flight(
                    effective_manifest, package.manifest_id, override, work / 'reviewed_manifest.csv')
            if plan.get('translation_registry'):
                load_drone_translation_plans(plan['translation_registry'], source_wavelengths_nm=waves,
                                             target_sensors=('Landsat_8_OLI',))
            contracts[key] = contract
            states[key] = dict(status='bound', source_sha256=contract['source_sha256'],
                               source_crs=derived_metadata['crs'], camera_crs=camera['adopted_crs'])
        except Exception as exc:
            states[key] = dict(status='blocked', reason=f'{type(exc).__name__}: {exc}')
            print(f'[VM prepare] {package.package_name}: {states[key]["reason"]}', flush=True)
        write_json_atomic(work / 'flight_contracts.prepared.json', contracts)
        write_json_atomic(work / 'preparation_status.json', dict(flights=states, complete=False))
    complete = len(contracts) == len(inventory.eligible_packages) and inventory.discovery_complete
    report = dict(status='ready_for_pilot' if complete else 'blocked', complete=complete,
                  expected_flights=len(inventory.eligible_packages), bound_flights=len(contracts), flights=states,
                  contracts=str(work / 'flight_contracts.prepared.json'),
                  manifest=str(effective_manifest) if effective_manifest else None)
    write_json_atomic(work / 'preparation_status.json', report)
    return report


def main():
    import argparse
    import json
    from spectralbridge import inspect_drone_collection
    from drone_cloud_workflow import JsonGocmdBackend

    parser = argparse.ArgumentParser(description=__doc__)
    for field in ['catalog', 'live-inventory', 'policies', 'manifest', 'registry', 'work']:
        parser.add_argument('--' + field, type=Path, required=True)
    parser.add_argument('--client', default='gocmd')
    parser.add_argument('--bind', action='store_true', help='Stage/validate each flight and generate source-bound contracts')
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text())
    live = json.loads(args.live_inventory.read_text())
    policies = json.loads(args.policies.read_text())
    plan = build_campaign_plan(catalog, live, original_radiometry=policies['original_radiometry'],
                               camera_policy=policies['camera_geometry'], overrides=policies.get('flight_overrides'))
    plan.update(manifest=str(args.manifest.resolve()), translation_registry=str(args.registry.resolve()))
    args.work.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.work / 'campaign_plan.json', plan)
    if args.bind:
        backend = JsonGocmdBackend(args.client)
        sources = {year: next(p['raster_package'].rsplit('/', 1)[0] for p in catalog['packages'] if p['year'] == year)
                   for year in sorted({p['year'] for p in catalog['packages']})}
        inventory = inspect_drone_collection(sources, years=tuple(sources), manifest=args.manifest, backend=backend)
        write_json_atomic(args.work / 'inventory.json', inventory.to_dict())
        report = prepare_vm_contracts(inventory, plan, backend=backend, work=args.work)
        print(json.dumps(report, indent=2))
        if not report['complete']:
            raise SystemExit(1)
    else:
        print(f'Planned {len(plan["flights"])} flights; use --bind for source metadata staging and validation')


if __name__ == '__main__':
    main()
