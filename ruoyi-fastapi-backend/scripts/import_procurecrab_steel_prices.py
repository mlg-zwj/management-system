import argparse
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

import psycopg2
from psycopg2.extras import RealDictCursor


NEW_DB_CONFIG = {
    'host': '192.168.3.178',
    'port': 5432,
    'user': 'postgres',
    'password': '123',
    'dbname': 'postgres',
}

DEFAULT_DUMP_PATH = Path(r'D:\wzd\111\total\procurecrab\采购public.sql')
DEFAULT_OPERATOR_ID = 1
SOURCE_TYPE = 'procurecrab_gl_prices'
GL_PRICE_COLUMNS = (
    'id',
    'org_code',
    'item_code',
    'price',
    'item_category',
    'sup_code',
    'sup_name',
    'pricelist_code',
    'pricelist_name',
    'fromdate',
    'todate',
    'created_at',
    'updated_at',
    'status',
    'description',
    'biz_type',
)


@dataclass
class ImportStats:
    total_prices: int = 0
    skipped_prices: int = 0
    imported_prices: int = 0
    updated_prices: int = 0


def connect_db(config: dict):
    return psycopg2.connect(connect_timeout=5, **config)


def _parse_sql_values_tuple(text: str) -> list[Any]:
    start = text.find('(')
    end = text.rfind(')')
    if start < 0 or end < start:
        raise ValueError('INSERT row does not contain a values tuple')

    values_text = text[start + 1 : end]
    values: list[Any] = []
    current: list[str] = []
    in_string = False
    was_quoted = False
    i = 0
    while i < len(values_text):
        ch = values_text[i]
        if in_string:
            if ch == "'":
                if i + 1 < len(values_text) and values_text[i + 1] == "'":
                    current.append("'")
                    i += 2
                    continue
                in_string = False
                i += 1
                continue
            current.append(ch)
            i += 1
            continue

        if ch == "'":
            in_string = True
            was_quoted = True
            i += 1
            continue
        if ch == ',':
            values.append(_convert_sql_value(''.join(current).strip(), was_quoted))
            current = []
            was_quoted = False
            i += 1
            continue
        current.append(ch)
        i += 1

    values.append(_convert_sql_value(''.join(current).strip(), was_quoted))
    return values


def _convert_sql_value(value: str, was_quoted: bool) -> Any:
    if was_quoted:
        return value
    if value.upper() == 'NULL':
        return None
    if value in ('t', 'true'):
        return True
    if value in ('f', 'false'):
        return False
    try:
        return Decimal(value)
    except Exception:
        return value


def iter_gl_price_rows(lines: Iterable[str]) -> Iterable[dict[str, Any]]:
    prefix = 'INSERT INTO "public"."gl_prices" VALUES '
    buffer: list[str] = []
    collecting = False
    for line in lines:
        stripped = line.strip()
        if not collecting:
            if not stripped.startswith(prefix):
                continue
            collecting = True
            buffer = [stripped]
            if stripped.endswith(';'):
                statement = '\n'.join(buffer)
                values = _parse_sql_values_tuple(statement[len(prefix) :].rstrip(';'))
                if len(values) != len(GL_PRICE_COLUMNS):
                    raise ValueError(f'gl_prices row has {len(values)} columns, expected {len(GL_PRICE_COLUMNS)}')
                yield dict(zip(GL_PRICE_COLUMNS, values))
                buffer = []
                collecting = False
            continue

        buffer.append(line.rstrip('\n'))
        if not stripped.endswith(';'):
            continue

        statement = '\n'.join(buffer)
        values = _parse_sql_values_tuple(statement[len(prefix) :].rstrip(';'))
        if len(values) != len(GL_PRICE_COLUMNS):
            raise ValueError(f'gl_prices row has {len(values)} columns, expected {len(GL_PRICE_COLUMNS)}')
        yield dict(zip(GL_PRICE_COLUMNS, values))
        buffer = []
        collecting = False


