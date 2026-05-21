<template>
  <div class="scan-work-order-page" v-loading="loading">
    <main v-if="loaded" class="scan-main">
      <section class="scan-header">
        <div>
          <div class="scan-kicker">工单扫码详情</div>
          <h1>{{ workOrder.orderNo || '生产派工单' }}</h1>
          <p>{{ workOrder.moldNo || '--' }} / {{ workOrder.partNo || '--' }} / {{ workOrder.partName || '--' }}</p>
        </div>
        <div class="scan-actions">
          <el-tag effect="dark" :type="statusTag">{{ workOrder.statusLabel || '--' }}</el-tag>
          <div class="scan-action-row">
            <el-button size="small" class="scan-action-btn scan-action-btn--blue" @click="openWorkOrderActionDialog">工单报工</el-button>
            <el-button size="small" class="scan-action-btn scan-action-btn--blue" @click="openProcedureWorkReport">工序报工</el-button>
            <el-button size="small" class="scan-action-btn scan-action-btn--blue" :disabled="!canMaterialAction" @click="openMaterialActionDialog()">物料处理</el-button>
            <el-button size="small" class="scan-action-btn scan-action-btn--warning" @click="openAbnormalActionDialog">异常处理</el-button>
          </div>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">工单信息</div>
        <el-descriptions :column="3" border size="small" class="basic-descriptions">
          <el-descriptions-item label="工单号">{{ workOrder.orderNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="项目号">{{ workOrder.projectNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="排产状态">{{ workOrder.scheduleStatusLabel || '--' }}</el-descriptions-item>
          <el-descriptions-item label="模具名称">{{ workOrder.moldName || workOrder.moldNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="零件名称">{{ workOrder.partName || workOrder.partNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="计划数量">{{ formatNumber(workOrder.planQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="工艺路线" :span="2">{{ workOrder.processName || '--' }}</el-descriptions-item>
          <el-descriptions-item label="计划工时">{{ formatNumber(workOrder.planHours) }}</el-descriptions-item>
          <el-descriptions-item label="预留工时">{{ formatNumber(workOrder.reserveHours) }}</el-descriptions-item>
          <el-descriptions-item label="要求完成">{{ formatDateTime(workOrder.requiredEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="关联整修">
            <el-button v-if="hasLinkedRepairOrder" link type="primary" @click="openRepairFlowDrawer">
              {{ linkedRepairOrderNo }}
            </el-button>
            <span v-else>--</span>
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDateTime(scanData.refreshedAt) }}</el-descriptions-item>
        </el-descriptions>
      </section>

      <section class="scan-section">
        <div class="section-title">工序区</div>
        <div class="table-scroll">
          <el-table :data="operationRows" size="small" border>
            <el-table-column label="序号" prop="index" width="64" align="center" />
            <el-table-column label="工序编号" prop="operationNo" width="110" align="center" />
            <el-table-column label="报工对象" prop="operationName" min-width="120" align="center" />
            <el-table-column label="面名称" prop="faceName" min-width="96" align="center" />
            <el-table-column label="加工时间" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.planHours) }}</template>
            </el-table-column>
            <el-table-column label="预留时间" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.reserveHours) }}</template>
            </el-table-column>
            <el-table-column label="机代码状态" prop="programStatus" width="110" align="center" />
            <el-table-column label="工作内容/注意事项" prop="workContent" min-width="180" show-overflow-tooltip />
          </el-table>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-head">
          <div class="section-title">NC程序单附件</div>
          <el-tag size="small" effect="plain">{{ ncAttachments.length }} 个</el-tag>
        </div>
        <el-empty v-if="!ncAttachments.length" description="当前工单暂无NC程序单附件" :image-size="72" />
        <el-table v-else :data="ncAttachments" size="small" border>
          <el-table-column label="附件名称" prop="fileName" min-width="220" show-overflow-tooltip />
          <el-table-column label="覆盖面" min-width="120" align="center">
            <template #default="scope">{{ formatFaceCodes(scope.row.faceCodes) }}</template>
          </el-table-column>
          <el-table-column label="程序数" prop="programCount" width="86" align="center" />
          <el-table-column label="操作" width="130" align="center">
            <template #default="scope">
              <el-button link type="primary" @click="openAttachmentPreview(scope.row)">预览</el-button>
              <el-button link type="primary" @click="downloadAttachment(scope.row)">下载</el-button>
            </template>
          </el-table-column>
        </el-table>
      </section>

      <section class="scan-section">
        <div class="section-head">
          <div class="section-title">用料区</div>
        </div>
        <div class="table-scroll">
          <el-table :data="materialRows" size="small" border>
            <el-table-column label="物料编号" prop="materialNo" min-width="110" align="center" />
            <el-table-column label="物料名称" prop="materialName" min-width="130" align="center" />
            <el-table-column label="规格/用途" prop="specification" min-width="130" align="center" />
            <el-table-column label="需求" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.requiredQuantity) }}</template>
            </el-table-column>
            <el-table-column label="预占" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.reservedQuantity) }}</template>
            </el-table-column>
            <el-table-column label="已领" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.issuedQuantity) }}</template>
            </el-table-column>
            <el-table-column label="批次/库位" min-width="120" align="center">
              <template #default="scope">{{ [scope.row.batchNo, scope.row.warehouse].filter(Boolean).join(' / ') || '--' }}</template>
            </el-table-column>
            <el-table-column label="状态/备注" min-width="140" align="center">
              <template #default="scope">{{ [scope.row.status, scope.row.remark].filter(Boolean).join(' ') || '--' }}</template>
            </el-table-column>
            <el-table-column label="可操作" min-width="160" align="center">
              <template #default="scope">
                <span>可领 {{ formatNumber(scope.row.issueCapacity) }}</span>
                <span class="material-balance-gap">可退 {{ formatNumber(scope.row.issuedBalance) }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div v-if="materialActions.length" class="material-action-records">
          <div class="material-action-records__title">领退补损记录</div>
          <el-table :data="materialActions" size="small" border>
            <el-table-column label="时间" min-width="132" align="center">
              <template #default="scope">{{ formatDateTime(scope.row.createdAt) }}</template>
            </el-table-column>
            <el-table-column label="类型" width="82" align="center">
              <template #default="scope">
                <el-tag size="small" :type="materialActionTag(scope.row.actionType)">{{ scope.row.actionLabel || materialActionLabel(scope.row.actionType) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="物料" min-width="180" show-overflow-tooltip>
              <template #default="scope">{{ [scope.row.materialNo, scope.row.materialName].filter(Boolean).join(' / ') || '--' }}</template>
            </el-table-column>
            <el-table-column label="批次/仓库" min-width="140" align="center">
              <template #default="scope">{{ [scope.row.batchNo, scope.row.warehouse].filter(Boolean).join(' / ') || '--' }}</template>
            </el-table-column>
            <el-table-column label="数量" width="90" align="center">
              <template #default="scope">{{ formatNumber(scope.row.quantity) }}</template>
            </el-table-column>
            <el-table-column label="操作人" prop="createdByName" min-width="100" align="center" />
            <el-table-column label="备注" prop="remark" min-width="140" align="center" show-overflow-tooltip />
          </el-table>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">生产记录</div>
        <div v-if="scheduleRecordRows.length" class="schedule-record-table">
          <el-table :data="scheduleRecordRows" size="small" border>
            <el-table-column label="报工时间" min-width="132" align="center">
              <template #default="scope">{{ formatDateTime(scope.row.reportTime) }}</template>
            </el-table-column>
            <el-table-column label="报工类型" min-width="86" align="center">
              <template #default="scope">{{ scope.row.reportTypeLabel || scope.row.reportType || '--' }}</template>
            </el-table-column>
            <el-table-column label="工序名称" prop="operationName" min-width="120" align="center" />
            <el-table-column label="面别" min-width="96" align="center">
              <template #default="scope">{{ scope.row.faceDetail || '--' }}</template>
            </el-table-column>
            <el-table-column label="使用设备" prop="equipmentName" min-width="120" align="center" />
            <el-table-column label="操作者" prop="operatorName" min-width="100" align="center" />
            <el-table-column label="实际工时" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.actualHours) }}</template>
            </el-table-column>
            <el-table-column label="完成数量" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.actualQuantity) }}</template>
            </el-table-column>
            <el-table-column label="合格" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.qualifiedQuantity) }}</template>
            </el-table-column>
            <el-table-column label="备注" prop="scheduleRemark" min-width="140" align="center" />
          </el-table>
        </div>
        <el-empty v-else description="暂无现场报工记录" :image-size="72" />
      </section>
    </main>

    <el-empty v-else-if="!loading" description="未找到工单扫码数据" />

    <el-dialog v-model="reportOpen" title="工单执行" width="560px" append-to-body>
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
        <el-form-item label="待质检数量" v-if="Number(reportForm.currentStatus) === 5">
          <el-input v-model="reportForm.pendingInspectionQuantity" disabled />
        </el-form-item>
        <el-form-item label="执行类型" prop="reportType">
          <el-radio-group v-model="reportForm.reportType" @change="applyReportQuantityDefaults">
            <el-radio :label="1" :disabled="isReportTypeDisabled(1)">开工</el-radio>
            <el-radio :label="3" :disabled="isReportTypeDisabled(3)">完工</el-radio>
            <el-radio :label="4" :disabled="isReportTypeDisabled(4)">关闭</el-radio>
            <el-radio :label="5" :disabled="isReportTypeDisabled(5)">质检</el-radio>
            <el-radio :label="9" :disabled="isReportTypeDisabled(9)">归档</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="完工数量" prop="reportQuantity" v-if="reportForm.reportType === 3">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :max="reportForm.remainingQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="质检数量" prop="reportQuantity" v-if="reportForm.reportType === 5">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :max="reportForm.pendingInspectionQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="reportForm.reportType === 5">
          <el-input-number v-model="reportForm.qualifiedQuantity" :min="0" :max="reportForm.reportQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="不合格数量" prop="unqualifiedQuantity" v-if="reportForm.reportType === 5">
          <el-input-number v-model="reportForm.unqualifiedQuantity" :min="0" :max="reportForm.reportQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="reportForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="reportSubmitting" @click="submitWorkReport">确定</el-button>
        <el-button @click="reportOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="procedureOpen" title="工序报工" width="620px" append-to-body>
      <el-form ref="procedureRef" :model="procedureForm" :rules="procedureRules" label-width="110px" v-loading="procedureLoading">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="工序" prop="processName">
          <el-select
            v-model="procedureForm.processName"
            placeholder="请选择工序"
            filterable
            style="width: 100%"
            @change="handleProcedureProcessChange"
          >
            <el-option
              v-for="item in procedureProcessOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="项目编号">
          <el-input :model-value="selectedProcedure.projectCode || '--'" disabled />
        </el-form-item>
        <el-form-item label="模具编号">
          <el-input :model-value="selectedProcedure.moldCode || '--'" disabled />
        </el-form-item>
        <el-form-item label="零件编号">
          <el-input :model-value="selectedProcedure.partCode || '--'" disabled />
        </el-form-item>
        <el-form-item label="面别明细">
          <el-select
            v-model="procedureForm.faceDetail"
            placeholder="请选择面别"
            filterable
            clearable
            style="width: 100%"
            @change="handleProcedureFaceChange"
          >
            <el-option
              v-for="item in procedureFaceOptions"
              :key="item.value || '__empty_face__'"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="设备">
          <el-select
            v-model="procedureForm.resource"
            placeholder="请选择设备"
            filterable
            clearable
            style="width: 100%"
            @change="handleProcedureResourceChange"
          >
            <el-option
              v-for="item in procedureResourceOptions"
              :key="item.value || '__empty_resource__'"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="对应人员">
          <el-select
            v-model="procedureForm.operator"
            placeholder="请选择人员"
            filterable
            clearable
            style="width: 100%"
            @change="handleProcedureOperatorChange"
          >
            <el-option
              v-for="item in procedureOperatorOptions"
              :key="item.value || '__empty_operator__'"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="计划开始">
          <el-input v-model="procedureForm.startTimeText" disabled />
        </el-form-item>
        <el-form-item label="计划结束">
          <el-input v-model="procedureForm.endTimeText" disabled />
        </el-form-item>
        <el-form-item label="执行类型" prop="action">
          <el-radio-group v-model="procedureForm.action" @change="applyProcedureQuantityDefaults">
            <el-radio
              v-for="item in procedureActionOptions"
              :key="item.value"
              :label="item.value"
              :disabled="!canProcedureAction(currentProcedureRow, item.value)"
            >
              {{ item.label }}
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="计划数" v-if="procedureForm.action === 'complete'">
          <el-input v-model="procedureForm.planQuantity" disabled />
        </el-form-item>
        <el-form-item label="实际完成量" prop="actualQuantity" v-if="procedureForm.action === 'complete'">
          <el-input-number v-model="procedureForm.actualQuantity" :min="0" :max="procedureForm.planQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格" prop="qualifiedQuantity" v-if="procedureForm.action === 'complete'">
          <el-input-number v-model="procedureForm.qualifiedQuantity" :min="0" :max="procedureForm.actualQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="返修" prop="reworkQuantity" v-if="procedureForm.action === 'complete'">
          <el-input-number v-model="procedureForm.reworkQuantity" :min="0" :max="procedureForm.actualQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="报废" prop="scrapQuantity" v-if="procedureForm.action === 'complete'">
          <el-input-number v-model="procedureForm.scrapQuantity" :min="0" :max="procedureForm.actualQuantity || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="procedureForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="procedureSubmitting" @click="submitProcedureReport">确定</el-button>
        <el-button @click="procedureOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="materialActionOpen" :title="materialActionDialogTitle" width="920px" append-to-body>
      <el-form ref="materialActionRef" :model="materialActionForm" label-width="90px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="处理类型">
          <el-radio-group v-model="currentMaterialActionType" @change="refreshMaterialActionLines">
            <el-radio-button
              v-for="item in materialActionOptions"
              :key="item.value"
              :label="item.value"
            >
              {{ item.label }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="统一备注">
          <el-input v-model="materialActionForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <el-empty v-if="!materialActionLines.length" :description="`当前没有可${materialActionLabel(currentMaterialActionType)}的物料记录`" :image-size="72" />
      <el-table v-else :data="materialActionLines" size="small" border>
        <el-table-column label="物料编号" prop="materialNo" min-width="120" align="center" />
        <el-table-column label="物料名称" prop="materialName" min-width="140" show-overflow-tooltip />
        <el-table-column label="规格/用途" prop="specification" min-width="140" show-overflow-tooltip />
        <el-table-column label="批次/仓库" min-width="140" align="center">
          <template #default="scope">{{ [scope.row.batchNo, scope.row.warehouse].filter(Boolean).join(' / ') || '--' }}</template>
        </el-table-column>
        <el-table-column label="可操作数量" width="110" align="center">
          <template #default="scope">{{ formatNumber(scope.row.availableQuantity) }}</template>
        </el-table-column>
        <el-table-column label="本次数量" width="160" align="center">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.actionQuantity"
              :min="0"
              :max="Number(scope.row.availableQuantity || 0)"
              :precision="3"
              controls-position="right"
              style="width: 100%"
            />
          </template>
        </el-table-column>
        <el-table-column label="行备注" min-width="160">
          <template #default="scope">
            <el-input v-model="scope.row.remark" />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button type="primary" :loading="materialActionSubmitting" @click="submitMaterialAction">确定</el-button>
        <el-button @click="materialActionOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="abnormalActionOpen" title="异常处理" width="520px" append-to-body>
      <el-form label-width="96px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="处理类型">
          <el-radio-group v-model="abnormalActionType" class="action-radio-grid">
            <el-radio-button label="reschedule" :disabled="!canReschedule">申请重排</el-radio-button>
            <el-radio-button label="repair" :disabled="!canRepair">发起整修</el-radio-button>
            <el-radio-button label="repairProgress" :disabled="!hasLinkedRepairOrder">整修进度</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitAbnormalAction">确定</el-button>
        <el-button @click="abnormalActionOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="previewOpen" :title="previewTitle" width="92vw" class="scan-preview-dialog" append-to-body>
      <div v-loading="previewLoading" class="excel-preview">
        <vue-office-excel
          v-if="previewSrc"
          :src="previewSrc"
          class="excel-preview__viewer"
          @rendered="previewLoading = false"
          @error="handlePreviewError"
        />
        <div v-else-if="previewFallbackVisible" class="scan-preview-fallback">
          <el-tabs v-model="previewActiveSheet">
            <el-tab-pane v-for="sheet in previewSheets" :key="sheet.name" :name="sheet.name" :label="sheet.name">
              <div class="fallback-table-wrap">
                <table class="fallback-table">
                  <tbody>
                    <tr v-for="rowIndex in sheet.maxRow" :key="rowIndex">
                      <th>{{ rowIndex }}</th>
                      <td v-for="colIndex in sheet.maxColumn" :key="colIndex">
                        {{ fallbackCellValue(sheet, rowIndex, colIndex) }}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
        <el-empty v-else-if="!previewLoading" description="暂无可预览文件" />
      </div>
    </el-dialog>

    <el-drawer
      v-model="repairDrawerOpen"
      title="整修单进度"
      size="540px"
      append-to-body
      class="repair-flow-drawer"
    >
      <div class="repair-flow-drawer__body" v-loading="repairFlowLoading">
        <el-empty v-if="!repairOrder.id && !repairFlowLoading" description="暂无整修单流程数据" :image-size="72" />
        <template v-else>
          <div class="repair-summary">
            <div>
              <div class="repair-summary__no">{{ repairOrder.repairNo || linkedRepairOrderNo }}</div>
              <div class="repair-summary__meta">
                {{ repairOrder.projectDisplay || workOrder.projectNo || '--' }} / {{ repairOrder.moldDisplay || workOrder.moldNo || '--' }} / {{ repairOrder.partDisplay || workOrder.partName || '--' }}
              </div>
            </div>
            <el-tag :type="repairStatusTag(repairOrder.status)" effect="dark">
              {{ repairStatusLabel(repairOrder.status) }}
            </el-tag>
          </div>

          <el-descriptions :column="1" border size="small" class="repair-detail-descriptions">
            <el-descriptions-item label="当前节点">{{ repairCurrentNodeLabel(repairOrder.currentNode) }}</el-descriptions-item>
            <el-descriptions-item label="异常环节">{{ repairAbnormalStageLabel(repairOrder.abnormalStage) }}</el-descriptions-item>
            <el-descriptions-item label="责任部门">{{ repairOrder.responsibleDeptName || '--' }}</el-descriptions-item>
            <el-descriptions-item label="责任人">{{ repairOrder.responsibleUserName || '--' }}</el-descriptions-item>
            <el-descriptions-item label="计划完成">{{ formatDateTime(repairOrder.planDeadline) }}</el-descriptions-item>
          </el-descriptions>

          <div class="repair-drawer-title">流程进度</div>
          <div class="repair-step-list">
            <div
              v-for="(step, index) in repairFlowSteps"
              :key="step.key"
              class="repair-step"
              :class="`is-${step.state}`"
            >
              <div class="repair-step__rail">
                <span class="repair-step__dot">{{ index + 1 }}</span>
                <span v-if="index < repairFlowSteps.length - 1" class="repair-step__line" />
              </div>
              <div class="repair-step__content">
                <div class="repair-step__head">
                  <span>{{ step.label }}</span>
                  <el-tag v-if="step.state === 'current'" size="small" type="primary">当前</el-tag>
                  <el-tag v-else-if="step.state === 'done'" size="small" type="success">已到达</el-tag>
                  <el-tag v-else size="small" type="info">待处理</el-tag>
                </div>
                <div class="repair-step__note">{{ step.eventNote || step.note }}</div>
                <el-tag v-if="step.eventLabel" size="small" :type="step.eventType || 'warning'" class="repair-step__event">
                  {{ step.eventLabel }}
                </el-tag>
              </div>
            </div>
          </div>

          <div class="repair-drawer-title">最近进展</div>
          <div v-if="latestRepairProgress" class="repair-progress-card">
            <div class="repair-progress-card__head">
              <span>{{ latestRepairProgress.progressStage || repairCurrentNodeLabel(repairOrder.currentNode) }}</span>
              <el-tag size="small" type="success">{{ formatProgressPercent(latestRepairProgress.progressPercent) }}</el-tag>
            </div>
            <div class="repair-progress-card__body">{{ latestRepairProgress.actionDesc || '--' }}</div>
            <div class="repair-progress-card__meta">
              {{ latestRepairProgress.reportUserName || '--' }} · {{ formatDateTime(latestRepairProgress.reportTime) }}
            </div>
          </div>
          <el-empty v-else description="暂无进展上报" :image-size="56" />

          <div class="repair-drawer-title">流转记录</div>
          <el-timeline v-if="repairActionRows.length" class="repair-action-timeline">
            <el-timeline-item
              v-for="item in repairActionRows"
              :key="item.id || `${item.actionCode}-${item.createdAt}`"
              :timestamp="formatDateTime(item.createdAt)"
              placement="top"
            >
              <div class="repair-action-title">{{ item.actionName || item.actionCode || '流程动作' }}</div>
              <div class="repair-action-content">{{ item.actionContent || '--' }}</div>
              <div class="repair-action-operator">{{ item.operatorName || '--' }}</div>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-else description="暂无流转记录" :image-size="56" />
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'
import { parseTime } from '@/utils/ruoyi'
import {
  archiveWorkOrder,
  createRepairFromWorkOrder,
  getScanWorkOrderRepairFlow,
  getScanWorkOrderDetail,
  previewScanWorkOrderNcAttachment,
  submitRescheduleRequest,
  submitWorkOrderMaterialAction
} from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import {
  listDashboardOrders,
  outsourceDashboardOrder,
  runDashboardOrderAction
} from '@/api/production/procedureWorkReport'

const route = useRoute()
const loading = ref(false)
const loaded = ref(false)
const scanData = ref({})
const reportOpen = ref(false)
const reportSubmitting = ref(false)
const reportRef = ref(null)
const procedureOpen = ref(false)
const procedureLoading = ref(false)
const procedureSubmitting = ref(false)
const procedureRef = ref(null)
const procedureRows = ref([])
const procedureRowsWorkOrderNo = ref('')
const materialActionOpen = ref(false)
const materialActionSubmitting = ref(false)
const materialActionRef = ref(null)
const materialActionLines = ref([])
const currentMaterialActionType = ref('issue')
const abnormalActionOpen = ref(false)
const abnormalActionType = ref('reschedule')
const previewOpen = ref(false)
const previewTitle = ref('')
const previewSrc = ref('')
const previewLoading = ref(false)
const previewFallbackVisible = ref(false)
const previewSheets = ref([])
const previewActiveSheet = ref('')
const previewCurrentAttachment = ref(null)
const repairDrawerOpen = ref(false)
const repairFlowLoading = ref(false)
const repairFlowDetail = ref(newRepairFlowDetail())
let previewObjectUrl = ''

const repairStatusOptions = [
  { label: '草稿', value: 1 },
  { label: '待审批', value: 2 },
  { label: '整改中', value: 3 },
  { label: '待验收', value: 4 },
  { label: '已完成', value: 5 },
  { label: '已关闭', value: 6 },
]

const repairCurrentNodeOptions = [
  { label: '草稿', value: 'draft' },
  { label: '审批', value: 'approve' },
  { label: '方案提报', value: 'plan_submit' },
  { label: '方案评审', value: 'plan_review' },
  { label: '设计整改', value: 'process_design' },
  { label: '采购整改', value: 'process_purchase' },
  { label: '加工整改-简单', value: 'process_machining_simple' },
  { label: '加工整改-复杂', value: 'process_machining_complex' },
  { label: '装配整改', value: 'process_assembly' },
  { label: '试模整改', value: 'process_trial' },
  { label: '工艺改善整改', value: 'process_process_improvement' },
  { label: '验收', value: 'acceptance' },
  { label: '闭环确认', value: 'schedule_confirm' },
  { label: '归档', value: 'archive' },
  { label: '关闭', value: 'closed' },
]

const repairAbnormalStageOptions = [
  { label: '设计异常', value: 1 },
  { label: '采购异常', value: 2 },
  { label: '加工异常', value: 3 },
  { label: '装配异常', value: 4 },
  { label: '试模异常', value: 5 },
  { label: '工艺改善', value: 6 },
]

const reportForm = reactive({
  orderId: undefined,
  orderNo: '',
  moldNo: '',
  partNo: '',
  partName: '',
  processName: '',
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
  workHours: undefined,
  remark: '',
})

const reportRules = {
  reportType: [{ required: true, message: '执行类型不能为空', trigger: 'change' }],
  reportQuantity: [{ validator: validateReportQuantity, trigger: ['blur', 'change'] }],
  qualifiedQuantity: [{ validator: validateQualityQuantity, trigger: ['blur', 'change'] }],
  unqualifiedQuantity: [{ validator: validateQualityQuantity, trigger: ['blur', 'change'] }],
}

const procedureForm = reactive({
  reference: '',
  processName: '',
  action: 'start',
  faceDetail: '',
  resource: '',
  operator: '',
  startTimeText: '',
  endTimeText: '',
  planQuantity: 0,
  actualQuantity: 0,
  qualifiedQuantity: 0,
  reworkQuantity: 0,
  scrapQuantity: 0,
  remark: '',
})

const procedureRules = {
  reference: [{ required: true, message: '请选择工序', trigger: 'change' }],
  processName: [{ required: true, message: '请选择工序', trigger: 'change' }],
  action: [{ required: true, message: '请选择执行类型', trigger: 'change' }],
  actualQuantity: [{ validator: validateProcedureQuantity, trigger: ['blur', 'change'] }],
  qualifiedQuantity: [{ validator: validateProcedureResultQuantity, trigger: ['blur', 'change'] }],
  reworkQuantity: [{ validator: validateProcedureResultQuantity, trigger: ['blur', 'change'] }],
  scrapQuantity: [{ validator: validateProcedureResultQuantity, trigger: ['blur', 'change'] }],
}

const procedureActionOptions = [
  { label: '开始', value: 'start' },
  { label: '派回', value: 'sendback' },
  { label: '完成', value: 'complete' },
  { label: '取消', value: 'cancel' },
  { label: '暂停', value: 'pause' },
  { label: '委外', value: 'outsource' },
]

const procedureActionLabelMap = procedureActionOptions.reduce((result, item) => {
  result[item.value] = item.label
  return result
}, {})

const materialActionOptions = [
  { label: '领料', value: 'issue' },
  { label: '退料', value: 'return' },
  { label: '补料', value: 'supplement' },
  { label: '损耗', value: 'loss' },
]

const materialActionLabelMap = materialActionOptions.reduce((result, item) => {
  result[item.value] = item.label
  return result
}, {})

const materialActionForm = reactive({
  remark: '',
})

const workOrder = computed(() => scanData.value.workOrder || {})
const operationRows = computed(() => Array.isArray(scanData.value.operationRows) ? scanData.value.operationRows : [])
const materialRows = computed(() => Array.isArray(scanData.value.materialRows) ? scanData.value.materialRows : [])
const materialActions = computed(() => Array.isArray(scanData.value.materialActions) ? scanData.value.materialActions : [])
const ncAttachments = computed(() => Array.isArray(scanData.value.ncAttachments) ? scanData.value.ncAttachments : [])
const scheduleInfo = computed(() => scanData.value.scheduleInfo || {})
const scheduleRecordRows = computed(() => Array.isArray(scanData.value.scheduleRecordRows) ? scanData.value.scheduleRecordRows : [])
const linkedRepairOrderId = computed(() => toNumberOrUndefined(workOrder.value.repairOrderId ?? workOrder.value.repair_order_id))
const linkedRepairOrderNo = computed(() => workOrder.value.repairOrderNo || workOrder.value.repair_order_no || '--')
const hasLinkedRepairOrder = computed(() => Boolean(linkedRepairOrderId.value))
const repairOrder = computed(() => repairFlowDetail.value.repairOrder || {})
const repairFlowSteps = computed(() => buildRepairFlowSteps(repairOrder.value, repairFlowDetail.value))
const repairActionRows = computed(() => {
  return [...(repairFlowDetail.value.actions || [])].sort((a, b) => {
    return String(b.createdAt || '').localeCompare(String(a.createdAt || ''))
  })
})
const latestRepairProgress = computed(() => {
  const rows = [...(repairFlowDetail.value.progressList || [])].sort((a, b) => {
    return String(b.reportTime || '').localeCompare(String(a.reportTime || ''))
  })
  return rows[0] || null
})
const routeOperationNames = computed(() => {
  return distinctProcedureOptions(
    operationRows.value
      .map((item) => normalizeProcedureText(item.operationName))
      .filter(Boolean)
  )
})
const procedureProcessOptions = computed(() => {
  const routeNames = routeOperationNames.value
  const rowNames = distinctProcedureOptions(procedureRows.value.map((item) => item.processName).filter(Boolean))
  return [...routeNames, ...rowNames.filter((item) => !routeNames.includes(item))]
    .filter((item) => procedureRows.value.some((row) => row.processName === item))
    .map((item) => ({ label: item, value: item }))
})
const procedureFaceOptions = computed(() => {
  return distinctProcedureOptions(procedureRowsForProcess.value.map((item) => item.faceDetail))
    .map((item) => ({ label: item || '无面别', value: item }))
})
const procedureResourceOptions = computed(() => {
  return distinctProcedureOptions(procedureRowsForFace.value.map((item) => item.scheduledResource))
    .map((item) => ({ label: item || '未指定设备', value: item }))
})
const procedureOperatorOptions = computed(() => {
  return distinctProcedureOptions(procedureRowsForResource.value.map((item) => item.operator))
    .map((item) => ({ label: item || '未指定人员', value: item }))
})
const procedureRowsForProcess = computed(() => {
  return procedureRows.value.filter((item) => item.processName === procedureForm.processName)
})
const procedureRowsForFace = computed(() => {
  return procedureRowsForProcess.value.filter((item) => item.faceDetail === procedureForm.faceDetail)
})
const procedureRowsForResource = computed(() => {
  return procedureRowsForFace.value.filter((item) => item.scheduledResource === procedureForm.resource)
})
const selectedProcedure = computed(() => {
  return procedureRows.value.find((item) => item.reference === procedureForm.reference) || findProcedureBySelection() || {}
})
const currentProcedureRow = computed(() => ({
  ...selectedProcedure.value,
  faceDetail: procedureForm.faceDetail,
  scheduledResource: procedureForm.resource,
  operator: procedureForm.operator,
}))

const statusTag = computed(() => {
  const text = String(workOrder.value.statusLabel || '')
  if (text.includes('完成')) return 'success'
  if (text.includes('质检') || text.includes('排产')) return 'warning'
  if (text.includes('关闭')) return 'info'
  return 'primary'
})

const canArchive = computed(() => Number(workOrder.value.status) === 3 && !workOrder.value.archivedAt)
const canReschedule = computed(() => !workOrder.value.archivedAt && ![3, 4].includes(Number(workOrder.value.status)))
const canRepair = computed(() => {
  const status = Number(workOrder.value.status)
  return !workOrder.value.archivedAt && status !== 2 && Boolean(workOrder.value.moldId) && Boolean(workOrder.value.partId)
})
const canMaterialAction = computed(() => !workOrder.value.archivedAt && Number(workOrder.value.status) !== 4)
const materialActionDialogTitle = computed(() => '物料处理')

onMounted(loadScanDetail)
onBeforeUnmount(revokePreviewUrl)

async function loadScanDetail() {
  const workOrderId = Number(route.params.workOrderId || 0)
  if (!workOrderId) {
    ElMessage.warning('二维码中的工单ID无效')
    return
  }
  loading.value = true
  try {
    const response = await getScanWorkOrderDetail(workOrderId)
    scanData.value = response?.data || {}
    loaded.value = Boolean(scanData.value?.workOrder)
  } finally {
    loading.value = false
  }
}

async function openRepairFlowDrawer() {
  const workOrderId = Number(route.params.workOrderId || workOrder.value.id || 0)
  const repairOrderId = Number(linkedRepairOrderId.value || 0)
  if (!workOrderId || !repairOrderId) {
    ElMessage.warning('当前工单暂未关联整修单')
    return
  }
  repairFlowDetail.value = newRepairFlowDetail()
  repairDrawerOpen.value = true
  repairFlowLoading.value = true
  try {
    const response = await getScanWorkOrderRepairFlow(workOrderId, repairOrderId)
    repairFlowDetail.value = normalizeRepairFlow(dataOf(response))
  } catch (error) {
    repairFlowDetail.value = newRepairFlowDetail()
    ElMessage.error(error?.message || '读取整修单流程失败')
  } finally {
    repairFlowLoading.value = false
  }
}

function canReportType(reportType) {
  const status = Number(workOrder.value.status)
  const archived = Boolean(workOrder.value.archivedAt)
  const planQuantity = Number(workOrder.value.planQuantity || 0)
  const completedQuantity = Number(workOrder.value.completedQuantity || 0)
  const qualifiedQuantity = Number(workOrder.value.qualifiedQuantity || 0)
  const unqualifiedQuantity = Number(workOrder.value.unqualifiedQuantity || 0)
  const remainingQuantity = Math.max(planQuantity - completedQuantity, 0)
  const pendingInspectionQuantity = Math.max(completedQuantity - qualifiedQuantity - unqualifiedQuantity, 0)
  if (archived) return false
  if (reportType === 1) return status === 0
  if (reportType === 3) return status === 1 && remainingQuantity > 0
  if (reportType === 5) return status === 5 && pendingInspectionQuantity > 0
  if (reportType === 9) return canArchive.value
  return false
}

function openWorkOrderActionDialog() {
  fillReportForm()
  reportForm.reportType = firstEnabledReportType()
  applyReportQuantityDefaults()
  reportRef.value?.clearValidate?.()
  reportOpen.value = true
}

function firstEnabledReportType() {
  return [1, 3, 4, 5, 9].find((type) => !isReportTypeDisabled(type)) || defaultReportTypeByStatus(Number(workOrder.value.status))
}

function openWorkReportDialog(reportType) {
  const status = Number(workOrder.value.status)
  if (![0, 1, 3, 5].includes(status)) {
    ElMessage.warning('只有待开工、进行中或待质检的工单可以执行')
    return
  }
  fillReportForm()
  reportForm.reportType = reportType || defaultReportTypeByStatus(status)
  if (isReportTypeDisabled(reportForm.reportType)) {
    ElMessage.warning(disabledReportTypeMessage(reportForm.reportType))
    return
  }
  applyReportQuantityDefaults()
  reportRef.value?.clearValidate?.()
  reportOpen.value = true
}

function defaultReportTypeByStatus(status) {
  if (Number(status) === 0) return 1
  if (Number(status) === 1) return 3
  if (Number(status) === 5) return 5
  return 1
}

async function submitWorkReport() {
  if (!workOrder.value.id) {
    ElMessage.warning('未获取到工单ID')
    return
  }
  const valid = await reportRef.value?.validate?.().catch(() => false)
  if (!valid) {
    return
  }
  if (Number(reportForm.reportType) === 9) {
    if (!canArchive.value) {
      ElMessage.warning('当前工单不允许归档')
      return
    }
    reportSubmitting.value = true
    try {
      await archiveWorkOrder({
        orderId: workOrder.value.id,
        archiveReason: reportForm.remark || undefined,
      })
      ElMessage.success('工单已归档')
      reportOpen.value = false
      await loadScanDetail()
    } finally {
      reportSubmitting.value = false
    }
    return
  }
  reportSubmitting.value = true
  try {
    await addWorkReport({
      orderId: reportForm.orderId,
      reportType: reportForm.reportType,
      reportQuantity: [3, 5].includes(Number(reportForm.reportType)) ? reportForm.reportQuantity : 0,
      qualifiedQuantity: Number(reportForm.reportType) === 5 ? reportForm.qualifiedQuantity : 0,
      unqualifiedQuantity: Number(reportForm.reportType) === 5 ? reportForm.unqualifiedQuantity : 0,
      workHours: reportForm.workHours,
      remark: reportForm.remark,
    })
    ElMessage.success('执行成功')
    reportOpen.value = false
    await loadScanDetail()
  } finally {
    reportSubmitting.value = false
  }
}

function fillReportForm() {
  const row = workOrder.value || {}
  reportForm.orderId = row.id
  reportForm.orderNo = row.orderNo || ''
  reportForm.moldNo = row.moldNo || ''
  reportForm.partNo = row.partNo || ''
  reportForm.partName = row.partName || ''
  reportForm.processName = row.processName || ''
  reportForm.planQuantity = Number(row.planQuantity || 0)
  reportForm.completedQuantity = Number(row.completedQuantity || 0)
  reportForm.qualifiedQuantityDone = Number(row.qualifiedQuantity || 0)
  reportForm.unqualifiedQuantityDone = Number(row.unqualifiedQuantity || 0)
  reportForm.remainingQuantity = Math.max(reportForm.planQuantity - reportForm.completedQuantity, 0)
  reportForm.pendingInspectionQuantity = Math.max(
    reportForm.completedQuantity - reportForm.qualifiedQuantityDone - reportForm.unqualifiedQuantityDone,
    0
  )
  reportForm.currentStatus = Number(row.status)
  reportForm.reportQuantity = 0
  reportForm.qualifiedQuantity = 0
  reportForm.unqualifiedQuantity = 0
  reportForm.workHours = undefined
  reportForm.remark = ''
}

function applyReportQuantityDefaults() {
  const reportType = Number(reportForm.reportType)
  if (reportType === 3) {
    reportForm.reportQuantity = Number(reportForm.remainingQuantity || 0)
    reportForm.qualifiedQuantity = 0
    reportForm.unqualifiedQuantity = 0
    return
  }
  if (reportType === 5) {
    reportForm.reportQuantity = Number(reportForm.pendingInspectionQuantity || 0)
    reportForm.qualifiedQuantity = Number(reportForm.pendingInspectionQuantity || 0)
    reportForm.unqualifiedQuantity = 0
    return
  }
  reportForm.reportQuantity = 0
  reportForm.qualifiedQuantity = 0
  reportForm.unqualifiedQuantity = 0
}

function isReportTypeDisabled(reportType) {
  const currentStatus = Number(reportForm.currentStatus)
  if (reportType === 1) {
    return currentStatus !== 0
  }
  if (reportType === 3) {
    return currentStatus !== 1 || Number(reportForm.remainingQuantity || 0) <= 0
  }
  if (reportType === 4) {
    return currentStatus !== 1
  }
  if (reportType === 5) {
    return currentStatus !== 5 || Number(reportForm.pendingInspectionQuantity || 0) <= 0
  }
  if (reportType === 9) {
    return !canArchive.value
  }
  return true
}

function disabledReportTypeMessage(reportType) {
  if (reportType === 1) return '只有待开工工单可以开工'
  if (reportType === 3) return '只有进行中且存在待完工数量的工单可以完工'
  if (reportType === 4) return '只有进行中工单可以关闭'
  if (reportType === 5) return '只有待质检且存在待质检数量的工单可以质检'
  if (reportType === 9) return '只有已完成且未归档的工单可以归档'
  return '当前执行类型不可用'
}

async function openArchiveDialog() {
  if (!canArchive.value) {
    ElMessage.warning('当前工单不允许归档')
    return
  }
  try {
    const { value } = await ElMessageBox.prompt('请填写归档说明', '归档工单', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputType: 'textarea',
      inputPlaceholder: '请输入归档说明',
      inputValidator: (input) => (String(input || '').trim() ? true : '请填写归档说明'),
    })
    await archiveWorkOrder({
      orderId: workOrder.value.id,
      archiveReason: String(value || '').trim() || undefined,
    })
    ElMessage.success('工单已归档')
    await loadScanDetail()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error(error?.message || '归档失败')
    }
  }
}

