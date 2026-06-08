<template>
   <div class="app-container">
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
         <el-table-column label="询价日期" prop="inquiry_date" width="110" align="center" />
         <el-table-column label="客户" prop="customer_name" width="140" />
         <el-table-column label="订单号" prop="order_no" width="120" />
         <el-table-column label="截止日期" prop="deadline" width="110" align="center" />
         <el-table-column label="交付日期" prop="delivery_date" width="110" align="center" />
         <el-table-column label="发送时间" width="160" align="center">
            <template #default="scope">
               {{ scope.row.sent_at ? scope.row.sent_at.replace('T', ' ').substring(0, 16) : '-' }}
            </template>
         </el-table-column>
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
         <el-table-column label="操作" align="center" width="320">
            <template #default="scope">
               <template v-if="scope.row.invitation_status === 'sent' || scope.row.invitation_status === 'draft_quoted'">
                  <el-button link type="primary" @click="openQuoteForm(scope.row)">填写报价</el-button>
                  <el-button link type="danger" @click="openDeclineDialog(scope.row)">拒绝</el-button>
               </template>
               <template v-if="scope.row.invitation_status === 'draft_quoted'">
                  <el-button link type="success" @click="doSendQuote(scope.row)">发送报价</el-button>
               </template>
               <template v-if="scope.row.invitation_status === 'quoted'">
                  <el-button link type="primary" @click="openQuoteForm(scope.row)">更新报价</el-button>
                  <span style="color:#67C23A;margin-right:8px">已发送</span>
               </template>
               <template v-if="scope.row.invitation_status === 'declined'">
                  <span style="color:#F56C6C;margin-right:8px">已拒绝</span>
               </template>
               <el-button link type="primary" @click="previewInquiry(scope.row)">预览询价单</el-button>
               <el-button v-if="scope.row.draft_quote_json?.length" link type="warning" @click="previewQuotation(scope.row)">预览报价单</el-button>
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
                  <el-input-number v-model="lumpSumPrice" :min="0" :precision="2" controls-position="right" placeholder="填写含税总价" style="width: 200px" />
               </div>
               <div v-else class="quote-sum-preview">
                  报价合计：<strong class="sum-red">{{ grandTotal }}</strong> 元
               </div>
               <el-button size="small" @click="exportDrawingsFromForm" style="margin-left:auto">导出所有图纸</el-button>
               <el-button size="small" type="primary" @click="downloadMerged">下载合并图纸</el-button>
               <el-button v-for="item in quoteForm3dList" :key="item.moldCode" size="small" type="warning" plain @click="download3dFile(item)">{{ item.moldCode }} 3D</el-button>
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
                        <el-input-number v-model="item.unit_price" :min="0" :precision="2" size="small" controls-position="right" class="quote-num-input" placeholder="单价" @change="() => onUnitPriceChange(item)" />
                     </span>
                     <span v-if="quoteMode === 'item'" class="qc-total cell-num cell-total">{{ formatLineTotal(item) }}</span>
                     <span class="qc-drawing">
                        <el-button v-if="item._matchedDrawing" link type="primary" size="small" @click="previewDrawing(item._matchedDrawing)">预览</el-button>
                        <el-button v-if="item._matchedDrawing" link type="success" size="small" @click="downloadDrawingFile(item._matchedDrawing.id)">下载</el-button>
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
               <span class="delivery-date-field">
                  承诺交付日期：
                  <el-date-picker
                     v-model="quoteDeliveryDate"
                     type="date"
                     value-format="YYYY-MM-DD"
                     placeholder="选择交付日期"
                     size="small"
                     style="width:150px"
                     :clearable="true"
                  />
               </span>
               <span class="inquiry-note-inline">分项：填单价自动算总计；整单总价：只填上方总价。</span>
            </div>
            <el-input v-model="quoteNote" type="textarea" :rows="1" placeholder="备注（选填）" class="quote-remark" />
         </div>
         <template #footer>
            <el-button type="success" @click="sendFromForm">发送报价</el-button>
            <el-button type="primary" @click="saveDraftQuote">保存草稿</el-button>
            <el-button @click="quoteFormOpen = false">关闭</el-button>
         </template>
      </el-dialog>

      <!-- 图纸预览 -->
      <DxfPreview v-model="previewVisible" :drawing-id="previewDrawingId" :file-name="previewFileName" />

      <!-- 询价单预览弹窗 -->
      <el-dialog title="询价单预览" v-model="inquiryPreviewOpen" width="90%" top="3vh" append-to-body destroy-on-close>
         <div v-if="previewData" style="max-height:70vh;overflow:auto">
            <el-descriptions :column="3" border size="small" class="mb8">
               <el-descriptions-item label="客户">{{ previewData.customer_name || '-' }}</el-descriptions-item>
               <el-descriptions-item label="订单号">{{ previewData.order_no || '-' }}</el-descriptions-item>
               <el-descriptions-item label="询价日期">{{ previewData.inquiry_date || '-' }}</el-descriptions-item>
               <el-descriptions-item label="截止日期">{{ previewData.deadline || '-' }}</el-descriptions-item>
               <el-descriptions-item label="交付日期">{{ previewData.delivery_date || '-' }}</el-descriptions-item>
               <el-descriptions-item label="备料情况">{{ previewData.material_preparation === 'supplier' ? '加工方备料' : '我方备料' }}</el-descriptions-item>
            </el-descriptions>
            <el-table :data="previewData.scope_json || []" border size="small">
               <el-table-column label="模具号" prop="mold_code" width="140" />
               <el-table-column label="零件编号" prop="part_no" width="120" />
               <el-table-column label="零件名称" prop="part_name" min-width="120" />
               <el-table-column label="材料" prop="material" width="100" />
               <el-table-column label="数量" prop="qty" width="70" align="center" />
               <el-table-column label="规格" prop="spec" width="160" />
               <el-table-column label="所需工艺" min-width="200">
                  <template #default="{ row }">
                     <el-tag v-for="p in (row.processes || [])" :key="p" size="small" class="mr4">{{ p }}</el-tag>
                  </template>
               </el-table-column>
               <el-table-column label="参考单价" width="100" align="right">
                  <template #default="{ row }">{{ row.unit_price || '-' }}</template>
               </el-table-column>
               <el-table-column label="参考合计" width="100" align="right">
                  <template #default="{ row }">{{ row.total_amount || '-' }}</template>
               </el-table-column>
            </el-table>
            <div style="text-align:right;margin-top:8px;font-weight:bold">
               参考总价：{{ previewRefTotal }} 元
            </div>
         </div>
         <template #footer>
            <el-button type="primary" @click="exportInquiryXlsx(previewData)">下载Excel</el-button>
            <el-button @click="inquiryPreviewOpen = false">关闭</el-button>
         </template>
      </el-dialog>

      <!-- 报价单预览弹窗 -->
      <el-dialog title="报价单预览" v-model="quotationPreviewOpen" width="90%" top="3vh" append-to-body destroy-on-close>
         <div v-if="previewData" style="max-height:70vh;overflow:auto">
            <el-descriptions :column="3" border size="small" class="mb8">
               <el-descriptions-item label="客户">{{ previewData.customer_name || '-' }}</el-descriptions-item>
               <el-descriptions-item label="订单号">{{ previewData.order_no || '-' }}</el-descriptions-item>
               <el-descriptions-item label="交付日期">{{ previewData.delivery_date || '-' }}</el-descriptions-item>
            </el-descriptions>
            <el-table :data="quotationPreviewLines" border size="small">
               <el-table-column label="模具号" width="140">
                  <template #default="{ row }">{{ row.scope?.mold_code || '-' }}</template>
               </el-table-column>
               <el-table-column label="零件编号" prop="part_no" width="120" />
               <el-table-column label="零件名称" prop="part_name" min-width="120" />
               <el-table-column label="数量" width="70" align="center">
                  <template #default="{ row }">{{ row.qty || 1 }}</template>
               </el-table-column>
               <el-table-column label="参考单价" width="100" align="right">
                  <template #default="{ row }">{{ row.scope?.unit_price || '-' }}</template>
               </el-table-column>
               <el-table-column label="报价单价" width="100" align="right">
                  <template #default="{ row }">
                     <span style="color:#F56C6C;font-weight:bold">{{ row.unit_price || '-' }}</span>
                  </template>
               </el-table-column>
               <el-table-column label="报价总计" width="100" align="right">
                  <template #default="{ row }">
                     <span style="color:#F56C6C;font-weight:bold">{{ row.total_price || '-' }}</span>
                  </template>
               </el-table-column>
            </el-table>
            <div v-if="quotationLumpMode" style="text-align:right;margin-top:8px;font-weight:bold;color:#F56C6C">
               整单报价：{{ quotationPreviewTotal }} 元
            </div>
            <div v-else style="text-align:right;margin-top:8px;font-weight:bold">
               报价合计：{{ quotationPreviewTotal }} 元
            </div>
         </div>
         <template #footer>
            <el-button type="primary" @click="exportQuotationXlsx(previewData)">下载Excel</el-button>
            <el-button @click="quotationPreviewOpen = false">关闭</el-button>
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
   </div>
