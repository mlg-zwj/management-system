"use client";

/**
 * 新对话输入页，先创建会话，再跳转到聊天视图。
 */

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState, type ChangeEvent, type KeyboardEvent } from "react";
import {
  AlertTriangle,
  ArrowUp,
  ClipboardList,
  Loader2,
  MessageSquarePlus,
  Paperclip,
  RefreshCw,
  Sparkles,
  Truck,
  X,
} from "lucide-react";
import {
  createSession,
  ensureRoleResidentSession,
  ensureSupplierResidentSession,
  getErpContext,
  importProductionMoldZip,
  listSupplierOrders,
  parseProcurementDesignUpload,
  previewProductionCostSheet,
  type DesignUploadSheetType,
  type ErpContext,
  type ErpRoleResident,
  type ProcurementOrderAssignment,
} from "@/lib/api";
import {
  EMBEDDED_HOST_EVENT,
  ERP_EMBEDDED_HOST,
  ERP_TOKEN_EVENT,
  PENDING_PROMPT_EVENT,
  consumePendingPrompt,
  readEmbeddedHost,
  useAuthSession,
  withEmbeddedErpParams,
} from "@/lib/auth";
import { t } from "@/lib/localization";
import {
  normalizeRoleResidentKey,
  residentCapabilities,
  roleCapabilities,
  roleWorkbenchForRole,
} from "@/lib/roleProfiles";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { createSessionTitle } from "@/lib/settingsBehavior";
import { useLocalSettings } from "@/lib/useLocalSettings";
import { useSessionStore } from "@/stores/session";

const DESIGN_UPLOAD_SHEET_TYPES: Array<{ value: DesignUploadSheetType; label: string }> = [
  { value: "hardware", label: "五金" },
  { value: "steel", label: "钢料" },
  { value: "mold_repair", label: "修模改模" },
];

type ProductionUploadType = "mold_zip" | "cost_sheet";

