<template>
  <div class="app-container message-center" v-loading="loading">
    <div class="message-shell">
      <el-card class="hero-card" shadow="never">
        <div class="hero-layout">
          <div class="hero-main">
            <div class="hero-eyebrow">Phase 3 / 消息处理台</div>
            <div class="hero-title">消息中心</div>
            <div class="hero-subtitle">统一承接审批提醒、实时待办、业务消息和系统公告，把“看到提醒”直接串到“进入业务动作”。</div>
            <div class="hero-focus"><span class="hero-focus__label">当前聚焦</span><span class="hero-focus__text">{{ messageFocusText }}</span></div>
            <div class="hero-actions">
              <el-button v-if="backEntry" type="primary" plain @click="goBackToEntry">{{ backEntry.label }}</el-button>
              <el-button type="primary" plain @click="markAllRead">全部标记已读</el-button>
              <el-button type="primary" plain @click="refreshPage">刷新</el-button>
            </div>
          </div>
          <div class="hero-summary">
            <button v-for="card in summaryCards" :key="card.label" type="button" class="hero-summary__item" :class="{ active: card.active }" @click="applyQuickFilter(card.filter)">
              <span class="hero-summary__label">{{ card.label }}</span>
              <span class="hero-summary__value">{{ card.value }}</span>
            </button>
          </div>
        </div>
      </el-card>

      <div class="board-grid">
        <el-card class="console-card" shadow="never">
          <template #header>
            <div class="section-head">
              <div><div class="section-head__title">聚焦控制台</div><div class="section-head__desc">先定优先级，再进入列表和业务页面。</div></div>
              <el-button text @click="clearQuickFocus">清空聚焦</el-button>
            </div>
          </template>
          <div class="console-grid">
            <button v-for="card in consoleCards" :key="card.key" type="button" class="console-tile" :class="[card.tone, { active: card.active }]" @click="applyQuickFilter(card.filter)">
              <span class="console-tile__badge">{{ card.badge }}</span>
              <span class="console-tile__title">{{ card.title }}</span>
              <span class="console-tile__desc">{{ card.description }}</span>
              <span class="console-tile__action">{{ card.actionText }}</span>
            </button>
          </div>
        </el-card>

        <el-card class="queue-card" shadow="never">
          <template #header>
            <div class="section-head">
              <div><div class="section-head__title">优先处理队列</div><div class="section-head__desc">自动提炼最需要先处理的消息。</div></div>
              <span class="queue-count">Top {{ priorityQueue.length }}</span>
            </div>
          </template>
          <div v-if="priorityQueue.length" class="queue-list">
            <div v-for="item in priorityQueue" :key="`queue-${item.messageSource}-${item.messageId}`" class="queue-item">
              <div class="queue-item__top">
                <div class="queue-item__title">{{ item.title || '未命名消息' }}</div>
                <el-tag :type="urgencyTagType(item)" effect="dark">{{ urgencyLabel(item) }}</el-tag>
              </div>
              <div class="queue-item__meta">
                <span>{{ resolveSourceMeta(item).label }}</span>
                <span>{{ formatTime(item.createTime) }}</span>
                <span v-if="item.businessNo">单号 {{ item.businessNo }}</span>
              </div>
              <div class="queue-item__desc">{{ item.contentPreview || item.content || '暂无消息内容' }}</div>
              <div class="queue-item__actions">
                <el-button link type="primary" @click="handleMessageAction(item)">{{ item.actionLabel || '立即处理' }}</el-button>
                <el-button link @click="openDetail(item)">查看详情</el-button>
              </div>
            </div>
          </div>
          <el-empty v-else description="当前没有需要优先处理的消息" :image-size="92" />
        </el-card>
      </div>

      <el-card class="domain-card" shadow="never">
        <template #header>
          <div class="section-head">
            <div><div class="section-head__title">来源分域</div><div class="section-head__desc">把待办、请购、采购、入库、BOM 和公告拆成可快速进入的业务区块。</div></div>
          </div>
        </template>
        <div v-if="sourceGroups.length" class="domain-grid">
          <div v-for="group in sourceGroups" :key="group.key" class="domain-panel">
            <div class="domain-panel__head">
              <div><div class="domain-panel__title">{{ group.label }}</div><div class="domain-panel__meta">预览 {{ group.previewCount }} 条，未读 {{ group.unreadCount }} 条</div></div>
              <el-button text @click="applyQuickFilter(group.filterPatch)">查看同类</el-button>
            </div>
            <div class="domain-panel__list">
              <div v-for="item in group.items" :key="`${group.key}-${item.messageSource}-${item.messageId}`" class="domain-panel__item">
                <div class="domain-panel__item-main">
                  <div class="domain-panel__item-title">{{ item.title || '未命名消息' }}</div>
                  <div class="domain-panel__item-desc">{{ item.contentPreview || item.content || '暂无消息内容' }}</div>
                </div>
                <div class="domain-panel__item-side">
                  <span class="domain-panel__item-time">{{ formatTime(item.createTime) }}</span>
                  <el-button link type="primary" @click="handleMessageAction(item)">{{ item.actionLabel || '去处理' }}</el-button>
                </div>
              </div>
            </div>
          </div>
        </div>
        <el-empty v-else description="暂无分域预览数据" :image-size="92" />
      </el-card>

      <el-card shadow="never" class="guide-card">
        <div class="guide-card__content">
          <div><div class="guide-card__title">消息筛选</div><div class="guide-card__desc">按已读状态和消息类型聚焦，处理类消息支持直接跳回业务页面。</div></div>
          <div class="guide-card__actions">
            <el-button :type="queryParams.readStatus === 'all' && !queryParams.messageType ? 'primary' : 'default'" @click="clearQuickFocus">全部消息</el-button>
            <el-button :type="queryParams.readStatus === 'unread' ? 'primary' : 'default'" @click="applyQuickFilter({ readStatus: 'unread', messageType: undefined })">未读优先</el-button>
            <el-button :type="queryParams.messageType === 'approval' ? 'primary' : 'default'" @click="applyQuickFilter({ messageType: 'approval', readStatus: 'all' })">审批消息</el-button>
            <el-button :type="queryParams.messageType === 'business' ? 'primary' : 'default'" @click="applyQuickFilter({ messageType: 'business', readStatus: 'all' })">业务提醒</el-button>
            <el-button :type="queryParams.messageType === 'abnormal' ? 'primary' : 'default'" @click="applyQuickFilter({ messageType: 'abnormal', readStatus: 'all' })">异常通知</el-button>
            <el-button :type="queryParams.messageType === 'announcement' ? 'primary' : 'default'" @click="applyQuickFilter({ messageType: 'announcement', readStatus: 'all' })">系统公告</el-button>
          </div>
        </div>
      </el-card>

      <el-form ref="queryRef" :model="queryParams" :inline="true" class="query-form">
        <el-form-item label="标题" prop="keyword"><el-input v-model="queryParams.keyword" placeholder="请输入消息标题或关键字" clearable style="width: 220px" @keyup.enter="handleQuery" /></el-form-item>
        <el-form-item label="类型" prop="messageType">
          <el-select v-model="queryParams.messageType" placeholder="全部类型" clearable style="width: 160px">
            <el-option label="审批消息" value="approval" /><el-option label="异常通知" value="abnormal" /><el-option label="业务提醒" value="business" /><el-option label="系统公告" value="announcement" /><el-option label="系统通知" value="system" />
          </el-select>
        </el-form-item>
        <el-form-item label="已读状态" prop="readStatus">
          <el-select v-model="queryParams.readStatus" placeholder="全部状态" style="width: 160px"><el-option label="全部" value="all" /><el-option label="未读" value="unread" /><el-option label="已读" value="read" /></el-select>
        </el-form-item>
        <el-form-item><el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button><el-button icon="Refresh" @click="resetQuery">重置</el-button></el-form-item>
      </el-form>

      <div class="list-header">
        <div><div class="list-header__title">消息列表</div><div class="list-header__desc">{{ listLeadText }}</div></div>
        <el-tag effect="plain" type="info">当前页 {{ messageRows.length }} 条 / 总计 {{ total }} 条</el-tag>
      </div>

      <div class="message-list" v-if="messageRows.length">
        <el-card v-for="item in messageRows" :key="`${item.messageSource}-${item.messageId}`" class="message-card" shadow="hover">
          <div class="message-card__layout">
            <div class="message-card__signal" :class="cardSignalClass(item)"></div>
            <div class="message-card__body">
              <div class="message-card__top">
                <div class="message-card__title-wrap"><span v-if="!item.readFlag" class="message-dot"></span><div class="message-card__title">{{ item.title || '未命名消息' }}</div></div>
                <el-space wrap>
                  <el-tag :type="resolveSourceMeta(item).tagType" effect="plain">{{ resolveSourceMeta(item).label }}</el-tag>
                  <el-tag :type="messageTypeTag(item.messageType)">{{ item.messageTypeLabel || '系统通知' }}</el-tag>
                  <el-tag v-if="item.supportsRead === false" type="warning" effect="dark">实时待办</el-tag>
                  <el-tag v-else-if="item.readFlag" type="info" effect="plain">已读</el-tag>
                  <el-tag v-else type="danger">未读</el-tag>
                </el-space>
              </div>
              <div class="message-card__meta"><span>发布时间 {{ formatTime(item.createTime) }}</span><span>发布人 {{ item.createBy || '系统' }}</span><span v-if="item.businessNo">业务单号 {{ item.businessNo }}</span><span>{{ messageEntryTag }}</span></div>
              <div class="message-card__content">{{ item.contentPreview || item.content || '暂无消息内容' }}</div>
              <div class="message-card__footer">
                <div class="message-card__hint">{{ item.supportsRead === false ? '这条消息来自实时待办，建议直接进入审批处理。' : resolveSourceMeta(item).hint }}</div>
                <div class="message-card__actions">
                  <el-button link type="primary" @click="openDetail(item)">查看详情</el-button>
                  <el-button v-if="item.routePath" link type="primary" @click="goToSource(item)">{{ item.actionLabel || '去处理' }}</el-button>
                  <el-button v-if="item.supportsRead !== false && !item.readFlag" link type="primary" @click="handleMarkRead(item)">标记已读</el-button>
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </div>
      <el-empty v-else description="暂无消息通知" />

      <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

      <el-drawer v-model="detailOpen" title="消息详情" size="50%">
        <template v-if="detailData">
          <div class="detail-header">
            <div><div class="detail-title">{{ detailData.title || '-' }}</div><div class="detail-source">{{ resolveSourceMeta(detailData).label }}</div></div>
            <el-space wrap>
              <el-tag :type="messageTypeTag(detailData.messageType)">{{ detailData.messageTypeLabel || '系统通知' }}</el-tag>
              <el-tag v-if="detailData.supportsRead === false" type="warning" effect="dark">实时待办</el-tag>
              <el-tag v-else :type="detailData.readFlag ? 'info' : 'danger'" effect="plain">{{ detailData.readFlag ? '已读' : '未读' }}</el-tag>
            </el-space>
          </div>
          <div class="detail-meta"><span>发布时间：{{ formatTime(detailData.createTime) }}</span><span>发布人：{{ detailData.createBy || '系统' }}</span><span v-if="detailData.businessNo">业务单号：{{ detailData.businessNo }}</span></div>
          <el-divider />
          <div class="detail-content" v-html="detailContentHtml"></div>
          <div class="detail-actions" v-if="detailData.routePath || (detailData.supportsRead !== false && !detailData.readFlag)">
            <el-button v-if="detailData.routePath" type="primary" @click="goToSource(detailData)">{{ detailData.actionLabel || '去处理' }}</el-button>
            <el-button v-if="detailData.supportsRead !== false && !detailData.readFlag" @click="handleMarkRead(detailData, true)">标记已读</el-button>
          </div>
        </template>
      </el-drawer>
    </div>
  </div>
