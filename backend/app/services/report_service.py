"""
Report generation service — creates PDF and DOCX reports.
Uses ReportLab for PDF and python-docx for Word documents.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class ReportService:
    """Generates PDF and DOCX reports from research data."""

    def __init__(self):
        self.reports_dir = Path(settings.reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate_pdf(self, project_id: str, markdown_content: str, title: str) -> Optional[str]:
        """Generate a PDF report using ReportLab."""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.lib.units import mm
            from reportlab.platypus import (
                HRFlowable,
                PageBreak,
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )

            pdf_path = self.reports_dir / f"report_{project_id[:8]}.pdf"
            doc = SimpleDocTemplate(
                str(pdf_path),
                pagesize=A4,
                rightMargin=20 * mm,
                leftMargin=20 * mm,
                topMargin=25 * mm,
                bottomMargin=20 * mm,
            )

            styles = getSampleStyleSheet()
            story = []

            # Custom styles
            h1_style = ParagraphStyle(
                "CustomH1",
                parent=styles["Heading1"],
                fontSize=18,
                spaceAfter=12,
                textColor=colors.HexColor("#1e3a5f"),
            )
            h2_style = ParagraphStyle(
                "CustomH2",
                parent=styles["Heading2"],
                fontSize=14,
                spaceBefore=12,
                spaceAfter=8,
                textColor=colors.HexColor("#2d5986"),
            )
            body_style = ParagraphStyle(
                "CustomBody",
                parent=styles["BodyText"],
                fontSize=10,
                leading=14,
                spaceAfter=6,
            )

            # Parse markdown into ReportLab elements
            lines = markdown_content.split("\n")
            for line in lines:
                line = line.strip()
                if not line:
                    story.append(Spacer(1, 4))
                    continue
                if line.startswith("# "):
                    story.append(Paragraph(line[2:], h1_style))
                    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1e3a5f")))
                elif line.startswith("## "):
                    story.append(Paragraph(line[3:], h2_style))
                elif line.startswith("### "):
                    story.append(Paragraph(f"<b>{line[4:]}</b>", body_style))
                elif line.startswith("---"):
                    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
                    story.append(Spacer(1, 6))
                elif line.startswith("- ") or line.startswith("* "):
                    content = line[2:].replace("**", "<b>", 1).replace("**", "</b>", 1)
                    story.append(Paragraph(f"• {content}", body_style))
                elif line.startswith("> "):
                    quote_style = ParagraphStyle(
                        "Quote",
                        parent=body_style,
                        leftIndent=20,
                        textColor=colors.HexColor("#555555"),
                        fontSize=9,
                    )
                    story.append(Paragraph(line[2:], quote_style))
                else:
                    # Replace markdown bold with ReportLab tags
                    content = line.replace("**", "<b>", 1).replace("**", "</b>", 1)
                    story.append(Paragraph(content, body_style))

            doc.build(story)
            logger.info("PDF generated: %s", pdf_path)
            return str(pdf_path)

        except ImportError:
            logger.error("reportlab not installed. Cannot generate PDF.")
            return None
        except Exception as exc:
            logger.error("PDF generation failed: %s", exc, exc_info=True)
            return None

    def generate_docx(self, project_id: str, markdown_content: str, title: str) -> Optional[str]:
        """Generate a DOCX report using python-docx."""
        try:
            from docx import Document
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.shared import Inches, Pt, RGBColor

            docx_path = self.reports_dir / f"report_{project_id[:8]}.docx"
            doc = Document()

            # Set margins
            for section in doc.sections:
                section.top_margin = Inches(1)
                section.bottom_margin = Inches(1)
                section.left_margin = Inches(1.25)
                section.right_margin = Inches(1.25)

            # Parse markdown
            lines = markdown_content.split("\n")
            for line in lines:
                line_stripped = line.strip()
                if not line_stripped:
                    doc.add_paragraph("")
                    continue

                if line_stripped.startswith("# "):
                    p = doc.add_heading(line_stripped[2:], level=0)
                    p.runs[0].font.color.rgb = RGBColor(0x1e, 0x3a, 0x5f)
                elif line_stripped.startswith("## "):
                    p = doc.add_heading(line_stripped[3:], level=1)
                elif line_stripped.startswith("### "):
                    p = doc.add_heading(line_stripped[4:], level=2)
                elif line_stripped.startswith("---"):
                    doc.add_paragraph("─" * 50)
                elif line_stripped.startswith(("- ", "* ")):
                    p = doc.add_paragraph(style="List Bullet")
                    p.add_run(line_stripped[2:])
                elif line_stripped.startswith("> "):
                    p = doc.add_paragraph(line_stripped[2:])
                    p.style.font.italic = True
                else:
                    doc.add_paragraph(line_stripped)

            # Footer
            section = doc.sections[0]
            footer = section.footer
            footer_para = footer.paragraphs[0]
            footer_para.text = (
                f"Generated by Multi-Agent Research Assistant | {datetime.utcnow().strftime('%Y-%m-%d')}"
            )
            footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            doc.save(str(docx_path))
            logger.info("DOCX generated: %s", docx_path)
            return str(docx_path)

        except ImportError:
            logger.error("python-docx not installed. Cannot generate DOCX.")
            return None
        except Exception as exc:
            logger.error("DOCX generation failed: %s", exc, exc_info=True)
            return None
