<template>
  <div class="purchase-view-page">
    <section class="hero">
      <div>
        <div class="hero__eyebrow">采购执行视图</div>
        <h1 class="hero__title">在途、到货、异常</h1>
        <p class="hero__desc">
          这里不做重操作，只集中看采购执行里最关键的三个轻量视图，再跳到对应页面继续处理。
        </p>
      </div>
      <div class="hero__actions">
        <el-button type="primary" icon="Refresh" :loading="loading" @click="loadPage">刷新</el-button>
      </div>
    </section>

    <section class="metric-strip">
      <article class="metric-card">
        <div class="metric-card__title">在途发货单</div>
        <div class="metric-card__count">{{ transitCount }}</div>
        <div class="metric-card__desc">仍在发货执行中，尚未走完到货确认。</div>
        <el-button link type="primary" @click="openTransit">进入到货确认</el-button>
      </article>
      <article class="metric-card">
        <div class="metric-card__title">待到货确认</div>
        <div class="metric-card__count">{{ arrivalCount }}</div>
        <div class="metric-card__desc">货已在途或部分到场，待确认最终到货数量。</div>
        <el-button link type="primary" @click="openArrival">进入到货确认</el-button>
      </article>
      <article class="metric-card">
        <div class="metric-card__title">异常单</div>
        <div class="metric-card__count">{{ exceptionCount }}</div>
        <div class="metric-card__desc">需继续跟进退回、破损、少货等异常记录。</div>
        <el-button link type="primary" @click="openException">进入异常处理</el-button>
      </article>
    </section>

    <section class="preview-grid">
      <article class="preview-card">
        <div class="preview-card__header">
          <div class="preview-card__title">在途发货预览</div>
        </div>
        <div v-if="transitRows.length" class="preview-list">
          <div v-for="item in transitRows" :key="item.id" class="preview-item">
            <div class="preview-item__title">{{ item.deliveryNo || "-" }}</div>
            <div class="preview-item__meta">{{ item.partnerName || "-" }} / {{ item.purchaseOrderNo || "-" }}</div>
          </div>
        </div>
        <el-empty v-else description="当前没有在途发货单" :image-size="72" />
      </article>

      <article class="preview-card">
        <div class="preview-card__header">
          <div class="preview-card__title">待到货确认预览</div>
        </div>
        <div v-if="arrivalRows.length" class="preview-list">
          <div v-for="item in arrivalRows" :key="item.id" class="preview-item">
            <div class="preview-item__title">{{ item.deliveryNo || "-" }}</div>
            <div class="preview-item__meta">{{ item.partnerName || "-" }} / 待确认 {{ item.pendingArrivalQty || 0 }}</div>
          </div>
        </div>
        <el-empty v-else description="当前没有待到货确认发货单" :image-size="72" />
      </article>

      <article class="preview-card">
        <div class="preview-card__header">
          <div class="preview-card__title">异常记录预览</div>
        </div>
        <div v-if="exceptionRows.length" class="preview-list">
          <div v-for="item in exceptionRows" :key="item.id" class="preview-item">
            <div class="preview-item__title">{{ item.materialName || "-" }}</div>
            <div class="preview-item__meta">{{ item.purchaseOrderNo || "-" }} / {{ item.exceptionType || "-" }}</div>
          </div>
        </div>
        <el-empty v-else description="当前没有异常记录" :image-size="72" />
      </article>
    </section>
  </div>
</template>

<script setup name="PurchaseOverview">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { getPurchaseOverviewSnapshot } from "@/api/purchase/overview";

const router = useRouter();

const loading = ref(false);
const transitShippingRows = ref([]);
const transitPartialRows = ref([]);
const arrivalPendingRows = ref([]);
const arrivalPartialRows = ref([]);
const exceptionRows = ref([]);
const transitTotals = ref({ shipping: 0, partial: 0 });
const arrivalTotals = ref({ pending: 0, partial: 0 });
const exceptionTotal = ref(0);

