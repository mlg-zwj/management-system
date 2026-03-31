from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_ai.entity.do.ai_chat_session_do import AiChatMessage, AiChatSession


class AiChatRuntimeDao:
    """
    LangGraph chat session/message persistence helpers.
    """

    @classmethod
    async def get_session_by_id(cls, db: AsyncSession, session_id: str) -> AiChatSession | None:
        return (await db.execute(select(AiChatSession).where(AiChatSession.session_id == session_id))).scalars().first()

    @classmethod
    async def list_sessions_by_user_id(cls, db: AsyncSession, user_id: int) -> list[AiChatSession]:
        return (
            (
                await db.execute(
                    select(AiChatSession)
                    .where(AiChatSession.user_id == user_id)
                    .order_by(AiChatSession.updated_at.desc(), AiChatSession.created_at.desc())
                )
            )
            .scalars()
            .all()
        )

    @classmethod
    async def add_session(cls, db: AsyncSession, chat_session: AiChatSession) -> AiChatSession:
        db.add(chat_session)
        await db.flush()
        return chat_session

    @classmethod
    async def update_session(cls, db: AsyncSession, session_id: str, session_data: dict[str, Any]) -> None:
        await db.execute(update(AiChatSession).where(AiChatSession.session_id == session_id).values(**session_data))

    @classmethod
    async def delete_session(cls, db: AsyncSession, session_id: str) -> None:
        await db.execute(delete(AiChatMessage).where(AiChatMessage.session_id == session_id))
        await db.execute(delete(AiChatSession).where(AiChatSession.session_id == session_id))

    @classmethod
    async def get_message_by_id(cls, db: AsyncSession, message_id: str) -> AiChatMessage | None:
        return (await db.execute(select(AiChatMessage).where(AiChatMessage.message_id == message_id))).scalars().first()

    @classmethod
    async def list_messages_by_session_id(cls, db: AsyncSession, session_id: str) -> list[AiChatMessage]:
        return (
            (
                await db.execute(
                    select(AiChatMessage)
                    .where(AiChatMessage.session_id == session_id)
                    .order_by(AiChatMessage.sequence_no.asc(), AiChatMessage.message_pk.asc())
                )
            )
            .scalars()
            .all()
        )

    @classmethod
    async def list_messages_by_run_id(
        cls, db: AsyncSession, session_id: str, run_id: str
    ) -> list[AiChatMessage]:
        return (
            (
                await db.execute(
                    select(AiChatMessage)
                    .where(AiChatMessage.session_id == session_id, AiChatMessage.run_id == run_id)
                    .order_by(AiChatMessage.sequence_no.asc(), AiChatMessage.message_pk.asc())
                )
            )
            .scalars()
            .all()
        )

    @classmethod
    async def get_message_count_by_session_id(cls, db: AsyncSession, session_id: str) -> int:
        return (
            await db.scalar(select(func.count(AiChatMessage.message_pk)).where(AiChatMessage.session_id == session_id))
        ) or 0

    @classmethod
    async def add_message(cls, db: AsyncSession, chat_message: AiChatMessage) -> AiChatMessage:
        db.add(chat_message)
        await db.flush()
        return chat_message

    @classmethod
    async def update_message(cls, db: AsyncSession, message_pk: int, message_data: dict[str, Any]) -> None:
        await db.execute(update(AiChatMessage).where(AiChatMessage.message_pk == message_pk).values(**message_data))

    @classmethod
    async def delete_messages_by_ids(cls, db: AsyncSession, session_id: str, message_ids: list[str]) -> None:
        if not message_ids:
            return
        await db.execute(
            delete(AiChatMessage).where(
                AiChatMessage.session_id == session_id,
                AiChatMessage.message_id.in_(message_ids),
            )
        )
