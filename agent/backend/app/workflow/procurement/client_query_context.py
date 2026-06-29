"""采购 workflow client 的查询、账号权限和 Agent 动作端点。"""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.client_transport import _clean


class ProcurementQueryContextClientMixin:
    def query_procurement(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/procurement/query", json=payload)

    def query_outsource(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/outsource/query", json=payload)

    def run_outsource_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/outsource/action", json=payload)

    def query_warehouse_inventory(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/warehouse/query", json=payload)

    def query_part_status(
        self,
        *,
        mold_no: str,
        part_no: str,
        project_no: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            "/part-status/query",
            params=_clean(
                {
                    "moldNo": mold_no,
                    "partNo": part_no,
                    "projectNo": project_no,
                }
            ),
        )

    def list_procurement_suppliers(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/api/ai/procurement/suppliers", params=_clean(params))

    def procurement_execution_summary(self) -> dict[str, Any]:
        return self._request("GET", "/api/ai/procurement/execution/summary")

    def list_procurement_execution_items(self, **params: Any) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/ai/procurement/execution/items",
            params=_clean(params),
        )

    def get_procurement_execution_item(self, item_key: str) -> dict[str, Any]:
        return self._request("GET", f"/api/ai/procurement/execution/items/{item_key}")

    def list_procurement_supplier_execution_orders(self, **params: Any) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/ai/procurement/supplier/orders",
            params=_clean(params),
        )

    def get_procurement_supplier_execution_order(self, item_key: str) -> dict[str, Any]:
        return self._request("GET", f"/api/ai/procurement/supplier/orders/{item_key}")

    def current_user_context(self) -> dict[str, Any]:
        """Read ERP current-user identity and permission context."""

        return self._request("GET", "/getInfo")

    def get_user_auth_roles(self, user_id: int) -> dict[str, Any]:
        return self._request("GET", f"/system/user/authRole/{user_id}")

    def update_user_auth_roles(
        self,
        user_id: int,
        role_ids: str | list[int] | tuple[int, ...],
    ) -> dict[str, Any]:
        role_ids_text = (
            role_ids
            if isinstance(role_ids, str)
            else ",".join(str(item) for item in role_ids)
        )
        return self._request(
            "PUT",
            "/system/user/authRole",
            params={"userId": user_id, "roleIds": role_ids_text},
        )

    def get_system_role(self, role_id: int) -> dict[str, Any]:
        return self._request("GET", f"/system/role/{role_id}")

    def get_role_menu_treeselect(self, role_id: int) -> dict[str, Any]:
        return self._request("GET", f"/system/menu/roleMenuTreeselect/{role_id}")

    def update_system_role(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", "/system/role", json=payload)

    def call_agent_procurement_endpoint(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Call an ERP system-to-system procurement Agent endpoint."""

        headers = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
            headers["x-idempotency-key"] = idempotency_key
        return self._request("POST", path, json=payload, headers=headers)
