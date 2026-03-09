# reports/pdf_reporter.py  — NEW v3
"""
Generates a professional PDF report using ReportLab.
Includes: cover page, file info, risk gauge, metadata table, findings table.
"""

import os
from datetime import datetime

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm, cm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                     TableStyle, HRFlowable, PageBreak, KeepTogether)
    from reportlab.graphics.shapes import Drawing, Rect, String, Circle
    from reportlab.graphics import renderPDF
    REPORTLAB = True
except ImportError:
    REPORTLAB = False

# Color palette matching the app
C_BG        = colors.HexColor("#0d1117")
C_PANEL     = colors.HexColor("#161b22")
C_HEADER    = colors.HexColor("#1c2128")
C_BLUE      = colors.HexColor("#58a6ff")
C_GREEN     = colors.HexColor("#3fb950")
C_YELLOW    = colors.HexColor("#d29922")
C_RED       = colors.HexColor("#f85149")
C_TEXT      = colors.HexColor("#e6edf3")
C_DIM       = colors.HexColor("#7d8590")
C_WHITE     = colors.white
C_BLACK     = colors.black

RISK_COLORS = {"Low": C_GREEN, "Medium": C_YELLOW, "High": C_RED}
SEV_COLORS  = {"info": C_BLUE, "warning": C_YELLOW, "critical": C_RED}


