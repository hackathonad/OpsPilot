from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.analytics.agent import operations_analytics_agent
from app.database.session import get_db
from app.core.logging import logger

router = APIRouter()


@router.get("/dashboard", response_model=Dict[str, Any])
async def get_analytics_dashboard(db: Session = Depends(get_db)):
    """
    Retrieves the complete operations analytics dashboard data, including
    KPIs, supplier scorecard, inventory insights, executive summary, recommendations,
    and operational health score.
    """
    try:
        output = await operations_analytics_agent.execute(input_data={}, db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Operations Analytics Agent failed",
            )
        return output.data
    except Exception as e:
        logger.error(f"[AnalyticsEndpoint] Failed to get dashboard: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/summary", response_model=Dict[str, Any])
async def get_analytics_summary(db: Session = Depends(get_db)):
    """
    Retrieves the daily AI-generated executive summary.
    """
    try:
        output = await operations_analytics_agent.execute(input_data={}, db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Operations Analytics Agent failed",
            )
        return {
            "executive_summary": output.data.get("executive_summary", ""),
            "daily_operations_report": output.data.get("daily_operations_report", ""),
            "operational_health_score": output.data.get("operational_health_score", 0.0),
        }
    except Exception as e:
        logger.error(f"[AnalyticsEndpoint] Failed to get summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/supplier-performance", response_model=Dict[str, Any])
async def get_supplier_performance(db: Session = Depends(get_db)):
    """
    Retrieves the supplier performance scorecard and ranking.
    """
    try:
        output = await operations_analytics_agent.execute(input_data={}, db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Operations Analytics Agent failed",
            )
        return output.data.get("supplier_performance", {})
    except Exception as e:
        logger.error(f"[AnalyticsEndpoint] Failed to get supplier scorecard: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/inventory-insights", response_model=Dict[str, Any])
async def get_inventory_insights(db: Session = Depends(get_db)):
    """
    Retrieves inventory analytics including stock reorder recommendations and predictions.
    """
    try:
        output = await operations_analytics_agent.execute(input_data={}, db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Operations Analytics Agent failed",
            )
        return output.data.get("trends", {})
    except Exception as e:
        logger.error(f"[AnalyticsEndpoint] Failed to get inventory insights: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/recommendations", response_model=Dict[str, List[str]])
async def get_analytics_recommendations(db: Session = Depends(get_db)):
    """
    Retrieves the list of AI-generated operations improvement recommendations.
    """
    try:
        output = await operations_analytics_agent.execute(input_data={}, db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Operations Analytics Agent failed",
            )
        return {"recommendations": output.data.get("recommendations", [])}
    except Exception as e:
        logger.error(f"[AnalyticsEndpoint] Failed to get recommendations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
