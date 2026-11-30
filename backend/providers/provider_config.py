"""
Model Provider Configuration
Settings for Gemini, Ollama, active provider routing, and failover behavior.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class ProviderSettings(BaseSettings):
    # Primary & Fallback Provider ("gemini" | "ollama")
    ai_provider: str = Field(default_factory=lambda: os.environ.get("AI_PROVIDER", "gemini"))
    ai_fallback_provider: str = Field(default_factory=lambda: os.environ.get("AI_FALLBACK_PROVIDER", "ollama"))
    enable_auto_fallback: bool = True

    # Gemini Configurations
    gemini_api_key: str = Field(default_factory=lambda: os.environ.get("GEMINI_API_KEY", ""))
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-2-preview"
    gemini_embedding_dimensions: int = 768

    # Ollama Configurations
    ollama_base_url: str = Field(default_factory=lambda: os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"))
    ollama_chat_model: str = Field(default_factory=lambda: os.environ.get("OLLAMA_CHAT_MODEL", "qwen2.5:latest"))
    ollama_embedding_model: str = Field(default_factory=lambda: os.environ.get("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"))
    ollama_embedding_dimensions: int = 768
    ollama_timeout_seconds: float = 30.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


provider_settings = ProviderSettings()
