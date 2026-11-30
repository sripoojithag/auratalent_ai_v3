"""
LangGraph Recruitment Workflow Graph
Constructs the multi-agent StateGraph with conditional edges and approval checkpoints.
Includes a graceful pure-Python fallback runner if langgraph is not yet installed in the environment.
"""

from typing import Dict, Any, Callable
from backend.agents.state import RecruitmentWorkflowState
from backend.agents.nodes import (
    job_analysis_node,
    retrieval_node,
    ranking_node,
    evaluation_node,
    explanation_node,
    report_node,
)


def route_after_evaluation(state: RecruitmentWorkflowState) -> str:
    """
    Conditional routing edge:
    If human approval is required and not yet given, route to checkpoint pause.
    Otherwise continue directly to explanation generation.
    """
    if state.get("requires_human_approval", False) and not state.get("is_approved", False):
        return "checkpoint_approval"
    return "explanation"


class SimpleSequentialWorkflowRunner:
    """
    Lightweight fallback runner executing the workflow steps sequentially
    with conditional checkpoint checks if langgraph package is absent.
    """
    def __init__(self):
        self.nodes: Dict[str, Callable] = {}

    def add_node(self, name: str, fn: Callable):
        self.nodes[name] = fn

    def set_entry_point(self, name: str):
        pass

    def add_edge(self, src: str, dst: str):
        pass

    def add_conditional_edges(self, src: str, route_fn: Callable, branch_map: Dict[str, str]):
        pass

    def compile(self):
        return self

    def invoke(self, state: RecruitmentWorkflowState) -> RecruitmentWorkflowState:
        s = dict(state)
        # 1. Job analysis
        s.update(job_analysis_node(s))
        # 2. Retrieval
        s.update(retrieval_node(s))
        # 3. Ranking
        s.update(ranking_node(s))
        # 4. Evaluation
        s.update(evaluation_node(s))
        # Check conditional checkpoint
        route = route_after_evaluation(s)
        if route == "checkpoint_approval":
            s["current_step"] = "checkpoint_approval"
            return s
        # 5. Explanation
        s.update(explanation_node(s))
        # 6. Report
        s.update(report_node(s))
        s["is_complete"] = True
        return s


def build_recruitment_graph():
    """
    Builds and compiles the multi-step LangGraph recruitment workflow.
    """
    try:
        from langgraph.graph import StateGraph, END
        builder = StateGraph(RecruitmentWorkflowState)

        builder.add_node("job_analysis", job_analysis_node)
        builder.add_node("retrieval", retrieval_node)
        builder.add_node("ranking", ranking_node)
        builder.add_node("evaluation", evaluation_node)
        builder.add_node("explanation", explanation_node)
        builder.add_node("report", report_node)

        builder.set_entry_point("job_analysis")
        builder.add_edge("job_analysis", "retrieval")
        builder.add_edge("retrieval", "ranking")
        builder.add_edge("ranking", "evaluation")

        builder.add_conditional_edges(
            "evaluation",
            route_after_evaluation,
            {
                "checkpoint_approval": END,
                "explanation": "explanation",
            },
        )

        builder.add_edge("explanation", "report")
        builder.add_edge("report", END)

        return builder.compile()
    except Exception as e:
        print(f"[WorkflowGraph] Note: LangGraph package unavailable ({e}), using sequential workflow runner.")
        fallback = SimpleSequentialWorkflowRunner()
        return fallback.compile()


# Compiled singleton graph
recruitment_workflow_graph = build_recruitment_graph()
