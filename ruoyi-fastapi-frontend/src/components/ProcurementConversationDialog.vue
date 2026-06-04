<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="min(1380px, calc(100vw - 48px))"
    top="24px"
    append-to-body
    class="procurement-conversation-dialog"
    @opened="handleOpened"
  >
    <div class="proc-chat-shell">
      <aside class="proc-chat-sidebar">
        <div class="proc-chat-sidebar__header">
          <div class="proc-chat-sidebar__title">{{ sidebarTitle }}</div>
          <el-button icon="Refresh" circle @click="loadSessions()" />
        </div>
        <el-input
          v-model="query.keyword"
          clearable
          prefix-icon="Search"
          placeholder="搜索订单号/供应商"
          @keyup.enter="loadSessions()"
          @clear="loadSessions()"
        />
        <el-select v-model="query.status" clearable placeholder="全部状态" class="proc-chat-filter" @change="loadSessions()">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <div v-loading="sessionLoading" class="proc-chat-session-list">
          <button
            v-for="session in sessions"
            :key="session.id || session.externalSessionId"
            type="button"
            :class="['proc-chat-session', { 'is-active': currentSession?.id === session.id }]"
            @click="selectSession(session)"
          >
            <div class="proc-chat-session__main">
              <span class="proc-chat-session__order">{{ session.orderNo || session.groupNo || "-" }}</span>
              <el-tag size="small" :type="statusTagType(session.status)">{{ statusLabel(session.status) }}</el-tag>
            </div>
            <div class="proc-chat-session__meta">{{ session.supplierName || session.supplierCode || "-" }}</div>
            <div class="proc-chat-session__meta">外部会话：{{ session.externalSessionId || "待创建" }}</div>
            <div class="proc-chat-session__footer">
              <span>{{ formatTime(session.lastMessageAt || session.updatedAt || session.createdAt) }}</span>
              <span v-if="unreadCount(session) > 0" class="proc-chat-session__badge">{{ unreadCount(session) }}</span>
            </div>
          </button>
          <el-empty v-if="!sessionLoading && sessions.length === 0" description="暂无会话" :image-size="80" />
        </div>
      </aside>

      <section class="proc-chat-main">
        <template v-if="currentSession">
          <header class="proc-chat-main__header">
            <div>
              <div class="proc-chat-main__title">{{ currentSession.orderNo || currentSession.groupNo || "采购会话" }}</div>
              <div class="proc-chat-main__subtitle">{{ currentSession.supplierName || currentSession.supplierCode || "-" }}</div>
            </div>
            <div class="proc-chat-main__tools">
              <el-button
                v-if="canAwardCurrentSession"
                type="primary"
                size="small"
                :loading="awarding"
                @click="awardCurrentSession"
              >
                确认下单
              </el-button>
              <el-tag :type="statusTagType(currentSession.status)">{{ statusLabel(currentSession.status) }}</el-tag>
            </div>
          </header>

          <div v-loading="messageLoading" ref="messageBoxRef" class="proc-chat-messages">
            <template v-if="messages.length">
              <div
                v-for="message in messages"
                :key="message.id || `${message.role}-${message.createdAt}`"
                :class="['proc-chat-message', messageClass(message)]"
              >
                <div class="proc-chat-avatar">{{ avatarText(message) }}</div>
                <div class="proc-chat-bubble">
                  <div class="proc-chat-bubble__sender">
                    {{ message.senderName || roleLabel(message.role) }}
                    <span>{{ formatTime(message.createdAt) }}</span>
                  </div>
                  <div class="proc-chat-bubble__content">{{ message.content }}</div>
                </div>
              </div>
            </template>
            <div v-else class="proc-chat-empty">
              <el-icon><ChatDotRound /></el-icon>
              <span>当前会话暂无消息</span>
            </div>
          </div>

          <footer class="proc-chat-input">
            <el-input
              v-model="inputText"
              type="textarea"
              :rows="3"
              resize="none"
              placeholder="输入聊天消息"
              @keydown="handleKeydown"
            />
            <div class="proc-chat-input__actions">
              <el-button type="primary" :loading="sending" :disabled="!inputText.trim()" @click="sendMessage">发送</el-button>
            </div>
          </footer>
        </template>
        <div v-else class="proc-chat-main-empty">
          <el-icon><ChatDotRound /></el-icon>
          <span>选择一个会话开始聊天</span>
        </div>
      </section>
    </div>
  </el-dialog>
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from "vue";
import { ChatDotRound } from "@element-plus/icons-vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  awardPurchaseAiConversation,
  listPurchaseAiConversation,
  listPurchaseAiConversationMessages,
  resolvePurchaseAiConversation,
  sendPurchaseAiConversationMessage,
} from "@/api/purchase/aiConversation";
import {
  listSupplierAiConversation,
  listSupplierAiConversationMessages,
  resolveSupplierAiConversation,
  sendSupplierAiConversationMessage,
} from "@/api/supplier/aiConversation";
import {
  listProcurementConversation,
  listProcurementConversationMessages,
  sendProcurementConversationMessage,
} from "@/api/ai/procurementConversation";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  mode: { type: String, default: "purchase" },
  title: { type: String, default: "" },
  resolvePayload: { type: Object, default: null },
  listParams: { type: Object, default: () => ({}) },
});

