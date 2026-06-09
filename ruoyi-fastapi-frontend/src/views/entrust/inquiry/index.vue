<template>
   <div class="app-container">
      <el-row :gutter="10" class="mb8">
         <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
      </el-row>

      <!-- 主表：按项目分组 -->
      <el-table ref="groupedTableRef" v-loading="loading" :data="groupedList" @expand-change="handleExpandChange" :row-class-name="rowClassName">
         <el-table-column type="expand">
            <template #default="scope">
               <div style="padding: 12px 20px">
                  <div style="font-weight:bold;margin-bottom:8px">加工方报价排名</div>
                  <el-table :data="scope.row.suppliers" border size="small" row-key="supplier_id">
                     <el-table-column type="expand" width="40">
                        <template #default="s">
                           <div v-if="s.row.quote_history && s.row.quote_history.length" style="padding:8px 12px 8px 48px">
                              <div style="font-weight:600;margin-bottom:6px;color:#606266">历史报价</div>
                              <el-table :data="s.row.quote_history" border size="small">
                                 <el-table-column label="报价时间" width="160" align="center">
                                    <template #default="h">
                                       {{ h.row.quoted_at ? String(h.row.quoted_at).replace('T',' ').substring(0,16) : '-' }}
                                    </template>
                                 </el-table-column>
                                 <el-table-column label="报价总额" width="120" align="center">
                                    <template #default="h">
                                       <span v-if="h.row.unit_price" style="color:#909399">¥{{ h.row.unit_price }}</span>
                                       <span v-else>-</span>
                                    </template>
                                 </el-table-column>
                                 <el-table-column label="备注" prop="note" min-width="120" :show-overflow-tooltip="true" />
                                 <el-table-column label="报价明细" min-width="200">
                                    <template #default="h">
                                       <template v-if="h.row.lines_json && h.row.lines_json.length">
                                          <span v-for="(line, idx) in h.row.lines_json" :key="idx" style="margin-right:12px">
                                             {{ line.part_name || line.part_no }}：¥{{ line.total_price || 0 }}
                                          </span>
                                       </template>
                                       <span v-else style="color:#999">-</span>
                                    </template>
                                 </el-table-column>
                              </el-table>
                           </div>
                           <div v-else style="padding:8px 48px;color:#999;font-size:13px">暂无历史报价</div>
                        </template>
                     </el-table-column>
                     <el-table-column label="排名" width="70" align="center">
                        <template #default="s">
                           <span v-if="s.row.rank" style="font-weight:bold;color:#409EFF">#{{ s.row.rank }}</span>
                           <span v-else style="color:#999">-</span>
                        </template>
                     </el-table-column>
                     <el-table-column label="加工方" prop="supplier_name" width="160" />
                     <el-table-column label="地区" width="100" align="center">
                        <template #default="s">
                           <el-tag v-if="String(s.row.province || '').replace('省','') === '山东' && String(s.row.city || '').replace('市','') === '青岛'" type="success" size="small">同城</el-tag>
                           <el-tag v-else-if="String(s.row.province || '').replace('省','') === '山东'" size="small">同省</el-tag>
                           <el-tag v-else type="info" size="small">外地</el-tag>
                        </template>
                     </el-table-column>
                     <el-table-column label="报价总额" width="120" align="center">
                        <template #default="s">
                           <span v-if="s.row.unit_price" style="color:#F56C6C;font-weight:bold">¥{{ s.row.unit_price }}</span>
                           <span v-else style="color:#999">-</span>
                        </template>
                     </el-table-column>
                     <el-table-column label="报价交期" width="180" align="center">
                        <template #default="s">
                           <div v-if="s.row.quote_delivery_date" class="delivery-badge" :class="getDeliveryClass(s)">
                              <span class="delivery-date-text">{{ s.row.quote_delivery_date }}</span>
                              <span class="delivery-days-text">{{ getDaysLabel(s.row.quote_delivery_date) }}</span>
                           </div>
                           <span v-else style="color:#999">-</span>
                        </template>
                     </el-table-column>
                     <el-table-column label="状态" width="110" align="center">
                        <template #default="s">
                           <el-tag v-if="s.row.invitation_status === 'sent' || s.row.invitation_status === 'draft_quoted'" type="info" size="small">待回复</el-tag>
                           <el-tag v-else-if="s.row.invitation_status === 'quoted'" type="success" size="small">已报价</el-tag>
                           <el-tag v-else-if="s.row.invitation_status === 'declined'" type="danger" size="small">已拒绝</el-tag>
                        </template>
                     </el-table-column>
                     <el-table-column label="报价时间" width="160" align="center">
                        <template #default="s">
                           <span v-if="s.row.quoted_at">{{ String(s.row.quoted_at).replace('T',' ').substring(0,16) }}</span>
                           <span v-else style="color:#999">-</span>
                        </template>
                     </el-table-column>
                     <el-table-column label="排名描述" min-width="140">
                        <template #default="s">
                           <span style="color:#999">{{ s.row.rank_description || '-' }}</span>
                        </template>
                     </el-table-column>
                     <el-table-column label="报价明细" min-width="200">
                        <template #default="s">
                           <template v-if="s.row.lines_json && s.row.lines_json.length">
                              <span v-for="(line, idx) in s.row.lines_json" :key="idx" style="margin-right:12px">
                                 {{ line.part_name || line.part_no }}：¥{{ line.total_price || 0 }}
                              </span>
                           </template>
                           <span v-else style="color:#999">-</span>
                        </template>
                     </el-table-column>
                     <el-table-column label="备注" width="140" :show-overflow-tooltip="true">
                        <template #default="s">{{ s.row.note || '-' }}</template>
                     </el-table-column>
                     <el-table-column label="操作" width="300" align="center">
                        <template #default="s">
                           <el-button
                              link type="primary"
                              @click="doAward(scope.row, s.row)"
                              v-if="canAward && s.row.unit_price && !s.row.has_effective_order"
                           >确认下单</el-button>
                           <el-tooltip
                              v-else-if="canAward && s.row.unit_price && s.row.has_effective_order"
                              :content="s.row.award_blocked_reason || '已存在有效订单，暂不可重复下单'"
                              placement="top"
                           >
                              <span class="award-disabled-tip">不可下单</span>
                           </el-tooltip>
                           <el-tag v-if="s.row.has_effective_order" type="warning" size="small" style="margin-right:8px">已有有效订单</el-tag>
                           <el-button link type="warning" @click="goChat(s.row)">对话</el-button>
                           <el-button link type="primary" @click="exportQuotationForSupplier(scope.row, s.row)" v-if="s.row.lines_json && s.row.lines_json.length">导出报价单</el-button>
                        </template>
                     </el-table-column>
                  </el-table>

                  <div style="margin-top: 16px">
                     <div style="font-weight:bold;margin-bottom:8px">项目图纸</div>
                     <EntrustDrawingBrowse
                        :fixed-project-no="scope.row.project_no"
                        :show-project-select="false"
                        :page-size="20"
                        table-size="small"
                     />
                  </div>
               </div>
            </template>
         </el-table-column>
         <el-table-column label="项目编号" prop="project_no" width="140" />
         <el-table-column label="项目名称" prop="project_name" :show-overflow-tooltip="true" />
         <el-table-column label="模具号" width="180" align="center">
            <template #default="scope">
               <template v-if="scope.row.mold_nos">
                  <template v-if="formatMoldNos(scope.row.mold_nos).collapsed">
                     <el-tooltip :content="scope.row.mold_nos" placement="top" :show-after="200">
                        <span>{{ formatMoldNos(scope.row.mold_nos).short }}</span>
                     </el-tooltip>
                  </template>
                  <span v-else>{{ scope.row.mold_nos }}</span>
               </template>
               <span v-else style="color:#c0c4cc">—</span>
            </template>
         </el-table-column>
         <el-table-column label="委外类型" width="100" align="center">
            <template #default="scope">
               <el-tag v-if="scope.row.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
               <el-tag v-else-if="scope.row.outsource_type === 'mold'" type="success" size="small">模具委外</el-tag>
               <el-tag v-else type="primary" size="small">零件委外</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="询价次数" prop="inquiry_count" width="100" align="center" />
         <el-table-column label="已报价/总数" width="120" align="center">
            <template #default="scope">
               <span style="color:#67C23A;font-weight:bold">{{ scope.row.quoted_supplier_count }}</span>
               <span> / {{ scope.row.total_supplier_count }}</span>
            </template>
         </el-table-column>
         <el-table-column label="下单状态" width="120" align="center">
            <template #default="scope">
               <el-tag v-if="scope.row.has_order" type="success" size="large" effect="dark">已下单</el-tag>
               <el-tag v-else-if="scope.row.quoted_supplier_count > 0" type="warning" size="large" effect="dark">待下单</el-tag>
               <el-tag v-else type="info" size="large">未报价</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="最近询价时间" prop="latest_inquiry_at" width="180" align="center">
            <template #default="scope">
               {{ scope.row.latest_inquiry_at ? scope.row.latest_inquiry_at.replace('T', ' ').substring(0, 19) : '-' }}
            </template>
         </el-table-column>
         <el-table-column label="操作" align="center" width="280" class-name="small-padding fixed-width">
            <template #default="scope">
               <el-button link type="primary" icon="Trophy" @click="handleAward(scope.row)" v-if="canAward && !scope.row.has_order">展开比价下单</el-button>
               <el-tooltip v-else-if="canAward && scope.row.has_order" content="该项目已有加工方存在有效订单，请在列表中查看各加工方状态" placement="top">
                  <span class="award-disabled-tip">已有有效订单</span>
               </el-tooltip>
               <el-button link type="primary" icon="Refresh" @click="refreshGroup(scope.row)">刷新</el-button>
               <el-button link type="primary" icon="Download" @click="exportInquiryXlsx(scope.row)">导出询价单</el-button>
               <el-button link type="warning" icon="Picture" @click="openDrawingPanel(scope.row)">图纸</el-button>
            </template>
         </el-table-column>
      </el-table>

      <pagination v-show="total > 0" :total="total" v-model:page="queryParams.page_num" v-model:limit="queryParams.page_size" @pagination="getList" />

      <!-- 图纸查看抽屉 -->
      <el-drawer
         v-model="drawingDrawerOpen"
         :title="drawingDrawerTitle"
         size="85%"
         destroy-on-close
         append-to-body
      >
         <EntrustDrawingBrowse
            v-if="drawingDrawerOpen"
            :fixed-project-no="drawingDrawerProjectNo"
            :show-project-select="false"
            :page-size="50"
         />
      </el-drawer>
   </div>
