"use client";

import { CheckCircle2, XCircle } from "lucide-react";
import { useState } from "react";

import type { AgentTask } from "@/lib/api";
import { transitionWorkflowStepFromCard } from "@/platform/tasks";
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

function approvalPayload(task: AgentTask): TaskRecord {
  const payload = recordFrom(task.payload);
  return Object.keys(recordFrom(payload.approval)).length > 0
    ? recordFrom(payload.approval)
    : payload;
}

function subjectRecord(task: AgentTask): TaskRecord {
  const payload = approvalPayload(task);
  return recordFrom(payload.subject);
}

function workflowRecord(task: AgentTask): TaskRecord {
  return recordFrom(task.payload.workflow);
}

function stepRecord(task: AgentTask): TaskRecord {
  return recordFrom(task.payload.step);
}

function detailRows(task: AgentTask): TaskRecord[] {
  const payload = approvalPayload(task);
  const subject = subjectRecord(task);
  const candidates = [
    recordsFrom(payload.details),
    recordsFrom(payload.detailList),
    recordsFrom(payload.items),
    recordsFrom(subject.details),
    recordsFrom(subject.items),
  ];
  return candidates.find((items) => items.length > 0) ?? [];
}

function approvalTitle(task: AgentTask): string {
  const payload = approvalPayload(task);
  const subject = subjectRecord(task);
  const bizNo = firstString(
    payload.approvalNo,
    payload.requestNo,
    payload.orderNo,
    subject.requestNo,
    subject.orderNo,
    task.source_biz_id,
  );
  const typeLabel = firstString(
    payload.approvalTypeLabel,
    payload.stepTypeLabel,
    payload.workflowName,
    payload.title,
  );
  if (bizNo && typeLabel) {
    return `${typeLabel}：${bizNo}`;
  }
  if (bizNo) {
    return `审批任务：${bizNo}`;
  }
  return task.title;
}

function applicantLabel(payload: TaskRecord): string {
  return displayValue(
    firstString(
      payload.applicantName,
      payload.submitterName,
      payload.createdByName,
      payload.ownerName,
      payload.owner_user_id,
    ),
  );
}

function amountLabel(payload: TaskRecord, subject: TaskRecord): string {
  return displayValue(
    firstString(
      compactNumber(payload.amount),
      compactNumber(payload.totalAmount),
      compactNumber(subject.amount),
      compactNumber(subject.totalAmount),
    ),
  );
}

function detailName(row: TaskRecord): string {
  return displayValue(
    firstString(
      row.name,
      row.itemName,
      row.materialName,
      row.material_name,
      row.partName,
      row.part_name,
      row["名称"],
      row["物料名称"],
    ),
  );
}

function detailQuantity(row: TaskRecord): string {
  return displayValue(
    firstString(compactNumber(row.quantity), compactNumber(row.qty), row.quantityLabel, row["数量"]),
  );
}

function detailReason(row: TaskRecord): string {
  return displayValue(
    firstString(row.reason, row.remark, row.description, row.exceptionReason, row["原因"]),
  );
}

function workflowId(task: AgentTask): string {
  const workflow = workflowRecord(task);
  const payload = approvalPayload(task);
  return firstString(workflow.id, payload.workflowId, payload.workflow_id);
}

function stepId(task: AgentTask): string {
  const payload = approvalPayload(task);
  const step = stepRecord(task);
  return firstString(payload.stepId, payload.step_id, step.id, task.source_biz_id);
}

function canSubmit(task: AgentTask): boolean {
  return ["pending", "in_progress", "waiting_external"].includes(task.status);
}

export function ApprovalStepTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const [submitting, setSubmitting] = useState<"approved" | "rejected" | null>(null);
  const [message, setMessage] = useState<string>("");
  const payload = approvalPayload(task);
  const subject = subjectRecord(task);
  const details = detailRows(task);
  const currentWorkflowId = workflowId(task);
  const currentStepId = stepId(task);
  const actionable = canSubmit(task) && Boolean(currentWorkflowId && currentStepId);
  const deadline = formatTaskDateTime(firstString(payload.deadlineAt, payload.dueAt, task.due_at));
  const stepLabel = firstString(
    payload.stepLabel,
    payload.currentStepLabel,
    payload.approvalNodeName,
    payload.workflowStepName,
  );
  const applicant = applicantLabel(payload);
  const amount = amountLabel(payload, subject);

  async function submit(status: "approved" | "rejected") {
    if (!currentWorkflowId || !currentStepId) {
      setMessage("当前审批任务缺少流程步骤标识。");
      return;
    }
    setSubmitting(status);
    setMessage("");
    try {
      await transitionWorkflowStepFromCard(
        currentWorkflowId,
        currentStepId,
        {
          status,
          output_payload: {
            action: status,
            taskId: task.id,
            submittedFrom: "OrderCenter",
          },
        },
        { onRefresh },
      );
      setMessage(status === "approved" ? "已通过，正在刷新任务。" : "已驳回，正在刷新任务。");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "审批提交失败。");
    } finally {
      setSubmitting(null);
    }
  }

  return (
    <TaskCardFrame
      task={task}
      eyebrow="审批任务"
      title={approvalTitle(task)}
      summary={task.summary ?? taskStageLabel(task)}
      badges={[
        {
          label: stepLabel || "待审批",
          tone: task.status === "rejected" ? "danger" : "accent",
        },
      ]}
      meta={[
        { label: "发起人", value: applicant },
        { label: "当前节点", value: stepLabel || "-" },
        { label: "金额", value: amount },
        { label: "截止", value: deadline || "-" },
      ]}
      onRefresh={onRefresh}
    >
      <TaskCardMetricStrip
        items={[
          { label: "流程", value: displayValue(firstString(payload.workflowKey, payload.workflowName)) },
          { label: "业务类型", value: displayValue(firstString(task.source_biz_type, payload.bizType)) },
          { label: "当前阶段", value: taskStageLabel(task) },
        ]}
      />
      <TaskCardSection title="审批内容" summary={`${details.length} 条明细`}>
        <TaskCardDetailTable
          rows={details}
          columns={[
            { key: "name", label: "名称", render: (row) => detailName(row) },
            { key: "qty", label: "数量", render: (row) => detailQuantity(row) },
            { key: "reason", label: "原因/说明", render: (row) => detailReason(row) },
          ]}
          emptyText="当前审批任务没有返回明细。"
        />
      </TaskCardSection>
      {firstString(payload.comment, payload.reason, payload.description) ? (
        <TaskCardSection title="说明" summary="发起信息">
          <div className="task-card-template-note" data-tone="neutral">
            <strong>
              {displayValue(firstString(payload.comment, payload.reason, payload.description))}
            </strong>
            <span>{displayValue(firstString(payload.submitTime, payload.createdAt), "等待审批")}</span>
          </div>
        </TaskCardSection>
      ) : null}
      <div className="task-card-template-footer">
        <button
          type="button"
          className="workflow-primary-button"
          disabled={!actionable || submitting !== null}
          onClick={() => {
            void submit("approved");
          }}
        >
          <CheckCircle2 size={16} />
          <span>{submitting === "approved" ? "提交中" : "通过"}</span>
        </button>
        <button
          type="button"
          className="workflow-secondary-button danger"
          disabled={!actionable || submitting !== null}
          onClick={() => {
            void submit("rejected");
          }}
        >
          <XCircle size={16} />
          <span>{submitting === "rejected" ? "提交中" : "驳回"}</span>
        </button>
        {message ? <span className="task-card-template-footer-message">{message}</span> : null}
      </div>
    </TaskCardFrame>
  );
}
