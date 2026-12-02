"""
Ollama local LLM provider implementation.
Ollama must be running locally at OLLAMA_BASE_URL.
"""

from __future__ import annotations

import logging
from typing import Any, List

import httpx

from app.config import settings
from app.llm.base import BaseLLMProvider, LLMMessage, LLMResponse

logger = logging.getLogger(__name__)


class OllamaProvider(BaseLLMProvider):
    """Ollama local LLM provider."""

    def __init__(self):
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model_name = settings.ollama_model
        logger.info("OllamaProvider initialized: %s / %s", self.base_url, self.model_name)

    async def is_available(self) -> bool:
        """Check if Ollama server is running and model is available."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    model_names = [m.get("name", "") for m in models]
                    if self.model_name in model_names:
                        return True
                    # Ollama reports tagged names (for example, qwen2.5:3b).
                    # Permit an untagged configured model to match any installed tag.
                    return ":" not in self.model_name and any(
                        name.split(":", 1)[0] == self.model_name for name in model_names
                    )
        except Exception:
            pass
        return False

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a response using Ollama."""
        if not await self.is_available():
            raise RuntimeError(
                f"Ollama is not available at {self.base_url}. "
                f"Ensure Ollama is running and model '{self.model_name}' is pulled."
            )

        # Convert messages to Ollama format
        ollama_messages = [
            {"role": msg.role if msg.role != "system" else "system", "content": msg.content}
            for msg in messages
        ]

        payload = {
            "model": self.model_name,
            "messages": ollama_messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=240.0) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = data.get("message", {}).get("content", "")
                return LLMResponse(
                    content=content,
                    model=self.model_name,
                    provider="ollama",
                    prompt_tokens=data.get("prompt_eval_count", 0),
                    completion_tokens=data.get("eval_count", 0),
                )
        except httpx.TimeoutException as exc:
            logger.error("Ollama request timed out after 240 seconds.")
            raise RuntimeError("Ollama request timed out after 240 seconds.") from exc
        except httpx.HTTPError as exc:
            detail = str(exc) or type(exc).__name__
            logger.error("Ollama HTTP error: %s", detail)
            raise RuntimeError(f"Ollama request failed: {detail}") from exc


# ── Provider Factory ──────────────────────────────────────────────────────────

def get_llm_provider() -> BaseLLMProvider:
    """Return the configured LLM provider."""
    from app.llm.gemini import GeminiProvider

    provider_name = settings.llm_provider.lower()
    if provider_name == "gemini":
        return GeminiProvider()
    elif provider_name == "ollama":
        return OllamaProvider()
    else:
        logger.warning("Unknown LLM_PROVIDER '%s'. Falling back to Gemini.", provider_name)
        return GeminiProvider()
