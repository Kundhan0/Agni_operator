"""LLM service wrapper enforcing graceful error handling and fallback behavior."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.core.config import Settings
from app.llm.base import BaseLLMProvider, LLMConfigError, LLMError, LLMMessage, LLMResponse
from app.llm.factory import get_llm_provider

logger = logging.getLogger("agni_operator.services.llm")


class LLMService:
    """High-level LLM service wrapping provider abstraction and safe fallback."""

    def __init__(self, settings: Settings, provider: Optional[BaseLLMProvider] = None) -> None:
        self.settings = settings
        self.provider = provider or get_llm_provider(settings)

    def is_available(self) -> bool:
        return self.provider.is_configured()

    async def status(self) -> Dict[str, Any]:
        return await self.provider.health_check()

    async def generate(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[LLMResponse]:
        if not self.provider.is_configured():
            return None
        try:
            return await self.provider.chat_completion(messages=messages, tools=tools)
        except LLMConfigError as exc:
            logger.info("External LLM unavailable (configuration): %s", exc)
            return None
        except LLMError as exc:
            logger.warning("External LLM failed cleanly, falling back to grounded synthesis: %s", exc)
            return LLMResponse(
                content="",
                model=self.provider.model_name,
                provider=self.provider.provider_name,
                fallback_used=True,
                error_detail=str(exc),
            )
