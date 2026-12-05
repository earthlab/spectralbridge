"""Render printable drone library/QA reports from compact JSON, CSV and images.

Run with the bundled document Python (ReportLab); scientific analysis remains
in the project environment. No source rasters/libraries are modified.
"""
from __future__ import annotations

import argparse
import csv
from html import escape
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from PIL import Image as PILImage

STYLES = getSampleStyleSheet()
STYLES.add(ParagraphStyle(name='SmallReport', parent=STYLES['BodyText'], fontSize=8, leading=10, spaceAfter=5))
STYLES['BodyText'].fontSize = 10
STYLES['BodyText'].leading = 14
STYLES['Title'].textColor = colors.HexColor('#123a53')
STYLES['Heading1'].textColor = colors.HexColor('#123a53')
STYLES['Heading2'].textColor = colors.HexColor('#16705b')


def p(text, style='BodyText'):
    return Paragraph(escape(str(text)), STYLES[style])


def image(path, width, maximum_height=None):
    with PILImage.open(path) as im:
        w, h = im.size
    height = width * h / w
    if maximum_height and height > maximum_height:
        width *= maximum_height / height
        height = maximum_height
    return Image(str(path), width=width, height=height)


def table(rows, widths, *, font=8, excluded_rows=()):
    content = [[p(value, 'SmallReport') for value in row] for row in rows]
    result = Table(content, colWidths=widths, repeatRows=1, hAlign='LEFT')
    commands = [('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8f0f5')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f6f8fa')]),
                ('LINEBELOW', (0, 0), (-1, 0), .7, colors.HexColor('#aebfcb')),
                ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]
    commands += [('BACKGROUND', (0, i), (-1, i), colors.HexColor('#fff0ee')) for i in excluded_rows]
    result.setStyle(TableStyle(commands))
    return result


def footer(canvas, doc):
    canvas.setFont('Helvetica', 7)
    canvas.setFillColor(colors.HexColor('#5a6874'))
    canvas.drawString(doc.leftMargin, 20, 'SpectralBridge | Drone cohort: 38 included / 5 excluded | 2026-12-04')
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 20, str(doc.page))


def build(path, story, *, wide=False):
    page = landscape(letter) if wide else letter
    SimpleDocTemplate(str(path), pagesize=page, leftMargin=.55*inch, rightMargin=.55*inch,
                      topMargin=.45*inch, bottomMargin=.5*inch, title=path.stem.replace('_', ' '),
                      author='SpectralBridge').build(story, onFirstPage=footer, onLaterPages=footer)


