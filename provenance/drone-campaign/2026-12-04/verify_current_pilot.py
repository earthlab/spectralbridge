"""Independently replay pilot arithmetic/table coordinates and test the bulk handoff."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

import numpy as np
import pyarrow.parquet as pq


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    from drone_vm_campaign import require_current_pilot
    from spectralbridge.drone_campaign_inputs import file_sha256
    from spectralbridge.envi import hdr_to_dict, memmap_bsq
    from spectralbridge.pipelines.bulk import run_bulk_pipeline
    from spectralbridge.bulk.provenance import write_json_atomic

    report = json.loads((args.work / 'drone_2023_2024_calibrated_v1/pilot_result.json').read_text())
    prep = json.loads((args.work / 'preparation_status.json').read_text())
    contracts = json.loads(Path(prep['contracts']).read_text())
    polygons = args.work / 'inputs/drone_campaign_half_diameter_crowns.geojson'
    registry = Path('provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json')
    require_current_pilot(report, contracts, manifest=Path(prep['manifest']), polygons=polygons,
                          translation_registry=registry, targets=('Landsat_8_OLI',), naming_style='micasense', output_scale_factor=10000.0)
    flight = Path(next(iter(report['flights'].values()))['flight_dir'])
    result = json.loads((flight.parent / 'pipeline_result.json').read_text())
    audit = result['qa_summary']['files'][0]
    product = audit['translation_products'][0]
    source, target = Path(product['source_corrected_img']), Path(product['output_img'])
    sh, th = hdr_to_dict(source.with_suffix('.hdr')), hdr_to_dict(target.with_suffix('.hdr'))
    raw, translated = memmap_bsq(source, sh), memmap_bsq(target, th)
    scales = np.broadcast_to(np.asarray(product['input_radiometry']['scale']), (raw.shape[0],))
    offsets = np.broadcast_to(np.asarray(product['input_radiometry']['offset']), (raw.shape[0],))
    factor = float(th['reflectance scale factor'])
    nodata = float(sh['data ignore value'])
    bands = []
    for index, band in enumerate(product['bands']):
        native = band['native_source_band_index'] - 1
        gain = 1 + product['brightness_adjustment']['configuration']['bands'][str(band['target_band_index'])] / 100
        count = 0
        maximum = 0.
        for row in range(0, raw.shape[1], 128):
            values = np.asarray(raw[native, row:row + 128], dtype=float)
            actual = np.asarray(translated[index, row:row + 128], dtype=float)
            valid = np.isfinite(values) & (values != nodata)
            assert np.array_equal(valid, np.isfinite(actual) & (actual != nodata))
            expected = ((values[valid] * scales[native] + offsets[native]) * band['slope'] + band['intercept']) * gain
            assert np.allclose(actual[valid] / factor, expected, rtol=2e-6, atol=2e-7)
            if expected.size:
                maximum = max(maximum, float(np.max(np.abs(actual[valid] / factor - expected))))
            count += int(valid.sum())
        bands.append(dict(band=band['target_band_index'], valid_pixels=count, maximum_fractional_error=maximum))
    table_checks = []
    for path, cube, scales_for_table, offsets_for_table in [
        (Path(result['outputs'][0]), raw, scales, offsets),
        (Path(result['translated_libraries'][0]), translated, np.full(5, 1 / factor), np.zeros(5)),
    ]:
        pf = pq.ParquetFile(path)
        columns = [c for c in pf.schema.names if c.startswith(('micasense_b', 'raw_b'))]
        assert len(columns) == cube.shape[0]
        error, rows = 0., 0
        for batch in pf.iter_batches(batch_size=65536, columns=['row', 'col', *columns]):
            ys, xs = batch.column(0).to_numpy().astype(int), batch.column(1).to_numpy().astype(int)
            for index in range(len(columns)):
                expected = np.asarray(cube[index, ys, xs], dtype=float) * scales_for_table[index] + offsets_for_table[index]
                actual = batch.column(index + 2).to_numpy()
                assert np.allclose(actual, expected, rtol=2e-6, atol=2e-7)
                error = max(error, float(np.max(np.abs(actual - expected))))
            rows += batch.num_rows
        table_checks.append(dict(path=str(path), rows=rows, maximum_fractional_error=error))
    preflight = run_bulk_pipeline(report['flight_products'], args.work / 'pilot_bulk_preflight' / report['signature'][:16],
                                  input_mode='flightline_outputs', analysis='translation',
                                  translation_pairs=['MicaSense_to-match_OLI_and_OLI-2__to__Landsat_8_OLI'],
                                  preflight_only=True, on_invalid='error', materialize_observations=False,
                                  spectral_library=Path(result['translated_libraries'][0]),
                                  make_summary_plots=False, make_full_spectral_reports=False)
    assert preflight['accepted_flightline_count'] == 1
    model = next(flight.glob('correction_models/*/*brdf_model.json'))
    fits = json.loads(model.read_text())['validation']['fits']
    assert all(fit['status'] == 'VALID' for fit in fits)
    evidence = Path(__file__).parent / 'current_pilot_evidence'
    evidence.mkdir(exist_ok=True)
    proof = dict(status='pass', signature=report['signature'], flight=flight.name, brdf_valid_bands=len(fits),
                 bands=bands, polygon_tables=table_checks, bulk_preflight_accepted=1,
                 scientific_qa_status=audit.get('scientific_qa_status'), source_crs=sh.get('coordinate system string'),
                 execution='Real staged source bytes through the VM runner on the local host; not a remote VM run or full campaign',
                 input_metadata_hashes={p.name: file_sha256(p) for p in (Path(report['run_root']) / 'input_metadata').rglob('*') if p.is_file()})
    write_json_atomic(evidence / 'verification.json', proof)
    for name, path in [('pipeline_result.json', flight.parent / 'pipeline_result.json'),
                       ('run_configuration.json', Path(report['run_root']) / 'run_configuration.json'),
                       ('translation.json', Path(product['provenance_json'])), ('brdf_model.json', model),
                       ('translation_qa.png', Path(audit['translation_qa_paths'][0])),
                       ('native_qa.png', Path(audit['qa_plot_path']))]:
        shutil.copy2(path, evidence / name)
    write_json_atomic(evidence / 'bulk_preflight.json', preflight)
    print(json.dumps(proof, indent=2), flush=True)


if __name__ == '__main__':
    main()
