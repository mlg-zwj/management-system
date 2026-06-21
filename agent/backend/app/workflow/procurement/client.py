"""采购系统 HTTP 接口的可复用客户端 facade。"""

from __future__ import annotations

from backend.app.workflow.procurement.client_design_production import (
    ProcurementDesignProductionClientMixin,
)
from backend.app.workflow.procurement.client_fulfillment import (
    ProcurementFulfillmentClientMixin,
)
from backend.app.workflow.procurement.client_purchase_flow import (
    ProcurementPurchaseFlowClientMixin,
)
from backend.app.workflow.procurement.client_query_context import (
    ProcurementQueryContextClientMixin,
)
from backend.app.workflow.procurement.client_transport import (
    ProcurementApiError,
    ProcurementHttpTransport,
)


class ProcurementApiClient(
    ProcurementDesignProductionClientMixin,
    ProcurementPurchaseFlowClientMixin,
    ProcurementQueryContextClientMixin,
    ProcurementFulfillmentClientMixin,
    ProcurementHttpTransport,
):
    """Backward-compatible ERP procurement client assembled from endpoint mixins."""


__all__ = ["ProcurementApiClient", "ProcurementApiError"]
