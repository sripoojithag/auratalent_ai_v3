"""
Specialized Recruitment Agent Nodes for LangGraph Workflow
Each node receives RecruitmentWorkflowState, executes its assigned responsibility,
records audit history, and returns the updated state.
"""

import time
from typing import Dict, Any
from backend.agents.state import RecruitmentWorkflowState
from backend.agents.tools import (
    analyze_job_requirements,
    retrieve_candidates_pool,
    rerank_candidate_pool,
    evaluate_candidate_qualification,
    generate_candidate_explanations,
)
from backend.providers.provider_router import get_provider_router


def job_analysis_node(state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
    """Agent Node 1: Analyzes job description requirements."""
    start = time.time()
    jd = state.get("job_description", "")
    reqs = analyze_job_requirements(jd)

    history = list(state.get("step_history", []))
    history.append({
        "step": "job_analysis",
        "agent": "JobAnalysisAgent",
        "status": "completed",
        "latency_ms": int((time.time() - start) * 1000),
        "output_summary": f"Identified {len(reqs.get('requiredSkills', []))} required skills, {reqs.get('experienceYearsRequired', 0)} years min exp.",
    })

    return {
        **state,
        "parsed_requirements": reqs,
        "current_step": "candidate_retrieval",
        "step_history": history,
    }


def retrieval_node(state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
    """Agent Node 2: Performs hybrid retrieval to fetch top candidate pool."""
    start = time.time()
    jd = state.get("job_description", "")
    reqs = state.get("parsed_requirements", {})
    min_exp = float(reqs.get("experienceYearsRequired", 0))

    retrieval_res = retrieve_candidates_pool(jd, min_experience_years=min_exp, top_k=50)
    candidates = retrieval_res.get("topCandidates", [])
    candidate_ids = [c["candidate_id"] for c in candidates]

    history = list(state.get("step_history", []))
    history.append({
        "step": "candidate_retrieval",
        "agent": "CandidateRetrievalAgent",
        "status": "completed",
        "latency_ms": int((time.time() - start) * 1000),
        "output_summary": f"Retrieved pool of {len(candidates)} candidates via Hybrid pgvector + FTS search.",
    })

    return {
        **state,
        "candidate_pool": candidates,
        "retrieved_candidate_ids": candidate_ids,
        "current_step": "candidate_ranking",
        "step_history": history,
    }


def ranking_node(state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
    """Agent Node 3: Executes Cross-Encoder neural reranking on candidate pool."""
    start = time.time()
    jd = state.get("job_description", "")
    pool = state.get("candidate_pool", [])

    reranked = rerank_candidate_pool(jd, pool, top_k=15)

    history = list(state.get("step_history", []))
    history.append({
        "step": "candidate_ranking",
        "agent": "RankingAgent",
        "status": "completed",
        "latency_ms": int((time.time() - start) * 1000),
        "output_summary": f"Neural reranking completed with ms-marco-MiniLM-L-6-v2 across {len(reranked)} candidates.",
    })

    return {
        **state,
        "ranked_candidates": reranked,
        "current_step": "candidate_evaluation",
        "step_history": history,
    }


def evaluation_node(state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
    """Agent Node 4: Evaluates candidate qualification, skill gaps, and pool sufficiency."""
    start = time.time()
    ranked = state.get("ranked_candidates", [])
    reqs = state.get("parsed_requirements", {})

    eval_summary = evaluate_candidate_qualification(ranked, reqs)
    is_sufficient = eval_summary.get("is_pool_sufficient", False)

    history = list(state.get("step_history", []))
    history.append({
        "step": "candidate_evaluation",
        "agent": "EvaluationAgent",
        "status": "completed",
        "latency_ms": int((time.time() - start) * 1000),
        "output_summary": f"Evaluated {eval_summary['total_evaluated']} candidates; {eval_summary['total_qualified']} verified qualified.",
    })

    return {
        **state,
        "evaluation_summary": eval_summary,
        "requires_human_approval": not state.get("is_approved", False),
        "current_step": "human_approval_checkpoint" if not state.get("is_approved", False) else "explanation_generation",
        "step_history": history,
    }


def explanation_node(state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
    """Agent Node 5: Generates evidence-backed recruiter explanations for top candidates."""
    start = time.time()
    jd = state.get("job_description", "")
    ranked = state.get("ranked_candidates", [])

    explained_candidates = generate_candidate_explanations(jd, ranked[:5])

    history = list(state.get("step_history", []))
    history.append({
        "step": "explanation_generation",
        "agent": "ExplanationAgent",
        "status": "completed",
        "latency_ms": int((time.time() - start) * 1000),
        "output_summary": f"Synthesized grounded explanations with concrete resume citations for top {len(explained_candidates)} fits.",
    })

    return {
        **state,
        "ranked_candidates": explained_candidates,
        "current_step": "report_compilation",
        "step_history": history,
    }


def report_node(state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
    """Agent Node 6: Compiles executive recruitment summary and comparison report."""
    start = time.time()
    jd = state.get("job_description", "")
    reqs = state.get("parsed_requirements", {})
    ranked = state.get("ranked_candidates", [])
    eval_sum = state.get("evaluation_summary", {})

    top_names = [f"#{c.get('rank', i+1)} {c['name']} (Match: {c.get('scores', {}).get('finalScore', 0)}%)" for i, c in enumerate(ranked[:3])]
    skills_joined = ", ".join(reqs.get('requiredSkills', []))
    candidates_list_str = "\n  - ".join(top_names) if top_names else "No candidates shortlisted."

    report_content = f"""# AuraTalent Executive Recruitment Shortlist Report

## Requisition Analysis
- **Job Overview**: {jd[:150]}...
- **Required Core Skills**: {skills_joined}
- **Minimum Experience**: {reqs.get('experienceYearsRequired', 0)} Years

## Shortlist Summary
- **Candidates Screened**: {eval_sum.get('total_evaluated', len(ranked))}
- **Verified Qualified Fits**: {eval_sum.get('total_qualified', len(ranked))}
- **Top Recommendations**:
  - {candidates_list_str}

## Next Recommended Actions
1. Review grounded resume evidence citations for Top 3 candidates.
2. Schedule technical recruiter screen for Rank #1 candidate.
3. Validate candidate availability and compensation expectations.
"""

    history = list(state.get("step_history", []))
    history.append({
        "step": "report_compilation",
        "agent": "ReportAgent",
        "status": "completed",
        "latency_ms": int((time.time() - start) * 1000),
        "output_summary": "Executive recruitment report generated successfully.",
    })

    return {
        **state,
        "final_report": report_content,
        "current_step": "completed",
        "is_complete": True,
        "step_history": history,
    }
