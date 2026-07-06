"""
TemplateManager
===============
Selects the correct email template for each situation and fills in
all {placeholder} tokens with concrete values.

Business rule: template selection is DETERMINISTIC — no LLM involved.
The LLM is only called in EmailComposer to polish the body text.
"""
from typing import Optional

from app.agents.customer_response.schemas import (
    CustomerResponseInput,
    SITUATION_RESERVATION_CONFIRMED,
    SITUATION_LOW_STOCK,
    SITUATION_OUT_OF_STOCK,
    SITUATION_RESTOCKING,
    SITUATION_PURCHASE_CONFIRMED,
    SITUATION_SUPPLIER_DELAY,
    SITUATION_DELIVERY_CONFIRMED,
    SITUATION_REFUND_CONFIRMATION,
    SITUATION_ORDER_UPDATE,
    SITUATION_COMPLAINT_RECEIVED,
)


# ── Static template store (mirrors ResponseTemplate DB rows) ──────────────────

_TEMPLATES: dict[str, dict] = {
    SITUATION_RESERVATION_CONFIRMED: {
        "name": "Reservation Confirmed",
        "subject": "✅ Your reservation is confirmed — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "Great news! We have successfully reserved **{quantity}** unit(s) of "
            "**{product}** for you.\n\n"
            "📦 Reserved quantity: {quantity}\n"
            "🏷️ Product: {product}\n"
            "🚚 Expected delivery: {expected_delivery}\n\n"
            "Your order is now locked in our system. Our logistics team will reach out "
            "with shipping details shortly.\n\n"
            "Would you like to proceed with checkout or need any adjustments? "
            "Simply reply to this email and we'll assist you right away.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_LOW_STOCK: {
        "name": "Low Stock Notice",
        "subject": "⚠️ Limited stock available for {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "Thank you for your inquiry about **{product}**.\n\n"
            "We currently have **{available_quantity}** unit(s) in stock, which is "
            "below your requested quantity of **{quantity}**.\n\n"
            "📦 Available now: {available_quantity}\n"
            "🔄 Your request: {quantity}\n"
            "🏷️ Product: {product}\n\n"
            "We can reserve the available **{available_quantity}** unit(s) for you "
            "immediately. For the remaining units, we are checking with our suppliers "
            "and will update you within 24 hours.\n\n"
            "Would you like us to reserve the available stock now while we source the rest?\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_OUT_OF_STOCK: {
        "name": "Out of Stock",
        "subject": "📋 Update on your request for {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "Thank you for reaching out regarding **{product}**.\n\n"
            "Unfortunately, we currently have **0 units** in stock for this item. "
            "We sincerely apologise for any inconvenience this may cause.\n\n"
            "🏷️ Product: {product}\n"
            "📦 Requested: {quantity}\n"
            "📋 Current stock: Out of stock\n\n"
            "We have already raised a replenishment request with our suppliers and "
            "expect stock to be available within **{expected_delivery}**.\n\n"
            "We will notify you as soon as stock arrives. In the meantime, we can "
            "add you to our priority waitlist to ensure fulfilment as soon as possible.\n\n"
            "Would you like to be added to the waitlist?\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_RESTOCKING: {
        "name": "Restocking in Progress",
        "subject": "🔄 Restocking underway for {product} — we've got you covered",
        "body": (
            "Dear {customer_name},\n\n"
            "Thank you for your order request for **{product}**.\n\n"
            "We currently have limited stock. However, our procurement team has "
            "**already placed a replenishment order** with our supplier on your behalf.\n\n"
            "📦 Your request: {quantity} unit(s)\n"
            "🏷️ Product: {product}\n"
            "🚚 Estimated delivery: {expected_delivery}\n"
            "✅ Replenishment order: Placed\n\n"
            "The available stock has been reserved for you. Once the full quantity "
            "arrives, we will ship your complete order.\n\n"
            "You will receive a shipping confirmation email as soon as your order "
            "is dispatched.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_PURCHASE_CONFIRMED: {
        "name": "Purchase Order Confirmed",
        "subject": "🎉 Order confirmed — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "Your purchase has been confirmed! Here is a summary of your order:\n\n"
            "🏷️ Product: {product}\n"
            "📦 Quantity: {quantity}\n"
            "🚚 Expected delivery: {expected_delivery}\n"
            "✅ Status: Confirmed\n\n"
            "Our team will process your order and dispatch it within the estimated "
            "delivery window. You will receive a tracking number once your order ships.\n\n"
            "If you have any questions, please do not hesitate to reply to this email.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_SUPPLIER_DELAY: {
        "name": "Supplier Delay Notice",
        "subject": "⏳ Update on your order — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "We wanted to proactively reach out regarding your order for **{product}**.\n\n"
            "We have received a notification from our supplier of a slight delay in "
            "their fulfilment timeline. We sincerely apologise for any inconvenience.\n\n"
            "🏷️ Product: {product}\n"
            "📦 Quantity: {quantity}\n"
            "🕐 Revised delivery estimate: {expected_delivery}\n\n"
            "We are actively working with our supplier to minimise the delay and will "
            "keep you informed of any further updates.\n\n"
            "We appreciate your patience and understanding.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_DELIVERY_CONFIRMED: {
        "name": "Delivery Confirmed",
        "subject": "📦 Your order has been delivered — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "We are pleased to confirm that your order has been delivered!\n\n"
            "🏷️ Product: {product}\n"
            "📦 Quantity: {quantity}\n"
            "✅ Status: Delivered\n\n"
            "We hope everything is in perfect condition. If you have any issues or "
            "would like to share feedback, please reply to this email — we would "
            "love to hear from you.\n\n"
            "Thank you for choosing OpsPilot AI!\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_REFUND_CONFIRMATION: {
        "name": "Refund Confirmed",
        "subject": "💳 Refund initiated for your order — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "We have processed a refund for your recent order.\n\n"
            "🏷️ Product: {product}\n"
            "📦 Quantity: {quantity}\n"
            "💳 Refund status: Initiated\n"
            "🕐 Expected processing: 3-5 business days\n\n"
            "The refund will be credited to your original payment method. "
            "Please allow up to 5 business days depending on your bank.\n\n"
            "If you have not received your refund after 5 business days, "
            "please contact us and we will investigate immediately.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_ORDER_UPDATE: {
        "name": "Order Update",
        "subject": "📋 Update on your order — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "We wanted to provide you with an update on your recent order request "
            "for **{product}**.\n\n"
            "🏷️ Product: {product}\n"
            "📦 Quantity: {quantity}\n"
            "🚚 Expected delivery: {expected_delivery}\n\n"
            "Our team is processing your request and will be in touch shortly with "
            "full details.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
    SITUATION_COMPLAINT_RECEIVED: {
        "name": "Complaint Acknowledgement",
        "subject": "🤝 We've received your feedback — {product}",
        "body": (
            "Dear {customer_name},\n\n"
            "Thank you for bringing this to our attention. We have received your "
            "concern regarding **{product}** and take it very seriously.\n\n"
            "A member of our Customer Success team will review your case and "
            "follow up within 24 hours.\n\n"
            "We sincerely apologise for any inconvenience and appreciate your patience.\n\n"
            "Best regards,\n"
            "Customer Success Team\n"
            "OpsPilot AI"
        ),
    },
}


class TemplateManager:
    """
    Deterministically selects and fills email templates based on situation.

    All business decisions are made here, NOT by the LLM.
    The LLM only polishes the populated body in EmailComposer.
    """

    @staticmethod
    def get_template(situation: str) -> dict:
        """Return raw template dict for a given situation key."""
        return _TEMPLATES.get(situation, _TEMPLATES[SITUATION_ORDER_UPDATE])

    @staticmethod
    def render(input_data: CustomerResponseInput) -> tuple[str, str]:
        """
        Fills subject and body templates with concrete values from input_data.

        Returns:
            (subject, body) — both fully rendered strings.
        """
        template = TemplateManager.get_template(input_data.situation)

        # Build the delivery estimate string
        delivery = input_data.expected_delivery or "5-7 business days"

        vars_map = {
            "customer_name": input_data.customer_name or "Valued Customer",
            "product": input_data.product or "your requested product",
            "quantity": str(input_data.quantity or 1),
            "available_quantity": str(input_data.available_quantity or 0),
            "expected_delivery": delivery,
        }

        subject = template["subject"]
        body = template["body"]

        for key, value in vars_map.items():
            subject = subject.replace("{" + key + "}", value)
            body = body.replace("{" + key + "}", value)

        return subject, body

    @staticmethod
    def list_situations() -> list[str]:
        return list(_TEMPLATES.keys())
