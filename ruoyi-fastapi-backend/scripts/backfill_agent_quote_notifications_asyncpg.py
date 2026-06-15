"""Backfill missing quotation_submitted agent notifications via asyncpg."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime
from decimal import Decimal

import asyncpg


def _json_default(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(type(value))


async def _target_user_ids(conn, inquiry_created_by: int) -> list[int]:
    manager_rows = await conn.fetch(
        """
        SELECT u.user_id
        FROM sys_user u
        JOIN sys_user_role ur ON u.user_id = ur.user_id
        JOIN sys_role r ON ur.role_id = r.role_id
        WHERE r.role_key = 'purchase_manager'
          AND u.status = '0'
          AND u.del_flag = '0'
        """
    )
    outsource_rows = await conn.fetch(
        """
        SELECT u.user_id
        FROM sys_user u
        JOIN sys_user_role ur ON u.user_id = ur.user_id
        JOIN sys_role r ON ur.role_id = r.role_id
        WHERE r.role_key IN ('outsource_manager', 'outsource_supervisor', 'production_outsource_manager')
          AND u.status = '0'
          AND u.del_flag = '0'
        """
    )
    ids = {int(inquiry_created_by)} if inquiry_created_by else set()
    ids.update(int(row["user_id"]) for row in manager_rows)
    ids.update(int(row["user_id"]) for row in outsource_rows)
    return sorted(uid for uid in ids if uid)


async def main() -> None:
    conn = await asyncpg.connect("postgresql://postgres:123@192.168.3.178:5432/postgres")
    try:
        existing_quote_ids = {
            int(row["quotationid"])
            for row in await conn.fetch(
                """
                SELECT payload->>'quotationId' AS quotationId
                FROM entrust_agent_notifications
                WHERE notification_type = 'quotation_submitted'
                  AND payload->>'quotationId' IS NOT NULL
                """
            )
            if row["quotationid"] and str(row["quotationid"]).isdigit()
        }
        rows = await conn.fetch(
            """
            SELECT
              q.id AS quotation_id,
              q.unit_price,
              q.submitted_at,
              i.id AS invitation_id,
              i.supplier_id,
              r.id AS inquiry_id,
              r.project_id,
              r.created_by,
              p.project_no,
              p.name AS project_name,
              s.name AS supplier_name
            FROM entrust_quotations q
            JOIN entrust_invitations i ON i.id = q.invitation_id
            JOIN entrust_outsource_requests r ON r.id = i.request_id
            LEFT JOIN entrust_projects p ON p.id = r.project_id
            LEFT JOIN entrust_suppliers s ON s.id = i.supplier_id
            WHERE i.status = 'quoted'
            ORDER BY q.submitted_at DESC NULLS LAST
            LIMIT 50
            """
        )
        created = 0
        for row in rows:
            quote_id = int(row["quotation_id"])
            if quote_id in existing_quote_ids:
                continue
            project_no = row["project_no"] or ""
            supplier_name = row["supplier_name"] or f"加工商#{row['supplier_id']}"
            unit_price = row["unit_price"]
            unit_price_label = f"¥{unit_price}" if unit_price is not None else "未填写"
            prompt = f"{project_no} 查看报价" if project_no else "查看报价"
            target_ids = await _target_user_ids(conn, int(row["created_by"] or 0))
            if not target_ids:
                print(f"skip quote={quote_id}: no target users")
                continue
            for uid in target_ids:
                payload = {
                    "quotationId": quote_id,
                    "invitationId": int(row["invitation_id"]),
                    "inquiryId": int(row["inquiry_id"]),
                    "projectId": int(row["project_id"]) if row["project_id"] else None,
                    "projectNo": project_no or None,
                    "projectName": row["project_name"],
                    "supplierId": int(row["supplier_id"]) if row["supplier_id"] else None,
                    "supplierName": supplier_name,
                    "unitPrice": float(unit_price) if unit_price is not None else None,
                    "quotedAt": row["submitted_at"].isoformat() if row["submitted_at"] else None,
                    "uiActions": [
                        {
                            "id": f"view-quote-{quote_id}",
                            "title": f"查看 {supplier_name} 报价",
                            "description": "查看完整报价详情并定标",
                            "actionType": "chat.suggested_question.send",
                            "prompt": prompt,
                            "riskLevel": "low",
                        }
                    ],
                }
                notification_id = await conn.fetchval(
                    """
                    INSERT INTO entrust_agent_notifications (
                      target_user_id, supplier_id, supplier_name, notification_type,
                      title, message, payload, status, created_at
                    )
                    VALUES ($1, $2, $3, 'quotation_submitted', $4, $5, $6::jsonb, 'unread', NOW())
                    RETURNING id
                    """,
                    uid,
                    row["supplier_id"],
                    supplier_name,
                    f"加工商 {supplier_name} 已提交报价",
                    (
                        f"项目 {project_no or '未关联'} 收到 {supplier_name} 的报价："
                        f"单价 {unit_price_label}。点击下方按钮查看完整报价。"
                    ),
                    json.dumps(payload, default=_json_default),
                )
                enriched_actions = []
                for item in payload["uiActions"]:
                    enriched = dict(item)
                    enriched["notificationId"] = int(notification_id)
                    enriched["messageId"] = f"assistant:agent-notify:{notification_id}"
                    enriched_actions.append(enriched)
                payload["uiActions"] = enriched_actions
                await conn.execute(
                    "UPDATE entrust_agent_notifications SET payload = $1::jsonb WHERE id = $2",
                    json.dumps(payload, default=_json_default),
                    notification_id,
                )
            created += 1
            print(f"backfilled quote={quote_id} project={project_no} users={len(target_ids)}")
        total = await conn.fetchval("SELECT COUNT(*) FROM entrust_agent_notifications")
        print(f"done: quotes_backfilled={created}, total_notifications={total}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
