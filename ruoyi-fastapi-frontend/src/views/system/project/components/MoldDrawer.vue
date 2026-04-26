<template>
  <el-drawer
    :title="'关联模具 - ' + (projectNo || '')"
    v-model="visible"
    direction="rtl"
    size="60%"
    append-to-body
    @open="handleOpen"
    @close="handleClose"
  >
    <div class="app-container" style="padding-top: 0">
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5">
          <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:mold:add']">新增模具</el-button>
        </el-col>
        <el-col :span="1.5">
          <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:mold:remove']">删除模具</el-button>
        </el-col>
      </el-row>

      <el-table v-loading="loading" :data="moldList" @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column label="模具编号" align="center" prop="moldNo" width="140" />
        <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
        <el-table-column label="模具类型" align="center" prop="moldType" width="120" />
        <el-table-column label="穴数" align="center" prop="cavityNum" width="80" />
        <el-table-column label="材质" align="center" prop="material" width="120" />
        <el-table-column label="数量" align="center" prop="quantity" width="80" />
        <el-table-column label="状态" align="center" prop="status" width="90">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 0" type="info">待启动</el-tag>
            <el-tag v-else-if="scope.row.status === 1" type="primary">进行中</el-tag>
            <el-tag v-else-if="scope.row.status === 2" type="success">已完成</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="100" class-name="small-padding fixed-width">
          <template #default="scope">
            <el-tooltip content="删除模具" placement="top">
              <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:mold:remove']"></el-button>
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
    </div>

    <el-dialog title="新增模具" v-model="open" width="820px" append-to-body>
      <el-form ref="moldRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同编号">
              <el-input :model-value="contractNo" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号">
              <el-input :model-value="projectNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具编号" prop="moldNo">
              <el-input v-model="form.moldNo" placeholder="请输入模具编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具名称" prop="moldName">
              <el-input v-model="form.moldName" placeholder="请输入模具名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具类型" prop="moldType">
              <el-select v-model="form.moldType" placeholder="请选择模具类型" clearable style="width: 100%">
                <el-option v-for="item in moldTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="穴数" prop="cavityNum">
              <el-input-number v-model="form.cavityNum" :min="0" placeholder="请输入穴数" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="材质" prop="material">
              <el-input v-model="form.material" placeholder="请输入材质" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="form.weight" :precision="2" :min="0" placeholder="请输入重量" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="外形尺寸" prop="dimension">
              <el-input v-model="form.dimension" placeholder="例如 500x400x300" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="form.quantity" :min="1" placeholder="请输入数量" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="form.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="form.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="待启动" :value="0" />
                <el-option label="进行中" :value="1" />
                <el-option label="已完成" :value="2" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-input-number v-model="form.priority" :min="0" placeholder="请输入优先级" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否外协" prop="isOutsourced">
              <el-select v-model="form.isOutsourced" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="装配状态" prop="assemblyStatus">
              <el-select v-model="form.assemblyStatus" placeholder="请选择" style="width: 100%">
                <el-option label="未装配" :value="0" />
                <el-option label="装配中" :value="1" />
                <el-option label="装配完成" :value="2" />
                <el-option label="装配异常" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始时间" prop="plannedStartTime">
              <el-date-picker clearable v-model="form.plannedStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成时间" prop="plannedEndTime">
              <el-date-picker clearable v-model="form.plannedEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际开始时间" prop="actualStartTime">
              <el-date-picker clearable v-model="form.actualStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成时间" prop="actualEndTime">
              <el-date-picker clearable v-model="form.actualEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </el-drawer>
</template>

<script setup>
import { ref, reactive, toRefs, watch, computed } from 'vue';
import { listMold, addMold, delMold } from "@/api/system/mold";
import { ElMessage, ElMessageBox } from 'element-plus';

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  projectId: {
    type: Number,
    default: undefined
  },
  projectNo: {
    type: String,
    default: ''
  },
  contractNo: {
    type: String,
    default: ''
  }
});

const emit = defineEmits(['update:modelValue']);

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
});

const moldTypeOptions = [
  { label: '新模开发', value: '新模开发' },
  { label: '备模制作', value: '备模制作' },
  { label: '模具改模', value: '模具改模' },
  { label: '其他', value: '其他' },
];

const moldList = ref([]);
const loading = ref(false);
const total = ref(0);
const open = ref(false);
const ids = ref([]);
const multiple = ref(true);
const moldRef = ref(null);

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    projectId: undefined
  },
  rules: {
    moldNo: [{ required: true, message: "模具编号不能为空", trigger: "blur" }],
    moldName: [{ required: true, message: "模具名称不能为空", trigger: "blur" }],
    status: [{ required: true, message: "状态不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules } = toRefs(data);

function handleOpen() {
  if (props.projectId) {
    queryParams.value.projectId = props.projectId;
    getList();
  }
}

function handleClose() {
  moldList.value = [];
  ids.value = [];
  multiple.value = true;
}

function getList() {
  loading.value = true;
  listMold(queryParams.value).then(response => {
    moldList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function handleAdd() {
  reset();
  form.value.projectId = props.projectId;
  open.value = true;
}

function submitForm() {
  if (!moldRef.value) return;
  moldRef.value.validate(valid => {
    if (valid) {
      addMold(form.value).then(() => {
        ElMessage.success("新增成功");
        open.value = false;
        getList();
      });
    }
  });
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  multiple.value = !selection.length;
}

function handleDelete(row) {
  const moldIds = row.id || ids.value;
  ElMessageBox.confirm('是否确认删除选中的模具数据项？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delMold(moldIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function reset() {
  if (moldRef.value) {
    moldRef.value.resetFields();
  }
  form.value = {
    id: undefined,
    projectId: undefined,
    moldNo: undefined,
    moldName: undefined,
    moldType: undefined,
    cavityNum: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    quantity: undefined,
    status: 0,
    priority: undefined,
    assemblyStatus: 0,
    isOutsourced: 0,
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualStartTime: undefined,
    actualEndTime: undefined,
    description: undefined
  };
}

watch(() => props.projectId, (newVal) => {
  if (visible.value && newVal) {
    queryParams.value.projectId = newVal;
    queryParams.value.pageNum = 1;
    getList();
  }
});
</script>
