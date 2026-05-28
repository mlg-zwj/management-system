<template>
  <div class="app-container execution-page" v-loading="loading">
    <el-page-header class="execution-header" @back="goBack">
      <template #content>
        <span class="execution-title">工单执行详情</span>
      </template>
      <template #extra>
        <div class="execution-header__actions">
          <el-button @click="goBack">返回工单列表</el-button>
          <el-button type="primary" plain @click="exportElectronicOrder">导出电子工单</el-button>
          <el-button type="primary" @click="loadDetail">刷新</el-button>
        </div>
      </template>
    </el-page-header>

    <el-card shadow="never" class="summary-card">
      <div class="summary-card__top">
        <div class="summary-main">
          <div class="summary-title-row">
            <div class="summary-order-no">{{ workOrder.orderNo || '--' }}</div>
          </div>
          <div class="summary-meta">
            <span>项目 {{ workOrder.projectNo || '--' }}</span>
            <span>模具 {{ workOrder.moldNo || '--' }}</span>
            <span>零件 {{ workOrder.partNo || '--' }}</span>
            <span>{{ workOrder.partName || '--' }}</span>
          </div>
        </div>
        <div class="summary-top-right">
          <div class="action-row action-row--summary">
            <span class="action-row__label">快捷动作</span>
            <el-tooltip :content="actionState.startBlockReason || '执行开工'" placement="top">
              <span>
                <el-button class="quick-action-btn" :disabled="!actionState.canStart" @click="openReportDialog(1)">开工</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.finishBlockReason || '登记完工数量'" placement="top">
              <span>
                <el-button class="quick-action-btn" :disabled="!actionState.canFinish" @click="openReportDialog(3)">完工</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.qualityBlockReason || '录入质检结果'" placement="top">
              <span>
                <el-button class="quick-action-btn" :disabled="!actionState.canQuality" @click="openReportDialog(5)">质检</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.archiveBlockReason || '归档工单'" placement="top">
              <span>
                <el-button class="quick-action-btn" plain :disabled="!actionState.canArchive" @click="openArchiveDialog">归档</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.rescheduleBlockReason || '提交重排申请'" placement="top">
              <span>
                <el-button type="warning" plain :disabled="!actionState.canReschedule" @click="openRescheduleDialog">申请重排</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.repairBlockReason || '发起整修单'" placement="top">
              <span>
                <el-button type="danger" plain :disabled="!actionState.canCreateRepair" @click="openRepairDialog">发起整修</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
              <span>
                <el-button class="quick-action-btn" plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('issue')">领料</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
              <span>
                <el-button class="quick-action-btn" plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('return')">退料</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
              <span>
                <el-button class="quick-action-btn" plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('supplement')">补料</el-button>
              </span>
            </el-tooltip>
            <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
              <span>
                <el-button class="quick-action-btn" plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('loss')">损耗</el-button>
              </span>
            </el-tooltip>
          </div>
        </div>
      </div>
      <div class="summary-card__desc">{{ currentNode.description || '当前暂无可展示的节点说明。' }}</div>
      <div class="summary-grid">
        <div class="summary-pill">
          <span class="summary-pill__label">计划数量</span>
          <strong>{{ formatQuantity(workOrder.planQuantity) }}</strong>
        </div>
        <div class="summary-pill">
          <span class="summary-pill__label">完工数量</span>
          <strong>{{ formatQuantity(workOrder.completedQuantity) }}</strong>
        </div>
        <div class="summary-pill">
          <span class="summary-pill__label">合格数量</span>
          <strong>{{ formatQuantity(workOrder.qualifiedQuantity) }}</strong>
        </div>
        <div class="summary-pill">
          <span class="summary-pill__label">不合格数量</span>
          <strong>{{ formatQuantity(workOrder.unqualifiedQuantity) }}</strong>
        </div>
        <div class="summary-pill">
          <span class="summary-pill__label">归档状态</span>
          <strong>{{ actionState.canArchive ? '可归档' : '未归档' }}</strong>
        </div>
      </div>
    </el-card>

    <section class="node-overview">
      <div class="section-title node-overview__title">节点概览</div>
      <div class="overview-layout">
        <section class="overview-panel overview-panel--flow">
          <div class="overview-panel__head">
            <div>
              <div class="overview-panel__title">1. 主流程节点</div>
              <div class="overview-panel__sub">
                反映工单从下达到归档的业务推进状态，用于判断当前执行位置和下一步应处理事项。
              </div>
            </div>
            <el-tag class="overview-panel__tag" type="primary" effect="light">当前主线：{{ currentNode.label || '未定位' }}</el-tag>
          </div>
          <div class="flow-strip">
            <div class="flow-strip__line"></div>
            <div class="flow-strip__list">
              <article
                v-for="node in mainFlowNodes"
                :key="node.key"
                class="flow-node"
                :class="[`is-${node.stepState}`]"
              >
                <div class="flow-node__head">
                  <span class="flow-node__step">{{ node.step }}</span>
                  <span class="flow-node__state" :class="`is-${node.stepState}`">{{ node.badgeLabel }}</span>
                </div>
                <div class="flow-node__title-row">
                  <div class="flow-node__point"></div>
                  <div class="flow-node__title">{{ node.title }}</div>
                </div>
                <div class="flow-node__desc">{{ node.description }}</div>
              </article>
            </div>
          </div>
        </section>

        <div class="overview-lower">
          <section class="overview-panel">
            <div class="overview-panel__head">
              <div>
                <div class="overview-panel__title">2. 辅助物料动作</div>
                <div class="overview-panel__sub">
                  记录执行过程中发生的退料、补料、损耗等物料动作，用于追踪实际用料变化。
                </div>
              </div>
              <el-tag class="overview-panel__tag" type="success" effect="light">动作汇总</el-tag>
            </div>
            <div class="material-band__grid">
              <div v-for="item in materialActionCards" :key="item.key" class="material-chip">
                <div class="material-chip__top">
                  <span class="material-chip__name">{{ item.name }}</span>
                  <el-tag size="small" :type="item.tagType" effect="light">{{ item.tagText }}</el-tag>
                </div>
                <div class="material-chip__quantity">{{ item.quantity }}</div>
                <div class="material-chip__desc">{{ item.description }}</div>
              </div>
            </div>
          </section>

          <section class="overview-panel">
            <div class="overview-panel__head">
              <div>
                <div class="overview-panel__title">3. 异常 / 整修 / 重排</div>
                <div class="overview-panel__sub">
                  记录执行过程中需要转入异常处理的事项，包括整修处理和重排申请进度。
                </div>
              </div>
              <el-tag class="overview-panel__tag" type="danger" effect="light">异常分支</el-tag>
            </div>
            <div class="branch-stack">
              <article class="branch-card">
                <div class="branch-card__top">
                  <div class="branch-card__title">整修</div>
                  <el-tag size="small" :type="repairBranchTag.type" effect="light">{{ repairBranchTag.text }}</el-tag>
                </div>
                <div class="branch-card__desc">
                  用于处理加工异常、尺寸不符、返修返工等情况，整修完成后再决定继续生产或关闭问题。
                </div>
                <div class="branch-card__hint">{{ repairBranchHint }}</div>
              </article>
              <article class="branch-card">
                <div class="branch-card__top">
                  <div class="branch-card__title">重排</div>
                  <el-tag size="small" :type="rescheduleBranchTag.type" effect="light">{{ rescheduleBranchTag.text }}</el-tag>
                </div>
                <div class="branch-card__desc">
                  当前工单无法按原计划继续执行时，可提交重排申请，由排产重新分配后续生产安排。
                </div>
                <div class="branch-card__hint">{{ rescheduleBranchHint }}</div>
              </article>
            </div>
          </section>
        </div>
      </div>
    </section>

    <el-card shadow="never" class="history-card">
      <template #header>
        <div class="section-title">历史与追溯</div>
      </template>
      <el-tabs v-model="activeTab">
        <el-tab-pane label="物料预占" name="reservation">
          <el-table :data="materialReservations" size="small" border>
            <el-table-column label="物料编号" prop="materialNo" min-width="110" />
            <el-table-column label="物料名称" prop="materialName" min-width="140" show-overflow-tooltip />
            <el-table-column label="预占数量" prop="reservedQuantity" width="100" />
            <el-table-column label="释放数量" prop="releasedQuantity" width="100" />
            <el-table-column label="来源" min-width="110">
              <template #default="scope">{{ scope.row.allocationSourceLabel || '--' }}</template>
            </el-table-column>
            <el-table-column label="目标" min-width="150" show-overflow-tooltip>
              <template #default="scope">{{ scope.row.targetDisplayName || '--' }}</template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="scope">
                <el-tag :type="Number(scope.row.reservationStatus || 0) === 0 ? 'warning' : 'info'">
                  {{ Number(scope.row.reservationStatus || 0) === 0 ? '预占中' : '已释放' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="释放原因" prop="releaseReason" min-width="140" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="报工历史" name="report">
          <el-table :data="workReports" size="small" border>
            <el-table-column label="类型" width="90">
              <template #default="scope">
                <el-tag :type="workReportTypeTag(scope.row.reportType)">{{ workReportTypeLabel(scope.row.reportType) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="数量" prop="reportQuantity" width="90" />
            <el-table-column label="合格" prop="qualifiedQuantity" width="90" />
            <el-table-column label="不合格" prop="unqualifiedQuantity" width="90" />
            <el-table-column label="工时" prop="workHours" width="90" />
            <el-table-column label="报工人" prop="workerName" min-width="110" />
            <el-table-column label="开始时间" min-width="150">
              <template #default="scope">{{ formatDateTime(scope.row.startTime) }}</template>
            </el-table-column>
            <el-table-column label="结束时间" min-width="150">
              <template #default="scope">{{ formatDateTime(scope.row.endTime || scope.row.createdAt) }}</template>
            </el-table-column>
            <el-table-column label="备注" prop="remark" min-width="160" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="异常/重排" name="abnormal">
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="异常状态">{{ formatAbnormalStatus(workOrder.abnormalStatus) }}</el-descriptions-item>
            <el-descriptions-item label="重排状态">{{ formatRescheduleStatus(workOrder.rescheduleRequestStatus) }}</el-descriptions-item>
            <el-descriptions-item label="整修单号">{{ formatDisplayValue(workOrder.repairOrderNo) }}</el-descriptions-item>
            <el-descriptions-item label="重排申请时间">{{ formatDateTime(workOrder.rescheduleRequestTime) }}</el-descriptions-item>
            <el-descriptions-item label="重排处理时间">{{ formatDateTime(workOrder.rescheduleProcessedTime) }}</el-descriptions-item>
            <el-descriptions-item label="重排说明" :span="2">{{ formatDisplayValue(workOrder.rescheduleRequestReason || workOrder.rescheduleProcessedNote) }}</el-descriptions-item>
          </el-descriptions>
        </el-tab-pane>

        <el-tab-pane label="物料动作" name="materialAction">
          <el-table :data="materialActions" size="small" border>
            <el-table-column label="类型" width="90">
              <template #default="scope">
                <el-tag :type="materialActionTag(scope.row.actionType)">{{ scope.row.actionLabel || '--' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="正式单据" min-width="150">
              <template #default="scope">{{ scope.row.outboundNo || scope.row.inboundNo || '--' }}</template>
            </el-table-column>
            <el-table-column label="物料编号" prop="materialNo" min-width="110" />
            <el-table-column label="物料名称" prop="materialName" min-width="130" show-overflow-tooltip />
            <el-table-column label="批次" prop="batchNo" min-width="100" />
            <el-table-column label="数量" prop="quantity" width="90" />
            <el-table-column label="操作人" prop="createdByName" min-width="100" />
            <el-table-column label="时间" min-width="150">
              <template #default="scope">{{ formatDateTime(scope.row.createdAt) }}</template>
            </el-table-column>
            <el-table-column label="备注" prop="remark" min-width="160" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="归档" name="archive">
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="归档状态">{{ workOrder.archivedAt ? '已归档' : '未归档' }}</el-descriptions-item>
            <el-descriptions-item label="归档时间">{{ formatDateTime(workOrder.archivedAt) }}</el-descriptions-item>
            <el-descriptions-item label="归档人">{{ formatDisplayValue(workOrder.archivedByName) }}</el-descriptions-item>
            <el-descriptions-item label="归档说明" :span="2">{{ formatDisplayValue(workOrder.archiveReason) }}</el-descriptions-item>
          </el-descriptions>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="reportDialogOpen" :title="reportDialogTitle" width="560px" append-to-body>
      <el-form ref="reportFormRef" :model="reportForm" :rules="reportRules" label-width="110px">
        <el-form-item label="工单号">
          <el-input v-model="reportForm.orderNo" disabled />
        </el-form-item>
        <el-form-item label="零件">
          <el-input :model-value="`${reportForm.partNo || '--'} / ${reportForm.partName || '--'}`" disabled />
        </el-form-item>
        <el-form-item label="计划数量">
          <el-input :model-value="String(reportForm.planQuantity || 0)" disabled />
        </el-form-item>
        <el-form-item label="剩余待完工" v-if="currentReportType === 3">
          <el-input :model-value="String(reportForm.remainingQuantity || 0)" disabled />
        </el-form-item>
        <el-form-item label="待质检数量" v-if="currentReportType === 5">
          <el-input :model-value="String(reportForm.pendingInspectionQuantity || 0)" disabled />
        </el-form-item>
        <el-form-item label="本次数量" prop="reportQuantity" v-if="[3, 5].includes(currentReportType)">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :precision="3" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="currentReportType === 5">
          <el-input-number v-model="reportForm.qualifiedQuantity" :min="0" :precision="3" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="不合格数量" prop="unqualifiedQuantity" v-if="currentReportType === 5">
          <el-input-number v-model="reportForm.unqualifiedQuantity" :min="0" :precision="3" controls-position="right" style="width: 100%" />
        </el-form-item>
        <template v-if="currentReportType === 5 && Number(reportForm.qualifiedQuantity || 0) > 0">
          <el-divider content-position="left">成品入库</el-divider>
          <el-form-item label="成品仓库" prop="finishedInventoryWarehouseId">
            <el-select v-model="reportForm.finishedInventoryWarehouseId" placeholder="请选择成品库" filterable style="width: 100%">
              <el-option
                v-for="item in finishedWarehouseOptions"
                :key="item.id"
                :label="`${item.warehouseNo || ''} ${item.warehouseName || ''}`"
                :value="item.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="入库数量" prop="finishedInventoryQuantity">
            <el-input-number
              v-model="reportForm.finishedInventoryQuantity"
              :min="0.001"
              :max="Number(reportForm.qualifiedQuantity || 0)"
              :precision="3"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
        </template>
        <el-form-item label="工时">
          <el-input-number v-model="reportForm.workHours" :min="0" :precision="2" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="reportForm.remark" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reportDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="reportSubmitting" @click="submitReport">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="rescheduleDialogOpen" title="提交重排申请" width="560px" append-to-body>
      <el-form ref="rescheduleFormRef" :model="rescheduleForm" :rules="rescheduleRules" label-width="100px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="申请原因" prop="requestReason">
          <el-input v-model="rescheduleForm.requestReason" type="textarea" :rows="4" placeholder="请填写重排原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rescheduleDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="rescheduleSubmitting" @click="submitReschedule">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="materialActionDialogOpen" :title="materialActionDialogTitle" width="980px" append-to-body>
      <el-form ref="materialActionFormRef" :model="materialActionForm" :rules="materialActionRules" label-width="90px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="统一备注">
          <el-input v-model="materialActionForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <el-table :data="materialActionLines" size="small" border>
        <el-table-column label="物料编号" prop="materialNo" min-width="130" />
        <el-table-column label="物料名称" prop="materialName" min-width="150" show-overflow-tooltip />
        <el-table-column label="批次" prop="batchNo" min-width="140" />
        <el-table-column label="可操作数量" min-width="120">
          <template #default="scope">{{ formatQuantity(scope.row.availableQuantity) }}</template>
        </el-table-column>
        <el-table-column label="本次数量" min-width="150">
          <template #default="scope">
            <el-input-number v-model="scope.row.actionQuantity" :min="0" :max="Number(scope.row.availableQuantity || 0)" :precision="3" controls-position="right" style="width: 100%" />
          </template>
        </el-table-column>
        <el-table-column label="行备注" min-width="180">
          <template #default="scope">
            <el-input v-model="scope.row.remark" />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="materialActionDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="materialActionSubmitting" @click="submitMaterialAction">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="archiveDialogOpen" title="归档工单" width="520px" append-to-body>
      <el-form ref="archiveFormRef" :model="archiveForm" :rules="archiveRules" label-width="90px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="归档说明" prop="archiveReason">
          <el-input v-model="archiveForm.archiveReason" type="textarea" :rows="4" placeholder="请填写归档说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="archiveDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="archiveSubmitting" @click="submitArchive">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="WorkOrderExecution">
import { computed, getCurrentInstance, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import {
  archiveWorkOrder,
  getWorkOrderExecutionDetail,
  listScanFinishedWarehouses,
  submitRescheduleRequest,
  submitWorkOrderMaterialAction
} from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import { getMold } from '@/api/system/mold'

const route = useRoute()
const router = useRouter()
const { proxy } = getCurrentInstance()

const loading = ref(false)
const activeTab = ref('reservation')
const reportDialogOpen = ref(false)
const rescheduleDialogOpen = ref(false)
const materialActionDialogOpen = ref(false)
const archiveDialogOpen = ref(false)
const reportSubmitting = ref(false)
const rescheduleSubmitting = ref(false)
const materialActionSubmitting = ref(false)
const archiveSubmitting = ref(false)
const reportFormRef = ref()
const rescheduleFormRef = ref()
const materialActionFormRef = ref()
const archiveFormRef = ref()
const finishedWarehouseOptions = ref([])
const currentReportType = ref(1)
const currentMaterialActionType = ref('issue')

const executionDetail = ref({
  workOrder: {},
  currentNode: {},
  nodeSummary: [],
  materialReservationSummary: {},
  materialAllocationSummary: {},
  materialActions: [],
  materialActionSummary: {},
  workReports: [],
  actionState: {},
  deletePolicy: {},
})

const reportForm = reactive({
  orderId: undefined,
  orderNo: '',
  partNo: '',
  partName: '',
  planQuantity: 0,
  completedQuantity: 0,
  qualifiedQuantityDone: 0,
  unqualifiedQuantityDone: 0,
  remainingQuantity: 0,
  pendingInspectionQuantity: 0,
  reportType: 1,
  reportQuantity: 0,
  qualifiedQuantity: 0,
  unqualifiedQuantity: 0,
  finishedInventoryWarehouseId: undefined,
  finishedInventoryQuantity: 0,
  workHours: undefined,
  remark: '',
})

const rescheduleForm = reactive({
  requestReason: '',
})

const materialActionForm = reactive({
  remark: '',
})

const archiveForm = reactive({
  archiveReason: '',
})

const reportRules = {
  reportQuantity: [{ validator: validateReportQuantity, trigger: ['blur', 'change'] }],
  qualifiedQuantity: [{ validator: validateQualifiedQuantity, trigger: ['blur', 'change'] }],
  unqualifiedQuantity: [{ validator: validateUnqualifiedQuantity, trigger: ['blur', 'change'] }],
  finishedInventoryWarehouseId: [{ validator: validateFinishedInventoryWarehouse, trigger: ['change', 'blur'] }],
  finishedInventoryQuantity: [{ validator: validateFinishedInventoryQuantity, trigger: ['blur', 'change'] }],
}

const rescheduleRules = {
  requestReason: [{ required: true, message: '请填写重排原因', trigger: 'blur' }],
}

const materialActionRules = {}

const archiveRules = {
  archiveReason: [{ required: true, message: '请填写归档说明', trigger: 'blur' }],
}

const workOrder = computed(() => executionDetail.value.workOrder || {})
const currentNode = computed(() => executionDetail.value.currentNode || {})
const nodeSummary = computed(() => executionDetail.value.nodeSummary || [])
const reservationSummary = computed(() => executionDetail.value.materialReservationSummary || {})
const allocationSummary = computed(() => executionDetail.value.materialAllocationSummary || {})
const materialActions = computed(() => executionDetail.value.materialActions || [])
const materialActionSummary = computed(() => executionDetail.value.materialActionSummary || {})
const workReports = computed(() => executionDetail.value.workReports || [])
const actionState = computed(() => executionDetail.value.actionState || {})
const materialActionTotals = computed(() => materialActionSummary.value.totals || { issue: 0, return: 0, supplement: 0, loss: 0 })
const materialIssuedBalanceCount = computed(() => {
  const rows = Array.isArray(materialActionSummary.value.reservationBalances)
    ? materialActionSummary.value.reservationBalances
    : []
  return rows.filter((item) => Number(item?.issuedBalance || 0) > 0).length
})
const materialConsumedBalanceCount = computed(() => {
  const rows = Array.isArray(materialActionSummary.value.reservationBalances)
    ? materialActionSummary.value.reservationBalances
    : []
  return rows.filter((item) => Number(item?.lossQuantity || 0) > 0).length
})
const materialActionLines = ref([])
const nodeSummaryMap = computed(() => {
  const entries = Array.isArray(nodeSummary.value) ? nodeSummary.value : []
  return entries.reduce((map, item) => {
    map[item?.code] = item || {}
    return map
  }, {})
})
const mainFlowNodes = computed(() => {
  const map = nodeSummaryMap.value
  const activeReservationCount = Number(reservationSummary.value.activeCount || 0)
  const issueNode = map.issue || {}
  const startNode = map.start || {}
  const finishNode = map.finish || {}
  const qualityNode = map.quality || {}
  const archiveNode = map.archive || {}
  const normalizedCurrentLabel = String(currentNode.value?.label || '')
  const archiveBadge = workOrder.value.archivedAt ? '已归档' : '未归档'
  const issuedCount = Math.max(Number(allocationSummary.value.issuedCount || 0), materialIssuedBalanceCount.value)
  const consumedCount = Math.max(Number(allocationSummary.value.consumedCount || 0), materialConsumedBalanceCount.value)
  const currentKey = workOrder.value.archivedAt
    ? 'archive'
    : ['待处理重排', '异常处理中'].includes(normalizedCurrentLabel)
      ? 'start'
      : ({
          待预占: 'reservation',
          待领料: 'issue',
          待开工: 'start',
          进行中: 'start',
          待质检: 'quality',
          已完成待归档: 'archive',
          已归档: 'archive',
        }[normalizedCurrentLabel] || 'start')
  const flowItems = [
    {
      key: 'reservation',
      step: 'STEP 01',
      title: '下工单 / 预占',
      description: '工单下达后进入备料阶段，已预占的物料会锁定到当前工单，避免被其他需求占用。',
      done: activeReservationCount > 0 || Number(reservationSummary.value.totalCount || 0) > 0,
      current: currentKey === 'reservation',
      statusLabel: (map.reservation || {}).statusLabel || '',
      doneLabel: activeReservationCount > 0 ? '已预占' : '已下工单',
      currentLabel: (map.reservation || {}).statusLabel || '待预占',
      pendingLabel: '待预占',
    },
    {
      key: 'issue',
      step: 'STEP 02',
      title: '领料 / 出库',
      description: '领料出库后，工单进入可投产状态；未形成正式领料记录前，不应直接开工。',
      done: issuedCount > 0 || consumedCount > 0,
      current: currentKey === 'issue',
      statusLabel: issueNode.statusLabel || '',
      doneLabel: consumedCount > 0 ? '已消耗' : '已领料',
      currentLabel: issueNode.statusLabel || '待领料',
      pendingLabel: '待领料',
    },
    {
      key: 'start',
      step: 'STEP 03',
      title: '开工 / 进行中',
      description: '开工后表示现场已开始加工执行，可继续登记物料处理、异常上报、整修或报工。',
      done: Boolean(workOrder.value.actualStartTime),
      current: currentKey === 'start',
      statusLabel: startNode.statusLabel || '',
      doneLabel: '已开工',
      currentLabel: normalizedCurrentLabel === '进行中' ? '已开工' : (startNode.statusLabel || '未开工'),
      pendingLabel: '未开工',
    },
    {
      key: 'finish',
      step: 'STEP 04',
      title: '完工',
      description: '完工表示本次计划加工数量已经报完，但还需要等待质检确认结果后才能进入下一阶段。',
      done: Number(finishNode.historyCount || 0) > 0 || Number(workOrder.value.completedQuantity || 0) > 0,
      current: currentKey === 'finish',
      statusLabel: finishNode.statusLabel || '',
      doneLabel: '已完工',
      currentLabel: finishNode.statusLabel || '待完工',
      pendingLabel: '待完工',
    },
    {
      key: 'quality',
      step: 'STEP 05',
      title: '质检',
      description: '质检用于确认完工数量中的合格品和不合格品，结果会影响归档、整修或后续补做安排。',
      done: currentNode.value?.code === 'archive' || Number(qualityNode.historyCount || 0) > 0,
      current: currentKey === 'quality',
      statusLabel: qualityNode.statusLabel || '',
      doneLabel: '已质检',
      currentLabel: qualityNode.statusLabel || '待质检',
      pendingLabel: '待质检',
    },
    {
      key: 'archive',
      step: 'STEP 06',
      title: '归档',
      description: '归档表示本工单业务闭环完成，归档后执行数据冻结，不再继续记录普通生产动作。',
      done: Boolean(workOrder.value.archivedAt),
      current: currentKey === 'archive' && !workOrder.value.archivedAt,
      statusLabel: archiveNode.statusLabel || '',
      doneLabel: '已归档',
      currentLabel: archiveBadge,
      pendingLabel: '未归档',
    },
  ]
  return flowItems.map((item) => {
    const stepState = item.current ? 'current' : (item.done ? 'done' : 'pending')
    const badgeLabel = item.current ? item.currentLabel : (item.done ? item.doneLabel : item.pendingLabel)
    return {
      ...item,
      stepState,
      badgeLabel,
    }
  })
})
const materialActionCards = computed(() => ([
  {
    key: 'return',
    name: '退料',
    quantity: formatQuantity(materialActionTotals.value.return),
    tagText: materialActionTotals.value.return > 0 ? '已记录' : '未记录',
    tagType: materialActionTotals.value.return > 0 ? 'info' : 'info',
    description: '记录多领退回、剩余退回或异常中止后的退库数量。',
  },
  {
    key: 'supplement',
    name: '补料',
    quantity: formatQuantity(materialActionTotals.value.supplement),
    tagText: materialActionTotals.value.supplement > 0 ? '已记录' : '未记录',
    tagType: materialActionTotals.value.supplement > 0 ? 'primary' : 'info',
    description: '记录加工追加、设计变更、返工返修带来的追加领料数量。',
  },
  {
    key: 'loss',
    name: '损耗',
    quantity: formatQuantity(materialActionTotals.value.loss),
    tagText: materialActionTotals.value.loss > 0 ? '已记录' : '未记录',
    tagType: materialActionTotals.value.loss > 0 ? 'danger' : 'info',
    description: '记录生产过程中产生的非正常耗用、报废或超额消耗数量。',
  },
]))
const repairBranchTag = computed(() => {
  if (workOrder.value.repairOrderNo) return { text: '已有关联单', type: 'warning' }
  if (Number(workOrder.value.abnormalStatus || 0) === 1) return { text: '可优先处理', type: 'danger' }
  return { text: '按需触发', type: 'info' }
})
const repairBranchHint = computed(() => {
  if (workOrder.value.repairOrderNo) return `关联整修单：${workOrder.value.repairOrderNo}`
  if (Number(workOrder.value.abnormalStatus || 0) === 1) return '当前存在异常，可按需要发起整修处理'
  return '当前未发起整修'
})
const rescheduleBranchTag = computed(() => {
  const status = Number(workOrder.value.rescheduleRequestStatus || 0)
  if (status === 1) return { text: '待处理重排', type: 'danger' }
  if (status === 2) return { text: '已处理', type: 'warning' }
  return { text: '未触发', type: 'info' }
})
const rescheduleBranchHint = computed(() => {
  const status = Number(workOrder.value.rescheduleRequestStatus || 0)
  if (status === 1) return '重排申请已提交，等待排产处理'
  if (status === 2) return '重排申请已处理，请查看新的排产结果'
  return '当前未提交重排申请'
})
const materialReservations = computed(() => {
  const rows = Array.isArray(workOrder.value.materialReservations) ? workOrder.value.materialReservations : []
  return [...rows].sort((a, b) => {
    const statusDiff = Number(a?.reservationStatus ?? 0) - Number(b?.reservationStatus ?? 0)
    if (statusDiff !== 0) return statusDiff
    return new Date(b?.createdAt || 0).getTime() - new Date(a?.createdAt || 0).getTime()
  })
})
const reportDialogTitle = computed(() => {
  if (currentReportType.value === 1) return '工单开工'
  if (currentReportType.value === 3) return '工单完工'
  if (currentReportType.value === 5) return '工单质检'
  return '工单执行'
})
const materialActionDialogTitle = computed(() => {
  return ({
    issue: '登记领料',
    return: '登记退料',
    supplement: '登记补料',
    loss: '登记损耗',
  }[currentMaterialActionType.value] || '登记物料动作')
})

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function normalizeWorkOrder(source = {}) {
  return {
    ...source,
    id: num(source.id),
    orderNo: source.orderNo ?? source.order_no,
    projectNo: source.projectNo ?? source.project_no,
    moldId: num(source.moldId ?? source.mold_id),
    moldNo: source.moldNo ?? source.mold_no,
    moldName: source.moldName ?? source.mold_name,
    partId: num(source.partId ?? source.part_id),
    partNo: source.partNo ?? source.part_no,
    partName: source.partName ?? source.part_name,
    processName: source.processName ?? source.process_name,
    planQuantity: source.planQuantity ?? source.plan_quantity,
    completedQuantity: source.completedQuantity ?? source.completed_quantity,
    qualifiedQuantity: source.qualifiedQuantity ?? source.qualified_quantity,
    unqualifiedQuantity: source.unqualifiedQuantity ?? source.unqualified_quantity,
    status: num(source.status),
    abnormalStatus: num(source.abnormalStatus ?? source.abnormal_status),
    scheduleNo: source.scheduleNo ?? source.schedule_no,
    actualStartTime: source.actualStartTime ?? source.actual_start_time,
    actualEndTime: source.actualEndTime ?? source.actual_end_time,
    planStartTime: source.planStartTime ?? source.plan_start_time,
    planEndTime: source.planEndTime ?? source.plan_end_time,
    repairOrderNo: source.repairOrderNo ?? source.repair_order_no,
    rescheduleRequestStatus: num(source.rescheduleRequestStatus ?? source.reschedule_request_status),
    rescheduleRequestReason: source.rescheduleRequestReason ?? source.reschedule_request_reason,
    rescheduleRequestTime: source.rescheduleRequestTime ?? source.reschedule_request_time,
    rescheduleProcessedTime: source.rescheduleProcessedTime ?? source.reschedule_processed_time,
    rescheduleProcessedNote: source.rescheduleProcessedNote ?? source.reschedule_processed_note,
    archivedAt: source.archivedAt ?? source.archived_at,
    archivedBy: source.archivedBy ?? source.archived_by,
    archivedByName: source.archivedByName ?? source.archived_by_name,
    archiveReason: source.archiveReason ?? source.archive_reason,
    remark: source.remark,
    materialReservations: Array.isArray(source.materialReservations ?? source.material_reservations)
      ? (source.materialReservations ?? source.material_reservations)
      : [],
  }
}

function normalizeReport(source = {}) {
  return {
    ...source,
    id: num(source.id),
    orderId: num(source.orderId ?? source.order_id),
    reportType: num(source.reportType ?? source.report_type),
    reportQuantity: Number(source.reportQuantity ?? source.report_quantity ?? 0),
    qualifiedQuantity: Number(source.qualifiedQuantity ?? source.qualified_quantity ?? 0),
    unqualifiedQuantity: Number(source.unqualifiedQuantity ?? source.unqualified_quantity ?? 0),
    workHours: Number(source.workHours ?? source.work_hours ?? 0),
    startTime: source.startTime ?? source.start_time,
    endTime: source.endTime ?? source.end_time,
    createdAt: source.createdAt ?? source.created_at,
    workerName: source.workerName ?? source.worker_name,
  }
}

function workOrderStatusTag(status) {
  return ({ 0: 'info', 1: 'primary', 2: 'warning', 3: 'success', 4: 'danger', 5: 'warning' }[Number(status)] || 'info')
}

function nodeTag(type) {
  return ['success', 'warning', 'danger', 'info', 'primary'].includes(type) ? type : 'info'
}

function currentNodeTag(node = {}) {
  if (['待质检', '待领料', '待处理重排'].includes(node.label)) return 'warning'
  if (['异常处理中'].includes(node.label)) return 'danger'
  if (['已完成待归档'].includes(node.label)) return 'success'
  return 'primary'
}

function formatWorkOrderStatus(status) {
  return ({ 0: '待开工', 1: '进行中', 2: '暂停', 3: '已完成', 4: '已关闭', 5: '待质检' }[Number(status)] || '--')
}

function formatAbnormalStatus(status) {
  return ({ 0: '正常', 1: '异常处理中', 4: '申请重排' }[Number(status)] || '--')
}

function formatRescheduleStatus(status) {
  return ({ 0: '未申请', 1: '已申请', 2: '已处理' }[Number(status)] || '--')
}

function workReportTypeLabel(type) {
  return ({ 1: '开工', 2: '报工', 3: '完工', 4: '关闭', 5: '质检' }[Number(type)] || '--')
}

function workReportTypeTag(type) {
  return ({ 1: 'primary', 2: 'info', 3: 'warning', 4: 'danger', 5: 'success' }[Number(type)] || 'info')
}

function materialActionTag(type) {
  return ({ issue: 'warning', return: 'info', supplement: 'primary', loss: 'danger' }[String(type)] || 'info')
}

function formatDisplayValue(value) {
  return value === undefined || value === null || value === '' ? '--' : value
}

function formatDateTime(value) {
  return value ? parseTime(value) : '--'
}

function formatQuantity(value) {
  const next = Number(value || 0)
  return Number.isInteger(next) ? String(next) : next.toFixed(3).replace(/\.?0+$/, '')
}

function exportElectronicOrder() {
  const workOrderId = Number(route.params.workOrderId || workOrder.value.id || 0)
  if (!workOrderId) {
    ElMessage.warning('未获取到工单 ID')
    return
  }
  const orderNo = workOrder.value.orderNo || workOrderId
  const partNo = workOrder.value.partNo || 'part'
  proxy.download(
    `production/workOrder/${workOrderId}/electronic-order/export`,
    {},
    `生产派工单_${orderNo}_${partNo}_${parseTime(new Date(), '{y}{m}{d}{h}{i}')}.xlsx`
  )
}

function resetReportForm() {
  reportForm.orderId = undefined
  reportForm.orderNo = ''
  reportForm.partNo = ''
  reportForm.partName = ''
  reportForm.planQuantity = 0
  reportForm.completedQuantity = 0
  reportForm.qualifiedQuantityDone = 0
  reportForm.unqualifiedQuantityDone = 0
  reportForm.remainingQuantity = 0
  reportForm.pendingInspectionQuantity = 0
  reportForm.reportType = 1
  reportForm.reportQuantity = 0
  reportForm.qualifiedQuantity = 0
  reportForm.unqualifiedQuantity = 0
  reportForm.finishedInventoryWarehouseId = undefined
  reportForm.finishedInventoryQuantity = 0
  reportForm.workHours = undefined
  reportForm.remark = ''
}

function fillReportForm() {
  resetReportForm()
  reportForm.orderId = workOrder.value.id
  reportForm.orderNo = workOrder.value.orderNo || ''
  reportForm.partNo = workOrder.value.partNo || ''
  reportForm.partName = workOrder.value.partName || ''
  reportForm.planQuantity = Number(workOrder.value.planQuantity || 0)
  reportForm.completedQuantity = Number(workOrder.value.completedQuantity || 0)
  reportForm.qualifiedQuantityDone = Number(workOrder.value.qualifiedQuantity || 0)
  reportForm.unqualifiedQuantityDone = Number(workOrder.value.unqualifiedQuantity || 0)
  reportForm.remainingQuantity = Math.max(reportForm.planQuantity - reportForm.completedQuantity, 0)
  reportForm.pendingInspectionQuantity = Math.max(
    reportForm.completedQuantity - reportForm.qualifiedQuantityDone - reportForm.unqualifiedQuantityDone,
    0
  )
  if (currentReportType.value === 3) {
    reportForm.reportQuantity = reportForm.remainingQuantity
  } else if (currentReportType.value === 5) {
    reportForm.reportQuantity = reportForm.pendingInspectionQuantity
    reportForm.qualifiedQuantity = reportForm.pendingInspectionQuantity
    reportForm.finishedInventoryQuantity = reportForm.pendingInspectionQuantity
  }
}

function validateReportQuantity(rule, value, callback) {
  if (![3, 5].includes(currentReportType.value)) {
    callback()
    return
  }
  const reportQuantity = Number(value || 0)
  const limitQuantity = currentReportType.value === 5
    ? Number(reportForm.pendingInspectionQuantity || 0)
    : Number(reportForm.remainingQuantity || 0)
  if (value === undefined || value === null || value === '') {
    callback(new Error('本次数量不能为空'))
    return
  }
  if (reportQuantity < 0) {
    callback(new Error('本次数量不能小于 0'))
    return
  }
  if (reportQuantity > limitQuantity) {
    callback(new Error(`本次数量不能大于 ${limitQuantity}`))
    return
  }
  if (currentReportType.value === 5 && reportQuantity !== limitQuantity) {
    callback(new Error(`质检数量必须等于待质检数量 ${limitQuantity}`))
    return
  }
  callback()
}

function validateQualifiedQuantity(rule, value, callback) {
  if (currentReportType.value !== 5) {
    callback()
    return
  }
  const qualifiedQuantity = Number(value ?? 0)
  const unqualifiedQuantity = Number(reportForm.unqualifiedQuantity ?? 0)
  const reportQuantity = Number(reportForm.reportQuantity || 0)
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error('合格数量与不合格数量之和必须等于本次数量'))
    return
  }
  callback()
}

function validateUnqualifiedQuantity(rule, value, callback) {
  if (currentReportType.value !== 5) {
    callback()
    return
  }
  const qualifiedQuantity = Number(reportForm.qualifiedQuantity ?? 0)
  const unqualifiedQuantity = Number(value ?? 0)
  const reportQuantity = Number(reportForm.reportQuantity || 0)
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error('合格数量与不合格数量之和必须等于本次数量'))
    return
  }
  callback()
}

function validateFinishedInventoryWarehouse(rule, value, callback) {
  if (currentReportType.value === 5 && Number(reportForm.qualifiedQuantity || 0) > 0 && !value) {
    callback(new Error('请选择成品入库仓库'))
    return
  }
  callback()
}

function validateFinishedInventoryQuantity(rule, value, callback) {
  if (currentReportType.value !== 5 || Number(reportForm.qualifiedQuantity || 0) <= 0) {
    callback()
    return
  }
  const quantity = Number(value || 0)
  const qualifiedQuantity = Number(reportForm.qualifiedQuantity || 0)
  if (quantity <= 0) {
    callback(new Error('成品入库数量必须大于0'))
    return
  }
  if (quantity > qualifiedQuantity) {
    callback(new Error(`成品入库数量不能大于合格数量（${qualifiedQuantity}）`))
    return
  }
  callback()
}

async function loadFinishedWarehouseOptions() {
  const response = await listScanFinishedWarehouses()
  const rows = dataOf(response)
  finishedWarehouseOptions.value = Array.isArray(rows) ? rows : []
  if (!reportForm.finishedInventoryWarehouseId && finishedWarehouseOptions.value.length === 1) {
    reportForm.finishedInventoryWarehouseId = finishedWarehouseOptions.value[0].id
  }
}

async function loadDetail() {
  const workOrderId = Number(route.params.workOrderId || 0)
  if (!workOrderId) {
    ElMessage.warning('未获取到工单 ID')
    return
  }
  loading.value = true
  try {
    const response = await getWorkOrderExecutionDetail(workOrderId)
    const payload = dataOf(response) || {}
    executionDetail.value = {
      workOrder: normalizeWorkOrder(payload.workOrder || {}),
      currentNode: payload.currentNode || {},
      nodeSummary: Array.isArray(payload.nodeSummary) ? payload.nodeSummary : [],
      materialReservationSummary: payload.materialReservationSummary || {},
      materialAllocationSummary: payload.materialAllocationSummary || {},
      materialActions: Array.isArray(payload.materialActions) ? payload.materialActions : [],
      materialActionSummary: payload.materialActionSummary || {},
      workReports: Array.isArray(payload.workReports) ? payload.workReports.map((item) => normalizeReport(item)) : [],
      actionState: payload.actionState || {},
      deletePolicy: payload.deletePolicy || {},
    }
  } catch (error) {
    ElMessage.error(error?.message || '加载工单执行详情失败')
  } finally {
    loading.value = false
  }
}

async function openReportDialog(reportType) {
  currentReportType.value = Number(reportType)
  fillReportForm()
  if (currentReportType.value === 5) {
    await loadFinishedWarehouseOptions()
  }
  reportDialogOpen.value = true
}

function openRescheduleDialog() {
  rescheduleForm.requestReason = ''
  rescheduleDialogOpen.value = true
}

function openMaterialActionDialog(actionType) {
  currentMaterialActionType.value = String(actionType)
  materialActionForm.remark = ''
  const balanceMap = new Map(
    (materialActionSummary.value.reservationBalances || []).map((item) => [Number(item.reservationId), item])
  )
  materialActionLines.value = materialReservations.value
    .map((item) => {
      const balance = balanceMap.get(Number(item.id)) || {}
      const availableQuantity = ['issue', 'supplement'].includes(currentMaterialActionType.value)
        ? Number(balance.issueCapacity ?? 0)
        : Number(balance.issuedBalance ?? 0)
      return {
        reservationId: Number(item.id),
        materialNo: item.materialNo,
        materialName: item.materialName,
        batchNo: item.batchNo,
        availableQuantity,
        actionQuantity: 0,
        remark: '',
      }
    })
    .filter((item) => item.availableQuantity > 0)
  if (!materialActionLines.value.length) {
    ElMessage.warning('当前没有可执行的物料记录')
    return
  }
  materialActionDialogOpen.value = true
}

function openArchiveDialog() {
  archiveForm.archiveReason = ''
  archiveDialogOpen.value = true
}

async function openRepairDialog() {
  const moldId = num(workOrder.value.moldId)
  const partId = num(workOrder.value.partId)
  if (!moldId || !partId) {
    ElMessage.warning('当前工单缺少模具或零件信息，无法发起整修')
    return
  }
  let projectId
  try {
    const moldDetail = dataOf(await getMold(moldId))
    projectId = num(moldDetail.projectId ?? moldDetail.project_id)
  } catch {
    ElMessage.warning('读取模具信息失败，暂时无法发起整修')
    return
  }
  if (!projectId) {
    ElMessage.warning('当前工单关联模具未绑定项目，无法发起整修')
    return
  }
  await router.push({
    path: '/abnormal/repair',
    query: {
      create: '1',
      t: Date.now(),
      targetLevel: '3',
      sourceType: 'work_order',
      sourceId: String(workOrder.value.id),
      projectId: String(projectId),
      moldId: String(moldId),
      partId: String(partId),
      abnormalStage: '3',
      abnormalDesc: workOrder.value.orderNo ? `由工单 ${workOrder.value.orderNo} 发起的零件级整修单` : '由工单执行详情页发起的零件级整修单',
      priority: '1',
      repairLevel: '1',
    },
  })
}

function submitReport() {
  reportFormRef.value.validate(async (valid) => {
    if (!valid) return
    reportSubmitting.value = true
    try {
      await addWorkReport({
        orderId: reportForm.orderId,
        orderNo: reportForm.orderNo,
        reportType: currentReportType.value,
        reportQuantity: Number(reportForm.reportQuantity || 0),
        qualifiedQuantity: Number(reportForm.qualifiedQuantity || 0),
        unqualifiedQuantity: Number(reportForm.unqualifiedQuantity || 0),
        finishedInventoryWarehouseId: currentReportType.value === 5 && Number(reportForm.qualifiedQuantity || 0) > 0
          ? reportForm.finishedInventoryWarehouseId
          : undefined,
        finishedInventoryQuantity: currentReportType.value === 5 && Number(reportForm.qualifiedQuantity || 0) > 0
          ? Number(reportForm.finishedInventoryQuantity || reportForm.qualifiedQuantity || 0)
          : undefined,
        workHours: Number(reportForm.workHours || 0),
        remark: reportForm.remark || undefined,
      })
      ElMessage.success('执行成功')
      reportDialogOpen.value = false
      await loadDetail()
    } finally {
      reportSubmitting.value = false
    }
  })
}

function submitReschedule() {
  rescheduleFormRef.value.validate(async (valid) => {
    if (!valid) return
    rescheduleSubmitting.value = true
    try {
      await submitRescheduleRequest({
        orderId: workOrder.value.id,
        requestReason: rescheduleForm.requestReason,
      })
      ElMessage.success('重排申请已提交')
      rescheduleDialogOpen.value = false
      await loadDetail()
    } finally {
      rescheduleSubmitting.value = false
    }
  })
}

async function submitMaterialAction() {
  const items = materialActionLines.value
    .filter((item) => Number(item.actionQuantity || 0) > 0)
    .map((item) => ({
      reservationId: item.reservationId,
      quantity: Number(Number(item.actionQuantity || 0).toFixed(3)),
      remark: item.remark || undefined,
    }))
  if (!items.length) {
    ElMessage.warning('请至少填写一条物料动作数量')
    return
  }
  materialActionSubmitting.value = true
  try {
    await submitWorkOrderMaterialAction({
      orderId: workOrder.value.id,
      actionType: currentMaterialActionType.value,
      remark: materialActionForm.remark || undefined,
      items,
    })
    ElMessage.success('物料动作登记成功')
    materialActionDialogOpen.value = false
    await loadDetail()
  } finally {
    materialActionSubmitting.value = false
  }
}

function submitArchive() {
  archiveFormRef.value.validate(async (valid) => {
    if (!valid) return
    archiveSubmitting.value = true
    try {
      await archiveWorkOrder({
        orderId: workOrder.value.id,
        archiveReason: archiveForm.archiveReason,
      })
      ElMessage.success('工单已归档')
      archiveDialogOpen.value = false
      await loadDetail()
    } finally {
      archiveSubmitting.value = false
    }
  })
}

function goBack() {
  router.push('/production/workOrder')
}

loadDetail()
</script>

<style scoped>
.execution-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.execution-header {
  margin-bottom: 4px;
}

.execution-title {
  font-size: 22px;
  font-weight: 700;
}

.execution-header__actions {
  display: flex;
  gap: 10px;
}

.summary-card,
.detail-card,
.history-card {
  border-radius: 14px;
}

.summary-card__top {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.summary-main {
  flex: 1 1 auto;
  min-width: 0;
}

.summary-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
}

.summary-top-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
  max-width: 60%;
}

.summary-order-no {
  font-size: 24px;
  font-weight: 700;
  color: #102a43;
}

.summary-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 6px;
  color: #52606d;
  font-size: 13px;
}

.summary-status {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.summary-card__desc {
  margin-top: 10px;
  color: #52606d;
  font-size: 14px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
  margin-top: 10px;
}

.summary-pill {
  padding: 8px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  background: #fafcff;
  min-height: 64px;
}

.summary-pill__label {
  display: block;
  font-size: 12px;
  color: #667085;
  margin-bottom: 2px;
}

.summary-pill strong {
  display: block;
  color: #111827;
  font-size: 15px;
  line-height: 1.15;
}

.summary-pill__foot {
  margin-top: 4px;
  color: #98a2b3;
  font-size: 11px;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.section-title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.node-overview {
  display: grid;
  gap: 12px;
}

.node-overview__title {
  padding: 0 2px;
}

.action-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.action-row--summary {
  justify-content: flex-end;
  align-items: center;
}

.action-row__label {
  color: #667085;
  font-size: 12px;
  font-weight: 700;
  margin-right: 2px;
}

:deep(.quick-action-btn.el-button) {
  color: #2457c5;
  border-color: #cfe0ff;
  background: #eaf2ff;
}

:deep(.quick-action-btn.el-button:hover),
:deep(.quick-action-btn.el-button:focus) {
  color: #1f4db2;
  border-color: #b9d1fb;
  background: #dceaff;
}

:deep(.quick-action-btn.el-button.is-plain) {
  color: #2457c5;
  border-color: #cfe0ff;
  background: #f4f8ff;
}

:deep(.quick-action-btn.el-button.is-disabled),
:deep(.quick-action-btn.el-button.is-disabled:hover),
:deep(.quick-action-btn.el-button.is-disabled:focus) {
  color: #9db0d3;
  border-color: #e3ebf8;
  background: #f7faff;
}

.material-action-summary {
  margin-bottom: 12px;
}

.overview-layout {
  display: grid;
  gap: 16px;
}

.overview-lower {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
}

.overview-panel {
  border: 1px solid #dbe5f3;
  border-radius: 22px;
  background: #ffffff;
  padding: 18px;
  height: 100%;
}

.overview-panel--flow {
  background: #ffffff;
}

.overview-panel__head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 14px;
  margin-bottom: 10px;
}

.overview-panel__title {
  font-size: 18px;
  font-weight: 700;
  color: #10233f;
}

.overview-panel__sub {
  margin-top: 4px;
  color: #5b6b86;
  font-size: 13px;
  line-height: 1.6;
}

.overview-panel__tag {
  flex-shrink: 0;
}

.flow-strip {
  position: relative;
}

.flow-strip__line {
  position: absolute;
  left: 40px;
  right: 40px;
  top: 67px;
  height: 3px;
  border-radius: 999px;
  background: linear-gradient(90deg, #d9e4f5 0%, #cbdaf1 45%, #b7c9e8 100%);
}

.flow-strip__list {
  position: relative;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(200px, 1fr);
  gap: 14px;
  overflow-x: auto;
  padding-bottom: 6px;
  scrollbar-width: thin;
  align-items: stretch;
}

.flow-node {
  position: relative;
  min-height: 164px;
  border: 1px solid #d8e2f1;
  border-radius: 20px;
  background: #ffffff;
  padding: 10px 16px 6px;
  height: 100%;
}

.flow-node__head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.flow-node__step {
  color: #6f7f96;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.flow-node__state {
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  background: #f8fafc;
  color: #6f7f96;
}

.flow-node__state.is-done {
  background: #1f57d6;
  color: #ffffff;
}

.flow-node__state.is-current {
  background: #dceaff;
  color: #1f57d6;
}

.flow-node__state.is-pending {
  background: #f8fafc;
  color: #94a3b8;
}

.flow-node__point {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 3px solid #d0d9e8;
  background: #fff;
  position: relative;
  z-index: 2;
  flex: 0 0 18px;
}

.flow-node.is-done .flow-node__point {
  border-color: #1f57d6;
  background: #1f57d6;
  box-shadow: 0 0 0 4px rgba(31, 87, 214, 0.12);
}

.flow-node.is-current .flow-node__point {
  border-color: #5d8ff0;
  box-shadow: 0 0 0 5px rgba(93, 143, 240, 0.14);
}

.flow-node__title-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 6px;
}

.flow-node__title {
  font-size: 18px;
  font-weight: 700;
  color: #10233f;
}

.flow-node__desc {
  color: #5b6b86;
  font-size: 13px;
  line-height: 1.75;
  min-height: 0;
  margin-bottom: 0;
}

.material-band__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 4px;
}

.material-chip {
  border: 1px solid #dbe5f3;
  border-radius: 16px;
  background: #ffffff;
  padding: 12px;
}

.material-chip__top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.material-chip__name {
  font-size: 18px;
  font-weight: 700;
  color: #10233f;
  line-height: 1.2;
}

.material-chip__quantity {
  margin-top: 8px;
  font-size: 24px;
  line-height: 1;
  font-weight: 700;
  color: #1f2937;
}

.material-chip__desc {
  margin-top: 8px;
  color: #5b6b86;
  font-size: 13px;
  line-height: 1.75;
}

.material-band__foot {
  margin-top: 10px;
  color: #6f7f96;
  font-size: 12px;
  line-height: 1.6;
}

.branch-stack {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  align-content: start;
}

.branch-card {
  border: 1px solid #dbe5f3;
  border-radius: 18px;
  background: #ffffff;
  padding: 14px 16px;
}

.branch-card__top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.branch-card__title {
  font-size: 18px;
  font-weight: 700;
  color: #10233f;
  line-height: 1.2;
}

.branch-card__desc {
  margin-top: 8px;
  color: #5b6b86;
  font-size: 13px;
  line-height: 1.75;
}

.branch-card__hint {
  margin-top: 10px;
  color: #2457c5;
  font-size: 13px;
  line-height: 1.75;
  font-weight: 600;
}

@media (max-width: 992px) {
  .summary-card__top {
    flex-direction: column;
  }

  .summary-title-row {
    align-items: flex-start;
  }

  .summary-top-right {
    flex-direction: column;
    align-items: flex-start;
    max-width: 100%;
  }

  .action-row--summary {
    justify-content: flex-start;
  }

  .overview-lower {
    grid-template-columns: 1fr;
  }

  .overview-panel__head {
    flex-direction: column;
  }

  .material-band__grid {
    grid-template-columns: 1fr;
  }

  .branch-stack {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .overview-panel {
    padding: 16px;
    border-radius: 18px;
  }

  .flow-strip__line {
    left: 26px;
    right: 26px;
    top: 63px;
  }

  .flow-strip__list {
    grid-auto-columns: minmax(240px, 1fr);
  }
}
</style>
