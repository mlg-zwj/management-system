/**
 * 前端接口客户端，封装会话、消息、上传、认证、采购恢复和服务端事件流。
 */

import {
  clearAuthSession,
  readAuthToken,
  readErpHandoff,
  readErpToken,
  type AuthResponse,
  type AuthUser,
} from "@/lib/auth";

const DEFAULT_API_PORT = process.env.NEXT_PUBLIC_API_PORT ?? "19080";

function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_BASE) {
    return process.env.NEXT_PUBLIC_API_BASE;
  }
  if (typeof window !== "undefined" && window.location.hostname) {
    return `http://${window.location.hostname}:${DEFAULT_API_PORT}`;
  }
  return `http://127.0.0.1:${DEFAULT_API_PORT}`;
}

const API_BASE = getApiBase();

export type SessionResponse = {
  session_id: string;
  user_id: string;
  title: string | null;
  state: Record<string, unknown>;
};

export type DeleteSessionResponse = {
  session_id: string;
  workspace_deleted: boolean;
  session_deleted: boolean;
  workspace_cleanup_error?: string | null;
};

export type AgentMessageResponse = {
  session_id: string;
  decision: string;
  assistant_message: string;
  status: string;
};

export type AttachmentRef = {
  file_id?: string | null;
  relative_path?: string | null;
  original_filename?: string | null;
};

export type UploadedFileResponse = {
  file_id: string;
  original_filename: string;
  stored_filename: string;
  relative_path: string;
  size_bytes: number;
  content_type: string | null;
  effective_filename?: string | null;
  effective_relative_path?: string | null;
  upload_purpose?: string;
  file_role?: string;
  source_slot?: string | null;
  source_version?: number | null;
  replaces_file_id?: string | null;
  conversion?: Record<string, unknown> | null;
};

export type SessionFileSummary = UploadedFileResponse;
export type DesignUploadSheetType = "hardware" | "steel" | "mold_repair";

export type MoldZipImportTask = {
  taskId?: string | null;
  task_id?: string | null;
  moldId?: number | string | null;
  mold_id?: number | string | null;
  moldNo?: string | null;
  mold_no?: string | null;
  status?: string | null;
  currentStage?: string | null;
  current_stage?: string | null;
  currentPartNo?: string | null;
  current_part_no?: string | null;
  totalJsonFiles?: number | string | null;
  total_json_files?: number | string | null;
  skeletonCreatedCount?: number | string | null;
  skeleton_created_count?: number | string | null;
  processedPartCount?: number | string | null;
  processed_part_count?: number | string | null;
  successPartCount?: number | string | null;
  success_part_count?: number | string | null;
  failedPartCount?: number | string | null;
  failed_part_count?: number | string | null;
  errorSummary?: string | null;
  error_summary?: string | null;
  zipFileName?: string | null;
  zip_file_name?: string | null;
  [key: string]: unknown;
};

export type ProductionWorkOrderCandidateQuery = {
  moldNo?: string | null;
  partNo?: string | null;
  partName?: string | null;
};

export type ProductionWorkOrderCandidate = {
  partId?: number | string | null;
  part_id?: number | string | null;
  projectNo?: string | null;
  project_no?: string | null;
  partNo?: string | null;
  part_no?: string | null;
  partName?: string | null;
  part_name?: string | null;
  partQuantity?: number | string | null;
  part_quantity?: number | string | null;
  completedQuantity?: number | string | null;
  completed_quantity?: number | string | null;
  remainingQuantity?: number | string | null;
  remaining_quantity?: number | string | null;
  processId?: number | string | null;
  process_id?: number | string | null;
  processName?: string | null;
  process_name?: string | null;
  moldId?: number | string | null;
  mold_id?: number | string | null;
  moldNo?: string | null;
  mold_no?: string | null;
  moldName?: string | null;
  mold_name?: string | null;
  operationCount?: number | string | null;
  operation_count?: number | string | null;
  bomVersion?: string | null;
  bom_version?: string | null;
  bomCount?: number | string | null;
  bom_count?: number | string | null;
  shortageItemCount?: number | string | null;
  shortage_item_count?: number | string | null;
  ncProgramStatus?: string | null;
  nc_program_status?: string | null;
  ncProgramStatusLabel?: string | null;
  nc_program_status_label?: string | null;
  selectable?: boolean | number | string | null;
  blockCode?: string | null;
  block_code?: string | null;
  blockReason?: string | null;
  block_reason?: string | null;
  simulatedPlanQuantity?: number | string | null;
  simulated_plan_quantity?: number | string | null;
  simulatedBlockReason?: string | null;
  simulated_block_reason?: string | null;
  [key: string]: unknown;
};

