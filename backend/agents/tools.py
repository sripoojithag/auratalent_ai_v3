"""
Agentic Recruitment Tools
Wraps core AuraTalent services (hybrid retrieval, Cross-Encoder, explanation, evaluation)
as deterministic Python tool functions callable by LangGraph agents.
"""

from typing import Dict, Any, List
from backend.routers.ranking import parse_job_description
from backend.services.hybrid_retrieval import execute_hybrid_retrieval
from backend.services.reranker_service import rerank_candidates_with_cross_encoder
from backend.services.explanation_service import batch_explain_top_candidates


def analyze_job_requirements(job_description: str) -> Dict[str, Any]:
    """
    Analyzes job description text to extract required skills, preferred skills,
    minimum experience years, and domain keywords.
    """
    return parse_job_description(job_description)


def retrieve_candidates_pool(
    job_description: str,
    min_experience_years: float = 0.0,
    top_k: int = 50,
) -> Dict[str, Any]:
    """
    Executes hybrid retrieval (PostgreSQL full-text + dense pgvector + RRF).
    """
    return execute_hybrid_retrieval(
        job_description_text=job_description,
        min_experience_years=min_experience_years,
        top_k=top_k,
        use_gemini_embedding=True,
    )


def rerank_candidate_pool(
    job_description: str,
    candidates: List[Dict[str, Any]],
    top_k: int = 15,
) -> List[Dict[str, Any]]:
    """
    Executes Cross-Encoder pairwise reranking (ms-marco-MiniLM-L-6-v2) on shortlisted candidates.
    """
    reranked, _ = rerank_candidates_with_cross_encoder(
        job_description=job_description,
        candidates=candidates,
        top_k=top_k,
    )
    return reranked


def evaluate_candidate_qualification(
    candidates: List[Dict[str, Any]],
    parsed_reqs: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Deterministic evaluation of candidate qualification overlap, missing skills,
    and experience alignment.
    """
    req_skills = set(s.lower() for s in parsed_reqs.get("requiredSkills", []))
    min_exp = float(parsed_reqs.get("experienceYearsRequired", 0))

    evaluated = []
    total_matches = 0

    for c in candidates:
        cand_skills = set(s.lower() for s in c.get("skills", []))
        matched = list(req_skills.intersection(cand_skills))
        missing = list(req_skills - cand_skills)
        exp = float(c.get("experience_years", 0))

        is_qualified = (len(matched) > 0 or not req_skills) and (exp >= min_exp)
        if is_qualified:
            total_matches += 1

        evaluated.append({
            "candidate_id": c["candidate_id"],
            "name": c["name"],
            "matched_skills": matched,
            "missing_skills": missing,
            "experience_years": exp,
            "is_qualified": is_qualified,
            "qualification_ratio": round(len(matched) / max(len(req_skills), 1), 2),
        })

    return {
        "total_evaluated": len(candidates),
        "total_qualified": total_matches,
        "is_pool_sufficient": total_matches >= 1,
        "evaluations": evaluated,
    }


def generate_candidate_explanations(
    job_description: str,
    candidates: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Invokes grounded explanation service to construct evidence-backed reasoning.
    """
    return batch_explain_top_candidates(
        job_description=job_description,
        top_candidates=candidates,
    )
