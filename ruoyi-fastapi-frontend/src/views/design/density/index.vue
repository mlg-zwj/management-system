<template>
  <div class="app-container">
    <el-form :inline="true" :model="queryParams">
      <el-form-item label="材质">
        <el-input v-model="queryParams.materialMark" placeholder="请输入材质" clearable @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleQuery">查询</el-button>
        <el-button v-hasPermi="['design:density:add']" type="primary" plain @click="handleAdd">新增</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="rows">
      <el-table-column prop="materialMark" label="材质" min-width="180" />
      <el-table-column prop="density" label="密度" width="140" />
      <el-table-column prop="createdAt" label="创建时间" min-width="180" />
      <el-table-column prop="updatedAt" label="更新时间" min-width="180" />
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <el-button v-hasPermi="['design:density:edit']" link type="primary" @click="handleEdit(row)">编辑</el-button>
          <el-button v-hasPermi="['design:density:remove']" link type="danger" @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="open" title="材质密度" width="420px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="材质" prop="materialMark">
          <el-input v-model="form.materialMark" />
        </el-form-item>
        <el-form-item label="密度" prop="density">
          <el-input-number v-model="form.density" :min="0.0001" :precision="4" :step="0.0001" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="open = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="DesignDensity">
import { onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { addDesignDensity, delDesignDensity, getDesignDensity, listDesignDensity, updateDesignDensity } from "@/api/design/density";

const loading = ref(false);
const open = ref(false);
const rows = ref([]);
const total = ref(0);
const formRef = ref();

const queryParams = reactive({
  pageNum: 1,
  pageSize: 10,
  materialMark: "",
});

const form = reactive({
  id: undefined,
  materialMark: "",
  density: undefined,
});

const rules = {
  materialMark: [{ required: true, message: "请输入材质", trigger: "blur" }],
  density: [{ required: true, message: "请输入密度", trigger: "change" }],
};

function resetForm() {
  form.id = undefined;
  form.materialMark = "";
  form.density = undefined;
}

async function getList() {
  loading.value = true;
  try {
    const response = await listDesignDensity(queryParams);
    rows.value = response.rows || response.data?.rows || [];
    total.value = response.total || response.data?.total || 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.pageNum = 1;
  getList();
}

function handleAdd() {
  resetForm();
  open.value = true;
}

async function handleEdit(row) {
  const response = await getDesignDensity(row.id);
  const data = response.data || response;
  form.id = data.id;
  form.materialMark = data.materialMark;
  form.density = Number(data.density);
  open.value = true;
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确认删除材质 ${row.materialMark} 吗？`, "提示", { type: "warning" });
  await delDesignDensity(row.id);
  ElMessage.success("删除成功");
  await getList();
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (form.id) {
      await updateDesignDensity(form.id, { materialMark: form.materialMark, density: form.density });
    } else {
      await addDesignDensity({ materialMark: form.materialMark, density: form.density });
    }
    ElMessage.success("保存成功");
    open.value = false;
    await getList();
  });
}

onMounted(() => {
  getList();
});
</script>