def export_pdf(output_path: str, file_info, analysis, risk) -> bool:
    if not REPORTLAB:
        print("ReportLab not installed. pip install reportlab")
        return False
    try:
        doc = SimpleDocTemplate(
            output_path, pagesize=A4,
            rightMargin=20*mm, leftMargin=20*mm,
            topMargin=20*mm, bottomMargin=20*mm,
            title="DV Inspector Report",
            author="DV Inspector v3",
        )
        styles = _get_styles()
        story = []

        # ── Cover / Header ─────────────────────────────────────────────────
        story.append(_cover_block(file_info, risk, styles))
        story.append(Spacer(1, 8*mm))

        # ── File Information ───────────────────────────────────────────────
        story.append(Paragraph("FILE INFORMATION", styles["section_title"]))
        story.append(HRFlowable(width="100%", thickness=1, color=C_BLUE, spaceAfter=4))
        file_data = [
            ["Field", "Value"],
            ["File Name",   file_info.name],
            ["Full Path",   file_info.path[:80] + ("..." if len(file_info.path)>80 else "")],
            ["Extension",   file_info.extension],
            ["File Size",   f"{file_info.size_human} ({file_info.size_bytes:,} bytes)"],
            ["MIME Type",   file_info.mime_type],
            ["Created",     file_info.created],
            ["Modified",    file_info.modified],
            ["SHA-256",     file_info.sha256[:40]+"..."],
            ["MD5",         file_info.md5],
        ]
        story.append(_dark_table(file_data, col_widths=[45*mm, 125*mm]))
        story.append(Spacer(1, 6*mm))

        # ── Risk Assessment ────────────────────────────────────────────────
        story.append(Paragraph("RISK ASSESSMENT", styles["section_title"]))
        story.append(HRFlowable(width="100%", thickness=1, color=C_BLUE, spaceAfter=4))
        rc = RISK_COLORS.get(risk.level, C_DIM)
        risk_data = [
            ["Risk Level", "Score", "Summary"],
            [risk.level, f"{risk.score}/100", risk.summary],
        ]
        story.append(_dark_table(risk_data, col_widths=[40*mm, 30*mm, 100*mm],
                                  highlight_row=1, highlight_color=rc))

        if risk.triggered_rules:
            story.append(Spacer(1, 3*mm))
            story.append(Paragraph("Risk Factors Triggered:", styles["field_label"]))
            for rule in risk.triggered_rules:
                story.append(Paragraph(f"  • {rule}", styles["body_dim"]))
        story.append(Spacer(1, 6*mm))

        # ── Analysis Summary ───────────────────────────────────────────────
        story.append(Paragraph("ANALYSIS SUMMARY", styles["section_title"]))
        story.append(HRFlowable(width="100%", thickness=1, color=C_BLUE, spaceAfter=4))
        def yesno(val):
            if isinstance(val, bool): return ("✓ Yes" if val else "✗ No")
            return str(val)
        summary_data = [
            ["Check", "Result", "Check", "Result"],
            ["Metadata Found",    yesno(analysis.has_metadata),
             "Hidden Text",       yesno(analysis.has_hidden_text)],
            ["Comments Found",    yesno(analysis.has_comments),
             "Scripts Found",     yesno(analysis.has_scripts)],
            ["Revisions Found",   yesno(analysis.has_revisions),
             "External Links",    yesno(analysis.has_external_links)],
            ["Embedded Images",   str(analysis.embedded_images_count),
             "Embedded Objects",  str(analysis.embedded_objects_count)],
            ["Sensitive Keywords",str(analysis.sensitive_keywords_count),
             "File Type",         analysis.file_type.upper()],
        ]
        story.append(_dark_table(summary_data, col_widths=[50*mm, 25*mm, 50*mm, 25*mm]))
        story.append(Spacer(1, 6*mm))

        # ── Metadata ──────────────────────────────────────────────────────
        if analysis.metadata:
            story.append(Paragraph("METADATA EXTRACTED", styles["section_title"]))
            story.append(HRFlowable(width="100%", thickness=1, color=C_BLUE, spaceAfter=4))
            meta_data = [["Field", "Value"]]
            for k, v in analysis.metadata.items():
                val_str = str(v)[:120]
                meta_data.append([str(k)[:40], val_str])
            story.append(_dark_table(meta_data, col_widths=[55*mm, 115*mm]))
            story.append(Spacer(1, 6*mm))

        # ── Findings ──────────────────────────────────────────────────────
        if analysis.findings:
            story.append(PageBreak())
            story.append(Paragraph(f"FINDINGS  ({len(analysis.findings)} total)",
                                   styles["section_title"]))
            story.append(HRFlowable(width="100%", thickness=1, color=C_BLUE, spaceAfter=4))

            # Group by category
            cats = {}
            for f in analysis.findings: cats.setdefault(f.category, []).append(f)

            for cat, findings in cats.items():
                story.append(Spacer(1, 3*mm))
                story.append(Paragraph(f"[ {cat.upper()} ]", styles["cat_title"]))
                rows = [["SEV", "FINDING", "LOCATION"]]
                for f in findings:
                    rows.append([
                        f.severity.upper(),
                        f.title[:80] + ("..." if len(f.title)>80 else ""),
                        (f.location or "")[:40]
                    ])
                tbl = _dark_table(rows, col_widths=[18*mm, 120*mm, 32*mm])
                story.append(tbl)

        # ── Footer note ────────────────────────────────────────────────────
        story.append(Spacer(1, 10*mm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_DIM))
        story.append(Spacer(1, 2*mm))
        story.append(Paragraph(
            f"Generated by DV Inspector v3  |  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  "
            f"For informational and security auditing purposes only.",
            styles["footer"]
        ))

        doc.build(story)
        return True

    except Exception as e:
        print(f"PDF export error: {e}")
        return False


def _get_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20,
                                 textColor=C_BLUE, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=10,
                                    textColor=C_DIM, spaceAfter=2),
        "section_title": ParagraphStyle("section_title", fontName="Helvetica-Bold",
                                         fontSize=11, textColor=C_BLUE, spaceBefore=4, spaceAfter=2),
        "cat_title": ParagraphStyle("cat_title", fontName="Helvetica-Bold",
                                     fontSize=9, textColor=C_YELLOW, spaceBefore=2, spaceAfter=1),
        "field_label": ParagraphStyle("field_label", fontName="Helvetica-Bold",
                                       fontSize=9, textColor=C_DIM),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9, textColor=C_TEXT),
        "body_dim": ParagraphStyle("body_dim", fontName="Helvetica", fontSize=8, textColor=C_DIM),
        "footer": ParagraphStyle("footer", fontName="Helvetica", fontSize=7,
                                  textColor=C_DIM, alignment=TA_CENTER),
        "risk_high": ParagraphStyle("risk_high", fontName="Helvetica-Bold",
                                     fontSize=16, textColor=C_RED, alignment=TA_CENTER),
        "risk_medium": ParagraphStyle("risk_medium", fontName="Helvetica-Bold",
                                       fontSize=16, textColor=C_YELLOW, alignment=TA_CENTER),
        "risk_low": ParagraphStyle("risk_low", fontName="Helvetica-Bold",
                                    fontSize=16, textColor=C_GREEN, alignment=TA_CENTER),
    }


