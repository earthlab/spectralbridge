"""Package verified pixel tables and linked images for offline human inspection."""

import argparse
import json
from pathlib import Path
import zipfile

from spectralbridge.bulk.provenance import write_json_atomic, write_text_atomic
from spectralbridge.hls_references import _sha


def package(output, destination=None):
    output = Path(output).resolve()
    summary = json.loads((output / "review_inputs.json").read_text())
    report = json.loads((output / "report_manifest.json").read_text())
    checks = json.loads((output / "verification.json").read_text())
    if checks["status"] != "PASS":
        raise ValueError("Inspection packages require completed verification")
    if "consistency_policy" in summary:
        consistency_check = json.loads(
            (output / "consistency_verification.json").read_text()
        )
        if consistency_check["status"] != "PASS" or consistency_check[
            "ledger_sha256"
        ] != _sha(output / "pixel_ledger.csv"):
            raise ValueError(
                "Consistency package requires matching independent verification"
            )
    text = f"""SPECTRALBRIDGE - FULL HLS PIXEL INSPECTION
03 December 2026

Open pixel_ledger.html in a browser. Keep pixel_images/ beside it. Filter by
review ID, category, region or candidate ID. Inspect opens both the dated aerial
image and frozen composition/structural mask; expand the statistics section for
every recorded field. pixel_ledger.csv is the full-precision machine-readable
version. Absolute image_url fields refer to the originating workstation; the
HTML uses portable relative image paths.

Coverage: {summary["cohort_cells"]:,} original cells, {summary["patches"]} contexts,
{summary["granules"]} original selected HLS granules. Complete PDF: {report["pages"]}
pages, supplied separately as {Path(report["pdf"]).name}.

Composition: photo references describe provisional target/other/unknown mapped
cover. Evergreen references instead describe above-5 m / observed low / unknown
lidar occupancy. These are distinct evidence types. Old lidar does not establish
current evergreen identity. All footprints are 30 x 30 m (900 m2); EPSG, full WKT,
exact bounds and geographic/projected centres are recorded in the CSV.

PPI: {summary["ppi_assessed_candidates"]:,} candidates assessed;
{summary["ppi_nonzero_candidates"]} have at least one extreme hit. Raw B1-B7
fractional NBAR, {summary["ppi_policy"]["iterations"]:,} seeded projections per
granule population, seed {summary["ppi_policy"]["seed"]}, absolute threshold
{summary["ppi_policy"]["threshold"]}. Backgrounds include QA/date-valid context
cells rejected for mapped cover. A PPI fraction is NOT percent material purity.
Zero hits do not prove a wrong label. No PPI cutoff changes cohort membership.

Human review: {summary["human_accepted_cells"]} accepted. The human review CSV is a
blank working template, not an approval record. Edit only decision, reviewer,
reviewed_on, notes and suggested_category. Use accept/reject/revise/pending;
completed decisions need a reviewer/date, rejection or revision needs notes.
Revised labels/boundaries require a new reference version and new review.
Existing reviewer files are never overwritten by the generator.

Test columns record numerical/QA checks and separate sensitivity results;
BELOW_95_SENSITIVITY does not mean failure of the primary nominal rule. No
biological purity certificate or new separability/classification result is made.

Reproduction requires the SpectralBridge checkout and archived scientific inputs:
  python scripts/rerun_hls_cohort.py
  python scripts/verify_hls_cohort_inspection.py --input output/landsat_cohort_review_20261203
  python scripts/package_hls_inspection.py --input output/landsat_cohort_review_20261203
A separate PDF Python environment can be set with --report-python. First-time
HLS staging needs public-network access. This ZIP is an inspection package; it
does not redistribute the original full NAIP/lidar/HLS scientific archive.

Original source hashes, snapshots, input manifest and complete screening audits
are retained in the originating run directory. The copied summaries and
verification records identify this inspection package and separate PDF.
"""
    if "consistency_policy" in summary:
        text += "\nLOCAL CONSISTENCY: 5x5 Gaussian RMSD (sigma 1 pixel), leave-center-out RMSD, spectral angle, signed relative brightness, valid neighbor counts; same-patch/acquisition peer angle and AvgPI cosine. Missing support is explicit. These measure agreement, not biological purity. Sort metrics in the HTML viewer. Reproduce with scripts/add_hls_consistency_metrics.py; see consistency/run.json for exact policy and source hashes.\n"
    write_text_atomic(output / "README.txt", text)
    names = [
        "README.txt",
        "pixel_ledger.html",
        "pixel_ledger.csv",
        "human_review_decisions.csv",
        "review_inputs.json",
        "cohort_comparison.json",
        "verification.json",
        "report_manifest.json",
        "delivery_manifest.json",
        "screening/ppi_background_scores.csv",
        "screening/ppi_population_summary.csv",
        "screening/ppi_convergence.csv",
        "screening/hls_qa_audit.csv",
    ]
    if "consistency_policy" in summary:
        names += [
            "consistency/run.json",
            "consistency/pixel_consistency.csv",
            "consistency_verification.json",
            "consistency_enrichment.json",
        ]
    files = [output / name for name in names] + sorted(
        (output / "pixel_images").glob("*")
    )
    if any(not path.is_file() for path in files):
        raise ValueError("Incomplete inspection package")
    destination = (
        Path(destination).resolve()
        if destination
        else output.parent / "landsat_full_cohort_pixel_table_20261203.zip"
    )
    temporary = destination.with_suffix(".partial.zip")
    with zipfile.ZipFile(
        temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        for path in sorted(files):
            info = zipfile.ZipInfo(
                str(
                    Path("spectralbridge_hls_pixels_20261203")
                    / path.relative_to(output)
                ),
                date_time=(2026, 12, 3, 0, 0, 0),
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None or len(archive.infolist()) != len(files):
            raise ValueError("Inspection ZIP integrity failed")
    temporary.replace(destination)
    result = dict(
        path=str(destination),
        sha256=_sha(destination),
        files=len(files),
        pdf=report["pdf"],
        pdf_sha256=report["pdf_sha256"],
        ledger_sha256=_sha(output / "pixel_ledger.csv"),
        verified=True,
    )
    write_json_atomic(output / "inspection_package.json", result)
    print(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    package(args.input, args.output)


if __name__ == "__main__":
    main()
