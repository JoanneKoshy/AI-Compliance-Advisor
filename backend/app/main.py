from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path
from typing import Optional
import uuid

from app.core.pipeline import run_pipeline
from app.core.knowledge_base import list_laws, get_law_summary, ask_about_law, get_filter_options
from app.core.dashboard import get_dashboard_stats
from app.core.document_upload import upload_document
from app.reports.pdf_generator import generate_pdf_report
from app.config import settings

app = FastAPI(title="AI Compliance Advisor", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REPORTS_DIR = settings.chroma_persist_dir.parent / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


class ProjectRequest(BaseModel):
    project_description: str


class QuestionRequest(BaseModel):
    question: str


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(request: ProjectRequest):
    return run_pipeline(request.project_description)


@app.post("/analyze/pdf")
async def analyze_pdf(request: ProjectRequest):
    result = run_pipeline(request.project_description)
    filename = f"report_{uuid.uuid4().hex[:8]}.pdf"
    output_path = str(REPORTS_DIR / filename)
    generate_pdf_report(result, request.project_description, output_path)
    return FileResponse(output_path, media_type="application/pdf", filename="compliance_report.pdf")


@app.get("/laws")
async def get_laws(
    keyword: Optional[str] = None,
    country: Optional[str] = None,
    industry: Optional[str] = None,
    category: Optional[str] = None,
    ai_capability: Optional[str] = None,
):
    return list_laws(keyword=keyword, country=country, industry=industry, category=category, ai_capability=ai_capability)


@app.get("/laws/filter-options")
async def filter_options():
    return get_filter_options()


@app.get("/laws/{document_name}/summary")
async def law_summary(document_name: str):
    return get_law_summary(document_name)


@app.post("/laws/{document_name}/ask")
async def law_ask(document_name: str, request: QuestionRequest):
    return ask_about_law(document_name, request.question)


@app.get("/dashboard")
async def dashboard():
    return get_dashboard_stats()


@app.post("/documents/upload")
async def upload(
    file: UploadFile = File(...),
    document_name: str = Form(...),
    country_region: str = Form(...),
    authority: str = Form(...),
    category: str = Form(...),
    industry: str = Form(...),
    year: int = Form(...),
):
    file_bytes = await file.read()
    result = upload_document(
        file_bytes=file_bytes,
        original_filename=file.filename,
        document_name=document_name,
        country_region=country_region,
        authority=authority,
        category=category,
        industry=industry,
        year=year,
    )
    return result
