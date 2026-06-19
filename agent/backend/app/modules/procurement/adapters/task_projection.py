"""采购任务投影兼容 facade。

新代码应直接依赖 buyer_task_projection_payloads.py、
supplier_task_projection_payloads.py 或 task_projection_utils.py。
"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_task_projection_payloads import (
    buyer_procurement_task_to_agent_task,
    buyer_procurement_tasks_to_agent_tasks,
)
from backend.app.modules.procurement.adapters.supplier_task_lifecycle_projection import (
    supplier_lifecycle_projection,
)
from backend.app.modules.procurement.adapters.supplier_task_projection_payloads import (
    supplier_order_to_agent_task,
    supplier_orders_to_agent_tasks,
)
from backend.app.modules.procurement.adapters.task_projection_utils import (
    normalize_procurement_task_status,
)

__all__ = [
    "buyer_procurement_task_to_agent_task",
    "buyer_procurement_tasks_to_agent_tasks",
    "normalize_procurement_task_status",
    "supplier_lifecycle_projection",
    "supplier_order_to_agent_task",
    "supplier_orders_to_agent_tasks",
]
