<template>
  <div class="project-trace-page">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">项目进度</h2>
          <a-tag color="blue">{{ projectCount }} 个项目</a-tag>
        </div>
        <div class="toolbar-right">
          <a-input-search
            v-model:value="searchText"
            placeholder="搜索项目/模具/已加载零件"
            style="width: 260px"
            allow-clear
          />
          <a-button :loading="loading" @click="fetchData">
            <template #icon><ReloadOutlined /></template>
          </a-button>
        </div>
      </div>
    </a-card>

    <a-row :gutter="12" style="margin-top: 12px">
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="需求订单" :value="stats.demands" :value-style="{ color: '#1677ff' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="生产订单" :value="stats.orders" :value-style="{ color: '#722ed1' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="已完成工序" :value="stats.completed" :value-style="{ color: '#52c41a' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="整体进度" :value-style="{ color: '#1677ff' }">
            <template #formatter>
              <a-progress type="circle" :percent="stats.progress" :size="48" />
            </template>
          </a-statistic>
        </a-card>
      </a-col>
    </a-row>

    <a-row :gutter="12" style="margin-top: 12px">
      <a-col :span="10">
        <a-card :bordered="false" title="追溯结构" class="tree-card" :loading="loading">
          <a-tree
            v-if="filteredTreeData.length"
            :tree-data="filteredTreeData"
            :selected-keys="selectedKeys"
            :expanded-keys="expandedKeys"
            :load-data="handleLoadData"
            show-line
            @expand="handleExpand"
            @select="onTreeSelect"
          >
            <template #title="{ title, progress, status, level }">
              <span class="tree-node">
                <a-tag :color="levelColors[level]" size="small" class="level-tag">
                  {{ levelLabels[level] }}
                </a-tag>
                <span class="node-title">{{ title }}</span>
                <a-progress
                  v-if="progress !== null && progress !== undefined"
                  :percent="progress"
                  size="small"
                  style="width: 84px; margin-left: 8px"
                  :status="progress >= 100 ? 'success' : 'active'"
                />
                <a-tag v-if="status" :color="statusColor(status)" size="small" style="margin-left: 4px">
                  {{ statusLabel(status) }}
                </a-tag>
              </span>
            </template>
          </a-tree>
          <a-empty v-else description="暂无追溯数据" />
        </a-card>
      </a-col>

      <a-col :span="14">
        <a-card :bordered="false" :title="detailTitle" class="detail-card">
          <template v-if="currentNode">
            <a-descriptions :column="2" bordered size="small">
              <a-descriptions-item
                v-for="(val, key) in selectedDetail"
                :key="key"
                :label="fieldLabel(key)"
              >
                <template v-if="key === 'status'">
                  <a-tag :color="statusColor(val)">{{ statusLabel(val) }}</a-tag>
                </template>
                <template v-else-if="key.includes('date') || key === 'due'">
                  {{ formatDate(val) }}
                </template>
                <template v-else-if="key.includes('progress')">
                  {{ val }}%
                </template>
                <template v-else>{{ val ?? '-' }}</template>
              </a-descriptions-item>
            </a-descriptions>

            <div v-if="processTimeline.length" style="margin-top: 16px">
              <h4 style="margin-bottom: 8px">工序时间线</h4>
              <a-timeline>
                <a-timeline-item
                  v-for="process in processTimeline"
                  :key="process.key"
                  :color="timelineColor(process.status)"
                >
                  <span style="font-weight: 500">{{ process.title }}</span>
                  <span style="color: #8c8c8c; margin-left: 8px">
                    {{ formatDate(process.startdate) }} ~ {{ formatDate(process.enddate) }}
                  </span>
                  <a-tag :color="statusColor(process.status)" size="small" style="margin-left: 8px">
                    {{ statusLabel(process.status) }}
                  </a-tag>
                  <a-tag v-if="process.resource" color="blue" size="small" style="margin-left: 8px">
                    {{ process.resource }}
                  </a-tag>
                </a-timeline-item>
              </a-timeline>
            </div>

            <div v-else-if="childNodes.length" style="margin-top: 16px">
              <h4 style="margin-bottom: 8px">下级节点</h4>
              <a-list :data-source="childNodes" size="small" bordered>
                <template #renderItem="{ item }">
                  <a-list-item>
                    <div class="child-row">
                      <span>{{ item.title }}</span>
                      <div class="child-row-right">
                        <a-tag :color="levelColors[item.level]">{{ levelLabels[item.level] }}</a-tag>
                        <a-tag v-if="item.status" :color="statusColor(item.status)">{{ statusLabel(item.status) }}</a-tag>
                        <span v-if="item.progress !== null && item.progress !== undefined" class="child-progress">
                          {{ item.progress }}%
                        </span>
                      </div>
                    </div>
                  </a-list-item>
                </template>
              </a-list>
            </div>
          </template>
          <a-empty v-else description="请在左侧选择节点查看详情" />
        </a-card>
      </a-col>
    </a-row>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchOrderSchedulingOperations } from '@/api/scheduling/orderScheduling'
