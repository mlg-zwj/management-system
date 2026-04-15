from __future__ import annotations

import argparse
import json
import os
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
    'host': env_or('127.0.0.1', 'DB_HOST'),
    'port': env_or_int(5432, 'DB_PORT'),
    'dbname': env_or('ruoyi_fastapi', 'DB_DATABASE'),
    'user': env_or('postgres', 'DB_USERNAME'),
    'password': env_or('123456', 'DB_PASSWORD'),
}


LOCAL_DEFAULTS = {
    'host': env_or(DB_FALLBACKS['host'], 'LOCAL_PG_HOST'),
    'port': env_or_int(DB_FALLBACKS['port'], 'LOCAL_PG_PORT'),
    'dbname': env_or(DB_FALLBACKS['dbname'], 'LOCAL_PG_DB'),
    'user': env_or(DB_FALLBACKS['user'], 'LOCAL_PG_USER'),
    'password': env_or(DB_FALLBACKS['password'], 'LOCAL_PG_PASSWORD'),
}

REMOTE_DEFAULTS = {
    'host': env_or(DB_FALLBACKS['host'], 'REMOTE_PG_HOST'),
    'port': env_or_int(DB_FALLBACKS['port'], 'REMOTE_PG_PORT'),
    'dbname': env_or(DB_FALLBACKS['dbname'], 'REMOTE_PG_DB'),
    'user': env_or(DB_FALLBACKS['user'], 'REMOTE_PG_USER'),
    'password': env_or(DB_FALLBACKS['password'], 'REMOTE_PG_PASSWORD'),
}

NOTIFY_CHANNEL = 'work_order_generated'
QUALITY_OPERATION_KEYWORDS = ('\u8d28\u68c0', '\u68c0\u9a8c', '\u68c0\u67e5')


@dataclass
class SyncResult:
    order_no: str
    remote_work_id: str
    operation_count: int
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


