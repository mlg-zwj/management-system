<template>
  <div class="drive-page">
    <section class="drive-head">
      <div>
        <div class="eyebrow">生产驾驶模式</div>
        <h1>合同追溯与生产执行驾驶页</h1>
        <p>按合同、项目、模具、零件逐层定位生产执行状态，第一阶段先完成级联树和节点基础详情。</p>
      </div>
      <div class="head-actions">
        <button type="button" @click="reload">刷新</button>
        <button type="button" @click="goVisualScreen">返回看板</button>
      </div>
    </section>

    <section class="drive-shell">
      <aside class="drive-tree">
        <div class="panel-title">
          <span>追溯结构</span>
          <strong>{{ treeSummary }}</strong>
        </div>
        <div v-if="loadingTree" class="empty-state">正在加载级联树...</div>
        <div v-else-if="!treeNodes.length" class="empty-state">暂无合同级联数据</div>
        <div v-else class="tree-list">
          <DriveTreeNode
            v-for="node in treeNodes"
            :key="node.key"
            :node="node"
            :active-key="activeNodeKey"
            @select="handleNodeSelect"
          />
        </div>
      </aside>

      <main :class="['drive-detail', { 'is-loading-detail': loadingDetail }]">
        <div v-if="loadingDetail" class="detail-loading">正在加载节点详情...</div>
        <section class="detail-summary">
          <div class="summary-info">
            <div class="eyebrow">{{ nodeTypeText }}</div>
            <h2>{{ detail.nodeInfo?.no || '请选择左侧节点' }}</h2>
            <p>{{ detail.nodeInfo?.name || detail.nodeInfo?.contractNo || '选择合同、项目、模具或零件后查看详情' }}</p>
          </div>
          <div class="summary-metrics">
            <article v-for="item in metricItems" :key="item.key" class="summary-metric-card">
              <span>{{ item.label }}</span>
              <strong :class="item.tone">{{ item.value }}</strong>
              <em>{{ item.desc }}</em>
            </article>
          </div>
          <div class="summary-progress">
            <el-progress :percentage="completionProgress" :width="150" type="dashboard" color="#409eff">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">总进度</span>
              </template>
            </el-progress>
            <div class="summary-progress-stats">
              <div>
                <strong>{{ summary.workOrderCount || 0 }}</strong>
                <span>工单数</span>
              </div>
              <div>
                <strong>{{ summary.completedCount || 0 }}</strong>
                <span>已完成</span>
              </div>
            </div>
          </div>
        </section>

        <section class="flow-panel">
          <div class="panel-title">
            <span>节点流转</span>
            <strong>当前范围</strong>
          </div>
          <div class="flow-line">
            <div v-for="item in flowNodes" :key="item.key" :class="['flow-node', item.status]">
              <i>{{ item.count }}</i>
              <span>{{ item.label }}</span>
            </div>
          </div>
        </section>

        <section class="visual-grid">
          <article class="progress-panel">
            <div class="panel-title">
              <span>{{ visualization.progressTitle || '节点进度' }}</span>
              <strong>{{ progressItems.length }} 项</strong>
            </div>
            <div v-if="!progressItems.length" class="empty-state">当前节点暂无进度分布</div>
            <div v-else class="progress-list">
              <button
                v-for="item in progressItems"
                :key="item.key"
                type="button"
                class="progress-row"
                @click="handleProgressItemClick(item)"
              >
                <div class="progress-main">
                  <strong>{{ item.label }}</strong>
                  <span>{{ item.name || typeName(item.type) }}</span>
                </div>
                <div class="progress-bar">
                  <i :class="`status-${item.status || 'pending'}`" :style="{ width: `${item.progress || 0}%` }"></i>
                </div>
                <div class="progress-meta">
                  <em>{{ item.progress || 0 }}%</em>
                  <span>{{ item.workOrderCount || 0 }} 单</span>
                </div>
              </button>
            </div>
          </article>

          <article class="status-panel">
            <div class="panel-title">
              <span>工单状态分布</span>
              <strong>{{ statusItems.length }} 类</strong>
            </div>
            <div v-if="!statusItems.length" class="empty-state">暂无状态数据</div>
            <div v-else class="status-list">
              <div v-for="item in statusItems" :key="item.status" class="status-row">
                <span>{{ item.label }}</span>
                <div class="status-track">
                  <i :style="{ width: `${item.percent || 0}%` }"></i>
                </div>
                <strong>{{ item.count }}</strong>
              </div>
            </div>
          </article>

          <article class="risk-summary-panel">
            <div class="panel-title">
              <span>风险分类统计</span>
              <strong>{{ riskTotal }} 项</strong>
            </div>
            <div class="risk-summary-list">
              <div v-for="item in riskSummaryItems" :key="item.riskType" class="risk-summary-row">
                <span>{{ item.label }}</span>
                <div class="risk-track">
                  <i :style="{ width: `${riskPercent(item.count)}%` }"></i>
                </div>
                <strong>{{ item.count || 0 }}</strong>
              </div>
            </div>
          </article>

          <article class="risk-list-panel">
            <div class="panel-title">
              <span>当前节点风险</span>
              <strong>{{ riskItems.length }} 条</strong>
            </div>
            <div v-if="!riskItems.length" class="empty-state">当前节点暂无风险工单</div>
            <template v-else>
              <button
                v-for="item in riskItems"
                :key="`${item.riskType}-${item.workOrderId}`"
                type="button"
                :class="['risk-item-row', item.level]"
                @click="goWorkOrder({ id: item.workOrderId })"
              >
                <div>
                  <strong>{{ item.orderNo }}</strong>
                  <span>{{ item.riskLabel }} / {{ item.reason }}</span>
                </div>
                <em>{{ item.moldNo || item.partNo || item.projectNo || '--' }}</em>
              </button>
            </template>
          </article>
        </section>

        <section class="content-grid">
          <article class="children-panel">
            <div class="panel-title">
              <span>下级节点</span>
              <strong>{{ children.length }} 项</strong>
            </div>
            <div v-if="!children.length" class="empty-state">当前节点暂无下级数据</div>
            <template v-else>
              <button
                v-for="item in children"
                :key="`${item.type}-${item.id || item.no}`"
                type="button"
                class="child-row"
                @click="handleNodeSelect(item)"
              >
                <div>
                  <strong>{{ item.label || item.no }}</strong>
                  <span>{{ item.name || typeName(item.type) }}</span>
                </div>
                <div class="child-progress">
                  <em>{{ item.progress || 0 }}%</em>
                  <span>{{ item.workOrderCount || 0 }} 单</span>
                </div>
              </button>
            </template>
          </article>

          <article class="actions-panel">
            <div class="panel-title">
              <span>处理入口</span>
              <strong>按节点推荐</strong>
            </div>
            <button
              v-for="item in actions"
              :key="item.label"
              type="button"
              class="action-row"
              @click="goAction(item)"
            >
              {{ item.label }}
            </button>
          </article>
        </section>

        <section class="work-order-panel">
          <div class="panel-title">
            <span>相关工单</span>
            <strong>{{ workOrders.length }} 条</strong>
          </div>
          <div class="work-order-table">
            <div class="table-head">
              <span>工单</span>
              <span>模具 / 零件</span>
              <span>工序</span>
              <span>状态</span>
              <span>进度</span>
            </div>
            <button
              v-for="item in workOrders"
              :key="item.id"
              type="button"
              class="table-row"
              @click="goWorkOrder(item)"
            >
              <span>{{ item.orderNo }}</span>
              <span>{{ item.moldNo || '--' }} / {{ item.partNo || '--' }}</span>
              <span>{{ item.operationName || '--' }}</span>
              <span>{{ item.statusLabel }}</span>
              <span>{{ item.progress || 0 }}%</span>
            </button>
            <div v-if="!workOrders.length" class="empty-state">当前节点暂无工单</div>
          </div>
        </section>
      </main>
    </section>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getProductionDriveCascadeTree, getProductionDriveNodeDetail } from '@/api/production/drive'

