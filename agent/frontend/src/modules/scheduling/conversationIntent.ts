type UnknownRecord = Record<string, unknown>;

export type SchedulingPageContext = {
  order?: string;
  part?: string;
  mold?: string;
  project?: string;
};

export type OutsourcePageContext = {
  project?: string;
  order?: string;
  mold?: string;
  part?: string;
  supplier?: string;
};

function getString(value: unknown): string | undefined {
  if (typeof value === "string") {
    const text = value.trim();
    return text || undefined;
  }
  if (typeof value === "number" && Number.isFinite(value)) {
    return String(value);
  }
  return undefined;
}

function getRecord(value: unknown): UnknownRecord | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as UnknownRecord)
    : null;
}

export function embeddedPreplanIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(预排产|预排|试排|生成预案|生成预排|排产方案)/.test(text);
}

export function formalSchedulingIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(正式.{0,8}排[产程]|APS.{0,8}排[产程]|批量.{0,8}排[产程]|排[产程].{0,8}(正式|APS|批量))/.test(text);
}

export function batchSchedulingIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(批量|全部|所有|当前.{0,8}待排产|待排产工单).{0,12}排[产程]|排[产程].{0,12}(批量|全部|所有|待排产工单)/.test(text);
}

export function embeddedOutsourceSuggestionIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(委外建议|建议委外|哪些.{0,12}委外|委外处理|候选供应商|外协建议|建议外协)/.test(text);
}

export function moldWholeOutsourceIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(模具|模号).{0,12}(整套|整模|整单|全部)?委外|整套.{0,8}委外/.test(text);
}

export function schedulingOutsourceModalIntent(content: string) {
  const text = content.trim();
  if (!text || moldWholeOutsourceIntent(text) || embeddedOutsourceSuggestionIntent(text)) {
    return false;
  }
  return /(零件委外|工序委外|批次委外|排产.{0,8}委外|委外弹窗|打开.{0,8}委外|发起.{0,8}(零件|工序).{0,4}委外)/.test(text);
}

export function schedulingRouteAdjustmentModalIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(工艺路线调整|工艺调整|路线调整|调整工艺路线|调整工艺)/.test(text);
}

export function schedulingOutsourceScopeFromText(content: string): "operation" | "part" | undefined {
  const text = content.trim();
  if (/工序|工艺|operation/i.test(text)) {
    return "operation";
  }
  if (/零件|件号|part/i.test(text)) {
    return "part";
  }
  return undefined;
}

export function exceptionReportIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(异常处理|处理异常|异常上报|上报异常|报异常|登记异常|提交异常|新增异常)/.test(text);
}

export function inferExceptionType(content: string) {
  const text = content.trim();
  if (/机台|设备|停机|故障|坏了|宕机/.test(text)) return "machine_fault";
  if (/断刀|刀具.*(异常|损坏|坏|断)|刀.*断/.test(text)) return "tool_broken";
  if (/刀具不兼容|刀具不匹配|刀具.*不兼容/.test(text)) return "tool_incompatible";
  if (/缺料|物料短缺|材料不足|物料不够|料不够/.test(text)) return "material_short";
  if (/延期|延误|超期|来不及/.test(text)) return "delay";
  if (/质量|尺寸不良|加工不良|不合格|异常品/.test(text)) return "quality_issue";
  if (/报废/.test(text)) return "scrap";
  if (/返修|返工/.test(text)) return "rework";
  return "other_issue";
}

export function inferExceptionLevel(content: string) {
  const text = content.trim();
  if (/紧急|严重|急|马上|立刻|停机|宕机/.test(text)) return "urgent";
  if (/重要|影响|卡住|阻塞|延期/.test(text)) return "important";
  return "normal";
}

