"""Agent routing shared value objects."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class SkillRoutingDecision:
    """LLM tool routing result for one user turn."""

    skill_name: str | None = None
    query: str | None = None
    payload: dict[str, Any] | None = None
    source: str = "none"
    error: str | None = None
