from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import delete, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.procure_price_do import (
    ProcureHardwarePrice,
    ProcurePriceApproval,
    ProcureSteelLongFeeRule,
    ProcureSteelPrice,
    ProcureSteelPriceSupplier,
)
from module_admin.entity.do.purchase_request_supplier_candidate_do import PurchaseRequestSupplierMatchRule
from module_admin.entity.vo.procure_price_vo import (
    ProcureHardwarePriceModel,
    ProcureHardwarePriceListRowModel,
    ProcurePriceApprovalModel,
    ProcurePriceApprovalQueryModel,
    ProcurePriceQueryModel,
    ProcurePriceCompareRowModel,
    ProcurePriceExceptionRowModel,
    ProcureSteelLongFeeRuleModel,
    ProcureSteelPriceModel,
    ProcureSteelPriceSupplierModel,
    ProcureSplitRuleModel,
    ProcureSplitRuleQueryModel,
    ProcureSupplierModel,
    ProcureSupplierQueryModel,
)
from utils.page_util import PageUtil


class ProcurePriceDao:
    @classmethod
    async def _paginate(cls, db: AsyncSession, query, query_object: ProcureSupplierQueryModel | ProcureSplitRuleQueryModel | ProcurePriceQueryModel | ProcurePriceApprovalQueryModel, is_page: bool = False):
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def list_suppliers(cls, db: AsyncSession, query_object: ProcureSupplierQueryModel, is_page: bool = False) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Partner)
            .where(
                Partner.partner_type == query_object.partner_type
                if getattr(query_object, 'partner_type', None) not in (None, 0)
                else True,
                or_(
                    Partner.partner_code.like(f'%{query_object.keyword}%'),
                    Partner.partner_name.like(f'%{query_object.keyword}%'),
                    Partner.region_name.like(f'%{query_object.keyword}%'),
                    Partner.contact_name.like(f'%{query_object.keyword}%'),
                    Partner.contact_phone.like(f'%{query_object.keyword}%'),
                )
                if getattr(query_object, 'keyword', None)
                else True,
                Partner.partner_code.like(f'%{query_object.partner_code}%') if query_object.partner_code else True,
                Partner.partner_name.like(f'%{query_object.partner_name}%') if query_object.partner_name else True,
                Partner.status == query_object.status if query_object.status else True,
                Partner.category_name.like(f'%{query_object.category_name}%') if query_object.category_name else True,
                Partner.region_name.like(f'%{query_object.region_name}%') if query_object.region_name else True,
                Partner.is_deleted == 0,
            )
            .order_by(Partner.category_name.asc().nullslast(), Partner.priority.desc().nullslast(), Partner.partner_code.asc())
        )
        return await cls._paginate(db, query, query_object, is_page)

    @classmethod
    async def get_supplier_by_id(cls, db: AsyncSession, supplier_id: int) -> Partner | None:
        return (await db.execute(select(Partner).where(Partner.id == supplier_id, Partner.is_deleted == 0))).scalars().first()

    @classmethod
    async def get_supplier_by_code(cls, db: AsyncSession, supplier_code: str) -> Partner | None:
        return (
            await db.execute(
                select(Partner).where(Partner.partner_code == supplier_code, Partner.partner_type == 2, Partner.is_deleted == 0)
            )
        ).scalars().first()

    @classmethod
    async def add_supplier(cls, db: AsyncSession, model: ProcureSupplierModel) -> Partner:
        db_obj = Partner(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_supplier(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(update(Partner).where(Partner.id == data.get('id')).values(**data))

    @classmethod
    async def delete_supplier(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(Partner).where(Partner.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def toggle_supplier_status(cls, db: AsyncSession, supplier_id: int, status: str) -> None:
        await db.execute(update(Partner).where(Partner.id == supplier_id).values(status=status))

    @classmethod
    async def list_split_rules(cls, db: AsyncSession, query_object: ProcureSplitRuleQueryModel, is_page: bool = False):
        query = (
            select(PurchaseRequestSupplierMatchRule)
            .where(
                PurchaseRequestSupplierMatchRule.keyword_text.like(f'%{query_object.keyword_text}%')
                if query_object.keyword_text
                else True,
                PurchaseRequestSupplierMatchRule.category_name.like(f'%{query_object.category_name}%')
                if query_object.category_name
                else True,
                PurchaseRequestSupplierMatchRule.status == query_object.status if query_object.status else True,
            )
            .order_by(PurchaseRequestSupplierMatchRule.priority.asc(), PurchaseRequestSupplierMatchRule.id.desc())
        )
        return await cls._paginate(db, query, query_object, is_page)

    @classmethod
    async def get_split_rule_by_id(cls, db: AsyncSession, rule_id: int) -> PurchaseRequestSupplierMatchRule | None:
        return (
            await db.execute(
                select(PurchaseRequestSupplierMatchRule).where(
                    PurchaseRequestSupplierMatchRule.id == rule_id,
                )
            )
        ).scalars().first()

    @classmethod
    async def add_split_rule(cls, db: AsyncSession, model: ProcureSplitRuleModel) -> PurchaseRequestSupplierMatchRule:
        db_obj = PurchaseRequestSupplierMatchRule(**model.model_dump(exclude={'id'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_split_rule(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(update(PurchaseRequestSupplierMatchRule).where(PurchaseRequestSupplierMatchRule.id == data.get('id')).values(**data))

    @classmethod
    async def delete_split_rule(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(delete(PurchaseRequestSupplierMatchRule).where(PurchaseRequestSupplierMatchRule.id.in_(ids)))

    @classmethod
    async def toggle_split_rule_status(cls, db: AsyncSession, rule_id: int, status: str) -> None:
        await db.execute(update(PurchaseRequestSupplierMatchRule).where(PurchaseRequestSupplierMatchRule.id == rule_id).values(status=status))

    @classmethod
    async def find_active_steel_price_by_material_and_price(
        cls,
        db: AsyncSession,
        *,
        material_mark: str,
        unit_price,
        exclude_id: int | None = None,
    ) -> list[ProcureSteelPrice]:
        query = select(ProcureSteelPrice).where(
            ProcureSteelPrice.is_deleted == 0,
            ProcureSteelPrice.material_mark == material_mark,
            ProcureSteelPrice.unit_price == unit_price,
        )
        if exclude_id is not None:
            query = query.where(ProcureSteelPrice.id != int(exclude_id))
        rows = await db.execute(query.order_by(ProcureSteelPrice.updated_at.desc().nullslast(), ProcureSteelPrice.id.desc()))
        return list(rows.scalars().all())

    @classmethod
    async def _load_steel_price_supplier_rows(cls, db: AsyncSession, price_ids: list[int]) -> list[ProcureSteelPriceSupplier]:
        normalized_ids = [int(item) for item in price_ids if item is not None]
        if not normalized_ids:
            return []
        rows = await db.execute(
            select(ProcureSteelPriceSupplier)
            .where(
                ProcureSteelPriceSupplier.is_deleted == 0,
                ProcureSteelPriceSupplier.steel_price_id.in_(normalized_ids),
            )
            .order_by(
                ProcureSteelPriceSupplier.steel_price_id.asc(),
                ProcureSteelPriceSupplier.is_primary.desc(),
                ProcureSteelPriceSupplier.id.asc(),
            )
        )
        return list(rows.scalars().all())

    @classmethod
    def _steel_price_supplier_payload(cls, supplier_row: ProcureSteelPriceSupplier) -> dict[str, Any]:
        return ProcureSteelPriceSupplierModel.model_validate(supplier_row).model_dump(by_alias=True)

    @classmethod
    async def _attach_steel_price_suppliers_to_rows(
        cls, db: AsyncSession, rows: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if not rows:
            return rows
        price_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        supplier_rows = await cls._load_steel_price_supplier_rows(db, price_ids)
        supplier_map: dict[int, list[dict[str, Any]]] = {}
        for supplier_row in supplier_rows:
            payload = cls._steel_price_supplier_payload(supplier_row)
            price_id = int(payload.get('steelPriceId') or payload.get('steel_price_id') or 0)
            supplier_map.setdefault(price_id, []).append(payload)

        for row in rows:
            price_id = int(row.get('id') or 0)
            supplier_list = supplier_map.get(price_id, [])
            row['supplierList'] = supplier_list
            row['supplierIds'] = [item.get('supplierId') for item in supplier_list if item.get('supplierId') is not None]
            if supplier_list:
                primary = next((item for item in supplier_list if int(item.get('isPrimary') or 0) == 1), supplier_list[0])
                row['supplierId'] = primary.get('supplierId')
                row['supplierCode'] = primary.get('supplierCode')
                row['supplierName'] = primary.get('supplierName')
        return rows

    @classmethod
    async def _attach_steel_price_suppliers_to_row(
        cls, db: AsyncSession, row: ProcureSteelPrice | None
    ) -> ProcureSteelPrice | None:
        if row is None:
            return None
        supplier_rows = await cls._load_steel_price_supplier_rows(db, [int(row.id)])
        supplier_list = [cls._steel_price_supplier_payload(item) for item in supplier_rows]
        setattr(row, 'supplier_ids', [item.get('supplierId') for item in supplier_list if item.get('supplierId') is not None])
        setattr(row, 'supplier_list', supplier_list)
        if supplier_list:
            primary = next((item for item in supplier_list if int(item.get('isPrimary') or 0) == 1), supplier_list[0])
            row.supplier_id = primary.get('supplierId')
            row.supplier_code = primary.get('supplierCode')
            row.supplier_name = primary.get('supplierName')
        return row

    @classmethod
    async def replace_steel_price_suppliers(
        cls,
        db: AsyncSession,
        *,
        price_id: int,
        supplier_ids: list[int],
        primary_supplier_id: int | None = None,
        user_id: int | None = None,
    ) -> None:
        normalized_ids: list[int] = []
        seen_ids: set[int] = set()
        for item in supplier_ids:
            if item is None:
                continue
            supplier_id = int(item)
            if supplier_id in seen_ids:
                continue
            seen_ids.add(supplier_id)
            normalized_ids.append(supplier_id)

        await db.execute(
            update(ProcureSteelPriceSupplier)
            .where(
                ProcureSteelPriceSupplier.steel_price_id == int(price_id),
                ProcureSteelPriceSupplier.is_deleted == 0,
            )
            .values(is_deleted=1, updated_by=user_id, updated_at=func.now())
        )

        for index, supplier_id in enumerate(normalized_ids):
            supplier = await cls.get_supplier_by_id(db, supplier_id)
            if not supplier:
                raise ServiceException(message='supplier not found')
            db.add(
                ProcureSteelPriceSupplier(
                    steel_price_id=int(price_id),
                    supplier_id=int(supplier_id),
                    supplier_code=supplier.partner_code,
                    supplier_name=supplier.partner_name,
                    is_primary=1
                    if (
                        primary_supplier_id is not None
                        and int(primary_supplier_id) == int(supplier_id)
                    )
                    or (primary_supplier_id is None and index == 0)
                    else 0,
                    created_by=user_id,
                    updated_by=user_id,
                )
            )
        await db.flush()

    @classmethod
    async def list_steel_prices(cls, db: AsyncSession, query_object: ProcurePriceQueryModel, is_page: bool = False):
        query = (
            select(ProcureSteelPrice)
            .where(
                ProcureSteelPrice.material_mark.like(f'%{query_object.material_mark}%') if query_object.material_mark else True,
                ProcureSteelPrice.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                (
                    or_(
                        ProcureSteelPrice.supplier_name.like(f'%{query_object.supplier_name}%'),
                        exists(
                            select(1).where(
                                ProcureSteelPriceSupplier.steel_price_id == ProcureSteelPrice.id,
                                ProcureSteelPriceSupplier.is_deleted == 0,
                                ProcureSteelPriceSupplier.supplier_name.like(f'%{query_object.supplier_name}%'),
                            )
                        ),
                    )
                    if query_object.supplier_name
                    else True
                ),
                ProcureSteelPrice.effective_status == query_object.effective_status if query_object.effective_status else True,
                ProcureSteelPrice.approval_status == query_object.approval_status if query_object.approval_status else True,
                ProcureSteelPrice.is_deleted == 0,
            )
            .order_by(ProcureSteelPrice.material_mark.asc().nullslast(), ProcureSteelPrice.id.desc())
        )
        result = await cls._paginate(db, query, query_object, is_page)
        if is_page:
            result.rows = await cls._attach_steel_price_suppliers_to_rows(db, result.rows)
            return result
        return await cls._attach_steel_price_suppliers_to_rows(db, result)

    @classmethod
    async def get_steel_price_by_id(cls, db: AsyncSession, price_id: int) -> ProcureSteelPrice | None:
        row = (
            await db.execute(select(ProcureSteelPrice).where(ProcureSteelPrice.id == price_id, ProcureSteelPrice.is_deleted == 0))
        ).scalars().first()
        return await cls._attach_steel_price_suppliers_to_row(db, row)

    @classmethod
    async def add_steel_price(cls, db: AsyncSession, model: ProcureSteelPriceModel) -> ProcureSteelPrice:
        db_obj = ProcureSteelPrice(
            **model.model_dump(exclude={'id', 'created_at', 'updated_at', 'supplier_ids', 'supplier_list'}, exclude_none=True)
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_steel_price(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        payload = {key: value for key, value in data.items() if key not in {'supplier_ids', 'supplier_list'}}
        await db.execute(update(ProcureSteelPrice).where(ProcureSteelPrice.id == payload.get('id')).values(**payload))

    @classmethod
    async def deactivate_replaced_steel_prices(
        cls,
        db: AsyncSession,
        *,
        current_id: int,
        material_mark: str | None,
        supplier_id: int | None,
        expire_date,
        user_id: int | None,
    ) -> None:
        if not material_mark:
            return
        conditions = [
            ProcureSteelPrice.id != int(current_id),
            ProcureSteelPrice.material_mark == material_mark,
            ProcureSteelPrice.effective_status == 'active',
            ProcureSteelPrice.is_deleted == 0,
        ]
        conditions.append(ProcureSteelPrice.supplier_id == int(supplier_id) if supplier_id is not None else ProcureSteelPrice.supplier_id.is_(None))
        await db.execute(
            update(ProcureSteelPrice)
            .where(*conditions)
            .values(effective_status='inactive', expire_date=expire_date, updated_by=user_id, updated_at=expire_date)
        )

    @classmethod
    async def delete_steel_price(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProcureSteelPrice).where(ProcureSteelPrice.id.in_(ids)).values(is_deleted=1))
        await db.execute(
            update(ProcureSteelPriceSupplier).where(ProcureSteelPriceSupplier.steel_price_id.in_(ids)).values(is_deleted=1)
        )

    @classmethod
    async def list_steel_long_fee_rules(cls, db: AsyncSession, query_object: ProcurePriceQueryModel, is_page: bool = False):
        query = (
            select(ProcureSteelLongFeeRule)
            .where(
                ProcureSteelLongFeeRule.material_mark.like(f'%{query_object.material_mark}%')
                if query_object.material_mark
                else True,
                ProcureSteelLongFeeRule.supplier_name.like(f'%{query_object.supplier_name}%')
                if query_object.supplier_name
                else True,
                ProcureSteelLongFeeRule.effective_status == query_object.effective_status if query_object.effective_status else True,
                ProcureSteelLongFeeRule.approval_status == query_object.approval_status if query_object.approval_status else True,
                ProcureSteelLongFeeRule.is_deleted == 0,
            )
            .order_by(ProcureSteelLongFeeRule.id.desc())
        )
        return await cls._paginate(db, query, query_object, is_page)

    @classmethod
    async def get_steel_long_fee_rule_by_id(cls, db: AsyncSession, rule_id: int) -> ProcureSteelLongFeeRule | None:
        return (
            await db.execute(
                select(ProcureSteelLongFeeRule).where(
                    ProcureSteelLongFeeRule.id == rule_id,
                    ProcureSteelLongFeeRule.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def add_steel_long_fee_rule(cls, db: AsyncSession, model: ProcureSteelLongFeeRuleModel) -> ProcureSteelLongFeeRule:
        db_obj = ProcureSteelLongFeeRule(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_steel_long_fee_rule(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(update(ProcureSteelLongFeeRule).where(ProcureSteelLongFeeRule.id == data.get('id')).values(**data))

    @classmethod
    async def deactivate_replaced_steel_long_fee_rules(
        cls,
        db: AsyncSession,
        *,
        current_id: int,
        material_mark: str | None,
        supplier_id: int | None,
        length_start,
        length_end,
        expire_date,
        user_id: int | None,
    ) -> None:
        if not material_mark:
            return
        conditions = [
            ProcureSteelLongFeeRule.id != int(current_id),
            ProcureSteelLongFeeRule.material_mark == material_mark,
            ProcureSteelLongFeeRule.effective_status == 'active',
            ProcureSteelLongFeeRule.is_deleted == 0,
        ]
        conditions.append(
            ProcureSteelLongFeeRule.supplier_id == int(supplier_id) if supplier_id is not None else ProcureSteelLongFeeRule.supplier_id.is_(None)
        )
        if length_start is not None:
            conditions.append(ProcureSteelLongFeeRule.length_start == length_start)
        if length_end is not None:
            conditions.append(ProcureSteelLongFeeRule.length_end == length_end)
        await db.execute(
            update(ProcureSteelLongFeeRule)
            .where(*conditions)
            .values(effective_status='inactive', expire_date=expire_date, updated_by=user_id, updated_at=expire_date)
        )

    @classmethod
    async def delete_steel_long_fee_rule(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProcureSteelLongFeeRule).where(ProcureSteelLongFeeRule.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def find_active_overlapping_steel_long_fee_rules(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int,
        material_mark: str,
        length_start,
        length_end,
        exclude_id: int | None = None,
    ) -> list[ProcureSteelLongFeeRule]:
        query = select(ProcureSteelLongFeeRule).where(
            ProcureSteelLongFeeRule.is_deleted == 0,
            ProcureSteelLongFeeRule.supplier_id == int(supplier_id),
            ProcureSteelLongFeeRule.material_mark == material_mark,
            ProcureSteelLongFeeRule.length_start < length_end,
            ProcureSteelLongFeeRule.length_end > length_start,
        )
        if exclude_id is not None:
            query = query.where(ProcureSteelLongFeeRule.id != int(exclude_id))
        rows = await db.execute(query.order_by(ProcureSteelLongFeeRule.id.asc()))
        return list(rows.scalars().all())

    @classmethod
    async def list_hardware_prices(cls, db: AsyncSession, query_object: ProcurePriceQueryModel, is_page: bool = False):
        query = (
            select(ProcureHardwarePrice)
            .where(
                ProcureHardwarePrice.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                ProcureHardwarePrice.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                ProcureHardwarePrice.supplier_name.like(f'%{query_object.supplier_name}%') if query_object.supplier_name else True,
                ProcureHardwarePrice.effective_status == query_object.effective_status if query_object.effective_status else True,
                ProcureHardwarePrice.approval_status == query_object.approval_status if query_object.approval_status else True,
                ProcureHardwarePrice.source_type == query_object.source_type if query_object.source_type else True,
                ProcureHardwarePrice.source_ref == query_object.source_ref if query_object.source_ref else True,
                ProcureHardwarePrice.is_deleted == 0,
            )
            .order_by(ProcureHardwarePrice.id.desc())
        )
        return await cls._paginate(db, query, query_object, is_page)

    @classmethod
    async def get_hardware_price_by_id(cls, db: AsyncSession, price_id: int) -> ProcureHardwarePrice | None:
        return (
            await db.execute(select(ProcureHardwarePrice).where(ProcureHardwarePrice.id == price_id, ProcureHardwarePrice.is_deleted == 0))
        ).scalars().first()

    @classmethod
    async def add_hardware_price(cls, db: AsyncSession, model: ProcureHardwarePriceModel) -> ProcureHardwarePrice:
        db_obj = ProcureHardwarePrice(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_hardware_price(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(update(ProcureHardwarePrice).where(ProcureHardwarePrice.id == data.get('id')).values(**data))

    @classmethod
    async def deactivate_replaced_hardware_prices(
        cls,
        db: AsyncSession,
        *,
        current_id: int,
        material_no: str | None,
        material_name: str | None,
        supplier_id: int | None,
        expire_date,
        user_id: int | None,
        source_type: str | None = None,
    ) -> None:
        if not (material_no or material_name):
            return
        conditions = [
            ProcureHardwarePrice.id != int(current_id),
            ProcureHardwarePrice.effective_status == 'active',
            ProcureHardwarePrice.is_deleted == 0,
        ]
        conditions.append(ProcureHardwarePrice.supplier_id == int(supplier_id) if supplier_id is not None else ProcureHardwarePrice.supplier_id.is_(None))
        if source_type is not None:
            conditions.append(ProcureHardwarePrice.source_type == source_type)
        if material_no:
            conditions.append(func.upper(ProcureHardwarePrice.material_no) == func.upper(str(material_no)))
        elif material_name:
            conditions.append(func.upper(ProcureHardwarePrice.material_name) == func.upper(str(material_name)))
        await db.execute(
            update(ProcureHardwarePrice)
            .where(*conditions)
            .values(effective_status='inactive', expire_date=expire_date, updated_by=user_id, updated_at=expire_date)
        )

    @classmethod
    async def delete_hardware_price(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProcureHardwarePrice).where(ProcureHardwarePrice.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def list_quote_generated_hardware_prices(
        cls,
        db: AsyncSession,
        *,
        source_ref: str | None = None,
    ) -> list[ProcureHardwarePrice]:
        query = select(ProcureHardwarePrice).where(
            ProcureHardwarePrice.is_deleted == 0,
            ProcureHardwarePrice.source_type == 'split_group_quote',
            ProcureHardwarePrice.source_ref == source_ref if source_ref else True,
        )
        rows = await db.execute(query.order_by(ProcureHardwarePrice.id.asc()))
        return list(rows.scalars().all())

    @classmethod
    async def delete_quote_generated_hardware_prices(
        cls,
        db: AsyncSession,
        ids: list[int],
        *,
        user_id: int | None = None,
    ) -> None:
        if not ids:
            return
        await db.execute(
            update(ProcureHardwarePrice)
            .where(
                ProcureHardwarePrice.id.in_(ids),
                ProcureHardwarePrice.source_type == 'split_group_quote',
            )
            .values(is_deleted=1, updated_by=user_id, updated_at=func.now())
        )

    @classmethod
    async def list_price_approvals(
        cls, db: AsyncSession, query_object: ProcurePriceApprovalQueryModel, is_page: bool = False
    ):
        query = (
            select(ProcurePriceApproval)
            .where(
                ProcurePriceApproval.price_type == query_object.price_type if query_object.price_type else True,
                ProcurePriceApproval.action_type == query_object.action_type if query_object.action_type else True,
                ProcurePriceApproval.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                ProcurePriceApproval.supplier_name.like(f'%{query_object.supplier_name}%') if query_object.supplier_name else True,
                ProcurePriceApproval.status == query_object.status if query_object.status else True,
                ProcurePriceApproval.is_deleted == 0,
            )
            .order_by(ProcurePriceApproval.id.desc())
        )
        return await cls._paginate(db, query, query_object, is_page)

    @classmethod
    async def get_price_approval_by_id(cls, db: AsyncSession, approval_id: int) -> ProcurePriceApproval | None:
        return (
            await db.execute(select(ProcurePriceApproval).where(ProcurePriceApproval.id == approval_id, ProcurePriceApproval.is_deleted == 0))
        ).scalars().first()

    @classmethod
    async def add_price_approval(cls, db: AsyncSession, model: ProcurePriceApprovalModel) -> ProcurePriceApproval:
        db_obj = ProcurePriceApproval(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_price_approval(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(update(ProcurePriceApproval).where(ProcurePriceApproval.id == data.get('id')).values(**data))

    @classmethod
    async def delete_price_approval(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProcurePriceApproval).where(ProcurePriceApproval.id.in_(ids)).values(is_deleted=1))


class ProcurePriceQueryDao:
    @staticmethod
    def _pick(item: dict[str, Any], *keys: str, default: Any = None) -> Any:
        for key in keys:
            if key in item and item[key] is not None:
                return item[key]
        return default

    @classmethod
    def build_price_groups(cls, rows: list[dict[str, Any]]) -> dict[tuple[str | None, str | None], list[dict[str, Any]]]:
        groups: dict[tuple[str | None, str | None], list[dict[str, Any]]] = {}
        for item in rows:
            key = (
                cls._pick(item, 'materialNo', 'material_no'),
                cls._pick(item, 'materialName', 'material_name'),
            )
            groups.setdefault(key, []).append(item)
        return groups

    @classmethod
    def build_compare_rows(cls, rows: list[dict[str, Any]]) -> list[ProcurePriceCompareRowModel]:
        grouped = cls.build_price_groups(rows)
        result: list[ProcurePriceCompareRowModel] = []
        for (material_no, material_name), group in grouped.items():
            quotes = []
            for item in group:
                price = cls._pick(item, 'unitPrice', 'unit_price')
                quotes.append(
                    {
                        'priceId': cls._pick(item, 'priceId', 'price_id', 'id'),
                        'supplierId': cls._pick(item, 'supplierId', 'supplier_id'),
                        'supplierName': cls._pick(item, 'supplierName', 'supplier_name'),
                        'unitPrice': price,
                        'sourceType': cls._pick(item, 'sourceType', 'source_type'),
                        'quoteStatus': cls._pick(
                            item,
                            'quoteStatus',
                            'quote_status',
                            'approvalStatus',
                            'approval_status',
                            'status',
                            default='available',
                        ),
                        'supplierDeliveryDate': cls._pick(
                            item,
                            'supplierDeliveryDate',
                            'supplier_delivery_date',
                            'expectedDeliveryDate',
                            'expected_delivery_date',
                            'deliveryDate',
                            'delivery_date',
                        ),
                        'quoteRemark': cls._pick(item, 'quoteRemark', 'quote_remark', 'remark', 'remarks'),
                        'negotiatedPrice': cls._pick(item, 'negotiatedPrice', 'negotiated_price'),
                    }
                )
            sorted_quotes = sorted(quotes, key=lambda item: (item['unitPrice'] is None, item['unitPrice']))
            prices = [item['unitPrice'] for item in sorted_quotes if item['unitPrice'] is not None]
            if not prices:
                continue
            lowest = prices[0]
            second_lowest = prices[1] if len(prices) > 1 else None
            average = sum(prices) / len(prices)
            spread = prices[-1] - prices[0] if len(prices) > 1 else Decimal('0')
            risk = 'warning' if len(prices) > 1 and spread >= Decimal('5') else 'normal'
            recommended = sorted_quotes[0]
            result.append(
                ProcurePriceCompareRowModel(
                    material_no=material_no,
                    material_name=material_name,
                    supplier_count=len(sorted_quotes),
                    lowest_price=lowest,
                    second_lowest_price=second_lowest,
                    average_price=average,
                    price_spread=spread,
                    recommended_supplier_id=recommended['supplierId'],
                    recommended_supplier_name=recommended['supplierName'],
                    risk_level=risk,
                    quotes=sorted_quotes,
                )
            )
        return result

    @classmethod
    def build_exception_rows(cls, rows: list[dict[str, Any]]) -> list[ProcurePriceExceptionRowModel]:
        grouped = cls.build_price_groups(rows)
        result: list[ProcurePriceExceptionRowModel] = []
        for (material_no, material_name), group in grouped.items():
            seen_suppliers: dict[Any, int] = {}
            prices = []
            for item in group:
                supplier_id = cls._pick(item, 'supplierId', 'supplier_id')
                price = cls._pick(item, 'unitPrice', 'unit_price')
                if price is not None:
                    prices.append(price)
                seen_suppliers[supplier_id] = seen_suppliers.get(supplier_id, 0) + 1
            for supplier_id, count in seen_suppliers.items():
                if count > 1:
                    result.append(
                        ProcurePriceExceptionRowModel(
                            exception_type='duplicate_active_price',
                            exception_label='重复有效价',
                            material_no=material_no,
                            material_name=material_name,
                            supplier_id=supplier_id,
                            supplier_name=next(
                                (
                                    cls._pick(item, 'supplierName', 'supplier_name')
                                    for item in group
                                    if cls._pick(item, 'supplierId', 'supplier_id') == supplier_id
                                ),
                                None,
                            ),
                            description='same supplier has multiple active prices',
                        )
                    )
                    break
            if len(prices) > 1 and max(prices) - min(prices) >= Decimal('5'):
                result.append(
                    ProcurePriceExceptionRowModel(
                        exception_type='large_price_spread',
                        exception_label='价差过大',
                        material_no=material_no,
                        material_name=material_name,
                        description='price spread exceeds threshold',
                    )
                )
        return result

    @classmethod
    def build_hardware_price_rows(cls, rows: list[dict[str, Any]]) -> list[ProcureHardwarePriceListRowModel]:
        duplicate_counts: dict[tuple[Any, Any, Any], int] = {}
        for item in rows:
            if cls._pick(item, 'effectiveStatus', 'effective_status') != 'active':
                continue
            key = (
                cls._pick(item, 'materialNo', 'material_no'),
                cls._pick(item, 'supplierId', 'supplier_id'),
                cls._pick(item, 'supplierCode', 'supplier_code'),
            )
            duplicate_counts[key] = duplicate_counts.get(key, 0) + 1

        result: list[ProcureHardwarePriceListRowModel] = []
        for item in rows:
            key = (
                cls._pick(item, 'materialNo', 'material_no'),
                cls._pick(item, 'supplierId', 'supplier_id'),
                cls._pick(item, 'supplierCode', 'supplier_code'),
            )
            duplicate_count = max(duplicate_counts.get(key, 0) - 1, 0)
            source_type = cls._pick(item, 'sourceType', 'source_type')
            result.append(
                ProcureHardwarePriceListRowModel(
                    id=int(cls._pick(item, 'id')),
                    material_no=cls._pick(item, 'materialNo', 'material_no'),
                    material_name=cls._pick(item, 'materialName', 'material_name'),
                    specification=cls._pick(item, 'specification'),
                    brand=cls._pick(item, 'brand'),
                    unit_price=cls._pick(item, 'unitPrice', 'unit_price'),
                    unit=cls._pick(item, 'unit'),
                    currency=cls._pick(item, 'currency'),
                    tax_rate=cls._pick(item, 'taxRate', 'tax_rate'),
                    tax_included=cls._pick(item, 'taxIncluded', 'tax_included'),
                    supplier_id=cls._pick(item, 'supplierId', 'supplier_id'),
                    supplier_code=cls._pick(item, 'supplierCode', 'supplier_code'),
                    supplier_name=cls._pick(item, 'supplierName', 'supplier_name'),
                    effective_status=cls._pick(item, 'effectiveStatus', 'effective_status'),
                    approval_status=cls._pick(item, 'approvalStatus', 'approval_status'),
                    effective_date=cls._pick(item, 'effectiveDate', 'effective_date'),
                    expire_date=cls._pick(item, 'expireDate', 'expire_date'),
                    source_type=source_type,
                    source_ref=cls._pick(item, 'sourceRef', 'source_ref'),
                    source_type_label=cls._hardware_price_source_label(source_type),
                    exception_level='high' if duplicate_count > 0 else 'normal',
                    exception_count=duplicate_count,
                )
            )
        return result

    @staticmethod
    def _hardware_price_source_label(source_type: str | None) -> str:
        labels = {
            'split_group_quote': '审批写入价',
            'procurecrab_wj_prices': '基础库价',
        }
        normalized = str(source_type or '').strip()
        return labels.get(normalized, '基础/手工价' if not normalized else normalized)
