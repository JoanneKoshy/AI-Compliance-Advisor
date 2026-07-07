"""Rules + regulatory matching engine."""

from app.models.rules import REGULATION_RULES, RegulationRule
from app.models.schemas import ApplicableRegulation, ProjectProfile, RiskLevel
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _match_score(rule: RegulationRule, profile: ProjectProfile, text: str) -> tuple[float, str]:
    if rule.requires_personal_data and not profile.processes_personal_data:
        return 0.0, ""
    if rule.requires_ai and not profile.uses_ai:
        return 0.0, ""

    matched_triggers = [t for t in rule.triggers if t in text]
    region_match = any(r.lower() in rule.region.lower() or rule.region.lower() in r.lower() for r in profile.regions)

    if not matched_triggers and not region_match:
        return 0.0, ""

    score = min(1.0, 0.3 * len(matched_triggers) + (0.4 if region_match else 0.0) + 0.2)
    rationale_parts = []
    if matched_triggers:
        rationale_parts.append(f"Matched triggers: {', '.join(matched_triggers)}")
    if region_match:
        rationale_parts.append(f"Operates in region: {rule.region}")
    if rule.requires_personal_data:
        rationale_parts.append("Project processes personal data")
    if rule.requires_ai:
        rationale_parts.append("Project uses AI/ML capabilities")

    return score, "; ".join(rationale_parts)


def evaluate_applicability(profile: ProjectProfile) -> list[ApplicableRegulation]:
    text = f"{profile.description} {' '.join(profile.data_types)} {profile.industry or ''}".lower()
    results: list[ApplicableRegulation] = []

    for rule in REGULATION_RULES:
        score, rationale = _match_score(rule, profile, text)
        if score < 0.3:
            continue
        results.append(
            ApplicableRegulation(
                regulation_id=rule.regulation_id,
                name=rule.name,
                region=rule.region,
                confidence=round(score, 2),
                rationale=rationale,
                risk_level=rule.default_risk,
            )
        )

    results.sort(key=lambda r: r.confidence, reverse=True)
    logger.info("Found %d applicable regulations for %s", len(results), profile.name)
    return results