const router = useRouter()
const loadingTree = ref(false)
const loadingDetail = ref(false)
const treeNodes = ref([])
const activeNode = ref(null)
const detail = ref({})
const detailCache = new Map()
let detailRequestSeq = 0

const DriveTreeNode = defineComponent({
  name: 'DriveTreeNode',
  props: {
    node: { type: Object, required: true },
    activeKey: { type: String, default: '' }
  },
  emits: ['select'],
  setup(props, { emit }) {
    const expanded = ref(props.node.type === 'contract' || props.node.type === 'project')

    const renderNode = () => {
      const node = props.node
      const children = node.children || []
      const hasChildren = children.length > 0
      const active = props.activeKey === node.key
      const statusClass = getTreeNodeStatus(node)
      const toggleNode = (event) => {
        event.stopPropagation()
        if (hasChildren) {
          expanded.value = !expanded.value
        }
      }
      const button = h(
        'button',
        {
          class: ['tree-node-btn', active ? 'is-active' : '', `status-${statusClass}`],
          type: 'button',
          onClick: () => emit('select', node)
        },
        [
          h(
            'span',
            {
              class: ['node-toggle', hasChildren ? '' : 'is-placeholder', expanded.value ? 'is-open' : ''],
              onClick: toggleNode
            },
            hasChildren ? '›' : ''
          ),
          h('span', { class: ['node-main', node.type === 'part' ? 'is-part' : ''] }, [
            h('span', { class: 'node-label' }, node.label || node.no || '--'),
            node.type === 'part' && node.planQuantity
              ? h('span', { class: 'node-quantity' }, `${formatQuantity(node.planQuantity)}个`)
              : null,
            node.name ? h('span', { class: 'node-name' }, node.name) : null
          ]),
          h('span', { class: 'node-progress' }, `${node.progress || 0}%`),
          h('span', { class: 'node-count' }, `${node.workOrderCount || 0} 单`)
        ]
      )
      return h('div', { class: ['tree-item', hasChildren ? 'tree-branch' : 'tree-leaf'] }, [
        button,
        hasChildren && expanded.value
          ? h(
              'div',
              { class: 'tree-children' },
              children.map((child) =>
                h(DriveTreeNode, {
                  key: child.key,
                  node: child,
                  activeKey: props.activeKey,
                  onSelect: (value) => emit('select', value)
                })
              )
            )
          : null
      ])
    }
    return renderNode
  }
})