</template>

<script setup name="MessageCenter">
import { computed, getCurrentInstance, onMounted, reactive, ref, toRefs, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getMessageDetail, listMessage, markAllMessageRead, markMessageRead } from '@/api/system/message'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()
const PREVIEW_LIMIT = 24

const loading = ref(false)
const total = ref(0)
const messageRows = ref([])
const boardPreviewRows = ref([])
const unreadPreviewRows = ref([])
const detailOpen = ref(false)
const detailData = ref(null)
const summaryState = reactive({ all: 0, unread: 0, approval: 0, abnormal: 0, business: 0, announcement: 0 })

const data = reactive({
  queryParams: { pageNum: 1, pageSize: 10, keyword: undefined, messageType: undefined, readStatus: 'all' }
})
const { queryParams } = toRefs(data)

const entrySource = computed(() => String(route.query.from || 'default'))
const messageEntryTag = computed(() => ({
  workbench: '来自首页工作台',
  productionDashboard: '来自生产驾驶舱',
  noticeAdmin: '来自公告管理',
  repairDetail: '来自整修流程',
  default: '统一消息入口'
}[entrySource.value] || '统一消息入口'))

const backEntry = computed(() => {
  if (entrySource.value === 'workbench') return { label: '返回首页工作台', path: '/workbench/overview' }
  if (entrySource.value === 'productionDashboard') return { label: '返回生产驾驶舱', path: '/production/dashboard' }
  if (entrySource.value === 'noticeAdmin') return { label: '返回公告管理', path: '/system/notice' }
  if (entrySource.value === 'repairDetail') return { label: '返回整修单', path: '/abnormal/repair' }
  return null
})

