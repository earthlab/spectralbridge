"""Read-only, wavelength-driven visual review of every attempted drone flight."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import shutil
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine
from shapely.geometry import box

from spectralbridge.drone_campaign_inputs import file_sha256
from spectralbridge.envi import hdr_to_dict
from spectralbridge.radiometry import Radiometry
from spectralbridge.pipelines.drone import _drone_grid_transforms_match


def rgb_indices(wavelengths, targets=(665., 550., 480.)):
    wavelengths = np.asarray(wavelengths, float)
    if wavelengths.ndim != 1 or not np.isfinite(wavelengths).all():
        raise ValueError('Declared finite wavelengths required; no index-based fallback')
    indices = [int(np.argmin(abs(wavelengths - target))) for target in targets]
    if len(set(indices)) != 3:
        raise ValueError('RGB targets must resolve to three distinct native bands')
    return indices


def read_rgb(path, wavelengths, radiometry, maximum=800):
    indices = rgb_indices(wavelengths)
    with rasterio.open(path) as raster:
        ratio = min(1., maximum / max(raster.width, raster.height))
        size = (max(1, round(raster.height * ratio)), max(1, round(raster.width * ratio)))
        stored = raster.read([i + 1 for i in indices], out_shape=(3, *size),
                             masked=True, resampling=Resampling.nearest)
        valid = ~np.ma.getmaskarray(stored).any(axis=0) & np.isfinite(stored.data).all(axis=0)
        values = np.stack([radiometry.to_physical(stored.data[j], band_index=i) for j, i in enumerate(indices)], axis=-1)
        values[~valid] = np.nan
        return values, dict(bounds=list(raster.bounds), crs=str(raster.crs), shape=list(raster.shape),
                            transform=list(raster.transform), rgb_wavelengths_nm=[float(wavelengths[i]) for i in indices],
                            displayed_finite_fraction=float(valid.mean()))


def stretch_limits(values):
    limits = np.nanquantile(values.reshape(-1, 3), [.02, .98], axis=0)
    if not np.isfinite(limits).all():
        raise ValueError('No finite RGB preview support')
    limits[1] = np.maximum(limits[1], limits[0] + 1e-8)
    return limits


def rgba(values, limits):
    valid = np.isfinite(values).all(axis=-1)
    display = np.clip((values - limits[0]) / (limits[1] - limits[0]), 0, 1)
    return np.dstack([np.nan_to_num(display, nan=0.), valid.astype(float)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=Path, required=True)
    parser.add_argument('--cohort', type=Path, required=True)
    parser.add_argument('--contracts', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    images, reports = args.output / 'flight_images', args.output / 'existing_qa'
    images.mkdir(exist_ok=True)
    reports.mkdir(exist_ok=True)
    attempt, cohort = json.loads(args.attempt.read_text()), json.loads(args.cohort.read_text())
    contracts = json.loads(args.contracts.read_text())
    polygons = gpd.read_file(args.work / 'inputs/drone_campaign_half_diameter_crowns.geojson')
    projected = {}
    records = []
    for index, (key, status) in enumerate(sorted(attempt['flights'].items()), 1):
        contract = contracts[key]
        package = key.rsplit('/', 1)[-1]
        year = 2023 if '/summer-2023-' in key else 2024
        folder = Path(attempt['flight_products']) / f'{year}_{package}'
        result = json.loads((folder / 'pipeline_result.json').read_text())
        audit = result['qa_summary']['files'][0]
        flight_id = audit['flight_stem']
        included = key in cohort['flights']
        print(f'[QA gallery] {index}/{len(attempt["flights"])} {flight_id}: {"included" if included else "excluded"}', flush=True)
        reference = args.work / 'prepared_sources/original_alpha' / str(year) / package / 'verified_reflectance.tif'
        base = Radiometry.from_record(contract['source_radiometry']).require_valid()
        raw, grid = read_rgb(reference, contract['wavelengths_nm'], base)
        limits = stretch_limits(raw)
        flight = folder / flight_id
        native = flight / f'{flight_id}__corrected.img'
        products = audit.get('translation_products', [])
        oli = Path(products[0]['output_img']) if products else None
        panels = [(raw, 'Prepared source (before correction)', grid)]
        grids_match = True
        for path, title in [(native, 'Corrected native' if included else 'Retained topo-only - EXCLUDED'),
                            (oli, 'OLI-like + NIWO brightness' if included else 'OLI-like - unavailable')]:
            if path is not None and path.is_file():
                hdr = hdr_to_dict(path.with_suffix('.hdr'))
                values, info = read_rgb(path, np.asarray(hdr['wavelength'], float), Radiometry.from_header(hdr).require_valid())
                grids_match &= (info['crs'] == grid['crs'] and info['shape'] == grid['shape']
                                and _drone_grid_transforms_match(Affine(*grid['transform'][:6]), Affine(*info['transform'][:6]), tuple(grid['shape'])))
                panels.append((values, title, info))
            else:
                panels.append((None, 'Not produced: processing blocked', None))
        if grid['crs'] not in projected:
            projected[grid['crs']] = polygons.to_crs(grid['crs'])
        pg = projected[grid['crs']]
        left, bottom, right, top = grid['bounds']
        ix = pg.sindex.query(box(left, bottom, right, top), predicate='intersects')
        crowns = pg.iloc[ix]
        fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
        for ax, (values, title, info) in zip(axes, panels):
            ax.set_facecolor('#e8edf1')
            if values is None:
                ax.text(.5, .5, 'Unavailable\nSee exclusion reason', ha='center', va='center', transform=ax.transAxes, color='#a23030')
            else:
                ax.imshow(rgba(values, limits), extent=(left, right, bottom, top), origin='upper')
                if len(crowns):
                    crowns.boundary.plot(ax=ax, color='#ffe066', linewidth=.45, alpha=.9)
                ax.set_xlim(left, right)
                ax.set_ylim(bottom, top)
                waves = '/'.join(f'{w:g}' for w in info['rgb_wavelengths_nm'])
                title += f'\nRGB {waves} nm'
            ax.set_title(title, fontsize=9)
            ax.set(xticks=[], yticks=[])
        disposition = 'INCLUDED - scientific QA caution' if included else 'EXCLUDED - not a complete approved product'
        fig.suptitle(f'{index:02d}. {flight_id} | {disposition}', fontsize=12,
                     color='#14634e' if included else '#a23030', fontweight='bold')
        fig.text(.02, .045, f'{grid["crs"]} | {grid["shape"][1]} x {grid["shape"][0]} pixels | Yellow: supplied half-diameter crowns\n'
                 'Within-flight shared source 2-98% physical RGB stretch; no analytical clipping. Gray = no data. Grid y points up.', fontsize=9)
        fig.subplots_adjust(left=.02, right=.98, bottom=.16, top=.79, wspace=.08)
        image_path = images / f'{flight_id}.png'
        fig.savefig(image_path, dpi=160)
        plt.close(fig)
        preferred = panels[1][0] if panels[1][0] is not None else raw
        plt.imsave(images / f'{flight_id}_thumb.png', rgba(preferred, limits))
        existing = folder / 'qa_summary.pdf'
        pdf_pages = None
        if existing.is_file():
            destination = reports / f'{flight_id}_existing_qa.pdf'
            shutil.copy2(existing, destination)
            assert file_sha256(existing) == file_sha256(destination)
            info = subprocess.check_output(['pdfinfo', str(existing)], text=True)
            pdf_pages = int(next(line.split(':')[1] for line in info.splitlines() if line.startswith('Pages:')))
        flags = audit.get('flags', {})
        ci = audit.get('campaign_inputs') or {}
        record = dict(index=index, flight_id=flight_id, package=package, included=included,
                      status=audit.get('status'), scientific_qa_status=audit.get('scientific_qa_status'),
                      brdf_status=audit.get('brdf_status'), flags=flags, grids_match=bool(grids_match),
                      source_rgb=grid, source_display_limits_physical=limits.tolist(),
                      polygon_count=audit.get('spatial_diagnostics', {}).get('intersecting_polygon_count', 0),
                      retained_pixels=ci.get('retained_pixels'), total_grid_pixels=ci.get('total_pixels'),
                      error=audit.get('error') or audit.get('correction_failure_reason'),
                      native_preview_available=native.is_file(), oli_preview_available=oli is not None and oli.is_file(),
                      image=str(image_path.relative_to(args.output)), thumbnail=str((images / f'{flight_id}_thumb.png').relative_to(args.output)),
                      existing_qa_pdf=str((reports / f'{flight_id}_existing_qa.pdf').relative_to(args.output)) if existing.is_file() else None,
                      existing_qa_pages=pdf_pages, original_qa_sha256=file_sha256(existing) if existing.is_file() else None)
        records.append(record)
    assert len(records) == len(attempt['flights']) and sum(r['included'] for r in records) == len(cohort['flights'])
    assert all(r['grids_match'] for r in records), 'Preview detected mismatched source/product grids'
    for start in range(0, len(records), 15):
        page = records[start:start + 15]
        fig, axes = plt.subplots(5, 3, figsize=(13.5, 15))
        for ax in axes.ravel():
            ax.axis('off')
        for ax, record in zip(axes.ravel(), page):
            ax.imshow(plt.imread(args.output / record['thumbnail']))
            ax.set_title(f'{record["index"]:02d} {record["flight_id"]}\n'+('Included' if record['included'] else 'EXCLUDED: input/topo-only'),
                         fontsize=8, color='#14634e' if record['included'] else '#a23030')
        fig.suptitle(f'Drone flightline review {start + 1}-{start + len(page)} of {len(records)}\n'
                     'Native corrected thumbnails where available; excluded attempts explicitly marked', fontsize=13)
        fig.tight_layout(rect=(0, 0, 1, .95))
        fig.savefig(args.output / f'contact_sheet_{start // 15 + 1}.png', dpi=160)
        plt.close(fig)
    pd.DataFrame([{k: v for k, v in r.items() if k not in ['flags', 'source_rgb', 'source_display_limits_physical']} |
                  {f'{k}': v for k, v in r['flags'].items()} for r in records]).to_csv(args.output / 'flightline_qa_catalog.csv', index=False)
    (args.output / 'qa_results.json').write_text(json.dumps(dict(
        source_cohort=cohort['signature'], attempted_flights=len(records), included_flights=sum(r['included'] for r in records),
        excluded_flights=sum(not r['included'] for r in records),
        existing_qa_pdfs=sum(bool(r['existing_qa_pdf']) for r in records),
        included_scientific_statuses=pd.Series([r['scientific_qa_status'] for r in records if r['included']]).value_counts().to_dict(),
        records=records), indent=2)+'\n')
    cards = []
    for r in records:
        link = f'<a href="{html.escape(r["existing_qa_pdf"])}">Existing generated QA PDF</a>' if r['existing_qa_pdf'] else 'No existing QA PDF produced'
        cards.append(f'<section id="{r["flight_id"]}"><h2>{r["index"]:02d}. {html.escape(r["flight_id"])} - {"Included" if r["included"] else "EXCLUDED"}</h2>'
                     f'<p>{html.escape(str(r["error"] or r["scientific_qa_status"]))} | {link} | Grid match: {r["grids_match"]}</p>'
                     f'<a href="{r["image"]}"><img loading="lazy" src="{r["image"]}" alt="Source, native and OLI composite comparison"></a></section>')
    (args.output / 'flightline_gallery.html').write_text('<!doctype html><meta charset="utf-8"><title>Drone flightline QA</title>'
        '<style>body{font:16px system-ui;max-width:1500px;margin:32px auto;background:#f4f6f8;color:#182532}section{background:white;padding:22px;margin:24px 0}img{width:100%}a{color:#125c87}</style>'
        '<h1>Drone flightline QA: 38 included, 5 excluded</h1><p>All 43 attempted scenes. Yellow outlines show supplied half-diameter crowns. '
        'Shared physical-unit RGB stretches allow within-flight comparisons; gray denotes no data. '
        'These previews are visual checks, not independent radiometric validation. Original QA PDFs are byte-identical copies; '
        'their native spectral plots retain the known stored-unit-label limitation. No source products were modified.</p>'+''.join(cards))


if __name__ == '__main__':
    main()
