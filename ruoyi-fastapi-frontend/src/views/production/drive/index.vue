<template>
  <div class="drive-page">
    <section class="drive-head">
      <div class="drive-head-main">
        <div class="eyebrow">{{ nodeTypeText || '生产驾驶模式' }}</div>
        <div :class="['drive-title-row', { 'is-contract': isContractDetail }]">
          <h1>{{ headTitle }}</h1>
          <div v-if="isContractDetail" :class="['contract-date-tag', contractDeliveryDateTone]">{{ contractDeliveryDateText }}</div>
        </div>
        <p>{{ headSummaryText }}</p>
      </div>
      <div class="drive-head-side">
        <div v-if="headMetricItems.length" :class="isContractDetail ? 'contract-head-kpis' : 'head-insights'">
          <article
            v-for="item in headMetricItems"
            :key="item.key"
            :class="isContractDetail ? 'contract-kpi-card' : ['head-insight', item.tone]"
          >
            <span>{{ item.label }}</span>
            <strong :class="isContractDetail ? item.tone : ''">{{ item.value }}</strong>
            <em v-if="isContractDetail">{{ item.desc }}</em>
          </article>
        </div>
        <div class="head-actions">
          <button v-if="isContractDetail && contractDetailAvailable" type="button" @click="goContractDetail">合同详情</button>
          <button type="button" @click="reload">刷新</button>
          <button type="button" @click="goVisualScreen">返回看板</button>
        </div>
      </div>
    </section>

    <section class="drive-shell">
      <aside class="drive-tree">
        <div class="panel-title">
          <span>追溯结构</span>
          <strong>{{ driveTreeSummary }}</strong>
        </div>
        <div class="tree-scroll">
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
        </div>
      </aside>

      <main :class="['drive-detail', { 'is-loading-detail': loadingDetail }]">
        <div class="drive-detail-head">
          <span>节点详情</span>
          <strong>当前：{{ nodeTypeText }}</strong>
        </div>
        <div v-if="loadingDetail" class="detail-loading">正在加载节点详情...</div>
        <template v-if="isContractDetail">
          <section class="contract-board-grid">
            <article class="contract-project-panel">
              <div class="panel-title">
                <span>项目进度排行</span>
                <strong>{{ contractProjectItems.length }} 项</strong>
              </div>
              <div v-if="!contractProjectItems.length" class="empty-state">当前合同暂无项目数据</div>
              <div v-else class="contract-project-rank">
                <button
                  v-for="item in contractProjectItems"
                  :key="item.key"
                  type="button"
                  class="contract-project-row"
                  @click="handleContractProjectClick(item)"
                >
                  <div class="contract-project-info">
                    <strong>{{ item.label || item.no }}</strong>
                    <span>{{ item.name || '项目' }}</span>
                  </div>
                  <div class="contract-project-track">
                    <i :class="`status-${projectStatus(item)}`" :style="{ width: `${item.progress || 0}%` }"></i>
                  </div>
                  <div class="contract-project-meta">
                    <em>{{ item.progress || 0 }}%</em>
                    <span>{{ item.workOrderCount || 0 }} 单</span>
                  </div>
                </button>
              </div>
            </article>

            <article class="contract-stage-panel">
              <div class="panel-title">
                <span>项目状态分布</span>
                <strong>{{ contractStageItems.length }} 类</strong>
              </div>
              <div class="contract-stage-grid">
                <div v-for="item in contractStageItems" :key="item.key" :class="['contract-stage-card', `is-${item.tone}`]">
                  <span>{{ item.label }}</span>
                  <strong>{{ item.count }}</strong>
                  <em>{{ item.desc }}</em>
                </div>
              </div>
            </article>
          </section>

          <section class="contract-board-grid">
            <article class="contract-risk-panel">
              <div class="panel-title">
                <span>项目风险汇总</span>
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

            <article class="contract-delivery-panel">
              <div class="panel-title">
                <span>交付与后段风险</span>
                <strong>{{ contractDeliveryRisk.statusLabel || '待确认' }}</strong>
              </div>
              <div :class="['contract-delivery-card', `is-${contractDeliveryRisk.statusType || 'info'}`]">
                <strong>{{ contractDeliveryRisk.title || '交付风险' }}</strong>
                <p>{{ contractDeliveryRisk.summary || '当前合同暂无明确交付风险记录。' }}</p>
                <div v-if="contractDeliveryRisk.metrics?.length" class="contract-delivery-metrics">
                  <div v-for="item in contractDeliveryRisk.metrics" :key="item.label">
                    <strong>{{ item.value }}</strong>
                    <span>{{ item.label }}</span>
                  </div>
                </div>
              </div>
            </article>
          </section>

          <section class="contract-project-list-panel">
            <div class="panel-title">
              <span>项目清单</span>
              <strong>点击进入项目层</strong>
            </div>
            <div class="contract-project-table">
              <div class="contract-project-table-head">
                <span>项目</span>
                <span>状态</span>
                <span>工单</span>
                <span>风险</span>
              </div>
              <button
                v-for="item in contractProjectItems"
                :key="`table-${item.key}`"
                type="button"
                class="contract-project-table-row"
                @click="handleContractProjectClick(item)"
              >
                <span>
                  <strong>{{ item.label || item.no }}</strong>
                  <em>{{ item.name || '项目' }}</em>
                </span>
                <span>{{ projectStatusText(item) }}</span>
                <span>{{ item.workOrderCount || 0 }} 单</span>
                <span :class="Number(item.abnormalCount || 0) > 0 ? 'red' : 'green'">
                  {{ Number(item.abnormalCount || 0) > 0 ? `${item.abnormalCount} 异常` : '可控' }}
                </span>
              </button>
              <div v-if="!contractProjectItems.length" class="empty-state">当前合同暂无项目数据</div>
            </div>
          </section>
        </template>

        <template v-else>
        <section class="detail-summary">
          <div class="summary-info">
            <div class="eyebrow">{{ nodeTypeText }}</div>
            <h2>{{ detail.nodeInfo?.no || '请选择左侧节点' }}</h2>
            <p>{{ detail.nodeInfo?.name || detail.nodeInfo?.contractNo || '选择合同、项目、模具或零件后查看详情' }}</p>
            <div v-if="driveReadinessTags.length" class="summary-readiness">
              <span
                v-for="item in driveReadinessTags"
                :key="item.key"
                :class="['summary-readiness-tag', `is-${item.status || 'unknown'}`]"
              >
                {{ item.label }}：{{ item.value }}
              </span>
            </div>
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
          <article class="execution-panel">
            <div class="panel-title">
              <span>执行联动</span>
              <strong>{{ executionStage.label || '待启动' }}</strong>
            </div>
            <p class="execution-stage-text">{{ executionStage.description || '当前节点还没有进入执行联动阶段。' }}</p>
            <div v-if="executionCardItems.length" class="execution-card-grid">
              <button
                v-for="item in executionCardItems"
                :key="item.key"
                type="button"
                :class="['execution-card', `is-${item.statusType || 'info'}`, { 'is-clickable': !!item.action }]"
                @click="item.action ? goAction(item.action) : undefined"
              >
                <div class="execution-card-head">
                  <span>{{ item.title }}</span>
                  <strong>{{ item.statusLabel }}</strong>
                </div>
                <p class="execution-card-summary">{{ item.summary }}</p>
                <div v-if="item.metrics?.length" class="execution-card-metrics">
                  <div v-for="metric in item.metrics" :key="`${item.key}-${metric.label}`">
                    <strong>{{ metric.value }}</strong>
                    <span>{{ metric.label }}</span>
                  </div>
                </div>
              </button>
            </div>
            <div v-else class="empty-state">当前节点还没有执行联动数据</div>

            <div class="panel-title execution-records-title">
              <span>最新记录</span>
              <strong>{{ executionRecordItems.length }} 条</strong>
            </div>
            <div v-if="executionRecordItems.length" class="execution-record-list">
              <div
                v-for="item in executionRecordItems"
                :key="`${item.type}-${item.title}-${item.time}`"
                :class="['execution-record-item', `is-${item.statusType || 'info'}`]"
              >
                <div class="execution-record-head">
                  <span>{{ item.label }}</span>
                  <em>{{ formatRecordTime(item.time) }}</em>
                </div>
                <strong>{{ item.title }}</strong>
                <p>{{ item.summary }}</p>
              </div>
            </div>
            <div v-else class="empty-state">当前节点还没有执行记录</div>
          </article>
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
        </template>
      </main>
    </section>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, onActivated, onBeforeUnmount, onDeactivated, onMounted, ref } from 'vue'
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
    const expanded = ref(false)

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
      const handleSelect = () => {
        if (hasChildren) {
          expanded.value = true
        }
        emit('select', node)
      }
      const button = h(
        'button',
        {
          class: ['tree-node-btn', active ? 'is-active' : '', `status-${statusClass}`],
          type: 'button',
          onClick: handleSelect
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
          h('span', { class: 'node-progress' }, `${treeNodeProgress(node)}%`),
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
  if (hasReadinessShortage(node)) return 'shortage'
  if (Number(node.workOrderCount || 0) === 0) return 'pending'
  if (Number(node.progress || 0) >= 100 || node.partStatus === 'completed') return 'done'
  if (
    node.partStatus === 'machining' ||
    Number(node.inProgressCount || 0) > 0 ||
    Number(node.completedCount || 0) > 0 ||
    Number(node.progress || 0) > 0
  ) {
    return 'running'
  }
  return 'pending'
}

function treeNodeProgress(node = {}) {
  return Number(node.workOrderCount || 0) > 0 ? Number(node.progress || 0) : 0
}

function hasReadinessShortage(node = {}) {
  if (
    ['shortage', 'missing_bom', 'partial', 'blocked'].includes(node.materialStatus) ||
    node.ncProgramStatus === 'missing_program' ||
    node.partCompleteStatus === 'shortage'
  ) {
    return true
  }
  return (node.children || []).some((child) => hasReadinessShortage(child))
}

function ncBadgeStatus(status) {
  if (status === 'ready' || status === 'not_required') return 'ready'
  if (status === 'missing_program') return 'shortage'
  if (status === 'verifying') return 'running'
  return 'unknown'
}

function ncStatusLabel(status) {
  const map = {
    ready: 'NC齐',
    missing_program: '缺NC',
    not_required: '无NC',
    verifying: '校验中',
    unknown: '未校验'
  }
  return map[status] || ''
}

function materialStatusLabel(status) {
  return status === 'ready' ? '料齐' : status === 'shortage' ? '缺料' : ''
}

function ncReadinessText(info = {}) {
  const status = info.ncProgramStatus
  const label = info.ncProgramStatusLabel || ncStatusLabel(status)
  if (status === 'ready' || status === 'not_required') return '齐套'
  if (status === 'missing_program') {
    const missingNames = normalizeMissingNames(info.ncProgramMissingNames)
    return missingNames ? `缺 ${missingNames}` : label || '缺失'
  }
  return label || '--'
}

function materialReadinessText(info = {}, nodeType = '') {
  const status = info.materialStatus
  if (status === 'ready') return '齐套'
  if (status !== 'shortage') return info.materialStatusLabel || materialStatusLabel(status) || '--'
  if (nodeType === 'part') {
    const shortageCount = Number(info.shortageItemCount || 0)
    const shortageQuantity = formatQuantity(info.totalShortageQuantity || 0)
    return shortageCount > 0 ? `缺失 ${shortageCount} 项 / 缺口 ${shortageQuantity}` : '缺失'
  }
  return info.materialStatusLabel || '缺失'
}

function normalizeMissingNames(value) {
  if (!value) return ''
  if (Array.isArray(value)) return value.join('、')
  const text = String(value).trim()
  if (!text) return ''
  try {
    const parsed = JSON.parse(text)
    if (Array.isArray(parsed)) return parsed.join('、')
  } catch (error) {
    // Keep plain text from older snapshots.
  }
  return text.replace(/[\[\]"]/g, '').replace(/,\s*/g, '、')
}

function formatQuantity(value) {
  const numberValue = Number(value || 0)
  if (!Number.isFinite(numberValue)) return '0'
  return Number.isInteger(numberValue) ? String(numberValue) : String(Number(numberValue.toFixed(3)))
}

const activeNodeKey = computed(() => activeNode.value?.key || '')
const summary = computed(() => detail.value.summary || {})
const nodeInfo = computed(() => detail.value.nodeInfo || {})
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
const isContractDetail = computed(() => detail.value.nodeType === 'contract')
const contractProjectItems = computed(() =>
  children.value.filter((item) => item.type === 'project' || detail.value.nodeType === 'contract')
)
const contractRiskProjectCount = computed(() =>
  contractProjectItems.value.filter((item) => Number(item.abnormalCount || 0) > 0).length
)
const contractDetailId = computed(() => {
  const rawId = nodeInfo.value.id || activeNode.value?.id
  const normalized = Number(rawId)
  return Number.isFinite(normalized) && normalized > 0 ? normalized : ''
})
const contractDetailAvailable = computed(() => Boolean(contractDetailId.value))
const contractDeliveryRisk = computed(
  () => executionDetail.value.deliveryRisk || executionDetail.value.downstreamImpact || {}
)
const contractConclusionText = computed(() => {
  if (!isContractDetail.value) return ''
  const riskText =
    contractRiskProjectCount.value > 0 ? `${contractRiskProjectCount.value} 个项目存在风险` : '项目风险可控'
  const deliveryStatus = contractDeliveryRisk.value.statusLabel || ''
  const deliveryText = deliveryStatus === '风险可控' ? '交付暂无后段风险' : deliveryStatus || '交付风险待确认'
  return `当前合同包含 ${contractProjectItems.value.length} 个项目，${summary.value.workOrderCount || 0} 个工单，${riskText}，${deliveryText}。`
})
const contractDeliveryDateText = computed(() => {
  if (!isContractDetail.value) return ''
  const earliest = dateText(nodeInfo.value.earliestDeliveryDate)
  const latest = dateText(nodeInfo.value.latestDeliveryDate)
  const dateRange = earliest && latest ? `${earliest} 至 ${latest}` : latest || earliest
  if (!dateRange) return '交付日期：未维护'
  const daysText = latest ? `  ${deliveryRemainingText(nodeInfo.value.latestDeliveryDate)}` : ''
  return `交付日期：${dateRange}${daysText}`
})
const contractDeliveryDateTone = computed(() => {
  const latest = parseDateValue(nodeInfo.value.latestDeliveryDate)
  if (!latest || !Number(summary.value.workOrderCount || 0)) return 'is-normal'
  if (Number(summary.value.progress || 0) >= 100) return 'is-done'
  const days = daysUntil(latest)
  if (days < 0) return 'is-danger'
  if (days <= 7) return 'is-warning'
  return 'is-normal'
})
const contractMetricItems = computed(() => [
  { key: 'project', label: '项目数', value: contractProjectItems.value.length, desc: '合同项目组合', tone: 'blue' },
  { key: 'progress', label: '完成率', value: `${summary.value.progress || 0}%`, desc: '项目工单闭环', tone: 'green' },
  {
    key: 'riskProject',
    label: '风险项目',
    value: contractRiskProjectCount.value,
    desc: '存在异常或阻塞',
    tone: contractRiskProjectCount.value > 0 ? 'red' : 'green'
  },
  {
    key: 'delivery',
    label: '交付风险',
    value: contractDeliveryRisk.value.statusLabel === '风险可控' ? '暂无交付风险' : contractDeliveryRisk.value.statusLabel || '待确认',
    desc: contractDeliveryRisk.value.title || '后段交付',
    tone: contractDeliveryRisk.value.statusType || 'blue'
  }
])
const contractStageItems = computed(() => {
  const projects = contractProjectItems.value
  const countByStatus = (status) => projects.filter((item) => projectStatus(item) === status).length
  return [
    {
      key: 'blocked',
      label: '异常阻塞',
      count: countByStatus('danger'),
      desc: '需优先处理',
      tone: 'danger'
    },
    {
      key: 'running',
      label: '推进中',
      count: countByStatus('running'),
      desc: '现场或计划执行',
      tone: 'running'
    },
    {
      key: 'pending',
      label: '未开始',
      count: countByStatus('pending'),
      desc: '待启动或待确认',
      tone: 'pending'
    },
    {
      key: 'done',
      label: '已完成',
      count: countByStatus('done'),
      desc: '项目工单闭环',
      tone: 'done'
    }
  ]
})
const nodeTypeText = computed(() => typeName(detail.value.nodeType || activeNode.value?.type))
const headTitle = computed(() => {
  const no = detail.value.nodeInfo?.no || activeNode.value?.no || activeNode.value?.label
  const name = detail.value.nodeInfo?.name || activeNode.value?.name || detail.value.nodeInfo?.contractNo
  if (!no && !name) return '请选择左侧追溯节点'
  return [no, name].filter(Boolean).join('  ')
})
const headSummaryText = computed(() => {
  if (!detail.value.nodeType && !activeNode.value) return '选择合同、项目、模具或零件后查看当前节点聚合状态。'
  if (isContractDetail.value) return contractConclusionText.value
  const parts = [`当前${nodeTypeText.value}`]
  parts.push(`${summary.value.workOrderCount || 0} 个工单`)
  parts.push(`已完成 ${summary.value.completedCount || 0} 个`)
  if (Number(summary.value.abnormalCount || 0) > 0) {
    parts.push(`${summary.value.abnormalCount} 个异常需处理`)
  } else {
    parts.push('暂无异常')
  }
  const riskCard = executionDetail.value.deliveryRisk || executionDetail.value.downstreamImpact
  if (riskCard?.statusLabel) {
    parts.push(riskCard.statusLabel)
  } else if (driveReadinessTags.value.length) {
    parts.push(driveReadinessTags.value.map((item) => `${item.label}${item.value}`).join('，'))
  }
  return `${parts.join('，')}。`
})
const headMetricItems = computed(() => {
  if (isContractDetail.value) return contractMetricItems.value
  const items = [
    { key: 'progress', label: '完成率', value: `${summary.value.progress || 0}%`, tone: 'green' },
    { key: 'orders', label: '工单', value: summary.value.workOrderCount || 0, tone: 'blue' },
    { key: 'risk', label: '异常', value: summary.value.abnormalCount || 0, tone: Number(summary.value.abnormalCount || 0) > 0 ? 'red' : 'blue' }
  ]
  const riskCard = executionDetail.value.deliveryRisk || executionDetail.value.downstreamImpact
  if (riskCard?.statusLabel) {
    items.push({
      key: 'deliveryRisk',
      label: riskCard.title || '风险',
      value: riskCard.statusLabel,
      tone: riskCard.statusType || 'blue'
    })
  } else if (driveReadinessTags.value[0]) {
    const readiness = driveReadinessTags.value[0]
    items.push({
      key: readiness.key,
      label: readiness.label,
      value: readiness.value,
      tone: readiness.status === 'shortage' ? 'amber' : readiness.status === 'ready' ? 'green' : 'blue'
    })
  }
  return items.slice(0, 4)
})
const treeSummary = computed(() => `${treeNodes.value.length} 个合同节点`)
const readinessTags = computed(() => {
  const tags = []
  if (detail.value.nodeType === 'part' && nodeInfo.value.ncProgramStatus) {
    tags.push({
      key: 'nc',
      label: 'NC齐套',
      value: ncReadinessText(nodeInfo.value),
      status: ncBadgeStatus(nodeInfo.value.ncProgramStatus)
    })
  }
  if (['part', 'mold'].includes(detail.value.nodeType) && nodeInfo.value.materialStatus) {
    const materialDesc =
      detail.value.nodeType === 'part' && Number(nodeInfo.value.bomCount || 0) > 0
        ? `${nodeInfo.value.materialStatusLabel || materialStatusLabel(nodeInfo.value.materialStatus)} / 缺料${nodeInfo.value.shortageItemCount || 0}项`
        : nodeInfo.value.materialStatusLabel || materialStatusLabel(nodeInfo.value.materialStatus)
    tags.push({
      key: 'material',
      label: '物料齐套',
      value: materialDesc,
      status: nodeInfo.value.materialStatus
    })
  }
  if (detail.value.nodeType === 'mold' && nodeInfo.value.partCompleteStatus) {
    tags.push({
      key: 'partComplete',
      label: '零件齐套',
      value: nodeInfo.value.partCompleteStatusLabel || '',
      status: nodeInfo.value.partCompleteStatus
    })
  }
  return tags
})
const readinessDisplayTags = computed(() => {
  const tags = []
  if (detail.value.nodeType === 'part' && nodeInfo.value.ncProgramStatus) {
    tags.push({
      key: 'nc',
      label: 'NC状态',
      value: ncReadinessText(nodeInfo.value),
      status: ncBadgeStatus(nodeInfo.value.ncProgramStatus)
    })
  }
  if (['part', 'mold'].includes(detail.value.nodeType) && nodeInfo.value.materialStatus) {
    tags.push({
      key: 'material',
      label: '物料状态',
      value: materialReadinessText(nodeInfo.value, detail.value.nodeType),
      status: nodeInfo.value.materialStatus
    })
  }
  if (detail.value.nodeType === 'mold' && nodeInfo.value.partCompleteStatus) {
    tags.push({
      key: 'partComplete',
      label: '零件状态',
      value: nodeInfo.value.partCompleteStatusLabel || '',
      status: nodeInfo.value.partCompleteStatus
    })
  }
  return tags
})
const metricItems = computed(() => [
  { key: 'total', label: '工单数', value: summary.value.workOrderCount || 0, desc: '当前节点范围', tone: 'blue' },
  { key: 'running', label: '执行中', value: summary.value.inProgressCount || 0, desc: '现场正在执行', tone: 'blue' },
  { key: 'risk', label: '异常', value: summary.value.abnormalCount || 0, desc: '需人工处理', tone: 'red' },
  { key: 'schedule', label: '待排产', value: summary.value.pendingScheduleCount || 0, desc: '计划未确认', tone: 'amber' },
  { key: 'quality', label: '待质检', value: summary.value.pendingQualityCount || 0, desc: '质量放行队列', tone: 'amber' }
])

function parseMissingNameList(value) {
  if (!value) return []
  if (Array.isArray(value)) return value.map((item) => String(item).trim()).filter(Boolean)
  const text = String(value).trim()
  if (!text) return []
  try {
    const parsed = JSON.parse(text)
    if (Array.isArray(parsed)) return parsed.map((item) => String(item).trim()).filter(Boolean)
  } catch (error) {
    // Keep plain text fallback.
  }
  return text
    .replace(/[\[\]"]/g, '')
    .split(/\s*,\s*/)
    .map((item) => item.trim())
    .filter(Boolean)
}

function cleanupReadinessText(value) {
  return String(value || '')
    .replace(/^缺少NC程序[:：]?/i, '')
    .replace(/^NC状态[:：]?/i, '')
    .trim()
}

function collectNcFaces(text = '', target, pattern) {
  let match = pattern.exec(text)
  while (match) {
    target.add(match[1])
    match = pattern.exec(text)
  }
}

function collectNcFacesFromGroup(text = '', target, pattern) {
  let match = pattern.exec(text)
  while (match) {
    String(match[1] || '')
      .split(/[,，、\s]+/)
      .map((item) => item.trim().replace(/面$/, ''))
      .filter((item) => /^[A-F]$/.test(item))
      .forEach((face) => target.add(face))
    match = pattern.exec(text)
  }
}

function buildNcFaceSummary(info = {}) {
  const missingNameText = parseMissingNameList(info.ncProgramMissingNames).join('、').toUpperCase()
  const messageText = String(info.ncProgramCheckMessage || '').toUpperCase()
  const missingFaces = new Set()
  const readyFaces = new Set()
  collectNcFaces(missingNameText, missingFaces, /(?:^|[^A-Z0-9])([A-F])(?=\d{3,4}(?:-|$))/g)
  collectNcFaces(messageText, missingFaces, /([A-F])(?=\s*面\s*(?:不齐套|缺失|缺少))/g)
  collectNcFaces(messageText, readyFaces, /([A-F])(?=\s*面\s*齐套)/g)
  collectNcFacesFromGroup(messageText, readyFaces, /已匹配[（(]([A-F,，、\s面]+)[）)]/g)
  collectNcFacesFromGroup(messageText, missingFaces, /缺(?:失|少)[（(]([A-F,，、\s面]+)[）)]/g)
  const faces = Array.from(new Set([...readyFaces, ...missingFaces])).sort()
  if (!faces.length) return info.ncProgramStatus === 'missing_program' ? 'NC不齐套' : ''
  return faces.map((face) => `${face}面${missingFaces.has(face) ? '不齐套' : '齐套'}`).join('，')
}

function formatNcReadinessText(info = {}) {
  const status = info.ncProgramStatus
  const label = info.ncProgramStatusLabel || ncStatusLabel(status)
  if (status === 'ready' || status === 'not_required') return '齐套'
  if (status === 'missing_program') {
    const faceSummary = buildNcFaceSummary(info)
    if (faceSummary) return faceSummary
    return cleanupReadinessText(info.ncProgramCheckMessage || label) || 'NC不齐套'
  }
  return cleanupReadinessText(label) || '--'
}

function formatMaterialReadinessText(info = {}, nodeType = '') {
  if (info.materialStatusLabel) return info.materialStatusLabel
  const status = info.materialStatus
  if (status === 'ready') return '齐套'
  if (status !== 'shortage') {
    if (nodeType === 'part' && Number(info.bomCount || 0) <= 0) return '未配置BOM'
    return info.materialStatusLabel || materialStatusLabel(status) || '未确认'
  }
  if (nodeType === 'part') {
    const shortageCount = Number(info.shortageItemCount || 0)
    const shortageQuantity = formatQuantity(info.totalShortageQuantity || 0)
    return shortageCount > 0 ? `缺失 ${shortageCount} 项 / 缺口 ${shortageQuantity}` : '缺料'
  }
  return info.materialStatusLabel || '缺料'
}

function materialBadgeStatus(info = {}, nodeType = '') {
  if (['shortage', 'partial', 'blocked'].includes(info.materialStatus)) return 'shortage'
  if (info.materialStatus === 'ready') return 'ready'
  if (info.materialStatus === 'missing_bom') return 'unknown'
  if (nodeType === 'part' && Number(info.bomCount || 0) <= 0) return 'unknown'
  return 'unknown'
}

function partReadinessStatusLabel(status) {
  return status === 'ready' ? '齐套' : status === 'shortage' ? '未齐套' : ''
}

function formatRecordTime(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '--'
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false
  })
}

function parseDateValue(value) {
  if (!value) return null
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

function dateText(value) {
  const date = parseDateValue(value)
  if (!date) return ''
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function startOfDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate())
}

function daysUntil(value) {
  const target = value instanceof Date ? value : parseDateValue(value)
  if (!target) return 0
  return Math.ceil((startOfDay(target).getTime() - startOfDay(new Date()).getTime()) / 86400000)
}

function deliveryRemainingText(value) {
  const days = daysUntil(value)
  if (days > 0) return `距最晚交付 ${days} 天`
  if (days === 0) return '今日最晚交付'
  return `已超期 ${Math.abs(days)} 天`
}

function stageStatusLabel(status) {
  if (status === 'warning') return '待处理'
  if (status === 'primary') return '处理中'
  if (status === 'success') return '已齐套'
  return '待确认'
}

const executionDetail = computed(() => detail.value.execution || {})
const driveTreeSummary = computed(() => `${treeNodes.value.length} 个合同节点`)
const driveReadinessTags = computed(() => {
  const tags = []
  if (detail.value.nodeType === 'part' && nodeInfo.value.ncProgramStatus) {
    tags.push({
      key: 'nc',
      label: 'NC状态',
      value: formatNcReadinessText(nodeInfo.value),
      status: ncBadgeStatus(nodeInfo.value.ncProgramStatus)
    })
  }
  if (['part', 'mold'].includes(detail.value.nodeType)) {
    tags.push({
      key: 'material',
      label: '物料状态',
      value: formatMaterialReadinessText(nodeInfo.value, detail.value.nodeType),
      status: materialBadgeStatus(nodeInfo.value, detail.value.nodeType)
    })
  }
  if (detail.value.nodeType === 'mold' && nodeInfo.value.partCompleteStatus) {
    tags.push({
      key: 'partComplete',
      label: '零件状态',
      value: nodeInfo.value.partCompleteStatusLabel || partReadinessStatusLabel(nodeInfo.value.partCompleteStatus),
      status: nodeInfo.value.partCompleteStatus === 'ready' ? 'ready' : 'shortage'
    })
  }
  return tags
})
const executionStage = computed(() => executionDetail.value.currentStage || {})
const executionCardItems = computed(() => {
  const cards = []
  if (driveReadinessTags.value.length) {
    const status =
      driveReadinessTags.value.some((item) => item.status === 'shortage')
        ? 'warning'
        : driveReadinessTags.value.some((item) => item.status === 'running')
          ? 'primary'
          : 'success'
    cards.push({
      key: 'readiness',
      title: '齐套状态',
      statusLabel: stageStatusLabel(status),
      statusType: status,
      summary: driveReadinessTags.value.map((item) => `${item.label}：${item.value}`).join('；'),
      metrics: []
    })
  }
  ;['deliveryRisk', 'downstreamImpact', 'outsource', 'trial', 'delivery', 'materialIssue', 'reporting', 'procedure', 'abnormal'].forEach((key) => {
    const item = executionDetail.value[key]
    if (!item?.title) return
    cards.push({
      key,
      title: item.title,
      statusLabel: item.statusLabel || '--',
      statusType: item.statusType || 'info',
      summary: item.summary || '--',
      metrics: Array.isArray(item.metrics) ? item.metrics : [],
      action: item.action || null
    })
  })
  return cards
})
const executionRecordItems = computed(() => executionDetail.value.records || [])

if (typeof document !== 'undefined') {
  setProductionDrivePageClass(true)
}

onMounted(() => {
  setProductionDrivePageClass(true)
  reload()
})

onActivated(() => {
  setProductionDrivePageClass(true)
})

onDeactivated(() => {
  setProductionDrivePageClass(false)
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

function projectStatus(item = {}) {
  if (Number(item.abnormalCount || 0) > 0) return 'danger'
  if (Number(item.progress || 0) >= 100) return 'done'
  if (Number(item.progress || 0) > 0 || Number(item.inProgressCount || 0) > 0) return 'running'
  return 'pending'
}

function projectStatusText(item = {}) {
  const status = projectStatus(item)
  const map = {
    danger: '异常',
    done: '已完成',
    running: '推进中',
    pending: '未开始'
  }
  return map[status] || '待确认'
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
  document.documentElement.classList.add('production-visual-screen-page')
  document.body.classList.add('production-visual-screen-page')
  document.querySelector('.app-main')?.classList.add('production-visual-screen-app-main')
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

function handleContractProjectClick(item) {
  if (!item) return
  if (item.id) {
    router.push(`/system/project-detail/index/${item.id}`)
    return
  }
  handleNodeSelect(item)
}

function goContractDetail() {
  if (!contractDetailId.value) return
  router.push(`/system/contract-detail/index/${contractDetailId.value}`)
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
  overflow: hidden !important;
  background: #f5f7fb !important;
}

body.production-drive-page .copyright {
  display: none !important;
}

.app-main.production-drive-app-main:has(.copyright) {
  padding-bottom: 0 !important;
}

.app-main.production-drive-app-main {
  height: calc(100dvh - 50px) !important;
  min-height: 0 !important;
  overflow: hidden !important;
  padding-bottom: 0 !important;
}

.hasTagsView .app-main.production-drive-app-main {
  height: calc(100dvh - 84px) !important;
}
</style>

<style scoped>
.drive-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  box-sizing: border-box;
  padding: 12px;
  padding-bottom: 10px;
  overflow: hidden;
  background: #f5f7fb;
  color: #163253;
}

.drive-head,
.drive-tree,
.drive-detail,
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
  box-shadow: 0px 0px 0px rgba(15, 44, 82, 0.03);
}

.drive-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  flex: 0 0 auto;
  min-height: 84px;
  padding: 12px 12px;
  margin-bottom: 12px;
}

.drive-head-main {
  min-width: 0;
}

.drive-title-row {
  display: flex;
  gap: 12px;
  align-items: center;
  min-width: 0;
}

.drive-title-row h1 {
  flex: 1 1 auto;
  min-width: 0;
}

.drive-title-row.is-contract .contract-date-tag {
  flex: 0 0 auto;
  margin-top: 0;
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
  overflow: hidden;
  font-size: 22px;
  line-height: 1.25;
  text-overflow: ellipsis;
  white-space: nowrap;
}

h2 {
  margin-top: 4px;
  font-size: 22px;
}

p {
  margin-top: 8px;
  color: #6e86a3;
}

.drive-head-main p {
  display: -webkit-box;
  overflow: hidden;
  max-width: 760px;
  line-height: 1.45;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.drive-head-side {
  display: flex;
  gap: 14px;
  align-items: center;
  flex: 0 0 auto;
}

.head-insights {
  display: grid;
  grid-template-columns: repeat(4, minmax(82px, auto));
  gap: 8px;
  align-items: stretch;
}

.contract-head-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(160px, 1fr));
  gap: 10px;
  align-items: start;
}

.head-insight {
  min-width: 82px;
  max-width: 150px;
  padding: 8px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.head-insight span,
.head-insight strong {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.head-insight span {
  color: #6e86a3;
  font-size: 12px;
}

.head-insight strong {
  margin-top: 4px;
  color: #163253;
  font-size: 16px;
  line-height: 1.2;
}

.head-insight.green strong {
  color: #2bb673;
}

.head-insight.blue strong,
.head-insight.primary strong {
  color: #409eff;
}

.head-insight.amber strong,
.head-insight.warning strong {
  color: #e6a23c;
}

.head-insight.red strong,
.head-insight.danger strong {
  color: #f56c6c;
}

.head-actions {
  display: flex;
  gap: 10px;
  flex: 0 0 auto;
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
  gap: 12px;
  align-items: stretch;
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
}

.drive-tree {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  height: 100%;
  min-width: 0;
  min-height: 0;
  padding: 14px;
  overflow: hidden;
  background: #fff;
}

.tree-scroll {
  flex: 1 1 auto;
  min-height: 0;
  margin-right: -8px;
  padding-right: 7px;
  overflow: auto;
  scrollbar-color: #9fc5f3 #eef5fd;
  scrollbar-gutter: stable;
  scrollbar-width: thin;
}

.tree-scroll:hover,
.drive-detail:hover {
  scrollbar-color: #9fc5f3 #eef5fd;
}

.tree-scroll::-webkit-scrollbar,
.drive-detail::-webkit-scrollbar {
  width: 8px;
}

.tree-scroll::-webkit-scrollbar-track,
.drive-detail::-webkit-scrollbar-track {
  border-radius: 999px;
  background: #eef5fd;
}

.tree-scroll::-webkit-scrollbar-thumb,
.drive-detail::-webkit-scrollbar-thumb {
  border: 2px solid #eef5fd;
  border-radius: 999px;
  background: #9fc5f3;
}

.tree-scroll::-webkit-scrollbar-thumb:hover,
.drive-detail::-webkit-scrollbar-thumb:hover {
  border-color: #eef5fd;
  background: #9fc5f3;
}

.tree-scroll::-webkit-scrollbar-thumb:active,
.drive-detail::-webkit-scrollbar-thumb:active {
  border-color: #eef5fd;
  background: #9fc5f3;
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
  padding: 0 0 16px;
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

.tree-list :deep(.tree-node-btn.status-shortage) {
  border-color: #f3c27a;
  background: #fff8ec;
}

.tree-list :deep(.tree-node-btn.status-shortage .node-count) {
  background: #ffe8bf;
  color: #b46a00;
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

.tree-list :deep(.tree-node-btn.is-active.status-running) {
  border-color: #409eff;
  box-shadow: inset 3px 0 0 #409eff;
}

.tree-list :deep(.tree-node-btn.is-active.status-shortage) {
  border-color: #e6a23c;
  background: #fff4df;
  box-shadow: inset 3px 0 0 #e6a23c;
}

.tree-list :deep(.tree-node-btn.is-active.status-pending) {
  border-color: #cfdced;
  background: #fff;
  box-shadow: inset 3px 0 0 #dbe5f2;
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
  height: 100%;
  min-width: 0;
  min-height: 0;
  align-content: start;
  padding: 14px;
  overflow: auto;
  background: #fff;
  scrollbar-color: #9fc5f3 #eef5fd;
  scrollbar-gutter: auto;
  scrollbar-width: thin;
}

.drive-detail {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

.drive-detail::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.drive-detail-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  min-width: 0;
}

.drive-detail-head span {
  color: #163253;
  font-weight: 700;
}

.drive-detail-head strong {
  color: #6e86a3;
  font-size: 12px;
  font-weight: 400;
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

.contract-hero {
  display: grid;
  grid-template-columns: minmax(280px, 0.9fr) minmax(520px, 1.6fr);
  gap: 16px;
  align-items: start;
  padding: 16px 18px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
}

.contract-hero-main {
  min-width: 0;
  align-self: center;
}

.contract-hero-main h2 {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-date-tag {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  min-height: 28px;
  padding: 5px 10px;
  margin-top: 8px;
  border: 1px solid #bfd9fb;
  border-radius: 8px;
  background: #f6faff;
  color: #2868b6;
  font-size: 13px;
  line-height: 1.3;
}

.contract-date-tag.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
  color: #b46a00;
}

.contract-date-tag.is-danger {
  border-color: #f3b4b4;
  background: #fff5f5;
  color: #c94747;
}

.contract-date-tag.is-done {
  border-color: #a9e0c3;
  background: #f0fbf5;
  color: #178a52;
}

.contract-kpi-grid,
.contract-stage-grid {
  display: grid;
  gap: 10px;
}

.contract-kpi-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  align-self: start;
  align-items: start;
}

.contract-kpi-card,
.contract-stage-card {
  min-width: 0;
  padding: 8px 12px 7px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.contract-kpi-card span,
.contract-kpi-card em,
.contract-stage-card span,
.contract-stage-card em {
  display: block;
  overflow: hidden;
  color: #6e86a3;
  font-size: 12px;
  font-style: normal;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-kpi-card strong,
.contract-stage-card strong {
  display: block;
  overflow: hidden;
  margin: 3px 0;
  font-size: 22px;
  line-height: 1;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-kpi-card {
  min-height: 76px;
}

.contract-kpi-card em {
  margin-top: 2px;
}

.contract-board-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(320px, 0.75fr);
  gap: 14px;
}

.contract-project-panel,
.contract-stage-panel,
.contract-risk-panel,
.contract-delivery-panel,
.contract-project-list-panel {
  padding: 16px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.contract-project-rank,
.contract-project-table {
  display: grid;
  gap: 8px;
}

.contract-project-row {
  display: grid;
  grid-template-columns: minmax(130px, 0.9fr) minmax(180px, 1.4fr) 76px;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.contract-project-row:hover,
.contract-project-table-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.contract-project-info,
.contract-project-meta {
  min-width: 0;
}

.contract-project-info strong,
.contract-project-info span,
.contract-project-meta em,
.contract-project-meta span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-project-info strong {
  color: #163253;
  font-size: 14px;
}

.contract-project-info span,
.contract-project-meta span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.contract-project-track {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #edf3fb;
}

.contract-project-track i {
  display: block;
  height: 100%;
  min-width: 4px;
  border-radius: inherit;
  background: #409eff;
}

.contract-project-track .status-danger {
  background: #f56c6c;
}

.contract-project-track .status-running {
  background: #409eff;
}

.contract-project-track .status-done {
  background: #2bb673;
}

.contract-project-track .status-pending {
  background: #cfdced;
}

.contract-project-meta {
  text-align: right;
}

.contract-project-meta em {
  color: #163253;
  font-style: normal;
  font-weight: 700;
}

.contract-stage-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.contract-stage-card.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.contract-stage-card.is-running {
  border-color: #bfd9fb;
  background: #f6faff;
}

.contract-stage-card.is-pending {
  border-color: #dbe5f2;
  background: #fbfdff;
}

.contract-stage-card.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.contract-delivery-card {
  min-height: 126px;
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.contract-delivery-card.is-danger,
.contract-delivery-card.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.contract-delivery-card.is-success {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.contract-delivery-card strong,
.contract-delivery-metrics strong {
  color: #163253;
}

.contract-delivery-card p {
  margin-top: 8px;
  color: #476585;
  font-size: 13px;
  line-height: 1.6;
}

.contract-delivery-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}

.contract-delivery-metrics div {
  padding: 8px;
  border-radius: 8px;
  background: #fff;
}

.contract-delivery-metrics strong,
.contract-delivery-metrics span {
  display: block;
}

.contract-delivery-metrics span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.contract-project-table-head,
.contract-project-table-row {
  display: grid;
  grid-template-columns: minmax(220px, 1.8fr) 0.7fr 0.7fr 0.9fr;
  gap: 12px;
  align-items: center;
}

.contract-project-table-head {
  padding: 0 12px 4px;
  color: #6e86a3;
  font-size: 12px;
}

.contract-project-table-row {
  width: 100%;
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  color: #163253;
  cursor: pointer;
  text-align: left;
}

.contract-project-table-row strong,
.contract-project-table-row em {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-project-table-row em {
  margin-top: 4px;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.summary-info {
  min-width: 0;
}

.summary-readiness {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.summary-readiness-tag {
  max-width: 100%;
  padding: 5px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #f8fbff;
  color: #476585;
  font-size: 12px;
  line-height: 1.6;
}

.summary-readiness-tag.is-ready {
  border-color: #a9d8bb;
  background: #f0fbf5;
  color: #178a52;
}

.summary-readiness-tag.is-shortage {
  border-color: #f3c27a;
  background: #fff8ec;
  color: #b46a00;
}

.summary-readiness-tag.is-running {
  border-color: #9bc4fa;
  background: #eef6ff;
  color: #2868b6;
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
.execution-panel,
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
.risk-list-panel,
.execution-panel {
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

.execution-panel {
  grid-column: 1 / 2;
}

.actions-panel {
  grid-column: 2 / 3;
  grid-row: 1 / 2;
}

.children-panel {
  grid-column: 1 / -1;
}

.execution-stage-text {
  margin: 2px 0 14px;
  color: #476585;
  font-size: 13px;
  line-height: 1.6;
}

.execution-card-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.execution-card {
  display: block;
  width: 100%;
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  text-align: left;
  appearance: none;
  -webkit-appearance: none;
}

.execution-card.is-clickable {
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.execution-card.is-clickable:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 18px rgba(22, 50, 83, 0.08);
}

.execution-card.is-success {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.execution-card.is-primary {
  border-color: #bfd9fb;
  background: #f6faff;
}

.execution-card.is-warning {
  border-color: #f3d39d;
  background: #fff9ef;
}

.execution-card.is-danger {
  border-color: #f1b7b7;
  background: #fff7f7;
}

.execution-card-head,
.execution-record-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.execution-card-head span,
.execution-record-head span,
.execution-record-head em {
  color: #6e86a3;
  font-size: 12px;
  font-style: normal;
}

.execution-card-head strong {
  color: #163253;
  font-size: 13px;
}

.execution-card-summary,
.execution-record-item p {
  margin: 8px 0 0;
  color: #476585;
  font-size: 13px;
  line-height: 1.6;
}

.execution-card-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}

.execution-card-metrics div {
  padding: 8px 10px;
  border-radius: 8px;
  background: #f7fbff;
}

.execution-card-metrics strong,
.execution-card-metrics span,
.execution-record-item strong {
  display: block;
}

.execution-card-metrics strong,
.execution-record-item strong {
  color: #163253;
  font-size: 14px;
}

.execution-card-metrics span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.execution-records-title {
  margin-top: 16px;
}

.execution-record-list {
  display: grid;
  gap: 8px;
}

.execution-record-item {
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
}

.execution-record-item.is-primary {
  border-color: #bfd9fb;
}

.execution-record-item.is-warning {
  border-color: #f3d39d;
}

.execution-record-item.is-danger {
  border-color: #f1b7b7;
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
    grid-template-columns: 320px minmax(760px, 1fr);
    overflow-x: auto;
  }

  .detail-summary {
    grid-template-columns: 1fr;
  }

  .drive-head {
    align-items: flex-start;
  }

  .drive-head-side {
    flex-direction: column;
    align-items: flex-end;
  }

  .head-insights {
    grid-template-columns: repeat(2, minmax(82px, auto));
  }

  .summary-metrics {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .content-grid {
    grid-template-columns: 1fr;
  }

  .execution-panel,
  .actions-panel,
  .children-panel {
    grid-column: auto;
    grid-row: auto;
  }

  .visual-grid {
    grid-template-columns: 1fr;
  }

  .execution-card-grid {
    grid-template-columns: 1fr;
  }
}
</style>
