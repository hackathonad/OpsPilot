from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.base_agent import AgentOutput
from app.agents.customer_intelligence import customer_intelligence_agent
from app.agents.customer_response.agent import customer_response_agent
from app.agents.inventory.agent import inventory_agent
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.agents.procurement.agent import procurement_agent
from app.agents.supplier_communication.agent import supplier_communication_agent
from app.agents.approval.agent import approval_agent
from app.agents.analytics.agent import operations_analytics_agent
from app.models.agent_execution import AgentExecution


class AgentDispatcher:
    def __init__(self, db: Session, workflow_log_id: int):
        self.db = db
        self.workflow_log_id = workflow_log_id

    async def dispatch(self, agent_type: str, input_data: Dict[str, Any]) -> AgentOutput:
        WorkflowEventLogger.log_event(
            self.db,
            self.workflow_log_id,
            "SUPERVISOR_DISPATCH",
            f"Dispatching agent_type={agent_type}.",
        )

        if agent_type == "customer_intelligence":
            output = await customer_intelligence_agent.execute(input_data=input_data, db=self.db)
        elif agent_type == "inventory":
            output = await inventory_agent.execute(input_data=input_data, db=self.db)
        elif agent_type == "procurement":
            output = await procurement_agent.execute(input_data=input_data, db=self.db)
        elif agent_type == "customer_response":
            output = await customer_response_agent.execute(input_data=input_data, db=self.db)
        elif agent_type == "supplier_communication":
            # Inject workflow_log_id so the agent can write event logs
            enriched = {**input_data, "workflow_log_id": self.workflow_log_id}
            output = await supplier_communication_agent.execute(
                input_data=enriched, db=self.db
            )
        elif agent_type == "approval":
            enriched = {**input_data, "workflow_log_id": self.workflow_log_id}
            output = await approval_agent.execute(
                input_data=enriched, db=self.db
            )
        elif agent_type == "operations_analytics":
            # Direct pass-through execution
            output = await operations_analytics_agent.execute(
                input_data=input_data, db=self.db
            )
        else:
            raise ValueError(f"Unknown agent_type '{agent_type}'")

        self._link_latest_execution(agent_type)
        return output

    def _link_latest_execution(self, agent_type: str) -> None:
        execution = (
            self.db.query(AgentExecution)
            .filter(AgentExecution.agent_type == agent_type)
            .order_by(AgentExecution.created_at.desc())
            .first()
        )
        if execution:
            execution.workflow_log_id = self.workflow_log_id
            self.db.add(execution)
            self.db.commit()