import { fetchBusinessMolds, fetchBusinessParts, fetchBusinessTasks } from '@/api/scheduling/projectTrace'
import { formatBackendDateTime } from '@/utils/backendDateTime'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'

const loading = ref(false)
const searchText = ref('')
const treeData = ref([])
const expandedKeys = ref([])
const selectedKeys = ref([])
const stats = ref({ demands: 0, orders: 0, completed: 0, progress: 0 })
const route = useRoute()
const router = useRouter()

const levelLabels = {
  project: '项目',
  mold: '模具',
  part: '零件',
  process: '工序',
}

const levelColors = {
  project: 'red',
  mold: 'orange',
  part: 'blue',
  process: 'green',
}

const statusLabels = {
  pending: '待排产',
  proposed: '待排产',
  approved: '待确认',
  scheduled: '已排未开工',
  confirmed: '执行中',
  running: '执行中',
  paused: '已暂停',
  sendback: '已退回',
  canceled: '已取消',
  completed: '已完成',
  closed: '已关闭',
  open: '未开始',
}

function normalizeStatusKey(status) {
  return String(status || '').trim().toLowerCase()
}

const fieldLabelMap = {
  name: '名称',
  project_code: '项目号',
  mold_code: '模具号',
  customer: '客户',
  due: '交期',
  mold_count: '模具数',
  part_count: '零件数',
  op_count: '工序数',
  overall_progress: '整体进度',
  progress: '进度',
  description: '描述',
  subcategory: '分类',
  precision_grade: '精度等级',
  material_hardness: '材料硬度',
  dimension: '尺寸',
  status: '状态',
  resource: '资源',
  duration_display: '工时',
  startdate: '开始时间',
  enddate: '结束时间',
  reference: '生产单号',
}

const projectCount = computed(() => treeData.value.length)

const filteredTreeData = computed(() => {
  if (!searchText.value.trim()) return treeData.value
  const keyword = searchText.value.trim().toLowerCase()
  return filterTree(treeData.value, keyword)
})

const currentNode = computed(() => findNodeByKey(treeData.value, selectedKeys.value[0]))

const detailTitle = computed(() => {
  if (!currentNode.value) return '节点详情'
  return `${levelLabels[currentNode.value.level] || '节点'}详情`
})

const selectedDetail = computed(() => {
  const node = currentNode.value
  if (!node) return {}

  const data = node._data || {}
  if (node.level === 'project') {
    return {
      project_code: data.project_code,
      mold_count: data.mold_count,
      part_count: data.part_count,
      op_count: data.op_count,
      progress: node.progress ?? 0,
    }
  }

  if (node.level === 'mold') {
    return {
      mold_code: data.mold_code,
      project_code: data.project_code,
      customer: data.customer,
      due: data.due,
      part_count: data.part_count,
      op_count: data.op_count,
      overall_progress: data.overall_progress ?? node.progress ?? 0,
    }
  }

  if (node.level === 'part') {
    return {
      name: data.name,
      description: data.description,
      subcategory: data.subcategory,
      precision_grade: data.precision_grade,
      material_hardness: data.material_hardness,
      dimension: data.dimension,
      progress: node.progress ?? 0,
      op_count: (node.children || []).length,
    }
  }

  return {
    name: data.name,
    reference: data.reference,
    status: data.status,
    resource: data.resource,
    duration_display: data.duration_display,
    startdate: data.startdate,
    enddate: data.enddate,
  }
})

