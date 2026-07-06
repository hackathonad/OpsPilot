from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    inventory,
    dealers,
    purchase_orders,
    customer_emails,
    approvals,
    workflow_logs,
    analytics_logs,
    agents,
    workflows,
    customer_responses,
    supervisor,
    supplier_communication,
    approval_agent,
    analytics,
    copilot,
    memory,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["Inventory"])
api_router.include_router(dealers.router, prefix="/dealers", tags=["Dealers"])
api_router.include_router(purchase_orders.router, prefix="/purchase-orders", tags=["Purchase Orders"])
api_router.include_router(customer_emails.router, prefix="/customer-emails", tags=["Customer Emails"])
api_router.include_router(approvals.router, prefix="/approvals", tags=["Approvals"])
api_router.include_router(workflow_logs.router, prefix="/workflow-logs", tags=["Workflow Logs"])
api_router.include_router(analytics_logs.router, prefix="/analytics-logs", tags=["Analytics Logs"])
api_router.include_router(agents.router, prefix="/agents", tags=["AI Agents"])
api_router.include_router(workflows.router, prefix="/workflows", tags=["Workflows"])
api_router.include_router(customer_responses.router, prefix="/customer-responses", tags=["Customer Responses"])
api_router.include_router(supervisor.router, prefix="/supervisor", tags=["Supervisor"])
api_router.include_router(
    supplier_communication.router,
    prefix="/supplier-communication",
    tags=["Supplier Communication"],
)
api_router.include_router(
    approval_agent.router,
    prefix="/approval-agent",
    tags=["Approval Agent"],
)
api_router.include_router(
    analytics.router,
    prefix="/analytics",
    tags=["Operations Analytics"],
)
api_router.include_router(
    copilot.router,
    prefix="/copilot",
    tags=["Executive Copilot"],
)
api_router.include_router(
    memory.router,
    prefix="/memory",
    tags=["AI Memory"],
)
