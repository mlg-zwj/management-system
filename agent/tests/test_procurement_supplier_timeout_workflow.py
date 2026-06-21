from __future__ import annotations

import pytest

from backend.app.modules.procurement.handlers.supplier_timeout_workflow import (
    SupplierTimeoutWorkflow,
    mark_priced_order_timeouts,
)


@pytest.mark.anyio
async def test_supplier_timeout_workflow_keeps_erp_authority() -> None:
    workflow = SupplierTimeoutWorkflow()

    assert await workflow.mark_priced_order_timeouts() == []
    assert await workflow.mark_priced_order_timeouts(timeout_minutes=10) == []
    assert await mark_priced_order_timeouts(timeout_minutes=5) == []
