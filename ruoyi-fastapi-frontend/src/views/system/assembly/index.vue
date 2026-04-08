<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="组装单号" prop="assemblyNo">
        <el-input v-model="queryParams.assemblyNo" placeholder="请输入组装单号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="模具编号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具编号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" clearable style="width: 160px">
          <el-option label="待组装" :value="0" />
          <el-option label="组装中" :value="1" />
          <el-option label="已完成" :value="2" />
          <el-option label="已中断" :value="3" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:assembly:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:assembly:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['system:assembly:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="assemblyList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="组装单号" align="center" prop="assemblyNo" width="180" />
      <el-table-column label="组装名称" align="center" prop="assemblyName" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="140" />
      <el-table-column label="模具名称" align="center" prop="moldName" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="info">待组装</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="warning">组装中</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已中断</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="进度" align="center" prop="progress" width="120">
        <template #default="scope">
          <el-progress :percentage="scope.row.progress || 0" :stroke-width="10" />
        </template>
      </el-table-column>
      <el-table-column label="计划完成" align="center" prop="plannedEndTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.plannedEndTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="260">
        <template #default="scope">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-if="scope.row.status === 0">修改</el-button>
          <el-button link type="primary" icon="VideoPlay" @click="handleStart(scope.row)" v-if="scope.row.status === 0" v-hasPermi="['system:assembly:execute']">开始</el-button>
          <el-button link type="success" icon="Check" @click="handleComplete(scope.row)" v-if="scope.row.status === 1" v-hasPermi="['system:assembly:execute']">完成</el-button>
          <el-button link type="danger" icon="CircleClose" @click="handleCancel(scope.row)" v-if="scope.row.status === 0 || scope.row.status === 1" v-hasPermi="['system:assembly:execute']">中断</el-button>
          <el-button link type="warning" icon="Promotion" @click="handleLaunchTrial(scope.row)" v-if="scope.row.status === 2">发起试模</el-button>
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
      <el-form ref="assemblyRef" :model="form" :rules="rules" label-width="110px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="组装单号">
              <el-input v-model="form.assemblyNo" disabled placeholder="保存后自动生成" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="组装名称" prop="assemblyName">
              <el-input v-model="form.assemblyName" placeholder="请输入组装名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="模具" prop="moldId">
              <el-select v-model="form.moldId" filterable style="width: 100%" @change="handleMoldChange">
                <el-option v-for="item in moldOptions" :key="item.id" :label="item.moldNo + ' - ' + item.moldName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-input-number v-model="form.priority" :min="0" :max="10" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="计划开始" prop="plannedStartTime">
              <el-date-picker clearable v-model="form.plannedStartTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="plannedEndTime">
              <el-date-picker clearable v-model="form.plannedEndTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Assembly">
import { ref, reactive, toRefs, getCurrentInstance, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listAssembly, getAssembly, addAssembly, updateAssembly, delAssembly, startAssembly, completeAssembly, cancelAssembly } from '@/api/system/assembly'
import { listMold } from '@/api/system/mold'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()

const assemblyList = ref([])
const moldOptions = ref([])
const open = ref(false)
const loading = ref(true)
const showSearch = ref(true)
const total = ref(0)
const title = ref('')
const ids = ref([])
const single = ref(true)
const multiple = ref(true)

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    assemblyNo: undefined,
    moldNo: undefined,
    status: undefined
  },
  form: {},
  rules: {
    moldId: [{ required: true, message: '模具不能为空', trigger: 'change' }],
    assemblyName: [{ required: true, message: '组装名称不能为空', trigger: 'blur' }]
  }
})

const { queryParams, form, rules } = toRefs(data)

function isMoldReadyForAssembly(mold) {
  return Number(mold?.partComplete ?? mold?.part_complete ?? 0) === 1
}

function getList() {
  loading.value = true
  return listAssembly(queryParams.value).then((response) => {
    assemblyList.value = response.rows || []
    total.value = response.total || 0
    loading.value = false
  }).catch(() => {
    loading.value = false
  })
}

function getMoldList(selectedMoldId) {
  listMold({ pageNum: 1, pageSize: 1000 }).then((response) => {
    const rows = response.rows || []
    moldOptions.value = rows.filter((item) => isMoldReadyForAssembly(item) || Number(item.id) === Number(selectedMoldId))
  })
}

