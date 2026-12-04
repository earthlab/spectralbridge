"""Independently verify every pilot raster/table value against recorded coefficients.

Uses bounded raster windows and Parquet batches. Does not invoke translation math,
fit coefficients, or claim independent HLS accuracy.
"""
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
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd() / 'scripts'))
    from spectralbridge.drone_campaign_inputs import file_sha256
    from spectralbridge.envi import hdr_to_dict, memmap_bsq
    from drone_vm_campaign import require_current_pilot

    report = json.loads(args.report.read_text())
    baseline = json.loads(args.baseline.read_text())
    root = Path(report['run_root'])
    config = json.loads((root / 'run_configuration.json').read_text())
    key = next(iter(report['flights']))
    contract = dict(config['contracts'][key])
    for field in ['brightness_record', 'translation_brightness_record', 'translation_brightness_mask_sha256']:
        contract.pop(field, None)
    require_current_pilot(report, {key: contract}, manifest=Path('src/spectralbridge/data/drone_field_manifest.csv'),
                          polygons=None, translation_registry=Path('provenance/drone-calibration-translation/2026-11-19/aop-translation-audit/aop_derived_micasense_to_landsat_fractional_reflectance_registry.json'),
                          targets=report['targets'], naming_style=config['naming_style'],
                          output_scale_factor=report['output_scale_factor'])
    flight = Path(report['flights'][key]['flight_dir'])
    base_flight = Path(baseline['flights'][key]['flight_dir'])
    result = json.loads((flight.parent / 'pipeline_result.json').read_text())
    audit = result['qa_summary']['files'][0]
    product = audit['translation_products'][0]
    source = Path(product['source_corrected_img'])
    target = Path(product['output_img'])
    base_target = next(base_flight.glob('*micasense_translated_to_oli_envi.img'))
    base_source = base_flight / source.name
    assert file_sha256(source) == file_sha256(base_source), 'Native correction differs from matched baseline'
    sh, th, bh = [hdr_to_dict(p.with_suffix('.hdr')) for p in [source, target, base_target]]
    cubes = [memmap_bsq(p, h) for p, h in zip([source, target, base_target], [sh, th, bh], strict=True)]
    native, translated, unadjusted = cubes
    calibration = product['input_radiometry']
    scales = np.broadcast_to(np.asarray(calibration['scale'], dtype=float), (native.shape[0],))
    offsets = np.broadcast_to(np.asarray(calibration['offset'], dtype=float), (native.shape[0],))
    nodata = float(sh['data ignore value'])
    factor = float(th['reflectance scale factor'])
    percentages = product['brightness_adjustment']['configuration']['bands']
    bands = []
    for index, band in enumerate(product['bands']):
        source_index = band['native_source_band_index'] - 1
        gain = 1 + percentages[str(band['target_band_index'])] / 100
        count = 0
        error = baseline_error = 0.0
        native_sum = target_sum = 0.0
        for start in range(0, native.shape[1], 128):
            block = np.asarray(native[source_index, start:start + 128, :], dtype=float)
            actual_stored = np.asarray(translated[index, start:start + 128, :], dtype=float)
            before_stored = np.asarray(unadjusted[index, start:start + 128, :], dtype=float)
            valid = np.isfinite(block) & (block != nodata)
            assert np.array_equal(valid, np.isfinite(actual_stored) & (actual_stored != nodata))
            assert np.array_equal(valid, np.isfinite(before_stored) & (before_stored != nodata))
            assert np.all(np.isnan(actual_stored[~valid])) if np.isnan(nodata) else np.all(actual_stored[~valid] == nodata)
            physical = block[valid] * scales[source_index] + offsets[source_index]
            expected = (physical * band['slope'] + band['intercept']) * gain
            actual = actual_stored[valid] / factor
            count += int(valid.sum())
            if actual.size:
                error = max(error, float(np.max(np.abs(actual - expected))))
                baseline_error = max(baseline_error, float(np.max(np.abs(actual - before_stored[valid] / factor * gain))))
            native_sum += float(physical.sum())
            target_sum += float(actual.sum())
        assert error < 2e-7 and baseline_error < 2e-7
        bands.append(dict(band=band['target_band_index'], percent=percentages[str(band['target_band_index'])],
                          valid_pixels=count, max_fractional_equation_error=error,
                          max_fractional_baseline_gain_error=baseline_error,
                          native_mean_fraction=native_sum / count, adjusted_mean_fraction=target_sum / count))
    parquet = target.with_suffix('.parquet')
    table = pq.ParquetFile(parquet)
    value_columns = [c for c in table.schema.names if c.startswith('micasense_b')]
    assert len(value_columns) == len(bands)
    table_error = 0.0
    table_rows = 0
    last_pixel = -1
    for batch in table.iter_batches(batch_size=65536, columns=['row', 'col', *value_columns]):
        rows = batch.column(0).to_numpy().astype(int)
        cols = batch.column(1).to_numpy().astype(int)
        pixels = rows * translated.shape[2] + cols
        assert pixels[0] > last_pixel and np.all(np.diff(pixels) > 0)
        last_pixel = pixels[-1]
        for index in range(len(value_columns)):
            observed = batch.column(index + 2).to_numpy()
            expected = np.asarray(translated[index, rows, cols], dtype=float) / factor
            table_error = max(table_error, float(np.max(np.abs(observed - expected))))
        table_rows += batch.num_rows
    assert table_error < 2e-7
    assert table_rows == bands[0]["valid_pixels"]
    verification = dict(status='pass', execution='local staged CyVerse mirror through VM runner; no network/VM execution or upload',
                        signature=report['signature'], flight_id=flight.name, corrected_image_sha256=file_sha256(source),
                        original_source_sha256=contract['source_sha256'],
                        native_image_identical_to_masked_baseline=True, bands=bands,
                        parquet_rows=table_rows, max_parquet_fractional_error=table_error,
                        brdf_status=audit.get('brdf_status'), scientific_qa_status=audit.get('scientific_qa_status'),
                        correction_flags=audit['flags'], warnings=audit.get('qa_warnings'),
                        limitations=['Draft scene-specific gains; no independent HLS accuracy validation.',
                                     'Nearest-camera contributors and vertical-datum assumptions retained.',
                                     '10% relative-visible exclusion is a dark-pixel proxy, not verified shade.'])
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'independent_verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    for filename, path in [('campaign_result.json', args.report), ('run_configuration.json', root / 'run_configuration.json'),
                           ('pipeline_result.json', flight.parent / 'pipeline_result.json'),
                           ('translation.json', Path(product['provenance_json'])),
                           ('translation_qa.json', target.with_name(target.stem + '__translation_qa.json')),
                           ('translation_qa.png', target.with_name(target.stem + '__translation_qa.png')),
                           ('native_qa.png', Path(audit['qa_plot_path']))]:
        shutil.copy2(path, args.output / filename)
    print(json.dumps(verification, indent=2))


if __name__ == '__main__':
    main()