def fetch_work_order_by_id(local_conn, order_id: int) -> dict[str, Any] | None:
    with local_conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                wo.*,
                m.project_no,
                m.project_id
            FROM work_order wo
            LEFT JOIN mold m ON m.id = wo.mold_id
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
                m.project_id
            FROM work_order wo
            LEFT JOIN mold m ON m.id = wo.mold_id
            WHERE wo.order_no = %s
              AND COALESCE(wo.is_deleted, 0) = 0
            """,
            (order_no,),
        )
        return cur.fetchone()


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


def resolve_face_name(face_item: dict[str, Any]) -> str | None:
    face_name = str(face_item.get('face_name') or '').strip()
    if face_name:
        return face_name
    face_code = normalize_face_code(face_item.get('face_code'))
    if face_code:
        return f'{face_code}\u9762'
    return None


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

        for face_item in face_rows:
            face_code = normalize_face_code(face_item.get('face_code'))
            face_name = resolve_face_name(face_item)
            dispatch_operation_name = parent_operation_name
            if face_name:
                dispatch_operation_name = f'{parent_operation_name} {face_name}'.strip()

            row = dict(base_row)
            row['operation_name'] = dispatch_operation_name
            row['hours'] = face_item.get('plan_hours') if face_item.get('plan_hours') is not None else base_row.get('hours')
            row['reserve_hours'] = (
                face_item.get('reserve_hours')
                if face_item.get('reserve_hours') is not None
                else base_row.get('reserve_hours')
            )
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
    bom_summary = fetch_effective_bom_summary(local_conn, work_order.get('part_id'), work_order.get('mold_id'))
    if bom_summary['bom_count'] <= 0:
        raise ValueError(f"Work order {work_order['order_no']} has no BOM and cannot be synced.")
    if bom_summary['shortage_item_count'] > 0:
        raise ValueError(f"Work order {work_order['order_no']} still has BOM shortages and cannot be synced.")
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
        'product_id': work_order.get('part_no'),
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
        'part_no': work_order.get('part_no'),
        'part_name': work_order.get('part_name'),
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


def build_remote_order_operations(
    work_order: dict[str, Any], process_operations: Iterable[dict[str, Any]]
) -> list[dict[str, Any]]:
    demand_date = work_order.get('required_end_time') or work_order.get('plan_end_time') or work_order.get('created_at')
    quantity = float(work_order.get('plan_quantity') or 0)
    rows: list[dict[str, Any]] = []
    for item in process_operations:
        operation_label = f"{work_order.get('part_no')} {item.get('operation_name')}".strip()
        rows.append(
            {
                'order_id': work_order['order_no'],
                'operation_id': operation_label,
                'sequence': int(item.get('sequence') or 0),
                'quantity': quantity,
                'demand_date': demand_date,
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
        operation_label = f"{work_order.get('part_no')} {item.get('operation_name')}".strip()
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
                'operation_id': operation_label,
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
                'is_outsourced': False,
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
    placeholders = ', '.join(['%s'] * len(columns))
    updates = ', '.join(
        [f'{column} = EXCLUDED.{column}' for column in columns if column != conflict_key]
    )
    if not updates:
        updates = f"{conflict_key} = EXCLUDED.{conflict_key}"
    sql = f"""
        INSERT INTO public.work_order ({', '.join(columns)})
        VALUES ({placeholders})
        ON CONFLICT ({conflict_key}) DO UPDATE
        SET {updates}
    """
    with remote_conn.cursor() as cur:
        cur.execute(sql, [effective_payload[column] for column in columns])


def replace_remote_order_operations(
    remote_conn,
    remote_order_operation_columns: set[str],
    work_id: str,
    rows: list[dict[str, Any]],
) -> int:
    if not remote_order_operation_columns:
        return 0
    required_for_write = {'order_id', 'operation_id'}
    if not required_for_write.issubset(remote_order_operation_columns):
        return 0

    insert_columns = [
        column
        for column in ('order_id', 'operation_id', 'sequence', 'quantity', 'demand_date')
        if column in remote_order_operation_columns
    ]
    if not insert_columns:
        return 0

    placeholders = ', '.join([f'%({column})s' for column in insert_columns])
    sql = f"""
        INSERT INTO public.order_operation ({', '.join(insert_columns)})
        VALUES ({placeholders})
    """
    filtered_rows = [{column: row.get(column) for column in insert_columns} for row in rows]

    with remote_conn.cursor() as cur:
        if 'order_id' in remote_order_operation_columns:
            cur.execute('DELETE FROM public.order_operation WHERE order_id = %s', (work_id,))
        if not filtered_rows:
            return 0
        cur.executemany(sql, filtered_rows)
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
    process_id = int(work_order['process_id'])
    process_operations = fetch_process_operations(local_conn, process_id)
    dispatch_operations = expand_dispatch_operations(local_conn, process_operations)
    ensure_syncable(local_conn, work_order, dispatch_operations)

    remote_work_order_columns = fetch_table_columns(remote_conn, 'work_order')
    remote_order_operation_columns = fetch_table_columns(remote_conn, 'order_operation')
    remote_operationplan_columns = fetch_table_columns(remote_conn, 'operationplan')
    remote_work_order, remote_conflict_key = build_remote_work_order_payload(
        remote_work_order_columns, work_order
    )
    remote_order_operations = build_remote_order_operations(work_order, dispatch_operations)
    remote_operationplans = build_remote_operationplans(work_order, dispatch_operations)
    remote_identity = (
        remote_work_order.get('work_id')
        or remote_work_order.get('order_no')
        or work_order.get('order_no')
        or ''
    )
    writable_order_operation_count = (
        len(remote_order_operations) if remote_order_operation_columns else 0
    )
    writable_operationplan_count = (
        len(remote_operationplans) if remote_operationplan_columns else 0
    )
    if not remote_order_operation_columns:
        log('[bridge] remote table public.order_operation not found, skip writing order_operation.')
    if not remote_operationplan_columns:
        log('[bridge] remote table public.operationplan not found, skip writing operationplan.')

    if dry_run:
        log(
            f"[DRY-RUN] {work_order['order_no']} -> remote.work_order 1 row, "
            f"remote.order_operation {writable_order_operation_count} rows, "
            f"remote.operationplan {writable_operationplan_count} rows"
        )
        log(json.dumps(remote_work_order, ensure_ascii=False, default=str))
        if remote_operationplans:
            log(json.dumps(remote_operationplans[0], ensure_ascii=False, default=str))
    else:
        upsert_remote_work_order(
            remote_conn, remote_work_order_columns, remote_work_order, remote_conflict_key
        )
        writable_order_operation_count = replace_remote_order_operations(
            remote_conn,
            remote_order_operation_columns,
            work_order['order_no'],
            remote_order_operations,
        )
        writable_operationplan_count = replace_remote_operationplans(
            remote_conn,
            remote_operationplan_columns,
            work_order['order_no'],
            remote_operationplans,
        )

    return SyncResult(
        order_no=work_order['order_no'],
        remote_work_id=str(remote_identity),
        operation_count=writable_order_operation_count,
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
                    f"order_operation={result.operation_count}, operationplan={result.operationplan_count}"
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
                f"order_operation={result.operation_count}, operationplan={result.operationplan_count}"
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


