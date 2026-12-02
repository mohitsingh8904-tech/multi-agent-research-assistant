"""
Google Gemini LLM provider implementation.
Uses Google's current GenAI SDK.
"""

from __future__ import annotations

import logging
from typing import Any, List

from google import genai
from google.genai import types

from app.config import settings
from app.llm.base import BaseLLMProvider, LLMMessage, LLMResponse

logger = logging.getLogger(__name__)


class GeminiProvider(BaseLLMProvider):
    """Google Gemini API provider."""

    def __init__(self):
        self.model_name = settings.gemini_model
        self._client = None
        if settings.gemini_api_key:
            self._client = genai.Client(api_key=settings.gemini_api_key)
            logger.info("GeminiProvider initialized with model: %s", self.model_name)
        else:
            logger.warning("GeminiProvider: GEMINI_API_KEY not set. Provider disabled.")

    async def is_available(self) -> bool:
        """Check if Gemini is configured."""
        return bool(settings.gemini_api_key and self._client is not None)

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a response using Gemini."""
        if not await self.is_available():
            raise RuntimeError(
                "Gemini API key not configured. Set GEMINI_API_KEY in your .env file."
            )

        # Keep system instructions separate from user content.
        system_text = ""
        user_text = ""

        for msg in messages:
            if msg.role == "system":
                system_text = msg.content
            elif msg.role == "user":
                user_text = msg.content
        try:
            response = await self._client.aio.models.generate_content(
                model=self.model_name,
                contents=user_text,
                config=types.GenerateContentConfig(
                    system_instruction=system_text or None,
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            content = response.text
            usage = response.usage_metadata if hasattr(response, "usage_metadata") else None
            return LLMResponse(
                content=content,
                model=self.model_name,
                provider="gemini",
                prompt_tokens=getattr(usage, "prompt_token_count", 0) if usage else 0,
                completion_tokens=getattr(usage, "candidates_token_count", 0) if usage else 0,
            )
        except Exception as exc:
            logger.error("Gemini generation failed: %s", exc)
            raise RuntimeError(f"Gemini generation failed: {exc}") from exc