function getTreeNodeStatus(node = {}) {
  if (Number(node.abnormalCount || 0) > 0 || node.riskLevel === 'danger') return 'danger'
  if (Number(node.progress || 0) >= 100) return 'done'
  if (
    Number(node.inProgressCount || 0) > 0 ||
    Number(node.completedCount || 0) > 0 ||
    Number(node.progress || 0) > 0
  ) {
    return 'running'
  }
  return 'pending'
}

function formatQuantity(value) {
  const numberValue = Number(value || 0)
  if (!Number.isFinite(numberValue)) return '0'
  return Number.isInteger(numberValue) ? String(numberValue) : String(Number(numberValue.toFixed(3)))
}

const activeNodeKey = computed(() => activeNode.value?.key || '')
const summary = computed(() => detail.value.summary || {})
const completionProgress = computed(() => Math.max(0, Math.min(100, Number(summary.value.progress || 0))))
const flowNodes = computed(() => detail.value.flowNodes || [])
const children = computed(() => detail.value.children || [])
const actions = computed(() => detail.value.actions || [])
const workOrders = computed(() => detail.value.workOrders || [])
const visualization = computed(() => detail.value.visualization || {})
const progressItems = computed(() => visualization.value.progressItems || [])
const statusItems = computed(() => visualization.value.statusDistribution || [])
const riskSummaryItems = computed(() => detail.value.riskSummary || [])
const riskItems = computed(() => detail.value.riskItems || [])
const riskTotal = computed(() => riskSummaryItems.value.reduce((total, item) => total + Number(item.count || 0), 0))
const maxRiskCount = computed(() => Math.max(...riskSummaryItems.value.map((item) => Number(item.count || 0)), 1))
const nodeTypeText = computed(() => typeName(detail.value.nodeType || activeNode.value?.type))
const treeSummary = computed(() => `${treeNodes.value.length} 个合同节点`)
const metricItems = computed(() => [
  { key: 'total', label: '工单数', value: summary.value.workOrderCount || 0, desc: '当前节点范围', tone: 'blue' },
  { key: 'progress', label: '完成率', value: `${summary.value.progress || 0}%`, desc: '已完工 / 总工单', tone: 'green' },
  { key: 'running', label: '执行中', value: summary.value.inProgressCount || 0, desc: '现场正在执行', tone: 'blue' },
  { key: 'risk', label: '异常', value: summary.value.abnormalCount || 0, desc: '需人工处理', tone: 'red' },
  { key: 'schedule', label: '待排产', value: summary.value.pendingScheduleCount || 0, desc: '计划未确认', tone: 'amber' },
  { key: 'quality', label: '待质检', value: summary.value.pendingQualityCount || 0, desc: '质量放行队列', tone: 'amber' }
])

