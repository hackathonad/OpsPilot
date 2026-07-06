from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.executive_copilot.agent import executive_copilot_agent
from app.agents.executive_copilot.context_builder import build_context, build_suggestions_from_context
from app.agents.executive_copilot.query_engine import query_engine
from app.agents.executive_copilot.schemas import (
    ExecutiveCopilotChatRequest,
    ExecutiveCopilotHistoryResponse,
    ExecutiveCopilotResponse,
    ExecutiveCopilotSuggestion,
)
from app.database.session import get_db
from app.core.logging import logger

router = APIRouter()


@router.post("/chat", response_model=ExecutiveCopilotResponse)
async def chat(payload: ExecutiveCopilotChatRequest, db: Session = Depends(get_db)):
    try:
        output = await executive_copilot_agent.execute(payload.model_dump(), db=db)
        if not output.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=output.error or "Executive Copilot Agent failed",
            )
        return ExecutiveCopilotResponse.model_validate(output.data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"[CopilotEndpoint] Chat failed: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/history", response_model=ExecutiveCopilotHistoryResponse)
async def history(
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=50),
    conversation_id: Optional[str] = Query(None),
):
    try:
        return executive_copilot_agent.build_history(db, limit=limit, conversation_id=conversation_id)
    except Exception as exc:
        logger.error(f"[CopilotEndpoint] History failed: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/suggestions", response_model=List[ExecutiveCopilotSuggestion])
async def suggestions(db: Session = Depends(get_db)):
    try:
        query_result = query_engine.collect(db, "What should I look at today?", limit=5)
        bundle = build_context(query_result, "What should I look at today?")
        return [ExecutiveCopilotSuggestion(**item) for item in build_suggestions_from_context(bundle.context)]
    except Exception as exc:
        logger.error(f"[CopilotEndpoint] Suggestions failed: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
