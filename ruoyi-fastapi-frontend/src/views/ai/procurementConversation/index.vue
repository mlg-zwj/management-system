<template>
  <div class="app-container agent-conversation-page">
    <section class="agent-conversation-shell">
      <header class="agent-conversation-toolbar">
        <div class="agent-conversation-toolbar__main">
          <div>
            <h2>{{ pageTitle }}</h2>
            <span>{{ pageSubtitle }}</span>
          </div>
          <div v-if="roleActionList.length" class="agent-conversation-role-actions">
            <el-button
              v-for="action in roleActionList"
              :key="action.key"
              :type="action.type || 'default'"
              :icon="action.icon"
              @click="openRoleAction(action)"
            >
              {{ action.label }}
            </el-button>
          </div>
        </div>
        <div class="agent-conversation-actions">
          <el-button @click="reloadFrame">刷新</el-button>
          <el-button type="primary" @click="openStandalone">新窗口打开</el-button>
        </div>
      </header>
      <el-alert
        v-if="handoffError"
        :title="handoffError"
        type="warning"
        show-icon
        :closable="false"
      />
      <section v-if="showWarehouseNoticePanel" class="agent-conversation-warehouse-notices">
        <div class="agent-conversation-warehouse-notices__head">
          <div>
            <strong>仓库到货提醒</strong>
            <span>来自 ERP 消息中心</span>
          </div>
          <el-button link type="primary" :loading="warehouseNoticeLoading" @click="loadWarehouseNoticeList">
            刷新
          </el-button>
        </div>
        <el-skeleton v-if="warehouseNoticeLoading && !warehouseNoticeList.length" :rows="1" animated />
        <el-alert
          v-else-if="warehouseNoticeError"
          :title="warehouseNoticeError"
          type="warning"
          show-icon
          :closable="false"
        />
        <el-empty v-else-if="!warehouseNoticeList.length" description="暂无供应商发货提醒" :image-size="48" />
        <div v-else class="agent-conversation-warehouse-notices__list">
          <div
            v-for="notice in warehouseNoticeList"
            :key="`${notice.messageSource}-${notice.messageId}`"
            class="agent-conversation-warehouse-notices__item"
          >
            <div class="agent-conversation-warehouse-notices__content">
              <div class="agent-conversation-warehouse-notices__title">
                <span>{{ notice.title }}</span>
                <el-tag size="small" type="warning" effect="plain">
                  {{ notice.operationStatusLabel || "待到货确认" }}
                </el-tag>
              </div>
              <p>{{ notice.contentPreview || notice.content || notice.businessNo || "-" }}</p>
            </div>
            <div class="agent-conversation-warehouse-notices__actions">
              <el-button size="small" type="primary" @click="openWarehouseArrival(notice)">
                {{ notice.actionLabel || "确认到货" }}
              </el-button>
              <el-button size="small" @click="openWarehouseInbound(notice)">入库登记</el-button>
            </div>
          </div>
        </div>
      </section>
      <iframe
        ref="frameRef"
        :key="frameKey"
        :src="agentUrl"
        class="agent-conversation-frame"
        :title="`Agent ${pageTitle}`"
        @load="postErpCredentialsToFrame"
      />
      <el-dialog
        v-model="schedulingViewDialog.visible"
        :title="schedulingViewDialog.title"
        width="92vw"
        top="4vh"
        append-to-body
        destroy-on-close
        class="agent-scheduling-view-dialog"
      >
        <iframe
          v-if="schedulingViewDialog.url"
          :src="schedulingViewDialog.url"
          class="agent-scheduling-view-frame"
          :title="schedulingViewDialog.title"
        />
      </el-dialog>
    </section>
  </div>
</template>

<script setup name="AiProcurementConversation">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { createProcurementConversationHandoff } from "@/api/ai/procurementConversation";
import schedulingHttp from "@/api/scheduling";
import { listMessage, markMessageRead } from "@/api/system/message";
import { getToken } from "@/utils/auth";

const route = useRoute();
const router = useRouter();
const frameKey = ref(0);
const frameRef = ref(null);
const reloadNonce = ref(Date.now());

