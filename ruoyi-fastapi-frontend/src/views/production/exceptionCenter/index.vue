<template>
  <div class="exception-center-page">
    <section class="hero-panel">
      <div>
        <h1>零件状态查看</h1>
        <p>
          这版只做状态查看和异常留痕展示，不作为业务操作台。输入或定位到项目号、模具号、零件号后，
          页面展示当前状态、异常来源、关联单据、历史轨迹和处理留痕，后续动作交给 Agent 或业务流程执行。
        </p>
      </div>
      <div class="readonly-area">
        <span class="pill green">只读状态视图</span>
        <span>异常来源全量收口，当前页只展示命中结果</span>
      </div>
    </section>

    <section class="status-layout">
      <aside class="stack left-stack">
        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>查询对象</h2>
              <p>状态查看的唯一入口对象</p>
            </div>
            <span class="pill green">模具 + 零件</span>
          </div>
          <div class="panel-body query-body">
            <label>
              <span>项目号</span>
              <el-input v-model="partQuery.projectNo" placeholder="可选" clearable />
            </label>
            <label>
              <span>模具号</span>
              <el-input v-model="partQuery.moldNo" placeholder="请输入模具号" clearable />
            </label>
            <label>
              <span>零件号</span>
              <el-input v-model="partQuery.partNo" placeholder="请输入零件号" clearable />
            </label>
            <el-button type="primary" :loading="loadingPartState" @click="loadPartState">查询状态</el-button>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>当前状态包</h2>
              <p>不是单一状态，而是一组判断依据</p>
            </div>
            <span class="pill red" v-if="partState.currentExceptionStatus === '异常中'">异常命中</span>
            <span class="pill green" v-else>{{ partState.currentExceptionStatus || '未查询' }}</span>
          </div>
          <div class="panel-body status-pack">
            <div class="status-row">
              <b>主状态：{{ partState.currentMainStatus || '待查询' }}</b>
              <span>{{ statusPackText }}</span>
            </div>
            <div class="status-row">
              <b>业务阶段：{{ partState.currentBusinessStage || '-' }}</b>
              <span>{{ partState.currentOwnerDept || '查询后判断责任部门' }}</span>
            </div>
            <div class="status-row">
              <b>是否排产：{{ partState.needPlan ? '需要排产' : '暂不排产' }}</b>
              <span>未确认整修、返修或占用生产资源前，不自动进入排产。</span>
            </div>
            <div class="status-row">
              <b>Agent 建议：先查证据</b>
              <span>{{ firstSuggestion }}</span>
            </div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>Agent 后续定位</h2>
              <p>页面只展示结果，自动化在后台完成</p>
            </div>
            <span class="pill violet">未启航</span>
          </div>
          <div class="panel-body todo-list">
            <div>自动汇总证据：模具号、零件号、版本、单据号</div>
            <div>自动识别来源：采购、仓库、生产、试模、整修</div>
            <div>自动生成建议：是否需要整修、修模、改模或排产</div>
          </div>
        </div>
      </aside>

      <main class="stack">
        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>零件当前位置</h2>
              <p>一眼看清它在哪个业务阶段，以及异常是否覆盖了正常状态</p>
            </div>
            <span class="pill red" v-if="partState.currentMainStatus">{{ partState.currentMainStatus }}</span>
            <span class="pill" v-else>等待查询</span>
          </div>
          <div class="panel-body">
            <div class="current-state">
              <div class="current-title">{{ partState.currentMainStatus || '待查询' }}</div>
              <div class="current-tags">
                <span class="pill red" v-if="partState.currentExceptionStatus === '异常中'">异常状态：待核验</span>
                <span class="pill amber">正常阶段：{{ partState.currentBusinessStage || '待识别' }}</span>
                <span class="pill green">排产结论：{{ partState.needPlan ? '待确认' : '暂不进入' }}</span>
              </div>
            </div>
            <div class="node-grid">
              <div v-for="node in statusNodes" :key="node.key" class="state-node" :class="node.active ? 'active' : ''">
                <b>{{ node.title }}</b>
                <span>{{ node.desc }}</span>
              </div>
            </div>
            <div class="evidence-grid">
              <div>
                <span>来源系统</span>
                <b>{{ currentSourceLabel }}</b>
              </div>
              <div>
                <span>责任部门</span>
                <b>{{ partState.currentOwnerDept || currentOwnerDept || '-' }}</b>
              </div>
              <div>
                <span>异常入口</span>
                <b>{{ currentExceptionDoc }}</b>
              </div>
              <div>
                <span>升级条件</span>
                <b>确认补做、返修或修模改模</b>
              </div>
            </div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>历史轨迹</h2>
              <p>按时间记录状态来源，回答“它怎么走到现在这一步”</p>
            </div>
            <span class="pill blue">时间线</span>
          </div>
          <div class="panel-body">
            <el-timeline v-if="mergedHistory.length" class="history-line">
              <el-timeline-item
                v-for="item in mergedHistory"
                :key="`${item.eventType}-${item.eventTime}-${item.id || ''}`"
                :timestamp="item.eventTime || '-'"
                :type="timelineType(item.eventType)"
              >
                <div class="timeline-card">
                  <div>
                    <span class="pill blue">{{ traceEventLabel(item) }}</span>
                    <span class="pill" v-if="item.relatedDocNo">{{ item.relatedDocNo }}</span>
                  </div>
                  <b>{{ item.eventName || traceEventLabel(item) }}</b>
                  <p>{{ item.content || item.description || item.statusLabel || '-' }}</p>
                </div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-else class="history-empty" description="查询后显示轨迹" />
          </div>
        </div>
      </main>

      <aside class="stack right-stack">
        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>异常来源总览</h2>
              <p>静态展示全量来源，命中项高亮</p>
            </div>
            <span class="pill amber">全入口</span>
          </div>
          <div class="panel-body source-grid">
            <div v-for="item in sourceCards" :key="item.key" class="source-card" :class="item.hit ? 'hit' : ''">
              <b>{{ item.title }}</b>
              <span>{{ item.desc }}</span>
              <em v-if="item.count">{{ item.count }}</em>
            </div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <div>
              <h2>关联单据</h2>
              <p>状态判断的证据来源</p>
            </div>
            <span class="pill blue">证据链</span>
          </div>
          <div class="panel-body doc-list">
            <div v-for="item in partState.relatedDocs || []" :key="`${item.docType}-${item.docNo}`">
              <b>{{ item.docTypeLabel || item.docType }}</b>
              <span>{{ item.docNo || '-' }}</span>
              <em>{{ item.statusLabel || '-' }}</em>
            </div>
            <el-empty v-if="!partState.relatedDocs?.length" description="查询后显示关联单据" />
          </div>
        </div>
      </aside>
    </section>

    <section class="panel trace-panel">
      <div class="panel-head">
        <div>
          <h2>异常留痕</h2>
          <p>来自专门的异常留痕表，记录异常发生、受理、分流、处理和关闭</p>
        </div>
        <div class="trace-actions">
          <el-input
            v-model="traceKeyword"
            placeholder="搜索留痕内容 / 单据 / 操作人"
            clearable
            @clear="loadTraces"
            @keyup.enter="loadTraces"
          />
          <el-button :loading="loadingTraces" @click="loadTraces">刷新留痕</el-button>
        </div>
      </div>
      <div class="panel-body">
        <el-table :data="traceRows" v-loading="loadingTraces" row-key="id" size="small" class="trace-table">
          <el-table-column label="时间" prop="eventTime" width="160" />
          <el-table-column label="事件" width="130">
            <template #default="{ row }">
              <span class="pill blue">{{ traceEventLabel(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="对象" min-width="190">
            <template #default="{ row }">{{ [row.projectNo, row.moldNo, row.partNo].filter(Boolean).join(' / ') || '-' }}</template>
          </el-table-column>
          <el-table-column label="状态变化" width="150">
            <template #default="{ row }">{{ row.beforeStatus || '-' }} → {{ row.afterStatus || '-' }}</template>
          </el-table-column>
          <el-table-column label="关联单据" width="160">
            <template #default="{ row }">{{ row.relatedDocType || '-' }} / {{ row.relatedDocNo || '-' }}</template>
          </el-table-column>
          <el-table-column label="操作人" prop="operator" width="110" />
          <el-table-column label="内容" prop="content" min-width="260" show-overflow-tooltip />
          <el-table-column label="查看" width="90">
            <template #default="{ row }">
              <el-button v-if="row.exceptionId" link type="primary" @click="openExceptionDetail({ id: row.exceptionId })">详情</el-button>
              <span v-else>-</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </section>

    <el-dialog v-model="detailVisible" title="异常详情与留痕" width="860px" append-to-body>
      <el-descriptions v-if="detailRow" :column="2" border size="small">
        <el-descriptions-item label="异常来源">{{ detailRow.sourceTypeLabel || detailRow.sourceType || '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ detailRow.statusLabel || detailRow.status || '-' }}</el-descriptions-item>
        <el-descriptions-item label="项目号">{{ detailRow.projectNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="模具号">{{ detailRow.moldNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="零件号">{{ detailRow.partNo || detailRow.partId || '-' }}</el-descriptions-item>
        <el-descriptions-item label="责任部门">{{ detailRow.ownerDept || '-' }}</el-descriptions-item>
        <el-descriptions-item label="责任人">{{ detailRow.ownerUser || '-' }}</el-descriptions-item>
        <el-descriptions-item label="关联单据">{{ detailRow.relatedDocType || '-' }} / {{ detailRow.relatedDocNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="是否整修">{{ detailRow.needRepair ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="是否修模改模">{{ detailRow.needRemold ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="是否排产">{{ detailRow.needPlan ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="Agent建议">{{ detailRow.agentSuggestion || '-' }}</el-descriptions-item>
      </el-descriptions>
      <el-divider>异常留痕</el-divider>
      <el-timeline v-if="detailRow?.history?.length">
        <el-timeline-item v-for="item in detailRow.history" :key="item.id || `${item.eventType}-${item.eventTime}`" :timestamp="item.eventTime || '-'" :type="timelineType(item.eventType)">
          <b>{{ item.eventName || traceEventLabel(item) }}</b>
          <p class="timeline-desc">{{ item.content || item.description || '-' }}</p>
        </el-timeline-item>
      </el-timeline>
      <el-empty v-else description="暂无留痕" />
    </el-dialog>
  </div>
</template>

<script setup name="ExceptionCenter">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getExceptionCenterDetail, getPartState, listExceptionCenter, listExceptionTrace } from '@/api/production/exception'

const loadingExceptions = ref(false)
const loadingPartState = ref(false)
const loadingTraces = ref(false)
const exceptions = ref([])
const traceRows = ref([])
const detailVisible = ref(false)
const detailRow = ref(null)
const exceptionKeyword = ref('')
const exceptionStatus = ref('')
const exceptionSource = ref('')
const traceKeyword = ref('')
const partQuery = reactive({
  projectNo: '',
  moldNo: '',
  partNo: ''
})
const partState = reactive({
  projectNo: '',
  moldNo: '',
  partNo: '',
  currentMainStatus: '',
  currentBusinessStage: '',
  currentExceptionStatus: '',
  currentOwnerDept: '',
  lastRelatedDocType: '',
  lastRelatedDocNo: '',
  drawingNo: '',
  drawingVersion: '',
  ncProgramStatusLabel: '',
  needPlan: 0,
  history: [],
  relatedDocs: [],
  exceptionHits: [],
  agentSuggestions: []
})

const sourceDefinitions = [
  { key: 'design', title: '设计异常 / 设变', desc: '图纸修改、版本变更、资料交更' },
  { key: 'purchase', title: '采购异常', desc: '未下单、交期、供应商、订单版本' },
  { key: 'material', title: '原材料异常', desc: '材质、规格、数量、质量' },
  { key: 'hardware', title: '五金件异常', desc: '齐套率、料号、库存占用' },
  { key: 'warehouse', title: '仓库签收异常', desc: '送货数量、签收、入库复核' },
  { key: 'outsourcing', title: '委外异常', desc: '供应商加工、图纸、材料、延期' },
  { key: 'quality', title: '内部质量异常', desc: '品质判定、让步接收、损失追溯' },
  { key: 'production', title: '加工异常', desc: '工单挂起、派回、工序问题' },
  { key: 'assembly', title: '装配异常', desc: '装配失败、缺件、返修' },
  { key: 'trial', title: '试模异常', desc: '试模失败、整修、改模评估' },
  { key: 'scrap_rework', title: '零件报废 / 返修', desc: '重下达、返修插单、资源校验' },
  { key: 'manual', title: '人工跟进', desc: '沟通、扣费、延期统计、留痕' }
]

const currentException = computed(() => partState.exceptionHits?.[0] || null)
const currentOwnerDept = computed(() => currentException.value?.ownerDept || '')
const currentSourceLabel = computed(() => currentException.value?.sourceTypeLabel || currentException.value?.sourceType || '待识别')
const currentExceptionDoc = computed(() => {
  if (partState.lastExceptionId) return `EX-${partState.lastExceptionId}`
  return [partState.lastRelatedDocType, partState.lastRelatedDocNo].filter(Boolean).join(' / ') || '查询后显示'
})
const firstSuggestion = computed(() => {
  return partState.agentSuggestions?.[0]?.description || currentException.value?.agentSuggestion || '先核对采购单、图纸版本、供应商回传和到货通知。'
})
const statusPackText = computed(() => {
  if (!partState.currentMainStatus) return '输入模具号和零件号后生成状态包'
  return `上一正常状态为“${partState.currentBusinessStage || '待识别'}”，当前按证据判断。`
})
const statusNodes = computed(() => {
  const docs = partState.relatedDocs || []
  const hasDoc = (type) => docs.some((item) => item.docType === type)
  return [
    { key: 'design', title: '设计清单', desc: partState.drawingNo || '查询图纸版本', active: Boolean(partState.drawingNo || partState.drawingVersion) },
    { key: 'purchase', title: '采购下单', desc: partState.latestPurchaseStatus || '待查采购单', active: hasDoc('purchase_order') },
    { key: 'delivery', title: '物流在途', desc: partState.latestDeliveryNo || '待查到货通知', active: hasDoc('supplier_delivery') },
    { key: 'exception', title: '异常核验', desc: currentException.value?.subStatus || '检查异常命中', active: Boolean(currentException.value) },
    { key: 'stock', title: '入库复核', desc: partState.latestDeliveryArrivalStatus || '等待异常结论', active: partState.currentBusinessStage === '仓库' },
    { key: 'schedule', title: '排产执行', desc: partState.workOrderNo || '未形成资源任务', active: hasDoc('work_order') },
  ]
})
const sourceCards = computed(() => {
  const counts = {}
  exceptions.value.forEach((item) => {
    const key = item.sourceType || 'manual'
    counts[key] = (counts[key] || 0) + 1
  })
  return sourceDefinitions.map((item) => ({
    ...item,
    count: counts[item.key] || 0,
    hit: Boolean(counts[item.key]) || currentException.value?.sourceType === item.key
  }))
})
const mergedHistory = computed(() => {
  const history = partState.history || []
  const traces = traceRows.value || []
  return [...history, ...traces].slice(0, 30).sort((a, b) => String(a.eventTime || '').localeCompare(String(b.eventTime || '')))
})

function timelineType(eventType) {
  if (['exception', 'created', 'process', 'progress'].includes(eventType)) return 'danger'
  if (['repair_order', 'close', 'create_repair_order'].includes(eventType)) return 'warning'
  return 'primary'
}

function traceEventLabel(row) {
  return {
    created: '异常建立',
    accepted: '异常受理',
    route: '异常分流',
    assign: '责任指派',
    process: '处理记录',
    progress: '处理进展',
    close: '异常关闭',
    create_repair_order: '转整修单',
    auto_schedule: '自动排产通知',
    exception: '异常命中',
    work_order: '生产工单',
    repair_order: '整修单',
  }[row?.eventType] || row?.eventName || '状态记录'
}

function buildQueryKeyword() {
  return exceptionKeyword.value || [partQuery.projectNo, partQuery.moldNo, partQuery.partNo].filter(Boolean).join(' ')
}

async function loadExceptions() {
  loadingExceptions.value = true
  try {
    const response = await listExceptionCenter({
      keyword: buildQueryKeyword() || undefined,
      status: exceptionStatus.value || undefined,
      sourceType: exceptionSource.value || undefined,
      limit: 200
    })
    exceptions.value = response.rows || []
  } finally {
    loadingExceptions.value = false
  }
}

async function loadTraces() {
  loadingTraces.value = true
  try {
    const response = await listExceptionTrace({
      projectNo: partQuery.projectNo || undefined,
      moldNo: partQuery.moldNo || undefined,
      partNo: partQuery.partNo || undefined,
      keyword: traceKeyword.value || undefined,
      limit: 120
    })
    traceRows.value = response.rows || []
  } finally {
    loadingTraces.value = false
  }
}

async function loadPartState() {
  if (!partQuery.moldNo && !partQuery.partNo) {
    ElMessage.warning('请至少输入模具号或零件号')
    return
  }
  loadingPartState.value = true
  try {
    const response = await getPartState({
      projectNo: partQuery.projectNo || undefined,
      moldNo: partQuery.moldNo || undefined,
      partNo: partQuery.partNo || undefined
    })
    Object.assign(partState, response.data || {})
    await Promise.all([loadExceptions(), loadTraces()])
  } finally {
    loadingPartState.value = false
  }
}

async function openExceptionDetail(row) {
  const response = await getExceptionCenterDetail(row.id)
  detailRow.value = response.data || null
  detailVisible.value = true
}

onMounted(() => {
  loadExceptions()
  loadTraces()
})
</script>

<style lang="scss" scoped>
.exception-center-page {
  min-height: calc(100vh - 84px);
  padding: 6px 6px 12px;
  color: #1d1f23;
  background: #fff;
  box-sizing: border-box;

  --paper: #fff;
  --line: #d9dee8;
  --muted: #6e7075;
  --green: #2f6f61;
  --green-soft: #e3f1ec;
  --blue: #385f8f;
  --blue-soft: #e5edf7;
  --amber: #bd7d1b;
  --amber-soft: #f6e7ca;
  --red: #b55244;
  --red-soft: #f4ded9;
  --violet: #6b5b95;
  --violet-soft: #ebe6f3;
}

.hero-panel,
.panel {
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--paper);
  box-shadow: 0 14px 36px rgba(48, 42, 32, 0.08);
}

.hero-panel {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 16px;
  align-items: start;
  margin: 0 12px;
  padding: 14px;

  h1 {
    margin: 0 0 6px;
    font-size: 26px;
    line-height: 1.2;
  }

  p {
    max-width: 980px;
    margin: 0;
    color: var(--muted);
    font-size: 13px;
    line-height: 1.7;
  }
}

.readonly-area {
  display: grid;
  gap: 8px;
  justify-items: end;
  color: var(--muted);
  font-size: 12px;
  min-width: 260px;
  text-align: right;
}

.status-layout {
  display: grid;
  grid-template-columns: 380px minmax(0, 1fr) 380px;
  gap: 12px !important;
  width: auto;
  margin: 10px 12px 0;
  padding: 0;
  align-items: start;
  box-sizing: border-box;
}

.stack {
  display: grid;
  gap: 8px;
  background: transparent;
  width: 100%;
  min-width: 0;
  justify-self: stretch;
  align-content: start;
}

.left-stack,
.right-stack,
.status-layout > main {
  width: auto;
  min-width: 0;
}

.left-stack,
.right-stack {
  padding: 0 !important;
  margin: 0 !important;
  background: transparent !important;
  border-radius: 0;
  line-height: normal;
}

.left-stack {
  grid-column: 1;
}

.status-layout > main {
  grid-column: 2;
}

.right-stack {
  grid-column: 3;
}

.panel {
  overflow: hidden;
  width: 100%;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 11px 12px 9px;
  border-bottom: 1px solid rgba(217, 209, 192, 0.82);

  h2 {
    margin: 0;
    font-size: 16px;
    line-height: 1.25;
  }

  p {
    margin: 4px 0 0;
    color: var(--muted);
    font-size: 12px;
    line-height: 1.5;
  }
}

.panel-body {
  padding: 11px 12px 12px;
}

.history-empty {
  min-height: 210px;
  padding: 22px 0;
}

.history-empty :deep(.el-empty__image) {
  width: 120px;
}

.pill {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: #fff;
  color: var(--muted);
  padding: 6px 9px;
  font-size: 12px;
  font-style: normal;
  line-height: 1;
  white-space: nowrap;

  &.green { background: var(--green-soft); border-color: rgba(47, 111, 97, 0.2); color: var(--green); }
  &.blue { background: var(--blue-soft); border-color: rgba(56, 95, 143, 0.18); color: var(--blue); }
  &.amber { background: var(--amber-soft); border-color: rgba(189, 125, 27, 0.18); color: #895815; }
  &.red { background: var(--red-soft); border-color: rgba(181, 82, 68, 0.2); color: var(--red); }
  &.violet { background: var(--violet-soft); border-color: rgba(107, 91, 149, 0.18); color: var(--violet); }
}

.query-body {
  display: grid;
  gap: 12px;

  label {
    display: grid;
    grid-template-columns: 84px 1fr;
    gap: 10px;
    align-items: center;

    span {
      color: var(--muted);
      font-size: 12px;
    }
  }
}

.status-pack,
.todo-list {
  display: grid;
  gap: 10px;
}

.status-row,
.todo-list div,
.doc-list div {
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fff;
  padding: 11px 12px;
}

.status-row {
  display: grid;
  gap: 5px;

  b {
    font-size: 13px;
  }

  span {
    color: var(--muted);
    font-size: 12px;
    line-height: 1.5;
  }
}

.current-state {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-end;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.current-title {
  font-size: 38px;
  line-height: 1;
  font-weight: 800;
}

.current-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.node-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(84px, 1fr));
  gap: 6px;
}

.state-node {
  min-height: 76px;
  padding: 11px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fff;
  display: grid;
  gap: 8px;

  &.active {
    background: var(--green-soft);
    border-color: rgba(47, 111, 97, 0.24);
  }

  b {
    font-size: 13px;
  }

  span {
    color: var(--muted);
    font-size: 12px;
    line-height: 1.4;
  }
}

.evidence-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
  margin-top: 8px;

  div {
    display: grid;
    gap: 8px;
    border: 1px solid var(--line);
    border-radius: 10px;
    background: #fff;
    padding: 12px;
  }

  span {
    color: var(--muted);
    font-size: 12px;
  }

  b {
    font-size: 13px;
    line-height: 1.4;
  }
}

.history-line {
  padding-left: 4px;
}

.timeline-card {
  display: grid;
  gap: 8px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fff;
  padding: 12px;

  div {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  p {
    margin: 0;
    color: var(--muted);
    font-size: 12px;
    line-height: 1.6;
  }
}

.source-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}

.source-card {
  position: relative;
  min-width: 0;
  min-height: 78px;
  display: grid;
  gap: 6px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fff;
  padding: 10px;

  &.hit {
    background: var(--red-soft);
    border-color: rgba(181, 82, 68, 0.24);
  }

  b {
    min-width: 0;
    font-size: 13px;
    overflow-wrap: anywhere;
  }

  span {
    min-width: 0;
    color: var(--muted);
    font-size: 12px;
    line-height: 1.4;
    overflow-wrap: anywhere;
  }

  em {
    position: absolute;
    top: 8px;
    right: 9px;
    min-width: 20px;
    height: 20px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 999px;
    background: var(--red);
    color: #fff;
    font-size: 12px;
    font-style: normal;
  }
}

.doc-list {
  display: grid;
  gap: 9px;

  div {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 6px 10px;
    align-items: center;
  }

  span {
    color: var(--muted);
    font-size: 12px;
  }

  em {
    color: var(--muted);
    font-size: 12px;
    font-style: normal;
  }
}

.trace-panel {
  margin-top: 14px;
}

.trace-actions {
  display: flex;
  gap: 8px;
  width: min(520px, 100%);

  .el-input {
    flex: 1;
  }
}

.trace-table {
  border-radius: 10px;
  overflow: hidden;
}

.timeline-desc {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
}

:deep(.el-input__wrapper),
:deep(.el-button) {
  border-radius: 10px;
}

:deep(.el-table) {
  --el-table-header-bg-color: #fbf8f1;
  --el-table-border-color: rgba(217, 209, 192, 0.78);
}

@media (max-width: 1500px) {
  .status-layout {
    grid-template-columns: 360px minmax(0, 1fr) 360px;
    gap: 12px;
  }

  .node-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 1180px) {
  .status-layout {
    grid-template-columns: minmax(280px, 320px) minmax(0, 1fr);
    width: 100%;
    margin: 10px 0 0;
  }

  .right-stack {
    grid-column: 1 / -1;
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 900px) {
  .exception-center-page {
    padding: 6px 6px 10px;
  }

  .hero-panel {
    padding: 12px 10px;
  }

  .panel-head {
    padding: 10px;
  }

  .panel-body {
    padding: 10px;
  }

  .hero-panel,
  .status-layout,
  .right-stack,
  .evidence-grid {
    grid-template-columns: 1fr;
    width: 100%;
    margin-left: 0;
    margin-right: 0;
  }

  .readonly-area {
    justify-items: start;
    text-align: left;
  }

  .node-grid,
  .source-grid {
    grid-template-columns: 1fr 1fr;
  }

  .trace-actions {
    flex-direction: column;
  }
}
</style>
