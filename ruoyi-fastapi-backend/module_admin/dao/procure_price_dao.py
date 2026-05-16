from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.procure_price_do import (
    ProcureHardwarePrice,
    ProcurePriceApproval,
    ProcureSteelLongFeeRule,
    ProcureSteelPrice,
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
                Partner.partner_type == 2,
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
                PurchaseRequestSupplierMatchRule.supplier_name.like(f'%{query_object.supplier_name}%')
                if query_object.supplier_name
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
    async def list_steel_prices(cls, db: AsyncSession, query_object: ProcurePriceQueryModel, is_page: bool = False):
        query = (
            select(ProcureSteelPrice)
            .where(
                ProcureSteelPrice.material_mark.like(f'%{query_object.material_mark}%') if query_object.material_mark else True,
                ProcureSteelPrice.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                ProcureSteelPrice.supplier_name.like(f'%{query_object.supplier_name}%') if query_object.supplier_name else True,
                ProcureSteelPrice.effective_status == query_object.effective_status if query_object.effective_status else True,
                ProcureSteelPrice.approval_status == query_object.approval_status if query_object.approval_status else True,
                ProcureSteelPrice.is_deleted == 0,
            )
            .order_by(ProcureSteelPrice.id.desc())
        )
        return await cls._paginate(db, query, query_object, is_page)

    @classmethod
    async def get_steel_price_by_id(cls, db: AsyncSession, price_id: int) -> ProcureSteelPrice | None:
        return (
            await db.execute(select(ProcureSteelPrice).where(ProcureSteelPrice.id == price_id, ProcureSteelPrice.is_deleted == 0))
        ).scalars().first()

    @classmethod
    async def add_steel_price(cls, db: AsyncSession, model: ProcureSteelPriceModel) -> ProcureSteelPrice:
        db_obj = ProcureSteelPrice(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_steel_price(cls, db: AsyncSession, data: dict[str, Any]) -> None:
        await db.execute(update(ProcureSteelPrice).where(ProcureSteelPrice.id == data.get('id')).values(**data))

    @classmethod
    async def delete_steel_price(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProcureSteelPrice).where(ProcureSteelPrice.id.in_(ids)).values(is_deleted=1))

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
    async def delete_hardware_price(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProcureHardwarePrice).where(ProcureHardwarePrice.id.in_(ids)).values(is_deleted=1))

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
                        'supplierId': cls._pick(item, 'supplierId', 'supplier_id'),
                        'supplierName': cls._pick(item, 'supplierName', 'supplier_name'),
                        'unitPrice': price,
                        'sourceType': cls._pick(item, 'sourceType', 'source_type'),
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
                    exception_level='high' if duplicate_count > 0 else 'normal',
                    exception_count=duplicate_count,
                )
            )
        return result
