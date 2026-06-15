<template>
   <div class="app-container">
      <el-form :inline="true" :model="queryParams" class="mb8">
         <el-form-item label="状态">
            <el-select v-model="queryParams.status" placeholder="全部" clearable style="width:140px">
               <el-option label="进行中" value="open" />
               <el-option label="退货中" value="returning" />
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
               <el-tag v-else-if="scope.row.outsource_type === 'mold'" type="success" size="small">模具委外</el-tag>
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
               <el-tag v-else-if="scope.row.status === 'returning'" type="warning" size="small">退货中</el-tag>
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
         <el-table-column label="操作" align="center" width="340">
            <template #default="scope">
               <el-button link type="primary" icon="View" @click="openPreview(scope.row)">预览</el-button>
               <el-button link type="primary" icon="Download" @click="exportOrderPdf(scope.row)">导出工单</el-button>
               <el-button v-if="canShowSupplyBtn(scope.row)" link type="warning" icon="Box" @click="openSupplyDialog(scope.row)">供料处理</el-button>
               <el-button v-if="canCancelOrder(scope.row)" link type="danger" icon="CircleClose" @click="openCancelDialog(scope.row)">撤单</el-button>
               <el-button v-if="canConfirmReturn(scope.row)" link type="success" icon="CircleCheck" @click="handleConfirmReturn(scope.row)">退货到货</el-button>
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

      <!-- 供料处理对话框 -->
      <el-dialog title="供料处理" v-model="supplyOpen" width="1100px" append-to-body destroy-on-close top="3vh">
         <div v-loading="supplyLoading">
            <!-- 基本信息 -->
            <el-descriptions :column="3" border class="mb8" v-if="supplyData.order">
               <el-descriptions-item label="工单号">{{ supplyData.order.order_no }}</el-descriptions-item>
               <el-descriptions-item label="委外类型">
                  <el-tag v-if="supplyData.order.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
                  <el-tag v-else-if="supplyData.order.outsource_type === 'mold'" type="success" size="small">模具委外</el-tag>
                  <el-tag v-else type="primary" size="small">零件委外</el-tag>
               </el-descriptions-item>
               <el-descriptions-item label="阶段">{{ displayStatus(supplyData.order) }}</el-descriptions-item>
            </el-descriptions>

            <!-- 加工商收货地址 -->
            <el-descriptions :column="2" border class="mb8" v-if="supplyData.supplier">
               <el-descriptions-item label="加工商">{{ supplyData.supplier.name }}</el-descriptions-item>
               <el-descriptions-item label="联系人">{{ supplyData.supplier.contact_name || '-' }} {{ supplyData.supplier.contact_phone || '' }}</el-descriptions-item>
               <el-descriptions-item label="收货地址" :span="2">{{ [supplyData.supplier.province, supplyData.supplier.city, supplyData.supplier.district, supplyData.supplier.address].filter(Boolean).join(' ') || '-' }}</el-descriptions-item>
            </el-descriptions>

            <!-- 零件列表 + 供料发货 -->
            <div v-if="!supplyReadOnly" style="display:flex;align-items:center;justify-content:space-between;margin:12px 0 8px">
               <h4 style="margin:0">零件供料状态</h4>
               <el-button size="small" type="success" plain @click="autoFillAll">一键全填满</el-button>
            </div>
            <h4 v-else style="margin:12px 0 8px">零件供料状态</h4>
            <el-table :data="supplyData.parts || []" border size="small" class="mb8">
               <el-table-column label="零件号" prop="part_no" width="130" show-overflow-tooltip />
               <el-table-column label="零件名称" prop="part_name" width="120" show-overflow-tooltip />
               <el-table-column label="需求量" prop="order_qty" width="70" align="center" />
               <el-table-column label="已发货" prop="shipped_qty" width="70" align="center" />
               <el-table-column label="待发货" width="70" align="center">
                  <template #default="scope">{{ scope.row.remaining_qty }}</template>
               </el-table-column>
               <el-table-column label="发货状态" width="90" align="center">
                  <template #default="scope">
                     <el-tag v-if="scope.row.ship_status === 'shipped'" type="success" size="small">已发货</el-tag>
                     <el-tag v-else-if="scope.row.ship_status === 'partial'" type="warning" size="small">部分发货</el-tag>
                     <el-tag v-else-if="scope.row.ship_status === 'not_shipped'" type="info" size="small">未发货</el-tag>
                     <span v-else>-</span>
                  </template>
               </el-table-column>
               <el-table-column v-if="showSupplyColumn('material_stock')" label="物料库存" width="90" align="center">
                  <template #default="scope">
                     <span v-if="scope.row.inventory_qty > 0" style="color:#67C23A;font-weight:600">{{ scope.row.inventory_qty }}</span>
                     <span v-else style="color:#909399">0</span>
                  </template>
               </el-table-column>
               <el-table-column v-if="showSupplyColumn('semi_finished_stock')" label="半成品库存" width="100" align="center">
                  <template #default="scope">
                     <span v-if="scope.row.semi_finished_qty > 0" style="color:#E6A23C;font-weight:600">{{ scope.row.semi_finished_qty }}</span>
                     <span v-else style="color:#909399">0</span>
                  </template>
               </el-table-column>
               <el-table-column v-if="showSupplyColumn('purchase_direct')" label="采购数量" width="90" align="center">
                  <template #default="scope">
                     <span v-if="scope.row.purchase_qty > 0" style="color:#409EFF;font-weight:600">{{ scope.row.purchase_qty }}</span>
                     <span v-else style="color:#909399">0</span>
                  </template>
               </el-table-column>
               <el-table-column v-if="showSupplyColumn('purchase_direct')" label="采购订单" min-width="200">
                  <template #default="scope">
                     <template v-if="scope.row.purchase_orders && scope.row.purchase_orders.length">
                        <div v-for="po in scope.row.purchase_orders" :key="po.order_no" style="margin-bottom:2px;font-size:13px">
                           <span style="color:#409EFF;font-weight:500">{{ po.order_no }}</span>
                           <span style="color:#909399">（{{ po.partner_name }}，{{ po.quantity }}）</span>
                        </div>
                     </template>
                     <span v-else style="color:#c0c4cc">—</span>
                  </template>
               </el-table-column>
               <el-table-column v-if="!supplyReadOnly" label="本次发货量" width="120" align="center">
                  <template #default="scope">
                     <el-input-number
                        v-if="scope.row.remaining_qty > 0 && scope.row.material_required && supplyMaxQty(scope.row) > 0"
                        v-model="scope.row._ship_qty"
                        :min="0"
                        :max="supplyMaxQty(scope.row)"
                        :controls="false"
                        size="small"
                        style="width:80px"
                     />
                     <span v-else-if="supplyMaxQty(scope.row) <= 0 && scope.row.remaining_qty > 0">
                        <el-tag type="danger" size="small">来源不足</el-tag>
                     </span>
                     <span v-else>-</span>
                  </template>
               </el-table-column>
            </el-table>

            <!-- 发货信息（仅有效工单可操作） -->
            <template v-if="!supplyReadOnly">
            <el-divider content-position="left">发货信息</el-divider>
            <el-form :inline="true" size="small">
               <el-form-item label="供料来源">
                  <el-select v-model="supplySourceType" style="width:160px">
                     <el-option v-if="showSupplyColumn('material_stock')" label="物料库" value="material_stock" />
                     <el-option v-if="showSupplyColumn('semi_finished_stock')" label="半成品库" value="semi_finished_stock" />
                     <el-option v-if="showSupplyColumn('purchase_direct')" label="采购直发" value="purchase_direct" />
                  </el-select>
               </el-form-item>
               <el-form-item label="物流公司">
                  <el-input v-model="supplyLogistics" placeholder="可选" style="width:140px" />
               </el-form-item>
               <el-form-item label="运单号">
                  <el-input v-model="supplyTrackingNo" placeholder="可选" style="width:160px" />
               </el-form-item>
               <el-form-item label="备注">
                  <el-input v-model="supplyRemark" placeholder="可选" style="width:180px" />
               </el-form-item>
            </el-form>
            </template>
            <div v-if="supplyData.shipments && supplyData.shipments.length">
               <h4 style="margin:12px 0 8px">发货记录</h4>
               <el-table :data="supplyData.shipments" border size="small" max-height="200">
                  <el-table-column label="发货单号" prop="shipment_no" width="160" />
                  <el-table-column label="来源" width="100" align="center">
                     <template #default="scope">
                        <el-tag v-if="scope.row.source_type === 'material_stock'" type="primary" size="small">物料库</el-tag>
                        <el-tag v-else-if="scope.row.source_type === 'semi_finished_stock'" type="warning" size="small">半成品库</el-tag>
                        <el-tag v-else-if="scope.row.source_type === 'purchase_direct'" size="small">采购直发</el-tag>
                     </template>
                  </el-table-column>
                  <el-table-column label="发货状态" width="110" align="center">
                     <template #default="scope">
                        <el-tag v-if="scope.row.delivery_status === 'cancelled'" type="info" size="small">已取消</el-tag>
                        <el-tag v-else-if="scope.row.delivery_status === 'shipped'" type="success" size="small">已发货</el-tag>
                        <el-tag v-else-if="scope.row.delivery_status === 'pending'" type="warning" size="small">待供应商发货</el-tag>
                     </template>
                  </el-table-column>
                  <el-table-column label="物流" width="200">
                     <template #default="scope">{{ scope.row.logistics_company }} {{ scope.row.tracking_no }}</template>
                  </el-table-column>
                  <el-table-column label="明细">
                     <template #default="scope">
                        <span v-for="(ln, idx) in scope.row.lines" :key="idx">
                           {{ ln.part_no }}×{{ ln.qty }}
                           <el-tag v-if="ln.receipt_status === 'received'" type="success" size="small" style="margin-left:2px">已收</el-tag>
                           <el-tag v-else-if="ln.receipt_status === 'partial'" type="warning" size="small" style="margin-left:2px">部分收</el-tag>
                           <span v-if="idx < scope.row.lines.length - 1">；</span>
                        </span>
                     </template>
                  </el-table-column>
                  <el-table-column label="发货时间" width="140">
                     <template #default="scope">{{ (scope.row.shipped_at || '').substring(0, 16) }}</template>
                  </el-table-column>
               </el-table>
            </div>
         </div>

         <template #footer>
            <el-button @click="supplyOpen = false">关闭</el-button>
            <el-button v-if="!supplyReadOnly" type="primary" :loading="supplySubmitting" :disabled="!hasShipLines" @click="submitSupply">确认发货</el-button>
         </template>
      </el-dialog>

      <!-- 撤单对话框 -->
      <el-dialog title="撤单" v-model="cancelOpen" width="600px" append-to-body destroy-on-close>
         <el-descriptions :column="2" border class="mb8">
            <el-descriptions-item label="工单号">{{ cancelRow?.order_no }}</el-descriptions-item>
            <el-descriptions-item label="供应商">{{ cancelRow?.supplier_name }}</el-descriptions-item>
            <el-descriptions-item label="当前阶段">{{ displayStatus(cancelRow) }}</el-descriptions-item>
            <el-descriptions-item label="委外类型">
               <el-tag v-if="cancelRow?.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
               <el-tag v-else-if="cancelRow?.outsource_type === 'mold'" type="success" size="small">模具委外</el-tag>
               <el-tag v-else type="primary" size="small">零件委外</el-tag>
            </el-descriptions-item>
         </el-descriptions>

         <el-alert v-if="cancelInfo" :type="cancelInfo.can_cancel ? 'warning' : 'error'" :closable="false" class="mb8" show-icon>
            <template #title>{{ cancelInfo.message }}</template>
         </el-alert>

         <el-form v-if="cancelInfo?.can_cancel" label-width="80px" style="margin-top:12px">
            <el-form-item label="撤单原因">
               <el-input v-model="cancelReason" type="textarea" :rows="3" placeholder="请输入撤单原因" maxlength="500" show-word-limit />
            </el-form-item>
         </el-form>

         <template #footer>
            <el-button @click="cancelOpen = false">取消</el-button>
            <el-button v-if="cancelInfo?.can_cancel" type="danger" :loading="cancelSubmitting" @click="submitCancel">
               确认撤单
            </el-button>
         </template>
      </el-dialog>
   </div>