if (typeof document !== 'undefined') {
  setProductionDrivePageClass(true)
}

onMounted(() => {
  reload()
})

onBeforeUnmount(() => {
  setProductionDrivePageClass(false)
})

function setProductionDrivePageClass(enabled) {
  document.documentElement.classList.toggle('production-drive-page', enabled)
  document.body.classList.toggle('production-drive-page', enabled)
  document.querySelector('.app-main')?.classList.toggle('production-drive-app-main', enabled)
  document.documentElement.classList.remove('visual-screen-page', 'visual-screen-show-mode', 'visual-screen-drive-mode')
  document.body.classList.remove('visual-screen-page', 'visual-screen-show-mode', 'visual-screen-drive-mode')
  document.querySelector('.app-main')?.classList.remove(
    'visual-screen-app-main',
    'visual-screen-show-mode',
    'visual-screen-drive-mode'
  )
}

async function reload() {
  detailCache.clear()
  await loadTree()
  if (activeNode.value) {
    await loadDetail(activeNode.value)
  }
}

async function loadTree() {
  loadingTree.value = true
  try {
    const response = await getProductionDriveCascadeTree()
    const data = responseData(response)
    treeNodes.value = data.contracts || []
    if (!activeNode.value && treeNodes.value.length) {
      await handleNodeSelect(treeNodes.value[0])
    }
  } finally {
    loadingTree.value = false
  }
}

async function handleNodeSelect(node) {
  if (!node || (activeNode.value?.key === node.key && !loadingDetail.value)) return
  activeNode.value = node
  await loadDetail(node)
}

async function loadDetail(node) {
  if (!node) return
  const cacheKey = nodeKey(node)
  const cachedDetail = detailCache.get(cacheKey)
  if (cachedDetail) {
    detailRequestSeq += 1
    loadingDetail.value = false
    detail.value = cachedDetail
    return
  }
  const requestSeq = ++detailRequestSeq
  loadingDetail.value = true
  try {
    const response = await getProductionDriveNodeDetail({
      node_type: node.type,
      node_id: node.id || undefined,
      node_no: node.no || node.label || undefined
    })
    if (requestSeq !== detailRequestSeq || nodeKey(activeNode.value) !== cacheKey) return
    const nextDetail = responseData(response)
    detailCache.set(cacheKey, nextDetail)
    detail.value = nextDetail
  } finally {
    if (requestSeq === detailRequestSeq) {
      loadingDetail.value = false
    }
  }
}

function nodeKey(node) {
  return node?.key || `${node?.type || 'node'}:${node?.id || node?.no || node?.label || ''}`
}

function responseData(response) {
  return response?.data ?? response?.result ?? response ?? {}
}

function riskPercent(count) {
  return Math.round((Number(count || 0) / maxRiskCount.value) * 100)
}

function typeName(type) {
  const map = {
    contract: '合同',
    project: '项目',
    mold: '模具',
    part: '零件',
    work_order: '工单'
  }
  return map[type] || '节点'
}

function goVisualScreen() {
  if (router.hasRoute('ProductionVisualScreen')) {
    router.push({ name: 'ProductionVisualScreen' })
    return
  }
  router.push('/visualScreen/index')
}

function goAction(action) {
  router.push({ path: action.path || '/production/workOrder', query: action.query || {} })
}

function handleProgressItemClick(item) {
  if (!item) return
  if (item.type === 'work_order') {
    goWorkOrder({ id: String(item.key || '').replace('work_order:', '') })
    return
  }
  handleNodeSelect(item)
}

function goWorkOrder(row) {
  if (row?.id) {
    router.push(`/production/workOrder-execution/index/${row.id}`)
  }
}
</script>

<style>
html.production-drive-page,
body.production-drive-page {
  margin: 0 !important;
  padding: 0 !important;
  overflow: auto !important;
  background: #f5f7fb !important;
}

