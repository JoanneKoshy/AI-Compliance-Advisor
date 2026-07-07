"""Generates a PDF compliance report from a pipeline result."""
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem

styles = getSampleStyleSheet()

title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], textColor=colors.HexColor("#0f172a"))
heading_style = ParagraphStyle("HeadingStyle", parent=styles["Heading2"], textColor=colors.HexColor("#1e40af"), spaceBefore=14, spaceAfter=6)
body_style = ParagraphStyle("BodyStyle", parent=styles["Normal"], fontSize=10.5, leading=15)

RISK_COLORS = {
    "high": colors.HexColor("#dc2626"),
    "medium": colors.HexColor("#d97706"),
    "low": colors.HexColor("#16a34a"),
}


def _bullet_list(items: list[str]):
    return ListFlowable(
        [ListItem(Paragraph(item, body_style)) for item in items],
        bulletType="bullet",
    )


def generate_pdf_report(result: dict, project_description: str, output_path: str) -> str:
    doc = SimpleDocTemplate(output_path, pagesize=letter, topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    story = []

    story.append(Paragraph("AI Compliance Advisor — Report", title_style))
    story.append(Paragraph(datetime.utcnow().strftime("Generated %Y-%m-%d %H:%M UTC"), body_style))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Project Description", heading_style))
    story.append(Paragraph(project_description, body_style))
    story.append(Spacer(1, 8))

    if result.get("_out_of_scope"):
        story.append(Paragraph("Result: Out of Scope", heading_style))
        story.append(Paragraph(
            "This request is not covered by the current compliance knowledge base. "
            "No regulations were matched, and no analysis was generated to avoid providing "
            "unverified information.", body_style))
        doc.build(story)
        return output_path

    profile = result["project_profile"]
    story.append(Paragraph("Project Profile", heading_style))
    profile_data = [
        ["Industry", profile.get("industry", "N/A")],
        ["AI System Type", profile.get("ai_system_type", "N/A")],
        ["Geography", ", ".join(profile.get("geography", []))],
        ["Data Types", ", ".join(profile.get("data_types", []))],
        ["Automated Decision-Making", str(profile.get("automated_decision_making", False))],
        ["Involves Sensitive Data", str(profile.get("involves_sensitive_data", False))],
    ]
    table = Table(profile_data, colWidths=[2 * inch, 4.3 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e2e8f0")),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)

    risk = profile.get("risk_level", "unknown").lower()
    risk_color = RISK_COLORS.get(risk, colors.grey)
    story.append(Spacer(1, 8))
    risk_para = Paragraph(f'<font color="{risk_color.hexval()}"><b>Risk Level: {risk.upper()}</b></font>', body_style)
    story.append(risk_para)

    story.append(Paragraph("Applicable Regulations", heading_style))
    for reg in result["applicable_regulations"]:
        story.append(Paragraph(f"<b>{reg['name']}</b> — {reg['reason']}", body_style))
        story.append(Spacer(1, 4))

    story.append(Paragraph("Key Obligations", heading_style))
    story.append(_bullet_list(result["compliance_analysis"]["key_obligations"]))

    story.append(Paragraph("Risks Identified", heading_style))
    story.append(_bullet_list(result["compliance_analysis"]["risks_identified"]))

    if result["compliance_analysis"]["gaps"]:
        story.append(Paragraph("Gaps", heading_style))
        story.append(_bullet_list(result["compliance_analysis"]["gaps"]))

    story.append(Paragraph("Recommendations", heading_style))
    story.append(_bullet_list(result["recommendations"]))

    story.append(Paragraph("Sources Referenced", heading_style))
    sources_text = ", ".join(sorted(set(s["document"] for s in result["_sources_used"])))
    story.append(Paragraph(sources_text or "None", body_style))

    doc.build(story)
    return output_path
