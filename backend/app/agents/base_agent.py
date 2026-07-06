from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.llm import LLMProvider, get_llm_provider
from app.core.config import settings
from app.core.logging import logger


@dataclass
class AgentMetadata:
    """Describes an agent's identity and capabilities."""
    name: str
    role: str
    description: str
    agent_type: str
    version: str = "1.0.0"
    next_agent: Optional[str] = None
    supported_intents: List[str] = field(default_factory=list)


@dataclass
class AgentOutput:
    """Standardised output format returned by every agent execution."""
    success: bool
    data: Dict[str, Any]                   # The structured result payload
    confidence: float = 0.0
    next_agent: Optional[str] = None
    execution_time_ms: int = 0
    tokens_used: int = 0
    llm_provider: Optional[str] = None
    model_used: Optional[str] = None
    error: Optional[str] = None


class BaseAgent(ABC):
    """
    Abstract base class for all OpsPilot AI agents.

    Every agent in the autonomous workforce must extend this class.
    Provides:
        - Shared metadata interface
        - LLM provider access (injected, never instantiated in agent code)
        - Structured logging via ExecutionLogger
        - Standard execute() contract with retry support

    Architecture rule: Business logic belongs in execute_core().
    Infrastructure (logging, retry, provider selection) belongs here in BaseAgent.
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self._llm: LLMProvider = llm_provider or get_llm_provider()

    @property
    @abstractmethod
    def metadata(self) -> AgentMetadata:
        """Return the agent's identity metadata."""
        ...

    @abstractmethod
    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        """
        Core execution logic. Implemented by each concrete agent.
        Should NOT handle logging or retries — those are managed by execute().
        """
        ...

    async def execute(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        """
        Public execution entry point. Wraps execute_core() with:
        - Structured logging via ExecutionLogger
        - Retry handling for LLM failures
        - Standardised error capture

        Agents should always be invoked via execute(), never execute_core() directly.
        """
        import time
        from app.utils.execution_logger import ExecutionLogger
        from app.utils.retry import with_retry
        from app.llm.provider import LLMProviderError

        logger.info(
            f"[{self.metadata.name}] Starting execution — input keys: {list(input_data.keys())}"
        )

        if db is None:
            # Run without DB logging (e.g. quick test mode)
            return await self._run_with_retry(input_data, db)

        async with ExecutionLogger(
            db=db,
            agent_name=self.metadata.name,
            agent_type=self.metadata.agent_type,
            input_data=input_data,
            llm_provider=self._llm.provider_name,
            model_used=settings.LLM_MODEL,
        ) as log:
            output = await self._run_with_retry(input_data, db)
            log.set_output(
                output_data=output.data,
                confidence=output.confidence,
                next_agent=output.next_agent,
                tokens_used=output.tokens_used,
            )
            return output

    async def _run_with_retry(
        self, input_data: Dict[str, Any], db: Optional[Session]
    ) -> AgentOutput:
        from app.utils.retry import with_retry
        from app.llm.provider import LLMProviderError

        return await with_retry(
            self.execute_core,
            input_data,
            db,
            max_attempts=settings.AGENT_MAX_RETRIES,
            backoff_factor=2.0,
            exceptions=(LLMProviderError, ValueError),
        )

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def role(self) -> str:
        return self.metadata.role

    def __repr__(self) -> str:
        return f"<Agent: {self.metadata.name} v{self.metadata.version}>"
