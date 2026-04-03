<template>
  <div class="app-container">
    <el-form
      ref="queryRef"
      :model="queryParams"
      :inline="true"
      v-show="showSearch"
      label-width="80px"
    >
      <el-form-item label="项目编号" prop="projectNo">
        <el-input
          v-model="queryParams.projectNo"
          placeholder="请输入项目编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="项目名称" prop="projectName">
        <el-input
          v-model="queryParams.projectName"
          placeholder="请输入项目名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="合同编号" prop="contractNo">
        <el-input
          v-model="queryParams.contractNo"
          placeholder="请输入合同编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="项目类型" prop="projectType">
        <el-select
          v-model="queryParams.projectType"
          placeholder="请选择项目类型"
          clearable
          style="width: 150px"
        >
          <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select
          v-model="queryParams.status"
          placeholder="请选择状态"
          clearable
          style="width: 150px"
        >
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="toolbar-row mb8">
      <div class="toolbar-left">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:project:add']">
          新增
        </el-button>
        <el-button
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate()"
          v-hasPermi="['system:project:edit']"
        >
          修改
        </el-button>
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['system:project:remove']"
        >
          删除
        </el-button>
        <el-button
          type="warning"
          plain
          icon="Promotion"
          @click="handleLaunchRepair()"
          v-hasPermi="['system:repair:add']"
        >
          发起整修
        </el-button>
      </div>
      <div class="toolbar-right">
        <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
        <el-button type="success" icon="Upload" @click="openImportDialog" v-hasPermi="['system:project:add']">
          导入
        </el-button>
        <el-dropdown @command="handleExportCommand" v-hasPermi="['system:project:list']">
          <el-button type="warning" icon="Download">
            导出
            <el-icon class="el-icon--right"><arrow-down /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="page">按页导出</el-dropdown-item>
              <el-dropdown-item command="selected">选中导出</el-dropdown-item>
              <el-dropdown-item command="all">全部导出</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <el-table
      v-loading="loading"
      :data="projectList"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="项目编号" align="center" prop="projectNo" width="150" />
      <el-table-column label="项目名称" align="center" prop="projectName" min-width="220" show-overflow-tooltip />
      <el-table-column label="合同编号" align="center" prop="contractNo" width="150" />
      <el-table-column label="项目类型" align="center" prop="projectType" width="100">
        <template #default="scope">
          <el-tag :type="typeTag(scope.row.projectType)">{{ typeLabel(scope.row.projectType) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="是否委外" align="center" prop="isOutsourcing" width="100">
        <template #default="scope">
          <el-tag :type="Number(scope.row.isOutsourcing) === 1 ? 'danger' : 'success'" size="small">
            {{ Number(scope.row.isOutsourcing) === 1 ? '是' : '否' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="委外类型" align="center" prop="outsourceType" width="140">
        <template #default="scope">
          <span>{{ outsourceTypeLabel(scope.row.outsourceType) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="statusTag(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="当前异常数" align="center" min-width="110">
        <template #default="scope">
          <el-tag
            :type="projectAbnormalCount(scope.row) > 0 ? 'danger' : 'info'"
            effect="plain"
            class="clickable-tag"
            @click.stop="handleOpenProjectRepairSummary(scope.row, 'active')"
          >
            {{ projectAbnormalCount(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="待处理数" align="center" min-width="110">
        <template #default="scope">
          <el-tag
            :type="projectPendingCount(scope.row) > 0 ? 'warning' : 'success'"
            effect="plain"
            class="clickable-tag"
            @click.stop="handleOpenProjectRepairSummary(scope.row, 'pending')"
          >
            {{ projectPendingCount(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="开始日期" align="center" prop="startDate" width="120">
        <template #default="scope">{{ dateText(scope.row.startDate) }}</template>
      </el-table-column>
      <el-table-column label="计划完成" align="center" prop="endDate" width="120">
        <template #default="scope">{{ dateText(scope.row.endDate) }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="240" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleDetail(scope.row)" v-hasPermi="['system:project:query']"></el-button>
          </el-tooltip>
          <el-button link type="warning" @click.stop="handleViewRepairList(scope.row)">整修单</el-button>
          <el-tooltip content="修改" placement="top">
            <el-button
              link
              type="primary"
              icon="Edit"
              @click.stop="handleUpdate(scope.row)"
              v-hasPermi="['system:project:edit']"
            />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button
              link
              type="primary"
              icon="Delete"
              @click.stop="handleDelete(scope.row)"
              v-hasPermi="['system:project:remove']"
            />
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

    <el-dialog :title="title" v-model="open" width="720px" append-to-body>
      <el-form ref="projectRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目编号" prop="projectNo">
              <el-input v-model="form.projectNo" placeholder="请输入项目编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="合同编号" prop="contractNo">
              <el-input v-model="form.contractNo" placeholder="请输入合同编号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="项目名称" prop="projectName">
          <el-input v-model="form.projectName" placeholder="请输入项目名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目类型" prop="projectType">
              <el-select v-model="form.projectType" placeholder="请选择项目类型" style="width: 100%">
                <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="是否委外" prop="isOutsourcing">
              <el-select v-model="form.isOutsourcing" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="委外类型" prop="outsourceType">
              <el-select
                v-model="form.outsourceType"
                placeholder="请选择委外类型"
                style="width: 100%"
                :disabled="Number(form.isOutsourcing) !== 1"
                clearable
              >
                <el-option
                  v-for="item in outsourceTypeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="开始日期" prop="startDate">
              <el-date-picker
                v-model="form.startDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择开始日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="endDate">
              <el-date-picker
                v-model="form.endDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划完成日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="排产完成" prop="productionEndDate">
              <el-date-picker
                v-model="form.productionEndDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择排产完成日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成" prop="actualEndDate">
              <el-date-picker
                v-model="form.actualEndDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际完成日期"
                style="width: 100%"
                clearable
              />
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

    <el-dialog
      v-model="importOpen"
      title="项目 Excel 导入"
      width="520px"
      append-to-body
      :close-on-click-modal="false"
      @closed="resetImportDialog"
    >
      <el-upload
        ref="projectUploadRef"
        drag
        :auto-upload="false"
        :show-file-list="true"
        :limit="1"
        accept=".xlsx,.xls"
        :on-change="handleImportFileChange"
        :on-exceed="handleImportFileExceed"
        :file-list="importFileList"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将 Excel 文件拖到这里，或 <em>点击选择文件</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">仅支持 xlsx、xls 格式。</div>
        </template>
      </el-upload>
      <div v-if="importFileName" class="import-tip">当前文件：{{ importFileName }}</div>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="importLoading" @click="submitImport">上传并导入</el-button>
          <el-button @click="importOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="发起整修单" v-model="launchRepairOpen" width="520px" append-to-body>
      <el-form ref="launchRepairRef" :model="launchRepairForm" :rules="launchRepairRules" label-width="100px">
        <el-form-item label="项目" prop="projectId">
          <el-select
            v-model="launchRepairForm.projectId"
            placeholder="请选择项目"
            style="width: 100%"
            clearable
            filterable
          >
            <el-option v-for="item in projectOptions" :key="item.id" :label="projectOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-alert
          title="提交后会自动新建整修单，并可选择跳转到整修单列表继续完善内容。"
          type="info"
          :closable="false"
          show-icon
        />
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitLaunchRepair">确 定</el-button>
          <el-button @click="cancelLaunchRepair">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Project">
import { ref, watch, onMounted, getCurrentInstance } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowDown, UploadFilled } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { addRepair as createRepairOrder, getRepairSummary } from '@/api/system/repair'
import { addProject, delProject, exportProject, getProject, importProject, listProject, updateProject } from '@/api/system/project'
import { addContractChange, getContractByNo } from '@/api/system/contract'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const router = useRouter()

const typeOptions = [
  { label: '新模开发', value: 1 },
  { label: '备模制作', value: 2 },
  { label: '项目变更', value: 3 },
]

const statusOptions = [
  { label: '未开始', value: 1 },
  { label: '进行中', value: 2 },
  { label: '已暂停', value: 3 },
  { label: '已取消', value: 4 },
  { label: '已完成', value: 5 },
]

const outsourceTypeOptions = [
  { label: '普通委外', value: 'normal' },
  { label: '外部整套承接', value: 'package' },
]

const queryRef = ref()
const projectRef = ref()
const launchRepairRef = ref()
const projectUploadRef = ref()

const loading = ref(false)
const importLoading = ref(false)
const showSearch = ref(true)
const open = ref(false)
const importOpen = ref(false)
const launchRepairOpen = ref(false)
const title = ref('')
const total = ref(0)
const projectList = ref([])
const projectOptions = ref([])
const repairSummaryMap = ref({})
const ids = ref([])
const rows = ref([])
const single = ref(true)
const multiple = ref(true)
const importFileList = ref([])
const importRawFile = ref(null)
const importFileName = ref('')

const queryParams = ref(newQuery())
const form = ref(newForm())
const launchRepairForm = ref(newLaunchRepairForm())

function validateOutsourceType(_rule, value, callback) {
  if (Number(form.value.isOutsourcing) === 1 && !value) {
    callback(new Error('请选择委外类型'))
    return
  }
  callback()
}

const rules = {
  projectNo: [{ required: true, message: '请输入项目编号', trigger: 'blur' }],
  projectName: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  projectType: [{ required: true, message: '请选择项目类型', trigger: 'change' }],
  contractNo: [{ required: true, message: '请输入合同编号', trigger: 'blur' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
  outsourceType: [{ validator: validateOutsourceType, trigger: 'change' }],
}

const launchRepairRules = {
  projectId: [{ required: true, message: '请选择项目', trigger: 'change' }],
}

watch(
  () => form.value.isOutsourcing,
  (value) => {
    if (Number(value) !== 1) {
      form.value.outsourceType = undefined
      projectRef.value?.clearValidate?.(['outsourceType'])
    }
  }
)

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    projectNo: undefined,
    projectName: undefined,
    contractNo: undefined,
    projectType: undefined,
    status: undefined,
  }
}

function newForm() {
  return {
    id: undefined,
    projectNo: undefined,
    projectName: undefined,
    projectType: 1,
    contractNo: undefined,
    isOutsourcing: 0,
    outsourceType: undefined,
    status: 1,
    startDate: undefined,
    endDate: undefined,
    productionEndDate: undefined,
    actualEndDate: undefined,
    remark: undefined,
  }
}

function newLaunchRepairForm() {
  return { projectId: undefined }
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  queryRef.value?.resetFields()
  queryParams.value = newQuery()
  handleQuery()
}

function handleSelectionChange(selection) {
  rows.value = selection
  ids.value = selection.map((item) => item.id)
  single.value = selection.length !== 1
  multiple.value = selection.length === 0
}

function handleDetail(row) {
  router.push('/system/project-detail/index/' + row.id)
}

function handleViewRepairList(row) {
  router.push({
    path: '/abnormal/repair',
    query: {
      from: 'projectList',
      projectId: String(row.id),
      t: String(Date.now()),
    },
  })
}

function handleOpenProjectRepairSummary(row, viewType = 'active') {
  if (!row?.id) {
    return
  }
  const query = {
    from: 'projectList',
    projectId: String(row.id),
    t: String(Date.now()),
  }
  if (viewType === 'pending') {
    const pendingStatus = projectPendingStatus(summaryOfProject(row))
    if (pendingStatus !== undefined) {
      query.status = String(pendingStatus)
    }
  }
  router.push({
    path: '/abnormal/repair',
    query,
  })
}

function handleAdd() {
  resetForm()
  open.value = true
  title.value = '添加项目'
}

function resetForm() {
  projectRef.value?.resetFields()
  form.value = newForm()
}

async function handleUpdate(row) {
  resetForm()
  if (row && typeof row === 'object' && row.constructor?.name === 'MouseEvent') {
    row = undefined
  }
  const id = row?.id ?? ids.value[0]
  if (!id) {
    ElMessage.warning('请选择一条项目数据')
    return
  }
  const pickedRow = row || projectList.value.find((item) => String(item.id) === String(id)) || rows.value[0]
  const rowData = normalize(pickedRow)
  const res = await getProject(id)
  const detail = normalize(dataOf(res))
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail)
  form.value.id = detail.id ?? rowData.id ?? id
  title.value = '修改项目'
  open.value = true
}

function buildProjectPayload() {
  const payload = { ...form.value }
  if (Number(payload.isOutsourcing) !== 1) {
    payload.outsourceType = undefined
  }
  return payload
}

async function createContractChangeIfNeeded(payload) {
  if (Number(payload.projectType) === 3 && payload.contractNo) {
    try {
      console.log('正在关联合同变更记录，项目编号:', payload.projectNo, '合同编号:', payload.contractNo)
      ElMessage.info('正在关联合同变更记录...')
      
      const contractRes = await getContractByNo(payload.contractNo)
      const contractData = dataOf(contractRes)
      
      if (contractData && contractData.id) {
        const changeData = {
          contractId: contractData.id,
          contractNo: payload.contractNo,
          changeType: 5,
          projectNo: payload.projectNo,
          changeReason: '项目变更',
        }
        await addContractChange(changeData)
        ElMessage.success('已自动关联合同变更记录')
        console.log('变更记录创建成功:', changeData)
      } else {
        ElMessage.warning('未找到对应的合同信息')
      }
    } catch (error) {
      console.error('关联合同变更记录失败:', error)
      ElMessage.error('关联合同变更记录失败: ' + (error?.message || error))
    }
  }
}

function submitForm() {
  projectRef.value?.validate(async (valid) => {
    if (!valid) return
    const payload = buildProjectPayload()
    
    console.log('提交的项目数据:', payload)
    
    if (payload.id !== undefined) {
      await updateProject(payload)
      ElMessage.success('修改成功')
      
      console.log('检查是否需要关联合同变更（修改模式）')
      await createContractChangeIfNeeded(payload)
      
      open.value = false
      getList()
    } else {
      await addProject(payload)
      ElMessage.success('新增成功')
      
      console.log('检查是否需要关联合同变更（新增模式）')
      await createContractChangeIfNeeded(payload)
      
      open.value = false
      getList()
    }
  })
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const parsed = Number(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

function dateOf(value) {
  if (!value) return undefined
  return typeof value === 'string' ? value.slice(0, 10) : parseTime(value, '{y}-{m}-{d}')
}

function normalize(source = {}) {
  return {
    id: num(source.id),
    projectNo: source.projectNo ?? source.project_no,
    projectName: source.projectName ?? source.project_name,
    projectType: num(source.projectType ?? source.project_type) ?? 1,
    contractNo: source.contractNo ?? source.contract_no,
    isOutsourcing: num(source.isOutsourcing ?? source.is_outsourcing) ?? 0,
    outsourceType: source.outsourceType ?? source.outsource_type,
    status: num(source.status) ?? 1,
    startDate: dateOf(source.startDate ?? source.start_date),
    endDate: dateOf(source.endDate ?? source.end_date),
    productionEndDate: dateOf(source.productionEndDate ?? source.production_end_date),
    actualEndDate: dateOf(source.actualEndDate ?? source.actual_end_date),
    remark: source.remark,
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

function projectOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no
  const projectName = item?.projectName ?? item?.project_name
  return [projectNo, projectName].filter(Boolean).join(' / ') || `ID:${item?.id}`
}

function generateRepairNo() {
  const now = new Date()
  const pad = (value, length = 2) => String(value).padStart(length, '0')
  return `RJ${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}${pad(now.getMilliseconds(), 3)}`
}

async function promptToOpenRepairList(repairNo) {
  try {
    await ElMessageBox.confirm(
      '发起整修单成功，是否立即跳转到整修单列表继续完善？',
      '系统提示',
      {
        confirmButtonText: '立即跳转',
        cancelButtonText: '暂不跳转',
        type: 'success',
      }
    )
    await router.push({
      path: '/abnormal/repair',
      query: {
        from: 'projectList',
        repairNo,
        openDetail: '1',
        t: String(Date.now()),
      },
    })
  } catch {
    ElMessage.success('发起整修单成功')
  }
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === Number(value))?.label || '-'
}

function summaryOfProject(row) {
  return repairSummaryMap.value[String(row?.id)] || {
    activeCount: 0,
    pendingCount: 0,
    pendingApprovalCount: 0,
    processingCount: 0,
    pendingAcceptanceCount: 0,
  }
}

function projectAbnormalCount(row) {
  return Number(summaryOfProject(row).activeCount || 0)
}

function projectPendingCount(row) {
  const summary = summaryOfProject(row)
  return Number(
    summary.pendingCount
      ?? (Number(summary.pendingApprovalCount || 0) + Number(summary.processingCount || 0) + Number(summary.pendingAcceptanceCount || 0))
      ?? 0
  )
}

function projectPendingStatus(summary) {
  if (Number(summary.pendingApprovalCount || 0) > 0) {
    return 2
  }
  if (Number(summary.processingCount || 0) > 0) {
    return 3
  }
  if (Number(summary.pendingAcceptanceCount || 0) > 0) {
    return 4
  }
  return undefined
}

function typeTag(value) {
  return ({ 1: 'primary', 2: 'warning', 3: 'info' })[Number(value)] ?? 'info'
}

function outsourceTypeLabel(value) {
  return outsourceTypeOptions.find((item) => item.value === value)?.label || '-'
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === Number(value))?.label || '-'
}

function statusTag(value) {
  return ({ 1: 'info', 2: 'primary', 3: 'warning', 4: 'danger', 5: 'success' })[Number(value)] ?? 'info'
}

function dateText(value) {
  return value ? parseTime(value, '{y}-{m}-{d}') : ''
}

function exportFilename(scope) {
  const scopeText = { page: '按页', selected: '选中', all: '全部' }[scope] || '全部'
  return `项目列表_${scopeText}_${Date.now()}.xlsx`
}

async function loadProjectOptions() {
  const res = await listProject({ pageNum: 1, pageSize: 1000 })
  projectOptions.value = res?.rows ?? []
}

async function loadRepairSummary(rows = []) {
  const projectIds = rows.map((item) => Number(item.id)).filter((item) => !Number.isNaN(item) && item > 0)
  if (!projectIds.length) {
    repairSummaryMap.value = {}
    return
  }

  const res = await getRepairSummary({
    dimension: 'project',
    ids: projectIds.join(','),
  })
  const summaryRows = res?.data ?? []
  repairSummaryMap.value = summaryRows.reduce((acc, item) => {
    acc[String(item.entityId)] = item
    return acc
  }, {})
}

async function getList() {
  loading.value = true
  try {
    const res = await listProject(queryParams.value)
    projectList.value = (res?.rows ?? []).map((item) => normalize(item))
    total.value = res?.total ?? 0
    await loadRepairSummary(projectList.value)
  } finally {
    loading.value = false
  }
}

function resetLaunchRepairForm() {
  launchRepairRef.value?.resetFields()
  launchRepairForm.value = newLaunchRepairForm()
}

function resetImportDialog() {
  importLoading.value = false
  importRawFile.value = null
  importFileName.value = ''
  importFileList.value = []
  projectUploadRef.value?.clearFiles()
}

function openImportDialog() {
  importOpen.value = true
}

function handleImportFileChange(uploadFile, uploadFiles) {
  importRawFile.value = uploadFile.raw || uploadFile
  importFileName.value = uploadFile.name
  importFileList.value = uploadFiles.slice(-1)
}

function handleImportFileExceed(files) {
  projectUploadRef.value?.clearFiles()
  const file = files[0]
  importRawFile.value = file
  importFileName.value = file.name
  importFileList.value = [{ name: file.name, raw: file }]
}

async function submitImport() {
  if (!importRawFile.value) {
    ElMessage.warning('请先选择 Excel 文件')
    return
  }

  importLoading.value = true
  try {
    const res = await importProject(importRawFile.value)
    const result = res?.data || {}
    ElMessage.success(`导入成功：共 ${result.totalCount || 0} 条，新增 ${result.createCount || 0} 条，更新 ${result.updateCount || 0} 条`)
    importOpen.value = false
    getList()
  } catch (error) {
    ElMessage.error(`导入失败：${error.message || '未知错误'}`)
  } finally {
    importLoading.value = false
  }
}

async function handleLaunchRepair(row) {
  resetLaunchRepairForm()
  await loadProjectOptions()
  const selectedProjectId = num(row?.id ?? ids.value[0])
  if (selectedProjectId) {
    launchRepairForm.value.projectId = selectedProjectId
  }
  launchRepairOpen.value = true
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(',')
  const label = row?.projectNo || rows.value.map((item) => item.projectNo || item.id).join('、') || value
  if (!value) {
    ElMessage.warning('请选择要删除的项目数据')
    return
  }
  ElMessageBox.confirm(`是否确认删除项目“${label}”？`, '系统提示', { type: 'warning' })
    .then(() => delProject(value))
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

function cancelLaunchRepair() {
  launchRepairOpen.value = false
  resetLaunchRepairForm()
}

function submitLaunchRepair() {
  launchRepairRef.value?.validate(async (valid) => {
    if (!valid) return
    const repairNo = generateRepairNo()
    await createRepairOrder({
      repairNo,
      targetLevel: 1,
      projectId: launchRepairForm.value.projectId,
      abnormalStage: 1,
      abnormalDesc: '由项目管理模块发起的项目级整修需求',
      priority: 1,
      repairLevel: 1,
      status: 1,
      isScheduleLocked: 0,
    })
    cancelLaunchRepair()
    await promptToOpenRepairList(repairNo)
  })
}

async function handleExportCommand(command) {
  if (command === 'selected' && !ids.value.length) {
    ElMessage.warning('请先勾选需要导出的项目数据')
    return
  }

  const params = { ...queryParams.value, exportScope: command }
  if (command === 'selected') {
    params.ids = ids.value.join(',')
  }
  await exportProject(params, exportFilename(command))
}

onMounted(getList)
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

.import-tip {
  margin-top: 12px;
  color: #606266;
  font-size: 14px;
}

.clickable-tag {
  cursor: pointer;
}
</style>
