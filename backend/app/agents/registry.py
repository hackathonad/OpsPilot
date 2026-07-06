"""
Agent Registry
==============
Central registry of all available agents.
Import and register new agents here as the workforce grows.
"""
from typing import Dict, Type
from app.agents.base_agent import BaseAgent


def _build_registry() -> Dict[str, BaseAgent]:
    from app.agents.customer_intelligence.agent import customer_intelligence_agent
    from app.agents.inventory.agent import inventory_agent
    from app.agents.procurement.agent import procurement_agent
    from app.agents.customer_response.agent import customer_response_agent
    from app.agents.supervisor.agent import supervisor_agent
    from app.agents.supplier_communication.agent import supplier_communication_agent
    from app.agents.approval.agent import approval_agent
    return {
        "customer_intelligence": customer_intelligence_agent,
        "inventory": inventory_agent,
        "procurement": procurement_agent,
        "customer_response": customer_response_agent,
        "supervisor": supervisor_agent,
        "supplier_communication": supplier_communication_agent,
        "approval": approval_agent,
    }


# Lazy-loaded singleton registry
_registry: Dict[str, BaseAgent] | None = None


def get_registry() -> Dict[str, BaseAgent]:
    global _registry
    if _registry is None:
        _registry = _build_registry()
    return _registry


def get_agent(agent_type: str) -> BaseAgent:
    registry = get_registry()
    agent = registry.get(agent_type)
    if not agent:
        raise KeyError(
            f"Agent '{agent_type}' not found in registry. "
            f"Available: {list(registry.keys())}"
        )
    return agent
