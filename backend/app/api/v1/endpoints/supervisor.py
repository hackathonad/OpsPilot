from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.supervisor.state_machine import WorkflowState
from app.agents.supervisor.summary_service import WorkflowSummaryService
from app.database.session import get_db
from app.models.workflow_log import WorkflowLog

router = APIRouter()


# ── Existing Supervisor Endpoints ──────────────────────────────────────────────

@router.get("/workflows", response_model=List[Dict[str, Any]])
async def list_supervised_workflows(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return WorkflowSummaryService.list_summaries(db, skip=skip, limit=limit)


@router.get("/workflows/{id}", response_model=Dict[str, Any])
async def get_supervised_workflow(id: int, db: Session = Depends(get_db)):
    summary = WorkflowSummaryService.get_summary(db, id)
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow ID {id} not found.",
        )
    return summary


@router.get("/health", response_model=Dict[str, Any])
async def get_supervisor_health():
    return {
        "status": "healthy",
        "supervisor": "active",
        "workflow_states": [state.value for state in WorkflowState],
    }


@router.get("/metrics", response_model=Dict[str, Any])
async def get_supervisor_metrics(db: Session = Depends(get_db)):
    return WorkflowSummaryService.get_metrics(db)


# ── Workflow Monitor Endpoints ─────────────────────────────────────────────────

@router.get(
    "/monitor",
    response_model=List[Dict[str, Any]],
    summary="Live monitor view for recent workflows",
)
async def list_workflow_monitors(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    Returns the live Workflow Monitor view for the most recent workflows.

    Each entry includes:
    - current_state, current_agent, elapsed_time_ms
    - execution_chain — ordered 7-step agent chain with status per step
    - retry_count, failure_count
    - event_log entries
    """
    workflows = (
        db.query(WorkflowLog)
        .order_by(WorkflowLog.started_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [WorkflowSummaryService.build_monitor_view(db, wf) for wf in workflows]


@router.get(
    "/monitor/{workflow_id}",
    response_model=Dict[str, Any],
    summary="Live monitor view for a single workflow",
)
async def get_workflow_monitor(workflow_id: int, db: Session = Depends(get_db)):
    """
    Returns the complete execution chain, event log, timing, retry count,
    and per-step agent status for a specific workflow run.
    """
    workflow = db.query(WorkflowLog).filter(WorkflowLog.id == workflow_id).first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow ID {workflow_id} not found.",
        )
    return WorkflowSummaryService.build_monitor_view(db, workflow)


# ── Dashboard Endpoints ────────────────────────────────────────────────────────

@router.get(
    "/dashboard",
    response_model=Dict[str, Any],
    summary="AI Workforce Dashboard statistics",
)
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Returns dashboard-ready aggregates:

    - **workforce**: total agents, active agents, agent names
    - **workflows**: running, completed_today, failed_today, total_all_time, rates
    - **performance**: avg_execution_time_ms, avg_tokens_per_workflow, total_tokens_used
    - **agent_health**: per-agent success rate and average execution time
    """
    return WorkflowSummaryService.get_dashboard_stats(db)


@router.get(
    "/agent-health",
    response_model=List[Dict[str, Any]],
    summary="Per-agent health breakdown",
)
async def get_agent_health(db: Session = Depends(get_db)):
    """
    Returns per-agent execution health statistics:
    total executions, success rate, failed executions, average execution time.
    """
    return WorkflowSummaryService.get_agent_health(db)

