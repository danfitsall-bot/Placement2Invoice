"""
Generate a PDF invoice using ReportLab — works on Windows with no external dependencies.
"""

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_RIGHT, TA_LEFT, TA_CENTER

from app.config import settings
from app.models import Placement, AgencySettings

BRAND_BLUE = colors.HexColor("#1d4ed8")
LIGHT_BLUE = colors.HexColor("#eff6ff")
BORDER_BLUE = colors.HexColor("#dbeafe")
TEXT_DARK = colors.HexColor("#1a1a1a")
TEXT_GREY = colors.HexColor("#555555")
TEXT_LIGHT = colors.HexColor("#999999")
AMBER = colors.HexColor("#fef3c7")
AMBER_TEXT = colors.HexColor("#92400e")


def _parse_payment_days(terms: str | None) -> int:
    if not terms:
        return 30
    m = re.search(r"\d+", terms)
    return int(m.group()) if m else 30


def _fmt(amount: Decimal) -> str:
    return f"${amount:,.2f}"


def generate_invoice_pdf(placement: Placement, agency: AgencySettings) -> Path:
    """
    Render a professional invoice PDF using ReportLab.
    Returns the path to the saved file.
    """
    if not placement.invoice_number:
        raise ValueError("Placement must have an invoice_number before generating PDF.")

    output_path = settings.invoices_dir / f"{placement.invoice_number}.pdf"

    # ── Computed values ─────────────────────────────────────────────────────
    gst_rate = Decimal(str(agency.gst_rate or 0))
    amount_ex = Decimal(str(placement.invoice_amount))
    gst_amount = (amount_ex * gst_rate).quantize(Decimal("0.01"))
    total_amount = amount_ex + gst_amount

    invoice_date = date.today()
    payment_days = _parse_payment_days(placement.payment_terms)
    due_date = invoice_date + timedelta(days=payment_days)

    invoice_date_str = invoice_date.strftime("%d %B %Y")
    due_date_str = due_date.strftime("%d %B %Y")
    start_date_str = (
        placement.start_date.strftime("%d %B %Y") if placement.start_date else "TBC"
    )

    # ── Styles ───────────────────────────────────────────────────────────────
    styles = getSampleStyleSheet()

    def S(name, **kwargs):
        return ParagraphStyle(name, parent=styles["Normal"], **kwargs)

    s_agency_name = S("AgencyName", fontSize=18, textColor=BRAND_BLUE,
                      fontName="Helvetica-Bold", spaceAfter=2)
    s_agency_detail = S("AgencyDetail", fontSize=8, textColor=TEXT_GREY,
                        leading=12)
    s_invoice_title = S("InvoiceTitle", fontSize=24, textColor=TEXT_DARK,
                        fontName="Helvetica-Bold", alignment=TA_RIGHT)
    s_meta_label = S("MetaLabel", fontSize=8, textColor=TEXT_GREY,
                     alignment=TA_RIGHT)
    s_meta_value = S("MetaValue", fontSize=8, textColor=TEXT_DARK,
                     fontName="Helvetica-Bold", alignment=TA_RIGHT)
    s_section_label = S("SectionLabel", fontSize=7, textColor=BRAND_BLUE,
                        fontName="Helvetica-Bold",
                        spaceBefore=4, spaceAfter=4,
                        letterSpacing=1)
    s_bill_name = S("BillName", fontSize=10, textColor=TEXT_DARK,
                    fontName="Helvetica-Bold")
    s_bill_detail = S("BillDetail", fontSize=9, textColor=TEXT_GREY, leading=14)
    s_body = S("Body", fontSize=9, textColor=TEXT_DARK, leading=14)
    s_body_right = S("BodyRight", fontSize=9, textColor=TEXT_DARK,
                     alignment=TA_RIGHT)
    s_body_bold = S("BodyBold", fontSize=9, textColor=TEXT_DARK,
                    fontName="Helvetica-Bold")
    s_total_label = S("TotalLabel", fontSize=11, textColor=BRAND_BLUE,
                      fontName="Helvetica-Bold", alignment=TA_RIGHT)
    s_total_value = S("TotalValue", fontSize=11, textColor=BRAND_BLUE,
                      fontName="Helvetica-Bold", alignment=TA_RIGHT)
    s_small_grey = S("SmallGrey", fontSize=8, textColor=TEXT_GREY, leading=12)
    s_footer = S("Footer", fontSize=7.5, textColor=TEXT_LIGHT,
                 alignment=TA_CENTER)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"Invoice {placement.invoice_number}",
    )

    story = []
    W = A4[0] - 40 * mm  # usable width

    # ── HEADER — Agency left, INVOICE right ──────────────────────────────────
    agency_lines = [Paragraph(agency.agency_name or "Your Agency", s_agency_name)]
    detail_parts = []
    if agency.agency_address:
        detail_parts.append(agency.agency_address)
    if agency.agency_email:
        detail_parts.append(agency.agency_email)
    if agency.agency_phone:
        detail_parts.append(agency.agency_phone)
    if agency.agency_abn:
        detail_parts.append(f"ABN: {agency.agency_abn}")
    if detail_parts:
        agency_lines.append(Paragraph("<br/>".join(detail_parts), s_agency_detail))

    invoice_right = [
        Paragraph("INVOICE", s_invoice_title),
        Spacer(1, 4),
        Table(
            [
                [Paragraph("Invoice #", s_meta_label), Paragraph(placement.invoice_number, s_meta_value)],
                [Paragraph("Date", s_meta_label), Paragraph(invoice_date_str, s_meta_value)],
                [Paragraph("Due Date", s_meta_label), Paragraph(due_date_str, s_meta_value)],
                [Paragraph("Terms", s_meta_label), Paragraph(placement.payment_terms or "Net 30", s_meta_value)],
            ],
            colWidths=[25 * mm, 40 * mm],
            style=TableStyle([
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]),
        ),
    ]

    header_table = Table(
        [[agency_lines, invoice_right]],
        colWidths=[W * 0.55, W * 0.45],
        style=TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]),
    )
    story.append(header_table)
    story.append(HRFlowable(width="100%", thickness=2, color=BRAND_BLUE, spaceAfter=14))

    # ── BILL TO ──────────────────────────────────────────────────────────────
    story.append(Paragraph("BILL TO", s_section_label))
    bill_to_parts = []
    if placement.client_contact_name:
        bill_to_parts.append(Paragraph(placement.client_contact_name, s_bill_name))
    bill_to_parts.append(Paragraph(placement.client_company, s_bill_detail))
    bill_to_parts.append(Paragraph(placement.client_contact_email, s_bill_detail))
    for item in bill_to_parts:
        story.append(item)
    story.append(Spacer(1, 14))

    # ── LINE ITEMS TABLE ─────────────────────────────────────────────────────
    header_row = [
        Paragraph("DESCRIPTION", S("TH", fontSize=8, textColor=colors.white,
                                    fontName="Helvetica-Bold")),
        Paragraph("QTY", S("TH2", fontSize=8, textColor=colors.white,
                            fontName="Helvetica-Bold", alignment=TA_RIGHT)),
        Paragraph("UNIT PRICE", S("TH3", fontSize=8, textColor=colors.white,
                                   fontName="Helvetica-Bold", alignment=TA_RIGHT)),
        Paragraph("AMOUNT", S("TH4", fontSize=8, textColor=colors.white,
                               fontName="Helvetica-Bold", alignment=TA_RIGHT)),
    ]

    description_text = (
        f"<b>Recruitment / Placement Fee</b><br/>"
        f"Candidate: {placement.candidate_name}<br/>"
        f"Role: {placement.job_title or 'N/A'}<br/>"
        f"Commencement: {start_date_str}"
    )
    item_row = [
        Paragraph(description_text, s_body),
        Paragraph("1", s_body_right),
        Paragraph(_fmt(amount_ex), s_body_right),
        Paragraph(_fmt(amount_ex), s_body_right),
    ]

    col_w = [W * 0.55, W * 0.12, W * 0.165, W * 0.165]
    items_table = Table(
        [header_row, item_row],
        colWidths=col_w,
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BLUE]),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_BLUE),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]),
    )
    story.append(items_table)
    story.append(Spacer(1, 8))

    # ── TOTALS ───────────────────────────────────────────────────────────────
    totals_rows = [
        [Paragraph("Subtotal (ex GST)", s_meta_label), Paragraph(_fmt(amount_ex), s_meta_value)],
    ]
    if gst_rate > 0:
        totals_rows.append([
            Paragraph(f"GST ({int(gst_rate * 100)}%)", s_meta_label),
            Paragraph(_fmt(gst_amount), s_meta_value),
        ])
    totals_rows.append([
        Paragraph("TOTAL DUE", s_total_label),
        Paragraph(_fmt(total_amount), s_total_value),
    ])

    totals_style = [
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -2), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -2), 3),
        ("TOPPADDING", (0, -1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
        ("LINEABOVE", (0, -1), (-1, -1), 2, BRAND_BLUE),
        ("BACKGROUND", (0, -1), (-1, -1), LIGHT_BLUE),
        ("ROUNDEDCORNERS", [4]),
    ]
    totals_table = Table(
        totals_rows,
        colWidths=[40 * mm, 40 * mm],
        style=TableStyle(totals_style),
        hAlign="RIGHT",
    )
    story.append(totals_table)
    story.append(Spacer(1, 14))

    # ── PAYMENT DETAILS ──────────────────────────────────────────────────────
    if agency.bank_account_name or agency.bank_bsb:
        story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER_BLUE, spaceAfter=8))
        story.append(Paragraph("PAYMENT DETAILS", s_section_label))

        payment_rows = []
        if agency.bank_account_name:
            payment_rows.append(["Account Name", agency.bank_account_name])
        if agency.bank_bsb:
            payment_rows.append(["BSB", agency.bank_bsb])
        if agency.bank_account_number:
            payment_rows.append(["Account Number", agency.bank_account_number])
        payment_rows.append(["Reference", placement.invoice_number])

        pmt_data = [
            [Paragraph(k, s_small_grey), Paragraph(v, s_body_bold)]
            for k, v in payment_rows
        ]
        pmt_table = Table(
            pmt_data,
            colWidths=[35 * mm, 80 * mm],
            style=TableStyle([
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_BLUE),
            ]),
        )
        story.append(pmt_table)
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"Please use <b>{placement.invoice_number}</b> as your payment reference. "
            f"Payment due within {payment_days} days.",
            s_small_grey,
        ))

    # ── FOOTER ───────────────────────────────────────────────────────────────
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER_BLUE, spaceAfter=6))
    story.append(Paragraph(
        f"{agency.agency_name or 'Your Agency'} \u2014 {placement.invoice_number} \u2014 {invoice_date_str}",
        s_footer,
    ))

    doc.build(story)
    return output_path
