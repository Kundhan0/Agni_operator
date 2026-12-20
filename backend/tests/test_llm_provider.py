"""Unit tests for the configurable OpenAI-compatible LLM provider abstraction."""

from __future__ import annotations

import logging
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.core.config import SecretRedactingFilter, Settings
from app.llm.base import LLMMessage, LLMRateLimitError
from app.llm.factory import get_llm_provider
from app.llm.openai_compatible import OpenAICompatibleProvider
from app.services.llm_service import LLMService


def test_provider_configuration_and_redaction():
    settings = Settings(
        llm_provider_name="groq-compatible",
        llm_base_url="https://api.groq.com/openai/v1",
        llm_model_name="llama-3.3-70b-versatile",
        llm_api_key="sk-test-secret-1234567890",
    )
    provider = get_llm_provider(settings)
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.is_configured() is True
    assert provider.provider_name == "groq-compatible"
    assert provider.model_name == "llama-3.3-70b-versatile"

    # Verify log filter redacts API keys and Bearer tokens
    filt = SecretRedactingFilter()
    rec = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg="Authorization: Bearer sk-test-secret-1234567890 failed", args=(), exc_info=None,
    )
    filt.filter(rec)
    assert "sk-test-secret-1234567890" not in rec.msg
    assert "[REDACTED]" in rec.msg


@pytest.mark.asyncio
async def test_llm_service_unconfigured_returns_none():
    settings = Settings(llm_api_key="")
    svc = LLMService(settings)
    assert svc.is_available() is False
    resp = await svc.generate([LLMMessage(role="user", content="Hello")])
    assert resp is None


@pytest.mark.asyncio
async def test_llm_provider_handles_tool_call_response():
    settings = Settings(
        llm_api_key="sk-mock-key-123456789",
        llm_max_retries=1,
    )
    provider = OpenAICompatibleProvider(settings)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "model": "gpt-4o-mini",
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "get_zone_occupancy",
                                "arguments": '{"room_query": "Server Room"}',
                            },
                        }
                    ],
                },
            }
        ],
        "usage": {"total_tokens": 42},
    }

    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_resp)):
        out = await provider.chat_completion([LLMMessage(role="user", content="Check server room")])
        assert len(out.tool_calls) == 1
        assert out.tool_calls[0].name == "get_zone_occupancy"
        assert out.tool_calls[0].arguments == {"room_query": "Server Room"}


@pytest.mark.asyncio
async def test_llm_service_graceful_rate_limit_fallback():
    settings = Settings(
        llm_api_key="sk-mock-key-123456789",
        llm_max_retries=1,
    )
    svc = LLMService(settings)

    mock_resp = MagicMock()
    mock_resp.status_code = 429

    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_resp)):
        resp = await svc.generate([LLMMessage(role="user", content="Status?")])
        assert resp is not None
        assert resp.fallback_used is True
        assert "429" in (resp.error_detail or "")
