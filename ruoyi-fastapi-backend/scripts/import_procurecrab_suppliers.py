import argparse
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor


# 历史 procurecrab 源库，仅作为一次性导入来源；当前系统写入目标见 NEW_DB_CONFIG。
OLD_DB_CONFIG = {
    'host': '192.168.3.178',
    'port': 5432,
    'user': 'postgres',
    'password': '123',
    'dbname': '采购',
}

NEW_DB_CONFIG = {
    'host': '192.168.3.5',
    'port': 15432,
    'user': 'postgres',
    'password': '123',
    'dbname': 'postgres',
}

DEFAULT_OPERATOR_ID = 1
BIZ_TYPE_LABELS = {
    'GANGLIAO': '钢料',
    'WUJIN': '五金',
    'FUCAI': '辅材',
    'ZHENGMO': '整模',
    'GONGJU': '工具',
}


@dataclass
class ImportStats:
    total_suppliers: int = 0
    imported_suppliers: int = 0
    updated_suppliers: int = 0


def connect_db(config: dict):
    return psycopg2.connect(connect_timeout=5, **config)


def normalize_biz_type(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item]
    text = str(value).strip()
    if text.startswith('{') and text.endswith('}'):
        return [item.strip().strip('"') for item in text[1:-1].split(',') if item.strip()]
    if ',' in text:
        return [item.strip() for item in text.split(',') if item.strip()]
    return [text] if text else []


def category_label(value: Any) -> str | None:
    labels = [BIZ_TYPE_LABELS.get(item, item) for item in normalize_biz_type(value)]
    return '/'.join(labels) if labels else None


def status_label(value: Any) -> str:
    return 'active' if str(value or 'active') == 'active' else 'inactive'


def map_supplier(row: dict[str, Any], operator_id: int = DEFAULT_OPERATOR_ID) -> dict[str, Any]:
    return {
        'partner_code': row.get('supplier_code'),
        'partner_name': row.get('name'),
        'partner_type': 2,
        'category_name': category_label(row.get('biz_type')),
        'region_name': row.get('region') or row.get('area'),
        'contact_name': row.get('contact_person'),
        'contact_phone': row.get('phone'),
        'payment_terms': row.get('payment_terms') or row.get('pay'),
        'priority': row.get('priority') if row.get('priority') is not None else 0,
        'status': status_label(row.get('status')),
        'remark': row.get('remarks'),
        'created_by': operator_id,
        'updated_by': operator_id,
        'created_at': datetime.now(),
        'updated_at': datetime.now(),
    }


def ensure_partner_schema(cur) -> None:
    for sql in (
        "ALTER TABLE public.partner ADD COLUMN IF NOT EXISTS category_name VARCHAR(100)",
        "ALTER TABLE public.partner ADD COLUMN IF NOT EXISTS region_name VARCHAR(100)",
        "ALTER TABLE public.partner ADD COLUMN IF NOT EXISTS priority BIGINT DEFAULT 100",
    ):
        cur.execute(sql)


def load_old_suppliers(cur) -> list[dict]:
    cur.execute(
        """
        SELECT supplier_code, name, biz_type, region, area, contact_person, phone,
               payment_terms, pay, priority, status, remarks
        FROM public.pc_suppliers
        ORDER BY biz_type, priority DESC, name
        """
    )
    return list(cur.fetchall())


def upsert_partner(cur, payload: dict) -> str:
    cur.execute(
        """
        SELECT id FROM public.partner
        WHERE partner_code = %s AND partner_type = 2 AND COALESCE(is_deleted, 0) = 0
        """,
        (payload['partner_code'],),
    )
    existing = cur.fetchone()
    if existing:
        cur.execute(
            """
            UPDATE public.partner
            SET partner_name = %s,
                category_name = %s,
                region_name = %s,
                contact_name = %s,
                contact_phone = %s,
                payment_terms = %s,
                priority = %s,
                status = %s,
                remark = %s,
                updated_by = %s,
                updated_at = %s
            WHERE id = %s
            """,
            (
                payload['partner_name'],
                payload['category_name'],
                payload['region_name'],
                payload['contact_name'],
                payload['contact_phone'],
                payload['payment_terms'],
                payload['priority'],
                payload['status'],
                payload['remark'],
                payload['updated_by'],
                payload['updated_at'],
                existing['id'],
            ),
        )
        return 'updated'

    cur.execute(
        """
        INSERT INTO public.partner (
            partner_code, partner_name, partner_type, category_name, region_name,
            contact_name, contact_phone, payment_terms, priority, status, remark,
            created_by, created_at, updated_by, updated_at, is_deleted
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0)
        """,
        (
            payload['partner_code'],
            payload['partner_name'],
            payload['partner_type'],
            payload['category_name'],
            payload['region_name'],
            payload['contact_name'],
            payload['contact_phone'],
            payload['payment_terms'],
            payload['priority'],
            payload['status'],
            payload['remark'],
            payload['created_by'],
            payload['created_at'],
            payload['updated_by'],
            payload['updated_at'],
        ),
    )
    return 'inserted'


def main() -> None:
    parser = argparse.ArgumentParser(description='Import ProcureCrab suppliers into management-system partner table')
    parser.add_argument('--apply', action='store_true', help='Write suppliers into target database')
    parser.add_argument('--operator-id', type=int, default=DEFAULT_OPERATOR_ID, help='Operator ID for created_by/updated_by')
    args = parser.parse_args()

    stats = ImportStats()
    old_conn = connect_db(OLD_DB_CONFIG)
    new_conn = connect_db(NEW_DB_CONFIG)
    try:
        with old_conn.cursor(cursor_factory=RealDictCursor) as old_cur, new_conn.cursor(cursor_factory=RealDictCursor) as new_cur:
            ensure_partner_schema(new_cur)
            suppliers = load_old_suppliers(old_cur)
            stats.total_suppliers = len(suppliers)
            for row in suppliers:
                payload = map_supplier(row, args.operator_id)
                if not payload['partner_code'] or not payload['partner_name']:
                    continue
                if args.apply:
                    action = upsert_partner(new_cur, payload)
                    if action == 'inserted':
                        stats.imported_suppliers += 1
                    else:
                        stats.updated_suppliers += 1
            if args.apply:
                new_conn.commit()
            else:
                new_conn.rollback()
    finally:
        old_conn.close()
        new_conn.close()

    print('apply:', args.apply)
    print('total_suppliers:', stats.total_suppliers)
    print('imported_suppliers:', stats.imported_suppliers)
    print('updated_suppliers:', stats.updated_suppliers)


if __name__ == '__main__':
    main()
