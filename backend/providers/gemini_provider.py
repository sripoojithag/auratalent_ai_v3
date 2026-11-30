"""
Gemini AI Provider
Implements BaseAIProvider using the Google GenAI SDK.
"""

import json
import os
import time
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types

from backend.providers.base_provider import BaseAIProvider
from backend.providers.provider_config import provider_settings


class GeminiProvider(BaseAIProvider):
    """
    Primary cloud AI provider leveraging Google Gemini models:
    - Text/Chat/RAG: gemini-2.5-flash
    - Embeddings: gemini-embedding-2-preview (768-d)
    """

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            name="gemini",
            embedding_model_id=provider_settings.gemini_embedding_model,
            embedding_dimensions=provider_settings.gemini_embedding_dimensions,
        )
        self.api_key = api_key or provider_settings.gemini_api_key or os.environ.get("GEMINI_API_KEY", "")
        self.chat_model = provider_settings.gemini_chat_model
        self._client: Optional[genai.Client] = None

    def _get_client(self) -> genai.Client:
        key = self.api_key or provider_settings.gemini_api_key or os.environ.get("GEMINI_API_KEY", "")
        if not key:
            raise ValueError("GEMINI_API_KEY is not configured.")
        if self._client is None or self.api_key != key:
            self.api_key = key
            self._client = genai.Client(api_key=key)
        return self._client

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = 2048,
    ) -> str:
        client = self._get_client()
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            system_instruction=system_instruction,
        )
        response = client.models.generate_content(
            model=self.chat_model,
            contents=prompt,
            config=config,
        )
        return response.text or ""

    def generate_structured_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        system_instruction: Optional[str] = None,
    ) -> Dict[str, Any]:
        client = self._get_client()
        config = types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
            system_instruction=system_instruction,
        )
        response = client.models.generate_content(
            model=self.chat_model,
            contents=prompt,
            config=config,
        )
        text = response.text or "{}"
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Clean markdown codeblocks if present
            cleaned = text.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            return json.loads(cleaned.strip())

    def generate_embedding(self, text: str) -> List[float]:
        client = self._get_client()
        clean_text = text.strip() if text else "empty"
        response = client.models.embed_content(
            model=self.embedding_model_id,
            contents=clean_text,
            config=types.EmbedContentConfig(
                output_dimensionality=self.embedding_dimensions
            ),
        )
        embeddings_attr = getattr(response, "embeddings", None)
        if embeddings_attr and len(embeddings_attr) > 0:
            return [float(v) for v in embeddings_attr[0].values]
        embedding_attr = getattr(response, "embedding", None)
        if embedding_attr and hasattr(embedding_attr, "values"):
            return [float(v) for v in embedding_attr.values]
        raise ValueError("Failed to retrieve embedding vector values from Gemini API response.")

    def generate_batch_embeddings(self, texts: List[str]) -> List[List[float]]:
        results = []
        for text in texts:
            results.append(self.generate_embedding(text))
        return results

    def check_health(self) -> Dict[str, Any]:
        start = time.time()
        try:
            client = self._get_client()
            # Fast probe embedding
            resp = client.models.embed_content(
                model=self.embedding_model_id,
                contents="AuraTalent AI health check",
                config=types.EmbedContentConfig(output_dimensionality=self.embedding_dimensions),
            )
            embeddings_list = getattr(resp, "embeddings", None)
            dim = len(embeddings_list[0].values) if (embeddings_list and len(embeddings_list) > 0) else self.embedding_dimensions
            latency = int((time.time() - start) * 1000)
            return {
                "healthy": True,
                "provider": "gemini",
                "chatModel": self.chat_model,
                "embeddingModel": self.embedding_model_id,
                "dimensions": dim,
                "latencyMs": latency,
                "error": None,
            }
        except Exception as e:
            latency = int((time.time() - start) * 1000)
            return {
                "healthy": False,
                "provider": "gemini",
                "chatModel": self.chat_model,
                "embeddingModel": self.embedding_model_id,
                "dimensions": self.embedding_dimensions,
                "latencyMs": latency,
                "error": str(e),
            }
