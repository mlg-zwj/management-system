"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { OutsourceExceptionTaskCard } from "@/modules/outsource/taskCards/OutsourceExceptionTaskCard";

let registered = false;

export function registerOutsourceTaskCards() {
  if (registered) {
    return;
  }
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
