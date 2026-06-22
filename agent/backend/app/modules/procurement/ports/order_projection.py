"""采购员流程创建正式采购单投影的端口。"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

CreateProcurementOrder = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
