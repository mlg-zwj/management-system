<template>
  <div class="scan-work-order-page" v-loading="loading">
    <main v-if="loaded" class="scan-main">
      <section class="scan-header">
        <div>
          <div class="scan-kicker">生产流转工作台</div>
          <h1>{{ workOrder.orderNo || '生产流转单' }}</h1>
          <p>{{ workOrder.moldNo || '--' }} / {{ workOrder.partNo || '--' }} / {{ workOrder.partName || '--' }}</p>
        </div>
        <div class="scan-actions">
          <el-tag effect="dark" :type="statusTag">{{ workOrder.statusLabel || '--' }}</el-tag>
          <div class="scan-action-row">
            <el-button size="small" type="primary" @click="runPrimaryAction">{{ primaryActionLabel }}</el-button>
            <el-button size="small" class="scan-action-btn scan-action-btn--blue" @click="openProcedureWorkReport">工序报工</el-button>
            <el-button size="small" class="scan-action-btn scan-action-btn--warning" @click="openAbnormalActionDialog">异常处理</el-button>
          </div>
        </div>
      </section>

      <section v-if="workOrderAlertText" class="scan-alert-section" :class="workOrderAlertClass">
        <div>{{ workOrderAlertText }}</div>
        <el-button v-if="hasLinkedRepairOrder" link type="primary" @click="openRepairFlowDrawer">查看整修进度</el-button>
      </section>

      <section class="scan-overview">
        <div class="overview-item">
          <span>计划</span>
          <strong>{{ formatNumber(workOrder.planQuantity) }}</strong>
        </div>
        <div class="overview-item">
          <span>完成</span>
          <strong>{{ formatNumber(workOrder.completedQuantity) }}</strong>
        </div>
        <div class="overview-item">
          <span>合格</span>
          <strong>{{ formatNumber(workOrder.qualifiedQuantity) }}</strong>
        </div>
        <div class="overview-item">
          <span>待完成</span>
          <strong>{{ formatNumber(remainingWorkOrderQuantity) }}</strong>
        </div>
        <div class="overview-item">
          <span>要求完成</span>
          <strong>{{ formatDateTime(workOrder.requiredEndTime) }}</strong>
        </div>
      </section>

      <el-tabs v-model="scanActiveTab" class="scan-tabs">
        <el-tab-pane label="现场执行" name="execute">
          <section class="scan-section">
            <div class="section-head">
              <div class="section-title">工序流转</div>
              <el-button size="small" type="primary" @click="openProcedureWorkReport">工序报工</el-button>
            </div>
            <div v-if="operationGroups.length" class="operation-route-flow">
              <button
                v-for="(group, index) in operationGroups"
                :key="group.key"
                type="button"
                class="operation-route-node"
                :class="{ active: activeOperationGroupKey === group.key }"
                @click="selectOperationGroup(group.key)"
              >
                <span class="operation-route-node__index">{{ index + 1 }}</span>
                <span class="operation-route-node__name">{{ group.name }}</span>
                <small>{{ group.rows.length }} 面</small>
              </button>
            </div>
            <div v-if="activeOperationGroup" class="operation-group-summary">
              <div>
                <span>工序编号</span>
                <strong>{{ activeOperationGroup.operationNo || '--' }}</strong>
              </div>
              <div>
                <span>总计划工时</span>
                <strong>{{ formatNumber(activeOperationGroup.planHours) }}</strong>
              </div>
              <div>
                <span>已完成面别</span>
                <strong>{{ activeOperationGroup.completedCount }} / {{ activeOperationGroup.rows.length }}</strong>
              </div>
              <div>
                <span>机代码</span>
                <strong>{{ activeOperationGroup.programStatus || '--' }}</strong>
              </div>
            </div>
            <el-table v-if="activeOperationRows.length" :data="activeOperationRows" size="small" border class="operation-task-table">
              <el-table-column label="面别" min-width="90" align="center">
                <template #default="scope">{{ scope.row.faceName || scope.row.faceCode || '无面别' }}</template>
              </el-table-column>
              <el-table-column label="计划工时" width="100" align="center">
                <template #default="scope">{{ formatNumber(scope.row.planHours) }}</template>
              </el-table-column>
              <el-table-column label="预留工时" width="100" align="center">
                <template #default="scope">{{ formatNumber(scope.row.reserveHours) }}</template>
              </el-table-column>
              <el-table-column label="设备" min-width="120" align="center">
                <template #default="scope">{{ scope.row.record?.equipmentName || '--' }}</template>
              </el-table-column>
              <el-table-column label="人员" min-width="110" align="center">
                <template #default="scope">{{ scope.row.record?.operatorName || '--' }}</template>
              </el-table-column>
              <el-table-column label="完成" width="90" align="center">
                <template #default="scope">{{ formatNumber(scope.row.record?.actualQuantity) }}</template>
              </el-table-column>
              <el-table-column label="合格" width="90" align="center">
                <template #default="scope">{{ formatNumber(scope.row.record?.qualifiedQuantity) }}</template>
              </el-table-column>
              <el-table-column label="状态" width="96" align="center">
                <template #default="scope">
                  <el-tag size="small" :type="operationStatusTag(scope.row)">{{ operationStatusLabel(scope.row) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="机代码" min-width="110" align="center">
                <template #default="scope">{{ scope.row.programStatus || '--' }}</template>
              </el-table-column>
              <el-table-column label="备注" min-width="160" show-overflow-tooltip>
                <template #default="scope">{{ scope.row.workContent || '--' }}</template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="当前工单暂无工序流转数据" :image-size="72" />
          </section>

          <section class="scan-section">
            <div class="section-title">工单确认</div>
            <el-descriptions :column="3" border size="small" class="basic-descriptions">
              <el-descriptions-item label="工单号">{{ workOrder.orderNo || '--' }}</el-descriptions-item>
              <el-descriptions-item label="项目号">{{ workOrder.projectNo || '--' }}</el-descriptions-item>
              <el-descriptions-item label="排产状态">{{ workOrder.scheduleStatusLabel || '--' }}</el-descriptions-item>
              <el-descriptions-item label="模具名称">{{ workOrder.moldName || workOrder.moldNo || '--' }}</el-descriptions-item>
              <el-descriptions-item label="零件名称">{{ workOrder.partName || workOrder.partNo || '--' }}</el-descriptions-item>
              <el-descriptions-item label="工艺路线">{{ workOrder.processName || '--' }}</el-descriptions-item>
              <el-descriptions-item label="计划工时">{{ formatNumber(workOrder.planHours) }}</el-descriptions-item>
              <el-descriptions-item label="预留工时">{{ formatNumber(workOrder.reserveHours) }}</el-descriptions-item>
              <el-descriptions-item label="更新时间">{{ formatDateTime(scanData.refreshedAt) }}</el-descriptions-item>
            </el-descriptions>
          </section>
        </el-tab-pane>

        <el-tab-pane label="物料确认" name="material">
          <section class="scan-section">
            <div class="section-head">
              <div class="section-title">物料确认</div>
              <div class="material-action-buttons">
                <el-button size="small" :disabled="!canMaterialAction" @click="openMaterialActionDialog('issue')">领料</el-button>
                <el-button size="small" :disabled="!canMaterialAction" @click="openMaterialActionDialog('return')">退料</el-button>
                <el-button size="small" :disabled="!canMaterialAction" @click="openMaterialActionDialog('supplement')">补料</el-button>
                <el-button size="small" :disabled="!canMaterialAction" @click="openMaterialActionDialog('loss')">损耗</el-button>
              </div>
            </div>
            <div class="material-summary">
              <div><span>需求</span><strong>{{ formatNumber(materialSummary.required) }}</strong></div>
              <div><span>预占</span><strong>{{ formatNumber(materialSummary.reserved) }}</strong></div>
              <div><span>已领</span><strong>{{ formatNumber(materialSummary.issued) }}</strong></div>
              <div><span>可退</span><strong>{{ formatNumber(materialSummary.returnable) }}</strong></div>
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
                <el-table-column label="领料时间" min-width="132" align="center">
                  <template #default="scope">{{ formatDateTime(scope.row.issuedAt) }}</template>
                </el-table-column>
                <el-table-column label="可领/可退" min-width="120" align="center">
                  <template #default="scope">{{ formatNumber(scope.row.issueCapacity) }} / {{ formatNumber(scope.row.issuedBalance) }}</template>
                </el-table-column>
              </el-table>
            </div>
          </section>
        </el-tab-pane>

        <el-tab-pane label="工艺与NC" name="tech">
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
        </el-tab-pane>

        <el-tab-pane label="记录异常" name="record">
          <section class="scan-section">
            <div class="section-title">现场报工记录</div>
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
                <el-table-column label="完成/合格" width="110" align="center">
                  <template #default="scope">{{ formatNumber(scope.row.actualQuantity) }} / {{ formatNumber(scope.row.qualifiedQuantity) }}</template>
                </el-table-column>
                <el-table-column label="备注" prop="scheduleRemark" min-width="140" align="center" />
              </el-table>
            </div>
            <el-empty v-else description="暂无现场报工记录" :image-size="72" />
          </section>

          <section class="scan-section">
            <div class="section-title">异常/重排/整修记录</div>
            <el-table v-if="exceptionRecordRows.length" :data="exceptionRecordRows" size="small" border>
              <el-table-column label="发生时间" min-width="132" align="center">
                <template #default="scope">{{ formatDateTime(scope.row.eventTime) }}</template>
              </el-table-column>
              <el-table-column label="类型" prop="eventTypeLabel" width="96" align="center" />
              <el-table-column label="单号/对象" prop="businessNo" min-width="130" align="center" />
              <el-table-column label="状态" prop="statusLabel" width="96" align="center" />
              <el-table-column label="说明" prop="description" min-width="180" show-overflow-tooltip />
              <el-table-column label="处理时间" min-width="132" align="center">
                <template #default="scope">{{ formatDateTime(scope.row.handledAt) }}</template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="暂无异常/重排/整修记录" :image-size="72" />
          </section>
        </el-tab-pane>
      </el-tabs>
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
        <el-form-item label="质检结果" prop="qualityResult" v-if="procedureForm.action === 'quality'">
          <el-radio-group v-model="procedureForm.qualityResult" @change="handleProcedureQualityResultChange">
            <el-radio-button label="pass">合格</el-radio-button>
            <el-radio-button label="fail">不合格</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="procedureForm.action === 'quality' && procedureForm.qualityResult === 'pass'">
          <el-input-number v-model="procedureForm.qualifiedQuantity" :min="0" :max="procedureForm.planQuantity || selectedProcedure.quantityCompleted || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="处置" prop="qualityDisposition" v-if="procedureForm.action === 'quality' && procedureForm.qualityResult === 'fail'">
          <el-radio-group v-model="procedureForm.qualityDisposition">
            <el-radio-button label="scrap">零件报废</el-radio-button>
            <el-radio-button label="rework">零件返修</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="报废数量" prop="scrapQuantity" v-if="procedureForm.action === 'quality' && procedureForm.qualityResult === 'fail' && procedureForm.qualityDisposition === 'scrap'">
          <el-input-number v-model="procedureForm.scrapQuantity" :min="0" :max="procedureForm.planQuantity || selectedProcedure.quantityCompleted || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="返修数量" prop="reworkQuantity" v-if="procedureForm.action === 'quality' && procedureForm.qualityResult === 'fail' && procedureForm.qualityDisposition === 'rework'">
          <el-input-number v-model="procedureForm.reworkQuantity" :min="0" :max="procedureForm.planQuantity || selectedProcedure.quantityCompleted || 0" :precision="0" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="原因" prop="qualityReason" v-if="procedureForm.action === 'quality' && procedureForm.qualityResult === 'fail'">
          <el-input v-model="procedureForm.qualityReason" type="textarea" :rows="3" maxlength="500" show-word-limit />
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
          <el-tabs v-model="previewActiveSheet" class="scan-preview-fallback__tabs">
            <el-tab-pane v-for="sheet in previewSheets" :key="sheet.name" :name="sheet.name" :label="sheet.name">
              <div class="scan-preview-sheet">
                <div class="scan-preview-sheet__meta">
                  <span>{{ sheet.maxRow }} 行</span>
                  <span>{{ sheet.maxColumn }} 列</span>
                </div>
                <div class="scan-preview-grid-wrap">
                  <div class="scan-preview-grid" :style="getPreviewGridStyle(sheet)">
                    <div
                      v-for="cell in getPreviewRenderedCells(sheet)"
                      :key="cell.key"
                      class="scan-preview-grid__cell"
                      :class="cell.className"
                      :style="cell.style"
                    >
                      <template v-if="cell.type === 'index'">{{ cell.label }}</template>
                      <template v-else-if="cell.type === 'text'">{{ cell.text }}</template>
                      <img v-else-if="cell.type === 'image'" :src="cell.src" :alt="cell.alt" class="scan-preview-grid__image" />
                    </div>
                  </div>
                </div>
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

          <div v-if="repairAvailableActionCount > 0" class="repair-action-bar">
            <el-button
              v-if="canDoRepairAction('submit')"
              type="primary"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleSubmitRepairAction"
            >
              提交审批
            </el-button>
            <el-button
              v-if="canDoRepairAction('approve')"
              type="success"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleApproveRepairAction(true)"
            >
              审批通过
            </el-button>
            <el-button
              v-if="canDoRepairAction('approve')"
              type="warning"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleApproveRepairAction(false)"
            >
              审批驳回
            </el-button>
            <el-button
              v-if="canDoRepairAction('progress')"
              type="primary"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleAddRepairProgress"
            >
              上报进展
            </el-button>
            <el-button
              v-if="canDoRepairAction('submitAcceptance')"
              type="primary"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleSubmitRepairAcceptanceAction"
            >
              提交验收
            </el-button>
            <el-button
              v-if="canDoRepairAction('acceptanceReview')"
              type="success"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleReviewRepairAcceptanceAction(true)"
            >
              验收通过
            </el-button>
            <el-button
              v-if="canDoRepairAction('acceptanceReview')"
              type="warning"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleReviewRepairAcceptanceAction(false)"
            >
              验收退回
            </el-button>
            <el-button
              v-if="canDoRepairAction('close')"
              type="danger"
              size="small"
              :loading="repairActionSubmitting"
              @click="handleCloseRepairAction"
            >
              关闭整修单
            </el-button>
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

          <div class="repair-drawer-title">流转记录</div>
          <el-timeline v-if="repairActionRows.length" class="repair-action-timeline">
            <el-timeline-item
              v-for="item in repairActionRows"
              :key="item.id || `${item.actionCode}-${item.createdAt}`"
              :timestamp="formatDateTime(item.createdAt)"
              placement="top"
            >
              <div class="repair-action-title">{{ item.actionName || item.actionCode || '流程动作' }}</div>
              <div class="repair-action-content">{{ item.displayContent || '--' }}</div>
              <div v-if="item.attachments && item.attachments.length" class="repair-action-attachments">
                <span>附件：</span>
                <el-button type="primary" link @click="viewRepairAttachments(item.attachments)">查看</el-button>
              </div>
              <div class="repair-action-operator">{{ item.operatorName || '--' }}</div>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-else description="暂无流转记录" :image-size="56" />
        </template>
      </div>
    </el-drawer>

    <el-dialog v-model="repairProgressDialogOpen" title="上报整修进展" width="520px" append-to-body>
      <el-form :model="repairProgressForm" label-width="92px">
        <el-form-item label="进展描述" required>
          <el-input
            v-model="repairProgressForm.actionDesc"
            type="textarea"
            :rows="4"
            placeholder="请输入本次整改处理情况"
          />
        </el-form-item>
        <el-form-item label="完成进度">
          <el-input-number v-model="repairProgressForm.progressPercent" :min="0" :max="100" :step="5" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="repairProgressDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="repairActionSubmitting" @click="submitRepairProgress">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="repairAttachmentListOpen" title="附件列表" width="600px" append-to-body>
      <el-table :data="repairAttachmentList" border size="small">
        <el-table-column label="序号" type="index" width="60" align="center" />
        <el-table-column label="文件名" prop="name" min-width="220" show-overflow-tooltip />
        <el-table-column label="操作" width="160" align="center">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="previewRepairActionAttachment(row)">预览</el-button>
            <el-button type="success" size="small" link @click="downloadRepairActionAttachment(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog
      v-model="repairAttachmentPreviewOpen"
      :title="repairAttachmentPreviewTitle"
      width="80%"
      append-to-body
      @closed="resetRepairAttachmentPreview"
    >
      <div v-loading="repairAttachmentPreviewLoading" class="repair-attachment-preview">
        <template v-if="repairAttachmentPreviewType === 'excel'">
          <el-tabs v-model="repairAttachmentPreviewActiveSheet">
            <el-tab-pane
              v-for="(sheet, sheetName) in repairAttachmentPreviewSheets"
              :key="sheetName"
              :label="`${sheetName} (${sheet.total || 0})`"
              :name="sheetName"
            >
              <el-alert
                v-if="sheet.truncated"
                title="当前仅预览前 200 行数据"
                type="info"
                :closable="false"
                class="mb12"
              />
              <el-table :data="sheet.data || []" border max-height="460">
                <el-table-column
                  v-for="column in sheet.columns || []"
                  :key="column"
                  :prop="column"
                  :label="column"
                  min-width="160"
                  show-overflow-tooltip
                />
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </template>
        <template v-else-if="repairAttachmentPreviewType === 'text'">
          <el-alert
            v-if="repairAttachmentPreviewTruncated"
            title="当前仅预览前 20000 个字符"
            type="info"
            :closable="false"
            class="mb12"
          />
          <el-input v-model="repairAttachmentPreviewText" type="textarea" :rows="22" readonly />
        </template>
        <template v-else-if="repairAttachmentPreviewType === 'image'">
          <div class="repair-attachment-preview__image">
            <img :src="repairAttachmentPreviewUrl" :alt="repairAttachmentPreviewTitle" />
          </div>
        </template>
        <template v-else-if="repairAttachmentPreviewType === 'pdf'">
          <iframe :src="repairAttachmentPreviewUrl" class="repair-attachment-preview__pdf"></iframe>
        </template>
        <template v-else>
          <el-empty description="当前附件类型暂不支持站内预览" />
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, h, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'
import { parseTime } from '@/utils/ruoyi'
import { getToken } from '@/utils/auth'
import {
  archiveWorkOrder,
  createRepairFromWorkOrder,
  getScanWorkOrderRepairFlow,
  getScanWorkOrderDetail,
  listScanFinishedWarehouses,
  previewScanWorkOrderNcAttachment,
  submitRescheduleRequest,
  submitWorkOrderMaterialAction
} from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'
import {
  listDashboardOrders,
  runDashboardOrderAction
} from '@/api/production/procedureWorkReport'
import {
  addRepairProgress,
  approveRepair,
  closeRepair,
  previewRepairAttachment,
  submitRepair,
  submitRepairAcceptance,
  reviewRepairAcceptance
} from '@/api/system/repair'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const loaded = ref(false)
const scanData = ref({})
const scanActiveTab = ref('execute')
const activeOperationGroupKey = ref('')
const manualOperationGroupSelected = ref(false)
const reportOpen = ref(false)
const reportSubmitting = ref(false)
const reportRef = ref(null)
const finishedWarehouseOptions = ref([])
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

function showVirtualSyncMessages(data) {
  const syncMessages = Array.isArray(data?.syncMessages) ? data.syncMessages : []
  syncMessages.filter(Boolean).forEach((item) => {
    ElMessage.success(item)
  })
}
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
const repairActionSubmitting = ref(false)
const repairProgressDialogOpen = ref(false)
const repairProgressForm = reactive({
  actionDesc: '',
  progressPercent: 50,
})
const repairAttachmentListOpen = ref(false)
const repairAttachmentList = ref([])
const repairAttachmentPreviewOpen = ref(false)
const repairAttachmentPreviewLoading = ref(false)
const repairAttachmentPreviewTitle = ref('附件预览')
const repairAttachmentPreviewType = ref('')
const repairAttachmentPreviewSheets = ref({})
const repairAttachmentPreviewActiveSheet = ref('')
const repairAttachmentPreviewText = ref('')
const repairAttachmentPreviewUrl = ref('')
const repairAttachmentPreviewTruncated = ref(false)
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
  finishedInventoryWarehouseId: undefined,
  finishedInventoryQuantity: 0,
  workHours: undefined,
  remark: '',
})

