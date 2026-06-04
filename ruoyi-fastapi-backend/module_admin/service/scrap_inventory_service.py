from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.scrap_inventory_dao import ScrapInventoryDao
from module_admin.entity.do.scrap_inventory_do import ScrapInventory
from module_admin.entity.vo.scrap_inventory_vo import (
    DeleteScrapInventoryModel,
    ScrapInventoryModel,
    ScrapInventoryQueryModel,
    ScrapInventorySaveModel,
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
        if normalized in {'steel', 'steel_plate', '钢料', '钢料废料'}:
            return cls.SCRAP_CATEGORY_STEEL
        if normalized in {'hardware', 'hardware_standard', '五金', '五金废料'}:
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
    def _normalize_status(cls, status_value: str | None, available_quantity: Decimal) -> str:
        normalized = cls._clean_text(status_value).lower()
        if normalized and normalized not in cls.VALID_STATUSES:
            raise ServiceException(message='废料库存状态不正确')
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
    async def add_services(cls, db: AsyncSession, model: ScrapInventorySaveModel, user_id: int | None) -> ScrapInventory:
        material_category = cls.normalize_material_category(model.material_category, model.scrap_category)
        scrap_category = cls.normalize_scrap_category(model.scrap_category, material_category)
        material_name = cls._clean_text(model.material_name)
        if not material_name:
            raise ServiceException(message='废料名称不能为空')

        quantity = cls._to_decimal(model.quantity)
        if quantity <= 0:
            raise ServiceException(message='废料数量必须大于0')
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
    async def edit_services(
        cls, db: AsyncSession, scrap_id: int, model: ScrapInventorySaveModel, user_id: int | None
    ) -> None:
        current = await ScrapInventoryDao.get_by_id(db, scrap_id)
        if not current:
            raise ServiceException(message='废料库存不存在')
        material_category = cls.normalize_material_category(model.material_category, model.scrap_category)
        scrap_category = cls.normalize_scrap_category(model.scrap_category, material_category)
        material_name = cls._clean_text(model.material_name)
        if not material_name:
            raise ServiceException(message='废料名称不能为空')

        quantity = cls._to_decimal(model.quantity)
        if quantity <= 0:
            raise ServiceException(message='废料数量必须大于0')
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
            raise ServiceException(message='请选择需要删除的废料库存')
        active_count = await ScrapInventoryDao.count_active_by_ids(db, id_list)
        if active_count != len(id_list):
            raise ServiceException(message='部分废料库存不存在或已删除')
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
