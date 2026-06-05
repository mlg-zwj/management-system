<template>
   <div class="app-container">
      <div v-if="fromWorkbench" class="mb8">
         <el-button @click="router.push(ENTRUST_PROCESSOR_PATH)">返回工作台</el-button>
      </div>
      <el-form :inline="true" :model="queryParams" class="mb8">
         <el-form-item label="状态">
            <el-select v-model="queryParams.status" placeholder="全部" clearable style="width:160px">
               <el-option label="待填写" value="sent" />
               <el-option label="填写中" value="draft_quoted" />
               <el-option label="已报价" value="quoted" />
               <el-option label="已拒绝" value="declined" />
            </el-select>
         </el-form-item>
         <el-form-item>
            <el-button type="primary" icon="Search" @click="loadList">搜索</el-button>
            <el-button icon="Refresh" @click="queryParams.status = ''; loadList()">重置</el-button>
         </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="filteredList">
         <el-table-column label="询价标题" prop="title" :show-overflow-tooltip="true" min-width="180" />
         <el-table-column label="客户" prop="customer_name" width="140" />
         <el-table-column label="订单号" prop="order_no" width="120" />
         <el-table-column label="询价日期" prop="inquiry_date" width="110" align="center" />
         <el-table-column label="截止日期" prop="deadline" width="110" align="center" />
         <el-table-column label="交付日期" prop="delivery_date" width="110" align="center" />
         <el-table-column label="备料情况" align="center" width="110">
            <template #default="scope">
               <el-tag v-if="scope.row.material_preparation === 'supplier'" type="warning" size="small">加工方备料</el-tag>
               <el-tag v-else type="success" size="small">我方备料</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="状态" align="center" width="100">
            <template #default="scope">
               <el-tag v-if="scope.row.invitation_status === 'sent'" type="info">待填写</el-tag>
               <el-tag v-else-if="scope.row.invitation_status === 'draft_quoted'" type="warning">填写中</el-tag>
               <el-tag v-else-if="scope.row.invitation_status === 'quoted'" type="success">已报价</el-tag>
               <el-tag v-else-if="scope.row.invitation_status === 'declined'" type="danger">已拒绝</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="导出" align="center" width="120">
            <template #default="scope">
               <el-dropdown @command="(cmd) => handleExport(cmd, scope.row)">
                  <el-button link type="primary" icon="Download">导出<el-icon class="el-icon--right"><arrow-down /></el-icon></el-button>
                  <template #dropdown>
                     <el-dropdown-menu>
                        <el-dropdown-item command="inquiry">询价单</el-dropdown-item>
                        <el-dropdown-item command="quotation">报价单</el-dropdown-item>
                        <el-dropdown-item command="drawings">导出所有图纸</el-dropdown-item>
                     </el-dropdown-menu>
                  </template>
               </el-dropdown>
            </template>
         </el-table-column>
         <el-table-column label="操作" align="center" width="280">
            <template #default="scope">
               <template v-if="scope.row.invitation_status === 'sent' || scope.row.invitation_status === 'draft_quoted'">
                  <el-button link type="primary" @click="openQuoteForm(scope.row)" v-hasPermi="['entrust:inquiry:edit']">填写报价</el-button>
                  <el-button link type="danger" @click="openDeclineDialog(scope.row)" v-hasPermi="['entrust:inquiry:decline']">拒绝</el-button>
               </template>
               <template v-if="scope.row.invitation_status === 'draft_quoted'">
                  <el-button link type="success" @click="doSendQuote(scope.row)" v-hasPermi="['entrust:inquiry:accept']">发送报价</el-button>
               </template>
               <template v-if="scope.row.invitation_status === 'quoted'">
                  <span style="color:#67C23A;margin-right:8px">已发送</span>
               </template>
               <template v-if="scope.row.invitation_status === 'declined'">
                  <span style="color:#F56C6C;margin-right:8px">已拒绝</span>
               </template>
               <el-button link type="warning" @click="goChat(scope.row)">对话</el-button>
            </template>
         </el-table-column>
      </el-table>

      <!-- 填写报价对话框 -->
      <el-dialog
         title="填写报价"
         v-model="quoteFormOpen"
         class="quote-dialog-compact"
         append-to-body
         top="2vh"
         destroy-on-close
         align-center
      >
         <div class="quote-dialog-body">
            <el-descriptions :column="3" border size="small" class="quote-desc">
               <el-descriptions-item label="客户">{{ quoteFormInquiry.customer_name || '-' }}</el-descriptions-item>
               <el-descriptions-item label="订单号">{{ quoteFormInquiry.order_no || '-' }}</el-descriptions-item>
               <el-descriptions-item label="交付日期">{{ quoteFormInquiry.delivery_date || '-' }}</el-descriptions-item>
               <el-descriptions-item label="截止日期">{{ quoteFormInquiry.deadline || '-' }}</el-descriptions-item>
               <el-descriptions-item label="询价日期">{{ quoteFormInquiry.inquiry_date || '-' }}</el-descriptions-item>
               <el-descriptions-item label="备料情况">
                  <el-tag v-if="quoteFormInquiry.material_preparation === 'supplier'" type="warning" size="small">加工方备料</el-tag>
                  <el-tag v-else type="success" size="small">我方备料</el-tag>
               </el-descriptions-item>
            </el-descriptions>

            <div class="quote-mode-bar">
               <span class="quote-mode-label">报价方式：</span>
               <el-radio-group v-model="quoteMode" size="small" @change="onQuoteModeChange">
                  <el-radio-button label="item">分项报价</el-radio-button>
                  <el-radio-button label="lump">整单总价</el-radio-button>
               </el-radio-group>
               <div v-if="quoteMode === 'lump'" class="lump-sum-input">
                  <span>整单总价(元)：</span>
                  <el-input-number
                     v-model="lumpSumPrice"
                     :min="0"
                     :precision="2"
                     controls-position="right"
                     placeholder="填写含税总价"
                     style="width: 200px"
                  />
               </div>
               <div v-else class="quote-sum-preview">
                  报价合计：<strong class="sum-red">{{ grandTotal }}</strong> 元
               </div>
            </div>

            <div class="quote-table-scroll">
               <div class="quote-table-wrap" :class="{ 'mode-lump': quoteMode === 'lump', 'hide-ref': !showRefCols }">
                  <div class="qt-header">
                     <span class="qc-mold-code">模具号</span>
                     <span class="qc-part-no">零件编号</span>
                     <span class="qc-part-name">零件名称</span>
                     <span class="qc-material">材料</span>
                     <span class="qc-qty">数量</span>
                     <span class="qc-spec">规格</span>
                     <span class="qc-process">所需工艺</span>
                     <span v-if="showRefCols" class="qc-ref-price">参考加工费</span>
                     <span v-if="showRefCols" class="qc-ref-heat">参考热处理费</span>
                     <span v-if="showRefCols" class="qc-ref-unit">参考单价</span>
                     <span v-if="showRefCols" class="qc-ref-total">参考合计</span>
                     <span v-if="quoteMode === 'item'" class="qc-price">单价(元)</span>
                     <span v-if="quoteMode === 'item'" class="qc-total">总计(元)</span>
                     <span class="qc-drawing">图纸</span>
                  </div>
                  <div v-for="(item, idx) in quoteLines" :key="idx" class="qt-row quote-data-row">
                     <span class="qc-mold-code">{{ item.mold_code || '-' }}</span>
                     <span class="qc-part-no">{{ item.part_no }}</span>
                     <span class="qc-part-name">{{ item.part_name }}</span>
                     <span class="qc-material">{{ item.material }}</span>
                     <span class="qc-qty">{{ item.qty }}</span>
                     <span class="qc-spec">{{ item.spec }}</span>
                     <span class="qc-process">
                        <el-tag v-for="p in (item.processes || [])" :key="p" size="small" class="mr4">{{ p }}</el-tag>
                     </span>
                     <span v-if="showRefCols" class="qc-ref-price">{{ item.processing_fee || '-' }}</span>
                     <span v-if="showRefCols" class="qc-ref-heat">{{ item.heat_treatment_fee || '-' }}</span>
                     <span v-if="showRefCols" class="qc-ref-unit">{{ item.unit_price_ref || '-' }}</span>
                     <span v-if="showRefCols" class="qc-ref-total">{{ item.total_amount || '-' }}</span>
                     <span v-if="quoteMode === 'item'" class="qc-price">
                        <el-input-number
                           v-model="item.unit_price"
                           :min="0"
                           :precision="2"
                           size="small"
                           controls-position="right"
                           class="quote-num-input"
                           placeholder="单价"
                           @change="() => onUnitPriceChange(item)"
                        />
                     </span>
                     <span v-if="quoteMode === 'item'" class="qc-total cell-num cell-total">{{ formatLineTotal(item) }}</span>
                     <span class="qc-drawing">
                        <el-button v-if="item._matchedDrawing" link type="warning" size="small" @click="previewDrawing(item._matchedDrawing)">预览</el-button>
                        <el-button v-if="item._matchedDrawing" link type="primary" size="small" @click="downloadDrawing(item._matchedDrawing.id)">下载</el-button>
                        <span v-if="!item._matchedDrawing" class="no-drawing">无</span>
                     </span>
                  </div>
                  <div class="qt-row qt-total-row">
                     <span class="qc-mold-code"></span>
                     <span class="qc-part-no"></span>
                     <span class="qc-part-name"></span>
                     <span class="qc-material"></span>
                     <span class="qc-qty"></span>
                     <span class="qc-spec"></span>
                     <span class="qc-process col-total-label">{{ quoteMode === 'lump' ? '' : '合计' }}</span>
                     <span v-if="showRefCols" class="qc-ref-price"></span>
                     <span v-if="showRefCols" class="qc-ref-heat"></span>
                     <span v-if="showRefCols" class="qc-ref-unit"></span>
                     <span v-if="showRefCols && quoteMode === 'item'" class="qc-ref-total cell-num ref-sum">参考 {{ refGrandTotal }}</span>
                     <span v-if="quoteMode === 'item'" class="qc-price"></span>
                     <span v-if="quoteMode === 'item'" class="qc-total cell-num sum-red">{{ grandTotal }}</span>
                     <span v-if="quoteMode === 'lump'" class="qc-lump-total cell-num sum-red">合计：{{ grandTotal }} 元</span>
                     <span class="qc-drawing"></span>
                  </div>
               </div>
            </div>

            <div class="quote-footer-meta">
               <el-checkbox v-model="showRefCols" size="small">显示参考价列</el-checkbox>
               <span class="inquiry-note-inline">分项：填单价自动算总计；整单总价：只填上方总价。单价为 0 时保存/发送会提示确认。</span>
            </div>
            <el-input v-model="quoteNote" type="textarea" :rows="1" placeholder="备注（选填）" class="quote-remark" />
         </div>
         <template #footer>
            <el-button type="success" @click="sendFromForm">发送报价</el-button>
            <el-button type="primary" @click="saveDraftQuote">保存草稿</el-button>
            <el-button @click="quoteFormOpen = false">关闭</el-button>
         </template>
      </el-dialog>

      <!-- 拒绝对话框 -->
      <el-dialog title="拒绝询价" v-model="declineOpen" width="450px" append-to-body>
         <el-form label-width="80px">
            <el-form-item label="拒绝备注">
               <el-input v-model="declineRemark" type="textarea" :rows="3" placeholder="请填写拒绝理由" />
            </el-form-item>
         </el-form>
         <template #footer>
            <el-button type="danger" @click="doDecline">确认拒绝</el-button>
            <el-button @click="declineOpen = false">取消</el-button>
         </template>
      </el-dialog>

      <!-- 图纸预览 -->
      <DxfPreview v-model="drawingPreviewVisible" :drawing-id="drawingPreviewId" :file-name="drawingPreviewName" />
   </div>
