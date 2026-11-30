"""
Grounded Explanation / RAG Evaluation Framework
Provides deterministic evaluation utilities for candidate explanations:
- Groundedness / Faithfulness (verification of citation validity)
- Evidence Citation Ratio (fraction of assertions citing real database chunks)
- Missing Evidence Coverage (proper identification of unverified criteria)

NOTE:
This framework evaluates structural integrity and verifies that cited chunk IDs exist
in the candidate's real PostgreSQL records.
"""

from typing import List, Dict, Any, Set


def evaluate_explanation_groundedness(
    explanation: Dict[str, Any],
    valid_db_chunk_ids: Set[str]
) -> Dict[str, Any]:
    """
    Evaluates whether evidence citations correspond to real database records.
    Catches phantom or hallucinated citations.
    """
    matching_evidence = explanation.get("matching_evidence", [])
    total_citations = len(matching_evidence)
    
    if total_citations == 0:
        return {
            "total_citations": 0,
            "valid_citations": 0,
            "hallucinated_citations": 0,
            "citation_validity_rate": 1.0 if explanation.get("confidence") == "insufficient_evidence" else 0.0,
            "status": "no_citations"
        }

    valid_citations = 0
    hallucinated_citations = 0

    for item in matching_evidence:
        cid = item.get("source_chunk_id")
        if cid:
            if cid in valid_db_chunk_ids:
                valid_citations += 1
            else:
                hallucinated_citations += 1
        else:
            # Un-chunked evidence (e.g. from candidate skills list or summary)
            valid_citations += 1

    validity_rate = valid_citations / float(total_citations) if total_citations > 0 else 0.0

    return {
        "total_citations": total_citations,
        "valid_citations": valid_citations,
        "hallucinated_citations": hallucinated_citations,
        "citation_validity_rate": round(validity_rate, 4),
        "status": "valid" if hallucinated_citations == 0 else "unverified_citations_detected"
    }


def compare_retrieval_and_reranking_stages(
    retrieval_candidate_ids: List[str] = None,
    reranked_candidate_ids: List[str] = None,
    ground_truth_relevant_ids: Set[str] = None,
    phase4_candidate_ids: List[str] = None,
    phase5_candidate_ids: List[str] = None,
) -> Dict[str, Any]:
    """
    Compares Stage 1 Hybrid Retrieval quality (Top-50 pool) vs Stage 2 Cross-Encoder reranking quality (Top-15).
    Measures whether neural reranking successfully surfaced relevant candidates to the top ranks.
    """
    pool_ids = retrieval_candidate_ids if retrieval_candidate_ids is not None else (phase4_candidate_ids or [])
    top_ids = reranked_candidate_ids if reranked_candidate_ids is not None else (phase5_candidate_ids or [])
    rel = set(ground_truth_relevant_ids or [])
    
    # Retrieval pool metrics
    pool_relevant = sum(1 for cid in pool_ids if cid in rel)
    pool_recall = pool_relevant / float(len(rel)) if rel else 0.0

    # Top-15 reranked metrics
    top15 = top_ids[:15]
    top15_relevant = sum(1 for cid in top15 if cid in rel)
    top15_precision = top15_relevant / 15.0 if top15 else 0.0
    top15_recall = top15_relevant / float(len(rel)) if rel else 0.0

    return {
        "retrieval_pool_size": len(pool_ids),
        "retrieval_recall_at_pool": round(pool_recall, 4),
        "reranked_top15_size": len(top15),
        "reranked_precision_at_15": round(top15_precision, 4),
        "reranked_recall_at_15": round(top15_recall, 4),
        "cross_encoder_retention_rate": round(top15_relevant / float(pool_relevant), 4) if pool_relevant > 0 else 0.0,
        # Backward compatibility aliases
        "phase4_retrieval_pool_size": len(pool_ids),
        "phase4_recall_at_pool": round(pool_recall, 4),
        "phase5_top15_size": len(top15),
        "phase5_precision_at_15": round(top15_precision, 4),
        "phase5_recall_at_15": round(top15_recall, 4),
    }
