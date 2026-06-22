"""外部采购单投影的共享类型和默认依赖。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplier,
)
from backend.app.modules.procurement.adapters import (
    external_order_assignment_payloads,
    external_order_supplier_payloads,
)
from backend.app.modules.procurement.adapters.followup_payloads import (
    delivery_text_from_mapping as default_delivery_text_from_mapping,
)
from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    order_supplier_payload as default_order_supplier_payload,
)
from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    purchase_order_payload as default_purchase_order_payload,
)
from backend.app.modules.procurement.core import close_assignment as close_supplier_assignment
from backend.app.modules.procurement.core import (
    external_payload_has_price as default_external_payload_has_price,
)
from backend.app.modules.procurement.handlers import order_repository, supplier_registry

AssignmentsForOrder = Callable[
    [AsyncSession, Any],
    Awaitable[list[ProcurementOrderSupplier]],
]
GetOrderByRequestKey = Callable[
    [AsyncSession, str],
    Awaitable[ProcurementPurchaseOrder | None],
]
EnsureSupplierFromExternal = Callable[..., Awaitable[ProcurementSupplier]]
ExternalCandidateSuppliersPayload = Callable[..., list[dict[str, Any]]]
ExternalAssignmentPayload = Callable[..., dict[str, Any]]
PurchaseStageSelectedSuppliers = Callable[
    [dict[str, Any], list[dict[str, Any]]],
    list[dict[str, Any]],
]
PurchaseOrderPayload = Callable[[ProcurementPurchaseOrder | None], dict[str, Any] | None]
OrderSupplierPayload = Callable[
    [ProcurementOrderSupplier, ProcurementPurchaseOrder],
    dict[str, Any],
]
DeliveryTextFromMapping = Callable[[dict[str, Any]], str | None]
CloseAssignment = Callable[..., None]
ExternalPayloadHasPrice = Callable[[dict[str, Any]], bool]


@dataclass(slots=True)
class ExternalProcurementOrderResult:
    result: dict[str, Any]
    supplier_task_payloads: list[dict[str, Any]]


@dataclass(slots=True)
class AwardExternalProcurementOrderResult:
    result: dict[str, Any] | None
    supplier_task_payloads: list[dict[str, Any]]


@dataclass(slots=True)
class ExternalOrderProjectionDependencies:
    get_order_by_request_key: GetOrderByRequestKey
    assignments_for_order: AssignmentsForOrder
    ensure_supplier_from_external: EnsureSupplierFromExternal
    external_candidate_suppliers_payload: ExternalCandidateSuppliersPayload
    external_assignment_payload: ExternalAssignmentPayload
    purchase_stage_selected_suppliers: PurchaseStageSelectedSuppliers
    purchase_order_payload: PurchaseOrderPayload
    order_supplier_payload: OrderSupplierPayload
    delivery_text_from_mapping: DeliveryTextFromMapping
    external_payload_has_price: ExternalPayloadHasPrice
    close_assignment: CloseAssignment


def default_external_order_projection_dependencies(
    *,
    get_order_by_request_key: GetOrderByRequestKey = order_repository.get_order_by_request_key,
    assignments_for_order: AssignmentsForOrder = order_repository.assignments_for_order,
    ensure_supplier_from_external: EnsureSupplierFromExternal = supplier_registry.ensure_supplier_from_external,
) -> ExternalOrderProjectionDependencies:
    return ExternalOrderProjectionDependencies(
        get_order_by_request_key=get_order_by_request_key,
        assignments_for_order=assignments_for_order,
        ensure_supplier_from_external=ensure_supplier_from_external,
        external_candidate_suppliers_payload=external_order_supplier_payloads.external_candidate_suppliers_payload,
        external_assignment_payload=external_order_assignment_payloads.external_assignment_payload,
        purchase_stage_selected_suppliers=external_order_supplier_payloads.purchase_stage_selected_suppliers,
        purchase_order_payload=default_purchase_order_payload,
        order_supplier_payload=default_order_supplier_payload,
        delivery_text_from_mapping=default_delivery_text_from_mapping,
        external_payload_has_price=default_external_payload_has_price,
        close_assignment=close_supplier_assignment,
    )