</template>

<script setup name="Quotation">
import { ref, computed, onMounted, onActivated, onDeactivated } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getMyInvitations, saveDraftQuote as apiSaveDraft, submitQuote, declineInvitation } from '@/api/entrust/inquiry'
import * as XLSX from 'xlsx-js-style'
import DxfPreview from '@/components/DxfPreview/index.vue'
import { ENTRUST_CHAT_PATH, ENTRUST_PROCESSOR_PATH } from '@/utils/entrustRoutes'

const router = useRouter()
const route = useRoute()
const { proxy } = getCurrentInstance()
const loading = ref(false)
const list = ref([])
const queryParams = ref({ status: '' })
let lastInvitationCount = 0

const fromWorkbench = computed(() => route.path.includes('processor-quotation'))

const filteredList = computed(() => {
   if (!queryParams.value.status) return list.value
   return list.value.filter(i => i.invitation_status === queryParams.value.status)
})

function tryOpenFromQuery() {
   const id = route.query.invitation_id
   if (!id) return
   const inv = list.value.find((i) => String(i.invitation_id) === String(id))
   if (!inv) return
   if (inv.invitation_status === 'sent' || inv.invitation_status === 'draft_quoted') {
      openQuoteForm(inv)
   }
}

async function loadList(silent) {
   loading.value = !silent
   try {
      const res = await getMyInvitations()
      if (res.code === 200) {
         const newList = res.data || []
         // 弹窗提示：如果有新的待处理邀请
         const newPending = newList.filter(i => i.invitation_status === 'sent')
         if (lastInvitationCount > 0 && newPending.length > lastInvitationCount && silent) {
            ElNotification({
               title: '新询价通知',
               message: `您收到 ${newPending.length - lastInvitationCount} 条新的询价邀请，请及时处理`,
               type: 'warning',
               duration: 0,
            })
         }
         lastInvitationCount = newPending.length
         list.value = newList
         tryOpenFromQuery()
      }
   } catch (e) {
      list.value = []
   }
   loading.value = false
}

