# Customer Intelligence Agent package
from app.agents.customer_intelligence.agent import CustomerIntelligenceAgent, customer_intelligence_agent
from app.agents.customer_intelligence.schemas import EmailAnalysisInput, EmailAnalysisOutput

__all__ = [
    "CustomerIntelligenceAgent",
    "customer_intelligence_agent",
    "EmailAnalysisInput",
    "EmailAnalysisOutput",
]
