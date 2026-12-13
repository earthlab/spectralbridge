"""One journal-style SI table, using only frozen compact statistical evidence."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "output/pdf/manuscript_pft_split_20261207"
OUTPUT = ROOT / "output/pdf/manuscript_pft_journal_table_20261207"
GROUPS = [
    ("AOP full spectra", "NEON AOP\nfull spectra", "polygons"),
    ("AOP OLI-like", "NEON AOP\nOLI-like", "polygons"),
    ("Drone", "MicaSense\ndrone native", "polygons"),
    ("Drone OLI-like", "MicaSense\ndrone OLI-like", "polygons"),
    ("Real Landsat: HLS L30 NBAR", "Landsat\nHLS L30 NBAR", "patches"),
]
CATEGORIES = [
    "Deciduous",
    "Evergreen",
    "Herbaceous",
    "Woody shrub",
    "Non-vegetated & dead",
]
HEADERS = [
    "Representation",
    "Researcher category",
    "n",
    "Supported\ncontrasts",
    "Recall: new\npolygons/patches\n(%)",
    "Recall: new\nsites/flights\n(%)",
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def records(rows):
    """Validate validation units; never substitute patch recall for polygon recall."""
    if len(rows) != 25:
        raise ValueError("Expected five categories in each of five representations")
    result = []
    for key, label, unit in GROUPS:
        group = [r for r in rows if r["representation"] == key]
        if [r["category"] for r in group] != CATEGORIES:
            raise ValueError("Changed category support/order")
        for row in group:
            real = unit == "patches"
            n = int(float(row["held_patches"] if real else row["n"]))
            if n <= 0:
                raise ValueError("Positive independent-unit support required")
            supported, tested = int(row["supported_pairs"]), int(row["tested_pairs"])
            if not 0 <= supported <= tested <= 4:
                raise ValueError("Invalid contrast support")
            first = float(
                row["held_patch_recall"] if real else row["unseen_polygon_recall"]
            )
            second = None if real else float(row["held_out_domain_recall"])
            if not 0 <= first <= 1 or (second is not None and not 0 <= second <= 1):
                raise ValueError("Invalid recall")
            correct = None
            if real:
                if row["reference_status"] != "provisional":
                    raise ValueError("Frozen Landsat references remain provisional")
                if int(float(row["supported_test_patches"])) != n:
                    raise ValueError("Incomplete training-class support")
                correct = int(float(row["correct_supported_patches"]))
                if not math.isclose(first, correct / n, abs_tol=1e-12):
                    raise ValueError("Patch recall/count mismatch")
                if row["unseen_polygon_recall"] or row["held_out_domain_recall"]:
                    raise ValueError("Do not infer Landsat polygon or domain scores")
            result.append(
                dict(
                    representation=key,
                    label=label,
                    category=row["category"],
                    n=n,
                    n_unit=unit,
                    supported_pairs=supported,
                    tested_pairs=tested,
                    first_recall=first,
                    first_recall_unit="patch" if real else "polygon",
                    domain_recall=second,
                    domain="not reported"
                    if real
                    else ("site" if key.startswith("AOP") else "flight"),
                    correct_patches=correct,
                    first_display=f"{first:.0%}".replace("%", "")
                    + (f" ({correct}/{n})" if real else ""),
                    domain_display="—"
                    if second is None
                    else f"{second:.0%}".replace("%", ""),
                )
            )
    return result


def contrast_display(row):
    return (
        "NA"
        if row.get("protocol") == "matched_five_fold" and not row["tested_pairs"]
        else f"{row['supported_pairs']}/{row['tested_pairs']}"
    )


def notes(data):
    patches = sum(r["n"] for r in data if r["n_unit"] == "patches")
    if any(r.get("protocol") == "matched_five_fold" for r in data):
        return [
            "<b>n:</b> polygons (AOP/drone) or spatial patches (Landsat); AOP repeat years are averaged within polygon.",
            "<b>Supported contrasts:</b> supported/tested within-domain NPC comparisons, Holm-adjusted p ≤ 0.05 across 10 planned pairs; minimum 10 identities per category in shared domains. NA = none testable, not evidence of no separation.",
            "<b>Recall:</b> five-fold independent polygon/patch holdout; training-only scaling, balanced logistic regression, C = 1. Parentheses give correct/tested Landsat patches.",
            "<b>New sites/flights:</b> held-out AOP sites or drone flights. Landsat held-region validation is unavailable: three regions lack a training class when held out (deciduous, evergreen or shrub).",
            "Landsat has 61 provisional reference patches in five regions; none of its 10 planned within-region contrasts meets sample support. Cohorts differ, so scores are not controlled sensor comparisons. Non-vegetated & dead is a cover comparator.",
        ]
    return [
        "<b>n:</b> polygons (AOP/drone) or spatial patches (Landsat); AOP repeat years are averaged within polygon.",
        "<b>Supported contrasts:</b> supported/tested NPC comparisons with Holm-adjusted p ≤ 0.05; category rows share tests.",
        "<b>Recall:</b> five-fold polygon holdout (AOP/drone) or leave-one-patch-out holdout (Landsat; "
        + str(patches)
        + " patches). Parentheses give correct/tested Landsat patches.",
        "<b>New sites/flights:</b> held-out AOP sites or drone flights; dash = not reported for Landsat.",
        "Protocols and cohorts differ; scores are not controlled sensor comparisons. Landsat labels are provisional; its pooled patch tests differ from within-domain AOP/drone tests. Non-vegetated & dead is a cover comparator.",
    ]


def build_pdf(data, path):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )
    from xml.sax.saxutils import escape

    style = ParagraphStyle("body", fontName="Times-Roman", fontSize=11, leading=12.5)
    header = ParagraphStyle("header", parent=style, fontName="Times-Bold", alignment=1)
    caption = ParagraphStyle(
        "caption", parent=style, fontName="Times-Bold", fontSize=12, leading=14
    )

    def p(text, which=style):
        return Paragraph(escape(str(text)).replace("\n", "<br/>"), which)

    body = [[p(x, header) for x in HEADERS]]
    for i, r in enumerate(data):
        body.append(
            [
                p(r["label"]) if i % 5 == 0 else "",
                p(r["category"]),
                f"{r['n']:,}",
                contrast_display(r),
                r["first_display"],
                r["domain_display"],
            ]
        )
    widths = [1.18 * 72, 1.70 * 72, 0.50 * 72, 0.86 * 72, 1.28 * 72, 1.28 * 72]
    table = Table(body, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "Times-Roman"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("LEADING", (0, 0), (-1, -1), 12.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 1), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black),
        ("LINEBELOW", (0, 25), (-1, 25), 0.9, colors.black),
    ]
    for first in [1, 6, 11, 16, 21]:
        commands.append(("SPAN", (0, first), (0, first + 4)))
        if first > 1:
            commands.append(
                ("LINEABOVE", (0, first), (-1, first), 0.35, colors.HexColor("#777777"))
            )
    table.setStyle(TableStyle(commands))
    story = [
        Paragraph(
            "Table S1. PFT separability and held-out identifiability across spectral representations",
            caption,
        ),
        Spacer(1, 9),
        table,
        Spacer(1, 9),
    ]
    for note in notes(data):
        story += [Paragraph(note, style), Spacer(1, 4)]
    SimpleDocTemplate(
        str(path),
        pagesize=(7.2 * 72, 9.8 * 72),
        leftMargin=0.2 * 72,
        rightMargin=0.2 * 72,
        topMargin=0.25 * 72,
        bottomMargin=0.25 * 72,
        title="Table S1. PFT separability and identifiability",
        author="SpectralBridge",
    ).build(story)


def latex(data, path):
    def esc(s):
        return (
            str(s)
            .replace("&", r"\&")
            .replace("%", r"\%")
            .replace("_", r"\_")
            .replace("—", r"\textemdash{}")
        )

    out = [
        r"\documentclass[11pt]{article}",
        r"\usepackage[paperwidth=7.2in,paperheight=9.8in,margin=0.2in]{geometry}",
        r"\usepackage{booktabs,multirow,tabularx}",
        r"\usepackage[T1]{fontenc}",
        r"\pagestyle{empty}",
        r"\begin{document}",
        r"\noindent\textbf{Table S1. PFT separability and held-out identifiability across spectral representations}\par\medskip",
        r"\fontsize{11}{12.5}\selectfont",
        r"\setlength{\tabcolsep}{3pt}",
        r"\renewcommand{\arraystretch}{1.15}",
        r"\begin{tabularx}{\linewidth}{@{}p{1.05in}Xrccc@{}}",
        r"\toprule",
    ]
    out.append(
        " & ".join(r"\shortstack{" + esc(h).replace("\n", r"\\") + "}" for h in HEADERS)
        + r" \\"
    )
    out.append(r"\midrule")
    for i, r in enumerate(data):
        if i % 5 == 0 and i:
            out.append(r"\midrule")
        label = (
            r"\multirow{5}{1.05in}{" + esc(r["label"]).replace("\n", r"\newline ") + "}"
            if i % 5 == 0
            else ""
        )
        out.append(
            " & ".join(
                [
                    label,
                    esc(r["category"]),
                    f"{r['n']:,}",
                    contrast_display(r),
                    r["first_display"],
                    esc(r["domain_display"]),
                ]
            )
            + r" \\"
        )
    out += [r"\bottomrule", r"\end{tabularx}", r"\medskip"]
    for note in notes(data):
        note = (
            note.replace("<b>", r"\textbf{")
            .replace("</b>", "}")
            .replace("≤", r"$\leq$")
            .replace("&", r"\&")
        )
        out.append(r"\noindent " + note + r"\par\smallskip")
    out.append(r"\end{document}")
    path.write_text("\n".join(out) + "\n")


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    source = SOURCE / "si_numerical_evidence.csv"
    manifest = SOURCE / "manifest.json"
    source_identity = sha(source)
    m = json.loads(manifest.read_text())
    if source_identity != m["outputs"][source.name]:
        raise ValueError("Frozen SI summary changed")
    with source.open(newline="") as f:
        data = records(list(csv.DictReader(f)))
    path = OUTPUT / "table_s1_pft_with_landsat.pdf"
    build_pdf(data, path)
    latex(data, OUTPUT / "table_s1_pft_with_landsat.tex")
    with (OUTPUT / "table_s1_values.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    assert sha(source) == source_identity
    (OUTPUT / "manifest.json").write_text(
        json.dumps(
            dict(
                source=str(source),
                source_sha256=source_identity,
                source_manifest_sha256=sha(manifest),
                builder_sha256=sha(Path(__file__)),
                rows=len(data),
                inference_rerun=False,
                source_unchanged=True,
                outputs={
                    p.name: sha(p)
                    for p in OUTPUT.iterdir()
                    if p.suffix in [".pdf", ".tex", ".csv"]
                },
            ),
            indent=2,
        )
        + "\n"
    )
    print(path)


def render_matched(directory):
    """Render verified new inference without requiring scientific dependencies."""
    directory = Path(directory)
    manifest = directory / "analysis_manifest.json"
    evidence = json.loads(manifest.read_text())
    for name, expected in evidence["outputs"].items():
        if sha(directory / name) != expected:
            raise ValueError("Matched analysis evidence changed: " + name)
    data = json.loads((directory / "table_data.json").read_text())
    if len(data) != 25 or not all(r["protocol"] == "matched_five_fold" for r in data):
        raise ValueError("Require the complete matched-protocol table")
    build_pdf(data, directory / "table_s1_pft_with_landsat.pdf")
    latex(data, directory / "table_s1_pft_with_landsat.tex")
    (directory / "table_manifest.json").write_text(
        json.dumps(
            dict(
                analysis_manifest_sha256=sha(manifest),
                builder_sha256=sha(Path(__file__)),
                outputs={
                    p.name: sha(p)
                    for p in directory.iterdir()
                    if p.suffix in [".pdf", ".tex"]
                },
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matched-evidence", type=Path)
    args = parser.parse_args()
    if args.matched_evidence:
        render_matched(args.matched_evidence)
    else:
        run()
