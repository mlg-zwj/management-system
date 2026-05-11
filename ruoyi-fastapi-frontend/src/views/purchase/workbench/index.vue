<template>
  <div class="purchase-overview-page">
    <section class="overview-hero">
      <div>
        <h1 class="overview-title">采购工作台</h1>
      </div>
      <div class="overview-actions">
        <el-input v-model="keyword" clearable placeholder="筛选模具号 / 项目 / 合同" class="overview-search" />
        <el-button type="primary" icon="Refresh" :loading="loading" @click="loadRows">刷新</el-button>
      </div>
    </section>

    <section class="overview-card">
      <div class="overview-card__header">
        <div>
          <div class="overview-card__title">模具采购流程总览</div>
          <div class="overview-card__desc">一行一个模具，每个节点独立展示状态和历史数量，先看轨迹，再进入具体处理页。</div>
        </div>
      </div>

      <el-table v-loading="loading" :data="filteredRows" row-key="moldId" class="overview-table">
        <el-table-column prop="moldNo" label="模具号" min-width="140" fixed="left" />
        <el-table-column label="项目 / 合同" min-width="180">
          <template #default="{ row }">
            <div class="cell-primary">{{ row.projectNo || "-" }}</div>
            <div class="cell-secondary">{{ row.contractNo || "-" }}</div>
          </template>
        </el-table-column>

        <el-table-column
          v-for="node in NODE_COLUMNS"
          :key="node.code"
          :label="node.title"
          min-width="120"
          align="center"
        >
          <template #default="{ row }">
            <div class="node-cell">
              <el-button
                size="small"
                :type="buttonType(row.nodeMap[node.code]?.statusType)"
                @click="openHistory(row, node.code)"
              >
                {{ row.nodeMap[node.code]?.statusLabel || "未开始" }}
              </el-button>
              <div class="node-cell__count">历史 {{ row.nodeMap[node.code]?.historyCount || 0 }}</div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="总操作" min-width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openMoldDetail(row)">模具详情</el-button>
            <el-button link type="primary" @click="openHistory(row, 'order')">查看订单</el-button>
            <el-button link type="primary" @click="openHistory(row, 'exception')">查看异常</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <section class="enhancement-panel">
      <div class="enhancement-panel__header">
        <div>
          <div class="enhancement-panel__title">流程增强</div>
          <div class="enhancement-panel__desc">异常旁路、设计变更、追加采购、交期变更等事项统一挂回采购主链对象处理。</div>
        </div>
        <el-button type="primary" plain icon="Refresh" :loading="summaryLoading" @click="loadSummary">刷新待办</el-button>
      </div>

      <div class="enhancement-metrics">
        <article v-for="metric in summary.metrics" :key="metric.code" class="enhancement-metric">
          <div class="enhancement-metric__title">{{ metric.title }}</div>
          <div class="enhancement-metric__count">{{ metric.count }}</div>
          <div class="enhancement-metric__desc">{{ metric.description || "-" }}</div>
        </article>
      </div>

      <div class="enhancement-list" v-loading="summaryLoading">
        <button
          v-for="item in summary.enhancementItems"
          :key="item.id"
          type="button"
          class="enhancement-item"
          @click="openWorkbenchTodo(item)"
        >
          <span class="enhancement-item__main">
            <strong>{{ item.title }}</strong>
            <span>{{ item.subtitle || "-" }}</span>
          </span>
          <el-tag type="warning">{{ item.badge || "待处理" }}</el-tag>
        </button>
        <el-empty v-if="!summaryLoading && !summary.enhancementItems.length" description="当前没有流程增强待办" :image-size="72" />
      </div>
    </section>

    <el-drawer
      v-model="historyDrawerOpen"
      size="42%"
      destroy-on-close
      :title="drawerTitle"
      class="history-drawer"
      @closed="history.value = null"
    >
      <div v-loading="historyLoading" class="history-drawer__body">
        <template v-if="history">
          <section class="history-summary">
            <div class="summary-pill">
              <span class="summary-pill__label">模具号</span>
              <strong>{{ history.moldNo || "-" }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">当前状态</span>
              <strong>{{ history.currentStatusLabel || "-" }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">历史数量</span>
              <strong>{{ history.historyCount || 0 }}</strong>
            </div>
          </section>

          <div class="history-list">
            <div v-for="item in history.items" :key="item.id" class="history-item">
              <div class="history-item__main">
                <div class="cell-primary">{{ item.recordNo }}</div>
                <div class="cell-secondary">
                  {{ item.statusLabel }}<span v-if="item.eventTime"> · {{ parseTime(item.eventTime, "{y}-{m}-{d} {h}:{i}") }}</span>
                </div>
                <div class="history-item__summary">{{ item.summary || "-" }}</div>
              </div>
              <div class="history-item__actions">
                <el-button type="primary" plain size="small" @click="goToHistoryItem(item)">进入页面</el-button>
              </div>
            </div>
          </div>

          <el-empty v-if="!history.items.length" description="当前节点没有历史记录" :image-size="84" />
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<script setup name="PurchaseWorkbench">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { getPurchaseWorkbenchNodeHistory, getPurchaseWorkbenchSummary, listPurchaseWorkbenchOverviewRows } from "@/api/purchase/workbench";

const router = useRouter();

const NODE_COLUMNS = [
  { code: "request", title: "采购申请" },
  { code: "split", title: "拆单分组" },
  { code: "decision", title: "采购决策" },
  { code: "pricing", title: "定价确认" },
  { code: "order", title: "采购订单" },
  { code: "delivery", title: "发货执行" },
  { code: "arrival", title: "到货确认" },
  { code: "inbound", title: "入库确认" },
  { code: "exception", title: "异常处理" },
];

const loading = ref(false);
const historyLoading = ref(false);
const summaryLoading = ref(false);
const keyword = ref("");
const rows = ref([]);
const history = ref(null);
const historyDrawerOpen = ref(false);
const summary = ref({
  metrics: [],
  enhancementItems: [],
});

function normalizeNode(item = {}) {
  return {
    code: item.code,
    title: item.title,
    statusType: item.statusType ?? item.status_type ?? "info",
    statusLabel: item.statusLabel ?? item.status_label ?? "未开始",
    historyCount: Number(item.historyCount ?? item.history_count ?? 0),
  };
}

function normalizeRow(item = {}) {
  const nodes = (item.nodes || []).map(node => normalizeNode(node));
  return {
    moldId: Number(item.moldId ?? item.mold_id ?? 0),
    moldNo: item.moldNo ?? item.mold_no ?? "",
    projectNo: item.projectNo ?? item.project_no ?? "",
    contractNo: item.contractNo ?? item.contract_no ?? "",
    nodes,
    nodeMap: Object.fromEntries(nodes.map(node => [node.code, node])),
  };
}

function normalizeHistoryItem(item = {}) {
  return {
    id: item.id,
    recordNo: item.recordNo ?? item.record_no ?? "",
    statusLabel: item.statusLabel ?? item.status_label ?? "",
    eventTime: item.eventTime ?? item.event_time,
    summary: item.summary ?? "",
    path: item.path,
    query: item.query || {},
  };
}

function normalizeHistory(source = {}) {
  return {
    moldId: Number(source.moldId ?? source.mold_id ?? 0),
    moldNo: source.moldNo ?? source.mold_no ?? "",
    nodeCode: source.nodeCode ?? source.node_code ?? "",
    nodeTitle: source.nodeTitle ?? source.node_title ?? "",
    currentStatusLabel: source.currentStatusLabel ?? source.current_status_label ?? "",
    historyCount: Number(source.historyCount ?? source.history_count ?? 0),
    items: (source.items || []).map(item => normalizeHistoryItem(item)),
  };
}

function normalizeMetric(item = {}) {
  return {
    code: item.code,
    title: item.title,
    count: Number(item.count || 0),
    description: item.description,
  };
}

function normalizeTodoItem(item = {}) {
  return {
    id: item.id,
    title: item.title,
    subtitle: item.subtitle,
    badge: item.badge,
    path: item.path,
    query: item.query || {},
  };
}

function normalizeSummary(source = {}) {
  const metrics = (source.metrics || []).map(item => normalizeMetric(item));
  const enhancementMetrics = metrics.filter(item => item.code === "open_enhancement");
  return {
    metrics: enhancementMetrics.length ? enhancementMetrics : metrics.slice(-1),
    enhancementItems: (source.enhancementItems || source.enhancement_items || []).map(item => normalizeTodoItem(item)),
  };
}

const filteredRows = computed(() => {
  const text = keyword.value.trim().toLowerCase();
  if (!text) {
    return rows.value;
  }
  return rows.value.filter(row =>
    [row.moldNo, row.projectNo, row.contractNo]
      .filter(Boolean)
      .some(value => String(value).toLowerCase().includes(text))
  );
});

const drawerTitle = computed(() =>
  history.value ? `${history.value.moldNo || "-"} · ${history.value.nodeTitle || "节点历史"}` : "节点历史"
);

function buttonType(statusType) {
  return ["primary", "success", "warning", "danger", "info"].includes(statusType) ? statusType : "info";
}

async function loadRows() {
  loading.value = true;
  try {
    const response = await listPurchaseWorkbenchOverviewRows();
    rows.value = (response.data || response || []).map(item => normalizeRow(item));
  } catch (error) {
    ElMessage.error(error?.message || "加载采购总览失败");
  } finally {
    loading.value = false;
  }
}

async function loadSummary() {
  summaryLoading.value = true;
  try {
    const response = await getPurchaseWorkbenchSummary();
    summary.value = normalizeSummary(response.data || response || {});
  } catch (error) {
    ElMessage.error(error?.message || "加载流程增强待办失败");
  } finally {
    summaryLoading.value = false;
  }
}

async function openHistory(row, nodeCode) {
  historyDrawerOpen.value = true;
  historyLoading.value = true;
  try {
    const response = await getPurchaseWorkbenchNodeHistory(row.moldId, nodeCode);
    history.value = normalizeHistory(response.data || response || {});
  } catch (error) {
    historyDrawerOpen.value = false;
    ElMessage.error(error?.message || "加载节点历史失败");
  } finally {
    historyLoading.value = false;
  }
}

function goToHistoryItem(item) {
  if (!item?.path) {
    return;
  }
  historyDrawerOpen.value = false;
  router.push({
    path: item.path,
    query: item.query || {},
  });
}

function openWorkbenchTodo(item) {
  if (!item?.path) {
    return;
  }
  router.push({
    path: item.path,
    query: item.query || {},
  });
}

function openMoldDetail(row) {
  router.push(`/system/mold-detail/index/${row.moldId}`);
}

loadRows();
loadSummary();
</script>

<style scoped>
.purchase-overview-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.overview-hero {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 28px;
  border-radius: 18px;
  border: 1px solid #e4e8f1;
  background: #fff;
}

.overview-eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #6b7280;
  text-transform: uppercase;
}

.overview-title {
  margin: 10px 0 12px;
  font-size: 30px;
  line-height: 1.1;
  color: #111827;
}

.overview-desc {
  margin: 0;
  max-width: 880px;
  color: #4b5563;
  line-height: 1.7;
}

.overview-actions {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.overview-search {
  width: 260px;
}

.overview-card {
  margin-top: 18px;
  padding: 20px;
  border-radius: 18px;
  border: 1px solid #e4e8f1;
  background: #fff;
}

.enhancement-panel {
  margin-top: 18px;
  padding: 20px;
  border-radius: 18px;
  border: 1px solid #e4e8f1;
  background: #fff;
}

.enhancement-panel__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.enhancement-panel__title {
  font-size: 18px;
  font-weight: 700;
  color: #111827;
}

.enhancement-panel__desc {
  margin-top: 6px;
  color: #6b7280;
}

.enhancement-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.enhancement-metric {
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid #e4e8f1;
  background: #f8fafc;
}

.enhancement-metric__title {
  color: #4b5563;
}

.enhancement-metric__count {
  margin-top: 8px;
  font-size: 28px;
  font-weight: 700;
  color: #111827;
}

.enhancement-metric__desc {
  margin-top: 6px;
  color: #6b7280;
  line-height: 1.5;
}

.enhancement-list {
  display: grid;
  gap: 10px;
  min-height: 82px;
}

.enhancement-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  width: 100%;
  padding: 14px 16px;
  border: 1px solid #e4e8f1;
  border-radius: 10px;
  background: #fff;
  color: inherit;
  text-align: left;
  cursor: pointer;
}

.enhancement-item:hover {
  border-color: #409eff;
  background: #f5f9ff;
}

.enhancement-item__main {
  display: grid;
  gap: 5px;
}

.enhancement-item__main strong {
  color: #111827;
}

.enhancement-item__main span {
  color: #6b7280;
}

.overview-card__header {
  margin-bottom: 14px;
}

.overview-card__title {
  font-size: 18px;
  font-weight: 700;
  color: #111827;
}

.overview-card__desc {
  margin-top: 6px;
  color: #6b7280;
}

.overview-table :deep(.el-table__cell) {
  padding-top: 12px;
  padding-bottom: 12px;
}

.node-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.node-cell__count {
  font-size: 12px;
  color: #6b7280;
}

.cell-primary {
  color: #111827;
  font-weight: 600;
}

.cell-secondary {
  margin-top: 4px;
  color: #6b7280;
  font-size: 12px;
}

.history-summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}

.summary-pill {
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid #e4e8f1;
  background: #f8fafc;
}

.summary-pill__label {
  display: block;
  font-size: 12px;
  color: #6b7280;
}

.summary-pill strong {
  display: block;
  margin-top: 8px;
  font-size: 18px;
  color: #111827;
}

.history-item {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 0;
  border-bottom: 1px solid #edf2f7;
}

.history-item__summary {
  margin-top: 6px;
  color: #4b5563;
  line-height: 1.6;
}

@media (max-width: 1200px) {
  .overview-hero,
  .overview-actions,
  .enhancement-panel__header {
    flex-direction: column;
  }

  .overview-search {
    width: 100%;
  }

  .history-summary {
    grid-template-columns: 1fr;
  }
}
</style>
