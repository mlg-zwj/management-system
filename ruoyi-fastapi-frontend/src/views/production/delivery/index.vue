<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="交付单号" prop="deliveryNo">
        <el-input
          v-model="queryParams.deliveryNo"
          placeholder="请输入交付单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="模具编号" prop="moldNo">
        <el-input
          v-model="queryParams.moldNo"
          placeholder="请输入模具编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="客户名称" prop="customerName">
        <el-input
          v-model="queryParams.customerName"
          placeholder="请输入客户名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待交付" value="pending" />
          <el-option label="已交付" value="delivered" />
          <el-option label="已签收" value="received" />
          <el-option label="已退回" value="returned" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8" style="margin-bottom: 15px;">
      <el-col :span="1.5">
        <el-button
          type="primary"
          plain
          icon="Plus"
          @click="handleAdd"
          v-hasPermi="['delivery:add']"
        >新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['delivery:remove']"
        >删除</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="deliveryList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="交付单号" align="center" prop="deliveryNo" width="180" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="150" />
      <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="合同编号" align="center" prop="contractNo" width="150" />
      <el-table-column label="客户名称" align="center" prop="customerName" :show-overflow-tooltip="true" />
      <el-table-column label="交付类型" align="center" prop="deliveryType" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.deliveryType === 'full'" type="success">整模交付</el-tag>
          <el-tag v-else type="warning">部分交付</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="交付日期" align="center" prop="deliveryDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.deliveryDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="签收人" align="center" prop="receiverName" width="100" />
      <el-table-column label="签收电话" align="center" prop="receiverPhone" width="130" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'pending'" type="info">待交付</el-tag>
          <el-tag v-else-if="scope.row.status === 'delivered'" type="warning">已交付</el-tag>
          <el-tag v-else-if="scope.row.status === 'received'" type="success">已签收</el-tag>
          <el-tag v-else type="danger">已退回</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="验收结果" align="center" prop="acceptanceResult" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.acceptanceResult === 1" type="success">合格</el-tag>
          <el-tag v-else-if="scope.row.acceptanceResult === 0" type="danger">不合格</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="设变影响" align="center" width="120">
        <template #default="scope">
          <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger">待复核</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="编辑" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['delivery:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="发货" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="Position" @click="handleDeliver(scope.row)" v-hasPermi="['delivery:execute']"></el-button>
          </el-tooltip>
          <el-tooltip content="签收" placement="top" v-if="scope.row.status === 'delivered'">
            <el-button link type="primary" icon="Check" @click="handleReceive(scope.row)" v-hasPermi="['delivery:execute']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['delivery:remove']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="700px" append-to-body>
      <el-form ref="deliveryFormRef" :model="form" :rules="rules" label-width="100px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="模具" prop="moldId">
              <el-select v-model="form.moldId" placeholder="请选择模具" style="width: 100%" filterable @change="handleMoldChange">
                <el-option
                  v-for="item in moldOptions"
                  :key="item.id"
                  :label="item.moldNo + ' - ' + item.moldName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="交付类型" prop="deliveryType">
              <el-select v-model="form.deliveryType" placeholder="请选择" style="width: 100%">
                <el-option label="整模交付" value="full" />
                <el-option label="部分交付" value="partial" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="合同编号" prop="contractNo">
              <el-input v-model="form.contractNo" placeholder="请输入合同编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="客户名称" prop="customerName">
              <el-input v-model="form.customerName" placeholder="请输入客户名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="交付日期" prop="deliveryDate">
              <el-date-picker
                v-model="form.deliveryDate"
                type="date"
                placeholder="选择日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="签收人" prop="receiverName">
              <el-input v-model="form.receiverName" placeholder="请输入签收人姓名" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="签收电话" prop="receiverPhone">
              <el-input v-model="form.receiverPhone" placeholder="请输入签收电话" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="签收地址" prop="receiverAddress">
              <el-input v-model="form.receiverAddress" placeholder="请输入签收地址" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="签收确认" v-model="receiveOpen" width="500px" append-to-body>
      <el-form ref="receiveFormRef" :model="receiveForm" :rules="receiveRules" label-width="100px">
        <el-form-item label="验收结果" prop="acceptanceResult">
          <el-radio-group v-model="receiveForm.acceptanceResult">
            <el-radio :label="1">合格</el-radio>
            <el-radio :label="0">不合格</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="验收备注" prop="acceptanceRemark">
          <el-input v-model="receiveForm.acceptanceRemark" type="textarea" :rows="3" placeholder="请输入验收备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitReceive">确 定</el-button>
          <el-button @click="receiveOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Delivery">
import { listDelivery, getDelivery, addDelivery, updateDelivery, delDelivery, deliver, receive } from "@/api/production/trialMold";
import { listMold } from "@/api/system/mold";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const deliveryList = ref([]);
const moldOptions = ref([]);
const open = ref(false);
const receiveOpen = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const ids = ref([]);
const multiple = ref(true);
const currentDelivery = ref({});

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    deliveryNo: undefined,
    moldNo: undefined,
    customerName: undefined,
    status: undefined
  },
  form: {},
  receiveForm: {
    deliveryId: undefined,
    acceptanceResult: 1,
    acceptanceRemark: undefined
  }
});

