<template>
  <div class="app-container">
    <!-- 搜索栏 -->
    <el-form :inline="true" :model="queryParams" class="mb8">
      <el-form-item label="模具编号">
        <el-input v-model="queryParams.mold_code" placeholder="请输入模具编号" clearable style="width: 200px" @keyup.enter="handleSearch" />
      </el-form-item>
      <el-form-item label="零件编号">
        <el-input v-model="queryParams.part_code" placeholder="请输入零件编号" clearable style="width: 200px" @keyup.enter="handleSearch" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button @click="resetSearch">重置</el-button>
      </el-form-item>
    </el-form>

    <el-alert
      v-if="route.query.mold_code || route.query.part_code"
      type="info"
      :closable="false"
      class="mb8"
      title="已根据工单带入查询条件"
    />

    <!-- 搜索模式：平铺展示 -->
    <template v-if="searchMode">
      <!-- 搜索模式的3D下载 -->
      <div v-if="searchMode3dList.length" class="download-3d-bar mb8">
        <span class="download-3d-label">3D图纸：</span>
        <el-button v-for="item in searchMode3dList" :key="item.moldCode" size="small" type="warning" plain @click="handleDownload3d(item)">
          {{ item.moldCode }}.prt
        </el-button>
      </div>
      <el-table v-loading="loading" :data="searchResults" border>
        <el-table-column label="模具编号" prop="moldCode" min-width="140" />
        <el-table-column label="零件编号" prop="partCode" min-width="120">
          <template #default="{ row }">
            <el-tag v-if="(row.partCode || '').toUpperCase() === 'MERGED'" type="success" size="small">全部零件合并图</el-tag>
            <span v-else>{{ row.partCode }}</span>
          </template>
        </el-table-column>
        <el-table-column label="文件名" prop="fileName" min-width="180" show-overflow-tooltip />
        <el-table-column label="文件大小" width="100" align="center">
          <template #default="{ row }">
            {{ row.fileSizeKb ? (row.fileSizeKb > 1024 ? (row.fileSizeKb / 1024).toFixed(1) + ' MB' : row.fileSizeKb + ' KB') : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="handlePreview(row)">预览</el-button>
            <el-button link type="primary" @click="handleDownload(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>

    <!-- 默认模式：按询价单折叠分组 -->
    <template v-else>
      <div v-loading="loading" v-if="!inquiryList.length" style="text-align:center;color:#999;padding:40px">
        暂无询价单相关图纸
      </div>
      <el-collapse v-model="expandedInquiries" @change="onExpandChange" v-else>
        <el-collapse-item v-for="inv in inquiryList" :key="inv.invitation_id" :name="inv.invitation_id">
          <template #title>
            <div class="inquiry-panel-title">
               <el-tag v-if="inv.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
               <el-tag v-else type="primary" size="small">零件委外</el-tag>
               <span class="inquiry-title-text">{{ inv.title || '询价单' }}</span>
               <el-tag v-if="inv.invitation_status === 'sent'" type="info" size="small">待报价</el-tag>
               <el-tag v-else-if="inv.invitation_status === 'draft_quoted'" type="warning" size="small">填写中</el-tag>
               <el-tag v-else-if="inv.invitation_status === 'quoted'" type="success" size="small">已报价</el-tag>
               <el-tag v-else-if="inv.invitation_status === 'declined'" type="danger" size="small">已拒绝</el-tag>
               <span class="inquiry-mold-count">{{ getInvMoldCount(inv) }} 个模具</span>
            </div>
          </template>
          <!-- 3D图纸下载区（按模具去重，有3D才显示） -->
          <div v-if="getInv3dList(inv).length" class="download-3d-bar mb8">
            <span class="download-3d-label">3D图纸：</span>
            <el-button v-for="item in getInv3dList(inv)" :key="item.moldCode" size="small" type="warning" plain @click="handleDownload3d(item)">
              {{ item.moldCode }}.prt
            </el-button>
          </div>
          <el-table :data="getInvDrawings(inv)" border size="small" v-loading="inv._loading">
            <el-table-column label="模具编号" prop="moldCode" min-width="140" />
            <el-table-column label="零件编号" prop="partCode" min-width="120">
              <template #default="{ row }">
                <el-tag v-if="(row.partCode || '').toUpperCase() === 'MERGED'" type="success" size="small">全部零件合并图</el-tag>
                <span v-else>{{ row.partCode }}</span>
              </template>
            </el-table-column>
            <el-table-column label="文件名" prop="fileName" min-width="180" show-overflow-tooltip />
            <el-table-column label="文件大小" width="100" align="center">
              <template #default="{ row }">
                {{ row.fileSizeKb ? (row.fileSizeKb > 1024 ? (row.fileSizeKb / 1024).toFixed(1) + ' MB' : row.fileSizeKb + ' KB') : '-' }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="140" fixed="right" align="center">
              <template #default="{ row }">
                <el-button link type="primary" @click="handlePreview(row)">预览</el-button>
                <el-button link type="primary" @click="handleDownload(row)">下载</el-button>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="!inv._drawings?.length && !inv._loading" style="text-align:center;color:#999;padding:20px">
            该询价单暂无匹配图纸
          </div>
        </el-collapse-item>
      </el-collapse>
    </template>

    <DxfPreview
      v-model="previewVisible"
      :drawing-id="previewDrawingId"
      :file-name="previewFileName"
    />
  </div>
</template>

<script setup name="ProcessorDrawing">
import { ref, reactive, computed, onMounted, onActivated } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listProcessorDrawings, downloadDrawing, download3dDrawingUrl } from '@/api/entrust/drawing'
import { getMyInvitations } from '@/api/entrust/inquiry'
import { getToken } from '@/utils/auth'
import DxfPreview from '@/components/DxfPreview/index.vue'

const route = useRoute()
const loading = ref(false)
const searchMode = ref(false)
const searchResults = ref([])
const queryParams = reactive({
  mold_code: '',
  part_code: '',
})

// 询价单列表（带图纸数据）
const inquiryList = ref([])
const expandedInquiries = ref([])

// 图纸缓存：mold_code → drawings[]
const drawingsCache = ref({})

const previewVisible = ref(false)
const previewDrawingId = ref(null)
const previewFileName = ref('')

function handlePreview(row) {
  previewDrawingId.value = row.id
  previewFileName.value = row.fileName || row.partCode || '图纸'
  previewVisible.value = true
}

function handleDownload(row) {
  const baseURL = import.meta.env.VITE_APP_BASE_API || ''
  const url = `${baseURL}${downloadDrawing(row.id)}`
  const a = document.createElement('a')
  a.href = url
  a.download = row.fileName || '图纸.dwg'
  a.click()
}

function handleDownload3d(item) {
  const baseURL = import.meta.env.VITE_APP_BASE_API || ''
  const url = `${baseURL}${download3dDrawingUrl(item.drawingId)}`
  const a = document.createElement('a')
  a.href = url
  a.download = item.moldCode + '.prt'
  a.click()
}

// 从图纸列表中提取去重的3D下载项（按模具号去重）
function extract3dList(drawings) {
  const seen = new Set()
  const result = []
  for (const d of drawings) {
    if (d.file3d && !seen.has(d.moldCode)) {
      seen.add(d.moldCode)
      result.push({ moldCode: d.moldCode, drawingId: d.id })
    }
  }
  return result
}

// 搜索模式的3D列表
const searchMode3dList = computed(() => extract3dList(searchResults.value))

// 询价模式的3D列表
function getInv3dList(inv) {
  return extract3dList(inv._drawings || [])
}

function applyRouteQuery() {
  if (route.query.mold_code) queryParams.mold_code = String(route.query.mold_code)
  if (route.query.part_code) queryParams.part_code = String(route.query.part_code)
}

function parseDrawingListResponse(res) {
  if (Array.isArray(res.data)) return res.data
  const payload = res.data
  return res.rows || payload?.rows || payload?.data || []
}

// 搜索模式
function handleSearch() {
  if (!queryParams.mold_code && !queryParams.part_code) {
    searchMode.value = false
    return
  }
  searchMode.value = true
  loading.value = true
  listProcessorDrawings({
    mold_code: queryParams.mold_code || undefined,
    part_code: queryParams.part_code || undefined,
    page_num: 1,
    page_size: 100,
  }).then(res => {
    searchResults.value = parseDrawingListResponse(res)
  }).catch(() => {
    ElMessage.error('加载图纸列表失败')
  }).finally(() => {
    loading.value = false
  })
}

function resetSearch() {
  queryParams.mold_code = ''
  queryParams.part_code = ''
  searchMode.value = false
  searchResults.value = []
}

// 询价单维度
function getInvMoldCount(inv) {
  const scope = inv.scope_json || []
  const moldSet = new Set(scope.map(s => s.mold_code).filter(Boolean))
  return moldSet.size
}

function getInvDrawings(inv) {
  return inv._drawings || []
}

async function loadInquiryDrawings(inv) {
  if (inv._drawings !== undefined) return
  inv._loading = true
  const scope = inv.scope_json || []
  // 收集所有 mold_code
  const moldCodes = [...new Set(scope.map(s => s.mold_code).filter(Boolean))]
  const allDrawings = []
  for (const mc of moldCodes) {
    if (drawingsCache.value[mc]) {
      allDrawings.push(...drawingsCache.value[mc])
      continue
    }
    try {
      const res = await listProcessorDrawings({ mold_code: mc, page_num: 1, page_size: 999 })
      const rows = parseDrawingListResponse(res)
      drawingsCache.value[mc] = rows
      allDrawings.push(...rows)
    } catch (e) {}
  }
  // 过滤：只保留 scope_json 中 part_no 匹配的图纸 + 合并图纸
  const partNos = scope.map(s => (s.part_no || s.part_code || '').toUpperCase()).filter(Boolean)
  const filtered = allDrawings.filter(d => {
    const pc = (d.partCode || '').toUpperCase()
    // 合并图纸（全部零件合并图）始终展示
    if (pc === 'MERGED') return true
    return partNos.some(pn => pc.startsWith(pn) || pn.startsWith(pc))
  })
  inv._drawings = filtered
  inv._loading = false
}

// 展开时加载图纸
function onExpandChange(activeNames) {
  for (const name of activeNames) {
    const inv = inquiryList.value.find(i => i.invitation_id === name)
    if (inv) loadInquiryDrawings(inv)
  }
}

// 初始化时如果从工单跳过来，自动进入搜索模式
function initFromRoute() {
  if (route.query.mold_code || route.query.part_code) {
    applyRouteQuery()
    handleSearch()
  }
}

async function loadInquiries() {
  loading.value = true
  try {
    const res = await getMyInvitations()
    if (res.code === 200) {
      inquiryList.value = (res.data || []).map(inv => ({ ...inv, _drawings: undefined, _loading: false }))
    }
  } catch (e) {}
  loading.value = false
}

onMounted(() => {
  initFromRoute()
  loadInquiries()
})

onActivated(() => {
  initFromRoute()
  loadInquiries()
})
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
.mt10 { margin-top: 10px; }
.inquiry-panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}
.inquiry-title-text {
  font-weight: 500;
  font-size: 14px;
}
.inquiry-mold-count {
  color: #909399;
  font-size: 12px;
  margin-left: auto;
}
.download-3d-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  background: #fdf6ec;
  border-radius: 4px;
  border: 1px solid #faecd8;
}
.download-3d-label {
  font-size: 13px;
  color: #e6a23c;
  font-weight: 500;
  white-space: nowrap;
}
</style>
