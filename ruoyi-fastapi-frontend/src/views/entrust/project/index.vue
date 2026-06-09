<template>
   <div class="app-container">

      <!-- ========== 项目列表视图 ========== -->
      <div v-if="!detailVisible">

         <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch" label-width="68px">
            <el-form-item label="类型" prop="outsource_type">
               <el-select v-model="queryParams.outsource_type" placeholder="全部" clearable style="width: 140px">
                  <el-option label="零件委外" value="part" />
                  <el-option label="工序委外" value="operation" />
                  <el-option label="模具委外" value="mold" />
               </el-select>
            </el-form-item>
            <el-form-item label="模具号" prop="mold_no">
               <el-input v-model="queryParams.mold_no" placeholder="请输入模具号" clearable style="width: 160px" @keyup.enter="handleQuery" />
            </el-form-item>
            <el-form-item label="状态" prop="status">
               <el-select v-model="queryParams.status" placeholder="全部" clearable style="width: 140px">
                  <el-option label="草稿" value="drafted" />
                  <el-option label="待决策" value="pending_decision" />
                  <el-option label="已确认" value="confirmed" />
                  <el-option label="进行中" value="in_progress" />
                  <el-option label="已完成" value="completed" />
               </el-select>
            </el-form-item>
            <el-form-item>
               <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
               <el-button icon="Refresh" @click="resetQuery">重置</el-button>
            </el-form-item>
         </el-form>

         <el-row :gutter="10" class="mb8">
            <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
         </el-row>

         <el-table v-loading="loading" :data="projectList">
            <el-table-column label="项目编号" align="center" prop="project_no" width="140" />
            <el-table-column label="项目名称" align="center" prop="name" :show-overflow-tooltip="true" />
            <el-table-column label="模具号" align="center" width="180">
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
            <el-table-column label="类型" align="center" width="100">
               <template #default="scope">
                  <el-tag v-if="scope.row.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
                  <el-tag v-else-if="scope.row.outsource_type === 'mold'" type="success" size="small">模具委外</el-tag>
                  <el-tag v-else type="primary" size="small">零件委外</el-tag>
               </template>
            </el-table-column>
            <el-table-column label="状态" align="center" prop="status" width="100">
               <template #default="scope">
                  <el-tag v-if="scope.row.status === 'drafted'" type="info">草稿</el-tag>
                  <el-tag v-else-if="scope.row.status === 'pending_decision'" type="warning">待决策</el-tag>
                  <el-tag v-else-if="scope.row.status === 'confirmed'" type="success">已确认</el-tag>
                  <el-tag v-else-if="scope.row.status === 'in_progress'">进行中</el-tag>
                  <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
               </template>
            </el-table-column>
            <el-table-column label="图纸状态" align="center" width="110">
               <template #default="scope">
                  <el-tag v-if="scope.row.drawing_status === 'splitting'" type="warning">拆图中</el-tag>
                  <el-tag v-else-if="scope.row.drawing_status === 'done'" type="success">已就绪</el-tag>
                  <el-tag v-else-if="scope.row.drawing_status === 'partial'" type="warning">部分就绪</el-tag>
                  <el-tag v-else-if="scope.row.drawing_status === 'error'" type="danger">拆图失败</el-tag>
                  <el-tag v-else type="info">未拆图</el-tag>
               </template>
            </el-table-column>
            <el-table-column label="创建时间" align="center" prop="created_at" width="160">
               <template #default="scope">{{ formatDateTimeMinute(scope.row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width">
               <template #default="scope">
                  <el-button link type="primary" icon="View" @click="openDetail(scope.row)">详情</el-button>
                  <el-button v-if="scope.row.status === 'drafted' || scope.row.status === 'pending_decision'" link type="success" icon="Position" @click="handleSubmit(scope.row)">{{ scope.row.status === 'pending_decision' ? '决策' : '确认' }}</el-button>
                  <el-button v-if="scope.row.status === 'drafted' || scope.row.status === 'pending_decision' || isAdmin" link type="danger" icon="Delete" @click="handleDelete(scope.row)">删除</el-button>
               </template>
            </el-table-column>
         </el-table>

         <pagination v-show="total > 0" :total="total" v-model:page="queryParams.page_num" v-model:limit="queryParams.page_size" @pagination="getList" />

      </div>

      <!-- ========== 项目详情视图 ========== -->
      <div v-if="detailVisible">
         <!-- 返回 + 项目信息 -->
         <el-page-header @back="closeDetail" content="项目详情" class="mb8" />
         <el-descriptions :column="4" border class="mb8 project-detail-desc" v-if="currentProject">
            <el-descriptions-item label="模号">{{ currentProject.mold_nos || '—' }}</el-descriptions-item>
            <el-descriptions-item label="项目编号">{{ currentProject.project_no }}</el-descriptions-item>
            <el-descriptions-item label="项目名称">{{ currentProject.name }}</el-descriptions-item>
            <el-descriptions-item label="状态">
               <el-tag v-if="currentProject.status === 'drafted'" type="info">草稿</el-tag>
               <el-tag v-else-if="currentProject.status === 'pending_decision'" type="warning">待决策</el-tag>
               <el-tag v-else-if="currentProject.status === 'confirmed'" type="success">已确认</el-tag>
               <el-tag v-else-if="currentProject.status === 'in_progress'">进行中</el-tag>
               <el-tag v-else-if="currentProject.status === 'completed'" type="success">已完成</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="总价">{{ formatMoney(currentProject.total_price) }}</el-descriptions-item>
            <el-descriptions-item label="需求发货日期">{{ formatProjectDate(currentProject.required_ship_date) }}</el-descriptions-item>
            <el-descriptions-item label="需求收货日期">{{ formatProjectDate(currentProject.required_receive_date) }}</el-descriptions-item>
         </el-descriptions>

         <!-- Tabs: 零件 / 候选加工商 -->
         <el-tabs v-model="activeTab">
            <!-- 零件 Tab -->
            <el-tab-pane label="零件" name="parts">
               <div class="mb8">
                  <el-button type="primary" plain size="small" :loading="partLoading" @click="refreshPartPrices">刷新成本核算价格</el-button>
               </div>
               <el-table :data="partList" v-loading="partLoading" border class="parts-table" :cell-style="{ fontSize: '14px' }" :header-cell-style="{ fontSize: '14px' }">
                  <el-table-column label="模号" prop="mold_no" width="120" show-overflow-tooltip />
                  <el-table-column label="零件编号" prop="part_no" width="140" />
                  <el-table-column label="零件名称" prop="part_name" />
                  <el-table-column label="材料" prop="material" width="100" />
                  <el-table-column label="数量" prop="qty" width="70" />
                  <el-table-column label="L(长)" width="88" align="right">
                     <template #default="scope">{{ formatDim(scope.row.length_val) }}</template>
                  </el-table-column>
                  <el-table-column label="W(宽)" width="88" align="right">
                     <template #default="scope">{{ formatDim(scope.row.width_val) }}</template>
                  </el-table-column>
                  <el-table-column label="T(厚)" width="88" align="right">
                     <template #default="scope">{{ formatDim(scope.row.thickness_val) }}</template>
                  </el-table-column>
                  <el-table-column label="成本价" width="72" align="center">
                     <template #default="scope">
                        <el-tag v-if="scope.row.cost_matched" type="success" size="small">有</el-tag>
                        <el-tag v-else type="danger" size="small">无</el-tag>
                     </template>
                  </el-table-column>
                  <el-table-column label="单价" width="80" align="right">
                     <template #default="scope">{{ formatMoney(scope.row.unit_price) }}</template>
                  </el-table-column>
                  <el-table-column label="加工费" width="80" align="right">
                     <template #default="scope">{{ formatMoney(scope.row.processing_fee) }}</template>
                  </el-table-column>
                  <el-table-column label="热处理费" width="88" align="right">
                     <template #default="scope">{{ formatMoney(scope.row.heat_treatment_fee) }}</template>
                  </el-table-column>
                  <el-table-column label="合计" width="88" align="right">
                     <template #default="scope">{{ formatMoney(scope.row.total_amount) }}</template>
                  </el-table-column>
                  <el-table-column label="所需工艺" min-width="300">
                     <template #default="scope">
                        <div class="process-cell">
                           <span
                              v-if="scope.row.accounting_process_display"
                              class="process-route-text"
                              :title="scope.row.accounting_process_display"
                           >{{ scope.row.accounting_process_display }}</span>
                           <template v-else-if="scope.row.process_method_ids && scope.row.process_method_ids.length">
                              <el-tag v-for="pm in scope.row.process_method_ids" :key="pm" class="process-tag mr4">
                                 {{ getProcessName(pm) }}
                              </el-tag>
                           </template>
                           <span v-else class="process-empty">未设置</span>
                        </div>
                     </template>
                  </el-table-column>
                  <el-table-column label="图纸" width="100" align="center">
                     <template #default="scope">
                        <el-button v-if="scope.row.drawing_id" link type="primary" icon="Download" @click="handleDownloadDrawing(scope.row.drawing_id)">下载</el-button>
                        <span v-else style="color:#999">-</span>
                     </template>
                  </el-table-column>
                  <el-table-column label="操作" width="100" align="center">
                     <template #default="scope">
                        <el-button link type="primary" icon="Edit" @click="openPartDialog(scope.row)">编辑</el-button>
                     </template>
                  </el-table-column>
               </el-table>

               <!-- 零件编辑对话框 -->
               <el-dialog title="编辑零件" v-model="partDialogVisible" width="560px" append-to-body>
                  <el-form :model="partForm" label-width="110px">
                     <el-form-item label="零件编号">{{ partForm.part_no }}</el-form-item>
                     <el-form-item label="零件名称">{{ partForm.part_name }}</el-form-item>
                     <el-form-item label="L(长 mm)">
                        <el-input-number v-model="partForm.length_val" :min="0" :precision="2" controls-position="right" style="width: 100%" />
                     </el-form-item>
                     <el-form-item label="W(宽 mm)">
                        <el-input-number v-model="partForm.width_val" :min="0" :precision="2" controls-position="right" style="width: 100%" />
                     </el-form-item>
                     <el-form-item label="T(厚 mm)">
                        <el-input-number v-model="partForm.thickness_val" :min="0" :precision="2" controls-position="right" style="width: 100%" />
                     </el-form-item>
                     <el-divider content-position="left">成本核算价格</el-divider>
                     <el-form-item label="单价(元)">
                        <el-input-number v-model="partForm.unit_price" :min="0" :precision="2" controls-position="right" style="width: 100%" />
                     </el-form-item>
                     <el-form-item label="加工费(元)">
                        <el-input-number v-model="partForm.processing_fee" :min="0" :precision="2" controls-position="right" style="width: 100%" @change="syncPartTotal" />
                     </el-form-item>
                     <el-form-item label="热处理费(元)">
                        <el-input-number v-model="partForm.heat_treatment_fee" :min="0" :precision="2" controls-position="right" style="width: 100%" @change="syncPartTotal" />
                     </el-form-item>
                     <el-form-item label="合计(元)">
                        <el-input-number v-model="partForm.total_amount" :min="0" :precision="2" controls-position="right" style="width: 100%" />
                     </el-form-item>
                     <el-form-item v-if="partForm.accounting_process" label="核算工艺">
                        <span style="color:#606266">{{ partForm.accounting_process_display || partForm.accounting_process }}</span>
                     </el-form-item>
                     <el-form-item label="所需工艺">
                        <el-select v-model="partForm.process_method_ids" multiple filterable placeholder="选择需要的加工工序" style="width: 100%">
                           <el-option v-for="pm in processMethodOptions" :key="pm.id" :label="pm.name" :value="pm.id" />
                        </el-select>
                     </el-form-item>
                  </el-form>
                  <template #footer>
                     <el-button type="primary" @click="submitPart">确 定</el-button>
                     <el-button @click="partDialogVisible = false">取 消</el-button>
                  </template>
               </el-dialog>
            </el-tab-pane>

            <!-- 候选加工商 Tab -->
            <el-tab-pane label="候选加工商" name="match">
               <div v-if="currentProject.status === 'drafted'" style="text-align:center;padding:40px;color:#999">
                  项目尚未确认，请先在列表页点击"确认"按钮
               </div>
               <div v-else>
                  <el-button v-if="noPriceSuppliers.length > 0" type="warning" plain icon="Promotion" @click="openBatchInquiry" class="mb8">批量询价（{{ noPriceSuppliers.length }}个无价格加工方）</el-button>

                  <!-- 委外类型标识 -->
                  <div class="mb8">
                     <el-tag v-if="matchResult.outsource_type === 'operation'" type="warning" size="default">工序委外</el-tag>
                     <el-tag v-else type="primary" size="default">零件委外</el-tag>
                  </div>

                  <!-- 所需工艺摘要 -->
                  <div v-if="matchResult.required_processes && matchResult.required_processes.length" class="mb8">
                     <span style="font-weight:bold">本项目所需工艺：</span>
                     <el-tag v-for="p in matchResult.required_processes" :key="p.id" size="small" class="mr4">{{ p.name }}</el-tag>
                  </div>

                  <el-alert
                     v-if="matchResult.required_processes && matchResult.required_processes.length"
                     type="info"
                     :closable="false"
                     class="mb8"
                     :title="matchSummaryText"
                  />

                  <!-- A组 -->
                  <div v-if="matchResult.groups && matchResult.groups.A && matchResult.groups.A.length">
                     <h4 v-if="matchResult.outsource_type === 'operation'" style="color:#67C23A">匹配的加工商（单工序优先）</h4>
                     <h4 v-else style="color:#67C23A">可完成所有工艺</h4>
                     <el-table :data="matchResult.groups.A" border size="small" class="mb8">
                        <el-table-column label="加工方" prop="supplier_name" width="160" />
                        <el-table-column label="地区" width="100" align="center">
                           <template #default="scope">
                              <el-tag v-if="isLocal(scope.row.province, scope.row.city)" type="success" size="small">同城</el-tag>
                              <el-tag v-else-if="isSameProvince(scope.row.province)" size="small">同省</el-tag>
                              <el-tag v-else type="info" size="small">外地</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column v-if="matchResult.outsource_type === 'operation'" label="加工能力" width="100" align="center">
                           <template #default="scope">
                              <el-tag v-if="scope.row.is_single_process" type="success" size="small">专做此工序</el-tag>
                              <el-tag v-else type="warning" size="small">兼做({{ scope.row.capability_count }}项)</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="参考单价" width="100" align="center">
                           <template #default="scope">
                              <span v-if="scope.row.has_price" style="color:#67C23A;font-weight:bold">¥{{ scope.row.base_price }}</span>
                              <el-tag v-else type="info" size="small">待询价</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="询价状态" width="110" align="center">
                           <template #default="scope">
                              <el-tag v-if="!scope.row.inquiry_status" type="info" size="small">未询价</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'sent' || scope.row.inquiry_status === 'draft_quoted'" size="small">已询价待回复</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'quoted'" type="success" size="small">已报价</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'declined'" type="danger" size="small">已拒绝</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="覆盖率" width="80" align="center">
                           <template #default="scope">{{ (scope.row.coverage_ratio * 100).toFixed(0) }}%</template>
                        </el-table-column>
                        <el-table-column label="联系人" prop="contact_name" width="100" />
                        <el-table-column label="电话" prop="contact_phone" width="130" />
                        <el-table-column label="匹配工艺">
                           <template #default="scope">
                              <el-tag v-for="m in scope.row.matched_processes" :key="m.id" size="small" type="success" class="mr4">{{ m.name }}</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column v-if="matchResult.outsource_type !== 'part'" label="缺失工艺">
                           <template #default="scope">
                              <el-tag v-for="m in scope.row.missing_processes" :key="m.id" size="small" type="danger" class="mr4">{{ m.name }}</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="操作" width="150" align="center">
                           <template #default="scope">
                              <el-button
                                 v-if="canAward && scope.row.inquiry_status && !scope.row.has_effective_order"
                                 link type="primary" size="small"
                                 @click="doAssignOrder(scope.row)"
                              >发工单</el-button>
                              <el-tooltip
                                 v-else-if="canAward && scope.row.inquiry_status && scope.row.has_effective_order"
                                 content="已存在有效订单，暂不可重复下单"
                                 placement="top"
                              >
                                 <span class="award-disabled-tip">不可发工单</span>
                              </el-tooltip>
                              <router-link :to="{ path: ENTRUST_CHAT_PATH, query: { supplier_id: scope.row.supplier_id } }">
                                 <el-button link type="success" size="small">对话</el-button>
                              </router-link>
                           </template>
                        </el-table-column>
                     </el-table>
                  </div>

                  <!-- B组 -->
                  <div v-if="matchResult.outsource_type === 'operation' && matchResult.groups && matchResult.groups.B && matchResult.groups.B.length">
                     <h4 style="color:#E6A23C">可完成部分工艺</h4>
                     <el-table :data="matchResult.groups.B" border size="small" class="mb8">
                        <el-table-column label="加工方" prop="supplier_name" width="160" />
                        <el-table-column label="地区" width="100" align="center">
                           <template #default="scope">
                              <el-tag v-if="isLocal(scope.row.province, scope.row.city)" type="success" size="small">同城</el-tag>
                              <el-tag v-else-if="isSameProvince(scope.row.province)" size="small">同省</el-tag>
                              <el-tag v-else type="info" size="small">外地</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="参考单价" width="100" align="center">
                           <template #default="scope">
                              <span v-if="scope.row.has_price" style="color:#67C23A;font-weight:bold">¥{{ scope.row.base_price }}</span>
                              <el-tag v-else type="info" size="small">待询价</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="询价状态" width="110" align="center">
                           <template #default="scope">
                              <el-tag v-if="!scope.row.inquiry_status" type="info" size="small">未询价</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'sent' || scope.row.inquiry_status === 'draft_quoted'" size="small">已询价待回复</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'quoted'" type="success" size="small">已报价</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'declined'" type="danger" size="small">已拒绝</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="覆盖率" width="80" align="center">
                           <template #default="scope">{{ (scope.row.coverage_ratio * 100).toFixed(0) }}%</template>
                        </el-table-column>
                        <el-table-column label="联系人" prop="contact_name" width="100" />
                        <el-table-column label="电话" prop="contact_phone" width="130" />
                        <el-table-column label="匹配工艺">
                           <template #default="scope">
                              <el-tag v-for="m in scope.row.matched_processes" :key="m.id" size="small" type="success" class="mr4">{{ m.name }}</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="缺失工艺">
                           <template #default="scope">
                              <el-tag v-for="m in scope.row.missing_processes" :key="m.id" size="small" type="danger" class="mr4">{{ m.name }}</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="操作" width="150" align="center">
                           <template #default="scope">
                              <el-button
                                 v-if="canAward && scope.row.inquiry_status && !scope.row.has_effective_order"
                                 link type="primary" size="small"
                                 @click="doAssignOrder(scope.row)"
                              >发工单</el-button>
                              <el-tooltip
                                 v-else-if="canAward && scope.row.inquiry_status && scope.row.has_effective_order"
                                 content="已存在有效订单，暂不可重复下单"
                                 placement="top"
                              >
                                 <span class="award-disabled-tip">不可发工单</span>
                              </el-tooltip>
                              <router-link :to="{ path: ENTRUST_CHAT_PATH, query: { supplier_id: scope.row.supplier_id } }">
                                 <el-button link type="success" size="small">对话</el-button>
                              </router-link>
                           </template>
                        </el-table-column>
                     </el-table>
                  </div>

                  <!-- C组 -->
                  <div v-if="matchResult.outsource_type === 'operation' && matchResult.groups && matchResult.groups.C && matchResult.groups.C.length">
                     <h4 style="color:#F56C6C">可完成单个工艺</h4>
                     <el-table :data="matchResult.groups.C" border size="small" class="mb8">
                        <el-table-column label="加工方" prop="supplier_name" width="160" />
                        <el-table-column label="地区" width="100" align="center">
                           <template #default="scope">
                              <el-tag v-if="isLocal(scope.row.province, scope.row.city)" type="success" size="small">同城</el-tag>
                              <el-tag v-else-if="isSameProvince(scope.row.province)" size="small">同省</el-tag>
                              <el-tag v-else type="info" size="small">外地</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="参考单价" width="100" align="center">
                           <template #default="scope">
                              <span v-if="scope.row.has_price" style="color:#67C23A;font-weight:bold">¥{{ scope.row.base_price }}</span>
                              <el-tag v-else type="info" size="small">待询价</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="询价状态" width="110" align="center">
                           <template #default="scope">
                              <el-tag v-if="!scope.row.inquiry_status" type="info" size="small">未询价</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'sent' || scope.row.inquiry_status === 'draft_quoted'" size="small">已询价待回复</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'quoted'" type="success" size="small">已报价</el-tag>
                              <el-tag v-else-if="scope.row.inquiry_status === 'declined'" type="danger" size="small">已拒绝</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="覆盖率" width="80" align="center">
                           <template #default="scope">{{ (scope.row.coverage_ratio * 100).toFixed(0) }}%</template>
                        </el-table-column>
                        <el-table-column label="匹配工艺">
                           <template #default="scope">
                              <el-tag v-for="m in scope.row.matched_processes" :key="m.id" size="small" type="success" class="mr4">{{ m.name }}</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="缺失工艺">
                           <template #default="scope">
                              <el-tag v-for="m in scope.row.missing_processes" :key="m.id" size="small" type="danger" class="mr4">{{ m.name }}</el-tag>
                           </template>
                        </el-table-column>
                        <el-table-column label="操作" width="150" align="center">
                           <template #default="scope">
                              <el-button
                                 v-if="canAward && scope.row.inquiry_status && !scope.row.has_effective_order"
                                 link type="primary" size="small"
                                 @click="doAssignOrder(scope.row)"
                              >发工单</el-button>
                              <el-tooltip
                                 v-else-if="canAward && scope.row.inquiry_status && scope.row.has_effective_order"
                                 content="已存在有效订单，暂不可重复下单"
                                 placement="top"
                              >
                                 <span class="award-disabled-tip">不可发工单</span>
                              </el-tooltip>
                              <router-link :to="{ path: ENTRUST_CHAT_PATH, query: { supplier_id: scope.row.supplier_id } }">
                                 <el-button link type="success" size="small">对话</el-button>
                              </router-link>
                           </template>
                        </el-table-column>
                     </el-table>
                  </div>

                  <div v-if="!matchResult.groups || (!matchResult.groups.A?.length && !matchResult.groups.B?.length && !matchResult.groups.C?.length)" style="text-align:center;padding:40px;color:#999">
                     未找到匹配的加工方，请检查是否已添加加工方并设置能力标签
                  </div>
               </div>
            </el-tab-pane>
         </el-tabs>
      </div>

      <!-- 批量询价入口对话框 -->
      <el-dialog title="批量询价" v-model="batchInquiryOpen" width="400px" append-to-body>
         <div style="text-align:center;padding:20px 0">
            <p style="margin-bottom:20px;font-size:15px">将向选中的加工方发送询价单</p>
         </div>
         <template #footer>
            <el-button type="primary" @click="openInquiryForm">去生成询价单</el-button>
            <el-button @click="batchInquiryOpen = false">取消</el-button>
         </template>
      </el-dialog>

      <!-- 询价单填写表单 -->
      <el-dialog title="询价单" v-model="inquiryFormOpen" width="960px" append-to-body top="5vh">
         <el-form ref="inquiryFormRef" :model="inquiryForm" :rules="inquiryRules" label-width="110px">
            <el-row :gutter="20">
               <el-col :span="24">
                  <el-form-item label="客户" prop="customer_name">
                     <el-input v-model="inquiryForm.customer_name" placeholder="我方公司名称" />
                  </el-form-item>
               </el-col>
            </el-row>
            <el-row :gutter="20">
               <el-col :span="8">
                  <el-form-item label="联系人">
                     <el-input v-model="inquiryForm.customer_contact" placeholder="联系人" />
                  </el-form-item>
               </el-col>
               <el-col :span="8">
                  <el-form-item label="电话">
                     <el-input v-model="inquiryForm.customer_phone" placeholder="电话" />
                  </el-form-item>
               </el-col>
               <el-col :span="8">
                  <el-form-item label="询价日期">
                     <el-date-picker v-model="inquiryForm.inquiry_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" />
                  </el-form-item>
               </el-col>
            </el-row>
            <el-row :gutter="20">
               <el-col :span="8">
                  <el-form-item label="截止报价日期" prop="deadline">
                     <el-date-picker v-model="inquiryForm.deadline" type="date" value-format="YYYY-MM-DD" placeholder="截止日期" style="width:100%" />
                  </el-form-item>
               </el-col>
               <el-col :span="8">
                  <el-form-item label="交付日期">
                     <el-date-picker v-model="inquiryForm.delivery_date" type="date" value-format="YYYY-MM-DD" placeholder="选择交付日期" style="width:100%" />
                  </el-form-item>
               </el-col>
               <el-col :span="8">
                  <el-form-item label="备料情况">
                     <el-select v-model="inquiryForm.material_preparation" style="width:100%">
                        <el-option label="我方备料" value="our_side" />
                        <el-option label="加工方备料" value="supplier" />
                     </el-select>
                  </el-form-item>
               </el-col>
            </el-row>

            <!-- 询价范围 -->
            <el-divider content-position="left">询价范围（自动导入零件信息）</el-divider>
            <el-table
               :data="inquiryForm.scope_json"
               border
               size="small"
               class="inquiry-scope-table"
               max-height="360"
               :header-cell-style="{ background: '#409EFF', color: '#fff', textAlign: 'center' }"
            >
               <el-table-column label="模具号" prop="mold_code" width="118" align="center" show-overflow-tooltip>
                  <template #default="{ row }">{{ row.mold_code || '-' }}</template>
               </el-table-column>
               <el-table-column label="零件编号" prop="part_no" width="96" align="center" show-overflow-tooltip />
               <el-table-column label="零件名称" prop="part_name" width="100" align="center" show-overflow-tooltip />
               <el-table-column label="材料" prop="material" width="88" align="center" show-overflow-tooltip />
               <el-table-column label="数量" prop="qty" width="64" align="center" />
               <el-table-column label="L" width="72" align="right" header-align="center">
                  <template #default="{ row }">{{ formatDim(row.length_val) }}</template>
               </el-table-column>
               <el-table-column label="W" width="72" align="right" header-align="center">
                  <template #default="{ row }">{{ formatDim(row.width_val) }}</template>
               </el-table-column>
               <el-table-column label="T" width="72" align="right" header-align="center">
                  <template #default="{ row }">{{ formatDim(row.thickness_val) }}</template>
               </el-table-column>
               <el-table-column label="所需工艺" min-width="220" align="left" header-align="center">
                  <template #default="{ row }">
                     <div class="inquiry-process-tags">
                        <el-tag v-for="p in (row.processes || [])" :key="p" size="small" type="primary" effect="plain">{{ p }}</el-tag>
                     </div>
                  </template>
               </el-table-column>
            </el-table>

            <!-- 选择加工方 -->
            <el-divider content-position="left">选择加工方</el-divider>
            <el-table :data="allMatchedSuppliers" border size="small" @selection-change="handleSupplierSelect" ref="supplierTableRef" :selectable="canSelectSupplier">
               <el-table-column type="selection" width="50" :selectable="canSelectSupplier" />
               <el-table-column label="加工方" prop="supplier_name" width="160" />
               <el-table-column label="地区" width="100" align="center">
                  <template #default="scope">
                     <span>{{ scope.row.province }} {{ scope.row.city }}</span>
                  </template>
               </el-table-column>
               <el-table-column label="询价状态" width="120" align="center">
                  <template #default="scope">
                     <el-tag v-if="!scope.row.inquiry_status" type="info" size="small">未询价</el-tag>
                     <el-tag v-else-if="scope.row.inquiry_status === 'sent' || scope.row.inquiry_status === 'draft_quoted'" type="warning" size="small">已询价待回复</el-tag>
                     <el-tag v-else-if="scope.row.inquiry_status === 'quoted'" type="success" size="small">已报价</el-tag>
                     <el-tag v-else-if="scope.row.inquiry_status === 'declined'" type="danger" size="small">已拒绝</el-tag>
                  </template>
               </el-table-column>
               <el-table-column label="联系人" prop="contact_name" width="100" />
               <el-table-column label="电话" prop="contact_phone" width="130" />
               <el-table-column label="覆盖率" width="80" align="center">
                  <template #default="scope">{{ (scope.row.coverage_ratio * 100).toFixed(0) }}%</template>
               </el-table-column>
            </el-table>
         </el-form>
         <template #footer>
            <el-button type="primary" @click="submitInquiryForm" :disabled="selectedSuppliers.length === 0">发送询价</el-button>
            <el-button @click="inquiryFormOpen = false">取消</el-button>
         </template>
      </el-dialog>
   </div>
