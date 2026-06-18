"""ERP 回写事件处理占位。

当前采购回写仍由旧 service/outbox 承担。该模块先固定扩展点，
后续只迁移 payload 构造和 outbox 入队，不直接在 handler 中写 ERP 主库。
"""

from __future__ import annotations

from backend.app.modules.procurement.core.dispatcher import ProcurementEventContext
from backend.app.modules.procurement.core.events import DomainEvent


async def handle_order_published(
    event: DomainEvent,
    context: ProcurementEventContext,
) -> None:
    _ = event, context

