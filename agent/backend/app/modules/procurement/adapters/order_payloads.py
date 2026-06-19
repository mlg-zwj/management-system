"""采购订单 payload 兼容 facade。

新代码应直接依赖 purchase_order_payloads.py、supplier_registry_payloads.py、
supplier_exception_payloads.py 或 order_snapshot_payloads.py。
"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.order_payload_utils import json_object_payload
from backend.app.modules.procurement.adapters.order_snapshot_payloads import (
    delivery_metric_material_key,
    erp_order_snapshot_request,
    erp_page_rows,
    first_erp_data_object,
    first_erp_order,
    merge_delivery_metrics_into_details,
    merge_erp_purchase_order_snapshot,
    supplier_partner_ids_from_order_payload,
)
from backend.app.modules.procurement.adapters.purchase_order_payloads import (
    order_supplier_payload,
    purchase_order_payload,
)
from backend.app.modules.procurement.adapters.supplier_exception_payloads import (
    order_exception_payload,
    supplier_exception_callback_payload,
    supplier_exception_flat_fields,
    supplier_exception_payload,
)
from backend.app.modules.procurement.adapters.supplier_registry_payloads import (
    supplier_payload,
)

__all__ = [
    "delivery_metric_material_key",
    "erp_order_snapshot_request",
    "erp_page_rows",
    "first_erp_data_object",
    "first_erp_order",
    "json_object_payload",
    "merge_delivery_metrics_into_details",
    "merge_erp_purchase_order_snapshot",
    "order_exception_payload",
    "order_supplier_payload",
    "purchase_order_payload",
    "supplier_exception_callback_payload",
    "supplier_exception_flat_fields",
    "supplier_exception_payload",
    "supplier_partner_ids_from_order_payload",
    "supplier_payload",
]
