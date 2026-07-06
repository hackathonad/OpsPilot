from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.customer_email import CustomerEmailCreate, CustomerEmailUpdate, CustomerEmailResponse
from app.services.customer_email import customer_email_service

router = APIRouter()

@router.get("/", response_model=List[CustomerEmailResponse])
async def list_customer_emails(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve all customer emails.
    """
    return customer_email_service.get_list(db, skip=skip, limit=limit)

@router.get("/{id}", response_model=CustomerEmailResponse)
async def get_customer_email(id: int, db: Session = Depends(get_db)):
    """
    Get a single customer email by ID.
    """
    return customer_email_service.get_by_id(db, id=id)

@router.post("/", response_model=CustomerEmailResponse, status_code=status.HTTP_201_CREATED)
async def create_customer_email(payload: CustomerEmailCreate, db: Session = Depends(get_db)):
    """
    Log an incoming customer email.
    """
    return customer_email_service.create_item(db, obj_in=payload)

@router.put("/{id}", response_model=CustomerEmailResponse)
async def update_customer_email(id: int, payload: CustomerEmailUpdate, db: Session = Depends(get_db)):
    """
    Update customer email details (e.g. update status to read or processed).
    """
    return customer_email_service.update_item(db, id=id, obj_in=payload)

@router.delete("/{id}", response_model=CustomerEmailResponse)
async def delete_customer_email(id: int, db: Session = Depends(get_db)):
    """
    Delete a customer email log.
    """
    return customer_email_service.delete_item(db, id=id)
