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

    assert tool_names == {"warehouse_mold_query", "warehouse_part_query", "procurement_action"}
    action_enum = _tool_by_name(tools, "procurement_action")["function"]["parameters"][
        "properties"
    ]["skillName"]["enum"]
    assert action_enum == ["followup_status"]


def test_production_planner_only_gets_scheduling_query_tools() -> None:
    payload = role_profile_payload("production_planner")
    assert payload is not None
    assert payload["capabilities"]["schedulingQuery"] is True

    tools = available_skill_tools("production_planner")
    tool_names = {tool["function"]["name"] for tool in tools}
    assert tool_names == {"scheduling_query"}
    assert all("procurement" not in tool["function"]["name"] for tool in tools)

    prompt = build_skill_router_system_prompt("production_planner")
    assert "scheduling_query" in prompt
    assert "procurement_query" not in prompt
    assert "采购订单号" not in prompt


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
    assert "procurement_action.dispatch_quote" in prompt
    assert "一次回复只扮演这一个角色" in prompt


def test_skill_router_prompt_includes_role_scope() -> None:
    prompt = build_skill_router_system_prompt("supplier")

    assert "当前 activeRole：supplier" in prompt
    assert "supplier_reply" in prompt
    assert "dispatch_quote" not in prompt.split("当前 activeRole：supplier", 1)[-1]
