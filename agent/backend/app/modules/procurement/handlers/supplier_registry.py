"""供应商主数据与身份匹配。"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ProcurementOrderSupplier, ProcurementSupplier
from backend.app.modules.procurement.adapters.spreadsheet_imports import parse_supplier_rows
from backend.app.modules.procurement.adapters.supplier_inputs import supplier_fields


async def list_suppliers(
    session_factory: Callable[[], AsyncSession],
) -> list[ProcurementSupplier]:
    async with session_factory() as session:
        result = await session.execute(
            select(ProcurementSupplier).order_by(
                ProcurementSupplier.supplier_rank.is_(None),
                ProcurementSupplier.supplier_rank,
                ProcurementSupplier.supplier_code,
            )
        )
        return list(result.scalars().all())


async def create_supplier(
    session_factory: Callable[[], AsyncSession],
    payload: dict[str, Any],
) -> ProcurementSupplier:
    supplier = ProcurementSupplier(**supplier_fields(payload))
    async with session_factory() as session:
        session.add(supplier)
        await session.commit()
        await session.refresh(supplier)
        return supplier


async def update_supplier(
    session_factory: Callable[[], AsyncSession],
    supplier_id: str | UUID,
    payload: dict[str, Any],
) -> ProcurementSupplier | None:
    fields = supplier_fields(payload, partial=True)
    async with session_factory() as session:
        supplier = await session.get(ProcurementSupplier, UUID(str(supplier_id)))
        if supplier is None:
            return None
        for key, value in fields.items():
            setattr(supplier, key, value)
        if "auth_user_id" in fields:
            await sync_supplier_assignment_auth(session, supplier)
        await session.commit()
        await session.refresh(supplier)
        return supplier


async def import_suppliers_from_file(
    session_factory: Callable[[], AsyncSession],
    file_path: str | Path,
) -> dict[str, Any]:
    rows = parse_supplier_rows(Path(file_path))
    created = 0
    updated = 0
    async with session_factory() as session:
        for row in rows:
            code = str(row.get("supplier_code") or "").strip()
            if not code:
                continue
            result = await session.execute(
                select(ProcurementSupplier).where(ProcurementSupplier.supplier_code == code)
            )
            supplier = result.scalar_one_or_none()
            if supplier is None:
                session.add(ProcurementSupplier(**row))
                created += 1
                continue
            for key, value in row.items():
                if key == "auth_user_id" and value is None:
                    continue
                setattr(supplier, key, value)
            updated += 1
        await session.commit()
    return {"created": created, "updated": updated, "total": created + updated}


async def ensure_supplier_from_external(
    session: AsyncSession,
    payload: dict[str, Any],
    *,
    fallback_index: int,
) -> ProcurementSupplier:
    code = _str_or_none(
        payload.get("supplierCode") or payload.get("code") or payload.get("supplier_code")
    )
    external_supplier_id = _int_or_none(
        payload.get("externalSupplierId")
        or payload.get("supplierId")
        or payload.get("partnerId")
        or payload.get("partner_id")
        or payload.get("id")
    )
    auth_user_id = _uuid_or_none(payload.get("authUserId") or payload.get("supplierAuthUserId"))
    supplier: ProcurementSupplier | None = None
    if code:
        result = await session.execute(
            select(ProcurementSupplier).where(ProcurementSupplier.supplier_code == code)
        )
        supplier = result.scalar_one_or_none()
    if supplier is None and external_supplier_id is not None:
        result = await session.execute(
            select(ProcurementSupplier).where(
                ProcurementSupplier.external_supplier_id == external_supplier_id
            )
        )
        supplier = result.scalar_one_or_none()
    if supplier is None and auth_user_id is not None:
        result = await session.execute(
            select(ProcurementSupplier).where(ProcurementSupplier.auth_user_id == auth_user_id)
        )
        supplier = result.scalar_one_or_none()

    supplier_name = str(
        payload.get("supplierName")
        or payload.get("name")
        or payload.get("supplier_name")
        or code
        or f"ERP供应商{fallback_index}"
    ).strip()
    if supplier is None:
        supplier = ProcurementSupplier(
            external_supplier_id=external_supplier_id,
            supplier_code=code or f"ERP-{external_supplier_id or fallback_index}",
            supplier_name=supplier_name,
            category=_str_or_none(payload.get("category")),
            region=_str_or_none(payload.get("region")),
            contact_name=_str_or_none(payload.get("contactName")),
            contact_phone=_str_or_none(payload.get("contactPhone")),
            supplier_rank=_positive_int(
                payload.get("priorityIndex") or payload.get("rank"),
                fallback_index,
            ),
            auth_user_id=auth_user_id,
            metadata_={"source": "erp_push", "raw": payload},
        )
        session.add(supplier)
        await session.flush()
        return supplier

    supplier.external_supplier_id = external_supplier_id or supplier.external_supplier_id
    supplier.supplier_name = supplier_name or supplier.supplier_name
    supplier.category = _str_or_none(payload.get("category")) or supplier.category
    supplier.region = _str_or_none(payload.get("region")) or supplier.region
    supplier.contact_name = _str_or_none(payload.get("contactName")) or supplier.contact_name
    supplier.contact_phone = _str_or_none(payload.get("contactPhone")) or supplier.contact_phone
    supplier.supplier_rank = (
        _int_or_none(payload.get("priorityIndex") or payload.get("rank")) or supplier.supplier_rank
    )
    previous_auth_user_id = supplier.auth_user_id
    supplier.auth_user_id = auth_user_id or supplier.auth_user_id
    supplier.metadata_ = {**_dict(supplier.metadata_), "lastErpPayload": payload}
    if supplier.auth_user_id and supplier.auth_user_id != previous_auth_user_id:
        await sync_supplier_assignment_auth(session, supplier)
    await session.flush()
    return supplier


async def sync_supplier_assignment_auth(
    session: AsyncSession,
    supplier: ProcurementSupplier,
) -> None:
    if supplier.auth_user_id is None:
        return
    result = await session.execute(
        select(ProcurementOrderSupplier).where(ProcurementOrderSupplier.supplier_id == supplier.id)
    )
    for assignment in result.scalars().all():
        assignment.supplier_auth_user_id = supplier.auth_user_id
        assignment.payload = {
            **_dict(assignment.payload),
            "supplierAuthUserId": str(supplier.auth_user_id),
        }
    await session.flush()


def supplier_identity_conditions(
    *,
    supplier_external_id: int | None = None,
    supplier_code: str | None = None,
) -> list[Any]:
    conditions: list[Any] = []
    if supplier_external_id is not None:
        conditions.append(ProcurementSupplier.external_supplier_id == supplier_external_id)
    if supplier_code:
        conditions.append(ProcurementOrderSupplier.supplier_code == supplier_code)
    return conditions


async def assignment_matches_supplier_identity(
    session: AsyncSession,
    assignment: ProcurementOrderSupplier,
    *,
    auth_user_id: str | UUID | None = None,
    supplier_external_id: int | None = None,
    supplier_code: str | None = None,
) -> bool:
    if auth_user_id is not None and assignment.supplier_auth_user_id == UUID(str(auth_user_id)):
        return True
    if supplier_code and assignment.supplier_code == supplier_code:
        return True
    if supplier_external_id is None:
        return False
    supplier = await session.get(ProcurementSupplier, assignment.supplier_id)
    return supplier is not None and supplier.external_supplier_id == supplier_external_id


def _dict(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        return dict(parsed) if isinstance(parsed, dict) else {}
    return dict(value) if isinstance(value, dict) else {}


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def _uuid_or_none(value: Any) -> UUID | None:
    if value in (None, ""):
        return None
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None


def _positive_int(value: Any, default: int) -> int:
    parsed = _int_or_none(value)
    if parsed is None or parsed <= 0:
        return default
    return parsed
