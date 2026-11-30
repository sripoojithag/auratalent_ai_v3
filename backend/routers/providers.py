"""
Model Provider API Router
Endpoints:
- GET /api/providers/status: inspect status, health, and events of Gemini & Ollama
- POST /api/providers/select: dynamically switch active or fallback AI provider
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.providers.provider_router import get_provider_router

router = APIRouter(prefix="/api/providers", tags=["Model Providers"])


class ProviderSelectRequest(BaseModel):
    provider: str = Field(..., description="Provider name: 'gemini' or 'ollama'")
    fallbackProvider: Optional[str] = Field(None, description="Optional fallback provider name")
    enableAutoFallback: Optional[bool] = Field(None, description="Enable automatic failover")


@router.get("/status")
def get_providers_status():
    """
    Returns live health, latency, model configurations, and failover events
    for both Gemini and Ollama providers.
    """
    ai_router = get_provider_router()
    return {
        "success": True,
        "data": ai_router.get_status()
    }


@router.post("/select")
def select_provider(req: ProviderSelectRequest):
    """
    Switches active provider between Gemini and Ollama with recorded audit event.
    """
    ai_router = get_provider_router()
    try:
        ai_router.set_active_provider(req.provider.lower())
        if req.fallbackProvider:
            ai_router.set_fallback_provider(req.fallbackProvider.lower())
        if req.enableAutoFallback is not None:
            ai_router.enable_auto_fallback = req.enableAutoFallback
        return {
            "success": True,
            "activeProvider": ai_router.active_provider_name,
            "fallbackProvider": ai_router.fallback_provider_name,
            "autoFallbackEnabled": ai_router.enable_auto_fallback,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
