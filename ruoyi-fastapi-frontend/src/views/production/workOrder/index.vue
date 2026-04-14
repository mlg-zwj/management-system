<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="工单号" prop="orderNo">
        <el-input v-model="queryParams.orderNo" placeholder="请输入工单号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="模具编号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具编号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="排产状态" prop="scheduleStatus">
        <el-select v-model="queryParams.scheduleStatus" clearable style="width: 150px">
          <el-option label="全部" :value="undefined" />
          <el-option label="待排产" :value="0" />
          <el-option label="已排产" :value="1" />
          <el-option label="排产失败" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item label="执行状态" prop="status">
        <el-select v-model="queryParams.status" clearable style="width: 150px">
          <el-option label="全部" :value="undefined" />
          <el-option label="待开工" :value="0" />
          <el-option label="进行中" :value="1" />
          <el-option label="已关闭" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="openGenerateDialog" v-hasPermi="['production:workOrder:add']">生成工单</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Upload" :disabled="writebackDisabled" @click="openWritebackDialog()" v-hasPermi="['production:workOrder:edit']">排产回写</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="CircleClose" :disabled="failureDisabled" @click="openFailureDialog()" v-hasPermi="['production:workOrder:edit']">排产失败</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Warning" :disabled="repairDisabled" @click="openRepairDialog()" v-hasPermi="['production:workOrder:edit']">发起整修</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="primary" plain icon="DataAnalysis" :disabled="impactDisabled" @click="openImpactDialog()" v-hasPermi="['production:workOrder:query']">设变影响</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="RefreshRight" :disabled="rescheduleApplyDisabled" @click="openRescheduleDialog()" v-hasPermi="['production:workOrder:edit']">重排申请</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Check" :disabled="rescheduleHandleDisabled" @click="openRescheduleHandleDialog()" v-hasPermi="['production:workOrder:edit']">处理重排</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="DocumentCopy" :disabled="reworkDisabled" @click="openReworkDialog()" v-hasPermi="['production:workOrder:edit']">返工工单</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Edit" :disabled="reportDisabled" @click="openReportDialog()" v-hasPermi="['production:workReport:add']">报工</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="updateDisabled" @click="handleUpdate()" v-hasPermi="['production:workOrder:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['production:workOrder:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="View" :disabled="single" @click="openDetailDialog()" v-hasPermi="['production:workOrder:query']">详细</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="handleQuery" />
    </el-row>

    <el-table class="work-order-table" v-loading="loading" :data="workOrderList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="工单号" align="center" prop="orderNo" width="150" />
      <el-table-column label="模具编号" align="center" prop="moldNo" min-width="170" class-name="full-text-column" />
      <el-table-column label="零件编号" align="center" prop="partNo" min-width="180" class-name="full-text-column" />
      <el-table-column label="零件名称" align="center" prop="partName" min-width="180" class-name="full-text-column" />
      <el-table-column label="零件数量" align="center" prop="partQuantity" width="100" />
      <el-table-column label="计划数量" align="center" prop="planQuantity" width="90" />
      <el-table-column label="完成数量" align="center" prop="completedQuantity" width="90" />
      <el-table-column label="工艺" align="center" prop="processName" min-width="180" class-name="full-text-column" />
      <el-table-column label="排产状态" align="center" prop="scheduleStatus" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.scheduleStatus === 0" type="warning">待排产</el-tag>
          <el-tag v-else-if="scope.row.scheduleStatus === 1" type="success">已排产</el-tag>
          <el-tag v-else-if="scope.row.scheduleStatus === 2" type="danger">排产失败</el-tag>
          <el-tag v-else type="info">未设置</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="执行状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="info">待开工</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">进行中</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="warning">已关闭</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else-if="scope.row.status === 4" type="danger">已取消</el-tag>
          <el-tag v-else type="info">未设置</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="排产批次" align="center" prop="scheduleBatchNo" width="120" />
      <el-table-column label="排产版本" align="center" prop="scheduleVersion" width="100" />
      <el-table-column label="设备" align="center" prop="equipmentName" width="120" />
      <el-table-column label="人员" align="center" prop="workerName" width="100" />
      <el-table-column label="异常状态" align="center" prop="abnormalStatus" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.abnormalStatus === 1" type="danger">异常挂起</el-tag>
          <el-tag v-else-if="scope.row.abnormalStatus === 2" type="warning">返工中</el-tag>
          <el-tag v-else-if="scope.row.abnormalStatus === 3" type="info">设变影响</el-tag>
          <el-tag v-else type="success">正常</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="返工工单" align="center" prop="isReworkOrder" width="90">
        <template #default="scope">
          <el-tag v-if="scope.row.isReworkOrder === 1" type="warning">是</el-tag>
          <el-tag v-else type="info">否</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="来源工单" align="center" prop="parentOrderNo" width="140" />
      <el-table-column label="整修单号" align="center" prop="repairOrderNo" width="140" />
      <el-table-column label="重排申请" align="center" prop="rescheduleRequestStatus" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.rescheduleRequestStatus === 1" type="warning">待处理</el-tag>
          <el-tag v-else-if="scope.row.rescheduleRequestStatus === 2" type="success">已处理</el-tag>
          <el-tag v-else type="info">无</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="处理时间" align="center" prop="rescheduleProcessedTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.rescheduleProcessedTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="返工完成" align="center" prop="reworkCompletedQuantity" width="100" />
      <el-table-column label="进度" align="center" prop="progress" width="90">
        <template #default="scope">
          <span>{{ scope.row.progress || 0 }}%</span>
        </template>
      </el-table-column>
      <el-table-column label="实际开始" align="center" prop="actualStartTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.actualStartTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="实际结束" align="center" prop="actualEndTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.actualEndTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="预留时间" align="center" prop="reserveHours" width="90" />
      <el-table-column label="计划工时" align="center" prop="planHours" width="90" />
      <el-table-column label="要求完成" align="center" prop="requiredEndTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.requiredEndTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="优先级" align="center" prop="priority" width="80" />
      <el-table-column label="冲突原因" align="center" prop="conflictReason" min-width="160" :show-overflow-tooltip="true" />
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="handlePageChange" />

    <el-dialog title="工单详情" v-model="detailOpen" width="960px" append-to-body>
      <div v-loading="detailLoading" class="detail-dialog-body">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="工单号">{{ formatDisplayValue(detailForm.orderNo) }}</el-descriptions-item>
          <el-descriptions-item label="来源类型">{{ formatDisplayValue(detailForm.sourceType) }}</el-descriptions-item>
          <el-descriptions-item label="模具编号">{{ formatDisplayValue(detailForm.moldNo) }}</el-descriptions-item>
          <el-descriptions-item label="模具名称">{{ formatDisplayValue(detailForm.moldName) }}</el-descriptions-item>
          <el-descriptions-item label="零件编号">{{ formatDisplayValue(detailForm.partNo) }}</el-descriptions-item>
          <el-descriptions-item label="零件名称">{{ formatDisplayValue(detailForm.partName) }}</el-descriptions-item>
          <el-descriptions-item label="零件数量">{{ formatDisplayValue(detailForm.partQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="计划数量">{{ formatDisplayValue(detailForm.planQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="工艺">{{ formatDisplayValue(detailForm.processName) }}</el-descriptions-item>
          <el-descriptions-item label="排产状态">{{ formatScheduleStatus(detailForm.scheduleStatus) }}</el-descriptions-item>
          <el-descriptions-item label="执行状态">{{ formatWorkOrderStatus(detailForm.status) }}</el-descriptions-item>
          <el-descriptions-item label="排产单号">{{ formatDisplayValue(detailForm.scheduleNo) }}</el-descriptions-item>
          <el-descriptions-item label="排产批次">{{ formatDisplayValue(detailForm.scheduleBatchNo) }}</el-descriptions-item>
          <el-descriptions-item label="排产版本">{{ formatDisplayValue(detailForm.scheduleVersion) }}</el-descriptions-item>
          <el-descriptions-item label="BOM版本">{{ formatDisplayValue(detailForm.bomVersion) }}</el-descriptions-item>
          <el-descriptions-item label="设备编号">{{ formatDisplayValue(detailForm.equipmentNo) }}</el-descriptions-item>
          <el-descriptions-item label="设备名称">{{ formatDisplayValue(detailForm.equipmentName) }}</el-descriptions-item>
          <el-descriptions-item label="人员">{{ formatDisplayValue(detailForm.workerName) }}</el-descriptions-item>
          <el-descriptions-item label="优先级">{{ formatDisplayValue(detailForm.priority) }}</el-descriptions-item>
          <el-descriptions-item label="计划工时">{{ formatDisplayValue(detailForm.planHours) }}</el-descriptions-item>
          <el-descriptions-item label="预留时间">{{ formatDisplayValue(detailForm.reserveHours) }}</el-descriptions-item>
          <el-descriptions-item label="实际工时">{{ formatDisplayValue(detailForm.actualHours) }}</el-descriptions-item>
          <el-descriptions-item label="完成数量">{{ formatDisplayValue(detailForm.completedQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="合格数量">{{ formatDisplayValue(detailForm.qualifiedQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="不合格数量">{{ formatDisplayValue(detailForm.unqualifiedQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="进度">{{ formatProgress(detailForm.progress) }}</el-descriptions-item>
          <el-descriptions-item label="计划开始">{{ formatDateTime(detailForm.planStartTime) }}</el-descriptions-item>
          <el-descriptions-item label="计划结束">{{ formatDateTime(detailForm.planEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="实际开始">{{ formatDateTime(detailForm.actualStartTime) }}</el-descriptions-item>
          <el-descriptions-item label="实际结束">{{ formatDateTime(detailForm.actualEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="要求完成">{{ formatDateTime(detailForm.requiredEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="排产回写时间">{{ formatDateTime(detailForm.scheduleFeedbackTime) }}</el-descriptions-item>
          <el-descriptions-item label="异常状态">{{ formatAbnormalStatus(detailForm.abnormalStatus) }}</el-descriptions-item>
          <el-descriptions-item label="冲突标记">{{ formatBooleanFlag(detailForm.conflictFlag) }}</el-descriptions-item>
          <el-descriptions-item label="冲突原因" :span="2">{{ formatDisplayValue(detailForm.conflictReason) }}</el-descriptions-item>
          <el-descriptions-item label="整修单号">{{ formatDisplayValue(detailForm.repairOrderNo) }}</el-descriptions-item>
          <el-descriptions-item label="设变影响">{{ formatBooleanFlag(detailForm.designChangeImpactFlag) }}</el-descriptions-item>
          <el-descriptions-item label="设变说明" :span="2">{{ formatDisplayValue(detailForm.designChangeImpactNote) }}</el-descriptions-item>
          <el-descriptions-item label="返工工单">{{ formatBooleanFlag(detailForm.isReworkOrder) }}</el-descriptions-item>
          <el-descriptions-item label="来源工单">{{ formatDisplayValue(detailForm.parentOrderNo) }}</el-descriptions-item>
          <el-descriptions-item label="返工工单数">{{ formatDisplayValue(detailForm.reworkOrderCount) }}</el-descriptions-item>
          <el-descriptions-item label="返工完成数量">{{ formatDisplayValue(detailForm.reworkCompletedQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="返工合格数量">{{ formatDisplayValue(detailForm.reworkQualifiedQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="返工不合格数量">{{ formatDisplayValue(detailForm.reworkUnqualifiedQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="重排申请状态">{{ formatRescheduleStatus(detailForm.rescheduleRequestStatus) }}</el-descriptions-item>
          <el-descriptions-item label="重排申请时间">{{ formatDateTime(detailForm.rescheduleRequestTime) }}</el-descriptions-item>
          <el-descriptions-item label="重排申请原因" :span="2">{{ formatDisplayValue(detailForm.rescheduleRequestReason) }}</el-descriptions-item>
          <el-descriptions-item label="处理时间">{{ formatDateTime(detailForm.rescheduleProcessedTime) }}</el-descriptions-item>
          <el-descriptions-item label="处理说明">{{ formatDisplayValue(detailForm.rescheduleProcessedNote) }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">{{ formatDisplayValue(detailForm.remark) }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(detailForm.createdAt) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDateTime(detailForm.updatedAt) }}</el-descriptions-item>
        </el-descriptions>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="detailOpen = false">关 闭</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="生成待排产工单（按零件 BOM 齐套）" v-model="generateOpen" width="1320px" append-to-body>
      <el-form :model="candidateQuery" ref="candidateQueryRef" :inline="true">
        <el-form-item label="模具编号" prop="moldNo">
          <el-input v-model="candidateQuery.moldNo" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item label="零件编号" prop="partNo">
          <el-input v-model="candidateQuery.partNo" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item label="零件名称" prop="partName">
          <el-input v-model="candidateQuery.partName" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="getCandidateList">搜索</el-button>
          <el-button icon="Refresh" @click="resetCandidateQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-alert :title="candidateAlert.title" :type="candidateAlert.type" :closable="false" show-icon style="margin-bottom: 12px" />

      <div class="candidate-summary" v-if="candidateSummaryVisible">
        <div class="summary-item">
          <span>可生成零件</span>
          <strong>{{ candidateSelectableCount }}</strong>
        </div>
        <div class="summary-item">
          <span>阻塞零件</span>
          <strong>{{ candidateBlockedCount }}</strong>
        </div>
        <div class="summary-item">
          <span>预计生成工单</span>
          <strong>{{ candidateExpectedWorkOrderCount }}</strong>
        </div>
        <div class="summary-item">
          <span>当前待排产池</span>
          <strong>{{ candidatePendingPoolTotal }}</strong>
        </div>
        <div class="summary-item">
          <span>本次勾选预计新增</span>
          <strong>{{ candidateSelectedExpectedWorkOrderCount }}</strong>
        </div>
      </div>
      <div v-if="candidateSummaryText" class="candidate-summary-note">{{ candidateSummaryText }}</div>

      <el-table
        v-loading="candidateLoading"
        :data="candidateList"
        :empty-text="candidateLoading ? '加载中...' : '未查询到零件数据'"
        row-key="partId"
        @selection-change="handleCandidateSelectionChange"
      >
        <el-table-column type="selection" width="55" align="center" :selectable="candidateSelectable" />
        <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
        <el-table-column label="模具名称" align="center" prop="moldName" min-width="120" />
        <el-table-column label="零件编号" align="center" prop="partNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" min-width="120" />
        <el-table-column label="BOM来源" align="center" prop="bomScopeLabel" width="120" />
        <el-table-column label="BOM编号" align="center" prop="bomVersion" width="140">
          <template #default="scope">
            <span>{{ scope.row.bomVersion || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="BOM项数" align="center" prop="bomCount" width="90" />
        <el-table-column label="工艺" align="center" prop="processName" width="120">
          <template #default="scope">
            <span>{{ scope.row.processName || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="工序数" align="center" prop="operationCount" width="80" />
        <el-table-column label="剩余数量" align="center" prop="remainingQuantity" width="90" />
        <el-table-column label="生成状态" align="center" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.selectable" type="success">可生成</el-tag>
            <el-tag v-else type="warning">不可生成</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="不可生成原因" align="center" min-width="180" :show-overflow-tooltip="true">
          <template #default="scope">
            <span>{{ scope.row.blockReason || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="物料状态" align="center" width="100">
          <template #default="scope">
            <el-tag v-if="Number(scope.row.bomCount || 0) <= 0" type="info">未配置BOM</el-tag>
            <el-tag v-else-if="Number(scope.row.shortageItemCount || 0) === 0" type="success">已满足</el-tag>
            <el-tag v-else type="danger">有缺料</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :disabled="candidateIds.length === 0" @click="submitGenerate">生成工单</el-button>
          <el-button @click="generateOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="title" v-model="editOpen" width="620px" append-to-body>
      <el-form ref="workOrderRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item label="工单号"><el-input v-model="form.orderNo" disabled /></el-form-item>
        <el-form-item label="模具编号"><el-input v-model="form.moldNo" disabled /></el-form-item>
        <el-form-item label="零件名称"><el-input v-model="form.partName" disabled /></el-form-item>
        <el-form-item label="工艺名称"><el-input v-model="form.processName" disabled /></el-form-item>
        <el-form-item label="实际开始"><el-input :model-value="parseTime(form.actualStartTime)" disabled /></el-form-item>
        <el-form-item label="实际结束"><el-input :model-value="parseTime(form.actualEndTime)" disabled /></el-form-item>
        <el-form-item label="计划数量" prop="planQuantity"><el-input-number v-model="form.planQuantity" :min="0" :precision="0" style="width: 100%" /></el-form-item>
        <el-form-item label="计划工时" prop="planHours"><el-input-number v-model="form.planHours" :min="0" :precision="1" style="width: 100%" /></el-form-item>
        <el-form-item label="预留时间" prop="reserveHours"><el-input-number v-model="form.reserveHours" :min="0" :precision="1" style="width: 100%" /></el-form-item>
        <el-form-item label="优先级" prop="priority"><el-input-number v-model="form.priority" :min="0" :max="10" style="width: 100%" /></el-form-item>
        <el-form-item label="要求完成" prop="requiredEndTime">
          <el-date-picker clearable v-model="form.requiredEndTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark"><el-input v-model="form.remark" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="editOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="排产结果回写" v-model="writebackOpen" width="620px" append-to-body>
      <el-form ref="writebackRef" :model="writebackForm" :rules="writebackRules" label-width="110px">
        <el-form-item label="排产单号" prop="scheduleNo"><el-input v-model="writebackForm.scheduleNo" /></el-form-item>
        <el-form-item label="排产批次" prop="scheduleBatchNo"><el-input v-model="writebackForm.scheduleBatchNo" /></el-form-item>
        <el-form-item label="排产版本" prop="scheduleVersion"><el-input v-model="writebackForm.scheduleVersion" /></el-form-item>
        <el-form-item label="设备名称" prop="equipmentName"><el-input v-model="writebackForm.equipmentName" /></el-form-item>
        <el-form-item label="人员姓名" prop="workerName"><el-input v-model="writebackForm.workerName" /></el-form-item>
        <el-form-item label="计划开始" prop="planStartTime">
          <el-date-picker clearable v-model="writebackForm.planStartTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="计划结束" prop="planEndTime">
          <el-date-picker clearable v-model="writebackForm.planEndTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark"><el-input v-model="writebackForm.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitWriteback">确 定</el-button>
          <el-button @click="writebackOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="排产失败回写" v-model="failureOpen" width="560px" append-to-body>
      <el-form ref="failureRef" :model="failureForm" :rules="failureRules" label-width="110px">
        <el-form-item label="排产批次" prop="scheduleBatchNo"><el-input v-model="failureForm.scheduleBatchNo" /></el-form-item>
        <el-form-item label="排产版本" prop="scheduleVersion"><el-input v-model="failureForm.scheduleVersion" /></el-form-item>
        <el-form-item label="冲突原因" prop="conflictReason"><el-input v-model="failureForm.conflictReason" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="备注" prop="remark"><el-input v-model="failureForm.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitFailure">确 定</el-button>
          <el-button @click="failureOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="工单报工" v-model="reportOpen" width="560px" append-to-body>
      <el-form ref="reportRef" :model="reportForm" :rules="reportRules" label-width="110px">
        <el-form-item label="工单号">
          <el-input v-model="reportForm.orderNo" disabled />
        </el-form-item>
        <el-form-item label="模具编号">
          <el-input v-model="reportForm.moldNo" disabled />
        </el-form-item>
        <el-form-item label="零件编号">
          <el-input v-model="reportForm.partNo" disabled />
        </el-form-item>
        <el-form-item label="零件名称">
          <el-input v-model="reportForm.partName" disabled />
        </el-form-item>
        <el-form-item label="工艺名称">
          <el-input v-model="reportForm.processName" disabled />
        </el-form-item>
        <el-form-item label="计划数量">
          <el-input v-model="reportForm.planQuantity" disabled />
        </el-form-item>
        <el-form-item label="已完成数量">
          <el-input v-model="reportForm.completedQuantity" disabled />
        </el-form-item>
        <el-form-item label="剩余数量">
          <el-input v-model="reportForm.remainingQuantity" disabled />
        </el-form-item>
        <el-form-item label="报工类型" prop="reportType">
          <el-radio-group v-model="reportForm.reportType">
            <el-radio :label="1">开工</el-radio>
            <el-radio :label="2">报工</el-radio>
            <el-radio :label="3">完工</el-radio>
            <el-radio :label="4">已关闭</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="报工数量" prop="reportQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :max="reportForm.remainingQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.qualifiedQuantity" :min="0" :max="reportForm.reportQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="不合格数量" prop="unqualifiedQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.unqualifiedQuantity" :min="0" :max="reportForm.reportQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="工时(小时)" prop="workHours" v-if="reportForm.reportType !== 1">
          <el-input-number v-model="reportForm.workHours" :min="0" :precision="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="reportForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitReport">确 定</el-button>
          <el-button @click="reportOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="设变影响分析" v-model="impactOpen" width="760px" append-to-body>
      <div v-if="impactData">
        <el-alert v-if="impactData.summary?.warning_message" :title="impactData.summary.warning_message" type="warning" :closable="false" style="margin-bottom: 16px;" />
        <el-descriptions :column="1" border>
          <el-descriptions-item label="受影响零件数">{{ impactData.summary?.total_parts || 0 }}</el-descriptions-item>
          <el-descriptions-item label="受影响工单数">{{ impactData.summary?.total_work_orders || 0 }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top: 16px;">
          <div style="font-weight: 600; margin-bottom: 8px;">受影响工单</div>
          <el-table :data="impactData.affected_work_orders || []" max-height="240">
            <el-table-column label="工单号" prop="order_no" min-width="120" />
            <el-table-column label="零件" prop="part_name" min-width="120" />
            <el-table-column label="工序" prop="operation_name" min-width="120" />
            <el-table-column label="状态" prop="status" width="80" />
            <el-table-column label="进度" prop="progress" width="80" />
          </el-table>
        </div>
        <el-form ref="impactRef" :model="impactForm" :rules="impactRules" label-width="110px" style="margin-top: 16px;">
          <el-form-item label="影响说明" prop="impactNote"><el-input v-model="impactForm.impactNote" type="textarea" :rows="3" /></el-form-item>
        </el-form>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitImpactMark">标记影响</el-button>
          <el-button @click="impactOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="提交重排申请" v-model="rescheduleOpen" width="560px" append-to-body>
      <el-form ref="rescheduleRef" :model="rescheduleForm" :rules="rescheduleRules" label-width="110px">
        <el-form-item label="申请原因" prop="requestReason"><el-input v-model="rescheduleForm.requestReason" type="textarea" :rows="4" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitReschedule">确 定</el-button>
          <el-button @click="rescheduleOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="派生返工工单" v-model="reworkOpen" width="560px" append-to-body>
      <el-form ref="reworkRef" :model="reworkForm" :rules="reworkRules" label-width="110px">
        <el-form-item label="返工原因" prop="reworkReason"><el-input v-model="reworkForm.reworkReason" type="textarea" :rows="4" /></el-form-item>
        <el-form-item label="返工数量" prop="planQuantity"><el-input-number v-model="reworkForm.planQuantity" :min="0" :precision="0" style="width: 100%" /></el-form-item>
        <el-form-item label="备注" prop="remark"><el-input v-model="reworkForm.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitRework">确 定</el-button>
          <el-button @click="reworkOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="处理重排申请" v-model="rescheduleHandleOpen" width="560px" append-to-body>
      <el-form ref="rescheduleHandleRef" :model="rescheduleHandleForm" :rules="rescheduleHandleRules" label-width="110px">
        <el-form-item label="排产单号" prop="scheduleNo"><el-input v-model="rescheduleHandleForm.scheduleNo" /></el-form-item>
        <el-form-item label="排产批次" prop="scheduleBatchNo"><el-input v-model="rescheduleHandleForm.scheduleBatchNo" /></el-form-item>
        <el-form-item label="排产版本" prop="scheduleVersion"><el-input v-model="rescheduleHandleForm.scheduleVersion" /></el-form-item>
        <el-form-item label="设备名称" prop="equipmentName"><el-input v-model="rescheduleHandleForm.equipmentName" /></el-form-item>
        <el-form-item label="人员姓名" prop="workerName"><el-input v-model="rescheduleHandleForm.workerName" /></el-form-item>
        <el-form-item label="计划开始" prop="planStartTime">
          <el-date-picker clearable v-model="rescheduleHandleForm.planStartTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="计划结束" prop="planEndTime">
          <el-date-picker clearable v-model="rescheduleHandleForm.planEndTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="处理说明" prop="processedNote"><el-input v-model="rescheduleHandleForm.processedNote" type="textarea" :rows="4" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitRescheduleHandle">确 定</el-button>
          <el-button @click="rescheduleHandleOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="WorkOrder">
import { computed, getCurrentInstance, onActivated, onMounted, reactive, ref, toRefs, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { analyzeWorkOrderDesignImpact, createReworkWorkOrder, delWorkOrder, generateWorkOrder, getWorkOrder, handleRescheduleRequest, listPendingScheduleWorkOrder, listWorkOrder, listWorkOrderCandidates, markWorkOrderDesignImpact, submitRescheduleRequest, updateWorkOrder, writebackSchedule, writebackScheduleFailure } from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import { getMold } from '@/api/system/mold'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const router = useRouter()
const loading = ref(true)
const candidateLoading = ref(false)
const showSearch = ref(true)
const total = ref(0)
const single = ref(true)
const multiple = ref(true)
const ids = ref([])
const selectedRows = ref([])
const candidateIds = ref([])
const workOrderList = ref([])
const candidateList = ref([])
const detailOpen = ref(false)
const detailLoading = ref(false)
const generateOpen = ref(false)
const editOpen = ref(false)
const writebackOpen = ref(false)
const failureOpen = ref(false)
const reportOpen = ref(false)
const impactOpen = ref(false)
const rescheduleOpen = ref(false)
const reworkOpen = ref(false)
const rescheduleHandleOpen = ref(false)
const title = ref('')
const detailForm = ref({})
const currentWritebackIds = ref([])
const currentFailureIds = ref([])
const currentImpactOrderId = ref(undefined)
const currentRescheduleOrderId = ref(undefined)
const currentReworkOrderId = ref(undefined)
const currentRescheduleHandleOrderId = ref(undefined)
let skipInitialActivated = true
const impactData = ref(null)
const candidatePendingPoolTotal = ref(0)
const candidateSelectableCount = computed(() => candidateList.value.filter((item) => item.selectable).length)
const candidateBlockedCount = computed(() => candidateList.value.filter((item) => !item.selectable).length)
const candidateExpectedWorkOrderCount = computed(() => {
  return candidateList.value.filter((item) => item.selectable).length
})
const candidateSelectedExpectedWorkOrderCount = computed(() => {
  const selectedSet = new Set(candidateIds.value)
  return candidateList.value.filter((item) => selectedSet.has(item.partId)).length
})
const candidateSummaryVisible = computed(() => {
  return candidateList.value.length > 0 || candidatePendingPoolTotal.value > 0
})
const selectedWorkOrder = computed(() => {
  return selectedRows.value.length === 1 ? selectedRows.value[0] : null
})
const selectedWorkOrderPaused = computed(() => {
  return Number(selectedWorkOrder.value?.status) === 2
})
const writebackDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const failureDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const repairDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const impactDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const reworkDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const updateDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const reportDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value || Number(selectedWorkOrder.value.scheduleStatus) !== 1
})
const rescheduleApplyDisabled = computed(() => {
  if (!selectedWorkOrder.value || selectedWorkOrderPaused.value) {
    return true
  }
  const rescheduleStatus = Number(selectedWorkOrder.value.rescheduleRequestStatus ?? 0)
  return rescheduleStatus === 1
})
const rescheduleHandleDisabled = computed(() => {
  if (!selectedWorkOrder.value || selectedWorkOrderPaused.value) {
    return true
  }
  const rescheduleStatus = Number(selectedWorkOrder.value.rescheduleRequestStatus ?? 0)
  return rescheduleStatus !== 1
})
const candidateBlockedReasonSummary = computed(() => {
  const summary = {}
  candidateList.value.forEach((item) => {
    if (!item.selectable && item.blockReason) {
      summary[item.blockReason] = (summary[item.blockReason] || 0) + 1
    }
  })
  return summary
})
const candidateAlert = computed(() => {
  if (!candidateList.value.length) {
    return {
      title: '未查询到零件数据；如果按模具检索仍为空，请先确认该模具下是否已建立零件资料。',
      type: 'warning'
    }
  }

  const selectableCount = candidateSelectableCount.value
  const blockedReasons = candidateBlockedReasonSummary.value
  const blockedReasonList = Object.keys(blockedReasons)
  const reasonText = formatCandidateReasonSummary(blockedReasons)

  if (selectableCount === 0) {
    if (blockedReasonList.length === 1) {
      const subject = candidateQuery.value.moldNo ? '该模具零件' : '当前零件'
      return {
        title: `当前没有可生成工单的零件：${subject}${blockedReasonList[0]}。`,
        type: 'warning'
      }
    }
    return {
      title: `当前没有可生成工单的零件：${reasonText}。`,
      type: 'warning'
    }
  }

  if (selectableCount === candidateList.value.length) {
    return {
      title: '已展示当前可生成工单的零件；生成后将创建零件级待排产工单。',
      type: 'success'
    }
  }

  return {
    title: `已展示全部相关零件，可勾选“可生成”的零件；不可生成原因：${reasonText}。`,
    type: 'info'
  }
})
const candidateSummaryText = computed(() => {
  if (!candidateSummaryVisible.value) {
    return ''
  }
  return `对账口径：可生成零件数 = ${candidateSelectableCount.value}；预计生成工单数 = 可生成零件数 ${candidateExpectedWorkOrderCount.value}；当前待排产池工单数 = ${candidatePendingPoolTotal.value}。`
})

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function validatePlanQuantity(rule, value, callback) {
  if (value === undefined || value === null || value === '') {
    callback(new Error('计划数量不能为空'))
    return
  }
  const planQuantity = Number(value)
  const partQuantity = Number(form.value.partQuantity)
  const completedQuantity = Number(form.value.completedQuantity || 0)
  if (Number.isFinite(partQuantity) && partQuantity > 0 && planQuantity > partQuantity) {
    callback(new Error(`计划数量不能大于零件数量（${partQuantity}）`))
    return
  }
  if (planQuantity < completedQuantity) {
    callback(new Error(`计划数量不能小于已完成数量（${completedQuantity}）`))
    return
  }
  callback()
}

function validateReportQuantity(rule, value, callback) {
  if (![2, 3].includes(Number(reportForm.value.reportType))) {
    callback()
    return
  }
  if (value === undefined || value === null || value === '') {
    callback(new Error('报工数量不能为空'))
    return
  }
  const reportQuantity = Number(value)
  const remainingQuantity = Number(reportForm.value.remainingQuantity || 0)
  if (reportQuantity <= 0) {
    callback(new Error('报工数量必须大于0'))
    return
  }
  if (reportQuantity > remainingQuantity) {
    callback(new Error(`报工数量不能大于剩余可报数量（${remainingQuantity}）`))
    return
  }
  if (Number(reportForm.value.reportType) === 3 && reportQuantity !== remainingQuantity) {
    callback(new Error(`完工时，报工数量必须等于剩余可报数量（${remainingQuantity}）`))
    return
  }
  callback()
}

function validateQualifiedQuantity(rule, value, callback) {
  if (![2, 3].includes(Number(reportForm.value.reportType))) {
    callback()
    return
  }
  const qualifiedQuantity = Number(value ?? 0)
  const unqualifiedQuantity = Number(reportForm.value.unqualifiedQuantity ?? 0)
  const reportQuantity = Number(reportForm.value.reportQuantity || 0)
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error(`合格数量 + 不合格数量必须等于本次报工数量（${reportQuantity}）`))
    return
  }
  callback()
}

function validateUnqualifiedQuantity(rule, value, callback) {
  if (![2, 3].includes(Number(reportForm.value.reportType))) {
    callback()
    return
  }
  const qualifiedQuantity = Number(reportForm.value.qualifiedQuantity ?? 0)
  const unqualifiedQuantity = Number(value ?? 0)
  const reportQuantity = Number(reportForm.value.reportQuantity || 0)
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error(`合格数量 + 不合格数量必须等于本次报工数量（${reportQuantity}）`))
    return
  }
  callback()
}

const data = reactive({
  queryParams: { pageNum: 1, pageSize: 10, orderNo: undefined, moldNo: undefined, scheduleStatus: undefined, status: undefined },
  candidateQuery: { moldNo: undefined, partNo: undefined, partName: undefined },
  form: {},
  writebackForm: {},
  failureForm: {},
  reportForm: {},
  impactForm: {},
  rescheduleForm: {},
  reworkForm: {},
  rescheduleHandleForm: {},
  rules: { planQuantity: [{ required: true, validator: validatePlanQuantity, trigger: 'blur' }] },
  writebackRules: {
    scheduleNo: [{ required: true, message: '排产单号不能为空', trigger: 'blur' }],
    scheduleBatchNo: [{ required: true, message: '排产批次不能为空', trigger: 'blur' }]
  },
  failureRules: {
    conflictReason: [{ required: true, message: '冲突原因不能为空', trigger: 'blur' }]
  },
  reportRules: {
    reportType: [{ required: true, message: '报工类型不能为空', trigger: 'change' }],
    reportQuantity: [{ validator: validateReportQuantity, trigger: ['blur', 'change'] }],
    qualifiedQuantity: [{ validator: validateQualifiedQuantity, trigger: ['blur', 'change'] }],
    unqualifiedQuantity: [{ validator: validateUnqualifiedQuantity, trigger: ['blur', 'change'] }]
  },
  impactRules: {
    impactNote: [{ required: true, message: '影响说明不能为空', trigger: 'blur' }]
  },
  rescheduleRules: {
    requestReason: [{ required: true, message: '申请原因不能为空', trigger: 'blur' }]
  },
  reworkRules: {
    reworkReason: [{ required: true, message: '返工原因不能为空', trigger: 'blur' }]
  },
  rescheduleHandleRules: {
    processedNote: [{ required: true, message: '处理说明不能为空', trigger: 'blur' }],
    scheduleNo: [{ required: true, message: '排产单号不能为空', trigger: 'blur' }],
    scheduleBatchNo: [{ required: true, message: '排产批次不能为空', trigger: 'blur' }]
  },
})

const { queryParams, candidateQuery, form, writebackForm, failureForm, reportForm, impactForm, rescheduleForm, reworkForm, rescheduleHandleForm, rules, writebackRules, failureRules, reportRules, impactRules, rescheduleRules, reworkRules, rescheduleHandleRules } = toRefs(data)

function getList() {
  loading.value = true
  listWorkOrder(queryParams.value).then((response) => {
    workOrderList.value = response.rows || []
    total.value = response.total || 0
    loading.value = false
  }).catch(() => {
    loading.value = false
  })
}

function getPendingList() {
  loading.value = true
  listPendingScheduleWorkOrder(queryParams.value).then((response) => {
    workOrderList.value = response.rows || []
    total.value = response.total || 0
    loading.value = false
  }).catch(() => {
    loading.value = false
  })
}

function getCandidateList() {
  candidateLoading.value = true
  candidateIds.value = []
  candidatePendingPoolTotal.value = 0
  listWorkOrderCandidates(candidateQuery.value).then((response) => {
    candidateList.value = response.data || []
    candidateLoading.value = false
  }).catch(() => {
    candidateLoading.value = false
  })
  listPendingScheduleWorkOrder({
    pageNum: 1,
    pageSize: 1,
    moldNo: candidateQuery.value.moldNo,
    partNo: candidateQuery.value.partNo,
    partName: candidateQuery.value.partName,
    scheduleStatus: 0
  }).then((response) => {
    candidatePendingPoolTotal.value = response.total || 0
  }).catch(() => {
    candidatePendingPoolTotal.value = 0
  })
}

function handleQuery() {
  queryParams.value.pageNum = 1
  if (queryParams.value.scheduleStatus === 0) {
    getPendingList()
  } else {
    getList()
  }
}

function handlePageChange() {
  if (queryParams.value.scheduleStatus === 0) {
    getPendingList()
  } else {
    getList()
  }
}

function applyDefaultPendingQuery() {
  queryParams.value.pageNum = 1
  queryParams.value.orderNo = undefined
  queryParams.value.moldNo = undefined
  queryParams.value.scheduleStatus = undefined
  queryParams.value.status = undefined
}

function resetQuery() {
  proxy.resetForm('queryRef')
  applyDefaultPendingQuery()
  handleQuery()
}

function resetCandidateQuery() {
  proxy.resetForm('candidateQueryRef')
  getCandidateList()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  ids.value = selection.map((item) => item.id)
  single.value = selection.length !== 1
  multiple.value = !selection.length
}

function handleCandidateSelectionChange(selection) {
  candidateIds.value = selection.filter((item) => item.selectable).map((item) => item.partId)
}

function openGenerateDialog() {
  candidateIds.value = []
  generateOpen.value = true
  getCandidateList()
}

function candidateSelectable(row) {
  return !!row.selectable
}

function formatCandidateReasonSummary(summary) {
  const entries = Object.entries(summary)
  if (!entries.length) {
    return '当前结果均可生成'
  }
  return entries.map(([reason, count]) => `${reason}${count > 1 ? `${count}个` : ''}`).join('，')
}

function submitGenerate() {
  generateWorkOrder({ partIds: candidateIds.value }).then((response) => {
    ElMessage.success(`生成成功，共生成 ${response.data.generatedWorkOrderCount} 张工单`)
    generateOpen.value = false
    handleQuery()
  })
}

function resetForm() {
  form.value = { id: undefined, orderNo: undefined, moldNo: undefined, partName: undefined, processName: undefined, partQuantity: undefined, completedQuantity: 0, planQuantity: 1, planHours: 0, reserveHours: 0, priority: 3, requiredEndTime: undefined, remark: undefined }
}

function resetDetailForm() {
  detailForm.value = {}
}

function resetWritebackForm() {
  writebackForm.value = {
    scheduleId: undefined,
    scheduleNo: undefined,
    scheduleBatchNo: undefined,
    scheduleVersion: undefined,
    equipmentId: undefined,
    equipmentNo: undefined,
    equipmentName: undefined,
    workerId: undefined,
    workerName: undefined,
    planStartTime: undefined,
    planEndTime: undefined,
    remark: undefined
  }
}

function resetFailureForm() {
  failureForm.value = {
    scheduleBatchNo: undefined,
    scheduleVersion: undefined,
    conflictReason: undefined,
    remark: undefined
  }
}

function resetReportForm() {
  reportForm.value = {
    orderId: undefined,
    orderNo: undefined,
    moldNo: undefined,
    partNo: undefined,
    partName: undefined,
    processName: undefined,
    planQuantity: 0,
    completedQuantity: 0,
    remainingQuantity: 0,
    reportType: 2,
    reportQuantity: 0,
    qualifiedQuantity: 0,
    unqualifiedQuantity: 0,
    workHours: undefined,
    remark: undefined
  }
}

function applyReportQuantityDefaults() {
  const remainingQuantity = Number(reportForm.value.remainingQuantity || 0)
  if (![2, 3].includes(Number(reportForm.value.reportType))) {
    reportForm.value.reportQuantity = 0
    reportForm.value.qualifiedQuantity = 0
    reportForm.value.unqualifiedQuantity = 0
    return
  }
  reportForm.value.reportQuantity = remainingQuantity
  reportForm.value.qualifiedQuantity = remainingQuantity
  reportForm.value.unqualifiedQuantity = 0
}

function resetImpactForm() {
  impactForm.value = {
    orderId: undefined,
    impactNote: undefined
  }
}

function resetRescheduleForm() {
  rescheduleForm.value = {
    orderId: undefined,
    requestReason: undefined
  }
}

function resetReworkForm() {
  reworkForm.value = {
    orderId: undefined,
    reworkReason: undefined,
    planQuantity: undefined,
    remark: undefined
  }
}

function resetRescheduleHandleForm() {
  rescheduleHandleForm.value = {
    orderId: undefined,
    processedNote: undefined,
    scheduleId: undefined,
    scheduleNo: undefined,
    scheduleBatchNo: undefined,
    scheduleVersion: undefined,
    equipmentId: undefined,
    equipmentNo: undefined,
    equipmentName: undefined,
    workerId: undefined,
    workerName: undefined,
    planStartTime: undefined,
    planEndTime: undefined
  }
}

function handleUpdate(row) {
  resetForm()
  const targetRow = row || selectedRows.value[0]
  const workOrderId = targetRow?.id || ids.value[0]
  if (!workOrderId) return
  getWorkOrder(workOrderId).then((response) => {
    form.value = {
      ...targetRow,
      ...response,
      partQuantity: response?.partQuantity ?? targetRow?.partQuantity
    }
    editOpen.value = true
    title.value = '修改工单'
  })
}

function submitForm() {
  proxy.$refs.workOrderRef.validate((valid) => {
    if (!valid) return
    updateWorkOrder(form.value).then(() => {
      ElMessage.success('修改成功')
      editOpen.value = false
      handleQuery()
    })
  })
}

function handleDelete(row) {
  const workOrderIds = row?.id || ids.value
  if (!workOrderIds || (Array.isArray(workOrderIds) && workOrderIds.length === 0)) return
  const label = Array.isArray(workOrderIds) ? workOrderIds.join(',') : workOrderIds
  ElMessageBox.confirm(`是否确认删除工单编号为"${label}"的数据项？`, '提示', { type: 'warning' }).then(() => {
    delWorkOrder(label).then(() => {
      ElMessage.success('删除成功')
      handleQuery()
    })
  }).catch(() => {})
}

function openDetailDialog(row) {
  const targetRow = row || selectedRows.value[0]
  const workOrderId = targetRow?.id
  if (!workOrderId) return
  resetDetailForm()
  detailLoading.value = true
  detailOpen.value = true
  getWorkOrder(workOrderId).then((response) => {
    detailForm.value = {
      ...targetRow,
      ...response,
      partQuantity: response?.partQuantity ?? targetRow?.partQuantity
    }
  }).catch(() => {
    detailOpen.value = false
  }).finally(() => {
    detailLoading.value = false
  })
}

function openWritebackDialog(row) {
  currentWritebackIds.value = row ? [row.id] : [ids.value[0]]
  resetWritebackForm()
  if (row) {
    writebackForm.value.scheduleId = row.scheduleId
    writebackForm.value.scheduleNo = row.scheduleNo
    writebackForm.value.scheduleBatchNo = row.scheduleBatchNo
    writebackForm.value.scheduleVersion = row.scheduleVersion
    writebackForm.value.equipmentId = row.equipmentId
    writebackForm.value.equipmentNo = row.equipmentNo
    writebackForm.value.equipmentName = row.equipmentName
    writebackForm.value.workerId = row.workerId
    writebackForm.value.workerName = row.workerName
    writebackForm.value.planStartTime = row.planStartTime
    writebackForm.value.planEndTime = row.planEndTime
    writebackForm.value.remark = row.remark
  }
  writebackOpen.value = true
}

function openFailureDialog(row) {
  currentFailureIds.value = row ? [row.id] : [ids.value[0]]
  resetFailureForm()
  if (row) {
    failureForm.value.scheduleBatchNo = row.scheduleBatchNo
    failureForm.value.scheduleVersion = row.scheduleVersion
    failureForm.value.conflictReason = row.conflictReason
    failureForm.value.remark = row.remark
  }
  failureOpen.value = true
}

function openReportDialog(row) {
  const targetRow = row || selectedRows.value[0]
  if (!targetRow) return
  if (targetRow.scheduleStatus !== 1) {
    ElMessage.warning('只有已排产的工单可以报工')
    return
  }
  resetReportForm()
  reportForm.value.orderId = targetRow.id
  reportForm.value.orderNo = targetRow.orderNo
  reportForm.value.moldNo = targetRow.moldNo
  reportForm.value.partNo = targetRow.partNo
  reportForm.value.partName = targetRow.partName
  reportForm.value.processName = targetRow.processName
  reportForm.value.planQuantity = Number(targetRow.planQuantity || 0)
  reportForm.value.completedQuantity = Number(targetRow.completedQuantity || 0)
  reportForm.value.remainingQuantity = Math.max(reportForm.value.planQuantity - reportForm.value.completedQuantity, 0)
  if (reportForm.value.remainingQuantity <= 0) {
    ElMessage.warning('当前工单已无剩余可报数量')
    return
  }
  applyReportQuantityDefaults()
  reportOpen.value = true
}

async function openRepairDialog(row) {
  const targetRow = row || selectedRows.value[0]
  if (!targetRow?.id) {
    ElMessage.warning('请选择一条工单数据')
    return
  }
  const moldId = num(targetRow.moldId ?? targetRow.mold_id)
  const partId = num(targetRow.partId ?? targetRow.part_id)
  if (!moldId || !partId) {
    ElMessage.warning('当前工单未关联零件或模具，无法发起零件级整修')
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
    ElMessage.warning('当前工单关联的模具未绑定项目，无法发起整修')
    return
  }
  const orderNo = targetRow.orderNo ? String(targetRow.orderNo) : ''
  await router.push({
    path: '/abnormal/repair',
    query: {
      create: '1',
      t: Date.now(),
      targetLevel: '3',
      sourceType: 'work_order',
      sourceId: String(targetRow.id),
      projectId: String(projectId),
      moldId: String(moldId),
      partId: String(partId),
      abnormalStage: '3',
      abnormalDesc: orderNo ? `由工单${orderNo}发起的零件级整修单` : '由工单管理页面发起的零件级整修单',
      priority: '1',
      repairLevel: '1',
    },
  })
}

function openImpactDialog(row) {
  const targetRow = row || selectedRows.value[0]
  const orderId = targetRow?.id
  if (!orderId) return
  currentImpactOrderId.value = orderId
  resetImpactForm()
  impactForm.value.orderId = orderId
  analyzeWorkOrderDesignImpact(orderId).then((response) => {
    impactData.value = response.data
    impactOpen.value = true
  })
}

function openRescheduleDialog(row) {
  const targetRow = row || selectedWorkOrder.value
  const orderId = targetRow?.id
  if (!orderId) return
  if (Number(targetRow?.rescheduleRequestStatus ?? 0) === 1) {
    ElMessage.warning('当前工单不可重复提交重排申请')
    return
  }
  currentRescheduleOrderId.value = orderId
  resetRescheduleForm()
  rescheduleForm.value.orderId = orderId
  rescheduleOpen.value = true
}

function openReworkDialog(row) {
  const targetRow = row || selectedRows.value[0]
  const orderId = targetRow?.id
  if (!orderId) return
  currentReworkOrderId.value = orderId
  resetReworkForm()
  reworkForm.value.orderId = orderId
  reworkOpen.value = true
}

function openRescheduleHandleDialog(row) {
  const targetRow = row || selectedWorkOrder.value
  const orderId = targetRow?.id
  if (!orderId) return
  if (Number(targetRow?.rescheduleRequestStatus ?? 0) !== 1) {
    ElMessage.warning('当前工单没有待处理的重排申请')
    return
  }
  ElMessageBox.confirm('确认处理该重排申请吗？系统会将原工单改为已关闭，后续可在“生成工单”里按剩余数量手动生成新工单。', '提示', {
    type: 'warning'
  }).then(() => {
    return handleRescheduleRequest({
      orderId
    })
  }).then((response) => {
    const remainingQuantity = response.data?.remainingQuantity
    ElMessage.success(`重排申请已处理${remainingQuantity ? `，剩余数量 ${remainingQuantity}` : ''}`)
    handleQuery()
  }).catch(() => {})
}

function formatDisplayValue(value) {
  return value === undefined || value === null || value === '' ? '--' : value
}

function formatDateTime(value) {
  return value ? parseTime(value) : '--'
}

function formatProgress(value) {
  return value === undefined || value === null || value === '' ? '--' : `${value}%`
}

function formatWorkOrderStatus(value) {
  const statusMap = {
    0: '待开工',
    1: '进行中',
    2: '已关闭',
    3: '已完成',
    4: '已取消'
  }
  return statusMap[value] || '未设置'
}

function formatScheduleStatus(value) {
  const statusMap = {
    0: '待排产',
    1: '已排产',
    2: '排产失败'
  }
  return statusMap[value] || '未设置'
}

function formatAbnormalStatus(value) {
  const statusMap = {
    0: '正常',
    1: '异常挂起',
    2: '返工中',
    3: '设变影响'
  }
  return statusMap[value] || '未设置'
}

function formatRescheduleStatus(value) {
  const statusMap = {
    0: '无',
    1: '待处理',
    2: '已处理'
  }
  return statusMap[value] || '无'
}

function formatBooleanFlag(value) {
  if (value === undefined || value === null) {
    return '--'
  }
  return Number(value) === 1 ? '是' : '否'
}

function submitWriteback() {
  proxy.$refs.writebackRef.validate((valid) => {
    if (!valid) return
    writebackSchedule({
      items: currentWritebackIds.value.map((orderId) => ({
        orderId,
        scheduleId: writebackForm.value.scheduleId,
        scheduleNo: writebackForm.value.scheduleNo,
        scheduleBatchNo: writebackForm.value.scheduleBatchNo,
        scheduleVersion: writebackForm.value.scheduleVersion,
        equipmentId: writebackForm.value.equipmentId,
        equipmentNo: writebackForm.value.equipmentNo,
        equipmentName: writebackForm.value.equipmentName,
        workerId: writebackForm.value.workerId,
        workerName: writebackForm.value.workerName,
        planStartTime: writebackForm.value.planStartTime,
        planEndTime: writebackForm.value.planEndTime,
        remark: writebackForm.value.remark
      }))
    }).then(() => {
      ElMessage.success('排产回写成功')
      writebackOpen.value = false
      handleQuery()
    })
  })
}

function submitFailure() {
  proxy.$refs.failureRef.validate((valid) => {
    if (!valid) return
    writebackScheduleFailure({
      items: currentFailureIds.value.map((orderId) => ({
        orderId,
        scheduleBatchNo: failureForm.value.scheduleBatchNo,
        scheduleVersion: failureForm.value.scheduleVersion,
        conflictReason: failureForm.value.conflictReason,
        remark: failureForm.value.remark
      }))
    }).then(() => {
      ElMessage.success('排产失败回写成功')
      failureOpen.value = false
      handleQuery()
    })
  })
}

function submitReport() {
  proxy.$refs.reportRef.validate((valid) => {
    if (!valid) return
    addWorkReport(reportForm.value).then(() => {
      ElMessage.success('报工成功')
      reportOpen.value = false
      getList()
    })
  })
}

function submitImpactMark() {
  proxy.$refs.impactRef.validate((valid) => {
    if (!valid) return
    markWorkOrderDesignImpact({
      orderId: currentImpactOrderId.value,
      impactNote: impactForm.value.impactNote
    }).then(() => {
      ElMessage.success('设变影响已标记')
      impactOpen.value = false
      handleQuery()
    })
  })
}

function submitReschedule() {
  proxy.$refs.rescheduleRef.validate((valid) => {
    if (!valid) return
    submitRescheduleRequest({
      orderId: currentRescheduleOrderId.value,
      requestReason: rescheduleForm.value.requestReason
    }).then(() => {
      ElMessage.success('重排申请已提交')
      rescheduleOpen.value = false
      handleQuery()
    })
  })
}

function submitRework() {
  proxy.$refs.reworkRef.validate((valid) => {
    if (!valid) return
    createReworkWorkOrder({
      orderId: currentReworkOrderId.value,
      reworkReason: reworkForm.value.reworkReason,
      planQuantity: reworkForm.value.planQuantity,
      remark: reworkForm.value.remark
    }).then((response) => {
      ElMessage.success(`返工工单已创建：${response.data.reworkOrderNo}`)
      reworkOpen.value = false
      handleQuery()
    })
  })
}

function submitRescheduleHandle() {
  proxy.$refs.rescheduleHandleRef.validate((valid) => {
    if (!valid) return
    handleRescheduleRequest({
      orderId: currentRescheduleHandleOrderId.value,
      processedNote: rescheduleHandleForm.value.processedNote,
      scheduleId: rescheduleHandleForm.value.scheduleId,
      scheduleNo: rescheduleHandleForm.value.scheduleNo,
      scheduleBatchNo: rescheduleHandleForm.value.scheduleBatchNo,
      scheduleVersion: rescheduleHandleForm.value.scheduleVersion,
      equipmentId: rescheduleHandleForm.value.equipmentId,
      equipmentNo: rescheduleHandleForm.value.equipmentNo,
      equipmentName: rescheduleHandleForm.value.equipmentName,
      workerId: rescheduleHandleForm.value.workerId,
      workerName: rescheduleHandleForm.value.workerName,
      planStartTime: rescheduleHandleForm.value.planStartTime,
      planEndTime: rescheduleHandleForm.value.planEndTime
    }).then((response) => {
      const newOrderNo = response.data?.newOrderNo
      const remainingQuantity = response.data?.remainingQuantity
      ElMessage.success(newOrderNo ? `重排申请已处理，已生成新工单：${newOrderNo}${remainingQuantity ? `（剩余数量 ${remainingQuantity}）` : ''}` : '重排申请已处理')
      rescheduleHandleOpen.value = false
      handleQuery()
    })
  })
}

onMounted(() => {
  applyDefaultPendingQuery()
  handleQuery()
})

watch(
  () => reportForm.value.reportType,
  () => {
    if (!reportOpen.value) {
      return
    }
    applyReportQuantityDefaults()
    proxy.$refs.reportRef?.clearValidate?.(['reportQuantity', 'qualifiedQuantity', 'unqualifiedQuantity'])
  }
)

watch(
  () => [reportForm.value.reportQuantity, reportForm.value.qualifiedQuantity, reportForm.value.unqualifiedQuantity],
  () => {
    if (!reportOpen.value || ![2, 3].includes(Number(reportForm.value.reportType))) {
      return
    }
    proxy.$refs.reportRef?.validateField?.(['reportQuantity', 'qualifiedQuantity', 'unqualifiedQuantity'])
  }
)

onActivated(() => {
  if (skipInitialActivated) {
    skipInitialActivated = false
    return
  }
  applyDefaultPendingQuery()
  handleQuery()
})
</script>

<style scoped>
.work-order-table :deep(.el-table__header .cell) {
  white-space: nowrap;
}

.work-order-table :deep(.el-table__body td .cell) {
  white-space: nowrap;
  word-break: normal;
  overflow: hidden;
  text-overflow: ellipsis;
}

.work-order-table :deep(.full-text-column .cell) {
  white-space: normal;
  word-break: break-all;
  overflow: visible;
  text-overflow: clip;
  line-height: 1.5;
}

.candidate-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.summary-item {
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fafafa;
}

.summary-item span {
  display: block;
  margin-bottom: 6px;
  color: #667085;
  font-size: 12px;
}

.summary-item strong {
  color: #1f2d3d;
  font-size: 20px;
  font-weight: 600;
}

.candidate-summary-note {
  margin-bottom: 12px;
  color: #667085;
  font-size: 13px;
}

.detail-dialog-body {
  max-height: 68vh;
  overflow-y: auto;
  padding-right: 8px;
}
</style>
