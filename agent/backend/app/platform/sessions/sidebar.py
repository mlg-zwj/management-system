"""侧边栏会话摘要与角色可见性规则。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from backend.app.erp_identity import role_resident_profile

SidebarConversationKindResolver = Callable[[Mapping[str, Any]], str | None]
SidebarSessionVisibilityExtension = Callable[[Mapping[str, Any], str], bool]

_sidebar_conversation_kind_resolvers: set[SidebarConversationKindResolver] = set()
_sidebar_session_visibility_extensions: set[SidebarSessionVisibilityExtension] = set()


def sidebar_conversation_kind(state: Mapping[str, Any]) -> str:
    session_kind = str(state.get("sessionKind") or "")
    if session_kind.endswith("_resident"):
        return "todo"
    for resolver in list_sidebar_conversation_kind_resolvers():
        try:
            kind = resolver(state)
        except Exception:  # noqa: BLE001 - 单个业务 resolver 失败不应阻断侧边栏。
            continue
        if kind:
            return kind
    return "chat"


def sidebar_role_key(state: Mapping[str, Any]) -> str | None:
    role_key = _first_non_empty_str(state, "roleResidentKey", "roleContextKey")
    return role_key.strip().lower() if role_key else None


def sidebar_summary_payload(snapshot: Any) -> dict[str, Any]:
    state = dict(snapshot.state or {})
    updated_at = snapshot.updated_at or snapshot.created_at
    return {
        "sessionId": str(snapshot.id),
        "title": snapshot.title or "会话",
        "roleResidentKey": sidebar_role_key(state),
        "conversationKind": sidebar_conversation_kind(state),
        "hasUnread": bool(state.get("hasUnread") or state.get("unread")),
        "updatedAt": updated_at.isoformat() if updated_at else None,
    }


def register_sidebar_session_visibility_extension(extension: SidebarSessionVisibilityExtension) -> Callable[[], bool]:
    _sidebar_session_visibility_extensions.add(extension)

    def unregister() -> bool:
        if extension not in _sidebar_session_visibility_extensions:
            return False
        _sidebar_session_visibility_extensions.remove(extension)
        return True

    return unregister


def register_sidebar_conversation_kind_resolver(resolver: SidebarConversationKindResolver) -> Callable[[], bool]:
    _sidebar_conversation_kind_resolvers.add(resolver)

    def unregister() -> bool:
        if resolver not in _sidebar_conversation_kind_resolvers:
            return False
        _sidebar_conversation_kind_resolvers.remove(resolver)
        return True

    return unregister


def list_sidebar_conversation_kind_resolvers() -> tuple[SidebarConversationKindResolver, ...]:
    return tuple(_sidebar_conversation_kind_resolvers)


def list_sidebar_session_visibility_extensions() -> tuple[SidebarSessionVisibilityExtension, ...]:
    return tuple(_sidebar_session_visibility_extensions)


def sidebar_session_visible_for_role(snapshot: Any, role_key: str) -> bool:
    state = dict(snapshot.state or {})
    return sidebar_state_visible_for_role(state, role_key)


def sidebar_state_visible_for_role(state: Mapping[str, Any], role_key: str, extensions: tuple[SidebarSessionVisibilityExtension, ...] | None = None) -> bool:
    session_kind = str(state.get("sessionKind") or "")
    session_role = sidebar_role_key(state)
    normalized_role = _normalize_role_key(role_key)
    normalized_session_role = _normalize_role_key(session_role or "")
    if normalized_role == "supplier":
        if session_role == "supplier" or session_kind == "supplier_resident":
            return True
    elif normalized_session_role == normalized_role or session_kind == f"{normalized_role}_resident":
        return True
    active_extensions = extensions if extensions is not None else list_sidebar_session_visibility_extensions()
    for extension in active_extensions:
        try:
            if extension(state, normalized_role):
                return True
        except Exception:  # noqa: BLE001 - 单个业务扩展失败不应阻断侧边栏。
            continue
    return False


def _first_non_empty_str(source: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _normalize_role_key(role_key: str) -> str:
    normalized = str(role_key or "").strip().lower()
    profile = role_resident_profile(normalized)
    return profile.key if profile is not None else normalized
