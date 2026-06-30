from __future__ import annotations

from calendar import monthrange
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.design_density_dao import DesignDensityDao
from module_admin.dao.procure_price_dao import ProcurePriceDao, ProcurePriceQueryDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.dao.user_dao import UserDao
from module_admin.entity.do.procure_price_do import ProcureHardwarePrice, ProcurePriceApproval, ProcureSteelLongFeeRule, ProcureSteelPrice
from module_admin.entity.vo.procure_price_vo import (
    DeleteIdsModel,
    ProcureHardwarePriceModel,
    ProcureHardwarePriceListRowModel,
    ProcureHardwarePriceClearGeneratedResultModel,
    ProcurePriceApprovalModel,
    ProcurePriceApprovalQueryModel,
    ProcurePriceCompareRowModel,
    ProcurePriceExceptionRowModel,
    ProcurePriceNegotiationSubmitModel,
    ProcurePriceNegotiationSubmitResultModel,
    ProcurePriceQueryModel,
    ProcureSteelLongFeeRuleModel,
    ProcureSplitRuleModel,
    ProcureSplitRuleQueryModel,
    ProcureSteelPriceModel,
    ProcureSupplierModel,
    ProcureSupplierQueryModel,
)
from module_admin.service.design_density_service import DesignDensityService
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.notification_recipient_service import NotificationRecipientService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class ProcurePriceAnalysisService:
    @classmethod
    def build_price_compare_rows(cls, rows: list[dict[str, Any]]) -> list[ProcurePriceCompareRowModel]:
        return ProcurePriceQueryDao.build_compare_rows(rows)

    @classmethod
    def build_price_exception_rows(cls, rows: list[dict[str, Any]]) -> list[ProcurePriceExceptionRowModel]:
        return ProcurePriceQueryDao.build_exception_rows(rows)

    @classmethod
    def build_hardware_price_rows(cls, rows: list[dict[str, Any]]) -> list[ProcureHardwarePriceListRowModel]:
        return ProcurePriceQueryDao.build_hardware_price_rows(rows)


class ProcureMasterService:
    @staticmethod
    def _id_list(delete_model: DeleteIdsModel) -> list[int]:
        return [int(item) for item in delete_model.ids.split(',') if item] if delete_model.ids else []

    @staticmethod
    async def _supplier_snapshot(db: AsyncSession, supplier_id: int | None) -> tuple[str | None, str | None]:
        if supplier_id is None:
            return None, None
        supplier = await ProcurePriceDao.get_supplier_by_id(db, int(supplier_id))
        if not supplier:
            return None, None
        return supplier.partner_code, supplier.partner_name

    @staticmethod
    async def _supplier_snapshot_by_code(db: AsyncSession, supplier_code: str | None) -> tuple[int | None, str | None]:
        if not supplier_code:
            return None, None
        supplier = await ProcurePriceDao.get_supplier_by_code(db, supplier_code)
        if not supplier:
            return None, None
        return supplier.id, supplier.partner_name

    @classmethod
    async def list_suppliers(cls, db: AsyncSession, query: ProcureSupplierQueryModel, is_page: bool = True) -> PageModel:
        return await ProcurePriceDao.list_suppliers(db, query, is_page)

    @classmethod
    async def get_supplier(cls, db: AsyncSession, supplier_id: int):
        return await ProcurePriceDao.get_supplier_by_id(db, supplier_id)

    @classmethod
    async def add_supplier(cls, db: AsyncSession, model: ProcureSupplierModel) -> None:
        model.partner_type = model.partner_type or 2
        model.status = model.status or 'active'
        model.priority = model.priority if model.priority is not None else 100
        await ProcurePriceDao.add_supplier(db, model)
        await db.commit()

    @classmethod
    async def edit_supplier(cls, db: AsyncSession, model: ProcureSupplierModel) -> None:
        if model.id is None:
            raise ServiceException(message='supplier id is required')
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        data['partner_type'] = data.get('partner_type') or 2
        data['updated_at'] = datetime.now()
        await ProcurePriceDao.edit_supplier(db, data)
        await db.commit()

    @classmethod
    async def delete_suppliers(cls, db: AsyncSession, delete_model: DeleteIdsModel) -> None:
        ids = cls._id_list(delete_model)
        if ids:
            await ProcurePriceDao.delete_supplier(db, ids)
            await db.commit()

    @classmethod
    async def toggle_supplier(cls, db: AsyncSession, supplier_id: int, status: str) -> None:
        await ProcurePriceDao.toggle_supplier_status(db, supplier_id, status)
        await db.commit()

    @classmethod
    async def list_split_rules(cls, db: AsyncSession, query: ProcureSplitRuleQueryModel, is_page: bool = True):
        return await ProcurePriceDao.list_split_rules(db, query, is_page)

    @classmethod
    async def get_split_rule(cls, db: AsyncSession, rule_id: int):
        return await ProcurePriceDao.get_split_rule_by_id(db, rule_id)

    @classmethod
    async def add_split_rule(cls, db: AsyncSession, model: ProcureSplitRuleModel) -> None:
        model.match_scope = model.match_scope or 'material_name'
        model.status = model.status or 'active'
        model.priority = model.priority if model.priority is not None else 100
        await ProcurePriceDao.add_split_rule(db, model)
        await db.commit()

    @classmethod
    async def edit_split_rule(cls, db: AsyncSession, model: ProcureSplitRuleModel) -> None:
        if model.id is None:
            raise ServiceException(message='split rule id is required')
        model.match_scope = model.match_scope or 'material_name'
        data = model.model_dump(exclude_unset=True)
        data['updated_at'] = datetime.now()
        await ProcurePriceDao.edit_split_rule(db, data)
        await db.commit()

    @classmethod
    async def delete_split_rules(cls, db: AsyncSession, delete_model: DeleteIdsModel) -> None:
        ids = cls._id_list(delete_model)
        if ids:
            await ProcurePriceDao.delete_split_rule(db, ids)
            await db.commit()

    @classmethod
    async def toggle_split_rule(cls, db: AsyncSession, rule_id: int, status: str) -> None:
        await ProcurePriceDao.toggle_split_rule_status(db, rule_id, status)
        await db.commit()