function resolveCaiGouBaseUrl() {
  const configuredUrl = String(import.meta.env.VITE_CAIGOU_WEB_URL || "").trim();
  if (configuredUrl) {
    return configuredUrl.replace(/\/$/, "");
  }
  if (window.location.hostname) {
    return `${window.location.protocol}//${window.location.hostname}:19081`;
  }
  return "http://127.0.0.1:19081";
}
const handoffTicket = ref("");
const handoffError = ref("");
let handoffRequestSeq = 0;
const warehouseNoticeList = ref([]);
const warehouseNoticeLoading = ref(false);
const warehouseNoticeError = ref("");
const schedulingViewDialog = ref({
  visible: false,
  title: "",
  url: "",
});
let warehouseNoticeTimer = null;
const caiGouBaseUrl = resolveCaiGouBaseUrl();
const caiGouOrigin = computed(() => {
  try {
    return new URL(caiGouBaseUrl).origin;
  } catch (error) {
    return "*";
  }
});
let handoffTimer = null;
const AGENT_DEFAULT_PORT = "19081";
const agentBaseUrl = resolveAgentBaseUrl(import.meta.env.VITE_AGENT_WEB_URL);
const agentOrigin = computed(() => {
  try {
    return new URL(agentBaseUrl).origin;
  } catch (error) {
    return "*";
  }
});

const roleResidentProfiles = {
  "purchase-user": {
    roleResident: "purchase_user",
    roleLabel: "采购人员",
    roleTitle: "采购人员常驻会话",
  },
  purchase_user: {
    roleResident: "purchase_user",
    roleLabel: "采购人员",
    roleTitle: "采购人员常驻会话",
  },
  buyer: {
    roleResident: "purchase_user",
    roleLabel: "采购人员",
    roleTitle: "采购人员常驻会话",
  },
  "purchase-manager": {
    roleResident: "purchase_manager",
    roleLabel: "采购主管",
    roleTitle: "采购主管常驻会话",
  },
  purchase_manager: {
    roleResident: "purchase_manager",
    roleLabel: "采购主管",
    roleTitle: "采购主管常驻会话",
  },
  "outsource-manager": {
    roleResident: "outsource_manager",
    roleLabel: "委外主管",
    roleTitle: "委外主管常驻会话",
  },
  outsource_manager: {
    roleResident: "outsource_manager",
    roleLabel: "委外主管",
    roleTitle: "委外主管常驻会话",
  },
  outsource_supervisor: {
    roleResident: "outsource_manager",
    roleLabel: "委外主管",
    roleTitle: "委外主管常驻会话",
  },
  "production-planner": {
    roleResident: "production_planner",
    roleLabel: "排产人员",
    roleTitle: "排产人员常驻会话",
  },
  production_planner: {
    roleResident: "production_planner",
    roleLabel: "排产人员",
    roleTitle: "排产人员常驻会话",
  },
  "design-user": {
    roleResident: "design_user",
    roleLabel: "设计人员",
    roleTitle: "设计人员常驻会话",
  },
  design_user: {
    roleResident: "design_user",
    roleLabel: "设计人员",
    roleTitle: "设计人员常驻会话",
  },
  "design-approver": {
    roleResident: "design_manager",
    roleLabel: "设计主管",
    roleTitle: "设计主管常驻会话",
  },
  design_approver: {
    roleResident: "design_manager",
    roleLabel: "设计主管",
    roleTitle: "设计主管常驻会话",
  },
  "design-manager": {
    roleResident: "design_manager",
    roleLabel: "设计主管",
    roleTitle: "设计主管常驻会话",
  },
  design_manager: {
    roleResident: "design_manager",
    roleLabel: "设计主管",
    roleTitle: "设计主管常驻会话",
  },
  "warehouse-user": {
    roleResident: "warehouse_user",
    roleLabel: "仓库人员",
    roleTitle: "仓库人员常驻会话",
  },
  warehouse_user: {
    roleResident: "warehouse_user",
    roleLabel: "仓库人员",
    roleTitle: "仓库人员常驻会话",
  },
  warehouse: {
    roleResident: "warehouse_user",
    roleLabel: "仓库人员",
    roleTitle: "仓库人员常驻会话",
  },
  supplier: {
    roleResident: "supplier",
    roleLabel: "供应商",
    roleTitle: "供应商常驻会话",
  },
  processor: {
    roleResident: "processor",
    roleLabel: "加工方",
    roleTitle: "加工方常驻会话",
  },
  "quality-user": {
    roleResident: "quality_user",
    roleLabel: "品质人员",
    roleTitle: "品质人员常驻会话",
  },
  quality_user: {
    roleResident: "quality_user",
    roleLabel: "品质人员",
    roleTitle: "品质人员常驻会话",
  },
  quality: {
    roleResident: "quality_user",
    roleLabel: "品质人员",
    roleTitle: "品质人员常驻会话",
  },
};

