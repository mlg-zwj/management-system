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

function warehousePayload(task: AgentTask): TaskRecord {
  const payload = recordFrom(task.payload);
  return Object.keys(recordFrom(payload.warehouse)).length > 0
    ? recordFrom(payload.warehouse)
    : payload;
}

function detailRows(task: AgentTask): TaskRecord[] {
  const payload = warehousePayload(task);
  const order = recordFrom(payload.order);
  const stock = recordFrom(payload.stock);
  const candidates = [
    recordsFrom(payload.details),
    recordsFrom(payload.detailList),
    recordsFrom(payload.materials),
    recordsFrom(payload.items),
    recordsFrom(order.details),
    recordsFrom(stock.details),
    recordsFrom(stock.batches),
  ];
  return candidates.find((items) => items.length > 0) ?? [];
}

function taskTitle(task: AgentTask): string {
  const payload = warehousePayload(task);
  const bizNo = firstString(
    payload.orderNo,
    payload.requestNo,
    payload.inboundNo,
    payload.stockNo,
    payload.materialNo,
    task.source_biz_id,
  );
  if (!bizNo) {
    return task.title;
  }
  if (task.task_type.includes("inbound") || task.task_type.includes("arrival")) {
    return `入库确认：${bizNo}`;
  }
  if (task.task_type.includes("stock") || task.task_type.includes("inventory")) {
    return `库存核对：${bizNo}`;
  }
  return `仓库任务：${bizNo}`;
}

function locationLabel(payload: TaskRecord): string {
  return displayValue(
    firstString(
      payload.warehouseName,
      payload.warehouse_name,
      payload.storeName,
      payload.siteName,
      payload.receiveSiteName,
    ),
  );
}

function detailName(row: TaskRecord): string {
  return displayValue(
    firstString(
      row.materialName,
      row.material_name,
      row.itemName,
      row.partName,
      row.part_name,
      row["物料名称"],
      row["零件"],
    ),
  );
}

function detailSpec(row: TaskRecord): string {
  return displayValue(
    firstString(row.specification, row.spec, row.materialMark, row.material_mark, row["规格"]),
  );
}

function detailQuantity(row: TaskRecord): string {
  return displayValue(
    firstString(
      compactNumber(row.quantity),
      compactNumber(row.qty),
      compactNumber(row.availableQty),
      compactNumber(row.inboundQty),
      row.quantityLabel,
      row["数量"],
    ),
  );
}

function batchLabel(row: TaskRecord): string {
  return displayValue(
    firstString(row.batchNo, row.batch_no, row.lotNo, row.locationCode, row.location),
  );
}

export function WarehouseTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const payload = warehousePayload(task);
  const details = detailRows(task);
  const eta = formatTaskDateTime(
    firstString(payload.expectedArrivalTime, payload.arrivalAt, payload.dueAt, task.due_at),
  );
  const location = locationLabel(payload);
  const shortageCount = firstString(payload.shortageCount, payload.shortage_count);

  return (
    <TaskCardFrame
      task={task}
      eyebrow="仓库任务"
      title={taskTitle(task)}
      summary={task.summary ?? taskStageLabel(task)}
      badges={[
        {
          label: task.task_type.includes("inbound") ? "入库确认" : "库存核对",
          tone: task.status === "waiting_external" ? "warning" : "accent",
        },
      ]}
      meta={[
        { label: "仓库/库位", value: location },
        { label: "明细", value: `${details.length} 条` },
        { label: "缺料", value: shortageCount || "0" },
        { label: "预计到货", value: eta || "-" },
      ]}
      onRefresh={onRefresh}
    >
      <TaskCardMetricStrip
        items={[
          { label: "业务来源", value: displayValue(firstString(task.source_biz_type, task.source_system)) },
          { label: "当前阶段", value: taskStageLabel(task) },
          { label: "更新时间", value: formatTaskDateTime(task.updated_at) },
        ]}
      />
      <TaskCardSection title="库存/入库明细" summary={`${details.length} 条`}>
        <TaskCardDetailTable
          rows={details}
          columns={[
            { key: "name", label: "名称", render: (row) => detailName(row) },
            { key: "spec", label: "规格", render: (row) => detailSpec(row) },
            { key: "quantity", label: "数量", render: (row) => detailQuantity(row) },
            { key: "batch", label: "批次/库位", render: (row) => batchLabel(row) },
          ]}
        />
      </TaskCardSection>
      {firstString(payload.note, payload.remark, payload.exceptionReason) ? (
        <TaskCardSection title="备注" summary="仓库反馈">
          <div className="task-card-template-note" data-tone="warning">
            <strong>
              {displayValue(firstString(payload.note, payload.remark, payload.exceptionReason))}
            </strong>
            <span>{displayValue(firstString(payload.operatorName, payload.updatedBy), "等待确认")}</span>
          </div>
        </TaskCardSection>
      ) : null}
    </TaskCardFrame>
  );
}
