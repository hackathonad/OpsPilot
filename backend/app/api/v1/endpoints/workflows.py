from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.agents.supervisor.agent import supervisor_agent
from app.core.logging import logger

router = APIRouter()

# ── Schemas ──────────────────────────────────────────────────────────────────

class WorkflowRunRequest(BaseModel):
    body: str = Field(..., description="Incoming customer email body text")
    sender_name: Optional[str] = Field("Unknown Customer", description="Sender name")
    sender_email: Optional[str] = Field("customer@example.com", description="Sender email")
    subject: Optional[str] = Field("Order Request", description="Email subject")


class WorkflowLogResponse(BaseModel):
    id: int
    workflow_name: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    trigger_type: str
    customer_email_id: Optional[int] = None
    logs: Optional[List[dict]] = None
    agent_executions: List[dict] = []

    class Config:
        from_attributes = True


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[WorkflowLogResponse])
async def list_workflow_runs(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List all workflow run history with agent executions loaded."""
    runs = db.query(WorkflowLog).order_by(desc(WorkflowLog.started_at)).offset(skip).limit(limit).all()
    
    # Enrich runs with agent executions
    response_items = []
    for run in runs:
        executions = (
            db.query(AgentExecution)
            .filter(AgentExecution.workflow_log_id == run.id)
            .order_by(AgentExecution.created_at.asc())
            .all()
        )
        
        exec_list = []
        for ex in executions:
            exec_list.append({
                "id": ex.id,
                "agent_name": ex.agent_name,
                "agent_type": ex.agent_type,
                "status": ex.status,
                "success": ex.success,
                "confidence_score": ex.confidence_score,
                "next_agent": ex.next_agent,
                "execution_time_ms": ex.execution_time_ms,
                "tokens_used": ex.tokens_used,
                "output_data": ex.output_data,
                "created_at": ex.created_at,
            })
            
        run_data = WorkflowLogResponse(
            id=run.id,
            workflow_name=run.workflow_name,
            status=run.status,
            started_at=run.started_at,
            completed_at=run.completed_at,
            trigger_type=run.trigger_type,
            customer_email_id=run.customer_email_id,
            logs=run.logs,
            agent_executions=exec_list
        )
        response_items.append(run_data)
        
    return response_items


@router.get("/{id}", response_model=WorkflowLogResponse)
async def get_workflow_run(id: int, db: Session = Depends(get_db)):
    """Get details of a single workflow run by ID, including its execution trace."""
    run = db.query(WorkflowLog).filter(WorkflowLog.id == id).first()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow run ID {id} not found."
        )
        
    executions = (
        db.query(AgentExecution)
        .filter(AgentExecution.workflow_log_id == run.id)
        .order_by(AgentExecution.created_at.asc())
        .all()
    )
    
    exec_list = []
    for ex in executions:
        exec_list.append({
            "id": ex.id,
            "agent_name": ex.agent_name,
            "agent_type": ex.agent_type,
            "status": ex.status,
            "success": ex.success,
            "confidence_score": ex.confidence_score,
            "next_agent": ex.next_agent,
            "execution_time_ms": ex.execution_time_ms,
            "tokens_used": ex.tokens_used,
            "output_data": ex.output_data,
            "created_at": ex.created_at,
        })
        
    run_data = WorkflowLogResponse(
        id=run.id,
        workflow_name=run.workflow_name,
        status=run.status,
        started_at=run.started_at,
        completed_at=run.completed_at,
        trigger_type=run.trigger_type,
        customer_email_id=run.customer_email_id,
        logs=run.logs,
        agent_executions=exec_list
    )
    return run_data


@router.post("/run", status_code=status.HTTP_201_CREATED)
async def run_customer_order_workflow(
    payload: WorkflowRunRequest,
    db: Session = Depends(get_db)
):
    """
    Run the customer order intake workflow through the Supervisor Agent.
    """
    try:
        output = await supervisor_agent.execute(
            input_data={
                "body": payload.body,
                "sender_name": payload.sender_name,
                "sender_email": payload.sender_email,
                "subject": payload.subject,
            },
            db=db,
        )
        return output.data
    except Exception as e:
        logger.error(f"Supervisor workflow execution failed: {e}")
        return {"status": "failed", "error": str(e)}