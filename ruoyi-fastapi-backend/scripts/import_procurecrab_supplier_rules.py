import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

import psycopg2
from psycopg2.extras import RealDictCursor


OLD_DB_CONFIG = {
    'host': '192.168.3.178',
    'port': 5432,
    'user': 'postgres',
    'password': '123',
    'dbname': '\u91c7\u8d2d',
}

NEW_DB_CONFIG = {
    'host': '192.168.3.178',
    'port': 5432,
    'user': 'postgres',
    'password': '123',
    'dbname': 'postgres',
}

SOURCE_SYSTEM = 'procurecrab'
DEFAULT_OPERATOR_ID = 1
MATERIAL_CATEGORY_MAP = {
    'WUJIN': 'hardware_standard',
    'GANGLIAO': 'steel_plate',
}


@dataclass
class ImportStats:
    total_rules: int = 0
    imported_rules: int = 0
    updated_rules: int = 0
    skipped_rules: int = 0
    missing_partner_rules: int = 0


def connect_db(config: dict):
    return psycopg2.connect(connect_timeout=5, **config)


def ensure_match_rule_schema(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS public.purchase_request_supplier_match_rule (
            id BIGSERIAL PRIMARY KEY,
            material_category VARCHAR(50),
            material_id BIGINT,
            supplier_id BIGINT,
            supplier_code VARCHAR(50),
            supplier_name VARCHAR(200),
            priority BIGINT DEFAULT 100,
            keyword_text TEXT,
            is_exact SMALLINT DEFAULT 0,
            start_date DATE,
            end_date DATE,
            force_split SMALLINT DEFAULT 0,
            category_name VARCHAR(200),
            match_scope VARCHAR(50),
            group_prefix VARCHAR(50),
            legacy_category_name VARCHAR(200),
            source_system VARCHAR(50),
            source_rule_id BIGINT,
            status VARCHAR(20) DEFAULT 'active',
            remark VARCHAR(500),
            created_by BIGINT,
            created_at TIMESTAMP DEFAULT now(),
            updated_by BIGINT,
            updated_at TIMESTAMP
        )
        """
    )
    alter_sql_list = [
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS keyword_text TEXT",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS supplier_code VARCHAR(50)",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS is_exact SMALLINT DEFAULT 0",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS start_date DATE",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS end_date DATE",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS force_split SMALLINT DEFAULT 0",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS category_name VARCHAR(200)",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS match_scope VARCHAR(50)",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS group_prefix VARCHAR(50)",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS legacy_category_name VARCHAR(200)",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS source_system VARCHAR(50)",
        "ALTER TABLE public.purchase_request_supplier_match_rule ADD COLUMN IF NOT EXISTS source_rule_id BIGINT",
    ]
    for sql in alter_sql_list:
        cur.execute(sql)
    cur.execute("ALTER TABLE public.purchase_request_supplier_match_rule ALTER COLUMN supplier_id DROP NOT NULL")
    cur.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_supplier_match_rule_source
        ON public.purchase_request_supplier_match_rule (source_system, source_rule_id)
        WHERE source_system IS NOT NULL AND source_rule_id IS NOT NULL
        """
    )


def load_old_rules(cur) -> list[dict]:
    cur.execute(
        """
        SELECT
            id,
            supplier_code,
            biz_type,
            priority,
            is_exact,
            is_enabled,
            start_date,
            end_date,
            remark,
            category_name,
            keywords,
            force_split
        FROM public.pc_keyword_rules
        ORDER BY id
        """
    )
    return list(cur.fetchall())


def load_partner_map(cur) -> dict[str, dict]:
    cur.execute(
        """
        SELECT id, partner_code, partner_name
        FROM public.partner
        WHERE partner_type = 2 AND COALESCE(is_deleted, 0) = 0
        """
    )
    return {row['partner_code']: row for row in cur.fetchall() if row.get('partner_code')}


def map_rule(rule: dict, partner: dict) -> dict:
    material_category = MATERIAL_CATEGORY_MAP.get(rule['biz_type'])
    return {
        'material_category': material_category,
        'material_id': None,
        'supplier_id': partner['id'],
        'supplier_code': rule['supplier_code'],
        'supplier_name': partner['partner_name'],
        'priority': rule['priority'] if rule['priority'] is not None else 100,
        'keyword_text': rule['keywords'],
        'is_exact': 1 if rule['is_exact'] else 0,
        'start_date': rule['start_date'],
        'end_date': rule['end_date'],
        'force_split': 1 if rule['force_split'] else 0,
        'category_name': rule['category_name'],
        'match_scope': 'material_name',
        'group_prefix': '钢料' if material_category == 'steel_plate' else '五金',
        'legacy_category_name': rule['category_name'],
        'source_system': SOURCE_SYSTEM,
        'source_rule_id': rule['id'],
        'status': 'active' if rule['is_enabled'] else 'inactive',
        'remark': rule['remark'],
    }


