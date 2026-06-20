from __future__ import annotations

import argparse
import json
import os
import re
import select
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from typing import Any, Iterable

import psycopg2
from psycopg2.extras import RealDictCursor

try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None


SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
if load_dotenv:
    for env_name in ('.env', '.env.dev', '.env.prod'):
        env_path = BACKEND_DIR / env_name
        if env_path.exists():
            load_dotenv(dotenv_path=env_path, override=False)
            break


def env_or(default: str, *keys: str) -> str:
    for key in keys:
        value = os.getenv(key)
        if value is not None and str(value).strip() != '':
            return str(value).strip()
    return default


def env_or_int(default: int, *keys: str) -> int:
    for key in keys:
        value = os.getenv(key)
        if value is None:
            continue
        text = str(value).strip()
        if text == '':
            continue
        try:
            return int(text)
        except ValueError:
            continue
    return default


DB_FALLBACKS = {
    'host': env_or('192.168.3.56', 'DB_HOST'),
    'port': env_or_int(5432, 'DB_PORT'),
    'dbname': env_or('postgres', 'DB_DATABASE'),
    'user': env_or('postgres', 'DB_USERNAME'),
    'password': env_or('123', 'DB_PASSWORD'),
}

REMOTE_DB_FALLBACKS = {
    'host': env_or('192.168.3.56', 'WORK_ORDER_BRIDGE_REMOTE_PG_HOST'),
    'port': env_or_int(5432, 'WORK_ORDER_BRIDGE_REMOTE_PG_PORT'),
    'dbname': env_or('postgres', 'WORK_ORDER_BRIDGE_REMOTE_PG_DB'),
    'user': env_or('postgres', 'WORK_ORDER_BRIDGE_REMOTE_PG_USER'),
    'password': env_or('123', 'WORK_ORDER_BRIDGE_REMOTE_PG_PASSWORD'),
}


LOCAL_DEFAULTS = {
    'host': env_or(DB_FALLBACKS['host'], 'LOCAL_PG_HOST'),
    'port': env_or_int(DB_FALLBACKS['port'], 'LOCAL_PG_PORT'),
    'dbname': env_or(DB_FALLBACKS['dbname'], 'LOCAL_PG_DB'),
    'user': env_or(DB_FALLBACKS['user'], 'LOCAL_PG_USER'),
    'password': env_or(DB_FALLBACKS['password'], 'LOCAL_PG_PASSWORD'),
}

REMOTE_DEFAULTS = {
    'host': REMOTE_DB_FALLBACKS['host'],
    'port': REMOTE_DB_FALLBACKS['port'],
    'dbname': REMOTE_DB_FALLBACKS['dbname'],
    'user': REMOTE_DB_FALLBACKS['user'],
    'password': REMOTE_DB_FALLBACKS['password'],
}

NOTIFY_CHANNEL = 'work_order_generated'
QUALITY_OPERATION_KEYWORDS = ('\u8d28\u68c0', '\u68c0\u9a8c', '\u68c0\u67e5')
OUTSOURCED_PROCESS_TYPES = {'PTR', 'ZKR', 'SL', 'CSL', 'NH', 'CJNH', 'PVD', 'DYG', 'DLC', 'NHGL'}
KNOWN_PROCESS_TYPES = {
    'S', 'SS', 'SS_PIN', 'CM', 'JM', 'M', 'PM', 'YM', 'MZ',
    'Z', 'DG', 'WE', 'WZ', 'WC', 'EDM', 'DK', 'QC', 'BH', 'DH', 'PG',
    *OUTSOURCED_PROCESS_TYPES,
}
PROCESS_NAME_TO_CODE = {
    '\u666e\u901a\u70ed\u5904\u7406': 'PTR',
    '\u70ed\u5904\u7406': 'PTR',
    '\u771f\u7a7a\u70ed\u5904\u7406': 'ZKR',
    '\u6df1\u51b7\u70ed\u5904\u7406': 'SL',
    '\u6df1\u51b7': 'SL',
    '\u8d85\u6df1\u51b7\u70ed\u5904\u7406': 'CSL',
    '\u8d85\u6df1\u51b7': 'CSL',
    '\u6c2e\u5316': 'NH',
    '\u8d85\u7ea7\u6c2e\u5316': 'CJNH',
}
ENABLE_SYNC_WORK_ORDER = True
ENABLE_SYNC_ITEM = True
ENABLE_SYNC_DEMAND = True
ENABLE_SYNC_OPERATION_P = True
ENABLE_SYNC_OPERATIONPLAN = False
AUTO_CREATE_REMOTE_ITEM_MASTER = False


@dataclass
class SyncResult:
    order_no: str
    remote_work_id: str
    item_count: int
    demand_count: int
    operation_p_count: int
    operationplan_count: int
    dry_run: bool = False


def log(message: str) -> None:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'[{now}] {message}', flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Temporary bridge: listen to local work_order inserts and sync them to the remote PostgreSQL.'
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    listen_parser = subparsers.add_parser('listen', help='Listen to PostgreSQL NOTIFY and sync automatically.')
    sync_parser = subparsers.add_parser('sync', help='Sync specific work orders manually.')

    for subparser in (listen_parser, sync_parser):
        add_db_args(subparser)
        subparser.add_argument('--dry-run', action='store_true', help='Validate and print payloads without writing remote DB.')

    sync_parser.add_argument('--order-id', type=int, action='append', default=[], help='Local work_order.id to sync.')
    sync_parser.add_argument('--order-no', action='append', default=[], help='Local work_order.order_no to sync.')
    sync_parser.add_argument(
        '--latest',
        type=int,
        default=0,
        help='Sync the latest N local work orders when no explicit order id/order no is provided.',
    )
    return parser.parse_args()


def add_db_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument('--local-host', default=LOCAL_DEFAULTS['host'])
    parser.add_argument('--local-port', type=int, default=LOCAL_DEFAULTS['port'])
    parser.add_argument('--local-db', default=LOCAL_DEFAULTS['dbname'])
    parser.add_argument('--local-user', default=LOCAL_DEFAULTS['user'])
    parser.add_argument('--local-password', default=LOCAL_DEFAULTS['password'])
    parser.add_argument('--remote-host', default=REMOTE_DEFAULTS['host'])
    parser.add_argument('--remote-port', type=int, default=REMOTE_DEFAULTS['port'])
    parser.add_argument('--remote-db', default=REMOTE_DEFAULTS['dbname'])
    parser.add_argument('--remote-user', default=REMOTE_DEFAULTS['user'])
    parser.add_argument('--remote-password', default=REMOTE_DEFAULTS['password'])


def local_conn_kwargs(args: argparse.Namespace) -> dict[str, Any]:
    return {
        'host': args.local_host,
        'port': args.local_port,
        'dbname': args.local_db,
        'user': args.local_user,
        'password': args.local_password,
    }


def remote_conn_kwargs(args: argparse.Namespace) -> dict[str, Any]:
    return {
        'host': args.remote_host,
        'port': args.remote_port,
        'dbname': args.remote_db,
        'user': args.remote_user,
        'password': args.remote_password,
    }


def is_same_database(local_conn, remote_conn) -> bool:
    local_params = local_conn.get_dsn_parameters()
    remote_params = remote_conn.get_dsn_parameters()
    keys = ('host', 'port', 'dbname', 'user')
    return all(str(local_params.get(key) or '').strip() == str(remote_params.get(key) or '').strip() for key in keys)


@contextmanager
def db_conn(conn_kwargs: dict[str, Any], *, autocommit: bool = False):
    conn = psycopg2.connect(connect_timeout=5, **conn_kwargs)
    conn.autocommit = autocommit
    try:
        yield conn
    finally:
        conn.close()


