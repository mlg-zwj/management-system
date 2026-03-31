<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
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
          <el-option label="已取消" :value="2" />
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
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['material:inbound:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['material:inbound:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="inboundList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="入库单号" align="center" prop="inboundNo" width="150" />
      <el-table-column label="采购订单号" align="center" prop="orderNo" width="150" />
      <el-table-column label="供应商" align="center" prop="partnerName" :show-overflow-tooltip="true" />
      <el-table-column label="入库类型" align="center" prop="inboundType" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.inboundType === 1 ? 'primary' : 'info'" size="small">
            {{ scope.row.inboundType === 1 ? '采购入库' : scope.row.inboundType === 2 ? '退货入库' : '其他入库' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="入库数量" align="center" prop="totalQuantity" width="100" />
      <el-table-column label="入库金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="入库仓库" align="center" prop="warehouse" width="120" />
      <el-table-column label="入库日期" align="center" prop="inboundDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.inboundDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待入库</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="success">已入库</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="检验结果" align="center" prop="inspectResult" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.inspectResult === 0" type="info">待检</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 1" type="success">合格</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 2" type="danger">不合格</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['material:inbound:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['material:inbound:remove']"></el-button>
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
      <el-form ref="inboundRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="采购订单" prop="orderId">
              <el-input v-model="form.orderNo" placeholder="关联采购订单" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="partnerId">
              <el-select v-model="form.partnerId" placeholder="请选择供应商" style="width: 100%">
                <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库类型" prop="inboundType">
              <el-select v-model="form.inboundType" placeholder="请选择" style="width: 100%">
                <el-option label="采购入库" :value="1" />
                <el-option label="退货入库" :value="2" />
                <el-option label="其他入库" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="入库仓库" prop="warehouse">
              <el-input v-model="form.warehouse" placeholder="请输入入库仓库" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库日期" prop="inboundDate">
              <el-date-picker clearable v-model="form.inboundDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="检验结果" prop="inspectResult">
              <el-select v-model="form.inspectResult" placeholder="请选择" style="width: 100%">
                <el-option label="待检" :value="0" />
                <el-option label="合格" :value="1" />
                <el-option label="不合格" :value="2" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MaterialInbound">
import { listMaterialInbound, getMaterialInbound, delMaterialInbound, addMaterialInbound, updateMaterialInbound } from "@/api/material/inbound";
import { listPartner } from "@/api/system/partner";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();

const inboundList = ref([]);
const partnerOptions = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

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
    partnerId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
    inboundType: [{ required: true, message: "入库类型不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules } = toRefs(data);

function getList() {
  loading.value = true;
  listMaterialInbound(queryParams.value).then(response => {
    inboundList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function getPartnerOptions() {
  listPartner({ pageSize: 1000 }).then(response => {
    partnerOptions.value = response.rows;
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
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "添加物料入库";
}

function handleUpdate(row) {
  reset();
  const inboundId = row.id || ids.value;
  getMaterialInbound(inboundId).then(response => {
    form.value = response;
    open.value = true;
    title.value = "修改物料入库";
  });
}

function submitForm() {
  proxy.$refs["inboundRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateMaterialInbound(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addMaterialInbound(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function reset() {
  form.value = {
    id: undefined,
    orderId: undefined,
    orderNo: undefined,
    partnerId: undefined,
    inboundType: 1,
    warehouse: undefined,
    inboundDate: undefined,
    inspectResult: 0,
    remark: undefined
  };
  proxy.resetForm("inboundRef");
}

function handleDelete(row) {
  const inboundIds = row.id || ids.value;
  ElMessageBox.confirm('是否确认删除物料入库编号为"' + inboundIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delMaterialInbound(inboundIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function cancel() {
  open.value = false;
  reset();
}

getPartnerOptions();
getList();
</script>