</template>

<script setup name="Project">
import { listProject, getProject, delProject,
         listMold,
         listPart, updatePart, refreshPartCost,
         listProcessMethods,
         submitProject, getMatchResult } from "@/api/entrust/project";
import { addInquiry, sendInquiry, assignOrderBySupplier } from "@/api/entrust/inquiry";
import useUserStore from '@/store/modules/user'
import { useRoute, useRouter } from 'vue-router'
import { ENTRUST_CHAT_PATH } from '@/utils/entrustRoutes'

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const isAdmin = computed(() => {
   const roles = userStore.roles || [];
   return roles.includes('admin');
});
const canAward = computed(() => {
   const roles = userStore.roles || [];
   if (roles.includes('purchase_manager') || roles.includes('admin')) return true;
   if (roles.includes('purchase_user')) return false;
   return true;
});

// ---- 项目列表 ----
const projectList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
let syncingListQuery = false;

const data = reactive({
   queryParams: { page_num: 1, page_size: 10, outsource_type: undefined, mold_no: undefined, status: undefined },
});
const { queryParams } = toRefs(data);

function getList() {
   loading.value = true;
   listProject(queryParams.value).then(response => {
      projectList.value = response.rows;
      total.value = response.total;
      loading.value = false;
      startPollingIfSplitting();
   });
}

