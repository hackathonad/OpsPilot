from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ExecutiveCopilotChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    conversation_id: Optional[str] = Field(default=None, max_length=128)
    limit: int = Field(default=5, ge=1, le=10)

    model_config = ConfigDict(extra="ignore")


class ExecutiveCopilotSource(BaseModel):
    source_type: str
    source_id: Optional[int] = None
    title: str
    summary: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExecutiveCopilotTurn(BaseModel):
    execution_id: int
    question: str
    answer: str
    confidence: float
    sources: List[ExecutiveCopilotSource] = Field(default_factory=list)
    created_at: datetime
    intent: str

    model_config = ConfigDict(from_attributes=True)


class ExecutiveCopilotSuggestion(BaseModel):
    question: str
    category: str
    description: str


class ExecutiveCopilotResponse(BaseModel):
    conversation_id: str
    question: str
    answer: str
    confidence: float
    intent: str
    sources: List[ExecutiveCopilotSource] = Field(default_factory=list)
    suggestions: List[ExecutiveCopilotSuggestion] = Field(default_factory=list)
    summary: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime


class ExecutiveCopilotHistoryResponse(BaseModel):
    items: List[ExecutiveCopilotTurn]
    total: int


class ExecutiveCopilotContext(BaseModel):
    question: str
    intent: str
    time_window_days: int
    summary: Dict[str, Any] = Field(default_factory=dict)
    sections: Dict[str, Any] = Field(default_factory=dict)
    sources: List[ExecutiveCopilotSource] = Field(default_factory=list)
