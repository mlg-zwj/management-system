<template>
  <div class="supplier-delivery-redirect">
    <el-result icon="info" title="发货处理入口已停用" sub-title="普通采购请统一从到货确认页处理到货与异常，当前正在为你跳转。">
      <template #extra>
        <el-button type="primary" @click="goArrival">前往到货确认</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup name="PurchaseSupplierDeliveryRedirect">
import { onMounted } from "vue";
import { ElMessage } from "element-plus";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();

function buildArrivalQuery() {
  const nextQuery = {};
  if (route.query.deliveryId) {
    nextQuery.deliveryId = String(route.query.deliveryId);
  }
  if (route.query.deliveryNo) {
    nextQuery.deliveryNo = String(route.query.deliveryNo);
  }
  nextQuery.focus = "arrival";
  return nextQuery;
}

function goArrival() {
  router.replace({
    path: "/purchase/arrival-confirm/index",
    query: buildArrivalQuery(),
  });
}

onMounted(() => {
  ElMessage.info("发货处理页已停用，请在到货确认页继续处理。");
  goArrival();
});
</script>

<style scoped>
.supplier-delivery-redirect {
  min-height: calc(100vh - 84px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}
</style>
