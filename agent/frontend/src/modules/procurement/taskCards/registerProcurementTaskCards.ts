"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { ProcurementIntakeTaskCard } from "@/modules/procurement/taskCards/ProcurementIntakeTaskCard";

let registered = false;

export function registerProcurementTaskCards() {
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
  registered = true;
}
