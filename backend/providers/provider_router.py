"""
AI Provider Router & Failover Engine
Coordinates active AI provider (Gemini or Ollama), transparent fallback,
embedding compatibility verification, and event logging.
"""

import time
from typing import Dict, Any, Optional, List
from backend.providers.base_provider import BaseAIProvider
from backend.providers.gemini_provider import GeminiProvider
from backend.providers.ollama_provider import OllamaProvider
from backend.providers.provider_config import provider_settings


class AIProviderRouter:
    """
    Central router governing model providers.
    - Resolves active provider (Gemini or Ollama)
    - Enforces failover logic if primary provider fails quota/health/network
    - Prevents incompatible embedding space cross-comparison
    - Records provider events for auditable monitoring
    """

    def __init__(self):
        self.providers: Dict[str, BaseAIProvider] = {
            "gemini": GeminiProvider(),
            "ollama": OllamaProvider(),
        }
        self.active_provider_name: str = provider_settings.ai_provider
        self.fallback_provider_name: str = provider_settings.ai_fallback_provider
        self.enable_auto_fallback: bool = provider_settings.enable_auto_fallback
        self.event_log: List[Dict[str, Any]] = []

    def set_active_provider(self, name: str) -> bool:
        if name not in self.providers:
            raise ValueError(f"Unknown provider '{name}'. Must be one of: {list(self.providers.keys())}")
        self.active_provider_name = name
        self.log_event("provider_selected", {"active_provider": name})
        return True

    def set_fallback_provider(self, name: str) -> bool:
        if name not in self.providers:
            raise ValueError(f"Unknown provider '{name}'. Must be one of: {list(self.providers.keys())}")
        self.fallback_provider_name = name
        self.log_event("fallback_selected", {"fallback_provider": name})
        return True

    def get_provider(self, name: Optional[str] = None) -> BaseAIProvider:
        """Returns the requested provider or the current active provider."""
        target = name or self.active_provider_name
        if target not in self.providers:
            target = "gemini"
        return self.providers[target]

    def execute_with_failover(self, operation_name: str, fn, *args, **kwargs) -> Any:
        """
        Executes an AI function with the active provider.
        If it fails and auto-fallback is enabled, attempts with the fallback provider.
        Never silently switches without recording an audit event.
        """
        primary = self.get_provider(self.active_provider_name)
        start = time.time()
        try:
            result = fn(primary, *args, **kwargs)
            self.log_event(
                f"{operation_name}_success",
                {
                    "provider": primary.name,
                    "latencyMs": int((time.time() - start) * 1000),
                },
            )
            return result
        except Exception as primary_error:
            self.log_event(
                f"{operation_name}_error",
                {
                    "provider": primary.name,
                    "error": str(primary_error),
                    "latencyMs": int((time.time() - start) * 1000),
                },
            )
            if not self.enable_auto_fallback or self.active_provider_name == self.fallback_provider_name:
                raise primary_error

            # Attempt fallback
            fallback = self.get_provider(self.fallback_provider_name)
            fb_start = time.time()
            try:
                self.log_event(
                    "failover_triggered",
                    {
                        "from": primary.name,
                        "to": fallback.name,
                        "reason": str(primary_error),
                    },
                )
                result = fn(fallback, *args, **kwargs)
                self.log_event(
                    f"{operation_name}_fallback_success",
                    {
                        "provider": fallback.name,
                        "latencyMs": int((time.time() - fb_start) * 1000),
                    },
                )
                return result
            except Exception as fb_error:
                self.log_event(
                    f"{operation_name}_fallback_failed",
                    {
                        "provider": fallback.name,
                        "error": str(fb_error),
                        "latencyMs": int((time.time() - fb_start) * 1000),
                    },
                )
                raise RuntimeError(
                    f"Both primary provider '{primary.name}' ({primary_error}) "
                    f"and fallback '{fallback.name}' ({fb_error}) failed."
                ) from fb_error

    def validate_embedding_compatibility(self, model_a: str, dim_a: int, model_b: str, dim_b: int) -> bool:
        """
        Ensures vector spaces are identical before similarity calculations.
        Comparing vectors from different embedding spaces produces mathematically invalid results.
        """
        if dim_a != dim_b:
            return False
        # Normalize identifiers
        norm_a = model_a.lower().replace("-", "").replace("_", "")
        norm_b = model_b.lower().replace("-", "").replace("_", "")
        return norm_a == norm_b

    def log_event(self, event_type: str, details: Dict[str, Any]):
        entry = {
            "timestamp": time.time(),
            "eventType": event_type,
            "details": details,
        }
        self.event_log.append(entry)
        if len(self.event_log) > 200:
            self.event_log.pop(0)

    def get_status(self) -> Dict[str, Any]:
        """Returns comprehensive health, configuration, and recent events."""
        gemini_health = self.providers["gemini"].check_health()
        ollama_health = self.providers["ollama"].check_health()
        return {
            "activeProvider": self.active_provider_name,
            "fallbackProvider": self.fallback_provider_name,
            "autoFallbackEnabled": self.enable_auto_fallback,
            "providers": {
                "gemini": gemini_health,
                "ollama": ollama_health,
            },
            "recentEvents": self.event_log[-10:],
        }


# Global singleton instance
router = AIProviderRouter()


def get_provider_router() -> AIProviderRouter:
    """Returns the singleton AIProviderRouter."""
    return router
