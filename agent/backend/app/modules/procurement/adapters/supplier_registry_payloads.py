"""供应商主数据 payload。"""

from __future__ import annotations

from typing import Any

from backend.app.db.models import ProcurementSupplier


def supplier_payload(row: ProcurementSupplier) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "externalSupplierId": row.external_supplier_id,
        "supplierCode": row.supplier_code,
        "supplierName": row.supplier_name,
        "category": row.category,
        "region": row.region,
        "contactName": row.contact_name,
        "contactPhone": row.contact_phone,
        "supplierRank": row.supplier_rank,
        "paymentTerms": row.payment_terms,
        "authUserId": str(row.auth_user_id) if row.auth_user_id else None,
        "isActive": row.is_active,
        "status": row.status,
        "remark": row.remark,
        "metadata": row.metadata_,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "updatedAt": row.updated_at.isoformat() if row.updated_at else None,
    }
