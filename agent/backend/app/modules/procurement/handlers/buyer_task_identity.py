"""采购员任务身份解析。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import Settings
from backend.app.db.models.user import User
from backend.app.services.session_state import SessionStateService


async def resolve_buyer_user(
    *,
    auth_session_factory: Callable[[], AsyncSession],
    session_state: SessionStateService,
    payload: dict[str, Any],
    settings: Settings,
) -> User:
    buyer_erp_user_id = payload.get("buyerErpUserId") or payload.get("buyerUserId")
    if buyer_erp_user_id not in (None, ""):
        return await session_state.ensure_erp_user_identity(str(buyer_erp_user_id))

    buyer_auth_user_id = payload.get("buyerAuthUserId") or payload.get("authUserId")
    if buyer_auth_user_id not in (None, ""):
        return await session_state.ensure_auth_user_identity(UUID(str(buyer_auth_user_id)))

    async with auth_session_factory() as session:
        result = await session.execute(
            select(AuthUser).where(
                AuthUser.is_active.is_(True),
                AuthUser.role.in_({"buyer", "admin"}),
            )
        )
        users = list(result.scalars().all())
        buyers = [item for item in users if item.role == "buyer"]
        selected = buyers[0] if len(buyers) == 1 else users[0] if len(users) == 1 else None
        if selected is not None:
            return await session_state.ensure_auth_user_identity(selected.id)

    if settings.is_dev:
        return await session_state.ensure_dev_user()
    raise ValueError("未能确定采购员，请传 buyerErpUserId 或 buyerAuthUserId。")
