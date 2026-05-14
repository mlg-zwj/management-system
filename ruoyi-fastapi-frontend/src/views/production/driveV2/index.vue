<template>
  <div class="drive-v2-page">
    <section class="drive-v2-panel">
      <div class="drive-v2-head">
        <div>
          <div class="eyebrow">生产驾驶模式 V2</div>
          <h1>驾驶模式重写验证页</h1>
          <p>当前页面只验证顶部菜单栏与布局壳稳定性，不加载左侧菜单树和右侧详细内容。</p>
        </div>
        <div class="head-actions">
          <button type="button" @click="goVisualScreen">返回看板</button>
        </div>
      </div>
      <div class="drive-v2-body">
        <div class="empty-block">顶部菜单栏样式验证中</div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

function goVisualScreen() {
  if (router.hasRoute('ProductionVisualScreen')) {
    router.push({ name: 'ProductionVisualScreen' })
    return
  }
  if (router.hasRoute('ProductionVisualScreenV2')) {
    router.push({ name: 'ProductionVisualScreenV2' })
    return
  }
  router.push('/visualScreen/index')
}
</script>

<style scoped>
.drive-v2-page {
  min-height: 100%;
  padding: 20px;
  background: #f5f7fb;
  box-sizing: border-box;
}

.drive-v2-panel {
  min-height: calc(100vh - 124px);
  padding: 20px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.drive-v2-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.eyebrow {
  color: #4a7df0;
  font-size: 12px;
}

h1,
p {
  margin: 0;
}

h1 {
  margin-top: 4px;
  color: #163253;
  font-size: 24px;
  line-height: 1.3;
}

p {
  margin-top: 8px;
  color: #6e86a3;
}

.head-actions button {
  padding: 10px 14px;
  border: 1px solid #cfdced;
  border-radius: 10px;
  background: #fff;
  color: #163253;
  cursor: pointer;
}

.drive-v2-body {
  margin-top: 20px;
}

.empty-block {
  display: grid;
  place-items: center;
  min-height: 320px;
  border: 1px dashed #dbe5f2;
  border-radius: 12px;
  color: #6e86a3;
  background: #fbfdff;
}
</style>
