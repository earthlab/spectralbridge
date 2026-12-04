"""Build an offline notebook path map from authenticated gocmd listing snapshots.

Listings establish names/sizes/locations only, not pixel geometry, calibration,
camera identity or vertical-datum approval. No network or source raster reads.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re


def listing_files(path):
    """Read named direct data objects from the established GoCommands JSON format."""
    return {row['Name']: row for section in json.loads(Path(path).read_text())
            for row in section.get('data', [])
            if 'Name' in row and row.get('Type') == 'data-object'}


def filename_date(name):
    """Extract the last valid filename date without using it as acquisition time."""
    matches = []
    for match in re.finditer(r'(?=(?<!\d)(\d{1,2})[-_](\d{1,2})[-_](\d{2}|\d{4})(?!\d))', name):
        month, day, year = map(int, match.groups())
        if year < 100:
            year += 2000
        try:
            matches.append(date(year, month, day).isoformat())
        except ValueError:
            continue
    return matches[-1] if matches else None


def build_catalog(listings, verification_date):
    """Pair exact package names across original/derivative roots; never fuzzy-match."""
    listings = Path(listings)
    index = json.loads((listings / 'package_index.json').read_text())
    indexed = {(row['root'], row['package']): row for row in index if row['returncode'] == 0}
    packages, summary = [], {}
    failures = [row for row in index if row['returncode'] != 0]
    for source in sorted(index, key=lambda row: (row['root'], row['package'])):
        match = re.fullmatch(r'summer-(20\d{2})-10cm-10k', source['root'])
        if match is None or source['returncode'] != 0:
            continue
        year = int(match[1])
        original = indexed.get((f'summer-{year}', source['package']))
        raster_objects = listing_files(listings / source['listing_file'])
        original_objects = listing_files(listings / original['listing_file']) if original else {}
        h5 = [name for name in raster_objects if name.lower().endswith('.h5') and not name.lower().endswith('__working.h5')]
        cameras = [name for name in original_objects if name.lower().endswith('-camera-locations.csv')]
        roles = {'source_h5': h5[0] if len(h5) == 1 else None,
                 'orthomosaic': 'aligned_orthomosaic.tif', 'slope': 'aligned_slope.tif',
                 'aspect': 'aligned_aspect.tif', 'dem_candidate': 'aligned_dem.tif'}
        paths, sizes, missing = {}, {}, []
        for role, name in roles.items():
            entry = raster_objects.get(name) if name else None
            if entry is None or int(entry.get('Size') or 0) <= 0:
                missing.append(role)
            else:
                paths[role] = source['path'] + '/' + name
                sizes[role] = int(entry['Size'])
        camera = cameras[0] if len(cameras) == 1 else None
        camera_bytes = int(original_objects[camera]['Size'] or 0) if camera else 0
        warnings = []
        if original is None or camera is None or camera_bytes <= 0:
            warnings.append('Expected exactly one nonempty camera CSV in the original package')
        package_date = filename_date(source['package'])
        camera_date = filename_date(camera) if camera else None
        if package_date and camera_date and package_date != camera_date:
            warnings.append('Camera filename date differs from package date; verify association/timing before use')
        packages.append(dict(
            year=year, package_name=source['package'], raster_package=source['path'],
            camera_collection=original['path'] if original else None,
            camera_filename=camera, camera_path=original['path'] + '/' + camera if original and camera else None,
            camera_bytes=camera_bytes, raster_files=paths, raster_bytes=sizes,
            missing_raster_roles=missing, package_filename_date=package_date,
            camera_filename_date=camera_date, warnings=warnings,
            surface_geometry_verified=False,
            raster_listing=source['listing_file'], camera_listing=original['listing_file'] if original else None))
    for year in sorted({row['year'] for row in packages}):
        subset = [row for row in packages if row['year'] == year]
        counts = Counter(role for row in subset for role in row['raster_files'])
        summary[str(year)] = dict(packages=len(subset), cameras=sum(row['camera_bytes'] > 0 for row in subset),
                                  complete_raster_packages=sum(not row['missing_raster_roles'] for row in subset),
                                  raster_roles=dict(counts), filename_date_warnings=sum(bool(row['warnings']) for row in subset))
    return dict(schema_version=1, verification_date=verification_date,
                verification='Authenticated read-only gocmd ls --output_json; filenames/sizes only',
                imagery_downloaded=False, remote_writes=False,
                summary=summary, packages=packages, listing_failures=failures,
                limitations=['No raster pixels, grids, units, source checksums or camera contents validated',
                             'DEM is a located candidate, not an approved physical-height surface',
                             'Filename dates are not acquisition timestamps or identity validation'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('listings', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--verification-date', required=True)
    args = parser.parse_args()
    result = build_catalog(args.listings, args.verification_date)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result['summary'], indent=2))
