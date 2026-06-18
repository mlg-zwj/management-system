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
      <section v-if="agentNotificationList.length" class="caigou-agent-notifications">
        <div class="caigou-agent-notifications__head">
          <div>
            <strong>委外待办通知</strong>
            <span>来自加工商回复</span>
          </div>
          <el-button link type="primary" @click="dismissAllNotifications">全部清除</el-button>
        </div>
        <div class="caigou-agent-notifications__list">
          <div
            v-for="notif in agentNotificationList"
            :key="notif.id"
            class="caigou-agent-notifications__item"
          >
            <div class="caigou-agent-notifications__content">
              <div class="caigou-agent-notifications__title">
                <span>{{ notif.title }}</span>
                <el-tag size="small" type="success" effect="plain">{{ notif.supplierName || '' }}</el-tag>
              </div>
              <p>{{ notif.message || '' }}</p>
            </div>
            <div v-if="notif.payload?.uiActions?.length" class="caigou-agent-notifications__actions">
              <el-button
                v-for="(action, idx) in notif.payload.uiActions"
                :key="idx"
                size="small"
                :type="action.riskLevel === 'medium' ? 'warning' : 'primary'"
                @click="handleNotificationAction(notif, action)"
              >
                {{ action.title || action.label || '操作' }}
              </el-button>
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
      <el-dialog
        v-model="schedulingViewDialog.visible"
        :title="schedulingViewDialog.title"
        :width="schedulingViewDialog.width || (schedulingViewDialog.modalOnly ? '980px' : '92vw')"
        top="4vh"
        append-to-body
        destroy-on-close
        :class="[
          'agent-scheduling-view-dialog',
          { 'agent-scheduling-view-dialog--modal-only': schedulingViewDialog.modalOnly },
          { 'agent-scheduling-view-dialog--exception-report': schedulingViewDialog.variant === 'exception_report' },
          { 'agent-scheduling-view-dialog--route-adjustment': schedulingViewDialog.variant === 'route_adjustment' },
        ]"
      >
        <iframe
          v-if="schedulingViewDialog.url"
          :src="schedulingViewDialog.url"
          :class="[
            'agent-scheduling-view-frame',
            { 'agent-scheduling-view-frame--modal-only': schedulingViewDialog.modalOnly },
            { 'agent-scheduling-view-frame--exception-report': schedulingViewDialog.variant === 'exception_report' },
            { 'agent-scheduling-view-frame--route-adjustment': schedulingViewDialog.variant === 'route_adjustment' },
            { 'agent-scheduling-view-frame--loading': schedulingViewDialog.loading },
          ]"
          :title="schedulingViewDialog.title"
          @load="handleSchedulingViewFrameLoad"
        />
        <div v-if="schedulingViewDialog.loading" class="agent-scheduling-view-loading">
          <span class="agent-scheduling-view-loading__dot"></span>
          <span>正在打开{{ schedulingViewDialog.title || "排产窗口" }}</span>
        </div>
      </el-dialog>
      <el-dialog
        v-model="agentUrgentOrderDialog.visible"
        width="860px"
        append-to-body
        destroy-on-close
        class="agent-urgent-order-dialog"
        :close-on-click-modal="true"
      >
        <template #header>
          <div class="agent-urgent-order__header">
            <strong>确认紧急插单</strong>
            <span>已按当前上下文预填信息，可直接修改字段，确认后提交排产插单。</span>
          </div>
        </template>
        <el-form
          :model="agentUrgentOrderDialog.form"
          label-position="top"
          class="agent-urgent-order"
        >
          <div class="agent-urgent-order__grid">
            <el-form-item label="项目号">
              <el-input v-model="agentUrgentOrderDialog.form.project_code" placeholder="M250XXX" />
            </el-form-item>
            <el-form-item label="模具号">
              <el-input v-model="agentUrgentOrderDialog.form.mold_code" placeholder="M250XXX.P1" />
            </el-form-item>
            <el-form-item label="零件/物料" required>
              <el-input v-model="agentUrgentOrderDialog.form.item" placeholder="零件名称" />
            </el-form-item>
            <el-form-item label="数量" required>
              <el-input-number v-model="agentUrgentOrderDialog.form.quantity" :min="1" controls-position="right" />
            </el-form-item>
            <el-form-item label="交付日期" required>
              <el-date-picker
                v-model="agentUrgentOrderDialog.form.due"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
              />
            </el-form-item>
            <el-form-item label="优先级">
              <el-select v-model="agentUrgentOrderDialog.form.priority">
                <el-option :value="1" label="P1 - 最高" />
                <el-option :value="2" label="P2 - 高" />
                <el-option :value="3" label="P3 - 中" />
              </el-select>
            </el-form-item>
            <el-form-item label="零件类型">
              <el-select v-model="agentUrgentOrderDialog.form.part_type" @change="handleAgentUrgentPartTypeChange">
                <el-option
                  v-for="option in urgentPartTypeOptions"
                  :key="option.value"
                  :value="option.value"
                  :label="option.label"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="钢料">
              <el-input v-model="agentUrgentOrderDialog.form.steel_material" placeholder="如 S136 / 718H" />
            </el-form-item>
            <el-form-item label="分类">
              <el-input v-model="agentUrgentOrderDialog.form.classification" placeholder="如 镶件 / 模仁 / 滑块" />
            </el-form-item>
          </div>
          <el-form-item label="尺寸">
            <div class="agent-urgent-order__dimension">
              <el-input-number v-model="agentUrgentOrderDialog.form.dimension_x" :min="0" :precision="3" placeholder="X" controls-position="right" />
              <el-input-number v-model="agentUrgentOrderDialog.form.dimension_y" :min="0" :precision="3" placeholder="Y" controls-position="right" />
              <el-input-number v-model="agentUrgentOrderDialog.form.dimension_z" :min="0" :precision="3" placeholder="Z" controls-position="right" />
            </div>
          </el-form-item>
          <el-form-item label="插单工序" required>
            <div class="agent-urgent-order__process-head">
              <span>切换零件类型会重置默认工序模板，可手动调整工时。</span>
              <div>
                <el-button size="small" @click="resetAgentUrgentProcessRoute">重置模板</el-button>
                <el-button size="small" type="primary" plain @click="addAgentUrgentProcessRow">新增工序</el-button>
              </div>
            </div>
            <div class="agent-urgent-order__process-list">
              <div
                v-for="(item, index) in agentUrgentOrderDialog.form.process_route"
                :key="item.uid"
                class="agent-urgent-order__process-row"
              >
                <span class="agent-urgent-order__process-index">#{{ index + 1 }}</span>
                <el-select v-model="item.type" filterable>
                  <el-option
                    v-for="option in urgentProcessOptions"
                    :key="option.value"
                    :value="option.value"
                    :label="option.label"
                  />
                </el-select>
                <el-input-number v-model="item.hours" :min="0.1" :step="0.1" :precision="2" controls-position="right" />
                <el-input v-model="item.operation_name" placeholder="工序名称" />
                <el-input v-model="item.face_name" placeholder="面位" />
                <el-button size="small" text type="danger" @click="removeAgentUrgentProcessRow(index)">删除</el-button>
              </div>
            </div>
          </el-form-item>
          <el-form-item label="插单原因" required>
            <el-input
              v-model="agentUrgentOrderDialog.form.reason"
              type="textarea"
              :rows="3"
              placeholder="说明为什么需要插单"
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="agentUrgentOrderDialog.visible = false">取消</el-button>
          <el-button type="primary" :loading="agentUrgentOrderDialog.saving" @click="submitAgentUrgentOrder">
            提交紧急插单
          </el-button>
        </template>
      </el-dialog>
      <el-dialog
        v-model="agentOutsourceDialog.visible"
        title="批次委外"
        width="860px"
        append-to-body
        destroy-on-close
        class="agent-outsource-dialog"
        :close-on-click-modal="false"
      >
        <div class="agent-outsource">
          <div class="agent-outsource__toolbar">
            <div class="agent-outsource__row">
              <span class="agent-outsource__label required">委外类型</span>
              <el-radio-group
                v-model="agentOutsourceDialog.scope"
                size="small"
                :disabled="agentOutsourceDialog.loading || agentOutsourceDialog.saving"
                @change="handleAgentOutsourceScopeChange"
              >
                <el-radio-button label="part">零件委外</el-radio-button>
                <el-radio-button label="operation">工序委外</el-radio-button>
              </el-radio-group>
            </div>
            <div class="agent-outsource__row">
              <span class="agent-outsource__label">批次号预览</span>
              <span class="agent-outsource__batch-no">{{ agentOutsourceDialog.batchNo || "-" }}</span>
            </div>
            <div v-if="agentOutsourceDialog.scope === 'operation'" class="agent-outsource__row">
              <span class="agent-outsource__label">工序种类</span>
              <el-select
                v-model="agentOutsourceDialog.processType"
                clearable
                filterable
                size="small"
                placeholder="全部工序"
                class="agent-outsource__process-select"
                :disabled="agentOutsourceDialog.loading || agentOutsourceDialog.saving"
                @change="handleAgentOutsourceProcessTypeChange"
              >
                <el-option
                  v-for="option in agentOutsourceDialog.processOptions"
                  :key="option.value"
                  :label="option.label"
                  :value="option.value"
                />
              </el-select>
            </div>
          </div>

          <el-alert
            v-if="agentOutsourceDialog.error"
            :title="agentOutsourceDialog.error"
            type="error"
            show-icon
            :closable="false"
          />
          <el-alert
            v-else
            :title="agentOutsourceHelpText"
            type="info"
            show-icon
            :closable="false"
          />

          <div class="agent-outsource__tree-panel">
            <div class="agent-outsource__tree-header">
              <span>工单树</span>
              <el-button
                link
                type="primary"
                :loading="agentOutsourceDialog.loading"
                @click="loadAgentOutsourceCandidates(false)"
              >
                重新加载
              </el-button>
            </div>
            <div v-if="agentOutsourceDialog.loading" class="agent-outsource__loading">
              正在加载候选树...
            </div>
            <el-empty
              v-else-if="!agentOutsourceDialog.tree.length"
              description="当前没有可委外候选项"
              :image-size="80"
            />
            <el-tree
              v-else
              ref="agentOutsourceTreeRef"
              :data="agentOutsourceDialog.tree"
              node-key="key"
              show-checkbox
              default-expand-all
              :props="agentOutsourceTreeProps"
              @check="handleAgentOutsourceCheck"
            >
              <template #default="{ data }">
                <span class="agent-outsource-node">
                  <span class="agent-outsource-node__title">{{ data.title }}</span>
                  <el-tag v-if="data.type === 'part'" size="small">零件</el-tag>
                  <el-tag v-else-if="data.type === 'operation'" size="small" type="primary">
                    {{ data.process_name || "工序" }}
                  </el-tag>
                  <el-tag v-else size="small" type="info">工单</el-tag>
                  <el-tag v-if="data.completed" size="small" type="success">已完成</el-tag>
                  <el-tag v-if="data.already_batched" size="small" type="warning">已入批次</el-tag>
                  <span v-if="!data.selectable && data.disabled_reason" class="agent-outsource-node__reason">
                    {{ data.disabled_reason }}
                  </span>
                </span>
              </template>
            </el-tree>
          </div>

          <div class="agent-outsource__footer">
            <div class="agent-outsource__stats">
              <span>已选工单 {{ agentOutsourceStats.orderCount }}</span>
              <span>{{ agentOutsourceStats.scopeLabel }} {{ agentOutsourceStats.leafCount }}</span>
              <span>关联工序 {{ agentOutsourceStats.operationCount }}</span>
            </div>
            <el-input
              v-model="agentOutsourceDialog.remark"
              maxlength="500"
              placeholder="备注，可选"
              class="agent-outsource__remark"
            />
          </div>
        </div>
        <template #footer>
          <el-button @click="agentOutsourceDialog.visible = false">取消</el-button>
          <el-button
            type="primary"
            :loading="agentOutsourceDialog.saving"
            :disabled="!agentOutsourceCheckedLeafKeys.length || agentOutsourceDialog.loading"
            @click="confirmAgentOutsourceBatch"
          >
            创建批次
          </el-button>
        </template>
      </el-dialog>
    </section>
  </div>
