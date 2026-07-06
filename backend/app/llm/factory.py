from app.llm.provider import LLMProvider, LLMProviderError
from app.core.config import settings
from app.core.logging import logger


def get_llm_provider() -> LLMProvider:
    """
    Factory function: returns the configured LLM provider instance.
    Reads LLM_PROVIDER from settings — switch between 'groq' and 'openrouter'
    without changing any business/agent code.
    """
    provider_name = settings.LLM_PROVIDER.lower().strip()

    if provider_name == "groq":
        from app.llm.groq import GroqProvider
        logger.info("[LLMFactory] Using Groq provider")
        return GroqProvider()

    elif provider_name == "openrouter":
        from app.llm.openrouter import OpenRouterProvider
        logger.info("[LLMFactory] Using OpenRouter provider")
        return OpenRouterProvider()

    else:
        raise LLMProviderError(
            provider_name,
            f"Unknown LLM_PROVIDER '{provider_name}'. Supported: 'groq', 'openrouter'"
        )
