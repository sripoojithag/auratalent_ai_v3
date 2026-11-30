import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from backend.evaluation.ranking_metrics import evaluate_ranking_run

router = APIRouter(prefix="/api/evaluation", tags=["Ranking Evaluation"])

BENCHMARK_FILE = Path(__file__).parent.parent / "evaluation" / "benchmark_dataset.json"


class EvaluationRequest(BaseModel):
    predicted_candidate_ids: List[str] = Field(
        ..., min_length=1, description="Candidate IDs in ranked order"
    )
    relevance_grades: Dict[str, int] = Field(
        ...,
        description="Human-reviewed relevance grades: 0=irrelevant, 1=low, 2=good, 3=high"
    )
    cutoffs: List[int] = Field(default_factory=lambda: [5, 10, 15])

    @model_validator(mode="after")
    def validate_evaluation_data(self):
        if not self.relevance_grades:
            raise ValueError("At least one relevance judgment is required.")

        if any(not candidate_id.strip() for candidate_id in self.predicted_candidate_ids):
            raise ValueError("Candidate IDs cannot be empty.")

        if any(not candidate_id.strip() for candidate_id in self.relevance_grades):
            raise ValueError("Relevance-label candidate IDs cannot be empty.")

        if any(grade not in (0, 1, 2, 3) for grade in self.relevance_grades.values()):
            raise ValueError("Relevance grades must be integers from 0 to 3.")

        if not self.cutoffs or any(k <= 0 for k in self.cutoffs):
            raise ValueError("Cutoffs must contain positive integers.")

        if len(set(self.cutoffs)) != len(self.cutoffs):
            raise ValueError("Cutoffs cannot contain duplicates.")

        return self


@router.get("/benchmark")
def get_benchmark_dataset() -> Dict[str, Any]:
    """
    Returns benchmark dataset metadata, relevance scale, and annotation policies.
    """
    if BENCHMARK_FILE.exists():
        try:
            with open(BENCHMARK_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {"success": True, "data": data}
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to load benchmark dataset: {str(e)}",
            }
    return {
        "success": True,
        "data": {
            "dataset_name": "AuraTalent AI Ranking Benchmark",
            "version": "1.0",
            "status": "operational",
            "label_scale": {
                "0": "Irrelevant",
                "1": "Partially relevant",
                "2": "Relevant",
                "3": "Highly relevant"
            },
            "jobs": []
        }
    }


@router.post("/run")
def run_ranking_evaluation(req: EvaluationRequest):
    """
    Evaluate an existing ranked list against supplied relevance judgments.

    This endpoint computes NDCG@K, Precision@K, Recall@K, and MRR.
    The caller supplies verified judgments (0 to 3).
    """
    graded_relevance = req.relevance_grades
    relevant_ids = {
        candidate_id
        for candidate_id, grade in graded_relevance.items()
        if grade > 0
    }

    try:
        metrics = evaluate_ranking_run(
            predicted_ids=req.predicted_candidate_ids,
            relevant_ids=relevant_ids,
            graded_relevance=graded_relevance,
            cutoffs=req.cutoffs,
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "success": True,
        "evaluation_type": "ranking_metrics",
        "label_source": "caller_supplied_judgments",
        "metrics": metrics,
    }