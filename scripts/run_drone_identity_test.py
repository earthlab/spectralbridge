"""Execute explicitly selected real Data Store flight tests using bound identity settings.

A staged mirror supports local execution of the same VM producer without another
network transfer. Raster science is never mocked; all original bytes are bound
by the reviewed settings' SHA-256 identities. No upload capability is provided.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil

from spectralbridge.remote import RemoteEntry, remote_parent
from drone_cloud_workflow import select_inventory, write_json
from drone_integration_cohort import select_cohort
from drone_test_settings import bind_identity_test_contracts, reviewed_manifest_for_flight
from drone_vm_campaign import run_vm_campaign


class StagedDroneBackend:
    """Read-only Data Store snapshot backed by actual staged source bytes."""
    name = 'sha256-bound-staged-cyverse'
    executable = None

    def __init__(self, catalog, staging):
        self.directories = {}
        self.local = {}
        for package in catalog['packages']:
            folder = Path(staging) / package['package_name']
            remote = package['raster_package']
            self._entry(remote, collection=True)
            for role, path in package['raster_files'].items():
                self._entry(path, size=package['raster_bytes'][role])
                self.local[path] = folder / path.rsplit('/', 1)[-1]
            self._entry(package['camera_path'], size=package['camera_bytes'])
            self.local[package['camera_path']] = folder / package['camera_filename']

    def _entry(self, path, *, collection=False, size=None):
        parent = remote_parent(path)
        self.directories.setdefault(parent, {})[path] = RemoteEntry(
            path, path.rsplit('/', 1)[-1], collection, size)
        if collection:
            self.directories.setdefault(path, {})

    def ensure_available(self):
        return None

    def path_exists(self, path):
        return path in self.directories or path in self.local

    def verify_access(self, path):
        if not self.path_exists(path):
            raise FileNotFoundError(path)

    def list_directory(self, path):
        self.verify_access(path)
        return list(self.directories[path].values())

    def download_file(self, remote, local):
        source = self.local[remote]
        if not source.is_file():
            raise FileNotFoundError(f'Source not staged: {remote}')
        shutil.copy2(source, local)


def run_identity_tests(catalog, contracts, *, backend, work, manifest, registry, package_names=None):
    """Run every selected real flight; retain each original producer failure."""
    from spectralbridge import inspect_drone_collection
    packages = select_cohort(catalog, package_names) if package_names is not None else select_cohort(catalog)
    sources = {p['year']: remote_parent(p['raster_package']) for p in packages}
    inventory = inspect_drone_collection(sources, years=tuple(sorted(sources)), manifest=manifest, backend=backend)
    reports = {}
    result = dict(scope='integration_test', status='incomplete', expected_flights=len(packages),
                  selected_packages=[p['package_name'] for p in packages], flights=reports)
    output = Path(work) / ('four_flight_result.json' if package_names is None else 'integration_result.json')
    for package in packages:
        name = package['package_name']
        print(f'[identity test] Starting {name}', flush=True)
        try:
            selected = select_inventory(inventory, name)
            contract = contracts[package['raster_package']]
            effective_manifest = reviewed_manifest_for_flight(
                manifest, selected.eligible_packages[0].manifest_id, contract.get('acquisition_override'),
                Path(work) / 'reviewed_manifests' / (name + '.csv'))
            report = run_vm_campaign(
                selected, {package['raster_package']: contracts[package['raster_package']]},
                work=Path(work), run_id='identity-test-' + name, backend=backend,
                manifest=effective_manifest, polygons=None, translation_registry=registry,
                scope='integration_test')
            reports[name] = report
        except Exception as exc:
            reports[name] = dict(status='failed', error=f'{type(exc).__name__}: {exc}')
        write_json(output, result)
    if len(reports) == len(packages) and all(r['status'] == 'complete' for r in reports.values()):
        result['status'] = 'complete'
    write_json(output, result)
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--staging', type=Path, required=True)
    parser.add_argument('--settings', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--registry', type=Path, required=True)
    parser.add_argument('--package', action='append', dest='packages', help='Exact package name; repeat for any explicit cohort')
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text())
    settings = json.loads(args.settings.read_text())
    names = args.packages or list(settings['flights'])
    packages = select_cohort(catalog, names)
    contracts = bind_identity_test_contracts(packages, args.staging, settings, args.work / 'contracts')
    result = run_identity_tests(catalog, contracts, backend=StagedDroneBackend(catalog, args.staging),
                                work=args.work, manifest=args.manifest, registry=args.registry, package_names=names)
    print(json.dumps({name: report['status'] for name, report in result['flights'].items()}, indent=2))