def parse_dump(path: Path) -> list[dict[str, Any]]:
    with path.open('r', encoding='utf-8') as fp:
        return list(iter_gl_price_rows(fp))


def _bool_value(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).lower() in ('t', 'true', '1', 'yes')


def _blank_to_none(value: Any) -> Any:
    return None if value in ('', None) else value


def _parse_datetime(value: Any) -> datetime | None:
    if value in (None, '', 'infinity', '-infinity'):
        return None
    text = str(value)
    if len(text) == 10:
        return datetime.combine(date.fromisoformat(text), time.min)
    if text.endswith('+08'):
        text = f'{text}:00'
    if text.endswith('+00'):
        text = f'{text}:00'
    return datetime.fromisoformat(text).replace(tzinfo=None)


def _truncate_text(value: Any, max_length: int) -> str | None:
    text = str(value or '').strip()
    if not text:
        return None
    return text[:max_length]


def _is_procurecrab_category_code(value: str) -> bool:
    parts = value.split('-')
    if len(parts) < 2 or not all(part.isdigit() for part in parts):
        return False
    return all(int(part) == 0 for part in parts[:-1])


def _normalize_steel_specification(value: Any) -> str | None:
    text = _truncate_text(value, 200)
    if not text:
        return None
    if _is_procurecrab_category_code(text):
        return None
    return text


def map_steel_price(row: dict[str, Any], operator_id: int = DEFAULT_OPERATOR_ID) -> dict[str, Any]:
    material_mark = _truncate_text(row.get('description'), 100)
    specification = _normalize_steel_specification(row.get('item_category'))
    supplier_code = _truncate_text(row.get('sup_code'), 50)
    supplier_name = _truncate_text(row.get('sup_name'), 200)
    remark_parts = []
    if row.get('pricelist_code'):
        remark_parts.append(f"pricelist={row['pricelist_code']}")
    if row.get('pricelist_name'):
        remark_parts.append(f"name={row['pricelist_name']}")
    if row.get('org_code'):
        remark_parts.append(f"org={row['org_code']}")
    if row.get('biz_type'):
        remark_parts.append(f"biz={row['biz_type']}")
    remark = '; '.join(remark_parts) or None
    return {
        'material_mark': material_mark,
        'material_name': material_mark,
        'specification': specification,
        'unit_price': row.get('price'),
        'unit': 'kg',
        'supplier_id': None,
        'supplier_code': supplier_code,
        'supplier_name': supplier_name,
        'effective_status': 'active' if _bool_value(row.get('status')) else 'inactive',
        'approval_status': 'approved',
        'effective_date': _parse_datetime(row.get('fromdate')),
        'expire_date': _parse_datetime(row.get('todate')),
        'remark': remark,
        'source_type': SOURCE_TYPE,
        'source_ref': str(row.get('id')),
        'created_by': operator_id,
        'created_at': _parse_datetime(row.get('created_at')) or datetime.now(),
        'updated_by': operator_id,
        'updated_at': _parse_datetime(row.get('updated_at')) or datetime.now(),
        'is_deleted': 0,
    }


