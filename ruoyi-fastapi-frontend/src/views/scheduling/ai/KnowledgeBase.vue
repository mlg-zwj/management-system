<template>
  <div class="kb-page">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">RAG 知识库</h2>
          <a-tag color="blue" v-if="stats.total">{{ stats.total }} 条知识</a-tag>
          <a-tag :color="stats.use_semantic ? 'green' : 'orange'">
            {{ stats.use_semantic ? '语义检索' : '关键词检索' }}
          </a-tag>
        </div>
        <div class="toolbar-right">
          <a-button @click="loadStats"><template #icon><ReloadOutlined /></template></a-button>
          <a-button type="primary" @click="showAddModal">
            <template #icon><PlusOutlined /></template>
            添加知识
          </a-button>
        </div>
      </div>
    </a-card>

    <!-- 统计 -->
    <a-row :gutter="12" style="margin-top: 12px">
      <a-col :span="6"><a-card :bordered="false" class="stat-card"><a-statistic title="知识总数" :value="stats.total || 0" :value-style="{ color: '#1677ff' }" /></a-card></a-col>
      <a-col :span="6"><a-card :bordered="false" class="stat-card"><a-statistic title="异常案例(K1)" :value="stats.K1 || 0" :value-style="{ color: '#ff4d4f' }" /></a-card></a-col>
      <a-col :span="6"><a-card :bordered="false" class="stat-card"><a-statistic title="专家SOP(K2)" :value="stats.K2 || 0" :value-style="{ color: '#52c41a' }" /></a-card></a-col>
      <a-col :span="6"><a-card :bordered="false" class="stat-card"><a-statistic title="历史数据(K3)" :value="stats.K3 || 0" :value-style="{ color: '#722ed1' }" /></a-card></a-col>
    </a-row>

    <!-- 搜索 -->
    <a-card :bordered="false" style="margin-top: 12px; border-radius: 10px">
      <div style="display: flex; gap: 8px; margin-bottom: 16px">
        <a-input-search v-model:value="searchQuery" placeholder="输入关键词检索知识库 (如: NC02精度问题、磨床工时修正)"
          enter-button="检索" :loading="searching" @search="doSearch" style="flex: 1" />
        <a-select v-model:value="searchCategory" placeholder="类别" style="width: 140px" allow-clear>
          <a-select-option value="K1">异常案例</a-select-option>
          <a-select-option value="K2">专家SOP</a-select-option>
          <a-select-option value="K3">历史数据</a-select-option>
        </a-select>
      </div>

      <!-- 搜索结果 -->
      <div v-if="searchResults.length > 0">
        <a-divider orientation="left" style="font-size: 13px">检索结果 ({{ searchResults.length }} 条)</a-divider>
        <a-list :data-source="searchResults" size="small">
          <template #renderItem="{ item }">
            <a-list-item>
              <a-list-item-meta>
                <template #avatar>
                  <a-tag :color="catColor(item.category)">{{ catLabel(item.category) }}</a-tag>
                </template>
                <template #title>
                  {{ item.title }}
                  <a-tag size="small" style="margin-left: 8px">相关度: {{ (item.score * 100).toFixed(0) }}%</a-tag>
                </template>
                <template #description>{{ item.content }}</template>
              </a-list-item-meta>
            </a-list-item>
          </template>
        </a-list>
      </div>
    </a-card>

    <!-- 知识列表 -->
    <a-card :bordered="false" style="margin-top: 12px; border-radius: 10px">
      <a-tabs v-model:activeKey="activeTab" @change="loadEntries">
        <a-tab-pane key="" tab="全部" />
        <a-tab-pane key="K1" tab="异常案例" />
        <a-tab-pane key="K2" tab="专家SOP" />
        <a-tab-pane key="K3" tab="历史数据" />
      </a-tabs>
      <a-list :data-source="entries" size="small" :pagination="{ pageSize: 10 }">
        <template #renderItem="{ item }">
          <a-list-item>
            <a-list-item-meta>
              <template #avatar>
                <a-tag :color="catColor(item.category)">{{ item.id }}</a-tag>
              </template>
              <template #title>{{ item.title }}</template>
              <template #description>
                {{ item.content }}
                <div style="margin-top: 4px" v-if="item.tags?.length">
                  <a-tag v-for="t in item.tags" :key="t" size="small">{{ t }}</a-tag>
                </div>
              </template>
            </a-list-item-meta>
          </a-list-item>
        </template>
      </a-list>
    </a-card>

    <!-- 添加知识弹窗 -->
    <a-modal v-model:open="addVisible" title="添加知识条目" @ok="handleAdd" :confirm-loading="saving" width="600px">
      <a-form :model="form" layout="vertical">
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="类别" required>
              <a-select v-model:value="form.category">
                <a-select-option value="K1">K1 - 异常案例</a-select-option>
                <a-select-option value="K2">K2 - 专家SOP</a-select-option>
                <a-select-option value="K3">K3 - 历史数据</a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="标签 (逗号分隔)">
              <a-input v-model:value="form.tagsStr" placeholder="NC02, 精度, 校准" />
            </a-form-item>
          </a-col>
        </a-row>
        <a-form-item label="标题" required>
          <a-input v-model:value="form.title" placeholder="知识条目标题" />
        </a-form-item>
        <a-form-item label="内容" required>
          <a-textarea v-model:value="form.content" :rows="5" placeholder="详细描述案例/SOP/经验数据" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import { addRagEntry, fetchRagEntries, fetchRagStats, searchRag } from '@/api/scheduling/ai'
