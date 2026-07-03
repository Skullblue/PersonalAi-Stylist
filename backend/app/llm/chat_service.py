from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.client import LLMClient
from app.llm.context_builder import build_system_prompt, load_conversation_history
from app.models.chat_history import ChatHistory, SenderType
from app.models.user import User


async def process_chat_message(
    session: AsyncSession,
    user: User,
    message: str,
    llm_client: LLMClient | None = None,
) -> str:
    user_msg = ChatHistory(
        user_id=user.id,
        sender=SenderType.USER,
        message=message,
    )
    session.add(user_msg)
    await session.flush()

    system_prompt = await build_system_prompt(session, user)
    history = await load_conversation_history(session, user.id)
    messages = [
        {"role": "system", "content": system_prompt},
        *history,
        {"role": "user", "content": message},
    ]

    client = llm_client or LLMClient()

    try:
        reply = await client.chat_completion(messages)
    except Exception:
        reply = (
            "I'm sorry, I'm having trouble connecting to my AI service right now. "
            "Please check that your OpenRouter API key is configured and try again."
        )

    ai_msg = ChatHistory(
        user_id=user.id,
        sender=SenderType.AI,
        message=reply,
    )
    session.add(ai_msg)
    await session.flush()

    return reply


async def process_chat_message_stream(
    session: AsyncSession,
    user: User,
    message: str,
    llm_client: LLMClient | None = None,
) -> AsyncGenerator[str, None]:
    user_msg = ChatHistory(
        user_id=user.id,
        sender=SenderType.USER,
        message=message,
    )
    session.add(user_msg)
    await session.flush()

    system_prompt = await build_system_prompt(session, user)
    history = await load_conversation_history(session, user.id)
    messages = [
        {"role": "system", "content": system_prompt},
        *history,
        {"role": "user", "content": message},
    ]

    client = llm_client or LLMClient()
    full_reply: list[str] = []

    try:
        async for token in client.chat_completion_stream(messages):
            full_reply.append(token)
            yield token
    except Exception:
        fallback = (
            "I'm sorry, I'm having trouble connecting to my AI service right now. "
            "Please check that your OpenRouter API key is configured and try again."
        )
        yield fallback
        full_reply = [fallback]

    ai_msg = ChatHistory(
        user_id=user.id,
        sender=SenderType.AI,
        message="".join(full_reply),
    )
    session.add(ai_msg)
    await session.flush()
