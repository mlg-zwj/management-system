"""排产运行时会话上下文读取。"""

from __future__ import annotations

from typing import Any

from backend.app.services.session_state import SessionSnapshot


def scheduling_context(snapshot: SessionSnapshot) -> dict[str, Any]:
    context = snapshot.state.get("scheduling_context")
    return context if isinstance(context, dict) else {}


def scheduling_preplan(snapshot: SessionSnapshot) -> dict[str, Any]:
    preplan = snapshot.state.get("scheduling_preplan")
    return preplan if isinstance(preplan, dict) else {}
