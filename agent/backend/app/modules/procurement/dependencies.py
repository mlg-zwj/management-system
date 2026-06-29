"""Procurement FastAPI dependency factories.

Only non-projection procurement services remain here. Purchase/supplier order
execution is read from ERP through api_context instead of Agent tables.
"""

from __future__ import annotations

from functools import lru_cache

from backend.app.db.session import async_session_factory
from backend.app.modules.procurement.tracing.service import ProcurementTraceService
from backend.app.services.procurement_supplier_inquiries import (
    ProcurementSupplierInquiryService,
)


@lru_cache
def get_procurement_supplier_inquiry_service() -> ProcurementSupplierInquiryService:
    return ProcurementSupplierInquiryService(async_session_factory)


@lru_cache
def get_procurement_trace_service() -> ProcurementTraceService:
    return ProcurementTraceService(async_session_factory)