const transitRows = computed(() => [...transitShippingRows.value, ...transitPartialRows.value].slice(0, 5));
const arrivalRows = computed(() => [...arrivalPendingRows.value, ...arrivalPartialRows.value].slice(0, 5));
const transitCount = computed(() => Number(transitTotals.value.shipping || 0) + Number(transitTotals.value.partial || 0));
const arrivalCount = computed(() => Number(arrivalTotals.value.pending || 0) + Number(arrivalTotals.value.partial || 0));
const exceptionCount = computed(() => Number(exceptionTotal.value || 0));

function normalizeRow(source = {}) {
  return {
    id: Number(source.id || 0),
    deliveryNo: source.deliveryNo ?? source.delivery_no ?? "",
    purchaseOrderNo: source.purchaseOrderNo ?? source.purchase_order_no ?? "",
    partnerName: source.partnerName ?? source.partner_name ?? "",
    pendingArrivalQty: Number(source.pendingArrivalQty ?? source.pending_arrival_qty ?? 0),
    exceptionType: source.exceptionType ?? source.exception_type ?? "",
    materialName: source.materialName ?? source.material_name ?? "",
  };
}

async function loadPage() {
  loading.value = true;
  try {
    const snapshot = await getPurchaseOverviewSnapshot();
    transitShippingRows.value = (snapshot.shippingResponse?.rows || []).map(item => normalizeRow(item));
    transitPartialRows.value = (snapshot.partialDeliveryResponse?.rows || []).map(item => normalizeRow(item));
    arrivalPendingRows.value = (snapshot.pendingArrivalResponse?.rows || []).map(item => normalizeRow(item));
    arrivalPartialRows.value = (snapshot.partialArrivalResponse?.rows || []).map(item => normalizeRow(item));
    exceptionRows.value = (snapshot.exceptionResponse?.rows || []).map(item => normalizeRow(item));
    transitTotals.value = {
      shipping: snapshot.shippingResponse?.total || 0,
      partial: snapshot.partialDeliveryResponse?.total || 0,
    };
    arrivalTotals.value = {
      pending: snapshot.pendingArrivalResponse?.total || 0,
      partial: snapshot.partialArrivalResponse?.total || 0,
    };
    exceptionTotal.value = snapshot.exceptionResponse?.total || 0;
  } catch (error) {
    ElMessage.error(error?.message || "加载采购视图失败");
  } finally {
    loading.value = false;
  }
}

function openTransit() {
  router.push({ path: "/purchase/arrival-confirm/index", query: { focus: "arrival" } });
}

function openArrival() {
  router.push({ path: "/purchase/arrival-confirm/index" });
}

function openException() {
  router.push({ path: "/purchase/supplierDeliveryException" });
}

onMounted(loadPage);
</script>

<style scoped>
.purchase-view-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.hero,
.metric-card,
.preview-card {
  border: 1px solid #e4e8f1;
  border-radius: 18px;
  background: #fff;
}

.hero {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 28px;
}

.hero__eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #6b7280;
  text-transform: uppercase;
}

.hero__title {
  margin: 10px 0 12px;
  font-size: 30px;
  line-height: 1.1;
  color: #111827;
}

.hero__desc {
  margin: 0;
  max-width: 760px;
  color: #4b5563;
  line-height: 1.7;
}

.metric-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 18px;
}

.metric-card,
.preview-card {
  padding: 18px;
}

.metric-card__title,
.preview-card__title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.metric-card__count {
  margin-top: 10px;
  font-size: 30px;
  font-weight: 700;
  color: #2563eb;
}

.metric-card__desc {
  margin-top: 8px;
  color: #6b7280;
  line-height: 1.6;
  min-height: 48px;
}

.preview-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 18px;
}

.preview-list {
  margin-top: 12px;
}

.preview-item + .preview-item {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #edf2f7;
}

.preview-item__title {
  font-weight: 600;
  color: #111827;
}

.preview-item__meta {
  margin-top: 4px;
  color: #6b7280;
  font-size: 13px;
}

@media (max-width: 1200px) {
  .metric-strip,
  .preview-grid {
    grid-template-columns: 1fr;
  }

  .hero {
    flex-direction: column;
  }
}
</style>
