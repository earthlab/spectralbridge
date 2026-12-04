"""Freeze final flight-specific contracts from the just-downloaded source snapshot.

Reuses the existing staged backend and actual transfer receipts, including their
remote metadata. Every cached file is SHA-256 checked by the normal staging
helpers; no scientific processing or network writes are performed.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys


def staged_backend(catalog, work):
    from run_drone_identity_test import StagedDroneBackend
    from spectralbridge.remote import RemoteEntry, remote_parent
    mapped = copy.deepcopy(catalog)
    for package in mapped['packages']:
        package['package_name'] = f"{package['year']}_{package['package_name']}"
    backend = StagedDroneBackend(mapped, Path(work) / 'staged_sources')
    for receipt in sorted((Path(work) / 'staged_sources').rglob('*.transfer.json')):
        record = json.loads(receipt.read_text())
        entry = RemoteEntry(**record['remote'])
        path = receipt.with_name(receipt.name.removesuffix('.transfer.json'))
        if not path.is_file():
            raise FileNotFoundError(path)
        backend.directories.setdefault(remote_parent(entry.path), {})[entry.path] = entry
        backend.local[entry.path] = path
    return backend


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    from spectralbridge import inspect_drone_collection
    from spectralbridge.bulk.provenance import write_json_atomic
    from drone_vm_prepare import build_campaign_plan, prepare_vm_contracts
    root = Path('provenance/drone-campaign/2026-12-04')
    catalog = json.loads(Path('provenance/drone-datastore-locations/2026-11-30/notebook_paths.json').read_text())
    live = json.loads((root / 'live_inventory.json').read_text())
    policies = json.loads((root / 'standard_processing_policies.json').read_text())
    plan = build_campaign_plan(catalog, live, original_radiometry=policies['original_radiometry'],
                               camera_policy=policies['camera_geometry'], overrides=policies['flight_overrides'])
    manifest = Path('src/spectralbridge/data/drone_field_manifest.csv').resolve()
    registry = Path('provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json').resolve()
    plan.update(manifest=str(manifest), translation_registry=str(registry))
    write_json_atomic(args.work / 'campaign_plan.json', plan)
    backend = staged_backend(catalog, args.work)
    sources = {year: next(p['raster_package'].rsplit('/', 1)[0] for p in catalog['packages'] if p['year'] == year)
               for year in (2023, 2024)}
    inventory = inspect_drone_collection(sources, years=(2023, 2024), manifest=manifest, backend=backend)
    report = prepare_vm_contracts(inventory, plan, backend=backend, work=args.work)
    write_json_atomic(root / 'preparation_status.json', report)
    if not report['complete']:
        raise SystemExit(json.dumps(report, indent=2))
    contracts = json.loads(Path(report['contracts']).read_text())
    write_json_atomic(root / 'prepared_flight_contracts.json', contracts)
    write_json_atomic(root / 'campaign_plan.json', plan)
    summary = dict(status='ready_for_current_pilot', flights=len(contracts),
                   source_crs_counts={crs: sum(c['source_metadata']['derived']['crs'] == crs for c in contracts.values())
                                      for crs in sorted({c['source_metadata']['derived']['crs'] for c in contracts.values()})},
                   camera_overrides=sum(c['source_metadata']['camera']['crs_overridden'] for c in contracts.values()),
                   source_metadata_bound=True, original_sources_unchanged=True,
                   mask_policy='Own-scene fixed 10% relative-visible dark-pixel proxy',
                   brightness='General NIWO-derived five-band OLI percent correction',
                   execution='Local staged snapshot of authenticated 2026-12-04 Data Store downloads; not remote VM execution')
    write_json_atomic(root / 'readiness_summary.json', summary)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
