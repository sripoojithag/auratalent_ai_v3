"""
Recruitment Intelligence & Analytics API Router
Endpoints:
- GET /api/analytics/skills: technical skill distribution & domain breakdown
- GET /api/analytics/ranking: statistical score distribution & correlations
- POST /api/analytics/clustering: talent cohort clustering (K-Means)
- GET /api/analytics/model-comparison: Gemini vs Ollama comparison
- GET /api/analytics/bias-fairness: non-discrimination and fairness audit
"""

from fastapi import APIRouter, Query
from backend.services.analytics_service import (
    get_skills_analytics,
    get_ranking_analytics,
    perform_candidate_clustering,
    get_model_comparison_analytics,
    get_fairness_audit,
)

router = APIRouter(prefix="/api/analytics", tags=["Recruitment Analytics & Intelligence"])


@router.get("/skills")
def skills_analytics():
    """Returns technical skill distribution and demand/supply metrics."""
    return {"success": True, "data": get_skills_analytics()}


@router.get("/ranking")
def ranking_analytics():
    """Returns candidate score distribution percentiles, latency benchmarks, and correlations."""
    return {"success": True, "data": get_ranking_analytics()}


@router.post("/clustering")
def candidate_clustering(n_clusters: int = Query(3, ge=2, le=10)):
    """Performs K-Means clustering across candidate profiles to discover talent segments."""
    return {"success": True, "data": perform_candidate_clustering(n_clusters)}


@router.get("/model-comparison")
def model_comparison():
    """Returns performance, latency, and deployment comparisons between Gemini and Ollama."""
    return {"success": True, "data": get_model_comparison_analytics()}


@router.get("/bias-fairness")
def bias_fairness_audit():
    """Audits evaluation factors to verify exclusion of protected demographic attributes."""
    return {"success": True, "data": get_fairness_audit()}
