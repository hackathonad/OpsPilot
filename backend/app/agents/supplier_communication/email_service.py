from datetime import datetime
from typing import Dict, Optional

from app.agents.customer_response.communication_service import CommunicationService
from app.agents.supplier_communication.delivery_estimator import DeliveryEstimator
from app.agents.supplier_communication.states import SupplierDeliveryState
from app.core.config import settings
from app.llm.provider import LLMMessage, LLMProvider
from app.models.purchase_order import PurchaseOrder


class SupplierEmailService:
    def __init__(
        self,
        llm_provider: LLMProvider,
        communication_service: Optional[CommunicationService] = None,
    ):
        self.llm_provider = llm_provider
        self.communication_service = communication_service or CommunicationService()

    async def build_email(self, po: PurchaseOrder) -> Dict:
        supplier = po.supplier
        supplier_name = supplier.name if supplier else "Supplier"
        supplier_email = supplier.contact_email if supplier and supplier.contact_email else "supplier@example.com"
        items = []
        for item in po.items:
            product = item.inventory.product_name if item.inventory else f"Inventory #{item.inventory_id}"
            items.append(f"- {product}: {item.quantity} units at {item.unit_price}")
        items_text = "\n".join(items) or "- Purchase order items attached"
        expected_delivery = DeliveryEstimator.expected_delivery_date(po, supplier)

        prompt = (
            "Write a concise, professional supplier purchase-order email.\n"
            f"Supplier: {supplier_name} ({supplier_email})\n"
            f"Purchase Order Number: {po.po_number}\n"
            f"Priority: {po.priority or 'medium'}\n"
            f"Expected Delivery Date: {expected_delivery.date().isoformat()}\n"
            f"Total Amount: {po.total_amount}\n"
            f"Items:\n{items_text}\n\n"
            "Ask the supplier to reply with confirmation status, estimated delivery, "
            "tracking number if available, and invoice number if available."
        )
        if po.drafted_email:
            prompt += f"\n\nExisting procurement draft to preserve where possible:\n{po.drafted_email}"

        response = await self.llm_provider.complete(
            messages=[
                LLMMessage(
                    role="system",
                    content="You are OpsPilot AI's Supplier Communication Agent.",
                ),
                LLMMessage(role="user", content=prompt),
            ],
            model=settings.LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

        subject = f"Purchase Order {po.po_number} - Confirmation requested"
        body = response.content.strip() or po.drafted_email or prompt
        return {
            "to": supplier_email,
            "subject": subject,
            "body": body,
            "supplier_name": supplier_name,
            "supplier_id": supplier.id if supplier else None,
            "expected_delivery": expected_delivery,
            "tokens_used": response.tokens_used,
            "llm_provider": response.provider,
            "model_used": response.model,
        }

    async def send_purchase_order(self, po: PurchaseOrder) -> Dict:
        email = await self.build_email(po)
        send_result = await self.communication_service.send(
            to=email["to"],
            subject=email["subject"],
            body=email["body"],
            from_address="procurement@opspilot.ai",
        )
        delivery_status = send_result.get("delivery_status", "unknown")
        supplier_state = (
            SupplierDeliveryState.AWAITING_REPLY.value
            if delivery_status in {"delivered", "simulated"}
            else SupplierDeliveryState.EMAIL_PENDING.value
        )
        return {
            "po_id": po.id,
            "po_number": po.po_number,
            "supplier_id": email["supplier_id"],
            "supplier_name": email["supplier_name"],
            "supplier_email": email["to"],
            "subject": email["subject"],
            "body": email["body"],
            "provider": send_result.get("provider", self.communication_service.provider_name),
            "delivery_status": delivery_status,
            "supplier_state": supplier_state,
            "sent_at": datetime.utcnow().isoformat(),
            "response_time_ms": send_result.get("response_time_ms"),
            "error": send_result.get("error"),
            "expected_delivery": DeliveryEstimator.format_date(email["expected_delivery"]),
            "tokens_used": email["tokens_used"],
            "llm_provider": email["llm_provider"],
            "model_used": email["model_used"],
        }
