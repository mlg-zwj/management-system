<template>
  <div class="entrust-drawing-browse">
    <el-form :inline="true" :model="queryParams" class="mb8">
      <el-form-item v-if="showProjectSelect" label="项目编号">
        <el-select
          v-model="queryParams.project_no"
          placeholder="请选择项目编号"
          clearable
          filterable
          style="width: 280px"
          @change="onProjectChange"
        >
          <el-option label="全部项目" value="" />
          <el-option
            v-for="item in projectOptions"
            :key="item.projectNo"
            :label="formatProjectLabel(item)"
            :value="item.projectNo"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="模具编号">
        <el-select
          v-model="queryParams.mold_code"
          placeholder="请选择模具编号"
          clearable
          filterable
          style="width: 240px"
          @change="onMoldChange"
        >
          <el-option label="全部模具（折叠查看）" value="" />
          <el-option
            v-for="code in moldCodeOptions"
            :key="code"
            :label="code"
            :value="code"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="零件编号">
        <el-select
          v-model="queryParams.part_code"
          placeholder="请选择零件编号"
          clearable
          filterable
          style="width: 280px"
          @change="handleQuery"
        >
          <el-option label="全部零件" value="" />
          <el-option
            v-for="code in partCodeOptions"
            :key="code"
            :label="code"
            :value="code"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleQuery">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div v-if="queryParams.mold_code" class="current-mold-bar mb8">
      <span class="current-mold-label">当前模具：</span>
      <el-tag type="primary" size="large">{{ queryParams.mold_code }}</el-tag>
      <el-button link type="primary" @click="handleView2dMerged(queryParams.mold_code)">查看2D大图</el-button>
      <el-button link type="warning" @click="handleView3d(queryParams.mold_code)">查看3D</el-button>
    </div>

    <el-alert
      v-if="useMoldCollapseView"
      type="info"
      :closable="false"
      class="mb8"
      title="已选择全部模具，请点击下方模具编号展开查看对应图纸"
    />

    <!-- 全部模具：按模号折叠 -->
    <template v-if="useMoldCollapseView">
      <el-empty
        v-if="!moldCodeOptions.length"
        description="暂无模具图纸"
        :image-size="72"
      />
      <el-collapse v-else v-model="expandedMolds" accordion @change="onCollapseChange">
        <el-collapse-item
          v-for="mc in moldCodeOptions"
          :key="mc"
          :name="mc"
        >
          <template #title>
            <div class="mold-collapse-title">
              <span class="mold-collapse-code">{{ mc }}</span>
              <el-tag v-if="moldDrawingsCache[mc]" size="small" type="info">
                {{ moldDrawingsCache[mc].length }} 个文件
              </el-tag>
              <div class="mold-collapse-actions" @click.stop>
                <el-button
                  link
                  type="primary"
                  :loading="moldLoading[mc]"
                  @click="handleView2dMerged(mc, $event)"
                >
                  查看2D大图
                </el-button>
                <el-button
                  link
                  type="warning"
                  :loading="moldLoading[mc]"
                  @click="handleView3d(mc, $event)"
                >
                  查看3D
                </el-button>
              </div>
            </div>
          </template>
          <div v-loading="moldLoading[mc]">
            <el-table
              :data="moldDrawingsCache[mc] || []"
              border
              :size="tableSize"
            >
              <el-table-column label="零件编号" prop="partCode" min-width="140">
                <template #default="{ row }">
                  <el-tag v-if="(row.partCode || '').toUpperCase() === 'MERGED'" type="success" size="small">全部零件合并图</el-tag>
                  <span v-else>{{ row.partCode }}</span>
                </template>
              </el-table-column>
              <el-table-column label="文件名" prop="fileName" min-width="180" show-overflow-tooltip />
              <el-table-column label="文件大小" width="100" align="center">
                <template #default="{ row }">
                  {{ formatFileSize(row.fileSizeKb) }}
                </template>
              </el-table-column>
              <el-table-column label="操作" width="140" fixed="right" align="center">
                <template #default="{ row }">
                  <el-button link type="primary" @click="handlePreview(row)">预览</el-button>
                  <el-button link type="primary" @click="handleDownload(row)">下载</el-button>
                </template>
              </el-table-column>
            </el-table>
            <el-empty
              v-if="moldDrawingsCache[mc] && !moldDrawingsCache[mc].length && !moldLoading[mc]"
              description="该模具暂无图纸"
              :image-size="60"
            />
          </div>
        </el-collapse-item>
      </el-collapse>
    </template>

    <!-- 指定模具或零件筛选：平铺表格 -->
    <template v-else>
      <div v-if="drawing3dList.length" class="download-3d-bar mb8">
        <span class="download-3d-label">3D图纸：</span>
        <el-button
          v-for="item in drawing3dList"
          :key="item.moldCode"
          size="small"
          type="warning"
          plain
          @click="handleDownload3d(item)"
        >
          {{ item.moldCode }}.prt
        </el-button>
      </div>

      <el-table v-loading="loading" :data="drawingList" border :size="tableSize">
        <el-table-column label="零件编号" prop="partCode" min-width="140">
          <template #default="{ row }">
            <el-tag v-if="(row.partCode || '').toUpperCase() === 'MERGED'" type="success" size="small">全部零件合并图</el-tag>
            <span v-else>{{ row.partCode }}</span>
          </template>
        </el-table-column>
        <el-table-column label="文件名" prop="fileName" min-width="180" show-overflow-tooltip />
        <el-table-column label="文件大小" width="100" align="center">
          <template #default="{ row }">
            {{ formatFileSize(row.fileSizeKb) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="handlePreview(row)">预览</el-button>
            <el-button link type="primary" @click="handleDownload(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty
        v-if="!loading && !drawingList.length"
        :description="emptyDescription"
        :image-size="72"
      />

      <el-pagination
        v-model:current-page="queryParams.page_num"
        v-model:page-size="queryParams.page_size"
        :total="total"
        :page-sizes="[10, 20, 50, 100, 200]"
        layout="total, sizes, prev, pager, next"
        class="mt10"
        @size-change="getList"
        @current-change="getList"
      />
    </template>

    <DxfPreview
      v-model="previewVisible"
      :drawing-id="previewDrawingId"
      :file-name="previewFileName"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  listDrawings,
  listDrawingMoldCodes,
  listDrawingPartCodes,
  listDrawingProjectOptions,
  downloadDrawing,
  download3dDrawingUrl,
} from '@/api/entrust/drawing'
import DxfPreview from '@/components/DxfPreview/index.vue'

const props = defineProps({
  fixedProjectNo: {
    type: String,
    default: '',
  },
  initialProjectNo: {
    type: String,
    default: '',
  },
  showProjectSelect: {
    type: Boolean,
    default: true,
  },
  initialMoldCode: {
    type: String,
    default: '',
  },
  initialPartCode: {
    type: String,
    default: '',
  },
  pageSize: {
    type: Number,
    default: 50,
  },
  tableSize: {
    type: String,
    default: 'default',
  },
  autoLoad: {
    type: Boolean,
    default: true,
  },
})

const loading = ref(false)
const drawingList = ref([])
const projectOptions = ref([])
const moldCodeOptions = ref([])
const partCodeOptions = ref([])
const total = ref(0)
const expandedMolds = ref('')
const moldDrawingsCache = ref({})
const moldLoading = reactive({})

const queryParams = reactive({
  project_no: '',
  mold_code: '',
  part_code: '',
  page_num: 1,
  page_size: props.pageSize,
})

const previewVisible = ref(false)
const previewDrawingId = ref(null)
const previewFileName = ref('')

const useMoldCollapseView = computed(() => !queryParams.mold_code && !queryParams.part_code)

const emptyDescription = computed(() => {
  if (queryParams.project_no) {
    return '该项目暂无图纸，请先完成决策拆图或调整筛选条件'
  }
  return '暂无图纸，请选择项目或调整筛选条件'
})

const drawing3dList = computed(() => {
  const seen = new Set()
  const result = []
  for (const d of drawingList.value) {
    if (d.file3d && !seen.has(d.moldCode)) {
      seen.add(d.moldCode)
      result.push({ moldCode: d.moldCode, drawingId: d.id })
    }
  }
  return result
})

function formatFileSize(fileSizeKb) {
  if (!fileSizeKb) return '-'
  return fileSizeKb > 1024 ? `${(fileSizeKb / 1024).toFixed(1)} MB` : `${fileSizeKb} KB`
}

function getDrawingRowsForMold(moldCode) {
  const cached = moldDrawingsCache.value[moldCode]
  if (cached) return cached
  if (queryParams.mold_code === moldCode) return drawingList.value
  return []
}

function getMold3dItem(moldCode) {
  const rows = getDrawingRowsForMold(moldCode)
  const row = rows.find(d => d.file3d)
  if (!row) return null
  return { moldCode, drawingId: row.id }
}

function getMoldMergedDrawing(moldCode) {
  const rows = getDrawingRowsForMold(moldCode)
  return rows.find(d => (d.partCode || '').toUpperCase() === 'MERGED') || null
}

async function ensureMoldDrawingsLoaded(moldCode) {
  await loadMoldDrawings(moldCode)
}

async function handleView2dMerged(moldCode, event) {
  event?.stopPropagation()
  if (!moldCode) return
  try {
    await ensureMoldDrawingsLoaded(moldCode)
    const row = getMoldMergedDrawing(moldCode)
    if (!row) {
      ElMessage.warning('该模具暂无2D合并大图')
      return
    }
    handlePreview(row)
  } catch {
    ElMessage.error('加载2D大图失败')
  }
}

async function handleView3d(moldCode, event) {
  event?.stopPropagation()
  if (!moldCode) return
  try {
    await ensureMoldDrawingsLoaded(moldCode)
    const item = getMold3dItem(moldCode)
    if (!item) {
      ElMessage.warning('该模具暂无3D图纸')
      return
    }
    handleDownload3d(item)
  } catch {
    ElMessage.error('加载3D图纸失败')
  }
}

function clearMoldCollapseCache() {
  expandedMolds.value = ''
  moldDrawingsCache.value = {}
  Object.keys(moldLoading).forEach(key => {
    delete moldLoading[key]
  })
}

function formatProjectLabel(item) {
  const no = item.projectNo || ''
  const name = item.projectName || ''
  if (!name || name === no) return no
  const shortName = name.length > 28 ? `${name.slice(0, 28)}...` : name
  return `${no} · ${shortName}`
}

function filterParams(extra = {}) {
  return {
    project_no: queryParams.project_no || undefined,
    mold_code: queryParams.mold_code || undefined,
    part_code: queryParams.part_code || undefined,
    ...extra,
  }
}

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
  a.download = row.fileName || 'drawing.dwg'
  a.click()
}