.app-main.production-drive-app-main {
  height: auto !important;
  min-height: calc(100vh - 84px) !important;
  padding-bottom: 0 !important;
  overflow: visible !important;
}
</style>

<style scoped>
.drive-page {
  min-height: calc(100vh - 84px);
  padding: 14px;
  background: #f5f7fb;
  color: #163253;
}

.drive-head,
.drive-shell,
.detail-summary,
.flow-panel,
.progress-panel,
.status-panel,
.risk-summary-panel,
.risk-list-panel,
.children-panel,
.actions-panel,
.work-order-panel {
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.drive-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  padding: 16px 18px;
  margin-bottom: 14px;
}

.eyebrow {
  color: #4a7df0;
  font-size: 12px;
}

h1,
h2,
p {
  margin: 0;
}

h1 {
  margin-top: 4px;
  font-size: 26px;
}

h2 {
  margin-top: 4px;
  font-size: 22px;
}

p {
  margin-top: 8px;
  color: #6e86a3;
}

.head-actions {
  display: flex;
  gap: 10px;
}

button {
  font: inherit;
}

.head-actions button,
.action-row {
  border: 1px solid #cfdced;
  border-radius: 10px;
  background: #fff;
  color: #163253;
  cursor: pointer;
}

.head-actions button {
  padding: 10px 14px;
}

.drive-shell {
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 14px;
  padding: 14px;
  align-items: start;
}

.drive-tree {
  width: 360px;
  max-width: 360px;
  box-sizing: border-box;
  min-height: 640px;
  padding: 14px;
  border-right: 1px solid #edf2f8;
  border-radius: 10px;
  background: #f8fbff;
  overflow: auto;
}