def ensure_steel_price_schema(cur) -> None:
    for sql in (
        "ALTER TABLE public.procure_steel_price ADD COLUMN IF NOT EXISTS source_type VARCHAR(50)",
        "ALTER TABLE public.procure_steel_price ADD COLUMN IF NOT EXISTS source_ref VARCHAR(100)",
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_steel_price_source
        ON public.procure_steel_price (source_type, source_ref)
        WHERE source_type IS NOT NULL AND source_ref IS NOT NULL
        """,
    ):
        cur.execute(sql)


def _supplier_id_by_code(cur, supplier_code: str | None) -> int | None:
    if not supplier_code:
        return None
    cur.execute(
        """
        SELECT id
        FROM public.partner
        WHERE partner_code = %s AND partner_type = 2 AND COALESCE(is_deleted, 0) = 0
        LIMIT 1
        """,
        (supplier_code,),
    )
    row = cur.fetchone()
    return row['id'] if row else None


def upsert_steel_price(cur, payload: dict[str, Any]) -> str:
    payload = dict(payload)
    payload['supplier_id'] = _supplier_id_by_code(cur, payload.get('supplier_code'))
    cur.execute(
        """
        SELECT id
        FROM public.procure_steel_price
        WHERE source_type = %s AND source_ref = %s
        LIMIT 1
        """,
        (payload['source_type'], payload['source_ref']),
    )
    existing = cur.fetchone()
    params = (
        payload['material_mark'],
        payload['material_name'],
        payload['specification'],
        payload['unit_price'],
        payload['unit'],
        payload['supplier_id'],
        payload['supplier_code'],
        payload['supplier_name'],
        payload['effective_status'],
        payload['approval_status'],
        payload['effective_date'],
        payload['expire_date'],
        payload['remark'],
        payload['source_type'],
        payload['source_ref'],
        payload['updated_by'],
        payload['updated_at'],
    )
    if existing:
        cur.execute(
            """
            UPDATE public.procure_steel_price
            SET material_mark = %s,
                material_name = %s,
                specification = %s,
                unit_price = %s,
                unit = %s,
                supplier_id = %s,
                supplier_code = %s,
                supplier_name = %s,
                effective_status = %s,
                approval_status = %s,
                effective_date = %s,
                expire_date = %s,
                remark = %s,
                source_type = %s,
                source_ref = %s,
                updated_by = %s,
                updated_at = %s,
                is_deleted = 0
            WHERE id = %s
            """,
            params + (existing['id'],),
        )
        return 'updated'

    cur.execute(
        """
        INSERT INTO public.procure_steel_price (
            material_mark, material_name, specification, unit_price, unit,
            supplier_id, supplier_code, supplier_name, effective_status, approval_status,
            effective_date, expire_date, remark, source_type, source_ref,
            created_by, created_at, updated_by, updated_at, is_deleted
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0)
        """,
        params[:-2]
        + (
            payload['created_by'],
            payload['created_at'],
            payload['updated_by'],
            payload['updated_at'],
        ),
    )
    return 'inserted'


def should_import(payload: dict[str, Any]) -> bool:
    return bool(payload.get('material_mark') and payload.get('unit_price') is not None)


def main() -> None:
    parser = argparse.ArgumentParser(description='Import ProcureCrab gl_prices dump into procure_steel_price')
    parser.add_argument('--apply', action='store_true', help='Write steel prices into target database')
    parser.add_argument('--dump-path', type=Path, default=DEFAULT_DUMP_PATH, help='Path to ProcureCrab public SQL dump')
    parser.add_argument('--operator-id', type=int, default=DEFAULT_OPERATOR_ID, help='Operator ID for created_by/updated_by')
    args = parser.parse_args()

    stats = ImportStats()
    rows = parse_dump(args.dump_path)
    stats.total_prices = len(rows)

    conn = connect_db(NEW_DB_CONFIG)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            ensure_steel_price_schema(cur)
            for row in rows:
                payload = map_steel_price(row, args.operator_id)
                if not should_import(payload):
                    stats.skipped_prices += 1
                    continue
                if args.apply:
                    action = upsert_steel_price(cur, payload)
                    if action == 'inserted':
                        stats.imported_prices += 1
                    else:
                        stats.updated_prices += 1
            if args.apply:
                conn.commit()
            else:
                conn.rollback()
    finally:
        conn.close()

    print('apply:', args.apply)
    print('dump_path:', args.dump_path)
    print('total_prices:', stats.total_prices)
    print('skipped_prices:', stats.skipped_prices)
    print('imported_prices:', stats.imported_prices)
    print('updated_prices:', stats.updated_prices)


if __name__ == '__main__':
    main()
