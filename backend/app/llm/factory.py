"""LLM provider factory."""

from __future__ import annotations

from app.core.config import Settings, get_settings
from app.llm.base import BaseLLMProvider
from app.llm.openai_compatible import OpenAICompatibleProvider


def get_llm_provider(settings: Settings | None = None) -> BaseLLMProvider:
    cfg = settings or get_settings()
    # All OpenAI-compatible endpoints (OpenAI, OpenRouter, Groq, Together, DeepSeek, Ollama, vLLM)
    # share the OpenAICompatibleProvider abstraction configured via .env.
    return OpenAICompatibleProvider(cfg)
