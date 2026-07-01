/**
 * 前端接口客户端，封装会话、消息、上传、认证、采购恢复和服务端事件流。
 */

import {
  clearAuthSession,
  type AuthResponse,
  type AuthUser,
} from "@/lib/auth";
import {
  AGENT_MESSAGE_TIMEOUT_MS,
  ApiError,
  agentProxyPath,
  authHeaders,
  requestJson,
} from "@/lib/apiTransport";

export { ApiError } from "@/lib/apiTransport";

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
export type DesignUploadBusinessType = "new_model" | "repair_model" | "change_model";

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

export type ProductionCostSheetPreviewColumn =
  | string
  | {
      key?: string | null;
      field?: string | null;
      prop?: string | null;
      name?: string | null;
      label?: string | null;
      title?: string | null;
      header?: string | null;
      [key: string]: unknown;
    };

export type ProductionCostSheetPreviewSheet = {
  name?: string | null;
  sheetName?: string | null;
  sheet_name?: string | null;
  rowCount?: number | string | null;
  row_count?: number | string | null;
  totalRows?: number | string | null;
  total_rows?: number | string | null;
  columnCount?: number | string | null;
  column_count?: number | string | null;
  totalColumns?: number | string | null;
  total_columns?: number | string | null;
  columns?: ProductionCostSheetPreviewColumn[] | null;
  rows?: unknown[] | null;
  previewRows?: unknown[] | null;
  preview_rows?: unknown[] | null;
  [key: string]: unknown;
};

export type ProductionCostSheetPreview = {
  fileName?: string | null;
  file_name?: string | null;
  originalFilename?: string | null;
  original_filename?: string | null;
  sheets?: ProductionCostSheetPreviewSheet[] | null;
  summary?: unknown;
  data?: unknown;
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
  finalConfirmedPrice?: number | null;
  deliveryDate?: string | null;
  promisedDeliveryDate?: string | null;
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
  erpProgress?: Record<string, unknown> | null;
  assignments?: ProcurementOrderAssignment[];
  quoteExpiresAt?: string | null;
  submittedAt?: string | null;
  closedAt?: string | null;
  closedReason?: string | null;
  createdAt?: string | null;
};

export type ProcurementExecutionItem = {
  itemKey: string;
  stage: string;
  stageLabel?: string | null;
  status?: string | null;
  statusLabel?: string | null;
  requestId?: number | string | null;
  requestNo?: string | null;
  groupId?: number | string | null;
  groupNo?: string | null;
  dispatchId?: number | string | null;
  orderId?: number | string | null;
  orderNo?: string | null;
  supplierId?: number | string | null;
  supplierName?: string | null;
  moldNo?: string | null;
  itemCount?: number | null;
  progress?: Record<string, unknown>;
  deadlineAt?: string | null;
  updatedAt?: string | null;
  actions?: string[];
};

export type ProcurementExecutionDetail = {
  found?: boolean;
  item?: ProcurementExecutionItem;
  requestDetails?: Record<string, unknown>[];
  splitGroups?: Record<string, unknown>[];
  groupDetails?: Record<string, unknown>[];
  candidateSuppliers?: Record<string, unknown>[];
  dispatches?: Record<string, unknown>[];
  messages?: Record<string, unknown>[];
  orderDetails?: Record<string, unknown>[];
  deliveries?: Record<string, unknown>[];
  inbounds?: Record<string, unknown>[];
  deliveryDetails?: Record<string, unknown>[];
  arrivalConfirms?: Record<string, unknown>[];
};

