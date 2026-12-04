"""Try a user-declared mask sequence for a no-brightness calibration baseline.

Selection is explicitly exploratory: record every attempt and its retained domain,
stop at the first passing producer result, and preserve failures/QA thresholds.
"""
from __future__ import annotations

import json
from pathlib import Path

from drone_cloud_workflow import write_json
from drone_test_settings import build_dark_pixel_mask
from run_drone_calibration_baseline import run_baseline


def run_sweep(catalog, settings, *, package_name, source, staging, work, manifest, registry, thresholds):
    if not thresholds or thresholds != sorted(set(thresholds)) or any(not 0 < t < 1 for t in thresholds):
        raise ValueError('Specify unique increasing mask fractions strictly between zero and one')
    work = Path(work)
    result = dict(status='no_passing_run', purpose='USER_AUTHORIZED_EXPLORATORY_MASK_SELECTION',
                  thresholds=thresholds, brightness_applied=False, attempts=[])
    write_json(work / 'mask_sweep_result.json', result)
    for threshold in thresholds:
        label = f'{threshold*100:g}pct'
        print(f'[MRS2 baseline] Trying fixed relative brightness threshold {label}', flush=True)
        current = json.loads(json.dumps(settings))
        flight = current['flights'][package_name]
        flight['processing_mask'] = build_dark_pixel_mask(
            source, flight['wavelengths_nm'], flight['source_radiometry'],
            work / 'masks' / (label+'.tif'), threshold_fraction=threshold)
        settings_path = work / 'settings' / (label+'.json')
        write_json(settings_path, current)
        report = run_baseline(catalog, current, package_name=package_name, staging=staging,
                              work=work / 'execution', manifest=manifest, registry=registry,
                              run_id='mrs2_no_brightness_mask'+label+'_20261130')
        policy = json.loads((work / 'masks' / (label+'.policy.json')).read_text())
        result['attempts'].append(dict(threshold_fraction=threshold, pixel_counts=policy['counts'],
                                       settings_path=str(settings_path), report=report))
        write_json(work / 'mask_sweep_result.json', result)
        if report['status'] == 'complete':
            result.update(status='complete', selected_threshold=threshold, selected_report=report)
            write_json(work / 'mask_sweep_result.json', result)
            break
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ['catalog', 'settings', 'source', 'staging', 'work', 'manifest', 'registry']:
        parser.add_argument('--'+argument, type=Path, required=True)
    parser.add_argument('--package', required=True)
    parser.add_argument('--threshold', type=float, action='append', required=True)
    args = parser.parse_args()
    result = run_sweep(json.loads(args.catalog.read_text()), json.loads(args.settings.read_text()),
                       package_name=args.package, source=args.source, staging=args.staging, work=args.work,
                       manifest=args.manifest, registry=args.registry, thresholds=args.threshold)
    print(json.dumps(dict(status=result['status'], selected_threshold=result.get('selected_threshold'),
                         attempts=[dict(threshold=a['threshold_fraction'],status=a['report']['status'],
                                        pixel_counts=a['pixel_counts']) for a in result['attempts']]),indent=2))
