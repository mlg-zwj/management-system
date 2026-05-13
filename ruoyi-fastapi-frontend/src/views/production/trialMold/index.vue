<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="试模单号" prop="trialNo">
        <el-input
          v-model="queryParams.trialNo"
          placeholder="请输入试模单号"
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
      <el-form-item label="试模类型" prop="trialType">
        <el-select v-model="queryParams.trialType" placeholder="请选择" clearable style="width: 150px">
          <el-option label="首次试模" value="first" />
          <el-option label="改模试模" value="modify" />
          <el-option label="最终试模" value="final" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待试模" value="pending" />
          <el-option label="试模中" value="running" />
          <el-option label="试模成功" value="completed" />
          <el-option label="试模失败" value="failed" />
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
          v-hasPermi="['trial:mold:add']"
        >新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['trial:mold:remove']"
        >删除</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="trialList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="试模单号" align="center" prop="trialNo" width="180" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="150" />
      <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="试模类型" align="center" prop="trialType" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.trialType === 'first'" type="primary">首次试模</el-tag>
          <el-tag v-else-if="scope.row.trialType === 'modify'" type="warning">改模试模</el-tag>
          <el-tag v-else-if="scope.row.trialType === 'final'" type="success">最终试模</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="试模机台" align="center" prop="trialMachine" width="120" />
      <el-table-column label="试模材料" align="center" prop="trialMaterial" width="120" />
      <el-table-column label="试模数量" align="center" prop="trialQuantity" width="100" />
      <el-table-column label="试模日期" align="center" prop="trialDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.trialDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'pending'" type="info">待试模</el-tag>
          <el-tag v-else-if="scope.row.status === 'running'" type="warning">试模中</el-tag>
          <el-tag v-else-if="scope.row.status === 'completed'" type="success">试模成功</el-tag>
          <el-tag v-else type="danger">试模失败</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="设变影响" align="center" width="120">
        <template #default="scope">
          <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger">待复核</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="试模人" align="center" prop="trialByName" width="100" />
      <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="编辑" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['trial:mold:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="开始试模" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="VideoPlay" @click="handleStart(scope.row)" v-hasPermi="['trial:mold:execute']"></el-button>
          </el-tooltip>
          <el-tooltip content="完成试模" placement="top" v-if="scope.row.status === 'running'">
            <el-button link type="primary" icon="Check" @click="handleComplete(scope.row)" v-hasPermi="['trial:mold:execute']"></el-button>
          </el-tooltip>
          <el-tooltip content="发起交付" placement="top" v-if="scope.row.status === 'completed'">
            <el-button link type="warning" icon="Promotion" @click="handleLaunchDelivery(scope.row)"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['trial:mold:remove']"></el-button>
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
      <el-form ref="trialFormRef" :model="form" :rules="rules" label-width="100px">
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
            <el-form-item label="试模类型" prop="trialType">
              <el-select v-model="form.trialType" placeholder="请选择" style="width: 100%">
                <el-option label="首次试模" value="first" />
                <el-option label="改模试模" value="modify" />
                <el-option label="最终试模" value="final" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="试模机台" prop="trialMachine">
              <el-input v-model="form.trialMachine" placeholder="请输入试模机台" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="试模材料" prop="trialMaterial">
              <el-input v-model="form.trialMaterial" placeholder="请输入试模材料" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="试模数量" prop="trialQuantity">
              <el-input-number v-model="form.trialQuantity" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="试模日期" prop="trialDate">
              <el-date-picker
                v-model="form.trialDate"
                type="date"
                placeholder="选择日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="缺陷描述" prop="defectDescription">
          <el-input v-model="form.defectDescription" type="textarea" :rows="3" placeholder="请输入缺陷描述" />
        </el-form-item>
        <el-form-item label="改进建议" prop="improvementSuggestion">
          <el-input v-model="form.improvementSuggestion" type="textarea" :rows="3" placeholder="请输入改进建议" />
        </el-form-item>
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

    <el-dialog title="完成试模" v-model="completeOpen" width="560px" append-to-body>
      <el-form ref="completeRef" :model="completeForm" :rules="completeRules" label-width="100px">
        <el-form-item label="试模结果" prop="passed">
          <el-radio-group v-model="completeForm.passed">
            <el-radio :label="true">通过</el-radio>
            <el-radio :label="false">失败</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="结果说明" prop="trialResult">
          <el-input v-model="completeForm.trialResult" type="textarea" :rows="4" placeholder="请输入试模结果或问题描述" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="completeForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitComplete">确 定</el-button>
          <el-button @click="completeOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="TrialMold">
import { listTrialMold, getTrialMold, addTrialMold, updateTrialMold, delTrialMold, startTrial, completeTrial } from "@/api/production/trialMold";
import { listMold } from "@/api/system/mold";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const trialList = ref([]);
const moldOptions = ref([]);
const open = ref(false);
const completeOpen = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const ids = ref([]);
const multiple = ref(true);
const currentCompleteId = ref(undefined);

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    trialNo: undefined,
    moldNo: undefined,
    trialType: undefined,
    status: undefined
  },
  form: {},
  completeForm: {
    passed: true,
    trialResult: undefined,
    remark: undefined
  }
});

