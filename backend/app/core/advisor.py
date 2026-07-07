"""Compliance Advisor — turns reasoning output into concrete, prioritized recommendations."""
import json
from openai import AzureOpenAI
from app.config import settings

client = AzureOpenAI(
    api_key=settings.azure_openai_api_key,
    api_version=settings.azure_openai_api_version,
    azure_endpoint=settings.azure_openai_endpoint,
)

SYSTEM_PROMPT = """You are a compliance advisor. Given a compliance analysis (obligations, risks, gaps),
produce a prioritized list of concrete, actionable recommendations a company should take.

Respond ONLY in valid JSON, no markdown fences, with this exact structure:
{
  "recommendations": ["..."]
}
Order recommendations by priority, most urgent first. Be specific and actionable, not generic.
"""


def generate_recommendations(compliance_analysis: dict) -> list[str]:
    response = client.chat.completions.create(
        model=settings.azure_chat_deployment,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(compliance_analysis, indent=2)},
        ],
        temperature=0.3,
        response_format={"type": "json_object"},
    )
    result = json.loads(response.choices[0].message.content)
    return result["recommendations"]
