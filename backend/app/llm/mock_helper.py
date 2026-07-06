import re
import json
from typing import List
from app.llm.provider import LLMMessage, LLMResponse

def mock_email_analysis(body: str, sender_name: str, sender_email: str, subject: str) -> dict:
    intent = "General Question"
    priority = "medium"
    products = []
    quantities = []
    
    product_catalog = [
        ("WK-100", "Wireless Keyboard"),
        ("WM-200", "Wireless Mouse"),
        ("OC-300", "Office Chair (Ergo)"),
        ("SD-400", "Standing Desk"),
        ("MN-500", "27\" Monitor"),
        ("DK-600", "USB-C Docking Station"),
        ("PK-700", "Packaging Tape (roll)"),
        ("PK-701", "Shipping Labels (pack of 100)"),
        ("RT-800", "Wi-Fi Router"),
        ("CB-900", "HDMI Cable 2m"),
        ("AC-100", "Ergonomic Footrest"),
        ("OC-301", "Mesh Office Chair"),
        ("ST-200", "Printer Toner Cartridge"),
        ("ST-201", "Notebook (pack of 5)"),
        ("WK-101", "Wireless Keyboard (Compact)"),
    ]
    
    body_lower = body.lower()
    for sku, name in product_catalog:
        if sku.lower() in body_lower or name.lower() in body_lower:
            products.append(name)
            # Find quantity: search for digits in the body
            numbers = re.findall(r'\b\d+\b', body)
            qty = 1
            if numbers:
                qty = int(numbers[0])
            quantities.append(qty)
            intent = "Bulk Purchase" if qty >= 10 else "Product Inquiry"
            break
            
    if "urgent" in body_lower or "asap" in body_lower:
        priority = "urgent"
    elif "bulk" in body_lower or any(q >= 10 for q in quantities):
        priority = "high"
        
    return {
        "customer_name": sender_name,
        "email": sender_email,
        "subject": subject,
        "intent": intent,
        "priority": priority,
        "products": products,
        "quantities": quantities,
        "confidence": 0.95,
        "summary": f"Mock analysis: Customer {sender_name} requested {', '.join([f'{q}x {p}' for p, q in zip(products, quantities)]) if products else 'general information'}.",
        "next_agent": "Inventory Agent",
        "sentiment": "neutral",
        "language": "en"
    }

def get_mock_response(messages: List[LLMMessage], model: str, provider_name: str) -> LLMResponse:
    system_msg = next((m.content for m in messages if m.role == "system"), "")
    user_msg = next((m.content for m in messages if m.role == "user"), "")
    
    # Check if it's the Customer Intelligence Agent
    if "Customer Intelligence" in system_msg or "Analyse the following customer email" in user_msg or "intent" in system_msg:
        sender_name = "Ravi Patel"
        sender_email = "ravi.patel@techsolutions.in"
        subject = "Bulk order for keyboards"
        body = user_msg
        
        from_match = re.search(r'FROM:\s*(.*?)\s*<(.*?)>', user_msg)
        if from_match:
            sender_name = from_match.group(1).strip()
            sender_email = from_match.group(2).strip()
        subj_match = re.search(r'SUBJECT:\s*(.*?)\n', user_msg)
        if subj_match:
            subject = subj_match.group(1).strip()
        body_match = re.search(r'---\n(.*?)\n---', user_msg, re.DOTALL)
        if body_match:
            body = body_match.group(1).strip()
            
        mock_data = mock_email_analysis(body, sender_name, sender_email, subject)
        return LLMResponse(
            content=json.dumps(mock_data),
            model=model,
            provider=provider_name,
            tokens_used=150,
            finish_reason="stop"
        )
        
    # Check if it's the Procurement Agent drafting a PO email
    elif "Procurement Agent" in system_msg or "draft" in user_msg.lower() or "supplier" in user_msg.lower() or "procurement request" in user_msg.lower():
        product_name = "Wireless Keyboard"
        prod_match = re.search(r'product.*?:\s*(.*?)\n', user_msg, re.IGNORECASE)
        if prod_match:
            product_name = prod_match.group(1).strip()
            # Clean up SKU part if any
            product_name = re.sub(r'\s*\(sku:.*?\)', '', product_name, flags=re.IGNORECASE).strip()
            
        supplier_name = "Supplier"
        supplier_match = re.search(r'Supplier:\s*([^\n(]+)', user_msg, re.IGNORECASE)
        if supplier_match:
            supplier_name = supplier_match.group(1).strip()
            
        mock_email = f"Dear {supplier_name},\n\nPlease accept this Purchase Order for the following items:\n- {product_name}\n\nPlease confirm availability and lead time.\n\nThank you,\nOpsPilot Procurement Team"
        return LLMResponse(
            content=mock_email,
            model=model,
            provider=provider_name,
            tokens_used=60,
            finish_reason="stop"
        )
        
    # Check if it's the Customer Response Agent polishing an email
    elif "Customer Success" in system_msg or "polish" in user_msg.lower() or "SITUATION:" in user_msg:
        # Extract the draft body from the prompt (between --- markers)
        body_match = re.search(r'DRAFT EMAIL BODY:\n---\n(.*?)\n---', user_msg, re.DOTALL)
        if body_match:
            # Return the draft body as-is — clean pass-through without modification
            return LLMResponse(
                content=body_match.group(1).strip(),
                model=model,
                provider=provider_name,
                tokens_used=80,
                finish_reason="stop"
            )
        return LLMResponse(
            content="Dear Valued Customer,\n\nThank you for your request. Our team is processing it and will be in touch shortly.\n\nBest regards,\nCustomer Success Team\nOpsPilot AI",
            model=model,
            provider=provider_name,
            tokens_used=40,
            finish_reason="stop"
        )

    # Check if it's the Operations Analytics Agent
    elif "Operations Analytics" in system_msg or "OPERATIONAL HEALTH SCORE" in user_msg:
        mock_analytics_json = {
            "executive_summary": "Operations health is currently stable at 90.0/100. Completed workflows are running efficiently. Supplier reliability and lead times are within targets, though reorders for mesh office chairs are recommended due to low stock.",
            "recommendations": [
                "Reorder WK-100 and mesh office chairs immediately to prevent supply bottlenecks.",
                "Renegotiate delivery SLAs with Alpha Keyboards Ltd. to avoid future PO delays.",
                "Review manual approval configurations to expedite bulk purchase requests."
            ]
        }
        return LLMResponse(
            content=json.dumps(mock_analytics_json),
            model=model,
            provider=provider_name,
            tokens_used=120,
            finish_reason="stop"
        )

    # Generic fallback
    return LLMResponse(
        content='{"status": "success"}',
        model=model,
        provider=provider_name,
        tokens_used=10,
        finish_reason="stop"
    )
