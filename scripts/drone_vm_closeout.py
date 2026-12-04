"""Complete the verified VM campaign with compact bulk, polygon libraries and delivery.

Original flight products are immutable inputs. The intentional merged polygon
libraries are scientific datasets, never an ordinary bulk pixel cache.
"""
from __future__ import annotations

import json
from pathlib import Path

from spectralbridge.bulk.provenance import write_json_atomic
from spectralbridge.drone_campaign_inputs import file_sha256
from drone_vm_campaign import _identity, verify_flight

OLI_PAIR = 'MicaSense_to-match_OLI_and_OLI-2__to__Landsat_8_OLI'


def _fingerprint(path):
    path = Path(path).resolve()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=file_sha256(path))


def _merge_library(paths, destination):
    """Reuse the physical-unit merge, atomically, with source/output hash checkpoints."""
    from spectralbridge.pipelines.drone import _merge_drone_polygon_outputs
    destination = Path(destination)
    sources = [_fingerprint(p) for p in sorted(paths)]
    implementation = file_sha256(Path(_merge_drone_polygon_outputs.__code__.co_filename))
    if not sources:
        raise ValueError('No polygon observations available for spectral library')
    marker = destination.with_suffix('.sources.json')
    if destination.is_file() and marker.is_file():
        try:
            previous = json.loads(marker.read_text())
        except (OSError, json.JSONDecodeError):
            previous = {}
        if previous.get('sources') == sources and previous.get('implementation_sha256') == implementation and previous.get('output') == _fingerprint(destination):
            return destination
    temporary = destination.with_name(destination.stem + '.partial.parquet')
    temporary.unlink(missing_ok=True)
    try:
        _merge_drone_polygon_outputs([s['path'] for s in sources], temporary)
        if destination.is_file() and file_sha256(destination) == file_sha256(temporary):
            temporary.unlink()
        else:
            temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    write_json_atomic(marker, dict(sources=sources, output=_fingerprint(destination), implementation_sha256=implementation,
                                  semantics='Intentional physical-reflectance polygon dataset; no bulk pixel cache'))
    return destination


