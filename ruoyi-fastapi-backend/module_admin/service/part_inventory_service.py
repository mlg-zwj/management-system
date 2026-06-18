from datetime import datetime
from decimal import Decimal
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from config.env import SchedulingExternalConfig
from exceptions.exception import ServiceException
from module_admin.dao.part_inventory_dao import PartInventoryDao
from module_admin.dao.part_inventory_flow_dao import PartInventoryFlowDao
from module_admin.dao.part_inventory_outbound_dao import PartInventoryOutboundDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.warehouse_dao import WarehouseDao
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.do.part_inventory_flow_do import PartInventoryFlow
from module_admin.entity.do.part_inventory_outbound_do import PartInventoryOutbound, PartInventoryOutboundItem
from module_admin.entity.vo.part_inventory_vo import (
    DeletePartInventoryModel,
    OutsourceCompleteInboundModel,
    OutsourceOutboundTaskModel,
    OutsourceStartModel,
    PartInventoryModel,
    PartInventoryOutboundItemModel,
    PartInventoryOutboundModel,
    PartInventoryOutboundPageQueryModel,
    ProductionFinishedInboundModel,
    SemiFinishedStartProductionModel,
    PartInventoryPageQueryModel,
)
from module_admin.service.scheduling_callback_service import SchedulingCallbackService, SchedulingCallbackStatus


