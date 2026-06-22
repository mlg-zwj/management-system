"use client";

import type { InteractionOption, InteractionRequest } from "@/components/AiRichMessage";
import type { ProcurementOrderAssignment, ProcurementPurchaseOrder } from "@/lib/api";
import { purchaseWorkbenchGroupsFromOrder } from "@/modules/procurement/workbench/purchaseWorkbenchSnapshotModel";
import { purchaseOrderDisplayLabel } from "@/modules/procurement/workbench/purchaseWorkbenchSourceModel";
import { getRecord, getString } from "@/modules/procurement/workbench/utils";

export type SupplierOrderTimelineReference = {
  id: string;
  order: ProcurementOrderAssignment;
  seq: number;
};

export type ProcurementExceptionTypeOption = {
  label: string;
  value: string;
};

export function procurementExceptionTypeOptions(): ProcurementExceptionTypeOption[] {
  return [
    { label: "采购交期异常", value: "purchase_delay" },
    { label: "供应商报价异常", value: "purchase_quote_issue" },
    { label: "采购质量异常", value: "purchase_quality_issue" },
    { label: "供应商响应异常", value: "supplier_response_issue" },
    { label: "物料短缺", value: "material_short" },
    { label: "其他采购异常", value: "purchase_issue" },
  ];
}

export function buildProcurementExceptionPayload(values: Record<string, unknown>) {
  const merged = { ...values };
  const type = getString(merged.type) ?? "purchase_issue";
  const description = getString(merged.description);
  const purchaseOrderNo = getString(merged.purchaseOrderNo ?? merged.purchase_order_no ?? merged.relatedDocNo);
  const relatedDocNo = getString(merged.relatedDocNo) ?? purchaseOrderNo;
  const requestNo = getString(merged.requestNo ?? merged.request_no);
  const projectNo = getString(merged.projectNo);
  const moldNo = getString(merged.moldNo);
  const partNo = getString(merged.partNo);
  const payload: Record<string, unknown> = {
    sourceType: "purchase",
    sourceModule: getString(merged.sourceModule) ?? "采购执行",
    type,
    level: getString(merged.level) ?? "normal",
    handleType: getString(merged.handleType) ?? "manual_followup",
    relatedDocType: getString(merged.relatedDocType) ?? (relatedDocNo ? "purchase_order" : "manual_record"),
    relatedDocNo,
    projectNo,
    moldNo,
    partId: partNo,
    partNo,
    objectType: partNo ? "part" : undefined,
    objectNo: partNo ?? moldNo ?? relatedDocNo ?? requestNo,
    affectedQty: exceptionNumberValue(merged.affectedQty),
    unit: getString(merged.unit) ?? "件",
    affectedResource: getString(merged.affectedResource),
    ownerDept: getString(merged.ownerDept) ?? "采购",
    ownerUser: getString(merged.ownerUser),
    description,
    estHours: exceptionNumberValue(merged.estHours),
    needRepair: 0,
    needRemold: 0,
    needPlan: 0,
  };
  Object.keys(payload).forEach((key) => {
    if (payload[key] === undefined || payload[key] === null || payload[key] === "") {
      delete payload[key];
    }
  });
  return { payload, type, description, projectNo, relatedDocNo, requestNo, moldNo, partNo };
}

