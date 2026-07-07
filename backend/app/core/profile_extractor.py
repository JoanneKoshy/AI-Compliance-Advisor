"""
AI Project Understanding Engine — extracts a structured Compliance Profile
from a free-text project description using an LLM.
"""
import json
from openai import AzureOpenAI
from app.config import settings

client = AzureOpenAI(
    api_key=settings.azure_openai_api_key,
    api_version=settings.azure_openai_api_version,
    azure_endpoint=settings.azure_openai_endpoint,
)

SYSTEM_PROMPT = """You are an AI project analyst. Extract a structured compliance profile
from the user's description of their AI project or system.

Respond ONLY in valid JSON, no markdown fences, no extra text, with this exact structure:
{
  "industry": "...",
  "data_types": ["..."],
  "geography": ["..."],
  "ai_system_type": "...",
  "risk_level": "low | medium | high",
  "automated_decision_making": true or false,
  "involves_sensitive_data": true or false
}

Guidelines:
- "geography" should list countries/regions explicitly or implicitly mentioned (e.g. "operates in Germany" -> "Germany").
- "risk_level" should reflect your best judgment of the AI system's inherent risk (e.g. credit scoring, hiring, biometric ID = high; internal analytics = low).
- "involves_sensitive_data" is true if biometric, health, financial, or similarly sensitive data is used.
"""


def extract_profile(project_description: str) -> dict:
    response = client.chat.completions.create(
        model=settings.azure_chat_deployment,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": project_description},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)


if __name__ == "__main__":
    test_description = (
        "We are developing an AI-powered credit scoring system for a fintech company "
        "operating in the EU and India. The system uses customer financial history, "
        "transaction data, employment information, and social media activity to automatically "
        "approve or reject loan applications. Decisions are made without human review for loan "
        "amounts under $10,000. The system also uses biometric verification (facial recognition) "
        "for identity checks during onboarding."
    )
    profile = extract_profile(test_description)
    print(json.dumps(profile, indent=2))
