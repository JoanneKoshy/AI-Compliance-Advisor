from pydantic import BaseModel, Field
from typing import Optional, List

class DocumentMetadata(BaseModel):
    """Mirrors one row of legal_documents_metadata.csv"""
    document_name: str = Field(alias="Document Name")
    folder: str = Field(alias="Folder")
    country_region: str = Field(alias="Country/Region")
    authority: str = Field(alias="Authority")
    category: str = Field(alias="Category")
    industry: str = Field(alias="Industry")
    year: int = Field(alias="Year")
    filename: str = Field(alias="Filename")

    class Config:
        populate_by_name = True


class ChunkMetadata(BaseModel):
    """Metadata attached to every chunk stored in Chroma"""
    document_name: str
    folder: str
    country_region: str
    authority: str
    category: str
    industry: str
    year: int
    filename: str
    chunk_index: int
    source_path: str


class IngestResult(BaseModel):
    total_documents_expected: int
    documents_found: int
    documents_missing: List[str]
    total_chunks_created: int