function applyListQueryFromRoute() {
   const outsourceType = route.query.outsource_type;
   const moldNo = route.query.mold_no;
   queryParams.value.outsource_type = typeof outsourceType === 'string' && outsourceType ? outsourceType : undefined;
   queryParams.value.mold_no = typeof moldNo === 'string' && moldNo ? moldNo : undefined;
   queryParams.value.page_num = 1;
}

// ---- 图纸状态轮询 ----
let pollingTimer = null;

function startPollingIfSplitting() {
   const hasSplitting = projectList.value.some(p => p.drawing_status === 'splitting');
   if (hasSplitting && !pollingTimer) {
      pollingTimer = setInterval(pollDrawingStatus, 5000);
   }
}

function pollDrawingStatus() {
   const splittingIds = projectList.value
      .filter(p => p.drawing_status === 'splitting')
      .map(p => p.id);
   if (splittingIds.length === 0) {
      clearInterval(pollingTimer);
      pollingTimer = null;
      return;
   }
   listProject(queryParams.value).then(response => {
      projectList.value = response.rows;
      total.value = response.total;
      const stillSplitting = projectList.value.some(p => p.drawing_status === 'splitting');
      if (!stillSplitting) {
         clearInterval(pollingTimer);
         pollingTimer = null;
      }
   });
}

