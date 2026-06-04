<template>
  <div class="tooling-page">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <div>
            <h2 class="page-title">刀具中心</h2>
            <div class="page-subtitle">一期基于现有排产、异常、报工、换型表接入</div>
          </div>
          <a-tag color="blue">frepple0</a-tag>
        </div>
        <div class="toolbar-right">
          <a-button @click="loadAll" :loading="loading.overview || loading.requirements || loading.profiles || loading.setups || loading.library">
            <template #icon><ReloadOutlined /></template>
            刷新
          </a-button>
        </div>
      </div>
    </a-card>

    <a-row :gutter="12" class="stat-row">
      <a-col v-for="card in statCards" :key="card.key" :xl="4" :md="8" :span="12">
        <a-card :bordered="false" class="stat-card stat-card-clickable" hoverable @click="openStatDetail(card)">
          <a-statistic :title="card.title" :value="card.value" :value-style="{ color: card.color }" />
          <div class="stat-hint">点击查看明细</div>
        </a-card>
      </a-col>
    </a-row>

    <a-alert
      type="info"
      show-icon
      class="info-alert"
      message="当前库里还没有完整刀具台账和寿命主数据，一期先把配刀规则、设备适配、换刀执行、异常和排程冲突联起来。"
    />

    <a-row :gutter="12" class="link-row">
      <a-col v-for="link in quickLinks" :key="link.key" :xl="4" :md="8" :span="12">
        <a-card hoverable class="link-card" @click="goToPage(link.path, link.query)">
          <div class="link-card-title">{{ link.title }}</div>
          <div class="link-card-desc">{{ link.description }}</div>
        </a-card>
      </a-col>
    </a-row>

    <a-row :gutter="12" class="summary-row">
      <a-col :xl="12" :span="24">
        <a-card :bordered="false" title="最近刀具异常" class="summary-card">
          <a-empty v-if="!recentExceptions.length" description="暂无刀具异常" />
          <div v-else class="event-list">
            <div v-for="item in recentExceptions" :key="item.id" class="event-item">
              <div class="event-main">
                <div class="event-head">
                  <a-tag :color="exceptionLevelColor(item.level)">{{ exceptionLevelLabel(item.level) }}</a-tag>
                  <strong>{{ item.affected_resource || '未绑定设备' }}</strong>
                  <span class="event-status">{{ exceptionStatusLabel(item.status) }}</span>
                </div>
                <div class="event-desc">{{ item.description || '未填写异常描述' }}</div>
                <div class="event-progress">
                  <a-progress :percent="exceptionProgress(item)" size="small" :show-info="false" />
                </div>
                <div class="event-meta">
                  <span>{{ formatDate(item.created_at) }}</span>
                  <span>处理人：{{ item.handler || '待指派' }}</span>
                  <span>进度：{{ exceptionProgress(item) }}%</span>
                </div>
              </div>
              <a-space wrap>
                <a-button
                  v-if="item.status === 'open'"
                  size="small"
                  type="primary"
                  @click="openExceptionAction(item, 'process')"
                >
                  指派处理
                </a-button>
                <a-button
                  v-else-if="item.status === 'processing'"
                  size="small"
                  type="primary"
                  ghost
                  @click="openExceptionAction(item, 'progress')"
                >
                  更新进度
                </a-button>
                <a-button size="small" @click="goToPage('/scheduling/planning/exception', { resource: item.affected_resource || null })">异常</a-button>
                <a-button size="small" type="primary" ghost @click="focusProfile(item.affected_resource)">设备</a-button>
              </a-space>
            </div>
          </div>
        </a-card>
      </a-col>
      <a-col :xl="12" :span="24">
        <a-card :bordered="false" title="刀具占用冲突" class="summary-card">
          <a-table
            :columns="conflictColumns"
            :data-source="conflicts"
            row-key="equipment_id"
            size="small"
            :pagination="false"
            :scroll="{ y: 260 }"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'risk_level'">
                <a-tag :color="riskColor(record.risk_level)">{{ riskLabel(record.risk_level) }}</a-tag>
              </template>
              <template v-else-if="column.key === 'action'">
                <a-space>
                  <a-button type="link" size="small" @click="focusProfile(record.equipment_id)">刀具档案</a-button>
                </a-space>
              </template>
            </template>
          </a-table>
        </a-card>
      </a-col>
    </a-row>

    <div ref="profilesAnchorRef"></div>
    <a-card :bordered="false" class="tabs-card">
      <a-tabs v-model:activeKey="activeTab">
        <a-tab-pane key="requirements" tab="工序配刀规则">
          <div class="tab-toolbar">
            <a-input-search
              v-model:value="requirementKeyword"
              placeholder="搜索工序 / 物料 / 刀具要求"
              style="width: 320px"
              allow-clear
              @search="loadRequirements"
            />
            <a-select
              v-model:value="requirementProcess"
              placeholder="工艺分类"
              style="width: 180px"
              allow-clear
              @change="loadRequirements"
            >
              <a-select-option v-for="item in requirementProcessTypes" :key="item" :value="item">{{ item }}</a-select-option>
            </a-select>
            <a-switch v-model:checked="configuredOnly" @change="loadRequirements" />
            <span class="switch-label">只看已配置</span>
          </div>
          <a-alert
            type="warning"
            show-icon
            class="tab-alert"
            message="为避免前端卡顿，未搜索时默认只加载前 200 条工序。"
          />
          <a-table :columns="requirementColumns" :data-source="requirementRows" row-key="name" size="small" :scroll="{ x: 1100 }">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'tool_requirement'">
                <span class="ellipsis-text">{{ record.tool_requirement || '未配置' }}</span>
              </template>
              <template v-else-if="column.key === 'last_report_time'">
                {{ formatDate(record.last_report_time) }}
              </template>
              <template v-else-if="column.key === 'action'">
                <a-space>
                  <a-button type="link" size="small" @click="openRequirement(record)">编辑</a-button>
                </a-space>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="profiles" tab="设备适配与温控">
          <div class="tab-toolbar">
            <a-input-search
              v-model:value="profileKeyword"
              placeholder="搜索设备 / 备注"
              style="width: 280px"
              allow-clear
              @search="loadProfiles"
            />
            <a-select
              v-model:value="profileCategory"
              placeholder="设备分类"
              style="width: 180px"
              allow-clear
              @change="loadProfiles"
            >
              <a-select-option v-for="item in profileCategories" :key="item" :value="item">{{ item }}</a-select-option>
            </a-select>
          </div>
          <a-table :columns="profileColumns" :data-source="profileRows" row-key="equipment_id" size="small" :scroll="{ x: 1180 }">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'is_compatible'">
                <a-tag :color="compatibilityColor(record.is_compatible)">{{ compatibilityLabel(record.is_compatible) }}</a-tag>
              </template>
              <template v-else-if="column.key === 'size_range'">
                {{ formatSizeRange(record) }}
              </template>
              <template v-else-if="column.key === 'temperature_range'">
                {{ formatTemperatureRange(record) }}
              </template>
              <template v-else-if="column.key === 'action'">
                <a-space>
                  <a-button type="link" size="small" @click="openProfile(record)">编辑</a-button>
                  <a-button type="link" size="small" @click="goToPage('/scheduling/resource/equipment', { resource: record.equipment_id })">设备</a-button>
                </a-space>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="setups" tab="换刀执行">
          <div class="tab-toolbar">
            <a-select
              v-model:value="setupStatus"
              placeholder="执行状态"
              style="width: 180px"
              allow-clear
              @change="loadSetups"
            >
              <a-select-option value="pending">待执行</a-select-option>
              <a-select-option value="in_progress">执行中</a-select-option>
              <a-select-option value="completed">已完成</a-select-option>
              <a-select-option value="cancelled">已取消</a-select-option>
            </a-select>
            <a-button type="primary" @click="openSetup">
              <template #icon><PlusOutlined /></template>
              新建换刀执行
            </a-button>
          </div>
          <a-table :columns="setupColumns" :data-source="setupRows" row-key="execution_id" size="small" :scroll="{ x: 1040 }">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'is_compatible'">
                <a-tag :color="compatibilityColor(record.is_compatible)">{{ compatibilityLabel(record.is_compatible) }}</a-tag>
              </template>
              <template v-else-if="column.key === 'status'">
                <a-tag :color="setupStatusColor(record.status)">{{ setupStatusLabel(record.status) }}</a-tag>
              </template>
              <template v-else-if="column.key === 'start_time' || column.key === 'end_time'">
                {{ formatDate(record[column.key]) }}
              </template>
              <template v-else-if="column.key === 'action'">
                <a-space>
                  <a-button v-if="record.status === 'pending'" type="link" size="small" @click="runSetupAction(record, 'start')">开始</a-button>
                  <a-button v-if="record.status === 'in_progress'" type="link" size="small" @click="runSetupAction(record, 'complete')">完成</a-button>
                  <a-button v-if="!['completed', 'cancelled'].includes(record.status)" type="link" size="small" danger @click="runSetupAction(record, 'cancel')">取消</a-button>
                </a-space>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="library" tab="刀库">
          <div class="tab-toolbar">
            <a-input-search
              v-model:value="libraryKeyword"
              placeholder="搜索刀号 / 名称 / 种类 / 刀型 / 规格"
              style="width: 320px"
              allow-clear
              @search="loadLibrary"
            />
            <a-select
              v-model:value="libraryCategory"
              placeholder="刀具种类"
              style="width: 160px"
              allow-clear
              @change="loadLibrary"
            >
              <a-select-option v-for="item in libraryCategories" :key="item" :value="item">{{ item }}</a-select-option>
            </a-select>
            <a-select
              v-model:value="libraryToolType"
              placeholder="刀型"
              style="width: 180px"
              allow-clear
              @change="loadLibrary"
            >
              <a-select-option v-for="item in libraryToolTypes" :key="item" :value="item">{{ item }}</a-select-option>
            </a-select>
            <a-select
              v-model:value="libraryStatus"
              placeholder="库存状态"
              style="width: 160px"
              allow-clear
              @change="loadLibrary"
            >
              <a-select-option v-for="item in libraryStatuses" :key="item" :value="item">{{ item }}</a-select-option>
            </a-select>
          </div>
          <a-alert
            type="info"
            show-icon
            class="tab-alert"
            message="这里展示刀库中的刀具种类、刀型和基础库存信息，方便在刀具中心里直接查看刀具结构。"
          />
          <a-table :columns="libraryColumns" :data-source="libraryRows" row-key="tool_id" size="small" :loading="loading.library" :scroll="{ x: 1680 }">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'tool_status'">
                <a-tag :color="toolLibraryStatusColor(record.tool_status)">{{ record.tool_status || '-' }}</a-tag>
              </template>
            </template>
          </a-table>
        </a-tab-pane>
      </a-tabs>
    </a-card>

    <a-modal v-model:open="requirementVisible" title="编辑配刀规则" :confirm-loading="savingRequirement" @ok="saveRequirement">
      <a-form :model="requirementForm" layout="vertical">
        <a-form-item label="工序">
          <a-input v-model:value="requirementForm.name" disabled />
        </a-form-item>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="工艺分类"><a-input v-model:value="requirementForm.process_type" disabled /></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="物料"><a-input v-model:value="requirementForm.item_id" disabled /></a-form-item></a-col>
        </a-row>
        <a-form-item label="换刀/装夹时间(分钟)">
          <a-input-number v-model:value="requirementForm.setup_time" :min="0" style="width: 100%" />
        </a-form-item>
        <a-form-item label="刀具要求">
          <a-textarea v-model:value="requirementForm.tool_requirement" :rows="4" placeholder="例如：平底刀 Φ12；备用刀 T05；首件确认后切换精加工刀具" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal v-model:open="profileVisible" title="编辑设备刀具档案" :confirm-loading="savingProfile" @ok="saveProfile">
      <a-form :model="profileForm" layout="vertical">
        <a-form-item label="设备">
          <a-input v-model:value="profileForm.equipment_id" disabled />
        </a-form-item>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="最小尺寸"><a-input-number v-model:value="profileForm.min_part_size" :min="0" style="width: 100%" /></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="最大尺寸"><a-input-number v-model:value="profileForm.max_part_size" :min="0" style="width: 100%" /></a-form-item></a-col>
        </a-row>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="尺寸单位"><a-input v-model:value="profileForm.size_unit" /></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="兼容"><a-switch v-model:checked="profileForm.is_compatible" /></a-form-item></a-col>
        </a-row>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="预热时间(分钟)"><a-input-number v-model:value="profileForm.preheat_time" :min="0" style="width: 100%" /></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="冷却时间(分钟)"><a-input-number v-model:value="profileForm.cooling_time" :min="0" style="width: 100%" /></a-form-item></a-col>
        </a-row>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="最低温度"><a-input-number v-model:value="profileForm.min_temperature" style="width: 100%" /></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="最高温度"><a-input-number v-model:value="profileForm.max_temperature" style="width: 100%" /></a-form-item></a-col>
        </a-row>
        <a-form-item label="备注">
          <a-textarea v-model:value="profileForm.notes" :rows="3" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal v-model:open="setupVisible" title="新建换刀执行" :confirm-loading="savingSetup" @ok="saveSetup">
      <a-form :model="setupForm" layout="vertical">
        <a-alert
          v-if="incompatibleEquipmentCount"
          type="warning"
          show-icon
          class="exception-action-alert"
          :message="`当前有 ${incompatibleEquipmentCount} 台设备被标记为不兼容，不能新建换刀执行；如需使用，请先到设备刀具档案中改为兼容。`"
        />
        <a-row :gutter="12">
          <a-col :span="12">
            <a-form-item label="设备" required>
              <a-select v-model:value="setupForm.equipment_id" show-search placeholder="选择设备">
                <a-select-option v-for="item in equipmentOptions" :key="item.value" :value="item.value" :disabled="item.disabled">{{ item.label }}</a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="换型类型" required>
              <a-select v-model:value="setupForm.setup_type_id" placeholder="选择换型类型">
                <a-select-option v-for="item in setupTypes" :key="item.setup_type_id" :value="item.setup_type_id">{{ item.name }}</a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
        </a-row>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="状态"><a-select v-model:value="setupForm.status"><a-select-option value="pending">待执行</a-select-option><a-select-option value="in_progress">执行中</a-select-option></a-select></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="执行人"><a-input v-model:value="setupForm.operator" /></a-form-item></a-col>
        </a-row>
        <a-row :gutter="12">
          <a-col :span="12"><a-form-item label="计划开始"><a-date-picker v-model:value="setupForm.start_time" show-time value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" /></a-form-item></a-col>
          <a-col :span="12"><a-form-item label="预计时长(分钟)"><a-input-number v-model:value="setupForm.duration" :min="0" style="width: 100%" /></a-form-item></a-col>
        </a-row>
        <a-form-item label="备注"><a-textarea v-model:value="setupForm.notes" :rows="3" /></a-form-item>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="exceptionActionVisible"
      :title="exceptionActionMode === 'process' ? '指派刀具异常处理' : '更新刀具异常进度'"
      :confirm-loading="savingExceptionAction"
      ok-text="提交"
      cancel-text="取消"
      @ok="submitExceptionAction"
    >
      <a-form :model="exceptionActionForm" layout="vertical">
        <a-alert
          v-if="exceptionActionRecord"
          type="info"
          show-icon
          class="exception-action-alert"
          :message="`${exceptionActionRecord.affected_resource || '未绑定设备'}：${exceptionActionRecord.description || '未填写异常描述'}，当前进度 ${exceptionProgress(exceptionActionRecord)}%`"
        />
        <a-form-item label="处理人" required>
          <a-input v-model:value="exceptionActionForm.handler" placeholder="例如：张工 / 设备班组" />
        </a-form-item>
        <a-form-item label="处理进度(%)" required>
          <a-space direction="vertical" style="width: 100%" :size="8">
            <a-slider v-model:value="exceptionActionForm.progress" :min="0" :max="100" />
            <a-input-number v-model:value="exceptionActionForm.progress" :min="0" :max="100" style="width: 160px" />
            <span class="form-hint">进度达到 100% 时，这条异常会自动从“最近刀具异常”中移除。</span>
          </a-space>
        </a-form-item>
        <a-form-item :label="exceptionActionForm.progress >= 100 ? '处理结果' : exceptionActionMode === 'process' ? '处理安排' : '处理说明'" required>
          <a-textarea
            v-model:value="exceptionActionForm.resolution"
            :rows="4"
            :placeholder="exceptionActionForm.progress >= 100 ? '填写处理结果、换刀情况和复检结论' : exceptionActionMode === 'process' ? '填写指派安排、复检要求或响应说明' : '填写当前处理进展、问题定位或下一步安排'"
          />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-drawer v-model:open="detailVisible" :title="detailState.title" width="1080">
      <a-space direction="vertical" style="width: 100%" :size="12">
        <a-alert v-if="detailState.description" type="info" show-icon :message="detailState.description" />
        <a-alert
          v-if="detailState.capped"
          type="warning"
          show-icon
          :message="`当前为保证页面稳定，仅展示前 ${detailState.rows.length} 条记录；统计卡显示总数为 ${detailState.total} 条。`"
        />
        <a-empty v-if="!detailLoading && !detailState.rows.length" description="暂无明细数据" />
        <a-table
          v-else
          :loading="detailLoading"
          :columns="detailColumns"
          :data-source="detailState.rows"
          :row-key="detailRowKey"
          size="small"
          :pagination="{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }"
          :scroll="{ x: 980 }"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'level'">
              <a-tag :color="exceptionLevelColor(record.level)">{{ exceptionLevelLabel(record.level) }}</a-tag>
            </template>
            <template v-else-if="column.key === 'status'">
              <a-tag :color="detailState.key === 'setups' ? setupStatusColor(record.status) : exceptionStatusColor(record.status)">
                {{ detailState.key === 'setups' ? setupStatusLabel(record.status) : exceptionStatusLabel(record.status) }}
              </a-tag>
            </template>
            <template v-else-if="column.key === 'progress'">
              {{ exceptionProgress(record) }}%
            </template>
            <template v-else-if="column.key === 'created_at' || column.key === 'closed_at' || column.key === 'last_report_time' || column.key === 'start_time' || column.key === 'end_time'">
              {{ formatDate(record[column.key]) }}
            </template>
            <template v-else-if="column.key === 'is_compatible'">
              <a-tag :color="compatibilityColor(record.is_compatible)">{{ compatibilityLabel(record.is_compatible) }}</a-tag>
            </template>
            <template v-else-if="column.key === 'size_range'">
              {{ formatSizeRange(record) }}
            </template>
            <template v-else-if="column.key === 'temperature_range'">
              {{ formatTemperatureRange(record) }}
            </template>
            <template v-else-if="column.key === 'tool_requirement'">
              <span class="ellipsis-text">{{ record.tool_requirement || '未配置' }}</span>
            </template>
            <template v-else-if="column.key === 'action'">
              <a-space>
                <a-button v-if="detailState.key === 'requirements'" type="link" size="small" @click="openRequirement(record)">编辑</a-button>

                <a-button v-if="['exceptions', 'openExceptions'].includes(detailState.key)" type="link" size="small" @click="goToPage('/scheduling/planning/exception', { resource: record.affected_resource || null })">异常中心</a-button>
                <a-button v-if="['exceptions', 'openExceptions'].includes(detailState.key)" type="link" size="small" @click="focusProfile(record.affected_resource)">设备</a-button>
                <a-button
                  v-if="['exceptions', 'openExceptions'].includes(detailState.key) && record.status === 'open'"
                  type="link"
                  size="small"
                  @click="openExceptionAction(record, 'process')"
                >
                  处理
                </a-button>
                <a-button
                  v-if="['exceptions', 'openExceptions'].includes(detailState.key) && record.status === 'processing'"
                  type="link"
                  size="small"
                  @click="openExceptionAction(record, 'progress')"
                >
                  更新进度
                </a-button>

                <a-button v-if="['profiles', 'temperature'].includes(detailState.key)" type="link" size="small" @click="openProfile(record)">编辑</a-button>
                <a-button v-if="['profiles', 'temperature'].includes(detailState.key)" type="link" size="small" @click="goToPage('/scheduling/resource/equipment', { resource: record.equipment_id })">设备</a-button>

                <a-button v-if="detailState.key === 'setups' && record.status === 'pending'" type="link" size="small" @click="runSetupAction(record, 'start')">开始</a-button>
                <a-button v-if="detailState.key === 'setups' && record.status === 'in_progress'" type="link" size="small" @click="runSetupAction(record, 'complete')">完成</a-button>
                <a-button v-if="detailState.key === 'setups' && !['completed', 'cancelled'].includes(record.status)" type="link" size="small" danger @click="runSetupAction(record, 'cancel')">取消</a-button>
              </a-space>
            </template>
          </template>
        </a-table>
      </a-space>
    </a-drawer>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import { PlusOutlined, ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchExceptions, updateException } from '@/api/scheduling/exceptions'
