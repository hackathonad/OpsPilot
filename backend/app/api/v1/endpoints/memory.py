from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.memory.agent import memory_agent
from app.agents.memory.schemas import (
    MemoryAgentInput,
    MemoryLessonsResponse,
    MemoryRecommendationsResponse,
    MemoryRetrainResponse,
    MemoryWorkflowsResponse,
)
from app.database.session import get_db
from app.core.logging import logger

router = APIRouter()


@router.get("/workflows", response_model=MemoryWorkflowsResponse)
async def get_memory_workflows(
    db: Session = Depends(get_db),
    limit: int = Query(10, ge=1, le=50),
    workflow_log_id: int | None = Query(None),
):
    try:
        return memory_agent.get_workflows(db, limit=limit, workflow_log_id=workflow_log_id)
    except Exception as exc:
        logger.error(f"[MemoryEndpoint] Failed to load workflows: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/lessons", response_model=MemoryLessonsResponse)
async def get_memory_lessons(
    db: Session = Depends(get_db),
    limit: int = Query(10, ge=1, le=50),
):
    try:
        return memory_agent.get_lessons(db, limit=limit)
    except Exception as exc:
        logger.error(f"[MemoryEndpoint] Failed to load lessons: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/recommendations", response_model=MemoryRecommendationsResponse)
async def get_memory_recommendations(
    db: Session = Depends(get_db),
    limit: int = Query(10, ge=1, le=50),
):
    try:
        return memory_agent.get_recommendations(db, limit=limit)
    except Exception as exc:
        logger.error(f"[MemoryEndpoint] Failed to load recommendations: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.post("/retrain", response_model=MemoryRetrainResponse)
async def retrain_memory_agent(payload: MemoryAgentInput, db: Session = Depends(get_db)):
    try:
        output = await memory_agent.execute(payload.model_dump(), db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Memory Agent failed",
            )
        return MemoryRetrainResponse.model_validate(output.data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"[MemoryEndpoint] Failed to retrain memory agent: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
