import type { ErpRoleResident, RoleCapabilities } from "@/lib/api";

export type ApprovalProfile = "design_manager" | "purchase_manager";

export type NormalizedRoleCapabilities = {
  designUpload: boolean;
  approvalProfile: ApprovalProfile | null;
  buyerTasks: boolean;
  outsourceManagement: boolean;
  warehouseQuery: boolean;
  partStatusQuery: boolean;
  accountPermissionQuery: boolean;
  supplierOrders: boolean;
  moldZipUpload: boolean;
  workOrderGeneration: boolean;
  proactiveConversation: boolean;
  workbenchLayout: string;
};

export type RoleWorkbenchLane = {
  key: string;
  title: string;
  summary: string;
};

export type RoleWorkbenchView = {
  layout: string;
  title: string;
  summary: string;
  lanes: RoleWorkbenchLane[];
  featureLabels: string[];
  primaryTaskLabel: string;
  conversationLabel: string;
  composerPlaceholder: string;
};

const DEFAULT_CAPABILITIES: NormalizedRoleCapabilities = {
  designUpload: false,
  approvalProfile: null,
  buyerTasks: false,
  outsourceManagement: false,
  warehouseQuery: false,
  partStatusQuery: false,
  accountPermissionQuery: false,
  supplierOrders: false,
  moldZipUpload: false,
  workOrderGeneration: false,
  proactiveConversation: false,
  workbenchLayout: "chat",
};

