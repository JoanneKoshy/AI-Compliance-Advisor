"""Audit trail — logs every compliance analysis request/response for traceability."""
import json
from datetime import datetime
from pathlib import Path
from app.config import settings

AUDIT_LOG_PATH = settings.chroma_persist_dir.parent / "audit_log.jsonl"


def log_analysis(project_description: str, result: dict):
    AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "project_description": project_description,
        "risk_level": result.get("project_profile", {}).get("risk_level"),
        "applicable_regulations": [r["name"] for r in result.get("applicable_regulations", [])],
        "sources_used": [s["document"] for s in result.get("_sources_used", [])],
    }
    with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
