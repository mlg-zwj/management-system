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

WAREHOUSE_QUERY_TOOL_NAMES = {"warehouse_query"}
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
    assert payload["capabilities"]["warehouseQuery"] is True
    assert WAREHOUSE_QUERY_TOOL_NAMES <= set(payload["allowedSkills"])
    assert PART_STATUS_QUERY_TOOL_NAME in payload["allowedSkills"]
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


def test_legacy_aliases_do_not_resolve_to_canonical_role_profile() -> None:
    assert role_profile_for_key("buyer") is None
    assert role_profile_for_key("outsource_supervisor") is None
    assert role_state_payload("purchase_user")["activeRole"]["key"] == "purchase_user"


def test_available_skill_tools_filters_procurement_action_enum_by_role() -> None:
    supplier_tools = available_skill_tools("supplier")
    supplier_action = _tool_by_name(supplier_tools, "procurement_action")
    supplier_enum = supplier_action["function"]["parameters"]["properties"]["skillName"]["enum"]

    assert "supplier_reply" in supplier_enum
    assert "dispatch_quote" not in supplier_enum
    assert all(
        tool["function"]["name"] in {"procurement_query", "procurement_action", ACCOUNT_PERMISSION_QUERY_TOOL_NAME}
        for tool in supplier_tools
    )


def test_warehouse_role_only_gets_warehouse_query_tools() -> None:
    tools = available_skill_tools("warehouse_user")
    tool_names = {tool["function"]["name"] for tool in tools}

    assert tool_names == WAREHOUSE_QUERY_TOOL_NAMES | {PART_STATUS_QUERY_TOOL_NAME, ACCOUNT_PERMISSION_QUERY_TOOL_NAME, "procurement_action"}
    action_enum = _tool_by_name(tools, "procurement_action")["function"]["parameters"][
        "properties"
    ]["skillName"]["enum"]
    assert action_enum == ["followup_status"]


def test_warehouse_read_only_query_roles_expose_all_warehouse_skills() -> None:
    for role_key in ("warehouse_user", "design_manager", "purchase_user", "purchase_manager"):
        payload = role_profile_payload(role_key)
        assert payload is not None
        assert payload["capabilities"]["warehouseQuery"] is True
        assert payload["capabilities"]["partStatusQuery"] is True
        assert WAREHOUSE_QUERY_TOOL_NAMES <= set(payload["allowedSkills"])
        assert PART_STATUS_QUERY_TOOL_NAME in set(payload["allowedSkills"])

        tools = available_skill_tools(role_key)
        tool_names = {tool["function"]["name"] for tool in tools}
        assert WAREHOUSE_QUERY_TOOL_NAMES <= tool_names
        assert PART_STATUS_QUERY_TOOL_NAME in tool_names
        assert ACCOUNT_PERMISSION_QUERY_TOOL_NAME in tool_names
        for tool_name in WAREHOUSE_QUERY_TOOL_NAMES:
            description = _tool_by_name(tools, tool_name)["function"]["description"]
            assert "只读" in description
def test_production_planner_gets_scheduling_query_and_action_tools() -> None:
    payload = role_profile_payload("production_planner")
    assert payload is not None
    assert payload["capabilities"]["schedulingQuery"] is True
    assert payload["capabilities"]["schedulingAction"] is True
    assert "scheduling_action.formal_schedule_part" in payload["allowedSkills"]
    assert "scheduling_action.formal_schedule_batch" in payload["allowedSkills"]
    assert "scheduling_action.outsource_operation" in payload["allowedSkills"]

    tools = available_skill_tools("production_planner")
    tool_names = {tool["function"]["name"] for tool in tools}
    assert tool_names == {"scheduling_query", "scheduling_action", PART_STATUS_QUERY_TOOL_NAME, ACCOUNT_PERMISSION_QUERY_TOOL_NAME}
    assert all("procurement" not in tool["function"]["name"] for tool in tools)
    scheduling_action = _tool_by_name(tools, "scheduling_action")
    action_enum = scheduling_action["function"]["parameters"]["properties"]["action"]["enum"]
    assert {
        "formal_schedule_part",
        "formal_schedule_batch",
        "outsource_operation",
    }.issubset(set(action_enum))

    prompt = build_skill_router_system_prompt("production_planner")
    assert "scheduling_query" in prompt
    assert PART_STATUS_QUERY_TOOL_NAME in prompt
    assert ACCOUNT_PERMISSION_QUERY_TOOL_NAME in prompt
    assert "scheduling_action" in prompt
    assert "procurement_query" not in prompt
    assert "采购订单号" not in prompt