const roleResidentQuery = computed(() => {
  const paramRoleResident = normalizeQueryText(route.params.roleResident);
  const queryRoleResident = normalizeQueryText(route.query.roleResident || route.query.roleKey || route.query.aiRole);
  const pathRoleResident = inferRoleResidentFromPath(route.path);
  const roleProfile =
    roleResidentProfiles[queryRoleResident] ||
    roleResidentProfiles[paramRoleResident] ||
    roleResidentProfiles[pathRoleResident] ||
    null;
  const roleResident = roleProfile?.roleResident || normalizeRoleResidentKey(queryRoleResident);
  const roleTitle =
    normalizeQueryText(route.query.roleTitle || route.query.title) ||
    roleProfile?.roleTitle ||
    "";
  const roleLabel =
    normalizeQueryText(route.query.roleLabel || route.query.label) ||
    roleProfile?.roleLabel ||
    "";
  return {
    roleResident,
    roleTitle,
    roleLabel,
  };
});
const roleActionProfiles = {
  design_user: [
    {
      key: "design-upload-steel",
      label: "上传钢料清单",
      path: "/design/upload/index",
      query: { sheetType: "steel" },
      type: "primary",
      icon: "Upload",
    },
    {
      key: "design-upload-hardware",
      label: "上传五金清单",
      path: "/design/upload/index",
      query: { sheetType: "hardware" },
      type: "success",
      icon: "Upload",
    },
    {
      key: "design-upload-mold-repair",
      label: "上传修模改模",
      path: "/design/upload/index",
      query: { sheetType: "mold_repair" },
      type: "warning",
      icon: "Upload",
    },
    {
      key: "design-order",
      label: "设计订单",
      path: "/design/order/index",
      icon: "Tickets",
    },
  ],
  design_manager: [
    {
      key: "design-order",
      label: "设计订单",
      path: "/design/order/index",
      type: "primary",
      icon: "Tickets",
    },
  ],
  purchase_user: [
    {
      key: "purchase-split",
      label: "拆单分组",
      path: "/purchase/split-workbench/index",
      type: "primary",
      icon: "Operation",
    },
    {
      key: "purchase-decision",
      label: "采购决策",
      path: "/purchase/decision/index",
      icon: "Tickets",
    },
    {
      key: "purchase-order",
      label: "采购订单",
      path: "/purchase/order/index",
      icon: "Document",
    },
  ],
  purchase_manager: [
    {
      key: "purchase-approval",
      label: "采购审批",
      path: "/purchase/approval/index",
      type: "primary",
      icon: "Checked",
    },
    {
      key: "purchase-decision",
      label: "采购决策",
      path: "/purchase/decision/index",
      icon: "Tickets",
    },
    {
      key: "purchase-overview",
      label: "采购视图",
      path: "/purchase/overview/index",
      icon: "DataAnalysis",
    },
  ],
  outsource_manager: [
    {
      key: "entrust-project",
      label: "委外项目",
      path: "/entrust/project",
      type: "primary",
      icon: "FolderOpened",
    },
    {
      key: "outsource-order",
      label: "委外工单",
      path: "/production/outsourceOrder/index",
      icon: "Document",
    },
    {
      key: "outsource-batch",
      label: "委外批次",
      path: "/production/outsourceBatch/index",
      icon: "Tickets",
    },
    {
      key: "entrust-inquiry",
      label: "询价管理",
      path: "/entrust/inquiry",
      icon: "ChatLineRound",
    },
  ],
  production_planner: [
    {
      key: "smart-scheduling",
      label: "预排产",
      path: "/scheduling/planning/smart",
      type: "primary",
      icon: "Calendar",
    },
    {
      key: "gantt",
      label: "甘特计划",
      path: "/scheduling/planning/gantt",
      icon: "TrendCharts",
    },
  ],
  warehouse_user: [
    {
      key: "arrival-confirm",
      label: "到货确认",
      path: "/purchase/arrival-confirm/index",
      type: "primary",
      icon: "Checked",
    },
    {
      key: "warehouse-inbound",
      label: "入库登记",
      path: "/warehouse/inbound",
      icon: "Box",
    },
    {
      key: "inbound-allocation",
      label: "入库分配",
      path: "/warehouse/inboundAllocation",
      icon: "Box",
    },
  ],
  supplier: [
    {
      key: "supplier-order",
      label: "我的订单",
      path: "/supplier/order/index",
      type: "primary",
      icon: "Document",
    },
    {
      key: "supplier-delivery",
      label: "供应商发货",
      path: "/supplier/delivery/index",
      icon: "Van",
    },
    {
      key: "supplier-inbound",
      label: "入库结果",
      path: "/supplier/inbound/index",
      icon: "Box",
    },
  ],
  processor: [
    {
      key: "processor-order",
      label: "加工订单",
      path: "/entrust/processor/order/index",
      type: "primary",
      icon: "Document",
    },
    {
      key: "processor-progress",
      label: "加工进度",
      path: "/entrust/processor/progress/index",
      icon: "TrendCharts",
    },
  ],
  quality_user: [
    {
      key: "part-check",
      label: "齐套检查",
      path: "/production/partCheck/index",
      type: "primary",
      icon: "Checked",
    },
    {
      key: "exception-center",
      label: "异常中心",
      path: "/scheduling/planning/exception-center",
      icon: "Warning",
    },
  ],
};

