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
from the user's input.

CRITICAL FIRST STEP: Decide whether the input actually describes a real AI/technology project,
product, or system that a person or company is building, deploying, or operating. Examples of
NOT a real project: factual questions ("what's the weather in Berlin"), small talk, requests for
opinions, general knowledge questions, or anything that does not describe an actual system being
built or used. Mentioning a real place, country, or company name does NOT by itself make something
a project — "what's the weather in Berlin" mentions Germany but is not a project.

Respond ONLY in valid JSON, no markdown fences, no extra text, with this exact structure:
{
  "is_ai_project": true or false,
  "industry": "...",
  "data_types": ["..."],
  "geography": ["..."],
  "ai_system_type": "...",
  "risk_level": "low | medium | high",
  "automated_decision_making": true or false,
  "involves_sensitive_data": true or false
}

If is_ai_project is false, you may leave the other fields as empty strings/lists/false — do not
invent a plausible-sounding fake project to fill them in.

Guidelines when is_ai_project is true:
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
        "operating in the EU and India."
    )
    profile = extract_profile(test_description)
    print(json.dumps(profile, indent=2))

    print("\n=== NOT A PROJECT TEST ===\n")
    not_a_project = "What is the weather like in Berlin today?"
    profile2 = extract_profile(not_a_project)
    print(json.dumps(profile2, indent=2))
