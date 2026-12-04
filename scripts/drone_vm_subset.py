"""Explicit successful-flight subset closeout without mutating source products."""
from __future__ import annotations

import json
from pathlib import Path
import shutil

from spectralbridge.bulk.provenance import write_json_atomic
from spectralbridge.drone_campaign_inputs import file_sha256
from drone_vm_campaign import _identity, verify_flight
from drone_vm_closeout import OLI_PAIR, _fingerprint, _merge_library


def select_completed_cohort(report, excluded_packages, reason):
    """Require explicit exclusion of exactly the failed parent-flight population."""
    if not str(reason).strip():
        raise ValueError('Explicit subset selection reason required')
    if report.get('scope') != 'campaign' or not report.get('flights'):
        raise ValueError('Expected a nonempty source campaign')
    exclusions = list(excluded_packages)
    if not exclusions or len(set(exclusions)) != len(exclusions):
        raise ValueError('Explicit nonempty unique exclusions required')
    flights = report['flights']
    failures = {key for key, value in flights.items() if value.get('status') == 'blocked_or_failed'}
    if set(exclusions) != failures:
        raise ValueError('Exclusions must exactly identify the failed source flights')
    included = {key: value for key, value in flights.items() if key not in failures}
    if not included or any(value.get('status') != 'complete' for value in included.values()):
        raise ValueError('Every selected flight must be complete')
    root = Path(report['run_root']).resolve()
    configuration = json.loads((root / 'run_configuration.json').read_text())
    if _identity(configuration) != report['signature'] or set(configuration['contracts']) != set(flights):
        raise ValueError('Source campaign configuration/population integrity mismatch')
    return configuration, included, {key: flights[key] for key in sorted(failures)}


