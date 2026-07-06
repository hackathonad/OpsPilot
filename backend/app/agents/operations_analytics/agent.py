import json
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.operations_analytics.schemas import (
    AnalyticsAgentInput,
    AnalyticsAgentOutput,
)
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.models.dealer import Dealer
from app.models.purchase_order import PurchaseOrder
from app.models.inventory import Inventory
from app.models.supplier_reply import SupplierReply
from app.llm import LLMMessage
from app.core.config import settings
from app.core.logging import logger


class OperationsAnalyticsAgent(BaseAgent):
    """
    Operations Analytics Agent
    ===========================
    Analyzes historical workflow data, supplier statistics, and inventory state
    to produce operational health scores, KPIs, risk predictions, and AI-driven
    recommendations.
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Operations Analytics Agent",
            role="Operations BI & Strategy Analyst",
            description=(
                "Observes completed workflows and operational data to calculate KPIs, "
                "evaluate supplier reliability, detect delays and shortages, and "
                "generate daily executive summaries and strategic AI recommendations."
            ),
            agent_type="operations_analytics",
            version="1.0.0",
            next_agent=None,
            supported_intents=["analytics_dashboard", "operations_insights"],
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        # Parse inputs
        try:
            payload = AnalyticsAgentInput(**input_data)
        except Exception as e:
            raise ValueError(f"Invalid input for Operations Analytics Agent: {e}")

        if not db:
            # Fallback for dry-run / no-DB test scenarios
            mock_kpis = {
                "total_workflows": 10,
                "completed_workflows": 8,
                "failed_workflows": 1,
                "running_workflows": 1,
                "completion_rate": 0.8,
                "avg_completion_time_ms": 3200.0,
                "total_executions": 35,
                "success_rate": 0.9,
                "total_tokens_used": 1500,
            }
            mock_suppliers = [
                {
                    "supplier_id": 1,
                    "supplier_name": "Alpha Keyboards Ltd.",
                    "dealer_code": "D001",
                    "contact_email": "alpha@keyboards.com",
                    "city": "Mumbai",
                    "reliability_score": 4.5,
                    "avg_lead_time_days": 5,
                    "total_pos": 3,
                    "total_spend": 3000.0,
                    "delayed_pos_count": 0,
                    "performance_rank": 1,
                }
            ]
            mock_inventory = [
                {
                    "sku": "WK-100",
                    "product_name": "Wireless Keyboard",
                    "category": "Keyboards",
                    "available_stock": 3,
                    "quantity_on_hand": 3,
                    "quantity_reserved": 0,
                    "reorder_threshold": 10,
                    "needs_reorder": True,
                    "predicted_shortage": True,
                    "recommended_reorder_qty": 17,
                }
            ]
            output_data = {
                "operational_health_score": 85.0,
                "kpis": mock_kpis,
                "supplier_scorecard": mock_suppliers,
                "inventory_insights": mock_inventory,
                "executive_summary": "Dry-run operational health is stable with high completion rates.",
                "recommendations": ["Reorder low stock items immediately."],
            }
            return AgentOutput(
                success=True,
                data=output_data,
                confidence=1.0,
                next_agent=None,
            )

        # 1. Compute Workflow KPIs
        total_workflows = db.query(WorkflowLog).count()
        completed_workflows = (
            db.query(WorkflowLog).filter(WorkflowLog.status == "completed").count()
        )
        failed_workflows = (
            db.query(WorkflowLog).filter(WorkflowLog.status == "failed").count()
        )
        running_workflows = (
            db.query(WorkflowLog)
            .filter(WorkflowLog.status.in_(["running", "waiting", "retrying"]))
            .count()
        )

        completion_rate = (
            (completed_workflows / total_workflows) if total_workflows > 0 else 0.0
        )

        # Avg completion time
        completed_wfs = (
            db.query(WorkflowLog)
            .filter(WorkflowLog.status == "completed", WorkflowLog.completed_at.isnot(None))
            .all()
        )
        total_time_ms = 0.0
        for wf in completed_wfs:
            if wf.completed_at and wf.started_at:
                total_time_ms += (wf.completed_at - wf.started_at).total_seconds() * 1000
        avg_completion_time_ms = (
            (total_time_ms / len(completed_wfs)) if completed_wfs else 0.0
        )

        # Agent Execution Stats
        total_executions = db.query(AgentExecution).count()
        successful_executions = (
            db.query(AgentExecution).filter(AgentExecution.success == True).count()
        )
        success_rate = (
            (successful_executions / total_executions) if total_executions > 0 else 0.0
        )

        total_tokens_used = db.query(func.sum(AgentExecution.tokens_used)).scalar() or 0

        kpis = {
            "total_workflows": total_workflows,
            "completed_workflows": completed_workflows,
            "failed_workflows": failed_workflows,
            "running_workflows": running_workflows,
            "completion_rate": completion_rate,
            "avg_completion_time_ms": avg_completion_time_ms,
            "total_executions": total_executions,
            "success_rate": success_rate,
            "total_tokens_used": int(total_tokens_used),
        }

        # 2. Compute Supplier scorecard
        dealers = db.query(Dealer).all()
        supplier_scorecard = []
        now = datetime.utcnow()

        for dealer in dealers:
            total_pos = (
                db.query(PurchaseOrder).filter(PurchaseOrder.supplier_id == dealer.id).count()
            )
            total_spend = (
                db.query(func.sum(PurchaseOrder.total_amount))
                .filter(PurchaseOrder.supplier_id == dealer.id)
                .scalar()
                or 0.0
            )

            # Detect delayed POs
            delayed_pos = 0
            pos = db.query(PurchaseOrder).filter(PurchaseOrder.supplier_id == dealer.id).all()
            for po in pos:
                is_delayed = False
                replies = (
                    db.query(SupplierReply).filter(SupplierReply.po_number == po.po_number).all()
                )
                for r in replies:
                    if r.delivery_status == "delayed" or (
                        r.parsed_data and r.parsed_data.get("delay_detected") == True
                    ):
                        is_delayed = True
                        break
                # Past expected delivery and not delivered / cancelled
                if (
                    not is_delayed
                    and po.status in ["sent", "pending_approval"]
                    and po.expected_delivery
                    and po.expected_delivery < now
                ):
                    is_delayed = True

                if is_delayed:
                    delayed_pos += 1

            supplier_scorecard.append(
                {
                    "supplier_id": dealer.id,
                    "supplier_name": dealer.name,
                    "dealer_code": dealer.dealer_code,
                    "contact_email": dealer.contact_email,
                    "city": dealer.city,
                    "reliability_score": dealer.reliability_score or 5.0,
                    "avg_lead_time_days": dealer.avg_lead_time_days or 7,
                    "total_pos": total_pos,
                    "total_spend": float(total_spend),
                    "delayed_pos_count": delayed_pos,
                    "performance_rank": 0,
                }
            )

        # Dynamic ranking
        supplier_scorecard.sort(key=lambda x: (-x["reliability_score"], x["avg_lead_time_days"]))
        for rank, s in enumerate(supplier_scorecard, 1):
            s["performance_rank"] = rank

        # 3. Compute Inventory insights
        inventory_items = db.query(Inventory).all()
        inventory_insights = []
        low_stock_count = 0

        for item in inventory_items:
            # reorder threshold
            needs_reorder = item.available_stock < item.reorder_threshold
            predicted_shortage = item.available_stock <= 0 or needs_reorder
            recommended_reorder_qty = (
                max(0, item.reorder_threshold * 2 - item.available_stock)
                if needs_reorder
                else 0
            )

            if needs_reorder:
                low_stock_count += 1

            inventory_insights.append(
                {
                    "sku": item.sku,
                    "product_name": item.product_name,
                    "category": item.category,
                    "available_stock": item.available_stock,
                    "quantity_on_hand": item.quantity_on_hand,
                    "quantity_reserved": item.quantity_reserved,
                    "reorder_threshold": item.reorder_threshold,
                    "needs_reorder": needs_reorder,
                    "predicted_shortage": predicted_shortage,
                    "recommended_reorder_qty": recommended_reorder_qty,
                }
            )

        # 4. Compute Health Score
        health_score = 100.0
        health_score -= (1.0 - completion_rate) * 40.0
        if len(inventory_items) > 0:
            health_score -= (low_stock_count / len(inventory_items)) * 30.0

        total_pos_all = sum(s["total_pos"] for s in supplier_scorecard)
        total_delays_all = sum(s["delayed_pos_count"] for s in supplier_scorecard)
        if total_pos_all > 0:
            health_score -= (total_delays_all / total_pos_all) * 30.0

        health_score = max(0.0, min(100.0, health_score))

        # 5. Query LLM for Summary and Recommendations
        system_msg = (
            "You are the Operations Analytics Agent for OpsPilot AI. You observe completed "
            "workflows, supplier performance, and inventory trends to generate high-impact "
            "executive business insights."
        )

        user_msg = (
            f"Please write a concise 3-paragraph daily executive summary and provide 3 operational "
            f"improvement recommendations based on the following metrics:\n\n"
            f"OPERATIONAL HEALTH SCORE: {health_score:.1f}/100\n"
            f"Workflow Completion Rate: {completion_rate * 100:.1f}% ({completed_workflows} completed, {failed_workflows} failed)\n"
            f"Average Completion Time: {avg_completion_time_ms:.1f} ms\n"
            f"Low Stock Items: {low_stock_count}/{len(inventory_items)}\n"
            f"Delayed POs: {total_delays_all}/{total_pos_all}\n"
            f"Top Supplier: {supplier_scorecard[0]['supplier_name'] if supplier_scorecard else 'None'} "
            f"(Score: {supplier_scorecard[0]['reliability_score'] if supplier_scorecard else 5.0})\n\n"
            f"Format the output strictly as a JSON object with two keys:\n"
            f"1. 'executive_summary': a string (text summary)\n"
            f"2. 'recommendations': a list of 3 strings (bullet points)\n"
            f"Output ONLY valid JSON."
        )

        tokens_used = 0
        llm_provider = "offline_fallback"
        model_used = "deterministic"

        try:
            llm_response = await self._llm.complete(
                messages=[
                    LLMMessage(role="system", content=system_msg),
                    LLMMessage(role="user", content=user_msg),
                ],
                model=settings.LLM_MODEL,
                temperature=0.3,
            )
            data = json.loads(llm_response.content)
            executive_summary = data.get("executive_summary")
            recommendations = data.get("recommendations")
            tokens_used = llm_response.tokens_used
            llm_provider = llm_response.provider
            model_used = llm_response.model
        except Exception as e:
            logger.warning(
                f"[OperationsAnalyticsAgent] LLM complete failed: {e}. Using deterministic fallback."
            )
            executive_summary = (
                f"Operations are running with a health score of {health_score:.1f}/100. "
                f"We have processed {total_workflows} workflows with a completion rate of {completion_rate * 100:.1f}%. "
                f"The average order intake fulfillment time is {avg_completion_time_ms / 1000:.2f} seconds. "
                f"Currently, {low_stock_count} inventory items are below reorder thresholds, requiring attention."
            )
            recommendations = [
                "Reorder low stock items immediately, prioritizing those with critical needs.",
                "Contact delayed suppliers to expedite outstanding purchase orders.",
                "Review manual approval queues to improve workflow completion time.",
            ]

        # Double check recommendations list size
        if not isinstance(recommendations, list) or len(recommendations) < 3:
            recommendations = [
                "Reorder low stock items immediately, prioritizing those with critical needs.",
                "Contact delayed suppliers to expedite outstanding purchase orders.",
                "Review manual approval queues to improve workflow completion time.",
            ]

        output_data = {
            "operational_health_score": round(health_score, 1),
            "kpis": kpis,
            "supplier_scorecard": supplier_scorecard,
            "inventory_insights": inventory_insights,
            "executive_summary": executive_summary,
            "recommendations": recommendations,
        }

        # Validate structured schema
        try:
            AnalyticsAgentOutput(**output_data)
        except Exception as schema_err:
            logger.error(
                f"[OperationsAnalyticsAgent] Output validation against schema failed: {schema_err}"
            )

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=1.0,
            next_agent=None,
            tokens_used=tokens_used,
            llm_provider=llm_provider,
            model_used=model_used,
        )


# Export singleton
operations_analytics_agent = OperationsAnalyticsAgent()
