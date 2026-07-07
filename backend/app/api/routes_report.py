from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.api.routes_project import get_report_store
from app.models.schemas import ComplianceReport
from app.reports.pdf_generator import generate_pdf

router = APIRouter(prefix="/report", tags=["report"])


@router.get("/{report_id}", response_model=ComplianceReport)
async def get_report(report_id: str) -> ComplianceReport:
    store = get_report_store()
    if report_id not in store:
        raise HTTPException(status_code=404, detail="Report not found")
    return store[report_id]


@router.get("/{report_id}/pdf")
async def download_report_pdf(report_id: str) -> Response:
    store = get_report_store()
    if report_id not in store:
        raise HTTPException(status_code=404, detail="Report not found")

    report = store[report_id]
    pdf_path = Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "reports" / f"{report_id}.pdf"

    if pdf_path.exists():
        pdf_bytes = pdf_path.read_bytes()
    else:
        pdf_bytes = generate_pdf(report)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="compliance-report-{report_id[:8]}.pdf"'},
    )
