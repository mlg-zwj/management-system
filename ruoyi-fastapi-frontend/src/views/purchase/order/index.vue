<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="订单号" prop="orderNo">
        <el-input v-model="queryParams.orderNo" placeholder="请输入订单号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable style="width: 200px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待确认" :value="0" />
          <el-option label="已确认" :value="1" />
          <el-option label="部分入库" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:order:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['purchase:order:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Select" :disabled="single" @click="handleConfirm" v-hasPermi="['purchase:order:edit']">确认</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="deleteDisabled" @click="handleDelete" v-hasPermi="['purchase:order:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="orderList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="订单号" align="center" prop="orderNo" width="170" />
      <el-table-column label="合同号" align="center" prop="contractNo" width="150" show-overflow-tooltip />
      <el-table-column label="项目号" align="center" prop="projectNo" width="150" show-overflow-tooltip />
      <el-table-column label="模具号" align="center" prop="moldNo" width="150" show-overflow-tooltip />
      <el-table-column label="供应商" align="center" prop="partnerName" min-width="180" show-overflow-tooltip />
      <el-table-column label="收货方式" align="center" prop="receiveMode" width="130">
        <template #default="scope">
          <el-tag v-if="scope.row.receiveMode === 'direct_to_outsource'" type="warning">直送委外</el-tag>
          <el-tag v-else>本公司仓库</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="收货方" align="center" prop="receivePartyName" min-width="160" show-overflow-tooltip>
        <template #default="scope">{{ scope.row.receivePartyName || "本公司" }}</template>
      </el-table-column>
      <el-table-column label="供应商接单" align="center" prop="supplierConfirmStatus" width="120">
        <template #default="scope">
          <el-tag v-if="scope.row.supplierConfirmStatus === 1" type="success">已接单</el-tag>
          <el-tag v-else-if="scope.row.supplierConfirmStatus === 2" type="danger">已拒绝</el-tag>
          <el-tag v-else type="warning">待接单</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="执行阶段" align="center" prop="currentStageLabel" width="120">
        <template #default="scope">
          <el-tag :type="executionStageTagType(scope.row.currentStageCode)">{{ scope.row.currentStageLabel || "-" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="执行数量" align="center" min-width="220">
        <template #default="scope">
          <div class="execution-quantity">
            <span>订 {{ formatQuantity(scope.row.orderedQuantity) }}</span>
            <span>发 {{ formatQuantity(scope.row.deliveryQuantity) }}</span>
            <span>到 {{ formatQuantity(scope.row.arrivalConfirmedQuantity) }}</span>
            <span>入 {{ formatQuantity(scope.row.inboundQuantity) }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="订单金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="预计到货" align="center" prop="expectedDate" width="120">
        <template #default="scope"><span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span></template>
      </el-table-column>
      <el-table-column label="交期变化" align="center" width="150">
        <template #default="scope">
          <el-tag v-if="Number(scope.row.delayFlag || 0) === 1" type="danger">
            延期至 {{ parseTime(scope.row.latestExpectedDate, "{m}-{d}") || "--" }}
          </el-tag>
          <span v-else>{{ scope.row.latestExpectedDate ? parseTime(scope.row.latestExpectedDate, "{y}-{m}-{d}") : "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待确认</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">已确认</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="info">部分入库</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="采购员" align="center" prop="buyerName" width="100" />
      <el-table-column label="联系方式" align="center" prop="buyerPhone" width="140" />
      <el-table-column label="操作" align="center" width="240" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip v-if="scope.row.status === 0" content="确认" placement="top">
            <el-button link type="primary" icon="Select" @click="handleConfirm(scope.row)" v-hasPermi="['purchase:order:edit']" />
          </el-tooltip>
          <el-tooltip v-if="canHandleRejectTransfer(scope.row)" content="处理拒单" placement="top">
            <el-button link type="danger" icon="Switch" @click="openRejectTransfer(scope.row)" v-hasPermi="['purchase:order:edit']" />
          </el-tooltip>
          <el-tooltip v-if="canTrackExecution(scope.row)" content="执行跟进" placement="top">
            <el-button link type="primary" icon="Right" @click="openExecution(scope.row)" v-hasPermi="['purchase:order:list']" />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:order:edit']" />
          </el-tooltip>
          <el-tooltip v-if="canDeleteOrder(scope.row)" content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:order:remove']" />
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="处理供应商拒单" v-model="rejectTransferOpen" width="900px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="原订单">{{ rejectTransferForm.sourceOrderNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="拒单供应商">{{ rejectTransferForm.rejectedSupplierName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="拒单原因">{{ rejectTransferForm.rejectReason || "-" }}</el-descriptions-item>
        <el-descriptions-item label="推荐供应商">{{ rejectTransferForm.recommendedSupplierName || "无可用备选" }}</el-descriptions-item>
      </el-descriptions>
      <el-table :data="rejectTransferForm.details || []" border style="margin-top: 16px">
        <el-table-column label="物料编码" prop="materialNo" width="140" />
        <el-table-column label="物料名称" prop="materialName" min-width="160" />
        <el-table-column label="规格" prop="specification" min-width="160" />
        <el-table-column label="数量" prop="transferQuantity" width="100" />
      </el-table>
      <el-form label-width="110px" style="margin-top: 16px">
        <el-form-item label="转单供应商">
          <el-select v-model="rejectTransferSubmit.supplierId" filterable style="width: 100%">
            <el-option
              v-for="item in rejectTransferForm.candidates || []"
              :key="item.supplierId"
              :label="`${item.rankNo || '-'} / ${item.supplierName}`"
              :value="item.supplierId"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="rejectTransferSubmit.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :disabled="!rejectTransferSubmit.supplierId" @click="submitRejectTransfer">确认转单</el-button>
        <el-button @click="rejectTransferOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog :title="title" v-model="open" width="1320px" top="5vh" class="purchase-order-dialog" append-to-body>
      <el-form ref="orderRef" :model="form" :rules="rules" label-width="96px" class="purchase-order-form">
        <section class="purchase-order-section">
          <div class="purchase-order-section-header">
            <div>
              <div class="purchase-order-section-title">基础信息</div>
              <div class="purchase-order-section-desc">手工新增时：合同必填、模具必填、项目可空；标准采购订单应由拆单分组与采购决策结果生成。</div>
            </div>
          </div>

          <el-row :gutter="16" class="purchase-order-grid">
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="订单号" prop="orderNo">
                <el-input v-model="form.orderNo" placeholder="请输入订单号" />
              </el-form-item>
            </el-col>
            <el-col v-if="form.requestNo" :xs="24" :sm="12" :lg="8">
              <el-form-item label="申请单号">
                <el-input v-model="form.requestNo" disabled>
                  <template #prepend><el-link type="primary" href="/purchase/request" target="_blank">查看申请</el-link></template>
                </el-input>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="合同" prop="contractId">
                <el-select v-model="form.contractId" placeholder="请选择合同" filterable clearable style="width: 100%" :disabled="isRequestBasedOrder" @change="handleContractChange">
                  <el-option v-for="item in contractOptions" :key="item.id" :label="contractOptionLabel(item)" :value="item.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="项目" prop="projectId">
                <el-select v-model="form.projectId" placeholder="无项目可留空" filterable clearable style="width: 100%" :disabled="isRequestBasedOrder || !form.contractId" @change="handleProjectChange">
                  <el-option v-for="item in projectOptions" :key="item.id" :label="projectOptionLabel(item)" :value="item.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="模具" prop="moldId">
                <el-select v-model="form.moldId" placeholder="请选择模具" filterable clearable style="width: 100%" :disabled="isRequestBasedOrder || !form.contractId" @change="handleMoldChange">
                  <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="供应商" prop="partnerId">
                <el-select v-model="form.partnerId" placeholder="请选择供应商" filterable style="width: 100%" @change="handlePartnerChange">
                  <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="收货方式" prop="receiveMode">
                <el-select v-model="form.receiveMode" placeholder="请选择收货方式" style="width: 100%" @change="handleReceiveModeChange">
                  <el-option label="本公司仓库" value="company_warehouse" />
                  <el-option label="直送委外加工商" value="direct_to_outsource" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col v-if="form.receiveMode === 'direct_to_outsource'" :xs="24" :sm="12" :lg="8">
              <el-form-item label="委外加工商" prop="receivePartyId">
                <el-select v-model="form.receivePartyId" placeholder="请选择委外加工商" filterable style="width: 100%" @change="handleReceivePartyChange">
                  <el-option v-for="item in outsourcerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8"><el-form-item label="联系人" prop="contactPerson"><el-input v-model="form.contactPerson" placeholder="请输入联系人" /></el-form-item></el-col>
            <el-col :xs="24" :sm="12" :lg="8"><el-form-item label="联系电话" prop="contactPhone"><el-input v-model="form.contactPhone" placeholder="请输入联系电话" /></el-form-item></el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="采购部门" prop="buyerDeptId">
                <el-tree-select v-model="form.buyerDeptId" :data="buyerDeptOptions" :props="{ value: 'id', label: 'label', children: 'children' }" value-key="id" placeholder="请选择采购部门" clearable check-strictly @change="handleBuyerDeptChange" />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="采购员" prop="buyerId">
                <el-select v-model="form.buyerId" placeholder="请先选择采购部门" style="width: 100%" clearable filterable :disabled="!form.buyerDeptId" @change="handleBuyerChange">
                  <el-option v-for="item in buyerOptions" :key="item.userId" :label="formatBuyerOptionLabel(item)" :value="item.userId" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8"><el-form-item label="联系方式" prop="buyerPhone"><el-input v-model="form.buyerPhone" disabled /></el-form-item></el-col>
            <el-col :xs="24" :sm="12" :lg="8"><el-form-item label="下单日期" prop="orderDate"><el-date-picker v-model="form.orderDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable :disabled-date="disabledOrderDate" /></el-form-item></el-col>
            <el-col :xs="24" :sm="12" :lg="8"><el-form-item label="预计到货" prop="expectedDate"><el-date-picker v-model="form.expectedDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable :disabled-date="disabledExpectedDate" /></el-form-item></el-col>
            <el-col :xs="24" :sm="12" :lg="8"><el-form-item label="订单金额" prop="totalAmount"><el-input-number v-model="form.totalAmount" :precision="2" :min="0" style="width: 100%" /></el-form-item></el-col>
          </el-row>
        </section>

        <section class="purchase-order-section">
          <div class="purchase-order-section-header">
            <div>
              <div class="purchase-order-section-title">备注说明</div>
              <div class="purchase-order-section-desc">记录交期要求、采购说明或其他补充信息。</div>
            </div>
          </div>
          <el-form-item label="备注" prop="remark" class="purchase-order-remark-item">
            <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
          </el-form-item>
        </section>

        <section class="purchase-order-section">
          <div class="purchase-order-section-header">
            <div>
              <div class="purchase-order-section-title">采购明细</div>
              <div class="purchase-order-section-desc">手工下单的明细会自动继承订单头部选择的模具。</div>
            </div>
            <el-button type="primary" link icon="Plus" @click="addDetail">添加明细</el-button>
          </div>
          <el-table :data="detailList" border class="purchase-order-detail-table" max-height="400">
            <el-table-column type="index" label="序号" width="60" align="center" />
            <el-table-column label="物料" align="center" min-width="180">
              <template #default="scope">
                <el-select v-model="scope.row.materialId" placeholder="请选择物料" filterable clearable style="width: 100%" @change="handleMaterialChange(scope.$index, scope.row.materialId)">
                  <el-option v-for="item in materialOptions" :key="item.id" :label="item.materialName" :value="item.id" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="物料编号" align="center" prop="materialNo" width="130" />
            <el-table-column label="申请单号" align="center" prop="requestNo" width="160" show-overflow-tooltip />
            <el-table-column label="规格型号" align="center" prop="specification" width="150" show-overflow-tooltip />
            <el-table-column label="单位" align="center" prop="unit" width="80" />
            <el-table-column label="数量" align="center" width="130">
              <template #default="scope"><el-input-number v-model="scope.row.quantity" :precision="3" :min="0" style="width: 100%" @change="calculateRowTotal(scope.$index)" /></template>
            </el-table-column>
            <el-table-column label="供应商完成度" align="center" prop="supplierProgressPercent" width="120">
              <template #default="scope">{{ Number(scope.row.supplierProgressPercent || 0) }}%</template>
            </el-table-column>
            <el-table-column label="供应商预计完成" align="center" prop="supplierEstFinishTime" width="150">
              <template #default="scope">{{ parseTime(scope.row.supplierEstFinishTime, "{y}-{m}-{d}") || "-" }}</template>
            </el-table-column>
            <el-table-column label="最新预计到货" align="center" prop="latestExpectedDate" width="150">
              <template #default="scope">{{ parseTime(scope.row.latestExpectedDate, "{y}-{m}-{d}") || "-" }}</template>
            </el-table-column>
            <el-table-column label="是否延期" align="center" prop="delayFlag" width="100">
              <template #default="scope">
                <el-tag v-if="Number(scope.row.delayFlag || 0) === 1" type="danger">延期</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="延期原因" align="center" prop="delayReason" min-width="160" show-overflow-tooltip />
            <el-table-column label="单价" align="center" width="130">
              <template #default="scope"><el-input-number v-model="scope.row.unitPrice" :precision="2" :min="0" style="width: 100%" @change="calculateRowTotal(scope.$index)" /></template>
            </el-table-column>
            <el-table-column label="总价" align="center" prop="totalPrice" width="120" />
            <el-table-column label="备注" align="center" min-width="160">
              <template #default="scope"><el-input v-model="scope.row.remark" placeholder="请输入备注" /></template>
            </el-table-column>
            <el-table-column label="操作" align="center" width="80">
              <template #default="scope"><el-button type="danger" link icon="Delete" @click="removeDetail(scope.$index)" /></template>
            </el-table-column>
          </el-table>
        </section>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseOrder">
import { computed, getCurrentInstance, onMounted, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { getInfo } from "@/api/login";
import { listContract } from "@/api/system/contract";
import { getMold, listMold } from "@/api/system/mold";
import { listPartner } from "@/api/system/partner";
import { getProject, listProject } from "@/api/system/project";
import { deptTreeSelect, getUser, listUser } from "@/api/system/user";
import { listMaterial } from "@/api/master/material";
import { addPurchaseOrder, confirmPurchaseOrder, delPurchaseOrder, getPurchaseOrder, getPurchaseOrderDetailList, listPurchaseOrder, updatePurchaseOrder } from "@/api/purchase/order";
import { confirmRejectTransfer, getRejectTransferTask, listRejectTransferTask } from "@/api/purchase/rejectTransfer";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const orderList = ref([]);
const contractOptions = ref([]);
const projectOptions = ref([]);
const moldOptions = ref([]);
const partnerOptions = ref([]);
const outsourcerOptions = ref([]);
const materialOptions = ref([]);
const buyerDeptOptions = ref([]);
const buyerOptions = ref([]);
const detailList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const deleteDisabled = ref(true);
const total = ref(0);
const title = ref("");
const currentBuyer = ref({});
const rejectTransferOpen = ref(false);
const rejectTransferForm = ref({});
const rejectTransferSubmit = ref({ supplierId: undefined, remark: undefined });

const data = reactive({
  form: {},
  queryParams: { pageNum: 1, pageSize: 10, orderNo: undefined, partnerId: undefined, requestId: undefined, status: undefined },
  rules: {
    orderNo: [{ required: true, message: "订单号不能为空", trigger: "blur" }],
    contractId: [{ validator: (_r, v, cb) => { if (!form.value.requestId && !v) return cb(new Error("请选择合同")); cb(); }, trigger: "change" }],
    moldId: [{ validator: (_r, v, cb) => { if (!form.value.requestId && !v) return cb(new Error("请选择模具")); cb(); }, trigger: "change" }],
    partnerId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
    receivePartyId: [{
      validator: (_r, value, cb) => {
        if (form.value.receiveMode === "direct_to_outsource" && !value) return cb(new Error("请选择委外加工商"));
        cb();
      },
      trigger: "change"
    }],
    buyerId: [{ required: true, message: "采购员不能为空", trigger: "change" }],
    expectedDate: [{
      validator: (_r, value, cb) => {
        const orderDate = parseDateValue(form.value.orderDate);
        const expectedDate = parseDateValue(value);
        if (orderDate && expectedDate && expectedDate.getTime() < orderDate.getTime()) return cb(new Error("预计到货日期不能早于下单日期"));
        cb();
      },
      trigger: "change"
    }]
  }
});

const { queryParams, form, rules } = toRefs(data);
const isRequestBasedOrder = computed(() => Boolean(form.value.requestId || form.value.requestNo || detailList.value.some(item => item.requestDetailId)));

function normalizeContract(source = {}) { return { id: source.id, contractNo: source.contractNo ?? source.contract_no, contractName: source.contractName ?? source.contract_name }; }
function normalizeProject(source = {}) { return { id: source.id, projectNo: source.projectNo ?? source.project_no, projectName: source.projectName ?? source.project_name, contractNo: source.contractNo ?? source.contract_no }; }
function normalizeMold(source = {}) { return { id: source.id, moldNo: source.moldNo ?? source.mold_no, moldName: source.moldName ?? source.mold_name, projectId: source.projectId ?? source.project_id, projectNo: source.projectNo ?? source.project_no }; }
function contractOptionLabel(item = {}) { return [item.contractNo, item.contractName].filter(Boolean).join(" - ") || `ID:${item.id}`; }
function projectOptionLabel(item = {}) { return [item.projectNo, item.projectName].filter(Boolean).join(" - ") || `ID:${item.id}`; }
function moldOptionLabel(item = {}) { return [item.moldNo, item.moldName, item.projectNo].filter(Boolean).join(" - ") || `ID:${item.id}`; }

function createDefaultDetail() {
  return { id: undefined, requestDetailId: undefined, requestNo: undefined, bomId: undefined, materialId: undefined, materialNo: undefined, materialName: undefined, specification: undefined, unit: undefined, moldId: form.value.moldId, moldNo: form.value.moldNo, partId: undefined, partName: undefined, quantity: 0, unitPrice: 0, totalPrice: 0, supplierProgressPercent: 0, supplierEstFinishTime: undefined, latestExpectedDate: undefined, delayFlag: 0, delayReason: undefined, remark: undefined };
}

function parseDateValue(value) {
  if (!value) return null;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return null;
  date.setHours(0, 0, 0, 0);
  return date;
}

function disabledOrderDate(date) {
  const expectedDate = parseDateValue(form.value.expectedDate);
  if (!expectedDate) return false;
  const current = new Date(date);
  current.setHours(0, 0, 0, 0);
  return current.getTime() > expectedDate.getTime();
}

function disabledExpectedDate(date) {
  const orderDate = parseDateValue(form.value.orderDate);
  if (!orderDate) return false;
  const current = new Date(date);
  current.setHours(0, 0, 0, 0);
  return current.getTime() < orderDate.getTime();
}

function normalizeOrderForm(source = {}) {
  return {
    id: source.id, orderNo: source.orderNo ?? source.order_no, requestId: source.requestId ?? source.request_id, requestNo: source.requestNo ?? source.request_no,
    contractId: source.contractId ?? source.contract_id, contractNo: source.contractNo ?? source.contract_no, projectId: source.projectId ?? source.project_id, projectNo: source.projectNo ?? source.project_no, moldId: source.moldId ?? source.mold_id, moldNo: source.moldNo ?? source.mold_no,
    partnerId: source.partnerId ?? source.partner_id, partnerName: source.partnerName ?? source.partner_name,
    receiveMode: source.receiveMode ?? source.receive_mode ?? "company_warehouse",
    receivePartyType: source.receivePartyType ?? source.receive_party_type ?? "company",
    receivePartyId: source.receivePartyId ?? source.receive_party_id,
    receivePartyName: source.receivePartyName ?? source.receive_party_name,
    supplierConfirmStatus: source.supplierConfirmStatus ?? source.supplier_confirm_status,
    supplierConfirmTime: source.supplierConfirmTime ?? source.supplier_confirm_time,
    supplierConfirmRemark: source.supplierConfirmRemark ?? source.supplier_confirm_remark,
    contactPerson: source.contactPerson ?? source.contact_person, contactPhone: source.contactPhone ?? source.contact_phone,
    totalAmount: source.totalAmount ?? source.total_amount ?? 0, status: source.status, orderDate: source.orderDate ?? source.order_date, expectedDate: source.expectedDate ?? source.expected_date, paymentStatus: source.paymentStatus ?? source.payment_status, paymentAmount: source.paymentAmount ?? source.payment_amount,
    buyerDeptId: undefined, buyerId: source.buyerId ?? source.buyer_id, buyerName: source.buyerName ?? source.buyer_name, buyerPhone: source.buyerPhone ?? source.buyer_phone, remark: source.remark
  };
}

function normalizePurchaseOrderDetail(source = {}) {
  return {
    id: source.id, requestDetailId: source.requestDetailId ?? source.request_detail_id, requestNo: source.requestNo ?? source.request_no, bomId: source.bomId ?? source.bom_id, materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no, materialName: source.materialName ?? source.material_name, specification: source.specification, unit: source.unit, moldId: source.moldId ?? source.mold_id, moldNo: source.moldNo ?? source.mold_no,
    partId: source.partId ?? source.part_id, partName: source.partName ?? source.part_name, designChangeImpactFlag: source.designChangeImpactFlag ?? source.design_change_impact_flag ?? 0, designChangeImpactNote: source.designChangeImpactNote ?? source.design_change_impact_note,
    quantity: Number(source.quantity ?? 0), unitPrice: Number(source.unitPrice ?? source.unit_price ?? 0), totalPrice: Number(source.totalPrice ?? source.total_price ?? 0),
    supplierProgressPercent: Number(source.supplierProgressPercent ?? source.supplier_progress_percent ?? 0),
    supplierEstFinishTime: source.supplierEstFinishTime ?? source.supplier_est_finish_time,
    latestExpectedDate: source.latestExpectedDate ?? source.latest_expected_date,
    delayFlag: source.delayFlag ?? source.delay_flag ?? 0,
    delayReason: source.delayReason ?? source.delay_reason,
    remark: source.remark
  };
}

function formatQuantity(value) {
  const numeric = Number(value || 0);
  return Number.isInteger(numeric) ? String(numeric) : numeric.toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
}

function executionStageTagType(stageCode) {
  const map = {
    place_order: "info",
    follow_up: "warning",
    shipping_logistics: "primary",
    receiving_inspection: "warning",
    finish_inbound: "success",
    cancelled: "danger",
  };
  return map[stageCode] || "info";
}

function canHandleRejectTransfer(row = {}) {
  return Number(row?.supplierConfirmStatus ?? row?.supplier_confirm_status ?? 0) === 2;
}

function canTrackExecution(row = {}) {
  const status = Number(row?.status ?? -1);
  return status === 1 || status === 2 || status === 3;
}

async function openRejectTransfer(row) {
  const listResponse = await listRejectTransferTask({
    pageNum: 1,
    pageSize: 1,
    sourceOrderNo: row.orderNo,
    status: "pending_transfer",
  });
  const task = (listResponse.rows || [])[0];
  if (!task) {
    ElMessage.warning("未找到待转单任务，请刷新后重试");
    return;
  }
  const detailResponse = await getRejectTransferTask(task.id);
  rejectTransferForm.value = detailResponse.data || {};
  rejectTransferSubmit.value = {
    supplierId: rejectTransferForm.value.recommendedSupplierId,
    remark: undefined,
  };
  rejectTransferOpen.value = true;
}

async function submitRejectTransfer() {
  await confirmRejectTransfer(rejectTransferForm.value.id, rejectTransferSubmit.value);
  ElMessage.success("转单成功");
  rejectTransferOpen.value = false;
  getList();
}

function openExecution(row = {}) {
  if (!canTrackExecution(row) || !row?.id) return;
  if (row.receiveMode === "direct_to_outsource") {
    router.push({
      path: "/purchase/directDelivery/index",
      query: {
        orderId: String(row.id),
        orderNo: String(row.orderNo || ""),
      },
    });
    return;
  }
  router.push({
    path: "/purchase/arrival-confirm/index",
    query: {
      orderId: String(row.id),
      orderNo: String(row.orderNo || ""),
    },
  });
}

function normalizeUser(source = {}) { return { userId: source.userId ?? source.user_id, userName: source.userName ?? source.user_name, nickName: source.nickName ?? source.nick_name, phonenumber: source.phonenumber, deptId: source.deptId ?? source.dept_id ?? source.dept?.deptId ?? source.dept?.dept_id }; }
function formatBuyerOptionLabel(item = {}) { return [item.nickName, item.userName].filter(Boolean).join(" / "); }

function applyBuyerInfo(user) {
  if (!user) { form.value.buyerId = undefined; form.value.buyerName = undefined; form.value.buyerPhone = undefined; return; }
  form.value.buyerId = user.userId;
  form.value.buyerName = user.nickName || user.userName;
  form.value.buyerPhone = user.phonenumber;
}

async function loadBuyerDeptOptions() {
  const response = await deptTreeSelect();
  buyerDeptOptions.value = response.data || [];
}

async function loadBuyerOptions(deptId = form.value.buyerDeptId) {
  buyerOptions.value = [];
  if (!deptId) return;
  const response = await listUser({ pageNum: 1, pageSize: 1000, deptId, status: "0" });
  buyerOptions.value = (response.rows || []).map(item => normalizeUser(item));
}

async function fillCurrentBuyerFields() {
  const buyer = normalizeUser(currentBuyer.value);
  if (!buyer.userId) return;
  form.value.buyerDeptId = buyer.deptId;
  if (buyer.deptId) await loadBuyerOptions(buyer.deptId);
  const matchedBuyer = buyerOptions.value.find(item => item.userId === buyer.userId);
  applyBuyerInfo(matchedBuyer || buyer);
}

async function restoreBuyerSelection(userId = form.value.buyerId) {
  if (!userId) return;
  const response = await getUser(userId);
  const buyer = normalizeUser(response.data || response);
  form.value.buyerDeptId = buyer.deptId;
  if (buyer.deptId) await loadBuyerOptions(buyer.deptId);
  const matchedBuyer = buyerOptions.value.find(item => item.userId === buyer.userId);
  if (!matchedBuyer && buyer.userId) buyerOptions.value.unshift(buyer);
  applyBuyerInfo(matchedBuyer || buyer);
}

function handlePartnerChange(partnerId) {
  const partner = partnerOptions.value.find(item => item.id === partnerId);
  if (!partner) return;
  form.value.partnerName = partner.partnerName;
  if (!form.value.contactPerson) form.value.contactPerson = partner.contactName;
  if (!form.value.contactPhone) form.value.contactPhone = partner.contactPhone;
}

function handleReceiveModeChange(mode) {
  if (mode !== "direct_to_outsource") {
    form.value.receivePartyType = "company";
    form.value.receivePartyId = undefined;
    form.value.receivePartyName = undefined;
    return;
  }
  form.value.receivePartyType = "outsourcer";
  handleReceivePartyChange(form.value.receivePartyId);
}

function handleReceivePartyChange(partnerId) {
  const partner = outsourcerOptions.value.find(item => item.id === partnerId);
  form.value.receivePartyType = form.value.receiveMode === "direct_to_outsource" ? "outsourcer" : "company";
  form.value.receivePartyName = partner?.partnerName;
}

async function handleBuyerDeptChange(deptId) {
  form.value.buyerDeptId = deptId;
  buyerOptions.value = [];
  applyBuyerInfo(undefined);
  if (deptId) await loadBuyerOptions(deptId);
}

function handleBuyerChange(userId) {
  const buyer = buyerOptions.value.find(item => item.userId === userId);
  applyBuyerInfo(buyer);
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseOrder(queryParams.value);
    orderList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function getContractOptions() {
  const response = await listContract({ pageNum: 1, pageSize: 1000 });
  contractOptions.value = (response.rows || []).map(item => normalizeContract(item));
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000, partnerType: 2 });
  partnerOptions.value = response.rows || [];
}

async function getOutsourcerOptions() {
  const response = await listPartner({ pageSize: 1000, partnerType: 3 });
  outsourcerOptions.value = response.rows || [];
}

async function getMaterialOptions() {
  const response = await listMaterial({ pageSize: 1000, status: "active" });
  materialOptions.value = response.rows || [];
}

async function loadProjectOptions(contractNo = form.value.contractNo) {
  projectOptions.value = [];
  if (!contractNo) return;
  const response = await listProject({ pageNum: 1, pageSize: 1000, contractNo });
  projectOptions.value = (response.rows || []).map(item => normalizeProject(item));
}

async function loadMoldOptions(projectId = form.value.projectId) {
  const query = { pageNum: 1, pageSize: 1000 };
  if (projectId) query.projectId = projectId;
  const response = await listMold(query);
  moldOptions.value = (response.rows || []).map(item => normalizeMold(item));
}

async function ensureContractOptionByNo(contractNo = form.value.contractNo) {
  if (!contractNo) return null;
  let option = contractOptions.value.find(item => item.contractNo === contractNo);
  if (option) return option;
  const response = await listContract({ pageNum: 1, pageSize: 100, contractNo });
  (response.rows || []).map(item => normalizeContract(item)).forEach(item => {
    if (!contractOptions.value.some(existing => existing.id === item.id)) contractOptions.value.unshift(item);
  });
  return contractOptions.value.find(item => item.contractNo === contractNo) || null;
}

async function ensureProjectOption(projectId = form.value.projectId) {
  if (!projectId) return null;
  let option = projectOptions.value.find(item => item.id === projectId);
  if (option) return option;
  const response = await getProject(projectId);
  option = normalizeProject(response.data || response);
  if (!projectOptions.value.some(item => item.id === option.id)) projectOptions.value.unshift(option);
  return option;
}

function syncManualDetailRelation() {
  detailList.value.forEach(item => {
    if (item.requestDetailId) return;
    item.moldId = form.value.moldId;
    item.moldNo = form.value.moldNo;
  });
}

async function applyRelationFromMold(moldId) {
  if (!moldId) return;
  const response = await getMold(moldId);
  const mold = normalizeMold(response.data || response);
  form.value.moldId = mold.id;
  form.value.moldNo = mold.moldNo;
  if (mold.projectId) {
    const project = await ensureProjectOption(mold.projectId);
    if (project && (!form.value.contractNo || project.contractNo === form.value.contractNo)) {
      form.value.projectId = project.id;
      form.value.projectNo = project.projectNo;
      if (project.contractNo) {
        const contract = await ensureContractOptionByNo(project.contractNo);
        if (contract) {
          form.value.contractId = contract.id;
          form.value.contractNo = contract.contractNo;
        }
      }
      await loadMoldOptions(project.id);
      if (!moldOptions.value.some(item => item.id === mold.id)) moldOptions.value.unshift(mold);
    }
  }
  syncManualDetailRelation();
}

async function restoreRelationContext() {
  projectOptions.value = [];
  moldOptions.value = [];
  if (form.value.contractNo) {
    await ensureContractOptionByNo(form.value.contractNo);
    await loadProjectOptions(form.value.contractNo);
  }
  if (form.value.projectId) {
    await ensureProjectOption(form.value.projectId);
    await loadMoldOptions(form.value.projectId);
  } else if (form.value.contractId) {
    await loadMoldOptions();
  }
  if (form.value.moldId && !moldOptions.value.some(item => item.id === form.value.moldId)) {
    moldOptions.value.unshift({ id: form.value.moldId, moldNo: form.value.moldNo, moldName: "", projectId: form.value.projectId, projectNo: form.value.projectNo });
  }
}

async function handleContractChange(contractId) {
  const contract = contractOptions.value.find(item => item.id === contractId);
  form.value.contractId = contract?.id;
  form.value.contractNo = contract?.contractNo;
  form.value.projectId = undefined;
  form.value.projectNo = undefined;
  form.value.moldId = undefined;
  form.value.moldNo = undefined;
  projectOptions.value = [];
  moldOptions.value = [];
  if (!contract) {
    syncManualDetailRelation();
    return;
  }
  await loadProjectOptions(contract.contractNo);
  await loadMoldOptions();
  syncManualDetailRelation();
}

async function handleProjectChange(projectId) {
  const project = projectOptions.value.find(item => item.id === projectId);
  form.value.projectId = project?.id;
  form.value.projectNo = project?.projectNo;
  form.value.moldId = undefined;
  form.value.moldNo = undefined;
  await loadMoldOptions(project?.id);
  syncManualDetailRelation();
}

async function handleMoldChange(moldId) {
  const mold = moldOptions.value.find(item => item.id === moldId);
  form.value.moldId = mold?.id;
  form.value.moldNo = mold?.moldNo;
  if (mold?.projectId && !form.value.projectId) {
    await applyRelationFromMold(mold.id);
    return;
  }
  syncManualDetailRelation();
}

function addDetail() {
  detailList.value.push(createDefaultDetail());
}

function removeDetail(index) {
  detailList.value.splice(index, 1);
  calculateTotal();
}

function handleMaterialChange(index, materialId) {
  const row = detailList.value[index];
  const material = materialOptions.value.find(item => item.id === materialId);
  if (!material) {
    detailList.value[index] = { ...row, materialId: undefined, materialNo: undefined, materialName: undefined, specification: undefined, unit: undefined, unitPrice: 0, totalPrice: 0 };
    calculateTotal();
    return;
  }
  detailList.value[index] = { ...row, materialId: material.id, materialNo: material.materialNo, materialName: material.materialName, specification: material.specification, unit: material.unit, unitPrice: material.purchasePrice || 0 };
  calculateRowTotal(index);
}

function calculateRowTotal(index) {
  const row = detailList.value[index];
  row.totalPrice = Number((Number(row.quantity || 0) * Number(row.unitPrice || 0)).toFixed(2));
  calculateTotal();
}

function calculateTotal() {
  let totalAmount = 0;
  detailList.value.forEach(row => {
    row.totalPrice = Number((Number(row.quantity || 0) * Number(row.unitPrice || 0)).toFixed(2));
    totalAmount += Number(row.totalPrice || 0);
  });
  form.value.totalAmount = Number(totalAmount.toFixed(2));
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
  deleteDisabled.value = !selection.length || selection.some(item => !canDeleteOrder(item));
}

function canDeleteOrder(row) {
  const status = Number(row?.status ?? -1);
  const supplierConfirmStatus = Number(row?.supplierConfirmStatus ?? row?.supplier_confirm_status ?? 0);
  if (status === 2 || status === 3) {
    return false;
  }
  if (supplierConfirmStatus === 1) {
    return false;
  }
  return true;
}

async function handleAdd() {
  reset();
  form.value.orderNo = generateOrderNo();
  await fillCurrentBuyerFields();
  open.value = true;
  title.value = "新增采购订单";
}

async function handleUpdate(row) {
  reset();
  const orderId = row?.id || ids.value[0];
  const response = await getPurchaseOrder(orderId);
  const orderData = response.data || response;
  form.value = normalizeOrderForm(orderData);
  if (form.value.buyerId) await restoreBuyerSelection(form.value.buyerId);
  if (orderData.detailList || orderData.detail_list) detailList.value = (orderData.detailList || orderData.detail_list || []).map(item => normalizePurchaseOrderDetail(item));
  else {
    const detailResponse = await getPurchaseOrderDetailList(orderId);
    detailList.value = (detailResponse.data || []).map(item => normalizePurchaseOrderDetail(item));
  }
  await restoreRelationContext();
  calculateTotal();
  open.value = true;
  title.value = "修改采购订单";
}

async function handleConfirm(row) {
  const currentRow = row || orderList.value.find(item => item.id === ids.value[0]);
  const orderId = currentRow?.id || ids.value[0];
  if (!orderId) return ElMessage.warning("请选择采购订单");
  if (Number(currentRow?.status) !== 0) return ElMessage.warning("只有待确认状态的采购订单才能确认");
  await ElMessageBox.confirm(`是否确认采购订单 "${currentRow?.orderNo || orderId}"？`, "提示", { type: "warning" });
  await confirmPurchaseOrder(orderId);
  ElMessage.success("确认成功");
  getList();
}

function generateOrderNo() {
  const now = new Date();
  return `PO${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}${String(now.getHours()).padStart(2, "0")}${String(now.getMinutes()).padStart(2, "0")}${String(now.getSeconds()).padStart(2, "0")}`;
}

async function submitForm() {
  calculateTotal();
  try { await proxy.$refs.orderRef.validate(); } catch { return; }
  if (!detailList.value.length) return ElMessage.warning("请至少添加一条采购明细");
  const invalidDetail = detailList.value.find(item => !item.materialId || Number(item.quantity || 0) <= 0);
  if (invalidDetail) return ElMessage.warning("请完善采购明细中的物料和数量");
  handlePartnerChange(form.value.partnerId);
  if (form.value.receiveMode === "direct_to_outsource") {
    handleReceivePartyChange(form.value.receivePartyId);
  } else {
    form.value.receiveMode = "company_warehouse";
    form.value.receivePartyType = "company";
    form.value.receivePartyId = undefined;
    form.value.receivePartyName = undefined;
  }
  const payload = { ...form.value, detailList: detailList.value.map(detail => ({ ...detail, quantity: Number(detail.quantity || 0), unitPrice: Number(detail.unitPrice || 0), totalPrice: Number(detail.totalPrice || 0) })) };
  delete payload.buyerDeptId;
  if (form.value.id !== undefined) {
    await updatePurchaseOrder(payload);
    ElMessage.success("修改成功");
  } else {
    await addPurchaseOrder(payload);
    ElMessage.success("新增成功");
  }
  open.value = false;
  getList();
}

function reset() {
  form.value = { id: undefined, orderNo: undefined, requestId: undefined, requestNo: undefined, contractId: undefined, contractNo: undefined, projectId: undefined, projectNo: undefined, moldId: undefined, moldNo: undefined, partnerId: undefined, partnerName: undefined, receiveMode: "company_warehouse", receivePartyType: "company", receivePartyId: undefined, receivePartyName: undefined, contactPerson: undefined, contactPhone: undefined, totalAmount: 0, status: 0, orderDate: undefined, expectedDate: undefined, paymentStatus: 0, paymentAmount: 0, buyerDeptId: undefined, buyerId: undefined, buyerName: undefined, buyerPhone: undefined, remark: undefined };
  buyerOptions.value = [];
  projectOptions.value = [];
  moldOptions.value = [];
  detailList.value = [];
  proxy.resetForm("orderRef");
}

async function getCurrentBuyerInfo() {
  try {
    const response = await getInfo();
    currentBuyer.value = normalizeUser(response.user || {});
  } catch {
    currentBuyer.value = {};
  }
}

async function handleDelete(row) {
  const orderIds = row?.id || ids.value;
  const orderNos = row?.orderNo || row?.order_no || orderIds;
  await ElMessageBox.confirm(`是否确认删除采购订单 "${orderNos}"？`, "提示", { type: "warning" });
  await delPurchaseOrder(orderIds);
  ElMessage.success("删除成功");
  getList();
}

function cancel() {
  open.value = false;
  reset();
}

onMounted(async () => {
  await Promise.all([getCurrentBuyerInfo(), getContractOptions(), getPartnerOptions(), getOutsourcerOptions(), getMaterialOptions(), loadBuyerDeptOptions()]);
  if (route.query.orderNo && !queryParams.value.orderNo) {
    queryParams.value.orderNo = String(route.query.orderNo);
  }
  if (route.query.requestId && !queryParams.value.requestId) {
    queryParams.value.requestId = Number(route.query.requestId);
  }
  getList();
  if (route.query.fromRequest === "1") {
    ElMessage.warning("采购申请已不再直接转采购订单，请先完成拆单分组与采购决策。");
    router.replace({ path: "/purchase/order", query: route.query.orderNo ? { orderNo: String(route.query.orderNo) } : {} });
  }
});
</script>

<style scoped>
.purchase-order-dialog :deep(.el-dialog) {
  max-width: calc(100vw - 32px);
}

.purchase-order-dialog :deep(.el-dialog__body) {
  max-height: calc(100vh - 180px);
  overflow-y: auto;
  background: #f7f9fc;
}

.purchase-order-form {
  padding: 6px 4px 0;
}

.purchase-order-section {
  margin-bottom: 16px;
  padding: 18px 20px;
  border: 1px solid #e6ebf5;
  border-radius: 12px;
  background: linear-gradient(180deg, #ffffff 0%, #fbfcff 100%);
  box-shadow: 0 8px 20px rgba(31, 45, 61, 0.04);
}

.purchase-order-section-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.purchase-order-section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.purchase-order-section-desc {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-secondary);
}

.purchase-order-grid :deep(.el-form-item) {
  margin-bottom: 16px;
}

.purchase-order-grid :deep(.el-input-number),
.purchase-order-grid :deep(.el-select),
.purchase-order-grid :deep(.el-date-editor.el-input),
.purchase-order-grid :deep(.el-date-editor.el-input__wrapper),
.purchase-order-grid :deep(.el-tree-select) {
  width: 100%;
}

.purchase-order-remark-item {
  margin-bottom: 0;
}

.purchase-order-remark-item :deep(textarea) {
  min-height: 88px;
}

.purchase-order-detail-table {
  width: 100%;
  min-width: 1120px;
}

.execution-quantity {
  display: grid;
  grid-template-columns: repeat(4, minmax(42px, 1fr));
  gap: 4px;
  font-size: 12px;
  line-height: 1.4;
  color: var(--el-text-color-regular);
}

@media (max-width: 768px) {
  .purchase-order-section {
    padding: 16px;
    border-radius: 10px;
  }

  .purchase-order-dialog :deep(.el-dialog__body) {
    padding: 16px;
  }
}
</style>
