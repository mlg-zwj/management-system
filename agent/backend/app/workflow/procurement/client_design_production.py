"""采购 workflow client 的设计导入和生产工单端点。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.workflow.procurement.client_transport import (
    _clean,
    _display_filename,
    _idempotency_headers,
)


class ProcurementDesignProductionClientMixin:
    def parse_design_file(
        self,
        file_path: str | Path,
        sheet_type: str,
        *,
        design_order_type: str = "new_model",
        design_order_sub_type: str | None = None,
    ) -> dict[str, Any]:
        path = Path(file_path)
        with path.open("rb") as file:
            files = {"file": (_display_filename(path.name), file)}
            return self._request(
                "POST",
                "/design/upload/parse",
                data={
                    "sheetType": sheet_type,
                    "designOrderType": design_order_type,
                    "designOrderSubType": design_order_sub_type or "",
                },
                files=files,
            )

    def upload_mold_repair_drawing(
        self,
        file_path: str | Path,
        original_filename: str | None = None,
    ) -> dict[str, Any]:
        path = Path(file_path)
        upload_filename = _display_filename(original_filename or path.name)
        with path.open("rb") as file:
            files = {"file": (upload_filename, file)}
            return self._request("POST", "/design/upload/mold-repair", files=files)

    def import_mold_zip(
        self,
        file_path: str | Path,
        original_filename: str | None = None,
    ) -> dict[str, Any]:
        path = Path(file_path)
        upload_filename = _display_filename(original_filename or path.name)
        with path.open("rb") as file:
            files = {"file": (upload_filename, file, "application/zip")}
            return self._request("POST", "/system/mold/import-zip", files=files)

    def get_mold_import_task(self, task_id: str) -> dict[str, Any]:
        return self._request("GET", f"/system/mold/import-task/{task_id}")

    def list_work_order_candidates(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/production/workOrder/candidates", params=_clean(params))

    def generate_work_orders(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/production/workOrder/generate", json=payload)

    def ai_check(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/design/upload/ai-check", json=payload)

    def confirm_import(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/design/upload/confirm-import", json=payload)

    def get_design_order(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/design/order/{request_id}")

    def list_design_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/design/order/list", params=_clean(params))

    def approve_design_order(
        self,
        request_id: int,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = _idempotency_headers(idempotency_key)
        return self._request("POST", f"/design/order/{request_id}/approve", headers=headers)

    def reject_design_order(
        self,
        request_id: int,
        payload: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = _idempotency_headers(idempotency_key)
        return self._request("POST", f"/design/order/{request_id}/reject", json=payload or {}, headers=headers)

    def save_design_order_item_scrap_decision(
        self,
        detail_id: int,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return self._request("POST", f"/design/order/item/{detail_id}/scrap-decision", json=payload)

    def save_design_order_draft_item_scrap_decision(
        self,
        draft_id: int,
        seq: int,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        return self._request("POST", f"/design/order/draft/{draft_id}/item/{seq}/scrap-decision", json=payload)

    def release_design_order_item_scrap_decision(self, detail_id: int) -> dict[str, Any]:
        return self._request("POST", f"/design/order/item/{detail_id}/scrap-release")

    def release_design_order_draft_item_scrap_decision(self, draft_id: int, seq: int) -> dict[str, Any]:
        return self._request("POST", f"/design/order/draft/{draft_id}/item/{seq}/scrap-release")
