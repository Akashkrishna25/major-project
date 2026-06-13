"""
PDF Report Generation Service
Generates a professional PDF verification report using ReportLab.
"""
import logging, os
from datetime import datetime
from typing import Dict, Any
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from app.core.config import settings

logger = logging.getLogger(__name__)


def generate_report(
    application_id: int,
    applicant_name: str,
    loan_amount: float,
    extracted_info: Dict[str, Any],
    verification_result: Dict[str, Any],
    fraud_result: Dict[str, Any],
) -> str:
    """Generate a PDF report and return its file path."""
    os.makedirs(settings.REPORT_DIR, exist_ok=True)
    filename = f"report_{application_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pdf"
    filepath = os.path.join(settings.REPORT_DIR, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Title"],
                                 fontSize=18, textColor=colors.HexColor("#1e3a5f"),
                                 spaceAfter=6)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"],
                               fontSize=12, textColor=colors.HexColor("#1e3a5f"),
                               spaceBefore=12, spaceAfter=4)
    normal = styles["Normal"]
    small  = ParagraphStyle("Small", parent=normal, fontSize=9)

    def section_header(text):
        return [
            Paragraph(text, h2_style),
            HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1e3a5f")),
            Spacer(1, 6),
        ]

    # Status colour
    status = verification_result.get("status", "pending")
    status_color = {
        "approved": colors.HexColor("#16a34a"),
        "rejected": colors.HexColor("#dc2626"),
        "manual_review": colors.HexColor("#d97706"),
    }.get(status, colors.grey)

    story = []

    # ── Header ─────────────────────────────────────────────────────────
    story.append(Paragraph("SmartVerify – Loan Verification Report", title_style))
    story.append(Paragraph(f"Generated: {datetime.utcnow().strftime('%d %B %Y, %H:%M UTC')}", small))
    story.append(Spacer(1, 12))

    # Status banner
    banner_data = [[
        Paragraph(f"<b>Application #{application_id}</b>", normal),
        Paragraph(f"<b>Status: {status.upper().replace('_',' ')}</b>",
                  ParagraphStyle("Banner", parent=normal, textColor=status_color, fontSize=12)),
    ]]
    banner = Table(banner_data, colWidths=["60%", "40%"])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f4f8")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#1e3a5f")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
    ]))
    story.append(banner)
    story.append(Spacer(1, 16))

    # ── Scores ────────────────────────────────────────────────────────
    story += section_header("Verification Summary")
    score_data = [
        ["Metric", "Value"],
        ["Applicant Name", applicant_name or "N/A"],
        ["Loan Amount Requested", f"₹ {loan_amount:,.2f}"],
        ["Verification Score", f"{verification_result.get('verification_score', 0):.1f} / 100"],
        ["Risk Score", f"{fraud_result.get('risk_score', 0):.1f} / 100"],
        ["Fraud Flag", "⚠ YES" if fraud_result.get("fraud_flag") else "✓ NO"],
    ]
    score_table = Table(score_data, colWidths=["40%", "60%"])
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 12))

    # ── Extracted Information ─────────────────────────────────────────
    story += section_header("Extracted Information")
    fields = [
        ("PAN Number", extracted_info.get("pan_number")),
        ("Aadhaar Number", _mask(extracted_info.get("aadhaar_number"))),
        ("Employer", extracted_info.get("employer_name")),
        ("Monthly Income", f"₹ {extracted_info.get('monthly_income'):,.0f}" if extracted_info.get("monthly_income") else None),
        ("Bank Account", _mask(extracted_info.get("bank_account"))),
        ("Address", extracted_info.get("address")),
        ("Phone", extracted_info.get("phone")),
    ]
    ext_data = [["Field", "Value"]] + [[f, v or "Not extracted"] for f, v in fields if f]
    ext_table = Table(ext_data, colWidths=["35%", "65%"])
    ext_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(ext_table)
    story.append(Spacer(1, 12))

    # ── Verification Checks ───────────────────────────────────────────
    story += section_header("Verification Checks")
    checks = verification_result.get("checks", [])
    if checks:
        check_data = [["Check", "Score", "Passed", "Details"]]
        for c in checks:
            passed = "✓" if c.get("passed") else "✗"
            check_data.append([
                c.get("name", ""),
                f"{c.get('score', 0)*100:.0f}%",
                passed,
                Paragraph(c.get("details", ""), small),
            ])
        chk_table = Table(check_data, colWidths=["28%", "12%", "10%", "50%"])
        chk_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(chk_table)
    story.append(Spacer(1, 12))

    # ── Fraud Analysis ────────────────────────────────────────────────
    story += section_header("Fraud Analysis")
    alerts = fraud_result.get("alerts", [])
    if alerts:
        for alert in alerts:
            story.append(Paragraph(f"⚠ {alert}", ParagraphStyle(
                "Alert", parent=normal, textColor=colors.HexColor("#dc2626"), spaceBefore=3
            )))
    else:
        story.append(Paragraph("✓ No fraud indicators detected.", normal))
    story.append(Spacer(1, 12))

    # ── Recommendation ────────────────────────────────────────────────
    story += section_header("Final Recommendation")
    rec_text = {
        "approved": "This application has been <b>APPROVED</b> based on the verification checks.",
        "rejected": "This application has been <b>REJECTED</b> due to failed verification checks.",
        "manual_review": "This application requires <b>MANUAL REVIEW</b> by a loan officer.",
    }.get(status, "Status unknown.")
    story.append(Paragraph(rec_text, ParagraphStyle(
        "Rec", parent=normal, textColor=status_color, fontSize=11
    )))

    # ── Footer ────────────────────────────────────────────────────────
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph(
        "This report is auto-generated by SmartVerify. "
        "For queries contact your loan officer.",
        ParagraphStyle("Footer", parent=small, textColor=colors.grey, alignment=TA_CENTER)
    ))

    doc.build(story)
    logger.info(f"PDF report saved: {filepath}")
    return filepath


def _mask(value: str, show: int = 4) -> str:
    if not value:
        return "Not extracted"
    if len(value) <= show:
        return value
    return "*" * (len(value) - show) + value[-show:]
