from __future__ import annotations

from types import SimpleNamespace

from backend.app.modules.outsource.adapters import query_intent


def _is_repeat(content: str) -> bool:
    return content.strip() in {"继续", "再查一下", "还有吗"}


def _classify(content: str) -> str:
    return "query" if "委外" in content or "加工商" in content else "chat"


def test_fallback_has_outsource_query_intent_requires_action_and_object() -> None:
    assert query_intent.fallback_has_outsource_query_intent("查看委外项目进度") is True
    assert query_intent.fallback_has_outsource_query_intent("查看采购订单") is False
    assert query_intent.fallback_has_outsource_query_intent("委外项目") is False


def test_extract_outsource_query_removes_role_and_stopwords() -> None:
    assert query_intent.extract_outsource_query("委外主管，查一下 E26-0001 的委外项目进度") == "E26-0001 的"


def test_outsource_query_context_patch_records_primary_project_and_order() -> None:
    patch = query_intent.outsource_query_context_patch(
        "查看 E26-0001 委外进度",
        {
            "intent": "followup_progress",
            "query": "E26-0001",
            "projects": [{"projectNo": "E26-0001"}],
            "orders": [{"orderNo": "WWB20260619001"}],
        },
        updated_at="2026-06-19T10:00:00+00:00",
    )

    assert patch == {
        "outsource_query_context": {
            "question": "查看 E26-0001 委外进度",
            "intent": "followup_progress",
            "query": "E26-0001",
            "updatedAt": "2026-06-19T10:00:00+00:00",
            "orderNo": "WWB20260619001",
            "projectNo": "E26-0001",
        }
    }


def test_resolve_outsource_repeat_question_prefers_saved_context() -> None:
    question = query_intent.resolve_outsource_repeat_question(
        {"outsource_query_context": {"question": "查看 E26-0001 委外项目"}},
        [{"role": "user", "content": "查看委外项目"}],
        "继续",
        is_repeat_request=_is_repeat,
        classify_query=_classify,
    )

    assert question == "查看 E26-0001 委外项目"


def test_last_user_outsource_query_ignores_repeat_and_non_query_messages() -> None:
    question = query_intent.last_user_outsource_query(
        [
            {"role": "user", "content": "你好"},
            {"role": "user", "content": "查看委外项目"},
            {"role": "user", "content": "继续"},
        ],
        is_repeat_request=_is_repeat,
        classify_query=_classify,
    )

    assert question == "查看委外项目"


def test_snapshot_repeat_helpers_read_state_and_history() -> None:
    snapshot = SimpleNamespace(
        state={"outsource_query_context": {"question": "查看 E26-0001 委外项目"}},
        messages=[
            {"role": "user", "content": "查看委外项目"},
            {"role": "user", "content": "继续"},
        ],
    )

    assert (
        query_intent.should_rerun_outsource_query_for_snapshot(
            snapshot,
            "继续",
            history_reader=lambda item: item.messages,
            is_repeat_request=_is_repeat,
            classify_query=_classify,
        )
        is True
    )
    assert (
        query_intent.resolve_outsource_repeat_question_for_snapshot(
            snapshot,
            "继续",
            history_reader=lambda item: item.messages,
            is_repeat_request=_is_repeat,
            classify_query=_classify,
        )
        == "查看 E26-0001 委外项目"
    )
    assert (
        query_intent.last_user_outsource_query_for_snapshot(
            snapshot,
            history_reader=lambda item: item.messages,
            is_repeat_request=_is_repeat,
            classify_query=_classify,
        )
        == "查看委外项目"
    )