</template>

<script setup name="AiProcurementConversation">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { createProcurementConversationHandoff } from "@/api/ai/procurementConversation";
import schedulingHttp from "@/api/scheduling";
import { createOutsourceBatch, fetchOutsourceBatchCandidates } from "@/api/scheduling/dashboard";
import { scheduleUrgentOrder } from "@/api/scheduling/urgentOrder";
import { listMessage, markMessageRead } from "@/api/system/message";
import { getToken } from "@/utils/auth";
import request from "@/utils/request";

const route = useRoute();
const router = useRouter();
const frameRef = ref(null);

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
  modalOnly: false,
  variant: "",
  width: "",
  loading: false,
});
const agentOutsourceTreeRef = ref(null);
const agentOutsourceDialog = ref({
  visible: false,
  scope: "part",
  batchNo: "",
  tree: [],
  checkedKeys: [],
  loading: false,
  saving: false,
  error: "",
  remark: "",
  processType: "",
  processOptions: [],
});
const urgentProcessOptions = [
  { value: "S", label: "S / CNC开粗" },
  { value: "SS", label: "SS / CNC精铣" },
  { value: "M", label: "M / 大水磨" },
  { value: "JM", label: "JM / 精磨" },
  { value: "CM", label: "CM / 粗磨" },
  { value: "YM", label: "YM / 小磨床" },
  { value: "WZ", label: "WZ / 中丝" },
  { value: "WE", label: "WE / 慢丝" },
  { value: "EDM", label: "EDM / 放电加工" },
  { value: "Z", label: "Z / 钻床" },
  { value: "DG", label: "DG / 攻牙" },
  { value: "PTR", label: "PTR / 普通热处理" },
  { value: "ZKR", label: "ZKR / 真空热处理" },
];
const urgentProcessTemplates = {
  default: [
    { type: "S", hours: 3 },
    { type: "SS", hours: 5 },
    { type: "M", hours: 1.5 },
  ],
  template: [
    { type: "S", hours: 4 },
    { type: "M", hours: 2 },
    { type: "SS", hours: 6 },
    { type: "Z", hours: 0.5 },
    { type: "DG", hours: 0.3 },
  ],
  standard: [
    { type: "S", hours: 2 },
    { type: "PTR", hours: 48 },
    { type: "JM", hours: 1.5 },
  ],
  formed: [
    { type: "S", hours: 3 },
    { type: "SS", hours: 8 },
    { type: "EDM", hours: 5 },
    { type: "YM", hours: 1.5 },
  ],
  sliding: [
    { type: "S", hours: 3 },
    { type: "SS", hours: 5 },
    { type: "WZ", hours: 6 },
    { type: "M", hours: 1.5 },
  ],
};
const urgentPartTypeOptions = [
  { value: "default", label: "默认" },
  { value: "template", label: "模板" },
  { value: "standard", label: "标准件" },
  { value: "formed", label: "成型件" },
  { value: "sliding", label: "滑动件" },
];
let urgentProcessRowSeed = 0;

