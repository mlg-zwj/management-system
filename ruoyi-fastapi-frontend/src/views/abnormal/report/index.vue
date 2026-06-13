<template>
  <div class="app-container abnormal-report" :class="{ 'abnormal-report--modal-only': modalOnlyMode }">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <div>
            <div class="page-title">{{ pageTitleText }}</div>
            <div class="page-subtitle">{{ pageSubtitleText }}</div>
          </div>
          <el-tag v-if="activeCount > 0" type="danger" effect="dark">{{ activeCount }} 项需跟进</el-tag>
          <el-tag v-else type="success" effect="dark">全部已处理</el-tag>
          <el-tag v-if="resourceKeyword" effect="plain" type="info" closable @close="clearResourceFilter">
            资源筛选: {{ resourceKeyword }}
          </el-tag>
        </div>
        <div class="toolbar-right">
          <el-select v-model="filterStatus" placeholder="状态" style="width: 132px">
            <el-option v-for="item in statusFilterOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select v-model="filterLevel" placeholder="严重程度" clearable style="width: 132px">
            <el-option v-for="item in levelOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select v-model="filterType" placeholder="异常类型" clearable style="width: 156px">
            <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select
            v-if="!lockSourceType"
            v-model="filterSource"
            placeholder="异常来源"
            clearable
            style="width: 156px"
          >
            <el-option v-for="item in sourceTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select
            v-model="filterMoldNo"
            clearable
            filterable
            :loading="filterMoldLoading"
            placeholder="模具号"
            style="width: 148px"
            @change="handleFilterMoldNoChange"
            @clear="handleFilterMoldNoClear"
          >
            <el-option v-for="item in filterMoldOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select
            v-model="filterPartNo"
            clearable
            filterable
            :disabled="!filterMoldNo"
            :loading="filterPartLoading"
            placeholder="零件号"
            style="width: 148px"
            @clear="handleFilterPartNoClear"
          >
            <el-option v-for="item in filterPartOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-button @click="loadData">刷新</el-button>
          <el-button type="primary" @click="openAddDialog" v-hasPermi="exceptionAddPerms">上报异常</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">未关闭总数</div>
          <div class="stat-value primary">{{ activeCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">待处理</div>
          <div class="stat-value danger">{{ openCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">处理中</div>
          <div class="stat-value warning">{{ processingCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">已关闭</div>
          <div class="stat-value success">{{ closedCount }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <el-table v-loading="loading" :data="filteredRows" row-key="id">
        <el-table-column label="编号" prop="displayNo" width="56" align="center" />
        <el-table-column label="来源" width="118" align="center">
          <template #default="{ row }">
            <el-tag effect="plain" type="info">{{ sourceTypeLabel(row.sourceType) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="异常类型" min-width="104" align="center">
          <template #default="{ row }">
            <el-tag effect="plain">{{ typeLabel(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="严重程度" width="86" align="center">
          <template #default="{ row }">
            <el-tag :type="levelTagType(row.level)">{{ levelLabel(row.level) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="源单" min-width="190" show-overflow-tooltip align="left">
          <template #default="{ row }">
            <span class="source-doc-cell">{{ formatSourceDoc(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="模具号" min-width="116" show-overflow-tooltip align="center">
          <template #default="{ row }">{{ formatExceptionMoldNo(row) }}</template>
        </el-table-column>
        <el-table-column label="零件号" min-width="104" show-overflow-tooltip align="center">
          <template #default="{ row }">{{ formatExceptionPartNo(row) }}</template>
        </el-table-column>
        <el-table-column label="影响数量" width="86" align="center">
          <template #default="{ row }">{{ formatAffectedQty(row) }}</template>
        </el-table-column>
        <el-table-column label="责任部门" prop="ownerDept" width="96" show-overflow-tooltip align="center" />
        <el-table-column label="判断" width="124" align="center">
          <template #default="{ row }">
            <div class="decision-tags">
              <el-tag v-if="row.needRepair === 1 || row.needRepair === '1'" size="small" type="warning" effect="plain">整修</el-tag>
              <el-tag v-if="row.needRemold === 1 || row.needRemold === '1'" size="small" type="danger" effect="plain">修模</el-tag>
              <el-tag v-if="row.needPlan === 1 || row.needPlan === '1'" size="small" type="success" effect="plain">排产</el-tag>
              <span v-if="!hasDecision(row)" class="muted-text">未判断</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="上报时间" width="150" align="center">
          <template #default="{ row }">{{ formatDateTime(row.createdAt) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" class-name="operation-cell">
          <template #default="{ row }">
            <el-button link type="primary" @click="showDetail(row)">详情</el-button>
            <el-button
              v-if="parseAttachmentList(row.attachments).length"
              link
              type="primary"
              @click="viewAttachments(row.attachments)"
            >
              附件
            </el-button>
            <el-button
              v-if="!processorMode"
              link
              type="primary"
              @click="openEditDialog(row)"
              v-hasPermi="exceptionHandlePerms"
            >
              修改
            </el-button>
            <el-button
              v-if="!processorMode && row.status === 'open'"
              link
              type="warning"
              @click="openActionDialog(row, 'process')"
              v-hasPermi="exceptionHandlePerms"
            >
              处理
            </el-button>
            <el-button
              v-if="!processorMode && row.status === 'processing'"
              link
              type="success"
              @click="openActionDialog(row, 'close')"
              v-hasPermi="exceptionHandlePerms"
            >
              关闭
            </el-button>
            <el-button
              v-if="!processorMode"
              link
              type="danger"
              @click="handleDelete(row)"
              v-hasPermi="exceptionHandlePerms"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog
      v-model="addDialogVisible"
      :title="addDialogTitle"
      width="1200px"
      class="abnormal-report-dialog"
      append-to-body
      destroy-on-close
    >
      <div class="abnormal-report-dialog__body">
      <el-form ref="addFormRef" :model="addForm" :rules="addRules" label-width="100px">
        <el-divider content-position="left">来源与对象</el-divider>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="异常环节" prop="sourceType">
              <el-select
                v-model="addForm.sourceType"
                style="width: 100%"
                placeholder="请选择异常环节"
                :disabled="lockSourceType"
                @change="handleSourceTypeChange"
              >
                <el-option v-for="item in addFormSourceTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="来源模块">
              <el-select
                v-model="addForm.sourceModule"
                filterable
                allow-create
                default-first-option
                clearable
                placeholder="请选择或输入来源模块"
                style="width: 100%"
              >
                <el-option v-for="item in sourceModuleOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="项目号">
              <el-select
                v-model="addForm.projectNo"
                filterable
                clearable
                :loading="projectLoading"
                placeholder="请选择项目号"
                style="width: 100%"
                @change="handleProjectNoChange"
              >
                <el-option v-for="item in projectOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="模具号">
              <el-select
                v-model="addForm.moldNo"
                filterable
                clearable
                :loading="moldLoading"
                placeholder="请选择模具号"
                style="width: 100%"
                @change="handleMoldNoChange"
              >
                <el-option v-for="item in moldOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="图纸版本">
              <el-input v-model="addForm.drawingVersion" placeholder="版本" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="关联单据">
              <el-select v-model="addForm.relatedDocType" clearable placeholder="单据类型" style="width: 100%" @change="handleRelatedDocTypeChange">
                <el-option v-for="item in relatedDocTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="单据号">
              <el-select
                v-if="hasRelatedDocOptions(addForm.relatedDocType)"
                v-model="addForm.relatedDocNo"
                filterable
                clearable
                allow-create
                default-first-option
                :loading="relatedDocLoading || purchaseOrderLoading || workOrderLoading"
                placeholder="请选择或输入单据号"
                style="width: 100%"
                @visible-change="handleRelatedDocNoVisibleChange"
                @change="handleRelatedDocNoChange"
              >
                <el-option v-for="item in relatedDocOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
              <el-input v-else v-model="addForm.relatedDocNo" placeholder="采购单、送货单、委外单、工单等" @change="handleRelatedDocNoChange" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-divider content-position="left">异常信息</el-divider>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="异常类型" prop="type">
              <el-select v-model="addForm.type" style="width: 100%" placeholder="请先按环节选择类型">
                <el-option v-for="item in addTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="严重程度" prop="level">
              <el-select v-model="addForm.level" style="width: 100%">
                <el-option v-for="item in levelOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="关联工单">
              <el-select
                v-model="addForm.workId"
                filterable
                clearable
                :loading="workOrderLoading"
                placeholder="生产异常可选择工单"
                style="width: 100%"
                @change="handleWorkOrderChange"
              >
                <el-option v-for="item in workOrderOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="零件">
              <el-select
                v-model="addForm.partId"
                filterable
                clearable
                :loading="partLoading"
                placeholder="请选择零件号"
                style="width: 100%"
                @change="handlePartNoChange"
              >
                <el-option v-for="item in partOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="源单明细">
              <el-select
                v-model="addForm.relatedDocLineId"
                filterable
                clearable
                :loading="sourceLineLoading"
                placeholder="选择源单后自动匹配"
                style="width: 100%"
                @change="handleSourceLineChange"
              >
                <el-option
                  v-for="item in sourceLineRows"
                  :key="item.lineId"
                  :label="sourceLineLabel(item)"
                  :value="item.lineId"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="影响数量">
              <el-input-number
                v-model="addForm.affectedQty"
                :min="0"
                :precision="3"
                :step="1"
                controls-position="right"
                class="affected-qty-input"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="单位">
              <el-input v-model="addForm.unit" placeholder="件" />
            </el-form-item>
          </el-col>
          <el-col v-if="addForm.type !== 'machine_fault'" :span="16">
            <el-form-item label="影响资源">
              <el-input v-model="addForm.affectedResource" placeholder="机台、工序或资源名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item v-if="addForm.type === 'machine_fault'" label="关联设备" prop="machineFaultDetail.resourceId">
          <el-select
            v-model="addForm.machineFaultDetail.resourceId"
            filterable
            clearable
            :loading="equipmentLoading"
            placeholder="请选择主资源设备"
            style="width: 100%"
            @change="handleMachineFaultEquipmentChange"
          >
            <el-option
              v-for="item in equipmentOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-row v-if="addForm.type === 'machine_fault'" :gutter="16">
          <el-col :span="8">
            <el-form-item label="故障开始" prop="machineFaultDetail.faultStartTime">
              <el-date-picker
                v-model="addForm.machineFaultDetail.faultStartTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                placeholder="请选择故障开始时间"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="故障结束" prop="machineFaultDetail.faultEndTime">
              <el-date-picker
                v-model="addForm.machineFaultDetail.faultEndTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                placeholder="请选择故障结束时间"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="故障备注">
              <el-input v-model="addForm.machineFaultDetail.remark" placeholder="停机现象、维修补充说明" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="异常描述" prop="description">
          <el-input
            v-model="addForm.description"
            type="textarea"
            :rows="3"
            placeholder="请填写异常现象、背景和影响说明"
          />
        </el-form-item>
        <el-form-item label="异常附件">
          <div class="attachment-upload-field">
            <FileUpload
              v-model="addForm.attachments"
              :limit="5"
              :is-show-tip="false"
              :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']"
            />
            <div class="attachment-format-tip">
              支持 doc/docx/xls/xlsx/ppt/pptx/txt/pdf/jpg/jpeg/png/gif/bmp，单个不超过 5MB，最多 5 个文件
            </div>
          </div>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="16">
            <el-form-item label="处理方式" prop="handleType">
              <el-radio-group v-model="addForm.handleType">
                <el-radio-button v-for="item in handleTypeOptions" :key="item.value" :label="item.value">
                  {{ item.label }}
                </el-radio-button>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="预估工时">
              <el-input-number v-model="addForm.estHours" :min="0" :step="0.5" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-divider content-position="left">责任与判断</el-divider>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="责任部门" prop="ownerDept">
              <el-tree-select
                v-model="addForm.ownerDept"
                :data="deptOptions"
                :props="{ value: 'deptName', label: 'deptName', children: 'children' }"
                value-key="deptId"
                check-strictly
                clearable
                filterable
                placement="bottom-start"
                :fallback-placements="ownerDeptTreeFallbackPlacements"
                :popper-options="ownerDeptTreePopperOptions"
                popper-class="owner-dept-tree-popper"
                placeholder="请选择责任部门"
                style="width: 100%"
                @change="handleOwnerDeptChange"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="责任人" prop="ownerUser">
              <el-select
                v-model="addForm.ownerUser"
                filterable
                clearable
                :loading="ownerUserLoading"
                placeholder="请选择责任人"
                style="width: 100%"
              >
                <el-option v-for="item in ownerUserOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="需整修">
              <el-select v-model="addForm.needRepair" placeholder="否" style="width: 100%">
                <el-option label="是" :value="1" />
                <el-option label="否" :value="0" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="需修模改模">
              <el-select v-model="addForm.needRemold" placeholder="否" style="width: 100%">
                <el-option label="是" :value="1" />
                <el-option label="否" :value="0" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="需排产">
              <el-select v-model="addForm.needPlan" placeholder="否" style="width: 100%">
                <el-option label="是" :value="1" />
                <el-option label="否" :value="0" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="addDialogVisible = false">取消</el-button>
          <el-button
            type="primary"
            :loading="saving"
            @click="submitAdd"
            v-hasPermi="addDialogMode === 'edit' ? exceptionHandlePerms : exceptionAddPerms"
          >
            {{ addDialogSubmitText }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="actionDialogVisible" :title="actionDialogTitle" width="620px" append-to-body destroy-on-close>
      <el-alert
        v-if="currentRow"
        type="info"
        :closable="false"
        class="action-alert"
        :title="`${typeLabel(currentRow.type)} / ${currentRow.affectedResource || '未填写资源'} / ${statusLabel(currentRow.status)}`"
        :description="currentRow.description || '未填写异常描述'"
      />
      <el-form ref="actionFormRef" :model="actionForm" :rules="actionRules" label-width="100px" style="margin-top: 16px">
        <el-form-item label="处理人" prop="handler">
          <el-input v-model="actionForm.handler" placeholder="请输入处理人" />
        </el-form-item>
        <el-form-item :label="actionMode === 'close' ? '关闭说明' : '处理说明'" prop="resolution">
          <el-input
            v-model="actionForm.resolution"
            type="textarea"
            :rows="4"
            :placeholder="actionMode === 'close' ? '请填写关闭结果、复检结论等' : '请填写处理安排、定位结论或当前进展'"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="actionDialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="submitAction" v-hasPermi="exceptionHandlePerms">
            提交
          </el-button>
        </div>
      </template>
    </el-dialog>

    <el-drawer v-model="detailVisible" title="异常详情" size="760px" destroy-on-close>
      <el-descriptions v-if="detailRow" :column="1" border>
        <el-descriptions-item label="编号">{{ detailRow.displayNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常来源">{{ sourceTypeLabel(detailRow.sourceType) }}</el-descriptions-item>
        <el-descriptions-item label="来源模块">{{ detailRow.sourceModule || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常类型">{{ typeLabel(detailRow.type) }}</el-descriptions-item>
        <el-descriptions-item label="严重程度">
          <el-tag :type="levelTagType(detailRow.level)">{{ levelLabel(detailRow.level) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="源单">{{ formatSourceDoc(detailRow) }}</el-descriptions-item>
        <el-descriptions-item label="异常对象">{{ formatExceptionObject(detailRow) }}</el-descriptions-item>
        <el-descriptions-item label="项目号">{{ detailRow.projectNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="模具号">{{ detailRow.moldNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="零件">{{ formatPartIdDisplay(detailRow.partId) }}</el-descriptions-item>
        <el-descriptions-item label="源单明细">{{ detailRow.relatedDocLineId || '-' }}</el-descriptions-item>
        <el-descriptions-item label="影响数量">{{ formatAffectedQty(detailRow) }}</el-descriptions-item>
        <el-descriptions-item v-if="detailRow.workId" label="关联工单">{{ detailRow.workId }}</el-descriptions-item>
        <el-descriptions-item label="责任部门">{{ detailRow.ownerDept || '-' }}</el-descriptions-item>
        <el-descriptions-item label="责任人">{{ detailRow.ownerUser || '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(detailRow.status)">{{ statusLabel(detailRow.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="是否整修">{{ boolLabel(detailRow.needRepair) }}</el-descriptions-item>
        <el-descriptions-item label="是否修模改模">{{ boolLabel(detailRow.needRemold) }}</el-descriptions-item>
        <el-descriptions-item label="是否排产">{{ boolLabel(detailRow.needPlan) }}</el-descriptions-item>
        <el-descriptions-item label="影响资源/工序">{{ detailRow.affectedResource || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常描述">{{ detailRow.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常附件">
          <el-button
            v-if="parseAttachmentList(detailRow.attachments).length"
            link
            type="primary"
            @click="viewAttachments(detailRow.attachments)"
          >
            查看附件
          </el-button>
          <span v-else>-</span>
        </el-descriptions-item>
        <el-descriptions-item label="处理方式">{{ handleTypeLabel(detailRow.handleType) }}</el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="故障设备">
          {{ detailRow.machineFaultDetail.resourceName || detailRow.machineFaultDetail.resourceId || '-' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="故障开始">
          {{ formatDateTime(detailRow.machineFaultDetail.faultStartTime) }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="故障结束">
          {{ formatDateTime(detailRow.machineFaultDetail.faultEndTime) }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="停机时长">
          {{ detailRow.machineFaultDetail.downtimeMinutes ?? '-' }} 分钟
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail?.remark" label="故障备注">
          {{ detailRow.machineFaultDetail.remark }}
        </el-descriptions-item>
        <el-descriptions-item label="预估工时">{{ formatHours(detailRow.estHours, ' h') }}</el-descriptions-item>
        <el-descriptions-item label="处理人">{{ detailRow.handler || '-' }}</el-descriptions-item>
        <el-descriptions-item label="处理说明">{{ detailRow.resolution || '-' }}</el-descriptions-item>
        <el-descriptions-item label="上报时间">{{ formatDateTime(detailRow.createdAt) }}</el-descriptions-item>
        <el-descriptions-item label="关闭时间">{{ formatDateTime(detailRow.closedAt) }}</el-descriptions-item>
      </el-descriptions>

      <div v-if="detailRow?.autoProcessingSummary" class="auto-flow-panel">
        <div class="auto-flow-title">生产工单重排节点</div>
        <div class="auto-flow-node-list">
          <div
            v-for="node in detailRow.autoFlowNodes"
            :key="node.key"
            class="auto-flow-node"
            :class="`is-${node.state}`"
          >
            <span class="auto-flow-dot" />
            <span class="auto-flow-label">{{ node.label }}</span>
          </div>
        </div>
        <el-alert
          :type="autoSummaryAlertType(detailRow.autoProcessingSummary)"
          :closable="false"
          show-icon
          :title="detailRow.autoProcessingSummary.label"
          :description="detailRow.autoProcessingSummary.summary"
          class="auto-flow-alert"
        />
        <div class="auto-flow-next">{{ detailRow.autoProcessingSummary.nextStep }}</div>
        <div class="auto-flow-actions">
          <el-button
            v-if="detailRow.workId"
            type="primary"
            plain
            @click="openWorkOrderPage(detailRow)"
          >
            查看工单
          </el-button>
        </div>
      </div>

      <div v-if="detailRow" class="detail-timeline">
        <div class="timeline-title">处理时间线</div>
        <el-timeline>
          <el-timeline-item :timestamp="formatDateTime(detailRow.createdAt)" type="primary">上报异常</el-timeline-item>
          <el-timeline-item v-if="detailRow.status !== 'open'" :timestamp="formatDateTime(detailRow.lastmodified)" type="warning">
            {{ detailRow.status === 'closed' ? '处理完成' : '进入处理' }}
          </el-timeline-item>
          <el-timeline-item v-if="detailRow.closedAt" :timestamp="formatDateTime(detailRow.closedAt)" type="success">
            异常关闭
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>

    <el-dialog v-model="attachmentListVisible" title="附件列表" width="600px" append-to-body>
      <el-table :data="currentAttachmentList" max-height="360">
        <el-table-column label="文件名" min-width="280" show-overflow-tooltip>
          <template #default="{ row }">{{ row.name || extractFileName(row.url) || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="previewAttachment(row)">预览</el-button>
            <el-button link type="primary" @click="downloadAttachment(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog
      v-model="attachmentPreviewVisible"
      :title="attachmentPreviewTitle"
      width="80%"
      append-to-body
      destroy-on-close
      class="exception-attachment-preview-dialog"
    >
      <div v-loading="attachmentPreviewLoading">
        <template v-if="attachmentPreviewType === 'excel'">
          <el-tabs v-model="attachmentPreviewActiveSheet">
            <el-tab-pane
              v-for="(sheet, sheetName) in attachmentPreviewSheets"
              :key="sheetName"
              :label="`${sheetName} (${sheet.previewCount || 0}/${sheet.total || 0})`"
              :name="sheetName"
            >
              <el-alert
                v-if="sheet.truncated"
                title="当前仅预览前 200 行数据"
                type="info"
                :closable="false"
                class="mb12"
              />
              <el-table :data="currentAttachmentPreviewSheet.data || []" border max-height="460">
                <el-table-column
                  v-for="column in currentAttachmentPreviewSheet.columns || []"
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
        <template v-else-if="attachmentPreviewType === 'text'">
          <el-alert
            v-if="attachmentPreviewTruncated"
            title="当前仅预览前 20000 个字符"
            type="info"
            :closable="false"
            class="mb12"
          />
          <el-input v-model="attachmentPreviewText" type="textarea" :rows="22" readonly />
        </template>
        <template v-else-if="attachmentPreviewType === 'image'">
          <div class="exception-attachment-preview-image">
            <img :src="attachmentPreviewUrl" :alt="attachmentPreviewTitle" />
          </div>
        </template>
        <template v-else-if="attachmentPreviewType === 'pdf'">
          <iframe :src="attachmentPreviewUrl" class="exception-attachment-preview-pdf"></iframe>
        </template>
        <template v-else>
          <el-empty description="当前附件类型暂不支持站内预览" />
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<script setup name="AbnormalReport">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import useUserStore from '@/store/modules/user'
import { listEquipment } from '@/api/system/equipment'
import { listDept } from '@/api/system/dept'
import { listUser } from '@/api/system/user'
import { listProject } from '@/api/system/project'
import { listMold } from '@/api/system/mold'
import { listPart } from '@/api/system/part'
import { listPurchaseOrder, getPurchaseOrderDetailList } from '@/api/purchase/order'
import { listPurchaseDeliveryPlan } from '@/api/purchase/deliveryPlan'
import { listPurchaseSupplierDelivery } from '@/api/purchase/supplierDelivery'
import { listPurchaseArrivalConfirm } from '@/api/purchase/arrivalConfirm'
import { listOutsourceOrder } from '@/api/production/outsourceOrder'
import { listOutsourceBatch } from '@/api/production/outsourceBatch'
import { listWorkOrder } from '@/api/production/workOrder'
import FileUpload from '@/components/FileUpload'
import { listRepair, previewRepairAttachment } from '@/api/system/repair'
import { listDesignChange } from '@/api/designChange/apply'
import { listTrialMold } from '@/api/production/trialMold'
import {
  addProductionException,
  delProductionException,
  getExceptionSourceLines,
  getProductionException,
  listProductionException,
  updateProductionException
} from '@/api/production/exception'
import { buildAutoFlowNodes, buildAutoProcessingSummary, buildWorkOrderRouteTarget } from './autoProcessingSummary'
import { buildPartOptionsByWorkOrder, buildWorkOrderOptions } from './workOrderSelector'

const props = defineProps({
  pageTitle: { type: String, default: '' },
  pageSubtitle: { type: String, default: '' },
  defaultSourceType: { type: String, default: '' },
  fixedSourceType: { type: String, default: '' },
  lockSourceType: { type: Boolean, default: false },
  defaultRelatedDocType: { type: String, default: '' },
  outsourcingMode: { type: Boolean, default: false },
  processorMode: { type: Boolean, default: false }
})

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const pageTitleText = computed(() => {
  return props.pageTitle || '异常上报'
})

const pageSubtitleText = computed(() => {
  return (
    props.pageSubtitle ||
    '统一承接采购、仓库、委外、生产、试模、装配等异常，上报后进入异常中心汇总。'
  )
})

const exceptionAddPerms = computed(() => {
  if (props.outsourcingMode) {
    return ['production:exception:add', 'entrust:exception:list', 'entrust:exception:our']
  }
  return ['production:exception:add']
})

const exceptionHandlePerms = computed(() => {
  if (props.outsourcingMode) {
    return ['production:exception:handle', 'entrust:exception:our']
  }
  return ['production:exception:handle']
})

const addFormSourceTypeOptions = computed(() => {
  if (props.lockSourceType && props.fixedSourceType) {
    return sourceTypeOptions.filter((item) => item.value === props.fixedSourceType)
  }
  return sourceTypeOptions
})

const loading = ref(false)
const saving = ref(false)
const projectLoading = ref(false)
const moldLoading = ref(false)
const partLoading = ref(false)
const filterMoldLoading = ref(false)
const filterPartLoading = ref(false)
const purchaseOrderLoading = ref(false)
const relatedDocLoading = ref(false)
const sourceLineLoading = ref(false)
const ownerUserLoading = ref(false)
const equipmentLoading = ref(false)
const workOrderLoading = ref(false)
const rows = ref([])
const projectRows = ref([])
const moldRows = ref([])
const partRows = ref([])
const filterMoldRows = ref([])
const filterPartRows = ref([])
const purchaseOrderRows = ref([])
const relatedDocRows = reactive({})
const purchasePartRows = ref([])
const sourceLineRows = ref([])
const deptRows = ref([])
const deptOptions = ref([])
const ownerUserOptions = ref([])
const workOrderRows = ref([])
const detailRow = ref(null)
const currentRow = ref(null)
const equipmentOptions = ref([])
const ownerDeptTreeFallbackPlacements = ['bottom-start']
const ownerDeptTreePopperOptions = {
  modifiers: [
    {
      name: 'flip',
      enabled: false
    }
  ]
}
const filterStatus = ref('all')
const filterLevel = ref('')
const filterType = ref('')
const filterSource = ref('')
const filterMoldNo = ref('')
const filterPartNo = ref('')
const addDialogVisible = ref(false)
const addDialogMode = ref('create')
const editingExceptionId = ref()
const actionDialogVisible = ref(false)
const detailVisible = ref(false)
const actionMode = ref('process')
const addFormRef = ref()
const actionFormRef = ref()
const attachmentListVisible = ref(false)
const currentAttachmentList = ref([])
const attachmentPreviewVisible = ref(false)
const attachmentPreviewLoading = ref(false)
const attachmentPreviewTitle = ref('附件预览')
const attachmentPreviewType = ref('')
const attachmentPreviewSheets = ref({})
const attachmentPreviewText = ref('')
const attachmentPreviewUrl = ref('')
const attachmentPreviewTruncated = ref(false)
const attachmentPreviewActiveSheet = ref('')

const typeOptions = [
  { label: '修模改模', value: 'mold_repair_modify', sourceTypes: ['design'] },
  { label: '图纸/版本变更', value: 'design_change', sourceTypes: ['design'] },
  { label: '资料缺失/不一致', value: 'design_data_issue', sourceTypes: ['design'] },
  { label: '采购延期', value: 'purchase_delay', sourceTypes: ['purchase', 'material', 'hardware'] },
  { label: '供应商异常', value: 'supplier_issue', sourceTypes: ['purchase', 'material', 'hardware'] },
  { label: '采购单据异常', value: 'purchase_doc_issue', sourceTypes: ['purchase'] },
  { label: '到货异常', value: 'delivery_exception', sourceTypes: ['warehouse', 'material', 'hardware'] },
  { label: '仓库签收异常', value: 'warehouse_receipt', sourceTypes: ['warehouse'] },
  { label: '入库/复核异常', value: 'warehouse_check_issue', sourceTypes: ['warehouse'] },
  { label: '委外延期', value: 'outsourcing_delay', sourceTypes: ['outsourcing'] },
  { label: '委外质量异常', value: 'outsourcing_quality_issue', sourceTypes: ['outsourcing'] },
  { label: '委外单据异常', value: 'outsourcing_issue', sourceTypes: ['outsourcing'] },
  { label: '机台故障', value: 'machine_fault', sourceTypes: ['production'] },
  { label: '刀具异常', value: 'tool_broken', sourceTypes: ['production'] },
  { label: '刀具不兼容预警', value: 'tool_incompatible', sourceTypes: ['production'] },
  { label: '物料短缺', value: 'material_short', sourceTypes: ['production', 'material', 'hardware'] },
  { label: '工序延期', value: 'delay', sourceTypes: ['production'] },
  { label: '内部质量异常', value: 'quality_issue', sourceTypes: ['quality', 'production'] },
  { label: '装配缺件/干涉', value: 'assembly_issue', sourceTypes: ['assembly'] },
  { label: '试模异常', value: 'trial_issue', sourceTypes: ['trial'] },
  { label: '零件报废', value: 'scrap', sourceTypes: ['scrap_rework'] },
  { label: '零件返修', value: 'rework', sourceTypes: ['scrap_rework'] },
  { label: '人工跟进事项', value: 'manual_followup_issue', sourceTypes: ['manual'] },
  { label: '其他异常', value: 'other_issue', sourceTypes: ['manual', 'design', 'purchase', 'material', 'hardware', 'warehouse', 'outsourcing', 'quality', 'production', 'assembly', 'trial', 'scrap_rework'] }
]

const sourceTypeOptions = [
  { label: '设计/设变', value: 'design', ownerDept: '设计' },
  { label: '采购', value: 'purchase', ownerDept: '采购' },
  { label: '原材料', value: 'material', ownerDept: '采购/仓库' },
  { label: '五金件', value: 'hardware', ownerDept: '采购/仓库' },
  { label: '仓库', value: 'warehouse', ownerDept: '仓库' },
  { label: '委外', value: 'outsourcing', ownerDept: '委外' },
  { label: '品质', value: 'quality', ownerDept: '品质' },
  { label: '加工', value: 'production', ownerDept: '生产/排产' },
  { label: '装配', value: 'assembly', ownerDept: '装配' },
  { label: '试模', value: 'trial', ownerDept: '试模/项目' },
  { label: '报废/返修', value: 'scrap_rework', ownerDept: '生产/排产' },
  { label: '人工跟进', value: 'manual', ownerDept: '项目' }
]

const sourceModuleMap = {
  design: [
    { label: '设计清单', value: '设计清单' },
    { label: '设计上传-修模改模', value: '设计上传-修模改模' },
    { label: '图纸版本', value: '图纸版本' },
    { label: '设变申请', value: '设变申请' }
  ],
  purchase: [
    { label: '采购聊天', value: '采购聊天' },
    { label: '采购单', value: '采购单' },
    { label: '供应商交期', value: '供应商交期' },
    { label: '采购工作台', value: '采购工作台' }
  ],
  material: [
    { label: '原材料采购', value: '原材料采购' },
    { label: '钢料入库', value: '钢料入库' },
    { label: '物料齐套', value: '物料齐套' }
  ],
  hardware: [
    { label: '五金件采购', value: '五金件采购' },
    { label: '五金件入库', value: '五金件入库' },
    { label: '物料齐套', value: '物料齐套' }
  ],
  warehouse: [
    { label: '仓库签收', value: '仓库签收' },
    { label: '入库复核', value: '入库复核' },
    { label: '库存盘点', value: '库存盘点' }
  ],
  outsourcing: [
    { label: '委外订单', value: '委外订单' },
    { label: '委外供应商', value: '委外供应商' },
    { label: '委外回厂', value: '委外回厂' }
  ],
  quality: [
    { label: '品质检验', value: '品质检验' },
    { label: '质量判定', value: '质量判定' },
    { label: '让步接收', value: '让步接收' }
  ],
  production: [
    { label: '加工报工', value: '加工报工' },
    { label: '工单执行', value: '工单执行' },
    { label: '设备点检', value: '设备点检' },
    { label: '排产执行', value: '排产执行' }
  ],
  assembly: [
    { label: '装配现场', value: '装配现场' },
    { label: '装配检验', value: '装配检验' }
  ],
  trial: [
    { label: '试模现场', value: '试模现场' },
    { label: '试模报告', value: '试模报告' }
  ],
  scrap_rework: [
    { label: '报废申请', value: '报废申请' },
    { label: '返修申请', value: '返修申请' },
    { label: '整修单', value: '整修单' }
  ],
  manual: [
    { label: '人工记录', value: '人工记录' },
    { label: '现场反馈', value: '现场反馈' },
    { label: '客户沟通', value: '客户沟通' }
  ]
}

const relatedDocTypeOptions = [
  { label: '采购单', value: 'purchase_order' },
  { label: '采购交付计划', value: 'purchase_delivery_plan' },
  { label: '送货单', value: 'supplier_delivery' },
  { label: '到货签收', value: 'arrival_confirm' },
  { label: '委外单', value: 'outsourcing_order' },
  { label: '委外批次', value: 'outsource_batch' },
  { label: '仓库单据', value: 'warehouse_doc' },
  { label: '零件库存', value: 'part_inventory' },
  { label: '生产工单', value: 'work_order' },
  { label: '报工记录', value: 'work_report' },
  { label: '整修单', value: 'repair_order' },
  { label: '设变单', value: 'design_change' },
  { label: '试模单', value: 'trial_order' },
  { label: '设计上传', value: 'design_upload' },
  { label: '人工记录', value: 'manual_record' }
]

const handleTypeOptions = [
  { label: '人工跟进', value: 'manual_followup' },
  { label: '自动排产', value: 'auto_schedule' },
  { label: '生产工单重排', value: 'work_order_reschedule' }
]

const levelOptions = [
  { label: '紧急', value: 'urgent' },
  { label: '重要', value: 'important' },
  { label: '一般', value: 'normal' }
]

const statusOptions = [
  { label: '待处理', value: 'open' },
  { label: '处理中', value: 'processing' },
  { label: '已关闭', value: 'closed' }
]


const statusFilterOptions = [
  { label: '全部', value: 'all' },
  ...statusOptions
]

const statusPriority = {
  open: 0,
  processing: 1,
  closed: 2
}

const levelPriority = {
  urgent: 0,
  important: 1,
  normal: 2
}

const resourceKeyword = computed(() => {
  const value = route.query.resource
  return typeof value === 'string' ? value.trim() : ''
})
const addTypeOptions = computed(() => {
  return typeOptions.filter((item) => !item.sourceTypes?.length || item.sourceTypes.includes(addForm.sourceType))
})
const sourceModuleOptions = computed(() => {
  return ensureSelectedOption(sourceModuleMap[addForm.sourceType] || sourceModuleMap.manual || [], addForm.sourceModule)
})
const projectOptions = computed(() => {
  return ensureSelectedOption(
    projectRows.value.map((item) => {
      const projectNo = cleanText(item.projectNo ?? item.project_no)
      const projectName = cleanText(item.projectName ?? item.project_name)
      return {
        value: projectNo,
        label: [projectNo, projectName].filter(Boolean).join(' / ') || `ID:${item.id}`,
        id: item.id
      }
    }),
    addForm.projectNo
  )
})
const moldOptions = computed(() => {
  return ensureSelectedOption(
    moldRows.value.map((item) => {
      const moldNo = cleanText(item.moldNo ?? item.mold_no)
      const moldName = cleanText(item.moldName ?? item.mold_name)
      return {
        value: moldNo,
        label: [moldNo, moldName].filter(Boolean).join(' / ') || `ID:${item.id}`,
        id: item.id,
        projectId: item.projectId ?? item.project_id,
        projectNo: cleanText(item.projectNo ?? item.project_no)
      }
    }),
    addForm.moldNo
  )
})
const filterMoldOptions = computed(() => {
  return ensureSelectedOption(
    filterMoldRows.value.map((item) => {
      const moldNo = cleanText(item.moldNo ?? item.mold_no)
      const moldName = cleanText(item.moldName ?? item.mold_name)
      return {
        value: moldNo,
        label: [moldNo, moldName].filter(Boolean).join(' / ') || `ID:${item.id}`,
        id: item.id
      }
    }),
    filterMoldNo.value
  )
})
const filterPartOptions = computed(() => {
  return ensureSelectedOption(uniqueOptions(buildPartOptionsFromRows(filterPartRows.value)), filterPartNo.value)
})
const purchaseOrderOptions = computed(() => {
  return ensureSelectedOption(
    purchaseOrderRows.value.map((item) => {
      const orderNo = cleanText(item.orderNo ?? item.order_no ?? item.purchaseOrderNo ?? item.purchase_order_no)
      const moldNo = cleanText(item.moldNo ?? item.mold_no)
      const projectNo = cleanText(item.projectNo ?? item.project_no)
      return {
        value: orderNo,
        label: [orderNo, moldNo, projectNo].filter(Boolean).join(' / '),
        id: item.id,
        moldNo,
        projectNo
      }
    }),
    addForm.relatedDocType === 'purchase_order' ? addForm.relatedDocNo : ''
  )
})
const relatedDocOptions = computed(() => {
  return ensureSelectedOption(buildRelatedDocOptions(addForm.relatedDocType), addForm.relatedDocNo)
})
const workOrderOptions = computed(() => buildWorkOrderOptions(workOrderRows.value))
const partOptions = computed(() => {
  const merged = [
    ...buildPartOptionsFromRows(partRows.value),
    ...buildPartOptionsByWorkOrder(workOrderRows.value, addForm.workId),
    ...buildPartOptionsFromRows(purchasePartRows.value)
  ]
  return ensureSelectedOption(uniqueOptions(merged), addForm.partId)
})
const currentAttachmentPreviewSheet = computed(
  () => attachmentPreviewSheets.value?.[attachmentPreviewActiveSheet.value] || { columns: [], data: [], total: 0, truncated: false }
)

const addForm = reactive(createEmptyAddForm())
const actionForm = reactive(createEmptyActionForm())

const addRules = {
  sourceType: [{ required: true, message: '请选择异常环节', trigger: 'change' }],
  type: [{ required: true, message: '请选择异常类型', trigger: 'change' }],
  level: [{ required: true, message: '请选择严重程度', trigger: 'change' }],
  handleType: [{ required: true, message: '请选择处理方式', trigger: 'change' }],
  ownerDept: [{ required: true, message: '请选择责任部门', trigger: 'change' }],
  ownerUser: [{ required: true, message: '请选择责任人', trigger: 'change' }],
  'machineFaultDetail.resourceId': [{ required: true, message: '请选择故障设备', trigger: 'change' }],
  'machineFaultDetail.faultStartTime': [{ required: true, message: '请选择故障开始时间', trigger: 'change' }],
  'machineFaultDetail.faultEndTime': [{ required: true, message: '请选择故障结束时间', trigger: 'change' }],
  description: [{ required: true, message: '请输入异常描述', trigger: 'blur' }]
}

const actionRules = {
  handler: [{ required: true, message: '请输入处理人', trigger: 'blur' }],
  resolution: [{ required: true, message: '请输入处理说明', trigger: 'blur' }]
}

const activeCount = computed(() => rows.value.filter((item) => item.status !== 'closed').length)
const openCount = computed(() => rows.value.filter((item) => item.status === 'open').length)
const processingCount = computed(() => rows.value.filter((item) => item.status === 'processing').length)
const closedCount = computed(() => rows.value.filter((item) => item.status === 'closed').length)

const filteredRows = computed(() => {
  let list = [...rows.value]

  if (filterStatus.value && filterStatus.value !== 'all') {
    list = list.filter((item) => item.status === filterStatus.value)
  }

  if (filterLevel.value) {
    list = list.filter((item) => item.level === filterLevel.value)
  }

  if (filterType.value) {
    list = list.filter((item) => item.type === filterType.value)
  }

  if (filterSource.value) {
    list = list.filter((item) => item.sourceType === filterSource.value)
  }

  if (filterMoldNo.value) {
    const moldNo = cleanText(filterMoldNo.value)
    list = list.filter((item) => formatExceptionMoldNo(item).includes(moldNo))
  }

  if (filterPartNo.value) {
    const partNo = cleanText(filterPartNo.value)
    list = list.filter((item) => formatExceptionPartNo(item).includes(partNo))
  }

  if (resourceKeyword.value) {
    list = list.filter((item) => String(item.affectedResource || '').includes(resourceKeyword.value))
  }

  const sortedList = list.sort((left, right) => {
    const timeDiff = new Date(right.createdAt || 0) - new Date(left.createdAt || 0)
    if (timeDiff !== 0) return timeDiff
    return Number(right.id || 0) - Number(left.id || 0)
  })

  return sortedList.map((item, index) => ({
    ...item,
    displayNo: sortedList.length - index
  }))
})

const actionDialogTitle = computed(() => (actionMode.value === 'close' ? '关闭异常' : '处理异常'))
const addDialogTitle = computed(() => (addDialogMode.value === 'edit' ? '修改异常' : '上报异常'))
const addDialogSubmitText = computed(() => (addDialogMode.value === 'edit' ? '保存修改' : '提交'))

function cleanText(value) {
  return String(value ?? '').trim()
}

function uniqueOptions(options = []) {
  const seen = new Set()
  const result = []
  for (const option of options) {
    const value = cleanText(option?.value)
    if (!value || seen.has(value)) continue
    seen.add(value)
    result.push({ ...option, value })
  }
  return result
}

function ensureSelectedOption(options = [], selectedValue = '') {
  const normalizedValue = cleanText(selectedValue)
  if (!normalizedValue || options.some((item) => cleanText(item.value) === normalizedValue)) {
    return options
  }
  return [{ label: normalizedValue, value: normalizedValue }, ...options]
}

const relatedDocLoaders = {
  purchase_order: listPurchaseOrder,
  purchase_delivery_plan: listPurchaseDeliveryPlan,
  supplier_delivery: listPurchaseSupplierDelivery,
  arrival_confirm: listPurchaseArrivalConfirm,
  outsourcing_order: listOutsourceOrder,
  outsource_batch: listOutsourceBatch,
  work_order: listWorkOrder,
  repair_order: listRepair,
  design_change: listDesignChange,
  trial_order: listTrialMold
}

function hasRelatedDocOptions(docType) {
  return Boolean(relatedDocLoaders[cleanText(docType)])
}

function relatedDocRowsOf(docType) {
  const normalizedType = cleanText(docType)
  if (normalizedType === 'purchase_order') return purchaseOrderRows.value
  if (normalizedType === 'work_order') return workOrderRows.value
  return relatedDocRows[normalizedType] || []
}

function relatedDocNoOf(row = {}, docType = addForm.relatedDocType) {
  const normalizedType = cleanText(docType)
  const fieldMap = {
    purchase_order: ['orderNo', 'order_no', 'purchaseOrderNo', 'purchase_order_no'],
    purchase_delivery_plan: ['planNo', 'plan_no', 'externalOrderNo', 'external_order_no', 'deliveryNo', 'delivery_no'],
    supplier_delivery: ['deliveryNo', 'delivery_no'],
    arrival_confirm: ['arrivalConfirmNo', 'arrival_confirm_no', 'deliveryNo', 'delivery_no'],
    outsourcing_order: ['orderNo', 'order_no', 'outsourceOrderNo', 'outsource_order_no'],
    outsource_batch: ['batchNo', 'batch_no', 'orderNo', 'order_no'],
    work_order: ['orderNo', 'order_no', 'workOrderNo', 'work_order_no'],
    work_report: ['reportNo', 'report_no', 'orderNo', 'order_no'],
    repair_order: ['repairNo', 'repair_no'],
    design_change: ['changeNo', 'change_no'],
    trial_order: ['trialNo', 'trial_no']
  }
  const fields = fieldMap[normalizedType] || ['docNo', 'doc_no', 'orderNo', 'order_no', 'no']
  for (const field of fields) {
    const value = cleanText(row[field])
    if (value) return value
  }
  return ''
}

function relatedDocLabelParts(row = {}, docType = addForm.relatedDocType) {
  const normalizedType = cleanText(docType)
  const docNo = relatedDocNoOf(row, normalizedType)
  const commonParts = [
    docNo,
    cleanText(row.moldNo ?? row.mold_no),
    cleanText(row.partNo ?? row.part_no),
    cleanText(row.projectNo ?? row.project_no)
  ]
  if (normalizedType === 'purchase_order') {
    return [docNo, cleanText(row.moldNo ?? row.mold_no), cleanText(row.projectNo ?? row.project_no)]
  }
  if (['supplier_delivery', 'arrival_confirm'].includes(normalizedType)) {
    return [
      docNo,
      cleanText(row.purchaseOrderNo ?? row.purchase_order_no),
      cleanText(row.partnerName ?? row.partner_name)
    ]
  }
  if (normalizedType === 'purchase_delivery_plan') {
    return [docNo, cleanText(row.purchaseOrderNo ?? row.purchase_order_no), cleanText(row.supplierName ?? row.supplier_name)]
  }
  if (['outsourcing_order', 'outsource_batch'].includes(normalizedType)) {
    return [docNo, cleanText(row.moldNo ?? row.mold_no), cleanText(row.supplierName ?? row.supplier_name)]
  }
  if (normalizedType === 'work_order') {
    return [
      docNo,
      cleanText(row.moldNo ?? row.mold_no),
      cleanText(row.partNo ?? row.part_no),
      cleanText(row.operationName ?? row.operation_name)
    ]
  }
  if (normalizedType === 'repair_order') {
    return [docNo, cleanText(row.moldNo ?? row.mold_no), cleanText(row.partNo ?? row.part_no)]
  }
  if (normalizedType === 'design_change') {
    return [docNo, cleanText(row.projectNo ?? row.project_no), cleanText(row.changeTitle ?? row.change_title ?? row.title)]
  }
  if (normalizedType === 'trial_order') {
    return [docNo, cleanText(row.moldNo ?? row.mold_no), cleanText(row.trialType ?? row.trial_type)]
  }
  return commonParts
}

function buildRelatedDocOptions(docType) {
  const normalizedType = cleanText(docType)
  if (normalizedType === 'work_order') {
    return buildWorkOrderOptions(workOrderRows.value)
  }
  const rows = normalizedType === 'purchase_order' ? purchaseOrderRows.value : relatedDocRowsOf(normalizedType)
  return uniqueOptions(
    rows
      .map((item) => {
        const value = relatedDocNoOf(item, normalizedType)
        return {
          value,
          label: relatedDocLabelParts(item, normalizedType).filter(Boolean).join(' / ') || value,
          id: item.id
        }
      })
      .filter((item) => item.value)
  )
}

function buildPartOptionsFromRows(rows = []) {
  return rows
    .map((item) => {
      const partNo = cleanText(item.partNo ?? item.part_no ?? item.partId ?? item.part_id ?? item.materialNo ?? item.material_no)
      const partName = cleanText(item.partName ?? item.part_name ?? item.materialName ?? item.material_name)
      return {
        value: partNo,
        label: [partNo, partName].filter(Boolean).join(' / ') || partNo,
        id: item.id ?? item.partId ?? item.part_id,
        moldNo: cleanText(item.moldNo ?? item.mold_no)
      }
    })
    .filter((item) => item.value)
}

function findProjectByNo(projectNo) {
  const normalized = cleanText(projectNo)
  return projectRows.value.find((item) => cleanText(item.projectNo ?? item.project_no) === normalized)
}

function findMoldByNo(moldNo) {
  const normalized = cleanText(moldNo)
  return moldRows.value.find((item) => cleanText(item.moldNo ?? item.mold_no) === normalized)
}

function findFilterMoldByNo(moldNo) {
  const normalized = cleanText(moldNo)
  return filterMoldRows.value.find((item) => cleanText(item.moldNo ?? item.mold_no) === normalized)
}

function findPurchaseOrderByNo(orderNo) {
  const normalized = cleanText(orderNo)
  return purchaseOrderRows.value.find((item) => cleanText(item.orderNo ?? item.order_no ?? item.purchaseOrderNo ?? item.purchase_order_no) === normalized)
}

function findRelatedDocByNo(docType, docNo) {
  const normalizedType = cleanText(docType)
  const normalizedNo = cleanText(docNo)
  return relatedDocRowsOf(normalizedType).find((item) => relatedDocNoOf(item, normalizedType) === normalizedNo)
}

function normalizeDept(row = {}) {
  return {
    ...row,
    deptId: row.deptId ?? row.dept_id ?? row.id,
    parentId: row.parentId ?? row.parent_id,
    deptName: row.deptName ?? row.dept_name ?? row.name
  }
}

function buildDeptTree(rows = []) {
  const normalizedRows = rows.map(normalizeDept).filter((item) => item.deptId !== undefined && item.deptName)
  const nodeMap = new Map()
  normalizedRows.forEach((item) => {
    nodeMap.set(item.deptId, { ...item, children: [] })
  })

  const roots = []
  nodeMap.forEach((node) => {
    const parent = nodeMap.get(node.parentId)
    if (parent && parent.deptId !== node.deptId) {
      parent.children.push(node)
    } else {
      roots.push(node)
    }
  })
  return roots
}

function findDeptByName(deptName) {
  const normalized = cleanText(deptName)
  return deptRows.value.map(normalizeDept).find((item) => cleanText(item.deptName) === normalized)
}

function userOptionLabel(item = {}) {
  return [item.nickName ?? item.nick_name, item.userName ?? item.user_name].filter(Boolean).join(' / ')
}

function queryText(...keys) {
  for (const key of keys) {
    const value = route.query[key]
    if (typeof value === 'string' && value.trim()) return value.trim()
  }
  return ''
}

function queryFlag(...keys) {
  const value = queryText(...keys)
  if (!value) return 0
  const normalized = value.toLowerCase()
  if (['1', 'true', 'yes', '是'].includes(normalized)) return 1
  if (['0', 'false', 'no', '否'].includes(normalized)) return 0
  return 0
}

function queryNumber(...keys) {
  const value = queryText(...keys)
  if (!value) return undefined
  const number = Number(value)
  return Number.isFinite(number) ? number : undefined
}

const modalOnlyMode = computed(() => queryFlag('modal_only', 'modalOnly') === 1)

function normalizeDecisionFlag(value) {
  return value === 1 || value === true || value === '1' ? 1 : 0
}

function defaultOwnerDept(sourceType) {
  const defaultDept = sourceTypeOptions.find((item) => item.value === sourceType)?.ownerDept || ''
  const candidates = defaultDept.split('/').map((item) => item.trim()).filter(Boolean)
  return candidates.find((item) => findDeptByName(item)) || candidates[0] || defaultDept
}

function createEmptyAddForm() {
  const sourceType =
    queryText('sourceType', 'source_type') ||
    props.defaultSourceType ||
    (props.lockSourceType ? props.fixedSourceType : '') ||
    'manual'
  const relatedDocType =
    queryText('relatedDocType', 'related_doc_type') || props.defaultRelatedDocType || ''
  const affectedResource =
    queryText('affectedResource', 'affected_resource', 'resource') || resourceKeyword.value
  const machineResourceId =
    queryText('machineResourceId', 'machine_resource_id', 'resourceId', 'resource_id') || affectedResource || undefined
  return {
    sourceType,
    sourceModule: queryText('sourceModule', 'source_module'),
    type: queryText('type', 'exceptionType', 'exception_type'),
    level: queryText('level') || 'normal',
    handleType: queryText('handleType', 'handle_type') || 'manual_followup',
    projectId: queryText('projectId', 'project_id'),
    projectNo: queryText('projectNo', 'project_no'),
    moldId: queryText('moldId', 'mold_id'),
    moldNo: queryText('moldNo', 'mold_no'),
    drawingNo: queryText('drawingNo', 'drawing_no'),
    drawingVersion: queryText('drawingVersion', 'drawing_version'),
    relatedDocType,
    relatedDocNo: queryText('relatedDocNo', 'related_doc_no', 'order_no'),
    relatedDocId: undefined,
    relatedDocLineId: undefined,
    affectedQty: queryNumber('affectedQty', 'affected_qty'),
    unit: queryText('unit') || '件',
    batchNo: queryText('batchNo', 'batch_no'),
    objectType: queryText('objectType', 'object_type'),
    objectNo: queryText('objectNo', 'object_no'),
    ownerDept: queryText('ownerDept', 'owner_dept') || defaultOwnerDept(sourceType),
    ownerUser: queryText('ownerUser', 'owner_user'),
    subStatus: queryText('subStatus', 'sub_status'),
    needRepair: queryFlag('needRepair', 'need_repair'),
    needRemold: queryFlag('needRemold', 'need_remold'),
    needPlan: queryFlag('needPlan', 'need_plan'),
    workOrderId: undefined,
    workId: queryText('workId', 'work_id'),
    partId: queryText('partNo', 'partId', 'part_id', 'part_no'),
    affectedResource,
    attachments: '',
    machineFaultDetail: {
      resourceId: machineResourceId,
      faultStartTime: queryText('faultStartTime', 'fault_start_time'),
      faultEndTime: queryText('faultEndTime', 'fault_end_time'),
      remark: queryText('faultRemark', 'fault_remark')
    },
    description: queryText('description', 'desc'),
    estHours: queryNumber('estHours', 'est_hours')
  }
}

function dataOf(response) {
  return response?.data ?? response?.result ?? response ?? {}
}

function parseAttachmentList(value) {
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
        const name = item.name || item.fileName || item.file_name || extractFileName(url)
        return url || name ? { name: name || extractFileName(url), url } : null
      }
      const url = String(item).trim()
      return url ? { name: extractFileName(url), url } : null
    })
    .filter(Boolean)
}

function extractFileName(value) {
  if (!value) {
    return ''
  }
  const normalized = String(value).split('?')[0].replace(/\\/g, '/')
  return decodeURIComponent(normalized.substring(normalized.lastIndexOf('/') + 1))
}

function resolveAttachmentUrl(url) {
  if (!url) {
    return ''
  }
  if (/^https?:\/\//i.test(url)) {
    return url
  }
  const baseUrl = import.meta.env.VITE_APP_BASE_API || ''
  if (!baseUrl) {
    return url
  }
  return url.startsWith('/') ? `${baseUrl}${url}` : `${baseUrl}/${url}`
}

function openAttachment(attachment) {
  const targetUrl = resolveAttachmentUrl(attachment?.url)
  if (!targetUrl) {
    return false
  }
  const link = document.createElement('a')
  link.href = targetUrl
  link.target = '_blank'
  link.rel = 'noopener noreferrer'
  link.style.display = 'none'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  return true
}

function getAttachmentExtension(attachment) {
  const fileName = extractFileName(attachment?.name || attachment?.url || '')
  const dotIndex = fileName.lastIndexOf('.')
  return dotIndex >= 0 ? fileName.substring(dotIndex + 1).toLowerCase() : ''
}

function canPreviewAttachment(attachment) {
  return ['xls', 'xlsx', 'csv', 'txt', 'log', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg'].includes(getAttachmentExtension(attachment))
}

function isImageAttachment(attachment) {
  return ['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg'].includes(getAttachmentExtension(attachment))
}

function isPdfAttachment(attachment) {
  return getAttachmentExtension(attachment) === 'pdf'
}

function resetAttachmentPreview() {
  attachmentPreviewType.value = ''
  attachmentPreviewTitle.value = '附件预览'
  attachmentPreviewSheets.value = {}
  attachmentPreviewText.value = ''
  attachmentPreviewUrl.value = ''
  attachmentPreviewTruncated.value = false
  attachmentPreviewActiveSheet.value = ''
}

async function openAttachmentPreview(attachment) {
  const resource = attachment?.url
  if (!resource) {
    ElMessage.warning('暂无可预览附件')
    return false
  }
  if (isImageAttachment(attachment) || isPdfAttachment(attachment)) {
    resetAttachmentPreview()
    attachmentPreviewTitle.value = attachment?.name || extractFileName(resource) || '文件预览'
    attachmentPreviewType.value = isImageAttachment(attachment) ? 'image' : 'pdf'
    attachmentPreviewUrl.value = resolveAttachmentUrl(resource)
    attachmentPreviewVisible.value = Boolean(attachmentPreviewUrl.value)
    if (!attachmentPreviewVisible.value) {
      return openAttachment(attachment)
    }
    return true
  }
  attachmentPreviewLoading.value = true
  resetAttachmentPreview()
  try {
    const previewResult = dataOf(await previewRepairAttachment(resource))
    if (!previewResult?.type || previewResult.type === 'direct') {
      return openAttachment({
        ...attachment,
        url: previewResult?.url || resource
      })
    }
    attachmentPreviewTitle.value = previewResult.name || extractFileName(resource) || '附件预览'
    attachmentPreviewType.value = previewResult.type
    if (previewResult.type === 'excel') {
      attachmentPreviewSheets.value = previewResult.sheets || {}
      attachmentPreviewActiveSheet.value = Object.keys(attachmentPreviewSheets.value)[0] || ''
    } else if (previewResult.type === 'text') {
      attachmentPreviewText.value = previewResult.content || ''
      attachmentPreviewTruncated.value = Boolean(previewResult.truncated)
    }
    attachmentPreviewVisible.value = true
    return true
  } catch (error) {
    ElMessage.warning(error?.message || '附件预览失败，已为你切换到直接打开')
    return openAttachment(attachment)
  } finally {
    attachmentPreviewLoading.value = false
  }
}

async function viewAttachments(attachments) {
  const attachmentList = parseAttachmentList(attachments)
  if (!attachmentList.length) {
    ElMessage.warning('暂无可查看附件')
    return
  }
  currentAttachmentList.value = attachmentList
  attachmentListVisible.value = true
}

async function previewAttachment(attachment) {
  if (canPreviewAttachment(attachment)) {
    await openAttachmentPreview(attachment)
    return
  }
  if (!openAttachment(attachment)) {
    const fallbackUrl = resolveAttachmentUrl(attachment?.url)
    if (!fallbackUrl) {
      ElMessage.warning('该附件类型暂不支持预览')
      return
    }
    window.location.href = fallbackUrl
  }
}

function downloadAttachment(attachment) {
  const url = resolveAttachmentUrl(attachment?.url)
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
  ElMessage.success('开始下载附件')
}

function createEmptyActionForm() {
  return {
    handler: userStore.nickName || userStore.name || '',
    resolution: ''
  }
}

function normalizeMachineFaultDetail(detail) {
  if (!detail) return null
  return {
    id: detail.id,
    exceptionId: detail.exceptionId ?? detail.exception_id,
    resourceId: detail.resourceId ?? detail.resource_id ?? '',
    resourceName: detail.resourceName ?? detail.resource_name ?? '',
    faultStartTime: detail.faultStartTime ?? detail.fault_start_time,
    faultEndTime: detail.faultEndTime ?? detail.fault_end_time,
    downtimeMinutes: detail.downtimeMinutes ?? detail.downtime_minutes,
    remark: detail.remark || '',
    createdAt: detail.createdAt ?? detail.created_at,
    updatedAt: detail.updatedAt ?? detail.updated_at
  }
}

function normalizeRow(row) {
  const normalized = {
    id: row.id,
    type: row.type || '',
    level: row.level || 'normal',
    sourceType: row.sourceType ?? row.source_type ?? 'manual',
    sourceModule: row.sourceModule ?? row.source_module ?? '',
    projectNo: row.projectNo ?? row.project_no ?? '',
    moldNo: row.moldNo ?? row.mold_no ?? '',
    drawingNo: row.drawingNo ?? row.drawing_no ?? '',
    drawingVersion: row.drawingVersion ?? row.drawing_version ?? '',
    relatedDocType: row.relatedDocType ?? row.related_doc_type ?? '',
    relatedDocNo: row.relatedDocNo ?? row.related_doc_no ?? '',
    relatedDocId: row.relatedDocId ?? row.related_doc_id,
    relatedDocLineId: row.relatedDocLineId ?? row.related_doc_line_id,
    affectedQty: row.affectedQty ?? row.affected_qty,
    unit: row.unit ?? '件',
    batchNo: row.batchNo ?? row.batch_no ?? '',
    objectType: row.objectType ?? row.object_type ?? '',
    objectNo: row.objectNo ?? row.object_no ?? '',
    ownerDept: row.ownerDept ?? row.owner_dept ?? '',
    ownerUser: row.ownerUser ?? row.owner_user ?? '',
    subStatus: row.subStatus ?? row.sub_status ?? '',
    needRepair: normalizeDecisionFlag(row.needRepair ?? row.need_repair),
    needRemold: normalizeDecisionFlag(row.needRemold ?? row.need_remold),
    needPlan: normalizeDecisionFlag(row.needPlan ?? row.need_plan),
    workOrderId: row.workOrderId ?? row.work_order_id,
    workId: row.workId ?? row.work_id ?? '',
    partId: row.partNo ?? row.part_no ?? row.partId ?? row.part_id ?? '',
    affectedResource: row.affectedResource ?? row.affected_resource ?? '',
    attachments: row.attachments ?? '',
    description: row.description || '',
    estHours: row.estHours ?? row.est_hours,
    handleType: row.handleType ?? row.handle_type ?? 'manual_followup',
    status: row.status || 'open',
    handler: row.handler || '',
    resolution: row.resolution || '',
    machineFaultDetail: normalizeMachineFaultDetail(row.machineFaultDetail ?? row.machine_fault_detail),
    createdAt: row.createdAt ?? row.created_at,
    closedAt: row.closedAt ?? row.closed_at,
    lastmodified: row.lastmodified
  }
  normalized.autoProcessingSummary = buildAutoProcessingSummary(normalized)
  normalized.autoFlowNodes = buildAutoFlowNodes(normalized)
  return normalized
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === value)?.label || value || '-'
}

function levelLabel(value) {
  return levelOptions.find((item) => item.value === value)?.label || value || '-'
}

function handleTypeLabel(value) {
  return handleTypeOptions.find((item) => item.value === value)?.label || value || '-'
}

function sourceTypeLabel(value) {
  return sourceTypeOptions.find((item) => item.value === value)?.label || value || '-'
}

function relatedDocTypeLabel(value) {
  return relatedDocTypeOptions.find((item) => item.value === value)?.label || value || ''
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === value)?.label || value || '-'
}

function levelTagType(value) {
  return { urgent: 'danger', important: 'warning', normal: 'primary' }[value] || 'info'
}

function statusTagType(value) {
  return { open: 'danger', processing: 'warning', closed: 'success' }[value] || 'info'
}

function autoResultTagType(summary) {
  if (!summary) return 'info'
  return {
    success: 'success',
    warning: 'warning',
    danger: 'danger',
    info: 'info'
  }[summary.tone] || 'info'
}

function autoSummaryAlertType(summary) {
  if (!summary) return 'info'
  return {
    success: 'success',
    warning: 'warning',
    danger: 'error',
    info: 'info'
  }[summary.tone] || 'info'
}

function formatDateTime(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-' : '-'
}

function formatHours(value, suffix = '') {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)}${suffix}`
}

function formatPartIdDisplay(value) {
  const normalized = String(value || '').trim()
  if (!normalized) return '-'
  const parsed = parseMoldPartNo(normalized)
  if (parsed.partNo) return parsed.partNo
  const segments = normalized.split('-').filter(Boolean)
  if (segments.length >= 2) {
    return segments.slice(-2).join('-')
  }
  return normalized
}

function parseMoldPartNo(value) {
  const normalized = cleanText(value)
  if (!normalized) {
    return { moldNo: '', partNo: '' }
  }
  const match = normalized.match(/^(.+[-.]P\d+)-(.+)$/i)
  if (match) {
    return {
      moldNo: match[1],
      partNo: match[2]
    }
  }
  return { moldNo: '', partNo: normalized }
}

function formatRelatedDoc(row = {}) {
  const docNo = row.relatedDocNo || row.workId || ''
  if (!docNo) return '-'
  const label = relatedDocTypeLabel(row.relatedDocType) || (row.workId ? '生产工单' : '')
  return [label, docNo].filter(Boolean).join(' / ')
}

function formatSourceDoc(row = {}) {
  return formatRelatedDoc(row)
}

function findWorkOrderRowByNo(workId) {
  const normalized = cleanText(workId)
  return workOrderRows.value.find((item) => cleanText(item.orderNo ?? item.order_no) === normalized)
}

function resolveMoldNo(row = {}) {
  const workOrderRow = findWorkOrderRowByNo(row.workId)
  return cleanText(row.moldNo) || parseMoldPartNo(row.partId).moldNo || cleanText(workOrderRow?.moldNo ?? workOrderRow?.mold_no)
}

function formatExceptionMoldNo(row = {}) {
  return resolveMoldNo(row) || '-'
}

function formatExceptionPartNo(row = {}) {
  return formatPartIdDisplay(row.partId)
}

function formatAffectedQty(row = {}) {
  const value = row.affectedQty
  if (value === null || value === undefined || value === '') return '-'
  const number = Number(value)
  const text = Number.isFinite(number) ? String(Number(number.toFixed(3))) : String(value)
  return `${text}${row.unit || '件'}`
}

function sourceLineLabel(item = {}) {
  const qtyText = item.qty === null || item.qty === undefined ? '数量未确认' : `${item.qty}${item.unit || '件'}`
  return [item.docNo, item.moldNo, item.partNo, item.partName, qtyText, item.statusLabel].filter(Boolean).join(' / ')
}

function formatExceptionObject(row = {}) {
  const partNo = formatPartIdDisplay(row.partId)
  const parts = [
    resolveMoldNo(row),
    partNo === '-' ? '' : partNo
  ].filter(Boolean)
  return parts.join(' / ') || row.affectedResource || '-'
}

function boolLabel(value) {
  if (value === 1 || value === true || value === '1') return '是'
  if (value === 0 || value === false || value === '0') return '否'
  return '否'
}

function hasDecision(row = {}) {
  return [row.needRepair, row.needRemold, row.needPlan].some((value) => value === 1 || value === true || value === '1')
}

function formatFaultDevice(row = {}) {
  if (row.type !== 'machine_fault') {
    return '-'
  }
  return (
    row.machineFaultDetail?.resourceName ||
    row.machineFaultDetail?.resourceId ||
    row.affectedResource ||
    '-'
  )
}

async function loadEquipmentOptions() {
  equipmentLoading.value = true
  try {
    const response = await listEquipment({
      pageNum: 1,
      pageSize: 500,
      status: 1
    })
    equipmentOptions.value = (response.rows || []).map((item) => {
      const value = String(item.id ?? item.equipmentCode ?? '')
      const equipmentCode = item.equipmentCode || value
      const equipmentName = item.equipmentName || item.equipment_name || ''
      return {
        value,
        equipmentCode,
        equipmentName,
        label: equipmentName ? `${equipmentCode} / ${equipmentName}` : equipmentCode
      }
    })
  } finally {
    equipmentLoading.value = false
  }
}

async function loadWorkOrderOptions() {
  workOrderLoading.value = true
  try {
    const response = await listWorkOrder({
      pageNum: 1,
      pageSize: 1000
    })
    workOrderRows.value = response.rows || []
  } finally {
    workOrderLoading.value = false
  }
}

async function loadDeptOptions() {
  try {
    const response = await listDept({ status: '0' })
    deptRows.value = response.data || []
    deptOptions.value = buildDeptTree(deptRows.value)
  } catch {
    deptRows.value = []
    deptOptions.value = []
  }
}

async function loadOwnerUserOptions(ownerDept = addForm.ownerDept) {
  ownerUserOptions.value = []
  const dept = findDeptByName(ownerDept)
  if (!dept?.deptId) {
    return
  }
  ownerUserLoading.value = true
  try {
    const response = await listUser({ pageNum: 1, pageSize: 1000, deptId: dept.deptId, status: '0' })
    ownerUserOptions.value = (response.rows || []).map((item) => {
      const value = cleanText(item.nickName ?? item.nick_name ?? item.userName ?? item.user_name)
      return {
        value,
        label: userOptionLabel(item) || value,
        userId: item.userId ?? item.user_id
      }
    }).filter((item) => item.value)
  } catch {
    ownerUserOptions.value = []
  } finally {
    ownerUserLoading.value = false
  }
}

async function loadProjectOptions() {
  projectLoading.value = true
  try {
    const response = await listProject({ pageNum: 1, pageSize: 1000 })
    projectRows.value = response.rows || []
  } catch {
    projectRows.value = []
  } finally {
    projectLoading.value = false
  }
}

async function loadMoldOptions(projectId = addForm.projectId) {
  moldLoading.value = true
  try {
    const params = { pageNum: 1, pageSize: 1000 }
    if (projectId) params.projectId = projectId
    const response = await listMold(params)
    moldRows.value = response.rows || []
  } catch {
    moldRows.value = []
  } finally {
    moldLoading.value = false
  }
}

async function loadFilterMoldOptions() {
  filterMoldLoading.value = true
  try {
    const response = await listMold({ pageNum: 1, pageSize: 1000 })
    filterMoldRows.value = response.rows || []
  } finally {
    filterMoldLoading.value = false
  }
}

async function loadPartOptionsByMold(moldId = addForm.moldId) {
  if (!moldId) {
    partRows.value = []
    return
  }
  partLoading.value = true
  try {
    const response = await listPart({ pageNum: 1, pageSize: 1000, moldId })
    partRows.value = response.rows || []
  } finally {
    partLoading.value = false
  }
}

async function loadFilterPartOptionsByMoldNo(moldNo = filterMoldNo.value) {
  const mold = findFilterMoldByNo(moldNo)
  if (!mold?.id) {
    filterPartRows.value = []
    return
  }
  filterPartLoading.value = true
  try {
    const response = await listPart({ pageNum: 1, pageSize: 1000, moldId: mold.id })
    filterPartRows.value = response.rows || []
  } finally {
    filterPartLoading.value = false
  }
}

async function loadPurchaseOrderOptions() {
  purchaseOrderLoading.value = true
  try {
    const response = await listPurchaseOrder({ pageNum: 1, pageSize: 1000 })
    purchaseOrderRows.value = response.rows || []
  } finally {
    purchaseOrderLoading.value = false
  }
}

async function loadRelatedDocOptions(docType = addForm.relatedDocType, force = false) {
  const normalizedType = cleanText(docType)
  const loader = relatedDocLoaders[normalizedType]
  if (!loader) return
  if (!force && relatedDocRowsOf(normalizedType).length) return

  if (normalizedType === 'purchase_order') {
    await loadPurchaseOrderOptions()
    return
  }
  if (normalizedType === 'work_order') {
    await loadWorkOrderOptions()
    return
  }

  relatedDocLoading.value = true
  try {
    const response = await loader({ pageNum: 1, pageSize: 1000 })
    relatedDocRows[normalizedType] = response.rows || response.data?.rows || response.data || []
  } finally {
    relatedDocLoading.value = false
  }
}

function clearSourceLineBinding() {
  addForm.relatedDocId = undefined
  addForm.relatedDocLineId = undefined
  sourceLineRows.value = []
}

function applySourceLineToForm(line) {
  if (!line) return
  addForm.relatedDocId = line.docId ?? undefined
  addForm.relatedDocLineId = line.lineId ?? undefined
  if (line.moldNo) addForm.moldNo = line.moldNo
  if (line.partNo) addForm.partId = line.partNo
  if (addForm.affectedQty === undefined || addForm.affectedQty === null || addForm.affectedQty === '') {
    addForm.affectedQty = line.qty ?? undefined
  }
  addForm.unit = line.unit || addForm.unit || '件'
  addForm.batchNo = line.batchNo || addForm.batchNo || ''
  addForm.objectType = addForm.objectType || 'part'
  addForm.objectNo = addForm.objectNo || addForm.partId || addForm.moldNo || ''
}

async function refreshSourceLines(autoPick = true) {
  const relatedDocType = cleanText(addForm.relatedDocType)
  const relatedDocNo = cleanText(addForm.relatedDocNo)
  if (!relatedDocType || !relatedDocNo) {
    clearSourceLineBinding()
    return
  }
  sourceLineLoading.value = true
  try {
    const response = await getExceptionSourceLines({
      sourceType: addForm.sourceType || undefined,
      sourceModule: addForm.sourceModule || undefined,
      relatedDocType,
      relatedDocNo,
      moldNo: addForm.moldNo || undefined,
      partNo: addForm.partId || undefined
    })
    sourceLineRows.value = response.data?.lines || []
    const current = sourceLineRows.value.find((item) => item.lineId === addForm.relatedDocLineId)
    if (current) {
      applySourceLineToForm(current)
      return
    }
    if (autoPick && sourceLineRows.value.length === 1) {
      applySourceLineToForm(sourceLineRows.value[0])
    } else if (!sourceLineRows.value.length) {
      addForm.relatedDocId = undefined
      addForm.relatedDocLineId = undefined
    }
  } finally {
    sourceLineLoading.value = false
  }
}

async function hydrateSelectedContext() {
  if (addForm.projectNo && !addForm.projectId) {
    addForm.projectId = findProjectByNo(addForm.projectNo)?.id
  }
  await loadMoldOptions(addForm.projectId)
  if (addForm.moldNo && !addForm.moldId) {
    addForm.moldId = findMoldByNo(addForm.moldNo)?.id
  }
  await Promise.all([loadPartOptionsByMold(addForm.moldId), loadOwnerUserOptions(addForm.ownerDept)])
  await refreshSourceLines(false)
}

async function handleProjectNoChange(value) {
  const project = findProjectByNo(value)
  addForm.projectId = project?.id
  addForm.projectNo = cleanText(value)
  addForm.moldNo = ''
  addForm.moldId = undefined
  addForm.partId = ''
  partRows.value = []
  await loadMoldOptions(addForm.projectId)
}

async function handleFilterMoldNoChange(value) {
  filterMoldNo.value = cleanText(value)
  filterPartNo.value = ''
  await loadFilterPartOptionsByMoldNo(filterMoldNo.value)
}

async function handleFilterMoldNoClear() {
  filterMoldNo.value = ''
  filterPartNo.value = ''
  filterPartRows.value = []
  await loadData()
}

async function handleFilterPartNoClear() {
  filterPartNo.value = ''
  await loadData()
}

async function handleMoldNoChange(value) {
  const mold = findMoldByNo(value)
  addForm.moldNo = cleanText(value)
  addForm.moldId = mold?.id

  const projectNo = cleanText(mold?.projectNo ?? mold?.project_no)
  if (projectNo) {
    addForm.projectNo = projectNo
    addForm.projectId = mold?.projectId ?? mold?.project_id ?? findProjectByNo(projectNo)?.id
  }

  addForm.partId = ''
  await loadPartOptionsByMold(addForm.moldId)
  await refreshSourceLines(false)
}

async function handlePartNoChange(value) {
  addForm.partId = cleanText(value)
  addForm.objectNo = addForm.partId || addForm.objectNo
  await refreshSourceLines()
}

async function handleRelatedDocTypeChange(value) {
  clearSourceLineBinding()
  addForm.relatedDocNo = ''
  addForm.workOrderId = undefined
  if (value !== 'work_order') {
    addForm.workId = ''
  }
  purchasePartRows.value = []
  await loadRelatedDocOptions(value)
  await refreshSourceLines(false)
}

async function handleRelatedDocNoChange(value) {
  addForm.relatedDocNo = cleanText(value)
  const docType = cleanText(addForm.relatedDocType)
  if (docType === 'purchase_order') {
    await handlePurchaseOrderChange(value)
    return
  }
  if (docType === 'work_order') {
    await handleWorkOrderChange(value)
    if (addForm.relatedDocType !== 'work_order') {
      addForm.relatedDocType = 'work_order'
    }
    addForm.relatedDocNo = cleanText(value)
    return
  }
  const selectedDoc = findRelatedDocByNo(docType, value)
  await applyRelatedDocContext(selectedDoc, docType)
  await refreshSourceLines()
}

async function handleRelatedDocNoVisibleChange(visible) {
  if (visible) {
    await loadRelatedDocOptions(addForm.relatedDocType)
  }
}

function handleSourceLineChange(value) {
  const selected = sourceLineRows.value.find((item) => item.lineId === value)
  applySourceLineToForm(selected)
}

async function handleOwnerDeptChange(value) {
  addForm.ownerDept = cleanText(value)
  addForm.ownerUser = ''
  await loadOwnerUserOptions(addForm.ownerDept)
}

async function applyPurchaseOrderContext(order) {
  if (!order) return
  const projectNo = cleanText(order.projectNo ?? order.project_no)
  const moldNo = cleanText(order.moldNo ?? order.mold_no)
  if (projectNo) {
    addForm.projectNo = projectNo
    addForm.projectId = findProjectByNo(projectNo)?.id
  }
  if (moldNo) {
    if (!moldRows.value.some((item) => cleanText(item.moldNo ?? item.mold_no) === moldNo)) {
      await loadMoldOptions(addForm.projectId)
    }
    addForm.moldNo = moldNo
    addForm.moldId = findMoldByNo(moldNo)?.id
    await loadPartOptionsByMold(addForm.moldId)
  }
}

async function applyRelatedDocContext(row, docType = addForm.relatedDocType) {
  if (!row) return
  const projectNo = cleanText(row.projectNo ?? row.project_no)
  const moldNo = cleanText(row.moldNo ?? row.mold_no)
  const partNo = cleanText(row.partNo ?? row.part_no ?? row.materialNo ?? row.material_no)
  const batchNo = cleanText(row.batchNo ?? row.batch_no)

  if (projectNo) {
    addForm.projectNo = projectNo
    addForm.projectId = findProjectByNo(projectNo)?.id
  }
  if (moldNo) {
    if (!moldRows.value.some((item) => cleanText(item.moldNo ?? item.mold_no) === moldNo)) {
      await loadMoldOptions(addForm.projectId)
    }
    addForm.moldNo = moldNo
    addForm.moldId = findMoldByNo(moldNo)?.id
    await loadPartOptionsByMold(addForm.moldId)
  }
  if (partNo) {
    addForm.partId = partNo
    addForm.objectType = addForm.objectType || 'part'
    addForm.objectNo = partNo
  }
  if (batchNo) {
    addForm.batchNo = batchNo
  }
  if (cleanText(docType) === 'work_order') {
    await handleWorkOrderChange(addForm.relatedDocNo)
  }
}

async function handlePurchaseOrderChange(value) {
  const orderNo = cleanText(value)
  addForm.relatedDocType = 'purchase_order'
  addForm.relatedDocNo = orderNo
  purchasePartRows.value = []
  if (!orderNo) return

  const order = findPurchaseOrderByNo(orderNo)
  await applyPurchaseOrderContext(order)

  if (!order?.id) return
  purchaseOrderLoading.value = true
  try {
    const response = await getPurchaseOrderDetailList(order.id)
    purchasePartRows.value = response.rows || response.data || []
    if (!addForm.partId && purchasePartRows.value.length === 1) {
      const onlyPartNo = buildPartOptionsFromRows(purchasePartRows.value)[0]?.value
      addForm.partId = onlyPartNo || ''
    }
    await refreshSourceLines()
  } finally {
    purchaseOrderLoading.value = false
  }
}

async function handleWorkOrderChange(value) {
  const normalized = String(value || '').trim()
  addForm.workId = normalized
  const selectedWorkOrder = workOrderOptions.value.find((item) => String(item.value || '').trim() === normalized)
  addForm.workOrderId = selectedWorkOrder?.workOrderId ?? undefined
  const selectedRow = workOrderRows.value.find((item) => cleanText(item.orderNo ?? item.order_no) === normalized)
  const projectNo = cleanText(selectedRow?.projectNo ?? selectedRow?.project_no)
  const moldNo = cleanText(selectedRow?.moldNo ?? selectedRow?.mold_no)
  if (projectNo) {
    addForm.projectNo = projectNo
    addForm.projectId = findProjectByNo(projectNo)?.id
  }
  if (moldNo) {
    if (!moldRows.value.some((item) => cleanText(item.moldNo ?? item.mold_no) === moldNo)) {
      await loadMoldOptions(addForm.projectId)
    }
    addForm.moldNo = moldNo
    addForm.moldId = findMoldByNo(moldNo)?.id
    await loadPartOptionsByMold(addForm.moldId)
  }
  if ((!addForm.relatedDocType || addForm.relatedDocType === 'work_order') && normalized) {
    addForm.relatedDocType = 'work_order'
    addForm.relatedDocNo = normalized
  }
  const matchedPartOptions = buildPartOptionsByWorkOrder(workOrderRows.value, normalized)
  if (matchedPartOptions.some((item) => item.value === addForm.partId)) {
    await refreshSourceLines()
    return
  }
  addForm.partId = matchedPartOptions.length === 1 ? matchedPartOptions[0].value : ''
  await refreshSourceLines()
}

function handleMachineFaultEquipmentChange(value) {
  const selected = equipmentOptions.value.find((item) => item.value === value)
  addForm.affectedResource = selected?.label || ''
}

async function handleSourceTypeChange(value) {
  const nextTypeOptions = typeOptions.filter((item) => !item.sourceTypes?.length || item.sourceTypes.includes(value))
  if (!nextTypeOptions.some((item) => item.value === addForm.type)) {
    addForm.type = ''
  }
  const nextSourceModules = sourceModuleMap[value] || []
  if (addForm.sourceModule && !nextSourceModules.some((item) => item.value === addForm.sourceModule)) {
    addForm.sourceModule = ''
  }
  if (!addForm.ownerDept || sourceTypeOptions.some((item) => item.ownerDept === addForm.ownerDept)) {
    addForm.ownerDept = defaultOwnerDept(value)
    addForm.ownerUser = ''
    await loadOwnerUserOptions(addForm.ownerDept)
  }
  if (value === 'purchase' && !addForm.relatedDocType) {
    addForm.relatedDocType = 'purchase_order'
    await loadPurchaseOrderOptions()
  }
  if (value === 'outsourcing' && !addForm.relatedDocType) {
    addForm.relatedDocType = props.defaultRelatedDocType || 'outsourcing_order'
  }
}

async function loadData() {
  loading.value = true
  try {
    const response = await listProductionException({
      limit: 200,
      activeOnly: 0,
      status: filterStatus.value && filterStatus.value !== 'all' ? filterStatus.value : undefined,
      level: filterLevel.value || undefined,
      type: filterType.value || undefined,
      sourceType: filterSource.value || props.fixedSourceType || undefined,
      moldNo: cleanText(filterMoldNo.value) || undefined,
      partNo: cleanText(filterPartNo.value) || undefined
    })
    rows.value = (response.rows || []).map(normalizeRow)
  } finally {
    loading.value = false
  }
}

function resetAddForm() {
  Object.assign(addForm, createEmptyAddForm())
  sourceLineRows.value = []
  addFormRef.value?.clearValidate?.()
}

function buildExceptionPayload() {
  return {
    sourceType: addForm.sourceType,
    sourceModule: addForm.sourceModule || undefined,
    type: addForm.type,
    level: addForm.level,
    handleType: addForm.handleType,
    projectNo: addForm.projectNo || undefined,
    moldNo: addForm.moldNo || undefined,
    drawingNo: addForm.drawingNo || undefined,
    drawingVersion: addForm.drawingVersion || undefined,
    relatedDocType: addForm.relatedDocType || undefined,
    relatedDocNo: addForm.relatedDocNo || undefined,
    relatedDocId: addForm.relatedDocId || undefined,
    relatedDocLineId: addForm.relatedDocLineId || undefined,
    affectedQty: addForm.affectedQty ?? undefined,
    unit: addForm.unit || undefined,
    batchNo: addForm.batchNo || undefined,
    objectType: addForm.objectType || undefined,
    objectNo: addForm.objectNo || undefined,
    ownerDept: addForm.ownerDept || undefined,
    ownerUser: addForm.ownerUser || undefined,
    subStatus: addForm.subStatus || undefined,
    needRepair: normalizeDecisionFlag(addForm.needRepair),
    needRemold: normalizeDecisionFlag(addForm.needRemold),
    needPlan: normalizeDecisionFlag(addForm.needPlan),
    workOrderId: addForm.workOrderId || undefined,
    workId: addForm.workId || undefined,
    partId: addForm.partId || undefined,
    partNo: addForm.partId || undefined,
    affectedResource: addForm.affectedResource || undefined,
    attachments: addForm.attachments || undefined,
    machineFaultDetail:
      addForm.type === 'machine_fault'
        ? {
            resourceId: addForm.machineFaultDetail.resourceId,
            faultStartTime: addForm.machineFaultDetail.faultStartTime,
            faultEndTime: addForm.machineFaultDetail.faultEndTime,
            remark: addForm.machineFaultDetail.remark || undefined
          }
        : undefined,
    description: addForm.description,
    estHours: addForm.estHours
  }
}

function fillAddFormFromRow(row = {}) {
  Object.assign(addForm, createEmptyAddForm(), {
    sourceType: row.sourceType || 'manual',
    sourceModule: row.sourceModule || '',
    type: row.type || '',
    level: row.level || 'normal',
    handleType: row.handleType || 'manual_followup',
    projectNo: row.projectNo || '',
    moldNo: row.moldNo || '',
    drawingNo: row.drawingNo || '',
    drawingVersion: row.drawingVersion || '',
    relatedDocType: row.relatedDocType || '',
    relatedDocNo: row.relatedDocNo || '',
    relatedDocId: row.relatedDocId || undefined,
    relatedDocLineId: row.relatedDocLineId || undefined,
    affectedQty: row.affectedQty ?? undefined,
    unit: row.unit || '件',
    batchNo: row.batchNo || '',
    objectType: row.objectType || '',
    objectNo: row.objectNo || '',
    ownerDept: row.ownerDept || defaultOwnerDept(row.sourceType || 'manual'),
    ownerUser: row.ownerUser || '',
    subStatus: row.subStatus || '',
    needRepair: row.needRepair,
    needRemold: row.needRemold,
    needPlan: row.needPlan,
    workOrderId: row.workOrderId || undefined,
    workId: row.workId || '',
    partId: formatPartIdDisplay(row.partId) === '-' ? '' : formatPartIdDisplay(row.partId),
    affectedResource: row.affectedResource || '',
    attachments: row.attachments || '',
    machineFaultDetail: {
      resourceId: row.machineFaultDetail?.resourceId || '',
      faultStartTime: row.machineFaultDetail?.faultStartTime || '',
      faultEndTime: row.machineFaultDetail?.faultEndTime || '',
      remark: row.machineFaultDetail?.remark || ''
    },
    description: row.description || '',
    estHours: row.estHours
  })
}

function replaceResourceQuery(resource) {
  const nextQuery = { ...route.query }
  if (resource) {
    nextQuery.resource = resource
  } else {
    delete nextQuery.resource
  }
  router.replace({ query: nextQuery })
}

function clearResourceFilter() {
  replaceResourceQuery('')
}

function resetActionForm(row = null) {
  Object.assign(actionForm, createEmptyActionForm())
  if (row?.handler) {
    actionForm.handler = row.handler
  }
  if (row?.resolution && actionMode.value !== 'close') {
    actionForm.resolution = row.resolution
  }
  actionFormRef.value?.clearValidate?.()
}

async function loadAddDialogOptions() {
  const tasks = [loadDeptOptions(), loadProjectOptions()]
  if (props.outsourcingMode) {
    tasks.push(loadMoldOptions())
  } else {
    tasks.push(loadEquipmentOptions(), loadWorkOrderOptions(), loadPurchaseOrderOptions())
  }
  await Promise.all(tasks)
  await loadRelatedDocOptions(addForm.relatedDocType)
}

async function openAddDialog() {
  addDialogMode.value = 'create'
  editingExceptionId.value = undefined
  resetAddForm()
  await loadAddDialogOptions()
  await hydrateSelectedContext()
  addDialogVisible.value = true
}

async function openEditDialog(row) {
  addDialogMode.value = 'edit'
  editingExceptionId.value = row.id
  const response = await getProductionException(row.id)
  const detail = normalizeRow(response.data || row)
  await loadAddDialogOptions()
  fillAddFormFromRow(detail)
  await hydrateSelectedContext()
  addFormRef.value?.clearValidate?.()
  addDialogVisible.value = true
}

async function submitAdd() {
  const valid = await addFormRef.value?.validate().catch(() => false)
  if (!valid) return
  if (addForm.handleType === 'work_order_reschedule' && !String(addForm.workId || '').trim()) {
    ElMessage.warning('处理方式为生产工单重排时必须填写关联工单')
    return
  }

  saving.value = true
  try {
    const payload = buildExceptionPayload()
    if (addDialogMode.value === 'edit') {
      await updateProductionException({
        id: editingExceptionId.value,
        action: 'edit',
        ...payload
      })
      ElMessage.success('异常信息已修改')
    } else {
      await addProductionException(payload)
      ElMessage.success('异常上报成功')
    }
    addDialogVisible.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

async function showDetail(row) {
  const response = await getProductionException(row.id)
  detailRow.value = {
    ...normalizeRow(response.data || {}),
    displayNo: row.displayNo
  }
  detailVisible.value = true
}

function openWorkOrderPage(row) {
  const target = buildWorkOrderRouteTarget(row)
  if (!target) {
    ElMessage.warning('当前异常未关联工单')
    return
  }
  router.push(target)
}

function openActionDialog(row, mode) {
  currentRow.value = row
  actionMode.value = mode
  resetActionForm(row)

  if (mode === 'close' && !actionForm.resolution) {
    actionForm.resolution = row.resolution || '已处理完成'
  }

  actionDialogVisible.value = true
}

async function submitAction() {
  const valid = await actionFormRef.value?.validate().catch(() => false)
  if (!valid || !currentRow.value) return

  saving.value = true
  try {
    await updateProductionException({
      id: currentRow.value.id,
      action: actionMode.value,
      handler: actionForm.handler,
      resolution: actionForm.resolution
    })
    ElMessage.success(actionMode.value === 'close' ? '异常已关闭' : '异常处理已更新')
    actionDialogVisible.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

function handleDelete(row) {
  const exceptionId = row?.id
  if (!exceptionId) {
    return
  }
  ElMessageBox.confirm(`是否确认删除异常记录编号为"${exceptionId}"的数据项？`, '提示', {
    type: 'warning'
  })
    .then(async () => {
      await delProductionException(exceptionId)
      if (detailVisible.value && Number(detailRow.value?.id) === Number(exceptionId)) {
        detailVisible.value = false
        detailRow.value = null
      }
      await loadData()
      ElMessage.success('删除成功')
    })
    .catch(() => {})
}

onMounted(async () => {
  if (modalOnlyMode.value && typeof document !== 'undefined') {
    document.body.classList.add('abnormal-report-modal-only-body')
  }
  filterType.value = queryText('type', 'exceptionType', 'exception_type')
  if (props.fixedSourceType) {
    filterSource.value = props.fixedSourceType
  }
  if (!props.outsourcingMode) {
    loadWorkOrderOptions()
    loadFilterMoldOptions()
  }
  await loadData()
  const exceptionId = queryText('exception_id', 'exceptionId')
  if (exceptionId) {
    const target = rows.value.find((item) => String(item.id) === String(exceptionId))
    if (target) {
      await showDetail(target)
    } else {
      try {
        const response = await getProductionException(exceptionId)
        if (response.data) {
          await showDetail(normalizeRow(response.data))
        }
      } catch {
        // ignore invalid deep-link
      }
    }
  }
  const mode = queryText('mode').toLowerCase()
  const autoOpenCreate = queryFlag('autoOpen', 'auto_open') === 1 || ['create', 'add', 'report'].includes(mode)
  if (!exceptionId && autoOpenCreate) {
    await openAddDialog()
  }
})

onBeforeUnmount(() => {
  if (typeof document !== 'undefined') {
    document.body.classList.remove('abnormal-report-modal-only-body')
  }
})
</script>

<style lang="scss" scoped>
.abnormal-report {
  animation: fade-in 0.24s ease;

  :deep(.el-descriptions__label.el-descriptions__cell.is-bordered-label) {
    width: 120px;
    min-width: 120px;
    white-space: nowrap;
  }

  .toolbar-card,
  .content-card,
  .stat-card {
    border-radius: 16px;
  }

  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }

  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .page-title {
    font-size: 22px;
    font-weight: 700;
    color: #172033;
  }

  .page-subtitle {
    margin-top: 6px;
    font-size: 13px;
    color: #6b7280;
  }

  .stat-row {
    margin-top: 12px;
  }

  .stat-card {
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  }

  .stat-label {
    font-size: 13px;
    color: #6b7280;
  }

  .stat-value {
    margin-top: 8px;
    font-size: 28px;
    font-weight: 700;
  }

  .stat-value.primary {
    color: #2563eb;
  }

  .stat-value.danger {
    color: #dc2626;
  }

  .stat-value.warning {
    color: #d97706;
  }

  .stat-value.success {
    color: #059669;
  }

  .content-card {
    margin-top: 12px;
  }

  .source-doc-cell {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    word-break: break-all;
    line-height: 1.45;
  }

  .attachment-upload-field {
    width: 100%;
  }

  .attachment-format-tip {
    margin-top: 8px;
    color: #909399;
    font-size: 12px;
    line-height: 1.4;
  }

  :deep(.operation-cell .cell) {
    display: flex;
    justify-content: center;
    gap: 6px;
    flex-wrap: wrap;
    padding: 0 4px;
  }

  :deep(.operation-cell .el-button) {
    margin-left: 0;
  }

  .affected-qty-input {
    width: 100%;
    min-width: 150px;
  }

  .affected-qty-input :deep(.el-input__inner) {
    text-align: left;
  }

  .decision-tags {
    display: inline-flex;
    justify-content: center;
    gap: 4px;
    flex-wrap: wrap;
  }

  .muted-text {
    color: #9ca3af;
    font-size: 12px;
  }

  .action-alert {
    margin-bottom: 4px;
  }

  .detail-timeline {
    margin-top: 24px;
  }

  .auto-flow-panel {
    margin-top: 20px;
    padding: 16px;
    border-radius: 14px;
    background: linear-gradient(180deg, #f8fafc 0%, #ffffff 100%);
    border: 1px solid #e5e7eb;
  }

  .auto-flow-title {
    margin-bottom: 12px;
    font-size: 14px;
    font-weight: 600;
    color: #1f2937;
  }

  .auto-flow-node-list {
    display: grid;
    gap: 10px;
    margin-bottom: 12px;
  }

  .auto-flow-node {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
    color: #6b7280;
  }

  .auto-flow-node.is-success,
  .auto-flow-node.is-process {
    color: #111827;
  }

  .auto-flow-dot {
    width: 10px;
    height: 10px;
    border-radius: 999px;
    background: #d1d5db;
    flex: 0 0 auto;
  }

  .auto-flow-node.is-success .auto-flow-dot {
    background: #10b981;
  }

  .auto-flow-node.is-process .auto-flow-dot {
    background: #f59e0b;
  }

  .auto-flow-alert {
    margin-bottom: 10px;
  }

  .auto-flow-next {
    font-size: 13px;
    line-height: 1.6;
    color: #4b5563;
  }

  .auto-flow-actions {
    margin-top: 12px;
  }

  .timeline-title {
    margin-bottom: 12px;
    font-size: 14px;
    font-weight: 600;
    color: #1f2937;
  }

  .mb12 {
    margin-bottom: 12px;
  }

  .exception-attachment-preview-image {
    min-height: 360px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #f8fafc;
    border: 1px solid #e5e7eb;
  }

  .exception-attachment-preview-image img {
    max-width: 100%;
    max-height: 70vh;
    object-fit: contain;
  }

  .exception-attachment-preview-pdf {
    width: 100%;
    height: 70vh;
    border: 0;
  }
}

.mb12 {
  margin-bottom: 12px;
}

.exception-attachment-preview-image {
  min-height: 360px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8fafc;
  border: 1px solid #e5e7eb;
}

.exception-attachment-preview-image img {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

.exception-attachment-preview-pdf {
  width: 100%;
  height: 70vh;
  border: 0;
}

.abnormal-report--modal-only {
  min-height: 100vh;
  padding: 0 !important;
  background: transparent !important;
}

.abnormal-report--modal-only > :not(.el-overlay) {
  display: none !important;
}

:global(body.abnormal-report-modal-only-body) {
  overflow: hidden !important;
  background: transparent !important;
}

:global(body.abnormal-report-modal-only-body #app),
:global(body.abnormal-report-modal-only-body .app-wrapper),
:global(body.abnormal-report-modal-only-body .main-container),
:global(body.abnormal-report-modal-only-body .app-main) {
  min-height: 100vh !important;
  margin-left: 0 !important;
  background: transparent !important;
}

:global(body.abnormal-report-modal-only-body .sidebar-container),
:global(body.abnormal-report-modal-only-body .fixed-header),
:global(body.abnormal-report-modal-only-body .navbar),
:global(body.abnormal-report-modal-only-body .tags-view-container) {
  display: none !important;
}

:global(body.abnormal-report-modal-only-body .el-overlay) {
  background-color: transparent !important;
}

:global(body.abnormal-report-modal-only-body .abnormal-report-dialog) {
  margin-top: 4vh !important;
}

:global(.abnormal-report-dialog) {
  max-width: calc(100vw - 32px);
  height: auto;
  max-height: calc(100vh - 48px);
  margin-top: 24px !important;
  display: flex;
  flex-direction: column;
}

:global(.abnormal-report-dialog .el-dialog__body) {
  flex: 1 1 auto;
  padding-top: 8px;
  padding-bottom: 0;
  overflow: visible;
}

:global(.abnormal-report-dialog .el-dialog__footer) {
  flex: 0 0 auto;
  padding-top: 12px;
  border-top: 1px solid #e5e7eb;
}

:global(.abnormal-report-dialog__body) {
  height: auto;
  overflow: visible;
}

:global(.abnormal-report-dialog__body .el-divider) {
  margin: 12px 0 20px;
}

:global(.owner-dept-tree-popper .el-select-dropdown) {
  max-height: 260px;
}

:global(.owner-dept-tree-popper .el-select-dropdown__wrap) {
  max-height: 260px;
  overflow: hidden;
}

:global(.owner-dept-tree-popper .el-tree) {
  max-height: 240px;
  overflow-y: auto;
  padding: 4px 0;
}

:global(.owner-dept-tree-popper .el-tree-node__content) {
  min-height: 28px;
}

:global(.abnormal-report-dialog__body .el-form-item) {
  margin-bottom: 12px;
}

:global(.abnormal-report-dialog__body .el-textarea__inner) {
  min-height: 64px !important;
}

:global(.abnormal-report-dialog__body .upload-file-list) {
  max-height: none;
  display: block;
  margin: 8px 0 0;
  padding: 0;
}

:global(.abnormal-report-dialog__body .upload-file-list .el-upload-list__item) {
  width: 100%;
  min-height: 32px;
  line-height: 30px;
  margin: 0 0 6px;
  padding: 0 10px;
  box-sizing: border-box;
}

:global(.abnormal-report-dialog__body .upload-file-list .ele-upload-list__item-content) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-width: 0;
  gap: 12px;
}

:global(.abnormal-report-dialog__body .upload-file-list .el-link) {
  min-width: 0;
  max-width: 100%;
}

:global(.abnormal-report-dialog__body .upload-file-list .ele-upload-list__item-content > .el-link) {
  flex: 1 1 auto;
}

:global(.abnormal-report-dialog__body .upload-file-list .ele-upload-list__item-content-action) {
  flex: 0 0 auto;
}

:global(.abnormal-report-dialog__body .upload-file-list .el-icon-document) {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 1220px) {
  :global(.abnormal-report-dialog) {
    width: calc(100vw - 32px) !important;
    max-width: calc(100vw - 32px);
  }
}

@keyframes fade-in {
  from {
    opacity: 0;
    transform: translateY(4px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