const { queryParams, form, completeForm } = toRefs(data);

const rules = {
  moldId: [
    { required: true, message: "模具不能为空", trigger: "change" }
  ],
  trialType: [
    { required: true, message: "试模类型不能为空", trigger: "change" }
  ]
};

const completeRules = {
  trialResult: [{ required: true, message: "结果说明不能为空", trigger: "blur" }]
};

function getList() {
  loading.value = true;
  return listTrialMold(queryParams.value).then(response => {
    trialList.value = response.rows;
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
    trialType: undefined,
    trialMachine: undefined,
    trialMaterial: undefined,
    trialQuantity: 0,
    trialDate: undefined,
    defectDescription: undefined,
    improvementSuggestion: undefined,
    remark: undefined
  };
  proxy.resetForm("trialFormRef");
}

function resetCompleteForm() {
  completeForm.value = {
    passed: true,
    trialResult: undefined,
    remark: undefined
  };
  proxy.resetForm("completeRef");
}

function handleAdd() {
  resetForm();
  getMoldList();
  open.value = true;
  title.value = "新增试模记录";
}

function handleUpdate(row) {
  resetForm();
  getMoldList();
  getTrialMold(row.id).then(response => {
    form.value = response;
    open.value = true;
    title.value = "修改试模记录";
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
  proxy.$refs["trialFormRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateTrialMold(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addTrialMold(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function handleStart(row) {
  ElMessageBox.confirm('确认开始试模?', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return startTrial(row.id);
  }).then(() => {
    getList();
    ElMessage.success("操作成功");
  }).catch(() => {});
}

function handleComplete(row) {
  currentCompleteId.value = row.id;
  resetCompleteForm();
  completeOpen.value = true;
}

function submitComplete() {
  proxy.$refs["completeRef"].validate(valid => {
    if (!valid) return;
    completeTrial(currentCompleteId.value, completeForm.value).then((response) => {
      completeOpen.value = false;
      getList();
      if (response?.data?.repairOrderNo) {
        ElMessage.success(`试模失败，已自动生成整修单：${response.data.repairOrderNo}`);
        return;
      }
      ElMessage.success("操作成功");
    });
  });
}

function handleLaunchDelivery(row) {
  router.push({
    path: '/production/delivery',
    query: {
      moldId: row.moldId,
      moldNo: row.moldNo,
      moldName: row.moldName
    }
  });
}

function handleDelete(row) {
  const trialIds = row.id || ids.value.join(',');
  ElMessageBox.confirm('是否确认删除选中的试模记录?', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delTrialMold(trialIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

onMounted(() => {
  if (route.query.autoOpen === '1' && route.query.trialId) {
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
    title.value = "新增试模记录";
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
  const trialId = Number(route.query.trialId);
  if (!trialId) {
    return;
  }
  const detailResponse = await getTrialMold(trialId);
  const detail = detailResponse?.data || detailResponse;
  const trialNo = detail?.trialNo ?? detail?.trial_no;
  if (!trialNo) {
    return;
  }
  queryParams.value.trialNo = trialNo;
  queryParams.value.pageNum = 1;
  await getList();
  const nextQuery = { ...route.query };
  delete nextQuery.autoOpen;
  delete nextQuery.trialId;
  await router.replace({
    path: route.path,
    query: nextQuery
  });
}

watch(
  () => `${route.query.t ?? ''}-${route.query.trialId ?? ''}-${route.query.autoOpen ?? ''}-${route.query.moldNo ?? ''}-${route.query.status ?? ''}`,
  async () => {
    if (route.query.autoOpen === '1' && route.query.trialId) {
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
