"use client";

import type { AgentTask } from "@/lib/api";
import {
  TaskCardDetailTable,
  TaskCardFrame,
  TaskCardMetricStrip,
  TaskCardSection,
} from "@/platform/tasks/cards/TaskCardTemplate";
import {
  compactNumber,
  displayValue,
  firstString,
  formatTaskDateTime,
  recordFrom,
  recordsFrom,
  taskStageLabel,
} from "@/platform/tasks/cards/taskCardData";
import type { TaskRecord } from "@/platform/tasks/cards/taskCardData";

function qualityPayload(task: AgentTask): TaskRecord {
  const payload = recordFrom(task.payload);
  return Object.keys(recordFrom(payload.quality)).length > 0 ? recordFrom(payload.quality) : payload;
}

function issueRows(task: AgentTask): TaskRecord[] {
  const payload = qualityPayload(task);
  const candidates = [
    recordsFrom(payload.issues),
    recordsFrom(payload.defects),
    recordsFrom(payload.details),
    recordsFrom(payload.items),
  ];
  return candidates.find((items) => items.length > 0) ?? [];
}

function qualityTitle(task: AgentTask): string {
  const payload = qualityPayload(task);
  const bizNo = firstString(
    payload.qualityNo,
    payload.inspectionNo,
    payload.orderNo,
    payload.requestNo,
    task.source_biz_id,
  );
  return bizNo ? `质量异常：${bizNo}` : task.title;
}

function itemName(row: TaskRecord): string {
  return displayValue(
    firstString(
      row.itemName,
      row.materialName,
      row.material_name,
      row.partName,
      row.part_name,
      row["物料名称"],
      row["零件"],
    ),
  );
}

function issueType(row: TaskRecord): string {
  return displayValue(firstString(row.issueType, row.defectType, row.type, row["异常类型"]));
}

function issueQuantity(row: TaskRecord): string {
  return displayValue(
    firstString(
      compactNumber(row.quantity),
      compactNumber(row.qty),
      compactNumber(row.defectQty),
      compactNumber(row.ngQty),
      row["数量"],
    ),
  );
}

function issueReason(row: TaskRecord): string {
  return displayValue(firstString(row.reason, row.description, row.remark, row["原因"]));
}

export function QualityIssueTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const payload = qualityPayload(task);
  const issues = issueRows(task);
  const severity = firstString(payload.severityLabel, payload.severity, payload.level);
  const owner = firstString(payload.ownerName, payload.responsibleName, payload.supplierName);
  const deadline = formatTaskDateTime(firstString(payload.deadlineAt, payload.dueAt, task.due_at));

  return (
    <TaskCardFrame
      task={task}
      eyebrow="质量任务"
      title={qualityTitle(task)}
      summary={task.summary ?? taskStageLabel(task)}
      badges={[
        {
          label: severity || "质量处理",
          tone: severity === "严重" || severity === "high" ? "danger" : "warning",
        },
      ]}
      meta={[
        { label: "责任方", value: displayValue(owner) },
        { label: "异常项", value: `${issues.length} 条` },
        { label: "截止", value: deadline || "-" },
        { label: "来源", value: displayValue(firstString(task.source_biz_type, task.source_system)) },
      ]}
      onRefresh={onRefresh}
    >
      <TaskCardMetricStrip
        items={[
          { label: "当前阶段", value: taskStageLabel(task) },
          { label: "检验类型", value: displayValue(firstString(payload.inspectionType, payload.checkType)) },
          { label: "更新时间", value: formatTaskDateTime(task.updated_at) },
        ]}
      />
      <TaskCardSection title="异常明细" summary={`${issues.length} 条`}>
        <TaskCardDetailTable
          rows={issues}
          columns={[
            { key: "name", label: "对象", render: (row) => itemName(row) },
            { key: "type", label: "类型", render: (row) => issueType(row) },
            { key: "qty", label: "数量", render: (row) => issueQuantity(row) },
            { key: "reason", label: "原因", render: (row) => issueReason(row) },
          ]}
          emptyText="当前质量任务没有返回异常明细。"
        />
      </TaskCardSection>
    </TaskCardFrame>
  );
}
