"""
EmailComposer
=============
Calls the LLM to produce a natural, personalised version of the
pre-filled template body. Falls back to the template verbatim if
the LLM is unavailable.

The LLM's ONLY job here is writing style/naturalness — it makes
zero business decisions.
"""
from typing import List, Optional

from app.llm import LLMMessage
from app.llm.provider import LLMProvider
from app.core.logging import logger


SYSTEM_PROMPT = (
    "You are a professional Customer Success executive at OpsPilot AI, "
    "a B2B operations platform. Your job is to review a pre-written "
    "customer email draft and return a polished, warm, and professional "
    "version of ONLY the email body.\n\n"
    "Rules:\n"
    "- Keep ALL factual information exactly as provided (quantities, dates, product names).\n"
    "- Do NOT add, remove, or change any business facts.\n"
    "- Improve tone, grammar, and readability only.\n"
    "- Return ONLY the email body text — no subject line, no metadata.\n"
    "- Keep the same closing signature block.\n"
    "- Respond in English only."
)


def _build_compose_prompt(draft_body: str, customer_name: str, situation: str) -> str:
    return (
        f"SITUATION: {situation}\n"
        f"CUSTOMER NAME: {customer_name}\n\n"
        f"DRAFT EMAIL BODY:\n---\n{draft_body}\n---\n\n"
        "Please return the polished email body only."
    )


class EmailComposer:
    """
    Uses the LLM to polish a template-rendered email body.
    Safe fallback: returns the original template body if LLM fails.
    """

    def __init__(self, llm_provider: LLMProvider):
        self._llm = llm_provider

    async def compose(
        self,
        draft_body: str,
        customer_name: str,
        situation: str,
        model: str = "llama-3.1-8b-instant",
        temperature: float = 0.4,
    ) -> tuple[str, int]:
        """
        Returns (polished_body, tokens_used).
        Falls back to draft_body on any error.
        """
        messages: List[LLMMessage] = [
            LLMMessage(role="system", content=SYSTEM_PROMPT),
            LLMMessage(
                role="user",
                content=_build_compose_prompt(draft_body, customer_name, situation),
            ),
        ]

        try:
            logger.info(
                f"[EmailComposer] Calling LLM to polish email for situation={situation}"
            )
            response = await self._llm.complete(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=600,
            )
            polished = response.content.strip()
            if not polished:
                raise ValueError("LLM returned empty response")
            return polished, response.tokens_used

        except Exception as exc:
            logger.warning(
                f"[EmailComposer] LLM polish failed ({exc}). Using template body verbatim."
            )
            return draft_body, 0