export type ProductionWorkOrderGenerateResult = {
  generatedPartCount?: number | string | null;
  generated_part_count?: number | string | null;
  generatedWorkOrderCount?: number | string | null;
  generated_work_order_count?: number | string | null;
  partialGeneratedPartCount?: number | string | null;
  partial_generated_part_count?: number | string | null;
  skippedPartCount?: number | string | null;
  skipped_part_count?: number | string | null;
  generatedDetails?: Array<Record<string, unknown>>;
  generated_details?: Array<Record<string, unknown>>;
  skippedDetails?: Array<Record<string, unknown>>;
  skipped_details?: Array<Record<string, unknown>>;
  remoteSync?: Record<string, unknown> | null;
  remote_sync?: Record<string, unknown> | null;
  [key: string]: unknown;
};

export type ReceiveSiteAssignment = {
  targetGroupKey: string;
  receiveSiteId?: number | string | null;
  receiveSiteName?: string | null;
  receiveSiteType?: string | null;
  receiveAddressSnapshot?: string | null;
};

export type BuyerReceiveSiteOption = {
  receiveSiteId: number | string | null;
  receiveSiteName: string;
  receiveSiteType?: string | null;
  receiveAddressSnapshot?: string | null;
  siteCode?: string | null;
  siteTypeLabel?: string | null;
};

export type SupplierResponseInput = {
  groupId: number;
  supplierId?: number | null;
  supplierName?: string | null;
  accepted: boolean;
  deliveryDate?: string | null;
  deliveryDays?: number | null;
  finalConfirmedPrice?: number | null;
  remark?: string | null;
};

export type ProcurementSupplier = {
  id: string;
  externalSupplierId?: number | null;
  supplierCode: string;
  supplierName: string;
  category?: string | null;
  region?: string | null;
  contactName?: string | null;
  contactPhone?: string | null;
  supplierRank?: number | null;
  paymentTerms?: string | null;
  authUserId?: string | null;
  isActive: boolean;
  status: string;
  remark?: string | null;
};

export type ProcurementOrderAssignment = {
  id: string;
  purchaseOrderId: string;
  supplierId: string;
  supplierAuthUserId?: string | null;
  supplierCode: string;
  supplierName: string;
  priorityIndex?: number | null;
  status: string;
  payload: Record<string, unknown>;
  reply?: Record<string, unknown> | null;
  order?: Record<string, unknown> | null;
  publishedAt?: string | null;
  deadlineAt?: string | null;
  submittedAt?: string | null;
  repliedAt?: string | null;
  closedAt?: string | null;
  closedReason?: string | null;
};

export type ProcurementPurchaseOrder = {
  id: string;
  requestKey?: string | null;
  externalOrderId?: string | null;
  orderNo: string;
  requestNo?: string | null;
  orderType?: string | null;
  priceStatus?: string | null;
  businessStage?: string | null;
  status: string;
  payload: Record<string, unknown>;
  assignments?: ProcurementOrderAssignment[];
  quoteExpiresAt?: string | null;
  submittedAt?: string | null;
  closedAt?: string | null;
  closedReason?: string | null;
  createdAt?: string | null;
};

export type BuyerQuoteNotification = {
  id: string;
  buyerUserId?: string | null;
  purchaseOrderId: string;
  orderSupplierId: string;
  orderNo?: string | null;
  requestNo?: string | null;
  status?: string | null;
  supplierCode?: string | null;
  supplierName?: string | null;
  detailCount?: number | null;
  supplierCount?: number | null;
  quoteCount?: number | null;
  quotedAt?: string | null;
  quoteExpiresAt?: string | null;
  quoteResult?: Record<string, unknown> | null;
  order?: ProcurementPurchaseOrder | Record<string, unknown> | null;
};

export type BuyerProcurementTask = {
  id: string;
  status: string;
  source?: string | null;
  requestKey?: string | null;
  externalRequestId?: string | null;
  externalOrderId?: string | null;
  orderNo?: string | null;
  requestNo?: string | null;
  orderType?: string | null;
  priceStatus?: string | null;
  quoteTtlHours?: number | null;
  replyTimeoutMinutes?: number | null;
  details?: Record<string, unknown>[];
  candidateSuppliers?: Record<string, unknown>[];
  splitGroups?: Record<string, unknown>[];
  buyerUserId?: string | null;
  createdAt?: string | null;
  updatedAt?: string | null;
  publishedAt?: string | null;
  publishResult?: Record<string, unknown> | null;
  erpPayload?: Record<string, unknown> | null;
};

