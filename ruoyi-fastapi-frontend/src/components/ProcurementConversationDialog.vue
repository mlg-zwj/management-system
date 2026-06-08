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
          <el-button :icon="Refresh" circle @click="loadSessions()" />
        </div>
        <el-input
          v-model="query.keyword"
          clearable
          :prefix-icon="Search"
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
              <span class="proc-chat-session__order">{{ sessionDisplayNo(session) }}</span>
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
              <div v-if="launchForm.type === 'direct_order'" class="proc-chat-order-total">
                <span>总订单价格</span>
                <strong>{{ formatMoney(launchForm.totalAmount) }}</strong>
              </div>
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
                  <el-table-column v-if="isLaunchSteelOrder" prop="weight" label="重量" width="110" align="right">
                    <template #default="{ row }">{{ formatNumber(row.weight) }}</template>
                  </el-table-column>
                  <el-table-column v-if="isLaunchSteelOrder" prop="steelBaseAmount" label="基础价" width="120" align="right">
                    <template #default="{ row }">{{ formatMoney(row.steelBaseAmount) }}</template>
                  </el-table-column>
                  <el-table-column v-if="isLaunchSteelOrder" prop="steelLongFeeAmount" label="长条费" width="120" align="right">
                    <template #default="{ row }">{{ formatMoney(row.steelLongFeeAmount) }}</template>
                  </el-table-column>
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
              <div class="proc-chat-main__title">{{ sessionDisplayNo(currentSession) || "采购会话" }}</div>
              <div class="proc-chat-main__subtitle">{{ currentSession.supplierName || currentSession.supplierCode || "-" }}</div>
            </div>
            <div class="proc-chat-main__tools">
              <input ref="fileInputRef" class="proc-hidden-input" type="file" accept=".xlsx,.xls" @change="handleFileChange" />
              <el-button
                v-if="canUploadQuote"
                :icon="Upload"
                size="small"
                :loading="uploading"
                :disabled="isConversationClosed"
                @click="fileInputRef?.click()"
              >
                上传报价表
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
                  <div v-if="message.content" class="proc-chat-bubble__content">{{ localizedMessageContent(message) }}</div>
                  <div v-if="message.uiArtifact" class="proc-artifact">
                    <div class="proc-artifact__header">
                      <strong>{{ artifactTitle(message.uiArtifact) }}</strong>
                      <span v-if="artifactTotal(message.uiArtifact)">总价 {{ artifactTotal(message.uiArtifact) }}</span>
                    </div>

                    <div v-if="isTableArtifact(message.uiArtifact)" class="proc-table-wrap">
                      <table class="proc-table">
                        <thead>
                          <tr>
                            <th>行号</th>
                            <th>名称</th>
                            <th>规格</th>
                            <th>数量</th>
                            <th v-if="hasArtifactPriceColumns(message.uiArtifact)">单价</th>
                            <th v-if="isSteelArtifact(message.uiArtifact)">重量</th>
                            <th v-if="isSteelArtifact(message.uiArtifact)">基础价</th>
                            <th v-if="isSteelArtifact(message.uiArtifact)">长条费</th>
                            <th v-if="hasArtifactPriceColumns(message.uiArtifact)">金额</th>
                            <th>备注</th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr v-for="item in artifactItems(message.uiArtifact)" :key="`${item.lineNo}-${item.partName}`">
                            <td>{{ item.lineNo || "-" }}</td>
                            <td>{{ item.partName || "-" }}</td>
                            <td>{{ item.spec || "-" }}</td>
                            <td>{{ formatNumber(item.quantity) }} {{ item.unit || "" }}</td>
                            <td v-if="hasArtifactPriceColumns(message.uiArtifact)">{{ formatMoney(item.unitPrice) }}</td>
                            <td v-if="isSteelArtifact(message.uiArtifact)">{{ formatNumber(item.weight) }}</td>
                            <td v-if="isSteelArtifact(message.uiArtifact)">{{ formatMoney(item.steelBaseAmount) }}</td>
                            <td v-if="isSteelArtifact(message.uiArtifact)">{{ formatMoney(item.steelLongFeeAmount) }}</td>
                            <td v-if="hasArtifactPriceColumns(message.uiArtifact)">{{ formatMoney(artifactItemAmount(item)) }}</td>
                            <td>{{ localizeProcurementText(item.remark || item.riskFlag || "-") }}</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>

                    <p v-if="artifactMessage(message.uiArtifact)" class="proc-artifact__message">
                      {{ artifactMessage(message.uiArtifact) }}
                    </p>

                    <div class="proc-artifact__actions">
                      <el-button
                        v-if="artifactDocumentId(message.uiArtifact)"
                        :icon="Download"
                        size="small"
                        @click="downloadDocument(message.uiArtifact)"
                      >
                        下载{{ artifactFilename(message.uiArtifact) }}
                      </el-button>
                      <template v-if="canConfirmQuoteDraft(message.uiArtifact)">
                        <el-button type="primary" size="small" :loading="artifactBusy" @click="confirmQuoteDraft(message.uiArtifact, true)">
                          确认提交报价
                        </el-button>
                        <el-button size="small" :loading="artifactBusy" @click="confirmQuoteDraft(message.uiArtifact, false)">
                          取消
                        </el-button>
                      </template>
                      <template v-if="canConfirmSupplierOrder(message.uiArtifact)">
                        <el-button type="primary" size="small" :loading="supplierOrderBusy" @click="confirmSupplierOrder(true)">
                          确认接单
                        </el-button>
                        <el-button size="small" :loading="supplierOrderBusy" @click="confirmSupplierOrder(false)">
                          拒绝接单
                        </el-button>
                      </template>
                      <template v-if="canBuyerActOnQuote(message.uiArtifact)">
                        <el-button type="primary" size="small" :loading="confirmingOrder" @click="confirmBuyerOrder">
                          确认下单
                        </el-button>
                        <el-button size="small" :loading="rejectingOrder" @click="rejectBuyerOrder">
                          拒绝下单
                        </el-button>
                      </template>
                    </div>
                  </div>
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
              :disabled="isConversationClosed"
              placeholder="输入聊天消息"
              @keydown="handleKeydown"
            />
            <div class="proc-chat-input__actions">
              <span v-if="isConversationClosed" class="proc-chat-input__hint">当前会话已结束</span>
              <el-button type="primary" :loading="sending" :disabled="isConversationClosed || !inputText.trim()" @click="sendMessage">
                发送
              </el-button>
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
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from "vue";
import { ChatDotRound, Download, Refresh, Search, Upload } from "@element-plus/icons-vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  confirmPurchaseAiConversationOrder,
  listPurchaseAiConversation,
  listPurchaseAiConversationMessages,
  purchaseAiConversationDocumentUrl,
  rejectPurchaseAiConversationOrder,
  resolvePurchaseAiConversation,
  sendPurchaseAiConversationMessage,
} from "@/api/purchase/aiConversation";
import {
  confirmSupplierAiConversationOrder,
  confirmSupplierAiConversationQuoteDraft,
  listSupplierAiConversation,
  listSupplierAiConversationMessages,
  resolveSupplierAiConversation,
  sendSupplierAiConversationMessage,
  supplierAiConversationDocumentUrl,
  uploadSupplierAiConversationFile,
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
  preferredSessionId: { type: [String, Number], default: null },
});

