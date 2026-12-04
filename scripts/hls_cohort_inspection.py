"""Create deterministic full-cohort pixel images, ledger and review-report inputs."""

from html import escape
from itertools import product
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from pyproj import CRS, Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely import box

from spectralbridge.bulk.provenance import (
    canonical_json,
    write_json_atomic,
    write_text_atomic,
)
from spectralbridge.hls_references import _sha
from spectralbridge.hls_reference_screening import (
    photo_fraction,
    source_kernel,
    structural_fraction,
)

PALETTE = np.array([[220, 224, 228], [30, 145, 132], [186, 135, 88]], dtype="uint8")


def composition(classes, cell, grid=None, anchor=None):
    """Return disjoint target/tall, other/low and unknown whole-footprint fractions."""
    if grid is not None:
        tall, observed = structural_fraction(grid, cell, anchor)
        return tall, observed - tall, 1 - observed
    return tuple(
        photo_fraction(classes[key], cell) for key in ["target", "other", "uncertain"]
    )


def crop_review_image(image, easting, northing, anchor, review_id, date, mask=False):
    """A north-up 90 m view with the exact central 30 m footprint marked."""
    view_m, size = 90, 450
    pixels_per_m = image.width / 240
    x = (easting - anchor["easting"] + 120) * pixels_per_m
    y = (anchor["northing"] + 120 - northing) * pixels_per_m
    half = view_m * pixels_per_m / 2
    extent = (x - half, y - half, x + half, y + half)
    view = image.transform(
        (size, size),
        Image.Transform.EXTENT,
        extent,
        resample=Image.Resampling.NEAREST if mask else Image.Resampling.BILINEAR,
        fillcolor=(235, 237, 240),
    )
    draw = ImageDraw.Draw(view)
    draw.rectangle(
        (150, 150, 300, 300), outline="white" if mask else "#00ffff", width=3
    )
    draw.rectangle((0, 0, size, 25), fill="white")
    draw.rectangle((0, size - 25, size, size), fill="white")
    font = ImageFont.load_default(size=14)
    draw.text(
        (7, 5),
        f"{review_id} | " + ("interpretation / structure" if mask else f"NAIP {date}"),
        fill="#203b4d",
        font=font,
    )
    draw.text(
        (7, size - 20),
        "90 m view | outlined footprint: 30 x 30 m",
        fill="#203b4d",
        font=font,
    )
    return view


def _evidence_path(review, name):
    from rerun_hls_cohort import source_path

    choices = [source_path(p) for p in review["sources"] if Path(p).name == name]
    if len(choices) != 1:
        raise ValueError(f"Expected one frozen source for {name}")
    return choices[0]


