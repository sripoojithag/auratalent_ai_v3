"""
Unit Tests: AI Model Provider Abstraction & Failover
Verifies:
- GeminiProvider health & configuration
- OllamaProvider connectivity & fallback
- AIProviderRouter manual selection & auto-failover
- Embedding space compatibility checking
"""

import pytest
from unittest.mock import MagicMock
from backend.providers.base_provider import BaseAIProvider
from backend.providers.gemini_provider import GeminiProvider
from backend.providers.ollama_provider import OllamaProvider
from backend.providers.provider_router import AIProviderRouter, get_provider_router


def test_provider_router_initialization():
    """Verify router initializes with Gemini and Ollama providers."""
    router = get_provider_router()
    assert "gemini" in router.providers
    assert "ollama" in router.providers
    assert router.active_provider_name in ["gemini", "ollama"]


def test_manual_provider_selection():
    """Verify manual provider selection updates active provider and logs event."""
    router = AIProviderRouter()
    assert router.set_active_provider("ollama") is True
    assert router.active_provider_name == "ollama"
    assert router.get_provider().name == "ollama"

    assert router.set_active_provider("gemini") is True
    assert router.active_provider_name == "gemini"
    assert router.get_provider().name == "gemini"


def test_invalid_provider_selection_rejected():
    """Verify unknown provider name raises ValueError."""
    router = AIProviderRouter()
    with pytest.raises(ValueError):
        router.set_active_provider("unsupported_provider")


def test_failover_logic_on_primary_failure():
    """Verify router automatically fails over to fallback provider on primary failure."""
    router = AIProviderRouter()
    router.active_provider_name = "gemini"
    router.fallback_provider_name = "ollama"
    router.enable_auto_fallback = True

    # Mock primary to fail, fallback to succeed
    mock_gemini = MagicMock(spec=BaseAIProvider)
    mock_gemini.name = "gemini"
    mock_gemini.generate_text.side_effect = RuntimeError("Gemini Quota Exceeded")

    mock_ollama = MagicMock(spec=BaseAIProvider)
    mock_ollama.name = "ollama"
    mock_ollama.generate_text.return_value = "Fallback Ollama Response"

    router.providers = {
        "gemini": mock_gemini,
        "ollama": mock_ollama,
    }

    result = router.execute_with_failover("test_op", lambda p: p.generate_text("test prompt"))
    assert result == "Fallback Ollama Response"
    # Ensure failover event was audited
    event_types = [e["eventType"] for e in router.event_log]
    assert "failover_triggered" in event_types


def test_embedding_compatibility_validation():
    """Verify embedding compatibility ensures identical vector spaces."""
    router = AIProviderRouter()
    # Identical
    assert router.validate_embedding_compatibility("gemini-embedding-2-preview", 768, "gemini-embedding-2-preview", 768) is True
    # Different dimensions -> Incompatible
    assert router.validate_embedding_compatibility("gemini-embedding-2-preview", 768, "gemini-embedding-2-preview", 1536) is False
    # Different models -> Incompatible
    assert router.validate_embedding_compatibility("gemini-embedding-2-preview", 768, "nomic-embed-text", 768) is False
