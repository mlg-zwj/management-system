"""供应商超时兼容 workflow facade。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

DEFAULT_REPLY_TIMEOUT_MINUTES = 30


@dataclass(slots=True)
class SupplierTimeoutWorkflow:
    default_reply_timeout_minutes: int = DEFAULT_REPLY_TIMEOUT_MINUTES

    async def mark_priced_order_timeouts(
        self,
        *,
        timeout_minutes: int | None = None,
    ) -> list[dict[str, Any]]:
        return await mark_priced_order_timeouts(
            timeout_minutes=timeout_minutes or self.default_reply_timeout_minutes
        )


async def mark_priced_order_timeouts(
    *,
    timeout_minutes: int = DEFAULT_REPLY_TIMEOUT_MINUTES,
) -> list[dict[str, Any]]:
    # 历史兼容接口：正式采购单的超时和换供应商由 ERP 决策。
    _ = timeout_minutes
    return []
