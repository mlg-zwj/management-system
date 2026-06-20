from __future__ import annotations

from backend.app.modules.procurement.adapters.query_result_messages import (
    procurement_failure_message,
)
from backend.app.workflow.procurement.client_transport import ProcurementApiError


def test_procurement_failure_message_keeps_business_error_when_path_contains_404() -> None:
    exc = ProcurementApiError(
        "POST",
        "/design/order/404/approve",
        200,
        "当前用户没有可处理的设计审批任务",
    )

    assert procurement_failure_message(exc) == (
        "已识别为采购流程，但执行失败：当前用户没有可处理的设计审批任务"
    )