onBeforeUnmount(() => {
   if (pollingTimer) {
      clearInterval(pollingTimer);
      pollingTimer = null;
   }
});

async function syncListQueryToRoute() {
   const nextQuery = { ...route.query };
   if (queryParams.value.outsource_type) {
      nextQuery.outsource_type = queryParams.value.outsource_type;
   } else {
      delete nextQuery.outsource_type;
   }
   if (queryParams.value.mold_no) {
      nextQuery.mold_no = queryParams.value.mold_no;
   } else {
      delete nextQuery.mold_no;
   }

   const currentOutsourceType = typeof route.query.outsource_type === 'string' ? route.query.outsource_type : undefined;
   const currentMoldNo = typeof route.query.mold_no === 'string' ? route.query.mold_no : undefined;
   if (currentOutsourceType === nextQuery.outsource_type && currentMoldNo === nextQuery.mold_no) {
      return;
   }

   syncingListQuery = true;
   await router.replace({ path: route.path, query: nextQuery });
   await nextTick();
   syncingListQuery = false;
}

async function handleQuery() {
   queryParams.value.page_num = 1;
   await syncListQueryToRoute();
   getList();
}

async function resetQuery() {
   proxy.resetForm("queryRef");
   queryParams.value.outsource_type = undefined;
   queryParams.value.mold_no = undefined;
   queryParams.value.status = undefined;
   await handleQuery();
}