function handleDownload3d(item) {
  const baseURL = import.meta.env.VITE_APP_BASE_API || ''
  const url = `${baseURL}${download3dDrawingUrl(item.drawingId)}`
  const a = document.createElement('a')
  a.href = url
  a.download = `${item.moldCode}.prt`
  a.click()
}

function parseDrawingListResponse(res) {
  if (Array.isArray(res.data)) return res.data
  return res.rows || res.data?.rows || res.data?.data || []
}

function parseTotal(res) {
  return res.total ?? res.data?.total ?? 0
}

async function loadProjectOptions() {
  if (!props.showProjectSelect) return
  try {
    const res = await listDrawingProjectOptions()
    projectOptions.value = Array.isArray(res.data) ? res.data : []
  } catch (e) {
    projectOptions.value = []
  }
}

async function loadMoldCodes() {
  try {
    const res = await listDrawingMoldCodes(filterParams())
    moldCodeOptions.value = Array.isArray(res.data) ? res.data : []
    if (queryParams.mold_code && !moldCodeOptions.value.includes(queryParams.mold_code)) {
      queryParams.mold_code = ''
    }
    if (useMoldCollapseView.value && moldCodeOptions.value.length) {
      prefetchMoldSummaries()
    }
  } catch (e) {
    moldCodeOptions.value = []
  }
}

