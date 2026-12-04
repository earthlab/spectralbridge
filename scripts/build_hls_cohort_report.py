"""Render the complete human inspection PDF from computed ledger and saved images.

Requires ReportLab and pypdf. This renderer never opens scientific source rasters
or makes reference-selection decisions. Every cohort cell gets an image card.
"""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit, ImageReader
from PIL import Image
from reportlab.pdfgen import canvas
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
NAVY = colors.HexColor("#203d50")
TEAL = colors.HexColor("#198f84")
GRAY = colors.HexColor("#647783")
PALE = colors.HexColor("#edf3f5")
LINE = colors.HexColor("#ccdce2")
W, H = letter


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def text(pdf, x, y, value, size=8, color=NAVY, bold=False):
    pdf.setFillColor(color)
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    pdf.drawString(
        x,
        y,
        str(value)
        .replace("\u2265", ">=")
        .replace("\u2013", "-")
        .replace("\u2014", "-"),
    )


def wrapped(pdf, x, y, value, width=564, size=9, leading=13, bold=False):
    lines = simpleSplit(
        str(value), "Helvetica-Bold" if bold else "Helvetica", size, width
    )
    for line in lines:
        text(pdf, x, y, line, size, bold=bold)
        y -= leading
    return y


def footer(pdf, page):
    pdf.setStrokeColor(LINE)
    pdf.line(24, 25, W - 24, 25)
    text(
        pdf,
        24,
        14,
        "SPECTRALBRIDGE | 03 DEC 2026 | Provisional labels; human review pending",
        6.8,
        GRAY,
    )
    pdf.setFont("Helvetica", 7)
    pdf.drawRightString(W - 24, 14, f"{page}")


