import type { InteractionOption, InteractionRequest } from "@/components/AiRichMessage";
import type {
  EntrustScopeItem,
  ManagementEntrustOrderRow,
  ManagementEntrustProjectRow,
} from "@/lib/api";
import {
  applyEntrustScopeDefaults,
  buildEntrustProjectScopeMap,
  entrustMoldLinkedValues,
  entrustMoldOptionGroups,
  entrustOrderInteractionOptions,
  entrustOrderLinkedValues,
  entrustOrderOptionGroupsByProject,
  entrustPartOptionGroups,
  entrustProjectInteractionOptions,
  entrustProjectLinkedValues,
  entrustScopeMoldOptionsFromItems,
  entrustScopePartOptionsFromItems,
  normalizeEntrustProjectKey,
  selectInteractionOptions,
} from "@/modules/platform/interactionOptions";

export type OutsourceExceptionReportOptionsData = {
  projects: ManagementEntrustProjectRow[];
  orders: ManagementEntrustOrderRow[];
  scopesByProject: Record<string, EntrustScopeItem[]>;
};

export type OutsourceExceptionReportSourceData = {
  projects: ManagementEntrustProjectRow[];
  orders: ManagementEntrustOrderRow[];
  projectPartsMap: Record<string, EntrustScopeItem[]>;
};

export function outsourceExceptionTypeOptions() {
  return [
    { label: "委外延期", value: "outsourcing_delay" },
    { label: "委外质量异常", value: "outsourcing_quality_issue" },
    { label: "委外单据异常", value: "outsourcing_issue" },
    { label: "其他异常", value: "other_issue" },
  ];
}

export function outsourceHandleTypeOptions() {
  return [
    { label: "人工跟进", value: "manual_followup" },
    { label: "自动排产", value: "auto_schedule" },
    { label: "生产工单重排", value: "work_order_reschedule" },
  ];
}

export function outsourceSourceModuleOptions() {
  return [
    { label: "委外订单", value: "委外订单" },
    { label: "委外供应商", value: "委外供应商" },
    { label: "委外回厂", value: "委外回厂" },
  ];
}

export function exceptionOptionLabel(
  options: Array<{ label?: string | null; value?: unknown }>,
  value: unknown,
) {
  const text = getString(value) ?? "";
  return options.find((item) => getString(item.value) === text)?.label ?? text ?? "-";
}