function prefetchMoldSummaries() {
  moldCodeOptions.value.forEach(mc => {
    loadMoldDrawings(mc)
  })
}

async function loadPartCodes() {
  try {
    const res = await listDrawingPartCodes(filterParams())
    partCodeOptions.value = Array.isArray(res.data) ? res.data : []
    if (queryParams.part_code && !partCodeOptions.value.includes(queryParams.part_code)) {
      queryParams.part_code = ''
    }
  } catch (e) {
    partCodeOptions.value = []
  }
}

async function loadMoldDrawings(moldCode) {
  if (!moldCode || moldDrawingsCache.value[moldCode] !== undefined) {
    return
  }
  moldLoading[moldCode] = true
  try {
    const res = await listDrawings({
      project_no: queryParams.project_no || undefined,
      mold_code: moldCode,
      page_num: 1,
      page_size: 500,
    })
    moldDrawingsCache.value = {
      ...moldDrawingsCache.value,
      [moldCode]: parseDrawingListResponse(res),
    }
  } catch (e) {
    moldDrawingsCache.value = {
      ...moldDrawingsCache.value,
      [moldCode]: [],
    }
  } finally {
    moldLoading[moldCode] = false
  }
}

function onCollapseChange(activeNames) {
  const names = Array.isArray(activeNames) ? activeNames : [activeNames]
  names.filter(Boolean).forEach(loadMoldDrawings)
}

