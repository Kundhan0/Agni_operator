"""OpenAI-compatible external LLM provider with retries, rate-limit handling, and timeouts."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import Settings
from app.llm.base import (
    BaseLLMProvider,
    LLMConfigError,
    LLMMessage,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponse,
    LLMTimeoutError,
    LLMToolCall,
)

logger = logging.getLogger("agni_operator.llm")


class OpenAICompatibleProvider(BaseLLMProvider):
    """Supports any OpenAI-compatible `/chat/completions` endpoint."""

    def __init__(self, settings: Settings) -> None:
        self.provider_name = settings.llm_provider_name
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model_name = settings.llm_model_name
        self._api_key = settings.llm_api_key.strip()
        self.timeout_seconds = settings.llm_timeout_seconds
        self.max_retries = max(1, settings.llm_max_retries)
        self.default_temperature = settings.llm_temperature
        self.default_max_tokens = settings.llm_max_tokens

    def _is_local_endpoint(self) -> bool:
        lower = self.base_url.lower()
        return any(host in lower for host in ("localhost", "127.0.0.1", "host.docker.internal", "://ollama", "://vllm"))

    def is_configured(self) -> bool:
        return bool(self.base_url and self.model_name and (self._api_key or self._is_local_endpoint()))

    def _serialize_messages(self, messages: List[LLMMessage]) -> List[Dict[str, Any]]:
        serialized: List[Dict[str, Any]] = []
        for m in messages:
            item: Dict[str, Any] = {"role": m.role}
            if m.content is not None:
                item["content"] = m.content
            if m.name:
                item["name"] = m.name
            if m.tool_call_id:
                item["tool_call_id"] = m.tool_call_id
            if m.tool_calls:
                item["tool_calls"] = m.tool_calls
            serialized.append(item)
        return serialized

    async def _post_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_configured():
            raise LLMConfigError(
                f"LLM provider '{self.provider_name}' is not configured with an API key."
            )

        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        url = f"{self.base_url}/chat/completions"

        @retry(
            retry=retry_if_exception_type((LLMRateLimitError, LLMTimeoutError, httpx.TransportError)),
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            reraise=True,
        )
        async def _send() -> Dict[str, Any]:
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(url, headers=headers, json=payload)
            except httpx.TimeoutException as exc:
                logger.warning("LLM request timed out after %.1fs", self.timeout_seconds)
                raise LLMTimeoutError("External LLM request timed out.") from exc
            except httpx.HTTPError as exc:
                logger.warning("LLM transport error: %s", type(exc).__name__)
                raise LLMProviderError(f"Transport error communicating with LLM provider: {type(exc).__name__}") from exc

            if resp.status_code == 429:
                logger.warning("LLM provider rate limit hit (HTTP 429).")
                raise LLMRateLimitError("Upstream LLM rate limit exceeded (HTTP 429).")
            if resp.status_code >= 500:
                logger.warning("LLM provider server error: HTTP %d", resp.status_code)
                raise LLMTimeoutError(f"Upstream LLM temporary server error (HTTP {resp.status_code}).")
            if resp.status_code >= 400:
                logger.error("LLM provider rejected request: HTTP %d", resp.status_code)
                raise LLMProviderError(f"LLM provider error (HTTP {resp.status_code}).")

            return resp.json()

        return await _send()

    async def chat_completion(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        payload: Dict[str, Any] = {
            "model": self.model_name,
            "messages": self._serialize_messages(messages),
            "temperature": self.default_temperature if temperature is None else temperature,
            "max_tokens": self.default_max_tokens if max_tokens is None else max_tokens,
        }
        if "integrate.api.nvidia.com" in self.base_url.lower() and "nemotron" in self.model_name.lower():
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        data = await self._post_completion(payload)
        choices = data.get("choices") or []
        if not choices:
            raise LLMProviderError("LLM response contained no choices.")

        first = choices[0]
        msg = first.get("message") or {}
        raw_tool_calls = msg.get("tool_calls") or []
        parsed_tools: List[LLMToolCall] = []

        for tc in raw_tool_calls:
            fn = tc.get("function") or {}
            raw_args = fn.get("arguments", "{}")
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                parsed_args = {"raw": raw_args}
            parsed_tools.append(
                LLMToolCall(
                    id=tc.get("id", ""),
                    name=fn.get("name", ""),
                    arguments=parsed_args,
                )
            )

        return LLMResponse(
            content=(msg.get("content") or "").strip(),
            model=data.get("model", self.model_name),
            provider=self.provider_name,
            tool_calls=parsed_tools,
            usage=data.get("usage") or {},
            finish_reason=first.get("finish_reason", "stop"),
        )

    async def health_check(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "base_url": self.base_url,
            "model": self.model_name,
            "configured": self.is_configured(),
            "mode": "external_api" if self.is_configured() else "grounded_fallback_only",
        }
