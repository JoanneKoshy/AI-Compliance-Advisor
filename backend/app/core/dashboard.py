"""Computes dashboard statistics from the audit log and knowledge base."""
import json
from collections import Counter
from app.config import settings
from app.core.knowledge_base import list_laws

AUDIT_LOG_PATH = settings.chroma_persist_dir.parent / "audit_log.jsonl"


def _read_audit_log() -> list[dict]:
    if not AUDIT_LOG_PATH.exists():
        return []
    entries = []
    with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return entries


def get_dashboard_stats() -> dict:
    entries = _read_audit_log()
    laws = list_laws()

    total_assessments = len(entries)
    risk_counts = Counter(e.get("risk_level", "unknown") for e in entries)

    # Recent assessments — last 5, most recent first
    recent = sorted(entries, key=lambda e: e.get("timestamp", ""), reverse=True)[:5]
    recent_assessments = [
        {
            "timestamp": e.get("timestamp"),
            "project_description": (e.get("project_description", "")[:100] + "...")
                if len(e.get("project_description", "")) > 100 else e.get("project_description", ""),
            "risk_level": e.get("risk_level"),
            "applicable_regulations": e.get("applicable_regulations", []),
        }
        for e in recent
    ]

    # Recent regulation "updates" — using year as a proxy, most recently dated regulations
    recent_regulations = sorted(laws, key=lambda l: l.get("year", 0), reverse=True)[:5]

    return {
        "total_assessments": total_assessments,
        "risk_breakdown": {
            "high": risk_counts.get("high", 0),
            "medium": risk_counts.get("medium", 0),
            "low": risk_counts.get("low", 0),
        },
        "regulations_covered": len(laws),
        "recent_assessments": recent_assessments,
        "recent_regulation_updates": [
            {
                "document_name": r["document_name"],
                "country_region": r["country_region"],
                "category": r["category"],
                "year": r["year"],
            }
            for r in recent_regulations
        ],
    }
