from typing import List
import httpx
from app.llm.provider import LLMProvider, LLMMessage, LLMResponse, LLMProviderError
from app.core.config import settings
from app.core.logging import logger

GROQ_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider(LLMProvider):
    """
    Adapter for Groq's OpenAI-compatible chat completions API.
    Uses httpx for async HTTP requests.
    """

    @property
    def provider_name(self) -> str:
        return "groq"

    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        api_key = settings.GROQ_API_KEY
        if not api_key or api_key.startswith("placeholder_"):
            from app.llm.mock_helper import get_mock_response
            logger.info("[Groq] Using offline mock fallback completion (placeholder key)")
            return get_mock_response(messages, model, "groq")

        payload = {
            "model": model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        logger.info(f"[Groq] Sending completion request — model={model}, messages={len(messages)}")

        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            try:
                response = await client.post(GROQ_BASE_URL, json=payload, headers=headers)
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                body = e.response.text
                logger.error(f"[Groq] HTTP error {e.response.status_code}: {body}")
                if e.response.status_code == 401:
                    from app.llm.mock_helper import get_mock_response
                    logger.warning("[Groq] 401 unauthorized. Falling back to offline mock response.")
                    return get_mock_response(messages, model, "groq")
                raise LLMProviderError("groq", f"HTTP {e.response.status_code}: {body}", e.response.status_code)
            except httpx.RequestError as e:
                logger.error(f"[Groq] Connection error: {str(e)}")
                raise LLMProviderError("groq", f"Connection error: {str(e)}")

        data = response.json()
        content = data["choices"][0]["message"]["content"]
        tokens_used = data.get("usage", {}).get("total_tokens", 0)
        finish_reason = data["choices"][0].get("finish_reason", "stop")

        logger.info(f"[Groq] Completion received — tokens={tokens_used}, finish={finish_reason}")

        return LLMResponse(
            content=content,
            model=model,
            provider="groq",
            tokens_used=tokens_used,
            finish_reason=finish_reason,
        )