// 轮询检查新询价（每30秒）
let pollTimer = null
function startPolling() {
   pollTimer = setInterval(() => { loadList(true) }, 30000)
}
function stopPolling() {
   if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
}

// ---- 对话跳转 ----
function goChat(row) {
   // 传递 created_by（询价发送者 user_id），加工方自动连接到该用户
   router.push({ path: ENTRUST_CHAT_PATH, query: { our_user_id: row.created_by } })
}

// ---- 图纸收集与批量下载 ----
function collectDrawingsForExport(row) {
   const all = (row.project_drawings || []).filter((d) => d.id)
   const scope = row.scope_json || []
   if (!scope.length) return all

   const matched = []
   const seen = new Set()
   for (const part of scope) {
      const partNo = String(part.part_no || part.part_code || '').toUpperCase()
      if (!partNo) continue
      for (const d of all) {
         const pc = String(d.part_code || '').toUpperCase()
         if (pc.startsWith(partNo) && !seen.has(d.id)) {
            seen.add(d.id)
            matched.push(d)
         }
      }
   }
   return matched.length ? matched : all
}

async function exportAllDrawings(row) {
   const drawings = collectDrawingsForExport(row)
   if (!drawings.length) {
      proxy.$modal.msgWarning('暂无可用图纸')
      return
   }
   const ids = drawings.map((d) => d.id)
   const zipLabel = (row.title || '询价图纸').replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)
   proxy.$modal.loading(`正在打包 ${ids.length} 个图纸…`)
   try {
      const { getToken } = await import('@/utils/auth')
      const { downloadDrawingsBatchUrl } = await import('@/api/entrust/drawing')
      const baseURL = import.meta.env.VITE_APP_BASE_API
      const token = getToken()
      const url = `${baseURL}${downloadDrawingsBatchUrl(ids, zipLabel)}`
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) {
         const err = await res.json().catch(() => ({}))
         throw new Error(err.msg || '打包下载失败')
      }
      const blob = await res.blob()
      const disposition = res.headers.get('Content-Disposition') || ''
      const filename = disposition.match(/filename\*=UTF-8''([^;]+)/)?.[1]
         || disposition.match(/filename="?([^";\n]+)"?/)?.[1]
         || `${zipLabel}_图纸.zip`
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = decodeURIComponent(filename)
      a.click()
      URL.revokeObjectURL(a.href)
      proxy.$modal.msgSuccess(`已导出 ${ids.length} 个图纸`)
   } catch (e) {
      proxy.$modal.msgWarning(e.message || '导出图纸失败')
   } finally {
      proxy.$modal.closeLoading()
   }
}