function handleDelete(row) {
   proxy.$modal.confirm('是否确认删除项目"' + row.name + '"？').then(() => delProject(row.id)).then(() => {
      getList(); proxy.$modal.msgSuccess("删除成功");
   }).catch(() => {});
}

function handleSubmit(row) {
   const actionText = row.status === 'pending_decision' ? '决策' : '确认';
   proxy.$modal.confirm(`${actionText}项目"${row.name}"？${actionText}后将自动拆图、核算价格、匹配加工商。`).then(() => {
      return submitProject(row.id);
   }).then(() => {
      proxy.$modal.msgSuccess("项目已确认，拆图与匹配进行中");
      getList();
   }).catch(() => {});
}

// ---- 详情视图 ----
const detailVisible = ref(false);
const currentProject = ref(null);
const activeTab = ref('parts');

// 零件
const partList = ref([]);
const partLoading = ref(false);
const partDialogVisible = ref(false);
const editingPartId = ref(null);
const partForm = ref({
   part_no: '', part_name: '',
   length_val: null, width_val: null, thickness_val: null,
   unit_price: null, processing_fee: null, heat_treatment_fee: null, total_amount: null,
   accounting_process: null, accounting_process_display: null,
   process_method_ids: [],
});

function syncPartTotal() {
   const proc = Number(partForm.value.processing_fee) || 0;
   const ht = Number(partForm.value.heat_treatment_fee) || 0;
   if (proc || ht) {
      partForm.value.total_amount = Number((proc + ht).toFixed(2));
   }
}

