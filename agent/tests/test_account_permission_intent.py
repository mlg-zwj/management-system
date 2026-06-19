from __future__ import annotations

from backend.app.modules.account.adapters import permission_intent


def _decision(**kwargs: object) -> dict[str, object]:
    return kwargs


def test_account_permission_fallback_route_matches_permission_question() -> None:
    route = permission_intent.fallback_route("为什么不能看仓库权限")

    assert route == {
        "skillName": "account_permission_query",
        "query": "为什么不能看仓库权限",
        "payload": {"intent": "diagnose", "question": "为什么不能看仓库权限"},
    }


def test_account_permission_fallback_route_ignores_unrelated_question() -> None:
    assert permission_intent.fallback_route("查询采购订单") == {}


def test_account_permission_fallback_skill_route_builds_decision() -> None:
    decision = permission_intent.fallback_skill_route(
        "为什么不能看仓库权限",
        reason="test",
        decision_factory=_decision,
    )

    assert decision == {
        "skill_name": "account_permission_query",
        "query": "为什么不能看仓库权限",
        "payload": {"intent": "diagnose", "question": "为什么不能看仓库权限"},
        "source": "fallback",
        "error": "test",
    }