function downloadDrawing(drawingId) {
   import('@/utils/auth').then(({ getToken }) => {
      const baseURL = import.meta.env.VITE_APP_BASE_API
      const token = getToken()
      fetch(`${baseURL}/entrust/drawing/download/${drawingId}`, {
         headers: { 'Authorization': `Bearer ${token}` }
      }).then(res => {
         if (!res.ok) throw new Error('下载失败')
         const disposition = res.headers.get('Content-Disposition') || ''
         const filename = disposition.match(/filename\*?=(?:UTF-8'')?["']?([^;"'\n]+)/)?.[1]
            || disposition.match(/filename="?([^";\n]+)"?/)?.[1]
            || 'drawing.dwg'
         return res.blob().then(blob => ({ blob, filename: decodeURIComponent(filename) }))
      }).then(({ blob, filename }) => {
         const url = URL.createObjectURL(blob)
         const a = document.createElement('a')
         a.href = url
         a.download = filename
         a.click()
         URL.revokeObjectURL(url)
      }).catch(() => {
         proxy.$modal.msgWarning('图纸下载失败')
      })
   })
}

// ---- 图纸预览 ----
const drawingPreviewVisible = ref(false)
const drawingPreviewId = ref(null)
const drawingPreviewName = ref('')

function previewDrawing(drawing) {
   drawingPreviewId.value = drawing.id
   drawingPreviewName.value = drawing.file_name || drawing.part_code || '图纸'
   drawingPreviewVisible.value = true
}

// ---- 填写报价 ----
const QUOTE_META_PART_NO = '__QUOTE_META__'
const quoteFormOpen = ref(false)
const quoteFormInquiry = ref({})
const quoteLines = ref([])
const quoteNote = ref('')
const currentInvitationId = ref(null)
const quoteFormDrawings = ref([])
const quoteMode = ref('item')
const lumpSumPrice = ref(0)
const showRefCols = ref(false)

function lineQty(item) {
   const q = Number(item?.qty)
   return Number.isFinite(q) && q > 0 ? q : 1
}

function calcLineTotal(item) {
   const unit = Number(item?.unit_price) || 0
   return Number((unit * lineQty(item)).toFixed(2))
}

function onUnitPriceChange(item) {
   item.total_price = calcLineTotal(item)
}

function formatLineTotal(item) {
   return calcLineTotal(item).toFixed(2)
}

function syncAllLineTotals() {
   quoteLines.value.forEach((line) => onUnitPriceChange(line))
}

const refGrandTotal = computed(() =>
   quoteLines.value.reduce((s, l) => s + (Number(l.total_amount) || 0), 0).toFixed(2)
)

const grandTotal = computed(() => {
   if (quoteMode.value === 'lump') {
      return (Number(lumpSumPrice.value) || 0).toFixed(2)
   }
   return quoteLines.value.reduce((sum, l) => sum + calcLineTotal(l), 0).toFixed(2)
})

function parseDraftMeta(draftList) {
   const list = draftList || []
   const meta = list.find((d) => d.part_no === QUOTE_META_PART_NO)
   return meta || null
}

function buildItemLinesFromScope(scope, draftList, matchDrawing) {
   const drafts = (draftList || []).filter((d) => d.part_no !== QUOTE_META_PART_NO)
   return scope.map((s) => {
      const draft = drafts.find((d) => d.part_no === s.part_no)
      return {
         ...s,
         unit_price_ref: s.unit_price || 0,
         processing_fee: s.processing_fee || 0,
         heat_treatment_fee: s.heat_treatment_fee || 0,
         total_amount: s.total_amount || 0,
         unit_price: draft?.unit_price ?? 0,
         total_price: draft?.total_price ?? 0,
         _matchedDrawing: matchDrawing(s.part_no),
      }
   })
}

function buildDraftQuoteJson() {
   const itemLines = quoteLines.value.map((l) => ({
      part_no: l.part_no,
      part_name: l.part_name,
      qty: l.qty,
      unit_price: quoteMode.value === 'item' ? l.unit_price : 0,
      total_price: quoteMode.value === 'item' ? calcLineTotal(l) : 0,
   }))
   if (quoteMode.value === 'lump') {
      return [
         {
            part_no: QUOTE_META_PART_NO,
            quote_mode: 'lump',
            lump_sum: Number(lumpSumPrice.value) || 0,
         },
         ...itemLines,
      ]
   }
   return itemLines
}

function buildSubmitLines() {
   if (quoteMode.value === 'lump') {
      return quoteLines.value.map((l) => ({
         part_no: l.part_no,
         part_name: l.part_name,
         qty: l.qty,
         unit_price: 0,
         total_price: 0,
         quote_mode: 'lump',
      }))
   }
   return quoteLines.value.map((l) => ({
      part_no: l.part_no,
      part_name: l.part_name,
      qty: l.qty,
      unit_price: l.unit_price,
      total_price: calcLineTotal(l),
   }))
}

function hasZeroPriceIssue() {
   if (quoteMode.value === 'lump') {
      return !(Number(lumpSumPrice.value) > 0)
   }
   return quoteLines.value.some((l) => !(Number(l.unit_price) > 0))
}

function isQuoteEmpty() {
   if (quoteMode.value === 'lump') {
      return !(Number(lumpSumPrice.value) > 0)
   }
   return quoteLines.value.every((l) => !(Number(l.unit_price) > 0))
}

async function confirmZeroPriceIfNeeded() {
   if (!hasZeroPriceIssue()) return true
   const msg = quoteMode.value === 'lump'
      ? '整单报价为 0 或未填写，确定仍要保存/发送吗？'
      : '存在报价单价为 0 或未填写的行，确定仍要保存/发送吗？'
   try {
      await proxy.$modal.confirm(msg)
      return true
   } catch {
      return false
   }
}

function onQuoteModeChange() {
   if (quoteMode.value === 'lump' && Number(grandTotal.value) > 0 && !lumpSumPrice.value) {
      lumpSumPrice.value = Number(grandTotal.value)
   }
}

function openQuoteForm(row) {
   currentInvitationId.value = row.invitation_id
   quoteFormInquiry.value = row
   quoteFormDrawings.value = row.project_drawings || []
   const drawings = row.project_drawings || []
   const scope = row.scope_json || []
   // 前缀匹配：为每个零件找到对应图纸
   const matchDrawing = (partNo) => {
      if (!partNo || !drawings.length) return null
      const upper = partNo.toUpperCase()
      return drawings.find(d => (d.part_code || '').toUpperCase().startsWith(upper)) || null
   }
   const meta = parseDraftMeta(row.draft_quote_json)
   if (meta?.quote_mode === 'lump') {
      quoteMode.value = 'lump'
      lumpSumPrice.value = Number(meta.lump_sum) || 0
   } else {
      quoteMode.value = 'item'
      lumpSumPrice.value = 0
   }
   if (row.draft_quote_json?.length) {
      quoteLines.value = buildItemLinesFromScope(scope, row.draft_quote_json, matchDrawing)
   } else {
      quoteLines.value = buildItemLinesFromScope(scope, [], matchDrawing)
   }
   syncAllLineTotals()
   if (quoteMode.value === 'lump' && !lumpSumPrice.value) {
      const draftTotal = (row.draft_quote_json || [])
         .filter((d) => d.part_no !== QUOTE_META_PART_NO)
         .reduce((s, d) => s + (Number(d.total_price) || 0), 0)
      if (draftTotal > 0) lumpSumPrice.value = draftTotal
   }
   quoteNote.value = ''
   quoteFormOpen.value = true
}

async function saveDraftQuote() {
   if (isQuoteEmpty()) {
      proxy.$modal.msgWarning(quoteMode.value === 'lump' ? '请填写整单报价' : '请至少填写一项报价单价')
      return
   }
   if (!(await confirmZeroPriceIfNeeded())) return
   syncAllLineTotals()
   try {
      await apiSaveDraft(currentInvitationId.value, { draft_quote_json: buildDraftQuoteJson() })
      proxy.$modal.msgSuccess('草稿已保存')
      loadList()
   } catch (e) {}
}

async function sendFromForm() {
   if (isQuoteEmpty()) {
      proxy.$modal.msgWarning(quoteMode.value === 'lump' ? '请填写整单报价' : '请至少填写一项报价单价')
      return
   }
   if (!(await confirmZeroPriceIfNeeded())) return
   syncAllLineTotals()
   const lines = buildSubmitLines()
   const notePrefix = quoteMode.value === 'lump' ? '【整单总价】' : ''
   try {
      await apiSaveDraft(currentInvitationId.value, { draft_quote_json: buildDraftQuoteJson() })
      const totalPrice = parseFloat(grandTotal.value)
      await submitQuote(currentInvitationId.value, {
         unit_price: totalPrice,
         lines: lines,
         note: notePrefix + (quoteNote.value || ''),
      })
      proxy.$modal.msgSuccess('报价已发送')
      quoteFormOpen.value = false
      await loadList()
      if (fromWorkbench.value) {
         router.push(ENTRUST_PROCESSOR_PATH)
      }
   } catch (e) {}
}

async function doSendQuote(row) {
   const inv = row || list.value.find(i => i.invitation_id === currentInvitationId.value)
   if (!inv) return
   const meta = parseDraftMeta(inv.draft_quote_json)
   const draftLines = (inv.draft_quote_json || []).filter((d) => d.part_no !== QUOTE_META_PART_NO)
   let totalPrice = 0
   if (meta?.quote_mode === 'lump') {
      totalPrice = Number(meta.lump_sum) || 0
   } else {
      totalPrice = draftLines.reduce((sum, l) => sum + (l.total_price || 0), 0)
      if (!totalPrice) {
         totalPrice = draftLines.reduce((sum, l) => sum + (Number(l.unit_price) || 0) * lineQty(l), 0)
      }
   }
   if (!totalPrice) {
      proxy.$modal.msgWarning('请先填写报价再发送')
      return
   }
   const hasZero = meta?.quote_mode === 'lump'
      ? !(meta.lump_sum > 0)
      : draftLines.some((l) => !(Number(l.unit_price) > 0))
   if (hasZero) {
      try {
         await proxy.$modal.confirm('报价金额为 0 或未完整填写，确定仍要发送吗？')
      } catch {
         return
      }
   }
   try {
      await submitQuote(inv.invitation_id, {
         unit_price: totalPrice,
         lines: draftLines,
         note: meta?.quote_mode === 'lump' ? '【整单总价】' : '',
      })
      proxy.$modal.msgSuccess('报价已发送')
      quoteFormOpen.value = false
      await loadList()
      if (route.path.includes('processor-quotation')) {
         router.push(ENTRUST_PROCESSOR_PATH)
      }
   } catch (e) {}
}

// ---- 拒绝 ----
const declineOpen = ref(false)
const declineRemark = ref('')
const declineInvitationId = ref(null)

function openDeclineDialog(row) {
   declineInvitationId.value = row.invitation_id
   declineRemark.value = ''
   declineOpen.value = true
}

async function doDecline() {
   if (!declineRemark.value.trim()) {
      proxy.$modal.msgWarning('请填写拒绝备注')
      return
   }
   try {
      await declineInvitation(declineInvitationId.value, { decline_remark: declineRemark.value })
      proxy.$modal.msgSuccess('已拒绝该询价')
      declineOpen.value = false
      loadList()
   } catch (e) {}
}

// ---- 导出 XLSX（按行导出） ----
function handleExport(command, row) {
   if (command === 'inquiry') exportInquiryXlsx(row)
   else if (command === 'quotation') exportQuotationXlsx(row)
   else if (command === 'drawings') exportAllDrawings(row)
}

// XLSX 样式
const TITLE_STYLE = {
   font: { bold: true, sz: 16, name: '微软雅黑' },
   alignment: { horizontal: 'center', vertical: 'center' },
}
const HEADER_STYLE = {
   font: { bold: true, sz: 11, color: { rgb: 'FFFFFF' }, name: '微软雅黑' },
   fill: { fgColor: { rgb: '409EFF' } },
   alignment: { horizontal: 'center', vertical: 'center' },
   border: {
      top: { style: 'thin', color: { rgb: 'CCCCCC' } },
      bottom: { style: 'thin', color: { rgb: 'CCCCCC' } },
      left: { style: 'thin', color: { rgb: 'CCCCCC' } },
      right: { style: 'thin', color: { rgb: 'CCCCCC' } },
   },
}
const CELL_STYLE = {
   font: { sz: 11, name: '微软雅黑' },
   alignment: { vertical: 'center' },
   border: {
      top: { style: 'thin', color: { rgb: 'CCCCCC' } },
      bottom: { style: 'thin', color: { rgb: 'CCCCCC' } },
      left: { style: 'thin', color: { rgb: 'CCCCCC' } },
      right: { style: 'thin', color: { rgb: 'CCCCCC' } },
   },
}
const TOTAL_STYLE = {
   font: { bold: true, sz: 11, name: '微软雅黑' },
   alignment: { horizontal: 'right', vertical: 'center' },
   border: {
      top: { style: 'thin', color: { rgb: 'CCCCCC' } },
      bottom: { style: 'thin', color: { rgb: 'CCCCCC' } },
      left: { style: 'thin', color: { rgb: 'CCCCCC' } },
      right: { style: 'thin', color: { rgb: 'CCCCCC' } },
   },
}

function applyStyle(ws, headerRow, dataStartRow, dataEndRow, totalCols) {
   for (let c = 0; c < totalCols; c++) {
      const addr = XLSX.utils.encode_cell({ r: 0, c })
      if (ws[addr]) ws[addr].s = TITLE_STYLE
   }
   for (let c = 0; c < totalCols; c++) {
      const addr = XLSX.utils.encode_cell({ r: headerRow, c })
      if (ws[addr]) ws[addr].s = HEADER_STYLE
   }
   for (let r = dataStartRow; r <= dataEndRow; r++) {
      for (let c = 0; c < totalCols; c++) {
         const addr = XLSX.utils.encode_cell({ r, c })
         if (ws[addr]) ws[addr].s = CELL_STYLE
      }
   }
}

function exportInquiryXlsx(row) {
   const wb = XLSX.utils.book_new()
   const inv = row
   const parts = inv.scope_json || []
   const refTotalPrice = parts.reduce((s, p) => s + (p.total_amount || 0), 0)
   const data = [
      ['询价单', '', '', '', '', '', '', '', '', '', '参考总价', refTotalPrice.toFixed(2)],
      ['我方（客户）', inv.customer_name || '', '', '订单号', inv.order_no || ''],
      ['联系人', inv.customer_contact || '', '', '电话', inv.customer_phone || ''],
      ['询价日期', inv.inquiry_date || '', '', '截止日期', inv.deadline || ''],
      ['交付日期', inv.delivery_date || '', '', '备料情况', inv.material_preparation === 'supplier' ? '加工方备料' : '我方备料'],
      ['加工方', inv.supplier_name || ''],
      ['加工方联系人', inv.supplier_contact || '', '', '电话', inv.supplier_phone || ''],
      [],
      ['模具号', '零件编号', '零件名称', '材料', '数量', '规格', '所需工艺', '加工费(元)', '热处理费(元)', '单价(元)', '合计(元)'],
   ]
   const headerRow = 9
   for (const item of parts) {
      data.push([
         item.mold_code || '', item.part_no, item.part_name, item.material, item.qty, item.spec,
         (item.processes || []).join('、'),
         item.processing_fee || 0,
         item.heat_treatment_fee || 0,
         item.unit_price || 0,
         item.total_amount || 0,
      ])
   }
   const dataEndRow = headerRow + parts.length
   data.push([])
   data.push(['说明：1. 以上加工费/热处理费/单价/合计为我方核算参考价，供加工商参考'])
   data.push(['　　　2. 加工商请在回复报价单中填写实际报价'])
   data.push(['　　　3. 如有疑问请联系我方进行咨询'])
   const ws = XLSX.utils.aoa_to_sheet(data)
   ws['!cols'] = [{ wch: 14 }, { wch: 12 }, { wch: 16 }, { wch: 10 }, { wch: 8 }, { wch: 18 }, { wch: 30 }, { wch: 12 }, { wch: 14 }, { wch: 12 }, { wch: 12 }]
   ws['!merges'] = [{ s: { r: 0, c: 0 }, e: { r: 0, c: 9 } }]
   ws['!rows'] = [{ hpt: 36 }]
   applyStyle(ws, headerRow, headerRow + 1, dataEndRow, 11)
   const totalAddr = XLSX.utils.encode_cell({ r: 0, c: 10 })
   if (ws[totalAddr]) ws[totalAddr].s = { ...TITLE_STYLE, font: { bold: true, sz: 12, name: '微软雅黑' } }
   const totalValAddr = XLSX.utils.encode_cell({ r: 0, c: 11 })
   if (ws[totalValAddr]) ws[totalValAddr].s = { font: { bold: true, sz: 14, color: { rgb: 'F56C6C' }, name: '微软雅黑' }, alignment: { horizontal: 'center', vertical: 'center' } }
   XLSX.utils.book_append_sheet(wb, ws, inv.title?.substring(0, 28) || '询价单')
   XLSX.writeFile(wb, '询价单_' + (inv.title || '').substring(0, 20) + '_' + new Date().toISOString().slice(0, 10) + '.xlsx')
}

function exportQuotationXlsx(row) {
   const wb = XLSX.utils.book_new()
   const inv = row
   const draftLines = inv.draft_quote_json || []
   const scopeJson = inv.scope_json || []
   const refTotalPrice = scopeJson.reduce((s, p) => s + (p.total_amount || 0), 0)
   const data = [
      ['报价单', '', '', '', '', '', '', '', '', '', '', '', '参考总价', refTotalPrice.toFixed(2)],
      ['我方（加工方）', inv.supplier_name || ''],
      ['联系人', inv.supplier_contact || '', '', '电话', inv.supplier_phone || ''],
      ['客户（询价方）', inv.customer_name || '', '', '订单号', inv.order_no || ''],
      ['客户联系人', inv.customer_contact || '', '', '电话', inv.customer_phone || ''],
      ['询价日期', inv.inquiry_date || '', '', '交付日期', inv.delivery_date || ''],
      ['备料情况', inv.material_preparation === 'supplier' ? '加工方备料' : '我方备料'],
      ['报价时间', inv.quoted_at || ''],
      [],
      ['模具号', '零件编号', '零件名称', '材料', '数量', '规格', '所需工艺', '参考加工费', '参考热处理费', '参考单价', '参考合计', '报价单价(元)', '报价总计(元)'],
   ]
   const headerRow = 9
   for (const l of draftLines) {
      const scopeItem = scopeJson.find(s => s.part_no === l.part_no) || {}
      data.push([
         scopeItem.mold_code || l.mold_code || '', l.part_no, l.part_name, scopeItem.material || '', l.qty || 1,
         scopeItem.spec || '', (scopeItem.processes || []).join('、'),
         scopeItem.processing_fee || 0,
         scopeItem.heat_treatment_fee || 0,
         scopeItem.unit_price || 0,
         scopeItem.total_amount || 0,
         l.unit_price || 0, l.total_price || 0,
      ])
   }
   const dataEndRow = headerRow + draftLines.length
   const grandTotal = draftLines.reduce((s, l) => s + (l.total_price || 0), 0)
   data.push(['', '', '', '', '', '', '', '', '', '', '', '合计：', grandTotal.toFixed(2)])
   data.push([])
   data.push(['说明：1. 参考加工费/热处理费/单价/合计为客户核算参考价'])
   data.push(['　　　2. 报价单价/总计为加工商实际报价'])
   const ws = XLSX.utils.aoa_to_sheet(data)
   ws['!cols'] = [{ wch: 14 }, { wch: 12 }, { wch: 16 }, { wch: 10 }, { wch: 8 }, { wch: 18 }, { wch: 28 }, { wch: 12 }, { wch: 14 }, { wch: 12 }, { wch: 12 }, { wch: 14 }, { wch: 14 }]
   ws['!merges'] = [{ s: { r: 0, c: 0 }, e: { r: 0, c: 11 } }]
   ws['!rows'] = [{ hpt: 36 }]
   applyStyle(ws, headerRow, headerRow + 1, dataEndRow, 13)
   for (let c = 0; c < 13; c++) {
      const addr = XLSX.utils.encode_cell({ r: dataEndRow + 1, c })
      if (ws[addr]) ws[addr].s = TOTAL_STYLE
   }
   // 标题行参考总价样式
   const totalAddr = XLSX.utils.encode_cell({ r: 0, c: 12 })
   if (ws[totalAddr]) ws[totalAddr].s = { ...TITLE_STYLE, font: { bold: true, sz: 12, name: '微软雅黑' } }
   const totalValAddr = XLSX.utils.encode_cell({ r: 0, c: 13 })
   if (ws[totalValAddr]) ws[totalValAddr].s = { font: { bold: true, sz: 14, color: { rgb: 'F56C6C' }, name: '微软雅黑' }, alignment: { horizontal: 'center', vertical: 'center' } }
   XLSX.utils.book_append_sheet(wb, ws, inv.title?.substring(0, 28) || '报价单')
   XLSX.writeFile(wb, '报价单_' + (inv.title || '').substring(0, 20) + '_' + new Date().toISOString().slice(0, 10) + '.xlsx')
}

onMounted(() => { loadList(); startPolling() })
onActivated(() => { loadList() })
onDeactivated(() => { stopPolling() })
</script>

<style scoped>
.mb16 { margin-bottom: 16px; }
.mb8 { margin-bottom: 8px; }
.mr4 { margin-right: 4px; }

:deep(.quote-dialog-compact.el-dialog) {
   width: min(1280px, 94vw) !important;
   margin-top: 2vh !important;
}
:deep(.quote-dialog-compact .el-dialog__header) {
   padding: 12px 16px 8px;
   margin-right: 0;
}
:deep(.quote-dialog-compact .el-dialog__body) {
   padding: 6px 12px 8px;
   max-height: calc(100vh - 110px);
   overflow: hidden;
}
:deep(.quote-dialog-compact .el-dialog__footer) {
   padding: 8px 12px 12px;
}
.quote-dialog-body {
   display: flex;
   flex-direction: column;
   max-height: calc(100vh - 150px);
   gap: 6px;
   width: 100%;
}
.quote-desc { flex-shrink: 0; }
.quote-desc :deep(.el-descriptions__cell) { padding: 4px 8px !important; }
.quote-mode-bar {
   display: flex;
   align-items: center;
   flex-wrap: wrap;
   gap: 12px;
   flex-shrink: 0;
   padding: 6px 10px;
   background: #f5f7fa;
   border-radius: 4px;
   position: relative;
   z-index: 1;
}
.quote-mode-bar :deep(.el-radio-button__inner) {
   padding: 6px 12px;
}
.quote-mode-label { font-size: 13px; color: #606266; }
.lump-sum-input {
   display: flex;
   align-items: center;
   gap: 8px;
   font-size: 13px;
}
.quote-sum-preview { font-size: 13px; margin-left: auto; }
.sum-red { color: #f56c6c; font-size: 15px; }
.quote-table-scroll {
   flex: 1;
   min-height: 0;
   width: 100%;
   overflow: auto;
   border: 1px solid #dcdfe6;
   border-radius: 4px;
}
.quote-table-wrap {
   width: 100%;
}
.qt-header,
.qt-row {
   display: grid;
   align-items: center;
   column-gap: 0;
   font-size: 12px;
}
/* 无参考价 + 分项报价 */
.quote-table-wrap.hide-ref:not(.mode-lump) .qt-header,
.quote-table-wrap.hide-ref:not(.mode-lump) .qt-row {
   grid-template-columns:
      1.15fr 0.7fr 0.8fr 0.55fr 0.4fr 1.15fr 1.45fr
      minmax(100px, 112px) minmax(52px, 64px) 44px;
}
/* 无参考价 + 整单总价 */
.quote-table-wrap.hide-ref.mode-lump .qt-header,
.quote-table-wrap.hide-ref.mode-lump .qt-row {
   grid-template-columns:
      1.15fr 0.7fr 0.8fr 0.55fr 0.4fr 1.15fr 1.4fr 2.2fr 0.55fr;
}
/* 有参考价 + 分项 */
.quote-table-wrap:not(.hide-ref):not(.mode-lump) .qt-header,
.quote-table-wrap:not(.hide-ref):not(.mode-lump) .qt-row {
   grid-template-columns:
      1fr 0.65fr 0.75fr 0.5fr 0.38fr 0.95fr 1.25fr
      0.55fr 0.55fr 0.5fr 0.5fr
      minmax(100px, 112px) minmax(52px, 64px) 44px;
}
/* 有参考价 + 整单总价 */
.quote-table-wrap:not(.hide-ref).mode-lump .qt-header,
.quote-table-wrap:not(.hide-ref).mode-lump .qt-row {
   grid-template-columns:
      1fr 0.65fr 0.75fr 0.5fr 0.38fr 1fr 1.25fr
      0.55fr 0.55fr 0.5fr 0.5fr 2.1fr 0.5fr;
}
.qt-header {
   background: #409eff;
   color: #fff;
   font-weight: bold;
   position: sticky;
   top: 0;
   z-index: 2;
}
.qt-header > span {
   padding: 6px 4px;
   text-align: center;
   border-right: 1px solid rgba(255, 255, 255, 0.25);
   line-height: 1.2;
   font-size: 11px;
   white-space: nowrap;
   overflow: hidden;
   text-overflow: ellipsis;
}
.qt-header > span:last-child { border-right: none; }
.qt-row {
   border-top: 1px solid #ebeef5;
   background: #fff;
}
.quote-data-row:nth-child(even) { background: #fafafa; }
.qt-total-row {
   background: #f5f7fa;
   position: sticky;
   bottom: 0;
   z-index: 1;
}
.qt-row > span {
   padding: 4px 5px;
   border-right: 1px solid #ebeef5;
   line-height: 1.3;
   min-width: 0;
}
.qt-row > span:last-child { border-right: none; }
.col-total-label {
   font-weight: bold;
   text-align: right;
   padding-right: 6px !important;
}
.qc-mold-code,
.qc-part-no,
.qc-part-name,
.qc-material,
.qc-qty,
.qc-spec {
   text-align: center;
   white-space: nowrap;
   overflow: hidden;
   text-overflow: ellipsis;
}
.qc-spec { font-size: 11px; }
.qc-process {
   text-align: left;
   display: flex;
   flex-wrap: wrap;
   justify-content: flex-start;
   align-content: center;
   gap: 2px;
   overflow: hidden;
}
.qc-process :deep(.el-tag) {
   height: 18px;
   padding: 0 4px;
   font-size: 10px;
   line-height: 16px;
   margin: 0;
}
.qc-ref-price,
.qc-ref-heat,
.qc-ref-unit,
.qc-ref-total {
   text-align: right;
   font-size: 11px;
   color: #909399;
   padding-right: 4px !important;
}
.ref-sum { color: #409eff; font-weight: 600; }
.qc-price {
   text-align: center;
   padding: 2px 4px !important;
   overflow: hidden;
}
.qc-price :deep(.el-input-number) {
   width: 100% !important;
   max-width: 108px;
}
.qc-price :deep(.el-input__wrapper) {
   padding-left: 6px;
   padding-right: 30px;
}
.qc-total.cell-num {
   text-align: right;
   padding-right: 6px !important;
   font-weight: 600;
   white-space: nowrap;
   font-size: 12px;
}
.qc-drawing {
   text-align: center;
   white-space: nowrap;
}
.qc-drawing :deep(.el-button) { padding: 0 2px; font-size: 12px; }
.no-drawing { color: #999; font-size: 11px; }
.quote-num-input :deep(.el-input__inner) {
   text-align: right;
   font-size: 12px;
}
.qc-lump-total {
   text-align: right;
   padding-right: 10px !important;
   font-weight: bold;
   font-size: 14px;
   white-space: nowrap;
}
.quote-footer-meta {
   flex-shrink: 0;
   display: flex;
   align-items: center;
   gap: 12px;
   font-size: 12px;
   color: #909399;
}
.inquiry-note-inline { flex: 1; line-height: 1.4; }
.quote-remark { flex-shrink: 0; }
.quote-remark :deep(.el-textarea__inner) { min-height: 32px !important; padding: 4px 8px; }
</style>
