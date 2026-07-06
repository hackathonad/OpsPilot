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
    from app.agents.analytics.agent import operations_analytics_agent
    from app.agents.executive_copilot.agent import executive_copilot_agent
    from app.agents.memory.agent import memory_agent
    return {
        "customer_intelligence": customer_intelligence_agent,
        "inventory": inventory_agent,
        "procurement": procurement_agent,
        "customer_response": customer_response_agent,
        "supervisor": supervisor_agent,
        "supplier_communication": supplier_communication_agent,
        "approval": approval_agent,
        "operations_analytics": operations_analytics_agent,
        "executive_copilot": executive_copilot_agent,
        "memory": memory_agent,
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