const unreadInsight = computed(() => ({
  todo: unreadPreviewRows.value.filter(isRealtimeTodo).length,
  approval: unreadPreviewRows.value.filter((item) => item.messageType === 'approval').length,
  abnormal: unreadPreviewRows.value.filter((item) => item.messageType === 'abnormal').length,
  business: unreadPreviewRows.value.filter((item) => item.messageType === 'business').length,
  announcement: unreadPreviewRows.value.filter((item) => item.messageType === 'announcement').length
}))

const summaryCards = computed(() => [
  { label: '全部消息', value: summaryState.all, active: queryParams.value.readStatus === 'all' && !queryParams.value.messageType, filter: { readStatus: 'all', messageType: undefined } },
  { label: '未读消息', value: summaryState.unread, active: queryParams.value.readStatus === 'unread', filter: { readStatus: 'unread', messageType: undefined } },
  { label: '审批消息', value: summaryState.approval, active: queryParams.value.messageType === 'approval', filter: { readStatus: 'all', messageType: 'approval' } },
  { label: '异常通知', value: summaryState.abnormal, active: queryParams.value.messageType === 'abnormal', filter: { readStatus: 'all', messageType: 'abnormal' } },
  { label: '业务提醒', value: summaryState.business, active: queryParams.value.messageType === 'business', filter: { readStatus: 'all', messageType: 'business' } },
  { label: '系统公告', value: summaryState.announcement, active: queryParams.value.messageType === 'announcement', filter: { readStatus: 'all', messageType: 'announcement' } }
])

