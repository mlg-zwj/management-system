import type { InteractionRequest } from "@/components/AiRichMessage";
import type {
  ManagementEquipmentRow,
  ManagementMoldRow,
  ManagementPartRow,
  ManagementWorkOrderRow,
} from "@/lib/api";
import {
  equipmentInteractionOptions,
  moldInteractionOptions,
  moldOptionGroupsByWorkOrder,
  partInteractionOptions,
  partOptionGroupsByWorkOrder,
  schedulingOrderInteractionOptions,
  selectInteractionOptions,
  workOrderInteractionOptions,
  workOrderLinkedValues,
} from "@/modules/platform/interactionOptions";

export type ProductionExceptionTypeOption = {
  label: string;
  value: string;
};

export type ProductionExceptionReportOptionsData = {
  workOrders: ManagementWorkOrderRow[];
  schedulingOrders: string[];
  molds: ManagementMoldRow[];
  parts: ManagementPartRow[];
  equipments: ManagementEquipmentRow[];
};

export function productionExceptionTypeOptions(): ProductionExceptionTypeOption[] {
  return [
    { label: "机台故障", value: "machine_fault" },
    { label: "刀具异常", value: "tool_broken" },
    { label: "刀具不兼容", value: "tool_incompatible" },
    { label: "物料短缺", value: "material_short" },
    { label: "工序延期", value: "delay" },
    { label: "质量异常", value: "quality_issue" },
    { label: "零件报废", value: "scrap" },
    { label: "零件返修", value: "rework" },
    { label: "其他异常", value: "other_issue" },
  ];
}

export function exceptionLevelOptions() {
  return [
    { label: "一般", value: "normal" },
    { label: "重要", value: "important" },
    { label: "紧急", value: "urgent" },
  ];
}

export function exceptionOptionLabel(
  options: Array<{ label?: string | null; value?: unknown }>,
  value: unknown,
) {
  const text = getString(value) ?? "";
  return options.find((item) => getString(item.value) === text)?.label ?? text ?? "-";
}

export function buildProductionExceptionReportQuery(
  content: string,
  context: Record<string, unknown>,
) {
  const moldNo = extractMoldNoFromText(content) ?? getString(context.mold) ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? getString(context.part) ?? "";
  const orderNo = extractSchedulingOrderFromText(content) ?? getString(context.order) ?? "";
  const projectNo = extractPartProcessingProjectNo(content) ?? getString(context.project) ?? "";
  const affectedResource = extractExceptionAffectedResource(content) ?? "";
  const type = inferExceptionType(content);
  const affectedQty = extractExceptionAffectedQty(content);
  const estHours = extractExceptionEstHours(content);
  return {
    autoOpen: "1",
    mode: "create",
    fromAgent: "1",
    sourceType: type === "scrap" || type === "rework" ? "scrap_rework" : "production",
    sourceModule: "排产执行",
    type,
    level: inferExceptionLevel(content),
    handleType: "manual_followup",
    relatedDocType: orderNo ? "work_order" : "manual_record",
    ...(orderNo ? { relatedDocNo: orderNo, workId: orderNo } : {}),
    ...(projectNo ? { projectNo } : {}),
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo, objectType: "part", objectNo: partNo } : {}),
    ...(affectedResource ? { affectedResource, resource: affectedResource, machineResourceId: affectedResource } : {}),
    ...(affectedQty ? { affectedQty } : {}),
    ...(estHours ? { estHours } : {}),
    needPlan: "0",
    needRepair: /返修|整修/.test(content) ? "1" : "0",
    needRemold: /修模|改模/.test(content) ? "1" : "0",
    description: content,
  };
}