function createUrgentProcessRow(item = {}) {
  urgentProcessRowSeed += 1;
  return {
    uid: `urgent-process-${urgentProcessRowSeed}`,
    type: String(item.type || "S").trim().toUpperCase(),
    hours: Number(item.hours || 1),
    operation_name: String(item.operation_name || "").trim(),
    face_name: String(item.face_name || "").trim(),
  };
}

function buildUrgentProcessRoute(partType = "default") {
  return (urgentProcessTemplates[partType] || urgentProcessTemplates.default).map(createUrgentProcessRow);
}

function createAgentUrgentOrderForm(query = {}) {
  return {
    project_code: String(query.project || "").trim(),
    mold_code: String(query.mold || "").trim(),
    item: String(query.part || "").trim(),
    quantity: 1,
    due: "",
    priority: 2,
    reason: "",
    steel_material: "",
    classification: "",
    dimension_x: null,
    dimension_y: null,
    dimension_z: null,
    part_type: "default",
    process_route: buildUrgentProcessRoute("default"),
  };
}

const agentUrgentOrderDialog = ref({
  visible: false,
  saving: false,
  form: createAgentUrgentOrderForm(),
});
const agentOutsourceTreeProps = {
  label: "title",
  children: "children",
  disabled: "disabled",
};
let agentOutsourceRequestToken = 0;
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
const AGENT_WEB_BASE_PATH = "/ai/agent";
const agentBaseUrl = resolveAgentBaseUrl(import.meta.env.VITE_AGENT_WEB_URL);
const pausedRoleResidentKeys = new Set();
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
  outsource_batch: {
    title: "批次委外",
    path: "/scheduling-embed/dashboard",
  },
  exception_report: {
    title: "异常上报",
    path: "/abnormal/report/index",
  },
  urgent_order: {
    title: "紧急插单",
    path: "/scheduling-embed/urgent-order",
  },
  route_adjustment: {
    title: "工艺路线调整",
    path: "/scheduling-embed/route-adjustment",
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
  const entryPath = roleResidentQuery.value.roleResident ? "/todo" : "/chat";
  const url = new URL(`${agentBaseUrl}${entryPath}`);
  url.searchParams.set("embedded", "erp");
  appendRoleResidentQuery(url);
  appendSchedulingContextQuery(url);
  return url.toString();
});

function resolveAgentBaseUrl(configuredUrl) {
  const fallbackUrl = buildDefaultAgentUrl();
  const rawUrl = String(configuredUrl || "").trim();
  if (rawUrl.startsWith("/") && typeof window !== "undefined" && window.location?.origin) {
    return normalizeAgentBasePath(new URL(rawUrl, window.location.origin)).toString().replace(/\/$/, "");
  }
  try {
    const url = new URL(rawUrl || fallbackUrl, fallbackUrl);
    const currentHost = getCurrentBrowserHost();
    if (currentHost && isLoopbackHost(url.hostname) && !isLoopbackHost(currentHost)) {
      url.hostname = currentHost;
    }
    if (currentHost && isLoopbackHost(currentHost) && isLocalNetworkHost(url.hostname)) {
      url.hostname = currentHost;
    }
    return normalizeAgentBasePath(url).toString().replace(/\/$/, "");
  } catch (error) {
    return fallbackUrl.replace(/\/$/, "");
  }
}

function buildDefaultAgentUrl() {
  if (typeof window === "undefined" || !window.location?.origin) {
    return `http://127.0.0.1:${AGENT_DEFAULT_PORT}${AGENT_WEB_BASE_PATH}`;
  }
  const url = new URL(AGENT_WEB_BASE_PATH, window.location.origin);
  url.pathname = "/ai/agent";

  url.search = "";
  url.hash = "";
  return url.toString();
}