const { queryParams, form, receiveForm } = toRefs(data);

const rules = {
  moldId: [
    { required: true, message: "模具不能为空", trigger: "change" }
  ],
  deliveryType: [
    { required: true, message: "交付类型不能为空", trigger: "change" }
  ]
};

const receiveRules = {
  acceptanceResult: [
    { required: true, message: "验收结果不能为空", trigger: "change" }
  ]
};

function getList() {
  loading.value = true;
  return listDelivery(queryParams.value).then(response => {
    deliveryList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function getMoldList() {
  listMold({ pageNum: 1, pageSize: 1000 }).then(response => {
    moldOptions.value = response.rows || [];
  });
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
  multiple.value = !selection.length;
}

function resetForm() {
  form.value = {
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    contractId: undefined,
    contractNo: undefined,
    customerId: undefined,
    customerName: undefined,
    deliveryDate: undefined,
    deliveryType: 'full',
    receiverName: undefined,
    receiverPhone: undefined,
    receiverAddress: undefined,
    remark: undefined
  };
  proxy.resetForm("deliveryFormRef");
}

function handleAdd() {
  resetForm();
  getMoldList();
  open.value = true;
  title.value = "新增交付记录";
}

function handleUpdate(row) {
  resetForm();
  getMoldList();
  getDelivery(row.id).then(response => {
    form.value = response;
    open.value = true;
    title.value = "修改交付记录";
  });
}

function handleMoldChange(moldId) {
  const mold = moldOptions.value.find(m => m.id === moldId);
  if (mold) {
    form.value.moldNo = mold.moldNo;
    form.value.moldName = mold.moldName;
  }
}

function submitForm() {
  proxy.$refs["deliveryFormRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateDelivery(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addDelivery(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function handleDeliver(row) {
  ElMessageBox.confirm('确认发货?', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return deliver(row.id);
  }).then(() => {
    getList();
    ElMessage.success("发货成功");
  }).catch(() => {});
}

function handleReceive(row) {
  currentDelivery.value = row;
  receiveForm.value = {
    deliveryId: row.id,
    acceptanceResult: 1,
    acceptanceRemark: undefined
  };
  receiveOpen.value = true;
}

function submitReceive() {
  proxy.$refs["receiveFormRef"].validate(valid => {
    if (valid) {
      receive(receiveForm.value.deliveryId, receiveForm.value.acceptanceResult, receiveForm.value.acceptanceRemark || '').then(() => {
        receiveOpen.value = false;
        getList();
        ElMessage.success("签收成功");
      });
    }
  });
}

function handleDelete(row) {
  const deliveryIds = row.id || ids.value.join(',');
  ElMessageBox.confirm('是否确认删除选中的交付记录?', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delDelivery(deliveryIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

onMounted(() => {
  if (route.query.autoOpen === '1' && route.query.deliveryId) {
    autoOpenFromMessage();
    return;
  }
  applyRouteQuery();
  if (route.query.moldId) {
    resetForm();
    getMoldList();
    form.value.moldId = Number(route.query.moldId);
    form.value.moldNo = route.query.moldNo;
    form.value.moldName = route.query.moldName;
    open.value = true;
    title.value = "新增交付记录";
  }
});

function applyRouteQuery() {
  if (route.query.moldNo) {
    queryParams.value.moldNo = String(route.query.moldNo);
  }
  if (route.query.status) {
    queryParams.value.status = String(route.query.status);
  }
  if (route.query.moldNo || route.query.status) {
    queryParams.value.pageNum = 1;
  }
}

async function autoOpenFromMessage() {
  if (route.query.autoOpen !== '1') {
    return;
  }
  const deliveryId = Number(route.query.deliveryId);
  if (!deliveryId) {
    return;
  }
  const detailResponse = await getDelivery(deliveryId);
  const detail = detailResponse?.data || detailResponse;
  const deliveryNo = detail?.deliveryNo ?? detail?.delivery_no;
  if (!deliveryNo) {
    return;
  }
  queryParams.value.deliveryNo = deliveryNo;
  queryParams.value.pageNum = 1;
  await getList();
  const nextQuery = { ...route.query };
  delete nextQuery.autoOpen;
  delete nextQuery.deliveryId;
  await router.replace({
    path: route.path,
    query: nextQuery
  });
}

watch(
  () => `${route.query.t ?? ''}-${route.query.deliveryId ?? ''}-${route.query.autoOpen ?? ''}-${route.query.moldNo ?? ''}-${route.query.status ?? ''}`,
  async () => {
    if (route.query.autoOpen === '1' && route.query.deliveryId) {
      await autoOpenFromMessage();
      return;
    }
    applyRouteQuery();
    await getList();
  }
);

applyRouteQuery();
getList();
</script>