export function buildProductionExceptionReportInteraction({
  query,
  optionsData,
  now = Date.now(),
}: {
  query: Record<string, unknown>;
  optionsData: ProductionExceptionReportOptionsData;
  now?: number;
}): InteractionRequest {
  const { workOrders, schedulingOrders, molds, parts, equipments } = optionsData;
  const normalizedWorkId = getString(query.workId)?.trim().toUpperCase();
  const selectedWorkOrder = normalizedWorkId
    ? workOrders.find((row) => row.orderNo.trim().toUpperCase() === normalizedWorkId)
    : undefined;
  const partWorkOrders = selectedWorkOrder ? [selectedWorkOrder] : workOrders;
  const values: Record<string, unknown> = {
    ...query,
    workId: getString(query.workId) ?? selectedWorkOrder?.orderNo ?? "",
    moldNo: getString(query.moldNo) ?? selectedWorkOrder?.moldNo ?? "",
    partNo: getString(query.partNo) ?? selectedWorkOrder?.partNo ?? "",
    faultStartTime: currentLocalDateTimeMinute(),
    faultEndTime: "",
  };
  const workOrderOptions = [
    ...workOrderInteractionOptions(workOrders),
    ...schedulingOrderInteractionOptions(schedulingOrders),
  ];
  const moldOptions = moldInteractionOptions(molds);
  const partOptions = partInteractionOptions(partWorkOrders, parts);
  return {
    id: `management-exception-report-open-${now}`,
    type: "form",
    actionType: "management.exception_report.submit",
    title: "确认异常上报",
    message: "已根据你的描述整理异常信息。可以在卡片里修改，确认无误后直接提交到异常上报。",
    riskLevel: "medium",
    submitLabel: "提交异常上报",
    schema: [
      { name: "type", label: "异常类型", type: "select", required: true, options: productionExceptionTypeOptions() },
      { name: "level", label: "严重程度", type: "select", required: true, options: exceptionLevelOptions() },
      {
        name: "workId",
        label: "工单号",
        type: "select",
        options: selectInteractionOptions(workOrderOptions, values.workId, "请选择工单"),
        linkedValues: workOrderLinkedValues(workOrders),
      },
      {
        name: "moldNo",
        label: "模具号",
        type: "select",
        dependsOn: "workId",
        options: selectInteractionOptions(moldOptions, values.moldNo, "请选择模具"),
        optionGroups: moldOptionGroupsByWorkOrder(workOrders, moldOptions, values.moldNo),
      },
      {
        name: "partNo",
        label: "零件号",
        type: "select",
        dependsOn: "workId",
        options: selectInteractionOptions(partOptions, values.partNo, "请选择零件"),
        optionGroups: partOptionGroupsByWorkOrder(workOrders, partOptions, values.partNo),
      },
      {
        name: "affectedResource",
        label: "影响资源",
        type: "select",
        options: selectInteractionOptions(equipmentInteractionOptions(equipments), values.affectedResource, "请选择资源"),
      },
      { name: "faultStartTime", label: "故障开始", type: "datetime-split" },
      { name: "faultEndTime", label: "故障结束", type: "datetime-split" },
      { name: "description", label: "异常描述", type: "textarea", required: true },
    ],
    values,
  };
}

export function buildProductionExceptionPayload(values: Record<string, unknown>) {
  const legacyQuery = getRecord(values.query) ?? {};
  const merged = { ...legacyQuery, ...values };
  let type = getString(merged.type) ?? "other_issue";
  const description = getString(merged.description);
  const workId = getString(merged.workId ?? merged.work_id ?? merged.relatedDocNo ?? merged.related_doc_no);
  const moldNo = getString(merged.moldNo ?? merged.mold_no);
  const partNo = getString(merged.partNo ?? merged.part_no ?? merged.partId ?? merged.part_id);
  const affectedResource = getString(merged.affectedResource ?? merged.affected_resource ?? merged.resource);
  const faultStartTime = exceptionDateTimeValue(merged.faultStartTime ?? merged.fault_start_time);
  const faultEndTime = exceptionDateTimeValue(merged.faultEndTime ?? merged.fault_end_time);
  const faultRemark = getString(merged.faultRemark ?? merged.fault_remark);
  const missingMachineFaultDetail = type === "machine_fault" && (!affectedResource || !faultStartTime || !faultEndTime);
  if (missingMachineFaultDetail) {
    type = "other_issue";
  }
  const payload: Record<string, unknown> = {
    sourceType: exceptionSourceType(type),
    sourceModule: getString(merged.sourceModule ?? merged.source_module) ?? "排产执行",
    type,
    level: getString(merged.level) ?? "normal",
    handleType: "manual_followup",
    relatedDocType: workId ? "work_order" : "manual_record",
    relatedDocNo: workId,
    workId,
    moldNo,
    partNo,
    partId: partNo,
    objectType: partNo ? "part" : undefined,
    objectNo: partNo,
    affectedResource,
    description,
    ownerDept: getString(merged.ownerDept ?? merged.owner_dept) ?? "生产",
    unit: getString(merged.unit) ?? "件",
    affectedQty: exceptionNumberValue(merged.affectedQty ?? merged.affected_qty),
    estHours: exceptionNumberValue(merged.estHours ?? merged.est_hours),
    needRepair: /返修|整修/.test(description ?? "") ? 1 : 0,
    needRemold: /修模|改模/.test(description ?? "") ? 1 : 0,
    needPlan: 0,
  };
  if (type === "machine_fault" && affectedResource && faultStartTime && faultEndTime) {
    payload.machineFaultDetail = {
      resourceId: affectedResource,
      faultStartTime,
      faultEndTime,
      remark: faultRemark ?? description,
    };
  }
  stripEmptyFields(payload);
  return {
    payload,
    type,
    description,
    affectedResource,
    faultStartTime,
    faultEndTime,
    workId,
    moldNo,
    partNo,
    missingMachineFaultDetail,
  };
}