function formatDim(v) {
   if (v === null || v === undefined || v === '') return '-';
   const n = Number(v);
   return Number.isFinite(n) ? n.toFixed(2) : v;
}

function formatMoldNos(moldNos) {
   if (!moldNos) return { short: '', collapsed: false };
   const list = moldNos.split('、').filter(Boolean);
   if (list.length <= 2) return { short: moldNos, collapsed: false };
   return { short: list.slice(0, 2).join('、') + ' 等' + list.length + '个', collapsed: true };
}

function formatMoney(v) {
   if (v === null || v === undefined || v === '') return '-';
   const n = Number(v);
   return Number.isFinite(n) ? n.toFixed(2) : '-';
}

function formatProjectDate(v) {
   if (!v) return '—';
   const s = String(v);
   return s.length >= 10 ? s.slice(0, 10) : s;
}

function stripSuffix(s) { return (s || '').replace(/省|市|区/g, '').trim(); }
function isLocal(province, city) { return stripSuffix(province) === '山东' && stripSuffix(city) === '青岛'; }
function isSameProvince(province) { return stripSuffix(province) === '山东'; }

function formatDateTimeMinute(v) {
   if (!v) return '—';
   const cleaned = String(v).replace('T', ' ').replace(/\.\d+/, '');
   return proxy.parseTime(cleaned, '{y}-{m}-{d} {h}:{i}') || cleaned.slice(0, 16);
}

