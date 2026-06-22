"""供应商接单后兄弟供应商关闭计划。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

ACCEPTED_BY_OTHER_SUPPLIER_REASON = "accepted_by_other_supplier"
CLOSABLE_ACCEPTANCE_SIBLING_STATUSES = frozenset({"queued", "published"})


@dataclass(frozen=True, slots=True)
class SupplierSiblingClosurePatch:
    assignment_id: str
    status: str
    reason: str


def supplier_acceptance_sibling_closure_plan(
    *,
    accepted_assignment_id: Any,
    siblings: Iterable[Any],
) -> tuple[SupplierSiblingClosurePatch, ...]:
    accepted_id = str(accepted_assignment_id)
    patches: list[SupplierSiblingClosurePatch] = []
    for sibling in siblings:
        sibling_id = _field(sibling, "id")
        if sibling_id is None or str(sibling_id) == accepted_id:
            continue
        if _field(sibling, "status") not in CLOSABLE_ACCEPTANCE_SIBLING_STATUSES:
            continue
        patches.append(
            SupplierSiblingClosurePatch(
                assignment_id=str(sibling_id),
                status="closed",
                reason=ACCEPTED_BY_OTHER_SUPPLIER_REASON,
            )
        )
    return tuple(patches)


def _field(row: Any, name: str) -> Any:
    if isinstance(row, Mapping):
        return row.get(name)
    return getattr(row, name, None)