def fetch_table_columns(conn, table_name: str, schema: str = 'public') -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            """,
            (schema, table_name),
        )
        return {str(row[0]) for row in cur.fetchall()}


def resolve_existing_master_name(
    remote_conn,
    table_name: str,
    preferred_value: Any,
    *,
    fallback_to_first: bool = True,
) -> str | None:
    allowed_tables = {'customer', 'item', 'location'}
    if table_name not in allowed_tables:
        raise ValueError(f'Unsupported master table: {table_name}')

    preferred_text = str(preferred_value or '').strip()
    with remote_conn.cursor() as cur:
        if preferred_text:
            cur.execute(
                f"""
                SELECT name
                FROM public.{table_name}
                WHERE name = %s
                LIMIT 1
                """,
                (preferred_text,),
            )
            row = cur.fetchone()
            if row and row[0]:
                return str(row[0])

        if fallback_to_first:
            cur.execute(
                f"""
                SELECT name
                FROM public.{table_name}
                ORDER BY name ASC
                LIMIT 1
                """
            )
            row = cur.fetchone()
            if row and row[0]:
                return str(row[0])
    return None


def build_remote_item_name(work_order: dict[str, Any]) -> str:
    bridge_item_name = str(work_order.get('bridge_item_name') or '').strip()
    if bridge_item_name:
        return bridge_item_name
    mold_no = str(work_order.get('mold_no') or '').strip()
    part_no = str(work_order.get('part_no') or '').strip()
    part_id = str(work_order.get('part_id') or '').strip()
    order_no = str(work_order.get('order_no') or '').strip()

    candidates = [
        f'{mold_no}-{part_no}' if mold_no and part_no else '',
        part_no,
        part_id,
        order_no,
    ]
    for candidate in candidates:
        normalized = str(candidate or '').strip()
        if normalized:
            return normalized
    raise ValueError('Cannot build remote item name: work order has no mold_no/part_no/part_id/order_no.')


def text_or_none(value: Any) -> str | None:
    text = str(value or '').strip()
    return text or None


def decimal_or_none(value: Any) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return Decimal(text)
    except Exception:
        return None


def parse_dimension_triplet(value: Any) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
    text = str(value or '').strip()
    if not text:
        return None, None, None
    matches = re.findall(r'-?\d+(?:\.\d+)?', text)
    if len(matches) < 3:
        return None, None, None
    parsed = [decimal_or_none(item) for item in matches[:3]]
    return parsed[0], parsed[1], parsed[2]


def build_material_hardness_value(work_order: dict[str, Any]) -> str | None:
    return text_or_none(work_order.get('material'))


def resolve_item_dimensions(
    work_order: dict[str, Any],
) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
    length = decimal_or_none(work_order.get('length'))
    width = decimal_or_none(work_order.get('width'))
    height = decimal_or_none(work_order.get('height'))
    parsed_x, parsed_y, parsed_z = parse_dimension_triplet(work_order.get('dimension'))
    return (
        length if length is not None else parsed_x,
        width if width is not None else parsed_y,
        height if height is not None else parsed_z,
    )


def build_remote_item_payload(item_name: str, work_order: dict[str, Any]) -> dict[str, Any]:
    project_no = str(work_order.get('project_no') or '').strip()
    mold_no = str(work_order.get('mold_no') or '').strip()
    part_no = str(work_order.get('part_no') or '').strip()
    part_name = str(work_order.get('part_name') or '').strip()
    process_id = str(work_order.get('process_id') or '').strip()
    quantity = decimal_to_int(work_order.get('part_quantity'))
    if quantity is None:
        quantity = decimal_to_int(work_order.get('plan_quantity'))
    now = datetime.now()
    material_hardness = build_material_hardness_value(work_order)
    weight = decimal_or_none(work_order.get('part_weight'))
    dimension_x, dimension_y, dimension_z = resolve_item_dimensions(work_order)

    detail_segments = [part_name or part_no or item_name]
    if project_no:
        detail_segments.append(f'项目:{project_no}')
    if mold_no:
        detail_segments.append(f'模具:{mold_no}')
    if part_no:
        detail_segments.append(f'零件:{part_no}')

    return {
        'name': item_name,
        'description': part_name or None,
        'category': '模具零件',
        'subcategory': project_no or 'default',
        'quantity': quantity,
        'source': 'ruoyi_bridge',
        'lastmodified': now,
        'type': mold_no or None,
        'part_code': part_no or None,
        'process_id': process_id or None,
        'material_hardness': material_hardness,
        'weight': weight,
        'dimension_x': dimension_x,
        'dimension_y': dimension_y,
        'dimension_z': dimension_z,
    }


def upsert_remote_item_master(
    remote_conn,
    remote_item_columns: set[str],
    item_name: str,
    work_order: dict[str, Any],
) -> bool:
    normalized_item_name = str(item_name or '').strip()
    if not normalized_item_name or not remote_item_columns or 'name' not in remote_item_columns:
        return False

    now = datetime.now()
    payload = {
        'name': normalized_item_name,
        'description': str(work_order.get('part_name') or '').strip() or None,
        'category': '模具零件',
        'part_code': str(work_order.get('part_no') or '').strip() or None,
        'source': 'ruoyi_bridge',
        'lastmodified': now,
    }
    payload = build_remote_item_payload(normalized_item_name, work_order)
    effective_payload = {
        key: value for key, value in payload.items() if key in remote_item_columns
    }
    if 'name' not in effective_payload:
        return False

    columns = list(effective_payload.keys())
    placeholders = ', '.join(['%s'] * len(columns))
    updates = ', '.join(
        [f'{column} = EXCLUDED.{column}' for column in columns if column != 'name']
    )
    if not updates:
        updates = "name = EXCLUDED.name"
    sql = f"""
        INSERT INTO public.item ({', '.join(columns)})
        VALUES ({placeholders})
        ON CONFLICT (name) DO UPDATE
        SET {updates}
    """
    with remote_conn.cursor() as cur:
        cur.execute(sql, [effective_payload[column] for column in columns])
    return True


def fetch_work_order_by_id(local_conn, order_id: int) -> dict[str, Any] | None:
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                wo.*,
                m.project_no,
                m.project_id,
                p.quantity AS part_quantity,
                p.material,
                p.hardness,
                p.dimension,
                p.length,
                p.width,
                p.height,
                p.weight AS part_weight
            FROM work_order wo
            LEFT JOIN mold m ON m.id = wo.mold_id
            LEFT JOIN part p ON p.id = wo.part_id
            WHERE wo.id = %s
              AND COALESCE(wo.is_deleted, 0) = 0
            """,
            (order_id,),
        )
        return cur.fetchone()


def fetch_work_order_by_no(local_conn, order_no: str) -> dict[str, Any] | None:
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                wo.*,
                m.project_no,
                m.project_id,
                p.quantity AS part_quantity,
                p.material,
                p.hardness,
                p.dimension,
                p.length,
                p.width,
                p.height,
                p.weight AS part_weight
            FROM work_order wo
            LEFT JOIN mold m ON m.id = wo.mold_id
            LEFT JOIN part p ON p.id = wo.part_id
            WHERE wo.order_no = %s
              AND COALESCE(wo.is_deleted, 0) = 0
            """,
            (order_no,),
        )
        return cur.fetchone()


def fetch_work_orders_by_order_no(
    local_conn,
    order_no: str,
    mold_id: int | None = None,
) -> list[dict[str, Any]]:
    normalized_order_no = str(order_no or '').strip()
    if not normalized_order_no:
        return []
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        if mold_id is None:
            cur.execute(
                """
                SELECT
                    wo.*,
                    m.project_no,
                    m.project_id,
                    p.quantity AS part_quantity,
                    p.material,
                    p.hardness,
                    p.dimension,
                    p.length,
                    p.width,
                    p.height,
                    p.weight AS part_weight
                FROM work_order wo
                LEFT JOIN mold m ON m.id = wo.mold_id
                LEFT JOIN part p ON p.id = wo.part_id
                WHERE wo.order_no = %s
                  AND COALESCE(wo.is_deleted, 0) = 0
                ORDER BY wo.id ASC
                """,
                (normalized_order_no,),
            )
        else:
            cur.execute(
                """
                SELECT
                    wo.*,
                    m.project_no,
                    m.project_id,
                    p.quantity AS part_quantity,
                    p.material,
                    p.hardness,
                    p.dimension,
                    p.length,
                    p.width,
                    p.height,
                    p.weight AS part_weight
                FROM work_order wo
                LEFT JOIN mold m ON m.id = wo.mold_id
                LEFT JOIN part p ON p.id = wo.part_id
                WHERE wo.order_no = %s
                  AND wo.mold_id = %s
                  AND COALESCE(wo.is_deleted, 0) = 0
                ORDER BY wo.id ASC
                """,
                (normalized_order_no, mold_id),
            )
        return list(cur.fetchall())


def fetch_latest_work_order_by_mold_part(local_conn, mold_id: int | None, part_id: int | None) -> dict[str, Any] | None:
    if mold_id is None or part_id is None:
        return None
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                wo.*,
                m.project_no,
                m.project_id,
                p.quantity AS part_quantity,
                p.material,
                p.hardness,
                p.dimension,
                p.length,
                p.width,
                p.height,
                p.weight AS part_weight
            FROM work_order wo
            LEFT JOIN mold m ON m.id = wo.mold_id
            LEFT JOIN part p ON p.id = wo.part_id
            WHERE wo.mold_id = %s
              AND wo.part_id = %s
              AND COALESCE(wo.is_deleted, 0) = 0
            ORDER BY wo.id DESC
            LIMIT 1
            """,
            (mold_id, part_id),
        )
        return cur.fetchone()


def fetch_part_shared_steel_requirement(local_conn, mold_id: int | None, part_id: int | None) -> dict[str, Any] | None:
    if mold_id is None or part_id is None:
        return None
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                mr.id,
                mr.mold_id,
                mr.part_id,
                mr.scope_type,
                mr.shared_group_code,
                mr.board_part_code,
                mr.board_part_name,
                mr.material_id,
                mr.material_no,
                mr.material_name
            FROM material_requirement mr
            WHERE mr.mold_id = %s
              AND mr.part_id = %s
              AND COALESCE(mr.is_deleted, 0) = 0
              AND mr.scope_type = 'shared_group'
            ORDER BY mr.id ASC
            LIMIT 1
            """,
            (mold_id, part_id),
        )
        return cur.fetchone()


def fetch_shared_group_parts(local_conn, mold_id: int | None, shared_group_code: str | None) -> list[dict[str, Any]]:
    normalized_group_code = str(shared_group_code or '').strip()
    if mold_id is None or not normalized_group_code:
        return []
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                mr.part_id,
                p.part_no,
                p.part_name,
                p.weight AS part_weight,
                mr.board_part_code,
                mr.board_part_name
            FROM material_requirement mr
            LEFT JOIN part p ON p.id = mr.part_id
            WHERE mr.mold_id = %s
              AND mr.shared_group_code = %s
              AND mr.scope_type = 'shared_group'
              AND COALESCE(mr.is_deleted, 0) = 0
            GROUP BY
                mr.part_id,
                p.part_no,
                p.part_name,
                p.weight,
                mr.board_part_code,
                mr.board_part_name
            ORDER BY
                CASE WHEN COALESCE(p.part_no, '') = COALESCE(mr.board_part_code, '') THEN 0 ELSE 1 END,
                COALESCE(p.part_no, '') ASC,
                COALESCE(mr.part_id, 0) ASC
            """,
            (mold_id, normalized_group_code),
        )
        return list(cur.fetchall())