export type PublishBuyerInquiryInput = {
  groups: Record<string, unknown>[];
  quoteTtlHours?: number | null;
  replyTimeoutMinutes?: number | null;
};

export type BuyerTaskRoutePreview = {
  groupId?: number | string | null;
  groupNo?: string | null;
  routeStatus?: string | null;
  priceStatus?: string | null;
  routeReason?: string | null;
  recommendedSupplierId?: number | string | null;
  recommendedSupplierName?: string | null;
  suggestedPrice?: number | string | null;
  finalConfirmedPrice?: number | string | null;
  deliveryDate?: string | null;
  pricingMode?: string | null;
  shouldDispatchQuote?: boolean | null;
};

export type BuyerTaskAwardResult = {
  groupId?: number | string | null;
  groupNo?: string | null;
  supplierId?: number | string | null;
  supplierName?: string | null;
  finalConfirmedPrice?: number | string | null;
  order?: ProcurementPurchaseOrder | null;
  assignments?: ProcurementOrderAssignment[];
  erpAward?: Record<string, unknown> | null;
};

export type PublishBuyerInquiryResult = {
  task: BuyerProcurementTask;
  orders: ProcurementPurchaseOrder[];
  assignments: ProcurementOrderAssignment[];
  routePreviews?: BuyerTaskRoutePreview[];
  awards?: BuyerTaskAwardResult[];
  erpSplit?: Record<string, unknown> | null;
};

export type ErpContext = {
  scopeType: string;
  userId: string;
  userName: string;
  nickName?: string | null;
  roleKeys: string[];
  permissions: string[];
  partnerId?: string | null;
  partnerName?: string | null;
  dept: Record<string, unknown>;
  site: Record<string, unknown>;
  displayRole: string;
  availableRoleResidents: ErpRoleResident[];
};

export type RoleCapabilities = {
  designUpload?: boolean;
  approvalProfile?: "design_manager" | "purchase_manager" | string | null;
  buyerTasks?: boolean;
  warehouseQuery?: boolean;
  supplierOrders?: boolean;
  proactiveConversation?: boolean;
  workbenchLayout?: string;
  [key: string]: unknown;
};

export type AgentRoleProfile = {
  key: string;
  label: string;
  title: string;
  focus?: string;
  boundaries?: string[];
  workbenchLayout?: string;
  capabilities?: RoleCapabilities;
  allowedSkills?: string[];
  proactiveTopics?: string[];
  templateVersion?: string;
};

export type ErpRoleResident = {
  key: string;
  label: string;
  title: string;
  matchedRoleKeys: string[];
  matchedPermissions: string[];
  source: string;
  isPrimary: boolean;
  roleProfile?: AgentRoleProfile | null;
  capabilities?: RoleCapabilities;
  allowedSkills?: string[];
  proactiveTopics?: string[];
};

export type RoleQueueSummary = {
  roleKey: string;
  label: string;
  pendingCount: number;
  hasPending: boolean;
  items: Array<{
    id?: string | null;
    kind: string;
    title: string;
    subtitle?: string | null;
  }>;
};

export type ProcurementSupplierInput = {
  externalSupplierId?: number | null;
  supplierCode: string;
  supplierName: string;
  category?: string | null;
  region?: string | null;
  contactName?: string | null;
  contactPhone?: string | null;
  supplierRank?: number | null;
  paymentTerms?: string | null;
  authUserId?: string | null;
  isActive?: boolean;
  status?: string | null;
  remark?: string | null;
};

export type SupplierOrderReplyInput = {
  accepted: boolean;
  deliveryDate?: string | null;
  deliveryDays?: number | null;
  finalConfirmedPrice?: number | null;
  linePrices?: SupplierOrderLinePriceInput[];
  remark?: string | null;
};

export type SupplierOrderLinePriceInput = {
  detailIndex?: number | null;
  materialName?: string | null;
  specification?: string | null;
  quantity?: number | string | null;
  quotedPrice?: number | null;
};

