from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, field_validator


class ChatRequest(BaseModel):
    message: str = ""


class ChatResponse(BaseModel):
    reply: str
    conversation_id: int | None = None


class ChatHistoryCreate(BaseModel):
    message: str
    sender: str

    @field_validator("sender")
    @classmethod
    def validate_sender(cls, v: str) -> str:
        if v not in ("user", "ai"):
            raise ValueError('sender must be "user" or "ai"')
        return v


class ChatHistoryResponse(BaseModel):
    id: int
    user_id: int
    sender: str
    message: str
    created_at: datetime

    model_config = {"from_attributes": True}
