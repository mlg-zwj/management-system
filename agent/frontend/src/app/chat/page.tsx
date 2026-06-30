"use client";

/**
 * 新对话输入页，先创建会话，再跳转到聊天视图。
 */

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState, type ChangeEvent, type KeyboardEvent } from "react";
import {
  ArrowUp,
  Loader2,
  Paperclip,
  Sparkles,
  X,
} from "lucide-react";
import { ComposerToolbar } from "@/components/ComposerToolbar";
import {
  createSession,
  ensureRoleResidentSession,
  ensureSupplierResidentSession,
  getErpContext,
  importProductionMoldZip,
  listSupplierOrders,
  parseProcurementDesignUpload,
  previewProductionCostSheet,
  type DesignUploadBusinessType,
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
  residentCapabilities,
  roleCapabilities,
  roleWorkbenchForRole,
} from "@/lib/roleProfiles";
import {
  isRoleResidentKeyPaused,
  readRoleResidentEntryFromSearchParams,
  readRoleResidentEntryFromWindow,
  roleResidentLabel,
  roleResidentSessionPath,
  roleResidentTodoPath,
  type RoleResidentEntry,
} from "@/lib/roleResidentNavigation";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { createSessionTitle } from "@/lib/settingsBehavior";
import { useLocalSettings } from "@/lib/useLocalSettings";
import {
  PRODUCTION_UPLOAD_TYPES,
  productionUploadAccept,
  productionUploadActionLabel,
  productionUploadValidationMessage,
  type ProductionUploadType,
} from "@/modules/production/upload/productionUploadTypes";
import { SupplierOrderHome } from "@/modules/supplier/SupplierOrderHome";
import { supplierOrderNo, uniqueSupplierOrders } from "@/modules/supplier/supplierOrderHomeModel";
import { useSessionStore } from "@/stores/session";

const DESIGN_UPLOAD_SHEET_TYPES: Array<{ value: DesignUploadSheetType; label: string }> = [
  { value: "hardware", label: "五金" },
  { value: "steel", label: "钢料" },
];

const DESIGN_UPLOAD_BUSINESS_TYPES: Array<{ value: DesignUploadBusinessType; label: string }> = [
  { value: "new_model", label: "新模" },
  { value: "repair_model", label: "修模" },
  { value: "change_model", label: "改模" },
];

function designUploadSheetTypeLabel(value: DesignUploadSheetType) {
  return DESIGN_UPLOAD_SHEET_TYPES.find((item) => item.value === value)?.label ?? "五金";
}

function designUploadFileKindLabel(_value: DesignUploadSheetType) {
  return "料单";
}

function designUploadActionLabel(value: DesignUploadSheetType) {
  return `上传${designUploadSheetTypeLabel(value)}${designUploadFileKindLabel(value)}`;
}

function designUploadAccept(_value: DesignUploadSheetType) {
  return ".xls,.xlsx,.csv";
}

function designUploadSheetTypeForFile(_file: File | null, fallback: DesignUploadSheetType) {
  return fallback === "steel" ? "steel" : "hardware";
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
const SUPPLIER_ROLE_RESIDENT = localRoleResident("supplier", "供应商", "供应商待办事项", true);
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

function roleWorkspaceTitle(role: Pick<RoleResidentEntry, "label"> | null) {
  return role ? `${role.label}工作台` : "角色工作台";
}

function roleLongTermTitle(role: Pick<RoleResidentEntry, "label" | "title"> | null) {
  if (!role) {
    return null;
  }
  const title = role.title.trim();
  if (title && !title.includes("常驻")) {
    return title;
  }
  return `${role.label}长期对话`;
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
    return "供应商订单中心";
  }
  if (role === "buyer") {
    return "订单中心";
  }
  if (role === "admin") {
    return "管理工作台";
  }
  return "Agent AI 助手";
}

