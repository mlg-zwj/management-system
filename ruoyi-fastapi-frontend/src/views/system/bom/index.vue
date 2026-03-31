<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="BOM编号" prop="bomNo">
        <el-input
          v-model="queryParams.bomNo"
          placeholder="请输入BOM编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料名称" prop="materialName">
        <el-input
          v-model="queryParams.materialName"
          placeholder="请输入物料名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="模具" prop="moldId">
        <el-select v-model="queryParams.moldId" placeholder="选择模具" clearable style="width: 200px" @change="handleQuery">
          <el-option
            v-for="item in moldOptions"
            :key="item.id"
            :label="item.moldName"
            :value="item.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:bom:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['system:bom:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:bom:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="bomList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="BOM编号" align="center" prop="bomNo" width="150" />
      <el-table-column label="模具" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="零件" align="center" prop="partName" :show-overflow-tooltip="true" />
      <el-table-column label="物料名称" align="center" prop="materialName" :show-overflow-tooltip="true" />
      <el-table-column label="规格" align="center" prop="specification" width="120" />
      <el-table-column label="需求数量" align="center" prop="quantity" width="80" />
      <el-table-column label="单位" align="center" prop="unit" width="60" />
      <el-table-column label="库存数量" align="center" prop="stockQuantity" width="80" />
      <el-table-column label="缺料数量" align="center" prop="shortageQuantity" width="80">
        <template #default="scope">
          <span :style="{ color: scope.row.shortageQuantity > 0 ? 'red' : 'green' }">
            {{ scope.row.shortageQuantity }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="采购状态" align="center" prop="isPurchased" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.isPurchased === 1" type="success">已采购</el-tag>
          <el-tag v-else type="danger">未采购</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="预计日期" align="center" prop="expectedDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="160" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['system:bom:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['system:bom:remove']"></el-button>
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

    <!-- 添加或修改BOM对话框 -->
    <el-dialog :title="title" v-model="open" width="800px" append-to-body>
      <el-form ref="bomRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="BOM编号" prop="bomNo">
              <el-input v-model="form.bomNo" placeholder="请输入BOM编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具" prop="moldId">
              <el-select v-model="form.moldId" placeholder="请选择模具" style="width: 100%" @change="handleMoldChange">
                <el-option
                  v-for="item in moldOptions"
                  :key="item.id"
                  :label="item.moldName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联零件" prop="partId">
              <el-select v-model="form.partId" placeholder="请选择零件(可选)" clearable style="width: 100%">
                <el-option
                  v-for="item in currentPartOptions"
                  :key="item.id"
                  :label="item.partName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料名称" prop="materialId">
              <el-select
                v-model="form.materialId"
                placeholder="请选择物料"
                style="width: 100%"
                filterable
                clearable
                @change="handleMaterialChange"
              >
                <el-option
                  v-for="item in materialOptions"
                  :key="item.id"
                  :label="item.materialName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input v-model="form.specification" placeholder="规格型号" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="form.unit" placeholder="KG/PCS/SET" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求数量" prop="quantity">
              <el-input-number v-model="form.quantity" :precision="3" :min="0.001" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存数量" prop="stockQuantity">
              <el-input-number v-model="form.stockQuantity" :precision="3" :min="0" style="width: 100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否已采购" prop="isPurchased">
              <el-radio-group v-model="form.isPurchased">
                <el-radio :label="0">否</el-radio>
                <el-radio :label="1">是</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="到货日期" prop="expectedDate">
              <el-date-picker
                v-model="form.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="预计到货日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="form.remark" type="textarea" placeholder="请输入内容" />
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
  </div>
</template>

<script setup name="Bom">
import { listBom, getBom, delBom, addBom, updateBom } from "@/api/system/bom";
import { listMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import { listMaterial } from "@/api/master/material";
import { ref, reactive, toRefs, getCurrentInstance, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();

const bomList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

const moldOptions = ref([]);
const allPartOptions = ref([]);
const currentPartOptions = ref([]);
const materialOptions = ref([]);

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    bomNo: undefined,
    materialName: undefined,
    moldId: undefined
  },
  rules: {
    bomNo: [{ required: true, message: "BOM编号不能为空", trigger: "blur" }],
    moldId: [{ required: true, message: "关联模具不能为空", trigger: "change" }],
    materialName: [{ required: true, message: "物料名称不能为空", trigger: "blur" }],
    quantity: [{ required: true, message: "数量不能为空", trigger: "blur" }]
  }
});

