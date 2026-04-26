<template>
  <div class="purchase-workbench">
    <section class="hero-panel">
      <div>
        <div class="hero-eyebrow">采购管理</div>
        <h1 class="hero-title">采购工作台</h1>
        <p class="hero-desc">
          当前先做导航型工作台：统一汇总待拆单、待决策、待定价、待到货和异常待办，不改现有采购申请、采购订单、发货处理主流程。
        </p>
        <div class="hero-meta">
          <span>更新时间：{{ parseTime(summary.generatedAt, "{y}-{m}-{d} {h}:{i}:{s}") || "-" }}</span>
          <span>入口说明：工作台只做汇总与跳转，现有采购逻辑继续保留。</span>
        </div>
      </div>
      <div class="hero-actions">
        <el-button type="primary" icon="Refresh" :loading="loading" @click="loadSummary">刷新数据</el-button>
        <el-button plain icon="Document" @click="openTarget({ path: '/purchase/request', query: { focus: 'decision' } })">
          进入采购申请
        </el-button>
      </div>
    </section>

    <section class="metric-grid">
      <article v-for="metric in summary.metrics" :key="metric.code" class="metric-card" @click="openTarget(metric)">
        <div class="metric-card__header">
          <span class="metric-card__title">{{ metric.title }}</span>
          <span class="metric-card__link">查看</span>
        </div>
        <div class="metric-card__count">{{ metric.count }}</div>
        <div class="metric-card__desc">{{ metric.description || "-" }}</div>
      </article>
    </section>

    <section class="section-grid">
      <article v-for="section in sections" :key="section.key" class="todo-card">
        <div class="todo-card__header">
          <div>
            <div class="todo-card__title">{{ section.title }}</div>
            <div class="todo-card__desc">{{ section.description }}</div>
          </div>
          <el-button link type="primary" @click="openTarget(section.target)">查看全部</el-button>
        </div>

        <div v-if="section.items.length" class="todo-list">
          <button
            v-for="item in section.items"
            :key="item.id"
            type="button"
            class="todo-item"
            @click="openTarget(item)"
          >
            <div class="todo-item__main">
              <div class="todo-item__title">{{ item.title }}</div>
              <div class="todo-item__subtitle">{{ item.subtitle || "-" }}</div>
            </div>
            <div class="todo-item__side">
              <span class="todo-item__badge">{{ item.badge || "-" }}</span>
              <span class="todo-item__action">{{ item.actionLabel || "去处理" }}</span>
            </div>
          </button>
        </div>

        <el-empty v-else :description="section.emptyText" :image-size="80" />
      </article>
    </section>
  </div>
</template>

<script setup name="PurchaseWorkbench">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { getPurchaseWorkbenchSummary } from "@/api/purchase/workbench";

const router = useRouter();
const loading = ref(false);
const summary = ref({
  generatedAt: undefined,
  metrics: [],
  decisionItems: [],
  splitItems: [],
  pricingItems: [],
  arrivalItems: [],
  exceptionItems: [],
});

function normalizeTodoItem(item = {}) {
  return {
    id: item.id,
    title: item.title,
    subtitle: item.subtitle,
    badge: item.badge,
    path: item.path,
    query: item.query || {},
    actionLabel: item.actionLabel ?? item.action_label,
  };
}

function normalizeMetric(item = {}) {
  return {
    code: item.code,
    title: item.title,
    count: Number(item.count || 0),
    description: item.description,
    path: item.path,
    query: item.query || {},
  };
}

function normalizeSummary(source = {}) {
  return {
    generatedAt: source.generatedAt ?? source.generated_at,
    metrics: (source.metrics || []).map(item => normalizeMetric(item)),
    decisionItems: (source.decisionItems ?? source.decision_items ?? []).map(item => normalizeTodoItem(item)),
    splitItems: (source.splitItems ?? source.split_items ?? []).map(item => normalizeTodoItem(item)),
    pricingItems: (source.pricingItems ?? source.pricing_items ?? []).map(item => normalizeTodoItem(item)),
    arrivalItems: (source.arrivalItems ?? source.arrival_items ?? []).map(item => normalizeTodoItem(item)),
    exceptionItems: (source.exceptionItems ?? source.exception_items ?? []).map(item => normalizeTodoItem(item)),
  };
}

const sections = computed(() => [
  {
    key: "decision",
    title: "待供应商决策",
    description: "已审批采购申请里尚未确认最终供应商的明细。",
    items: summary.value.decisionItems,
    emptyText: "当前没有待决策采购明细",
    target: { path: "/purchase/request", query: { focus: "decision" } },
  },
  {
    key: "split",
    title: "待拆单",
    description: "已确认最终供应商、还有剩余可下单数量的明细。",
    items: summary.value.splitItems,
    emptyText: "当前没有待拆单采购明细",
    target: { path: "/purchase/request", query: { focus: "split" } },
  },
  {
    key: "pricing",
    title: "待定价确认",
    description: "当前先按已确认供应商但未补充定价来源的明细汇总。",
    items: summary.value.pricingItems,
    emptyText: "当前没有待定价确认明细",
    target: { path: "/purchase/request", query: { focus: "pricing" } },
  },
  {
    key: "arrival",
    title: "待到货确认",
    description: "供应商已发货、仍在途或部分处理中的发货单。",
    items: summary.value.arrivalItems,
    emptyText: "当前没有待到货确认发货单",
    target: { path: "/purchase/supplierDelivery", query: { focus: "arrival" } },
  },
  {
    key: "exception",
    title: "异常 / 退回待处理",
    description: "尚未关闭的发货异常、退回和异常登记。",
    items: summary.value.exceptionItems,
    emptyText: "当前没有异常待处理记录",
    target: { path: "/purchase/supplierDeliveryException", query: { focus: "exception" } },
  },
]);

