from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.part_inventory_flow_dao import PartInventoryFlowDao
from module_admin.entity.vo.workshop_virtual_library_vo import (
    WorkshopVirtualFlowModel,
    WorkshopVirtualFlowQueryModel,
    WorkshopVirtualInboundModel,
    WorkshopVirtualInventoryModel,
    WorkshopVirtualInventoryQueryModel,
    WorkshopVirtualOutboundModel,
)


class WorkshopVirtualLibraryService:
    STATUS_LABELS = {
        'available': '可用',
        'depleted': '已耗尽',
        'locked': '锁定',
    }
    BUSINESS_TYPE_LABELS = {
        'virtual_inbound': '工序完工入临时库',
        'virtual_outbound': '下道工序开工出临时库',
        'virtual_to_semi_finished': '临时库转半成品库',
        'semi_finished_to_production': '半成品转临时库',
    }

    @classmethod
    def _to_decimal(cls, value: Any) -> Decimal:
        return Decimal(str(value if value is not None else 0))

    @classmethod
    def _clean_text(cls, value: Any) -> str:
        return str(value or '').strip()

    @classmethod
    def _numeric_id_or_none(cls, value: Any) -> int | None:
        text_value = cls._clean_text(value)
        return int(text_value) if text_value.isdigit() else None

    @classmethod
    def _event_time(cls, value: datetime | None) -> datetime:
        return value or datetime.now()

    @classmethod
    async def _generate_inventory_no(cls, db: AsyncSession) -> str:
        prefix = f'TMP{datetime.now():%Y%m%d}'
        latest_no = (
            await db.execute(
                text(
                    """
                    SELECT inventory_no
                    FROM virtual_inventory
                    WHERE inventory_no LIKE :prefix
                    ORDER BY inventory_no DESC
                    LIMIT 1
                    """
                ),
                {'prefix': f'{prefix}%'},
            )
        ).scalar_one_or_none()
        if not latest_no:
            return f'{prefix}0001'
        try:
            sequence = int(str(latest_no).replace(prefix, '') or '0') + 1
        except ValueError:
            sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def _generate_flow_no(cls, db: AsyncSession) -> str:
        prefix = f'PIF{datetime.now():%Y%m%d}'
        latest_no = await PartInventoryFlowDao.get_latest_flow_no_by_prefix(db, prefix)
        if not latest_no:
            return f'{prefix}0001'
        try:
            sequence = int(str(latest_no).replace(prefix, '') or '0') + 1
        except ValueError:
            sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    def _row_to_inventory_model(cls, row: dict[str, Any]) -> WorkshopVirtualInventoryModel:
        payload = dict(row)
        for key in ['quantity', 'original_quantity', 'available_quantity']:
            if payload.get(key) is not None:
                payload[key] = float(payload[key])
        payload['status_label'] = cls.STATUS_LABELS.get(str(payload.get('status') or ''), payload.get('status'))
        return WorkshopVirtualInventoryModel.model_validate(payload)

    @classmethod
    def _row_to_flow_model(cls, row: dict[str, Any]) -> WorkshopVirtualFlowModel:
        payload = dict(row)
        for key in ['quantity', 'before_quantity', 'after_quantity']:
            if payload.get(key) is not None:
                payload[key] = float(payload[key])
        business_type = str(payload.get('business_type') or '')
        payload['business_type_label'] = cls.BUSINESS_TYPE_LABELS.get(business_type, business_type)
        return WorkshopVirtualFlowModel.model_validate(payload)

    @classmethod
    def _validate_source_system(cls, source_system: str | None) -> str:
        source = cls._clean_text(source_system)
        if source != 'mold-scheduling':
            raise ServiceException(message='sourceSystem必须是mold-scheduling')
        return source

    @classmethod
    async def inbound_services(
        cls, db: AsyncSession, request: WorkshopVirtualInboundModel, created_by: int | None = None
    ) -> dict:
        source_system = cls._validate_source_system(request.source_system)
        biz_event_id = cls._clean_text(request.biz_event_id)
        work_order_no = cls._clean_text(request.work_order_no)
        part_no = cls._clean_text(request.part_no)
        operation_id = cls._clean_text(request.operation_id)
        quantity = cls._to_decimal(request.quantity)
        if not biz_event_id:
            raise ServiceException(message='bizEventId不能为空')
        if not work_order_no:
            raise ServiceException(message='workOrderNo不能为空')
        if not part_no:
            raise ServiceException(message='partNo不能为空')
        if not operation_id:
            raise ServiceException(message='operationId不能为空')
        if quantity <= 0:
            raise ServiceException(message='入临时库数量必须大于0')

        existing = (
            await db.execute(
                text(
                    """
                    SELECT *
                    FROM virtual_inventory
                    WHERE source_system = :source_system
                      AND biz_event_id = :biz_event_id
                    LIMIT 1
                    """
                ),
                {'source_system': source_system, 'biz_event_id': biz_event_id},
            )
        ).mappings().first()
        if existing:
            return {
                'processed': True,
                'duplicate': True,
                'inventoryId': existing.get('id'),
                'inventoryNo': existing.get('inventory_no'),
                'quantity': float(existing.get('quantity') or 0),
                'availableQuantity': float(existing.get('available_quantity') or existing.get('quantity') or 0),
                'bizEventId': biz_event_id,
            }

        event_time = cls._event_time(request.event_time)
        inventory_no = await cls._generate_inventory_no(db)
        result = await db.execute(
            text(
                """
                INSERT INTO virtual_inventory (
                    inventory_no, work_order_no,
                    quantity, original_quantity, available_quantity,
                    mold_id, mold_no, part_no, part_name,
                    operation_id, operation_no, operation_name,
                    equipment_id, equipment_code, equipment_name,
                    batch_no, callback_ref, source_system, biz_event_id,
                    source_operation_id, source_operation_name,
                    operation_snapshot_json, inbound_time, status, remark, created_at
                )
                VALUES (
                    :inventory_no, :work_order_no,
                    :quantity, :quantity, :quantity,
                    :mold_id, :mold_no, :part_no, :part_name,
                    :operation_id, :operation_no, :operation_name,
                    :equipment_id, :equipment_code, :equipment_name,
                    :batch_no, :callback_ref, :source_system, :biz_event_id,
                    :operation_id, :operation_name,
                    CAST(:operation_snapshot_json AS jsonb), :event_time, 'available', :remark, now()
                )
                RETURNING id
                """
            ),
            {
                'inventory_no': inventory_no,
                'work_order_no': work_order_no,
                'quantity': quantity,
                'mold_id': request.mold_id,
                'mold_no': cls._clean_text(request.mold_no) or None,
                'part_no': part_no,
                'part_name': cls._clean_text(request.part_name) or part_no,
                'operation_id': operation_id,
                'operation_no': cls._clean_text(request.operation_no) or None,
                'operation_name': cls._clean_text(request.operation_name) or None,
                'equipment_id': request.equipment_id,
                'equipment_code': cls._clean_text(request.equipment_code) or None,
                'equipment_name': cls._clean_text(request.equipment_name) or None,
                'batch_no': cls._clean_text(request.batch_no) or f'{work_order_no}-{operation_id}',
                'callback_ref': cls._clean_text(request.callback_ref) or biz_event_id,
                'source_system': source_system,
                'biz_event_id': biz_event_id,
                'operation_snapshot_json': __import__('json').dumps(request.model_dump(mode='json', by_alias=True)),
                'event_time': event_time,
                'remark': cls._clean_text(request.remark) or None,
            },
        )
        inventory_id = result.scalar()
        flow_no = await cls._generate_flow_no(db)
        await PartInventoryFlowDao.add(
            db,
            {
                'flow_no': flow_no,
                'flow_type': 'inbound',
                'business_type': 'virtual_inbound',
                'source_event_key': f'{source_system}:{biz_event_id}:virtual_inbound',
                'callback_ref': cls._clean_text(request.callback_ref) or biz_event_id,
                'inventory_type': 'virtual',
                'inventory_id': inventory_id,
                'inventory_no': inventory_no,
                'part_no': part_no,
                'part_name': cls._clean_text(request.part_name) or part_no,
                'quantity': quantity,
                'before_quantity': Decimal('0'),
                'after_quantity': quantity,
                'source_system': source_system,
                'source_order_no': work_order_no,
                'source_operation_id': operation_id,
                'source_operation_name': cls._clean_text(request.operation_name) or None,
                'operation_snapshot_json': request.model_dump(mode='json', by_alias=True),
                'remark': 'workshop virtual inbound',
                'created_by': created_by,
                'created_at': event_time,
            },
        )
        await db.commit()
        return {
            'processed': True,
            'duplicate': False,
            'inventoryId': inventory_id,
            'inventoryNo': inventory_no,
            'inventoryType': 'virtual',
            'quantity': float(quantity),
            'availableQuantity': float(quantity),
            'flowNo': flow_no,
            'bizEventId': biz_event_id,
        }

    @classmethod
    async def outbound_services(
        cls, db: AsyncSession, request: WorkshopVirtualOutboundModel, created_by: int | None = None
    ) -> dict:
        source_system = cls._validate_source_system(request.source_system)
        biz_event_id = cls._clean_text(request.biz_event_id)
        work_order_no = cls._clean_text(request.work_order_no)
        part_no = cls._clean_text(request.part_no)
        source_operation_id = cls._clean_text(request.source_operation_id)
        target_operation_id = cls._clean_text(request.target_operation_id)
        quantity = cls._to_decimal(request.quantity)
        if not biz_event_id:
            raise ServiceException(message='bizEventId不能为空')
        if not work_order_no:
            raise ServiceException(message='workOrderNo不能为空')
        if not part_no:
            raise ServiceException(message='partNo不能为空')
        if not source_operation_id:
            raise ServiceException(message='sourceOperationId不能为空')
        if not target_operation_id:
            raise ServiceException(message='targetOperationId不能为空')
        if quantity <= 0:
            raise ServiceException(message='出临时库数量必须大于0')

        event_key = f'{source_system}:{biz_event_id}:virtual_outbound'
        existing_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
        if existing_flow:
            return {
                'processed': True,
                'duplicate': True,
                'inventoryId': existing_flow.inventory_id,
                'inventoryNo': existing_flow.inventory_no,
                'inventoryType': 'virtual',
                'quantity': float(existing_flow.quantity or 0),
                'flowNo': existing_flow.flow_no,
                'bizEventId': biz_event_id,
            }

        rows = (
            await db.execute(
                text(
                    """
                    SELECT *
                    FROM virtual_inventory
                    WHERE source_system = :source_system
                      AND work_order_no = :work_order_no
                      AND part_no = :part_no
                      AND COALESCE(available_quantity, quantity, 0) > 0
                      AND COALESCE(status, 'available') <> 'depleted'
                      AND (
                            operation_id::text = :source_operation_id
                         OR source_operation_id = :source_operation_id
                      )
                    ORDER BY inbound_time NULLS FIRST, id
                    FOR UPDATE
                    """
                ),
                {
                    'source_system': source_system,
                    'work_order_no': work_order_no,
                    'part_no': part_no,
                    'source_operation_id': source_operation_id,
                },
            )
        ).mappings().all()
        if not rows:
            raise ServiceException(message='来源临时库库存不存在')

        total_available = sum(cls._to_decimal(row.get('available_quantity') or row.get('quantity')) for row in rows)
        if total_available < quantity:
            raise ServiceException(message=f'上一工序临时库库存不足，可用{total_available}，需要{quantity}')

        remaining = quantity
        consumed = []
        for row in rows:
            if remaining <= 0:
                break
            before = cls._to_decimal(row.get('available_quantity') or row.get('quantity'))
            consume = min(before, remaining)
            after = before - consume
            await db.execute(
                text(
                    """
                    UPDATE virtual_inventory
                    SET available_quantity = :after,
                        quantity = :after,
                        last_outbound_time = :event_time,
                        target_operation_id = :target_operation_id,
                        target_operation_name = :target_operation_name,
                        status = CASE WHEN CAST(:after AS numeric) <= 0 THEN 'depleted' ELSE status END
                    WHERE id = :id
                    """
                ),
                {
                    'after': after,
                    'event_time': cls._event_time(request.event_time),
                    'target_operation_id': target_operation_id,
                    'target_operation_name': cls._clean_text(request.target_operation_name) or None,
                    'id': row.get('id'),
                },
            )
            consumed.append(
                {
                    'inventoryId': row.get('id'),
                    'inventoryNo': row.get('inventory_no'),
                    'quantity': float(consume),
                    'beforeQuantity': float(before),
                    'afterQuantity': float(after),
                }
            )
            remaining -= consume

        first = rows[0]
        event_time = cls._event_time(request.event_time)
        flow_no = await cls._generate_flow_no(db)
        await PartInventoryFlowDao.add(
            db,
            {
                'flow_no': flow_no,
                'flow_type': 'outbound',
                'business_type': 'virtual_outbound',
                'source_event_key': event_key,
                'callback_ref': cls._clean_text(request.callback_ref) or biz_event_id,
                'inventory_type': 'virtual',
                'inventory_id': first.get('id'),
                'inventory_no': first.get('inventory_no'),
                'part_no': part_no,
                'part_name': cls._clean_text(request.part_name) or first.get('part_name'),
                'quantity': quantity,
                'before_quantity': total_available,
                'after_quantity': total_available - quantity,
                'source_system': source_system,
                'source_order_no': work_order_no,
                'source_operation_id': source_operation_id,
                'source_operation_name': cls._clean_text(request.source_operation_name) or first.get('operation_name'),
                'target_operation_id': target_operation_id,
                'target_operation_name': cls._clean_text(request.target_operation_name) or None,
                'operation_snapshot_json': {
                    **request.model_dump(mode='json', by_alias=True),
                    'consumedInventories': consumed,
                },
                'remark': 'workshop virtual outbound',
                'created_by': created_by,
                'created_at': event_time,
            },
        )
        await db.commit()
        return {
            'processed': True,
            'duplicate': False,
            'inventoryId': first.get('id'),
            'inventoryNo': first.get('inventory_no'),
            'inventoryType': 'virtual',
            'quantity': float(quantity),
            'flowNo': flow_no,
            'bizEventId': biz_event_id,
            'consumedInventories': consumed,
        }

    @classmethod
    async def list_inventory_services(
        cls, db: AsyncSession, query: WorkshopVirtualInventoryQueryModel, is_page: bool = True
    ) -> PageModel[WorkshopVirtualInventoryModel] | list[WorkshopVirtualInventoryModel]:
        conditions = ['1 = 1']
        params: dict[str, Any] = {}
        like_fields = {
            'inventory_no': query.inventory_no,
            'work_order_no': query.work_order_no,
            'mold_no': query.mold_no,
            'part_no': query.part_no,
            'equipment_code': query.equipment_code,
            'callback_ref': query.callback_ref,
            'biz_event_id': query.biz_event_id,
        }
        for field, value in like_fields.items():
            if cls._clean_text(value):
                conditions.append(f'{field} LIKE :{field}')
                params[field] = f'%{cls._clean_text(value)}%'
        if cls._clean_text(query.operation_id):
            conditions.append('(operation_id::text = :operation_id OR source_operation_id = :operation_id OR target_operation_id = :operation_id)')
            params['operation_id'] = cls._clean_text(query.operation_id)
        if cls._clean_text(query.source_operation_id):
            conditions.append('source_operation_id = :source_operation_id')
            params['source_operation_id'] = cls._clean_text(query.source_operation_id)
        if cls._clean_text(query.target_operation_id):
            conditions.append('target_operation_id = :target_operation_id')
            params['target_operation_id'] = cls._clean_text(query.target_operation_id)
        if cls._clean_text(query.status):
            conditions.append('status = :status')
            params['status'] = cls._clean_text(query.status)
        if query.begin_time:
            conditions.append('created_at >= :begin_time')
            params['begin_time'] = query.begin_time
        if query.end_time:
            conditions.append('created_at <= :end_time')
            params['end_time'] = query.end_time

        where_sql = ' AND '.join(conditions)
        total = (
            await db.execute(text(f'SELECT COUNT(1) FROM virtual_inventory WHERE {where_sql}'), params)
        ).scalar() or 0
        params['limit'] = query.page_size
        params['offset'] = max(query.page_num - 1, 0) * query.page_size
        rows = (
            await db.execute(
                text(
                    f"""
                    SELECT *
                    FROM virtual_inventory
                    WHERE {where_sql}
                    ORDER BY id DESC
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings().all()
        models = [cls._row_to_inventory_model(dict(row)) for row in rows]
        if not is_page:
            return models
        return PageModel(
            rows=models,
            pageNum=query.page_num,
            pageSize=query.page_size,
            total=int(total),
            hasNext=query.page_num * query.page_size < int(total),
        )

    @classmethod
    async def list_flow_services(
        cls, db: AsyncSession, query: WorkshopVirtualFlowQueryModel, is_page: bool = True
    ) -> PageModel[WorkshopVirtualFlowModel] | list[WorkshopVirtualFlowModel]:
        conditions = [
            "business_type IN ('virtual_inbound', 'virtual_outbound', 'virtual_to_semi_finished', 'semi_finished_to_production')"
        ]
        params: dict[str, Any] = {}
        if query.inventory_id is not None:
            conditions.append('(inventory_id = :inventory_id OR source_inventory_id = :inventory_id OR target_inventory_id = :inventory_id)')
            params['inventory_id'] = query.inventory_id
        if cls._clean_text(query.inventory_no):
            conditions.append('(inventory_no = :inventory_no OR source_inventory_no = :inventory_no OR target_inventory_no = :inventory_no)')
            params['inventory_no'] = cls._clean_text(query.inventory_no)
        if cls._clean_text(query.callback_ref):
            conditions.append('callback_ref = :callback_ref')
            params['callback_ref'] = cls._clean_text(query.callback_ref)
        if cls._clean_text(query.business_type):
            conditions.append('business_type = :business_type')
            params['business_type'] = cls._clean_text(query.business_type)

        where_sql = ' AND '.join(conditions)
        total = (
            await db.execute(text(f'SELECT COUNT(1) FROM part_inventory_flow WHERE {where_sql}'), params)
        ).scalar() or 0
        params['limit'] = query.page_size
        params['offset'] = max(query.page_num - 1, 0) * query.page_size
        rows = (
            await db.execute(
                text(
                    f"""
                    SELECT *
                    FROM part_inventory_flow
                    WHERE {where_sql}
                    ORDER BY id DESC
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        ).mappings().all()
        models = [cls._row_to_flow_model(dict(row)) for row in rows]
        if not is_page:
            return models
        return PageModel(
            rows=models,
            pageNum=query.page_num,
            pageSize=query.page_size,
            total=int(total),
            hasNext=query.page_num * query.page_size < int(total),
        )

    @classmethod
    async def delete_inventory_services(cls, db: AsyncSession, ids: str) -> int:
        inventory_ids = [int(item) for item in str(ids or '').split(',') if item.strip().isdigit()]
        if not inventory_ids:
            raise ServiceException(message='请选择需要删除的临时库记录')

        rows = (
            await db.execute(
                text(
                    """
                    SELECT id, inventory_no
                    FROM virtual_inventory
                    WHERE id = ANY(:ids)
                    """
                ),
                {'ids': inventory_ids},
            )
        ).mappings().all()
        if not rows:
            raise ServiceException(message='临时库记录不存在')

        existing_ids = [int(row.get('id')) for row in rows]
        inventory_nos = [cls._clean_text(row.get('inventory_no')) for row in rows if cls._clean_text(row.get('inventory_no'))]

        await db.execute(
            text(
                """
                DELETE FROM part_inventory_flow
                WHERE inventory_type = 'virtual'
                  AND (
                        inventory_id = ANY(:ids)
                     OR source_inventory_id = ANY(:ids)
                     OR target_inventory_id = ANY(:ids)
                     OR inventory_no = ANY(:inventory_nos)
                     OR source_inventory_no = ANY(:inventory_nos)
                     OR target_inventory_no = ANY(:inventory_nos)
                  )
                """
            ),
            {'ids': existing_ids, 'inventory_nos': inventory_nos},
        )
        await db.execute(
            text(
                """
                DELETE FROM virtual_inventory
                WHERE id = ANY(:ids)
                """
            ),
            {'ids': existing_ids},
        )
        await db.commit()
        return len(existing_ids)