const processTimeline = computed(() => {
  const node = currentNode.value
  if (!node || node.level !== 'part') return []
  return (node.children || []).map((child) => ({
    key: child.key,
    title: child.title,
    status: child.status,
    resource: child._data?.resource,
    startdate: child._data?.startdate,
    enddate: child._data?.enddate,
  }))
})

const childNodes = computed(() => {
  const node = currentNode.value
  if (!node || node.level === 'part') return []
  return node.children || []
})

function statusLabel(status) {
  const normalized = normalizeStatusKey(status)
  if (normalized === 'outsourced') return '已外协'
  return statusLabels[normalized] || normalized || '-'
}

function statusColor(status) {
  const colors = {
    pending: 'default',
    proposed: 'orange',
    approved: 'cyan',
    confirmed: 'blue',
    scheduled: 'blue',
    running: 'processing',
    paused: 'warning',
    outsourced: 'orange',
    sendback: 'gold',
    canceled: 'red',
    completed: 'green',
    closed: 'default',
    open: 'blue',
  }
  return colors[normalizeStatusKey(status)] || 'default'
}

function timelineColor(status) {
  const normalized = normalizeStatusKey(status)
  if (normalized === 'completed' || normalized === 'closed') return 'green'
  if (['running', 'paused', 'confirmed', 'scheduled', 'approved'].includes(normalized)) return 'blue'
  if (normalized === 'canceled') return 'red'
  if (normalized === 'sendback') return 'orange'
  return 'gray'
}

function fieldLabel(field) {
  return fieldLabelMap[field] || field
}

function formatDate(value) {
  return formatBackendDateTime(value, { withSeconds: false })
}

function filterTree(nodes, keyword) {
  return nodes
    .map((node) => {
      const children = node.children?.length ? filterTree(node.children, keyword) : []
      const matched = String(node.title || '').toLowerCase().includes(keyword)
      if (matched || children.length) {
        return { ...node, children }
      }
      return null
    })
    .filter(Boolean)
}

function findNodeByKey(nodes, key) {
  if (!key) return null
  for (const node of nodes) {
    if (node.key === key) return node
    if (node.children?.length) {
      const found = findNodeByKey(node.children, key)
      if (found) return found
    }
  }
  return null
}

function updateTreeNode(nodes, key, updater) {
  return nodes.map((node) => {
    if (node.key === key) return updater(node)
    if (!node.children?.length) return node
    return {
      ...node,
      children: updateTreeNode(node.children, key, updater),
    }
  })
}

function resolveNodeContext(node) {
  if (!node) return {}

  if (node.level === 'project') {
    return {
      project: node._data?.project_code,
      mold: null,
      part: null,
      order: null,
    }
  }

  if (node.level === 'mold') {
    return {
      project: node._data?.project_code,
      mold: node._data?.mold_code,
      part: null,
      order: null,
    }
  }

  if (node.level === 'part') {
    return {
      project: node._data?.project_code,
      mold: node._data?.mold_code,
      part: node._data?.name,
      order: node._data?.order_id || null,
    }
  }

  return {
    project: node._data?.project_code,
    mold: node._data?.mold_code,
    part: node._data?.part_name,
    order: node._data?.order_id || null,
  }
}

function buildTreeFromMolds(molds) {
  const projects = new Map()

  for (const mold of molds) {
    const projectCode = mold.project_code || '未分配项目'
    if (!projects.has(projectCode)) {
      projects.set(projectCode, {
        key: `project-${projectCode}`,
        title: projectCode,
        level: 'project',
        progress: 0,
        children: [],
        _data: {
          project_code: projectCode,
          mold_count: 0,
          part_count: 0,
          op_count: 0,
        },
      })
    }

    const project = projects.get(projectCode)
    project.children.push({
      key: `mold-${mold.mold_code}`,
      title: mold.mold_code,
      level: 'mold',
      progress: Number(mold.overall_progress ?? 0),
      children: [],
      isLeaf: false,
      _loaded: false,
      _data: { ...mold },
    })

    project._data.mold_count += 1
    project._data.part_count += Number(mold.part_count || 0)
    project._data.op_count += Number(mold.op_count || 0)
  }

  return Array.from(projects.values()).map((project) => {
    const totalOps = Number(project._data.op_count || 0)
    const weightedProgress = project.children.reduce((sum, mold) => {
      const opCount = Number(mold._data.op_count || 0)
      return sum + opCount * Number(mold.progress || 0)
    }, 0)

    return {
      ...project,
      progress: totalOps ? Math.round(weightedProgress / totalOps) : 0,
    }
  })
}

