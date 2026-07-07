"""Knowledge Base browser — list laws, summarize a law, and answer questions grounded to one law."""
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
  "key_clauses": ["short description of an important clause/article", "..."],
  "key_obligations": ["concrete obligation an organization must follow", "..."],
  "penalties_or_risks": ["penalty or consequence mentioned, if any — omit list items if none found"]
}
Do not invent clauses not present in the excerpts. If excerpts are limited, keep the summary concise rather than guessing.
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


def list_laws() -> list[dict]:
    data = collection.get(include=["metadatas"])
    seen = {}
    for meta in data["metadatas"]:
        name = meta["document_name"]
        if name not in seen:
            seen[name] = {
                "document_name": name,
                "country_region": meta["country_region"],
                "category": meta["category"],
                "authority": meta["authority"],
                "industry": meta["industry"],
                "year": meta["year"],
            }
    return sorted(seen.values(), key=lambda d: d["document_name"])


def get_law_summary(document_name: str) -> dict:
    if document_name in _summary_cache:
        return _summary_cache[document_name]

    data = collection.get(where={"document_name": document_name}, include=["documents"])
    texts = data["documents"]

    if not texts:
        return {"overview": "Document not found.", "key_clauses": [], "key_obligations": [], "penalties_or_risks": []}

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