const emit = defineEmits(["update:modelValue", "resolved", "supplier-order-confirmed"]);

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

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

const terminalStatuses = new Set([
  "buyer_rejected",
  "not_awarded",
  "order_rejected",
  "order_finished",
  "order_cancelled",
]);
const query = reactive({ keyword: "", status: "" });
const sessions = ref([]);
const currentSession = ref(null);
const messages = ref([]);
const inputText = ref("");
const sessionLoading = ref(false);
const messageLoading = ref(false);
const sending = ref(false);
const uploading = ref(false);
const artifactBusy = ref(false);
const supplierOrderBusy = ref(false);
const confirmingOrder = ref(false);
const rejectingOrder = ref(false);
const messageBoxRef = ref(null);
const fileInputRef = ref(null);
const POLL_INTERVAL = 15000;
const localErrorConfig = { showError: false };
let pollTimer = null;
const launchFormOpen = ref(false);
const launchSubmitting = ref(false);
const launchForm = ref(createEmptyLaunchForm());
const supplierQuoteOpen = ref(false);
const supplierQuoteSubmitting = ref(false);
const supplierQuoteForm = ref(createEmptySupplierQuoteForm());

function sessionDisplayNo(session = {}) {
  return session?.groupNo || session?.orderNo || "-";
}