export type SupplierOrderExceptionInput = {
  exceptionType?: string;
  partName?: string | null;
  reason: string;
  requestedDeliveryDate?: string | null;
  extraDays?: number | null;
};

export type SupplierShipmentOption = {
  orderId: number;
  orderNo?: string | null;
  orderDetailId: number;
  sourceDirectDeliveryId?: number | null;
  receiveMode?: string | null;
  receiveSiteId?: number | null;
  receiveSiteName?: string | null;
  receiveSiteType?: string | null;
  receiverPartnerId?: number | null;
  receiverPartnerName?: string | null;
  receiverAddress?: string | null;
  materialNo?: string | null;
  materialName?: string | null;
  materialMark?: string | null;
  specification?: string | null;
  unit?: string | null;
  moldNo?: string | null;
  partNo?: string | null;
  partName?: string | null;
  quantity?: number | null;
  deliveredQuantity?: number | null;
  returnedQuantity?: number | null;
  remainingQuantity?: number | null;
  latestExpectedDate?: string | null;
  expectedDate?: string | null;
};

export type SupplierShipmentDetailInput = {
  purchaseOrderDetailId: number;
  sourceDirectDeliveryId?: number | null;
  deliveryQty: number;
  receiveMode?: string | null;
  receiveSiteId?: number | null;
  receiveSiteName?: string | null;
  receiveSiteType?: string | null;
  receiverPartnerId?: number | null;
  receiverPartnerName?: string | null;
  receiverAddress?: string | null;
  remark?: string | null;
};

export type SupplierShipmentInput = {
  logisticsNo?: string | null;
  deliveryTime?: string | null;
  expectedArrivalTime?: string | null;
  receiveMode?: string | null;
  receiveSiteId?: number | null;
  receiveSiteName?: string | null;
  receiveSiteType?: string | null;
  receiverPartnerId?: number | null;
  receiverPartnerName?: string | null;
  receiverAddress?: string | null;
  remark?: string | null;
  detailList: SupplierShipmentDetailInput[];
};

export type SupplierShipmentOptionsResult = {
  order: ProcurementOrderAssignment;
  rows: SupplierShipmentOption[];
};

export type SupplierShipmentResult = {
  order: ProcurementOrderAssignment;
  erpResult: Record<string, unknown>;
};

export type StandardEvent = {
  type: string;
  seq: number;
  layer: "frontend" | "api" | "agent" | "llm" | "infra";
  trace_id: string | null;
  session_id: string;
  error_code: string | null;
  payload: Record<string, unknown>;
};

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function authHeaders(): Record<string, string> {
  const erpToken = readErpToken();
  if (erpToken) {
    return { "x-procurement-token": `Bearer ${erpToken}` };
  }
  const erpHandoff = readErpHandoff();
  if (erpHandoff) {
    return { "x-procurement-handoff": erpHandoff };
  }
  const token = readAuthToken();
  const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
  return headers;
}

function jsonHeaders(headers?: HeadersInit) {
  const nextHeaders = new Headers(headers);
  nextHeaders.set("content-type", "application/json");
  const erpToken = readErpToken();
  if (erpToken) {
    nextHeaders.set("x-procurement-token", `Bearer ${erpToken}`);
    nextHeaders.delete("Authorization");
    return nextHeaders;
  }
  const erpHandoff = readErpHandoff();
  if (erpHandoff) {
    nextHeaders.set("x-procurement-handoff", erpHandoff);
    nextHeaders.delete("Authorization");
    return nextHeaders;
  }
  const token = readAuthToken();
  if (token) {
    nextHeaders.set("Authorization", `Bearer ${token}`);
  }
  return nextHeaders;
}

const DEFAULT_JSON_TIMEOUT_MS = 12_000;
const AGENT_MESSAGE_TIMEOUT_MS = 120_000;

function agentProxyPath(path: string): string {
  const proxyPath = path.startsWith("/api/") ? path.slice("/api".length) : path;
  return `/api/procurement-agent${proxyPath}`;
}

