import pytest

from app.core.applicability_engine import evaluate_applicability
from app.core.profile_extractor import extract_profile
from app.models.schemas import RiskLevel


def test_extract_profile_detects_ai_and_pii():
    profile = extract_profile(
        name="HealthBot",
        description="An AI chatbot that collects patient names and medical history for EU users.",
        industry="Healthcare",
    )
    assert profile.uses_ai is True
    assert profile.processes_personal_data is True
    assert "EU" in profile.regions


def test_evaluate_applicability_gdpr_and_hipaa():
    profile = extract_profile(
        name="MedApp",
        description="Healthcare app processing patient PHI in the US and EU.",
        processes_personal_data=True,
        regions=["EU", "US"],
    )
    regulations = evaluate_applicability(profile)
    reg_ids = {r.regulation_id for r in regulations}
    assert "gdpr" in reg_ids
    assert "hipaa" in reg_ids


def test_evaluate_applicability_eu_ai_act():
    profile = extract_profile(
        name="RecruiterAI",
        description="Machine learning system for automated hiring decisions in Europe.",
        uses_ai=True,
        regions=["EU"],
    )
    regulations = evaluate_applicability(profile)
    reg_ids = {r.regulation_id for r in regulations}
    assert "eu_ai_act" in reg_ids
    ai_reg = next(r for r in regulations if r.regulation_id == "eu_ai_act")
    assert ai_reg.risk_level == RiskLevel.HIGH
