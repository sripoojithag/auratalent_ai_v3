"""
Model Provider Abstraction Layer
Defines BaseAIProvider interface for all LLM and Embedding providers (Gemini, Ollama, etc.).
"""

import abc
import time
from typing import List, Dict, Any, Optional


class BaseAIProvider(abc.ABC):
    """
    Abstract base class defining standardized AI operations across Gemini, Ollama,
    and any future inference backends.
    """

    def __init__(self, name: str, embedding_model_id: str, embedding_dimensions: int):
        self.name = name
        self.embedding_model_id = embedding_model_id
        self.embedding_dimensions = embedding_dimensions

    @abc.abstractmethod
    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = 2048,
    ) -> str:
        """Generates plain text response given a prompt and optional system instruction."""
        pass

    @abc.abstractmethod
    def generate_structured_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        system_instruction: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generates validated JSON structure conforming to an optional schema."""
        pass

    @abc.abstractmethod
    def generate_embedding(self, text: str) -> List[float]:
        """Generates a dense numerical vector embedding for a single text."""
        pass

    @abc.abstractmethod
    def generate_batch_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generates embeddings for a batch of texts."""
        pass

    @abc.abstractmethod
    def check_health(self) -> Dict[str, Any]:
        """
        Pings provider backend and returns health status:
        {
            "healthy": bool,
            "provider": str,
            "chatModel": str,
            "embeddingModel": str,
            "dimensions": int,
            "latencyMs": int,
            "error": Optional[str]
        }
        """
        pass
