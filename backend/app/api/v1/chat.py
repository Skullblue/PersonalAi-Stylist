from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.auth.dependencies import CurrentUser
from app.dependencies import SessionDep
from app.llm.chat_service import process_chat_message
from app.models.chat_history import ChatHistory
from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def send_message(
    body: ChatRequest,
    session: SessionDep,
    current_user: CurrentUser,
) -> ChatResponse:
    if not body.message.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty",
        )
    reply = await process_chat_message(
        session=session,
        user=current_user,
        message=body.message,
    )
    return ChatResponse(reply=reply)


@router.get("", response_model=PaginatedResponse[ChatHistoryResponse])
async def list_chat_history(
    session: SessionDep,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[ChatHistoryResponse]:
    count_result = await session.execute(
        select(func.count()).select_from(ChatHistory).where(ChatHistory.user_id == current_user.id)
    )
    total = count_result.scalar() or 0

    result = await session.execute(
        select(ChatHistory)
        .where(ChatHistory.user_id == current_user.id)
        .order_by(ChatHistory.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    messages = result.scalars().all()

    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[ChatHistoryResponse.model_validate(m) for m in messages],
    )