.panel-title {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.panel-title span {
  font-weight: 700;
}

.panel-title strong {
  color: #6e86a3;
  font-size: 12px;
  font-weight: 400;
}

.tree-list {
  display: grid;
  gap: 4px;
  padding: 4px 0;
}

.tree-list :deep(.tree-item) {
  min-width: 0;
}

.tree-list :deep(.tree-children) {
  display: grid;
  gap: 4px;
  margin: 4px 0 4px 13px;
  padding-left: 12px;
  border-left: 1px solid #d9e5f4;
}

.tree-list :deep(.tree-node-btn) {
  display: grid;
  grid-template-columns: 16px minmax(0, 1fr) auto auto;
  gap: 6px;
  align-items: center;
  width: 100%;
  height: 34px !important;
  min-height: 34px !important;
  max-height: 34px !important;
  padding: 0 9px !important;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: #163253;
  cursor: pointer;
  font-size: 13px !important;
  line-height: 1 !important;
  text-align: left;
  transition: border-color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease;
}

.tree-list :deep(.tree-node-btn:hover) {
  border-color: #cdddf0;
  background: #f7fbff;
}

.tree-list :deep(.tree-node-btn.is-active) {
  border-color: #9bc4fa;
  background: #edf5ff;
  box-shadow: inset 3px 0 0 #409eff;
}

.tree-list :deep(.tree-node-btn.status-pending) {
  border-color: #dbe5f2;
  background: #fff;
}

.tree-list :deep(.tree-node-btn.status-running) {
  border-color: #9bc4fa;
  background: #eef6ff;
}

.tree-list :deep(.tree-node-btn.status-running .node-count) {
  background: #dcecff;
  color: #2868b6;
}

.tree-list :deep(.tree-node-btn.status-danger) {
  border-color: #f3b4b4;
  background: #fff5f5;
}

.tree-list :deep(.tree-node-btn.status-danger .node-count) {
  background: #ffe3e3;
  color: #c94747;
}

.tree-list :deep(.tree-node-btn.status-done) {
  border-color: #a9e0c3;
  background: #ecfbf4;
}

.tree-list :deep(.tree-node-btn.status-done .node-count) {
  background: #d7f4e5;
  color: #178a52;
}

.tree-list :deep(.tree-node-btn.is-active.status-pending),
.tree-list :deep(.tree-node-btn.is-active.status-running) {
  border-color: #409eff;
  box-shadow: inset 3px 0 0 #409eff;
}

.tree-list :deep(.tree-node-btn.is-active.status-danger) {
  border-color: #f56c6c;
  box-shadow: inset 3px 0 0 #f56c6c;
}

.tree-list :deep(.tree-node-btn.is-active.status-done) {
  border-color: #2bb673;
  box-shadow: inset 3px 0 0 #2bb673;
}

.tree-list :deep(.node-toggle) {
  display: grid;
  place-items: center;
  width: 16px;
  height: 18px;
  color: #6e86a3;
  font-size: 18px;
  line-height: 1;
  transform: rotate(0deg);
  transition: transform 0.15s ease;
}

.tree-list :deep(.node-toggle.is-open) {
  transform: rotate(90deg);
}

.tree-list :deep(.node-toggle.is-placeholder) {
  visibility: hidden;
}

.tree-list :deep(.node-main) {
  display: flex;
  gap: 8px;
  align-items: center;
  min-width: 0;
}

.tree-list :deep(.node-main.is-part) {
  display: grid;
  grid-template-columns: 46px 28px minmax(0, 1fr);
  gap: 6px;
}

.tree-list :deep(.node-label) {
  flex: 0 0 auto;
  max-width: 55%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 600;
  line-height: 1 !important;
}

.tree-list :deep(.node-main.is-part .node-label) {
  max-width: none;
}

.tree-list :deep(.node-name) {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  color: #476585;
  font-size: 12px;
  line-height: 1 !important;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tree-list :deep(.node-quantity) {
  flex: 0 0 auto;
  color: #163253;
  font-size: 12px;
  line-height: 1 !important;
  white-space: nowrap;
}

.tree-list :deep(.node-progress),
.tree-list :deep(.node-count) {
  color: #6e86a3;
  font-size: 12px;
  line-height: 1 !important;
  white-space: nowrap;
}

.tree-list :deep(.node-count) {
  padding: 2px 6px;
  border-radius: 999px;
  background: #eef4fb;
  line-height: 18px !important;
}

.drive-detail {
  position: relative;
  display: grid;
  gap: 14px;
  min-width: 0;
}

.drive-detail.is-loading-detail .detail-summary,
.drive-detail.is-loading-detail .flow-panel,
.drive-detail.is-loading-detail .visual-grid,
.drive-detail.is-loading-detail .content-grid,
.drive-detail.is-loading-detail .work-order-panel {
  opacity: 0.68;
  pointer-events: none;
}

.detail-loading {
  position: absolute;
  top: 10px;
  right: 12px;
  z-index: 2;
  padding: 7px 10px;
  border: 1px solid #c9def8;
  border-radius: 8px;
  background: #edf5ff;
  color: #2868b6;
  font-size: 12px;
  box-shadow: 0 4px 12px rgba(40, 104, 182, 0.08);
}

.detail-summary {
  display: grid;
  grid-template-columns: minmax(180px, 0.7fr) minmax(420px, 1.6fr) 176px;
  gap: 16px;
  align-items: center;
  padding: 16px 18px;
}

.summary-info {
  min-width: 0;
}

.summary-progress {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 176px;
  min-height: 130px;
}

.summary-progress :deep(.percentage-value) {
  display: block;
  color: #163253;
  font-size: 24px;
  line-height: 1;
  font-weight: 700;
}

.summary-progress :deep(.percentage-label) {
  display: block;
  color: #6e86a3;
  font-size: 12px;
}

.summary-progress-stats {
  display: flex;
  justify-content: center;
  gap: 34px;
  margin-top: 2px;
}

.summary-progress-stats div {
  display: grid;
  justify-items: center;
}

.summary-progress-stats strong {
  color: #163253;
  font-size: 16px;
  line-height: 1.2;
}

.summary-progress-stats span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.summary-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.summary-metric-card {
  min-width: 0;
  padding: 10px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.summary-metric-card span,
.summary-metric-card em {
  display: block;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.summary-metric-card strong {
  display: block;
  margin: 5px 0;
  font-size: 22px;
  line-height: 1;
}

.blue {
  color: #409eff;
}

.green {
  color: #2bb673;
}

.amber {
  color: #e6a23c;
}

.red {
  color: #f56c6c;
}

.flow-panel,
.progress-panel,
.status-panel,
.risk-summary-panel,
.risk-list-panel,
.children-panel,
.actions-panel,
.work-order-panel {
  padding: 16px;
}

.flow-line {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}

.flow-node {
  position: relative;
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.flow-node i {
  display: block;
  color: #409eff;
  font-style: normal;
  font-size: 22px;
  font-weight: 700;
}

.flow-node span {
  color: #6e86a3;
  font-size: 12px;
}

.flow-node.done {
  background: #ecfbf4;
}

.flow-node.active {
  background: #fff6e8;
}

.visual-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(280px, 0.7fr);
  gap: 14px;
}

.progress-panel,
.risk-list-panel {
  min-width: 0;
}

.status-panel,
.risk-summary-panel {
  min-width: 0;
}

.progress-list,
.status-list,
.risk-summary-list {
  display: grid;
  gap: 10px;
}

.progress-row {
  display: grid;
  grid-template-columns: minmax(140px, 0.8fr) minmax(120px, 1fr) 76px;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.progress-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.progress-main strong,
.progress-main span,
.progress-meta em,
.progress-meta span {
  display: block;
}

.progress-main strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.progress-main span,
.progress-meta span {
  color: #6e86a3;
  font-size: 12px;
}

.progress-bar,
.status-track,
.risk-track {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef4fb;
}

.progress-bar i,
.status-track i,
.risk-track i {
  display: block;
  height: 100%;
  border-radius: inherit;
}

.progress-bar .status-pending {
  background: #dbe5f2;
}

.progress-bar .status-running,
.status-track i {
  background: #409eff;
}

.progress-bar .status-danger,
.risk-track i {
  background: #f56c6c;
}

.progress-bar .status-done {
  background: #2bb673;
}

.progress-meta {
  text-align: right;
}

.progress-meta em {
  color: #2bb673;
  font-style: normal;
  font-weight: 700;
}

.status-row,
.risk-summary-row {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr) 36px;
  gap: 10px;
  align-items: center;
}

.status-row span,
.risk-summary-row span {
  overflow: hidden;
  color: #476585;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-row strong,
.risk-summary-row strong {
  text-align: right;
}

.risk-list-panel {
  grid-column: 1 / -1;
}

.risk-item-row {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: center;
  width: 100%;
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.risk-item-row + .risk-item-row {
  margin-top: 8px;
}

.risk-item-row:hover {
  border-color: #f3b4b4;
  background: #fff8f8;
}

.risk-item-row.high {
  border-color: #f3b4b4;
}

.risk-item-row.medium {
  border-color: #f3dfbf;
}

.risk-item-row strong,
.risk-item-row span {
  display: block;
}

.risk-item-row span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.risk-item-row em {
  flex: 0 0 auto;
  color: #f56c6c;
  font-style: normal;
  font-size: 12px;
}

.content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 240px;
  gap: 14px;
}

.child-row,
.action-row,
.table-row {
  width: 100%;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.child-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 12px;
  margin-bottom: 8px;
}

.child-row strong,
.child-row span,
.child-progress em,
.child-progress span {
  display: block;
}

.child-row span,
.child-progress span {
  color: #6e86a3;
  font-size: 12px;
}

.child-progress {
  text-align: right;
}

.child-progress em {
  color: #2bb673;
  font-style: normal;
  font-weight: 700;
}

.action-row {
  padding: 12px;
  margin-bottom: 8px;
}

.work-order-table {
  display: grid;
  gap: 8px;
}

.table-head,
.table-row {
  display: grid;
  grid-template-columns: 1.2fr 1.4fr 1fr 0.7fr 0.6fr;
  gap: 12px;
  align-items: center;
}

.table-head {
  color: #6e86a3;
  font-size: 12px;
  padding: 0 12px;
}

.table-row {
  padding: 10px 12px;
}

.table-row:hover,
.child-row:hover,
.action-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.empty-state {
  padding: 16px;
  color: #6e86a3;
  text-align: center;
  border: 1px dashed #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

@media (max-width: 1280px) {
  .drive-shell {
    grid-template-columns: 1fr;
  }

  .detail-summary {
    grid-template-columns: 1fr;
  }

  .summary-metrics {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .content-grid {
    grid-template-columns: 1fr;
  }

  .visual-grid {
    grid-template-columns: 1fr;
  }
}
</style>
