from pathlib import Path

from fastapi import APIRouter, File, UploadFile

from app.config import settings
from app.models.schemas import DocumentUploadResponse
from app.rag.ingest import ingest_directory
from app.utils.logger import get_logger

router = APIRouter(prefix="/documents", tags=["documents"])
logger = get_logger(__name__)


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    settings.raw_documents_dir.mkdir(parents=True, exist_ok=True)
    dest = settings.raw_documents_dir / file.filename

    content = await file.read()
    dest.write_bytes(content)
    logger.info("Uploaded document: %s", file.filename)

    return DocumentUploadResponse(
        filename=file.filename,
        status="uploaded",
        message=f"Saved to {dest}",
    )


@router.post("/ingest")
async def trigger_ingest() -> dict:
    result = ingest_directory()
    return {"status": "completed", **result}
