function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function inferExceptionLevel(content: string) {
  const text = content.trim();
  if (/紧急|严重|急|马上|立刻|停机|宕机/.test(text)) return "urgent";
  if (/重要|影响|卡住|阻塞|延期/.test(text)) return "important";
  return "normal";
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

function extractOutsourceProjectNoFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

function extractOutsourceSupplierFromText(content: string): string | null {
  const labeled = content.match(/(?:加工商|供应商|加工方)\s*(?:为|是|:|：)?\s*([^\s，,。.?？]{2,40})/);
  if (labeled?.[1]) {
    return labeled[1].trim();
  }
  return null;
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

export function extractProcurementOrderNoFromText(content: string): string | null {
  const labeled = content.match(/(?:采购单|采购订单|询价单|订单号|单号)\s*(?:为|是|:|：)?\s*((?:PG|PO)\d{6,})/i);
  if (labeled?.[1]) {
    return labeled[1].toUpperCase();
  }
  const match = content.match(/(?<![A-Za-z0-9_.-])(?:PG|PO)\d{6,}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

export function inferProcurementExceptionType(content: string) {
  const text = content.trim();
  if (/延期|延误|交期|逾期|没到货|未到货|没发货|未发货|来不及|晚了/.test(text)) {
    return "purchase_delay";
  }
  if (/报价|询价|比价|价格|涨价|不报价|未报价/.test(text)) {
    return "purchase_quote_issue";
  }
  if (/质量|不合格|错料|少料|数量不符|规格不符|发错/.test(text)) {
    return "purchase_quality_issue";
  }
  if (/供应商|接单|拒单|失联|不回复|未回复/.test(text)) {
    return "supplier_response_issue";
  }
  if (/缺料|物料短缺|材料不足|物料不够|料不够/.test(text)) {
    return "material_short";
  }
  return "purchase_issue";
}

export function procurementPageContext(sessionState?: Record<string, unknown>) {
  const context =
    getRecord(sessionState?.procurement_context) ??
    getRecord(sessionState?.purchase_context) ??
    getRecord(sessionState?.roleContext);
  if (!context) {
    return {};
  }
  return {
    order: getString(context.orderNo ?? context.order_no ?? context.purchaseOrderNo ?? context.purchase_order_no ?? context.order),
    request: getString(context.requestNo ?? context.request_no ?? context.request),
    project: getString(context.projectNo ?? context.project_no ?? context.project),
    mold: getString(context.moldNo ?? context.mold_no ?? context.mold),
    part: getString(context.partNo ?? context.part_no ?? context.part),
    supplier: getString(context.supplierName ?? context.supplier_name ?? context.supplier),
  };
}

export function buildProcurementExceptionReportQuery(
  content: string,
  context: ReturnType<typeof procurementPageContext>,
) {
  const orderNo = extractProcurementOrderNoFromText(content) ?? context.order ?? "";
  const requestNo = context.request ?? "";
  const moldNo = extractMoldNoFromText(content) ?? context.mold ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? context.part ?? "";
  const projectNo = extractOutsourceProjectNoFromText(content) ?? context.project ?? "";
  const supplierName = extractOutsourceSupplierFromText(content) ?? context.supplier ?? "";
  const affectedQty = extractExceptionAffectedQty(content);
  const estHours = extractExceptionEstHours(content);
  return {
    sourceType: "purchase",
    sourceModule: "采购执行",
    relatedDocType: orderNo ? "purchase_order" : "manual_record",
    type: inferProcurementExceptionType(content),
    level: inferExceptionLevel(content),
    handleType: "manual_followup",
    ownerDept: "采购",
    unit: "件",
    ...(orderNo ? { relatedDocNo: orderNo, purchaseOrderNo: orderNo } : {}),
    ...(requestNo ? { requestNo } : {}),
    ...(projectNo ? { projectNo } : {}),
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo, objectType: "part", objectNo: partNo } : {}),
    ...(supplierName ? { affectedResource: supplierName } : {}),
    ...(affectedQty ? { affectedQty } : {}),
    ...(estHours ? { estHours } : {}),
    description: content.trim() || "采购异常上报",
  };
}
