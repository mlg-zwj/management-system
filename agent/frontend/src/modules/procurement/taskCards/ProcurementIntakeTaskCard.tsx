"use client";

import type { AgentTask } from "@/lib/api";
import { procurementDocumentLabel } from "@/modules/procurement/procurementDisplayLabels";
import { TaskCardDetailTable, TaskCardFrame, TaskCardMetricStrip, TaskCardSection } from "@/platform/tasks/cards/TaskCardTemplate";
import {
  compactNumber,
  displayValue,
  firstString,
  formatTaskDateTime,
  recordFrom,
  recordsFrom,
} from "@/platform/tasks/cards/taskCardData";
import type { TaskRecord } from "@/platform/tasks/cards/taskCardData";

function detailRows(task: AgentTask): TaskRecord[] {
  const payload = recordFrom(task.payload);
  return recordsFrom(payload.details).length > 0
    ? recordsFrom(payload.details)
    : recordsFrom(payload.detailList);
}

function splitGroups(task: AgentTask): TaskRecord[] {
  const payload = recordFrom(task.payload);
  return [
    ...recordsFrom(payload.splitGroups),
    ...recordsFrom(payload.split_groups),
    ...recordsFrom(payload.groups),
  ];
}

function detailName(row: TaskRecord): string {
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

function detailSpec(row: TaskRecord): string {
  return displayValue(firstString(row.specification, row.materialMark, row.material_mark, row.spec, row["规格"]));
}

function detailQuantity(row: TaskRecord): string {
  return displayValue(firstString(compactNumber(row.quantity), compactNumber(row.qty), row.quantityLabel, row["数量"]));
}

function groupName(group: TaskRecord, index: number): string {
  return (
    firstString(
      group.buyerTaskGroupName,
      group.groupName,
      group.ruleLabel,
      group.label,
      group.name,
    ) || `拆单分组 ${index + 1}`
  );
}

function groupDetailCount(group: TaskRecord): number {
  return recordsFrom(group.details).length || recordsFrom(group.detailList).length;
}

export function ProcurementIntakeTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const payload = recordFrom(task.payload);
  const details = detailRows(task);
  const groups = splitGroups(task);
  const titleKey = procurementDocumentLabel(
    [
    payload.orderNo,
      payload.requestNo,
      payload.externalOrderNo,
      payload.purchaseOrderNo,
      payload.purchaseRequestNo,
      payload.businessNo,
    ],
    null,
  );
  const quoteTtl = firstString(payload.quoteTtlHours, payload.quote_ttl_hours, payload.quoteTtl);
  const routeLabel = firstString(payload.routeStatusLabel, payload.nextStepLabel, payload.route_status_label);

  return (
    <TaskCardFrame
      task={task}
      eyebrow="采购任务"
      title={titleKey ? `采购待拆单：${titleKey}` : task.title}
      summary={task.summary ?? "选择固定分组收货地区后，后续自动进入询价或直采派单。"}
      badges={[{ label: "拆单处理", tone: "accent" }]}
      meta={[
        { label: "明细", value: `${details.length} 条` },
        { label: "固定分组", value: `${groups.length} 个` },
        { label: "询价时效", value: quoteTtl ? `${quoteTtl} 小时` : "-" },
        { label: "后续流向", value: routeLabel || "系统判定" },
      ]}
      onRefresh={onRefresh}
    >
      <TaskCardMetricStrip
        items={[
          { label: "业务号", value: titleKey || "-" },
          { label: "更新时间", value: formatTaskDateTime(task.updated_at) },
        ]}
      />
      {groups.length > 0 ? (
        <TaskCardSection title="固定分组" summary={`${groups.length} 个分组`}>
          <div className="task-card-template-group-list">
            {groups.slice(0, 4).map((group, index) => (
              <div key={`${groupName(group, index)}:${index}`}>
                <strong>{groupName(group, index)}</strong>
                <span>{groupDetailCount(group)} 条明细</span>
                <span>{displayValue(firstString(group.receiveSiteName, group.receive_site_name, group.receiveSite), "待选收货点")}</span>
              </div>
            ))}
          </div>
        </TaskCardSection>
      ) : null}
      <TaskCardSection title="明细" summary={`${details.length} 条`}>
        <TaskCardDetailTable
          rows={details}
          columns={[
            { key: "name", label: "名称", render: (row) => detailName(row) },
            { key: "spec", label: "规格", render: (row) => detailSpec(row) },
            { key: "quantity", label: "数量", render: (row) => detailQuantity(row) },
          ]}
        />
      </TaskCardSection>
    </TaskCardFrame>
  );
}
