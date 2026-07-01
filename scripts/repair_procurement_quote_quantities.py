from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import psycopg2
import psycopg2.extras


ROOT = Path(__file__).resolve().parents[1]


def load_env() -> dict[str, str]:
    result: dict[str, str] = {}
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            text = line.strip()
            if not text or text.startswith("#") or "=" not in text:
                continue
            key, value = text.split("=", 1)
            result[key.strip()] = value.strip().strip('"').strip("'")
    return {**result, **os.environ}


def number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def first(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def line_for_detail(lines: list[dict[str, Any]], detail: dict[str, Any], index: int) -> dict[str, Any] | None:
    detail_id = int_or_none(detail.get("requestDetailId"))
    material_no = str(detail.get("materialNo") or "").strip()
    material_name = str(detail.get("materialName") or "").strip()
    specification = str(detail.get("specification") or "").strip()
    for line in lines:
        line_detail_id = int_or_none(first(line, "requestDetailId", "request_detail_id", "detailId", "detail_id"))
        if detail_id is not None and line_detail_id == detail_id:
            return line
        line_index = int_or_none(first(line, "detailIndex", "detail_index"))
        if line_index is not None and line_index in {index, index + 1}:
            return line
        if material_no and str(first(line, "materialNo", "material_no") or "").strip() == material_no:
            return line
        if (
            material_name
            and specification
            and str(first(line, "materialName", "material_name") or "").strip() == material_name
            and str(first(line, "specification", "spec") or "").strip() == specification
        ):
            return line
    return lines[index] if index < len(lines) else None


def normalize_reply(reply: dict[str, Any], details: list[dict[str, Any]]) -> tuple[dict[str, Any], str | None]:
    lines = [item for item in (reply.get("linePrices") or reply.get("line_prices") or []) if isinstance(item, dict)]
    if not details:
        return reply, "no_details"
    if not lines and number(first(reply, "unitPrice", "unit_price", "quotedPrice", "price")) is None:
        return reply, "no_line_or_unit_price"

    normalized = dict(reply)
    normalized_lines: list[dict[str, Any]] = []
    total = 0.0
    has_price = False
    for index, detail in enumerate(details):
        line = line_for_detail(lines, detail, index) or {}
        unit_price = number(first(line, "quotedPrice", "unitPrice", "price", "quoted_price", "unit_price"))
        if unit_price is None:
            unit_price = number(first(reply, "unitPrice", "unit_price", "quotedPrice", "price"))
        quantity = number(first(detail, "quantity", "groupQuantity")) or 0.0
        line_total = round(unit_price * quantity, 2) if unit_price is not None else None
        if line_total is not None:
            total += line_total
            has_price = True
        item = {
            **line,
            "requestDetailId": detail.get("requestDetailId"),
            "detailIndex": index + 1,
            "materialNo": detail.get("materialNo"),
            "materialName": detail.get("materialName"),
            "specification": detail.get("specification"),
            "quantity": quantity,
            "groupQuantity": quantity,
        }
        if unit_price is not None:
            item["quotedPrice"] = unit_price
        if line_total is not None:
            item["totalPrice"] = line_total
        normalized_lines.append(item)
    if not has_price:
        return reply, "no_priced_lines"

    normalized["linePrices"] = normalized_lines
    normalized["totalPrice"] = round(total, 2)
    normalized["finalConfirmedPrice"] = round(total, 2)
    if isinstance(reply.get("reply"), dict):
        nested, reason = normalize_reply(reply["reply"], details)
        if reason is None:
            normalized["reply"] = nested
    return normalized, None


def group_details(cur, group_id: int) -> list[dict[str, Any]]:
    cur.execute(
        """
        select request_detail_id, material_no, material_name, specification, group_quantity
        from purchase_request_split_group_detail
        where group_id = %s
        order by sorted_no nulls last, id
        """,
        (group_id,),
    )
    return [
        {
            "requestDetailId": row["request_detail_id"],
            "materialNo": row["material_no"],
            "materialName": row["material_name"],
            "specification": row["specification"],
            "quantity": number(row["group_quantity"]) or 0.0,
            "groupQuantity": number(row["group_quantity"]) or 0.0,
        }
        for row in cur.fetchall()
    ]


def repair_dispatch_replies(conn, *, apply: bool, limit: int | None) -> dict[str, Any]:
    updated: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        sql = """
            select id, source_id, reply
            from purchase_supplier_ai_dispatch
            where source_type = 'split_group'
              and stage = 'quote'
              and reply is not null
              and coalesce(is_deleted, 0) <> 1
            order by id desc
        """
        if limit:
            sql += " limit %s"
            cur.execute(sql, (limit,))
        else:
            cur.execute(sql)
        rows = cur.fetchall()
        for row in rows:
            reply = row["reply"] if isinstance(row["reply"], dict) else {}
            details = group_details(cur, int(row["source_id"]))
            normalized, reason = normalize_reply(reply, details)
            if reason is not None:
                skipped.append({"dispatchId": row["id"], "groupId": row["source_id"], "reason": reason})
                continue
            if normalized == reply:
                continue
            updated.append(
                {
                    "dispatchId": row["id"],
                    "groupId": row["source_id"],
                    "oldTotal": first(reply, "totalPrice", "finalConfirmedPrice"),
                    "newTotal": normalized.get("totalPrice"),
                }
            )
            if apply:
                cur.execute(
                    """
                    update purchase_supplier_ai_dispatch
                    set reply = %s, updated_at = now()
                    where id = %s
                    """,
                    (psycopg2.extras.Json(normalized), row["id"]),
                )
    return {"updated": updated, "skipped": skipped}


def repair_order_totals(conn, *, apply: bool, limit: int | None) -> dict[str, Any]:
    updated: list[dict[str, Any]] = []
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        sql = """
            select po.id, po.order_no, po.total_amount, round(sum(coalesce(pod.total_price, 0))::numeric, 2) as detail_total
            from purchase_order po
            join purchase_order_detail pod on pod.order_id = po.id
            where coalesce(po.is_deleted, 0) <> 1
            group by po.id
            having round(sum(coalesce(pod.total_price, 0))::numeric, 2) > 0
               and abs(coalesce(po.total_amount, 0) - round(sum(coalesce(pod.total_price, 0))::numeric, 2)) > 0.01
            order by po.id desc
        """
        if limit:
            sql += " limit %s"
            cur.execute(sql, (limit,))
        else:
            cur.execute(sql)
        for row in cur.fetchall():
            updated.append(
                {
                    "orderId": row["id"],
                    "orderNo": row["order_no"],
                    "oldTotal": float(row["total_amount"] or 0),
                    "newTotal": float(row["detail_total"] or 0),
                }
            )
            if apply:
                cur.execute(
                    "update purchase_order set total_amount = %s, updated_at = now() where id = %s",
                    (row["detail_total"], row["id"]),
                )
    return {"updated": updated}


def main() -> None:
    parser = argparse.ArgumentParser(description="Repair procurement split-group quote quantities and order totals.")
    parser.add_argument("--apply", action="store_true", help="Write changes. Defaults to dry-run.")
    parser.add_argument("--limit", type=int, default=None, help="Limit scanned dispatch/order rows.")
    args = parser.parse_args()
    env = load_env()
    conn = psycopg2.connect(
        host=env.get("ERP_DB_HOST", "127.0.0.1"),
        port=int(env.get("ERP_DB_PORT", "5432")),
        user=env.get("ERP_DB_USERNAME", "postgres"),
        password=env.get("ERP_DB_PASSWORD", ""),
        dbname=env.get("ERP_DB_DATABASE", "erp"),
    )
    try:
        conn.autocommit = False
        result = {
            "mode": "apply" if args.apply else "dry-run",
            "dispatchReplies": repair_dispatch_replies(conn, apply=args.apply, limit=args.limit),
            "orderTotals": repair_order_totals(conn, apply=args.apply, limit=args.limit),
        }
        if args.apply:
            conn.commit()
        else:
            conn.rollback()
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