def build_ledger(output, review, original, selected, geometries):
    """Every original cohort cell appears once with current computed evidence."""
    from rerun_hls_cohort import compare_cohort

    compare_cohort(original, selected)
    output = Path(output).resolve()
    images = output / "pixel_images"
    images.mkdir(exist_ok=True)
    contexts = {c["context_patch_id"]: c for c in review["contexts"]}
    selected = selected.set_index(["candidate_id", "aerial_year"])
    records = []
    for index, context in enumerate(review["contexts"], 1):
        key = context["context_patch_id"]
        meta = context["meta"]
        group = original.loc[original.context_patch_id.eq(key)].sort_values(
            ["northing", "easting"], ascending=[False, True]
        )
        photo_path = _evidence_path(review, key + ".npy")
        image_array = np.load(photo_path, allow_pickle=False)
        photo = Image.fromarray(np.moveaxis(image_array[:3], 0, -1).astype("uint8"))
        classes = geometries.get(key, {})
        grid = None
        grid_path = None
        if context["structural"]:
            project = group.structural_project.iloc[0]
            grid_path = _evidence_path(review, f"{key}-{project}.npy")
            grid = np.load(grid_path, allow_pickle=False)
            categories = np.where(
                ~np.isfinite(grid), 0, np.where(grid > 5, 1, 2)
            ).astype("uint8")
            mask = Image.fromarray(PALETTE[np.flipud(categories)])
        else:
            shapes = [
                (geometry, {"target": 1, "other": 2, "uncertain": 0}[name])
                for name, geometry in classes.items()
                if not geometry.is_empty
            ]
            categories = rasterize(
                shapes,
                out_shape=(600, 600),
                transform=from_origin(
                    meta["easting"] - 120, meta["northing"] + 120, 0.4, 0.4
                ),
                fill=0,
                dtype="uint8",
            )
            mask = Image.fromarray(PALETTE[categories])
        crs = CRS.from_epsg(meta["landsat_epsg"])
        to_geo = Transformer.from_crs(crs, 4326, always_xy=True)
        for number, archived in enumerate(group.to_dict("records"), 1):
            current = selected.loc[
                (archived["candidate_id"], archived["aerial_year"])
            ].to_dict()
            row = archived | current
            review_id = f"{context['id']}-C{number:02}"
            cell = box(
                row["easting"] - 15,
                row["northing"] - 15,
                row["easting"] + 15,
                row["northing"] + 15,
            )
            support = source_kernel(row["easting"], row["northing"], meta)
            target, other, unknown = composition(classes, cell, grid, meta)
            if (
                abs(target - row["nominal_target_fraction"]) > 1e-8
                or abs(target + other + unknown - 1) > 1e-8
            ):
                raise ValueError(
                    "Rerun composition does not reproduce the whole-footprint archive"
                )
            support_fraction = (
                structural_fraction(grid, support, meta)[0]
                if grid is not None
                else photo_fraction(classes["target"], support)
            )
            if abs(support_fraction - row["source_kernel_target_fraction"]) > 1e-8:
                raise ValueError("Rerun source support differs from archive")
            for distance in [3, 5]:
                values = []
                for dx, dy in product([-distance, 0, distance], repeat=2):
                    shifted = box(
                        row["easting"] + dx - 15,
                        row["northing"] + dy - 15,
                        row["easting"] + dx + 15,
                        row["northing"] + dy + 15,
                    )
                    values.append(
                        (composition(classes, shifted, grid, meta)[0], dx, dy)
                    )
                lowest, dx, dy = min(values)
                row.update(
                    {
                        f"shift{distance}_min_fraction": lowest,
                        f"shift{distance}_dx_m": dx,
                        f"shift{distance}_dy_m": dy,
                        f"test_shift{distance}m_95pct": "PASS"
                        if lowest >= 0.95 - 1e-12
                        else "BELOW_95_SENSITIVITY",
                    }
                )
            lon, lat = to_geo.transform(row["easting"], row["northing"])
            image_path = images / f"{review_id}.jpg"
            mask_path = images / f"{review_id}_mask.png"
            crop_review_image(
                photo,
                row["easting"],
                row["northing"],
                meta,
                review_id,
                meta["naip_datetime"][:10],
            ).save(image_path, quality=92, optimize=True)
            crop_review_image(
                mask,
                row["easting"],
                row["northing"],
                meta,
                review_id,
                meta["naip_datetime"][:10],
                mask=True,
            ).save(mask_path, optimize=True)
            row.update(
                review_id=review_id,
                context_id=context["id"],
                centre_longitude=lon,
                centre_latitude=lat,
                crs_epsg=f"EPSG:{crs.to_epsg()}",
                projection_name=crs.name,
                crs_wkt=crs.to_wkt(),
                west_m=cell.bounds[0],
                south_m=cell.bounds[1],
                east_m=cell.bounds[2],
                north_m=cell.bounds[3],
                pixel_width_m=cell.bounds[2] - cell.bounds[0],
                pixel_height_m=cell.bounds[3] - cell.bounds[1],
                pixel_area_m2=cell.area,
                source_support_area_m2=support.area,
                target_or_tall_fraction=target,
                other_or_low_fraction=other,
                unknown_fraction=unknown,
                composition_basis="older_lidar_height_proxy_not_PFT_fraction"
                if grid is not None
                else "provisional_aerial_cover_interpretation",
                mapped_target_fraction=target if grid is None else np.nan,
                mapped_other_fraction=other if grid is None else np.nan,
                mapped_unknown_fraction=unknown if grid is None else np.nan,
                structural_above5m_fraction=target if grid is not None else np.nan,
                structural_low_or_ground_fraction=other if grid is not None else np.nan,
                structural_unobserved_fraction=unknown if grid is not None else np.nan,
                original_ai_description=context["interpretation"],
                naip_native_gsd_m=meta.get("naip_gsd_m", np.nan),
                review_image_gsd_m=240 / photo.width,
                image_path=str(image_path.relative_to(output)),
                image_url=image_path.as_uri(),
                mask_image_path=str(mask_path.relative_to(output)),
                mask_image_url=mask_path.as_uri(),
                source_aerial_array=str(photo_path),
                source_aerial_sha256=_sha(photo_path),
                source_structural_array=str(grid_path) if grid_path else "",
                source_structural_sha256=_sha(grid_path) if grid_path else "",
                test_cover_95pct="PASS",
                test_composition_sum="PASS",
                test_archive_membership="PASS",
                test_archived_spectra="PASS",
                test_source_support_95pct="PASS"
                if row["strict_support_95pct"]
                else "BELOW_95_SENSITIVITY",
                test_core_qa="PASS" if row["core_qa_clear"] else "FAIL",
                test_context_qa="PASS" if row["context_150m_clear"] else "FAIL",
                test_date_match="PASS"
                if row["acquisition_date"][:4] == row["aerial_date"][:4]
                and row["aerial_gap_days"] <= 45
                else "FAIL",
                test_season_window="PASS"
                if row["season_offset_days"] <= 21
                else "FAIL",
                test_aerosol="PASS" if row["aerosol_level"] < 3 else "FAIL",
                test_seven_bands="PASS" if row["all_bands_finite"] else "FAIL",
                test_grid_alignment="PASS" if row["grid_match"] else "FAIL",
                test_ppi_assessable="PASS"
                if row["ppi_status"] == "assessed"
                else "NOT_ASSESSABLE",
                ppi_cutoff_status="diagnostic_only_no_acceptance_cutoff",
                ppi_extreme_status="UNASSESSABLE"
                if row["ppi_status"] != "assessed"
                else "EXTREME_IN_CONTEXT"
                if row["ppi_extreme_count"] > 0
                else "NOT_EXTREME_IN_CONTEXT",
                human_validation_status="ACCEPTED"
                if row["human_review_accepted"]
                else "PENDING",
            )
            for bit, name in enumerate(
                ["cirrus", "cloud", "adjacency", "shadow", "snow_ice", "water"]
            ):
                row["fmask_" + name] = bool(int(row["fmask"]) & (1 << bit))
            intervals = (context.get("structural_metadata") or {}).get(
                "source_intervals", []
            )
            row["lidar_interval_start"] = ";".join(
                sorted(
                    set(
                        i.get("start_datetime") or i.get("datetime") or "unknown"
                        for i in intervals
                    )
                )
            )
            row["lidar_interval_end"] = ";".join(
                sorted(
                    set(
                        i.get("end_datetime") or i.get("datetime") or "unknown"
                        for i in intervals
                    )
                )
            )
            row["lidar_temporal_warning"] = (
                "Older lidar; current evergreen identity and temporal stability unverified"
                if grid is not None
                else ""
            )
            records.append(row)
        print(
            f"Inspection images/composition {index}/{len(contexts)}: {context['id']} {len(group)} cells",
            flush=True,
        )
    ledger = pd.DataFrame(records)
    if ledger.duplicated(["candidate_id", "aerial_year"]).any() or len(ledger) != len(
        original
    ):
        raise ValueError("Full ledger must contain every original cell exactly once")
    preferred = [
        "review_id",
        "candidate_id",
        "researcher_category",
        "region",
        "context_patch_id",
        "centre_longitude",
        "centre_latitude",
        "easting",
        "northing",
        "crs_epsg",
        "projection_name",
        "pixel_width_m",
        "pixel_height_m",
        "pixel_area_m2",
        "composition_basis",
        "target_or_tall_fraction",
        "other_or_low_fraction",
        "unknown_fraction",
        "source_kernel_target_fraction",
        "ppi_extreme_count",
        "ppi_extreme_fraction",
        "ppi_population_size",
        "ppi_status",
        "human_validation_status",
        "image_url",
        "mask_image_url",
    ]
    ledger = ledger[
        preferred + [column for column in ledger if column not in preferred]
    ]
    write_text_atomic(output / "pixel_ledger.csv", ledger.to_csv(index=False))
    return ledger


