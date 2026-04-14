<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="820px"
    class="mold-detail-dialog"
    append-to-body
    destroy-on-close
    @closed="handleClosed"
  >
    <el-form ref="partRef" :model="form" :rules="rules" label-width="110px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="关联模具" prop="moldId">
            <el-select v-model="form.moldId" disabled style="width: 100%">
              <el-option :label="moldOptionLabel" :value="form.moldId" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="模具编号">
            <el-input :model-value="moldNo" disabled />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="零件编号" prop="partNo">
            <el-input v-model="form.partNo" placeholder="请输入零件编号" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="零件名称" prop="partName">
            <el-input v-model="form.partName" placeholder="请输入零件名称" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="类别" prop="category">
            <el-input v-model="form.category" placeholder="例如 模仁" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="工艺路线" prop="processId">
            <el-select
              v-model="form.processId"
              placeholder="请选择工艺路线"
              style="width: 100%"
              filterable
              clearable
              @change="handleProcessChange"
            >
              <el-option
                v-for="item in processOptions"
                :key="item.id"
                :label="item.processName"
                :value="String(item.id)"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="零件状态" prop="status">
            <el-select v-model="form.status" placeholder="请选择零件状态" style="width: 100%">
              <el-option label="待加工" value="pending" />
              <el-option label="加工中" value="machining" />
              <el-option label="缺程序单" value="missing_program" />
              <el-option label="已完成" value="completed" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="材质" prop="material">
            <el-input v-model="form.material" placeholder="请输入材质" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="重量(KG)" prop="weight">
            <el-input-number v-model="form.weight" :precision="2" :min="0" style="width: 100%" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="尺寸规格" prop="dimension">
            <el-input v-model="form.dimension" placeholder="请输入尺寸规格" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="数量" prop="quantity">
            <el-input-number v-model="form.quantity" :min="1" style="width: 100%" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="图号" prop="drawingNo">
            <el-input v-model="form.drawingNo" placeholder="请输入图号" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="图纸版本" prop="drawingVersion">
            <el-input v-model="form.drawingVersion" placeholder="请输入图纸版本" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="硬度要求" prop="hardness">
            <el-input v-model="form.hardness" placeholder="请输入硬度要求" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="表面处理" prop="surfaceTreatment">
            <el-input v-model="form.surfaceTreatment" placeholder="请输入表面处理" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="长(mm)" prop="length">
            <el-input-number v-model="form.length" :min="0" :controls="false" style="width: 100%" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="宽(mm)" prop="width">
            <el-input-number v-model="form.width" :min="0" :controls="false" style="width: 100%" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="高(mm)" prop="height">
            <el-input-number v-model="form.height" :min="0" :controls="false" style="width: 100%" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button type="primary" @click="submitForm">确定</el-button>
        <el-button @click="visible = false">取消</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, nextTick, reactive, ref, toRefs } from 'vue'
import { ElMessage } from 'element-plus'
import { addPart, getPart, updatePart } from '@/api/system/part'
import { listProcess } from '@/api/system/process'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  moldId: {
    type: Number,
    default: undefined,
  },
  moldNo: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const partRef = ref()
const dialogTitle = ref('新增零件')
const processOptions = ref([])

const data = reactive({
  form: {},
  rules: {
    moldId: [{ required: true, message: '请选择关联模具', trigger: 'change' }],
    partNo: [{ required: true, message: '请输入零件编号', trigger: 'blur' }],
    partName: [{ required: true, message: '请输入零件名称', trigger: 'blur' }],
  },
})

const { form, rules } = toRefs(data)

const moldOptionLabel = computed(() => props.moldNo || `ID:${props.moldId ?? ''}`)

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function newForm() {
  return {
    id: undefined,
    moldId: props.moldId,
    moldNo: props.moldNo,
    partNo: undefined,
    partName: undefined,
    processId: undefined,
    processName: undefined,
    category: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    hardness: undefined,
    surfaceTreatment: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    quantity: 1,
    status: 'pending',
  }
}

function dataOf(response) {
  return response?.data ?? response ?? {}
}

function normalize(src = {}) {
  return {
    id: num(src.id),
    moldId: num(src.moldId ?? src.mold_id) ?? props.moldId,
    moldNo: src.moldNo ?? src.mold_no ?? props.moldNo,
    partNo: src.partNo ?? src.part_no,
    partName: src.partName ?? src.part_name,
    processId: src.processId ?? src.process_id ? String(src.processId ?? src.process_id) : undefined,
    processName: src.processName ?? src.process_name,
    category: src.category,
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    hardness: src.hardness,
    surfaceTreatment: src.surfaceTreatment ?? src.surface_treatment,
    length: num(src.length ?? src.long),
    width: num(src.width ?? src.short),
    height: num(src.height ?? src.high),
    quantity: num(src.quantity) ?? 1,
    status: src.status ?? 'pending',
  }
}

function resetForm() {
  form.value = newForm()
}

async function loadProcessOptions() {
  const response = await listProcess({ pageNum: 1, pageSize: 1000 })
  processOptions.value = response?.rows ?? []
}

function handleProcessChange(value) {
  const selectedProcess = processOptions.value.find((item) => String(item.id) === String(value))
  if (selectedProcess) {
    form.value.processId = String(selectedProcess.id)
    form.value.processName = selectedProcess.processName
  } else {
    form.value.processId = undefined
    form.value.processName = undefined
  }
}

async function openCreate() {
  dialogTitle.value = '新增零件'
  resetForm()
  await loadProcessOptions()
  visible.value = true
  await nextTick()
  partRef.value?.clearValidate?.()
}

async function openEdit(row) {
  dialogTitle.value = '修改零件'
  resetForm()
  await loadProcessOptions()
  const detail = normalize(dataOf(await getPart(row.id)))
  form.value = {
    ...newForm(),
    ...normalize(row),
    ...detail,
    moldId: props.moldId,
    moldNo: props.moldNo,
  }
  visible.value = true
  await nextTick()
  partRef.value?.clearValidate?.()
}

async function submitForm() {
  await partRef.value?.validate()

  const payload = {
    ...form.value,
    moldId: props.moldId,
    moldNo: props.moldNo,
  }

  if (payload.id) {
    await updatePart(payload)
    ElMessage.success('修改成功')
  } else {
    await addPart(payload)
    ElMessage.success('新增成功')
  }

  visible.value = false
  emit('success')
}

function handleClosed() {
  partRef.value?.resetFields?.()
  resetForm()
}

defineExpose({
  openCreate,
  openEdit,
})
</script>

<style scoped>
:deep(.mold-detail-dialog .el-dialog),
:deep(.mold-detail-dialog .el-button),
:deep(.mold-detail-dialog .el-input__wrapper),
:deep(.mold-detail-dialog .el-textarea__inner),
:deep(.mold-detail-dialog .el-select__wrapper),
:deep(.mold-detail-dialog .el-input-number),
:deep(.mold-detail-dialog .el-input-number__decrease),
:deep(.mold-detail-dialog .el-input-number__increase) {
  border-radius: 15px;
}
</style>