const schedulingViewRoutes = {
  gantt: {
    title: "甘特图",
    path: "/scheduling-embed/gantt",
  },
  machine_schedule: {
    title: "机台排程",
    path: "/scheduling-embed/machine-schedule",
  },
};
const roleActionList = computed(() => roleActionProfiles[roleResidentQuery.value.roleResident] || []);
const pageTitle = computed(() => roleResidentQuery.value.roleTitle || "采购 AI 会话");
const pageSubtitle = computed(() => {
  const label = roleResidentQuery.value.roleLabel;
  return label ? `${label}独立角色入口` : "采购 AI 独立入口";
});
const showWarehouseNoticePanel = computed(() => roleResidentQuery.value.roleResident === "warehouse_user");
const agentUrl = computed(() => {
  const url = new URL(`${agentBaseUrl}/chat`);
  url.searchParams.set("embedded", "erp");
  if (handoffTicket.value) {
    url.searchParams.set("handoff", handoffTicket.value);
  }
  appendRoleResidentQuery(url);
  appendSchedulingContextQuery(url);
  url.searchParams.set("_reload", String(reloadNonce.value));
  return url.toString();
});
const erpStandaloneUrl = computed(() => {
  const resolved = router.resolve({
    path: route.path,
    query: route.query,
  });
  return new URL(resolved.href, window.location.origin).toString();
});

function resolveAgentBaseUrl(configuredUrl) {
  const fallbackUrl = buildDefaultAgentUrl();
  const rawUrl = String(configuredUrl || "").trim();
  if (rawUrl.startsWith("/") && typeof window !== "undefined" && window.location?.origin) {
    return new URL(rawUrl, window.location.origin).toString().replace(/\/$/, "");
  }
  try {
    const url = new URL(rawUrl || fallbackUrl, fallbackUrl);
    const currentHost = getCurrentBrowserHost();
    if (currentHost && isLoopbackHost(url.hostname)) {
      url.hostname = currentHost;
    }
    return url.toString().replace(/\/$/, "");
  } catch (error) {
    return fallbackUrl.replace(/\/$/, "");
  }
}

function buildDefaultAgentUrl() {
  if (typeof window === "undefined" || !window.location?.origin) {
    return `http://127.0.0.1:${AGENT_DEFAULT_PORT}`;
  }
  const url = new URL(window.location.origin);
  url.port = AGENT_DEFAULT_PORT;
  url.pathname = "";
  url.search = "";
  url.hash = "";
  return url.toString();
}