export function buildProcurementExceptionReportInteraction({
  query,
  orders,
  levelOptions,
  now = Date.now(),
}: {
  query: Record<string, unknown>;
  orders: ProcurementPurchaseOrder[];
  levelOptions: InteractionOption[];
  now?: number;
}): InteractionRequest {
  const orderOptions = procurementOrderInteractionOptions(orders);
  const normalizedOrderNo = getString(query.purchaseOrderNo ?? query.relatedDocNo)?.trim().toUpperCase();
  const selectedOrder = normalizedOrderNo
    ? orders.find((row) =>
        [row.orderNo, row.externalOrderId, row.requestNo, row.id]
          .filter(Boolean)
          .some((value) => String(value).trim().toUpperCase() === normalizedOrderNo),
      )
    : undefined;
  const linkedValues = procurementOrderLinkedValues(orders);
  const selectedLinked = selectedOrder
    ? linkedValues[selectedOrder.orderNo || selectedOrder.externalOrderId || selectedOrder.requestNo || selectedOrder.id] ?? {}
    : {};
  const values = {
    ...query,
    ...selectedLinked,
    purchaseOrderNo: getString(query.purchaseOrderNo) ?? getString(selectedLinked.purchaseOrderNo) ?? "",
    relatedDocNo: getString(query.relatedDocNo) ?? getString(selectedLinked.relatedDocNo) ?? "",
    requestNo: getString(query.requestNo) ?? getString(selectedLinked.requestNo) ?? "",
    projectNo: getString(query.projectNo) ?? getString(selectedLinked.projectNo) ?? "",
    moldNo: getString(query.moldNo) ?? getString(selectedLinked.moldNo) ?? "",
    partNo: getString(query.partNo) ?? getString(selectedLinked.partNo) ?? "",
    affectedQty: getString(query.affectedQty) ?? "",
    unit: getString(query.unit) ?? "件",
    estHours: getString(query.estHours) ?? "",
    affectedResource: getString(query.affectedResource) ?? getString(selectedLinked.affectedResource) ?? "",
    ownerDept: getString(query.ownerDept) ?? "采购",
  };
  return {
    id: `management-procurement-exception-report-open-${now}`,
    type: "form",
    actionType: "management.exception_report.submit",
    title: "确认采购异常上报",
    message: "已根据你的描述整理采购异常信息。可以在卡片里修改，确认无误后直接提交到采购异常管理。",
    riskLevel: "medium",
    submitLabel: "提交异常上报",
    schema: [
      {
        name: "type",
        label: "异常类型",
        type: "select",
        required: true,
        options: procurementExceptionTypeOptions(),
      },
      {
        name: "level",
        label: "严重程度",
        type: "select",
        required: true,
        options: levelOptions,
      },
      {
        name: "purchaseOrderNo",
        label: "采购单号",
        type: "select",
        options: selectInteractionOptions(orderOptions, values.purchaseOrderNo, "请选择采购单"),
        linkedValues,
      },
      { name: "requestNo", label: "申请单号", type: "text" },
      { name: "projectNo", label: "项目号", type: "text" },
      { name: "moldNo", label: "模具号", type: "text" },
      { name: "partNo", label: "零件号", type: "text" },
      {
        name: "affectedResource",
        label: "影响范围",
        type: "text",
      },
      { name: "affectedQty", label: "影响数量", type: "text" },
      { name: "unit", label: "单位", type: "text" },
      { name: "estHours", label: "预估影响", type: "text" },
      { name: "ownerDept", label: "责任部门", type: "text" },
      { name: "description", label: "异常描述", type: "textarea", required: true },
    ],
    values,
  };
}

export function buildSupplierOrderExceptionReportInteraction({
  order,
  supplierOrderSession,
  supplierOrderTimelineItems,
  levelOptions,
  now = Date.now(),
}: {
  order: ProcurementOrderAssignment;
  supplierOrderSession: ProcurementOrderAssignment | null;
  supplierOrderTimelineItems: SupplierOrderTimelineReference[];
  levelOptions: InteractionOption[];
  now?: number;
}): InteractionRequest {
  const values = supplierOrderDefaultExceptionValues(order, {
    supplierOrderSession,
    supplierOrderTimelineItems,
  });
  return {
    id: `supplier-order-exception-report-${order.id}-${now}`,
    type: "form",
    actionType: "procurement.supplier_exception.submit",
    title: "确认采购异常上报",
    message: "已根据当前供应商订单预填采购异常信息。可以在卡片里修改，确认无误后直接提交到采购异常管理。",
    riskLevel: "medium",
    submitLabel: "提交异常上报",
    schema: [
      {
        name: "type",
        label: "异常类型",
        type: "select",
        required: true,
        options: procurementExceptionTypeOptions(),
      },
      {
        name: "level",
        label: "严重程度",
        type: "select",
        required: true,
        options: levelOptions,
      },
      {
        name: "purchaseOrderNo",
        label: "采购单号",
        type: "select",
        options: singleSelectInteractionOptions(values.purchaseOrderNo, "请选择采购单"),
      },
      { name: "requestNo", label: "申请单号", type: "text" },
      { name: "projectNo", label: "项目号", type: "text" },
      { name: "moldNo", label: "模具号", type: "text" },
      { name: "partNo", label: "零件号/物料号", type: "text" },
      { name: "affectedResource", label: "影响范围", type: "text" },
      { name: "affectedQty", label: "影响数量", type: "text" },
      { name: "unit", label: "单位", type: "text" },
      { name: "estHours", label: "预计影响", type: "text" },
      { name: "ownerDept", label: "责任部门", type: "text" },
      { name: "description", label: "异常描述", type: "textarea", required: true },
    ],
    values,
  };
}