const reportRules = {
  reportType: [{ required: true, message: '执行类型不能为空', trigger: 'change' }],
  reportQuantity: [{ validator: validateReportQuantity, trigger: ['blur', 'change'] }],
  qualifiedQuantity: [{ validator: validateQualityQuantity, trigger: ['blur', 'change'] }],
  unqualifiedQuantity: [{ validator: validateQualityQuantity, trigger: ['blur', 'change'] }],
  finishedInventoryWarehouseId: [{ validator: validateFinishedInventoryWarehouse, trigger: ['change', 'blur'] }],
  finishedInventoryQuantity: [{ validator: validateFinishedInventoryQuantity, trigger: ['blur', 'change'] }],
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
  qualityResult: 'pass',
  qualityDisposition: '',
  qualityReason: '',
  remark: '',
})

const procedureRules = {
  reference: [{ required: true, message: '请选择工序', trigger: 'change' }],
  processName: [{ required: true, message: '请选择工序', trigger: 'change' }],
  action: [{ required: true, message: '请选择执行类型', trigger: 'change' }],
  actualQuantity: [{ validator: validateProcedureQuantity, trigger: ['blur', 'change'] }],
  qualifiedQuantity: [
    { validator: validateProcedureResultQuantity, trigger: ['blur', 'change'] },
    { validator: validateProcedureQualityQuantity, trigger: ['blur', 'change'] },
  ],
  reworkQuantity: [
    { validator: validateProcedureResultQuantity, trigger: ['blur', 'change'] },
    { validator: validateProcedureQualityQuantity, trigger: ['blur', 'change'] },
  ],
  scrapQuantity: [
    { validator: validateProcedureResultQuantity, trigger: ['blur', 'change'] },
    { validator: validateProcedureQualityQuantity, trigger: ['blur', 'change'] },
  ],
  qualityResult: [{ required: true, message: '请选择质检结果', trigger: 'change' }],
  qualityDisposition: [{ validator: validateProcedureQualityDisposition, trigger: 'change' }],
}

