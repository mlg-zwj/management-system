<template>
   <div class="app-container">
      <el-form :inline="true" :model="queryParams" class="mb8">
         <el-form-item label="状态">
            <el-select v-model="queryParams.status" placeholder="全部" clearable style="width:140px">
               <el-option label="进行中" value="open" />
               <el-option label="已结案" value="closed" />
               <el-option label="已拒绝" value="rejected" />
               <el-option label="已取消" value="cancelled" />
            </el-select>
         </el-form-item>
         <el-form-item label="阶段">
            <el-select v-model="queryParams.stage" placeholder="全部" clearable style="width:140px">
               <el-option label="待接单" value="pending_accept" />
               <el-option label="原料收货" value="material_receiving" />
               <el-option label="生产中" value="producing" />
               <el-option label="成品在途" value="shipping" />
               <el-option label="已交付" value="delivered" />
            </el-select>
         </el-form-item>
         <el-form-item>
            <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
            <el-button icon="Refresh" @click="resetQuery">重置</el-button>
         </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="orderList">
         <el-table-column label="工单号" prop="order_no" width="180" />
         <el-table-column label="供应商" prop="supplier_name" width="160" />
         <el-table-column label="项目名称" prop="project_name" :show-overflow-tooltip="true" />
         <el-table-column label="项目编号" prop="project_no" width="140" />
         <el-table-column label="模具号" width="140">
            <template #default="scope">
               {{ firstMoldCode(scope.row) || '-' }}
            </template>
         </el-table-column>
         <el-table-column label="委外类型" width="100" align="center">
            <template #default="scope">
               <el-tag v-if="scope.row.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
               <el-tag v-else type="primary" size="small">零件委外</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="总金额" width="120" align="center">
            <template #default="scope">
               <span v-if="scope.row.total_amount" style="color:#F56C6C;font-weight:bold">¥{{ scope.row.total_amount }}</span>
               <span v-else-if="scope.row.unit_price" style="color:#F56C6C;font-weight:bold">¥{{ scope.row.unit_price }}</span>
               <span v-else>-</span>
            </template>
         </el-table-column>
         <el-table-column label="交期" width="120" align="center">
            <template #default="scope">{{ scope.row.delivery_date || '-' }}</template>
         </el-table-column>
         <el-table-column label="状态/阶段" width="120" align="center">
            <template #default="scope">
               <el-tag v-if="scope.row.status === 'rejected'" type="danger" size="small">已拒绝</el-tag>
               <el-tag v-else-if="scope.row.status === 'cancelled'" type="danger" size="small">已取消</el-tag>
               <el-tag v-else :type="scope.row.stage === 'delivered' ? 'success' : 'warning'" size="small">
                  {{ displayStatus(scope.row) }}
               </el-tag>
            </template>
         </el-table-column>
         <el-table-column label="制单日期" width="180" align="center">
            <template #default="scope">
               {{ scope.row.created_at ? scope.row.created_at.replace('T', ' ').substring(0, 19) : '-' }}
            </template>
         </el-table-column>
         <el-table-column label="操作" align="center" width="200">
            <template #default="scope">
               <el-button link type="primary" icon="View" @click="openPreview(scope.row)">预览</el-button>
               <el-button link type="primary" icon="Download" @click="exportOrderPdf(scope.row)">导出工单</el-button>
            </template>
         </el-table-column>
      </el-table>

      <pagination v-show="total > 0" :total="total" v-model:page="queryParams.page_num" v-model:limit="queryParams.page_size" @pagination="getList" />

      <!-- 预览对话框 -->
      <el-dialog title="委外工单预览" v-model="previewOpen" width="800px" append-to-body>
         <div ref="previewRef" v-html="previewHtml"></div>
         <template #footer>
            <el-button @click="previewOpen = false">关 闭</el-button>
            <el-button type="primary" icon="Download" @click="exportFromPreview">导出 PDF</el-button>
         </template>
      </el-dialog>
   </div>
</template>