async function openRescheduleDialog() {
  if (!canReschedule.value) {
    ElMessage.warning('当前工单不允许申请重排')
    return
  }
  try {
    const { value } = await ElMessageBox.prompt('请填写重排原因', '申请重排', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputType: 'textarea',
      inputPlaceholder: '请输入重排原因',
      inputValidator: (input) => (String(input || '').trim() ? true : '请填写重排原因'),
    })
    await submitRescheduleRequest({
      orderId: workOrder.value.id,
      requestReason: String(value || '').trim() || undefined,
    })
    ElMessage.success('重排申请已提交')
    await loadScanDetail()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error(error?.message || '提交失败')
    }
  }
}

async function openRepairDialog() {
  if (!canRepair.value) {
    ElMessage.warning('当前工单不允许发起整修')
    return
  }
  const moldId = Number(workOrder.value.moldId || 0)
  const partId = Number(workOrder.value.partId || 0)
  if (!moldId || !partId) {
    ElMessage.warning('当前工单缺少模具或零件信息，无法发起整修')
    return
  }
  try {
    await createRepairFromWorkOrder({
      orderId: workOrder.value.id,
      abnormalStage: 3,
      abnormalType: '扫码整修',
      abnormalDesc: workOrder.value.orderNo ? `由工单 ${workOrder.value.orderNo} 发起的零件级整修单` : '由工单扫码页发起的零件级整修单',
      priority: 1,
      repairLevel: 1,
      remark: '二维码工作台发起整修',
    })
    ElMessage.success('整修单已发起')
    await loadScanDetail()
    if (hasLinkedRepairOrder.value) {
      await openRepairFlowDrawer()
    }
  } catch (error) {
    ElMessage.error(error?.message || '发起整修失败')
  }
}