def build_remote_sync_work_order(local_conn, work_order: dict[str, Any]) -> dict[str, Any]:
    bridge_work_order = dict(work_order)
    shared_requirement = fetch_part_shared_steel_requirement(
        local_conn,
        work_order.get('mold_id'),
        work_order.get('part_id'),
    )
    if not shared_requirement:
        bridge_work_order['steel_material'] = bridge_work_order.get('part_no')
        bridge_work_order['bridge_item_name'] = build_remote_item_name(bridge_work_order)
        bridge_work_order['demand_item_name'] = bridge_work_order['bridge_item_name']
        bridge_work_order['related_part_codes'] = str(bridge_work_order.get('part_no') or '').strip() or None
        bridge_work_order['related_part_names'] = str(bridge_work_order.get('part_name') or '').strip() or None
        bridge_work_order['is_shared_steel_group'] = False
        return bridge_work_order

    board_part_code = str(shared_requirement.get('board_part_code') or '').strip()
    board_part_name = str(shared_requirement.get('board_part_name') or '').strip()
    shared_group_code = str(shared_requirement.get('shared_group_code') or '').strip()
    shared_parts = fetch_shared_group_parts(local_conn, work_order.get('mold_id'), shared_group_code)
    part_codes = [str(item.get('part_no') or '').strip() for item in shared_parts if str(item.get('part_no') or '').strip()]
    part_names = [str(item.get('part_name') or '').strip() for item in shared_parts if str(item.get('part_name') or '').strip()]
    board_part_id = next(
        (
            int(item.get('part_id'))
            for item in shared_parts
            if item.get('part_id') is not None and str(item.get('part_no') or '').strip() == board_part_code
        ),
        None,
    )
    anchor_work_order = fetch_latest_work_order_by_mold_part(local_conn, work_order.get('mold_id'), board_part_id) or work_order
    bridge_work_order = dict(work_order)
    bridge_work_order['bridge_item_name'] = build_remote_item_name(work_order)
    bridge_work_order['demand_item_name'] = build_remote_item_name(anchor_work_order)
    bridge_work_order['related_part_codes'] = ','.join(part_codes) if part_codes else bridge_work_order.get('part_no')
    bridge_work_order['related_part_names'] = '、'.join(part_names) if part_names else bridge_work_order.get('part_name')
    bridge_work_order['steel_material'] = board_part_code or bridge_work_order.get('part_no')
    bridge_work_order['steel_main_part_name'] = board_part_name or bridge_work_order.get('part_name')
    bridge_work_order['shared_group_code'] = shared_group_code or None
    bridge_work_order['is_shared_steel_group'] = True
    bridge_work_order['source_order_no'] = work_order.get('order_no')
    bridge_work_order['source_order_id'] = work_order.get('id')
    group_work_orders = fetch_work_orders_by_order_no(
        local_conn,
        bridge_work_order.get('order_no'),
        work_order.get('mold_id'),
    )
    group_work_order_map = {
        int(item.get('part_id')): item
        for item in group_work_orders
        if item.get('part_id') is not None
    }
    shared_demand_parts: list[dict[str, Any]] = []
    for shared_part in shared_parts:
        shared_part_id = shared_part.get('part_id')
        shared_part_no = str(shared_part.get('part_no') or '').strip() or None
        shared_part_name = str(shared_part.get('part_name') or '').strip() or None
        shared_order = None
        if shared_part_id is not None:
            shared_order = group_work_order_map.get(int(shared_part_id))
        if shared_order is None and shared_part_no and shared_part_no == str(work_order.get('part_no') or '').strip():
            shared_order = work_order
        demand_row_source = dict(shared_order or work_order)
        if shared_part_id is not None:
            demand_row_source['part_id'] = shared_part_id
        if shared_part_no:
            demand_row_source['part_no'] = shared_part_no
        if shared_part_name:
            demand_row_source['part_name'] = shared_part_name
        shared_demand_parts.append(
            {
                'part_id': shared_part_id,
                'part_no': shared_part_no or str(demand_row_source.get('part_no') or '').strip() or None,
                'part_name': shared_part_name or str(demand_row_source.get('part_name') or '').strip() or None,
                'material': text_or_none(demand_row_source.get('material')),
                'part_quantity': demand_row_source.get('part_quantity'),
                'part_weight': shared_part.get('part_weight') if shared_part.get('part_weight') is not None else demand_row_source.get('part_weight'),
                'dimension': text_or_none(demand_row_source.get('dimension')),
                'length': demand_row_source.get('length'),
                'width': demand_row_source.get('width'),
                'height': demand_row_source.get('height'),
                'plan_quantity': demand_row_source.get('plan_quantity') or work_order.get('plan_quantity') or 0,
                'required_end_time': demand_row_source.get('required_end_time') or work_order.get('required_end_time'),
                'plan_end_time': demand_row_source.get('plan_end_time') or work_order.get('plan_end_time'),
                'plan_start_time': demand_row_source.get('plan_start_time') or work_order.get('plan_start_time'),
                'created_at': demand_row_source.get('created_at') or work_order.get('created_at'),
                'bridge_item_name': build_remote_item_name(demand_row_source),
            }
        )
    bridge_work_order['shared_demand_parts'] = shared_demand_parts
    return bridge_work_order


def fetch_latest_work_order_ids(local_conn, latest: int) -> list[int]:
    if latest <= 0:
        return []
    with local_conn.cursor() as cur:
        cur.execute(
            """
            SELECT id
            FROM work_order
            WHERE COALESCE(is_deleted, 0) = 0
            ORDER BY id DESC
            LIMIT %s
            """,
            (latest,),
        )
        return [row[0] for row in cur.fetchall()]


def fetch_process_operations(local_conn, process_id: int) -> list[dict[str, Any]]:
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                po.id AS process_operation_id,
                po.sequence,
                po.hours,
                po.reserve_hours,
                op.operation_no,
                op.operation_name
            FROM process_operation po
            JOIN operation op ON op.id = po.operation_id
            WHERE po.process_id = %s
              AND COALESCE(po.is_deleted, 0) = 0
              AND COALESCE(op.is_deleted, 0) = 0
            ORDER BY po.sequence ASC, op.id ASC
            """,
            (process_id,),
        )
        return list(cur.fetchall())


def fetch_process_operation_faces(
    local_conn, process_operation_ids: list[int]
) -> dict[int, list[dict[str, Any]]]:
    if not process_operation_ids:
        return {}
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                process_operation_id,
                face_code,
                face_name,
                sequence,
                plan_hours,
                reserve_hours,
                program_requirement_code
            FROM process_operation_face
            WHERE process_operation_id = ANY(%s)
              AND COALESCE(is_deleted, 0) = 0
            ORDER BY process_operation_id ASC, sequence ASC, id ASC
            """,
            (process_operation_ids,),
        )
        rows = list(cur.fetchall())
    face_map: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        process_operation_id = int(row.get('process_operation_id') or 0)
        if process_operation_id <= 0:
            continue
        face_map.setdefault(process_operation_id, []).append(row)
    return face_map


def is_quality_operation(operation_item: dict[str, Any]) -> bool:
    operation_name = str(operation_item.get('operation_name') or '').strip().replace(' ', '')
    if not operation_name:
        return False
    return any(keyword in operation_name for keyword in QUALITY_OPERATION_KEYWORDS)


def normalize_face_code(face_code: Any) -> str | None:
    text = str(face_code or '').strip().upper()
    return text or None


def normalize_process_code(value: Any) -> str | None:
    text = str(value or '').strip().upper()
    if not text:
        return None
    return text if text in KNOWN_PROCESS_TYPES else None


def resolve_operation_process_type(operation_item: dict[str, Any]) -> str:
    for key in ('process_type', 'operation_no'):
        code = normalize_process_code(operation_item.get(key))
        if code:
            return code

    text_values = [
        str(operation_item.get(key) or '').strip()
        for key in ('parent_operation_name', 'operation_name', 'description')
    ]
    for text in text_values:
        compact_text = ''.join(text.split())
        if not compact_text:
            continue
        mapped = PROCESS_NAME_TO_CODE.get(compact_text)
        if mapped:
            return mapped
        for name, code in PROCESS_NAME_TO_CODE.items():
            if name and name in compact_text:
                return code
    return '\u6807\u51c6'


def is_outsourced_process_type(process_type: Any) -> bool:
    return str(process_type or '').strip().upper() in OUTSOURCED_PROCESS_TYPES


def resolve_face_name(face_item: dict[str, Any]) -> str | None:
    face_name = str(face_item.get('face_name') or '').strip()
    if face_name:
        return face_name
    face_code = normalize_face_code(face_item.get('face_code'))
    if face_code:
        return f'{face_code}\u9762'
    return None


def resolve_distributed_face_reserve_hours(
    base_row: dict[str, Any],
    face_rows: list[dict[str, Any]],
) -> list[Decimal]:
    if not face_rows:
        return []

    operation_total_reserve = decimal_or_none(base_row.get('reserve_hours')) or Decimal('0')
    face_reserves = [(decimal_or_none(face_item.get('reserve_hours')) or Decimal('0')) for face_item in face_rows]
    machine_change_reserve = operation_total_reserve - sum(face_reserves, Decimal('0'))
    if machine_change_reserve < 0:
        machine_change_reserve = Decimal('0')

    distributed_reserves = list(face_reserves)
    distributed_reserves[-1] = distributed_reserves[-1] + machine_change_reserve
    return distributed_reserves


