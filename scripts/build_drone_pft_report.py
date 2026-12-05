"""Polygon-balanced drone PFT summaries and existing flight-blocked curve tests."""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from spectralbridge.drone_campaign_inputs import file_sha256
from spectralbridge.plant_spectral_atlas import run_plant_spectral_atlas
from spectralbridge.researcher_pft_statistics import category_metadata
from spectralbridge.radiometry import require_physical_table
from spectralbridge.pft_method_audit import AuditConfig, method_statistics
from spectralbridge.plant_pft_statistics import holm

CATEGORIES = ['Deciduous', 'Evergreen', 'Herbaceous', 'Woody shrub', 'Non-vegetated & dead']
COLORS = ['#b87924', '#14715a', '#78a329', '#8160a0', '#6b7280']


def prepare_observations(source, output, stage):
    """Reuse the atlas reducer without interpolation or pixel replication."""
    require_physical_table(source)
    category_metadata(source)
    run_plant_spectral_atlas(source, output, species_field='cover_category',
                            spectral_stage=stage, grid_step_nm=None, make_figures=False,
                            min_plants_per_species=1)
    frame = pd.read_parquet(Path(output) / 'plant_flight_spectra.parquet')
    if not frame.cover_category.isin(CATEGORIES).all():
        raise ValueError('Unexpected researcher category; do not infer or rename labels')
    if frame.duplicated(['GlobalID', 'flight_id']).any():
        raise ValueError('Duplicated polygon-flight observations')
    if frame.groupby('GlobalID').flight_id.nunique().gt(1).any():
        raise ValueError('Repeated polygons require identity-coupled inference; do not treat flights as replicates')
    year = frame.flight_id.str.extract(r'(20\d{2})\d{4}$')[0]
    if year.isna().any():
        raise ValueError('Missing nominal imagery year')
    frame['year'] = year.astype(int)
    columns = [c for c in frame if c.startswith(stage + '_wl')]
    if len(columns) < 2:
        raise ValueError('Insufficient common discrete spectral support')
    return frame, columns


def pair_tests(frame, columns, *, permutations=9999, seed=20261204, minimum=10):
    """Conditional whole-polygon tests, within flight, separately by year."""
    wavelengths = np.array([float(c.split('_wl')[1][:-2]) for c in columns])
    records, effects = [], []
    config = AuditConfig(permutations=permutations, seed=seed)
    for year, annual in frame.groupby('year', sort=True):
        for pair_index, (a, b) in enumerate(combinations(CATEGORIES, 2)):
            pair = annual[annual.cover_category.isin([a, b])].sort_values('GlobalID').reset_index(drop=True)
            mixed = pair.groupby('flight_id').cover_category.nunique()
            pair = pair[pair.flight_id.isin(mixed[mixed == 2].index)].reset_index(drop=True)
            n_a, n_b = int(pair.cover_category.eq(a).sum()), int(pair.cover_category.eq(b).sum())
            record = dict(year=int(year), a=a, b=b, n_a=n_a, n_b=n_b,
                          mixed_flights=pair.flight_id.nunique(), status='insufficient_support')
            if min(n_a, n_b) < minimum:
                records.append(record)
                continue
            print(f'[PFT] {len(columns)} bands {year}: {a} / {b}; {n_a}/{n_b}; {config.permutations} permutations', flush=True)
            with threadpool_limits(limits=1):
                result = method_statistics(pair[columns].to_numpy(float), pair.cover_category.eq(a).to_numpy(int),
                                           pd.factorize(pair.flight_id)[0], wavelengths, config=config,
                                           seed=seed + int(year) * 100 + pair_index,
                                           integration_weights=np.ones(len(columns)))
            record.update(status='tested', bands=len(result['columns']), **{'p_' + k: float(v) for k, v in result['p'].items()})
            record['standardized_rms_contrast'] = float(np.sqrt(np.mean((result['curves'][0] / result['scale'])**2)))
            for index, col in enumerate(result['columns']):
                effects.append(dict(year=int(year), a=a, b=b, wavelength_nm=float(wavelengths[col]),
                                    adjusted_mean_difference=float(result['curves'][0, index]),
                                    standardized_difference=float(result['curves'][0, index] / result['scale'][index])))
            records.append(record)
    table = pd.DataFrame(records)
    tested = table.status.eq('tested')
    for method in ['npc', 'max', 'integrated', 'energy', 'fpca']:
        if 'p_' + method not in table:
            table['p_' + method] = np.nan
        table['p_' + method + '_holm'] = np.nan
        if tested.any():
            table.loc[tested, 'p_' + method + '_holm'] = holm(table.loc[tested, 'p_' + method])
    return table, pd.DataFrame(effects)