function validateReportQuantity(rule, value, callback) {
  const reportType = Number(reportForm.reportType)
  if (![3, 5].includes(reportType)) {
    callback()
    return
  }
  const reportQuantity = Number(value)
  const limitQuantity = reportType === 5
    ? Number(reportForm.pendingInspectionQuantity || 0)
    : Number(reportForm.remainingQuantity || 0)
  if (Number.isNaN(reportQuantity) || reportQuantity < 0) {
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

function validateQualityQuantity(rule, value, callback) {
  if (Number(reportForm.reportType) !== 5) {
    callback()
    return
  }
  const qualifiedQuantity = Number(reportForm.qualifiedQuantity ?? 0)
  const unqualifiedQuantity = Number(reportForm.unqualifiedQuantity ?? 0)
  const reportQuantity = Number(reportForm.reportQuantity || 0)
  if (qualifiedQuantity < 0 || unqualifiedQuantity < 0) {
    callback(new Error('质检数量不能小于0'))
    return
  }
  if (qualifiedQuantity + unqualifiedQuantity !== reportQuantity) {
    callback(new Error(`合格数量 + 不合格数量必须等于本次质检数量（${reportQuantity}）`))
    return
  }
  callback()
}

function materialActionLabel(actionType) {
  return materialActionLabelMap[actionType] || actionType || '物料动作'
}

function materialActionTag(actionType) {
  return {
    issue: 'success',
    return: 'info',
    supplement: 'primary',
    loss: 'danger',
  }[actionType] || 'info'
}

function materialActionAvailableQuantity(row = {}, actionType = currentMaterialActionType.value) {
  if (['issue', 'supplement'].includes(actionType)) {
    return Number(row.issueCapacity ?? 0)
  }
  return Number(row.issuedBalance ?? 0)
}

function openMaterialActionDialog(actionType) {
  if (!workOrder.value.id) {
    ElMessage.warning('未获取到工单ID')
    return
  }
  currentMaterialActionType.value = String(actionType || 'issue')
  materialActionForm.remark = ''
  refreshMaterialActionLines()
  materialActionRef.value?.clearValidate?.()
  materialActionOpen.value = true
}

function refreshMaterialActionLines() {
  materialActionLines.value = materialRows.value
    .map((item) => {
      const availableQuantity = materialActionAvailableQuantity(item, currentMaterialActionType.value)
      return {
        reservationId: Number(item.reservationId || item.id || 0),
        materialNo: item.materialNo,
        materialName: item.materialName,
        specification: item.specification,
        batchNo: item.batchNo,
        warehouse: item.warehouse,
        availableQuantity,
        actionQuantity: availableQuantity > 0 ? Number(availableQuantity.toFixed(3)) : 0,
        remark: '',
      }
    })
    .filter((item) => item.reservationId && item.availableQuantity > 0)
}

async function submitMaterialAction() {
  if (!workOrder.value.id) {
    ElMessage.warning('未获取到工单ID')
    return
  }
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
    ElMessage.success(`${materialActionLabel(currentMaterialActionType.value)}登记成功`)
    materialActionOpen.value = false
    await loadScanDetail()
  } finally {
    materialActionSubmitting.value = false
  }
}

function openAbnormalActionDialog() {
  abnormalActionType.value = firstEnabledAbnormalActionType()
  abnormalActionOpen.value = true
}

function firstEnabledAbnormalActionType() {
  if (canReschedule.value) return 'reschedule'
  if (canRepair.value) return 'repair'
  if (hasLinkedRepairOrder.value) return 'repairProgress'
  return ''
}

async function submitAbnormalAction() {
  const actionType = abnormalActionType.value
  if (!actionType) {
    ElMessage.warning('当前没有可执行的异常处理动作')
    return
  }
  abnormalActionOpen.value = false
  if (actionType === 'reschedule') {
    await openRescheduleDialog()
    return
  }
  if (actionType === 'repair') {
    await openRepairDialog()
    return
  }
  if (actionType === 'repairProgress') {
    await openRepairFlowDrawer()
  }
}

async function openProcedureWorkReport() {
  if (!workOrder.value.orderNo) {
    ElMessage.warning('未获取到工单号')
    return
  }
  procedureOpen.value = true
  procedureForm.reference = ''
  procedureForm.processName = ''
  procedureForm.action = 'start'
  procedureForm.faceDetail = ''
  procedureForm.resource = ''
  procedureForm.operator = ''
  procedureForm.startTimeText = ''
  procedureForm.endTimeText = ''
  procedureForm.planQuantity = 0
  procedureForm.actualQuantity = 0
  procedureForm.qualifiedQuantity = 0
  procedureForm.reworkQuantity = 0
  procedureForm.scrapQuantity = 0
  procedureForm.remark = ''
  procedureRef.value?.clearValidate?.()
  await loadProcedureRows()
}

function normalizeProcedureText(value) {
  return String(value ?? '').trim()
}

function distinctProcedureOptions(values = []) {
  const result = []
  values.forEach((value) => {
    const text = normalizeProcedureText(value)
    if (!result.includes(text)) {
      result.push(text)
    }
  })
  return result
}

function normalizeProcedureStatus(value) {
  return normalizeProcedureText(value).toLowerCase()
}

function statusFromProcedureReportType(reportType) {
  return (
    {
      start: 'running',
      progress: 'running',
      pause: 'paused',
      complete: 'completed',
      sendback: 'sendback',
      cancel: 'canceled',
      canceled: 'canceled',
      outsource: 'outsourced',
      outsourced: 'outsourced',
    }[normalizeProcedureStatus(reportType)] || ''
  )
}

function normalizeProcedureRow(row = {}) {
  const latestReportType = normalizeProcedureStatus(row.latestReportType ?? row.latest_report_type)
  const operationStatus =
    normalizeProcedureStatus(row.operationStatus ?? row.operation_status ?? row.business_status ?? row.status) ||
    statusFromProcedureReportType(latestReportType)
  return {
    reference: normalizeProcedureText(row.reference ?? row.action_reference),
    gongdanId: normalizeProcedureText(row.workOrderNo ?? row.work_order_no ?? row.gongdanId ?? row.gongdan_id),
    projectCode: normalizeProcedureText(row.projectCode ?? row.project_code),
    moldCode: normalizeProcedureText(row.moldCode ?? row.mold_code),
    partCode: normalizeProcedureText(row.partCode ?? row.part_code),
    processName: normalizeProcedureText(row.processName ?? row.process_name ?? row.process_label),
    faceDetail: normalizeProcedureText(row.faceDetail ?? row.face_detail ?? row.faceName ?? row.face_name),
    scheduledResource: normalizeProcedureText(row.scheduledResource ?? row.scheduled_resource),
    operator: normalizeProcedureText(row.operator ?? row.operatorName ?? row.operator_name),
    operationplanStatus: normalizeProcedureStatus(row.operationplanStatus ?? row.operationplan_status ?? row.db_status),
    operationStatus,
    latestReportType,
    startTime: row.startTime ?? row.start_time ?? row.startdate ?? null,
    endTime: row.endTime ?? row.end_time ?? row.enddate ?? null,
    quantity: Number(row.quantity ?? row.planQuantity ?? row.planned_quantity ?? 0),
    quantityCompleted: Number(row.quantityCompleted ?? row.quantity_completed ?? 0),
    isOutsourced:
      Boolean(row.isOutsourced ?? row.is_outsourced) || ['outsource', 'outsourced'].includes(latestReportType),
  }
}

function procedureRouteIndex(processName) {
  const index = routeOperationNames.value.indexOf(processName)
  return index >= 0 ? index : 9999
}

function procedureFaceRouteIndex(processName, faceDetail) {
  const index = operationRows.value.findIndex((item) => {
    return normalizeProcedureText(item.operationName) === processName &&
      normalizeProcedureText(item.faceName ?? item.faceDetail) === faceDetail
  })
  return index >= 0 ? index : 9999
}

function compareProcedureRouteOrder(a, b) {
  const routeDiff = procedureRouteIndex(a.processName) - procedureRouteIndex(b.processName)
  if (routeDiff !== 0) return routeDiff
  const faceDiff = procedureFaceRouteIndex(a.processName, a.faceDetail) - procedureFaceRouteIndex(b.processName, b.faceDetail)
  if (faceDiff !== 0) return faceDiff
  return String(a.startTime || '').localeCompare(String(b.startTime || '')) || String(a.reference || '').localeCompare(String(b.reference || ''))
}

async function loadProcedureRows() {
  const currentWorkOrderNo = workOrder.value.orderNo || ''
  if (procedureRowsWorkOrderNo.value === currentWorkOrderNo && procedureRows.value.length) {
    const firstActionable = procedureRows.value.find((item) => defaultProcedureAction(item)) || procedureRows.value[0]
    applyProcedureSelection(firstActionable)
    return
  }
  procedureLoading.value = true
  try {
    const response = await listDashboardOrders({
      filter: 'all',
      page: 1,
      page_size: 1000,
      q: currentWorkOrderNo,
    })
    const rows = (response.rows || []).map((item) => normalizeProcedureRow(item))
    procedureRows.value = rows
      .filter((item) => item.reference && item.gongdanId === currentWorkOrderNo)
      .sort(compareProcedureRouteOrder)
    procedureRowsWorkOrderNo.value = currentWorkOrderNo
    if (!procedureRows.value.length) {
      ElMessage.warning('当前工单暂无可报工工序')
      return
    }
    const firstActionable = procedureRows.value.find((item) => defaultProcedureAction(item)) || procedureRows.value[0]
    applyProcedureSelection(firstActionable)
  } finally {
    procedureLoading.value = false
  }
}

function procedureOptionLabel(row = {}) {
  return [
    row.processName || '工序',
    row.faceDetail,
    row.scheduledResource,
    row.operator,
  ].filter(Boolean).join(' / ')
}

function procedureState(row = {}) {
  if (row.isOutsourced) return 'outsourced'
  if (row.operationStatus) return row.operationStatus
  const operationplanStatusMap = {
    proposed: 'pending',
    approved: 'scheduled',
    confirmed: 'running',
    completed: 'completed',
    closed: 'closed',
  }
  return operationplanStatusMap[row.operationplanStatus] || 'pending'
}

function canProcedureAction(row = {}, actionType) {
  const dbStatus = normalizeProcedureStatus(row.operationplanStatus)
  const businessStatus = normalizeProcedureStatus(row.operationStatus || procedureState(row))
  if (!row.reference || row.isOutsourced) return false
  if (actionType === 'start') {
    return ['proposed', 'approved'].includes(dbStatus) || ['paused', 'sendback', 'canceled'].includes(businessStatus)
  }
  if (actionType === 'sendback') {
    return ['approved', 'confirmed'].includes(dbStatus) || ['running', 'paused'].includes(businessStatus)
  }
  if (actionType === 'complete') {
    return ['approved', 'confirmed'].includes(dbStatus) || ['running', 'paused'].includes(businessStatus)
  }
  if (actionType === 'cancel') {
    return (
      ['proposed', 'approved', 'confirmed'].includes(dbStatus) ||
      ['running', 'paused', 'sendback'].includes(businessStatus)
    )
  }
  if (actionType === 'pause') {
    return businessStatus === 'running'
  }
  if (actionType === 'outsource') {
    return ['proposed', 'approved', 'confirmed', 'pending', 'scheduled', 'canceled', 'sendback'].includes(
      businessStatus || dbStatus
    )
  }
  return false
}

function defaultProcedureAction(row = {}) {
  return procedureActionOptions.find((item) => canProcedureAction(row, item.value))?.value || ''
}

function getProcedureRowsBySelection({ processName, faceDetail, resource, operator } = {}) {
  return procedureRows.value.filter((item) => {
    if (processName !== undefined && item.processName !== processName) return false
    if (faceDetail !== undefined && item.faceDetail !== faceDetail) return false
    if (resource !== undefined && item.scheduledResource !== resource) return false
    if (operator !== undefined && item.operator !== operator) return false
    return true
  })
}

function firstProcedureValue(rows = [], field) {
  return distinctProcedureOptions(rows.map((item) => item[field]))[0] ?? ''
}

function findProcedureBySelection() {
  return getProcedureRowsBySelection({
    processName: procedureForm.processName,
    faceDetail: procedureForm.faceDetail,
    resource: procedureForm.resource,
    operator: procedureForm.operator,
  })[0] || getProcedureRowsBySelection({
    processName: procedureForm.processName,
    faceDetail: procedureForm.faceDetail,
    resource: procedureForm.resource,
  })[0] || getProcedureRowsBySelection({
    processName: procedureForm.processName,
    faceDetail: procedureForm.faceDetail,
  })[0] || getProcedureRowsBySelection({
    processName: procedureForm.processName,
  })[0]
}

function applyProcedureSelection(row = {}, options = {}) {
  if (!options.keepSelection) {
    procedureForm.processName = row.processName || ''
    procedureForm.faceDetail = row.faceDetail || ''
    procedureForm.resource = row.scheduledResource || ''
    procedureForm.operator = row.operator || ''
  }
  procedureForm.reference = row.reference || ''
  procedureForm.startTimeText = formatDateTime(row.startTime)
  procedureForm.endTimeText = formatDateTime(row.endTime)
  procedureForm.planQuantity = Number(row.quantity || 0)
  procedureForm.action = defaultProcedureAction(row)
  applyProcedureQuantityDefaults()
}

function syncProcedureSelectionFromCascade() {
  const row = findProcedureBySelection() || {}
  applyProcedureSelection(row, { keepSelection: true })
}

function handleProcedureProcessChange(processName) {
  const processRows = getProcedureRowsBySelection({ processName })
  procedureForm.faceDetail = firstProcedureValue(processRows, 'faceDetail')
  const faceRows = getProcedureRowsBySelection({ processName, faceDetail: procedureForm.faceDetail })
  procedureForm.resource = firstProcedureValue(faceRows, 'scheduledResource')
  const resourceRows = getProcedureRowsBySelection({
    processName,
    faceDetail: procedureForm.faceDetail,
    resource: procedureForm.resource,
  })
  procedureForm.operator = firstProcedureValue(resourceRows, 'operator')
  syncProcedureSelectionFromCascade()
  procedureRef.value?.clearValidate?.(['processName', 'reference', 'action'])
}

function handleProcedureFaceChange(faceDetail) {
  const faceRows = getProcedureRowsBySelection({ processName: procedureForm.processName, faceDetail })
  procedureForm.resource = firstProcedureValue(faceRows, 'scheduledResource')
  const resourceRows = getProcedureRowsBySelection({
    processName: procedureForm.processName,
    faceDetail,
    resource: procedureForm.resource,
  })
  procedureForm.operator = firstProcedureValue(resourceRows, 'operator')
  syncProcedureSelectionFromCascade()
  procedureRef.value?.clearValidate?.(['reference', 'action'])
}

function handleProcedureResourceChange(resource) {
  const resourceRows = getProcedureRowsBySelection({
    processName: procedureForm.processName,
    faceDetail: procedureForm.faceDetail,
    resource,
  })
  procedureForm.operator = firstProcedureValue(resourceRows, 'operator')
  syncProcedureSelectionFromCascade()
  procedureRef.value?.clearValidate?.(['reference', 'action'])
}

function handleProcedureOperatorChange() {
  syncProcedureSelectionFromCascade()
  procedureRef.value?.clearValidate?.('action')
}

function applyProcedureQuantityDefaults() {
  if (procedureForm.action !== 'complete') {
    procedureForm.actualQuantity = 0
    procedureForm.qualifiedQuantity = 0
    procedureForm.reworkQuantity = 0
    procedureForm.scrapQuantity = 0
    return
  }
  const planQuantity = Number(procedureForm.planQuantity || selectedProcedure.value.quantity || 0)
  const completedQuantity = Number(selectedProcedure.value.quantityCompleted || 0)
  const remainingQuantity = Math.max(planQuantity - completedQuantity, 0)
  procedureForm.actualQuantity = remainingQuantity || planQuantity
  procedureForm.qualifiedQuantity = procedureForm.actualQuantity
  procedureForm.reworkQuantity = 0
  procedureForm.scrapQuantity = 0
}

function validateProcedureQuantity(rule, value, callback) {
  if (procedureForm.action !== 'complete') {
    callback()
    return
  }
  const actualQuantity = Number(value)
  const planQuantity = Number(procedureForm.planQuantity || 0)
  if (Number.isNaN(actualQuantity) || actualQuantity < 0) {
    callback(new Error('实际完成量不能小于0'))
    return
  }
  if (planQuantity > 0 && actualQuantity > planQuantity) {
    callback(new Error(`实际完成量不能大于计划数（${planQuantity}）`))
    return
  }
  callback()
}

function validateProcedureResultQuantity(rule, value, callback) {
  if (procedureForm.action !== 'complete') {
    callback()
    return
  }
  const actualQuantity = Number(procedureForm.actualQuantity || 0)
  const qualifiedQuantity = Number(procedureForm.qualifiedQuantity || 0)
  const reworkQuantity = Number(procedureForm.reworkQuantity || 0)
  const scrapQuantity = Number(procedureForm.scrapQuantity || 0)
  if ([qualifiedQuantity, reworkQuantity, scrapQuantity].some((item) => Number.isNaN(item) || item < 0)) {
    callback(new Error('结果数量不能小于0'))
    return
  }
  if (qualifiedQuantity + reworkQuantity + scrapQuantity !== actualQuantity) {
    callback(new Error(`合格 + 返修 + 报废必须等于实际完成量（${actualQuantity}）`))
    return
  }
  callback()
}

async function submitProcedureReport() {
  const valid = await procedureRef.value?.validate?.().catch(() => false)
  if (!valid) return
  if (!procedureForm.reference) {
    ElMessage.warning('请选择有效的工序排产节点')
    return
  }
  if (!canProcedureAction(currentProcedureRow.value, procedureForm.action)) {
    ElMessage.warning('当前工序状态不支持该操作')
    return
  }
  procedureSubmitting.value = true
  try {
    if (procedureForm.action === 'outsource') {
      await outsourceDashboardOrder({
        reference: procedureForm.reference,
        confirm: true,
        reason: procedureForm.remark || '扫码工作台委外',
        create_outsource_order: false,
        faceDetail: procedureForm.faceDetail || undefined,
        resource: procedureForm.resource || undefined,
        operator: procedureForm.operator || undefined,
        process: selectedProcedure.value.processName || undefined,
        part_code: selectedProcedure.value.partCode || undefined,
        mold_code: selectedProcedure.value.moldCode || undefined,
        project_code: selectedProcedure.value.projectCode || undefined,
      })
    } else {
      const dashboardAction = {
        start: 'start',
        sendback: 'sendback',
        complete: 'finish',
        cancel: 'cancel',
        pause: 'pause',
      }[procedureForm.action]
      await runDashboardOrderAction({
        reference: procedureForm.reference,
        action: dashboardAction,
        faceDetail: procedureForm.faceDetail || undefined,
        resource: procedureForm.resource || undefined,
        operator: procedureForm.operator || undefined,
        actualQuantity: procedureForm.action === 'complete' ? procedureForm.actualQuantity : undefined,
        qualifiedQuantity: procedureForm.action === 'complete' ? procedureForm.qualifiedQuantity : undefined,
        reworkQuantity: procedureForm.action === 'complete' ? procedureForm.reworkQuantity : undefined,
        scrapQuantity: procedureForm.action === 'complete' ? procedureForm.scrapQuantity : undefined,
        remark: procedureForm.remark || undefined,
      })
    }
    ElMessage.success(`${procedureActionLabelMap[procedureForm.action] || '操作'}成功`)
    procedureOpen.value = false
    procedureRowsWorkOrderNo.value = ''
    await loadScanDetail()
  } finally {
    procedureSubmitting.value = false
  }
}

function formatFaceCodes(faceCodes) {
  return Array.isArray(faceCodes) && faceCodes.length ? faceCodes.join(', ') : '--'
}

function attachmentDownloadUrl(item = {}) {
  const workOrderId = Number(route.params.workOrderId || 0)
  const fileName = encodeURIComponent(item.sourceFileName || item.fileName || item.name || '')
  const baseApi = String(import.meta.env.VITE_APP_BASE_API || '').replace(/\/$/, '')
  return `${baseApi}/scan/work-order/${workOrderId}/nc-program-attachments/download?fileName=${fileName}`
}

async function openAttachmentPreview(item = {}) {
  revokePreviewUrl()
  previewTitle.value = item.fileName || item.name || 'NC程序单附件预览'
  previewFallbackVisible.value = false
  previewSheets.value = []
  previewActiveSheet.value = ''
  previewCurrentAttachment.value = item
  previewOpen.value = true
  previewLoading.value = true
  try {
    const response = await fetch(attachmentDownloadUrl(item))
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const blob = await response.blob()
    previewObjectUrl = URL.createObjectURL(blob)
    previewSrc.value = previewObjectUrl
  } catch (error) {
    await loadAttachmentPreviewFallback(item)
  }
}

function downloadAttachment(item = {}) {
  window.open(attachmentDownloadUrl(item), '_blank')
}

function newRepairFlowDetail() {
  return {
    repairOrder: {},
    plans: [],
    reviews: [],
    progressList: [],
    acceptances: [],
    actions: [],
    availableActions: [],
  }
}

function dataOf(response) {
  return response?.data ?? response ?? {}
}

function toNumberOrUndefined(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function normalizeRepairOrder(source = {}) {
  return {
    id: toNumberOrUndefined(source.id),
    repairNo: source.repairNo ?? source.repair_no,
    sourceType: source.sourceType ?? source.source_type,
    sourceId: toNumberOrUndefined(source.sourceId ?? source.source_id),
    projectDisplay: source.projectDisplay ?? source.project_display,
    moldDisplay: source.moldDisplay ?? source.mold_display,
    partDisplay: source.partDisplay ?? source.part_display,
    abnormalStage: toNumberOrUndefined(source.abnormalStage ?? source.abnormal_stage),
    repairLevel: toNumberOrUndefined(source.repairLevel ?? source.repair_level),
    status: toNumberOrUndefined(source.status),
    flowType: source.flowType ?? source.flow_type,
    currentNode: source.currentNode ?? source.current_node,
    responsibleDeptName: source.responsibleDeptName ?? source.responsible_dept_name,
    responsibleUserName: source.responsibleUserName ?? source.responsible_user_name,
    planDeadline: source.planDeadline ?? source.plan_deadline,
    abnormalDesc: source.abnormalDesc ?? source.abnormal_desc,
  }
}

function normalizeRepairFlow(source = {}) {
  return {
    repairOrder: normalizeRepairOrder(source.repairOrder ?? source.repair_order ?? {}),
    plans: source.plans ?? [],
    reviews: (source.reviews ?? []).map((item) => ({
      ...item,
      reviewType: toNumberOrUndefined(item?.reviewType ?? item?.review_type),
      reviewNode: item?.reviewNode ?? item?.review_node,
      reviewResult: toNumberOrUndefined(item?.reviewResult ?? item?.review_result),
      reviewComment: item?.reviewComment ?? item?.review_comment,
      reviewedAt: item?.reviewedAt ?? item?.reviewed_at,
    })),
    progressList: (source.progressList ?? source.progress_list ?? []).map((item) => ({
      ...item,
      progressStage: item?.progressStage ?? item?.progress_stage,
      progressPercent: toNumberOrUndefined(item?.progressPercent ?? item?.progress_percent),
      actionDesc: item?.actionDesc ?? item?.action_desc,
      reportUserName: item?.reportUserName ?? item?.report_user_name,
      reportTime: item?.reportTime ?? item?.report_time,
    })),
    acceptances: (source.acceptances ?? []).map((item) => ({
      ...item,
      acceptanceType: toNumberOrUndefined(item?.acceptanceType ?? item?.acceptance_type),
      acceptanceResult: toNumberOrUndefined(item?.acceptanceResult ?? item?.acceptance_result),
      acceptanceComment: item?.acceptanceComment ?? item?.acceptance_comment,
      acceptedAt: item?.acceptedAt ?? item?.accepted_at,
    })),
    actions: (source.actions ?? []).map((item) => ({
      ...item,
      actionCode: item?.actionCode ?? item?.action_code,
      actionName: item?.actionName ?? item?.action_name,
      fromStatus: toNumberOrUndefined(item?.fromStatus ?? item?.from_status),
      toStatus: toNumberOrUndefined(item?.toStatus ?? item?.to_status),
      actionContent: item?.actionContent ?? item?.action_content,
      operatorName: item?.operatorName ?? item?.operator_name,
      createdAt: item?.createdAt ?? item?.created_at,
    })),
    availableActions: source.availableActions ?? source.available_actions ?? [],
  }
}

function deriveRepairFlowType(order = {}) {
  if (order.flowType) {
    return order.flowType
  }
  const abnormalStage = Number(order.abnormalStage)
  const repairLevel = Number(order.repairLevel || 1)
  const mapping = {
    1: 'design',
    2: 'purchase',
    3: repairLevel === 1 ? 'machining_simple' : 'machining_complex',
    4: 'assembly',
    5: 'trial',
    6: 'process_improvement',
  }
  return mapping[abnormalStage] || 'generic'
}

function repairProcessStepLabel(order = {}) {
  const flowType = deriveRepairFlowType(order)
  return ({
    design: '设计整改',
    purchase: '采购整改',
    machining_simple: '加工整改-简单',
    machining_complex: '加工整改-复杂',
    assembly: '装配整改',
    trial: '试模整改',
    process_improvement: '工艺改善整改',
    generic: '整改处理',
  })[flowType] || '整改处理'
}

function repairReachedStatusSet(actions = [], currentStatus) {
  const reached = new Set(
    (actions || [])
      .map((item) => Number(item?.toStatus))
      .filter((status) => !Number.isNaN(status) && status > 0)
  )
  const normalizedCurrentStatus = Number(currentStatus)
  if (!Number.isNaN(normalizedCurrentStatus) && normalizedCurrentStatus > 0) {
    reached.add(normalizedCurrentStatus)
  }
  return reached
}

function repairFlowStepState(status, currentStatus, actions = []) {
  const normalizedStatus = Number(status)
  const normalizedCurrentStatus = Number(currentStatus)
  const reached = repairReachedStatusSet(actions, currentStatus)
  if (normalizedCurrentStatus === normalizedStatus) {
    return 'current'
  }
  if (reached.has(normalizedStatus)) {
    return 'done'
  }
  return 'pending'
}

function repairFlowEventForStep(stepKey, flowDetail = {}) {
  const reviews = flowDetail?.reviews ?? []
  const acceptances = flowDetail?.acceptances ?? []
  const actions = flowDetail?.actions ?? []
  const approvalReview = reviews.find((item) => item.reviewNode === 'approve' || item.reviewType === 1)
  const acceptanceReview = acceptances.find((item) => item.acceptanceType === 1 || item.acceptanceType === 2)
  const approvalAction = actions.find((item) => item.actionCode === 'approve')
  const acceptanceAction = actions.find((item) => item.actionCode === 'acceptance')

  if (stepKey === 'approve' && (approvalReview?.reviewResult === 3 || approvalAction?.toStatus === 1)) {
    return {
      eventType: 'danger',
      eventLabel: '已驳回',
      eventNote: approvalReview?.reviewComment || approvalAction?.actionContent || '提交审批已驳回，已退回草稿修改',
    }
  }
  if (stepKey === 'acceptance' && (acceptanceReview?.acceptanceResult === 2 || acceptanceAction?.toStatus === 3)) {
    return {
      eventType: 'danger',
      eventLabel: '已驳回',
      eventNote: acceptanceReview?.acceptanceComment || acceptanceAction?.actionContent || '验收已驳回，请补充整改后再次提交',
    }
  }
  return {}
}

function buildRepairFlowSteps(order = {}, flowDetail = {}) {
  const currentStatus = Number(order.status)
  const actions = flowDetail?.actions ?? []
  return [
    { key: 'draft', status: 1, label: '草稿', note: '填写异常信息并发起审批' },
    { key: 'approve', status: 2, label: '待审批', note: '审批通过后进入整改处理' },
    { key: 'process', status: 3, label: repairProcessStepLabel(order), note: '责任人整改并上报进展' },
    { key: 'acceptance', status: 4, label: '待验收', note: '整改完成后提交验收' },
    { key: 'completed', status: 5, label: '已完成', note: '验收通过后完成闭环' },
  ].map((step) => {
    const eventMeta = repairFlowEventForStep(step.key, flowDetail)
    let state = repairFlowStepState(step.status, currentStatus, actions)
    if (step.key === 'acceptance' && eventMeta.eventLabel && order.currentNode !== 'acceptance' && currentStatus !== 5) {
      state = 'pending'
    }
    if (step.key === 'completed' && currentStatus === 5) {
      state = 'done'
    }
    return {
      ...step,
      state,
      ...eventMeta,
    }
  })
}

function repairStatusLabel(value) {
  return repairStatusOptions.find((item) => item.value === Number(value))?.label || '--'
}

function repairStatusTag(value) {
  return ({
    1: 'info',
    2: 'warning',
    3: 'primary',
    4: 'warning',
    5: 'success',
    6: 'danger',
  })[Number(value)] || 'info'
}

function repairCurrentNodeLabel(value) {
  return repairCurrentNodeOptions.find((item) => item.value === value)?.label || value || '--'
}

function repairAbnormalStageLabel(value) {
  return repairAbnormalStageOptions.find((item) => item.value === Number(value))?.label || '--'
}

function formatProgressPercent(value) {
  const next = Number(value)
  return Number.isNaN(next) ? '--' : `${next}%`
}

function revokePreviewUrl() {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl)
    previewObjectUrl = ''
  }
  previewSrc.value = ''
}