function getCurrentBrowserHost() {
  if (typeof window === "undefined") {
    return "";
  }
  return window.location?.hostname || "";
}

function isLoopbackHost(hostname) {
  const host = String(hostname || "").trim().toLowerCase();
  return host === "localhost" || host === "127.0.0.1" || host === "::1" || host === "[::1]";
}

function normalizeQueryText(value) {
  const raw = Array.isArray(value) ? value[0] : value;
  return typeof raw === "string" ? raw.trim() : "";
}

function normalizeRoleResidentKey(value) {
  const raw = normalizeQueryText(value).toLowerCase();
  const profile = roleResidentProfiles[raw];
  return profile?.roleResident || "";
}

function inferRoleResidentFromPath(path) {
  const normalizedPath = String(path || "").replace(/\/+$/, "");
  const lastSegment = normalizedPath.split("/").pop() || "";
  return normalizeQueryText(lastSegment).toLowerCase();
}

function appendRoleResidentQuery(url) {
  const { roleResident, roleTitle, roleLabel } = roleResidentQuery.value;
  if (roleResident) {
    url.searchParams.set("roleResident", roleResident);
  }
  if (roleTitle) {
    url.searchParams.set("roleTitle", roleTitle);
  }
  if (roleLabel) {
    url.searchParams.set("roleLabel", roleLabel);
  }
}

function openRoleAction(action) {
  router.push({
    path: action.path,
    query: action.query || {},
  });
}

async function reloadFrame() {
  await refreshHandoff();
  frameKey.value += 1;
  reloadNonce.value = Date.now();
  await nextTick();
  postErpCredentialsToFrame();
}

function postErpCredentialsToFrame() {
  sendErpCredentialsToFrame();
  window.setTimeout(sendErpCredentialsToFrame, 300);
  window.setTimeout(sendErpCredentialsToFrame, 1000);
  window.setTimeout(sendErpCredentialsToFrame, 2000);
}

function sendErpCredentialsToFrame() {
  const token = getToken();
  const handoff = handoffTicket.value;
  const targetWindow = frameRef.value?.contentWindow;
  if (!targetWindow) {
    return;
  }
  if (handoff) {
    targetWindow.postMessage(
      {
        type: "agent.erpHandoff",
        handoff,
      },
      agentOrigin.value,
    );
  }
  if (token) {
    targetWindow.postMessage(
      {
        type: "agent.erpToken",
        token,
      },
      agentOrigin.value,
    );
  }
}

function queryTextValue(value) {
  if (Array.isArray(value)) {
    return String(value[0] || "").trim();
  }
  return String(value || "").trim();
}

function appendSchedulingContextQuery(url) {
  const order = queryTextValue(route.query.order);
  const part = queryTextValue(route.query.part);
  const mold = queryTextValue(route.query.mold);
  const project = queryTextValue(route.query.project);
  if (order) {
    url.searchParams.set("schedulingOrder", order);
  }
  if (part) {
    url.searchParams.set("schedulingPart", part);
  }
  if (mold) {
    url.searchParams.set("schedulingMold", mold);
  }
  if (project) {
    url.searchParams.set("schedulingProject", project);
  }
}

