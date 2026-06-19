"use client";

import type { InteractionOption, InteractionRequest, MessageWidget } from "@/components/AiRichMessage";
import type { ProcurementOrderAssignment, ProcurementPurchaseOrder, SupplierOrderExceptionInput } from "@/lib/api";
import { reportSupplierOrderException, submitManagementProductionException } from "@/lib/api";
import { buildProcurementExceptionReportQuery } from "@/modules/procurement/conversationIntent";
import { getRecord, getString } from "@/modules/procurement/workbench/utils";
import {
  buildProcurementExceptionPayload,
  buildProcurementExceptionReportInteraction,
  buildSupplierOrderExceptionReportInteraction,
  procurementExceptionTypeOptions,
  type SupplierOrderTimelineReference,
} from "./procurementExceptionReportModel";

type AppendAssistantMessage = (
  content: string,
  meta: string,
  widgets?: MessageWidget[],
  interaction?: InteractionRequest,
) => string;

export async function openProcurementExceptionReportCardAction({
  content,
  procurementContext,
  ensureOrders,
  levelOptions,
  appendUserMessage,
  appendAssistantMessage,
}: {
  content: string;
  procurementContext: Record<string, unknown>;
  ensureOrders: () => Promise<ProcurementPurchaseOrder[]>;
  levelOptions: InteractionOption[];
  appendUserMessage: (content: string) => string;
  appendAssistantMessage: AppendAssistantMessage;
}) {
  appendUserMessage(content);
  try {
    const query = buildProcurementExceptionReportQuery(content, procurementContext);
    const orders = await ensureOrders();
    const interaction = buildProcurementExceptionReportInteraction({ query, orders, levelOptions });
    appendAssistantMessage(
      "可以，我已按你的描述预填采购异常上报表单。你可以直接修改字段，确认后提交即可。",
      "采购异常上报",
      undefined,
      interaction,
    );
  } catch (error: unknown) {
    appendAssistantMessage(
      error instanceof Error
        ? `采购异常上报表单加载失败：${error.message}。请补充采购单号或异常描述后重试。`
        : "采购异常上报表单加载失败。请补充采购单号或异常描述后重试。",
      "采购异常上报",
    );
  }
}

export function openSupplierOrderExceptionReportCardAction({
  order,
  supplierOrderSession,
  supplierOrderTimelineItems,
  levelOptions,
  appendAssistantMessage,
}: {
  order: ProcurementOrderAssignment;
  supplierOrderSession: ProcurementOrderAssignment | null;
  supplierOrderTimelineItems: SupplierOrderTimelineReference[];
  levelOptions: InteractionOption[];
  appendAssistantMessage: AppendAssistantMessage;
}) {
  const interaction = buildSupplierOrderExceptionReportInteraction({
    order,
    supplierOrderSession,
    supplierOrderTimelineItems,
    levelOptions,
  });
  appendAssistantMessage(
    "可以，我已按当前供应商订单预填采购异常上报表单。你可以直接修改字段，确认后提交即可。",
    "采购异常上报",
    undefined,
    interaction,
  );
}

export async function submitProcurementExceptionReport({
  values,
  levelOptions,
  appendAssistantMessage,
}: {
  values: Record<string, unknown>;
  levelOptions: InteractionOption[];
  appendAssistantMessage: AppendAssistantMessage;
}) {
  const { payload, type, description, relatedDocNo, requestNo, moldNo, partNo } =
    buildProcurementExceptionPayload(values);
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
      title: "采购异常上报结果",
      subtitle: "已提交到 management-system 采购异常管理",
      badges: ["已提交", "采购异常"],
      stats: [
        { label: "异常类型", value: optionLabel(procurementExceptionTypeOptions(), payload.type) },
        { label: "严重程度", value: optionLabel(levelOptions, payload.level) },
        { label: "采购单号", value: relatedDocNo || "-" },
        { label: "申请单号", value: requestNo || "-" },
        { label: "模具/零件", value: [moldNo, partNo].filter(Boolean).join(" / ") || "-" },
        ...(exceptionId ? [{ label: "异常编号", value: exceptionId }] : []),
      ],
    };
    appendAssistantMessage("采购异常已上报成功。", "采购异常上报", [widget]);
    return true;
  } catch (error) {
    appendAssistantMessage(error instanceof Error ? error.message : "异常上报失败。", "异常上报");
    return false;
  }
}

