from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.agent.skills.erp_context import normalize_erp_context
from backend.app.dependencies import ErpUserContext
from backend.app.erp_identity import (
    available_role_resident_payloads,
    primary_role_resident_key,
    user_can_access_role_resident,
)
from backend.app.routers.sessions import _active_role_state_patch, _can_open_role_resident
from backend.app.services import SessionSnapshot


def test_admin_context_does_not_guess_all_role_residents() -> None:
    payloads = available_role_resident_payloads(
        role_keys=["admin"],
        permissions=[],
        scope_type="admin",
        is_admin=True,
        is_supplier=False,
    )

    assert payloads == []


def test_erp_role_keys_choose_purchase_manager_without_guessing_buyer() -> None:
    assert (
        primary_role_resident_key(
            role_keys=["purchase_manager"],
            scope_type="buyer",
            permissions=[],
        )
        == "purchase_manager"
    )


def test_warehouse_permissions_expose_role_resident() -> None:
    assert (
        primary_role_resident_key(
            role_keys=[],
            permissions=["warehouse:partInventory:list"],
            scope_type="buyer",
        )
        == "warehouse_user"
    )

    payloads = available_role_resident_payloads(
        role_keys=[],
        permissions=["warehouse:partInventory:list"],
        scope_type="buyer",
        is_admin=False,
        is_supplier=False,
    )

    assert [item["key"] for item in payloads] == ["warehouse_user"]
    assert payloads[0]["capabilities"]["warehouseQuery"] is True


def test_buyer_scope_falls_back_to_purchase_user_role_resident() -> None:
    assert (
        primary_role_resident_key(
            role_keys=[],
            permissions=[],
            scope_type="buyer",
        )
        == "purchase_user"
    )
    payloads = available_role_resident_payloads(
        role_keys=[],
        permissions=[],
        scope_type="buyer",
        is_admin=False,
        is_supplier=False,
    )
    assert [item["key"] for item in payloads] == ["purchase_user"]


def test_explicit_role_key_wins_over_broad_permissions() -> None:
    assert (
        primary_role_resident_key(
            role_keys=["design_manager"],
            permissions=["design:upload:parse", "design:upload:import"],
            scope_type="buyer",
        )
        == "design_manager"
    )
    assert (
        primary_role_resident_key(
            role_keys=["purchase_user"],
            permissions=["design:upload:parse", "purchase:request:list"],
            scope_type="buyer",
        )
        == "purchase_user"
    )


def test_internal_erp_roles_have_role_residents() -> None:
    expected = [
        "design_user",
        "design_manager",
        "purchase_user",
        "purchase_manager",
        "outsource_manager",
        "warehouse_user",
        "production_planner",
        "supplier",
        "processor",
        "quality_user",
    ]
    all_role_keys = [*expected]

    payloads = available_role_resident_payloads(
        role_keys=all_role_keys,
        permissions=[],
        scope_type="",
        is_admin=False,
        is_supplier=False,
    )

    assert [item["key"] for item in payloads] == expected


def test_outsource_permissions_expose_outsource_manager_role_resident() -> None:
    payloads = available_role_resident_payloads(
        role_keys=[],
        permissions=["entrust:project:list", "system:outsourceOrder:list"],
        scope_type="",
        is_admin=False,
        is_supplier=False,
    )

    assert [item["key"] for item in payloads] == ["outsource_manager"]
    assert payloads[0]["capabilities"]["outsourceManagement"] is True


def test_outsource_alias_role_key_maps_to_outsource_manager() -> None:
    assert (
        primary_role_resident_key(
            role_keys=["outsource_supervisor"],
            scope_type="",
            permissions=[],
        )
        == "outsource_manager"
    )


def test_purchase_manager_can_access_outsource_manager_role_resident() -> None:
    payloads = available_role_resident_payloads(
        role_keys=["purchase_manager"],
        permissions=[],
        scope_type="buyer",
        is_admin=False,
        is_supplier=False,
    )

    assert [item["key"] for item in payloads] == ["purchase_manager", "outsource_manager"]
    assert payloads[0]["isPrimary"] is True
    assert payloads[1]["capabilities"]["outsourceManagement"] is True
    assert user_can_access_role_resident(
        "outsource_manager",
        role_keys=["purchase_manager"],
        permissions=[],
        scope_type="buyer",
    )


def test_purchase_manager_can_open_outsource_manager_session() -> None:
    assert _can_open_role_resident(
        "outsource_manager",
        current_user=None,
        erp_user=ErpUserContext(
            token="erp-token",
            scope_type="buyer",
            user_id="12",
            user_name="pm01",
            nick_name="采购主管",
            role_keys=("purchase_manager",),
            permissions=(),
            partner_id=None,
            partner_name=None,
            dept={},
            site={},
            raw={},
        ),
    )