<script setup name="Order">
import { ref, getCurrentInstance, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { listOrder } from '@/api/entrust/order'
import { displayOrderStatus } from '@/utils/entrustOrder'

const { proxy } = getCurrentInstance()
const route = useRoute()

const loading = ref(false)
const orderList = ref([])
const total = ref(0)
const queryParams = ref({
   page_num: 1,
   page_size: 10,
   status: '',
   stage: '',
})

function displayStatus(row) {
   return displayOrderStatus(row)
}

function firstMoldCode(row) {
   const scope = row.scope_json || []
   if (!scope.length) return ''
   return scope[0].mold_code || ''
}

// 预览
const previewOpen = ref(false)
const previewHtml = ref('')
const previewRow = ref(null)

function getList() {
   loading.value = true
   const params = { page_num: queryParams.value.page_num, page_size: queryParams.value.page_size }
   if (queryParams.value.status) params.status = queryParams.value.status
   if (queryParams.value.stage) params.stage = queryParams.value.stage
   return listOrder(params).then(res => {
      orderList.value = res.rows || []
      total.value = res.total || 0
      loading.value = false
   }).catch(() => { loading.value = false })
}

function applyRouteQuery() {
   const oid = route.query.order_id
   if (!oid) return
   const row = orderList.value.find(o => String(o.id) === String(oid))
   if (row) openPreview(row)
}

function handleQuery() {
   queryParams.value.page_num = 1
   getList()
}

function resetQuery() {
   queryParams.value.status = ''
   queryParams.value.stage = ''
   queryParams.value.page_num = 1
   getList()
}

// ---- 生成工单 HTML ----
function buildOrderHtml(row) {
   const scopeJson = row.scope_json || []
   const quoteLines = row.lines_json || []
   const today = row.created_at ? row.created_at.substring(0, 10) : new Date().toISOString().slice(0, 10)
   const supContact = row.supplier_contact || ''
   const supPhone = row.supplier_phone || ''
   const supAddress = row.supplier_address || ''
   const cellPad = 'padding:6px 8px;'
   const borderStyle = 'border:1px solid #999;'

   // 订单级别价格
   const orderUnitPrice = row.unit_price != null ? Number(row.unit_price) : null
   const orderQty = row.quantity || 1
   const orderTotal = row.total_amount != null ? Number(row.total_amount) : null
   // 优先用订单总金额，其次累加报价明细，再其次用单价×数量
   const grandTotal = orderTotal
     || quoteLines.reduce((s, l) => s + (Number(l.total_price) || 0), 0)
     || (orderUnitPrice != null ? orderUnitPrice * orderQty : 0)

   // 构建零件行
   let partsRows = ''
   if (scopeJson.length > 0) {
      for (let i = 0; i < scopeJson.length; i++) {
         const p = scopeJson[i]
         const quote = quoteLines.find(l => l.part_no === p.part_no) || {}
         const linePrice = quote.unit_price != null ? Number(quote.unit_price) : ''
         const lineTotal = quote.total_price != null ? Number(quote.total_price) : ''
         partsRows += `
           <tr>
             <td style="${cellPad}${borderStyle}text-align:center;">${i + 1}</td>
             <td style="${cellPad}${borderStyle}">${p.mold_code || ''}</td>
             <td style="${cellPad}${borderStyle}">${p.part_no || ''}</td>
             <td style="${cellPad}${borderStyle}">${p.part_name || ''}</td>
             <td style="${cellPad}${borderStyle}">${p.material || ''}</td>
             <td style="${cellPad}${borderStyle}text-align:center;">${p.qty || 1}</td>
             <td style="${cellPad}${borderStyle}">${p.spec || ''}</td>
             <td style="${cellPad}${borderStyle}">${(p.processes || []).join('、')}</td>
             <td style="${cellPad}${borderStyle}text-align:right;">${linePrice !== '' ? linePrice.toFixed(2) : ''}</td>
             <td style="${cellPad}${borderStyle}text-align:right;">${lineTotal !== '' ? lineTotal.toFixed(2) : ''}</td>
           </tr>`
      }
   } else {
      // scope_json 为空时用订单自身数据展示一行
      partsRows = `
        <tr>
          <td style="${cellPad}${borderStyle}text-align:center;">1</td>
          <td style="${cellPad}${borderStyle}">-</td>
          <td style="${cellPad}${borderStyle}">${row.project_no || ''}</td>
          <td style="${cellPad}${borderStyle}">${row.project_name || ''}</td>
          <td style="${cellPad}${borderStyle}">-</td>
          <td style="${cellPad}${borderStyle}text-align:center;">${orderQty}</td>
          <td style="${cellPad}${borderStyle}">${row.process_name || ''}</td>
          <td style="${cellPad}${borderStyle}">${row.process_name || '-'}</td>
          <td style="${cellPad}${borderStyle}text-align:right;">${orderUnitPrice != null ? orderUnitPrice.toFixed(2) : '-'}</td>
          <td style="${cellPad}${borderStyle}text-align:right;">${grandTotal ? grandTotal.toFixed(2) : '-'}</td>
        </tr>`
   }

   // 备注内容：优先用订单 remark，其次用项目名称
   const remark = row.remark || row.project_name || ''

   return `
    <div style="font-family:'Microsoft YaHei','SimSun',sans-serif;width:700px;padding:30px 40px;color:#333;font-size:13px;">
      <div style="text-align:center;font-size:22px;font-weight:bold;letter-spacing:6px;margin-bottom:20px;">瑞利杰委外加工订单</div>
      <table style="width:100%;border-collapse:collapse;margin-bottom:14px;" cellpadding="4" border="1" bordercolor="#bbb">
        <tr>
          <td style="${cellPad}width:15%;font-weight:bold;background:#f5f7fa;${borderStyle}">供应商：</td>
          <td style="${cellPad}width:35%;${borderStyle}">${row.supplier_name || ''}</td>
          <td style="${cellPad}width:15%;font-weight:bold;background:#f5f7fa;${borderStyle}">订单组织：</td>
          <td style="${cellPad}width:35%;${borderStyle}">青岛瑞利杰金属有限公司</td>
        </tr>
        <tr>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">单号：</td>
          <td style="${cellPad}${borderStyle}">${row.order_no || ''}</td>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">制单日期：</td>
          <td style="${cellPad}${borderStyle}">${today}</td>
        </tr>
        <tr>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">备注：</td>
          <td style="${cellPad}${borderStyle}">${remark}</td>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">交期：</td>
          <td style="${cellPad}${borderStyle}">${row.delivery_date || ''}</td>
        </tr>
        <tr>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">币种：</td>
          <td style="${cellPad}${borderStyle}">人民币</td>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">备料情况：</td>
          <td style="${cellPad}${borderStyle}">${row.material_preparation === 'supplier' ? '加工方备料' : '我方备料'}</td>
        </tr>
        <tr>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">联系人：</td>
          <td style="${cellPad}${borderStyle}">${supContact}</td>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">联系电话：</td>
          <td style="${cellPad}${borderStyle}">${supPhone}</td>
        </tr>
        <tr>
          <td style="${cellPad}font-weight:bold;background:#f5f7fa;${borderStyle}">地址：</td>
          <td style="${cellPad}${borderStyle}" colspan="3">${supAddress}</td>
        </tr>
      </table>
      <table style="width:100%;border-collapse:collapse;margin-bottom:16px;" cellpadding="0" border="1" bordercolor="#999">
        <thead>
          <tr style="background:#409EFF;color:#fff;font-weight:bold;text-align:center;font-size:12px;">
            <th style="${cellPad}width:24px;">序号</th>
            <th style="${cellPad}width:48px;">模具号</th>
            <th style="${cellPad}width:48px;">零件编号</th>
            <th style="${cellPad}width:56px;">零件名称</th>
            <th style="${cellPad}width:36px;">材料</th>
            <th style="${cellPad}width:28px;">数量</th>
            <th style="${cellPad}width:100px;">规格</th>
            <th style="${cellPad}">所需工艺</th>
            <th style="${cellPad}width:48px;">单价(元)</th>
            <th style="${cellPad}width:56px;">总计(元)</th>
          </tr>
        </thead>
        <tbody style="font-size:12px;">
          ${partsRows}
          <tr style="font-weight:bold;font-size:13px;">
            <td style="${cellPad}${borderStyle}text-align:right;" colspan="8">合计：</td>
            <td style="${cellPad}${borderStyle}"></td>
            <td style="${cellPad}${borderStyle}text-align:right;color:#F56C6C;font-size:14px;">¥${grandTotal.toFixed(2)}</td>
          </tr>
        </tbody>
      </table>
      <div style="margin-top:20px;display:flex;justify-content:space-between;font-size:12px;color:#666;">
        <span>制单人：______________</span>
        <span>审核人：______________</span>
        <span>供应商确认：______________</span>
      </div>
    </div>
  `
}

// ---- 预览 ----
function openPreview(row) {
   previewRow.value = row
   previewHtml.value = buildOrderHtml(row)
   previewOpen.value = true
}

// ---- 从预览导出 PDF ----
function exportFromPreview() {
   const row = previewRow.value
   if (!row) return
   const temp = document.createElement('div')
   temp.innerHTML = buildOrderHtml(row)
   document.body.appendChild(temp)

   const opt = {
      margin: [10, 10, 10, 10],
      filename: `委外工单_${row.order_no || ''}_${row.supplier_name || ''}.pdf`,
      image: { type: 'jpeg', quality: 0.98 },
      html2canvas: { scale: 2, useCORS: true },
      jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
   }

   import('html2pdf.js').then(module => {
      const html2pdf = module.default || module
      html2pdf().set(opt).from(temp.firstElementChild).save().then(() => {
         document.body.removeChild(temp)
      }).catch(() => {
         proxy.$modal.msgError('PDF导出失败')
         document.body.removeChild(temp)
      })
   }).catch(() => {
      proxy.$modal.msgError('PDF组件加载失败')
      document.body.removeChild(temp)
   })
}

// ---- 直接导出委外工单 PDF ----
function exportOrderPdf(row) {
   previewRow.value = row
   exportFromPreview()
}

onMounted(() => getList().then(() => applyRouteQuery()))
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>
