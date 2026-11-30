"""
Recruitment Workflow Shared State Schema
Defines the state schema tracked across LangGraph recruitment agent nodes.
"""

from typing import List, Dict, Any, Optional, TypedDict


class RecruitmentWorkflowState(TypedDict, total=False):
    run_id: str
    job_id: Optional[str]
    job_description: str
    parsed_requirements: Dict[str, Any]
    retrieved_candidate_ids: List[str]
    candidate_pool: List[Dict[str, Any]]
    ranked_candidates: List[Dict[str, Any]]
    evaluation_summary: Dict[str, Any]
    explanations: Dict[str, Any]
    final_report: Optional[str]
    current_step: str
    errors: List[str]
    requires_human_approval: bool
    is_approved: bool
    is_complete: bool
    step_history: List[Dict[str, Any]]