function toProcessProgress(status) {
  const normalized = normalizeStatusKey(status)
  if (normalized === 'completed' || normalized === 'closed') return 100
  if (normalized === 'running') return 70
  if (normalized === 'paused') return 60
  if (normalized === 'outsourced') return 40
  if (normalized === 'scheduled' || normalized === 'confirmed') return 20
  if (normalized === 'approved') return 10
  return 0
}

async function fetchData() {
  loading.value = true
  try {
    const [moldRes, taskRes, completedRes] = await Promise.all([
      fetchBusinessMolds(),
      fetchBusinessTasks({ page: 1, page_size: 1 }),
      fetchBusinessTasks({ page: 1, page_size: 1, status: 'completed' }),
    ])

    const molds = moldRes.data?.molds || []
    const totalOps = molds.reduce((sum, mold) => sum + Number(mold.op_count || 0), 0)
    const weightedProgress = molds.reduce((sum, mold) => {
      return sum + Number(mold.op_count || 0) * Number(mold.overall_progress || 0)
    }, 0)

    stats.value = {
      demands: molds.reduce((sum, mold) => sum + Number(mold.part_count || 0), 0),
      orders: Number(taskRes.data?.total || 0),
      completed: Number(completedRes.data?.total || 0),
      progress: totalOps ? Math.round(weightedProgress / totalOps) : 0,
    }

    treeData.value = buildTreeFromMolds(molds)
    expandedKeys.value = treeData.value.slice(0, 5).map((node) => node.key)

    if (normalizeQueryValue(route.query.project) || normalizeQueryValue(route.query.mold) || normalizeQueryValue(route.query.part)) {
      await applyRouteContext()
    } else if (!selectedKeys.value.length && treeData.value.length) {
      selectedKeys.value = [treeData.value[0].key]
    }
  } catch (error) {
    message.error(`加载追溯数据失败: ${error.response?.data?.error || error.message}`)
  } finally {
    loading.value = false
  }
}

async function loadPartNodes(treeNode) {
  const moldCode = treeNode._data?.mold_code
  const projectCode = treeNode._data?.project_code
  const response = await fetchBusinessParts({ mold: moldCode })

  const children = (response.data?.parts || []).map((part) => ({
    key: `part-${moldCode}-${part.order_id || 'noorder'}-${part.name}`,
    title: part.name.startsWith(`${moldCode}-`) ? part.name.slice(moldCode.length + 1) : part.name,
    level: 'part',
    progress: null,
    children: [],
    isLeaf: false,
    _loaded: false,
    _data: {
      ...part,
      name: part.name,
      order_id: part.order_id || '',
      mold_code: moldCode,
      project_code: projectCode,
      dimension: [part.dimension_x, part.dimension_y, part.dimension_z].filter(Boolean).join(' x '),
    },
  }))

  treeData.value = updateTreeNode(treeData.value, treeNode.key, (node) => ({
    ...node,
    children,
    _loaded: true,
    isLeaf: children.length === 0,
  }))
}