const procurementTextMap = {
  "Buyer provided prices. Please confirm delivery date and accept or reject the order.": "采购方已给定价格，请确认交期并选择接单或拒单。",
  "Buyer awarded your quote. Please confirm whether to accept the order.": "采购方已选中你的报价，请确认是否接单。",
  "Buyer selected your quote. Please confirm whether to accept the order.": "采购方已选中你的报价，请确认是否接单。",
  "Order confirmation": "接单确认",
  "Order accepted.": "已确认接单。",
  "Order rejected.": "已拒绝接单。",
  "Order accepted. Order detail file generated; follow-up reminders will use the delivery date.": "已确认接单。订单详情文件已生成，后续会根据交期提醒进度。",
  "Rejection reason recorded and synced to buyer.": "拒单原因已记录并同步给采购方。",
  "Order detail file": "订单详情文件",
  "Order progress reminder": "订单进度提醒",
  "Delivery date approaching": "交期临近",
  "Quote confirmed and submitted to buyer.": "报价已确认并提交给采购方。",
  "Uploaded quote parsing result confirmed.": "已确认上传报价解析结果。",
  "Quote draft parsing result cancelled.": "报价草稿解析结果已取消。",
  "Procurement inquiry received. Please review details and submit a quote.": "已收到采购询价，请查看明细并提交报价。",
  "Received buyer inquiry. Please review details and submit your quote.": "已收到采购询价，请查看明细并提交报价。",
  "External procurement inquiry received. Please review details and submit a quote.": "已收到采购询价，请查看明细并提交报价。",
};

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
const isConversationClosed = computed(() => terminalStatuses.has(currentSession.value?.status));
const canUploadQuote = computed(() => props.mode === "supplier" && currentSession.value?.id);
const isLaunchSteelOrder = computed(() => launchForm.value.type === "direct_order" && isSteelBizType(launchForm.value.bizType));
const canSubmitSupplierQuote = computed(() => {
  if (props.mode !== "supplier" || !currentSession.value?.id) return false;
  return !["awarded", "order_accepted", "order_rejected", "not_awarded"].includes(String(currentSession.value.status || ""));
});

watch(
  () => props.modelValue,
  (value) => {
    if (!value) {
      inputText.value = "";
      stopPolling();
    } else {
      startPolling();
      launchFormOpen.value = false;
      supplierQuoteOpen.value = false;
    }
  },
);

if (typeof document !== "undefined") {
  document.addEventListener("visibilitychange", handleVisibilityChange);
}

onBeforeUnmount(() => {
  stopPolling();
  if (typeof document !== "undefined") {
    document.removeEventListener("visibilitychange", handleVisibilityChange);
  }
});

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
    await loadSessions(props.preferredSessionId);
  }
  startPolling();
}

