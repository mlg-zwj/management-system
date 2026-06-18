"""会话生命周期和状态持久化服务。

该服务负责 Agent 会话的数据库表示，并在 Redis 可用时缓存热点快照。
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import make_logger
from backend.app.db.models import AgentSession, User
from backend.app.erp_identity import ROLE_RESIDENT_ALIASES
from backend.app.errors import SessionNotFoundError

logger = make_logger("agent")
UTC = timezone.utc
DELETED_SESSION_TITLE = "[deleted]"
DELETED_SESSION_STATUS = "deleted"


@dataclass(slots=True)
class SessionSnapshot:
    """在路由、Agent 和服务之间传递的类不可变会话快照。"""

    id: UUID
    user_id: UUID
    title: str | None
    state: dict[str, Any]
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def as_cache_payload(self) -> dict[str, Any]:
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "title": self.title,
            "state": self.state,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SessionStateService:
    """创建、加载、修改、缓存和软删除 Agent 会话。"""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        *,
        redis_client: Any | None = None,
        cache_ttl_seconds: int = 3600,
    ) -> None:
        self._session_factory = session_factory
        self._redis = redis_client
        self._cache_ttl_seconds = cache_ttl_seconds

    def _key(self, session_id: str | UUID) -> str:
        return f"agent:session:{session_id}"

    def _is_deleted_state(self, state: dict[str, Any]) -> bool:
        return state.get("status") == DELETED_SESSION_STATUS

    def _snapshot_from_row(self, row: AgentSession, state: dict[str, Any] | None = None) -> SessionSnapshot:
        return SessionSnapshot(
            row.id,
            row.user_id,
            row.title,
            state if state is not None else dict(row.state),
            row.created_at,
            row.updated_at,
        )

    async def ensure_dev_user(self) -> User:
        async with self._session_factory() as session:
            result = await session.execute(select(User).where(User.email == "dev@local"))
            user = result.scalar_one_or_none()
            if user is not None:
                return user
            user = User(email="dev@local", hashed_password="dev-only")
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    async def ensure_auth_user_identity(self, auth_user_id: UUID) -> User:
        """Mirror an auth identity into the main DB only for existing FK ownership."""

        email = f"{auth_user_id}@auth.agent.local"
        async with self._session_factory() as session:
            user = await session.get(User, auth_user_id)
            if user is not None:
                return user

            result = await session.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()
            if user is not None:
                return user

            user = User(
                id=auth_user_id,
                email=email,
                hashed_password="managed-by-auth-db",
                is_active=True,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    async def ensure_erp_user_identity(self, erp_user_id: str | int, *, user_name: str = "") -> User:
        """Mirror an ERP login identity into the main DB for session ownership only."""

        stable_id = uuid5(NAMESPACE_URL, f"agent:erp-user:{erp_user_id}")
        email = f"erp-{erp_user_id}@erp.agent.local"
        async with self._session_factory() as session:
            user = await session.get(User, stable_id)
            if user is not None:
                return user

            result = await session.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()
            if user is not None:
                return user

            user = User(
                id=stable_id,
                email=email,
                hashed_password=f"managed-by-erp:{user_name or erp_user_id}",
                is_active=True,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    async def ensure_role_resident_identity(self, role_key: str) -> User:
        """Return a synthetic owner for shared non-supplier role resident sessions."""

        normalized = _normalize_role_resident_key(role_key)
        stable_id = uuid5(NAMESPACE_URL, f"agent:role-resident:{normalized}")
        email = f"role-resident-{normalized}@agent.agent.local"
        async with self._session_factory() as session:
            user = await session.get(User, stable_id)
            if user is not None:
                return user

            result = await session.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()
            if user is not None:
                return user

            user = User(
                id=stable_id,
                email=email,
                hashed_password=f"managed-by-role-resident:{normalized}",
                is_active=True,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    async def find_role_resident_session(self, role_key: str) -> SessionSnapshot | None:
        """Return an existing shared role resident session without creating one."""

        requested = str(role_key or "").strip().lower() or "buyer"
        normalized = _normalize_role_resident_key(role_key)
        stable_id = uuid5(NAMESPACE_URL, f"agent:role-resident:{normalized}")
        accepted_session_kinds = {f"{normalized}_resident", f"{requested}_resident"}
        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession)
                .where(AgentSession.user_id == stable_id)
                .order_by(AgentSession.created_at.asc())
            )
            for row in result.scalars().all():
                state = dict(row.state or {})
                if (
                    state.get("sessionKind") in accepted_session_kinds
                    and not self._is_deleted_state(state)
                ):
                    snapshot = self._snapshot_from_row(row, state)
                    await self._cache_set(snapshot)
                    return snapshot
        return None

    async def list_sessions_for_users(self, user_ids: list[UUID]) -> list[SessionSnapshot]:
        """Return non-deleted sessions owned by the given Agent user ids."""

        if not user_ids:
            return []
        unique_user_ids = list(dict.fromkeys(user_ids))
        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession)
                .where(AgentSession.user_id.in_(unique_user_ids))
                .order_by(
                    AgentSession.updated_at.desc().nullslast(),
                    AgentSession.created_at.desc().nullslast(),
                )
            )
            snapshots: list[SessionSnapshot] = []
            for row in result.scalars().all():
                state = dict(row.state or {})
                if self._is_deleted_state(state):
                    continue
                snapshot = self._snapshot_from_row(row, state)
                await self._cache_set(snapshot)
                snapshots.append(snapshot)
            return snapshots

    async def create_session(
        self,
        *,
        user_id: UUID,
        title: str | None = None,
        initial_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        session_id = uuid4()
        row = AgentSession(
            id=session_id,
            user_id=user_id,
            title=title,
            state=initial_state or {},
        )
        async with self._session_factory() as session:
            session.add(row)
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info("session_created", session_id=str(row.id), user_id=str(user_id))
        return snapshot

    async def ensure_supplier_resident_session(self, *, user_id: UUID) -> SessionSnapshot:
        """Return the supplier's long-lived system conversation, creating it if needed."""

        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession)
                .where(AgentSession.user_id == user_id)
                .order_by(AgentSession.created_at.asc())
            )
            for row in result.scalars().all():
                state = dict(row.state or {})
                if (
                    state.get("sessionKind") == "supplier_resident"
                    and not self._is_deleted_state(state)
                ):
                    if state.get("roleResidentKey") != "supplier":
                        state = {
                            **state,
                            "roleResidentKey": "supplier",
                            "roleResidentLabel": "供应商",
                            "roleResidentTitle": "供应商常驻会话",
                        }
                        row.state = state
                        await session.commit()
                        await session.refresh(row)
                    snapshot = self._snapshot_from_row(row, state)
                    await self._cache_set(snapshot)
                    return snapshot

            now = datetime.now(UTC).isoformat()
            row = AgentSession(
                id=uuid4(),
                user_id=user_id,
                title="供应商常驻会话",
                state={
                    "status": "supplier_resident_idle",
                    "sessionKind": "supplier_resident",
                    "roleResidentKey": "supplier",
                    "roleResidentLabel": "供应商",
                    "roleResidentTitle": "供应商常驻会话",
                    "supplier_orders": [],
                    "messages": [
                        {
                            "id": str(uuid4()),
                            "role": "assistant",
                            "content": (
                                "这里是供应商常驻会话。系统会在这里持续发送询价、"
                                "下单和跟单消息。"
                            ),
                            "created_at": now,
                        }
                    ],
                },
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info(
            "supplier_resident_session_ensured",
            session_id=str(row.id),
            user_id=str(user_id),
        )
        return snapshot

    async def find_supplier_resident_sessions_by_partner_id(
        self,
        partner_id: int,
    ) -> list[SessionSnapshot]:
        """Return existing supplier resident sessions that were synced with an ERP partner."""

        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession).order_by(AgentSession.created_at.asc())
            )
            snapshots: list[SessionSnapshot] = []
            for row in result.scalars().all():
                state = dict(row.state or {})
                if self._is_deleted_state(state):
                    continue
                if state.get("sessionKind") != "supplier_resident":
                    continue
                try:
                    erp_partner_id = int(str(state.get("erpPartnerId") or ""))
                except (TypeError, ValueError):
                    continue
                if erp_partner_id == partner_id:
                    snapshot = self._snapshot_from_row(row, state)
                    await self._cache_set(snapshot)
                    snapshots.append(snapshot)
            return snapshots

    async def ensure_buyer_resident_session(self, *, user_id: UUID) -> SessionSnapshot:
        """Return the buyer's long-lived procurement conversation, creating it if needed."""

        return await self.ensure_role_resident_session(
            role_key="purchase_user",
            user_id=user_id,
            title="采购人员常驻会话",
            welcome=(
                "这里是采购人员常驻会话。系统会在这里持续发送拆单、询价、"
                "供应商报价、截单比价和异常跟进消息。"
            ),
            extra_state={
                "roleResidentLabel": "采购人员",
                "roleResidentTitle": "采购人员常驻会话",
                "buyer_quote_notifications": [],
            },
        )

    async def ensure_buyer_supplier_order_session(
        self,
        *,
        user_id: UUID,
        assignment: dict[str, Any],
        extra_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        """Return the buyer-side conversation bound to one supplier order."""

        order_supplier_id = _first_text(assignment, ("id", "orderSupplierId"))
        purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        purchase_order_id = (
            _first_text(purchase_order, ("id", "purchaseOrderId"))
            or _first_text(assignment, ("purchaseOrderId",))
        )
        if not order_supplier_id or not purchase_order_id:
            raise ValueError("供应商订单缺少会话绑定 ID。")

        order_no = (
            _first_text(payload, ("orderNo", "purchaseOrderNo"))
            or _first_text(purchase_order, ("orderNo", "purchaseOrderNo"))
            or "当前订单"
        )
        request_no = (
            _first_text(payload, ("requestNo", "purchaseRequestNo"))
            or _first_text(purchase_order, ("requestNo", "purchaseRequestNo"))
        )
        supplier_code = _first_text(assignment, ("supplierCode",))
        supplier_name = _first_text(assignment, ("supplierName",)) or "供应商"
        title = f"{supplier_name} · {order_no} 跟单"
        base_state = {
            "status": "buyer_supplier_order_active",
            "sessionKind": "buyer_supplier_order",
            "roleResidentKey": "purchase_user",
            "roleResidentLabel": "采购人员",
            "roleResidentTitle": "采购人员常驻会话",
            "roleContextKey": "purchase_user",
            "roleContextLabel": "采购人员",
            "roleContextTitle": "供应商订单跟单",
            "orderSupplierId": order_supplier_id,
            "purchaseOrderId": purchase_order_id,
            "orderNo": order_no,
            "requestNo": request_no,
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "supplier_order": assignment,
            "supplierOrder": assignment,
            **(extra_state or {}),
        }

        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession)
                .where(AgentSession.user_id == user_id)
                .order_by(AgentSession.created_at.asc())
            )
            for row in result.scalars().all():
                state = dict(row.state or {})
                if self._is_deleted_state(state):
                    continue
                if (
                    state.get("sessionKind") == "buyer_supplier_order"
                    and str(state.get("orderSupplierId") or "") == order_supplier_id
                ):
                    next_state = {
                        **state,
                        **base_state,
                        "messages": state.get("messages", []),
                    }
                    changed = row.title != title or next_state != state
                    if changed:
                        row.title = title
                        row.state = next_state
                        await session.commit()
                        await session.refresh(row)
                    snapshot = self._snapshot_from_row(row)
                    await self._cache_set(snapshot)
                    return snapshot

            row = AgentSession(
                id=uuid4(),
                user_id=user_id,
                title=title,
                state={
                    **base_state,
                    "messages": [],
                },
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info(
            "buyer_supplier_order_session_ensured",
            session_id=str(row.id),
            user_id=str(user_id),
            order_supplier_id=order_supplier_id,
        )
        return snapshot

    async def ensure_supplier_order_followup_session(
        self,
        *,
        user_id: UUID,
        assignment: dict[str, Any],
        extra_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        """Return the supplier-side conversation bound to one order follow-up."""

        order_supplier_id = _first_text(assignment, ("id", "orderSupplierId"))
        purchase_order = assignment.get("order") if isinstance(assignment.get("order"), dict) else {}
        payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
        purchase_order_id = (
            _first_text(purchase_order, ("id", "purchaseOrderId"))
            or _first_text(assignment, ("purchaseOrderId",))
        )
        if not order_supplier_id or not purchase_order_id:
            raise ValueError("供应商订单缺少跟单会话绑定 ID。")

        order_no = (
            _first_text(payload, ("orderNo", "purchaseOrderNo"))
            or _first_text(purchase_order, ("orderNo", "purchaseOrderNo"))
            or "当前订单"
        )
        request_no = (
            _first_text(payload, ("requestNo", "purchaseRequestNo"))
            or _first_text(purchase_order, ("requestNo", "purchaseRequestNo"))
        )
        supplier_code = _first_text(assignment, ("supplierCode",))
        supplier_name = _first_text(assignment, ("supplierName",)) or "供应商"
        supplier_partner_id = (
            _first_text(assignment, ("supplierExternalId", "externalSupplierId", "partnerId"))
            or _first_text(payload, ("supplierExternalId", "externalSupplierId", "partnerId"))
        )
        title = f"采购跟单 · {order_no}"
        base_state = {
            "status": "supplier_order_followup_active",
            "sessionKind": "supplier_order_followup",
            "roleContextKey": "supplier",
            "roleContextLabel": "供应商",
            "roleContextTitle": "供应商订单跟单",
            "orderSupplierId": order_supplier_id,
            "purchaseOrderId": purchase_order_id,
            "orderNo": order_no,
            "requestNo": request_no,
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "supplierOrder": assignment,
            **(extra_state or {}),
        }
        if supplier_partner_id:
            base_state["erpPartnerId"] = supplier_partner_id

        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession)
                .where(AgentSession.user_id == user_id)
                .order_by(AgentSession.created_at.asc())
            )
            for row in result.scalars().all():
                state = dict(row.state or {})
                if self._is_deleted_state(state):
                    continue
                if (
                    state.get("sessionKind") == "supplier_order_followup"
                    and str(state.get("orderSupplierId") or "") == order_supplier_id
                ):
                    next_state = {
                        **state,
                        **base_state,
                        "messages": state.get("messages", []),
                    }
                    changed = row.title != title or next_state != state
                    if changed:
                        row.title = title
                        row.state = next_state
                        await session.commit()
                        await session.refresh(row)
                    snapshot = self._snapshot_from_row(row)
                    await self._cache_set(snapshot)
                    return snapshot

            row = AgentSession(
                id=uuid4(),
                user_id=user_id,
                title=title,
                state={
                    **base_state,
                    "messages": [],
                },
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info(
            "supplier_order_followup_session_ensured",
            session_id=str(row.id),
            user_id=str(user_id),
            order_supplier_id=order_supplier_id,
        )
        return snapshot

    async def ensure_role_resident_session(
        self,
        *,
        role_key: str,
        user_id: UUID,
        title: str | None = None,
        welcome: str | None = None,
        extra_state: dict[str, Any] | None = None,
    ) -> SessionSnapshot:
        """Return a shared long-lived conversation for a non-supplier role."""

        requested = str(role_key or "").strip().lower() or "buyer"
        normalized = _normalize_role_resident_key(role_key)
        session_kind = f"{normalized}_resident"
        accepted_session_kinds = {session_kind, f"{requested}_resident"}
        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentSession)
                .where(AgentSession.user_id == user_id)
                .order_by(AgentSession.created_at.asc())
            )
            for row in result.scalars().all():
                state = dict(row.state or {})
                if (
                    state.get("sessionKind") in accepted_session_kinds
                    and not self._is_deleted_state(state)
                ):
                    next_state = {
                        **state,
                        "sessionKind": session_kind,
                        "roleResidentKey": normalized,
                    }
                    current_status = str(next_state.get("status") or "")
                    if requested != normalized and current_status.startswith(f"{requested}_resident_"):
                        next_state["status"] = current_status.replace(
                            f"{requested}_resident_",
                            f"{normalized}_resident_",
                            1,
                        )
                    for key, value in (extra_state or {}).items():
                        if key in {"roleResidentLabel", "roleResidentTitle"} or key not in next_state:
                            next_state[key] = value
                    next_title = title or row.title or f"{normalized} 常驻会话"
                    changed = row.title != next_title or next_state != state
                    if changed:
                        row.title = next_title
                        row.state = next_state
                        await session.commit()
                        await session.refresh(row)
                    snapshot = self._snapshot_from_row(row)
                    await self._cache_set(snapshot)
                    return snapshot

            now = datetime.now(UTC).isoformat()
            row = AgentSession(
                id=uuid4(),
                user_id=user_id,
                title=title or f"{normalized} 常驻会话",
                state={
                    "status": f"{normalized}_resident_idle",
                    "sessionKind": session_kind,
                    "roleResidentKey": normalized,
                    "roleResidentTitle": title or f"{normalized} 常驻会话",
                    **(extra_state or {}),
                    "messages": [
                        {
                            "id": str(uuid4()),
                            "role": "assistant",
                            "content": welcome or f"这里是 {normalized} 角色常驻会话。",
                            "created_at": now,
                        }
                    ],
                },
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info(
            "role_resident_session_ensured",
            session_id=str(row.id),
            user_id=str(user_id),
            role_key=normalized,
        )
        return snapshot

    async def get_session(self, session_id: str | UUID) -> SessionSnapshot:
        """优先从 Redis 读取，未命中时回退到数据库行。"""

        try:
            normalized_session_id = UUID(str(session_id))
        except ValueError as exc:
            raise SessionNotFoundError(str(session_id)) from exc

        cached = await self._cache_get(session_id)
        if cached is not None:
            if self._is_deleted_state(cached.state):
                raise SessionNotFoundError(str(session_id))
            return cached

        async with self._session_factory() as session:
            row = await session.get(AgentSession, normalized_session_id)
            if row is None:
                raise SessionNotFoundError(str(session_id))

        state = dict(row.state)
        if self._is_deleted_state(state):
            raise SessionNotFoundError(str(session_id))

        snapshot = self._snapshot_from_row(row, state)
        await self._cache_set(snapshot)
        return snapshot

    async def patch_state(self, session_id: str | UUID, patch: dict[str, Any]) -> SessionSnapshot:
        async with self._session_factory() as session:
            row = await session.get(AgentSession, UUID(str(session_id)))
            if row is None:
                raise SessionNotFoundError(str(session_id))
            row.state = {**dict(row.state), **patch}
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info("session_state_patched", session_id=str(session_id), patch_keys=sorted(patch))
        return snapshot

    async def replace_state(
        self,
        session_id: str | UUID,
        state: dict[str, Any],
    ) -> SessionSnapshot:
        async with self._session_factory() as session:
            row = await session.get(AgentSession, UUID(str(session_id)))
            if row is None:
                raise SessionNotFoundError(str(session_id))
            row.state = state
            await session.commit()
            await session.refresh(row)

        snapshot = self._snapshot_from_row(row)
        await self._cache_set(snapshot)
        logger.info("session_state_replaced", session_id=str(session_id))
        return snapshot

    async def delete_session(self, session_id: str | UUID) -> None:
        """软删除会话，保留历史外键和审计记录的有效性。"""

        async with self._session_factory() as session:
            row = await session.get(AgentSession, UUID(str(session_id)))
            if row is None:
                raise SessionNotFoundError(str(session_id))
            row.title = DELETED_SESSION_TITLE
            row.state = {
                "status": DELETED_SESSION_STATUS,
                "deleted_at": datetime.now(UTC).isoformat(),
            }
            await session.commit()

        await self._cache_delete(session_id)
        logger.info("session_deleted", session_id=str(session_id))

    async def _cache_get(self, session_id: str | UUID) -> SessionSnapshot | None:
        if self._redis is None:
            return None
        try:
            raw = await self._redis.get(self._key(session_id))
            if not raw:
                return None
            payload = json.loads(raw)
            return SessionSnapshot(
                id=UUID(payload["id"]),
                user_id=UUID(payload["user_id"]),
                title=payload.get("title"),
                state=payload.get("state") or {},
                created_at=_parse_datetime(payload.get("created_at")),
                updated_at=_parse_datetime(payload.get("updated_at")),
            )
        except Exception as exc:
            logger.warning(
                "session_cache_read_failed",
                error_code="SESSION_CACHE_READ_FAILED",
                error=str(exc),
            )
            return None

    async def _cache_delete(self, session_id: str | UUID) -> None:
        if self._redis is None:
            return
        try:
            await self._redis.delete(self._key(session_id))
        except Exception as exc:
            logger.warning(
                "session_cache_delete_failed",
                error_code="SESSION_CACHE_DELETE_FAILED",
                error=str(exc),
            )

    async def _cache_set(self, snapshot: SessionSnapshot) -> None:
        if self._redis is None:
            return
        try:
            await self._redis.set(
                self._key(snapshot.id),
                json.dumps(snapshot.as_cache_payload(), ensure_ascii=False),
                ex=self._cache_ttl_seconds,
            )
        except Exception as exc:
            logger.warning(
                "session_cache_write_failed",
                error_code="SESSION_CACHE_WRITE_FAILED",
                error=str(exc),
            )


def _normalize_role_resident_key(role_key: str) -> str:
    normalized = str(role_key or "").strip().lower() or "buyer"
    return ROLE_RESIDENT_ALIASES.get(normalized, normalized)


def _parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _first_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return None
