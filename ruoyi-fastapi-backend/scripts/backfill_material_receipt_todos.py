"""补写已发货但未落库的 material_receipt_confirm 待办 + 加工方 Agent 通知。"""
from __future__ import annotations

import asyncio
import json

import asyncpg


async def main() -> None:
    conn = await asyncpg.connect(
        host="192.168.3.178",
        port=5432,
        user="postgres",
        password="123",
        database="postgres",
    )
    try:
        rows = await conn.fetch(
            """
            SELECT ms.id AS shipment_id, ms.shipment_no, ms.tracking_no, ms.logistics_company,
                   ms.created_by, o.id AS order_id, o.order_no, o.supplier_id, o.project_id,
                   p.project_no, s.name AS supplier_name
            FROM entrust_material_shipments ms
            JOIN entrust_outsource_orders o ON o.id = ms.order_id
            LEFT JOIN entrust_projects p ON p.id = o.project_id
            LEFT JOIN entrust_suppliers s ON s.id = o.supplier_id
            WHERE o.status = 'open'
              AND NOT EXISTS (
                SELECT 1 FROM entrust_supplier_todos t
                WHERE t.todo_type = 'material_receipt_confirm'
                  AND t.ref_type = 'shipment'
                  AND t.ref_id = ms.id
              )
              AND EXISTS (
                SELECT 1 FROM entrust_material_shipment_lines l
                WHERE l.shipment_id = ms.id
                  AND COALESCE(l.receipt_status, '') NOT IN ('received', 'partial')
              )
            ORDER BY ms.id DESC
            LIMIT 50
            """
        )
        if not rows:
            print("no missing material_receipt_confirm todos")
            return

        for row in rows:
            shipment_id = int(row["shipment_id"])
            order_id = int(row["order_id"])
            supplier_id = int(row["supplier_id"])
            project_no = row["project_no"] or "未关联"
            order_no = row["order_no"]
            shipment_no = row["shipment_no"]
            created_by = int(row["created_by"] or 0)

            description = f"工单 {order_no} 已发出原料 {shipment_no}，请确认收料"
            if row["tracking_no"]:
                logistics = (row["logistics_company"] or "").strip()
                detail = f"{logistics} {row['tracking_no']}".strip()
                if detail:
                    description += f"（物流 {detail}）"

            await conn.execute(
                """
                INSERT INTO entrust_supplier_todos (
                    supplier_id, todo_type, title, description, ref_type, ref_id,
                    status, payload, created_by, created_at, updated_at
                )
                VALUES ($1, 'material_receipt_confirm', $2, $3, 'shipment', $4, 'pending', $5::jsonb, $6, NOW(), NOW())
                """,
                supplier_id,
                f"来料确认：{shipment_no}",
                description,
                shipment_id,
                json.dumps(
                    {
                        "projectNo": project_no,
                        "orderNo": order_no,
                        "orderId": order_id,
                        "shipmentId": shipment_id,
                        "shipmentNo": shipment_no,
                    },
                    ensure_ascii=False,
                ),
                created_by,
            )

            processor_user_id = await conn.fetchval(
                """
                SELECT user_id FROM (
                    SELECT s.user_id AS user_id
                    FROM entrust_suppliers s
                    WHERE s.id = $1 AND s.user_id IS NOT NULL
                    UNION ALL
                    SELECT u.user_id
                    FROM sys_user u
                    WHERE u.partner_id = $1 AND u.status = '0' AND u.del_flag = '0'
                ) t
                WHERE user_id IS NOT NULL
                ORDER BY user_id DESC
                LIMIT 1
                """,
                supplier_id,
            )
            if processor_user_id:
                payload = {
                    "orderNo": order_no,
                    "orderId": order_id,
                    "projectNo": project_no,
                    "projectId": row["project_id"],
                    "shipmentId": shipment_id,
                    "shipmentNo": shipment_no,
                    "uiActions": [
                        {
                            "id": f"confirm-material-{shipment_id}",
                            "title": f"确认收料 {shipment_no}",
                            "description": "前往原料收货页确认收料",
                            "actionType": "chat.suggested_question.send",
                            "prompt": f"{order_no} 确认收料",
                            "riskLevel": "medium",
                        }
                    ],
                }
                exists = await conn.fetchval(
                    """
                    SELECT id FROM entrust_agent_notifications
                    WHERE notification_type = 'material_shipment_pending'
                      AND target_user_id = $1
                      AND payload->>'shipmentId' = $2
                    LIMIT 1
                    """,
                    int(processor_user_id),
                    str(shipment_id),
                )
                if not exists:
                    await conn.execute(
                        """
                        INSERT INTO entrust_agent_notifications (
                            target_user_id, supplier_id, supplier_name, notification_type,
                            title, message, payload, status, created_at
                        )
                        VALUES ($1, $2, $3, 'material_shipment_pending', $4, $5, $6::jsonb, 'unread', NOW())
                        """,
                        int(processor_user_id),
                        supplier_id,
                        row["supplier_name"] or f"加工方#{supplier_id}",
                        f"来料待确认：{shipment_no}",
                        f"项目 {project_no} 工单 {order_no} 已发出原料 {shipment_no}，请确认收料。",
                        json.dumps(payload, ensure_ascii=False),
                    )
            print(
                f"backfilled shipment {shipment_no} order={order_no} "
                f"supplier={supplier_id} processor_user={processor_user_id}"
            )
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