const emit = defineEmits(["update:modelValue", "resolved"]);

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

const statusOptions = [
  { label: "已发询价", value: "inquiry_sent" },
  { label: "报价待确认", value: "quote_draft_from_file" },
  { label: "已报价", value: "quote_submitted" },
  { label: "已中标", value: "awarded" },
  { label: "未中标", value: "not_awarded" },
  { label: "已接单", value: "order_accepted" },
  { label: "已拒单", value: "order_rejected" },
];

const query = reactive({ keyword: "", status: "" });
const sessions = ref([]);
const currentSession = ref(null);
const messages = ref([]);
const inputText = ref("");
const sessionLoading = ref(false);
const messageLoading = ref(false);
const sending = ref(false);
const awarding = ref(false);
const messageBoxRef = ref(null);

const apiMap = {
  purchase: {
    list: listPurchaseAiConversation,
    resolve: resolvePurchaseAiConversation,
    messages: listPurchaseAiConversationMessages,
    send: sendPurchaseAiConversationMessage,
  },
  supplier: {
    list: listSupplierAiConversation,
    resolve: resolveSupplierAiConversation,
    messages: listSupplierAiConversationMessages,
    send: sendSupplierAiConversationMessage,
  },
  admin: {
    list: listProcurementConversation,
    resolve: null,
    messages: listProcurementConversationMessages,
    send: sendProcurementConversationMessage,
  },
};

const currentApi = computed(() => apiMap[props.mode] || apiMap.purchase);
const dialogTitle = computed(() => props.title || "采购供应商会话");
const sidebarTitle = computed(() => (props.mode === "supplier" ? "供应商会话列表" : "采购会话列表"));
const canAwardCurrentSession = computed(
  () => props.mode === "purchase" && currentSession.value?.status === "quote_submitted" && !!currentSession.value?.id,
);

watch(
  () => props.modelValue,
  (value) => {
    if (!value) {
      inputText.value = "";
    }
  },
);

async function handleOpened() {
  if (props.resolvePayload && currentApi.value.resolve) {
    await resolveCurrentConversation();
  } else {
    await loadSessions();
  }
}

async function resolveCurrentConversation() {
  sessionLoading.value = true;
  try {
    const response = await currentApi.value.resolve(props.resolvePayload);
    const resolved = response.data || response;
    emit("resolved", resolved);
    await loadSessions(resolved?.id);
  } catch (error) {
    ElMessage.error(error?.message || "打开采购会话失败");
  } finally {
    sessionLoading.value = false;
  }
}

async function loadSessions(preferredId) {
  sessionLoading.value = true;
  try {
    const params = {
      pageNum: 1,
      pageSize: 50,
      ...props.listParams,
      keyword: query.keyword || undefined,
      status: query.status || undefined,
    };
    const response = await currentApi.value.list(params);
    sessions.value = response.rows || response.data || [];
    const target =
      sessions.value.find((item) => String(item.id) === String(preferredId)) ||
      sessions.value.find((item) => String(item.id) === String(currentSession.value?.id)) ||
      sessions.value[0];
    if (target) {
      await selectSession(target);
    } else {
      currentSession.value = null;
      messages.value = [];
    }
  } catch (error) {
    ElMessage.error(error?.message || "加载采购会话失败");
  } finally {
    sessionLoading.value = false;
  }
}

