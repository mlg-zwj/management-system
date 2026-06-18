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

function outsourcePayload(task: AgentTask): TaskRecord {
  const payload = recordFrom(task.payload);
  return Object.keys(recordFrom(payload.outsource)).length > 0
    ? recordFrom(payload.outsource)
    : payload;
}

function exceptionRows(task: AgentTask): TaskRecord[] {
  const payload = outsourcePayload(task);
  const candidates = [
    recordsFrom(payload.exceptions),
    recordsFrom(payload.exceptionList),
    recordsFrom(payload.details),
    recordsFrom(payload.items),
  ];
  return candidates.find((items) => items.length > 0) ?? [];
}

function outsourceTitle(task: AgentTask): string {
  const payload = outsourcePayload(task);
  const bizNo = firstString(
    payload.outsourceNo,
    payload.orderNo,
    payload.processOrderNo,
    payload.requestNo,
    task.source_biz_id,
  );
  return bizNo ? `委外异常：${bizNo}` : task.title;
}

function supplierLabel(payload: TaskRecord): string {
  return displayValue(
    firstString(payload.supplierName, payload.partnerName, payload.processorName, payload.vendorName),
  );
}

function itemName(row: TaskRecord): string {
  return displayValue(
    firstString(row.partName, row.part_name, row.materialName, row.material_name, row.itemName, row["零件"]),
  );
}

function processLabel(row: TaskRecord): string {
  return displayValue(firstString(row.processName, row.process_name, row.operationName, row["工序"]));
}

function quantityLabel(row: TaskRecord): string {
  return displayValue(
    firstString(compactNumber(row.quantity), compactNumber(row.qty), compactNumber(row.affectedQty), row["数量"]),
  );
}

function reasonLabel(row: TaskRecord): string {
  return displayValue(firstString(row.reason, row.exceptionReason, row.description, row.remark));
}

export function OutsourceExceptionTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const payload = outsourcePayload(task);
  const exceptions = exceptionRows(task);
  const expectedRecovery = formatTaskDateTime(
    firstString(payload.expectedRecoveryAt, payload.recoveryAt, payload.dueAt, task.due_at),
  );
  const severity = firstString(payload.severityLabel, payload.severity, payload.level);

  return (
    <TaskCardFrame
      task={task}
      eyebrow="委外任务"
      title={outsourceTitle(task)}
      summary={task.summary ?? taskStageLabel(task)}
      badges={[
        {
          label: severity || "异常处理",
          tone: task.status === "waiting_external" ? "warning" : "accent",
        },
      ]}
      meta={[
        { label: "加工方", value: supplierLabel(payload) },
        { label: "异常", value: `${exceptions.length} 条` },
        { label: "预计恢复", value: expectedRecovery || "-" },
        { label: "当前阶段", value: taskStageLabel(task) },
      ]}
      onRefresh={onRefresh}
    >
      <TaskCardMetricStrip
        items={[
          { label: "来源", value: displayValue(firstString(task.source_biz_type, task.source_system)) },
          { label: "负责人", value: displayValue(firstString(payload.ownerName, payload.followupUserName)) },
          { label: "更新时间", value: formatTaskDateTime(task.updated_at) },
        ]}
      />
      <TaskCardSection title="委外异常明细" summary={`${exceptions.length} 条`}>
        <TaskCardDetailTable
          rows={exceptions}
          columns={[
            { key: "part", label: "零件", render: (row) => itemName(row) },
            { key: "process", label: "工序", render: (row) => processLabel(row) },
            { key: "quantity", label: "数量", render: (row) => quantityLabel(row) },
            { key: "reason", label: "原因", render: (row) => reasonLabel(row) },
          ]}
          emptyText="当前委外任务没有返回异常明细。"
        />
      </TaskCardSection>
    </TaskCardFrame>
  );
}
