"""采购领域 FastAPI 依赖工厂。

全局 `backend.app.dependencies` 只保留通用依赖和兼容导出；新增采购、
设计相关 workflow 时优先改这里，避免多人复写全局依赖文件。
"""

from __future__ import annotations

from functools import lru_cache

from backend.app.auth_db.session import auth_session_factory
from backend.app.db.session import async_session_factory
from backend.app.events import event_bus
from backend.app.modules.procurement.handlers.buyer_order_workflow import BuyerOrderWorkflow
from backend.app.modules.procurement.handlers.buyer_task_workflow import BuyerProcurementTaskWorkflow
from backend.app.modules.procurement.handlers.external_order_workflow import ExternalOrderWorkflow
from backend.app.modules.procurement.handlers.order_repository import close_orders_by_business_keys
from backend.app.modules.procurement.handlers.maintenance_workflow import ProcurementMaintenanceWorkflow
from backend.app.modules.procurement.handlers.supplier_order_query import SupplierOrderQuery
from backend.app.modules.procurement.handlers.supplier_order_workflow import SupplierOrderWorkflow
from backend.app.modules.procurement.handlers.supplier_registry_workflow import SupplierRegistryWorkflow
from backend.app.modules.procurement.handlers.supplier_timeout_workflow import SupplierTimeoutWorkflow
from backend.app.modules.procurement.tracing.service import ProcurementTraceService
from backend.app.platform.tasks.service import AgentTaskService
from backend.app.platform.workflows.service import WorkflowService
from backend.app.services.event_store import EventStore
from backend.app.services.procurement_orders import ProcurementOrderService
from backend.app.services.procurement_supplier_inquiries import (
    ProcurementSupplierInquiryService,
)
from backend.app.services.session_state import SessionStateService


@lru_cache
def _get_agent_task_service() -> AgentTaskService:
    return AgentTaskService(async_session_factory)


@lru_cache
def _get_workflow_service() -> WorkflowService:
    return WorkflowService(async_session_factory, agent_tasks=_get_agent_task_service())


@lru_cache
def _get_session_state_service() -> SessionStateService:
    return SessionStateService(async_session_factory)


@lru_cache
def _get_event_store() -> EventStore:
    return EventStore(async_session_factory, live_bus=event_bus)


@lru_cache
def get_procurement_supplier_inquiry_service() -> ProcurementSupplierInquiryService:
    return ProcurementSupplierInquiryService(async_session_factory)


@lru_cache
def get_procurement_trace_service() -> ProcurementTraceService:
    return ProcurementTraceService(async_session_factory)


@lru_cache
def get_procurement_order_service() -> ProcurementOrderService:
    return ProcurementOrderService(
        async_session_factory,
        agent_tasks=_get_agent_task_service(),
    )


@lru_cache
def get_buyer_order_workflow() -> BuyerOrderWorkflow:
    return BuyerOrderWorkflow(
        async_session_factory,
        agent_tasks=_get_agent_task_service(),
    )


@lru_cache
def get_external_order_workflow() -> ExternalOrderWorkflow:
    return ExternalOrderWorkflow(
        async_session_factory,
        agent_tasks=_get_agent_task_service(),
    )


@lru_cache
def get_procurement_maintenance_workflow() -> ProcurementMaintenanceWorkflow:
    return ProcurementMaintenanceWorkflow(
        async_session_factory,
        submit_purchase_order_quotes=get_buyer_order_workflow().submit_quotes_to_erp,
    )


@lru_cache
def get_supplier_order_workflow() -> SupplierOrderWorkflow:
    return SupplierOrderWorkflow(
        async_session_factory,
        agent_tasks=_get_agent_task_service(),
        workflows=_get_workflow_service(),
    )


@lru_cache
def get_supplier_order_query() -> SupplierOrderQuery:
    return SupplierOrderQuery(async_session_factory)


@lru_cache
def get_supplier_registry_workflow() -> SupplierRegistryWorkflow:
    return SupplierRegistryWorkflow(async_session_factory)


@lru_cache
def get_supplier_timeout_workflow() -> SupplierTimeoutWorkflow:
    return SupplierTimeoutWorkflow()


@lru_cache
def get_buyer_procurement_task_workflow() -> BuyerProcurementTaskWorkflow:
    return BuyerProcurementTaskWorkflow(
        async_session_factory,
        auth_session_factory,
        session_state=_get_session_state_service(),
        event_store=_get_event_store(),
        create_procurement_order=(
            get_external_order_workflow().create_external_procurement_order
        ),
        agent_tasks=_get_agent_task_service(),
        close_purchase_orders_by_keys=lambda keys, **kwargs: close_orders_by_business_keys(
            async_session_factory,
            keys,
            **kwargs,
        ),
    )


def get_buyer_procurement_task_service() -> BuyerProcurementTaskWorkflow:
    return get_buyer_procurement_task_workflow()