function reset() {
  form.value = {
    id: undefined,
    assemblyNo: undefined,
    assemblyName: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    priority: 0,
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    remark: undefined
  }
  proxy.resetForm('assemblyRef')
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  proxy.resetForm('queryRef')
  handleQuery()
}

function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.id)
  single.value = selection.length !== 1
  multiple.value = !selection.length
}

function handleAdd() {
  reset()
  getMoldList()
  open.value = true
  title.value = '新增组装'
}

function handleUpdate(row) {
  reset()
  const assemblyId = row?.id || ids.value[0]
  getAssembly(assemblyId).then((response) => {
    form.value = response.data || response
    getMoldList(form.value.moldId)
    open.value = true
    title.value = '修改组装'
  })
}

function handleMoldChange(moldId) {
  const mold = moldOptions.value.find((item) => item.id === moldId)
  if (mold) {
    form.value.moldNo = mold.moldNo
    form.value.moldName = mold.moldName
    if (!form.value.assemblyName) {
      form.value.assemblyName = `${mold.moldNo}-${mold.moldName}-组装`
    }
  }
}

function submitForm() {
  proxy.$refs.assemblyRef.validate((valid) => {
    if (!valid) return
    const selectedMold = moldOptions.value.find((item) => Number(item.id) === Number(form.value.moldId))
    if (!selectedMold || !isMoldReadyForAssembly(selectedMold)) {
      ElMessage.warning('只有零件齐套检查完成并确认齐套的模具才能进行组装')
      return
    }
    const request = form.value.id ? updateAssembly(form.value) : addAssembly(form.value)
    request.then(() => {
      ElMessage.success(form.value.id ? '修改成功' : '新增成功')
      open.value = false
      getList()
    })
  })
}

function handleDelete(row) {
  const assemblyIds = row?.id || ids.value.join(',')
  if (!assemblyIds) return
  ElMessageBox.confirm(`是否确认删除组装编号为"${assemblyIds}"的数据项？`, '提示', { type: 'warning' }).then(() => {
    delAssembly(assemblyIds).then(() => {
      ElMessage.success('删除成功')
      getList()
    })
  }).catch(() => {})
}

function handleStart(row) {
  startAssembly(row.id, {}).then(() => {
    ElMessage.success('开始组装成功')
    getList()
  })
}

function handleComplete(row) {
  completeAssembly(row.id, {}).then(() => {
    ElMessage.success('完成组装成功')
    getList()
  })
}

function handleCancel(row) {
  ElMessageBox.prompt('请输入中断原因', '中断组装', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    inputType: 'textarea'
  }).then(({ value }) => {
    cancelAssembly(row.id, { remark: value }).then(() => {
      ElMessage.success('中断组装成功')
      getList()
    })
  }).catch(() => {})
}

function handleLaunchTrial(row) {
  router.push({
    path: '/production/trialMold',
    query: {
      moldId: row.moldId,
      moldNo: row.moldNo,
      moldName: row.moldName
    }
  })
}

async function autoOpenFromMessage() {
  if (route.query.autoOpen !== '1') {
    return
  }
  const assemblyId = Number(route.query.assemblyId)
  if (!assemblyId) {
    return
  }
  const detailResponse = await getAssembly(assemblyId)
  const detail = detailResponse?.data || detailResponse
  const assemblyNo = detail?.assemblyNo || detail?.assembly_no
  if (!assemblyNo) {
    return
  }
  queryParams.value.assemblyNo = assemblyNo
  queryParams.value.pageNum = 1
  await getList()
  const nextQuery = { ...route.query }
  delete nextQuery.autoOpen
  delete nextQuery.assemblyId
  await router.replace({
    path: route.path,
    query: nextQuery
  })
}

onMounted(async () => {
  if (route.query.autoOpen === '1' && route.query.assemblyId) {
    await autoOpenFromMessage()
  }
})

watch(
  () => `${route.query.t ?? ''}-${route.query.assemblyId ?? ''}-${route.query.autoOpen ?? ''}`,
  async () => {
    if (route.query.autoOpen === '1' && route.query.assemblyId) {
      await autoOpenFromMessage()
    }
  }
)

getList()
</script>
