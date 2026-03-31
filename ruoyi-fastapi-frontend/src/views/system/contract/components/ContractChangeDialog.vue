<template>
  <el-dialog :title="'合同变更记录 - ' + (contractNo || '')" v-model="visible" width="800px" append-to-body @open="handleOpen">
    <div class="mb10">
      <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:contract:edit']">新增变更</el-button>
    </div>

    <el-table v-loading="loading" :data="changeList" border stripe>
      <el-table-column label="变更类型" align="center" prop="changeType">
        <template #default="scope">
          <el-tag v-if="scope.row.changeType === 1">金额调整</el-tag>
          <el-tag v-else-if="scope.row.changeType === 2" type="warning">日期变更</el-tag>
          <el-tag v-else-if="scope.row.changeType === 3" type="info">条款修改</el-tag>
          <el-tag v-else type="info">其他</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="变更原因" align="center" prop="changeReason" show-overflow-tooltip />
      <el-table-column label="变更金额" align="center" prop="changeAmount">
        <template #default="scope">
          <span>{{ scope.row.changeAmount || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="变更日期" align="center" prop="changeDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.changeDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作人" align="center" prop="createdByName" width="100" />
    </el-table>

    <!-- 新增变更对话框 -->
    <el-dialog title="新增合同变更" v-model="addOpen" width="500px" append-to-body>
      <el-form ref="changeRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="变更类型" prop="changeType">
          <el-select v-model="form.changeType" placeholder="请选择变更类型" style="width: 100%">
            <el-option label="金额调整" :value="1" />
            <el-option label="日期变更" :value="2" />
            <el-option label="条款修改" :value="3" />
            <el-option label="其他" :value="4" />
          </el-select>
        </el-form-item>
        <el-form-item label="变更金额" prop="changeAmount">
          <el-input-number v-model="form.changeAmount" :precision="2" :step="0.1" placeholder="没有变动请填0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="变更日期" prop="changeDate">
          <el-date-picker clearable v-model="form.changeDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择变更日期" style="width: 100%" />
        </el-form-item>
        <el-form-item label="变更原因" prop="changeReason">
          <el-input v-model="form.changeReason" type="textarea" placeholder="请输入变更原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="addOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, toRefs, computed } from 'vue';
import { listContractChange, addContractChange } from "@/api/system/contract";
import { parseTime } from "@/utils/ruoyi";
import { ElMessage } from 'element-plus';

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  contractId: {
    type: [Number, String],
    default: undefined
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

const changeList = ref([]);
const loading = ref(false);
const addOpen = ref(false);

const data = reactive({
  form: {},
  rules: {
    changeType: [{ required: true, message: "变更类型不能为空", trigger: "change" }],
    changeDate: [{ required: true, message: "变更日期不能为空", trigger: "blur" }],
    changeReason: [{ required: true, message: "变更原因不能为空", trigger: "blur" }]
  }
});

const { form, rules } = toRefs(data);
const changeRef = ref(null);

function handleOpen() {
  if (props.contractId) {
    getList();
  }
}

function getList() {
  loading.value = true;
  listContractChange(props.contractId).then(response => {
    changeList.value = response;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function handleAdd() {
  reset();
  form.value.contractId = props.contractId;
  form.value.changeDate = parseTime(new Date(), '{y}-{m}-{d}');
  addOpen.value = true;
}

function submitForm() {
  if (changeRef.value) {
    changeRef.value.validate(valid => {
      if (valid) {
        addContractChange(form.value).then(response => {
          ElMessage.success("新增成功");
          addOpen.value = false;
          getList();
        });
      }
    });
  }
}

function reset() {
  form.value = {
    id: undefined,
    contractId: undefined,
    changeType: 1,
    changeReason: undefined,
    changeAmount: 0,
    changeDate: undefined
  };
  if (changeRef.value) {
    changeRef.value.resetFields();
  }
}
</script>
