import json
from openai import AzureOpenAI
from app.config import settings
from app.rag.retriever import retrieve_relevant_chunks

chat_client = AzureOpenAI(
    api_key=settings.azure_openai_api_key,
    api_version=settings.azure_openai_api_version,
    azure_endpoint=settings.azure_openai_endpoint,
)

SYSTEM_PROMPT = """You are an AI compliance advisor. You will be given:
1. A description of an AI project/system a company wants to build or deploy
2. Relevant excerpts from applicable laws and regulations (retrieved from a legal knowledge base)

Your job is to:
1. Extract a structured profile of the project (industry, data types used, geography/jurisdictions involved, type of AI system, risk level)
2. Identify which regulations from the provided excerpts are relevant
3. Give a compliance analysis: key obligations, risks, and gaps
4. Give concrete, actionable recommendations

Respond ONLY in valid JSON with this exact structure, no markdown fences, no extra text:
{
  "project_profile": {
    "industry": "...",
    "data_types": ["..."],
    "geography": ["..."],
    "ai_system_type": "...",
    "risk_level": "low | medium | high"
  },
  "applicable_regulations": [
    {"name": "...", "reason": "..."}
  ],
  "compliance_analysis": {
    "key_obligations": ["..."],
    "risks_identified": ["..."],
    "gaps": ["..."]
  },
  "recommendations": ["..."]
}
"""


def build_context_block(chunks: list[dict]) -> str:
    blocks = []
    for c in chunks:
        meta = c["metadata"]
        blocks.append(
            f"[Source: {meta['document_name']} | {meta['country_region']} | {meta['category']}]\n{c['text']}"
        )
    return "\n\n---\n\n".join(blocks)


def analyze_project(project_description: str, top_k: int = 10) -> dict:
    # Retrieve relevant chunks using the project description itself as the query
    chunks = retrieve_relevant_chunks(project_description, top_k=top_k)
    context = build_context_block(chunks)

    user_prompt = f"""PROJECT DESCRIPTION:
{project_description}

RELEVANT LEGAL EXCERPTS:
{context}

Analyze this project and respond in the exact JSON structure specified."""

    response = chat_client.chat.completions.create(
        model=settings.azure_chat_deployment,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )

    result_text = response.choices[0].message.content
    result_json = json.loads(result_text)

    # attach retrieved sources for transparency/audit trail
    result_json["_sources_used"] = [
        {"document": c["metadata"]["document_name"], "score": round(c["relevance_score"], 3)}
        for c in chunks
    ]

    return result_json


if __name__ == "__main__":
    test_description = (
        "We are building an AI-powered hiring tool that screens resumes and ranks candidates "
        "for a company operating in Germany and India. It uses candidate CVs, which may include "
        "personal data like name, education, and work history."
    )
    result = analyze_project(test_description)
    print(json.dumps(result, indent=2))