async function selectSession(session) {
  currentSession.value = session;
  await loadMessages();
}

async function loadMessages() {
  if (!currentSession.value?.id) return;
  messageLoading.value = true;
  try {
    const response = await currentApi.value.messages(currentSession.value.id);
    messages.value = response.data || [];
    await scrollToBottom();
  } catch (error) {
    ElMessage.error(error?.message || "加载聊天记录失败");
  } finally {
    messageLoading.value = false;
  }
}

async function sendMessage() {
  if (!currentSession.value?.id || !inputText.value.trim()) return;
  sending.value = true;
  const content = inputText.value.trim();
  try {
    const response = await currentApi.value.send(currentSession.value.id, { content, attachments: [] });
    const sent = response.data || response;
    messages.value.push(sent);
    inputText.value = "";
    await scrollToBottom();
    await loadSessions(currentSession.value.id);
  } catch (error) {
    ElMessage.error(error?.message || "发送消息失败");
  } finally {
    sending.value = false;
  }
}

function handleKeydown(event) {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
}

async function scrollToBottom() {
  await nextTick();
  const el = messageBoxRef.value;
  if (el) {
    el.scrollTop = el.scrollHeight;
  }
}

function statusLabel(status) {
  return Object.fromEntries(statusOptions.map((item) => [item.value, item.label]))[status] || "未知状态";
}

function statusTagType(status) {
  return {
    inquiry_sent: "primary",
    quote_draft_from_file: "warning",
    quote_submitted: "success",
    awarded: "success",
    not_awarded: "info",
    order_accepted: "success",
    order_rejected: "danger",
  }[status] || "info";
}

function unreadCount(session) {
  return props.mode === "supplier" ? Number(session.unreadCountSupplier || 0) : Number(session.unreadCountBuyer || 0);
}

function formatTime(value) {
  if (!value) return "-";
  return String(value).replace("T", " ").slice(0, 19);
}

function messageClass(message) {
  const role = normalizeMessageRole(message.role);
  if (role === "assistant" || role === "ai" || role === "system") return "is-left";
  if (role === "user") return "is-right";
  if (props.mode === "supplier") {
    return role === "supplier" ? "is-right" : "is-left";
  }
  return role === "buyer" || role === "admin" ? "is-right" : "is-left";
}

async function awardCurrentSession() {
  if (!canAwardCurrentSession.value || awarding.value) return;
  try {
    await ElMessageBox.confirm(
      "确认后将选中该供应商报价并通知供应商确认接单，是否继续？",
      "确认下单",
      {
        type: "warning",
        confirmButtonText: "确认下单",
        cancelButtonText: "取消",
      },
    );
  } catch {
    return;
  }

  awarding.value = true;
  try {
    const response = await awardPurchaseAiConversation(currentSession.value.id);
    const updated = response.data || response;
    if (updated?.id) {
      currentSession.value = { ...currentSession.value, ...updated };
    }
    ElMessage.success("已确认下单，等待供应商确认接单");
    await loadSessions(currentSession.value.id);
    await loadMessages();
  } catch (error) {
    ElMessage.error(error?.message || "确认下单失败");
  } finally {
    awarding.value = false;
  }
}

function avatarText(message) {
  const name = message.senderName || roleLabel(message.role);
  return String(name || "?").slice(0, 1);
}

function roleLabel(role) {
  return {
    buyer: "采购",
    supplier: "供应商",
    admin: "AI管理",
    user: "用户",
    assistant: "AI",
    ai: "AI",
    system: "系统",
  }[normalizeMessageRole(role)] || "用户";
}

function normalizeMessageRole(role) {
  const value = String(role || "").trim().toLowerCase();
  if (["buyer", "purchase", "purchaser"].includes(value)) return "buyer";
  if (["supplier", "vendor"].includes(value)) return "supplier";
  if (["ai_admin", "admin"].includes(value)) return "admin";
  if (["assistant", "ai", "system"].includes(value)) return value;
  return "user";
}
</script>

