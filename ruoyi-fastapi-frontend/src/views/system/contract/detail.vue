<template>
  <div class="app-container" v-loading="loading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="text-large font-600 mr-3">合同详情 - {{ contract.contractNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button type="primary" @click="handleEdit">编辑</el-button>
      </template>
    </el-page-header>

    <el-row :gutter="20" class="summary-row">
      <el-col :span="18" class="summary-col">
        <el-card class="mb20 summary-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>基本信息</span>
            </div>
          </template>

          <el-descriptions :column="2" border class="contract-descriptions">
            <el-descriptions-item label="合同编号">{{ contract.contractNo || '-' }}</el-descriptions-item>
            <el-descriptions-item label="合同名称">{{ contract.contractName || '-' }}</el-descriptions-item>
            <el-descriptions-item label="供应商ID">{{ contract.supplierId ?? '-' }}</el-descriptions-item>
            <el-descriptions-item label="供应商名称">{{ contract.supplierName || '-' }}</el-descriptions-item>
            <el-descriptions-item label="合同类型">{{ typeLabel(contract.contractType) }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTag(contract.status)">{{ statusLabel(contract.status) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="合同金额">{{ contract.contractAmount ?? '-' }}</el-descriptions-item>
            <el-descriptions-item label="签署日期">{{ contract.signDate || '-' }}</el-descriptions-item>
            <el-descriptions-item label="交付日期">{{ deliveryDateText(contract) || '-' }}</el-descriptions-item>
            <el-descriptions-item label="创建人">{{ contract.createdByName || '-' }}</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ dateTimeText(contract.createdAt) || '-' }}</el-descriptions-item>
            <el-descriptions-item label="更新时间">{{ dateTimeText(contract.updatedAt) || '-' }}</el-descriptions-item>
            <el-descriptions-item label="附件">
              <el-button v-if="contract.fileUrl || contract.file_url" type="text" size="small" @click.stop="viewAttachments(contract.fileUrl || contract.file_url)">
                查看附件
              </el-button>
              <span v-else>-</span>
            </el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ contract.remark || '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :span="6" class="summary-col">
        <el-card class="mb20 info-card summary-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>合同进度</span>
            </div>
          </template>
          <div class="progress-container">
            <el-progress :percentage="contractProgress.progress" :width="150" type="dashboard">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">总进度</span>
              </template>
            </el-progress>
            <div class="progress-stats">
              <div class="stat-item">
                <span class="stat-value">{{ contractProgress.projectCount }}</span>
                <span class="stat-label">关联项目</span>
              </div>
              <div class="stat-item">
                <span class="stat-value">{{ contractProgress.completedProjects }}</span>
                <span class="stat-label">已完成</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="tabs-section">
      <el-button
        class="tabs-add-project"
        link
        type="primary"
        :icon="Plus"
        @click="handleAddProject"
        v-if="activeTab === 'projects'"
      >
        新增项目
      </el-button>
      <el-button
        class="tabs-add-change"
        link
        type="primary"
        :icon="Plus"
        @click="handleAddChange"
        v-if="activeTab === 'changes'"
      >
        新增合同变更记录
      </el-button>
      <el-button
        class="tabs-launch-change"
        link
        type="primary"
        :icon="Plus"
        @click="handleLaunchChange"
        v-if="activeTab === 'changes'"
      >
        发起变更
      </el-button>
      <el-button
        class="tabs-refresh"
        link
        type="primary"
        :icon="RefreshRight"
        @click="handleRefreshCurrentTab"
      >
        刷新
      </el-button>
      <el-tabs v-model="activeTab" class="contract-tabs">
      <el-tab-pane label="关联项目" name="projects">
        <el-table :data="relatedProjectList" v-loading="projectLoading" border stripe>
          <el-table-column align="center" label="项目编号" min-width="180" prop="projectNo" />
          <el-table-column align="center" label="项目名称" min-width="220" prop="projectName" show-overflow-tooltip />
          <el-table-column align="center" label="项目类型" min-width="120">
            <template #default="scope">
              <el-tag :type="projectTypeTag(scope.row.projectType)">
                {{ projectTypeLabel(scope.row.projectType) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="项目状态" min-width="120">
            <template #default="scope">
              <el-tag :type="projectStatusTag(scope.row.status)">
                {{ projectStatusLabel(scope.row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="实际开始" min-width="120">
            <template #default="scope">{{ dateText(scope.row.startDate) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="计划完成" min-width="120">
            <template #default="scope">{{ dateText(scope.row.endDate) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="操作" width="180" fixed="right">
            <template #default="scope">
              <el-tooltip content="详情" placement="top">
                <el-button link type="primary" icon="View" @click.stop="openProjectDetail(scope.row)"></el-button>
              </el-tooltip>
              <el-tooltip content="修改" placement="top">
                <el-button link type="primary" icon="Edit" @click.stop="handleProjectUpdate(scope.row)"></el-button>
              </el-tooltip>
              <el-tooltip content="删除" placement="top">
                <el-button link type="primary" icon="Delete" @click.stop="handleProjectDelete(scope.row)"></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="合同变更记录" name="changes">
        <el-table :data="changeList" v-loading="changeLoading" border stripe>
          <el-table-column align="center" label="变更类型" min-width="120">
            <template #default="scope">
              <el-tag :type="changeTypeTag(scope.row.changeType)">
                {{ changeTypeLabel(scope.row.changeType) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="变更原因" min-width="260" prop="changeReason" show-overflow-tooltip />
          <el-table-column align="center" label="变更金额" min-width="120" prop="changeAmount" />
          <el-table-column align="center" label="变更日期" min-width="120">
            <template #default="scope">{{ dateText(scope.row.changeDate) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="项目编号" min-width="150" prop="projectNo">
            <template #default="scope">{{ scope.row.projectNo || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="附件" width="90">
            <template #default="scope">
              <el-button
                v-if="attachmentCount(scope.row.fileUrl || scope.row.file_url) > 0"
                link
                type="primary"
                @click.stop="viewChangeAttachments(scope.row.fileUrl || scope.row.file_url)"
              >
                查看
              </el-button>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column align="center" label="创建人" min-width="120" prop="createdByName" />
          <el-table-column align="center" label="创建时间" min-width="160">
            <template #default="scope">{{ dateTimeText(scope.row.createdAt || scope.row.created_at) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="操作" width="180" fixed="right">
            <template #default="scope">
              <el-tooltip content="修改" placement="top">
                <el-button link type="primary" icon="Edit" @click.stop="handleChangeUpdate(scope.row)"></el-button>
              </el-tooltip>
              <el-tooltip content="删除" placement="top">
                <el-button link type="primary" icon="Delete" @click.stop="handleChangeDelete(scope.row)"></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="付款明细" name="payment">
        <div class="payment-section">
          <div class="payment-section-header">
            <div class="payment-section-title-wrap">
              <span class="payment-section-indicator"></span>
              <span class="payment-section-title">付款计划</span>
            </div>
            <el-button
              class="payment-section-action"
              link
              type="primary"
              :icon="Plus"
              @click="handleAddPaymentPlan"
            >
              新增付款计划
            </el-button>
          </div>
          <div class="payment-table-card">
            <el-table :data="paymentPlanList" v-loading="paymentPlanLoading" border stripe>
              <el-table-column align="center" label="阶段顺序" prop="stageOrder" width="90" />
              <el-table-column align="center" label="付款阶段" prop="paymentStage" min-width="120" />
              <el-table-column align="center" label="付款比例" min-width="100">
                <template #default="scope">
                  {{ scope.row.paymentRatio ? `${scope.row.paymentRatio}%` : '-' }}
                </template>
              </el-table-column>
              <el-table-column align="center" label="付款金额" prop="paymentAmount" min-width="120" />
              <el-table-column align="center" label="付款条件" prop="paymentCondition" min-width="220" show-overflow-tooltip />
              <el-table-column align="center" label="触发节点" min-width="140">
                <template #default="scope">{{ paymentTriggerLabel(scope.row.paymentTrigger) }}</template>
              </el-table-column>
              <el-table-column align="center" label="备注" prop="remark" min-width="160" show-overflow-tooltip />
              <el-table-column align="center" label="操作" width="120" fixed="right">
                <template #default="scope">
                  <el-button link type="primary" icon="Edit" @click.stop="handlePaymentPlanUpdate(scope.row)"></el-button>
                  <el-button link type="primary" icon="Delete" @click.stop="handlePaymentPlanDelete(scope.row)"></el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>

        <div class="payment-section">
          <div class="payment-section-header">
            <div class="payment-section-title-wrap">
              <span class="payment-section-indicator"></span>
              <span class="payment-section-title">实际付款记录</span>
            </div>
            <el-button
              class="payment-section-action"
              link
              type="primary"
              :icon="Plus"
              @click="handleAddPaymentRecord"
            >
              新增付款记录
            </el-button>
          </div>
          <div class="payment-table-card">
            <el-table :data="paymentRecordList" v-loading="paymentRecordLoading" border stripe>
              <el-table-column align="center" label="付款单号" prop="paymentNo" min-width="150" />
              <el-table-column align="center" label="付款金额" prop="paymentAmount" min-width="120" />
              <el-table-column align="center" label="付款日期" min-width="120">
                <template #default="scope">{{ dateText(scope.row.paymentDate) || '-' }}</template>
              </el-table-column>
              <el-table-column align="center" label="付款方式" min-width="120">
                <template #default="scope">{{ paymentMethodLabel(scope.row.paymentMethod) }}</template>
              </el-table-column>
              <el-table-column align="center" label="账期(月)" prop="paymentTerm" min-width="100" />
              <el-table-column align="center" label="状态" min-width="100">
                <template #default="scope">
                  <el-tag :type="scope.row.status === 'paid' ? 'success' : 'warning'">
                    {{ scope.row.status === 'paid' ? '已付款' : '待付款' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="备注" prop="remark" min-width="160" show-overflow-tooltip />
              <el-table-column align="center" label="操作" width="120" fixed="right">
                <template #default="scope">
                  <el-button link type="primary" icon="Edit" @click.stop="handlePaymentRecordUpdate(scope.row)"></el-button>
                  <el-button link type="primary" icon="Delete" @click.stop="handlePaymentRecordDelete(scope.row)"></el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </el-tab-pane>
      </el-tabs>
    </div>

    <el-dialog v-model="attachmentListVisible" title="附件列表" width="600px">
      <el-table :data="currentAttachmentList" border>
        <el-table-column label="序号" type="index" width="60" align="center" />
        <el-table-column label="文件名" prop="name" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="180" align="center">
          <template #default="{ row }">
            <el-button v-if="canPreviewAttachment(row)" type="primary" size="small" link @click="previewAttachment(row)">
              预览
            </el-button>
            <el-button type="success" size="small" link @click="downloadAttachment(row)">
              下载
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog
      v-model="attachmentPreviewVisible"
      :title="attachmentPreviewTitle"
      width="80%"
      append-to-body
      @closed="resetAttachmentPreview"
    >
      <div v-loading="attachmentPreviewLoading" style="min-height: 240px">
        <template v-if="attachmentPreviewType === 'excel'">
          <el-tabs v-model="attachmentPreviewActiveSheet">
            <el-tab-pane
              v-for="(sheet, sheetName) in attachmentPreviewSheets"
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
          <div class="contract-attachment-preview-image">
            <img :src="attachmentPreviewUrl" :alt="attachmentPreviewTitle" />
          </div>
        </template>
        <template v-else-if="attachmentPreviewType === 'pdf'">
          <iframe :src="attachmentPreviewUrl" class="contract-attachment-preview-pdf"></iframe>
        </template>
        <template v-else>
          <el-empty description="当前附件类型暂不支持站内预览" />
        </template>
      </div>
    </el-dialog>

    <el-dialog
      title="编辑合同"
      v-model="contractEditVisible"
      width="760px"
      append-to-body
      @closed="resetContractEditForm"
    >
      <el-form ref="contractEditRef" :model="contractEditForm" :rules="contractRules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同编号" prop="contractNo">
              <el-input v-model="contractEditForm.contractNo" placeholder="请输入合同编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="合同名称" prop="contractName">
              <el-input v-model="contractEditForm.contractName" placeholder="请输入合同名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="供应商ID" prop="supplierId">
              <el-input-number v-model="contractEditForm.supplierId" :min="1" :precision="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商名称" prop="supplierName">
              <el-input v-model="contractEditForm.supplierName" placeholder="请输入供应商名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同类型" prop="contractType">
              <el-select v-model="contractEditForm.contractType" placeholder="请选择合同类型" style="width: 100%">
                <el-option
                  v-for="item in typeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="contractEditForm.status" placeholder="请选择状态" style="width: 100%">
                <el-option
                  v-for="item in statusOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同金额" prop="contractAmount">
              <el-input-number
                v-model="contractEditForm.contractAmount"
                :precision="2"
                :step="0.01"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="签署日期" prop="signDate">
              <el-date-picker
                v-model="contractEditForm.signDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择签署日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="最早交付" prop="earliestDeliveryDate">
              <el-date-picker
                v-model="contractEditForm.earliestDeliveryDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择最早交付日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最晚交付" prop="latestDeliveryDate">
              <el-date-picker
                v-model="contractEditForm.latestDeliveryDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择最晚交付日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="附件" prop="fileUrl">
          <FileUpload
            v-model="contractEditForm.fileUrl"
            :limit="8"
            :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']"
          />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="contractEditForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitContractEditForm">确 定</el-button>
          <el-button @click="contractEditVisible = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="projectDialogTitle" v-model="projectAddVisible" width="720px" append-to-body>
      <el-form ref="projectAddRef" :model="projectForm" :rules="projectRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目编号" prop="projectNo">
              <el-input v-model="projectForm.projectNo" placeholder="请输入项目编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="合同编号" prop="contractNo">
              <el-input v-model="projectForm.contractNo" placeholder="请输入合同编号" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="项目名称" prop="projectName">
          <el-input v-model="projectForm.projectName" placeholder="请输入项目名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目类型" prop="projectType">
              <el-select v-model="projectForm.projectType" placeholder="请选择项目类型" style="width: 100%">
                <el-option v-for="item in projectTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="是否委外" prop="isOutsourcing">
              <el-select v-model="projectForm.isOutsourcing" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="委外类型" prop="outsourceType">
              <el-select
                v-model="projectForm.outsourceType"
                placeholder="请选择委外类型"
                style="width: 100%"
                :disabled="Number(projectForm.isOutsourcing) !== 1"
                clearable
              >
                <el-option
                  v-for="item in outsourceTypeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="projectForm.status" placeholder="请选择状态" style="width: 100%">
                <el-option v-for="item in projectStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="开始日期" prop="startDate">
              <el-date-picker
                v-model="projectForm.startDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择开始日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="endDate">
              <el-date-picker
                v-model="projectForm.endDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划完成日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="排产完成" prop="productionEndDate">
              <el-date-picker
                v-model="projectForm.productionEndDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择排产完成日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成" prop="actualEndDate">
              <el-date-picker
                v-model="projectForm.actualEndDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际完成日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="projectForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitProjectForm">确 定</el-button>
          <el-button @click="cancelProjectAdd">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="changeDialogTitle" v-model="changeAddVisible" width="720px" append-to-body>
      <el-form ref="changeAddRef" :model="changeForm" :rules="changeRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="变更类型" prop="changeType">
              <el-select v-model="changeForm.changeType" placeholder="请选择变更类型" style="width: 100%">
                <el-option v-for="item in changeTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="变更金额" prop="changeAmount">
              <el-input-number v-model="changeForm.changeAmount" :min="0" :precision="2" style="width: 100%" placeholder="请输入变更金额" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="变更日期" prop="changeDate" v-if="Number(changeForm.changeType) === 2">
          <el-date-picker
            v-model="changeForm.changeDate"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="请选择变更日期"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="项目编号" prop="projectNo" v-if="Number(changeForm.changeType) === 5">
          <el-input v-model="changeForm.projectNo" placeholder="请输入项目编号" />
        </el-form-item>
        <el-form-item label="变更原因" prop="changeReason">
          <el-input v-model="changeForm.changeReason" type="textarea" :rows="4" placeholder="请输入变更原因" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="changeForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
        <el-form-item label="附件" prop="fileUrl">
          <FileUpload
            v-model="changeForm.fileUrl"
            :limit="8"
            :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitChangeForm">确 定</el-button>
          <el-button @click="cancelChangeAdd">取 消</el-button>
        </div>
      </template>
    </el-dialog>
    <el-dialog :title="paymentPlanDialogTitle" v-model="paymentPlanVisible" width="600px" append-to-body>
      <el-form ref="paymentPlanRef" :model="paymentPlanForm" :rules="paymentPlanRules" label-width="120px">
        <el-form-item label="付款阶段" prop="paymentStage">
          <el-input v-model="paymentPlanForm.paymentStage" placeholder="请输入付款阶段" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="阶段顺序" prop="stageOrder">
              <el-input-number v-model="paymentPlanForm.stageOrder" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="付款比例">
              <el-input-number v-model="paymentPlanForm.paymentRatio" :min="0" :max="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="付款金额">
          <el-input-number v-model="paymentPlanForm.paymentAmount" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="触发节点">
          <el-select v-model="paymentPlanForm.paymentTrigger" placeholder="请选择触发节点" style="width: 100%" clearable>
            <el-option label="设计完成" value="design_complete" />
            <el-option label="样件合格" value="sample_qualified" />
            <el-option label="终验收" value="final_acceptance" />
            <el-option label="质保结束" value="warranty_end" />
          </el-select>
        </el-form-item>
        <el-form-item label="付款条件">
          <el-input v-model="paymentPlanForm.paymentCondition" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="paymentPlanForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitPaymentPlanForm">确定</el-button>
          <el-button @click="cancelPaymentPlan">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="paymentRecordDialogTitle" v-model="paymentRecordVisible" width="600px" append-to-body>
      <el-form ref="paymentRecordRef" :model="paymentRecordForm" :rules="paymentRecordRules" label-width="120px">
        <el-form-item label="付款单号">
          <el-input v-model="paymentRecordForm.paymentNo" placeholder="请输入付款单号" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="付款金额" prop="paymentAmount">
              <el-input-number v-model="paymentRecordForm.paymentAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="付款日期">
              <el-date-picker v-model="paymentRecordForm.paymentDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="付款方式">
              <el-select v-model="paymentRecordForm.paymentMethod" placeholder="请选择付款方式" style="width: 100%" clearable>
                <el-option label="银行承兑" value="bank_acceptance" />
                <el-option label="商业承兑" value="commercial_acceptance" />
                <el-option label="现金" value="cash" />
                <el-option label="转账" value="transfer" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="账期(月)">
              <el-input-number v-model="paymentRecordForm.paymentTerm" :min="0" :max="36" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="发票状态">
              <el-select v-model="paymentRecordForm.invoiceStatus" style="width: 100%">
                <el-option label="未开票" :value="0" />
                <el-option label="已开票" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态">
              <el-select v-model="paymentRecordForm.status" style="width: 100%">
                <el-option label="待付款" value="pending" />
                <el-option label="已付款" value="paid" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="发票号">
          <el-input v-model="paymentRecordForm.invoiceNo" placeholder="请输入发票号" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="paymentRecordForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitPaymentRecordForm">确定</el-button>
          <el-button @click="cancelPaymentRecord">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ContractDetail">
import { computed, onActivated, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { RefreshRight, Plus, View, Edit, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import FileUpload from '@/components/FileUpload'
import { getContract, getContractByNo, updateContract, listContractChange, previewContractAttachment, addContractChange, updateContractChange, delContractChange, getContractChange, listPaymentPlan, addPaymentPlan, updatePaymentPlan, delPaymentPlan, listPaymentRecord, addPaymentRecord, updatePaymentRecord, delPaymentRecord } from '@/api/system/contract'
import { previewExcel } from '@/api/system/pdfImport'
import { addProject, listProject, updateProject, delProject, getProject } from '@/api/system/project'
import { getProjectProgress } from '@/api/system/projectNode'
import { getProductionDriveNodeDetail } from '@/api/production/drive'
import {
  canPreviewAttachment,
  downloadAttachmentWithAuth,
  extractFileName,
  fetchAttachmentObjectUrl,
  isImageAttachment,
  isPdfAttachment,
  openAttachment,
  parseAttachmentList,
  revokeAttachmentObjectUrl,
  resolveAttachmentUrl,
} from '@/utils/contractAttachment'
import { parseTime } from '@/utils/ruoyi'
import { clearViewState, loadViewState, saveViewState } from '@/utils/viewStateCache'

const VIEW_CACHE_TTL = 2 * 60 * 1000

const route = useRoute()
const router = useRouter()

const typeOptions = [
  { label: '采购合同', value: 1 },
  { label: '销售合同', value: 2 },
  { label: '加工承揽合同', value: 3 },
  { label: '其他合同', value: 4 },
]

const statusOptions = [
  { label: '草稿', value: 1 },
  { label: '审批中', value: 2 },
  { label: '执行中', value: 3 },
  { label: '已完成', value: 4 },
  { label: '已作废', value: 5 },
]

const projectTypeOptions = [
  { label: '新模开发', value: 1, tag: 'primary' },
  { label: '备模制作', value: 2, tag: 'warning' },
  { label: '模具改模', value: 3, tag: 'danger' },
  { label: '其他', value: 4, tag: 'info' },
]

const projectStatusOptions = [
  { label: '未开始', value: 1, tag: 'info' },
  { label: '进行中', value: 2, tag: 'warning' },
  { label: '已暂停', value: 3, tag: '' },
  { label: '已取消', value: 4, tag: 'danger' },
  { label: '已完成', value: 5, tag: 'success' },
]

const outsourceTypeOptions = [
  { label: '普通委外', value: 'normal' },
  { label: '外部整套承接', value: 'package' },
]

const changeTypeOptions = [
  { label: '金额调整', value: 1 },
  { label: '日期变更', value: 2 },
  { label: '条款修改', value: 3 },
  { label: '其他', value: 4 },
  { label: '项目变更', value: 5 },
]

const projectAddVisible = ref(false)
const projectAddRef = ref()
const projectForm = ref(newProjectForm())
const projectDialogTitle = ref('添加项目')

const changeAddVisible = ref(false)
const changeAddRef = ref()
const changeForm = ref(newChangeForm())
const contractEditVisible = ref(false)
const contractEditRef = ref()
const contractEditForm = ref(newContractForm())
const paymentPlanVisible = ref(false)
const paymentPlanRef = ref()
const paymentPlanDialogTitle = ref('新增付款计划')
const paymentPlanList = ref([])
const paymentPlanLoading = ref(false)
const paymentPlanForm = ref(newPaymentPlanForm())
const paymentRecordVisible = ref(false)
const paymentRecordRef = ref()
const paymentRecordDialogTitle = ref('新增付款记录')
const paymentRecordList = ref([])
const paymentRecordLoading = ref(false)
const paymentRecordForm = ref(newPaymentRecordForm())
const changeDialogTitle = ref('新增合同变更记录')

const contractRules = {
  contractNo: [{ required: true, message: '请输入合同编号', trigger: 'blur' }],
  contractName: [{ required: true, message: '请输入合同名称', trigger: 'blur' }],
  supplierId: [{ required: true, message: '请输入供应商ID', trigger: 'blur' }],
  supplierName: [{ required: true, message: '请输入供应商名称', trigger: 'blur' }],
  contractType: [{ required: true, message: '请选择合同类型', trigger: 'change' }],
  signDate: [{ required: true, message: '请选择签署日期', trigger: 'change' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

function newContractForm() {
  return {
    id: undefined,
    contractNo: undefined,
    contractName: undefined,
    supplierId: undefined,
    supplierName: undefined,
    contractType: 1,
    contractAmount: undefined,
    signDate: undefined,
    earliestDeliveryDate: undefined,
    latestDeliveryDate: undefined,
    status: 1,
    fileUrl: undefined,
    remark: undefined,
  }
}

function newChangeForm() {
  return {
    id: undefined,
    contractId: undefined,
    contractNo: undefined,
    changeType: 1,
    changeAmount: undefined,
    changeDate: undefined,
    changeReason: undefined,
    remark: undefined,
    projectNo: undefined,
    fileUrl: undefined,
  }
}

function newPaymentPlanForm() {
  return {
    id: undefined,
    contractId: undefined,
    contractNo: undefined,
    paymentStage: undefined,
    stageOrder: 1,
    paymentRatio: undefined,
    paymentAmount: undefined,
    paymentCondition: undefined,
    paymentTrigger: undefined,
    remark: undefined,
  }
}

function newPaymentRecordForm() {
  return {
    id: undefined,
    paymentNo: undefined,
    contractId: undefined,
    moldId: undefined,
    paymentPlanId: undefined,
    paymentAmount: undefined,
    paymentDate: undefined,
    paymentMethod: undefined,
    paymentTerm: undefined,
    invoiceStatus: 0,
    invoiceNo: undefined,
    status: 'pending',
    remark: undefined,
  }
}

const changeRules = computed(() => {
  const rules = {
    changeType: [{ required: true, message: '请选择变更类型', trigger: 'change' }],
    changeAmount: [],
    changeDate: [],
    changeReason: [],
  }
  
  const changeType = Number(changeForm.value.changeType)
  
  if (changeType === 1) {
    rules.changeAmount.push({ required: true, message: '请输入变更金额', trigger: 'blur' })
    rules.changeAmount.push({ validator: validateChangeAmount, trigger: 'blur' })
    rules.changeReason.push({ validator: validateChangeReason, trigger: 'blur' })
  } else if (changeType === 2) {
    rules.changeDate.push({ required: true, message: '请选择变更日期', trigger: 'change' })
    rules.changeDate.push({ validator: validateChangeDate, trigger: 'change' })
    rules.changeReason.push({ validator: validateChangeReason, trigger: 'blur' })
  }
  
  return rules
})

const paymentPlanRules = {
  paymentStage: [{ required: true, message: '请选择付款阶段', trigger: 'change' }],
  stageOrder: [{ required: true, message: '请输入阶段顺序', trigger: 'blur' }],
}

const paymentRecordRules = {
  paymentAmount: [{ required: true, message: '请输入付款金额', trigger: 'blur' }],
}

function validateChangeAmount(_rule, value, callback) {
  callback()
}

function validateChangeDate(_rule, value, callback) {
  callback()
}

function validateChangeReason(_rule, value, callback) {
  callback()
}

function newProjectForm() {
  return {
    id: undefined,
    projectNo: undefined,
    projectName: undefined,
    projectType: 1,
    contractNo: undefined,
    isOutsourcing: 0,
    outsourceType: undefined,
    status: 1,
    startDate: undefined,
    endDate: undefined,
    productionEndDate: undefined,
    actualEndDate: undefined,
    remark: undefined,
  }
}

function validateProjectOutsourceType(_rule, value, callback) {
  if (Number(projectForm.value.isOutsourcing) === 1 && !value) {
    callback(new Error('请选择委外类型'))
    return
  }
  callback()
}

const projectRules = {
  projectNo: [{ required: true, message: '请输入项目编号', trigger: 'blur' }],
  projectName: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  projectType: [{ required: true, message: '请选择项目类型', trigger: 'change' }],
  contractNo: [{ required: true, message: '请输入合同编号', trigger: 'blur' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
  outsourceType: [{ validator: validateProjectOutsourceType, trigger: 'change' }],
}

watch(
  () => projectForm.value.isOutsourcing,
  (value) => {
    if (Number(value) !== 1) {
      projectForm.value.outsourceType = undefined
      projectAddRef.value?.clearValidate?.(['outsourceType'])
    }
  }
)

function handleAddProject() {
  resetProjectForm()
  projectForm.value.contractNo = contract.value.contractNo
  projectDialogTitle.value = '添加项目'
  projectAddVisible.value = true
}

function handleProjectUpdate(row) {
  resetProjectForm()
  projectDialogTitle.value = '修改项目'
  projectForm.value = { ...row }
  projectAddVisible.value = true
}

function handleProjectDelete(row) {
  ElMessageBox.confirm(`是否确认删除项目“${row.projectNo}”？`, '系统提示', { type: 'warning' })
    .then(() => delProject(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getRelatedProjects()
    })
    .catch(() => {})
}

function resetProjectForm() {
  projectAddRef.value?.resetFields()
  projectForm.value = newProjectForm()
}

function buildProjectPayload() {
  const payload = { ...projectForm.value }
  if (Number(payload.isOutsourcing) !== 1) {
    payload.outsourceType = undefined
  }
  return payload
}

async function createContractChangeIfNeeded(payload) {
  if (Number(payload.projectType) === 3 && payload.contractNo) {
    try {
      console.log('正在关联合同变更记录，项目编号:', payload.projectNo, '合同编号:', payload.contractNo)
      ElMessage.info('正在关联合同变更记录...')
      
      const contractRes = await getContractByNo(payload.contractNo)
      const contractData = dataOf(contractRes)
      
      if (contractData && contractData.id) {
        const changeData = {
          contractId: contractData.id,
          contractNo: payload.contractNo,
          changeType: 5,
          projectNo: payload.projectNo,
          changeReason: '模具改模',
        }
        await addContractChange(changeData)
        ElMessage.success('已自动关联合同变更记录')
        console.log('变更记录创建成功:', changeData)
      } else {
        ElMessage.warning('未找到对应的合同信息')
      }
    } catch (error) {
      console.error('关联合同变更记录失败:', error)
      ElMessage.error('关联合同变更记录失败: ' + (error?.message || error))
    }
  }
}

function submitProjectForm() {
  projectAddRef.value?.validate(async (valid) => {
    if (!valid) return
    const payload = buildProjectPayload()
    
    console.log('合同详情页提交的项目数据:', payload)
    
    if (projectForm.value.id) {
      await updateProject(payload)
      ElMessage.success('修改成功')
      
      console.log('检查是否需要关联合同变更（修改模式）')
      await createContractChangeIfNeeded(payload)
    } else {
      await addProject(payload)
      ElMessage.success('新增成功')
      
      console.log('检查是否需要关联合同变更（新增模式）')
      await createContractChangeIfNeeded(payload)
    }
    
    projectAddVisible.value = false
    await Promise.all([getRelatedProjects(), getChangeRecords()])
  })
}

function cancelProjectAdd() {
  projectAddVisible.value = false
  resetProjectForm()
}

function handleAddChange() {
  resetChangeForm()
  changeForm.value.contractId = route.params.contractId
  changeForm.value.contractNo = contract.value.contractNo
  changeForm.value.changeAmount = contract.value.contractAmount
  changeDialogTitle.value = '新增合同变更记录'
  changeAddVisible.value = true
}

function handleLaunchChange() {
  if (!contract.value?.id) return
  router.push({
    path: '/system/deliveryChange',
    query: {
      launch: '1',
      targetType: 'contract',
      targetId: String(contract.value.id),
      targetNo: contract.value.contractNo || '',
      targetName: contract.value.contractName || contract.value.contractNo || '',
      changeCategory: 'contract',
      t: String(Date.now()),
    },
  })
}

function handleChangeUpdate(row) {
  resetChangeForm()
  changeDialogTitle.value = '修改合同变更记录'
  changeForm.value = { ...row }
  changeAddVisible.value = true
}

function handleChangeDelete(row) {
  ElMessageBox.confirm(`是否确认删除合同变更记录？`, '系统提示', { type: 'warning' })
    .then(() => delContractChange(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getChangeRecords()
    })
    .catch(() => {})
}

function resetChangeForm() {
  changeAddRef.value?.resetFields()
  changeForm.value = newChangeForm()
}

watch(
  () => changeForm.value.changeType,
  () => {
    changeAddRef.value?.clearValidate(['changeAmount', 'changeDate', 'changeReason'])
  }
)

function submitChangeForm() {
  changeAddRef.value?.validate(async (valid) => {
    if (!valid) return
    if (changeForm.value.id) {
      await updateContractChange(changeForm.value)
      ElMessage.success('修改成功')
    } else {
      await addContractChange(changeForm.value)
      ElMessage.success('新增成功')
    }
    changeAddVisible.value = false
    await getChangeRecords()
  })
}

function cancelChangeAdd() {
  changeAddVisible.value = false
  resetChangeForm()
}

function paymentTriggerLabel(value) {
  return ({
    design_complete: '设计完成',
    sample_qualified: '样件合格',
    final_acceptance: '终验收',
    warranty_end: '质保结束',
  })[value] || value || '-'
}

function paymentMethodLabel(value) {
  return ({
    bank_acceptance: '银行承兑',
    commercial_acceptance: '商业承兑',
    cash: '现金',
    transfer: '转账',
  })[value] || value || '-'
}

async function getPaymentPlans() {
  if (!contract.value.id) {
    paymentPlanList.value = []
    persistDetailState()
    return
  }
  paymentPlanLoading.value = true
  try {
    const res = await listPaymentPlan(contract.value.id)
    paymentPlanList.value = res?.data || []
    persistDetailState()
  } finally {
    paymentPlanLoading.value = false
  }
}

async function getPaymentRecords() {
  if (!contract.value.id) {
    paymentRecordList.value = []
    persistDetailState()
    return
  }
  paymentRecordLoading.value = true
  try {
    const res = await listPaymentRecord(contract.value.id)
    paymentRecordList.value = res?.data || []
    persistDetailState()
  } finally {
    paymentRecordLoading.value = false
  }
}

function resetPaymentPlanForm() {
  paymentPlanRef.value?.resetFields?.()
  paymentPlanForm.value = newPaymentPlanForm()
}

function handleAddPaymentPlan() {
  resetPaymentPlanForm()
  paymentPlanForm.value.contractId = contract.value.id
  paymentPlanForm.value.contractNo = contract.value.contractNo
  paymentPlanDialogTitle.value = '新增付款计划'
  paymentPlanVisible.value = true
}

function handlePaymentPlanUpdate(row) {
  resetPaymentPlanForm()
  paymentPlanForm.value = { ...row }
  paymentPlanDialogTitle.value = '修改付款计划'
  paymentPlanVisible.value = true
}

function handlePaymentPlanDelete(row) {
  ElMessageBox.confirm('是否确认删除该付款计划？', '系统提示', { type: 'warning' })
    .then(() => delPaymentPlan(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getPaymentPlans()
    })
    .catch(() => {})
}

function submitPaymentPlanForm() {
  paymentPlanRef.value?.validate(async (valid) => {
    if (!valid) return
    if (paymentPlanForm.value.id) {
      await updatePaymentPlan(paymentPlanForm.value)
      ElMessage.success('修改成功')
    } else {
      await addPaymentPlan(paymentPlanForm.value)
      ElMessage.success('新增成功')
    }
    paymentPlanVisible.value = false
    await getPaymentPlans()
  })
}

function cancelPaymentPlan() {
  paymentPlanVisible.value = false
  resetPaymentPlanForm()
}

function resetPaymentRecordForm() {
  paymentRecordRef.value?.resetFields?.()
  paymentRecordForm.value = newPaymentRecordForm()
}

function handleAddPaymentRecord() {
  resetPaymentRecordForm()
  paymentRecordForm.value.contractId = contract.value.id
  paymentRecordDialogTitle.value = '新增付款记录'
  paymentRecordVisible.value = true
}

function handlePaymentRecordUpdate(row) {
  resetPaymentRecordForm()
  paymentRecordForm.value = { ...row }
  paymentRecordDialogTitle.value = '修改付款记录'
  paymentRecordVisible.value = true
}

function handlePaymentRecordDelete(row) {
  ElMessageBox.confirm('是否确认删除该付款记录？', '系统提示', { type: 'warning' })
    .then(() => delPaymentRecord(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getPaymentRecords()
    })
    .catch(() => {})
}

function submitPaymentRecordForm() {
  paymentRecordRef.value?.validate(async (valid) => {
    if (!valid) return
    if (paymentRecordForm.value.id) {
      await updatePaymentRecord(paymentRecordForm.value)
      ElMessage.success('修改成功')
    } else {
      await addPaymentRecord(paymentRecordForm.value)
      ElMessage.success('新增成功')
    }
    paymentRecordVisible.value = false
    await getPaymentRecords()
  })
}

function cancelPaymentRecord() {
  paymentRecordVisible.value = false
  resetPaymentRecordForm()
}

const CONTRACT_DETAIL_TABS = ['projects', 'changes', 'payment']
const activeTab = ref('projects')
const loading = ref(false)
const projectLoading = ref(false)
const changeLoading = ref(false)
const contract = ref(newContract())
const relatedProjectList = ref([])
const changeList = ref([])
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
const contractProgress = ref({
  projectCount: 0,
  completedProjects: 0,
  totalNodes: 0,
  completedNodes: 0,
  progress: 0,
})
const contractAttachments = computed(() => parseAttachmentList(contract.value.fileUrl))

function newContract() {
  return {
    ...newContractForm(),
    createdByName: undefined,
    createdAt: undefined,
    updatedAt: undefined,
  }
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const parsed = Number(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

function dateOf(value) {
  if (!value) return undefined
  return typeof value === 'string' ? value.slice(0, 10) : parseTime(value, '{y}-{m}-{d}')
}

function normalizeContract(source = {}) {
  return {
    ...normalizeContractForm(source),
    createdByName: source.createdByName ?? source.created_by_name,
    createdAt: source.createdAt ?? source.created_at,
    updatedAt: source.updatedAt ?? source.updated_at,
  }
}

function normalizeContractForm(source = {}) {
  return {
    id: num(source.id),
    contractNo: source.contractNo ?? source.contract_no,
    contractName: source.contractName ?? source.contract_name,
    supplierId: num(source.supplierId ?? source.supplier_id),
    supplierName: source.supplierName ?? source.supplier_name,
    contractType: num(source.contractType ?? source.contract_type) ?? 1,
    contractAmount: source.contractAmount ?? source.contract_amount,
    signDate: dateOf(source.signDate ?? source.sign_date),
    earliestDeliveryDate: dateOf(source.earliestDeliveryDate ?? source.earliest_delivery_date),
    latestDeliveryDate: dateOf(source.latestDeliveryDate ?? source.latest_delivery_date),
    status: num(source.status) ?? 1,
    fileUrl: source.fileUrl ?? source.file_url,
    remark: source.remark,
  }
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === Number(value))?.label || '-'
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === Number(value))?.label || '-'
}

function statusTag(value) {
  return ({ 1: 'info', 2: 'warning', 3: 'success', 4: '', 5: 'danger' })[Number(value)] ?? 'info'
}

function projectTypeLabel(value) {
  return projectTypeOptions.find((item) => item.value === Number(value))?.label || '-'
}

function projectTypeTag(value) {
  return projectTypeOptions.find((item) => item.value === Number(value))?.tag || 'info'
}

function projectStatusLabel(value) {
  return projectStatusOptions.find((item) => item.value === Number(value))?.label || '-'
}

function projectStatusTag(value) {
  return projectStatusOptions.find((item) => item.value === Number(value))?.tag || 'info'
}

function changeTypeLabel(value) {
  return ({ 1: '金额调整', 2: '日期变更', 3: '条款修改', 4: '其他', 5: '项目变更' })[Number(value)] || '其他'
}

function changeTypeTag(value) {
  return ({ 1: 'success', 2: 'warning', 3: 'info', 4: '', 5: 'primary' })[Number(value)] || 'info'
}

function dateText(value) {
  return value ? parseTime(value, '{y}-{m}-{d}') : ''
}

function deliveryDateText(row = {}) {
  const earliest = dateText(row.earliestDeliveryDate ?? row.earliest_delivery_date)
  const latest = dateText(row.latestDeliveryDate ?? row.latest_delivery_date)
  if (earliest && latest) return `${earliest} 至 ${latest}`
  return latest || earliest
}

function dateTimeText(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') : ''
}

function normalizeDetailTab(tabValue) {
  const normalized = String(tabValue || '').trim()
  return CONTRACT_DETAIL_TABS.includes(normalized) ? normalized : 'projects'
}

function detailCacheKey(contractId) {
  return `system:contract:detail:${contractId}`
}

function restoreDetailState(contractId) {
  if (!contractId) {
    return false
  }
  const cached = loadViewState(detailCacheKey(contractId), { maxAge: VIEW_CACHE_TTL })
  if (!cached) {
    return false
  }
  if (!cached.contract || !cached.contract.id) {
    clearViewState(detailCacheKey(contractId))
    return false
  }
  contract.value = { ...newContract(), ...(cached.contract || {}) }
  relatedProjectList.value = Array.isArray(cached.relatedProjectList) ? cached.relatedProjectList : []
  changeList.value = Array.isArray(cached.changeList) ? cached.changeList : []
  paymentPlanList.value = Array.isArray(cached.paymentPlanList) ? cached.paymentPlanList : []
  paymentRecordList.value = Array.isArray(cached.paymentRecordList) ? cached.paymentRecordList : []
  contractProgress.value = {
    projectCount: 0,
    completedProjects: 0,
    totalNodes: 0,
    completedNodes: 0,
    progress: 0,
    ...(cached.contractProgress || {}),
  }
  activeTab.value = normalizeDetailTab(cached.activeTab)
  return true
}

function persistDetailState() {
  const contractId = contract.value?.id
  if (!contractId) {
    return
  }
  saveViewState(detailCacheKey(contractId), {
    activeTab: activeTab.value,
    contract: contract.value,
    relatedProjectList: relatedProjectList.value,
    changeList: changeList.value,
    paymentPlanList: paymentPlanList.value,
    paymentRecordList: paymentRecordList.value,
    contractProgress: contractProgress.value,
  })
}

function syncActiveTabFromRoute() {
  activeTab.value = normalizeDetailTab(route.query.tab)
}

function attachmentCount(value) {
  return parseAttachmentList(value).length
}

function getImportedExcelFilename(resource) {
  const match = String(resource || '').match(/\/system\/contract\/pdf\/excel\/([^/?#]+)/i)
  if (!match?.[1]) {
    return ''
  }
  try {
    return decodeURIComponent(match[1])
  } catch (_error) {
    return match[1]
  }
}

function viewChangeAttachments(fileUrl) {
  const attachmentList = parseAttachmentList(fileUrl)
  if (!attachmentList.length) {
    ElMessage.warning('暂无可查看附件')
    return
  }
  currentAttachmentList.value = attachmentList
  attachmentListVisible.value = true
}

function viewAttachments(fileUrl) {
  const attachmentList = parseAttachmentList(fileUrl)
  if (!attachmentList.length) {
    ElMessage.warning('暂无可查看附件')
    return
  }
  currentAttachmentList.value = attachmentList
  attachmentListVisible.value = true
}

function resetAttachmentPreview() {
  revokeAttachmentObjectUrl(attachmentPreviewUrl.value)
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
    try {
      attachmentPreviewTitle.value = attachment?.name || extractFileName(resource) || '文件预览'
      attachmentPreviewType.value = isImageAttachment(attachment) ? 'image' : 'pdf'
      attachmentPreviewUrl.value = await fetchAttachmentObjectUrl(resource)
      attachmentPreviewVisible.value = Boolean(attachmentPreviewUrl.value)
      if (!attachmentPreviewVisible.value) {
        return await openAttachment(attachment)
      }
      return true
    } catch (_error) {
      return await openAttachment(attachment)
    }
  }

  attachmentPreviewLoading.value = true
  resetAttachmentPreview()
  try {
    const importedExcelFilename = getImportedExcelFilename(resource)
    if (importedExcelFilename) {
      try {
        attachmentPreviewTitle.value = attachment?.name || extractFileName(resource) || '文件预览'
        attachmentPreviewType.value = 'excel'
        attachmentPreviewSheets.value = dataOf(await previewExcel(importedExcelFilename))
        attachmentPreviewActiveSheet.value = Object.keys(attachmentPreviewSheets.value)[0] || ''
        attachmentPreviewVisible.value = true
        return true
      } catch (_excelPreviewError) {
        resetAttachmentPreview()
      }
    }

    const previewResult = dataOf(await previewContractAttachment(resource))
    if (!previewResult?.type || previewResult.type === 'direct') {
      return await openAttachment({
        ...attachment,
        url: previewResult?.url || resource,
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
    return await openAttachment(attachment)
  } finally {
    attachmentPreviewLoading.value = false
  }
}

async function previewAttachment(attachment) {
  if (canPreviewAttachment(attachment)) {
    await openAttachmentPreview(attachment)
    return
  }
  if (!(await openAttachment(attachment))) {
    const fallbackUrl = resolveAttachmentUrl(attachment?.url)
    if (!fallbackUrl) {
      ElMessage.warning('该附件类型暂不支持预览')
      return
    }
    window.location.href = fallbackUrl
  }
}

async function downloadAttachment(attachment) {
  try {
    if (!(await downloadAttachmentWithAuth(attachment))) {
      ElMessage.warning('附件链接无效')
    }
  } catch (error) {
    ElMessage.warning(error?.message || '附件下载失败')
  }
}

async function getContractProgress() {
  const projects = relatedProjectList.value || []
  if (!projects.length) {
    contractProgress.value = {
      projectCount: 0,
      completedProjects: 0,
      totalNodes: 0,
      completedNodes: 0,
      progress: 0,
    }
    return
  }

  const completedProjects = projects.filter((item) => Number(item.status) === 5).length

  try {
    if (contract.value.id || contract.value.contractNo) {
      const driveRes = await getProductionDriveNodeDetail({
        node_type: 'contract',
        node_id: contract.value.id || undefined,
        node_no: contract.value.contractNo || undefined,
      })
      const driveDetail = dataOf(driveRes)
      const driveSummary = driveDetail?.summary || {}
      const driveProgress = Number(driveSummary.progress)
      if (Number.isFinite(driveProgress)) {
        contractProgress.value = {
          projectCount: projects.length,
          completedProjects,
          totalNodes: 0,
          completedNodes: 0,
          progress: Math.max(0, Math.min(100, driveProgress)),
        }
        return
      }
    }
  } catch (_error) {
    // Fallback to legacy project-node progress aggregation below.
  }

  const progressResults = await Promise.all(
    projects.map(async (item) => {
      if (!item?.id) return { totalNodes: 0, completedNodes: 0, totalMolds: 0, progress: 0 }
      try {
        const res = await getProjectProgress(item.id)
        const raw = dataOf(res)
        return {
          totalNodes: Number(raw.totalNodes ?? raw.total_nodes ?? 0),
          completedNodes: Number(raw.completedNodes ?? raw.completed_nodes ?? 0),
          totalMolds: Number(raw.totalMolds ?? raw.total_molds ?? 0),
          progress: Number(raw.progress ?? 0),
        }
      } catch (_error) {
        return { totalNodes: 0, completedNodes: 0, totalMolds: 0, progress: 0 }
      }
    })
  )

  const totalNodes = progressResults.reduce((sum, item) => sum + Number(item.totalNodes || 0), 0)
  const completedNodes = progressResults.reduce((sum, item) => sum + Number(item.completedNodes || 0), 0)
  const totalItems = progressResults.reduce(
    (sum, item) => sum + Number(item.totalNodes || 0) + Number(item.totalMolds || 0),
    0
  )
  const weightedProgress = totalItems > 0
    ? progressResults.reduce((sum, item) => {
        const itemWeight = Number(item.totalNodes || 0) + Number(item.totalMolds || 0)
        return sum + Number(item.progress || 0) * itemWeight
      }, 0) / totalItems
    : NaN
  const averageProgress = progressResults.length
    ? progressResults.reduce((sum, item) => sum + Number(item.progress || 0), 0) / progressResults.length
    : NaN
  const progress = Number.isFinite(weightedProgress)
    ? Number(weightedProgress.toFixed(1))
    : Number.isFinite(averageProgress)
      ? Number(averageProgress.toFixed(1))
      : Math.round((completedProjects / projects.length) * 100)

  contractProgress.value = {
    projectCount: projects.length,
    completedProjects,
    totalNodes,
    completedNodes,
    progress,
  }
}

async function getRelatedProjects() {
  if (!contract.value.contractNo) {
    relatedProjectList.value = []
    await getContractProgress()
    persistDetailState()
    return
  }

  projectLoading.value = true
  try {
    const res = await listProject({
      pageNum: 1,
      pageSize: 100,
      contractNo: contract.value.contractNo,
    })
    relatedProjectList.value = res?.rows ?? []
    await getContractProgress()
    persistDetailState()
  } finally {
    projectLoading.value = false
  }
}

async function getChangeRecords() {
  if (!contract.value.id) {
    changeList.value = []
    persistDetailState()
    return
  }

  changeLoading.value = true
  try {
    const res = await listContractChange(contract.value.id)
    changeList.value = Array.isArray(res) ? res : res?.data || []
    persistDetailState()
  } finally {
    changeLoading.value = false
  }
}

async function getDetail() {
  const contractId = route.params.contractId
  if (!contractId) {
    ElMessage.warning('缺少合同ID')
    goBack()
    return
  }

  loading.value = true
  try {
    const res = await getContract(contractId)
    contract.value = { ...newContract(), ...normalizeContract(dataOf(res)) }
    await Promise.all([getRelatedProjects(), getChangeRecords(), getPaymentPlans(), getPaymentRecords()])
    persistDetailState()
  } finally {
    loading.value = false
  }
}

function openProjectDetail(row) {
  if (!row?.id) return
  router.push('/system/project-detail/index/' + row.id)
}

function resetContractEditForm() {
  contractEditRef.value?.resetFields?.()
  contractEditForm.value = newContractForm()
}

function handleRefreshCurrentTab() {
  if (activeTab.value === 'changes') {
    getChangeRecords()
    return
  }
  if (activeTab.value === 'payment') {
    getPaymentPlans()
    getPaymentRecords()
    return
  }
  getRelatedProjects()
}

function goBack() {
  if (window.history.length > 1) {
    router.back()
    return
  }
  router.push('/data/contract')
}

function handleEdit() {
  if (!contract.value?.id) return
  contractEditForm.value = {
    ...newContractForm(),
    ...normalizeContractForm(contract.value),
  }
  contractEditVisible.value = true
}

function submitContractEditForm() {
  contractEditRef.value?.validate(async (valid) => {
    if (!valid) return
    await updateContract(contractEditForm.value)
    ElMessage.success('修改成功')
    contractEditVisible.value = false
    await getDetail()
  })
}

onMounted(() => {
  const contractId = route.params.contractId
  const restored = restoreDetailState(contractId)
  syncActiveTabFromRoute()
  if (!restored) {
    getDetail()
  }
})
onActivated(() => {
  syncActiveTabFromRoute()
})

watch(
  () => route.params.contractId,
  (contractId, previousContractId) => {
    if (contractId && contractId !== previousContractId) {
      const restored = restoreDetailState(contractId)
      syncActiveTabFromRoute()
      if (!restored) {
        getDetail()
      }
    }
  }
)

watch(
  () => route.query.tab,
  () => {
    syncActiveTabFromRoute()
    persistDetailState()
  },
  { immediate: true }
)
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
}



.summary-row {
  align-items: stretch;
}

.summary-col {
  display: flex;
}

.summary-card {
  width: 100%;
}

.summary-card :deep(.el-card__body) {
  height: calc(100% - 57px);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.tabs-section {
  position: relative;
}

.payment-section + .payment-section {
  margin-top: 22px;
}

.payment-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
}

.payment-section-title-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.payment-section-indicator {
  width: 3px;
  height: 18px;
  border-radius: 2px;
  background: var(--el-color-primary);
  flex-shrink: 0;
}

.payment-section-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  letter-spacing: 0.2px;
}

.payment-section-action {
  padding: 0 4px;
  font-size: 14px;
  font-weight: 500;
}

.payment-table-card {
  overflow: hidden;
  border: 1px solid var(--el-border-color-light);
  border-radius: 12px;
  background: var(--el-bg-color-overlay);
  box-shadow: var(--el-box-shadow-light);
}

.payment-table-card :deep(.el-table) {
  --el-table-border-color: var(--el-border-color-light);
}

.payment-table-card :deep(.el-table__inner-wrapper::before) {
  display: none;
}

.tabs-add-project {
  position: absolute;
  top: 0;
  right: 80px;
  z-index: 2;
  height: 40px;
  padding: 0 4px;
}

.tabs-add-change {
  position: absolute;
  top: 0;
  right: 164px;
  z-index: 2;
  height: 40px;
  padding: 0 4px;
}

.tabs-launch-change {
  position: absolute;
  top: 0;
  right: 80px;
  z-index: 2;
  height: 40px;
  padding: 0 4px;
}

.tabs-refresh {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 2;
  height: 40px;
  padding: 0 4px;
}

.contract-tabs :deep(.el-tabs__header) {
  padding-right: 320px;
}

.contract-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}

.contract-tabs :deep(.el-tabs__nav) {
  position: relative;
}

.contract-tabs :deep(.el-tabs__nav)::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 2px;
  background-color: var(--el-border-color-lighter);
  z-index: 0;
}

.contract-tabs :deep(.el-tabs__item) {
  position: relative;
  z-index: 1;
}

.progress-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 240px;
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

.progress-stats {
  display: flex;
  justify-content: center;
  gap: 36px;
  margin-top: 20px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-value {
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.stat-label {
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.contract-descriptions :deep(.el-descriptions__label.is-bordered-label) {
  width: 110px;
  white-space: nowrap;
}

.contract-descriptions :deep(.el-descriptions__content) {
  word-break: break-word;
}

.contract-attachment-preview-image {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 240px;
}

.contract-attachment-preview-image img {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

.contract-attachment-preview-pdf {
  width: 100%;
  min-height: 70vh;
  border: none;
}

@media (max-width: 1200px) {
  .summary-col {
    display: block;
  }

  .summary-card :deep(.el-card__body) {
    height: auto;
  }

  .progress-container {
    min-height: 220px;
  }

  .payment-section-header {
    flex-wrap: wrap;
    align-items: flex-start;
  }
}
</style>
