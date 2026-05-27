<template>
  <div class="app-container" v-loading="detailLoading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="text-large font-600 mr-3">项目详情 - {{ project.projectNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button type="primary" @click="handleUpdate">编辑</el-button>
      </template>
    </el-page-header>

    <el-row :gutter="20">
      <el-col :span="18">
        <el-card class="mb20" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>基本信息</span>
            </div>
          </template>
          <el-descriptions :column="3" border>
            <el-descriptions-item label="项目编号">{{ project.projectNo || '-' }}</el-descriptions-item>
            <el-descriptions-item label="项目名称">{{ project.projectName || '-' }}</el-descriptions-item>
            <el-descriptions-item label="合同编号">{{ project.contractNo || '-' }}</el-descriptions-item>
            <el-descriptions-item label="项目类型">
              <el-tag :type="typeTag(project.projectType)">{{ typeLabel(project.projectType) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="是否委外">
              <el-tag :type="Number(project.isOutsourcing) === 1 ? 'danger' : 'success'">
                {{ Number(project.isOutsourcing) === 1 ? '是' : '否' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="委外类型">{{ outsourceTypeLabel(project.outsourceType) }}</el-descriptions-item>
            <el-descriptions-item label="项目状态">
              <el-tag :type="statusTag(project.status)">{{ statusLabel(project.status) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="计划开始">{{ project.startDate || '-' }}</el-descriptions-item>
            <el-descriptions-item label="计划完成">{{ project.endDate || '-' }}</el-descriptions-item>
            <el-descriptions-item label="实际开始">{{ project.actualStartDate || '-' }}</el-descriptions-item>
            <el-descriptions-item label="实际完成">{{ project.actualEndDate || '-' }}</el-descriptions-item>
            <el-descriptions-item :span="2" label="备注">{{ project.remark || '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="mb20 info-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>项目进度</span>
            </div>
          </template>
          <div class="progress-container">
            <el-progress :percentage="projectProgress.progress" :width="150" type="dashboard">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">总进度</span>
              </template>
            </el-progress>
            <div class="progress-current-node">
              <span class="progress-current-node__label">当前节点</span>
              <span class="progress-current-node__value">{{ currentProjectNodeText }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="tabs-section">
      <el-button
        class="tabs-add-package"
        link
        type="primary"
        :icon="Plus"
        @click="handleOpenPackageDialog"
        v-if="activeTab === 'outsourcePackage'"
      >
        新增承接信息
      </el-button>
      <el-button
        class="tabs-add-design-change"
        link
        type="primary"
        :icon="Plus"
        @click="handleOpenDesignChangeDialog"
        v-if="activeTab === 'designChanges'"
      >
        新增设变
      </el-button>
      <el-button
        class="tabs-add-delay-agreement"
        link
        type="primary"
        :icon="Plus"
        @click="handleOpenDelayAgreementDialog"
        v-if="activeTab === 'delayAgreements'"
      >
        新增延期协议
      </el-button>
      <el-button
        class="tabs-add-quality-agreement"
        link
        type="primary"
        :icon="Plus"
        @click="handleOpenQualityAgreementDialog"
        v-if="activeTab === 'qualityAgreements'"
      >
        新增质量协议
      </el-button>
      <el-button
        class="tabs-add-node"
        link
        type="primary"
        :icon="Plus"
        @click="handleAddNode"
        v-if="activeTab === 'nodes'"
      >
        新增节点
      </el-button>
      <el-button
        class="tabs-add-amount"
        link
        type="primary"
        :icon="Plus"
        @click="handleAddAmount"
        v-if="activeTab === 'payment'"
      >
        新增金额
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
      <el-tabs v-model="activeTab" class="project-tabs">
      <el-tab-pane label="项目节点" name="nodes">
        <el-table :data="nodeList" v-loading="nodesLoading" border stripe>
          <el-table-column align="center" label="节点名称" min-width="150" prop="nodeName" />
          <el-table-column align="center" label="节点类型" min-width="120" prop="nodeType">
            <template #default="scope">
              <el-tag>{{ scope.row.nodeType }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="责任部门" min-width="130">
            <template #default="scope">
              {{ nodeDeptText(scope.row) }}
            </template>
          </el-table-column>
          <el-table-column align="center" label="责任人" min-width="120">
            <template #default="scope">
              {{ nodeOwnerText(scope.row) }}
            </template>
          </el-table-column>
          <el-table-column align="center" label="计划开始" min-width="110" prop="planStartDate">
            <template #default="scope">{{ dateText(scope.row.planStartDate) }}</template>
          </el-table-column>
          <el-table-column align="center" label="计划完成" min-width="110" prop="planEndDate">
            <template #default="scope">{{ dateText(scope.row.planEndDate) }}</template>
          </el-table-column>
          <el-table-column align="center" label="实际开始" min-width="110" prop="actualStartDate">
            <template #default="scope">{{ dateText(scope.row.actualStartDate) }}</template>
          </el-table-column>
          <el-table-column align="center" label="实际完成" min-width="110" prop="actualEndDate">
            <template #default="scope">{{ dateText(scope.row.actualEndDate) }}</template>
          </el-table-column>
          <el-table-column align="center" label="进度" min-width="150" prop="progress">
            <template #default="scope">
              <el-progress :percentage="scope.row.progress || 0" :stroke-width="10" />
            </template>
          </el-table-column>
          <el-table-column align="center" label="状态" min-width="100" prop="status">
            <template #default="scope">
              <el-tag :type="nodeStatusTag(scope.row.status)">{{ nodeStatusLabel(scope.row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" class-name="small-padding fixed-width" label="操作" width="150">
            <template #default="scope">
              <el-button link icon="Edit" type="primary" @click="handleUpdateNode(scope.row)">修改</el-button>
              <el-button link icon="Delete" type="primary" @click="handleDeleteNode(scope.row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="关联模具" name="molds">
        <el-table class="project-mold-table" :data="moldList" v-loading="moldsLoading" border stripe>
          <el-table-column align="center" label="模具编号" prop="moldNo" min-width="15%" />
          <el-table-column align="center" label="模具名称" prop="moldName" min-width="34%" show-overflow-tooltip />
          <el-table-column align="center" label="模具类型" prop="moldType" min-width="12%">
            <template #default="scope">
              <el-tag :type="moldTypeTag(scope.row.moldType)">{{ moldTypeLabel(scope.row.moldType) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="状态" prop="status" min-width="12%">
            <template #default="scope">
              <el-tag :type="projectMoldStatusTag(scope.row.status)">{{ projectMoldStatusLabel(scope.row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="计划开始" prop="plannedStartTime" min-width="12%">
            <template #default="scope">{{ dateText(scope.row.plannedStartTime) }}</template>
          </el-table-column>
          <el-table-column align="center" label="计划完成" prop="plannedEndTime" min-width="12%">
            <template #default="scope">{{ dateText(scope.row.plannedEndTime) }}</template>
          </el-table-column>
          <el-table-column align="center" fixed="right" label="操作" min-width="10%">
            <template #default="scope">
              <el-tooltip content="详情" placement="top">
                <el-button link type="primary" icon="View" @click.stop="handleMoldDetail(scope.row)"></el-button>
              </el-tooltip>
              <el-tooltip content="修改" placement="top">
                <el-button link type="primary" icon="Edit" @click.stop="handleMoldUpdate(scope.row)"></el-button>
              </el-tooltip>
              <el-tooltip content="删除" placement="top">
                <el-button link type="primary" icon="Delete" @click.stop="handleMoldDelete(scope.row)"></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="金额汇总" name="payment">
        <el-table :data="moldAmountList" v-loading="moldAmountLoading" border stripe>
          <el-table-column align="center" label="模具编号" prop="moldNo" min-width="140" />
          <el-table-column align="center" label="单价" prop="unitPrice" min-width="120" />
          <el-table-column align="center" label="数量" prop="quantity" min-width="100" />
          <el-table-column align="center" label="总金额" prop="totalAmount" min-width="120" />
          <el-table-column align="center" label="税率" min-width="100">
            <template #default="scope">
              {{ scope.row.taxRate ? `${scope.row.taxRate}%` : '-' }}
            </template>
          </el-table-column>
          <el-table-column align="center" label="金额类型" min-width="120">
            <template #default="scope">
              {{ amountTypeLabel(scope.row.amountType || scope.row.amount_type) }}
            </template>
          </el-table-column>
          <el-table-column align="center" label="备注" prop="remark" min-width="180" show-overflow-tooltip />
          <el-table-column align="center" fixed="right" label="操作" width="120">
            <template #default="scope">
              <el-button link type="primary" icon="Edit" @click.stop="handleAmountUpdate(scope.row)">修改</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane v-if="showOutsourcePackage" label="外部整套承接" name="outsourcePackage">
        <div v-loading="packageLoading">
          <el-table v-if="packageTableData.length" :data="packageTableData" border>
            <el-table-column align="center" label="承接单号" min-width="160" prop="packageNo" />
            <el-table-column align="center" label="承接名称" min-width="220" prop="packageName" />
            <el-table-column align="center" label="承接状态" min-width="110" prop="status">
              <template #default="scope">
                <el-tag :type="packageStatusTag(scope.row.status)">
                  {{ packageStatusLabel(scope.row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column align="center" label="当前节点" min-width="140" prop="currentNode">
              <template #default="scope">
                {{ packageNodeLabel(scope.row.currentNode) }}
              </template>
            </el-table-column>
            <el-table-column align="center" label="责任人" min-width="120" prop="responsibleUserName" />
            <el-table-column align="center" label="供应商" min-width="140" prop="supplierName" />
            <el-table-column align="center" label="采购合同号" min-width="160" prop="contractNo" />
            <el-table-column align="center" label="最近更新" min-width="160">
              <template #default="scope">
                {{ datetimeText(scope.row.updatedAt || scope.row.createdAt) }}
              </template>
            </el-table-column>
            <el-table-column align="center" label="备注" min-width="180" prop="remark" show-overflow-tooltip />
            <el-table-column align="center" fixed="right" label="操作" width="120">
              <template #default>
                <el-button link type="primary" @click="handleOpenPackageDialog">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>

          <el-empty v-else description="暂无承接信息">
          </el-empty>

          <section v-if="outsourceProgressCards.length" class="outsource-progress-board">
            <div class="outsource-progress-board__header">
              <div>
                <div class="outsource-progress-board__eyebrow">PACKAGE FLOW</div>
                <div class="outsource-progress-board__title">承接节点进度</div>
              </div>
              <div class="outsource-progress-board__summary">
                <div class="outsource-progress-board__stat">
                  <span class="outsource-progress-board__stat-label">当前阶段</span>
                  <span class="outsource-progress-board__stat-value">{{ outsourceProgressSummary.currentLabel }}</span>
                </div>
                <div class="outsource-progress-board__stat">
                  <span class="outsource-progress-board__stat-label">已完成</span>
                  <span class="outsource-progress-board__stat-value">{{ outsourceProgressSummary.doneCount }}/{{ outsourceProgressSummary.totalCount }}</span>
                </div>
                <div class="outsource-progress-board__stat">
                  <span class="outsource-progress-board__stat-label">推进状态</span>
                  <span class="outsource-progress-board__stat-value">{{ outsourceProgressSummary.statusLabel }}</span>
                </div>
              </div>
            </div>

            <div class="outsource-progress-track">
              <div
                v-for="(item, index) in outsourceProgressCards"
                :key="item.key"
                class="outsource-progress-card"
                :class="[`is-${item.status}`, { 'is-current': item.isCurrent }]"
              >
                <div class="outsource-progress-card__step">
                  <span>{{ String(index + 1).padStart(2, '0') }}</span>
                </div>
                <div class="outsource-progress-card__main">
                  <div class="outsource-progress-card__label">{{ item.label }}</div>
                  <div class="outsource-progress-card__meta">
                    <el-tag size="small" effect="light" :type="outsourceStepStatusTag(item.status)">
                      {{ outsourceStepStatusLabel(item.status) }}
                    </el-tag>
                    <span class="outsource-progress-card__hint">{{ item.hint }}</span>
                  </div>
                </div>
                <div v-if="index < outsourceProgressCards.length - 1" class="outsource-progress-card__line"></div>
              </div>
            </div>
          </section>

        </div>
      </el-tab-pane>

      <el-tab-pane v-if="showOutsourcePackage" label="延期协议" name="delayAgreements">
        <el-table :data="delayAgreementList" v-loading="delayAgreementLoading" border stripe>
          <el-table-column align="center" label="协议编号" min-width="150" prop="agreementNo" />
          <el-table-column align="center" label="原交期" min-width="120">
            <template #default="scope">{{ dateText(scope.row.originalDate) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="新交期" min-width="120">
            <template #default="scope">{{ dateText(scope.row.newDate) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="延期天数" min-width="100" prop="delayDays" />
          <el-table-column align="center" label="责任归属" min-width="120" prop="responsibilityType" />
          <el-table-column align="center" label="扣款金额" min-width="120" prop="deductionAmount" />
          <el-table-column align="center" label="状态" min-width="110">
            <template #default="scope">
              <el-tag :type="delayAgreementStatusTag(scope.row.status)">{{ delayAgreementStatusLabel(scope.row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="签署状态" min-width="110">
            <template #default="scope">
              <el-tag :type="delayAgreementSignTag(scope.row.signStatus)">{{ delayAgreementSignLabel(scope.row.signStatus) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="备注" min-width="180" prop="remark" show-overflow-tooltip />
          <el-table-column align="center" label="操作" width="100" fixed="right">
            <template #default="scope">
              <el-button link type="primary" @click="handleOpenDelayAgreementDialog(scope.row)">编辑</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane v-if="showOutsourcePackage" label="质量协议" name="qualityAgreements">
        <el-table :data="qualityAgreementList" v-loading="qualityAgreementLoading" border stripe>
          <el-table-column align="center" label="协议编号" min-width="150" prop="agreementNo" />
          <el-table-column align="center" label="事故标题" min-width="180" prop="qualityIssueTitle" show-overflow-tooltip />
          <el-table-column align="center" label="责任归属" min-width="120" prop="responsibilityType" />
          <el-table-column align="center" label="扣款金额" min-width="120" prop="deductionAmount" />
          <el-table-column align="center" label="状态" min-width="110">
            <template #default="scope">
              <el-tag :type="qualityAgreementStatusTag(scope.row.status)">{{ qualityAgreementStatusLabel(scope.row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="签署状态" min-width="110">
            <template #default="scope">
              <el-tag :type="qualityAgreementSignTag(scope.row.signStatus)">{{ qualityAgreementSignLabel(scope.row.signStatus) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="依据附件" min-width="180" prop="evidenceFiles" show-overflow-tooltip />
          <el-table-column align="center" label="备注" min-width="180" prop="remark" show-overflow-tooltip />
          <el-table-column align="center" label="操作" width="100" fixed="right">
            <template #default="scope">
              <el-button link type="primary" @click="handleOpenQualityAgreementDialog(scope.row)">编辑</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane v-if="showOutsourcePackage" label="设变记录" name="designChanges">
        <el-table :data="designChangeList" v-loading="designChangeLoading" border stripe>
          <el-table-column align="center" label="设变单号" min-width="140" prop="changeNo" />
          <el-table-column align="center" label="设变名称" min-width="220" prop="changeName" show-overflow-tooltip />
          <el-table-column align="center" label="类型" min-width="100">
            <template #default="scope">{{ designChangeTypeLabel(scope.row.changeType) }}</template>
          </el-table-column>
          <el-table-column align="center" label="预计影响(天)" min-width="110" prop="estimatedDays" />
          <el-table-column align="center" label="预计费用" min-width="120" prop="estimatedCost" />
          <el-table-column align="center" label="状态" min-width="110">
            <template #default="scope">
              <el-tag :type="designChangeStatusTag(scope.row.status)">{{ designChangeStatusLabel(scope.row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="合同联动" min-width="110">
            <template #default="scope">
              <el-tag :type="scope.row.generatedContractChangeId ? 'success' : 'info'">
                {{ scope.row.generatedContractChangeId ? '已生成' : '未生成' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="申请日期" min-width="120">
            <template #default="scope">{{ dateText(scope.row.applyDate) || '-' }}</template>
          </el-table-column>
          <el-table-column align="center" label="操作" width="240" fixed="right">
            <template #default="scope">
              <el-button
                v-if="Number(scope.row.status) === 1"
                link
                type="primary"
                @click="handleSubmitDesignChange(scope.row)"
              >
                提交
              </el-button>
              <el-button
                v-if="Number(scope.row.status) === 2"
                link
                type="primary"
                @click="handleReviewDesignChange(scope.row, 1)"
              >
                评审通过
              </el-button>
              <el-button
                v-if="Number(scope.row.status) === 2"
                link
                type="danger"
                @click="handleReviewDesignChange(scope.row, 0)"
              >
                评审驳回
              </el-button>
              <el-button
                v-if="Number(scope.row.status) === 3"
                link
                type="primary"
                @click="handleConfirmDesignChange(scope.row, 1)"
              >
                确认执行
              </el-button>
              <el-button
                v-if="Number(scope.row.status) === 3"
                link
                type="danger"
                @click="handleConfirmDesignChange(scope.row, 0)"
              >
                确认拒绝
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      </el-tabs>
    </div>

    <el-dialog title="修改项目" v-model="projectDialogOpen" width="700px" append-to-body>
      <el-form ref="projectFormRef" :model="projectForm" :rules="projectRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目编号" prop="projectNo">
              <el-input v-model="projectForm.projectNo" placeholder="请输入项目编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="合同编号" prop="contractNo">
              <el-input v-model="projectForm.contractNo" placeholder="请输入合同编号" />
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
            <el-form-item label="项目状态" prop="status">
              <el-select v-model="projectForm.status" placeholder="请选择状态" style="width: 100%">
                <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始" prop="startDate">
              <el-date-picker
                v-model="projectForm.startDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划开始日期"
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
            <el-form-item label="实际开始" prop="actualStartDate">
              <el-date-picker
                v-model="projectForm.actualStartDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际开始日期"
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
          <el-button @click="projectDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="修改模具" v-model="moldDialogOpen" width="720px" append-to-body>
      <el-form ref="moldFormRef" :model="moldForm" :rules="moldRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具编号" prop="moldNo">
              <el-input v-model="moldForm.moldNo" placeholder="请输入模具编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号" prop="projectNo">
              <el-input v-model="moldForm.projectNo" placeholder="请输入项目编号" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="模具名称" prop="moldName">
          <el-input v-model="moldForm.moldName" placeholder="请输入模具名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具类型" prop="moldType">
              <el-select v-model="moldForm.moldType" placeholder="请选择模具类型" style="width: 100%">
                <el-option v-for="item in moldTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="穴数" prop="cavityNum">
              <el-input-number v-model="moldForm.cavityNum" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="材质" prop="material">
              <el-input v-model="moldForm.material" placeholder="请输入材质" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="moldForm.weight" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="moldForm.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="moldForm.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="moldForm.status" placeholder="请选择状态" style="width: 100%" @change="handleMoldStatusChange">
                <el-option label="设计中" value="designing" />
                <el-option label="加工中" value="machining" />
                <el-option label="装配中" value="assembling" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="moldForm.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始时间" prop="plannedStartTime">
              <el-date-picker
                v-model="moldForm.plannedStartTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划开始时间"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成时间" prop="plannedEndTime">
              <el-date-picker
                v-model="moldForm.plannedEndTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划完成时间"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际开始时间" prop="actualStartTime">
              <el-date-picker
                v-model="moldForm.actualStartTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际开始时间"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成时间" prop="actualEndTime">
              <el-date-picker
                v-model="moldForm.actualEndTime"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际完成时间"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="装配状态" prop="assemblyStatus">
              <el-select
                v-model="moldForm.assemblyStatus"
                placeholder="请选择装配状态"
                style="width: 100%"
                :disabled="moldForm.status !== 'assembling'"
                @change="handleMoldAssemblyStatusChange"
              >
                <el-option label="未装配" :value="0" />
                <el-option label="装配中" :value="1" />
                <el-option label="装配完成" :value="2" />
                <el-option label="装配异常" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否外协" prop="isOutsourced">
              <el-select v-model="moldForm.isOutsourced" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="外协供应商" prop="outsourceSupplierName">
              <el-input
                v-model="moldForm.outsourceSupplierName"
                placeholder="请输入外协供应商"
                :disabled="Number(moldForm.isOutsourced) !== 1"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="moldForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitMoldForm">确 定</el-button>
          <el-button @click="moldDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="amountForm.id ? '新增信息' : '新增金额'" v-model="amountDialogOpen" width="680px" append-to-body>
      <el-form ref="amountFormRef" :model="amountForm" :rules="amountRules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联模具" prop="moldId">
              <el-select v-model="amountForm.moldId" placeholder="请选择模具" style="width: 100%" @change="handleAmountMoldChange">
                <el-option
                  v-for="item in moldList"
                  :key="item.id"
                  :label="`${item.moldNo || ''}${item.moldName ? ' / ' + item.moldName : ''}`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具编号">
              <el-input v-model="amountForm.moldNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="单价" prop="unitPrice">
              <el-input-number v-model="amountForm.unitPrice" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="amountForm.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="总金额" prop="totalAmount">
              <el-input-number v-model="amountForm.totalAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="税率" prop="taxRate">
              <el-input-number v-model="amountForm.taxRate" :min="0" :max="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="税额" prop="taxAmount">
              <el-input-number v-model="amountForm.taxAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="未税金额" prop="pretaxAmount">
              <el-input-number v-model="amountForm.pretaxAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="金额类型" prop="amountType">
          <el-select v-model="amountForm.amountType" placeholder="请选择金额类型" style="width: 100%">
            <el-option v-for="item in amountTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="amountForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="amountSaving" @click="submitAmountForm">保 存</el-button>
          <el-button @click="amountDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="nodeDialogTitle" v-model="nodeDialogOpen" width="600px" append-to-body>
      <el-form ref="nodeFormRef" :model="nodeForm" :rules="nodeRules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="节点名称" prop="nodeName">
              <el-input v-model="nodeForm.nodeName" placeholder="请输入节点名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="节点编码" prop="nodeCode">
              <el-input v-model="nodeForm.nodeCode" placeholder="请输入节点编码" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="节点类型" prop="nodeType">
              <el-select v-model="nodeForm.nodeType" placeholder="请选择节点类型" style="width: 100%">
                <el-option v-for="item in nodeTypeOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="节点状态" prop="status">
              <el-select v-model="nodeForm.status" placeholder="请选择状态" style="width: 100%">
                <el-option v-for="item in nodeStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始" prop="planStartDate">
              <el-date-picker
                v-model="nodeForm.planStartDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划开始"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="planEndDate">
              <el-date-picker
                v-model="nodeForm.planEndDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择计划完成"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际开始" prop="actualStartDate">
              <el-date-picker
                v-model="nodeForm.actualStartDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际开始"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成" prop="actualEndDate">
              <el-date-picker
                v-model="nodeForm.actualEndDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择实际完成"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="进度(%)" prop="progress">
              <el-input-number v-model="nodeForm.progress" :min="0" :max="100" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="排序" prop="sortOrder">
              <el-input-number v-model="nodeForm.sortOrder" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="nodeForm.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitNodeForm">确 定</el-button>
          <el-button @click="nodeDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog
      :title="hasPackageRecord ? '编辑承接信息' : '新增承接信息'"
      v-model="packageDialogOpen"
      width="720px"
      append-to-body
    >
      <el-form ref="packageFormRef" :model="packageForm" :rules="packageRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="承接单号">
              <el-input :model-value="packageForm.packageNo || '系统自动生成'" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="采购合同号" prop="contractNo">
              <el-input v-model="packageForm.contractNo" placeholder="请输入采购合同号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="承接名称" prop="packageName">
          <el-input v-model="packageForm.packageName" placeholder="请输入承接名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="承接状态" prop="status">
              <el-select v-model="packageForm.status" placeholder="请选择承接状态" style="width: 100%">
                <el-option v-for="item in packageStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="当前节点" prop="currentNode">
              <el-select v-model="packageForm.currentNode" placeholder="请选择当前节点" style="width: 100%">
                <el-option v-for="item in packageNodeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="责任人" prop="responsibleUserName">
              <el-input v-model="packageForm.responsibleUserName" placeholder="请输入责任人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="supplierName">
              <el-input v-model="packageForm.supplierName" placeholder="请输入供应商" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="packageForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="packageSaving" @click="submitPackageForm">保 存</el-button>
          <el-button @click="packageDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="新增设变" v-model="designChangeDialogOpen" width="760px" append-to-body>
      <el-form ref="designChangeFormRef" :model="designChangeForm" :rules="designChangeRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="设变单号" prop="changeNo">
              <el-input v-model="designChangeForm.changeNo" placeholder="请输入设变单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设变类型" prop="changeType">
              <el-select v-model="designChangeForm.changeType" placeholder="请选择设变类型" style="width: 100%">
                <el-option v-for="item in designChangeTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="设变名称" prop="changeName">
          <el-input v-model="designChangeForm.changeName" placeholder="请输入设变名称" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="预计费用" prop="estimatedCost">
              <el-input-number v-model="designChangeForm.estimatedCost" :precision="2" :step="0.01" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计影响天数" prop="estimatedDays">
              <el-input-number v-model="designChangeForm.estimatedDays" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="设变原因" prop="reason">
          <el-input v-model="designChangeForm.reason" type="textarea" :rows="2" placeholder="请输入设变原因" />
        </el-form-item>
        <el-form-item label="设变内容" prop="changeContent">
          <el-input v-model="designChangeForm.changeContent" type="textarea" :rows="3" placeholder="请输入设变内容" />
        </el-form-item>
        <el-form-item label="影响分析" prop="impactAnalysis">
          <el-input v-model="designChangeForm.impactAnalysis" type="textarea" :rows="2" placeholder="请输入影响分析" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="designChangeSaving" @click="submitDesignChangeForm">保 存</el-button>
          <el-button @click="designChangeDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog
      :title="delayAgreementForm.id ? '编辑延期协议' : '新增延期协议'"
      v-model="delayAgreementDialogOpen"
      width="760px"
      append-to-body
    >
      <el-form ref="delayAgreementFormRef" :model="delayAgreementForm" :rules="delayAgreementRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="协议编号">
              <el-input :model-value="delayAgreementForm.agreementNo || '系统自动生成'" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="责任归属" prop="responsibilityType">
              <el-input v-model="delayAgreementForm.responsibilityType" placeholder="请输入责任归属" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="原交期" prop="originalDate">
              <el-date-picker v-model="delayAgreementForm.originalDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新交期" prop="newDate">
              <el-date-picker v-model="delayAgreementForm.newDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="扣款金额" prop="deductionAmount">
              <el-input-number v-model="delayAgreementForm.deductionAmount" :precision="2" :step="0.01" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="delayAgreementForm.status" style="width: 100%">
                <el-option v-for="item in delayAgreementStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="签署状态" prop="signStatus">
              <el-select v-model="delayAgreementForm.signStatus" style="width: 100%">
                <el-option v-for="item in delayAgreementSignOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="延期原因" prop="delayReason">
          <el-input v-model="delayAgreementForm.delayReason" type="textarea" :rows="3" placeholder="请输入延期原因" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="delayAgreementForm.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="delayAgreementSaving" @click="submitDelayAgreementForm">保 存</el-button>
          <el-button @click="delayAgreementDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog
      :title="qualityAgreementForm.id ? '编辑质量协议' : '新增质量协议'"
      v-model="qualityAgreementDialogOpen"
      width="760px"
      append-to-body
    >
      <el-form ref="qualityAgreementFormRef" :model="qualityAgreementForm" :rules="qualityAgreementRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="协议编号">
              <el-input :model-value="qualityAgreementForm.agreementNo || '系统自动生成'" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="责任归属" prop="responsibilityType">
              <el-input v-model="qualityAgreementForm.responsibilityType" placeholder="请输入责任归属" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="事故标题" prop="qualityIssueTitle">
          <el-input v-model="qualityAgreementForm.qualityIssueTitle" placeholder="请输入质量事故标题" />
        </el-form-item>
        <el-form-item label="事故说明" prop="qualityIssueDesc">
          <el-input v-model="qualityAgreementForm.qualityIssueDesc" type="textarea" :rows="3" placeholder="请输入质量事故说明" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="扣款金额" prop="deductionAmount">
              <el-input-number v-model="qualityAgreementForm.deductionAmount" :precision="2" :step="0.01" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="qualityAgreementForm.status" style="width: 100%">
                <el-option v-for="item in qualityAgreementStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="签署状态" prop="signStatus">
              <el-select v-model="qualityAgreementForm.signStatus" style="width: 100%">
                <el-option v-for="item in qualityAgreementSignOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="扣款依据" prop="basisDesc">
          <el-input v-model="qualityAgreementForm.basisDesc" type="textarea" :rows="2" placeholder="请输入扣款依据" />
        </el-form-item>
        <el-form-item label="依据附件" prop="evidenceFiles">
          <el-input v-model="qualityAgreementForm.evidenceFiles" type="textarea" :rows="2" placeholder="请输入附件地址或附件说明" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="qualityAgreementForm.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="qualityAgreementSaving" @click="submitQualityAgreementForm">保 存</el-button>
          <el-button @click="qualityAgreementDialogOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ProjectDetail">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { RefreshRight, Plus } from '@element-plus/icons-vue'

import {
  addProjectQualityAgreement,
  getProject,
  getProjectDesignChanges,
  getProjectDelayAgreements,
  getProjectOutsourcePackage,
  getProjectOutsourcePackageTrace,
  getProjectQualityAgreements,
  addProjectDesignChange,
  addProjectDelayAgreement,
  confirmProjectDesignChange,
  reviewProjectDesignChange,
  submitProjectDesignChange,
  updateProject,
  updateProjectDelayAgreement,
  updateProjectQualityAgreement,
  updateProjectOutsourcePackage,
} from '@/api/system/project'
import { addMoldAmount, delMold, getMold, listMold, listMoldAmount, updateMold, updateMoldAmount } from '@/api/system/mold'
import {
  addProjectNode,
  delProjectNode,
  getNodesByProjectId,
  getProjectProgress,
  updateProjectNode,
} from '@/api/system/projectNode'
import { parseTime } from '@/utils/ruoyi'
import { clearViewState, loadViewState, saveViewState } from '@/utils/viewStateCache'

const VIEW_CACHE_TTL = 2 * 60 * 1000
const PROJECT_DETAIL_TABS = ['nodes', 'molds', 'payment', 'outsourcePackage', 'designChanges', 'delayAgreements', 'qualityAgreements']

const route = useRoute()
const router = useRouter()

const projectId = computed(() => Number(route.params.projectId))

const typeOptions = [
  { label: '新模开发', value: 1 },
  { label: '备模制作', value: 2 },
  { label: '模具改模', value: 3 },
  { label: '其他', value: 4 },
]

const projectTypeOptions = [
  { label: '新模开发', value: 1 },
  { label: '备模制作', value: 2 },
  { label: '模具改模', value: 3 },
  { label: '其他', value: 4 },
]

const moldTypeOptions = [
  { label: '新模开发', value: '新模开发' },
  { label: '备模制作', value: '备模制作' },
  { label: '模具改模', value: '模具改模' },
  { label: '其他', value: '其他' },
]

const statusOptions = [
  { label: '未开始', value: 1 },
  { label: '进行中', value: 2 },
  { label: '暂停', value: 3 },
  { label: '终止', value: 4 },
  { label: '完成', value: 5 },
]

const outsourceTypeOptions = [
  { label: '普通委外', value: 'normal' },
  { label: '外部整套承接', value: 'package' },
]

const nodeTypeOptions = ['设计', '采购', '加工', '组装', '试模', '交付']

const nodeStatusOptions = [
  { label: '未开始', value: 0 },
  { label: '进行中', value: 1 },
  { label: '完成', value: 2 },
  { label: '暂停', value: 3 },
  { label: '取消', value: 4 },
]

const packageStatusOptions = [
  { label: '待启动', value: 1 },
  { label: '进行中', value: 2 },
  { label: '待确认', value: 3 },
  { label: '已完成', value: 4 },
  { label: '已关闭', value: 5 },
]

const packageNodeOptions = [
  { label: '初始化', value: 'init' },
  { label: '采购合同', value: 'purchase_contract' },
  { label: '设变合同', value: 'change_contract' },
  { label: '质量协议', value: 'quality_agreement' },
  { label: '延期协议', value: 'delay_agreement' },
  { label: '归档完成', value: 'closed' },
]

const designChangeTypeOptions = [
  { label: '客户设变', value: 1 },
  { label: '内部设变', value: 2 },
  { label: '工艺优化', value: 3 },
]

const designChangeStatusOptions = [
  { label: '草稿', value: 1 },
  { label: '待评审', value: 2 },
  { label: '待确认', value: 3 },
  { label: '执行中', value: 4 },
  { label: '已完成', value: 5 },
  { label: '已取消', value: 6 },
]

const delayAgreementStatusOptions = [
  { label: '草稿', value: 1 },
  { label: '待确认', value: 2 },
  { label: '已生效', value: 3 },
  { label: '已完成', value: 4 },
  { label: '已关闭', value: 5 },
]

const delayAgreementSignOptions = [
  { label: '未签署', value: 1 },
  { label: '已签署', value: 2 },
]

const qualityAgreementStatusOptions = [
  { label: '草稿', value: 1 },
  { label: '待确认', value: 2 },
  { label: '已生效', value: 3 },
  { label: '已完成', value: 4 },
  { label: '已关闭', value: 5 },
]

const qualityAgreementSignOptions = [
  { label: '未签署', value: 1 },
  { label: '已签署', value: 2 },
]

const activeTab = ref('nodes')
const detailLoading = ref(false)
const moldsLoading = ref(false)
const moldAmountLoading = ref(false)
const nodesLoading = ref(false)
const packageLoading = ref(false)
const packageSaving = ref(false)
const designChangeLoading = ref(false)
const designChangeLoaded = ref(false)
const designChangeSaving = ref(false)
const delayAgreementLoading = ref(false)
const delayAgreementSaving = ref(false)
const qualityAgreementLoading = ref(false)
const qualityAgreementSaving = ref(false)
const amountSaving = ref(false)

const project = ref(newProjectForm())
const moldList = ref([])
const moldAmountList = ref([])
const nodeList = ref([])
const projectProgress = ref({ totalNodes: 0, completedNodes: 0, progress: 0 })
const packageRecord = ref(newPackageForm())
const outsourceTrace = ref({ nodeSummary: [] })
const designChangeList = ref([])
const delayAgreementList = ref([])
const qualityAgreementList = ref([])

const projectDialogOpen = ref(false)
const moldDialogOpen = ref(false)
const amountDialogOpen = ref(false)
const nodeDialogOpen = ref(false)
const packageDialogOpen = ref(false)
const designChangeDialogOpen = ref(false)
const delayAgreementDialogOpen = ref(false)
const qualityAgreementDialogOpen = ref(false)
const nodeDialogTitle = ref('新增项目节点')

const projectFormRef = ref()
const moldFormRef = ref()
const amountFormRef = ref()
const nodeFormRef = ref()
const packageFormRef = ref()
const designChangeFormRef = ref()
const delayAgreementFormRef = ref()
const qualityAgreementFormRef = ref()

const projectForm = ref(newProjectForm())
const moldForm = ref(newMoldForm())
const amountForm = ref(newAmountForm())
const nodeForm = ref(newNodeForm())
const packageForm = ref(newPackageForm())
const designChangeForm = ref(newDesignChangeForm())
const delayAgreementForm = ref(newDelayAgreementForm())
const qualityAgreementForm = ref(newQualityAgreementForm())

const showOutsourcePackage = computed(
  () => Number(project.value.isOutsourcing) === 1 && project.value.outsourceType === 'package'
)

const hasPackageRecord = computed(() => Boolean(packageRecord.value.id || packageRecord.value.packageNo))
const packageTableData = computed(() => (hasPackageRecord.value ? [packageRecord.value] : []))
const outsourceProgressCards = computed(() => buildOutsourceProgressCards())
const outsourceProgressSummary = computed(() => {
  const cards = outsourceProgressCards.value
  const doneCount = cards.filter(item => item.status === 'done').length
  const currentCard = cards.find(item => item.isCurrent) || cards.find(item => item.status === 'in_progress')
  return {
    totalCount: cards.length,
    doneCount,
    currentLabel: currentCard?.label || packageNodeLabel(packageRecord.value.currentNode) || '未开始',
    statusLabel: packageStatusLabel(packageRecord.value.status) || '-',
  }
})
const currentProjectNode = computed(() => {
  const rows = nodeList.value || []
  if (!rows.length) {
    return null
  }

  return (
    rows.find(item => Number(item.status) === 1) ||
    rows.find(item => Number(item.status) === 3) ||
    rows.find(item => Number(item.status) === 0) ||
    [...rows].reverse().find(item => Number(item.status) === 2) ||
    rows[0]
  )
})
const currentProjectNodeText = computed(() => {
  const node = currentProjectNode.value
  if (!node) {
    return '未配置'
  }

  const status = nodeStatusLabel(node.status)
  return status && status !== '-'
    ? `${node.nodeName || '未命名节点'}（${status}）`
    : node.nodeName || '未命名节点'
})
const overdueNodeCount = computed(() => (nodeList.value || []).filter(item => isProjectNodeOverdue(item)).length)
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
  status: [{ required: true, message: '请选择项目状态', trigger: 'change' }],
  outsourceType: [{ validator: validateProjectOutsourceType, trigger: 'change' }],
}

const moldRules = {
  moldNo: [{ required: true, message: '请输入模具编号', trigger: 'blur' }],
  moldName: [{ required: true, message: '请输入模具名称', trigger: 'blur' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

const amountTypeOptions = [
  { label: '新模', value: 'new_mold' },
  { label: '改模', value: 'modify_mold' },
  { label: '修模', value: 'repair_mold' },
  { label: '其他', value: 'other' },
]

function amountTypeLabel(value) {
  return amountTypeOptions.find(item => item.value === value)?.label || value || '-'
}

const amountRules = {
  moldId: [{ required: true, message: '请选择模具', trigger: 'change' }],
  unitPrice: [{ required: true, message: '请输入单价', trigger: 'blur' }],
  quantity: [{ required: true, message: '请输入数量', trigger: 'blur' }],
  totalAmount: [{ required: true, message: '请输入总金额', trigger: 'blur' }],
}

const nodeRules = {
  nodeName: [{ required: true, message: '请输入节点名称', trigger: 'blur' }],
}

const packageRules = {
  packageName: [{ required: true, message: '请输入承接名称', trigger: 'blur' }],
  status: [{ required: true, message: '请选择承接状态', trigger: 'change' }],
  currentNode: [{ required: true, message: '请选择当前节点', trigger: 'change' }],
}

const designChangeRules = {
  changeNo: [{ required: true, message: '请输入设变单号', trigger: 'blur' }],
  changeName: [{ required: true, message: '请输入设变名称', trigger: 'blur' }],
  changeType: [{ required: true, message: '请选择设变类型', trigger: 'change' }],
  reason: [{ required: true, message: '请输入设变原因', trigger: 'blur' }],
  changeContent: [{ required: true, message: '请输入设变内容', trigger: 'blur' }],
}

const delayAgreementRules = {
  originalDate: [{ required: true, message: '请选择原交期', trigger: 'change' }],
  newDate: [{ required: true, message: '请选择新交期', trigger: 'change' }],
  delayReason: [{ required: true, message: '请输入延期原因', trigger: 'blur' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

const qualityAgreementRules = {
  qualityIssueTitle: [{ required: true, message: '请输入质量事故标题', trigger: 'blur' }],
  qualityIssueDesc: [{ required: true, message: '请输入质量事故说明', trigger: 'blur' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

watch(
  () => projectForm.value.isOutsourcing,
  value => {
    if (Number(value) !== 1) {
      projectForm.value.outsourceType = undefined
      projectFormRef.value?.clearValidate?.(['outsourceType'])
    }
  }
)

watch(
  activeTab,
  value => {
    if (value === 'designChanges' && showOutsourcePackage.value && !designChangeLoaded.value && !designChangeLoading.value) {
      getDesignChanges()
    }
    persistDetailState()
  }
)

function normalizeDetailTab(tabValue) {
  const normalized = String(tabValue || '').trim()
  return PROJECT_DETAIL_TABS.includes(normalized) ? normalized : 'nodes'
}

function detailCacheKey(currentProjectId) {
  return `system:project:detail:${currentProjectId}`
}

function restoreDetailState(currentProjectId) {
  if (!currentProjectId) {
    return false
  }
  const cached = loadViewState(detailCacheKey(currentProjectId), { maxAge: VIEW_CACHE_TTL })
  if (!cached) {
    return false
  }
  if (!cached.project || !cached.project.id) {
    clearViewState(detailCacheKey(currentProjectId))
    return false
  }
  project.value = { ...newProjectForm(), ...(cached.project || {}) }
  moldList.value = Array.isArray(cached.moldList) ? cached.moldList : []
  moldAmountList.value = Array.isArray(cached.moldAmountList) ? cached.moldAmountList : []
  nodeList.value = Array.isArray(cached.nodeList) ? cached.nodeList : []
  projectProgress.value = {
    totalNodes: 0,
    completedNodes: 0,
    progress: 0,
    ...(cached.projectProgress || {}),
  }
  packageRecord.value = { ...newPackageForm(), ...(cached.packageRecord || {}) }
  outsourceTrace.value = cached.outsourceTrace && typeof cached.outsourceTrace === 'object' ? cached.outsourceTrace : { nodeSummary: [] }
  designChangeList.value = Array.isArray(cached.designChangeList) ? cached.designChangeList : []
  delayAgreementList.value = Array.isArray(cached.delayAgreementList) ? cached.delayAgreementList : []
  qualityAgreementList.value = Array.isArray(cached.qualityAgreementList) ? cached.qualityAgreementList : []
  designChangeLoaded.value = Boolean(cached.designChangeLoaded)
  activeTab.value = normalizeDetailTab(cached.activeTab)
  return true
}

function persistDetailState() {
  const currentProjectId = project.value?.id
  if (!currentProjectId) {
    return
  }
  saveViewState(detailCacheKey(currentProjectId), {
    activeTab: activeTab.value,
    project: project.value,
    moldList: moldList.value,
    moldAmountList: moldAmountList.value,
    nodeList: nodeList.value,
    projectProgress: projectProgress.value,
    packageRecord: packageRecord.value,
    outsourceTrace: outsourceTrace.value,
    designChangeList: designChangeList.value,
    delayAgreementList: delayAgreementList.value,
    qualityAgreementList: qualityAgreementList.value,
    designChangeLoaded: designChangeLoaded.value,
  })
}

function syncActiveTabFromRoute() {
  activeTab.value = normalizeDetailTab(route.query.tab || activeTab.value)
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
    actualStartDate: undefined,
    actualEndDate: undefined,
    remark: undefined,
  }
}

function newNodeForm() {
  return {
    id: undefined,
    projectId: projectId.value,
    nodeCode: undefined,
    nodeName: undefined,
    nodeType: undefined,
    planStartDate: undefined,
    planEndDate: undefined,
    actualStartDate: undefined,
    actualEndDate: undefined,
    status: 0,
    progress: 0,
    sortOrder: nodeList.value.length,
    remark: undefined,
  }
}

function newPackageForm() {
  return {
    id: undefined,
    packageNo: undefined,
    packageName: undefined,
    projectId: projectId.value,
    projectNo: undefined,
    projectName: undefined,
    contractNo: undefined,
    supplierName: undefined,
    responsibleUserName: undefined,
    status: 1,
    currentNode: 'init',
    remark: undefined,
    createdAt: undefined,
    updatedAt: undefined,
  }
}

function newDesignChangeForm() {
  return {
    changeNo: undefined,
    changeName: undefined,
    changeType: 1,
    reason: undefined,
    changeContent: undefined,
    impactAnalysis: undefined,
    estimatedCost: undefined,
    estimatedDays: undefined,
    status: 1,
  }
}

function newDelayAgreementForm() {
  return {
    id: undefined,
    agreementNo: undefined,
    originalDate: undefined,
    newDate: undefined,
    delayDays: undefined,
    delayReason: undefined,
    responsibilityType: undefined,
    deductionAmount: undefined,
    status: 1,
    signStatus: 1,
    remark: undefined,
  }
}

function newQualityAgreementForm() {
  return {
    id: undefined,
    agreementNo: undefined,
    qualityIssueTitle: undefined,
    qualityIssueDesc: undefined,
    responsibilityType: undefined,
    deductionAmount: undefined,
    basisDesc: undefined,
    evidenceFiles: undefined,
    status: 1,
    signStatus: 1,
    remark: undefined,
  }
}

function newAmountForm() {
  return {
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
    projectId: projectId.value,
    contractId: undefined,
    unitPrice: 0,
    quantity: 1,
    totalAmount: 0,
    taxRate: 13,
    taxAmount: 0,
    pretaxAmount: 0,
    amountType: 'new_mold',
    remark: undefined,
  }
}

function newMoldForm() {
  return {
    id: undefined,
    projectId: projectId.value,
    projectNo: project.value.projectNo,
    moldNo: undefined,
    moldName: undefined,
    moldType: undefined,
    cavityNum: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    quantity: undefined,
    status: 'designing',
    priority: undefined,
    assemblyStatus: undefined,
    isOutsourced: 0,
    outsourceSupplierName: undefined,
    outsourceSupplierId: undefined,
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualStartTime: undefined,
    actualEndTime: undefined,
    description: undefined,
    remark: undefined,
  }
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const parsed = Number(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

function dateOf(value) {
  if (!value) {
    return undefined
  }
  return typeof value === 'string' ? value.slice(0, 10) : parseTime(value, '{y}-{m}-{d}')
}

function normalizeProject(source = {}) {
  return {
    id: num(source.id),
    projectNo: source.projectNo ?? source.project_no,
    projectName: source.projectName ?? source.project_name,
    projectType: num(source.projectType ?? source.project_type) ?? 1,
    contractNo: source.contractNo ?? source.contract_no,
    isOutsourcing: num(source.isOutsourcing ?? source.is_outsourcing) ?? 0,
    outsourceType: source.outsourceType ?? source.outsource_type,
    status: num(source.status) ?? 1,
    startDate: dateOf(source.startDate ?? source.start_date),
    endDate: dateOf(source.endDate ?? source.end_date),
    actualStartDate: dateOf(source.actualStartDate ?? source.actual_start_date ?? source.productionEndDate ?? source.production_end_date),
    actualEndDate: dateOf(source.actualEndDate ?? source.actual_end_date),
    remark: source.remark,
  }
}

function normalizeMold(source = {}) {
  return {
    ...newMoldForm(),
    id: num(source.id),
    projectId: num(source.projectId ?? source.project_id) ?? projectId.value,
    projectNo: source.projectNo ?? source.project_no ?? project.value.projectNo,
    moldNo: source.moldNo ?? source.mold_no,
    moldName: source.moldName ?? source.mold_name,
    moldType: source.moldType ?? source.mold_type,
    cavityNum: num(source.cavityNum ?? source.cavity_num),
    material: source.material,
    weight: source.weight,
    dimension: source.dimension,
    drawingNo: source.drawingNo ?? source.drawing_no,
    drawingVersion: source.drawingVersion ?? source.drawing_version,
    quantity: num(source.quantity),
    status: source.status ?? 'designing',
    priority: num(source.priority),
    assemblyStatus: num(source.assemblyStatus ?? source.assembly_status),
    isOutsourced: num(source.isOutsourced ?? source.is_outsourced) ?? 0,
    outsourceSupplierId: num(source.outsourceSupplierId ?? source.outsource_supplier_id),
    outsourceSupplierName: source.outsourceSupplierName ?? source.outsource_supplier_name,
    plannedStartTime: dateOf(source.plannedStartTime ?? source.planned_start_time),
    plannedEndTime: dateOf(source.plannedEndTime ?? source.planned_end_time),
    actualStartTime: dateOf(source.actualStartTime ?? source.actual_start_time ?? source.productionEndTime ?? source.production_end_time),
    actualEndTime: dateOf(source.actualEndTime ?? source.actual_end_time),
    description: source.description,
    remark: source.remark,
  }
}

function normalizePackage(source = {}) {
  return {
    ...newPackageForm(),
    id: num(source.id),
    packageNo: source.packageNo ?? source.package_no,
    packageName: source.packageName ?? source.package_name,
    projectId: num(source.projectId ?? source.project_id) ?? projectId.value,
    projectNo: source.projectNo ?? source.project_no,
    projectName: source.projectName ?? source.project_name,
    contractNo: source.contractNo ?? source.contract_no,
    supplierName: source.supplierName ?? source.supplier_name,
    responsibleUserName: source.responsibleUserName ?? source.responsible_user_name,
    status: num(source.status) ?? 1,
    currentNode: source.currentNode ?? source.current_node ?? 'init',
    remark: source.remark,
    createdAt: source.createdAt ?? source.created_at,
    updatedAt: source.updatedAt ?? source.updated_at,
  }
}

function normalizeDesignChange(source = {}) {
  return {
    id: num(source.id),
    changeNo: source.changeNo ?? source.change_no,
    changeName: source.changeName ?? source.change_name,
    changeType: num(source.changeType ?? source.change_type) ?? 1,
    reason: source.reason,
    changeContent: source.changeContent ?? source.change_content,
    impactAnalysis: source.impactAnalysis ?? source.impact_analysis,
    estimatedCost: source.estimatedCost ?? source.estimated_cost,
    estimatedDays: num(source.estimatedDays ?? source.estimated_days),
    status: num(source.status) ?? 1,
    applyDate: source.applyDate ?? source.apply_date,
    generatedContractChangeId: num(source.generatedContractChangeId ?? source.generated_contract_change_id),
  }
}

function normalizeDelayAgreement(source = {}) {
  return {
    ...newDelayAgreementForm(),
    id: num(source.id),
    agreementNo: source.agreementNo ?? source.agreement_no,
    originalDate: dateOf(source.originalDate ?? source.original_date),
    newDate: dateOf(source.newDate ?? source.new_date),
    delayDays: num(source.delayDays ?? source.delay_days),
    delayReason: source.delayReason ?? source.delay_reason,
    responsibilityType: source.responsibilityType ?? source.responsibility_type,
    deductionAmount: source.deductionAmount ?? source.deduction_amount,
    status: num(source.status) ?? 1,
    signStatus: num(source.signStatus ?? source.sign_status) ?? 1,
    remark: source.remark,
  }
}

function normalizeQualityAgreement(source = {}) {
  return {
    ...newQualityAgreementForm(),
    id: num(source.id),
    agreementNo: source.agreementNo ?? source.agreement_no,
    qualityIssueTitle: source.qualityIssueTitle ?? source.quality_issue_title,
    qualityIssueDesc: source.qualityIssueDesc ?? source.quality_issue_desc,
    responsibilityType: source.responsibilityType ?? source.responsibility_type,
    deductionAmount: source.deductionAmount ?? source.deduction_amount,
    basisDesc: source.basisDesc ?? source.basis_desc,
    evidenceFiles: source.evidenceFiles ?? source.evidence_files,
    status: num(source.status) ?? 1,
    signStatus: num(source.signStatus ?? source.sign_status) ?? 1,
    remark: source.remark,
  }
}

function buildProjectPayload() {
  const payload = { ...projectForm.value }
  if (Number(payload.isOutsourcing) !== 1) {
    payload.outsourceType = undefined
  }
  return payload
}

function buildMoldPayload() {
  const payload = { ...moldForm.value }
  if (payload.status !== 'assembling') {
    payload.assemblyStatus = undefined
  }
  if (Number(payload.isOutsourced) !== 1) {
    payload.outsourceSupplierName = undefined
  }
  return payload
}

function normalizeMoldStatus(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const normalized = String(value).trim().toLowerCase()
  return (
    {
      pending: 'pending',
      unprocessed: 'pending',
      '设计中': 'pending',
      '待加工': 'pending',
      '0': 'designing',
      designing: 'designing',
      '设计中': 'designing',
      '1': 'machining',
      machining: 'machining',
      '加工中': 'machining',
      '2': 'assembling',
      assembling: 'assembling',
      '装配中': 'assembling',
      '3': 'completed',
      completed: 'completed',
      '已完成': 'completed',
    }[normalized] || value
  )
}

function projectMoldStatusLabel(value) {
  if (value === undefined || value === null || value === '') {
    return '设计中'
  }
  const normalized = normalizeMoldStatus(value)
  if (normalized === 'pending') {
    return '设计中'
  }
  return {
    designing: '设计中',
    machining: '加工中',
    assembling: '装配中',
    completed: '已完成',
  }[normalized] || normalized || '-'
}

function projectMoldStatusTag(value) {
  if (value === undefined || value === null || value === '') {
    return 'info'
  }
  const normalized = normalizeMoldStatus(value)
  if (normalized === 'pending') {
    return 'info'
  }
  return {
    designing: 'primary',
    machining: 'warning',
    assembling: 'info',
    completed: 'success',
  }[normalized] || 'info'
}

function buildPackagePayload() {
  return {
    id: packageForm.value.id,
    packageName: packageForm.value.packageName,
    contractNo: packageForm.value.contractNo,
    supplierName: packageForm.value.supplierName,
    responsibleUserName: packageForm.value.responsibleUserName,
    status: packageForm.value.status,
    currentNode: packageForm.value.currentNode,
    remark: packageForm.value.remark,
  }
}

async function getProjectDetail() {
  detailLoading.value = true
  try {
    const res = await getProject(projectId.value)
    project.value = normalizeProject(dataOf(res))
    if (showOutsourcePackage.value) {
      await getPackageDetail()
      await Promise.all([getDelayAgreements(), getQualityAgreements()])
      if (activeTab.value === 'designChanges') {
        await getDesignChanges()
      }
    } else {
      packageRecord.value = newPackageForm()
      outsourceTrace.value = { nodeSummary: [] }
      designChangeList.value = []
      designChangeLoaded.value = false
      delayAgreementList.value = []
      qualityAgreementList.value = []
      if (['outsourcePackage', 'designChanges', 'delayAgreements', 'qualityAgreements'].includes(activeTab.value)) {
        activeTab.value = 'nodes'
      }
    }
    persistDetailState()
  } finally {
    detailLoading.value = false
  }
}

async function getMolds() {
  moldsLoading.value = true
  try {
    const res = await listMold({ projectId: projectId.value, pageNum: 1, pageSize: 1000 })
    moldList.value = (res?.rows ?? []).map(item => ({
      ...item,
      status: normalizeMoldStatus(item?.status),
    }))
    persistDetailState()
  } finally {
    moldsLoading.value = false
  }
}

async function getMoldAmounts() {
  moldAmountLoading.value = true
  try {
    const res = await listMoldAmount(projectId.value)
    moldAmountList.value = res?.data ?? []
    persistDetailState()
  } finally {
    moldAmountLoading.value = false
  }
}

function normalizeAmount(source = {}) {
  return {
    ...newAmountForm(),
    id: num(source.id),
    moldId: num(source.moldId ?? source.mold_id),
    moldNo: source.moldNo ?? source.mold_no,
    projectId: num(source.projectId ?? source.project_id) ?? projectId.value,
    contractId: num(source.contractId ?? source.contract_id),
    unitPrice: Number(source.unitPrice ?? source.unit_price ?? 0),
    quantity: num(source.quantity) ?? 1,
    totalAmount: Number(source.totalAmount ?? source.total_amount ?? 0),
    taxRate: Number(source.taxRate ?? source.tax_rate ?? 13),
    taxAmount: Number(source.taxAmount ?? source.tax_amount ?? 0),
    pretaxAmount: Number(source.pretaxAmount ?? source.pretax_amount ?? 0),
    amountType: source.amountType ?? source.amount_type ?? 'new_mold',
    remark: source.remark,
  }
}

async function openAmountDialog(formData) {
  amountForm.value = formData
  amountDialogOpen.value = true
  await nextTick()
  amountFormRef.value?.clearValidate?.()
}

function handleAddAmount() {
  openAmountDialog(newAmountForm())
}

function handleAmountMoldChange(value) {
  const selected = moldList.value.find(item => String(item.id) === String(value))
  amountForm.value.moldNo = selected?.moldNo
  amountForm.value.projectId = projectId.value
}

function handleAmountUpdate(row) {
  openAmountDialog(normalizeAmount(row))
}

async function submitAmountForm() {
  await amountFormRef.value?.validate()
  amountSaving.value = true
  try {
    handleAmountMoldChange(amountForm.value.moldId)
    const payload = { ...amountForm.value, projectId: projectId.value }
    if (payload.id) {
      await updateMoldAmount(payload)
      ElMessage.success('修改成功')
    } else {
      await addMoldAmount(payload)
      ElMessage.success('新增成功')
    }
    amountDialogOpen.value = false
    await getMoldAmounts()
  } finally {
    amountSaving.value = false
  }
}

async function getProjectNodes() {
  nodesLoading.value = true
  try {
    const res = await getNodesByProjectId(projectId.value)
    nodeList.value = res?.rows ?? []
    persistDetailState()
  } finally {
    nodesLoading.value = false
  }
}

async function getProgress() {
  const res = await getProjectProgress(projectId.value)
  projectProgress.value = res?.data || { totalNodes: 0, completedNodes: 0, progress: 0 }
  persistDetailState()
}

async function getPackageDetail() {
  if (!showOutsourcePackage.value) {
    packageRecord.value = newPackageForm()
    outsourceTrace.value = { nodeSummary: [] }
    persistDetailState()
    return
  }
  packageLoading.value = true
  try {
    const [res, traceRes] = await Promise.all([getProjectOutsourcePackage(projectId.value), getProjectOutsourcePackageTrace(projectId.value)])
    packageRecord.value = normalizePackage(dataOf(res))
    outsourceTrace.value = traceRes?.data || { nodeSummary: [] }
    persistDetailState()
  } finally {
    packageLoading.value = false
  }
}

async function getDesignChanges() {
  if (!showOutsourcePackage.value) {
    designChangeList.value = []
    designChangeLoaded.value = false
    persistDetailState()
    return
  }
  designChangeLoading.value = true
  try {
    const res = await getProjectDesignChanges(projectId.value)
    designChangeList.value = (res?.data ?? []).map(item => normalizeDesignChange(item))
    designChangeLoaded.value = true
    persistDetailState()
  } finally {
    designChangeLoading.value = false
  }
}

async function getDelayAgreements() {
  if (!showOutsourcePackage.value) {
    delayAgreementList.value = []
    persistDetailState()
    return
  }
  delayAgreementLoading.value = true
  try {
    const res = await getProjectDelayAgreements(projectId.value)
    delayAgreementList.value = (res?.data ?? []).map(item => normalizeDelayAgreement(item))
    persistDetailState()
  } finally {
    delayAgreementLoading.value = false
  }
}

async function getQualityAgreements() {
  if (!showOutsourcePackage.value) {
    qualityAgreementList.value = []
    persistDetailState()
    return
  }
  qualityAgreementLoading.value = true
  try {
    const res = await getProjectQualityAgreements(projectId.value)
    qualityAgreementList.value = (res?.data ?? []).map(item => normalizeQualityAgreement(item))
    persistDetailState()
  } finally {
    qualityAgreementLoading.value = false
  }
}

function handleUpdate() {
  projectForm.value = { ...newProjectForm(), ...project.value }
  projectDialogOpen.value = true
}

async function handleMoldUpdate(row) {
  const res = await getMold(row.id)
  moldForm.value = {
    ...newMoldForm(),
    ...normalizeMold(row),
    ...normalizeMold(dataOf(res)),
    projectId: projectId.value,
    projectNo: project.value.projectNo || row.projectNo,
  }
  moldDialogOpen.value = true
}

function handleMoldStatusChange() {
  if (moldForm.value.status !== 'assembling') {
    moldForm.value.assemblyStatus = undefined
  }
}

function handleMoldAssemblyStatusChange(value) {
  if (value === 2) {
    moldForm.value.status = 'completed'
  }
}

async function submitMoldForm() {
  await moldFormRef.value?.validate()
  await updateMold(buildMoldPayload())
  ElMessage.success('修改成功')
  moldDialogOpen.value = false
  await Promise.all([getMolds(), getMoldAmounts()])
}

async function submitProjectForm() {
  await projectFormRef.value?.validate()
  await updateProject(buildProjectPayload())
  ElMessage.success('修改成功')
  projectDialogOpen.value = false
  await getProjectDetail()
}

function resetNodeForm() {
  nodeForm.value = newNodeForm()
}

function handleAddNode() {
  resetNodeForm()
  nodeDialogTitle.value = '新增项目节点'
  nodeDialogOpen.value = true
}

function handleUpdateNode(row) {
  nodeForm.value = {
    ...newNodeForm(),
    ...row,
    projectId: projectId.value,
  }
  nodeDialogTitle.value = '修改项目节点'
  nodeDialogOpen.value = true
}

async function submitNodeForm() {
  await nodeFormRef.value?.validate()
  if (nodeForm.value.id) {
    await updateProjectNode(nodeForm.value)
    ElMessage.success('修改成功')
  } else {
    await addProjectNode(nodeForm.value)
    ElMessage.success('新增成功')
  }
  nodeDialogOpen.value = false
  await Promise.all([getProjectNodes(), getProgress()])
}

async function handleDeleteNode(row) {
  await ElMessageBox.confirm(`是否确认删除节点“${row.nodeName}”？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  })
  await delProjectNode(row.id)
  ElMessage.success('删除成功')
  await Promise.all([getProjectNodes(), getProgress()])
}

function handleOpenPackageDialog() {
  packageForm.value = {
    ...newPackageForm(),
    ...packageRecord.value,
    projectId: projectId.value,
    projectNo: project.value.projectNo,
    projectName: project.value.projectName,
    contractNo: packageRecord.value.contractNo || project.value.contractNo,
    packageName: packageRecord.value.packageName || `${project.value.projectName || ''}外部整套承接`,
  }
  packageDialogOpen.value = true
}

async function submitPackageForm() {
  await packageFormRef.value?.validate()
  packageSaving.value = true
  try {
    await updateProjectOutsourcePackage(projectId.value, buildPackagePayload())
    ElMessage.success('保存成功')
    packageDialogOpen.value = false
    await getPackageDetail()
  } finally {
    packageSaving.value = false
  }
}

function handleOpenDesignChangeDialog() {
  designChangeForm.value = {
    ...newDesignChangeForm(),
    changeName: `${project.value.projectName || ''}-设变申请`,
  }
  designChangeDialogOpen.value = true
}

async function submitDesignChangeForm() {
  await designChangeFormRef.value?.validate()
  designChangeSaving.value = true
  try {
    await addProjectDesignChange(projectId.value, designChangeForm.value)
    ElMessage.success('新增成功')
    designChangeDialogOpen.value = false
    await getDesignChanges()
  } finally {
    designChangeSaving.value = false
  }
}

async function handleSubmitDesignChange(row) {
  await submitProjectDesignChange(row.id)
  ElMessage.success('提交成功')
  await getDesignChanges()
}

async function handleReviewDesignChange(row, result) {
  await reviewProjectDesignChange({
    id: row.id,
    reviewResult: result,
    reviewComment: result === 1 ? '项目详情页评审通过' : '项目详情页评审驳回',
  })
  ElMessage.success('评审成功')
  await getDesignChanges()
}

async function handleConfirmDesignChange(row, result) {
  await confirmProjectDesignChange({
    id: row.id,
    confirmResult: result,
    confirmComment: result === 1 ? '项目详情页确认执行' : '项目详情页确认拒绝',
  })
  ElMessage.success('确认成功')
  await getDesignChanges()
}

function handleOpenDelayAgreementDialog(row) {
  delayAgreementForm.value = row
    ? { ...newDelayAgreementForm(), ...row }
    : {
        ...newDelayAgreementForm(),
      }
  delayAgreementDialogOpen.value = true
}

async function submitDelayAgreementForm() {
  await delayAgreementFormRef.value?.validate()
  delayAgreementSaving.value = true
  try {
    const payload = { ...delayAgreementForm.value }
    if (payload.id) {
      await updateProjectDelayAgreement(projectId.value, payload)
      ElMessage.success('修改成功')
    } else {
      await addProjectDelayAgreement(projectId.value, payload)
      ElMessage.success('新增成功')
    }
    delayAgreementDialogOpen.value = false
    await getDelayAgreements()
  } finally {
    delayAgreementSaving.value = false
  }
}

function handleOpenQualityAgreementDialog(row) {
  qualityAgreementForm.value = row
    ? { ...newQualityAgreementForm(), ...row }
    : {
        ...newQualityAgreementForm(),
      }
  qualityAgreementDialogOpen.value = true
}

async function submitQualityAgreementForm() {
  await qualityAgreementFormRef.value?.validate()
  qualityAgreementSaving.value = true
  try {
    const payload = { ...qualityAgreementForm.value }
    if (payload.id) {
      await updateProjectQualityAgreement(projectId.value, payload)
      ElMessage.success('修改成功')
    } else {
      await addProjectQualityAgreement(projectId.value, payload)
      ElMessage.success('新增成功')
    }
    qualityAgreementDialogOpen.value = false
    await getQualityAgreements()
  } finally {
    qualityAgreementSaving.value = false
  }
}

function goBack() {
  router.push('/data/project')
}

function handleOpenProjectRepairList() {
  router.push({
    path: '/abnormal/repair',
    query: {
      from: 'projectDetail',
      projectId: String(projectId.value),
      t: String(Date.now()),
    },
  })
}

function handleOpenProjectMolds() {
  activeTab.value = 'molds'
}

function handleOpenProjectNodes() {
  activeTab.value = 'nodes'
}

function handleOpenProjectDelivery() {
  if (moldList.value.length === 1) {
    handleOpenMoldDelivery(moldList.value[0])
    return
  }
  activeTab.value = 'molds'
  ElMessage.info('项目下存在多个模具，请在“关联模具”中选择具体模具查看交付记录')
}

function handleOpenProjectPayment() {
  activeTab.value = 'payment'
}

function handleOpenProjectDesignChanges() {
  if (!showOutsourcePackage.value) {
    ElMessage.info('当前项目不是委外打包场景，暂无设变台账入口')
    return
  }
  activeTab.value = 'designChanges'
}

function handleOpenProjectDelayAgreements() {
  if (!showOutsourcePackage.value) {
    ElMessage.info('当前项目不是委外打包场景，暂无延期协议入口')
    return
  }
  activeTab.value = 'delayAgreements'
}

function handleOpenProjectQualityAgreements() {
  if (!showOutsourcePackage.value) {
    ElMessage.info('当前项目不是委外打包场景，暂无质量协议入口')
    return
  }
  activeTab.value = 'qualityAgreements'
}

function handleOpenMoldBom(row) {
  if (!row?.id) {
    ElMessage.warning('当前模具信息缺失，无法打开 BOM 页面')
    return
  }
  router.push({
    path: `/system/mold-detail/index/${row.id}`,
    query: {
      activeTab: 'bom',
      bomViewMode: 'detail',
      t: String(Date.now()),
    },
  })
}

function handleOpenMoldPurchase(row) {
  if (!row?.id) {
    ElMessage.warning('当前模具信息缺失，无法打开采购跟踪')
    return
  }
  router.push({
    path: `/system/mold-detail/index/${row.id}`,
    query: {
      activeTab: 'bom',
      bomViewMode: 'purchase',
      t: String(Date.now()),
    },
  })
}

function handleOpenMoldRepair(row) {
  if (!row?.id) {
    ElMessage.warning('当前模具信息缺失，无法查看整修单')
    return
  }
  router.push({
    path: '/abnormal/repair',
    query: {
      from: 'projectDetail',
      moldId: String(row.id),
      projectId: String(projectId.value),
      t: String(Date.now()),
    },
  })
}

function handleOpenMoldDelivery(row) {
  if (!row?.id) {
    ElMessage.warning('当前模具信息缺失，无法查看交付记录')
    return
  }
  router.push({
    path: '/production/delivery',
    query: {
      moldId: String(row.id),
      moldNo: row.moldNo ? String(row.moldNo) : undefined,
      moldName: row.moldName ? String(row.moldName) : undefined,
      t: String(Date.now()),
    },
  })
}

function handleOpenProjectBom() {
  if (moldList.value.length === 1) {
    handleOpenMoldBom(moldList.value[0])
    return
  }
  activeTab.value = 'molds'
  ElMessage.info('项目下存在多个模具，请在“关联模具”中选择具体模具进入 BOM')
}

function handleMoldDetail(row) {
  router.push(`/system/mold-detail/index/${row.id}`)
}

async function handleMoldDelete(row) {
  await ElMessageBox.confirm(`确认删除模具“${row.moldName || row.moldNo}”吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  })
  await delMold(row.id)
  ElMessage.success('删除成功')
  await Promise.all([getMolds(), getMoldAmounts()])
}

function handleRefreshCurrentTab() {
  if (activeTab.value === 'outsourcePackage') {
    getPackageDetail()
  } else if (activeTab.value === 'designChanges') {
    getDesignChanges()
  } else if (activeTab.value === 'delayAgreements') {
    getDelayAgreements()
  } else if (activeTab.value === 'qualityAgreements') {
    getQualityAgreements()
  } else if (activeTab.value === 'nodes') {
    getProjectNodes()
  } else if (activeTab.value === 'molds') {
    getMolds()
  } else if (activeTab.value === 'payment') {
    getMoldAmounts()
  }
}

function typeLabel(value) {
  return projectTypeOptions.find(item => item.value === Number(value))?.label || '-'
}

function typeTag(value) {
  return { 1: 'primary', 2: 'warning', 3: 'danger', 4: 'info' }[Number(value)] || 'info'
}

function moldTypeLabel(value) {
  return moldTypeOptions.find((item) => item.value === value)?.label || value || '-'
}

function moldTypeTag(value) {
  return {
    新模开发: 'primary',
    备模制作: 'warning',
    模具改模: 'danger',
    其他: 'info',
  }[value] || 'info'
}

function outsourceTypeLabel(value) {
  return outsourceTypeOptions.find(item => item.value === value)?.label || '-'
}

function statusLabel(value) {
  return statusOptions.find(item => item.value === Number(value))?.label || '-'
}

function statusTag(value) {
  return { 1: 'info', 2: 'primary', 3: 'warning', 4: 'danger', 5: 'success' }[Number(value)] || 'info'
}

function nodeStatusLabel(value) {
  return nodeStatusOptions.find(item => item.value === Number(value))?.label || '-'
}

function nodeStatusTag(value) {
  return { 0: 'info', 1: 'primary', 2: 'success', 3: 'warning', 4: 'danger' }[Number(value)] || 'info'
}

function pickNodeTextValue(row, keys = []) {
  if (!row) {
    return ''
  }
  for (const key of keys) {
    const value = row[key]
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      return String(value).trim()
    }
  }
  return ''
}

function nodeDeptText(row) {
  const text = pickNodeTextValue(row, [
    'responsibleDeptName',
    'responsibleDept',
    'departmentName',
    'department',
    'deptName',
    'dept_name',
  ])
  if (text) {
    return text
  }
  const deptId = pickNodeTextValue(row, ['departmentId', 'department_id'])
  return deptId ? `部门ID:${deptId}` : '未分配'
}

function nodeOwnerText(row) {
  const text = pickNodeTextValue(row, [
    'responsibleUserName',
    'responsibleUser',
    'assigneeName',
    'assignee',
    'userName',
    'user_name',
  ])
  if (text) {
    return text
  }
  const userId = pickNodeTextValue(row, ['assigneeId', 'assignee_id'])
  return userId ? `人员ID:${userId}` : '未分配'
}

function hasNodeOwner(row) {
  return nodeDeptText(row) !== '未分配' || nodeOwnerText(row) !== '未分配'
}

function toComparableDate(value) {
  if (!value) {
    return null
  }
  const date = value instanceof Date ? new Date(value) : new Date(value)
  if (Number.isNaN(date.getTime())) {
    return null
  }
  date.setHours(0, 0, 0, 0)
  return date
}

function isProjectNodeOverdue(row) {
  if (!row || [2, 4].includes(Number(row.status))) {
    return false
  }
  const planEndDate = toComparableDate(row.planEndDate)
  if (!planEndDate) {
    return false
  }
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return planEndDate < today
}

function moldStatusLabel(value) {
  return {
    designing: '设计中',
    machining: '加工中',
    assembling: '组装中',
    completed: '已完成',
  }[value] || value || '-'
}

function moldStatusTag(value) {
  return {
    designing: 'primary',
    machining: 'warning',
    assembling: 'info',
    completed: 'success',
  }[value] || 'info'
}

function packageStatusLabel(value) {
  return packageStatusOptions.find(item => item.value === Number(value))?.label || '-'
}

function packageStatusTag(value) {
  return { 1: 'info', 2: 'primary', 3: 'warning', 4: 'success', 5: 'danger' }[Number(value)] || 'info'
}

function packageNodeLabel(value) {
  return packageNodeOptions.find(item => item.value === value)?.label || value || '-'
}

function normalizeOutsourceStepStatus(value) {
  const normalized = String(value || '').toLowerCase()
  if (['done', 'completed', 'complete', 'finished', 'success', '2', '4', '5'].includes(normalized)) {
    return 'done'
  }
  if (['in_progress', 'inprogress', 'doing', 'processing', 'active', '1', '3'].includes(normalized)) {
    return 'in_progress'
  }
  return 'pending'
}

function outsourceStepStatusLabel(value) {
  return { done: '已完成', in_progress: '进行中', pending: '未开始' }[normalizeOutsourceStepStatus(value)] || '-'
}

function outsourceStepStatusTag(value) {
  return { done: 'success', in_progress: 'primary', pending: 'info' }[normalizeOutsourceStepStatus(value)] || 'info'
}

function getFallbackOutsourceNodeSummary() {
  const currentNode = packageRecord.value.currentNode
  const currentIndex = packageNodeOptions.findIndex(item => item.value === currentNode)
  const isCompleted = [4, 5].includes(Number(packageRecord.value.status))

  return packageNodeOptions.map((item, index) => {
    let status = 'pending'
    if (isCompleted) {
      status = 'done'
    } else if (currentIndex >= 0) {
      if (index < currentIndex) {
        status = 'done'
      } else if (index === currentIndex) {
        status = 'in_progress'
      }
    } else if (index === 0 && hasPackageRecord.value) {
      status = 'in_progress'
    }

    return {
      key: item.value,
      node: item.value,
      label: item.label,
      status,
      isCurrent: status === 'in_progress',
      hint: status === 'done' ? '已通过该节点' : status === 'in_progress' ? '当前重点跟进' : '等待推进',
    }
  })
}

function buildOutsourceProgressCards() {
  const source = outsourceTrace.value?.nodeSummary ?? []
  if (source.length) {
    return source.map((item, index) => {
      const status = normalizeOutsourceStepStatus(item?.status)
      const label = item?.label || packageNodeLabel(item?.node)
      return {
        key: item?.node || `${label}-${index}`,
        node: item?.node,
        label,
        status,
        isCurrent: status === 'in_progress',
        hint: status === 'done' ? '节点已闭环' : status === 'in_progress' ? '当前节点处理中' : '尚未进入该节点',
      }
    })
  }
  return getFallbackOutsourceNodeSummary()
}

function designChangeTypeLabel(value) {
  return designChangeTypeOptions.find(item => item.value === Number(value))?.label || '-'
}

function designChangeStatusLabel(value) {
  return designChangeStatusOptions.find(item => item.value === Number(value))?.label || '-'
}

function designChangeStatusTag(value) {
  return { 1: 'info', 2: 'warning', 3: 'primary', 4: 'success', 5: 'success', 6: 'danger' }[Number(value)] || 'info'
}

function delayAgreementStatusLabel(value) {
  return delayAgreementStatusOptions.find(item => item.value === Number(value))?.label || '-'
}

function delayAgreementStatusTag(value) {
  return { 1: 'info', 2: 'warning', 3: 'success', 4: 'success', 5: 'danger' }[Number(value)] || 'info'
}

function delayAgreementSignLabel(value) {
  return delayAgreementSignOptions.find(item => item.value === Number(value))?.label || '-'
}

function delayAgreementSignTag(value) {
  return { 1: 'info', 2: 'success' }[Number(value)] || 'info'
}

function qualityAgreementStatusLabel(value) {
  return qualityAgreementStatusOptions.find(item => item.value === Number(value))?.label || '-'
}

function qualityAgreementStatusTag(value) {
  return { 1: 'info', 2: 'warning', 3: 'success', 4: 'success', 5: 'danger' }[Number(value)] || 'info'
}

function qualityAgreementSignLabel(value) {
  return qualityAgreementSignOptions.find(item => item.value === Number(value))?.label || '-'
}

function qualityAgreementSignTag(value) {
  return { 1: 'info', 2: 'success' }[Number(value)] || 'info'
}

function dateText(value) {
  if (!value) {
    return ''
  }
  return parseTime(value, '{y}-{m}-{d}')
}

function datetimeText(value) {
  if (!value) {
    return '-'
  }
  if (value instanceof Date) {
    return parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-'
  }

  const text = String(value).trim()
  if (!text || text.startsWith('0000-00-00') || text.startsWith('0001-01-01') || text.startsWith('0-0-0')) {
    return '-'
  }

  const normalized = text
    .replace(' ', 'T')
    .replace(/\.(\d{3})\d+/, '.$1')
    .replace(/\.\d+/, '')

  const date = new Date(normalized)
  if (Number.isNaN(date.getTime())) {
    return '-'
  }

  return parseTime(date, '{y}-{m}-{d} {h}:{i}:{s}') || '-'
}

async function loadProjectPageData() {
  await Promise.all([getProjectDetail(), getMolds(), getMoldAmounts(), getProjectNodes(), getProgress()])
}

onMounted(async () => {
  const restored = restoreDetailState(projectId.value)
  syncActiveTabFromRoute()
  if (!restored) {
    await loadProjectPageData()
  }
})

watch(
  () => route.params.projectId,
  async (currentProjectId, previousProjectId) => {
    if (!currentProjectId || currentProjectId === previousProjectId) {
      return
    }
    const restored = restoreDetailState(Number(currentProjectId))
    syncActiveTabFromRoute()
    if (!restored) {
      await loadProjectPageData()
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

.tabs-section {
  position: relative;
}

.tabs-add-package,
.tabs-add-design-change,
.tabs-add-delay-agreement,
.tabs-add-quality-agreement,
.tabs-add-node,
.tabs-add-amount {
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

.project-mold-table :deep(.el-table__header),
.project-mold-table :deep(.el-table__body) {
  table-layout: fixed;
}

.project-mold-table :deep(.el-table__cell .cell) {
  padding-left: 8px;
  padding-right: 8px;
}

.outsource-progress-board {
  --board-bg: linear-gradient(135deg, #f7f9fc 0%, #eef3f8 100%);
  --board-border: rgba(28, 62, 90, 0.12);
  --board-shadow: 0 18px 36px rgba(51, 76, 104, 0.08);
  --ink-strong: #19324b;
  --ink-soft: #61758a;
  margin-top: 18px;
  padding: 20px 22px 22px;
  border: 1px solid var(--board-border);
  border-radius: 18px;
  background: var(--board-bg);
  box-shadow: var(--board-shadow);
}

.outsource-progress-board__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.outsource-progress-board__eyebrow {
  font-size: 11px;
  letter-spacing: 0.18em;
  color: #7d91a5;
}

.outsource-progress-board__title {
  margin-top: 6px;
  font-size: 22px;
  font-weight: 700;
  color: var(--ink-strong);
}

.outsource-progress-board__summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  min-width: min(100%, 420px);
}

.outsource-progress-board__stat {
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.74);
  border: 1px solid rgba(25, 50, 75, 0.08);
  backdrop-filter: blur(6px);
}

.outsource-progress-board__stat-label {
  display: block;
  font-size: 12px;
  color: var(--ink-soft);
}

.outsource-progress-board__stat-value {
  display: block;
  margin-top: 6px;
  font-size: 15px;
  font-weight: 700;
  color: var(--ink-strong);
}

.outsource-progress-track {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 14px;
  margin-top: 18px;
}

.outsource-progress-card {
  position: relative;
  min-height: 128px;
  padding: 16px 18px 18px;
  border-radius: 18px;
  border: 1px solid rgba(25, 50, 75, 0.08);
  background: rgba(255, 255, 255, 0.82);
  overflow: hidden;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.outsource-progress-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 12px 24px rgba(28, 62, 90, 0.12);
}

.outsource-progress-card::before {
  content: '';
  position: absolute;
  inset: 0 auto 0 0;
  width: 4px;
  background: #c8d5e2;
}

.outsource-progress-card.is-done::before {
  background: linear-gradient(180deg, #66bb6a 0%, #2e7d32 100%);
}

.outsource-progress-card.is-in_progress::before {
  background: linear-gradient(180deg, #42a5f5 0%, #1565c0 100%);
}

.outsource-progress-card.is-current {
  border-color: rgba(33, 150, 243, 0.32);
  box-shadow: 0 14px 28px rgba(21, 101, 192, 0.16);
}

.outsource-progress-card__step {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 42px;
  height: 28px;
  padding: 0 10px;
  border-radius: 999px;
  background: #edf2f7;
  color: #496177;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.outsource-progress-card__main {
  margin-top: 14px;
}

.outsource-progress-card__label {
  font-size: 17px;
  font-weight: 700;
  color: var(--ink-strong);
  line-height: 1.3;
}

.outsource-progress-card__meta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
  margin-top: 14px;
}

.outsource-progress-card__hint {
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.6;
}

.outsource-progress-card__line {
  position: absolute;
  top: 29px;
  left: calc(100% - 6px);
  width: 20px;
  height: 2px;
  background: linear-gradient(90deg, rgba(33, 150, 243, 0.3), rgba(200, 213, 226, 0.5));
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

.mb16 {
  margin-bottom: 16px;
}

.mb10 {
  margin-bottom: 10px;
}

.mt20 {
  margin-top: 20px;
}

.progress-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 200px;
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

.progress-current-node {
  margin-top: 16px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  text-align: center;
}

.progress-current-node__label {
  margin-right: 6px;
}

.progress-current-node__value {
  color: var(--el-text-color-primary);
  font-weight: 600;
}

@media (max-width: 768px) {
  .outsource-progress-board {
    padding: 16px;
  }

  .outsource-progress-board__summary {
    grid-template-columns: 1fr;
    min-width: 100%;
  }

  .outsource-progress-track {
    grid-template-columns: 1fr;
  }

  .outsource-progress-card__line {
    display: none;
  }
}

</style>
