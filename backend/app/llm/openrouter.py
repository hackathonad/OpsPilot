from typing import List
import httpx
from app.llm.provider import LLMProvider, LLMMessage, LLMResponse, LLMProviderError
from app.core.config import settings
from app.core.logging import logger

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterProvider(LLMProvider):
    """
    Adapter for OpenRouter's OpenAI-compatible chat completions API.
    Supports hundreds of models (Claude, GPT-4, Mistral, Llama, etc.)
    through a single endpoint.
    """

    @property
    def provider_name(self) -> str:
        return "openrouter"

    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        api_key = settings.OPENROUTER_API_KEY
        if not api_key or api_key.startswith("placeholder_"):
            from app.llm.mock_helper import get_mock_response
            logger.info("[OpenRouter] Using offline mock fallback completion (placeholder key)")
            return get_mock_response(messages, model, "openrouter")

        payload = {
            "model": model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://opspilot.ai",      # Required by OpenRouter
            "X-Title": "OpsPilot AI",
        }

        logger.info(f"[OpenRouter] Sending completion request — model={model}, messages={len(messages)}")

        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            try:
                response = await client.post(OPENROUTER_BASE_URL, json=payload, headers=headers)
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                body = e.response.text
                logger.error(f"[OpenRouter] HTTP error {e.response.status_code}: {body}")
                if e.response.status_code == 401:
                    from app.llm.mock_helper import get_mock_response
                    logger.warning("[OpenRouter] 401 unauthorized. Falling back to offline mock response.")
                    return get_mock_response(messages, model, "openrouter")
                raise LLMProviderError("openrouter", f"HTTP {e.response.status_code}: {body}", e.response.status_code)
            except httpx.RequestError as e:
                logger.error(f"[OpenRouter] Connection error: {str(e)}")
                raise LLMProviderError("openrouter", f"Connection error: {str(e)}")

        data = response.json()
        content = data["choices"][0]["message"]["content"]
        tokens_used = data.get("usage", {}).get("total_tokens", 0)
        finish_reason = data["choices"][0].get("finish_reason", "stop")

        logger.info(f"[OpenRouter] Completion received — tokens={tokens_used}, finish={finish_reason}")

        return LLMResponse(
            content=content,
            model=model,
            provider="openrouter",
            tokens_used=tokens_used,
            finish_reason=finish_reason,
        )