async function fetchSchedulingPayload(payload) {
  const path = String(payload.path || "");
  const method = String(payload.method || "GET").toUpperCase();
  let data;
  if (payload.body !== undefined && payload.body !== null) {
    const rawBody = String(payload.body);
    try {
      data = JSON.parse(rawBody);
    } catch {
      data = rawBody;
    }
  }
  const response = await schedulingHttp.request({
    url: path,
    method,
    data,
    validateStatus: () => true,
    transformResponse: [(body) => body],
  });
  const responseBody =
    typeof response.data === "string" ? response.data : JSON.stringify(response.data ?? null);
  const isAuthFailure =
    /authentication required/i.test(responseBody) ||
    /frePPLe development/i.test(responseBody) ||
    /<form[\s\S]*name=["']username["']/i.test(responseBody);
  const isHtmlResponse = /^\s*<!doctype html/i.test(responseBody) || /^\s*<html/i.test(responseBody);
  return {
    ok: response.status >= 200 && response.status < 300 && !isAuthFailure && !isHtmlResponse,
    status: response.status,
    body: isAuthFailure
      ? "management-system 内嵌排产服务未授权：请先在预排产工作台确认排产服务已登录。"
      : isHtmlResponse
        ? "management-system 内嵌排产接口返回了 HTML 页面，未返回 JSON 数据。"
        : responseBody,
  };
}

async function handleAgentSchedulingRequest(event) {
  if (event.origin !== agentOrigin.value) {
    return;
  }
  const payload = event.data;
  if (!payload || typeof payload !== "object") {
    return;
  }
  if (payload.type === "agent.schedulingViewRequest") {
    openAgentSchedulingView(payload);
    return;
  }
  if (payload.type !== "agent.schedulingRequest") {
    return;
  }
  const requestId = String(payload.requestId || "");
  const path = String(payload.path || "");
  const targetWindow = frameRef.value?.contentWindow;
  if (!requestId || !path.startsWith("/scheduling/api/") || !targetWindow) {
    return;
  }

  try {
    const result = await fetchSchedulingPayload(payload);
    targetWindow.postMessage(
      {
        type: "agent.schedulingResponse",
        requestId,
        ok: result.ok,
        status: result.status,
        body: result.body,
      },
      agentOrigin.value,
    );
  } catch (error) {
    targetWindow.postMessage(
      {
        type: "agent.schedulingResponse",
        requestId,
        ok: false,
        status: 0,
        body: error instanceof Error ? error.message : "management-system 内嵌排产请求失败",
      },
      agentOrigin.value,
    );
  }
}

function normalizeSchedulingViewQuery(value) {
  const raw = normalizeRouteQuery(value);
  const allowedKeys = [
    "project",
    "mold",
    "part",
    "order",
    "preplan_session",
    "resource",
    "machine",
    "from",
    "to",
    "search",
    "page",
    "page_size",
    "fromAgent",
    "readOnly",
    "readonly",
  ];
  return allowedKeys.reduce((query, key) => {
    const current = raw[key];
    if (Array.isArray(current)) {
      const values = current.map((item) => String(item || "").trim()).filter(Boolean);
      if (values.length) {
        query[key] = values;
      }
      return query;
    }
    const text = String(current || "").trim();
    if (text) {
      query[key] = text;
    }
    return query;
  }, {});
}

function openAgentSchedulingView(payload) {
  const view = String(payload.view || "");
  const routeConfig = schedulingViewRoutes[view];
  if (!routeConfig) {
    return;
  }
  const query = normalizeSchedulingViewQuery(payload.query);
  query.fromAgent = "1";
  query.readOnly = "1";
  if (view === "machine_schedule") {
    const resource = query.resource || query.machine || query.search;
    if (resource) {
      query.resource = resource;
      query.machine = resource;
      if (query.search === resource) {
        delete query.search;
      }
    }
  }
  const resolved = router.resolve({
    path: routeConfig.path,
    query: {
      ...query,
      t: String(Date.now()),
    },
  });
  schedulingViewDialog.value = {
    visible: true,
    title: String(payload.title || routeConfig.title),
    url: new URL(resolved.href, window.location.origin).toString(),
  };
}

function openStandalone() {
  window.open(erpStandaloneUrl.value, "_blank", "noopener,noreferrer");
}

async function refreshHandoff() {
  const requestSeq = ++handoffRequestSeq;
  handoffError.value = "";
  try {
    const response = await createProcurementConversationHandoff();
    const ticket = response?.data?.handoff || "";
    if (requestSeq !== handoffRequestSeq) {
      return;
    }
    handoffTicket.value = String(ticket || "");
    await nextTick();
    postErpCredentialsToFrame();
  } catch (error) {
    if (requestSeq === handoffRequestSeq) {
      handoffTicket.value = "";
      handoffError.value = "Agent 身份交接失败，请刷新或重新登录 ERP。";
    }
  }
}

function startHandoffTimer() {
  stopHandoffTimer();
  handoffTimer = window.setInterval(() => {
    void refreshHandoff();
  }, 240000);
}

function normalizeWarehouseNotice(source = {}) {
  const routeQuery = normalizeRouteQuery(source.routeQuery ?? source.route_query);
  return {
    messageSource: source.messageSource ?? source.message_source ?? "notice",
    messageId: source.messageId ?? source.message_id,
    title: source.title || "供应商发货提醒",
    content: source.content || "",
    contentPreview: source.contentPreview ?? source.content_preview ?? "",
    businessType: source.businessType ?? source.business_type ?? "",
    businessId: source.businessId ?? source.business_id,
    businessNo: source.businessNo ?? source.business_no ?? "",
    operationStatus: source.operationStatus ?? source.operation_status ?? "",
    operationStatusLabel: source.operationStatusLabel ?? source.operation_status_label ?? "",
    routePath: source.routePath ?? source.route_path ?? "",
    routeQuery,
    actionLabel: source.actionLabel ?? source.action_label ?? "",
    supportsRead: source.supportsRead ?? source.supports_read ?? true,
    readFlag: source.readFlag ?? source.read_flag ?? false,
  };
}

function normalizeRouteQuery(value) {
  if (!value) {
    return {};
  }
  if (typeof value === "string") {
    try {
      const parsed = JSON.parse(value);
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (error) {
      return {};
    }
  }
  return typeof value === "object" ? { ...value } : {};
}

function isSupplierDeliveryNotice(notice) {
  return String(notice.businessType || "") === "purchase_supplier_delivery";
}

async function loadWarehouseNoticeList() {
  if (!showWarehouseNoticePanel.value) {
    warehouseNoticeList.value = [];
    return;
  }
  warehouseNoticeLoading.value = true;
  warehouseNoticeError.value = "";
  try {
    const response = await listMessage({
      pageNum: 1,
      pageSize: 20,
      readStatus: "all",
      messageType: "business",
    });
    const rows = response && Array.isArray(response.rows) ? response.rows : [];
    warehouseNoticeList.value = rows
      .map(normalizeWarehouseNotice)
      .filter(isSupplierDeliveryNotice)
      .slice(0, 4);
  } catch (error) {
    warehouseNoticeError.value = "到货提醒加载失败，请稍后刷新";
  } finally {
    warehouseNoticeLoading.value = false;
  }
}

async function markWarehouseNoticeRead(notice) {
  if (!notice?.messageId || notice.readFlag || notice.supportsRead === false) {
    return;
  }
  try {
    await markMessageRead({
      messageSource: notice.messageSource || "notice",
      messageId: notice.messageId,
    });
    notice.readFlag = true;
  } catch (error) {
    // 业务跳转优先，已读失败不阻断仓库处理。
  }
}

function buildDeliveryQuery(notice = {}) {
  const routeQuery = normalizeRouteQuery(notice.routeQuery);
  const query = Object.assign({}, routeQuery, {
    from: routeQuery.from || "message",
    t: String(Date.now()),
  });
  const deliveryId = routeQuery.deliveryId || notice.businessId;
  const deliveryNo = routeQuery.deliveryNo || notice.businessNo;
  if (deliveryId) {
    query.deliveryId = String(deliveryId);
    query.autoOpen = query.autoOpen || "1";
  }
  if (deliveryNo) {
    query.deliveryNo = String(deliveryNo);
  }
  return query;
}

async function openWarehouseArrival(notice) {
  await markWarehouseNoticeRead(notice);
  router.push({
    path: notice.routePath || "/purchase/arrival-confirm/index",
    query: buildDeliveryQuery(notice),
  });
}

async function openWarehouseInbound(notice) {
  await markWarehouseNoticeRead(notice);
  const query = buildDeliveryQuery(notice);
  delete query.autoOpen;
  router.push({
    path: "/warehouse/inbound",
    query: {
      supplierEntry: "1",
      ...query,
    },
  });
}

function startWarehouseNoticeTimer() {
  stopWarehouseNoticeTimer();
  warehouseNoticeTimer = window.setInterval(() => {
    loadWarehouseNoticeList();
  }, 60000);
}

function stopWarehouseNoticeTimer() {
  if (warehouseNoticeTimer) {
    window.clearInterval(warehouseNoticeTimer);
    warehouseNoticeTimer = null;
  }
}

function stopHandoffTimer() {
  if (handoffTimer) {
    window.clearInterval(handoffTimer);
    handoffTimer = null;
  }
}

watch(
  showWarehouseNoticePanel,
  (enabled) => {
    if (enabled) {
      loadWarehouseNoticeList();
      startWarehouseNoticeTimer();
      return;
    }
    warehouseNoticeList.value = [];
    warehouseNoticeError.value = "";
    stopWarehouseNoticeTimer();
  },
  { immediate: true },
);

watch(
  () => route.fullPath,
  () => {
    void refreshHandoff();
  },
);

onMounted(() => {
  window.addEventListener("message", handleAgentSchedulingRequest);
  void refreshHandoff();
  startHandoffTimer();
});

onBeforeUnmount(() => {
  window.removeEventListener("message", handleAgentSchedulingRequest);
  stopHandoffTimer();
  stopWarehouseNoticeTimer();
});
</script>

<style scoped>
.agent-conversation-page {
  position: absolute;
  inset: 0;
  display: flex;
  min-height: 0;
  padding: 10px;
  background: #f3f6fb;
  box-sizing: border-box;
}

:global(html.dark .agent-conversation-page) {
  background: #0f1117;
}

:global(.app-main:has(.agent-conversation-page)) {
  padding-bottom: 0 !important;
  overflow: hidden !important;
}

:global(.app-main:has(.agent-conversation-page) .copyright) {
  display: none !important;
}

.agent-conversation-shell {
  display: flex;
  flex: 1;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-bg-color);
  overflow: hidden;
}

.agent-conversation-toolbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex: 0 0 auto;
  min-height: 58px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);
}

