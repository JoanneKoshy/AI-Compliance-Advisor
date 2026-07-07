"""
Compliance Rules Engine + Regulatory Applicability Engine.
Rule-based (not LLM) — maps a project profile to applicable jurisdictions and categories,
which are then used as metadata filters in the Hybrid RAG retrieval step.
"""

# Maps geography keywords (as an LLM might phrase them) to the EXACT
# country_region values used in your metadata CSV.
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

KEYWORD_TO_CATEGORY = {
    "ai": ["AI Regulation", "AI Governance", "Guidelines"],
    "biometric": ["Privacy Law", "AI Security"],
    "facial recognition": ["Privacy Law", "AI Security"],
    "credit": ["Privacy Law", "AI Regulation"],
    "hiring": ["AI Regulation", "Privacy Law"],
    "recruitment": ["AI Regulation", "Privacy Law"],
    "health": ["Privacy Law"],
    "financial": ["Privacy Law", "Cybersecurity"],
    "security": ["Cybersecurity", "AI Security"],
    "cyber": ["Cybersecurity"],
    "data": ["Privacy Law", "Data Governance"],
}


def determine_applicable_regions(geography: list[str]) -> list[str]:
    """
    Given profile geography list, return matching country_region values that
    ACTUALLY EXIST in the metadata CSV. Returns [] if nothing matches (caller
    should then fall back to unfiltered search rather than using a fake region).
    """
    regions = set()
    for g in geography:
        g_lower = g.lower().strip()
        for key, region in GEOGRAPHY_TO_REGION.items():
            if key in g_lower:
                regions.add(region)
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
        "industry": "Fintech",
        "data_types": ["financial history", "biometric data"],
        "geography": ["EU", "India"],
        "ai_system_type": "credit scoring",
        "risk_level": "high",
    }
    print(determine_applicability(test_profile))