</template>

<script setup name="Inquiry">
import { getGroupedInquiryList, awardInquiry, updateDeliveryDate } from "@/api/entrust/inquiry";
import { useRouter, useRoute } from 'vue-router'
import { ref, computed, onActivated, onDeactivated, onMounted } from 'vue'
import * as XLSX from 'xlsx-js-style'
import { ENTRUST_CHAT_PATH } from '@/utils/entrustRoutes'
import useUserStore from '@/store/modules/user'
import EntrustDrawingBrowse from '@/components/EntrustDrawingBrowse/index.vue'

const { proxy } = getCurrentInstance();
const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

// 只有采购主管（及admin等）可以确认下单，采购人员无权下单
const canAward = computed(() => {
   const roles = userStore.roles || [];
   if (roles.includes('purchase_manager') || roles.includes('admin')) return true;
   if (roles.includes('purchase_user')) return false;
   return true; // 其他角色默认允许
});

const groupedList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const groupedTableRef = ref(null);

const queryParams = ref({
   page_num: 1,
   page_size: 10,
});

function getList() {
   loading.value = true;
   return getGroupedInquiryList(queryParams.value).then(response => {
      groupedList.value = response.rows || [];
      total.value = response.total || 0;
      loading.value = false;
   }).catch(() => {
      loading.value = false;
   });
}

