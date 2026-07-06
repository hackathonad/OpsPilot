from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.analytics.kpi_calculator import calculate_kpis
from app.agents.analytics.recommendation_engine import generate_recommendations
from app.agents.analytics.report_builder import build_report
from app.agents.analytics.schemas import (
    AnalyticsAgentInput,
    AnalyticsAgentOutput,
    InventoryTrendReport,
    KPIResult,
    SupplierPerformanceReport,
)
from app.agents.analytics.supplier_performance import calculate_supplier_performance
from app.agents.analytics.trend_detector import detect_inventory_trends
from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.core.logging import logger


class OperationsAnalyticsAgent(BaseAgent):
    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Operations Analytics Agent",
            role="Operations BI & Strategy Analyst",
            description=(
                "Analyzes completed workflows, operational health, inventory movement, "
                "and supplier performance to generate deterministic operational intelligence."
            ),
            agent_type="operations_analytics",
            version="1.0.0",
            next_agent=None,
            supported_intents=["analytics_dashboard", "operations_insights"],
        )

    async def execute(self, input_data: Dict[str, Any], db: Optional[Session] = None) -> AgentOutput:
        normalized = self.validate(input_data).model_dump()
        return await super().execute(normalized, db=db)

    def validate(self, input_data: Dict[str, Any]) -> AnalyticsAgentInput:
        try:
            return AnalyticsAgentInput(**(input_data or {}))
        except Exception as exc:
            raise ValueError(f"Invalid input for Operations Analytics Agent: {exc}")

    def health_check(self, db: Optional[Session] = None) -> Dict[str, Any]:
        if db is None:
            return {"healthy": True, "database_connected": False, "message": "Dry-run mode enabled"}

        kpis = calculate_kpis(db)
        return {
            "healthy": True,
            "database_connected": True,
            "total_workflows": kpis.total_workflows,
            "successful_workflows": kpis.successful_workflows,
            "failed_workflows": kpis.failed_workflows,
        }

    def publish_event(
        self,
        db: Optional[Session],
        workflow_log_id: Optional[int],
        event: str,
        message: str,
    ) -> None:
        if db is None:
            logger.info(f"[{self.metadata.name}] {event}: {message}")
            return
        WorkflowEventLogger.log_event(db, workflow_log_id, event, message)

    def log_execution(self, payload: AnalyticsAgentInput, output_data: Dict[str, Any]) -> None:
        logger.info(
            f"[{self.metadata.name}] Completed analytics run for range={payload.range_days}d, "
            f"health={output_data.get('operational_health_score', 0):.1f}, "
            f"recommendations={len(output_data.get('recommendations', []))}"
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        payload = self.validate(input_data)

        self.publish_event(
            db,
            payload.workflow_log_id,
            "ANALYTICS_AGENT_STARTED",
            f"Operations Analytics Agent started with range={payload.range_days}d and limit={payload.limit}.",
        )

        kpis: KPIResult = calculate_kpis(db)
        trends: InventoryTrendReport = detect_inventory_trends(
            db, range_days=payload.range_days, limit=payload.limit
        )
        supplier_performance: SupplierPerformanceReport = calculate_supplier_performance(
            db, range_days=payload.range_days, limit=payload.supplier_limit
        )
        recommendations = generate_recommendations(kpis, trends, supplier_performance)
        report = build_report(kpis, trends, supplier_performance, recommendations)

        output_data: Dict[str, Any] = {
            **report,
            "kpis": kpis.model_dump(),
            "trends": trends.model_dump(),
            "supplier_performance": supplier_performance.model_dump(),
            "recommendations": recommendations,
        }

        try:
            AnalyticsAgentOutput.model_validate(output_data)
        except Exception as exc:
            raise ValueError(f"Operations Analytics Agent output validation failed: {exc}")

        self.log_execution(payload, output_data)

        self.publish_event(
            db,
            payload.workflow_log_id,
            "ANALYTICS_AGENT_COMPLETED",
            (
                f"Operations Analytics Agent completed successfully with health score "
                f"{output_data['operational_health_score']:.1f}/100."
            ),
        )

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=1.0,
            next_agent=None,
            tokens_used=0,
            llm_provider="deterministic",
            model_used="rules-v1",
        )


operations_analytics_agent = OperationsAnalyticsAgent()
