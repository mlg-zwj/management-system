<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item label="状态">
        <el-select v-model="queryParams.status" placeholder="全部" clearable style="width:140px">
          <el-option label="待处理" value="open" />
          <el-option label="处理中" value="processing" />
          <el-option label="已解决" value="resolved" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="danger" icon="Warning" @click="openCreate">上报异常</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="exceptionList" border>
      <el-table-column label="异常编号" prop="id" width="90" align="center" />
      <el-table-column label="工单号" prop="order_no" width="180" />
      <el-table-column label="零件" prop="part_no" width="120">
        <template #default="scope">{{ scope.row.part_no || '-' }}</template>
      </el-table-column>
      <el-table-column label="异常类型" width="120" align="center">
        <template #default="scope">
          <el-tag :type="exceptionTypeTag(scope.row.exception_type)" size="small">{{ exceptionTypeLabel(scope.row.exception_type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="严重程度" width="90" align="center">
        <template #default="scope">
          <el-tag :type="severityType(scope.row.severity)" size="small">{{ severityLabel(scope.row.severity) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="标题" prop="title" :show-overflow-tooltip="true" />
      <el-table-column label="阶段" width="80" align="center">
        <template #default="scope">{{ stageLabel(scope.row.stage) }}</template>
      </el-table-column>
      <el-table-column label="上报人" prop="reporter_name" width="100" />
      <el-table-column label="状态" width="90" align="center">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'open'" type="danger" size="small">待处理</el-tag>
          <el-tag v-else-if="scope.row.status === 'processing'" type="warning" size="small">处理中</el-tag>
          <el-tag v-else-if="scope.row.status === 'resolved'" type="success" size="small">已解决</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="上报时间" width="160" align="center">
        <template #default="scope">{{ scope.row.created_at ? scope.row.created_at.replace('T',' ').substring(0,16) : '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" align="center" fixed="right">
        <template #default="scope">
          <el-button link type="primary" @click="viewDetail(scope.row)">详情</el-button>
          <el-button v-if="scope.row.status === 'open'" link type="success" @click="handleResolve(scope.row)">处理</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.page_num" v-model:limit="queryParams.page_size" @pagination="getList" />

    <!-- 新建异常弹窗 -->
    <el-dialog title="上报异常" v-model="createOpen" width="600px" destroy-on-close>
      <el-form :model="createForm" label-width="100px" :rules="formRules" ref="createFormRef">
        <el-form-item label="工单号" prop="order_id">
          <el-select v-model="createForm.order_id" filterable placeholder="选择工单" style="width:100%">
            <el-option v-for="o in orderOptions" :key="o.id" :label="o.order_no" :value="o.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常类型" prop="exception_type">
          <el-select v-model="createForm.exception_type" placeholder="选择类型" style="width:100%">
            <el-option label="来料质量问题" value="material_quality" />
            <el-option label="原料短缺/数量不符" value="material_shortage" />
            <el-option label="加工过程异常" value="processing_error" />
            <el-option label="尺寸偏差" value="dimension_error" />
            <el-option label="质检不合格" value="quality_fail" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="是否延期">
          <el-radio-group v-model="createForm.is_delay">
            <el-radio value="no">否</el-radio>
            <el-radio value="yes">是</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="createForm.is_delay === 'yes'" label="确认交期" prop="new_deadline">
          <el-date-picker v-model="createForm.new_deadline" type="date" value-format="YYYY-MM-DD" placeholder="选择延期后的新交期" style="width:100%" />
        </el-form-item>
        <el-form-item label="严重程度">
          <el-radio-group v-model="createForm.severity">
            <el-radio value="normal">一般</el-radio>
            <el-radio value="warning">警告</el-radio>
            <el-radio value="critical">严重</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="所处阶段">
          <el-select v-model="createForm.stage" placeholder="选择阶段" style="width:100%">
            <el-option label="原料收货阶段" value="receiving" />
            <el-option label="加工阶段" value="producing" />
            <el-option label="成品发货阶段" value="shipping" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常标题" prop="title">
          <el-input v-model="createForm.title" placeholder="简要描述异常" maxlength="255" />
        </el-form-item>
        <el-form-item label="详细描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" placeholder="详细描述异常情况" />
        </el-form-item>
        <el-form-item label="上报人">
          <el-input v-model="createForm.reporter_name" placeholder="姓名" />
        </el-form-item>
        <el-form-item label="联系方式">
          <el-input v-model="createForm.reporter_contact" placeholder="电话" />
        </el-form-item>
        <el-form-item label="上传附件">
          <el-upload :file-list="fileList" :auto-upload="false" :limit="5" accept=".jpg,.jpeg,.png" list-type="picture-card" :on-change="onFileChange" :on-remove="onFileRemove">
            <el-icon><Plus /></el-icon>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createOpen = false">取消</el-button>
        <el-button type="danger" @click="submitCreate">提交</el-button>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog title="异常详情" v-model="detailOpen" width="600px">
      <el-descriptions :column="2" border v-if="detailData">
        <el-descriptions-item label="工单号">{{ detailData.order_no }}</el-descriptions-item>
        <el-descriptions-item label="零件">{{ detailData.part_no || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常类型">{{ exceptionTypeLabel(detailData.exception_type) }}</el-descriptions-item>
        <el-descriptions-item label="严重程度">{{ severityLabel(detailData.severity) }}</el-descriptions-item>
        <el-descriptions-item label="阶段">{{ stageLabel(detailData.stage) }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ detailData.status }}</el-descriptions-item>
        <el-descriptions-item label="标题" :span="2">{{ detailData.title }}</el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">{{ detailData.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="上报人">{{ detailData.reporter_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="联系方式">{{ detailData.reporter_contact || '-' }}</el-descriptions-item>
        <el-descriptions-item v-if="detailData.new_deadline" label="新交期">{{ detailData.new_deadline }}</el-descriptions-item>
        <el-descriptions-item v-if="detailData.resolution" label="处理结果" :span="2">{{ detailData.resolution }}</el-descriptions-item>
      </el-descriptions>
      <div v-if="detailData && detailData.images && detailData.images.length" style="margin-top:12px">
        <div style="font-weight:bold;margin-bottom:8px">附件图片</div>
        <el-image v-for="(img, idx) in detailData.images" :key="idx" :src="img" :preview-src-list="detailData.images" style="width:100px;height:100px;margin-right:8px" fit="cover" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup name="ProcessorException">
import { ref, onMounted, getCurrentInstance } from 'vue'
import { useRoute } from 'vue-router'
import { listExceptions, createException, resolveException, getOrdersForSelect } from '@/api/entrust/exception'
import { Plus } from '@element-plus/icons-vue'

const { proxy } = getCurrentInstance()
const route = useRoute()
const loading = ref(false)
const exceptionList = ref([])
const total = ref(0)
const queryParams = ref({ page_num: 1, page_size: 20, status: '' })
const orderOptions = ref([])

// 新建
const createOpen = ref(false)
const createFormRef = ref(null)
const fileList = ref([])
const createForm = ref(getEmptyForm())

function getEmptyForm() {
  return { order_id: null, exception_type: '', is_delay: 'no', severity: 'normal', title: '', description: '', stage: '', reporter_name: '', reporter_contact: '', new_deadline: null, images: [] }
}

const formRules = {
  order_id: [{ required: true, message: '请选择工单', trigger: 'change' }],
  exception_type: [{ required: true, message: '请选择异常类型', trigger: 'change' }],
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
}

// 详情
const detailOpen = ref(false)
const detailData = ref(null)

function exceptionTypeLabel(type) {
  const m = { material_quality: '来料质量问题', material_shortage: '原料短缺', processing_error: '加工异常', dimension_error: '尺寸偏差', delay: '生产延期', quality_fail: '质检不合格', other: '其他' }
  return m[type] || type
}
function exceptionTypeTag(type) {
  const m = { material_quality: 'warning', material_shortage: 'danger', processing_error: 'danger', dimension_error: 'warning', delay: 'danger', quality_fail: 'danger', other: 'info' }
  return m[type] || 'info'
}
function severityLabel(s) {
  return { normal: '一般', warning: '警告', critical: '严重' }[s] || s
}
function severityType(s) {
  return { normal: 'info', warning: 'warning', critical: 'danger' }[s] || 'info'
}
function stageLabel(s) {
  return { receiving: '收货', producing: '加工', shipping: '发货' }[s] || '-'
}

function getList() {
  loading.value = true
  listExceptions(queryParams.value).then(res => {
    exceptionList.value = res.rows || []
    total.value = res.total || 0
    loading.value = false
  }).catch(() => { loading.value = false })
}

function handleQuery() { queryParams.value.page_num = 1; getList() }
function resetQuery() { queryParams.value.status = ''; queryParams.value.page_num = 1; getList() }

function openCreate() {
  createForm.value = getEmptyForm()
  fileList.value = []
  getOrdersForSelect().then(res => { orderOptions.value = res.data || [] })
  createOpen.value = true
}

function onFileChange(file, list) { fileList.value = list }
function onFileRemove(file, list) { fileList.value = list }

function submitCreate() {
  createFormRef.value.validate(valid => {
    if (!valid) return
    const data = { ...createForm.value }
    // 延期判断
    if (data.is_delay === 'yes') {
      if (!data.new_deadline) {
        proxy.$modal.msgWarning('请选择延期后的确认交期')
        return
      }
      data.exception_type = 'delay'
    }
    delete data.is_delay
    // 图片暂时用文件名模拟（实际上传需后端支持）
    data.images = fileList.value.map(f => f.url || f.name)
    createException(data).then(() => {
      proxy.$modal.msgSuccess('异常已上报')
      createOpen.value = false
      getList()
    })
  })
}

function viewDetail(row) {
  detailData.value = row
  detailOpen.value = true
}

function handleResolve(row) {
  proxy.$prompt('请输入处理结果', '处理异常', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    inputPlaceholder: '处理结果',
  }).then(({ value }) => resolveException(row.id, value || '')).then(() => {
    proxy.$modal.msgSuccess('已处理')
    getList()
  }).catch(() => {})
}

onMounted(() => {
  const oid = route.query.order_id
  if (oid) queryParams.value.order_id = Number(oid)
  getList()
})
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>