function handlePreviewError() {
  revokePreviewUrl()
  loadAttachmentPreviewFallback(previewCurrentAttachment.value)
}

async function loadAttachmentPreviewFallback(item = {}) {
  if (!item) {
    previewLoading.value = false
    ElMessage.error('NC程序单附件预览失败')
    return
  }
  try {
    const workOrderId = Number(route.params.workOrderId || 0)
    const fileName = item.sourceFileName || item.fileName || item.name
    const response = await previewScanWorkOrderNcAttachment(workOrderId, fileName)
    const data = response?.data ?? response ?? {}
    previewSheets.value = Array.isArray(data.sheets) ? data.sheets : []
    previewActiveSheet.value = previewSheets.value[0]?.name || ''
    previewFallbackVisible.value = previewSheets.value.length > 0
    if (!previewFallbackVisible.value) {
      ElMessage.error('NC程序单附件预览失败')
    }
  } catch (error) {
    ElMessage.error('NC程序单附件预览失败')
  } finally {
    previewLoading.value = false
  }
}

function fallbackCellValue(sheet, rowIndex, colIndex) {
  const cell = (sheet?.cells || []).find((item) => item.row === rowIndex && item.col === colIndex)
  return cell?.value || ''
}

function formatDateTime(value) {
  if (!value) {
    return '--'
  }
  const parsedValue = parseDateTimeValue(value)
  return parsedValue ? parseTime(parsedValue) : (parseTime(value) || String(value).replace('T', ' ').replace(/\.\d+.*$/, ''))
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
  const isoText = text.includes('T') ? text : text.replace(' ', 'T')
  const dateValue = new Date(isoText)
  return Number.isNaN(dateValue.getTime()) ? null : dateValue
}