const consoleCards = computed(() => [
  { key: 'unread', title: '未读清理', badge: `${summaryState.unread}`, description: unreadInsight.value.todo ? `有 ${unreadInsight.value.todo} 条实时待办混在未读里。` : '快速拉出所有未读消息。', actionText: '切到未读模式', tone: 'danger', active: queryParams.value.readStatus === 'unread' && !queryParams.value.messageType, filter: { readStatus: 'unread', messageType: undefined } },
  { key: 'approval', title: '审批处理', badge: `${summaryState.approval}`, description: unreadInsight.value.approval ? `当前预览到 ${unreadInsight.value.approval} 条未读审批。` : '聚焦审批链路统一处理。', actionText: '进入审批消息', tone: 'warning', active: queryParams.value.messageType === 'approval', filter: { readStatus: 'all', messageType: 'approval' } },
  { key: 'business', title: '业务推进', badge: `${summaryState.business}`, description: unreadInsight.value.business ? `采购、入库和 BOM 未读 ${unreadInsight.value.business} 条。` : '适合连续推进业务动作。', actionText: '查看业务提醒', tone: 'primary', active: queryParams.value.messageType === 'business', filter: { readStatus: 'all', messageType: 'business' } },
  { key: 'abnormal', title: '异常响应', badge: `${summaryState.abnormal}`, description: unreadInsight.value.abnormal ? `当前预览到 ${unreadInsight.value.abnormal} 条异常通知。` : '优先处理影响推进节奏的问题。', actionText: '切到异常通知', tone: 'danger', active: queryParams.value.messageType === 'abnormal', filter: { readStatus: 'all', messageType: 'abnormal' } },
  { key: 'announcement', title: '公告速览', badge: `${summaryState.announcement}`, description: unreadInsight.value.announcement ? `当前预览到 ${unreadInsight.value.announcement} 条未读公告。` : '适合集中浏览制度和通知。', actionText: '查看系统公告', tone: 'success', active: queryParams.value.messageType === 'announcement', filter: { readStatus: 'all', messageType: 'announcement' } },
  { key: 'all', title: '总览收件箱', badge: `${summaryState.all}`, description: '恢复完整视图，查看当前消息负载。', actionText: '回到全量消息', tone: 'info', active: queryParams.value.readStatus === 'all' && !queryParams.value.messageType, filter: { readStatus: 'all', messageType: undefined } }
])

const priorityQueue = computed(() => [...unreadPreviewRows.value].sort((left, right) => urgencyScore(right) - urgencyScore(left)).slice(0, 6))
const sourceGroups = computed(() => {
  const grouped = boardPreviewRows.value.reduce((accumulator, item) => {
    const meta = resolveSourceMeta(item)
    const current = accumulator[meta.key] || { key: meta.key, label: meta.label, filterPatch: meta.filterPatch, previewCount: 0, unreadCount: 0, weight: meta.weight || 0, items: [] }
    current.previewCount += 1
    if (!item.readFlag) current.unreadCount += 1
    current.items.push(item)
    accumulator[meta.key] = current
    return accumulator
  }, {})
  return Object.values(grouped).map((group) => ({ ...group, items: group.items.sort((left, right) => urgencyScore(right) - urgencyScore(left)).slice(0, 3) }))
    .sort((left, right) => right.unreadCount - left.unreadCount || right.previewCount - left.previewCount || right.weight - left.weight)
    .slice(0, 6)
})