</template>

<script setup name="ProcessorInquiry">
import { ref, computed, onMounted, onActivated, onDeactivated } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getMyInvitations, saveDraftQuote as apiSaveDraft, submitQuote, declineInvitation } from '@/api/entrust/inquiry'
import { downloadDrawingsBatchUrl, downloadMergedDrawingUrl, download3dDrawingUrl } from '@/api/entrust/drawing'
import * as XLSX from 'xlsx-js-style'
import DxfPreview from '@/components/DxfPreview/index.vue'
import { ENTRUST_CHAT_PATH } from '@/utils/entrustRoutes'

const router = useRouter()
const route = useRoute()
const { proxy } = getCurrentInstance()
const loading = ref(false)
const list = ref([])
const queryParams = ref({ status: '' })

const filteredList = computed(() => {
   if (!queryParams.value.status) return list.value
   return list.value.filter(i => i.invitation_status === queryParams.value.status)
})

async function loadList() {
   loading.value = true
   try {
      const res = await getMyInvitations()
      if (res.code === 200) list.value = res.data || []
   } catch (e) {}
   loading.value = false
}

function goChat(row) {
   router.push({ path: ENTRUST_CHAT_PATH, query: { our_user_id: row.created_by } })
}

// ---- 图纸预览 ----
const previewVisible = ref(false)
const previewDrawingId = ref(null)
const previewFileName = ref('')

