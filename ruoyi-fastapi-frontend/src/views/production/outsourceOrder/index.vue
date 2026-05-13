<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="委外单号" prop="orderNo">
        <el-input v-model="queryParams.orderNo" placeholder="请输入委外单号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="supplierId">
        <el-select v-model="queryParams.supplierId" placeholder="请选择供应商" clearable filterable style="width: 200px">
          <el-option v-for="item in supplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 200px">
          <el-option label="待发单" :value="0" />
          <el-option label="已发单" :value="1" />
          <el-option label="生产中" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8" style="margin-left: 0; margin-right: 0;">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:outsourceOrder:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['system:outsourceOrder:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:outsourceOrder:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="outsourceOrderList" fit @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="委外单号" align="center" prop="orderNo" min-width="180" show-overflow-tooltip />
      <el-table-column label="零件编号" align="center" prop="partNo" min-width="160" show-overflow-tooltip />
      <el-table-column label="工艺名称" align="center" prop="processName" min-width="140" show-overflow-tooltip />
      <el-table-column label="供应商" align="center" prop="supplierName" min-width="170" show-overflow-tooltip />
      <el-table-column label="数量" align="center" prop="quantity" width="60" />
      <el-table-column label="单价" align="center" prop="unitPrice" width="100" />
      <el-table-column label="总金额" align="center" prop="totalAmount" width="100" />
      <el-table-column label="实际开始" align="center" prop="outsourceStartTime" width="110">
        <template #default="scope">
          <el-tooltip :content="parseTime(scope.row.outsourceStartTime) || '-'" placement="top">
            <span>{{ parseTime(scope.row.outsourceStartTime, '{y}-{m}-{d}') || '-' }}</span>
          </el-tooltip>
        </template>
      </el-table-column>
      <el-table-column label="实际完成" align="center" prop="outsourceEndTime" width="110">
        <template #default="scope">
          <el-tooltip :content="parseTime(scope.row.outsourceEndTime) || '-'" placement="top">
            <span>{{ parseTime(scope.row.outsourceEndTime, '{y}-{m}-{d}') || '-' }}</span>
          </el-tooltip>
        </template>
      </el-table-column>
      <el-table-column label="优先级" align="center" prop="priority" width="80">
        <template #default="scope">
          <el-tag v-if="scope.row.priority === 0" type="info">普通</el-tag>
          <el-tag v-else-if="scope.row.priority === 1" type="warning">加急</el-tag>
          <el-tag v-else-if="scope.row.priority === 2" type="danger">特急</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="info">待发单</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">已发单</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="warning">生产中</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else-if="scope.row.status === 4" type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-button link type="primary" icon="View" @click="handleDetail(scope.row)" v-hasPermi="['system:outsourceOrder:query']"></el-button>
          <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-if="scope.row.status === 0" v-hasPermi="['system:outsourceOrder:edit']"></el-button>
          <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-if="scope.row.status === 0" v-hasPermi="['system:outsourceOrder:remove']"></el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="outsourceOrderRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="委外单号" prop="orderNo">
              <el-input v-model="form.orderNo" placeholder="自动生成" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="supplierId">
              <el-select v-model="form.supplierId" placeholder="请选择供应商" filterable style="width: 100%" @change="handleSupplierChange">
                <el-option v-for="item in supplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件编号" prop="partNo">
              <el-input v-model="form.partNo" placeholder="请输入零件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="form.partName" placeholder="请输入零件名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工艺名称" prop="processName">
              <el-input v-model="form.processName" placeholder="请输入工艺名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="form.quantity" :min="1" :precision="2" style="width: 100%" @change="calculateTotal" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="单价" prop="unitPrice">
              <el-input-number v-model="form.unitPrice" :precision="2" :step="10" style="width: 100%" @change="calculateTotal" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="总金额" prop="totalAmount">
              <el-input-number v-model="form.totalAmount" :precision="2" disabled style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-select v-model="form.priority" placeholder="请选择优先级" style="width: 100%">
                <el-option label="普通" :value="0" />
                <el-option label="加急" :value="1" />
                <el-option label="特急" :value="2" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%" :disabled="form.id == undefined">
                <el-option label="待发单" :value="0" />
                <el-option label="已发单" :value="1" />
                <el-option label="生产中" :value="2" />
                <el-option label="已完成" :value="3" />
                <el-option label="已取消" :value="4" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系人" prop="contactPerson">
              <el-input v-model="form.contactPerson" placeholder="请输入联系人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话" prop="contactPhone">
              <el-input v-model="form.contactPhone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="送货地址" prop="deliveryAddress">
          <el-input v-model="form.deliveryAddress" placeholder="请输入送货地址" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际开始" prop="outsourceStartTime">
              <el-date-picker clearable v-model="form.outsourceStartTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" placeholder="请选择" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际完成" prop="outsourceEndTime">
              <el-date-picker clearable v-model="form.outsourceEndTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" placeholder="请选择" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="委外详情" v-model="detailOpen" width="1100px" append-to-body>
      <el-descriptions :column="3" border class="mb20">
        <el-descriptions-item label="委外单号">{{ detailForm.orderNo }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detailForm.supplierName }}</el-descriptions-item>
        <el-descriptions-item label="零件编号">{{ detailForm.partNo }}</el-descriptions-item>
        <el-descriptions-item label="工艺名称">{{ detailForm.processName }}</el-descriptions-item>
        <el-descriptions-item label="数量">{{ detailForm.quantity }}</el-descriptions-item>
        <el-descriptions-item label="总金额">{{ detailForm.totalAmount }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag v-if="detailForm.status === 0" type="info">待发单</el-tag>
          <el-tag v-else-if="detailForm.status === 1" type="primary">已发单</el-tag>
          <el-tag v-else-if="detailForm.status === 2" type="warning">生产中</el-tag>
          <el-tag v-else-if="detailForm.status === 3" type="success">已完成</el-tag>
          <el-tag v-else-if="detailForm.status === 4" type="danger">已取消</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="实际开始">{{ parseTime(detailForm.outsourceStartTime) || '-' }}</el-descriptions-item>
        <el-descriptions-item label="实际完成">{{ parseTime(detailForm.outsourceEndTime) || '-' }}</el-descriptions-item>
      </el-descriptions>
      <el-divider content-position="left">跟踪记录</el-divider>
      <div class="mb10">
        <el-button type="primary" icon="Plus" @click="handleAddTracking">新增跟踪</el-button>
        <el-button type="success" icon="CircleCheck" @click="handleComplete" v-if="detailForm.status === 2">完成</el-button>
        <el-button type="danger" icon="Close" @click="handleCancel" v-if="detailForm.status < 2">取消</el-button>
      </div>
      <el-table :data="trackingList" border>
        <el-table-column label="跟踪类型" align="center" prop="trackingType" width="100">
          <template #default="scope">
            <span v-if="scope.row.trackingType === 1">进度更新</span>
            <span v-else-if="scope.row.trackingType === 2">质检记录</span>
            <span v-else-if="scope.row.trackingType === 3">交付记录</span>
            <span v-else>其他</span>
          </template>
        </el-table-column>
        <el-table-column label="进度" align="center" prop="progressPercent" width="100">
          <template #default="scope">
            <el-progress :percentage="scope.row.progressPercent || 0" :stroke-width="10" />
          </template>
        </el-table-column>
        <el-table-column label="跟踪内容" align="center" prop="trackingContent" show-overflow-tooltip />
        <el-table-column label="跟踪人" align="center" prop="trackerName" width="100" />
        <el-table-column label="跟踪时间" align="center" prop="trackingTime" width="160">
          <template #default="scope">
            <span>{{ parseTime(scope.row.trackingTime) }}</span>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog title="新增跟踪记录" v-model="trackingOpen" width="500px" append-to-body>
      <el-form ref="trackingRef" :model="trackingForm" :rules="trackingRules" label-width="100px">
        <el-form-item label="跟踪类型" prop="trackingType">
          <el-select v-model="trackingForm.trackingType" style="width: 100%">
            <el-option label="进度更新" :value="1" />
            <el-option label="质检记录" :value="2" />
            <el-option label="交付记录" :value="3" />
            <el-option label="其他" :value="4" />
          </el-select>
        </el-form-item>
        <el-form-item label="进度(%)" prop="progressPercent">
          <el-input-number v-model="trackingForm.progressPercent" :min="0" :max="100" style="width: 100%" />
        </el-form-item>
        <el-form-item label="跟踪内容" prop="trackingContent">
          <el-input v-model="trackingForm.trackingContent" type="textarea" :rows="3" placeholder="请输入跟踪内容" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitTracking">确 定</el-button>
        <el-button @click="trackingOpen = false">取 消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="OutsourceOrder">
import { listOutsourceOrder, getOutsourceOrder, delOutsourceOrder, addOutsourceOrder, updateOutsourceOrder, completeOutsourceOrder, cancelOutsourceOrder, getTrackingList, addTracking } from "@/api/production/outsourceOrder";
import { listPartner } from "@/api/system/partner";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance, onMounted, watch } from 'vue';
import { useRoute } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();

