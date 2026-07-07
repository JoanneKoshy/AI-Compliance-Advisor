from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # -> backend/

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Azure OpenAI
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"
    azure_embedding_deployment: str = ""
    azure_chat_deployment: str = ""

    # Paths
    raw_documents_dir: Path = BASE_DIR / "data" / "raw_documents"
    metadata_csv_path: Path = BASE_DIR / "data" / "metadata" / "legal_documents_metadata.csv"
    chroma_persist_dir: Path = BASE_DIR / "data" / "processed" / "chroma_db"

    # Chunking
    chunk_size: int = 800
    chunk_overlap: int = 150

    # Chroma
    chroma_collection_name: str = "legal_knowledge_base"

settings = Settings()
