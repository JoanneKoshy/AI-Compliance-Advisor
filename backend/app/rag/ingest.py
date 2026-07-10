import pandas as pd
from pathlib import Path
from pypdf import PdfReader
import tiktoken
import chromadb
from openai import AzureOpenAI

from app.config import settings
from app.models.schemas import DocumentMetadata, IngestResult

encoding = tiktoken.get_encoding("cl100k_base")

azure_client = AzureOpenAI(
    api_key=settings.azure_openai_api_key,
    api_version=settings.azure_openai_api_version,
    azure_endpoint=settings.azure_openai_endpoint,
)

chroma_client = chromadb.PersistentClient(path=str(settings.chroma_persist_dir))
collection = chroma_client.get_or_create_collection(name=settings.chroma_collection_name)


def load_metadata() -> list[DocumentMetadata]:
    df = pd.read_csv(settings.metadata_csv_path)
    return [DocumentMetadata(**row) for row in df.to_dict(orient="records")]


def extract_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    text = ""
    for page in reader.pages:
        page_text = page.extract_text() or ""
        text += page_text + "\n"
    return text


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    tokens = encoding.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunks.append(encoding.decode(chunk_tokens))
        start += chunk_size - overlap
    return chunks


def embed_text(text: str) -> list[float]:
    response = azure_client.embeddings.create(
        model=settings.azure_embedding_deployment,
        input=text,
    )
    return response.data[0].embedding


def ingest_single_document(pdf_path: Path, doc: DocumentMetadata) -> int:
    """
    Ingests ONE document into Chroma. Returns number of chunks created.
    Reused by both the full batch ingest and the on-demand upload endpoint.
    """
    text = extract_text(pdf_path)
    if not text.strip():
        return 0

    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)

    ids, embeddings, documents, metadatas = [], [], [], []
    for i, chunk in enumerate(chunks):
        chunk_id = f"{doc.folder}_{doc.filename}_{i}"
        embedding = embed_text(chunk)

        ids.append(chunk_id)
        embeddings.append(embedding)
        documents.append(chunk)
        metadatas.append({
            "document_name": doc.document_name,
            "folder": doc.folder,
            "country_region": doc.country_region,
            "authority": doc.authority,
            "category": doc.category,
            "industry": doc.industry,
            "year": doc.year,
            "filename": doc.filename,
            "chunk_index": i,
            "source_path": str(pdf_path),
        })

    collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
    return len(chunks)


def run_ingest() -> IngestResult:
    metadata_rows = load_metadata()
    documents_found = 0
    documents_missing = []
    total_chunks = 0

    for doc in metadata_rows:
        pdf_path = settings.raw_documents_dir / doc.folder / doc.filename

        if not pdf_path.exists():
            documents_missing.append(str(pdf_path))
            continue

        documents_found += 1
        print(f"Processing: {doc.document_name} ({pdf_path.name})")

        chunk_count = ingest_single_document(pdf_path, doc)
        if chunk_count == 0:
            print(f"  WARNING: no extractable text in {pdf_path.name} (likely scanned image PDF)")
            continue

        total_chunks += chunk_count
        print(f"  -> {chunk_count} chunks embedded and stored")

    result = IngestResult(
        total_documents_expected=len(metadata_rows),
        documents_found=documents_found,
        documents_missing=documents_missing,
        total_chunks_created=total_chunks,
    )
    print("\n--- Ingest Summary ---")
    print(result.model_dump_json(indent=2))
    return result


if __name__ == "__main__":
    run_ingest()
