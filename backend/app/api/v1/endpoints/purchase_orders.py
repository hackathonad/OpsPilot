from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.purchase_order import PurchaseOrderCreate, PurchaseOrderUpdate, PurchaseOrderResponse
from app.services.purchase_order import purchase_order_service
from app.models.purchase_order import PurchaseOrder
from app.models.dealer import Dealer
from app.models.agent_execution import AgentExecution
from app.agents.procurement.approval_service import ApprovalService

router = APIRouter()

# ── Schemas for Owner Dashboard approvals ──────────────────────────────────────

class PendingPOItemDetail(BaseModel):
    product_name: str
    sku: str
    quantity: int
    unit_price: float
    total_price: float

class PendingPODetail(BaseModel):
    id: int
    po_number: str
    supplier_name: str
    supplier_email: str
    total_amount: float
    priority: str
    status: str
    created_at: datetime
    expected_delivery: Optional[datetime] = None
    drafted_email: Optional[str] = None
    items: List[PendingPOItemDetail]

class ApprovalActionPayload(BaseModel):
    comments: Optional[str] = None


# ── Existing Endpoints ────────────────────────────────────────────────────────

@router.get("/", response_model=List[PurchaseOrderResponse])
async def list_purchase_orders(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve all purchase orders.
    """
    return purchase_order_service.get_list(db, skip=skip, limit=limit)


# ── New Approvals & Pending Endpoints ─────────────────────────────────────────

@router.get("/pending", response_model=List[PendingPODetail])
async def list_pending_approvals(db: Session = Depends(get_db)):
    """
    Retrieve all pending Purchase Orders with supplier and item details for the Owner Dashboard.
    """
    pos = db.query(PurchaseOrder).filter(PurchaseOrder.status == "pending_approval").all()
    
    output = []
    for po in pos:
        # Resolve supplier name
        supplier_name = "Unknown Supplier"
        supplier_email = "info@supplier.com"
        if po.supplier:
            supplier_name = po.supplier.name
            supplier_email = po.supplier.contact_email or supplier_email
            
        items_details = []
        for item in po.items:
            product_name = "Unknown Product"
            sku = "N/A"
            if item.inventory:
                product_name = item.inventory.product_name
                sku = item.inventory.sku
            items_details.append(
                PendingPOItemDetail(
                    product_name=product_name,
                    sku=sku,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    total_price=item.total_price
                )
            )
            
        output.append(
            PendingPODetail(
                id=po.id,
                po_number=po.po_number or f"PO-DRAFT-{po.id}",
                supplier_name=supplier_name,
                supplier_email=supplier_email,
                total_amount=po.total_amount,
                priority=po.priority or "medium",
                status=po.status,
                created_at=po.created_at,
                expected_delivery=po.expected_delivery,
                drafted_email=po.drafted_email,
                items=items_details
            )
        )
    return output


@router.post("/{id}/approve")
async def approve_purchase_order(
    id: int,
    payload: ApprovalActionPayload,
    db: Session = Depends(get_db)
):
    """
    Approve a pending purchase order. Transition status and log workflow events.
    """
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == id).first()
    if not po:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Purchase order ID {id} not found."
        )
        
    if po.status != "pending_approval":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Purchase order is in '{po.status}' state. Only 'pending_approval' orders can be approved."
        )
        
    # Dynamically find associated workflow run
    workflow_log_id = None
    executions = db.query(AgentExecution).filter(
        AgentExecution.agent_type == "procurement"
    ).all()
    for ex in executions:
        if ex.output_data and ex.output_data.get("po_number") == po.po_number:
            workflow_log_id = ex.workflow_log_id
            break
            
    ApprovalService.approve_po(
        db=db,
        po=po,
        approved_by_user_id=1, # Default Admin User ID
        comments=payload.comments,
        workflow_log_id=workflow_log_id
    )
    return {"success": True, "message": f"Purchase order {po.po_number} successfully approved."}


@router.post("/{id}/reject")
async def reject_purchase_order(
    id: int,
    payload: ApprovalActionPayload,
    db: Session = Depends(get_db)
):
    """
    Reject a pending purchase order. Transition status and log workflow events.
    """
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == id).first()
    if not po:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Purchase order ID {id} not found."
        )
        
    if po.status != "pending_approval":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Purchase order is in '{po.status}' state. Only 'pending_approval' orders can be rejected."
        )
        
    # Dynamically find associated workflow run
    workflow_log_id = None
    executions = db.query(AgentExecution).filter(
        AgentExecution.agent_type == "procurement"
    ).all()
    for ex in executions:
        if ex.output_data and ex.output_data.get("po_number") == po.po_number:
            workflow_log_id = ex.workflow_log_id
            break
            
    ApprovalService.reject_po(
        db=db,
        po=po,
        rejected_by_user_id=1, # Default Admin User ID
        comments=payload.comments,
        workflow_log_id=workflow_log_id
    )
    return {"success": True, "message": f"Purchase order {po.po_number} successfully rejected."}


# ── Remaining Existing Endpoints ─────────────────────────────────────────────

@router.get("/{id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(id: int, db: Session = Depends(get_db)):
    """
    Get a single purchase order by ID.
    """
    return purchase_order_service.get_by_id(db, id=id)

@router.post("/", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_purchase_order(payload: PurchaseOrderCreate, db: Session = Depends(get_db)):
    """
    Create a new purchase order and its associated line items.
    """
    return purchase_order_service.create_item(db, obj_in=payload)

@router.put("/{id}", response_model=PurchaseOrderResponse)
async def update_purchase_order(id: int, payload: PurchaseOrderUpdate, db: Session = Depends(get_db)):
    """
    Update purchase order metadata (e.g. status or expected delivery date).
    """
    return purchase_order_service.update_item(db, id=id, obj_in=payload)

@router.delete("/{id}", response_model=PurchaseOrderResponse)
async def delete_purchase_order(id: int, db: Session = Depends(get_db)):
    """
    Delete a purchase order and associated items.
    """
    return purchase_order_service.delete_item(db, id=id)
