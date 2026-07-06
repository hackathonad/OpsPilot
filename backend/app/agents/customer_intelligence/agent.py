import json
import re
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.customer_intelligence.schemas import (
    EmailAnalysisInput,
    EmailAnalysisOutput,
    SUPPORTED_INTENTS,
    PRIORITY_LEVELS,
)
from app.agents.customer_intelligence.prompts import SYSTEM_PROMPT, build_user_prompt
from app.llm.provider import LLMProvider, LLMProviderError
from app.llm import LLMMessage
from app.core.config import settings
from app.core.logging import logger


class CustomerIntelligenceAgent(BaseAgent):
    """
    Customer Intelligence Agent — the first agent in the OpsPilot AI workforce.

    Responsibilities:
    - Receive an incoming customer email (raw text or DB record ID)
    - Use an LLM to understand intent, extract entities, determine priority
    - Return structured JSON compatible with downstream agents
    - Route to the next appropriate agent based on detected intent

    This agent DOES NOT modify any inventory or send any emails.
    It is a pure intelligence/classification agent.
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Customer Intelligence Agent",
            role="Email Analyst & Intent Classifier",
            description=(
                "Analyses incoming customer emails using an LLM to extract structured "
                "intent, priority, product mentions, and quantities. Routes the result "
                "to the appropriate downstream agent."
            ),
            agent_type="customer_intelligence",
            version="1.0.0",
            next_agent="Inventory Agent",
            supported_intents=SUPPORTED_INTENTS,
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        """
        Core execution logic:
        1. Parse and validate input
        2. Optionally load email from DB if email_id provided
        3. Build LLM messages
        4. Call LLM via provider
        5. Parse JSON response
        6. Validate and return structured output
        """
        # Step 1: Parse input
        try:
            payload = EmailAnalysisInput(**input_data)
        except Exception as e:
            raise ValueError(f"Invalid input for Customer Intelligence Agent: {e}")

        # Step 2: Load from DB if email_id provided
        if payload.email_id and db:
            payload = await self._load_from_db(payload, db)

        if not payload.body or not payload.body.strip():
            raise ValueError("Email body cannot be empty")

        # Step 3: Build prompt messages
        messages = [
            LLMMessage(role="system", content=SYSTEM_PROMPT),
            LLMMessage(
                role="user",
                content=build_user_prompt(
                    body=payload.body,
                    sender_name=payload.sender_name or "Unknown",
                    sender_email=payload.sender_email or "unknown@unknown.com",
                    subject=payload.subject or "No Subject",
                ),
            ),
        ]

        # Step 4: Call LLM
        logger.info(
            f"[CustomerIntelligenceAgent] Calling {self._llm.provider_name} "
            f"with model {settings.LLM_MODEL}"
        )
        llm_response = await self._llm.complete(
            messages=messages,
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

        # Step 5: Parse JSON response
        analysis = self._parse_llm_response(llm_response.content)

        # Step 6: Validate and enrich
        analysis = self._validate_and_enrich(analysis, payload)

        # Build output
        output_data = {**analysis, "raw_llm_response": llm_response.content}
        confidence = float(analysis.get("confidence", 0.5))

        logger.info(
            f"[CustomerIntelligenceAgent] Analysis complete — "
            f"intent={analysis.get('intent')}, priority={analysis.get('priority')}, "
            f"confidence={confidence:.2f}, next={analysis.get('next_agent')}"
        )

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=confidence,
            next_agent=analysis.get("next_agent"),
            tokens_used=llm_response.tokens_used,
            llm_provider=llm_response.provider,
            model_used=llm_response.model,
        )

    async def _load_from_db(
        self, payload: EmailAnalysisInput, db: Session
    ) -> EmailAnalysisInput:
        """Load CustomerEmail from DB and merge into payload."""
        from app.models.customer_email import CustomerEmail
        email_record = db.query(CustomerEmail).filter(
            CustomerEmail.id == payload.email_id
        ).first()
        if not email_record:
            raise ValueError(f"CustomerEmail ID {payload.email_id} not found")

        return EmailAnalysisInput(
            email_id=payload.email_id,
            sender_name=getattr(email_record, "customer_name", None) or payload.sender_name,
            sender_email=getattr(email_record, "sender", None) or payload.sender_email,
            subject=getattr(email_record, "subject", None) or payload.subject,
            body=getattr(email_record, "body", None) or payload.body,
        )

    def _parse_llm_response(self, raw: str) -> Dict[str, Any]:
        """
        Extract and parse JSON from LLM response.
        Handles both bare JSON and JSON wrapped in code fences.
        Raises ValueError if parsing fails (triggers retry in BaseAgent).
        """
        # Strip code fences if present (```json ... ``` or ``` ... ```)
        cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip()
        cleaned = re.sub(r"```\s*$", "", cleaned).strip()

        # Try to find the first JSON object in the response
        json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if not json_match:
            raise ValueError(
                f"LLM response does not contain valid JSON. Response: {raw[:200]}"
            )

        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Failed to parse LLM JSON response: {e}. "
                f"Raw response snippet: {raw[:300]}"
            )

    def _validate_and_enrich(
        self, data: Dict[str, Any], payload: EmailAnalysisInput
    ) -> Dict[str, Any]:
        """Validate LLM output fields and fill in any gaps."""

        # Ensure intent is valid
        if data.get("intent") not in SUPPORTED_INTENTS:
            logger.warning(
                f"[CustomerIntelligenceAgent] LLM returned unknown intent "
                f"'{data.get('intent')}' — defaulting to 'General Question'"
            )
            data["intent"] = "General Question"

        # Ensure priority is valid
        if data.get("priority") not in PRIORITY_LEVELS:
            data["priority"] = "medium"

        # Ensure products/quantities are lists of same length
        products = data.get("products", [])
        quantities = data.get("quantities", [])
        if not isinstance(products, list):
            products = []
        if not isinstance(quantities, list):
            quantities = []
        # Pad quantities to match products length
        while len(quantities) < len(products):
            quantities.append(1)
        data["products"] = products
        data["quantities"] = quantities[:len(products)]

        # Ensure confidence is a float in range
        try:
            conf = float(data.get("confidence", 0.5))
            data["confidence"] = max(0.0, min(1.0, conf))
        except (TypeError, ValueError):
            data["confidence"] = 0.5

        # Fill in sender info from payload if LLM missed it
        if not data.get("email") or data["email"] == "unknown@unknown.com":
            if payload.sender_email:
                data["email"] = payload.sender_email
        if not data.get("customer_name") or data["customer_name"] == "Unknown":
            if payload.sender_name:
                data["customer_name"] = payload.sender_name

        # Ensure next_agent is set
        if not data.get("next_agent"):
            data["next_agent"] = "Inventory Agent"

        # Ensure summary exists
        if not data.get("summary"):
            data["summary"] = f"Customer email with intent: {data.get('intent', 'Unknown')}"

        return data


# Module-level singleton
customer_intelligence_agent = CustomerIntelligenceAgent()