class ProcurePriceService:
    PRICE_APPROVAL_TODO_BUSINESS_TYPE = 'purchase_price_approval'
    PRICE_APPROVAL_TODO_NODE_NAME = '总经理价格审批'
    GENERAL_MANAGER_ROLE_KEYS = {
        'general_manager',
        'vice_general_manager',
        'deputy_general_manager',
        'entrust_general_manager',
    }

    @staticmethod
    def _id_list(delete_model: DeleteIdsModel) -> list[int]:
        return [int(item) for item in delete_model.ids.split(',') if item] if delete_model.ids else []

    @staticmethod
    def _normalize_supplier_ids(model: ProcureSteelPriceModel) -> list[int]:
        raw_ids: list[Any] = []
        if model.supplier_ids:
            raw_ids.extend(model.supplier_ids)
        elif model.supplier_list:
            for item in model.supplier_list:
                if isinstance(item, dict):
                    raw_ids.append(item.get('supplierId') if item.get('supplierId') is not None else item.get('supplier_id'))
                else:
                    raw_ids.append(getattr(item, 'supplier_id', None))
        elif model.supplier_id is not None:
            raw_ids.append(model.supplier_id)

        normalized: list[int] = []
        seen_ids: set[int] = set()
        for item in raw_ids:
            if item is None:
                continue
            supplier_id = int(item)
            if supplier_id in seen_ids:
                continue
            seen_ids.add(supplier_id)
            normalized.append(supplier_id)
        return normalized

    @staticmethod
    async def _supplier_snapshot(db: AsyncSession, supplier_id: int | None) -> tuple[str | None, str | None]:
        if supplier_id is None:
            return None, None
        supplier = await ProcurePriceDao.get_supplier_by_id(db, int(supplier_id))
        if not supplier:
            return None, None
        return supplier.partner_code, supplier.partner_name

    @classmethod
    async def _assert_material_mark_in_density_master(cls, db: AsyncSession, material_mark: str) -> None:
        if not hasattr(db, 'execute') and not hasattr(db, 'rows'):
            return
        normalized = DesignDensityService.normalize_material_mark(material_mark)
        rows = await DesignDensityDao.get_all(db)
        for row in rows:
            if DesignDensityService.normalize_material_mark(getattr(row, 'material_mark', None)) == normalized:
                return
        raise ServiceException(message='material mark is not maintained in density master')

    @classmethod
    async def _assert_unique_steel_price(cls, db: AsyncSession, model: ProcureSteelPriceModel, *, exclude_id: int | None = None) -> None:
        rows = await ProcurePriceDao.find_active_steel_price_by_material_and_price(
            db,
            material_mark=str(model.material_mark or '').strip(),
            unit_price=model.unit_price,
            exclude_id=exclude_id,
        )
        if rows:
            raise ServiceException(message='steel price already exists for the same material and price')

    @staticmethod
    async def _record_approval(
        db: AsyncSession,
        *,
        price_type: str,
        price_id: int | None,
        action_type: str,
        material_no: str | None,
        material_name: str | None,
        supplier_id: int | None,
        supplier_name: str | None,
        before_price: Decimal | None,
        after_price: Decimal | None,
        user_id: int | None,
        apply_reason: str | None = None,
    ) -> None:
        await ProcurePriceDao.add_price_approval(
            db,
            ProcurePriceApprovalModel(
                price_type=price_type,
                price_id=price_id,
                action_type=action_type,
                material_no=material_no,
                material_name=material_name,
                supplier_id=supplier_id,
                supplier_name=supplier_name,
                before_price=before_price,
                after_price=after_price,
                status='pending',
                apply_reason=apply_reason,
                applied_by=user_id,
                applied_at=datetime.now(),
            ),
        )

    @staticmethod
    def _add_months(value: datetime, months: int) -> datetime:
        month_index = value.month - 1 + months
        year = value.year + month_index // 12
        month = month_index % 12 + 1
        day = min(value.day, monthrange(year, month)[1])
        return value.replace(year=year, month=month, day=day)

    @staticmethod
    def _normalize_price_type(value: str | None) -> str:
        price_type = str(value or '').strip()
        if price_type in {'steel', 'steel_long_fee', 'hardware'}:
            return price_type
        raise ServiceException(message='unsupported price type')

    @classmethod
    async def _get_price_by_type(cls, db: AsyncSession, price_type: str, price_id: int):
        if price_type == 'steel':
            return await ProcurePriceDao.get_steel_price_by_id(db, price_id)
        if price_type == 'steel_long_fee':
            return await ProcurePriceDao.get_steel_long_fee_rule_by_id(db, price_id)
        if price_type == 'hardware':
            return await ProcurePriceDao.get_hardware_price_by_id(db, price_id)
        return None

    @staticmethod
    def _price_amount(price_type: str, price) -> Decimal | None:
        field_name = 'fee_price' if price_type == 'steel_long_fee' else 'unit_price'
        value = getattr(price, field_name, None)
        return Decimal(str(value)) if value is not None else None

    @staticmethod
    def _price_material_no(price_type: str, price) -> str | None:
        if price_type == 'steel':
            return getattr(price, 'material_mark', None)
        if price_type == 'steel_long_fee':
            return getattr(price, 'material_mark', None)
        return getattr(price, 'material_no', None)

    @staticmethod
    def _price_material_name(price_type: str, price) -> str | None:
        if price_type == 'steel':
            return getattr(price, 'material_name', None) or getattr(price, 'material_mark', None)
        if price_type == 'steel_long_fee':
            return f"{getattr(price, 'material_mark', None)} long fee"
        return getattr(price, 'material_name', None)

    @classmethod
    async def _prepare_steel(cls, db: AsyncSession, model: ProcureSteelPriceModel) -> None:
        if not str(model.material_mark or '').strip():
            raise ServiceException(message='material mark is required')
        model.material_mark = DesignDensityService.normalize_material_mark(model.material_mark)
        await cls._assert_material_mark_in_density_master(db, model.material_mark)
        supplier_ids = cls._normalize_supplier_ids(model)
        if supplier_ids:
            model.supplier_ids = supplier_ids
            model.supplier_id = supplier_ids[0]
        if model.supplier_id and (not model.supplier_code or not model.supplier_name):
            supplier_code, supplier_name = await cls._supplier_snapshot(db, model.supplier_id)
            model.supplier_code = model.supplier_code or supplier_code
            model.supplier_name = model.supplier_name or supplier_name
        model.effective_status = model.effective_status or 'active'
        model.approval_status = model.approval_status or 'approved'
        model.unit = model.unit or 'kg'

    @classmethod
    async def _prepare_steel_long_fee_rule(cls, db: AsyncSession, model: ProcureSteelLongFeeRuleModel) -> None:
        if model.supplier_id is None:
            raise ServiceException(message='supplier id is required')
        if not str(model.material_mark or '').strip():
            raise ServiceException(message='material mark is required')
        if model.length_start is None or model.length_end is None or model.fee_price is None:
            raise ServiceException(message='length range and fee price are required')
        if Decimal(model.length_end) <= Decimal(model.length_start):
            raise ServiceException(message='length_end must be greater than length_start')
        if not model.supplier_code or not model.supplier_name:
            supplier_code, supplier_name = await cls._supplier_snapshot(db, model.supplier_id)
            model.supplier_code = model.supplier_code or supplier_code
            model.supplier_name = model.supplier_name or supplier_name
        model.material_mark = DesignDensityService.normalize_material_mark(model.material_mark)
        await cls._assert_material_mark_in_density_master(db, model.material_mark)
        model.effective_status = model.effective_status or 'active'
        model.approval_status = model.approval_status or 'approved'
        model.unit = model.unit or 'piece'

    @classmethod
    async def _assert_no_steel_long_fee_overlap(
        cls,
        db: AsyncSession,
        model: ProcureSteelLongFeeRuleModel,
        *,
        exclude_id: int | None = None,
    ) -> None:
        rows = await ProcurePriceDao.find_active_overlapping_steel_long_fee_rules(
            db,
            supplier_id=int(model.supplier_id),
            material_mark=str(model.material_mark or '').strip(),
            length_start=model.length_start,
            length_end=model.length_end,
            exclude_id=exclude_id,
        )
        if rows:
            raise ServiceException(message='steel long fee rule range overlaps existing rule')

    @classmethod
    async def _prepare_hardware(cls, db: AsyncSession, model: ProcureHardwarePriceModel) -> None:
        if model.supplier_id and (not model.supplier_code or not model.supplier_name):
            supplier_code, supplier_name = await cls._supplier_snapshot(db, model.supplier_id)
            model.supplier_code = model.supplier_code or supplier_code
            model.supplier_name = model.supplier_name or supplier_name
        model.effective_status = model.effective_status or 'active'
        model.approval_status = model.approval_status or 'approved'
        model.unit = model.unit or 'pcs'
        model.currency = model.currency or 'CNY'
        model.tax_rate = model.tax_rate if model.tax_rate is not None else Decimal('13.00')
        model.tax_included = 1 if int(model.tax_included or 0) == 1 else 0

    @classmethod
    async def list_steel_prices(cls, db: AsyncSession, query: ProcurePriceQueryModel, is_page: bool = True):
        return await ProcurePriceDao.list_steel_prices(db, query, is_page)

    @classmethod
    async def get_steel_price(cls, db: AsyncSession, price_id: int):
        return await ProcurePriceDao.get_steel_price_by_id(db, price_id)

    @classmethod
    async def list_steel_long_fee_rules(cls, db: AsyncSession, query: ProcurePriceQueryModel, is_page: bool = True):
        return await ProcurePriceDao.list_steel_long_fee_rules(db, query, is_page)

    @classmethod
    async def get_steel_long_fee_rule(cls, db: AsyncSession, rule_id: int):
        return await ProcurePriceDao.get_steel_long_fee_rule_by_id(db, rule_id)

    @classmethod
    async def add_steel_price(cls, db: AsyncSession, model: ProcureSteelPriceModel, user_id: int | None = None) -> None:
        supplier_ids = cls._normalize_supplier_ids(model)
        model.supplier_ids = supplier_ids
        await cls._prepare_steel(db, model)
        await cls._assert_unique_steel_price(db, model)
        db_obj = await ProcurePriceDao.add_steel_price(db, model)
        await ProcurePriceDao.replace_steel_price_suppliers(
            db,
            price_id=int(db_obj.id),
            supplier_ids=supplier_ids,
            primary_supplier_id=supplier_ids[0] if supplier_ids else None,
            user_id=user_id,
        )
        await cls._record_approval(
            db,
            price_type='steel',
            price_id=int(db_obj.id),
            action_type='create',
            material_no=db_obj.material_mark,
            material_name=db_obj.material_name or db_obj.material_mark,
            supplier_id=db_obj.supplier_id,
            supplier_name=db_obj.supplier_name,
            before_price=None,
            after_price=db_obj.unit_price,
            user_id=user_id,
        )
        await db.commit()

    @classmethod
    async def add_steel_long_fee_rule(cls, db: AsyncSession, model: ProcureSteelLongFeeRuleModel, user_id: int | None = None) -> None:
        await cls._prepare_steel_long_fee_rule(db, model)
        await cls._assert_no_steel_long_fee_overlap(db, model)
        db_obj = await ProcurePriceDao.add_steel_long_fee_rule(db, model)
        await cls._record_approval(
            db,
            price_type='steel_long_fee',
            price_id=int(db_obj.id),
            action_type='create',
            material_no=db_obj.material_mark,
            material_name=f'{db_obj.material_mark} long fee',
            supplier_id=db_obj.supplier_id,
            supplier_name=db_obj.supplier_name,
            before_price=None,
            after_price=db_obj.fee_price,
            user_id=user_id,
        )
        await db.commit()

    @classmethod
    async def edit_steel_price(cls, db: AsyncSession, model: ProcureSteelPriceModel, user_id: int | None = None) -> None:
        if model.id is None:
            raise ServiceException(message='steel price id is required')
        original = await ProcurePriceDao.get_steel_price_by_id(db, int(model.id))
        if not original:
            raise ServiceException(message='steel price not found')
        supplier_ids = cls._normalize_supplier_ids(model)
        model.supplier_ids = supplier_ids
        await cls._prepare_steel(db, model)
        await cls._assert_unique_steel_price(db, model, exclude_id=int(model.id))
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        data.pop('supplier_list', None)
        data.pop('supplier_ids', None)
        data['updated_at'] = datetime.now()
        await ProcurePriceDao.edit_steel_price(db, data)
        await ProcurePriceDao.replace_steel_price_suppliers(
            db,
            price_id=int(model.id),
            supplier_ids=supplier_ids,
            primary_supplier_id=supplier_ids[0] if supplier_ids else None,
            user_id=user_id,
        )
        await cls._record_approval(
            db,
            price_type='steel',
            price_id=int(model.id),
            action_type='update',
            material_no=model.material_mark or original.material_mark,
            material_name=model.material_name or original.material_name or original.material_mark,
            supplier_id=model.supplier_id or original.supplier_id,
            supplier_name=model.supplier_name or original.supplier_name,
            before_price=original.unit_price,
            after_price=model.unit_price or original.unit_price,
            user_id=user_id,
        )
        await db.commit()

    @classmethod
    async def edit_steel_long_fee_rule(
        cls, db: AsyncSession, model: ProcureSteelLongFeeRuleModel, user_id: int | None = None
    ) -> None:
        if model.id is None:
            raise ServiceException(message='steel long fee rule id is required')
        original = await ProcurePriceDao.get_steel_long_fee_rule_by_id(db, int(model.id))
        if not original:
            raise ServiceException(message='steel long fee rule not found')
        await cls._prepare_steel_long_fee_rule(db, model)
        await cls._assert_no_steel_long_fee_overlap(db, model, exclude_id=int(model.id))
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        data['updated_at'] = datetime.now()
        await ProcurePriceDao.edit_steel_long_fee_rule(db, data)
        await cls._record_approval(
            db,
            price_type='steel_long_fee',
            price_id=int(model.id),
            action_type='update',
            material_no=model.material_mark or original.material_mark,
            material_name=f'{model.material_mark or original.material_mark} long fee',
            supplier_id=model.supplier_id or original.supplier_id,
            supplier_name=model.supplier_name or original.supplier_name,
            before_price=original.fee_price,
            after_price=model.fee_price or original.fee_price,
            user_id=user_id,
        )
        await db.commit()

    @classmethod
    async def delete_steel_prices(cls, db: AsyncSession, delete_model: DeleteIdsModel, user_id: int | None = None) -> None:
        ids = cls._id_list(delete_model)
        for item_id in ids:
            original = await ProcurePriceDao.get_steel_price_by_id(db, item_id)
            if original:
                await cls._record_approval(
                    db,
                    price_type='steel',
                    price_id=int(original.id),
                    action_type='disable',
                    material_no=original.material_mark,
                    material_name=original.material_name or original.material_mark,
                    supplier_id=original.supplier_id,
                    supplier_name=original.supplier_name,
                    before_price=original.unit_price,
                    after_price=None,
                    user_id=user_id,
                )
        if ids:
            await ProcurePriceDao.delete_steel_price(db, ids)
            await db.commit()

    @classmethod
    async def delete_steel_long_fee_rules(cls, db: AsyncSession, delete_model: DeleteIdsModel, user_id: int | None = None) -> None:
        ids = cls._id_list(delete_model)
        for item_id in ids:
            original = await ProcurePriceDao.get_steel_long_fee_rule_by_id(db, item_id)
            if original:
                await cls._record_approval(
                    db,
                    price_type='steel_long_fee',
                    price_id=int(original.id),
                    action_type='disable',
                    material_no=original.material_mark,
                    material_name=f'{original.material_mark} long fee',
                    supplier_id=original.supplier_id,
                    supplier_name=original.supplier_name,
                    before_price=original.fee_price,
                    after_price=None,
                    user_id=user_id,
                )
        if ids:
            await ProcurePriceDao.delete_steel_long_fee_rule(db, ids)
            await db.commit()

    @classmethod
    async def list_hardware_prices(cls, db: AsyncSession, query: ProcurePriceQueryModel, is_page: bool = True):
        result = await ProcurePriceDao.list_hardware_prices(db, query, is_page)
        if not is_page:
            return ProcurePriceAnalysisService.build_hardware_price_rows(result)
        result.rows = [item.model_dump(by_alias=True) for item in ProcurePriceAnalysisService.build_hardware_price_rows(result.rows)]
        return result

    @classmethod
    async def get_hardware_price(cls, db: AsyncSession, price_id: int):
        return await ProcurePriceDao.get_hardware_price_by_id(db, price_id)

    @classmethod
    async def add_hardware_price(cls, db: AsyncSession, model: ProcureHardwarePriceModel, user_id: int | None = None) -> None:
        await cls._prepare_hardware(db, model)
        db_obj = await ProcurePriceDao.add_hardware_price(db, model)
        await cls._record_approval(
            db,
            price_type='hardware',
            price_id=int(db_obj.id),
            action_type='create',
            material_no=db_obj.material_no,
            material_name=db_obj.material_name,
            supplier_id=db_obj.supplier_id,
            supplier_name=db_obj.supplier_name,
            before_price=None,
            after_price=db_obj.unit_price,
            user_id=user_id,
        )
        await db.commit()

    @classmethod
    async def edit_hardware_price(cls, db: AsyncSession, model: ProcureHardwarePriceModel, user_id: int | None = None) -> None:
        if model.id is None:
            raise ServiceException(message='hardware price id is required')
        original = await ProcurePriceDao.get_hardware_price_by_id(db, int(model.id))
        if not original:
            raise ServiceException(message='hardware price not found')
        approval_transition = (
            model.approval_status in ('approved', 'rejected')
            and getattr(original, 'approval_status', None) == 'pending'
            and model.approval_status != getattr(original, 'approval_status', None)
        )
        await cls._prepare_hardware(db, model)
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        data['updated_at'] = datetime.now()
        await ProcurePriceDao.edit_hardware_price(db, data)
        if approval_transition:
            approval = (
                await db.execute(
                    select(ProcurePriceApproval).where(
                        ProcurePriceApproval.price_type == 'hardware',
                        ProcurePriceApproval.price_id == int(model.id),
                        ProcurePriceApproval.status == 'pending',
                        ProcurePriceApproval.is_deleted == 0,
                    ).order_by(ProcurePriceApproval.id.desc())
                )
            ).scalars().first()
            if approval:
                await ProcurePriceDao.edit_price_approval(
                    db,
                    {
                        'id': int(approval.id),
                        'status': model.approval_status,
                        'approval_comment': model.remark or approval.approval_comment,
                        'approved_by': user_id,
                        'approved_at': datetime.now(),
                        'updated_at': datetime.now(),
                    },
                )
                approval.status = model.approval_status
                approval.approval_comment = model.remark or approval.approval_comment
                approval.approved_by = user_id
                approval.approved_at = datetime.now()
                await cls._apply_price_approval_effects(db, approval, model.approval_status, user_id)
            await db.commit()
            return
        await cls._record_approval(
            db,
            price_type='hardware',
            price_id=int(model.id),
            action_type='update',
            material_no=model.material_no or original.material_no,
            material_name=model.material_name or original.material_name,
            supplier_id=model.supplier_id or original.supplier_id,
            supplier_name=model.supplier_name or original.supplier_name,
            before_price=original.unit_price,
            after_price=model.unit_price or original.unit_price,
            user_id=user_id,
        )
        await db.commit()

    @classmethod
    async def delete_hardware_prices(cls, db: AsyncSession, delete_model: DeleteIdsModel, user_id: int | None = None) -> None:
        ids = cls._id_list(delete_model)
        for item_id in ids:
            original = await ProcurePriceDao.get_hardware_price_by_id(db, item_id)
            if original:
                await cls._record_approval(
                    db,
                    price_type='hardware',
                    price_id=int(original.id),
                    action_type='disable',
                    material_no=original.material_no,
                    material_name=original.material_name,
                    supplier_id=original.supplier_id,
                    supplier_name=original.supplier_name,
                    before_price=original.unit_price,
                    after_price=None,
                    user_id=user_id,
                )
        if ids:
            await ProcurePriceDao.delete_hardware_price(db, ids)
            await db.commit()

    @classmethod
    async def delete_quote_generated_hardware_prices(
        cls,
        db: AsyncSession,
        *,
        source_ref: str | None = None,
        user_id: int | None = None,
    ) -> ProcureHardwarePriceClearGeneratedResultModel:
        rows = await ProcurePriceDao.list_quote_generated_hardware_prices(db, source_ref=source_ref)
        ids = [int(item.id) for item in rows if getattr(item, 'id', None) is not None]
        for original in rows:
            await cls._record_approval(
                db,
                price_type='hardware',
                price_id=int(original.id),
                action_type='disable',
                material_no=original.material_no,
                material_name=original.material_name,
                supplier_id=original.supplier_id,
                supplier_name=original.supplier_name,
                before_price=original.unit_price,
                after_price=None,
                user_id=user_id,
                apply_reason='clear quote generated hardware price',
            )
        if ids:
            await ProcurePriceDao.delete_quote_generated_hardware_prices(db, ids, user_id=user_id)
            await db.commit()
        return ProcureHardwarePriceClearGeneratedResultModel(deleted_count=len(ids))

    @staticmethod
    def _row_from_steel(item: ProcureSteelPrice) -> dict[str, Any]:
        return {
            'priceId': int(item.id) if getattr(item, 'id', None) is not None else None,
            'materialNo': item.material_mark,
            'materialName': item.material_name or item.material_mark,
            'supplierId': item.supplier_id,
            'supplierName': item.supplier_name,
            'unitPrice': item.unit_price,
            'sourceType': 'steel',
            'quoteStatus': item.approval_status or item.effective_status,
            'quoteRemark': item.remark,
        }

    @staticmethod
    def _row_from_steel_long_fee(item: ProcureSteelLongFeeRule) -> dict[str, Any]:
        return {
            'priceId': int(item.id) if getattr(item, 'id', None) is not None else None,
            'materialNo': item.material_mark,
            'materialName': f'{item.material_mark} long fee',
            'supplierId': item.supplier_id,
            'supplierName': item.supplier_name,
            'unitPrice': item.fee_price,
            'sourceType': 'steel_long_fee',
            'quoteStatus': item.approval_status or item.effective_status,
            'quoteRemark': item.remark,
        }

    @staticmethod
    def _row_from_hardware(item: ProcureHardwarePrice) -> dict[str, Any]:
        return {
            'priceId': int(item.id) if getattr(item, 'id', None) is not None else None,
            'materialNo': item.material_no,
            'materialName': item.material_name,
            'supplierId': item.supplier_id,
            'supplierName': item.supplier_name,
            'unitPrice': item.unit_price,
            'sourceType': 'hardware',
            'quoteStatus': item.approval_status or item.effective_status,
            'quoteRemark': item.remark,
        }

    @classmethod
    async def _list_active_price_quotes(cls, db: AsyncSession) -> list[dict[str, Any]]:
        steel_rows = list(
            (
                await db.execute(
                    select(ProcureSteelPrice).where(
                        ProcureSteelPrice.is_deleted == 0,
                        ProcureSteelPrice.effective_status == 'active',
                        ProcureSteelPrice.approval_status == 'approved',
                        (ProcureSteelPrice.expire_date.is_(None)) | (ProcureSteelPrice.expire_date >= func.now()),
                    )
                )
            )
            .scalars()
            .all()
        )
        steel_long_fee_rows = list(
            (
                await db.execute(
                    select(ProcureSteelLongFeeRule).where(
                        ProcureSteelLongFeeRule.is_deleted == 0,
                        ProcureSteelLongFeeRule.effective_status == 'active',
                        ProcureSteelLongFeeRule.approval_status == 'approved',
                        (ProcureSteelLongFeeRule.expire_date.is_(None)) | (ProcureSteelLongFeeRule.expire_date >= func.now()),
                    )
                )
            )
            .scalars()
            .all()
        )
        hardware_rows = list(
            (
                await db.execute(
                    select(ProcureHardwarePrice).where(
                        ProcureHardwarePrice.is_deleted == 0,
                        ProcureHardwarePrice.effective_status == 'active',
                        ProcureHardwarePrice.approval_status == 'approved',
                        (ProcureHardwarePrice.expire_date.is_(None)) | (ProcureHardwarePrice.expire_date >= func.now()),
                    )
                )
            )
            .scalars()
            .all()
        )
        return (
            [cls._row_from_steel(item) for item in steel_rows]
            + [cls._row_from_steel_long_fee(item) for item in steel_long_fee_rows]
            + [cls._row_from_hardware(item) for item in hardware_rows]
        )

    @classmethod
    async def list_price_compare(cls, db: AsyncSession) -> list[ProcurePriceCompareRowModel]:
        return ProcurePriceAnalysisService.build_price_compare_rows(await cls._list_active_price_quotes(db))

    @classmethod
    async def submit_negotiated_price_approvals(
        cls,
        db: AsyncSession,
        model: ProcurePriceNegotiationSubmitModel,
        user_id: int | None = None,
    ) -> ProcurePriceNegotiationSubmitResultModel:
        if not model.lines:
            raise ServiceException(message='please submit at least one negotiated price')
        approval_ids: list[int] = []
        approval_count = 0
        now = datetime.now()
        for line in model.lines:
            price_type = cls._normalize_price_type(line.price_type or line.source_type)
            negotiated_price = Decimal(str(line.negotiated_price))
            if negotiated_price <= 0:
                raise ServiceException(message='negotiated price must be greater than 0')
            price = await cls._get_price_by_type(db, price_type, int(line.price_id))
            if not price:
                raise ServiceException(message='price row not found')
            before_price = cls._price_amount(price_type, price)
            if before_price is not None and negotiated_price == before_price:
                raise ServiceException(message='negotiated price must differ from current price')
            approval = await ProcurePriceDao.add_price_approval(
                db,
                ProcurePriceApprovalModel(
                    price_type=price_type,
                    price_id=int(line.price_id),
                    action_type='update',
                    material_no=cls._price_material_no(price_type, price),
                    material_name=cls._price_material_name(price_type, price),
                    supplier_id=getattr(price, 'supplier_id', None),
                    supplier_name=getattr(price, 'supplier_name', None),
                    before_price=before_price,
                    after_price=negotiated_price,
                    status='pending',
                    apply_reason=line.remark or model.remark or 'price compare negotiated price',
                    applied_by=user_id,
                    applied_at=now,
                ),
            )
            approval_count += 1
            if getattr(approval, 'id', None) is not None:
                approval_ids.append(int(approval.id))
        await cls.ensure_price_approval_todo_tasks(db, approval_ids=approval_ids)
        await db.commit()
        return ProcurePriceNegotiationSubmitResultModel(approval_count=approval_count, approval_ids=approval_ids)

    @classmethod
    async def list_price_exceptions(cls, db: AsyncSession) -> list[ProcurePriceExceptionRowModel]:
        return ProcurePriceAnalysisService.build_price_exception_rows(await cls._list_active_price_quotes(db))

    @classmethod
    async def list_price_approvals(cls, db: AsyncSession, query: ProcurePriceApprovalQueryModel, is_page: bool = True):
        result = await ProcurePriceDao.list_price_approvals(db, query, is_page)
        return await cls._enrich_price_approval_result(db, result)

    @classmethod
    async def get_price_approval(cls, db: AsyncSession, approval_id: int):
        approval = await ProcurePriceDao.get_price_approval_by_id(db, approval_id)
        return await cls._price_approval_payload(db, approval) if approval else None

    @classmethod
    async def _enrich_price_approval_result(cls, db: AsyncSession, result):
        if isinstance(result, PageModel):
            rows = [await cls._price_approval_payload(db, row) for row in result.rows]
            return PageModel[Any](
                rows=[row for row in rows if row is not None],
                pageNum=result.page_num,
                pageSize=result.page_size,
                total=result.total,
                hasNext=result.has_next,
            )
        if isinstance(result, list):
            rows = [await cls._price_approval_payload(db, row) for row in result]
            return [row for row in rows if row is not None]
        return result

    @classmethod
    async def _price_approval_payload(cls, db: AsyncSession, approval) -> dict[str, Any] | None:
        if approval is None:
            return None
        if isinstance(approval, dict):
            payload = dict(approval)
            price_type = cls._normalize_price_type(payload.get('priceType') or payload.get('price_type'))
            price_id = payload.get('priceId') or payload.get('price_id')
        else:
            payload = ProcurePriceApprovalModel.model_validate(approval).model_dump(by_alias=True)
            price_type = cls._normalize_price_type(getattr(approval, 'price_type', None))
            price_id = getattr(approval, 'price_id', None)
        if price_type == 'hardware' and price_id is not None:
            price = await ProcurePriceDao.get_hardware_price_by_id(db, int(price_id))
            if price:
                payload.update(
                    {
                        'specification': getattr(price, 'specification', None),
                        'unit': getattr(price, 'unit', None),
                        'sourceType': getattr(price, 'source_type', None),
                        'sourceRef': getattr(price, 'source_ref', None),
                    }
                )
        return payload

    @classmethod
    async def add_price_approval(cls, db: AsyncSession, model: ProcurePriceApprovalModel, user_id: int | None = None) -> None:
        model.status = model.status or 'pending'
        model.applied_by = model.applied_by or user_id
        model.applied_at = model.applied_at or datetime.now()
        approval = await ProcurePriceDao.add_price_approval(db, model)
        if getattr(approval, 'id', None) is not None and str(model.status or '').strip().lower() == 'pending':
            await cls.ensure_price_approval_todo_tasks(db, approval_ids=[int(approval.id)])
        await db.commit()

    @classmethod
    async def _apply_price_approval_effects(cls, db: AsyncSession, approval, status: str, user_id: int | None) -> None:
        if getattr(approval, 'price_id', None) is None:
            return
        try:
            price_type = cls._normalize_price_type(getattr(approval, 'price_type', None))
        except ServiceException:
            return
        price = await cls._get_price_by_type(db, price_type, int(approval.price_id))
        if not price:
            return
        now = datetime.now()
        if status == 'rejected':
            if getattr(price, 'approval_status', None) == 'pending':
                payload = {
                    'id': int(approval.price_id),
                    'approval_status': 'rejected',
                    'effective_status': 'inactive',
                    'updated_by': user_id,
                    'updated_at': now,
                }
                if price_type == 'steel':
                    await ProcurePriceDao.edit_steel_price(db, payload)
                elif price_type == 'steel_long_fee':
                    await ProcurePriceDao.edit_steel_long_fee_rule(db, payload)
                elif price_type == 'hardware':
                    await ProcurePriceDao.edit_hardware_price(db, payload)
            return
        if status != 'approved':
            return

        expire_date = cls._add_months(now, 6)
        payload = {
            'id': int(approval.price_id),
            'approval_status': 'approved',
            'effective_status': 'active',
            'effective_date': now,
            'expire_date': expire_date,
            'updated_by': user_id,
            'updated_at': now,
        }
        if getattr(approval, 'after_price', None) is not None:
            if price_type == 'steel_long_fee':
                payload['fee_price'] = approval.after_price
            else:
                payload['unit_price'] = approval.after_price

        if price_type == 'steel':
            await ProcurePriceDao.edit_steel_price(db, payload)
            await ProcurePriceDao.deactivate_replaced_steel_prices(
                db,
                current_id=int(approval.price_id),
                material_mark=getattr(price, 'material_mark', None),
                supplier_id=getattr(price, 'supplier_id', None),
                expire_date=now,
                user_id=user_id,
            )
        elif price_type == 'steel_long_fee':
            await ProcurePriceDao.edit_steel_long_fee_rule(db, payload)
            await ProcurePriceDao.deactivate_replaced_steel_long_fee_rules(
                db,
                current_id=int(approval.price_id),
                material_mark=getattr(price, 'material_mark', None),
                supplier_id=getattr(price, 'supplier_id', None),
                length_start=getattr(price, 'length_start', None),
                length_end=getattr(price, 'length_end', None),
                expire_date=now,
                user_id=user_id,
            )
        elif price_type == 'hardware':
            await ProcurePriceDao.edit_hardware_price(db, payload)
            deactivate_source_type = (
                'split_group_quote'
                if getattr(price, 'source_type', None) == 'split_group_quote'
                else None
            )
            await ProcurePriceDao.deactivate_replaced_hardware_prices(
                db,
                current_id=int(approval.price_id),
                material_no=getattr(price, 'material_no', None),
                material_name=getattr(price, 'material_name', None),
                supplier_id=getattr(price, 'supplier_id', None),
                expire_date=now,
                user_id=user_id,
                source_type=deactivate_source_type,
            )
            await cls._sync_split_group_quote_after_price_approval(db, price, user_id)

    @staticmethod
    def _split_group_quote_ref_parts(source_ref: str | None) -> tuple[int, int] | None:
        parts = str(source_ref or '').strip().split(':')
        if len(parts) != 4 or parts[0] != 'split_group' or parts[2] != 'detail':
            return None
        try:
            return int(parts[1]), int(parts[3])
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _row_value(row: Any, key: str, default: Any = None) -> Any:
        if isinstance(row, dict):
            return row.get(key, default)
        return getattr(row, key, default)

    @classmethod
    async def _sync_split_group_quote_after_price_approval(
        cls,
        db: AsyncSession,
        price: ProcureHardwarePrice,
        user_id: int | None,
    ) -> None:
        ref = cls._split_group_quote_ref_parts(getattr(price, 'source_ref', None))
        if ref is None or getattr(price, 'source_type', None) != 'split_group_quote':
            return
        if not hasattr(db, 'execute'):
            return
        group_id, _detail_id = ref
        supplier_id = getattr(price, 'supplier_id', None)
        if supplier_id is None:
            return
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            return
        details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        request_detail_ids = [
            int(request_detail_id)
            for request_detail_id in (
                cls._row_value(detail, 'request_detail_id')
                for detail in details
            )
            if request_detail_id is not None
        ]
        if not request_detail_ids:
            return
        source_refs = [f'split_group:{group_id}:detail:{request_detail_id}' for request_detail_id in request_detail_ids]
        rows = (
            await db.execute(
                select(ProcurePriceApproval, ProcureHardwarePrice)
                .join(
                    ProcureHardwarePrice,
                    ProcureHardwarePrice.id == ProcurePriceApproval.price_id,
                )
                .where(
                    ProcurePriceApproval.price_type == 'hardware',
                    ProcurePriceApproval.is_deleted == 0,
                    ProcureHardwarePrice.is_deleted == 0,
                    ProcureHardwarePrice.source_type == 'split_group_quote',
                    ProcureHardwarePrice.source_ref.in_(source_refs),
                    ProcureHardwarePrice.supplier_id == int(supplier_id),
                )
            )
        ).all()
        if not rows:
            return
        by_detail_id: dict[int, list[tuple[Any, ProcureHardwarePrice]]] = {}
        for approval, row_price in rows:
            parsed_ref = cls._split_group_quote_ref_parts(getattr(row_price, 'source_ref', None))
            if parsed_ref is None:
                continue
            by_detail_id.setdefault(parsed_ref[1], []).append((approval, row_price))
        if set(by_detail_id) != set(request_detail_ids):
            return
        if any(
            str(getattr(approval, 'status', '') or '').strip().lower() == 'pending'
            for detail_rows in by_detail_id.values()
            for approval, _row_price in detail_rows
        ):
            return

        now = datetime.now()
        approved_prices_by_detail: dict[int, ProcureHardwarePrice] = {}
        for request_detail_id, detail_rows in by_detail_id.items():
            valid_prices = [
                row_price
                for approval, row_price in detail_rows
                if str(getattr(approval, 'status', '') or '').strip().lower() == 'approved'
                and str(getattr(row_price, 'approval_status', '') or '').strip().lower() == 'approved'
                and str(getattr(row_price, 'effective_status', '') or '').strip().lower() == 'active'
                and (
                    getattr(row_price, 'expire_date', None) is None
                    or getattr(row_price, 'expire_date') >= now
                )
            ]
            if not valid_prices:
                return
            approved_prices_by_detail[request_detail_id] = max(
                valid_prices,
                key=lambda row_price: getattr(row_price, 'updated_at', None) or getattr(row_price, 'created_at', None) or now,
            )
        approved_prices = list(approved_prices_by_detail.values())
        supplier_name = getattr(approved_prices[0], 'supplier_name', None)
        quantity_by_request_detail: dict[int, Decimal] = {}
        for detail in details:
            request_detail_id = cls._row_value(detail, 'request_detail_id')
            if request_detail_id is None:
                continue
            quantity = cls._row_value(detail, 'group_quantity', 0) or 0
            quantity_by_request_detail[int(request_detail_id)] = Decimal(str(quantity))

        total_amount = Decimal('0')
        for request_detail_id, approved_price in approved_prices_by_detail.items():
            quantity = quantity_by_request_detail.get(int(request_detail_id))
            unit_price = Decimal(str(getattr(approved_price, 'unit_price', 0) or 0))
            line_total = unit_price * (quantity or Decimal('0'))
            total_amount += line_total
            await PurchaseRequestSplitGroupDao.update_group_detail_price_snapshot(
                db,
                group_id=group_id,
                request_detail_id=int(request_detail_id),
                supplier_id=int(supplier_id),
                supplier_name=supplier_name,
                unit_price=float(unit_price),
                total_price=float(line_total),
            )

        delivery_date = getattr(group, 'delivery_date', None)
        if delivery_date is None and getattr(group, 'request_id', None) is not None:
            try:
                purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(getattr(group, 'request_id')))
                delivery_date = getattr(purchase_request, 'expected_date', None) if purchase_request else None
            except Exception:
                delivery_date = None

        abnormal_reason = getattr(group, 'abnormal_reason', None)
        abnormal_note = getattr(group, 'abnormal_note', None)
        should_clear_abnormal = str(abnormal_reason or '').strip() in {
            'hardware_price_missing',
            'price_missing',
            'missing_price',
        }
        abnormal_flag = False if should_clear_abnormal else bool(getattr(group, 'abnormal_flag', False))
        if should_clear_abnormal:
            abnormal_reason = None
            abnormal_note = None

        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
            has_order=bool(getattr(group, 'order_id', None)),
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=abnormal_flag,
            abnormal_reason=abnormal_reason,
            abnormal_note=abnormal_note,
            frozen_flag=False,
        )
        await PurchaseRequestSplitGroupDao.update_group(
            db,
            group_id,
            {
                'group_status': PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED,
                'supplier_id': int(supplier_id),
                'supplier_name': supplier_name,
                'pricing_mode': 'hardware_quote_approved',
                'suggested_price': total_amount,
                'final_confirmed_price': total_amount,
                'total_amount': total_amount,
                'delivery_date': delivery_date,
                'pricing_remark': '五金报价审批已通过，已写入有效价格',
                'decision_confirmed_by': user_id,
                'decision_confirmed_at': now,
                'current_stage_code': flow_fields['current_stage_code'],
                'stage_snapshot': flow_fields['stage_snapshot'],
                'abnormal_flag': flow_fields['abnormal_flag'],
                'abnormal_reason': flow_fields['abnormal_reason'],
                'abnormal_note': flow_fields['abnormal_note'],
                'frozen_flag': flow_fields['frozen_flag'],
                'updated_by': user_id,
                'updated_at': now,
            },
        )
        await PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot(
            db,
            group_id=group_id,
            supplier_id=int(supplier_id),
            supplier_name=supplier_name,
        )
        for detail in details:
            request_detail_id = cls._row_value(detail, 'request_detail_id')
            if request_detail_id is None:
                continue
            await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(
                db,
                {
                    'id': int(request_detail_id),
                    'supplier_id': int(supplier_id),
                    'supplier_name': supplier_name,
                    'supplier_confirmed_flag': 1,
                    'updated_by': user_id,
                    'updated_at': now,
                },
            )
        await PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, group_id, int(supplier_id))
        await cls._create_order_for_approved_split_group_quote(
            db,
            group_id=group_id,
            user_id=user_id,
        )

    @classmethod
    async def _create_order_for_approved_split_group_quote(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        user_id: int | None,
    ) -> None:
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            return
        if getattr(group, 'order_id', None) is not None or getattr(group, 'order_no', None):
            return
        if str(getattr(group, 'group_status', '') or '').strip() != PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED:
            return
        from module_admin.service.purchase_decision_service import PurchaseDecisionService

        await PurchaseDecisionService.create_purchase_order_from_group_services(
            db,
            group_id=group_id,
            operator_id=int(user_id or 0),
            operator_name='价格审批自动下单',
        )

    @classmethod
    async def set_price_approval_status(
        cls, db: AsyncSession, approval_id: int, status: str, comment: str | None, user_id: int | None = None
    ) -> None:
        approval = await ProcurePriceDao.get_price_approval_by_id(db, approval_id)
        if not approval:
            raise ServiceException(message='price approval not found')
        await ProcurePriceDao.edit_price_approval(
            db,
            {
                'id': approval_id,
                'status': status,
                'approval_comment': comment,
                'approved_by': user_id,
                'approved_at': datetime.now(),
                'updated_at': datetime.now(),
            },
        )
        await cls._apply_price_approval_effects(db, approval, status, user_id)
        await cls.finish_price_approval_todo_if_settled(db, approval)
        await db.commit()

    @classmethod
    async def ensure_price_approval_todo_tasks(
        cls,
        db: AsyncSession,
        *,
        approval_ids: list[int],
    ) -> None:
        if not hasattr(db, 'execute'):
            return
        approval_groups = await cls._price_approval_todo_groups(db, approval_ids)
        if not approval_groups:
            return
        recipient_ids = await NotificationRecipientService.resolve_user_ids(
            db,
            role_keys=cls.GENERAL_MANAGER_ROLE_KEYS,
            include_admin=True,
        )
        if not recipient_ids:
            return
        users = await UserDao.get_user_basic_list_by_ids(db, recipient_ids)
        user_map = {int(user.user_id): user for user in users if getattr(user, 'user_id', None) is not None}
        for group in approval_groups:
            business_id = int(group['anchorApprovalId'])
            business_no = group.get('businessNo') or f'PA-{business_id}'
            supplier_name = group.get('supplierName') or '-'
            detail_count = int(group.get('detailCount') or 0)
            title = f'价格审批 {business_no} {supplier_name} {detail_count}条'
            for user_id in recipient_ids:
                user = user_map.get(int(user_id))
                if not user:
                    continue
                await MessageCenterService.upsert_todo_task(
                    db,
                    business_type=cls.PRICE_APPROVAL_TODO_BUSINESS_TYPE,
                    business_id=business_id,
                    business_no=business_no,
                    title=title,
                    assignee_id=int(user_id),
                    assignee_name=getattr(user, 'nick_name', None) or getattr(user, 'user_name', None) or str(user_id),
                    node_name=cls.PRICE_APPROVAL_TODO_NODE_NAME,
                )

    @classmethod
    async def get_price_approval_todo_detail(
        cls,
        db: AsyncSession,
        *,
        todo_id: int,
        user_id: int,
        is_admin: bool = False,
    ) -> dict[str, Any]:
        todo = await cls._get_price_approval_todo_task(db, todo_id, user_id=user_id, is_admin=is_admin)
        approvals = await cls._price_approval_rows_for_anchor(db, int(todo.business_id))
        rows = [await cls._price_approval_payload(db, approval) for approval in approvals]
        rows = [row for row in rows if row is not None]
        pending_rows = [row for row in rows if str(row.get('status') or '').lower() == 'pending']
        first = rows[0] if rows else {}
        return {
            'todo': cls._todo_payload(todo),
            'summary': {
                'businessNo': getattr(todo, 'business_no', None),
                'title': getattr(todo, 'title', None),
                'supplierId': first.get('supplierId'),
                'supplierName': first.get('supplierName'),
                'materialCount': len(rows),
                'pendingCount': len(pending_rows),
                'status': 'pending' if pending_rows else 'settled',
            },
            'rows': rows,
            'approvalIds': [int(row.get('id')) for row in pending_rows if row.get('id') is not None],
        }

    @classmethod
    async def approve_price_approval_todo(
        cls,
        db: AsyncSession,
        *,
        todo_id: int,
        status: str,
        comment: str | None,
        user_id: int,
        is_admin: bool = False,
    ) -> dict[str, Any]:
        if status not in {'approved', 'rejected'}:
            raise ServiceException(message='unsupported price approval action')
        todo = await cls._get_price_approval_todo_task(db, todo_id, user_id=user_id, is_admin=is_admin)
        approvals = await cls._price_approval_rows_for_anchor(db, int(todo.business_id))
        pending_approvals = [
            approval for approval in approvals
            if str(getattr(approval, 'status', '') or '').strip().lower() == 'pending'
        ]
        if not pending_approvals:
            await MessageCenterService.finish_todo_tasks(
                db,
                business_type=cls.PRICE_APPROVAL_TODO_BUSINESS_TYPE,
                business_id=int(todo.business_id),
            )
            await db.commit()
            return {'handledCount': 0, 'businessId': int(todo.business_id)}

        now = datetime.now()
        for approval in pending_approvals:
            await ProcurePriceDao.edit_price_approval(
                db,
                {
                    'id': int(approval.id),
                    'status': status,
                    'approval_comment': comment,
                    'approved_by': user_id,
                    'approved_at': now,
                    'updated_at': now,
                },
            )
            await cls._apply_price_approval_effects(db, approval, status, user_id)
        await MessageCenterService.finish_todo_tasks(
            db,
            business_type=cls.PRICE_APPROVAL_TODO_BUSINESS_TYPE,
            business_id=int(todo.business_id),
        )
        await db.commit()
        return {'handledCount': len(pending_approvals), 'businessId': int(todo.business_id)}

    @classmethod
    async def finish_price_approval_todo_if_settled(cls, db: AsyncSession, approval) -> None:
        if approval is None:
            return
        if not hasattr(db, 'execute'):
            return
        anchor_id = await cls._price_approval_anchor_id_for_approval(db, approval)
        if not anchor_id:
            return
        pending = await cls._pending_price_approval_rows_for_anchor(db, anchor_id)
        if pending:
            return
        await MessageCenterService.finish_todo_tasks(
            db,
            business_type=cls.PRICE_APPROVAL_TODO_BUSINESS_TYPE,
            business_id=anchor_id,
        )

    @classmethod
    async def _get_price_approval_todo_task(cls, db: AsyncSession, todo_id: int, *, user_id: int, is_admin: bool):
        from module_admin.dao.workflow_dao import WorkflowDao

        todo = await WorkflowDao.get_todo_task_by_id(db, int(todo_id))
        if not todo or getattr(todo, 'business_type', None) != cls.PRICE_APPROVAL_TODO_BUSINESS_TYPE:
            raise ServiceException(message='price approval todo not found')
        if getattr(todo, 'status', None) != 'pending':
            raise ServiceException(message='price approval todo already handled')
        if int(getattr(todo, 'assignee_id', 0) or 0) != int(user_id) and not is_admin:
            raise ServiceException(message='no permission to handle price approval todo')
        return todo

    @staticmethod
    def _todo_payload(todo) -> dict[str, Any]:
        return {
            'id': getattr(todo, 'id', None),
            'businessType': getattr(todo, 'business_type', None),
            'businessId': getattr(todo, 'business_id', None),
            'businessNo': getattr(todo, 'business_no', None),
            'title': getattr(todo, 'title', None),
            'nodeName': getattr(todo, 'node_name', None),
            'createdAt': getattr(todo, 'created_at', None),
        }

    @classmethod
    async def _price_approval_todo_groups(cls, db: AsyncSession, approval_ids: list[int]) -> list[dict[str, Any]]:
        normalized_ids = [int(item) for item in approval_ids if item]
        if not normalized_ids:
            return []
        approvals = []
        for approval_id in normalized_ids:
            approval = await ProcurePriceDao.get_price_approval_by_id(db, approval_id)
            if approval and str(getattr(approval, 'status', '') or '').strip().lower() == 'pending':
                approvals.append(approval)
        groups: dict[tuple[Any, ...], dict[str, Any]] = {}
        for approval in approvals:
            group_id, _detail_id = await cls._price_approval_split_ref(db, approval)
            supplier_id = getattr(approval, 'supplier_id', None)
            if group_id is not None:
                group_key = ('split_group', int(group_id), int(supplier_id or 0))
            else:
                group_key = ('approval', int(approval.id))
            bucket = groups.setdefault(
                group_key,
                {
                    'anchorApprovalId': int(approval.id),
                    'approvalIds': [],
                    'groupId': group_id,
                    'supplierId': supplier_id,
                    'supplierName': getattr(approval, 'supplier_name', None),
                    'businessNo': None,
                    'detailCount': 0,
                },
            )
            bucket['anchorApprovalId'] = min(int(bucket['anchorApprovalId']), int(approval.id))
            bucket['approvalIds'].append(int(approval.id))
            bucket['detailCount'] = len(set(bucket['approvalIds']))
            if not bucket.get('supplierName'):
                bucket['supplierName'] = getattr(approval, 'supplier_name', None)
        for bucket in groups.values():
            group_id = bucket.get('groupId')
            if group_id is not None:
                group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, int(group_id))
                bucket['businessNo'] = (
                    getattr(group, 'group_no', None)
                    or getattr(group, 'request_no', None)
                    or f'PG-{group_id}'
                )
            else:
                bucket['businessNo'] = f'PA-{bucket["anchorApprovalId"]}'
        return list(groups.values())

    @classmethod
    async def _price_approval_split_ref(cls, db: AsyncSession, approval) -> tuple[int | None, int | None]:
        price_type = cls._normalize_price_type(getattr(approval, 'price_type', None))
        if price_type != 'hardware' or getattr(approval, 'price_id', None) is None:
            return None, None
        price = await cls._get_price_by_type(db, price_type, int(approval.price_id))
        if not price or getattr(price, 'source_type', None) != 'split_group_quote':
            return None, None
        return cls._split_group_quote_ref_parts(getattr(price, 'source_ref', None))

    @classmethod
    async def _price_approval_anchor_id_for_approval(cls, db: AsyncSession, approval) -> int | None:
        approval_id = getattr(approval, 'id', None)
        if approval_id is None:
            return None
        rows = await cls._price_approval_rows_for_anchor(db, int(approval_id))
        ids = [int(getattr(row, 'id')) for row in rows if getattr(row, 'id', None) is not None]
        return min(ids) if ids else int(approval_id)

    @classmethod
    async def _price_approval_rows_for_anchor(cls, db: AsyncSession, anchor_approval_id: int) -> list[ProcurePriceApproval]:
        anchor = await ProcurePriceDao.get_price_approval_by_id(db, int(anchor_approval_id))
        if not anchor:
            return []
        group_id, _detail_id = await cls._price_approval_split_ref(db, anchor)
        supplier_id = getattr(anchor, 'supplier_id', None)
        if group_id is None:
            return [anchor]
        rows = (
            await db.execute(
                select(ProcurePriceApproval)
                .join(ProcureHardwarePrice, ProcureHardwarePrice.id == ProcurePriceApproval.price_id)
                .where(
                    ProcurePriceApproval.price_type == 'hardware',
                    ProcurePriceApproval.is_deleted == 0,
                    ProcureHardwarePrice.is_deleted == 0,
                    ProcureHardwarePrice.source_type == 'split_group_quote',
                    ProcureHardwarePrice.source_ref.like(f'split_group:{int(group_id)}:detail:%'),
                    ProcureHardwarePrice.supplier_id == int(supplier_id) if supplier_id is not None else ProcureHardwarePrice.supplier_id.is_(None),
                )
                .order_by(ProcurePriceApproval.id.asc())
            )
        ).scalars().all()
        return list(rows)

    @classmethod
    async def _pending_price_approval_rows_for_anchor(cls, db: AsyncSession, anchor_approval_id: int) -> list[ProcurePriceApproval]:
        return [
            approval for approval in await cls._price_approval_rows_for_anchor(db, anchor_approval_id)
            if str(getattr(approval, 'status', '') or '').strip().lower() == 'pending'
        ]
