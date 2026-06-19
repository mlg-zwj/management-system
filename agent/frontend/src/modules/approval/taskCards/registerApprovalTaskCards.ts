"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { ApprovalStepTaskCard } from "@/modules/approval/taskCards/ApprovalStepTaskCard";

let registered = false;

export function registerApprovalTaskCards() {
  if (registered) {
    return;
  }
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
  registered = true;
}