function loadProjectDetail(projectId) {
   return getProject(projectId).then(res => {
      if (res.data) {
         currentProject.value = { ...currentProject.value, ...res.data };
      }
   });
}

const processMethodOptions = ref([]);

function loadProcessMethods() {
   listProcessMethods().then(res => { processMethodOptions.value = res.data || []; });
}

function getProcessName(id) {
   const pm = processMethodOptions.value.find(p => p.id === id);
   return pm ? pm.name : id;
}

function loadParts() {
   partLoading.value = true;
   listPart(currentProject.value.id).then(res => {
      partList.value = res.data || [];
      partLoading.value = false;
   }).catch(() => {
      partLoading.value = false;
   });
}

function refreshPartPrices() {
   if (!currentProject.value?.id) return;
   partLoading.value = true;
   refreshPartCost(currentProject.value.id).then(res => {
      partList.value = res.data || [];
      const msg = res.msg || '成本核算价格已刷新';
      if (res.msg && res.msg.includes('0/')) {
         proxy.$modal.msgWarning(msg);
      } else {
         proxy.$modal.msgSuccess(msg);
      }
   }).catch(() => {}).finally(() => {
      partLoading.value = false;
   });
}

function openPartDialog(row) {
   editingPartId.value = row.id;
   partForm.value = {
      part_no: row.part_no,
      part_name: row.part_name,
      length_val: row.length_val != null ? Number(row.length_val) : null,
      width_val: row.width_val != null ? Number(row.width_val) : null,
      thickness_val: row.thickness_val != null ? Number(row.thickness_val) : null,
      unit_price: row.unit_price != null ? Number(row.unit_price) : null,
      processing_fee: row.processing_fee != null ? Number(row.processing_fee) : null,
      heat_treatment_fee: row.heat_treatment_fee != null ? Number(row.heat_treatment_fee) : null,
      total_amount: row.total_amount != null ? Number(row.total_amount) : null,
      accounting_process: row.accounting_process || null,
      accounting_process_display: row.accounting_process_display || null,
      process_method_ids: [...(row.process_method_ids || [])],
   };
   partDialogVisible.value = true;
}

function handleDownloadDrawing(drawingId) {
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
      }).catch(() => proxy.$modal.msgError('图纸下载失败'))
   })
}

function submitPart() {
   updatePart(editingPartId.value, {
      length_val: partForm.value.length_val,
      width_val: partForm.value.width_val,
      thickness_val: partForm.value.thickness_val,
      unit_price: partForm.value.unit_price,
      processing_fee: partForm.value.processing_fee,
      heat_treatment_fee: partForm.value.heat_treatment_fee,
      total_amount: partForm.value.total_amount,
      process_method_ids: partForm.value.process_method_ids,
   }).then(() => {
      proxy.$modal.msgSuccess("零件已更新");
      partDialogVisible.value = false;
      loadParts();
   });
}

// 匹配结果
const matchResult = ref({ outsource_type: 'part', required_processes: [], groups: { A: [], B: [], C: [] } });

const matchSummaryText = computed(() => {
   const matched = matchResult.value.matched_count
      ?? ((matchResult.value.groups?.A?.length || 0)
         + (matchResult.value.groups?.B?.length || 0)
         + (matchResult.value.groups?.C?.length || 0));
   const total = matchResult.value.total_active_suppliers;
   const processNames = (matchResult.value.required_processes || []).map(p => p.name).join('、') || '所需工艺';
   if (total != null) {
      return `共 ${matched} 家加工商具备「${processNames}」能力（启用加工方 ${total} 家，按分类/能力表匹配）`;
   }
   return `共 ${matched} 家加工商具备「${processNames}」能力`;
});

const noPriceSuppliers = computed(() => {
   const all = [];
   for (const group of ['A', 'B', 'C']) {
      const items = matchResult.value.groups?.[group] || [];
      for (const s of items) {
         if (!s.has_price) all.push(s);
      }
   }
   return all;
});

const allMatchedSuppliers = computed(() => {
   const all = [];
   for (const group of ['A', 'B', 'C']) {
      const items = matchResult.value.groups?.[group] || [];
      for (const s of items) all.push(s);
   }
   return all;
});

const batchInquiryOpen = ref(false);
const inquiryFormOpen = ref(false);
const selectedSuppliers = ref([]);
const supplierTableRef = ref(null);
const moldList = ref([]);

const inquiryForm = ref({
   title: '', customer_name: '', customer_contact: '', customer_phone: '',
   inquiry_date: '', deadline: '', delivery_date: '',
   material_preparation: '', scope_json: [],
});
const inquiryRules = {
   customer_name: [{ required: true, message: '请填写客户名称', trigger: 'blur' }],
   deadline: [{ required: true, message: '请选择截止报价日期', trigger: 'change' }],
};

function canSelectSupplier(row) {
   return !row.inquiry_status || row.inquiry_status === 'quoted' || row.inquiry_status === 'declined';
}

function openBatchInquiry() { batchInquiryOpen.value = true; }

