<template>
  <div class="app-container scrap-inventory-page">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="闲置类型" prop="scrapCategory">
        <el-select v-model="queryParams.scrapCategory" placeholder="请选择闲置类型" clearable style="width: 150px">
          <el-option v-for="item in scrapCategoryOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="物料种类" prop="materialCategory">
        <el-select v-model="queryParams.materialCategory" placeholder="请选择物料种类" clearable style="width: 150px">
          <el-option v-for="item in materialCategoryFilterOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="闲置编号" prop="scrapNo">
        <el-input
          v-model="queryParams.scrapNo"
          placeholder="请输入闲置编号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料" prop="materialKeyword">
        <el-input
          v-model="queryParams.materialKeyword"
          placeholder="编号/名称/材质"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 140px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['material:scrap:add']">
          新增闲置
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['material:scrap:edit']">
          修改
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['material:scrap:remove']">
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="scrapList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="闲置编号" prop="scrapNo" min-width="150" />
      <el-table-column label="闲置类型" width="110" align="center">
        <template #default="{ row }">
          <el-tag :type="row.scrapCategory === 'steel_scrap' ? 'success' : 'info'">
            {{ labelScrapCategory(row.scrapCategory) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="物料种类" width="100" align="center" prop="materialCategoryLabel" />
      <el-table-column label="物料编码" prop="materialNo" min-width="120" />
      <el-table-column label="物料名称" prop="materialName" min-width="150" show-overflow-tooltip />
      <el-table-column label="材质" prop="materialMark" width="110" />
      <el-table-column label="规格/尺寸" min-width="190" show-overflow-tooltip>
        <template #default="{ row }">
          <span>{{ formatSpec(row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="单位" prop="unit" width="70" align="center" />
      <el-table-column label="总数量" prop="quantity" width="90" align="right" />
      <el-table-column label="可用" prop="availableQuantity" width="90" align="right" />
      <el-table-column label="占用" prop="reservedQuantity" width="90" align="right" />
      <el-table-column label="已用" prop="usedQuantity" width="90" align="right" />
      <el-table-column label="仓库/库位" min-width="150" show-overflow-tooltip>
        <template #default="{ row }">
          <span>{{ [row.warehouse, row.location].filter(Boolean).join(" / ") || "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ labelStatus(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" icon="View" @click="handleDetail(row)" v-hasPermi="['material:scrap:query']" />
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['material:scrap:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(row)" v-hasPermi="['material:scrap:remove']" />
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

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="scrapRef" :model="form" :rules="rules" label-width="96px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="闲置类型" prop="scrapCategory">
              <el-select v-model="form.scrapCategory" placeholder="请选择闲置类型" style="width: 100%" @change="handleScrapCategoryChange">
                <el-option v-for="item in scrapCategoryOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料种类" prop="materialCategory">
              <el-select v-model="form.materialCategory" placeholder="请选择物料种类" style="width: 100%" @change="handleMaterialCategoryChange">
                <el-option v-for="item in materialCategoryFilterOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料编码" prop="materialNo">
              <el-input v-model="form.materialNo" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料名称" prop="materialName">
              <el-input v-model="form.materialName" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="材质" prop="materialMark">
              <el-input v-model="form.materialMark" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="规格" prop="specification">
              <el-input v-model="form.specification" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="长" prop="length">
              <el-input-number v-model="form.length" :min="0" :precision="3" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="宽" prop="width">
              <el-input-number v-model="form.width" :min="0" :precision="3" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="高/厚" prop="height">
              <el-input-number v-model="form.height" :min="0" :precision="3" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="重量" prop="weight">
              <el-input-number v-model="form.weight" :min="0" :precision="3" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="form.unit" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="总数量" prop="quantity">
              <el-input-number v-model="form.quantity" :min="0" :precision="3" controls-position="right" style="width: 100%" @change="syncAvailableQuantity" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="可用" prop="availableQuantity">
              <el-input-number v-model="form.availableQuantity" :min="0" :precision="3" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" style="width: 100%">
                <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="仓库" prop="warehouse">
              <el-input v-model="form.warehouse" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库位" prop="location">
              <el-input v-model="form.location" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="来源批次" prop="sourceBatchNo">
              <el-input v-model="form.sourceBatchNo" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="来源批次ID" prop="sourceBatchId">
              <el-input-number v-model="form.sourceBatchId" :min="0" :precision="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="form.remark" type="textarea" :rows="3" maxlength="300" show-word-limit />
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

    <el-dialog title="闲置库存详情" v-model="detailOpen" width="860px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="闲置编号">{{ detail.scrapNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="闲置类型">{{ labelScrapCategory(detail.scrapCategory) }}</el-descriptions-item>
        <el-descriptions-item label="物料种类">{{ detail.materialCategoryLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="物料编码">{{ detail.materialNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="物料名称">{{ detail.materialName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="材质">{{ detail.materialMark || "-" }}</el-descriptions-item>
        <el-descriptions-item label="规格/尺寸" :span="2">{{ formatSpec(detail) }}</el-descriptions-item>
        <el-descriptions-item label="总数量">{{ detail.quantity ?? 0 }}</el-descriptions-item>
        <el-descriptions-item label="可用数量">{{ detail.availableQuantity ?? 0 }}</el-descriptions-item>
        <el-descriptions-item label="占用数量">{{ detail.reservedQuantity ?? 0 }}</el-descriptions-item>
        <el-descriptions-item label="已用数量">{{ detail.usedQuantity ?? 0 }}</el-descriptions-item>
        <el-descriptions-item label="仓库">{{ detail.warehouse || "-" }}</el-descriptions-item>
        <el-descriptions-item label="库位">{{ detail.location || "-" }}</el-descriptions-item>
        <el-descriptions-item label="来源批次">{{ detail.sourceBatchNo || detail.sourceBatchId || "-" }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ labelStatus(detail.status) }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detail.remark || "-" }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup name="ScrapInventory">
import { getCurrentInstance, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addScrapInventory,
  delScrapInventory,
  getScrapInventory,
  listScrapInventory,
  updateScrapInventory
} from "@/api/warehouse/scrapInventory";

const { proxy } = getCurrentInstance();

const scrapCategoryOptions = [
  { label: "钢料闲置", value: "steel_scrap" },
  { label: "五金闲置", value: "hardware_scrap" }
];
const materialCategoryFilterOptions = [
  { label: "钢料", value: "steel_plate" },
  { label: "五金", value: "hardware_standard" }
];
const statusOptions = [
  { label: "可用", value: "available" },
  { label: "已占用", value: "reserved" },
  { label: "已使用", value: "used" },
  { label: "耗尽", value: "depleted" },
  { label: "停用", value: "disabled" }
];

const loading = ref(false);
const showSearch = ref(true);
const scrapList = ref([]);
const total = ref(0);
const open = ref(false);
const detailOpen = ref(false);
const title = ref("");
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const detail = ref({});
const scrapRef = ref(null);
const queryRef = ref(null);

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    scrapCategory: undefined,
    materialCategory: undefined,
    scrapNo: undefined,
    materialKeyword: undefined,
    status: undefined
  },
  form: {},
  rules: {
    scrapCategory: [{ required: true, message: "请选择闲置类型", trigger: "change" }],
    materialCategory: [{ required: true, message: "请选择物料种类", trigger: "change" }],
    materialName: [{ required: true, message: "请输入物料名称", trigger: "blur" }],
    quantity: [{ required: true, message: "请输入总数量", trigger: "blur" }]
  }
});
const { queryParams, form, rules } = toRefs(data);

function defaultForm() {
  return {
    id: undefined,
    scrapCategory: "steel_scrap",
    materialCategory: "steel_plate",
    materialId: undefined,
    materialNo: undefined,
    materialName: "",
    materialMark: "",
    specification: "",
    length: undefined,
    width: undefined,
    height: undefined,
    weight: undefined,
    unit: "PCS",
    quantity: 1,
    availableQuantity: 1,
    reservedQuantity: 0,
    usedQuantity: 0,
    sourceBatchId: undefined,
    sourceBatchNo: "",
    sourceInboundDetailId: undefined,
    warehouse: "",
    location: "",
    status: "available",
    remark: ""
  };
}

function normalizeRow(source = {}) {
  return {
    id: source.id,
    scrapNo: source.scrapNo ?? source.scrap_no ?? "",
    scrapCategory: source.scrapCategory ?? source.scrap_category ?? "",
    materialCategory: source.materialCategory ?? source.material_category ?? "",
    materialCategoryLabel: source.materialCategoryLabel ?? source.material_category_label ?? "",
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no ?? "",
    materialName: source.materialName ?? source.material_name ?? "",
    materialMark: source.materialMark ?? source.material_mark ?? "",
    specification: source.specification ?? "",
    length: source.length,
    width: source.width,
    height: source.height,
    weight: source.weight,
    unit: source.unit ?? "",
    quantity: source.quantity ?? 0,
    availableQuantity: source.availableQuantity ?? source.available_quantity ?? 0,
    reservedQuantity: source.reservedQuantity ?? source.reserved_quantity ?? 0,
    usedQuantity: source.usedQuantity ?? source.used_quantity ?? 0,
    sourceBatchId: source.sourceBatchId ?? source.source_batch_id,
    sourceBatchNo: source.sourceBatchNo ?? source.source_batch_no ?? "",
    sourceInboundDetailId: source.sourceInboundDetailId ?? source.source_inbound_detail_id,
    warehouse: source.warehouse ?? "",
    location: source.location ?? "",
    status: source.status ?? "",
    remark: source.remark ?? ""
  };
}

function buildQuery() {
  const keyword = String(queryParams.value.materialKeyword || "").trim();
  return {
    pageNum: queryParams.value.pageNum,
    pageSize: queryParams.value.pageSize,
    scrapCategory: queryParams.value.scrapCategory,
    materialCategory: queryParams.value.materialCategory,
    scrapNo: queryParams.value.scrapNo,
    materialKeyword: keyword || undefined,
    status: queryParams.value.status
  };
}

function getList() {
  loading.value = true;
  listScrapInventory(buildQuery())
    .then((response) => {
      scrapList.value = (response.rows || []).map((item) => normalizeRow(item));
      total.value = Number(response.total || 0);
    })
    .finally(() => {
      loading.value = false;
    });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  queryRef.value?.resetFields();
  handleQuery();
}

function resetForm() {
  form.value = defaultForm();
  scrapRef.value?.clearValidate?.();
}

function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function handleAdd() {
  resetForm();
  title.value = "新增闲置库存";
  open.value = true;
}

function handleUpdate(row) {
  const scrapId = row?.id || ids.value[0];
  if (!scrapId) {
    ElMessage.warning("请选择需要修改的闲置库存");
    return;
  }
  getScrapInventory(scrapId).then((response) => {
    form.value = { ...defaultForm(), ...normalizeRow(response.data || response) };
    title.value = "修改闲置库存";
    open.value = true;
  });
}

function handleDetail(row) {
  getScrapInventory(row.id).then((response) => {
    detail.value = normalizeRow(response.data || response);
    detailOpen.value = true;
  });
}

function handleDelete(row) {
  const scrapIds = row?.id || ids.value.join(",");
  if (!scrapIds) {
    ElMessage.warning("请选择需要删除的闲置库存");
    return;
  }
  ElMessageBox.confirm(`是否确认删除闲置库存 ${scrapIds}？`, "提示", { type: "warning" }).then(() => {
    delScrapInventory(scrapIds).then(() => {
      ElMessage.success("删除成功");
      getList();
    });
  });
}

function submitForm() {
  scrapRef.value?.validate((valid) => {
    if (!valid) return;
    const payload = { ...form.value };
    const request = payload.id ? updateScrapInventory(payload.id, payload) : addScrapInventory(payload);
    request.then(() => {
      ElMessage.success(payload.id ? "修改成功" : "新增成功");
      open.value = false;
      getList();
    });
  });
}

function cancel() {
  open.value = false;
  resetForm();
}

function handleScrapCategoryChange(value) {
  form.value.materialCategory = value === "steel_scrap" ? "steel_plate" : "hardware_standard";
}

function handleMaterialCategoryChange(value) {
  form.value.scrapCategory = value === "steel_plate" ? "steel_scrap" : "hardware_scrap";
}

function syncAvailableQuantity() {
  if (!form.value.id) {
    form.value.availableQuantity = form.value.quantity;
  }
}

function labelScrapCategory(value) {
  return scrapCategoryOptions.find((item) => item.value === value)?.label || value || "-";
}

function labelStatus(value) {
  return statusOptions.find((item) => item.value === value)?.label || value || "-";
}

function statusTagType(value) {
  if (value === "available") return "success";
  if (value === "reserved") return "warning";
  if (value === "disabled") return "info";
  if (value === "used" || value === "depleted") return "danger";
  return "info";
}

function formatSpec(row = {}) {
  const dims = [row.length, row.width, row.height].filter((value) => value !== undefined && value !== null && value !== "");
  const sizeText = dims.length ? dims.join(" x ") : "";
  return [row.specification, sizeText, row.weight ? `${row.weight}KG` : ""].filter(Boolean).join(" / ") || "-";
}

getList();
</script>

<style scoped>
.scrap-inventory-page :deep(.el-input-number .el-input__inner) {
  text-align: left;
}
</style>