function expandProjectFromQuery() {
   const pid = route.query.project_id
   if (!pid || !groupedTableRef.value) return
   const row = groupedList.value.find(g => String(g.project_id) === String(pid))
   if (row) {
      groupedTableRef.value.toggleRowExpansion(row, true)
   }
}

function rowClassName({ row }) {
   if (row.has_order) return 'ordered-row'
   if (row.quoted_supplier_count > 0) return 'pending-order-row'
   return ''
}

function handleExpandChange(row, expandedRows) {}

function onDeliveryDateChange(supplierRow) {
   const requestId = supplierRow.request_id
   if (!requestId) {
      proxy.$modal.msgWarning('无法更新：缺少询价单信息')
      return
   }
   const dateVal = supplierRow.delivery_date || ''
   updateDeliveryDate(requestId, dateVal).then(() => {
      proxy.$modal.msgSuccess('交付日期已更新')
   }).catch(() => {
      proxy.$modal.msgWarning('更新失败')
   })
}

// ---- 报价交期可视化 ----
function getDaysLabel(dateStr) {
   if (!dateStr) return ''
   const today = new Date()
   today.setHours(0, 0, 0, 0)
   const target = new Date(dateStr)
   target.setHours(0, 0, 0, 0)
   const diffMs = target - today
   const diffDays = Math.round(diffMs / (1000 * 60 * 60 * 24))
   if (diffDays < 0) return '已逾期' + Math.abs(diffDays) + '天'
   if (diffDays === 0) return '今天'
   if (diffDays === 1) return '明天'
   return diffDays + '天后'
}