function onProjectChange() {
  queryParams.mold_code = ''
  queryParams.part_code = ''
  clearMoldCollapseCache()
  Promise.all([loadMoldCodes(), loadPartCodes()]).then(() => handleQuery())
}

function onMoldChange() {
  queryParams.part_code = ''
  clearMoldCollapseCache()
  loadPartCodes().then(() => handleQuery())
}

function getList() {
  if (useMoldCollapseView.value) {
    drawingList.value = []
    total.value = 0
    return
  }
  loading.value = true
  listDrawings({
    ...filterParams(),
    page_num: queryParams.page_num,
    page_size: queryParams.page_size,
  }).then(res => {
    drawingList.value = parseDrawingListResponse(res)
    total.value = parseTotal(res)
  }).catch(() => {
    ElMessage.error('加载图纸列表失败')
  }).finally(() => {
    loading.value = false
  })
}

function handleQuery() {
  queryParams.page_num = 1
  clearMoldCollapseCache()
  getList()
}

function resetQuery() {
  queryParams.project_no = props.fixedProjectNo || props.initialProjectNo || ''
  queryParams.mold_code = ''
  queryParams.part_code = ''
  queryParams.page_num = 1
  clearMoldCollapseCache()
  Promise.all([loadMoldCodes(), loadPartCodes()]).then(() => getList())
}

async function initBrowse() {
  queryParams.project_no = props.fixedProjectNo || props.initialProjectNo || ''
  queryParams.mold_code = props.initialMoldCode || ''
  queryParams.part_code = props.initialPartCode || ''
  queryParams.page_size = props.pageSize
  clearMoldCollapseCache()
  await loadProjectOptions()
  await loadMoldCodes()
  await loadPartCodes()
  if (props.autoLoad) {
    getList()
  }
}

watch(
  () => [props.fixedProjectNo, props.initialProjectNo, props.initialMoldCode, props.initialPartCode],
  () => {
    initBrowse()
  }
)

onMounted(() => {
  initBrowse()
})

defineExpose({ refresh: initBrowse })
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
.mt10 { margin-top: 10px; }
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
.current-mold-bar {
  display: flex;
  align-items: center;
  gap: 8px;
}
.current-mold-label {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
}
.mold-collapse-title {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding-right: 12px;
}
.mold-collapse-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}
.mold-collapse-code {
  font-weight: 600;
  color: #303133;
}
</style>