</template>

<script setup name="Order">
import { ref, computed, getCurrentInstance, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { listOrder } from '@/api/entrust/order'
import { getSupplyInfo, createSupplyShipment } from '@/api/entrust/materialSupply'
import { cancelEntrustOrder, getCancelInfo, confirmReturnReceived } from '@/api/entrust/fulfillment'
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
   const orderNo = String(route.query.orderNo || route.query.order_no || '').trim()
   if (orderNo) {
      const matched = orderList.value.find(o => String(o.order_no || '') === orderNo)
      if (matched) {
         openPreview(matched)
         return
      }
   }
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

// ---- 供料处理 ----
const supplyOpen = ref(false)
const supplyLoading = ref(false)
const supplySubmitting = ref(false)
const supplyData = ref({})
const supplySourceType = ref('material_stock')
const supplyLogistics = ref('')
const supplyTrackingNo = ref('')
const supplyRemark = ref('')

const hasShipLines = computed(() => {
   const parts = supplyData.value.parts || []
   return parts.some(p => p._ship_qty > 0)
})

function supplyMaxQty(part) {
   const remaining = part.remaining_qty || 0
   if (supplySourceType.value === 'purchase_direct') {
      return Math.min(remaining, part.purchase_qty || 0)
   }
   if (supplySourceType.value === 'semi_finished_stock') {
      return Math.min(remaining, part.semi_finished_qty || 0)
   }
   return Math.min(remaining, part.inventory_qty || 0)
}

function canShowSupplyBtn(row) {
   if (row.status === 'open') return ['accepted', 'material_receiving', 'producing'].includes(row.stage)
   // cancelled / returning 也可以查看（只读）
   if (row.status === 'cancelled' || row.status === 'returning') return true
   return false
}

const supplyReadOnly = computed(() => {
   const s = supplyData.value?.order?.status
   return s === 'cancelled' || s === 'returning'
})

function showSupplyColumn(source) {
   const parts = supplyData.value.parts || []
   return parts.some(p => (p.allowed_sources || []).includes(source))
}

function autoFillAll() {
   const parts = supplyData.value.parts || []
   parts.forEach(p => {
      if (p.remaining_qty > 0 && p.material_required) {
         const max = supplyMaxQty(p)
         p._ship_qty = max > 0 ? max : 0
      }
   })
}

async function openSupplyDialog(row) {
   supplyOpen.value = true
   supplyLoading.value = true
   supplySourceType.value = 'material_stock'
   supplyLogistics.value = ''
   supplyTrackingNo.value = ''
   supplyRemark.value = ''
   try {
      const res = await getSupplyInfo(row.id)
      supplyData.value = res.data || {}
      // 初始化发货数量
      const parts = supplyData.value.parts || []
      parts.forEach(p => { p._ship_qty = 0 })
      // 自动设置默认来源
      if (parts.length && parts[0].default_source_type) {
         supplySourceType.value = parts[0].default_source_type
      }
   } catch (e) {
      proxy.$modal.msgError('加载供料数据失败')
   } finally {
      supplyLoading.value = false
   }
}

async function submitSupply() {
   const parts = supplyData.value.parts || []
   const lines = parts.filter(p => p._ship_qty > 0).map(p => ({
      order_part_id: p.id,
      qty: p._ship_qty,
   }))
   if (!lines.length) {
      proxy.$modal.msgWarning('请填写发货数量')
      return
   }
   supplySubmitting.value = true
   try {
      await createSupplyShipment(supplyData.value.order.id, {
         lines,
         source_type: supplySourceType.value,
         logistics_company: supplyLogistics.value || undefined,
         tracking_no: supplyTrackingNo.value || undefined,
         remark: supplyRemark.value || undefined,
      })
      proxy.$modal.msgSuccess('发货成功')
      // 刷新数据
      const res = await getSupplyInfo(supplyData.value.order.id)
      supplyData.value = res.data || {}
      const newParts = supplyData.value.parts || []
      newParts.forEach(p => { p._ship_qty = 0 })
      getList()
   } catch (e) {
      // error handled by interceptor
   } finally {
      supplySubmitting.value = false
   }
}

// ---- 撤单 ----
const cancelOpen = ref(false)
const cancelRow = ref(null)
const cancelInfo = ref(null)
const cancelReason = ref('')
const cancelSubmitting = ref(false)

function canCancelOrder(row) {
   if (row.status !== 'open') return false
   // shipping/delivered 不允许撤单，其他阶段由后端判断场景
   return !['shipping', 'delivered'].includes(row.stage)
}

function canConfirmReturn(row) {
   return row.status === 'returning'
}

async function handleConfirmReturn(row) {
   try {
      await proxy.$modal.confirm(`确认工单 ${row.order_no} 的退货原料已到货？确认后将恢复库存并关闭工单。`)
      const res = await confirmReturnReceived(row.id)
      proxy.$modal.msgSuccess(res.msg || '退货到货已确认，库存已恢复')
      getList()
   } catch (e) {
      // cancelled or error
   }
}

async function openCancelDialog(row) {
   cancelRow.value = row
   cancelReason.value = ''
   cancelInfo.value = null
   cancelOpen.value = true
   try {
      const res = await getCancelInfo(row.id)
      cancelInfo.value = res.data || {}
   } catch (e) {
      // fallback
      const stage = row.stage
      if (stage === 'pending_accept' || stage === 'accepted') {
         cancelInfo.value = { can_cancel: true, scenario: 1, message: '当前阶段可直接撤单，撤单后将通知加工商。' }
      } else if (stage === 'material_receiving') {
         cancelInfo.value = { can_cancel: true, scenario: 2, message: '已发货但加工商尚未确认收货，撤单后将立即恢复库存。' }
      } else if (stage === 'producing') {
         cancelInfo.value = { can_cancel: false, message: '加工商已确认收货进入生产阶段，不允许撤单。' }
      } else {
         cancelInfo.value = { can_cancel: false, message: '当前阶段不允许撤单。' }
      }
   }
}

async function submitCancel() {
   if (!cancelReason.value.trim()) {
      proxy.$modal.msgWarning('请填写撤单原因')
      return
   }
   cancelSubmitting.value = true
   try {
      await cancelEntrustOrder(cancelRow.value.id, { reason: cancelReason.value })
      proxy.$modal.msgSuccess('撤单成功')
      cancelOpen.value = false
      getList()
   } catch (e) {
      // error handled by interceptor
   } finally {
      cancelSubmitting.value = false
   }
}

onMounted(() => getList().then(() => applyRouteQuery()))
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>
