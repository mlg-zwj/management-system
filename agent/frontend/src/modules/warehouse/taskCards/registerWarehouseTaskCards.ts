"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { WarehouseTaskCard } from "@/modules/warehouse/taskCards/WarehouseTaskCard";

let registered = false;

export function registerWarehouseTaskCards() {
  if (registered) {
    return;
  }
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
  registered = true;
}