function formatMoldNos(moldNos) {
   if (!moldNos) return { short: '', collapsed: false };
   const list = moldNos.split('、').filter(Boolean);
   if (list.length <= 2) return { short: moldNos, collapsed: false };
   return { short: list.slice(0, 2).join('、') + ' 等' + list.length + '个', collapsed: true };
}

function getDeliveryClass(s) {
   // Access the parent scope's suppliers list
   const data = s.store?.states?.data?.value || []
   let earliest = null
   for (const row of data) {
      if (row.quote_delivery_date) {
         if (!earliest || row.quote_delivery_date < earliest) {
            earliest = row.quote_delivery_date
         }
      }
   }
   if (!s.row.quote_delivery_date) return 'delivery-normal'
   if (earliest && s.row.quote_delivery_date === earliest) return 'delivery-earliest'
   return 'delivery-normal'
}

function handleAward(row) {
   if (groupedTableRef.value) {
      groupedTableRef.value.toggleRowExpansion(row, true);
   }
}

function refreshGroup(row) {
   getList();
}

function doAward(groupRow, supplier) {
   if (supplier.has_effective_order) {
      proxy.$modal.msgWarning(supplier.award_blocked_reason || '已存在有效订单，暂不可重复下单');
      return;
   }
   const inquiryId = supplier.request_id
   const quotationId = supplier.quotation_id
   if (!inquiryId || !quotationId) {
      proxy.$modal.msgWarning('缺少询价单或报价单信息');
      return;
   }
   proxy.$modal.confirm('确认选择「' + supplier.supplier_name + '」为下单方？报价：¥' + (supplier.unit_price || '-')).then(() => {
      return awardInquiry(inquiryId, quotationId);
   }).then(() => {
      proxy.$modal.msgSuccess("确认下单成功，等待加工商接单");
      getList();
   }).catch(() => {});
}

function goChat(supplier) {
   router.push({ path: ENTRUST_CHAT_PATH, query: { supplier_id: supplier.supplier_id } })
}

// ---- XLSX 样式辅助 ----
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

// ---- 合并所有询价单的零件信息 ----
function mergeScopeJson(inquiries) {
   const allParts = []
   for (const inv of inquiries) {
      if (inv.scope_json && inv.scope_json.length) {
         for (const p of inv.scope_json) {
            if (!allParts.find(x => x.part_no === p.part_no && x.part_name === p.part_name)) {
               allParts.push(p)
            }
         }
      }
   }
   return allParts
}

// ---- 图纸查看 ----
const drawingDrawerOpen = ref(false)
const drawingDrawerProjectNo = ref('')
const drawingDrawerTitle = computed(() =>
   drawingDrawerProjectNo.value ? `项目图纸 · ${drawingDrawerProjectNo.value}` : '项目图纸'
)

function openDrawingPanel(row) {
   drawingDrawerProjectNo.value = row.project_no || ''
   drawingDrawerOpen.value = true
}

