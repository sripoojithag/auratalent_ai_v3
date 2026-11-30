"""
Unit Tests: LangGraph Multi-Agent Recruitment Workflows
Verifies:
- Job Analysis Agent requirements extraction
- Full workflow execution: Job Analysis -> Retrieval -> Ranking -> Evaluation
- Human approval checkpoint pauses workflow
- Human approval resumes workflow and generates final executive report
- Workflow cancellation
"""

import pytest
from unittest.mock import patch
from backend.agents.orchestrator import AgentWorkflowOrchestrator


@patch("backend.agents.nodes.retrieve_candidates_pool")
@patch("backend.agents.nodes.rerank_candidate_pool")
@patch("backend.agents.nodes.generate_candidate_explanations")
def test_langgraph_workflow_with_human_approval_checkpoint(mock_explain, mock_rerank, mock_retrieve):
    """
    Verifies that the LangGraph workflow executes up to the human approval checkpoint,
    pauses, and upon recruiter approval resumes through explanation and report generation.
    """
    mock_candidates = [
        {
            "candidate_id": "cand-test-1",
            "name": "Sarah Conner",
            "headline": "Senior AI Systems Architect",
            "experience_years": 9.0,
            "skills": ["Python", "PyTorch", "Kubernetes"],
            "scores": {"finalScore": 95.0},
        }
    ]
    mock_retrieve.return_value = {"topCandidates": mock_candidates}
    mock_rerank.return_value = mock_candidates
    mock_explain.return_value = mock_candidates

    orchestrator = AgentWorkflowOrchestrator()
    jd = "Seeking Senior Machine Learning Platform Engineer with 5+ years experience in PyTorch and Kubernetes."

    # 1. Start workflow with human approval required
    result = orchestrator.start_workflow(
        job_description=jd,
        job_id="job-101",
        auto_approve=False,
    )

    run_id = result["run_id"]
    assert result["status"] == "awaiting_approval"
    assert result["requires_human_approval"] is True
    assert result["current_step"] == "human_approval_checkpoint"

    # Verify steps recorded in history
    steps = [s["step"] for s in result["step_history"]]
    assert "job_analysis" in steps
    assert "candidate_retrieval" in steps
    assert "candidate_ranking" in steps
    assert "candidate_evaluation" in steps

    # 2. Human-in-the-loop: Recruiter reviews and approves candidate shortlist
    approval_result = orchestrator.approve_workflow(run_id)
    assert approval_result["status"] == "completed"
    assert approval_result["is_complete"] is True
    assert approval_result["final_report"] is not None
    assert "Executive Recruitment Shortlist Report" in approval_result["final_report"]


@patch("backend.agents.nodes.retrieve_candidates_pool")
@patch("backend.agents.nodes.rerank_candidate_pool")
def test_workflow_cancellation(mock_rerank, mock_retrieve):
    """Verify in-progress or paused workflow can be cleanly cancelled."""
    mock_retrieve.return_value = {"topCandidates": []}
    mock_rerank.return_value = []

    orchestrator = AgentWorkflowOrchestrator()
    start_res = orchestrator.start_workflow(
        job_description="Junior Frontend Engineer with React experience",
        auto_approve=False,
    )
    run_id = start_res["run_id"]

    cancel_res = orchestrator.cancel_workflow(run_id)
    assert cancel_res["status"] == "cancelled"

    run = orchestrator.get_run(run_id)
    assert run["status"] == "cancelled"