function normalizeAgentBasePath(url) {
  const normalizedPath = String(url.pathname || "").replace(/\/+$/, "");
  if (!normalizedPath || normalizedPath === "/") {
    url.pathname = AGENT_WEB_BASE_PATH;
  }
  return url;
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

function isLocalNetworkHost(hostname) {
  const host = String(hostname || "").trim().toLowerCase();
  return (
    isLoopbackHost(host) ||
    host.startsWith("10.") ||
    host.startsWith("192.168.") ||
    /^172\.(1[6-9]|2[0-9]|3[0-1])\./.test(host) ||
    host.startsWith("198.18.") ||
    host.startsWith("198.19.")
  );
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
  const { roleResident, roleTitle, roleLabel } = roleResidentQuery.value;
  targetWindow.postMessage(
    {
      type: "agent.erpContext",
      embedded: "erp",
      roleResident,
      roleTitle,
      roleLabel,
      routePath: route.path,
      routeQuery: sanitizeRouteQuery(route.query),
    },
    agentOrigin.value,
  );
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

function sanitizeRouteQuery(query) {
  return Object.fromEntries(
    Object.entries(query || {}).filter(
      ([key]) => !["token", "erpToken", "procurementToken", "handoff", "erpHandoff"].includes(key),
    ),
  );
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

function isAllowedManagementAgentRequest(path, method) {
  let url;
  try {
    url = new URL(path, window.location.origin);
  } catch {
    return false;
  }
  if (method === "GET" && url.pathname === "/system/mold/list") {
    return true;
  }
  if (method === "GET" && url.pathname === "/production/workOrder/list") {
    return true;
  }
  if (method === "GET" && url.pathname === "/system/part/list") {
    return true;
  }
  if (method === "GET" && url.pathname === "/system/equipment/list") {
    return true;
  }
  if (method === "GET" && url.pathname === "/part-status/processing") {
    return true;
  }
  if (method === "GET" && url.pathname === "/entrust/project/list") {
    return true;
  }
  if (method === "GET" && url.pathname === "/entrust/inquiry/order/list") {
    return true;
  }
  if (method === "GET" && /^\/entrust\/project\/\d+\/parts$/.test(url.pathname)) {
    return true;
  }
  if (method === "POST" && url.pathname === "/production/exception") {
    return true;
  }
  return method === "POST" && /^\/system\/mold\/\d+\/launch-mold-outsource$/.test(url.pathname);
}

async function fetchManagementPayload(payload) {
  const path = String(payload.path || "");
  const method = String(payload.method || "GET").toUpperCase();
  if (!isAllowedManagementAgentRequest(path, method)) {
    return {
      ok: false,
      status: 403,
      body: "当前 AI 会话不允许调用该管理接口。",
    };
  }
  let data;
  if (payload.body !== undefined && payload.body !== null) {
    const rawBody = String(payload.body);
    try {
      data = JSON.parse(rawBody);
    } catch {
      data = rawBody;
    }
  }
  try {
    const response = await request({
      url: path,
      method: method.toLowerCase(),
      data,
      showError: false,
    });
    return {
      ok: true,
      status: 200,
      body: JSON.stringify(response ?? null),
    };
  } catch (error) {
    return {
      ok: false,
      status: 500,
      body: error instanceof Error ? error.message : String(error || "management-system 接口调用失败"),
    };
  }
}

async function handleAgentSchedulingRequest(event) {
  const payload = event.data;
  if (!payload || typeof payload !== "object") {
    return;
  }
  if (payload.type === "agent.schedulingViewClose") {
    if (event.origin === window.location.origin) {
      schedulingViewDialog.value.visible = false;
    }
    return;
  }
  if (event.origin !== agentOrigin.value) {
    return;
  }
  if (payload.type === "agent.schedulingViewRequest") {
    openAgentSchedulingView(payload);
    return;
  }
  if (payload.type === "agent.managementRequest") {
    const requestId = String(payload.requestId || "");
    const targetWindow = frameRef.value?.contentWindow;
    if (!requestId || !targetWindow) {
      return;
    }
    const result = await fetchManagementPayload(payload);
    targetWindow.postMessage(
      {
        type: "agent.managementResponse",
        requestId,
        ok: result.ok,
        status: result.status,
        body: result.body,
      },
      agentOrigin.value,
    );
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
    "modal",
    "modal_only",
    "outsource_scope",
    "process_type",
    "autoOpen",
    "auto_open",
    "mode",
    "sourceType",
    "source_type",
    "sourceModule",
    "source_module",
    "type",
    "exceptionType",
    "exception_type",
    "level",
    "handleType",
    "handle_type",
    "projectId",
    "project_id",
    "projectNo",
    "project_no",
    "moldId",
    "mold_id",
    "moldNo",
    "mold_no",
    "drawingNo",
    "drawing_no",
    "drawingVersion",
    "drawing_version",
    "relatedDocType",
    "related_doc_type",
    "relatedDocNo",
    "related_doc_no",
    "order_no",
    "unit",
    "batchNo",
    "batch_no",
    "objectType",
    "object_type",
    "objectNo",
    "object_no",
    "ownerDept",
    "owner_dept",
    "ownerUser",
    "owner_user",
    "subStatus",
    "sub_status",
    "needRepair",
    "need_repair",
    "needRemold",
    "need_remold",
    "needPlan",
    "need_plan",
    "workId",
    "work_id",
    "partNo",
    "partId",
    "part_id",
    "part_no",
    "affectedQty",
    "affected_qty",
    "affectedResource",
    "affected_resource",
    "machineResourceId",
    "machine_resource_id",
    "resourceId",
    "resource_id",
    "faultStartTime",
    "fault_start_time",
    "faultEndTime",
    "fault_end_time",
    "faultRemark",
    "fault_remark",
    "description",
    "desc",
    "estHours",
    "est_hours",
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

function normalizeAgentOutsourceTreeNodes(nodes = []) {
  return (Array.isArray(nodes) ? nodes : []).map((node) => {
    const selectable = Boolean(node?.selectable);
    const children = normalizeAgentOutsourceTreeNodes(node?.children || []);
    return {
      ...node,
      key: String(node?.key || "").trim(),
      title: String(node?.title || "").trim(),
      selectable,
      disabled: !selectable,
      completed: Boolean(node?.completed),
      already_batched: Boolean(node?.already_batched),
      disabled_reason: String(node?.disabled_reason || "").trim(),
      children,
    };
  });
}

function normalizeAgentOutsourceProcessOptions(options = []) {
  const seen = new Set();
  return (Array.isArray(options) ? options : [])
    .map((option) => {
      const value = String(option?.value || option?.process_type || option || "").trim();
      if (!value || seen.has(value)) {
        return null;
      }
      seen.add(value);
      const label = String(option?.label || option?.process_label || value).trim() || value;
      return { value, label };
    })
    .filter(Boolean);
}

const agentOutsourceLeafKeySet = computed(() => {
  const keySet = new Set();
  function visit(nodes = []) {
    nodes.forEach((node) => {
      if (!node) return;
      const children = Array.isArray(node.children) ? node.children : [];
      if (!children.length && node.selectable) {
        keySet.add(String(node.key || "").trim());
      }
      if (children.length) {
        visit(children);
      }
    });
  }
  visit(agentOutsourceDialog.value.tree);
  return keySet;
});

const agentOutsourceCheckedLeafKeys = computed(() => {
  const leafKeySet = agentOutsourceLeafKeySet.value;
  return agentOutsourceDialog.value.checkedKeys.filter((key) => leafKeySet.has(String(key || "").trim()));
});

const agentOutsourceStats = computed(() => {
  const selectedLeaves = new Set(agentOutsourceCheckedLeafKeys.value);
  const selectedOrders = new Set();
  const selectedParts = new Set();
  let operationCount = 0;

  function visit(nodes = [], orderKey = "", partKey = "") {
    nodes.forEach((node) => {
      if (!node) return;
      const normalizedKey = String(node.key || "").trim();
      const nodeType = String(node.type || "").trim();
      const children = Array.isArray(node.children) ? node.children : [];
      let nextOrderKey = orderKey;
      let nextPartKey = partKey;
      if (nodeType === "order") nextOrderKey = normalizedKey;
      if (nodeType === "part") nextPartKey = normalizedKey;
      if (!children.length && selectedLeaves.has(normalizedKey)) {
        if (nextOrderKey) selectedOrders.add(nextOrderKey);
        if (nextPartKey) selectedParts.add(nextPartKey);
        operationCount += 1;
      }
      if (children.length) {
        visit(children, nextOrderKey, nextPartKey);
      }
    });
  }

  visit(agentOutsourceDialog.value.tree);
  return {
    orderCount: selectedOrders.size,
    leafCount: agentOutsourceCheckedLeafKeys.value.length,
    operationCount,
    scopeLabel: agentOutsourceDialog.value.scope === "part" ? "已选零件" : "已选工序",
  };
});

const agentOutsourceHelpText = computed(() => {
  if (agentOutsourceDialog.value.scope === "part") {
    return "零件委外仅展示到零件层；勾选零件表示该零件全部未完成工序一起委外。";
  }
  return "工序委外会展开到工序层；已被其他有效批次占用的节点会禁用并显示原因。";
});

function getAgentOutsourceErrorMessage(error, fallback) {
  return error?.response?.data?.error || error?.response?.data?.detail || error?.message || fallback;
}

function getAgentOutsourceConflictMessage(conflicts) {
  if (!Array.isArray(conflicts) || !conflicts.length) return "";
  return conflicts
    .slice(0, 3)
    .map((item) => {
      const part = String(item?.part_no || "").trim();
      const process = String(item?.process_name || item?.operation_name || "").trim();
      const batchNo = String(item?.batch_no || "").trim();
      return [part, process, batchNo ? `已在 ${batchNo}` : ""].filter(Boolean).join(" / ");
    })
    .filter(Boolean)
    .join("；");
}

async function loadAgentOutsourceCandidates(keepSelection = false) {
  const requestToken = ++agentOutsourceRequestToken;
  agentOutsourceDialog.value.loading = true;
  agentOutsourceDialog.value.error = "";
  if (!keepSelection) {
    agentOutsourceDialog.value.checkedKeys = [];
    agentOutsourceTreeRef.value?.setCheckedKeys?.([]);
  }
  try {
    const params = {
      outsource_scope: agentOutsourceDialog.value.scope,
      process_type: agentOutsourceDialog.value.processType,
    };
    if (agentOutsourceDialog.value.scope !== "operation" || !params.process_type) {
      delete params.process_type;
    }
    const { data } = await fetchOutsourceBatchCandidates(params);
    if (requestToken !== agentOutsourceRequestToken) return;
    agentOutsourceDialog.value.batchNo = String(data?.batch_no_preview || "").trim();
    agentOutsourceDialog.value.processOptions =
      agentOutsourceDialog.value.scope === "operation"
        ? normalizeAgentOutsourceProcessOptions(data?.process_options || [])
        : [];
    agentOutsourceDialog.value.tree = normalizeAgentOutsourceTreeNodes(data?.tree || []);
    if (keepSelection) {
      const availableLeafKeys = agentOutsourceLeafKeySet.value;
      agentOutsourceDialog.value.checkedKeys = agentOutsourceDialog.value.checkedKeys.filter((key) =>
        availableLeafKeys.has(String(key || "").trim()),
      );
      await nextTick();
      agentOutsourceTreeRef.value?.setCheckedKeys?.(agentOutsourceDialog.value.checkedKeys);
    }
  } catch (error) {
    if (requestToken !== agentOutsourceRequestToken) return;
    agentOutsourceDialog.value.tree = [];
    agentOutsourceDialog.value.batchNo = "";
    agentOutsourceDialog.value.error = getAgentOutsourceErrorMessage(error, "加载批次委外候选树失败");
    if (agentOutsourceDialog.value.scope !== "operation") {
      agentOutsourceDialog.value.processOptions = [];
    }
  } finally {
    if (requestToken === agentOutsourceRequestToken) {
      agentOutsourceDialog.value.loading = false;
    }
  }
}

async function openAgentOutsourceBatchDialog(query = {}) {
  const requestedScope = String(query.outsource_scope || "").trim();
  const requestedProcessType = String(query.process_type || "").trim();
  agentOutsourceDialog.value.visible = true;
  agentOutsourceDialog.value.scope = requestedScope === "operation" ? "operation" : "part";
  agentOutsourceDialog.value.batchNo = "";
  agentOutsourceDialog.value.tree = [];
  agentOutsourceDialog.value.checkedKeys = [];
  agentOutsourceDialog.value.loading = false;
  agentOutsourceDialog.value.saving = false;
  agentOutsourceDialog.value.error = "";
  agentOutsourceDialog.value.remark = "";
  agentOutsourceDialog.value.processType =
    agentOutsourceDialog.value.scope === "operation" ? requestedProcessType : "";
  agentOutsourceDialog.value.processOptions = [];
  await loadAgentOutsourceCandidates(false);
}

async function handleAgentOutsourceScopeChange() {
  agentOutsourceDialog.value.checkedKeys = [];
  agentOutsourceTreeRef.value?.setCheckedKeys?.([]);
  if (agentOutsourceDialog.value.scope !== "operation") {
    agentOutsourceDialog.value.processType = "";
    agentOutsourceDialog.value.processOptions = [];
  }
  await loadAgentOutsourceCandidates(false);
}

async function handleAgentOutsourceProcessTypeChange(value) {
  agentOutsourceDialog.value.processType = String(value || "").trim();
  agentOutsourceDialog.value.checkedKeys = [];
  agentOutsourceTreeRef.value?.setCheckedKeys?.([]);
  await loadAgentOutsourceCandidates(false);
}

function handleAgentOutsourceCheck() {
  const checkedKeys = agentOutsourceTreeRef.value?.getCheckedKeys?.(true) || [];
  const leafKeySet = agentOutsourceLeafKeySet.value;
  agentOutsourceDialog.value.checkedKeys = checkedKeys.filter((key) => leafKeySet.has(String(key || "").trim()));
}

async function confirmAgentOutsourceBatch() {
  if (!agentOutsourceCheckedLeafKeys.value.length) {
    ElMessage.warning(`请至少选择一个${agentOutsourceDialog.value.scope === "part" ? "零件" : "工序"}节点`);
    return;
  }
  if (agentOutsourceDialog.value.saving) return;
  agentOutsourceDialog.value.saving = true;
  agentOutsourceDialog.value.error = "";
  try {
    const payload = {
      outsource_scope: agentOutsourceDialog.value.scope,
      selected_keys: agentOutsourceCheckedLeafKeys.value,
    };
    const remark = String(agentOutsourceDialog.value.remark || "").trim();
    if (remark) {
      payload.remark = remark;
    }
    const { data } = await createOutsourceBatch(payload);
    if (!data?.success) {
      const conflictMessage = getAgentOutsourceConflictMessage(data?.conflicts);
      ElMessage.error([data?.error || "批次委外失败", conflictMessage].filter(Boolean).join("："));
      return;
    }
    const batchNo = String(data?.batch_no || "").trim();
    const itemCount = Number(data?.item_count || 0);
    agentOutsourceDialog.value.visible = false;
    agentOutsourceDialog.value.checkedKeys = [];
    agentOutsourceDialog.value.remark = "";
    ElMessage.success(`批次委外创建成功${batchNo ? `：${batchNo}` : ""}${itemCount ? `，共 ${itemCount} 项` : ""}`);
  } catch (error) {
    const responseData = error?.response?.data;
    const conflictMessage = getAgentOutsourceConflictMessage(responseData?.conflicts);
    ElMessage.error([getAgentOutsourceErrorMessage(error, "批次委外失败"), conflictMessage].filter(Boolean).join("："));
    if (error?.response?.status === 409) {
      await loadAgentOutsourceCandidates(false);
    }
  } finally {
    agentOutsourceDialog.value.saving = false;
  }
}

function openAgentUrgentOrderDialog(query = {}) {
  agentUrgentOrderDialog.value.form = createAgentUrgentOrderForm(query);
  agentUrgentOrderDialog.value.saving = false;
  agentUrgentOrderDialog.value.visible = true;
}

function handleAgentUrgentPartTypeChange(value) {
  agentUrgentOrderDialog.value.form.part_type = value;
  agentUrgentOrderDialog.value.form.process_route = buildUrgentProcessRoute(value);
}

function resetAgentUrgentProcessRoute() {
  const partType = agentUrgentOrderDialog.value.form.part_type || "default";
  agentUrgentOrderDialog.value.form.process_route = buildUrgentProcessRoute(partType);
}

function addAgentUrgentProcessRow() {
  agentUrgentOrderDialog.value.form.process_route = [
    ...(agentUrgentOrderDialog.value.form.process_route || []),
    createUrgentProcessRow({ type: "S", hours: 1 }),
  ];
}

function removeAgentUrgentProcessRow(index) {
  const rows = [...(agentUrgentOrderDialog.value.form.process_route || [])];
  if (index < 0 || index >= rows.length) {
    return;
  }
  rows.splice(index, 1);
  agentUrgentOrderDialog.value.form.process_route = rows;
}

function buildAgentUrgentSubmittedProcessRoute(routeRows = []) {
  return routeRows.map((item, index) => ({
    type: String(item.type || "").trim().toUpperCase(),
    hours: Number(item.hours || 0),
    operation_name: String(item.operation_name || "").trim() || undefined,
    face_name: String(item.face_name || "").trim() || undefined,
    sequence: (index + 1) * 10,
  }));
}

async function submitAgentUrgentOrder() {
  const form = agentUrgentOrderDialog.value.form;
  if (!form.item || !form.quantity || !form.due || !form.reason) {
    ElMessage.warning("请填写零件/物料、数量、交付日期和插单原因");
    return;
  }
  if (!(form.process_route || []).length) {
    ElMessage.warning("请至少选择一道工序");
    return;
  }
  if ((form.process_route || []).some((item) => !item.type || Number(item.hours || 0) <= 0)) {
    ElMessage.warning("所选工序工时必须大于 0");
    return;
  }
  agentUrgentOrderDialog.value.saving = true;
  try {
    const { data } = await scheduleUrgentOrder({
      project_code: form.project_code,
      mold_code: form.mold_code || form.project_code,
      item: form.item,
      quantity: form.quantity,
      due: form.due,
      priority: form.priority,
      reason: form.reason,
      steel_material: form.steel_material,
      classification: form.classification,
      dimension_x: form.dimension_x,
      dimension_y: form.dimension_y,
      dimension_z: form.dimension_z,
      part_type: form.part_type,
      process_route: buildAgentUrgentSubmittedProcessRoute(form.process_route),
    });
    if (!data?.success) {
      ElMessage.error(`创建失败: ${data?.error || ""}`);
      return;
    }
    ElMessage.success(`插单已创建并排产: ${data.message || ""}`);
    agentUrgentOrderDialog.value.visible = false;
  } catch (error) {
    ElMessage.error(`创建失败: ${error?.response?.data?.error || error.message || "未知错误"}`);
  } finally {
    agentUrgentOrderDialog.value.saving = false;
  }
}

function openAgentSchedulingView(payload) {
  const view = String(payload.view || "");
  const routeConfig = schedulingViewRoutes[view];
  if (!routeConfig) {
    return;
  }
  const query = normalizeSchedulingViewQuery(payload.query);
  if (view === "outsource_batch") {
    void openAgentOutsourceBatchDialog(query);
    return;
  }
  query.fromAgent = "1";
  if (view === "urgent_order") {
    openAgentUrgentOrderDialog(query);
    return;
  }
  if (view === "route_adjustment") {
    query.modal = query.modal || "route-adjustment";
    query.modal_only = query.modal_only || "1";
    query.autoOpen = query.autoOpen || "1";
  }
  if (view === "gantt" || view === "machine_schedule") {
    query.readOnly = "1";
  }
  if (view === "exception_report") {
    query.autoOpen = query.autoOpen || "1";
    query.mode = query.mode || "create";
    query.modal_only = query.modal_only || "1";
  }
  if (view === "outsource_batch") {
    query.modal = "outsource-batch";
    query.modal_only = "1";
  }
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
    variant: view,
    width: view === "route_adjustment" ? "min(1440px, 96vw)" : view === "exception_report" ? "1260px" : "",
    modalOnly: view === "outsource_batch" || view === "exception_report" || view === "urgent_order" || view === "route_adjustment",
    loading: true,
  };
}

function handleSchedulingViewFrameLoad() {
  schedulingViewDialog.value.loading = false;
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

const ERP_PAGE_OPEN_ACTION = "erp.page.open";
const SUGGESTED_QUESTION_ACTION = "chat.suggested_question.send";
const MATERIAL_SHIP_KEYWORDS = /(发料|原料发货|原料发出|物料发出|发原料|发物料)/;
const PRODUCT_RECEIPT_KEYWORDS = /(成品收货|确认收货|到货确认)/;
const OUTSOURCE_IN_CHAT_KEYWORDS =
  /(决策|询价|查看报价|定标|选标|催单|催办|催一下|跟进|上报异常|报异常|登记异常|匹配加工商|帮我下单|下单给|有哪些异常|异常列表|打开.*页|去.*菜单)/;

function shouldExecuteOutsourcePromptInChat(prompt = "") {
  return OUTSOURCE_IN_CHAT_KEYWORDS.test(String(prompt || "").trim());
}

function normalizeOutsourceRoutePath(routePath = "") {
  const path = String(routePath || "").trim();
  if (!path) {
    return "";
  }
  return path.replace(/^\/entrust\//, "/outsource/");
}

function buildOutsourceNavigateFromPrompt(prompt = "", payload = {}) {
  const text = String(prompt || "").trim();
  if (shouldExecuteOutsourcePromptInChat(text)) {
    return null;
  }
  const orderId = payload.orderId || payload.order_id;
  const projectNo = payload.projectNo || payload.project_no;
  const eoMatch = text.match(/\b(EO|SO)-\d{10}-\d{4}\b/i);
  const projectMatch = text.match(/\bE\d{2}-\d{4}\b/i);
  const query = { from: "agent", autoOpen: "1" };
  if (orderId) {
    query.order_id = String(orderId);
  } else if (eoMatch) {
    query.orderNo = eoMatch[0];
  } else if (projectMatch) {
    query.projectNo = projectMatch[0];
  }
  if (MATERIAL_SHIP_KEYWORDS.test(text)) {
    return {
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/material-ship",
      routeQuery: query,
    };
  }
  if (PRODUCT_RECEIPT_KEYWORDS.test(text)) {
    return {
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/product-receipt",
      routeQuery: query,
    };
  }
  if (eoMatch || orderId) {
    return {
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/order",
      routeQuery: query,
    };
  }
  return null;
}

function buildErpNavigateLocation(action = {}) {
  const routePath = normalizeOutsourceRoutePath(action.routePath || action.route_path);
  if (!routePath) {
    return null;
  }
  const routeQuery = normalizeRouteQuery(action.routeQuery || action.route_query);
  return {
    path: routePath,
    query: {
      ...routeQuery,
      t: Date.now(),
    },
  };
}

async function navigateFromAgentAction(action) {
  const location = buildErpNavigateLocation(action);
  if (!location) {
    return false;
  }
  await router.push(location);
  return true;
}

function deriveErpNavigateFromSuggestedAction(action = {}, notif = {}) {
  if (action.actionType !== SUGGESTED_QUESTION_ACTION) {
    return null;
  }
  const prompt = String(action.prompt || action.title || "").trim();
  return buildOutsourceNavigateFromPrompt(prompt, notif?.payload || {});
}

function deriveErpNavigateFromNotification(notif = {}, action = {}) {
  if (action?.actionType === SUGGESTED_QUESTION_ACTION) {
    return deriveErpNavigateFromSuggestedAction(action, notif);
  }
  const routePath = normalizeOutsourceRoutePath(action.routePath || action.route_path);
  if (routePath) {
    return {
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath,
      routeQuery: normalizeRouteQuery(action.routeQuery || action.route_query),
    };
  }
  const payload = notif.payload || {};
  const title = String(action.title || "").trim();
  const prompt = String(action.prompt || "").trim();
  if (MATERIAL_SHIP_KEYWORDS.test(title) || MATERIAL_SHIP_KEYWORDS.test(prompt)) {
    const routeQuery = { from: "agent", autoOpen: "1" };
    const orderNo = String(payload.orderNo || payload.order_no || "").trim();
    const orderId = payload.orderId || payload.order_id;
    if (orderId) {
      routeQuery.order_id = String(orderId);
    } else if (orderNo) {
      routeQuery.orderNo = orderNo;
    }
    return {
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/material-ship",
      routeQuery,
    };
  }
  const orderNo = String(payload.orderNo || payload.order_no || "").trim();
  const orderId = payload.orderId || payload.order_id;
  if (orderNo || orderId) {
    const routeQuery = { from: "agent", autoOpen: "1" };
    if (orderNo) {
      routeQuery.orderNo = orderNo;
    }
    if (orderId) {
      routeQuery.order_id = String(orderId);
    }
    return {
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/order",
      routeQuery,
    };
  }
  return deriveErpNavigateFromSuggestedAction(action, notif);
}

function handleAgentFrameMessage(event) {
  const allowedOrigins = new Set([window.location.origin, caiGouOrigin.value].filter(Boolean));
  if (!allowedOrigins.has(event.origin)) {
    return;
  }
  const data = event?.data;
  if (!data || typeof data !== "object") {
    return;
  }
  if (data.type === "agent.erpNavigate") {
    void navigateFromAgentAction(data);
  }
}

onMounted(() => {
  window.addEventListener("message", handleAgentFrameMessage);
});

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
  window.removeEventListener("message", handleAgentFrameMessage);
  stopHandoffTimer();
  stopWarehouseNoticeTimer();
  stopAgentNotificationTimer();
});

// ---- Agent notification polling ----
const agentNotificationList = ref([]);
const agentNotificationSinceId = ref(0);
let agentNotificationTimer = null;

async function loadAgentNotifications() {
  try {
    const res = await request({
      url: "/api/ai/agent-notification/list",
      method: "get",
      params: { since_id: agentNotificationSinceId.value, limit: 20 },
    });
    if (res.code !== 200 || !Array.isArray(res.data) || !res.data.length) {
      return;
    }
    const knownIds = new Set(agentNotificationList.value.map((item) => item.id));
    const fresh = res.data.filter((item) => item?.id && !knownIds.has(item.id));
    if (!fresh.length) {
      agentNotificationSinceId.value = Math.max(
        agentNotificationSinceId.value,
        res.data[res.data.length - 1].id,
      );
      return;
    }
    agentNotificationList.value = [...agentNotificationList.value, ...fresh].slice(-20);
    agentNotificationSinceId.value = fresh[fresh.length - 1].id;
  } catch (e) {
    // 静默失败，不打断用户
  }
}

function startAgentNotificationTimer() {
  stopAgentNotificationTimer();
  loadAgentNotifications();
  agentNotificationTimer = window.setInterval(() => {
    loadAgentNotifications();
  }, 10000);
}

function stopAgentNotificationTimer() {
  if (agentNotificationTimer) {
    window.clearInterval(agentNotificationTimer);
    agentNotificationTimer = null;
  }
}

function dismissAllNotifications() {
  agentNotificationList.value = [];
  request({
    url: "/api/ai/agent-notification/read-all",
    method: "post",
  }).catch(() => {});
}

async function handleNotificationAction(notif, action) {
  // 标记已读
  request({
    url: `/api/ai/agent-notification/${notif.id}/read`,
    method: "post",
  }).catch(() => {});
  // 从列表中移除
  agentNotificationList.value = agentNotificationList.value.filter((n) => n.id !== notif.id);

  if (action?.actionType === ERP_PAGE_OPEN_ACTION) {
    await navigateFromAgentAction(action);
    return;
  }

  const derivedNavigate = deriveErpNavigateFromNotification(notif, action);
  if (derivedNavigate) {
    await navigateFromAgentAction(derivedNavigate);
    return;
  }

  const targetWindow = frameRef.value?.contentWindow;
  if (targetWindow) {
    const { roleResident, roleLabel, roleTitle } = roleResidentQuery.value;
    targetWindow.postMessage(
      {
        type: "agent.focusConversation",
        notificationId: notif.id,
        messageId: action?.messageId || `assistant:agent-notify:${notif.id}`,
        prompt: action?.prompt || "",
        roleKey: roleResident,
        roleLabel,
        roleTitle,
      },
      caiGouOrigin.value || window.location.origin,
    );
  }
}

// 只有采购人员/采购主管/委外主管角色才轮询通知
const shouldPollNotifications = computed(() => {
  const role = roleResidentQuery.value.roleResident;
  return ["purchase_user", "purchase_manager", "outsource_manager", "processor"].includes(role);
});

watch(
  shouldPollNotifications,
  (enabled) => {
    if (enabled) {
      agentNotificationSinceId.value = 0;
      startAgentNotificationTimer();
    } else {
      stopAgentNotificationTimer();
      agentNotificationList.value = [];
      agentNotificationSinceId.value = 0;
    }
  },
  { immediate: true },
);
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

:global(.agent-scheduling-view-dialog) {
  --el-dialog-margin-top: 4vh;
}

:global(.agent-scheduling-view-dialog .el-dialog__body) {
  height: 82vh;
  padding: 0;
  overflow: hidden;
}

:global(.agent-scheduling-view-dialog--modal-only .el-dialog__body) {
  height: 680px;
  background: transparent;
  position: relative;
}

:global(.agent-scheduling-view-dialog--modal-only .el-dialog__header) {
  display: none;
}

:global(.agent-scheduling-view-dialog--modal-only.el-dialog) {
  background: transparent;
  box-shadow: none;
}

:global(.agent-scheduling-view-dialog--exception-report) {
  margin: 0 auto !important;
  background: transparent !important;
  box-shadow: none !important;
}

:global(.agent-scheduling-view-dialog--exception-report .el-dialog__header) {
  display: none !important;
}

:global(.agent-scheduling-view-dialog--exception-report .el-dialog__body) {
  height: 92vh;
  padding: 0;
  background: transparent;
}

:global(.agent-scheduling-view-dialog--route-adjustment) {
  margin: 2vh auto 0 !important;
  overflow: hidden;
  border-radius: 14px !important;
  background: #fff !important;
  box-shadow: 0 22px 56px rgba(15, 23, 42, 0.22) !important;
}

:global(.agent-scheduling-view-dialog--route-adjustment .el-dialog__header) {
  display: none !important;
}

:global(.agent-scheduling-view-dialog--route-adjustment .el-dialog__body) {
  height: min(900px, 94vh);
  padding: 0;
  background: #fff;
}

.agent-scheduling-view-frame {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
  background: #fff;
  transition: opacity 0.12s ease;
}

.agent-scheduling-view-frame--modal-only {
  background: transparent;
}

.agent-scheduling-view-frame--exception-report {
  background: transparent;
}

.agent-scheduling-view-frame--route-adjustment {
  background: #fff;
}

.agent-scheduling-view-frame--loading {
  opacity: 0;
}

.agent-scheduling-view-loading {
  position: absolute;
  inset: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  border-radius: 12px;
  background: #fff;
  color: #506277;
  font-size: 13px;
}

.agent-scheduling-view-loading__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2f6f64;
  box-shadow: 14px 0 0 rgba(47, 111, 100, 0.5), 28px 0 0 rgba(47, 111, 100, 0.25);
  animation: scheduling-view-loading 0.9s ease-in-out infinite alternate;
}

@keyframes scheduling-view-loading {
  from {
    opacity: 0.45;
    transform: translateX(-3px);
  }
  to {
    opacity: 1;
    transform: translateX(3px);
  }
}

:global(.agent-outsource-dialog .el-dialog__body) {
  padding-top: 8px;
}

:global(.agent-urgent-order-dialog) {
  border-radius: 10px;
}

:global(.agent-urgent-order-dialog .el-dialog__header) {
  padding: 14px 16px 10px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  margin: 0;
}

:global(.agent-urgent-order-dialog .el-dialog__body) {
  max-height: 68vh;
  padding: 12px 16px 4px;
  overflow: auto;
  background: #fff;
}

:global(.agent-urgent-order-dialog .el-dialog__footer) {
  padding: 10px 16px 14px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.agent-urgent-order__header {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.agent-urgent-order__header strong {
  color: var(--el-text-color-primary);
  font-size: 15px;
  line-height: 1.4;
}

.agent-urgent-order__header span {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.5;
}

.agent-urgent-order {
  background: #fff;
}

.agent-urgent-order__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px 14px;
}

.agent-urgent-order :deep(.el-form-item) {
  margin-bottom: 10px;
}

.agent-urgent-order :deep(.el-form-item__label) {
  margin-bottom: 4px;
  color: var(--el-text-color-regular);
  font-size: 12px;
  line-height: 1.3;
}

.agent-urgent-order :deep(.el-input-number),
.agent-urgent-order :deep(.el-date-editor),
.agent-urgent-order :deep(.el-select) {
  width: 100%;
}

.agent-urgent-order__dimension {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  width: 100%;
}

.agent-urgent-order__process-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-urgent-order__process-list {
  display: grid;
  gap: 8px;
  width: 100%;
}

.agent-urgent-order__process-row {
  display: grid;
  grid-template-columns: 34px minmax(120px, 1.1fr) 120px minmax(130px, 1fr) minmax(110px, 0.8fr) 48px;
  gap: 8px;
  align-items: center;
  padding: 8px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: #fff;
}

.agent-urgent-order__process-index {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-outsource {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.agent-outsource__toolbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.agent-outsource__row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.agent-outsource__label {
  min-width: 72px;
  color: var(--el-text-color-regular);
  font-size: 13px;
}

.agent-outsource__label.required::after {
  content: " *";
  color: var(--el-color-danger);
}

.agent-outsource__batch-no {
  min-height: 22px;
  padding: 0 10px;
  border-radius: 999px;
  background: #f5f7fa;
  color: var(--el-text-color-primary);
  font-size: 13px;
  line-height: 22px;
}

.agent-outsource__process-select {
  width: 180px;
}

.agent-outsource__tree-panel {
  min-height: 320px;
  max-height: 320px;
  overflow: auto;
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: #fbfcfe;
}

.agent-outsource__tree-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  color: var(--el-text-color-primary);
  font-size: 13px;
  font-weight: 600;
}

.agent-outsource__loading {
  padding-top: 48px;
  color: var(--el-text-color-secondary);
  text-align: center;
}

.agent-outsource-node {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  min-width: 0;
  padding: 2px 0;
}

.agent-outsource-node__title {
  color: var(--el-text-color-primary);
  line-height: 1.5;
}

.agent-outsource-node__reason {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.agent-outsource__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.agent-outsource__stats {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  color: var(--el-text-color-regular);
  font-size: 12px;
}

.agent-outsource__remark {
  width: 320px;
  max-width: 100%;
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
  .agent-urgent-order__grid,
  .agent-urgent-order__dimension,
  .agent-urgent-order__process-row {
    grid-template-columns: 1fr;
  }

  .agent-conversation-warehouse-notices__item {
    flex-direction: column;
  }

  .agent-conversation-warehouse-notices__actions {
    width: 100%;
    justify-content: flex-start;
  }
}

/* Agent notification panel */
.caigou-agent-notifications {
  padding: 12px 16px;
  background: #f0f9ff;
  border-bottom: 1px solid #d0e8ff;
}

.caigou-agent-notifications__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.caigou-agent-notifications__head strong {
  font-size: 14px;
  color: #303133;
}

.caigou-agent-notifications__head span {
  font-size: 12px;
  color: #909399;
  margin-left: 8px;
}

.caigou-agent-notifications__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.caigou-agent-notifications__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px;
  background: #fff;
  border-radius: 6px;
  border: 1px solid #e1f0ff;
}

.caigou-agent-notifications__content {
  flex: 1;
  min-width: 0;
}

.caigou-agent-notifications__title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.caigou-agent-notifications__title span {
  font-weight: 600;
  font-size: 13px;
  color: #303133;
}

.caigou-agent-notifications__content p {
  margin: 0;
  font-size: 12px;
  color: #606266;
  line-height: 1.4;
}

.caigou-agent-notifications__actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}
</style>