function formatNumber(value) {
  if (value === undefined || value === null || value === '') return '--'
  const next = Number(value)
  if (Number.isNaN(next)) return value
  return Number.isInteger(next) ? String(next) : next.toFixed(3).replace(/\.?0+$/, '')
}
</script>

<style scoped>
.scan-work-order-page {
  min-height: 100vh;
  padding: 12px;
  color: #1f2937;
  background: #f4f6f8;
}

.scan-main {
  max-width: 1180px;
  margin: 0 auto;
}

.scan-header,
.scan-section {
  border: 1px solid #d8dee6;
  background: #fff;
}

.scan-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  padding: 10px 14px 8px;
  margin-bottom: 8px;
}

.scan-kicker {
  color: #64748b;
  font-size: 13px;
}

.scan-header h1 {
  margin: 2px 0;
  color: #111827;
  font-size: 24px;
  line-height: 1.2;
}

.scan-header p {
  margin: 0;
  color: #475569;
}

.scan-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
  padding-top: 2px;
}

.scan-action-row {
  display: flex;
  flex-wrap: nowrap;
  gap: 4px;
  justify-content: flex-end;
  overflow-x: auto;
  max-width: 100%;
}

.scan-section {
  padding: 12px;
  margin-bottom: 12px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.section-title {
  margin-bottom: 10px;
  color: #111827;
  font-size: 16px;
  font-weight: 700;
}

.section-head .section-title {
  margin-bottom: 0;
}

.material-action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: flex-end;
}

