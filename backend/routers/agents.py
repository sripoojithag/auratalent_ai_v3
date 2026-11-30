"""
Agentic Workflows & Job Intelligence API Router
Endpoints:
- POST /api/agents/workflows/run: start LangGraph recruitment workflow
- GET /api/agent-runs: list all workflow executions
- GET /api/agent-runs/{run_id}: get workflow status, candidate shortlist, and report
- GET /api/agent-runs/{run_id}/steps: get step-by-step audit log with latencies
- POST /api/agent-runs/{run_id}/approve: human approval checkpoint trigger
- POST /api/agent-runs/{run_id}/cancel: cancel workflow
- POST /api/jobs/{job_id}/analyze: job requirement analysis
- POST /api/jobs/{job_id}/recruitment-report: consolidated recruitment report
"""

from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.agents.orchestrator import get_agent_orchestrator
from backend.agents.tools import analyze_job_requirements

router = APIRouter(tags=["Agentic Recruitment Workflows"])


class WorkflowStartRequest(BaseModel):
    jobDescriptionText: str = Field(..., min_length=10, description="Job description to analyze and fulfill")
    jobId: Optional[str] = Field(None, description="Optional job requisition ID")
    autoApprove: Optional[bool] = Field(False, description="Whether to bypass human approval checkpoint")


class JobAnalyzeRequest(BaseModel):
    jobDescriptionText: str = Field(..., min_length=10)


class ReportGenerateRequest(BaseModel):
    jobDescriptionText: str = Field(..., min_length=10)
    jobTitle: Optional[str] = "Engineering Position"


@router.post("/api/agents/workflows/run")
def start_workflow(req: WorkflowStartRequest):
    """
    Initiates a multi-step LangGraph recruitment workflow:
    Job Analysis -> Retrieval -> Ranking (Cross-Encoder) -> Evaluation -> Human Checkpoint.
    """
    orchestrator = get_agent_orchestrator()
    result = orchestrator.start_workflow(
        job_description=req.jobDescriptionText,
        job_id=req.jobId,
        auto_approve=req.autoApprove or False,
    )
    return {"success": True, "data": result}


@router.get("/api/agent-runs")
def list_runs():
    """Lists all historical and active agent workflow runs."""
    orchestrator = get_agent_orchestrator()
    return {"success": True, "data": orchestrator.list_runs()}


@router.get("/api/agent-runs/{run_id}")
def get_run(run_id: str):
    """Retrieves current execution state and report for a workflow run."""
    orchestrator = get_agent_orchestrator()
    run = orchestrator.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    return {"success": True, "data": run}


@router.get("/api/agent-runs/{run_id}/steps")
def get_run_steps(run_id: str):
    """Retrieves step-by-step agent audit history with latencies and tool outputs."""
    orchestrator = get_agent_orchestrator()
    run = orchestrator.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    return {
        "success": True,
        "run_id": run_id,
        "steps": run["state"].get("step_history", []),
    }


@router.post("/api/agent-runs/{run_id}/approve")
def approve_run(run_id: str):
    """
    Human-in-the-loop checkpoint approval:
    Recruiter reviews candidate shortlist and approves workflow continuation.
    Resumes LangGraph through explanation generation and final report compilation.
    """
    orchestrator = get_agent_orchestrator()
    try:
        result = orchestrator.approve_workflow(run_id)
        return {"success": True, "data": result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/api/agent-runs/{run_id}/cancel")
def cancel_run(run_id: str):
    """Cancels an active or paused workflow run."""
    orchestrator = get_agent_orchestrator()
    try:
        result = orchestrator.cancel_workflow(run_id)
        return {"success": True, "data": result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/api/jobs/{job_id}/analyze")
def analyze_job(job_id: str, req: JobAnalyzeRequest):
    """Analyzes a job requisition using the Job Analysis Agent."""
    reqs = analyze_job_requirements(req.jobDescriptionText)
    return {
        "success": True,
        "job_id": job_id,
        "analysis": reqs,
    }


@router.post("/api/jobs/{job_id}/recruitment-report")
def generate_recruitment_report(job_id: str, req: ReportGenerateRequest):
    """Compiles a consolidated recruitment report for a requisition."""
    orchestrator = get_agent_orchestrator()
    workflow_result = orchestrator.start_workflow(
        job_description=req.jobDescriptionText,
        job_id=job_id,
        auto_approve=True,  # Complete end-to-end to generate report
    )
    return {
        "success": True,
        "job_id": job_id,
        "report": workflow_result.get("final_report"),
        "steps": workflow_result.get("step_history"),
    }
