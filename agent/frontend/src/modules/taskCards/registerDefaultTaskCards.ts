"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { ApprovalStepTaskCard } from "@/modules/approval/taskCards/ApprovalStepTaskCard";
import { OutsourceExceptionTaskCard } from "@/modules/outsource/taskCards/OutsourceExceptionTaskCard";
import { ProcurementIntakeTaskCard } from "@/modules/procurement/taskCards/ProcurementIntakeTaskCard";
import { QualityIssueTaskCard } from "@/modules/quality/taskCards/QualityIssueTaskCard";
import { SupplierOrderTaskCard } from "@/modules/supplier/taskCards/SupplierOrderTaskCard";
import { WarehouseTaskCard } from "@/modules/warehouse/taskCards/WarehouseTaskCard";

let registered = false;

export function ensureDefaultTaskCardsRegistered() {
  if (registered) {
    return;
  }
  taskCardRegistry.register(
    {
      domain: "procurement",
      taskType: "procurement_intake",
      renderer: ProcurementIntakeTaskCard,
      label: "采购待拆单",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "procurement",
      taskType: "supplier_order_response",
      renderer: SupplierOrderTaskCard,
      label: "供应商订单",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "warehouse",
      taskType: "warehouse_inbound_confirm",
      renderer: WarehouseTaskCard,
      label: "入库确认",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "warehouse",
      taskType: "warehouse_inventory_check",
      renderer: WarehouseTaskCard,
      label: "库存核对",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "approval",
      taskType: "approval_step",
      renderer: ApprovalStepTaskCard,
      label: "审批步骤",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "procurement",
      taskType: "procurement_exception_approval",
      renderer: ApprovalStepTaskCard,
      label: "采购异常审批",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "quality",
      taskType: "quality_issue",
      renderer: QualityIssueTaskCard,
      label: "质量异常",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "quality",
      taskType: "quality_inspection",
      renderer: QualityIssueTaskCard,
      label: "质量检验",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "outsource",
      taskType: "outsource_exception",
      renderer: OutsourceExceptionTaskCard,
      label: "委外异常",
    },
    { replace: true },
  );
  taskCardRegistry.register(
    {
      domain: "outsource",
      taskType: "outsource_followup",
      renderer: OutsourceExceptionTaskCard,
      label: "委外跟进",
    },
    { replace: true },
  );
  registered = true;
}