:deep(.scan-action-btn.el-button) {
  min-width: 56px;
  height: 28px;
  padding: 0 12px;
  border-radius: 4px;
  border-color: #cfe0ff;
  color: #2d6cdf;
  background: #f7fbff;
}

:deep(.scan-action-btn.el-button:hover),
:deep(.scan-action-btn.el-button:focus) {
  border-color: #a9c7fb;
  color: #1f5dbe;
  background: #edf5ff;
}

:deep(.scan-action-btn--warning.el-button) {
  border-color: #f6dfb8;
  color: #e6a23c;
  background: #fffaf0;
}

:deep(.scan-action-btn--warning.el-button:hover),
:deep(.scan-action-btn--warning.el-button:focus) {
  border-color: #f1cd89;
  color: #d48a10;
  background: #fff5e2;
}

:deep(.scan-action-btn--danger.el-button) {
  border-color: #f1c2c2;
  color: #f56c6c;
  background: #fff7f7;
}

:deep(.scan-action-btn--danger.el-button:hover),
:deep(.scan-action-btn--danger.el-button:focus) {
  border-color: #ec9f9f;
  color: #e74f4f;
  background: #fff0f0;
}

.material-balance-gap {
  margin-left: 10px;
}

.material-action-records {
  margin-top: 12px;
}