function currentLocalDateTimeMinute() {
  const now = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  return [
    `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`,
    `${pad(now.getHours())}:${pad(now.getMinutes())}`,
  ].join("T");
}

function exceptionSourceType(type: string) {
  if (type === "scrap" || type === "rework") {
    return "scrap_rework";
  }
  return "production";
}

function exceptionNumberValue(value: unknown) {
  const text = getString(value);
  if (!text) {
    return undefined;
  }
  const number = Number(text);
  return Number.isFinite(number) ? number : undefined;
}

function inferExceptionType(content: string) {
  const text = content.trim();
  if (/机台|设备|停机|宕机|故障/.test(text)) return "machine_fault";
  if (/断刀|刀具.*(异常|损坏|坏|断)|刀.*断/.test(text)) return "tool_broken";
  if (/刀具不兼容|刀具不匹配|刀具.*不兼容/.test(text)) return "tool_incompatible";
  if (/缺料|物料短缺|材料不足|物料不够|料不够/.test(text)) return "material_short";
  if (/延期|延误|超期|来不及/.test(text)) return "delay";
  if (/质量|尺寸不良|加工不良|不合格|异常品/.test(text)) return "quality_issue";
  if (/报废/.test(text)) return "scrap";
  if (/返修|返工/.test(text)) return "rework";
  return "other_issue";
}

function inferExceptionLevel(content: string) {
  const text = content.trim();
  if (/紧急|严重|急|马上|立刻|停机|宕机/.test(text)) return "urgent";
  if (/重要|影响|卡住|阻塞|延期/.test(text)) return "important";
  return "normal";
}

function extractExceptionAffectedResource(content: string) {
  const scheduledMachine = extractSchedulingMachineFromText(content);
  if (scheduledMachine) {
    return scheduledMachine;
  }
  const resource = content.match(/(?<![A-Za-z0-9_.-])(?:(?:CNC|WZ|EDM|ED|DG|CM|LB|UB|UP)-?\d{1,4}|M\d{1,2})(?![A-Za-z0-9_.-])/i);
  return resource ? resource[0].toUpperCase() : null;
}

function extractExceptionAffectedQty(content: string) {
  const explicit = content.match(/影响(?:数量)?\s*(\d+(?:\.\d+)?)/);
  const unit = content.match(/(?<![A-Za-z0-9])(\d+(?:\.\d+)?)\s*(?:件|个|pcs?)(?![A-Za-z0-9])/i);
  const value = explicit?.[1] ?? unit?.[1];
  if (!value) {
    return null;
  }
  const number = Number(value);
  return Number.isFinite(number) ? String(number) : null;
}

