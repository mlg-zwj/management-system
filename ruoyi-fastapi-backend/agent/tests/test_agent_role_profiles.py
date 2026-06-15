from __future__ import annotations

from backend.app.agent.role_profiles import (
    build_agent_system_prompt,
    role_profile_for_key,
    role_profile_payload,
    role_state_payload,
)
from backend.app.agent.skills.registry import (
    available_skill_tools,
    build_skill_router_system_prompt,
)

WAREHOUSE_QUERY_TOOL_NAME = "warehouse_query"
PART_STATUS_QUERY_TOOL_NAME = "part_status_query"
ACCOUNT_PERMISSION_QUERY_TOOL_NAME = "account_permission_query"


def _tool_by_name(tools: list[dict], name: str) -> dict:
    for tool in tools:
        if tool.get("function", {}).get("name") == name:
            return tool
    raise AssertionError(f"tool {name} not found")


def test_role_profile_payload_exposes_capabilities_and_template_metadata() -> None:
    payload = role_profile_payload("purchase_user")

    assert payload is not None
    assert payload["key"] == "purchase_user"
    assert payload["capabilities"]["buyerTasks"] is True
    assert "procurement_action.dispatch_quote" in payload["allowedSkills"]
    assert payload["templateVersion"] == "role-profile-v1"


def test_purchase_manager_profile_syncs_buyer_capabilities_with_extra_approval() -> None:
    buyer_payload = role_profile_payload("purchase_user")
    manager_payload = role_profile_payload("purchase_manager")

    assert buyer_payload is not None
    assert manager_payload is not None
    assert manager_payload["capabilities"]["buyerTasks"] is True
    assert manager_payload["capabilities"]["approvalProfile"] == "purchase_manager"
    assert set(buyer_payload["allowedSkills"]).issubset(set(manager_payload["allowedSkills"]))
    assert set(buyer_payload["proactiveTopics"]).issubset(set(manager_payload["proactiveTopics"]))
    assert manager_payload["workbenchLayout"] == "buyer_manager_board"


def test_aliases_resolve_to_canonical_role_profile() -> None:
    assert role_profile_for_key("buyer").key == "purchase_user"  # type: ignore[union-attr]
    assert role_profile_for_key("design_approver").key == "design_manager"  # type: ignore[union-attr]
    assert role_profile_for_key("outsource_supervisor").key == "outsource_manager"  # type: ignore[union-attr]
    assert role_state_payload("buyer")["activeRole"]["key"] == "purchase_user"


def test_available_skill_tools_filters_procurement_action_enum_by_role() -> None:
    supplier_tools = available_skill_tools("supplier")
    supplier_action = _tool_by_name(supplier_tools, "procurement_action")
    supplier_enum = supplier_action["function"]["parameters"]["properties"]["skillName"]["enum"]

    assert "supplier_reply" in supplier_enum
    assert "dispatch_quote" not in supplier_enum
    assert all(
        tool["function"]["name"] in {"procurement_query", "procurement_action"}
        for tool in supplier_tools
    )


def test_warehouse_role_only_gets_warehouse_query_tools() -> None:
    tools = available_skill_tools("warehouse_user")
    tool_names = {tool["function"]["name"] for tool in tools}

    assert tool_names == {WAREHOUSE_QUERY_TOOL_NAME, PART_STATUS_QUERY_TOOL_NAME, "procurement_action"}
    action_enum = _tool_by_name(tools, "procurement_action")["function"]["parameters"][
        "properties"
    ]["skillName"]["enum"]
    assert action_enum == ["followup_status"]


def test_supervisors_get_pulled_query_skills() -> None:
    for role_key in ("design_manager", "purchase_manager"):
        payload = role_profile_payload(role_key)
        assert payload is not None
        assert payload["capabilities"]["warehouseQuery"] is True
        assert payload["capabilities"]["partStatusQuery"] is True
        assert payload["capabilities"]["accountPermissionQuery"] is True
        assert WAREHOUSE_QUERY_TOOL_NAME in payload["allowedSkills"]
        assert PART_STATUS_QUERY_TOOL_NAME in payload["allowedSkills"]
        assert ACCOUNT_PERMISSION_QUERY_TOOL_NAME in payload["allowedSkills"]

        tool_names = {tool["function"]["name"] for tool in available_skill_tools(role_key)}
        assert WAREHOUSE_QUERY_TOOL_NAME in tool_names
        assert PART_STATUS_QUERY_TOOL_NAME in tool_names
        assert ACCOUNT_PERMISSION_QUERY_TOOL_NAME in tool_names


def test_outsource_manager_only_gets_outsource_query_and_followup_action() -> None:
    payload = role_profile_payload("outsource_manager")
    assert payload is not None
    assert payload["capabilities"]["outsourceManagement"] is True

    tools = available_skill_tools("outsource_manager")
    tool_names = {tool["function"]["name"] for tool in tools}
    assert tool_names == {"outsource_query", "procurement_action"}

    action_enum = _tool_by_name(tools, "procurement_action")["function"]["parameters"][
        "properties"
    ]["skillName"]["enum"]
    assert action_enum == ["followup_status"]


def test_role_prompt_includes_active_role_and_allowed_skills() -> None:
    prompt = build_agent_system_prompt(
        base_prompt="基础提示。",
        state={"roleContextKey": "purchase_manager"},
    )

    assert "当前 activeRole：purchase_manager" in prompt
    assert "approvalProfile=purchase_manager" in prompt
    assert "buyerTasks" in prompt
    assert "warehouseQuery" in prompt
    assert "partStatusQuery" in prompt
    assert "procurement_action.dispatch_quote" in prompt
    assert "一次回复只扮演这一个角色" in prompt
    assert "不要把内部 skills、数据域或可查询表描述成用户可见的“库”" in prompt


def test_skill_router_prompt_includes_role_scope() -> None:
    prompt = build_skill_router_system_prompt("supplier")

    assert "当前 activeRole：supplier" in prompt
    assert "supplier_reply" in prompt
    assert "dispatch_quote" not in prompt.split("当前 activeRole：supplier", 1)[-1]
