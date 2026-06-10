from __future__ import annotations

import asyncio
import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from fastapi import WebSocket
from sqlalchemy import func, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import AsyncSessionLocal
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.service.login_service import LoginService
from utils.log_util import logger


INBOUND_TYPE_LABELS = {
    1: '采购入库',
    2: '退货入库',
    3: '其他入库',
}

PROCESSOR_INBOUND_TARGET_LABELS = {
    'finished': '成品入库',
    'semi_finished': '半成品入库',
}

STATUS_LABELS = {
    0: '待入库',
    1: '已入库',
    2: '已取消',
}

INSPECT_RESULT_LABELS = {
    0: '待检',
    1: '合格',
    2: '不合格',
}

ACTION_LABELS = {
    'created': '新增',
    'updated': '更新',
    'confirmed': '确认入库',
    'deleted': '删除',
}


class MaterialInboundPushService:
    _connections: set[WebSocket] = set()
    _lock = asyncio.Lock()
    _table_watch_task: asyncio.Task | None = None

    @classmethod
    async def authenticate(cls, websocket: WebSocket, db: AsyncSession, token: str | None = None) -> Any:
        token = token or websocket.query_params.get('token') or websocket.headers.get('authorization') or ''
        if token and not token.startswith('Bearer '):
            token = f'Bearer {token}'
        current_user = await LoginService.get_current_user(request=websocket, token=token, query_db=db)
        return current_user

    @classmethod
    async def connect(cls, websocket: WebSocket) -> None:
        await websocket.accept()
        async with cls._lock:
            cls._connections.add(websocket)
        logger.info(f'material inbound websocket connected, count={len(cls._connections)}')

    @classmethod
    async def disconnect(cls, websocket: WebSocket) -> None:
        async with cls._lock:
            cls._connections.discard(websocket)
        logger.info(f'material inbound websocket disconnected, count={len(cls._connections)}')

    @classmethod
    async def wait_for_disconnect(cls, websocket: WebSocket) -> None:
        while True:
            await websocket.receive_text()

    @classmethod
    def _to_int(cls, value: Any) -> int | None:
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _to_float(cls, value: Any, digits: int = 3) -> float:
        if value is None:
            return 0.0
        try:
            return round(float(value), digits)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _format_time(cls, value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        return str(value)

    @classmethod
    def _normalize_decimal(cls, value: Any) -> str:
        if value is None:
            return '0'
        if isinstance(value, Decimal):
            return format(value.normalize(), 'f')
        return str(value)

    @classmethod
    def _resolve_inbound_type_label(cls, inbound_type: int | None, processor_inbound_target: str | None) -> str:
        if inbound_type == 3 and processor_inbound_target:
            return PROCESSOR_INBOUND_TARGET_LABELS.get(processor_inbound_target, '其他入库')
        return INBOUND_TYPE_LABELS.get(inbound_type, '-')

    @classmethod
    def serialize_row(cls, source: Any) -> dict[str, Any] | None:
        if source is None:
            return None
        inbound_type = cls._to_int(getattr(source, 'inbound_type', None) if not isinstance(source, dict) else source.get('inbound_type'))
        status = cls._to_int(getattr(source, 'status', None) if not isinstance(source, dict) else source.get('status'))
        inspect_result = cls._to_int(
            getattr(source, 'inspect_result', None) if not isinstance(source, dict) else source.get('inspect_result')
        )
        getter = source.get if isinstance(source, dict) else lambda key, default=None: getattr(source, key, default)
        processor_inbound_target = getter('processor_inbound_target') or getter('processorInboundTarget')
        changed_at = getter('updated_at') or getter('created_at') or getter('inbound_date')
        return {
            'id': cls._to_int(getter('id')),
            'inboundNo': getter('inbound_no') or getter('inboundNo'),
            'orderNo': getter('order_no') or getter('orderNo'),
            'partnerName': getter('partner_name') or getter('partnerName'),
            'warehouse': getter('warehouse'),
            'inboundType': inbound_type,
            'processorInboundTarget': processor_inbound_target,
            'inboundTypeLabel': cls._resolve_inbound_type_label(inbound_type, processor_inbound_target),
            'status': status,
            'statusLabel': STATUS_LABELS.get(status, '-'),
            'inspectResult': inspect_result,
            'inspectResultLabel': INSPECT_RESULT_LABELS.get(inspect_result, '-'),
            'totalQuantity': cls._to_float(getter('total_quantity') or getter('totalQuantity')),
            'totalAmount': cls._to_float(getter('total_amount') or getter('totalAmount'), 2),
            'inboundDate': cls._format_time(getter('inbound_date') or getter('inboundDate')),
            'changedAt': cls._format_time(changed_at),
        }

    @classmethod
    async def get_row_by_id(cls, db: AsyncSession, inbound_id: int) -> dict[str, Any] | None:
        result = await db.execute(
            select(
                MaterialInbound.id,
                MaterialInbound.inbound_no,
                MaterialInbound.order_no,
                MaterialInbound.partner_name,
                MaterialInbound.warehouse,
                MaterialInbound.inbound_type,
                MaterialInbound.processor_inbound_target,
                MaterialInbound.status,
                MaterialInbound.inspect_result,
                MaterialInbound.total_quantity,
                MaterialInbound.total_amount,
                MaterialInbound.inbound_date,
                MaterialInbound.created_at,
                MaterialInbound.updated_at,
            ).where(MaterialInbound.id == inbound_id)
        )
        row = result.mappings().first()
        return cls.serialize_row(dict(row)) if row else None

    @classmethod
    async def _capture_table_snapshot(cls) -> dict[str, Any]:
        changed_at_expr = func.coalesce(
            MaterialInbound.updated_at,
            MaterialInbound.created_at,
            MaterialInbound.inbound_date,
        )
        row_version_expr = literal_column('xmin::text')
        async with AsyncSessionLocal() as db:
            total_result = await db.execute(
                select(func.count()).select_from(MaterialInbound).where(func.coalesce(MaterialInbound.is_deleted, 0) == 0)
            )
            rows_result = await db.execute(
                select(
                    MaterialInbound.id,
                    MaterialInbound.inbound_no,
                    MaterialInbound.order_no,
                    MaterialInbound.partner_name,
                    MaterialInbound.warehouse,
                    MaterialInbound.inbound_type,
                    MaterialInbound.processor_inbound_target,
                    MaterialInbound.status,
                    MaterialInbound.inspect_result,
                    MaterialInbound.total_quantity,
                    MaterialInbound.total_amount,
                    MaterialInbound.inbound_date,
                    MaterialInbound.created_at,
                    MaterialInbound.updated_at,
                    changed_at_expr.label('changed_at'),
                    row_version_expr.label('row_version'),
                )
                .where(func.coalesce(MaterialInbound.is_deleted, 0) == 0)
                .order_by(MaterialInbound.id.desc())
            )
        rows = [dict(row) for row in rows_result.mappings().all()]
        signature_rows = [
            {
                'id': int(row.get('id') or 0),
                'row_version': str(row.get('row_version') or ''),
                'inbound_no': row.get('inbound_no'),
                'order_no': row.get('order_no'),
                'partner_name': row.get('partner_name'),
                'warehouse': row.get('warehouse'),
                'inbound_type': row.get('inbound_type'),
                'processor_inbound_target': row.get('processor_inbound_target'),
                'status': row.get('status'),
                'inspect_result': row.get('inspect_result'),
                'total_quantity': cls._normalize_decimal(row.get('total_quantity')),
                'total_amount': cls._normalize_decimal(row.get('total_amount')),
                'changed_at': cls._format_time(row.get('changed_at')),
            }
            for row in rows
        ]
        latest_row = cls.serialize_row(rows[0]) if rows else None
        return {
            'row_count': int(total_result.scalar() or 0),
            'signature': json.dumps(signature_rows, ensure_ascii=False, sort_keys=True),
            'latest_row': latest_row,
            'rows': rows,
        }

    @classmethod
    def _resolve_changed_row(cls, previous: dict[str, Any], current: dict[str, Any], action: str) -> dict[str, Any] | None:
        previous_rows = previous.get('rows') or []
        current_rows = current.get('rows') or []
        previous_map = {int(row.get('id') or 0): row for row in previous_rows}
        current_map = {int(row.get('id') or 0): row for row in current_rows}

        if action == 'created':
            for row in current_rows:
                row_id = int(row.get('id') or 0)
                if row_id not in previous_map:
                    return cls.serialize_row(row)
        elif action == 'deleted':
            for row in previous_rows:
                row_id = int(row.get('id') or 0)
                if row_id not in current_map:
                    return cls.serialize_row(row)
        else:
            for row in current_rows:
                row_id = int(row.get('id') or 0)
                previous_row = previous_map.get(row_id)
                if not previous_row:
                    continue
                if str(previous_row.get('row_version') or '') != str(row.get('row_version') or ''):
                    return cls.serialize_row(row)
        return current.get('latest_row')

    @classmethod
    def _resolve_table_change_action(cls, previous: dict[str, Any], current: dict[str, Any]) -> str:
        if current.get('row_count', 0) > previous.get('row_count', 0):
            return 'created'
        if current.get('row_count', 0) < previous.get('row_count', 0):
            return 'deleted'
        return 'updated'

    @classmethod
    async def _watch_material_inbound_table(cls, poll_interval: float = 2.0, retry_interval: float = 5.0) -> None:
        baseline: dict[str, Any] | None = None
        while True:
            try:
                current = await cls._capture_table_snapshot()
                if baseline is None:
                    baseline = current
                elif (
                    current.get('row_count') != baseline.get('row_count')
                    or current.get('signature') != baseline.get('signature')
                ):
                    action = cls._resolve_table_change_action(baseline, current)
                    changed_row = cls._resolve_changed_row(baseline, current, action)
                    logger.info(
                        'material inbound table changed: '
                        f"action={action}, previous_count={baseline.get('row_count')} current_count={current.get('row_count')}, "
                        f"row_id={(changed_row or {}).get('id')}"
                    )
                    await cls.broadcast_change(
                        action=action,
                        row=changed_row,
                    )
                    baseline = current
                await asyncio.sleep(poll_interval)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning(f'material inbound table watcher failed, retry in {retry_interval}s: {exc}')
                await asyncio.sleep(retry_interval)

    @classmethod
    async def start_table_watch(cls) -> None:
        if cls._table_watch_task and not cls._table_watch_task.done():
            return
        cls._table_watch_task = asyncio.create_task(cls._watch_material_inbound_table())
        logger.info('物料入库表监听已启动')

    @classmethod
    async def stop_table_watch(cls) -> None:
        if not cls._table_watch_task:
            return
        cls._table_watch_task.cancel()
        try:
            await cls._table_watch_task
        except asyncio.CancelledError:
            pass
        finally:
            cls._table_watch_task = None
        logger.info('物料入库表监听已停止')

    @classmethod
    def build_event(cls, *, action: str, row: dict[str, Any] | None, operator_name: str | None = None) -> dict[str, Any]:
        action_label = ACTION_LABELS.get(action, '变更')
        inbound_no = (row or {}).get('inboundNo') or '-'
        operator_text = f'，操作人：{operator_name}' if operator_name else ''
        message = f'有一条物料入库提醒：入库单 {inbound_no} 已{action_label}{operator_text}。'
        return {
            'event': 'material_inbound_changed',
            'data': {
                'title': '有一条物料入库提醒',
                'message': message,
                'action': action,
                'actionLabel': action_label,
                'operatorName': operator_name,
                'changedAt': cls._format_time(datetime.now()),
                'row': row,
            },
        }

    @classmethod
    async def broadcast_event(cls, payload: dict[str, Any]) -> None:
        async with cls._lock:
            targets = list(cls._connections)
        if not targets:
            return
        stale_connections: list[WebSocket] = []
        for websocket in targets:
            try:
                await websocket.send_json(payload)
            except Exception:
                stale_connections.append(websocket)
        if stale_connections:
            async with cls._lock:
                for websocket in stale_connections:
                    cls._connections.discard(websocket)
        logger.info(f'material inbound websocket broadcast sent, count={len(targets) - len(stale_connections)}')

    @classmethod
    async def broadcast_change(
        cls,
        *,
        action: str,
        row: dict[str, Any] | None,
        operator_name: str | None = None,
    ) -> None:
        payload = cls.build_event(action=action, row=row, operator_name=operator_name)
        await cls.broadcast_event(payload)
