"""采购决策与下单阶段 workflow 节点。"""

from __future__ import annotations

from typing import Any

from backend.app.workflow.procurement.nodes.common import client_from_state
from backend.app.workflow.procurement.payloads import (
    _accepted_supplier_response,
    _as_list,
    _expected_datetime,
    _find_price,
    _find_supplier_id,
    _first_value,
    _resume_state,
    _rows,
    _without_none,
    build_supplier_prompt_payload,
)
from backend.app.workflow.procurement.state import (
    ProcurementSupplierConfirmationRequired,
    ProcurementWorkflowState,
)


def load_decisions(state: ProcurementWorkflowState) -> dict[str, Any]:
    split_groups = _as_list(state.get("split_result", {}).get("groups"))
    if split_groups:
        return {"decision_groups": split_groups}

    listed = client_from_state(state).list_decisions()
    rows = _rows(listed)
    request_id = state.get("request_id")
    if request_id is not None:
        rows = [row for row in rows if row.get("requestId") == request_id]
    return {"decision_groups": rows}


def confirm_decisions_and_create_orders(state: ProcurementWorkflowState) -> dict[str, Any]:
    results = [*_as_list(state.get("decision_results"))]
    processed_group_ids = {
        int(result.get("groupId"))
        for result in results
        if result.get("groupId") is not None
    }
    for group in _as_list(state.get("decision_groups")):
        group_id = _first_value(group, "groupId", "id")
        if group_id is None:
            continue
        group_id_int = int(group_id)
        if group_id_int in processed_group_ids:
            continue

        detail = client_from_state(state).get_decision(
            group_id_int,
            supplier_id=state.get("supplier_id"),
        )
        supplier_response = _accepted_supplier_response(state, group_id_int)
        if supplier_response is None:
            resume_state = _resume_state(
                state,
                keys=[
                    "request_id",
                    "request_no",
                    "split_result",
                    "decision_groups",
                    "supplier_responses",
                ],
            )
            resume_state["decision_results"] = results
            raise ProcurementSupplierConfirmationRequired(
                build_supplier_prompt_payload(
                    state,
                    group,
                    detail,
                    load_decision_detail=lambda decision_group_id, supplier_id: (
                        client_from_state(state).get_decision(
                            decision_group_id,
                            supplier_id=supplier_id,
                        )
                    ),
                ),
                resume_state,
            )

        supplier_id = (
            supplier_response.get("supplierId")
            or state.get("supplier_id")
            or _find_supplier_id(detail)
        )
        preview_detail = (
            client_from_state(state).get_decision(group_id_int, supplier_id=int(supplier_id))
            if supplier_id is not None
            else detail
        )
        price = (
            supplier_response.get("finalConfirmedPrice")
            or state.get("final_confirmed_price")
            or _find_price(preview_detail)
            or _find_price(detail)
        )
        if price is None:
            raise ValueError(f"decision group {group_id} does not contain a confirmable price")

        payload = {
            "supplierId": supplier_id,
            "deliveryDate": supplier_response.get("deliveryDate")
            or state.get("delivery_date")
            or _expected_datetime(state),
            "pricingMode": state.get("pricing_mode", "manual"),
            "suggestedPrice": state.get("suggested_price") or price,
            "finalConfirmedPrice": price,
            "pricingRemark": supplier_response.get("remark")
            or state.get("pricing_remark", "AI auto pricing confirmation"),
        }
        confirm_result = client_from_state(state).confirm_decision(
            group_id_int,
            _without_none(payload),
        )
        order_result = client_from_state(state).create_order(group_id_int)
        results.append(
            {
                "groupId": group_id_int,
                "detail": preview_detail,
                "confirmResult": confirm_result,
                "orderResult": order_result,
            }
        )
        processed_group_ids.add(group_id_int)
    return {"decision_results": results}
