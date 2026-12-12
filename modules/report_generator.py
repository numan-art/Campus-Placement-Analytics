from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#183153")
BLUE = colors.HexColor("#2D5B88")
PALE_BLUE = colors.HexColor("#EAF0F6")
TEXT = colors.HexColor("#273444")
MUTED = colors.HexColor("#64748B")
RULE = colors.HexColor("#D7E0E9")


def _draw_page_chrome(canvas, document):
    canvas.saveState()
    page_width, page_height = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, page_height - 13 * mm, page_width, 13 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(20 * mm, page_height - 8.5 * mm, "CAMPUS PLACEMENT CELL")
    canvas.setFillColor(MUTED)
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(20 * mm, 16 * mm, page_width - 20 * mm, 16 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(20 * mm, 10.5 * mm, "Institutional placement outcomes report")
    canvas.drawRightString(
        page_width - 20 * mm,
        10.5 * mm,
        f"Page {document.page}",
    )
    canvas.restoreState()


def _section_heading(text, style):
    return Paragraph(text, style)


def pdf_report(*, source, record_count, known, placed, not_placed, missing, rate, salary_stats=None):
    generated_on = datetime.now().strftime("%d %B %Y")
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=25,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=3 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=MUTED,
            spaceAfter=5 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=NAVY,
            spaceBefore=5 * mm,
            spaceAfter=2 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportBody",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=14,
            textColor=TEXT,
            spaceAfter=3 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableCell",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=TEXT,
        )
    )

    buf = BytesIO()
    document = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=22 * mm,
        bottomMargin=22 * mm,
        title="Institutional Placement Outcomes Report",
        author="Campus Placement Cell",
    )
    story = [
        Spacer(1, 3 * mm),
        Paragraph("PLACEMENT OUTCOMES REPORT", styles["ReportTitle"]),
        Paragraph(
            "Institutional summary for review by higher authorities",
            styles["ReportSubtitle"],
        ),
    ]

    metadata = [
        [
            Paragraph("<b>Reporting period</b>", styles["TableCell"]),
            Paragraph("Not specified in source data", styles["TableCell"]),
            Paragraph("<b>Report date</b>", styles["TableCell"]),
            Paragraph(generated_on, styles["TableCell"]),
        ],
        [
            Paragraph("<b>Source dataset</b>", styles["TableCell"]),
            Paragraph(escape(str(source)), styles["TableCell"]),
            Paragraph("<b>Records reviewed</b>", styles["TableCell"]),
            Paragraph(str(record_count), styles["TableCell"]),
        ],
    ]
    metadata_table = Table(metadata, colWidths=[31 * mm, 50 * mm, 29 * mm, 42 * mm])
    metadata_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PALE_BLUE),
                ("BACKGROUND", (2, 0), (2, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.extend([metadata_table, _section_heading("Executive summary", styles["SectionHeading"])])

    if known:
        summary = (
            f"The dataset contains <b>{record_count}</b> student records. "
            f"A recognized placement outcome is available for <b>{known}</b> records. "
            f"Of these, <b>{placed}</b> are recorded as placed and "
            f"<b>{not_placed}</b> as not placed, giving an overall placement rate "
            f"of <b>{rate:.1f}%</b> among records with a recognized status. "
            f"<b>{missing}</b> records have an unrecognized or missing placement status."
        )
    else:
        summary = (
            f"The dataset contains <b>{record_count}</b> student records. "
            "Placement outcomes could not be calculated because no recognized "
            "placement-status values were found in the source data."
        )
    story.append(Paragraph(summary, styles["ReportBody"]))

    story.append(_section_heading("Placement outcome summary", styles["SectionHeading"]))
    outcome_rows = [
        [
            Paragraph("Measure", styles["TableHeader"]),
            Paragraph("Count / rate", styles["TableHeader"]),
            Paragraph("Basis", styles["TableHeader"]),
        ],
        [
            Paragraph("Student records", styles["TableCell"]),
            Paragraph(str(record_count), styles["TableCell"]),
            Paragraph("All records in the dataset", styles["TableCell"]),
        ],
        [
            Paragraph("Placed", styles["TableCell"]),
            Paragraph(str(placed) if known else "Not available", styles["TableCell"]),
            Paragraph("Recognized placement statuses", styles["TableCell"]),
        ],
        [
            Paragraph("Not placed", styles["TableCell"]),
            Paragraph(str(not_placed) if known else "Not available", styles["TableCell"]),
            Paragraph("Recognized placement statuses", styles["TableCell"]),
        ],
        [
            Paragraph("Overall placement rate", styles["TableCell"]),
            Paragraph(f"{rate:.1f}%" if known else "Not available", styles["TableCell"]),
            Paragraph("Placed / recognized placement statuses", styles["TableCell"]),
        ],
        [
            Paragraph("Unrecognized or missing status", styles["TableCell"]),
            Paragraph(str(missing), styles["TableCell"]),
            Paragraph("All records less recognized statuses", styles["TableCell"]),
        ],
    ]
    outcomes_table = Table(outcome_rows, colWidths=[51 * mm, 35 * mm, 66 * mm], repeatRows=1)
    outcomes_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_BLUE]),
                ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(outcomes_table)

    if salary_stats:
        story.append(_section_heading("Compensation summary", styles["SectionHeading"]))
        story.append(
            Paragraph(
                f"Salary statistics for placed students, based on the "
                f"<b>{escape(str(salary_stats['column']))}</b> field "
                f"(source units; units are not inferred):",
                styles["ReportBody"],
            )
        )
        salary_rows = [
            [
                Paragraph("Measure", styles["TableHeader"]),
                Paragraph("Value", styles["TableHeader"]),
            ],
            [
                Paragraph("Average salary", styles["TableCell"]),
                Paragraph(f"{salary_stats['average']:.2f}", styles["TableCell"]),
            ],
            [
                Paragraph("Median salary", styles["TableCell"]),
                Paragraph(f"{salary_stats['median']:.2f}", styles["TableCell"]),
            ],
        ]
        salary_table = Table(salary_rows, colWidths=[76 * mm, 76 * mm], repeatRows=1)
        salary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_BLUE]),
                    ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(salary_table)

    story.extend(
        [
            _section_heading("Notes", styles["SectionHeading"]),
            Paragraph(
                "This report summarizes the records available in the selected dataset. "
                "Placement status is counted only where the source value is recognized; "
                "the reporting period, institution name, and salary units are not inferred "
                "when they are absent from the source data.",
                styles["ReportBody"],
            ),
            Spacer(1, 5 * mm),
            Paragraph(
                "Prepared by<br/><b>Campus Placement Cell</b>",
                ParagraphStyle(
                    "Signature",
                    parent=styles["ReportBody"],
                    alignment=TA_LEFT,
                    textColor=NAVY,
                ),
            ),
        ]
    )
    document.build(
        story,
        onFirstPage=_draw_page_chrome,
        onLaterPages=_draw_page_chrome,
    )
    return buf.getvalue()
