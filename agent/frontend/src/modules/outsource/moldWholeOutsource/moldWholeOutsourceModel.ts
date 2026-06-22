import type { InteractionRequest, MessageWidget } from "@/components/AiRichMessage";
import type { ManagementMoldRow } from "@/lib/api";

export function moldWholeOutsourceConfirmationInteraction(moldNo: string): InteractionRequest {
  return {
    id: `management-mold-outsource-${moldNo}-${Date.now()}`,
    type: "approval",
    actionType: "management.mold_outsource.confirm",
    title: "确认模具整套委外",
    message: [
      `确定要将模具号为 ${moldNo} 的整套模具发起委外吗？`,
      "确认后将按模具管理里的“模具委外”入口创建委外项目。",
      "未确认前不会创建委外项目。",
    ].join("\n"),
    riskLevel: "high",
    submitLabel: "确认发起委外",
    values: {
      moldNo,
      idempotencyKey: `management:mold-outsource:${moldNo}`,
    },
    options: [{ label: "确认发起委外", value: "confirm", description: "确认无误后提交" }],
  };
}

export function pickMoldOutsourceTarget(rows: ManagementMoldRow[], moldNo: string): ManagementMoldRow | null {
  const normalized = moldNo.trim().toUpperCase();
  return (
    rows.find((row) => row.moldNo.trim().toUpperCase() === normalized) ??
    rows.find((row) => row.moldNo.trim().toUpperCase().includes(normalized)) ??
    rows[0] ??
    null
  );
}

export function moldWholeOutsourceResult(target: ManagementMoldRow, result: Record<string, unknown>) {
  const data = getRecord(result.data) ?? result;
  const created = data.created !== false;
  const projectNo = getString(data.projectNo ?? data.project_no ?? data.projectCode ?? data.project_code);
  const projectId = getString(data.projectId ?? data.project_id ?? data.id);
  const widget: MessageWidget = {
    id: `management-mold-outsource-result-${Date.now()}`,
    type: "management.mold_outsource.result",
    title: "模具整套委外结果",
    subtitle: "已调用模具管理操作列的模具委外入口",
    badges: [created ? "已发起" : "已存在", "模具委外"],
    stats: [
      { label: "模具号", value: target.moldNo },
      { label: "模具名称", value: target.moldName || "-" },
      { label: "处理结果", value: created ? "已发起模具委外" : "已存在模具委外项目" },
      ...(projectNo ? [{ label: "项目号", value: projectNo }] : []),
      ...(projectId ? [{ label: "项目ID", value: projectId }] : []),
    ],
  };
  return {
    content: created
      ? `已按模具 ${target.moldNo} 发起整套模具委外。`
      : `模具 ${target.moldNo} 已存在委外项目，未重复创建。`,
    widget,
  };
}

function getString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}
