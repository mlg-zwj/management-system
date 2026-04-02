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
          <el-option label="暂停" :value="2" />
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
        <el-button type="warning" plain icon="Upload" :disabled="single" @click="openWritebackDialog()" v-hasPermi="['production:workOrder:edit']">排产回写</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="CircleClose" :disabled="single" @click="openFailureDialog()" v-hasPermi="['production:workOrder:edit']">排产失败</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Warning" :disabled="single" @click="openRepairDialog()" v-hasPermi="['production:workOrder:edit']">发起整修</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="primary" plain icon="DataAnalysis" :disabled="single" @click="openImpactDialog()" v-hasPermi="['production:workOrder:query']">设变影响</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="RefreshRight" :disabled="single" @click="openRescheduleDialog()" v-hasPermi="['production:workOrder:edit']">重排申请</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Check" :disabled="single" @click="openRescheduleHandleDialog()" v-hasPermi="['production:workOrder:edit']">处理重排</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="DocumentCopy" :disabled="single" @click="openReworkDialog()" v-hasPermi="['production:workOrder:edit']">返工工单</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['production:workOrder:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['production:workOrder:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="handleQuery" />
    </el-row>

    <el-table v-loading="loading" :data="workOrderList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="工单号" align="center" prop="orderNo" width="150" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
      <el-table-column label="零件编号" align="center" prop="partNo" width="120" />
      <el-table-column label="零件名称" align="center" prop="partName" width="120" />
      <el-table-column label="工艺" align="center" prop="processName" width="120" />
      <el-table-column label="工序" align="center" prop="operationName" width="120" />
      <el-table-column label="顺序" align="center" prop="operationSequence" width="70" />
      <el-table-column label="排产状态" align="center" prop="scheduleStatus" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.scheduleStatus === 0" type="warning">待排产</el-tag>
          <el-tag v-else-if="scope.row.scheduleStatus === 1" type="success">已排产</el-tag>
          <el-tag v-else-if="scope.row.scheduleStatus === 2" type="danger">排产失败</el-tag>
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
      <el-table-column label="计划数量" align="center" prop="planQuantity" width="90" />
      <el-table-column label="完成数量" align="center" prop="completedQuantity" width="90" />
      <el-table-column label="进度" align="center" prop="progress" width="90">
        <template #default="scope">
          <span>{{ scope.row.progress || 0 }}%</span>
        </template>
      </el-table-column>
      <el-table-column label="执行状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="info">待开工</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">进行中</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="warning">暂停</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else-if="scope.row.status === 4" type="danger">已取消</el-tag>
          <el-tag v-else type="info">未设置</el-tag>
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
      <el-table-column label="计划工时" align="center" prop="planHours" width="90" />
      <el-table-column label="要求完成" align="center" prop="requiredEndTime" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.requiredEndTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="优先级" align="center" prop="priority" width="80" />
      <el-table-column label="冲突原因" align="center" prop="conflictReason" min-width="160" :show-overflow-tooltip="true" />
      <el-table-column label="操作" align="center" width="240">
        <template #default="scope">
          <el-button link type="primary" icon="EditPen" @click="openReportDialog(scope.row)" v-if="scope.row.scheduleStatus === 1 && scope.row.status !== 3 && scope.row.status !== 4">报工</el-button>
          <el-button link type="danger" icon="Warning" @click="openRepairDialog(scope.row)">整修</el-button>
          <el-button link type="primary" icon="DataAnalysis" @click="openImpactDialog(scope.row)">设变</el-button>
          <el-button link type="warning" icon="RefreshRight" @click="openRescheduleDialog(scope.row)">重排</el-button>
          <el-button link type="success" icon="Check" @click="openRescheduleHandleDialog(scope.row)" v-if="scope.row.rescheduleRequestStatus === 1">处理</el-button>
          <el-button link type="info" icon="DocumentCopy" @click="openReworkDialog(scope.row)">返工</el-button>
          <el-button link type="primary" icon="Upload" @click="openWritebackDialog(scope.row)" v-hasPermi="['production:workOrder:edit']">回写</el-button>
          <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['production:workOrder:edit']">修改</el-button>
          <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['production:workOrder:remove']">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="生成待排产工单（按零件 BOM 齐套）" v-model="generateOpen" width="1080px" append-to-body>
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
        <el-table-column label="数量" align="center" prop="partQuantity" width="80" />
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
        <el-form-item label="工序名称"><el-input v-model="form.operationName" disabled /></el-form-item>
        <el-form-item label="实际开始"><el-input :model-value="parseTime(form.actualStartTime)" disabled /></el-form-item>
        <el-form-item label="实际结束"><el-input :model-value="parseTime(form.actualEndTime)" disabled /></el-form-item>
        <el-form-item label="计划数量" prop="planQuantity"><el-input-number v-model="form.planQuantity" :min="0" :precision="0" style="width: 100%" /></el-form-item>
        <el-form-item label="计划工时" prop="planHours"><el-input-number v-model="form.planHours" :min="0" :precision="1" style="width: 100%" /></el-form-item>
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
        <el-form-item label="报工类型" prop="reportType">
          <el-radio-group v-model="reportForm.reportType">
            <el-radio :label="1">开工</el-radio>
            <el-radio :label="2">报工</el-radio>
            <el-radio :label="3">完工</el-radio>
            <el-radio :label="4">暂停</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="报工数量" prop="reportQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.qualifiedQuantity" :min="0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="不合格数量" prop="unqualifiedQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.unqualifiedQuantity" :min="0" :precision="0" style="width: 100%" />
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

    <el-dialog title="发起整修单" v-model="repairOpen" width="620px" append-to-body>
      <el-form ref="repairRef" :model="repairForm" :rules="repairRules" label-width="110px">
        <el-form-item label="异常环节" prop="abnormalStage">
          <el-select v-model="repairForm.abnormalStage" style="width: 100%">
            <el-option label="设计" :value="1" />
            <el-option label="采购" :value="2" />
            <el-option label="加工" :value="3" />
            <el-option label="组装" :value="4" />
            <el-option label="试模" :value="5" />
            <el-option label="工艺改善" :value="6" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常类型" prop="abnormalType"><el-input v-model="repairForm.abnormalType" /></el-form-item>
        <el-form-item label="优先级" prop="priority"><el-input-number v-model="repairForm.priority" :min="1" :max="5" style="width: 100%" /></el-form-item>
        <el-form-item label="异常描述" prop="abnormalDesc"><el-input v-model="repairForm.abnormalDesc" type="textarea" :rows="4" /></el-form-item>
        <el-form-item label="备注" prop="remark"><el-input v-model="repairForm.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitRepair">确 定</el-button>
          <el-button @click="repairOpen = false">取 消</el-button>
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
import { computed, getCurrentInstance, reactive, ref, toRefs } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { analyzeWorkOrderDesignImpact, createRepairFromWorkOrder, createReworkWorkOrder, delWorkOrder, generateWorkOrder, getWorkOrder, handleRescheduleRequest, listPendingScheduleWorkOrder, listWorkOrder, listWorkOrderCandidates, markWorkOrderDesignImpact, submitRescheduleRequest, updateWorkOrder, writebackSchedule, writebackScheduleFailure } from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const loading = ref(true)
const candidateLoading = ref(false)
const showSearch = ref(true)
const total = ref(0)
const single = ref(true)
const multiple = ref(true)
const ids = ref([])
const candidateIds = ref([])
const workOrderList = ref([])
const candidateList = ref([])
const generateOpen = ref(false)
const editOpen = ref(false)
const writebackOpen = ref(false)
const failureOpen = ref(false)
const reportOpen = ref(false)
const repairOpen = ref(false)
const impactOpen = ref(false)
const rescheduleOpen = ref(false)
const reworkOpen = ref(false)
const rescheduleHandleOpen = ref(false)
const title = ref('')
const currentWritebackIds = ref([])
const currentFailureIds = ref([])
const currentRepairOrderId = ref(undefined)
const currentImpactOrderId = ref(undefined)
const currentRescheduleOrderId = ref(undefined)
const currentReworkOrderId = ref(undefined)
const currentRescheduleHandleOrderId = ref(undefined)
const impactData = ref(null)
const candidatePendingPoolTotal = ref(0)
const candidateSelectableCount = computed(() => candidateList.value.filter((item) => item.selectable).length)
const candidateBlockedCount = computed(() => candidateList.value.filter((item) => !item.selectable).length)
const candidateExpectedWorkOrderCount = computed(() => {
  return candidateList.value
    .filter((item) => item.selectable)
    .reduce((sum, item) => sum + Number(item.operationCount || 0), 0)
})
const candidateSelectedExpectedWorkOrderCount = computed(() => {
  const selectedSet = new Set(candidateIds.value)
  return candidateList.value
    .filter((item) => selectedSet.has(item.partId))
    .reduce((sum, item) => sum + Number(item.operationCount || 0), 0)
})
const candidateSummaryVisible = computed(() => {
  return candidateList.value.length > 0 || candidatePendingPoolTotal.value > 0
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
      title: '已展示当前可生成工单的零件；生成后将按零件工艺展开待排产工单。',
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
  return `对账口径：可生成零件数 = ${candidateSelectableCount.value}；预计生成工单数 = 可生成零件工序数汇总 ${candidateExpectedWorkOrderCount.value}；当前待排产池工单数 = ${candidatePendingPoolTotal.value}。`
})

const data = reactive({
  queryParams: { pageNum: 1, pageSize: 10, orderNo: undefined, moldNo: undefined, scheduleStatus: 0 },
  candidateQuery: { moldNo: undefined, partNo: undefined, partName: undefined },
  form: {},
  writebackForm: {},
  failureForm: {},
  reportForm: {},
  repairForm: {},
  impactForm: {},
  rescheduleForm: {},
  reworkForm: {},
  rescheduleHandleForm: {},
  rules: { planQuantity: [{ required: true, message: '计划数量不能为空', trigger: 'blur' }] },
  writebackRules: {
    scheduleNo: [{ required: true, message: '排产单号不能为空', trigger: 'blur' }],
    scheduleBatchNo: [{ required: true, message: '排产批次不能为空', trigger: 'blur' }]
  },
  failureRules: {
    conflictReason: [{ required: true, message: '冲突原因不能为空', trigger: 'blur' }]
  },
  reportRules: {
    reportType: [{ required: true, message: '报工类型不能为空', trigger: 'change' }]
  },
  repairRules: {
    abnormalStage: [{ required: true, message: '异常环节不能为空', trigger: 'change' }],
    abnormalDesc: [{ required: true, message: '异常描述不能为空', trigger: 'blur' }]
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

const { queryParams, candidateQuery, form, writebackForm, failureForm, reportForm, repairForm, impactForm, rescheduleForm, reworkForm, rescheduleHandleForm, rules, writebackRules, failureRules, reportRules, repairRules, impactRules, rescheduleRules, reworkRules, rescheduleHandleRules } = toRefs(data)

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

function resetQuery() {
  proxy.resetForm('queryRef')
  queryParams.value.scheduleStatus = undefined
  handleQuery()
}

function resetCandidateQuery() {
  proxy.resetForm('candidateQueryRef')
  getCandidateList()
}

function handleSelectionChange(selection) {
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
  form.value = { id: undefined, orderNo: undefined, moldNo: undefined, partName: undefined, operationName: undefined, planQuantity: 1, planHours: 0, priority: 3, requiredEndTime: undefined, remark: undefined }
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
    reportType: 2,
    reportQuantity: undefined,
    qualifiedQuantity: undefined,
    unqualifiedQuantity: 0,
    workHours: undefined,
    remark: undefined
  }
}

function resetRepairForm() {
  repairForm.value = {
    orderId: undefined,
    abnormalStage: 3,
    abnormalType: undefined,
    abnormalDesc: undefined,
    priority: 1,
    repairLevel: 1,
    remark: undefined
  }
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
  const workOrderId = row?.id || ids.value[0]
  if (!workOrderId) return
  getWorkOrder(workOrderId).then((response) => {
    form.value = response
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
  resetReportForm()
  reportForm.value.orderId = row.id
  reportForm.value.orderNo = row.orderNo
  reportOpen.value = true
}

function openRepairDialog(row) {
  const orderId = row ? row.id : ids.value[0]
  if (!orderId) return
  currentRepairOrderId.value = orderId
  resetRepairForm()
  repairForm.value.orderId = orderId
  repairOpen.value = true
}

function openImpactDialog(row) {
  const orderId = row ? row.id : ids.value[0]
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
  const orderId = row ? row.id : ids.value[0]
  if (!orderId) return
  currentRescheduleOrderId.value = orderId
  resetRescheduleForm()
  rescheduleForm.value.orderId = orderId
  rescheduleOpen.value = true
}

function openReworkDialog(row) {
  const orderId = row ? row.id : ids.value[0]
  if (!orderId) return
  currentReworkOrderId.value = orderId
  resetReworkForm()
  reworkForm.value.orderId = orderId
  reworkOpen.value = true
}

function openRescheduleHandleDialog(row) {
  const orderId = row ? row.id : ids.value[0]
  if (!orderId) return
  currentRescheduleHandleOrderId.value = orderId
  resetRescheduleHandleForm()
  rescheduleHandleForm.value.orderId = orderId
  if (row?.rescheduleProcessedNote) {
    rescheduleHandleForm.value.processedNote = row.rescheduleProcessedNote
  }
  if (row) {
    rescheduleHandleForm.value.scheduleId = row.scheduleId
    rescheduleHandleForm.value.scheduleNo = row.scheduleNo
    rescheduleHandleForm.value.scheduleBatchNo = row.scheduleBatchNo
    rescheduleHandleForm.value.scheduleVersion = row.scheduleVersion
    rescheduleHandleForm.value.equipmentId = row.equipmentId
    rescheduleHandleForm.value.equipmentNo = row.equipmentNo
    rescheduleHandleForm.value.equipmentName = row.equipmentName
    rescheduleHandleForm.value.workerId = row.workerId
    rescheduleHandleForm.value.workerName = row.workerName
    rescheduleHandleForm.value.planStartTime = row.planStartTime
    rescheduleHandleForm.value.planEndTime = row.planEndTime
  }
  rescheduleHandleOpen.value = true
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

function submitRepair() {
  proxy.$refs.repairRef.validate((valid) => {
    if (!valid) return
    createRepairFromWorkOrder({
      orderId: currentRepairOrderId.value,
      abnormalStage: repairForm.value.abnormalStage,
      abnormalType: repairForm.value.abnormalType,
      abnormalDesc: repairForm.value.abnormalDesc,
      priority: repairForm.value.priority,
      repairLevel: repairForm.value.repairLevel,
      remark: repairForm.value.remark
    }).then((response) => {
      ElMessage.success(`整修单已创建：${response.data.repairOrderNo}`)
      repairOpen.value = false
      handleQuery()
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
    }).then(() => {
      ElMessage.success('重排申请已处理')
      rescheduleHandleOpen.value = false
      handleQuery()
    })
  })
}

handleQuery()
</script>

<style scoped>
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
</style>
