from __future__ import annotations

from contextlib import suppress

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.auth.dependencies import CurrentUser
from app.dependencies import SessionDep
from app.models.feedback import Feedback, FeedbackType
from app.models.outfit import Outfit
from app.recommendations.learning import learn_from_feedback
from app.schemas.feedback import FeedbackCreate, FeedbackResponse

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def create_feedback(
    body: FeedbackCreate,
    session: SessionDep,
    current_user: CurrentUser,
) -> FeedbackResponse:
    outfit_result = await session.execute(
        select(Outfit).where(
            Outfit.id == body.outfit_id,
            Outfit.user_id == current_user.id,
        )
    )
    outfit = outfit_result.scalar_one_or_none()
    if outfit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit not found or not owned by user",
        )

    feedback = Feedback(
        user_id=current_user.id,
        outfit_id=body.outfit_id,
        type=FeedbackType(body.type),
        value=body.value,
    )
    session.add(feedback)
    await session.flush()

    with suppress(Exception):
        await learn_from_feedback(session, feedback)

    return FeedbackResponse.model_validate(feedback)


@router.get("", response_model=list[FeedbackResponse])
async def list_feedback(
    session: SessionDep,
    current_user: CurrentUser,
) -> list[FeedbackResponse]:
    result = await session.execute(
        select(Feedback)
        .where(Feedback.user_id == current_user.id)
        .order_by(Feedback.created_at.desc())
    )
    feedbacks = result.scalars().all()
    return [FeedbackResponse.model_validate(fb) for fb in feedbacks]