// ---- 导出询价单 ----
function exportInquiryXlsx(row) {
   const wb = XLSX.utils.book_new()
   const inquiries = row.inquiries || []
   if (!inquiries.length) {
      proxy.$modal.msgWarning('暂无询价单数据')
      return
   }
   const latest = inquiries[inquiries.length - 1]
   const allParts = mergeScopeJson(inquiries)
   const refTotalPrice = allParts.reduce((s, p) => s + (p.total_amount || 0), 0)

   const data = [
      ['询价单', '', '', '', '', '', '', '', '', '', '参考总价', refTotalPrice.toFixed(2)],
      ['客户', latest.customer_name || '', '', '订单号', latest.order_no || ''],
      ['联系人', latest.customer_contact || '', '', '电话', latest.customer_phone || ''],
      ['询价日期', latest.inquiry_date || '', '', '截止日期', latest.deadline || ''],
      ['交付日期', latest.delivery_date || '', '', '备料情况', latest.material_preparation === 'supplier' ? '加工方备料' : '我方备料'],
      [],
      ['模具号', '零件编号', '零件名称', '材料', '数量', '规格', '所需工艺', '加工费(元)', '热处理费(元)', '单价(元)', '合计(元)'],
   ]
   const headerRow = 6
   for (const item of allParts) {
      data.push([
         item.mold_code || '', item.part_no, item.part_name, item.material, item.qty, item.spec,
         (item.processes || []).join('、'),
         item.processing_fee || 0,
         item.heat_treatment_fee || 0,
         item.unit_price || 0,
         item.total_amount || 0,
      ])
   }
   const dataEndRow = headerRow + allParts.length
   data.push([])
   data.push(['说明：1. 以上加工费/热处理费/单价/合计为我方核算参考价，供加工商参考'])
   data.push(['　　　2. 加工商请在回复报价单中填写实际报价'])
   data.push(['　　　3. 如有疑问请点击对话进行咨询'])

   const ws = XLSX.utils.aoa_to_sheet(data)
   ws['!cols'] = [{ wch: 14 }, { wch: 14 }, { wch: 18 }, { wch: 12 }, { wch: 8 }, { wch: 20 }, { wch: 30 }, { wch: 12 }, { wch: 14 }, { wch: 12 }, { wch: 12 }]
   ws['!merges'] = [{ s: { r: 0, c: 0 }, e: { r: 0, c: 9 } }]
   ws['!rows'] = [{ hpt: 36 }]
   applyStyle(ws, headerRow, headerRow + 1, dataEndRow, 11)
   // 标题行参考总价样式
   const totalAddr = XLSX.utils.encode_cell({ r: 0, c: 10 })
   if (ws[totalAddr]) ws[totalAddr].s = { ...TITLE_STYLE, font: { bold: true, sz: 12, name: '微软雅黑' } }
   const totalValAddr = XLSX.utils.encode_cell({ r: 0, c: 11 })
   if (ws[totalValAddr]) ws[totalValAddr].s = { font: { bold: true, sz: 14, color: { rgb: 'F56C6C' }, name: '微软雅黑' }, alignment: { horizontal: 'center', vertical: 'center' } }
   XLSX.utils.book_append_sheet(wb, ws, '询价单')
   XLSX.writeFile(wb, '询价单_' + (latest.order_no || row.project_name || '').substring(0, 30) + '.xlsx')
}