def number(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return float("nan")


def pct(value, digits=1):
    value = number(value)
    return f"{value * 100:.{digits}f}%" if math.isfinite(value) else "n/a"


def table(pdf, rows, widths, x=24, y=620, row_height=21, size=8):
    for index, row in enumerate(rows):
        pdf.setFillColor(NAVY if index == 0 else PALE if index % 2 else colors.white)
        pdf.rect(x, y - row_height, sum(widths), row_height, fill=1, stroke=0)
        col = x
        for value, width in zip(row, widths):
            text(
                pdf,
                col + 5,
                y - row_height + 7,
                value,
                size,
                colors.white if index == 0 else NAVY,
                bold=index == 0,
            )
            col += width
        y -= row_height
    return y


def overview(pdf, summary, rows):
    text(pdf, 24, 750, "Full Landsat HLS cohort", 27, bold=True)
    text(pdf, 24, 716, "Pixel evidence and spectral consistency report", 17)
    text(
        pdf,
        24,
        690,
        "Deterministic rerun of frozen original reference proposals | 03 December 2026",
        9,
        GRAY,
    )
    metrics = [
        ("Pixels", summary["cohort_cells"]),
        ("Spatial patches", summary["patches"]),
        ("HLS granules", summary["granules"]),
        ("120 m sensitivity passes", summary["strict_support_cells"]),
        ("PPI hits > 0", summary["ppi_nonzero_candidates"]),
        ("Human accepted", summary["human_accepted_cells"]),
    ]
    for index, (label, value) in enumerate(metrics):
        x = 24 + (index % 3) * 190
        y = 617 - (index // 3) * 77
        pdf.setFillColor(PALE)
        pdf.roundRect(x, y, 180, 66, 6, fill=1, stroke=0)
        text(pdf, x + 12, y + 38, f"{value:,}", 23, bold=True)
        text(pdf, x + 12, y + 15, label, 8.5)
    y = wrapped(
        pdf,
        24,
        507,
        "Every original cell is included. Location, geometry, composition evidence, quality tests, alignment sensitivities, PPI and blank human-review status accompany its dated aerial image. No new AI visual selections were made for this rerun.",
        size=10,
        leading=15,
    )
    y -= 16
    data = [["Proposed category", "Cells", "Patches", "120 m pass", "PPI > 0"]]
    for row in summary["class_summary"]:
        data.append(
            [
                row["researcher_category"],
                row["cells"],
                row["patches"],
                row["source_support_pass"],
                row["ppi_nonzero"],
            ]
        )
    y = table(pdf, data, [240, 65, 65, 90, 104], y=y, size=8)
    y = wrapped(
        pdf,
        24,
        y - 25,
        "Composition is conditional evidence: aerial rows describe mapped target / other / unknown cover; evergreen structural rows describe above-5 m / low / unobserved lidar occupancy. Neither is independently measured PFT composition.",
        size=9,
    )
    y = wrapped(
        pdf,
        24,
        y - 14,
        "PPI measures spectral extremeness in the supplied comparison contexts. A nonzero count is not a purity percentage or biological-label confirmation. No PPI cutoff changes reference membership.",
        size=9,
    )
    wrapped(
        pdf,
        24,
        y - 14,
        "Use the companion pixel_ledger.html to filter all cells and enlarge images; pixel_ledger.csv contains the full machine-readable statistics, exact bounds, projection WKT, spectra and source/image links.",
        size=9,
    )
    footer(pdf, 1)
    pdf.showPage()


def methods(pdf, summary):
    text(pdf, 24, 752, "What was recomputed", 22, bold=True)
    y = wrapped(
        pdf,
        24,
        723,
        "Frozen NAIP interpretations, original cover geometries and original 1 m lidar grids were supplied to the shared screening pipeline. Source windows were retrieved from the original HLS L30 v2 granules on their native grid. This reruns the complete retained cohort; it does not repeat the earlier candidate-date discovery search.",
        size=9,
    )
    y = wrapped(
        pdf,
        24,
        y - 13,
        "Checks: >=95% nominal cover or structural occupancy; same aerial-reference year and <=45-day date gap; +/-21-day seasonal window; clear central HLS Fmask, no high aerosol, clear 5 x 5 context; seven finite decoded bands. Fractional NBAR = valid DN x 0.0001. Grid, membership, acquisition identities and B1-B7 values are compared against the original archive.",
        size=9,
    )
    y = wrapped(
        pdf,
        24,
        y - 13,
        f"PPI: direct B1-B7 fractional NBAR, mean-centered; no MNF, whitening or per-band scaling. {summary['ppi_policy']['iterations']:,} seeded normalized Gaussian projection directions, seed {summary['ppi_policy']['seed']}, absolute threshold {summary['ppi_policy']['threshold']:g}. All endpoint ties count once per direction. Backgrounds are separate per granule and include QA/date-valid cells that failed mapped cover, within all supplied 240 m contexts. PPI is context-relative, not whole-scene.",
        size=9,
    )
    data = [["Original HLS granule", "Background", "Nonzero", "Iterations"]]
    for row in summary["ppi_population_summary"]:
        name = row["hls_item_id"].replace("HLS.L30.", "").replace(".v2.0", "")
        data.append(
            [
                name,
                row["population_size"],
                row["unique_extreme_pixels"],
                row["effective_iterations"],
            ]
        )
    y = table(pdf, data, [300, 85, 85, 94], y=y - 16, size=7.6, row_height=19)
    y = wrapped(
        pdf,
        24,
        y - 19,
        "Image key: each north-up view is 90 m wide. The cyan (photo) or white (mask) box is the exact central 30 x 30 m HLS footprint. Teal = target/tall; tan = other/low; gray = unknown. Pale areas outside the available 240 m source context are not new imagery.",
        size=8.7,
        leading=12,
    )
    y = wrapped(
        pdf,
        24,
        y - 10,
        "120 m support and the nine-position 3 m/5 m per-axis shifts are separate sensitivities. They are not the optical point-spread function, measured registration error, or confidence bounds. A failed sensitivity does not remove an otherwise retained cell.",
        size=8.7,
        leading=12,
    )
    y = wrapped(
        pdf,
        24,
        y - 10,
        "Evergreen lidar predates the aerial/spectral observations. Tall structure does not establish current evergreen identity or temporal stability. Human accept/reject/revise decisions remain pending; visual acceptance is distinct from field-verified purity. No separability/classification tests were rerun or used to select this cohort.",
        size=8.7,
        leading=12,
    )
    wrapped(
        pdf,
        24,
        y - 10,
        "PPI definition: https://www.nv5geospatialsoftware.com/docs/pixelpurityindex.html. Detailed source identities, normalization audit, convergence data and reproducible commands accompany the ledger.",
        size=7.8,
        leading=11,
    )
    footer(pdf, 2)
    pdf.showPage()


def consistency_guide(pdf, summary):
    text(pdf, 24, 752, "Comparing spectral consistency", 22, bold=True)
    y = 720
    paragraphs = [
        "All metrics use the seven direct HLS B1-B7 fractional NBAR bands. No band standardization, indices, whitening, new labels or acceptance thresholds are applied. Every original pixel remains included.",
        "Gaussian RMSD: compare the pixel with a weighted 5 x 5 mean (150 m square), sigma = 1 pixel, center included. RMSD = sqrt(mean of seven squared band residuals), in fractional reflectance. The CSV also gives the root-sum form printed in equation 3 of Zhang and Liu (2024); it equals sqrt(7) times RMSD.",
        "Leave-one-out (LOO): exclude the center and renormalize Gaussian weights. The table supplies LOO RMSD, spectral angle in degrees, and signed relative brightness = (pixel vector norm - reference norm) / reference norm. Low angle measures spectral shape agreement; brightness can differ even when angle is zero.",
        "Neighbors must have seven finite bands, no fill, no lower-six Fmask flags and no high aerosol. Valid weights are renormalized. Neighbor count is out of 24; partial support is recorded. No other valid neighbor means missing scores. Zero vector norms make angles or relative brightness undefined.",
        "Patch comparisons group retained pixels by frozen reference, HLS acquisition and aerial year. Each pixel is compared with the mean of the other retained peers. Patch AvgPI is the group mean cosine to the inclusive group mean, not Pearson correlation. Singletons have missing patch scores. Patches were not generated using SLIC; this is an adaptation, not a full LGGS implementation.",
        "Lower residuals/angles and higher cosine indicate agreement with the specified reference. A homogeneous mixture can score well. Scores depend on neighborhood and patch support; they do not establish PFT identity or biological purity. PPI is retained separately as spectral extremeness. Human validation remains pending.",
    ]
    for value in paragraphs:
        y = wrapped(pdf, 24, y, value, size=9, leading=12) - 12
    data = [["Metric", "Finite N", "Q25", "Median", "Q75"]]
    for row in summary["consistency_summary"]:
        data.append(
            [
                row["label"],
                row["assessed"],
                *[f"{row[k]:.5g}" for k in ["q25", "median", "q75"]],
            ]
        )
    y = table(pdf, data, [244, 65, 85, 85, 85], y=y, row_height=20, size=7.3)
    wrapped(
        pdf,
        24,
        y - 18,
        "Source: Zhang and Liu (2024), sections 3.1.1-3.1.2, ISPRS 209:481-499. DOI: 10.1016/j.isprsjprs.2024.02.018. Full formulas, support flags and reference spectra accompany the CSV.",
        size=8,
        leading=11,
    )
    footer(pdf, 3)
    pdf.showPage()


def index_pages(pdf, contexts, start_pages, first_page=3):
    for offset in [0, 31]:
        page = first_page + offset // 31
        text(pdf, 24, 752, "Patch index", 22, bold=True)
        text(
            pdf,
            24,
            728,
            "All contexts retain their original review IDs and descriptions.",
            9,
            GRAY,
        )
        data = [["Patch", "Proposed category", "Region / context", "Cells", "Page"]]
        for c in contexts[offset : offset + 31]:
            data.append(
                [c["id"], c["target"], c["region"], c["count"], start_pages[c["id"]]]
            )
        table(pdf, data, [42, 148, 237, 60, 77], y=705, row_height=20, size=7.4)
        footer(pdf, page)
        pdf.showPage()


def report_photo(path):
    """Embed a compact display copy; full-resolution inspection image is retained."""
    with Image.open(path) as image:
        image = image.resize((270, 270), Image.Resampling.LANCZOS)
        stream = io.BytesIO()
        image.save(stream, format="JPEG", quality=86, optimize=True)
    stream.seek(0)
    return ImageReader(stream)


def pixel_card(pdf, row, x, top, width, height, root):
    bottom = top - height
    pdf.setStrokeColor(LINE)
    pdf.setFillColor(colors.white)
    pdf.roundRect(x, bottom, width, height, 4, fill=1, stroke=1)
    text(
        pdf,
        x + 9,
        top - 16,
        row["review_id"] + " | " + row["researcher_category"],
        9,
        bold=True,
    )
    text(pdf, x + 9, top - 29, row["candidate_id"], 6.6, GRAY)
    image = root / row["image_path"]
    mask = root / row["mask_image_path"]
    pdf.drawImage(
        report_photo(image), x + 8, top - 169, width=132, height=132, mask="auto"
    )
    pdf.drawImage(str(mask), x + 147, top - 153, width=112, height=112, mask="auto")
    pdf.linkURL(
        image.as_uri(), (x + 8, top - 169, x + 140, top - 37), relative=0, thickness=0
    )
    kind = (
        "Lidar proxy"
        if row["composition_basis"].startswith("older")
        else "Mapped cover"
    )
    lines = [
        f"E {number(row['easting']):.0f} / N {number(row['northing']):.0f} | {row['crs_epsg']}",
        f"Lat {number(row['centre_latitude']):.6f} | Lon {number(row['centre_longitude']):.6f}",
        f"{number(row['pixel_width_m']):.0f} x {number(row['pixel_height_m']):.0f} m | {number(row['pixel_area_m2']):.0f} m2 | north-up",
        f"{kind}: {pct(row['target_or_tall_fraction'])} target/tall",
        f"Other/low {pct(row['other_or_low_fraction'])} | unknown {pct(row['unknown_fraction'])}",
        f"120 m {pct(row['source_kernel_target_fraction'])} | shift3 {pct(row['shift3_min_fraction'])} | shift5 {pct(row['shift5_min_fraction'])}",
        f"NAIP {row['aerial_date']} | HLS {row['acquisition_date']}",
        f"Lag {row['aerial_gap_days']} d | Fmask {row['fmask']} | aerosol {row['aerosol_level']}",
        "Core/context QA PASS | bands 7/7 | grid/archive PASS",
        f"PPI {row['ppi_extreme_count']}/{row['ppi_effective_iterations']} | frequency {pct(row['ppi_extreme_fraction'], 2)}",
        f"PPI background N={row['ppi_population_size']} | {row['ppi_extreme_status']}",
        f"Human review: {row['human_validation_status']} | label provisional",
    ]
    if row["lidar_interval_end"]:
        ends = " / ".join(v[:10] for v in row["lidar_interval_end"].split(";"))
        lines.append("Lidar end: " + ends + " | older structure")
    else:
        lines.append("Photo-based interpretation; no lidar identity claim")
    lines.append(
        "B1-7: " + " / ".join(f"{number(row[f'B{i}']):.3f}" for i in range(1, 8))
    )
    if "local_gaussian_rmsd" in row:
        lines = lines[:10] + [
            f"Local RMSD {number(row['local_gaussian_rmsd']):.5f} | LOO angle {number(row['local_loo_sam_deg']):.2f} deg",
            f"Neighbors {row['local_neighbor_count']}/24 | brightness {pct(row['local_relative_brightness_diff'], 2)}",
            f"Patch angle {number(row['patch_loo_sam_deg']):.2f} deg | peers {row['patch_peer_count']} | AvgPI {number(row['patch_avg_cosine']):.5f}",
            f"Human: {row['human_validation_status']} | label provisional",
        ]
    y = top - 185
    for index, line in enumerate(lines):
        size = 7.1 if index in [10, 13] else 7.7
        if pdf.stringWidth(line, "Helvetica", size) > width - 16:
            size = min(size, (width - 16) / pdf.stringWidth(line, "Helvetica", 1))
        text(pdf, x + 8, y, line, size)
        y -= 8.8
    if y < bottom + 5:
        raise ValueError("Pixel card overflow")


def render(root, pdf_path, max_contexts=None):
    root = Path(root).resolve()
    pdf_path = Path(pdf_path).resolve()
    summary = json.loads((root / "review_inputs.json").read_text())
    if sha(root / "pixel_ledger.csv") != summary["ledger_sha256"]:
        raise ValueError("Ledger changed after report preparation")
    with (root / "pixel_ledger.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    contexts = (
        summary["contexts"][:max_contexts] if max_contexts else summary["contexts"]
    )
    groups = {
        c["id"]: [r for r in rows if r["context_id"] == c["id"]] for c in contexts
    }
    starts = {}
    body_start = 6 if "consistency_policy" in summary else 5
    page = body_start
    for c in contexts:
        starts[c["id"]] = page
        page += (len(groups[c["id"]]) + 3) // 4
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = pdf_path.with_suffix(".partial.pdf")
    pdf = canvas.Canvas(str(temporary), pagesize=letter, pageCompression=1, invariant=1)
    pdf.setTitle("SpectralBridge full HLS cohort - pixel evidence and PPI")
    pdf.setAuthor("SpectralBridge deterministic report pipeline")
    overview(pdf, summary, rows)
    methods(pdf, summary)
    if "consistency_policy" in summary:
        consistency_guide(pdf, summary)
    index_pages(pdf, contexts, starts, first_page=body_start - 2)
    page = body_start
    membership = []
    for c in contexts:
        group = groups[c["id"]]
        for start in range(0, len(group), 4):
            text(
                pdf,
                24,
                760,
                f"{c['id']} | {c['target']} | {c['region']}",
                14,
                bold=True,
            )
            y = wrapped(pdf, 24, 741, c["interpretation"], size=8, leading=10)
            if y < 696:
                raise ValueError(
                    "Context description too long for fixed inspection layout"
                )
            text(
                pdf,
                24,
                696,
                "Original AI-assisted proposal | Teal target/tall; tan other/low; gray unknown | human review pending",
                7.1,
                GRAY,
            )
            for offset, row in enumerate(group[start : start + 4]):
                x = 24 + (offset % 2) * 288
                top = 680 - (offset // 2) * 326
                pixel_card(pdf, row, x, top, 276, 316, root)
                membership.append(
                    dict(
                        review_id=row["review_id"],
                        candidate_id=row["candidate_id"],
                        page=page,
                    )
                )
            footer(pdf, page)
            pdf.showPage()
            page += 1
        print(f"PDF {c['id']}: all {len(group)} cells", flush=True)
    pdf.save()
    reader = PdfReader(str(temporary))
    if len(reader.pages) != page - 1:
        raise ValueError("Unexpected report pagination")
    expected = {r["review_id"] for group in groups.values() for r in group}
    actual = set()
    for p in reader.pages[body_start - 1 :]:
        body = p.extract_text()
        actual.update(value for value in expected if value in body)
    if expected != actual or len(membership) != len(expected):
        raise ValueError("Missing pixel IDs in generated PDF")
    temporary.replace(pdf_path)
    manifest = dict(
        pdf=str(pdf_path),
        pdf_sha256=sha(pdf_path),
        pages=page - 1,
        pixel_count=len(expected),
        ledger_sha256=summary["ledger_sha256"],
        renderer_sha256=sha(Path(__file__)),
        pixel_pages=membership,
        context_start_pages=starts,
        generated_without_new_selection=True,
    )
    (root / "report_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        f"Complete report: {page - 1} pages; {len(expected)} pixels; {pdf_path}",
        flush=True,
    )
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument(
        "--pdf",
        type=Path,
        default=ROOT / "output/pdf/landsat_full_cohort_ppi_inspection_20261203.pdf",
    )
    parser.add_argument("--max-contexts", type=int)
    args = parser.parse_args()
    render(args.input, args.pdf, args.max_contexts)


if __name__ == "__main__":
    main()
