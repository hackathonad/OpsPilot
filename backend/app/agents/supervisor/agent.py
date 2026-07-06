from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.supervisor.coordinator import WorkflowCoordinator


class SupervisorAgent(BaseAgent):
    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Supervisor Agent",
            role="Workflow Orchestrator",
            description=(
                "Coordinates workflow execution, dispatches specialized agents, "
                "tracks workflow state, retries failures, and produces workflow summaries."
            ),
            agent_type="supervisor",
            version="1.0.0",
            next_agent=None,
            supported_intents=["workflow_orchestration"],
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        if db is None:
            raise ValueError("Supervisor Agent requires a database session")
        coordinator = WorkflowCoordinator(db=db)
        result = await coordinator.run_customer_order_workflow(input_data)
        return AgentOutput(
            success=result.get("status") == "success",
            data=result,
            confidence=1.0,
            next_agent=None,
            tokens_used=0,
            llm_provider="none",
            model_used="deterministic",
            error=result.get("error"),
        )


supervisor_agent = SupervisorAgent()
