"""
Agent Workflow Orchestrator
Manages lifecycle of LangGraph recruitment workflow runs:
- Start run
- Resume after human approval
- Audit step transitions and latencies
- Cancel run
"""

import time
import uuid
from typing import Dict, Any, List, Optional
from backend.agents.graph import recruitment_workflow_graph
from backend.agents.state import RecruitmentWorkflowState
from backend.agents.nodes import explanation_node, report_node

# In-memory workflow registry (recoverable and queryable by run_id)
_workflow_runs: Dict[str, Dict[str, Any]] = {}


def _persist_run_to_db(run_id: str, job_id: Optional[str], job_desc: str, status: str, current_step: str, state: Dict[str, Any]):
    try:
        import json
        from backend.database import execute_query
        execute_query(
            """
            INSERT INTO workflow_runs (run_id, job_id, job_description, status, current_step, state_json, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (run_id) DO UPDATE SET 
                status = EXCLUDED.status,
                current_step = EXCLUDED.current_step,
                state_json = EXCLUDED.state_json,
                updated_at = NOW();
            """,
            (run_id, job_id, job_desc, status, current_step, json.dumps(state, default=str))
        )
    except Exception as e:
        pass


def _load_run_from_db(run_id: str) -> Optional[Dict[str, Any]]:
    try:
        import json
        from backend.database import execute_query
        rows = execute_query(
            "SELECT run_id, job_id, job_description, status, current_step, state_json FROM workflow_runs WHERE run_id = %s;",
            (run_id,)
        )
        if rows:
            r = rows[0]
            st = json.loads(r["state_json"]) if isinstance(r["state_json"], str) else (r["state_json"] or {})
            record = {
                "run_id": r["run_id"],
                "job_id": r["job_id"],
                "status": r["status"],
                "state": st,
                "created_at": time.time(),
                "total_latency_ms": 0,
            }
            _workflow_runs[run_id] = record
            return record
    except Exception as e:
        print(f"[Orchestrator] Note loading run from DB: {e}")
    return None


class AgentWorkflowOrchestrator:
    """
    Coordinates LangGraph execution, manages checkpoint approvals,
    and exposes step audit trails for observability.
    """

    def start_workflow(
        self,
        job_description: str,
        job_id: Optional[str] = None,
        auto_approve: bool = False,
    ) -> Dict[str, Any]:
        """Initiates a new multi-agent recruitment workflow."""
        run_id = f"run_{uuid.uuid4().hex[:12]}"

        initial_state: RecruitmentWorkflowState = {
            "run_id": run_id,
            "job_id": job_id,
            "job_description": job_description,
            "parsed_requirements": {},
            "retrieved_candidate_ids": [],
            "candidate_pool": [],
            "ranked_candidates": [],
            "evaluation_summary": {},
            "explanations": {},
            "final_report": None,
            "current_step": "job_analysis",
            "errors": [],
            "requires_human_approval": not auto_approve,
            "is_approved": auto_approve,
            "is_complete": False,
            "step_history": [],
        }

        # Execute through LangGraph
        start_time = time.time()
        output_state = recruitment_workflow_graph.invoke(initial_state)
        latency_ms = int((time.time() - start_time) * 1000)

        # Record in run registry
        run_record = {
            "run_id": run_id,
            "job_id": job_id,
            "status": "awaiting_approval" if output_state.get("requires_human_approval") and not output_state.get("is_approved") else "completed",
            "state": output_state,
            "created_at": time.time(),
            "total_latency_ms": latency_ms,
        }
        _workflow_runs[run_id] = run_record
        _persist_run_to_db(
            run_id=run_id,
            job_id=job_id,
            job_desc=job_description,
            status=run_record["status"],
            current_step=output_state.get("current_step", "unknown"),
            state=output_state
        )

        return {
            "run_id": run_id,
            "status": run_record["status"],
            "current_step": output_state.get("current_step"),
            "requires_human_approval": output_state.get("requires_human_approval", False),
            "step_history": output_state.get("step_history", []),
            "ranked_candidates_count": len(output_state.get("ranked_candidates", [])),
            "final_report": output_state.get("final_report"),
        }

    def approve_workflow(self, run_id: str) -> Dict[str, Any]:
        """
        Human-in-the-loop checkpoint: recruiter approves the candidate shortlist.
        Resumes the workflow through explanation generation and final report compilation.
        """
        if run_id not in _workflow_runs:
            _load_run_from_db(run_id)

        if run_id not in _workflow_runs:
            raise ValueError(f"Workflow run '{run_id}' not found.")

        record = _workflow_runs[run_id]
        state = record["state"]

        if state.get("is_complete", False):
            return {
                "run_id": run_id,
                "status": "completed",
                "message": "Workflow was already completed.",
                "state": state,
            }

        start = time.time()
        # Mark approved
        state["is_approved"] = True
        state["requires_human_approval"] = False

        # Resume execution: explanation node -> report node
        state = explanation_node(state)
        state = report_node(state)

        record["status"] = "completed"
        record["state"] = state
        record["total_latency_ms"] += int((time.time() - start) * 1000)

        # Persist completed state to PostgreSQL
        _persist_run_to_db(
            run_id=run_id,
            job_id=state.get("job_id"),
            job_desc=state.get("job_description", ""),
            status="completed",
            current_step="completed",
            state=state
        )

        return {
            "run_id": run_id,
            "status": "completed",
            "current_step": "completed",
            "is_complete": True,
            "final_report": state.get("final_report"),
            "step_history": state.get("step_history", []),
        }

    def cancel_workflow(self, run_id: str) -> Dict[str, Any]:
        """Cancels an in-progress or paused workflow."""
        if run_id not in _workflow_runs:
            _load_run_from_db(run_id)

        if run_id not in _workflow_runs:
            raise ValueError(f"Workflow run '{run_id}' not found.")

        record = _workflow_runs[run_id]
        record["status"] = "cancelled"
        record["state"]["current_step"] = "cancelled"

        history = list(record["state"].get("step_history", []))
        history.append({
            "step": "cancellation",
            "agent": "Orchestrator",
            "status": "cancelled",
            "latency_ms": 0,
            "output_summary": "Workflow was cancelled by recruiter.",
        })
        record["state"]["step_history"] = history

        # Persist cancellation to PostgreSQL
        _persist_run_to_db(
            run_id=run_id,
            job_id=record["state"].get("job_id"),
            job_desc=record["state"].get("job_description", ""),
            status="cancelled",
            current_step="cancelled",
            state=record["state"]
        )

        return {
            "run_id": run_id,
            "status": "cancelled",
            "message": "Workflow successfully cancelled.",
        }

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        if run_id not in _workflow_runs:
            _load_run_from_db(run_id)
        return _workflow_runs.get(run_id)

    def list_runs(self) -> List[Dict[str, Any]]:
        return [
            {
                "run_id": r["run_id"],
                "job_id": r["job_id"],
                "status": r["status"],
                "current_step": r["state"].get("current_step"),
                "created_at": r["created_at"],
                "step_count": len(r["state"].get("step_history", [])),
                "is_complete": r["state"].get("is_complete", False),
            }
            for r in _workflow_runs.values()
        ]


# Singleton instance
orchestrator = AgentWorkflowOrchestrator()


def get_agent_orchestrator() -> AgentWorkflowOrchestrator:
    return orchestrator
