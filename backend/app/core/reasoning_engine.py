"""Compliance Reasoning Engine — analyzes retrieved legal context against the project profile."""
import json
from openai import AzureOpenAI
from app.config import settings

client = AzureOpenAI(
    api_key=settings.azure_openai_api_key,
    api_version=settings.azure_openai_api_version,
    azure_endpoint=settings.azure_openai_endpoint,
)

SYSTEM_PROMPT = """You are a compliance reasoning engine. You are given a structured project profile
and relevant excerpts retrieved from a legal knowledge base.

CRITICAL RULES — follow these strictly:
1. You must ONLY reference regulations, obligations, and facts that are explicitly present in the
   provided excerpts below. Do NOT use any outside knowledge, general training knowledge, or
   assumptions about laws that are not in the excerpts.
2. If the excerpts do not adequately cover a jurisdiction or topic relevant to the project profile,
   explicitly say so (e.g. "No relevant regulation found in the knowledge base for this jurisdiction")
   rather than inventing or guessing a regulation.
3. If NO excerpts are relevant to the project at all, return empty lists for applicable_regulations,
   key_obligations, risks_identified — and note this in "gaps".
4. Never fabricate a regulation name, article number, or legal requirement that is not directly
   supported by the text in the excerpts.
5. NAMING REGULATIONS:
   - Every excerpt is labeled with its actual country/region.
   - Don't attach a law's name to a different country than the one it's labeled with,
     even if you recognize that name as a real law from somewhere else.
   - If you're not sure of the official title, use the plain document name instead
     of guessing a fancier-sounding one.
6. COVERAGE — DO NOT SKIP LAWS:
   - You will be given a list of every DISTINCT regulation present in the excerpts, each with its
     country/region label.
   - Go through this list ONE BY ONE and decide, for each individual law, whether it applies to
     this project.
   - Do not stop after covering one or two laws from a country just because that country has been
     "addressed" — a country with multiple laws in the excerpts needs each of its laws evaluated
     separately.

Respond ONLY in valid JSON, no markdown fences, with this exact structure:
{
  "applicable_regulations": [{"name": "...", "reason": "..."}],
  "key_obligations": ["..."],
  "risks_identified": ["..."],
  "gaps": ["..."]
}
"""


def _distinct_regulations_block(chunks: list[dict]) -> str:
    seen = {}
    for c in chunks:
        meta = c["metadata"]
        seen[meta["document_name"]] = meta["country_region"]
    lines = [f"{name} ({region})" for name, region in seen.items()]
    return (
        f"The excerpts below come from these {len(lines)} distinct regulation(s): "
        + ", ".join(lines)
        + ". Go through this list ONE BY ONE and decide, for each, whether it applies — "
        "don't skip any just because another law from the same country got more attention."
    )


def build_context_block(chunks: list[dict]) -> str:
    if not chunks:
        return "NO RELEVANT EXCERPTS WERE RETRIEVED FROM THE KNOWLEDGE BASE."
    blocks = []
    for c in chunks:
        meta = c["metadata"]
        blocks.append(
            f"[Source: {meta['document_name']} | Country/Region: {meta['country_region']} | Category: {meta['category']}]\n{c['text']}"
        )
    return "\n\n---\n\n".join(blocks)


def run_reasoning(profile: dict, chunks: list[dict]) -> dict:
    context = build_context_block(chunks)
    regulations_summary = _distinct_regulations_block(chunks) if chunks else "No regulations were retrieved."

    user_prompt = f"""PROJECT PROFILE:
{json.dumps(profile, indent=2)}

{regulations_summary}

RETRIEVED LEGAL EXCERPTS FROM KNOWLEDGE BASE:
{context}

Analyze this project using ONLY the excerpts above. Evaluate every distinct regulation listed,
one by one. Respond in the exact JSON structure specified."""

    response = client.chat.completions.create(
        model=settings.azure_chat_deployment,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