// ---- 单个加工商导出报价单 ----
function exportQuotationForSupplier(groupRow, supplier) {
   const inquiries = groupRow.inquiries || []
   const allParts = mergeScopeJson(inquiries)
   const latest = inquiries.length ? inquiries[inquiries.length - 1] : {}
   const quoteLines = supplier.lines_json || []
   if (!quoteLines.length) {
      proxy.$modal.msgWarning('该加工方暂无报价数据')
      return
   }

   const refTotalPrice = allParts.reduce((s, p) => s + (p.total_amount || 0), 0)

   const wb = XLSX.utils.book_new()
   const data = [
      ['报价单', '', '', '', '', '', '', '', '', '', '', '', '参考总价', refTotalPrice.toFixed(2)],
      ['我方（客户）', latest.customer_name || '', '', '订单号', latest.order_no || ''],
      ['联系人', latest.customer_contact || '', '', '电话', latest.customer_phone || ''],
      ['询价日期', latest.inquiry_date || '', '', '截止日期', latest.deadline || ''],
      ['交付日期', latest.delivery_date || '', '', '备料情况', latest.material_preparation === 'supplier' ? '加工方备料' : '我方备料'],
      ['加工方', supplier.supplier_name || ''],
      ['报价时间', supplier.quoted_at ? supplier.quoted_at.replace('T', ' ').substring(0, 19) : ''],
      [],
      ['模具号', '零件编号', '零件名称', '材料', '数量', '规格', '所需工艺', '参考加工费', '参考热处理费', '参考单价', '参考合计', '报价单价(元)', '报价总计(元)'],
   ]
   const headerRow = 9
   for (const l of quoteLines) {
      const scopeItem = allParts.find(s => s.part_no === l.part_no) || {}
      data.push([
         scopeItem.mold_code || l.mold_code || '', l.part_no, l.part_name, scopeItem.material || l.material || '', l.qty || 1,
         scopeItem.spec || l.spec || '', (scopeItem.processes || []).join('、'),
         scopeItem.processing_fee || 0,
         scopeItem.heat_treatment_fee || 0,
         scopeItem.unit_price || 0,
         scopeItem.total_amount || 0,
         l.unit_price || 0, l.total_price || 0,
      ])
   }
   const dataEndRow = headerRow + quoteLines.length
   const lineTotal = quoteLines.reduce((s, l) => s + (l.total_price || 0), 0)
   data.push(['', '', '', '', '', '', '', '', '', '', '', '合计：', lineTotal.toFixed(2)])
   data.push([])
   data.push(['说明：1. 参考加工费/热处理费/单价/合计为我方核算参考价'])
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

   XLSX.utils.book_append_sheet(wb, ws, (supplier.supplier_name || '报价').substring(0, 28))
   XLSX.writeFile(wb, '报价单_' + (supplier.supplier_name || '') + '_' + (groupRow.project_name || '').substring(0, 20) + '.xlsx')
}

// 轮询状态更新
let pollTimer = null
function startPolling() {
   pollTimer = setInterval(() => {
      getGroupedInquiryList({ page_num: 1, page_size: 100 }).then(res => {
         const newRows = res.rows || []
         for (const newRow of newRows) {
            const oldRow = groupedList.value.find(g => g.project_id === newRow.project_id)
            if (oldRow && oldRow.quoted_supplier_count < newRow.quoted_supplier_count) {
               ElNotification({ title: '报价通知', message: '项目「' + newRow.project_name + '」收到新的加工方报价', type: 'success', duration: 0 })
            }
         }
         if (JSON.stringify(newRows.map(r => r.project_id + ':' + r.quoted_supplier_count)) !==
             JSON.stringify(groupedList.value.map(r => r.project_id + ':' + r.quoted_supplier_count))) {
            groupedList.value = newRows
            total.value = res.total || 0
         }
      })
   }, 30000)
}

onMounted(() => {
   getList().then(() => expandProjectFromQuery())
})
onActivated(() => {
   getList().then(() => expandProjectFromQuery())
})
onDeactivated(() => { if (pollTimer) { clearInterval(pollTimer); pollTimer = null } })
startPolling();
</script>

<style scoped>
.mr4 { margin-right: 4px; }
.mb8 { margin-bottom: 8px; }
.award-disabled-tip {
  color: #c0c4cc;
  font-size: 12px;
  cursor: not-allowed;
  margin-right: 8px;
}
.delivery-badge {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 4px 8px;
  border-radius: 6px;
  gap: 2px;
}
.delivery-earliest {
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
  border: 1.5px solid #67C23A;
}
.delivery-normal {
  background: #f5f7fa;
  border: 1px solid #e4e7ed;
}
.delivery-date-text {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}
.delivery-earliest .delivery-date-text {
  color: #2d8a0e;
}
.delivery-days-text {
  font-size: 11px;
  color: #909399;
}
.delivery-earliest .delivery-days-text {
  color: #67C23A;
  font-weight: 600;
}
</style>

<style>
.el-table .ordered-row {
   background-color: #f0f9eb !important;
}
.el-table .pending-order-row {
   background-color: #fdf6ec !important;
}
</style>
