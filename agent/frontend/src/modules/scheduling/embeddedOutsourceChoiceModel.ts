import type { InteractionRequest, MessageWidget } from "@/components/AiRichMessage";
import { formatPreplanFullMinute } from "@/modules/scheduling/embeddedPreplanPresentation";
import type { SchedulingWriteConfirmationActionType } from "@/modules/scheduling/writeConfirmationInteraction";

type EmbeddedOutsourceChoicePrompt =
  | {
      kind: "empty";
      title: string;
      message: string;
    }
  | {
      kind: "choice";
      title: string;
      message: string;
      interaction: InteractionRequest;
    };

type EmbeddedOutsourceChoiceConfirmation = {
  actionType: SchedulingWriteConfirmationActionType;
  values: Record<string, unknown>;
};

export type EmbeddedOutsourceChoiceResult = {
  title: string;
  message: string;
  widgets: MessageWidget[];
  confirmation: EmbeddedOutsourceChoiceConfirmation | null;
};

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

export function embeddedOutsourceChoicePrompt(values: Record<string, unknown>): EmbeddedOutsourceChoicePrompt {
  const outsourceRows = getRecordArray(values.outsourceRows);
  if (!outsourceRows.length) {
    return {
      kind: "empty",
      title: "委外选择预览",
      message: "当前预排方案没有可选择的委外建议或委外工序。",
    };
  }
  const supplierCandidates = getRecordArray(values.supplierCandidates);
  const title = getString(values.title) ?? "预排产方案";
  const supplierError = getString(values.supplierError);
  const outsourceOptions = outsourceRows.slice(0, 50).map((row, index) => {
    const target = String(row.target ?? `委外工序 ${index + 1}`);
    const windowText = String(row.window ?? "-");
    const reason = String(row.reason ?? "-");
    const value = String(row.key ?? target);
    return {
      label: target,
      value,
      description: `${windowText}；${reason}`,
    };
  });
  const selectedOutsourceKeys = outsourceOptions.map((option) => String(option.value)).filter(Boolean);
  const supplierOptions = [
    { label: supplierError ? `暂不指定供应商（${supplierError}）` : "暂不指定供应商", value: "" },
    ...supplierCandidates.slice(0, 100).map((supplier) => {
      const name = String(supplier.name ?? "-");
      const code = String(supplier.code ?? "").trim();
      const type = String(supplier.type ?? "supplier") === "outsource" ? "委外加工商" : "供应商";
      return {
        label: code ? `${name}（${code}）` : name,
        value: String(supplier.id ?? name),
        description: type,
      };
    }),
  ];

  return {
    kind: "choice",
    title: "委外选择预览",
    message: `已列出 ${outsourceRows.length} 条委外建议/委外工序，可先选择处理意见。当前仅记录预览，不写入排产系统。`,
    interaction: {
      id: `embedded-outsource-choice-${Date.now()}`,
      type: "form",
      actionType: "embedded.outsource.choose",
      title: "选择委外处理",
      message: "先记录人工选择；如选择接受建议，会继续打开委外确认卡。确认前不会写入排产系统。",
      riskLevel: "medium",
      submitLabel: "记录选择（不落库）",
      values: {
        title,
        sessionId: values.sessionId,
        outsourceRows,
        supplierCandidates,
        decision: "accept",
        outsourceKey: String(outsourceOptions[0]?.value ?? ""),
        selectedOutsourceKeys,
        supplierId: "",
        reason: "",
      },
      schema: [
        {
          name: "decision",
          label: "处理方式",
          type: "select",
          options: [
            { label: "接受委外建议", value: "accept" },
            { label: "暂不委外", value: "ignore" },
            { label: "待人工复核", value: "review" },
          ],
        },
        {
          name: "selectedOutsourceKeys",
          label: "委外工序",
          type: "checkbox-group",
          options: outsourceOptions,
        },
        {
          name: "supplierId",
          label: "候选供应商",
          type: "select",
          options: supplierOptions,
        },
        {
          name: "reason",
          label: "处理原因",
          type: "textarea",
        },
      ],
    },
  };
}

