from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.approval import ApprovalCreate, ApprovalUpdate, ApprovalResponse
from app.services.approval import approval_service

router = APIRouter()

@router.get("/", response_model=List[ApprovalResponse])
async def list_approvals(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve all operational approvals.
    """
    return approval_service.get_list(db, skip=skip, limit=limit)

@router.get("/{id}", response_model=ApprovalResponse)
async def get_approval(id: int, db: Session = Depends(get_db)):
    """
    Get a single approval record by ID.
    """
    return approval_service.get_by_id(db, id=id)

@router.post("/", response_model=ApprovalResponse, status_code=status.HTTP_201_CREATED)
async def create_approval(payload: ApprovalCreate, db: Session = Depends(get_db)):
    """
    Request a new approval task.
    """
    return approval_service.create_item(db, obj_in=payload)

@router.put("/{id}", response_model=ApprovalResponse)
async def update_approval(id: int, payload: ApprovalUpdate, db: Session = Depends(get_db)):
    """
    Record an approval action (e.g. approve, reject, or comment).
    """
    return approval_service.update_item(db, id=id, obj_in=payload)

@router.delete("/{id}", response_model=ApprovalResponse)
async def delete_approval(id: int, db: Session = Depends(get_db)):
    """
    Delete an approval record.
    """
    return approval_service.delete_item(db, id=id)
