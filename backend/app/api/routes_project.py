import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.core.advisor import generate_recommendations
from app.core.applicability_engine import evaluate_applicability
from app.core.profile_extractor import extract_profile
from app.core.reasoning_engine import reason_over_evidence
from app.models.schemas import AnalyzeProjectRequest, ComplianceReport
from app.rag.hybrid_retriever import retrieve
from app.reports.pdf_generator import generate_pdf
from app.utils.audit_trail import AuditTrail

router = APIRouter(prefix="/analyze-project", tags=["project"])

_reports: dict[str, ComplianceReport] = {}


def get_report_store() -> dict[str, ComplianceReport]:
    return _reports


@router.post("", response_model=ComplianceReport)
async def analyze_project(request: AnalyzeProjectRequest) -> ComplianceReport:
    audit = AuditTrail()
    audit.log("analysis_started", request.name)

    profile = extract_profile(
        name=request.name,
        description=request.description,
        industry=request.industry,
        regions=request.regions,
        data_types=request.data_types,
        uses_ai=request.uses_ai,
        processes_personal_data=request.processes_personal_data,
        deployment_context=request.deployment_context,
    )
    audit.log("profile_extracted", profile.name)

    regulations = evaluate_applicability(profile)
    audit.log("applicability_evaluated", f"{len(regulations)} regulations")

    reg_ids = [r.regulation_id for r in regulations]
    query = f"{profile.description} {' '.join(profile.data_types)} compliance obligations"
    chunks = retrieve(query, top_k=10, regulation_ids=reg_ids or None, regions=profile.regions or None)
    audit.log("evidence_retrieved", f"{len(chunks)} chunks")

    summary = reason_over_evidence(profile, regulations, chunks)
    recommendations = generate_recommendations(profile, regulations)
    audit.log("recommendations_generated", f"{len(recommendations)} items")

    report_id = str(uuid.uuid4())
    report = ComplianceReport(
        id=report_id,
        project=profile,
        applicable_regulations=regulations,
        recommendations=recommendations,
        retrieved_evidence=chunks,
        summary=summary,
        audit_trail=audit.entries(),
    )

    _reports[report_id] = report

    pdf_dir = Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "reports"
    generate_pdf(report, pdf_dir / f"{report_id}.pdf")
    audit.log("analysis_completed", report_id)

    return report
