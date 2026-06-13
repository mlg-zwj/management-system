"""路由、服务和前端共享的 Pydantic 事件契约。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

EventLayer = Literal[
    "frontend",
    "api",
    "agent",
    "llm",
    "infra",
]


class StandardEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    seq: int = 0
    layer: EventLayer
    trace_id: str | None = None
    session_id: str
    error_code: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
