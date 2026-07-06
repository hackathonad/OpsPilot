from abc import ABC, abstractmethod
from typing import List, Dict, Any


class LLMMessage:
    """Represents a single chat message."""
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content

    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}


class LLMResponse:
    """Standardised response from any LLM provider."""
    def __init__(
        self,
        content: str,
        model: str,
        provider: str,
        tokens_used: int = 0,
        finish_reason: str = "stop",
    ):
        self.content = content
        self.model = model
        self.provider = provider
        self.tokens_used = tokens_used
        self.finish_reason = finish_reason


class LLMProvider(ABC):
    """
    Abstract base class for all LLM provider adapters.
    Any provider (OpenRouter, Groq, OpenAI, Anthropic…) must implement this interface.
    Business logic in agents never imports a concrete provider directly — only this class.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name e.g. 'groq', 'openrouter'."""
        ...

    @abstractmethod
    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        """
        Send a chat completion request and return a standardised LLMResponse.
        Raises LLMProviderError on failure.
        """
        ...


class LLMProviderError(Exception):
    """Raised when an LLM provider returns an error or cannot be reached."""
    def __init__(self, provider: str, message: str, status_code: int = 0):
        super().__init__(f"[{provider}] {message}")
        self.provider = provider
        self.status_code = status_code