<style scoped>
:deep(.procurement-conversation-dialog) {
  max-height: calc(100vh - 48px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

:deep(.procurement-conversation-dialog .el-dialog__body) {
  flex: 1;
  min-height: 0;
  padding: 0 16px 16px;
  overflow: hidden;
}

.proc-chat-shell {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  height: min(72vh, calc(100vh - 150px));
  min-height: 420px;
  max-height: calc(100vh - 150px);
  min-width: 0;
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
}

.proc-chat-sidebar {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
  padding: 14px;
  background: #fff;
  border-right: 1px solid #e5e7eb;
}

.proc-chat-sidebar__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.proc-chat-sidebar__title {
  font-size: 16px;
  font-weight: 700;
  color: #1f2937;
}

.proc-chat-filter {
  width: 100%;
}

.proc-chat-session-list {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.proc-chat-session {
  width: 100%;
  display: block;
  margin-bottom: 10px;
  padding: 12px;
  color: #374151;
  text-align: left;
  cursor: pointer;
  background: #f8fafc;
  border: 1px solid #edf0f5;
  border-radius: 8px;
}

.proc-chat-session.is-active {
  color: #fff;
  background: #2f80ed;
  border-color: #2f80ed;
}

.proc-chat-session__main,
.proc-chat-session__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.proc-chat-session__order {
  overflow: hidden;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.proc-chat-session__meta {
  margin-top: 6px;
  overflow: hidden;
  font-size: 12px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.proc-chat-session__footer {
  margin-top: 8px;
  font-size: 12px;
}

.proc-chat-session__badge {
  min-width: 18px;
  height: 18px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 6px;
  color: #fff;
  background: #ef4444;
  border-radius: 9px;
}

.proc-chat-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background: #eef0f3;
}

.proc-chat-main__header {
  height: 68px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 24px;
  background: #f8fafc;
  border-bottom: 1px solid #d9dde5;
}

.proc-chat-main__title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.proc-chat-main__subtitle {
  margin-top: 4px;
  font-size: 13px;
  color: #6b7280;
}

.proc-chat-main__tools {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.proc-chat-messages {
  flex: 1;
  min-height: 0;
  padding: 22px 26px;
  overflow: auto;
}

.proc-chat-empty,
.proc-chat-main-empty {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: #9ca3af;
}

.proc-chat-empty .el-icon,
.proc-chat-main-empty .el-icon {
  font-size: 54px;
}

.proc-chat-message {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 18px;
}

.proc-chat-message.is-right {
  flex-direction: row-reverse;
}

.proc-chat-avatar {
  width: 34px;
  height: 34px;
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: #d1d5db;
  border-radius: 50%;
}

.proc-chat-message.is-right .proc-chat-avatar {
  background: #2f80ed;
}

.proc-chat-bubble {
  max-width: min(620px, 72%);
  padding: 12px 14px;
  color: #1f2937;
  background: #fff;
  border-radius: 8px;
}

.proc-chat-message.is-right .proc-chat-bubble {
  background: #dbeafe;
}

.proc-chat-bubble__sender {
  display: flex;
  gap: 10px;
  margin-bottom: 6px;
  font-size: 12px;
  color: #6b7280;
}

.proc-chat-message.is-right .proc-chat-bubble__sender {
  justify-content: flex-end;
}

.proc-chat-bubble__content {
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.proc-chat-input {
  padding: 14px 18px;
  background: #f8fafc;
  border-top: 1px solid #d9dde5;
}

.proc-chat-input__actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 10px;
}

@media (max-width: 960px) {
  :deep(.procurement-conversation-dialog) {
    width: calc(100vw - 24px) !important;
    max-height: calc(100vh - 24px);
  }

  :deep(.procurement-conversation-dialog .el-dialog__body) {
    padding: 0 10px 10px;
  }

  .proc-chat-shell {
    grid-template-columns: 1fr;
    height: calc(100vh - 120px);
    min-height: 0;
  }

  .proc-chat-sidebar {
    max-height: 260px;
    border-right: none;
    border-bottom: 1px solid #e5e7eb;
  }
}
</style>