async function resolveCurrentConversation() {
  sessionLoading.value = true;
  try {
    const response = await currentApi.value.resolve(props.resolvePayload, localErrorConfig);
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

async function loadSessions(preferredId, options = {}) {
  sessionLoading.value = true;
  try {
    const baseParams = props.listParams || {};
    const params = {
      pageNum: 1,
      pageSize: 50,
      ...baseParams,
      keyword: query.keyword || baseParams.keyword || undefined,
      status: query.status || baseParams.status || undefined,
    };
    const response = await currentApi.value.list(params, localErrorConfig);
    sessions.value = response.rows || response.data || [];
    const target =
      sessions.value.find((item) => String(item.id) === String(preferredId)) ||
      sessions.value.find((item) => String(item.id) === String(currentSession.value?.id)) ||
      sessions.value[0];
    if (target) {
      await selectSession(target, options);
    } else {
      currentSession.value = null;
      messages.value = [];
    }
    return target;
  } catch (error) {
    if (!options.silent) {
      ElMessage.error(error?.message || "加载采购会话失败");
    }
  } finally {
    if (!options.silent) {
      sessionLoading.value = false;
    }
  }
}

async function selectSession(session, options = {}) {
  currentSession.value = session;
  await loadMessages(options);
  if (options.silent) {
    if (isConversationClosed.value) {
      stopPolling();
    }
    return;
  }
  startPolling();
}

async function loadMessages(options = {}) {
  if (!currentSession.value?.id) {
    return;
  }
  if (!options.silent) {
    messageLoading.value = true;
  }
  try {
    const response = await currentApi.value.messages(currentSession.value.id, localErrorConfig);
    messages.value = response.data || response || [];
    await nextTick();
    scrollMessagesToBottom();
  } catch (error) {
    if (!options.silent) {
      ElMessage.error(error?.message || "加载会话消息失败");
    }
  } finally {
    if (!options.silent) {
      messageLoading.value = false;
    }
  }
}

function scrollMessagesToBottom() {
  const el = messageBoxRef.value;
  if (el) {
    el.scrollTop = el.scrollHeight;
  }
}

function isDocumentHidden() {
  return typeof document !== "undefined" && document.hidden;
}

function shouldPollConversation() {
  return (
    props.mode === "supplier" &&
    visible.value &&
    Boolean(currentSession.value?.id) &&
    !isConversationClosed.value &&
    !isDocumentHidden()
  );
}

async function pollConversation() {
  if (!shouldPollConversation()) {
    stopPolling();
    return;
  }
  await loadSessions(currentSession.value.id, { silent: true });
  if (!shouldPollConversation()) {
    stopPolling();
  }
}

function startPolling() {
  stopPolling();
  if (!shouldPollConversation()) {
    return;
  }
  pollTimer = window.setInterval(() => {
    pollConversation();
  }, POLL_INTERVAL);
}

function stopPolling() {
  if (pollTimer) {
    window.clearInterval(pollTimer);
    pollTimer = null;
  }
}

function handleVisibilityChange() {
  if (isDocumentHidden()) {
    stopPolling();
    return;
  }
  startPolling();
  pollConversation();
}

async function sendMessage() {
  if (!currentSession.value?.id || !inputText.value.trim()) {
    return;
  }
  sending.value = true;
  try {
    await currentApi.value.send(currentSession.value.id, { content: inputText.value.trim(), attachments: [] }, localErrorConfig);
    inputText.value = "";
    await loadMessages();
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
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    sendMessage();
  }
}

async function handleFileChange(event) {
  const file = event.target.files?.[0];
  if (!file || !currentSession.value?.id) {
    return;
  }
  uploading.value = true;
  try {
    await uploadSupplierAiConversationFile(currentSession.value.id, file, localErrorConfig);
    ElMessage.success("报价表已上传，系统将解析报价");
    await loadMessages();
    await loadSessions(currentSession.value.id);
  } catch (error) {
    ElMessage.error(error?.message || "上传报价表失败");
  } finally {
    uploading.value = false;
    event.target.value = "";
  }
}

async function confirmQuoteDraft(artifact, confirmed) {
  if (!currentSession.value?.id) {
    return;
  }
  artifactBusy.value = true;
  try {
    await confirmSupplierAiConversationQuoteDraft(currentSession.value.id, {
      orderId: artifact.orderId,
      confirmed,
    }, localErrorConfig);
    ElMessage.success(confirmed ? "报价已提交给采购方" : "已取消本次报价草稿");
    await loadMessages();
    await loadSessions(currentSession.value.id);
  } catch (error) {
    ElMessage.error(error?.message || "确认报价草稿失败");
  } finally {
    artifactBusy.value = false;
  }
}

async function confirmSupplierOrder(accepted) {
  if (!currentSession.value?.id) {
    return;
  }
  let reason = "";
  if (!accepted) {
    try {
      const result = await ElMessageBox.prompt("请输入拒绝接单原因", "拒绝接单", {
        confirmButtonText: "确认拒绝",
        cancelButtonText: "取消",
        inputPlaceholder: "拒绝原因",
        inputType: "textarea",
        inputValidator: (text) => Boolean(String(text || "").trim()) || "请填写拒绝原因",
      });
      reason = result.value || "";
    } catch (error) {
      return;
    }
  }
  supplierOrderBusy.value = true;
  try {
    await confirmSupplierAiConversationOrder(currentSession.value.id, { accepted, reason }, localErrorConfig);
    ElMessage.success(accepted ? "接单成功" : "已拒绝接单");
    await loadMessages();
    await loadSessions(currentSession.value.id);
    emit("supplier-order-confirmed");
  } catch (error) {
    ElMessage.error(error?.message || "确认接单失败");
  } finally {
    supplierOrderBusy.value = false;
  }
}

async function confirmBuyerOrder() {
  if (!currentSession.value?.id) {
    return;
  }
  confirmingOrder.value = true;
  try {
    const response = await confirmPurchaseAiConversationOrder(currentSession.value.id, localErrorConfig);
    const orderNo = response?.data?.orderNo || response?.data?.order_no || "";
    ElMessage.success(orderNo ? `采购订单 ${orderNo} 已生成` : "采购订单已生成");
    await loadMessages();
    await loadSessions(currentSession.value.id);
  } catch (error) {
    ElMessage.error(error?.message || "确认下单失败");
  } finally {
    confirmingOrder.value = false;
  }
}

async function rejectBuyerOrder() {
  if (!currentSession.value?.id) {
    return;
  }
  try {
    const result = await ElMessageBox.prompt("可填写拒绝原因，也可以直接确认。", "拒绝下单", {
      confirmButtonText: "确认拒绝",
      cancelButtonText: "取消",
      inputPlaceholder: "拒绝原因",
      inputType: "textarea",
    });
    rejectingOrder.value = true;
    await rejectPurchaseAiConversationOrder(currentSession.value.id, { reason: result.value || "" }, localErrorConfig);
    ElMessage.success("已通知供应商并结束当前会话");
    await loadMessages();
    await loadSessions(currentSession.value.id);
  } catch (error) {
    if (error !== "cancel" && error !== "close") {
      ElMessage.error(error?.message || "拒绝下单失败");
    }
  } finally {
    rejectingOrder.value = false;
  }
}

function downloadDocument(artifact) {
  const documentId = artifactDocumentId(artifact);
  if (!documentId) {
    return;
  }
  window.open(documentUrl(documentId), "_blank", "noopener");
}

function documentUrl(documentId) {
  if (props.mode === "supplier") {
    return supplierAiConversationDocumentUrl(documentId);
  }
  return purchaseAiConversationDocumentUrl(documentId);
}

function artifactType(artifact = {}) {
  return String(artifact.type || "");
}

function localizeProcurementText(value) {
  if (value === undefined || value === null) {
    return value;
  }
  const text = String(value);
  return procurementTextMap[text] || text;
}

function localizedMessageContent(message = {}) {
  return localizeProcurementText(message.content);
}

function artifactTitle(artifact = {}) {
  const type = artifactType(artifact);
  if (artifact.title) {
    return localizeProcurementText(artifact.title);
  }
  if (type === "inquiry_table") {
    return "询价单";
  }
  if (type === "quote_draft_table") {
    return "待确认报价单";
  }
  if (type === "quote_table") {
    return "报价单";
  }
  if (type === "confirmation_card") {
    return "接单确认";
  }
  if (type === "download_file") {
    return "文件下载";
  }
  return "采购信息";
}

function artifactItems(artifact = {}) {
  return Array.isArray(artifact.items) ? artifact.items : [];
}

function artifactItemAmount(item = {}) {
  return item.totalAmount ?? item.totalPrice ?? item.amount;
}

function artifactTotal(artifact = {}) {
  if (artifact.totalAmount === undefined || artifact.totalAmount === null || artifact.totalAmount === "") {
    return "";
  }
  return formatMoney(artifact.totalAmount);
}

function artifactMessage(artifact = {}) {
  return localizeProcurementText(artifact.message || "");
}

function artifactFile(artifact = {}) {
  if (artifact.downloadFile && typeof artifact.downloadFile === "object") {
    return artifact.downloadFile;
  }
  if (artifact.file && typeof artifact.file === "object") {
    return artifact.file;
  }
  return artifact;
}

function artifactDocumentId(artifact = {}) {
  return artifactFile(artifact).documentId || "";
}

function artifactFilename(artifact = {}) {
  return localizeProcurementText(artifactFile(artifact).filename || "文件");
}

function isTableArtifact(artifact = {}) {
  return ["inquiry_table", "quote_table", "quote_draft_table", "risk_parts_table"].includes(artifactType(artifact));
}

function isQuoteArtifact(artifact = {}) {
  return ["quote_table", "quote_draft_table"].includes(artifactType(artifact));
}

function isSteelBizType(value) {
  return ["steel", "steel_plate"].includes(String(value || "").trim());
}

function isSteelArtifact(artifact = {}) {
  if (isSteelBizType(artifact.bizType || artifact.biz_type || artifact.category)) {
    return true;
  }
  return artifactItems(artifact).some(item => (
    item.weight !== undefined ||
    item.steelBaseAmount !== undefined ||
    item.steelLongFeeAmount !== undefined
  ));
}

function hasArtifactPriceColumns(artifact = {}) {
  return isQuoteArtifact(artifact) || artifactType(artifact) === "inquiry_table" && artifactItems(artifact).some(item => (
    item.unitPrice !== undefined ||
    item.totalAmount !== undefined ||
    item.totalPrice !== undefined
  ));
}

function canConfirmQuoteDraft(artifact = {}) {
  return props.mode === "supplier" && artifactType(artifact) === "quote_draft_table" && !isConversationClosed.value;
}

function canConfirmSupplierOrder(artifact = {}) {
  return (
    props.mode === "supplier" &&
    artifactType(artifact) === "confirmation_card" &&
    ["awarded", "order_created"].includes(currentSession.value?.status) &&
    !isConversationClosed.value
  );
}

function canBuyerActOnQuote(artifact = {}) {
  return (
    props.mode === "purchase" &&
    artifactType(artifact) === "quote_table" &&
    currentSession.value?.status === "quote_submitted" &&
    !isConversationClosed.value
  );
}

function messageClass(message) {
  const role = String(message.role || "").toLowerCase();
  if (role.includes("buyer") || role.includes("purchase")) {
    return "is-buyer";
  }
  if (role.includes("supplier") || role.includes("vendor")) {
    return "is-supplier";
  }
  return "is-system";
}

function avatarText(message) {
  const role = String(message.role || "").toLowerCase();
  if (role.includes("buyer") || role.includes("purchase")) {
    return "采";
  }
  if (role.includes("supplier") || role.includes("vendor")) {
    return "供";
  }
  return "AI";
}

function roleLabel(role) {
  const value = String(role || "").toLowerCase();
  if (value.includes("buyer") || value.includes("purchase")) {
    return "采购方";
  }
  if (value.includes("supplier") || value.includes("vendor")) {
    return "供应商";
  }
  if (value.includes("assistant")) {
    return "采购助手";
  }
  return "系统";
}

function statusLabel(status) {
  const statusMap = {
    order_finished: "订单已结单",
    order_cancelled: "订单已取消",
  };
  if (statusMap[status]) {
    return statusMap[status];
  }
  const option = statusOptions.find((item) => item.value === status);
  return option?.label || status || "未知";
}

function statusTagType(status) {
  if (["quote_submitted", "order_created", "order_accepted", "order_finished"].includes(status)) {
    return "success";
  }
  if (["buyer_rejected", "order_rejected", "not_awarded", "order_cancelled"].includes(status)) {
    return "danger";
  }
  if (status === "quote_draft_from_file") {
    return "warning";
  }
  return "info";
}

function unreadCount(session) {
  return props.mode === "supplier" ? Number(session.unreadCountSupplier || 0) : Number(session.unreadCountBuyer || 0);
}

function formatTime(value) {
  if (!value) {
    return "-";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function pad(value) {
  return String(value).padStart(2, "0");
}

function formatMoney(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(2) : String(value);
}

function formatNumber(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return String(value);
  }
  return Number.isInteger(number) ? String(number) : number.toFixed(3).replace(/\.?0+$/, "");
}

function shouldOpenLaunchForm() {
  if (props.mode !== "purchase" || !props.resolvePayload || !currentApi.value.resolve) return false;
  const stage = props.resolvePayload?.bizStage;
  return stage === "decision" || stage === "direct_order";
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
    totalAmount: undefined,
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
    weight: item.weight ?? item.splitWeight ?? item.split_weight,
    steelBaseAmount: item.steelBaseAmount ?? item.steel_base_amount,
    steelLongFeeAmount: item.steelLongFeeAmount ?? item.steel_long_fee_amount,
    totalPrice: item.totalPrice ?? item.totalAmount ?? computeLineAmount(item.quantity || 1, item.unitPrice),
  })) : [];
  form.totalAmount = form.totalAmount ?? computeOrderAmount(form.items);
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
    ...(form.type === "direct_order" ? [`总订单价格：${formatMoney(form.totalAmount)}`] : []),
    `备注：${form.remark || "-"}`,
    "",
    "明细：",
    ...form.items.map((item, index) => {
      const base = `${index + 1}. ${item.partName || "-"} | 规格：${item.spec || "-"} | 数量：${item.quantity || 0}${item.unit || ""}`;
      if (form.type !== "direct_order") return base;
      const amount = item.totalPrice ?? item.totalAmount ?? computeLineAmount(item.quantity || 0, item.unitPrice);
      const steelParts = isSteelBizType(form.bizType)
        ? ` | 重量：${formatNumber(item.weight)} | 基础价：${formatMoney(item.steelBaseAmount)} | 长条费：${formatMoney(item.steelLongFeeAmount)}`
        : "";
      return `${base} | 单价：${formatMoney(item.unitPrice)}${steelParts} | 金额：${formatMoney(amount)}`;
    }),
  ];
  return lines.join("\n");
}

