<template>
  <div class="app-container work-order-page">
    <el-card shadow="never" class="board-hero">
      <div class="board-hero-content">
        <div>
          <div class="board-title">工单管理</div>
          <div class="board-subtitle">聚焦工单状态、执行、异常与齐套情况，用于跟踪工单闭环和补单判断。</div>
        </div>
        <div class="board-actions">
          <el-button icon="Grid" @click="openGenerateWorkspace" v-hasPermi="['production:workOrder:query']">生成工作台</el-button>
          <el-button type="primary" icon="Plus" @click="openGenerateDialog" v-hasPermi="['production:workOrder:add']">生成工单</el-button>
          <el-button icon="Refresh" @click="refreshWorkOrderPage">刷新</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" class="board-stat-row" v-loading="boardLoading && !hasBoardSnapshot">
      <el-col :xs="24" :sm="12" :lg="6" v-for="item in workOrderBoardCards" :key="item.key">
        <el-card shadow="never" class="board-stat-card">
          <div class="board-stat-label">{{ item.label }}</div>
          <div class="board-stat-value" :class="item.tone">{{ item.value }}</div>
          <div class="board-stat-foot">{{ item.foot }}</div>
        </el-card>
      </el-col>
    </el-row>

    <div class="toolbar-bar mb8">
      <div class="toolbar-actions-left">
        <el-button type="primary" plain icon="Plus" @click="openGenerateDialog" v-hasPermi="['production:workOrder:add']">生成工单</el-button>
        <el-button type="danger" plain icon="Warning" :disabled="repairDisabled" @click="openRepairDialog()" v-hasPermi="['production:workOrder:edit']">发起整修</el-button>
        <el-button type="warning" plain icon="RefreshRight" :disabled="rescheduleApplyDisabled" @click="openRescheduleDialog()" v-hasPermi="['production:workOrder:edit']">重排申请</el-button>
        <el-button type="primary" plain icon="Edit" :disabled="reportDisabled" @click="openReportDialog()" v-hasPermi="['production:workReport:add']">报工</el-button>
        <el-button type="primary" plain icon="Document" :disabled="single" @click="openElectronicOrderDialog()" v-hasPermi="['production:workOrder:query']">电子工单</el-button>
        <el-button type="success" plain icon="Edit" :disabled="updateDisabled" @click="handleUpdate()" v-hasPermi="['production:workOrder:edit']">修改</el-button>
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['production:workOrder:remove']">删除</el-button>
        <el-button type="info" plain icon="View" :disabled="single" @click="openDetailDialog()" v-hasPermi="['production:workOrder:query']">详细</el-button>
      </div>
      <div class="toolbar-actions-right">
        <el-form :model="queryParams" ref="queryRef" :inline="true" class="toolbar-search-form">
          <el-form-item label="关键词" prop="orderNo">
            <el-input v-model="queryParams.orderNo" placeholder="工单号 / 项目号 / 模具号 / 零件号" clearable style="width: 240px" @keyup.enter="handleQuery" />
          </el-form-item>
          <el-form-item label="事件类型" prop="eventType">
            <el-select v-model="queryParams.eventType" clearable style="width: 140px" @change="handleQuery">
              <el-option label="全部" :value="undefined" />
              <el-option label="开工" value="start" />
              <el-option label="完工" value="finish" />
              <el-option label="质检" value="quality" />
              <el-option label="暂停" value="pause" />
              <el-option label="重排" value="reschedule" />
              <el-option label="整修" value="repair" />
            </el-select>
          </el-form-item>
          <el-form-item label="当前状态" prop="status">
            <el-select v-model="queryParams.status" clearable style="width: 140px" @change="handleQuery">
              <el-option label="全部" :value="undefined" />
              <el-option label="待开工" :value="0" />
              <el-option label="进行中" :value="1" />
              <el-option label="暂停" :value="2" />
              <el-option label="已完成" :value="3" />
              <el-option label="已关闭" :value="4" />
              <el-option label="待质检" :value="5" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button icon="Refresh" @click="resetQuery">重置</el-button>
          </el-form-item>
        </el-form>
      </div>
    </div>

    <el-table
      ref="workOrderTableRef"
      class="work-order-table"
      v-loading="loading"
      :data="workOrderTreeFlatRows"
      row-key="rowKey"
      :row-class-name="workOrderTreeRowClassName"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="48" align="center" :selectable="workOrderTreeRowSelectable" />
      <el-table-column label="项目编号" align="center" min-width="150" show-overflow-tooltip>
        <template #default="{ row }">
          <div v-if="row.rowType === 'project'" class="work-order-tree-cell work-order-tree-cell--group">
            <el-button
              v-if="workOrderTreeCanExpand(row)"
              class="work-order-tree-toggle"
              text
              @click.stop="toggleWorkOrderTreeRow(row)"
            >
              <el-icon>
                <ArrowDown v-if="workOrderTreeIsExpanded(row)" />
                <ArrowRight v-else />
              </el-icon>
            </el-button>
            <span v-else class="work-order-tree-toggle-spacer"></span>
            <span class="work-order-tree-main">{{ row.projectNo || '-' }}</span>
            <span class="work-order-tree-toggle-spacer"></span>
          </div>
          <span v-else>{{ row.rowType === 'order' ? row.projectNo || '-' : '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="模具编号" align="center" min-width="150" show-overflow-tooltip>
        <template #default="{ row }">
          <div v-if="row.rowType === 'mold'" class="work-order-tree-cell work-order-tree-cell--group">
            <el-button
              v-if="workOrderTreeCanExpand(row)"
              class="work-order-tree-toggle"
              text
              @click.stop="toggleWorkOrderTreeRow(row)"
            >
              <el-icon>
                <ArrowDown v-if="workOrderTreeIsExpanded(row)" />
                <ArrowRight v-else />
              </el-icon>
            </el-button>
            <span v-else class="work-order-tree-toggle-spacer"></span>
            <span class="work-order-tree-main">{{ row.moldNo || '-' }}</span>
            <span class="work-order-tree-toggle-spacer"></span>
          </div>
          <span v-else>{{ row.rowType === 'order' ? row.moldNo || '-' : '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="工单号" align="center" min-width="170" show-overflow-tooltip>
        <template #default="{ row }">
          <span>{{ row.rowType === 'order' ? row.orderNo || '-' : '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="模具类型" align="center" min-width="96">
        <template #default="{ row }">
          <el-tag v-if="row.moldType" :type="moldTypeTag(row.moldType)">{{ moldTypeLabel(row.moldType) }}</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="零件编号" align="center" min-width="90" show-overflow-tooltip>
        <template #default="{ row }">{{ row.rowType === 'order' ? row.partNo || '-' : '-' }}</template>
      </el-table-column>
      <el-table-column label="零件数量" align="center" width="84">
        <template #default="{ row }">{{ row.rowType === 'order' ? formatDisplayValue(row.partQuantity) : formatDisplayValue(row.partQuantity) }}</template>
      </el-table-column>
      <el-table-column label="计划数量" align="center" width="84">
        <template #default="{ row }">{{ formatDisplayValue(row.planQuantity) }}</template>
      </el-table-column>
      <el-table-column label="完成数量" align="center" width="84">
        <template #default="{ row }">{{ formatDisplayValue(row.completedQuantity) }}</template>
      </el-table-column>
      <el-table-column label="合格数量" align="center" width="84">
        <template #default="{ row }">{{ formatDisplayValue(row.qualifiedQuantity) }}</template>
      </el-table-column>
      <el-table-column label="执行状态" align="center" min-width="86">
        <template #default="{ row }">
          <template v-if="row.rowType === 'order'">
            <el-tag v-if="row.status === 0" type="info">待开工</el-tag>
            <el-tag v-else-if="row.status === 1" type="primary">进行中</el-tag>
            <el-tag v-else-if="row.status === 2" type="warning">暂停</el-tag>
            <el-tag v-else-if="row.status === 3" type="success">已完成</el-tag>
            <el-tag v-else-if="row.status === 4" type="danger">已关闭</el-tag>
            <el-tag v-else-if="row.status === 5" type="warning">待质检</el-tag>
            <el-tag v-else type="info">未设置</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="异常状态" align="center" min-width="86">
        <template #default="{ row }">
          <template v-if="row.rowType === 'order'">
            <el-tag v-if="row.abnormalStatus === 1" type="danger">异常挂起</el-tag>
            <el-tag v-else-if="row.abnormalStatus === 4" type="warning">申请重排</el-tag>
            <el-tag v-else type="success">正常</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="计划开始" align="center" min-width="118" show-overflow-tooltip>
        <template #default="{ row }">
          <el-tooltip v-if="row.rowType === 'order'" :content="formatDateTime(resolvePlanStartTime(row))" placement="top">
            <span>{{ formatDate(resolvePlanStartTime(row)) }}</span>
          </el-tooltip>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="实际开始" align="center" min-width="118" show-overflow-tooltip>
        <template #default="{ row }">
          <el-tooltip v-if="row.rowType === 'order'" :content="formatDateTime(row.actualStartTime)" placement="top">
            <span>{{ formatDate(row.actualStartTime) }}</span>
          </el-tooltip>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="实际结束" align="center" min-width="118" show-overflow-tooltip>
        <template #default="{ row }">
          <el-tooltip v-if="row.rowType === 'order'" :content="formatDateTime(row.actualEndTime)" placement="top">
            <span>{{ formatDate(row.actualEndTime) }}</span>
          </el-tooltip>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" fixed="right" width="220">
        <template #default="{ row }">
          <template v-if="row.rowType === 'order'">
            <el-button link type="primary" @click="handleExecutionDetail(row)" v-hasPermi="['production:workOrder:query']">执行详情</el-button>
            <el-button link type="primary" @click="openElectronicOrderDialog(row)" v-hasPermi="['production:workOrder:query']">电子工单</el-button>
            <el-button link type="danger" @click="handleDelete(row)" v-hasPermi="['production:workOrder:remove']">删除</el-button>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="workOrderGroupTotal > 0" :total="workOrderGroupTotal" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="handlePageChange" />

    <el-dialog title="工单详情" v-model="detailOpen" width="960px" append-to-body>
      <div v-loading="detailLoading" class="detail-dialog-body">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="工单号">{{ formatDisplayValue(detailForm.orderNo) }}</el-descriptions-item>
          <el-descriptions-item label="项目编号">{{ formatDisplayValue(detailForm.projectNo) }}</el-descriptions-item>
          <el-descriptions-item label="来源类型">{{ formatDisplayValue(detailForm.sourceType) }}</el-descriptions-item>
          <el-descriptions-item label="模具编号">{{ formatDisplayValue(detailForm.moldNo) }}</el-descriptions-item>
          <el-descriptions-item label="模具名称">{{ formatDisplayValue(detailForm.moldName) }}</el-descriptions-item>
          <el-descriptions-item label="模具类型">{{ moldTypeLabel(detailForm.moldType) }}</el-descriptions-item>
          <el-descriptions-item label="零件编号">{{ formatDisplayValue(detailForm.partNo) }}</el-descriptions-item>
          <el-descriptions-item label="零件名称">{{ formatDisplayValue(detailForm.partName) }}</el-descriptions-item>
          <el-descriptions-item label="零件数量">{{ formatDisplayValue(detailForm.partQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="计划数量">{{ formatDisplayValue(detailForm.planQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="工艺">{{ formatDisplayValue(detailForm.processName) }}</el-descriptions-item>
          <el-descriptions-item label="执行状态">{{ formatWorkOrderStatus(detailForm.status) }}</el-descriptions-item>
          <el-descriptions-item label="排产单号">{{ formatDisplayValue(detailForm.scheduleNo) }}</el-descriptions-item>
          <el-descriptions-item label="BOM版本">{{ formatDisplayValue(detailForm.bomVersion) }}</el-descriptions-item>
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
          <el-descriptions-item label="异常状态">{{ formatAbnormalStatus(detailForm.abnormalStatus) }}</el-descriptions-item>
          <el-descriptions-item label="冲突原因" :span="2">{{ formatDisplayValue(detailForm.conflictReason) }}</el-descriptions-item>
          <el-descriptions-item label="整修单号">{{ formatDisplayValue(detailForm.repairOrderNo) }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">{{ formatDisplayValue(detailForm.remark) }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(detailForm.createdAt) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDateTime(detailForm.updatedAt) }}</el-descriptions-item>
        </el-descriptions>

        <el-divider content-position="left">物料预占来源</el-divider>
        <div class="detail-reservation-summary">
          <span>预占记录 {{ detailMaterialReservations.length }} 条</span>
          <span>活动中 {{ activeMaterialReservationCount }} 条</span>
          <span>已释放 {{ releasedMaterialReservationCount }} 条</span>
        </div>
        <el-table v-if="detailMaterialReservations.length" :data="detailMaterialReservations" size="small" border class="detail-reservation-table">
          <el-table-column label="物料编号" align="center" prop="materialNo" min-width="110" show-overflow-tooltip />
          <el-table-column label="物料名称" align="center" prop="materialName" min-width="130" show-overflow-tooltip />
          <el-table-column label="预占数量" align="center" prop="reservedQuantity" width="100" />
          <el-table-column label="释放数量" align="center" prop="releasedQuantity" width="100" />
          <el-table-column label="归属方式" align="center" min-width="100">
            <template #default="scope">{{ formatOwnershipMode(scope.row.ownershipModeSnapshot) }}</template>
          </el-table-column>
          <el-table-column label="来源说明" align="center" min-width="100">
            <template #default="scope">{{ scope.row.allocationSourceLabel || formatAllocationSourceType(scope.row.allocationSourceType) }}</template>
          </el-table-column>
          <el-table-column label="目标类型" align="center" min-width="110">
            <template #default="scope">{{ scope.row.targetRequirementTypeLabel || formatRequirementType(scope.row.targetRequirementType) }}</template>
          </el-table-column>
          <el-table-column label="目标对象" align="center" prop="targetDisplayName" min-width="160" show-overflow-tooltip />
          <el-table-column label="释放原因" align="center" prop="releaseReason" min-width="120" show-overflow-tooltip />
          <el-table-column label="批次号" align="center" prop="batchNo" min-width="100" show-overflow-tooltip />
          <el-table-column label="状态" align="center" width="90">
            <template #default="scope">
              <el-tag :type="reservationStatusTagType(scope.row)">
                {{ formatReservationStatus(scope.row) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="释放时间" align="center" min-width="150">
            <template #default="scope">{{ formatDateTime(scope.row.releasedAt) }}</template>
          </el-table-column>
          <el-table-column label="释放原因" align="center" prop="releaseReason" min-width="160" show-overflow-tooltip />
        </el-table>
        <el-empty v-else description="当前工单暂无物料预占记录" :image-size="72" />
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="detailOpen = false">关 闭</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="electronicOrderOpen" width="90vw" append-to-body class="electronic-order-dialog" @closed="handleElectronicOrderClosed">
      <template #header>
        <div class="electronic-order-header">
          <div>
            <div class="electronic-order-title">工单预览/导出</div>
            <div class="electronic-order-subtitle">默认预览生产流转单，系统档案版后续接入。</div>
          </div>
          <div class="electronic-order-header-actions">
            <el-button icon="Refresh" :loading="electronicOrderLoading" @click="refreshElectronicOrderDialog">刷新</el-button>
            <el-button icon="Link" :disabled="!electronicOrderForm.qrCode.url" @click="openElectronicOrderScanPage">跳转页面</el-button>
            <el-button icon="FolderOpened" @click="openElectronicOrderNcAttachmentDialog">NC程序单附件</el-button>
            <el-dropdown trigger="click" @command="handleElectronicOrderExportCommand">
              <el-button type="primary" icon="Download">导出 Excel</el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="production_traveler">生产流转版</el-dropdown-item>
                  <el-dropdown-item command="system_archive">电子工单系统档案</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <el-button icon="Document" @click="exportElectronicOrderPdf">导出 PDF</el-button>
          </div>
        </div>
      </template>
      <div v-loading="electronicOrderLoading" class="electronic-order-body">
        <el-tabs v-model="electronicOrderPreviewTab" class="electronic-order-preview-tabs">
          <el-tab-pane label="生产流转单" name="traveler">
            <div class="traveler-preview">
              <table class="traveler-preview-table">
                <colgroup>
                  <col v-for="index in 23" :key="`traveler-col-${index}`" class="traveler-even-col" />
                </colgroup>
                <tbody>
                  <tr class="traveler-title-row">
                    <td colspan="4" class="traveler-brand">RUILIJIE Metal</td>
                    <td colspan="16" class="traveler-title">生产流转单-{{ travelerPreviewTitleSuffix }}</td>
                    <td colspan="3" rowspan="6" class="traveler-qr-cell">
                      <div class="traveler-qr-box">
                        <img v-if="electronicOrderQrDataUrl" :src="electronicOrderQrDataUrl" alt="工单二维码" />
                        <span v-else>二维码</span>
                      </div>
                    </td>
                  </tr>
                  <tr>
                    <td colspan="2" class="traveler-label">工单号</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.orderNo) }}</td>
                    <td colspan="2" class="traveler-label">项目号</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.projectNo) }}</td>
                    <td colspan="2" class="traveler-label">模具号</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.moldNo) }}</td>
                    <td colspan="2" class="traveler-label">零件号</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.partNo) }}</td>
                    <td colspan="2" class="traveler-label">零件名称</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.partName) }}</td>
                  </tr>
                  <tr>
                    <td colspan="2" class="traveler-label">图纸版本</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.drawingVersion) }}</td>
                    <td colspan="2" class="traveler-label">材料</td>
                    <td colspan="2">{{ travelerPrimaryMaterialName }}</td>
                    <td colspan="2" class="traveler-label">数量</td>
                    <td colspan="2">{{ formatElectronicOrderNumber(electronicOrderForm.workOrder.planQuantity) || '--' }}</td>
                    <td colspan="2" class="traveler-label">毛坯规格</td>
                    <td colspan="2">{{ travelerPrimaryMaterialSpec }}</td>
                    <td colspan="2" class="traveler-label">派工人</td>
                    <td colspan="2">{{ travelerDispatcherName }}</td>
                  </tr>
                  <tr>
                    <td colspan="2" class="traveler-label">派工日期</td>
                    <td colspan="2">{{ formatDateTime(electronicOrderForm.templateInfo.generatedAt) }}</td>
                    <td colspan="2" class="traveler-label">要求完成</td>
                    <td colspan="2">{{ formatDateTime(electronicOrderForm.workOrder.requiredEndTime) }}</td>
                    <td colspan="2" class="traveler-label">整修单号</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.repairOrderNo || '无') }}</td>
                    <td colspan="2" class="traveler-label">优先级</td>
                    <td colspan="2">{{ formatDisplayValue(electronicOrderForm.workOrder.priority) }}</td>
                    <td colspan="4"></td>
                  </tr>
                  <tr>
                    <td colspan="2" class="traveler-label">附件</td>
                    <td colspan="18"></td>
                  </tr>
                  <tr>
                    <td colspan="2" class="traveler-label">加工/质量要求</td>
                    <td colspan="18">{{ travelerQualityRequirement }}</td>
                  </tr>
                  <tr class="traveler-section-row"><td colspan="23">一、物料确认</td></tr>
                  <tr class="traveler-table-header">
                    <td>序号</td><td colspan="2">物料编号</td><td>物料名称</td><td colspan="3">规格/用途</td><td>材质</td><td>需求</td><td>实领</td><td colspan="2">批次号</td><td colspan="2">仓库/库位</td><td>领料人</td><td>确认人</td><td colspan="3">领料日期</td><td colspan="4">备注</td>
                  </tr>
                  <tr v-for="row in travelerMaterialPreviewRows" :key="`mat-${row.__previewIndex}`">
                    <td>{{ row.index || row.__previewIndex }}</td>
                    <td colspan="2">{{ formatDisplayValue(row.materialNo) }}</td>
                    <td>{{ formatDisplayValue(row.materialName) }}</td>
                    <td colspan="3">{{ formatDisplayValue(row.specification) }}</td>
                    <td>{{ formatDisplayValue(row.materialName) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.requiredQuantity) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.issuedQuantity) }}</td>
                    <td colspan="2">{{ formatDisplayValue(row.batchNo) }}</td>
                    <td colspan="2">{{ formatDisplayValue(row.warehouse) }}</td>
                    <td>{{ formatDisplayValue(row.issuerName) }}</td>
                    <td>{{ formatDisplayValue(row.confirmerName) }}</td>
                    <td colspan="3">{{ formatDate(row.issuedAt) }}</td>
                    <td colspan="4">{{ travelerMaterialRemark(row) }}</td>
                  </tr>
                  <tr class="traveler-section-row"><td colspan="23">二、工序流转与报工记录</td></tr>
                  <tr class="traveler-table-header">
                    <td>序号</td><td>工序编号</td><td>工序</td><td>面/部位</td><td colspan="2">工艺要求</td><td>计划h</td><td>实际设备</td><td>操作人</td><td colspan="2">开始时间</td><td colspan="2">结束时间</td><td>计划数</td><td>完成数</td><td>合格数</td><td>报废/返修</td><td>检验人</td><td>状态</td><td colspan="2">异常/备注</td><td colspan="2">签名</td>
                  </tr>
                  <tr v-for="row in travelerOperationPreviewRows" :key="`op-${row.__previewIndex}`">
                    <td>{{ row.index || row.__previewIndex }}</td>
                    <td>{{ formatDisplayValue(row.operationNo) }}</td>
                    <td>{{ formatDisplayValue(row.operationName) }}</td>
                    <td>{{ formatDisplayValue(row.faceName || row.faceCode) }}</td>
                    <td colspan="2"></td>
                    <td>{{ formatElectronicOrderNumber(row.planHours) }}</td>
                    <td>{{ formatDisplayValue(travelerOperationRecord(row).equipmentName || row.equipmentName) }}</td>
                    <td>{{ formatDisplayValue(travelerOperationRecord(row).operatorName) }}</td>
                    <td colspan="2">{{ formatDateTimeOrBlank(travelerOperationRecord(row).actualStartTime || travelerOperationRecord(row).reportTime) }}</td>
                    <td colspan="2">{{ formatDateTimeOrBlank(travelerOperationRecord(row).actualEndTime) }}</td>
                    <td>{{ formatElectronicOrderNumber(travelerOperationRecord(row).plannedQuantity || electronicOrderForm.workOrder.planQuantity) }}</td>
                    <td>{{ formatElectronicOrderNumber(travelerOperationRecord(row).actualQuantity) }}</td>
                    <td>{{ formatElectronicOrderNumber(travelerOperationRecord(row).qualifiedQuantity) }}</td>
                    <td>{{ travelerScrapReworkText(travelerOperationRecord(row)) }}</td>
                    <td>{{ formatDisplayValue(travelerOperationRecord(row).inspectorName) }}</td>
                    <td :class="travelerOperationStatusClass(row)">{{ travelerOperationStatus(row) }}</td>
                    <td colspan="2">{{ travelerOperationRemark(row) }}</td>
                    <td colspan="2"></td>
                  </tr>
                  <tr class="traveler-section-row"><td colspan="23">三、质量确认 / 异常处理</td></tr>
                  <tr class="traveler-quality-row">
                    <td colspan="2" class="traveler-label">首件确认</td>
                    <td colspan="5" class="traveler-left"><span class="traveler-check-box"></span>合格&nbsp;&nbsp;&nbsp;&nbsp;<span class="traveler-check-box"></span>返修&nbsp;&nbsp;&nbsp;&nbsp;<span class="traveler-check-box"></span>报废</td>
                    <td colspan="2" class="traveler-label">过程异常</td>
                    <td colspan="8" class="traveler-left"><span :class="travelerCheckBoxClass(travelerProcessNoExceptionChecked())"></span>无异常&nbsp;&nbsp;&nbsp;&nbsp;<span class="traveler-check-box"></span>设备异常&nbsp;&nbsp;&nbsp;&nbsp;<span class="traveler-check-box"></span>图纸/程序异常&nbsp;&nbsp;&nbsp;&nbsp;<span class="traveler-check-box"></span>材料异常&nbsp;&nbsp;&nbsp;&nbsp;<span class="traveler-check-box"></span>尺寸异常</td>
                    <td colspan="2" class="traveler-label">说明</td>
                    <td colspan="4">{{ travelerQualityRemarkText() }}</td>
                  </tr>
                  <tr class="traveler-quality-row">
                    <td colspan="2" class="traveler-label">最终检验</td>
                    <td colspan="5" class="traveler-left"><span :class="travelerCheckBoxClass(travelerFinalQualityChecked('pass'))"></span>合格&nbsp;&nbsp;&nbsp;&nbsp;<span :class="travelerCheckBoxClass(travelerFinalQualityChecked('unqualified'))"></span>不合格&nbsp;&nbsp;&nbsp;&nbsp;<span :class="travelerCheckBoxClass(travelerFinalQualityChecked('rework'))"></span>返工返修&nbsp;&nbsp;&nbsp;&nbsp;<span :class="travelerCheckBoxClass(travelerFinalQualityChecked('scrap'))"></span>报废</td>
                    <td colspan="2" class="traveler-label">处理意见</td>
                    <td colspan="8"></td>
                    <td colspan="2" class="traveler-label">检验员/日期</td>
                    <td colspan="4" class="traveler-left">检验员：&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;日期：</td>
                  </tr>
                  <tr class="traveler-section-row"><td colspan="23">四、交接与归档</td></tr>
                  <tr>
                    <td colspan="2" class="traveler-label">交接人</td><td colspan="2"></td>
                    <td colspan="2" class="traveler-label">接收人</td><td colspan="2"></td>
                    <td colspan="2" class="traveler-label">交接时间</td><td colspan="2"></td>
                    <td colspan="2" class="traveler-label">存放区域</td><td colspan="3"></td>
                    <td colspan="2" class="traveler-label">完工入库/区域</td><td colspan="4"></td>
                  </tr>
                  <tr>
                    <td colspan="2" class="traveler-label">归档人</td><td colspan="2"></td>
                    <td colspan="2" class="traveler-label">归档日期</td><td colspan="17"></td>
                  </tr>
                  <tr>
                    <td colspan="23" class="traveler-left">说明：本单随工件流转。扫码报工为准；纸面填写用于现场确认和异常补充，完工后随电子工单系统档案归档。</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </el-tab-pane>
          <el-tab-pane label="电子工单系统档案" name="archive">
            <div class="archive-preview">
              <div class="archive-preview-title">电子工单系统档案 - {{ travelerPreviewTitleSuffix }}</div>
              <div class="archive-summary-grid">
                <div class="archive-summary-item">
                  <span>工单状态</span>
                  <strong>{{ formatDisplayValue(electronicOrderForm.workOrder.statusLabel) }}</strong>
                </div>
                <div class="archive-summary-item">
                  <span>计划数量</span>
                  <strong>{{ formatElectronicOrderNumber(electronicOrderForm.workOrder.planQuantity) || '--' }}</strong>
                </div>
                <div class="archive-summary-item">
                  <span>完成数量</span>
                  <strong>{{ formatElectronicOrderNumber(electronicOrderForm.workOrder.completedQuantity) || '--' }}</strong>
                </div>
                <div class="archive-summary-item">
                  <span>合格数量</span>
                  <strong>{{ formatElectronicOrderNumber(electronicOrderForm.workOrder.qualifiedQuantity) || '--' }}</strong>
                </div>
                <div class="archive-summary-item">
                  <span>归档状态</span>
                  <strong>{{ electronicArchiveStatusText }}</strong>
                </div>
              </div>

              <table class="archive-preview-table">
                <tbody>
                  <tr class="archive-section-row"><td colspan="8">一、工单基础信息</td></tr>
                  <tr>
                    <td class="archive-label">工单号</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.orderNo) }}</td>
                    <td class="archive-label">项目号</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.projectNo) }}</td>
                    <td class="archive-label">模具号</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.moldNo) }}</td>
                    <td class="archive-label">零件号</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.partNo) }}</td>
                  </tr>
                  <tr>
                    <td class="archive-label">零件名称</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.partName) }}</td>
                    <td class="archive-label">工艺路线</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.processName) }}</td>
                    <td class="archive-label">计划工时</td><td>{{ formatElectronicOrderHours(electronicOrderForm.workOrder.planHours) }}</td>
                    <td class="archive-label">要求完成</td><td>{{ formatDateTime(electronicOrderForm.workOrder.requiredEndTime) }}</td>
                  </tr>
                  <tr>
                    <td class="archive-label">排产状态</td><td>{{ formatDisplayValue(electronicOrderForm.workOrder.scheduleStatusLabel) }}</td>
                    <td class="archive-label">生成时间</td><td>{{ formatDateTime(electronicOrderForm.templateInfo.generatedAt) }}</td>
                    <td class="archive-label">生成用户</td><td>{{ formatDisplayValue(electronicOrderForm.templateInfo.generatedBy) }}</td>
                    <td class="archive-label">模板版本</td><td>{{ formatDisplayValue(electronicOrderForm.templateInfo.templateVersion) }}</td>
                  </tr>

                  <tr class="archive-section-row"><td colspan="8">二、工序档案</td></tr>
                  <tr class="archive-table-header">
                    <td>序号</td><td>工序编号</td><td>工序名称</td><td>面/部位</td><td>计划工时</td><td>预留工时</td><td>机代码状态</td><td>备注</td>
                  </tr>
                  <tr v-for="row in travelerOperationPreviewRows" :key="`archive-op-${row.__previewIndex}`">
                    <td>{{ row.index || row.__previewIndex }}</td>
                    <td>{{ formatDisplayValue(row.operationNo) }}</td>
                    <td>{{ formatDisplayValue(row.operationName) }}</td>
                    <td>{{ formatDisplayValue(row.faceName || row.faceCode) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.planHours) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.reserveHours) }}</td>
                    <td>{{ formatDisplayValue(row.programStatus) }}</td>
                    <td></td>
                  </tr>

                  <tr class="archive-section-row"><td colspan="8">三、物料档案</td></tr>
                  <tr class="archive-table-header">
                    <td>序号</td><td>物料编号</td><td>物料名称</td><td>规格/用途</td><td>需求数量</td><td>预占数量</td><td>领用数量</td><td>状态/备注</td>
                  </tr>
                  <tr v-for="row in travelerMaterialPreviewRows" :key="`archive-mat-${row.__previewIndex}`">
                    <td>{{ row.index || row.__previewIndex }}</td>
                    <td>{{ formatDisplayValue(row.materialNo) }}</td>
                    <td>{{ formatDisplayValue(row.materialName) }}</td>
                    <td>{{ formatDisplayValue(row.specification) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.requiredQuantity) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.reservedQuantity) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.issuedQuantity) }}</td>
                    <td>{{ travelerMaterialRemark(row) || '--' }}</td>
                  </tr>

                  <tr class="archive-section-row"><td colspan="8">四、工单与工序报工记录</td></tr>
                  <tr class="archive-table-header">
                    <td>报工时间</td><td>报工类型</td><td>工序名称</td><td>面别</td><td>使用设备</td><td>操作者</td><td>完成/合格</td><td>备注</td>
                  </tr>
                  <tr v-for="row in electronicOrderForm.productionRecordRows" :key="`archive-record-${row.sourceType}-${row.sourceId}-${row.index}`">
                    <td>{{ formatDateTime(row.reportTime || row.actualStartTime || row.actualEndTime) }}</td>
                    <td>{{ formatDisplayValue(row.reportTypeLabel) }}</td>
                    <td>{{ formatScheduleOperationName(row) }}</td>
                    <td>{{ formatDisplayValue(row.faceDetail) }}</td>
                    <td>{{ formatDisplayValue(row.equipmentName) }}</td>
                    <td>{{ formatDisplayValue(row.operatorName) }}</td>
                    <td>{{ formatElectronicOrderNumber(row.actualQuantity) || '--' }} / {{ formatElectronicOrderNumber(row.qualifiedQuantity) || '--' }}</td>
                    <td>{{ formatDisplayValue(row.scheduleRemark) }}</td>
                  </tr>

                  <tr class="archive-section-row"><td colspan="8">五、异常/重排/整修记录</td></tr>
                  <tr class="archive-table-header">
                    <td>发生时间</td><td>类型</td><td>单号/对象</td><td>状态</td><td>说明</td><td>处理时间</td><td>处理意见</td><td>备注</td>
                  </tr>
                  <tr v-for="row in electronicOrderForm.exceptionRecordRows" :key="`archive-exception-${row.sourceType}-${row.sourceId}-${row.index}`">
                    <td>{{ formatDateTime(row.eventTime) }}</td>
                    <td>{{ formatDisplayValue(row.eventTypeLabel) }}</td>
                    <td>{{ formatDisplayValue(row.businessNo) }}</td>
                    <td>{{ formatDisplayValue(row.statusLabel) }}</td>
                    <td>{{ formatDisplayValue(row.description) }}</td>
                    <td>{{ formatDateTime(row.handledAt) }}</td>
                    <td>{{ formatDisplayValue(row.handledNote) }}</td>
                    <td>{{ formatDisplayValue(row.remark) }}</td>
                  </tr>
                  <tr v-if="!electronicOrderForm.exceptionRecordRows.length">
                    <td colspan="8">暂无异常/重排/整修记录</td>
                  </tr>

                  <tr class="archive-section-row"><td colspan="8">六、归档信息</td></tr>
                  <tr>
                    <td class="archive-label">归档状态</td><td>{{ electronicArchiveStatusText }}</td>
                    <td class="archive-label">归档人</td><td>{{ formatDisplayValue(electronicOrderForm.archiveSnapshot.archivedByName) }}</td>
                    <td class="archive-label">归档时间</td><td>{{ formatDateTime(electronicOrderForm.archiveSnapshot.archivedAt) }}</td>
                    <td class="archive-label">归档说明</td><td>{{ formatDisplayValue(electronicOrderForm.archiveSnapshot.archiveReason) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="electronicOrderOpen = false">关 闭</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="electronicOrderNcAttachmentOpen" title="NC程序单附件" width="960px" append-to-body>
      <el-table v-loading="electronicOrderNcAttachmentLoading" :data="electronicOrderNcAttachmentList" border>
        <el-table-column label="附件名称" prop="fileName" min-width="260" show-overflow-tooltip />
        <el-table-column label="覆盖面" min-width="140">
          <template #default="scope">{{ formatNcAttachmentFaceCodes(scope.row.faceCodes) }}</template>
        </el-table-column>
        <el-table-column label="程序数" prop="programCount" width="90" align="center" />
        <el-table-column label="大小" width="110" align="center">
          <template #default="scope">{{ formatNcAttachmentFileSize(scope.row.size) }}</template>
        </el-table-column>
        <el-table-column label="来源" width="110" align="center">
          <template #default="scope">
            <el-tag type="info">{{ scope.row.source === 'zip_import' ? 'ZIP导入' : scope.row.source || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" align="center" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="previewElectronicOrderNcAttachment(scope.row)">预览</el-button>
            <el-button link type="primary" @click="downloadElectronicOrderNcAttachment(scope.row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty
        v-if="!electronicOrderNcAttachmentLoading && !electronicOrderNcAttachmentList.length"
        description="当前工单暂无NC程序单附件"
        :image-size="72"
      />
    </el-dialog>

    <el-dialog
      v-model="electronicOrderNcPreviewOpen"
      :title="electronicOrderNcPreviewTitle"
      width="90vw"
      append-to-body
      destroy-on-close
      @closed="resetElectronicOrderNcPreview"
    >
      <div v-loading="electronicOrderNcPreviewLoading" class="nc-excel-preview">
        <vue-office-excel
          v-if="electronicOrderNcPreviewSrc"
          :src="electronicOrderNcPreviewSrc"
          class="nc-excel-preview__viewer"
          @rendered="handleElectronicOrderNcPreviewRendered"
          @error="handleElectronicOrderNcPreviewError"
        />
        <div v-if="electronicOrderNcPreviewFallbackVisible" class="nc-preview-fallback">
          <el-tabs v-model="electronicOrderNcPreviewActiveSheet" class="nc-preview-fallback__tabs">
            <el-tab-pane
              v-for="sheet in electronicOrderNcPreviewSheets"
              :key="sheet.name"
              :name="sheet.name"
              :label="sheet.name"
            >
              <div class="nc-preview-sheet">
                <div class="nc-preview-sheet__meta">
                  <span>{{ sheet.maxRow }} 行</span>
                  <span>{{ sheet.maxColumn }} 列</span>
                </div>
                <div class="nc-preview-grid-wrap">
                  <div class="nc-preview-grid" :style="getNcPreviewGridStyle(sheet)">
                    <div
                      v-for="cell in getNcPreviewRenderedCells(sheet)"
                      :key="cell.key"
                      class="nc-preview-grid__cell"
                      :class="cell.className"
                      :style="cell.style"
                    >
                      <template v-if="cell.type === 'index'">{{ cell.label }}</template>
                      <template v-else-if="cell.type === 'text'">{{ cell.text }}</template>
                      <img v-else-if="cell.type === 'image'" :src="cell.src" :alt="cell.alt" class="nc-preview-grid__image" />
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </el-dialog>

    <el-dialog
      title="生成工单（零件BOM校验和NC程序校验）"
      v-model="generateOpen"
      width="90vw"
      top="4vh"
      append-to-body
      class="generate-work-order-dialog"
    >
      <div class="generate-dialog-body">
      <el-form :model="candidateQuery" ref="candidateQueryRef" :inline="true">
        <el-form-item label="模具编号" prop="moldNo">
          <el-input v-model="candidateQuery.moldNo" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item label="零件编号" prop="partNo">
          <el-input v-model="candidateQuery.partNo" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item label="零件名称" prop="partName">
          <el-input v-model="candidateQuery.partName" clearable style="width: 150px" @keyup.enter="getCandidateList" />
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
          <span>当前相关工单</span>
          <strong>{{ candidatePendingPoolTotal }}</strong>
        </div>
        <div class="summary-item">
          <span>本次勾选预计新增</span>
          <strong>{{ candidateSelectedExpectedWorkOrderCount }}</strong>
        </div>
      </div>
      <div v-if="candidateSummaryText" class="candidate-summary-note">{{ candidateSummaryText }}</div>

      <el-table
        class="generate-candidate-table"
        ref="generateCandidateTableRef"
        v-loading="candidateLoading"
        :data="candidateTreeFlatRows"
        :empty-text="candidateLoading ? '加载中...' : '未查询到零件数据'"
        size="small"
        row-key="rowKey"
        :height="candidateDialogTableHeight"
        :row-class-name="candidateTreeRowClassName"
        @selection-change="handleCandidateSelectionChange"
      >
          <el-table-column type="selection" width="42" align="center" :selectable="candidateSelectable" />
        <el-table-column class-name="candidate-project-no-column" label="项目编号" align="center" width="136">
          <template #default="scope">
            <div v-if="scope.row.rowType === 'project'" class="candidate-tree-cell candidate-tree-cell--group">
              <el-button
                v-if="candidateTreeCanExpand(scope.row)"
                class="candidate-tree-toggle"
                text
                @click.stop="toggleCandidateTreeRow(scope.row)"
              >
                <el-icon>
                  <ArrowDown v-if="candidateTreeIsExpanded(scope.row)" />
                  <ArrowRight v-else />
                </el-icon>
              </el-button>
              <span v-else class="candidate-tree-toggle-spacer"></span>
              <el-tooltip v-if="scope.row.displayProjectNo" :content="scope.row.displayProjectNo" placement="top">
                <span class="candidate-tree-main">{{ scope.row.displayProjectNo }}</span>
              </el-tooltip>
              <span v-else class="candidate-tree-main">--</span>
              <span class="candidate-tree-count">{{ candidateTreeCountText(scope.row) }}</span>
            </div>
          </template>
        </el-table-column>
          <el-table-column class-name="candidate-mold-no-column" label="模具编号" align="center" width="138">
            <template #default="scope">
              <div v-if="scope.row.rowType === 'mold'" class="candidate-tree-cell candidate-tree-cell--group">
                <el-button
                  v-if="candidateTreeCanExpand(scope.row)"
                  class="candidate-tree-toggle"
                  text
                  @click.stop="toggleCandidateTreeRow(scope.row)"
                >
                  <el-icon>
                    <ArrowDown v-if="candidateTreeIsExpanded(scope.row)" />
                    <ArrowRight v-else />
                  </el-icon>
                </el-button>
                <span v-else class="candidate-tree-toggle-spacer"></span>
                <el-tooltip v-if="scope.row.moldNo" :content="scope.row.moldNo" placement="top">
                  <span class="candidate-tree-main">{{ scope.row.moldNo }}</span>
                </el-tooltip>
                <span v-else class="candidate-tree-main">--</span>
                <span class="candidate-tree-count">{{ candidateTreeCountText(scope.row) }}</span>
              </div>
              <span v-else-if="scope.row.rowType === 'project'">--</span>
              <span v-else-if="candidateSharedFollowerCountText(scope.row)" class="candidate-shared-count">
                {{ candidateSharedFollowerCountText(scope.row) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column class-name="candidate-part-no-column" label="零件编号" align="center" width="86">
            <template #default="scope">
              <div
                v-if="['part', 'sharedMaster', 'sharedFollower'].includes(scope.row.rowType)"
                :class="['candidate-tree-part-cell', `is-${scope.row.rowType}`]"
              >
                <el-button
                  v-if="candidateTreeCanExpand(scope.row)"
                  class="candidate-tree-part-toggle"
                  text
                  @click.stop="toggleCandidateTreeRow(scope.row)"
                >
                  <el-icon>
                    <ArrowDown v-if="candidateTreeIsExpanded(scope.row)" />
                    <ArrowRight v-else />
                  </el-icon>
                </el-button>
                <span v-else class="candidate-tree-part-spacer"></span>
                <span>{{ scope.row.partNo || '--' }}</span>
                <span class="candidate-tree-part-spacer"></span>
              </div>
            </template>
          </el-table-column>
          <el-table-column class-name="candidate-part-name-column" label="零件名称" align="center" width="92" show-overflow-tooltip>
            <template #default="scope">
              <span>{{ ['part', 'sharedMaster', 'sharedFollower'].includes(scope.row.rowType) ? scope.row.partName : '' }}</span>
            </template>
          </el-table-column>
        <el-table-column label="需求类型" align="center" prop="bomVersion" width="110">
          <template #default="scope">
            <el-tooltip v-if="candidateDemandLabels(scope.row).length" :content="scope.row.bomVersion" placement="top">
              <span class="candidate-demand-badges">
                <span
                  v-for="label in candidateDemandLabels(scope.row)"
                  :key="label"
                  :class="['demand-type-badge', demandTypeBadgeClass(label)]"
                >
                  {{ label }}
                </span>
              </span>
            </el-tooltip>
            <span v-else>{{ candidateIsPartLike(scope.row) ? '--' : '' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="物料种类" align="center" prop="bomCount" width="72">
          <template #default="scope">
            <span>{{ candidateIsSharedFollower(scope.row) ? '' : scope.row.bomCount }}</span>
          </template>
        </el-table-column>
        <el-table-column label="工序数" align="center" prop="operationCount" width="66" />
        <el-table-column label="零件数量" align="center" prop="partQuantity" width="78" />
        <el-table-column label="NC程序状态" align="center" width="104">
          <template #default="scope">
            <span v-if="candidateIsSharedFollower(scope.row)"></span>
            <el-tag v-else :type="candidateNcProgramTagType(scope.row)">
              {{ candidateNcProgramLabel(scope.row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="物料状态" align="center" width="92">
          <template #default="scope">
            <span v-if="candidateIsSharedFollower(scope.row)"></span>
            <template v-else-if="!candidateIsPartLike(scope.row)">
              <el-tag v-if="Number(scope.row.blockedPartCount || 0) === 0" type="success">本组可生成</el-tag>
              <el-tag v-else-if="Number(scope.row.selectablePartCount || 0) > 0" type="warning">部分可生成</el-tag>
              <el-tag v-else type="info">不可生成</el-tag>
            </template>
            <template v-else>
              <el-tag v-if="Number(scope.row.bomCount || 0) <= 0" type="info">未配置BOM</el-tag>
              <el-tag v-else-if="Number(scope.row.shortageItemCount || 0) === 0" type="success">已满足</el-tag>
              <el-tag v-else type="danger">有缺料</el-tag>
            </template>
          </template>
        </el-table-column>
        <el-table-column label="预计到货" align="center" width="118">
          <template #default="scope">
            <span>{{ candidateIsSharedFollower(scope.row) ? '' : formatCandidateExpectedArrival(scope.row) }}</span>
          </template>
        </el-table-column>
        <el-table-column class-name="candidate-generate-status-column" label="生成状态" align="center" width="102">
          <template #default="scope">
            <span v-if="candidateIsSharedFollower(scope.row)"></span>
            <el-tag
              v-else-if="candidateIsPartLike(scope.row) ? scope.row.selectable : Number(scope.row.selectablePartCount || 0) > 0"
              type="success"
            >
              {{ candidateIsPartLike(scope.row) ? '可生成' : `可生成${scope.row.selectablePartCount}个` }}
            </el-tag>
            <el-tag v-else type="warning">
              {{ candidateIsPartLike(scope.row) ? '不可生成' : '无可生成零件' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column class-name="candidate-block-reason-column" label="不可生成原因" align="center" :show-overflow-tooltip="true">
          <template #default="scope">
            <span>{{ candidateIsSharedFollower(scope.row) ? '' : (scope.row.blockReason || '--') }}</span>
          </template>
        </el-table-column>
      </el-table>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :disabled="candidateIds.length === 0" @click="submitGenerate">生成工单</el-button>
          <el-button @click="openGenerateWorkspace" v-hasPermi="['production:workOrder:query']">进入工作台</el-button>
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
        <el-form-item label="备注" prop="remark"><el-input v-model="form.remark" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="editOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="工单执行" v-model="reportOpen" width="560px" append-to-body>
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
        <el-form-item label="已完工数量">
          <el-input v-model="reportForm.completedQuantity" disabled />
        </el-form-item>
        <el-form-item label="待完工数量">
          <el-input v-model="reportForm.remainingQuantity" disabled />
        </el-form-item>
        <el-form-item label="待质检数量" v-if="reportForm.currentStatus === 5">
          <el-input v-model="reportForm.pendingInspectionQuantity" disabled />
        </el-form-item>
        <el-form-item label="执行类型" prop="reportType">
          <el-radio-group v-model="reportForm.reportType">
            <el-radio :label="1" :disabled="isReportTypeDisabled(1)">开工</el-radio>
            <el-radio :label="3" :disabled="isReportTypeDisabled(3)">完工</el-radio>
            <el-radio :label="4" :disabled="isReportTypeDisabled(4)">关闭</el-radio>
            <el-radio :label="5" :disabled="isReportTypeDisabled(5)">质检</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="完工数量" prop="reportQuantity" v-if="reportForm.reportType === 3">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :max="reportForm.remainingQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="质检数量" prop="reportQuantity" v-if="reportForm.reportType === 5">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :max="reportForm.pendingInspectionQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="reportForm.reportType === 5">
          <el-input-number v-model="reportForm.qualifiedQuantity" :min="0" :max="reportForm.reportQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="不合格数量" prop="unqualifiedQuantity" v-if="reportForm.reportType === 5">
          <el-input-number v-model="reportForm.unqualifiedQuantity" :min="0" :max="reportForm.reportQuantity || 0" :precision="0" style="width: 100%" />
        </el-form-item>
        <template v-if="reportForm.reportType === 5 && Number(reportForm.qualifiedQuantity || 0) > 0">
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

  </div>
</template>

<script setup name="WorkOrder">
import { computed, getCurrentInstance, onActivated, onMounted, reactive, ref, toRefs, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown, ArrowRight } from '@element-plus/icons-vue'
import VueOfficeExcel from '@vue-office/excel'
import QRCode from 'qrcode'
import { delWorkOrder, generateWorkOrder, getWorkOrder, getWorkOrderBomOverview, getWorkOrderElectronicOrder, getWorkOrderOverview, listWorkOrder, listWorkOrderCandidates, submitRescheduleRequest, updateWorkOrder } from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import { listWarehouse } from '@/api/master/warehouse'
import { getMold } from '@/api/system/mold'
import { getPartNcProgramAttachments, previewPartNcProgramAttachment } from '@/api/system/part'
import { downloadAttachmentWithAuth, fetchAttachmentObjectUrl, revokeAttachmentObjectUrl } from '@/utils/contractAttachment'
import { parseTime } from '@/utils/ruoyi'
import { clearViewState, isViewStateDirty, loadViewState, markViewStateDirty, saveViewState } from '@/utils/viewStateCache'

const VIEW_CACHE_KEY = 'production:workOrder:index'
const VIEW_CACHE_TTL = 2 * 60 * 1000
const WORK_ORDER_FETCH_PAGE_SIZE = 5000

const { proxy } = getCurrentInstance()
const route = useRoute()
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
const candidateTargets = ref([])
const workOrderList = ref([])
const workOrderTableRef = ref()
const candidateList = ref([])
const generateCandidateTableRef = ref()
const finishedWarehouseOptions = ref([])
const expandedWorkOrderProjectKeys = ref(new Set())
const expandedWorkOrderMoldKeys = ref(new Set())
const expandedCandidateProjectKeys = ref(new Set())
const expandedCandidateMoldKeys = ref(new Set())
const expandedCandidateSharedKeys = ref(new Set())
const boardLoading = ref(false)
const detailOpen = ref(false)
const detailLoading = ref(false)
const electronicOrderOpen = ref(false)
const electronicOrderLoading = ref(false)
const electronicOrderWorkOrderId = ref(undefined)
const electronicOrderQrDataUrl = ref('')
const electronicOrderPreviewTab = ref('traveler')
const electronicOrderNcAttachmentOpen = ref(false)
const electronicOrderNcAttachmentLoading = ref(false)
const electronicOrderNcAttachmentList = ref([])
const electronicOrderNcPreviewOpen = ref(false)
const electronicOrderNcPreviewLoading = ref(false)
const electronicOrderNcPreviewTitle = ref('')
const electronicOrderNcPreviewSrc = ref('')
const electronicOrderNcPreviewFallbackVisible = ref(false)
const electronicOrderNcPreviewSheets = ref([])
const electronicOrderNcPreviewActiveSheet = ref('')
const electronicOrderNcPreviewCurrentRow = ref(null)
const generateOpen = ref(false)
const editOpen = ref(false)
const reportOpen = ref(false)
const rescheduleOpen = ref(false)
const title = ref('')
const detailForm = ref({})
const electronicOrderForm = ref(createEmptyElectronicOrderForm())
const currentRescheduleOrderId = ref(undefined)
let skipInitialActivated = true
const summary = ref({})
const execution = ref({})
const abnormal = ref({})
const bomOverview = ref({})
const hasBoardSnapshot = computed(() => {
  return Object.keys(summary.value || {}).length > 0 || Object.keys(bomOverview.value || {}).length > 0
})
const candidatePendingPoolTotal = ref(0)
const detailMaterialReservations = computed(() => {
  const rows = Array.isArray(detailForm.value?.materialReservations) ? detailForm.value.materialReservations : []
  return [...rows].sort((a, b) => {
    const statusDiff = Number(a?.reservationStatus ?? 0) - Number(b?.reservationStatus ?? 0)
    if (statusDiff !== 0) {
      return statusDiff
    }
    return new Date(b?.createdAt || 0).getTime() - new Date(a?.createdAt || 0).getTime()
  })
})
const moldTypeOptions = [
  { label: '新模开发', value: '新模开发' },
  { label: '备模制作', value: '备模制作' },
  { label: '模具改模', value: '模具改模' },
  { label: '其他', value: '其他' },
]
const activeMaterialReservationCount = computed(() => {
  return detailMaterialReservations.value.filter((item) => Number(item?.reservationStatus ?? 0) === 0).length
})
const releasedMaterialReservationCount = computed(() => {
  return detailMaterialReservations.value.filter((item) => Number(item?.reservationStatus ?? 0) !== 0).length
})
const workOrderBoardCards = computed(() => [
  {
    key: 'total',
    label: '工单总数',
    value: summary.value.totalWorkOrders || 0,
    foot: `齐套模具 ${bomOverview.value.materialCompleteMolds || 0} / 缺料模具 ${bomOverview.value.shortageMolds || 0} / 阻塞 ${bomOverview.value.blockedParts || bomOverview.value.blockedWorkOrders || 0}`,
    tone: 'primary'
  },
  {
    key: 'running',
    label: '进行中工单',
    value: summary.value.inProgressWorkOrders || 0,
    foot: `今日总工单 ${summary.value.totalWorkOrders || 0} / 今日开工 ${execution.value.todayStartedWorkOrders || 0}`,
    tone: 'warning'
  },
  {
    key: 'completed',
    label: '已完成工单',
    value: summary.value.completedWorkOrders || 0,
    foot: `今日完工 ${execution.value.todayCompletedWorkOrders || 0} / 合格数量 ${sumQualifiedQuantity.value}`,
    tone: 'success'
  },
  {
    key: 'rate',
    label: '工单完成率',
    value: `${summary.value.completionRate || 0}%`,
    foot: `异常 ${abnormal.value.abnormalWorkOrders || 0} / 重排 ${abnormal.value.pendingRescheduleRequests || 0}`,
    tone: 'info'
  },
])
const candidateSelectableCount = computed(() => candidateList.value.filter((item) => item.selectable).length)
const candidateBlockedCount = computed(() => candidateList.value.filter((item) => !item.selectable).length)
const candidateDialogTableHeight = computed(() => {
  const viewportHeight = window.innerHeight || 720
  return Math.max(320, Math.floor(viewportHeight * 0.88) - 270)
})
const candidateExpectedWorkOrderCount = computed(() => {
  return candidateList.value.filter((item) => item.selectable).length
})
function uniqueNumberList(values = []) {
  return [...new Set(values.map((item) => Number(item)).filter((item) => Number.isInteger(item) && item > 0))]
}

function selectablePartIdsOf(row) {
  if (!row) {
    return []
  }
  if (Array.isArray(row.selectablePartIds)) {
    const ownIds = uniqueNumberList(row.selectablePartIds)
    const childIds = Array.isArray(row.rawChildren)
      ? row.rawChildren.flatMap((item) => selectablePartIdsOf(item))
      : []
    return uniqueNumberList([...ownIds, ...childIds])
  }
  if (['part', 'sharedMaster', 'sharedFollower'].includes(row.rowType) && row.selectable && row.partId) {
    return [Number(row.partId)]
  }
  return []
}

function candidateNcProgramPartRows(row) {
  if (!row) {
    return []
  }
  if (['part', 'sharedMaster', 'sharedFollower'].includes(row.rowType)) {
    return [row]
  }
  const children = Array.isArray(row.rawChildren) ? row.rawChildren : row.children
  if (!Array.isArray(children)) {
    return []
  }
  return children.flatMap((item) => candidateNcProgramPartRows(item))
}

function candidateNcProgramSummary(row) {
  const partRows = candidateNcProgramPartRows(row)
  if (!partRows.length) {
    return { label: '--', tagType: 'info' }
  }
  if (['part', 'sharedMaster', 'sharedFollower'].includes(row?.rowType)) {
    const status = row.ncProgramStatus
    if (status === 'missing_program') {
      return { label: row.ncProgramStatusLabel || '缺失', tagType: 'danger' }
    }
    if (status === 'ready') {
      return { label: row.ncProgramStatusLabel || '齐全', tagType: 'success' }
    }
    if (status === 'not_required') {
      return { label: row.ncProgramStatusLabel || '不涉及', tagType: 'info' }
    }
    return { label: row.ncProgramStatusLabel || '--', tagType: 'info' }
  }

  const missingCount = partRows.filter((item) => item.ncProgramStatus === 'missing_program').length
  const readyCount = partRows.filter((item) => item.ncProgramStatus === 'ready').length
  const requiredCount = partRows.filter((item) => ['missing_program', 'ready'].includes(item.ncProgramStatus)).length

  if (missingCount > 0) {
    return { label: `缺失${missingCount}个`, tagType: readyCount > 0 ? 'warning' : 'danger' }
  }
  if (requiredCount > 0) {
    return { label: readyCount === partRows.length ? '齐全' : `齐全${readyCount}个`, tagType: 'success' }
  }
  return { label: '不涉及', tagType: 'info' }
}

function candidateNcProgramLabel(row) {
  return candidateNcProgramSummary(row).label
}

function candidateNcProgramTagType(row) {
  return candidateNcProgramSummary(row).tagType
}

function summarizeGroupBlockReason(rows = []) {
  const blockedSummary = {}
  rows.forEach((item) => {
    if (!item?.selectable && item?.blockReason) {
      blockedSummary[item.blockReason] = (blockedSummary[item.blockReason] || 0) + 1
    }
  })
  const blockedCount = rows.length - rows.filter((item) => item?.selectable).length
  if (blockedCount <= 0) {
    return ''
  }
  const reasonText = formatCandidateReasonSummary(blockedSummary)
  const selectableCount = rows.length - blockedCount
  if (selectableCount <= 0) {
    return `共${blockedCount}个零件不可生成：${reasonText}`
  }
  return `可生成${selectableCount}个，阻塞${blockedCount}个：${reasonText}`
}

function sumBomCount(rows = []) {
  return rows.reduce((sum, item) => sum + Number(item?.bomCount || 0), 0)
}

const groupedCandidateList = computed(() => {
  const projectMap = new Map()
  candidateList.value.forEach((item, index) => {
    const projectKey = item.projectNo || `NO_PROJECT_${index}`
    if (!projectMap.has(projectKey)) {
      projectMap.set(projectKey, new Map())
    }
    const moldMap = projectMap.get(projectKey)
    const moldKey = item.moldNo || `NO_MOLD_${index}`
    if (!moldMap.has(moldKey)) {
      moldMap.set(moldKey, [])
    }
    moldMap.get(moldKey).push(item)
  })

  function createPartRow(item, projectKey, moldKey, index) {
    const selectablePartIds = item.selectable && item.partId ? [Number(item.partId)] : []
    return {
      ...item,
      rowKey: `${projectKey}_${moldKey}_${item.partId || 'NO_PART'}_${index}`,
      rowType: 'part',
      displayProjectNo: '',
      totalPartCount: 1,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount: selectablePartIds.length ? 0 : 1,
      selectablePartIds,
    }
  }

  function createSharedMasterRow(masterRow, followerRows, projectKey, moldKey, moldIndex, partIndex) {
    const childRows = followerRows.map((item, followerIndex) => ({
      ...item,
      rowKey: `${projectKey}_${moldKey}_SHARED_${masterRow.sharedGroupKey || masterRow.partId}_${item.partId || 'NO_PART'}_${moldIndex}_${partIndex}_${followerIndex}`,
      rowType: 'sharedFollower',
      totalPartCount: 1,
      selectablePartCount: item.selectablePartIds?.length || 0,
      blockedPartCount: item.selectablePartIds?.length ? 0 : 1,
    }))
    const selectablePartIds = uniqueNumberList([
      ...(masterRow.selectablePartIds || []),
      ...childRows.flatMap((item) => item.selectablePartIds || []),
    ])
    return {
      ...masterRow,
      rowKey: `${projectKey}_${moldKey}_SHARED_MASTER_${masterRow.sharedGroupKey || masterRow.partId}_${moldIndex}_${partIndex}`,
      rowType: 'sharedMaster',
      partNo: masterRow.sharedBoardPartCode || masterRow.partNo,
      partName: masterRow.sharedBoardPartName || masterRow.partName,
      totalPartCount: 1 + childRows.length,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount: (Number(masterRow.selectablePartIds?.length || 0) > 0 ? 0 : 1) + childRows.reduce((sum, item) => sum + Number(item.blockedPartCount || 0), 0),
      selectablePartIds,
      children: childRows,
    }
  }

  function buildMoldRow(projectKey, moldKey, items, moldIndex, projectIndex) {
    const rawPartRows = items.map((item, partIndex) => createPartRow(item, projectKey, moldKey, `${moldIndex}_${partIndex}`))
    const sharedGroupRows = new Map()
    const standaloneRows = []
    rawPartRows.forEach((partRow) => {
      const groupKey = partRow.sharedGroupKey
      if (!groupKey) {
        standaloneRows.push(partRow)
        return
      }
      if (!sharedGroupRows.has(groupKey)) {
        sharedGroupRows.set(groupKey, [])
      }
      sharedGroupRows.get(groupKey).push(partRow)
    })
    const partRows = [...standaloneRows]
    sharedGroupRows.forEach((rows, groupIndex) => {
      const masterRow = rows.find((item) => item.sharedGroupRole === 'master') || rows[0]
      const followerRows = rows.filter((item) => item.partId !== masterRow.partId)
      partRows.push(createSharedMasterRow(masterRow, followerRows, projectKey, moldKey, moldIndex, groupIndex))
    })
    const [firstPart] = partRows
    if (!firstPart) {
      return null
    }
    const selectablePartIds = uniqueNumberList(partRows.flatMap((item) => selectablePartIdsOf(item)))
    const blockedPartCount = Math.max(partRows.length - selectablePartIds.length, 0)
    return {
      rowKey: `PROJECT_${projectKey}_MOLD_${moldKey}_${projectIndex}_${moldIndex}`,
      rowType: 'mold',
      displayProjectNo: '',
      projectNo: firstPart.projectNo,
      moldId: firstPart.moldId,
      moldNo: firstPart.moldNo,
      moldName: firstPart.moldName,
      partNo: '',
      partName: '',
      bomScopeLabel: '',
      bomVersion: '',
      bomCount: sumBomCount(partRows),
      processName: '',
      partQuantity: partRows.reduce((sum, item) => sum + Number(item.partQuantity || 0), 0),
      remainingQuantity: partRows.reduce((sum, item) => sum + Number(item.remainingQuantity || 0), 0),
      totalPartCount: partRows.length,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount,
      selectablePartIds,
      selectable: selectablePartIds.length > 0,
      blockReason: summarizeGroupBlockReason(partRows),
      children: partRows,
    }
  }

  return Array.from(projectMap.entries()).map(([projectKey, moldMap], projectIndex) => {
    const moldEntries = Array.from(moldMap.entries())
    const [, firstMoldItems = []] = moldEntries[0] || []
    const [firstPart] = firstMoldItems
    if (!firstPart) {
      return null
    }

    const moldRows = moldEntries.map(([moldKey, items], moldIndex) => {
      return buildMoldRow(projectKey, moldKey, items, moldIndex, projectIndex)
    }).filter(Boolean)
    const selectablePartIds = uniqueNumberList(moldRows.flatMap((item) => selectablePartIdsOf(item)))
    const totalPartCount = moldRows.reduce((sum, item) => sum + Number(item.totalPartCount || 0), 0)
    const blockedPartCount = Math.max(totalPartCount - selectablePartIds.length, 0)
    const allPartRows = moldRows.flatMap((item) => item.children || [])

    return {
      rowKey: `PROJECT_${projectKey}_${projectIndex}`,
      rowType: 'project',
      displayProjectNo: firstPart.projectNo || '',
      projectNo: firstPart.projectNo,
      moldId: undefined,
      moldNo: '',
      moldName: '',
      partNo: '',
      partName: '',
      bomScopeLabel: '',
      bomVersion: '',
      bomCount: sumBomCount(allPartRows),
      processName: '',
      partQuantity: moldRows.reduce((sum, item) => sum + Number(item.partQuantity || 0), 0),
      remainingQuantity: moldRows.reduce((sum, item) => sum + Number(item.remainingQuantity || 0), 0),
      totalPartCount,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount,
      selectablePartIds,
      selectable: selectablePartIds.length > 0,
      blockReason: summarizeGroupBlockReason(allPartRows),
      children: moldRows,
    }
  }).filter(Boolean)
})

function toCandidateTreeFlatRow(row, level = 0) {
  const { children, ...rest } = row
  return {
    ...rest,
    level,
    childCount: Array.isArray(children) ? children.length : 0,
    rawChildren: Array.isArray(children) ? children : [],
  }
}

const candidateTreeFlatRows = computed(() => {
  const rows = []
  groupedCandidateList.value.forEach((projectRow) => {
    rows.push(toCandidateTreeFlatRow(projectRow, 0))
    if (!expandedCandidateProjectKeys.value.has(projectRow.rowKey)) {
      return
    }
    const moldRows = projectRow.children || []
    moldRows.forEach((moldRow) => {
      rows.push(toCandidateTreeFlatRow(moldRow, 1))
      if (!expandedCandidateMoldKeys.value.has(moldRow.rowKey)) {
        return
      }
      const partRows = moldRow.children || []
      partRows.forEach((partRow) => {
        rows.push(toCandidateTreeFlatRow(partRow, 2))
        if (partRow.rowType !== 'sharedMaster' || !expandedCandidateSharedKeys.value.has(partRow.rowKey)) {
          return
        }
        const followerRows = partRow.children || []
        followerRows.forEach((followerRow) => {
          rows.push(toCandidateTreeFlatRow(followerRow, 3))
        })
      })
    })
  })
  return rows
})
const sumQualifiedQuantity = computed(() => {
  return filteredWorkOrderList.value.reduce((sum, item) => sum + Number(item.qualifiedQuantity || 0), 0)
})
const displayWorkOrderList = computed(() => applyWorkOrderGroupDisplayState(workOrderList.value))
const filteredWorkOrderList = computed(() => {
  const eventType = queryParams.value.eventType
  if (!eventType) {
    return displayWorkOrderList.value
  }
  return displayWorkOrderList.value.filter((item) => {
    if (eventType === 'start') {
      return !!item.actualStartTime
    }
    if (eventType === 'finish') {
      return !!item.actualEndTime
    }
    if (eventType === 'quality') {
      return Number(item.qualifiedQuantity || 0) > 0 || Number(item.unqualifiedQuantity || 0) > 0 || Number(item.status) === 3
    }
    if (eventType === 'pause') {
      return Number(item.status) === 2
    }
    if (eventType === 'reschedule') {
      return Number(item.rescheduleRequestStatus || 0) > 0 || Number(item.abnormalStatus || 0) === 4
    }
    if (eventType === 'repair') {
      return !!item.repairOrderNo || Number(item.abnormalStatus || 0) === 1
    }
    return true
  })
})
const workOrderTreeRows = computed(() => {
  const projectMap = new Map()
  filteredWorkOrderList.value.forEach((item, index) => {
    const projectKey = item.projectNo || `NO_PROJECT_${index}`
    if (!projectMap.has(projectKey)) {
      projectMap.set(projectKey, new Map())
    }
    const moldMap = projectMap.get(projectKey)
    const moldKey = item.moldNo || item.moldId || `NO_MOLD_${index}`
    if (!moldMap.has(moldKey)) {
      moldMap.set(moldKey, [])
    }
    moldMap.get(moldKey).push(item)
  })

  return Array.from(projectMap.entries()).map(([projectKey, moldMap], projectIndex) => {
    const moldRows = Array.from(moldMap.entries()).map(([moldKey, orders], moldIndex) => {
      const firstOrder = orders[0] || {}
      const orderRows = orders.map((order, orderIndex) => ({
        ...order,
        rowType: 'order',
        rowKey: `ORDER_${order.id || order.orderNo || orderIndex}`
      }))
      return {
        rowType: 'mold',
        rowKey: `PROJECT_${projectKey}_MOLD_${moldKey}_${moldIndex}`,
        projectNo: firstOrder.projectNo,
        moldNo: firstOrder.moldNo,
        moldType: firstOrder.moldType,
        orderCount: orderRows.length,
        partQuantity: sumWorkOrderNumber(orderRows, 'partQuantity'),
        planQuantity: sumWorkOrderNumber(orderRows, 'planQuantity'),
        completedQuantity: sumWorkOrderNumber(orderRows, 'completedQuantity'),
        qualifiedQuantity: sumWorkOrderNumber(orderRows, 'qualifiedQuantity'),
        children: orderRows
      }
    })
    const orderRows = moldRows.flatMap((item) => item.children || [])
    return {
      rowType: 'project',
      rowKey: `PROJECT_${projectKey}_${projectIndex}`,
      projectNo: moldRows[0]?.projectNo || projectKey,
      orderCount: orderRows.length,
      partQuantity: sumWorkOrderNumber(orderRows, 'partQuantity'),
      planQuantity: sumWorkOrderNumber(orderRows, 'planQuantity'),
      completedQuantity: sumWorkOrderNumber(orderRows, 'completedQuantity'),
      qualifiedQuantity: sumWorkOrderNumber(orderRows, 'qualifiedQuantity'),
      children: moldRows
    }
  })
})
const workOrderGroupTotal = computed(() => workOrderTreeRows.value.length)
const pagedWorkOrderTreeRows = computed(() => {
  const pageNum = Math.max(1, Number(queryParams.value.pageNum || 1))
  const pageSize = Math.max(1, Number(queryParams.value.pageSize || 10))
  const start = (pageNum - 1) * pageSize
  return workOrderTreeRows.value.slice(start, start + pageSize)
})
const workOrderTreeFlatRows = computed(() => {
  const rows = []
  pagedWorkOrderTreeRows.value.forEach((projectRow) => {
    rows.push(workOrderDisplayRow(projectRow))
    if (!workOrderTreeIsExpanded(projectRow)) return
    ;(projectRow.children || []).forEach((moldRow) => {
      rows.push(workOrderDisplayRow(moldRow))
      if (!workOrderTreeIsExpanded(moldRow)) return
      ;(moldRow.children || []).forEach((orderRow) => {
        rows.push(workOrderDisplayRow(orderRow))
      })
    })
  })
  return rows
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
const repairDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const updateDisabled = computed(() => {
  return !selectedWorkOrder.value || selectedWorkOrderPaused.value
})
const reportDisabled = computed(() => {
  const status = Number(selectedWorkOrder.value?.status)
  return !selectedWorkOrder.value || ![0, 1, 5].includes(status)
})
const rescheduleApplyDisabled = computed(() => {
  if (!selectedWorkOrder.value || selectedWorkOrderPaused.value) {
    return true
  }
  const rescheduleStatus = Number(selectedWorkOrder.value.rescheduleRequestStatus ?? 0)
  return rescheduleStatus > 0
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
      title: '已展示当前可生成工单的零件；生成后将创建零件级工单。',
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
  return `对账口径：可生成零件数 = ${candidateSelectableCount.value}；预计生成工单数 = 可生成零件数 ${candidateExpectedWorkOrderCount.value}；当前相关工单数 = ${candidatePendingPoolTotal.value}。`
})
const travelerPreviewTitleSuffix = computed(() => firstTravelerValue(
  electronicOrderForm.value?.workOrder?.orderNo,
  electronicOrderForm.value?.workOrder?.partNo,
  electronicOrderForm.value?.workOrder?.moldNo
))
const travelerPrimaryMaterialRow = computed(() => electronicOrderForm.value?.materialRows?.[0] || {})
const travelerPrimaryMaterialName = computed(() => firstTravelerValue(
  travelerPrimaryMaterialRow.value.materialName,
  travelerPrimaryMaterialRow.value.materialNo,
  electronicOrderForm.value?.workOrder?.materialName
))
const travelerPrimaryMaterialSpec = computed(() => firstTravelerValue(
  travelerPrimaryMaterialRow.value.specification,
  travelerPrimaryMaterialRow.value.specificationModel,
  travelerPrimaryMaterialRow.value.spec
))
const travelerDispatcherName = computed(() => firstTravelerValue(
  electronicOrderForm.value?.scheduleInfo?.workerName,
  electronicOrderForm.value?.workOrder?.workerName,
  electronicOrderForm.value?.templateInfo?.generatedBy
))
const travelerQualityRequirement = computed(() => {
  const workOrder = electronicOrderForm.value?.workOrder || {}
  const values = [
    workOrder.processRequirement,
    workOrder.qualityRequirement,
    workOrder.requirement,
    workOrder.remark
  ].map((item) => String(item || '').trim()).filter(Boolean)
  return values.length ? values.join('；') : '按图纸/程序要求加工，关键尺寸与孔位完工自检。'
})
const travelerMaterialPreviewRows = computed(() => {
  const rows = Array.isArray(electronicOrderForm.value?.materialRows) ? electronicOrderForm.value.materialRows : []
  return rows.map((item, index) => ({ ...item, __previewIndex: index + 1 }))
})
const travelerOperationRecordMap = computed(() => {
  const map = new Map()
  const rows = Array.isArray(electronicOrderForm.value?.scheduleRecordRows) ? electronicOrderForm.value.scheduleRecordRows : []
  rows.forEach((item) => {
    travelerOperationRecordKeys(item).forEach((key) => {
      if (key && !map.has(key)) {
        map.set(key, item)
      }
    })
  })
  return map
})
const travelerOperationPreviewRows = computed(() => {
  const rows = Array.isArray(electronicOrderForm.value?.operationRows) ? electronicOrderForm.value.operationRows : []
  if (rows.length) {
    return rows.map((item, index) => ({ ...item, __previewIndex: index + 1 }))
  }
  const recordRows = Array.isArray(electronicOrderForm.value?.scheduleRecordRows) ? electronicOrderForm.value.scheduleRecordRows : []
  return recordRows.map((item, index) => ({ ...item, __previewIndex: index + 1 }))
})
const electronicArchiveStatusText = computed(() => {
  return electronicOrderForm.value?.archiveSnapshot?.archivedAt ? '已归档' : '未归档'
})

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function createEmptyElectronicOrderForm() {
  return {
    workOrder: {},
    operationRows: [],
    scheduleRecordRows: [],
    productionRecordRows: [],
    exceptionRecordRows: [],
    materialRows: [],
    scheduleInfo: {},
    siteRecord: {},
    qrCode: {},
    templateInfo: {},
    archiveSnapshot: {}
  }
}

function firstTravelerValue(...values) {
  const value = values.find((item) => item !== undefined && item !== null && item !== '')
  return value === undefined || value === null || value === '' ? '--' : value
}

function uniqueTravelerKeys(values = []) {
  return Array.from(new Set(values.map((item) => String(item ?? '').trim()).filter(Boolean)))
}

function travelerFaceKeys(row = {}) {
  return uniqueTravelerKeys([row.faceDetail, row.faceName, row.faceCode])
}

function travelerOperationRecordKeys(row = {}) {
  const faceKeys = travelerFaceKeys(row)
  const baseKeys = uniqueTravelerKeys([row.operationName, row.operationNo])
  const strictKeys = [
    row.operationDisplayName,
    ...baseKeys.flatMap((baseKey) => faceKeys.map((faceKey) => `${baseKey}-${faceKey}`))
  ]
  const fallbackKeys = faceKeys.length || isTravelerQualityRecord(row) ? [] : [row.operationNo, row.operationName, row.index]
  return uniqueTravelerKeys([...strictKeys, ...fallbackKeys])
}

function travelerOperationRecord(row = {}) {
  const keys = travelerOperationRecordKeys(row)
  return keys.map((key) => travelerOperationRecordMap.value.get(key)).find(Boolean) || {}
}

function travelerOperationRequirement(row = {}) {
  return firstTravelerValue(row.processRequirement, row.requirement, row.operationContent, row.workContent, row.remark)
}

function travelerOperationStatus(row = {}) {
  const record = travelerOperationRecord(row)
  const explicitStatusLabel = String(record.statusLabel || record.status_label || '').trim()
  if (explicitStatusLabel) {
    return explicitStatusLabel
  }
  const explicitStatus = String(record.status || record.operationStatus || record.operation_status || '').trim().toLowerCase()
  const explicitStatusMap = {
    completed: '已完成',
    pending_quality: '待质检',
    running: '进行中',
    paused: '暂停',
    scheduled: '未开始',
    not_started: '未开始',
    sendback: '已派回',
    canceled: '已取消',
    outsourced: '已委外'
  }
  if (explicitStatusMap[explicitStatus]) {
    return explicitStatusMap[explicitStatus]
  }
  const latestReportType = String(record.latestReportType || record.latest_report_type || record.reportType || '').trim().toLowerCase()
  if (latestReportType === 'quality') {
    return '已完成'
  }
  if (latestReportType === 'complete') {
    return '待质检'
  }
  const hasQuantityDone = [record.actualQuantity, record.qualifiedQuantity].some((item) => Number(item || 0) > 0)
  if (record.actualEndTime || hasQuantityDone) {
    return '待质检'
  }
  const startValues = [record.actualStartTime, record.reportTime, record.operatorName].filter((item) => item !== undefined && item !== null && item !== '')
  return startValues.length ? '进行中' : '未开始'
}

function travelerOperationStatusClass(row = {}) {
  const status = travelerOperationStatus(row)
  if (status === '已完成') return 'traveler-status-done'
  if (status === '待质检') return 'traveler-status-quality'
  if (status === '进行中') return 'traveler-status-running'
  return 'traveler-status-not-started'
}

function travelerScrapReworkText(record = {}) {
  const scrapQuantity = Number(record.scrapQuantity || 0)
  const reworkQuantity = Number(record.reworkQuantity || 0)
  const scrapText = scrapQuantity > 0 ? formatElectronicOrderNumber(record.scrapQuantity) : ''
  const reworkText = reworkQuantity > 0 ? formatElectronicOrderNumber(record.reworkQuantity) : ''
  const parts = []
  if (scrapText) {
    parts.push(`报废 ${scrapText}`)
  }
  if (reworkText) {
    parts.push(`返修 ${reworkText}`)
  }
  return parts.join(' / ') || '--'
}

function travelerOperationRemark(row = {}) {
  if (isTravelerQualityRecord(row)) {
    return ''
  }
  const remark = travelerOperationRecord(row).scheduleRemark
  return isTravelerQualityDispositionRemark(remark) ? '' : formatDisplayValue(remark)
}

function isTravelerQualityDispositionRemark(value) {
  const text = String(value ?? '').trim()
  if (!text) return false
  return ['质检失败', '质量异常', '异常ID=', '返修测试', '报废测试', '报废补做'].some((keyword) => text.includes(keyword))
}

function isTravelerQualityRecord(row = {}) {
  const sourceType = String(row.sourceType || row.source_type || '').trim().toLowerCase()
  const reportType = String(row.reportType || row.report_type || row.latestReportType || row.latest_report_type || '').trim().toLowerCase()
  const reportTypeLabel = String(row.reportTypeLabel || row.report_type_label || '').trim()
  const operationNo = String(row.operationNo || row.operation_no || '').trim().toUpperCase()
  const operationName = String(row.operationName || row.operation_name || '').trim()
  return operationNo === 'QC' || ['质检', '检验', '检查'].includes(operationName) || (sourceType === 'work_order' && (reportType === '5' || reportTypeLabel.includes('质检')))
}

function travelerQualitySummary() {
  const form = electronicOrderForm.value || {}
  const workOrder = form.workOrder || {}
  const productionQualityRows = Array.isArray(form.productionRecordRows) ? form.productionRecordRows.filter(isTravelerQualityRecord) : []
  const scheduleQualityRows = Array.isArray(form.scheduleRecordRows) ? form.scheduleRecordRows.filter(isTravelerQualityRecord) : []
  const quantityRows = productionQualityRows.length ? productionQualityRows : scheduleQualityRows
  const sumField = (field) => quantityRows.reduce((sum, item) => sum + Number(item[field] || 0), 0)
  const qualifiedQuantity = sumField('qualifiedQuantity') || Number(workOrder.qualifiedQuantity || 0)
  const unqualifiedQuantity = sumField('unqualifiedQuantity') || Number(workOrder.unqualifiedQuantity || 0)
  const reworkQuantity = sumField('reworkQuantity')
  const scrapQuantity = sumField('scrapQuantity')
  const inspected = Boolean(quantityRows.length || qualifiedQuantity > 0 || unqualifiedQuantity > 0 || reworkQuantity > 0 || scrapQuantity > 0 || Number(workOrder.status) === 3)
  return { inspected, qualifiedQuantity, unqualifiedQuantity, reworkQuantity, scrapQuantity }
}

function travelerQualityRemarkText() {
  const form = electronicOrderForm.value || {}
  const textOf = (value) => String(value ?? '').trim()
  const normalize = (value) => textOf(value).replace(/\s+/g, ' ')
  const pickRemark = (row = {}) => firstTravelerValue(
    row.scheduleRemark,
    row.schedule_remark,
    row.qualityRemark,
    row.quality_remark,
    row.qualityReason,
    row.quality_reason,
    row.remark,
    row.qualityDispositionText,
    row.quality_disposition_text
  )
  const qualityRows = [
    ...(Array.isArray(form.productionRecordRows) ? form.productionRecordRows : []),
    ...(Array.isArray(form.scheduleRecordRows) ? form.scheduleRecordRows : [])
  ].filter(isTravelerQualityRecord)
  const qualityRemark = qualityRows.map(pickRemark).map(normalize).find((item) => item && item !== '--')
  if (qualityRemark) {
    return qualityRemark
  }
  return ''
}

function travelerFinalQualityChecked(type) {
  const summary = travelerQualitySummary()
  if (!summary.inspected) return false
  if (type === 'pass') {
    return summary.qualifiedQuantity > 0 && summary.unqualifiedQuantity === 0 && summary.reworkQuantity === 0 && summary.scrapQuantity === 0
  }
  if (type === 'unqualified') return summary.unqualifiedQuantity > 0
  if (type === 'rework') return summary.reworkQuantity > 0
  if (type === 'scrap') return summary.scrapQuantity > 0
  return false
}

function travelerProcessNoExceptionChecked() {
  const form = electronicOrderForm.value || {}
  const workOrder = form.workOrder || {}
  const hasExceptionRows = Array.isArray(form.exceptionRecordRows) && form.exceptionRecordRows.length > 0
  return !(
    hasExceptionRows ||
    Number(workOrder.abnormalStatus || 0) > 0 ||
    Number(workOrder.rescheduleRequestStatus || 0) > 0 ||
    Boolean(workOrder.repairOrderNo || workOrder.repair_order_no)
  )
}

function travelerCheckBoxClass(checked) {
  return ['traveler-check-box', { 'is-checked': checked }]
}

function travelerMaterialRemark(row = {}) {
  return [row.statusLabel, row.statusName, row.remark].map((item) => String(item || '').trim()).filter(Boolean).join('；') || ''
}

function normalizeElectronicOrder(source = {}) {
  const workOrder = { ...(source.workOrder || {}) }
  const scheduleInfo = { ...(source.scheduleInfo || {}) }
  const siteRecord = { ...(source.siteRecord || {}) }
  const operationRows = Array.isArray(source.operationRows) ? source.operationRows.map((item) => normalizeElectronicOrderOperationRow(item, workOrder, scheduleInfo, siteRecord)) : []
  const scheduleRecordRows = Array.isArray(source.scheduleRecordRows)
    ? source.scheduleRecordRows.map((item) => normalizeElectronicOrderOperationRow(item, workOrder, scheduleInfo, siteRecord))
    : []
  const productionRecordRows = Array.isArray(source.productionRecordRows)
    ? source.productionRecordRows.map((item) => normalizeElectronicOrderOperationRow(item, workOrder, scheduleInfo, siteRecord))
    : []
  const exceptionRecordRows = Array.isArray(source.exceptionRecordRows)
    ? source.exceptionRecordRows.map((item) => ({ ...item }))
    : []
  return {
    workOrder,
    operationRows,
    scheduleRecordRows,
    productionRecordRows,
    exceptionRecordRows,
    materialRows: Array.isArray(source.materialRows) ? source.materialRows.map((item) => ({ ...item })) : [],
    scheduleInfo,
    siteRecord,
    qrCode: { ...(source.qrCode || {}) },
    templateInfo: { ...(source.templateInfo || {}) },
    archiveSnapshot: { ...(source.archiveSnapshot || {}) }
  }
}

function buildElectronicOrderScheduleRecordRows(operationRows = [], workOrder = {}, scheduleInfo = {}, siteRecord = {}) {
  const rowMap = new Map()
  operationRows.forEach((item) => {
    const operationKey = item.operationNo || item.operationName || item.index
    if (!operationKey || rowMap.has(operationKey)) {
      return
    }
    rowMap.set(operationKey, normalizeElectronicOrderOperationRow({
      ...item,
      index: rowMap.size + 1,
      scheduleRemark: ''
    }, workOrder, scheduleInfo, siteRecord))
  })
  return Array.from(rowMap.values())
}

function aggregateElectronicOrderScheduleRecordRows(rows = []) {
  const rowMap = new Map()
  rows.forEach((item) => {
    const operationKey = String(item.operationName || item.operationNo || item.index || '').trim()
    if (!operationKey) {
      return
    }
    if (!rowMap.has(operationKey)) {
      rowMap.set(operationKey, {
        ...item,
        index: rowMap.size + 1,
        operatorName: joinDistinctValues([item.operatorName]),
        equipmentName: joinDistinctValues([item.equipmentName]),
        actualHours: sumElectronicOrderNumber([item.actualHours]),
        actualStartTime: minElectronicOrderTime([item.actualStartTime]),
        actualEndTime: maxElectronicOrderTime([item.actualEndTime]),
        plannedQuantity: maxElectronicOrderNumber([item.plannedQuantity]),
        actualQuantity: maxElectronicOrderNumber([item.actualQuantity]),
        qualifiedQuantity: maxElectronicOrderNumber([item.qualifiedQuantity]),
        reworkQuantity: maxElectronicOrderNumber([item.reworkQuantity]),
        scrapQuantity: maxElectronicOrderNumber([item.scrapQuantity]),
        scheduleRemark: joinDistinctValues([item.scheduleRemark])
      })
      return
    }

    const target = rowMap.get(operationKey)
    target.operatorName = joinDistinctValues([target.operatorName, item.operatorName])
    target.equipmentName = joinDistinctValues([target.equipmentName, item.equipmentName])
    target.actualHours = sumElectronicOrderNumber([target.actualHours, item.actualHours])
    target.actualStartTime = minElectronicOrderTime([target.actualStartTime, item.actualStartTime])
    target.actualEndTime = maxElectronicOrderTime([target.actualEndTime, item.actualEndTime])
    target.plannedQuantity = maxElectronicOrderNumber([target.plannedQuantity, item.plannedQuantity])
    target.actualQuantity = maxElectronicOrderNumber([target.actualQuantity, item.actualQuantity])
    target.qualifiedQuantity = maxElectronicOrderNumber([target.qualifiedQuantity, item.qualifiedQuantity])
    target.reworkQuantity = maxElectronicOrderNumber([target.reworkQuantity, item.reworkQuantity])
    target.scrapQuantity = maxElectronicOrderNumber([target.scrapQuantity, item.scrapQuantity])
    target.scheduleRemark = joinDistinctValues([target.scheduleRemark, item.scheduleRemark])
  })
  return Array.from(rowMap.values())
}

function joinDistinctValues(values = []) {
  return Array.from(
    new Set(
      values
        .flatMap((item) => String(item ?? '').split('、'))
        .map((item) => item.trim())
        .filter(Boolean)
    )
  ).join('、')
}

function sumElectronicOrderNumber(values = []) {
  let hasNumber = false
  const total = values.reduce((sum, item) => {
    if (item === undefined || item === null || item === '') {
      return sum
    }
    const numericValue = Number(item)
    if (Number.isNaN(numericValue)) {
      return sum
    }
    hasNumber = true
    return sum + numericValue
  }, 0)
  return hasNumber ? total : ''
}

function maxElectronicOrderNumber(values = []) {
  const numericValues = values
    .filter((item) => item !== undefined && item !== null && item !== '')
    .map((item) => Number(item))
    .filter((item) => !Number.isNaN(item))
  return numericValues.length ? Math.max(...numericValues) : ''
}

function sortElectronicOrderTimes(values = []) {
  return values
    .filter((item) => item !== undefined && item !== null && item !== '')
    .map((item) => ({
      value: item,
      sortKey: Number.isNaN(Date.parse(item)) ? String(item) : Date.parse(item)
    }))
    .sort((a, b) => {
      if (typeof a.sortKey === 'number' && typeof b.sortKey === 'number') {
        return a.sortKey - b.sortKey
      }
      return String(a.sortKey).localeCompare(String(b.sortKey))
    })
}

function minElectronicOrderTime(values = []) {
  return sortElectronicOrderTimes(values)[0]?.value || ''
}

function maxElectronicOrderTime(values = []) {
  const sortedValues = sortElectronicOrderTimes(values)
  return sortedValues[sortedValues.length - 1]?.value || ''
}

function formatScheduleOperationName(row = {}) {
  if (row.operationDisplayName) {
    return row.operationDisplayName
  }
  return [row.operationName, row.faceDetail].filter(Boolean).join('-') || '--'
}

function normalizeElectronicOrderOperationRow(item = {}, workOrder = {}, scheduleInfo = {}, siteRecord = {}) {
  return {
    ...item,
    isOutsourced: item.isOutsourced ?? item.outsourceFlag ?? '否',
    partName: item.partName ?? workOrder.partName,
    operatorName: item.operatorName ?? scheduleInfo.workerName,
    equipmentName: item.equipmentName ?? scheduleInfo.equipmentName,
    reportTime: item.reportTime ?? '',
    reportType: item.reportType ?? '',
    reportTypeLabel: item.reportTypeLabel ?? '',
    faceDetail: item.faceDetail ?? item.faceName ?? '',
    operationDisplayName: item.operationDisplayName ?? '',
    actualHours: item.actualHours ?? '',
    actualStartTime: item.actualStartTime ?? '',
    plannedQuantity: item.plannedQuantity ?? workOrder.planQuantity,
    actualQuantity: item.actualQuantity ?? '',
    actualEndTime: item.actualEndTime ?? '',
    qualifiedQuantity: item.qualifiedQuantity ?? '',
    unqualifiedQuantity: item.unqualifiedQuantity ?? item.unqualified_quantity ?? '',
    reworkQuantity: item.reworkQuantity ?? '',
    scrapQuantity: item.scrapQuantity ?? '',
    qualityDispositionText: item.qualityDispositionText ?? item.quality_disposition_text ?? '',
    scheduleRemark: item.scheduleRemark ?? ''
  }
}

function num(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function normalizeWorkOrder(source = {}) {
  return {
    ...source,
    id: num(source.id),
    orderNo: source.orderNo ?? source.order_no,
    projectNo: source.projectNo ?? source.project_no,
    scheduleId: num(source.scheduleId ?? source.schedule_id),
    scheduleNo: source.scheduleNo ?? source.schedule_no,
    moldId: num(source.moldId ?? source.mold_id),
    moldNo: source.moldNo ?? source.mold_no,
    moldName: source.moldName ?? source.mold_name,
    moldType: source.moldType ?? source.mold_type,
    partId: num(source.partId ?? source.part_id),
    partNo: source.partNo ?? source.part_no,
    partName: source.partName ?? source.part_name,
    partQuantity: source.partQuantity ?? source.part_quantity,
    processId: num(source.processId ?? source.process_id),
    processName: source.processName ?? source.process_name,
    operationId: num(source.operationId ?? source.operation_id),
    operationNo: source.operationNo ?? source.operation_no,
    operationName: source.operationName ?? source.operation_name,
    operationSequence: source.operationSequence ?? source.operation_sequence,
    planQuantity: source.planQuantity ?? source.plan_quantity,
    completedQuantity: source.completedQuantity ?? source.completed_quantity,
    qualifiedQuantity: source.qualifiedQuantity ?? source.qualified_quantity,
    unqualifiedQuantity: source.unqualifiedQuantity ?? source.unqualified_quantity,
    planStartTime: source.planStartTime ?? source.plan_start_time,
    planEndTime: source.planEndTime ?? source.plan_end_time,
    actualStartTime: source.actualStartTime ?? source.actual_start_time,
    actualEndTime: source.actualEndTime ?? source.actual_end_time,
    planHours: source.planHours ?? source.plan_hours,
    reserveHours: source.reserveHours ?? source.reserve_hours,
    actualHours: source.actualHours ?? source.actual_hours,
    sourceType: source.sourceType ?? source.source_type,
    scheduleStatus: source.scheduleStatus ?? source.schedule_status,
    conflictReason: source.conflictReason ?? source.conflict_reason,
    bomVersion: source.bomVersion ?? source.bom_version,
    abnormalStatus: source.abnormalStatus ?? source.abnormal_status,
    repairOrderId: num(source.repairOrderId ?? source.repair_order_id),
    repairOrderNo: source.repairOrderNo ?? source.repair_order_no,
    rescheduleRequestStatus: source.rescheduleRequestStatus ?? source.reschedule_request_status,
    rescheduleRequestReason: source.rescheduleRequestReason ?? source.reschedule_request_reason,
    rescheduleRequestTime: source.rescheduleRequestTime ?? source.reschedule_request_time,
    rescheduleProcessedTime: source.rescheduleProcessedTime ?? source.reschedule_processed_time,
    rescheduleProcessedNote: source.rescheduleProcessedNote ?? source.reschedule_processed_note,
    createdAt: source.createdAt ?? source.created_at,
    updatedAt: source.updatedAt ?? source.updated_at,
  }
}

function applyWorkOrderGroupDisplayState(rows = []) {
  const groupStateMap = new Map()
  rows.forEach((item) => {
    const orderNo = String(item.orderNo || '').trim()
    if (!orderNo) {
      return
    }
    const current = groupStateMap.get(orderNo) || {
      hasRepairPause: false,
      hasPauseStatus: false,
    }
    if (Number(item.abnormalStatus || 0) === 1) {
      current.hasRepairPause = true
    }
    if (Number(item.status || 0) === 2) {
      current.hasPauseStatus = true
    }
    groupStateMap.set(orderNo, current)
  })

  return rows.map((item) => {
    const orderNo = String(item.orderNo || '').trim()
    const groupState = groupStateMap.get(orderNo)
    if (!groupState) {
      return item
    }
    const nextItem = { ...item }
    if (groupState.hasRepairPause) {
      nextItem.abnormalStatus = 1
      if (![3, 4].includes(Number(nextItem.status)) && groupState.hasPauseStatus) {
        nextItem.status = 2
      }
    }
    return nextItem
  })
}

function sumWorkOrderNumber(rows = [], key) {
  return rows.reduce((sum, item) => {
    const value = Number(item?.[key] ?? 0)
    return Number.isFinite(value) ? sum + value : sum
  }, 0)
}

function workOrderDisplayRow(row = {}) {
  const { children, ...displayRow } = row
  return {
    ...displayRow,
    childCount: Array.isArray(children) ? children.length : 0,
    _children: Array.isArray(children) ? children : []
  }
}

function workOrderTreeCanExpand(row = {}) {
  return ['project', 'mold'].includes(row.rowType) && Number(row.childCount || row.children?.length || 0) > 0
}

function workOrderTreeIsExpanded(row = {}) {
  if (row.rowType === 'project') return expandedWorkOrderProjectKeys.value.has(row.rowKey)
  if (row.rowType === 'mold') return expandedWorkOrderMoldKeys.value.has(row.rowKey)
  return false
}

function toggleWorkOrderTreeRow(row = {}) {
  if (!workOrderTreeCanExpand(row)) return
  const targetRef = row.rowType === 'project' ? expandedWorkOrderProjectKeys : expandedWorkOrderMoldKeys
  const next = new Set(targetRef.value)
  if (next.has(row.rowKey)) {
    next.delete(row.rowKey)
  } else {
    next.add(row.rowKey)
  }
  targetRef.value = next
}

function resetWorkOrderExpandedState() {
  expandedWorkOrderProjectKeys.value = new Set()
  expandedWorkOrderMoldKeys.value = new Set()
}

function workOrderTreeOrdersOf(row = {}) {
  if (row.rowType === 'order') return row.id ? [row] : []
  const children = Array.isArray(row._children) ? row._children : Array.isArray(row.children) ? row.children : []
  return children.flatMap((child) => workOrderTreeOrdersOf(child))
}

function workOrderTreeRowSelectable(row = {}) {
  if (row.rowType === 'order') return Boolean(row.id)
  if (['project', 'mold'].includes(row.rowType)) return workOrderTreeOrdersOf(row).length > 0
  return false
}

function workOrderTreeRowClassName({ row }) {
  if (row.rowType === 'project') return 'work-order-tree-row is-project'
  if (row.rowType === 'mold') return 'work-order-tree-row is-mold'
  return 'work-order-tree-row is-order'
}

function normalizeWorkOrderGroupPage() {
  const pageSize = Math.max(1, Number(queryParams.value.pageSize || 10))
  const maxPage = Math.max(1, Math.ceil(workOrderGroupTotal.value / pageSize))
  if (Number(queryParams.value.pageNum || 1) > maxPage) {
    queryParams.value.pageNum = maxPage
  }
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
  const reportType = Number(reportForm.value.reportType)
  if (![3, 5].includes(reportType)) {
    callback()
    return
  }
  if (value === undefined || value === null || value === '') {
    callback(new Error(reportType === 5 ? '质检数量不能为空' : '完工数量不能为空'))
    return
  }
  const reportQuantity = Number(value)
  const limitQuantity = reportType === 5
    ? Number(reportForm.value.pendingInspectionQuantity || 0)
    : Number(reportForm.value.remainingQuantity || 0)
  if (reportQuantity < 0) {
    callback(new Error(reportType === 5 ? '质检数量不能小于0' : '完工数量不能小于0'))
    return
  }
  if (reportQuantity > limitQuantity) {
    callback(new Error(reportType === 5 ? `质检数量不能大于待质检数量（${limitQuantity}）` : `完工数量不能大于待完工数量（${limitQuantity}）`))
    return
  }
  if (reportType === 5 && reportQuantity !== limitQuantity) {
    callback(new Error(`质检数量必须等于待质检数量（${limitQuantity}）`))
    return
  }
  if (reportType === 5 && reportQuantity === 0) {
    callback(new Error('质检数量必须大于0'))
    return
  }
  callback()
}

function validateQualifiedQuantity(rule, value, callback) {
  if (Number(reportForm.value.reportType) !== 5) {
    callback()
    return
  }
  const qualifiedQuantity = Number(value ?? 0)
  const unqualifiedQuantity = Number(reportForm.value.unqualifiedQuantity ?? 0)
  const reportQuantity = Number(reportForm.value.reportQuantity || 0)
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error(`合格数量 + 不合格数量必须等于本次质检数量（${reportQuantity}）`))
    return
  }
  callback()
}

function validateUnqualifiedQuantity(rule, value, callback) {
  if (Number(reportForm.value.reportType) !== 5) {
    callback()
    return
  }
  const qualifiedQuantity = Number(reportForm.value.qualifiedQuantity ?? 0)
  const unqualifiedQuantity = Number(value ?? 0)
  const reportQuantity = Number(reportForm.value.reportQuantity || 0)
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error(`合格数量 + 不合格数量必须等于本次质检数量（${reportQuantity}）`))
    return
  }
  callback()
}

function validateFinishedInventoryWarehouse(rule, value, callback) {
  if (Number(reportForm.value.reportType) === 5 && Number(reportForm.value.qualifiedQuantity || 0) > 0 && !value) {
    callback(new Error('请选择成品入库仓库'))
    return
  }
  callback()
}

function validateFinishedInventoryQuantity(rule, value, callback) {
  if (Number(reportForm.value.reportType) !== 5 || Number(reportForm.value.qualifiedQuantity || 0) <= 0) {
    callback()
    return
  }
  const quantity = Number(value || 0)
  const qualifiedQuantity = Number(reportForm.value.qualifiedQuantity || 0)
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

const data = reactive({
  queryParams: { pageNum: 1, pageSize: 10, orderNo: undefined, moldNo: undefined, eventType: undefined, status: undefined },
  candidateQuery: { moldNo: undefined, partNo: undefined, partName: undefined },
  form: {},
  reportForm: {},
  rescheduleForm: {},
  rules: { planQuantity: [{ required: true, validator: validatePlanQuantity, trigger: 'blur' }] },
  reportRules: {
    reportType: [{ required: true, message: '执行类型不能为空', trigger: 'change' }],
    reportQuantity: [{ validator: validateReportQuantity, trigger: ['blur', 'change'] }],
    qualifiedQuantity: [{ validator: validateQualifiedQuantity, trigger: ['blur', 'change'] }],
    unqualifiedQuantity: [{ validator: validateUnqualifiedQuantity, trigger: ['blur', 'change'] }],
    finishedInventoryWarehouseId: [{ validator: validateFinishedInventoryWarehouse, trigger: ['change', 'blur'] }],
    finishedInventoryQuantity: [{ validator: validateFinishedInventoryQuantity, trigger: ['blur', 'change'] }]
  },
  rescheduleRules: {},
})

const { queryParams, candidateQuery, form, reportForm, rescheduleForm, rules, reportRules, rescheduleRules } = toRefs(data)

function sameCandidateQuery(left = {}, right = {}) {
  return ['moldNo', 'partNo', 'partName'].every((key) => (left?.[key] ?? undefined) === (right?.[key] ?? undefined))
}

function hasUsableCandidateCache(cached) {
  if (!cached || !Array.isArray(cached.candidateList)) {
    return false
  }
  if (cached.candidateList.length > 0) {
    return true
  }
  const hasActiveQuery = ['moldNo', 'partNo', 'partName'].some((key) => {
    const value = cached.candidateQuery?.[key]
    return value !== undefined && value !== null && value !== ''
  })
  return hasActiveQuery
}

function restoreViewState() {
  if (isViewStateDirty(VIEW_CACHE_KEY)) {
    return false
  }
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
  if (!cached) {
    return false
  }
  Object.assign(queryParams.value, cached.queryParams || {})
  Object.assign(candidateQuery.value, cached.candidateQuery || {})
  workOrderList.value = Array.isArray(cached.workOrderList) ? cached.workOrderList : []
  total.value = Number(cached.total ?? 0)
  summary.value = cached.summary || {}
  execution.value = cached.execution || {}
  abnormal.value = cached.abnormal || {}
  bomOverview.value = cached.bomOverview || {}
  candidateList.value = Array.isArray(cached.candidateList) ? cached.candidateList : []
  candidatePendingPoolTotal.value = Number(cached.candidatePendingPoolTotal ?? 0)
  return true
}

function persistViewState() {
  saveViewState(VIEW_CACHE_KEY, {
    queryParams: { ...queryParams.value },
    candidateQuery: { ...candidateQuery.value },
    workOrderList: workOrderList.value,
    total: total.value,
    summary: summary.value,
    execution: execution.value,
    abnormal: abnormal.value,
    bomOverview: bomOverview.value,
    candidateList: candidateList.value,
    candidatePendingPoolTotal: candidatePendingPoolTotal.value,
  })
}

function invalidateWorkOrderViewCache() {
  clearViewState(VIEW_CACHE_KEY)
  markViewStateDirty(VIEW_CACHE_KEY)
}

function getList() {
  loading.value = true
  const requestParams = {
    ...queryParams.value,
    pageNum: 1,
    pageSize: WORK_ORDER_FETCH_PAGE_SIZE
  }
  return listWorkOrder(requestParams).then((response) => {
    workOrderList.value = (response.rows || []).map((item) => normalizeWorkOrder(item))
    total.value = response.total || 0
    normalizeWorkOrderGroupPage()
    resetWorkOrderExpandedState()
    persistViewState()
  }).finally(() => {
    loading.value = false
  })
}

function loadWorkOrderOverview(options = {}) {
  const {
    silent = false,
  } = options
  if (!silent) {
    boardLoading.value = true
  }
  return getWorkOrderOverview({ periodType: 'month' }).then((overviewResponse) => {
    const overviewData = overviewResponse.data || {}
    summary.value = overviewData.summary || {}
    execution.value = overviewData.execution || {}
    abnormal.value = overviewData.abnormal || {}
    persistViewState()
  }).finally(() => {
    if (!silent) {
      boardLoading.value = false
    }
  })
}

function loadWorkOrderBomOverview(options = {}) {
  const { silent = true } = options
  if (!silent && !hasBoardSnapshot.value) {
    boardLoading.value = true
  }
  return getWorkOrderBomOverview().then((bomResponse) => {
    bomOverview.value = bomResponse?.data || {}
    persistViewState()
  }).finally(() => {
    if (!silent) {
      boardLoading.value = false
    }
  })
}

function loadWorkOrderBoard(options = {}) {
  const {
    silent = false,
    includeBomOverview = true,
    awaitBomOverview = false,
  } = options
  const overviewRequest = loadWorkOrderOverview({ silent })
  if (!includeBomOverview) {
    return overviewRequest
  }
  if (awaitBomOverview) {
    return Promise.all([overviewRequest, loadWorkOrderBomOverview({ silent })])
  }
  return overviewRequest.then((result) => {
    void loadWorkOrderBomOverview({ silent: true })
    return result
  })
}

function refreshWorkOrderPage(options = {}) {
  invalidateWorkOrderViewCache()
  return Promise.all([
    loadWorkOrderBoard(options),
    getList()
  ])
}

function applyRouteOrderNoFilter() {
  const routeOrderNo = String(route.query.orderNo || '').trim()
  if (!routeOrderNo) {
    return false
  }
  queryParams.value.pageNum = 1
  queryParams.value.orderNo = routeOrderNo
  return true
}

function getCandidateList() {
  candidateLoading.value = true
  candidateIds.value = []
  candidateTargets.value = []
  expandedCandidateProjectKeys.value = new Set()
  expandedCandidateMoldKeys.value = new Set()
  expandedCandidateSharedKeys.value = new Set()
  candidatePendingPoolTotal.value = 0
  const candidateRequest = listWorkOrderCandidates(candidateQuery.value).then((response) => {
    candidateList.value = response.data || []
  })
  const pendingRequest = listWorkOrder({
    pageNum: 1,
    pageSize: 1,
    moldNo: candidateQuery.value.moldNo,
    partNo: candidateQuery.value.partNo,
    partName: candidateQuery.value.partName,
  }).then((response) => {
    candidatePendingPoolTotal.value = response.total || 0
  }).catch(() => {
    candidatePendingPoolTotal.value = 0
  })
  return Promise.all([candidateRequest, pendingRequest]).then(() => {
    persistViewState()
  }).finally(() => {
    candidateLoading.value = false
  })
}

function ensureCandidateListLoaded(force = false) {
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
  if (
    !force &&
    cached &&
    sameCandidateQuery(cached.candidateQuery || {}, candidateQuery.value) &&
    hasUsableCandidateCache(cached)
  ) {
    candidateList.value = cached.candidateList
    candidatePendingPoolTotal.value = Number(cached.candidatePendingPoolTotal ?? 0)
    return Promise.resolve()
  }
  return getCandidateList()
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function handlePageChange() {
  normalizeWorkOrderGroupPage()
  persistViewState()
}

function applyDefaultQuery() {
  queryParams.value.pageNum = 1
  queryParams.value.orderNo = undefined
  queryParams.value.moldNo = undefined
  queryParams.value.eventType = undefined
  queryParams.value.status = undefined
}

function resetQuery() {
  proxy.resetForm('queryRef')
  applyDefaultQuery()
  handleQuery()
}

function resetCandidateQuery() {
  proxy.resetForm('candidateQueryRef')
  getCandidateList()
}

function handleSelectionChange(selection) {
  const orderMap = new Map()
  ;(selection || []).forEach((item) => {
    workOrderTreeOrdersOf(item).forEach((order) => {
      if (order?.id) {
        orderMap.set(order.id, order)
      }
    })
  })
  selectedRows.value = Array.from(orderMap.values())
  ids.value = selectedRows.value.map((item) => item.id)
  single.value = selectedRows.value.length !== 1
  multiple.value = !selectedRows.value.length
}

function handleCandidateSelectionChange(selection) {
  candidateIds.value = uniqueNumberList(selection.flatMap((item) => selectablePartIdsOf(item)))
  candidateTargets.value = selection.reduce((result, item) => {
    if (item.rowType === 'project' && item.projectNo) {
      result.push({ targetType: 'project', projectNo: item.projectNo })
      return result
    }
    if (item.rowType === 'mold' && item.moldId) {
      result.push({ targetType: 'mold', moldId: item.moldId })
      return result
    }
    if (['part', 'sharedMaster', 'sharedFollower'].includes(item.rowType) && item.partId) {
      result.push({ targetType: 'part', partId: item.partId })
    }
    return result
  }, [])
}

function openGenerateDialog() {
  candidateIds.value = []
  candidateTargets.value = []
  expandedCandidateProjectKeys.value = new Set()
  expandedCandidateMoldKeys.value = new Set()
  expandedCandidateSharedKeys.value = new Set()
  generateOpen.value = true
  invalidateWorkOrderViewCache()
  ensureCandidateListLoaded(true)
}

function openGenerateWorkspace() {
  const query = {}
  if (candidateQuery.value.moldNo) {
    query.moldNo = candidateQuery.value.moldNo
  }
  if (candidateQuery.value.partNo) {
    query.partNo = candidateQuery.value.partNo
  }
  if (candidateQuery.value.partName) {
    query.partName = candidateQuery.value.partName
  }
  generateOpen.value = false
  router.push({
    path: '/production/workOrder-workspace/index',
    query
  })
}

function handleExecutionDetail(row) {
  const targetRow = row || selectedRows.value[0]
  const workOrderId = targetRow?.id || ids.value[0]
  if (!workOrderId) return
  router.push(`/production/workOrder-execution/index/${workOrderId}`)
}

async function loadElectronicOrderDialog(workOrderId, options = {}) {
  if (!workOrderId) {
    return
  }
  const { closeOnError = false, showSuccess = false } = options
  electronicOrderLoading.value = true
  try {
    const response = await getWorkOrderElectronicOrder(workOrderId)
    electronicOrderForm.value = normalizeElectronicOrder(dataOf(response))
    if (showSuccess) {
      ElMessage.success('电子工单已刷新')
    }
  } catch (error) {
    if (closeOnError) {
      electronicOrderOpen.value = false
    }
  } finally {
    electronicOrderLoading.value = false
  }
}

function openElectronicOrderDialog(row) {
  const targetRow = row || selectedRows.value[0]
  const workOrderId = targetRow?.id || ids.value[0]
  if (!workOrderId) {
    ElMessage.warning('请选择一条工单数据')
    return
  }
  electronicOrderWorkOrderId.value = workOrderId
  electronicOrderForm.value = createEmptyElectronicOrderForm()
  electronicOrderQrDataUrl.value = ''
  electronicOrderPreviewTab.value = 'traveler'
  electronicOrderOpen.value = true
  loadElectronicOrderDialog(workOrderId, { closeOnError: true })
}

function refreshElectronicOrderDialog() {
  const workOrderId = electronicOrderWorkOrderId.value
  if (!workOrderId) {
    ElMessage.warning('未获取到工单 ID')
    return
  }
  loadElectronicOrderDialog(workOrderId, { showSuccess: true })
}

function handleElectronicOrderExportCommand(command) {
  exportElectronicOrderExcel(command)
}

function exportElectronicOrderExcel(templateType = 'production_traveler') {
  const workOrderId = electronicOrderWorkOrderId.value
  if (!workOrderId) {
    ElMessage.warning('未获取到工单 ID')
    return
  }
  const workOrder = electronicOrderForm.value.workOrder || {}
  const orderNo = workOrder.orderNo || workOrderId
  const partNo = workOrder.partNo || 'part'
  const exportPayload = {
    ...electronicOrderForm.value,
    templateType,
    qrCodeImageDataUrl: electronicOrderQrDataUrl.value
  }
  const filenamePrefix = templateType === 'production_traveler' ? '生产流转单' : '电子工单系统档案'
  proxy.download(
    `production/workOrder/${workOrderId}/electronic-order/export`,
    exportPayload,
    `${filenamePrefix}_${orderNo}_${partNo}_${parseTime(new Date(), '{y}{m}{d}{h}{i}')}.xlsx`,
    {
      headers: { 'Content-Type': 'application/json;charset=utf-8' },
      transformRequest: [(data) => JSON.stringify(data)]
    }
  )
}

function exportElectronicOrderPdf() {
  ElMessage.warning('PDF导出暂未接入。现有PDF能力主要用于合同PDF解析，电子工单PDF生成需要单独接入生成器。')
}

function openElectronicOrderScanPage() {
  const url = String(electronicOrderForm.value?.qrCode?.url || '').trim()
  if (!url) {
    ElMessage.warning('当前电子工单未生成二维码跳转地址')
    return
  }
  window.open(url, '_blank', 'noopener,noreferrer')
}

function formatElectronicOrderNumber(value) {
  if (value === undefined || value === null || value === '') {
    return ''
  }
  const numericValue = Number(value)
  if (Number.isNaN(numericValue)) {
    return value
  }
  return Number(numericValue.toFixed(3)).toString()
}

function formatElectronicOrderHours(value) {
  const formattedValue = formatElectronicOrderNumber(value)
  return formattedValue === '' ? '--' : `${formattedValue} 小时`
}

function handleElectronicOrderClosed() {
  electronicOrderNcAttachmentOpen.value = false
  electronicOrderNcAttachmentList.value = []
  electronicOrderQrDataUrl.value = ''
  resetElectronicOrderNcPreview()
}

let electronicOrderQrGenerateSeq = 0

async function refreshElectronicOrderQrCode(url) {
  const currentSeq = ++electronicOrderQrGenerateSeq
  const qrUrl = String(url || '').trim()
  if (!qrUrl) {
    electronicOrderQrDataUrl.value = ''
    return
  }
  try {
    const dataUrl = await QRCode.toDataURL(qrUrl, {
      errorCorrectionLevel: 'M',
      margin: 0,
      width: 320
    })
    if (currentSeq === electronicOrderQrGenerateSeq) {
      electronicOrderQrDataUrl.value = dataUrl
    }
  } catch (error) {
    if (currentSeq === electronicOrderQrGenerateSeq) {
      electronicOrderQrDataUrl.value = ''
    }
    console.error('电子工单二维码生成失败:', error)
  }
}

function getElectronicOrderPartId() {
  return num(electronicOrderForm.value?.workOrder?.partId ?? selectedWorkOrder.value?.partId ?? selectedRows.value[0]?.partId)
}

function electronicOrderNcAttachmentResource(row) {
  const partId = getElectronicOrderPartId()
  if (!partId || !row?.fileName) {
    return null
  }
  return {
    name: row.fileName,
    url: `/system/part/${partId}/nc-program-attachments/download?fileName=${encodeURIComponent(row.sourceFileName || row.fileName)}`
  }
}

async function openElectronicOrderNcAttachmentDialog() {
  const partId = getElectronicOrderPartId()
  if (!partId) {
    ElMessage.warning('当前工单未关联零件，无法查看NC程序单附件')
    return
  }
  electronicOrderNcAttachmentOpen.value = true
  electronicOrderNcAttachmentLoading.value = true
  try {
    const response = await getPartNcProgramAttachments(partId)
    electronicOrderNcAttachmentList.value = response?.data ?? response ?? []
  } catch (error) {
    console.error('获取电子工单NC程序单附件失败:', error)
    electronicOrderNcAttachmentList.value = []
  } finally {
    electronicOrderNcAttachmentLoading.value = false
  }
}

async function previewElectronicOrderNcAttachment(row) {
  const attachment = electronicOrderNcAttachmentResource(row)
  if (!attachment) {
    return
  }
  resetElectronicOrderNcPreview()
  electronicOrderNcPreviewOpen.value = true
  electronicOrderNcPreviewLoading.value = true
  electronicOrderNcPreviewTitle.value = attachment.name || 'NC程序单附件预览'
  electronicOrderNcPreviewCurrentRow.value = row
  try {
    electronicOrderNcPreviewSrc.value = await fetchAttachmentObjectUrl(attachment.url)
  } catch (error) {
    electronicOrderNcPreviewLoading.value = false
    console.error('电子工单NC程序单附件预览失败:', error)
    await loadElectronicOrderNcPreviewFallback(row)
  }
}

function resetElectronicOrderNcPreview() {
  revokeAttachmentObjectUrl(electronicOrderNcPreviewSrc.value)
  electronicOrderNcPreviewSrc.value = ''
  electronicOrderNcPreviewTitle.value = ''
  electronicOrderNcPreviewLoading.value = false
  electronicOrderNcPreviewFallbackVisible.value = false
  electronicOrderNcPreviewSheets.value = []
  electronicOrderNcPreviewActiveSheet.value = ''
  electronicOrderNcPreviewCurrentRow.value = null
}

function handleElectronicOrderNcPreviewRendered() {
  electronicOrderNcPreviewLoading.value = false
}

function handleElectronicOrderNcPreviewError(error) {
  console.error('电子工单NC程序单附件渲染失败:', error)
  loadElectronicOrderNcPreviewFallbackByCurrent()
}

async function loadElectronicOrderNcPreviewFallback(row) {
  const partId = getElectronicOrderPartId()
  if (!partId) {
    return
  }
  try {
    const response = await previewPartNcProgramAttachment(partId, row.sourceFileName || row.fileName)
    const data = response?.data ?? response ?? {}
    electronicOrderNcPreviewFallbackVisible.value = true
    electronicOrderNcPreviewSheets.value = Array.isArray(data.sheets) ? data.sheets : []
    electronicOrderNcPreviewActiveSheet.value = electronicOrderNcPreviewSheets.value[0]?.name || ''
    revokeAttachmentObjectUrl(electronicOrderNcPreviewSrc.value)
    electronicOrderNcPreviewSrc.value = ''
  } catch (error) {
    console.error('电子工单NC程序单附件后备预览失败:', error)
    ElMessage.warning(error?.message || 'Excel预览失败，请下载原文件查看')
  } finally {
    electronicOrderNcPreviewLoading.value = false
  }
}

function loadElectronicOrderNcPreviewFallbackByCurrent() {
  if (!electronicOrderNcPreviewCurrentRow.value) {
    ElMessage.warning('Excel预览失败，请下载原文件查看')
    return
  }
  loadElectronicOrderNcPreviewFallback(electronicOrderNcPreviewCurrentRow.value)
}

function getNcPreviewGridStyle(sheet) {
  const columns = [`48px`]
  for (let i = 1; i <= (sheet?.maxColumn || 0); i += 1) {
    columns.push(`${getNcPreviewColumnWidth(sheet, i)}px`)
  }
  const rows = []
  for (let i = 1; i <= (sheet?.maxRow || 0); i += 1) {
    const height = Number(sheet?.rowHeights?.[i] || 15)
    rows.push(`${Math.max(24, height * 1.35)}px`)
  }
  return {
    gridTemplateColumns: columns.join(' '),
    gridTemplateRows: rows.join(' '),
  }
}

function getNcPreviewColumnWidth(sheet, colIndex) {
  const baseWidth = Math.max(48, Number(sheet?.columnWidths?.[colIndex] || 8) * 7)
  let contentWidth = 0
  for (const cell of sheet?.cells || []) {
    if (cell.col !== colIndex) {
      continue
    }
    const text = String(cell.value || '')
    if (!text) {
      continue
    }
    contentWidth = Math.max(contentWidth, getNcPreviewTextWidth(text))
  }
  return Math.min(360, Math.max(baseWidth, contentWidth))
}

function getNcPreviewTextWidth(text) {
  if (!text) {
    return 0
  }
  if (/^[序号刀号刀具转速时间进给备注客户路径日期模号]+$/.test(text)) {
    return Math.max(56, text.length * 18 + 20)
  }
  if (text.includes('\\') || text.includes('/')) {
    return Math.min(360, text.length * 6 + 28)
  }
  if (text.includes('-') && text.length >= 14) {
    return Math.min(240, text.length * 7 + 24)
  }
  if (/[\u4e00-\u9fa5]/.test(text)) {
    return Math.min(180, text.length * 16 + 20)
  }
  return Math.min(160, text.length * 8 + 20)
}

function getNcPreviewRenderedCells(sheet) {
  const cells = []
  const mergeMap = new Map()
  for (const merge of sheet?.merges || []) {
    for (let row = merge.minRow; row <= merge.maxRow; row += 1) {
      for (let col = merge.minCol; col <= merge.maxCol; col += 1) {
        mergeMap.set(`${row}:${col}`, merge)
      }
    }
  }
  const cellMap = new Map((sheet?.cells || []).map((cell) => [`${cell.row}:${cell.col}`, cell]))
  const used = new Set()
  for (let rowIndex = 1; rowIndex <= (sheet?.maxRow || 0); rowIndex += 1) {
    cells.push({
      key: `index-${rowIndex}`,
      type: 'index',
      label: rowIndex,
      className: 'nc-preview-grid__index',
      style: { gridRow: rowIndex, gridColumn: 1 },
    })
    for (let colIndex = 1; colIndex <= (sheet?.maxColumn || 0); colIndex += 1) {
      const key = `${rowIndex}:${colIndex}`
      if (used.has(key)) {
        continue
      }
      const merge = mergeMap.get(key)
      const cell = cellMap.get(key)
      if (merge && (merge.minRow !== rowIndex || merge.minCol !== colIndex)) {
        continue
      }
      const rowspan = getNcPreviewSpanSize(merge, rowIndex, colIndex, 'rowspan')
      const colspan = getNcPreviewSpanSize(merge, rowIndex, colIndex, 'colspan')
      if (merge) {
        for (let row = merge.minRow; row <= merge.maxRow; row += 1) {
          for (let col = merge.minCol; col <= merge.maxCol; col += 1) {
            used.add(`${row}:${col}`)
          }
        }
      } else {
        used.add(key)
      }
      const image = (sheet?.images || []).find((item) => item.fromRow === rowIndex && item.fromCol === colIndex)
      if (image) {
        cells.push({
          key: `img-${rowIndex}-${colIndex}`,
          type: 'image',
          src: image.src,
          alt: image.name,
          className: 'nc-preview-grid__image-cell',
          style: {
            gridRow: `${rowIndex} / span ${rowspan}`,
            gridColumn: `${colIndex + 1} / span ${colspan}`,
          },
        })
        continue
      }
      cells.push({
        key,
        type: 'text',
        text: cell?.value || '',
        className: cell?.value ? 'has-value' : '',
        style: {
          gridRow: `${rowIndex} / span ${rowspan}`,
          gridColumn: `${colIndex + 1} / span ${colspan}`,
        },
      })
    }
  }
  return cells
}

function getNcPreviewSpanSize(merge, rowIndex, colIndex, type) {
  if (!merge) {
    return 1
  }
  if (type === 'rowspan') {
    return Math.max(1, merge.maxRow - rowIndex + 1)
  }
  return Math.max(1, merge.maxCol - colIndex + 1)
}

async function downloadElectronicOrderNcAttachment(row) {
  const attachment = electronicOrderNcAttachmentResource(row)
  if (!attachment) {
    return
  }
  await downloadAttachmentWithAuth(attachment)
}

function formatNcAttachmentFaceCodes(value) {
  if (!Array.isArray(value) || !value.length) {
    return '-'
  }
  return value.join('、')
}

function formatNcAttachmentFileSize(value) {
  const size = Number(value || 0)
  if (!size) {
    return '-'
  }
  if (size < 1024) {
    return `${size} B`
  }
  if (size < 1024 * 1024) {
    return `${(size / 1024).toFixed(1)} KB`
  }
  return `${(size / 1024 / 1024).toFixed(1)} MB`
}

function candidateSelectable(row) {
  if (candidateIsSharedFollower(row)) {
    return false
  }
  if (candidateIsPartLike(row)) {
    return !!row.partId && !!row.selectable
  }
  return Number(row.selectablePartCount || 0) > 0
}

function candidateIsPartLike(row) {
  return ['part', 'sharedMaster', 'sharedFollower'].includes(row?.rowType)
}

function candidateIsSharedFollower(row) {
  return row?.rowType === 'sharedFollower'
}

function candidateTreeCanExpand(row) {
  return ['project', 'mold', 'sharedMaster'].includes(row?.rowType) && Number(row.childCount || 0) > 0
}

function candidateTreeIsExpanded(row) {
  if (row?.rowType === 'project') {
    return expandedCandidateProjectKeys.value.has(row.rowKey)
  }
  if (row?.rowType === 'mold') {
    return expandedCandidateMoldKeys.value.has(row.rowKey)
  }
  if (row?.rowType === 'sharedMaster') {
    return expandedCandidateSharedKeys.value.has(row.rowKey)
  }
  return false
}

function toggleCandidateTreeRow(row) {
  if (!candidateTreeCanExpand(row)) {
    return
  }
  if (row.rowType === 'project') {
    const next = new Set(expandedCandidateProjectKeys.value)
    if (next.has(row.rowKey)) {
      next.delete(row.rowKey)
    } else {
      next.add(row.rowKey)
    }
    expandedCandidateProjectKeys.value = next
    relayoutGenerateCandidateTable()
    return
  }
  if (row.rowType === 'sharedMaster') {
    const next = new Set(expandedCandidateSharedKeys.value)
    if (next.has(row.rowKey)) {
      next.delete(row.rowKey)
    } else {
      next.add(row.rowKey)
    }
    expandedCandidateSharedKeys.value = next
    relayoutGenerateCandidateTable()
    return
  }
  const next = new Set(expandedCandidateMoldKeys.value)
  if (next.has(row.rowKey)) {
    next.delete(row.rowKey)
  } else {
    next.add(row.rowKey)
  }
  expandedCandidateMoldKeys.value = next
  relayoutGenerateCandidateTable()
}

function relayoutGenerateCandidateTable() {
  nextTick(() => generateCandidateTableRef.value?.doLayout?.())
}

function candidateTreeCountText(row) {
  const totalPartCount = Number(row?.totalPartCount || 0)
  const selectablePartCount = Number(row?.selectablePartCount || 0)
  if (!totalPartCount) {
    return ''
  }
  if (selectablePartCount > 0 && selectablePartCount < totalPartCount) {
    return `${totalPartCount}个零件，可生成${selectablePartCount}个`
  }
  return `${totalPartCount}个零件`
}

function candidateSharedFollowerCountText(row = {}) {
  if (row.rowType !== 'sharedMaster') {
    return ''
  }
  const count = Number(row.childCount || row.children?.length || row.rawChildren?.length || 0)
  return count > 0 ? `${count} 个拼料板` : ''
}

function candidateTreeRowClassName({ row }) {
  if (row?.rowType === 'project') {
    return 'candidate-tree-row is-project'
  }
  if (row?.rowType === 'mold') {
    return 'candidate-tree-row is-mold'
  }
  if (row?.rowType === 'sharedMaster') {
    return 'candidate-tree-row is-shared-master'
  }
  if (row?.rowType === 'sharedFollower') {
    return 'candidate-tree-row is-shared-follower'
  }
  return 'candidate-tree-row is-part'
}

function formatCandidateReasonSummary(summary) {
  const entries = Object.entries(summary)
  if (!entries.length) {
    return '当前结果均可生成'
  }
  return entries.map(([reason, count]) => `${reason}${count > 1 ? `${count}个` : ''}`).join('，')
}

function candidateDemandLabels(row = {}) {
  if (row.rowType === 'sharedMaster') {
    return ['共料主板']
  }
  if (row.rowType === 'sharedFollower') {
    return ['拼料板']
  }
  if (row.sharedGroupRole === 'master') {
    return ['共料主板']
  }
  if (row.sharedGroupRole === 'follower') {
    return ['拼料板']
  }
  const source = row.bomVersion || row.bomScopeLabel || ''
  return [...new Set(
    String(source)
      .split(/[,，、]/)
      .map((item) => normalizeCandidateDemandLabel(item.trim()))
      .filter(Boolean)
  )]
}

function normalizeCandidateDemandLabel(label) {
  const text = String(label || '').trim()
  if (text === '共料板') {
    return '共料主板'
  }
  if (text === '独占料' || text === '独料板') {
    return '独料'
  }
  return text
}

function demandTypeBadgeClass(label) {
  const text = String(label || '').trim()
  if (text === '共料板' || text === '共料主板' || text === '拼料板') {
    return 'is-shared'
  }
  if (text === '独占料' || text === '独料板' || text === '独料') {
    return 'is-exclusive'
  }
  return 'is-standard'
}

function submitGenerate() {
  generateWorkOrder({
    partIds: candidateIds.value,
    targets: candidateTargets.value,
    candidateQuery: { ...candidateQuery.value }
  }).then((response) => {
    const generatedWorkOrderCount = Number(response?.data?.generatedWorkOrderCount || 0)
    const partialGeneratedPartCount = Number(response?.data?.partialGeneratedPartCount || 0)
    const skippedPartCount = Number(response?.data?.skippedPartCount || 0)
    let successText = `生成成功，共生成 ${generatedWorkOrderCount} 张工单`
    if (partialGeneratedPartCount > 0) {
      successText += `，部分齐套零件 ${partialGeneratedPartCount} 个`
    }
    if (skippedPartCount > 0) {
      successText += `，未生成零件 ${skippedPartCount} 个`
    }
    ElMessage.success(successText)
    generateOpen.value = false
    refreshWorkOrderPage()
  })
}

function resetForm() {
  form.value = { id: undefined, orderNo: undefined, moldNo: undefined, partName: undefined, processName: undefined, partQuantity: undefined, completedQuantity: 0, planQuantity: 1, planHours: 0, reserveHours: 0, priority: 3, remark: undefined }
}

function resetDetailForm() {
  detailForm.value = {}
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
    qualifiedQuantityDone: 0,
    unqualifiedQuantityDone: 0,
    remainingQuantity: 0,
    pendingInspectionQuantity: 0,
    currentStatus: undefined,
    reportType: 1,
    reportQuantity: 0,
    qualifiedQuantity: 0,
    unqualifiedQuantity: 0,
    finishedInventoryWarehouseId: undefined,
    finishedInventoryQuantity: 0,
    workHours: undefined,
    remark: undefined
  }
}

async function resolveReportSource(row) {
  const normalizedRow = normalizeWorkOrder(row)
  if (normalizedRow.moldNo && normalizedRow.partNo && normalizedRow.partName) {
    return normalizedRow
  }
  const workOrderId = normalizedRow.id || ids.value[0]
  if (!workOrderId) {
    return normalizedRow
  }
  try {
    const response = await getWorkOrder(workOrderId)
    const detail = normalizeWorkOrder(dataOf(response))
    return normalizeWorkOrder({
      ...detail,
      ...normalizedRow,
      moldNo: normalizedRow.moldNo || detail.moldNo,
      partNo: normalizedRow.partNo || detail.partNo,
      partName: normalizedRow.partName || detail.partName
    })
  } catch {
    return normalizedRow
  }
}

function fillReportForm(targetRow) {
  reportForm.value.orderId = targetRow.id
  reportForm.value.orderNo = targetRow.orderNo
  reportForm.value.moldNo = targetRow.moldNo
  reportForm.value.partNo = targetRow.partNo
  reportForm.value.partName = targetRow.partName
  reportForm.value.processName = targetRow.processName
  reportForm.value.planQuantity = Number(targetRow.planQuantity || 0)
  reportForm.value.completedQuantity = Number(targetRow.completedQuantity || 0)
  reportForm.value.qualifiedQuantityDone = Number(targetRow.qualifiedQuantity || 0)
  reportForm.value.unqualifiedQuantityDone = Number(targetRow.unqualifiedQuantity || 0)
  reportForm.value.remainingQuantity = Math.max(reportForm.value.planQuantity - reportForm.value.completedQuantity, 0)
  reportForm.value.pendingInspectionQuantity = Math.max(
    reportForm.value.completedQuantity - reportForm.value.qualifiedQuantityDone - reportForm.value.unqualifiedQuantityDone,
    0
  )
}

function applyReportQuantityDefaults() {
  const remainingQuantity = Number(reportForm.value.remainingQuantity || 0)
  const pendingInspectionQuantity = Number(reportForm.value.pendingInspectionQuantity || 0)
  const reportType = Number(reportForm.value.reportType)
  if (![3, 5].includes(reportType)) {
    reportForm.value.reportQuantity = 0
    reportForm.value.qualifiedQuantity = 0
    reportForm.value.unqualifiedQuantity = 0
    return
  }
  if (reportType === 3) {
    reportForm.value.reportQuantity = remainingQuantity
    reportForm.value.qualifiedQuantity = 0
    reportForm.value.unqualifiedQuantity = 0
    return
  }
  reportForm.value.reportQuantity = pendingInspectionQuantity
  reportForm.value.qualifiedQuantity = pendingInspectionQuantity
  reportForm.value.unqualifiedQuantity = 0
  reportForm.value.finishedInventoryQuantity = pendingInspectionQuantity
}

async function loadFinishedWarehouseOptions() {
  const response = await listWarehouse({
    pageNum: 1,
    pageSize: 200,
    warehouseKind: "physical",
    businessScope: "part",
    defaultInventoryType: "finished",
    status: 1
  })
  finishedWarehouseOptions.value = response.rows || []
  if (!reportForm.value.finishedInventoryWarehouseId && finishedWarehouseOptions.value.length === 1) {
    reportForm.value.finishedInventoryWarehouseId = finishedWarehouseOptions.value[0].id
  }
}

function isReportTypeDisabled(reportType) {
  const currentStatus = Number(reportForm.value.currentStatus)
  if (reportType === 1) {
    return currentStatus !== 0
  }
  if (reportType === 3) {
    return currentStatus !== 1 || Number(reportForm.value.remainingQuantity || 0) <= 0
  }
  if (reportType === 4) {
    return currentStatus !== 1
  }
  if (reportType === 5) {
    return currentStatus !== 5 || Number(reportForm.value.pendingInspectionQuantity || 0) <= 0
  }
  return true
}

function resetRescheduleForm() {
  rescheduleForm.value = {
    orderId: undefined,
    requestReason: undefined
  }
}

function handleUpdate(row) {
  resetForm()
  const targetRow = row || selectedRows.value[0]
  const workOrderId = targetRow?.id || ids.value[0]
  if (!workOrderId) return
  getWorkOrder(workOrderId).then((response) => {
    const detail = normalizeWorkOrder(dataOf(response))
    form.value = {
      ...targetRow,
      ...detail,
      partQuantity: detail?.partQuantity ?? targetRow?.partQuantity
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
      invalidateWorkOrderViewCache()
      refreshWorkOrderPage()
    })
  })
}

function handleDelete(row) {
  const workOrderIds = row?.id || ids.value
  if (!workOrderIds || (Array.isArray(workOrderIds) && workOrderIds.length === 0)) return
  const label = Array.isArray(workOrderIds) ? workOrderIds.join(',') : workOrderIds
  proxy.$modal.confirm(`是否确认删除工单编号为"${label}"的数据项？`).then(() => {
    delWorkOrder(label).then(() => {
      proxy.$modal.msgSuccess('删除成功')
      refreshWorkOrderPage()
    })
  }).catch(() => {})
}

function openDetailDialog(row) {
  const targetRow = row || selectedRows.value[0]
  const workOrderId = targetRow?.id || ids.value[0]
  if (!workOrderId) return
  resetDetailForm()
  detailLoading.value = true
  detailOpen.value = true
  getWorkOrder(workOrderId).then((response) => {
    const detail = normalizeWorkOrder(dataOf(response))
    detailForm.value = {
      ...targetRow,
      ...detail,
      partQuantity: detail?.partQuantity ?? targetRow?.partQuantity
    }
  }).catch(() => {
    detailOpen.value = false
  }).finally(() => {
    detailLoading.value = false
  })
}

async function openReportDialog(row) {
  const targetRow = row || selectedRows.value[0]
  if (!targetRow) return
  const reportSource = await resolveReportSource(targetRow)
  const status = Number(reportSource.status)
  if (![0, 1, 5].includes(status)) {
    ElMessage.warning('只有待开工、进行中或待质检的工单可以执行')
    return
  }
  resetReportForm()
  fillReportForm(reportSource)
  reportForm.value.currentStatus = status
  if (status === 0) {
    reportForm.value.reportType = 1
  } else if (status === 1) {
    if (reportForm.value.remainingQuantity <= 0) {
      ElMessage.warning('当前工单已无待完工数量')
      return
    }
    reportForm.value.reportType = 3
  } else if (status === 5) {
    if (reportForm.value.pendingInspectionQuantity <= 0) {
      ElMessage.warning('当前工单已无待质检数量')
      return
    }
    reportForm.value.reportType = 5
    await loadFinishedWarehouseOptions()
  } else {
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

function openRescheduleDialog(row) {
  const targetRow = row || selectedWorkOrder.value
  const orderId = targetRow?.id
  if (!orderId) return
  if (Number(targetRow?.rescheduleRequestStatus ?? 0) > 0) {
    ElMessage.warning('当前工单不可重复提交重排申请')
    return
  }
  currentRescheduleOrderId.value = orderId
  resetRescheduleForm()
  rescheduleForm.value.orderId = orderId
  rescheduleOpen.value = true
}

function formatDisplayValue(value) {
  return value === undefined || value === null || value === '' ? '--' : value
}

function moldTypeLabel(value) {
  return moldTypeOptions.find((item) => item.value === value)?.label || value || '--'
}

function moldTypeTag(value) {
  return (
    {
      新模开发: 'primary',
      备模制作: 'warning',
      模具改模: 'danger',
      其他: 'info',
    }[value] || 'info'
  )
}

function formatDateTime(value) {
  if (!value) {
    return '--'
  }
  const parsedValue = parseDateTimeValue(value)
  return parsedValue
    ? parseTime(parsedValue, '{y}-{m}-{d} {h}:{i}:{s}')
    : (parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || String(value).replace('T', ' ').replace(/\.\d+.*$/, ''))
}

function formatDateTimeOrBlank(value) {
  const text = formatDateTime(value)
  return text === '--' ? '' : text
}

function formatDate(value) {
  return value ? parseTime(value, '{y}-{m}-{d}') : '--'
}

function parseDateTimeValue(value) {
  if (value instanceof Date) {
    return Number.isNaN(value.getTime()) ? null : value
  }
  if (typeof value !== 'string') {
    return null
  }
  const text = value.trim()
  if (!text) {
    return null
  }
  const normalizedText = text.endsWith('Z') ? text : text.replace(/([+-]\d{2}:\d{2})$/, '$1')
  const isoText = normalizedText.includes('T') ? normalizedText : normalizedText.replace(' ', 'T')
  const dateValue = new Date(isoText)
  return Number.isNaN(dateValue.getTime()) ? null : dateValue
}

function formatOwnershipMode(value) {
  const modeMap = {
    direct_assign: '直接归属',
    allocate_after_inbound: '分配可用'
  }
  return modeMap[value] || formatDisplayValue(value)
}

function formatAllocationSourceType(value) {
  const sourceTypeMap = {
    auto_direct_assign: '自动归属',
    manual_allocation: '手工分配',
    material_stock: '库存现货'
  }
  return sourceTypeMap[value] || formatDisplayValue(value)
}

function formatRequirementType(value) {
  const requirementTypeMap = {
    bom_requirement: '标准物料需求',
    steel_requirement: '钢料需求'
  }
  return requirementTypeMap[value] || formatDisplayValue(value)
}

function resolvePlanStartTime(row = {}) {
  if (row.planStartTime) {
    return row.planStartTime
  }
  if (Number(row.inTransitQuantity || 0) > 0 && row.latestExpectedDate) {
    return row.latestExpectedDate
  }
  return undefined
}

function formatCandidateExpectedArrival(row = {}) {
  if (!candidateIsPartLike(row)) {
    return '--'
  }
  if (Number(row.inTransitQuantity || 0) <= 0) {
    return '--'
  }
  return formatDateTime(row.latestExpectedDate)
}

function formatProgress(value) {
  return value === undefined || value === null || value === '' ? '--' : `${value}%`
}

function formatWorkOrderStatus(value) {
  const statusMap = {
    0: '待开工',
    1: '进行中',
    2: '暂停',
    3: '已完成',
    4: '已关闭',
    5: '待质检'
  }
  return statusMap[value] || '未设置'
}

function formatAbnormalStatus(value) {
  const statusMap = {
    0: '正常',
    1: '异常挂起',
    4: '申请重排'
  }
  return statusMap[value] || '未设置'
}

function formatRescheduleStatus(value) {
  const statusMap = {
    0: '无',
    1: '已申请',
    2: '已申请'
  }
  return statusMap[value] || '无'
}

function formatBooleanFlag(value) {
  if (value === undefined || value === null) {
    return '--'
  }
  return Number(value) === 1 ? '是' : '否'
}

function formatReservationStatus(row = {}) {
  return Number(row?.reservationStatus ?? 0) === 0 ? '预占中' : '已释放'
}

function reservationStatusTagType(row = {}) {
  return Number(row?.reservationStatus ?? 0) === 0 ? 'warning' : 'info'
}

function submitReport() {
  proxy.$refs.reportRef.validate((valid) => {
    if (!valid) return
    const payload = {
      ...reportForm.value,
      finishedInventoryWarehouseId: Number(reportForm.value.reportType) === 5 && Number(reportForm.value.qualifiedQuantity || 0) > 0
        ? reportForm.value.finishedInventoryWarehouseId
        : undefined,
      finishedInventoryQuantity: Number(reportForm.value.reportType) === 5 && Number(reportForm.value.qualifiedQuantity || 0) > 0
        ? Number(reportForm.value.finishedInventoryQuantity || reportForm.value.qualifiedQuantity || 0)
        : undefined
    }
    addWorkReport(payload).then(() => {
      ElMessage.success('执行成功')
      reportOpen.value = false
      refreshWorkOrderPage()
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
      ElMessage.success('重排申请已提交，工单已关闭')
      rescheduleOpen.value = false
      refreshWorkOrderPage()
    })
  })
}

onMounted(() => {
  const hasRouteOrderNo = applyRouteOrderNoFilter()
  if (!hasRouteOrderNo && restoreViewState()) {
    loading.value = false
    boardLoading.value = false
    loadWorkOrderBoard({ silent: true, includeBomOverview: false })
    getList()
    return
  }
  refreshWorkOrderPage({ includeBomOverview: false })
  loadWorkOrderBomOverview({ silent: true })
})

watch(
  () => route.query.orderNo,
  (value, oldValue) => {
    if (value === oldValue) {
      return
    }
    const routeOrderNo = String(value || '').trim()
    if (!routeOrderNo || queryParams.value.orderNo === routeOrderNo) {
      return
    }
    queryParams.value.pageNum = 1
    queryParams.value.orderNo = routeOrderNo
    getList()
  }
)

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
    if (!reportOpen.value || ![3, 5].includes(Number(reportForm.value.reportType))) {
      return
    }
    proxy.$refs.reportRef?.validateField?.(['reportQuantity', 'qualifiedQuantity', 'unqualifiedQuantity'])
  }
)

watch(
  () => electronicOrderForm.value?.qrCode?.url,
  (url) => {
    refreshElectronicOrderQrCode(url)
  },
  { immediate: true }
)

onActivated(() => {
  if (skipInitialActivated) {
    skipInitialActivated = false
    return
  }
  const cacheDirty = isViewStateDirty(VIEW_CACHE_KEY)
  const hasFreshCache = !!loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
  const shouldRefreshFullBoard = cacheDirty || !hasFreshCache
  loadWorkOrderBoard({ silent: true, includeBomOverview: false })
  if (shouldRefreshFullBoard) {
    loadWorkOrderBomOverview({ silent: true })
  }
  getList()
})
</script>

<style scoped>
.work-order-page {
  padding: 16px !important;
}

.toolbar-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.toolbar-actions-left {
  display: flex;
  flex-wrap: wrap;
  column-gap: 6px;
  row-gap: 6px;
  flex-shrink: 0;
}

.toolbar-actions-left :deep(.el-button + .el-button) {
  margin-left: 0;
}

.board-actions,
.toolbar-actions-right {
  display: flex;
  align-items: center;
  gap: 0px;
}

.toolbar-actions-right {
  margin-left: auto;
}

.toolbar-search-form {
  display: flex;
  flex-wrap: nowrap;
  justify-content: flex-end;
  gap: 8px;
}

.toolbar-search-form :deep(.el-form-item) {
  margin-bottom: 0;
  margin-right: 0;
}

.toolbar-search-form :deep(.el-form-item__label) {
  padding-right: 6px;
}

.board-hero {
  margin-bottom: 12px;
  border-radius: 10px;
}

.board-hero-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.board-title {
  font-size: 20px;
  font-weight: 700;
  color: #111827;
  margin-bottom: 4px;
}

.board-subtitle {
  color: #667085;
  font-size: 13px;
  line-height: 1.6;
}

.board-stat-row {
  margin-bottom: 12px;
}

.board-stat-card,
.board-panel {
  border-radius: 10px;
}

.board-hero :deep(.el-card__body),
.board-stat-card :deep(.el-card__body),
.board-panel :deep(.el-card__body) {
  padding: 16px;
}

.board-hero :deep(.el-card__body) {
  padding: 12px 18px !important;
}

.board-stat-card :deep(.el-card__body) {
  padding: 12px 18px !important;
}

.board-stat-card {
  min-height: 92px;
}

.board-stat-label {
  color: #667085;
  font-size: 13px;
  margin-bottom: 8px;
}

.board-stat-value {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 6px;
}

.board-stat-value.primary {
  color: #2563eb;
}

.board-stat-value.warning {
  color: #f59e0b;
}

.board-stat-value.success {
  color: #16a34a;
}

.board-stat-value.info {
  color: #0f766e;
}

.board-stat-foot {
  color: #98a2b3;
  font-size: 14px;
}

.board-panel-row {
  margin-bottom: 12px;
}

.board-panel-title {
  font-size: 18px;
  font-weight: 700;
  color: #111827;
  margin-bottom: 10px;
}

.board-kv-list {
  display: grid;
  gap: 8px;
}

.board-kv-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px dashed #e5e7eb;
  color: #475467;
}

.board-kv-item strong {
  font-size: 18px;
  color: #111827;
}

.work-order-table :deep(.el-table__header .cell) {
  white-space: nowrap;
}

.work-order-table :deep(.work-order-tree-row.is-project),
.work-order-table :deep(.work-order-tree-row.is-mold) {
  background: #f8fafc;
  font-weight: 600;
}

.work-order-table :deep(.work-order-tree-row.is-project .el-table__cell),
.work-order-table :deep(.work-order-tree-row.is-mold .el-table__cell) {
  border-bottom-color: #dbeafe;
}

.work-order-tree-cell {
  display: grid;
  grid-template-columns: 20px minmax(0, auto) 20px;
  align-items: center;
  justify-content: center;
  justify-items: center;
  width: 100%;
  min-width: 0;
  max-width: 100%;
  gap: 4px;
}

.work-order-tree-toggle {
  width: 20px;
  height: 20px;
  min-height: 20px;
  padding: 0;
  color: #3b82f6;
}

.work-order-tree-toggle-spacer {
  display: inline-block;
  width: 20px;
  height: 20px;
}

.work-order-tree-main {
  overflow: hidden;
  color: #1f2937;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.work-order-table :deep(.el-table__body td .cell) {
  white-space: nowrap;
  word-break: normal;
  overflow: hidden;
  text-overflow: ellipsis;
}

.work-order-table :deep(.el-table__fixed-right .el-button + .el-button) {
  margin-left: 8px;
}

.electronic-order-dialog :deep(.el-dialog__body) {
  padding-top: 8px;
}

.electronic-order-dialog :deep(.el-dialog) {
  max-width: 1440px;
  max-height: calc(100vh - 48px);
  display: flex;
  flex-direction: column;
}

.electronic-order-dialog :deep(.el-dialog__body) {
  min-height: 0;
  overflow: hidden;
}

.electronic-order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.electronic-order-title {
  font-size: 18px;
  font-weight: 700;
  color: #111827;
}

.electronic-order-subtitle {
  margin-top: 4px;
  color: #667085;
  font-size: 13px;
}

.electronic-order-header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.electronic-order-header-actions :deep(.el-dropdown) {
  display: inline-flex;
}

.electronic-order-header-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

.electronic-order-body {
  max-height: 76vh;
  overflow-y: auto;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.electronic-order-body::-webkit-scrollbar {
  width: 0;
  height: 0;
  display: none;
}

.electronic-order-sheet {
  display: flex;
  flex-direction: column;
  gap: 12px;
  font-family: Helvetica Neue, Helvetica, PingFang SC, Hiragino Sans GB, Microsoft YaHei, Arial, sans-serif;
}

.electronic-order-section :deep(.el-table th),
.electronic-order-section :deep(.el-table td) {
  text-align: center;
}

.electronic-order-section :deep(.el-table th .cell),
.electronic-order-section :deep(.el-table td .cell) {
  text-align: center;
}

.electronic-order-section :deep(.el-input__inner) {
  text-align: center;
}

.electronic-order-section :deep(.el-table .el-input__wrapper) {
  box-shadow: none;
  background: transparent;
}

.electronic-order-top {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 256px;
  gap: 12px;
}

.electronic-order-section {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 12px;
  background: #fff;
}

.electronic-order-section-title {
  font-weight: 700;
  color: #111827;
  margin-bottom: 10px;
}

.electronic-order-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 12px;
}

.electronic-order-form :deep(.el-form-item) {
  margin-bottom: 10px;
}

.electronic-order-info-table {
  display: grid;
  grid-template-columns: 88px minmax(0, 1fr) 88px minmax(0, 1fr) 88px minmax(0, 1fr);
  border-top: 1px solid var(--el-border-color-lighter);
  border-left: 1px solid var(--el-border-color-lighter);
}

.electronic-order-info-label,
.electronic-order-info-value {
  display: flex;
  align-items: center;
  min-height: 38px;
  padding: 4px 8px;
  border-right: 1px solid var(--el-border-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.electronic-order-info-label {
  justify-content: center;
  color: var(--el-text-color-primary);
  font-weight: 600;
  background: var(--el-fill-color-light);
}

.electronic-order-info-value {
  justify-content: center;
}

.electronic-order-info-value :deep(.el-input) {
  width: 100%;
}

.electronic-order-info-value :deep(.el-input__wrapper) {
  box-shadow: none;
  background: transparent;
}

.electronic-order-info-value :deep(.el-input__inner) {
  text-align: center;
}

.electronic-order-qr {
  justify-self: end;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 14px;
  background: #f8fafc;
}

.qr-box {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 226px;
  height: 226px;
  border: 1px dashed #94a3b8;
  border-radius: 6px;
  color: #64748b;
  background: #fff;
}

.qr-box img {
  width: 210px;
  height: 210px;
  display: block;
}

.electronic-order-preview-tabs :deep(.el-tabs__header) {
  margin: 0 0 10px;
}

.traveler-preview {
  width: 100%;
  overflow-x: hidden;
  background: #fff;
}

.traveler-preview-table {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  color: #111827;
  font-size: 13px;
  line-height: 1.35;
}

.traveler-preview-table .traveler-even-col {
  width: 5%;
}

.traveler-preview-table td {
  height: 34px;
  padding: 4px 6px;
  border: 1px solid #aeb9c7;
  text-align: center;
  vertical-align: middle;
  word-break: break-word;
  overflow-wrap: anywhere;
}

.traveler-title-row td {
  height: 38px;
  padding-top: 3px;
  padding-bottom: 3px;
}

.traveler-brand {
  font-size: 17px;
  font-weight: 700;
}

.traveler-title {
  font-size: 18px;
  font-weight: 700;
}

.traveler-label {
  background: #ddebf7;
  font-weight: 700;
}

.traveler-section-row td {
  height: 28px;
  background: #c6efce;
  font-weight: 700;
}

.traveler-table-header td {
  height: 30px;
  color: #fff;
  background: #2f75b5;
  font-weight: 700;
}

.traveler-left {
  text-align: left !important;
}

.traveler-quality-row td:not(.traveler-label) {
  font-size: 14px;
}

.traveler-check-box {
  display: inline-block;
  width: 13px;
  height: 13px;
  margin: 0 4px 0 2px;
  border: 1.5px solid #111827;
  box-sizing: border-box;
  vertical-align: -2px;
  position: relative;
  text-align: center;
  line-height: 11px;
}

.traveler-check-box.is-checked::after {
  content: "✓";
  position: absolute;
  inset: -3px 0 0 0;
  font-size: 14px;
  font-weight: 700;
}

.traveler-qr-cell {
  position: relative;
  padding: 0 !important;
}

.traveler-qr-box {
  position: absolute;
  inset: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
}

.traveler-qr-box img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.traveler-status-done {
  background: #c6efce;
}

.traveler-status-quality {
  background: #fff2cc;
}

.traveler-status-running {
  background: #d9eaf7;
}

.traveler-status-not-started {
  background: #e5e7eb;
}

.archive-preview {
  width: 100%;
  background: #fff;
}

.archive-preview-title {
  padding: 12px 0 14px;
  color: #111827;
  font-size: 18px;
  font-weight: 700;
  text-align: center;
}

.archive-summary-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}

.archive-summary-item {
  min-height: 64px;
  padding: 10px 12px;
  border: 1px solid #d8e0ea;
  background: #f8fafc;
}

.archive-summary-item span {
  display: block;
  margin-bottom: 6px;
  color: #667085;
  font-size: 12px;
}

.archive-summary-item strong {
  color: #111827;
  font-size: 16px;
  font-weight: 700;
}

.archive-preview-table {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  color: #111827;
  font-size: 13px;
}

.archive-preview-table td {
  height: 34px;
  padding: 5px 8px;
  border: 1px solid #aeb9c7;
  text-align: center;
  vertical-align: middle;
  word-break: break-word;
  overflow-wrap: anywhere;
}

.archive-label {
  background: #ddebf7;
  font-weight: 700;
}

.archive-section-row td {
  height: 30px;
  color: #111827;
  background: #e8f1f8;
  font-weight: 700;
}

.archive-table-header td {
  color: #111827;
  background: #f6f8fa;
  font-weight: 700;
}

.nc-excel-preview {
  height: 70vh;
  min-height: 520px;
  overflow: hidden;
}

.nc-excel-preview__viewer {
  height: 100%;
}

.nc-excel-preview :deep(.vue-office-excel) {
  height: 100%;
}

.nc-preview-fallback {
  height: 100%;
  overflow: hidden;
}

.nc-preview-fallback__tabs {
  height: 100%;
}

.nc-preview-fallback__tabs :deep(.el-tabs__content) {
  height: calc(100% - 48px);
}

.nc-preview-fallback__tabs :deep(.el-tab-pane) {
  height: 100%;
}

.nc-preview-sheet {
  height: 100%;
  overflow: hidden;
  background: #fff;
}

.nc-preview-sheet__meta {
  display: flex;
  gap: 12px;
  padding: 6px 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.nc-preview-grid-wrap {
  height: calc(100% - 28px);
  overflow: auto;
}

.nc-preview-grid {
  position: relative;
  display: grid;
  min-width: 100%;
  background: #fff;
  font-size: 12px;
}

.nc-preview-grid__cell {
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  min-width: 0;
  min-height: 0;
  padding: 4px 6px;
  border: 1px solid var(--el-border-color-lighter);
  overflow: hidden;
  white-space: nowrap;
  word-break: keep-all;
  text-overflow: clip;
}

.nc-preview-grid__index {
  position: sticky;
  left: 0;
  z-index: 2;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  text-align: center;
  font-weight: 400;
}

.nc-preview-grid__image-cell {
  padding: 0;
  overflow: hidden;
}

.nc-preview-grid__image {
  display: block;
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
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

.generate-dialog-body {
  display: flex;
  flex-direction: column;
  height: 100%;
  max-height: none;
  overflow: hidden;
  padding-right: 0;
}

.generate-dialog-body :deep(.generate-candidate-table) {
  flex: 1 1 auto;
  min-height: 0;
}

:global(.generate-work-order-dialog.el-dialog),
:global(.generate-work-order-dialog .el-dialog) {
  display: flex;
  flex-direction: column;
  height: 88vh;
  max-height: 88vh;
  max-width: 90vw;
  margin-top: 4vh !important;
  margin-bottom: 0 !important;
  overflow: hidden;
}

:global(.generate-work-order-dialog.el-dialog .el-dialog__body),
:global(.generate-work-order-dialog .el-dialog .el-dialog__body) {
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
  padding-right: 16px;
  padding-left: 16px;
}

:global(.generate-work-order-dialog.el-dialog .el-dialog__header),
:global(.generate-work-order-dialog .el-dialog .el-dialog__header) {
  flex: 0 0 auto;
  position: sticky;
  top: 0;
  z-index: 12;
  margin-right: 0;
  background: #fff;
}

:global(.generate-work-order-dialog.el-dialog .el-dialog__footer),
:global(.generate-work-order-dialog .el-dialog .el-dialog__footer) {
  flex: 0 0 auto;
  position: sticky;
  bottom: 0;
  z-index: 11;
  background: #fff;
  border-top: 1px solid #ebeef5;
}

.generate-dialog-body :deep(.generate-candidate-table .el-table__header-wrapper th .cell),
.generate-dialog-body :deep(.generate-candidate-table .el-table__body-wrapper td .cell) {
  padding-left: 4px;
  padding-right: 4px;
  white-space: nowrap;
}

.generate-dialog-body :deep(.generate-candidate-table .el-table__header-wrapper th .cell) {
  font-size: 14px;
  font-weight: 600;
}

.generate-dialog-body :deep(.generate-candidate-table .el-table__body-wrapper td .cell) {
  font-size: 14px;
}

.generate-dialog-body :deep(.generate-candidate-table .el-table__cell) {
  padding: 5px 0;
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row .el-table__cell) {
  background: #fff;
}

.generate-dialog-body :deep(.generate-candidate-table) {
  --candidate-sticky-project-top: 0px;
  --candidate-sticky-mold-top: 44px;
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-project),
.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-mold) {
  position: sticky;
  z-index: 7;
  background: #fff;
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-project::after),
.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-mold::after) {
  content: none;
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-project) {
  top: var(--candidate-sticky-project-top);
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-mold) {
  top: var(--candidate-sticky-mold-top);
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-project .el-table__cell),
.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-mold .el-table__cell) {
  background: #fff;
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-project .el-table__cell:first-child),
.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-mold .el-table__cell:first-child) {
  z-index: 8;
}

.generate-dialog-body :deep(.generate-candidate-table .el-scrollbar__bar.is-vertical) {
  top: 0;
  bottom: 0;
  right: 0;
  z-index: 20;
}

.generate-dialog-body :deep(.generate-candidate-table .candidate-tree-row.is-shared-follower .el-table__cell:first-child .cell) {
  visibility: hidden;
}

.generate-dialog-body :deep(.candidate-mold-no-column .cell),
.generate-dialog-body :deep(.candidate-part-no-column .cell),
.generate-dialog-body :deep(.candidate-part-name-column .cell) {
  padding-left: 2px;
  padding-right: 2px;
}

.generate-dialog-body :deep(.candidate-generate-status-column .el-tag) {
  font-size: 12px;
}

.candidate-tree-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  row-gap: 2px;
  column-gap: 8px;
  min-width: 0;
  width: 100%;
  flex-wrap: wrap;
  box-sizing: border-box;
  padding-left: 24px;
  padding-right: 12px;
}

.candidate-tree-main,
.candidate-tree-count {
  flex-basis: 100%;
  text-align: center;
}

.candidate-tree-main {
  color: var(--el-text-color-primary);
  font-weight: 600;
  line-height: 1.2;
  word-break: break-word;
}

.candidate-tree-count {
  font-size: 12px;
  color: #55729a;
  font-weight: 600;
  line-height: 1.2;
}

.candidate-shared-count {
  font-size: 12px;
  color: #55729a;
  font-weight: 600;
  line-height: 1.2;
}

.candidate-tree-toggle {
  position: absolute;
  left: 4px;
  width: 16px;
  min-width: 16px;
  height: 20px;
  padding: 0;
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
  vertical-align: middle;
}

.candidate-tree-toggle.is-text:not(.is-disabled):focus-visible,
.candidate-tree-toggle:focus,
.candidate-tree-toggle:hover,
.candidate-tree-toggle:active {
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
}

.candidate-tree-toggle-spacer {
  position: absolute;
  left: 4px;
  display: inline-block;
  width: 16px;
  height: 20px;
}

.candidate-tree-part-cell {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr) 14px;
  align-items: center;
  justify-items: center;
  column-gap: 0;
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
}

.candidate-tree-part-toggle {
  width: 14px;
  min-width: 14px;
  height: 20px;
  margin-left: -4px;
  padding: 0;
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
}

.candidate-tree-part-toggle.is-text:not(.is-disabled):focus-visible,
.candidate-tree-part-toggle:focus,
.candidate-tree-part-toggle:hover,
.candidate-tree-part-toggle:active {
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
}

.candidate-tree-part-spacer {
  display: inline-block;
  width: 14px;
  height: 22px;
}

.candidate-demand-badges {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.demand-type-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 56px;
  height: 24px;
  padding: 0 10px;
  border-radius: 6px;
  border: 1px solid transparent;
  font-size: 12px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
}

.demand-type-badge.is-standard {
  color: #4f87ff;
  background: #edf4ff;
  border-color: #d9e7ff;
}

.demand-type-badge.is-exclusive {
  color: #79b64a;
  background: #eff8ea;
  border-color: #daeecb;
}

.demand-type-badge.is-shared {
  color: #d9822b;
  background: #fff3e6;
  border-color: #f3d2ad;
}

.generate-dialog-body :deep(.candidate-block-reason-column .cell) {
  white-space: normal;
  word-break: break-word;
  line-height: 1.4;
}

.detail-dialog-body {
  max-height: 68vh;
  overflow-y: auto;
  padding-right: 8px;
}

.detail-reservation-summary {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  color: #667085;
  font-size: 13px;
}

.detail-reservation-table {
  margin-bottom: 8px;
}

@media (max-width: 992px) {
  .toolbar-bar,
  .board-hero-content {
    flex-direction: column;
    align-items: flex-start;
  }

  .board-actions,
  .toolbar-actions-right,
  .toolbar-search-form {
    width: 100%;
    justify-content: flex-start;
    align-items: flex-start;
  }

  .toolbar-search-form {
    flex-wrap: wrap;
  }
}
</style>
