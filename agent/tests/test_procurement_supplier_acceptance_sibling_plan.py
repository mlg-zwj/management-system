from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from backend.app.modules.procurement.core.supplier_acceptance_sibling_plan import (
    ACCEPTED_BY_OTHER_SUPPLIER_REASON,
    supplier_acceptance_sibling_closure_plan,
)


def test_supplier_acceptance_sibling_closure_plan_closes_only_queued_and_published() -> None:
    accepted_id = uuid4()
    queued_id = uuid4()
    published_id = uuid4()
    siblings = [
        SimpleNamespace(id=accepted_id, status="published"),
        SimpleNamespace(id=queued_id, status="queued"),
        SimpleNamespace(id=published_id, status="published"),
        SimpleNamespace(id=uuid4(), status="accepted"),
        SimpleNamespace(id=uuid4(), status="rejected"),
        SimpleNamespace(id=uuid4(), status="closed"),
    ]

    patches = supplier_acceptance_sibling_closure_plan(
        accepted_assignment_id=accepted_id,
        siblings=siblings,
    )

    assert [patch.assignment_id for patch in patches] == [
        str(queued_id),
        str(published_id),
    ]
    assert all(patch.status == "closed" for patch in patches)
    assert all(patch.reason == ACCEPTED_BY_OTHER_SUPPLIER_REASON for patch in patches)


def test_supplier_acceptance_sibling_closure_plan_supports_mapping_rows() -> None:
    accepted_id = "accepted"

    patches = supplier_acceptance_sibling_closure_plan(
        accepted_assignment_id=accepted_id,
        siblings=[
            {"id": accepted_id, "status": "published"},
            {"id": "queued", "status": "queued"},
            {"id": "draft", "status": "draft"},
        ],
    )

    assert [(patch.assignment_id, patch.status, patch.reason) for patch in patches] == [
        ("queued", "closed", ACCEPTED_BY_OTHER_SUPPLIER_REASON)
    ]