const outsourceOrderList = ref([]);
const supplierOptions = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const detailOpen = ref(false);
const detailForm = ref({});
const trackingList = ref([]);
const trackingOpen = ref(false);
const trackingForm = ref({});

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    orderNo: undefined,
    projectId: undefined,
    moldId: undefined,
    supplierId: undefined,
    status: undefined
  },
  rules: {
    supplierId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
    quantity: [{ required: true, message: "数量不能为空", trigger: "blur" }],
    status: [{ required: true, message: "状态不能为空", trigger: "change" }]
  },
  trackingRules: {
    trackingType: [{ required: true, message: "跟踪类型不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules, trackingRules } = toRefs(data);

function normalizeOutsourceOrder(order = {}) {
  return {
    ...order,
    planDeliveryDate: order.planDeliveryDate ?? order.plan_delivery_date,
    actualDeliveryDate: order.actualDeliveryDate ?? order.actual_delivery_date,
    processName:
      order.processName ??
      order.process_name ??
      order.operationName ??
      order.operation_name,
    outsourceStartTime:
      order.outsourceStartTime ??
      order.outsource_start_time ??
      order.startTime ??
      order.start_time,
    outsourceEndTime:
      order.outsourceEndTime ??
      order.outsource_end_time ??
      order.endTime ??
      order.end_time
  };
}

function getList() {
  loading.value = true;
  listOutsourceOrder(queryParams.value).then(response => {
    outsourceOrderList.value = (response.rows || []).map(item => normalizeOutsourceOrder(item));
    total.value = response.total;
    loading.value = false;
  });
}

function getSupplierList() {
  listPartner({ partnerType: 2, pageSize: 1000 }).then(response => {
    supplierOptions.value = response.rows || [];
  });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  applyRouteQuery(false);
  handleQuery();
}

function applyRouteQuery(resetPage = true) {
  queryParams.value.projectId = route.query.projectId ? Number(route.query.projectId) : undefined;
  queryParams.value.moldId = route.query.moldId ? Number(route.query.moldId) : undefined;
  if (resetPage) {
    queryParams.value.pageNum = 1;
  }
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function reset() {
  form.value = {
    id: undefined,
    orderNo: undefined,
    supplierId: undefined,
    supplierName: undefined,
    partNo: undefined,
    partName: undefined,
    processName: undefined,
    operationName: undefined,
    quantity: 1,
    unitPrice: 0,
    totalAmount: 0,
    planDeliveryDate: undefined,
    actualDeliveryDate: undefined,
    outsourceStartTime: undefined,
    outsourceEndTime: undefined,
    status: 0,
    priority: 0,
    contactPerson: undefined,
    contactPhone: undefined,
    deliveryAddress: undefined,
    remark: undefined
  };
  proxy.resetForm("outsourceOrderRef");
}

function cancel() {
  open.value = false;
  reset();
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "新增委外工单";
}

function handleUpdate(row) {
  reset();
  const id = row?.id || ids.value;
  getOutsourceOrder(id).then(response => {
    form.value = normalizeOutsourceOrder(response);
    open.value = true;
    title.value = "修改委外工单";
  });
}

function handleSupplierChange(val) {
  const supplier = supplierOptions.value.find(item => item.id === val);
  if (supplier) {
    form.value.supplierName = supplier.partnerName;
  }
}

function calculateTotal() {
  if (form.value.quantity && form.value.unitPrice) {
    form.value.totalAmount = form.value.quantity * form.value.unitPrice;
  }
}

function submitForm() {
  proxy.$refs["outsourceOrderRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateOutsourceOrder(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addOutsourceOrder(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function handleDelete(row) {
  const outsourceOrderIds = row?.id || ids.value;
  ElMessageBox.confirm('是否确认删除委外工单编号为"' + outsourceOrderIds + '"的数据项？', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function () {
    return delOutsourceOrder(outsourceOrderIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function handleDetail(row) {
  detailForm.value = normalizeOutsourceOrder(row);
  detailOpen.value = true;
  getTrackingList(row.id).then(response => {
    trackingList.value = response.rows || [];
  });
}

function handleAddTracking() {
  trackingForm.value = {
    outsourceOrderId: detailForm.value.id,
    trackingType: 1,
    progressPercent: 0,
    trackingContent: undefined
  };
  trackingOpen.value = true;
}

function submitTracking() {
  proxy.$refs["trackingRef"].validate(valid => {
    if (valid) {
      addTracking(trackingForm.value).then(() => {
        ElMessage.success("新增成功");
        trackingOpen.value = false;
        getTrackingList(detailForm.value.id).then(response => {
          trackingList.value = response.rows || [];
        });
      });
    }
  });
}

function handleComplete() {
  ElMessageBox.confirm('确认完成该委外工单？', '提示', { type: 'warning' }).then(() => {
    completeOutsourceOrder(detailForm.value.id).then(() => {
      ElMessage.success("完成成功");
      detailOpen.value = false;
      getList();
    });
  }).catch(() => {});
}

function handleCancel() {
  ElMessageBox.confirm('确认取消该委外工单？', '提示', { type: 'warning' }).then(() => {
    cancelOutsourceOrder(detailForm.value.id).then(() => {
      ElMessage.success("取消成功");
      detailOpen.value = false;
      getList();
    });
  }).catch(() => {});
}

onMounted(() => {
  applyRouteQuery();
  getSupplierList();
  getList();
});

watch(
  () => `${route.query.t ?? ''}-${route.query.projectId ?? ''}-${route.query.moldId ?? ''}`,
  () => {
    applyRouteQuery();
    getList();
  }
);
</script>
