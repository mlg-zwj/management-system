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
          <div>
            <div class="eyebrow">{{ nodeTypeText }}</div>
            <h2>{{ detail.nodeInfo?.no || '请选择左侧节点' }}</h2>
            <p>{{ detail.nodeInfo?.name || detail.nodeInfo?.contractNo || '选择合同、项目、模具或零件后查看详情' }}</p>
          </div>
          <div class="summary-progress">
            <strong>{{ summary.progress || 0 }}%</strong>
            <span>完成率</span>
          </div>
        </section>

        <section class="metric-grid">
          <article v-for="item in metricItems" :key="item.key" class="metric-card">
            <span>{{ item.label }}</span>
            <strong :class="item.tone">{{ item.value }}</strong>
            <em>{{ item.desc }}</em>
          </article>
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
import { computed, defineComponent, h, onMounted, ref } from 'vue'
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
          h('span', { class: 'node-label' }, node.label || node.no || '--'),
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

const activeNodeKey = computed(() => activeNode.value?.key || '')
const summary = computed(() => detail.value.summary || {})
const flowNodes = computed(() => detail.value.flowNodes || [])
const children = computed(() => detail.value.children || [])
const actions = computed(() => detail.value.actions || [])
const workOrders = computed(() => detail.value.workOrders || [])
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

onMounted(() => {
  reload()
})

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

function goWorkOrder(row) {
  if (row?.id) {
    router.push(`/production/workOrder-execution/index/${row.id}`)
  }
}
</script>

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
.metric-card,
.flow-panel,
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
}

.drive-tree {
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
  grid-template-columns: 18px minmax(0, 1fr) auto auto;
  gap: 8px;
  align-items: center;
  width: 100%;
  min-height: 34px;
  padding: 7px 9px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: #163253;
  cursor: pointer;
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
  width: 18px;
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

.tree-list :deep(.node-label) {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 600;
}

.tree-list :deep(.node-progress),
.tree-list :deep(.node-count) {
  color: #6e86a3;
  font-size: 12px;
  white-space: nowrap;
}

.tree-list :deep(.node-count) {
  padding: 2px 6px;
  border-radius: 999px;
  background: #eef4fb;
}

.drive-detail {
  position: relative;
  display: grid;
  gap: 14px;
  min-width: 0;
}

.drive-detail.is-loading-detail .detail-summary,
.drive-detail.is-loading-detail .metric-grid,
.drive-detail.is-loading-detail .flow-panel,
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
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 18px;
}

.summary-progress {
  display: grid;
  place-items: center;
  width: 112px;
  height: 112px;
  border: 10px solid #edf5ff;
  border-radius: 999px;
}

.summary-progress strong {
  color: #2bb673;
  font-size: 26px;
}

.summary-progress span {
  color: #6e86a3;
  font-size: 12px;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
}

.metric-card {
  padding: 14px;
}

.metric-card span,
.metric-card em {
  display: block;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.metric-card strong {
  display: block;
  margin: 8px 0;
  font-size: 26px;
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

  .metric-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .content-grid {
    grid-template-columns: 1fr;
  }
}
</style>
