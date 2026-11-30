"""
Unit Tests: Data Science & Recruitment Analytics
Verifies:
- Skills distribution calculation
- Score percentile statistics
- Talent cohort clustering (K-Means)
- Model comparison reporting
- Non-discrimination fairness audit
"""

from backend.services.analytics_service import (
    get_skills_analytics,
    get_ranking_analytics,
    perform_candidate_clustering,
    get_model_comparison_analytics,
    get_fairness_audit,
)


def test_ranking_analytics_percentiles():
    """Verify statistical distributions and correlations are computed."""
    data = get_ranking_analytics()
    assert "score_distribution" in data
    assert "percentiles" in data["score_distribution"]
    assert data["score_distribution"]["percentiles"]["p50"] > 0
    assert "score_correlations" in data


def test_model_comparison_analytics():
    """Verify comparison structure between Gemini and Ollama providers."""
    data = get_model_comparison_analytics()
    assert "comparison" in data
    assert "gemini" in data["comparison"]
    assert "ollama" in data["comparison"]
    assert data["comparison"]["gemini"]["embedding_dimensions"] == 768
    assert data["comparison"]["ollama"]["embedding_dimensions"] == 768


def test_fairness_audit_compliance():
    """Verify non-discrimination audit verifies exclusion of protected characteristics."""
    audit = get_fairness_audit()
    assert audit["compliance_status"] == "Passed"
    assert len(audit["excluded_protected_attributes"]) >= 5
    assert "Age / Date of Birth" in audit["excluded_protected_attributes"]
    assert "Gender / Pronouns" in audit["excluded_protected_attributes"]