const procedureActionOptions = [
  { label: '开始', value: 'start' },
  { label: '派回', value: 'sendback' },
  { label: '完成', value: 'complete' },
  { label: '质检', value: 'quality' },
  { label: '取消', value: 'cancel' },
  { label: '暂停', value: 'pause' },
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
const exceptionRecordRows = computed(() => Array.isArray(scanData.value.exceptionRecordRows) ? scanData.value.exceptionRecordRows : [])
const linkedRepairOrderId = computed(() => toNumberOrUndefined(workOrder.value.repairOrderId ?? workOrder.value.repair_order_id))
const linkedRepairOrderNo = computed(() => workOrder.value.repairOrderNo || workOrder.value.repair_order_no || '--')
const hasLinkedRepairOrder = computed(() => Boolean(linkedRepairOrderId.value))
const repairOrder = computed(() => repairFlowDetail.value.repairOrder || {})
const repairFlowSteps = computed(() => buildRepairFlowSteps(repairOrder.value, repairFlowDetail.value))
const repairActionRows = computed(() => {
  const repairOrderAttachments = parseRepairAttachmentList(repairOrder.value?.evidenceFiles)
  return [...(repairFlowDetail.value.actions || [])].map((item) => {
    const parsedAction = extractRepairAttachmentsFromContent(item.actionContent || '', repairOrderAttachments)
    let attachments = parsedAction.attachments.length
      ? parsedAction.attachments
      : parseRepairAttachmentList(item.attachments)
    if (!attachments.length && ['create', 'edit_base'].includes(item.actionCode)) {
      attachments = repairOrderAttachments
    }
    return {
      ...item,
      displayContent: parsedAction.content,
      attachments,
    }
  }).sort((a, b) => {
    return String(b.createdAt || '').localeCompare(String(a.createdAt || ''))
  })
})
const latestRepairProgress = computed(() => {
  const rows = [...(repairFlowDetail.value.progressList || [])].sort((a, b) => {
    return String(b.reportTime || '').localeCompare(String(a.reportTime || ''))
  })
  return rows[0] || null
})
const repairAvailableActionCount = computed(() => {
  return [
    'submit',
    'approve',
    'progress',
    'submitAcceptance',
    'acceptanceReview',
    'close',
  ].filter((action) => canDoRepairAction(action)).length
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
const remainingWorkOrderQuantity = computed(() => {
  return Math.max(Number(workOrder.value.planQuantity || 0) - Number(workOrder.value.completedQuantity || 0), 0)
})
const primaryActionLabel = computed(() => {
  const status = Number(workOrder.value.status)
  if (status === 0) return '工单开工'
  if (status === 1) return remainingWorkOrderQuantity.value > 0 ? '工单完工' : '工序报工'
  if (status === 5) return '质检'
  if (canArchive.value) return '归档'
  if (hasLinkedRepairOrder.value) return '整修进度'
  return '工单报工'
})
const materialSummary = computed(() => {
  return materialRows.value.reduce((result, item) => {
    result.required += Number(item.requiredQuantity || 0)
    result.reserved += Number(item.reservedQuantity || 0)
    result.issued += Number(item.issuedQuantity || 0)
    result.returnable += Number(item.issuedBalance || 0)
    return result
  }, { required: 0, reserved: 0, issued: 0, returnable: 0 })
})
const workOrderAlertText = computed(() => {
  const rescheduleStatus = Number(workOrder.value.rescheduleRequestStatus || 0)
  if (rescheduleStatus === 1) return '当前工单已申请重排，等待排产处理。'
  if (rescheduleStatus === 2) return '当前工单重排申请已处理，请以最新排产结果执行。'
  if (hasLinkedRepairOrder.value) return `当前工单关联整修单：${linkedRepairOrderNo.value}`
  if (Number(workOrder.value.abnormalStatus || 0) > 0) return '当前工单存在异常状态，请先确认处理要求。'
  return ''
})
const workOrderAlertClass = computed(() => {
  if (Number(workOrder.value.rescheduleRequestStatus || 0) === 1) return 'is-warning'
  if (hasLinkedRepairOrder.value || Number(workOrder.value.abnormalStatus || 0) > 0) return 'is-danger'
  return 'is-info'
})
const operationRecordMap = computed(() => {
  const map = new Map()
  scheduleRecordRows.value.forEach((item) => {
    operationRecordKeys(item).forEach((key) => {
      if (key) {
        map.set(key, item)
      }
    })
  })
  return map
})
const operationExecutionRows = computed(() => {
  return operationRows.value.map((item, index) => {
    const record = operationRouteKeys(item).map((key) => operationRecordMap.value.get(key)).find(Boolean) || null
    return {
      ...item,
      __key: item.index || `${item.operationNo || item.operationName || 'operation'}-${item.faceName || item.faceCode || index}`,
      record,
    }
  })
})
const operationGroups = computed(() => {
  const groupMap = new Map()
  operationExecutionRows.value.forEach((row) => {
    const key = String(row.operationNo || row.operationName || '未命名工序').trim()
    if (!groupMap.has(key)) {
      groupMap.set(key, {
        key,
        name: row.operationName || row.operationNo || '未命名工序',
        operationNo: row.operationNo || '',
        rows: [],
        planHours: 0,
        completedCount: 0,
        programStatus: row.programStatus || '',
      })
    }
    const group = groupMap.get(key)
    group.rows.push(row)
    group.planHours += Number(row.planHours || 0)
    if (operationStatusLabel(row) === '已完成') {
      group.completedCount += 1
    }
    if (!group.programStatus && row.programStatus) {
      group.programStatus = row.programStatus
    }
  })
  return Array.from(groupMap.values())
})
const activeOperationGroup = computed(() => {
  return operationGroups.value.find((group) => group.key === activeOperationGroupKey.value) || operationGroups.value[0] || null
})
const activeOperationRows = computed(() => activeOperationGroup.value?.rows || [])

function isOperationRowCompleted(row = {}) {
  return operationStatusLabel(row) === '已完成'
}

function preferredOperationGroup(groups = operationGroups.value) {
  if (!groups.length) {
    return null
  }
  return groups.find((group) => group.rows.some((row) => !isOperationRowCompleted(row))) || groups[groups.length - 1]
}

function selectOperationGroup(groupKey) {
  activeOperationGroupKey.value = groupKey
  manualOperationGroupSelected.value = true
}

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
watch(operationGroups, (groups) => {
  if (!groups.length) {
    activeOperationGroupKey.value = ''
    manualOperationGroupSelected.value = false
    return
  }
  if (!groups.some((group) => group.key === activeOperationGroupKey.value)) {
    manualOperationGroupSelected.value = false
  }
  if (!manualOperationGroupSelected.value) {
    activeOperationGroupKey.value = preferredOperationGroup(groups)?.key || groups[0].key
  }
}, { immediate: true })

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
    manualOperationGroupSelected.value = false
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

function runPrimaryAction() {
  if (hasLinkedRepairOrder.value && ![0, 1, 3, 5].includes(Number(workOrder.value.status))) {
    openRepairFlowDrawer()
    return
  }
  openWorkOrderActionDialog()
}

function operationKeyText(value) {
  return String(value ?? '').trim()
}

function operationFaceText(row = {}) {
  const text = operationKeyText(row.faceDetail || row.faceName || row.faceCode).replace(/\s+/g, '')
  if (/^[A-Za-z]$/.test(text)) {
    return `${text.toUpperCase()}面`
  }
  return text
}

function operationFaceKeys(row = {}) {
  const face = operationFaceText(row)
  if (!face) return []
  return [
    row.operationName,
    row.operationNo,
  ].map(operationKeyText)
    .filter(Boolean)
    .map((operation) => `${operation}-${face}`)
}

function operationFallbackKeys(row = {}) {
  return [
    row.operationDisplayName,
    row.operationName,
    row.operationNo,
    row.index,
  ].map(operationKeyText).filter(Boolean)
}

function operationRecordKeys(row = {}) {
  const faceKeys = operationFaceKeys(row)
  return faceKeys.length ? faceKeys : operationFallbackKeys(row)
}

function operationRouteKeys(row = {}) {
  return [
    ...operationFaceKeys(row),
    ...operationFallbackKeys(row),
  ].filter(Boolean)
}

function operationStatusLabel(row = {}) {
  const explicitStatusLabel = String(row.record?.statusLabel || row.record?.status_label || '').trim()
  if (explicitStatusLabel) return explicitStatusLabel
  const explicitStatus = String(row.record?.status || row.record?.operationStatus || row.record?.operation_status || '').trim().toLowerCase()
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
  if (explicitStatusMap[explicitStatus]) return explicitStatusMap[explicitStatus]
  const reportType = String(row.record?.reportType || row.record?.reportTypeLabel || '').toLowerCase()
  if (reportType === 'quality') return '已完成'
  if (String(row.record?.reportTypeLabel || '').includes('完成') || reportType === 'complete') return '待质检'
  if (row.record?.reportTime || Number(row.record?.actualQuantity || 0) > 0 || row.record?.operatorName) return '进行中'
  return '未开始'
}

function operationStatusTag(row = {}) {
  const label = operationStatusLabel(row)
  if (label === '已完成') return 'success'
  if (label === '待质检') return 'warning'
  if (label === '进行中') return 'warning'
  return 'info'
}

async function refreshRepairFlowDetail() {
  const workOrderId = Number(route.params.workOrderId || workOrder.value.id || 0)
  const repairOrderId = Number(repairOrder.value.id || linkedRepairOrderId.value || 0)
  if (!workOrderId || !repairOrderId) {
    return
  }
  const response = await getScanWorkOrderRepairFlow(workOrderId, repairOrderId)
  repairFlowDetail.value = normalizeRepairFlow(dataOf(response))
}

function canDoRepairAction(action) {
  const status = normalizeRepairStatus(repairOrder.value?.status)
  const availableActions = repairFlowDetail.value.availableActions || []
  const actionAliases = {
    submit: ['submit'],
    approve: ['approve'],
    progress: ['progress'],
    submitAcceptance: ['submitAcceptance', 'submit_acceptance'],
    acceptanceReview: ['acceptanceReview', 'acceptance'],
    close: ['close'],
  }
  const aliases = actionAliases[action] || [action]
  if (availableActions.length) {
    return Boolean(repairOrder.value?.id) && aliases.some((item) => availableActions.includes(item))
  }
  switch (action) {
    case 'submit':
      return status === 1
    case 'approve':
      return status === 2
    case 'progress':
      return status === 3
    case 'submitAcceptance':
      return status === 3
    case 'acceptanceReview':
      return status === 4
    case 'close':
      return Boolean(repairOrder.value?.id) && ![5, 6].includes(status || 0)
    default:
      return false
  }
}

async function askRepairInput(titleText, inputLabel, inputValue = '') {
  const inputRequired = ['关闭整修单', '关闭原因', '请输入关闭原因'].includes(titleText)
    || ['关闭整修单', '关闭原因', '请输入关闭原因'].includes(inputLabel)
  const promptMessage = inputRequired
    ? h('span', [
        h('span', { style: { color: 'var(--el-color-danger)', marginRight: '4px' } }, '*'),
        h('span', '关闭原因'),
      ])
    : inputLabel
  const promptOptions = inputRequired
    ? {
        inputPattern: /\S+/,
        inputErrorMessage: '关闭原因为必填项',
      }
    : {}
  try {
    const { value } = await ElMessageBox.prompt(promptMessage, titleText, {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputType: 'textarea',
      inputValue,
      ...promptOptions,
    })
    return inputRequired ? String(value || '').trim() : value
  } catch {
    return undefined
  }
}

async function runRepairAction(action) {
  if (!repairOrder.value?.id || repairActionSubmitting.value) {
    return
  }
  repairActionSubmitting.value = true
  try {
    await action(repairOrder.value.id)
    await refreshRepairFlowDetail()
    await loadScanDetail()
  } finally {
    repairActionSubmitting.value = false
  }
}

async function handleSubmitRepairAction() {
  const comment = await askRepairInput('提交审批', '请输入提交说明')
  if (comment === undefined) {
    return
  }
  await runRepairAction(async (repairOrderId) => {
    await submitRepair(repairOrderId, { comment })
    ElMessage.success('已提交审批')
  })
}

async function handleApproveRepairAction(passed) {
  const comment = await askRepairInput(passed ? '审批通过' : '审批驳回', '请输入审批意见')
  if (comment === undefined) {
    return
  }
  await runRepairAction(async (repairOrderId) => {
    await approveRepair(repairOrderId, { passed, comment })
    ElMessage.success('审批处理成功')
  })
}

function handleAddRepairProgress() {
  repairProgressForm.actionDesc = ''
  repairProgressForm.progressPercent = Number(latestRepairProgress.value?.progressPercent || 50)
  repairProgressDialogOpen.value = true
}

async function submitRepairProgress() {
  if (!repairProgressForm.actionDesc) {
    ElMessage.warning('请输入进展描述')
    return
  }
  await runRepairAction(async (repairOrderId) => {
    await addRepairProgress(repairOrderId, {
      actionDesc: repairProgressForm.actionDesc,
      progressStage: repairOrder.value.currentNode,
      progressPercent: repairProgressForm.progressPercent,
    })
    ElMessage.success('进展上报成功')
    repairProgressDialogOpen.value = false
  })
}

async function handleSubmitRepairAcceptanceAction() {
  const comment = await askRepairInput('提交验收', '请输入验收申请说明')
  if (comment === undefined) {
    return
  }
  await runRepairAction(async (repairOrderId) => {
    await submitRepairAcceptance(repairOrderId, { comment })
    ElMessage.success('已提交验收')
  })
}

async function handleReviewRepairAcceptanceAction(passed) {
  const comment = await askRepairInput(passed ? '验收通过' : '验收退回', '请输入验收意见')
  if (comment === undefined) {
    return
  }
  await runRepairAction(async (repairOrderId) => {
    await reviewRepairAcceptance(repairOrderId, {
      acceptanceType: 1,
      passed,
      comment,
    })
    ElMessage.success('验收处理成功')
  })
}

async function handleCloseRepairAction() {
  const reason = await askRepairInput('关闭整修单', '请输入关闭原因')
  if (!reason) {
    return
  }
  await runRepairAction(async (repairOrderId) => {
    await closeRepair(repairOrderId, { reason })
    ElMessage.success('整修单已关闭')
  })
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
  if (!ensureScanActionAuthenticated()) {
    return
  }
  fillReportForm()
  reportForm.reportType = firstEnabledReportType()
  applyReportQuantityDefaults()
  reportRef.value?.clearValidate?.()
  reportOpen.value = true
}

function firstEnabledReportType() {
  return [1, 3, 4, 5, 9].find((type) => !isReportTypeDisabled(type)) || defaultReportTypeByStatus(Number(workOrder.value.status))
}

async function openWorkReportDialog(reportType) {
  if (!ensureScanActionAuthenticated()) {
    return
  }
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
  if (Number(reportForm.reportType) === 5) {
    await loadFinishedWarehouseOptions()
  }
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
  if (!ensureScanActionAuthenticated()) {
    return
  }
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
      finishedInventoryWarehouseId: Number(reportForm.reportType) === 5 && Number(reportForm.qualifiedQuantity || 0) > 0
        ? reportForm.finishedInventoryWarehouseId
        : undefined,
      finishedInventoryQuantity: Number(reportForm.reportType) === 5 && Number(reportForm.qualifiedQuantity || 0) > 0
        ? Number(reportForm.finishedInventoryQuantity || reportForm.qualifiedQuantity || 0)
        : undefined,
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
  reportForm.finishedInventoryWarehouseId = undefined
  reportForm.finishedInventoryQuantity = 0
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
    reportForm.finishedInventoryQuantity = Number(reportForm.qualifiedQuantity || 0)
    return
  }
  reportForm.reportQuantity = 0
  reportForm.qualifiedQuantity = 0
  reportForm.unqualifiedQuantity = 0
  reportForm.finishedInventoryQuantity = 0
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

function validateFinishedInventoryWarehouse(rule, value, callback) {
  if (Number(reportForm.reportType) === 5 && Number(reportForm.qualifiedQuantity || 0) > 0 && !value) {
    callback(new Error('请选择成品入库仓库'))
    return
  }
  callback()
}

function validateFinishedInventoryQuantity(rule, value, callback) {
  if (Number(reportForm.reportType) !== 5 || Number(reportForm.qualifiedQuantity || 0) <= 0) {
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
  finishedWarehouseOptions.value = response.data || []
  if (!reportForm.finishedInventoryWarehouseId && finishedWarehouseOptions.value.length === 1) {
    reportForm.finishedInventoryWarehouseId = finishedWarehouseOptions.value[0].id
  }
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
  if (!ensureScanActionAuthenticated()) {
    return
  }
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
  procedureForm.qualityResult = 'pass'
  procedureForm.qualityDisposition = ''
  procedureForm.qualityReason = ''
  procedureForm.remark = ''
  procedureRef.value?.clearValidate?.()
  await loadProcedureRows()
}

function ensureScanActionAuthenticated() {
  if (getToken()) {
    return true
  }
  ElMessage.warning('报工需要先登录，登录后会回到当前工单')
  router.push({
    path: '/login',
    query: {
      redirect: route.fullPath,
    },
  })
  return false
}

function normalizeProcedureText(value) {
  return String(value ?? '').trim()
}

function normalizeProcedureDisplayName(value) {
  return normalizeProcedureText(value).replace(/-U[0-9A-Fa-f]{8}$/, '')
}

function distinctProcedureOptions(values = []) {
  const result = []
  values.forEach((value) => {
    const text = normalizeProcedureDisplayName(value)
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
      complete: 'pending_quality',
      quality: 'completed',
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
  const latestInternalReport = ['start', 'progress', 'complete', 'quality', 'pause'].includes(latestReportType)
  return {
    reference: normalizeProcedureText(row.reference ?? row.action_reference),
    gongdanId: normalizeProcedureText(row.workOrderNo ?? row.work_order_no ?? row.gongdanId ?? row.gongdan_id),
    projectCode: normalizeProcedureText(row.projectCode ?? row.project_code),
    moldCode: normalizeProcedureText(row.moldCode ?? row.mold_code),
    partCode: normalizeProcedureText(row.partCode ?? row.part_code),
    processName: normalizeProcedureDisplayName(row.processName ?? row.process_name ?? row.process_label),
    faceDetail: normalizeProcedureText(row.faceDetail ?? row.face_detail ?? row.faceName ?? row.face_name),
    scheduledResource: normalizeProcedureText(row.scheduledResource ?? row.scheduled_resource),
    operator: normalizeProcedureText(row.operator ?? row.operatorName ?? row.operator_name),
    operationplanStatus: normalizeProcedureStatus(row.operationplanStatus ?? row.operationplan_status ?? row.db_status),
    operationStatus,
    latestReportType,
    startTime: row.startTime ?? row.start_time ?? row.startdate ?? null,
    endTime: row.endTime ?? row.end_time ?? row.enddate ?? null,
    actualEnd: row.actualEnd ?? row.actual_end ?? null,
    quantity: Number(row.quantity ?? row.planQuantity ?? row.planned_quantity ?? 0),
    quantityCompleted: Number(row.quantityCompleted ?? row.quantity_completed ?? 0),
    isOutsourced: latestInternalReport
      ? false
      : Boolean(row.isOutsourced ?? row.is_outsourced) || ['outsource', 'outsourced'].includes(latestReportType),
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
    const firstActionable = preferredProcedureRow() || procedureRows.value[0]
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
    const firstActionable = preferredProcedureRow() || procedureRows.value[0]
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
    completed: 'pending_quality',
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
  if (actionType === 'quality') {
    if (row.latestReportType === 'quality' || businessStatus === 'completed') return false
    return (
      ['completed', 'closed'].includes(dbStatus) ||
      ['pending_quality', 'closed'].includes(businessStatus) ||
      Boolean(row.actualEnd) ||
      (Number(row.quantity || 0) > 0 && Number(row.quantityCompleted || 0) >= Number(row.quantity || 0))
    )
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
  return false
}

function defaultProcedureAction(row = {}) {
  return procedureActionOptions.find((item) => canProcedureAction(row, item.value))?.value || ''
}

function preferredProcedureRow() {
  const activeProcessName = normalizeProcedureText(activeOperationGroup.value?.name || activeOperationGroup.value?.operationNo)
  const activeRows = activeProcessName
    ? procedureRows.value.filter((item) => item.processName === activeProcessName)
    : []
  return activeRows.find((item) => defaultProcedureAction(item)) ||
    procedureRows.value.find((item) => defaultProcedureAction(item)) ||
    activeRows[0]
}

function getProcedureRowsBySelection({ processName, faceDetail, resource, operator } = {}) {
  return procedureRows.value.filter((item) => {
    if (processName !== undefined && item.processName !== processName) return false
    if (faceDetail !== undefined && item.faceDetail !== faceDetail) return false
    if (resource !== undefined && item.scheduledResource !== resource) return false
    if (operator !== undefined && operator !== '' && item.operator !== operator) return false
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
  if (procedureForm.action === 'quality') {
    const inspectQuantity = Number(selectedProcedure.value.quantityCompleted || procedureForm.planQuantity || selectedProcedure.value.quantity || 0)
    procedureForm.actualQuantity = inspectQuantity
    procedureForm.reworkQuantity = 0
    procedureForm.scrapQuantity = 0
    procedureForm.qualityResult = procedureForm.qualityResult || 'pass'
    if (procedureForm.qualityResult === 'pass') {
      procedureForm.qualifiedQuantity = inspectQuantity
      procedureForm.qualityDisposition = ''
      procedureForm.qualityReason = ''
    } else if (!procedureForm.qualityDisposition) {
      procedureForm.qualifiedQuantity = 0
      procedureForm.qualityDisposition = 'scrap'
      procedureForm.scrapQuantity = inspectQuantity
    }
    return
  }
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

function validateProcedureQualityDisposition(rule, value, callback) {
  if (procedureForm.action === 'quality' && procedureForm.qualityResult === 'fail' && !value) {
    callback(new Error('请选择不合格处置方式'))
    return
  }
  callback()
}

function validateProcedureQualityQuantity(rule, value, callback) {
  if (procedureForm.action !== 'quality') {
    callback()
    return
  }
  const limitQuantity = Number(selectedProcedure.value.quantityCompleted || procedureForm.planQuantity || 0)
  const targetQuantity =
    procedureForm.qualityResult === 'pass'
      ? Number(procedureForm.qualifiedQuantity || 0)
      : Number(procedureForm.qualityDisposition === 'rework' ? procedureForm.reworkQuantity || 0 : procedureForm.scrapQuantity || 0)
  if (Number.isNaN(targetQuantity) || targetQuantity <= 0) {
    callback(new Error('质检数量必须大于0'))
    return
  }
  if (limitQuantity > 0 && targetQuantity > limitQuantity) {
    callback(new Error(`质检数量不能大于已完成数量（${limitQuantity}）`))
    return
  }
  callback()
}

function handleProcedureQualityResultChange(value) {
  const inspectQuantity = Number(selectedProcedure.value.quantityCompleted || procedureForm.planQuantity || selectedProcedure.value.quantity || 0)
  procedureForm.actualQuantity = inspectQuantity
  if (value === 'pass') {
    procedureForm.qualifiedQuantity = inspectQuantity
    procedureForm.reworkQuantity = 0
    procedureForm.scrapQuantity = 0
    procedureForm.qualityDisposition = ''
    procedureForm.qualityReason = ''
  } else if (!procedureForm.qualityDisposition) {
    procedureForm.qualifiedQuantity = 0
    procedureForm.qualityDisposition = 'scrap'
    procedureForm.scrapQuantity = inspectQuantity
    procedureForm.reworkQuantity = 0
  }
  procedureRef.value?.clearValidate?.(['qualityDisposition', 'qualityReason', 'qualifiedQuantity', 'reworkQuantity', 'scrapQuantity'])
}

async function submitProcedureReport() {
  if (!ensureScanActionAuthenticated()) {
    return
  }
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
    const dashboardAction = {
      start: 'start',
      sendback: 'sendback',
      complete: 'finish',
      quality: 'quality',
      cancel: 'cancel',
      pause: 'pause',
    }[procedureForm.action]
    const isQualityAction = procedureForm.action === 'quality'
    const actualQuantity = isQualityAction
      ? (procedureForm.qualityResult === 'pass'
        ? procedureForm.qualifiedQuantity
        : (procedureForm.qualityDisposition === 'rework' ? procedureForm.reworkQuantity : procedureForm.scrapQuantity))
      : procedureForm.actualQuantity
    const { data } = await runDashboardOrderAction({
      reference: procedureForm.reference,
      action: dashboardAction,
      faceDetail: procedureForm.faceDetail || undefined,
      resource: procedureForm.resource || undefined,
      operator: procedureForm.operator || undefined,
      actualQuantity: ['complete', 'quality'].includes(procedureForm.action) ? actualQuantity : undefined,
      qualifiedQuantity: procedureForm.action === 'complete' || (isQualityAction && procedureForm.qualityResult === 'pass') ? procedureForm.qualifiedQuantity : undefined,
      reworkQuantity: procedureForm.action === 'complete' || (isQualityAction && procedureForm.qualityDisposition === 'rework') ? procedureForm.reworkQuantity : undefined,
      scrapQuantity: procedureForm.action === 'complete' || (isQualityAction && procedureForm.qualityDisposition === 'scrap') ? procedureForm.scrapQuantity : undefined,
      qualityResult: isQualityAction ? procedureForm.qualityResult : undefined,
      qualityDisposition: isQualityAction ? procedureForm.qualityDisposition || undefined : undefined,
      qualityReason: isQualityAction ? procedureForm.qualityReason || undefined : undefined,
      remark: procedureForm.remark || undefined,
    })
    ElMessage.success(`${procedureActionLabelMap[procedureForm.action] || '操作'}成功`)
    showVirtualSyncMessages(data)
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
  const fallbackLoaded = await loadAttachmentPreviewFallback(item, { showError: false })
  if (fallbackLoaded) {
    return
  }
  previewLoading.value = true
  try {
    const response = await fetch(attachmentDownloadUrl(item))
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const blob = await response.blob()
    previewObjectUrl = URL.createObjectURL(blob)
    previewSrc.value = previewObjectUrl
  } catch (error) {
    previewLoading.value = false
    ElMessage.error('NC程序单附件预览失败')
  }
}

function downloadAttachment(item = {}) {
  window.open(attachmentDownloadUrl(item), '_blank')
}

function parseRepairAttachmentList(value) {
  if (!value) {
    return []
  }
  const items = Array.isArray(value) ? value : String(value).split(',')
  return items
    .map((item) => {
      if (!item) {
        return null
      }
      if (typeof item === 'object') {
        const url = item.url || item.fileUrl || item.file_url || ''
        const name = item.name || item.fileName || item.file_name || extractRepairFileName(url)
        return url || name ? { name: name || extractRepairFileName(url), url } : null
      }
      const url = String(item).trim()
      return url ? { name: extractRepairFileName(url), url } : null
    })
    .filter(Boolean)
}

function extractRepairFileName(value) {
  if (!value) {
    return ''
  }
  const normalized = String(value).split('?')[0].replace(/\\/g, '/')
  return decodeURIComponent(normalized.substring(normalized.lastIndexOf('/') + 1))
}

function buildRepairAttachmentFromName(name, candidates = []) {
  const trimmedName = String(name || '').trim()
  if (!trimmedName) {
    return null
  }
  return candidates.find((item) => extractRepairFileName(item?.url || item?.name) === trimmedName) || null
}

function extractRepairAttachmentsFromContent(content = '', attachmentCandidates = []) {
  const attachmentMatch = content.match(/附件[:：]([^，。]+)/)
  if (!attachmentMatch?.[1]) {
    return {
      content,
      attachments: [],
    }
  }
  const attachments = attachmentMatch[1]
    .split('、')
    .map((name) => name.trim())
    .filter(Boolean)
    .map((name) => buildRepairAttachmentFromName(name, attachmentCandidates))
    .filter(Boolean)
  return {
    content: content.replace(/，?附件[:：][^，。]+/g, '').trim(),
    attachments,
  }
}

function resolveRepairAttachmentUrl(url) {
  if (!url) {
    return ''
  }
  if (/^https?:\/\//i.test(url)) {
    return url
  }
  const baseUrl = String(import.meta.env.VITE_APP_BASE_API || '').replace(/\/$/, '')
  if (!baseUrl) {
    return url
  }
  return url.startsWith('/') ? `${baseUrl}${url}` : `${baseUrl}/${url}`
}

function getRepairAttachmentExtension(attachment) {
  const fileName = extractRepairFileName(attachment?.name || attachment?.url || '')
  const dotIndex = fileName.lastIndexOf('.')
  return dotIndex >= 0 ? fileName.substring(dotIndex + 1).toLowerCase() : ''
}

function isRepairImageAttachment(attachment) {
  return ['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg'].includes(getRepairAttachmentExtension(attachment))
}

function isRepairPdfAttachment(attachment) {
  return getRepairAttachmentExtension(attachment) === 'pdf'
}

function resetRepairAttachmentPreview() {
  repairAttachmentPreviewType.value = ''
  repairAttachmentPreviewTitle.value = '附件预览'
  repairAttachmentPreviewSheets.value = {}
  repairAttachmentPreviewActiveSheet.value = ''
  repairAttachmentPreviewText.value = ''
  repairAttachmentPreviewUrl.value = ''
  repairAttachmentPreviewTruncated.value = false
}

function viewRepairAttachments(attachments) {
  const attachmentList = parseRepairAttachmentList(attachments)
  if (!attachmentList.length) {
    ElMessage.warning('暂无可查看附件')
    return
  }
  repairAttachmentList.value = attachmentList
  repairAttachmentListOpen.value = true
}

function openRepairActionAttachment(attachment) {
  const targetUrl = resolveRepairAttachmentUrl(attachment?.url)
  if (!targetUrl) {
    return false
  }
  window.open(targetUrl, '_blank')
  return true
}

async function previewRepairActionAttachment(attachment) {
  const resource = attachment?.url
  if (!resource) {
    ElMessage.warning('暂无可预览附件')
    return
  }
  if (isRepairImageAttachment(attachment) || isRepairPdfAttachment(attachment)) {
    resetRepairAttachmentPreview()
    repairAttachmentPreviewTitle.value = attachment?.name || extractRepairFileName(resource) || '文件预览'
    repairAttachmentPreviewType.value = isRepairImageAttachment(attachment) ? 'image' : 'pdf'
    repairAttachmentPreviewUrl.value = resolveRepairAttachmentUrl(resource)
    repairAttachmentPreviewOpen.value = Boolean(repairAttachmentPreviewUrl.value)
    if (!repairAttachmentPreviewOpen.value) {
      openRepairActionAttachment(attachment)
    }
    return
  }
  repairAttachmentPreviewLoading.value = true
  resetRepairAttachmentPreview()
  try {
    const previewResult = dataOf(await previewRepairAttachment(resource))
    if (!previewResult?.type || previewResult.type === 'direct') {
      openRepairActionAttachment({
        ...attachment,
        url: previewResult?.url || resource,
      })
      return
    }
    repairAttachmentPreviewTitle.value = previewResult.name || extractRepairFileName(resource) || '附件预览'
    repairAttachmentPreviewType.value = previewResult.type
    if (previewResult.type === 'excel') {
      repairAttachmentPreviewSheets.value = previewResult.sheets || {}
      repairAttachmentPreviewActiveSheet.value = Object.keys(repairAttachmentPreviewSheets.value)[0] || ''
    } else if (previewResult.type === 'text') {
      repairAttachmentPreviewText.value = previewResult.content || ''
      repairAttachmentPreviewTruncated.value = Boolean(previewResult.truncated)
    }
    repairAttachmentPreviewOpen.value = true
  } catch (error) {
    ElMessage.warning(error?.message || '附件预览失败，已为你切换到直接打开')
    openRepairActionAttachment(attachment)
  } finally {
    repairAttachmentPreviewLoading.value = false
  }
}

function downloadRepairActionAttachment(attachment) {
  const url = resolveRepairAttachmentUrl(attachment?.url)
  if (!url) {
    ElMessage.warning('附件链接无效')
    return
  }
  const link = document.createElement('a')
  link.href = url
  link.download = attachment.name || 'attachment'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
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

function normalizeRepairStatus(value) {
  const numericStatus = toNumberOrUndefined(value)
  if (numericStatus !== undefined) {
    return numericStatus
  }
  const statusText = String(value || '').trim()
  return ({
    draft: 1,
    pending_approval: 2,
    pendingApproval: 2,
    approval: 2,
    approved: 3,
    in_progress: 3,
    inProgress: 3,
    processing: 3,
    pending_acceptance: 4,
    pendingAcceptance: 4,
    acceptance: 4,
    completed: 5,
    closed: 6,
  })[statusText]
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
    status: normalizeRepairStatus(source.status),
    flowType: source.flowType ?? source.flow_type,
    currentNode: source.currentNode ?? source.current_node,
    responsibleDeptName: source.responsibleDeptName ?? source.responsible_dept_name,
    responsibleUserName: source.responsibleUserName ?? source.responsible_user_name,
    planDeadline: source.planDeadline ?? source.plan_deadline,
    abnormalDesc: source.abnormalDesc ?? source.abnormal_desc,
    evidenceFiles: source.evidenceFiles ?? source.evidence_files,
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
      attachments: item?.attachments,
      operatorName: item?.operatorName ?? item?.operator_name,
      createdAt: item?.createdAt ?? item?.created_at,
    })),
    availableActions: normalizeRepairAvailableActions(source.availableActions ?? source.available_actions ?? []),
  }
}

function normalizeRepairAvailableActions(actions = []) {
  return (Array.isArray(actions) ? actions : [])
    .map((item) => String(item || '').trim())
    .filter(Boolean)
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

async function loadAttachmentPreviewFallback(item = {}, options = {}) {
  const showError = options.showError !== false
  if (!item) {
    previewLoading.value = false
    if (showError) {
      ElMessage.error('NC程序单附件预览失败')
    }
    return false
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
      if (showError) {
        ElMessage.error('NC程序单附件预览失败')
      }
      return false
    }
    revokePreviewUrl()
    return true
  } catch (error) {
    if (showError) {
      ElMessage.error('NC程序单附件预览失败')
    }
    return false
  } finally {
    previewLoading.value = false
  }
}

function getPreviewGridStyle(sheet) {
  const columns = ['48px']
  for (let i = 1; i <= (sheet?.maxColumn || 0); i += 1) {
    columns.push(`${getPreviewColumnWidth(sheet, i)}px`)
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

function getPreviewColumnWidth(sheet, colIndex) {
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
    contentWidth = Math.max(contentWidth, getPreviewTextWidth(text))
  }
  return Math.min(360, Math.max(baseWidth, contentWidth))
}

function getPreviewTextWidth(text) {
  if (!text) {
    return 0
  }
  if (/^[序号刀号刀具转速时间进给备注客户路径日期型号]+$/.test(text)) {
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

function getPreviewRenderedCells(sheet) {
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
      className: 'scan-preview-grid__index',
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
      const rowspan = getPreviewSpanSize(merge, rowIndex, colIndex, 'rowspan')
      const colspan = getPreviewSpanSize(merge, rowIndex, colIndex, 'colspan')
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
          className: 'scan-preview-grid__image-cell',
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

function getPreviewSpanSize(merge, rowIndex, colIndex, type) {
  if (!merge) {
    return 1
  }
  if (type === 'rowspan') {
    return Math.max(1, merge.maxRow - rowIndex + 1)
  }
  return Math.max(1, merge.maxCol - colIndex + 1)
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
.scan-section,
.scan-overview,
.scan-alert-section {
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

.scan-alert-section {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 9px 12px;
  margin-bottom: 8px;
  font-size: 14px;
}

.scan-alert-section.is-warning {
  border-color: #f3d19e;
  color: #9a5b00;
  background: #fdf6ec;
}

.scan-alert-section.is-danger {
  border-color: #fab6b6;
  color: #b42318;
  background: #fef0f0;
}

.scan-alert-section.is-info {
  border-color: #c6e2ff;
  color: #1d4f91;
  background: #ecf5ff;
}

.scan-overview {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  margin-bottom: 8px;
}

.overview-item {
  min-height: 66px;
  padding: 10px 12px;
  border-right: 1px solid #e5eaf0;
}

.overview-item:last-child {
  border-right: 0;
}

.overview-item span {
  display: block;
  margin-bottom: 6px;
  color: #64748b;
  font-size: 12px;
}

.overview-item strong {
  color: #111827;
  font-size: 18px;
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

.scan-tabs :deep(.el-tabs__header) {
  position: sticky;
  top: 0;
  z-index: 5;
  margin: 0 0 8px;
  padding: 0 12px;
  border: 1px solid #d8dee6;
  background: #fff;
}

.scan-tabs :deep(.el-tabs__nav-wrap::after) {
  height: 1px;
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

.operation-route-flow {
  display: flex;
  gap: 28px;
  align-items: stretch;
  overflow-x: auto;
  padding: 10px;
  margin-bottom: 10px;
  border: 1px solid #d8dee6;
  background: #f8fafc;
}

.operation-route-node {
  position: relative;
  display: grid;
  grid-template-columns: 24px 1fr;
  column-gap: 8px;
  align-items: center;
  min-width: 148px;
  min-height: 54px;
  padding: 8px 12px;
  border: 1px solid #cfd8e3;
  border-radius: 4px;
  color: #1f2937;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.operation-route-node::after {
  content: "";
  position: absolute;
  right: -23px;
  top: 50%;
  width: 18px;
  height: 1px;
  background: #9aa8ba;
}

.operation-route-node::before {
  content: "";
  position: absolute;
  right: -24px;
  top: 50%;
  width: 7px;
  height: 7px;
  border-top: 1px solid #9aa8ba;
  border-right: 1px solid #9aa8ba;
  transform: translateY(-50%) rotate(45deg);
}

.operation-route-node:last-child::after {
  content: "";
  display: none;
}

.operation-route-node:last-child::before {
  display: none;
}

.operation-route-node.active {
  border-color: #326fdc;
  color: #fff;
  background: #4f7fe8;
}

.operation-route-node__index {
  display: inline-flex;
  grid-row: span 2;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  color: #4f7fe8;
  background: #eaf1ff;
  font-weight: 700;
}

.operation-route-node.active .operation-route-node__index {
  color: #4f7fe8;
  background: #fff;
}

.operation-route-node__name {
  display: block;
  font-weight: 700;
  white-space: nowrap;
}

.operation-route-node small {
  display: block;
  margin-top: 2px;
  font-size: 12px;
  opacity: 0.82;
}

.operation-group-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 10px;
  border: 1px solid #d8dee6;
}

.operation-group-summary div {
  min-height: 56px;
  padding: 9px 12px;
  border-right: 1px solid #e5eaf0;
}

.operation-group-summary div:last-child {
  border-right: 0;
}

.operation-group-summary span {
  display: block;
  margin-bottom: 4px;
  color: #64748b;
  font-size: 12px;
}

.operation-group-summary strong {
  color: #111827;
  font-size: 15px;
}

.operation-task-table {
  width: 100%;
}

.operation-task-table :deep(.el-table__header-wrapper th),
.operation-task-table :deep(.el-table__body-wrapper td) {
  font-size: 14px;
}

.operation-task-table :deep(.cell) {
  line-height: 22px;
}

.operation-task-table :deep(.el-tag) {
  height: 24px;
  padding: 0 8px;
  font-size: 13px;
  line-height: 22px;
}

.material-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 10px;
  border: 1px solid #e5eaf0;
}

.material-summary div {
  padding: 10px 12px;
  border-right: 1px solid #e5eaf0;
}

.material-summary div:last-child {
  border-right: 0;
}

.material-summary span {
  display: block;
  margin-bottom: 4px;
  color: #64748b;
  font-size: 12px;
}

.material-summary strong {
  color: #111827;
  font-size: 17px;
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
  font-size: 14px;
  text-align: center;
}

.basic-descriptions :deep(.el-descriptions__content) {
  font-size: 14px;
  line-height: 22px;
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

.scan-preview-fallback__tabs {
  height: 100%;
}

.scan-preview-fallback__tabs :deep(.el-tabs__content) {
  height: calc(100% - 48px);
}

.scan-preview-fallback__tabs :deep(.el-tab-pane) {
  height: 100%;
}

.scan-preview-sheet {
  height: 100%;
  overflow: hidden;
  background: #fff;
}

.scan-preview-sheet__meta {
  display: flex;
  gap: 12px;
  padding: 6px 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.scan-preview-grid-wrap {
  height: calc(100% - 28px);
  overflow: auto;
}

.scan-preview-grid {
  position: relative;
  display: grid;
  min-width: 100%;
  background: #fff;
  font-size: 12px;
}

.scan-preview-grid__cell {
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

.scan-preview-grid__index {
  position: sticky;
  left: 0;
  z-index: 2;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  text-align: center;
  font-weight: 400;
}

.scan-preview-grid__image-cell {
  padding: 0;
  overflow: hidden;
}

.scan-preview-grid__image {
  display: block;
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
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

.repair-action-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.repair-action-bar:empty {
  display: none;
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

.repair-action-attachments {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
}

.repair-attachment-preview {
  min-height: 240px;
}

.repair-attachment-preview__image {
  display: flex;
  justify-content: center;
  max-height: 70vh;
  overflow: auto;
}

.repair-attachment-preview__image img {
  max-width: 100%;
  height: auto;
}

.repair-attachment-preview__pdf {
  width: 100%;
  height: 70vh;
  border: 0;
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

  .scan-overview,
  .operation-group-summary,
  .material-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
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