const FALLBACK_ROLE_CAPABILITIES: Record<string, Partial<NormalizedRoleCapabilities>> = {
  design_user: { designUpload: true, proactiveConversation: true, workbenchLayout: "design_intake" },
  designer: { designUpload: true, proactiveConversation: true, workbenchLayout: "design_intake" },
  design_staff: { designUpload: true, proactiveConversation: true, workbenchLayout: "design_intake" },
  design_manager: {
    approvalProfile: "design_manager",
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "approval_inbox",
  },
  design_approver: {
    approvalProfile: "design_manager",
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "approval_inbox",
  },
  design_supervisor: {
    approvalProfile: "design_manager",
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "approval_inbox",
  },
  purchase_manager: {
    approvalProfile: "purchase_manager",
    buyerTasks: true,
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "buyer_manager_board",
  },
  purchase_approver: {
    approvalProfile: "purchase_manager",
    buyerTasks: true,
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "buyer_manager_board",
  },
  purchase_supervisor: {
    approvalProfile: "purchase_manager",
    buyerTasks: true,
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "buyer_manager_board",
  },
  procurement_manager: {
    approvalProfile: "purchase_manager",
    buyerTasks: true,
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "buyer_manager_board",
  },
  entrust_purchase_manager: {
    approvalProfile: "purchase_manager",
    buyerTasks: true,
    warehouseQuery: true,
    partStatusQuery: true,
    accountPermissionQuery: true,
    proactiveConversation: true,
    workbenchLayout: "buyer_manager_board",
  },
  purchase_user: { buyerTasks: true, proactiveConversation: true, workbenchLayout: "buyer_task_board" },
  buyer: { buyerTasks: true, proactiveConversation: true, workbenchLayout: "buyer_task_board" },
  purchaser: { buyerTasks: true, proactiveConversation: true, workbenchLayout: "buyer_task_board" },
  purchase_staff: { buyerTasks: true, proactiveConversation: true, workbenchLayout: "buyer_task_board" },
  entrust_purchaser: { buyerTasks: true, proactiveConversation: true, workbenchLayout: "buyer_task_board" },
  entrust_purchase_user: { buyerTasks: true, proactiveConversation: true, workbenchLayout: "buyer_task_board" },
  outsource_manager: {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  "outsource-manager": {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  outsource_supervisor: {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  "outsource-supervisor": {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  production_outsource_manager: {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  "production-outsource-manager": {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  entrust_outsource_manager: {
    outsourceManagement: true,
    proactiveConversation: true,
    workbenchLayout: "outsource_management",
  },
  warehouse_user: { warehouseQuery: true, partStatusQuery: true, proactiveConversation: true, workbenchLayout: "warehouse_inventory" },
  warehouse: { warehouseQuery: true, partStatusQuery: true, proactiveConversation: true, workbenchLayout: "warehouse_inventory" },
  supplier: { supplierOrders: true, proactiveConversation: true, workbenchLayout: "supplier_order_board" },
  processor: { proactiveConversation: true, workbenchLayout: "processor_task_board" },
  quality_user: { proactiveConversation: true, workbenchLayout: "quality_inspection" },
  quality: { proactiveConversation: true, workbenchLayout: "quality_inspection" },
  production_planner: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  production_user: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  scheduling_user: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  scheduler: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  entrust_production_user: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  scheduling_planner: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  "scheduling-planner": {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
  planner: {
    moldZipUpload: true,
    workOrderGeneration: true,
    proactiveConversation: true,
    workbenchLayout: "planning_overview",
  },
};

const ROLE_LABELS: Record<string, string> = {
  buyer: "采购人员",
  purchase_user: "采购人员",
  purchaser: "采购人员",
  purchase_staff: "采购人员",
  entrust_purchaser: "采购人员",
  entrust_purchase_user: "采购人员",
  purchase_manager: "采购主管",
  purchase_approver: "采购主管",
  purchase_supervisor: "采购主管",
  procurement_manager: "采购主管",
  entrust_purchase_manager: "采购主管",
  outsource_manager: "委外主管",
  "outsource-manager": "委外主管",
  outsource_supervisor: "委外主管",
  "outsource-supervisor": "委外主管",
  production_outsource_manager: "委外主管",
  "production-outsource-manager": "委外主管",
  entrust_outsource_manager: "委外主管",
  design_user: "设计人员",
  design_manager: "设计主管",
  design_approver: "设计主管",
  warehouse: "仓库人员",
  warehouse_user: "仓库人员",
  supplier: "供应商",
  processor: "加工方",
  quality: "品质人员",
  quality_user: "品质人员",
  production_planner: "排产人员",
  production_user: "排产人员",
  scheduling_user: "排产人员",
  scheduler: "排产人员",
  entrust_production_user: "排产人员",
  scheduling_planner: "排产人员",
  "scheduling-planner": "排产人员",
  planner: "排产人员",
};

const SCHEDULING_CONVERSATION_ROLE_KEYS = new Set([
  "production_planner",
  "production-planner",
  "production_user",
  "production-user",
  "scheduling_user",
  "scheduling-user",
  "scheduler",
  "scheduling_planner",
  "scheduling-planner",
  "planner",
  "entrust_production_user",
]);

const OUTSOURCE_CONVERSATION_ROLE_KEYS = new Set([
  "outsource_manager",
  "outsource-manager",
  "outsource_supervisor",
  "outsource-supervisor",
  "production_outsource_manager",
  "production-outsource-manager",
  "entrust_outsource_manager",
]);

const WORKBENCH_LAYOUTS: Record<string, Omit<RoleWorkbenchView, "title" | "featureLabels">> = {
  chat: {
    layout: "chat",
    summary: "保留通用对话能力，按当前角色边界组织回复。",
    lanes: [
      { key: "conversation", title: "长期对话", summary: "保存历史和角色上下文。" },
      { key: "followup", title: "协同跟进", summary: "整理问题、风险和下一步。" },
    ],
    primaryTaskLabel: "打开待办工作台",
    conversationLabel: "新建长期对话",
    composerPlaceholder: "输入问题、跟进事项或需要整理的内容...",
  },
  design_intake: {
    layout: "design_intake",
    summary: "设计侧上传、解析和采购申请确认集中在这里。",
    lanes: [
      { key: "upload", title: "设计上传", summary: "上传五金/钢料料单并解析明细。" },
      { key: "import", title: "采购申请", summary: "确认解析结果后提交 ERP。" },
    ],
    primaryTaskLabel: "打开设计待办",
    conversationLabel: "新建设计对话",
    composerPlaceholder: "可直接上传五金/钢料料单，也可以补充设计说明...",
  },
  approval_inbox: {
    layout: "approval_inbox",
    summary: "审批待办、审批详情和处理意见按主管角色收口。",
    lanes: [
      { key: "inbox", title: "审批待办", summary: "读取当前角色可处理申请。" },
      { key: "decision", title: "审批处理", summary: "查看详情并提交通过或驳回。" },
    ],
    primaryTaskLabel: "打开审批待办",
    conversationLabel: "新建审批对话",
    composerPlaceholder: "可查询审批详情、整理风险或说明处理意见...",
  },
  buyer_task_board: {
    layout: "buyer_task_board",
    summary: "采购任务、固定分组地区确认、询价和报价跟进集中处理。",
    lanes: [
      { key: "intake", title: "采购任务", summary: "承接 ERP 审批后的采购任务。" },
      { key: "quote", title: "报价跟进", summary: "处理询价发布、报价和截单。" },
    ],
    primaryTaskLabel: "打开采购待办",
    conversationLabel: "新建采购对话",
    composerPlaceholder: "可查询采购订单、跟进供应商报价或整理异常...",
  },
  buyer_manager_board: {
    layout: "buyer_manager_board",
    summary: "采购任务、固定分组地区确认、询价报价、截单比价和采购审批集中处理。",
    lanes: [
      { key: "approval", title: "采购审批", summary: "读取审批待办、查看详情并提交结论。" },
      { key: "execution", title: "采购执行", summary: "跟进采购任务、报价和异常。" },
    ],
    primaryTaskLabel: "打开采购主管待办",
    conversationLabel: "新建采购主管对话",
    composerPlaceholder: "可处理采购审批、查询采购订单、跟进报价或整理异常...",
  },
  outsource_management: {
    layout: "outsource_management",
    summary: "委外项目决策、加工商匹配、工单和批次跟进集中处理。",
    lanes: [
      { key: "project", title: "委外项目", summary: "查看待决策项目和匹配结果。" },
      { key: "execution", title: "工单批次", summary: "跟进委外工单、批次和加工风险。" },
    ],
    primaryTaskLabel: "打开委外待办",
    conversationLabel: "新建委外对话",
    composerPlaceholder: "可查询委外项目、工单批次、加工商匹配或交付风险...",
  },
  supplier_order_board: {
    layout: "supplier_order_board",
    summary: "供应商报价、接单确认、发货和异常反馈按订单隔离。",
    lanes: [
      { key: "quote", title: "询价报价", summary: "填写报价，交期按订单要求执行。" },
      { key: "delivery", title: "接单交付", summary: "确认接单、发货或反馈异常。" },
    ],
    primaryTaskLabel: "打开供应商待办",
    conversationLabel: "新建订单咨询",
    composerPlaceholder: "选择订单后填写需要咨询的异常或交付问题...",
  },
  warehouse_inventory: {
    layout: "warehouse_inventory",
    summary: "库存查询、到货协同和入库异常聚合到仓库视角。",
    lanes: [
      { key: "inventory", title: "库存查询", summary: "查询模具、零件和可用库存。" },
      { key: "arrival", title: "到货协同", summary: "跟进入库、收货和异常。" },
    ],
    primaryTaskLabel: "打开仓库待办",
    conversationLabel: "新建仓库对话",
    composerPlaceholder: "可查询库存、到货状态或收货异常...",
  },
  planning_overview: {
    layout: "planning_overview",
    summary: "交期风险、产能冲突和排产协同按计划视角展示。",
    lanes: [
      { key: "schedule", title: "排产计划", summary: "跟进交期和产能安排。" },
      { key: "risk", title: "交期风险", summary: "汇总影响生产的采购异常。" },
    ],
    primaryTaskLabel: "打开排产待办",
    conversationLabel: "新建排产对话",
    composerPlaceholder: "可查询交期影响、产能冲突或生产需求...",
  },
  processor_task_board: {
    layout: "processor_task_board",
    summary: "加工任务、交付进度和外协异常按加工方视角处理。",
    lanes: [
      { key: "task", title: "加工任务", summary: "查看当前加工任务和要求。" },
      { key: "progress", title: "进度反馈", summary: "更新交付进度和异常。" },
    ],
    primaryTaskLabel: "打开加工待办",
    conversationLabel: "新建加工对话",
    composerPlaceholder: "可跟进加工任务、交期或异常反馈...",
  },
  quality_inspection: {
    layout: "quality_inspection",
    summary: "质检待办、验收结果和质量异常按品质视角展示。",
    lanes: [
      { key: "inspection", title: "质检待办", summary: "查看待检和验收事项。" },
      { key: "exception", title: "质量异常", summary: "整理异常、退回和复检。" },
    ],
    primaryTaskLabel: "打开品质待办",
    conversationLabel: "新建品质对话",
    composerPlaceholder: "可查询质检待办、验收结果或质量异常...",
  },
};

export function normalizeRoleResidentKey(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase().replace(/[^a-z0-9_-]/g, "") : "";
}

export function isSchedulingConversationRole(roleKey: unknown): boolean {
  const normalized = normalizeRoleResidentKey(roleKey);
  return normalized ? SCHEDULING_CONVERSATION_ROLE_KEYS.has(normalized) : false;
}

export function isOutsourceConversationRole(roleKey: unknown): boolean {
  const normalized = normalizeRoleResidentKey(roleKey);
  return normalized ? OUTSOURCE_CONVERSATION_ROLE_KEYS.has(normalized) : false;
}

function normalizeApprovalProfile(value: unknown): ApprovalProfile | null {
  return value === "design_manager" || value === "purchase_manager" ? value : null;
}

export function roleCapabilities(
  roleKey: string,
  source?: RoleCapabilities | null,
): NormalizedRoleCapabilities {
  const fallback = FALLBACK_ROLE_CAPABILITIES[normalizeRoleResidentKey(roleKey)] ?? {};
  const merged = { ...DEFAULT_CAPABILITIES, ...fallback };
  if (!source) {
    return merged;
  }
  return {
    ...merged,
    designUpload: typeof source.designUpload === "boolean" ? source.designUpload : merged.designUpload,
    approvalProfile:
      source.approvalProfile === undefined
        ? merged.approvalProfile
        : normalizeApprovalProfile(source.approvalProfile),
    buyerTasks: typeof source.buyerTasks === "boolean" ? source.buyerTasks : merged.buyerTasks,
    outsourceManagement:
      typeof source.outsourceManagement === "boolean"
        ? source.outsourceManagement
        : merged.outsourceManagement,
    warehouseQuery: typeof source.warehouseQuery === "boolean" ? source.warehouseQuery : merged.warehouseQuery,
    partStatusQuery:
      typeof source.partStatusQuery === "boolean" ? source.partStatusQuery : merged.partStatusQuery,
    accountPermissionQuery:
      typeof source.accountPermissionQuery === "boolean"
        ? source.accountPermissionQuery
        : merged.accountPermissionQuery,
    supplierOrders: typeof source.supplierOrders === "boolean" ? source.supplierOrders : merged.supplierOrders,
    moldZipUpload: typeof source.moldZipUpload === "boolean" ? source.moldZipUpload : merged.moldZipUpload,
    workOrderGeneration:
      typeof source.workOrderGeneration === "boolean"
        ? source.workOrderGeneration
        : merged.workOrderGeneration,
    proactiveConversation:
      typeof source.proactiveConversation === "boolean"
        ? source.proactiveConversation
        : merged.proactiveConversation,
    workbenchLayout:
      typeof source.workbenchLayout === "string" && source.workbenchLayout.trim()
        ? source.workbenchLayout
        : merged.workbenchLayout,
  };
}

export function residentCapabilities(role: ErpRoleResident | null | undefined) {
  return roleCapabilities(role?.key ?? "", role?.capabilities ?? role?.roleProfile?.capabilities ?? null);
}

export function roleFeatureLabels(capabilities: NormalizedRoleCapabilities) {
  const labels = [];
  if (capabilities.designUpload) {
    labels.push("设计上传");
  }
  if (capabilities.approvalProfile === "design_manager") {
    labels.push("设计审批");
  }
  if (capabilities.approvalProfile === "purchase_manager") {
    labels.push("采购审批");
  }
  if (capabilities.buyerTasks) {
    labels.push("采购任务");
  }
  if (capabilities.outsourceManagement) {
    labels.push("委外管理");
  }
  if (capabilities.warehouseQuery) {
    labels.push("库存查询");
  }
  if (capabilities.partStatusQuery) {
    labels.push("零件状态");
  }
  if (capabilities.accountPermissionQuery) {
    labels.push("权限诊断");
  }
  if (capabilities.supplierOrders) {
    labels.push("供应商订单");
  }
  if (capabilities.proactiveConversation) {
    labels.push("主动提醒");
  }
  return labels;
}

export function roleWorkbenchForRole(
  roleKey: string,
  capabilities: NormalizedRoleCapabilities,
  roleLabel?: string | null,
): RoleWorkbenchView {
  const layoutKey = capabilities.workbenchLayout || "chat";
  const layout = WORKBENCH_LAYOUTS[layoutKey] ?? WORKBENCH_LAYOUTS.chat;
  const label =
    roleLabel?.trim() ||
    ROLE_LABELS[normalizeRoleResidentKey(roleKey)] ||
    "当前角色";
  return {
    ...layout,
    title: `${label}工作台`,
    featureLabels: roleFeatureLabels(capabilities),
  };
}
