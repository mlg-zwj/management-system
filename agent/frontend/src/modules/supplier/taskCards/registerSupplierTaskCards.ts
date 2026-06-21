"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { SupplierOrderTaskCard } from "@/modules/supplier/taskCards/SupplierOrderTaskCard";

let registered = false;

export function registerSupplierTaskCards() {
  if (registered) {
    return;
  }
  taskCardRegistry.register(
    {
      domain: "procurement",
      taskType: "supplier_order_response",
      renderer: SupplierOrderTaskCard,
      label: "供应商订单",
    },
    { replace: true },
  );
  registered = true;
}