export function extractExceptionAffectedResource(content: string) {
  const scheduledMachine = extractSchedulingMachineFromText(content);
  if (scheduledMachine) {
    return scheduledMachine;
  }
  const resource = content.match(/(?<![A-Za-z0-9_.-])(?:(?:CNC|WZ|EDM|ED|DG|CM|LB|UB|UP)-?\d{1,4}|M\d{1,2})(?![A-Za-z0-9_.-])/i);
  return resource ? resource[0].toUpperCase() : null;
}

export function extractExceptionAffectedQty(content: string) {
  const explicit = content.match(/影响(?:数量)?\s*(\d+(?:\.\d+)?)/);
  const unit = content.match(/(?<![A-Za-z0-9])(\d+(?:\.\d+)?)\s*(?:件|个|pcs?)(?![A-Za-z0-9])/i);
  const value = explicit?.[1] ?? unit?.[1];
  if (!value) {
    return null;
  }
  const number = Number(value);
  return Number.isFinite(number) ? String(number) : null;
}

export function extractExceptionEstHours(content: string) {
  const match = content.match(/(?:预计|预估|大概|约)?\s*(\d+(?:\.\d+)?)\s*(?:小时|h|H)/);
  if (!match) {
    return null;
  }
  const number = Number(match[1]);
  return Number.isFinite(number) ? String(number) : null;
}

export function buildExceptionReportQuery(content: string, context: SchedulingPageContext) {
  const moldNo = extractMoldNoFromText(content) ?? context.mold ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? context.part ?? "";
  const orderNo = extractSchedulingOrderFromText(content) ?? context.order ?? "";
  const projectNo = extractPartProcessingProjectNo(content) ?? context.project ?? "";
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

export function extractOutsourceProjectNoFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

export function extractOutsourceOrderNoFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])EO-\d+[^\s，,。.?？]*(?![A-Za-z0-9_.-])/i);
  return match ? match[0] : null;
}

export function extractOutsourceSupplierFromText(content: string): string | null {
  const labeled = content.match(/(?:加工商|供应商|加工方)\s*(?:为|是|:|：)?\s*([^\s，,。.?？]{2,40})/);
  if (labeled?.[1]) {
    return labeled[1].trim();
  }
  return null;
}

export function inferOutsourceExceptionType(content: string) {
  const text = content.trim();
  if (/延期|延误|交期|迟|逾期|还没交|晚了/.test(text)) {
    return "outsourcing_delay";
  }
  if (/质量|不合格|返工|报废|尺寸不良|加工不良|异常品/.test(text)) {
    return "outsourcing_quality_issue";
  }
  if (/单据|资料|图纸|版本|缺件|错件|数量不符|发错/.test(text)) {
    return "outsourcing_issue";
  }
  return "other_issue";
}

export function outsourcePageContext(sessionState?: UnknownRecord): OutsourcePageContext {
  const context = getRecord(sessionState?.outsource_context) ?? getRecord(sessionState?.roleContext);
  if (!context) {
    return {};
  }
  return {
    project: getString(context.projectNo ?? context.project_no ?? context.project),
    order: getString(context.orderNo ?? context.order_no ?? context.order),
    mold: getString(context.moldNo ?? context.mold_no ?? context.mold),
    part: getString(context.partNo ?? context.part_no ?? context.part),
    supplier: getString(context.supplierName ?? context.supplier_name ?? context.supplier),
  };
}

