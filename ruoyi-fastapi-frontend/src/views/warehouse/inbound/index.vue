<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="入库单号" prop="inboundNo">
        <el-input
          v-model="queryParams.inboundNo"
          placeholder="请输入入库单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable style="width: 200px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待入库" :value="0" />
          <el-option label="已入库" :value="1" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['material:inbound:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Plus" @click="handleSupplierInboundAdd" v-hasPermi="['material:inbound:add']">供应商入库</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Edit" @click="handleDeliveryModifyAdd" v-hasPermi="['material:inbound:modifyDelivery']">修改发货单</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Plus" @click="handleProcessorInboundAdd" v-hasPermi="['material:inbound:add']">加工商入库</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['material:inbound:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Select" :disabled="single" @click="handleConfirm" v-hasPermi="['material:inbound:edit']">确认入库</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['material:inbound:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="inboundList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="入库单号" align="center" prop="inboundNo" width="150" />
      <el-table-column label="采购订单号" align="center" prop="orderNo" width="180" />
      <el-table-column label="供应商" align="center" prop="partnerName" :show-overflow-tooltip="true" />
      <el-table-column label="入库类型" align="center" prop="inboundType" width="100">
        <template #default="scope">
          <el-tag :type="getInboundTypeTagType(scope.row)" size="small">
            {{ getInboundTypeLabel(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="入库数量" align="center" prop="totalQuantity" width="100" />
      <el-table-column label="入库金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="入库仓库" align="center" prop="warehouse" width="120" />
      <el-table-column label="入库日期" align="center" prop="inboundDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.inboundDate, "{y}-{m}-{d}") }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待入库</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="success">已入库</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="归属/分配" align="center" prop="assignmentStatusLabel" width="110">
        <template #default="scope">
          <el-tag :type="getAssignmentStatusTagType(scope.row.assignmentStatus)">
            {{ scope.row.assignmentStatusLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="检验结果" align="center" prop="inspectResult" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.inspectResult === 0" type="info">待检</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 1" type="success">合格</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 2" type="danger">不合格</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="240" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip v-if="scope.row.status === 0" content="确认入库" placement="top">
            <el-button link type="primary" icon="Select" @click="handleConfirm(scope.row)" v-hasPermi="['material:inbound:edit']" />
          </el-tooltip>
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click="handleView(scope.row)" v-hasPermi="['material:inbound:query']" />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['material:inbound:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['material:inbound:remove']" />
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />

    <el-dialog :title="title" v-model="open" width="1280px" class="material-inbound-dialog" append-to-body>
      <el-form ref="inboundRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item :label="partnerSelectLabel" prop="partnerId">
              <el-select
                v-model="form.partnerId"
                :placeholder="partnerSelectPlaceholder"
                style="width: 100%"
                clearable
                filterable
                :disabled="isPartnerSelectDisabled"
                @change="handlePartnerChange"
              >
                <el-option v-for="item in formPartnerOptions" :key="item.id" :label="getPartnerOptionLabel(item)" :value="item.id" />
              </el-select>
              <div v-if="showSupplierInboundHint" class="inbound-field-hint">选择供应商和发货单后，系统会自动带出该发货单下全部待入库明细。</div>
              <div v-else-if="showProcessorInboundHint" class="inbound-field-hint">选择加工商和发货单后，系统会带出该委外发货单下的待入库零件明细。</div>
              <div v-else-if="showPurchaseInboundHint" class="inbound-field-hint">采购订单入库按所选采购订单逐次追加明细，供应商信息由订单自动带出。</div>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item :label="sourceSelectLabel" :prop="sourceSelectProp">
              <el-select
                v-if="isSupplierEntryMode"
                v-model="form.deliveryId"
                :placeholder="deliverySelectPlaceholder"
                style="width: 100%"
                clearable
                filterable
                @change="handleDeliveryChange"
                :disabled="isReadOnly || isOtherInboundType"
              >
                <el-option
                  v-for="item in filteredSupplierDeliveryOptions"
                  :key="item.id"
                  :label="item.optionLabel"
                  :value="item.id"
                />
              </el-select>
              <el-select
                v-else-if="isProcessorEntryMode"
                v-model="form.deliveryId"
                :placeholder="processorDeliverySelectPlaceholder"
                style="width: 100%"
                clearable
                filterable
                @change="handleDeliveryChange"
                :disabled="isReadOnly"
              >
                <el-option
                  v-for="item in filteredProcessorDeliveryOptions"
                  :key="item.id"
                  :label="item.optionLabel"
                  :value="item.id"
                />
              </el-select>
              <el-select
                v-else
                v-model="form.orderId"
                :placeholder="orderSelectPlaceholder"
                style="width: 100%"
                clearable
                filterable
                @change="handleOrderChange"
                :disabled="isOrderSelectDisabled"
              >
                <el-option v-for="item in filteredPurchaseOrderOptions" :key="item.id" :label="item.orderNo" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库类型" prop="inboundType">
              <el-select v-if="isProcessorEntryMode" v-model="form.processorInboundTarget" placeholder="请选择入库目标" style="width: 100%" :disabled="isReadOnly">
                <el-option label="成品入库" value="finished" />
                <el-option label="半成品入库" value="semi_finished" />
              </el-select>
              <el-select v-else v-model="form.inboundType" placeholder="请选择" style="width: 100%" :disabled="isReadOnly">
                <el-option label="采购入库" :value="1" />
                <el-option label="退货入库" :value="2" />
                <el-option label="其他入库" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="入库仓库" prop="warehouse">
              <el-select v-model="form.warehouse" placeholder="请选择入库仓库" style="width: 100%" clearable :disabled="isReadOnly">
                <el-option v-for="item in inboundWarehouseOptions" :key="item.id" :label="item.warehouseName" :value="item.warehouseName" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库日期" prop="inboundDate">
              <el-date-picker clearable v-model="form.inboundDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择" style="width: 100%" :disabled="isReadOnly" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="检验结果" prop="inspectResult">
              <el-select v-model="form.inspectResult" placeholder="请选择" style="width: 100%" :disabled="isReadOnly">
                <el-option label="待检" :value="0" />
                <el-option label="合格" :value="1" />
                <el-option label="不合格" :value="2" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="请输入备注" :disabled="isReadOnly" />
        </el-form-item>

        <el-form-item label="入库明细">
          <div class="inbound-detail-header">
            <div class="inbound-detail-hint">{{ detailHeaderHint }}</div>
            <el-button v-if="!isReadOnly && !isPurchaseInboundType && !isProcessorEntryMode" type="primary" link icon="Plus" @click="addDetail">添加明细</el-button>
          </div>
            <el-table :data="detailList" border style="width: 100%" max-height="400">
              <el-table-column type="index" label="序号" align="center" width="60" />
              <el-table-column label="来源" align="center" width="90">
                <template #default="scope">
                  <el-tag v-if="isSupplierDeliveryLinkedDetail(scope.row)" type="success" size="small">供应商发货</el-tag>
                  <el-tag v-else-if="isProcessorDeliveryLinkedDetail(scope.row)" type="warning" size="small">加工商发货</el-tag>
                  <el-tag v-else-if="isOrderLinkedDetail(scope.row)" type="primary" size="small">采购订单</el-tag>
                  <el-tag v-else type="info" size="small">手工新增</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="发货单号" align="center" prop="deliveryNo" width="160" />
              <el-table-column label="采购单号" align="center" prop="orderNo" width="160" />
            <el-table-column label="物料名称" align="center" width="220">
              <template #default="scope">
                <el-select
                  v-if="!isReadOnly && !isLinkedInboundDetail(scope.row)"
                  v-model="scope.row.materialId"
                  placeholder="请选择物料"
                  style="width: 100%"
                  clearable
                  filterable
                  @change="handleMaterialChange(scope.row, scope.row.materialId)"
                >
                  <el-option
                    v-for="item in materialOptions"
                    :key="item.id"
                    :label="formatDetailMaterialName(item)"
                    :value="item.id"
                  />
                </el-select>
                <span v-else>{{ formatDetailMaterialName(scope.row) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="物料编号" align="center" width="120">
              <template #default="scope">
                <span>{{ formatDetailMaterialNo(scope.row) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="材质" align="center" prop="materialMark" :show-overflow-tooltip="true" />
            <el-table-column label="归属方式" align="center" prop="ownershipModeLabel" width="100">
              <template #default="scope">
                <el-tag :type="scope.row.ownershipModeSnapshot === 'direct_assign' ? 'success' : 'info'">
                  {{ scope.row.ownershipModeLabel || "-" }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="模具编号" align="center" min-width="160" :show-overflow-tooltip="true">
              <template #default="scope">
                <span>{{ formatDetailMoldNo(scope.row) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="规格型号" align="center" prop="specification" width="140" />
            <el-table-column label="单位" align="center" prop="unit" width="80" />
            <el-table-column label="订单数量" align="center" prop="orderQuantity" width="100" />
            <el-table-column label="已入库" align="center" prop="receivedQuantity" width="100" />
            <el-table-column label="剩余可入库" align="center" prop="remainingQuantity" width="120" />
            <el-table-column label="分配状态" align="center" prop="assignmentStatusLabel" width="100">
              <template #default="scope">
                <el-tag :type="getAssignmentStatusTagType(scope.row.assignmentStatus)">
                  {{ scope.row.assignmentStatusLabel || "-" }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="已归属/已分配" align="center" prop="assignedQuantity" width="120">
              <template #default="scope">
                <span>{{ formatCellNumber(scope.row.assignedQuantity, 3) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="未分配" align="center" prop="unassignedQuantity" width="100">
              <template #default="scope">
                <span>{{ formatCellNumber(scope.row.unassignedQuantity, 3) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="本次入库数量" align="center" prop="inboundQuantity" width="120">
              <template #default="scope">
                <div class="editable-cell" :class="{ 'is-readonly': isReadOnly }" @dblclick="!isReadOnly && startCellEdit(scope.row, 'inboundQuantity')">
                  <el-input
                    v-if="scope.row._editingField === 'inboundQuantity'"
                    v-model="scope.row._inboundQuantityDraft"
                    class="editable-cell-input"
                    size="small"
                    :disabled="isReadOnly"
                    @blur="confirmCellEdit(scope.row, 'inboundQuantity')"
                    @keyup.enter="confirmCellEdit(scope.row, 'inboundQuantity')"
                    @keyup.esc="cancelCellEdit(scope.row, 'inboundQuantity')"
                  />
                  <span v-else class="editable-cell-text">{{ formatCellNumber(scope.row.inboundQuantity, 3) }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="单价" align="center" prop="unitPrice" width="100">
              <template #default="scope">
                <span>{{ formatCellNumber(scope.row.unitPrice, 2) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="总价" align="center" prop="totalPrice" width="120">
              <template #default="scope">
                <span>{{ scope.row.totalPrice || 0 }}</span>
              </template>
            </el-table-column>
            <el-table-column label="备注" align="center" min-width="140">
              <template #default="scope">
                <div class="editable-cell editable-cell-remark" :class="{ 'is-readonly': isReadOnly }" @dblclick="!isReadOnly && startCellEdit(scope.row, 'remark')">
                  <el-input
                    v-if="scope.row._editingField === 'remark'"
                    v-model="scope.row._remarkDraft"
                    class="editable-cell-input"
                    size="small"
                    :disabled="isReadOnly"
                    @blur="confirmCellEdit(scope.row, 'remark')"
                    @keyup.enter="confirmCellEdit(scope.row, 'remark')"
                    @keyup.esc="cancelCellEdit(scope.row, 'remark')"
                  />
                  <span v-else class="editable-cell-text editable-cell-text-left">{{ scope.row.remark || "-" }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column v-if="showSupplierReturnColumns" label="退补状态" align="center" width="210">
              <template #default="scope">
                <div class="supplier-return-cell">
                  <span>已退 {{ formatCellNumber(getSupplierReturnStat(scope.row).returnedQty, 3) }}</span>
                  <span>可退 {{ formatCellNumber(getSupplierReturnStat(scope.row).returnableQty, 3) }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column v-if="showSupplierReturnColumns" label="退货" align="center" width="90">
              <template #default="scope">
                <el-button
                  v-if="Number(getSupplierReturnStat(scope.row).returnableQty || 0) > 0"
                  type="danger"
                  link
                  @click="handleCreateSupplierReturn(scope.row)"
                >
                  退货
                </el-button>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column v-if="!isReadOnly" label="操作" align="center" width="80">
              <template #default="scope">
                <el-button v-if="!isOrderLinkedDetail(scope.row)" type="danger" link icon="Delete" @click="removeDetail(scope.row)" />
                <span v-else>-</span>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="showSupplierReturnColumns && supplierReturnRecords.length" class="supplier-return-records">
            <div class="supplier-return-records__title">供应商退货记录</div>
            <el-table :data="supplierReturnRecords" border size="small" max-height="220">
              <el-table-column label="退货单号" min-width="180">
                <template #default="scope">{{ scope.row.returnNo || scope.row.return_no }}</template>
              </el-table-column>
              <el-table-column label="退货时间" width="170">
                <template #default="scope">{{ parseTime(scope.row.returnedAt || scope.row.returned_at, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
              </el-table-column>
              <el-table-column label="数量" min-width="220">
                <template #default="scope">{{ formatSupplierReturnRecordTitle(scope.row) }}</template>
              </el-table-column>
            </el-table>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button v-if="!isReadOnly" type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">{{ isReadOnly ? "关 闭" : "取 消" }}</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="修改发货单" v-model="deliveryModifyOpen" width="1180px" append-to-body>
      <el-form ref="deliveryModifyRef" :model="deliveryModifyForm" :rules="deliveryModifyRules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="供应商" prop="partnerId">
              <el-select v-model="deliveryModifyForm.partnerId" placeholder="请选择供应商" clearable filterable style="width: 100%" @change="handleDeliveryModifyPartnerChange">
                <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="发货单" prop="deliveryId">
              <el-select v-model="deliveryModifyForm.deliveryId" placeholder="请选择可修改发货单" clearable filterable style="width: 100%" @change="handleDeliveryModifyDeliveryChange">
                <el-option v-for="item in deliveryModifyOptions" :key="item.id" :label="item.optionLabel" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物流单号">
              <el-input v-model="deliveryModifyForm.logisticsNo" placeholder="请输入物流单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货">
              <el-date-picker v-model="deliveryModifyForm.expectedArrivalTime" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="修改原因" prop="changeReason">
              <el-input v-model="deliveryModifyForm.changeReason" type="textarea" :rows="2" maxlength="500" show-word-limit placeholder="请填写修改原因" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-table :data="deliveryModifyDetailList" border max-height="420">
          <el-table-column label="采购订单号" prop="purchaseOrderNo" width="160" show-overflow-tooltip />
          <el-table-column label="物料编码" prop="materialNo" width="150" show-overflow-tooltip />
          <el-table-column label="物料名称" prop="materialName" min-width="180" show-overflow-tooltip />
          <el-table-column label="规格" prop="specification" width="150" show-overflow-tooltip />
          <el-table-column label="单位" prop="unit" width="80" />
          <el-table-column label="原发货数量" prop="originalQty" width="110" />
          <el-table-column label="修改后数量" width="170">
            <template #default="scope">
              <el-input-number v-model="scope.row.deliveryQty" :precision="3" :min="0" style="width: 100%" />
            </template>
          </el-table-column>
          <el-table-column label="备注" min-width="180">
            <template #default="scope">
              <el-input v-model="scope.row.remark" placeholder="请输入备注" />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="deliveryModifySubmitting" @click="submitDeliveryModify">提交修改申请</el-button>
        <el-button @click="deliveryModifyOpen = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MaterialInbound">
import { ref, reactive, toRefs, getCurrentInstance, nextTick, onMounted, onBeforeUnmount, watch, computed } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { getToken } from "@/utils/auth";
import { useRoute, useRouter } from "vue-router";
import {
  listMaterialInbound,
  getMaterialInbound,
  delMaterialInbound,
  addMaterialInbound,
  updateMaterialInbound,
  confirmMaterialInbound,
  getSupplierReturnSummary,
  createSupplierReturn
} from "@/api/material/inbound";
import { listPurchaseOrder, getPurchaseOrderDetailList } from "@/api/purchase/order";
import {
  listPurchaseSupplierDelivery,
  getPurchaseSupplierDelivery,
  listPurchaseSupplierDeliveryModifiable,
  getPurchaseSupplierDeliveryModifyPreview,
  createPurchaseSupplierDeliveryModifyRequest
} from "@/api/purchase/supplierDelivery";
import { listOutsourceBatch, listOutsourceBatchItems } from "@/api/production/outsourceBatch";
import { listEntrustPendingInbound, getEntrustPendingInboundLines, listEntrustArrivalSuppliers } from "@/api/entrust/arrivalConfirm";
import { listProcureSupplier } from "@/api/master/procureSupplier";
import { listMaterial } from "@/api/master/material";
import { listWarehouse } from "@/api/master/warehouse";
import { labelOwnershipMode, normalizeOwnershipMode } from "@/utils/materialMeta";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const inboundList = ref([]);
const partnerOptions = ref([]);
const processorPartnerOptions = ref([]);
const materialOptions = ref([]);
const purchaseOrderOptions = ref([]);
const supplierDeliveryOptions = ref([]);
const deliveryModifyOptions = ref([]);
const processorDeliveryOptions = ref([]);
const warehouseOptions = ref([]);
const detailList = ref([]);
const deliveryModifyDetailList = ref([]);
const supplierReturnSummary = ref(null);
const open = ref(false);
const deliveryModifyOpen = ref(false);
const deliveryModifySubmitting = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const dialogMode = ref("edit");
const createEntryMode = ref("purchaseOrder");
const deliveryModifyForm = ref({
  partnerId: undefined,
  partnerName: undefined,
  deliveryId: undefined,
  deliveryNo: undefined,
  logisticsNo: undefined,
  expectedArrivalTime: undefined,
  changeReason: undefined,
});

let materialInboundSocket = null;
let materialInboundReconnectTimer = null;
let materialInboundPopupChain = Promise.resolve();
let shouldReconnectMaterialInbound = true;
let reconnectAttempt = 0;
let materialInboundConnectTimeoutTimer = null;

const realtimeDialogClass = "material-inbound-realtime-popup";

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    inboundNo: undefined,
    partnerId: undefined,
    status: undefined
  },
  rules: {
    orderId: [{
      validator: (_rule, value, callback) => {
        if (Number(form.value.inboundType) === 1) {
          const hasLinkedDetail = detailList.value.some(item => isOrderLinkedDetail(item));
          if (!value && !hasLinkedDetail) {
            callback(new Error("采购入库至少需要一个采购订单来源"));
            return;
          }
        }
        callback();
      },
      trigger: "change"
    }],
    deliveryId: [{
      validator: (_rule, value, callback) => {
        if ((isSupplierEntryMode.value || isProcessorEntryMode.value) && !value) {
          callback(new Error("发货单不能为空"));
          return;
        }
        callback();
      },
      trigger: "change"
    }],
    partnerId: [{
      validator: (_rule, value, callback) => {
        if (Number(form.value.inboundType) === 1) {
          callback();
          return;
        }
        if (!value) {
          callback(new Error("供应商不能为空"));
          return;
        }
        callback();
      },
      trigger: "change"
    }],
    inboundType: [{ required: true, message: "入库类型不能为空", trigger: "change" }],
    warehouse: [{
      validator: (_rule, value, callback) => {
        if (!value) {
          callback(new Error("入库仓库不能为空"));
          return;
        }
        if (isProcessorEntryMode.value && !isProcessorWarehouseName(value)) {
          callback(new Error("加工商入库只能选择半成品库或成品库"));
          return;
        }
        callback();
      },
      trigger: "change"
    }]
  }
});

const { queryParams, form, rules } = toRefs(data);

const deliveryModifyRules = {
  partnerId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
  deliveryId: [{ required: true, message: "发货单不能为空", trigger: "change" }],
  changeReason: [{ required: true, message: "修改原因不能为空", trigger: "blur" }],
};

const isReadOnly = computed(() => dialogMode.value === "view");
const isPurchaseInboundType = computed(() => Number(form.value?.inboundType) === 1);
const isProcessorEntryMode = computed(() => createEntryMode.value === "processor");
const isOtherInboundType = computed(() => Number(form.value?.inboundType) === 3 && !isProcessorEntryMode.value);
const isSupplierEntryMode = computed(() => createEntryMode.value === "supplier");
const showSupplierReturnColumns = computed(() => isReadOnly.value && Number(form.value?.status) === 1);
const supplierReturnLineMap = computed(() => {
  const map = new Map();
  (supplierReturnSummary.value?.lines || []).forEach(item => {
    map.set(Number(item.inboundDetailId ?? item.inbound_detail_id), item);
  });
  return map;
});
const supplierReturnRecords = computed(() => supplierReturnSummary.value?.returns || []);
const formPartnerOptions = computed(() =>
  isProcessorEntryMode.value ? processorPartnerOptions.value : partnerOptions.value
);
const isOrderSelectDisabled = computed(() =>
  isReadOnly.value || isOtherInboundType.value || isProcessorEntryMode.value || (isPurchaseInboundType.value && isSupplierEntryMode.value)
);
const isPartnerSelectDisabled = computed(() =>
  isReadOnly.value || (isPurchaseInboundType.value && !isSupplierEntryMode.value)
);
const showSupplierInboundHint = computed(() => isPurchaseInboundType.value && isSupplierEntryMode.value);
const showProcessorInboundHint = computed(() => isProcessorEntryMode.value);
const showPurchaseInboundHint = computed(() => isPurchaseInboundType.value && !isSupplierEntryMode.value && !isProcessorEntryMode.value);
const sourceSelectLabel = computed(() => isSupplierEntryMode.value || isProcessorEntryMode.value ? "发货单" : "采购订单");
const sourceSelectProp = computed(() => isSupplierEntryMode.value || isProcessorEntryMode.value ? "deliveryId" : "orderId");
const partnerSelectLabel = computed(() => isProcessorEntryMode.value ? "加工商" : "供应商");
const partnerSelectPlaceholder = computed(() => isProcessorEntryMode.value ? "请选择加工商" : "请选择供应商");
const orderSelectPlaceholder = computed(() =>
  showSupplierInboundHint.value ? "供应商入库将按发货单带出明细" : "请选择采购订单（可切换追加）"
);
const deliverySelectPlaceholder = computed(() =>
  form.value?.partnerId ? "请选择供应商发货单" : "请先选择供应商"
);
const processorDeliverySelectPlaceholder = computed(() =>
  form.value?.partnerId ? "请选择加工商发货单" : "请先选择加工商"
);
function getInboundTypeLabel(row = {}) {
  const inboundType = Number(row.inboundType);
  if (inboundType === 1) {
    return "采购入库";
  }
  if (inboundType === 2) {
    return "退货入库";
  }
  if (inboundType === 3) {
    if (row.processorInboundTarget === "finished") {
      return "成品入库";
    }
    if (row.processorInboundTarget === "semi_finished") {
      return "半成品入库";
    }
    return "其他入库";
  }
  return "-";
}

function getInboundTypeTagType(row = {}) {
  const inboundType = Number(row.inboundType);
  if (inboundType === 1) {
    return "primary";
  }
  if (inboundType === 3 && row.processorInboundTarget) {
    return row.processorInboundTarget === "finished" ? "success" : "warning";
  }
  return "info";
}

const detailHeaderHint = computed(() => {
  if (isOtherInboundType.value) {
    return "其他入库不关联采购订单/BOM，请直接手工填写入库明细。";
  }
  if (showProcessorInboundHint.value) {
    return "加工商入库支持成品入库和半成品入库；当前发货单来源先使用委外批次，仓库仅允许选择半成品库或成品库。";
  }
  if (showSupplierInboundHint.value) {
    return "选择供应商发货单后会自动带出该发货单全部待入库明细。";
  }
  return "支持按采购订单逐次追加明细；同一物料可来自多个订单来源。";
});
const filteredPurchaseOrderOptions = computed(() => {
  if (!isPurchaseInboundType.value || !form.value?.partnerId) {
    return purchaseOrderOptions.value;
  }
  return purchaseOrderOptions.value.filter(item => Number(item.partnerId) === Number(form.value.partnerId));
});
const filteredSupplierDeliveryOptions = computed(() => {
  if (!form.value?.partnerId) {
    return [];
  }
  return supplierDeliveryOptions.value.filter(item => Number(item.partnerId) === Number(form.value.partnerId));
});
const filteredProcessorDeliveryOptions = computed(() => {
  if (!form.value?.partnerId) {
    return [];
  }
  return processorDeliveryOptions.value.filter(item => Number(item.partnerId) === Number(form.value.partnerId));
});
const processorTargetInventoryType = computed(() => form.value?.processorInboundTarget || "finished");
const inboundWarehouseOptions = computed(() => {
  if (!isProcessorEntryMode.value) {
    return warehouseOptions.value;
  }
  return getProcessorWarehouseOptions(processorTargetInventoryType.value);
});

function createDefaultDetail() {
  return withDetailUiState({
    id: undefined,
    orderId: undefined,
    orderNo: undefined,
    orderDetailId: undefined,
    supplierDeliveryId: undefined,
    supplierDeliveryDetailId: undefined,
    processorDeliveryId: undefined,
    processorDeliveryDetailId: undefined,
    outsourceOrderId: undefined,
    outsourceScope: undefined,
    isLastOperation: undefined,
    processId: undefined,
    processName: undefined,
    operationId: undefined,
    operationName: undefined,
    deliveryNo: undefined,
    batchNo: undefined,
    bomId: undefined,
    materialId: undefined,
    materialNo: undefined,
    materialName: undefined,
    materialMark: undefined,
    materialCategory: undefined,
    ownershipModeSnapshot: undefined,
    ownershipModeLabel: undefined,
    materialRequirementId: undefined,
    scopeType: undefined,
    sharedGroupCode: undefined,
    boardPartCode: undefined,
    boardPartName: undefined,
    inventoryIdentityKey: undefined,
    specification: undefined,
    unit: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    weight: undefined,
    moldId: undefined,
    moldNo: undefined,
    partId: undefined,
    partName: undefined,
    orderQuantity: undefined,
    receivedQuantity: undefined,
    remainingQuantity: undefined,
    inboundQuantity: 0,
    assignedQuantity: 0,
    unassignedQuantity: 0,
    assignmentStatus: undefined,
    assignmentStatusLabel: undefined,
    unitPrice: 0,
    totalPrice: 0,
    remark: undefined
  });
}

function toNumber(value, precision = 3) {
  const numberValue = Number(value ?? 0);
  if (Number.isNaN(numberValue)) {
    return 0;
  }
  return Number(numberValue.toFixed(precision));
}

function normalizeLastOperationFlag(value) {
  if (value === undefined || value === null || value === "") {
    return undefined;
  }
  if (value === true || value === 1 || value === "1") {
    return 1;
  }
  if (value === false || value === 0 || value === "0") {
    return 0;
  }
  const normalized = String(value).trim().toLowerCase();
  if (["true", "yes", "y"].includes(normalized)) {
    return 1;
  }
  if (["false", "no", "n"].includes(normalized)) {
    return 0;
  }
  return undefined;
}

function resolveProcessorDetailTarget(detail = {}) {
  const scope = String(detail.outsourceScope ?? detail.outsource_scope ?? "").trim().toLowerCase();
  if (scope === "part") {
    return "finished";
  }
  if (scope !== "operation") {
    return undefined;
  }
  const isLastOperation = normalizeLastOperationFlag(detail.isLastOperation ?? detail.is_last_operation);
  if (isLastOperation === undefined) {
    return undefined;
  }
  return isLastOperation === 1 ? "finished" : "semi_finished";
}

function resolveProcessorTargetFromDetails(details = []) {
  const targets = [...new Set(details.map(resolveProcessorDetailTarget).filter(Boolean))];
  return targets.length === 1 ? targets[0] : undefined;
}

function withDetailUiState(detail = {}) {
  return {
    ...detail,
    _editingField: undefined,
    _inboundQuantityDraft: detail.inboundQuantity ?? detail.inbound_quantity ?? 0,
    _unitPriceDraft: detail.unitPrice ?? detail.unit_price ?? 0,
    _remarkDraft: detail.remark ?? ""
  };
}

function getDraftKey(field) {
  if (field === "inboundQuantity") {
    return "_inboundQuantityDraft";
  }
  if (field === "unitPrice") {
    return "_unitPriceDraft";
  }
  return "_remarkDraft";
}

function formatCellNumber(value, precision = 2) {
  const numberValue = Number(value ?? 0);
  if (Number.isNaN(numberValue)) {
    return "0";
  }
  return numberValue.toFixed(precision).replace(/\.?0+$/, "") || "0";
}

function parseCellNumber(value, precision = 2) {
  const numberValue = Number(String(value ?? "").trim());
  if (Number.isNaN(numberValue) || numberValue < 0) {
    return 0;
  }
  return Number(numberValue.toFixed(precision));
}

function isOrderLinkedDetail(detail = {}) {
  return detail.orderDetailId !== undefined && detail.orderDetailId !== null && detail.orderDetailId !== "";
}

function isSupplierDeliveryLinkedDetail(detail = {}) {
  return detail.supplierDeliveryDetailId !== undefined && detail.supplierDeliveryDetailId !== null && detail.supplierDeliveryDetailId !== "";
}

function isProcessorDeliveryLinkedDetail(detail = {}) {
  return detail.processorDeliveryDetailId !== undefined && detail.processorDeliveryDetailId !== null && detail.processorDeliveryDetailId !== "";
}

function isLinkedInboundDetail(detail = {}) {
  return isOrderLinkedDetail(detail) || isSupplierDeliveryLinkedDetail(detail) || isProcessorDeliveryLinkedDetail(detail);
}

function getSupplierReturnStat(row = {}) {
  return supplierReturnLineMap.value.get(Number(row.id)) || {
    inboundDetailId: row.id,
    returnableQty: 0,
    returnedQty: 0
  };
}

function formatSupplierReturnRecordTitle(record = {}) {
  const returnNo = record.returnNo ?? record.return_no ?? "-";
  const qty = (record.details || []).reduce((sum, item) => sum + Number(item.returnQty ?? item.return_qty ?? 0), 0);
  return `${returnNo} / 已退 ${formatCellNumber(qty, 3)}`;
}

async function refreshSupplierReturnSummary(inboundId = form.value?.id) {
  supplierReturnSummary.value = null;
  if (!inboundId || Number(form.value?.status) !== 1) {
    return;
  }
  const response = await getSupplierReturnSummary(inboundId);
  supplierReturnSummary.value = response.data || response || null;
}

async function handleCreateSupplierReturn(row) {
  const stat = getSupplierReturnStat(row);
  const maxQty = Number(stat.returnableQty ?? stat.returnable_qty ?? 0);
  if (!maxQty) {
    ElMessage.warning("当前明细没有可退数量");
    return;
  }
  const { value } = await ElMessageBox.prompt(
    `可退数量：${formatCellNumber(maxQty, 3)}，请输入本次退货数量`,
    "供应商退货",
    {
      confirmButtonText: "确认退货",
      cancelButtonText: "取消",
      inputPattern: /^(?:[1-9]\d*|0?\.\d+)(?:\.\d+)?$/,
      inputErrorMessage: "请输入大于0的数字"
    }
  );
  const returnQty = Number(value);
  if (!returnQty || returnQty <= 0 || returnQty > maxQty) {
    ElMessage.warning(`退货数量不能超过可退数量 ${formatCellNumber(maxQty, 3)}`);
    return;
  }
  await createSupplierReturn(form.value.id, {
    details: [{
      inboundDetailId: row.id,
      returnQty,
      reason: "入库后发现不合格"
    }]
  });
  ElMessage.success("退货已确认，库存已扣减");
  await refreshSupplierReturnSummary(form.value.id);
  getList();
}

function keepManualDetails(details = []) {
  return details
    .filter(item => !isOrderLinkedDetail(item) && !isSupplierDeliveryLinkedDetail(item) && !isProcessorDeliveryLinkedDetail(item))
    .map(item => normalizeInboundDetail(item));
}

function getLinkedOrderIds(details = []) {
  return [...new Set(
    details
      .filter(item => isOrderLinkedDetail(item))
      .map(item => Number(item.orderId))
      .filter(item => Number.isInteger(item) && item > 0)
  )];
}

function getPurchaseOrderById(orderId) {
  return purchaseOrderOptions.value.find(item => Number(item.id) === Number(orderId));
}

function getPartnerOptionLabel(item = {}) {
  return item.partnerName ?? item.name ?? "";
}

function getPartnerById(partnerId) {
  const options = isProcessorEntryMode.value ? processorPartnerOptions.value : partnerOptions.value;
  return options.find(item => Number(item.id) === Number(partnerId));
}

function getMaterialOptionById(materialId) {
  return materialOptions.value.find(item => Number(item.id) === Number(materialId));
}

function applyMaterialSnapshot(detail = {}, source = {}) {
  const materialId = source.materialId ?? source.material_id ?? detail.materialId;
  const material = getMaterialOptionById(materialId);
  const materialCategory = source.materialCategory ?? source.material_category ?? detail.materialCategory ?? material?.materialCategory;
  const ownershipModeSnapshot = normalizeOwnershipMode(
    source.ownershipModeSnapshot ?? source.ownership_mode_snapshot ?? detail.ownershipModeSnapshot ?? material?.ownershipMode,
    materialCategory
  );
  return {
    ...detail,
    materialCategory,
    boardPartCode: source.boardPartCode ?? source.board_part_code ?? detail.boardPartCode ?? material?.boardPartCode,
    boardPartName: source.boardPartName ?? source.board_part_name ?? detail.boardPartName ?? material?.boardPartName,
    moldId: source.moldId ?? source.mold_id ?? detail.moldId ?? material?.moldId,
    moldNo: source.moldNo ?? source.mold_no ?? detail.moldNo ?? material?.moldNo,
    partId: source.partId ?? source.part_id ?? detail.partId ?? material?.partId,
    partName: source.partName ?? source.part_name ?? detail.partName ?? material?.partName,
    materialName: source.materialName ?? source.material_name ?? detail.materialName ?? material?.boardPartName ?? material?.partName ?? material?.materialName,
    materialMark: source.materialMark ?? source.material_mark ?? detail.materialMark ?? material?.materialMark,
    ownershipModeSnapshot,
    ownershipModeLabel: source.ownershipModeLabel ?? source.ownership_mode_label ?? detail.ownershipModeLabel ?? labelOwnershipMode(ownershipModeSnapshot, materialCategory)
  };
}

function formatDetailMaterialName(detail = {}) {
  return detail.boardPartName || detail.partName || detail.materialName || detail.materialNo || "-";
}

function formatDetailMaterialNo(detail = {}) {
  return detail.boardPartCode || detail.materialNo || "-";
}

function formatDetailMoldNo(detail = {}) {
  return detail.moldNo || "-";
}

function getAssignmentStatusTagType(status) {
  if (status === "auto_assigned" || status === "fully_allocated") {
    return "success";
  }
  if (status === "partially_allocated" || status === "mixed_assignment") {
    return "warning";
  }
  return "info";
}

function getPurchaseOrdersByPartnerId(partnerId) {
  if (!partnerId) {
    return [];
  }
  return purchaseOrderOptions.value.filter(item =>
    Number(item.partnerId) === Number(partnerId) && [1, 2, 3].includes(Number(item.status))
  );
}

function resolveSupplierFromLinkedOrders(details = []) {
  const linkedOrderIds = getLinkedOrderIds(details);
  const linkedOrders = linkedOrderIds
    .map(orderId => getPurchaseOrderById(orderId))
    .filter(item => !!item && item.partnerId !== undefined && item.partnerId !== null);
  const partnerIds = [...new Set(linkedOrders.map(item => Number(item.partnerId)).filter(item => Number.isInteger(item) && item > 0))];
  if (partnerIds.length !== 1) {
    return {
      partnerId: undefined,
      partnerName: undefined,
      partnerIds,
      linkedOrderIds
    };
  }
  const matchedOrder = linkedOrders.find(item => Number(item.partnerId) === partnerIds[0]);
  return {
    partnerId: partnerIds[0],
    partnerName: matchedOrder?.partnerName,
    partnerIds,
    linkedOrderIds
  };
}

function normalizePurchaseOrder(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    status: source.status
  };
}

function normalizeMaterial(source = {}) {
  const materialCategory = source.materialCategory ?? source.material_category;
  const ownershipMode = normalizeOwnershipMode(source.ownershipMode ?? source.ownership_mode, materialCategory);
  const inventoryIdentityKey = source.inventoryIdentityKey ?? source.inventory_identity_key ?? "";
  return {
    id: source.id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    materialMark: source.materialMark ?? source.material_mark,
    boardPartCode: source.boardPartCode ?? source.board_part_code,
    boardPartName: source.boardPartName ?? source.board_part_name,
    moldId: source.moldId ?? source.mold_id,
    moldNo: source.moldNo ?? source.mold_no,
    partId: source.partId ?? source.part_id,
    partName: source.partName ?? source.part_name,
    materialCategory,
    ownershipMode,
    ownershipModeLabel: labelOwnershipMode(ownershipMode, materialCategory),
    specification: source.specification,
    unit: source.unit,
    unitPrice: source.unitPrice ?? source.unit_price ?? 0,
    inventoryIdentityKey
  };
}

function normalizeSupplierDelivery(source = {}) {
  const deliveryQty = toNumber(source.deliveryQty ?? source.delivery_qty, 3);
  const arrivalConfirmedQty = toNumber(source.arrivalConfirmedQty ?? source.arrival_confirmed_qty, 3);
  const arrivalExceptionQty = toNumber(source.arrivalExceptionQty ?? source.arrival_exception_qty, 3);
  const receivedQty = toNumber(source.receivedQty ?? source.received_qty, 3);
  const returnQty = toNumber(source.returnQty ?? source.return_qty, 3);
  const remainingQty = Math.max(toNumber(source.pendingInboundQty ?? source.pending_inbound_qty ?? deliveryQty - receivedQty - returnQty - arrivalExceptionQty, 3), 0);
  const deliveryNo = source.deliveryNo ?? source.delivery_no;
  const purchaseOrderNo = source.purchaseOrderNo ?? source.purchase_order_no;
  return {
    id: source.id,
    deliveryNo,
    purchaseOrderNo,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    status: source.status,
    arrivalStatus: source.arrivalStatus ?? source.arrival_status,
    deliveryQty,
    arrivalConfirmedQty,
    arrivalExceptionQty,
    receivedQty,
    returnQty,
    remainingQty,
    optionLabel: [deliveryNo, purchaseOrderNo].filter(Boolean).join(" / ")
  };
}

function normalizeDeliveryModifyDetail(source = {}) {
  const deliveryQty = toNumber(source.deliveryQty ?? source.delivery_qty, 3);
  return {
    id: source.id,
    purchaseOrderNo: source.purchaseOrderNo ?? source.purchase_order_no,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    specification: source.specification,
    unit: source.unit,
    originalQty: deliveryQty,
    originalRemark: source.remark,
    deliveryQty,
    remark: source.remark,
  };
}

function normalizeProcessorDelivery(source = {}) {
  const batchNo = source.batchNo ?? source.batch_no;
  const scope = source.outsourceScope ?? source.outsource_scope;
  const scopeLabel = scope === "operation" ? "工序委外" : "零件委外";
  const itemCount = Number(source.itemCount ?? source.item_count ?? 0);
  const totalQuantity = toNumber(source.totalQuantity ?? source.total_quantity, 3);
  const pendingInboundQty = toNumber(source.pendingInboundQty ?? source.pending_inbound_qty, 3);
  return {
    id: source.id,
    batchNo,
    deliveryNo: batchNo,
    partnerId: source.supplierId ?? source.supplier_id,
    partnerName: source.supplierName ?? source.supplier_name,
    outsourceScope: scope,
    status: source.status,
    moldNo: source.moldNo ?? source.mold_no,
    itemCount,
    totalQuantity,
    pendingInboundQty,
    optionLabel: [batchNo, scopeLabel, source.moldNo ?? source.mold_no].filter(Boolean).join(" / ")
  };
}

function normalizeInboundForm(source = {}) {
  const detailList = source.detailList ?? source.detail_list ?? [];
  const supplierDeliveryIds = [...new Set(
    detailList
      .map(item => item.supplierDeliveryId ?? item.supplier_delivery_id)
      .filter(item => item !== undefined && item !== null && item !== "")
      .map(item => Number(item))
      .filter(item => Number.isInteger(item) && item > 0)
  )];
  const supplierDeliveryNos = [...new Set(
    detailList
      .map(item => item.deliveryNo ?? item.delivery_no)
      .filter(item => !!item)
  )];
  return {
    id: source.id,
    inboundNo: source.inboundNo ?? source.inbound_no,
    orderId: source.orderId ?? source.order_id,
    orderNo: source.orderNo ?? source.order_no,
    deliveryId: supplierDeliveryIds.length === 1 ? supplierDeliveryIds[0] : undefined,
    deliveryNo: supplierDeliveryNos.length === 1 ? supplierDeliveryNos[0] : undefined,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    inboundType: source.inboundType ?? source.inbound_type,
    processorInboundTarget: source.processorInboundTarget ?? source.processor_inbound_target ?? "finished",
    totalQuantity: source.totalQuantity ?? source.total_quantity ?? 0,
    totalAmount: source.totalAmount ?? source.total_amount ?? 0,
    status: source.status,
    assignmentStatus: source.assignmentStatus ?? source.assignment_status,
    assignmentStatusLabel: source.assignmentStatusLabel ?? source.assignment_status_label,
    inboundDate: source.inboundDate ?? source.inbound_date,
    warehouse: source.warehouse,
    inspectorId: source.inspectorId ?? source.inspector_id,
    inspectorName: source.inspectorName ?? source.inspector_name,
    inspectTime: source.inspectTime ?? source.inspect_time,
    inspectResult: source.inspectResult ?? source.inspect_result,
    remark: source.remark,
    detailList
  };
}

function normalizeInboundDetail(source = {}) {
  return applyMaterialSnapshot(withDetailUiState({
    id: source.id,
    orderId: source.orderId ?? source.order_id,
    orderNo: source.orderNo ?? source.order_no,
    orderDetailId: source.orderDetailId ?? source.order_detail_id,
    supplierDeliveryId: source.supplierDeliveryId ?? source.supplier_delivery_id,
    supplierDeliveryDetailId: source.supplierDeliveryDetailId ?? source.supplier_delivery_detail_id,
    processorDeliveryId: source.processorDeliveryId ?? source.processor_delivery_id,
    processorDeliveryDetailId: source.processorDeliveryDetailId ?? source.processor_delivery_detail_id,
    outsourceOrderId: source.outsourceOrderId ?? source.outsource_order_id,
    outsourceScope: source.outsourceScope ?? source.outsource_scope,
    isLastOperation: normalizeLastOperationFlag(source.isLastOperation ?? source.is_last_operation),
    processId: source.processId ?? source.process_id,
    processName: source.processName ?? source.process_name,
    operationId: source.operationId ?? source.operation_id,
    operationName: source.operationName ?? source.operation_name,
    deliveryNo: source.deliveryNo ?? source.delivery_no,
    batchNo: source.batchNo ?? source.batch_no,
    bomId: source.bomId ?? source.bom_id,
    materialRequirementId: source.materialRequirementId ?? source.material_requirement_id,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    materialMark: source.materialMark ?? source.material_mark,
    materialCategory: source.materialCategory ?? source.material_category,
    ownershipModeSnapshot: source.ownershipModeSnapshot ?? source.ownership_mode_snapshot,
    ownershipModeLabel: source.ownershipModeLabel ?? source.ownership_mode_label,
    scopeType: source.scopeType ?? source.scope_type,
    sharedGroupCode: source.sharedGroupCode ?? source.shared_group_code,
    boardPartCode: source.boardPartCode ?? source.board_part_code,
    boardPartName: source.boardPartName ?? source.board_part_name,
    inventoryIdentityKey: source.inventoryIdentityKey ?? source.inventory_identity_key,
    specification: source.specification,
    unit: source.unit,
    length: toNumber(source.length, 3),
    width: toNumber(source.width, 3),
    height: toNumber(source.height, 3),
    weight: toNumber(source.weight, 3),
    moldId: source.moldId ?? source.mold_id,
    moldNo: source.moldNo ?? source.mold_no,
    partId: source.partId ?? source.part_id,
    partName: source.partName ?? source.part_name,
    orderQuantity: toNumber(source.orderQuantity ?? source.order_quantity, 3),
    receivedQuantity: toNumber(source.receivedQuantity ?? source.received_quantity, 3),
    occupiedQuantity: toNumber(source.occupiedQuantity ?? source.occupied_quantity, 3),
    remainingQuantity: toNumber(source.remainingQuantity ?? source.remaining_quantity, 3),
    inboundQuantity: toNumber(source.inboundQuantity ?? source.inbound_quantity, 3),
    assignedQuantity: toNumber(source.assignedQuantity ?? source.assigned_quantity, 3),
    unassignedQuantity: toNumber(source.unassignedQuantity ?? source.unassigned_quantity, 3),
    assignmentStatus: source.assignmentStatus ?? source.assignment_status,
    assignmentStatusLabel: source.assignmentStatusLabel ?? source.assignment_status_label,
    unitPrice: toNumber(source.unitPrice ?? source.unit_price, 2),
    totalPrice: toNumber(source.totalPrice ?? source.total_price, 2),
    remark: source.remark
  }), source);
}

function normalizeProcessorDeliveryDetail(source = {}, currentDetail = undefined, delivery = undefined) {
  const quantity = toNumber(source.quantity ?? source.totalQuantity ?? source.total_quantity, 3);
  const currentInboundQuantity = toNumber(currentDetail?.inboundQuantity ?? currentDetail?.inbound_quantity, 3);
  const inboundQuantity = currentDetail ? currentInboundQuantity : quantity;
  const unitPrice = toNumber(source.unitPrice ?? source.unit_price ?? currentDetail?.unitPrice ?? currentDetail?.unit_price, 2);
  const length = toNumber(source.length, 3);
  const width = toNumber(source.width, 3);
  const height = toNumber(source.height, 3);
  return applyMaterialSnapshot(withDetailUiState({
    id: currentDetail?.id,
    orderId: undefined,
    orderNo: source.orderNo ?? source.order_no,
    orderDetailId: undefined,
    supplierDeliveryId: undefined,
    supplierDeliveryDetailId: undefined,
    processorDeliveryId: source.batchId ?? source.batch_id ?? delivery?.id,
    processorDeliveryDetailId: source.id,
    outsourceOrderId: source.outsourceOrderId ?? source.outsource_order_id,
    outsourceScope: source.outsourceScope ?? source.outsource_scope ?? delivery?.outsourceScope,
    isLastOperation: normalizeLastOperationFlag(
      source.isLastOperation ?? source.is_last_operation ?? delivery?.isLastOperation ?? delivery?.is_last_operation
    ),
    processId: source.processId ?? source.process_id,
    processName: source.processName ?? source.process_name,
    operationId: source.operationId ?? source.operation_id,
    operationName: source.operationName ?? source.operation_name,
    deliveryNo: source.batchNo ?? source.batch_no ?? delivery?.batchNo,
    batchNo: source.batchNo ?? source.batch_no ?? delivery?.batchNo,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.partNo ?? source.part_no ?? source.materialNo ?? source.material_no,
    materialName: source.partName ?? source.part_name ?? source.materialName ?? source.material_name,
    materialMark: source.material ?? source.materialMark ?? source.material_mark,
    specification: [length ? `L${length}` : "", width ? `W${width}` : "", height ? `H${height}` : ""].filter(Boolean).join(" ") || undefined,
    unit: source.unit ?? "件",
    length,
    width,
    height,
    weight: toNumber(source.theoreticalWeight ?? source.theoretical_weight ?? source.weight, 3),
    moldId: source.moldId ?? source.mold_id,
    moldNo: source.moldNo ?? source.mold_no,
    partId: source.partId ?? source.part_id,
    partName: source.partName ?? source.part_name,
    boardPartCode: source.partNo ?? source.part_no,
    boardPartName: source.partName ?? source.part_name,
    orderQuantity: quantity,
    receivedQuantity: 0,
    occupiedQuantity: 0,
    remainingQuantity: quantity,
    inboundQuantity,
    assignedQuantity: toNumber(currentDetail?.assignedQuantity ?? currentDetail?.assigned_quantity, 3),
    unassignedQuantity: toNumber(currentDetail?.unassignedQuantity ?? currentDetail?.unassigned_quantity, 3),
    assignmentStatus: currentDetail?.assignmentStatus ?? currentDetail?.assignment_status,
    assignmentStatusLabel: currentDetail?.assignmentStatusLabel ?? currentDetail?.assignment_status_label,
    unitPrice,
    totalPrice: toNumber(currentDetail?.totalPrice ?? currentDetail?.total_price ?? inboundQuantity * unitPrice, 2),
    remark: currentDetail?.remark ?? source.remark
  }), source);
}

function normalizePurchaseOrderDetail(source = {}, currentDetail = undefined) {
  const orderQuantity = toNumber(source.quantity, 3);
  const receivedQuantity = toNumber(
    source.receivedQuantity ?? source.received_quantity ?? source.inboundQuantity ?? source.inbound_quantity,
    3
  );
  const occupiedQuantity = toNumber(
    source.occupiedQuantity ?? source.occupied_quantity ?? receivedQuantity,
    3
  );
  const currentInboundQuantity = toNumber(currentDetail?.inboundQuantity ?? currentDetail?.inbound_quantity, 3);
  const occupiedForRemaining = Math.max(
    toNumber(occupiedQuantity - (currentDetail && !isReadOnly.value ? currentInboundQuantity : 0), 3),
    0
  );
  const remainingQuantity = Math.max(toNumber(orderQuantity - occupiedForRemaining, 3), 0);
  const inboundQuantity = currentDetail ? currentInboundQuantity : remainingQuantity;
  const unitPrice = toNumber(source.unitPrice ?? source.unit_price ?? currentDetail?.unitPrice ?? currentDetail?.unit_price, 2);
  return applyMaterialSnapshot(withDetailUiState({
    id: currentDetail?.id,
    orderId: source.orderId ?? source.order_id,
    orderNo: source.orderNo ?? source.order_no,
    orderDetailId: source.id,
    supplierDeliveryId: currentDetail?.supplierDeliveryId ?? currentDetail?.supplier_delivery_id,
    supplierDeliveryDetailId: currentDetail?.supplierDeliveryDetailId ?? currentDetail?.supplier_delivery_detail_id,
    deliveryNo: currentDetail?.deliveryNo ?? currentDetail?.delivery_no,
    bomId: source.bomId ?? source.bom_id ?? currentDetail?.bomId ?? currentDetail?.bom_id,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    materialMark: source.materialMark ?? source.material_mark,
    specification: source.specification,
    unit: source.unit,
    moldId: source.moldId ?? source.mold_id ?? currentDetail?.moldId ?? currentDetail?.mold_id,
    moldNo: source.moldNo ?? source.mold_no ?? currentDetail?.moldNo ?? currentDetail?.mold_no,
    partId: source.partId ?? source.part_id ?? currentDetail?.partId ?? currentDetail?.part_id,
    partName: source.partName ?? source.part_name ?? currentDetail?.partName ?? currentDetail?.part_name,
    orderQuantity,
    receivedQuantity,
    occupiedQuantity,
    remainingQuantity,
    inboundQuantity,
    assignedQuantity: toNumber(currentDetail?.assignedQuantity ?? currentDetail?.assigned_quantity, 3),
    unassignedQuantity: toNumber(currentDetail?.unassignedQuantity ?? currentDetail?.unassigned_quantity, 3),
    assignmentStatus: currentDetail?.assignmentStatus ?? currentDetail?.assignment_status,
    assignmentStatusLabel: currentDetail?.assignmentStatusLabel ?? currentDetail?.assignment_status_label,
    unitPrice,
    totalPrice: toNumber(currentDetail?.totalPrice ?? currentDetail?.total_price ?? inboundQuantity * unitPrice, 2),
    remark: currentDetail?.remark ?? source.remark
  }), source);
}

function normalizeSupplierDeliveryDetail(source = {}, currentDetail = undefined) {
  const deliveryQuantity = toNumber(source.deliveryQty ?? source.delivery_qty, 3);
  const arrivalConfirmedQuantity = toNumber(source.arrivalConfirmedQty ?? source.arrival_confirmed_qty, 3);
  const arrivalExceptionQuantity = toNumber(source.arrivalExceptionQty ?? source.arrival_exception_qty, 3);
  const receivedQuantity = toNumber(source.receivedQty ?? source.received_qty, 3);
  const returnQuantity = toNumber(source.returnQty ?? source.return_qty, 3);
  const currentInboundQuantity = toNumber(currentDetail?.inboundQuantity ?? currentDetail?.inbound_quantity, 3);
  const occupiedForRemaining = Math.max(
    toNumber(receivedQuantity + returnQuantity - (currentDetail && !isReadOnly.value ? currentInboundQuantity : 0), 3),
    0
  );
  const remainingQuantity = Math.max(
    toNumber(source.pendingInboundQty ?? source.pending_inbound_qty ?? deliveryQuantity - occupiedForRemaining - arrivalExceptionQuantity, 3),
    0
  );
  const inboundQuantity = currentDetail ? currentInboundQuantity : remainingQuantity;
  return applyMaterialSnapshot(withDetailUiState({
    id: currentDetail?.id,
    orderId: source.purchaseOrderId ?? source.purchase_order_id,
    orderNo: source.purchaseOrderNo ?? source.purchase_order_no,
    orderDetailId: source.purchaseOrderDetailId ?? source.purchase_order_detail_id,
    supplierDeliveryId: source.deliveryId ?? source.delivery_id,
    supplierDeliveryDetailId: source.id,
    deliveryNo: source.deliveryNo ?? source.delivery_no,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    materialMark: source.materialMark ?? source.material_mark,
    specification: source.specification,
    unit: source.unit,
    moldNo: source.moldNo ?? source.mold_no ?? currentDetail?.moldNo ?? currentDetail?.mold_no,
    partName: source.partName ?? source.part_name ?? currentDetail?.partName ?? currentDetail?.part_name,
    orderQuantity: deliveryQuantity,
    arrivalConfirmedQuantity,
    arrivalExceptionQuantity,
    receivedQuantity,
    occupiedQuantity: toNumber(receivedQuantity + returnQuantity, 3),
    remainingQuantity,
    inboundQuantity,
    assignedQuantity: toNumber(currentDetail?.assignedQuantity ?? currentDetail?.assigned_quantity, 3),
    unassignedQuantity: toNumber(currentDetail?.unassignedQuantity ?? currentDetail?.unassigned_quantity, 3),
    assignmentStatus: currentDetail?.assignmentStatus ?? currentDetail?.assignment_status,
    assignmentStatusLabel: currentDetail?.assignmentStatusLabel ?? currentDetail?.assignment_status_label,
    unitPrice: toNumber(currentDetail?.unitPrice ?? currentDetail?.unit_price, 2),
    totalPrice: toNumber(
      currentDetail?.totalPrice ?? currentDetail?.total_price ?? inboundQuantity * toNumber(currentDetail?.unitPrice ?? currentDetail?.unit_price, 2),
      2
    ),
    remark: currentDetail?.remark ?? source.remark
  }), source);
}

function calculateRowTotal(row) {
  const maxQuantity = Number(row.remainingQuantity ?? row.orderQuantity ?? 0);
  if (isOrderLinkedDetail(row) && Number(row.inboundQuantity || 0) > maxQuantity) {
    row.inboundQuantity = maxQuantity;
    ElMessage.warning(`物料${row.materialName || row.materialNo}的入库数量不能超过剩余可入库数量`);
  }
  row.inboundQuantity = toNumber(row.inboundQuantity, 3);
  row.unitPrice = toNumber(row.unitPrice, 2);
  row.totalPrice = toNumber(row.inboundQuantity * row.unitPrice, 2);
  calculateTotal();
}

function calculateTotal() {
  let totalQuantity = 0;
  let totalAmount = 0;
  detailList.value.forEach(row => {
    totalQuantity += Number(row.inboundQuantity || 0);
    totalAmount += Number(row.totalPrice || 0);
  });
  form.value.totalQuantity = toNumber(totalQuantity, 3);
  form.value.totalAmount = toNumber(totalAmount, 2);
}

function startCellEdit(row, field) {
  finalizeAllDetailEdits();
  if (!row) {
    return;
  }
  row._editingField = field;
  row[getDraftKey(field)] = row[field] ?? (field === "remark" ? "" : 0);
  nextTick(() => {
    const input = document.querySelector(".material-inbound-dialog .editable-cell-input input");
    input?.focus();
    input?.select();
  });
}

function confirmCellEdit(row, field) {
  if (!row || row._editingField !== field) {
    return;
  }
  if (field === "inboundQuantity") {
    row.inboundQuantity = parseCellNumber(row._inboundQuantityDraft, 3);
    row._inboundQuantityDraft = row.inboundQuantity;
    calculateRowTotal(row);
  } else if (field === "unitPrice") {
    row.unitPrice = parseCellNumber(row._unitPriceDraft, 2);
    row._unitPriceDraft = row.unitPrice;
    calculateRowTotal(row);
  } else if (field === "remark") {
    row.remark = row._remarkDraft?.trim() || undefined;
    row._remarkDraft = row.remark ?? "";
  }
  row._editingField = undefined;
}

function cancelCellEdit(row, field) {
  if (!row || row._editingField !== field) {
    return;
  }
  if (field === "inboundQuantity") {
    row._inboundQuantityDraft = row.inboundQuantity ?? 0;
  } else if (field === "unitPrice") {
    row._unitPriceDraft = row.unitPrice ?? 0;
  } else if (field === "remark") {
    row._remarkDraft = row.remark ?? "";
  }
  row._editingField = undefined;
}

function finalizeAllDetailEdits() {
  detailList.value.forEach(row => {
    if (row?._editingField) {
      confirmCellEdit(row, row._editingField);
    }
  });
}

function syncOtherInboundMode(showMessage = false) {
  if (!isOtherInboundType.value) {
    return;
  }
  const hasOrderRelation = Boolean(form.value.orderId) || detailList.value.some(item => isOrderLinkedDetail(item));
  form.value.orderId = undefined;
  form.value.orderNo = undefined;
  if (hasOrderRelation) {
    detailList.value = keepManualDetails(detailList.value);
    calculateTotal();
    if (showMessage) {
      ElMessage.info("其他入库不关联采购订单/BOM，请手工填写入库明细");
    }
  }
}

async function loadOrderDetailList(orderId, currentDetails = [], showTips = true) {
  const manualDetails = keepManualDetails(currentDetails);
  const orderLinkedDetails = currentDetails
    .filter(item => isOrderLinkedDetail(item))
    .map(item => normalizeInboundDetail(item));
  const orderLinkedDetailMap = new Map(
    orderLinkedDetails.map(item => [Number(item.orderDetailId), item])
  );
  if (!orderId) {
    detailList.value = [...orderLinkedDetailMap.values(), ...manualDetails];
    calculateTotal();
    return;
  }
  const selectedOrder = getPurchaseOrderById(orderId);
  const response = await getPurchaseOrderDetailList(orderId);
  const mappedDetails = (response.data || [])
    .map(item =>
      normalizePurchaseOrderDetail(
        {
          ...item,
          orderId: item.orderId ?? item.order_id ?? orderId,
          orderNo: item.orderNo ?? item.order_no ?? selectedOrder?.orderNo
        },
        orderLinkedDetailMap.get(Number(item.id))
      )
    )
    .filter(item => item.remainingQuantity > 0 || item.inboundQuantity > 0);
  mappedDetails.forEach(item => {
    orderLinkedDetailMap.set(Number(item.orderDetailId), item);
  });
  detailList.value = [...orderLinkedDetailMap.values(), ...manualDetails];
  calculateTotal();
  if (!showTips) {
    return;
  }
  if (!mappedDetails.length && selectedOrder) {
    ElMessage.warning(`采购订单 ${selectedOrder.orderNo || selectedOrder.id} 暂无可入库明细`);
  } else if (mappedDetails.length) {
    ElMessage.success(`已追加 ${mappedDetails.length} 条订单明细`);
  }
  if (!mappedDetails.length && !selectedOrder) {
    ElMessage.warning("该采购订单暂无可入库明细");
  }
}

async function loadSupplierOrderDetailList(partnerId, currentDetails = [], showTips = true) {
  const manualDetails = keepManualDetails(currentDetails);
  const supplierOrders = getPurchaseOrdersByPartnerId(partnerId);
  const orderLinkedDetails = currentDetails
    .filter(item => isOrderLinkedDetail(item))
    .filter(item => supplierOrders.some(order => Number(order.id) === Number(item.orderId)))
    .map(item => normalizeInboundDetail(item));
  const orderLinkedDetailMap = new Map(
    orderLinkedDetails.map(item => [Number(item.orderDetailId), item])
  );

  if (!partnerId) {
    form.value.orderId = undefined;
    form.value.orderNo = undefined;
    detailList.value = manualDetails;
    calculateTotal();
    return;
  }

  if (!supplierOrders.length) {
    form.value.orderId = undefined;
    form.value.orderNo = undefined;
    detailList.value = manualDetails;
    calculateTotal();
    if (showTips) {
      ElMessage.warning("该供应商暂无可入库采购订单");
    }
    return;
  }

  const detailResponses = await Promise.all(
    supplierOrders.map(order =>
      getPurchaseOrderDetailList(order.id).then(response => ({
        order,
        rows: response.data || []
      }))
    )
  );

  let mappedDetailCount = 0;
  const orderIdsWithDetails = new Set();
  detailResponses.forEach(({ order, rows }) => {
    (rows || [])
      .map(item =>
        normalizePurchaseOrderDetail(
          {
            ...item,
            orderId: item.orderId ?? item.order_id ?? order.id,
            orderNo: item.orderNo ?? item.order_no ?? order.orderNo
          },
          orderLinkedDetailMap.get(Number(item.id))
        )
      )
      .filter(item => item.remainingQuantity > 0 || item.inboundQuantity > 0)
      .forEach(item => {
        orderLinkedDetailMap.set(Number(item.orderDetailId), item);
        orderIdsWithDetails.add(Number(order.id));
        mappedDetailCount += 1;
      });
  });

  const ordersWithDetails = supplierOrders.filter(order => orderIdsWithDetails.has(Number(order.id)));
  form.value.orderId = ordersWithDetails.length === 1 ? ordersWithDetails[0].id : undefined;
  form.value.orderNo = ordersWithDetails.length === 1 ? ordersWithDetails[0].orderNo : undefined;
  detailList.value = [...orderLinkedDetailMap.values(), ...manualDetails];
  calculateTotal();

  if (!showTips) {
    return;
  }
  if (!mappedDetailCount) {
    ElMessage.warning("该供应商的采购订单暂无剩余可入库明细");
    return;
  }
  ElMessage.success(`已带出 ${ordersWithDetails.length} 张采购订单、${mappedDetailCount} 条可入库明细`);
}

async function loadSupplierDeliveryOptions(partnerId, currentDetails = [], showTips = true) {
  supplierDeliveryOptions.value = [];
  const manualDetails = keepManualDetails(currentDetails);
  form.value.deliveryId = undefined;
  form.value.deliveryNo = undefined;
  form.value.orderId = undefined;
  form.value.orderNo = undefined;
  detailList.value = manualDetails;
  calculateTotal();
  if (!partnerId) {
    return;
  }
  const response = await listPurchaseSupplierDelivery({
    pageNum: 1,
    pageSize: 1000,
    partnerId,
    excludePendingModify: true
  });
  supplierDeliveryOptions.value = (response.rows || [])
    .map(item => normalizeSupplierDelivery(item))
    .filter(item => ["pending_arrival_confirm", "partial_arrival_confirmed", "arrival_confirmed"].includes(String(item.arrivalStatus || "")) && Number(item.remainingQty || 0) > 0);
  if (showTips && !supplierDeliveryOptions.value.length) {
    ElMessage.warning("该供应商暂无待入库发货单");
  }
}

async function loadSupplierDeliveryDetailList(deliveryId, currentDetails = [], showTips = true) {
  const manualDetails = keepManualDetails(currentDetails);
  if (!deliveryId) {
    form.value.deliveryNo = undefined;
    form.value.orderId = undefined;
    form.value.orderNo = undefined;
    detailList.value = manualDetails;
    calculateTotal();
    return;
  }
  const delivery = supplierDeliveryOptions.value.find(item => Number(item.id) === Number(deliveryId));
  const response = await getPurchaseSupplierDelivery(deliveryId);
  const deliveryDetail = response.data || response || {};
  const rows = deliveryDetail.detailList || deliveryDetail.detail_list || [];
  const currentDetailMap = new Map(
    currentDetails
      .filter(item => isSupplierDeliveryLinkedDetail(item))
      .map(item => [Number(item.supplierDeliveryDetailId), normalizeInboundDetail(item)])
  );
  const mappedDetails = rows
    .map(item =>
      normalizeSupplierDeliveryDetail(
        {
          ...item,
          deliveryId,
          deliveryNo: item.deliveryNo ?? item.delivery_no ?? deliveryDetail.deliveryNo ?? deliveryDetail.delivery_no ?? delivery?.deliveryNo
        },
        currentDetailMap.get(Number(item.id))
      )
    )
    .filter(item => item.remainingQuantity > 0 || item.inboundQuantity > 0);
  detailList.value = [...mappedDetails, ...manualDetails];
  form.value.deliveryNo = deliveryDetail.deliveryNo ?? deliveryDetail.delivery_no ?? delivery?.deliveryNo;
  form.value.orderId = undefined;
  form.value.orderNo = deliveryDetail.purchaseOrderNo ?? deliveryDetail.purchase_order_no ?? delivery?.purchaseOrderNo;
  calculateTotal();
  if (!showTips) {
    return;
  }
  if (!mappedDetails.length) {
    ElMessage.warning("该发货单暂无待入库明细");
    return;
  }
  ElMessage.success(`已带出 ${mappedDetails.length} 条发货明细`);
}

async function loadProcessorDeliveryOptions(partnerId, currentDetails = [], showTips = true) {
  processorDeliveryOptions.value = [];
  const manualDetails = keepManualDetails(currentDetails);
  form.value.deliveryId = undefined;
  form.value.deliveryNo = undefined;
  form.value.orderId = undefined;
  form.value.orderNo = undefined;
  detailList.value = manualDetails;
  calculateTotal();
  if (!partnerId) {
    return;
  }
  const response = await listEntrustPendingInbound({ supplierId: partnerId });
  processorDeliveryOptions.value = (response.rows || [])
    .map(item => normalizeProcessorDelivery(item))
    .filter(item => Number(item.itemCount || 0) > 0 || Number(item.pendingInboundQty || 0) > 0);
  if (showTips && !processorDeliveryOptions.value.length) {
    ElMessage.warning("该加工商暂无可入库发货单");
  }
}

async function loadProcessorDeliveryDetailList(deliveryId, currentDetails = [], showTips = true) {
  const manualDetails = keepManualDetails(currentDetails);
  if (!deliveryId) {
    form.value.deliveryNo = undefined;
    form.value.orderId = undefined;
    form.value.orderNo = undefined;
    detailList.value = manualDetails;
    calculateTotal();
    return;
  }
  const delivery = processorDeliveryOptions.value.find(item => Number(item.id) === Number(deliveryId));
  const response = await getEntrustPendingInboundLines(deliveryId);
  const rows = response.rows || response.data || [];
  const currentDetailMap = new Map(
    currentDetails
      .filter(item => isProcessorDeliveryLinkedDetail(item))
      .map(item => [Number(item.processorDeliveryDetailId), normalizeInboundDetail(item)])
  );
  const mappedDetails = rows
    .map(item =>
      normalizeProcessorDeliveryDetail(
        {
          ...item,
          batchId: deliveryId,
          batchNo: item.batchNo ?? item.batch_no ?? delivery?.batchNo
        },
        currentDetailMap.get(Number(item.id)),
        delivery
      )
    )
    .filter(item => item.remainingQuantity > 0 || item.inboundQuantity > 0);
  detailList.value = [...mappedDetails, ...manualDetails];
  form.value.deliveryNo = delivery?.batchNo;
  form.value.orderId = undefined;
  form.value.orderNo = delivery?.batchNo;
  const inferredProcessorTarget = resolveProcessorTargetFromDetails(mappedDetails);
  if (inferredProcessorTarget) {
    form.value.processorInboundTarget = inferredProcessorTarget;
  } else if (delivery?.outsourceScope === "operation") {
    form.value.processorInboundTarget = "semi_finished";
  } else if (delivery?.outsourceScope === "part") {
    form.value.processorInboundTarget = "finished";
  }
  ensureDefaultWarehouse();
  calculateTotal();
  if (!showTips) {
    return;
  }
  if (!mappedDetails.length) {
    ElMessage.warning("该发货单暂无待入库明细");
    return;
  }
  ElMessage.success(`已带出 ${mappedDetails.length} 条加工商发货明细`);
}

async function getList() {
  loading.value = true;
  try {
    const response = await listMaterialInbound(queryParams.value);
    inboundList.value = (response.rows || []).map(item => normalizeInboundForm(item));
    total.value = response.total;
  } finally {
    loading.value = false;
  }
}

function escapePopupHtml(value) {
  return String(value ?? "-")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function resolveRealtimeMessage(payload = {}) {
  if (payload.message) {
    return payload.message;
  }
  const actionLabel = payload.actionLabel || "变更";
  const inboundNo = payload?.row?.inboundNo || "-";
  return `入库单 ${inboundNo} 已发生${actionLabel}，请刷新当前列表。`;
}

function resolveMiddleWarehouseHint(payload = {}) {
  const action = payload.action || "";
  if (action === "confirmed") {
    return "中间库箱提醒：这条入库单已确认入库，刷新后请继续关注后续流转。";
  }
  if (action === "deleted") {
    return "中间库箱提醒：这条入库单已删除，刷新后请确认对应跟踪是否仍需处理。";
  }
  return "中间库箱提醒：刷新后请留意对应物料的中间库箱处理状态。";
}

function buildRealtimePopupHtml(payload = {}) {
  const row = payload.row || {};
  const metaList = [
    ["入库单号", row.inboundNo],
    ["采购单号", row.orderNo],
    ["供应商", row.partnerName],
    ["状态", row.statusLabel],
    ["仓库", row.warehouse],
    ["变更时间", payload.changedAt || row.changedAt]
  ];
  const metaHtml = metaList
    .map(([label, value]) => {
      return `
        <div class="material-inbound-realtime-popup__meta-item">
          <span class="material-inbound-realtime-popup__meta-label">${escapePopupHtml(label)}</span>
          <strong class="material-inbound-realtime-popup__meta-value">${escapePopupHtml(value)}</strong>
        </div>
      `;
    })
    .join("");

  return `
    <div class="material-inbound-realtime-popup__content">
      <p class="material-inbound-realtime-popup__message">${escapePopupHtml(resolveRealtimeMessage(payload))}</p>
      <div class="material-inbound-realtime-popup__meta">${metaHtml}</div>
      <p class="material-inbound-realtime-popup__hint">${escapePopupHtml(resolveMiddleWarehouseHint(payload))}</p>
    </div>
  `;
}

async function showRealtimePopup(payload = {}) {
  const popupTitle = payload.title || "有一条物料入库提醒";
  await ElMessageBox.alert(buildRealtimePopupHtml(payload), popupTitle, {
    dangerouslyUseHTMLString: true,
    confirmButtonText: "刷新列表",
    customClass: realtimeDialogClass,
    closeOnClickModal: true,
    closeOnPressEscape: true
  }).catch(() => {});
  await getList();
}

function queueRealtimePopup(payload = {}) {
  materialInboundPopupChain = materialInboundPopupChain
    .catch(() => {})
    .then(() => showRealtimePopup(payload));
}

function buildMaterialInboundWsCandidates() {
  const token = getToken();
  if (!token) {
    console.warn("material inbound ws skipped: token not found");
    return [];
  }
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const hostname = window.location.hostname;
  const origin = `${protocol}//${window.location.host}`;
  const baseApi = String(import.meta.env.VITE_APP_BASE_API || "").replace(/\/$/, "");
  const tokenQuery = `token=${encodeURIComponent(token)}`;
  const isLocalAccess = ["localhost", "127.0.0.1"].includes(hostname);
  const isDevProxyApi = baseApi === "/dev-api";
  const candidates = [];
  const pushCandidate = (url) => {
    if (url && !candidates.includes(url)) {
      candidates.push(url);
    }
  };

  pushCandidate(`${origin}${baseApi}/material/inbound/ws?${tokenQuery}`);
  if (isDevProxyApi) {
    pushCandidate(`${origin}/material/inbound/ws?${tokenQuery}`);
    pushCandidate(`${protocol}//${hostname}:9099/material/inbound/ws?${tokenQuery}`);
  }
  if (isLocalAccess) {
    pushCandidate(`${protocol}//127.0.0.1:9099/material/inbound/ws?${tokenQuery}`);
  }

  console.log("material inbound ws candidates:", candidates);
  return candidates;
}

function clearMaterialInboundReconnectTimer() {
  if (materialInboundReconnectTimer) {
    window.clearTimeout(materialInboundReconnectTimer);
    materialInboundReconnectTimer = null;
  }
}

function clearMaterialInboundConnectTimeout() {
  if (materialInboundConnectTimeoutTimer) {
    window.clearTimeout(materialInboundConnectTimeoutTimer);
    materialInboundConnectTimeoutTimer = null;
  }
}

function scheduleMaterialInboundReconnect() {
  if (!shouldReconnectMaterialInbound) {
    return;
  }
  clearMaterialInboundReconnectTimer();
  const delay = Math.min(2000 + reconnectAttempt * 1000, 10000);
  materialInboundReconnectTimer = window.setTimeout(() => {
    connectMaterialInboundSocket();
  }, delay);
  reconnectAttempt += 1;
}

function closeMaterialInboundSocket() {
  clearMaterialInboundConnectTimeout();
  if (materialInboundSocket) {
    materialInboundSocket.close();
    materialInboundSocket = null;
  }
}

function handleMaterialInboundSocketMessage(event) {
  try {
    const payload = JSON.parse(event.data || "{}");
    console.log("material inbound ws message:", payload);
    if (payload.event === "connected") {
      reconnectAttempt = 0;
      return;
    }
    if (payload.event !== "material_inbound_changed") {
      return;
    }
    queueRealtimePopup(payload.data || {});
  } catch (error) {
    console.error("material inbound websocket parse failed:", error);
  }
}

function connectMaterialInboundSocket(candidateIndex = 0) {
  const candidates = buildMaterialInboundWsCandidates();
  if (!candidates.length) {
    console.warn("material inbound ws aborted: no candidates");
    return;
  }

  const wsUrl = candidates[candidateIndex];
  if (!wsUrl) {
    console.warn("material inbound ws candidate missing, scheduling reconnect");
    scheduleMaterialInboundReconnect();
    return;
  }

  clearMaterialInboundReconnectTimer();
  closeMaterialInboundSocket();

  console.log("material inbound ws connecting:", wsUrl);
  const socket = new WebSocket(wsUrl);
  materialInboundSocket = socket;
  materialInboundConnectTimeoutTimer = window.setTimeout(() => {
    if (materialInboundSocket !== socket) {
      return;
    }
    console.warn("material inbound ws connect timeout:", wsUrl);
    socket.close();
  }, 3000);

  socket.onopen = () => {
    if (materialInboundSocket !== socket) {
      return;
    }
    clearMaterialInboundConnectTimeout();
    console.log("material inbound ws connected:", wsUrl);
    reconnectAttempt = 0;
  };

  socket.onmessage = (event) => {
    if (materialInboundSocket !== socket) {
      return;
    }
    handleMaterialInboundSocketMessage(event);
  };

  socket.onerror = () => {
    if (materialInboundSocket === socket) {
      clearMaterialInboundConnectTimeout();
      console.error("material inbound ws error:", wsUrl);
      socket.close();
    }
  };

  socket.onclose = () => {
    if (materialInboundSocket !== socket) {
      return;
    }
    clearMaterialInboundConnectTimeout();
    console.warn("material inbound ws closed:", wsUrl);
    materialInboundSocket = null;
    if (candidateIndex + 1 < candidates.length) {
      console.log("material inbound ws fallback to next candidate");
      connectMaterialInboundSocket(candidateIndex + 1);
      return;
    }
    scheduleMaterialInboundReconnect();
  };
}

async function getPartnerOptions() {
  const [procureResponse, processorResponse] = await Promise.all([
    listProcureSupplier({ pageSize: 1000 }),
    listEntrustArrivalSuppliers(),
  ]);
  partnerOptions.value = procureResponse.rows || [];
  processorPartnerOptions.value = (processorResponse.data || []).map(item => ({
    id: item.id,
    name: item.name,
    partnerName: item.name,
  }));
}

async function getMaterialOptions() {
  const response = await listMaterial({ pageSize: 1000, status: "active" });
  materialOptions.value = (response.rows || []).map(item => normalizeMaterial(item));
}

async function getPurchaseOrderOptions() {
  const response = await listPurchaseOrder({ pageSize: 1000 });
  purchaseOrderOptions.value = (response.rows || [])
    .map(item => normalizePurchaseOrder(item))
    .filter(item => [1, 2, 3].includes(Number(item.status)));
}

async function getWarehouseOptions() {
  const response = await listWarehouse({ pageSize: 1000 });
  warehouseOptions.value = response.rows || [];
  ensureDefaultWarehouse();
}

async function loadInitialOptions() {
  const results = await Promise.allSettled([
    getPartnerOptions(),
    getMaterialOptions(),
    getPurchaseOrderOptions(),
    getWarehouseOptions()
  ]);
  results.forEach((result, index) => {
    if (result.status === "rejected") {
      const optionNames = ["partner", "material", "purchase order", "warehouse"];
      console.warn(`material inbound ${optionNames[index]} options failed to load:`, result.reason);
    }
  });
}

function getWarehouseKind(row = {}) {
  return row.warehouseKind ?? row.warehouse_kind;
}

function getWarehouseBusinessScope(row = {}) {
  return row.businessScope ?? row.business_scope;
}

function getWarehouseDefaultInventoryType(row = {}) {
  return row.defaultInventoryType ?? row.default_inventory_type;
}

function isWarehouseEnabled(row = {}) {
  return row.status === undefined || row.status === null || Number(row.status) === 1;
}

function isPhysicalWarehouse(row = {}) {
  return getWarehouseKind(row) !== "virtual";
}

function isPartWarehouse(row = {}) {
  const scope = getWarehouseBusinessScope(row);
  if (scope) {
    return ["part", "general"].includes(scope);
  }
  const legacyType = Number(row.warehouseType ?? row.warehouse_type);
  return [4, 5].includes(legacyType);
}

function getProcessorWarehouseOptions(inventoryType) {
  const enabledPartWarehouses = warehouseOptions.value.filter(item =>
    isWarehouseEnabled(item) &&
    isPhysicalWarehouse(item) &&
    isPartWarehouse(item) &&
    ["semi_finished", "finished"].includes(getWarehouseDefaultInventoryType(item))
  );
  const matchedWarehouses = enabledPartWarehouses.filter(item => getWarehouseDefaultInventoryType(item) === inventoryType);
  const candidates = matchedWarehouses.length ? matchedWarehouses : enabledPartWarehouses;
  return candidates.slice().sort((a, b) =>
    String(a.warehouseNo || a.warehouseName || "").localeCompare(String(b.warehouseNo || b.warehouseName || ""), "zh-Hans-CN")
  );
}

function isProcessorWarehouseName(warehouseName) {
  return getProcessorWarehouseOptions(processorTargetInventoryType.value)
    .some(item => item.warehouseName === warehouseName);
}

function ensureDefaultWarehouse() {
  if (form.value.warehouse) {
    return;
  }
  if (isProcessorEntryMode.value) {
    const defaultWarehouse = getProcessorWarehouseOptions(processorTargetInventoryType.value)[0];
    form.value.warehouse = defaultWarehouse?.warehouseName;
    return;
  }
  const defaultWarehouse = warehouseOptions.value.find(item => item.warehouseName === "物料库");
  form.value.warehouse = defaultWarehouse?.warehouseName || "物料库";
}

function addDetail() {
  detailList.value.push(createDefaultDetail());
}

function removeDetail(row) {
  const index = detailList.value.findIndex(item => item === row);
  if (index < 0) {
    return;
  }
  detailList.value.splice(index, 1);
  calculateTotal();
}

function handleMaterialChange(row, materialId) {
  const material = materialOptions.value.find(item => item.id === materialId);
  if (!row || isOrderLinkedDetail(row)) {
    return;
  }
  if (!material) {
    Object.assign(row, withDetailUiState({
      ...row,
      materialId: undefined,
      materialNo: undefined,
      materialName: undefined,
      materialMark: undefined,
      boardPartCode: undefined,
      boardPartName: undefined,
      moldId: undefined,
      moldNo: undefined,
      partId: undefined,
      partName: undefined,
      materialCategory: undefined,
      ownershipModeSnapshot: undefined,
      ownershipModeLabel: undefined,
      specification: undefined,
      unit: undefined,
      unitPrice: 0,
      totalPrice: 0
    }));
    calculateTotal();
    return;
  }
  Object.assign(row, applyMaterialSnapshot(withDetailUiState({
    ...row,
    materialId: material.id,
    materialNo: material.materialNo,
    materialName: material.boardPartName || material.partName || material.materialName,
    materialMark: material.materialMark,
    boardPartCode: material.boardPartCode,
    boardPartName: material.boardPartName,
    materialCategory: material.materialCategory,
    ownershipModeSnapshot: material.ownershipMode,
    ownershipModeLabel: material.ownershipModeLabel,
    specification: material.specification,
    unit: material.unit,
    moldId: material.moldId,
    moldNo: material.moldNo,
    partId: material.partId,
    partName: material.partName,
    unitPrice: toNumber(material.unitPrice, 2),
    totalPrice: toNumber((row.inboundQuantity || 0) * (material.unitPrice || 0), 2)
  }), material));
  calculateRowTotal(row);
}

async function handlePartnerChange(partnerId) {
  const partner = getPartnerById(partnerId);
  form.value.partnerName = partnerId ? getPartnerOptionLabel(partner) : undefined;
  if (isProcessorEntryMode.value) {
    const currentDetails = [...detailList.value];
    await loadProcessorDeliveryOptions(partnerId, currentDetails, true);
    ensureDefaultWarehouse();
    return;
  }
  if (!isPurchaseInboundType.value || !isSupplierEntryMode.value) {
    return;
  }
  const currentDetails = [...detailList.value];
  await loadSupplierDeliveryOptions(partnerId, currentDetails, true);
}

async function handleDeliveryChange(deliveryId) {
  if (isProcessorEntryMode.value) {
    const currentDetails = [...detailList.value];
    await loadProcessorDeliveryDetailList(deliveryId, currentDetails, true);
    return;
  }
  if (!isPurchaseInboundType.value || !isSupplierEntryMode.value) {
    return;
  }
  const currentDetails = [...detailList.value];
  await loadSupplierDeliveryDetailList(deliveryId, currentDetails, true);
}

async function handleOrderChange(orderId) {
  if (isOtherInboundType.value) {
    syncOtherInboundMode();
    return;
  }
  const currentDetails = [...detailList.value];
  const order = purchaseOrderOptions.value.find(item => item.id === orderId);
  if (!order) {
    form.value.orderNo = undefined;
    const supplierContext = resolveSupplierFromLinkedOrders(currentDetails);
    form.value.partnerId = supplierContext.partnerId ?? undefined;
    form.value.partnerName = supplierContext.partnerName ?? undefined;
    await loadOrderDetailList(undefined, currentDetails, true);
    return;
  }
  const supplierContext = resolveSupplierFromLinkedOrders(currentDetails);
  if (
    supplierContext.partnerIds.length > 0 &&
    Number(supplierContext.partnerIds[0]) !== Number(order.partnerId)
  ) {
    ElMessage.warning("同一入库申请单仅允许追加同一供应商的采购订单明细");
    form.value.orderId = undefined;
    form.value.orderNo = undefined;
    return;
  }
  form.value.orderNo = order.orderNo;
  form.value.partnerId = order.partnerId;
  form.value.partnerName = order.partnerName;
  await loadOrderDetailList(orderId, currentDetails, true);
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function getInboundRowStatus(row) {
  return Number(row?.status ?? -1);
}

function handleAdd() {
  reset("purchaseOrder");
  dialogMode.value = "edit";
  open.value = true;
  title.value = "新增入库确认";
}

function handleSupplierInboundAdd() {
  reset("supplier");
  dialogMode.value = "edit";
  open.value = true;
  title.value = "新增入库确认";
}

function resetDeliveryModifyForm() {
  deliveryModifyOptions.value = [];
  deliveryModifyDetailList.value = [];
  deliveryModifyForm.value = {
    partnerId: undefined,
    partnerName: undefined,
    deliveryId: undefined,
    deliveryNo: undefined,
    logisticsNo: undefined,
    expectedArrivalTime: undefined,
    changeReason: undefined,
  };
  proxy.resetForm("deliveryModifyRef");
}

async function handleDeliveryModifyAdd() {
  resetDeliveryModifyForm();
  deliveryModifyOpen.value = true;
}

async function handleDeliveryModifyPartnerChange(partnerId) {
  const partner = partnerOptions.value.find(item => Number(item.id) === Number(partnerId));
  deliveryModifyForm.value.partnerName = partner?.partnerName;
  deliveryModifyForm.value.deliveryId = undefined;
  deliveryModifyForm.value.deliveryNo = undefined;
  deliveryModifyDetailList.value = [];
  deliveryModifyOptions.value = [];
  if (!partnerId) {
    return;
  }
  const response = await listPurchaseSupplierDeliveryModifiable({
    pageNum: 1,
    pageSize: 1000,
    partnerId,
  });
  deliveryModifyOptions.value = (response.rows || []).map(item => normalizeSupplierDelivery(item));
  if (!deliveryModifyOptions.value.length) {
    ElMessage.warning("该供应商暂无可修改发货单");
  }
}

async function handleDeliveryModifyDeliveryChange(deliveryId) {
  deliveryModifyDetailList.value = [];
  if (!deliveryId) {
    deliveryModifyForm.value.deliveryNo = undefined;
    return;
  }
  const response = await getPurchaseSupplierDeliveryModifyPreview(deliveryId);
  const delivery = response.data || response || {};
  deliveryModifyForm.value.deliveryNo = delivery.deliveryNo ?? delivery.delivery_no;
  deliveryModifyForm.value.logisticsNo = delivery.logisticsNo ?? delivery.logistics_no;
  deliveryModifyForm.value.expectedArrivalTime = delivery.expectedArrivalTime ?? delivery.expected_arrival_time;
  deliveryModifyForm.value.originalLogisticsNo = deliveryModifyForm.value.logisticsNo;
  deliveryModifyForm.value.originalExpectedArrivalTime = deliveryModifyForm.value.expectedArrivalTime;
  deliveryModifyDetailList.value = (delivery.detailList || delivery.detail_list || []).map(item => normalizeDeliveryModifyDetail(item));
}

async function submitDeliveryModify() {
  try {
    await proxy.$refs.deliveryModifyRef.validate();
  } catch {
    return;
  }
  if (!deliveryModifyDetailList.value.length) {
    ElMessage.warning("该发货单缺少明细，不能提交");
    return;
  }
  const invalidDetail = deliveryModifyDetailList.value.find(item => Number(item.deliveryQty || 0) < 0);
  if (invalidDetail) {
    ElMessage.warning(`物料${invalidDetail.materialName || invalidDetail.materialNo || ""}的修改后数量不能小于 0`);
    return;
  }
  const hasChange = deliveryModifyDetailList.value.some(item =>
    toNumber(item.deliveryQty, 3) !== toNumber(item.originalQty, 3) || String(item.remark || "") !== String(item.originalRemark || "")
  );
  const hasHeaderChange =
    String(deliveryModifyForm.value.logisticsNo || "") !== String(deliveryModifyForm.value.originalLogisticsNo || "") ||
    String(deliveryModifyForm.value.expectedArrivalTime || "") !== String(deliveryModifyForm.value.originalExpectedArrivalTime || "");
  if (!hasChange && !hasHeaderChange) {
    ElMessage.warning("请至少修改一项发货单内容");
    return;
  }
  await ElMessageBox.confirm("提交后需要供应商确认，确认期间该发货单不能入库。是否提交？", "提示", { type: "warning" });
  deliveryModifySubmitting.value = true;
  try {
    await createPurchaseSupplierDeliveryModifyRequest(deliveryModifyForm.value.deliveryId, {
      logisticsNo: deliveryModifyForm.value.logisticsNo,
      expectedArrivalTime: deliveryModifyForm.value.expectedArrivalTime,
      changeReason: deliveryModifyForm.value.changeReason,
      detailList: deliveryModifyDetailList.value.map(item => ({
        id: item.id,
        deliveryQty: toNumber(item.deliveryQty, 3),
        remark: item.remark,
      })),
    });
    ElMessage.success("已提交发货单修改申请，等待供应商确认");
    deliveryModifyOpen.value = false;
  } finally {
    deliveryModifySubmitting.value = false;
  }
}

function handleProcessorInboundAdd() {
  reset("processor");
  dialogMode.value = "edit";
  open.value = true;
  title.value = "新增加工商入库";
  ensureDefaultWarehouse();
}

async function openInboundDialog(row, mode = "edit") {
  reset("purchaseOrder");
  const inboundId = row.id || ids.value;
  const currentStatus = getInboundRowStatus(row);
  dialogMode.value = mode === "view" ? "view" : currentStatus === 0 ? "edit" : "view";
  const response = await getMaterialInbound(inboundId);
  form.value = normalizeInboundForm(response.data || response);
  if (form.value.orderId && !purchaseOrderOptions.value.find(item => item.id === form.value.orderId)) {
    purchaseOrderOptions.value.unshift({
      id: form.value.orderId,
      orderNo: form.value.orderNo,
      partnerId: form.value.partnerId,
      partnerName: form.value.partnerName,
      status: 2
    });
  }
  const existingDetailList = (form.value.detailList || []).map(item => normalizeInboundDetail(item));
  const hasSupplierDeliveryLinkedDetail = existingDetailList.some(item => isSupplierDeliveryLinkedDetail(item));
  if (hasSupplierDeliveryLinkedDetail) {
    createEntryMode.value = "supplier";
    const selectedDeliveryId = form.value.deliveryId;
    const selectedDeliveryNo = form.value.deliveryNo;
    if (form.value.partnerId) {
      await loadSupplierDeliveryOptions(form.value.partnerId, existingDetailList, false);
    }
    form.value.deliveryId = selectedDeliveryId;
    form.value.deliveryNo = selectedDeliveryNo;
    if (selectedDeliveryId && !supplierDeliveryOptions.value.find(item => Number(item.id) === Number(selectedDeliveryId))) {
      const deliveryResponse = await getPurchaseSupplierDelivery(selectedDeliveryId);
      const deliveryData = deliveryResponse.data || deliveryResponse || {};
      supplierDeliveryOptions.value.unshift(normalizeSupplierDelivery(deliveryData));
    }
    if (selectedDeliveryId) {
      await loadSupplierDeliveryDetailList(selectedDeliveryId, existingDetailList, false);
    } else {
      detailList.value = existingDetailList;
      calculateTotal();
    }
  } else if (form.value.orderId) {
    await loadOrderDetailList(form.value.orderId, existingDetailList, false);
  } else {
    detailList.value = existingDetailList;
    calculateTotal();
  }
  syncOtherInboundMode();
  await refreshSupplierReturnSummary(inboundId);
  open.value = true;
  title.value = dialogMode.value === "view" ? "查看入库确认" : "修改入库确认";
}

async function handleUpdate(row) {
  const currentRow = row || inboundList.value.find(item => item.id === ids.value[0]);
  const inboundId = currentRow?.id || ids.value[0];
  if (!inboundId) {
    ElMessage.warning("请选择入库单");
    return;
  }
  await openInboundDialog(currentRow || { id: inboundId }, "edit");
}

async function handleView(row) {
  const currentRow = row || inboundList.value.find(item => item.id === ids.value[0]);
  const inboundId = currentRow?.id || ids.value[0];
  if (!inboundId) {
    ElMessage.warning("请选择入库单");
    return;
  }
  await openInboundDialog(currentRow || { id: inboundId }, "view");
}

async function handleRouteAutoOpen() {
  if (route.query.supplierEntry === "1") {
    const deliveryId = Number(route.query.deliveryId);
    if (deliveryId) {
      reset("supplier");
      dialogMode.value = "edit";
      open.value = true;
      title.value = "新增入库确认";
      const deliveryResponse = await getPurchaseSupplierDelivery(deliveryId);
      const deliveryData = deliveryResponse.data || deliveryResponse || {};
      form.value.partnerId = deliveryData.partnerId ?? deliveryData.partner_id;
      form.value.partnerName = deliveryData.partnerName ?? deliveryData.partner_name;
      await loadSupplierDeliveryOptions(form.value.partnerId, [], false);
      if (!supplierDeliveryOptions.value.find(item => Number(item.id) === deliveryId)) {
        supplierDeliveryOptions.value.unshift(normalizeSupplierDelivery(deliveryData));
      }
      form.value.deliveryId = deliveryId;
      await loadSupplierDeliveryDetailList(deliveryId, [], false);
      const nextSupplierQuery = { ...route.query };
      delete nextSupplierQuery.supplierEntry;
      delete nextSupplierQuery.deliveryId;
      delete nextSupplierQuery.t;
      await router.replace({
        path: route.path,
        query: nextSupplierQuery
      });
      return;
    }
  }
  if (route.query.autoOpen !== "1") {
    return;
  }
  const inboundId = Number(route.query.inboundId);
  if (!inboundId) {
    return;
  }
  await openInboundDialog({ id: inboundId }, "view");
  const nextQuery = { ...route.query };
  delete nextQuery.inboundId;
  delete nextQuery.autoOpen;
  await router.replace({
    path: route.path,
    query: nextQuery
  });
}

async function submitForm() {
  if (isReadOnly.value) {
    return;
  }
  finalizeAllDetailEdits();
  try {
    await proxy.$refs.inboundRef.validate();
  } catch {
    return;
  }

  if (!detailList.value.length) {
    ElMessage.warning("请至少添加一条入库明细");
    return;
  }

  const validDetails = detailList.value.filter(item => Number(item.inboundQuantity || 0) > 0);
  if (!validDetails.length) {
    ElMessage.warning("请至少填写一条大于0的入库数量");
    return;
  }
  const detailWithoutMaterial = validDetails.find(
    item => !item.materialId && !isOrderLinkedDetail(item) && !isSupplierDeliveryLinkedDetail(item) && !isProcessorDeliveryLinkedDetail(item)
  );
  if (detailWithoutMaterial) {
    ElMessage.warning("请先为入库明细选择物料");
    return;
  }
  const invalidDetail = validDetails.find(item => isOrderLinkedDetail(item) && Number(item.inboundQuantity || 0) > Number(item.remainingQuantity || item.orderQuantity || 0));
  if (invalidDetail) {
    ElMessage.warning(`物料${invalidDetail.materialName || invalidDetail.materialNo}的入库数量超过剩余可入库数量`);
    return;
  }
  const invalidProcessorDetail = validDetails.find(
    item => isProcessorDeliveryLinkedDetail(item) && Number(item.inboundQuantity || 0) > Number(item.remainingQuantity || item.orderQuantity || 0)
  );
  if (invalidProcessorDetail) {
    ElMessage.warning(`零件${invalidProcessorDetail.partName || invalidProcessorDetail.materialName || invalidProcessorDetail.materialNo}的入库数量超过发货单数量`);
    return;
  }

  const submittingAsProcessorInbound = isProcessorEntryMode.value;
  const submittingAsPurchaseInbound = Number(form.value.inboundType) === 1 && !submittingAsProcessorInbound;
  const submittingAsOtherInbound = Number(form.value.inboundType) === 3 && !submittingAsProcessorInbound;
  const linkedDetails = validDetails.filter(item => isOrderLinkedDetail(item));
  if (submittingAsPurchaseInbound && !linkedDetails.length) {
    ElMessage.warning("采购入库至少需要一条关联采购订单的明细");
    return;
  }
  if (submittingAsPurchaseInbound) {
    const manualDetail = validDetails.find(item => !isOrderLinkedDetail(item));
    if (manualDetail) {
      ElMessage.warning("采购入库明细必须关联采购订单来源");
      return;
    }
  }

  const supplierContext = resolveSupplierFromLinkedOrders(linkedDetails);
  if (submittingAsPurchaseInbound && supplierContext.partnerIds.length > 1) {
    ElMessage.warning("同一入库申请单仅允许同一供应商的采购订单明细");
    return;
  }

  const resolvedPartnerId = submittingAsPurchaseInbound
    ? (supplierContext.partnerId ?? form.value.partnerId)
    : form.value.partnerId;
  const resolvedPartnerName = submittingAsPurchaseInbound
    ? (supplierContext.partnerName ?? form.value.partnerName)
    : form.value.partnerName;
  if (!resolvedPartnerId) {
    ElMessage.warning("请先维护供应商信息");
    return;
  }

  const linkedOrderIds = supplierContext.linkedOrderIds || [];
  const primaryOrderId = submittingAsPurchaseInbound && linkedOrderIds.length === 1
    ? linkedOrderIds[0]
    : undefined;
  const primaryOrder = primaryOrderId ? getPurchaseOrderById(primaryOrderId) : undefined;
  const headerOrderId = submittingAsOtherInbound
    ? undefined
    : (submittingAsPurchaseInbound ? primaryOrderId : form.value.orderId);
  const headerOrderNo = submittingAsOtherInbound
    ? undefined
    : (submittingAsPurchaseInbound ? primaryOrder?.orderNo : form.value.orderNo);

  const payload = {
    ...form.value,
    inboundType: submittingAsProcessorInbound ? 3 : form.value.inboundType,
    processorInboundTarget: submittingAsProcessorInbound ? form.value.processorInboundTarget : undefined,
    orderId: headerOrderId,
    orderNo: headerOrderNo,
    partnerId: resolvedPartnerId,
    partnerName: resolvedPartnerName,
    detailList: validDetails.map(item => ({
      id: item.id,
      orderId: submittingAsOtherInbound ? undefined : item.orderId,
      orderNo: submittingAsOtherInbound ? undefined : item.orderNo,
      orderDetailId: submittingAsOtherInbound ? undefined : item.orderDetailId,
      supplierDeliveryId: submittingAsOtherInbound ? undefined : item.supplierDeliveryId,
      supplierDeliveryDetailId: submittingAsOtherInbound ? undefined : item.supplierDeliveryDetailId,
      processorDeliveryId: item.processorDeliveryId,
      processorDeliveryDetailId: item.processorDeliveryDetailId,
      outsourceOrderId: item.outsourceOrderId,
      outsourceScope: item.outsourceScope,
      isLastOperation: normalizeLastOperationFlag(item.isLastOperation),
      processId: item.processId,
      processName: item.processName,
      operationId: item.operationId,
      operationName: item.operationName,
      bomId: submittingAsOtherInbound ? undefined : item.bomId,
      materialRequirementId: item.materialRequirementId,
      materialId: item.materialId,
      materialNo: item.materialNo,
      materialName: item.materialName,
      materialMark: item.materialMark,
      materialCategory: item.materialCategory,
      ownershipModeSnapshot: item.ownershipModeSnapshot,
      scopeType: item.scopeType,
      sharedGroupCode: item.sharedGroupCode,
      boardPartCode: item.boardPartCode,
      boardPartName: item.boardPartName,
      inventoryIdentityKey: item.inventoryIdentityKey,
      specification: item.specification,
      unit: item.unit,
      length: item.length,
      width: item.width,
      height: item.height,
      weight: item.weight,
      orderQuantity: submittingAsOtherInbound ? undefined : item.orderQuantity,
      moldId: item.moldId,
      moldNo: item.moldNo,
      partId: item.partId,
      partName: item.partName,
      batchNo: item.batchNo,
      inboundQuantity: item.inboundQuantity,
      unitPrice: item.unitPrice,
      totalPrice: item.totalPrice,
      remark: item.remark
    }))
  };

  if (form.value.id !== undefined) {
    await updateMaterialInbound(payload);
    ElMessage.success("修改成功");
  } else {
    await addMaterialInbound(payload);
    ElMessage.success("新增成功");
  }
  open.value = false;
  getList();
}

function reset(entryMode = "purchaseOrder") {
  dialogMode.value = "edit";
  createEntryMode.value = entryMode;
  supplierDeliveryOptions.value = [];
  processorDeliveryOptions.value = [];
  form.value = {
    id: undefined,
    orderId: undefined,
    orderNo: undefined,
    deliveryId: undefined,
    deliveryNo: undefined,
    partnerId: undefined,
    partnerName: undefined,
    inboundType: entryMode === "processor" ? 3 : 1,
    processorInboundTarget: "finished",
    warehouse: entryMode === "processor" ? undefined : "物料库",
    inboundDate: undefined,
    inspectResult: 0,
    totalQuantity: 0,
    totalAmount: 0,
    remark: undefined
  };
  detailList.value = [];
  supplierReturnSummary.value = null;
  proxy.resetForm("inboundRef");
}

async function handleConfirm(row) {
  const currentRow = row || inboundList.value.find(item => item.id === ids.value[0]);
  const inboundId = currentRow?.id || ids.value[0];
  if (!inboundId) {
    ElMessage.warning("请选择入库单");
    return;
  }
  if (Number(currentRow?.status) !== 0) {
    ElMessage.warning("只有待入库状态的入库单才能确认");
    return;
  }
  if (Number(currentRow?.inspectResult) !== 1) {
    ElMessage.warning("请先将检验结果设置为合格，再确认入库");
    return;
  }
  await ElMessageBox.confirm(`是否确认入库单"${currentRow?.inboundNo || inboundId}"？`, "提示", {
    type: "warning"
  });
  await confirmMaterialInbound(inboundId);
  ElMessage.success("确认成功，若模具物料齐套会生成排产触发事件");
  getList();
}

async function handleDelete(row) {
  const inboundIds = row.id || ids.value;
  await ElMessageBox.confirm(`是否确认删除物料入库编号为"${inboundIds}"的数据项？`, "提示", {
    type: "warning"
  });
  await delMaterialInbound(inboundIds);
  ElMessage.success("删除成功");
  getList();
}

function cancel() {
  open.value = false;
  reset();
}

onMounted(async () => {
  const listPromise = getList().catch(error => {
    console.warn("material inbound list failed to load:", error);
  });
  await loadInitialOptions();
  await listPromise;
  await handleRouteAutoOpen().catch(error => {
    console.warn("material inbound route auto open failed:", error);
  });
  console.log("material inbound page mounted, starting websocket");
  connectMaterialInboundSocket();
});

onBeforeUnmount(() => {
  shouldReconnectMaterialInbound = false;
  clearMaterialInboundReconnectTimer();
  closeMaterialInboundSocket();
});

watch(
  () => form.value?.inboundType,
  (newValue, oldValue) => {
    if (Number(newValue) === 3) {
      syncOtherInboundMode(oldValue !== undefined && oldValue !== null && Number(oldValue) !== 3);
    }
  }
);

watch(
  () => form.value?.processorInboundTarget,
  () => {
    if (!isProcessorEntryMode.value) {
      return;
    }
    if (!isProcessorWarehouseName(form.value.warehouse)) {
      form.value.warehouse = undefined;
      ensureDefaultWarehouse();
    }
    proxy.$refs.inboundRef?.clearValidate?.(["warehouse"]);
  }
);

watch(
  () => `${route.query.t ?? ""}-${route.query.inboundId ?? ""}-${route.query.autoOpen ?? ""}`,
  async (newValue, oldValue) => {
    if (newValue === oldValue) {
      return;
    }
    await handleRouteAutoOpen();
  }
);
</script>

<style scoped>
.page-header-card {
  margin-bottom: 16px;
  padding: 20px 24px;
  border: 1px solid #e4e8f1;
  border-radius: 18px;
  background: #fff;
}

.page-header-card__eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #6b7280;
  text-transform: uppercase;
}

.page-header-card__title {
  margin: 10px 0 12px;
  font-size: 28px;
  line-height: 1.1;
  color: #111827;
}

.page-header-card__desc {
  margin: 0;
  max-width: 860px;
  color: #4b5563;
  line-height: 1.7;
}

.inbound-detail-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.inbound-detail-hint {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 20px;
}

.inbound-field-hint {
  margin-top: 6px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 18px;
}

.editable-cell {
  min-height: 30px;
  padding: 0 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: text;
}

.editable-cell.is-readonly {
  cursor: default;
}

.editable-cell-text {
  width: 100%;
  padding: 0 4px;
  line-height: 30px;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.editable-cell-input {
  width: 100%;
}

.editable-cell-input :deep(.el-input__wrapper) {
  padding: 0 8px;
}

.editable-cell-input :deep(.el-input__inner) {
  text-align: center;
}

.editable-cell-remark {
  justify-content: flex-start;
}

.editable-cell-text-left {
  text-align: left;
}

.supplier-return-cell {
  display: grid;
  gap: 3px;
  line-height: 18px;
  color: #374151;
}

.supplier-return-records {
  margin-top: 12px;
}

.supplier-return-records__title {
  margin-bottom: 8px;
  font-weight: 600;
  color: #111827;
}

:deep(.material-inbound-realtime-popup) {
  width: min(640px, calc(100vw - 32px));
  border-radius: 18px;
}

:deep(.material-inbound-realtime-popup .el-message-box__header) {
  padding: 20px 20px 8px;
}

:deep(.material-inbound-realtime-popup .el-message-box__content) {
  padding: 0 20px 8px;
}

:deep(.material-inbound-realtime-popup .el-message-box__message) {
  width: 100%;
}

:deep(.material-inbound-realtime-popup .el-message-box__btns) {
  padding: 0 20px 20px;
}

:deep(.material-inbound-realtime-popup__content) {
  display: grid;
  gap: 14px;
}

:deep(.material-inbound-realtime-popup__message) {
  margin: 0;
  font-size: 14px;
  line-height: 1.75;
  color: #1f2937;
}

:deep(.material-inbound-realtime-popup__meta) {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

:deep(.material-inbound-realtime-popup__meta-item) {
  padding: 10px 12px;
  border: 1px solid #e5eaf3;
  border-radius: 12px;
  background: #f8fbff;
}

:deep(.material-inbound-realtime-popup__meta-label) {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: #64748b;
}

:deep(.material-inbound-realtime-popup__meta-value) {
  display: block;
  font-size: 14px;
  color: #111827;
  word-break: break-all;
}

:deep(.material-inbound-realtime-popup__hint) {
  margin: 0;
  padding: 10px 12px;
  border-radius: 12px;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 13px;
  line-height: 1.7;
}

@media (max-width: 640px) {
  :deep(.material-inbound-realtime-popup__meta) {
    grid-template-columns: 1fr;
  }
}
</style>
