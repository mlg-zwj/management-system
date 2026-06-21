from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.dependencies import ErpUserContext
from backend.app.platform.sessions.role_access import (
    active_role_state_patch,
    can_open_role_resident,
    is_buyer_actor,
)
from backend.app.services.session_state import SessionSnapshot


def _erp_user(
    *,
    scope_type: str,
    role_keys: tuple[str, ...],
    is_supplier: bool = False,
) -> ErpUserContext:
    return ErpUserContext(
        token="erp-token",
        scope_type=scope_type,
        user_id="12",
        user_name="user01",
        nick_name=None,
        role_keys=role_keys,
        permissions=(),
        partner_id="920207" if is_supplier else None,
        partner_name="测试供应商" if is_supplier else None,
        dept={},
        site={},
        raw={},
    )


def test_can_open_role_resident_uses_erp_role_context() -> None:
    assert can_open_role_resident(
        "outsource_manager",
        current_user=None,
        erp_user=_erp_user(scope_type="buyer", role_keys=("outsource_manager",)),
    )
    assert not can_open_role_resident(
        "outsource_manager",
        current_user=None,
        erp_user=_erp_user(scope_type="buyer", role_keys=("purchase_manager",)),
    )
    assert not can_open_role_resident(
        "design_manager",
        current_user=None,
        erp_user=_erp_user(scope_type="buyer", role_keys=("purchase_user",)),
    )


def test_active_role_patch_rejects_switching_role_resident_session() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={"roleResidentKey": "purchase_user", "messages": []},
    )

    with pytest.raises(HTTPException) as exc_info:
        active_role_state_patch(
            snapshot=snapshot,
            requested_role="purchase_manager",
            requested_label=None,
            requested_title=None,
            current_user=SimpleNamespace(role="admin"),
            erp_user=None,
        )

    assert exc_info.value.status_code == 409


def test_supplier_can_only_select_supplier_active_role() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="供应商订单会话",
        state={"status": "created", "messages": []},
    )
    erp_user = _erp_user(scope_type="supplier", role_keys=("supplier",), is_supplier=True)

    patch = active_role_state_patch(
        snapshot=snapshot,
        requested_role="supplier",
        requested_label=None,
        requested_title=None,
        current_user=None,
        erp_user=erp_user,
    )

    assert patch["roleContextKey"] == "supplier"
    with pytest.raises(HTTPException) as exc_info:
        active_role_state_patch(
            snapshot=snapshot,
            requested_role="purchase_user",
            requested_label=None,
            requested_title=None,
            current_user=None,
            erp_user=erp_user,
        )
    assert exc_info.value.status_code == 403


def test_buyer_actor_accepts_purchase_scope_without_supplier_identity() -> None:
    assert is_buyer_actor(
        current_user=None,
        erp_user=_erp_user(scope_type="purchase", role_keys=()),
    )
