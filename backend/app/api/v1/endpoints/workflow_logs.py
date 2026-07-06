from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.workflow_log import WorkflowLogCreate, WorkflowLogUpdate, WorkflowLogResponse
from app.services.workflow_log import workflow_log_service

router = APIRouter()

@router.get("/", response_model=List[WorkflowLogResponse])
async def list_workflow_logs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve all workflow execution logs.
    """
    return workflow_log_service.get_list(db, skip=skip, limit=limit)

@router.get("/{id}", response_model=WorkflowLogResponse)
async def get_workflow_log(id: int, db: Session = Depends(get_db)):
    """
    Get details of a specific workflow log by ID.
    """
    return workflow_log_service.get_by_id(db, id=id)

@router.post("/", response_model=WorkflowLogResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow_log(payload: WorkflowLogCreate, db: Session = Depends(get_db)):
    """
    Log the initiation of an n8n or automated workflow.
    """
    return workflow_log_service.create_item(db, obj_in=payload)

@router.put("/{id}", response_model=WorkflowLogResponse)
async def update_workflow_log(id: int, payload: WorkflowLogUpdate, db: Session = Depends(get_db)):
    """
    Update workflow execution status (e.g. record success, failure, or append execution trace).
    """
    return workflow_log_service.update_item(db, id=id, obj_in=payload)

@router.delete("/{id}", response_model=WorkflowLogResponse)
async def delete_workflow_log(id: int, db: Session = Depends(get_db)):
    """
    Delete a workflow log entry.
    """
    return workflow_log_service.delete_item(db, id=id)
