"""
Recruiter Copilot API Router
Endpoints:
- POST /api/copilot/query: ask conversational natural-language recruiter questions
- GET /api/copilot/conversations/{conversation_id}: retrieve chat conversation history
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.services.copilot_service import execute_copilot_rag_query, get_conversation_history

router = APIRouter(prefix="/api/copilot", tags=["Recruiter Copilot"])


class CopilotQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, description="Recruiter natural language question")
    conversationId: Optional[str] = Field(None, description="Optional conversation tracking ID")
    candidateIdFilter: Optional[str] = Field(None, description="Optional target candidate ID filter")
    jobDescriptionContext: Optional[str] = Field(None, description="Optional JD context for matching")


@router.post("/query")
def query_copilot(req: CopilotQueryRequest):
    """
    Submits a recruiter query to the RAG-grounded Copilot.
    Returns generated answer with traceable chunk evidence references and candidate metadata.
    """
    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    result = execute_copilot_rag_query(
        query=req.query,
        conversation_id=req.conversationId,
        candidate_id_filter=req.candidateIdFilter,
        job_description_context=req.jobDescriptionContext,
    )
    return result


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    """
    Retrieves full dialogue history and evidence chain for a conversation session.
    """
    history = get_conversation_history(conversation_id)
    return {
        "success": True,
        "conversation_id": conversation_id,
        "messages": history,
        "count": len(history),
    }
