from datetime import datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.outsource_batch_dao import OutsourceBatchDao, OutsourceBatchItemDao
from module_admin.entity.do.outsource_batch_do import OutsourceBatch
from module_admin.entity.do.outsource_order_do import OutsourceOrder
from module_admin.entity.vo.outsource_batch_vo import (
    DeleteOutsourceBatchItemModel,
    DeleteOutsourceBatchModel,
    OutsourceBatchAddItemsModel,
    OutsourceBatchItemModel,
    OutsourceBatchItemPageQueryModel,
    OutsourceBatchModel,
    OutsourceBatchPageQueryModel,
)
from module_admin.service.bom_service import BomService
from module_admin.service.outsource_order_service import OutsourceOrderService
from utils.common_util import CamelCaseUtil


class OutsourceBatchService:
    """
    委外批次服务层
    """

    @staticmethod
    def _normalize_scope(value: str | None) -> str:
        scope = str(value or '').strip().lower()
        if scope not in {'part', 'operation'}:
            raise ServiceException(message='委外范围仅支持零件委外或工序委外')
        return scope

    @staticmethod
    def _normalize_order_scope(order: OutsourceOrder) -> str:
        scope = str(getattr(order, 'outsource_scope', '') or '').strip().lower()
        if scope == 'operation':
            return 'operation'
        return 'part'

    @staticmethod
    def _can_maintain_batch_items(batch: OutsourceBatch) -> bool:
        return int(getattr(batch, 'status', 0) or 0) in {0, 1}

    @staticmethod
    def _to_decimal(value) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @classmethod
    async def generate_batch_no(cls, db: AsyncSession) -> str:
        await OutsourceBatchDao.ensure_schema(db)
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'WWB{today}'
        result = await db.execute(
            text("SELECT batch_no FROM outsource_batch WHERE batch_no LIKE :prefix ORDER BY batch_no DESC LIMIT 1"),
            {'prefix': f'{prefix}%'},
        )
        last_no = result.scalar()
        if last_no:
            try:
                seq = int(str(last_no)[-4:]) + 1
            except ValueError:
                seq = 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def get_outsource_batch_list_services(
        cls, db: AsyncSession, query_object: OutsourceBatchPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OutsourceBatchModel]:
        result = await OutsourceBatchDao.get_outsource_batch_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [OutsourceBatchModel.model_validate(row) for row in result.rows]
            return result
        return [OutsourceBatchModel.model_validate(row) for row in result]

    @classmethod
    async def get_outsource_batch_detail_services(cls, db: AsyncSession, batch_id: int) -> OutsourceBatchModel | None:
        batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
        return OutsourceBatchModel.model_validate(batch) if batch else None

    @classmethod
    async def add_outsource_batch_services(
        cls, db: AsyncSession, batch: OutsourceBatchModel, created_by: int
    ) -> OutsourceBatch:
        batch.outsource_scope = cls._normalize_scope(batch.outsource_scope)
        batch.created_by = created_by
        batch.created_at = batch.created_at or datetime.now()
        batch.status = 0 if batch.status is None else batch.status
        if not str(batch.batch_no or '').strip():
            batch.batch_no = await cls.generate_batch_no(db)
        elif await OutsourceBatchDao.get_outsource_batch_by_no(db, batch.batch_no):
            raise ServiceException(message=f'委外批次号[{batch.batch_no}]已存在')
        result = await OutsourceBatchDao.add_outsource_batch_dao(db, batch)
        await db.commit()
        return result

    @classmethod
    async def edit_outsource_batch_services(
        cls, db: AsyncSession, batch: OutsourceBatchModel, updated_by: int
    ) -> None:
        if batch.id is None:
            raise ServiceException(message='委外批次ID不能为空')
        existing_batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch.id)
        if not existing_batch:
            raise ServiceException(message='委外批次不存在')
        if int(existing_batch.status or 0) != 0:
            raise ServiceException(message='只有草稿状态的委外批次允许修改')
        payload = batch.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        if 'outsource_scope' in payload:
            payload['outsource_scope'] = cls._normalize_scope(payload.get('outsource_scope'))
        payload['updated_by'] = updated_by
        payload['updated_at'] = datetime.now()
        await OutsourceBatchDao.edit_outsource_batch_dao(db, payload)
        await db.commit()

    @classmethod
    async def delete_outsource_batch_services(
        cls, db: AsyncSession, delete_batch: DeleteOutsourceBatchModel, updated_by: int
    ) -> None:
        batch_ids = [int(item) for item in delete_batch.ids.split(',') if str(item).strip().isdigit()]
        if not batch_ids:
            raise ServiceException(message='请选择需要删除的委外批次')
        await OutsourceBatchDao.delete_outsource_batch_dao(db, batch_ids, updated_by)
        await db.commit()

    @classmethod
    async def get_outsource_batch_item_list_services(
        cls, db: AsyncSession, query_object: OutsourceBatchItemPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OutsourceBatchItemModel]:
        result = await OutsourceBatchItemDao.get_outsource_batch_item_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [OutsourceBatchItemModel.model_validate(row) for row in result.rows]
            return result
        return [OutsourceBatchItemModel.model_validate(row) for row in result]

    @classmethod
    def _validate_order_for_batch(cls, batch: OutsourceBatch, order: OutsourceOrder) -> None:
        batch_scope = cls._normalize_scope(batch.outsource_scope)
        order_scope = cls._normalize_order_scope(order)
        if order_scope != batch_scope:
            raise ServiceException(message=f'委外单[{order.order_no}]委外范围与批次不一致')
        if batch_scope == 'part':
            if batch.mold_id is not None and order.mold_id is not None and int(batch.mold_id) != int(order.mold_id):
                raise ServiceException(message=f'委外单[{order.order_no}]模具与批次不一致')
            if str(batch.mold_no or '').strip() and str(order.mold_no or '').strip() and batch.mold_no != order.mold_no:
                raise ServiceException(message=f'委外单[{order.order_no}]模具与批次不一致')

    @classmethod
    def _build_item_model(
        cls,
        *,
        batch: OutsourceBatch,
        order: OutsourceOrder,
        sort_no: int,
        created_by: int,
    ) -> OutsourceBatchItemModel:
        return OutsourceBatchItemModel(
            batch_id=batch.id,
            batch_no=batch.batch_no,
            outsource_order_id=order.id,
            order_no=order.order_no,
            source_no=order.source_no,
            project_id=order.project_id,
            project_no=order.project_no,
            mold_id=order.mold_id,
            mold_no=order.mold_no,
            part_id=order.part_id,
            part_no=order.part_no,
            part_name=order.part_name,
            material=order.material,
            length=order.length,
            width=order.width,
            height=order.height,
            theoretical_weight=order.theoretical_weight,
            heat_treatment=order.heat_treatment,
            process_id=order.process_id,
            process_name=order.process_name,
            operation_id=order.operation_id,
            operation_name=order.operation_name,
            outsource_scope=cls._normalize_order_scope(order),
            supplier_id=order.supplier_id,
            supplier_name=order.supplier_name,
            quantity=order.quantity,
            unit_price=order.unit_price,
            accounting_unit_price=order.accounting_unit_price,
            accounting_heat_treatment_fee=order.accounting_heat_treatment_fee,
            accounting_process=order.accounting_process,
            accounting_processing_fee=order.accounting_processing_fee,
            total_amount=order.total_amount,
            request_line_remark=order.request_line_remark,
            required_ship_date=order.required_ship_date,
            required_receive_date=order.required_receive_date,
            sort_no=sort_no,
            created_by=created_by,
            created_at=datetime.now(),
        )

    @classmethod
    @staticmethod
    def _parse_id_list(value: str | None) -> list[int]:
        ids: list[int] = []
        for item in str(value or '').split(','):
            text = item.strip()
            if text.isdigit():
                ids.append(int(text))
        return list(dict.fromkeys(ids))

    @classmethod
    async def export_outsource_batch_services(
        cls,
        db: AsyncSession,
        batch_id: int,
        updated_by: int,
        batch_ids: str | None = None,
        operation_no: str | None = None,
    ) -> bytes:
        batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
        if not batch:
            raise ServiceException(message='委外批次不存在')
        outsource_scope = cls._normalize_scope(batch.outsource_scope)
        if outsource_scope == 'part':
            export_rows = await OutsourceBatchItemDao.get_export_part_mold_item_rows(db, batch)
        elif str(operation_no or '').strip():
            selected_batch_ids = cls._parse_id_list(batch_ids) or [batch_id]
            export_rows = await OutsourceBatchItemDao.get_export_operation_item_rows(
                db, selected_batch_ids, str(operation_no or '').strip()
            )
        else:
            export_rows = await OutsourceBatchItemDao.get_export_item_rows(db, batch_id)
        if not export_rows:
            raise ServiceException(message='当前委外批次暂无可导出的明细')
        batch_info = CamelCaseUtil.transform_result(batch)
        batch_info['outsourceScope'] = outsource_scope
        if outsource_scope == 'operation' and str(operation_no or '').strip():
            batch_info['operationNo'] = str(operation_no or '').strip().upper()
        batch_numbers = [str(row.get('batchNo')) for row in export_rows if row.get('batchNo')]
        mold_numbers = [str(row.get('moldNo')) for row in export_rows if row.get('moldNo')]
        if batch_numbers:
            batch_info['batchNo'] = '、'.join(dict.fromkeys(batch_numbers))
        if mold_numbers:
            batch_info['moldNo'] = '、'.join(dict.fromkeys(mold_numbers))
        export_result = await OutsourceOrderService.export_outsource_purchase_by_batch_services(batch_info, export_rows)
        export_result = await BomService.append_related_bom_sheet_services(db, export_result, export_rows)
        exported_batch_ids = sorted({int(row['batchId']) for row in export_rows if row.get('batchId')})
        await OutsourceBatchDao.mark_batches_exported(db, exported_batch_ids or [batch_id], updated_by)
        await db.commit()
        return export_result

    @classmethod
    async def send_outsource_batch_services(cls, db: AsyncSession, batch_id: int, updated_by: int) -> None:
        batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
        if not batch:
            raise ServiceException(message='委外批次不存在')
        if int(batch.status or 0) != 1:
            raise ServiceException(message='只有已导出的委外批次允许发外')
        await OutsourceBatchDao.update_batch_status(db, batch_id, 2, updated_by)
        await db.commit()

    @classmethod
    async def complete_outsource_batch_services(cls, db: AsyncSession, batch_id: int, updated_by: int) -> None:
        batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
        if not batch:
            raise ServiceException(message='委外批次不存在')
        if int(batch.status or 0) != 2:
            raise ServiceException(message='只有已发外的委外批次允许完成')
        await OutsourceBatchDao.update_batch_status(db, batch_id, 3, updated_by)
        await db.commit()

    @classmethod
    async def cancel_outsource_batch_services(cls, db: AsyncSession, batch_id: int, updated_by: int) -> None:
        batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
        if not batch:
            raise ServiceException(message='委外批次不存在')
        if int(batch.status or 0) in {3, 4}:
            raise ServiceException(message='已完成或已作废的委外批次不允许作废')
        await OutsourceBatchDao.update_batch_status(db, batch_id, 4, updated_by)
        await db.commit()

    @classmethod
    async def add_outsource_batch_items_services(
        cls, db: AsyncSession, batch_id: int, add_items: OutsourceBatchAddItemsModel, created_by: int
    ) -> None:
        batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
        if not batch:
            raise ServiceException(message='委外批次不存在')
        if not cls._can_maintain_batch_items(batch):
            raise ServiceException(message='只有草稿或已导出状态的委外批次允许维护明细')
        order_ids = list(dict.fromkeys(int(item) for item in add_items.outsource_order_ids if item))
        if not order_ids:
            raise ServiceException(message='请选择需要加入批次的委外明细')
        orders = await OutsourceBatchItemDao.get_outsource_orders_by_ids(db, order_ids)
        order_map = {int(order.id): order for order in orders}
        missing_ids = [order_id for order_id in order_ids if order_id not in order_map]
        if missing_ids:
            raise ServiceException(message=f'以下委外明细不存在或已删除：{",".join(map(str, missing_ids))}')
        sort_no = await OutsourceBatchItemDao.get_max_sort_no(db, batch_id)
        for order_id in order_ids:
            order = order_map[order_id]
            cls._validate_order_for_batch(batch, order)
            sort_no += 10
            item = cls._build_item_model(batch=batch, order=order, sort_no=sort_no, created_by=created_by)
            await OutsourceBatchItemDao.add_outsource_batch_item_dao(db, item)
        await OutsourceBatchDao.refresh_batch_summary(db, batch_id)
        await db.commit()

    @classmethod
    async def delete_outsource_batch_items_services(
        cls, db: AsyncSession, delete_items: DeleteOutsourceBatchItemModel, updated_by: int
    ) -> None:
        item_ids = [int(item) for item in delete_items.ids.split(',') if str(item).strip().isdigit()]
        if not item_ids:
            raise ServiceException(message='请选择需要移除的委外批次明细')
        batch_ids = await OutsourceBatchItemDao.get_batch_ids_by_item_ids(db, item_ids)
        for batch_id in batch_ids:
            batch = await OutsourceBatchDao.get_outsource_batch_by_id(db, batch_id)
            if batch and not cls._can_maintain_batch_items(batch):
                raise ServiceException(message='只有草稿或已导出状态的委外批次允许维护明细')
        affected_batch_ids = await OutsourceBatchItemDao.delete_outsource_batch_item_dao(db, item_ids, updated_by)
        for batch_id in affected_batch_ids:
            await OutsourceBatchDao.refresh_batch_summary(db, batch_id)
        await db.commit()
