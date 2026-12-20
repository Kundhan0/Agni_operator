"""Abstract LLM provider interface and typed message/response contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class LLMError(Exception):
    """Base exception for LLM provider failures."""


class LLMConfigError(LLMError):
    """Raised when LLM provider configuration or credentials are missing/invalid."""


class LLMRateLimitError(LLMError):
    """Raised when upstream LLM returns HTTP 429 rate limit."""


class LLMTimeoutError(LLMError):
    """Raised when upstream LLM request times out."""


class LLMProviderError(LLMError):
    """Raised for unexpected upstream provider HTTP/payload errors."""


@dataclass
class LLMToolCall:
    id: str
    name: str
    arguments: Dict[str, Any]


@dataclass
class LLMMessage:
    role: str
    content: Optional[str] = None
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    tool_calls: List[LLMToolCall] = field(default_factory=list)
    usage: Dict[str, Any] = field(default_factory=dict)
    finish_reason: str = "stop"
    fallback_used: bool = False
    error_detail: Optional[str] = None


class BaseLLMProvider(ABC):
    """Provider abstraction allowing seamless switching across OpenAI-compatible APIs."""

    provider_name: str
    model_name: str

    @abstractmethod
    async def chat_completion(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Execute a chat completion request with optional tool schemas."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if non-empty credentials and endpoint are configured."""

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Return safe diagnostic status without exposing secrets."""
