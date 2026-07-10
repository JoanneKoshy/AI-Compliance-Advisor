"""
Compliance Rules Engine + Regulatory Applicability Engine.
Rule-based (not LLM) — maps a project profile to applicable jurisdictions and categories,
which are then used as metadata filters in the Hybrid RAG retrieval step.
"""

GEOGRAPHY_TO_REGION = {
    "eu": "European Union",
    "european union": "European Union",
    "europe": "European Union",
    "germany": "Germany",
    "india": "India",
    "uae": "United Arab Emirates",
    "united arab emirates": "United Arab Emirates",
    "saudi arabia": "Saudi Arabia",
    "saudi": "Saudi Arabia",
    "qatar": "Qatar",
    "us": "United States",
    "usa": "United States",
    "united states": "United States",
    "oecd": "OECD",
}

# EU member states in our knowledge base — if a project mentions one of these,
# EU-level regulations (GDPR, EU AI Act, NIS2, EU Data Act, etc.) also apply.
EU_MEMBER_STATES = {"Germany"}

KEYWORD_TO_CATEGORY = {
    "ai": ["AI Regulation", "AI Governance", "Guidelines", "AI Security", "AI Guidance", "AI Principles", "AI Risk Management Framework"],
    "biometric": ["Privacy Law", "AI Security"],
    "facial recognition": ["Privacy Law", "AI Security"],
    "credit": ["Privacy Law", "AI Regulation"],
    "hiring": ["AI Regulation", "Privacy Law"],
    "recruitment": ["AI Regulation", "Privacy Law"],
    "cv": ["Privacy Law"],
    "resume": ["Privacy Law"],
    "health": ["Privacy Law"],
    "financial": ["Privacy Law", "Cybersecurity"],
    "security": ["Cybersecurity", "AI Security"],
    "cyber": ["Cybersecurity"],
    "data": ["Privacy Law", "Data Governance"],
    "personal data": ["Privacy Law"],
}


def determine_applicable_regions(geography: list[str]) -> list[str]:
    regions = set()
    for g in geography:
        g_lower = g.lower().strip()
        for key, region in GEOGRAPHY_TO_REGION.items():
            if key in g_lower:
                regions.add(region)
                if region in EU_MEMBER_STATES:
                    regions.add("European Union")
    return list(regions)


def determine_applicable_categories(ai_system_type: str, data_types: list[str]) -> list[str]:
    categories = set()
    combined_text = (ai_system_type + " " + " ".join(data_types)).lower()

    for keyword, cats in KEYWORD_TO_CATEGORY.items():
        if keyword in combined_text:
            categories.update(cats)

    categories.update(["AI Regulation", "Privacy Law"])
    return list(categories)


def determine_applicability(profile: dict) -> dict:
    regions = determine_applicable_regions(profile.get("geography", []))
    categories = determine_applicable_categories(
        profile.get("ai_system_type", ""),
        profile.get("data_types", []),
    )
    return {
        "applicable_regions": regions,
        "applicable_categories": categories,
    }


if __name__ == "__main__":
    test_profile = {
        "industry": "HR",
        "data_types": ["CVs", "personal data"],
        "geography": ["Germany", "India"],
        "ai_system_type": "hiring tool",
        "risk_level": "high",
    }
    print(determine_applicability(test_profile))
