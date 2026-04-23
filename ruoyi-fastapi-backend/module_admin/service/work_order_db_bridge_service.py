from __future__ import annotations

import argparse
import asyncio
import importlib.util
import os
import sys
from pathlib import Path
from threading import Lock
from types import ModuleType
from typing import Any

from config.env import DataBaseConfig
from utils.log_util import logger


class WorkOrderDbBridgeService:
    _bridge_module: ModuleType | None = None
    _bridge_module_lock: Lock = Lock()

    @classmethod
    async def sync_work_orders(cls, order_ids: list[int]) -> dict[str, Any]:
        normalized_order_ids = cls._normalize_order_ids(order_ids)
        if not normalized_order_ids:
            return cls._build_result(
                enabled=True,
                attempted_count=0,
                succeeded_count=0,
                failed_count=0,
                success=True,
                message='本次没有需要同步到远端的工单',
            )

        if DataBaseConfig.db_type != 'postgresql':
            logger.warning('当前本地数据库类型不是 PostgreSQL，跳过工单远端同步')
            return cls._build_result(
                enabled=False,
                attempted_count=len(normalized_order_ids),
                succeeded_count=0,
                failed_count=0,
                success=False,
                message='当前本地数据库不是 PostgreSQL，已跳过远端同步',
            )

        return await asyncio.to_thread(cls._sync_work_orders_sync, normalized_order_ids)

    @classmethod
    async def delete_work_orders(cls, delete_targets: list[dict[str, Any]]) -> dict[str, Any]:
        normalized_targets = cls._normalize_delete_targets(delete_targets)
        if not normalized_targets:
            return cls._build_result(
                enabled=True,
                attempted_count=0,
                succeeded_count=0,
                failed_count=0,
                success=True,
                message='本次没有需要删除的远端工单桥接数据',
            )

        if DataBaseConfig.db_type != 'postgresql':
            logger.warning('当前本地数据库类型不是 PostgreSQL，跳过工单远端删除')
            return cls._build_result(
                enabled=False,
                attempted_count=len(normalized_targets),
                succeeded_count=0,
                failed_count=0,
                success=False,
                message='当前本地数据库不是 PostgreSQL，已跳过远端删除',
            )

        return await asyncio.to_thread(cls._delete_work_orders_sync, normalized_targets)

    @classmethod
    def _sync_work_orders_sync(cls, order_ids: list[int]) -> dict[str, Any]:
        bridge = cls._load_bridge_module()
        args = cls._build_bridge_args(bridge)
        succeeded_orders: list[dict[str, Any]] = []
        failed_orders: list[dict[str, Any]] = []

        try:
            with bridge.db_conn(bridge.local_conn_kwargs(args)) as local_conn, bridge.db_conn(
                bridge.remote_conn_kwargs(args)
            ) as remote_conn:
                for order_id in order_ids:
                    try:
                        result = bridge.sync_by_order_id(local_conn, remote_conn, order_id, dry_run=False)
                        remote_conn.commit()
                        succeeded_orders.append(
                            {
                                'orderId': order_id,
                                'orderNo': result.order_no,
                                'remoteWorkId': result.remote_work_id,
                                'itemCount': result.item_count,
                                'demandCount': result.demand_count,
                                'operationPCount': result.operation_p_count,
                                'operationplanCount': result.operationplan_count,
                            }
                        )
                    except Exception as exc:
                        remote_conn.rollback()
                        failed_orders.append({'orderId': order_id, 'error': str(exc)})
                        logger.warning('工单远端同步失败 order_id={} error={}', order_id, exc)
        except Exception as exc:
            logger.exception('工单远端同步执行异常: {}', exc)
            return cls._build_result(
                enabled=True,
                attempted_count=len(order_ids),
                succeeded_count=0,
                failed_count=len(order_ids),
                success=False,
                message=f'远端同步执行异常：{exc}',
                failed_orders=[{'orderId': order_id, 'error': str(exc)} for order_id in order_ids],
            )

        succeeded_count = len(succeeded_orders)
        failed_count = len(failed_orders)
        success = failed_count == 0
        if success:
            message = f'远端同步成功，共同步 {succeeded_count} 张工单'
        elif succeeded_count > 0:
            message = f'远端同步部分成功：成功 {succeeded_count} 张，失败 {failed_count} 张'
        else:
            message = f'远端同步失败，共失败 {failed_count} 张工单'

        return cls._build_result(
            enabled=True,
            attempted_count=len(order_ids),
            succeeded_count=succeeded_count,
            failed_count=failed_count,
            success=success,
            message=message,
            succeeded_orders=succeeded_orders,
            failed_orders=failed_orders,
        )

    @classmethod
    def _delete_work_orders_sync(cls, delete_targets: list[dict[str, Any]]) -> dict[str, Any]:
        bridge = cls._load_bridge_module()
        args = cls._build_bridge_args(bridge)
        succeeded_orders: list[dict[str, Any]] = []

        try:
            with bridge.db_conn(bridge.remote_conn_kwargs(args)) as remote_conn:
                for target in delete_targets:
                    result = bridge.delete_remote_work_order_artifacts(
                        remote_conn,
                        order_no=target['orderNo'],
                        local_order_id=target.get('localOrderId'),
                        item_name=target.get('itemName'),
                        delete_item_master=bool(target.get('deleteItemMaster')),
                    )
                    succeeded_orders.append(
                        {
                            'orderId': target.get('orderId'),
                            'orderNo': target['orderNo'],
                            'workOrderDeleted': result.get('workOrderDeleted', 0),
                            'demandDeleted': result.get('demandDeleted', 0),
                            'operationPDeleted': result.get('operationPDeleted', 0),
                            'operationplanDeleted': result.get('operationplanDeleted', 0),
                            'itemDeleted': result.get('itemDeleted', 0),
                        }
                    )
                remote_conn.commit()
        except Exception as exc:
            logger.exception('工单远端删除执行异常: {}', exc)
            return cls._build_result(
                enabled=True,
                attempted_count=len(delete_targets),
                succeeded_count=0,
                failed_count=len(delete_targets),
                success=False,
                message=f'远端删除执行异常：{exc}',
                failed_orders=[
                    {
                        'orderId': target.get('orderId'),
                        'orderNo': target.get('orderNo'),
                        'error': str(exc),
                    }
                    for target in delete_targets
                ],
            )

        return cls._build_result(
            enabled=True,
            attempted_count=len(delete_targets),
            succeeded_count=len(succeeded_orders),
            failed_count=0,
            success=True,
            message=f'远端桥接数据删除成功，共处理 {len(succeeded_orders)} 张工单',
            succeeded_orders=succeeded_orders,
            failed_orders=[],
        )

    @classmethod
    def _normalize_order_ids(cls, order_ids: list[int]) -> list[int]:
        normalized_order_ids: list[int] = []
        seen_order_ids: set[int] = set()
        for order_id in order_ids:
            try:
                normalized_order_id = int(order_id)
            except (TypeError, ValueError):
                continue
            if normalized_order_id <= 0 or normalized_order_id in seen_order_ids:
                continue
            seen_order_ids.add(normalized_order_id)
            normalized_order_ids.append(normalized_order_id)
        return normalized_order_ids

    @classmethod
    def _normalize_delete_targets(cls, delete_targets: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
        normalized_targets: list[dict[str, Any]] = []
        seen_order_nos: set[str] = set()
        for item in delete_targets or []:
            if not isinstance(item, dict):
                continue
            order_no = str(item.get('orderNo') or '').strip()
            if not order_no or order_no in seen_order_nos:
                continue
            seen_order_nos.add(order_no)
            normalized_targets.append(
                {
                    'orderId': item.get('orderId'),
                    'orderNo': order_no,
                    'localOrderId': item.get('localOrderId'),
                    'itemName': str(item.get('itemName') or '').strip() or None,
                    'deleteItemMaster': bool(item.get('deleteItemMaster')),
                }
            )
        return normalized_targets

    @classmethod
    def _load_bridge_module(cls) -> ModuleType:
        if cls._bridge_module is not None:
            return cls._bridge_module

        with cls._bridge_module_lock:
            if cls._bridge_module is not None:
                return cls._bridge_module

            script_path = Path(__file__).resolve().parents[2] / 'scripts' / 'work_order_db_bridge.py'
            if not script_path.exists():
                raise FileNotFoundError(f'桥接脚本不存在: {script_path}')

            spec = importlib.util.spec_from_file_location('work_order_db_bridge_runtime', script_path)
            if spec is None or spec.loader is None:
                raise ImportError(f'无法加载桥接脚本: {script_path}')

            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            cls._bridge_module = module
            return module

    @classmethod
    def _build_bridge_args(cls, bridge: ModuleType) -> argparse.Namespace:
        return argparse.Namespace(
            command='sync',
            dry_run=False,
            local_host=DataBaseConfig.db_host,
            local_port=DataBaseConfig.db_port,
            local_db=DataBaseConfig.db_database,
            local_user=DataBaseConfig.db_username,
            local_password=DataBaseConfig.db_password,
            # Use dedicated work-order bridge connection settings first.
            # This avoids accidentally reusing REMOTE_PG_* from the cost-accounting DB.
            remote_host=cls._env_or_default('WORK_ORDER_BRIDGE_REMOTE_PG_HOST', DataBaseConfig.db_host),
            remote_port=cls._env_int_or_default('WORK_ORDER_BRIDGE_REMOTE_PG_PORT', DataBaseConfig.db_port),
            remote_db=cls._env_or_default('WORK_ORDER_BRIDGE_REMOTE_PG_DB', 'postgres'),
            remote_user=cls._env_or_default('WORK_ORDER_BRIDGE_REMOTE_PG_USER', DataBaseConfig.db_username),
            remote_password=cls._env_or_default('WORK_ORDER_BRIDGE_REMOTE_PG_PASSWORD', DataBaseConfig.db_password),
            order_id=[],
            order_no=[],
            latest=0,
        )

    @classmethod
    def _build_result(
        cls,
        *,
        enabled: bool,
        attempted_count: int,
        succeeded_count: int,
        failed_count: int,
        success: bool,
        message: str,
        succeeded_orders: list[dict[str, Any]] | None = None,
        failed_orders: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return {
            'enabled': enabled,
            'attemptedCount': attempted_count,
            'succeededCount': succeeded_count,
            'failedCount': failed_count,
            'success': success,
            'message': message,
            'succeededOrders': succeeded_orders or [],
            'failedOrders': failed_orders or [],
        }

    @staticmethod
    def _env_or_default(env_name: str, default: Any) -> Any:
        value = os.getenv(env_name)
        if value is None:
            return default
        text = str(value).strip()
        return text if text != '' else default

    @classmethod
    def _env_int_or_default(cls, env_name: str, default: Any) -> int:
        value = os.getenv(env_name)
        if value is None or str(value).strip() == '':
            return int(default)
        try:
            return int(str(value).strip())
        except (TypeError, ValueError):
            return int(default)
