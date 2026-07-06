from app.models.purchase_order import PurchaseOrder
from app.schemas.purchase_order import PurchaseOrderCreate, PurchaseOrderUpdate
from app.repositories.purchase_order import purchase_order_repository
from app.services.base import BaseService

class PurchaseOrderService(BaseService[PurchaseOrder, PurchaseOrderCreate, PurchaseOrderUpdate]):
    # Add business logic/methods unique to PurchaseOrder (e.g. submit for approval) here
    pass

purchase_order_service = PurchaseOrderService(purchase_order_repository)