function openInquiryForm() {
   batchInquiryOpen.value = false;
   const isOperation = matchResult.value.outsource_type === 'operation';
   const scope = partList.value.map(p => {
      const mold = moldList.value.find(m => m.id === p.mold_id);
      const base = {
         mold_code: mold ? mold.name : '',
         part_no: p.part_no || '',
         part_name: p.part_name || '',
         material: p.material || '',
         qty: p.qty || 1,
         spec: p.spec || '',
         length_val: p.length_val,
         width_val: p.width_val,
         thickness_val: p.thickness_val,
         processes: (p.process_method_ids || []).map(id => getProcessName(id)),
      };
      if (isOperation) {
         base.unit_price = p.unit_price || 0;
         base.processing_fee = p.processing_fee || 0;
         base.heat_treatment_fee = p.heat_treatment_fee || 0;
         base.total_amount = p.total_amount || 0;
      }
      return base;
   });
   const today = new Date();
   const deadlineDate = new Date(today);
   deadlineDate.setDate(deadlineDate.getDate() + 3);
   const receiveDate = currentProject.value.required_receive_date
      ? (typeof currentProject.value.required_receive_date === 'string'
         ? currentProject.value.required_receive_date.slice(0, 10)
         : new Date(currentProject.value.required_receive_date).toISOString().slice(0, 10))
      : null;
   inquiryForm.value = {
      title: currentProject.value.name + ' - 加工询价',
      customer_name: '青岛瑞利杰金属有限公司',
      customer_contact: '', customer_phone: '',
      inquiry_date: today.toISOString().slice(0, 10),
      deadline: deadlineDate.toISOString().slice(0, 10),
      delivery_date: receiveDate,
      material_preparation: 'our_side',
      scope_json: scope,
   };
   selectedSuppliers.value = [];
   inquiryFormOpen.value = true;
}

function handleSupplierSelect(selection) { selectedSuppliers.value = selection; }

function doAssignOrder(row) {
   if (row.has_effective_order) {
      proxy.$modal.msgWarning('已存在有效订单，暂不可重复下单')
      return
   }
   const price = row.has_price ? row.base_price : null
   proxy.$modal.confirm(`向「${row.supplier_name}」发出委外工单？${price ? ' 金额 ¥' + price : ''}`).then(() => {
      return assignOrderBySupplier(currentProject.value.id, {
         supplier_id: row.supplier_id,
         unit_price: price,
      })
   }).then(() => {
      proxy.$modal.msgSuccess('工单已发出，等待加工方接单')
      loadMatchResult()
   }).catch(() => {})
}

function submitInquiryForm() {
   proxy.$refs['inquiryFormRef'].validate(valid => {
      if (!valid) return;
      if (selectedSuppliers.value.length === 0) {
         proxy.$modal.msgWarning('请至少选择一个加工方');
         return;
      }
      const supplierIds = selectedSuppliers.value.map(s => s.supplier_id);
      const sendData = { ...inquiryForm.value, project_id: currentProject.value.id };
      for (const key of ['inquiry_date', 'deadline', 'delivery_date']) {
         if (sendData[key] === '') sendData[key] = null;
      }
      addInquiry(sendData).then(res => {
         return sendInquiry(res.data.id, supplierIds);
      }).then(() => {
         proxy.$modal.msgSuccess('询价单已创建并发送给 ' + supplierIds.length + ' 个加工方');
         inquiryFormOpen.value = false;
         loadMatchResult();
      });
   });
}

function loadMatchResult() {
   getMatchResult(currentProject.value.id).then(res => {
      matchResult.value = res.data || { outsource_type: 'part', required_processes: [], groups: { A: [], B: [], C: [] } };
   });
}

function openDetail(row) {
   currentProject.value = row;
   detailVisible.value = true;
   activeTab.value = 'parts';
   loadProjectDetail(row.id);
   loadParts();
   loadProcessMethods();
   listMold(row.id).then(res => { moldList.value = res.data || []; });
   if (row.status !== 'drafted') {
      loadMatchResult();
   }
}

function closeDetail() {
   detailVisible.value = false;
   currentProject.value = null;
}

function openProjectFromQuery() {
   const raw = route.query.projectId;
   if (!raw) return;
   const id = Number(raw);
   if (!Number.isFinite(id)) return;
   getProject(id).then(res => {
      if (res.data) openDetail(res.data);
   }).catch(() => {});
}

watch(() => route.query.projectId, () => {
   openProjectFromQuery();
});

watch(() => [route.query.outsource_type, route.query.mold_no], () => {
   if (syncingListQuery) return;
   applyListQueryFromRoute();
   getList();
});

applyListQueryFromRoute();
getList();
openProjectFromQuery();
</script>

<style scoped>
.mr4 { margin-right: 4px; }
.parts-table :deep(.el-table__cell) {
  padding: 10px 0;
}
.process-cell {
  line-height: 1.65;
  padding: 2px 0;
}
.project-detail-desc :deep(.el-descriptions__label),
.project-detail-desc :deep(.el-descriptions__content) {
  font-size: 15px;
}

.process-tag {
  font-size: 14px !important;
  height: auto !important;
  line-height: 1.4 !important;
  padding: 5px 12px !important;
  margin-bottom: 4px;
}
.process-route-text {
  display: inline-block;
  font-size: 15px;
  font-weight: 500;
  color: #303133;
  line-height: 1.65;
  word-break: break-all;
}
.award-disabled-tip {
  color: #c0c4cc;
  font-size: 12px;
  cursor: not-allowed;
  margin-right: 8px;
}
.process-empty {
  font-size: 14px;
  color: #909399;
}
.mb8 { margin-bottom: 8px; }
.tip { margin-left: 8px; color: #909399; font-size: 12px; }
.inquiry-scope-table { margin-bottom: 8px; width: 100%; }
.inquiry-scope-table :deep(.el-table__cell) { padding: 6px 4px; vertical-align: middle; }
.inquiry-scope-table :deep(.el-table__body .el-table__cell .cell) { line-height: 1.4; }
.inquiry-scope-table :deep(.el-table__body .el-table__cell:not(:last-child) .cell) { white-space: nowrap; }
.inquiry-process-tags {
   display: flex; flex-wrap: wrap; gap: 4px; align-items: center; justify-content: flex-start;
   white-space: normal; line-height: 1.5;
}
.inquiry-process-tags :deep(.el-tag) { margin: 0; }
</style>
