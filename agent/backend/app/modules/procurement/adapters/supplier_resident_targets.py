"""供应商常驻会话目标定位。"""

from __future__ import annotations

from typing import Any
from uuid import UUID


async def supplier_resident_sessions(
    *,
    session_state: Any,
    assignment: dict[str, Any],
    actor: dict[str, Any],
) -> list[Any]:
    residents: list[Any] = []
    resident_user_id = actor.get("residentUserId")
    if resident_user_id:
        user = await session_state.ensure_auth_user_identity(UUID(str(resident_user_id)))
        residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
        return residents

    supplier_auth_user_id = assignment.get("supplierAuthUserId")
    if supplier_auth_user_id:
        user = await session_state.ensure_auth_user_identity(UUID(str(supplier_auth_user_id)))
        residents.append(await session_state.ensure_supplier_resident_session(user_id=user.id))
    elif supplier_partner_id := supplier_partner_id_from_assignment(assignment):
        finder = getattr(session_state, "find_supplier_resident_sessions_by_partner_id", None)
        if callable(finder):
            residents.extend(await finder(supplier_partner_id))
    return residents


def supplier_partner_id_from_assignment(assignment: dict[str, Any]) -> int | None:
    payload = assignment.get("payload") if isinstance(assignment.get("payload"), dict) else {}
    supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
    for value in (
        supplier.get("partnerId"),
        supplier.get("externalSupplierId"),
        assignment.get("partnerId"),
        assignment.get("externalSupplierId"),
    ):
        try:
            if value not in (None, ""):
                return int(str(value))
        except (TypeError, ValueError):
            continue
    return None
