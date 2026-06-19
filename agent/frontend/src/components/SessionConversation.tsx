"use client";

/**
 * 会话完整聊天界面，包含文件上传、采购决策提示、用户/助手消息
 * 和实时工作流事件。
 */

import {
  Fragment,
  useCallback,
  FormEvent,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
} from "react";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowUp,
  Bot,
  Check,
  Loader2,
  Paperclip,
  UserRound,
  X,
} from "lucide-react";
import {
  AiRichMessage,
  type InteractionRequest,
  type InteractionSubmission,
  type InteractionState,
  type MessageWidget,
  type MessageMetrics,
  type UIAction,
} from "@/components/AiRichMessage";
import { procurementPageContext } from "@/modules/procurement/conversationIntent";
import {
  DesignUploadFilePreview,
  completedDesignImportIdempotencyKeys,
  designImportInteractionIdempotencyKey,
  designUploadPreviewForMessage,
  designUploadPreviewMap,
  normalizeDesignImportAssistantContent,
} from "@/modules/procurement/designUpload/DesignUploadPreview";
import {
  CurrentApprovalInboxPanel,
  approvalOpenPayload,
  compactApprovalMessages,
  currentApprovalInbox,
  isSilentApprovalDetailMessage,
  type ApprovalProfile,
  type ApprovalTodoRow,
} from "@/modules/procurement/approval/ProcurementApprovalConversation";
import { accountPermissionInteractionRequest } from "@/modules/account/permissionInteractionActions";
import {
  batchSchedulingIntent,
  embeddedOutsourceSuggestionIntent,
  embeddedPreplanIntent,
  exceptionReportIntent,
  extractMoldNoFromText,
  extractPartNoFromText,
  extractSchedulingMachineFromText,
  extractSchedulingOrderFromText,
  formalSchedulingIntent,
  moldWholeOutsourceIntent,
  outsourcePageContext,
  partProcessingStatusIntent,
  resolvePartProcessingQuery,
  schedulingOrderPartsIntent,
  schedulingOutsourceModalIntent,
  schedulingOutsourceScopeFromText,
  schedulingPageContext,
  schedulingRouteAdjustmentModalIntent,
} from "@/modules/scheduling/conversationIntent";
import {
  SUGGESTED_QUESTION_ACTION,
  extractSchedulingModeFromText,
  extractSchedulingOrdersFromText,
  mergeUiActionsWithSuggestions,
  schedulingSuggestedQuestionActions,
  schedulingViewIntent,
  uiActionPrompt,
} from "@/modules/scheduling/conversationActions";
import { schedulingConversationInteractionRequest } from "@/modules/scheduling/interactionActions";
import {
  buildEmbeddedPreplanInteraction,
  buildEmbeddedPreplanWidget,
  embeddedPreplanAnalysisMessage,
  formatPreplanFullMinute,
} from "@/modules/scheduling/embeddedPreplanPresentation";
import { buildPartProcessingWidget, buildSchedulingOrderPartsWidget } from "@/modules/scheduling/queryPresentation";
import { canUsePurchaseWorkbench } from "@/modules/procurement/workbench/access";
import {
  PurchaseWorkbenchConversationTimelineItemView,
  isPurchaseWorkbenchConversationTimelineItem,
  purchaseWorkbenchConversationTimelineItems,
} from "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline";
import { PurchaseWorkbenchSurface, PurchaseWorkbenchToggleButton } from "@/modules/procurement/workbench/PurchaseWorkbenchConversationRegion";
import {
  openProcurementExceptionReportCardAction,
  openSupplierOrderExceptionReportCardAction,
  submitProcurementExceptionReport,
  submitSupplierOrderExceptionReport,
} from "@/modules/procurement/exceptionReport/procurementExceptionReportActions";
import { latestReceiveSitePrompt } from "@/modules/procurement/receiveSite/receiveSitePromptModel";
import { ReceiveSiteActionPanel } from "@/modules/procurement/receiveSite/ReceiveSiteActionPanel";
import { procurementConversationInteractionRequest } from "@/modules/procurement/conversationInteractionActions";
import { usePurchaseWorkbenchConversationBridge } from "@/modules/procurement/workbench/usePurchaseWorkbenchConversationBridge";
import { SupplierInquiryResponsePanel } from "@/modules/supplier/SupplierInquiryResponsePanel";
import { SupplierOrderSessionPanel } from "@/modules/supplier/SupplierOrderSessionPanel";
import {
  buildTimelineItems,
  getSupplierOrderSession,
  getSupplierResidentOrderTimelineItems,
  isSupplierExceptionReportedStatus,
} from "@/modules/supplier/supplierOrderTimelineModel";
import { useSupplierInquiryResponse } from "@/modules/supplier/useSupplierInquiryResponse";
import {
  exceptionLevelOptions,
  openProductionExceptionReportCardAction,
  submitProductionExceptionReport,
} from "@/modules/production/exceptionReport/productionExceptionReportActions";
import { openOutsourceExceptionReportCardAction, submitOutsourceExceptionReport } from "@/modules/outsource/exceptionReport/outsourceExceptionReportActions";
import { executeMoldWholeOutsourceAction } from "@/modules/outsource/moldWholeOutsource/moldWholeOutsourceActions";
import { resolvePendingMoldWholeOutsourceFollowup } from "@/modules/outsource/moldWholeOutsource/moldWholeOutsourceConversation";
import {
  moldWholeOutsourceConfirmationInteraction,
} from "@/modules/outsource/moldWholeOutsource/moldWholeOutsourceModel";
import {
  CostSheetPreviewCard,
  CostSheetPreviewModal,
  costSheetPreviewForMessage,
  normalizeCostSheetPreview,
  withoutCostSheetPreviewWidgets,
  type CostSheetPreview,
} from "@/modules/production/costSheet/CostSheetPreview";
import { ProductionMoldZipImportCard, isMoldZipImportFinished } from "@/modules/production/moldZip/MoldZipImportProgress";
import { useProductionMoldZipImport } from "@/modules/production/session/useProductionMoldZipImport";
import {
  PRODUCTION_UPLOAD_TYPES,
  productionUploadAccept,
  productionUploadActionLabel,
  productionUploadValidationMessage,
  type ProductionUploadType,
} from "@/modules/production/upload/productionUploadTypes";
import {
  GeneratedWorkOrdersCard,
  ProductionWorkOrderGenerationCard,
  workOrderGenerateCount,
  workOrderGenerationIntentMode,
  workOrderNumbersFromResult,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import { useProductionWorkOrderGeneration } from "@/modules/production/workOrders/useProductionWorkOrderGeneration";
import { buildEventMessages } from "@/modules/platform/conversation/eventMessages";
import { interactionIdentity, submitConversationInteraction } from "@/modules/platform/conversation/interactionRouter";
import {
  ERP_PAGE_OPEN_ACTION,
  deriveErpNavigateFromSuggestedAction,
  requestErpNavigation,
  requestSchedulingView,
} from "@/modules/platform/conversation/erpBridge";
import {
  handleSessionConversationInteractionRequestSuccess,
  prepareSessionConversationInteractionValues,
  resolveSessionConversationLocalAction,
} from "@/components/sessionConversationInteractions";
import {
  useAgentNotifications,
  type AgentNotification,
} from "@/lib/useAgentNotifications";
import {
  sendMessage,
  bootstrapProcurementApproval,
  createSession,
  ensureRoleResidentSession,
  getPartProcessingStatus,
  listEmbeddedSchedulingOrderParts,
  ensureSupplierResidentSession,
  openProcurementApprovalDetail,
  parseProcurementDesignUpload,
  previewProductionCostSheet,
  persistLocalSessionMessage,
  runEmbeddedPreplanPreview,
  listProcurementSuppliers,
  submitProcurementReceiveSites,
  type AttachmentRef,
  type BuyerProcurementTask,
  type DesignUploadSheetType,
  type MoldZipImportTask,
  type ProcurementSupplier,
  type ProcurementOrderAssignment,
  type ProcurementPurchaseOrder,
  type ReceiveSiteAssignment,
  type StandardEvent,
} from "@/lib/api";
import { withEmbeddedErpParams } from "@/lib/auth";
import { t } from "@/lib/localization";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { useLocalSettings } from "@/lib/useLocalSettings";
import {
  isOutsourceConversationRole,
  isSchedulingConversationRole,
  normalizeRoleResidentKey,
  roleCapabilities,
  roleWorkbenchForRole,
} from "@/lib/roleProfiles";
import { useSessionStore, type PendingSessionLaunch } from "@/stores/session";

const DESIGN_UPLOAD_SHEET_TYPES: Array<{ value: DesignUploadSheetType; label: string }> = [
  { value: "hardware", label: "五金" },
  { value: "steel", label: "钢料" },
  { value: "mold_repair", label: "修模改模" },
];

function designUploadSheetTypeLabel(value: DesignUploadSheetType) {
  return DESIGN_UPLOAD_SHEET_TYPES.find((item) => item.value === value)?.label ?? "五金";
}

function designUploadFileKindLabel(value: DesignUploadSheetType) {
  return value === "mold_repair" ? "图纸" : "料单";
}

function designUploadActionLabel(value: DesignUploadSheetType) {
  return `上传${designUploadSheetTypeLabel(value)}${designUploadFileKindLabel(value)}`;
}

function designUploadAccept(value: DesignUploadSheetType) {
  return value === "mold_repair" ? ".dxf" : ".xls,.xlsx,.csv";
}

function designUploadSheetTypeForFile(file: File | null, fallback: DesignUploadSheetType) {
  return file?.name.toLowerCase().endsWith(".dxf") ? "mold_repair" : fallback;
}

function isMissingSessionError(error: unknown) {
  return error instanceof Error && error.message.includes("当前会话在后端不存在");
}

function replaceSessionIdInCurrentUrl(sessionId: string) {
  if (typeof window === "undefined") {
    return `/session/${sessionId}`;
  }
  const url = new URL(window.location.href);
  url.pathname = `/session/${sessionId}`;
  return `${url.pathname}${url.search}${url.hash}`;
}

function localMessageId(role: "assistant" | "user") {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${role}:local:${crypto.randomUUID()}`;
  }
  return `${role}:local:${Date.now()}:${Math.random().toString(36).slice(2)}`;
}

type ChatMessage = {
  id: string;
  seq?: number;
  role: "assistant" | "user";
  content: string;
  meta?: string;
  streaming?: boolean;
  reasoningContent?: string;
  metrics?: MessageMetrics;
  uiActions?: UIAction[];
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
};

type EmbeddedPreplanModalKind = "operations" | "timeline" | "outsource";

type EmbeddedPreplanModalState = {
  kind: EmbeddedPreplanModalKind;
  title: string;
  stats: NonNullable<MessageWidget["stats"]>;
  sections: NonNullable<MessageWidget["sections"]>;
}
type WorkflowToast = {
  id: string;
  title: string;
  step: string;
  content: string;
};

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function getBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function getBooleanLike(value: unknown): boolean | null {
  const direct = getBoolean(value);
  if (direct !== null) {
    return direct;
  }
  if (typeof value !== "string") {
    return null;
  }
  const normalized = value.trim().toLowerCase();
  if (["true", "1", "yes", "y"].includes(normalized)) {
    return true;
  }
  if (["false", "0", "no", "n"].includes(normalized)) {
    return false;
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

function partProcessingPromptStorageKey(sessionId: string) {
  return `agent:part-processing-prompt:${sessionId}`;
}

function readStoredPartProcessingPrompt(sessionId: string): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const value = window.localStorage.getItem(partProcessingPromptStorageKey(sessionId));
    return value?.trim() || null;
  } catch {
    return null;
  }
}

function writeStoredPartProcessingPrompt(sessionId: string, partNo: string | null) {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const key = partProcessingPromptStorageKey(sessionId);
    if (partNo?.trim()) {
      window.localStorage.setItem(key, partNo.trim().toUpperCase());
    } else {
      window.localStorage.removeItem(key);
    }
  } catch {
    // 本地存储不可用时仍使用组件内存状态。
  }
}

function moldOutsourcePromptStorageKey(sessionId: string) {
  return `agent:mold-outsource-prompt:${sessionId}`;
}

function readStoredMoldOutsourcePrompt(sessionId: string) {
  if (typeof window === "undefined") {
    return false;
  }
  try {
    return window.localStorage.getItem(moldOutsourcePromptStorageKey(sessionId)) === "1";
  } catch {
    return false;
  }
}

function writeStoredMoldOutsourcePrompt(sessionId: string, pending: boolean) {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const key = moldOutsourcePromptStorageKey(sessionId);
    if (pending) {
      window.localStorage.setItem(key, "1");
    } else {
      window.localStorage.removeItem(key);
    }
  } catch {
    // 本地存储不可用时仍使用组件内存状态。
  }
}

function schedulingIdempotencyKey(actionType: string, values: Record<string, unknown>) {
  const existing = getString(values.idempotencyKey) ?? getString(values.idempotency_key);
  if (existing) {
    return existing;
  }
  const scope = [
    getString(values.order) ?? getString(values.orderNo) ?? getString(values.order_no),
    getString(values.part) ?? getString(values.partNo) ?? getString(values.part_no),
    getString(values.outsourceKey) ?? getString(values.target),
  ]
    .filter(Boolean)
    .join(":");
  const nonce =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `${Date.now()}:${Math.random().toString(36).slice(2)}`;
  return `scheduling:${actionType}:${scope || "conversation"}:${nonce}`;
}

const CONVERSATION_FOCUS_ACTION = "agent.conversation.focus";

function formatDateOnly(value: unknown) {
  const raw = getString(value);
  if (!raw) {
    return null;
  }
  const text = raw.trim();
  const direct = text.match(/(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})/);
  if (direct) {
    const [, year, month, day] = direct;
    return `${year}-${month.padStart(2, "0")}-${day.padStart(2, "0")}`;
  }
  const date = new Date(text);
  if (Number.isNaN(date.getTime())) {
    return text;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  })
    .format(date)
    .replace(/\//g, "-");
}

function compactDisplayText(value: unknown): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  if (typeof value === "string") {
    const text = value.trim();
    return text ? text : null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function firstCompactText(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): string | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const text = compactDisplayText(record[key]);
      if (text) {
        return text;
      }
    }
  }
  return null;
}

function firstPositiveNumber(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): number | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getNumberLike(record[key]);
      if (value !== null && value >= 0) {
        return value;
      }
    }
  }
  return null;
}

function firstStrictPositiveNumber(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): number | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getNumberLike(record[key]);
      if (value !== null && value > 0) {
        return value;
      }
    }
  }
  return null;
}

function sumFirstNumberByRow(rows: Record<string, unknown>[], keys: string[]) {
  let total = 0;
  let matched = false;
  for (const row of rows) {
    for (const key of keys) {
      const value = getNumberLike(row[key]);
      if (value !== null && value >= 0) {
        total += value;
        matched = true;
        break;
      }
    }
  }
  return matched ? total : null;
}

export function SessionConversation({
  sessionId,
  events,
  sessionState,
  defaultOpenPurchaseWorkbench = false,
  todoOnly = false,
  onSessionEventsRefresh,
}: {
  sessionId: string;
  events: StandardEvent[];
  connectionStatus: string;
  sessionState?: Record<string, unknown>;
  defaultOpenPurchaseWorkbench?: boolean;
  todoOnly?: boolean;
  onSessionEventsRefresh?: () => Promise<void> | void;
}) {
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [designSheetType, setDesignSheetType] = useState<DesignUploadSheetType>("hardware");
  const [productionUploadType, setProductionUploadType] = useState<ProductionUploadType>("mold_zip");
  const [pendingAttachments, setPendingAttachments] = useState<AttachmentRef[]>([]);
  const [localMessages, setLocalMessages] = useState<ChatMessage[]>([]);
  const [costSheetPreviewsByMessageId, setCostSheetPreviewsByMessageId] = useState<Record<string, CostSheetPreview>>({});
  const [selectedCostSheetPreview, setSelectedCostSheetPreview] = useState<CostSheetPreview | null>(null);
  const [workflowToast, setWorkflowToast] = useState<WorkflowToast | null>(null);
  const [workflowSubmitting, setWorkflowSubmitting] = useState(false);
  const [submittingInteractionKey, setSubmittingInteractionKey] = useState<string | null>(null);
  const [submittedInteractionKeys, setSubmittedInteractionKeys] = useState<Set<string>>(() => new Set());
  const [embeddedPreplanModal, setEmbeddedPreplanModal] = useState<EmbeddedPreplanModalState | null>(null);
  const [, setPendingMoldOutsourcePrompt] = useState(false);
  const [, setPendingPartProcessingPartNo] = useState<string | null>(null);
  const [procurementSuppliers, setProcurementSuppliers] = useState<ProcurementSupplier[]>([]);
  const [approvalBootstrapReady, setApprovalBootstrapReady] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messageStreamRef = useRef<HTMLDivElement | null>(null);
  const localMessageSeqRef = useRef(0);
  const pendingMoldOutsourcePromptRef = useRef(false);
  const pendingPartProcessingPartNoRef = useRef<string | null>(null);
  const [supplierResidentState, setSupplierResidentState] = useState<Record<string, unknown> | null>(null);
  // 组件只维护输入和上传等临时状态；持久化会话状态从状态存储和
  // 后端事件快照读取。
  const settings = useLocalSettings();
  const router = useRouter();
  const schedulingContext = useMemo(() => schedulingPageContext(sessionState), [sessionState]);
  const outsourceContext = useMemo(() => outsourcePageContext(sessionState), [sessionState]);
  const procurementContext = useMemo(() => procurementPageContext(sessionState), [sessionState]);
  const addSession = useSessionStore((state) => state.addSession);
  const touchSession = useSessionStore((state) => state.touchSession);
  const setPendingLaunch = useSessionStore((state) => state.setPendingLaunch);
  const takePendingLaunch = useSessionStore((state) => state.takePendingLaunch);
  const takePendingConversationFocus = useSessionStore((state) => state.takePendingConversationFocus);
  const roleResidentKey = useMemo(() => {
    const activeRole = getRecord(sessionState?.activeRole);
    return normalizeRoleResidentKey(
      sessionState?.roleResidentKey ??
        sessionState?.roleResident ??
        sessionState?.roleContextKey ??
        sessionState?.agent_profile ??
        activeRole?.key,
    );
  }, [sessionState]);
  const routeRoleResidentKey = useMemo(() => {
    if (typeof window === "undefined") {
      return "";
    }
    const params = new URLSearchParams(window.location.search);
    return normalizeRoleResidentKey(params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey"));
  }, [sessionId]);
  const effectiveRoleResidentKey = roleResidentKey || routeRoleResidentKey;
  const effectiveSessionState = useMemo(
    () => (supplierResidentState ? { ...(sessionState ?? {}), ...supplierResidentState } : sessionState),
    [sessionState, supplierResidentState],
  );
  const capability = useMemo(() => roleCapabilities(effectiveRoleResidentKey), [effectiveRoleResidentKey]);
  const effectiveRoleLabel = useMemo(() => {
    return (
      getString(effectiveSessionState?.roleResidentLabel) ??
      getString(effectiveSessionState?.roleContextLabel) ??
      getString((getRecord(effectiveSessionState?.roleProfile) ?? {}).label) ??
      null
    );
  }, [effectiveSessionState]);
  const roleWorkbench = useMemo(
    () => roleWorkbenchForRole(effectiveRoleResidentKey, capability, effectiveRoleLabel),
    [capability, effectiveRoleLabel, effectiveRoleResidentKey],
  );
  const designUploadEnabled = capability.designUpload;
  const moldZipUploadEnabled = capability.moldZipUpload === true;
  const outsourceConversationEnabled = isOutsourceConversationRole(effectiveRoleResidentKey);
  const workOrderGenerationEnabled = capability.workOrderGeneration === true;
  const schedulingInlineToolsEnabled = isSchedulingConversationRole(effectiveRoleResidentKey);
  const stateMoldZipImport = useMemo(
    () => getRecord(sessionState?.production_mold_zip_import),
    [sessionState],
  );
  const {
    moldZipProgress,
    moldZipDisplayPercent,
    moldZipImportRunning,
    uploadMoldZip: uploadProductionMoldZip,
    markFailed: markMoldZipImportFailed,
  } = useProductionMoldZipImport({
    sessionId,
    enabled: moldZipUploadEnabled,
    stateImport: stateMoldZipImport,
    appendAssistantMessage: appendLocalAssistantMessage,
    touchSession,
  });
  const stateWorkOrderGeneration = useMemo(
    () => getRecord(sessionState?.production_work_order_generation),
    [sessionState],
  );
  const {
    workOrderGenerationPanel,
    generatedWorkOrderCard,
    openPanel: openProductionWorkOrderGenerationPanel,
    directGenerate: directGenerateProductionWorkOrders,
    refreshPanel: refreshProductionWorkOrderGenerationPanel,
    toggleCandidate: toggleProductionWorkOrderCandidate,
    toggleAllCandidates: toggleAllProductionWorkOrderCandidates,
    submit: submitProductionWorkOrderGeneration,
    dismissForMessage: dismissWorkOrderGenerationPanelForMessage,
  } = useProductionWorkOrderGeneration({
    sessionId,
    enabled: workOrderGenerationEnabled,
    stateGeneration: stateWorkOrderGeneration,
    fallbackMoldNo: moldZipProgress?.moldNo,
    appendUserMessage: (content) => appendLocalMessage("user", content),
    appendAssistantMessage: appendLocalAssistantMessage,
    setBusy,
    touchSession,
  });
  const approvalProfile = capability.approvalProfile;
  const approvalBootstrapEnabled = approvalProfile !== null;
  const canShowPurchaseWorkbench = canUsePurchaseWorkbench(
    effectiveRoleResidentKey,
    capability,
    approvalProfile,
  );
  const procurementExceptionReportEnabled =
    !outsourceConversationEnabled &&
    !schedulingInlineToolsEnabled &&
    (capability.buyerTasks === true || approvalProfile === "purchase_manager" || canShowPurchaseWorkbench);
  const pushPurchaseWorkbenchSessionPath = useCallback(
    (targetSessionId: string) => {
      router.push(currentRoleSessionPath(targetSessionId));
    },
    [effectiveRoleLabel, effectiveRoleResidentKey, effectiveSessionState, router],
  );
  const {
    workbench: purchaseWorkbench,
    openChat: openPurchaseWorkbenchChat,
  } = usePurchaseWorkbenchConversationBridge({
    sessionId,
    enabled: canShowPurchaseWorkbench,
    defaultOpen: defaultOpenPurchaseWorkbench,
    sessionState,
    events,
    workflowSubmitting,
    appendAssistantMessage: appendLocalAssistantMessage,
    showWorkflowToast,
    setWorkflowSubmitting,
    touchSession,
    addSession,
    setPendingLaunch,
    pushSessionPath: pushPurchaseWorkbenchSessionPath,
    roleContext: {
      roleResidentKey: effectiveRoleResidentKey,
      roleLabel: effectiveRoleLabel,
    },
  });
  const purchaseWorkbenchOpen = purchaseWorkbench.open;
  const purchaseWorkbenchLoading = purchaseWorkbench.loading;
  const purchaseWorkbenchError = purchaseWorkbench.error;
  const buyerReceiveSites = purchaseWorkbench.receiveSites;
  const selectedBuyerQuote = purchaseWorkbench.selectedBuyerQuote;
  const allBuyerQuoteTimelineItems = purchaseWorkbench.allBuyerQuoteTimelineItems;
  const buyerQuoteTimelineItems = purchaseWorkbench.buyerQuoteTimelineItems;
  const purchaseWorkbenchSnapshot = purchaseWorkbench.snapshot;
  const purchaseWorkbenchSynced = purchaseWorkbench.synced;
  const setSelectedBuyerQuote = purchaseWorkbench.setSelectedBuyerQuote;
  const refreshPurchaseWorkbench = purchaseWorkbench.refresh;
  const publishBuyerTaskInquiry = purchaseWorkbench.publishBuyerTaskInquiry;
  const submitBuyerQuotes = purchaseWorkbench.submitBuyerQuotes;
  const approvalBootstrapRef = useRef("");
  const approvalDetailOpenAfterSeqRef = useRef<number | null>(null);
  const approvalInbox = useMemo(
    () => currentApprovalInbox(effectiveSessionState, approvalProfile),
    [approvalProfile, effectiveSessionState],
  );
  function setPendingMoldOutsourcePromptValue(next: boolean) {
    pendingMoldOutsourcePromptRef.current = next;
    writeStoredMoldOutsourcePrompt(sessionId, next);
    setPendingMoldOutsourcePrompt(next);
  }

  function setPendingPartProcessingPartNoValue(next: string | null) {
    const normalized = next?.trim().toUpperCase() || null;
    pendingPartProcessingPartNoRef.current = normalized;
    writeStoredPartProcessingPrompt(sessionId, normalized);
    setPendingPartProcessingPartNo(normalized);
  }

  const latestEventSeq = useMemo(
    () => events.reduce((maxSeq, event) => Math.max(maxSeq, event.seq), 0),
    [events],
  );

  function refreshSessionEventsAfterAction(title: string) {
    return Promise.resolve(onSessionEventsRefresh?.()).catch((error: unknown) => {
      appendLocalAssistantMessage(
        error instanceof Error ? `操作已提交，但页面刷新失败：${error.message}` : "操作已提交，但页面刷新失败。",
        title,
      );
    });
  }

  useEffect(() => {
    let cancelled = false;
    if (effectiveRoleResidentKey !== "supplier") {
      setSupplierResidentState(null);
      return () => {
        cancelled = true;
      };
    }
    void ensureSupplierResidentSession()
      .then((session) => {
        if (cancelled) {
          return;
        }
        setSupplierResidentState(session.state);
        addSession({
          sessionId: session.session_id,
          title: session.title ?? "供应商常驻会话",
          roleResidentKey: "supplier",
          conversationKind: "todo",
        });
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return;
        }
        setLocalMessages((current) => [
          ...current,
          {
            id: `assistant:supplier-sync:${Date.now()}`,
            role: "assistant",
            content: error instanceof Error ? error.message : "供应商订单同步失败。",
            meta: "供应商常驻会话",
          },
        ]);
      });
    return () => {
      cancelled = true;
    };
  }, [addSession, effectiveRoleResidentKey, sessionId]);

  const messages = useMemo(() => {
    const eventMessages = buildEventMessages(events, settings, {
      normalizeAssistantContent: normalizeDesignImportAssistantContent,
    });
    const eventIds = new Set(eventMessages.map((message) => message.id));
    const pendingLocalMessages = localMessages.filter((message) => !eventIds.has(message.id));
    return compactApprovalMessages([...eventMessages, ...pendingLocalMessages]);
  }, [events, localMessages, settings]);
  const messagesRef = useRef<ChatMessage[]>([]);
  useEffect(() => {
    messagesRef.current = messages;
  }, [messages]);
  const completedDesignImportKeys = useMemo(
    () => completedDesignImportIdempotencyKeys(events, sessionState),
    [events, sessionState],
  );
  const designUploadPreviews = useMemo(
    () => designUploadPreviewMap(events, effectiveSessionState),
    [events, effectiveSessionState],
  );
  const receiveSiteGroups = useMemo(() => latestReceiveSitePrompt(events), [events]);
  const {
    prompt: supplierPrompt,
    form: supplierForm,
    updateForm: updateSupplierForm,
    submit: submitSupplierResponse,
  } = useSupplierInquiryResponse({
    events,
    sessionId,
    appendAssistantMessage: appendLocalAssistantMessage,
    setWorkflowSubmitting,
  });
  const supplierOrderSession = useMemo(
    () => getSupplierOrderSession(sessionState),
    [sessionState],
  );
  const supplierOrderTimelineItems = useMemo(
    () => getSupplierResidentOrderTimelineItems(sessionState, events),
    [events, sessionState],
  );
  const supplierExceptionSubmittedOrderIds = useMemo(() => {
    const ids = new Set<string>();
    const collect = (order: ProcurementOrderAssignment | null | undefined) => {
      if (order?.id && isSupplierExceptionReportedStatus(order.status)) {
        ids.add(order.id);
      }
    };
    collect(supplierOrderSession);
    supplierOrderTimelineItems.forEach((item) => collect(item.order));
    return ids;
  }, [supplierOrderSession, supplierOrderTimelineItems]);
  const timelineItems = useMemo(
    () =>
      buildTimelineItems(
        messages,
        supplierOrderSession,
        supplierOrderTimelineItems,
        purchaseWorkbenchConversationTimelineItems({
          buyerQuoteItems: buyerQuoteTimelineItems,
          canShowPurchaseWorkbench,
          todoOnly,
        }),
      ),
    [buyerQuoteTimelineItems, canShowPurchaseWorkbench, messages, supplierOrderSession, supplierOrderTimelineItems, todoOnly],
  );
  const visibleTimelineItems = useMemo(
    () => {
      if (!todoOnly) {
        return timelineItems;
      }
      const approvalDetailOpenAfterSeq = approvalDetailOpenAfterSeqRef.current;
      return timelineItems.filter((item) => {
        if (item.kind !== "message") {
          return true;
        }
        return (
          approvalDetailOpenAfterSeq !== null &&
          isSilentApprovalDetailMessage(item.message) &&
          (item.message.seq ?? 0) > approvalDetailOpenAfterSeq
        );
      });
    },
    [timelineItems, todoOnly],
  );
  const showRoleSessionContext = Boolean(effectiveRoleResidentKey);
  const showRoleFeatureLabels = !todoOnly && roleWorkbench.featureLabels.length > 0;
  const showApprovalInboxPanel = Boolean(
    approvalInbox && approvalBootstrapReady && (!todoOnly || approvalInbox.rows.length > 0),
  );

  const activeSuggestions = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i--) {
      const suggestions = schedulingSuggestedQuestionActions(messages[i]);
      if (suggestions.length > 0) {
        return suggestions;
      }
    }
    return [];
  }, [messages]);

  const lastAssistantMessageId = useMemo(() => {
    for (let i = visibleTimelineItems.length - 1; i >= 0; i--) {
      const item = visibleTimelineItems[i];
      if (item.kind === "message" && item.message.role === "assistant") {
        return item.message.id;
      }
    }
    return null;
  }, [visibleTimelineItems]);
  const moldZipCardAnchorKey = useMemo(() => {
    if (!moldZipProgress || !isMoldZipImportFinished(moldZipProgress.status)) {
      return null;
    }
    let anchorKey: string | null = null;
    for (const item of timelineItems) {
      if (item.kind === "message" && item.message.role === "assistant" && item.message.meta === "模具ZIP导入") {
        anchorKey = item.key;
      }
    }
    return anchorKey;
  }, [moldZipProgress, timelineItems]);
  const workOrderGenerationAnchorKey = useMemo(() => {
    if (!workOrderGenerationPanel.visible) {
      return null;
    }
    const explicitKey = workOrderGenerationPanel.anchorMessageId
      ? `message:${workOrderGenerationPanel.anchorMessageId}`
      : null;
    if (explicitKey && timelineItems.some((item) => item.key === explicitKey)) {
      return explicitKey;
    }
    let fallbackKey: string | null = null;
    for (const item of timelineItems) {
      if (
        item.kind === "message" &&
        item.message.role === "assistant" &&
        item.message.meta === "生产工单" &&
        /(可下工单零件|下方卡片展示|批量下达)/.test(item.message.content)
      ) {
        fallbackKey = item.key;
      }
    }
    return fallbackKey;
  }, [timelineItems, workOrderGenerationPanel.anchorMessageId, workOrderGenerationPanel.visible]);
  const generatedWorkOrderAnchorKey = useMemo(() => {
    if (!generatedWorkOrderCard.visible) {
      return null;
    }
    const explicitKey = generatedWorkOrderCard.anchorMessageId
      ? `message:${generatedWorkOrderCard.anchorMessageId}`
      : null;
    if (explicitKey && timelineItems.some((item) => item.key === explicitKey)) {
      return explicitKey;
    }
    let fallbackKey: string | null = null;
    for (const item of timelineItems) {
      if (
        item.kind === "message" &&
        item.message.role === "assistant" &&
        item.message.meta === "生产工单" &&
        /(已下达生产工单|本次工单|下方卡片)/.test(item.message.content)
      ) {
        fallbackKey = item.key;
      }
    }
    return fallbackKey;
  }, [generatedWorkOrderCard.anchorMessageId, generatedWorkOrderCard.visible, timelineItems]);
  const messagesScrollKey = useMemo(() => {
    const messageKey = messages
      .map(
        (message) =>
          `${message.id}:${message.content.length}:${message.reasoningContent?.length ?? 0}:${
            message.widgets?.length ?? 0
          }:${
            message.streaming ? "1" : "0"
          }`,
      )
      .join("|");
    const orderKey = supplierOrderSession
      ? supplierOrderSession.id
      : supplierOrderTimelineItems.map((item) => `${item.id}:${item.order.status}:${item.seq}`).join("|");
    const buyerQuoteKey = buyerQuoteTimelineItems
      .map((item) => `${item.id}:${item.notification.status ?? ""}:${item.seq}`)
      .join("|");
    const moldZipKey = moldZipProgress
      ? `${moldZipProgress.taskId ?? ""}:${moldZipProgress.status}:${moldZipProgress.currentStage ?? ""}:${
          moldZipProgress.currentPartNo ?? ""
        }:${moldZipProgress.processedPartCount}:${moldZipProgress.successPartCount}:${
          moldZipProgress.failedPartCount
        }:${moldZipProgress.errorSummary ?? ""}`
      : "";
    const workOrderKey = workOrderGenerationPanel.visible
      ? `${workOrderGenerationPanel.loading ? "1" : "0"}:${workOrderGenerationPanel.submitting ? "1" : "0"}:${
          workOrderGenerationPanel.candidates.length
        }:${workOrderGenerationPanel.selectedPartIds.join(",")}:${workOrderGenerationPanel.error ?? ""}:${
          workOrderGenerationPanel.result ? "result" : ""
        }`
      : "";
    const generatedWorkOrderKey = generatedWorkOrderCard.visible
      ? `${workOrderGenerateCount(
          generatedWorkOrderCard.result,
          "generatedWorkOrderCount",
          "generated_work_order_count",
        )}:${workOrderNumbersFromResult(generatedWorkOrderCard.result).join(",")}`
      : "";
    const costSheetKey = Object.keys(costSheetPreviewsByMessageId)
      .map((key) => {
        const preview = costSheetPreviewsByMessageId[key];
        return `${key}:${preview.fileName}:${preview.sheets.length}`;
      })
      .join("|");
    return `${messageKey}::${orderKey}::${buyerQuoteKey}::${moldZipKey}::${workOrderKey}::${generatedWorkOrderKey}::${costSheetKey}`;
  }, [
    buyerQuoteTimelineItems,
    costSheetPreviewsByMessageId,
    generatedWorkOrderCard,
    messages,
    moldZipProgress,
    supplierOrderSession,
    supplierOrderTimelineItems,
    workOrderGenerationPanel,
  ]);

  function appendLocalMessage(
    role: "assistant" | "user",
    content: string,
    meta?: string,
    widgets?: MessageWidget[],
    interaction?: InteractionRequest,
    uiActions?: UIAction[],
  ) {
    const optimisticSeq = Math.max(localMessageSeqRef.current, latestEventSeq) + 1;
    localMessageSeqRef.current = optimisticSeq;
    const message: ChatMessage = {
      id: localMessageId(role),
      seq: optimisticSeq,
      role,
      content,
      meta,
      widgets: role === "assistant" && widgets && widgets.length > 0 ? widgets : undefined,
      interaction: role === "assistant" ? interaction : undefined,
      uiActions: role === "assistant" && uiActions && uiActions.length > 0 ? uiActions : undefined,
    };
    setLocalMessages((current) => [...current, message]);
    void persistLocalSessionMessage(sessionId, message)
      .then((event) => {
        localMessageSeqRef.current = Math.max(localMessageSeqRef.current, event.seq);
        setLocalMessages((current) =>
          current.map((item) => (item.id === message.id ? { ...item, seq: event.seq } : item)),
        );
        touchSession(sessionId);
      })
      .catch(() => undefined);
    return message.id;
  }

  function appendLocalAssistantMessage(
    content: string,
    meta: string,
    widgets?: MessageWidget[],
    interaction?: InteractionRequest,
    uiActions?: UIAction[],
  ) {
    return appendLocalMessage("assistant", content, meta, widgets, interaction, uiActions);
  }

  // ===== Agent 通知轮询：把加工商报价/接单/催单回复同步到对话窗口 =====
  function markInteractionSubmitted(interactionKey: string) {
    setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
    setLocalMessages((current) =>
      current.map((message) => {
        if (!message.interaction || interactionIdentity(message.interaction) !== interactionKey) {
          return message;
        }
        return {
          ...message,
          interaction: {
            ...message.interaction,
            values: {
              ...(getRecord(message.interaction.values) ?? {}),
              submitted: true,
            },
          },
        };
      }),
    );
  }

  function notificationToUiActions(notification: AgentNotification): UIAction[] {
    const rawActions = notification.payload?.uiActions;
    if (Array.isArray(rawActions) && rawActions.length > 0) {
      return rawActions.filter((a): a is UIAction => {
        if (!a || typeof a !== "object") return false;
        const obj = a as Record<string, unknown>;
        if (obj.actionType === ERP_PAGE_OPEN_ACTION) {
          return typeof obj.routePath === "string" && typeof obj.title === "string";
        }
        if (obj.actionType === CONVERSATION_FOCUS_ACTION) {
          return typeof obj.title === "string";
        }
        return typeof obj.actionType === "string" && typeof obj.title === "string";
      }) as UIAction[];
    }
    // 兜底：根据通知类型构造一个查看类按钮
    const orderNo =
      (notification.payload?.orderNo as string | undefined) ??
      (notification.payload?.projectNo as string | undefined) ??
      "";
    const orderId = notification.payload?.orderId;
    if (orderNo || orderId) {
      const routeQuery: Record<string, string> = { from: "agent", autoOpen: "1" };
      if (orderNo) {
        routeQuery.orderNo = orderNo;
      }
      if (orderId) {
        routeQuery.order_id = String(orderId);
      }
      return [
        {
          id: `notify-${notification.id}`,
          title: orderNo ? `查看 ${orderNo}` : "查看工单",
          description: notification.title,
          actionType: ERP_PAGE_OPEN_ACTION,
          routePath: "/outsource/order",
          routeQuery,
          prompt: orderNo ? `${orderNo} 进度怎么样` : undefined,
          riskLevel: "low",
        },
      ];
    }
    const projectNo =
      (notification.payload?.projectNo as string | undefined) ??
      (notification.payload?.projectId as string | undefined) ??
      "";
    const prompt = projectNo ? `${projectNo} 查看报价` : "查看报价";
    return [
      {
        id: `notify-${notification.id}`,
        title: "查看报价",
        description: notification.title,
        actionType: SUGGESTED_QUESTION_ACTION,
        prompt,
        riskLevel: "low",
      },
    ];
  }

  function agentNotificationMessageId(notificationId: number) {
    return `assistant:agent-notify:${notificationId}`;
  }

  function scrollToConversationMessage(messageId: string) {
    const stream = messageStreamRef.current;
    if (!stream || !messageId) {
      return false;
    }
    const target = stream.querySelector(`[data-message-id="${messageId}"]`);
    if (!(target instanceof HTMLElement)) {
      return false;
    }
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    target.classList.add("is-conversation-focus");
    window.setTimeout(() => {
      target.classList.remove("is-conversation-focus");
    }, 2200);
    return true;
  }

  function applyConversationFocus(messageId: string, prompt?: string) {
    const focused = scrollToConversationMessage(messageId);
    if (prompt && prompt.trim()) {
      queuePreparedMessage(prompt.trim());
    }
    return focused;
  }

  function currentRoleSessionPath(targetSessionId: string) {
    const path = withEmbeddedErpParams(`/session/${targetSessionId}`);
    if (typeof window === "undefined" || !effectiveRoleResidentKey) {
      return path;
    }
    const url = new URL(path, window.location.origin);
    url.searchParams.set("roleResident", effectiveRoleResidentKey);
    if (effectiveRoleLabel) {
      url.searchParams.set("roleLabel", effectiveRoleLabel);
    }
    const roleTitle =
      getString(effectiveSessionState?.roleResidentTitle) ??
      getString(effectiveSessionState?.roleContextTitle) ??
      null;
    if (roleTitle) {
      url.searchParams.set("roleTitle", roleTitle);
    }
    return `${url.pathname}${url.search}${url.hash}`;
  }

  async function openTodoInputInChat(cleanContent: string, attachments: AttachmentRef[]) {
    if (busy) {
      return;
    }
    setBusy(true);
    try {
      const session = await createSession(
        cleanContent,
        effectiveRoleResidentKey
          ? {
              roleContextKey: effectiveRoleResidentKey,
              roleContextLabel: effectiveRoleLabel,
              roleContextTitle:
                getString(effectiveSessionState?.roleResidentTitle) ??
                getString(effectiveSessionState?.roleContextTitle) ??
                undefined,
            }
          : {},
      );
      addSession({
        sessionId: session.session_id,
        title: session.title ?? cleanContent,
        roleResidentKey: effectiveRoleResidentKey || undefined,
        conversationKind: "chat",
        updatedAt: sessionSummaryUpdatedAt(session) ?? new Date().toISOString(),
      });
      setPendingLaunch(session.session_id, { content: cleanContent, attachments });
      setPendingAttachments([]);
      router.push(currentRoleSessionPath(session.session_id));
    } catch (error) {
      appendLocalAssistantMessage(
        error instanceof Error ? error.message : "普通会话创建失败。",
        "会话创建",
      );
    } finally {
      setBusy(false);
    }
  }

  async function persistAgentNotificationMessage(
    notification: AgentNotification,
    uiActions: UIAction[],
  ): Promise<boolean> {
    const messageId = agentNotificationMessageId(notification.id);
    if (messagesRef.current.some((message) => message.id === messageId)) {
      return true;
    }
    const content = notification.message || notification.title || "收到一条新通知";
    const optimisticSeq = Math.max(localMessageSeqRef.current, latestEventSeq) + 1;
    localMessageSeqRef.current = optimisticSeq;
    const message: ChatMessage = {
      id: messageId,
      seq: optimisticSeq,
      role: "assistant",
      content,
      meta: "系统通知",
      uiActions: uiActions.length > 0 ? uiActions : undefined,
    };
    setLocalMessages((current) => {
      if (current.some((item) => item.id === messageId)) {
        return current;
      }
      return [...current, message];
    });
    try {
      const event = await persistLocalSessionMessage(sessionId, message);
      localMessageSeqRef.current = Math.max(localMessageSeqRef.current, event.seq);
      setLocalMessages((current) =>
        current.map((item) => (item.id === messageId ? { ...item, seq: event.seq } : item)),
      );
      touchSession(sessionId);
      return true;
    } catch (error) {
      if (typeof window !== "undefined") {
        console.warn("[SessionConversation] persist agent notification failed:", error);
      }
      return false;
    }
  }

  async function handleAgentNotifications(notifications: AgentNotification[]) {
    let allOk = true;
    for (const notification of notifications) {
      const ok = await persistAgentNotificationMessage(
        notification,
        notificationToUiActions(notification),
      );
      if (!ok) {
        allOk = false;
      }
    }
    return allOk;
  }

  useAgentNotifications({
    enabled: true,
    pollIntervalMs: 10_000,
    onNewNotifications: handleAgentNotifications,
  });

  function runEmbeddedPreplanFromChat(content: string) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    const orders = extractSchedulingOrdersFromText(cleanContent);
    const order = orders.length === 1 ? orders[0] : null;
    const scheduleMode = extractSchedulingModeFromText(cleanContent);
    appendLocalMessage("user", cleanContent);
    setBusy(true);
    void runEmbeddedPreplanPreview({
      orders: orders.length ? orders : undefined,
      scheduleMode,
      materialStatus: "unknown",
    })
      .then((result) => {
        const widgets = [buildEmbeddedPreplanWidget(result, order)];
        const interaction = buildEmbeddedPreplanInteraction(result, order, widgets[0]);
        appendLocalAssistantMessage(
          embeddedPreplanAnalysisMessage(result, order),
          "内嵌预排产",
          widgets,
          interaction,
        );
        setPendingAttachments([]);
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "内嵌预排产请求失败。",
          "内嵌预排产",
        );
      })
      .finally(() => setBusy(false));
  }

  function showSchedulingOrderPartsFromChat(content: string) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    appendLocalMessage("user", cleanContent);
    const orderNo = extractSchedulingOrderFromText(cleanContent);
    if (!orderNo) {
      appendLocalAssistantMessage("请提供要查看零件的排产工单号，例如：查看 WO202606130003 的零件。", "工单零件清单");
      return;
    }
    setBusy(true);
    void listEmbeddedSchedulingOrderParts(orderNo)
      .then((parts) => {
        appendLocalAssistantMessage(
          parts.length ? `已查询到 ${orderNo} 的 ${parts.length} 个零件。` : `未查询到 ${orderNo} 的零件。`,
          "工单零件清单",
          [buildSchedulingOrderPartsWidget(orderNo, parts)],
        );
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(error instanceof Error ? error.message : "查询工单零件失败。", "工单零件清单");
      })
      .finally(() => setBusy(false));
  }

  function showPartProcessingStatusFromChat(
    content: string,
    options: { appendUser?: boolean; fallbackPartNo?: string | null } = {},
  ) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    if (options.appendUser !== false) {
      appendLocalMessage("user", cleanContent);
    }
    const query = resolvePartProcessingQuery(cleanContent, schedulingContext);
    if (!query.partNo && options.fallbackPartNo) {
      query.partNo = options.fallbackPartNo;
    }
    if (!query.partNo && !query.moldNo) {
      appendLocalAssistantMessage(
        "请同时提供模具号和零件号后再查询加工情况，例如：查看模具 M250238-P4 零件 LB-01 的加工情况。",
        "零件加工情况",
      );
      return;
    }
    if (query.partNo && !query.moldNo) {
      setPendingPartProcessingPartNoValue(query.partNo);
      appendLocalAssistantMessage(
        `要查询零件 ${query.partNo} 的加工情况，还需要补充模具号。可以直接回复：模具 M250238-P4。`,
        "零件加工情况",
      );
      return;
    }
    if (query.moldNo && !query.partNo) {
      appendLocalAssistantMessage(
        `要查询模具 ${query.moldNo} 下的零件加工情况，还需要补充零件号。`,
        "零件加工情况",
      );
      return;
    }
    const moldNo = query.moldNo;
    const partNo = query.partNo;
    if (!moldNo || !partNo) {
      return;
    }
    setPendingPartProcessingPartNoValue(null);
    setBusy(true);
    void getPartProcessingStatus({
      moldNo,
      partNo,
      projectNo: query.projectNo,
    })
      .then((result) => {
        appendLocalAssistantMessage(
          result.rows.length
            ? `已查询到 ${result.moldNo} / ${result.partNo} 的加工情况。`
            : `未查询到 ${result.moldNo} / ${result.partNo} 的加工信息。`,
          "零件加工情况",
          [buildPartProcessingWidget(result)],
        );
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(error instanceof Error ? error.message : "查询零件加工情况失败。", "零件加工情况");
      })
      .finally(() => setBusy(false));
  }

  function latestEmbeddedPreplanValues(): Record<string, unknown> | null {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const interaction = messages[index]?.interaction;
      if (interaction?.actionType === "embedded.preplan.open") {
        const values = getRecord(interaction.values);
        if (values && getRecordArray(values.outsourceRows).length > 0) {
          return values;
        }
      }
    }
    return null;
  }

  function showEmbeddedOutsourceSuggestionsFromChat(content: string) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    appendLocalMessage("user", cleanContent);
    const values = latestEmbeddedPreplanValues();
    if (!values) {
      appendLocalAssistantMessage(
        "当前会话还没有可用的预排产委外建议。请先生成预排产方案，例如：给 WO202606110001 做预排产。",
        "委外建议",
      );
      return;
    }
    const title = getString(values.title) ?? "预排产方案";
    const stats = getRecordArray(values.stats) as NonNullable<MessageWidget["stats"]>;
    const outsourceSection = getRecord(values.outsourceSection);
    const supplierSection = getRecord(values.supplierSection);
    const sections = [outsourceSection, supplierSection].filter(Boolean) as NonNullable<MessageWidget["sections"]>;
    const widget: MessageWidget = {
      id: `embedded-outsource-suggestions-${Date.now()}`,
      type: "scheduling.outsource.suggestion",
      title: `${title} - 委外建议`,
      subtitle: "来自最近一次预排产结果；阶段4先选择委外范围，确认前不写入",
      badges: ["委外建议", "只读预览"],
      stats,
      sections,
    };
    appendLocalAssistantMessage(
      "已从最近一次预排产结果中取出委外建议和候选供应商。当前只展示预览，不写入排产系统。",
      "委外建议",
      [widget],
    );
    if (/(选择|处理|供应商|接受|忽略|复核)/.test(cleanContent)) {
      openEmbeddedOutsourceChoiceCard(values);
    }
  }

  function renderMoldZipProgressCard(key = "mold-zip-progress-card") {
    if (!moldZipProgress) {
      return null;
    }
    return (
      <article className="message-row" data-role="assistant" key={key}>
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble" data-role="assistant">
          <ProductionMoldZipImportCard displayPercent={moldZipDisplayPercent} progress={moldZipProgress} />
        </div>
      </article>
    );
  }

  function renderWorkOrderGenerationPanel(key = "work-order-generation-card") {
    if (!workOrderGenerationPanel.visible || workOrderGenerationPanel.mode !== "inline") {
      return null;
    }
    return (
      <article className="message-row" data-role="assistant" key={key}>
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble" data-role="assistant">
          <ProductionWorkOrderGenerationCard
            state={workOrderGenerationPanel}
            onRefresh={refreshProductionWorkOrderGenerationPanel}
            onSubmit={submitProductionWorkOrderGeneration}
            onToggle={toggleProductionWorkOrderCandidate}
            onToggleAll={toggleAllProductionWorkOrderCandidates}
          />
        </div>
      </article>
    );
  }

  function renderGeneratedWorkOrderCard(key = "generated-work-orders-card") {
    if (!generatedWorkOrderCard.visible) {
      return null;
    }
    return (
      <article className="message-row" data-role="assistant" key={key}>
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble" data-role="assistant">
          <GeneratedWorkOrdersCard state={generatedWorkOrderCard} />
        </div>
      </article>
    );
  }

  function showWorkflowToast(title: string, step: string, content: string) {
    setWorkflowToast({
      id: `workflow-toast:${Date.now()}`,
      title,
      step,
      content,
    });
  }

  useEffect(() => {
    if (!workflowToast) {
      return;
    }
    const timer = window.setTimeout(() => {
      setWorkflowToast((current) => (current?.id === workflowToast.id ? null : current));
    }, 5200);
    return () => window.clearTimeout(timer);
  }, [workflowToast]);

  function getInteractionState(interaction?: InteractionRequest): InteractionState | undefined {
    if (!interaction) {
      return undefined;
    }
    const key = interactionIdentity(interaction);
    const designImportKey = designImportInteractionIdempotencyKey(interaction);
    const values = getRecord(interaction.values) ?? {};
    const actionType = String(interaction.actionType ?? interaction.id ?? "").trim();
    const supplierOrderId = getString(values.orderSupplierId);
    const supplierExceptionSubmitted =
      actionType === "procurement.supplier_exception.submit" &&
      Boolean(supplierOrderId && supplierExceptionSubmittedOrderIds.has(supplierOrderId));
    const reusableOpenAction =
      actionType === "scheduling.view.open" ||
      actionType === "scheduling.outsource_modal.open" ||
      actionType === "scheduling.route_adjustment_modal.open";
    return {
      submitting: submittingInteractionKey === key,
      submitted:
        (!reusableOpenAction && submittedInteractionKeys.has(key)) ||
        getBooleanLike(values.submitted) === true ||
        supplierExceptionSubmitted ||
        Boolean(designImportKey && completedDesignImportKeys.has(designImportKey)),
    };
  }

  function queuePreparedMessage(
    messageContent: string,
    attachments: AttachmentRef[] = [],
    displayContent?: string,
  ) {
    const cleanContent = messageContent.trim();
    if (!cleanContent) {
      return;
    }
    dismissWorkOrderGenerationPanelForMessage(cleanContent);
    if (todoOnly) {
      void openTodoInputInChat(cleanContent, attachments);
      return;
    }
    const pendingMoldOutsourceNo =
      !attachments.length && schedulingInlineToolsEnabled
        ? resolvePendingMoldWholeOutsourceFollowup({
            content: cleanContent,
            messages: messagesRef.current,
            pendingPrompt:
              pendingMoldOutsourcePromptRef.current || readStoredMoldOutsourcePrompt(sessionId),
            extractMoldNo: extractMoldNoFromText,
            moldWholeOutsourceIntent,
          })
        : null;
    if (pendingMoldOutsourceNo) {
      appendLocalMessage("user", cleanContent);
      setPendingMoldOutsourcePromptValue(false);
      openMoldWholeOutsourceConfirmation(pendingMoldOutsourceNo);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && moldWholeOutsourceIntent(cleanContent)) {
      openMoldWholeOutsourceFromChat(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && embeddedOutsourceSuggestionIntent(cleanContent)) {
      showEmbeddedOutsourceSuggestionsFromChat(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && schedulingOutsourceModalIntent(cleanContent)) {
      openSchedulingOutsourceModalCard(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && schedulingRouteAdjustmentModalIntent(cleanContent)) {
      openSchedulingRouteAdjustmentModalCard(cleanContent);
      return;
    }
    if (!attachments.length && procurementExceptionReportEnabled && exceptionReportIntent(cleanContent)) {
      void openProcurementExceptionReportCard(cleanContent);
      return;
    }
    if (!attachments.length && outsourceConversationEnabled && exceptionReportIntent(cleanContent)) {
      void openOutsourceExceptionReportCard(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && exceptionReportIntent(cleanContent)) {
      void openExceptionReportCard(cleanContent);
      return;
    }
    const pendingPartProcessingPartNo =
      pendingPartProcessingPartNoRef.current ?? readStoredPartProcessingPrompt(sessionId);
    if (!attachments.length && schedulingInlineToolsEnabled && pendingPartProcessingPartNo) {
      const moldNo = extractMoldNoFromText(cleanContent);
      const partNo = extractPartNoFromText(cleanContent, moldNo) ?? pendingPartProcessingPartNo;
      if (moldNo && partNo) {
        appendLocalMessage("user", cleanContent);
        showPartProcessingStatusFromChat(`查看模具 ${moldNo} 零件 ${partNo} 的加工情况`, {
          appendUser: false,
          fallbackPartNo: partNo,
        });
        return;
      }
    }
    if (!attachments.length && schedulingInlineToolsEnabled && schedulingOrderPartsIntent(cleanContent)) {
      showSchedulingOrderPartsFromChat(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && partProcessingStatusIntent(cleanContent)) {
      showPartProcessingStatusFromChat(cleanContent);
      return;
    }
    const schedulingView = attachments.length || !schedulingInlineToolsEnabled ? null : schedulingViewIntent(cleanContent);
    if (schedulingView) {
      appendLocalMessage("user", cleanContent);
      openSchedulingViewCard(schedulingView, cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && formalSchedulingIntent(cleanContent)) {
      appendLocalMessage("user", cleanContent);
      const orders = extractSchedulingOrdersFromText(cleanContent);
      if (batchSchedulingIntent(cleanContent)) {
        openSchedulingWriteConfirmationCard("scheduling.batch_schedule.confirm", {
          ...schedulingContext,
          orders: orders.length > 0 ? orders : undefined,
          batchScope: orders.length > 0 ? "explicit_orders" : "pending_orders",
          status: "pending",
          action: "run",
          query: cleanContent,
        });
        return;
      }
      openSchedulingWriteConfirmationCard("scheduling.formal_schedule.confirm", {
        ...schedulingContext,
        order: orders[0] ?? schedulingContext.order,
        action: "run",
        query: cleanContent,
      });
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && embeddedPreplanIntent(cleanContent)) {
      runEmbeddedPreplanFromChat(cleanContent);
      return;
    }
    setBusy(true);
    void sendMessage(sessionId, cleanContent, attachments, effectiveRoleResidentKey || undefined, displayContent)
      .then(() => {
        setPendingAttachments([]);
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error
            ? error.message
            : settings.language === "en-US"
              ? "Send failed"
              : "发送失败",
          settings.language === "en-US" ? "Send failed" : "发送失败",
        );
      })
      .finally(() => setBusy(false));
  }

  function handleUiActionClick(action: UIAction) {
    if (busy || uploadingFile || workflowSubmitting) {
      return;
    }
    if (action.actionType === CONVERSATION_FOCUS_ACTION) {
      const messageId =
        getString((action as UIAction & { messageId?: unknown }).messageId) ??
        (typeof (action as UIAction & { notificationId?: unknown }).notificationId === "number"
          ? agentNotificationMessageId((action as UIAction & { notificationId: number }).notificationId)
          : "");
      const prompt = uiActionPrompt(action);
      if (messageId) {
        applyConversationFocus(messageId, prompt);
        return;
      }
      if (prompt) {
        queuePreparedMessage(prompt);
      }
      return;
    }
    if (action.actionType === ERP_PAGE_OPEN_ACTION) {
      if (!requestErpNavigation(action)) {
        appendLocalAssistantMessage("当前不在 ERP 内嵌会话中，无法打开业务页面。", "系统通知");
      }
      return;
    }
    const derivedNavigate = deriveErpNavigateFromSuggestedAction(action, {
      suggestedQuestionActionType: SUGGESTED_QUESTION_ACTION,
      actionPrompt: uiActionPrompt,
    });
    if (derivedNavigate) {
      if (!requestErpNavigation(derivedNavigate)) {
        const prompt = uiActionPrompt(action);
        if (prompt) {
          queuePreparedMessage(prompt);
        }
      }
      return;
    }
    if (action.actionType !== SUGGESTED_QUESTION_ACTION) {
      return;
    }
    const prompt = uiActionPrompt(action);
    if (!prompt) {
      return;
    }
    queuePreparedMessage(action.prompt || prompt);
  }

  useEffect(() => {
    const pendingFocus = takePendingConversationFocus();
    if (!pendingFocus?.messageId) {
      return;
    }
    let attempts = 0;
    let timer = 0;
    const tryFocus = () => {
      if (applyConversationFocus(pendingFocus.messageId, pendingFocus.prompt)) {
        return;
      }
      attempts += 1;
      if (attempts < 10) {
        timer = window.setTimeout(tryFocus, 300);
      }
    };
    timer = window.setTimeout(tryFocus, 150);
    return () => {
      if (timer) {
        window.clearTimeout(timer);
      }
    };
  }, [messagesScrollKey, sessionId, takePendingConversationFocus]);

  function handlePendingLaunch(launch: PendingSessionLaunch) {
    const content = launch.content.trim();
    const workOrderMode = workOrderGenerationEnabled ? workOrderGenerationIntentMode(content) : null;
    if (workOrderMode === "direct") {
      void directGenerateProductionWorkOrders(content);
      return;
    }
    if (workOrderMode === "preview") {
      openProductionWorkOrderGenerationPanel(content, "inline");
      return;
    }
    queuePreparedMessage(content, launch.attachments ?? [], launch.displayContent);
  }

  useEffect(() => {
    const pendingLaunch = takePendingLaunch(sessionId);
    if (pendingLaunch) {
      handlePendingLaunch(pendingLaunch);
    }
  }, [sessionId, takePendingLaunch]);

  useEffect(() => {
    setApprovalBootstrapReady(!approvalBootstrapEnabled);
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, sessionId]);

  useEffect(() => {
    const storedPending = readStoredMoldOutsourcePrompt(sessionId);
    pendingMoldOutsourcePromptRef.current = storedPending;
    setPendingMoldOutsourcePrompt(storedPending);
    const storedPartProcessingPartNo = readStoredPartProcessingPrompt(sessionId);
    pendingPartProcessingPartNoRef.current = storedPartProcessingPartNo;
    setPendingPartProcessingPartNo(storedPartProcessingPartNo);
  }, [sessionId]);

  useEffect(() => {
    if (!capability.buyerTasks) {
      setProcurementSuppliers([]);
      return;
    }
    let cancelled = false;
    void listProcurementSuppliers()
      .then((items) => {
        if (!cancelled) {
          setProcurementSuppliers(items);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setProcurementSuppliers([]);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [capability.buyerTasks]);

  useEffect(() => {
    if (!approvalBootstrapEnabled || !effectiveRoleResidentKey) {
      return;
    }
    const bootstrapKey = `${sessionId}:${effectiveRoleResidentKey}`;
    if (approvalBootstrapRef.current === bootstrapKey) {
      return;
    }
    approvalBootstrapRef.current = bootstrapKey;
    setWorkflowSubmitting(true);
    void bootstrapProcurementApproval(sessionId)
      .then(() => {
        touchSession(sessionId);
        setApprovalBootstrapReady(true);
        return refreshSessionEventsAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        setApprovalBootstrapReady(true);
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "主管审批待办读取失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, onSessionEventsRefresh, sessionId, touchSession]);

  useEffect(() => {
    const stream = messageStreamRef.current;
    if (!stream) {
      return;
    }
    const frame = window.requestAnimationFrame(() => {
      stream.scrollTop = stream.scrollHeight;
    });
    return () => window.cancelAnimationFrame(frame);
  }, [messagesScrollKey, sessionId]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || busy || uploadingFile) {
      return;
    }
    setDraft("");
    if (todoOnly) {
      void openTodoInputInChat(content, pendingAttachments);
      return;
    }
    const pendingMoldNo = !pendingAttachments.length
      ? resolvePendingMoldWholeOutsourceFollowup({
          content,
          messages: messagesRef.current,
          pendingPrompt:
            pendingMoldOutsourcePromptRef.current || readStoredMoldOutsourcePrompt(sessionId),
          extractMoldNo: extractMoldNoFromText,
          moldWholeOutsourceIntent,
          requireBareContent: true,
        })
      : null;
    if (pendingMoldNo) {
      appendLocalMessage("user", content);
      setPendingMoldOutsourcePromptValue(false);
      openMoldWholeOutsourceConfirmation(pendingMoldNo);
      return;
    }
    const workOrderMode = workOrderGenerationEnabled ? workOrderGenerationIntentMode(content) : null;
    if (workOrderMode === "direct") {
      void directGenerateProductionWorkOrders(content);
      return;
    }
    if (workOrderMode === "preview") {
      openProductionWorkOrderGenerationPanel(content, "inline");
      return;
    }
    dismissWorkOrderGenerationPanelForMessage(content);
    queuePreparedMessage(content, pendingAttachments);
  }

  function handleAttachClick() {
    fileInputRef.current?.click();
  }

  function handleRemoveAttachment(index: number) {
    setPendingAttachments((current) => current.filter((_, itemIndex) => itemIndex !== index));
  }

  async function uploadProductionCostSheet(file: File) {
    const validationMessage = productionUploadValidationMessage("cost_sheet", file.name);
    if (validationMessage) {
      appendLocalAssistantMessage(validationMessage, "核算清单预览");
      return;
    }
    const response = await previewProductionCostSheet(sessionId, file);
    const responseRecord = getRecord(response) ?? {};
    const messageRecord = getRecord(responseRecord.message);
    const messageId = getString(responseRecord.messageId) ?? getString(messageRecord?.id) ?? "";
    const preview = normalizeCostSheetPreview(response, file.name, messageId);
    if (messageId) {
      setCostSheetPreviewsByMessageId((current) => ({
        ...current,
        [messageId]: preview,
      }));
    }
    touchSession(sessionId);
  }

  async function uploadDesignSheet(file: File) {
    const uploadSheetType = designUploadSheetTypeForFile(file, designSheetType);
    if (todoOnly) {
      const uploadTitle = `${designUploadActionLabel(uploadSheetType)}: ${file.name}`;
      const session = await createSession(
        uploadTitle,
        effectiveRoleResidentKey
          ? {
              roleContextKey: effectiveRoleResidentKey,
              roleContextLabel: effectiveRoleLabel,
              roleContextTitle:
                getString(effectiveSessionState?.roleResidentTitle) ??
                getString(effectiveSessionState?.roleContextTitle) ??
                undefined,
            }
          : {},
      );
      addSession({
        sessionId: session.session_id,
        title: session.title ?? uploadTitle,
        roleResidentKey: effectiveRoleResidentKey || undefined,
        conversationKind: "chat",
        updatedAt: sessionSummaryUpdatedAt(session) ?? new Date().toISOString(),
      });
      await parseProcurementDesignUpload(session.session_id, file, uploadSheetType);
      touchSession(session.session_id);
      router.push(currentRoleSessionPath(session.session_id));
      return;
    }

    try {
      await parseProcurementDesignUpload(sessionId, file, uploadSheetType);
      touchSession(sessionId);
      return;
    } catch (error) {
      if (!isMissingSessionError(error)) {
        throw error;
      }
    }

    const resident = await ensureRoleResidentSession("design_user");
    addSession({
      sessionId: resident.session_id,
      title: resident.title ?? "设计人员常驻会话",
      roleResidentKey: "design_user",
    });
    await parseProcurementDesignUpload(resident.session_id, file, uploadSheetType);
    touchSession(resident.session_id);
    router.replace(replaceSessionIdInCurrentUrl(resident.session_id));
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    if (designUploadEnabled) {
      setDesignSheetType(designUploadSheetTypeForFile(file, designSheetType));
      setUploadingFile(true);
      void uploadDesignSheet(file)
        .catch((error: unknown) => {
          appendLocalAssistantMessage(
            error instanceof Error
              ? error.message
              : settings.language === "en-US"
                ? "Design upload failed"
                : "设计上传失败",
            settings.language === "en-US" ? "Design upload failed" : "设计上传失败",
          );
        })
        .finally(() => setUploadingFile(false));
      return;
    }
    if (moldZipUploadEnabled) {
      setUploadingFile(true);
      const currentProductionUploadType = productionUploadType;
      const uploadTask =
        currentProductionUploadType === "cost_sheet"
          ? uploadProductionCostSheet(file)
          : uploadProductionMoldZip(file);
      void uploadTask
        .catch((error: unknown) => {
          const message =
            error instanceof Error
              ? error.message
              : currentProductionUploadType === "cost_sheet"
                ? "核算清单预览请求失败。"
                : "模具 ZIP 导入请求失败。";
          if (currentProductionUploadType === "mold_zip") {
            markMoldZipImportFailed(file.name, message);
          }
          appendLocalAssistantMessage(message, currentProductionUploadType === "cost_sheet" ? "核算清单预览" : "模具ZIP导入");
        })
        .finally(() => setUploadingFile(false));
    }
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) {
      return;
    }
    event.preventDefault();
    event.currentTarget.form?.requestSubmit();
  }

  function submitReceiveSiteAssignments(assignments: ReceiveSiteAssignment[]) {
    setWorkflowSubmitting(true);
    void submitProcurementReceiveSites(sessionId, assignments)
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "收货点提交失败",
          "收货点提交失败",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function refreshApprovalInbox() {
    if (!approvalBootstrapEnabled) {
      return;
    }
    setWorkflowSubmitting(true);
    void bootstrapProcurementApproval(sessionId)
      .then(() => {
        touchSession(sessionId);
        return refreshSessionEventsAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "审批待办刷新失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function openApprovalTodo(row: ApprovalTodoRow) {
    approvalDetailOpenAfterSeqRef.current = events.reduce((maxSeq, event) => Math.max(maxSeq, event.seq), 0);
    setWorkflowSubmitting(true);
    void openProcurementApprovalDetail(sessionId, approvalOpenPayload(row))
      .then(() => {
        touchSession(sessionId);
        return refreshSessionEventsAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "审批详情打开失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function openEmbeddedOutsourceChoiceCard(values: Record<string, unknown>) {
    const outsourceRows = getRecordArray(values.outsourceRows);
    if (!outsourceRows.length) {
      appendLocalAssistantMessage("当前预排方案没有可选择的委外建议或委外工序。", "委外选择预览");
      return;
    }
    const supplierCandidates = getRecordArray(values.supplierCandidates);
    const title = getString(values.title) ?? "预排产方案";
    const supplierError = getString(values.supplierError);
    const outsourceOptions = outsourceRows.slice(0, 50).map((row, index) => {
      const target = String(row.target ?? `委外工序 ${index + 1}`);
      const windowText = String(row.window ?? "-");
      const reason = String(row.reason ?? "-");
      const value = String(row.key ?? target);
      return {
        label: target,
        value,
        description: `${windowText}；${reason}`,
      };
    });
    const selectedOutsourceKeys = outsourceOptions.map((option) => String(option.value)).filter(Boolean);
    const supplierOptions = [
      { label: supplierError ? `暂不指定供应商（${supplierError}）` : "暂不指定供应商", value: "" },
      ...supplierCandidates.slice(0, 100).map((supplier) => {
        const name = String(supplier.name ?? "-");
        const code = String(supplier.code ?? "").trim();
        const type = String(supplier.type ?? "supplier") === "outsource" ? "委外加工商" : "供应商";
        return {
          label: code ? `${name}（${code}）` : name,
          value: String(supplier.id ?? name),
          description: type,
        };
      }),
    ];
    const interaction: InteractionRequest = {
      id: `embedded-outsource-choice-${Date.now()}`,
      type: "form",
      actionType: "embedded.outsource.choose",
      title: "选择委外处理",
      message: "先记录人工选择；如选择接受建议，会继续打开委外确认卡。确认前不会写入排产系统。",
      riskLevel: "medium",
      submitLabel: "记录选择（不落库）",
      values: {
        title,
        sessionId: values.sessionId,
        outsourceRows,
        supplierCandidates,
        decision: "accept",
        outsourceKey: String(outsourceOptions[0]?.value ?? ""),
        selectedOutsourceKeys,
        supplierId: "",
        reason: "",
      },
      schema: [
        {
          name: "decision",
          label: "处理方式",
          type: "select",
          options: [
            { label: "接受委外建议", value: "accept" },
            { label: "暂不委外", value: "ignore" },
            { label: "待人工复核", value: "review" },
          ],
        },
        {
          name: "selectedOutsourceKeys",
          label: "委外工序",
          type: "checkbox-group",
          options: outsourceOptions,
        },
        {
          name: "supplierId",
          label: "候选供应商",
          type: "select",
          options: supplierOptions,
        },
        {
          name: "reason",
          label: "处理原因",
          type: "textarea",
        },
      ],
    };
    appendLocalAssistantMessage(
      `已列出 ${outsourceRows.length} 条委外建议/委外工序，可先选择处理意见。当前仅记录预览，不写入排产系统。`,
      "委外选择预览",
      undefined,
      interaction,
    );
  }

  function openSchedulingViewCard(view: "gantt" | "machine_schedule" | "urgent_order", content: string) {
    const title = view === "gantt" ? "甘特图" : view === "machine_schedule" ? "机台排程" : "紧急插单";
    const submitLabel = view === "gantt" ? "打开甘特图" : view === "machine_schedule" ? "打开机台排程" : "打开紧急插单";
    const machine = view === "machine_schedule" ? extractSchedulingMachineFromText(content) : null;
    const query =
      view === "machine_schedule"
        ? {
            ...schedulingContext,
            ...(machine ? { resource: machine, machine } : {}),
            fromAgent: "1",
            readOnly: "1",
          }
        : view === "gantt"
          ? {
              ...schedulingContext,
              fromAgent: "1",
              readOnly: "1",
            }
        : {
            ...schedulingContext,
            fromAgent: "1",
          };
    const message =
      view === "urgent_order"
        ? "将在当前页面打开紧急插单弹窗，请在弹窗内确认后再提交。"
        : "将在当前页面打开只读查看窗口，不会提交排产调整。";
    const interaction: InteractionRequest = {
      id: `scheduling-view-open-${view}-${Date.now()}`,
      type: "form",
      actionType: "scheduling.view.open",
      title: `${view === "urgent_order" ? "打开" : "查看"}${title}`,
      message,
      riskLevel: "low",
      submitLabel,
      values: {
        view,
        title,
        query,
      },
    };
    appendLocalAssistantMessage(
      `可以，点击下方按钮即可在弹窗中${view === "urgent_order" ? "打开" : "查看"}${title}。`,
      "排产查看",
      undefined,
      interaction,
    );
  }

  function openSchedulingViewDialog(values: Record<string, unknown>) {
    const result = requestSchedulingView(values);
    if (result.ok) {
      return;
    }
    if (result.reason === "unsupported") {
      appendLocalAssistantMessage("暂不支持这个排产视图。", "排产查看");
      return;
    }
    appendLocalAssistantMessage("当前不在 management-system 内嵌会话中，无法打开排产弹窗。", "排产查看");
  }

  async function openExceptionReportCard(content: string) {
    await openProductionExceptionReportCardAction({
      content,
      schedulingContext,
      appendUserMessage: (message) => appendLocalMessage("user", message),
      appendAssistantMessage: appendLocalAssistantMessage,
    });
  }

  async function openOutsourceExceptionReportCard(content: string) {
    await openOutsourceExceptionReportCardAction({
      content,
      outsourceContext,
      levelOptions: exceptionLevelOptions(),
      appendUserMessage: (message) => appendLocalMessage("user", message),
      appendAssistantMessage: appendLocalAssistantMessage,
    });
  }

  async function openProcurementExceptionReportCard(content: string) {
    await openProcurementExceptionReportCardAction({
      content,
      procurementContext,
      ensureOrders: purchaseWorkbench.ensureOrders,
      levelOptions: exceptionLevelOptions(),
      appendUserMessage: (message) => appendLocalMessage("user", message),
      appendAssistantMessage: appendLocalAssistantMessage,
    });
  }

  function openSupplierOrderExceptionReportCard(order: ProcurementOrderAssignment) {
    openSupplierOrderExceptionReportCardAction({
      order,
      supplierOrderSession,
      supplierOrderTimelineItems,
      levelOptions: exceptionLevelOptions(),
      appendAssistantMessage: appendLocalAssistantMessage,
    });
  }

  function openSchedulingOutsourceModalCard(content: string) {
    appendLocalMessage("user", content);
    const scope = schedulingOutsourceScopeFromText(content);
    const order = extractSchedulingOrderFromText(content) ?? schedulingContext.order;
    const mold = extractMoldNoFromText(content) ?? schedulingContext.mold;
    const part = extractPartNoFromText(content, mold) ?? schedulingContext.part;
    const scopeTitle = scope === "operation" ? "工序委外" : scope === "part" ? "零件委外" : "批次委外";
    const scopeHint =
      scope === "operation"
        ? "将优先带入工序委外视图。"
        : scope === "part"
          ? "将优先带入零件委外视图。"
          : "可在弹窗里选择零件委外或工序委外。";
    const interaction: InteractionRequest = {
      id: `scheduling-outsource-batch-open-${Date.now()}`,
      type: "form",
      actionType: "scheduling.outsource_modal.open",
      title: `打开排产${scopeTitle}弹窗`,
      message: `将在当前页面打开排产工作台的${scopeTitle}弹窗。${scopeHint}`,
      riskLevel: "low",
      submitLabel: `打开${scopeTitle}弹窗`,
      values: {
        view: "outsource_batch",
        title: scopeTitle,
        ...(order ? { order } : {}),
        ...(mold ? { mold } : {}),
        ...(part ? { part } : {}),
        query: {
          ...schedulingContext,
          modal: "outsource-batch",
          ...(order ? { order } : {}),
          ...(mold ? { mold, mold_no: mold } : {}),
          ...(part ? { part, part_no: part } : {}),
          ...(scope ? { outsource_scope: scope } : {}),
          fromAgent: "1",
        },
      },
    };
    appendLocalAssistantMessage(
      `可以，点击下方按钮会打开排产工作台里的${scopeTitle}弹窗；具体选择和提交仍在弹窗内完成。`,
      "排产委外",
      undefined,
      interaction,
    );
  }

  function openSchedulingRouteAdjustmentModalCard(content: string) {
    appendLocalMessage("user", content);
    const order = extractSchedulingOrderFromText(content) ?? schedulingContext.order;
    const mold = extractMoldNoFromText(content) ?? schedulingContext.mold;
    const part = extractPartNoFromText(content, mold) ?? schedulingContext.part;
    const query = {
      ...schedulingContext,
      modal: "route-adjustment",
      ...(order ? { order, work_id: order } : {}),
      ...(mold ? { mold, mold_no: mold } : {}),
      ...(part ? { part, part_no: part } : {}),
      fromAgent: "1",
    };
    const interaction: InteractionRequest = {
      id: `scheduling-route-adjustment-open-${Date.now()}`,
      type: "form",
      actionType: "scheduling.route_adjustment_modal.open",
      title: "打开工艺路线调整弹窗",
      message: "将在当前页面打开排产工艺路线调整弹窗。请先选择需要修改工序的工单，再选择当前工序、目标工艺和调整原因。",
      riskLevel: "medium",
      submitLabel: "打开工艺路线调整",
      values: {
        view: "route_adjustment",
        title: "工艺路线调整",
        ...(order ? { order, workId: order, work_id: order } : {}),
        ...(mold ? { mold } : {}),
        ...(part ? { part } : {}),
        query,
      },
    };
    appendLocalAssistantMessage(
      "可以，点击下方按钮会打开工艺路线调整弹窗；先选工单，再选择要调整的工序和目标工艺。",
      "工艺路线调整",
      undefined,
      interaction,
    );
  }

  function openMoldWholeOutsourceConfirmation(moldNo: string) {
    appendLocalAssistantMessage(
      [`请确认是否发起整套模具委外。`, `模具号：${moldNo}`].join("\n"),
      "模具委外",
      undefined,
      moldWholeOutsourceConfirmationInteraction(moldNo),
    );
  }

  function openMoldWholeOutsourceFromChat(content: string) {
    appendLocalMessage("user", content);
    const moldNo = extractMoldNoFromText(content);
    if (!moldNo) {
      setPendingMoldOutsourcePromptValue(true);
      appendLocalAssistantMessage(
        "要发起哪套模具的整套委外？请告诉我模具号，例如：M250238-P4。",
        "模具委外",
      );
      return;
    }
    setPendingMoldOutsourcePromptValue(false);
    openMoldWholeOutsourceConfirmation(moldNo);
  }

  async function executeMoldWholeOutsource(values: Record<string, unknown>, interactionKey: string) {
    setWorkflowSubmitting(true);
    try {
      const submitted = await executeMoldWholeOutsourceAction({
        values,
        appendAssistantMessage: appendLocalAssistantMessage,
      });
      if (submitted) {
        markInteractionSubmitted(interactionKey);
        touchSession(sessionId);
      }
    } finally {
      setWorkflowSubmitting(false);
    }
  }

  async function executeProductionExceptionReport(values: Record<string, unknown>, interactionKey: string) {
    const sourceType = getString(values.sourceType);
    if (sourceType === "purchase") {
      setWorkflowSubmitting(true);
      setSubmittingInteractionKey(interactionKey);
      try {
        const submitted = await submitProcurementExceptionReport({
          values,
          levelOptions: exceptionLevelOptions(),
          appendAssistantMessage: appendLocalAssistantMessage,
        });
        if (submitted) {
          setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
          touchSession(sessionId);
        }
      } finally {
        setSubmittingInteractionKey(null);
        setWorkflowSubmitting(false);
      }
      return;
    }
    setWorkflowSubmitting(true);
    setSubmittingInteractionKey(interactionKey);
    try {
      const submitted =
        sourceType === "outsourcing"
          ? await submitOutsourceExceptionReport({
              values,
              levelOptions: exceptionLevelOptions(),
              appendAssistantMessage: appendLocalAssistantMessage,
            })
          : await submitProductionExceptionReport({
              values,
              levelOptions: exceptionLevelOptions(),
              appendAssistantMessage: appendLocalAssistantMessage,
            });
      if (submitted) {
        setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
        touchSession(sessionId);
      }
    } finally {
      setSubmittingInteractionKey(null);
      setWorkflowSubmitting(false);
    }
  }

  async function executeSupplierOrderExceptionReport(values: Record<string, unknown>, interactionKey: string) {
    setWorkflowSubmitting(true);
    setSubmittingInteractionKey(interactionKey);
    try {
      const submitted = await submitSupplierOrderExceptionReport({
        values,
        levelOptions: exceptionLevelOptions(),
        appendAssistantMessage: appendLocalAssistantMessage,
      });
      if (submitted) {
        setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
        touchSession(sessionId);
      }
    } finally {
      setSubmittingInteractionKey(null);
      setWorkflowSubmitting(false);
    }
  }

  function openSchedulingWriteConfirmationCard(
    actionType: "scheduling.formal_schedule.confirm" | "scheduling.batch_schedule.confirm" | "scheduling.outsource.confirm",
    values: Record<string, unknown>,
  ) {
    const idempotencyKey = schedulingIdempotencyKey(actionType, values);
    const order = getString(values.order) ?? getString(values.orderNo) ?? getString(values.order_no);
    const part = getString(values.part) ?? getString(values.partNo) ?? getString(values.part_no);
    const orders = Array.isArray(values.orders) ? values.orders.filter((item) => item) : [];
    const batchScope = getString(values.batchScope);
    const selectedOutsource = getRecord(values.selectedOutsource);
    const target = getString(values.target) ?? getString(selectedOutsource?.target);
    const supplier =
      getString(values.supplier) ??
      getString(values.supplierName) ??
      getString(values.supplierId) ??
      getString(values.supplier_id);
    const scopeItems = [
      actionType === "scheduling.batch_schedule.confirm" && orders.length > 0 ? `工单 ${orders.length} 张` : null,
      actionType === "scheduling.batch_schedule.confirm" && orders.length === 0 && batchScope === "pending_orders"
        ? "当前待排产工单"
        : null,
      order ? `工单 ${order}` : null,
      part ? `零件 ${part}` : null,
      target ? `委外目标 ${target}` : null,
      actionType === "scheduling.outsource.confirm" && supplier ? `供应商 ${supplier}` : null,
    ].filter(Boolean);
    const title =
      actionType === "scheduling.outsource.confirm"
        ? "确认委外处理"
        : actionType === "scheduling.batch_schedule.confirm"
          ? "确认批量正式排产"
          : "确认正式排产";
    const submitLabel =
      actionType === "scheduling.outsource.confirm"
        ? "确认委外处理"
        : actionType === "scheduling.batch_schedule.confirm"
          ? "确认批量正式排产"
          : "确认正式排产";
    const actionHint =
      actionType === "scheduling.outsource.confirm"
        ? "确认后会提交委外处理。"
        : actionType === "scheduling.batch_schedule.confirm"
          ? "确认后会把选中的工单提交到正式排产。"
          : "确认后会把该工单提交到正式排产。";
    const interaction: InteractionRequest = {
      id: `${actionType}-${Date.now()}`,
      type: "approval",
      actionType,
      title,
      message: [
        actionHint,
        "未确认前不会写入排产结果。",
        scopeItems.length ? `请核对：${scopeItems.join(" / ")}。` : "请核对下方排产信息。",
      ].join("\n"),
      riskLevel: "high",
      submitLabel,
      values: {
        ...values,
        actionType,
        idempotencyKey,
        confirmationSource: "frontend_interaction_card",
      },
      options: [{ label: submitLabel, value: "confirm", description: "确认无误后提交" }],
    };
    appendLocalAssistantMessage(
      [
        "请核对下方排产信息。",
        "确认无误后点击按钮；如果信息不对，可以直接忽略这张卡片。",
      ].join("\n"),
      "排产确认",
      undefined,
      interaction,
    );
  }

  function maybeOpenSchedulingSelectionConfirmation(submission: InteractionSubmission, values: Record<string, unknown>) {
    const selectedValue = String(values.selectedValue ?? submission.value ?? "").trim();
    if (selectedValue === "formal_schedule") {
      openSchedulingWriteConfirmationCard("scheduling.formal_schedule.confirm", {
        ...values,
        selectedValue,
        action: values.action ?? "run",
      });
      return true;
    }
    if (selectedValue === "batch_schedule") {
      openSchedulingWriteConfirmationCard("scheduling.batch_schedule.confirm", {
        ...values,
        selectedValue,
        action: values.action ?? "run",
      });
      return true;
    }
    return false;
  }

  function handleEmbeddedOutsourceChoice(values: Record<string, unknown>, interactionKey: string) {
    const outsourceRows = getRecordArray(values.outsourceRows);
    const supplierCandidates = getRecordArray(values.supplierCandidates);
    const decision = String(values.decision ?? "accept");
    const selectedKey = String(values.outsourceKey ?? "");
    const selectedOutsourceKeys = Array.isArray(values.selectedOutsourceKeys)
      ? (values.selectedOutsourceKeys as unknown[])
      : null;
    const selectedKeys = selectedOutsourceKeys
      ? selectedOutsourceKeys.map((item: unknown) => String(item)).filter(Boolean)
      : selectedKey
        ? [selectedKey]
        : [];
    const supplierId = String(values.supplierId ?? "");
    const selectedRows = outsourceRows.filter((row) => selectedKeys.includes(String(row.key ?? row.target ?? "")));
    const effectiveSelectedRows = selectedRows.length ? selectedRows : selectedOutsourceKeys ? [] : outsourceRows.slice(0, 1);
    const selectedRow = effectiveSelectedRows[0] ?? {};
    const selectedSupplier = supplierCandidates.find((supplier) => String(supplier.id ?? "") === supplierId);
    const decisionText =
      decision === "ignore" ? "暂不委外" : decision === "review" ? "待人工复核" : "接受委外建议";
    const supplierName = selectedSupplier
      ? `${String(selectedSupplier.name ?? "-")}${
          selectedSupplier.code ? `（${String(selectedSupplier.code)}）` : ""
        }`
      : "暂不指定";
    const reason = String(values.reason ?? "").trim() || "-";
    const widget: MessageWidget = {
      id: `embedded-outsource-choice-result-${Date.now()}`,
      type: "scheduling.outsource.selection.preview",
      title: "委外人工选择预览",
      subtitle: "阶段4先记录选择，确认前不执行 machine-schedule/outsource 写入",
      badges: ["委外建议", "未落库"],
      stats: [
        { label: "处理方式", value: decisionText },
        { label: "已选委外", value: effectiveSelectedRows.length },
        { label: "候选供应商", value: supplierName },
        { label: "写入状态", value: "未写入排产系统" },
      ],
      sections: [
        {
          title: "选择明细",
          columns: [
            { key: "target", label: "目标" },
            { key: "resource", label: "设备/资源" },
            { key: "windowStart", label: "开始时间" },
            { key: "windowEnd", label: "结束时间" },
            { key: "reason", label: "建议原因" },
            { key: "choiceReason", label: "人工原因" },
          ],
          rows: effectiveSelectedRows.map((row) => ({
            target: row.target ?? "-",
            resource: row.resource ?? "-",
            windowStart: formatPreplanFullMinute(getString(row.windowStart) ?? getString(row.start)),
            windowEnd: formatPreplanFullMinute(getString(row.windowEnd) ?? getString(row.end)),
            window: row.window ?? "-",
            reason: row.reason ?? "-",
            choiceReason: reason,
          })),
          total: effectiveSelectedRows.length,
          unit: "条",
        },
      ],
    };
    appendLocalAssistantMessage(
      [
        "已记录本次委外人工选择预览。",
        `处理方式：${decisionText}`,
        `委外目标：已选 ${effectiveSelectedRows.length} 条`,
        `候选供应商：${supplierName}`,
        `原因：${reason}`,
        decision === "accept"
          ? "注意：下一步会打开委外确认卡，确认前不会写入排产系统。"
          : "注意：本次未写入排产系统。",
      ].join("\n"),
      "委外选择预览",
      [widget],
    );
    setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
    if (decision === "accept" && effectiveSelectedRows.length > 0) {
      openSchedulingWriteConfirmationCard("scheduling.outsource.confirm", {
        ...values,
        action: "outsource_operation",
        target: selectedRow.target ?? null,
        resource: selectedRow.resource ?? null,
        window: selectedRow.window ?? null,
        selectedOutsource: selectedRow,
        selectedOutsourceRows: effectiveSelectedRows,
        selectedSupplier: selectedSupplier ?? null,
        supplierId: supplierId || null,
        supplierName: selectedSupplier?.name ?? null,
        reason,
      });
    }
    touchSession(sessionId);
  }

  function uniqueNonEmptyStrings(items: unknown[]) {
    const result: string[] = [];
    const seen = new Set<string>();
    for (const item of items) {
      const text = getString(item);
      if (!text || text === "-") {
        continue;
      }
      if (!seen.has(text)) {
        seen.add(text);
        result.push(text);
      }
    }
    return result;
  }

  function schedulingPartWithMold(mold: string | null | undefined, part: string | null | undefined) {
    const normalizedPart = part?.trim();
    const normalizedMold = mold?.trim();
    if (!normalizedPart) {
      return null;
    }
    if (normalizedMold && !normalizedPart.startsWith(`${normalizedMold}-`)) {
      return `${normalizedMold}-${normalizedPart}`;
    }
    return normalizedPart;
  }

  function openFormalScheduleFromEmbeddedPreplan(values: Record<string, unknown>) {
    const preplanRows = getRecordArray(values.preplanRows);
    const timelineRows = getRecordArray(getRecord(values.timelineSection)?.rows);
    const operationRows = getRecordArray(getRecord(values.operationSection)?.rows);
    const rows = preplanRows.length ? preplanRows : timelineRows.length ? timelineRows : operationRows;
    const explicitOrder = getString(values.order);
    const requestedOrders = uniqueNonEmptyStrings(Array.isArray(values.requestedOrders) ? values.requestedOrders : []);
    const rowOrders = uniqueNonEmptyStrings(rows.map((row) => row.order));
    const orders = uniqueNonEmptyStrings([
      explicitOrder,
      ...(requestedOrders.length ? requestedOrders : rowOrders),
    ]);

    if (orders.length > 1) {
      openSchedulingWriteConfirmationCard("scheduling.batch_schedule.confirm", {
        ...values,
        orders,
        batchScope: "explicit_orders",
        action: "run",
        preplanSessionId: values.sessionId,
        preplanSource: "embedded_preplan",
      });
      return;
    }

    const order = explicitOrder ?? orders[0];
    if (!order) {
      appendLocalAssistantMessage(
        "预排结果里没有可用于正式排产的工单号，请重新生成预排产或直接说“对当前待排产工单做批量排产”。",
        "排产确认",
      );
      return;
    }
    const matchingRow = rows.find((row) => getString(row.order) === order) ?? rows[0];
    const mold = getString(values.mold) ?? getString(matchingRow?.mold);
    const part =
      schedulingPartWithMold(mold, getString(values.part)) ??
      schedulingPartWithMold(mold, getString(values.partNo)) ??
      schedulingPartWithMold(mold, getString(matchingRow?.part));
    openSchedulingWriteConfirmationCard("scheduling.formal_schedule.confirm", {
      ...values,
      order,
      mold,
      part,
      action: "run",
      preplanSessionId: values.sessionId,
      preplanSource: "embedded_preplan",
    });
  }

  function openEmbeddedPreplanModal(submission: InteractionSubmission, values: Record<string, unknown>) {
    const selectedValue = String(submission.value ?? "operations");
    if (selectedValue === "outsourceChoice") {
      openEmbeddedOutsourceChoiceCard(values);
      return;
    }
    if (selectedValue === "formalSchedule") {
      openFormalScheduleFromEmbeddedPreplan(values);
      return;
    }
    const selected = selectedValue as EmbeddedPreplanModalKind;
    const stats = getRecordArray(values.stats);
    const title = getString(values.title) ?? "预排产分析";
    const section =
      selected === "timeline"
        ? getRecord(values.timelineSection)
        : selected === "outsource"
          ? getRecord(values.outsourceSection)
          : getRecord(values.operationSection);
    const supplierSection = selected === "outsource" ? getRecord(values.supplierSection) : null;
    const fallbackTitle =
      selected === "timeline" ? "预排时间线" : selected === "outsource" ? "委外判断" : "工序明细";
    setEmbeddedPreplanModal({
      kind: selected,
      title: `${title} - ${fallbackTitle}`,
      stats: stats as NonNullable<MessageWidget["stats"]>,
      sections: section
        ? [
            section as NonNullable<MessageWidget["sections"]>[number],
            ...(supplierSection ? [supplierSection as NonNullable<MessageWidget["sections"]>[number]] : []),
          ]
        : [
            {
              title: fallbackTitle,
              rows: [],
              emptyText: selected === "outsource" ? "本次预排没有委外工序或额外委外建议" : "暂无预排明细",
            },
          ],
    });
  }

  function resolveStandardInteractionRequest(actionType: string, values: Record<string, unknown>) {
    if (actionType === "procurement.approval.detail.open") {
      approvalDetailOpenAfterSeqRef.current = events.reduce((maxSeq, event) => Math.max(maxSeq, event.seq), 0);
    }
    return (
      procurementConversationInteractionRequest(actionType, sessionId, values) ??
      accountPermissionInteractionRequest(actionType, sessionId, values) ??
      schedulingConversationInteractionRequest(actionType, sessionId, values)
    );
  }

  function handleInteractionSubmit(submission: InteractionSubmission) {
    submitConversationInteraction(submission, {
      sessionId,
      getInteractionState,
      markSubmitted: markInteractionSubmitted,
      appendAssistantMessage: appendLocalAssistantMessage,
      touchSession,
      setWorkflowSubmitting,
      setSubmittingInteractionKey,
      prepareValues: prepareSessionConversationInteractionValues,
      resolveLocalAction: (context) =>
        resolveSessionConversationLocalAction(context, {
          sessionId,
          markInteractionSubmitted,
          appendAssistantMessage: appendLocalAssistantMessage,
          touchSession,
          queuePreparedMessage,
          openEmbeddedPreplanModal,
          handleEmbeddedOutsourceChoice,
          openSchedulingViewDialog,
          executeProductionExceptionReport,
          executeSupplierOrderExceptionReport,
          executeMoldWholeOutsource,
          maybeOpenSchedulingSelectionConfirmation,
        }),
      resolveStandardRequest: resolveStandardInteractionRequest,
      handleRequestSuccess: (context) =>
        handleSessionConversationInteractionRequestSuccess(context, {
          sessionId,
          touchSession,
          refreshSessionEventsAfterAction,
        }),
    });
  }

  return (
    <section className={todoOnly ? "chat-window todo-only" : "chat-window"}>
      {workflowToast ? (
        <div aria-live="polite" className="procurement-toast" role="status">
          <span className="procurement-toast-icon">
            <Check size={16} />
          </span>
          <div>
            <strong>{workflowToast.title}</strong>
            <span className="procurement-toast-step">{workflowToast.step}</span>
            <span>{workflowToast.content}</span>
          </div>
        </div>
      ) : null}
      <div className="message-stream" ref={messageStreamRef}>
        {showRoleSessionContext ? (
          <section className="role-session-context" data-layout={roleWorkbench.layout}>
            <div>
              <strong>{roleWorkbench.title}</strong>
              <span>{roleWorkbench.summary}</span>
            </div>
            {canShowPurchaseWorkbench ? (
              <PurchaseWorkbenchToggleButton
                busy={workflowSubmitting}
                open={purchaseWorkbenchOpen}
                onToggle={purchaseWorkbench.toggleOpen}
              />
            ) : showRoleFeatureLabels ? (
              <div className="role-workspace-features compact" data-layout={roleWorkbench.layout}>
                {roleWorkbench.featureLabels.map((label) => (
                  <span key={label}>{label}</span>
                ))}
              </div>
            ) : null}
          </section>
        ) : null}
        <PurchaseWorkbenchSurface
          busy={workflowSubmitting}
          canShow={canShowPurchaseWorkbench}
          error={purchaseWorkbenchError}
          loading={purchaseWorkbenchLoading}
          open={purchaseWorkbenchOpen}
          quoteItems={allBuyerQuoteTimelineItems}
          receiveSites={buyerReceiveSites}
          selectedQuote={selectedBuyerQuote}
          snapshot={purchaseWorkbenchSnapshot}
          synced={purchaseWorkbenchSynced}
          todoOnly={todoOnly}
          onAction={openPurchaseWorkbenchChat}
          onPublishSplit={publishBuyerTaskInquiry}
          onRefresh={refreshPurchaseWorkbench}
          onSelectQuote={setSelectedBuyerQuote}
          onSubmitQuotes={submitBuyerQuotes}
        />
        {showApprovalInboxPanel && approvalInbox ? (
          <CurrentApprovalInboxPanel
            busy={workflowSubmitting}
            inbox={approvalInbox}
            onOpen={openApprovalTodo}
            onRefresh={refreshApprovalInbox}
          />
        ) : null}
        {visibleTimelineItems.map((item) =>
          item.kind === "message" && isSilentApprovalDetailMessage(item.message) ? (
            <AiRichMessage
              content={item.message.content}
              interaction={item.message.interaction}
              interactionState={getInteractionState(item.message.interaction)}
              autoOpenApprovalDialog={
                approvalDetailOpenAfterSeqRef.current !== null &&
                (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
              }
              key={item.key}
              meta={item.message.meta}
              metrics={item.message.metrics}
              reasoningContent={item.message.reasoningContent}
              role={item.message.role}
              streaming={item.message.streaming}
              uiActions={mergeUiActionsWithSuggestions(
                item.message,
                item.message.id === lastAssistantMessageId ? activeSuggestions : []
              )}
              widgets={item.message.widgets}
              onUiActionClick={handleUiActionClick}
              onInteractionSubmit={handleInteractionSubmit}
            />
          ) : item.kind === "message" ? (
            <article className="message-row" data-role={item.message.role} key={item.key}>
              <div className="message-avatar" data-role={item.message.role}>
                {item.message.role === "assistant" ? <Bot size={17} /> : <UserRound size={17} />}
              </div>
              <div className="message-bubble" data-role={item.message.role}>
                {(() => {
                  const designPreview = designUploadPreviewForMessage(item.message, designUploadPreviews);
                  const costSheetPreview = costSheetPreviewForMessage(item.message, costSheetPreviewsByMessageId);
                  const showWorkOrderGenerationPanel = item.key === workOrderGenerationAnchorKey;
                  const showGeneratedWorkOrderCard = item.key === generatedWorkOrderAnchorKey;
                  return (
                    <>
                      <AiRichMessage
                        content={item.message.content}
                        interaction={item.message.interaction}
                        interactionState={getInteractionState(item.message.interaction)}
                        autoOpenApprovalDialog={
                          approvalDetailOpenAfterSeqRef.current !== null &&
                          (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
                        }
                        beforeInteraction={
                          designPreview ? (
                            <DesignUploadFilePreview preview={designPreview} />
                          ) : costSheetPreview ? (
                            <CostSheetPreviewCard preview={costSheetPreview} onOpen={setSelectedCostSheetPreview} />
                          ) : undefined
                        }
                        meta={item.message.meta}
                        metrics={item.message.metrics}
                        reasoningContent={item.message.reasoningContent}
                        role={item.message.role}
                        streaming={item.message.streaming}
                        uiActions={mergeUiActionsWithSuggestions(
                          item.message,
                          item.message.id === lastAssistantMessageId ? activeSuggestions : []
                        )}
                        widgets={withoutCostSheetPreviewWidgets(item.message.widgets)}
                        onUiActionClick={handleUiActionClick}
                        onInteractionSubmit={handleInteractionSubmit}
                      />
                      {showWorkOrderGenerationPanel ? (
                        <ProductionWorkOrderGenerationCard
                          state={workOrderGenerationPanel}
                          onRefresh={refreshProductionWorkOrderGenerationPanel}
                          onSubmit={submitProductionWorkOrderGeneration}
                          onToggle={toggleProductionWorkOrderCandidate}
                          onToggleAll={toggleAllProductionWorkOrderCandidates}
                        />
                      ) : null}
                      {showGeneratedWorkOrderCard ? <GeneratedWorkOrdersCard state={generatedWorkOrderCard} /> : null}
                    </>
                  );
                })()}
              </div>
            </article>
          ) : item.kind === "supplier-order" ? (
            <article className="message-row workflow-message-row" data-role="assistant" key={item.key}>
              <div className="message-avatar" data-role="assistant">
                <Bot size={17} />
              </div>
              <div className="message-bubble workflow-message-bubble" data-role="assistant">
                <SupplierOrderSessionPanel
                  assignment={item.order}
                  onOpenExceptionReport={openSupplierOrderExceptionReportCard}
                />
              </div>
            </article>
          ) : isPurchaseWorkbenchConversationTimelineItem(item) ? (
            <PurchaseWorkbenchConversationTimelineItemView
              key={item.key}
              item={item}
              onOpen={setSelectedBuyerQuote}
            />
          ) : null
        )}
        {renderMoldZipProgressCard()}
        {!workOrderGenerationAnchorKey ? renderWorkOrderGenerationPanel() : null}
        {!generatedWorkOrderAnchorKey ? renderGeneratedWorkOrderCard() : null}

        <ReceiveSiteActionPanel
          busy={workflowSubmitting}
          groups={receiveSiteGroups}
          onSubmit={submitReceiveSiteAssignments}
          onValidationError={(message) => appendLocalAssistantMessage(message, "收货点选择")}
        />

        {supplierPrompt && supplierForm ? (
          <SupplierInquiryResponsePanel
            busy={workflowSubmitting}
            form={supplierForm}
            prompt={supplierPrompt}
            onFormChange={updateSupplierForm}
            onSubmit={submitSupplierResponse}
          />
        ) : null}
      </div>

      {todoOnly && localMessages.length > 0 ? (
        <div className="todo-notice-list">
          {localMessages.map((message) => (
            <div className="todo-notice" key={message.id}>
              <strong>{message.meta}</strong>
              <span>{message.content}</span>
            </div>
          ))}
        </div>
      ) : null}

      {selectedCostSheetPreview ? (
        <CostSheetPreviewModal
          preview={selectedCostSheetPreview}
          onClose={() => setSelectedCostSheetPreview(null)}
        />
      ) : null}

      {embeddedPreplanModal ? (
        <div className="embedded-preplan-dialog-backdrop" role="presentation" onClick={() => setEmbeddedPreplanModal(null)}>
          <section
            aria-modal="true"
            className="embedded-preplan-dialog"
            role="dialog"
            onClick={(event) => event.stopPropagation()}
          >
            <header className="embedded-preplan-dialog-header">
              <div>
                <span>预排产分析</span>
                <h2>{embeddedPreplanModal.title}</h2>
              </div>
              <button aria-label="关闭" type="button" onClick={() => setEmbeddedPreplanModal(null)}>
                ×
              </button>
            </header>
            {embeddedPreplanModal.stats.length > 0 ? (
              <div className="embedded-preplan-dialog-stats">
                {embeddedPreplanModal.stats.map((stat, index) => (
                  <div key={`${stat.label ?? index}`}>
                    <span>{stat.label ?? ""}</span>
                    <strong>{stat.value ?? "-"}</strong>
                  </div>
                ))}
              </div>
            ) : null}
            <div className="embedded-preplan-dialog-body">
              {embeddedPreplanModal.sections.map((section, sectionIndex) => {
                const columns = getRecordArray(section.columns);
                const rows = getRecordArray(section.rows);
                return (
                  <section className="embedded-preplan-section" key={`${section.title ?? sectionIndex}`}>
                    <div className="embedded-preplan-section-heading">
                      <strong>{section.title ?? "明细"}</strong>
                      <span>
                        共 {section.total ?? rows.length} {section.unit ?? "条"}
                        {section.truncated ? "，已截取展示" : ""}
                      </span>
                    </div>
                    {rows.length > 0 && columns.length > 0 ? (
                      <div className="embedded-preplan-table-wrap">
                        <table className="embedded-preplan-table">
                          <thead>
                            <tr>
                              {columns.map((column, columnIndex) => (
                                <th key={getString(column.key) ?? getString(column.prop) ?? columnIndex}>
                                  {getString(column.label) ?? getString(column.key) ?? getString(column.prop) ?? "-"}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {rows.map((row, rowIndex) => (
                              <tr key={rowIndex}>
                                {columns.map((column, columnIndex) => {
                                  const key = getString(column.key) ?? getString(column.prop) ?? "";
                                  return <td key={`${key}-${columnIndex}`}>{String(row[key] ?? "-")}</td>;
                                })}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <div className="embedded-preplan-empty">{section.emptyText ?? "暂无明细"}</div>
                    )}
                  </section>
                );
              })}
            </div>
          </section>
        </div>
      ) : null}

      {!todoOnly ? (
        <form className="chat-input-bar" onSubmit={handleSubmit}>
        {pendingAttachments.length > 0 ? (
          <div className="composer-attachments">
            {pendingAttachments.map((attachment, index) => (
              <div
                className="composer-attachment-chip"
                key={`${attachment.file_id ?? attachment.relative_path ?? index}:${index}`}
              >
                <span>{attachment.original_filename ?? attachment.relative_path}</span>
                <button
                  aria-label={settings.language === "en-US" ? "Remove file" : "移除文件"}
                  type="button"
                  onClick={() => handleRemoveAttachment(index)}
                >
                  <X size={14} />
                </button>
              </div>
            ))}
          </div>
        ) : null}
        <textarea
          aria-label="输入消息"
          placeholder={
            designUploadEnabled
              ? t(settings, "可上传五金/钢料料单或修模改模图纸，也可以输入设计侧补充说明...")
              : moldZipUploadEnabled
                ? t(settings, "可上传模具 ZIP 或核算清单，导入/预览结果会在会话卡片里显示，也可以输入排产侧问题...")
                : outsourceConversationEnabled
                  ? t(settings, "输入消息，查询委外项目、工单进度或加工商协同状态...")
                  : t(settings, "输入消息，查询采购订单、明细或供应商协同状态...")
          }
          rows={2}
          value={draft}
          onKeyDown={handleComposerKeyDown}
          onChange={(event) => setDraft(event.target.value)}
        />
        <div className="chat-input-footer">
          <div className="chat-input-tools">
            {designUploadEnabled ? (
              <>
                <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计上传类型">
                  {DESIGN_UPLOAD_SHEET_TYPES.map((option) => (
                    <button
                      aria-checked={designSheetType === option.value}
                      className="design-sheet-type-button"
                      data-active={designSheetType === option.value}
                      disabled={busy || uploadingFile}
                      key={option.value}
                      role="radio"
                      type="button"
                      onClick={() => setDesignSheetType(option.value)}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
                <input
                  ref={fileInputRef}
                  hidden
                  type="file"
                  accept={designUploadAccept(designSheetType)}
                  onChange={handleFileChange}
                />
                <button
                  className="chat-icon-button"
                  disabled={busy || uploadingFile}
                  type="button"
                  aria-label={t(settings, designUploadActionLabel(designSheetType))}
                  title={t(settings, designUploadActionLabel(designSheetType))}
                  onClick={handleAttachClick}
                >
                  {uploadingFile ? <Loader2 className="spin" size={18} /> : <Paperclip size={18} />}
                </button>
              </>
            ) : moldZipUploadEnabled ? (
              <>
                <div className="design-sheet-type-toggle" role="radiogroup" aria-label="排产上传类型">
                  {PRODUCTION_UPLOAD_TYPES.map((option) => (
                    <button
                      aria-checked={productionUploadType === option.value}
                      className="design-sheet-type-button"
                      data-active={productionUploadType === option.value}
                      disabled={busy || uploadingFile || (option.value === "mold_zip" && moldZipImportRunning)}
                      key={option.value}
                      role="radio"
                      type="button"
                      onClick={() => setProductionUploadType(option.value)}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
                <input
                  ref={fileInputRef}
                  hidden
                  type="file"
                  accept={productionUploadAccept(productionUploadType)}
                  onChange={handleFileChange}
                />
                <button
                  className="chat-icon-button"
                  disabled={busy || uploadingFile || (productionUploadType === "mold_zip" && moldZipImportRunning)}
                  type="button"
                  aria-label={t(settings, productionUploadActionLabel(productionUploadType))}
                  title={t(settings, productionUploadActionLabel(productionUploadType))}
                  onClick={handleAttachClick}
                >
                  {uploadingFile || (productionUploadType === "mold_zip" && moldZipImportRunning) ? (
                    <Loader2 className="spin" size={18} />
                  ) : (
                    <Paperclip size={18} />
                  )}
                </button>
              </>
            ) : null}
          </div>
          <button
            className="chat-send-button"
            disabled={busy || uploadingFile || !draft.trim()}
            type="submit"
            aria-label={t(settings, "发送")}
          >
            {busy ? <Loader2 className="spin" size={18} /> : <ArrowUp size={18} />}
          </button>
        </div>
        </form>
      ) : null}
    </section>
  );
}