def expand_dispatch_operations(local_conn, process_operations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    process_operation_ids = [
        int(item.get('process_operation_id'))
        for item in process_operations
        if item.get('process_operation_id') is not None
    ]
    face_map = fetch_process_operation_faces(local_conn, process_operation_ids)
    expanded_rows: list[dict[str, Any]] = []

    for item in process_operations:
        base_row = dict(item)
        if is_quality_operation(base_row):
            continue

        parent_operation_name = str(base_row.get('operation_name') or '').strip()
        process_operation_id = int(base_row.get('process_operation_id') or 0)
        face_rows = face_map.get(process_operation_id, [])
        if not face_rows:
            base_row['face_code'] = None
            base_row['face_name'] = None
            base_row['program_requirement_code'] = None
            base_row['parent_operation_name'] = parent_operation_name
            base_row['is_face_dispatch'] = False
            expanded_rows.append(base_row)
            continue

        distributed_reserves = resolve_distributed_face_reserve_hours(base_row, face_rows)
        for index, face_item in enumerate(face_rows):
            face_code = normalize_face_code(face_item.get('face_code'))
            face_name = resolve_face_name(face_item)
            dispatch_operation_name = parent_operation_name
            if face_name:
                dispatch_operation_name = f'{parent_operation_name} {face_name}'.strip()

            row = dict(base_row)
            row['operation_name'] = dispatch_operation_name
            row['hours'] = face_item.get('plan_hours') if face_item.get('plan_hours') is not None else base_row.get('hours')
            row['reserve_hours'] = distributed_reserves[index]
            row['face_code'] = face_code
            row['face_name'] = face_name
            row['program_requirement_code'] = face_item.get('program_requirement_code')
            row['parent_operation_name'] = parent_operation_name
            row['is_face_dispatch'] = True
            expanded_rows.append(row)

    for index, row in enumerate(expanded_rows, start=1):
        row['sequence'] = index
    return expanded_rows


def fetch_effective_bom_summary(local_conn, part_id: int | None, mold_id: int | None) -> dict[str, int]:
    part_summary = fetch_bom_summary(local_conn, 'part_id = %s', (part_id,)) if part_id else None
    if part_summary and part_summary['bom_count'] > 0:
        return part_summary
    mold_summary = fetch_bom_summary(local_conn, 'mold_id = %s AND part_id IS NULL', (mold_id,)) if mold_id else None
    if mold_summary:
        return mold_summary
    return {'bom_count': 0, 'shortage_item_count': 0}


def fetch_bom_summary(local_conn, where_clause: str, params: tuple[Any, ...]) -> dict[str, int]:
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            f"""
            WITH bom_shortage_rows AS (
                SELECT
                    b.id AS bom_id,
                    b.part_id,
                    b.mold_id,
                    GREATEST(
                        0,
                        COALESCE(SUM(COALESCE(b.quantity, 0)) OVER (PARTITION BY b.material_id ORDER BY b.id ASC), 0)
                        - COALESCE(m.stock_quantity, b.stock_quantity, 0)
                    )
                    - GREATEST(
                        0,
                        COALESCE(SUM(COALESCE(b.quantity, 0)) OVER (PARTITION BY b.material_id ORDER BY b.id ASC), 0)
                        - COALESCE(b.quantity, 0)
                        - COALESCE(m.stock_quantity, b.stock_quantity, 0)
                    ) AS shortage_quantity
                FROM bom b
                LEFT JOIN material m ON m.id = b.material_id
                WHERE COALESCE(b.is_deleted, 0) = 0
            )
            SELECT
                COUNT(*)::int AS bom_count,
                COALESCE(SUM(CASE WHEN COALESCE(shortage_quantity, 0) > 0 THEN 1 ELSE 0 END), 0)::int AS shortage_item_count
            FROM bom_shortage_rows
            WHERE {where_clause}
            """,
            params,
        )
        row = cur.fetchone() or {}
        return {
            'bom_count': int(row.get('bom_count') or 0),
            'shortage_item_count': int(row.get('shortage_item_count') or 0),
        }


def ensure_syncable(local_conn, work_order: dict[str, Any], process_operations: list[dict[str, Any]]) -> None:
    # Local work-order generation has already switched from BOM-only gating
    # to material-demand gating. Remote bridge should trust generated work orders
    # and only validate process data needed for remote dispatch payloads.
    if not work_order.get('process_id'):
        raise ValueError(f"Work order {work_order['order_no']} has no process_id and cannot be synced.")
    if not process_operations:
        raise ValueError(f"Work order {work_order['order_no']} has no process operations and cannot be synced.")


def decimal_to_int(value: Any) -> int | None:
    if value is None:
        return None
    dec = Decimal(str(value))
    return int(dec.to_integral_value(rounding=ROUND_CEILING))


def normalize_status(value: Any) -> int:
    return int(value or 0)


def build_remote_work_order_payload_work_id_schema(work_order: dict[str, Any]) -> dict[str, Any]:
    plan_quantity = decimal_to_int(work_order.get('plan_quantity'))
    completed_quantity = decimal_to_int(work_order.get('completed_quantity'))
    qualified_quantity = decimal_to_int(work_order.get('qualified_quantity'))
    return {
        'work_id': work_order['order_no'],
        'sub_project_id': work_order.get('project_no'),
        'order_id': work_order.get('mold_no'),
        'product_id': work_order.get('related_part_codes') or work_order.get('part_no'),
        'quantity': plan_quantity,
        'quantity_completed': completed_quantity or 0,
        'quantity_qualified': qualified_quantity or 0,
        'earliest_start_time': work_order.get('plan_start_time') or work_order.get('created_at'),
        'planned_start_time': work_order.get('plan_start_time'),
        'planned_end_time': work_order.get('plan_end_time') or work_order.get('required_end_time'),
        'actual_start_time': work_order.get('actual_start_time'),
        'actual_end_time': work_order.get('actual_end_time'),
        'required_delivery_date': work_order.get('required_end_time'),
        'priority': normalize_status(work_order.get('priority')),
        'delivery_method': 1,
        'is_locked': 0,
        'status': normalize_status(work_order.get('status')),
        'is_included': 0,
        'is_outsourced': 0,
        'outsource_type': None,
        'outsource_status': None,
        'outsource_supplier_id': None,
        'outsource_id': None,
        'updated_at': datetime.now(),
    }


def build_remote_work_order_payload_order_no_schema(work_order: dict[str, Any]) -> dict[str, Any]:
    return {
        'order_no': work_order['order_no'],
        'mold_id': work_order.get('mold_id'),
        'mold_no': work_order.get('mold_no'),
        'part_id': work_order.get('part_id'),
        'part_no': work_order.get('related_part_codes') or work_order.get('part_no'),
        'part_name': work_order.get('related_part_names') or work_order.get('part_name'),
        'process_id': work_order.get('process_id'),
        'process_name': work_order.get('process_name'),
        'plan_quantity': work_order.get('plan_quantity'),
        'completed_quantity': work_order.get('completed_quantity'),
        'qualified_quantity': work_order.get('qualified_quantity'),
        'unqualified_quantity': work_order.get('unqualified_quantity'),
        'status': work_order.get('status'),
        'priority': work_order.get('priority'),
        'plan_start_time': work_order.get('plan_start_time'),
        'plan_end_time': work_order.get('plan_end_time'),
        'actual_start_time': work_order.get('actual_start_time'),
        'actual_end_time': work_order.get('actual_end_time'),
        'required_end_time': work_order.get('required_end_time'),
        'plan_hours': work_order.get('plan_hours'),
        'reserve_hours': work_order.get('reserve_hours'),
        'updated_at': datetime.now(),
    }


def build_remote_work_order_payload(
    remote_work_order_columns: set[str], work_order: dict[str, Any]
) -> tuple[dict[str, Any], str]:
    if 'work_id' in remote_work_order_columns:
        return build_remote_work_order_payload_work_id_schema(work_order), 'work_id'
    if 'order_no' in remote_work_order_columns:
        return build_remote_work_order_payload_order_no_schema(work_order), 'order_no'
    raise ValueError("Remote table public.work_order has neither 'work_id' nor 'order_no' column.")


def _build_single_remote_demand_payload(
    work_order: dict[str, Any],
    *,
    customer_id: str | None = None,
    item_id: str | None = None,
    location_id: str | None = None,
    demand_name: str | None = None,
    demand_part_code: str | None = None,
    demand_part_name: str | None = None,
    quantity: Any | None = None,
    earliest_start: Any | None = None,
    planned_start: Any | None = None,
    planned_end: Any | None = None,
    due: Any | None = None,
) -> dict[str, Any]:
    work_order_id = str(work_order.get('id') or '').strip()
    order_no = str(work_order.get('order_no') or '').strip()
    if not work_order_id and not order_no:
        raise ValueError('Local work_order has neither id nor order_no and cannot build remote demand payload.')
    resolved_due = due or work_order.get('required_end_time') or work_order.get('plan_end_time') or work_order.get('created_at') or datetime.now()
    resolved_quantity = quantity if quantity is not None else (work_order.get('plan_quantity') or 0)
    priority = max(normalize_status(work_order.get('priority')), 1)
    now = datetime.now()

    resolved_item_id = str(item_id or work_order.get('steel_material') or work_order.get('part_no') or work_order.get('part_id') or order_no).strip()
    resolved_customer_id = str(customer_id or '').strip()
    resolved_location_id = str(location_id or '1').strip()
    resolved_demand_name = str(demand_name or order_no or work_order_id).strip()
    resolved_part_code = str(demand_part_code or work_order.get('related_part_codes') or work_order.get('part_no') or '').strip() or None
    demand_description = str(demand_part_name or work_order.get('related_part_names') or work_order.get('part_name') or '').strip() or None
    steel_material = str(work_order.get('steel_material') or '').strip() or None

    return {
        'name': resolved_demand_name,
        'item_id': resolved_item_id,
        'location_id': resolved_location_id,
        'customer_id': resolved_customer_id,
        'due': resolved_due,
        'status': 'open',
        'quantity': resolved_quantity,
        'priority': priority,
        'description': demand_description,
        'project_code': work_order.get('project_no'),
        'mold_code': work_order.get('mold_no'),
        'part_code': resolved_part_code,
        'steel_material': steel_material,
        'order_no': order_no,
        'earliest_start': earliest_start or work_order.get('plan_start_time') or work_order.get('created_at'),
        'planned_start': planned_start or work_order.get('plan_start_time'),
        'planned_end': planned_end or work_order.get('plan_end_time') or work_order.get('required_end_time'),
        'delivery_method': 1,
        'is_locked': False,
        'source': 'ruoyi_bridge',
        'lastmodified': now,
        'deliverydate': resolved_due,
        'urgent': bool(priority >= 5),
    }


