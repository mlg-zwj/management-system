<template>
  <div class="scheduling-context-nav">
    <div class="context-main">
      <div class="context-head">
        <span class="context-title">生产协同上下文</span>
        <span class="context-hint">
          {{ contextEntries.length ? '跨页面跳转会保留当前项目/模具/零件/工单/设备上下文' : '当前页面还没有选中业务对象，可先在任一页面选择后再联动跳转' }}
        </span>
      </div>

      <div class="context-tags">
        <a-tag v-for="entry in contextEntries" :key="entry.key" color="blue">
          {{ entry.label }}: {{ entry.value }}
        </a-tag>
        <span v-if="!contextEntries.length" class="context-empty">未携带上下文</span>
      </div>
    </div>

    <div class="context-actions">
      <a-space :size="6" wrap>
        <a-button
          v-for="item in visiblePages"
          :key="item.path"
          :type="route.path === item.path ? 'primary' : 'default'"
          size="small"
          @click="goTo(item.path)"
        >
          {{ item.label }}
        </a-button>
        <a-button
          v-if="contextEntries.length"
          size="small"
          danger
          ghost
          @click="clearContext"
        >
          清空上下文
        </a-button>
      </a-space>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { buildContextRoute, pickSchedulingContext, replaceRouteQuery } from '@/utils/schedulingContext'

const route = useRoute()
const router = useRouter()
const hiddenContextKeys = new Set(['work_id', 'tab', 'search', 'q', 'preplan_session'])

const contextLabels = {
  project: '项目',
  mold: '模具',
  part: '零件',
  order: '工单',
  resource: '设备',
  work_id: '工艺工单',
  tab: '页签',
}

const pageGroups = [
  { path: '/scheduling/cockpit/dashboard', label: '工作台' },
  { path: '/scheduling/cockpit/monitor', label: '运营看板' },
  { path: '/scheduling/ai/assistant', label: 'AI助手' },
  { path: '/scheduling/planning/smart', label: '预排产' },
  { path: '/scheduling/planning/order', label: '订单排程' },
  { path: '/scheduling/planning/gantt', label: '甘特计划' },
  { path: '/scheduling/planning/machine-schedule', label: '机台排程' },
  { path: '/scheduling/planning/project-trace', label: '项目进度' },
  { path: '/scheduling/planning/route-adjustment', label: '工艺调整' },
  { path: '/scheduling/planning/exception-center', label: '异常中心' },
  { path: '/scheduling/planning/urgent-order', label: '紧急插单' },
  { path: '/scheduling/production/device-runtime-status', label: '设备状态' },
  { path: '/scheduling/production/device-work-report', label: '设备报工' },
  { path: '/scheduling/resource/worker-coverage-config', label: '排班配置' },
  { path: '/scheduling/resource/equipment', label: '设备管理' },
  { path: '/scheduling/resource/tooling', label: '刀具中心' },
]

const context = computed(() => pickSchedulingContext(route.query))

const contextEntries = computed(() =>
  Object.entries(context.value)
    .filter(([key]) => !hiddenContextKeys.has(key))
    .map(([key, value]) => ({
      key,
      label: contextLabels[key] || key,
      value,
    }))
)

const visiblePages = computed(() => {
  const currentPath = route.path
  return pageGroups.filter((item) => item.path !== currentPath)
})

function goTo(path) {
  router.push(buildContextRoute(route, path))
}

function clearContext() {
  const nextQuery = {}
  Object.keys(context.value).forEach((key) => {
    nextQuery[key] = null
  })
  replaceRouteQuery(router, route, nextQuery)
}
</script>

<style lang="scss" scoped>
.scheduling-context-nav {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 14px;
  margin-bottom: 12px;
  border-radius: 12px;
  background: linear-gradient(135deg, #f7fbff 0%, #eef5ff 100%);
  border: 1px solid #d6e4ff;
}

.context-main {
  min-width: 0;
}

.context-head {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.context-title {
  font-size: 13px;
  font-weight: 600;
  color: #1d39c4;
}

.context-hint {
  font-size: 12px;
  color: #597ef7;
}

.context-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.context-empty {
  font-size: 12px;
  color: #8c8c8c;
}

.context-actions {
  display: flex;
  align-items: flex-start;
  justify-content: flex-end;
  min-width: 320px;
}

@media (max-width: 960px) {
  .scheduling-context-nav {
    flex-direction: column;
  }

  .context-actions {
    min-width: 0;
    justify-content: flex-start;
  }
}
</style>