async function loadProcessNodes(treeNode) {
  const itemName = treeNode._data?.name
  const orderId = treeNode._data?.order_id
  const response = await fetchOrderSchedulingOperations(itemName, orderId)

  const children = (response.data?.operations || []).map((operation) => {
    const processStatus = normalizeStatusKey(operation.business_status || operation.mo_status)
    const progress = toProcessProgress(processStatus)
    const displayName = operation.name?.startsWith(`${itemName} `)
      ? operation.name.slice(itemName.length + 1)
      : operation.name

    return {
      key: `process-${orderId || 'noorder'}-${itemName}-${operation.name}`,
      title: displayName || operation.name,
      level: 'process',
      status: processStatus,
      progress,
      isLeaf: true,
      _data: {
        name: displayName || operation.name,
        reference: operation.reference,
        status: processStatus,
        resource: operation.resource,
        duration_display: operation.duration_display,
        startdate: operation.startdate,
        enddate: operation.enddate,
        project_code: treeNode._data?.project_code,
        mold_code: treeNode._data?.mold_code,
        part_name: treeNode._data?.name,
        order_id: orderId || '',
      },
    }
  })

  const averageProgress = children.length
    ? Math.round(children.reduce((sum, child) => sum + Number(child.progress || 0), 0) / children.length)
    : 0

  treeData.value = updateTreeNode(treeData.value, treeNode.key, (node) => ({
    ...node,
    children,
    progress: averageProgress,
    _loaded: true,
    isLeaf: children.length === 0,
  }))
}

async function applyRouteContext() {
  const projectCode = normalizeQueryValue(route.query.project)
  const moldCode = normalizeQueryValue(route.query.mold)
  const partName = normalizeQueryValue(route.query.part)
  const orderId = normalizeQueryValue(route.query.order)

  if (!treeData.value.length) {
    return
  }

  const projectNode = projectCode
    ? treeData.value.find((node) => node._data?.project_code === projectCode)
    : moldCode
      ? treeData.value.find((node) => (node.children || []).some((child) => child._data?.mold_code === moldCode))
      : treeData.value[0]

  if (!projectNode) {
    return
  }

  expandedKeys.value = Array.from(new Set([...expandedKeys.value, projectNode.key]))

  if (!moldCode) {
    selectedKeys.value = [projectNode.key]
    return
  }

  let moldNode = (projectNode.children || []).find((child) => child._data?.mold_code === moldCode)
  if (!moldNode) {
    return
  }

  if (!moldNode._loaded) {
    await loadPartNodes(moldNode)
    moldNode = findNodeByKey(treeData.value, moldNode.key)
  }

  expandedKeys.value = Array.from(new Set([...expandedKeys.value, projectNode.key, moldNode.key]))

  if (!partName) {
    selectedKeys.value = [moldNode.key]
    return
  }

  const partNode =
    (moldNode.children || []).find(
      (child) =>
        child._data?.name === partName &&
        (!orderId || normalizeQueryValue(child._data?.order_id) === orderId)
    ) ||
    (moldNode.children || []).find((child) => child._data?.name === partName)
  if (partNode) {
    selectedKeys.value = [partNode.key]
  } else {
    selectedKeys.value = [moldNode.key]
  }
}

async function handleLoadData(treeNode) {
  const node = treeNode.dataRef || treeNode
  if (!node || node._loaded) return
  if (node.level === 'mold') {
    await loadPartNodes(node)
  } else if (node.level === 'part') {
    await loadProcessNodes(node)
  }
}

function handleExpand(keys) {
  expandedKeys.value = keys
}

async function onTreeSelect(keys, event) {
  selectedKeys.value = keys
  const node = event?.node?.dataRef || event?.node
  if (!node) return

  if ((node.level === 'mold' || node.level === 'part') && !node._loaded) {
    try {
      await handleLoadData(node)
      expandedKeys.value = Array.from(new Set([...expandedKeys.value, node.key]))
    } catch (error) {
      message.error(`加载节点失败: ${error.response?.data?.error || error.message}`)
    }
  }
  await replaceRouteQuery(router, route, resolveNodeContext(node))
}

watch(
  () => [route.query.project, route.query.mold, route.query.part, route.query.order],
  async () => {
    if (!treeData.value.length && !loading.value) {
      await fetchData()
      return
    }
    await applyRouteContext()
  }
)

onMounted(() => {
  fetchData()
})
</script>

<style lang="scss" scoped>
.project-trace-page {
  animation: fadeIn 0.25s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

.toolbar-card {
  border-radius: 10px;

  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }

  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #141414;
}

.stat-card,
.tree-card,
.detail-card {
  border-radius: 10px;
}

.tree-node {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
}

.level-tag {
  flex-shrink: 0;
}

.node-title {
  max-width: 230px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.child-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  gap: 12px;
}

.child-row-right {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.child-progress {
  color: #8c8c8c;
  font-size: 12px;
}
</style>