function extractExceptionEstHours(content: string) {
  const match = content.match(/(?:预计|预估|大概|约)?\s*(\d+(?:\.\d+)?)\s*(?:小时|h|H)/);
  if (!match) {
    return null;
  }
  const number = Number(match[1]);
  return Number.isFinite(number) ? String(number) : null;
}

function extractMoldNoFromText(content: string): string | null {
  const text = content.trim();
  const afterLabel = text.match(/(?:模具号|模具编号|模号|模具)\s*(?:为|是|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{2,48})/i);
  if (afterLabel && !/^(整套|整模|委外|全部)$/i.test(afterLabel[1])) {
    return afterLabel[1].toUpperCase();
  }
  const generic = text.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  return generic ? generic[0].toUpperCase() : null;
}

function extractPartNoFromText(content: string, moldNo?: string | null): string | null {
  const text = content.trim();
  const labeled = text.match(/(?:零件号|件号|料号|零件|part)\s*(?:是|为|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{1,48})/i);
  if (labeled) {
    const labeledValue = labeled[1].toUpperCase();
    if (/^E\d{2}-\d{4}$/.test(labeledValue)) {
      return null;
    }
    const split = splitMoldPartCode(labeledValue);
    return split?.partNo ?? labeledValue;
  }
  const fullCode = text.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*-P\d+[A-Za-z0-9_.-]*-[A-Za-z0-9][A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  if (fullCode) {
    return splitMoldPartCode(fullCode[0])?.partNo ?? fullCode[0].toUpperCase();
  }
  const withoutMold = moldNo ? text.replace(new RegExp(moldNo.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "ig"), " ") : text;
  const token = withoutMold.match(/(?<![A-Za-z0-9_.-])([A-Za-z][A-Za-z0-9]{0,16}-[A-Za-z0-9_.-]{1,32})(?![A-Za-z0-9_.-])/i);
  if (token && !/^WO/i.test(token[1])) {
    const value = token[1].toUpperCase();
    if (/^E\d{2}-\d{4}$/.test(value)) {
      return null;
    }
    return value;
  }
  return null;
}

function splitMoldPartCode(value: string | null | undefined): { moldNo: string; partNo: string } | null {
  const text = String(value ?? "").trim().toUpperCase();
  const segments = text.split("-").filter(Boolean);
  if (segments.length < 3 || !/^M\d{3,}/i.test(segments[0]) || !/^P\d+/i.test(segments[1])) {
    return null;
  }
  return {
    moldNo: segments.slice(0, 2).join("-"),
    partNo: segments.slice(2).join("-"),
  };
}

function extractPartProcessingProjectNo(content: string): string | null {
  const match = content.match(/(?:项目号|项目|project)\s*(?:是|为|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{1,48})/i);
  return match ? match[1].toUpperCase() : null;
}

function extractSchedulingOrderFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])WO[A-Za-z0-9_.-]{4,}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

function extractSchedulingMachineFromText(content: string): string | null {
  const text = content.trim();
  const afterLabel = text.match(/(?:机台|设备|资源)\s*(?:为|是|:|：)?\s*([A-Za-z][A-Za-z0-9_-]{1,24})/i);
  if (afterLabel) {
    return afterLabel[1].toUpperCase();
  }
  const token = text.match(/(?<![A-Za-z0-9_.-])(?:(?:CNC|WZ|EDM|ED|DG|CM|LB|UB|UP)-?\d{1,4}|M\d{1,2})(?![A-Za-z0-9_.-])/i);
  return token ? token[0].toUpperCase() : null;
}

function exceptionDateTimeValue(value: unknown) {
  const text = getString(value);
  if (!text) {
    return undefined;
  }
  const normalized = text.trim();
  const match = normalized.match(/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(?::(\d{2}))?$/);
  if (match) {
    return `${match[1]} ${match[2]}:${match[3] ?? "00"}`;
  }
  if (/^\d{4}-\d{2}-\d{2}T?$/.test(normalized)) {
    return undefined;
  }
  return normalized;
}

function stripEmptyFields(payload: Record<string, unknown>) {
  Object.keys(payload).forEach((key) => {
    if (payload[key] === undefined || payload[key] === null || payload[key] === "") {
      delete payload[key];
    }
  });
}

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}
