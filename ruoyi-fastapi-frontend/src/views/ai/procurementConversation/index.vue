<template>
  <div class="app-container caigou-agent-page">
    <section class="caigou-agent-shell">
      <header class="caigou-agent-toolbar">
        <div>
          <h2>采购 AI 会话</h2>
          <span>{{ caiGouUrl }}</span>
        </div>
        <div class="caigou-agent-actions">
          <el-button @click="reloadFrame">刷新</el-button>
          <el-button type="primary" @click="openStandalone">新窗口打开</el-button>
        </div>
      </header>
      <iframe
        ref="frameRef"
        :key="frameKey"
        :src="caiGouUrl"
        class="caigou-agent-frame"
        title="CAI_GOU 采购 AI 会话"
        @load="postErpTokenToFrame"
      />
    </section>
  </div>
</template>

<script setup name="AiProcurementConversation">
import { computed, nextTick, ref } from "vue";
import { getToken } from "@/utils/auth";

const frameKey = ref(0);
const frameRef = ref(null);
const reloadNonce = ref(Date.now());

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

const caiGouBaseUrl = resolveCaiGouBaseUrl();
const caiGouOrigin = computed(() => {
  try {
    return new URL(caiGouBaseUrl).origin;
  } catch (error) {
    return "*";
  }
});
const caiGouUrl = computed(() => {
  const url = new URL(`${caiGouBaseUrl}/chat`);
  url.searchParams.set("embedded", "erp");
  url.searchParams.set("_reload", String(reloadNonce.value));
  return url.toString();
});
const caiGouStandaloneUrl = computed(() => {
  const url = new URL(`${caiGouBaseUrl}/chat`);
  url.searchParams.set("embedded", "erp");
  const token = getToken();
  if (token) {
    url.searchParams.set("erpToken", token);
  }
  return url.toString();
});

async function reloadFrame() {
  frameKey.value += 1;
  reloadNonce.value = Date.now();
  await nextTick();
  postErpTokenToFrame();
}

function postErpTokenToFrame() {
  sendErpTokenToFrame();
  window.setTimeout(sendErpTokenToFrame, 300);
  window.setTimeout(sendErpTokenToFrame, 1000);
  window.setTimeout(sendErpTokenToFrame, 2000);
}

function sendErpTokenToFrame() {
  const token = getToken();
  const targetWindow = frameRef.value?.contentWindow;
  if (!token || !targetWindow) {
    return;
  }
  targetWindow.postMessage(
    {
      type: "caigou.erpToken",
      token,
    },
    caiGouOrigin.value,
  );
}

function openStandalone() {
  window.open(caiGouStandaloneUrl.value, "_blank", "noopener,noreferrer");
}
</script>

<style scoped>
.caigou-agent-page {
  position: absolute;
  inset: 0;
  display: flex;
  min-height: 0;
  padding: 10px;
  background: #f3f6fb;
  box-sizing: border-box;
}

:global(html.dark .caigou-agent-page) {
  background: #0f1117;
}

:global(.app-main:has(.caigou-agent-page)) {
  padding-bottom: 0 !important;
  overflow: hidden !important;
}

:global(.app-main:has(.caigou-agent-page) .copyright) {
  display: none !important;
}

.caigou-agent-shell {
  display: flex;
  flex: 1;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-bg-color);
  overflow: hidden;
}

.caigou-agent-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex: 0 0 auto;
  min-height: 58px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);
}

.caigou-agent-toolbar h2 {
  margin: 0;
  font-size: 16px;
  line-height: 1.3;
  color: var(--el-text-color-primary);
}

.caigou-agent-toolbar span {
  display: block;
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.caigou-agent-actions {
  display: flex;
  gap: 8px;
  flex: 0 0 auto;
}

.caigou-agent-frame {
  flex: 1;
  width: 100%;
  min-height: 0;
  border: 0;
  background: #fff;
}
</style>