def _copy_delivery_tree(source, destination):
    """Make durable byte-identical delivery copies; bulk reads original sources."""
    source, destination = Path(source), Path(destination)
    for path in sorted(source.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'Delivery source contains a symlink: {path}')
        if not path.is_file():
            continue
        target = destination / path.relative_to(source)
        digest = file_sha256(path)
        if target.is_file() and target.stat().st_size == path.stat().st_size and file_sha256(target) == digest:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + '.delivery-partial')
        try:
            shutil.copy2(path, temporary)
            if file_sha256(temporary) != digest or file_sha256(path) != digest:
                raise ValueError(f'Source changed during delivery preparation: {path}')
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def finalize_successful_subset(report, *, excluded_packages, reason, work,
                               run_id='drone_successful_subset', extraction_workers=1,
                               make_figures=True):
    """Analyze precisely the selected successes, then prepare a durable delivery.

    Source rasters/tables are read in place. Copies are made only for the
    explicitly requested individual-product delivery, after analytical closeout.
    """
    from spectralbridge.bulk.flightline_outputs import discover_completed_flightlines
    from spectralbridge.pipelines.bulk import run_bulk_pipeline
    from spectralbridge.bulk.results import summarize_bulk_results
    from spectralbridge.bulk import BulkResultsConfig
    import pyarrow.parquet as pq

    configuration, selected, excluded = select_completed_cohort(report, excluded_packages, reason)
    source_root = Path(report['run_root']).resolve()
    source_products = Path(report['flight_products']).resolve()
    if not source_products.is_relative_to(source_root):
        raise ValueError('Source products must belong to source campaign')
    if report['targets'] != ['Landsat_8_OLI']:
        raise ValueError('Current subset closeout requires OLI-only translation')
    expected, native_paths, oli_paths, coverage = set(), [], [], []
    for index, (key, value) in enumerate(sorted(selected.items()), 1):
        print(f'[drone subset] verify source {index}/{len(selected)}: {key}', flush=True)
        flight = Path(value['flight_dir']).resolve()
        if not flight.is_relative_to(source_products):
            raise ValueError('Selected source flight lies outside source ownership')
        result = json.loads((flight.parent / 'pipeline_result.json').read_text())
        verify_flight(result, report['targets'], report['output_scale_factor'],
                      configuration['contracts'][key].get('translation_brightness_record'))
        audit = result['qa_summary']['files'][0]
        native = [Path(p) for p in result.get('outputs', []) if str(p).endswith('_polygons.parquet')]
        oli = [Path(p) for p in result.get('translated_libraries', []) if str(p).endswith('__polygons.parquet')]
        no_overlap = audit['status'] == 'success_qa_only_no_polygon_overlap'
        if (no_overlap and (native or oli)) or (not no_overlap and (len(native) != 1 or len(oli) != 1)):
            raise ValueError(f'Ambiguous crown coverage or missing libraries: {flight.name}')
        for path in native + oli:
            if not path.resolve().is_relative_to(flight) or not path.is_file():
                raise ValueError('Library must be backed by the selected original flight')
        if flight.name in expected:
            raise ValueError('Duplicate selected flight identity')
        expected.add(flight.name)
        native_paths.extend(native)
        oli_paths.extend(oli)
        coverage.append(dict(remote_package=key, flightline_id=flight.name, source_flight_dir=str(flight),
                             status=audit['status'], native=[_fingerprint(p) for p in native],
                             translated=[_fingerprint(p) for p in oli],
                             native_rows=sum(pq.ParquetFile(p).metadata.num_rows for p in native),
                             translated_rows=sum(pq.ParquetFile(p).metadata.num_rows for p in oli)))
    _, discovered = discover_completed_flightlines(source_products, translation_pairs=[OLI_PAIR])
    accepted = [f for f in discovered if f.status == 'accepted']
    if len(accepted) != len(expected) or {f.canonical_flightline_id for f in accepted} != expected:
        raise ValueError('Bulk source acceptance differs from the explicitly selected cohort')
    cohort = dict(population_scope='user_selected_successful_subset', reason=reason,
                  original_requested_count=len(report['flights']), included_count=len(selected),
                  excluded_count=len(excluded), included_packages=sorted(selected), exclusions=excluded,
                  source_run_root=str(source_root), source_signature=report['signature'],
                  source_report_sha256=_identity(report),
                  source_configuration_sha256=file_sha256(source_root / 'run_configuration.json'))
    subset_config = dict(schema_version=1, run_id=run_id, scope='campaign', cohort=cohort,
                         contracts={key: configuration['contracts'][key] for key in sorted(selected)},
                         source_configuration=configuration,
                         closeout_implementation_sha256=file_sha256(Path(__file__)),
                         targets=report['targets'], output_scale_factor=report['output_scale_factor'])
    signature = _identity(subset_config)
    root = Path(work).resolve() / run_id / signature[:16]
    if root.is_relative_to(source_products):
        raise ValueError('Subset outputs must be outside immutable source products')
    root.mkdir(parents=True, exist_ok=True)
    write_json_atomic(root / 'run_configuration.json', subset_config)
    inputs = root / 'input_metadata'
    inputs.mkdir(exist_ok=True)
    write_json_atomic(inputs / 'cohort_membership.json', cohort)
    write_json_atomic(inputs / 'source_campaign_result.json', report)
    _copy_delivery_tree(source_root / 'input_metadata', inputs / 'source_inputs')
    bulk_root = root / 'bulk_products'
    libraries = bulk_root / 'spectral_library'
    libraries.mkdir(parents=True, exist_ok=True)
    write_json_atomic(libraries / 'flightline_coverage.json', dict(cohort=cohort, flights=coverage))
    print('[drone subset] assembling intentional native and OLI crown libraries', flush=True)
    native_library = _merge_library(native_paths, libraries / 'drone_native_polygon_spectral_library.parquet')
    oli_library = _merge_library(oli_paths, libraries / 'drone_oli_polygon_spectral_library.parquet')
    common = dict(input_mode='flightline_outputs', input_kind='full', analysis='translation',
                  translation_pairs=[OLI_PAIR], on_invalid='exclude', materialize_observations=False,
                  extraction_workers=extraction_workers, make_full_spectral_reports=False)
    print('[drone subset] compact bulk preflight for exact selected population', flush=True)
    preflight = run_bulk_pipeline(source_products, bulk_root / 'preflight', preflight_only=True,
                                 spectral_library=None, make_summary_plots=False, **common)
    if preflight['accepted_flightline_count'] != len(expected):
        raise ValueError('Bulk preflight differs from selected cohort')
    print('[drone subset] compact bulk analysis from immutable source products', flush=True)
    bulk = run_bulk_pipeline(source_products, bulk_root / 'analysis', spectral_library=oli_library,
                             make_summary_plots=make_figures, **common)
    if bulk['accepted_flightline_count'] != len(expected):
        raise ValueError('Bulk result differs from selected cohort')
    summary = summarize_bulk_results(bulk_root / 'analysis', config=BulkResultsConfig(),
                                    make_figures=make_figures, make_report=True)
    manifest = {str(p.relative_to(bulk_root)): _fingerprint(p) for p in sorted(bulk_root.rglob('*'))
                if p.is_file() and p.name != 'bulk_manifest.json'}
    write_json_atomic(bulk_root / 'bulk_manifest.json', dict(
        campaign_signature=signature, cohort=cohort, products=manifest,
        native_library=str(native_library), oli_library=str(oli_library), translation_pairs=[OLI_PAIR],
        evidence_boundary='Existing translation plus brightness application diagnostics; not new empirical calibration',
        preflight=preflight, analysis=bulk, summary=summary))
    products = root / 'flight_products'
    delivered_flights = {}
    for index, (key, value) in enumerate(sorted(selected.items()), 1):
        flight = Path(value['flight_dir']).resolve()
        relative = flight.parent.relative_to(source_products)
        print(f'[drone subset] durable delivery copy {index}/{len(selected)}: {flight.name}', flush=True)
        _copy_delivery_tree(flight.parent, products / relative)
        delivered_flights[key] = dict(status='complete', flight_dir=str(products / relative / flight.name),
                                     authoritative_source_flight_dir=str(flight))
    completed = dict(status='complete', scope='campaign', population_scope=cohort['population_scope'],
                     completion_semantics='Complete only for explicitly selected successful subset; original full campaign remains incomplete',
                     signature=signature, run_root=str(root), flight_products=str(products),
                     flights=delivered_flights, targets=report['targets'],
                     output_scale_factor=report['output_scale_factor'], cohort=cohort,
                     bulk_products=str(bulk_root), bulk_status='complete',
                     spectral_libraries=dict(native=str(native_library), oli=str(oli_library)))
    write_json_atomic(root / 'campaign_result.json', completed)
    return completed
