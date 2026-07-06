from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date

from app.database.session import get_db
from app.agents.registry import get_registry
from app.agents.customer_intelligence import customer_intelligence_agent, EmailAnalysisInput
from app.models.agent_execution import AgentExecution
from app.schemas.agent_execution import (
    AgentRunRequest,
    AgentRunResponse,
    AgentExecutionRecord,
    PaginatedExecutions,
    AgentStatsResponse,
    AgentInfo,
)
from app.core.logging import logger

router = APIRouter()


# ── Agent Discovery ───────────────────────────────────────────────────────────

@router.get("/", response_model=List[AgentInfo])
async def list_agents():
    """List all registered agents and their metadata."""
    registry = get_registry()
    return [
        AgentInfo(
            name=agent.metadata.name,
            role=agent.metadata.role,
            description=agent.metadata.description,
            agent_type=agent.metadata.agent_type,
            version=agent.metadata.version,
            next_agent=agent.metadata.next_agent,
            supported_intents=agent.metadata.supported_intents,
            status="active",
        )
        for agent in registry.values()
    ]


# ── Customer Intelligence Agent ───────────────────────────────────────────────

@router.post(
    "/customer-intelligence/run",
    response_model=AgentRunResponse,
    status_code=status.HTTP_200_OK,
)
async def run_customer_intelligence_agent(
    payload: AgentRunRequest,
    db: Session = Depends(get_db),
):
    """
    Trigger the Customer Intelligence Agent on an email payload.

    Accepts raw email content or a stored CustomerEmail ID.
    Returns structured intent analysis with routing to next agent.
    """
    input_data = {
        "body": payload.body,
        "sender_name": payload.sender_name,
        "sender_email": payload.sender_email,
        "subject": payload.subject,
        "email_id": payload.email_id,
    }

    try:
        output = await customer_intelligence_agent.execute(input_data=input_data, db=db)
    except Exception as e:
        logger.error(f"[AgentsRouter] Customer Intelligence Agent failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(e)},
        )

    # Retrieve execution_id from the most recent record
    last_exec = (
        db.query(AgentExecution)
        .filter(AgentExecution.agent_type == "customer_intelligence")
        .order_by(AgentExecution.created_at.desc())
        .first()
    )

    return AgentRunResponse(
        execution_id=last_exec.id if last_exec else None,
        agent_name=customer_intelligence_agent.metadata.name,
        success=output.success,
        confidence=output.confidence,
        next_agent=output.next_agent,
        execution_time_ms=output.execution_time_ms,
        tokens_used=output.tokens_used,
        llm_provider=output.llm_provider,
        model_used=output.model_used,
        data=output.data,
        error=output.error,
    )


# ── Execution Logs ────────────────────────────────────────────────────────────

@router.get("/executions", response_model=PaginatedExecutions)
async def list_executions(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    agent_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
):
    """List all agent executions with optional filtering by agent type or status."""
    query = db.query(AgentExecution)
    if agent_type:
        query = query.filter(AgentExecution.agent_type == agent_type)
    if status_filter:
        query = query.filter(AgentExecution.status == status_filter)

    total = query.count()
    items = (
        query.order_by(AgentExecution.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedExecutions(items=items, total=total, page=page, page_size=page_size)


@router.get("/executions/{execution_id}", response_model=AgentExecutionRecord)
async def get_execution(execution_id: int, db: Session = Depends(get_db)):
    """Get full details for a single agent execution by ID."""
    record = db.query(AgentExecution).filter(AgentExecution.id == execution_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution ID {execution_id} not found",
        )
    return record


# ── Aggregate Stats ───────────────────────────────────────────────────────────

@router.get("/stats", response_model=AgentStatsResponse)
async def get_agent_stats(
    db: Session = Depends(get_db),
    agent_type: Optional[str] = Query(None),
):
    """Return aggregate statistics across all or a specific agent type."""
    query = db.query(AgentExecution)
    if agent_type:
        query = query.filter(AgentExecution.agent_type == agent_type)

    total = query.count()
    successful = query.filter(AgentExecution.success == True).count()
    failed = query.filter(AgentExecution.success == False).count()

    avg_conf = query.filter(
        AgentExecution.confidence_score.isnot(None)
    ).with_entities(func.avg(AgentExecution.confidence_score)).scalar() or 0.0

    avg_time = query.filter(
        AgentExecution.execution_time_ms.isnot(None)
    ).with_entities(func.avg(AgentExecution.execution_time_ms)).scalar() or 0.0

    total_tokens = query.with_entities(
        func.sum(AgentExecution.tokens_used)
    ).scalar() or 0

    today = datetime.utcnow().date()
    executions_today = (
        query.filter(
            func.date(AgentExecution.created_at) == today
        ).count()
    )

    return AgentStatsResponse(
        total_executions=total,
        successful_executions=successful,
        failed_executions=failed,
        success_rate=round(successful / total, 4) if total > 0 else 0.0,
        avg_confidence=round(float(avg_conf), 4),
        avg_execution_time_ms=round(float(avg_time), 1),
        total_tokens_used=int(total_tokens),
        executions_today=executions_today,
    )