.material-action-records__title {
  margin-bottom: 8px;
  color: #334155;
  font-size: 14px;
  font-weight: 600;
}

.action-radio-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.action-radio-grid :deep(.el-radio-button__inner) {
  border-left: 1px solid var(--el-border-color);
  border-radius: 4px;
}

.table-scroll {
  width: 100%;
  overflow-x: auto;
}

.basic-descriptions :deep(.el-descriptions__label) {
  width: 96px;
  text-align: center;
}

.basic-descriptions :deep(.el-descriptions__content) {
  text-align: center;
}

.schedule-record-table {
  margin-top: 10px;
}

.excel-preview {
  height: 72vh;
}

.excel-preview__viewer {
  height: 100%;
}

.scan-preview-fallback {
  height: 100%;
  overflow: hidden;
}

.fallback-table-wrap {
  width: 100%;
  overflow: auto;
}

.fallback-table {
  width: max-content;
  min-width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}

.fallback-table th,
.fallback-table td {
  min-width: 72px;
  padding: 4px 6px;
  border: 1px solid #e5e7eb;
  white-space: nowrap;
  text-align: center;
}

.fallback-table th {
  position: sticky;
  left: 0;
  background: #f8fafc;
  z-index: 1;
}

.repair-flow-drawer__body {
  min-height: 240px;
}

