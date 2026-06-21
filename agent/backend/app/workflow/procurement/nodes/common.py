"""采购 workflow 节点共享依赖。"""

from __future__ import annotations

from backend.app.workflow.procurement.client import ProcurementApiClient
from backend.app.workflow.procurement.payloads import _required
from backend.app.workflow.procurement.state import ProcurementWorkflowState


def client_from_state(state: ProcurementWorkflowState) -> ProcurementApiClient:
    return ProcurementApiClient(_required(state, "base_url"), token=_required(state, "token"))
