"use client";

import type { AgentTask } from "@/lib/api";
import { TaskCardDetailTable, TaskCardFrame, TaskCardMetricStrip, TaskCardSection } from "@/platform/tasks/cards/TaskCardTemplate";
import {
  boolFrom,
  compactNumber,
  displayValue,
  firstString,
  formatTaskDateTime,
  recordFrom,
  recordsFrom,
  taskLifecycle,
  taskStageLabel,
} from "@/platform/tasks/cards/taskCardData";
import type { TaskRecord } from "@/platform/tasks/cards/taskCardData";

function assignmentPayload(task: AgentTask): TaskRecord {
  return recordFrom(task.payload.payload);
}

function parentOrder(task: AgentTask): TaskRecord {
  return recordFrom(task.payload.order);
}

function supplierRecord(payload: TaskRecord): TaskRecord {
  return recordFrom(payload.supplier);
}

function supplierLabel(task: AgentTask): string {
  const payload = assignmentPayload(task);
  const supplier = supplierRecord(payload);
  return displayValue(
    firstString(
      payload.supplierName,
      payload.supplier_name,
      supplier.supplierName,
      supplier.supplier_name,
      task.assignee_partner_id,
    ),
  );
}

function orderNo(task: AgentTask): string {
  const payload = assignmentPayload(task);
  const order = parentOrder(task);
  return firstString(payload.orderNo, payload.requestNo, order.orderNo, order.requestNo, task.source_biz_id);
}

function detailRows(task: AgentTask): TaskRecord[] {
  const payload = assignmentPayload(task);
  const order = parentOrder(task);
  return recordsFrom(payload.details).length > 0
    ? recordsFrom(payload.details)
    : recordsFrom(order.details);
}

function shipmentRows(task: AgentTask): TaskRecord[] {
  const payload = assignmentPayload(task);
  return recordsFrom(payload.shipments);
}

function detailName(row: TaskRecord): string {
  return displayValue(
    firstString(
      row["物料名称"],
      row["零件"],
      row.itemName,
      row.materialName,
      row.material_name,
      row.partName,
      row.part_name,
    ),
  );
}

function detailSpec(row: TaskRecord): string {
  return displayValue(firstString(row["规格"], row.specification, row.materialMark, row.material_mark, row.spec));
}

function detailQuantity(row: TaskRecord): string {
  return displayValue(firstString(row["数量"], row.quantityLabel, compactNumber(row.quantity), compactNumber(row.qty)));
}

function latestException(task: AgentTask): TaskRecord {
  const lifecycle = taskLifecycle(task);
  const payload = assignmentPayload(task);
  const fromLifecycle = recordFrom(lifecycle.latestException);
  return firstString(fromLifecycle.reason, fromLifecycle.description)
    ? fromLifecycle
    : recordFrom(payload.latestException);
}

export function SupplierOrderTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const payload = assignmentPayload(task);
  const lifecycle = taskLifecycle(task);
  const details = detailRows(task);
  const shipments = shipmentRows(task);
  const exception = latestException(task);
  const requiresPrice = boolFrom(lifecycle.requiresPrice) || boolFrom(payload.requiresPrice);
  const currentOrderNo = orderNo(task);
  const deadline = formatTaskDateTime(task.due_at || payload.deadlineAt || payload.quoteExpiresAt);
  const deliveryDate = formatTaskDateTime(firstString(payload.deliveryDate, payload.requiredDeliveryDate));

  return (
    <TaskCardFrame
      task={task}
      eyebrow={requiresPrice ? "供应商报价" : "供应商订单"}
      title={currentOrderNo ? `${requiresPrice ? "报价" : "接单"}：${currentOrderNo}` : task.title}
      summary={task.summary ?? taskStageLabel(task)}
      badges={[
        { label: taskStageLabel(task), tone: task.status === "waiting_external" ? "warning" : "accent" },
        { label: requiresPrice ? "需报价" : "ERP已带价", tone: requiresPrice ? "warning" : "success" },
      ]}
      meta={[
        { label: "供应商", value: supplierLabel(task) },
        { label: "优先级", value: displayValue(firstString(payload.supplierPriorityIndex, payload.priorityIndex, task.priority)) },
        { label: requiresPrice ? "报价截止" : "接单截止", value: deadline || "-" },
        { label: "交期", value: deliveryDate || "ERP未返回" },
      ]}
      onRefresh={onRefresh}
    >
      <TaskCardMetricStrip
        items={[
          { label: "明细", value: `${details.length} 条` },
          { label: "发货记录", value: `${shipments.length} 条` },
          { label: "当前阶段", value: taskStageLabel(task) },
        ]}
      />
      <TaskCardSection title="料单明细" summary={`${details.length} 条`}>
        <TaskCardDetailTable
          rows={details}
          columns={[
            { key: "name", label: "名称", render: (row) => detailName(row) },
            { key: "spec", label: "规格", render: (row) => detailSpec(row) },
            { key: "quantity", label: "数量", render: (row) => detailQuantity(row) },
          ]}
        />
      </TaskCardSection>
      {shipments.length > 0 ? (
        <TaskCardSection title="已发货记录" summary="ERP 发货回执">
          <TaskCardDetailTable
            rows={shipments}
            columns={[
              { key: "no", label: "发货单", render: (row) => displayValue(firstString(row.deliveryNo, row.shipmentNo, row.id)) },
              { key: "qty", label: "数量", render: (row) => displayValue(firstString(compactNumber(row.quantity), compactNumber(row.deliveryQuantity))) },
              { key: "arrival", label: "预计到货", render: (row) => formatTaskDateTime(row.expectedArrivalTime) || "-" },
            ]}
            maxRows={3}
          />
        </TaskCardSection>
      ) : null}
      {firstString(exception.reason, exception.description) ? (
        <TaskCardSection title="异常" summary={displayValue(firstString(exception.exceptionType, exception.type), "供应商异常")}>
          <div className="task-card-template-note" data-tone="warning">
            <strong>{displayValue(firstString(exception.reason, exception.description), "未填写原因")}</strong>
            <span>{displayValue(firstString(exception.requestedDeliveryDate, exception.extraDays), "等待处理")}</span>
          </div>
        </TaskCardSection>
      ) : null}
    </TaskCardFrame>
  );
}
