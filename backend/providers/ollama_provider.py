"""
Ollama Local AI Provider
Implements BaseAIProvider using local Ollama REST API (http://localhost:11434).
"""

import json
import time
from typing import List, Dict, Any, Optional
import httpx

from backend.providers.base_provider import BaseAIProvider
from backend.providers.provider_config import provider_settings


class OllamaProvider(BaseAIProvider):
    """
    Local AI provider connecting to an Ollama server:
    - Chat/Text: qwen2.5:latest, llama3.2:latest, etc.
    - Embeddings: nomic-embed-text (768-d), all-minilm, etc.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        chat_model: Optional[str] = None,
        embedding_model: Optional[str] = None,
    ):
        self.base_url = (base_url or provider_settings.ollama_base_url).rstrip("/")
        self.chat_model = chat_model or provider_settings.ollama_chat_model
        super().__init__(
            name="ollama",
            embedding_model_id=embedding_model or provider_settings.ollama_embedding_model,
            embedding_dimensions=provider_settings.ollama_embedding_dimensions,
        )
        self.timeout = provider_settings.ollama_timeout_seconds

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = 2048,
    ) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.chat_model,
            "prompt": prompt,
            "system": system_instruction or "",
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens or 2048,
            },
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", "")

    def generate_structured_json(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        system_instruction: Optional[str] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/api/generate"
        schema_instruction = ""
        if schema:
            schema_instruction = f"\nReturn valid JSON matching this schema:\n{json.dumps(schema)}"

        full_prompt = f"{prompt}\n{schema_instruction}\nStrictly reply with valid JSON only."
        payload = {
            "model": self.chat_model,
            "prompt": full_prompt,
            "system": system_instruction or "You are an expert AI system that only outputs JSON.",
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.1},
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            raw_text = resp.json().get("response", "{}")
            try:
                return json.loads(raw_text)
            except json.JSONDecodeError:
                cleaned = raw_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                return json.loads(cleaned.strip())

    def generate_embedding(self, text: str) -> List[float]:
        # Ollama supports /api/embeddings or /api/embed
        url = f"{self.base_url}/api/embeddings"
        payload = {
            "model": self.embedding_model_id,
            "prompt": text or "empty",
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            embedding = data.get("embedding", [])
            if not embedding:
                raise ValueError(f"Ollama returned empty embedding for model '{self.embedding_model_id}'.")
            return [float(v) for v in embedding]

    def generate_batch_embeddings(self, texts: List[str]) -> List[List[float]]:
        # Check if batch endpoint /api/embed is supported, else loop
        results = []
        for t in texts:
            results.append(self.generate_embedding(t))
        return results

    def check_health(self) -> Dict[str, Any]:
        start = time.time()
        try:
            with httpx.Client(timeout=4.0) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                latency = int((time.time() - start) * 1000)
                if resp.status_code == 200:
                    models = [m.get("name") for m in resp.json().get("models", [])]
                    has_chat = any(self.chat_model.split(":")[0] in m for m in models)
                    return {
                        "healthy": True,
                        "provider": "ollama",
                        "server": self.base_url,
                        "chatModel": self.chat_model,
                        "embeddingModel": self.embedding_model_id,
                        "availableModels": models,
                        "configuredChatModelInstalled": has_chat,
                        "dimensions": self.embedding_dimensions,
                        "latencyMs": latency,
                        "error": None,
                    }
                else:
                    return {
                        "healthy": False,
                        "provider": "ollama",
                        "server": self.base_url,
                        "chatModel": self.chat_model,
                        "embeddingModel": self.embedding_model_id,
                        "dimensions": self.embedding_dimensions,
                        "latencyMs": latency,
                        "error": f"Ollama HTTP {resp.status_code}: {resp.text}",
                    }
        except Exception as e:
            latency = int((time.time() - start) * 1000)
            return {
                "healthy": False,
                "provider": "ollama",
                "server": self.base_url,
                "chatModel": self.chat_model,
                "embeddingModel": self.embedding_model_id,
                "dimensions": self.embedding_dimensions,
                "latencyMs": latency,
                "error": f"Ollama connection error: {str(e)}",
            }