export type SupplierExecutionOrder = ProcurementOrderAssignment & {
  payload: ProcurementOrderAssignment["payload"] & {
    itemKey?: string;
    erpExecutionItem?: ProcurementExecutionItem;
    actions?: string[];
  };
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

export type BuyerProcurementTaskProjection = {
  task: BuyerProcurementTask;
  session: SessionResponse;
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

export type RoleNotificationClearResponse = {
  sessionId: string;
  roleNotifications: Record<string, unknown>[];
};

export type SidebarSessionSummary = {
  sessionId: string;
  title: string;
  roleResidentKey?: string | null;
  conversationKind?: "chat" | "todo" | "supplier_order" | string;
  hasUnread?: boolean | null;
  updatedAt?: string | null;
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
  promisedDeliveryDate?: string | null;
  deliveryDate?: string | null;
  finalConfirmedPrice?: number | null;
  linePrices?: SupplierOrderLinePriceInput[];
  remark?: string | null;
};

export type SupplierOrderLinePriceInput = {
  requestDetailId?: number | string | null;
  detailIndex?: number | null;
  materialNo?: string | null;
  materialName?: string | null;
  specification?: string | null;
  quantity?: number | string | null;
  quotedPrice?: number | null;
};

export type SupplierOrderExceptionInput = {
  exceptionType?: string;
  type?: string | null;
  partName?: string | null;
  reason?: string | null;
  requestedDeliveryDate?: string | null;
  extraDays?: number | null;
  severity?: string | null;
  level?: string | null;
  affectedMaterial?: string | null;
  affectedMaterialNo?: string | null;
  affectedQty?: number | string | null;
  unit?: string | null;
  orderNo?: string | null;
  requestNo?: string | null;
  supplierCode?: string | null;
  supplierName?: string | null;
  deliveryDate?: string | null;
  occurredAt?: string | null;
  expectedRecoveryAt?: string | null;
  remark?: string | null;
  [key: string]: unknown;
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
  materialNo?: string | null;
  materialName?: string | null;
  materialMark?: string | null;
  specification?: string | null;
  unit?: string | null;
  moldNo?: string | null;
  partNo?: string | null;
  partName?: string | null;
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

export type SupplierMoldQueryResult = {
  moldNo?: string | null;
  mold_no?: string | null;
  orders?: Record<string, unknown>[];
  deliveries?: Record<string, unknown>[];
  exceptions?: Record<string, unknown>[];
  [key: string]: unknown;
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

export type AgentTaskStatus =
  | "pending"
  | "in_progress"
  | "waiting_external"
  | "approved"
  | "rejected"
  | "done"
  | "cancelled";

export type AgentTask = {
  id: string;
  domain: string;
  task_type: string;
  source_system: string;
  source_biz_type: string | null;
  source_biz_id: string | null;
  role_key: string;
  assignee_user_id: string | null;
  assignee_partner_id: string | null;
  status: AgentTaskStatus;
  priority: number;
  title: string;
  summary: string | null;
  payload: Record<string, unknown>;
  version: number;
  correlation_id: string | null;
  due_at: string | null;
  created_at: string;
  updated_at: string;
};

export type AgentTaskEvent = {
  id: string;
  task_id: string;
  event_type: string;
  actor_role_key: string | null;
  actor_user_id: string | null;
  from_status: AgentTaskStatus | null;
  to_status: AgentTaskStatus | null;
  payload: Record<string, unknown>;
  correlation_id: string | null;
  created_at: string;
};

export type AgentTaskListOptions = {
  domain?: string | null;
  task_type?: string | null;
  status?: AgentTaskStatus | null;
  role_key?: string | null;
  source_biz_type?: string | null;
  source_biz_id?: string | null;
  limit?: number | null;
  offset?: number | null;
};

export type AgentTaskEventInput = {
  event_type: string;
  actor_role_key?: string | null;
  actor_user_id?: string | null;
  from_status?: AgentTaskStatus | null;
  to_status?: AgentTaskStatus | null;
  payload?: Record<string, unknown>;
  correlation_id?: string | null;
};

export type AgentTaskTransitionInput = {
  status: AgentTaskStatus;
  event_type?: string;
  expected_version?: number | null;
  actor_role_key?: string | null;
  actor_user_id?: string | null;
  payload?: Record<string, unknown>;
  correlation_id?: string | null;
};

export type WorkflowStatus = AgentTaskStatus | "failed";

export type WorkflowStepTransitionInput = {
  status: WorkflowStatus;
  output_payload?: Record<string, unknown>;
  error?: Record<string, unknown>;
  instance_status?: WorkflowStatus | null;
  current_step_key?: string | null;
};

export type WorkflowEvent = {
  id: string;
  workflow_instance_id: string;
  workflow_step_id: string | null;
  event_type: string;
  actor_role_key: string | null;
  actor_user_id: string | null;
  from_status: WorkflowStatus | null;
  to_status: WorkflowStatus | null;
  payload: Record<string, unknown>;
  correlation_id: string | null;
  created_at: string;
};

export type WorkflowEventInput = {
  event_type: string;
  workflow_step_id?: string | null;
  from_status?: WorkflowStatus | null;
  to_status?: WorkflowStatus | null;
  payload?: Record<string, unknown>;
  correlation_id?: string | null;
};

export type ProcurementTraceEvent = {
  id: string;
  trace_key: string;
  event_type: string;
  source: string;
  correlation_id: string | null;
  stage: string;
  status_label: string;
  responsible_role: string | null;
  blocker: string | null;
  next_action: string | null;
  actor_role_key: string | null;
  actor_user_id: string | null;
  request_no: string | null;
  order_no: string | null;
  part_no: string | null;
  mold_no: string | null;
  design_order_id: string | null;
  payload: Record<string, unknown>;
  visible_roles: string[];
  unread_roles: string[];
  occurred_at: string;
  created_at: string;
};

export type ProcurementTrace = {
  trace_key: string;
  current_stage: string;
  current_status_label: string;
  responsible_role: string | null;
  blocker: string | null;
  next_action: string | null;
  unread_count: number;
  identifiers: {
    requestNo?: string | null;
    orderNo?: string | null;
    partNo?: string | null;
    moldNo?: string | null;
    designOrderId?: string | null;
  };
  events: ProcurementTraceEvent[];
};

export type ProcurementTraceSummary = {
  trace_count: number;
  unread_count: number;
  latest_occurred_at: string | null;
};

export type ProcurementTraceReadReceipt = {
  role_key?: string | null;
  cleared_count: number;
};

export type ProcurementTraceListOptions = {
  q?: string | null;
  role_key?: string | null;
  limit?: number | null;
};

export {
  appendAgentTaskEvent,
  appendWorkflowEvent,
  getAgentTask,
  listAgentTasks,
  listWorkflowEvents,
  transitionAgentTask,
  transitionWorkflowStep,
} from "@/platform/tasks/api";
export {
  getProcurementTraceSummary,
  listProcurementTraces,
  markProcurementTracesRead,
} from "@/modules/procurement/trace/api";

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
  schedulingContext?: Record<string, unknown> | null;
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

export async function ensureBuyerSupplierOrderSession(orderSupplierId: string): Promise<SessionResponse> {
  return requestJson<SessionResponse>(
    `/api/procurement/supplier-orders/${encodeURIComponent(orderSupplierId)}/buyer-session`,
    {
      method: "POST",
      body: JSON.stringify({}),
    },
  );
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

export async function clearRoleNotifications(roleKey: string): Promise<RoleNotificationClearResponse> {
  return requestJson<RoleNotificationClearResponse>(
    `/api/role-notifications/${encodeURIComponent(roleKey)}/clear`,
    { method: "POST" },
  );
}

export async function listSidebarSessionSummaries(roleKey: string): Promise<SidebarSessionSummary[]> {
  return requestJson<SidebarSessionSummary[]>(
    `/api/sessions/sidebar-summaries/${encodeURIComponent(roleKey)}`,
    {
      method: "GET",
    },
  );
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
  displayContent?: string,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/messages`,
    {
      method: "POST",
      body: JSON.stringify({
        content,
        displayContent,
        attachments,
        activeRoleKey: activeRoleKey || undefined,
      }),
    },
    { timeoutMs: AGENT_MESSAGE_TIMEOUT_MS },
  );
}

function readCookie(name: string): string {
  if (typeof document === "undefined") {
    return "";
  }
  const prefix = `${name}=`;
  return document.cookie
    .split(";")
    .map((item) => item.trim())
    .find((item) => item.startsWith(prefix))
    ?.slice(prefix.length) ?? "";
}

async function requestEmbeddedSchedulingJson<T>(
  path: string,
  init: RequestInit = {},
  options: { timeoutMs?: number; fetchErrorMessage?: string } = {},
): Promise<T> {
  if (typeof window !== "undefined" && window.parent && window.parent !== window) {
    return requestEmbeddedSchedulingViaParent<T>(path, init, options);
  }
  const controller = new AbortController();
  const timer = window.setTimeout(
    () => controller.abort(new DOMException("Request timed out", "TimeoutError")),
    options.timeoutMs ?? 120_000,
  );
  const csrfToken = readCookie("csrftoken");
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  if (csrfToken) {
    headers.set("X-CSRFToken", csrfToken);
  }
  try {
    const response = await fetch(path, {
      ...init,
      headers,
      credentials: "include",
      signal: controller.signal,
    });
    if (!response.ok) {
      const body = await response.text();
      throw new ApiError(embeddedSchedulingErrorMessage(body, response.status), response.status);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new Error("内嵌排产接口请求超时。");
    }
    throw new Error(
      options.fetchErrorMessage ??
        (error instanceof Error ? error.message : "内嵌排产接口请求失败。"),
    );
  } finally {
    window.clearTimeout(timer);
  }
}

async function requestEmbeddedSchedulingViaParent<T>(
  path: string,
  init: RequestInit = {},
  options: { timeoutMs?: number; fetchErrorMessage?: string } = {},
): Promise<T> {
  const requestId =
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `scheduling:${Date.now()}:${Math.random().toString(36).slice(2)}`;
  const timeoutMs = options.timeoutMs ?? 120_000;
  const body = typeof init.body === "string" ? init.body : init.body ? String(init.body) : null;

  return new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => {
      window.removeEventListener("message", handleResponse);
      reject(new Error("management-system 内嵌排产请求超时。"));
    }, timeoutMs);

    function handleResponse(event: MessageEvent) {
      const payload = event.data;
      if (!payload || typeof payload !== "object") {
        return;
      }
      const response = payload as {
        type?: unknown;
        requestId?: unknown;
        ok?: unknown;
        status?: unknown;
        body?: unknown;
      };
      if (response.type !== "agent.schedulingResponse" || response.requestId !== requestId) {
        return;
      }
      window.clearTimeout(timer);
      window.removeEventListener("message", handleResponse);

      const responseBody = String(response.body ?? "");
      if (!response.ok) {
        const status = Number(response.status || 0);
        reject(new ApiError(embeddedSchedulingErrorMessage(responseBody, status), status));
        return;
      }
      try {
        resolve(JSON.parse(responseBody) as T);
      } catch (error) {
        reject(error instanceof Error ? error : new Error("内嵌排产接口响应不可解析。"));
      }
    }

    window.addEventListener("message", handleResponse);
    window.parent.postMessage(
      {
        type: "agent.schedulingRequest",
        requestId,
        path,
        method: init.method || "GET",
        body,
      },
      "*",
    );
  });
}

async function requestEmbeddedManagementViaParent<T>(
  path: string,
  init: RequestInit = {},
  options: { timeoutMs?: number; fetchErrorMessage?: string } = {},
): Promise<T> {
  const requestId =
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `management:${Date.now()}:${Math.random().toString(36).slice(2)}`;
  const timeoutMs = options.timeoutMs ?? 60_000;
  const body = typeof init.body === "string" ? init.body : init.body ? String(init.body) : null;

  return new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => {
      window.removeEventListener("message", handleResponse);
      reject(new Error("management-system 管理接口请求超时。"));
    }, timeoutMs);

    function handleResponse(event: MessageEvent) {
      const payload = event.data;
      if (!payload || typeof payload !== "object") {
        return;
      }
      const response = payload as {
        type?: unknown;
        requestId?: unknown;
        ok?: unknown;
        status?: unknown;
        body?: unknown;
      };
      if (response.type !== "agent.managementResponse" || response.requestId !== requestId) {
        return;
      }
      window.clearTimeout(timer);
      window.removeEventListener("message", handleResponse);

      const responseBody = String(response.body ?? "");
      if (!response.ok) {
        const status = Number(response.status || 0);
        reject(new ApiError(responseBody || `management-system 接口返回 ${status}`, status));
        return;
      }
      try {
        resolve(JSON.parse(responseBody) as T);
      } catch (error) {
        reject(error instanceof Error ? error : new Error("management-system 接口响应不可解析。"));
      }
    }

    window.addEventListener("message", handleResponse);
    window.parent.postMessage(
      {
        type: "agent.managementRequest",
        requestId,
        path,
        method: init.method || "GET",
        body,
      },
      "*",
    );
  });
}

async function requestEmbeddedManagementJson<T>(
  path: string,
  init: RequestInit = {},
  options: { timeoutMs?: number; fetchErrorMessage?: string } = {},
): Promise<T> {
  if (typeof window !== "undefined" && window.parent && window.parent !== window) {
    return requestEmbeddedManagementViaParent<T>(path, init, options);
  }
  throw new Error(options.fetchErrorMessage ?? "当前不在 management-system 内嵌会话中，无法调用管理接口。");
}

type EmbeddedSchedulingOrder = {
  name?: string | null;
  gongdan_id?: string | null;
  order?: string | null;
  mold_code?: string | null;
};

type EmbeddedSchedulingOrdersResponse = {
  orders?: EmbeddedSchedulingOrder[];
  data?: { orders?: EmbeddedSchedulingOrder[] };
};

type EmbeddedSchedulingOrderPartsResponse =
  | {
      parts?: unknown[];
      rows?: unknown[];
      items?: unknown[];
      data?:
        | {
            parts?: unknown[];
            rows?: unknown[];
            items?: unknown[];
          }
        | unknown[];
    }
  | unknown[];

export type EmbeddedSchedulingOrderPartRow = {
  sequence: number;
  partNo: string;
  partName: string;
  moldNo: string;
  quantity: string;
  status: string;
  operationCount: string;
};

type EmbeddedPreplanPreviewResponse = {
  session_id?: string | null;
  session?: {
    session_id?: string | null;
    order?: string | null;
    order_name?: string | null;
    schedule_mode?: string | null;
    expected_finish?: string | null;
    finish_time?: string | null;
    enddate?: string | null;
    summary?: Record<string, unknown> | null;
  };
  summary?: string | Record<string, unknown> | null;
  risk_summary?: Record<string, unknown> | null;
  recommendation?: Record<string, unknown> | null;
  machine_assignments?: unknown[];
  tasks?: unknown[];
  outsource_suggestions?: unknown[];
  data?: EmbeddedPreplanPreviewResponse;
};

export type EmbeddedPreplanDisplayRow = {
  sequence: string | number;
  order: string;
  mold: string;
  part: string;
  operation: string;
  process: string;
  faceDetail: string;
  resource: string;
  start: string;
  end: string;
  delay: string;
  latestMaterial: string;
  latestStart: string;
  outsource: string;
  risk: string;
};

export type EmbeddedOutsourceDisplayRow = {
  key: string;
  target: string;
  resource: string;
  window: string;
  windowStart: string;
  windowEnd: string;
  gain: string;
  delayBefore: string;
  delayAfter: string;
  reason: string;
};

export type EmbeddedOutsourceSupplierCandidate = {
  id: string | number;
  name: string;
  code: string;
  type: string;
};

export type EmbeddedPreplanRunResult = {
  requestedOrders: string[];
  successCount: number;
  failureCount: number;
  taskCount: number;
  outsourceOperationCount: number;
  outsourceSuggestionCount: number;
  lastSessionId: string | null;
  expectedFinish: string | null;
  earliestStart: string | null;
  latestMaterialTime: string | null;
  latestStartTime: string | null;
  riskLevel: string | null;
  delayedCount: number | null;
  unscheduledCount: number | null;
  recommendationMode: "backward" | "forward" | null;
  usedModes: Array<"backward" | "forward">;
  failures: Array<{ order: string; error: string }>;
  rows: EmbeddedPreplanDisplayRow[];
  resources: string[];
  outsourceRows: EmbeddedOutsourceDisplayRow[];
  outsourceSupplierCandidates: EmbeddedOutsourceSupplierCandidate[];
  outsourceSupplierError: string | null;
};

function embeddedOrderName(order: EmbeddedSchedulingOrder): string {
  return String(order.name ?? order.gongdan_id ?? order.order ?? "").trim();
}

function unwrapEmbeddedPreplanResponse(response: EmbeddedPreplanPreviewResponse): EmbeddedPreplanPreviewResponse {
  return response.data && typeof response.data === "object" ? response.data : response;
}

function embeddedRecordValue(record: Record<string, unknown>, keys: string[]): string | number | null {
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "string" && value.trim()) {
      return value;
    }
    if (typeof value === "number" && Number.isFinite(value)) {
      return value;
    }
  }
  return null;
}

function embeddedPartIdentity(rawPart: string, rawMold: string | null = null): { mold: string; part: string; raw: string } {
  const raw = rawPart.trim();
  const explicitMold = String(rawMold ?? "").trim();
  if (explicitMold && raw.startsWith(`${explicitMold}-`)) {
    return {
      mold: explicitMold,
      part: raw.slice(explicitMold.length + 1) || "-",
      raw,
    };
  }
  const prefixedMatch = raw.match(/^(M[A-Za-z0-9]+-[A-Za-z0-9]+)-(.+)$/);
  if (prefixedMatch) {
    return {
      mold: explicitMold || prefixedMatch[1],
      part: prefixedMatch[2],
      raw,
    };
  }
  return {
    mold: explicitMold || "-",
    part: raw || "-",
    raw: raw || "-",
  };
}

function stripEmbeddedPartPrefix(text: string, identity: { mold: string; part: string; raw: string }): string {
  let next = text.trim();
  [identity.raw, `${identity.mold}-${identity.part}`, identity.part].forEach((prefix) => {
    if (!prefix || prefix === "-") {
      return;
    }
    if (next === prefix) {
      next = "";
      return;
    }
    if (next.startsWith(prefix)) {
      next = next.slice(prefix.length).replace(/^[-/：:\s]+/, "").trim();
    }
  });
  return next || text.trim() || "-";
}

function embeddedJsonRecord(value: unknown): Record<string, unknown> | null {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>;
  }
  if (typeof value !== "string" || !value.trim()) {
    return null;
  }
  try {
    const parsed = JSON.parse(value) as unknown;
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? (parsed as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

function embeddedFaceDetail(record: Record<string, unknown>): string {
  const direct = embeddedStringValue(record, [
    "faceDetail",
    "face_detail",
    "face",
    "faceName",
    "face_name",
    "faceCode",
    "face_code",
    "surface",
    "surfaceName",
    "surface_name",
    "faceDetailName",
    "face_detail_name",
  ]);
  if (direct) {
    return direct;
  }
  const plan =
    embeddedJsonRecord(record.plan) || embeddedJsonRecord(record.plan_json) || embeddedJsonRecord(record.planJson);
  if (plan) {
    const faceCode = embeddedStringValue(plan, ["face_code", "faceCode"]);
    const faceName = embeddedStringValue(plan, ["face_name", "faceName"]);
    const merged = [faceCode, faceName].filter(Boolean).join(" ").trim();
    if (merged) {
      return merged;
    }
  }
  return "-";
}

function embeddedResourceValue(record: Record<string, unknown> | null | undefined): string | null {
  if (!record) {
    return null;
  }
  return embeddedStringValue(record, [
    "recommended_resource_id",
    "recommendedResourceId",
    "preview_resource",
    "previewResource",
    "planned_resource",
    "plannedResource",
    "assigned_resource",
    "assignedResource",
    "resource",
    "resource_name",
    "machine",
    "machine_name",
    "resource_id",
  ]);
}

function embeddedAssignmentKey(record: Record<string, unknown>, index: number): string {
  const direct = embeddedStringValue(record, [
    "operation_key",
    "operationKey",
    "task_key",
    "taskKey",
    "key",
    "id",
    "reference",
  ]);
  if (direct) {
    return direct.trim().toUpperCase();
  }
  return [
    embeddedStringValue(record, ["sequence", "operation_sequence", "seq", "index"]) ?? String(index + 1),
    embeddedStringValue(record, ["part_name", "part", "item", "item_id"]) ?? "",
    embeddedStringValue(record, ["operation", "operation_name", "process", "name", "task_name"]) ?? "",
    embeddedFaceDetail(record),
  ]
    .join("|")
    .trim()
    .toUpperCase();
}

function embeddedPreplanAssignmentForTask(
  taskRecord: Record<string, unknown>,
  index: number,
  assignments: Record<string, unknown>[],
): Record<string, unknown> | null {
  if (!assignments.length) {
    return null;
  }
  const taskKey = embeddedAssignmentKey(taskRecord, index);
  return (
    assignments.find((assignment, assignmentIndex) => embeddedAssignmentKey(assignment, assignmentIndex) === taskKey) ??
    assignments[index] ??
    null
  );
}

function embeddedPreplanTaskRow(
  task: unknown,
  order: string,
  index: number,
  assignment: Record<string, unknown> | null = null,
): EmbeddedPreplanDisplayRow | null {
  if (!task || typeof task !== "object" || Array.isArray(task)) {
    return null;
  }
  const record = task as Record<string, unknown>;
  const rawPart = String(embeddedRecordValue(record, ["part_name", "part", "item", "item_id"]) ?? "-");
  const rawMold = embeddedStringValue(record, ["mold_code", "mold", "mold_name", "project_code", "project"]);
  const identity = embeddedPartIdentity(rawPart, rawMold);
  const rawOperation = String(
    embeddedRecordValue(record, ["operation", "operation_name", "process", "name", "task_name"]) ?? "-",
  );
  const resource = embeddedResourceValue(record) ?? embeddedResourceValue(assignment) ?? (record.is_outsourced ? "委外" : "-");
  const isOutsourced = /委外|outsource/i.test(resource);
  return {
    sequence: embeddedRecordValue(record, ["sequence", "operation_sequence", "seq", "index"]) ?? index + 1,
    order,
    mold: identity.mold,
    part: identity.part,
    operation: stripEmbeddedPartPrefix(rawOperation, identity),
    process: String(embeddedRecordValue(record, ["process_type", "type", "operation_type"]) ?? "-"),
    faceDetail: embeddedFaceDetail(record),
    resource,
    start:
      String(embeddedRecordValue(record, ["start", "start_time", "startdate", "planned_start", "begin"]) ?? "-"),
    end: String(embeddedRecordValue(record, ["end", "end_time", "enddate", "planned_end", "finish"]) ?? "-"),
    delay: String(embeddedRecordValue(record, ["delay_hours", "recommended_delay_hours"]) ?? "-"),
    latestMaterial: String(embeddedRecordValue(record, ["latest_material_time"]) ?? "-"),
    latestStart: String(embeddedRecordValue(record, ["latest_start_time"]) ?? "-"),
    outsource: String(
      embeddedRecordValue(record, ["suggested_outsource_text", "outsource_reason", "recommended_resource_reason"]) ??
        (isOutsourced ? "已排到委外" : record.suggest_outsource ? "建议评估委外" : "-"),
    ),
    risk: String(embeddedRecordValue(record, ["risk", "risk_level", "riskLevel"]) ?? "-"),
  };
}

function embeddedIsOutsourcedRow(row: EmbeddedPreplanDisplayRow): boolean {
  return /委外|outsource/i.test(row.resource) || /已排到委外|建议评估委外|outsource/i.test(row.outsource);
}

function embeddedNumberValue(record: Record<string, unknown> | null | undefined, keys: string[]): number | null {
  if (!record) {
    return null;
  }
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "number" && Number.isFinite(value)) {
      return value;
    }
    if (typeof value === "string" && value.trim()) {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) {
        return parsed;
      }
    }
  }
  return null;
}

function embeddedStringValue(record: Record<string, unknown> | null | undefined, keys: string[]): string | null {
  if (!record) {
    return null;
  }
  const value = embeddedRecordValue(record, keys);
  return value === null ? null : String(value);
}

function embeddedOutsourceKey(parts: Array<string | number | null | undefined>): string {
  return parts
    .map((part) => String(part ?? "").trim())
    .filter(Boolean)
    .join("|")
    .replace(/\s+/g, "_");
}

function embeddedOutsourceRow(suggestion: unknown, index = 0): EmbeddedOutsourceDisplayRow | null {
  if (!suggestion || typeof suggestion !== "object" || Array.isArray(suggestion)) {
    return null;
  }
  const record = suggestion as Record<string, unknown>;
  const start = embeddedStringValue(record, ["target_start", "window_start", "startdate"]);
  const end = embeddedStringValue(record, ["target_end", "window_end", "enddate"]);
  const rawTarget =
    embeddedStringValue(record, ["target_name", "operation", "operation_name", "part_name", "target_code"]) ?? "-";
  const rawPart = embeddedStringValue(record, ["part_name", "part", "item", "item_id", "target_code"]) ?? rawTarget;
  const rawMold = embeddedStringValue(record, ["mold_code", "mold", "mold_name", "project_code", "project"]);
  const identity = embeddedPartIdentity(rawPart, rawMold);
  const operation = stripEmbeddedPartPrefix(rawTarget, identity);
  const target =
    [identity.mold, identity.part, operation].filter((item) => item && item !== "-").join(" / ") || rawTarget;
  return {
    key: embeddedOutsourceKey(["suggestion", target, start, end, index]),
    target,
    resource: embeddedResourceValue(record) ?? "-",
    window: start || end ? [start, end].filter(Boolean).join(" ~ ") : "-",
    windowStart: start ?? "-",
    windowEnd: end ?? "-",
    gain: embeddedStringValue(record, ["gain_vs_internal_hours", "gain_hours"]) ?? "-",
    delayBefore: embeddedStringValue(record, ["delay_hours_before", "recommended_delay_hours"]) ?? "-",
    delayAfter:
      embeddedStringValue(record, [
        "estimated_delay_hours_after_outsource",
        "estimatedDelayHoursAfterOutsource",
        "delay_hours_after_internal",
        "delayHoursAfterInternal",
      ]) ?? "-",
    reason: embeddedStringValue(record, ["reason", "summary", "outsource_reason"]) ?? "-",
  };
}

function embeddedListValue(record: Record<string, unknown> | null | undefined, keys: string[]): unknown[] {
  if (!record) {
    return [];
  }
  for (const key of keys) {
    const value = record[key];
    if (Array.isArray(value)) {
      return value;
    }
  }
  return [];
}

function embeddedOutsourceSuggestionList(
  data: EmbeddedPreplanPreviewResponse,
  riskSummary: Record<string, unknown>,
  recommendation: Record<string, unknown>,
): unknown[] {
  const keys = [
    "outsource_suggestions",
    "outsourceSuggestions",
    "outsourcing_suggestions",
    "outsourcingSuggestions",
    "suggestions",
    "items",
  ];
  const suggestions = [
    ...embeddedListValue(data as unknown as Record<string, unknown>, keys),
    ...embeddedListValue(riskSummary, keys),
    ...embeddedListValue(recommendation, keys),
  ];
  const seen = new Set<string>();
  return suggestions.filter((suggestion, index) => {
    if (!suggestion || typeof suggestion !== "object" || Array.isArray(suggestion)) {
      return true;
    }
    const record = suggestion as Record<string, unknown>;
    const key = embeddedOutsourceKey([
      embeddedStringValue(record, ["target_type", "targetType"]) ?? "suggest",
      embeddedStringValue(record, ["target_code", "targetCode", "target_name", "targetName"]) ?? index,
      embeddedStringValue(record, ["delay_hours_before", "delayHoursBefore"]) ?? "",
    ]);
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
}

function embeddedOutsourceRowFromTask(row: EmbeddedPreplanDisplayRow): EmbeddedOutsourceDisplayRow {
  const operation = row.process && row.process !== "-" ? row.process : row.operation;
  const target =
    [row.order, row.mold, row.part, operation, row.faceDetail].filter((item) => item && item !== "-").join(" / ") ||
    "-";
  return {
    key: embeddedOutsourceKey(["task", target, row.start, row.end]),
    target,
    resource: row.resource || "委外",
    window: row.start || row.end ? [row.start, row.end].filter((item) => item && item !== "-").join(" ~ ") : "-",
    windowStart: row.start || "-",
    windowEnd: row.end || "-",
    gain: "-",
    delayBefore: row.delay,
    delayAfter: row.delay,
    reason: row.outsource && row.outsource !== "-" ? row.outsource : "预排结果资源为委外",
  };
}

function embeddedExtremumTime(values: string[], mode: "min" | "max"): string | null {
  const candidates = values
    .map((value) => value.trim())
    .filter((value) => value && value !== "-")
    .map((value) => ({ value, time: Date.parse(value.replace(" ", "T")) }))
    .filter((item) => Number.isFinite(item.time));
  if (!candidates.length) {
    return null;
  }
  candidates.sort((left, right) => (mode === "min" ? left.time - right.time : right.time - left.time));
  return candidates[0]?.value ?? null;
}

async function fetchEmbeddedPreplanResult(sessionId: string): Promise<EmbeddedPreplanPreviewResponse | null> {
  if (!sessionId) {
    return null;
  }
  try {
    const response = await requestEmbeddedSchedulingJson<EmbeddedPreplanPreviewResponse>(
      `/scheduling/api/preplan/result/?session_id=${encodeURIComponent(sessionId)}`,
      { method: "GET" },
      { fetchErrorMessage: "加载内嵌预排产结果失败。" },
    );
    return unwrapEmbeddedPreplanResponse(response);
  } catch {
    return null;
  }
}

function embeddedSchedulingErrorMessage(body: string, status: number): string {
  if (/authentication required/i.test(body)) {
    return "management-system 内嵌排产服务未授权：请先在预排产工作台确认排产服务已登录。";
  }
  if (/^\s*<!doctype html/i.test(body) || /^\s*<html/i.test(body)) {
    return "management-system 内嵌排产接口返回了 HTML 页面，未返回 JSON 数据。";
  }
  let message = body || `HTTP ${status}`;
  try {
    const parsed = JSON.parse(body) as { detail?: unknown; error?: unknown; message?: unknown };
    message = String(parsed.error ?? parsed.detail ?? parsed.message ?? message);
  } catch {
    // Keep the original response text when it is not JSON.
  }
  return message;
}
export async function listEmbeddedSchedulingOrders(): Promise<string[]> {
  const response = await requestEmbeddedSchedulingJson<EmbeddedSchedulingOrdersResponse>(
    "/scheduling/api/order-scheduling/orders/",
    { method: "GET" },
    { fetchErrorMessage: "加载内嵌排产工单失败。" },
  );
  const orders = response.data?.orders ?? response.orders ?? [];
  return orders.map(embeddedOrderName).filter(Boolean);
}

function embeddedSchedulingOrderPartRows(response: EmbeddedSchedulingOrderPartsResponse): Record<string, unknown>[] {
  if (Array.isArray(response)) {
    return getRecordArray(response);
  }
  const root = getRecord(response) ?? {};
  if (Array.isArray(root.data)) {
    return getRecordArray(root.data);
  }
  const data = getRecord(root.data) ?? {};
  return (
    getRecordArray(root.parts).length
      ? getRecordArray(root.parts)
      : getRecordArray(root.rows).length
        ? getRecordArray(root.rows)
        : getRecordArray(root.items).length
          ? getRecordArray(root.items)
          : getRecordArray(data.parts).length
            ? getRecordArray(data.parts)
            : getRecordArray(data.rows).length
              ? getRecordArray(data.rows)
              : getRecordArray(data.items)
  );
}

function embeddedSchedulingOrderPartRow(row: Record<string, unknown>, index: number): EmbeddedSchedulingOrderPartRow {
  const operations = row.operations ?? row.operationList ?? row.operation_list ?? row.processes ?? row.processList;
  const operationCount =
    getNumberLike(row.operationCount ?? row.operation_count ?? row.processCount ?? row.process_count) ??
    (Array.isArray(operations) ? operations.length : null);
  return {
    sequence: index + 1,
    partNo:
      getString(row.partNo ?? row.part_no ?? row.part ?? row.partCode ?? row.part_code ?? row.itemCode ?? row.item_code ?? row.code) ??
      "-",
    partName: getString(row.partName ?? row.part_name ?? row.name ?? row.description ?? row.partDesc ?? row.part_desc) ?? "-",
    moldNo: getString(row.moldNo ?? row.mold_no ?? row.mold ?? row.moldCode ?? row.mold_code) ?? "-",
    quantity: getString(row.quantity ?? row.qty ?? row.count ?? row.num) ?? "-",
    status: getString(row.statusLabel ?? row.status_label ?? row.status ?? row.state) ?? "-",
    operationCount: operationCount === null ? "-" : String(operationCount),
  };
}

export async function listEmbeddedSchedulingOrderParts(order: string): Promise<EmbeddedSchedulingOrderPartRow[]> {
  const orderNo = order.trim();
  if (!orderNo) {
    return [];
  }
  const response = await requestEmbeddedSchedulingJson<EmbeddedSchedulingOrderPartsResponse>(
    `/scheduling/api/order-scheduling/parts/?order=${encodeURIComponent(orderNo)}`,
    { method: "GET" },
    { fetchErrorMessage: "加载内嵌排产工单零件失败。" },
  );
  return embeddedSchedulingOrderPartRows(response).map(embeddedSchedulingOrderPartRow);
}

type EmbeddedOutsourceSuppliersResponse = {
  rows?: unknown[];
  data?: { rows?: unknown[] };
};

export type ManagementMoldRow = {
  id: number;
  moldNo: string;
  moldName: string;
  projectNo: string;
};

export type ManagementWorkOrderRow = {
  id?: number | null;
  orderNo: string;
  moldNo: string;
  partNo: string;
  partName: string;
};

export type ManagementEntrustProjectRow = {
  id?: number | null;
  projectNo: string;
  projectName: string;
  moldNo: string;
};

export type ManagementEntrustProjectPartRow = {
  moldNo: string;
  partNo: string;
  partName: string;
};

export type EntrustScopeItem = {
  moldNo: string;
  partNo: string;
  partName: string;
};

export type ManagementEntrustOrderRow = {
  id?: number | null;
  orderNo: string;
  projectNo: string;
  supplierName: string;
  moldNo: string;
  partNo: string;
  partName: string;
  scopeItems: Array<{ moldNo: string; partNo: string; partName: string }>;
};

export type ManagementPartRow = {
  id?: number | null;
  partNo: string;
  partName: string;
  moldNo: string;
};

export type ManagementEquipmentRow = {
  id?: number | null;
  equipmentCode: string;
  equipmentName: string;
};

type ManagementMoldListResponse = {
  rows?: unknown[];
  data?: { rows?: unknown[] } | unknown[];
};

export type PartProcessingStatusResult = {
  moldNo: string;
  partNo: string;
  projectNo: string;
  part: Record<string, unknown> | null;
  summary: Record<string, unknown>;
  rows: Record<string, unknown>[];
};

type PartProcessingStatusResponse = {
  rows?: unknown[];
  records?: unknown[];
  operations?: unknown[];
  list?: unknown[];
  data?:
    | {
        rows?: unknown[];
        records?: unknown[];
        operations?: unknown[];
        list?: unknown[];
        moldNo?: unknown;
        mold_no?: unknown;
        partNo?: unknown;
        part_no?: unknown;
        projectNo?: unknown;
        project_no?: unknown;
        part?: Record<string, unknown> | null;
        query?: Record<string, unknown>;
        summary?: Record<string, unknown>;
      }
    | unknown[];
  moldNo?: unknown;
  mold_no?: unknown;
  partNo?: unknown;
  part_no?: unknown;
  projectNo?: unknown;
  project_no?: unknown;
};

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string") {
    const text = value.trim();
    if (!text) {
      return null;
    }
    const parsed = Number(text);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function getString(value: unknown): string | null {
  if (typeof value === "string") {
    const text = value.trim();
    return text || null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

function managementMoldRow(row: unknown): ManagementMoldRow | null {
  if (!row || typeof row !== "object" || Array.isArray(row)) {
    return null;
  }
  const record = row as Record<string, unknown>;
  const id = getNumberLike(record.id ?? record.moldId ?? record.mold_id);
  const moldNo = getString(record.moldNo ?? record.mold_no);
  if (!id || !moldNo) {
    return null;
  }
  return {
    id,
    moldNo,
    moldName: getString(record.moldName ?? record.mold_name) ?? "",
    projectNo: getString(record.projectNo ?? record.project_no) ?? "",
  };
}

function responseRows(response: ManagementMoldListResponse) {
  const dataRows = Array.isArray(response.data) ? response.data : response.data?.rows;
  return response.rows ?? dataRows ?? [];
}

function managementWorkOrderRow(row: unknown): ManagementWorkOrderRow | null {
  const record = getRecord(row);
  if (!record) return null;
  const orderNo = getString(record.orderNo ?? record.order_no ?? record.workOrderNo ?? record.work_order_no);
  if (!orderNo) return null;
  return {
    id: getNumberLike(record.id ?? record.workOrderId ?? record.work_order_id),
    orderNo,
    moldNo: getString(record.moldNo ?? record.mold_no) ?? "",
    partNo: getString(record.partNo ?? record.part_no ?? record.partId ?? record.part_id) ?? "",
    partName: getString(record.partName ?? record.part_name) ?? "",
  };
}

function managementEntrustProjectRow(row: unknown): ManagementEntrustProjectRow | null {
  const record = getRecord(row);
  if (!record) return null;
  const projectNo = getString(record.projectNo ?? record.project_no);
  if (!projectNo) return null;
  return {
    id: getNumberLike(record.id ?? record.projectId ?? record.project_id),
    projectNo,
    projectName: getString(record.name ?? record.projectName ?? record.project_name) ?? "",
    moldNo: getString(record.moldNo ?? record.mold_no ?? record.moldNos ?? record.mold_nos) ?? "",
  };
}

function managementEntrustOrderRow(row: unknown): ManagementEntrustOrderRow | null {
  const record = getRecord(row);
  if (!record) return null;
  const orderNo = getString(record.orderNo ?? record.order_no ?? record.outsourceOrderNo ?? record.outsource_order_no);
  if (!orderNo) return null;
  const scopeItems = getRecordArray(record.scopeItems ?? record.scope_items).map((item) => ({
    moldNo: getString(item.moldNo ?? item.mold_no ?? item.mold_code) ?? "",
    partNo: getString(item.partNo ?? item.part_no) ?? "",
    partName: getString(item.partName ?? item.part_name) ?? "",
  })).filter((item) => item.moldNo || item.partNo);
  if (!scopeItems.length) {
    const scopeJson = getRecordArray(record.scopeJson ?? record.scope_json);
    scopeJson.forEach((item) => {
      const moldNo = getString(item.moldNo ?? item.mold_no ?? item.mold_code) ?? "";
      const partNo = getString(item.partNo ?? item.part_no) ?? "";
      const partName = getString(item.partName ?? item.part_name) ?? "";
      if (moldNo || partNo) {
        scopeItems.push({ moldNo, partNo, partName });
      }
    });
  }
  return {
    id: getNumberLike(record.id ?? record.orderId ?? record.order_id),
    orderNo,
    projectNo: getString(record.projectNo ?? record.project_no) ?? "",
    supplierName: getString(record.supplierName ?? record.supplier_name) ?? "",
    moldNo: getString(record.moldNo ?? record.mold_no) ?? scopeItems[0]?.moldNo ?? "",
    partNo: getString(record.partNo ?? record.part_no) ?? scopeItems[0]?.partNo ?? "",
    partName: getString(record.partName ?? record.part_name) ?? scopeItems[0]?.partName ?? "",
    scopeItems,
  };
}

function managementPartRow(row: unknown): ManagementPartRow | null {
  const record = getRecord(row);
  if (!record) return null;
  const partNo = getString(record.partNo ?? record.part_no ?? record.partCode ?? record.part_code);
  if (!partNo) return null;
  return {
    id: getNumberLike(record.id ?? record.partId ?? record.part_id),
    partNo,
    partName: getString(record.partName ?? record.part_name ?? record.name) ?? "",
    moldNo: getString(record.moldNo ?? record.mold_no) ?? "",
  };
}

function managementEquipmentRow(row: unknown): ManagementEquipmentRow | null {
  const record = getRecord(row);
  if (!record) return null;
  const equipmentCode = getString(record.equipmentCode ?? record.equipment_code ?? record.code ?? record.name);
  if (!equipmentCode) return null;
  return {
    id: getNumberLike(record.id ?? record.equipmentId ?? record.equipment_id),
    equipmentCode,
    equipmentName: getString(record.equipmentName ?? record.equipment_name ?? record.description) ?? "",
  };
}

export async function listManagementMolds(input: { moldNo?: string; moldName?: string; pageSize?: number } = {}): Promise<ManagementMoldRow[]> {
  const params = new URLSearchParams();
  params.set("pageNum", "1");
  params.set("pageSize", String(input.pageSize ?? 10));
  if (input.moldNo?.trim()) {
    params.set("moldNo", input.moldNo.trim());
  }
  if (input.moldName?.trim()) {
    params.set("moldName", input.moldName.trim());
  }
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/system/mold/list?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询模具列表失败。" },
  );
  return responseRows(response).map((row) => managementMoldRow(row)).filter((row): row is ManagementMoldRow => Boolean(row));
}

export async function listManagementWorkOrders(input: { pageSize?: number; orderNo?: string; moldNo?: string } = {}): Promise<ManagementWorkOrderRow[]> {
  const params = new URLSearchParams();
  params.set("pageNum", "1");
  params.set("pageSize", String(input.pageSize ?? 80));
  if (input.orderNo?.trim()) params.set("orderNo", input.orderNo.trim());
  if (input.moldNo?.trim()) params.set("moldNo", input.moldNo.trim());
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/production/workOrder/list?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询工单候选失败。" },
  );
  return responseRows(response).map((row) => managementWorkOrderRow(row)).filter((row): row is ManagementWorkOrderRow => Boolean(row));
}

export async function listManagementParts(input: { pageSize?: number; moldId?: number | null; moldNo?: string } = {}): Promise<ManagementPartRow[]> {
  const params = new URLSearchParams();
  params.set("pageNum", "1");
  params.set("pageSize", String(input.pageSize ?? 80));
  if (input.moldId) params.set("moldId", String(input.moldId));
  if (input.moldNo?.trim()) params.set("moldNo", input.moldNo.trim());
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/system/part/list?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询零件候选失败。" },
  );
  return responseRows(response).map((row) => managementPartRow(row)).filter((row): row is ManagementPartRow => Boolean(row));
}

export async function listManagementEquipment(input: { pageSize?: number } = {}): Promise<ManagementEquipmentRow[]> {
  const params = new URLSearchParams();
  params.set("pageNum", "1");
  params.set("pageSize", String(input.pageSize ?? 80));
  params.set("status", "1");
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/system/equipment/list?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询设备资源候选失败。" },
  );
  return responseRows(response).map((row) => managementEquipmentRow(row)).filter((row): row is ManagementEquipmentRow => Boolean(row));
}

export async function launchManagementMoldOutsource(moldId: number): Promise<Record<string, unknown>> {
  return requestEmbeddedManagementJson<Record<string, unknown>>(
    `/system/mold/${encodeURIComponent(String(moldId))}/launch-mold-outsource`,
    { method: "POST" },
    { fetchErrorMessage: "发起整套模具委外失败。" },
  );
}

export async function submitManagementProductionException(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
  return requestEmbeddedManagementJson<Record<string, unknown>>(
    "/production/exception",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    { fetchErrorMessage: "异常上报失败。" },
  );
}

export async function listEntrustProjects(input: {
  pageSize?: number;
  projectNo?: string;
} = {}): Promise<ManagementEntrustProjectRow[]> {
  const params = new URLSearchParams();
  params.set("pageNum", "1");
  params.set("pageSize", String(input.pageSize ?? 80));
  if (input.projectNo?.trim()) {
    params.set("projectNo", input.projectNo.trim());
  }
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/entrust/project/list?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询委外项目失败。" },
  );
  return responseRows(response)
    .map((row) => managementEntrustProjectRow(row))
    .filter((row): row is ManagementEntrustProjectRow => Boolean(row));
}

export async function listEntrustOrders(input: {
  pageSize?: number;
  orderNo?: string;
  projectNo?: string;
} = {}): Promise<ManagementEntrustOrderRow[]> {
  const params = new URLSearchParams();
  params.set("pageNum", "1");
  params.set("pageSize", String(input.pageSize ?? 80));
  if (input.orderNo?.trim()) {
    params.set("orderNo", input.orderNo.trim());
  }
  if (input.projectNo?.trim()) {
    params.set("projectNo", input.projectNo.trim());
  }
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/entrust/inquiry/order/list?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询委外工单失败。" },
  );
  return responseRows(response)
    .map((row) => managementEntrustOrderRow(row))
    .filter((row): row is ManagementEntrustOrderRow => Boolean(row));
}

function managementEntrustProjectPartRow(row: unknown): ManagementEntrustProjectPartRow | null {
  const record = getRecord(row);
  if (!record) return null;
  const partNo = getString(record.partNo ?? record.part_no);
  if (!partNo) return null;
  return {
    moldNo: getString(record.moldNo ?? record.mold_no) ?? "",
    partNo,
    partName: getString(record.partName ?? record.part_name) ?? "",
  };
}

export async function listEntrustProjectParts(projectId: number): Promise<ManagementEntrustProjectPartRow[]> {
  const response = await requestEmbeddedManagementJson<ManagementMoldListResponse>(
    `/entrust/project/${projectId}/parts`,
    { method: "GET" },
    { fetchErrorMessage: "查询委外项目零件失败。" },
  );
  const rows = responseRows(response);
  const directRows = Array.isArray(response) ? response : [];
  const merged = rows.length > 0 ? rows : directRows;
  return merged
    .map((row) => managementEntrustProjectPartRow(row))
    .filter((row): row is ManagementEntrustProjectPartRow => Boolean(row));
}

export async function getPartProcessingStatus(input: {
  moldNo: string;
  partNo: string;
  projectNo?: string | null;
}): Promise<PartProcessingStatusResult> {
  const params = new URLSearchParams();
  params.set("moldNo", input.moldNo.trim());
  params.set("partNo", input.partNo.trim());
  if (input.projectNo?.trim()) {
    params.set("projectNo", input.projectNo.trim());
  }
  const response = await requestEmbeddedManagementJson<PartProcessingStatusResponse>(
    `/part-status/processing?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "查询零件加工情况失败。" },
  );
  const data = getRecord(response.data);
  const queryData = getRecord(data?.query);
  const directRows =
    getRecordArray(response.rows).length ? getRecordArray(response.rows)
    : getRecordArray(response.operations).length ? getRecordArray(response.operations)
    : getRecordArray(response.records).length ? getRecordArray(response.records)
    : getRecordArray(response.list).length ? getRecordArray(response.list)
    : [];
  const dataRows = Array.isArray(response.data)
    ? getRecordArray(response.data)
    : data
      ? getRecordArray(data.rows).length ? getRecordArray(data.rows)
        : getRecordArray(data.operations).length ? getRecordArray(data.operations)
          : getRecordArray(data.records).length ? getRecordArray(data.records)
            : getRecordArray(data.list)
      : [];
  return {
    moldNo:
      getString(response.moldNo ?? response.mold_no ?? data?.moldNo ?? data?.mold_no ?? queryData?.moldNo) ??
      input.moldNo.trim(),
    partNo:
      getString(response.partNo ?? response.part_no ?? data?.partNo ?? data?.part_no ?? queryData?.partNo) ??
      input.partNo.trim(),
    projectNo:
      getString(response.projectNo ?? response.project_no ?? data?.projectNo ?? data?.project_no ?? queryData?.projectNo) ??
      input.projectNo?.trim() ??
      "",
    part: getRecord(data?.part),
    summary: getRecord(data?.summary) ?? {},
    rows: directRows.length ? directRows : dataRows,
  };
}

function embeddedOutsourceSupplierCandidate(row: unknown): EmbeddedOutsourceSupplierCandidate | null {
  if (!row || typeof row !== "object" || Array.isArray(row)) {
    return null;
  }
  const record = row as Record<string, unknown>;
  const id = embeddedRecordValue(record, ["id", "supplier_id", "supplierId", "value"]);
  const name = embeddedStringValue(record, ["name", "supplier_name", "supplierName", "label", "partner_name"]);
  if (id === null || !name) {
    return null;
  }
  return {
    id,
    name,
    code: embeddedStringValue(record, ["code", "supplier_code", "supplierCode", "partner_code"]) ?? "",
    type: embeddedStringValue(record, ["type", "supplier_type", "supplierType", "partner_type"]) ?? "supplier",
  };
}

export async function listEmbeddedOutsourceSuppliers(input: {
  search?: string;
  limit?: number;
} = {}): Promise<EmbeddedOutsourceSupplierCandidate[]> {
  const params = new URLSearchParams();
  if (input.search?.trim()) {
    params.set("search", input.search.trim());
  }
  params.set("limit", String(input.limit ?? 100));
  const response = await requestEmbeddedSchedulingJson<EmbeddedOutsourceSuppliersResponse>(
    `/scheduling/api/machine-schedule/outsource-suppliers/?${params.toString()}`,
    { method: "GET" },
    { fetchErrorMessage: "加载内嵌排产委外候选供应商失败。" },
  );
  const rows = response.data?.rows ?? response.rows ?? [];
  return rows
    .map((row) => embeddedOutsourceSupplierCandidate(row))
    .filter((row): row is EmbeddedOutsourceSupplierCandidate => Boolean(row));
}

export async function runEmbeddedPreplanPreview(input: {
  orders?: string[];
  scheduleMode?: "backward" | "forward";
  materialStatus?: string;
} = {}): Promise<EmbeddedPreplanRunResult> {
  const requestedOrders = input.orders?.filter(Boolean).length
    ? input.orders.filter(Boolean)
    : await listEmbeddedSchedulingOrders();
  const failures: Array<{ order: string; error: string }> = [];
  let successCount = 0;
  let taskCount = 0;
  let outsourceOperationCount = 0;
  let outsourceSuggestionCount = 0;
  let lastSessionId: string | null = null;
  let expectedFinish: string | null = null;
  let earliestStart: string | null = null;
  let latestMaterialTime: string | null = null;
  let latestStartTime: string | null = null;
  let riskLevel: string | null = null;
  let delayedCount: number | null = null;
  let unscheduledCount: number | null = null;
  let recommendationMode: "backward" | "forward" | null = null;
  const usedModes: Array<"backward" | "forward"> = [];
  const rows: EmbeddedPreplanDisplayRow[] = [];
  const resources = new Set<string>();
  const outsourceRows: EmbeddedOutsourceDisplayRow[] = [];
  let outsourceSupplierCandidates: EmbeddedOutsourceSupplierCandidate[] = [];
  let outsourceSupplierError: string | null = null;
  const fallbackModes: Array<"backward" | "forward"> = input.scheduleMode
    ? [input.scheduleMode]
    : ["backward", "forward"];

  for (const order of requestedOrders) {
    let lastError = "预排产失败";
    let handled = false;
    for (const scheduleMode of fallbackModes) {
      if (handled) {
        break;
      }
      try {
        const response = await requestEmbeddedSchedulingJson<EmbeddedPreplanPreviewResponse>(
          "/scheduling/api/preplan/preview/",
          {
            method: "POST",
            body: JSON.stringify({
              order,
              scope_type: "order",
              part: null,
              schedule_mode: scheduleMode,
              material_status: input.materialStatus ?? "unknown",
              material_eta: null,
              material_arrival_at: null,
              schedule_start: null,
              solver_mode: "enhanced",
              enable_outsource_suggestion: true,
              respect_locked_operations: true,
              respect_now_boundary: true,
            }),
          },
          { fetchErrorMessage: "生成内嵌预排产方案失败。" },
        );
        const previewData = unwrapEmbeddedPreplanResponse(response);
        const previewSessionId = previewData.session_id ?? previewData.session?.session_id ?? null;
        const resultData = previewSessionId ? await fetchEmbeddedPreplanResult(String(previewSessionId)) : null;
        const data = resultData ?? previewData;
        const summary = typeof data.summary === "object" && data.summary !== null ? data.summary : {};
        const riskSummary = data.risk_summary ?? {};
        const recommendation = data.recommendation ?? (riskSummary.recommendation as Record<string, unknown> | undefined) ?? {};
        const sessionSummary =
          data.session?.summary && typeof data.session.summary === "object" ? data.session.summary : {};
        successCount += 1;
        const machineAssignments = Array.isArray(data.machine_assignments)
          ? data.machine_assignments.filter(
              (assignment): assignment is Record<string, unknown> =>
                Boolean(assignment && typeof assignment === "object" && !Array.isArray(assignment)),
            )
          : [];
        const taskRows = Array.isArray(data.tasks)
          ? data.tasks
              .map((task, index) => {
                const taskRecord =
                  task && typeof task === "object" && !Array.isArray(task) ? (task as Record<string, unknown>) : null;
                const assignment = taskRecord
                  ? embeddedPreplanAssignmentForTask(taskRecord, index, machineAssignments)
                  : machineAssignments[index] ?? null;
                return embeddedPreplanTaskRow(task, order, index, assignment);
              })
              .filter((row): row is EmbeddedPreplanDisplayRow => Boolean(row))
          : [];
        taskRows.forEach((row) => {
          if (row.resource && row.resource !== "-") {
            resources.add(row.resource);
          }
        });
        rows.push(...taskRows);
        taskCount += taskRows.length;
        const taskOutsourceRows = taskRows.filter(embeddedIsOutsourcedRow).map(embeddedOutsourceRowFromTask);
        outsourceOperationCount += taskOutsourceRows.length;
        const nextOutsourceRows = embeddedOutsourceSuggestionList(data, riskSummary, recommendation)
          .map((suggestion, index) => embeddedOutsourceRow(suggestion, index))
          .filter((row): row is EmbeddedOutsourceDisplayRow => Boolean(row));
        outsourceRows.push(...taskOutsourceRows, ...nextOutsourceRows);
        outsourceSuggestionCount += nextOutsourceRows.length;
        lastSessionId = data.session_id ?? data.session?.session_id ?? previewSessionId ?? lastSessionId;
        expectedFinish =
          embeddedStringValue(summary, ["expected_finish", "expectedFinish", "finish_time", "enddate"]) ??
          embeddedStringValue(riskSummary, ["expected_finish", "expectedFinish", "finish_time", "enddate"]) ??
          embeddedStringValue(sessionSummary, ["expected_finish", "expectedFinish", "finish_time", "enddate"]) ??
          data.session?.expected_finish ??
          data.session?.finish_time ??
          data.session?.enddate ??
          expectedFinish;
        latestMaterialTime =
          embeddedStringValue(riskSummary, ["latest_material_time"]) ??
          embeddedStringValue(recommendation, ["latest_material_time"]) ??
          latestMaterialTime;
        latestStartTime =
          embeddedStringValue(riskSummary, ["latest_start_time", "earliest_start_time"]) ??
          embeddedStringValue(recommendation, ["latest_start_time", "earliest_start_time"]) ??
          latestStartTime;
        riskLevel =
          embeddedStringValue(riskSummary, ["risk_level", "riskLevel"]) ??
          embeddedStringValue(summary, ["risk_level", "riskLevel"]) ??
          riskLevel;
        delayedCount =
          embeddedNumberValue(riskSummary, ["delayed_count", "delayedCount"]) ??
          embeddedNumberValue(summary, ["delayed_count", "delayedCount"]) ??
          delayedCount;
        unscheduledCount =
          embeddedNumberValue(riskSummary, ["unscheduled_count", "unscheduledCount"]) ??
          embeddedNumberValue(summary, ["unscheduled_count", "unscheduledCount"]) ??
          unscheduledCount;
        const recommendedMode = embeddedStringValue(recommendation, ["recommended_mode", "recommendedMode"]);
        if (recommendedMode === "backward" || recommendedMode === "forward") {
          recommendationMode = recommendedMode;
        }
        if (!usedModes.includes(scheduleMode)) {
          usedModes.push(scheduleMode);
        }
        handled = true;
      } catch (error) {
        lastError = error instanceof Error ? error.message : "预排产失败";
      }
    }
    if (!handled) {
      failures.push({ order, error: lastError });
    }
  }

  if (outsourceRows.length > 0) {
    try {
      outsourceSupplierCandidates = await listEmbeddedOutsourceSuppliers({ limit: 100 });
    } catch (error) {
      outsourceSupplierError = error instanceof Error ? error.message : "加载委外候选供应商失败。";
    }
  }

  return {
    requestedOrders,
    successCount,
    failureCount: failures.length,
    taskCount,
    outsourceOperationCount,
    outsourceSuggestionCount,
    lastSessionId,
    expectedFinish: expectedFinish ?? embeddedExtremumTime(rows.map((row) => row.end), "max"),
    earliestStart: earliestStart ?? embeddedExtremumTime(rows.map((row) => row.start), "min"),
    latestMaterialTime,
    latestStartTime,
    riskLevel,
    delayedCount,
    unscheduledCount,
    recommendationMode,
    usedModes,
    failures,
    rows,
    resources: Array.from(resources),
    outsourceRows,
    outsourceSupplierCandidates,
    outsourceSupplierError,
  };
}

export async function persistLocalSessionMessage(
  sessionId: string,
  input: {
    role: "user" | "assistant";
    content: string;
    meta?: string;
    id?: string;
    widgets?: unknown[];
    uiActions?: unknown[];
    interaction?: unknown;
  },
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
  businessType: DesignUploadBusinessType = "new_model",
): Promise<AgentMessageResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("sheetType", sheetType);
  formData.append("designOrderType", businessType === "new_model" ? "new_model" : "repair_other");
  formData.append("designOrderSubType", businessType === "new_model" ? "" : businessType);
  let response: Response;
  try {
    response = await fetch(agentProxyPath(`/api/sessions/${sessionId}/procurement/design-upload/parse`), {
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
    throw new Error(
      await responseErrorMessage(response, {
        apiLabel: "设计上传接口",
        sessionMissingMessage: "当前会话在后端不存在或已失效，请重新进入设计人员常驻会话后再上传。",
      }),
    );
  }
  return (await response.json()) as AgentMessageResponse;
}

export async function importProductionMoldZip(
  sessionId: string,
  file: File,
): Promise<MoldZipImportTask> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(agentProxyPath(`/api/sessions/${sessionId}/production/mold-zip/import`), {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  if (!response.ok) {
    throw new Error(
      await responseErrorMessage(response, {
        apiLabel: "模具 ZIP 导入接口",
        sessionMissingMessage: "当前会话在后端不存在或已失效，请重新进入排产人员常驻会话后再上传。",
      }),
    );
  }
  return (await response.json()) as MoldZipImportTask;
}

export async function previewProductionCostSheet(
  sessionId: string,
  file: File,
): Promise<ProductionCostSheetPreview> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(agentProxyPath(`/api/sessions/${sessionId}/production/cost-sheet/preview`), {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  if (!response.ok) {
    const body = await response.text();
    let message = body || `HTTP ${response.status}`;
    try {
      const parsed = JSON.parse(body) as { detail?: unknown; message?: unknown; msg?: unknown };
      message = String(parsed.detail ?? parsed.message ?? parsed.msg ?? message);
    } catch {
      // Keep the original backend response when it is not JSON.
    }
    throw new Error(`核算清单预览接口返回 ${response.status}：${message}`);
  }
  const payload = (await response.json()) as ({
    assistantMessage?: unknown;
    message?: unknown;
    messageId?: unknown;
    preview?: ProductionCostSheetPreview;
  } & ProductionCostSheetPreview);
  if (payload.preview && typeof payload.preview === "object") {
    return {
      ...payload.preview,
      assistantMessage: payload.assistantMessage,
      message: payload.message,
      messageId: payload.messageId,
    };
  }
  return payload as ProductionCostSheetPreview;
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

export async function runSchedulingPreplan(
  sessionId: string,
  input: Record<string, unknown>,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/scheduling/actions`,
    {
      method: "POST",
      body: JSON.stringify({ ...input, actionType: "scheduling.preplan.preview" }),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "预排产方案生成请求失败，请稍后重试。",
    },
  );
}

export type SchedulingInteractionPayload = Record<string, unknown> & {
  actionType?: string | null;
  idempotencyKey?: string | null;
  idempotency_key?: string | null;
};

export async function submitSchedulingInteraction(
  sessionId: string,
  input: SchedulingInteractionPayload,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/scheduling/actions`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "排产交互提交请求失败，请稍后重试。",
    },
  );
}

async function responseErrorMessage(
  response: Response,
  options: {
    apiLabel: string;
    sessionMissingMessage: string;
  },
) {
  const body = await response.text();
  let message = body || `HTTP ${response.status}`;
  try {
    const parsed = JSON.parse(body) as { detail?: unknown; message?: unknown; msg?: unknown };
    message = String(parsed.detail ?? parsed.message ?? parsed.msg ?? message);
  } catch {
    // 非 JSON 响应保留原文。
  }
  if (message === "SESSION_NOT_FOUND") {
    return options.sessionMissingMessage;
  }
  return `${options.apiLabel}返回 ${response.status}：${message}`;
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

export async function saveDesignOrderItemScrapDecision(
  sessionId: string,
  detailId: number | string,
  input: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/api/sessions/${sessionId}/procurement/design-order/item/${detailId}/scrap-decision`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      proxy: true,
      fetchErrorMessage: "保存闲置料决策失败，请刷新后重试。",
    },
  );
}

export async function saveDesignOrderDraftItemScrapDecision(
  sessionId: string,
  draftId: number | string,
  seq: number | string,
  input: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/api/sessions/${sessionId}/procurement/design-order/draft/${draftId}/item/${seq}/scrap-decision`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      proxy: true,
      fetchErrorMessage: "保存闲置料决策失败，请刷新后重试。",
    },
  );
}

export async function releaseDesignOrderItemScrapDecision(
  sessionId: string,
  detailId: number | string,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/api/sessions/${sessionId}/procurement/design-order/item/${detailId}/scrap-release`,
    {
      method: "POST",
    },
    {
      proxy: true,
      fetchErrorMessage: "释放闲置料失败，请刷新后重试。",
    },
  );
}

export async function releaseDesignOrderDraftItemScrapDecision(
  sessionId: string,
  draftId: number | string,
  seq: number | string,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/api/sessions/${sessionId}/procurement/design-order/draft/${draftId}/item/${seq}/scrap-release`,
    {
      method: "POST",
    },
    {
      proxy: true,
      fetchErrorMessage: "释放闲置料失败，请刷新后重试。",
    },
  );
}

export async function submitAccountPermissionApply(
  sessionId: string,
  input: Record<string, unknown>,
): Promise<AgentMessageResponse> {
  return requestJson<AgentMessageResponse>(
    `/api/sessions/${sessionId}/account-permission/apply`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "账户权限写入请求失败，请刷新页面后重试。",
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
  const orders = await requestJson<unknown>("/api/procurement/supplier-orders", {
    method: "GET",
  });
  if (!Array.isArray(orders)) {
    throw new Error("供应商订单接口响应格式不正确，请刷新页面后重试。");
  }
  return orders as ProcurementOrderAssignment[];
}

export async function listProcurementPurchaseOrders(): Promise<ProcurementPurchaseOrder[]> {
  return requestJson<ProcurementPurchaseOrder[]>("/api/procurement/purchase-orders", {
    method: "GET",
  });
}

export async function submitProcurementQuotesToErp(
  purchaseOrderId: string,
  body: Record<string, unknown> = {},
): Promise<ProcurementPurchaseOrder> {
  return requestJson<ProcurementPurchaseOrder>(
    `/api/procurement/purchase-orders/${purchaseOrderId}/submit-quotes`,
    {
      method: "POST",
      body: JSON.stringify(body),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "截单比价并下单请求失败，请刷新页面后重试。",
    },
  );
}

export async function submitProcurementPriceApprovalToErp(
  purchaseOrderId: string,
  body: Record<string, unknown> = {},
): Promise<ProcurementPurchaseOrder> {
  return requestJson<ProcurementPurchaseOrder>(
    `/api/procurement/purchase-orders/${purchaseOrderId}/price-approval`,
    {
      method: "POST",
      body: JSON.stringify(body),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "价格审批提交请求失败，请刷新页面后重试。",
    },
  );
}

export async function sendPurchaseDecisionInquiry(
  groupId: string | number,
  supplierId: string | number,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/purchase/decision/${encodeURIComponent(String(groupId))}/send-inquiry`,
    {
      method: "POST",
      body: JSON.stringify({ supplierId: Number(supplierId) }),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "发送询价失败，请刷新页面后重试。",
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

export async function publishBuyerProcurementRequestInquiry(
  requestId: string | number,
  input: PublishBuyerInquiryInput,
): Promise<PublishBuyerInquiryResult> {
  return requestJson<PublishBuyerInquiryResult>(
    `/api/procurement/split-requests/${encodeURIComponent(String(requestId))}/publish-inquiry`,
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

export async function refreshBuyerProcurementTaskSplitDetail(
  taskId: string,
): Promise<BuyerProcurementTaskProjection> {
  return requestJson<BuyerProcurementTaskProjection>(
    `/api/procurement/buyer-tasks/${taskId}/refresh-split-detail`,
    {
      method: "POST",
      body: JSON.stringify({}),
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      proxy: true,
      fetchErrorMessage: "刷新拆单分组失败，请刷新页面后重试。",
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
      fetchErrorMessage: "读取收货点失败，请刷新页面后重试。",
    },
  );
}

export async function markSupplierOrderTimeouts(
  timeoutMinutes = 30,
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

export async function querySupplierByMold(
  moldNo: string,
  pageSize = 50,
): Promise<SupplierMoldQueryResult> {
  const params = new URLSearchParams();
  params.set("moldNo", moldNo);
  params.set("pageSize", String(pageSize));
  return requestJson<SupplierMoldQueryResult>(
    `/api/procurement/supplier-query/by-mold?${params.toString()}`,
    {
      method: "GET",
    },
    {
      timeoutMs: AGENT_MESSAGE_TIMEOUT_MS,
      fetchErrorMessage: "供应商模号查询失败，请刷新页面后重试。",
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
