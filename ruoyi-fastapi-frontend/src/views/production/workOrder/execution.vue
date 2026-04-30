<template>
  <div class="app-container execution-page" v-loading="loading">
    <el-page-header class="execution-header" @back="goBack">
      <template #content>
        <span class="execution-title">工单执行详情</span>
      </template>
      <template #extra>
        <div class="execution-header__actions">
          <el-button @click="goBack">返回工单列表</el-button>
          <el-button type="primary" @click="loadDetail">刷新</el-button>
        </div>
      </template>
    </el-page-header>

    <el-card shadow="never" class="summary-card">
      <div class="summary-card__top">
        <div>
          <div class="summary-order-no">{{ workOrder.orderNo || '--' }}</div>
          <div class="summary-meta">
            <span>项目 {{ workOrder.projectNo || '--' }}</span>
            <span>模具 {{ workOrder.moldNo || '--' }}</span>
            <span>零件 {{ workOrder.partNo || '--' }}</span>
            <span>{{ workOrder.partName || '--' }}</span>
          </div>
        </div>
        <div class="summary-status">
          <el-tag :type="workOrderStatusTag(workOrder.status)">{{ formatWorkOrderStatus(workOrder.status) }}</el-tag>
          <el-tag :type="currentNodeTag(currentNode)">{{ currentNode.label || '未定位' }}</el-tag>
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
          <span class="summary-pill__label">删除规则</span>
          <strong>{{ actionState.canDelete ? '允许删除' : '禁止删除' }}</strong>
          <div class="summary-pill__foot">{{ actionState.deleteBlockReason || '仅待开工且无领料迹象时允许删除' }}</div>
        </div>
        <div class="summary-pill">
          <span class="summary-pill__label">归档状态</span>
          <strong>{{ actionState.canArchive ? '可归档' : '未归档' }}</strong>
          <div class="summary-pill__foot">第一阶段仅提供归档占位说明</div>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" class="action-card">
      <template #header>
        <div class="section-title">快捷动作</div>
      </template>
      <div class="action-row">
        <el-tooltip :content="actionState.startBlockReason || '执行开工'" placement="top">
          <span>
            <el-button type="primary" :disabled="!actionState.canStart" @click="openReportDialog(1)">开工</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.finishBlockReason || '登记完工数量'" placement="top">
          <span>
            <el-button type="warning" :disabled="!actionState.canFinish" @click="openReportDialog(3)">完工</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.qualityBlockReason || '录入质检结果'" placement="top">
          <span>
            <el-button type="success" :disabled="!actionState.canQuality" @click="openReportDialog(5)">质检</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.rescheduleBlockReason || '提交重排申请'" placement="top">
          <span>
            <el-button type="warning" plain :disabled="!actionState.canReschedule" @click="openRescheduleDialog">重排申请</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.repairBlockReason || '发起整修单'" placement="top">
          <span>
            <el-button type="danger" plain :disabled="!actionState.canCreateRepair" @click="openRepairDialog">发起整修</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
          <span>
            <el-button plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('issue')">领料</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
          <span>
            <el-button plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('return')">退料</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
          <span>
            <el-button plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('supplement')">补料</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.materialActionBlockReason || '登记领退补损耗'" placement="top">
          <span>
            <el-button plain :disabled="!actionState.canMaterialAction" @click="openMaterialActionDialog('loss')">损耗</el-button>
          </span>
        </el-tooltip>
        <el-tooltip :content="actionState.archiveBlockReason || '归档工单'" placement="top">
          <span>
            <el-button type="success" plain :disabled="!actionState.canArchive" @click="openArchiveDialog">归档</el-button>
          </span>
        </el-tooltip>
      </div>
    </el-card>

    <el-card shadow="never" class="node-card">
      <template #header>
        <div class="section-title">节点概览</div>
      </template>
      <div class="node-grid">
        <div v-for="node in nodeSummary" :key="node.code" class="node-item">
          <div class="node-item__head">
            <span class="node-item__title">{{ node.title }}</span>
            <el-tag size="small" :type="nodeTag(node.statusType)">{{ node.statusLabel || '--' }}</el-tag>
          </div>
          <div class="node-item__summary">{{ node.summary || '--' }}</div>
          <div class="node-item__foot">
            <span>历史 {{ node.historyCount || 0 }}</span>
            <span>{{ formatDateTime(node.eventTime) }}</span>
          </div>
        </div>
      </div>
    </el-card>

    <el-row :gutter="16">
      <el-col :xs="24" :lg="10">
        <el-card shadow="never" class="detail-card">
          <template #header>
            <div class="section-title">工单信息</div>
          </template>
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="工单号">{{ formatDisplayValue(workOrder.orderNo) }}</el-descriptions-item>
            <el-descriptions-item label="项目号">{{ formatDisplayValue(workOrder.projectNo) }}</el-descriptions-item>
            <el-descriptions-item label="模具号">{{ formatDisplayValue(workOrder.moldNo) }}</el-descriptions-item>
            <el-descriptions-item label="零件号">{{ formatDisplayValue(workOrder.partNo) }}</el-descriptions-item>
            <el-descriptions-item label="零件名称">{{ formatDisplayValue(workOrder.partName) }}</el-descriptions-item>
            <el-descriptions-item label="工艺">{{ formatDisplayValue(workOrder.processName) }}</el-descriptions-item>
            <el-descriptions-item label="计划开始">{{ formatDateTime(workOrder.planStartTime) }}</el-descriptions-item>
            <el-descriptions-item label="计划结束">{{ formatDateTime(workOrder.planEndTime) }}</el-descriptions-item>
            <el-descriptions-item label="实际开始">{{ formatDateTime(workOrder.actualStartTime) }}</el-descriptions-item>
            <el-descriptions-item label="实际结束">{{ formatDateTime(workOrder.actualEndTime) }}</el-descriptions-item>
            <el-descriptions-item label="排产单号">{{ formatDisplayValue(workOrder.scheduleNo) }}</el-descriptions-item>
            <el-descriptions-item label="重排状态">{{ formatRescheduleStatus(workOrder.rescheduleRequestStatus) }}</el-descriptions-item>
            <el-descriptions-item label="整修单号">{{ formatDisplayValue(workOrder.repairOrderNo) }}</el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ formatDisplayValue(workOrder.remark) }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="14">
        <el-card shadow="never" class="detail-card">
          <template #header>
            <div class="section-title">物料执行摘要</div>
          </template>
          <div class="summary-grid">
            <div class="summary-pill">
              <span class="summary-pill__label">预占记录</span>
              <strong>{{ reservationSummary.totalCount || 0 }}</strong>
              <div class="summary-pill__foot">活动 {{ reservationSummary.activeCount || 0 }} / 已释放 {{ reservationSummary.releasedCount || 0 }}</div>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">活动预占量</span>
              <strong>{{ formatQuantity(reservationSummary.activeQuantity) }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">分配批次</span>
              <strong>{{ allocationSummary.allocationCount || 0 }}</strong>
              <div class="summary-pill__foot">待领 {{ allocationSummary.allocatedCount || 0 }}</div>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">已领料</span>
              <strong>{{ allocationSummary.issuedCount || 0 }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">已消耗</span>
              <strong>{{ allocationSummary.consumedCount || 0 }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">说明</span>
              <strong>{{ allocationSummary.hasIssuedOrConsumed ? '已有领料迹象' : '暂无领料记录' }}</strong>
              <div class="summary-pill__foot">第一阶段仅展示，不提供独立领料处理页</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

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
          <el-empty v-if="!materialReservations.length" description="当前暂无物料预占记录" :image-size="72" />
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
          <el-empty v-if="!workReports.length" description="当前暂无报工历史" :image-size="72" />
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
          <div class="summary-grid material-action-summary">
            <div class="summary-pill">
              <span class="summary-pill__label">领料</span>
              <strong>{{ formatQuantity(materialActionTotals.issue) }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">退料</span>
              <strong>{{ formatQuantity(materialActionTotals.return) }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">补料</span>
              <strong>{{ formatQuantity(materialActionTotals.supplement) }}</strong>
            </div>
            <div class="summary-pill">
              <span class="summary-pill__label">损耗</span>
              <strong>{{ formatQuantity(materialActionTotals.loss) }}</strong>
            </div>
          </div>
          <el-table :data="materialActions" size="small" border>
            <el-table-column label="类型" width="90">
              <template #default="scope">
                <el-tag :type="materialActionTag(scope.row.actionType)">{{ scope.row.actionLabel || '--' }}</el-tag>
              </template>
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
          <el-empty v-if="!materialActions.length" description="当前暂无物料动作记录" :image-size="72" />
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

    <el-dialog v-model="materialActionDialogOpen" :title="materialActionDialogTitle" width="760px" append-to-body>
      <el-form ref="materialActionFormRef" :model="materialActionForm" :rules="materialActionRules" label-width="90px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="统一备注">
          <el-input v-model="materialActionForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <el-table :data="materialActionLines" size="small" border>
        <el-table-column label="物料编号" prop="materialNo" min-width="110" />
        <el-table-column label="物料名称" prop="materialName" min-width="130" show-overflow-tooltip />
        <el-table-column label="批次" prop="batchNo" min-width="100" />
        <el-table-column label="可操作数量" min-width="110">
          <template #default="scope">{{ formatQuantity(scope.row.availableQuantity) }}</template>
        </el-table-column>
        <el-table-column label="本次数量" min-width="140">
          <template #default="scope">
            <el-input-number v-model="scope.row.actionQuantity" :min="0" :max="Number(scope.row.availableQuantity || 0)" :precision="3" controls-position="right" style="width: 100%" />
          </template>
        </el-table-column>
        <el-table-column label="行备注" min-width="150">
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
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import { archiveWorkOrder, getWorkOrderExecutionDetail, submitRescheduleRequest, submitWorkOrderMaterialAction } from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import { getMold } from '@/api/system/mold'

const route = useRoute()
const router = useRouter()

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
const materialActionLines = ref([])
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

function openReportDialog(reportType) {
  currentReportType.value = Number(reportType)
  fillReportForm()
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
.action-card,
.node-card,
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
  gap: 12px;
  margin-top: 14px;
}

.summary-pill {
  padding: 12px 14px;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  background: #fafcff;
}

.summary-pill__label {
  display: block;
  font-size: 12px;
  color: #667085;
  margin-bottom: 6px;
}

.summary-pill strong {
  display: block;
  color: #111827;
  font-size: 20px;
}

.summary-pill__foot {
  margin-top: 6px;
  color: #98a2b3;
  font-size: 12px;
  line-height: 1.5;
}

.section-title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.action-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.node-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.material-action-summary {
  margin-bottom: 12px;
}

.node-item {
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  background: #fff;
  padding: 14px;
}

.node-item__head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.node-item__title {
  font-weight: 700;
  color: #111827;
}

.node-item__summary {
  margin-top: 10px;
  color: #52606d;
  font-size: 13px;
  min-height: 40px;
  line-height: 1.5;
}

.node-item__foot {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-top: 10px;
  color: #98a2b3;
  font-size: 12px;
}

@media (max-width: 992px) {
  .summary-card__top {
    flex-direction: column;
  }
}
</style>
