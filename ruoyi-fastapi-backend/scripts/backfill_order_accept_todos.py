"""补写已定标但未落库的 order_accept 待办 + 加工方 Agent 通知。"""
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
            SELECT o.id AS order_id, o.order_no, o.supplier_id, o.project_id, o.created_by,
                   p.project_no, s.name AS supplier_name
            FROM entrust_outsource_orders o
            LEFT JOIN entrust_projects p ON p.id = o.project_id
            LEFT JOIN entrust_suppliers s ON s.id = o.supplier_id
            WHERE o.status = 'open'
              AND NOT EXISTS (
                SELECT 1 FROM entrust_supplier_todos t
                WHERE t.ref_type = 'order' AND t.ref_id = o.id AND t.todo_type = 'order_accept'
              )
            ORDER BY o.id DESC
            LIMIT 20
            """
        )
        if not rows:
            print("no missing order_accept todos")
            return

        for row in rows:
            order_id = int(row["order_id"])
            supplier_id = int(row["supplier_id"])
            project_no = row["project_no"] or "未关联"
            order_no = row["order_no"]
            created_by = int(row["created_by"] or 0)

            await conn.execute(
                """
                INSERT INTO entrust_supplier_todos (
                    supplier_id, todo_type, title, description, ref_type, ref_id,
                    status, payload, created_by, created_at, updated_at
                )
                VALUES ($1, 'order_accept', $2, $3, 'order', $4, 'pending', $5::jsonb, $6, NOW(), NOW())
                """,
                supplier_id,
                f"接单确认：{order_no}",
                f"项目 {project_no} 已定标，请确认接单",
                order_id,
                json.dumps(
                    {
                        "projectNo": project_no,
                        "orderNo": order_no,
                        "orderId": order_id,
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
                    "uiActions": [
                        {
                            "id": f"accept-order-{order_id}",
                            "title": f"确认接单 {order_no}",
                            "description": "查看工单详情并确认是否接单",
                            "actionType": "chat.suggested_question.send",
                            "prompt": f"{order_no} 确认接单",
                            "riskLevel": "medium",
                        }
                    ],
                }
                exists = await conn.fetchval(
                    """
                    SELECT id FROM entrust_agent_notifications
                    WHERE notification_type = 'order_pending_accept'
                      AND target_user_id = $1
                      AND payload->>'orderId' = $2
                    LIMIT 1
                    """,
                    int(processor_user_id),
                    str(order_id),
                )
                if not exists:
                    await conn.execute(
                        """
                        INSERT INTO entrust_agent_notifications (
                            target_user_id, supplier_id, supplier_name, notification_type,
                            title, message, payload, status, created_at
                        )
                        VALUES ($1, $2, $3, 'order_pending_accept', $4, $5, $6::jsonb, 'unread', NOW())
                        """,
                        int(processor_user_id),
                        supplier_id,
                        row["supplier_name"] or f"加工方#{supplier_id}",
                        f"新工单待接单：{order_no}",
                        f"项目 {project_no} 已定标给您，请在待办或对话中确认接单。",
                        json.dumps(payload, ensure_ascii=False),
                    )
            print(f"backfilled order {order_no} supplier={supplier_id} processor_user={processor_user_id}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