def build_remote_demand_payloads(
    work_order: dict[str, Any],
    *,
    customer_id: str | None = None,
    location_id: str | None = None,
) -> list[dict[str, Any]]:
    order_no = str(work_order.get('order_no') or '').strip()
    shared_demand_parts = work_order.get('shared_demand_parts') or []
    if work_order.get('is_shared_steel_group') and shared_demand_parts:
        payloads: list[dict[str, Any]] = []
        seen_names: set[str] = set()
        for index, item in enumerate(shared_demand_parts, start=1):
            part_no = str(item.get('part_no') or '').strip()
            part_name = str(item.get('part_name') or '').strip() or None
            item_name = str(item.get('bridge_item_name') or '').strip() or None
            if order_no:
                demand_name = order_no if len(shared_demand_parts) == 1 else f'{order_no}-{index:02d}'
            else:
                base_name = str(work_order.get('id') or '').strip()
                demand_name = base_name if len(shared_demand_parts) == 1 else f'{base_name}-{index:02d}'
            if not demand_name or demand_name in seen_names:
                continue
            seen_names.add(demand_name)
            payloads.append(
                {
                    **_build_single_remote_demand_payload(
                        work_order,
                        customer_id=customer_id,
                        item_id=item_name,
                        location_id=location_id,
                        demand_name=demand_name,
                        demand_part_code=part_no or None,
                        demand_part_name=part_name,
                        quantity=item.get('plan_quantity'),
                        earliest_start=item.get('plan_start_time') or item.get('created_at'),
                        planned_start=item.get('plan_start_time'),
                        planned_end=item.get('plan_end_time') or item.get('required_end_time'),
                        due=item.get('required_end_time') or item.get('plan_end_time') or item.get('created_at'),
                    ),
                    'part_id': item.get('part_id'),
                }
            )
        if payloads:
            return payloads
    return [
        {
            **_build_single_remote_demand_payload(
                work_order,
                customer_id=customer_id,
                item_id=str(work_order.get('demand_item_name') or work_order.get('steel_material') or work_order.get('part_no') or '').strip() or None,
                location_id=location_id,
            ),
            'part_id': work_order.get('part_id'),
        }
    ]


def resolve_remote_demand_item_id(
    remote_conn,
    *,
    preferred_item_name: str | None = None,
    part_no: str | None = None,
    part_id: Any | None = None,
    dry_run: bool = False,
) -> str | None:
    preferred_text = str(preferred_item_name or '').strip()
    part_no_text = str(part_no or '').strip()
    part_id_text = str(part_id or '').strip()

    if preferred_text:
        resolved = resolve_existing_master_name(remote_conn, 'item', preferred_text, fallback_to_first=False)
        if resolved:
            return resolved
        if dry_run:
            return preferred_text

    if part_no_text:
        resolved = resolve_existing_master_name(remote_conn, 'item', part_no_text, fallback_to_first=False)
        if resolved:
            return resolved
    if part_id_text:
        resolved = resolve_existing_master_name(remote_conn, 'item', part_id_text, fallback_to_first=False)
        if resolved:
            return resolved
    return None


def build_remote_operation_p_rows(
    work_order: dict[str, Any],
    process_operations: Iterable[dict[str, Any]],
    *,
    item_id: str | None = None,
    location_id: str | None = None,
) -> list[dict[str, Any]]:
    part_no = str(work_order.get('part_no') or '').strip()
    operation_item_id = str(item_id or part_no or work_order.get('part_id') or '').strip() or None
    operation_item_label = operation_item_id or part_no
    operation_location_id = str(location_id or '1').strip() or '1'
    now = datetime.now()
    rows: list[dict[str, Any]] = []
    label_counts: dict[str, int] = {}
    for item in process_operations:
        operation_name = str(item.get('operation_name') or '').strip()
        display_operation_name = str(item.get('parent_operation_name') or operation_name).strip()
        base_operation_label = f'{operation_item_label} {display_operation_name}'.strip()
        if not base_operation_label:
            continue
        current_count = label_counts.get(base_operation_label, 0)
        label_counts[base_operation_label] = current_count + 1
        operation_label = base_operation_label + (' ' * current_count)

        face_code = normalize_face_code(item.get('face_code'))
        face_name = str(item.get('face_name') or '').strip() or None
        base_operation_no = str(item.get('operation_no') or '').strip()
        if base_operation_no and face_code:
            operation_no = f'{base_operation_no}-{face_code}'
        elif base_operation_no:
            operation_no = base_operation_no
        elif part_no and face_code:
            operation_no = f'{part_no}-{face_code}'
        else:
            operation_no = operation_label

        process_hours = max(float(item.get('hours') or 0), 0.0)
        reserve_hours = max(float(item.get('reserve_hours') or 0), 0.0)
        process_type = resolve_operation_process_type(item)
        is_outsourced = is_outsourced_process_type(process_type)
        operation_type = 'fixed_time' if is_outsourced else 'time_per'
        rows.append(
            {
                'operation_no': operation_no[:50],
                'name': operation_label,
                'type': operation_type,
                'description': str(item.get('parent_operation_name') or operation_name).strip() or None,
                'duration': timedelta(hours=process_hours) if is_outsourced else timedelta(0),
                'duration_per': timedelta(0) if is_outsourced else timedelta(hours=process_hours),
                'item_id': operation_item_id,
                'location_id': operation_location_id,
                'source': 'ruoyi_bridge',
                'lastmodified': now,
                'process_type': process_type,
                'reserve_hours': reserve_hours,
                'sequence': int(item.get('sequence') or 0),
                'face_code': face_code,
                'face_name': face_name,
                'created_at': now,
                'updated_at': now,
                'is_deleted': 0,
                'is_outsourced': is_outsourced,
            }
        )
    return rows


def map_local_status_to_operationplan_status(work_order: dict[str, Any]) -> str:
    if work_order.get('actual_end_time'):
        return 'completed'
    if work_order.get('actual_start_time'):
        return 'in_progress'
    status = normalize_status(work_order.get('status'))
    if status >= 2:
        return 'completed'
    if status == 1:
        return 'in_progress'
    return 'proposed'


def build_remote_operationplans(
    work_order: dict[str, Any], process_operations: Iterable[dict[str, Any]]
) -> list[dict[str, Any]]:
    quantity = decimal_to_int(work_order.get('plan_quantity')) or 0
    quantity_completed = decimal_to_int(work_order.get('completed_quantity')) or 0
    quantity_qualified = decimal_to_int(work_order.get('qualified_quantity')) or 0
    base_start = work_order.get('plan_start_time') or work_order.get('created_at') or datetime.now()
    due = work_order.get('required_end_time') or work_order.get('plan_end_time') or base_start
    status = map_local_status_to_operationplan_status(work_order)
    now = datetime.now()
    rows: list[dict[str, Any]] = []
    current_start = base_start

    for item in process_operations:
        sequence = int(item.get('sequence') or 0)
        hours = float(item.get('hours') or 0)
        reserve_hours = float(item.get('reserve_hours') or 0)
        face_code = normalize_face_code(item.get('face_code'))
        face_name = str(item.get('face_name') or '').strip() or None
        is_face_dispatch = bool(item.get('is_face_dispatch'))
        base_operation_name = str(item.get('parent_operation_name') or item.get('operation_name') or '').strip()
        process_type = resolve_operation_process_type(item)
        is_outsourced = is_outsourced_process_type(process_type)
        operation_label = f"{work_order.get('part_no')} {base_operation_name}".strip()
        operation_id = f"{work_order.get('part_no')} {base_operation_name}".strip()
        reference_suffix = f'-{face_code}' if face_code else ''
        startdate = current_start
        enddate = startdate + timedelta(hours=hours)
        rows.append(
            {
                'reference': f"MO-{work_order['order_no']}-{sequence:02d}{reference_suffix}",
                'status': status,
                'type': 'MO',
                'quantity': quantity,
                'startdate': startdate,
                'enddate': enddate,
                'due': due,
                'name': operation_label,
                'project_id': work_order.get('project_no'),
                'mold_id': work_order.get('mold_no'),
                'gongdan_id': work_order['order_no'],
                'operation_id': operation_id,
                'face_code': face_code,
                'face_name': face_name,
                'plan': {
                    'process_hours': hours,
                    'reserve_hours': reserve_hours,
                    'total_hours': hours + reserve_hours,
                    'dispatch_level': 'face' if is_face_dispatch else 'process',
                    'face_code': face_code,
                    'face_name': face_name,
                    'parent_operation_name': item.get('parent_operation_name'),
                },
                'source': 'ruoyi_bridge',
                'lastmodified': now,
                'quantity_completed': quantity_completed,
                'remark': (
                    f"Synced from ruoyi work_order id={work_order['id']}; "
                    f"process_hours={hours}; reserve_hours={reserve_hours}; "
                    f"face_code={face_code or '-'}; face_name={face_name or '-'}"
                ),
                'actual_start': work_order.get('actual_start_time'),
                'actual_end': work_order.get('actual_end_time'),
                'schedule_type': 'process',
                'is_locked': False,
                'quantity_qualified': quantity_qualified,
                'quantity_unqualified': max(quantity_completed - quantity_qualified, 0),
                'check_status': None,
                'result_status': None,
                'is_outsourced': is_outsourced,
                'outsource_id': None,
                'manual_notes': json.dumps(
                    {
                        'processHours': hours,
                        'reserveHours': reserve_hours,
                        'totalHours': hours + reserve_hours,
                        'dispatchLevel': 'face' if is_face_dispatch else 'process',
                        'faceCode': face_code,
                        'faceName': face_name,
                        'parentOperationName': item.get('parent_operation_name'),
                        'programRequirementCode': item.get('program_requirement_code'),
                    },
                    ensure_ascii=False,
                ),
                'repair_count': 0,
            }
        )
        current_start = enddate
    return rows


