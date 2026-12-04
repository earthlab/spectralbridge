"""Exercise the final source-bound campaign configuration on one real flight.

Uses the read-only staged Data Store snapshot and real producer/QA; never uploads
or represents the one-flight pilot as a completed full campaign.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--package', default='AOP-GOLDHILL-08-14-23-ExportPackage')
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from refresh_from_staged import staged_backend
    from spectralbridge import inspect_drone_collection
    from spectralbridge.bulk.provenance import write_json_atomic
    from drone_cloud_workflow import select_inventory
    from drone_vm_campaign import run_vm_campaign

    preparation = json.loads((args.work / 'preparation_status.json').read_text())
    if not preparation['complete']:
        raise ValueError('Complete source preparation required before current pilot')
    contracts = json.loads(Path(preparation['contracts']).read_text())
    catalog = json.loads(Path('provenance/drone-datastore-locations/2026-11-30/notebook_paths.json').read_text())
    backend = staged_backend(catalog, args.work)
    manifest = Path(preparation['manifest'])
    sources = {year: next(p['raster_package'].rsplit('/', 1)[0] for p in catalog['packages'] if p['year'] == year)
               for year in (2023, 2024)}
    inventory = inspect_drone_collection(sources, years=(2023, 2024), manifest=manifest, backend=backend)
    selected = select_inventory(inventory, args.package)
    registry = Path('provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json')
    report = run_vm_campaign(selected, contracts, work=args.work,
                             run_id='drone_2023_2024_calibrated_v1', backend=backend,
                             manifest=manifest, polygons=args.work / 'inputs/drone_campaign_half_diameter_crowns.geojson',
                             translation_registry=registry, targets=('Landsat_8_OLI',),
                             output_scale_factor=10000.0, scope='pilot')
    write_json_atomic(args.work / 'drone_2023_2024_calibrated_v1/pilot_result.json', report)
    write_json_atomic(Path(__file__).parent / 'current_pilot_result.json', report)
    print(json.dumps(report, indent=2), flush=True)
    if report['status'] != 'complete':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
