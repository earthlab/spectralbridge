"""Verify and publish a curated no-brightness baseline beside prior calibrations.

Includes native/translated ENVI, full Parquets, QA and complete compact source/
model/mask provenance. Original imagery and intermediate working H5 are excluded.
Publication uses the existing immutable content identity and full SHA256 readback.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil

from drone_cloud_workflow import JsonGocmdBackend, write_json
from drone_vm_campaign import upload_verified_campaign, verify_flight
from verify_drone_identity_test import verify_result


def prepare_delivery(report, *, registry, destination, selection_evidence):
    if report.get('scope') != 'calibration_baseline' or report.get('status') != 'complete' or len(report.get('flights', {})) != 1:
        raise ValueError('Only one complete no-brightness calibration baseline can be delivered')
    key, status = next(iter(report['flights'].items()))
    flight = Path(status['flight_dir'])
    pipeline = json.loads((flight.parent / 'pipeline_result.json').read_text())
    verify_flight(pipeline, report['targets'], report['output_scale_factor'])
    audit = pipeline['qa_summary']['files'][0]
    if audit['flags'].get('brightness_applied') or audit['flags'].get('brightness_requested'):
        raise ValueError('Requested no-brightness delivery contains a brightness correction')
    configuration = json.loads((Path(report['run_root']) / 'run_configuration.json').read_text())
    contract = configuration['contracts'][key]
    if contract['brightness_json'] is not None or contract.get('brightness_mode') != 'none':
        raise ValueError('No-brightness configuration is not explicit')
    name = contract['camera_collection'].rsplit('/', 1)[-1]
    verification = verify_result(dict(status='complete', scope='calibration_baseline', expected_flights=1,
                                     selected_packages=[name], flights={name: report}), registry,
                                  brightness_expected=False)
    root = Path(destination)
    products = root / 'flight_products' / flight.name
    products.mkdir(parents=True, exist_ok=True)
    required = [Path(audit['corrected_raster_path']), Path(audit['corrected_raster_path']).with_suffix('.hdr'),
                Path(audit['qa_plot_path']), Path(audit['qa_json_path'])]
    for product in audit['translation_products']:
        required += [Path(product[field]) for field in ['output_img', 'output_hdr', 'provenance_json']]
    required += [Path(p) for p in audit['translation_qa_paths']]
    required += list(flight.glob('*.parquet'))
    for source in required:
        if not source.is_file() or source.stat().st_size == 0:
            raise ValueError(f'Missing delivery artifact: {source}')
        shutil.copy2(source, products / source.name)
    provenance = products / 'provenance'
    provenance.mkdir(exist_ok=True)
    for source in (flight / 'campaign_provenance').rglob('*.json'):
        target = provenance / 'campaign' / source.relative_to(flight / 'campaign_provenance')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for source in flight.rglob('*brdf_model.json'):
        shutil.copy2(source, provenance / source.name)
    for filename in ['pipeline_result.json', 'drone_qa_summary.json']:
        shutil.copy2(flight.parent / filename, provenance / filename)
    shutil.copy2(registry, provenance / 'fractional_translation_registry.json')
    write_json(provenance / 'independent_verification.json', verification)
    write_json(provenance / 'preparation_and_trial_history.json', selection_evidence)
    mask = contract.get('processing_mask')
    if mask:
        source = Path(mask['path'])
        shutil.copy2(source, provenance / 'processing_mask.tif')
        policy = source.with_suffix('.policy.json')
        if policy.exists():
            shutil.copy2(policy, provenance / 'processing_mask.policy.json')
    for filename in ['run_configuration.json']:
        shutil.copy2(Path(report['run_root']) / filename, root / filename)
    delivery_report = dict(report, run_root=str(root), flight_products=str(root / 'flight_products'),
                           flights={key: dict(status='complete', flight_dir=str(products))})
    write_json(root / 'campaign_result.json', delivery_report)
    domain_note = ('A user-authorized relative-visible dark-pixel mask was applied; its threshold and retained/excluded counts are in provenance/processing_mask.policy.json. Selection is exploratory, not independent validation. ' if mask else 'No dark-pixel brightness mask was applied. The original declared alpha channel was handled before interpolation to create a new source; real bright features such as the road and valid dark pixels remain. The failed legacy exports and dark-mask trials are retained in the preparation history. ')
    (products / 'README.md').write_text(
        '# MRS2 no-brightness calibration baseline\n\n'
        'No brightness gain/offset JSON or identity brightness correction was applied. '
        'Source affine decoding is retained and is distinct from brightness calibration. '
        f'Topographic and BRDF corrections precede OLI/OLI-2 translations. Target rasters store fraction×{report["output_scale_factor"]:g} (decode×{1 / report["output_scale_factor"]:g}); native decoding is in its ENVI header.\n\n'
        + domain_note +
        'Camera positions use a declared nearest-camera/same-package-height scenario; exact mosaic contributors and independent datum/field accuracy are not certified. '
        'Inspect the retained QA cautions and model validation before scientific interpretation.\n\n'
        'Includes corrected native MicaSense and both translated ENVI pairs, three full-flight Parquets, native/translation QA, coefficients, masks and provenance. '
        'The source package name retains20230814; acquisition time follows the recorded field manifest and is reported separately.\n')
    return delivery_report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['registry', 'destination']:
        parser.add_argument('--'+arg, type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--sweep', type=Path)
    inputs.add_argument('--report', type=Path)
    parser.add_argument('--selection-evidence', type=Path)
    parser.add_argument('--gocmd', default='gocmd')
    parser.add_argument('--remote-parent')
    parser.add_argument('--upload', action='store_true')
    args = parser.parse_args()
    if args.sweep:
        sweep = json.loads(args.sweep.read_text())
        if sweep['status'] != 'complete':
            raise ValueError('No passing mask variant exists; no delivery/upload may proceed')
        source_report = sweep['selected_report']
        evidence = {k:v for k,v in sweep.items() if k != 'selected_report'}
    else:
        source_report = json.loads(args.report.read_text())
        evidence = json.loads(args.selection_evidence.read_text()) if args.selection_evidence else {}
    report = prepare_delivery(source_report, registry=args.registry, destination=args.destination,
                              selection_evidence=evidence)
    write_json(args.destination / 'delivery_report.json', report)
    if args.upload:
        if not args.remote_parent:
            parser.error('--upload requires the confirmed --remote-parent')
        receipt = upload_verified_campaign(report, backend=JsonGocmdBackend(args.gocmd),
                                           remote_results_parent=args.remote_parent)
        write_json(args.destination / 'datastore_upload_complete.json', receipt)
        print(json.dumps(receipt, indent=2))
    else:
        print('Verified curated delivery:', args.destination)
