"""Figure 4 descriptive pixel pooling; no polygon-level spectral aggregation."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from figure4_without_drone_brightness import COEFFICIENTS, reverse_gains
from landsat_pft_panel import BANDS, CATEGORIES, LABEL, ROOT, summarize_spectra
from page_width_pft_figure import draw_page_width

OUTPUT = ROOT / "output/pdf/figure4_pixel_pooled_20261210"
AOP = ROOT / "Aug_2026_all_polygons_merged_pixel_extraction.parquet"
HLS = ROOT / "publication/figure_4_plant_functional_types/data/spectral_observations_by_footprint.csv"
DRONE_RECORD = ROOT / "output/drone_library_qa_20261204/pft/pft_results.json"
DRONE_CACHE = ROOT / "output/source_cache/drone_successful38_20261204/drone_oli_polygon_spectral_library.parquet"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pixel_summary(frame):
    """One row is one pixel observation, regardless of polygon membership."""
    if not frame[LABEL].isin(CATEGORIES).all():
        raise ValueError("Require the five recorded researcher categories")
    bands = [b for b in BANDS if b in frame]
    valid = np.isfinite(frame[bands]).all(axis=1) & frame[BANDS[:5]].sum(axis=1).gt(0)
    item = summarize_spectra({"pixels": frame}, CATEGORIES)["pixels"]
    support = (frame.assign(eligible=valid).groupby(LABEL)
               .agg(input_pixels=("eligible", "size"), plotted_pixels=("eligible", "sum")))
    np.testing.assert_array_equal(item.count, support.plotted_pixels.reindex(CATEGORIES))
    return item, support.reset_index()


def drone_pixels(path, record):
    """Read only the hash-bound labeled pixel source of the established cohort."""
    path = Path(path)
    if digest(path) != record["source_sha256"]:
        raise ValueError("Drone source differs from the established cohort; explicit cohort review required")
    schema = pq.read_schema(path).names
    if not {LABEL, "GlobalID", "flight_id", "row", "col"}.issubset(schema):
        raise ValueError("Require labeled polygon pixel rows, not polygon medians or unlabeled rasters")
    selected = []
    for wave in [443, 482, 561, 655, 865]:
        matches = []
        for name in schema:
            match = re.fullmatch(r"micasense_(?:b\d+_)?wl(\d+(?:\.\d+)?)nm", name)
            if match and float(match[1]) == wave:
                matches.append(name)
        if len(matches) != 1:
            raise ValueError(f"Require one explicit translated wavelength column at {wave} nm")
        selected.append(matches[0])
    frame = pd.read_parquet(path, columns=[LABEL, "GlobalID", "flight_id", "row", "col", *selected])
    if len(frame) != record["pixel_rows"] or frame.GlobalID.nunique() != record["polygons"]:
        raise ValueError("Drone source support differs from the established cohort")
    if frame.duplicated(["flight_id", "row", "col"]).any():
        raise ValueError("Duplicate pixel observations require explicit overlap review")
    return frame.rename(columns=dict(zip(selected, BANDS[:5], strict=True)))


def run(drone_source=None):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    hls = pd.read_csv(HLS).query("sensor == 'HLS L30 NBAR'").rename(columns={"category": LABEL})
    if hls.footprint_id.duplicated().any():
        raise ValueError("Repeated HLS pixel")
    columns = [f"olioli_undarkened_b{i:03d}_wl{wave:04d}nm"
               for i, wave in enumerate([443, 482, 561, 655, 865, 1609, 2201], 1)]
    aop = pd.read_parquet(AOP, columns=[LABEL, "GlobalID", "flight_id", "row", "col", *columns])
    if aop.duplicated(["flight_id", "row", "col"]).any():
        raise ValueError("Repeated AOP pixel observation")
    aop = aop.rename(columns=dict(zip(columns, BANDS, strict=True)))
    frames = {"HLS L30 NBAR": hls, "AOP OLI-like": aop}
    record = json.loads(DRONE_RECORD.read_text())["results"]["oli"]
    source = Path(drone_source or (DRONE_CACHE if DRONE_CACHE.is_file() else record["source"]))
    complete = source.is_file()
    inputs = [HLS, AOP, DRONE_RECORD, Path(__file__), Path(__file__).with_name("page_width_pft_figure.py")]
    if complete:
        frames["Drone OLI-like"] = drone_pixels(source, record)
        inputs.extend([source, COEFFICIENTS])
    rows, supports = [], []
    for variant in (["with_brightness", "without_brightness"] if complete else ["available_sources"]):
        summaries = {}
        for name, original in frames.items():
            frame = (reverse_gains(original, json.loads(COEFFICIENTS.read_text()))
                     if variant == "without_brightness" and name == "Drone OLI-like" else original)
            item, support = pixel_summary(frame)
            summaries[name] = item
            supports.append(support.assign(sensor=name, variant=variant))
            for category in CATEGORIES:
                for band in BANDS:
                    rows.append(dict(sensor=name, variant=variant, category=category, band=band,
                                     n=int(item.count[category]), sample_unit="pixel_observation",
                                     **{field: getattr(item, field).loc[category, band]
                                        for field in ["median", "q25", "q75"]}))
        if complete:
            folder = OUTPUT/variant
            folder.mkdir(exist_ok=True)
            draw_page_width(summaries, folder, pixel_pooled=True)
            (folder/"caption.md").write_text(
                "Figure 4. Pixel-pooled spectral shape by recorded researcher PFT. "
                "Each eligible pixel is normalized by its own B1–B5 sum before category medians and linear 25th/75th percentiles are computed. "
                "No polygon-level or year-level mean/median enters these plotted distributions. "
                "Lines show medians; ribbons show between-pixel IQR, not confidence intervals. "
                "All spectral values and absolute median-gap heatmaps are displayed ×10,000. "
                "n counts pixel observations: 1,241 Landsat HLS cells, 85,706 AOP flightline pixels and 320,663 drone pixels. "
                "The three count rows in A follow sensor legend order and colors. B reuses the same pixels and counts. "
                "Larger polygons and more sampled acquisitions contribute more observations; these are not matched sensor cohorts. "
                "Spatial pixels are not asserted to be independent biological replicates; inferential SI analyses retain their existing units. "
                "Missing drone SWIR bands remain unavailable. "
                + ("Fixed drone post-translation brightness gains are retained.\n" if variant == "with_brightness" else
                   "Fixed drone post-translation brightness gains are reversed before pixel normalization; affine translation and preceding corrections are retained.\n"))
    pd.DataFrame(rows).to_csv(OUTPUT/"plot_summaries.csv", index=False)
    pd.concat(supports).to_csv(OUTPUT/"pixel_support.csv", index=False)
    status = "complete" if complete else "awaiting_current_drone_pixel_source"
    (OUTPUT/"README.md").write_text(
        "# Pixel-pooled Figure 4\n\nStatus: "+status+".\n\n"
        "Each retained pixel spectrum is normalized by its own B1–B5 sum, then grouped directly by recorded PFT for median and linear IQR. No per-polygon or per-year mean/median is taken first. n counts plotted pixel observations; larger polygons and more sampled acquisitions therefore contribute more weight. AOP uses all retained flightline pixel observations, not unique ground locations across dates. Landsat pixels remain nested within reference patches. Existing S/I inference is not rerun or relabeled as independent-pixel inference. Brightness variants reverse only the established fixed drone gain before per-pixel normalization.\n\n"
        +("Both three-sensor figures generated. Larger counts are stacked in three rows in A, in sensor legend/color order; B refers to those same counts. Reproduce with `.venv/bin/python examples/publication_figures/pixel_pooled_figure4.py`.\n" if complete else
          "Only AOP and HLS numerical summaries are available. No three-sensor figure was generated with substituted polygon medians. Current drone source path is missing; provide the original hash-bound pixel library. Downloads merged drone tables lack PFT labels and belong to a different historical run.\n"))
    manifest = dict(status=status, expected_drone_source=str(source), expected_drone_sha256=record["source_sha256"],
                    source_sha256={str(p): digest(p) for p in inputs},
                    outputs={str(p.relative_to(OUTPUT)): digest(p) for p in OUTPUT.rglob("*") if p.is_file() and p.name != "manifest.json"})
    (OUTPUT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(status)
    print(pd.concat(supports).to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drone-source", type=Path)
    run(parser.parse_args().drone_source)
