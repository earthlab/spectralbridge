"""Run the explicitly user-selected successful cohort, or retry verified delivery."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--upload-only', action='store_true')
    parser.add_argument('--client', default='gocmd')
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    from spectralbridge.bulk.provenance import write_json_atomic
    evidence = Path(__file__).resolve().parent
    result_path = evidence / 'successful_subset_result.json'
    if args.upload_only:
        from drone_cloud_workflow import JsonGocmdBackend
        from drone_vm_campaign import upload_verified_campaign
        report = json.loads(result_path.read_text())
        backend = JsonGocmdBackend(args.client)
        backend.ensure_available()
        delivery = upload_verified_campaign(
            report, backend=backend,
            remote_results_parent='i:/iplant/home/shared/earthlab/macrosystems/field-data/output/spectralbridge_processed')
        write_json_atomic(evidence / 'successful_subset_delivery.json', delivery)
        print(json.dumps(delivery, indent=2), flush=True)
        return
    from drone_vm_subset import finalize_successful_subset
    source = json.loads((evidence / 'local_campaign_result.json').read_text())
    excluded = [key for key, value in source['flights'].items() if value['status'] == 'blocked_or_failed']
    print('User-selected cohort:', len(source['flights']) - len(excluded), 'included;', len(excluded), 'excluded', flush=True)
    report = finalize_successful_subset(
        source, excluded_packages=excluded,
        reason="User instruction 2026-12-04: let's just exclude the ones with errors and run the bulk drone pipeline",
        work=args.work, run_id='drone_2023_2024_successful38_of43', extraction_workers=1, make_figures=True)
    write_json_atomic(result_path, report)
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
