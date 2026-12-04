"""Run one exact source-bound drone flight with no brightness calibration.

Uses the existing VM runner and its scientific/output gates. Original source
unit decoding is retained; no identity gain/offset JSON is generated or applied.
"""
from __future__ import annotations

import json
from pathlib import Path

from spectralbridge import inspect_drone_collection
from drone_cloud_workflow import select_inventory, write_json
from drone_integration_cohort import select_cohort
from drone_test_settings import bind_identity_test_contracts, reviewed_manifest_for_flight
from drone_vm_campaign import run_vm_campaign
from run_drone_identity_test import StagedDroneBackend


def run_baseline(catalog, settings, *, package_name, staging, work, manifest, registry, run_id=None):
    packages = select_cohort(catalog, [package_name])
    package = packages[0]
    contracts = bind_identity_test_contracts(packages, staging, settings, Path(work) / 'contracts', brightness_mode='none')
    backend = StagedDroneBackend(catalog, staging)
    inventory = inspect_drone_collection(package['raster_package'].rsplit('/', 1)[0], years=(package['year'],),
                                         manifest=manifest, backend=backend)
    selected = select_inventory(inventory, package_name)
    contract = contracts[package['raster_package']]
    effective_manifest = reviewed_manifest_for_flight(
        manifest, selected.eligible_packages[0].manifest_id, contract.get('acquisition_override'),
        Path(work) / 'reviewed_manifest.csv')
    report = run_vm_campaign(selected, contracts, work=work, run_id=run_id or (selected.eligible_packages[0].flight_stem + '_no_brightness'), backend=backend,
                             manifest=effective_manifest, polygons=None, translation_registry=registry,
                             scope='calibration_baseline')
    write_json(Path(work) / 'baseline_result.json', report)
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ['catalog', 'settings', 'staging', 'work', 'manifest', 'registry']:
        parser.add_argument('--' + argument, type=Path, required=True)
    parser.add_argument('--package', required=True)
    parser.add_argument('--run-id')
    args = parser.parse_args()
    report = run_baseline(json.loads(args.catalog.read_text()), json.loads(args.settings.read_text()),
                          package_name=args.package, staging=args.staging, work=args.work,
                          manifest=args.manifest, registry=args.registry, run_id=args.run_id)
    print(json.dumps(report, indent=2))
