"""Reports API — retrieve and download research reports."""
from __future__ import annotations
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.database.repositories import ReportRepository, ResearchProjectRepository, SourceRepository
from app.schemas.research import ReportResponse
from app.services.report_service import ReportService
from app.utils.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/research", tags=["Reports"])


def _report_markdown(project, report, sources) -> str:
    """Use saved synthesis and source records when an older run lacks a writer report."""
    if report.full_markdown and report.full_markdown.strip():
        return report.full_markdown

    title = report.title or project.title or "Research Report"
    sections = [
        f"# Research Report: {title}",
        "> Compiled from the saved synthesis and evidence. The report-writing agent did not run for this research.",
        "",
    ]
    if project.query:
        sections.extend([f"**Research question:** {project.query}", ""])

    fields = [
        ("Executive Summary", report.executive_summary),
        ("Methodology", report.methodology),
        ("Key Findings", report.key_findings),
        ("Evidence Review", report.evidence_section),
        ("Source Comparison", report.source_comparison),
        ("Synthesized Findings", report.discussion),
        ("Limitations", report.limitations),
        ("Conclusion", report.conclusion),
    ]
    for heading, body in fields:
        if body and str(body).strip():
            sections.extend([f"## {heading}", str(body).strip(), ""])

    if sources:
        sections.extend(["## Evidence Sources", ""])
        for index, source in enumerate(sources, 1):
            title_text = source.title or "Untitled source"
            source_link = f"[{title_text}]({source.url})" if source.url else title_text
            details = [source.source_type or "Source"]
            if source.publication_date:
                details.append(str(source.publication_date))
            elif source.publication_year:
                details.append(str(source.publication_year))
            sections.append(f"{index}. {source_link} — {' · '.join(details)}")

    return "\n".join(sections).strip()


@router.get("/{project_id}/report", response_model=ReportResponse,
            summary="Get the research report")
async def get_report(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Verify ownership
    proj_repo = ResearchProjectRepository(db)
    project = await proj_repo.get_by_id(project_id)
    if not project or str(project.user_id) != str(current_user.id):
        raise HTTPException(status_code=404, detail="Project not found.")

    report_repo = ReportRepository(db)
    report = await report_repo.get_by_project(project_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not yet generated.")
    markdown = _report_markdown(
        project, report, await SourceRepository(db).list_by_project(project_id)
    )

    return ReportResponse(
        id=str(report.id),
        project_id=str(report.project_id),
        title=report.title,
        executive_summary=report.executive_summary,
        methodology=report.methodology,
        key_findings=report.key_findings,
        conclusion=report.conclusion,
        full_markdown=markdown,
        pdf_path=report.pdf_path,
        docx_path=report.docx_path,
        created_at=report.created_at,
    )


@router.get("/{project_id}/report/pdf", summary="Download the PDF report")
async def download_pdf(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    proj_repo = ResearchProjectRepository(db)
    project = await proj_repo.get_by_id(project_id)
    if not project or str(project.user_id) != str(current_user.id):
        raise HTTPException(status_code=404, detail="Project not found.")

    report_repo = ReportRepository(db)
    report = await report_repo.get_by_project(project_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not available.")

    markdown = _report_markdown(
        project, report, await SourceRepository(db).list_by_project(project_id)
    )
    if not markdown:
        raise HTTPException(status_code=404, detail="No report content is available for export.")

    # Generate PDF on demand
    svc = ReportService()
    pdf_path = svc.generate_pdf(project_id, markdown, report.title or project.title)
    if not pdf_path:
        raise HTTPException(status_code=500, detail="PDF generation failed. Ensure reportlab is installed.")

    # Save path to DB
    report.pdf_path = pdf_path
    await db.commit()

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"research_report_{project_id[:8]}.pdf",
    )


@router.get("/{project_id}/report/docx", summary="Download the DOCX report")
async def download_docx(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    proj_repo = ResearchProjectRepository(db)
    project = await proj_repo.get_by_id(project_id)
    if not project or str(project.user_id) != str(current_user.id):
        raise HTTPException(status_code=404, detail="Project not found.")

    report_repo = ReportRepository(db)
    report = await report_repo.get_by_project(project_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not available.")

    markdown = _report_markdown(
        project, report, await SourceRepository(db).list_by_project(project_id)
    )
    if not markdown:
        raise HTTPException(status_code=404, detail="No report content is available for export.")

    svc = ReportService()
    docx_path = svc.generate_docx(project_id, markdown, report.title or project.title)
    if not docx_path:
        raise HTTPException(status_code=500, detail="DOCX generation failed. Ensure python-docx is installed.")

    report.docx_path = docx_path
    await db.commit()

    return FileResponse(
        path=docx_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"research_report_{project_id[:8]}.docx",
    )
