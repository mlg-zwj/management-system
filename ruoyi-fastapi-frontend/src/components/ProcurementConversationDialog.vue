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
    <div :class="['proc-chat-shell', { 'is-single-session': hideSessionList }]">
      <aside v-if="!hideSessionList" class="proc-chat-sidebar">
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
        <template v-if="launchFormOpen">
          <header class="proc-chat-main__header">
            <div>
              <div class="proc-chat-main__title">{{ launchForm.title }}</div>
              <div class="proc-chat-main__subtitle">{{ launchForm.supplierName || "待选择供应商" }}</div>
            </div>
            <el-tag type="primary">{{ launchForm.type === "direct_order" ? "待供应商确认" : "询价" }}</el-tag>
          </header>
          <div class="proc-chat-form-panel">
            <el-form :model="launchForm" label-width="96px">
              <div class="proc-chat-form-grid">
                <el-form-item label="分组号">
                  <el-input v-model="launchForm.groupNo" disabled />
                </el-form-item>
                <el-form-item label="订单号">
                  <el-input v-model="launchForm.orderNo" disabled placeholder="暂未生成订单" />
                </el-form-item>
                <el-form-item label="供应商">
                  <el-input v-model="launchForm.supplierName" disabled />
                </el-form-item>
                <el-form-item label="期望交期">
                  <el-date-picker v-model="launchForm.deliveryDueAt" value-format="YYYY-MM-DD" type="date" style="width: 100%" />
                </el-form-item>
              </div>
              <el-form-item label="明细">
                <el-table :data="launchForm.items" border size="small" class="proc-chat-form-table">
                  <el-table-column prop="lineNo" label="#" width="54" align="center" />
                  <el-table-column prop="partName" label="物料/零件" min-width="170" show-overflow-tooltip />
                  <el-table-column prop="spec" label="规格" min-width="150" show-overflow-tooltip />
                  <el-table-column prop="quantity" label="数量" width="100" align="right" />
                  <el-table-column prop="unit" label="单位" width="80" align="center" />
                  <el-table-column v-if="launchForm.type === 'direct_order'" prop="unitPrice" label="单价" width="110" align="right" />
                  <el-table-column v-if="launchForm.type === 'direct_order'" prop="totalPrice" label="金额" width="120" align="right" />
                </el-table>
              </el-form-item>
              <el-form-item label="备注">
                <el-input v-model="launchForm.remark" type="textarea" :rows="4" placeholder="写给供应商的说明" />
              </el-form-item>
              <div class="proc-chat-form-actions">
                <el-button @click="launchFormOpen = false">取消</el-button>
                <el-button type="primary" :loading="launchSubmitting" @click="submitLaunchForm">
                  {{ launchForm.type === "direct_order" ? "通知供应商确认" : "发送询价表单" }}
                </el-button>
              </div>
            </el-form>
          </div>
        </template>
        <template v-else-if="currentSession">
          <header class="proc-chat-main__header">
            <div>
              <div class="proc-chat-main__title">{{ currentSession.orderNo || currentSession.groupNo || "采购会话" }}</div>
              <div class="proc-chat-main__subtitle">{{ currentSession.supplierName || currentSession.supplierCode || "-" }}</div>
            </div>
            <div class="proc-chat-main__tools">
              <el-button v-if="canSubmitSupplierQuote" type="primary" plain @click="openSupplierQuoteForm">填写报价</el-button>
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
            <div v-if="supplierQuoteOpen" class="proc-chat-quote-panel">
              <el-form :model="supplierQuoteForm" label-width="92px">
                <div class="proc-chat-form-grid">
                  <el-form-item label="联系人">
                    <el-input v-model="supplierQuoteForm.contactName" placeholder="请输入联系人" />
                  </el-form-item>
                  <el-form-item label="联系电话">
                    <el-input v-model="supplierQuoteForm.contactPhone" placeholder="请输入联系电话" />
                  </el-form-item>
                  <el-form-item label="承诺交期">
                    <el-date-picker v-model="supplierQuoteForm.deliveryDate" value-format="YYYY-MM-DD" type="date" style="width: 100%" />
                  </el-form-item>
                  <el-form-item label="有效期">
                    <el-date-picker v-model="supplierQuoteForm.validUntil" value-format="YYYY-MM-DD" type="date" style="width: 100%" />
                  </el-form-item>
                </div>
                <el-form-item label="报价明细">
                  <el-table :data="supplierQuoteForm.items" border size="small" class="proc-chat-form-table">
                    <el-table-column label="物料/零件" min-width="160">
                      <template #default="{ row }">
                        <el-input v-model="row.partName" placeholder="物料名称" />
                      </template>
                    </el-table-column>
                    <el-table-column label="规格" min-width="140">
                      <template #default="{ row }">
                        <el-input v-model="row.spec" placeholder="规格" />
                      </template>
                    </el-table-column>
                    <el-table-column label="数量" width="110">
                      <template #default="{ row }">
                        <el-input-number v-model="row.quantity" :min="0" :controls="false" style="width: 100%" />
                      </template>
                    </el-table-column>
                    <el-table-column label="单价" width="120">
                      <template #default="{ row }">
                        <el-input-number v-model="row.unitPrice" :min="0" :precision="2" :controls="false" style="width: 100%" />
                      </template>
                    </el-table-column>
                    <el-table-column label="操作" width="80" align="center">
                      <template #default="{ $index }">
                        <el-button link type="danger" @click="removeSupplierQuoteItem($index)">删除</el-button>
                      </template>
                    </el-table-column>
                  </el-table>
                </el-form-item>
                <el-form-item label="备注">
                  <el-input v-model="supplierQuoteForm.remark" type="textarea" :rows="2" placeholder="报价说明、付款条件等" />
                </el-form-item>
                <div class="proc-chat-form-actions">
                  <el-button @click="addSupplierQuoteItem">新增明细</el-button>
                  <el-button @click="supplierQuoteOpen = false">取消</el-button>
                  <el-button type="primary" :loading="supplierQuoteSubmitting" @click="submitSupplierQuoteForm">提交报价</el-button>
                </div>
              </el-form>
            </div>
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
import { ElMessage } from "element-plus";
import {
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
  hideSessionList: { type: Boolean, default: false },
  resolvePayload: { type: Object, default: null },
  contextForm: { type: Object, default: null },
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
const messageBoxRef = ref(null);
const launchFormOpen = ref(false);
const launchSubmitting = ref(false);
const launchForm = ref(createEmptyLaunchForm());
const supplierQuoteOpen = ref(false);
const supplierQuoteSubmitting = ref(false);
const supplierQuoteForm = ref(createEmptySupplierQuoteForm());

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
const canSubmitSupplierQuote = computed(() => {
  if (props.mode !== "supplier" || !currentSession.value?.id) return false;
  return !["awarded", "order_accepted", "order_rejected", "not_awarded"].includes(String(currentSession.value.status || ""));
});

watch(
  () => props.modelValue,
  (value) => {
    if (!value) {
      inputText.value = "";
      launchFormOpen.value = false;
      supplierQuoteOpen.value = false;
    }
  },
);

async function handleOpened() {
  if (shouldOpenLaunchForm()) {
    launchForm.value = createLaunchFormFromContext(props.contextForm);
    const reuseExistingConversation = shouldReuseExistingLaunchConversation();
    if (reuseExistingConversation) {
      launchFormOpen.value = false;
      const existingSession = await loadSessions();
      if (existingSession) {
        return;
      }
    }
    launchFormOpen.value = true;
    if (!reuseExistingConversation) {
      await loadSessions();
    }
  } else if (props.resolvePayload && currentApi.value.resolve) {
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

async function submitLaunchForm() {
  if (!props.resolvePayload || !currentApi.value.resolve) return;
  if (!launchForm.value.items.length) {
    ElMessage.warning("请先确认询价明细");
    return;
  }
  launchSubmitting.value = true;
  try {
    const response = await currentApi.value.resolve(props.resolvePayload);
    const resolved = response.data || response;
    emit("resolved", resolved);
    if (resolved?.id) {
      await currentApi.value.send(resolved.id, {
        content: buildLaunchMessage(launchForm.value),
        attachments: [],
      });
    }
    launchFormOpen.value = false;
    await loadSessions(resolved?.id);
    ElMessage.success(launchForm.value.type === "direct_order" ? "接单确认通知已发送" : "询价表单已发送");
  } catch (error) {
    ElMessage.error(error?.message || "发送采购会话表单失败");
  } finally {
    launchSubmitting.value = false;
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
    return target;
  } catch (error) {
    ElMessage.error(error?.message || "加载采购会话失败");
    return null;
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

function openSupplierQuoteForm() {
  supplierQuoteForm.value = createEmptySupplierQuoteForm();
  supplierQuoteOpen.value = true;
}

function addSupplierQuoteItem() {
  supplierQuoteForm.value.items.push(createEmptySupplierQuoteItem());
}

function removeSupplierQuoteItem(index) {
  if (supplierQuoteForm.value.items.length <= 1) {
    supplierQuoteForm.value.items = [createEmptySupplierQuoteItem()];
    return;
  }
  supplierQuoteForm.value.items.splice(index, 1);
}

async function submitSupplierQuoteForm() {
  if (!currentSession.value?.id) return;
  const validItems = supplierQuoteForm.value.items.filter((item) => item.partName || item.spec || Number(item.unitPrice) > 0);
  if (!validItems.length) {
    ElMessage.warning("请至少填写一条报价明细");
    return;
  }
  supplierQuoteSubmitting.value = true;
  try {
    const content = buildSupplierQuoteMessage({ ...supplierQuoteForm.value, items: validItems });
    const response = await currentApi.value.send(currentSession.value.id, { content, attachments: [] });
    const sent = response.data || response;
    messages.value.push(sent);
    supplierQuoteOpen.value = false;
    await scrollToBottom();
    await loadSessions(currentSession.value.id);
    ElMessage.success("报价已发送");
  } catch (error) {
    ElMessage.error(error?.message || "提交报价失败");
  } finally {
    supplierQuoteSubmitting.value = false;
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
  const role = String(message.role || "").toLowerCase();
  if (role === "assistant" || role === "ai" || role === "system") return "is-left";
  return "is-right";
}

function avatarText(message) {
  const name = message.senderName || roleLabel(message.role);
  return String(name || "?").slice(0, 1);
}

function roleLabel(role) {
  return { buyer: "采购", supplier: "供应商", ai_admin: "AI管理", user: "用户", assistant: "AI", system: "系统" }[role] || "用户";
}

function shouldOpenLaunchForm() {
  if (props.mode !== "purchase" || !props.resolvePayload || !currentApi.value.resolve) return false;
  return ["decision", "direct_order"].includes(String(props.resolvePayload.bizStage || ""));
}

function shouldReuseExistingLaunchConversation() {
  return String(props.resolvePayload?.bizStage || "") === "decision";
}

function createEmptyLaunchForm() {
  return {
    type: "inquiry",
    title: "采购询价信息",
    groupNo: "",
    orderNo: "",
    requestNo: "",
    bizType: "",
    moldNo: "",
    supplierName: "",
    deliveryDueAt: "",
    remark: "",
    items: [],
  };
}

function createLaunchFormFromContext(context = {}) {
  const form = { ...createEmptyLaunchForm(), ...(context || {}) };
  form.type = form.type || "inquiry";
  form.title = form.title || (form.type === "direct_order" ? "供应商接单确认通知" : "采购询价信息");
  form.items = Array.isArray(form.items) ? form.items.map((item, index) => ({
    lineNo: item.lineNo || String(index + 1),
    materialNo: item.materialNo || "",
    partName: item.partName || item.materialName || item.materialNo || `物料${index + 1}`,
    spec: item.spec || item.specification || "",
    quantity: item.quantity || 1,
    unit: item.unit || "件",
    unitPrice: item.unitPrice,
    totalPrice: item.totalPrice,
  })) : [];
  return form;
}

function buildLaunchMessage(form) {
  const title = form.type === "direct_order" ? "【请供应商确认接单】" : "【采购询价表单】";
  const lines = [
    title,
    `分组号：${form.groupNo || "-"}`,
    `订单号：${form.orderNo || "暂未生成"}`,
    `供应商：${form.supplierName || "-"}`,
    `期望交期：${form.deliveryDueAt || "-"}`,
    `备注：${form.remark || "-"}`,
    "",
    "明细：",
    ...form.items.map((item, index) => {
      const base = `${index + 1}. ${item.partName || "-"} | 规格：${item.spec || "-"} | 数量：${item.quantity || 0}${item.unit || ""}`;
      if (form.type !== "direct_order") return base;
      return `${base} | 单价：${formatMoney(item.unitPrice)} | 金额：${formatMoney(item.totalPrice)}`;
    }),
  ];
  return lines.join("\n");
}

function createEmptySupplierQuoteForm() {
  return {
    contactName: "",
    contactPhone: "",
    deliveryDate: "",
    validUntil: "",
    remark: "",
    items: [createEmptySupplierQuoteItem()],
  };
}

function createEmptySupplierQuoteItem() {
  return {
    partName: "",
    spec: "",
    quantity: 1,
    unitPrice: undefined,
  };
}

function buildSupplierQuoteMessage(form) {
  const lines = [
    "【供应商报价回复】",
    `联系人：${form.contactName || "-"}`,
    `联系电话：${form.contactPhone || "-"}`,
    `承诺交期：${form.deliveryDate || "-"}`,
    `报价有效期：${form.validUntil || "-"}`,
    `备注：${form.remark || "-"}`,
    "",
    "报价明细：",
    ...form.items.map((item, index) => {
      const amount = Number(item.quantity || 0) * Number(item.unitPrice || 0);
      return `${index + 1}. ${item.partName || "-"} | 规格：${item.spec || "-"} | 数量：${item.quantity || 0} | 单价：${formatMoney(item.unitPrice)} | 金额：${formatMoney(amount)}`;
    }),
  ];
  return lines.join("\n");
}

function formatMoney(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "-";
  return number.toFixed(2);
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

.proc-chat-shell.is-single-session {
  grid-template-columns: minmax(0, 1fr);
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

.proc-chat-main__tools {
  display: flex;
  align-items: center;
  gap: 10px;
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

.proc-chat-form-panel {
  flex: 1;
  min-height: 0;
  padding: 20px 24px;
  overflow: auto;
  background: #fff;
}

.proc-chat-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 18px;
}

.proc-chat-form-table {
  width: 100%;
}

.proc-chat-form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.proc-chat-quote-panel {
  padding: 14px;
  margin-bottom: 12px;
  background: #fff;
  border: 1px solid #d9dde5;
  border-radius: 8px;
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

  .proc-chat-form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