const PRODUCTION_UPLOAD_TYPES: Array<{ value: ProductionUploadType; label: string }> = [
  { value: "mold_zip", label: "模具 ZIP" },
  { value: "cost_sheet", label: "核算清单" },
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

function productionUploadActionLabel(value: ProductionUploadType) {
  return value === "cost_sheet" ? "上传核算清单" : "上传模具 ZIP";
}

function productionUploadAccept(value: ProductionUploadType) {
  return value === "cost_sheet" ? ".xlsx,.xls" : ".zip,application/zip,application/x-zip-compressed";
}

function localRoleResident(
  key: string,
  label: string,
  title: string,
  isPrimary = false,
): ErpRoleResident {
  return {
    key,
    label,
    title,
    matchedRoleKeys: [],
    matchedPermissions: [],
    source: "local_auth_role",
    isPrimary,
    capabilities: roleCapabilities(key),
    allowedSkills: [],
    proactiveTopics: [],
  };
}

const DEFAULT_BUYER_ROLE_RESIDENT = localRoleResident("purchase_user", "采购人员", "采购人员常驻会话", true);
const SUPPLIER_ROLE_RESIDENT = localRoleResident("supplier", "供应商", "供应商待办工作台", true);
const PAUSED_ROLE_RESIDENT_KEYS = new Set<string>();

const LOCAL_ADMIN_ROLE_RESIDENTS: ErpRoleResident[] = [
  localRoleResident("purchase_user", "采购人员", "采购人员常驻会话", true),
  localRoleResident("purchase_manager", "采购主管", "采购主管常驻会话"),
  localRoleResident("outsource_manager", "委外主管", "委外主管常驻会话"),
  localRoleResident("production_planner", "排产人员", "排产人员常驻会话"),
  localRoleResident("design_user", "设计人员", "设计人员常驻会话"),
  localRoleResident("design_manager", "设计主管", "设计主管常驻会话"),
  localRoleResident("warehouse_user", "仓库人员", "仓库人员常驻会话"),
  localRoleResident("supplier", "供应商", "供应商常驻会话"),
  localRoleResident("processor", "加工方", "加工方常驻会话"),
  localRoleResident("quality_user", "品质人员", "品质人员常驻会话"),
].map((role) => ({
  ...role,
  source: "local_auth_admin",
  isPrimary: role.key === "purchase_user",
}));

type EntryRoleResident = {
  key: string;
  label: string;
  title: string;
};

function getString(source: Record<string, unknown> | null | undefined, key: string) {
  const value = source?.[key];
  return typeof value === "string" ? value : null;
}

function getRecordList(value: unknown): Record<string, unknown>[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.filter(
    (item): item is Record<string, unknown> =>
      Boolean(item) && typeof item === "object" && !Array.isArray(item),
  );
}

function supplierFollowupSessionsFromState(state: Record<string, unknown>) {
  return getRecordList(state.supplier_order_sessions).flatMap((session) => {
    if (typeof session.sessionId !== "string") {
      return [];
    }
    return [
      {
        sessionId: session.sessionId,
        title:
          typeof session.title === "string" && session.title.trim()
            ? session.title
            : "采购跟单",
        roleResidentKey:
          typeof session.roleResidentKey === "string" && session.roleResidentKey.trim()
            ? session.roleResidentKey
            : "supplier",
        conversationKind: "supplier_order" as const,
        hasUnread: session.hasUnread !== false,
        updatedAt: typeof session.updatedAt === "string" ? session.updatedAt : null,
      },
    ];
  });
}

function getQueryText(value: string | null) {
  const trimmed = value?.trim();
  return trimmed ? trimmed : "";
}

function schedulingContextFromSearchParams(searchParams: URLSearchParams) {
  const order = getQueryText(searchParams.get("schedulingOrder") ?? searchParams.get("order"));
  const part = getQueryText(searchParams.get("schedulingPart") ?? searchParams.get("part"));
  const mold = getQueryText(searchParams.get("schedulingMold") ?? searchParams.get("mold"));
  const project = getQueryText(searchParams.get("schedulingProject") ?? searchParams.get("project"));
  const context: Record<string, string> = {};
  if (order) {
    context.lastOrder = order;
    context.order = order;
  }
  if (part) {
    context.lastPart = part;
    context.part = part;
  }
  if (mold) {
    context.lastMold = mold;
    context.mold = mold;
  }
  if (project) {
    context.project = project;
  }
  return Object.keys(context).length ? context : null;
}

function roleResidentLabel(key: string) {
  const labels: Record<string, string> = {
    buyer: "采购人员",
    purchase_user: "采购人员",
    purchase_manager: "采购主管",
    outsource_manager: "委外主管",
    "outsource-manager": "委外主管",
    outsource_supervisor: "委外主管",
    production_outsource_manager: "委外主管",
    production_planner: "排产人员",
    design_user: "设计人员",
    design_approver: "设计主管",
    design_manager: "设计主管",
    warehouse: "仓库人员",
    warehouse_user: "仓库人员",
    supplier: "供应商",
    processor: "加工方",
    quality: "品质人员",
    quality_user: "品质人员",
    production_user: "排产人员",
  };
  return labels[key] ?? key;
}

function roleWorkspaceTitle(role: Pick<EntryRoleResident, "label"> | null) {
  return role ? `${role.label}工作台` : "角色工作台";
}

function roleLongTermTitle(role: Pick<EntryRoleResident, "label" | "title"> | null) {
  if (!role) {
    return null;
  }
  const title = role.title.trim();
  if (title && !title.includes("常驻")) {
    return title;
  }
  return `${role.label}长期对话`;
}

function isPausedRoleResidentKey(roleKey: string) {
  return PAUSED_ROLE_RESIDENT_KEYS.has(roleKey.trim().toLowerCase());
}

function readEntryRoleResident(): EntryRoleResident | null {
  if (typeof window === "undefined") {
    return null;
  }
  const params = new URLSearchParams(window.location.search);
  const key = normalizeRoleResidentKey(
    params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey"),
  );
  if (!key) {
    return null;
  }
  if (isPausedRoleResidentKey(key)) {
    return null;
  }
  const label = getQueryText(params.get("roleLabel") ?? params.get("label")) || roleResidentLabel(key);
  const title = getQueryText(params.get("roleTitle") ?? params.get("title")) || `${label}常驻会话`;
  return { key, label, title };
}

function roleResidentSessionPath(sessionId: string, role: Pick<ErpRoleResident, "key" | "label" | "title">) {
  const path = withEmbeddedErpParams(`/session/${sessionId}`);
  if (typeof window === "undefined") {
    return path;
  }
  const url = new URL(path, window.location.origin);
  url.searchParams.set("roleResident", role.key);
  url.searchParams.set("roleLabel", role.label);
  url.searchParams.set("roleTitle", role.title);
  return `${url.pathname}${url.search}${url.hash}`;
}

function roleResidentTodoPath(role: Pick<ErpRoleResident, "key" | "label" | "title">, orderId?: string | null) {
  const path = withEmbeddedErpParams("/todo");
  if (typeof window === "undefined") {
    return path;
  }
  const url = new URL(path, window.location.origin);
  url.searchParams.set("roleResident", role.key);
  url.searchParams.set("roleLabel", role.label);
  url.searchParams.set("roleTitle", role.title);
  if (orderId) {
    url.searchParams.set("supplierOrderId", orderId);
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

function getOrderNo(item: ProcurementOrderAssignment | null) {
  if (!item) {
    return "未选择订单";
  }
  return getString(item.payload, "orderNo") ?? getString(item.order, "orderNo") ?? "未返回单号";
}

function getOrderType(item: ProcurementOrderAssignment) {
  return getString(item.payload, "orderType") ?? getString(item.order, "orderType") ?? "采购订单";
}

function getDetailCount(item: ProcurementOrderAssignment) {
  const details = item.payload.details;
  return Array.isArray(details) ? details.length : 0;
}

function formatOrderDateTime(value: string | null) {
  if (!value) {
    return null;
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

function getOrderTimeLabel(item: ProcurementOrderAssignment) {
  const publishedAt = formatOrderDateTime(item.publishedAt ?? null);
  if (publishedAt) {
    return `发布时间 ${publishedAt}`;
  }
  const createdAt = formatOrderDateTime(getString(item.order, "createdAt"));
  return createdAt ? `创建时间 ${createdAt}` : null;
}

function orderRequiresPrice(item: ProcurementOrderAssignment) {
  return item.payload.requiresPrice !== false;
}

function canSupplierShip(item: ProcurementOrderAssignment) {
  return ["accepted", "exception_reported"].includes(item.status);
}

function supplierOrderHomeSections(orders: ProcurementOrderAssignment[]) {
  return [
    {
      key: "quote",
      title: "询价报价",
      hint: "需要填写报价，交期按订单要求",
      orders: orders.filter(orderRequiresPrice),
    },
    {
      key: "acceptance",
      title: "接单确认",
      hint: "ERP 已带价，只确认是否接单",
      orders: orders.filter((order) => !orderRequiresPrice(order)),
    },
  ].filter((section) => section.orders.length > 0);
}

function getOrderStatusLabel(status: string) {
  if (status === "accepted") {
    return "已接单";
  }
  if (status === "exception_reported") {
    return "异常已上报";
  }
  if (status === "quoted") {
    return "已报价待下单";
  }
  if (status === "rejected") {
    return "已拒单";
  }
  if (status === "timeout_pending_backend_decision") {
    return "超时待后端决策";
  }
  if (status === "queued") {
    return "排队中";
  }
  if (status === "closed") {
    return "已关闭";
  }
  if (status === "submitted_to_erp") {
    return "已提交 ERP";
  }
  if (status === "expired") {
    return "已过期";
  }
  if (status === "published") {
    return "待确认";
  }
  return status;
}

function roleLabel(role: string | undefined) {
  if (role === "supplier") {
    return "供应商";
  }
  if (role === "buyer") {
    return "采购人员";
  }
  if (role === "admin") {
    return "管理员";
  }
  return "普通用户";
}

function workspaceTitle(role: string | undefined) {
  if (role === "supplier") {
    return "供应商工作台";
  }
  if (role === "buyer") {
    return "采购工作台";
  }
  if (role === "admin") {
    return "管理工作台";
  }
  return "Agent AI 助手";
}

function erpRoleLabel(context: ErpContext | null) {
  const deptName = typeof context?.dept?.deptName === "string" ? context.dept.deptName : "";
  if (context?.displayRole === "supplier") {
    return `ERP 供应商入口${context.partnerName ? ` · ${context.partnerName}` : ""}`;
  }
  if (context?.displayRole === "admin") {
    return `ERP 管理入口${context.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
  }
  return `ERP 采购入口${context?.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
}

function erpRoleEntryLabel(
  context: ErpContext | null,
  role: Pick<EntryRoleResident, "key" | "label"> | null,
) {
  const deptName = typeof context?.dept?.deptName === "string" ? context.dept.deptName : "";
  const actorSuffix = `${context?.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
  if (role) {
    return `ERP ${role.label || roleResidentLabel(role.key)}入口${actorSuffix}`;
  }
  return erpRoleLabel(context);
}

export default function ChatPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const settings = useLocalSettings();
  const { erpHandoff, erpToken, ready, user } = useAuthSession();
  const isErpEmbeddedFromUrl = useMemo(
    () =>
      searchParams.get("embedded") === ERP_EMBEDDED_HOST ||
      Boolean(
        searchParams.get("erpToken") ||
          searchParams.get("procurementToken") ||
          searchParams.get("token") ||
          searchParams.get("handoff") ||
          searchParams.get("erpHandoff"),
      ),
    [searchParams],
  );
  const chatEntryMode = useMemo(() => {
    const entry = (searchParams.get("entry") ?? "").trim().toLowerCase();
    return entry === "todo" || entry === "new" ? entry : "";
  }, [searchParams]);
  const shouldAutoOpenTodo = useMemo(
    () => searchParams.get("autoOpen") === "1",
    [searchParams],
  );
  const schedulingContext = useMemo(
    () => schedulingContextFromSearchParams(searchParams),
    [searchParams],
  );
  const entryRoleResidentFromUrl = useMemo(() => {
    const key = normalizeRoleResidentKey(
      searchParams.get("roleResident") ?? searchParams.get("aiRole") ?? searchParams.get("roleKey"),
    );
    if (!key) {
      return null;
    }
    if (isPausedRoleResidentKey(key)) {
      return null;
    }
    const label = getQueryText(searchParams.get("roleLabel") ?? searchParams.get("label")) || roleResidentLabel(key);
    const title = getQueryText(searchParams.get("roleTitle") ?? searchParams.get("title")) || `${label}常驻会话`;
    return { key, label, title };
  }, [searchParams]);
  const [entryRoleResident, setEntryRoleResident] = useState<EntryRoleResident | null>(null);
  const effectiveEntryRoleResident = entryRoleResidentFromUrl ?? entryRoleResident;
  const requestedRoleKey = effectiveEntryRoleResident?.key ?? "";
  const requestedRoleLabel = effectiveEntryRoleResident?.label ?? "";
  const requestedRoleTitle = effectiveEntryRoleResident?.title ?? "";
  const [embeddedHost, setEmbeddedHost] = useState("");
  const [erpContext, setErpContext] = useState<ErpContext | null>(null);
  const isErpEmbedded = embeddedHost === ERP_EMBEDDED_HOST || isErpEmbeddedFromUrl;
  const isErpSupplier = isErpEmbedded && erpContext?.displayRole === "supplier";
  const requestedIsSupplier = requestedRoleKey === "supplier";
  const authReady = ready || isErpEmbedded;
  const isSupplier = authReady && (user?.role === "supplier" || isErpSupplier || requestedIsSupplier);
  const isBuyer =
    authReady &&
    !isSupplier &&
    ((isErpEmbedded &&
      (erpContext !== null || Boolean(requestedRoleKey)) &&
      erpContext?.displayRole !== "supplier") ||
      user?.role === "buyer" ||
      user?.role === "admin");
  const displayRole = isErpEmbedded
    ? erpContext?.displayRole === "supplier"
      ? "supplier"
      : "erp-buyer"
    : user?.role;
  const displayRoleLabel = isErpEmbedded
    ? erpRoleEntryLabel(erpContext, effectiveEntryRoleResident)
    : roleLabel(user?.role);
  const isAdminActor = user?.role === "admin" || erpContext?.displayRole === "admin";
  const roleResidents = useMemo(
    () => {
      const residents = isErpEmbedded
        ? erpContext?.availableRoleResidents ?? []
        : user?.role === "admin"
          ? LOCAL_ADMIN_ROLE_RESIDENTS
          : user?.role === "buyer"
            ? [DEFAULT_BUYER_ROLE_RESIDENT]
            : [];
      return residents.filter((role) => !isPausedRoleResidentKey(role.key));
    },
    [erpContext?.availableRoleResidents, isErpEmbedded, user?.role],
  );
  const primaryRoleResident = useMemo(
    () => roleResidents.find((role) => role.isPrimary) ?? roleResidents[0] ?? null,
    [roleResidents],
  );
  const requestedRoleResident = useMemo(() => {
    if (!requestedRoleKey) {
      return null;
    }
    if (isPausedRoleResidentKey(requestedRoleKey)) {
      return null;
    }
    const matchedRole = roleResidents.find((role) => role.key === requestedRoleKey);
    if (matchedRole) {
      return matchedRole;
    }
    const label = requestedRoleLabel || roleResidentLabel(requestedRoleKey);
    return localRoleResident(
      requestedRoleKey,
      label,
      requestedRoleTitle || `${label}常驻会话`,
      true,
    );
  }, [requestedRoleKey, requestedRoleLabel, requestedRoleTitle, roleResidents]);
  const activeRoleResident = requestedRoleResident ?? (!isAdminActor ? primaryRoleResident : null);
  const displayTitle = isSupplier
    ? "供应商工作台"
    : isErpEmbedded
      ? activeRoleResident
        ? roleWorkspaceTitle(activeRoleResident)
        : requestedRoleTitle || (isAdminActor ? "角色工作台" : "采购 AI 会话")
      : workspaceTitle(user?.role);
  const activeRoleCapabilities = useMemo(
    () => residentCapabilities(activeRoleResident),
    [activeRoleResident],
  );
  const activeRoleWorkbench = useMemo(
    () =>
      roleWorkbenchForRole(
        activeRoleResident?.key ?? "",
        activeRoleCapabilities,
        activeRoleResident?.label,
      ),
    [activeRoleCapabilities, activeRoleResident],
  );
  const heroDescription = isSupplier
    ? "待确认订单会自动加载；报价、接单和发货处理在待办工作台完成。"
    : activeRoleResident
      ? activeRoleWorkbench.summary
      : t(settings, "输入一句话，查询采购订单、订单明细或供应商协同状态。");
  const designUploadEnabled = !isSupplier && activeRoleCapabilities.designUpload;
  const moldZipUploadEnabled = !isSupplier && activeRoleCapabilities.moldZipUpload;
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [moldZipUploading, setMoldZipUploading] = useState(false);
  const [designSheetType, setDesignSheetType] = useState<DesignUploadSheetType>("hardware");
  const [productionUploadType, setProductionUploadType] = useState<ProductionUploadType>("mold_zip");
  const [supplierOrders, setSupplierOrders] = useState<ProcurementOrderAssignment[]>([]);
  const [orderPickerOpen, setOrderPickerOpen] = useState(false);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const hasActionCredential = isErpEmbedded ? Boolean(erpToken || erpHandoff) : Boolean(user);
  const acceptedSupplierOrders = supplierOrders.filter((item) => item.status === "accepted");
  const supplierOrderSections = useMemo(
    () => supplierOrderHomeSections(supplierOrders),
    [supplierOrders],
  );
  const composerTextareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const moldZipInputRef = useRef<HTMLInputElement | null>(null);
  const setSessionId = useSessionStore((state) => state.setSessionId);
  const addSession = useSessionStore((state) => state.addSession);
  const setPendingLaunch = useSessionStore((state) => state.setPendingLaunch);

  useEffect(() => {
    function syncEmbeddedHost() {
      setEmbeddedHost(readEmbeddedHost());
      setEntryRoleResident(readEntryRoleResident());
    }

    syncEmbeddedHost();
    window.addEventListener(EMBEDDED_HOST_EVENT, syncEmbeddedHost);
    window.addEventListener(ERP_TOKEN_EVENT, syncEmbeddedHost);
    window.addEventListener("storage", syncEmbeddedHost);
    return () => {
      window.removeEventListener(EMBEDDED_HOST_EVENT, syncEmbeddedHost);
      window.removeEventListener(ERP_TOKEN_EVENT, syncEmbeddedHost);
      window.removeEventListener("storage", syncEmbeddedHost);
    };
  }, []);

  useEffect(() => {
    if (!isErpEmbedded) {
      setErpContext(null);
      return;
    }
    if (!erpToken && !erpHandoff) {
      setErpContext(null);
      setStatus("等待 ERP 登录身份；如果长时间停留，请从 ERP 菜单重新进入。");
      return;
    }
    let cancelled = false;
    getErpContext()
      .then((context) => {
        if (!cancelled) {
          setErpContext(context);
          setStatus("");
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setStatus(error instanceof Error ? error.message : "ERP 登录身份验证失败。");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [erpHandoff, erpToken, isErpEmbedded]);

  const autoSubmitPromptRef = useRef(false);
  useEffect(() => {
    function handlePendingPrompt() {
      const prompt = consumePendingPrompt();
      if (prompt) {
        setTitle(prompt);
        autoSubmitPromptRef.current = true;
      }
    }
    handlePendingPrompt();
    window.addEventListener(PENDING_PROMPT_EVENT, handlePendingPrompt);
    return () => {
      window.removeEventListener(PENDING_PROMPT_EVENT, handlePendingPrompt);
    };
  }, []);

  useEffect(() => {
    if (autoSubmitPromptRef.current && title && !busy && hasActionCredential) {
      autoSubmitPromptRef.current = false;
      void startChatSession();
    }
  }, [title, busy, hasActionCredential]);

  async function loadSupplierOrders() {
    if (!hasActionCredential) {
      setSupplierOrders([]);
      return;
    }
    setOrdersLoading(true);
    setStatus("");
    try {
      const orders = await listSupplierOrders();
      setSupplierOrders(orders);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "供应商订单读取失败。");
      setOrdersLoading(false);
      return;
    }
    try {
      const resident = await ensureSupplierResidentSession();
      for (const session of supplierFollowupSessionsFromState(resident.state)) {
        addSession({
          ...session,
          activate: false,
        });
      }
    } catch (error) {
      setStatus(error instanceof Error ? `跟单会话同步失败：${error.message}` : "跟单会话同步失败。");
    } finally {
      setOrdersLoading(false);
    }
  }

  useEffect(() => {
    if (!isSupplier) {
      return;
    }
    setSelectedFile(null);
    void loadSupplierOrders();
  }, [hasActionCredential, isSupplier]);

  useEffect(() => {
    if (!designUploadEnabled) {
      setSelectedFile(null);
    }
  }, [designUploadEnabled]);

  useEffect(() => {
    if (!moldZipUploadEnabled) {
      setMoldZipUploading(false);
    }
  }, [moldZipUploadEnabled]);

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) {
      return;
    }
    event.preventDefault();
    void startChatSession();
  }

  function requireActionCredential() {
    if (hasActionCredential) {
      return true;
    }
    setStatus("等待 ERP 登录身份；当前仅显示角色入口，不能创建会话或打开待办。请从 ERP 菜单重新进入。");
    return false;
  }

  async function startChatSession() {
    const content = (composerTextareaRef.current?.value ?? title).trim();
    const designUploadFile = designUploadEnabled ? selectedFile : null;
    if (busy) {
      return;
    }
    if (isSupplier) {
      if (!requireActionCredential()) {
        return;
      }
      setStatus("供应商只有在订单异常咨询时才需要新建会话。");
      return;
    }
    if (!content && !designUploadFile) {
      setStatus(designUploadEnabled ? "请输入消息或选择要上传的文件。" : "请输入消息后再发送。");
      return;
    }
    if (designUploadFile && !requireActionCredential()) {
      return;
    }
    setBusy(true);
    setStatus(settings.language === "en-US" ? "Creating session" : "创建会话中");
    try {
      const uploadSheetType = designUploadFile
        ? designUploadSheetTypeForFile(designUploadFile, designSheetType)
        : designSheetType;
      const uploadTitle = designUploadFile
        ? `${designUploadActionLabel(uploadSheetType)}：${designUploadFile.name}`
        : "";
      const sessionTitle = createSessionTitle({ userInput: content || uploadTitle }, settings);
      const roleContextTitle = roleLongTermTitle(activeRoleResident);
      const session = await createSession(
        sessionTitle,
        activeRoleResident
          ? {
              roleContextKey: activeRoleResident.key,
              roleContextLabel: activeRoleResident.label,
              roleContextTitle: roleContextTitle ?? undefined,
              schedulingContext,
            }
          : schedulingContext
            ? { schedulingContext }
            : {},
      );
      setSessionId(session.session_id);
      addSession({
        sessionId: session.session_id,
        title: createSessionTitle({ userInput: content, backendTitle: session.title }, settings),
        roleResidentKey: activeRoleResident?.key ?? (designUploadEnabled ? "design_user" : null),
        conversationKind: "chat",
        updatedAt: sessionSummaryUpdatedAt(session),
      });
      if (designUploadFile) {
        setStatus(`正在${designUploadActionLabel(uploadSheetType)}`);
        await parseProcurementDesignUpload(session.session_id, designUploadFile, uploadSheetType);
        setSelectedFile(null);
      }
      if (content) {
        setPendingLaunch(session.session_id, { content });
      }
      setStatus(settings.language === "en-US" ? "Opening session" : "进入会话");
      router.push(
        activeRoleResident
          ? roleResidentSessionPath(session.session_id, {
              key: activeRoleResident.key,
              label: activeRoleResident.label,
              title: roleContextTitle ?? activeRoleResident.title,
            })
          : withEmbeddedErpParams(`/session/${session.session_id}`),
      );
    } catch (error) {
      setStatus(error instanceof Error ? error.message : settings.language === "en-US" ? "Failed to start" : "启动失败");
    } finally {
      setBusy(false);
    }
  }

  async function handleProductionUploadFile(file: File) {
    if (busy || moldZipUploading) {
      return;
    }
    if (!moldZipUploadEnabled || !activeRoleResident) {
      setStatus("当前角色不支持上传排产附件。");
      return;
    }
    const normalizedName = file.name.toLowerCase();
    if (productionUploadType === "mold_zip" && !normalizedName.endsWith(".zip")) {
      setStatus("模具 ZIP 仅支持上传 .zip 文件。");
      return;
    }
    if (
      productionUploadType === "cost_sheet" &&
      !normalizedName.endsWith(".xlsx") &&
      !normalizedName.endsWith(".xls")
    ) {
      setStatus("核算清单仅支持上传 .xlsx 或 .xls 文件。");
      return;
    }
    if (!requireActionCredential()) {
      return;
    }
    setBusy(true);
    setMoldZipUploading(true);
    setStatus(`正在${productionUploadActionLabel(productionUploadType)}`);
    try {
      if (productionUploadType === "cost_sheet") {
        const roleContextTitle = roleLongTermTitle(activeRoleResident);
        const sessionTitle = createSessionTitle({ userInput: `核算清单预览：${file.name}` }, settings);
        const session = await createSession(sessionTitle, {
          roleContextKey: activeRoleResident.key,
          roleContextLabel: activeRoleResident.label,
          roleContextTitle: roleContextTitle ?? undefined,
          schedulingContext,
        });
        setSessionId(session.session_id);
        addSession({
          sessionId: session.session_id,
          title: session.title ?? sessionTitle,
          roleResidentKey: activeRoleResident.key,
          conversationKind: "chat",
        });
        await previewProductionCostSheet(session.session_id, file);
        router.push(roleResidentSessionPath(session.session_id, {
          key: activeRoleResident.key,
          label: activeRoleResident.label,
          title: roleContextTitle ?? activeRoleResident.title,
        }));
        return;
      }

      const resident = await ensureRoleResidentSession(activeRoleResident.key);
      const roleContextTitle = roleLongTermTitle(activeRoleResident);
      setSessionId(resident.session_id);
      addSession({
        sessionId: resident.session_id,
        title: createSessionTitle({ userInput: `上传模具 ZIP：${file.name}`, backendTitle: resident.title }, settings),
        roleResidentKey: activeRoleResident.key,
        conversationKind: "chat",
        updatedAt: sessionSummaryUpdatedAt(resident),
      });
      await importProductionMoldZip(resident.session_id, file);
      router.push(roleResidentSessionPath(resident.session_id, {
        key: activeRoleResident.key,
        label: activeRoleResident.label,
        title: roleContextTitle ?? activeRoleResident.title,
      }));
    } catch (error) {
      setStatus(error instanceof Error ? error.message : `${productionUploadActionLabel(productionUploadType)}请求失败。`);
    } finally {
      setBusy(false);
      setMoldZipUploading(false);
    }
  }

  async function startSupplierExceptionSession(order: ProcurementOrderAssignment) {
    if (busy) {
      return;
    }
    if (!requireActionCredential()) {
      return;
    }
    setBusy(true);
    setStatus("正在创建异常咨询会话");
    try {
      const orderLabel = getOrderNo(order);
      const content = `订单 ${orderLabel} 存在异常，需要咨询处理。`;
      const session = await createSession(`异常咨询 ${orderLabel}`, {
        supplierOrderId: order.id,
      });
      setOrderPickerOpen(false);
      setSessionId(session.session_id);
      addSession({
        sessionId: session.session_id,
        title: session.title ?? `异常咨询 ${orderLabel}`,
        conversationKind: "chat",
        updatedAt: sessionSummaryUpdatedAt(session),
      });
      setPendingLaunch(session.session_id, { content });
      router.push(withEmbeddedErpParams(`/session/${session.session_id}`));
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "异常咨询会话创建失败");
    } finally {
      setBusy(false);
    }
  }

  function openSupplierNewSessionPicker() {
    if (!requireActionCredential()) {
      return;
    }
    if (acceptedSupplierOrders.length <= 0) {
      setStatus("当前没有可绑定的已接受订单，暂时不能新建供应商咨询会话。");
      return;
    }
    setStatus("");
    setOrderPickerOpen(true);
  }

  async function openResidentSession(order?: ProcurementOrderAssignment) {
    if (busy) {
      return;
    }
    if (!requireActionCredential()) {
      return;
    }
    setStatus("正在打开供应商待办工作台");
    router.push(roleResidentTodoPath(SUPPLIER_ROLE_RESIDENT, order?.id ?? null));
  }

  function openResidentSessionFromButton(order?: ProcurementOrderAssignment) {
    void openResidentSession(order);
  }

  useEffect(() => {
    if (chatEntryMode !== "todo" || !authReady) {
      return;
    }
    if (isErpEmbedded && !erpContext) {
      return;
    }
    const targetRole = isSupplier ? SUPPLIER_ROLE_RESIDENT : activeRoleResident;
    if (!targetRole) {
      router.replace(withEmbeddedErpParams("/todo"));
      return;
    }
    router.replace(roleResidentTodoPath({
      key: targetRole.key,
      label: targetRole.label,
      title: `${targetRole.label}待办工作台`,
    }));
  }, [
    activeRoleResident,
    authReady,
    chatEntryMode,
    erpContext,
    isErpEmbedded,
    isSupplier,
    router,
  ]);

  function handleAttachClick() {
    fileInputRef.current?.click();
  }

  function handleDesignSheetTypeChange(value: DesignUploadSheetType) {
    if (value === designSheetType) {
      return;
    }
    setDesignSheetType(value);
    setSelectedFile(null);
  }

  function handleProductionUploadAttachClick() {
    moldZipInputRef.current?.click();
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    event.target.value = "";
    if (!file || !designUploadEnabled) {
      return;
    }
    setDesignSheetType(designUploadSheetTypeForFile(file, designSheetType));
    setSelectedFile(file);
  }

  function handleProductionUploadFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    event.target.value = "";
    if (!file) {
      return;
    }
    void handleProductionUploadFile(file);
  }

  const roleEntryMode = chatEntryMode === "todo" ? "todo" : "new";
  const roleEntryResident = requestedRoleResident ?? activeRoleResident ?? primaryRoleResident;
  const roleEntryGuidance =
    designUploadEnabled
        ? "你可以直接上传五金或钢料料单，也可以先输入设计说明、模号或采购需求。我会帮你整理明细，并在需要时引导你确认后提交 ERP。"
        : moldZipUploadEnabled
          ? "你可以直接上传模具 ZIP 或核算清单，也可以输入排产相关问题。我会按排产职责整理导入、风险和下一步建议。"
        : `你可以直接输入${activeRoleResident?.label ?? "当前角色"}相关问题，我会按当前角色职责整理查询、风险和下一步建议。`;
  const roleEntryComposerNeedsActionCredential = Boolean(designUploadEnabled && selectedFile);

  return (
    <section className={isSupplier ? "new-chat-home supplier-workbench-home" : "new-chat-home role-entry-home"}>
      <div className="new-chat-center">
        <div className="new-chat-greeting">
          <div className="new-chat-mark">
            <Sparkles size={22} />
          </div>
          <div className="new-chat-role-badge" data-role={displayRole ?? "user"}>
            {displayRoleLabel}
            {!isErpEmbedded && user?.username ? ` · ${user.username}` : ""}
          </div>
          <h1>{t(settings, displayTitle)}</h1>
          <p>{heroDescription}</p>
        </div>

        {isSupplier ? (
          <section className="supplier-order-home">
            <div className="supplier-order-home-header">
              <div className="supplier-order-home-heading">
                <strong>我的供应商订单</strong>
                <span>待确认订单进入待办工作台处理；已接单订单在待办工作台勾选零件发货。</span>
              </div>
              <div className="supplier-order-home-actions">
                <button
                  className="workflow-secondary-button"
                  disabled={ordersLoading || busy || !hasActionCredential}
                  type="button"
                  onClick={() => void loadSupplierOrders()}
                >
                  {ordersLoading ? <Loader2 className="spin" size={16} /> : <RefreshCw size={16} />}
                  <span>刷新</span>
                </button>
                <button
                  className="workflow-secondary-button"
                  disabled={ordersLoading || busy || !hasActionCredential}
                  type="button"
                  onClick={openSupplierNewSessionPicker}
                >
                  <MessageSquarePlus size={16} />
                  <span>新建会话</span>
                </button>
                <button
                  className="workflow-primary-button supplier-resident-entry-button"
                  disabled={busy || !hasActionCredential}
                  type="button"
                  onClick={() => openResidentSessionFromButton()}
                >
                  {busy ? <Loader2 className="spin" size={16} /> : null}
                  <span>{busy ? "打开中" : "打开待办工作台"}</span>
                </button>
              </div>
            </div>
            <div className="supplier-order-home-list">
              {supplierOrders.length > 0 ? (
                supplierOrderSections.map((section) => (
                  <section className="supplier-order-home-section" key={section.key}>
                    <div className="supplier-order-home-section-title">
                      <strong>{section.title}</strong>
                      <span>
                        {section.orders.length} 项 · {section.hint}
                      </span>
                    </div>
                    <div className="supplier-order-home-section-list">
                      {section.orders.map((order) => {
                        const timeLabel = getOrderTimeLabel(order);
                        return (
                          <article className="supplier-order-home-item" key={order.id}>
                            <div className="supplier-order-home-icon">
                              <ClipboardList size={18} />
                            </div>
                            <div className="supplier-order-home-main">
                              <div className="supplier-order-home-title">
                                <strong>{getOrderNo(order)}</strong>
                                <span>{getOrderStatusLabel(order.status)}</span>
                              </div>
                              <div className="supplier-order-home-meta">
                                {timeLabel ? <span>{timeLabel}</span> : null}
                                <span>{getOrderType(order)}</span>
                                <span>{getDetailCount(order)} 条明细</span>
                                <span>{order.supplierName}</span>
                              </div>
                            </div>
                            {order.status === "published" ? (
                              <button
                                className="workflow-primary-button"
                                disabled={busy || ordersLoading || !hasActionCredential}
                                type="button"
                                onClick={() => openResidentSessionFromButton(order)}
                              >
                                <ClipboardList size={16} />
                                <span>{orderRequiresPrice(order) ? "提交报价" : "确认接单"}</span>
                              </button>
                            ) : canSupplierShip(order) ? (
                              <div className="supplier-order-home-item-actions">
                                <button
                                  className="workflow-primary-button"
                                  disabled={busy || ordersLoading || !hasActionCredential}
                                  type="button"
                                  onClick={() => openResidentSessionFromButton(order)}
                                >
                                  <Truck size={16} />
                                  <span>发货登记</span>
                                </button>
                                <button
                                  className="workflow-secondary-button danger"
                                  disabled={busy || !hasActionCredential}
                                  type="button"
                                  onClick={() => void startSupplierExceptionSession(order)}
                                >
                                  <AlertTriangle size={16} />
                                  <span>异常咨询</span>
                                </button>
                              </div>
                            ) : (
                              <button
                                className="workflow-secondary-button"
                                disabled
                                type="button"
                              >
                                <span>{getOrderStatusLabel(order.status)}</span>
                              </button>
                            )}
                          </article>
                        );
                      })}
                    </div>
                  </section>
                ))
              ) : (
                <div className="supplier-order-home-empty">
                  {ordersLoading ? "正在读取订单..." : "当前账号暂无待确认、已报价或已接单订单。"}
                </div>
              )}
            </div>
            {orderPickerOpen ? (
              <div
                className="supplier-session-picker-backdrop"
                role="presentation"
                onClick={() => setOrderPickerOpen(false)}
              >
                <div
                  aria-labelledby="supplier-session-picker-title"
                  aria-modal="true"
                  className="supplier-session-picker"
                  role="dialog"
                  onClick={(event) => event.stopPropagation()}
                >
                  <div className="supplier-session-picker-header">
                    <div>
                      <strong id="supplier-session-picker-title">选择订单</strong>
                      <span>新会话会绑定到所选订单，用于异常或专项咨询。</span>
                    </div>
                    <button
                      aria-label="关闭"
                      className="chat-icon-button"
                      disabled={busy}
                      type="button"
                      onClick={() => setOrderPickerOpen(false)}
                    >
                      <X size={18} />
                    </button>
                  </div>
                  <div className="supplier-session-picker-list">
                    {acceptedSupplierOrders.map((order) => (
                      <button
                        className="supplier-session-picker-option"
                        disabled={busy || !hasActionCredential}
                        key={order.id}
                        type="button"
                        onClick={() => void startSupplierExceptionSession(order)}
                      >
                        <div className="supplier-order-home-icon">
                          <ClipboardList size={18} />
                        </div>
                        <div className="supplier-order-home-main">
                          <div className="supplier-order-home-title">
                            <strong>{getOrderNo(order)}</strong>
                            <span>{getOrderStatusLabel(order.status)}</span>
                          </div>
                          <div className="supplier-order-home-meta">
                            <span>{getOrderType(order)}</span>
                            <span>{getDetailCount(order)} 条明细</span>
                            <span>{order.supplierName}</span>
                          </div>
                        </div>
                        <span className="supplier-session-picker-action">
                          {busy ? "创建中" : "选择"}
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            ) : null}
          </section>
        ) : (
          <section
            className="role-entry-workbench"
            data-layout={activeRoleWorkbench.layout}
            data-mode="new"
          >
            <div className="role-entry-guidance">
              <div className="role-entry-guidance-avatar">
                <Sparkles size={17} />
              </div>
              <div className="role-entry-guidance-body">
                <p>{roleEntryGuidance}</p>
              </div>
            </div>

            <form
                className="gemini-composer role-entry-composer"
                onSubmit={(event) => {
                  event.preventDefault();
                  void startChatSession();
                }}
              >
                <textarea
                  ref={composerTextareaRef}
                  aria-label="新对话内容"
                  placeholder={
                    designUploadEnabled
                      ? "可直接上传五金/钢料料单，也可以补充设计说明..."
                      : moldZipUploadEnabled
                        ? "可直接上传模具 ZIP 或核算清单，导入/预览结果会在会话卡片里显示，也可以输入排产侧问题..."
                      : activeRoleResident
                        ? activeRoleWorkbench.composerPlaceholder
                        : t(settings, "例如：查一下我的采购订单，或 POxxx 的订单明细...")
                  }
                  rows={2}
                  value={title}
                  onKeyDown={handleComposerKeyDown}
                  onChange={(event) => setTitle(event.target.value)}
                />
                {designUploadEnabled && selectedFile ? (
                  <div className="composer-attachments">
                    <div className="composer-attachment-chip">
                      <span>{selectedFile.name}</span>
                      <button
                        aria-label={settings.language === "en-US" ? "Remove file" : "移除文件"}
                        type="button"
                        onClick={() => setSelectedFile(null)}
                      >
                        <X size={14} />
                      </button>
                    </div>
                  </div>
                ) : null}
                <div className="gemini-composer-footer">
                  <div className="gemini-composer-tools">
                    {designUploadEnabled ? (
                      <>
                        <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计上传料单类型">
                          {DESIGN_UPLOAD_SHEET_TYPES.map((option) => (
                            <button
                              aria-checked={designSheetType === option.value}
                              className="design-sheet-type-button"
                              data-active={designSheetType === option.value}
                              disabled={busy}
                              key={option.value}
                              role="radio"
                              type="button"
                              onClick={() => handleDesignSheetTypeChange(option.value)}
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
                          className="gemini-tool-button icon-only"
                          disabled={busy || !hasActionCredential}
                          type="button"
                          aria-label={t(settings, designUploadActionLabel(designSheetType))}
                          title={t(settings, designUploadActionLabel(designSheetType))}
                          onClick={handleAttachClick}
                        >
                          <Paperclip size={19} />
                        </button>
                        {selectedFile ? (
                          <span className="gemini-file-chip">
                            {designUploadSheetTypeLabel(designSheetType)}：{selectedFile.name}
                          </span>
                        ) : null}
                      </>
                    ) : moldZipUploadEnabled ? (
                      <>
                        <div className="design-sheet-type-toggle" role="radiogroup" aria-label="排产上传类型">
                          {PRODUCTION_UPLOAD_TYPES.map((option) => (
                            <button
                              aria-checked={productionUploadType === option.value}
                              className="design-sheet-type-button"
                              data-active={productionUploadType === option.value}
                              disabled={busy || moldZipUploading}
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
                          ref={moldZipInputRef}
                          hidden
                          type="file"
                          accept={productionUploadAccept(productionUploadType)}
                          onChange={handleProductionUploadFileChange}
                        />
                        <button
                          className="gemini-tool-button icon-only"
                          disabled={busy || moldZipUploading || !hasActionCredential}
                          type="button"
                          aria-label={productionUploadActionLabel(productionUploadType)}
                          title={productionUploadActionLabel(productionUploadType)}
                          onClick={handleProductionUploadAttachClick}
                        >
                          {moldZipUploading ? <Loader2 className="spin" size={18} /> : <Paperclip size={19} />}
                        </button>
                      </>
                    ) : null}
                  </div>
                  <div className="gemini-composer-actions">
                    <button
                      className="gemini-send-button"
                      disabled={
                        busy ||
                        (roleEntryComposerNeedsActionCredential && !hasActionCredential)
                      }
                      type="submit"
                      aria-label={t(settings, "发送")}
                    >
                      {busy ? <Loader2 className="spin" size={18} /> : <ArrowUp size={18} />}
                    </button>
                  </div>
                </div>
              </form>
          </section>
        )}
        {status ? <div className="new-chat-status">{status}</div> : null}
        <p className="new-chat-disclaimer">{t(settings, "AI 可能会犯错，请核实重要信息。")}</p>
      </div>
    </section>
  );
}
