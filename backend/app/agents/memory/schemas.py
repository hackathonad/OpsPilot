from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class MemoryAgentInput(BaseModel):
    workflow_log_id: Optional[int] = Field(default=None, description="Workflow to compare against history")
    range_days: int = Field(default=90, ge=1, le=365, description="Historical lookback window")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum number of patterns to return")
    retrain: bool = Field(default=False, description="Persist a new learning snapshot")

    model_config = ConfigDict(extra="ignore")


class MemoryPatternItem(BaseModel):
    workflow_log_id: int
    workflow_name: str
    status: str
    trigger_type: str
    similarity_score: float
    execution_count: int
    successful_executions: int
    failed_executions: int
    average_execution_time_ms: float
    approval_auto_count: int
    approval_manual_count: int
    inventory_shortage_count: int
    supplier_delay_count: int
    customer_request_count: int
    common_agents: List[str] = Field(default_factory=list)
    lessons: List[str] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    last_seen: datetime

    model_config = ConfigDict(from_attributes=True)


class MemoryLessonItem(BaseModel):
    category: str
    title: str
    lesson: str
    evidence_count: int
    confidence: float
    examples: List[str] = Field(default_factory=list)


class MemoryRecommendationItem(BaseModel):
    title: str
    recommendation: str
    rationale: str
    priority: str
    confidence: float
    source_pattern: str


class MemoryWorkflowsResponse(BaseModel):
    items: List[MemoryPatternItem]
    total: int
    current_workflow: Optional[MemoryPatternItem] = None
    frequent_failures: List[MemoryPatternItem] = Field(default_factory=list)
    frequent_successes: List[MemoryPatternItem] = Field(default_factory=list)
    confidence_improvement: float = 0.0
    retrained_at: Optional[datetime] = None


class MemoryLessonsResponse(BaseModel):
    items: List[MemoryLessonItem]
    total: int


class MemoryRecommendationsResponse(BaseModel):
    items: List[MemoryRecommendationItem]
    total: int
    confidence_improvement: float = 0.0


class MemoryRetrainResponse(BaseModel):
    retrained: bool
    snapshot_id: Optional[int] = None
    workflow_log_id: Optional[int] = None
    confidence_improvement: float = 0.0
    workflows: List[MemoryPatternItem] = Field(default_factory=list)
    lessons: List[MemoryLessonItem] = Field(default_factory=list)
    recommendations: List[MemoryRecommendationItem] = Field(default_factory=list)
    message: str


class MemorySnapshot(BaseModel):
    workflow_patterns: List[MemoryPatternItem]
    frequent_failures: List[MemoryPatternItem]
    frequent_successes: List[MemoryPatternItem]
    lessons_learned: List[MemoryLessonItem]
    learned_recommendations: List[MemoryRecommendationItem]
    confidence_improvement: float
    current_workflow: Optional[MemoryPatternItem] = None
    retrained_at: Optional[datetime] = None
    summary: Dict[str, Any] = Field(default_factory=dict)