function erpRoleLabel(context: ErpContext | null) {
  const deptName = typeof context?.dept?.deptName === "string" ? context.dept.deptName : "";
  if (context?.displayRole === "supplier") {
    return `供应商入口${context.partnerName ? ` · ${context.partnerName}` : ""}`;
  }
  if (context?.displayRole === "admin") {
    return `管理入口${context.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
  }
  return `采购入口${context?.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
}

function erpRoleEntryLabel(
  context: ErpContext | null,
  role: Pick<RoleResidentEntry, "key" | "label"> | null,
) {
  const deptName = typeof context?.dept?.deptName === "string" ? context.dept.deptName : "";
  const actorSuffix = `${context?.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
  if (role) {
    return `${role.label || roleResidentLabel(role.key)}入口${actorSuffix}`;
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
    return readRoleResidentEntryFromSearchParams(searchParams, {
      pausedKeys: PAUSED_ROLE_RESIDENT_KEYS,
    });
  }, [searchParams]);
  const [entryRoleResident, setEntryRoleResident] = useState<RoleResidentEntry | null>(null);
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
      return residents.filter((role) => !isRoleResidentKeyPaused(role.key, PAUSED_ROLE_RESIDENT_KEYS));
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
    if (isRoleResidentKeyPaused(requestedRoleKey, PAUSED_ROLE_RESIDENT_KEYS)) {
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
    ? "供应商订单中心"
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
    ? "待确认订单会自动加载；报价、接单和发货处理在待办事项完成。"
    : activeRoleResident
      ? activeRoleWorkbench.summary
      : t(settings, "输入一句话，查询采购订单、订单明细或供应商协同状态。");
  const designUploadEnabled = !isSupplier && activeRoleCapabilities.designUpload;
  const moldZipUploadEnabled = !isSupplier && activeRoleCapabilities.moldZipUpload;
  const [title, setTitle] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [moldZipUploading, setMoldZipUploading] = useState(false);
  const [designSheetType, setDesignSheetType] = useState<DesignUploadSheetType>("hardware");
  const [designBusinessType, setDesignBusinessType] = useState<DesignUploadBusinessType>("new_model");
  const [productionUploadType, setProductionUploadType] = useState<ProductionUploadType>("mold_zip");
  const [supplierOrders, setSupplierOrders] = useState<ProcurementOrderAssignment[]>([]);
  const [orderPickerOpen, setOrderPickerOpen] = useState(false);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const hasActionCredential = isErpEmbedded ? Boolean(erpToken || erpHandoff) : Boolean(user);
  const composerTextareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const moldZipInputRef = useRef<HTMLInputElement | null>(null);
  const setSessionId = useSessionStore((state) => state.setSessionId);
  const addSession = useSessionStore((state) => state.addSession);
  const setPendingLaunch = useSessionStore((state) => state.setPendingLaunch);

  useEffect(() => {
    function syncEmbeddedHost() {
      setEmbeddedHost(readEmbeddedHost());
      setEntryRoleResident(readRoleResidentEntryFromWindow({ pausedKeys: PAUSED_ROLE_RESIDENT_KEYS }));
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
      setStatus("等待登录身份；如果长时间停留，请从系统菜单重新进入。");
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
          setStatus(error instanceof Error ? error.message : "登录身份验证失败。");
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
      setSupplierOrders(uniqueSupplierOrders(orders));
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
    setStatus("等待登录身份；当前仅显示角色入口，不能创建会话或打开待办。请从系统菜单重新进入。");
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
        await parseProcurementDesignUpload(session.session_id, designUploadFile, uploadSheetType, designBusinessType);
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
    const validationMessage = productionUploadValidationMessage(productionUploadType, file.name);
    if (validationMessage) {
      setStatus(validationMessage);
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
      const orderLabel = supplierOrderNo(order);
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
    if (!supplierOrders.some((item) => item.status === "accepted")) {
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
    setStatus("正在打开供应商待办事项");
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
      title: `${targetRole.label}待办事项`,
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
        ? "你可以直接上传五金或钢料料单，也可以先输入设计说明、模号或采购需求。我会帮你整理明细，并在需要时引导你确认后提交采购申请。"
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
          <h1>{t(settings, displayTitle)}</h1>
          <p>{heroDescription}</p>
        </div>

        {isSupplier ? (
          <SupplierOrderHome
            busy={busy}
            hasActionCredential={hasActionCredential}
            orderPickerOpen={orderPickerOpen}
            orders={supplierOrders}
            ordersLoading={ordersLoading}
            onCloseOrderPicker={() => setOrderPickerOpen(false)}
            onOpenNewSessionPicker={openSupplierNewSessionPicker}
            onOpenResidentSession={openResidentSessionFromButton}
            onRefresh={() => void loadSupplierOrders()}
            onStartExceptionSession={(order) => void startSupplierExceptionSession(order)}
          />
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
                <ComposerToolbar
                  capabilities={activeRoleCapabilities}
                  roleKey={activeRoleResident?.key ?? requestedRoleKey}
                  roleLabel={(activeRoleResident?.label ?? requestedRoleLabel) || null}
                  surface="new-chat"
                  onPreparedMessage={setTitle}
                />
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
                          <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计业务类型">
                            {DESIGN_UPLOAD_BUSINESS_TYPES.map((option) => (
                              <button
                                aria-checked={designBusinessType === option.value}
                                className="design-sheet-type-button"
                                data-active={designBusinessType === option.value}
                                disabled={busy}
                                key={option.value}
                                role="radio"
                                type="button"
                                onClick={() => setDesignBusinessType(option.value)}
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