class PartInventoryService:
    """Part inventory service layer."""

    INVENTORY_TYPE_LABELS = {
        'semi_finished': '半成品',
        'finished': '成品',
    }
    QUALITY_STATUS_LABELS = {
        'pending_quality': '待质检',
        'qualified': '合格',
        'unqualified': '不合格',
    }
    INVENTORY_STATUS_LABELS = {
        'available': '可用',
        'locked': '锁定',
        'waiting_full_return': '等待全部回齐',
        'depleted': '已扣完',
        'quality_hold': '质量锁定',
    }
    SOURCE_TYPE_LABELS = {
        'outsource': '委外入库',
        'outsource_start': '委外开始',
        'outsource_inbound': '委外回库',
        'production': '自制入库',
        'manual': '手工调整',
    }

    VALID_INVENTORY_TYPES = set(INVENTORY_TYPE_LABELS.keys())
    VALID_QUALITY_STATUSES = set(QUALITY_STATUS_LABELS.keys())
    VALID_INVENTORY_STATUSES = set(INVENTORY_STATUS_LABELS.keys())
    VALID_SOURCE_TYPES = set(SOURCE_TYPE_LABELS.keys())

    @classmethod
    def _to_decimal(cls, value: Any) -> Decimal:
        return Decimal(str(value if value is not None else 0))

    @classmethod
    def _clean_text(cls, value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _completed_text(cls, operations: list[dict[str, Any]] | dict[str, Any] | None) -> str | None:
        if not operations:
            return None
        if isinstance(operations, dict):
            operations = [operations]
        names = []
        for item in operations:
            name = item.get('operationName') or item.get('operation_name') or item.get('name') or item.get('operationCode')
            if name:
                names.append(str(name))
        return '、'.join(names) if names else None

    @classmethod
    def _next_operation(cls, pending_operations: list[dict[str, Any]] | None) -> dict[str, Any] | None:
        if not pending_operations:
            return None
        return sorted(pending_operations, key=lambda item: item.get('sequence') or item.get('seq') or 0)[0]

    @classmethod
    def _enrich_part_inventory_model(cls, row: PartInventory | PartInventoryModel) -> PartInventoryModel:
        model = row if isinstance(row, PartInventoryModel) else PartInventoryModel.model_validate(row, from_attributes=True)
        inventory_type = str(model.inventory_type or '').strip()
        quality_status = str(model.quality_status or model.status or '').strip()
        inventory_status = str(model.inventory_status or '').strip()
        source_type = str(model.source_type or '').strip()
        model.inventory_type_label = cls.INVENTORY_TYPE_LABELS.get(inventory_type, inventory_type or '-')
        model.status_label = cls.QUALITY_STATUS_LABELS.get(str(model.status or '').strip(), model.status or '-')
        model.quality_status_label = cls.QUALITY_STATUS_LABELS.get(quality_status, quality_status or '-')
        model.inventory_status_label = cls.INVENTORY_STATUS_LABELS.get(inventory_status, inventory_status or '-')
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
    def _normalize_part_inventory(cls, part_inventory: PartInventoryModel, *, is_create: bool) -> None:
        part_inventory.inventory_no = cls._clean_text(part_inventory.inventory_no)
        part_inventory.inventory_type = cls._clean_text(part_inventory.inventory_type)
        part_inventory.source_type = cls._clean_text(part_inventory.source_type) or 'manual'
        part_inventory.status = cls._clean_text(part_inventory.status)
        part_inventory.quality_status = cls._clean_text(part_inventory.quality_status) or part_inventory.status
        if not part_inventory.quality_status:
            part_inventory.quality_status = 'qualified' if part_inventory.source_type == 'production' else 'pending_quality'
        part_inventory.status = part_inventory.quality_status
        part_inventory.inventory_status = cls._clean_text(part_inventory.inventory_status)
        if not part_inventory.inventory_status:
            part_inventory.inventory_status = 'available' if part_inventory.quality_status == 'qualified' else 'locked'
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
        part_inventory.source_order_no = cls._clean_text(part_inventory.source_order_no) or None
        part_inventory.callback_ref = cls._clean_text(part_inventory.callback_ref) or None
        part_inventory.remark = cls._clean_text(part_inventory.remark) or None

        if part_inventory.inventory_type not in cls.VALID_INVENTORY_TYPES:
            raise ServiceException(message='库存类别必须是半成品或成品')
        if part_inventory.quality_status not in cls.VALID_QUALITY_STATUSES:
            raise ServiceException(message='质检状态不正确')
        if part_inventory.inventory_status not in cls.VALID_INVENTORY_STATUSES:
            raise ServiceException(message='库存状态不正确')
        if part_inventory.source_type not in cls.VALID_SOURCE_TYPES:
            raise ServiceException(message='库存来源不正确')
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
            part_inventory.completed_operation_text = cls._completed_text(part_inventory.completed_operation_json)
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
    async def generate_flow_no(cls, db: AsyncSession) -> str:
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
    async def generate_outbound_no(cls, db: AsyncSession) -> str:
        prefix = f'OUT{datetime.now():%Y%m%d}'
        latest_no = await PartInventoryOutboundDao.get_latest_outbound_no_by_prefix(db, prefix)
        if not latest_no:
            return f'{prefix}0001'
        try:
            sequence = int(str(latest_no).replace(prefix, '') or '0') + 1
        except ValueError:
            sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def _add_flow(cls, db: AsyncSession, payload: dict) -> PartInventoryFlow:
        if payload.get('callback_ref'):
            payload['callback_ref'] = SchedulingCallbackService.normalize_ref(payload['callback_ref'])
        if payload.get('source_event_key'):
            payload['source_event_key'] = SchedulingCallbackService.build_event_key(payload['source_event_key'])
        if payload.get('source_event_key'):
            exists = await PartInventoryFlowDao.get_by_source_event_key(db, payload['source_event_key'])
            if exists:
                return exists
        payload = {k: v for k, v in payload.items() if v is not None}
        payload.setdefault('flow_no', await cls.generate_flow_no(db))
        payload.setdefault('created_at', datetime.now())
        return await PartInventoryFlowDao.add(db, payload)

    @classmethod
    async def _resolve_part_warehouse(cls, db: AsyncSession, inventory_type: str, warehouse_id: int | None):
        warehouse = await WarehouseDao.get_by_id(db, int(warehouse_id)) if warehouse_id else None
        if warehouse is None:
            warehouse = await WarehouseDao.get_default_part_warehouse(db, inventory_type)
        if not warehouse or int(warehouse.is_deleted or 0) == 1 or int(warehouse.status or 0) != 1:
            raise ServiceException(message='零件库存仓库不存在或未启用')
        if str(warehouse.warehouse_kind or 'physical') != 'physical':
            raise ServiceException(message='半成品/成品库存必须选择实体仓库')
        if str(warehouse.business_scope or 'general') not in ['part', 'general']:
            raise ServiceException(message='仓库业务用途不允许零件库存')
        return warehouse

    @classmethod
    async def _deduct_virtual_inventory(
        cls, db: AsyncSession, inventory_id: int | None, quantity: Decimal
    ) -> tuple[Decimal | None, Decimal | None, str | None]:
        if inventory_id is None:
            return None, None, None
        row = (
            await db.execute(text('SELECT * FROM virtual_inventory WHERE id = :id FOR UPDATE'), {'id': inventory_id})
        ).mappings().first()
        if not row:
            raise ServiceException(message='临时库库存不存在')
        quantity_column = next((name for name in ['available_quantity', 'quantity', 'current_quantity'] if name in row), None)
        if not quantity_column:
            raise ServiceException(message='临时库库存缺少数量字段')
        before_quantity = cls._to_decimal(row.get(quantity_column))
        if before_quantity < quantity:
            raise ServiceException(message='临时库库存数量不足')
        after_quantity = before_quantity - quantity
        update_columns = [f'{quantity_column} = :quantity']
        if quantity_column != 'quantity' and 'quantity' in row:
            update_columns.append('quantity = :quantity')
        if quantity_column != 'available_quantity' and 'available_quantity' in row:
            update_columns.append('available_quantity = :quantity')
        if 'last_outbound_time' in row:
            update_columns.append('last_outbound_time = now()')
        if 'status' in row:
            update_columns.append("status = CASE WHEN CAST(:quantity AS numeric) <= 0 THEN 'depleted' ELSE status END")
        await db.execute(
            text(f"UPDATE virtual_inventory SET {', '.join(update_columns)} WHERE id = :id"),
            {'quantity': after_quantity, 'id': inventory_id},
        )
        return before_quantity, after_quantity, row.get('inventory_no') or row.get('virtual_inventory_no')

    @classmethod
    def _operation_id_from_snapshot(cls, item: dict[str, Any] | None) -> str | None:
        if not isinstance(item, dict):
            return None
        for key in ['operationId', 'operation_id', 'id', 'operationCode', 'operation_no']:
            value = cls._clean_text(item.get(key))
            if value:
                return value
        return None

    @classmethod
    def _last_completed_operation_id(cls, operations: list[dict[str, Any]] | dict[str, Any] | None) -> str | None:
        if not operations:
            return None
        if isinstance(operations, dict):
            operations = [operations]
        for item in reversed(operations):
            operation_id = cls._operation_id_from_snapshot(item)
            if operation_id:
                return operation_id
        return None

    @classmethod
    async def _resolve_virtual_inventory_for_outsource_start(
        cls, db: AsyncSession, request: OutsourceStartModel, quantity: Decimal
    ) -> dict[str, Any] | None:
        source_inventory_no = cls._clean_text(request.source_inventory_no)
        if source_inventory_no:
            row = (
                await db.execute(
                    text(
                        """
                        SELECT id, inventory_no
                        FROM virtual_inventory
                        WHERE inventory_no = :inventory_no
                          AND COALESCE(available_quantity, quantity, 0) >= :quantity
                          AND COALESCE(status, 'available') <> 'depleted'
                        ORDER BY inbound_time NULLS FIRST, id
                        LIMIT 1
                        """
                    ),
                    {'inventory_no': source_inventory_no, 'quantity': quantity},
                )
            ).mappings().first()
            if row:
                return {'inventoryId': row.get('id'), 'inventoryNo': row.get('inventory_no')}

        source_operation_id = cls._last_completed_operation_id(request.completed_operations) or cls._clean_text(
            request.source_operation_id
        )
        if not source_operation_id:
            return None

        conditions = [
            "COALESCE(available_quantity, quantity, 0) >= :quantity",
            "COALESCE(status, 'available') <> 'depleted'",
            "(operation_id::text = :source_operation_id OR source_operation_id = :source_operation_id)",
        ]
        params: dict[str, Any] = {'quantity': quantity, 'source_operation_id': source_operation_id}
        if cls._clean_text(request.source_system):
            conditions.append('source_system = :source_system')
            params['source_system'] = cls._clean_text(request.source_system)
        if cls._clean_text(request.mold_no):
            conditions.append("(mold_no = :mold_no OR COALESCE(BTRIM(mold_no), '') = '')")
            params['mold_no'] = cls._clean_text(request.mold_no)
        if cls._clean_text(request.part_no):
            conditions.append('part_no = :part_no')
            params['part_no'] = cls._clean_text(request.part_no)
        if cls._clean_text(request.batch_no):
            conditions.append("(work_order_no = :work_order_no OR COALESCE(BTRIM(work_order_no), '') = '')")
            params['work_order_no'] = cls._clean_text(request.batch_no)

        row = (
            await db.execute(
                text(
                    f"""
                    SELECT id, inventory_no
                    FROM virtual_inventory
                    WHERE {' AND '.join(conditions)}
                    ORDER BY inbound_time NULLS FIRST, id
                    LIMIT 1
                    """
                ),
                params,
            )
        ).mappings().first()
        if not row:
            return None
        return {'inventoryId': row.get('id'), 'inventoryNo': row.get('inventory_no')}

    @classmethod
    async def _create_virtual_inventory_from_part(
        cls, db: AsyncSession, inventory: PartInventory, request: SemiFinishedStartProductionModel, quantity: Decimal
    ) -> dict[str, Any]:
        inventory_no = f'TMP{datetime.now():%Y%m%d%H%M%S%f}'
        result = await db.execute(
            text(
                """
                INSERT INTO virtual_inventory (
                    inventory_no, source_inventory_id, source_inventory_no,
                    quantity, original_quantity, available_quantity,
                    mold_id, mold_no, part_id, part_no, part_name,
                    callback_ref, source_system, source_operation_id,
                    target_operation_id, target_operation_name, operation_snapshot_json,
                    status, inbound_time, created_at
                )
                VALUES (
                    :inventory_no, :source_inventory_id, :source_inventory_no,
                    :quantity, :quantity, :quantity,
                    :mold_id, :mold_no, :part_id, :part_no, :part_name,
                    :callback_ref, :source_system, :source_operation_id,
                    :target_operation_id, :target_operation_name, CAST(:operation_snapshot_json AS jsonb),
                    'available', now(), now()
                )
                RETURNING id
                """
            ),
            {
                'inventory_no': inventory_no,
                'source_inventory_id': inventory.id,
                'source_inventory_no': inventory.inventory_no,
                'quantity': quantity,
                'mold_id': request.mold_id or inventory.mold_id,
                'mold_no': inventory.mold_no,
                'part_id': request.part_id or inventory.part_id,
                'part_no': inventory.part_no,
                'part_name': inventory.part_name,
                'callback_ref': request.callback_ref,
                'source_system': request.source_system,
                'source_operation_id': request.source_operation_id,
                'target_operation_id': request.target_operation_id,
                'target_operation_name': request.target_operation_name,
                'operation_snapshot_json': __import__('json').dumps(inventory.completed_operation_json or []),
            },
        )
        virtual_id = result.scalar()
        return {'inventoryId': virtual_id, 'inventoryNo': inventory_no}

    @classmethod
    async def _post_mold_scheduling_callback(cls, path: str, payload: dict) -> tuple[bool, str | None]:
        if not SchedulingExternalConfig.scheduling_external_proxy_enabled:
            return False, 'SCHEDULING_EXTERNAL_PROXY_ENABLED is false'
        base_url = SchedulingExternalConfig.scheduling_external_base_url.strip().rstrip('/')
        if not base_url:
            return False, 'SCHEDULING_EXTERNAL_BASE_URL is not configured'
        token = SchedulingExternalConfig.scheduling_external_api_token.strip()
        timeout = float(SchedulingExternalConfig.scheduling_external_timeout_seconds or 10)
        headers = {'X-Source-System': 'management-system'}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(f'{base_url}{path}', json=payload, headers=headers)
                if response.status_code >= 400:
                    return False, response.text[:500]
                return True, None
        except Exception as exc:
            return False, str(exc)

    @classmethod
    async def _send_flow_callback(cls, db: AsyncSession, flow: PartInventoryFlow, path: str, payload: dict) -> tuple[bool, str | None]:
        await SchedulingCallbackService.mark_flow_sending(db, flow, path=path, payload=payload)
        await db.commit()
        ok, error = await cls._post_mold_scheduling_callback(path, payload)
        await SchedulingCallbackService.mark_flow_result(db, flow, ok=ok, error=error)
        await db.commit()
        return ok, error

    @classmethod
    async def retry_flow_callback_services(cls, db: AsyncSession, flow_id: int, updated_by: int | None = None) -> dict:
        flow = await PartInventoryFlowDao.get_by_id(db, int(flow_id))
        if not flow:
            raise ServiceException(message='流水不存在')
        if not flow.callback_path or not flow.callback_payload_json:
            raise ServiceException(message='该流水没有可重试的回调')
        ok, error = await cls._send_flow_callback(db, flow, flow.callback_path, flow.callback_payload_json)
        return {
            'success': True,
            'flowId': flow.id,
            'flowNo': flow.flow_no,
            'callbackRef': flow.callback_ref,
            'callbackStatus': SchedulingCallbackService.status_from_result(ok),
            'callbackError': error,
        }

    @classmethod
    async def add_part_inventory_services(
        cls, db: AsyncSession, part_inventory: PartInventoryModel, created_by: int | None = None
    ) -> None:
        warehouse = await cls._resolve_part_warehouse(db, part_inventory.inventory_type or '', part_inventory.warehouse_id)
        part_inventory.warehouse_id = int(warehouse.id)
        part_inventory.warehouse_no = warehouse.warehouse_no
        part_inventory.warehouse_name = warehouse.warehouse_name
        cls._normalize_part_inventory(part_inventory, is_create=True)
        if not part_inventory.inventory_no:
            part_inventory.inventory_no = await cls.generate_inventory_no(db)
        part_inventory.created_by = created_by
        part_inventory.created_at = datetime.now()
        row = await PartInventoryDao.add_part_inventory_dao(db, part_inventory)
        await cls._add_flow(
            db,
            {
                'flow_type': 'inbound',
                'business_type': 'manual_adjust' if part_inventory.source_type == 'manual' else 'finished_inbound',
                'inventory_type': part_inventory.inventory_type,
                'inventory_id': row.id,
                'inventory_no': row.inventory_no,
                'target_inventory_type': part_inventory.inventory_type,
                'target_inventory_id': row.id,
                'target_inventory_no': row.inventory_no,
                'target_warehouse_id': warehouse.id,
                'target_warehouse_no': warehouse.warehouse_no,
                'target_warehouse_name': warehouse.warehouse_name,
                'mold_id': part_inventory.mold_id,
                'mold_no': part_inventory.mold_no,
                'part_id': part_inventory.part_id,
                'part_no': part_inventory.part_no,
                'part_name': part_inventory.part_name,
                'quantity': part_inventory.quantity,
                'after_quantity': part_inventory.quantity,
                'source_system': part_inventory.source_system,
                'source_order_id': part_inventory.source_order_id,
                'source_order_no': part_inventory.source_order_no or part_inventory.source_no,
                'callback_ref': part_inventory.callback_ref,
                'operation_snapshot_json': part_inventory.completed_operation_json,
                'created_by': created_by,
            },
        )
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
                exclude={
                    'inventory_type_label',
                    'status_label',
                    'source_type_label',
                    'inventory_status_label',
                    'quality_status_label',
                },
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

    @classmethod
    async def outsource_start_services(cls, db: AsyncSession, request: OutsourceStartModel, created_by: int | None = None) -> dict:
        if request.outbound_source_type == 'material':
            return await cls.outsource_outbound_task_services(
                db,
                OutsourceOutboundTaskModel(
                    callbackRef=request.callback_ref,
                    outboundSourceType='material',
                    quantity=request.material_quantity or request.quantity,
                    partId=request.part_id,
                    partNo=request.part_no,
                    partName=request.part_name,
                    moldId=request.mold_id,
                    moldNo=request.mold_no,
                    sourceOrderNo=request.source_order_no,
                    sourceSystem=request.source_system,
                    materialOutboundMode=request.material_outbound_mode,
                    materialId=request.material_id,
                    materialNo=request.material_no,
                    materialName=request.material_name,
                    materialQuantity=request.material_quantity,
                    warehouseId=request.warehouse_id,
                ),
                created_by,
            )
        quantity = cls._to_decimal(request.quantity)
        if quantity <= 0:
            raise ServiceException(message='委外数量必须大于0')
        if not request.callback_ref:
            raise ServiceException(message='callbackRef不能为空')
        if request.source_system != 'mold-scheduling':
            raise ServiceException(message='sourceSystem必须是mold-scheduling')
        existing = await PartInventoryDao.get_part_inventory_by_callback_ref(db, request.callback_ref, 'outsource_start')
        if existing:
            return {
                'success': True,
                'inventoryId': existing.id,
                'inventoryNo': existing.inventory_no,
                'quantity': float(existing.quantity or 0),
                'callbackRef': request.callback_ref,
                'message': 'idempotent result',
            }
        if request.source_inventory_id is None:
            resolved_virtual = await cls._resolve_virtual_inventory_for_outsource_start(db, request, quantity)
            if resolved_virtual:
                request.source_inventory_id = int(resolved_virtual.get('inventoryId'))
                request.source_inventory_no = request.source_inventory_no or resolved_virtual.get('inventoryNo')
        if request.source_inventory_id is None:
            raise ServiceException(message='sourceInventoryId不能为空')

        warehouse = await cls._resolve_part_warehouse(db, 'semi_finished', request.warehouse_id)
        before_virtual, after_virtual, virtual_no = await cls._deduct_virtual_inventory(
            db, request.source_inventory_id, quantity
        )
        next_operation = cls._next_operation(request.pending_operations)
        inventory = PartInventoryModel(
            inventory_type='semi_finished',
            warehouse_id=int(warehouse.id),
            warehouse_no=warehouse.warehouse_no,
            warehouse_name=warehouse.warehouse_name,
            mold_id=request.mold_id,
            mold_no=request.mold_no,
            part_id=request.part_id,
            part_no=request.part_no,
            part_name=request.part_name,
            quantity=float(quantity),
            unit='件',
            completed_operation_text=cls._completed_text(request.completed_operations) or '委外前工序',
            completed_operation_json=request.completed_operations or [],
            pending_operation_json=request.pending_operations or [],
            outsource_operation_json=request.outsource_operations or [],
            next_operation_id=str(next_operation.get('operationId') or next_operation.get('operation_id') or '')
            if next_operation
            else None,
            next_operation_name=next_operation.get('operationName') or next_operation.get('operation_name') if next_operation else None,
            next_operation_mode=next_operation.get('operationMode') or next_operation.get('operation_mode') if next_operation else None,
            source_type='outsource_start',
            source_no=request.source_order_no,
            source_system=request.source_system,
            source_order_id=request.source_order_id,
            source_order_no=request.source_order_no,
            callback_ref=request.callback_ref,
            batch_no=request.batch_no,
            source_inventory_type=request.source_inventory_type,
            source_inventory_id=request.source_inventory_id,
            source_inventory_no=request.source_inventory_no or virtual_no,
            source_operation_id=request.source_operation_id,
            source_operation_name=request.source_operation_name,
            inventory_status='available',
            quality_status='qualified',
            status='qualified',
            created_by=created_by,
            created_at=datetime.now(),
        )
        inventory.inventory_no = await cls.generate_inventory_no(db)
        cls._normalize_part_inventory(inventory, is_create=True)
        row = await PartInventoryDao.add_part_inventory_dao(db, inventory)
        await cls._add_flow(
            db,
            {
                'flow_type': 'transfer',
                'business_type': 'virtual_to_semi_finished',
                'source_event_key': f'{request.callback_ref}:virtual_to_semi_finished',
                'callback_ref': request.callback_ref,
                'inventory_type': 'semi_finished',
                'inventory_id': row.id,
                'inventory_no': row.inventory_no,
                'source_inventory_type': request.source_inventory_type,
                'source_inventory_id': request.source_inventory_id,
                'source_inventory_no': request.source_inventory_no or virtual_no,
                'target_inventory_type': 'semi_finished',
                'target_inventory_id': row.id,
                'target_inventory_no': row.inventory_no,
                'target_warehouse_id': warehouse.id,
                'target_warehouse_no': warehouse.warehouse_no,
                'target_warehouse_name': warehouse.warehouse_name,
                'mold_id': request.mold_id,
                'mold_no': request.mold_no,
                'part_id': request.part_id,
                'part_no': request.part_no,
                'part_name': request.part_name,
                'quantity': quantity,
                'before_quantity': before_virtual,
                'after_quantity': after_virtual,
                'source_system': request.source_system,
                'source_order_id': request.source_order_id,
                'source_order_no': request.source_order_no,
                'source_operation_id': request.source_operation_id,
                'source_operation_name': request.source_operation_name,
                'operation_snapshot_json': {
                    'completedOperations': request.completed_operations or [],
                    'pendingOperations': request.pending_operations or [],
                    'outsourceOperations': request.outsource_operations or [],
                },
                'created_by': created_by,
            },
        )
        await db.commit()
        return {
            'success': True,
            'inventoryId': row.id,
            'inventoryNo': row.inventory_no,
            'quantity': float(row.quantity or 0),
            'callbackRef': request.callback_ref,
            'message': 'virtual inventory transferred to semi finished',
        }

    @classmethod
    async def outsource_outbound_task_services(
        cls, db: AsyncSession, request: OutsourceOutboundTaskModel, created_by: int | None = None
    ) -> dict:
        if request.source_system != 'mold-scheduling':
            raise ServiceException(message='sourceSystem必须是mold-scheduling')
        if not request.callback_ref:
            raise ServiceException(message='callbackRef不能为空')
        quantity = cls._to_decimal(request.material_quantity or request.quantity)
        if quantity <= 0:
            raise ServiceException(message='出库数量必须大于0')
        if request.outbound_source_type not in ['material', 'semi_finished']:
            raise ServiceException(message='outboundSourceType必须是material或semi_finished')
        event_time = datetime.now().isoformat()

        if request.outbound_source_type == 'material':
            mode = request.material_outbound_mode
            if mode not in ['warehouse', 'supplier_direct']:
                raise ServiceException(message='materialOutboundMode必须由委外模块传入warehouse或supplier_direct')
            if mode == 'supplier_direct':
                event_key = f'{request.callback_ref}:supplier_direct_outbound'
                exists_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
                if exists_flow:
                    return {
                        'success': True,
                        'callbackRef': request.callback_ref,
                        'outboundSourceType': 'material',
                        'materialOutboundMode': 'supplier_direct',
                        'inventoryType': 'material',
                        'quantity': float(quantity),
                        'flowNo': exists_flow.flow_no,
                        'eventTime': event_time,
                        'deducted': False,
                        'message': 'idempotent result',
                    }
                flow_no = await cls.generate_flow_no(db)
                await cls._add_flow(
                    db,
                    {
                        'flow_no': flow_no,
                        'flow_type': 'outbound',
                        'business_type': 'supplier_direct_outbound',
                        'source_event_key': event_key,
                        'callback_ref': request.callback_ref,
                        'inventory_type': 'material',
                        'mold_id': request.mold_id,
                        'mold_no': request.mold_no,
                        'part_id': request.part_id,
                        'part_no': request.part_no,
                        'part_name': request.part_name,
                        'quantity': quantity,
                        'source_system': request.source_system,
                        'source_order_no': request.source_order_no,
                        'remark': 'supplier direct outbound, local material stock not deducted',
                        'created_by': created_by,
                    },
                )
                await db.commit()
                return {
                    'success': True,
                    'callbackRef': request.callback_ref,
                    'outboundSourceType': 'material',
                    'materialOutboundMode': 'supplier_direct',
                    'inventoryType': 'material',
                    'quantity': float(quantity),
                    'flowNo': flow_no,
                    'eventTime': event_time,
                    'deducted': False,
                    'message': 'supplier direct recorded without local stock deduction',
                }

            if request.material_id is None:
                raise ServiceException(message='material + warehouse必须传materialId')
            material = await MaterialDao.get_by_id(db, int(request.material_id))
            if not material:
                raise ServiceException(message='物料不存在')
            event_key = f'{request.callback_ref}:material_outbound:{material.id}'
            exists_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
            if exists_flow:
                return {
                    'success': True,
                    'callbackRef': request.callback_ref,
                    'outboundSourceType': 'material',
                    'materialOutboundMode': 'warehouse',
                    'inventoryId': material.id,
                    'inventoryNo': material.material_no,
                    'quantity': float(quantity),
                    'flowNo': exists_flow.flow_no,
                    'deducted': True,
                    'callbackStatus': exists_flow.callback_status,
                    'callbackError': exists_flow.callback_error,
                    'message': 'idempotent result',
                }
            before_quantity = cls._to_decimal(material.stock_quantity)
            if before_quantity < quantity:
                raise ServiceException(message='物料库存数量不足')
            after_quantity = before_quantity - quantity
            await MaterialDao.edit(db, {'id': material.id, 'stock_quantity': after_quantity})
            flow_no = await cls.generate_flow_no(db)
            flow = await cls._add_flow(
                db,
                {
                    'flow_no': flow_no,
                    'flow_type': 'outbound',
                    'business_type': 'material_outbound',
                    'source_event_key': event_key,
                    'callback_ref': request.callback_ref,
                    'inventory_type': 'material',
                    'inventory_id': material.id,
                    'inventory_no': material.material_no,
                    'mold_id': request.mold_id,
                    'mold_no': request.mold_no,
                    'part_id': request.part_id,
                    'part_no': request.part_no,
                    'part_name': request.part_name,
                    'quantity': quantity,
                    'before_quantity': before_quantity,
                    'after_quantity': after_quantity,
                    'source_system': request.source_system,
                    'source_order_no': request.source_order_no,
                    'remark': 'material warehouse outbound for outsource',
                    'created_by': created_by,
                },
            )
            await db.commit()
            callback_payload = {
                'callbackRef': request.callback_ref,
                'inventoryId': material.id,
                'inventoryNo': material.material_no,
                'inventoryType': 'material',
                'quantity': float(quantity),
                'flowNo': flow_no,
                'eventTime': event_time,
            }
            ok, callback_error = await cls._send_flow_callback(
                db,
                flow,
                '/scheduling/api/outsource/outbound-confirmed/',
                callback_payload,
            )
            return {
                'success': True,
                'callbackRef': request.callback_ref,
                'outboundSourceType': 'material',
                'materialOutboundMode': 'warehouse',
                'inventoryId': material.id,
                'inventoryNo': material.material_no,
                'quantity': float(quantity),
                'flowNo': flow_no,
                'deducted': True,
                'callbackStatus': SchedulingCallbackService.status_from_result(ok),
                'callbackError': callback_error,
            }

        if request.current_inventory_type != 'semi_finished':
            raise ServiceException(message='semi_finished出库必须传currentInventoryType=semi_finished')
        if request.current_inventory_id is None:
            raise ServiceException(message='semi_finished出库必须传currentInventoryId')
        inventory = await PartInventoryDao.get_part_inventory_by_id(db, int(request.current_inventory_id))
        if not inventory:
            raise ServiceException(message='半成品库存不存在')
        if inventory.inventory_type != 'semi_finished':
            raise ServiceException(message='只能扣减半成品库存')
        if inventory.inventory_status not in ['available', 'locked']:
            raise ServiceException(message='半成品库存状态不允许发外')
        event_key = f'{request.callback_ref}:outsource_outbound:{inventory.id}'
        exists_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
        if exists_flow:
            return {
                'success': True,
                'callbackRef': request.callback_ref,
                'outboundSourceType': 'semi_finished',
                'inventoryId': inventory.id,
                'inventoryNo': inventory.inventory_no,
                'quantity': float(quantity),
                'flowNo': exists_flow.flow_no,
                'callbackStatus': exists_flow.callback_status,
                'callbackError': exists_flow.callback_error,
                'message': 'idempotent result',
            }
        before_quantity = cls._to_decimal(inventory.quantity)
        if before_quantity < quantity:
            raise ServiceException(message='半成品库存数量不足')
        after_quantity = before_quantity - quantity
        next_status = 'depleted' if after_quantity <= 0 else inventory.inventory_status
        await PartInventoryDao.update_quantity_and_status(
            db, int(inventory.id), quantity=after_quantity, inventory_status=next_status
        )
        flow_no = await cls.generate_flow_no(db)
        flow = await cls._add_flow(
            db,
            {
                'flow_no': flow_no,
                'flow_type': 'outbound',
                'business_type': 'outsource_outbound',
                'source_event_key': event_key,
                'callback_ref': request.callback_ref,
                'inventory_type': 'semi_finished',
                'inventory_id': inventory.id,
                'inventory_no': inventory.inventory_no,
                'source_inventory_type': 'semi_finished',
                'source_inventory_id': inventory.id,
                'source_inventory_no': inventory.inventory_no,
                'source_warehouse_id': inventory.warehouse_id,
                'source_warehouse_no': inventory.warehouse_no,
                'source_warehouse_name': inventory.warehouse_name,
                'mold_id': request.mold_id or inventory.mold_id,
                'mold_no': request.mold_no or inventory.mold_no,
                'part_id': request.part_id or inventory.part_id,
                'part_no': request.part_no or inventory.part_no,
                'part_name': request.part_name or inventory.part_name,
                'quantity': quantity,
                'before_quantity': before_quantity,
                'after_quantity': after_quantity,
                'source_system': request.source_system,
                'source_order_no': request.source_order_no,
                'operation_snapshot_json': {
                    'completedOperations': request.completed_operations or inventory.completed_operation_json or [],
                    'pendingOperations': request.pending_operations or inventory.pending_operation_json or [],
                    'outsourceOperations': request.outsource_operations or inventory.outsource_operation_json or [],
                },
                'created_by': created_by,
            },
        )
        await db.commit()
        callback_payload = {
            'callbackRef': request.callback_ref,
            'inventoryId': inventory.id,
            'inventoryNo': inventory.inventory_no,
            'inventoryType': 'semi_finished',
            'quantity': float(quantity),
            'flowNo': flow_no,
            'eventTime': event_time,
        }
        ok, callback_error = await cls._send_flow_callback(
            db,
            flow,
            '/scheduling/api/outsource/outbound-confirmed/',
            callback_payload,
        )
        return {
            'success': True,
            'callbackRef': request.callback_ref,
            'outboundSourceType': 'semi_finished',
            'inventoryId': inventory.id,
            'inventoryNo': inventory.inventory_no,
            'quantity': float(quantity),
            'flowNo': flow_no,
            'callbackStatus': SchedulingCallbackService.status_from_result(ok),
            'callbackError': callback_error,
        }

    @classmethod
    async def outsource_complete_inbound_services(
        cls, db: AsyncSession, request: OutsourceCompleteInboundModel, created_by: int | None = None
    ) -> dict:
        quantity = cls._to_decimal(request.completed_quantity)
        if quantity <= 0:
            raise ServiceException(message='回厂数量必须大于0')
        if not request.callback_ref:
            raise ServiceException(message='callbackRef不能为空')
        if request.target_inventory_type not in ['semi_finished', 'finished']:
            raise ServiceException(message='targetInventoryType不正确')
        return_seq = request.return_seq or '1'
        business_type = 'outsource_inbound' if request.target_inventory_type == 'semi_finished' else 'finished_inbound'
        event_key = f'{request.callback_ref}:{business_type}:{return_seq}'
        exists_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
        if exists_flow:
            return {
                'success': True,
                'callbackRef': request.callback_ref,
                'flowNo': exists_flow.flow_no,
                'message': 'idempotent result',
            }
        flow_no = await cls.generate_flow_no(db)
        event_time = datetime.now().isoformat()
        if not request.qualified:
            await cls._add_flow(
                db,
                {
                    'flow_no': flow_no,
                    'flow_type': 'adjust',
                    'business_type': business_type,
                    'source_event_key': event_key,
                    'callback_ref': request.callback_ref,
                    'inventory_type': request.target_inventory_type,
                    'quantity': quantity,
                    'source_system': request.source_system,
                    'source_order_id': request.source_order_id,
                    'source_order_no': request.source_order_no,
                    'remark': 'unqualified, inventory not created',
                    'created_by': created_by,
                },
            )
            await db.commit()
            return {
                'success': True,
                'qualified': False,
                'callbackRef': request.callback_ref,
                'flowNo': flow_no,
                'eventTime': event_time,
                'message': 'unqualified inventory not created',
            }

        warehouse = await cls._resolve_part_warehouse(db, request.target_inventory_type, request.warehouse_id)
        next_operation = cls._next_operation(request.pending_operations)
        is_finished = request.target_inventory_type == 'finished'
        inventory_status = 'available' if is_finished else 'waiting_full_return'
        existing_inventory = None
        if request.target_inventory_type == 'semi_finished':
            existing_inventory = await PartInventoryDao.get_part_inventory_by_callback_ref(
                db, request.callback_ref, 'outsource_inbound'
            )
        inventory = PartInventoryModel(
            inventory_type=request.target_inventory_type,
            warehouse_id=int(warehouse.id),
            warehouse_no=warehouse.warehouse_no,
            warehouse_name=warehouse.warehouse_name,
            mold_id=request.mold_id,
            mold_no=request.mold_no,
            part_id=request.part_id,
            part_no=request.part_no,
            part_name=request.part_name,
            quantity=float(quantity),
            unit='件',
            completed_operation_text=cls._completed_text(request.completed_operations) or ('全部工序完成' if is_finished else '委外回厂'),
            completed_operation_json=request.completed_operations or [],
            pending_operation_json=[] if is_finished else request.pending_operations or [],
            next_operation_id=str(next_operation.get('operationId') or next_operation.get('operation_id') or '')
            if next_operation and not is_finished
            else None,
            next_operation_name=next_operation.get('operationName') or next_operation.get('operation_name')
            if next_operation and not is_finished
            else None,
            source_type='outsource_inbound',
            source_no=request.source_order_no,
            source_system=request.source_system,
            source_order_id=request.source_order_id,
            source_order_no=request.source_order_no,
            callback_ref=request.callback_ref,
            inventory_status=inventory_status,
            quality_status='qualified',
            status='qualified',
            created_by=created_by,
            created_at=datetime.now(),
        )
        if existing_inventory:
            row = existing_inventory
            accumulated_quantity = cls._to_decimal(row.quantity) + quantity
            next_inventory_status = 'available' if row.inventory_status == 'available' else inventory_status
            await PartInventoryDao.edit_part_inventory_dao(
                db,
                {
                    'id': row.id,
                    'quantity': accumulated_quantity,
                    'completed_operation_text': inventory.completed_operation_text,
                    'completed_operation_json': inventory.completed_operation_json,
                    'pending_operation_json': inventory.pending_operation_json,
                    'next_operation_id': inventory.next_operation_id,
                    'next_operation_name': inventory.next_operation_name,
                    'source_order_id': inventory.source_order_id,
                    'source_order_no': inventory.source_order_no,
                    'inventory_status': next_inventory_status,
                    'quality_status': 'qualified',
                    'status': 'qualified',
                    'updated_by': created_by,
                    'updated_at': datetime.now(),
                },
            )
            row.quantity = accumulated_quantity
            row.completed_operation_text = inventory.completed_operation_text
            row.completed_operation_json = inventory.completed_operation_json
            row.pending_operation_json = inventory.pending_operation_json
            row.next_operation_id = inventory.next_operation_id
            row.next_operation_name = inventory.next_operation_name
            row.inventory_status = next_inventory_status
            row.quality_status = 'qualified'
            row.status = 'qualified'
        else:
            inventory.inventory_no = await cls.generate_inventory_no(db)
            cls._normalize_part_inventory(inventory, is_create=True)
            row = await PartInventoryDao.add_part_inventory_dao(db, inventory)
        flow_after_quantity = cls._to_decimal(row.quantity)
        flow = await cls._add_flow(
            db,
            {
                'flow_no': flow_no,
                'flow_type': 'inbound',
                'business_type': business_type,
                'source_event_key': event_key,
                'callback_ref': request.callback_ref,
                'inventory_type': request.target_inventory_type,
                'inventory_id': row.id,
                'inventory_no': row.inventory_no,
                'target_inventory_type': request.target_inventory_type,
                'target_inventory_id': row.id,
                'target_inventory_no': row.inventory_no,
                'target_warehouse_id': warehouse.id,
                'target_warehouse_no': warehouse.warehouse_no,
                'target_warehouse_name': warehouse.warehouse_name,
                'mold_id': request.mold_id,
                'mold_no': request.mold_no,
                'part_id': request.part_id,
                'part_no': request.part_no,
                'part_name': request.part_name,
                'quantity': quantity,
                'after_quantity': flow_after_quantity,
                'source_system': request.source_system,
                'source_order_id': request.source_order_id,
                'source_order_no': request.source_order_no,
                'operation_snapshot_json': {
                    'completedOperations': request.completed_operations or [],
                    'pendingOperations': request.pending_operations or [],
                },
                'created_by': created_by,
            },
        )
        inbound_total = (
            await db.execute(
                text(
                    """
                    SELECT COALESCE(SUM(quantity), 0)
                    FROM part_inventory_flow
                    WHERE callback_ref = :callback_ref
                      AND business_type IN ('outsource_inbound', 'finished_inbound')
                    """
                ),
                {'callback_ref': request.callback_ref},
            )
        ).scalar()
        expected_quantity = (
            cls._to_decimal(request.outsource_quantity)
            if request.outsource_quantity is not None
            else None
        )
        full_returned = bool(
            request.target_inventory_type == 'semi_finished'
            and (
                expected_quantity is None
                or expected_quantity <= 0
                or cls._to_decimal(inbound_total) >= expected_quantity
            )
        )
        unlocked = False
        callback_error = None
        callback_status = None
        if request.target_inventory_type == 'semi_finished' and full_returned:
            await PartInventoryDao.update_quantity_and_status(
                db, int(row.id), quantity=row.quantity, inventory_status='available', quality_status='qualified'
            )
            unlocked = True
        await db.commit()

        if unlocked:
            callback_payload = {
                'callbackRef': request.callback_ref,
                'inventoryId': row.id,
                'inventoryNo': row.inventory_no,
                'inventoryType': 'semi_finished',
                'quantity': float(row.quantity or 0),
                'availableQuantity': float(row.quantity or 0),
                'flowNo': flow_no,
                'eventTime': event_time,
                'sourceOperationId': request.completed_operations[-1].get('operationId')
                if request.completed_operations
                else None,
                'unlockedTime': event_time,
            }
            ok, callback_error = await cls._send_flow_callback(
                db,
                flow,
                '/scheduling/api/outsource/return-unlocked/',
                callback_payload,
            )
            callback_status = SchedulingCallbackService.status_from_result(ok)
            if not ok:
                callback_error = callback_error or 'callback failed'
        elif request.target_inventory_type == 'finished':
            callback_payload = {
                'callbackRef': request.callback_ref,
                'inventoryId': row.id,
                'inventoryNo': row.inventory_no,
                'inventoryType': 'finished',
                'quantity': float(row.quantity or 0),
                'flowNo': flow_no,
                'eventTime': event_time,
            }
            ok, callback_error = await cls._send_flow_callback(
                db,
                flow,
                '/scheduling/api/outsource/finished-inbound/',
                callback_payload,
            )
            callback_status = SchedulingCallbackService.status_from_result(ok)
            if not ok:
                callback_error = callback_error or 'callback failed'
        return {
            'success': True,
            'inventoryId': row.id,
            'inventoryNo': row.inventory_no,
            'inventoryType': request.target_inventory_type,
            'quantity': float(row.quantity or 0),
            'flowNo': flow_no,
            'eventTime': event_time,
            'locked': not unlocked and request.target_inventory_type == 'semi_finished',
            'fullReturned': full_returned,
            'callbackStatus': callback_status,
            'callbackError': callback_error,
            'message': 'outsource inbound created',
        }

    @classmethod
    async def production_finished_inbound_services(
        cls, db: AsyncSession, request: ProductionFinishedInboundModel, created_by: int | None = None
    ) -> dict:
        if request.source_system != 'mold-scheduling':
            raise ServiceException(message='sourceSystem必须是mold-scheduling')
        biz_event_id = cls._clean_text(request.biz_event_id)
        if not biz_event_id:
            raise ServiceException(message='bizEventId不能为空')
        work_order_no = cls._clean_text(request.work_order_no)
        if not work_order_no:
            raise ServiceException(message='workOrderNo不能为空')
        part_no = cls._clean_text(request.part_no)
        if not part_no:
            raise ServiceException(message='partNo不能为空')
        quantity = cls._to_decimal(request.quantity)
        if quantity <= 0:
            raise ServiceException(message='成品入库数量必须大于0')

        callback_ref = cls._clean_text(request.callback_ref) or f'production-finished:{biz_event_id}'
        event_key = f'mold-scheduling:{biz_event_id}:production_finished_inbound'
        exists_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
        if exists_flow:
            return {
                'success': True,
                'duplicate': True,
                'inventoryId': exists_flow.inventory_id,
                'inventoryNo': exists_flow.inventory_no,
                'inventoryType': 'finished',
                'quantity': float(exists_flow.quantity or 0),
                'flowNo': exists_flow.flow_no,
                'bizEventId': biz_event_id,
                'message': 'idempotent result',
            }

        warehouse = await cls._resolve_part_warehouse(db, 'finished', request.warehouse_id)
        inventory = PartInventoryModel(
            inventory_type='finished',
            warehouse_id=int(warehouse.id),
            warehouse_no=warehouse.warehouse_no,
            warehouse_name=warehouse.warehouse_name,
            mold_id=request.mold_id,
            mold_no=request.mold_no,
            part_id=request.part_id,
            part_no=part_no,
            part_name=cls._clean_text(request.part_name) or part_no,
            quantity=float(quantity),
            unit='件',
            completed_operation_text=cls._completed_text(request.completed_operations) or '全部工序完成',
            completed_operation_json=request.completed_operations or [],
            pending_operation_json=[],
            source_type='production',
            source_no=cls._clean_text(request.source_order_no) or work_order_no,
            source_system=request.source_system,
            source_order_id=request.source_order_id,
            source_order_no=cls._clean_text(request.source_order_no) or work_order_no,
            callback_ref=callback_ref,
            inventory_status='available',
            quality_status='qualified',
            status='qualified',
            remark=cls._clean_text(request.remark) or 'mold-scheduling最后一道工序完成自动入成品库',
            created_by=created_by,
            created_at=request.event_time or datetime.now(),
        )
        inventory.inventory_no = await cls.generate_inventory_no(db)
        cls._normalize_part_inventory(inventory, is_create=True)
        row = await PartInventoryDao.add_part_inventory_dao(db, inventory)
        flow_no = await cls.generate_flow_no(db)
        await cls._add_flow(
            db,
            {
                'flow_no': flow_no,
                'flow_type': 'inbound',
                'business_type': 'finished_inbound',
                'source_event_key': event_key,
                'callback_ref': callback_ref,
                'inventory_type': 'finished',
                'inventory_id': row.id,
                'inventory_no': row.inventory_no,
                'target_inventory_type': 'finished',
                'target_inventory_id': row.id,
                'target_inventory_no': row.inventory_no,
                'target_warehouse_id': warehouse.id,
                'target_warehouse_no': warehouse.warehouse_no,
                'target_warehouse_name': warehouse.warehouse_name,
                'mold_id': request.mold_id,
                'mold_no': request.mold_no,
                'part_id': request.part_id,
                'part_no': part_no,
                'part_name': cls._clean_text(request.part_name) or part_no,
                'quantity': quantity,
                'after_quantity': quantity,
                'source_system': request.source_system,
                'source_order_id': request.source_order_id,
                'source_order_no': cls._clean_text(request.source_order_no) or work_order_no,
                'source_operation_id': cls._clean_text(request.operation_ref) or None,
                'operation_snapshot_json': {
                    'bizEventId': biz_event_id,
                    'operationRef': request.operation_ref,
                    'operatorName': request.operator_name,
                    'completedOperations': request.completed_operations or [],
                },
                'remark': cls._clean_text(request.remark) or 'production finished inbound from mold-scheduling',
                'created_by': created_by,
                'created_at': request.event_time or datetime.now(),
            },
        )
        await db.commit()
        return {
            'success': True,
            'duplicate': False,
            'inventoryId': row.id,
            'inventoryNo': row.inventory_no,
            'inventoryType': 'finished',
            'quantity': float(quantity),
            'flowNo': flow_no,
            'bizEventId': biz_event_id,
            'message': 'production finished inbound created',
        }

    @classmethod
    async def semi_finished_start_production_services(
        cls, db: AsyncSession, request: SemiFinishedStartProductionModel, created_by: int | None = None
    ) -> dict:
        quantity = cls._to_decimal(request.quantity)
        if quantity <= 0:
            raise ServiceException(message='开工数量必须大于0')
        if request.source_system != 'mold-scheduling':
            raise ServiceException(message='sourceSystem必须是mold-scheduling')
        if not request.callback_ref:
            raise ServiceException(message='callbackRef不能为空')
        event_key = f'{request.callback_ref}:semi_finished_to_production:{request.target_operation_id}'
        exists_flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
        if exists_flow:
            return {
                'success': True,
                'inventoryType': 'virtual',
                'inventoryId': exists_flow.target_inventory_id,
                'inventoryNo': exists_flow.target_inventory_no,
                'quantity': float(exists_flow.quantity or 0),
                'sourceOperationId': exists_flow.source_operation_id,
                'targetOperationId': exists_flow.target_operation_id,
                'callbackRef': request.callback_ref,
                'flowNo': exists_flow.flow_no,
                'message': 'idempotent result',
            }
        inventory = await PartInventoryDao.get_part_inventory_by_id(db, request.inventory_id)
        if not inventory:
            raise ServiceException(message='半成品库存不存在')
        if inventory.inventory_type != 'semi_finished':
            raise ServiceException(message='只能从半成品库存转临时库')
        if inventory.inventory_status != 'available':
            raise ServiceException(message='半成品库存未解锁，不能开工')
        if inventory.quality_status != 'qualified':
            raise ServiceException(message='半成品质检未合格，不能开工')
        before_quantity = cls._to_decimal(inventory.quantity)
        if before_quantity < quantity:
            raise ServiceException(message='半成品库存数量不足')
        after_quantity = before_quantity - quantity
        next_status = 'depleted' if after_quantity <= 0 else 'available'
        virtual_record = await cls._create_virtual_inventory_from_part(db, inventory, request, quantity)
        await PartInventoryDao.update_quantity_and_status(
            db, int(inventory.id), quantity=after_quantity, inventory_status=next_status
        )
        flow_no = await cls.generate_flow_no(db)
        await cls._add_flow(
            db,
            {
                'flow_no': flow_no,
                'flow_type': 'transfer',
                'business_type': 'semi_finished_to_production',
                'source_event_key': event_key,
                'callback_ref': request.callback_ref,
                'inventory_type': 'semi_finished',
                'inventory_id': inventory.id,
                'inventory_no': inventory.inventory_no,
                'source_inventory_type': 'semi_finished',
                'source_inventory_id': inventory.id,
                'source_inventory_no': inventory.inventory_no,
                'target_inventory_type': 'virtual',
                'target_inventory_id': virtual_record.get('inventoryId'),
                'target_inventory_no': virtual_record.get('inventoryNo'),
                'source_warehouse_id': inventory.warehouse_id,
                'source_warehouse_no': inventory.warehouse_no,
                'source_warehouse_name': inventory.warehouse_name,
                'mold_id': inventory.mold_id,
                'mold_no': inventory.mold_no,
                'part_id': inventory.part_id,
                'part_no': inventory.part_no,
                'part_name': inventory.part_name,
                'quantity': quantity,
                'before_quantity': before_quantity,
                'after_quantity': after_quantity,
                'source_system': request.source_system,
                'source_order_id': request.source_order_id,
                'source_order_no': request.source_order_no,
                'source_operation_id': request.source_operation_id,
                'target_operation_id': request.target_operation_id,
                'target_operation_name': request.target_operation_name,
                'operation_snapshot_json': inventory.completed_operation_json,
                'created_by': created_by,
            },
        )
        await db.commit()
        return {
            'success': True,
            'inventoryType': 'virtual',
            'inventoryId': virtual_record.get('inventoryId'),
            'inventoryNo': virtual_record.get('inventoryNo'),
            'quantity': float(quantity),
            'sourceOperationId': request.source_operation_id,
            'targetOperationId': request.target_operation_id,
            'callbackRef': request.callback_ref,
            'flowNo': flow_no,
            'message': 'semi finished inventory transferred to production',
        }

    @classmethod
    async def _outbound_to_model(
        cls, db: AsyncSession, outbound: PartInventoryOutbound, *, with_items: bool = False
    ) -> PartInventoryOutboundModel:
        model = PartInventoryOutboundModel.model_validate(outbound, from_attributes=True)
        if with_items:
            items = await PartInventoryOutboundDao.get_items(db, int(outbound.id))
            model.items = [
                PartInventoryOutboundItemModel.model_validate(item, from_attributes=True)
                for item in items
            ]
        return model

    @classmethod
    async def get_outbound_list_services(
        cls, db: AsyncSession, query_object: PartInventoryOutboundPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartInventoryOutboundModel]:
        result = await PartInventoryOutboundDao.get_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [await cls._outbound_to_model(db, row) for row in result.rows]
            return result
        return [await cls._outbound_to_model(db, row) for row in result]

    @classmethod
    async def get_outbound_detail_services(cls, db: AsyncSession, outbound_id: int) -> PartInventoryOutboundModel | None:
        outbound = await PartInventoryOutboundDao.get_by_id(db, outbound_id)
        if not outbound:
            return None
        return await cls._outbound_to_model(db, outbound, with_items=True)

    @classmethod
    async def _send_outbound_callbacks(
        cls, db: AsyncSession, outbound: PartInventoryOutbound, items: list[PartInventoryOutboundItem]
    ) -> list[str]:
        callback_errors = []
        event_time_source = outbound.outbound_time or outbound.confirmed_at or datetime.now()
        event_time = event_time_source.isoformat() if hasattr(event_time_source, 'isoformat') else str(event_time_source)
        for item in items:
            event_key = f'{item.callback_ref}:outsource_outbound:{outbound.outbound_no}:{item.id}'
            flow = await PartInventoryFlowDao.get_by_source_event_key(db, event_key)
            if not flow:
                callback_errors.append(f'missing flow for item {item.id}')
                continue
            payload = {
                'callbackRef': item.callback_ref,
                'inventoryId': item.inventory_id,
                'inventoryNo': item.inventory_no,
                'inventoryType': 'semi_finished',
                'outboundNo': outbound.outbound_no,
                'quantity': float(item.quantity or 0),
                'flowNo': flow.flow_no,
                'eventTime': event_time,
                'outboundTime': event_time,
            }
            ok, error = await cls._send_flow_callback(
                db,
                flow,
                '/scheduling/api/outsource/outbound-confirmed/',
                payload,
            )
            if not ok:
                callback_errors.append(error or 'callback failed')
        return callback_errors

    @classmethod
    async def create_outbound_services(
        cls, db: AsyncSession, request: PartInventoryOutboundModel, created_by: int | None = None
    ) -> dict:
        if not request.items:
            raise ServiceException(message='出库明细不能为空')
        outbound = PartInventoryOutbound(
            outbound_no=request.outbound_no or await cls.generate_outbound_no(db),
            outbound_type=request.outbound_type or 'outsource',
            status='draft',
            supplier_id=request.supplier_id,
            supplier_name=request.supplier_name,
            remark=request.remark,
            created_by=created_by,
            created_at=datetime.now(),
        )
        items = []
        for item in request.items:
            inventory = await PartInventoryDao.get_part_inventory_by_id(db, item.inventory_id)
            if not inventory:
                raise ServiceException(message='出库库存不存在')
            items.append(
                PartInventoryOutboundItem(
                    outbound_id=0,
                    inventory_id=inventory.id,
                    inventory_no=inventory.inventory_no,
                    mold_no=inventory.mold_no,
                    part_no=inventory.part_no,
                    part_name=inventory.part_name,
                    quantity=cls._to_decimal(item.quantity),
                    callback_ref=item.callback_ref or inventory.callback_ref,
                    source_order_no=inventory.source_order_no,
                    operation_snapshot_json={
                        'completedOperations': inventory.completed_operation_json or [],
                        'pendingOperations': inventory.pending_operation_json or [],
                        'outsourceOperations': inventory.outsource_operation_json or [],
                    },
                )
            )
        row = await PartInventoryOutboundDao.add(db, outbound, items)
        await db.commit()
        return {'success': True, 'outboundId': row.id, 'outboundNo': row.outbound_no}

    @classmethod
    async def confirm_outbound_services(cls, db: AsyncSession, outbound_id: int, confirmed_by: int | None = None) -> dict:
        outbound = await PartInventoryOutboundDao.get_by_id(db, outbound_id)
        if not outbound:
            raise ServiceException(message='出库单不存在')
        if outbound.status == 'confirmed':
            return {'success': True, 'outboundId': outbound.id, 'outboundNo': outbound.outbound_no, 'message': 'idempotent result'}
        items = await PartInventoryOutboundDao.get_items(db, outbound_id)
        if not items:
            raise ServiceException(message='出库明细不能为空')
        callback_payloads = []
        for item in items:
            inventory = await PartInventoryDao.get_part_inventory_by_id(db, int(item.inventory_id))
            if not inventory:
                raise ServiceException(message='出库库存不存在')
            if inventory.inventory_type != 'semi_finished':
                raise ServiceException(message='只能选择半成品库存出库')
            quantity = cls._to_decimal(item.quantity)
            before_quantity = cls._to_decimal(inventory.quantity)
            if before_quantity < quantity:
                raise ServiceException(message='半成品库存数量不足')
            after_quantity = before_quantity - quantity
            await PartInventoryDao.update_quantity_and_status(
                db,
                int(inventory.id),
                quantity=after_quantity,
                inventory_status='depleted' if after_quantity <= 0 else inventory.inventory_status,
            )
            flow_no = await cls.generate_flow_no(db)
            event_time = datetime.now().isoformat()
            flow = await cls._add_flow(
                db,
                {
                    'flow_no': flow_no,
                    'flow_type': 'outbound',
                    'business_type': 'outsource_outbound',
                    'source_event_key': f'{item.callback_ref}:outsource_outbound:{outbound.outbound_no}:{item.id}',
                    'callback_ref': item.callback_ref,
                    'inventory_type': 'semi_finished',
                    'inventory_id': inventory.id,
                    'inventory_no': inventory.inventory_no,
                    'source_inventory_type': 'semi_finished',
                    'source_inventory_id': inventory.id,
                    'source_inventory_no': inventory.inventory_no,
                    'source_warehouse_id': inventory.warehouse_id,
                    'source_warehouse_no': inventory.warehouse_no,
                    'source_warehouse_name': inventory.warehouse_name,
                    'mold_id': inventory.mold_id,
                    'mold_no': inventory.mold_no,
                    'part_id': inventory.part_id,
                    'part_no': inventory.part_no,
                    'part_name': inventory.part_name,
                    'quantity': quantity,
                    'before_quantity': before_quantity,
                    'after_quantity': after_quantity,
                    'source_system': inventory.source_system,
                    'source_order_no': inventory.source_order_no,
                    'operation_snapshot_json': item.operation_snapshot_json,
                    'created_by': confirmed_by,
                },
            )
            callback_payloads.append(
                {
                    'flow': flow,
                    'payload': {
                        'callbackRef': item.callback_ref,
                        'inventoryId': inventory.id,
                        'inventoryNo': inventory.inventory_no,
                        'inventoryType': 'semi_finished',
                        'outboundNo': outbound.outbound_no,
                        'quantity': float(quantity),
                        'flowNo': flow_no,
                        'eventTime': event_time,
                        'outboundTime': event_time,
                    },
                }
            )
        await PartInventoryOutboundDao.update(
            db,
            int(outbound.id),
            {'status': 'confirmed', 'confirmed_by': confirmed_by, 'confirmed_at': datetime.now(), 'outbound_time': datetime.now()},
        )
        await db.commit()

        callback_errors = []
        for item in callback_payloads:
            ok, error = await cls._send_flow_callback(
                db,
                item['flow'],
                '/scheduling/api/outsource/outbound-confirmed/',
                item['payload'],
            )
            if not ok:
                callback_errors.append(error or 'callback failed')
        await PartInventoryOutboundDao.update(
            db,
            int(outbound.id),
            {
                'callback_status': SchedulingCallbackStatus.FAILED if callback_errors else SchedulingCallbackStatus.SUCCESS,
                'callback_error': '; '.join(callback_errors) if callback_errors else None,
            },
        )
        await db.commit()
        return {
            'success': True,
            'outboundId': outbound.id,
            'outboundNo': outbound.outbound_no,
            'callbackStatus': SchedulingCallbackStatus.FAILED if callback_errors else SchedulingCallbackStatus.SUCCESS,
            'callbackError': '; '.join(callback_errors) if callback_errors else None,
        }

    @classmethod
    async def retry_outbound_callback_services(
        cls, db: AsyncSession, outbound_id: int, updated_by: int | None = None
    ) -> dict:
        outbound = await PartInventoryOutboundDao.get_by_id(db, outbound_id)
        if not outbound:
            raise ServiceException(message='出库单不存在')
        if outbound.status != 'confirmed':
            raise ServiceException(message='未确认出库的单据不能重试回调')
        items = await PartInventoryOutboundDao.get_items(db, outbound_id)
        if not items:
            raise ServiceException(message='出库明细不能为空')
        await PartInventoryOutboundDao.update(
            db,
            int(outbound.id),
            {'callback_status': SchedulingCallbackStatus.RETRYING, 'callback_error': None},
        )
        await db.commit()
        callback_errors = await cls._send_outbound_callbacks(db, outbound, items)
        await PartInventoryOutboundDao.update(
            db,
            int(outbound.id),
            {
                'callback_status': SchedulingCallbackStatus.FAILED if callback_errors else SchedulingCallbackStatus.SUCCESS,
                'callback_error': '; '.join(callback_errors) if callback_errors else None,
            },
        )
        await db.commit()
        return {
            'success': True,
            'outboundId': outbound.id,
            'outboundNo': outbound.outbound_no,
            'callbackStatus': SchedulingCallbackStatus.FAILED if callback_errors else SchedulingCallbackStatus.SUCCESS,
            'callbackError': '; '.join(callback_errors) if callback_errors else None,
        }