def upsert_remote_work_order(
    remote_conn,
    remote_work_order_columns: set[str],
    payload: dict[str, Any],
    conflict_key: str,
) -> None:
    effective_payload = {
        key: value for key, value in payload.items() if key in remote_work_order_columns
    }
    if not effective_payload:
        raise ValueError('No compatible columns found when writing remote public.work_order.')
    if conflict_key not in effective_payload:
        raise ValueError(f"Remote conflict key '{conflict_key}' is missing in payload.")

    columns = list(effective_payload.keys())
    with remote_conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT id
            FROM public.work_order
            WHERE {conflict_key} = %s
            ORDER BY id DESC
            LIMIT 1
            """,
            (effective_payload[conflict_key],),
        )
        existing_row = cur.fetchone()

        if existing_row:
            update_columns = [column for column in columns if column != conflict_key]
            if not update_columns:
                return
            update_clause = ', '.join([f'{column} = %s' for column in update_columns])
            cur.execute(
                f"""
                UPDATE public.work_order
                SET {update_clause}
                WHERE id = %s
                """,
                [effective_payload[column] for column in update_columns] + [existing_row[0]],
            )
            return

        placeholders = ', '.join(['%s'] * len(columns))
        cur.execute(
            f"""
            INSERT INTO public.work_order ({', '.join(columns)})
            VALUES ({placeholders})
            """,
            [effective_payload[column] for column in columns],
        )


def replace_remote_demands(
    remote_conn,
    remote_demand_columns: set[str],
    payloads: list[dict[str, Any]],
    work_order: dict[str, Any] | None = None,
) -> int:
    if not remote_demand_columns:
        return 0
    if not payloads:
        return 0
    effective_payloads: list[dict[str, Any]] = []
    for payload in payloads:
        effective_payload = {
            key: value for key, value in payload.items() if key in remote_demand_columns
        }
        if not effective_payload:
            continue
        if 'name' not in effective_payload:
            raise ValueError("Remote demand payload missing required key 'name'.")
        effective_payloads.append(effective_payload)
    if not effective_payloads:
        return 0

    columns = list(effective_payloads[0].keys())
    placeholders = ', '.join(['%s'] * len(columns))
    updates = ', '.join([f'{column} = EXCLUDED.{column}' for column in columns if column != 'name'])
    if not updates:
        updates = "name = EXCLUDED.name"
    sql = f"""
        INSERT INTO public.demand ({', '.join(columns)})
        VALUES ({placeholders})
        ON CONFLICT (name) DO UPDATE
        SET {updates}
    """

    with remote_conn.cursor() as cur:
        if work_order:
            normalized_order_no = str(work_order.get('order_no') or '').strip()
            legacy_names = [
                str(work_order.get('id') or '').strip(),
                normalized_order_no,
            ]
            legacy_names = [item for item in legacy_names if item]
            target_names = [str(item.get('name') or '').strip() for item in effective_payloads if str(item.get('name') or '').strip()]
            if normalized_order_no and 'order_no' in remote_demand_columns:
                if 'source' in remote_demand_columns:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE order_no = %s
                          AND source = 'ruoyi_bridge'
                          AND NOT (name = ANY(%s))
                        """,
                        (normalized_order_no, target_names),
                    )
                else:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE order_no = %s
                          AND NOT (name = ANY(%s))
                        """,
                        (normalized_order_no, target_names),
                    )
            for legacy_name in legacy_names:
                if not legacy_name or legacy_name in target_names:
                    continue
                cur.execute(
                    """
                    SELECT 1
                    FROM public.demand
                    WHERE name = %s
                    LIMIT 1
                    """,
                    (legacy_name,),
                )
                legacy_exists = cur.fetchone() is not None
                if not legacy_exists:
                    continue
                if 'source' in remote_demand_columns:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE name = %s
                          AND source = 'ruoyi_bridge'
                        """,
                        (legacy_name,),
                    )
                else:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE name = %s
                        """,
                        (legacy_name,),
                    )
        for effective_payload in effective_payloads:
            cur.execute(sql, [effective_payload[column] for column in columns])
    return len(effective_payloads)


def upsert_remote_operation_p_rows(
    remote_conn,
    remote_operation_p_columns: set[str],
    rows: list[dict[str, Any]],
) -> int:
    if not remote_operation_p_columns or not rows:
        return 0
    if 'name' not in remote_operation_p_columns:
        return 0

    unique_rows_by_name = {
        str(row.get('name')): row for row in rows if str(row.get('name') or '').strip()
    }
    filtered_source_rows = list(unique_rows_by_name.values())
    if not filtered_source_rows:
        return 0

    insert_columns = [
        column
        for column in (
            'operation_no',
            'name',
            'type',
            'description',
            'duration',
            'duration_per',
            'reserve_hours',
            'item_id',
            'location_id',
            'source',
            'lastmodified',
            'process_type',
            'sequence',
            'face_code',
            'face_name',
            'created_at',
            'updated_at',
            'is_deleted',
            'is_outsourced',
        )
        if column in remote_operation_p_columns
    ]
    if not insert_columns:
        return 0

    placeholders = ', '.join([f'%({column})s' for column in insert_columns])
    insert_sql = f"""
        INSERT INTO public.operation_p ({', '.join(insert_columns)})
        VALUES ({placeholders})
    """
    update_columns = [column for column in insert_columns if column not in {'name', 'created_at'}]
    update_sql = f"""
        UPDATE public.operation_p
        SET {', '.join([f'{column} = %({column})s' for column in update_columns])}
        WHERE name = %(name)s
    """
    filtered_rows = [{column: row.get(column) for column in insert_columns} for row in filtered_source_rows]

    if 'operation_no' in insert_columns:
        for row in filtered_rows:
            row['operation_no'] = str(row.get('operation_no') or row.get('name') or '')[:50]

    with remote_conn.cursor() as cur:
        if 'source' in insert_columns and 'item_id' in insert_columns:
            source_item_pairs = sorted(
                {
                    (str(row.get('source') or 'ruoyi_bridge').strip() or 'ruoyi_bridge', str(row.get('item_id')).strip())
                    for row in filtered_rows
                    if str(row.get('item_id') or '').strip()
                }
            )
            if source_item_pairs:
                for row_source, row_item_id in source_item_pairs:
                    cur.execute(
                        """
                        DELETE FROM public.operation_p
                        WHERE source = %s
                          AND item_id = %s
                        """,
                        (row_source, row_item_id),
                    )
                cur.executemany(insert_sql, filtered_rows)
                return len(filtered_rows)

        names = [str(row.get('name')) for row in filtered_rows if row.get('name')]
        cur.execute(
            """
            SELECT name
            FROM public.operation_p
            WHERE name = ANY(%s)
            """,
            (names,),
        )
        existing_names = {str(item[0]) for item in cur.fetchall() if item and item[0]}
        update_rows = [row for row in filtered_rows if str(row.get('name')) in existing_names]
        insert_rows = [row for row in filtered_rows if str(row.get('name')) not in existing_names]

        if update_rows and update_columns:
            cur.executemany(update_sql, update_rows)
        if insert_rows:
            cur.executemany(insert_sql, insert_rows)
    return len(filtered_rows)


def replace_remote_operationplans(
    remote_conn,
    remote_operationplan_columns: set[str],
    work_id: str,
    rows: list[dict[str, Any]],
) -> int:
    if not remote_operationplan_columns:
        return 0

    insert_columns = [
        column
        for column in (
            'reference',
            'status',
            'type',
            'quantity',
            'startdate',
            'enddate',
            'due',
            'name',
            'project_id',
            'mold_id',
            'gongdan_id',
            'operation_id',
            'face_code',
            'face_name',
            'source',
            'lastmodified',
            'quantity_completed',
            'remark',
            'actual_start',
            'actual_end',
            'schedule_type',
            'is_locked',
            'quantity_qualified',
            'quantity_unqualified',
            'check_status',
            'result_status',
            'is_outsourced',
            'outsource_id',
            'manual_notes',
            'repair_count',
        )
        if column in remote_operationplan_columns
    ]
    if not insert_columns:
        return 0

    placeholders = ', '.join([f'%({column})s' for column in insert_columns])
    sql = f"""
        INSERT INTO public.operationplan ({', '.join(insert_columns)})
        VALUES ({placeholders})
    """
    filtered_rows = [{column: row.get(column) for column in insert_columns} for row in rows]

    with remote_conn.cursor() as cur:
        if 'gongdan_id' in remote_operationplan_columns and 'source' in remote_operationplan_columns:
            cur.execute(
                """
                DELETE FROM public.operationplan
                WHERE gongdan_id = %s
                  AND source = 'ruoyi_bridge'
                """,
                (work_id,),
            )
        elif 'gongdan_id' in remote_operationplan_columns:
            cur.execute(
                """
                DELETE FROM public.operationplan
                WHERE gongdan_id = %s
                """,
                (work_id,),
            )
        if not filtered_rows:
            return 0
        cur.executemany(sql, filtered_rows)
    return len(filtered_rows)


def delete_remote_work_order_artifacts(
    remote_conn,
    *,
    order_no: str,
    local_order_id: int | str | None = None,
    item_name: str | None = None,
    delete_item_master: bool = False,
    delete_operation_master: bool | None = None,
    source: str = 'ruoyi_bridge',
) -> dict[str, int]:
    normalized_order_no = str(order_no or '').strip()
    if not normalized_order_no:
        raise ValueError('order_no is required when deleting remote work-order artifacts.')

    normalized_local_order_id = str(local_order_id or '').strip()
    normalized_item_name = str(item_name or '').strip()
    normalized_source = str(source or 'ruoyi_bridge').strip() or 'ruoyi_bridge'
    should_delete_operation_master = delete_item_master if delete_operation_master is None else bool(delete_operation_master)
    remote_demand_columns = fetch_table_columns(remote_conn, 'demand')
    remote_operation_p_columns = fetch_table_columns(remote_conn, 'operation_p')
    remote_item_columns = fetch_table_columns(remote_conn, 'item')

    deleted_counts = {
        'workOrderDeleted': 0,
        'demandDeleted': 0,
        'operationPDeleted': 0,
        'operationplanDeleted': 0,
        'itemDeleted': 0,
    }

    with remote_conn.cursor() as cur:
        if remote_demand_columns and 'name' in remote_demand_columns:
            demand_names = [normalized_order_no]
            if normalized_local_order_id and normalized_local_order_id != normalized_order_no:
                demand_names.append(normalized_local_order_id)
            if 'order_no' in remote_demand_columns and normalized_order_no:
                if 'source' in remote_demand_columns:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE order_no = %s
                          AND source = %s
                        """,
                        (normalized_order_no, normalized_source),
                    )
                else:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE order_no = %s
                        """,
                        (normalized_order_no,),
                    )
            else:
                if 'source' in remote_demand_columns:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE (name = ANY(%s) OR name LIKE %s)
                          AND source = %s
                        """,
                        (demand_names, f'{normalized_order_no}-%', normalized_source),
                    )
                else:
                    cur.execute(
                        """
                        DELETE FROM public.demand
                        WHERE name = ANY(%s) OR name LIKE %s
                        """,
                        (demand_names, f'{normalized_order_no}-%'),
                    )
            deleted_counts['demandDeleted'] = cur.rowcount or 0

        if (
            should_delete_operation_master
            and normalized_item_name
            and remote_operation_p_columns
            and 'item_id' in remote_operation_p_columns
        ):
            if 'source' in remote_operation_p_columns:
                cur.execute(
                    """
                    DELETE FROM public.operation_p
                    WHERE item_id = %s
                      AND source = %s
                    """,
                    (normalized_item_name, normalized_source),
                )
            else:
                cur.execute(
                    """
                    DELETE FROM public.operation_p
                    WHERE item_id = %s
                    """,
                    (normalized_item_name,),
                )
            deleted_counts['operationPDeleted'] = cur.rowcount or 0

        if (
            delete_item_master
            and normalized_item_name
            and remote_item_columns
            and 'name' in remote_item_columns
        ):
            if 'source' in remote_item_columns:
                cur.execute(
                    """
                    DELETE FROM public.item
                    WHERE name = %s
                      AND source = 'ruoyi_bridge'
                    """,
                    (normalized_item_name,),
                )
            else:
                cur.execute(
                    """
                    DELETE FROM public.item
                    WHERE name = %s
                    """,
                    (normalized_item_name,),
                )
            deleted_counts['itemDeleted'] = cur.rowcount or 0

    return deleted_counts


