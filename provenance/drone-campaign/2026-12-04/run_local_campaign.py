"""Run every prepared flight locally, then compact bulk and crown library closeout."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from refresh_from_staged import staged_backend
    from spectralbridge import inspect_drone_collection
    from spectralbridge.bulk.provenance import write_json_atomic
    from drone_vm_campaign import run_vm_campaign
    from drone_vm_closeout import finalize_vm_campaign

    preparation = json.loads((args.work / 'preparation_status.json').read_text())
    if not preparation['complete']:
        raise ValueError('Complete source preparation required')
    contracts = json.loads(Path(preparation['contracts']).read_text())
    catalog = json.loads(Path('provenance/drone-datastore-locations/2026-11-30/notebook_paths.json').read_text())
    backend = staged_backend(catalog, args.work)
    manifest = Path(preparation['manifest'])
    sources = {year: next(p['raster_package'].rsplit('/', 1)[0] for p in catalog['packages'] if p['year'] == year)
               for year in (2023, 2024)}
    inventory = inspect_drone_collection(sources, years=(2023, 2024), manifest=manifest, backend=backend)
    run_id = 'drone_2023_2024_calibrated_v1'
    pilot = json.loads((args.work / run_id / 'pilot_result.json').read_text())
    registry = Path('provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json')
    print(f'Running {len(inventory.eligible_packages)} real source-bound flights locally', flush=True)
    report = run_vm_campaign(inventory, contracts, work=args.work, run_id=run_id, backend=backend,
                             manifest=manifest, polygons=args.work / 'inputs/drone_campaign_half_diameter_crowns.geojson',
                             translation_registry=registry, targets=('Landsat_8_OLI',),
                             output_scale_factor=10000.0, scope='campaign', pilot=pilot)
    evidence = Path(__file__).parent
    write_json_atomic(evidence / 'local_campaign_result.json', report)
    if report['status'] != 'complete':
        print(json.dumps(report, indent=2), flush=True)
        raise SystemExit(1)
    report = finalize_vm_campaign(report, extraction_workers=1, make_figures=True)
    write_json_atomic(evidence / 'local_campaign_result.json', report)
    write_json_atomic(args.work / run_id / 'completed_campaign.json', {'run_root': report['run_root']})
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
