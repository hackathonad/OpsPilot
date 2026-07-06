from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from app.models.base import Base


class AgentExecution(Base):
    """
    Records every agent execution — input, output, timing, LLM metadata, and status.
    This is the central audit trail for the autonomous AI workforce.
    """
    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, index=True, nullable=False)        # e.g. "Customer Intelligence Agent"
    agent_type = Column(String, index=True, nullable=False)        # e.g. "customer_intelligence"
    status = Column(String, default="started", index=True)         # started, completed, failed
    input_data = Column(JSON, nullable=True)                       # raw input dict
    output_data = Column(JSON, nullable=True)                      # structured output dict
    error_message = Column(Text, nullable=True)                    # failure reason if failed
    workflow_log_id = Column(Integer, ForeignKey("workflow_logs.id"), nullable=True)
    execution_time_ms = Column(Integer, nullable=True)             # wall-clock duration
    tokens_used = Column(Integer, default=0)
    confidence_score = Column(Float, nullable=True)                # 0.0 – 1.0 LLM self-reported
    next_agent = Column(String, nullable=True)                     # which agent runs after this
    llm_provider = Column(String, nullable=True)                   # "groq" / "openrouter"
    model_used = Column(String, nullable=True)                     # exact model string
    success = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    workflow_log = relationship("WorkflowLog", back_populates="agent_executions")
