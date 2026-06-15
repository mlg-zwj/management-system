from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.material_batch_dao import MaterialBatchDao
from module_admin.dao.scrap_inventory_dao import ScrapInventoryDao
from module_admin.dao.scrap_inventory_flow_dao import ScrapInventoryFlowDao
from module_admin.entity.do.scrap_inventory_do import ScrapInventory
from module_admin.entity.do.scrap_inventory_flow_do import ScrapInventoryFlow
from module_admin.entity.vo.scrap_inventory_vo import (
    DeleteScrapInventoryModel,
    ScrapInventoryFlowModel,
    ScrapInventoryFlowQueryModel,
    ScrapInventoryModel,
    ScrapInventoryQueryModel,
    ScrapInventorySaveModel,
    ScrapInventoryTransferModel,
)
from module_admin.service.material_service import MaterialService


class ScrapInventoryService:
    SCRAP_CATEGORY_STEEL = 'steel_scrap'
    SCRAP_CATEGORY_HARDWARE = 'hardware_scrap'

    STATUS_AVAILABLE = 'available'
    STATUS_RESERVED = 'reserved'
    STATUS_USED = 'used'
    STATUS_DEPLETED = 'depleted'
    STATUS_DISABLED = 'disabled'
    FLOW_TYPE_TRANSFER_IN = 'transfer_in'
    BUSINESS_TYPE_MATERIAL_BATCH = 'material_batch'

    VALID_SCRAP_CATEGORIES = {SCRAP_CATEGORY_STEEL, SCRAP_CATEGORY_HARDWARE}
    VALID_STATUSES = {STATUS_AVAILABLE, STATUS_RESERVED, STATUS_USED, STATUS_DEPLETED, STATUS_DISABLED}

    SCRAP_NO_PREFIX_MAP = {
        SCRAP_CATEGORY_STEEL: 'FL-GL',
        SCRAP_CATEGORY_HARDWARE: 'FL-WJ',
    }

    @staticmethod
    def _clean_text(value: object) -> str:
        return str(value or '').strip()

    @classmethod
    def normalize_scrap_category(cls, scrap_category: str | None, material_category: str | None = None) -> str:
        normalized = cls._clean_text(scrap_category).lower()
        if normalized in cls.VALID_SCRAP_CATEGORIES:
            return normalized
        material_category_value = MaterialService.normalize_material_category(material_category)
        if material_category_value == MaterialService.MATERIAL_CATEGORY_STEEL:
            return cls.SCRAP_CATEGORY_STEEL
        if material_category_value == MaterialService.MATERIAL_CATEGORY_HARDWARE:
            return cls.SCRAP_CATEGORY_HARDWARE
        if normalized in {'steel', 'steel_plate', '钢料', '钢料废料', '钢料闲置'}:
            return cls.SCRAP_CATEGORY_STEEL
        if normalized in {'hardware', 'hardware_standard', '五金', '五金废料', '五金闲置'}:
            return cls.SCRAP_CATEGORY_HARDWARE
        return cls.SCRAP_CATEGORY_HARDWARE

    @classmethod
    def normalize_material_category(cls, material_category: str | None, scrap_category: str | None = None) -> str:
        normalized = MaterialService.normalize_material_category(material_category)
        scrap_value = cls._clean_text(scrap_category).lower()
        if scrap_value == cls.SCRAP_CATEGORY_STEEL:
            return MaterialService.MATERIAL_CATEGORY_STEEL
        if scrap_value == cls.SCRAP_CATEGORY_HARDWARE:
            return MaterialService.MATERIAL_CATEGORY_HARDWARE
        if normalized in {MaterialService.MATERIAL_CATEGORY_STEEL, MaterialService.MATERIAL_CATEGORY_HARDWARE}:
            return normalized
        return MaterialService.MATERIAL_CATEGORY_HARDWARE

    @classmethod
    def _to_decimal(cls, value: Any, *, default: Decimal = Decimal('0')) -> Decimal:
        if value in (None, ''):
            return default
        try:
            return Decimal(str(value)).quantize(Decimal('0.001'))
        except (InvalidOperation, ValueError, TypeError):
            raise ServiceException(message='数量格式不正确')

    @classmethod
    def _resolve_assignment_status(
        cls,
        *,
        current_status: str | None,
        assigned_quantity: Decimal | None,
        unassigned_quantity: Decimal | None,
    ) -> str | None:
        if assigned_quantity is None and unassigned_quantity is None:
            return current_status

        assigned = assigned_quantity or Decimal('0')
        unassigned = unassigned_quantity or Decimal('0')
        if assigned <= 0:
            return 'pending_allocation'
        if unassigned > 0:
            return 'partially_allocated'
        return 'fully_allocated'

    @classmethod
    def _normalize_status(cls, status_value: str | None, available_quantity: Decimal) -> str:
        normalized = cls._clean_text(status_value).lower()
        if normalized and normalized not in cls.VALID_STATUSES:
            raise ServiceException(message='闲置库存状态不正确')
        if normalized:
            return normalized
        return cls.STATUS_DEPLETED if available_quantity <= 0 else cls.STATUS_AVAILABLE

    @classmethod
    async def generate_scrap_no(cls, db: AsyncSession, scrap_category: str) -> str:
        prefix = cls.SCRAP_NO_PREFIX_MAP.get(scrap_category, 'FL-WL')
        latest_scrap_no = await ScrapInventoryDao.get_latest_scrap_no_by_prefix(db, prefix)
        next_sequence = 1
        if latest_scrap_no and latest_scrap_no.startswith(prefix):
            suffix = latest_scrap_no[len(prefix):].replace('-', '')
            if suffix.isdigit():
                next_sequence = int(suffix) + 1
        return f'{prefix}{next_sequence:06d}'

    @classmethod
    def _enrich_model(cls, entity: ScrapInventory | ScrapInventoryModel) -> ScrapInventoryModel:
        model = entity if isinstance(entity, ScrapInventoryModel) else ScrapInventoryModel.model_validate(entity)
        model.material_category_label = MaterialService.label_material_category(model.material_category)
        return model

    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query: ScrapInventoryQueryModel, is_page: bool = False
    ) -> PageModel | list[ScrapInventoryModel]:
        result = await ScrapInventoryDao.get_list(db, query, is_page)
        if isinstance(result, PageModel):
            result.rows = [cls._enrich_model(row) for row in result.rows]
            return result
        return [cls._enrich_model(row) for row in result]

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, scrap_id: int) -> ScrapInventoryModel | None:
        entity = await ScrapInventoryDao.get_by_id(db, scrap_id)
        return cls._enrich_model(entity) if entity else None

    @classmethod
    async def get_flow_list_services(
        cls, db: AsyncSession, query: ScrapInventoryFlowQueryModel, is_page: bool = False
    ) -> PageModel | list[ScrapInventoryFlowModel]:
        result = await ScrapInventoryFlowDao.get_list(db, query, is_page)
        if isinstance(result, PageModel):
            result.rows = [ScrapInventoryFlowModel.model_validate(row) for row in result.rows]
            return result
        return [ScrapInventoryFlowModel.model_validate(row) for row in result]

    @classmethod
    async def _resolve_batch_material_mark(cls, db: AsyncSession, batch) -> str | None:
        batch_material_mark = cls._clean_text(getattr(batch, 'material_mark', None))
        if batch_material_mark:
            return batch_material_mark

        inbound_detail_id = getattr(batch, 'inbound_detail_id', None)
        if inbound_detail_id is None:
            return None

        from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
        from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail

        material_mark = (
            await db.execute(
                select(PurchaseOrderDetail.material_mark)
                .select_from(MaterialInboundDetail)
                .outerjoin(PurchaseOrderDetail, PurchaseOrderDetail.id == MaterialInboundDetail.order_detail_id)
                .where(MaterialInboundDetail.id == int(inbound_detail_id))
                .limit(1)
            )
        ).scalar_one_or_none()
        return cls._clean_text(material_mark) or None

    @classmethod
    async def add_services(cls, db: AsyncSession, model: ScrapInventorySaveModel, user_id: int | None) -> ScrapInventory:
        material_category = cls.normalize_material_category(model.material_category, model.scrap_category)
        scrap_category = cls.normalize_scrap_category(model.scrap_category, material_category)
        material_name = cls._clean_text(model.material_name)
        if not material_name:
            raise ServiceException(message='闲置料名称不能为空')

        quantity = cls._to_decimal(model.quantity)
        if quantity <= 0:
            raise ServiceException(message='闲置料数量必须大于0')
        reserved_quantity = cls._to_decimal(model.reserved_quantity)
        used_quantity = cls._to_decimal(model.used_quantity)
        available_quantity = (
            cls._to_decimal(model.available_quantity)
            if model.available_quantity is not None
            else max(Decimal('0'), quantity - reserved_quantity - used_quantity)
        )
        if available_quantity + reserved_quantity + used_quantity > quantity:
            raise ServiceException(message='可用、占用、已用数量之和不能超过总数量')

        entity = ScrapInventory(
            scrap_no=await cls.generate_scrap_no(db, scrap_category),
            scrap_category=scrap_category,
            material_category=material_category,
            material_id=model.material_id,
            material_no=cls._clean_text(model.material_no) or None,
            material_name=material_name,
            material_mark=cls._clean_text(model.material_mark) or None,
            specification=cls._clean_text(model.specification) or None,
            length=model.length,
            width=model.width,
            height=model.height,
            weight=model.weight,
            unit=cls._clean_text(model.unit) or None,
            quantity=quantity,
            available_quantity=available_quantity,
            reserved_quantity=reserved_quantity,
            used_quantity=used_quantity,
            source_batch_id=model.source_batch_id,
            source_batch_no=cls._clean_text(model.source_batch_no) or None,
            source_inbound_detail_id=model.source_inbound_detail_id,
            warehouse=cls._clean_text(model.warehouse) or None,
            location=cls._clean_text(model.location) or None,
            status=cls._normalize_status(model.status, available_quantity),
            remark=cls._clean_text(model.remark) or None,
            created_by=user_id,
            created_at=datetime.now(),
        )
        result = await ScrapInventoryDao.add(db, entity)
        await db.commit()
        return result

    @classmethod
    async def _transfer_from_batch(
        cls,
        db: AsyncSession,
        model: ScrapInventoryTransferModel,
        user_id: int | None,
        *,
        commit: bool = True,
        skip_unassigned_check: bool = False,
    ) -> ScrapInventoryModel:
        from module_admin.service.bom_service import BomService
        from module_admin.service.material_batch_service import MaterialBatchService
        from module_admin.service.material_inbound_service import MaterialInboundService

        batch = await MaterialBatchDao.get_material_batch_by_id_for_update(db, model.source_batch_id)
        if not batch:
            raise ServiceException(message='来源物料批次不存在')

        batch_status = cls._clean_text(getattr(batch, 'status', None)).lower()
        if batch_status not in {'', cls.STATUS_AVAILABLE}:
            raise ServiceException(message='仅可用状态的物料批次允许转闲置')

        transfer_quantity = cls._to_decimal(model.transfer_quantity)
        if transfer_quantity <= 0:
            raise ServiceException(message='转闲置数量必须大于0')

        available_batch = (
            await MaterialBatchService._apply_active_reservations(
                db,
                [MaterialBatchService._enrich_batch_model(batch)],
            )
        )[0]
        available_quantity = cls._to_decimal(available_batch.remaining_quantity)
        if transfer_quantity > available_quantity:
            raise ServiceException(message=f'转闲置数量不能超过当前可用数量{available_quantity:g}')

        raw_unassigned_quantity = (
            cls._to_decimal(getattr(batch, 'unassigned_quantity', None))
            if getattr(batch, 'unassigned_quantity', None) is not None
            else None
        )
        if (
            raw_unassigned_quantity is not None
            and not skip_unassigned_check
            and transfer_quantity > raw_unassigned_quantity
        ):
            raise ServiceException(message=f'转闲置数量不能超过当前未分配数量{raw_unassigned_quantity:g}')

        material_category = cls.normalize_material_category(getattr(batch, 'material_category', None), None)
        scrap_category = cls.normalize_scrap_category(None, material_category)
        material_name = cls._clean_text(getattr(batch, 'material_name', None))
        if not material_name:
            raise ServiceException(message='来源批次缺少物料名称，不能转闲置')

        before_batch_quantity = cls._to_decimal(getattr(batch, 'quantity', None))
        before_remaining_quantity = cls._to_decimal(getattr(batch, 'remaining_quantity', None))
        next_batch_quantity = max(Decimal('0'), before_batch_quantity - transfer_quantity)
        next_remaining_quantity = max(Decimal('0'), before_remaining_quantity - transfer_quantity)
        next_unassigned_quantity = (
            max(Decimal('0'), raw_unassigned_quantity - transfer_quantity)
            if raw_unassigned_quantity is not None
            else None
        )
        assigned_quantity = (
            cls._to_decimal(getattr(batch, 'assigned_quantity', None))
            if getattr(batch, 'assigned_quantity', None) is not None
            else None
        )

        target_warehouse = cls._clean_text(model.warehouse) or cls._clean_text(getattr(batch, 'warehouse', None)) or None
        target_location = cls._clean_text(model.location) or cls._clean_text(getattr(batch, 'location', None)) or None
        material_mark = await cls._resolve_batch_material_mark(db, batch)

        scrap_entity = ScrapInventory(
            scrap_no=await cls.generate_scrap_no(db, scrap_category),
            scrap_category=scrap_category,
            material_category=material_category,
            material_id=getattr(batch, 'material_id', None),
            material_no=cls._clean_text(getattr(batch, 'material_no', None)) or None,
            material_name=material_name,
            material_mark=material_mark,
            specification=cls._clean_text(getattr(batch, 'specification', None)) or None,
            length=getattr(batch, 'length', None),
            width=getattr(batch, 'width', None),
            height=getattr(batch, 'height', None),
            weight=getattr(batch, 'weight', None),
            unit=cls._clean_text(getattr(batch, 'unit', None)) or None,
            quantity=transfer_quantity,
            available_quantity=transfer_quantity,
            reserved_quantity=Decimal('0'),
            used_quantity=Decimal('0'),
            source_batch_id=getattr(batch, 'id', None),
            source_batch_no=cls._clean_text(getattr(batch, 'batch_no', None)) or None,
            source_inbound_detail_id=getattr(batch, 'inbound_detail_id', None),
            warehouse=target_warehouse,
            location=target_location,
            status=cls.STATUS_AVAILABLE,
            remark=cls._clean_text(model.remark) or None,
            created_by=user_id,
            created_at=datetime.now(),
        )
        scrap_entity = await ScrapInventoryDao.add(db, scrap_entity)

        await ScrapInventoryFlowDao.add(
            db,
            ScrapInventoryFlow(
                scrap_inventory_id=scrap_entity.id,
                flow_type=cls.FLOW_TYPE_TRANSFER_IN,
                quantity=transfer_quantity,
                before_quantity=Decimal('0'),
                after_quantity=transfer_quantity,
                business_type=cls.BUSINESS_TYPE_MATERIAL_BATCH,
                business_id=getattr(batch, 'id', None),
                remark=cls._clean_text(model.remark)
                or f'由物料批次{getattr(batch, "batch_no", "")}转入闲置库',
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )

        update_payload: dict[str, Any] = {
            'quantity': next_batch_quantity,
            'remaining_quantity': next_remaining_quantity,
            'status': cls.STATUS_DEPLETED if next_remaining_quantity <= 0 else cls.STATUS_AVAILABLE,
            'updated_at': datetime.now(),
        }
        if next_unassigned_quantity is not None:
            update_payload['unassigned_quantity'] = next_unassigned_quantity
            update_payload['assignment_status'] = cls._resolve_assignment_status(
                current_status=getattr(batch, 'assignment_status', None),
                assigned_quantity=assigned_quantity,
                unassigned_quantity=next_unassigned_quantity,
            )

        await MaterialBatchDao.update_material_batch_values(db, int(batch.id), update_payload)

        affected_material_ids = {
            int(getattr(batch, 'material_id'))
        } if getattr(batch, 'material_id', None) is not None else set()
        if affected_material_ids:
            await MaterialInboundService._refresh_material_stock(db, affected_material_ids)
            await BomService.sync_bom_and_mold_material_complete_by_material_ids(
                db,
                affected_material_ids,
                updated_by=user_id,
            )

        result_model = cls._enrich_model(scrap_entity)
        if commit:
            await db.commit()
        return result_model

    @classmethod
    async def transfer_from_batch_services(
        cls, db: AsyncSession, model: ScrapInventoryTransferModel, user_id: int | None
    ) -> ScrapInventoryModel:
        return await cls._transfer_from_batch(db, model, user_id, commit=True)

    @classmethod
    async def edit_services(
        cls, db: AsyncSession, scrap_id: int, model: ScrapInventorySaveModel, user_id: int | None
    ) -> None:
        current = await ScrapInventoryDao.get_by_id(db, scrap_id)
        if not current:
            raise ServiceException(message='闲置库存不存在')
        material_category = cls.normalize_material_category(model.material_category, model.scrap_category)
        scrap_category = cls.normalize_scrap_category(model.scrap_category, material_category)
        material_name = cls._clean_text(model.material_name)
        if not material_name:
            raise ServiceException(message='闲置料名称不能为空')

        quantity = cls._to_decimal(model.quantity)
        if quantity <= 0:
            raise ServiceException(message='闲置料数量必须大于0')
        reserved_quantity = cls._to_decimal(model.reserved_quantity, default=cls._to_decimal(current.reserved_quantity))
        used_quantity = cls._to_decimal(model.used_quantity, default=cls._to_decimal(current.used_quantity))
        available_quantity = (
            cls._to_decimal(model.available_quantity)
            if model.available_quantity is not None
            else max(Decimal('0'), quantity - reserved_quantity - used_quantity)
        )
        if available_quantity + reserved_quantity + used_quantity > quantity:
            raise ServiceException(message='可用、占用、已用数量之和不能超过总数量')

        await ScrapInventoryDao.edit(
            db,
            scrap_id,
            {
                'scrap_category': scrap_category,
                'material_category': material_category,
                'material_id': model.material_id,
                'material_no': cls._clean_text(model.material_no) or None,
                'material_name': material_name,
                'material_mark': cls._clean_text(model.material_mark) or None,
                'specification': cls._clean_text(model.specification) or None,
                'length': model.length,
                'width': model.width,
                'height': model.height,
                'weight': model.weight,
                'unit': cls._clean_text(model.unit) or None,
                'quantity': quantity,
                'available_quantity': available_quantity,
                'reserved_quantity': reserved_quantity,
                'used_quantity': used_quantity,
                'source_batch_id': model.source_batch_id,
                'source_batch_no': cls._clean_text(model.source_batch_no) or None,
                'source_inbound_detail_id': model.source_inbound_detail_id,
                'warehouse': cls._clean_text(model.warehouse) or None,
                'location': cls._clean_text(model.location) or None,
                'status': cls._normalize_status(model.status, available_quantity),
                'remark': cls._clean_text(model.remark) or None,
                'updated_by': user_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteScrapInventoryModel, user_id: int | None) -> None:
        id_list = [int(item) for item in str(delete_model.ids or '').split(',') if str(item).strip()]
        if not id_list:
            raise ServiceException(message='请选择需要删除的闲置库存')
        active_count = await ScrapInventoryDao.count_active_by_ids(db, id_list)
        if active_count != len(id_list):
            raise ServiceException(message='部分闲置库存不存在或已删除')
        await ScrapInventoryDao.soft_delete(
            db,
            id_list,
            {
                'is_deleted': 1,
                'updated_by': user_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()
