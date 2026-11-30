"""
Unit Tests: RAG-Powered Recruiter Copilot
Verifies:
- Query intent classification
- Grounded prompt construction
- Evidence citation formatting
- Multi-turn conversation persistence
"""

from unittest.mock import patch, MagicMock
from backend.services.copilot_service import (
    detect_query_intent,
    retrieve_grounded_chunks_for_query,
    execute_copilot_rag_query,
    get_conversation_history,
)


def test_query_intent_detection():
    """Verify natural language queries are accurately categorized."""
    assert detect_query_intent("Compare candidate A versus candidate B") == "candidate_comparison"
    assert detect_query_intent("What are the missing skills in Sarah's resume?") == "skill_gap_analysis"
    assert detect_query_intent("Why does this candidate match the senior ML requisition?") == "match_explanation"
    assert detect_query_intent("Tell me about the background of candidate 102") == "candidate_deep_dive"
    assert detect_query_intent("Find candidates with Kubernetes and Docker experience") == "candidate_search"


@patch("backend.services.copilot_service.retrieve_grounded_chunks_for_query")
@patch("backend.services.copilot_service.get_provider_router")
def test_execute_copilot_rag_query_with_citations(mock_router, mock_retrieve):
    """Verify RAG query returns answers with traceable evidence citations."""
    mock_retrieve.return_value = [
        {
            "chunk_id": "chunk-uuid-101",
            "candidate_id": "cand-001",
            "candidate_name": "Sarah Conner",
            "headline": "Senior AI Architect",
            "experience_years": 9.0,
            "section_name": "Experience",
            "page_number": 1,
            "content": "Designed high throughput distributed PyTorch training clusters across 128 GPUs.",
            "score": 0.88,
        }
    ]

    mock_provider = MagicMock()
    mock_provider.name = "gemini"
    mock_provider.generate_text.return_value = (
        "Sarah Conner [REF-1] has verified experience with PyTorch and GPU cluster scaling."
    )

    mock_router_inst = MagicMock()
    mock_router_inst.active_provider_name = "gemini"
    mock_router_inst.execute_with_failover.return_value = (
        "Sarah Conner [REF-1] has verified experience with PyTorch and GPU cluster scaling."
    )
    mock_router.return_value = mock_router_inst

    response = execute_copilot_rag_query(
        query="Which candidates have PyTorch experience?",
        conversation_id="test-conv-1",
    )

    assert response["success"] is True
    assert response["conversation_id"] == "test-conv-1"
    assert len(response["evidence_citations"]) >= 1
    citation = response["evidence_citations"][0]
    assert citation["candidate_name"] == "Sarah Conner"
    assert citation["chunk_id"] == "chunk-uuid-101"
    assert "[REF-1]" in response["answer"]

    # Verify conversation history stored
    history = get_conversation_history("test-conv-1")
    assert len(history) >= 1
    assert history[-1]["query"] == "Which candidates have PyTorch experience?"