def sync_by_order_id(local_conn, remote_conn, order_id: int, dry_run: bool = False) -> SyncResult:
    work_order = fetch_work_order_by_id(local_conn, order_id)
    if not work_order:
        raise ValueError(f'Local work_order not found: id={order_id}')
    return sync_work_order(local_conn, remote_conn, work_order, dry_run=dry_run)


def sync_by_order_no(local_conn, remote_conn, order_no: str, dry_run: bool = False) -> SyncResult:
    work_order = fetch_work_order_by_no(local_conn, order_no)
    if not work_order:
        raise ValueError(f'Local work_order not found: order_no={order_no}')
    return sync_work_order(local_conn, remote_conn, work_order, dry_run=dry_run)


def sync_work_order(local_conn, remote_conn, work_order: dict[str, Any], dry_run: bool = False) -> SyncResult:
    bridge_work_order = build_remote_sync_work_order(local_conn, work_order)
    dispatch_operations: list[dict[str, Any]] = []
    need_operation_rows = ENABLE_SYNC_OPERATION_P or ENABLE_SYNC_OPERATIONPLAN
    if need_operation_rows:
        if not bridge_work_order.get('process_id'):
            raise ValueError(f"Work order {bridge_work_order['order_no']} has no process_id and cannot be synced.")
        process_id = int(bridge_work_order['process_id'])
        process_operations = fetch_process_operations(local_conn, process_id)
        dispatch_operations = expand_dispatch_operations(local_conn, process_operations)
        if not dispatch_operations:
            raise ValueError(f"Work order {bridge_work_order['order_no']} has no process operations and cannot be synced.")

    remote_demand_columns = fetch_table_columns(remote_conn, 'demand')
    remote_item_columns = fetch_table_columns(remote_conn, 'item') if (ENABLE_SYNC_ITEM or ENABLE_SYNC_DEMAND) else set()
    remote_work_order_columns = fetch_table_columns(remote_conn, 'work_order')
    remote_operation_p_columns = fetch_table_columns(remote_conn, 'operation_p')
    remote_operationplan_columns = fetch_table_columns(remote_conn, 'operationplan')
    remote_item_name: str | None = None
    writable_item_count = 0
    demand_customer_id: str | None = None
    demand_location_id: str | None = None
    remote_demand_rows: list[dict[str, Any]] = []
    if ENABLE_SYNC_DEMAND and remote_demand_columns:
        preferred_customer_name = env_or('', 'DEMAND_CUSTOMER_NAME', 'DEMAND_CUSTOMER_ID')
        preferred_item_name = env_or('', 'DEMAND_ITEM_NAME', 'DEMAND_ITEM_ID')
        preferred_location_name = env_or('1', 'DEMAND_LOCATION_NAME', 'DEMAND_LOCATION_ID')
        if preferred_item_name:
            log(f'[bridge] 已启用需求物料主数据覆盖：DEMAND_ITEM_NAME={preferred_item_name}')
        demand_customer_id = resolve_existing_master_name(
            remote_conn, 'customer', preferred_customer_name
        )
        demand_location_id = resolve_existing_master_name(
            remote_conn, 'location', preferred_location_name
        )
        if not demand_customer_id:
            raise ValueError('Remote table customer has no available name for demand.customer_id.')
        if not demand_location_id:
            raise ValueError('Remote table location has no available name for demand.location_id.')
    elif ENABLE_SYNC_ITEM and remote_item_columns:
        remote_item_name = build_remote_item_name(bridge_work_order)
        if dry_run:
            writable_item_count = 1
            log(f'[DRY-RUN] item master upsert prepared: name={remote_item_name}')
        else:
            created = upsert_remote_item_master(
                remote_conn,
                remote_item_columns,
                remote_item_name,
                bridge_work_order,
            )
            writable_item_count = 1 if created else 0
            if created:
                log(f'[bridge] 物料主数据已新增或更新：name={remote_item_name}')

    demand_row_sources: list[dict[str, Any]] = []
    if bridge_work_order.get('is_shared_steel_group') and bridge_work_order.get('shared_demand_parts'):
        for item in bridge_work_order.get('shared_demand_parts') or []:
            demand_row_sources.append(
                {
                    'part_id': item.get('part_id'),
                    'part_no': item.get('part_no'),
                    'part_name': item.get('part_name'),
                    'material': item.get('material'),
                    'part_quantity': item.get('part_quantity'),
                    'part_weight': item.get('part_weight'),
                    'dimension': item.get('dimension'),
                    'length': item.get('length'),
                    'width': item.get('width'),
                    'height': item.get('height'),
                    'item_name': item.get('bridge_item_name'),
                }
            )
    else:
        demand_row_sources.append(
            {
                'part_id': bridge_work_order.get('part_id'),
                'part_no': bridge_work_order.get('part_no'),
                'part_name': bridge_work_order.get('part_name'),
                'material': bridge_work_order.get('material'),
                'part_quantity': bridge_work_order.get('part_quantity'),
                'part_weight': bridge_work_order.get('part_weight'),
                'dimension': bridge_work_order.get('dimension'),
                'length': bridge_work_order.get('length'),
                'width': bridge_work_order.get('width'),
                'height': bridge_work_order.get('height'),
                'item_name': build_remote_item_name(bridge_work_order),
            }
        )

    item_master_upsert_targets: dict[str, dict[str, Any]] = {}
    for item in demand_row_sources:
        item_name = str(item.get('item_name') or '').strip()
        part_no = str(item.get('part_no') or '').strip()
        part_name = str(item.get('part_name') or '').strip()
        if not item_name:
            continue
        candidate_work_order = dict(bridge_work_order)
        if part_no:
            candidate_work_order['part_no'] = part_no
        if part_name:
            candidate_work_order['part_name'] = part_name
        if item.get('material') is not None:
            candidate_work_order['material'] = item.get('material')
        if item.get('part_quantity') is not None:
            candidate_work_order['part_quantity'] = item.get('part_quantity')
        if item.get('part_weight') is not None:
            candidate_work_order['part_weight'] = item.get('part_weight')
        if item.get('dimension') is not None:
            candidate_work_order['dimension'] = item.get('dimension')
        if item.get('length') is not None:
            candidate_work_order['length'] = item.get('length')
        if item.get('width') is not None:
            candidate_work_order['width'] = item.get('width')
        if item.get('height') is not None:
            candidate_work_order['height'] = item.get('height')
        if item.get('part_id') is not None:
            candidate_work_order['part_id'] = item.get('part_id')
        item_master_upsert_targets[item_name] = candidate_work_order

    if ENABLE_SYNC_ITEM and remote_item_columns:
        for item_name, item_work_order in item_master_upsert_targets.items():
            if dry_run:
                writable_item_count += 1
                log(f'[DRY-RUN] item master upsert prepared: name={item_name}')
            else:
                created = upsert_remote_item_master(
                    remote_conn,
                    remote_item_columns,
                    item_name,
                    item_work_order,
                )
                if created:
                    writable_item_count += 1
                    log(f'[bridge] 物料主数据已新增或更新：name={item_name}')

    if ENABLE_SYNC_DEMAND and remote_demand_columns:
        remote_demand_rows = build_remote_demand_payloads(
            bridge_work_order,
            customer_id=demand_customer_id,
            location_id=demand_location_id,
        )
        normalized_preferred_item_name = str(preferred_item_name or '').strip() or None
        for row in remote_demand_rows:
            row_item_id = resolve_remote_demand_item_id(
                remote_conn,
                preferred_item_name=row.get('item_id') or normalized_preferred_item_name,
                part_no=row.get('part_code'),
                part_id=row.get('part_id'),
                dry_run=dry_run,
            )
            if not row_item_id:
                row_item_id = resolve_existing_master_name(
                    remote_conn, 'item', '', fallback_to_first=True
                )
                if row_item_id:
                    log(
                        f"[bridge] 需求物料回退已应用：part_no={row.get('part_code') or '-'} -> item={row_item_id}"
                    )
            if not row_item_id:
                candidate_item_name = str(row.get('item_id') or '').strip()
                if candidate_item_name and AUTO_CREATE_REMOTE_ITEM_MASTER and remote_item_columns:
                    if dry_run:
                        log(f'[DRY-RUN] item master missing, will auto-create remote item name={candidate_item_name}')
                        row_item_id = candidate_item_name
                    else:
                        created = upsert_remote_item_master(
                            remote_conn,
                            remote_item_columns,
                            candidate_item_name,
                            item_master_upsert_targets.get(candidate_item_name, bridge_work_order),
                        )
                        if created:
                            log(f'[bridge] 已自动创建远端物料主数据：name={candidate_item_name}')
                            row_item_id = resolve_existing_master_name(
                                remote_conn, 'item', candidate_item_name, fallback_to_first=False
                            )
            if not row_item_id:
                raise ValueError(
                    f"Remote item master not found for demand.item_id. part_no={row.get('part_code') or '-'}, item={row.get('item_id') or '-'}"
                )
            row['item_id'] = row_item_id

    remote_item_name = build_remote_item_name(bridge_work_order)
    remote_work_order: dict[str, Any] = {}
    remote_conflict_key: str | None = None
    can_sync_remote_work_order = False
    skip_remote_work_order_sync = ENABLE_SYNC_WORK_ORDER and is_same_database(local_conn, remote_conn)
    if skip_remote_work_order_sync:
        log('[bridge] 本地数据库与桥接远端数据库相同，跳过 public.work_order 同步，避免污染本地工单数据。')
    if ENABLE_SYNC_WORK_ORDER and remote_work_order_columns and not skip_remote_work_order_sync:
        try:
            remote_work_order, remote_conflict_key = build_remote_work_order_payload(
                remote_work_order_columns, bridge_work_order
            )
            can_sync_remote_work_order = True
        except ValueError as exc:
            log(f'[bridge] 跳过远端 work_order 同步：{exc}')
    operation_item_id = remote_item_name or str(bridge_work_order.get('part_no') or bridge_work_order.get('steel_material') or '').strip() or None
    operation_location_id = demand_location_id or '1'
    remote_operation_p_rows = (
        build_remote_operation_p_rows(
            bridge_work_order,
            dispatch_operations,
            item_id=operation_item_id,
            location_id=operation_location_id,
        )
        if ENABLE_SYNC_OPERATION_P
        else []
    )
    remote_operationplans = (
        build_remote_operationplans(bridge_work_order, dispatch_operations) if ENABLE_SYNC_OPERATIONPLAN else []
    )
    remote_identity = (
        remote_work_order.get('work_id')
        or remote_work_order.get('order_no')
        or bridge_work_order.get('order_no')
        or ''
    )
    writable_demand_count = len(remote_demand_rows) if (ENABLE_SYNC_DEMAND and remote_demand_columns) else 0
    writable_operation_p_count = (
        len(remote_operation_p_rows) if (ENABLE_SYNC_OPERATION_P and remote_operation_p_columns) else 0
    )
    writable_operationplan_count = (
        len(remote_operationplans) if (ENABLE_SYNC_OPERATIONPLAN and remote_operationplan_columns) else 0
    )
    if ENABLE_SYNC_ITEM and not remote_item_columns:
        log('[bridge] 远端表 public.item 不存在，跳过写入 item。')
    if ENABLE_SYNC_DEMAND and not remote_demand_columns:
        log('[bridge] 远端表 public.demand 不存在，跳过写入 demand。')
    if ENABLE_SYNC_OPERATION_P and not remote_operation_p_columns:
        log('[bridge] 远端表 public.operation_p 不存在，跳过写入 operation_p。')
    if ENABLE_SYNC_OPERATIONPLAN and not remote_operationplan_columns:
        log('[bridge] 远端表 public.operationplan 不存在，跳过写入 operationplan。')

    if dry_run:
        log(
            f"[DRY-RUN] {work_order['order_no']} -> remote.item {writable_item_count} row, "
            f"remote.demand {writable_demand_count} row, "
            f"remote.work_order {1 if can_sync_remote_work_order else 0} row, "
            f"remote.operation_p {writable_operation_p_count} rows, "
            f"remote.operationplan {writable_operationplan_count} rows"
        )
        if ENABLE_SYNC_ITEM and remote_item_name:
            log(json.dumps(build_remote_item_payload(remote_item_name, bridge_work_order), ensure_ascii=False, default=str))
        if remote_demand_rows:
            log(json.dumps(remote_demand_rows[0], ensure_ascii=False, default=str))
            if len(remote_demand_rows) > 1:
                log(f'[DRY-RUN] remote.demand total rows={len(remote_demand_rows)}')
        if can_sync_remote_work_order:
            log(json.dumps(remote_work_order, ensure_ascii=False, default=str))
        if ENABLE_SYNC_OPERATION_P and remote_operation_p_rows:
            log(json.dumps(remote_operation_p_rows[0], ensure_ascii=False, default=str))
        if ENABLE_SYNC_OPERATIONPLAN and remote_operationplans:
            log(json.dumps(remote_operationplans[0], ensure_ascii=False, default=str))
    else:
        if ENABLE_SYNC_DEMAND:
            writable_demand_count = replace_remote_demands(
                remote_conn, remote_demand_columns, remote_demand_rows, work_order=bridge_work_order
            )
        else:
            writable_demand_count = 0

        if can_sync_remote_work_order and remote_conflict_key:
            upsert_remote_work_order(
                remote_conn, remote_work_order_columns, remote_work_order, remote_conflict_key
            )

        if ENABLE_SYNC_OPERATION_P:
            writable_operation_p_count = upsert_remote_operation_p_rows(
                remote_conn,
                remote_operation_p_columns,
                remote_operation_p_rows,
            )
        else:
            writable_operation_p_count = 0

        if ENABLE_SYNC_OPERATIONPLAN:
            writable_operationplan_count = replace_remote_operationplans(
                remote_conn,
                remote_operationplan_columns,
                bridge_work_order['order_no'],
                remote_operationplans,
            )
        else:
            writable_operationplan_count = 0

    return SyncResult(
        order_no=bridge_work_order['order_no'],
        remote_work_id=str(remote_identity),
        item_count=writable_item_count,
        demand_count=writable_demand_count,
        operation_p_count=writable_operation_p_count,
        operationplan_count=writable_operationplan_count,
        dry_run=dry_run,
    )


