"""Knowledge Base browser — list/search laws, summarize a law, and answer questions grounded to one law."""
import json
from openai import AzureOpenAI
from app.config import settings
from app.rag.ingest import collection
from app.rag.hybrid_retriever import retrieve_hybrid

client = AzureOpenAI(
    api_key=settings.azure_openai_api_key,
    api_version=settings.azure_openai_api_version,
    azure_endpoint=settings.azure_openai_endpoint,
)

_summary_cache: dict[str, dict] = {}

SUMMARY_PROMPT = """You are summarizing a legal/regulatory document for a compliance dashboard.
You are given excerpts from ONE document. Using ONLY the excerpts provided, produce a summary.

Respond ONLY in valid JSON, no markdown fences, with this structure:
{
  "overview": "2-3 sentence plain-English overview of what this document is and who it applies to",
  "articles": ["short description of an important article/clause, cite article number if visible", "..."],
  "key_obligations": ["concrete obligation an organization must follow", "..."],
  "risk_categories": ["a category of risk this regulation addresses, e.g. 'Data breach exposure', 'Automated decision-making harm'", "..."],
  "penalties": ["penalty or consequence mentioned, if any"]
}
Do not invent content not present in the excerpts. If excerpts are limited, keep the summary concise rather than guessing.
If no penalties are mentioned in the excerpts, return an empty list for "penalties".
"""

ASK_PROMPT = """You are a legal Q&A assistant scoped to ONE regulatory document. You are given excerpts
from that document and a user question.

CRITICAL RULES:
1. Answer ONLY using the provided excerpts. Do not use outside/general knowledge.
2. If the excerpts do not contain enough information to answer, say so explicitly rather than guessing.
3. Be concise and direct.

Respond ONLY in valid JSON, no markdown fences:
{
  "answer": "...",
  "answer_found_in_document": true or false
}
"""

# Rule-based AI capability tagging — derived from category/document name/authority,
# no LLM call needed. Same pattern as the rules engine.
CAPABILITY_KEYWORDS = {
    "facial recognition": ["biometric", "facial"],
    "biometric verification": ["biometric"],
    "credit scoring": ["credit", "financial", "fintech"],
    "hiring / hr screening": ["hiring", "recruitment", "hr", "employment"],
    "automated decision-making": ["ai regulation", "ai act", "automated", "decision"],
    "cybersecurity": ["cyber", "security", "nis2"],
    "ai risk management": ["risk management", "rmf", "ai security", "ai guidance", "ai principles"],
    "data governance": ["data governance", "data act"],
    "general privacy / data protection": ["privacy", "data protection", "pdpl", "dpdp", "gdpr", "bdsg"],
}


def determine_ai_capabilities(document_name: str, category: str, authority: str) -> list[str]:
    text = f"{document_name} {category} {authority}".lower()
    tags = []
    for tag, keywords in CAPABILITY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            tags.append(tag)
    return tags or ["general / uncategorized"]


def _get_all_metadata() -> list[dict]:
    data = collection.get(include=["metadatas"])
    seen = {}
    for meta in data["metadatas"]:
        name = meta["document_name"]
        if name not in seen:
            capabilities = determine_ai_capabilities(name, meta["category"], meta["authority"])
            seen[name] = {
                "document_name": name,
                "country_region": meta["country_region"],
                "category": meta["category"],
                "authority": meta["authority"],
                "industry": meta["industry"],
                "year": meta["year"],
                "ai_capabilities": capabilities,
            }
    return list(seen.values())


def list_laws(
    keyword: str | None = None,
    country: str | None = None,
    industry: str | None = None,
    category: str | None = None,
    ai_capability: str | None = None,
) -> list[dict]:
    laws = _get_all_metadata()

    if country:
        laws = [l for l in laws if l["country_region"].lower() == country.lower()]
    if industry:
        laws = [l for l in laws if industry.lower() in l["industry"].lower()]
    if category:
        laws = [l for l in laws if l["category"].lower() == category.lower()]
    if ai_capability:
        laws = [l for l in laws if ai_capability.lower() in [c.lower() for c in l["ai_capabilities"]]]
    if keyword:
        kw = keyword.lower()
        laws = [
            l for l in laws
            if kw in l["document_name"].lower()
            or kw in l["authority"].lower()
            or kw in l["category"].lower()
            or kw in l["industry"].lower()
            or kw in l["country_region"].lower()
            or any(kw in c.lower() for c in l["ai_capabilities"])
        ]

    return sorted(laws, key=lambda d: d["document_name"])


def get_filter_options() -> dict:
    laws = _get_all_metadata()
    all_capabilities = set()
    for l in laws:
        all_capabilities.update(l["ai_capabilities"])
    return {
        "countries": sorted(set(l["country_region"] for l in laws)),
        "industries": sorted(set(l["industry"] for l in laws)),
        "categories": sorted(set(l["category"] for l in laws)),
        "ai_capabilities": sorted(all_capabilities),
    }


def _find_related_regulations(document_name: str) -> list[dict]:
    laws = _get_all_metadata()
    current = next((l for l in laws if l["document_name"] == document_name), None)
    if not current:
        return []

    related = []
    for l in laws:
        if l["document_name"] == document_name:
            continue
        if l["category"] == current["category"] or l["country_region"] == current["country_region"]:
            related.append({
                "document_name": l["document_name"],
                "reason": "Same category" if l["category"] == current["category"] else "Same jurisdiction",
            })
    return related[:5]


def get_law_summary(document_name: str) -> dict:
    if document_name in _summary_cache:
        return _summary_cache[document_name]

    data = collection.get(where={"document_name": document_name}, include=["documents", "metadatas"])
    texts = data["documents"]
    metas = data["metadatas"]

    if not texts:
        return {"overview": "Document not found.", "articles": [], "key_obligations": [],
                "risk_categories": [], "penalties": [], "related_regulations": [], "official_source": None}

    sample = texts[:20]
    combined = "\n\n---\n\n".join(sample)[:12000]

    response = client.chat.completions.create(
        model=settings.azure_chat_deployment,
        messages=[
            {"role": "system", "content": SUMMARY_PROMPT},
            {"role": "user", "content": f"DOCUMENT: {document_name}\n\nEXCERPTS:\n{combined}"},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    summary = json.loads(response.choices[0].message.content)
    summary["document_name"] = document_name
    summary["related_regulations"] = _find_related_regulations(document_name)
    summary["official_source"] = {
        "authority": metas[0]["authority"] if metas else None,
        "note": "Refer to the official publication from the issuing authority for the authoritative legal text.",
    }
    summary["ai_capabilities"] = determine_ai_capabilities(
        document_name, metas[0]["category"] if metas else "", metas[0]["authority"] if metas else ""
    )
    _summary_cache[document_name] = summary
    return summary


def ask_about_law(document_name: str, question: str) -> dict:
    chunks = retrieve_hybrid(question, top_k=8, filters={"document_name": document_name})

    if not chunks:
        return {
            "answer": "No relevant content was found in this document for your question.",
            "answer_found_in_document": False,
            "sources": [],
        }

    context = "\n\n---\n\n".join(c["text"] for c in chunks)

    response = client.chat.completions.create(
        model=settings.azure_chat_deployment,
        messages=[
            {"role": "system", "content": ASK_PROMPT},
            {"role": "user", "content": f"DOCUMENT: {document_name}\n\nEXCERPTS:\n{context}\n\nQUESTION: {question}"},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    result = json.loads(response.choices[0].message.content)
    result["sources"] = [{"score": c["combined_score"]} for c in chunks[:3]]
    return result