.repair-summary {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  padding: 12px;
  margin-bottom: 12px;
  border: 1px solid #d8dee6;
  background: #f8fafc;
}

.repair-summary__no {
  color: #111827;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.3;
}

.repair-summary__meta {
  margin-top: 4px;
  color: #64748b;
  font-size: 13px;
  line-height: 1.4;
}

.repair-detail-descriptions {
  margin-bottom: 14px;
}

.repair-detail-descriptions :deep(.el-descriptions__label) {
  width: 92px;
}

.repair-drawer-title {
  margin: 14px 0 10px;
  color: #111827;
  font-size: 15px;
  font-weight: 700;
}

.repair-step-list {
  border: 1px solid #e5e7eb;
  background: #fff;
}

.repair-step {
  display: grid;
  grid-template-columns: 38px 1fr;
  min-height: 72px;
}

.repair-step__rail {
  position: relative;
  display: flex;
  justify-content: center;
  padding-top: 16px;
}

.repair-step__dot {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 1px solid #cbd5e1;
  color: #64748b;
  background: #fff;
  font-size: 12px;
}

.repair-step__line {
  position: absolute;
  top: 38px;
  bottom: 0;
  width: 1px;
  background: #e5e7eb;
}

.repair-step__content {
  padding: 12px 12px 12px 0;
  border-bottom: 1px solid #edf2f7;
}

.repair-step:last-child .repair-step__content {
  border-bottom: 0;
}

.repair-step__head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: center;
  color: #111827;
  font-size: 14px;
  font-weight: 700;
}

.repair-step__note {
  margin-top: 6px;
  color: #64748b;
  font-size: 13px;
  line-height: 1.5;
}

.repair-step__event {
  margin-top: 8px;
}

.repair-step.is-done .repair-step__dot {
  border-color: #67c23a;
  color: #fff;
  background: #67c23a;
}

.repair-step.is-current {
  background: #f5f9ff;
}

.repair-step.is-current .repair-step__dot {
  border-color: #409eff;
  color: #fff;
  background: #409eff;
}

.repair-progress-card {
  padding: 12px;
  border: 1px solid #d8dee6;
  background: #fff;
}

.repair-progress-card__head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: center;
  color: #111827;
  font-weight: 700;
}

.repair-progress-card__body {
  margin-top: 8px;
  color: #334155;
  line-height: 1.5;
}

.repair-progress-card__meta,
.repair-action-operator {
  margin-top: 6px;
  color: #64748b;
  font-size: 12px;
}

.repair-action-timeline {
  padding-left: 2px;
}

.repair-action-title {
  color: #111827;
  font-weight: 700;
}

.repair-action-content {
  margin-top: 4px;
  color: #334155;
  line-height: 1.5;
}

@media (max-width: 768px) {
  .scan-header {
    flex-direction: column;
  }

  .scan-actions {
    align-items: stretch;
    width: 100%;
  }

  .scan-action-row {
    display: flex;
    width: 100%;
    justify-content: flex-start;
    flex-wrap: wrap;
    overflow-x: visible;
  }

  .scan-action-row :deep(.el-button-group) {
    display: flex;
    flex: 1;
  }

  .scan-action-row :deep(.el-button) {
    flex: 1;
  }

  .material-action-buttons {
    justify-content: flex-start;
    width: 100%;
  }

  :deep(.repair-flow-drawer.el-drawer) {
    width: 92vw !important;
  }
}
</style>