const listLeadText = computed(() => {
  if (queryParams.value.readStatus === 'unread') return '正在查看未读消息，适合完成第一轮清理和标记。'
  if (queryParams.value.messageType === 'approval') return '正在查看审批消息，实时待办和待审批单据会优先出现。'
  if (queryParams.value.messageType === 'business') return '正在查看业务提醒，适合连续推进请购、采购、入库和 BOM 动作。'
  if (queryParams.value.messageType === 'abnormal') return '正在查看异常通知，建议优先处理影响推进节奏的问题。'
  if (queryParams.value.messageType === 'announcement') return '正在查看系统公告，适合集中浏览制度和通知变更。'
  return '当前展示消息中心全量列表，可继续结合搜索和类型筛选定位。'
})

const messageFocusText = computed(() => {
  if (entrySource.value === 'productionDashboard') return '当前从生产驾驶舱进入，建议先看异常通知、缺料提醒和待执行消息。'
  if (entrySource.value === 'workbench') return '当前从首页工作台进入，建议优先清理未读审批消息和关键业务提醒。'
  if (entrySource.value === 'repairDetail') return '当前从整修流程进入，建议优先查看整修状态变更、审批和验收相关通知。'
  if (queryParams.value.readStatus === 'unread') return `当前聚焦未读消息，共 ${summaryState.unread} 条。`
  if (queryParams.value.messageType === 'approval') return `当前聚焦审批消息，共 ${summaryState.approval} 条。`
  if (queryParams.value.messageType === 'announcement') return `当前聚焦系统公告，共 ${summaryState.announcement} 条。`
  if (queryParams.value.messageType === 'abnormal') return `当前聚焦异常通知，共 ${summaryState.abnormal} 条。`
  if (queryParams.value.messageType === 'business') return `当前聚焦业务提醒，共 ${summaryState.business} 条。`
  return `当前页统一承接业务提醒和系统公告，共 ${summaryState.all} 条消息。`
})

const detailContentHtml = computed(() => {
  if (!detailData.value?.content) return '<p>暂无内容</p>'
  const text = String(detailData.value.content)
  if (/<[a-z][\s\S]*>/i.test(text)) return text
  return `<p>${text.replace(/\n/g, '<br />')}</p>`
})

function formatTime(value) { return parseTime(value) || '-' }
function isRealtimeTodo(item) { return item?.supportsRead === false || item?.messageSource === 'todo' }
function messageTypeTag(value) { return { approval: 'warning', abnormal: 'danger', business: 'primary', announcement: 'success', system: 'info' }[value] || 'info' }

function resolveSourceMeta(item = {}) {
  if (item.messageSource === 'todo') return { key: 'todo', label: '实时待办', tagType: 'warning', hint: '建议直接进入审批列表完成当前节点。', filterPatch: { readStatus: 'all', messageType: 'approval' }, weight: 100 }
  if (item.messageSource === 'purchase_request') return { key: 'purchase_request', label: '采购申请', tagType: 'warning', hint: '这类消息适合连续处理待审批请购单。', filterPatch: { readStatus: 'all', messageType: 'approval' }, weight: 90 }
  if (item.messageSource === 'purchase_order') return { key: 'purchase_order', label: '采购订单', tagType: 'primary', hint: '建议尽快确认订单，避免影响后续到货。', filterPatch: { readStatus: 'all', messageType: 'business' }, weight: 80 }
  if (item.messageSource === 'material_inbound') return { key: 'material_inbound', label: '入库执行', tagType: 'success', hint: '这类消息通常意味着订单已到执行入库环节。', filterPatch: { readStatus: 'all', messageType: 'business' }, weight: 85 }
  if (item.messageSource === 'bom_pending_purchase') return { key: 'bom_pending_purchase', label: 'BOM 待采购', tagType: 'danger', hint: '建议回到 BOM 页面处理缺料和待采购项。', filterPatch: { readStatus: 'all', messageType: 'business' }, weight: 88 }
  if (item.messageType === 'announcement') return { key: 'announcement', label: '系统公告', tagType: 'success', hint: '适合集中浏览，不一定需要立刻处理。', filterPatch: { readStatus: 'all', messageType: 'announcement' }, weight: 40 }
  if (item.messageType === 'abnormal') return { key: 'abnormal', label: '异常通知', tagType: 'danger', hint: '建议优先处理异常和退回问题，避免阻断推进。', filterPatch: { readStatus: 'all', messageType: 'abnormal' }, weight: 92 }
  if (item.messageType === 'approval') return { key: 'approval', label: '审批提醒', tagType: 'warning', hint: '建议尽快进入对应业务单据，完成审批动作。', filterPatch: { readStatus: 'all', messageType: 'approval' }, weight: 76 }
  if (item.messageType === 'business') return { key: 'business', label: '业务提醒', tagType: 'primary', hint: '建议回到业务页面继续推进，不要停留在消息页。', filterPatch: { readStatus: 'all', messageType: 'business' }, weight: 70 }
  return { key: 'system', label: '系统通知', tagType: 'info', hint: '这类消息偏通知型，可根据影响范围安排处理顺序。', filterPatch: { readStatus: 'all', messageType: undefined }, weight: 30 }
}