function openTarget(target) {
  if (!target?.path) {
    return;
  }
  router.push({
    path: target.path,
    query: target.query || {},
  });
}

async function loadSummary() {
  loading.value = true;
  try {
    const response = await getPurchaseWorkbenchSummary();
    summary.value = normalizeSummary(response.data || response || {});
  } catch (error) {
    ElMessage.error(error?.message || "加载采购工作台失败");
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  loadSummary();
});
</script>

<style scoped>
.purchase-workbench {
  padding: 20px;
  background:
    radial-gradient(circle at top left, rgba(29, 78, 216, 0.08), transparent 32%),
    radial-gradient(circle at top right, rgba(14, 116, 144, 0.08), transparent 28%),
    linear-gradient(180deg, #f6f8fc 0%, #eef3f8 100%);
  min-height: calc(100vh - 84px);
}

.hero-panel {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  padding: 28px 32px;
  border-radius: 24px;
  background: linear-gradient(135deg, #0f172a 0%, #123b5a 55%, #0f766e 100%);
  color: #f8fafc;
  box-shadow: 0 18px 45px rgba(15, 23, 42, 0.18);
}

.hero-eyebrow {
  font-size: 12px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: rgba(226, 232, 240, 0.88);
}

.hero-title {
  margin: 10px 0 12px;
  font-size: 32px;
  line-height: 1.1;
  font-weight: 700;
}

.hero-desc {
  margin: 0;
  max-width: 760px;
  line-height: 1.7;
  color: rgba(226, 232, 240, 0.92);
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-top: 18px;
  font-size: 13px;
  color: rgba(191, 219, 254, 0.92);
}

.hero-actions {
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  gap: 12px;
  min-width: 180px;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 16px;
  margin-top: 20px;
}

.metric-card {
  padding: 20px 18px;
  border: 1px solid rgba(148, 163, 184, 0.18);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.metric-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 34px rgba(15, 23, 42, 0.12);
}

.metric-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.metric-card__title {
  font-size: 14px;
  font-weight: 600;
  color: #0f172a;
}

.metric-card__link {
  font-size: 12px;
  color: #2563eb;
}

.metric-card__count {
  margin-top: 12px;
  font-size: 34px;
  line-height: 1;
  font-weight: 700;
  color: #111827;
}

.metric-card__desc {
  margin-top: 10px;
  min-height: 40px;
  font-size: 13px;
  line-height: 1.5;
  color: #64748b;
}

.section-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-top: 22px;
}

.todo-card {
  padding: 20px;
  border: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 12px 34px rgba(15, 23, 42, 0.06);
}

.todo-card__header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 14px;
}

.todo-card__title {
  font-size: 18px;
  font-weight: 700;
  color: #0f172a;
}

.todo-card__desc {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.5;
  color: #64748b;
}

.todo-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.todo-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  width: 100%;
  padding: 14px 16px;
  border: 1px solid rgba(191, 219, 254, 0.7);
  border-radius: 16px;
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.18s ease, transform 0.18s ease;
}

.todo-item:hover {
  transform: translateY(-1px);
  border-color: rgba(37, 99, 235, 0.48);
}

.todo-item__main {
  min-width: 0;
}

.todo-item__title {
  font-size: 14px;
  font-weight: 600;
  color: #0f172a;
}

.todo-item__subtitle {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.5;
  color: #64748b;
  word-break: break-all;
}

.todo-item__side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
  white-space: nowrap;
}

.todo-item__badge {
  padding: 5px 10px;
  border-radius: 999px;
  background: #dbeafe;
  color: #1d4ed8;
  font-size: 12px;
  font-weight: 600;
}

.todo-item__action {
  font-size: 12px;
  color: #0f766e;
}

@media (max-width: 1400px) {
  .metric-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1080px) {
  .hero-panel,
  .section-grid {
    grid-template-columns: 1fr;
    display: grid;
  }

  .hero-actions {
    min-width: 0;
  }

  .metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .purchase-workbench {
    padding: 14px;
  }

  .hero-panel {
    padding: 20px;
  }

  .hero-title {
    font-size: 26px;
  }

  .metric-grid,
  .section-grid {
    grid-template-columns: 1fr;
  }

  .todo-item {
    flex-direction: column;
    align-items: flex-start;
  }

  .todo-item__side {
    align-items: flex-start;
  }
}
</style>