.agent-conversation-toolbar__main {
  display: flex;
  align-items: center;
  gap: 16px;
  flex: 1 1 auto;
  min-width: 0;
  flex-wrap: wrap;
}

.agent-conversation-toolbar h2 {
  margin: 0;
  font-size: 16px;
  line-height: 1.3;
  color: var(--el-text-color-primary);
}

.agent-conversation-toolbar span {
  display: block;
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-conversation-actions {
  display: flex;
  gap: 8px;
  flex: 0 0 auto;
}

.agent-conversation-role-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 0 1 auto;
  flex-wrap: wrap;
}

.agent-conversation-frame {
  flex: 1;
  width: 100%;
  min-height: 0;
  border: 0;
  background: #fff;
}

:global(.agent-scheduling-view-dialog) {
  --el-dialog-margin-top: 4vh;
}

:global(.agent-scheduling-view-dialog .el-dialog__body) {
  height: 82vh;
  padding: 0;
  overflow: hidden;
}

.agent-scheduling-view-frame {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
  background: #fff;
}

.agent-conversation-warehouse-notices {
  flex: 0 0 auto;
  display: grid;
  gap: 8px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: #f8fafc;
}

.agent-conversation-warehouse-notices__head,
.agent-conversation-warehouse-notices__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-width: 0;
}

