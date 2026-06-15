<template>
  <div class="app-container agent-conversation-page">
    <section class="agent-conversation-shell">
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
        :src="agentUrl"
        class="agent-conversation-frame"
        :title="roleResidentQuery.roleTitle || 'Agent 会话'"
        @load="postErpCredentialsToFrame"
      />
    </section>
  </div>
</template>

<script setup name="AiProcurementConversation">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { createProcurementConversationHandoff } from "@/api/ai/procurementConversation";
import { listMessage, markMessageRead } from "@/api/system/message";
import { getToken } from "@/utils/auth";

const route = useRoute();
const router = useRouter();
const frameRef = ref(null);
const handoffTicket = ref("");
const handoffError = ref("");
let handoffRequestSeq = 0;
const warehouseNoticeList = ref([]);
const warehouseNoticeLoading = ref(false);
const warehouseNoticeError = ref("");
let warehouseNoticeTimer = null;
let handoffTimer = null;
const AGENT_DEFAULT_PORT = "19081";
const agentBaseUrl = resolveAgentBaseUrl(import.meta.env.VITE_AGENT_WEB_URL);
const pausedRoleResidentKeys = new Set(["warehouse", "warehouse_user", "warehouse-user"]);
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
  if (
    isPausedRoleResidentKey(queryRoleResident) ||
    isPausedRoleResidentKey(paramRoleResident) ||
    isPausedRoleResidentKey(pathRoleResident)
  ) {
    return {
      roleResident: "",
      roleTitle: "",
      roleLabel: "",
    };
  }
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
const showWarehouseNoticePanel = computed(() => roleResidentQuery.value.roleResident === "warehouse_user");
const agentUrl = computed(() => {
  const entryPath = roleResidentQuery.value.roleResident ? "/todo" : "/chat";
  const url = new URL(`${agentBaseUrl}${entryPath}`);
  url.searchParams.set("embedded", "erp");
  if (handoffTicket.value) {
    url.searchParams.set("handoff", handoffTicket.value);
  }
  appendRoleResidentQuery(url);
  return url.toString();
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

function isPausedRoleResidentKey(value) {
  return pausedRoleResidentKeys.has(normalizeQueryText(value).toLowerCase());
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
    warehouseNoticeList.value = (response?.rows || [])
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
  const query = {
    ...routeQuery,
    from: routeQuery.from || "message",
    t: String(Date.now()),
  };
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
  void refreshHandoff();
  startHandoffTimer();
});

onBeforeUnmount(() => {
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
  padding: 0;
  background: var(--el-bg-color);
  box-sizing: border-box;
}

:global(html.dark .agent-conversation-page) {
  background: var(--el-bg-color);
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
  border: 0;
  border-radius: 0;
  background: transparent;
  overflow: hidden;
}

.agent-conversation-frame {
  flex: 1;
  width: 100%;
  min-height: 0;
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
  .agent-conversation-warehouse-notices__item {
    flex-direction: column;
  }

  .agent-conversation-warehouse-notices__actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
