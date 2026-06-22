"use client";

import type { InteractionOption, InteractionRequest, MessageWidget } from "@/components/AiRichMessage";
import {
  listEntrustOrders,
  listEntrustProjectParts,
  listEntrustProjects,
  submitManagementProductionException,
  type EntrustScopeItem,
} from "@/lib/api";
import {
  buildOutsourceExceptionPayload,
  buildOutsourceExceptionReportInteraction,
  buildOutsourceExceptionReportOptionsData,
  buildOutsourceExceptionReportQuery,
  exceptionOptionLabel,
  outsourceExceptionTypeOptions,
  type OutsourceExceptionReportOptionsData,
} from "./outsourceExceptionReportModel";

export { outsourceExceptionTypeOptions } from "./outsourceExceptionReportModel";

type AppendAssistantMessage = (
  content: string,
  meta: string,
  widgets?: MessageWidget[],
  interaction?: InteractionRequest,
) => string;

export async function openOutsourceExceptionReportCardAction({
  content,
  outsourceContext,
  levelOptions,
  appendUserMessage,
  appendAssistantMessage,
}: {
  content: string;
  outsourceContext: Record<string, unknown>;
  levelOptions: InteractionOption[];
  appendUserMessage: (content: string) => string;
  appendAssistantMessage: AppendAssistantMessage;
}) {
  appendUserMessage(content);
  try {
    const query = buildOutsourceExceptionReportQuery(content, outsourceContext);
    const optionsData = await loadOutsourceExceptionReportOptions(query);
    appendAssistantMessage(
      "可以，我已按你的描述预填委外异常上报表单。你可以直接修改字段，确认后提交即可。",
      "委外异常上报",
      undefined,
      buildOutsourceExceptionReportInteraction({ query, optionsData, levelOptions }),
    );
  } catch (error: unknown) {
    appendAssistantMessage(
      error instanceof Error
        ? `委外异常上报表单加载失败：${error.message}。请带上项目号（如 E26-0014）或模具号后重试，或到 ERP「委外管理 → 异常管理」手工上报。`
        : "委外异常上报表单加载失败。请带上项目号（如 E26-0014）或模具号后重试。",
      "委外异常上报",
    );
  }
}

export async function submitOutsourceExceptionReport({
  values,
  levelOptions,
  appendAssistantMessage,
}: {
  values: Record<string, unknown>;
  levelOptions: InteractionOption[];
  appendAssistantMessage: AppendAssistantMessage;
}) {
  const { payload, type, description, projectNo, relatedDocNo, moldNo, partNo } =
    buildOutsourceExceptionPayload(values);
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
      title: "委外异常上报结果",
      subtitle: "已提交到 management-system 委外异常管理",
      badges: ["已提交", "委外异常"],
      stats: [
        { label: "异常类型", value: exceptionOptionLabel(outsourceExceptionTypeOptions(), payload.type) },
        { label: "严重程度", value: exceptionOptionLabel(levelOptions, payload.level) },
        { label: "项目号", value: projectNo || "-" },
        { label: "委外单号", value: relatedDocNo || "-" },
        { label: "模具/零件", value: [moldNo, partNo].filter(Boolean).join(" / ") || "-" },
        ...(exceptionId ? [{ label: "异常编号", value: exceptionId }] : []),
      ],
    };
    appendAssistantMessage("委外异常已上报成功。", "委外异常上报", [widget]);
    return true;
  } catch (error) {
    appendAssistantMessage(error instanceof Error ? error.message : "异常上报失败。", "异常上报");
    return false;
  }
}

async function loadOutsourceExceptionReportOptions(
  query: Record<string, unknown>,
): Promise<OutsourceExceptionReportOptionsData> {
  const projectNo = getString(query.projectNo);
  const orderNo = getString(query.relatedDocNo);
  const [projectResult, orderResult] = await Promise.allSettled([
    listEntrustProjects({ pageSize: 80, projectNo: projectNo ?? undefined }),
    listEntrustOrders({
      pageSize: 80,
      projectNo: projectNo ?? undefined,
      orderNo: orderNo ?? undefined,
    }),
  ]);
  const projects = projectResult.status === "fulfilled" ? projectResult.value : [];
  const orders = orderResult.status === "fulfilled" ? orderResult.value : [];
  const projectPartsMap: Record<string, EntrustScopeItem[]> = {};
  const partTargets = projects.filter((project) => project.id);
  const partResults = await Promise.allSettled(
    partTargets.map(async (project) => {
      const parts = await listEntrustProjectParts(project.id!);
      return {
        projectNo: project.projectNo,
        items: parts.map((part) => ({
          moldNo: part.moldNo,
          partNo: part.partNo,
          partName: part.partName,
        })),
      };
    }),
  );
  partResults.forEach((result) => {
    if (result.status === "fulfilled" && result.value.items.length) {
      projectPartsMap[result.value.projectNo] = result.value.items;
    }
  });
  return buildOutsourceExceptionReportOptionsData({ projects, orders, projectPartsMap });
}

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}