async function requestJson<T>(
  path: string,
  init: RequestInit,
  options: { timeoutMs?: number; proxy?: boolean; fetchErrorMessage?: string } = {},
): Promise<T> {
  // 所有 JSON 请求统一处理认证注入、超时和 401 清理，
  // 避免页面组件重复实现传输策略。
  const controller = new AbortController();
  const timer = window.setTimeout(
    () => controller.abort(new DOMException("Request timed out", "TimeoutError")),
    options.timeoutMs ?? DEFAULT_JSON_TIMEOUT_MS,
  );
  try {
    const target = agentProxyPath(path);
    const response = await fetch(target, {
      ...init,
      headers: jsonHeaders(init.headers),
      signal: controller.signal,
    });
    if (!response.ok) {
      const body = await response.text();
      let message = body || `HTTP ${response.status}`;
      try {
        const parsed = JSON.parse(body) as { detail?: unknown; message?: unknown };
        message = String(parsed.detail ?? parsed.message ?? message);
      } catch {
        // 非 JSON 后端错误保留原始响应体，方便排查。
      }
      if (response.status === 401) {
        clearAuthSession();
      }
      throw new ApiError(message, response.status);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new Error("请求超时，请稍后重试。");
    }
    throw new Error(
      options.fetchErrorMessage ??
        (error instanceof Error ? error.message : "接口请求失败，请确认 Agent 后端正在运行。"),
    );
  } finally {
    window.clearTimeout(timer);
  }
}

export async function getSession(sessionId: string): Promise<SessionResponse> {
  return requestJson<SessionResponse>(`/api/sessions/${sessionId}`, {
    method: "GET",
  });
}

export async function deleteSession(sessionId: string): Promise<DeleteSessionResponse> {
  return requestJson<DeleteSessionResponse>(`/api/sessions/${sessionId}`, {
    method: "DELETE",
  });
}

function isSessionFileSummary(value: unknown): value is SessionFileSummary {
  if (!value || typeof value !== "object") {
    return false;
  }
  const record = value as Record<string, unknown>;
  return (
    typeof record.file_id === "string" &&
    typeof record.original_filename === "string" &&
    typeof record.stored_filename === "string" &&
    typeof record.relative_path === "string" &&
    typeof record.size_bytes === "number"
  );
}

export async function listSessionFiles(sessionId: string): Promise<SessionFileSummary[]> {
  const session = await getSession(sessionId);
  const uploadedFiles = session.state.uploaded_files;
  if (!Array.isArray(uploadedFiles)) {
    return [];
  }
  return uploadedFiles.filter(isSessionFileSummary);
}

export type CreateSessionOptions = {
  supplierOrderId?: string | null;
  roleContextKey?: string | null;
  roleContextLabel?: string | null;
  roleContextTitle?: string | null;
};

export async function createSession(
  title: string,
  options: CreateSessionOptions = {},
): Promise<SessionResponse> {
  return requestJson<SessionResponse>("/api/sessions", {
    method: "POST",
    body: JSON.stringify({ title, ...options }),
  });
}

export async function ensureSupplierResidentSession(): Promise<SessionResponse> {
  return requestJson<SessionResponse>("/api/sessions/supplier-resident", {
    method: "GET",
  });
}

export async function ensureBuyerResidentSession(): Promise<SessionResponse> {
  return requestJson<SessionResponse>("/api/sessions/buyer-resident", {
    method: "GET",
  });
}

export async function ensureRoleResidentSession(roleKey: string): Promise<SessionResponse> {
  return requestJson<SessionResponse>(`/api/sessions/role-resident/${roleKey}`, {
    method: "GET",
  });
}

export async function getRoleQueueSummary(roleKey: string): Promise<RoleQueueSummary> {
  return requestJson<RoleQueueSummary>(`/api/sessions/role-queue/${encodeURIComponent(roleKey)}`, {
    method: "GET",
  });
}

