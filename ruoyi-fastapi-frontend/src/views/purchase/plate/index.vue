<template>
  <div class="purchase-plate-redirect">
    <el-result icon="info" title="正在跳转统一物料采购页面" sub-title="钢料采购入口已并入统一物料采购，请稍候..." />
  </div>
</template>

<script setup name="PurchasePlateRedirect">
import { onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();

onMounted(async () => {
  await router.replace({
    path: "/purchase/request",
    query: {
      ...route.query,
      sourceMode: "plate",
      sourceType: "plate",
    },
  });
});
</script>

<style scoped>
.purchase-plate-redirect {
  min-height: calc(100vh - 140px);
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