import {
  fetchToolingLibrary,
  fetchToolingOverview,
  fetchToolingProfiles,
  fetchToolingRequirements,
  fetchToolingSetups,
  runToolingSetupAction,
  saveToolingProfile,
  saveToolingRequirement,
  saveToolingSetup,
} from '@/api/scheduling/tooling'
import { formatBackendDateTime } from '@/utils/backendDateTime'
import { buildContextRoute, normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'

const route = useRoute()
const router = useRouter()
const activeTab = ref(normalizeQueryValue(route.query.tab) || 'requirements')

const loading = reactive({
  overview: false,
  requirements: false,
  profiles: false,
  setups: false,
  library: false,
})

const overview = ref({ kpis: {}, recent_tool_exceptions: [], conflicts: [], work_report_summary: [], process_catalog: [] })
const requirementRows = ref([])
const requirementProcessTypes = ref([])
const profileRows = ref([])
const profileCategories = ref([])
const setupRows = ref([])
const setupTypes = ref([])
const libraryRows = ref([])
const libraryCategories = ref([])
const libraryToolTypes = ref([])
const libraryStatuses = ref([])

const requirementKeyword = ref('')
const requirementProcess = ref(undefined)
const configuredOnly = ref(false)
const profileKeyword = ref(normalizeQueryValue(route.query.resource) || '')
const profileCategory = ref(undefined)
const setupStatus = ref(undefined)
const libraryKeyword = ref('')
const libraryCategory = ref(undefined)
const libraryToolType = ref(undefined)
const libraryStatus = ref(undefined)

const requirementVisible = ref(false)
const profileVisible = ref(false)
const setupVisible = ref(false)
const detailVisible = ref(false)
const detailLoading = ref(false)
const savingRequirement = ref(false)
const savingProfile = ref(false)
const savingSetup = ref(false)
const profilesAnchorRef = ref(null)
const exceptionActionVisible = ref(false)
const savingExceptionAction = ref(false)
const exceptionActionMode = ref('process')
const exceptionActionRecord = ref(null)

const requirementForm = ref({ name: '', process_type: '', item_id: '', setup_time: null, tool_requirement: '' })
const profileForm = ref({
  equipment_id: '',
  min_part_size: null,
  max_part_size: null,
  size_unit: 'mm',
  is_compatible: true,
  preheat_time: null,
  cooling_time: null,
  min_temperature: null,
  max_temperature: null,
  notes: '',
})
const setupForm = ref({ equipment_id: '', setup_type_id: null, status: 'pending', operator: '', start_time: null, duration: null, notes: '' })
const exceptionActionForm = ref({ handler: '', progress: 0, resolution: '' })
const detailState = reactive({
  key: '',
  title: '',
  description: '',
  rows: [],
  total: 0,
  capped: false,
})

const kpis = computed(() => overview.value.kpis || {})
const recentExceptions = computed(() =>
  (overview.value.recent_tool_exceptions || []).filter(
    (item) => ['open', 'processing'].includes(item.status) && exceptionProgress(item) < 100
  )
)
const conflicts = computed(() => overview.value.conflicts || [])

const statCards = computed(() => [
  { key: 'requirements', title: '已配置配刀规则', value: Number(kpis.value.configured_requirement_count || 0), color: '#1677ff' },
  { key: 'exceptions', title: '刀具异常总数', value: Number(kpis.value.tool_exception_count || 0), color: '#ff4d4f' },
  { key: 'openExceptions', title: '待处理刀具异常', value: Number(kpis.value.open_tool_exception_count || 0), color: '#fa8c16' },
  { key: 'profiles', title: '适配档案数', value: Number(kpis.value.adaptation_count || 0), color: '#13c2c2' },
  { key: 'temperature', title: '温控档案数', value: Number(kpis.value.temperature_count || 0), color: '#722ed1' },
  { key: 'setups', title: '换刀执行记录', value: Number(kpis.value.setup_execution_count || 0), color: '#52c41a' },
])

const quickLinks = computed(() => [
  { key: 'equipment', title: '设备管理', description: '查看设备与刀具适配', path: '/scheduling/resource/equipment', query: { resource: normalizeQueryValue(route.query.resource) || null } },
  { key: 'exceptions', title: '异常中心', description: '进入刀具异常闭环', path: '/scheduling/planning/exception', query: { resource: normalizeQueryValue(route.query.resource) || null } },
  { key: 'route', title: '工艺调整', description: '联看工序与配刀要求', path: '/scheduling/planning/route-adjustment', query: {} },
])

const equipmentOptions = computed(() =>
  profileRows.value.map((item) => ({
    value: item.equipment_id,
    label: `${item.equipment_id}${item.equipment_name ? ` - ${item.equipment_name}` : ''}${
      item.is_compatible === false ? ' [不兼容]' : item.adaptation_id == null ? ' [未配置档案]' : ''
    }`,
    disabled: item.is_compatible === false,
  }))
)

const incompatibleEquipmentCount = computed(() =>
  equipmentOptions.value.filter((item) => item.disabled).length
)

const selectedSetupEquipmentProfile = computed(() =>
  profileRows.value.find((item) => item.equipment_id === setupForm.value.equipment_id) || null
)

const conflictColumns = [
  { title: '设备', dataIndex: 'equipment_id', key: 'equipment_id', width: 120 },
  { title: '分类', dataIndex: 'category', key: 'category', width: 120 },
  { title: '工单数', dataIndex: 'order_count', key: 'order_count', width: 80 },
  { title: '刀具异常', dataIndex: 'open_tool_exceptions', key: 'open_tool_exceptions', width: 90 },
  { title: '风险', key: 'risk_level', width: 90 },
  { title: '操作', key: 'action', width: 160, fixed: 'right' },
]

const requirementColumns = [
  { title: '工序', dataIndex: 'name', key: 'name', width: 180, fixed: 'left' },
  { title: '工艺分类', dataIndex: 'process_type', key: 'process_type', width: 120 },
  { title: '物料', dataIndex: 'item_id', key: 'item_id', width: 160 },
  { title: '部门', dataIndex: 'department', key: 'department', width: 120 },
  { title: '装夹时间(分)', dataIndex: 'setup_time', key: 'setup_time', width: 110 },
  { title: '刀具要求', key: 'tool_requirement', width: 320 },
  { title: '排产次数', dataIndex: 'plan_count', key: 'plan_count', width: 90 },
  { title: '报工次数', dataIndex: 'report_count', key: 'report_count', width: 90 },
  { title: '最近报工', key: 'last_report_time', width: 150 },
  { title: '操作', key: 'action', width: 130, fixed: 'right' },
]

const profileColumns = [
  { title: '设备', dataIndex: 'equipment_id', key: 'equipment_id', width: 120, fixed: 'left' },
  { title: '设备名称', dataIndex: 'equipment_name', key: 'equipment_name', width: 160 },
  { title: '分类', dataIndex: 'category', key: 'category', width: 120 },
  { title: '状态', dataIndex: 'machine_status', key: 'machine_status', width: 100 },
  { title: '兼容性', key: 'is_compatible', width: 90 },
  { title: '适配尺寸', key: 'size_range', width: 180 },
  { title: '温控范围', key: 'temperature_range', width: 180 },
  { title: '备注', dataIndex: 'notes', key: 'notes', width: 220, ellipsis: true },
  { title: '操作', key: 'action', width: 120, fixed: 'right' },
]

const setupColumns = [
  { title: '编号', dataIndex: 'execution_id', key: 'execution_id', width: 80 },
  { title: '设备', dataIndex: 'equipment_id', key: 'equipment_id', width: 120 },
  { title: '兼容性', key: 'is_compatible', width: 100 },
  { title: '换型类型', dataIndex: 'setup_type_name', key: 'setup_type_name', width: 120 },
  { title: '状态', key: 'status', width: 100 },
  { title: '执行人', dataIndex: 'operator', key: 'operator', width: 100 },
  { title: '开始时间', key: 'start_time', width: 150 },
  { title: '结束时间', key: 'end_time', width: 150 },
  { title: '时长(分)', dataIndex: 'duration', key: 'duration', width: 90 },
  { title: '备注', dataIndex: 'notes', key: 'notes', width: 220, ellipsis: true },
  { title: '操作', key: 'action', width: 140, fixed: 'right' },
]

const libraryColumns = [
  { title: '刀号', dataIndex: 'tool_code', key: 'tool_code', width: 140, fixed: 'left' },
  { title: '刀具名称', dataIndex: 'tool_name', key: 'tool_name', width: 180 },
  { title: '刀具种类', dataIndex: 'tool_category', key: 'tool_category', width: 120 },
  { title: '刀型', dataIndex: 'tool_type', key: 'tool_type', width: 140 },
  { title: '规格', dataIndex: 'specification', key: 'specification', width: 140 },
  { title: '材质', dataIndex: 'material', key: 'material', width: 120 },
  { title: '品牌', dataIndex: 'brand', key: 'brand', width: 120 },
  { title: '适用设备', dataIndex: 'applicable_machine', key: 'applicable_machine', width: 220, ellipsis: true },
  { title: '库存', dataIndex: 'quantity', key: 'quantity', width: 90 },
  { title: '安全库存', dataIndex: 'safety_stock', key: 'safety_stock', width: 100 },
  { title: '状态', key: 'tool_status', width: 100 },
  { title: '备注', dataIndex: 'notes', key: 'notes', width: 220, ellipsis: true },
]

const detailColumnsMap = {
  requirements: [
    { title: '工序', dataIndex: 'name', key: 'name', width: 180 },
    { title: '工艺分类', dataIndex: 'process_type', key: 'process_type', width: 120 },
    { title: '物料', dataIndex: 'item_id', key: 'item_id', width: 160 },
    { title: '装夹时间(分)', dataIndex: 'setup_time', key: 'setup_time', width: 110 },
    { title: '刀具要求', key: 'tool_requirement', width: 320 },
    { title: '排产次数', dataIndex: 'plan_count', key: 'plan_count', width: 90 },
    { title: '最近报工', key: 'last_report_time', width: 150 },
    { title: '操作', key: 'action', width: 130, fixed: 'right' },
  ],
  exceptions: [
    { title: '编号', dataIndex: 'id', key: 'id', width: 80 },
    { title: '级别', key: 'level', width: 90 },
    { title: '设备', dataIndex: 'affected_resource', key: 'affected_resource', width: 120 },
    { title: '状态', key: 'status', width: 100 },
    { title: '处理人', dataIndex: 'handler', key: 'handler', width: 120 },
    { title: '进度', key: 'progress', width: 90 },
    { title: '预计工时', dataIndex: 'est_hours', key: 'est_hours', width: 100 },
    { title: '异常描述', dataIndex: 'description', key: 'description', width: 320, ellipsis: true },
    { title: '上报时间', key: 'created_at', width: 150 },
    { title: '操作', key: 'action', width: 150, fixed: 'right' },
  ],
  openExceptions: [
    { title: '编号', dataIndex: 'id', key: 'id', width: 80 },
    { title: '级别', key: 'level', width: 90 },
    { title: '设备', dataIndex: 'affected_resource', key: 'affected_resource', width: 120 },
    { title: '状态', key: 'status', width: 100 },
    { title: '处理人', dataIndex: 'handler', key: 'handler', width: 120 },
    { title: '进度', key: 'progress', width: 90 },
    { title: '异常描述', dataIndex: 'description', key: 'description', width: 320, ellipsis: true },
    { title: '上报时间', key: 'created_at', width: 150 },
    { title: '操作', key: 'action', width: 150, fixed: 'right' },
  ],
  profiles: [
    { title: '设备', dataIndex: 'equipment_id', key: 'equipment_id', width: 120 },
    { title: '设备名称', dataIndex: 'equipment_name', key: 'equipment_name', width: 160 },
    { title: '分类', dataIndex: 'category', key: 'category', width: 120 },
    { title: '兼容性', key: 'is_compatible', width: 90 },
    { title: '适配尺寸', key: 'size_range', width: 180 },
    { title: '备注', dataIndex: 'notes', key: 'notes', width: 240, ellipsis: true },
    { title: '操作', key: 'action', width: 120, fixed: 'right' },
  ],
  temperature: [
    { title: '设备', dataIndex: 'equipment_id', key: 'equipment_id', width: 120 },
    { title: '设备名称', dataIndex: 'equipment_name', key: 'equipment_name', width: 160 },
    { title: '分类', dataIndex: 'category', key: 'category', width: 120 },
    { title: '温控范围', key: 'temperature_range', width: 220 },
    { title: '备注', dataIndex: 'notes', key: 'notes', width: 240, ellipsis: true },
    { title: '操作', key: 'action', width: 120, fixed: 'right' },
  ],
  setups: [
    { title: '编号', dataIndex: 'execution_id', key: 'execution_id', width: 80 },
    { title: '设备', dataIndex: 'equipment_id', key: 'equipment_id', width: 120 },
    { title: '兼容性', key: 'is_compatible', width: 100 },
    { title: '换型类型', dataIndex: 'setup_type_name', key: 'setup_type_name', width: 120 },
    { title: '状态', key: 'status', width: 100 },
    { title: '执行人', dataIndex: 'operator', key: 'operator', width: 100 },
    { title: '开始时间', key: 'start_time', width: 150 },
    { title: '结束时间', key: 'end_time', width: 150 },
    { title: '时长(分)', dataIndex: 'duration', key: 'duration', width: 90 },
    { title: '操作', key: 'action', width: 120, fixed: 'right' },
  ],
}

const detailColumns = computed(() => detailColumnsMap[detailState.key] || [])

function formatDate(value) {
  return formatBackendDateTime(value, { withSeconds: false })
}

function formatSizeRange(record) {
  if (record.min_part_size == null && record.max_part_size == null) return record.part_size_range || '-'
  const unit = record.size_unit || 'mm'
  return `${record.min_part_size ?? 0} - ${record.max_part_size ?? 0} ${unit}`
}

function formatTemperatureRange(record) {
  const hasWindow = record.min_temperature != null || record.max_temperature != null
  const hasDuration = record.preheat_time != null || record.cooling_time != null
  if (!hasWindow && !hasDuration) return '-'
  const temperature = hasWindow ? `${record.min_temperature ?? '-'} ~ ${record.max_temperature ?? '-'}°C` : '未设温度'
  const duration = hasDuration ? ` / 预热${record.preheat_time ?? 0}分 冷却${record.cooling_time ?? 0}分` : ''
  return `${temperature}${duration}`
}

function exceptionLevelLabel(level) {
  return { urgent: '紧急', important: '重要', normal: '一般' }[level] || level || '一般'
}

function exceptionLevelColor(level) {
  return { urgent: 'red', important: 'orange', normal: 'blue' }[level] || 'default'
}

function exceptionStatusLabel(status) {
  return { open: '待处理', processing: '处理中', closed: '已关闭' }[status] || status || '待处理'
}

function exceptionStatusColor(status) {
  return { open: 'red', processing: 'orange', closed: 'green' }[status] || 'default'
}

function normalizeExceptionProgress(value) {
  if (value == null || value === '') return null
  const parsed = Number(value)
  if (Number.isNaN(parsed)) return null
  return Math.max(0, Math.min(100, Math.round(parsed)))
}

function cleanExceptionResolution(value) {
  return String(value || '').replace(/^\s*\[progress:\d{1,3}\]\s*/i, '').trim()
}

function exceptionProgress(recordOrStatus) {
  if (recordOrStatus && typeof recordOrStatus === 'object') {
    const explicitProgress = normalizeExceptionProgress(recordOrStatus.progress)
    if (explicitProgress != null) return explicitProgress

    const match = String(recordOrStatus.resolution || '').match(/^\s*\[progress:(\d{1,3})\]\s*/i)
    if (match) {
      return normalizeExceptionProgress(match[1]) ?? 0
    }

    return { open: 0, processing: 60, closed: 100 }[recordOrStatus.status] || 0
  }
  return { open: 0, processing: 60, closed: 100 }[recordOrStatus] || 0
}

function riskLabel(level) {
  return { high: '高', medium: '中', low: '低' }[level] || level || '低'
}

function riskColor(level) {
  return { high: 'red', medium: 'orange', low: 'blue' }[level] || 'default'
}

function setupStatusLabel(status) {
  return { pending: '待执行', in_progress: '执行中', completed: '已完成', cancelled: '已取消' }[status] || status || '待执行'
}

function setupStatusColor(status) {
  return { pending: 'blue', in_progress: 'orange', completed: 'green', cancelled: 'default' }[status] || 'default'
}

function compatibilityLabel(value) {
  if (value === false) return '不兼容'
  if (value === true) return '兼容'
  return '未配置'
}

function compatibilityColor(value) {
  if (value === false) return 'red'
  if (value === true) return 'green'
  return 'default'
}

function toolLibraryStatusColor(status) {
  return { '在库': 'blue', '在用': 'green', '待修': 'orange', '报废': 'red' }[status] || 'default'
}

function goToPage(path, query = {}) {
  router.push(buildContextRoute(route, path, query))
}

function detailRowKey(record) {
  return (
    record.id ||
    record.execution_id ||
    record.equipment_id ||
    record.name ||
    record.temperature_id ||
    record.adaptation_id ||
    JSON.stringify(record)
  )
}

async function focusProfile(resource) {
  if (!resource) return
  activeTab.value = 'profiles'
  profileKeyword.value = resource
  replaceRouteQuery(router, route, { resource, tab: 'profiles' })
  await loadProfiles()
  await nextTick()

  const anchor = profilesAnchorRef.value?.$el || profilesAnchorRef.value
  if (anchor?.scrollIntoView) {
    anchor.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const exactMatch = profileRows.value.find((item) => item.equipment_id === resource)
  if (exactMatch) {
    openProfile(exactMatch)
    return
  }

  if (!profileRows.value.length) {
    message.warning(`未找到设备 ${resource} 的刀具档案`)
  }
}

async function openStatDetail(card) {
  detailVisible.value = true
  detailLoading.value = true
  detailState.key = card.key
  detailState.title = card.title
  detailState.description = ''
  detailState.rows = []
  detailState.total = Number(card.value || 0)
  detailState.capped = false

  try {
    if (card.key === 'requirements') {
      activeTab.value = 'requirements'
      const { data } = await fetchToolingRequirements({ configured: 1, limit: 200 })
      detailState.description = '这里展示已填写刀具要求的工序配置，可直接进入编辑。'
      detailState.rows = data.rows || []
    } else if (card.key === 'exceptions' || card.key === 'openExceptions') {
      const { data } = await fetchExceptions()
      const allToolExceptions = (data.rows || []).filter((item) => ['tool_broken', 'tool_incompatible'].includes(item.type))
      detailState.description =
        card.key === 'exceptions'
          ? '这里展示所有刀具异常与不兼容预警记录。'
          : '这里展示当前待处理或处理中状态的刀具异常与不兼容预警。'
      detailState.rows =
        card.key === 'exceptions'
          ? allToolExceptions
          : allToolExceptions.filter((item) => ['open', 'processing'].includes(item.status))
    } else if (card.key === 'profiles' || card.key === 'temperature') {
      activeTab.value = 'profiles'
      const { data } = await fetchToolingProfiles({ limit: 200 })
      const rows = data.rows || []
      detailState.description =
        card.key === 'profiles'
          ? '这里展示已建立设备刀具适配档案的配置。'
          : '这里展示已建立温控档案的设备配置。'
      detailState.rows =
        card.key === 'profiles'
          ? rows.filter((item) => item.adaptation_id != null)
          : rows.filter((item) => item.temperature_id != null)
    } else if (card.key === 'setups') {
      activeTab.value = 'setups'
      const { data } = await fetchToolingSetups({ limit: 200 })
      detailState.description = '这里展示换刀执行记录，可直接开始、完成或取消。'
      detailState.rows = data.rows || []
    }

    detailState.capped = detailState.total > detailState.rows.length && detailState.rows.length >= 200
  } catch (error) {
    detailVisible.value = false
    message.error(`加载明细失败: ${error.response?.data?.error || error.message}`)
  } finally {
    detailLoading.value = false
  }
}

async function refreshDetailState() {
  if (!detailVisible.value || !detailState.key) return
  const latestCard = statCards.value.find((item) => item.key === detailState.key)
  await openStatDetail({
    key: detailState.key,
    title: detailState.title,
    value: latestCard?.value ?? detailState.total,
  })
}

async function loadOverview() {
  loading.overview = true
  try {
    const { data } = await fetchToolingOverview()
    overview.value = data || { kpis: {} }
  } catch (error) {
    message.error(`加载刀具总览失败: ${error.response?.data?.error || error.message}`)
  } finally {
    loading.overview = false
  }
}

async function loadRequirements() {
  loading.requirements = true
  try {
    const { data } = await fetchToolingRequirements({
      q: requirementKeyword.value || undefined,
      process_type: requirementProcess.value || undefined,
      configured: configuredOnly.value ? 1 : undefined,
      limit: 200,
    })
    requirementRows.value = data.rows || []
    requirementProcessTypes.value = data.process_types || []
  } catch (error) {
    message.error(`加载配刀规则失败: ${error.response?.data?.error || error.message}`)
  } finally {
    loading.requirements = false
  }
}

async function loadProfiles() {
  loading.profiles = true
  try {
    const { data } = await fetchToolingProfiles({
      q: profileKeyword.value || undefined,
      category: profileCategory.value || undefined,
      limit: 200,
    })
    profileRows.value = data.rows || []
    profileCategories.value = data.categories || []
  } catch (error) {
    message.error(`加载设备刀具档案失败: ${error.response?.data?.error || error.message}`)
  } finally {
    loading.profiles = false
  }
}

async function loadSetups() {
  loading.setups = true
  try {
    const { data } = await fetchToolingSetups({
      equipment_id: normalizeQueryValue(route.query.resource) || undefined,
      status: setupStatus.value || undefined,
      limit: 200,
    })
    setupRows.value = data.rows || []
    setupTypes.value = data.setup_types || []
  } catch (error) {
    message.error(`加载换刀执行失败: ${error.response?.data?.error || error.message}`)
  } finally {
    loading.setups = false
  }
}

async function loadLibrary() {
  loading.library = true
  try {
    const { data } = await fetchToolingLibrary({
      q: libraryKeyword.value || undefined,
      category: libraryCategory.value || undefined,
      tool_type: libraryToolType.value || undefined,
      status: libraryStatus.value || undefined,
      limit: 200,
    })
    libraryRows.value = data.rows || []
    libraryCategories.value = data.categories || []
    libraryToolTypes.value = data.tool_types || []
    libraryStatuses.value = data.statuses || []
  } catch (error) {
    message.error(`加载刀库失败: ${error.response?.data?.error || error.message}`)
  } finally {
    loading.library = false
  }
}

async function loadAll() {
  await Promise.all([loadOverview(), loadRequirements(), loadProfiles(), loadSetups(), loadLibrary()])
}

function openRequirement(record) {
  requirementForm.value = {
    name: record.name,
    process_type: record.process_type,
    item_id: record.item_id,
    setup_time: record.setup_time,
    tool_requirement: record.tool_requirement || '',
  }
  requirementVisible.value = true
}

async function saveRequirement() {
  if (!requirementForm.value.name) return
  savingRequirement.value = true
  try {
    await saveToolingRequirement(requirementForm.value)
    requirementVisible.value = false
    message.success('配刀规则已保存')
    await Promise.all([loadRequirements(), loadOverview()])
    await refreshDetailState()
  } catch (error) {
    message.error(`保存失败: ${error.response?.data?.error || error.message}`)
  } finally {
    savingRequirement.value = false
  }
}

function openProfile(record) {
  profileForm.value = {
    equipment_id: record.equipment_id,
    min_part_size: record.min_part_size,
    max_part_size: record.max_part_size,
    size_unit: record.size_unit || 'mm',
    is_compatible: record.is_compatible !== false,
    preheat_time: record.preheat_time,
    cooling_time: record.cooling_time,
    min_temperature: record.min_temperature,
    max_temperature: record.max_temperature,
    notes: record.notes || '',
  }
  profileVisible.value = true
}

async function saveProfile() {
  if (!profileForm.value.equipment_id) return
  savingProfile.value = true
  try {
    await saveToolingProfile(profileForm.value)
    profileVisible.value = false
    message.success('设备刀具档案已保存')
    await Promise.all([loadProfiles(), loadOverview()])
    await refreshDetailState()
  } catch (error) {
    message.error(`保存失败: ${error.response?.data?.error || error.message}`)
  } finally {
    savingProfile.value = false
  }
}

function openSetup() {
  const currentResource = normalizeQueryValue(route.query.resource)
  const defaultType = (setupTypes.value.find((item) => item.name === '换刀') || setupTypes.value[0] || {}).setup_type_id || null
  const currentProfile = profileRows.value.find((item) => item.equipment_id === currentResource)
  setupForm.value = {
    equipment_id: currentProfile?.is_compatible === false ? '' : currentResource || '',
    setup_type_id: defaultType,
    status: 'pending',
    operator: '',
    start_time: null,
    duration: null,
    notes: '',
  }
  if (currentResource && currentProfile?.is_compatible === false) {
    message.warning(`设备 ${currentResource} 当前标记为不兼容，不能新建换刀执行`)
  }
  setupVisible.value = true
}

function openExceptionAction(record, action) {
  const currentProgress = exceptionProgress(record)
  exceptionActionMode.value = action
  exceptionActionRecord.value = record || null
  exceptionActionForm.value = {
    handler: record?.handler || '',
    progress: action === 'process' ? (currentProgress > 0 ? currentProgress : 10) : currentProgress,
    resolution:
      cleanExceptionResolution(record?.resolution) ||
      (action === 'process' ? '已通知现场换刀并安排复检' : '已安排处理并持续跟进'),
  }
  exceptionActionVisible.value = true
}

async function submitExceptionAction() {
  if (!exceptionActionRecord.value?.id) {
    message.warning('未找到异常记录')
    return
  }

  const handler = exceptionActionForm.value.handler?.trim()
  const progress = normalizeExceptionProgress(exceptionActionForm.value.progress)
  const resolution = exceptionActionForm.value.resolution?.trim()
  if (!handler) {
    message.warning('请填写处理人')
    return
  }
  if (progress == null) {
    message.warning('请填写处理进度')
    return
  }
  if (!resolution) {
    message.warning(progress >= 100 ? '请填写处理结果' : exceptionActionMode.value === 'process' ? '请填写处理安排' : '请填写处理说明')
    return
  }

  savingExceptionAction.value = true
  try {
    const { data } = await updateException({
      id: exceptionActionRecord.value.id,
      action: exceptionActionMode.value,
      handler,
      progress,
      resolution,
    })
    exceptionActionVisible.value = false
    message.success(data?.status === 'closed' || progress >= 100 ? '刀具异常已处理完成' : `刀具异常进度已更新为 ${data?.progress ?? progress}%`)
    await loadOverview()
    await refreshDetailState()
  } catch (error) {
    message.error(`提交失败: ${error.response?.data?.error || error.message}`)
  } finally {
    savingExceptionAction.value = false
  }
}

async function saveSetup() {
  if (!setupForm.value.equipment_id || !setupForm.value.setup_type_id) {
    message.warning('请选择设备和换型类型')
    return
  }
  if (selectedSetupEquipmentProfile.value?.is_compatible === false) {
    message.warning(`设备 ${setupForm.value.equipment_id} 当前标记为不兼容，不能新建换刀执行`)
    return
  }
  savingSetup.value = true
  try {
    await saveToolingSetup(setupForm.value)
    setupVisible.value = false
    message.success('换刀执行已创建')
    await Promise.all([loadSetups(), loadOverview()])
    await refreshDetailState()
  } catch (error) {
    message.error(`创建失败: ${error.response?.data?.error || error.message}`)
  } finally {
    savingSetup.value = false
  }
}

async function runSetupAction(record, action) {
  try {
    await runToolingSetupAction({
      execution_id: record.execution_id,
      action,
      operator: record.operator || '',
    })
    message.success(`换刀执行已${action === 'start' ? '开始' : action === 'complete' ? '完成' : '取消'}`)
    await Promise.all([loadSetups(), loadOverview()])
    await refreshDetailState()
  } catch (error) {
    message.error(`操作失败: ${error.response?.data?.error || error.message}`)
  }
}

watch(activeTab, (value) => {
  replaceRouteQuery(router, route, { tab: value })
})

watch(
  () => route.query.tab,
  (value) => {
    const normalized = normalizeQueryValue(value)
    if (normalized && normalized !== activeTab.value) {
      activeTab.value = normalized
    }
  }
)

watch(
  () => route.query.resource,
  (value) => {
    const normalized = normalizeQueryValue(value)
    profileKeyword.value = normalized || ''
  },
  { immediate: true }
)

onMounted(loadAll)
</script>

<style lang="scss" scoped>
.tooling-page { animation: fadeIn 0.25s ease; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.toolbar-card, .stat-card, .summary-card, .tabs-card, .link-card { border-radius: 12px; }
.toolbar, .toolbar-left, .toolbar-right, .tab-toolbar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.toolbar { justify-content: space-between; }
.page-title { margin: 0; font-size: 20px; font-weight: 600; color: #141414; }
.page-subtitle { margin-top: 4px; color: #8c8c8c; font-size: 13px; }
.stat-row, .link-row, .summary-row { margin-top: 12px; }
.stat-card-clickable { cursor: pointer; transition: transform 0.2s ease, box-shadow 0.2s ease; }
.stat-card-clickable:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08); }
.stat-hint { margin-top: 8px; color: #8c8c8c; font-size: 12px; }
.info-alert, .tab-alert { margin-top: 12px; border-radius: 10px; }
.link-card { min-height: 92px; cursor: pointer; transition: transform 0.2s ease, box-shadow 0.2s ease; }
.link-card:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08); }
.link-card-title { font-size: 15px; font-weight: 600; color: #1f1f1f; }
.link-card-desc { margin-top: 8px; color: #8c8c8c; font-size: 12px; line-height: 1.5; }
.event-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 260px;
  overflow-y: auto;
  padding-right: 6px;
}
.event-list::-webkit-scrollbar { width: 8px; }
.event-list::-webkit-scrollbar-thumb { background: #bfbfbf; border-radius: 999px; }
.event-list::-webkit-scrollbar-track { background: transparent; }
.event-item { display: flex; justify-content: space-between; gap: 12px; padding: 12px; border-radius: 10px; background: #fafafa; }
.event-main { flex: 1; min-width: 0; }
.event-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.event-status { color: #8c8c8c; font-size: 12px; }
.event-desc { margin-top: 8px; color: #262626; line-height: 1.5; }
.event-progress { margin-top: 10px; }
.event-meta {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 8px;
  color: #8c8c8c;
  font-size: 12px;
}
.exception-action-alert { margin-bottom: 16px; }
.form-hint { color: #8c8c8c; font-size: 12px; line-height: 1.5; }
.tab-toolbar { margin-bottom: 12px; }
.switch-label { color: #595959; font-size: 13px; }
.ellipsis-text { display: inline-block; max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

@media (max-width: 960px) {
  .event-item { flex-direction: column; }
}
</style>


