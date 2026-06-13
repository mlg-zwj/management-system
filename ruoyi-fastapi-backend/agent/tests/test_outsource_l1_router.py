from __future__ import annotations

from backend.app.agent.skills.outsource_l1_router import (
    classify_outsource_l1,
    route_outsource_manager_message,
)


def test_classify_outsource_l1_followup() -> None:
    assert classify_outsource_l1("E26-0001 进度怎么样") == "followup"


def test_classify_outsource_l1_action() -> None:
    assert classify_outsource_l1("对 E26-0001 做项目决策") == "action"


def test_route_outsource_manager_message_maps_followup() -> None:
    route = route_outsource_manager_message(
        "WWB20260301 催一下加工方",
        extract_query=lambda: "WWB20260301",
        extract_project_no=lambda: None,
    )

    assert route.category == "followup"
    assert route.skill_name == "outsource_followup"
    assert route.query == "WWB20260301"


def test_route_outsource_manager_message_maps_decision_action() -> None:
    route = route_outsource_manager_message(
        "对 E26-0001 做项目决策",
        extract_query=lambda: "E26-0001",
        extract_project_no=lambda: "E26-0001",
    )

    assert route.category == "action"
    assert route.skill_name == "outsource_action.submit_decision"
    assert route.payload == {"projectNo": "E26-0001"}
