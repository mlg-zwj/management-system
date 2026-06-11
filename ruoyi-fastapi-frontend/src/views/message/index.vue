<template>
  <div class="app-container message-center" v-loading="loading">
    <section class="message-toolbar">
      <div class="message-toolbar__main">
        <div class="message-toolbar__title">消息中心</div>
        <div class="message-toolbar__desc">{{ listLeadText }}</div>
      </div>
      <div class="message-toolbar__actions">
        <el-button v-if="backEntry" plain @click="goBackToEntry">{{ backEntry.label }}</el-button>
        <el-button plain @click="refreshPage">刷新</el-button>
        <el-button type="primary" plain @click="markAllRead">全部已读</el-button>
      </div>
    </section>

    <section class="summary-strip">
      <button
        v-for="chip in summaryChips"
        :key="chip.key"
        type="button"
        class="summary-chip"
        :class="{ active: chip.active }"
        @click="applyQuickFilter(chip.filter)"
      >
        <span class="summary-chip__label">{{ chip.label }}</span>
        <span class="summary-chip__value">{{ chip.value }}</span>
      </button>
    </section>

    <section class="log-panel">
      <div class="filter-row">
        <div class="filter-row__left">
          <el-input
            v-model="queryParams.keyword"
            placeholder="搜索标题、单号、模块、操作人"
            clearable
            @keyup.enter="handleQuery"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-select v-model="queryParams.messageType" placeholder="消息类型" clearable @change="handleQuery">
            <el-option label="审批消息" value="approval" />
            <el-option label="业务提醒" value="business" />
            <el-option label="异常通知" value="abnormal" />
            <el-option label="系统公告" value="announcement" />
            <el-option label="系统通知" value="system" />
          </el-select>
          <el-button
            v-if="canHardDeleteMessage"
            type="danger"
            plain
            :icon="Delete"
            :disabled="!selectedHardDeleteRows.length"
            @click="handleHardDeleteSelected"
          >
            全选删除<span v-if="selectedHardDeleteRows.length">({{ selectedHardDeleteRows.length }})</span>
          </el-button>
          <el-button type="primary" @click="handleQuery">搜索</el-button>
          <el-button @click="resetQuery">重置</el-button>
        </div>
        <div class="filter-row__right">
          <el-radio-group v-model="queryParams.readStatus" size="small" @change="handleQuery">
            <el-radio-button
              v-for="option in readStatusOptions"
              :key="option.value"
              :label="option.value"
            >
              {{ option.label }}
            </el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <div class="log-panel__table">
        <el-table
          :data="messageRows"
          border
          stripe
          row-key="messageKey"
          class="message-log-table"
          @selection-change="handleSelectionChange"
          @row-dblclick="openDetail"
        >
          <el-table-column
            v-if="canHardDeleteMessage"
            type="selection"
            width="46"
            align="center"
            :selectable="canHardDeleteRow"
          />
          <el-table-column label="业务模块" width="108" align="center" header-align="center" show-overflow-tooltip>
            <template #default="scope">
              <span class="cell-ellipsis">{{ displayModuleName(scope.row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作类型" width="108" align="center" header-align="center" show-overflow-tooltip>
            <template #default="scope">
              <span class="cell-ellipsis">{{ displayOperationType(scope.row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作人员" width="112" align="center" header-align="center" show-overflow-tooltip>
            <template #default="scope">
              <span class="cell-ellipsis">{{ displayOperatorName(scope.row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="业务单号" width="210" align="center" header-align="center">
            <template #default="scope">
              <span>{{ scope.row.businessNo || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="消息类型" width="100" align="center">
            <template #default="scope">
              <el-tag size="small" :type="messageTypeTag(scope.row.messageType)" effect="plain">
                {{ scope.row.messageTypeLabel || '系统通知' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="业务状态" width="132" align="center">
            <template #default="scope">
              <div class="status-cell">
                <el-tag size="small" :type="operationStatusTag(scope.row)" effect="plain">
                  {{ scope.row.operationStatusLabel || fallbackReadStatusLabel(scope.row) }}
                </el-tag>
                <el-tag
                  v-if="scope.row.supportsRead !== false"
                  size="small"
                  :type="scope.row.readFlag ? 'info' : 'danger'"
                  effect="plain"
                >
                  {{ scope.row.readFlag ? '已读' : '未读' }}
                </el-tag>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="业务说明" min-width="180" align="center" header-align="center" show-overflow-tooltip>
            <template #default="scope">
              <span class="cell-ellipsis">{{ scope.row.contentPreview || scope.row.content || scope.row.title || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作时间" width="176" align="center" header-align="center">
            <template #default="scope">
              {{ formatTime(scope.row.createTime) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="128" align="center">
            <template #default="scope">
              <div class="action-cell">
                <el-button link type="primary" class="action-link" @click="openDetail(scope.row)">
                  详情
                </el-button>
                <el-button
                  v-if="scope.row.routePath"
                  link
                  type="primary"
                  class="action-link"
                  @click="goToSource(scope.row)"
                >
                  查看
                </el-button>
                <el-button
                  v-if="canApproveRow(scope.row)"
                  link
                  type="success"
                  class="action-link"
                  @click="handleApprove(scope.row)"
                >
                  审批
                </el-button>
                <el-button
                  v-if="scope.row.supportsRead !== false && !scope.row.readFlag"
                  link
                  type="primary"
                  class="action-link"
                  @click="handleMarkRead(scope.row)"
                >
                  已读
                </el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <el-empty v-if="!messageRows.length" description="暂无消息" />

      <pagination
        v-show="total > 0"
        :total="total"
        v-model:page="queryParams.pageNum"
        v-model:limit="queryParams.pageSize"
        @pagination="getList"
      />
    </section>

    <el-dialog v-model="detailOpen" title="消息详情" width="780px" append-to-body destroy-on-close>
      <template v-if="detailData">
        <section class="detail-panel">
          <div class="detail-panel__title">{{ detailData.title || '-' }}</div>
          <div class="detail-panel__meta">
            <span>时间 {{ formatTime(detailData.createTime) }}</span>
            <span>模块 {{ displayModuleName(detailData) }}</span>
            <span>操作 {{ displayOperationType(detailData) }}</span>
            <span>人员 {{ displayOperatorName(detailData) }}</span>
            <span v-if="detailData.businessNo">单号 {{ detailData.businessNo }}</span>
          </div>
          <div class="detail-panel__tags">
            <el-tag size="small" :type="messageTypeTag(detailData.messageType)" effect="plain">
              {{ detailData.messageTypeLabel || '系统通知' }}
            </el-tag>
            <el-tag size="small" :type="operationStatusTag(detailData)" effect="plain">
              {{ detailData.operationStatusLabel || fallbackReadStatusLabel(detailData) }}
            </el-tag>
            <el-tag
              v-if="detailData.supportsRead !== false"
              size="small"
              :type="detailData.readFlag ? 'info' : 'danger'"
              effect="plain"
            >
              {{ detailData.readFlag ? '已读' : '未读' }}
            </el-tag>
          </div>
          <div class="detail-panel__content" v-html="detailContentHtml"></div>
          <div class="detail-panel__actions">
            <el-button v-if="detailData.routePath" type="primary" plain @click="goToSource(detailData)">
              查看业务单据
            </el-button>
            <el-button v-if="canApproveRow(detailData)" type="success" @click="handleApprove(detailData)">
              审批
            </el-button>
            <el-button
              v-if="detailData.supportsRead !== false && !detailData.readFlag"
              @click="handleMarkRead(detailData, true)"
            >
              标记已读
            </el-button>
          </div>
        </section>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MessageCenter">
import { computed, getCurrentInstance, onMounted, reactive, ref, toRefs, watch } from 'vue'
import { Delete, Search } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import { getMessageDetail, hardDeleteMessage, listMessage, markAllMessageRead, markMessageRead } from '@/api/system/message'
import { confirmMaterialInbound } from '@/api/material/inbound'
import { parseTime } from '@/utils/ruoyi'
import useMessageStore from '@/store/modules/message'
import useUserStore from '@/store/modules/user'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()
const messageStore = useMessageStore()
const userStore = useUserStore()

const loading = ref(false)
const total = ref(0)
const messageRows = ref([])
const selectedRows = ref([])
const detailOpen = ref(false)
const detailData = ref(null)
const summaryState = reactive({ all: 0, unread: 0, approval: 0, abnormal: 0, business: 0, announcement: 0 })
const DEFAULT_PAGE_SIZE = 20

const data = reactive({
  queryParams: { pageNum: 1, pageSize: DEFAULT_PAGE_SIZE, keyword: undefined, messageType: undefined, readStatus: 'all' }
})
const { queryParams } = toRefs(data)

const readStatusOptions = [
  { label: '全部', value: 'all' },
  { label: '未读', value: 'unread' },
  { label: '已读', value: 'read' }
]

const permissionSet = computed(() => new Set(userStore.permissions || []))
const canHardDeleteMessage = computed(() => permissionSet.value.has('*:*:*') || permissionSet.value.has('system:message:remove'))
const selectedHardDeleteRows = computed(() => selectedRows.value.filter(canHardDeleteRow))

const entrySource = computed(() => String(route.query.from || 'default'))

const backEntry = computed(() => {
  if (entrySource.value === 'workbench') return { label: '返回首页工作台', path: '/workbench/overview' }
  if (entrySource.value === 'noticeAdmin') return { label: '返回公告管理', path: '/system/notice' }
  if (entrySource.value === 'repairDetail') return { label: '返回整修单', path: '/abnormal/repair' }
  return null
})

const summaryChips = computed(() => [
  {
    key: 'all',
    label: '全部',
    value: summaryState.all,
    active: queryParams.value.readStatus === 'all' && !queryParams.value.messageType,
    filter: { readStatus: 'all', messageType: undefined }
  },
  {
    key: 'unread',
    label: '未读',
    value: summaryState.unread,
    active: queryParams.value.readStatus === 'unread' && !queryParams.value.messageType,
    filter: { readStatus: 'unread', messageType: undefined }
  },
  {
    key: 'approval',
    label: '审批',
    value: summaryState.approval,
    active: queryParams.value.messageType === 'approval',
    filter: { readStatus: 'all', messageType: 'approval' }
  },
  {
    key: 'business',
    label: '业务',
    value: summaryState.business,
    active: queryParams.value.messageType === 'business',
    filter: { readStatus: 'all', messageType: 'business' }
  },
  {
    key: 'abnormal',
    label: '异常',
    value: summaryState.abnormal,
    active: queryParams.value.messageType === 'abnormal',
    filter: { readStatus: 'all', messageType: 'abnormal' }
  },
  {
    key: 'announcement',
    label: '公告',
    value: summaryState.announcement,
    active: queryParams.value.messageType === 'announcement',
    filter: { readStatus: 'all', messageType: 'announcement' }
  }
])

const listLeadText = computed(() => {
  if (queryParams.value.messageType === 'approval') return `当前查看审批留痕，共 ${summaryState.approval} 条。`
  if (queryParams.value.messageType === 'business') return `当前查看业务留痕，共 ${summaryState.business} 条。`
  if (queryParams.value.messageType === 'abnormal') return `当前查看异常留痕，共 ${summaryState.abnormal} 条。`
  if (queryParams.value.messageType === 'announcement') return `当前查看公告留痕，共 ${summaryState.announcement} 条。`
  if (queryParams.value.readStatus === 'unread') return `当前查看未读消息，共 ${summaryState.unread} 条。`
  return `统一记录各业务环节的关键动作、审批结果与回跳入口，共 ${summaryState.all} 条。`
})

const detailContentHtml = computed(() => {
  if (!detailData.value?.content) return '<p>暂无内容</p>'
  const text = String(detailData.value.content)
  if (/<[a-z][\s\S]*>/i.test(text)) return text
  return `<p>${text.replace(/\n/g, '<br />')}</p>`
})

function formatTime(value) {
  return parseTime(value) || '-'
}

function messageTypeTag(value) {
  return { approval: 'warning', abnormal: 'danger', business: 'primary', announcement: 'success', system: 'info' }[value] || 'info'
}

function operationStatusTag(row = {}) {
  return {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info',
    success: 'success'
  }[row.operationStatus] || 'info'
}

function fallbackReadStatusLabel(row = {}) {
  if (row.supportsRead === false) return '待处理'
  return row.readFlag ? '已读' : '未读'
}

function displayModuleName(row = {}) {
  return row.moduleName || resolveSourceMeta(row).label
}

function displayOperationType(row = {}) {
  return row.operationTypeLabel || row.messageTypeLabel || '通知'
}

function displayOperatorName(row = {}) {
  return row.operatorName || row.createBy || '系统'
}

function canApproveRow(row = {}) {
  return ['approve_purchase_request', 'approve_material_inbound'].includes(row.actionCode) && !!row.businessId
}

function resolveSourceMeta(item = {}) {
  if (item.messageSource === 'todo') return { label: '审批待办' }
  if (item.messageSource === 'purchase_request') return { label: '采购申请' }
  if (item.messageType === 'announcement') return { label: '系统公告' }
  if (item.messageType === 'abnormal') return { label: '异常处理' }
  if (item.messageType === 'approval') return { label: '审批消息' }
  if (item.messageType === 'business') return { label: '业务消息' }
  return { label: '系统通知' }
}

function normalizeRow(row = {}) {
  return {
    ...row,
    messageKey: `${row.messageSource || 'notice'}-${row.messageId || 0}-${row.operationType || 'default'}`
  }
}

function canHardDeleteRow(row = {}) {
  return row.messageSource === 'notice' && !!row.messageId
}

function handleSelectionChange(rows = []) {
  selectedRows.value = rows
}

async function handleHardDeleteSelected() {
  const rows = selectedHardDeleteRows.value
  if (!rows.length) return
  const ids = [...new Set(rows.map(row => row.messageId).filter(Boolean))].join(',')
  if (!ids) return
  await ElMessageBox.confirm(
    `确认删除当前勾选的 ${rows.length} 条消息吗？删除后不可恢复。`,
    '删除确认',
    { type: 'warning', confirmButtonText: '确认删除', cancelButtonText: '取消' }
  )
  await hardDeleteMessage(ids)
  selectedRows.value = []
  proxy?.$modal?.msgSuccess?.('删除成功')
  await refreshPage()
}

async function getList() {
  loading.value = true
  try {
    const response = await listMessage(queryParams.value)
    messageRows.value = (response?.rows || []).map(normalizeRow)
    total.value = Number(response?.total || 0)
    selectedRows.value = []
  } finally {
    loading.value = false
  }
}

async function refreshSummary() {
  const [allRes, unreadRes, approvalRes, abnormalRes, businessRes, announcementRes] = await Promise.all([
    listMessage({ pageNum: 1, pageSize: 1, readStatus: 'all' }),
    listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread' }),
    listMessage({ pageNum: 1, pageSize: 1, readStatus: 'all', messageType: 'approval' }),
    listMessage({ pageNum: 1, pageSize: 1, readStatus: 'all', messageType: 'abnormal' }),
    listMessage({ pageNum: 1, pageSize: 1, readStatus: 'all', messageType: 'business' }),
    listMessage({ pageNum: 1, pageSize: 1, readStatus: 'all', messageType: 'announcement' })
  ])
  summaryState.all = Number(allRes?.total || 0)
  summaryState.unread = Number(unreadRes?.total || 0)
  summaryState.approval = Number(approvalRes?.total || 0)
  summaryState.abnormal = Number(abnormalRes?.total || 0)
  summaryState.business = Number(businessRes?.total || 0)
  summaryState.announcement = Number(announcementRes?.total || 0)
}

async function refreshPage() {
  await Promise.all([getList(), refreshSummary(), messageStore.fetchManagementCounts()])
}

async function openDetail(row) {
  const response = await getMessageDetail({ messageSource: row.messageSource || 'notice', messageId: row.messageId })
  detailData.value = normalizeRow(response?.data || row)
  detailOpen.value = true
  if (detailData.value?.supportsRead !== false && !detailData.value?.readFlag) await handleMarkRead(detailData.value, true)
}

async function handleMarkRead(row, silent = false) {
  if (!row?.messageId || row?.readFlag || row?.supportsRead === false) return
  await markMessageRead({ messageSource: row.messageSource || 'notice', messageId: row.messageId })
  row.readFlag = true
  row.readTime = new Date().toISOString()
  if (detailData.value?.messageId === row.messageId) {
    detailData.value = normalizeRow({ ...detailData.value, readFlag: true, readTime: row.readTime })
  }
  if (!silent) proxy?.$modal?.msgSuccess?.('已标记为已读')
  await refreshPage()
}

async function markAllRead() {
  await markAllMessageRead()
  await refreshPage()
  proxy?.$modal?.msgSuccess?.('已全部标记为已读')
}

function normalizeRouteLocation(row) {
  if (!row?.routePath) return null
  return {
    path: row.routePath,
    query: {
      ...(row.routeQuery || {}),
      t: Date.now()
    }
  }
}

async function goToSource(row) {
  const location = normalizeRouteLocation(row)
  if (!location) return openDetail(row)
  if (!row.readFlag) await handleMarkRead(row, true)
  detailOpen.value = false
  await router.push(location)
}

async function openPurchaseApprovalFromMessage(row) {
  if (!row?.businessId) return
  if (row.supportsRead !== false && !row.readFlag) {
    await handleMarkRead(row, true)
  }
  detailOpen.value = false
  await router.push({
    path: '/purchase/approval',
    query: {
      requestId: String(row.businessId),
      requestNo: row.businessNo || '',
      from: 'message',
      t: Date.now()
    }
  })
}

async function handleApprove(row) {
  if (!canApproveRow(row)) return
  try {
    if (row.actionCode === 'approve_purchase_request') {
      await ElMessageBox.confirm('是否确认审批通过该采购申请？', '提示', { type: 'warning' })
      await openPurchaseApprovalFromMessage(row)
      return
    } else if (row.actionCode === 'approve_material_inbound') {
      await ElMessageBox.confirm('是否确认审批通过该入库申请？', '提示', { type: 'warning' })
      await confirmMaterialInbound(row.businessId)
    }
    if (row.supportsRead !== false && !row.readFlag) {
      await handleMarkRead(row, true)
    }
    detailOpen.value = false
    proxy?.$modal?.msgSuccess?.('审批成功')
    await refreshPage()
  } catch {
    // 用户取消或审批失败时交由全局请求提示处理
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1
  refreshPage()
}

function applyQuickFilter(patch = {}) {
  queryParams.value = { ...queryParams.value, ...patch, pageNum: 1 }
  refreshPage()
}

function resetQuery() {
  queryParams.value = { pageNum: 1, pageSize: DEFAULT_PAGE_SIZE, keyword: undefined, messageType: undefined, readStatus: 'all' }
  refreshPage()
}

function goBackToEntry() {
  if (backEntry.value) router.push(backEntry.value.path)
}

function normalizeLegacyMessageType(value) {
  if (value === '1') return 'system'
  if (value === '2') return 'announcement'
  return value
}

function applyRouteQuery() {
  const nextQuery = { ...queryParams.value }
  if (route.query.keyword) nextQuery.keyword = String(route.query.keyword)
  else nextQuery.keyword = undefined
  if (route.query.messageType) nextQuery.messageType = String(route.query.messageType)
  else if (route.query.noticeType) nextQuery.messageType = normalizeLegacyMessageType(String(route.query.noticeType))
  else nextQuery.messageType = undefined
  if (route.query.readStatus) nextQuery.readStatus = String(route.query.readStatus)
  else if (route.query.status === 'unread') nextQuery.readStatus = 'unread'
  else nextQuery.readStatus = 'all'
  nextQuery.pageNum = 1
  queryParams.value = nextQuery
}

async function handleRouteAutoOpen() {
  if (route.query.autoOpen !== '1') return
  const messageId = Number(route.query.messageId || route.query.noticeId)
  if (!messageId) return
  await openDetail({ messageSource: String(route.query.messageSource || 'notice'), messageId })
  const nextQuery = { ...route.query }
  delete nextQuery.noticeId
  delete nextQuery.messageId
  delete nextQuery.messageSource
  delete nextQuery.autoOpen
  await router.replace({ path: route.path, query: nextQuery })
}

watch(
  () => `${route.query.t ?? ''}-${route.query.messageId ?? ''}-${route.query.noticeId ?? ''}-${route.query.autoOpen ?? ''}-${route.query.messageType ?? ''}-${route.query.readStatus ?? ''}-${route.query.from ?? ''}-${route.query.keyword ?? ''}`,
  async (newValue, oldValue) => {
    if (newValue === oldValue) return
    applyRouteQuery()
    await refreshPage()
    await handleRouteAutoOpen()
  }
)

onMounted(async () => {
  applyRouteQuery()
  await refreshPage()
  await handleRouteAutoOpen()
})
</script>

<style scoped>
.message-center {
  display: grid;
  gap: 12px;
  align-content: start;
  min-height: auto;
  padding-bottom: 8px;
  background: transparent;
}

.message-toolbar,
.log-panel {
  border: 1px solid #e5eaf3;
  border-radius: 12px;
  background: #fff;
}

.message-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  padding: 16px 18px;
}

.message-toolbar__title {
  font-size: 22px;
  font-weight: 700;
  color: #1f2937;
}

.message-toolbar__desc {
  margin-top: 4px;
  font-size: 13px;
  color: #6b7280;
}

.message-toolbar__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.summary-strip {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
}

.summary-chip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid #e5eaf3;
  border-radius: 12px;
  background: #fff;
  cursor: pointer;
  transition: all 0.2s ease;
}

.summary-chip:hover,
.summary-chip.active {
  border-color: #b9cffc;
  background: #f5f9ff;
}

.summary-chip__label {
  font-size: 13px;
  color: #4b5563;
  font-weight: 600;
}

.summary-chip__value {
  font-size: 20px;
  color: #2563eb;
  font-weight: 700;
}

.log-panel {
  padding: 14px 16px 16px;
}

.log-panel__table {
  width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
}

.filter-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.filter-row__left,
.filter-row__right {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}

.filter-row__left {
  flex: 1;
}

.filter-row__left :deep(.el-input),
.filter-row__left :deep(.el-select) {
  width: 220px;
}

.message-log-table {
  margin-bottom: 14px;
  min-width: 1280px;
}

.status-cell {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: center;
}

.action-cell {
  display: flex;
  justify-content: center;
  gap: 0;
  flex-wrap: wrap;
  line-height: 1.2;
}

.action-link {
  margin: 0;
  padding: 0 2px;
  min-height: auto;
}

.cell-ellipsis {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.detail-panel {
  display: grid;
  gap: 14px;
}

.detail-panel__title {
  color: #1f2937;
  font-size: 20px;
  font-weight: 700;
}

.detail-panel__meta,
.detail-panel__tags,
.detail-panel__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}

.detail-panel__meta {
  color: #6b7280;
  font-size: 13px;
}

.detail-panel__content {
  padding: 14px 16px;
  border: 1px solid #e5eaf3;
  border-radius: 10px;
  background: #f9fafb;
  color: #374151;
  line-height: 1.75;
}

@media (max-width: 1280px) {
  .summary-strip {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 960px) {
  .message-toolbar,
  .filter-row {
    flex-direction: column;
    align-items: stretch;
  }

  .summary-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .message-toolbar__actions {
    justify-content: flex-start;
  }
}

@media (max-width: 640px) {
  .summary-strip {
    grid-template-columns: 1fr;
  }

  .filter-row__left :deep(.el-input),
  .filter-row__left :deep(.el-select) {
    width: 100%;
  }
}
</style>