function urgencyScore(item) {
  let score = item?.readFlag ? 0 : 20
  if (isRealtimeTodo(item)) score += 100
  if (item?.messageType === 'abnormal') score += 90
  if (item?.messageSource === 'bom_pending_purchase') score += 86
  if (item?.messageSource === 'material_inbound') score += 80
  if (item?.messageType === 'approval') score += 78
  if (item?.messageSource === 'purchase_order') score += 72
  if (item?.messageSource === 'purchase_request') score += 68
  if (item?.messageType === 'business') score += 58
  if (item?.messageType === 'announcement') score += 28
  return score
}

function urgencyLabel(item) {
  if (isRealtimeTodo(item)) return '立即处理'
  if (item?.messageType === 'abnormal') return '异常优先'
  if (item?.messageSource === 'bom_pending_purchase') return '缺料推进'
  if (item?.messageSource === 'material_inbound') return '入库跟进'
  if (item?.messageType === 'approval') return '审批待办'
  if (item?.messageType === 'business') return '业务推进'
  return '常规查看'
}

function urgencyTagType(item) {
  if (isRealtimeTodo(item)) return 'warning'
  if (item?.messageType === 'abnormal' || item?.messageSource === 'bom_pending_purchase') return 'danger'
  if (item?.messageType === 'approval') return 'warning'
  if (item?.messageType === 'business') return 'primary'
  return 'info'
}

function cardSignalClass(item) { return `signal-${resolveSourceMeta(item).tagType || 'info'}` }