export function buildOutsourceExceptionReportQuery(
  content: string,
  context: OutsourcePageContext,
) {
  const projectNo = extractOutsourceProjectNoFromText(content) ?? context.project ?? "";
  const orderNo = extractOutsourceOrderNoFromText(content) ?? context.order ?? "";
  const moldNo = extractMoldNoFromText(content) ?? context.mold ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? context.part ?? "";
  const supplierName = extractOutsourceSupplierFromText(content) ?? context.supplier ?? "";
  const affectedQty = extractExceptionAffectedQty(content);
  const estHours = extractExceptionEstHours(content);
  return {
    sourceType: "outsourcing",
    sourceModule: "委外订单",
    relatedDocType: "outsourcing_order",
    type: inferOutsourceExceptionType(content),
    level: inferExceptionLevel(content),
    handleType: "manual_followup",
    ownerDept: "委外",
    unit: "件",
    ...(projectNo ? { projectNo } : {}),
    ...(orderNo ? { relatedDocNo: orderNo } : {}),
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo, objectType: "part", objectNo: partNo } : {}),
    ...(supplierName ? { affectedResource: supplierName } : {}),
    ...(affectedQty ? { affectedQty } : {}),
    ...(estHours ? { estHours } : {}),
    description: content.trim() || "异常上报",
  };
}

export function partProcessingStatusIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  const processingKeyword = /(加工情况|加工状态|加工进度|生产情况|生产进度|报工|工序状态)/;
  return processingKeyword.test(text);
}

export function schedulingOrderPartsIntent(content: string) {
  const text = content.trim();
  if (!text || !extractSchedulingOrderFromText(text)) {
    return false;
  }
  return /(零件清单|零件明细|零件列表|零件|件号|part)/i.test(text);
}

export function extractMoldNoFromText(content: string): string | null {
  const text = content.trim();
  const afterLabel = text.match(/(?:模具号|模具编号|模号|模具)\s*(?:为|是|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{2,48})/i);
  if (afterLabel && !/^(整套|整模|委外|全部)$/i.test(afterLabel[1])) {
    return afterLabel[1].toUpperCase();
  }
  const generic = text.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  return generic ? generic[0].toUpperCase() : null;
}

export function splitMoldPartCode(value: string | null | undefined): { moldNo: string; partNo: string } | null {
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

export function extractPartProcessingProjectNo(content: string): string | null {
  const match = content.match(/(?:项目号|项目|project)\s*(?:是|为|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{1,48})/i);
  return match ? match[1].toUpperCase() : null;
}

export function extractPartNoFromText(content: string, moldNo?: string | null): string | null {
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

export function resolvePartProcessingQuery(content: string, context: SchedulingPageContext) {
  const fullCode = content.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*-P\d+[A-Za-z0-9_.-]*-[A-Za-z0-9][A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  const split = fullCode ? splitMoldPartCode(fullCode[0]) : null;
  const rawMoldNo = split?.moldNo ?? extractMoldNoFromText(content);
  const normalizedMold = splitMoldPartCode(rawMoldNo)?.moldNo ?? rawMoldNo;
  const partNo = split?.partNo ?? extractPartNoFromText(content, normalizedMold);
  return {
    moldNo: normalizedMold,
    partNo,
    projectNo: extractPartProcessingProjectNo(content) ?? context.project ?? "",
  };
}

export function extractSchedulingOrderFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])WO[A-Za-z0-9_.-]{4,}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

export function extractSchedulingMachineFromText(content: string): string | null {
  const text = content.trim();
  const afterLabel = text.match(/(?:机台|设备|资源)\s*(?:为|是|:|：)?\s*([A-Za-z][A-Za-z0-9_-]{1,24})/i);
  if (afterLabel) {
    return afterLabel[1].toUpperCase();
  }
  const beforeLabel = text.match(/(?<![A-Za-z0-9_.-])([A-Za-z][A-Za-z0-9_-]{1,24})\s*(?:机台|设备|资源)/i);
  if (beforeLabel) {
    return beforeLabel[1].toUpperCase();
  }
  return null;
}

export function schedulingPageContext(sessionState?: UnknownRecord): SchedulingPageContext {
  const context = getRecord(sessionState?.scheduling_context);
  if (!context) {
    return {};
  }
  return {
    order: getString(context.lastOrder) ?? getString(context.order),
    part: getString(context.lastPart) ?? getString(context.part),
    mold: getString(context.lastMold) ?? getString(context.mold),
    project: getString(context.project),
  };
}