def figures(frame, columns, comparisons, output, name):
    waves = np.array([float(c.split('_wl')[1][:-2]) for c in columns])
    rows = []
    for (year, label), group in frame.groupby(['year', 'cover_category']):
        for i, col in enumerate(columns):
            values = group[col].to_numpy(float)
            rows.append(dict(year=int(year), cover_category=label, wavelength_nm=float(waves[i]),
                             polygons=len(group), flights=group.flight_id.nunique(),
                             mean=float(np.nanmean(values)), median=float(np.nanmedian(values)),
                             q25=float(np.nanquantile(values, .25)), q75=float(np.nanquantile(values, .75)),
                             minimum=float(np.nanmin(values)), maximum=float(np.nanmax(values))))
    summary = pd.DataFrame(rows)
    summary.to_csv(output / f'{name}_pft_band_summary.csv', index=False)
    years = sorted(frame.year.unique())
    for full in [False, True]:
        fig, axes = plt.subplots(1, len(years), figsize=(13, 4.7), squeeze=False)
        for ax, year in zip(axes[0], years):
            for label, color in zip(CATEGORIES, COLORS):
                group = summary[(summary.year == year) & (summary.cover_category == label)].sort_values('wavelength_nm')
                ax.plot(group.wavelength_nm, group['median'], 'o--', color=color, lw=1.3, ms=4,
                        label=f'{label} (n={int(group.polygons.iloc[0])})')
                ax.fill_between(group.wavelength_nm, group.q25, group.q75, color=color, alpha=.12)
            if full:
                values = frame.loc[frame.year == year, columns].to_numpy(float)
                ax.set_ylim(float(np.nanmin(values)), float(np.nanmax(values)) * 1.03)
            ax.set(title=f'{year}: polygon medians and between-polygon IQR', xlabel='Band center (nm)', ylabel='Physical reflectance (fraction)')
            ax.grid(alpha=.2)
            ax.legend(fontsize=8.5)
        fig.suptitle(f'{name.upper()} drone spectra by recorded researcher category\nEqual polygon weight; discrete channels; lines are visual guides; local y scales', fontsize=12)
        fig.tight_layout()
        fig.savefig(output / f'{name}_pft_spectra{"_full_range" if full else ""}.png', dpi=180)
        plt.close(fig)
    fig, axes = plt.subplots(1, len(years), figsize=(12, 5), squeeze=False)
    for ax, year in zip(axes[0], years):
        matrix = np.full((5, 5), np.nan)
        for row in comparisons[comparisons.year.eq(year) & comparisons.status.eq('tested')].itertuples():
            i, j = CATEGORIES.index(row.a), CATEGORIES.index(row.b)
            matrix[i, j] = matrix[j, i] = -np.log10(max(row.p_npc_holm, 1e-12))
        shown = ax.imshow(np.ma.masked_invalid(matrix), vmin=0, vmax=4, cmap='Blues')
        for i in range(5):
            for j in range(5):
                if np.isfinite(matrix[i, j]):
                    p = 10**(-matrix[i, j])
                    ax.text(j, i, f'{p:.3g}', ha='center', va='center', fontsize=8, color='white' if matrix[i, j] > 2 else '#111827')
        labels = ['Deciduous', 'Evergreen', 'Herbaceous', 'Woody shrub', 'Nonveg. & dead']
        ax.set(xticks=range(5), yticks=range(5), xticklabels=labels, yticklabels=labels, title=str(year))
        ax.tick_params(axis='x', rotation=45)
    colorbar_axis = fig.add_axes([.9, .3, .015, .44])
    fig.colorbar(shown, cax=colorbar_axis, label='-log10 adjusted p')
    fig.suptitle(f'{name.upper()}: between-category whole-spectrum NPC\nWithin-flight permutations; Holm over eligible year/pair contrasts; cells show adjusted p', fontsize=12)
    fig.subplots_adjust(left=.13, right=.83, bottom=.26, top=.81, wspace=.5)
    fig.savefig(output / f'{name}_pft_comparisons.png', dpi=180)
    plt.close(fig)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cohort', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--permutations', type=int, default=9999)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = json.loads(args.cohort.read_text())
    results = {}
    for role, stage in [('native', 'raw'), ('oli', 'micasense')]:
        source = Path(report['spectral_libraries'][role])
        digest = file_sha256(source)
        frame, columns = prepare_observations(source, args.output / f'{role}_compact', stage)
        frame.to_parquet(args.output / f'{role}_polygon_spectra.parquet', index=False)
        tests, effects = pair_tests(frame, columns, permutations=args.permutations)
        tests.to_csv(args.output / f'{role}_between_pft_tests.csv', index=False)
        effects.to_csv(args.output / f'{role}_between_pft_effects.csv', index=False)
        figures(frame, columns, tests, args.output, role)
        support = frame.groupby(['year', 'cover_category']).agg(polygons=('GlobalID', 'nunique'),
                      flights=('flight_id', 'nunique'), pixels=('pixel_count', 'sum'))
        support.to_csv(args.output / f'{role}_support.csv')
        ranges = []
        for (year, label), group in frame.groupby(['year', 'cover_category']):
            values = group[columns].to_numpy(float)
            ranges.append(dict(year=int(year), cover_category=label, polygons=len(group),
                               polygons_any_below_zero=int(np.any(values < 0, axis=1).sum()),
                               polygons_any_above_one=int(np.any(values > 1, axis=1).sum()),
                               minimum=float(np.nanmin(values)), maximum=float(np.nanmax(values)),
                               median_pixels_per_polygon=float(group.pixel_count.median()),
                               one_pixel_polygons=int(group.pixel_count.eq(1).sum())))
        pd.DataFrame(ranges).to_csv(args.output / f'{role}_range_audit.csv', index=False)
        assert file_sha256(source) == digest, 'Immutable source library changed'
        results[role] = dict(source=str(source), source_sha256=digest, pixel_rows=int(frame.pixel_count.sum()),
                             polygons=frame.GlobalID.nunique(), flights=frame.flight_id.nunique(), bands=len(columns),
                             tested_pairs=int(tests.status.eq('tested').sum()),
                             npc_holm_significant=int((tests.p_npc_holm < .05).sum()),
                             support=json.loads(support.reset_index().to_json(orient='records')))
    (args.output / 'pft_results.json').write_text(json.dumps(dict(
        source_cohort=report['signature'], results=results, permutations=args.permutations, seed=20261204,
        report_code_sha256=file_sha256(Path(__file__)),
        method_code_sha256=file_sha256(Path(method_statistics.__code__.co_filename)),
        primary='native; year-specific contrasts, flight-blocked whole-polygon label NPC; Holm across eligible contrasts',
        secondary='OLI translation sensitivity in its own family; not independent observations',
        labels='cover_category verbatim; Non-vegetated & dead is a cover comparator, not a biological PFT',
        limitations='Conditional observational contrasts; polygon spatial dependence and species/region/composition confounding remain. PFT differences do not measure classification accuracy or universal functional mechanisms.'), indent=2)+'\n')


if __name__ == '__main__':
    main()
