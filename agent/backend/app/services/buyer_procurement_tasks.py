"""采购员任务服务兼容入口。

真实编排在 procurement 领域模块，旧路径只保留给历史调用和测试导入。
"""

from __future__ import annotations

from backend.app.modules.procurement.handlers.buyer_task_workflow import (
    BuyerProcurementTaskWorkflow,
    ERP_SPLIT_TIMEOUT_SECONDS,
)


class BuyerProcurementTaskService(BuyerProcurementTaskWorkflow):
    """旧 service 名称兼容层。"""


__all__ = ["BuyerProcurementTaskService", "ERP_SPLIT_TIMEOUT_SECONDS"]
