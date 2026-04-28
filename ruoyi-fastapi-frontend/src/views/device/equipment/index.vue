<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="设备编号" prop="equipmentCode">
        <el-input
          v-model="queryParams.equipmentCode"
          placeholder="请输入设备编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="设备名称" prop="equipmentName">
        <el-input
          v-model="queryParams.equipmentName"
          placeholder="请输入设备名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="类别" prop="category">
        <el-input
          v-model="queryParams.category"
          placeholder="请输入类别"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 150px">
          <el-option label="正常" :value="1" />
          <el-option label="维护中" :value="2" />
          <el-option label="停用" :value="3" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="toolbar-row mb8">
      <div class="toolbar-left">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:equipment:add']">
          新增
        </el-button>
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['system:equipment:edit']">
          修改
        </el-button>
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:equipment:remove']">
          删除
        </el-button>
      </div>
      <div class="toolbar-right">
        <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
        <el-dropdown @command="handleExportCommand" v-hasPermi="['system:equipment:list']">
          <el-button type="warning" icon="Download">
            导出
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="page">导出当前页</el-dropdown-item>
              <el-dropdown-item command="selected" :disabled="multiple">导出选中</el-dropdown-item>
              <el-dropdown-item command="all">导出全部</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <el-table v-loading="loading" :data="equipmentList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="序号" align="center" type="index" width="60" />
      <el-table-column label="设备编号" align="center" prop="equipmentCode" width="120" />
      <el-table-column label="类别" align="center" prop="category" width="120" show-overflow-tooltip />
      <el-table-column label="设备名称" align="center" prop="equipmentName" min-width="150" show-overflow-tooltip />
      <el-table-column label="产能" align="center" prop="productionCapacity" width="80" />
      <el-table-column label="品牌" align="center" prop="brand" width="80" show-overflow-tooltip />
      <el-table-column label="系统软件" align="center" prop="systemSoftware" width="100" show-overflow-tooltip />
      <el-table-column label="机台行程" align="center" prop="travelRange" width="100" show-overflow-tooltip />
      <el-table-column label="设备型号" align="center" prop="model" width="100" show-overflow-tooltip />
      <el-table-column label="使用部门" align="center" prop="department" width="100" show-overflow-tooltip />
      <el-table-column label="状态" align="center" prop="status" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.status === 1" type="success">正常</el-tag>
          <el-tag v-else-if="row.status === 2" type="warning">维护中</el-tag>
          <el-tag v-else-if="row.status === 3" type="danger">停用</el-tag>
          <el-tag v-else>-</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="当前故障时间" align="center" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">
          {{ row.activeFaultStartTime || row.activeFaultEndTime ? formatFaultWindow(row.activeFaultStartTime, row.activeFaultEndTime) : "-" }}
        </template>
      </el-table-column>
      <el-table-column label="启用年月" align="center" prop="commissionYearMonth" width="100" />
      <el-table-column label="加工精度" align="center" prop="machiningAccuracy" width="100" />
      <el-table-column label="可加工范围" align="center" prop="machiningRange" width="280" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="machining-range-inline">{{ formatMachiningRangeInline(row.machiningRange) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="140">
        <template #default="{ row }">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleDetail(row)" v-hasPermi="['system:equipment:query']" />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(row)" v-hasPermi="['system:equipment:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(row)" v-hasPermi="['system:equipment:remove']" />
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

    <el-dialog title="主资源详情" v-model="detailOpen" width="900px" append-to-body destroy-on-close>
      <el-skeleton :loading="detailLoading" animated>
        <template #template>
          <el-skeleton-item variant="rect" style="width: 100%; height: 320px" />
        </template>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="设备编号">{{ detailData.equipmentCode || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备名称">{{ detailData.equipmentName || '-' }}</el-descriptions-item>
          <el-descriptions-item label="类别">{{ detailData.category || '-' }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ statusText(detailData.status) }}</el-descriptions-item>
          <el-descriptions-item label="当前故障时间">
            {{ detailData.activeFaultStartTime || detailData.activeFaultEndTime ? formatFaultWindow(detailData.activeFaultStartTime, detailData.activeFaultEndTime) : '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="产能">{{ detailData.productionCapacity || '-' }}</el-descriptions-item>
          <el-descriptions-item label="品牌">{{ detailData.brand || '-' }}</el-descriptions-item>
          <el-descriptions-item label="系统软件">{{ detailData.systemSoftware || '-' }}</el-descriptions-item>
          <el-descriptions-item label="机台行程">{{ detailData.travelRange || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备型号">{{ detailData.model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="使用部门">{{ detailData.department || '-' }}</el-descriptions-item>
          <el-descriptions-item label="启用年月">{{ detailData.commissionYearMonth || '-' }}</el-descriptions-item>
          <el-descriptions-item label="加工精度">{{ detailData.machiningAccuracy || '-' }}</el-descriptions-item>
          <el-descriptions-item label="可加工工序">{{ processDisplay(detailData) }}</el-descriptions-item>
          <el-descriptions-item label="可加工范围" :span="2">{{ detailData.machiningRange || '-' }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">{{ detailData.remark || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-skeleton>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="detailOpen = false">关闭</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="equipmentRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="设备编号" prop="equipmentCode">
              <el-input v-model="form.equipmentCode" placeholder="请输入设备编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="类别" prop="category">
              <el-input v-model="form.category" placeholder="请输入类别" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="设备名称" prop="equipmentName">
              <el-input v-model="form.equipmentName" placeholder="请输入设备名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="产能" prop="productionCapacity">
              <el-input v-model="form.productionCapacity" placeholder="请输入产能" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="品牌" prop="brand">
              <el-input v-model="form.brand" placeholder="请输入品牌" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="系统软件" prop="systemSoftware">
              <el-input v-model="form.systemSoftware" placeholder="请输入系统软件" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="机台行程" prop="travelRange">
              <el-input v-model="form.travelRange" placeholder="请输入机台行程" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设备型号" prop="model">
              <el-input v-model="form.model" placeholder="请输入设备型号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="使用部门" prop="department">
              <el-input v-model="form.department" placeholder="请输入使用部门" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="正常" :value="1" />
                <el-option label="维护中" :value="2" />
                <el-option label="停用" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="启用年月" prop="commissionYearMonth">
              <el-input v-model="form.commissionYearMonth" placeholder="如：2024-01" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="加工精度" prop="machiningAccuracy">
              <el-input v-model="form.machiningAccuracy" placeholder="请输入加工精度" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="可加工范围" prop="machiningRange">
          <el-input v-model="form.machiningRange" type="textarea" :rows="2" placeholder="请输入可加工范围" />
        </el-form-item>
        <el-form-item label="可加工工序" prop="supportedProcessTypes">
          <div class="process-selector">
            <div v-if="form.supportedProcessTypes.length" class="process-tag-list">
              <el-tag
                v-for="processType in form.supportedProcessTypes"
                :key="processType"
                closable
                class="process-tag"
                @close="handleRemoveSupportedProcess(processType)"
              >
                {{ getProcessLabel(processType) }}
              </el-tag>
            </div>
            <div v-else class="process-empty">暂未关联工序</div>
            <el-select
              v-model="selectedProcessToAdd"
              filterable
              clearable
              placeholder="请选择可加工工序"
              style="width: 100%"
              no-data-text="无可添加的工序"
              @change="handleAddSupportedProcess"
            >
              <el-option
                v-for="item in availableProcessOptions"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </el-select>
          </div>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Equipment">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { parseTime } from '@/utils/ruoyi'
import { addEquipment, delEquipment, exportEquipment, getEquipment, listEquipment, updateEquipment } from '@/api/system/equipment'
import { listSkill } from '@/api/master/skill'

const queryRef = ref()
const equipmentRef = ref()
const loading = ref(false)
const showSearch = ref(true)
const equipmentList = ref([])
const selectedRows = ref([])
const ids = ref([])
const single = ref(true)
const multiple = ref(true)
const total = ref(0)
const open = ref(false)
const detailOpen = ref(false)
const detailLoading = ref(false)
const title = ref('')
const processOptions = ref([])
const selectedProcessToAdd = ref(undefined)

const queryParams = ref(createQueryParams())
const form = ref(createForm())
const detailData = ref(createDetailData())

const availableProcessOptions = computed(() => {
  const selected = new Set(form.value.supportedProcessTypes || [])
  return processOptions.value.filter((item) => !selected.has(item.value))
})

const rules = {
  equipmentCode: [{ required: true, message: '设备编号不能为空', trigger: 'blur' }],
  equipmentName: [{ required: true, message: '设备名称不能为空', trigger: 'blur' }],
  status: [{ required: true, message: '状态不能为空', trigger: 'change' }]
}

function createQueryParams() {
  return {
    pageNum: 1,
    pageSize: 10,
    equipmentCode: undefined,
    equipmentName: undefined,
    category: undefined,
    status: undefined
  }
}

function createForm() {
  return {
    id: undefined,
    equipmentCode: undefined,
    category: undefined,
    equipmentName: undefined,
    productionCapacity: undefined,
    brand: undefined,
    systemSoftware: undefined,
    travelRange: undefined,
    model: undefined,
    department: undefined,
    status: 1,
    commissionYearMonth: undefined,
    machiningAccuracy: undefined,
    machiningRange: undefined,
    supportedProcessTypes: [],
    remark: undefined
  }
}

function createDetailData() {
  return {
    ...createForm(),
    activeFaultStartTime: undefined,
    activeFaultEndTime: undefined
  }
}

function num(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function normalizeId(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  return String(value)
}

function normalizeProcessTypes(value) {
  if (Array.isArray(value)) {
    return [
      ...new Set(
        value
          .map((item) => {
            if (item && typeof item === 'object') {
              return item.value ?? item.operationNo ?? item.operation_no ?? item.name ?? item.label
            }
            return item
          })
          .map((item) => String(item ?? '').trim())
          .filter(Boolean)
      )
    ]
  }
  if (typeof value === 'string') {
    return [
      ...new Set(
        value
          .split(/[,\uff0c\u3001]/)
          .map((item) => item.trim())
          .filter(Boolean)
      )
    ]
  }
  return []
}

function normalizeEquipment(src = {}) {
  return {
    id: normalizeId(src.id ?? src.name ?? src.equipmentCode ?? src.equipment_code),
    equipmentCode: src.equipmentCode ?? src.equipment_code,
    category: src.category,
    equipmentName: src.equipmentName ?? src.equipment_name,
    productionCapacity: src.productionCapacity ?? src.production_capacity,
    brand: src.brand,
    systemSoftware: src.systemSoftware ?? src.system_software,
    travelRange: src.travelRange ?? src.travel_range,
    model: src.model,
    department: src.department,
    status: num(src.status) ?? 1,
    commissionYearMonth: src.commissionYearMonth ?? src.commission_year_month,
    machiningAccuracy: src.machiningAccuracy ?? src.machining_accuracy,
    machiningRange: src.machiningRange ?? src.machining_range,
    hasActiveFault: Boolean(src.hasActiveFault ?? src.has_active_fault),
    activeFaultStartTime: src.activeFaultStartTime ?? src.active_fault_start_time,
    activeFaultEndTime: src.activeFaultEndTime ?? src.active_fault_end_time,
    supportedProcessTypes: normalizeProcessTypes(src.supportedProcessTypes ?? src.supported_process_types),
    remark: src.remark
  }
}

function mergeDefined(base, extra) {
  const next = { ...base }
  Object.keys(extra || {}).forEach((key) => {
    if (extra[key] !== undefined) {
      next[key] = extra[key]
    }
  })
  return next
}

function formatDateTime(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}') || '-' : '-'
}

function formatFaultWindow(startTime, endTime) {
  if (!startTime && !endTime) {
    return '-'
  }
  return `${formatDateTime(startTime)} ~ ${formatDateTime(endTime)}`
}

function statusText(status) {
  if (status === 2) {
    return '维护中'
  }
  if (status === 3) {
    return '停用'
  }
  return '正常'
}

function processDisplay(row = {}) {
  const values = row.supportedProcessTypes || []
  return values.length ? values.map((item) => getProcessLabel(item)).join('、') : '-'
}

function formatMachiningRangeInline(value) {
  const text = String(value || '').trim()
  if (!text) {
    return '-'
  }
  return text
    .replace(/[\r\n]+/g, ' ')
    .replace(/\s*,\s*/g, ', ')
    .replace(/\s+/g, ' ')
    .trim()
}

async function getList() {
  loading.value = true
  try {
    const res = await listEquipment(queryParams.value)
    equipmentList.value = (res?.rows ?? []).map((item) => normalizeEquipment(item))
    total.value = res?.total ?? 0
  } finally {
    loading.value = false
  }
}

async function loadProcessOptions() {
  const res = await listSkill({ pageNum: 1, pageSize: 1000 })
  const seen = new Set()
  processOptions.value = (res?.rows ?? [])
    .map((item) => {
      const value = String(item.name ?? item.skillName ?? item.skill_name ?? '').trim()
      const label = String(item.name ?? item.skillName ?? item.skill_name ?? value).trim()
      return { value, label }
    })
    .filter((item) => {
      if (!item.value || seen.has(item.value)) {
        return false
      }
      seen.add(item.value)
      return true
    })
}

function getProcessLabel(processType) {
  return processOptions.value.find((item) => item.value === processType)?.label || processType
}

function handleAddSupportedProcess(value) {
  if (!value) {
    return
  }
  if (form.value.supportedProcessTypes.includes(value)) {
    selectedProcessToAdd.value = undefined
    ElMessage.warning('该工序已关联')
    return
  }
  form.value.supportedProcessTypes = [...form.value.supportedProcessTypes, value]
  selectedProcessToAdd.value = undefined
}

function handleRemoveSupportedProcess(value) {
  form.value.supportedProcessTypes = (form.value.supportedProcessTypes || []).filter((item) => item !== value)
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  queryRef.value?.resetFields()
  queryParams.value = createQueryParams()
  handleQuery()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  ids.value = selection.map((item) => item.id)
  single.value = selection.length !== 1
  multiple.value = selection.length === 0
}

function resetForm() {
  equipmentRef.value?.resetFields()
  form.value = createForm()
  selectedProcessToAdd.value = undefined
}

function handleAdd() {
  resetForm()
  open.value = true
  title.value = '新增主资源'
}

async function handleDetail(row) {
  const id = row?.id ?? ids.value[0]
  if (!id) {
    ElMessage.warning('请选择一条需要查看的主资源数据')
    return
  }
  detailLoading.value = true
  detailOpen.value = true
  detailData.value = createDetailData()
  try {
    const response = await getEquipment(id)
    detailData.value = mergeDefined(createDetailData(), normalizeEquipment(response?.data ?? response?.result ?? response ?? {}))
  } finally {
    detailLoading.value = false
  }
}

async function handleUpdate(row) {
  if (row && row.constructor?.name === 'MouseEvent') {
    row = undefined
  }
  resetForm()
  const id = row?.id ?? ids.value[0]
  if (!id) {
    ElMessage.warning('请选择一条需要修改的主资源数据')
    return
  }
  const pickedRow = row || equipmentList.value.find((item) => String(item.id) === String(id)) || selectedRows.value[0]
  const rowData = normalizeEquipment(pickedRow)
  const response = await getEquipment(id)
  const detail = normalizeEquipment(response?.data ?? response?.result ?? response ?? {})
  form.value = mergeDefined(mergeDefined(createForm(), rowData), detail)
  form.value.id = detail.id ?? rowData.id ?? id
  open.value = true
  title.value = '修改主资源'
}

function submitForm() {
  equipmentRef.value?.validate(async (valid) => {
    if (!valid) {
      return
    }
    const requestFn = form.value.id !== undefined ? updateEquipment : addEquipment
    await requestFn(form.value)
    ElMessage.success(form.value.id !== undefined ? '修改成功' : '新增成功')
    open.value = false
    getList()
  })
}

function resolveDeleteTarget(row) {
  const value = row?.id ?? ids.value.join(',')
  const pickedRow =
    row ||
    equipmentList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    selectedRows.value[0]
  const label =
    row?.equipmentCode ||
    pickedRow?.equipmentCode ||
    selectedRows.value.map((item) => item.equipmentCode || item.id).join('、') ||
    value
  return { value, label }
}

function handleDelete(row) {
  const { value, label } = resolveDeleteTarget(row)
  if (!value) {
    ElMessage.warning('请选择需要删除的主资源数据')
    return
  }
  ElMessageBox.confirm(`是否确认删除设备编号为“${label}”的数据项？`, '提示', {
    type: 'warning'
  })
    .then(() => delEquipment(value))
    .then(() => {
      ElMessage.success('删除成功')
      getList()
    })
    .catch(() => {})
}

function cancel() {
  open.value = false
  resetForm()
}

async function handleExportCommand(command) {
  if (command === 'selected' && !ids.value.length) {
    ElMessage.warning('请先勾选需要导出的主资源数据')
    return
  }
  const params = { ...queryParams.value, exportScope: command }
  if (command === 'selected') {
    params.ids = ids.value.join(',')
  }
  await exportEquipment(params, exportFilename(command))
}

function exportFilename(command) {
  const prefix = '主资源数据'
  const suffix = new Date().toLocaleDateString('zh-CN').replace(/\//g, '-')
  const scopeMap = { page: '当前页', selected: '选中', all: '全部' }
  return `${prefix}_${scopeMap[command] || '全部'}_${suffix}.xlsx`
}

onMounted(async () => {
  await Promise.all([getList(), loadProcessOptions()])
})
</script>

<style scoped>
.toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.process-selector {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.process-tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  min-height: 32px;
}

.process-tag {
  max-width: 100%;
}

.process-empty {
  min-height: 32px;
  line-height: 32px;
  color: var(--el-text-color-placeholder);
}

.machining-range-inline {
  display: inline-block;
  width: 100%;
  white-space: nowrap;
}
</style>
