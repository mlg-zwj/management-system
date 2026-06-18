"""统一任务平台的业务 adapter。"""

from backend.app.platform.tasks.adapters.business import (
    approval_payload_to_agent_task,
    normalize_business_task_status,
    outsource_payload_to_agent_task,
    quality_payload_to_agent_task,
    warehouse_payload_to_agent_task,
)
from backend.app.platform.tasks.adapters.procurement import (
    buyer_procurement_task_to_agent_task,
    buyer_procurement_tasks_to_agent_tasks,
    normalize_procurement_task_status,
    supplier_lifecycle_projection,
    supplier_order_to_agent_task,
    supplier_orders_to_agent_tasks,
)

__all__ = [
    "approval_payload_to_agent_task",
    "buyer_procurement_task_to_agent_task",
    "buyer_procurement_tasks_to_agent_tasks",
    "normalize_business_task_status",
    "normalize_procurement_task_status",
    "outsource_payload_to_agent_task",
    "quality_payload_to_agent_task",
    "supplier_lifecycle_projection",
    "supplier_order_to_agent_task",
    "supplier_orders_to_agent_tasks",
    "warehouse_payload_to_agent_task",
]