.agent-conversation-warehouse-notices__head strong {
  display: block;
  color: var(--el-text-color-primary);
  font-size: 14px;
  line-height: 1.3;
}

.agent-conversation-warehouse-notices__head span {
  display: block;
  margin-top: 2px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-conversation-warehouse-notices__list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 8px;
}

.agent-conversation-warehouse-notices__item {
  align-items: flex-start;
  min-height: 82px;
  padding: 10px;
  border: 1px solid #d9e2ef;
  border-radius: 8px;
  background: var(--el-bg-color);
}

.agent-conversation-warehouse-notices__content {
  flex: 1 1 auto;
  min-width: 0;
}

.agent-conversation-warehouse-notices__title {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.agent-conversation-warehouse-notices__title span {
  overflow: hidden;
  color: var(--el-text-color-primary);
  font-size: 13px;
  font-weight: 600;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-conversation-warehouse-notices__content p {
  display: -webkit-box;
  margin: 6px 0 0;
  overflow: hidden;
  color: var(--el-text-color-regular);
  font-size: 12px;
  line-height: 1.5;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.agent-conversation-warehouse-notices__actions {
  display: flex;
  flex: 0 0 auto;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

@media (max-width: 720px) {
  .agent-conversation-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .agent-conversation-actions,
  .agent-conversation-role-actions {
    width: 100%;
  }

  .agent-conversation-warehouse-notices__item {
    flex-direction: column;
  }

  .agent-conversation-warehouse-notices__actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