export async function updateSessionActiveRole(
  sessionId: string,
  input: {
    activeRoleKey: string;
    activeRoleLabel?: string | null;
    activeRoleTitle?: string | null;
  },
): Promise<SessionResponse> {
  return requestJson<SessionResponse>(`/api/sessions/${sessionId}/active-role`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export async function sendMessage(
  sessionId: string,
  content: string,
  attachments: AttachmentRef[] = [],
  activeRoleKey?: string | null,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/messages`,
    {
      method: "POST",
      body: JSON.stringify({ content, attachments, activeRoleKey: activeRoleKey || undefined }),
    },
    { timeoutMs: AGENT_MESSAGE_TIMEOUT_MS },
  );
}

export async function persistLocalSessionMessage(
  sessionId: string,
  input: { role: "user" | "assistant"; content: string; meta?: string; id?: string },
): Promise<StandardEvent> {
  return requestJson<StandardEvent>(`/api/sessions/${sessionId}/messages/local`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function uploadSessionFile(
  sessionId: string,
  file: File,
  purpose = "source",
): Promise<UploadedFileResponse> {
  // 文件上传使用表单数据，并且只附加认证头；
  // 分段边界必须由浏览器自行设置。
  const formData = new FormData();
  formData.append("file", file);
  formData.append("purpose", purpose);
  const response = await fetch(agentProxyPath(`/api/sessions/${sessionId}/files`), {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `HTTP ${response.status}`);
  }
  return (await response.json()) as UploadedFileResponse;
}

export async function parseProcurementDesignUpload(
  sessionId: string,
  file: File,
  sheetType: DesignUploadSheetType,
): Promise<AgentMessageResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("sheetType", sheetType);
  let response: Response;
  try {
    response = await fetch(`/api/procurement-agent/sessions/${sessionId}/procurement/design-upload/parse`, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
  } catch (error) {
    throw new Error(
      error instanceof TypeError
        ? "设计上传代理请求失败，请刷新 Agent 前端后重试。"
        : error instanceof Error
          ? error.message
          : "设计上传请求失败。",
    );
  }
  if (!response.ok) {
    throw new Error(await responseErrorMessage(response));
  }
  return (await response.json()) as AgentMessageResponse;
}

export async function importProductionMoldZip(
  sessionId: string,
  file: File,
): Promise<MoldZipImportTask> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`/api/procurement-agent/sessions/${sessionId}/production/mold-zip/import`, {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  if (!response.ok) {
    throw new Error(await responseErrorMessage(response));
  }
  return (await response.json()) as MoldZipImportTask;
}

export async function getProductionMoldZipImportTask(
  sessionId: string,
  taskId: string,
): Promise<MoldZipImportTask> {
  return requestJson<MoldZipImportTask>(
    `/api/sessions/${sessionId}/production/mold-zip/import-task/${encodeURIComponent(taskId)}`,
    { method: "GET" },
    {
      timeoutMs: 30_000,
      proxy: true,
      fetchErrorMessage: "模具 ZIP 导入进度读取失败，请稍后重试。",
    },
  );
}

export async function listProductionWorkOrderCandidates(
  sessionId: string,
  query: ProductionWorkOrderCandidateQuery = {},
): Promise<ProductionWorkOrderCandidate[]> {
  const params = new URLSearchParams();
  if (query.moldNo) {
    params.set("mold_no", query.moldNo);
  }
  if (query.partNo) {
    params.set("part_no", query.partNo);
  }
  if (query.partName) {
    params.set("part_name", query.partName);
  }
  const suffix = params.toString() ? `?${params.toString()}` : "";
  const response = await requestJson<{ data?: ProductionWorkOrderCandidate[] } | ProductionWorkOrderCandidate[]>(
    `/api/sessions/${sessionId}/production/work-orders/candidates${suffix}`,
    { method: "GET" },
    {
      timeoutMs: 30_000,
      proxy: true,
      fetchErrorMessage: "生产工单候选读取失败，请稍后重试。",
    },
  );
  if (Array.isArray(response)) {
    return response;
  }
  return Array.isArray(response.data) ? response.data : [];
}

export async function generateProductionWorkOrders(
  sessionId: string,
  payload: {
    partIds: number[];
    targets?: Array<Record<string, unknown>>;
    candidateQuery?: ProductionWorkOrderCandidateQuery;
  },
): Promise<ProductionWorkOrderGenerateResult> {
  return requestJson<ProductionWorkOrderGenerateResult>(
    `/api/sessions/${sessionId}/production/work-orders/generate`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    {
      timeoutMs: 120_000,
      proxy: true,
      fetchErrorMessage: "生产工单生成请求失败，请稍后重试。",
    },
  );
}

async function responseErrorMessage(response: Response) {
  const body = await response.text();
  let message = body || `HTTP ${response.status}`;
  try {
    const parsed = JSON.parse(body) as { detail?: unknown; message?: unknown; msg?: unknown };
    message = String(parsed.detail ?? parsed.message ?? parsed.msg ?? message);
  } catch {
    // 非 JSON 响应保留原文。
  }
  if (message === "SESSION_NOT_FOUND") {
    return "当前会话在后端不存在或已失效，请重新进入设计人员常驻会话后再上传。";
  }
  return `设计上传接口返回 ${response.status}：${message}`;
}

export async function submitProcurementReceiveSites(
  sessionId: string,
  assignments: ReceiveSiteAssignment[],
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/procurement/receive-sites`,
    {
      method: "POST",
      body: JSON.stringify({ assignments }),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "收货点提交请求失败，请刷新页面后重试。",
    },
  );
}

export async function submitProcurementSupplierResponse(
  sessionId: string,
  response: SupplierResponseInput,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/procurement/supplier-response`,
    {
      method: "POST",
      body: JSON.stringify(response),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "供应商回复提交请求失败，请刷新页面后重试。",
    },
  );
}

export async function confirmProcurementDesignImport(
  sessionId: string,
  input: Record<string, unknown>,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/procurement/design-import/confirm`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "设计采购申请提交请求失败，请刷新页面后重试。",
    },
  );
}