def read_csv(path):
    with open(path) as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    root = args.root
    results = json.loads((root/'pft/pft_results.json').read_text())
    qa = json.loads((root/'qa/qa_results.json').read_text())
    native = results['results']['native']
    support = {label: {} for label in ['Deciduous', 'Evergreen', 'Herbaceous', 'Woody shrub', 'Non-vegetated & dead']}
    for row in native['support']:
        support[row['cover_category']][row['year']] = row
    rows = [['Researcher category', '2023 polygons / flights', '2024 polygons / flights', 'All polygons']]
    for label, years in support.items():
        rows.append([label, f"{years[2023]['polygons']} / {years[2023]['flights']}",
                     f"{years[2024]['polygons']} / {years[2024]['flights']}",
                     str(years[2023]['polygons'] + years[2024]['polygons'])])
    story = [p('Drone spectral library by PFT', 'Title'),
             p('Recorded researcher cover categories and between-category comparisons', 'Heading2'),
             p(f"{native['pixel_rows']:,} pixel records reduced to {native['polygons']:,} labelled polygon spectra across {native['flights']} crown-overlapping flights. The selected cohort contains 38 successful flights; three have no supplied crown overlap. Five failed flights are excluded."),
             p('The primary representation is corrected native MicaSense reflectance (10 discrete bands). OLI-like reflectance (5 translated, brightness-adjusted bands) is a sensitivity representation of the same polygons, not an independent sample.'),
             Spacer(1, .15*inch), table(rows, [3.2*inch, 2.2*inch, 2.2*inch, 2.1*inch]),
             Spacer(1, .18*inch), p('Main result', 'Heading2'),
             p(f"All {native['tested_pairs']} eligible native year-specific pair comparisons, and all {results['results']['oli']['tested_pairs']} OLI comparisons, have Holm-adjusted NPC p below 0.05 under the specified flight-blocked label-exchangeability test. This supports conditional differences in these sampled category mixtures; it does not establish universal PFT mechanisms, pure endmembers or classification accuracy."),
             p('Non-vegetated & dead is a heterogeneous cover comparator, not a biological PFT. Species names do not define or filter these five categories. All 2,739 identifiers are unique across the observed flights; polygon identity is the sampling unit, not a pixel or wavelength.'),
             PageBreak()]
    for role, title in [('native', 'Primary: corrected native spectra'), ('oli', 'Sensitivity: translated OLI-like spectra')]:
        story += [p(title, 'Title'), image(root/f'pft/{role}_pft_spectra.png', 9.8*inch, 4.9*inch),
                  p('Each point is the category median of polygon-level spectral medians. Ribbons show the between-polygon interquartile range, not confidence intervals. Equal polygon weights prevent large crowns from contributing more replicates. Dashed links are visual guides between discrete bands, not interpolated spectra.'),
                  p('Panels use local y scales. Different flights, composition, labels and acquisition conditions prevent interpreting the 2023/2024 contrast as longitudinal change. OLI column wavelengths are nominal rounded band centers. Native raw_b column prefixes are a schema convention; these values are corrected physical reflectance.'), PageBreak(),
                  p('Between-PFT comparisons: '+role, 'Title'), image(root/f'pft/{role}_pft_comparisons.png', 9.8*inch, 4.9*inch),
                  p('Cells give Holm-adjusted NPC probabilities. Primary native and secondary OLI results use separate eligible year/pair families; agreement is not independent replication. Only flights containing both compared categories contribute to each contrast. The exact support differs by pair.'), PageBreak()]
        tests = read_csv(root/f'pft/{role}_between_pft_tests.csv')
        rows = [['Year', 'Category A / B', 'Polygons A / B', 'Mixed flights', 'NPC adjusted p', 'Std. RMS contrast']]
        for row in tests:
            tested = row['status'] == 'tested'
            rows.append([row['year'], row['a']+' / '+row['b'], row['n_a']+' / '+row['n_b'], row['mixed_flights'],
                         f"{float(row['p_npc_holm']):.4g}" if tested else 'Not supported',
                         f"{float(row['standardized_rms_contrast']):.3f}" if tested else '-'])
        story += [p('Numerical comparison table: '+role, 'Title'), table(rows, [.55*inch, 3.2*inch, 1.3*inch, 1*inch, 1.2*inch, 1.1*inch]),
                  Spacer(1, .1*inch), p('Standardized RMS contrast summarizes the magnitude of the flight-adjusted mean contrast across discrete channels. It is not prediction accuracy. Significance and effect size answer different questions. Full per-band contrasts and max/integrated/energy/FPCA sensitivities are provided in the CSV tables.', 'SmallReport'), PageBreak()]
    story += [p('Methods, support and limits', 'Title'),
              p('1. Read each supplied library in place and verify its physical-reflectance declaration and researcher labels. Reduce source pixels to the median for each GlobalID/flight/source. Do not copy the original pixel library or derive labels from species traits.'),
              p('2. Analyze nominal imagery years separately. Within each year/category pair, retain only mixed-category flight blocks. Require at least 10 polygons per category. Permute whole polygon curves within flights using 9,999 reproducible draws (seed 20261204).'),
              p('3. Reuse the existing synchronized maximum-plus-integrated NPC procedure. Equal discrete-channel weights avoid inventing integration across unsampled spectral gaps. Holm adjustment covers the eligible 20 year/pair comparisons within each representation; OLI is secondary. Energy and label-blind FPCA are sensitivity statistics, not additional chances to declare a primary result.'),
              p('The null requires conditional label exchangeability, not just equal means under arbitrary covariance differences. Flight blocking does not eliminate within-flight spatial correlation, species composition, microenvironment, mixed cover or all acquisition confounding. Polygon identities are not necessarily independent biological individuals.'),
              p('All 38 included flights retain scientific QA caution. Numerical fit acceptance and exact brightness arithmetic are not independent reflectance or cross-site calibration validation. NIWO-derived gains are user-selected for general use, with draft provenance retained. The OLI-like product is not an actual Landsat observation.'),
              p('Finite negative and high corrected values are retained. A value outside [0,1] is a review diagnostic, not an automatic NoData decision. The following range audit reports polygon-median spectra, while compact band_extremes.csv files retain source-pixel extremes. Full-range plots are included after the audit.'), Spacer(1, .1*inch)]
    for role in ['native', 'oli']:
        rows = [['Year / category', 'Polygons', 'Any band <0', 'Any band >1', 'Min / max', '1-pixel polygons']]
        for row in read_csv(root/f'pft/{role}_range_audit.csv'):
            rows.append([row['year']+' '+row['cover_category'], row['polygons'], row['polygons_any_below_zero'], row['polygons_any_above_one'],
                         f"{float(row['minimum']):.3g} / {float(row['maximum']):.3g}", row['one_pixel_polygons']])
        story += [PageBreak(), p('Range and support audit: '+role, 'Title'), table(rows, [3.3*inch, .8*inch, 1.2*inch, 1.2*inch, 1.3*inch, 1*inch]),
                  Spacer(1, .2*inch), p('No diagnostic threshold removes observations from the PFT analysis. Per-band summaries include minimum, maximum, mean, median and IQR; the compact polygon spectra and source hashes remain available for independent review.'),
                  PageBreak(), p('Full polygon-median range: '+role, 'Title'), image(root/f'pft/{role}_pft_spectra_full_range.png', 9.8*inch, 5*inch),
                  p('The y axes cover the complete finite polygon-median range for each year. This view preserves the scale of extremes; the main figure focuses on category medians and IQR. Analytical summaries are identical between views.')]
    build(root/'Drone_PFT_Report.pdf', story, wide=True)

    story = [p('Drone QA report', 'Title'), p('Existing execution evidence and visual review', 'Heading2'),
             p(f"{qa['attempted_flights']} flightlines attempted; {qa['included_flights']} included in the delivered cohort; {qa['excluded_flights']} excluded. Existing generated per-flight QA PDFs were located for all {qa['existing_qa_pdfs']} attempts and copied byte-for-byte into qa/existing_qa. The HTML gallery links each original report."),
             p('All 38 included flights retain scientific QA caution. The requested correction/translation stages completed, but actual mosaic contributors and independent physical calibration remain unverified. The five failures were excluded explicitly; no threshold or geometry repair was used to force acceptance.'),
             p('Preview checks', 'Heading2'),
             p('Every available native/OLI product matches its prepared source CRS, dimensions and affine grid within the existing coordinate-roundoff rule. RGB bands are selected by wavelength and decoded into physical fractions. Each flight uses its own source 2nd-98th percentile RGB stretch, shared across source, native and OLI views. Finite negatives remain analytical values; display clipping changes colors only.'),
             p('Gray means NoData; yellow outlines are the supplied half-diameter crowns. Dark-mask holes are expected under the configured 10% relative-visible proxy policy, not proof of true shade. Cross-flight brightness is not comparable from these individually stretched thumbnails.'),
             p('Visual findings requiring review', 'Heading2'),
             p('Several Beartooth and Montana State Trust (MTST) OLI panels shift strongly toward red/magenta under the shared source stretch. Some native corrections also greatly brighten the display (for example GAH2). These are review flags, not proof of successful color or reflectance agreement. Bright white or pink can reflect display-channel clipping; gray denotes NoData. Inspect numeric spectra and independent reference data before interpreting these scenes.'),
             p('Source-report limits', 'Heading2'),
             p('The existing native QA plots retain a known stored-unit labeling/annotation issue. They are preserved unchanged; new confirmatory RGB composites decode units explicitly. The bulk translation dashboard is an application check against an affine-derived target; its near-perfect fits are expected and do not independently validate calibration.'),
             p('Open qa/flightline_gallery.html for all source/native/OLI comparisons and links to existing QA PDFs. Flightline_Visual_Atlas.pdf provides one full review page per attempt. The next pages list every flight and show all-scene contact sheets.'), PageBreak()]
    rows = [['Flightline', 'In?', 'Topo', 'BRDF', 'Bright', 'Mask', 'Crowns', 'Grid']]
    excluded_rows = []
    for record in qa['records']:
        flags = record['flags']
        rows.append([record['flight_id'], 'Yes' if record['included'] else 'EXCL',
                     'Yes' if flags.get('topo_applied') else '-',
                     record['brdf_status'] or 'Not run', 'Yes' if flags.get('brightness_applied') else '-',
                     'Yes' if flags.get('processing_mask_applied') else '-', str(record['polygon_count']),
                     'Match' if record['grids_match'] else 'CHECK'])
        if not record['included']:
            excluded_rows.append(len(rows)-1)
    story += [p('All-flightline execution ledger', 'Title'), table(rows, [2.4*inch, .45*inch, .45*inch, .8*inch, .5*inch, .45*inch, .5*inch, .6*inch], excluded_rows=excluded_rows), PageBreak()]
    for i in range(1, 4):
        story += [p(f'All-flightline contact sheet {i}/3', 'Title'), image(root/f'qa/contact_sheet_{i}.png', 7.1*inch, 8.5*inch)]
        if i != 3:
            story.append(PageBreak())
    build(root/'Drone_QA_Report.pdf', story)
    story = []
    for record in qa['records']:
        story += [p(f"{record['index']:02d}. {record['flight_id']}", 'Title'),
                  p('INCLUDED - scientific QA caution' if record['included'] else 'EXCLUDED - retained diagnostic material only', 'Heading2'),
                  image(root/'qa'/record['image'], 9.8*inch, 4.4*inch),
                  p(record['error'] or 'Requested stages completed. Review original QA and physical-range diagnostics; operational success is not independent calibration approval.'),
                  p(f"CRS: {record['source_rgb']['crs']} | Grid agreement: {record['grids_match']} | Intersecting crowns: {record['polygon_count']} | Existing original QA: {record['existing_qa_pages']} pages", 'SmallReport'),
                  p('Prepared source at left; native output at center; OLI-like translation at right. All use the same within-flight physical RGB stretch. Missing outputs are labeled explicitly. Excluded BRDF attempts show retained topographic-only material, never a complete approved product.', 'SmallReport')]
        if record['index'] != len(qa['records']):
            story.append(PageBreak())
    build(root/'Flightline_Visual_Atlas.pdf', story, wide=True)
    print('Rendered three printable reports', flush=True)


if __name__ == '__main__':
    main()