def finalize_vm_campaign(report, *, extraction_workers=1, make_figures=True):
    """Require exact completed population; assemble libraries, run compact bulk and summaries.

    Completed flights without polygon overlap remain in the analysis population
    and the library coverage ledger, but contribute no invented library rows.
    """
    from spectralbridge.bulk.flightline_outputs import discover_completed_flightlines
    from spectralbridge.pipelines.bulk import run_bulk_pipeline
    from spectralbridge.bulk.results import summarize_bulk_results
    from spectralbridge.bulk import BulkResultsConfig
    import pyarrow.parquet as pq

    if report.get('scope') != 'campaign' or report.get('status') != 'complete' or not report.get('flights'):
        raise ValueError('Bulk/library closeout requires a complete nonempty campaign')
    root = Path(report['run_root']).resolve()
    products = Path(report['flight_products']).resolve()
    if not products.is_relative_to(root):
        raise ValueError('Flight products must belong to the campaign run')
    configuration = json.loads((root / 'run_configuration.json').read_text())
    if _identity(configuration) != report['signature']:
        raise ValueError('Campaign configuration integrity mismatch')
    if set(configuration['contracts']) != set(report['flights']):
        raise ValueError('Campaign completion omits configured flights')
    if report['targets'] != ['Landsat_8_OLI']:
        raise ValueError('Current drone library closeout requires the configured OLI-only relationship')
    native_paths, translated_paths, coverage, expected = [], [], [], set()
    for index, (key, status) in enumerate(sorted(report['flights'].items()), 1):
        print(f'[VM closeout] verify flight {index}/{len(report["flights"])}: {key}', flush=True)
        if status.get('status') != 'complete':
            raise ValueError(f'Incomplete flight: {key}')
        flight = Path(status['flight_dir']).resolve()
        if not flight.is_relative_to(products):
            raise ValueError('Flight lies outside the configured product tree')
        result = json.loads((flight.parent / 'pipeline_result.json').read_text())
        contract = configuration['contracts'][key]
        verify_flight(result, report['targets'], report['output_scale_factor'],
                      contract.get('translation_brightness_record'))
        audit = result['qa_summary']['files'][0]
        if result['qa_summary'].get('extraction_mode') != 'polygon':
            # Source audits retain the explicit configuration even in older summaries.
            if contract['pipeline'].get('extraction_mode') != 'polygon':
                raise ValueError('Spectral library requires per-flight polygon extraction')
        native = [Path(p) for p in result.get('outputs', []) if str(p).endswith('_polygons.parquet')]
        translated = [Path(p) for p in result.get('translated_libraries', []) if str(p).endswith('__polygons.parquet')]
        no_overlap = audit.get('status') == 'success_qa_only_no_polygon_overlap'
        if not no_overlap and (len(native) != 1 or len(translated) != 1):
            raise ValueError(f'Missing/ambiguous native or OLI polygon library: {flight.name}')
        for path in [*native, *translated]:
            if not path.resolve().is_relative_to(flight) or not path.is_file():
                raise ValueError('Library source must be an existing run-owned polygon product')
        native_paths.extend(native)
        translated_paths.extend(translated)
        if flight.name in expected:
            raise ValueError('Duplicate flight identity in campaign completion ledger')
        expected.add(flight.name)
        coverage.append(dict(remote_package=key, flightline_id=flight.name, status=audit['status'],
                             native=[_fingerprint(p) for p in native], translated=[_fingerprint(p) for p in translated],
                             native_rows=sum(pq.ParquetFile(p).metadata.num_rows for p in native),
                             translated_rows=sum(pq.ParquetFile(p).metadata.num_rows for p in translated),
                             brightness=contract.get('translation_brightness_record')))
    _, flights = discover_completed_flightlines(products, translation_pairs=[OLI_PAIR])
    accepted = [f for f in flights if f.status == 'accepted']
    if len(flights) != len(expected) or len(accepted) != len(expected) or {f.canonical_flightline_id for f in accepted} != expected:
        raise ValueError('Bulk discovery does not recover the exact completed campaign population')
    bulk_root = root / 'bulk_products'
    libraries = bulk_root / 'spectral_library'
    libraries.mkdir(parents=True, exist_ok=True)
    write_json_atomic(libraries / 'flightline_coverage.json', dict(flights=coverage, expected_flights=sorted(expected)))
    print('[VM closeout] assembling native and OLI polygon spectral libraries', flush=True)
    native_library = _merge_library(native_paths, libraries / 'drone_native_polygon_spectral_library.parquet')
    oli_library = _merge_library(translated_paths, libraries / 'drone_oli_polygon_spectral_library.parquet')
    common = dict(input_mode='flightline_outputs', input_kind='full', analysis='translation',
                  translation_pairs=[OLI_PAIR], on_invalid='error', materialize_observations=False,
                  extraction_workers=extraction_workers, make_full_spectral_reports=False)
    print('[VM closeout] compact bulk preflight', flush=True)
    preflight = run_bulk_pipeline(products, bulk_root / 'preflight', preflight_only=True,
                                 spectral_library=None, make_summary_plots=False, **common)
    if preflight['accepted_flightline_count'] != len(expected):
        raise ValueError('Bulk preflight population differs from completed campaign')
    print('[VM closeout] compact bulk analysis', flush=True)
    bulk = run_bulk_pipeline(products, bulk_root / 'analysis', spectral_library=oli_library,
                             make_summary_plots=make_figures, **common)
    if bulk['accepted_flightline_count'] != len(expected):
        raise ValueError('Bulk result population differs from completed campaign')
    print('[VM closeout] interpreting compact bulk outputs', flush=True)
    summary = summarize_bulk_results(bulk_root / 'analysis', config=BulkResultsConfig(),
                                    make_figures=make_figures, make_report=True)
    # All descendants, not just a curated subset, are included in the delivery.
    manifest = {str(p.relative_to(bulk_root)): _fingerprint(p) for p in sorted(bulk_root.rglob('*'))
                if p.is_file() and p.name != 'bulk_manifest.json'}
    write_json_atomic(bulk_root / 'bulk_manifest.json', dict(
        campaign_signature=report['signature'], products=manifest,
        native_library=str(native_library), oli_library=str(oli_library),
        translation_pairs=[OLI_PAIR], evidence_boundary='Existing translation plus brightness application diagnostics, not new empirical calibration',
        preflight=preflight, analysis=bulk, summary=summary))
    completed = dict(report, bulk_products=str(bulk_root), bulk_status='complete',
                     spectral_libraries=dict(native=str(native_library), oli=str(oli_library)))
    write_json_atomic(root / 'campaign_result.json', completed)
    return completed
