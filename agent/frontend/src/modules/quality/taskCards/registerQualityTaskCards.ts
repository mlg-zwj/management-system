"use client";

import { taskCardRegistry } from "@/platform/tasks/registry";
import { QualityIssueTaskCard } from "@/modules/quality/taskCards/QualityIssueTaskCard";

let registered = false;

export function registerQualityTaskCards() {
  if (registered) {
    return;
  }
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
  registered = true;
}
