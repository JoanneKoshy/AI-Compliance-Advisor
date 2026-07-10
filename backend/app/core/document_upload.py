"""Handles on-demand document upload: saves the PDF, updates metadata CSV, ingests it immediately."""
import pandas as pd
from pathlib import Path
from app.config import settings
from app.models.schemas import DocumentMetadata
from app.rag.ingest import ingest_single_document
from app.rag.hybrid_retriever import reset_corpus_cache


def _slugify_folder(document_name: str) -> str:
    return document_name.lower().replace(" ", "_").replace("-", "_")


def upload_document(
    file_bytes: bytes,
    original_filename: str,
    document_name: str,
    country_region: str,
    authority: str,
    category: str,
    industry: str,
    year: int,
) -> dict:
    folder = _slugify_folder(document_name)
    filename = original_filename if original_filename.lower().endswith(".pdf") else original_filename + ".pdf"

    target_dir = settings.raw_documents_dir / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = target_dir / filename

    with open(pdf_path, "wb") as f:
        f.write(file_bytes)

    doc = DocumentMetadata(
        **{
            "Document Name": document_name,
            "Folder": folder,
            "Country/Region": country_region,
            "Authority": authority,
            "Category": category,
            "Industry": industry,
            "Year": year,
            "Filename": filename,
        }
    )

    chunk_count = ingest_single_document(pdf_path, doc)

    if chunk_count == 0:
        pdf_path.unlink(missing_ok=True)
        return {
            "success": False,
            "message": "No extractable text found in this PDF (it may be a scanned image). Upload rejected.",
            "chunks_created": 0,
        }

    df = pd.read_csv(settings.metadata_csv_path)
    new_row = {
        "Document Name": document_name,
        "Folder": folder,
        "Country/Region": country_region,
        "Authority": authority,
        "Category": category,
        "Industry": industry,
        "Year": year,
        "Filename": filename,
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_csv(settings.metadata_csv_path, index=False)

    reset_corpus_cache()

    return {
        "success": True,
        "message": f"Document '{document_name}' ingested successfully.",
        "chunks_created": chunk_count,
        "document_name": document_name,
    }