export function buildOutsourceExceptionReportQuery(
  content: string,
  context: Record<string, unknown>,
) {
  const projectNo = extractOutsourceProjectNoFromText(content) ?? getString(context.project) ?? "";
  const orderNo = extractOutsourceOrderNoFromText(content) ?? getString(context.order) ?? "";
  const moldNo = extractMoldNoFromText(content) ?? getString(context.mold) ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? getString(context.part) ?? "";
  const supplierName = extractOutsourceSupplierFromText(content) ?? getString(context.supplier) ?? "";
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

export function buildOutsourceExceptionReportOptionsData({
  projects,
  orders,
  projectPartsMap,
}: OutsourceExceptionReportSourceData): OutsourceExceptionReportOptionsData {
  return {
    projects,
    orders,
    scopesByProject: buildEntrustProjectScopeMap(projects, orders, projectPartsMap),
  };
}

export function buildOutsourceExceptionReportInteraction({
  query,
  optionsData,
  levelOptions,
  now = Date.now(),
}: {
  query: Record<string, unknown>;
  optionsData: OutsourceExceptionReportOptionsData;
  levelOptions: InteractionOption[];
  now?: number;
}): InteractionRequest {
  const { projects, orders, scopesByProject } = optionsData;
  const values = applyEntrustScopeDefaults(
    {
      ...query,
      projectNo: getString(query.projectNo) ?? "",
      relatedDocNo: getString(query.relatedDocNo) ?? "",
      moldNo: getString(query.moldNo) ?? "",
      partNo:
        getString(query.partNo) &&
        getString(query.partNo)?.toUpperCase() !== getString(query.projectNo)?.toUpperCase()
          ? getString(query.partNo)
          : "",
      affectedQty: getString(query.affectedQty) ?? "",
      unit: getString(query.unit) ?? "件",
      estHours: getString(query.estHours) ?? "",
      affectedResource: getString(query.affectedResource) ?? "",
      ownerDept: getString(query.ownerDept) ?? "委外",
    },
    orders,
    scopesByProject,
  );
  const projectKey = normalizeEntrustProjectKey(getString(values.projectNo));
  const activeScope = projectKey ? scopesByProject[projectKey] ?? [] : [];
  const projectOptions = entrustProjectInteractionOptions(projects);
  const orderOptions = entrustOrderInteractionOptions(orders);
  const moldLinkedValues = {
    ...entrustMoldLinkedValues(scopesByProject, projects),
  };
  return {
    id: `management-outsource-exception-report-open-${now}`,
    type: "form",
    actionType: "management.exception_report.submit",
    title: "确认委外异常上报",
    message:
      "已根据你的描述整理委外异常信息。可以在卡片里修改，确认无误后直接提交到委外异常管理。",
    riskLevel: "medium",
    submitLabel: "提交异常上报",
    schema: [
      {
        name: "type",
        label: "异常类型",
        type: "select",
        required: true,
        options: outsourceExceptionTypeOptions(),
      },
      {
        name: "level",
        label: "严重程度",
        type: "select",
        required: true,
        options: levelOptions,
      },
      {
        name: "projectNo",
        label: "项目号",
        type: "select",
        options: selectInteractionOptions(projectOptions, values.projectNo, "请选择项目"),
        linkedValues: entrustProjectLinkedValues(projects, orders, scopesByProject),
      },
      {
        name: "relatedDocNo",
        label: "委外单号",
        type: "select",
        dependsOn: "projectNo",
        options: selectInteractionOptions(orderOptions, values.relatedDocNo, "请选择委外单"),
        optionGroups: entrustOrderOptionGroupsByProject(orders, values.relatedDocNo),
        linkedValues: entrustOrderLinkedValues(orders),
      },
      {
        name: "moldNo",
        label: "模具号",
        type: "select",
        dependsOnKeys: ["relatedDocNo", "projectNo"],
        options: selectInteractionOptions(
          entrustScopeMoldOptionsFromItems(activeScope),
          values.moldNo,
          "请选择模具",
        ),
        optionGroups: entrustMoldOptionGroups(orders, scopesByProject, projects, values.moldNo),
        linkedValues: moldLinkedValues,
      },
      {
        name: "partNo",
        label: "零件号",
        type: "select",
        dependsOnKeys: ["relatedDocNo", "projectNo"],
        options: selectInteractionOptions(
          entrustScopePartOptionsFromItems(activeScope, getString(values.moldNo)),
          values.partNo,
          "请选择零件",
        ),
        optionGroups: entrustPartOptionGroups(
          orders,
          scopesByProject,
          projects,
          values.partNo,
          getString(values.moldNo),
        ),
      },
      {
        name: "affectedQty",
        label: "影响数量",
        type: "text",
      },
      {
        name: "unit",
        label: "单位",
        type: "text",
      },
      {
        name: "affectedResource",
        label: "影响范围",
        type: "text",
      },
      {
        name: "handleType",
        label: "处理方式",
        type: "select",
        options: outsourceHandleTypeOptions(),
      },
      {
        name: "estHours",
        label: "预估工时",
        type: "text",
      },
      {
        name: "sourceModule",
        label: "来源模块",
        type: "select",
        options: outsourceSourceModuleOptions(),
      },
      { name: "description", label: "异常描述", type: "textarea", required: true },
    ],
    values,
  };
}

export function buildOutsourceExceptionPayload(values: Record<string, unknown>) {
  const merged = { ...values };
  const type = getString(merged.type) ?? "other_issue";
  const description = getString(merged.description);
  const projectNo = getString(merged.projectNo);
  const relatedDocNo = getString(merged.relatedDocNo);
  const moldNo = getString(merged.moldNo);
  const partNo = getString(merged.partNo);
  const payload: Record<string, unknown> = {
    sourceType: "outsourcing",
    sourceModule: getString(merged.sourceModule) ?? "委外订单",
    type,
    level: getString(merged.level) ?? "normal",
    handleType: getString(merged.handleType) ?? "manual_followup",
    projectNo,
    moldNo,
    relatedDocType: getString(merged.relatedDocType) ?? "outsourcing_order",
    relatedDocNo,
    partId: partNo,
    partNo,
    objectType: partNo ? "part" : undefined,
    objectNo: partNo ?? moldNo ?? relatedDocNo ?? projectNo,
    affectedQty: exceptionNumberValue(merged.affectedQty),
    unit: getString(merged.unit) ?? "件",
    affectedResource: getString(merged.affectedResource),
    ownerDept: getString(merged.ownerDept) ?? "委外",
    ownerUser: getString(merged.ownerUser),
    description,
    estHours: exceptionNumberValue(merged.estHours),
    needRepair: 0,
    needRemold: 0,
    needPlan: 0,
  };
  stripEmptyFields(payload);
  return { payload, type, description, projectNo, relatedDocNo, moldNo, partNo };
}

function exceptionNumberValue(value: unknown) {
  const text = getString(value);
  if (!text) {
    return undefined;
  }
  const number = Number(text);
  return Number.isFinite(number) ? number : undefined;
}

function inferExceptionLevel(content: string) {
  const text = content.trim();
  if (/紧急|严重|急|马上|立刻|停机|宕机/.test(text)) return "urgent";
  if (/重要|影响|卡住|阻塞|延期/.test(text)) return "important";
  return "normal";
}

function inferOutsourceExceptionType(content: string) {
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

function extractOutsourceOrderNoFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])EO-\d+[^\s，,。.?？]*(?![A-Za-z0-9_.-])/i);
  return match ? match[0] : null;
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