def test_purchase_manager_outsource_menu_permission_also_grants_access() -> None:
    assert user_can_access_role_resident(
        "outsource_manager",
        role_keys=[],
        permissions=["ai:procurementConversation:outsourceManager"],
        scope_type="buyer",
    )


def test_supplier_partner_identity_has_no_shared_role_resident() -> None:
    context = normalize_erp_context(
        {
            "user": {
                "userId": 8,
                "userName": "supplier01",
                "partnerId": 920207,
                "role": [{"roleKey": "supplier"}],
            },
            "roles": ["supplier_user"],
        }
    )

    payloads = available_role_resident_payloads(
        role_keys=context["roleKeys"],
        permissions=context["permissions"],
        scope_type=context["scopeType"],
        is_admin=False,
        is_supplier=True,
    )

    assert [item["key"] for item in payloads] == ["supplier"]


def test_admin_can_open_supplier_role_resident_from_erp_menu() -> None:
    assert _can_open_role_resident(
        "supplier",
        current_user=None,
        erp_user=ErpUserContext(
            token="erp-token",
            scope_type="admin",
            user_id="1",
            user_name="admin",
            nick_name="管理员",
            role_keys=("admin",),
            permissions=(),
            partner_id=None,
            partner_name=None,
            dept={},
            site={},
            raw={},
        ),
    )


def test_admin_can_open_explicit_role_resident_from_erp_menu() -> None:
    assert _can_open_role_resident(
        "design_approver",
        current_user=None,
        erp_user=ErpUserContext(
            token="erp-token",
            scope_type="admin",
            user_id="1",
            user_name="admin",
            nick_name="管理员",
            role_keys=("admin",),
            permissions=(),
            partner_id=None,
            partner_name=None,
            dept={},
            site={},
            raw={},
        ),
    )


def test_regular_role_cannot_open_other_role_resident() -> None:
    assert not _can_open_role_resident(
        "design_manager",
        current_user=None,
        erp_user=ErpUserContext(
            token="erp-token",
            scope_type="buyer",
            user_id="12",
            user_name="buyer01",
            nick_name="采购员",
            role_keys=("purchase_user",),
            permissions=(),
            partner_id=None,
            partner_name=None,
            dept={},
            site={},
            raw={},
        ),
    )

    assert not _can_open_role_resident(
        "purchase_manager",
        current_user=SimpleNamespace(role="purchase_user"),
        erp_user=None,
    )


def test_admin_can_patch_personal_session_active_role() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="长期对话",
        state={"status": "created", "messages": []},
    )

    patch = _active_role_state_patch(
        snapshot=snapshot,
        requested_role="purchase_manager",
        requested_label=None,
        requested_title=None,
        current_user=SimpleNamespace(role="admin"),
        erp_user=None,
    )

    assert patch["roleContextKey"] == "purchase_manager"
    assert patch["activeRole"]["key"] == "purchase_manager"
    assert patch["activeRole"]["source"] == "user_selected"
    assert patch["roleCapabilities"]["approvalProfile"] == "purchase_manager"
    assert "procurement_action.dispatch_quote" in patch["allowedSkills"]


def test_role_resident_session_cannot_switch_to_other_active_role() -> None:
    snapshot = SessionSnapshot(
        id=uuid4(),
        user_id=uuid4(),
        title="采购人员常驻会话",
        state={"roleResidentKey": "purchase_user", "messages": []},
    )

    with pytest.raises(HTTPException) as exc_info:
        _active_role_state_patch(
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
    erp_user = ErpUserContext(
        token="erp-token",
        scope_type="supplier",
        user_id="8",
        user_name="supplier01",
        nick_name="供应商",
        role_keys=("supplier",),
        permissions=(),
        partner_id="920207",
        partner_name="测试供应商",
        dept={},
        site={},
        raw={},
    )

    supplier_patch = _active_role_state_patch(
        snapshot=snapshot,
        requested_role="supplier",
        requested_label=None,
        requested_title=None,
        current_user=None,
        erp_user=erp_user,
    )
    assert supplier_patch["roleContextKey"] == "supplier"

    with pytest.raises(HTTPException) as exc_info:
        _active_role_state_patch(
            snapshot=snapshot,
            requested_role="purchase_user",
            requested_label=None,
            requested_title=None,
            current_user=None,
            erp_user=erp_user,
        )
    assert exc_info.value.status_code == 403
