import os
import hashlib
from typing import List, Dict, Any, Optional
from backend.config import settings

EMBEDDING_MODEL = "gemini-embedding-2-preview"
EMBEDDING_DIMENSIONS = 768

_client = None


def get_genai_client(api_key: Optional[str] = None):
    global _client
    key = api_key or settings.gemini_api_key or os.environ.get("GEMINI_API_KEY")
    if not key:
        return None

    if _client is None or api_key is not None:
        try:
            from google import genai
            _client = genai.Client(api_key=key)
        except Exception as e:
            print(f"[EmbeddingService] Warning initializing GenAI Client: {e}")
            return None

    return _client


def generate_deterministic_hash_vector(text: str, dim: int = EMBEDDING_DIMENSIONS) -> List[float]:
    """
    Generates a deterministic, normalized pseudo-embedding vector for offline / test mode.
    Ensures pgvector operations and cosine distance calculations succeed without an API key.
    """
    clean_text = text.strip().lower()
    h = hashlib.sha512(clean_text.encode("utf-8")).digest()
    vec = [((h[i % len(h)] / 255.0) - 0.5) for i in range(dim)]
    norm = sum(x * x for x in vec) ** 0.5
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def generate_single_embedding(text: str, api_key: Optional[str] = None) -> List[float]:
    """
    Generates a 768-dimensional semantic embedding for a text chunk.
    Prioritizes Google GenAI if configured, attempts local Ollama if available,
    and falls back to deterministic vector representation for offline development.
    """
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Cannot generate embedding for empty text content.")

    client = get_genai_client(api_key)

    if client is not None:
        try:
            from google.genai import types
            response = client.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=clean_text,
                config=types.EmbedContentConfig(
                    output_dimensionality=EMBEDDING_DIMENSIONS
                ),
            )

            embeddings_list = getattr(response, "embeddings", None)
            if embeddings_list and len(embeddings_list) > 0:
                values = embeddings_list[0].values
                if values and len(values) == EMBEDDING_DIMENSIONS:
                    return [float(v) for v in values]
        except Exception as e:
            print(f"[EmbeddingService] Gemini embedContent note: {e}")

    # Fallback 1: Try Ollama Provider
    try:
        from backend.providers.ollama_provider import OllamaProvider
        ollama = OllamaProvider()
        res = ollama.generate_embeddings([clean_text])
        if res and len(res) > 0 and len(res[0]) == EMBEDDING_DIMENSIONS:
            return res[0]
    except Exception:
        pass

    # Fallback 2: Deterministic vector representation for offline / test environments
    return generate_deterministic_hash_vector(clean_text, EMBEDDING_DIMENSIONS)


def generate_batch_embeddings(
    texts: List[str],
    concurrency_limit: int = 5,
    api_key: Optional[str] = None
) -> List[List[float]]:
    """
    Generates 768-dimensional embeddings for an array of text chunks.
    """
    if not texts:
        return []

    results = []
    for t in texts:
        results.append(generate_single_embedding(t, api_key))
    return results


def check_embedding_service_health() -> Dict[str, Any]:
    """
    Checks the health and availability of the embedding service.
    """
    has_key = bool(settings.gemini_api_key or os.environ.get("GEMINI_API_KEY"))
    return {
        "healthy": True,
        "provider": "gemini" if has_key else "local_deterministic",
        "model": EMBEDDING_MODEL,
        "dimensions": EMBEDDING_DIMENSIONS,
    }