function previewDrawing(drawing) {
   previewDrawingId.value = drawing.id
   previewFileName.value = drawing.file_name || drawing.part_code || '图纸'
   previewVisible.value = true
}

function downloadDrawingFile(drawingId) {
   import('@/utils/auth').then(({ getToken }) => {
      const baseURL = import.meta.env.VITE_APP_BASE_API
      const token = getToken()
      fetch(`${baseURL}/entrust/drawing/download/${drawingId}`, {
         headers: { Authorization: `Bearer ${token}` }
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
      }).catch(() => proxy.$modal.msgWarning('图纸下载失败'))
   })
}

function download3dFile(item) {
   const baseURL = import.meta.env.VITE_APP_BASE_API || ''
   const url = `${baseURL}${download3dDrawingUrl(item.drawingId)}`
   const a = document.createElement('a')
   a.href = url
   a.download = item.moldCode + '.prt'
   a.click()
}

// 报价表单中按模具去重的3D下载列表
const quoteForm3dList = computed(() => {
   const drawings = quoteFormDrawings.value || []
   const seen = new Set()
   const result = []
   for (const d of drawings) {
      if (d.file_3d && !seen.has(d.mold_code)) {
         seen.add(d.mold_code)
         result.push({ moldCode: d.mold_code, drawingId: d.id })
      }
   }
   return result
})

async function exportDrawingsFromForm() {
   const drawings = quoteFormDrawings.value
   const all = (drawings || []).filter(d => d.id)
   const scope = quoteFormInquiry.value.scope_json || []
   const matched = []
   const seen = new Set()
   for (const part of scope) {
      const partNo = String(part.part_no || '').toUpperCase()
      if (!partNo) continue
      for (const d of all) {
         if ((d.part_code || '').toUpperCase().startsWith(partNo) && !seen.has(d.id)) {
            seen.add(d.id)
            matched.push(d)
         }
      }
   }
   const final = matched.length ? matched : all
   if (!final.length) { proxy.$modal.msgWarning('暂无可用图纸'); return }
   const ids = final.map(d => d.id)
   const zipLabel = (quoteFormInquiry.value.title || '图纸').replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)
   proxy.$modal.loading(`正在打包 ${ids.length} 个图纸…`)
   try {
      const { getToken } = await import('@/utils/auth')
      const baseURL = import.meta.env.VITE_APP_BASE_API
      const token = getToken()
      const url = `${baseURL}${downloadDrawingsBatchUrl(ids, zipLabel)}`
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) throw new Error('打包下载失败')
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
   } catch (e) { proxy.$modal.msgWarning(e.message || '导出图纸失败') }
   finally { proxy.$modal.closeLoading() }
}

