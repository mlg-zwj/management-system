"""ERP 外部采购单 assignment 状态计划。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class ExternalAssignmentStatePlan:
    status: str
    published_at: datetime | None
    deadline_at: datetime | None
    closed_at: datetime | None
    closed_reason: str | None


def create_assignment_state_plan(
    *,
    stage: str,
    priority_index: int,
    quote_expires_at: datetime | None,
    now: datetime,
) -> ExternalAssignmentStatePlan:
    status = "published" if stage == "quote" or priority_index == 1 else "closed"
    return ExternalAssignmentStatePlan(
        status=status,
        published_at=now if status == "published" else None,
        deadline_at=quote_expires_at if stage == "quote" else None,
        closed_at=now if status == "closed" else None,
        closed_reason="not_awarded_by_erp" if status == "closed" else None,
    )


def award_assignment_state_plan(
    *,
    priority_index: int,
    now: datetime,
) -> ExternalAssignmentStatePlan:
    status = "published" if priority_index == 1 else "closed"
    return ExternalAssignmentStatePlan(
        status=status,
        published_at=now if status == "published" else None,
        deadline_at=None,
        closed_at=None if status == "published" else now,
        closed_reason=None if status == "published" else "not_awarded_by_erp",
    )
