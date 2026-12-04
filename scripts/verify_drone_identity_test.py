"""Independently check real identity-test output arithmetic and compact artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import rasterio
from spectralbridge.drone_campaign_inputs import file_sha256
from spectralbridge.envi import hdr_to_dict
from spectralbridge.radiometry import Radiometry
from spectralbridge.drone_translation import load_drone_translation_plans
from drone_cloud_workflow import write_json


def verify_result(result, registry, *, brightness_expected=True):
    """Check every translated finite pixel against native affine units/coefficients."""
    expected = result.get('expected_flights', 0)
    if result['status'] != 'complete' or not isinstance(expected, int) or expected <= 0 or len(result['flights']) != expected:
        raise ValueError('Expected every explicitly selected real-flight integration test to complete')
    if 'selected_packages' in result and set(result['selected_packages']) != set(result['flights']):
        raise ValueError('Completed flight identities differ from the selected cohort')
    verification = dict(status='complete', scope=result.get('scope', 'integration_test'), brightness_expected=brightness_expected, flights={})
    for name, report in result['flights'].items():
        print('[independent verification]', name, flush=True)
        flight = Path(next(iter(report['flights'].values()))['flight_dir'])
        pipeline = json.loads((flight.parent / 'pipeline_result.json').read_text())
        audit = pipeline['qa_summary']['files'][0]
        for flag in ['topo_applied', 'brdf_applied', 'camera_geometry_applied', 'translation_applied']:
            if audit['flags'].get(flag) is not True:
                raise ValueError(f'{name}: missing real stage {flag}')
        if audit['flags'].get('brightness_applied') is not brightness_expected:
            raise ValueError(f'{name}: brightness application differs from requested baseline')
        header = hdr_to_dict(Path(audit['corrected_raster_path']).with_suffix('.hdr'))
        radiometry = Radiometry.from_header(header).require_valid()
        if not brightness_expected and (radiometry.encoding or {}).get('brightness_calibration_id'):
            raise ValueError('No-brightness baseline carries an applied brightness calibration')
        plans = {p.target_sensor: p for p in load_drone_translation_plans(
            registry, source_wavelengths_nm=header['wavelength'],
            target_sensors=['Landsat_8_OLI', 'Landsat_9_OLI-2'])}
        measurements = {}
        with rasterio.open(audit['corrected_raster_path']) as native:
            for product in audit['translation_products']:
                counts, largest = 0, 0.0
                plan = plans[product['target_sensor']]
                storage_factor = float(report['output_scale_factor'])
                target_radiometry = Radiometry.from_header(hdr_to_dict(Path(product['output_hdr']))).require_valid()
                if target_radiometry.scale != 1 / storage_factor or target_radiometry.offset != 0:
                    raise ValueError('Translated header decoder differs from declared storage factor')
                with rasterio.open(product['output_img']) as target:
                    if native.shape != target.shape or native.crs != target.crs or native.transform != target.transform:
                        raise ValueError('Translated grid differs from native corrected grid')
                    for row in range(0, native.height, 128):
                        window = rasterio.windows.Window(0, row, native.width, min(128, native.height-row))
                        for band in plan.bands:
                            original = native.read(band.native_source_band_index, window=window)
                            multiplier = np.broadcast_to(np.asarray(radiometry.scale), (native.count,))[band.native_source_band_index-1]
                            offset = np.broadcast_to(np.asarray(radiometry.offset), (native.count,))[band.native_source_band_index-1]
                            expected = (band.slope * (original.astype('float64') * multiplier + offset) + band.intercept) * storage_factor
                            observed = target.read(band.target_band_index, window=window)
                            valid = np.isfinite(observed)
                            if target.nodata is not None:
                                valid &= observed != target.nodata
                            expected_valid = np.isfinite(original)
                            if native.nodata is not None:
                                expected_valid &= original != native.nodata
                            np.testing.assert_array_equal(valid, expected_valid)
                            if not np.isfinite(expected[valid]).all():
                                raise ValueError('Translation valid where native source is invalid')
                            np.testing.assert_allclose(observed[valid], expected[valid], rtol=2e-6, atol=.002)
                            if valid.any():
                                largest = max(largest, float(np.max(np.abs(observed[valid]-expected[valid]))))
                            counts += int(valid.sum())
                measurements[product['target_sensor']] = dict(finite_band_values_checked=counts,
                                                               maximum_absolute_storage_residual=largest)
        tables = {}
        for path in sorted(flight.glob('*.parquet')):
            table = pq.ParquetFile(path)
            if table.metadata.num_rows <= 0:
                raise ValueError(f'Empty extraction: {path}')
            tables[path.name] = dict(rows=table.metadata.num_rows, bytes=path.stat().st_size, sha256=file_sha256(path))
        if len(tables) != 3:
            raise ValueError('Expected native plus two translated full-flight Parquets')
        recipe = json.loads((flight / 'campaign_provenance/source_recipe.json').read_text())
        configuration = json.loads((Path(report['run_root']) / 'run_configuration.json').read_text())
        contract = next(iter(configuration['contracts'].values()))
        source_folder = Path(report['run_root']).parents[1] / 'staged_sources' / f"{int(audit['acquisition_datetime_used'][:4])}_{name}"
        for filename, digest in recipe['sources'].items():
            if file_sha256(source_folder / filename) != digest:
                raise ValueError(f'Source modified during processing: {filename}')
        if contract['source_sha256'] not in recipe['sources'].values():
            raise ValueError('Recipe does not retain original source H5 identity')
        images = [Path(audit['corrected_raster_path'])] + [Path(p['output_img']) for p in audit['translation_products']]
        core = {str(p): dict(sha256=file_sha256(p), modified_time_ns=p.stat().st_mtime_ns)
                for p in images}
        verification['flights'][name] = dict(translations=measurements, parquet=tables, core_images=core,
                                              scientific_qa_status=audit['scientific_qa_status'],
                                              qa_warnings=audit.get('qa_warnings'), source_unchanged=True)
    return verification


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--result', type=Path, required=True)
    parser.add_argument('--registry', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--no-brightness', action='store_true')
    args = parser.parse_args()
    write_json(args.output, verify_result(json.loads(args.result.read_text()), args.registry, brightness_expected=not args.no_brightness))