def write_html(ledger, output, summary):
    """A portable browsable table; CSV and full images remain linked siblings."""
    columns = [
        "review_id",
        "researcher_category",
        "region",
        "centre_latitude",
        "centre_longitude",
        "crs_epsg",
        "pixel_area_m2",
        "composition_basis",
        "aerial_date",
        "acquisition_date",
        "test_core_qa",
        "test_context_qa",
        "test_seven_bands",
        "target_or_tall_fraction",
        "other_or_low_fraction",
        "unknown_fraction",
        "source_kernel_target_fraction",
        "shift3_min_fraction",
        "shift5_min_fraction",
        "ppi_extreme_count",
        "ppi_extreme_fraction",
        "ppi_population_size",
        "human_validation_status",
    ]
    headers = [
        "Pixel",
        "Proposed category",
        "Region",
        "Latitude",
        "Longitude",
        "CRS",
        "Area (m2)",
        "Evidence basis",
        "NAIP date",
        "HLS date",
        "Core QA",
        "Context QA",
        "Seven bands",
        "Target / tall",
        "Other / low",
        "Unknown",
        "120 m support",
        "3 m minimum",
        "5 m minimum",
        "PPI hits",
        "PPI fraction",
        "PPI population",
        "Human review",
    ]
    metric_columns = [
        "local_gaussian_rmsd",
        "local_gaussian_loo_rmsd",
        "local_loo_sam_deg",
        "local_relative_brightness_diff",
        "local_neighbor_count",
        "local_status",
        "patch_loo_sam_deg",
        "patch_avg_cosine",
        "patch_peer_count",
    ]
    if "local_gaussian_rmsd" in ledger:
        position = columns.index("ppi_extreme_count")
        columns[position:position] = metric_columns
        headers[position:position] = [
            "Gaussian RMSD",
            "Gaussian LOO RMSD",
            "Local LOO SAM (deg)",
            "Brightness difference",
            "Valid neighbors / 24",
            "Local support",
            "Patch LOO SAM (deg)",
            "Patch AvgPI cosine",
            "Patch peers",
        ]
    rows = []
    for record in ledger.to_dict("records"):
        values = []
        for column in columns:
            value = record[column]
            if column == "composition_basis":
                value = (
                    "Old lidar proxy"
                    if str(value).startswith("older")
                    else "Photo interpretation"
                )
            if isinstance(value, float):
                value = (
                    ""
                    if not np.isfinite(value)
                    else f"{value:+.2%}"
                    if column == "local_relative_brightness_diff"
                    else f"{value:.6f}"
                )
            values.append(f"<td>{escape(str(value))}</td>")
        image = escape(record["image_path"], quote=True)
        mask = escape(record["mask_image_path"], quote=True)
        description = escape(record["original_ai_description"], quote=True)
        attrs = f'data-search="{escape(" ".join(str(record[k]) for k in ["review_id", "researcher_category", "region", "candidate_id"]), quote=True).lower()}"'
        stats = escape(canonical_json(record), quote=True)
        button = f'<td><button onclick="inspect(this)" data-image="{image}" data-mask="{mask}" data-title="{escape(record["review_id"], quote=True)}" data-description="{description}" data-stats="{stats}">Inspect</button></td>'
        rows.append(f"<tr {attrs}>" + button + "".join(values) + "</tr>")
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SpectralBridge full pixel ledger</title><link rel="icon" href="data:,">
<style>body{font:14px system-ui;margin:28px;color:#19384a;background:#f5f8fa}h1{font-size:26px}p{max-width:1100px;line-height:1.5}a{color:#006b7c}input{padding:12px;width:400px;max-width:80%;margin:12px 0}table{border-collapse:collapse;background:white;font-size:12px}td,th{padding:9px;border-bottom:1px solid #dce5e9;white-space:nowrap;text-align:left}th{position:sticky;top:0;background:#19384a;color:white}button{padding:7px;cursor:pointer}dialog{max-height:85vh;overflow:auto;max-width:1040px;width:90%;border:1px solid #aac;border-radius:8px}dialog img{width:46%;max-width:450px}dialog p{white-space:normal}.wrap{overflow:auto;max-height:75vh}.metric{padding:10px;background:#e5eff1;display:inline-block;margin-right:12px}.legend{font-size:13px}td:first-child{position:sticky;left:0;background:white;z-index:2}th:first-child{left:0;z-index:3}#stats{display:grid;grid-template-columns:220px 1fr;gap:5px;font-size:12px}#stats dt{font-weight:bold}#stats dd{margin:0;overflow-wrap:anywhere}</style>
<h1>Full HLS cohort: pixel ledger and PPI</h1><p>Frozen original selections; deterministic rerun on original HLS granules. AI-assisted descriptions remain proposals. Human review is pending. PPI is contextual spectral extremeness, not a biological purity percentage. All footprints are 30 x 30 m (900 m2); the CSV includes exact bounds, projection WKT, seven-band spectra, source identities and every recorded test.</p>
<p><a href="pixel_ledger.csv" download>Download complete CSV</a> | <a href="human_review_decisions.csv" download>Human review template</a> | <a href="review_inputs.json">Report summary / provenance</a></p>
<div class="metric">CELLS</div><div class="metric">PATCHES</div><div class="metric">PPI</div>
<p class="legend">Composition: aerial references show provisional mapped target / other / unknown. Evergreen structural references show above-5 m / observed low / unobserved lidar fractions. These are different evidence types. The separate 120 m and shift screens are sensitivities. Mask colors: teal target/tall, tan other/low, gray unknown. Cyan/white box: exact 30 m footprint; image field: 90 m, north up. Pale border areas are outside the supplied aerial context.</p>
<label>SORT_CONTROL</label><br><input id="search" placeholder="Filter by pixel, category, region or ID" oninput="filter()"><span id="count"></span><div class="wrap"><table><thead><tr><th>Images / stats</th>HEADERS</tr></thead><tbody>ROWS</tbody></table></div>
<dialog id="viewer"><button onclick="document.getElementById('viewer').close()">Close</button><h2 id="title"></h2><img id="photo" alt="Dated NAIP image with footprint"><img id="mask" alt="Frozen cover or lidar structural mask"><p id="description"></p><details><summary>All recorded statistics and provenance</summary><dl id="stats"></dl></details></dialog>
<script>const rows=[...document.querySelectorAll('tbody tr')];function filter(){const term=document.getElementById('search').value.toLowerCase();let n=0;rows.forEach(r=>{r.hidden=!r.dataset.search.includes(term);if(!r.hidden)n++});document.getElementById('count').textContent=n+' pixels shown'}function sortRows(){const key=document.getElementById('sort')?.value||'';const order=rows.map((r,index)=>({r,index,stats:JSON.parse(r.querySelector('button').dataset.stats)}));const field=key==='brightness_abs'?'local_relative_brightness_diff':key;order.sort((a,b)=>{if(!key)return a.index-b.index;let x=a.stats[field],y=b.stats[field];if(x===null||x===undefined)return y===null||y===undefined?a.index-b.index:1;if(y===null||y===undefined)return -1;if(key==='brightness_abs'){x=Math.abs(x);y=Math.abs(y)}return (key==='patch_avg_cosine'||key==='ppi_extreme_count'?y-x:x-y)||a.index-b.index});const fragment=document.createDocumentFragment();order.forEach(v=>fragment.append(v.r));document.querySelector('tbody').append(fragment)}function inspect(button){document.getElementById('photo').src=button.dataset.image;document.getElementById('mask').src=button.dataset.mask;document.getElementById('title').textContent=button.dataset.title;document.getElementById('description').textContent=button.dataset.description;const stats=document.getElementById('stats');stats.replaceChildren();Object.entries(JSON.parse(button.dataset.stats)).forEach(([key,value])=>{const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=key;dd.textContent=value===null?'Not applicable / not recorded':String(value);stats.append(dt,dd)});document.getElementById('viewer').showModal()}filter()</script></html>"""
    sort_control = ""
    if "local_gaussian_rmsd" in ledger:
        sort_control = '<span>Order for inspection: </span><select id="sort" onchange="sortRows()"><option value="">Original patch order</option><option value="local_gaussian_rmsd">Gaussian RMSD: low to high</option><option value="local_loo_sam_deg">Local angle: low to high</option><option value="patch_loo_sam_deg">Patch angle: low to high</option><option value="patch_avg_cosine">Patch AvgPI: high to low</option><option value="brightness_abs">Brightness difference: small to large</option><option value="ppi_extreme_count">PPI hits: high to low</option></select><p>Local residuals and angles describe spectral agreement. Lower residual/angle or higher AvgPI means more agreement, not more biological purity. Brightness differences are signed relative vector magnitudes. Partial neighborhoods and missing patch peers are explicit; no metric changes the cohort.</p>'
    page = page.replace("SORT_CONTROL", sort_control)
    page = (
        page.replace("CELLS", f"{len(ledger):,} pixels")
        .replace("PATCHES", f"{ledger.context_patch_id.nunique()} patches")
        .replace(
            ">PPI<", f">{summary['ppi_nonzero_candidates']} candidates with PPI hits<"
        )
    )
    page = page.replace(
        "HEADERS", "".join(f"<th>{escape(x)}</th>" for x in headers)
    ).replace("ROWS", "".join(rows))
    write_text_atomic(Path(output) / "pixel_ledger.html", page)


def build_inspection(
    output,
    review,
    original,
    selected,
    geometries,
    run_result,
    report_python=None,
    prepared_ledger=None,
    consistency_policy=None,
    pdf_path=None,
):
    output = Path(output).resolve()
    if prepared_ledger is None:
        ledger = build_ledger(output, review, original, selected, geometries)
    else:
        from rerun_hls_cohort import compare_cohort

        compare_cohort(original, prepared_ledger)
        ledger = prepared_ledger.copy()
        write_text_atomic(output / "pixel_ledger.csv", ledger.to_csv(index=False))
    from spectralbridge.hls_reference_review import export_template

    review_path = output / "human_review_decisions.csv"
    if not review_path.exists():
        export_template(output / "screening", review_path)
        template = pd.read_csv(review_path, keep_default_na=False)
        template = template.merge(
            ledger[
                [
                    "candidate_id",
                    "aerial_year",
                    "reference_id",
                    "review_id",
                    "image_path",
                    "image_url",
                ]
            ],
            on=["candidate_id", "aerial_year", "reference_id"],
            validate="one_to_one",
        )
        write_text_atomic(review_path, template.to_csv(index=False))
    class_summary = (
        ledger.groupby("researcher_category", sort=False)
        .agg(
            cells=("candidate_id", "size"),
            patches=("context_patch_id", "nunique"),
            source_support_pass=("strict_support_95pct", "sum"),
            ppi_nonzero=("ppi_extreme_count", lambda s: int((s > 0).sum())),
            ppi_median_fraction=("ppi_extreme_fraction", "median"),
        )
        .reset_index()
    )
    summary = dict(
        date="2026-12-03",
        cohort_cells=len(ledger),
        patches=ledger.context_patch_id.nunique(),
        granules=ledger.hls_item_id.nunique(),
        strict_support_cells=int(ledger.strict_support_95pct.sum()),
        shift3_pass_cells=int(ledger.shift3_min_fraction.ge(0.95 - 1e-12).sum()),
        shift5_pass_cells=int(ledger.shift5_min_fraction.ge(0.95 - 1e-12).sum()),
        ppi_assessed_candidates=int(ledger.ppi_status.eq("assessed").sum()),
        ppi_nonzero_candidates=int(ledger.ppi_extreme_count.gt(0).sum()),
        human_accepted_cells=int(ledger.human_review_accepted.sum()),
        class_summary=class_summary.to_dict("records"),
        ppi_policy=run_result["ppi_policy"],
        ppi_population_summary=pd.read_csv(
            output / "screening/ppi_population_summary.csv"
        ).to_dict("records"),
        scope=f"Original {len(ledger):,}-cell cohort, frozen retained contexts and {ledger.hls_item_id.nunique()} original selected granules. Original complete candidate-date audits retained separately; no fresh discovery/interpretation or new human approvals.",
        contexts=review["contexts"],
        ledger_sha256=_sha(output / "pixel_ledger.csv"),
        code_sha256=_sha(Path(__file__)),
    )
    if consistency_policy is not None:
        summary["consistency_policy"] = consistency_policy
        metrics = {
            "local_gaussian_rmsd": ("Gaussian RMSD", "lower", "reflectance"),
            "local_gaussian_loo_rmsd": ("Gaussian LOO RMSD", "lower", "reflectance"),
            "local_loo_sam_deg": ("Local LOO spectral angle", "lower", "degrees"),
            "local_relative_brightness_diff": (
                "Relative brightness difference",
                "signed",
                "ratio",
            ),
            "patch_loo_sam_deg": ("Patch LOO spectral angle", "lower", "degrees"),
            "patch_avg_cosine": ("Patch AvgPI cosine", "higher", "unitless"),
        }
        summary["consistency_summary"] = []
        for field, (label, direction, units) in metrics.items():
            values = ledger[field].dropna()
            quantiles = values.quantile([0.25, 0.5, 0.75])
            summary["consistency_summary"].append(
                dict(
                    field=field,
                    label=label,
                    direction=direction,
                    units=units,
                    assessed=int(len(values)),
                    missing=int(ledger[field].isna().sum()),
                    q25=float(quantiles.iloc[0]),
                    median=float(quantiles.iloc[1]),
                    q75=float(quantiles.iloc[2]),
                )
            )
        summary["local_support_counts"] = ledger.local_status.value_counts().to_dict()
        summary["patch_status_counts"] = ledger.patch_status.value_counts().to_dict()
        summary["stats_fields"] = len(ledger.columns)
    write_json_atomic(output / "review_inputs.json", summary)
    write_html(ledger, output, summary)
    python = str(report_python) if report_python else sys.executable
    script = Path(__file__).with_name("build_hls_cohort_report.py")
    command = [python, str(script), "--input", str(output)]
    if pdf_path is not None:
        command += ["--pdf", str(pdf_path)]
    subprocess.run(command, check=True)
    files = [
        output / "pixel_ledger.csv",
        output / "pixel_ledger.html",
        output / "review_inputs.json",
        output / "screening/run.json",
        output / "cohort_comparison.json",
        output / "report_manifest.json",
    ]
    if consistency_policy is not None:
        files += [
            output / "consistency/run.json",
            output / "consistency/pixel_consistency.csv",
        ]
    write_json_atomic(
        output / "delivery_manifest.json",
        dict(
            outputs={str(p): _sha(p) for p in files},
            images={
                str(p.relative_to(output)): _sha(p)
                for p in sorted((output / "pixel_images").glob("*"))
            },
            source_run_identity=run_result["identity"],
            agentic_selection_during_rerun=False,
            human_decisions_created=False,
        ),
    )