async function downloadMerged() {
   const row = quoteFormInquiry.value
   if (!row?.inquiry_id) { proxy.$modal.msgWarning('请先选择一个询价单'); return }
   try {
      const baseURL = import.meta.env.VITE_APP_BASE_API || ''
      const url = `${baseURL}${downloadMergedDrawingUrl(row.inquiry_id)}`
      const res = await fetch(url)
      if (!res.ok) {
         try {
            const err = await res.json()
            proxy.$modal.msgWarning(err.msg || '暂无合并图纸')
         } catch (_) {
            proxy.$modal.msgWarning('暂无合并图纸')
         }
         return
      }
      const blob = await res.blob()
      if (blob.size < 100) { proxy.$modal.msgWarning('暂无合并图纸'); return }
      // 从 Content-Disposition 获取文件名，或使用默认名
      const disposition = res.headers.get('Content-Disposition') || ''
      let filename = `合并图纸_${row.title || row.inquiry_id}.dwg`
      const m = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/)
      if (m) filename = m[1].replace(/['"]/g, '')
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = filename
      a.click()
      URL.revokeObjectURL(a.href)
   } catch (e) { proxy.$modal.msgWarning('下载合并图纸失败') }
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
const quoteDeliveryDate = ref(null)

function lineQty(item) { const q = Number(item?.qty); return Number.isFinite(q) && q > 0 ? q : 1 }
function calcLineTotal(item) { return Number(((Number(item?.unit_price) || 0) * lineQty(item)).toFixed(2)) }
function onUnitPriceChange(item) { item.total_price = calcLineTotal(item) }
function formatLineTotal(item) { return calcLineTotal(item).toFixed(2) }
function syncAllLineTotals() { quoteLines.value.forEach(l => onUnitPriceChange(l)) }

const refGrandTotal = computed(() => quoteLines.value.reduce((s, l) => s + (Number(l.total_amount) || 0), 0).toFixed(2))
const grandTotal = computed(() => {
   if (quoteMode.value === 'lump') return (Number(lumpSumPrice.value) || 0).toFixed(2)
   return quoteLines.value.reduce((sum, l) => sum + calcLineTotal(l), 0).toFixed(2)
})

function parseDraftMeta(draftList) { return (draftList || []).find(d => d.part_no === QUOTE_META_PART_NO) || null }

function buildItemLinesFromScope(scope, draftList, matchDrawing) {
   const drafts = (draftList || []).filter(d => d.part_no !== QUOTE_META_PART_NO)
   return scope.map(s => {
      const draft = drafts.find(d => d.part_no === s.part_no)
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
   const itemLines = quoteLines.value.map(l => ({
      part_no: l.part_no, part_name: l.part_name, qty: l.qty,
      unit_price: quoteMode.value === 'item' ? l.unit_price : 0,
      total_price: quoteMode.value === 'item' ? calcLineTotal(l) : 0,
   }))
   const metaObj = { part_no: QUOTE_META_PART_NO, delivery_date: quoteDeliveryDate.value || null }
   if (quoteMode.value === 'lump') return [{ ...metaObj, quote_mode: 'lump', lump_sum: Number(lumpSumPrice.value) || 0 }, ...itemLines]
   return [metaObj, ...itemLines]
}

function buildSubmitLines() {
   if (quoteMode.value === 'lump') return quoteLines.value.map(l => ({ part_no: l.part_no, part_name: l.part_name, qty: l.qty, unit_price: 0, total_price: 0, quote_mode: 'lump' }))
   return quoteLines.value.map(l => ({ part_no: l.part_no, part_name: l.part_name, qty: l.qty, unit_price: l.unit_price, total_price: calcLineTotal(l) }))
}

function isQuoteEmpty() {
   if (quoteMode.value === 'lump') return !(Number(lumpSumPrice.value) > 0)
   return quoteLines.value.every(l => !(Number(l.unit_price) > 0))
}

async function confirmZeroPriceIfNeeded() {
   const hasZero = quoteMode.value === 'lump' ? !(Number(lumpSumPrice.value) > 0) : quoteLines.value.some(l => !(Number(l.unit_price) > 0))
   if (!hasZero) return true
   try { await proxy.$modal.confirm('存在报价为0或未填写的行，确定仍要保存/发送吗？'); return true } catch { return false }
}

function onQuoteModeChange() {
   if (quoteMode.value === 'lump' && Number(grandTotal.value) > 0 && !lumpSumPrice.value) lumpSumPrice.value = Number(grandTotal.value)
}

function openQuoteForm(row) {
   currentInvitationId.value = row.invitation_id
   quoteFormInquiry.value = row
   quoteFormDrawings.value = row.project_drawings || []
   const drawings = row.project_drawings || []
   const scope = row.scope_json || []
   const matchDrawing = (partNo) => {
      if (!partNo || !drawings.length) return null
      const upper = partNo.toUpperCase()
      return drawings.find(d => (d.part_code || '').toUpperCase().startsWith(upper)) || null
   }
   const meta = parseDraftMeta(row.draft_quote_json)
   if (meta?.quote_mode === 'lump') { quoteMode.value = 'lump'; lumpSumPrice.value = Number(meta.lump_sum) || 0 }
   else { quoteMode.value = 'item'; lumpSumPrice.value = 0 }
   quoteDeliveryDate.value = meta?.delivery_date || null
   const draftSource = (row.draft_quote_json && row.draft_quote_json.length)
      ? row.draft_quote_json
      : (row.submitted_lines_json || [])
   quoteLines.value = buildItemLinesFromScope(scope, draftSource, matchDrawing)
   syncAllLineTotals()
   quoteNote.value = ''
   quoteFormOpen.value = true
}

async function saveDraftQuote() {
   if (isQuoteEmpty()) { proxy.$modal.msgWarning('请至少填写一项报价'); return }
   if (!(await confirmZeroPriceIfNeeded())) return
   syncAllLineTotals()
   try { await apiSaveDraft(currentInvitationId.value, { draft_quote_json: buildDraftQuoteJson() }); proxy.$modal.msgSuccess('草稿已保存'); loadList() } catch (e) {}
}

async function sendFromForm() {
   if (isQuoteEmpty()) { proxy.$modal.msgWarning('请至少填写一项报价'); return }
   if (!(await confirmZeroPriceIfNeeded())) return
   syncAllLineTotals()
   try {
      await apiSaveDraft(currentInvitationId.value, { draft_quote_json: buildDraftQuoteJson() })
      await submitQuote(currentInvitationId.value, { unit_price: parseFloat(grandTotal.value), delivery_date: quoteDeliveryDate.value || null, lines: buildSubmitLines(), note: (quoteMode.value === 'lump' ? '【整单总价】' : '') + (quoteNote.value || '') })
      proxy.$modal.msgSuccess('报价已发送')
      quoteFormOpen.value = false
      await loadList()
   } catch (e) {}
}

async function doSendQuote(row) {
   const inv = row || list.value.find(i => i.invitation_id === currentInvitationId.value)
   if (!inv) return
   const meta = parseDraftMeta(inv.draft_quote_json)
   const draftLines = (inv.draft_quote_json || []).filter(d => d.part_no !== QUOTE_META_PART_NO)
   let totalPrice = 0
   if (meta?.quote_mode === 'lump') totalPrice = Number(meta.lump_sum) || 0
   else { totalPrice = draftLines.reduce((sum, l) => sum + (l.total_price || 0), 0) }
   if (!totalPrice) { proxy.$modal.msgWarning('请先填写报价再发送'); return }
   try {
      const dd = meta?.delivery_date || null
      await submitQuote(inv.invitation_id, { unit_price: totalPrice, delivery_date: dd, lines: draftLines, note: meta?.quote_mode === 'lump' ? '【整单总价】' : '' })
      proxy.$modal.msgSuccess('报价已发送')
      await loadList()
   } catch (e) {}
}

// ---- 拒绝 ----
const declineOpen = ref(false)
const declineRemark = ref('')
const declineInvitationId = ref(null)
function openDeclineDialog(row) { declineInvitationId.value = row.invitation_id; declineRemark.value = ''; declineOpen.value = true }
async function doDecline() {
   if (!declineRemark.value.trim()) { proxy.$modal.msgWarning('请填写拒绝备注'); return }
   try { await declineInvitation(declineInvitationId.value, { decline_remark: declineRemark.value }); proxy.$modal.msgSuccess('已拒绝'); declineOpen.value = false; loadList() } catch (e) {}
}

// ---- 询价单/报价单预览 ----
const inquiryPreviewOpen = ref(false)
const quotationPreviewOpen = ref(false)
const previewData = ref(null)

const previewRefTotal = computed(() => ((previewData.value?.scope_json || []).reduce((s, p) => s + (p.total_amount || 0), 0)).toFixed(2))
const quotationPreviewLines = computed(() => {
   if (!previewData.value) return []
   const scope = previewData.value.scope_json || []
   const drafts = (previewData.value.draft_quote_json || []).filter(d => d.part_no !== QUOTE_META_PART_NO)
   return drafts.map(d => {
      const s = scope.find(s => s.part_no === d.part_no) || {}
      return { ...d, scope: s }
   })
})
const quotationLumpMode = computed(() => {
   if (!previewData.value) return false
   const meta = (previewData.value.draft_quote_json || []).find(d => d.part_no === QUOTE_META_PART_NO)
   return meta?.quote_mode === 'lump'
})
const quotationPreviewTotal = computed(() => {
   if (!previewData.value) return '0.00'
   const meta = (previewData.value.draft_quote_json || []).find(d => d.part_no === QUOTE_META_PART_NO)
   if (meta && meta.quote_mode === 'lump') {
      return (Number(meta.lump_sum) || 0).toFixed(2)
   }
   return quotationPreviewLines.value.reduce((s, l) => s + (l.total_price || 0), 0).toFixed(2)
})

function previewInquiry(row) { previewData.value = row; inquiryPreviewOpen.value = true }
function previewQuotation(row) { previewData.value = row; quotationPreviewOpen.value = true }

// ---- 导出 Excel ----
const TITLE_STYLE = { font: { bold: true, sz: 16, name: '微软雅黑' }, alignment: { horizontal: 'center', vertical: 'center' } }
const HEADER_STYLE = { font: { bold: true, sz: 11, color: { rgb: 'FFFFFF' }, name: '微软雅黑' }, fill: { fgColor: { rgb: '409EFF' } }, alignment: { horizontal: 'center', vertical: 'center' }, border: { top: { style: 'thin', color: { rgb: 'CCCCCC' } }, bottom: { style: 'thin', color: { rgb: 'CCCCCC' } }, left: { style: 'thin', color: { rgb: 'CCCCCC' } }, right: { style: 'thin', color: { rgb: 'CCCCCC' } } } }
const CELL_STYLE = { font: { sz: 11, name: '微软雅黑' }, alignment: { vertical: 'center' }, border: { top: { style: 'thin', color: { rgb: 'CCCCCC' } }, bottom: { style: 'thin', color: { rgb: 'CCCCCC' } }, left: { style: 'thin', color: { rgb: 'CCCCCC' } }, right: { style: 'thin', color: { rgb: 'CCCCCC' } } } }

function applyStyle(ws, headerRow, dataStartRow, dataEndRow, totalCols) {
   for (let c = 0; c < totalCols; c++) { const addr = XLSX.utils.encode_cell({ r: 0, c }); if (ws[addr]) ws[addr].s = TITLE_STYLE }
   for (let c = 0; c < totalCols; c++) { const addr = XLSX.utils.encode_cell({ r: headerRow, c }); if (ws[addr]) ws[addr].s = HEADER_STYLE }
   for (let r = dataStartRow; r <= dataEndRow; r++) { for (let c = 0; c < totalCols; c++) { const addr = XLSX.utils.encode_cell({ r, c }); if (ws[addr]) ws[addr].s = CELL_STYLE } }
}

function exportInquiryXlsx(inv) {
   if (!inv) return
   const wb = XLSX.utils.book_new()
   const parts = inv.scope_json || []
   const refTotal = parts.reduce((s, p) => s + (p.total_amount || 0), 0)
   const data = [
      ['询价单', '', '', '', '', '', '', '', '', '', '参考总价', refTotal.toFixed(2)],
      ['我方（客户）', inv.customer_name || '', '', '订单号', inv.order_no || ''],
      ['联系人', inv.customer_contact || '', '', '电话', inv.customer_phone || ''],
      ['询价日期', inv.inquiry_date || '', '', '截止日期', inv.deadline || ''],
      ['交付日期', inv.delivery_date || '', '', '备料情况', inv.material_preparation === 'supplier' ? '加工方备料' : '我方备料'],
      ['加工方', inv.supplier_name || ''],
      [],
      ['模具号', '零件编号', '零件名称', '材料', '数量', '规格', '所需工艺', '加工费(元)', '热处理费(元)', '单价(元)', '合计(元)'],
   ]
   const headerRow = 8
   for (const item of parts) {
      data.push([item.mold_code || '', item.part_no, item.part_name, item.material, item.qty, item.spec, (item.processes || []).join('、'), item.processing_fee || 0, item.heat_treatment_fee || 0, item.unit_price || 0, item.total_amount || 0])
   }
   const dataEndRow = headerRow + parts.length
   const ws = XLSX.utils.aoa_to_sheet(data)
   ws['!cols'] = [{ wch: 14 }, { wch: 12 }, { wch: 16 }, { wch: 10 }, { wch: 8 }, { wch: 18 }, { wch: 30 }, { wch: 12 }, { wch: 14 }, { wch: 12 }, { wch: 12 }]
   ws['!merges'] = [{ s: { r: 0, c: 0 }, e: { r: 0, c: 9 } }]
   ws['!rows'] = [{ hpt: 36 }]
   applyStyle(ws, headerRow, headerRow + 1, dataEndRow, 11)
   XLSX.utils.book_append_sheet(wb, ws, '询价单')
   XLSX.writeFile(wb, '询价单_' + (inv.title || '').substring(0, 20) + '.xlsx')
}

function exportQuotationXlsx(inv) {
   if (!inv) return
   const wb = XLSX.utils.book_new()
   const drafts = (inv.draft_quote_json || []).filter(d => d.part_no !== QUOTE_META_PART_NO)
   const scopeJson = inv.scope_json || []
   const refTotal = scopeJson.reduce((s, p) => s + (p.total_amount || 0), 0)
   const data = [
      ['报价单', '', '', '', '', '', '', '', '', '', '', '参考总价', refTotal.toFixed(2)],
      ['客户（询价方）', inv.customer_name || '', '', '订单号', inv.order_no || ''],
      ['我方（加工方）', inv.supplier_name || ''],
      [],
      ['模具号', '零件编号', '零件名称', '数量', '规格', '参考单价', '参考合计', '报价单价(元)', '报价总计(元)'],
   ]
   const headerRow = 4
   for (const l of drafts) {
      const scopeItem = scopeJson.find(s => s.part_no === l.part_no) || {}
      data.push([scopeItem.mold_code || '', l.part_no, l.part_name, l.qty || 1, scopeItem.spec || '', scopeItem.unit_price || 0, scopeItem.total_amount || 0, l.unit_price || 0, l.total_price || 0])
   }
   const dataEndRow = headerRow + drafts.length
   const grandTotal = drafts.reduce((s, l) => s + (l.total_price || 0), 0)
   data.push(['', '', '', '', '', '', '合计：', grandTotal.toFixed(2)])
   const ws = XLSX.utils.aoa_to_sheet(data)
   ws['!cols'] = [{ wch: 14 }, { wch: 12 }, { wch: 16 }, { wch: 8 }, { wch: 18 }, { wch: 12 }, { wch: 12 }, { wch: 14 }, { wch: 14 }]
   ws['!merges'] = [{ s: { r: 0, c: 0 }, e: { r: 0, c: 10 } }]
   ws['!rows'] = [{ hpt: 36 }]
   applyStyle(ws, headerRow, headerRow + 1, dataEndRow, 9)
   XLSX.utils.book_append_sheet(wb, ws, '报价单')
   XLSX.writeFile(wb, '报价单_' + (inv.title || '').substring(0, 20) + '.xlsx')
}

function applyRouteQuery() {
   const { invitation_id, action, status } = route.query
   if (status) queryParams.value.status = String(status)
   if (!invitation_id) return
   const inv = list.value.find(i => String(i.invitation_id) === String(invitation_id))
   if (!inv) return
   if (action === 'quote' || inv.invitation_status === 'sent' || inv.invitation_status === 'draft_quoted') {
      openQuoteForm(inv)
   }
}

onMounted(() => loadList().then(() => applyRouteQuery()))
onActivated(() => loadList().then(() => applyRouteQuery()))
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
.mr4 { margin-right: 4px; }

:deep(.quote-dialog-compact.el-dialog) { width: min(1280px, 94vw) !important; margin-top: 2vh !important; }
:deep(.quote-dialog-compact .el-dialog__header) { padding: 12px 16px 8px; margin-right: 0; }
:deep(.quote-dialog-compact .el-dialog__body) { padding: 6px 12px 8px; max-height: calc(100vh - 110px); overflow: hidden; }
:deep(.quote-dialog-compact .el-dialog__footer) { padding: 8px 12px 12px; }
.quote-dialog-body { display: flex; flex-direction: column; max-height: calc(100vh - 150px); gap: 6px; width: 100%; }
.quote-desc { flex-shrink: 0; }
.quote-desc :deep(.el-descriptions__cell) { padding: 4px 8px !important; }
.quote-mode-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; flex-shrink: 0; padding: 6px 10px; background: #f5f7fa; border-radius: 4px; }
.quote-mode-bar :deep(.el-radio-button__inner) { padding: 6px 12px; }
.quote-mode-label { font-size: 13px; color: #606266; }
.lump-sum-input { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.quote-sum-preview { font-size: 13px; margin-left: auto; }
.sum-red { color: #f56c6c; font-size: 15px; }
.quote-table-scroll { flex: 1; min-height: 0; width: 100%; overflow: auto; border: 1px solid #dcdfe6; border-radius: 4px; }
.quote-table-wrap { width: 100%; }
.qt-header, .qt-row { display: grid; align-items: center; font-size: 12px; }
.quote-table-wrap.hide-ref:not(.mode-lump) .qt-header, .quote-table-wrap.hide-ref:not(.mode-lump) .qt-row { grid-template-columns: 1.15fr 0.7fr 0.8fr 0.55fr 0.4fr 1.15fr 1.45fr minmax(100px,112px) minmax(52px,64px) 80px; }
.quote-table-wrap.hide-ref.mode-lump .qt-header, .quote-table-wrap.hide-ref.mode-lump .qt-row { grid-template-columns: 1.15fr 0.7fr 0.8fr 0.55fr 0.4fr 1.15fr 1.4fr 2.2fr 0.55fr; }
.quote-table-wrap:not(.hide-ref):not(.mode-lump) .qt-header, .quote-table-wrap:not(.hide-ref):not(.mode-lump) .qt-row { grid-template-columns: 1fr 0.65fr 0.75fr 0.5fr 0.38fr 0.95fr 1.25fr 0.55fr 0.55fr 0.5fr 0.5fr minmax(100px,112px) minmax(52px,64px) 80px; }
.quote-table-wrap:not(.hide-ref).mode-lump .qt-header, .quote-table-wrap:not(.hide-ref).mode-lump .qt-row { grid-template-columns: 1fr 0.65fr 0.75fr 0.5fr 0.38fr 1fr 1.25fr 0.55fr 0.55fr 0.5fr 0.5fr 2.1fr 0.5fr; }
.qt-header { background: #409eff; color: #fff; font-weight: bold; position: sticky; top: 0; z-index: 2; }
.qt-header > span { padding: 6px 4px; text-align: center; border-right: 1px solid rgba(255,255,255,0.25); font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.qt-header > span:last-child { border-right: none; }
.qt-row { border-top: 1px solid #ebeef5; }
.quote-data-row:nth-child(even) { background: #fafafa; }
.qt-total-row { background: #f5f7fa; position: sticky; bottom: 0; z-index: 1; }
.qt-row > span { padding: 4px 5px; border-right: 1px solid #ebeef5; min-width: 0; }
.qt-row > span:last-child { border-right: none; }
.col-total-label { font-weight: bold; text-align: right; padding-right: 6px !important; }
.qc-mold-code, .qc-part-no, .qc-part-name, .qc-material, .qc-qty, .qc-spec { text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.qc-process { text-align: left; display: flex; flex-wrap: wrap; gap: 2px; overflow: hidden; }
.qc-process :deep(.el-tag) { height: 18px; padding: 0 4px; font-size: 10px; line-height: 16px; }
.qc-ref-price, .qc-ref-heat, .qc-ref-unit, .qc-ref-total { text-align: right; font-size: 11px; color: #909399; padding-right: 4px !important; }
.ref-sum { color: #409eff; font-weight: 600; }
.qc-price { text-align: center; padding: 2px 4px !important; overflow: hidden; }
.qc-price :deep(.el-input-number) { width: 100% !important; max-width: 108px; }
.qc-total.cell-num { text-align: right; padding-right: 6px !important; font-weight: 600; font-size: 12px; }
.qc-drawing { text-align: center; white-space: nowrap; }
.no-drawing { color: #999; font-size: 11px; }
.qc-lump-total { text-align: right; padding-right: 10px !important; font-weight: bold; font-size: 14px; white-space: nowrap; }
.quote-footer-meta { flex-shrink: 0; display: flex; align-items: center; gap: 12px; font-size: 12px; color: #909399; }
.delivery-date-field { display: flex; align-items: center; gap: 4px; font-size: 13px; color: #303133; font-weight: 500; }
.inquiry-note-inline { flex: 1; line-height: 1.4; }
.quote-remark { flex-shrink: 0; }
.quote-remark :deep(.el-textarea__inner) { min-height: 32px !important; padding: 4px 8px; }
</style>