def test_part_status_query_internal_roles_expose_skill() -> None:
    for role_key in (
        "design_manager",
        "purchase_user",
        "purchase_manager",
        "warehouse_user",
        "production_planner",
        "quality_user",
    ):
        payload = role_profile_payload(role_key)
        assert payload is not None
        assert payload["capabilities"]["partStatusQuery"] is True
        assert PART_STATUS_QUERY_TOOL_NAME in payload["allowedSkills"]

        tools = available_skill_tools(role_key)
        tool_names = {tool["function"]["name"] for tool in tools}
        assert PART_STATUS_QUERY_TOOL_NAME in tool_names
        assert ACCOUNT_PERMISSION_QUERY_TOOL_NAME in tool_names


def test_external_roles_do_not_expose_part_status_query() -> None:
    for role_key in ("supplier", "processor", "design_user", "material_user", "outsource_manager"):
        payload = role_profile_payload(role_key)
        assert payload is not None
        assert WAREHOUSE_QUERY_TOOL_NAMES.isdisjoint(set(payload["allowedSkills"]))
        assert PART_STATUS_QUERY_TOOL_NAME not in payload["allowedSkills"]

        tools = available_skill_tools(role_key)
        tool_names = {tool["function"]["name"] for tool in tools}
        assert WAREHOUSE_QUERY_TOOL_NAMES.isdisjoint(tool_names)
        assert PART_STATUS_QUERY_TOOL_NAME not in tool_names


def test_material_user_profile_is_limited_to_material_maintenance() -> None:
    payload = role_profile_payload("material_user")
    assert payload is not None
    assert payload["key"] == "material_user"
    assert payload["capabilities"]["workbenchLayout"] == "material_maintenance"
    assert payload["capabilities"]["accountPermissionQuery"] is True
    assert payload["capabilities"]["buyerTasks"] is False
    assert payload["capabilities"]["warehouseQuery"] is False
    assert "procurement_query" in payload["allowedSkills"]
    assert "account_permission_query" in payload["allowedSkills"]

    tool_names = {tool["function"]["name"] for tool in available_skill_tools("material_user")}
    assert tool_names == {"procurement_query", ACCOUNT_PERMISSION_QUERY_TOOL_NAME}


def test_non_production_roles_do_not_get_scheduling_action_tool() -> None:
    for role_key in [
        "design_user",
        "material_user",
        "purchase_user",
        "purchase_manager",
        "outsource_manager",
        "warehouse_user",
        "supplier",
        "processor",
        "quality_user",
    ]:
        tools = available_skill_tools(role_key)
        tool_names = {tool["function"]["name"] for tool in tools}
        assert "scheduling_action" not in tool_names


def test_outsource_manager_only_gets_outsource_query_and_followup_action() -> None:
    payload = role_profile_payload("outsource_manager")
    assert payload is not None
    assert payload["capabilities"]["outsourceManagement"] is True

    tools = available_skill_tools("outsource_manager")
    tool_names = {tool["function"]["name"] for tool in tools}
    assert tool_names == {
        "outsource_query",
        "outsource_action",
        "outsource_followup",
        "outsource_exception",
        ACCOUNT_PERMISSION_QUERY_TOOL_NAME,
    }

    action_enum = _tool_by_name(tools, "outsource_action")["function"]["parameters"][
        "properties"
    ]["skillName"]["enum"]
    assert action_enum == [
        "submit_decision",
        "batch_inquiry",
        "award_order",
        "material_ship",
        "product_receipt",
    ]


def test_role_prompt_includes_active_role_and_allowed_skills() -> None:
    prompt = build_agent_system_prompt(
        base_prompt="基础提示。",
        state={"roleContextKey": "purchase_manager"},
    )

    assert "当前 activeRole：purchase_manager" in prompt
    assert (
        "前端能力：approvalProfile=purchase_manager, buyerTasks, warehouseQuery, "
        "partStatusQuery, accountPermissionQuery, proactiveConversation"
    ) in prompt
    assert "procurement_action.dispatch_quote" in prompt
    assert "一次回复只扮演这一个角色" in prompt


def test_skill_router_prompt_includes_role_scope() -> None:
    prompt = build_skill_router_system_prompt("supplier")

    assert "当前 activeRole：supplier" in prompt
    assert "supplier_reply" in prompt
    assert "dispatch_quote" not in prompt.split("当前 activeRole：supplier", 1)[-1]
