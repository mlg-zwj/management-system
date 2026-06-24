"""ERP authority error helpers for buyer procurement flows."""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.client import ProcurementApiError


class ProcurementStaleRequestError(ValueError):
    def __init__(
        self,
        *,
        request_id: int,
        message: str,
        delete_payload: dict[str, object] | None = None,
    ) -> None:
        self.request_id = request_id
        self.delete_payload = delete_payload or {
            "requestId": request_id,
            "status": "not_found",
            "deleted": True,
        }
        super().__init__(message)


def erp_api_error_message(exc: ProcurementApiError) -> str:
    return f"{exc.method} {exc.path} ({exc.status_code}): {exc.message}"


def stale_request_error_from_erp(
    exc: ProcurementApiError,
    *,
    request_id: int,
    task: dict[str, Any],
) -> ProcurementStaleRequestError | None:
    if not is_terminal_request_error(exc):
        return None
    return ProcurementStaleRequestError(
        request_id=request_id,
        delete_payload={
            "requestId": request_id,
            "requestNo": task.get("requestNo") or task.get("orderNo"),
            "requestKey": task.get("requestKey"),
            "externalRequestId": task.get("externalRequestId"),
            "status": "not_found",
            "deleted": True,
        },
        message=f"ERP 单据已删除、取消、驳回或不存在：{erp_api_error_message(exc)}",
    )


def is_terminal_request_error(exc: ProcurementApiError) -> bool:
    text = f"{exc.status_code} {exc.message}".lower()
    if exc.status_code in {404, 410}:
        return True
    return any(
        keyword in text
        for keyword in (
            "not_found",
            "not found",
            "deleted",
            "cancelled",
            "canceled",
            "rejected",
            "不存在",
            "已删除",
            "已取消",
            "已驳回",
        )
    )