export async function bootstrapProcurementApproval(sessionId: string): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/procurement/approval/bootstrap`,
    {
      method: "POST",
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "审批待办读取请求失败，请刷新页面后重试。",
    },
  );
}

export async function openProcurementApprovalDetail(
  sessionId: string,
  input: Record<string, unknown>,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/procurement/approval/detail`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "审批详情请求失败，请刷新页面后重试。",
    },
  );
}

export async function submitProcurementApprovalAction(
  sessionId: string,
  input: Record<string, unknown>,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/procurement/approval/action`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "审批提交请求失败，请刷新页面后重试。",
    },
  );
}

export async function listProcurementSuppliers(): Promise<ProcurementSupplier[]> {
  return requestJson<ProcurementSupplier[]>("/api/procurement/suppliers", {
    method: "GET",
  });
}

export async function createProcurementSupplier(
  input: ProcurementSupplierInput,
): Promise<ProcurementSupplier> {
  return requestJson<ProcurementSupplier>("/api/procurement/suppliers", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function updateProcurementSupplier(
  supplierId: string,
  input: Partial<ProcurementSupplierInput>,
): Promise<ProcurementSupplier> {
  return requestJson<ProcurementSupplier>(`/api/procurement/suppliers/${supplierId}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export async function importProcurementSuppliers(file: File): Promise<Record<string, unknown>> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(agentProxyPath("/api/procurement/suppliers/import"), {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `HTTP ${response.status}`);
  }
  return (await response.json()) as Record<string, unknown>;
}

export async function listSupplierOrders(): Promise<ProcurementOrderAssignment[]> {
  return requestJson<ProcurementOrderAssignment[]>("/api/procurement/supplier-orders", {
    method: "GET",
  });
}

export async function listProcurementPurchaseOrders(): Promise<ProcurementPurchaseOrder[]> {
  return requestJson<ProcurementPurchaseOrder[]>("/api/procurement/purchase-orders", {
    method: "GET",
  });
}

export async function submitProcurementQuotesToErp(
  purchaseOrderId: string,
): Promise<ProcurementPurchaseOrder> {
  return requestJson<ProcurementPurchaseOrder>(
    `/api/procurement/purchase-orders/${purchaseOrderId}/submit-quotes`,
    {
      method: "POST",
      body: JSON.stringify({}),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "截单比价并下单请求失败，请刷新页面后重试。",
    },
  );
}

export async function publishBuyerProcurementTaskInquiry(
  taskId: string,
  input: PublishBuyerInquiryInput,
): Promise<PublishBuyerInquiryResult> {
  return requestJson<PublishBuyerInquiryResult>(
    `/api/procurement/buyer-tasks/${taskId}/publish-inquiry`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "采购员发布询价请求失败，请刷新页面后重试。",
    },
  );
}

export async function listBuyerTaskReceiveSites(): Promise<BuyerReceiveSiteOption[]> {
  return requestJson<BuyerReceiveSiteOption[]>(
    "/api/procurement/buyer-tasks/receive-sites",
    {
      method: "GET",
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "读取 ERP 收货点失败，请刷新页面后重试。",
    },
  );
}

export async function markSupplierOrderTimeouts(
  timeoutMinutes = 10,
): Promise<{ count: number; items: ProcurementOrderAssignment[] }> {
  return requestJson<{ count: number; items: ProcurementOrderAssignment[] }>(
    "/api/procurement/supplier-orders/mark-timeouts",
    {
      method: "POST",
      body: JSON.stringify({ timeoutMinutes }),
    },
  );
}

export async function replySupplierOrder(
  orderSupplierId: string,
  input: SupplierOrderReplyInput,
): Promise<ProcurementOrderAssignment> {
  return requestJson<ProcurementOrderAssignment>(
    `/api/procurement/supplier-orders/${orderSupplierId}/reply`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
  );
}

