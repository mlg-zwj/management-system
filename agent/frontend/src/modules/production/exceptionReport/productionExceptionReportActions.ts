"use client";

import type { InteractionOption, InteractionRequest, MessageWidget } from "@/components/AiRichMessage";
import {
  listEmbeddedSchedulingOrders,
  listManagementEquipment,
  listManagementMolds,
  listManagementParts,
  listManagementWorkOrders,
  submitManagementProductionException,
} from "@/lib/api";
import {
  buildProductionExceptionPayload,
  buildProductionExceptionReportInteraction,
  buildProductionExceptionReportQuery,
  exceptionOptionLabel,
  productionExceptionTypeOptions,
  type ProductionExceptionReportOptionsData,
} from "./productionExceptionReportModel";

export { exceptionLevelOptions, productionExceptionTypeOptions } from "./productionExceptionReportModel";

type AppendAssistantMessage = (
  content: string,
  meta: string,
  widgets?: MessageWidget[],
  interaction?: InteractionRequest,
) => string;

export async function openProductionExceptionReportCardAction({
  content,
  schedulingContext,
  appendUserMessage,
  appendAssistantMessage,
}: {
  content: string;
  schedulingContext: Record<string, unknown>;
  appendUserMessage: (content: string) => string;
  appendAssistantMessage: AppendAssistantMessage;
}) {
  appendUserMessage(content);
  const query = buildProductionExceptionReportQuery(content, schedulingContext);
  const optionsData = await loadExceptionReportOptions(query);
  appendAssistantMessage(
    "可以，我已按你的描述预填异常上报表单。你可以直接修改字段，确认后提交即可。",
    "异常上报",
    undefined,
    buildProductionExceptionReportInteraction({ query, optionsData }),
  );
}

export async function submitProductionExceptionReport({
  values,
  levelOptions,
  appendAssistantMessage,
}: {
  values: Record<string, unknown>;
  levelOptions: InteractionOption[];
  appendAssistantMessage: AppendAssistantMessage;
}) {
  const { payload, type, description, workId, moldNo, partNo } = buildProductionExceptionPayload(values);
  if (!type || !description) {
    appendAssistantMessage("异常类型和异常描述不能为空，请补充后再提交。", "异常上报");
    return false;
  }
  try {
    const result = await submitManagementProductionException(payload);
    const data = getRecord(result.data) ?? result;
    const exceptionId = getString(data.id ?? data.exceptionId ?? data.exception_id ?? data.displayNo ?? data.display_no);
    const widget: MessageWidget = {
      id: `management-exception-report-result-${Date.now()}`,
      type: "management.exception_report.result",
      title: "异常上报结果",
      subtitle: "已提交到 management-system 异常上报",
      badges: ["已提交", "异常上报"],
      stats: [
        { label: "异常类型", value: exceptionOptionLabel(productionExceptionTypeOptions(), payload.type) },
        { label: "严重程度", value: exceptionOptionLabel(levelOptions, payload.level) },
        { label: "工单号", value: workId || "-" },
        { label: "模具/零件", value: [moldNo, partNo].filter(Boolean).join(" / ") || "-" },
        ...(exceptionId ? [{ label: "异常编号", value: exceptionId }] : []),
      ],
    };
    appendAssistantMessage("异常已上报成功。", "异常上报", [widget]);
    return true;
  } catch (error) {
    appendAssistantMessage(error instanceof Error ? error.message : "异常上报失败。", "异常上报");
    return false;
  }
}

async function loadExceptionReportOptions(
  query: Record<string, unknown>,
): Promise<ProductionExceptionReportOptionsData> {
  const moldNo = getString(query.moldNo);
  const [workOrderResult, schedulingOrderResult, moldResult, equipmentResult] = await Promise.allSettled([
    listManagementWorkOrders({ pageSize: 80, moldNo: moldNo ?? undefined }),
    listEmbeddedSchedulingOrders(),
    listManagementMolds({ pageSize: 80, moldNo: moldNo ?? undefined }),
    listManagementEquipment({ pageSize: 80 }),
  ]);
  const workOrders = workOrderResult.status === "fulfilled" ? workOrderResult.value : [];
  const schedulingOrders = schedulingOrderResult.status === "fulfilled" ? schedulingOrderResult.value : [];
  const molds = moldResult.status === "fulfilled" ? moldResult.value : [];
  const equipments = equipmentResult.status === "fulfilled" ? equipmentResult.value : [];
  const normalizedMoldNo = moldNo?.trim().toUpperCase();
  const targetMold = normalizedMoldNo
    ? molds.find((row) => row.moldNo.trim().toUpperCase() === normalizedMoldNo)
    : undefined;
  const parts = await listManagementParts({
    pageSize: 80,
    moldId: targetMold?.id ?? null,
    moldNo: moldNo ?? undefined,
  }).catch(() => []);
  return {
    workOrders,
    schedulingOrders,
    molds,
    parts,
    equipments,
  };
}

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}