function computeLineAmount(quantity, unitPrice) {
  const qty = Number(quantity || 0);
  const price = Number(unitPrice || 0);
  if (!Number.isFinite(qty) || !Number.isFinite(price) || qty <= 0 || price <= 0) return undefined;
  return qty * price;
}

function computeOrderAmount(items = []) {
  const total = items.reduce((sum, item) => {
    const value = Number(item.totalPrice ?? item.totalAmount ?? computeLineAmount(item.quantity || 0, item.unitPrice) ?? 0);
    return Number.isFinite(value) ? sum + value : sum;
  }, 0);
  return total > 0 ? total : undefined;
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

</script>

<style scoped>
:deep(.procurement-conversation-dialog.el-dialog) {
  display: flex;
  max-height: calc(100vh - 48px);
  flex-direction: column;
  overflow: hidden;
}

:deep(.procurement-conversation-dialog .el-dialog__body) {
  min-height: 0;
  flex: 1;
  overflow: hidden;
  padding: 0;
}

.proc-chat-shell {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  height: min(820px, calc(100vh - 120px));
  max-height: calc(100vh - 120px);
  min-height: 0;
  overflow: hidden;
  border: 1px solid #e5e7eb;
  background: #ffffff;
}

.proc-chat-shell.is-single-session {
  grid-template-columns: minmax(0, 1fr);
}

.proc-chat-sidebar {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  gap: 12px;
  padding: 14px;
  overflow: hidden;
  border-right: 1px solid #e5e7eb;
  background: #f8fafc;
}

.proc-chat-sidebar__header,
.proc-chat-main__header,
.proc-chat-input__actions,
.proc-artifact__header,
.proc-artifact__actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.proc-chat-sidebar__title,
.proc-chat-main__title {
  font-weight: 700;
  color: #111827;
}

.proc-chat-filter {
  width: 100%;
}

.proc-chat-session-list {
  min-height: 0;
  flex: 1;
  overflow: auto;
}

.proc-chat-session {
  width: 100%;
  margin-bottom: 10px;
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #ffffff;
  text-align: left;
  cursor: pointer;
}

.proc-chat-session.is-active {
  border-color: #409eff;
  box-shadow: 0 0 0 1px rgba(64, 158, 255, 0.16);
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
  color: #111827;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.proc-chat-session__meta,
.proc-chat-session__footer {
  margin-top: 8px;
  color: #6b7280;
  font-size: 12px;
}

.proc-chat-session__badge {
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 999px;
  background: #f56c6c;
  color: #ffffff;
  text-align: center;
  line-height: 20px;
}

.proc-chat-main {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  overflow: hidden;
  background: #ffffff;
}

.proc-chat-main__header {
  padding: 14px 18px;
  border-bottom: 1px solid #e5e7eb;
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
  color: #6b7280;
  font-size: 13px;
}

.proc-chat-main__tools {
  display: flex;
  align-items: center;
  gap: 10px;
}

.proc-hidden-input {
  display: none;
}

.proc-chat-messages {
  min-height: 0;
  flex: 1;
  overflow: auto;
  padding: 18px;
  background: #f9fafb;
}

.proc-chat-message {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
}

.proc-chat-message.is-buyer {
  flex-direction: row-reverse;
}

.proc-chat-avatar {
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  border-radius: 50%;
  background: #334155;
  color: #ffffff;
  font-size: 13px;
  font-weight: 700;
  line-height: 34px;
  text-align: center;
}

.proc-chat-message.is-buyer .proc-chat-avatar {
  background: #2563eb;
}

.proc-chat-message.is-supplier .proc-chat-avatar {
  background: #059669;
}

.proc-chat-bubble {
  min-width: 0;
  max-width: min(760px, calc(100% - 52px));
  padding: 12px 14px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #ffffff;
}

.proc-chat-bubble__sender {
  display: flex;
  gap: 12px;
  margin-bottom: 8px;
  color: #374151;
  font-size: 13px;
  font-weight: 700;
}

.proc-chat-bubble__sender span {
  color: #9ca3af;
  font-weight: 400;
}

.proc-chat-bubble__content {
  white-space: pre-wrap;
  line-height: 1.7;
  color: #111827;
}

.proc-artifact {
  max-width: 100%;
  min-width: 0;
  margin-top: 10px;
  padding: 12px;
  border: 1px solid #dbe3ef;
  border-radius: 8px;
  background: #fbfdff;
}

.proc-artifact__header {
  margin-bottom: 10px;
  color: #111827;
}

.proc-artifact__header span,
.proc-artifact__message {
  color: #4b5563;
}

.proc-table-wrap {
  max-width: 100%;
  overflow: auto;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #ffffff;
}

.proc-table {
  width: 100%;
  min-width: 620px;
  border-collapse: collapse;
  font-size: 13px;
}

.proc-table th,
.proc-table td {
  padding: 8px 10px;
  border-bottom: 1px solid #edf2f7;
  text-align: left;
  white-space: nowrap;
}

.proc-table th {
  background: #f3f4f6;
  color: #374151;
  font-weight: 700;
}

.proc-artifact__actions {
  justify-content: flex-start;
  flex-wrap: wrap;
  margin-top: 12px;
}

.proc-chat-input {
  padding: 14px 18px;
  border-top: 1px solid #e5e7eb;
  background: #ffffff;
}

.proc-chat-form-panel {
  flex: 1;
  min-height: 0;
  padding: 20px 24px;
  overflow: auto;
  background: #fff;
}

.proc-chat-order-total {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px solid #dbe3ef;
  border-radius: 6px;
  background: #f8fafc;
}

.proc-chat-order-total span {
  color: #4b5563;
  font-size: 13px;
}

.proc-chat-order-total strong {
  color: #111827;
  font-size: 18px;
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
  justify-content: flex-end;
  margin-top: 10px;
}

.proc-chat-input__hint {
  color: #9ca3af;
  font-size: 13px;
}

.proc-chat-empty,
.proc-chat-main-empty {
  display: flex;
  height: 100%;
  min-height: 220px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #9ca3af;
}

@media (max-width: 900px) {
  :deep(.procurement-conversation-dialog.el-dialog) {
    width: calc(100vw - 24px) !important;
    max-height: calc(100vh - 24px);
  }

  .proc-chat-shell {
    grid-template-columns: 1fr;
    height: calc(100vh - 96px);
    max-height: calc(100vh - 96px);
  }

  .proc-chat-sidebar {
    max-height: 260px;
    min-height: 240px;
    border-right: 0;
    border-bottom: 1px solid #e5e7eb;
  }

  .proc-chat-bubble {
    max-width: calc(100% - 44px);
  }

  .proc-chat-form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