export function embeddedOutsourceChoiceResult(values: Record<string, unknown>): EmbeddedOutsourceChoiceResult {
  const outsourceRows = getRecordArray(values.outsourceRows);
  const supplierCandidates = getRecordArray(values.supplierCandidates);
  const decision = String(values.decision ?? "accept");
  const selectedKey = String(values.outsourceKey ?? "");
  const selectedOutsourceKeys = Array.isArray(values.selectedOutsourceKeys)
    ? (values.selectedOutsourceKeys as unknown[])
    : null;
  const selectedKeys = selectedOutsourceKeys
    ? selectedOutsourceKeys.map((item: unknown) => String(item)).filter(Boolean)
    : selectedKey
      ? [selectedKey]
      : [];
  const supplierId = String(values.supplierId ?? "");
  const selectedRows = outsourceRows.filter((row) => selectedKeys.includes(String(row.key ?? row.target ?? "")));
  const effectiveSelectedRows = selectedRows.length ? selectedRows : selectedOutsourceKeys ? [] : outsourceRows.slice(0, 1);
  const selectedRow = effectiveSelectedRows[0] ?? {};
  const selectedSupplier = supplierCandidates.find((supplier) => String(supplier.id ?? "") === supplierId);
  const decisionText =
    decision === "ignore" ? "暂不委外" : decision === "review" ? "待人工复核" : "接受委外建议";
  const supplierName = selectedSupplier
    ? `${String(selectedSupplier.name ?? "-")}${
        selectedSupplier.code ? `（${String(selectedSupplier.code)}）` : ""
      }`
    : "暂不指定";
  const reason = String(values.reason ?? "").trim() || "-";
  const widget: MessageWidget = {
    id: `embedded-outsource-choice-result-${Date.now()}`,
    type: "scheduling.outsource.selection.preview",
    title: "委外人工选择预览",
    subtitle: "阶段4先记录选择，确认前不执行 machine-schedule/outsource 写入",
    badges: ["委外建议", "未落库"],
    stats: [
      { label: "处理方式", value: decisionText },
      { label: "已选委外", value: effectiveSelectedRows.length },
      { label: "候选供应商", value: supplierName },
      { label: "写入状态", value: "未写入排产系统" },
    ],
    sections: [
      {
        title: "选择明细",
        columns: [
          { key: "target", label: "目标" },
          { key: "resource", label: "设备/资源" },
          { key: "windowStart", label: "开始时间" },
          { key: "windowEnd", label: "结束时间" },
          { key: "reason", label: "建议原因" },
          { key: "choiceReason", label: "人工原因" },
        ],
        rows: effectiveSelectedRows.map((row) => ({
          target: row.target ?? "-",
          resource: row.resource ?? "-",
          windowStart: formatPreplanFullMinute(getString(row.windowStart) ?? getString(row.start)),
          windowEnd: formatPreplanFullMinute(getString(row.windowEnd) ?? getString(row.end)),
          window: row.window ?? "-",
          reason: row.reason ?? "-",
          choiceReason: reason,
        })),
        total: effectiveSelectedRows.length,
        unit: "条",
      },
    ],
  };
  return {
    title: "委外选择预览",
    message: [
      "已记录本次委外人工选择预览。",
      `处理方式：${decisionText}`,
      `委外目标：已选 ${effectiveSelectedRows.length} 条`,
      `候选供应商：${supplierName}`,
      `原因：${reason}`,
      decision === "accept"
        ? "注意：下一步会打开委外确认卡，确认前不会写入排产系统。"
        : "注意：本次未写入排产系统。",
    ].join("\n"),
    widgets: [widget],
    confirmation:
      decision === "accept" && effectiveSelectedRows.length > 0
        ? {
            actionType: "scheduling.outsource.confirm",
            values: {
              ...values,
              action: "outsource_operation",
              target: selectedRow.target ?? null,
              resource: selectedRow.resource ?? null,
              window: selectedRow.window ?? null,
              selectedOutsource: selectedRow,
              selectedOutsourceRows: effectiveSelectedRows,
              selectedSupplier: selectedSupplier ?? null,
              supplierId: supplierId || null,
              supplierName: selectedSupplier?.name ?? null,
              reason,
            },
          }
        : null,
  };
}
