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
from typing import Any, Iterable

import psycopg2
from psycopg2.extras import RealDictCursor


LOCAL_DEFAULTS = {
    'host': os.getenv('LOCAL_PG_HOST', '127.0.0.1'),
    'port': int(os.getenv('LOCAL_PG_PORT', '5432')),
    'dbname': os.getenv('LOCAL_PG_DB', 'ruoyi_fastapi'),
    'user': os.getenv('LOCAL_PG_USER', 'postgres'),
    'password': os.getenv('LOCAL_PG_PASSWORD', '123456'),
}

REMOTE_DEFAULTS = {
    'host': os.getenv('REMOTE_PG_HOST', '192.168.1.178'),
    'port': int(os.getenv('REMOTE_PG_PORT', '5432')),
    'dbname': os.getenv('REMOTE_PG_DB', 'postgres'),
    'user': os.getenv('REMOTE_PG_USER', 'postgres'),
    'password': os.getenv('REMOTE_PG_PASSWORD', '123'),
}

NOTIFY_CHANNEL = 'work_order_generated'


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


def build_remote_work_order_payload(work_order: dict[str, Any]) -> dict[str, Any]:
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


def build_remote_order_operations(
    work_order: dict[str, Any], process_operations: Iterable[dict[str, Any]]
) -> list[dict[str, Any]]:
    demand_date = work_order.get('required_end_time') or work_order.get('plan_end_time') or work_order.get('created_at')
    quantity = float(work_order.get('plan_quantity') or 0)
    rows: list[dict[str, Any]] = []
    for item in process_operations:
        rows.append(
            {
                'order_id': work_order['order_no'],
                'operation_id': f"{work_order.get('part_no')} {item.get('operation_name')}".strip(),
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
        operation_label = f"{work_order.get('part_no')} {item.get('operation_name')}".strip()
        startdate = current_start
        enddate = startdate + timedelta(hours=hours)
        rows.append(
            {
                'reference': f"MO-{work_order['order_no']}-{sequence:02d}",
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
                },
                'source': 'ruoyi_bridge',
                'lastmodified': now,
                'quantity_completed': quantity_completed,
                'remark': (
                    f"Synced from ruoyi work_order id={work_order['id']}; "
                    f"process_hours={hours}; reserve_hours={reserve_hours}"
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
                    },
                    ensure_ascii=False,
                ),
                'repair_count': 0,
            }
        )
        current_start = enddate
    return rows


def upsert_remote_work_order(remote_conn, payload: dict[str, Any]) -> None:
    columns = list(payload.keys())
    placeholders = ', '.join(['%s'] * len(columns))
    updates = ', '.join([f'{column} = EXCLUDED.{column}' for column in columns if column != 'work_id'])
    sql = f"""
        INSERT INTO public.work_order ({', '.join(columns)})
        VALUES ({placeholders})
        ON CONFLICT (work_id) DO UPDATE
        SET {updates}
    """
    with remote_conn.cursor() as cur:
        cur.execute(sql, [payload[column] for column in columns])


def replace_remote_order_operations(remote_conn, work_id: str, rows: list[dict[str, Any]]) -> None:
    with remote_conn.cursor() as cur:
        cur.execute('DELETE FROM public.order_operation WHERE order_id = %s', (work_id,))
        if not rows:
            return
        cur.executemany(
            """
            INSERT INTO public.order_operation (order_id, operation_id, sequence, quantity, demand_date)
            VALUES (%(order_id)s, %(operation_id)s, %(sequence)s, %(quantity)s, %(demand_date)s)
            """,
            rows,
        )


def replace_remote_operationplans(remote_conn, work_id: str, rows: list[dict[str, Any]]) -> None:
    with remote_conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM public.operationplan
            WHERE gongdan_id = %s
              AND source = 'ruoyi_bridge'
            """,
            (work_id,),
        )
        if not rows:
            return
        cur.executemany(
            """
            INSERT INTO public.operationplan (
                reference,
                status,
                type,
                quantity,
                startdate,
                enddate,
                due,
                name,
                project_id,
                mold_id,
                gongdan_id,
                operation_id,
                source,
                lastmodified,
                quantity_completed,
                remark,
                actual_start,
                actual_end,
                schedule_type,
                is_locked,
                quantity_qualified,
                quantity_unqualified,
                check_status,
                result_status,
                is_outsourced,
                outsource_id,
                manual_notes,
                repair_count
            )
            VALUES (
                %(reference)s,
                %(status)s,
                %(type)s,
                %(quantity)s,
                %(startdate)s,
                %(enddate)s,
                %(due)s,
                %(name)s,
                %(project_id)s,
                %(mold_id)s,
                %(gongdan_id)s,
                %(operation_id)s,
                %(source)s,
                %(lastmodified)s,
                %(quantity_completed)s,
                %(remark)s,
                %(actual_start)s,
                %(actual_end)s,
                %(schedule_type)s,
                %(is_locked)s,
                %(quantity_qualified)s,
                %(quantity_unqualified)s,
                %(check_status)s,
                %(result_status)s,
                %(is_outsourced)s,
                %(outsource_id)s,
                %(manual_notes)s,
                %(repair_count)s
            )
            """,
            rows,
        )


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
    ensure_syncable(local_conn, work_order, process_operations)

    remote_work_order = build_remote_work_order_payload(work_order)
    remote_order_operations = build_remote_order_operations(work_order, process_operations)
    remote_operationplans = build_remote_operationplans(work_order, process_operations)

    if dry_run:
        log(
            f"[DRY-RUN] {work_order['order_no']} -> remote.work_order 1 row, "
            f"remote.order_operation {len(remote_order_operations)} rows, "
            f"remote.operationplan {len(remote_operationplans)} rows"
        )
        log(json.dumps(remote_work_order, ensure_ascii=False, default=str))
        if remote_operationplans:
            log(json.dumps(remote_operationplans[0], ensure_ascii=False, default=str))
    else:
        upsert_remote_work_order(remote_conn, remote_work_order)
        replace_remote_order_operations(remote_conn, work_order['order_no'], remote_order_operations)
        replace_remote_operationplans(remote_conn, work_order['order_no'], remote_operationplans)

    return SyncResult(
        order_no=work_order['order_no'],
        remote_work_id=remote_work_order['work_id'],
        operation_count=len(remote_order_operations),
        operationplan_count=len(remote_operationplans),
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


