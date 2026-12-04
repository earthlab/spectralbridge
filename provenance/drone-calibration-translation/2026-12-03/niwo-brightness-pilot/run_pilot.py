"""Run the NIWO masked brightness pilot against unchanged staged CyVerse bytes.

Same VM producer and source/model/QA gates, with a read-only local backend.
Run from the checkout root; requires the exact prior original/mask/source staging.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staging', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--mask', type=Path, required=True)
    parser.add_argument('--masked-baseline', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    repo = Path.cwd()
    sys.path.insert(0, str(repo / 'scripts'))
    from spectralbridge import inspect_drone_collection
    from spectralbridge.bulk.provenance import write_json_atomic
    from spectralbridge.drone_campaign_inputs import file_sha256
    from drone_cloud_workflow import select_inventory
    from drone_vm_campaign import run_vm_campaign
    from run_drone_identity_test import StagedDroneBackend

    catalog = json.loads((repo / 'provenance/drone-datastore-locations/2026-11-30/notebook_paths.json').read_text())
    contracts = json.loads((repo / 'provenance/drone-calibration-translation/2026-11-30/mrs2-no-brightness/original_alpha_contract.json').read_text())
    key, contract = next(iter(contracts.items()))
    previous = json.loads(args.masked_baseline.read_text())
    old_config = json.loads((Path(previous['run_root']) / 'run_configuration.json').read_text())
    mask = dict(old_config['contracts'][key]['processing_mask'], path=str(args.mask.resolve()))
    if file_sha256(args.original) != contract['source_sha256']:
        raise ValueError('Original source differs from established MRS2 source')
    # Bind this exact previously used mask, rather than retuning/recreating exclusions.
    old_mask = Path(old_config['contracts'][key]['processing_mask']['path'])
    if file_sha256(args.mask) != file_sha256(old_mask):
        raise ValueError('Mask differs from matched masked baseline')
    contract.update(brightness_mode='post_translation', brightness_json=None,
                    processing_mask=mask,
                    translation_brightness_system_pair='micasense_to_hls_niwo_20230814_masked',
                    translation_brightness_provenance=(
                        'User-directed 2026-12-03 pilot of supplied draft NIWO 2023-08-14 masked OLI percent gains. '
                        'Explicitly selected AOP-MRS2-08-14-23 source with the preserved 10% relative-visible '
                        'mask from the November 30 matched baseline. Applicability elsewhere is unestablished; '
                        'mask is a dark-pixel proxy, not validated shade.'))
    backend = StagedDroneBackend(catalog, args.staging)
    remote = contract['vendor_original']['remote']
    backend._entry(remote, size=args.original.stat().st_size)
    backend.local[remote] = args.original
    manifest = repo / 'src/spectralbridge/data/drone_field_manifest.csv'
    inventory = inspect_drone_collection(key.rsplit('/', 1)[0], years=(2023,), manifest=manifest, backend=backend)
    inventory = select_inventory(inventory, 'AOP-MRS2-08-14-23-ExportPackage')
    registry = repo / 'provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json'
    report = run_vm_campaign(inventory, contracts, work=args.work,
                             run_id='niwo_masked_post_oli_brightness_20261203', backend=backend,
                             manifest=manifest, polygons=None, translation_registry=registry,
                             targets=('Landsat_8_OLI',), scope='pilot', output_scale_factor=10000.0)
    write_json_atomic(args.work / 'niwo_brightness_pilot_result.json', report)
    print(json.dumps(report, indent=2), flush=True)
    if report['status'] != 'complete':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