import { ReloadOutlined, PlusOutlined } from '@ant-design/icons-vue'

const stats = ref({})
const entries = ref([])
const searchQuery = ref('')
const searchCategory = ref(null)
const searchResults = ref([])
const searching = ref(false)
const activeTab = ref('')
const addVisible = ref(false)
const saving = ref(false)
const form = ref({ category: 'K1', title: '', content: '', tagsStr: '' })

function catColor(c) { return { K1: 'red', K2: 'green', K3: 'purple' }[c] || 'blue' }
function catLabel(c) { return { K1: '案例', K2: 'SOP', K3: '数据' }[c] || c }

async function loadStats() {
  try {
    const res = await fetchRagStats()
    stats.value = res.data
  } catch {}
}

async function loadEntries() {
  try {
    const res = await fetchRagEntries(activeTab.value ? { category: activeTab.value } : {})
    entries.value = res.data.entries || []
  } catch {}
}

async function doSearch() {
  if (!searchQuery.value.trim()) return
  searching.value = true
  searchResults.value = []
  try {
    const res = await searchRag({
      query: searchQuery.value,
      category: searchCategory.value || undefined,
      top_k: 10,
    })
    searchResults.value = res.data.results || []
    if (searchResults.value.length === 0) message.info('未找到相关知识')
  } catch (e) {
    message.error('检索失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    searching.value = false
  }
}

function showAddModal() {
  form.value = { category: 'K1', title: '', content: '', tagsStr: '' }
  addVisible.value = true
}

async function handleAdd() {
  if (!form.value.title || !form.value.content) { message.warning('请填写标题和内容'); return }
  saving.value = true
  try {
    await addRagEntry({
      category: form.value.category,
      title: form.value.title,
      content: form.value.content,
      tags: form.value.tagsStr ? form.value.tagsStr.split(/[,，]/).map(t => t.trim()).filter(Boolean) : [],
    })
    addVisible.value = false
    message.success('知识添加成功')
    loadStats()
    loadEntries()
  } catch (e) {
    message.error('添加失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => { loadStats(); loadEntries() })
</script>

<style lang="scss" scoped>
.kb-page { animation: fadeIn 0.25s ease; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.toolbar-card { border-radius: 10px;
  .toolbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
  .toolbar-left { display: flex; align-items: center; gap: 12px;
    .page-title { font-size: 18px; font-weight: 600; margin: 0; color: #141414; } }
  .toolbar-right { display: flex; align-items: center; gap: 8px; }
}
.stat-card { border-radius: 10px; }
</style>

