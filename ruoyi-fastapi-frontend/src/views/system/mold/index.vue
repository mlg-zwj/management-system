<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" label-width="80px">
      <el-form-item label="项目编号" prop="projectNo">
        <el-input
          v-model="queryParams.projectNo"
          placeholder="请输入项目编号"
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
      <el-form-item label="模具名称" prop="moldName">
        <el-input
          v-model="queryParams.moldName"
          placeholder="请输入模具名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="设计中" value="designing" />
          <el-option label="加工中" value="machining" />
          <el-option label="组装中" value="assembling" />
          <el-option label="已完成" value="completed" />
        </el-select>
      </el-form-item>
      <el-form-item label="项目" prop="projectId">
        <el-select v-model="queryParams.projectId" placeholder="选择项目" clearable style="width: 150px" @change="handleQuery">
          <el-option
            v-for="item in projectOptions"
            :key="item.id"
            :label="item.projectName"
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:mold:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:mold:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:mold:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Promotion" @click="handleLaunchRepair()" v-hasPermi="['system:repair:add']">发起整修</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="moldList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="项目编号" align="center" prop="projectNo" width="150" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="150" />
      <el-table-column label="模具名称" align="center" prop="moldName" min-width="200" :show-overflow-tooltip="true" />
      <el-table-column label="模具类型" align="center" prop="moldType" width="120" />
      <el-table-column label="穴数" align="center" prop="cavityNum" width="80" />
      <el-table-column label="材质" align="center" prop="material" width="100" />
      <el-table-column label="数量" align="center" prop="quantity" width="70" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status == null || scope.row.status === '' || scope.row.status === 'designing' || scope.row.status === '0' || scope.row.status === 0 || scope.row.status === '设计中'" type="primary">设计中</el-tag>
          <el-tag v-else-if="scope.row.status === 'machining' || scope.row.status === '1' || scope.row.status === 1 || scope.row.status === '加工中'" type="warning">加工中</el-tag>
          <el-tag v-else-if="scope.row.status === 'assembling' || scope.row.status === '2' || scope.row.status === 2 || scope.row.status === '组装中'" type="info">组装中</el-tag>
          <el-tag v-else-if="scope.row.status === 'completed' || scope.row.status === '3' || scope.row.status === 3 || scope.row.status === '已完成'" type="success">已完成</el-tag>
          <el-tag v-else type="info">{{ scope.row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优先级" align="center" prop="priority" width="80" />
      <el-table-column label="计划开始" align="center" prop="plannedStartTime" width="120">
        <template #default="scope">{{ dateText(scope.row.plannedStartTime) }}</template>
      </el-table-column>
      <el-table-column label="计划完成" align="center" prop="plannedEndTime" width="120">
        <template #default="scope">{{ dateText(scope.row.plannedEndTime) }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleDetail(scope.row)" v-hasPermi="['system:mold:query']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:mold:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:mold:remove']" />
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

    <el-dialog :title="title" v-model="open" width="820px" append-to-body>
      <el-form ref="moldRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联项目" prop="projectId">
              <el-select
                v-model="form.projectId"
                placeholder="请选择项目"
                style="width: 100%"
                filterable
                clearable
                @change="handleProjectChange"
              >
                <el-option v-for="item in projectOptions" :key="item.id" :label="projectOptionLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号">
              <el-input :model-value="selectedProjectNo" disabled />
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
              <el-input v-model="form.moldType" placeholder="请输入模具类型" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="穴数" prop="cavityNum">
              <el-input-number v-model="form.cavityNum" :min="0" style="width: 100%" />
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
              <el-input-number v-model="form.weight" :precision="2" :min="0" style="width: 100%" />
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
              <el-input-number v-model="form.quantity" :min="1" style="width: 100%" />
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
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%" @change="handleStatusChange">
                <el-option label="设计中" value="designing" />
                <el-option label="加工中" value="machining" />
                <el-option label="组装中" value="assembling" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-input-number v-model="form.priority" :min="0" style="width: 100%" />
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
              <el-select v-model="form.assemblyStatus" placeholder="请选择" style="width: 100%" :disabled="form.status !== 'assembling'" @change="handleAssemblyStatusChange">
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
            <el-form-item label="计划开始" prop="plannedStartTime">
              <el-date-picker v-model="form.plannedStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="plannedEndTime">
              <el-date-picker v-model="form.plannedEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际完成" prop="actualEndTime">
              <el-date-picker v-model="form.actualEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生产完成" prop="productionEndTime">
              <el-date-picker v-model="form.productionEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="发起整修单" v-model="launchRepairOpen" width="520px" append-to-body>
      <el-form ref="launchRepairRef" :model="launchRepairForm" :rules="launchRepairRules" label-width="100px">
        <el-form-item label="模具" prop="moldId">
          <el-select v-model="launchRepairForm.moldId" placeholder="请选择模具" style="width: 100%" clearable filterable>
            <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-alert title="确定后会新增一条整修单，并可直接跳转到整修单列表查看刚创建的数据。" type="info" :closable="false" show-icon />
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitLaunchRepair">确定</el-button>
          <el-button @click="cancelLaunchRepair">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Mold">
import { computed, onMounted, ref,reactive,toRefs } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { addMold, delMold, getMold, listMold, updateMold } from "@/api/system/mold";
import { listProject } from "@/api/system/project";
import { addRepair as createRepairOrder } from "@/api/system/repair";
import { parseTime } from "@/utils/ruoyi";

const { proxy } = getCurrentInstance();

const moldList = ref([]);
const moldOptions = ref([]);
const projectOptions = ref([]);
const open = ref(false);
const launchRepairOpen = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const router = useRouter();

const queryRef = ref();
const moldRef = ref();
const launchRepairRef = ref();

const queryParams = ref(newQuery());
const form = ref(newForm());
const launchRepairForm = ref(newLaunchRepairForm());

const statusOptions = [
  { label: "设计中", value: "designing" },
  { label: "加工中", value: "machining" },
  { label: "组装中", value: "assembling" },
  { label: "已完成", value: "completed" },
];

const rules = {
  projectId: [{ required: true, message: "请选择关联项目", trigger: "change" }],
  moldNo: [{ required: true, message: "模具编号不能为空", trigger: "blur" }],
  moldName: [{ required: true, message: "模具名称不能为空", trigger: "blur" }],
  status: [{ required: true, message: "状态不能为空", trigger: "change" }],
};

const launchRepairRules = {
  moldId: [{ required: true, message: "请选择模具", trigger: "change" }],
};

const selectedProjectNo = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(form.value.projectId));
  return selectedProject?.projectNo ?? selectedProject?.project_no ?? form.value.projectNo ?? "";
});

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    projectNo: undefined,
    moldNo: undefined,
    moldName: undefined,
    status: undefined
  }
}
function newForm() {
  return {
    id: undefined,
    projectId: undefined,
    projectNo: undefined,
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
    status: "designing",
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualEndTime: undefined,
    productionEndTime: undefined,
    priority: undefined,
    assemblyStatus: undefined,
    isComplete: undefined,
    isOutsourced: 0,
    outsourceStatus: undefined,
    outsourceSupplierId: undefined,
    outsourceSupplierName: undefined,
    outsourceId: undefined,
    description: undefined,
  };
}
/** 查询模具列表 */
// function getList() {
//   loading.value = true;
//   listMold(queryParams.value).then(response => {
//     moldList.value = response.rows;
//     total.value = response.total;
//     loading.value = false;
//   }).catch(() => {
//     loading.value = false;
//   });
// }
async function getList() {
  loading.value = true;
  try {
    const res = await listMold(queryParams.value);
    moldList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

/** 搜索按钮操作 */
function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}
/** 重置按钮操作 */
// function resetQuery() {
//   proxy.resetForm("queryRef");
//   handleQuery();
// }
function resetQuery() {
  queryRef.value?.resetFields();
  queryParams.value = newQuery();
  handleQuery();
}
/** 多选框选中数据 */
// function handleSelectionChange(selection) {
//   ids.value = selection.map(item => item.id);
//   single.value = selection.length !== 1;
//   multiple.value = !selection.length;
// }
function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

/** 修改按钮操作 */
// function handleUpdate(row) {
//   reset();
//   const moldId = row.id || ids.value;
//   getMold(moldId).then(response => {
//     form.value = response;
//     if (form.value.plannedStartTime) form.value.plannedStartTime = parseTime(form.value.plannedStartTime, '{y}-{m}-{d}');
//     if (form.value.plannedEndTime) form.value.plannedEndTime = parseTime(form.value.plannedEndTime, '{y}-{m}-{d}');
//     if (form.value.actualEndTime) form.value.actualEndTime = parseTime(form.value.actualEndTime, '{y}-{m}-{d}');
//     if (form.value.productionEndTime) form.value.productionEndTime = parseTime(form.value.productionEndTime, '{y}-{m}-{d}');
//     open.value = true;
//     title.value = "修改模具";
//   });
// }
async function handleUpdate(row) {
  resetForm();
  await loadProjectOptions();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的模具数据");
    return;
  }
  const pickedRow = row || moldList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getMold(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  title.value = "修改模具";
  open.value = true;
}

/** 提交按钮 */
// function submitForm() {
//   proxy.$refs["moldRef"].validate(valid => {
//     if (valid) {
//       if (form.value.id != undefined) {
//         updateMold(form.value).then(response => {
//           ElMessage.success("修改成功");
//           open.value = false;
//           getList();
//         });
//       } else {
//         addMold(form.value).then(response => {
//           ElMessage.success("新增成功");
//           open.value = false;
//           getList();
//         });
//       }
//     }
//   });
// }
function handleStatusChange() {
  if (form.value.status !== 'assembling') {
    form.value.assemblyStatus = undefined
  }
}

function handleAssemblyStatusChange(value) {
  if (value === 2) {
    form.value.status = 'completed'
  }
}

function submitForm() {
  moldRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (form.value.id !== undefined) {
      await updateMold(form.value);
      ElMessage.success("修改成功");
    } else {
      await addMold(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}
/** 表单重置 */
function reset() {
  form.value = {
    id: undefined,
    projectId: undefined,
    projectNo: undefined,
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
    assemblyStatus: undefined,
    isOutsourced: 0,
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualEndTime: undefined,
    productionEndTime: undefined,
    priority: undefined,
    assemblyStatus: undefined,
    isComplete: undefined,
    isOutsourced: 0,
    outsourceStatus: undefined,
    outsourceSupplierId: undefined,
    outsourceSupplierName: undefined,
    outsourceId: undefined,
    description: undefined,
  };
}

function newLaunchRepairForm() {
  return {
    moldId: undefined,
  };
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {};
}

function num(value) {
  if (value === undefined || value === null || value === "") return undefined;
  const next = Number(value);
  return Number.isNaN(next) ? undefined : next;
}

function dateOf(value) {
  if (!value) return undefined;
  return typeof value === "string" ? value.slice(0, 10) : parseTime(value, "{y}-{m}-{d}");
}

function normalize(src = {}) {
  return {
    id: num(src.id),
    projectId: num(src.projectId ?? src.project_id),
    projectNo: src.projectNo ?? src.project_no,
    moldNo: src.moldNo ?? src.mold_no,
    moldName: src.moldName ?? src.mold_name,
    moldType: src.moldType ?? src.mold_type,
    cavityNum: num(src.cavityNum ?? src.cavity_num),
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    quantity: num(src.quantity),
    status: src.status ?? "designing",
    plannedStartTime: dateOf(src.plannedStartTime ?? src.planned_start_time),
    plannedEndTime: dateOf(src.plannedEndTime ?? src.planned_end_time),
    actualEndTime: dateOf(src.actualEndTime ?? src.actual_end_time),
    productionEndTime: dateOf(src.productionEndTime ?? src.production_end_time),
    priority: num(src.priority),
    assemblyStatus: num(src.assemblyStatus ?? src.assembly_status),
    isComplete: num(src.isComplete ?? src.is_complete),
    isOutsourced: num(src.isOutsourced ?? src.is_outsourced) ?? 0,
    outsourceStatus: src.outsourceStatus ?? src.outsource_status,
    outsourceSupplierId: src.outsourceSupplierId ?? src.outsource_supplier_id,
    outsourceSupplierName: src.outsourceSupplierName ?? src.outsource_supplier_name,
    outsourceId: src.outsourceId ?? src.outsource_id,
    description: src.description,
  };
}

function mergeDefined(base, extra) {
  const next = { ...base };
  Object.keys(extra || {}).forEach((key) => {
    if (extra[key] !== undefined) {
      next[key] = extra[key];
    }
  });
  return next;
}

function dateText(value) {
  return value ? parseTime(value, "{y}-{m}-{d}") : "";
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === value)?.label || "-";
}

function statusTag(value) {
  return (
    {
      designing: "primary",
      machining: "warning",
      assembling: "info",
      completed: "success",
    }[value] ?? "info"
  );
}

function projectOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no;
  const projectName = item?.projectName ?? item?.project_name;
  return [projectNo, projectName].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function moldOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no;
  const moldNo = item?.moldNo ?? item?.mold_no;
  const moldName = item?.moldName ?? item?.mold_name;
  return [projectNo, moldNo, moldName].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function generateRepairNo() {
  const now = new Date();
  const pad = (value, length = 2) => String(value).padStart(length, "0");
  return `RJ${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}${pad(now.getMilliseconds(), 3)}`;
}

async function promptToOpenRepairList(repairNo) {
  try {
    await ElMessageBox.confirm("整修单创建成功，是否立即跳转到整修单列表查看？", "提示", {
      confirmButtonText: "去查看",
      cancelButtonText: "留在当前页",
      type: "success",
    });
    await router.push({ path: "/abnormal/repair", query: { repairNo, t: Date.now() } });
  } catch {
    ElMessage.success("整修单创建成功");
  }
}

async function loadProjectOptions() {
  const res = await listProject({ pageNum: 1, pageSize: 1000 });
  projectOptions.value = res?.rows ?? [];
}

async function loadMoldOptions() {
  const res = await listMold({ pageNum: 1, pageSize: 1000 });
  moldOptions.value = res?.rows ?? [];
}

function resetForm() {
  moldRef.value?.resetFields();
  form.value = newForm();
}

function resetLaunchRepairForm() {
  launchRepairRef.value?.resetFields();
  launchRepairForm.value = newLaunchRepairForm();
}

// function handleAdd() {
//   reset();
//   open.value = true;
//   title.value = "添加模具";
// }
async function handleAdd() {
  resetForm();
  await loadProjectOptions();
  title.value = "新增模具";
  open.value = true;
}

async function handleDetail(row) {
  const moldId = row?.id ?? ids.value[0];
  if (!moldId) {
    ElMessage.warning("请选择一条需要查看的模具数据");
    return;
  }
  const moldIdText = String(moldId);
  try {
    if (router.hasRoute("MoldDetail")) {
      await router.push({ name: "MoldDetail", params: { moldId: moldIdText } });
      return;
    }
    await router.push(`/system/mold-detail/index/${moldIdText}`);
  } catch (error) {
    try {
      await router.push(`/system/mold-detail/index/${moldIdText}`);
    } catch {
      ElMessage.error("打开模具详情失败，请刷新页面后重试");
    }
  }
}

function handleProjectChange(value) {
  form.value.projectId = num(value);
}

async function handleLaunchRepair(row) {
  resetLaunchRepairForm();
  await loadMoldOptions();
  const selectedMoldId = num(row?.id ?? ids.value[0]);
  if (selectedMoldId) {
    launchRepairForm.value.moldId = selectedMoldId;
  }
  launchRepairOpen.value = true;
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const pickedRow =
    row ||
    moldList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.moldNo ||
    pickedRow?.moldNo ||
    rows.value.map((item) => item.moldNo || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的模具数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除模具编号为“${label}”的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delMold(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

function cancel() {
  open.value = false;
  resetForm();
}

/** 查询项目选项 */
function getProjectOptions() {
  listProject({ pageSize: 1000 }).then(response => {
    projectOptions.value = response.rows;
  });
}

getProjectOptions();
function cancelLaunchRepair() {
  launchRepairOpen.value = false;
  resetLaunchRepairForm();
}

function submitLaunchRepair() {
  launchRepairRef.value?.validate(async (valid) => {
    if (!valid) return;
    const selectedMold = moldOptions.value.find((item) => String(item.id) === String(launchRepairForm.value.moldId));
    if (!selectedMold?.projectId && !selectedMold?.project_id) {
      ElMessage.warning("当前模具未关联项目，无法发起整修");
      return;
    }
    const repairNo = generateRepairNo();
    await createRepairOrder({
      repairNo,
      targetLevel: 2,
      projectId: num(selectedMold.projectId ?? selectedMold.project_id),
      moldId: launchRepairForm.value.moldId,
      abnormalStage: 1,
      abnormalDesc: "由模具管理页面发起的整修单",
      priority: 1,
      repairLevel: 1,
      status: 1,
      isScheduleLocked: 0,
    });
    cancelLaunchRepair();
    await promptToOpenRepairList(repairNo);
  });
}

onMounted(getList);
</script>