async function getList() {
  loading.value = true
  try {
    const response = await listMessage(queryParams.value)
    messageRows.value = response?.rows || []
    total.value = Number(response?.total || 0)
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

async function refreshBoard() {
  const [allPreviewRes, unreadPreviewResData] = await Promise.all([
    listMessage({ pageNum: 1, pageSize: PREVIEW_LIMIT, readStatus: 'all' }),
    listMessage({ pageNum: 1, pageSize: PREVIEW_LIMIT, readStatus: 'unread' })
  ])
  boardPreviewRows.value = allPreviewRes?.rows || []
  unreadPreviewRows.value = unreadPreviewResData?.rows || []
}

async function refreshPage() { await Promise.all([getList(), refreshSummary(), refreshBoard()]) }

async function openDetail(row) {
  const response = await getMessageDetail({ messageSource: row.messageSource || 'notice', messageId: row.messageId })
  detailData.value = response?.data || row
  detailOpen.value = true
  if (detailData.value?.supportsRead !== false && !detailData.value?.readFlag) await handleMarkRead(detailData.value, true)
}

async function handleMarkRead(row, silent = false) {
  if (!row?.messageId || row?.readFlag || row?.supportsRead === false) return
  await markMessageRead({ messageSource: row.messageSource || 'notice', messageId: row.messageId })
  row.readFlag = true
  row.readTime = new Date().toISOString()
  if (detailData.value?.messageId === row.messageId) detailData.value = { ...detailData.value, readFlag: true, readTime: row.readTime }
  if (!silent) proxy?.$modal?.msgSuccess?.('已标记为已读')
  await refreshPage()
}

async function markAllRead() {
  await markAllMessageRead()
  await refreshPage()
  proxy?.$modal?.msgSuccess?.('已全部标记为已读')
}

function normalizeRouteLocation(row) { return row?.routePath ? { path: row.routePath, query: row.routeQuery || undefined } : null }

async function goToSource(row) {
  const location = normalizeRouteLocation(row)
  if (!location) return openDetail(row)
  if (!row.readFlag) await handleMarkRead(row, true)
  detailOpen.value = false
  await router.push(location)
}

async function handleMessageAction(row) { return row?.routePath ? goToSource(row) : openDetail(row) }

function handleQuery() {
  queryParams.value.pageNum = 1
  refreshPage()
}

function applyQuickFilter(patch = {}) {
  queryParams.value = { ...queryParams.value, ...patch, pageNum: 1 }
  refreshPage()
}

function clearQuickFocus() { applyQuickFilter({ readStatus: 'all', messageType: undefined }) }

function resetQuery() {
  proxy?.resetForm('queryRef')
  queryParams.value = { pageNum: 1, pageSize: 10, keyword: undefined, messageType: undefined, readStatus: 'all' }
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
  if (route.query.messageType) nextQuery.messageType = String(route.query.messageType)
  else if (route.query.noticeType) nextQuery.messageType = normalizeLegacyMessageType(String(route.query.noticeType))
  if (route.query.readStatus) nextQuery.readStatus = String(route.query.readStatus)
  else if (route.query.status === 'unread') nextQuery.readStatus = 'unread'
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
  () => `${route.query.t ?? ''}-${route.query.messageId ?? ''}-${route.query.noticeId ?? ''}-${route.query.autoOpen ?? ''}-${route.query.messageType ?? ''}-${route.query.readStatus ?? ''}-${route.query.from ?? ''}`,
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
  --mc-ink: #0f172a;
  --mc-subtle: #526071;
  --mc-line: rgba(15, 23, 42, 0.08);
  --mc-surface: rgba(255, 255, 255, 0.9);
  --mc-shadow: 0 18px 42px rgba(15, 23, 42, 0.08);
  min-height: calc(100vh - 84px);
  background:
    radial-gradient(circle at 0 0, rgba(248, 157, 66, 0.18), transparent 20%),
    radial-gradient(circle at 100% 0, rgba(14, 116, 144, 0.18), transparent 22%),
    linear-gradient(180deg, #f8fafc 0%, #eef3f7 48%, #f7f8fb 100%);
}

.message-shell,
.queue-list,
.domain-panel__list,
.message-list { display: grid; gap: 16px; }

.hero-card,
.console-card,
.queue-card,
.domain-card,
.guide-card,
.message-card {
  border: 1px solid rgba(255, 255, 255, 0.68);
  border-radius: 24px;
  background: var(--mc-surface);
  box-shadow: var(--mc-shadow);
  backdrop-filter: blur(12px);
}

.hero-card {
  position: relative;
  overflow: hidden;
  border: none;
  background: linear-gradient(135deg, rgba(8, 24, 41, 0.98), rgba(16, 62, 92, 0.94));
  box-shadow: 0 24px 60px rgba(8, 24, 41, 0.18);
}

.hero-card::before,
.hero-card::after {
  content: '';
  position: absolute;
  border-radius: 50%;
}

.hero-card::before {
  inset: auto -10% -45% auto;
  width: 320px;
  height: 320px;
  background: radial-gradient(circle, rgba(248, 157, 66, 0.34) 0%, rgba(248, 157, 66, 0) 72%);
}

.hero-card::after {
  inset: -20% auto auto -10%;
  width: 280px;
  height: 280px;
  background: radial-gradient(circle, rgba(94, 234, 212, 0.18) 0%, rgba(94, 234, 212, 0) 74%);
}

.hero-card :deep(.el-card__body),
.console-card :deep(.el-card__body),
.queue-card :deep(.el-card__body),
.domain-card :deep(.el-card__body),
.guide-card :deep(.el-card__body) {
  position: relative;
  z-index: 1;
  padding: 24px;
}

.hero-layout,
.board-grid { display: grid; gap: 16px; }

.hero-layout { grid-template-columns: minmax(0, 1.5fr) minmax(320px, 0.95fr); }
.board-grid { grid-template-columns: minmax(0, 1.45fr) minmax(320px, 0.9fr); }
.hero-main { display: flex; flex-direction: column; gap: 14px; }
.hero-summary,
.console-grid,
.domain-grid { display: grid; gap: 12px; }
.hero-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.console-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.domain-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }

.hero-eyebrow,
.hero-focus__label,
.console-tile__badge {
  width: fit-content;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
}

.hero-eyebrow {
  padding: 6px 12px;
  background: rgba(255, 255, 255, 0.12);
  color: rgba(255, 255, 255, 0.86);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.hero-title {
  color: #f8fafc;
  font-size: 32px;
  font-weight: 700;
  font-family: 'Bahnschrift', 'Microsoft YaHei UI', sans-serif;
  letter-spacing: 0.04em;
}

.hero-subtitle,
.hero-focus__text,
.console-tile__desc,
.queue-item__desc,
.domain-panel__item-desc,
.guide-card__desc,
.list-header__desc,
.message-card__content,
.message-card__hint,
.detail-content { line-height: 1.75; }

.hero-subtitle { color: rgba(226, 232, 240, 0.84); max-width: 720px; font-size: 14px; }
.hero-focus {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.1);
}
.hero-focus__label { padding: 4px 10px; background: rgba(248, 157, 66, 0.16); color: #ffd18f; white-space: nowrap; }
.hero-focus__text { color: rgba(241, 245, 249, 0.92); font-size: 13px; }
.hero-actions,
.guide-card__actions,
.queue-item__actions,
.message-card__actions,
.detail-actions { display: flex; gap: 12px; flex-wrap: wrap; }

.hero-summary__item,
.console-tile {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px 18px;
  border-radius: 20px;
  cursor: pointer;
  text-align: left;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease, background 0.2s ease;
}

.hero-summary__item {
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.08);
  color: #e2e8f0;
}

.hero-summary__item:hover,
.hero-summary__item.active,
.console-tile:hover,
.console-tile.active { transform: translateY(-2px); }

.hero-summary__item:hover,
.hero-summary__item.active { border-color: rgba(255, 209, 143, 0.5); background: rgba(255, 255, 255, 0.14); }
.hero-summary__label { font-size: 12px; color: rgba(226, 232, 240, 0.78); }
.hero-summary__value { font-size: 28px; font-weight: 700; color: #fff7ed; }

.section-head,
.queue-item__top,
.domain-panel__head,
.message-card__top,
.message-card__footer,
.detail-header,
.list-header { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; }

.section-head__title,
.guide-card__title,
.list-header__title { color: var(--mc-ink); font-size: 18px; font-weight: 700; }
.section-head__desc,
.queue-count,
.domain-panel__meta,
.guide-card__desc,
.list-header__desc,
.detail-source { color: var(--mc-subtle); font-size: 13px; }

.console-tile {
  border: 1px solid var(--mc-line);
  background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  color: var(--mc-ink);
}
.console-tile.active { box-shadow: 0 16px 30px rgba(15, 23, 42, 0.08); }
.console-tile__badge { min-width: 46px; padding: 5px 10px; }
.console-tile__title,
.domain-panel__title { font-size: 16px; font-weight: 700; color: var(--mc-ink); }
.console-tile__desc,
.domain-panel__item-desc,
.guide-card__desc,
.message-card__hint { color: var(--mc-subtle); font-size: 13px; }
.console-tile__action { color: #0f3d5c; font-size: 13px; font-weight: 600; }
.console-tile.primary .console-tile__badge { background: rgba(37, 99, 235, 0.12); color: #1d4ed8; }
.console-tile.warning .console-tile__badge { background: rgba(245, 158, 11, 0.14); color: #b45309; }
.console-tile.danger .console-tile__badge { background: rgba(239, 68, 68, 0.12); color: #b42318; }
.console-tile.success .console-tile__badge { background: rgba(16, 185, 129, 0.12); color: #047857; }
.console-tile.info .console-tile__badge { background: rgba(100, 116, 139, 0.12); color: #475569; }

.queue-item,
.domain-panel { padding: 16px; border-radius: 20px; border: 1px solid var(--mc-line); background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%); }
.queue-item__title,
.message-card__title,
.detail-title { color: var(--mc-ink); font-weight: 700; }
.queue-item__title { font-size: 15px; line-height: 1.6; }
.queue-item__meta,
.message-card__meta,
.detail-meta { display: flex; flex-wrap: wrap; gap: 12px; color: #98a2b3; font-size: 12px; }

.domain-panel__item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 12px;
  border-top: 1px dashed rgba(15, 23, 42, 0.08);
}
.domain-panel__item:first-child { padding-top: 0; border-top: none; }
.domain-panel__item-title { color: var(--mc-ink); font-size: 14px; font-weight: 600; line-height: 1.6; }
.domain-panel__item-side { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; white-space: nowrap; }
.domain-panel__item-time { color: #98a2b3; font-size: 12px; }

.message-card__layout { display: grid; grid-template-columns: 8px minmax(0, 1fr); gap: 16px; }
.message-card__signal { border-radius: 999px; background: #cbd5e1; }
.signal-warning { background: linear-gradient(180deg, #f59e0b 0%, #facc15 100%); }
.signal-danger { background: linear-gradient(180deg, #ef4444 0%, #fb7185 100%); }
.signal-primary { background: linear-gradient(180deg, #2563eb 0%, #38bdf8 100%); }
.signal-success { background: linear-gradient(180deg, #10b981 0%, #34d399 100%); }
.signal-info { background: linear-gradient(180deg, #64748b 0%, #94a3b8 100%); }
.message-card__body { display: flex; flex-direction: column; gap: 12px; }
.message-card__title-wrap { display: flex; align-items: center; gap: 10px; }
.message-dot { width: 10px; height: 10px; border-radius: 50%; background: #ef4444; box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.12); }
.message-card__title { font-size: 18px; line-height: 1.6; }
.message-card__content,
.detail-content { color: #344054; }

@media (max-width: 1280px) {
  .hero-layout, .board-grid { grid-template-columns: 1fr; }
  .domain-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 992px) {
  .console-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .domain-grid { grid-template-columns: 1fr; }
  .message-card__top, .message-card__footer, .detail-header { flex-direction: column; }
}

@media (max-width: 640px) {
  .hero-card :deep(.el-card__body),
  .console-card :deep(.el-card__body),
  .queue-card :deep(.el-card__body),
  .domain-card :deep(.el-card__body),
  .guide-card :deep(.el-card__body) { padding-left: 16px; padding-right: 16px; }
  .hero-summary, .console-grid { grid-template-columns: 1fr; }
  .domain-panel__item { flex-direction: column; }
  .domain-panel__item-side { align-items: flex-start; }
}
</style>
