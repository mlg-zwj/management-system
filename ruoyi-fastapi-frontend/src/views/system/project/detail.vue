<template>
  <div class="app-container" v-loading="detailLoading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="text-large font-600 mr-3">项目详情 - {{ project.projectNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button type="primary" @click="handleUpdate">修改</el-button>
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
            <el-descriptions-item label="启动日期">{{ project.startDate || '-' }}</el-descriptions-item>
            <el-descriptions-item label="预计完成">{{ project.endDate || '-' }}</el-descriptions-item>
            <el-descriptions-item label="排产完成">{{ project.productionEndDate || '-' }}</el-descriptions-item>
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
          </div>
        </el-card>
        <el-card class="mb20 node-guide-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>当前节点与责任</span>
              <el-tag :type="currentProjectNode ? nodeStatusTag(currentProjectNode.status) : 'info'">
                {{ currentProjectNode ? nodeStatusLabel(currentProjectNode.status) : '未配置' }}
              </el-tag>
            </div>
          </template>
          <div v-if="currentProjectNode" class="node-guide">
            <div class="node-guide__headline">
              <div class="node-guide__title">{{ currentProjectNode.nodeName || '未命名节点' }}</div>
              <div class="node-guide__desc">{{ projectNodeGuide.description }}</div>
            </div>
            <div class="node-guide__meta">
              <div class="node-guide__item">
                <span class="node-guide__label">项目状态</span>
                <span class="node-guide__value">{{ statusLabel(project.status) }}</span>
              </div>
              <div class="node-guide__item">
                <span class="node-guide__label">节点类型</span>
                <span class="node-guide__value">{{ currentProjectNode.nodeType || '-' }}</span>
              </div>
              <div class="node-guide__item">
                <span class="node-guide__label">计划完成</span>
                <span class="node-guide__value">{{ dateText(currentProjectNode.planEndDate) }}</span>
              </div>
              <div class="node-guide__item">
                <span class="node-guide__label">责任部门</span>
                <span class="node-guide__value">{{ currentProjectNodeDept }}</span>
              </div>
              <div class="node-guide__item">
                <span class="node-guide__label">责任人</span>
                <span class="node-guide__value">{{ currentProjectNodeOwner }}</span>
              </div>
              <div class="node-guide__item">
                <span class="node-guide__label">下一步动作</span>
                <span class="node-guide__value">{{ projectNodeGuide.actionLabel }}</span>
              </div>
            </div>
            <div class="node-guide__hint" :class="{ overdue: isCurrentProjectNodeOverdue }">
              {{ projectNodeRiskText }}
            </div>
            <div class="node-guide__actions">
              <el-button type="primary" size="small" @click="handleOpenCurrentNodeAction">
                {{ projectNodeGuide.actionLabel }}
              </el-button>
              <el-button size="small" @click="handleOpenProjectNodes">查看全部节点</el-button>
            </div>
          </div>
          <el-empty v-else description="当前项目还没有配置流程节点" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="mb20">
      <el-col v-for="card in projectSummaryCards" :key="card.key" :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="project-summary-card">
          <div class="project-summary-card__label">{{ card.label }}</div>
          <div class="project-summary-card__value">{{ card.value }}</div>
          <div class="project-summary-card__meta">{{ card.meta }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="mb20 project-focus-card" shadow="never">
      <div class="project-focus-card__header">
        <div>
          <div class="project-focus-card__title">{{ projectActionGuide.title }}</div>
          <div class="project-focus-card__desc">{{ projectActionGuide.description }}</div>
        </div>
        <el-tag :type="projectActionGuide.tagType">{{ projectActionGuide.tagLabel }}</el-tag>
      </div>
      <div class="project-focus-card__actions">
        <el-button type="primary" @click="handleProjectGuideAction(projectActionGuide.primaryAction)">
          {{ projectActionGuide.primaryLabel }}
        </el-button>
        <el-button v-if="projectActionGuide.secondaryAction" @click="handleProjectGuideAction(projectActionGuide.secondaryAction)">
          {{ projectActionGuide.secondaryLabel }}
        </el-button>
      </div>
    </el-card>

    <el-card class="mb20 quick-entry-card" shadow="never">
      <div class="quick-entry-header">
        <div>
          <div class="quick-entry-title">项目业务入口</div>
          <div class="quick-entry-desc">把整修、模具、节点、BOM 和关键协议入口前置到详情顶部，减少回列表后再二次进入。</div>
        </div>
        <div class="quick-entry-actions">
          <el-button type="primary" @click="handleOpenProjectRepairList">查看项目整修单</el-button>
          <el-button @click="handleOpenProjectMolds">查看关联模具</el-button>
          <el-button @click="handleOpenProjectNodes">查看项目节点</el-button>
          <el-button @click="handleOpenProjectBom">查看 BOM / 采购</el-button>
          <el-button @click="handleOpenProjectDelivery">查看交付</el-button>
          <el-button @click="handleOpenProjectPayment">查看金额汇总</el-button>
          <el-button v-if="showOutsourcePackage" @click="handleOpenProjectDesignChanges">查看设变记录</el-button>
          <el-button v-if="showOutsourcePackage" @click="handleOpenProjectDelayAgreements">查看延期协议</el-button>
          <el-button v-if="showOutsourcePackage" @click="handleOpenProjectQualityAgreements">查看质量协议</el-button>
        </div>
      </div>
    </el-card>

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

          <div v-if="outsourceTrace.nodeSummary.length" class="outsource-trace">
            <div class="outsource-trace__title">节点跟踪</div>
            <div class="outsource-trace__nodes">
              <div v-for="item in outsourceTrace.nodeSummary" :key="item.node" class="outsource-trace__node">
                <div class="outsource-trace__node-label">{{ item.label }}</div>
                <el-tag :type="traceNodeTag(item.status)">
                  {{ traceNodeLabel(item.status) }}
                </el-tag>
              </div>
            </div>
          </div>

          <div v-if="outsourceTrace.history.length" class="outsource-trace-history">
            <div class="outsource-trace__title">历史轨迹</div>
            <el-timeline>
              <el-timeline-item
                v-for="(item, index) in outsourceTrace.history"
                :key="index"
                :timestamp="datetimeText(item.time)"
                placement="top"
              >
                <div class="trace-history__title">{{ item.title }}</div>
                <div class="trace-history__content">{{ item.content || '-' }}</div>
              </el-timeline-item>
            </el-timeline>
          </div>
        </div>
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
        <el-table :data="moldList" v-loading="moldsLoading" border stripe>
          <el-table-column align="center" label="模具编号" prop="moldNo" width="150" />
          <el-table-column align="center" label="模具名称" prop="moldName" show-overflow-tooltip />
          <el-table-column align="center" label="模具类型" prop="moldType" width="120" />
          <el-table-column align="center" label="状态" prop="status" width="120">
            <template #default="scope">
              <el-tag :type="projectMoldStatusTag(scope.row.status)">{{ projectMoldStatusLabel(scope.row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column align="center" label="计划开始" prop="plannedStartTime" width="120">
            <template #default="scope">{{ dateText(scope.row.plannedStartTime) }}</template>
          </el-table-column>
          <el-table-column align="center" label="预计完成" prop="plannedEndTime" width="120">
            <template #default="scope">{{ dateText(scope.row.plannedEndTime) }}</template>
          </el-table-column>
          <el-table-column align="center" fixed="right" label="操作" width="340">
            <template #default="scope">
              <el-button link type="primary" @click.stop="handleOpenMoldBom(scope.row)">BOM</el-button>
              <el-button link type="success" @click.stop="handleOpenMoldPurchase(scope.row)">采购跟踪</el-button>
              <el-button link type="warning" @click.stop="handleOpenMoldRepair(scope.row)">整修单</el-button>
              <el-button link type="info" @click.stop="handleOpenMoldDelivery(scope.row)">交付</el-button>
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
                <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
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
            <el-form-item label="启动日期" prop="startDate">
              <el-date-picker
                v-model="projectForm.startDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择启动日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计完成" prop="endDate">
              <el-date-picker
                v-model="projectForm.endDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择预计完成日期"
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
                <el-option label="塑胶模具" value="塑胶模具" />
                <el-option label="五金模具" value="五金模具" />
                <el-option label="压铸模具" value="压铸模具" />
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

const route = useRoute()
const router = useRouter()

const projectId = Number(route.params.projectId)

const typeOptions = [
  { label: '新模开发', value: 1 },
  { label: '备模制作', value: 2 },
  { label: '项目变更', value: 3 },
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

const nodeTypeOptions = ['设计', '采购', '加工', '组装', '试模', '整修', '入库']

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
const outsourceTrace = ref({ nodeSummary: [], history: [] })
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
const currentProjectNodeDept = computed(() => nodeDeptText(currentProjectNode.value))
const currentProjectNodeOwner = computed(() => nodeOwnerText(currentProjectNode.value))
const isCurrentProjectNodeOverdue = computed(() => isProjectNodeOverdue(currentProjectNode.value))
const projectNodeGuide = computed(() => buildProjectNodeGuide(currentProjectNode.value))
const overdueNodeCount = computed(() => (nodeList.value || []).filter(item => isProjectNodeOverdue(item)).length)
const nodeWithoutOwnerCount = computed(() => (nodeList.value || []).filter(item => !hasNodeOwner(item)).length)
const pendingDesignChangeCount = computed(() => designChangeList.value.filter(item => ![5, 6].includes(Number(item.status))).length)
const pendingDelayAgreementCount = computed(() => {
  return delayAgreementList.value.filter(item => ![4, 5].includes(Number(item.status)) || Number(item.signStatus) === 1).length
})
const pendingQualityAgreementCount = computed(() => {
  return qualityAgreementList.value.filter(item => ![4, 5].includes(Number(item.status)) || Number(item.signStatus) === 1).length
})
const projectSummaryCards = computed(() => {
  return [
    {
      key: 'progress',
      label: '项目推进',
      value: `${projectProgress.value.progress || 0}%`,
      meta: `已完成 ${projectProgress.value.completedNodes || 0} / ${projectProgress.value.totalNodes || 0} 个节点`
    },
    {
      key: 'node',
      label: '当前节点',
      value: currentProjectNode.value?.nodeName || '待配置节点',
      meta: currentProjectNode.value
        ? `${currentProjectNodeDept.value} / ${currentProjectNodeOwner.value}，下一步 ${projectNodeGuide.value.actionLabel}`
        : '建议先补齐项目节点和责任配置'
    },
    {
      key: 'mold',
      label: '模具与 BOM',
      value: `${moldList.value.length} 个模具`,
      meta: overdueNodeCount.value > 0
        ? `${overdueNodeCount.value} 个节点逾期，查看模具/BOM时同步确认生产节奏`
        : '可直接从上方入口进入模具、BOM 和采购跟踪'
    },
    {
      key: 'change',
      label: showOutsourcePackage.value ? '变更与协议' : '项目阻塞',
      value: showOutsourcePackage.value
        ? `设变 ${designChangeList.value.length} / 延期 ${delayAgreementList.value.length} / 质量 ${qualityAgreementList.value.length}`
        : nodeWithoutOwnerCount.value > 0 ? `${nodeWithoutOwnerCount.value} 个节点待分配` : '按节点推进',
      meta: showOutsourcePackage.value
        ? `质量协议 ${qualityAgreementList.value.length} 条，待处理 ${pendingDesignChangeCount.value + pendingDelayAgreementCount.value + pendingQualityAgreementCount.value} 项`
        : nodeWithoutOwnerCount.value > 0 ? '建议优先补齐责任部门和责任人，避免项目停在中间状态' : '当前可按项目节点继续推进'
    }
  ]
})
const projectNodeRiskText = computed(() => {
  const node = currentProjectNode.value
  if (!node) {
    return '建议先补齐项目节点，避免用户不知道当前项目推进到哪一步。'
  }

  if (isCurrentProjectNodeOverdue.value) {
    return `当前节点计划完成时间为 ${dateText(node.planEndDate)}，已经逾期，建议责任部门优先处理。`
  }

  if (!hasNodeOwner(node)) {
    return '当前节点还没有明确责任部门或责任人，建议先补齐责任配置后再推进。'
  }

  if (Number(node.status) === 3) {
    return '当前节点处于暂停状态，建议先确认阻塞原因、恢复时间和处理责任。'
  }

  if (Number(node.status) === 2) {
    return '当前节点已完成，可以切换到下一节点继续推进项目。'
  }

  return `当前节点建议由 ${currentProjectNodeDept.value} / ${currentProjectNodeOwner.value} 继续跟进。`
})
const projectActionGuide = computed(() => {
  if (!currentProjectNode.value) {
    return {
      title: '当前优先动作：先补齐项目节点',
      description: '项目还没有明确的推进节点，建议先进入“项目节点”补齐当前阶段、责任部门和责任人。',
      tagType: 'warning',
      tagLabel: '待补配置',
      primaryAction: 'nodes',
      primaryLabel: '去补项目节点',
      secondaryAction: 'molds',
      secondaryLabel: '查看关联模具'
    }
  }
  if (isCurrentProjectNodeOverdue.value) {
    return {
      title: '当前阻塞：项目节点已逾期',
      description: projectNodeRiskText.value,
      tagType: 'danger',
      tagLabel: '逾期风险',
      primaryAction: 'nodes',
      primaryLabel: '查看项目节点',
      secondaryAction: 'currentNode',
      secondaryLabel: projectNodeGuide.value.actionLabel
    }
  }
  if (!hasNodeOwner(currentProjectNode.value)) {
    return {
      title: '当前阻塞：节点责任未明确',
      description: projectNodeRiskText.value,
      tagType: 'warning',
      tagLabel: '待分配',
      primaryAction: 'nodes',
      primaryLabel: '补齐责任配置',
      secondaryAction: 'currentNode',
      secondaryLabel: '按当前节点查看'
    }
  }
  if (Number(currentProjectNode.value.status) === 3) {
    return {
      title: '当前阻塞：节点处于暂停状态',
      description: projectNodeRiskText.value,
      tagType: 'warning',
      tagLabel: '暂停中',
      primaryAction: 'nodes',
      primaryLabel: '查看暂停节点',
      secondaryAction: 'repairs',
      secondaryLabel: '查看项目整修单'
    }
  }
  if (showOutsourcePackage.value && !hasPackageRecord.value) {
    return {
      title: '当前优先动作：补齐委外承接信息',
      description: '项目已进入委外打包场景，但承接信息还不完整，建议先补齐供应商、责任人和当前节点。',
      tagType: 'warning',
      tagLabel: '待承接',
      primaryAction: 'package',
      primaryLabel: '补齐承接信息',
      secondaryAction: 'designChanges',
      secondaryLabel: '查看设变记录'
    }
  }
  if (showOutsourcePackage.value && pendingDesignChangeCount.value > 0) {
    return {
      title: '当前优先动作：处理项目设变',
      description: `当前还有 ${pendingDesignChangeCount.value} 条设变未闭环，建议先确认影响和执行状态，再继续往下推进。`,
      tagType: 'danger',
      tagLabel: '设变待处理',
      primaryAction: 'designChanges',
      primaryLabel: '查看设变记录',
      secondaryAction: 'currentNode',
      secondaryLabel: projectNodeGuide.value.actionLabel
    }
  }
  if (showOutsourcePackage.value && pendingDelayAgreementCount.value > 0) {
    return {
      title: '当前优先动作：确认延期协议',
      description: `当前还有 ${pendingDelayAgreementCount.value} 条延期协议待确认或待签署，建议优先处理交期风险。`,
      tagType: 'warning',
      tagLabel: '交期待确认',
      primaryAction: 'delayAgreements',
      primaryLabel: '查看延期协议',
      secondaryAction: 'currentNode',
      secondaryLabel: projectNodeGuide.value.actionLabel
    }
  }
  if (showOutsourcePackage.value && pendingQualityAgreementCount.value > 0) {
    return {
      title: '当前优先动作：跟进质量协议',
      description: `当前还有 ${pendingQualityAgreementCount.value} 条质量协议待处理，建议先锁定质量问题和责任边界。`,
      tagType: 'warning',
      tagLabel: '质量待确认',
      primaryAction: 'qualityAgreements',
      primaryLabel: '查看质量协议',
      secondaryAction: 'currentNode',
      secondaryLabel: projectNodeGuide.value.actionLabel
    }
  }
  return {
    title: '当前优先动作：按当前节点继续推进',
    description: projectNodeRiskText.value,
    tagType: 'success',
    tagLabel: '可继续推进',
    primaryAction: 'currentNode',
    primaryLabel: projectNodeGuide.value.actionLabel,
    secondaryAction: 'bom',
    secondaryLabel: '查看 BOM / 采购'
  }
})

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

function newNodeForm() {
  return {
    id: undefined,
    projectId,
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
    projectId,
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
    projectId,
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
    projectId,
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
    actualEndTime: undefined,
    productionEndTime: undefined,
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
    productionEndDate: dateOf(source.productionEndDate ?? source.production_end_date),
    actualEndDate: dateOf(source.actualEndDate ?? source.actual_end_date),
    remark: source.remark,
  }
}

function normalizeMold(source = {}) {
  return {
    ...newMoldForm(),
    id: num(source.id),
    projectId: num(source.projectId ?? source.project_id) ?? projectId,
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
    actualEndTime: dateOf(source.actualEndTime ?? source.actual_end_time),
    productionEndTime: dateOf(source.productionEndTime ?? source.production_end_time),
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
    projectId: num(source.projectId ?? source.project_id) ?? projectId,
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
    const res = await getProject(projectId)
    project.value = normalizeProject(dataOf(res))
    if (showOutsourcePackage.value) {
      if (activeTab.value === 'nodes') {
        activeTab.value = 'outsourcePackage'
      }
      await getPackageDetail()
      await Promise.all([getDesignChanges(), getDelayAgreements(), getQualityAgreements()])
    } else {
      packageRecord.value = newPackageForm()
      designChangeList.value = []
      delayAgreementList.value = []
      qualityAgreementList.value = []
      if (activeTab.value === 'outsourcePackage') {
        activeTab.value = 'nodes'
      }
    }
  } finally {
    detailLoading.value = false
  }
}

async function getMolds() {
  moldsLoading.value = true
  try {
    const res = await listMold({ projectId, pageNum: 1, pageSize: 1000 })
    moldList.value = (res?.rows ?? []).map(item => ({
      ...item,
      status: normalizeMoldStatus(item?.status),
    }))
  } finally {
    moldsLoading.value = false
  }
}

async function getMoldAmounts() {
  moldAmountLoading.value = true
  try {
    const res = await listMoldAmount(projectId)
    moldAmountList.value = res?.data ?? []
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
    projectId: num(source.projectId ?? source.project_id) ?? projectId,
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
  amountForm.value.projectId = projectId
}

function handleAmountUpdate(row) {
  openAmountDialog(normalizeAmount(row))
}

async function submitAmountForm() {
  await amountFormRef.value?.validate()
  amountSaving.value = true
  try {
    handleAmountMoldChange(amountForm.value.moldId)
    const payload = { ...amountForm.value, projectId }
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
    const res = await getNodesByProjectId(projectId)
    nodeList.value = res?.rows ?? []
  } finally {
    nodesLoading.value = false
  }
}

async function getProgress() {
  const res = await getProjectProgress(projectId)
  projectProgress.value = res?.data || { totalNodes: 0, completedNodes: 0, progress: 0 }
}

async function getPackageDetail() {
  if (!showOutsourcePackage.value) {
    packageRecord.value = newPackageForm()
    outsourceTrace.value = { nodeSummary: [], history: [] }
    return
  }
  packageLoading.value = true
  try {
    const res = await getProjectOutsourcePackage(projectId)
    packageRecord.value = normalizePackage(dataOf(res))
    const traceRes = await getProjectOutsourcePackageTrace(projectId)
    outsourceTrace.value = traceRes?.data || { nodeSummary: [], history: [] }
  } finally {
    packageLoading.value = false
  }
}

async function getDesignChanges() {
  if (!showOutsourcePackage.value) {
    designChangeList.value = []
    return
  }
  designChangeLoading.value = true
  try {
    const res = await getProjectDesignChanges(projectId)
    designChangeList.value = (res?.data ?? []).map(item => normalizeDesignChange(item))
  } finally {
    designChangeLoading.value = false
  }
}

async function getDelayAgreements() {
  if (!showOutsourcePackage.value) {
    delayAgreementList.value = []
    return
  }
  delayAgreementLoading.value = true
  try {
    const res = await getProjectDelayAgreements(projectId)
    delayAgreementList.value = (res?.data ?? []).map(item => normalizeDelayAgreement(item))
  } finally {
    delayAgreementLoading.value = false
  }
}

async function getQualityAgreements() {
  if (!showOutsourcePackage.value) {
    qualityAgreementList.value = []
    return
  }
  qualityAgreementLoading.value = true
  try {
    const res = await getProjectQualityAgreements(projectId)
    qualityAgreementList.value = (res?.data ?? []).map(item => normalizeQualityAgreement(item))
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
    projectId,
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
    projectId,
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
    projectId,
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
    await updateProjectOutsourcePackage(projectId, buildPackagePayload())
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
    await addProjectDesignChange(projectId, designChangeForm.value)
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
      await updateProjectDelayAgreement(projectId, payload)
      ElMessage.success('修改成功')
    } else {
      await addProjectDelayAgreement(projectId, payload)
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
      await updateProjectQualityAgreement(projectId, payload)
      ElMessage.success('修改成功')
    } else {
      await addProjectQualityAgreement(projectId, payload)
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
      projectId: String(projectId),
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

function handleProjectGuideAction(action) {
  if (action === 'nodes') {
    handleOpenProjectNodes()
    return
  }
  if (action === 'molds') {
    handleOpenProjectMolds()
    return
  }
  if (action === 'repairs') {
    handleOpenProjectRepairList()
    return
  }
  if (action === 'bom') {
    handleOpenProjectBom()
    return
  }
  if (action === 'currentNode') {
    handleOpenCurrentNodeAction()
    return
  }
  if (action === 'designChanges') {
    handleOpenProjectDesignChanges()
    return
  }
  if (action === 'delayAgreements') {
    handleOpenProjectDelayAgreements()
    return
  }
  if (action === 'qualityAgreements') {
    handleOpenProjectQualityAgreements()
    return
  }
  if (action === 'package') {
    handleOpenPackageDialog()
  }
}

function handleOpenCurrentNodeAction() {
  const nodeType = currentProjectNode.value?.nodeType
  if (nodeType === '采购') {
    handleOpenProjectBom()
    return
  }
  if (nodeType === '整修') {
    handleOpenProjectRepairList()
    return
  }
  if (['加工', '组装', '试模', '入库'].includes(nodeType)) {
    handleOpenProjectMolds()
    return
  }
  handleOpenProjectNodes()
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
      projectId: String(projectId),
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
  return typeOptions.find(item => item.value === Number(value))?.label || '-'
}

function typeTag(value) {
  return { 1: 'primary', 2: 'warning', 3: 'info' }[Number(value)] || 'info'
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

function buildProjectNodeGuide(row) {
  if (!row) {
    return {
      actionLabel: '查看项目节点',
      description: '当前项目还没有建立节点节奏，建议先补齐项目节点。',
    }
  }

  if (Number(row.status) === 3) {
    return {
      actionLabel: '查看项目节点',
      description: '当前节点已暂停，先确认阻塞原因，再决定恢复时间和后续动作。',
    }
  }

  if (row.nodeType === '采购') {
    return {
      actionLabel: '查看 BOM / 采购',
      description: '当前推进重点在缺料、请购、到货和入库分配闭环。',
    }
  }

  if (row.nodeType === '整修') {
    return {
      actionLabel: '查看项目整修单',
      description: '当前节点涉及异常处理和确认动作，建议直接从整修单推进。',
    }
  }

  if (['加工', '组装', '试模', '入库'].includes(row.nodeType)) {
    return {
      actionLabel: '查看关联模具',
      description: '当前阶段更依赖模具和零件实况，建议进入模具明细继续跟进。',
    }
  }

  if (row.nodeType === '设计') {
    return {
      actionLabel: '查看项目节点',
      description: '当前重点是确认设计输出、图纸版本和节点交付时间。',
    }
  }

  if (Number(row.status) === 2) {
    return {
      actionLabel: '查看项目节点',
      description: '当前节点已完成，建议开始切换到下一节点继续推进。',
    }
  }

  return {
    actionLabel: '查看项目节点',
    description: '从节点清单进入可以继续推进当前阶段并核对责任信息。',
  }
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

function traceNodeLabel(value) {
  return { done: '已完成', in_progress: '进行中', pending: '未开始' }[value] || '-'
}

function traceNodeTag(value) {
  return { done: 'success', in_progress: 'warning', pending: 'info' }[value] || 'info'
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

onMounted(async () => {
  await Promise.all([getProjectDetail(), getMolds(), getMoldAmounts(), getProjectNodes(), getProgress()])
})
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
}

.quick-entry-card {
  border: 1px solid var(--el-border-color-lighter);
}

.project-summary-card,
.project-focus-card {
  border: 1px solid var(--el-border-color-lighter);
}

.project-summary-card__label {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.project-summary-card__value {
  margin-top: 8px;
  color: var(--el-text-color-primary);
  font-size: 20px;
  font-weight: 600;
}

.project-summary-card__meta {
  margin-top: 8px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.6;
}

.project-focus-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.project-focus-card__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.project-focus-card__desc {
  margin-top: 6px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.7;
}

.project-focus-card__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 14px;
}

.quick-entry-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.quick-entry-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.quick-entry-desc {
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.quick-entry-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.node-guide {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.node-guide__headline {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.node-guide__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.node-guide__desc {
  color: var(--el-text-color-secondary);
  line-height: 1.6;
  font-size: 13px;
}

.node-guide__meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 14px;
}

.node-guide__item {
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--el-fill-color-light);
}

.node-guide__label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.node-guide__value {
  display: block;
  color: var(--el-text-color-primary);
  font-weight: 500;
  line-height: 1.5;
}

.node-guide__hint {
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary-dark-2);
  line-height: 1.6;
  font-size: 13px;
}

.node-guide__hint.overdue {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger-dark-2);
}

.node-guide__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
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

.progress-stats {
  display: flex;
  justify-content: center;
  gap: 40px;
  margin-top: 20px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #409eff;
}

</style>
