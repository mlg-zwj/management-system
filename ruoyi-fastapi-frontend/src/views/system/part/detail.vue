<template>
  <div class="app-container" v-loading="loading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="page-title">零件详情 - {{ part.partNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button type="primary" @click="handleEdit">编辑</el-button>
      </template>
    </el-page-header>

    <el-row :gutter="20">
      <el-col :xs="24" :lg="18">
        <el-card class="mb20" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>基础信息</span>
              <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
            </div>
          </template>
          <el-form label-width="120px">
            <el-descriptions :column="3" border>
              <el-descriptions-item label="零件编号">
                <span>{{ part.partNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="零件名称">
                <span>{{ part.partName || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="关联模具">
                <span>{{ part.moldNo || part.moldId || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="零件类别">
                <span>{{ part.category || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="材质">
                <span>{{ part.material || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="重量(KG)">
                <span>{{ part.weight ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图号">
                <span>{{ part.drawingNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图纸版本">
                <span>{{ part.drawingVersion || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="工艺路线">
                <span>{{ displayProcessName || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="数量">
                <span>{{ part.quantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="完成数量">
                <span>{{ part.completedQuantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="长度(mm)">
                <span>{{ part.length ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="宽度(mm)">
                <span>{{ part.width ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="高度(mm)">
                <span>{{ part.height ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="尺寸规格">
                <span>{{ part.dimension || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="硬度要求">
                <span>{{ part.hardness || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="表面处理">
                <span>{{ part.surfaceTreatment || '-' }}</span>
              </el-descriptions-item>
            </el-descriptions>
          </el-form>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="6">
        <el-card class="mb20 info-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>零件进度</span>
            </div>
          </template>
          <div class="progress-container">
            <el-progress :percentage="completionProgress" :width="150" type="dashboard">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">完成进度</span>
              </template>
            </el-progress>

            <div class="status-summary">
              <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
            </div>

            <div class="progress-stats">
              <div class="stat-item">
                <span class="stat-label">计划数</span>
                <span class="stat-value">{{ part.quantity ?? 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">完成数</span>
                <span class="stat-value">{{ part.completedQuantity ?? 0 }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="tabs-section">
      <el-tabs v-model="activeTab" class="project-tabs">
        <el-tab-pane label="关联工序" name="operation">
          <div class="operation-panel">
            <div class="operation-panel__header">
              <div>
                <div class="operation-panel__title">工艺路线工序</div>
                <div class="operation-panel__subtitle">
                  当前工艺：
                  <span>{{ displayProcessName || '未绑定工艺路线' }}</span>
                </div>
              </div>
              <el-tag v-if="displayProcessName" type="success" effect="light">
                已关联 {{ operationList.length }} 道工序
              </el-tag>
            </div>

            <el-alert
              v-if="!currentProcessId"
              title="当前零件还没有绑定工艺路线，绑定后这里会自动展示对应工序。"
              type="info"
              :closable="false"
              class="operation-panel__alert"
            />

            <el-table v-else v-loading="operationLoading" :data="operationList" border stripe>
              <el-table-column align="center" label="顺序" width="68" prop="sequence" />
              <el-table-column
                align="center"
                label="工序编号"
                width="102"
                prop="operationNo"
                show-overflow-tooltip
                class-name="operation-code-column"
              />
              <el-table-column
                align="center"
                label="工序名称"
                width="96"
                prop="operationName"
                show-overflow-tooltip
                class-name="operation-name-column"
              />
              <el-table-column align="center" label="工时(小时)" width="100">
                <template #default="scope">
                  {{ formatHours(scope.row.hours) }}
                </template>
              </el-table-column>
              <el-table-column align="center" label="预留时间(小时)" width="126" class-name="reserve-hours-column">
                <template #default="scope">
                  {{ formatHours(scope.row.reserveHours) }}
                </template>
              </el-table-column>
              <el-table-column align="center" label="程序单要求" min-width="160">
                <template #default="scope">
                  <el-tag :type="getProgramRequirementTagType(scope.row)" effect="light">
                    {{ formatProgramRequirement(scope.row) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="需求校验" min-width="170">
                <template #default="scope">
                  <el-tag :type="getProgramValidationTagType(scope.row)" effect="light">
                    {{ getProgramValidationLabel(scope.row) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="状态" width="112">
                <template #default="scope">
                  <el-tag :type="getOperationStatusTagType(scope.row)" effect="light">
                    {{ getOperationStatusLabel(scope.row) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="工作中心/工位" min-width="150" prop="workstation" show-overflow-tooltip />
              <el-table-column align="center" label="是否委外" width="90">
                <template #default="scope">
                  <el-tag :type="Number(scope.row.isOutsourceable) === 1 ? 'warning' : 'info'" effect="light">
                    {{ Number(scope.row.isOutsourceable) === 1 ? '是' : '否' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="说明" min-width="160" prop="description" show-overflow-tooltip />
              <el-table-column align="center" fixed="right" label="操作" width="120">
                <template #default="scope">
                  <template v-if="Number(scope.row.requiresProgramSheet || 0) === 1">
                    <el-button link type="primary" @click="handleEditOperationRequirement(scope.row)">修改</el-button>
                    <el-button
                      link
                      type="danger"
                      :disabled="!getRequirementRowsForOperation(scope.row).length"
                      @click="handleDeleteOperationRequirement(scope.row)"
                    >
                      删除
                    </el-button>
                  </template>
                  <span v-else>-</span>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="currentProcessId && !operationLoading && !operationList.length" description="当前工艺路线暂无关联工序" />
          </div>
        </el-tab-pane>
        <el-tab-pane label="BOM清单" name="bom">
          <el-table :data="bomList" border stripe>
            <el-table-column align="center" label="物料名称" min-width="180" prop="materialName" show-overflow-tooltip />
            <el-table-column align="center" label="规格型号" min-width="180" prop="specification" show-overflow-tooltip />
            <el-table-column align="center" label="需求数量" min-width="90" prop="quantity" />
            <el-table-column align="center" label="单位" min-width="80" prop="unit" />
            <el-table-column align="center" label="库存数量" min-width="100" prop="stockQuantity" />
            <el-table-column align="center" label="缺料数量" min-width="100">
              <template #default="scope">
                <span :style="{ color: scope.row.shortageQuantity > 0 ? 'red' : 'green' }">
                  {{ scope.row.shortageQuantity }}
                </span>
              </template>
            </el-table-column>
            <el-table-column align="center" label="采购状态" min-width="110">
              <template #default="scope">
                <el-tag :type="scope.row.isPurchased === 1 ? 'success' : 'danger'">
                  {{ scope.row.isPurchased === 1 ? '已采购' : '未采购' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column align="center" label="预计到货" min-width="120">
              <template #default="scope">{{ formatDate(scope.row.expectedDate) }}</template>
            </el-table-column>
            <el-table-column align="center" fixed="right" label="操作" width="180">
              <template #default="scope">
                <el-tooltip content="详情" placement="top">
                  <el-button link type="primary" icon="View" @click.stop="handleBomDetail(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="编辑" placement="top">
                  <el-button link type="primary" icon="Edit" @click.stop="handleBomEdit(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="删除" placement="top">
                  <el-button link type="primary" icon="Delete" @click.stop="handleBomDelete(scope.row)"></el-button>
                </el-tooltip>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!bomList.length" description="暂无BOM数据" />
        </el-tab-pane>
      </el-tabs>
      <div class="tabs-actions">
        <el-button v-if="activeTab === 'bom'" class="tabs-action" link type="primary" :icon="Plus" @click="handleAddBom">
          新增物料
        </el-button>
        <el-button class="tabs-action" link type="primary" :icon="RefreshRight" @click="handleRefreshCurrentTab">
          刷新
        </el-button>
      </div>
    </div>

    <el-dialog v-model="partEditVisible" title="编辑零件" width="820px" append-to-body @closed="resetPartEditForm">
      <el-form ref="partEditRef" :model="partEditForm" :rules="partEditRules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="所属模具" prop="moldId">
              <el-select
                v-model="partEditForm.moldId"
                placeholder="请选择模具"
                style="width: 100%"
                filterable
                clearable
                @change="handlePartEditMoldChange"
              >
                <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具编号">
              <el-input :model-value="selectedEditMoldNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件编号" prop="partNo">
              <el-input v-model="partEditForm.partNo" placeholder="请输入零件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="partEditForm.partName" placeholder="请输入零件名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="类别" prop="category">
              <el-input v-model="partEditForm.category" placeholder="请输入类别" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="工艺路线" prop="processId">
              <el-select
                v-model="partEditForm.processId"
                placeholder="请选择工艺路线"
                style="width: 100%"
                filterable
                clearable
                @change="handlePartEditProcessChange"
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
              <el-select v-model="partEditForm.status" placeholder="请选择零件状态" style="width: 100%">
                <el-option label="待加工" value="pending" />
                <el-option label="加工中" value="machining" />
                <el-option label="缺程序单" value="missing_program" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="材料" prop="material">
              <el-input v-model="partEditForm.material" placeholder="请输入材料" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="partEditForm.weight" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="尺寸规格" prop="dimension">
              <el-input v-model="partEditForm.dimension" placeholder="请输入尺寸规格" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="partEditForm.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="partEditForm.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="partEditForm.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="硬度要求" prop="hardness">
              <el-input v-model="partEditForm.hardness" placeholder="请输入硬度要求" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="表面处理" prop="surfaceTreatment">
              <el-input v-model="partEditForm.surfaceTreatment" placeholder="请输入表面处理" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="长(mm)" prop="length">
              <el-input-number v-model="partEditForm.length" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="宽(mm)" prop="width">
              <el-input-number v-model="partEditForm.width" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="高(mm)" prop="height">
              <el-input-number v-model="partEditForm.height" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitPartEditForm">确 定</el-button>
          <el-button @click="partEditVisible = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="requirementDialogVisible" title="编辑程序单需求" width="560px" append-to-body @closed="resetRequirementForm">
      <el-form ref="requirementFormRef" :model="requirementForm" :rules="requirementRules" label-width="100px">
        <el-form-item label="所属工序">
          <el-input :model-value="requirementForm.operationLabel" disabled />
        </el-form-item>
        <el-form-item label="程序单类型">
          <el-input :model-value="requirementForm.requirementTypeLabel" disabled />
        </el-form-item>
        <el-form-item label="需求编码" prop="requirementCodes">
          <el-select
            v-model="requirementForm.requirementCodes"
            multiple
            collapse-tags
            collapse-tags-tooltip
            placeholder="请选择需求编码"
            style="width: 100%"
          >
            <el-option v-for="item in requirementCodeOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="requirementForm.remark"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="请输入备注"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="requirementDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="requirementSubmitting" @click="submitRequirementForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="bomDialogVisible" :title="bomDialogTitle" width="800px" append-to-body>
      <el-form ref="bomFormRef" :model="bomForm" :rules="bomRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="BOM编号" prop="bomNo">
              <el-input v-model="bomForm.bomNo" placeholder="请输入BOM编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关联模具" prop="moldId">
              <el-input :model-value="part.moldNo || part.mold_no || '无'" placeholder="模具编号" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="物料名称" prop="materialId">
              <el-select
                v-model="bomForm.materialId"
                placeholder="请选择物料"
                style="width: 100%"
                filterable
                clearable
                @change="handleMaterialChange"
              >
                <el-option
                  v-for="item in materialOptions"
                  :key="item.id"
                  :label="item.materialName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input v-model="bomForm.specification" placeholder="规格型号" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="bomForm.unit" placeholder="单位" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求数量" prop="quantity">
              <el-input-number v-model="bomForm.quantity" :precision="3" :min="0.001" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存数量" prop="stockQuantity">
              <el-input-number v-model="bomForm.stockQuantity" :precision="3" :min="0" style="width: 100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否已采购" prop="isPurchased">
              <el-radio-group v-model="bomForm.isPurchased">
                <el-radio :label="0">否</el-radio>
                <el-radio :label="1">是</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货" prop="expectedDate">
              <el-date-picker
                v-model="bomForm.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择预计到货日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="bomForm.remark" type="textarea" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="bomDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="bomSubmitting" @click="submitBomForm">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PartDetail">
import { Plus, RefreshRight, View, Edit, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { parseTime } from '@/utils/ruoyi'
import { addPartNcRequirement, delPartNcRequirement, getPart, listPartNcRequirements, updatePart } from '@/api/system/part'
import { listBom, addBom, updateBom, delBom, getBom } from '@/api/system/bom'
import { getProcessOperations, listProcess } from '@/api/system/process'
import { listMold } from '@/api/system/mold'
import { listMaterial } from '@/api/master/material'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const part = ref({})
const activeTab = ref('operation')
const bomList = ref([])
const operationList = ref([])
const ncRequirementList = ref([])
const materialOptions = ref([])
const operationLoading = ref(false)
const moldOptions = ref([])
const processOptions = ref([])
const partEditVisible = ref(false)
const partEditRef = ref()
const partEditForm = ref(newPartEditForm())
const requirementDialogVisible = ref(false)
const requirementSubmitting = ref(false)
const requirementFormRef = ref()
const requirementForm = ref(newRequirementForm())
const requirementCodeOptions = ['A', 'B', 'C', 'D', 'E', 'F']

const PART_STATUS_META = {
  pending: { label: '待加工', tagType: 'info' },
  machining: { label: '加工中', tagType: 'warning' },
  missing_program: { label: '缺程序单', tagType: 'danger' },
  completed: { label: '已完成', tagType: 'success' },
}

const bomDialogVisible = ref(false)
const bomDialogTitle = ref('新增BOM')
const bomSubmitting = ref(false)
const bomFormRef = ref()
const bomForm = ref(newBomForm())

const resolvedPartStatus = computed(() => {
  const rawStatus = part.value?.status || 'pending'
  if (rawStatus === 'missing_program') {
    return rawStatus
  }
  const requirementCount = num(part.value?.ncRequirementCount ?? part.value?.nc_requirement_count)
    ?? ((ncRequirementList.value || []).length > 0 ? (ncRequirementList.value || []).length : 0)
  if (requirementCount > 0) {
    return 'missing_program'
  }
  return rawStatus
})

const statusLabel = computed(() => {
  return PART_STATUS_META[resolvedPartStatus.value]?.label || resolvedPartStatus.value || '-'
})

const statusTagType = computed(() => {
  return PART_STATUS_META[resolvedPartStatus.value]?.tagType || 'info'
})

const completionProgress = computed(() => {
  const quantity = Number(part.value?.quantity ?? 0)
  const completedQuantity = Number(part.value?.completedQuantity ?? 0)
  if (quantity > 0) {
    return Math.max(0, Math.min(100, Math.round((completedQuantity / quantity) * 100)))
  }
  return 0
})

const currentProcessId = computed(() => {
  return part.value?.processId ?? part.value?.process_id ?? undefined
})

const displayProcessName = computed(() => {
  return normalizeProcessName(part.value?.processName ?? part.value?.process_name ?? part.value?.processRoute)
})

const bomRules = {
  bomNo: [{ required: true, message: 'BOM编号不能为空', trigger: 'blur' }],
  materialId: [{ required: true, message: '请选择物料', trigger: 'change' }],
  quantity: [{ required: true, message: '数量不能为空', trigger: 'blur' }],
}

const partEditRules = {
  moldId: [{ required: true, message: '请选择模具', trigger: 'change' }],
  partNo: [{ required: true, message: '请输入零件编号', trigger: 'blur' }],
  partName: [{ required: true, message: '请输入零件名称', trigger: 'blur' }],
}

const requirementRules = {
  requirementCodes: [{ required: true, message: '请选择需求编码', trigger: 'change' }],
}

const selectedEditMoldNo = computed(() => {
  const selectedMold = moldOptions.value.find((item) => String(item.id) === String(partEditForm.value.moldId))
  return selectedMold?.moldNo ?? selectedMold?.mold_no ?? partEditForm.value.moldNo ?? ''
})

function dataOf(response) {
  return response?.data ?? response ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function rowsOf(response) {
  return response?.rows ?? response?.data ?? []
}

function newPartEditForm() {
  return {
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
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

function newRequirementForm() {
  return {
    operationId: undefined,
    operationLabel: '',
    processId: undefined,
    requirementType: 'nc_program',
    requirementTypeLabel: 'NC程序单',
    requirementCodes: [],
    remark: '',
  }
}

function normalizePartForm(src = {}) {
  const rawProcessId = src.processId ?? src.process_id
  return {
    id: num(src.id),
    moldId: num(src.moldId ?? src.mold_id),
    moldNo: src.moldNo ?? src.mold_no,
    partNo: src.partNo ?? src.part_no,
    partName: src.partName ?? src.part_name,
    processId: rawProcessId !== undefined && rawProcessId !== null && rawProcessId !== '' ? String(rawProcessId) : undefined,
    processName: src.processName ?? src.process_name,
    category: src.category,
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    hardness: src.hardness,
    surfaceTreatment: src.surfaceTreatment ?? src.surface_treatment,
    length: num(src.length),
    width: num(src.width),
    height: num(src.height),
    quantity: num(src.quantity) ?? 1,
    status: src.status ?? 'pending',
  }
}

function moldOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no
  const moldNo = item?.moldNo ?? item?.mold_no
  const moldName = item?.moldName ?? item?.mold_name
  return [projectNo, moldNo, moldName].filter(Boolean).join(' / ') || `ID:${item?.id}`
}

async function loadMoldOptions() {
  const res = await listMold({ pageNum: 1, pageSize: 1000 })
  moldOptions.value = res?.rows ?? []
}

async function loadProcessOptions() {
  const res = await listProcess({ pageNum: 1, pageSize: 1000 })
  processOptions.value = res?.rows ?? []
}

function handlePartEditMoldChange(value) {
  partEditForm.value.moldId = num(value)
}

function handlePartEditProcessChange(value) {
  const selectedProcess = processOptions.value.find(item => String(item.id) === String(value))
  if (selectedProcess) {
    partEditForm.value.processId = String(selectedProcess.id)
    partEditForm.value.processName = selectedProcess.processName
  } else {
    partEditForm.value.processId = undefined
    partEditForm.value.processName = undefined
  }
}

function goBack() {
  router.back()
}

async function handleEdit() {
  if (!part.value?.id) return
  resetPartEditForm()
  await Promise.all([loadMoldOptions(), loadProcessOptions()])
  partEditForm.value = {
    ...newPartEditForm(),
    ...normalizePartForm(part.value),
  }
  partEditVisible.value = true
}

function resetPartEditForm() {
  partEditRef.value?.resetFields?.()
  partEditForm.value = newPartEditForm()
}

function resetRequirementForm() {
  requirementFormRef.value?.resetFields?.()
  requirementForm.value = newRequirementForm()
}

function submitPartEditForm() {
  partEditRef.value?.validate(async (valid) => {
    if (!valid) return
    await updatePart(partEditForm.value)
    ElMessage.success('修改成功')
    partEditVisible.value = false
    await getDetail()
  })
}

function formatDate(value) {
  if (!value) {
    return '-'
  }
  return parseTime(value, '{y}-{m}-{d}') || '-'
}

function formatHours(value) {
  if (value === undefined || value === null || value === '') {
    return '-'
  }
  return Number(value)
}

function getProgramSheetType(row = {}) {
  return row.programSheetType || row.program_sheet_type || 'nc_program'
}

function getProgramSheetLabel(row = {}) {
  const mapping = {
    nc_program: 'NC程序单',
    edm_program: '放电程序单',
    wire_program: '线切程序单',
    operation_sheet: '工序单',
  }
  return mapping[getProgramSheetType(row)] || '程序单'
}

function formatProgramRequirement(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return '不需要'
  }
  const label = getProgramSheetLabel(row)
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return label
  }
  const codes = getRequirementCodesForOperation(row)
  if (!codes.length) {
    return `${label}(待配置)`
  }
  return `${label}(${codes.join(',')})`
}

function getProgramRequirementTagType(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return 'info'
  }
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return 'danger'
  }
  const codes = getRequirementCodesForOperation(row)
  if (!codes.length) {
    return 'warning'
  }
  return 'danger'
}

function getRequirementRowsForOperation(row = {}) {
  const operationId = num(row.operationId ?? row.operation_id)
  if (operationId === undefined) {
    return []
  }
  return (ncRequirementList.value || []).filter((item) => num(item.operationId ?? item.operation_id) === operationId)
}

function getEditableRequirementRows(row = {}) {
  const requirementType = getProgramSheetType(row)
  return getRequirementRowsForOperation(row).filter(
    (item) => (item.requirementType ?? item.requirement_type) === requirementType
  )
}

function getRequirementCodesForOperation(row = {}) {
  return getEditableRequirementRows(row)
    .map((item) => item.requirementCode ?? item.requirement_code)
    .filter(Boolean)
}

function normalizeRequirementCodes(value) {
  const source = Array.isArray(value) ? value : [value]
  return Array.from(
    new Set(
      source
        .map((item) => String(item || '').trim().toUpperCase())
        .filter((item) => requirementCodeOptions.includes(item))
    )
  )
}

function getProgramValidationLabel(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return '不适用'
  }
  const label = getProgramSheetLabel(row)
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return `待上传${label}`
  }
  const codes = getRequirementCodesForOperation(row)
  if (!codes.length) {
    return '待配置需求'
  }
  return `缺${label}(${codes.join(',')})`
}

function getProgramValidationTagType(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return 'info'
  }
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return 'warning'
  }
  const codes = getRequirementCodesForOperation(row)
  if (!codes.length) {
    return 'warning'
  }
  return 'danger'
}

function resolveOperationStatus(row = {}) {
  const explicitStatus = row.status ?? row.operationStatus ?? row.operation_status
  if (explicitStatus !== undefined && explicitStatus !== null && explicitStatus !== '') {
    return explicitStatus
  }
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return 'pending'
  }
  return 'missing_program'
}

function getOperationStatusLabel(row = {}) {
  const finalStatus = resolveOperationStatus(row)
  return PART_STATUS_META[finalStatus]?.label || finalStatus || '-'
}

function getOperationStatusTagType(row = {}) {
  const finalStatus = resolveOperationStatus(row)
  return PART_STATUS_META[finalStatus]?.tagType || 'info'
}

function handleEditOperationRequirement(row) {
  const codes = getRequirementCodesForOperation(row)
  requirementForm.value = {
    operationId: num(row.operationId ?? row.operation_id),
    operationLabel: [row.operationNo ?? row.operation_no, row.operationName ?? row.operation_name].filter(Boolean).join(' / '),
    processId: num(currentProcessId.value),
    requirementType: getProgramSheetType(row),
    requirementTypeLabel: getProgramSheetLabel(row),
    requirementCodes: normalizeRequirementCodes(codes),
    remark: getEditableRequirementRows(row)[0]?.remark || '',
  }
  requirementDialogVisible.value = true
}

async function submitRequirementForm() {
  const valid = await requirementFormRef.value?.validate().catch(() => false)
  if (!valid) return
  const codes = normalizeRequirementCodes(requirementForm.value.requirementCodes)
  if (!codes.length) {
    ElMessage.warning('请至少选择一个需求编码')
    return
  }
  requirementSubmitting.value = true
  try {
    const operationId = num(requirementForm.value.operationId)
    const existedRows = getEditableRequirementRows({
      operationId,
      programSheetType: requirementForm.value.requirementType,
    })
    const existedIds = existedRows.map((item) => item.id).filter(Boolean)
    if (existedIds.length) {
      await delPartNcRequirement(existedIds.join(','))
    }
    for (const code of codes) {
      await addPartNcRequirement({
        partId: Number(route.params.partId),
        processId: num(requirementForm.value.processId),
        operationId,
        requirementType: requirementForm.value.requirementType,
        requirementCode: code,
        requiredFlag: 1,
        sourceType: 'manual',
        remark: requirementForm.value.remark || undefined,
      })
    }
    ElMessage.success('程序单需求已更新')
    requirementDialogVisible.value = false
    resetRequirementForm()
    await getNcRequirementList()
  } finally {
    requirementSubmitting.value = false
  }
}

function handleDeleteOperationRequirement(row) {
  const requirementRows = getEditableRequirementRows(row)
  if (!requirementRows.length) {
    ElMessage.info('当前工序暂无可删除的程序单需求')
    return
  }
  ElMessageBox.confirm('是否确认删除该工序下的程序单需求？', '提示', { type: 'warning' })
    .then(async () => {
      await delPartNcRequirement(requirementRows.map((item) => item.id).join(','))
      ElMessage.success('删除成功')
      await getNcRequirementList()
    })
    .catch(() => {})
}

function normalizeProcessName(value) {
  if (!value) return ''
  const text = String(value).trim()
  if (text.startsWith('报价导入工艺-')) {
    return text.replace(/^报价导入工艺-/, '')
  }
  if (text.startsWith('报价导入工艺')) {
    return text.replace(/^报价导入工艺/, '').replace(/^-/, '')
  }
  return text
}

function newBomForm() {
  return {
    id: undefined,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    materialId: undefined,
    materialName: undefined,
    specification: undefined,
    quantity: 1,
    unit: 'PCS',
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    remark: undefined,
  }
}

function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => item.id === materialId)
  if (selected) {
    bomForm.value.materialName = selected.materialName
    bomForm.value.specification = selected.specification
    bomForm.value.unit = selected.unit
    bomForm.value.stockQuantity = selected.stockQuantity || 0
  }
}

async function loadMaterialOptions() {
  const res = await listMaterial({ pageNum: 1, pageSize: 1000 })
  materialOptions.value = res?.rows ?? []
}

async function getDetail() {
  loading.value = true
  try {
    const response = await getPart(route.params.partId)
    part.value = dataOf(response)
    await Promise.all([getBomList(), getOperationList(), getNcRequirementList()])
  } finally {
    loading.value = false
  }
}

async function getBomList() {
  try {
    const response = await listBom({ partId: route.params.partId })
    bomList.value = rowsOf(response)
  } catch (error) {
    console.error('获取BOM列表失败:', error)
    bomList.value = []
  }
}

async function getOperationList() {
  const processId = currentProcessId.value
  if (!processId) {
    operationList.value = []
    return
  }
  operationLoading.value = true
  try {
    const response = await getProcessOperations(processId)
    operationList.value = rowsOf(response)
  } catch (error) {
    console.error('获取工序列表失败:', error)
    operationList.value = []
  } finally {
    operationLoading.value = false
  }
}

async function getNcRequirementList() {
  try {
    const response = await listPartNcRequirements(route.params.partId)
    ncRequirementList.value = rowsOf(response)
  } catch (error) {
    console.error('获取程序单需求列表失败:', error)
    ncRequirementList.value = []
  }
}

function handleRefreshCurrentTab() {
  if (activeTab.value === 'bom') {
    getBomList()
    return
  }
  if (activeTab.value === 'operation') {
    getOperationList()
    getNcRequirementList()
  }
}

async function handleAddBom() {
  await loadMaterialOptions()
  bomForm.value = newBomForm()
  bomForm.value.moldId = part.value.moldId
  bomForm.value.partId = Number(route.params.partId)
  bomDialogTitle.value = '新增BOM'
  bomDialogVisible.value = true
}

function handleBomDetail() {
  ElMessage.info('BOM详情功能待完善')
}

async function handleBomEdit(row) {
  await loadMaterialOptions()
  const response = await getBom(row.id)
  bomForm.value = {
    ...newBomForm(),
    ...dataOf(response),
    moldId: part.value.moldId,
    partId: Number(route.params.partId),
  }
  bomDialogTitle.value = '编辑BOM'
  bomDialogVisible.value = true
}

async function handleBomDelete(row) {
  ElMessageBox.confirm('是否确认删除该条BOM信息？', '提示', { type: 'warning' })
    .then(() => delBom(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getBomList()
    })
    .catch(() => {})
}

async function submitBomForm() {
  await bomFormRef.value?.validate(async valid => {
    if (!valid) return
    bomSubmitting.value = true
    try {
      const payload = {
        ...bomForm.value,
        moldId: part.value.moldId,
        partId: Number(route.params.partId),
      }
      const request = payload.id ? updateBom(payload) : addBom(payload)
      await request
      ElMessage.success('提交成功')
      bomDialogVisible.value = false
      await getBomList()
    } finally {
      bomSubmitting.value = false
    }
  })
}

onMounted(() => {
  getDetail()
})
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.tabs-section {
  position: relative;
}

.tabs-actions {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 40px;
  padding: 0 4px;
}

.tabs-action {
  height: 40px;
  padding: 0 4px;
}

.project-tabs :deep(.el-tabs__header) {
  padding-right: 220px;
}

.project-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}

.project-tabs :deep(.el-tabs__nav) {
  position: relative;
}

.project-tabs :deep(.el-tabs__nav)::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 2px;
  background-color: var(--el-border-color-lighter);
  z-index: 0;
}

.project-tabs :deep(.el-tabs__item) {
  position: relative;
  z-index: 1;
}

.operation-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.operation-panel__header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.operation-panel__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.operation-panel__subtitle {
  margin-top: 6px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.operation-panel__subtitle span {
  color: var(--el-text-color-primary);
}

.operation-panel__alert {
  margin-bottom: 4px;
}

.operation-panel :deep(.operation-code-column .cell),
.operation-panel :deep(.operation-name-column .cell) {
  padding-left: 6px;
  padding-right: 6px;
  font-size: 13px;
}

.operation-panel :deep(.reserve-hours-column .cell) {
  white-space: nowrap;
  padding-left: 8px;
  padding-right: 8px;
}

.el-row {
  display: flex;
  align-items: stretch;
}

.el-col {
  display: flex;
  flex-direction: column;
}

.el-card {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.el-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mb20 {
  margin-bottom: 20px;
}

.info-card {
  height: 100%;
}

.progress-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 240px;
  height: 100%;
}

.percentage-value {
  display: block;
  font-size: 24px;
  font-weight: 700;
}

.percentage-label {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.status-summary {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 20px;
}

.progress-stats {
  display: flex;
  justify-content: center;
  gap: 40px;
  margin-top: 20px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #409eff;
}

.el-descriptions :deep(.el-descriptions__label) {
  width: 120px !important;
}
</style>