function supplierOrderDefaultExceptionValues(
  order: ProcurementOrderAssignment,
  {
    supplierOrderSession,
    supplierOrderTimelineItems,
  }: {
    supplierOrderSession: ProcurementOrderAssignment | null;
    supplierOrderTimelineItems: SupplierOrderTimelineReference[];
  },
) {
  const orderPayload = supplierOrderRecordPayload(order);
  const detail = supplierOrderFirstDetail(order);
  const materialName =
    getString(detail.materialName ?? detail.material_name ?? detail.partName ?? detail.part_name) ?? "";
  const materialNo = getString(detail.materialNo ?? detail.material_no ?? detail.partNo ?? detail.part_no) ?? "";
  const affectedQty =
    getString(detail.orderQuantity ?? detail.order_quantity ?? detail.quantity ?? detail.qty) ?? "";
  const purchaseOrderNo = supplierOrderNo(order);
  const deliveryDate = supplierOrderDeliveryDate(order);
  const affectedResource = [order.supplierName, materialName || materialNo].filter(Boolean).join(" / ");
  const timelineAnchorSeq = supplierOrderTimelineAnchorSeq(order, {
    supplierOrderSession,
    supplierOrderTimelineItems,
  });
  return {
    sourceType: "supplier_order",
    timelineAnchorKind: "supplier-order",
    timelineAnchorId: order.id,
    ...(timelineAnchorSeq !== null ? { timelineAnchorSeq } : {}),
    orderSupplierId: order.id,
    purchaseOrderId: order.purchaseOrderId ?? order.order?.id ?? "",
    purchaseOrderNo,
    relatedDocNo: purchaseOrderNo,
    requestNo: getString(order.payload.requestNo ?? order.order?.requestNo ?? orderPayload.requestNo) ?? "",
    projectNo: getString(detail.projectNo ?? detail.project_no ?? orderPayload.projectNo) ?? "",
    moldNo: getString(detail.moldNo ?? detail.mold_no ?? orderPayload.moldNo) ?? "",
    partNo: materialNo,
    affectedResource,
    affectedQty,
    unit: getString(detail.unit) ?? "件",
    estHours: "",
    ownerDept: "采购",
    type: "purchase_delay",
    level: "normal",
    supplierCode: order.supplierCode,
    supplierName: order.supplierName,
    deliveryDate,
    requestedDeliveryDate: deliveryDate,
    occurredAt: currentLocalDateTimeMinute(),
    expectedRecoveryAt: deliveryDate,
    description: `供应商「${order.supplierName}」反馈采购单 ${purchaseOrderNo} 存在交付异常，请采购协同处理。`,
  };
}

function supplierOrderRecordPayload(order: ProcurementOrderAssignment) {
  return getRecord(order.order?.payload) ?? {};
}

function supplierOrderDetailRows(order: ProcurementOrderAssignment) {
  const orderPayload = supplierOrderRecordPayload(order);
  const rows =
    Array.isArray(order.payload.details)
      ? order.payload.details
      : Array.isArray(order.payload.groupDetails)
        ? order.payload.groupDetails
        : Array.isArray(orderPayload.details)
          ? orderPayload.details
          : [];
  return rows.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === "object");
}

function supplierOrderNo(order: ProcurementOrderAssignment) {
  return getString(order.payload.orderNo ?? order.order?.orderNo) ?? "当前采购单";
}

function supplierOrderDeliveryDate(order: ProcurementOrderAssignment) {
  const orderPayload = supplierOrderRecordPayload(order);
  const awardPayload = getRecord(order.payload.awardPayload) ?? {};
  const keys = [
    "deliveryDate",
    "delivery_date",
    "deliveryDueAt",
    "delivery_due_at",
    "expectedDate",
    "expected_date",
    "requiredDeliveryDate",
    "required_delivery_date",
  ];
  for (const source of [order.payload, awardPayload, orderPayload]) {
    for (const key of keys) {
      const value = getString(source[key]);
      if (value) {
        return value;
      }
    }
  }
  return "";
}

