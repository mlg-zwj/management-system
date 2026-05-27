from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.part_inventory_dao import PartInventoryDao
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.vo.part_inventory_vo import (
    DeletePartInventoryModel,
    PartInventoryModel,
    PartInventoryPageQueryModel,
)


class PartInventoryService:
    """Part inventory service layer."""

    INVENTORY_TYPE_LABELS = {
        'semi_finished': '半成品',
        'finished': '成品',
    }
    STATUS_LABELS = {
        'pending_quality': '待质检',
        'qualified': '合格',
        'unqualified': '不合格',
    }
    SOURCE_TYPE_LABELS = {
        'outsource': '委外入库',
        'production': '自制入库',
        'manual': '手工调整',
    }

    VALID_INVENTORY_TYPES = set(INVENTORY_TYPE_LABELS.keys())
    VALID_STATUSES = set(STATUS_LABELS.keys())
    VALID_SOURCE_TYPES = set(SOURCE_TYPE_LABELS.keys())

    @classmethod
    def _enrich_part_inventory_model(cls, row: PartInventory | PartInventoryModel) -> PartInventoryModel:
        model = row if isinstance(row, PartInventoryModel) else PartInventoryModel.model_validate(row, from_attributes=True)
        inventory_type = str(model.inventory_type or '').strip()
        status = str(model.status or '').strip()
        source_type = str(model.source_type or '').strip()
        model.inventory_type_label = cls.INVENTORY_TYPE_LABELS.get(inventory_type, inventory_type or '-')
        model.status_label = cls.STATUS_LABELS.get(status, status or '-')
        model.source_type_label = cls.SOURCE_TYPE_LABELS.get(source_type, source_type or '-')
        return model

    @classmethod
    async def get_part_inventory_list_services(
        cls, db: AsyncSession, query_object: PartInventoryPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartInventoryModel]:
        result = await PartInventoryDao.get_part_inventory_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [cls._enrich_part_inventory_model(item) for item in result.rows]
            return result
        return [cls._enrich_part_inventory_model(item) for item in result]

    @classmethod
    async def get_part_inventory_detail_services(
        cls, db: AsyncSession, part_inventory_id: int
    ) -> PartInventoryModel | None:
        row = await PartInventoryDao.get_part_inventory_by_id(db, part_inventory_id)
        if not row:
            return None
        return cls._enrich_part_inventory_model(row)

    @classmethod
    def _clean_text(cls, value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _normalize_part_inventory(cls, part_inventory: PartInventoryModel, *, is_create: bool) -> None:
        part_inventory.inventory_no = cls._clean_text(part_inventory.inventory_no)
        part_inventory.inventory_type = cls._clean_text(part_inventory.inventory_type)
        part_inventory.source_type = cls._clean_text(part_inventory.source_type) or 'manual'
        part_inventory.status = cls._clean_text(part_inventory.status)
        if not part_inventory.status:
            part_inventory.status = 'qualified' if part_inventory.source_type == 'production' else 'pending_quality'
        part_inventory.unit = cls._clean_text(part_inventory.unit) or '件'
        part_inventory.project_no = cls._clean_text(part_inventory.project_no) or None
        part_inventory.mold_no = cls._clean_text(part_inventory.mold_no) or None
        part_inventory.mold_name = cls._clean_text(part_inventory.mold_name) or None
        part_inventory.part_no = cls._clean_text(part_inventory.part_no) or None
        part_inventory.part_name = cls._clean_text(part_inventory.part_name) or None
        part_inventory.completed_operation_text = cls._clean_text(part_inventory.completed_operation_text) or None
        part_inventory.stage_remark = cls._clean_text(part_inventory.stage_remark) or None
        part_inventory.delivery_no = cls._clean_text(part_inventory.delivery_no) or None
        part_inventory.source_no = cls._clean_text(part_inventory.source_no) or None
        part_inventory.remark = cls._clean_text(part_inventory.remark) or None

        if part_inventory.inventory_type not in cls.VALID_INVENTORY_TYPES:
            raise ServiceException(message='库存类别必须是半成品或成品')
        if part_inventory.status not in cls.VALID_STATUSES:
            raise ServiceException(message='库存状态不正确')
        if part_inventory.source_type not in cls.VALID_SOURCE_TYPES:
            raise ServiceException(message='库存来源必须是委外入库、自制入库或手工调整')
        if part_inventory.source_type == 'production':
            part_inventory.delivery_no = None
            if not part_inventory.source_no:
                raise ServiceException(message='自制入库必须填写来源单号（工单号）')
        if part_inventory.source_type == 'outsource':
            if not part_inventory.delivery_no:
                raise ServiceException(message='委外入库必须填写发货单号')
            if not part_inventory.source_no:
                raise ServiceException(message='委外入库必须填写来源单号（委外采购单）')
        if part_inventory.warehouse_id is None:
            raise ServiceException(message='仓库不能为空')
        if not part_inventory.mold_no:
            raise ServiceException(message='模具编号不能为空')
        if not part_inventory.part_no:
            raise ServiceException(message='零件编号不能为空')
        if not part_inventory.part_name:
            raise ServiceException(message='零件名称不能为空')
        if part_inventory.quantity is None or float(part_inventory.quantity or 0) <= 0:
            raise ServiceException(message='库存数量必须大于0')
        if part_inventory.inventory_type == 'semi_finished' and not part_inventory.completed_operation_text:
            raise ServiceException(message='半成品必须填写已完成工序')

    @classmethod
    async def generate_inventory_no(cls, db: AsyncSession) -> str:
        prefix = f'PI{datetime.now():%Y%m%d}'
        latest_no = await PartInventoryDao.get_latest_inventory_no_by_prefix(db, prefix)
        if not latest_no:
            return f'{prefix}0001'
        try:
            sequence = int(str(latest_no).replace(prefix, '') or '0') + 1
        except ValueError:
            sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def add_part_inventory_services(
        cls, db: AsyncSession, part_inventory: PartInventoryModel, created_by: int | None = None
    ) -> None:
        cls._normalize_part_inventory(part_inventory, is_create=True)
        if not part_inventory.inventory_no:
            part_inventory.inventory_no = await cls.generate_inventory_no(db)
        part_inventory.created_by = created_by
        part_inventory.created_at = datetime.now()
        await PartInventoryDao.add_part_inventory_dao(db, part_inventory)
        await db.commit()

    @classmethod
    async def edit_part_inventory_services(
        cls, db: AsyncSession, part_inventory: PartInventoryModel, updated_by: int | None = None
    ) -> None:
        if part_inventory.id is None:
            raise ServiceException(message='库存ID不能为空')
        cls._normalize_part_inventory(part_inventory, is_create=False)
        part_inventory.updated_by = updated_by
        part_inventory.updated_at = datetime.now()
        await PartInventoryDao.edit_part_inventory_dao(
            db,
            part_inventory.model_dump(
                exclude={'inventory_type_label', 'status_label', 'source_type_label'},
                exclude_unset=True,
            ),
        )
        await db.commit()

    @classmethod
    async def delete_part_inventory_services(
        cls, db: AsyncSession, delete_part_inventory: DeletePartInventoryModel, updated_by: int | None = None
    ) -> None:
        id_list = delete_part_inventory.ids.split(',') if delete_part_inventory.ids else []
        if not id_list:
            return
        part_inventory_ids = [int(item) for item in id_list]
        await PartInventoryDao.delete_part_inventory_dao(db, part_inventory_ids, updated_by)
        await db.commit()