def _cover_block(file_info, risk, styles):
    """Creates the report header block as a table."""
    rc = RISK_COLORS.get(risk.level, C_DIM)
    data = [[
        Paragraph("⚡ DV INSPECTOR", ParagraphStyle("h", fontName="Helvetica-Bold",
                   fontSize=18, textColor=C_BLUE)),
        Paragraph(f'<font color="#f85149"><b>{risk.level.upper()} RISK</b></font>'
                  if risk.level=="High" else
                  f'<font color="#d29922"><b>{risk.level.upper()} RISK</b></font>'
                  if risk.level=="Medium" else
                  f'<font color="#3fb950"><b>{risk.level.upper()} RISK</b></font>',
                  ParagraphStyle("rh", fontName="Helvetica-Bold", fontSize=18, alignment=TA_RIGHT))
    ],[
        Paragraph(f"File Analysis Report  |  {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                  ParagraphStyle("sh", fontName="Helvetica", fontSize=9, textColor=C_DIM)),
        Paragraph(f"Score: {risk.score}/100",
                  ParagraphStyle("sc", fontName="Helvetica-Bold", fontSize=9,
                                  textColor=rc, alignment=TA_RIGHT))
    ],[
        Paragraph(f"📄 {file_info.name}",
                  ParagraphStyle("fn", fontName="Helvetica-Bold", fontSize=10, textColor=C_TEXT)),
        Paragraph(f"{file_info.size_human}  |  {file_info.extension.upper()}",
                  ParagraphStyle("fs", fontName="Helvetica", fontSize=9,
                                  textColor=C_DIM, alignment=TA_RIGHT))
    ]]
    tbl = Table(data, colWidths=[110*mm, 60*mm])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), C_PANEL),
        ('ROWBACKGROUNDS', (0,0), (-1,-1), [C_PANEL, C_HEADER, C_PANEL]),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('LINEBELOW', (0,2), (-1,2), 2, C_BLUE),
    ]))
    return tbl


def _dark_table(data, col_widths=None, highlight_row=None, highlight_color=None):
    """Creates a styled dark table."""
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    style = [
        ('BACKGROUND',  (0,0), (-1,0),  C_HEADER),
        ('TEXTCOLOR',   (0,0), (-1,0),  C_BLUE),
        ('FONTNAME',    (0,0), (-1,0),  'Helvetica-Bold'),
        ('FONTSIZE',    (0,0), (-1,-1), 8),
        ('BACKGROUND',  (0,1), (-1,-1), C_PANEL),
        ('TEXTCOLOR',   (0,1), (-1,-1), C_TEXT),
        ('FONTNAME',    (0,1), (-1,-1), 'Helvetica'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1), [C_PANEL, C_BG]),
        ('GRID',        (0,0), (-1,-1), 0.3, colors.HexColor("#30363d")),
        ('TOPPADDING',  (0,0), (-1,-1), 4),
        ('BOTTOMPADDING',(0,0),(-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING',(0,0), (-1,-1), 6),
        ('VALIGN',      (0,0), (-1,-1), 'TOP'),
        ('WORDWRAP',    (0,0), (-1,-1), True),
    ]
    if highlight_row is not None and highlight_color:
        style.append(('BACKGROUND', (0,highlight_row), (0,highlight_row), highlight_color))
        style.append(('TEXTCOLOR',  (0,highlight_row), (0,highlight_row), C_BLACK))
        style.append(('FONTNAME',   (0,highlight_row), (0,highlight_row), 'Helvetica-Bold'))
    tbl.setStyle(TableStyle(style))
    return tbl
