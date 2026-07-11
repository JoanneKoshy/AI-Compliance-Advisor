"""
Full compliance analysis pipeline, matching the architecture:
User Input -> Profile Extractor -> Rules/Applicability Engine -> Hybrid RAG ->
Reasoning Engine -> Compliance Advisor -> Final structured output
"""
from app.core.profile_extractor import extract_profile
from app.models.rules import determine_applicability
from app.rag.hybrid_retriever import retrieve_hybrid, get_distinct_documents_in_region
from app.core.reasoning_engine import run_reasoning
from app.core.advisor import generate_recommendations
from app.utils.audit_trail import log_analysis

RELEVANCE_THRESHOLD = 0.15
GUARANTEED_CHUNKS_PER_DOCUMENT = 2
MAX_TOTAL_CHUNKS = 16
MAX_PER_DOCUMENT_IN_TOPUP = 3


def run_pipeline(project_description: str, top_k: int = 10) -> dict:
    profile = extract_profile(project_description)

    # Early exit: the profile extractor determined this isn't a real AI project at all
    # (e.g. a factual question) — don't run retrieval/reasoning on a fabricated profile.
    if not profile.get("is_ai_project", True):
        result = _build_out_of_scope_result(profile, {"applicable_regions": [], "applicable_categories": []})
        log_analysis(project_description, result)
        return result

    applicability = determine_applicability(profile)

    all_chunks: dict[str, dict] = {}
    regions_with_no_coverage = []

    if applicability["applicable_regions"]:
        for region in applicability["applicable_regions"]:
            doc_names = get_distinct_documents_in_region(region)
            if not doc_names:
                regions_with_no_coverage.append(region)
                continue

            # Guarantee representation for EVERY regulation in this region —
            # bypasses cross-document score competition entirely, so a law with
            # different terminology than the query can't be silently excluded.
            for doc_name in doc_names:
                doc_chunks = retrieve_hybrid(
                    project_description,
                    top_k=GUARANTEED_CHUNKS_PER_DOCUMENT,
                    filters={"country_region": region, "document_name": doc_name},
                )
                for c in doc_chunks:
                    all_chunks[c["chunk_id"]] = c

            # Top-up with the region's best overall matches (still capped per document)
            # to fill remaining budget with genuinely strong matches.
            topup_chunks = retrieve_hybrid(
                project_description,
                top_k=top_k,
                filters={"country_region": region},
                max_per_document=MAX_PER_DOCUMENT_IN_TOPUP,
            )
            for c in topup_chunks:
                all_chunks[c["chunk_id"]] = c
    else:
        # No region identified at all -> only now is it safe to widen to the whole library
        unfiltered = retrieve_hybrid(project_description, top_k=top_k, max_per_document=MAX_PER_DOCUMENT_IN_TOPUP)
        for c in unfiltered:
            all_chunks[c["chunk_id"]] = c

    if len(all_chunks) < 3 and not applicability["applicable_regions"]:
        unfiltered = retrieve_hybrid(project_description, top_k=top_k, max_per_document=MAX_PER_DOCUMENT_IN_TOPUP)
        for c in unfiltered:
            all_chunks[c["chunk_id"]] = c

    chunks = sorted(all_chunks.values(), key=lambda x: x["combined_score"], reverse=True)[:MAX_TOTAL_CHUNKS]

    max_score = max((c["combined_score"] for c in chunks), default=0.0)

    if max_score < RELEVANCE_THRESHOLD:
        result = _build_out_of_scope_result(profile, applicability)
        log_analysis(project_description, result)
        return result

    analysis = run_reasoning(profile, chunks)

    if not analysis.get("applicable_regulations"):
        result = _build_out_of_scope_result(profile, applicability)
        log_analysis(project_description, result)
        return result

    recommendations = generate_recommendations(analysis)

    result = {
        "project_profile": profile,
        "applicability": applicability,
        "applicable_regulations": analysis["applicable_regulations"],
        "compliance_analysis": {
            "key_obligations": analysis["key_obligations"],
            "risks_identified": analysis["risks_identified"],
            "gaps": analysis["gaps"] + (
                [f"No knowledge base coverage found for: {', '.join(regions_with_no_coverage)}"]
                if regions_with_no_coverage else []
            ),
        },
        "recommendations": recommendations,
        "_sources_used": [
            {
                "document": c["metadata"]["document_name"],
                "combined_score": c["combined_score"],
                "vector_score": c["vector_score"],
                "keyword_score": c["keyword_score"],
            }
            for c in chunks
        ],
        "_out_of_scope": False,
    }

    log_analysis(project_description, result)
    return result


def _build_out_of_scope_result(profile: dict, applicability: dict) -> dict:
    return {
        "project_profile": profile,
        "applicability": applicability,
        "applicable_regulations": [],
        "compliance_analysis": {
            "key_obligations": [],
            "risks_identified": [],
            "gaps": [
                "This request does not appear to be covered by the current compliance knowledge base."
            ],
        },
        "recommendations": [
            "This system only has knowledge of the regulations loaded into its knowledge base. "
            "For topics outside this scope, please consult a qualified legal professional or "
            "expand the knowledge base to include the relevant jurisdiction/topic."
        ],
        "_sources_used": [],
        "_out_of_scope": True,
    }


if __name__ == "__main__":
    import json
    test_description = (
        "We are developing an AI-powered credit scoring system for a fintech company "
        "operating in the EU and India. The system uses customer financial history, "
        "transaction data, employment information, and social media activity to automatically "
        "approve or reject loan applications. Decisions are made without human review for loan "
        "amounts under $10,000. The system also uses biometric verification (facial recognition) "
        "for identity checks during onboarding."
    )
    result = run_pipeline(test_description)
    print(json.dumps(result, indent=2))

    print("\n\n=== WEATHER QUESTION TEST ===\n")
    weather_test = "What is the weather like in Berlin today?"
    result2 = run_pipeline(weather_test)
    print(json.dumps(result2, indent=2))