function supplierOrderFirstDetail(order: ProcurementOrderAssignment) {
  return supplierOrderDetailRows(order)[0] ?? {};
}

function supplierOrderTimelineAnchorSeq(
  order: ProcurementOrderAssignment,
  {
    supplierOrderSession,
    supplierOrderTimelineItems,
  }: {
    supplierOrderSession: ProcurementOrderAssignment | null;
    supplierOrderTimelineItems: SupplierOrderTimelineReference[];
  },
) {
  if (supplierOrderSession?.id === order.id) {
    return Number.MAX_SAFE_INTEGER - 9_000;
  }
  const orderNo = supplierOrderNo(order);
  const item = supplierOrderTimelineItems.find(
    (candidate) =>
      candidate.id === order.id ||
      candidate.order.id === order.id ||
      candidate.order.purchaseOrderId === order.purchaseOrderId ||
      (orderNo && supplierOrderNo(candidate.order) === orderNo),
  );
  return item?.seq ?? null;
}

function currentLocalDateTimeMinute() {
  const now = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  return [
    `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`,
    `${pad(now.getHours())}:${pad(now.getMinutes())}`,
  ].join("T");
}

function procurementOrderInteractionOptions(rows: ProcurementPurchaseOrder[]) {
  return uniqueInteractionOptions(
    rows
      .filter((row) => row.orderNo || row.requestNo || row.externalOrderId)
      .map((row) => {
        const value = row.orderNo || row.externalOrderId || row.requestNo || row.id;
        return {
          label: [purchaseOrderDisplayLabel(row), row.status].filter(Boolean).join(" / "),
          value,
        };
      }),
  );
}

function procurementOrderLinkedValues(rows: ProcurementPurchaseOrder[]) {
  const linked: Record<string, Record<string, unknown>> = {};
  rows.forEach((row) => {
    const value = row.orderNo || row.externalOrderId || row.requestNo || row.id;
    if (!value) {
      return;
    }
    const groups = purchaseWorkbenchGroupsFromOrder(row);
    const firstGroup = groups[0];
    const firstDetail = firstGroup?.details[0];
    linked[value] = {
      purchaseOrderNo: value,
      relatedDocNo: value,
      relatedDocType: "purchase_order",
      ...(row.requestNo ? { requestNo: row.requestNo } : {}),
      ...(firstGroup?.projectLabel && firstGroup.projectLabel !== "-" ? { projectNo: firstGroup.projectLabel } : {}),
      ...(firstGroup?.moldNo ? { moldNo: firstGroup.moldNo } : {}),
      ...(firstDetail?.partNo ? { partNo: firstDetail.partNo, objectType: "part", objectNo: firstDetail.partNo } : {}),
      ...(firstGroup?.supplierName ? { affectedResource: firstGroup.supplierName } : {}),
    };
  });
  return linked;
}

function selectInteractionOptions(
  options: InteractionOption[],
  currentValue: unknown,
  placeholder: string,
) {
  const current = getString(currentValue);
  const normalizedCurrent = current?.trim().toUpperCase();
  const hasCurrent =
    normalizedCurrent &&
    options.some((option) => getString(option.value)?.trim().toUpperCase() === normalizedCurrent);
  return [
    { label: placeholder, value: "" },
    ...uniqueInteractionOptions([
      ...(current && !hasCurrent ? [{ label: current, value: current }] : []),
      ...options,
    ]),
  ];
}

function singleSelectInteractionOptions(currentValue: unknown, placeholder: string, label?: string | null) {
  const value = getString(currentValue);
  return [
    { label: placeholder, value: "" },
    ...(value ? [{ label: label || value, value }] : []),
  ];
}

function uniqueInteractionOptions(options: InteractionOption[]) {
  const seen = new Set<string>();
  return options.filter((option) => {
    const value = getString(option.value);
    if (!value) {
      return false;
    }
    const key = value.trim().toUpperCase();
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
}

function exceptionNumberValue(value: unknown) {
  const text = getString(value);
  if (!text) {
    return undefined;
  }
  const number = Number(text);
  return Number.isFinite(number) ? number : undefined;
}
