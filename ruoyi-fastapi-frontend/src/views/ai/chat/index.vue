<template>
  <div class="app-container ai-chat-redirect">
    <el-empty description="通用 AI Chat 已停用，正在进入采购 AI 会话" />
  </div>
</template>

<script setup>
import { onMounted } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();

onMounted(() => {
  router.replace({ path: "/ai/procurement-conversation" });
});
</script>

<style scoped>
.ai-chat-redirect {
  min-height: 360px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
