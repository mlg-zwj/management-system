<template>
  <div class="app-container supplier-ai-page">
    <div class="supplier-ai-page__header">
      <div>
        <h2>采购 AI 会话</h2>
        <p>查看当前供应商相关的采购询价、报价和订单会话。</p>
      </div>
      <div class="supplier-ai-page__actions">
        <span v-if="lastSyncedAt" class="supplier-ai-page__sync">上次同步 {{ formatSyncTime(lastSyncedAt) }}</span>
        <el-button icon="Refresh" :loading="syncing" @click="refreshPageData()">刷新</el-button>
        <el-button type="primary" icon="ChatDotRound" @click="openAllConversations">全部会话</el-button>
      </div>
    </div>

    <el-form ref="queryRef" :model="queryParams" :inline="true" class="supplier-ai-page__filters">
      <el-form-item label="关键词" prop="keyword">
        <el-input
          v-model="queryParams.keyword"
          placeholder="订单号/询价号/会话ID"
          clearable
          style="width: 240px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="业务阶段" prop="bizStage">
        <el-select v-model="queryParams.bizStage" placeholder="全部阶段" clearable style="width: 150px">
          <el-option v-for="item in stageOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="会话状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="全部状态" clearable style="width: 170px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="conversationList" border>
      <el-table-column label="会话单号" align="center" min-width="180" show-overflow-tooltip>
        <template #default="scope">{{ displayConversationNo(scope.row) }}</template>
      </el-table-column>
      <el-table-column label="阶段" align="center" prop="bizStage" width="110">
        <template #default="scope">
          <el-tag :type="stageTagType(scope.row.bizStage)">{{ stageLabel(scope.row.bizStage) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="130">
        <template #default="scope">
          <el-tag :type="statusTagType(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="最近消息" align="left" prop="lastMessagePreview" min-width="220" show-overflow-tooltip>
        <template #default="scope">{{ scope.row.lastMessagePreview || "-" }}</template>
      </el-table-column>
      <el-table-column label="未读" align="center" prop="unreadCountSupplier" width="90">
        <template #default="scope">
          <el-tag v-if="unreadCount(scope.row) > 0" type="danger">{{ unreadCount(scope.row) }}</el-tag>
          <span v-else>0</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" width="170">
        <template #default="scope">{{ formatConversationTime(scope.row) }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="140" fixed="right">
        <template #default="scope">
          <el-button link type="primary" icon="ChatDotRound" @click="openConversation(scope.row)">打开会话</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getConversations"
    />

    <ProcurementConversationDialog
      v-model="conversationOpen"
      mode="supplier"
      title="采购 AI 会话"
      :resolve-payload="conversationResolvePayload"
      :list-params="conversationListParams"
      :preferred-session-id="preferredSessionId"
      @supplier-order-confirmed="refreshPageData({ silent: true })"
    />
  </div>
</template>

<script setup name="SupplierAiConversation">
import { getCurrentInstance, onBeforeUnmount, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import {
  listSupplierAiConversation,
  syncSupplierAiConversationActiveOrders,
} from "@/api/supplier/aiConversation";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";

const { proxy } = getCurrentInstance();

const loading = ref(false);
const conversationList = ref([]);
const total = ref(0);
const conversationOpen = ref(false);
const conversationResolvePayload = ref(null);
const conversationListParams = ref({});
const preferredSessionId = ref(null);
const syncing = ref(false);
const lastSyncedAt = ref("");
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  keyword: undefined,
  bizStage: undefined,
  status: undefined,
});

const POLL_INTERVAL = 15000;
const localErrorConfig = { showError: false };
let pollTimer = null;

const stageOptions = [
  { label: "询价", value: "decision" },
  { label: "订单", value: "order" },
  { label: "直接下单", value: "direct_order" },
];

const statusOptions = [
  { label: "已发询价", value: "inquiry_sent" },
  { label: "报价待确认", value: "quote_draft_from_file" },
  { label: "已报价", value: "quote_submitted" },
  { label: "已生成订单", value: "order_created" },
  { label: "采购已拒绝", value: "buyer_rejected" },
  { label: "已中标", value: "awarded" },
  { label: "未中标", value: "not_awarded" },
  { label: "已接单", value: "order_accepted" },
  { label: "已拒单", value: "order_rejected" },
];

async function syncActiveOrders(options = {}) {
  if (syncing.value) {
    return null;
  }
  syncing.value = true;
  try {
    const response = await syncSupplierAiConversationActiveOrders(localErrorConfig);
    const result = response.data || response;
    lastSyncedAt.value = result?.lastSyncedAt || new Date().toISOString();
    return result;
  } catch (error) {
    if (!options.silent) {
      ElMessage.error(error?.message || "同步未结束会话失败");
    }
    return null;
  } finally {
    syncing.value = false;
  }
}

async function getConversations(options = {}) {
  if (!options.silent) {
    loading.value = true;
  }
  try {
    const response = await listSupplierAiConversation(queryParams.value, localErrorConfig);
    conversationList.value = response.rows || response.data || [];
    total.value = response.total || conversationList.value.length || 0;
  } catch (error) {
    if (!options.silent) {
      ElMessage.error(error?.message || "加载供应商 AI 会话失败");
    }
  } finally {
    if (!options.silent) {
      loading.value = false;
    }
  }
}

async function refreshPageData(options = {}) {
  await syncActiveOrders(options);
  await getConversations(options);
}

function openAllConversations() {
  conversationResolvePayload.value = null;
  conversationListParams.value = {};
  preferredSessionId.value = null;
  conversationOpen.value = true;
}

function openConversation(row = {}) {
  const sessionId = row.id || row.externalSessionId || row.external_session_id;
  if (!sessionId) {
    ElMessage.warning("缺少 AI 会话信息");
    return;
  }
  conversationResolvePayload.value = null;
  conversationListParams.value = {
    keyword: row.externalInquiryId || row.external_inquiry_id || row.orderNo || row.order_no || row.groupNo || row.group_no || sessionId,
  };
  preferredSessionId.value = sessionId;
  conversationOpen.value = true;
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getConversations();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function displayConversationNo(row = {}) {
  return row.orderNo || row.order_no || row.groupNo || row.group_no || row.externalInquiryId || row.external_inquiry_id || "-";
}

function unreadCount(row = {}) {
  return Number(row.unreadCountSupplier || row.unread_count_supplier || 0);
}

function stageLabel(stage) {
  return stageOptions.find((item) => item.value === stage)?.label || "未知";
}

function stageTagType(stage) {
  if (stage === "decision") {
    return "warning";
  }
  if (stage === "direct_order") {
    return "success";
  }
  return "primary";
}

function statusLabel(status) {
  return statusOptions.find((item) => item.value === status)?.label || status || "未知";
}

function statusTagType(status) {
  if (["quote_submitted", "awarded", "order_accepted"].includes(status)) {
    return "success";
  }
  if (["buyer_rejected", "not_awarded", "order_rejected"].includes(status)) {
    return "danger";
  }
  if (["quote_draft_from_file", "order_created"].includes(status)) {
    return "warning";
  }
  return "primary";
}

function formatConversationTime(row = {}) {
  return parseTime(row.lastMessageAt || row.last_message_at || row.updatedAt || row.updated_at || row.createdAt || row.created_at, "{y}-{m}-{d} {h}:{i}:{s}") || "-";
}

function formatSyncTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}:${String(date.getSeconds()).padStart(2, "0")}`;
}

function startPolling() {
  stopPolling();
  if (document.hidden) {
    return;
  }
  pollTimer = window.setInterval(() => {
    if (!document.hidden) {
      getConversations({ silent: true });
    }
  }, POLL_INTERVAL);
}

function stopPolling() {
  if (pollTimer) {
    window.clearInterval(pollTimer);
    pollTimer = null;
  }
}

function handleVisibilityChange() {
  if (document.hidden) {
    stopPolling();
  } else {
    getConversations({ silent: true });
    startPolling();
  }
}

onMounted(async () => {
  await refreshPageData();
  startPolling();
  document.addEventListener("visibilitychange", handleVisibilityChange);
});

onBeforeUnmount(() => {
  stopPolling();
  document.removeEventListener("visibilitychange", handleVisibilityChange);
});
</script>

<style scoped>
.supplier-ai-page__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
  padding: 16px 18px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.supplier-ai-page__header h2 {
  margin: 0;
  font-size: 18px;
  color: #1f2937;
}

.supplier-ai-page__header p {
  margin: 6px 0 0;
  color: #6b7280;
}

.supplier-ai-page__actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.supplier-ai-page__sync {
  color: #64748b;
  font-size: 13px;
  white-space: nowrap;
}

.supplier-ai-page__filters {
  padding: 16px 16px 0;
  margin-bottom: 14px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

@media (max-width: 768px) {
  .supplier-ai-page__header {
    align-items: flex-start;
    flex-direction: column;
  }

  .supplier-ai-page__actions {
    flex-wrap: wrap;
  }
}
</style>
