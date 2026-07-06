from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class AgentRunRequest(BaseModel):
    """Request body to trigger agent execution."""
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    subject: Optional[str] = None
    body: str
    email_id: Optional[int] = None


class AgentRunResponse(BaseModel):
    """Response from a successful agent run."""
    execution_id: Optional[int] = None
    agent_name: str
    success: bool
    confidence: float
    next_agent: Optional[str] = None
    execution_time_ms: int
    tokens_used: int
    llm_provider: Optional[str] = None
    model_used: Optional[str] = None
    data: dict
    error: Optional[str] = None


class AgentExecutionRecord(BaseModel):
    """Serialised AgentExecution DB record for API responses."""
    id: int
    agent_name: str
    agent_type: str
    status: str
    success: bool
    confidence_score: Optional[float] = None
    next_agent: Optional[str] = None
    execution_time_ms: Optional[int] = None
    tokens_used: int
    llm_provider: Optional[str] = None
    model_used: Optional[str] = None
    error_message: Optional[str] = None
    input_data: Optional[dict] = None
    output_data: Optional[dict] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedExecutions(BaseModel):
    items: List[AgentExecutionRecord]
    total: int
    page: int
    page_size: int


class AgentStatsResponse(BaseModel):
    """Aggregate statistics for all agent executions."""
    total_executions: int
    successful_executions: int
    failed_executions: int
    success_rate: float
    avg_confidence: float
    avg_execution_time_ms: float
    total_tokens_used: int
    executions_today: int


class AgentInfo(BaseModel):
    """Metadata about a registered agent."""
    name: str
    role: str
    description: str
    agent_type: str
    version: str
    next_agent: Optional[str] = None
    supported_intents: List[str] = []
    status: str = "active"