const { queryParams, form, rules } = toRefs(data);

/** 查询BOM列表 */
function getList() {
  loading.value = true;
  listBom(queryParams.value).then(response => {
    bomList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

/** 查询模具下拉库 */
function getMoldOptions() {
  listMold({ pageSize: 1000 }).then(response => {
    moldOptions.value = response.rows;
  });
}

/** 查询零件下拉库 */
function getPartOptions() {
  listPart({ pageSize: 5000 }).then(response => {
    allPartOptions.value = response.rows;
  });
}

/** 查询物料下拉库 */
function getMaterialOptions() {
  listMaterial({ pageNum: 1, pageSize: 1000 }).then(response => {
    materialOptions.value = response.rows;
  });
}

/** 物料选择变更 */
function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => item.id === materialId);
  if (selected) {
    form.value.materialName = selected.materialName;
    form.value.specification = selected.specification;
    form.value.unit = selected.unit;
    form.value.stockQuantity = selected.stockQuantity || 0;
  }
}

/** 当模具变化时，过滤零件列表 */
function handleMoldChange(val) {
  if (val) {
    currentPartOptions.value = allPartOptions.value.filter(p => p.moldId === val);
    // 如果当前选中的part不属于该模具，清空
    if (form.value.partId && !currentPartOptions.value.find(p => p.id === form.value.partId)) {
      form.value.partId = undefined;
    }
  } else {
    currentPartOptions.value = [];
    form.value.partId = undefined;
  }
}

/** 搜索按钮操作 */
function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

/** 重置按钮操作 */
function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

/** 多选框选中数据 */
function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

/** 新增按钮操作 */
function handleAdd() {
  reset();
  getMaterialOptions();
  // 自动生成BOM编号
  generateBomNo();
  open.value = true;
  title.value = "添加BOM";
}

/** 生成BOM编号 */
function generateBomNo() {
  // 查找当前最大的BOM编号
  let maxNo = 0;
  bomList.value.forEach(item => {
    if (item.bomNo && item.bomNo.startsWith('BOM')) {
      const num = parseInt(item.bomNo.substring(3));
      if (!isNaN(num) && num > maxNo) {
        maxNo = num;
      }
    }
  });
  // 生成新编号，格式为BOM001
  const newNo = maxNo + 1;
  form.value.bomNo = `BOM${String(newNo).padStart(3, '0')}`;
}

/** 修改按钮操作 */
function handleUpdate(row) {
  reset();
  const bomId = row.id || ids.value;
  getBom(bomId).then(response => {
    form.value = response;
    // 初始化零件下拉
    if (form.value.moldId) {
      currentPartOptions.value = allPartOptions.value.filter(p => p.moldId === form.value.moldId);
    }
    open.value = true;
    title.value = "修改BOM";
  });
}

/** 提交按钮 */
function submitForm() {
  proxy.$refs["bomRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateBom(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addBom(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

/** 表单重置 */
function reset() {
  form.value = {
    id: undefined,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    materialId: undefined,
    materialName: undefined,
    specification: undefined,
    quantity: 1,
    unit: 'PCS',
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    remark: undefined
  };
  proxy.resetForm("bomRef");
  currentPartOptions.value = [];
}

/** 删除按钮操作 */
function handleDelete(row) {
  const bomIds = row.id || ids.value;
   ElMessageBox.confirm('是否确认删除BOM编号为"' + bomIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delBom(bomIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

/** 取消按钮 */
function cancel() {
  open.value = false;
  reset();
}

getMoldOptions();
getPartOptions();
getMaterialOptions();
getList();
</script>