export async function reportSupplierOrderException(
  orderSupplierId: string,
  input: SupplierOrderExceptionInput,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/api/procurement/supplier-orders/${orderSupplierId}/exceptions`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
  );
}

export async function listSupplierShipmentOptions(
  orderSupplierId: string,
): Promise<SupplierShipmentOptionsResult> {
  return requestJson<SupplierShipmentOptionsResult>(
    `/api/procurement/supplier-orders/${orderSupplierId}/shipment-options`,
    {
      method: "GET",
    },
  );
}

export async function createSupplierShipment(
  orderSupplierId: string,
  input: SupplierShipmentInput,
): Promise<SupplierShipmentResult> {
  return requestJson<SupplierShipmentResult>(
    `/api/procurement/supplier-orders/${orderSupplierId}/shipments`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      fetchErrorMessage: "供应商发货登记失败，请刷新页面后重试。",
    },
  );
}

export async function registerUser(input: {
  username: string;
  phone: string;
  password: string;
}): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function loginUser(input: {
  identifier: string;
  password: string;
}): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function getErpContext(): Promise<ErpContext> {
  return requestJson<ErpContext>("/api/auth/erp-context", {
    method: "GET",
  });
}

export async function getCurrentUser(): Promise<AuthUser> {
  return requestJson<AuthUser>("/api/auth/me", {
    method: "GET",
  });
}

export async function listUsers(adminToken: string): Promise<AuthUser[]> {
  return requestJson<AuthUser[]>("/api/auth/users", {
    method: "GET",
    headers: {
      "x-admin-token": adminToken,
    },
  });
}

export async function updateUserStatus(
  userId: string,
  input: { is_active?: boolean; role?: "admin" | "buyer" | "supplier" | "user" },
  adminToken: string,
): Promise<AuthUser> {
  return requestJson<AuthUser>(`/api/auth/users/${userId}`, {
    method: "PATCH",
    headers: {
      "x-admin-token": adminToken,
    },
    body: JSON.stringify(input),
  });
}

export function eventSourceUrl(sessionId: string, lastSeq: number): string {
  return `${agentProxyPath(`/api/sessions/${sessionId}/events`)}?last_seq=${lastSeq}`;
}

type SessionEventStreamOptions = {
  lastSeq: number;
  signal: AbortSignal;
  onOpen?: () => void;
  onEvent: (event: StandardEvent) => void;
};

function decodeSseFrame(frame: string): StandardEvent | null {
  const data = frame
    .split("\n")
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.slice(5).trimStart())
    .join("\n");
  if (!data) {
    return null;
  }
  return JSON.parse(data) as StandardEvent;
}

export async function streamSessionEvents(
  sessionId: string,
  options: SessionEventStreamOptions,
): Promise<void> {
  // 原生事件源不能附加认证头，因此这里手动读取服务端事件，
  // 既保留令牌认证，也支持便于重连的最后序号。
  const response = await fetch(eventSourceUrl(sessionId, options.lastSeq), {
    method: "GET",
    headers: authHeaders(),
    signal: options.signal,
  });
  if (!response.ok) {
    const body = await response.text();
    if (response.status === 401) {
      clearAuthSession();
    }
    throw new ApiError(body || `HTTP ${response.status}`, response.status);
  }
  if (!response.body) {
    throw new ApiError("SSE response body is empty", 0);
  }

  options.onOpen?.();
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        break;
      }
      buffer += decoder.decode(value, { stream: true });
      buffer = buffer.replace(/\r\n/g, "\n");

      let separatorIndex = buffer.indexOf("\n\n");
      while (separatorIndex !== -1) {
        const frame = buffer.slice(0, separatorIndex);
        buffer = buffer.slice(separatorIndex + 2);
        const event = decodeSseFrame(frame);
        if (event) {
          options.onEvent(event);
        }
        separatorIndex = buffer.indexOf("\n\n");
      }
    }

    const finalFrame = buffer.trim();
    if (finalFrame) {
      const event = decodeSseFrame(finalFrame);
      if (event) {
        options.onEvent(event);
      }
    }
  } finally {
    reader.releaseLock();
  }
}

export async function getEventSnapshot(sessionId: string): Promise<StandardEvent[]> {
  return requestJson<StandardEvent[]>(`/api/sessions/${sessionId}/events/snapshot`, {
    method: "GET",
  });
}