def upsert_rule(cur, payload: dict, operator_id: int) -> str:
    cur.execute(
        """
        SELECT id
        FROM public.purchase_request_supplier_match_rule
        WHERE source_system = %s AND source_rule_id = %s
        """,
        (payload['source_system'], payload['source_rule_id']),
    )
    existing = cur.fetchone()
    if existing:
        cur.execute(
            """
            UPDATE public.purchase_request_supplier_match_rule
            SET material_category = %s,
                material_id = %s,
                supplier_id = %s,
                supplier_code = %s,
                supplier_name = %s,
                priority = %s,
                keyword_text = %s,
                is_exact = %s,
                start_date = %s,
                end_date = %s,
                force_split = %s,
                category_name = %s,
                match_scope = %s,
                group_prefix = %s,
                legacy_category_name = %s,
                status = %s,
                remark = %s,
                updated_by = %s,
                updated_at = %s
            WHERE id = %s
            """,
            (
                payload['material_category'],
                payload['material_id'],
                payload['supplier_id'],
                payload['supplier_code'],
                payload['supplier_name'],
                payload['priority'],
                payload['keyword_text'],
                payload['is_exact'],
                payload['start_date'],
                payload['end_date'],
                payload['force_split'],
                payload['category_name'],
                payload['match_scope'],
                payload['group_prefix'],
                payload['legacy_category_name'],
                payload['status'],
                payload['remark'],
                operator_id,
                datetime.now(),
                existing['id'],
            ),
        )
        return 'updated'

    cur.execute(
        """
        INSERT INTO public.purchase_request_supplier_match_rule (
            material_category,
            material_id,
            supplier_id,
            supplier_code,
            supplier_name,
            priority,
            keyword_text,
            is_exact,
            start_date,
            end_date,
            force_split,
            category_name,
            match_scope,
            group_prefix,
            legacy_category_name,
            source_system,
            source_rule_id,
            status,
            remark,
            created_by,
            created_at,
            updated_by,
            updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            payload['material_category'],
            payload['material_id'],
            payload['supplier_id'],
            payload['supplier_code'],
            payload['supplier_name'],
            payload['priority'],
            payload['keyword_text'],
            payload['is_exact'],
            payload['start_date'],
            payload['end_date'],
            payload['force_split'],
            payload['category_name'],
            payload['match_scope'],
            payload['group_prefix'],
            payload['legacy_category_name'],
            payload['source_system'],
            payload['source_rule_id'],
            payload['status'],
            payload['remark'],
            operator_id,
            datetime.now(),
            operator_id,
            datetime.now(),
        ),
    )
    return 'inserted'


def main() -> None:
    parser = argparse.ArgumentParser(description='Import procurecrab supplier keyword rules into purchase_request_supplier_match_rule')
    parser.add_argument('--apply', action='store_true', help='Write imported rules into target database')
    parser.add_argument('--operator-id', type=int, default=DEFAULT_OPERATOR_ID, help='Operator ID for created_by/updated_by')
    args = parser.parse_args()

    stats = ImportStats()
    category_counter = Counter()

    old_conn = connect_db(OLD_DB_CONFIG)
    new_conn = connect_db(NEW_DB_CONFIG)
    try:
        with old_conn.cursor(cursor_factory=RealDictCursor) as old_cur, new_conn.cursor(cursor_factory=RealDictCursor) as new_cur:
            ensure_match_rule_schema(new_cur)
            partner_map = load_partner_map(new_cur)
            old_rules = load_old_rules(old_cur)
            stats.total_rules = len(old_rules)

            for rule in old_rules:
                material_category = MATERIAL_CATEGORY_MAP.get(rule['biz_type'])
                if not material_category:
                    stats.skipped_rules += 1
                    continue
                partner = partner_map.get(rule['supplier_code'])
                if not partner:
                    stats.missing_partner_rules += 1
                    stats.skipped_rules += 1
                    continue

                payload = map_rule(rule, partner)
                category_counter[material_category] += 1
                if args.apply:
                    action = upsert_rule(new_cur, payload, args.operator_id)
                    if action == 'inserted':
                        stats.imported_rules += 1
                    else:
                        stats.updated_rules += 1

            if args.apply:
                new_conn.commit()
            else:
                new_conn.rollback()

    finally:
        old_conn.close()
        new_conn.close()

    print('apply:', args.apply)
    print('total_rules:', stats.total_rules)
    print('imported_rules:', stats.imported_rules)
    print('updated_rules:', stats.updated_rules)
    print('skipped_rules:', stats.skipped_rules)
    print('missing_partner_rules:', stats.missing_partner_rules)
    print('category_distribution:', dict(category_counter))


if __name__ == '__main__':
    main()