def run_manual_sync(args: argparse.Namespace) -> int:
    with db_conn(local_conn_kwargs(args)) as local_conn, db_conn(remote_conn_kwargs(args)) as remote_conn:
        synced = 0
        failed = 0
        latest_ids = fetch_latest_work_order_ids(local_conn, args.latest)
        targets: list[tuple[str, str | int]] = []
        targets.extend([('id', order_id) for order_id in args.order_id])
        targets.extend([('no', order_no) for order_no in args.order_no])
        targets.extend([('id', order_id) for order_id in latest_ids])

        if not targets:
            log('No work orders specified. Use --order-id / --order-no / --latest.')
            return 1

        for target_type, target in targets:
            try:
                if target_type == 'id':
                    result = sync_by_order_id(local_conn, remote_conn, int(target), dry_run=args.dry_run)
                else:
                    result = sync_by_order_no(local_conn, remote_conn, str(target), dry_run=args.dry_run)
                if not args.dry_run:
                    remote_conn.commit()
                synced += 1
                log(
                    f"Sync succeeded: local={result.order_no}, remote_work_id={result.remote_work_id}, "
                    f"item={result.item_count}, "
                    f"demand={result.demand_count}, "
                    f"operation_p={result.operation_p_count}, operationplan={result.operationplan_count}"
                )
            except Exception as exc:
                remote_conn.rollback()
                failed += 1
                log(f'Sync failed: target={target}, error={exc}')

        log(f'Sync finished: success={synced}, failed={failed}')
        return 0 if failed == 0 else 2


def run_listener(args: argparse.Namespace) -> int:
    log(f'Listening for PostgreSQL NOTIFY on channel: {NOTIFY_CHANNEL}')
    while True:
        try:
            with db_conn(local_conn_kwargs(args), autocommit=True) as listen_conn:
                with listen_conn.cursor() as cur:
                    cur.execute(f'LISTEN {NOTIFY_CHANNEL};')
                log('Listener is connected and waiting for new work orders...')
                while True:
                    ready, _, _ = select.select([listen_conn], [], [], 10)
                    if not ready:
                        continue
                    listen_conn.poll()
                    while listen_conn.notifies:
                        notify = listen_conn.notifies.pop(0)
                        handle_notification(args, notify.payload)
        except KeyboardInterrupt:
            log('Listener stopped by user.')
            return 0
        except Exception as exc:
            log(f'Listener crashed, retrying in 5 seconds: {exc}')
            time.sleep(5)


def handle_notification(args: argparse.Namespace, payload: str) -> None:
    try:
        message = json.loads(payload)
        order_id = int(message['id'])
        order_no = message.get('order_no')
    except Exception as exc:
        log(f'Invalid NOTIFY payload: payload={payload!r}, error={exc}')
        return

    log(f'Received work order notification: id={order_id}, order_no={order_no}')
    try:
        with db_conn(local_conn_kwargs(args)) as local_conn, db_conn(remote_conn_kwargs(args)) as remote_conn:
            result = sync_by_order_id(local_conn, remote_conn, order_id, dry_run=args.dry_run)
            if not args.dry_run:
                remote_conn.commit()
            log(
                f"Auto-sync succeeded: local={result.order_no}, remote_work_id={result.remote_work_id}, "
                f"item={result.item_count}, "
                f"demand={result.demand_count}, "
                f"operation_p={result.operation_p_count}, operationplan={result.operationplan_count}"
            )
    except Exception as exc:
        log(f'Auto-sync failed: id={order_id}, error={exc}')


def main() -> int:
    args = parse_args()
    if args.command == 'sync':
        return run_manual_sync(args)
    if args.command == 'listen':
        return run_listener(args)
    log(f'Unsupported command: {args.command}')
    return 1


if __name__ == '__main__':
    sys.exit(main())