export async function submitSupplierOrderExceptionReport({
  values,
  levelOptions,
  appendAssistantMessage,
}: {
  values: Record<string, unknown>;
  levelOptions: InteractionOption[];
  appendAssistantMessage: AppendAssistantMessage;
}) {
  const orderSupplierId = getString(values.orderSupplierId);
  const description = getString(values.description ?? values.reason);
  const type = getString(values.type) ?? "purchase_delay";
  if (!orderSupplierId) {
    appendAssistantMessage("缺少供应商订单绑定，无法提交这条异常。请从供应商订单卡片重新发起。", "采购异常上报");
    return false;
  }
  if (!description) {
    appendAssistantMessage("异常描述不能为空，请补充后再提交。", "采购异常上报");
    return false;
  }
  try {
    const payload: SupplierOrderExceptionInput = {
      exceptionType: type,
      type,
      level: getString(values.level) ?? "normal",
      severity: getString(values.level) ?? "normal",
      partName: getString(values.partNo),
      affectedMaterial: getString(values.affectedResource ?? values.partNo),
      affectedMaterialNo: getString(values.partNo),
      affectedQty: getString(values.affectedQty),
      unit: getString(values.unit) ?? "件",
      reason: description,
      remark: description,
      requestedDeliveryDate: getString(values.expectedRecoveryAt ?? values.requestedDeliveryDate ?? values.deliveryDate),
      deliveryDate: getString(values.deliveryDate),
      occurredAt: getString(values.occurredAt),
      expectedRecoveryAt: getString(values.expectedRecoveryAt),
      orderNo: getString(values.purchaseOrderNo ?? values.relatedDocNo),
      requestNo: getString(values.requestNo),
      supplierCode: getString(values.supplierCode),
      supplierName: getString(values.supplierName),
      projectNo: getString(values.projectNo),
      moldNo: getString(values.moldNo),
      ownerDept: getString(values.ownerDept) ?? "采购",
      sourceType: "supplier_order",
      purchaseOrderId: getString(values.purchaseOrderId),
    };
    const result = await reportSupplierOrderException(orderSupplierId, payload);
    const exceptionId = getString(result.id ?? result.exceptionId ?? getRecord(result.payload)?.exceptionId);
    const widget: MessageWidget = {
      id: `supplier-order-exception-result-${Date.now()}`,
      type: "management.exception_report.result",
      title: "采购异常上报结果",
      subtitle: "已提交供应商订单异常，并进入 ERP 采购跟单异常回传队列",
      badges: ["已提交", "采购异常", "供应商跟单"],
      stats: [
        { label: "异常类型", value: optionLabel(procurementExceptionTypeOptions(), type) },
        { label: "严重程度", value: optionLabel(levelOptions, payload.level) },
        { label: "采购单号", value: payload.orderNo || "-" },
        { label: "供应商", value: payload.supplierName || "-" },
        ...(exceptionId ? [{ label: "异常编号", value: exceptionId }] : []),
      ],
    };
    appendAssistantMessage("采购异常已提交，已同步到供应商订单异常并等待 ERP 回传处理。", "采购异常上报", [widget]);
    return true;
  } catch (error) {
    appendAssistantMessage(error instanceof Error ? error.message : "采购异常上报失败。", "采购异常上报");
    return false;
  }
}

function optionLabel(options: Array<{ label?: string | null; value?: unknown }>, value: unknown) {
  const text = getString(value) ?? "";
  return options.find((item) => getString(item.value) === text)?.label ?? text ?? "-";
}
