<template>
  <div class="app-container mold-detail-page" v-loading="loading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="page-title">模具详情 - {{ mold.moldNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button @click="handleRecheckMold">重校验</el-button>
        <el-button
          v-if="['failed', 'partial_failed'].includes(String(mold.importStatus || '')) && mold.lastImportTaskId"
          type="warning"
          @click="handleRetryImportTask"
        >
          重试任务
        </el-button>
        <el-button type="primary" @click="handleEdit">编辑</el-button>
      </template>
    </el-page-header>

    <el-row :gutter="20">
      <el-col :xs="24" :lg="18">
        <el-card class="mb20" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>基础信息</span>
              <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
            </div>
          </template>
          <el-form label-width="120px">
            <el-descriptions :column="3" border>
              <el-descriptions-item label="关联项目">
                <span>{{ displayProjectLabel }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="项目编号">
                <span>{{ displayProjectNo }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="模具编号">
                <span>{{ mold.moldNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="模具名称">
                <span>{{ mold.moldName || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="模具类型">
                <span>{{ mold.moldType || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="型腔数">
                <span>{{ mold.cavityNum ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="材质">
                <span>{{ mold.material || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="重量(KG)">
                <span>{{ mold.weight ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="外形尺寸">
                <span>{{ mold.dimension || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="数量">
                <span>{{ mold.quantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图号">
                <span>{{ mold.drawingNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图纸版本">
                <span>{{ mold.drawingVersion || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="优先级">
                <span>{{ mold.priority ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="计划开始">
                <span>{{ formatDate(mold.plannedStartTime) }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="计划完成">
                <span>{{ formatDate(mold.plannedEndTime) }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="实际开始">
                <span>{{ formatDate(mold.actualStartTime) }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="实际完成">
                <span>{{ formatDate(mold.actualEndTime) }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="装配状态">
                <el-tag :type="assemblyStatusTagType">{{ assemblyStatusLabel }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="生产方式">
                <el-tag :type="outsourceTagType">{{ outsourceLabel }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item :span="3" label="描述">
                <div class="description-content inline-description">
                  {{ mold.description || '暂无说明备注' }}
                </div>
              </el-descriptions-item>
            </el-descriptions>
          </el-form>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="6">
        <el-card class="mb20 info-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>模具进度</span>
            </div>
          </template>
          <div class="progress-container">
            <el-progress :percentage="completionProgress" :width="150" type="dashboard">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">完成进度</span>
              </template>
            </el-progress>

            <div class="status-summary">
              <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
              <el-tag v-if="showAssemblyStatus" :type="assemblyStatusTagType">{{ assemblyStatusLabel }}</el-tag>
              <el-tag :type="outsourceTagType">{{ outsourceLabel }}</el-tag>
            </div>

            <div class="progress-stats">
              <div class="stat-item">
                <span class="stat-label">计划数</span>
                <span class="stat-value">{{ mold.quantity ?? 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">完成数</span>
                <span class="stat-value">{{ displayedCompletedQuantity }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <MoldStructureWorkspace
      :mold="mold"
      :part-list="partList"
      :bom-list="bomList"
      :shared-requirement-list="sharedRequirementList"
      :amount-list="amountTableData"
      :display-project-label="displayProjectLabel"
      :display-project-no="displayProjectNo"
      :status-label="statusLabel"
      :status-tag-type="statusTagType"
      :assembly-status-label="assemblyStatusLabel"
      :assembly-status-tag-type="assemblyStatusTagType"
      :outsource-label="outsourceLabel"
      :outsource-tag-type="outsourceTagType"
      :completion-progress="completionProgress"
      :material-complete-label="materialCompleteLabel"
      :material-complete-tag="materialCompleteTag"
      :part-complete-label="partCompleteLabel"
      :part-complete-tag="partCompleteTag"
      :latest-material-check-time="latestMaterialCheckTime"
      :latest-material-check-rate="latestMaterialCheckRate"
      :latest-part-check-time="latestPartCheckTime"
      :latest-part-check-rate="latestPartCheckRate"
      :mold-risk-summary="moldRiskSummary"
      :mold-stage-guide="moldStageGuide"
      :mold-alert-list="moldAlertList"
      @mold-edit="handleEdit"
      @mold-design-change="handleDesignChange"
      @mold-material-check="handleExecuteMaterialCheck"
      @mold-part-check="handleExecutePartCheck"
      @mold-material-history="handleOpenMaterialCheckHistory"
      @mold-part-history="handleOpenPartCheckHistory"
      @mold-view-purchase="handleViewPurchaseProgress"
      @mold-view-allocation="handleViewInboundAllocation"
      @mold-amount-add="handleAddAmount"
      @mold-amount-detail="handleAmountDetail"
      @mold-amount-edit="handleAmountEdit"
      @mold-amount-delete="handleAmountDelete"
      @part-add="handleAddPart"
      @part-detail="handlePartDetail"
      @part-edit="handlePartEdit"
      @part-delete="handlePartDelete"
      @bom-add="handleAddBom"
      @bom-detail="handleBomDetail"
      @bom-edit="handleBomEdit"
      @bom-generate-purchase="handleGenerateMaterialPurchaseRequest"
      @mold-generate-plate-purchase="handleGeneratePlatePurchaseRequest"
      @shared-detail="handleSharedRequirementDetail"
    />

    <div class="tabs-section mb20">
      <div class="tabs-header-bar">
        <div class="tabs-header-bar__nav" role="tablist" aria-label="模具物料标签">
          <button
            type="button"
            class="tabs-header-bar__tab"
            :class="{ 'is-active': materialTabValue === 'demand' }"
            @click="materialTabValue = 'demand'"
          >
            物料需求
          </button>
          <button
            type="button"
            class="tabs-header-bar__tab"
            :class="{ 'is-active': materialTabValue === 'amount' }"
            @click="materialTabValue = 'amount'"
          >
            金额明细
          </button>
        </div>
        <div class="tabs-header-bar__actions">
          <el-button
            v-if="materialTabValue === 'demand'"
            class="tabs-sync-requirement"
            link
            type="primary"
            :loading="sharedRequirementLoading"
            @click="handleSyncSharedRequirements"
          >
            同步钢料需求
          </el-button>
          <el-button
            v-if="materialTabValue === 'amount'"
            class="tabs-add-amount"
            link
            type="primary"
            :icon="Plus"
            @click="handleAddAmount"
          >
            新增金额
          </el-button>
          <el-button class="tabs-refresh" link type="primary" :icon="RefreshRight" @click="handleRefreshMaterialSection">
            刷新
          </el-button>
        </div>
      </div>
      <el-tabs class="project-tabs project-tabs--content" v-model="materialTabValue">
        <el-tab-pane label="物料需求" name="demand">
          <el-table
            :data="materialDemandRows"
            v-loading="sharedRequirementLoading || loading"
            border
            stripe
            empty-text="当前暂无物料需求记录"
          >
            <el-table-column type="expand">
              <template #default="scope">
                <div class="shared-detail-panel" v-if="scope.row.sourceType === 'steel_requirement'">
                  <div class="shared-detail-panel__block">
                    <div class="shared-detail-panel__title">{{ scope.row.scopeType === 'shared_group' ? '拼料板信息' : '钢料需求信息' }}</div>
                    <el-descriptions :column="4" border size="small">
                      <el-descriptions-item label="需求类型">{{ scope.row.demandTypeLabel }}</el-descriptions-item>
                      <el-descriptions-item label="主板编码">{{ scope.row.boardPartCode || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="主板名称">{{ scope.row.boardPartName || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="材质">{{ scope.row.materialDisplay || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="数量">{{ scope.row.quantityText ?? '-' }}</el-descriptions-item>
                      <el-descriptions-item label="长度">{{ scope.row.length ?? '-' }}</el-descriptions-item>
                      <el-descriptions-item label="宽度">{{ scope.row.width ?? '-' }}</el-descriptions-item>
                      <el-descriptions-item label="高度">{{ scope.row.height ?? '-' }}</el-descriptions-item>
                      <el-descriptions-item label="重量">{{ scope.row.weight ?? '-' }}</el-descriptions-item>
                    </el-descriptions>
                  </div>
                  <div class="shared-detail-panel__block">
                    <div class="shared-detail-panel__title">{{ scope.row.scopeType === 'shared_group' ? '关联零件' : '使用零件' }}</div>
                    <el-table :data="scope.row.linkedParts || []" border size="small">
                      <el-table-column label="零件编号" prop="partNo" min-width="140" />
                      <el-table-column label="零件名称" prop="partName" min-width="160" />
                      <el-table-column label="来源零件编号" prop="sourcePartCode" min-width="140" />
                      <el-table-column label="来源零件名称" prop="sourcePartName" min-width="160" />
                      <el-table-column label="分摊比例" prop="shareRatio" width="110" />
                      <el-table-column label="需求数量" prop="requiredQuantity" width="110" />
                    </el-table>
                  </div>
                </div>
                <div v-else class="shared-detail-panel__tip">五金/辅料需求沿用 BOM 维护方式，可在结构区继续新增、编辑和发起采购。</div>
              </template>
            </el-table-column>
            <el-table-column label="需求类型" align="center" width="110">
              <template #default="scope">
                <span :class="['demand-type-badge', demandTypeBadgeClass(scope.row.demandTypeLabel)]">
                  {{ scope.row.demandTypeLabel }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="模具编号" min-width="140" show-overflow-tooltip>
              <template #default="scope">
                <span>{{ scope.row.moldNo || scope.row.moldName || mold.moldNo || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="需求种类" width="110">
              <template #default="scope">
                <span>{{ scope.row.materialCategoryLabel || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="共料组编码" prop="sharedGroupCode" min-width="140" />
            <el-table-column label="零件编号" min-width="140">
              <template #default="scope">
                <span>{{ scope.row.partNo || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="零件名称" min-width="180" show-overflow-tooltip>
              <template #default="scope">
                <span>{{ scope.row.partName || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="物料/材质" min-width="130">
              <template #default="scope">
                <span>{{ scope.row.materialDisplay || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="规格/尺寸" min-width="200">
              <template #default="scope">
                <span>{{ scope.row.sourceType === 'steel_requirement' ? scope.row.dimensionText : scope.row.specificationText }}</span>
              </template>
            </el-table-column>
            <el-table-column label="数量" min-width="90">
              <template #default="scope">
                <span>{{ scope.row.quantityText }}</span>
              </template>
            </el-table-column>
            <el-table-column label="单位" prop="unit" width="80" />
            <el-table-column label="库存" width="90">
              <template #default="scope">
                <span>{{ scope.row.stockQuantity ?? '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="缺口" width="90">
              <template #default="scope">
                <span>{{ scope.row.shortageQuantity ?? '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="重量(KG)" width="110">
              <template #default="scope">
                <span>{{ scope.row.weight ?? '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="关联零件数" min-width="100">
              <template #default="scope">
                <span>{{ scope.row.linkedPartCount ?? '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="采购状态" min-width="110">
              <template #default="scope">
                <el-tag :type="scope.row.sourceType === 'bom' ? purchaseStatusTag(scope.row.purchaseStatus) : 'info'">
                  {{ scope.row.purchaseStatus || '-' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" align="center" width="120">
              <template #default="scope">
                <el-button v-if="scope.row.sourceType === 'steel_requirement'" link type="primary" @click="handleSharedRequirementDetail(scope.row)">钢料视图</el-button>
                <span v-else>-</span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
        <el-tab-pane label="金额明细" name="amount">
          <el-table :data="amountTableData" v-loading="amountLoading" border stripe>
            <el-table-column align="center" label="模具编号" prop="moldNo" min-width="140" />
            <el-table-column align="center" label="单价" prop="unitPrice" min-width="120" />
            <el-table-column align="center" label="数量" prop="quantity" min-width="100" />
            <el-table-column align="center" label="总金额" prop="totalAmount" min-width="120" />
            <el-table-column align="center" label="税率" prop="taxRateText" min-width="100" />
            <el-table-column align="center" label="金额类型" prop="amountTypeLabel" min-width="120" />
            <el-table-column align="center" label="备注" prop="remark" min-width="180" show-overflow-tooltip />
            <el-table-column align="center" fixed="right" label="操作" width="180">
              <template #default="scope">
                <el-button link type="primary" @click.stop="handleAmountDetail(scope.row)">详情</el-button>
                <el-button link type="primary" @click.stop="handleAmountEdit(scope.row)">修改</el-button>
                <el-button link type="danger" @click.stop="handleAmountDelete(scope.row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </div>

    <PartDrawer
      ref="partDrawerRef"
      v-model="partDrawerVisible"
      :mold-id="Number(mold.id)"
      :mold-no="mold.moldNo || ''"
      @success="handlePartDrawerSuccess"
    />

    <el-dialog v-model="bomDialogVisible" :title="bomDialogTitle" width="800px" append-to-body class="mold-detail-dialog">
      <el-form ref="bomFormRef" :model="bomForm" :rules="bomRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料编号" prop="bomNo">
              <el-input v-model="bomForm.bomNo" placeholder="请输入物料编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关联零件" prop="partId">
              <el-select v-model="bomForm.partId" placeholder="请选择零件(可选)" clearable style="width: 100%">
                <el-option v-for="item in partList" :key="item.id" :label="item.partName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="物料来源" prop="materialSourceMode">
              <el-radio-group v-model="bomForm.materialSourceMode" @change="handleBomMaterialModeChange">
                <el-radio label="existing">选择已有物料</el-radio>
                <el-radio label="new">新建并同步仓储</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24" v-if="bomForm.materialSourceMode === 'existing'">
            <el-form-item label="选择物料" prop="materialId">
              <el-select
                v-model="bomForm.materialId"
                placeholder="请选择物料"
                style="width: 100%"
                filterable
                clearable
                @change="handleMaterialChange"
              >
                <el-option
                  v-for="item in materialOptions"
                  :key="item.id"
                  :label="item.materialName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24" v-else>
            <el-form-item label="物料名称" prop="materialName">
              <el-input v-model="bomForm.materialName" placeholder="请输入物料名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input
                v-model="bomForm.specification"
                placeholder="规格型号"
                :disabled="bomForm.materialSourceMode === 'existing'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input
                v-model="bomForm.unit"
                placeholder="KG/PCS/SET"
                :disabled="bomForm.materialSourceMode === 'existing'"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求数量" prop="quantity">
              <el-input-number v-model="bomForm.quantity" :precision="3" :min="0.001" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存数量" prop="stockQuantity">
              <el-input-number v-model="bomForm.stockQuantity" :precision="3" :min="0" style="width: 100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否已采购" prop="isPurchased">
              <el-radio-group v-model="bomForm.isPurchased">
                <el-radio :label="0">否</el-radio>
                <el-radio :label="1">是</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="到货日期" prop="expectedDate">
              <el-date-picker
                v-model="bomForm.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="预计到货日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="bomForm.remark" type="textarea" placeholder="请输入内容" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="bomDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="bomSubmitting" @click="submitBomForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog title="修改模具" v-model="editDialogVisible" width="820px" append-to-body class="mold-detail-dialog">
      <el-form ref="editFormRef" :model="editForm" :rules="editRules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联项目" prop="projectId">
              <el-select
                v-model="editForm.projectId"
                placeholder="请选择项目"
                style="width: 100%"
                filterable
                clearable
                @change="handleEditProjectChange"
              >
                <el-option v-for="item in projectOptions" :key="item.id" :label="projectOptionLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号">
              <el-input :model-value="selectedEditProjectNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具编号" prop="moldNo">
              <el-input v-model="editForm.moldNo" placeholder="请输入模具编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具名称" prop="moldName">
              <el-input v-model="editForm.moldName" placeholder="请输入模具名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具类型" prop="moldType">
              <el-select v-model="editForm.moldType" placeholder="请选择模具类型" clearable style="width: 100%">
                <el-option v-for="item in moldTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="穴数" prop="cavityNum">
              <el-input-number v-model="editForm.cavityNum" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="材质" prop="material">
              <el-input v-model="editForm.material" placeholder="请输入材质" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="editForm.weight" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="外形尺寸" prop="dimension">
              <el-input v-model="editForm.dimension" placeholder="例如 500x400x300" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="editForm.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="editForm.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="editForm.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="editForm.status" placeholder="请选择状态" style="width: 100%" @change="handleEditStatusChange">
                <el-option label="设计中" value="designing" />
                <el-option label="加工中" value="machining" />
                <el-option label="组装中" value="assembling" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-input-number v-model="editForm.priority" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否外协" prop="isOutsourced">
              <el-select v-model="editForm.isOutsourced" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="装配状态" prop="assemblyStatus">
              <el-select v-model="editForm.assemblyStatus" placeholder="请选择" style="width: 100%" :disabled="editForm.status !== 'assembling'" @change="handleEditAssemblyStatusChange">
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
            <el-form-item label="计划开始" prop="plannedStartTime">
              <el-date-picker v-model="editForm.plannedStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="plannedEndTime">
              <el-date-picker v-model="editForm.plannedEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际开始" prop="actualStartTime">
              <el-date-picker v-model="editForm.actualStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成" prop="actualEndTime">
              <el-date-picker v-model="editForm.actualEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="描述" prop="description">
              <el-input v-model="editForm.description" type="textarea" :rows="3" placeholder="请输入描述" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="editSaving" @click="submitEditForm">确定</el-button>
          <el-button @click="cancelEdit">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="amountDialogVisible" :title="amountDialogTitle" width="800px" append-to-body class="mold-detail-dialog">
      <el-form ref="amountFormRef" :model="amountForm" label-width="120px">
        <el-row :gutter="20">
          <el-col :xs="24" :md="8">
            <el-form-item label="单价">
              <el-input-number v-model="amountForm.unitPrice" :min="0" :precision="2" style="width: 100%" :disabled="amountDialogReadonly" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="数量">
              <el-input-number v-model="amountForm.quantity" :min="1" style="width: 100%" :disabled="amountDialogReadonly" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="总金额">
              <el-input-number v-model="amountForm.totalAmount" :min="0" :precision="2" style="width: 100%" :disabled="amountDialogReadonly" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :xs="24" :md="8">
            <el-form-item label="税率">
              <el-input-number v-model="amountForm.taxRate" :min="0" :max="100" :precision="2" style="width: 100%" :disabled="amountDialogReadonly" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="税额">
              <el-input-number v-model="amountForm.taxAmount" :min="0" :precision="2" style="width: 100%" :disabled="amountDialogReadonly" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="未税金额">
              <el-input-number v-model="amountForm.pretaxAmount" :min="0" :precision="2" style="width: 100%" :disabled="amountDialogReadonly" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="金额类型">
          <el-select v-model="amountForm.amountType" style="width: 100%" :disabled="amountDialogReadonly">
            <el-option label="新模" value="new_mold" />
            <el-option label="改模" value="modify_mold" />
            <el-option label="修模" value="repair_mold" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="amountForm.remark" :disabled="amountDialogReadonly" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="amountDialogVisible = false">{{ amountDialogReadonly ? '关闭' : '取消' }}</el-button>
        <el-button v-if="!amountDialogReadonly" type="primary" :loading="amountSubmitting" @click="submitAmountForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.summary-content {
  display: flex;
  gap: 30px;
  flex-wrap: wrap;
}

.summary-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 120px;
}

.summary-label {
  font-size: 14px;
  color: #606266;
  margin-bottom: 4px;
}

.summary-value {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.text-danger {
  color: #f56c6c;
}

.mb10 {
  margin-bottom: 10px;
}

.readiness-actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

.bom-quick-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: flex-end;
}

.bom-insight-row {
  margin-bottom: 10px;
}

.alert-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.alert-item {
  padding: 12px;
  border-radius: var(--mold-detail-radius);
  border: 1px solid var(--el-border-color-light);
  background: var(--el-fill-color-blank);
}

.alert-item.danger {
  border-color: rgba(245, 108, 108, 0.35);
  background: rgba(254, 240, 240, 0.6);
}

.alert-item.warning {
  border-color: rgba(230, 162, 60, 0.35);
  background: rgba(253, 246, 236, 0.8);
}

.alert-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 6px;
}

.alert-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.alert-description {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.6;
}

.progress-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}

.progress-kpi {
  padding: 10px 12px;
  border-radius: var(--mold-detail-radius);
  background: var(--el-fill-color-light);
}

.progress-kpi-label {
  display: block;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  margin-bottom: 4px;
}

.progress-kpi-value {
  font-size: 20px;
  color: var(--el-text-color-primary);
}

.demand-type-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 56px;
  height: 26px;
  padding: 0 12px;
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

@media (max-width: 768px) {
  .progress-kpis {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .bom-quick-actions {
    justify-content: flex-start;
  }
}
</style>

<script setup name="MoldDetail">
import { Plus, RefreshRight, View, Edit, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onActivated, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { listBom, addBom, updateBom, delBom, getBom, getBomMoldSummaryReport, getBomPurchaseProgressReport } from '@/api/system/bom'
import { listMaterial } from '@/api/master/material'
import { listMaterialInbound, getMaterialInbound } from '@/api/material/inbound'
import { getMold, recheckMold, retryMoldImportTask, updateMold, getMoldAmount, addMoldAmount, updateMoldAmount, delMoldAmount, listMoldAmountByMoldId } from '@/api/system/mold'
import { listPart, delPart } from '@/api/system/part'
import { listProject } from '@/api/system/project'
import { addPurchaseRequest, addPurchaseRequestDetail } from '@/api/purchase/request'
import { listMaterialCheckRecord, executeMaterialCheck } from '@/api/warehouse/materialCheck'
import { listPartCheckRecord, executePartCheck } from '@/api/production/partCheck'
import { listWorkOrder } from '@/api/production/workOrder'
import { listMaterialRequirementByMold, syncMaterialRequirementByMold } from '@/api/system/materialRequirement'
import { parseTime } from '@/utils/ruoyi'
import { enrichProcurementCategory } from '@/utils/procurementMeta'
import { mergeMaterialDemandRows } from '@/utils/materialDemand'
import { clearViewState, loadViewState, saveViewState } from '@/utils/viewStateCache'
import PartDrawer from './components/PartDrawer.vue'
import MoldStructureWorkspace from './components/MoldStructureWorkspace.vue'

const VIEW_CACHE_TTL = 2 * 60 * 1000
let detailPersistTimer = null
let detailRequestId = 0

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const amountLoading = ref(false)
const amountSaving = ref(false)
const materialTabValue = ref('demand')
const activeTab = ref('parts')
const bomViewMode = ref('summary')
const bomBusinessView = ref('all')
const bomMaterialFilter = ref('')

const mold = ref({})
const moldAmountList = ref([])
const amountForm = ref(newAmountForm())
const partList = ref([])
const workOrderCount = ref(0)
const bomList = ref([])
const bomSummaryList = ref([])
const purchaseProgressList = ref([])
const recentInboundList = ref([])
const sharedRequirementList = ref([])
const materialOptions = ref([])
const latestMaterialCheckRecord = ref(null)
const latestPartCheckRecord = ref(null)
const materialCheckLoading = ref(false)
const partCheckLoading = ref(false)
const sharedRequirementLoading = ref(false)

const partDrawerVisible = ref(false)
const partDrawerRef = ref()
const bomDialogVisible = ref(false)
const bomDialogTitle = ref('新增物料')
const bomSubmitting = ref(false)
const bomFormRef = ref()
const bomForm = ref(newBomForm())

const amountDialogVisible = ref(false)
const amountDialogTitle = ref('新增金额')
const amountDialogMode = ref('create')
const amountSubmitting = ref(false)
const amountFormRef = ref()

const editDialogVisible = ref(false)
const editSaving = ref(false)
const editFormRef = ref()
const editForm = ref(newEditForm())
const projectOptions = ref([])

const bomRules = {
  bomNo: [{ required: true, message: '物料编号不能为空', trigger: 'blur' }],
  quantity: [{ required: true, message: '数量不能为空', trigger: 'blur' }],
}

const editRules = {
  projectId: [{ required: true, message: '请选择关联项目', trigger: 'change' }],
  moldNo: [{ required: true, message: '模具编号不能为空', trigger: 'blur' }],
  moldName: [{ required: true, message: '模具名称不能为空', trigger: 'blur' }],
  status: [{ required: true, message: '状态不能为空', trigger: 'change' }],
}

const moldTypeOptions = [
  { label: '新模开发', value: '新模开发' },
  { label: '备模制作', value: '备模制作' },
  { label: '模具改模', value: '模具改模' },
  { label: '其他', value: '其他' },
]

const displayedMoldStatus = computed(() => {
  const rawStatus = mold.value?.status
  if (rawStatus === 'completed' || Number(mold.value?.isComplete ?? 0) === 1) {
    return 'completed'
  }
  if (rawStatus === 'assembling') {
    return 'assembling'
  }
  if (rawStatus === 'missing_program' || partList.value.some((item) => item.status === 'missing_program')) {
    return 'missing_program'
  }
  return workOrderCount.value > 0 ? 'machining' : 'designing'
})
const statusLabel = computed(() => moldStatusLabel(displayedMoldStatus.value))
const statusTagType = computed(() => moldStatusTag(displayedMoldStatus.value))
const effectiveAssemblyStatus = computed(() => {
  const status = displayedMoldStatus.value
  if (status === 'assembling' || status === 'completed') {
    return Number(mold.value?.assemblyStatus)
  }
  return undefined
})
const assemblyStatusLabel = computed(() => {
  return effectiveAssemblyStatus.value === undefined ? '待装配' : moldAssemblyStatusLabel(effectiveAssemblyStatus.value)
})
const assemblyStatusTagType = computed(() => {
  return effectiveAssemblyStatus.value === undefined ? 'info' : moldAssemblyStatusTag(effectiveAssemblyStatus.value)
})
const outsourceLabel = computed(() => (Number(mold.value?.isOutsourced) === 1 ? '外协' : '自制'))
const outsourceTagType = computed(() => (Number(mold.value?.isOutsourced) === 1 ? 'danger' : 'success'))
const materialCompleteLabel = computed(() => booleanStatusLabel(mold.value?.materialComplete))
const materialCompleteTag = computed(() => booleanStatusTag(mold.value?.materialComplete))
const partCompleteLabel = computed(() => booleanStatusLabel(mold.value?.partComplete))
const partCompleteTag = computed(() => booleanStatusTag(mold.value?.partComplete))
const latestMaterialCheckTime = computed(() => formatCheckRecordTime(latestMaterialCheckRecord.value))
const latestPartCheckTime = computed(() => formatCheckRecordTime(latestPartCheckRecord.value))
const latestMaterialCheckRate = computed(() => Number(latestMaterialCheckRecord.value?.completeRate ?? 0))
const latestPartCheckRate = computed(() => Number(latestPartCheckRecord.value?.completeRate ?? 0))
const showOutsourceFields = computed(() => Number(mold.value?.isOutsourced) === 1)
const amountDialogReadonly = computed(() => amountDialogMode.value === 'detail')
const moldPriorityText = computed(() => {
  if (mold.value?.priority === undefined || mold.value?.priority === null || mold.value?.priority === '') {
    return '未设置'
  }
  return `P${mold.value.priority}`
})

// BOM 缺料统计
const bomSummaryCount = computed(() => bomSummaryList.value.length)

const shortageMaterialCount = computed(() => {
  return bomSummaryList.value.filter(item => Number(item.shortageQuantity) > 0).length
})

const shortageMaterialRate = computed(() => {
  if (bomSummaryList.value.length === 0) return 0
  const shortageCount = bomSummaryList.value.filter(item => Number(item.shortageQuantity) > 0).length
  return Math.round((shortageCount / bomSummaryList.value.length) * 100)
})

const totalShortageQuantity = computed(() => {
  return bomSummaryList.value.reduce((total, item) => total + Math.max(0, Number(item.shortageQuantity) || 0), 0)
})

const purchasedMaterialCount = computed(() => {
  return bomSummaryList.value.filter((item) =>
    ['已请购', '已下单', '部分到货', '已满足'].includes(item.purchaseStatus)
  ).length
})

const materialSatisfiedRate = computed(() => {
  if (bomSummaryList.value.length === 0) return '0%'
  const satisfiedCount = bomSummaryList.value.filter((item) => Number(item.shortageQuantity || 0) <= 0).length
  return `${((satisfiedCount / bomSummaryList.value.length) * 100).toFixed(1)}%`
})

const estimatedMaterialCompleteDate = computed(() => {
  if (Number(mold.value?.materialComplete) === 1) {
    return mold.value?.materialCompleteDate || mold.value?.material_complete_date || null
  }

  const expectedDates = bomSummaryList.value
    .filter((item) => Number(item.shortageQuantity || 0) > 0 && item.expectedDate)
    .map((item) => new Date(item.expectedDate))
    .filter((item) => !Number.isNaN(item.getTime()))

  if (!expectedDates.length) {
    return null
  }

  return expectedDates.reduce((latest, current) => (current > latest ? current : latest))
})

const bomAllocationMap = computed(() => {
  return new Map(bomList.value.map((item) => [String(item.id), Number(item.allocatedQuantity || 0)]))
})

const sharedGroupRequirementList = computed(() =>
  sharedRequirementList.value.filter((item) => item.scopeType === 'shared_group')
)

const materialDemandRows = computed(() => mergeMaterialDemandRows({
  bomRows: bomList.value,
  requirementRows: sharedRequirementList.value,
  options: {
    moldId: mold.value?.id,
    moldNo: mold.value?.moldNo ?? mold.value?.mold_no,
    moldName: mold.value?.moldName ?? mold.value?.mold_name,
  },
}))

const displayRequirementRows = computed(() => {
  const rows = []
  sharedRequirementList.value.forEach((row) => {
    if (row.scopeType === 'shared_group') {
      const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : []
      if (!linkedParts.length) {
        rows.push({
          ...row,
          displayTypeLabel: '共料板',
          displayPartCode: '-',
          displayPartName: '-'
        })
        return
      }
      linkedParts.forEach((item) => {
        rows.push({
          ...row,
          displayTypeLabel: '共料板',
          displayPartCode: item.partNo || item.sourcePartCode || '-',
          displayPartName: item.partName || item.sourcePartName || '-'
        })
      })
      return
    }

    rows.push({
      ...row,
      displayTypeLabel: '独占料',
      displayPartCode: row.boardPartCode || '-',
      displayPartName: row.boardPartName || '-'
    })
  })
  return rows
})

const mergedPurchaseProgressList = computed(() => {
  return purchaseProgressList.value.map((item) => ({
    ...item,
    allocatedQuantity: bomAllocationMap.value.get(String(item.bomId ?? item.id)) ?? 0,
  }))
})

const purchaseProgressPreview = computed(() => mergedPurchaseProgressList.value.slice(0, 6))

const purchaseProgressStats = computed(() => {
  const rows = mergedPurchaseProgressList.value
  return {
    requested: rows.filter((item) => item.purchaseStatus === '已请购').length,
    ordered: rows.filter((item) => item.purchaseStatus === '已下单').length,
    inbound: rows.filter((item) => item.purchaseStatus === '部分到货').length,
    satisfied: rows.filter((item) => ['已满足', '库存充足'].includes(item.purchaseStatus)).length,
  }
})

const moldAlertList = computed(() => {
  const alerts = []
  const today = new Date()
  today.setHours(0, 0, 0, 0)

  if (shortageMaterialCount.value > 0) {
    alerts.push({
      key: 'shortage',
      level: '需处理',
      tagType: 'danger',
      type: 'danger',
      title: `当前仍有 ${shortageMaterialCount.value} 种缺料物料`,
      description: `累计缺料数量 ${totalShortageQuantity.value.toFixed(3)}，建议优先处理未请购或长期未到货项目。`,
    })
  }

  const overdueRows = mergedPurchaseProgressList.value.filter((item) => {
    const expectedDate = item.expectedDate ? new Date(item.expectedDate) : null
    return (
      Number(item.shortageQuantity || 0) > 0 &&
      ['已请购', '已下单', '部分到货'].includes(item.purchaseStatus) &&
      expectedDate &&
      !Number.isNaN(expectedDate.getTime()) &&
      expectedDate < today &&
      Number(item.inboundQuantity || 0) <= 0
    )
  })
  if (overdueRows.length > 0) {
    alerts.push({
      key: 'overdue',
      level: '关注',
      tagType: 'warning',
      type: 'warning',
      title: `有 ${overdueRows.length} 条采购进度已超预计到货日期`,
      description: '建议采购人员优先核对供应商回复、订单状态和催料情况。',
    })
  }

  const inboundUnallocatedRows = mergedPurchaseProgressList.value.filter((item) => {
    return Number(item.inboundQuantity || 0) > 0 && Number(item.allocatedQuantity || 0) <= 0
  })
  if (inboundUnallocatedRows.length > 0) {
    alerts.push({
      key: 'inbound_unallocated',
      level: '待分配',
      tagType: 'warning',
      type: 'warning',
      title: `有 ${inboundUnallocatedRows.length} 条已到货物料尚未分配`,
      description: '建议仓库尽快执行入库分配，避免到货物料未及时回写到具体 BOM。',
    })
  }

  const allocatedIncompleteRows = bomList.value.filter((item) => {
    return Number(item.allocatedQuantity || 0) > 0 && Number(item.shortageQuantity || 0) > 0
  })
  if (allocatedIncompleteRows.length > 0) {
    alerts.push({
      key: 'allocated_incomplete',
      level: '继续跟进',
      tagType: 'info',
      type: 'info',
      title: `有 ${allocatedIncompleteRows.length} 条 BOM 已分配但仍未齐套`,
      description: '说明当前分配量尚不足以满足需求，仍需继续采购或补充分配。',
    })
  }

  return alerts
})

const isMoldOverdue = computed(() => {
  if (displayedMoldStatus.value === 'completed') {
    return false
  }
  const plannedEndTime = toComparableDate(mold.value?.plannedEndTime)
  if (!plannedEndTime) {
    return false
  }
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return plannedEndTime < today
})

const moldRiskSummary = computed(() => {
  if (Number(mold.value?.assemblyStatus) === 3) {
    return {
      tagType: 'danger',
      label: '异常',
      shortText: '装配异常',
      description: '当前装配状态异常，建议优先进入整修单确认责任、处理进度和恢复时间。',
    }
  }

  if (isMoldOverdue.value) {
    return {
      tagType: 'danger',
      label: '逾期',
      shortText: '计划已超期',
      description: `计划完成时间 ${formatDate(mold.value?.plannedEndTime)} 已超期，当前仍需继续推进 ${statusLabel.value} 阶段。`,
    }
  }

  if (shortageMaterialCount.value > 0) {
    return {
      tagType: 'warning',
      label: '缺料',
      shortText: `${shortageMaterialCount.value} 种缺料`,
      description: `当前还有 ${shortageMaterialCount.value} 种物料未齐套，建议优先处理待采购、采购中和待分配物料。`,
    }
  }

  if (Number(mold.value?.partComplete) !== 1) {
    return {
      tagType: 'warning',
      label: '未齐套',
      shortText: '零件未齐套',
      description: '零件齐套尚未完成，建议尽快查看零件列表或齐套检查结果，避免影响后续装配。',
    }
  }

  if (moldAlertList.value.length > 0) {
    return {
      tagType: 'warning',
      label: '待关注',
      shortText: moldAlertList.value[0].title,
      description: moldAlertList.value[0].description,
    }
  }

  return {
    tagType: 'success',
    label: '正常',
    shortText: '当前可推进',
    description: '当前未发现明显阻塞项，可以按当前阶段继续推进并保持数据闭环。',
  }
})

const moldStageGuide = computed(() => {
  if (Number(mold.value?.assemblyStatus) === 3) {
    return {
      title: '装配异常处理阶段',
      description: '当前重点不是继续看明细，而是尽快确认异常责任、审批动作和恢复计划。',
      owner: '装配 / 工艺 / 项目负责人',
      nextStep: '优先进入整修单确认异常节点、责任人和处理结论。',
      primaryActionLabel: '查看整修单',
      primaryActionKey: 'repair',
      secondaryActionLabel: '查看关联零件',
      secondaryActionKey: 'parts',
    }
  }

  if (shortageMaterialCount.value > 0 || Number(mold.value?.materialComplete) !== 1) {
    return {
      title: '物料齐套推进阶段',
      description: '当前模具仍存在缺料或采购闭环未完成，用户最需要的是直接进入采购跟踪处理。',
      owner: '采购 / 仓储',
      nextStep: '先处理待采购、采购中和待分配物料，再回到模具推进装配。',
      primaryActionLabel: '进入采购跟踪',
      primaryActionKey: 'purchase',
      secondaryActionLabel: '查看入库分配',
      secondaryActionKey: 'allocation',
    }
  }

  if (Number(mold.value?.partComplete) !== 1) {
    return {
      title: '零件齐套推进阶段',
      description: '物料准备基本完成，但零件尚未闭环，当前应重点查看加工和齐套检查结果。',
      owner: '生产 / 加工',
      nextStep: '跟进未完成零件并确认是否影响装配计划。',
      primaryActionLabel: '查看零件齐套',
      primaryActionKey: 'partCheck',
      secondaryActionLabel: '查看关联零件',
      secondaryActionKey: 'parts',
    }
  }

  if (displayedMoldStatus.value === 'designing') {
    return {
      title: '设计与 BOM 冻结阶段',
      description: '当前重点是确认图纸版本、BOM 明细和后续采购需求，避免设计输出不清晰。',
      owner: '设计 / 项目',
      nextStep: '进入 BOM 明细核对物料结构，确认后再推进采购。',
      primaryActionLabel: '查看 BOM 明细',
      primaryActionKey: 'bomDetail',
      secondaryActionLabel: '查看采购跟踪',
      secondaryActionKey: 'purchase',
    }
  }

  if (displayedMoldStatus.value === 'machining') {
    return {
      title: '加工推进阶段',
      description: '当前应关注零件加工完成率和是否存在影响装配的阻塞项。',
      owner: '生产 / 工艺',
      nextStep: '进入关联零件查看未完成项，再结合齐套检查安排后续装配。',
      primaryActionLabel: '查看关联零件',
      primaryActionKey: 'parts',
      secondaryActionLabel: '查看零件齐套',
      secondaryActionKey: 'partCheck',
    }
  }

  if (displayedMoldStatus.value === 'assembling') {
    return {
      title: '装配试模阶段',
      description: '当前已经进入装配阶段，重点是关注装配状态、异常反馈和交付时间。',
      owner: '装配 / 试模',
      nextStep: '持续跟进装配结果，若出现异常及时转整修处理。',
      primaryActionLabel: '查看关联零件',
      primaryActionKey: 'parts',
      secondaryActionLabel: '查看整修单',
      secondaryActionKey: 'repair',
    }
  }

  if (displayedMoldStatus.value === 'completed') {
    return {
      title: '完工收尾阶段',
      description: '模具已完成，当前重点是确认入库、资料归档和交付闭环是否一致。',
      owner: '项目 / 仓储',
      nextStep: '查看最近入库和采购闭环，确保资料状态与现场一致。',
      primaryActionLabel: '查看采购跟踪',
      primaryActionKey: 'purchase',
      secondaryActionLabel: '查看入库分配',
      secondaryActionKey: 'allocation',
    }
  }

  return {
    title: '模具推进阶段',
    description: '当前可以从业务区块直接进入下一步动作，避免在多个二级页面之间来回寻找入口。',
    owner: '项目负责人',
    nextStep: '优先根据当前状态进入 BOM、零件或整修处理页面。',
    primaryActionLabel: '查看 BOM 汇总',
    primaryActionKey: 'bomSummary',
    secondaryActionLabel: '查看关联零件',
    secondaryActionKey: 'parts',
  }
})

const recentInboundPreview = computed(() => {
  return recentInboundList.value.slice(0, 8).map((item) => ({
    ...item,
    allocatedQuantity: bomAllocationMap.value.get(String(item.bomId)) ?? 0,
  }))
})

function resolveBomBusinessState(row = {}) {
  const shortageQuantity = Number(row.shortageQuantity || 0)
  const allocatedQuantity = Number(row.allocatedQuantity || 0)
  const inboundQuantity = Number(row.inboundQuantity || 0)
  const purchaseStatus = row.purchaseStatus || (Number(row.isPurchased) === 1 ? '已请购' : '待采购')

  if (shortageQuantity <= 0) {
    return 'satisfied'
  }
  if (inboundQuantity > 0 && allocatedQuantity <= 0) {
    return 'pendingAllocation'
  }
  if (['已请购', '已下单', '部分到货'].includes(purchaseStatus)) {
    return 'purchasing'
  }
  return 'pendingPurchase'
}

const bomBusinessCards = computed(() => {
  const rows = bomList.value || []
  const countBy = (key) => rows.filter((item) => resolveBomBusinessState(item) === key).length
  return [
    { key: 'all', label: '全部物料', count: rows.length, type: '' },
    { key: 'pendingPurchase', label: '待采购', count: countBy('pendingPurchase'), type: 'danger' },
    { key: 'purchasing', label: '采购中', count: countBy('purchasing'), type: 'warning' },
    { key: 'pendingAllocation', label: '待分配', count: countBy('pendingAllocation'), type: 'primary' },
    { key: 'satisfied', label: '已满足', count: countBy('satisfied'), type: 'success' },
  ]
})

function matchesBomBusinessView(row = {}) {
  if (bomBusinessView.value === 'all') {
    return true
  }
  return resolveBomBusinessState(row) === bomBusinessView.value
}

const filteredBomSummaryList = computed(() => {
  const rows = bomBusinessView.value === 'all'
    ? bomSummaryList.value
    : bomSummaryList.value.filter((item) => matchesBomBusinessView(item))
  return rows.filter((item) => matchesBomMaterialFilter(item))
})

const filteredBomList = computed(() => {
  const rows = bomBusinessView.value === 'all'
    ? bomList.value
    : bomList.value.filter((item) => matchesBomBusinessView(item))
  return rows.filter((item) => matchesBomMaterialFilter(item))
})

const filteredPurchaseProgressList = computed(() => {
  return mergedPurchaseProgressList.value
    .filter((item) => matchesBomBusinessView(item))
    .filter((item) => matchesBomMaterialFilter(item))
})
const showAssemblyStatus = computed(() => {
  return effectiveAssemblyStatus.value !== undefined
})

const displayedCompletedQuantity = computed(() => {
  const quantity = Number(mold.value?.quantity ?? 0)
  const completedQuantity = Number(mold.value?.completedQuantity ?? 0)
  if (displayedMoldStatus.value === 'completed' || Number(mold.value?.isComplete ?? 0) === 1) {
    return quantity > 0 ? quantity : Math.max(completedQuantity, 1)
  }
  return completedQuantity
})

const completionProgress = computed(() => {
  const status = displayedMoldStatus.value
  const assemblyStatus = Number(mold.value?.assemblyStatus)
  const isComplete = Number(mold.value?.isComplete ?? 0) === 1
  if (status === 'completed' || isComplete) {
    return 100
  }

  if (status === 'assembling') {
    return (
      {
        0: 80,
        1: 88,
        2: 95,
        3: 72,
      }[assemblyStatus] || 80
    )
  }

  return (
    {
      designing: 20,
      missing_program: 32,
      machining: 55,
      completed: 100,
    }[status] || 0
  )
})

const selectedEditProjectNo = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(editForm.value.projectId))
  return selectedProject?.projectNo ?? selectedProject?.project_no ?? editForm.value.projectNo ?? ''
})

const displayProjectLabel = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(mold.value.projectId))
  return projectOptionLabel(
    selectedProject || {
      id: mold.value.projectId,
      projectNo: mold.value.projectNo ?? mold.value.project_no,
      projectName: mold.value.projectName ?? mold.value.project_name,
    }
  )
})

const displayProjectNo = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(mold.value.projectId))
  return selectedProject?.projectNo ?? selectedProject?.project_no ?? mold.value.projectNo ?? '-'
})

const amountTableData = computed(() => 
  moldAmountList.value.map(item => ({
    id: item.id,
    moldNo: item?.moldNo || mold.value?.moldNo || '-',
    unitPrice: item?.unitPrice ?? '-',
    quantity: item?.quantity ?? '-',
    totalAmount: item?.totalAmount ?? '-',
    taxRateText:
      item?.taxRate !== undefined && item?.taxRate !== null ? `${item.taxRate}%` : '-',
    taxAmount: item?.taxAmount ?? '-',
    pretaxAmount: item?.pretaxAmount ?? '-',
    amountTypeLabel: amountTypeLabel(item?.amountType),
    remark: item?.remark || '-',
  }))
)

function newAmountForm() {
  return {
    id: undefined,
    unitPrice: 0,
    quantity: 1,
    totalAmount: 0,
    taxRate: 13,
    taxAmount: 0,
    pretaxAmount: 0,
    amountType: 'new_mold',
    remark: '',
  }
}

function newBomForm() {
  return {
    id: undefined,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    materialSourceMode: 'existing',
    materialId: undefined,
    materialName: undefined,
    specification: undefined,
    quantity: 1,
    unit: 'PCS',
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    remark: undefined
  }
}

function handleBomMaterialModeChange(mode) {
  if (mode === 'new') {
    bomForm.value.materialId = undefined
    bomForm.value.stockQuantity = 0
    return
  }
  bomForm.value.materialId = undefined
  bomForm.value.stockQuantity = 0
}

function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => item.id === materialId)
  if (selected) {
    bomForm.value.bomNo = selected.materialNo || selected.material_no || bomForm.value.bomNo
    bomForm.value.materialName = selected.materialName
    bomForm.value.specification = selected.specification
    bomForm.value.unit = selected.unit
    bomForm.value.stockQuantity = selected.stockQuantity || 0
    return
  }
  bomForm.value.stockQuantity = 0
}

function validateBomPayload() {
  const materialSourceMode = bomForm.value.materialSourceMode || 'existing'
  if (materialSourceMode === 'existing') {
    if (!bomForm.value.materialId) {
      ElMessage.warning('请选择已有物料')
      return false
    }
    return true
  }

  if (!String(bomForm.value.materialName || '').trim()) {
    ElMessage.warning('请输入物料名称')
    return false
  }
  if (!String(bomForm.value.unit || '').trim()) {
    ElMessage.warning('请输入单位')
    return false
  }
  bomForm.value.stockQuantity = 0
  return true
}

async function loadMaterialOptions() {
  const res = await listMaterial({ pageNum: 1, pageSize: 1000, status: "active" })
  materialOptions.value = res?.rows ?? []
}

function newEditForm() {
  return {
    id: undefined,
    projectId: undefined,
    projectNo: undefined,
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
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualStartTime: undefined,
    actualEndTime: undefined,
    priority: undefined,
    assemblyStatus: undefined,
    isComplete: undefined,
    isOutsourced: 0,
    outsourceStatus: undefined,
    outsourceSupplierId: undefined,
    outsourceSupplierName: undefined,
    outsourceId: undefined,
    description: undefined,
  }
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
}

function dateOf(value) {
  if (!value) return undefined
  return typeof value === 'string' ? value.slice(0, 10) : parseTime(value, '{y}-{m}-{d}')
}

function normalize(src = {}) {
  return {
    id: num(src.id),
    projectId: num(src.projectId ?? src.project_id),
    projectNo: src.projectNo ?? src.project_no,
    moldNo: src.moldNo ?? src.mold_no,
    moldName: src.moldName ?? src.mold_name,
    moldType: src.moldType ?? src.mold_type,
    cavityNum: num(src.cavityNum ?? src.cavity_num),
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    quantity: num(src.quantity),
    status: src.status ?? 'designing',
    plannedStartTime: dateOf(src.plannedStartTime ?? src.planned_start_time),
    plannedEndTime: dateOf(src.plannedEndTime ?? src.planned_end_time),
    actualStartTime: dateOf(src.actualStartTime ?? src.actual_start_time ?? src.productionEndTime ?? src.production_end_time),
    actualEndTime: dateOf(src.actualEndTime ?? src.actual_end_time),
    priority: num(src.priority),
    assemblyStatus: num(src.assemblyStatus ?? src.assembly_status),
    isComplete: num(src.isComplete ?? src.is_complete),
    isOutsourced: num(src.isOutsourced ?? src.is_outsourced) ?? 0,
    outsourceStatus: src.outsourceStatus ?? src.outsource_status,
    outsourceSupplierId: src.outsourceSupplierId ?? src.outsource_supplier_id,
    outsourceSupplierName: src.outsourceSupplierName ?? src.outsource_supplier_name,
    outsourceId: src.outsourceId ?? src.outsource_id,
    description: src.description,
  }
}

function mergeDefined(base, extra) {
  const next = { ...base }
  Object.keys(extra || {}).forEach((key) => {
    if (extra[key] !== undefined) {
      next[key] = extra[key]
    }
  })
  return next
}

function projectOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no
  const projectName = item?.projectName ?? item?.project_name
  return [projectNo, projectName].filter(Boolean).join(' / ') || `ID:${item?.id}`
}

function dataOf(response) {
  return response?.data ?? response ?? {}
}

function rowsOf(response) {
  return response?.rows ?? response?.data ?? []
}

function demandTypeBadgeClass(label) {
  const text = String(label || '').trim()
  if (text === '共料板') {
    return 'is-shared'
  }
  if (text === '独占料' || text === '独料板') {
    return 'is-exclusive'
  }
  return 'is-standard'
}

function detailCacheKey(moldId) {
  return `system:mold:detail:${moldId}`
}

function isSameDetailRequest(requestId, moldId) {
  return requestId === detailRequestId && String(route.params.moldId) === String(moldId)
}

function restoreDetailState(moldId) {
  if (!moldId) {
    return false
  }
  const cached = loadViewState(detailCacheKey(moldId), { maxAge: VIEW_CACHE_TTL })
  if (!cached) {
    return false
  }
  if (!cached.mold || !cached.mold.id) {
    clearViewState(detailCacheKey(moldId))
    return false
  }
  mold.value = cached.mold || {}
  partList.value = Array.isArray(cached.partList) ? cached.partList : []
  bomList.value = Array.isArray(cached.bomList) ? cached.bomList : []
  sharedRequirementList.value = Array.isArray(cached.sharedRequirementList) ? cached.sharedRequirementList : []
  moldAmountList.value = Array.isArray(cached.moldAmountList) ? cached.moldAmountList : []
  bomSummaryList.value = Array.isArray(cached.bomSummaryList) ? cached.bomSummaryList : []
  purchaseProgressList.value = Array.isArray(cached.purchaseProgressList) ? cached.purchaseProgressList : []
  recentInboundList.value = Array.isArray(cached.recentInboundList) ? cached.recentInboundList : []
  latestMaterialCheckRecord.value = cached.latestMaterialCheckRecord ?? null
  latestPartCheckRecord.value = cached.latestPartCheckRecord ?? null
  workOrderCount.value = Number(cached.workOrderCount ?? 0)
  if (cached.materialTabValue === 'amount') {
    materialTabValue.value = 'amount'
  }
  return true
}

function persistDetailState() {
  const moldId = mold.value?.id
  if (!moldId) {
    return
  }
  saveViewState(detailCacheKey(moldId), {
    mold: mold.value,
    partList: partList.value,
    bomList: bomList.value,
    sharedRequirementList: sharedRequirementList.value,
    moldAmountList: moldAmountList.value,
    bomSummaryList: bomSummaryList.value,
    purchaseProgressList: purchaseProgressList.value,
    recentInboundList: recentInboundList.value,
    latestMaterialCheckRecord: latestMaterialCheckRecord.value,
    latestPartCheckRecord: latestPartCheckRecord.value,
    workOrderCount: workOrderCount.value,
    materialTabValue: materialTabValue.value,
  })
}

function schedulePersistDetailState() {
  if (!mold.value?.id) {
    return
  }
  if (detailPersistTimer) {
    clearTimeout(detailPersistTimer)
  }
  detailPersistTimer = setTimeout(() => {
    detailPersistTimer = null
    persistDetailState()
  }, 100)
}

async function loadPartAndWorkOrder(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  const [partResponse, workOrderResponse] = await Promise.allSettled([
    listPart({ moldId: targetMoldId, pageNum: 1, pageSize: 1000 }),
    listWorkOrder({ pageNum: 1, pageSize: 1, moldId: targetMoldId }),
  ])
  if (!isSameDetailRequest(requestId, targetMoldId)) {
    return
  }
  partList.value = partResponse.status === 'fulfilled' ? rowsOf(partResponse.value) : []
  workOrderCount.value =
    workOrderResponse.status === 'fulfilled'
      ? Number(workOrderResponse.value?.total ?? rowsOf(workOrderResponse.value).length ?? 0)
      : 0
  schedulePersistDetailState()
}

async function loadBomListData(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  const response = await listBom({ moldId: targetMoldId })
  if (!isSameDetailRequest(requestId, targetMoldId)) {
    return
  }
  bomList.value = rowsOf(response).map((row) => enrichProcurementCategory(row, 'hardware_standard'))
  schedulePersistDetailState()
}

async function loadBomSummaryData(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  const response = await getBomMoldSummaryReport({ moldId: targetMoldId })
  if (!isSameDetailRequest(requestId, targetMoldId)) {
    return
  }
  bomSummaryList.value = dataOf(response)
  schedulePersistDetailState()
}

async function loadPurchaseProgressData(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  const response = await getBomPurchaseProgressReport({ moldId: targetMoldId })
  if (!isSameDetailRequest(requestId, targetMoldId)) {
    return
  }
  purchaseProgressList.value = dataOf(response)
  schedulePersistDetailState()
}

async function loadSharedRequirementData(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  sharedRequirementLoading.value = true
  try {
    const response = await listMaterialRequirementByMold(targetMoldId)
    if (!isSameDetailRequest(requestId, targetMoldId)) {
      return
    }
    sharedRequirementList.value = (response?.data ?? []).map((row) => enrichProcurementCategory(row, 'steel_plate'))
    schedulePersistDetailState()
  } finally {
    if (isSameDetailRequest(requestId, targetMoldId)) {
      sharedRequirementLoading.value = false
    }
  }
}

async function loadRecentInboundData(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  const rows = await loadRecentInboundRecords(targetMoldId)
  if (!isSameDetailRequest(requestId, targetMoldId)) {
    return
  }
  recentInboundList.value = rows
  schedulePersistDetailState()
}

async function getDetail(options = {}) {
  const { background = false } = options
  const targetMoldId = route.params.moldId
  const requestId = ++detailRequestId
  if (!background) {
    loading.value = true
  }
  try {
    const response = await getMold(targetMoldId)
    if (!isSameDetailRequest(requestId, targetMoldId)) {
      return
    }
    mold.value = dataOf(response)
    await Promise.allSettled([
      loadPartAndWorkOrder(targetMoldId, requestId),
      loadBomListData(targetMoldId, requestId),
      loadSharedRequirementData(targetMoldId, requestId),
      materialTabValue.value === 'amount' ? getAmountDetail(targetMoldId, requestId) : Promise.resolve(),
    ])
    schedulePersistDetailState()
    if (!background && isSameDetailRequest(requestId, targetMoldId)) {
      loading.value = false
    }
    Promise.allSettled([
      materialTabValue.value !== 'amount' ? getAmountDetail(targetMoldId, requestId) : Promise.resolve(),
      loadCheckSnapshots(requestId, targetMoldId),
      loadBomSummaryData(targetMoldId, requestId),
      loadPurchaseProgressData(targetMoldId, requestId),
      loadRecentInboundData(targetMoldId, requestId),
    ])
  } finally {
    if (!background && isSameDetailRequest(requestId, targetMoldId)) {
      loading.value = false
    }
  }
}

async function refreshMoldSnapshot() {
  const response = await getMold(route.params.moldId)
  mold.value = dataOf(response)
  schedulePersistDetailState()
}

async function loadMaterialCheckSnapshot(requestId = detailRequestId, targetMoldId = route.params.moldId) {
  const moldNo = mold.value?.moldNo
  if (!moldNo) {
    latestMaterialCheckRecord.value = null
    return
  }
  try {
    const response = await listMaterialCheckRecord({ pageNum: 1, pageSize: 1, moldNo })
    if (!isSameDetailRequest(requestId, targetMoldId)) {
      return
    }
    latestMaterialCheckRecord.value = response?.rows?.[0] ?? null
    schedulePersistDetailState()
  } catch (error) {
    console.error('加载物料齐套检查记录失败:', error)
    if (isSameDetailRequest(requestId, targetMoldId)) {
      latestMaterialCheckRecord.value = null
    }
  }
}

async function loadPartCheckSnapshot(requestId = detailRequestId, targetMoldId = route.params.moldId) {
  const moldNo = mold.value?.moldNo
  if (!moldNo) {
    latestPartCheckRecord.value = null
    return
  }
  try {
    const response = await listPartCheckRecord({ pageNum: 1, pageSize: 1, moldNo })
    if (!isSameDetailRequest(requestId, targetMoldId)) {
      return
    }
    latestPartCheckRecord.value = response?.rows?.[0] ?? null
    schedulePersistDetailState()
  } catch (error) {
    console.error('加载零件齐套检查记录失败:', error)
    if (isSameDetailRequest(requestId, targetMoldId)) {
      latestPartCheckRecord.value = null
    }
  }
}

async function loadCheckSnapshots(requestId = detailRequestId, targetMoldId = route.params.moldId) {
  await Promise.allSettled([
    loadMaterialCheckSnapshot(requestId, targetMoldId),
    loadPartCheckSnapshot(requestId, targetMoldId)
  ])
}

async function handleExecuteMaterialCheck() {
  if (!mold.value?.id) return
  materialCheckLoading.value = true
  try {
    await executeMaterialCheck(mold.value.id)
    ElMessage.success('物料齐套检查执行成功')
    await Promise.allSettled([loadMaterialCheckSnapshot(), refreshMoldSnapshot(), getRelatedData()])
  } finally {
    materialCheckLoading.value = false
  }
}

async function handleExecutePartCheck() {
  if (!mold.value?.id) return
  partCheckLoading.value = true
  try {
    await executePartCheck(mold.value.id)
    ElMessage.success('零件齐套检查执行成功')
    await Promise.allSettled([loadPartCheckSnapshot(), refreshMoldSnapshot()])
  } finally {
    partCheckLoading.value = false
  }
}

async function handleGenerateMaterialPurchaseRequest() {
  // 直接调用现有的 BOM 物料采购生成函数
  await handleGeneratePurchaseRequest()
}

function handleGeneratePlatePurchaseRequest() {
  if (!mold.value?.id) {
    ElMessage.warning('当前模具信息不存在，无法进入钢料采购')
    return
  }
  router.push({
    path: '/purchase/request',
    query: {
      moldId: String(mold.value.id),
      sourceMode: 'plate',
      sourceType: 'plate',
      autoOpen: '1',
      t: String(Date.now())
    }
  })
}

function handleOpenMaterialCheckHistory() {
  router.push({ path: '/warehouse/materialCheck', query: { moldNo: mold.value?.moldNo } })
}

function handleOpenPartCheckHistory() {
  router.push({ path: '/production/partCheck', query: { moldNo: mold.value?.moldNo } })
}

function handleViewPurchaseProgress() {
  router.push({
    name: 'Bom',
    query: {
      moldId: String(mold.value?.id ?? ''),
      activeTab: 'purchaseProgress',
      t: String(Date.now())
    }
  })
}

function handleViewInboundAllocation() {
  router.push({
    path: '/warehouse/inboundAllocation',
    query: {
      moldNo: mold.value?.moldNo ?? '',
      t: String(Date.now())
    }
  })
}

function handleFocusRecentInbound() {
  getRelatedData()
}

async function loadProjectOptions() {
  const res = await listProject({ pageNum: 1, pageSize: 1000, _t: Date.now() })
  projectOptions.value = res?.rows ?? []
}

function resetEditForm() {
  editFormRef.value?.resetFields()
  editForm.value = newEditForm()
}

async function handleEdit() {
  resetEditForm()
  await loadProjectOptions()
  const rowData = normalize(mold.value)
  const detail = normalize(dataOf(mold.value))
  editForm.value = mergeDefined(mergeDefined(newEditForm(), rowData), detail)
  editForm.value.id = detail.id ?? rowData.id ?? mold.value.id
  editDialogVisible.value = true
}

async function handleRecheckMold() {
  const moldId = mold.value?.id || route.params.moldId
  if (!moldId) {
    ElMessage.warning('当前模具不存在')
    return
  }
  await recheckMold(moldId)
  ElMessage.success('模具重校验任务已创建，请稍后刷新查看结果')
  await getDetail()
}

async function handleRetryImportTask() {
  const taskId = mold.value?.lastImportTaskId
  if (!taskId) {
    ElMessage.warning('当前模具没有可重试的导入任务')
    return
  }
  await retryMoldImportTask(taskId)
  ElMessage.success('导入任务重试已创建，请稍后刷新查看结果')
  await getDetail()
}

function cancelEdit() {
  editDialogVisible.value = false
  resetEditForm()
}

function handleEditProjectChange(value) {
  editForm.value.projectId = num(value)
}

function handleEditStatusChange() {
  if (editForm.value.status !== 'assembling') {
    editForm.value.assemblyStatus = undefined
  }
}

function handleEditAssemblyStatusChange(value) {
  if (value === 2) {
    editForm.value.status = 'completed'
  }
}

async function submitEditForm() {
  await editFormRef.value?.validate(async (valid) => {
    if (!valid) return
    editSaving.value = true
    try {
      await updateMold(editForm.value)
      ElMessage.success('修改成功')
      editDialogVisible.value = false
      await getDetail()
    } finally {
      editSaving.value = false
    }
  })
}

async function getRelatedData(targetMoldId = mold.value?.id || route.params.moldId, requestId = detailRequestId) {
  await Promise.allSettled([
    loadPartAndWorkOrder(targetMoldId, requestId),
    loadBomListData(targetMoldId, requestId),
    loadBomSummaryData(targetMoldId, requestId),
    loadPurchaseProgressData(targetMoldId, requestId),
    loadRecentInboundData(targetMoldId, requestId),
    loadSharedRequirementData(targetMoldId, requestId),
  ])
}

async function handleSyncSharedRequirements() {
  if (!mold.value?.id) {
    ElMessage.warning('当前模具信息不存在，无法同步钢料需求')
    return
  }
  sharedRequirementLoading.value = true
  try {
    const response = await syncMaterialRequirementByMold(mold.value.id)
    const result = response?.data || {}
    ElMessage.success(
      `同步成功：共料组 ${result.totalGroupCount || 0} 个，钢料需求 ${result.syncedRequirementCount || 0} 条，关联零件 ${result.linkedPartCount || 0} 个`
    )
    const listResponse = await listMaterialRequirementByMold(mold.value.id)
    sharedRequirementList.value = (listResponse?.data ?? []).map((row) => enrichProcurementCategory(row, 'steel_plate'))
    schedulePersistDetailState()
  } catch (error) {
    ElMessage.error(`同步失败：${error.message || '未知错误'}`)
  } finally {
    sharedRequirementLoading.value = false
  }
}

function formatRequirementDimension(row = {}) {
  const values = [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '')
  if (!values.length) {
    return '-'
  }
  return values.join(' × ')
}

function isSharedBoardRow(row = {}) {
  if (row.scopeType !== 'shared_group') {
    return false
  }
  const displayPartCode = String(row.displayPartCode || '').trim().toUpperCase()
  const boardPartCode = String(row.boardPartCode || '').trim().toUpperCase()
  return Boolean(displayPartCode) && Boolean(boardPartCode) && displayPartCode === boardPartCode
}

async function loadRecentInboundRecords(moldId) {
  const response = await listMaterialInbound({ pageNum: 1, pageSize: 20 })
  const inboundHeaders = rowsOf(response)
  if (!inboundHeaders.length) {
    return []
  }

  const detailResponses = await Promise.allSettled(
    inboundHeaders.slice(0, 12).map((item) => getMaterialInbound(item.id))
  )

  const rows = []
  detailResponses.forEach((result) => {
    if (result.status !== 'fulfilled') {
      return
    }
    const inboundDetail = dataOf(result.value)
    const detailList = inboundDetail?.detailList || inboundDetail?.detail_list || []
    detailList.forEach((detail) => {
      const currentMoldId = detail?.moldId ?? detail?.mold_id
      if (String(currentMoldId) !== String(moldId)) {
        return
      }

      rows.push({
        inboundId: inboundDetail?.id,
        inboundNo: inboundDetail?.inboundNo ?? inboundDetail?.inbound_no,
        inboundDate: inboundDetail?.inboundDate ?? inboundDetail?.inbound_date,
        warehouse: inboundDetail?.warehouse,
        bomId: detail?.bomId ?? detail?.bom_id,
        materialNo: detail?.materialNo ?? detail?.material_no,
        materialName: detail?.materialName ?? detail?.material_name,
        batchNo: detail?.batchNo ?? detail?.batch_no,
        inboundQuantity: Number(detail?.inboundQuantity ?? detail?.inbound_quantity ?? 0),
        qualifiedQuantity: Number(
          detail?.qualifiedQuantity ?? detail?.qualified_quantity ?? detail?.inboundQuantity ?? detail?.inbound_quantity ?? 0
        )
      })
    })
  })

  return rows
    .sort((a, b) => new Date(b.inboundDate || 0).getTime() - new Date(a.inboundDate || 0).getTime())
    .slice(0, 8)
}

async function getAmountDetail(targetMoldId = route.params.moldId, requestId = detailRequestId) {
  amountLoading.value = true
  try {
    let amountList = []
    try {
      const response = await listMoldAmountByMoldId(targetMoldId)
      amountList = response?.data ?? []
      if (!Array.isArray(amountList)) {
        amountList = []
      }
    } catch (error) {
      console.warn('listMoldAmountByMoldId failed, falling back to getMoldAmount:', error)
      const response = await getMoldAmount(targetMoldId)
      const amountData = dataOf(response)
      amountList = amountData ? [amountData] : []
    }
    if (!isSameDetailRequest(requestId, targetMoldId)) {
      return
    }
    moldAmountList.value = amountList
    schedulePersistDetailState()
  } finally {
    if (isSameDetailRequest(requestId, targetMoldId)) {
      amountLoading.value = false
    }
  }
}

function handleRefreshMaterialSection() {
  if (materialTabValue.value === 'demand') {
    getRelatedData()
    return
  }
  getAmountDetail()
}



function handleAddAmount() {
  amountDialogMode.value = 'create'
  amountForm.value = buildAmountForm()
  amountDialogTitle.value = '新增金额'
  amountDialogVisible.value = true
}

function handleAmountDetail(row) {
  amountDialogMode.value = 'detail'
  amountForm.value = buildAmountForm(row)
  amountDialogTitle.value = '金额详情'
  amountDialogVisible.value = true
}

function handleAmountEdit(row) {
  amountDialogMode.value = 'edit'
  amountForm.value = buildAmountForm(row)
  amountDialogTitle.value = '修改金额'
  amountDialogVisible.value = true
}

async function handleAmountDelete(row) {
  ElMessageBox.confirm('是否确认删除该金额信息？', '系统提示', { type: 'warning' })
    .then(() => delMoldAmount(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getAmountDetail()
    })
    .catch(() => {})
}

async function submitAmountForm() {
  if (amountDialogReadonly.value) {
    amountDialogVisible.value = false
    return
  }
  amountSubmitting.value = true
  try {
    const payload = {
      ...amountForm.value,
      moldId: mold.value?.id,
      moldNo: mold.value?.moldNo,
      projectId: mold.value?.projectId,
    }
    const request = payload.id ? updateMoldAmount(payload) : addMoldAmount(payload)
    await request
    ElMessage.success('保存成功')
    amountDialogVisible.value = false
    await getAmountDetail()
  } finally {
    amountSubmitting.value = false
  }
}

function buildAmountForm(row) {
  const amountData = row?.id
    ? moldAmountList.value.find((item) => String(item.id) === String(row.id))
    : null

  return {
    ...newAmountForm(),
    id: amountData?.id,
    moldId: mold.value?.id,
    moldNo: mold.value?.moldNo,
    projectId: mold.value?.projectId,
    unitPrice: amountData?.unitPrice ?? 0,
    quantity: amountData?.quantity ?? 1,
    totalAmount: amountData?.totalAmount ?? 0,
    taxRate: amountData?.taxRate ?? 13,
    taxAmount: amountData?.taxAmount ?? 0,
    pretaxAmount: amountData?.pretaxAmount ?? 0,
    amountType: amountData?.amountType ?? 'new_mold',
    remark: amountData?.remark ?? '',
  }
}

function handleAddPart() {
  partDrawerRef.value?.openCreate()
}

async function handleGeneratePurchaseRequest() {
  // 筛选出需要采购的物料（缺料数量 > 0 且未采购）
  const needPurchaseItems = bomList.value.filter(item => {
    return item.shortageQuantity > 0 && item.isPurchased !== 1
  })
  
  if (needPurchaseItems.length === 0) {
    ElMessage.info('没有需要采购的物料')
    return
  }
  
  try {
    // 生成物料采购单号
    const now = new Date()
    const year = now.getFullYear()
    const month = String(now.getMonth() + 1).padStart(2, '0')
    const day = String(now.getDate()).padStart(2, '0')
    const hours = String(now.getHours()).padStart(2, '0')
    const minutes = String(now.getMinutes()).padStart(2, '0')
    const seconds = String(now.getSeconds()).padStart(2, '0')
    const requestNo = `PR${year}${month}${day}${hours}${minutes}${seconds}`
    
    // 创建物料采购单
    const purchaseRequest = {
      requestNo: requestNo,
      requestType: 1, // 1-BOM驱动
      title: `模具${mold.value.moldNo}物料采购`,
      expectedDate: new Date().toISOString().split('T')[0],
      remark: `由模具${mold.value.moldNo}的物料管理自动生成物料采购`
    }
    
    const requestResponse = await addPurchaseRequest(purchaseRequest)
    const requestId = requestResponse.data.id
    
    // 为每个需要采购的物料创建物料采购详情
    const detailPromises = needPurchaseItems.map(item => {
      return addPurchaseRequestDetail({
        requestId: requestId,
        bomId: item.id,
        materialId: item.materialId,
        materialName: item.materialName || item.material_name,
        specification: item.specification,
        unit: item.unit,
        quantity: item.shortageQuantity,
        moldId: mold.value.id,
        moldNo: mold.value.moldNo,
        partId: item.partId,
        partName: item.partName
      })
    })
    
    await Promise.all(detailPromises)

    // 刷新BOM列表
    await getRelatedData()

    await ElMessageBox.confirm(
      '物料采购生成成功，是否立即跳转到提交界面？',
      '系统提示',
      {
        confirmButtonText: '立即跳转',
        cancelButtonText: '暂不跳转',
        type: 'success',
        distinguishCancelAndClose: true,
        closeOnClickModal: false,
        closeOnPressEscape: false
      }
    )

    await router.push({
      path: '/purchase/request',
      query: {
        requestId: String(requestId),
        autoOpen: '1',
        t: String(Date.now())
      }
    })
  } catch (error) {
    if (error === 'cancel' || error === 'close') {
      ElMessage.success('物料采购生成成功')
      return
    }
    console.error('生成物料采购失败:', error)
    ElMessage.error('生成物料采购失败，请重试')
  }
}

function handlePartEdit(row) {
  partDrawerRef.value?.openEdit(row)
}

async function handlePartDrawerSuccess() {
  await getRelatedData()
}

async function handleAddBom(context = {}) {
  await loadMaterialOptions()
  bomForm.value = newBomForm()
  bomForm.value.moldId = mold.value?.id
  const partId = context?.partId ?? context?.part?.id
  if (partId !== undefined && partId !== null && partId !== '') {
    bomForm.value.partId = Number(partId)
  } else {
    bomForm.value.partId = undefined
  }
  bomDialogTitle.value = context?.isPublic
    ? '新增公共物料'
    : partId
      ? '新增零件物料'
      : '新增物料'
  bomDialogVisible.value = true
}

function handlePartDetail(row) {
  if (!row?.id) return
  router.push('/system/part-detail/index/' + row.id)
}

async function handlePartDelete(row) {
  ElMessageBox.confirm('是否确认删除该零件？', '系统提示', { type: 'warning' })
    .then(() => delPart(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getRelatedData()
    })
    .catch(() => {})
}

function handleBomDetail(row) {
  router.push({
    name: 'Bom',
    query: {
      moldId: String(mold.value?.id ?? ''),
      materialNo: row?.materialNo || row?.material_no || undefined,
      activeTab: 'detail',
      t: String(Date.now())
    }
  })
}

function handleSharedRequirementDetail(row) {
  if (!row) return
  router.push({
    name: 'Bom',
    query: {
      moldId: String(mold.value?.id ?? ''),
      materialNo: row?.sharedGroupCode || row?.boardPartCode || undefined,
      activeTab: 'sharedRequirement',
      t: String(Date.now())
    }
  })
}

function handleBomNextStep(row) {
  const state = resolveBomBusinessState(row)
  if (state === 'pendingPurchase') {
    handleBomDetail(row)
    return
  }
  if (state === 'purchasing') {
    router.push({
      name: 'Bom',
      query: {
        moldId: String(mold.value?.id ?? ''),
        materialNo: row?.materialNo || row?.material_no || undefined,
        activeTab: 'purchaseProgress',
        t: String(Date.now())
      }
    })
    return
  }
  if (state === 'pendingAllocation') {
    router.push({
      path: '/warehouse/inboundAllocation',
      query: {
        moldNo: mold.value?.moldNo ?? '',
        materialNo: row?.materialNo || row?.material_no || undefined,
        t: String(Date.now())
      }
    })
    return
  }
  handleBomDetail(row)
}

function purchaseStatusTag(status) {
  return (
    {
      待采购: 'danger',
      已请购: 'warning',
      已下单: 'warning',
      部分到货: 'primary',
      已满足: 'success',
      库存充足: 'success'
    }[status] || 'info'
  )
}

function matchesBomMaterialFilter(row = {}) {
  if (!bomMaterialFilter.value) {
    return true
  }
  const keyword = String(bomMaterialFilter.value).trim().toLowerCase()
  const materialNo = String(row.materialNo || '').toLowerCase()
  const materialName = String(row.materialName || '').toLowerCase()
  return materialNo.includes(keyword) || materialName.includes(keyword)
}

function applyRouteState(query = route.query) {
  const nextActiveTab = ['parts', 'bom', 'amount'].includes(query?.activeTab) ? query.activeTab : activeTab.value
  const nextBomViewMode = ['summary', 'detail', 'purchase'].includes(query?.bomViewMode)
    ? query.bomViewMode
    : bomViewMode.value
  const nextBomBusinessView = ['all', 'pendingPurchase', 'purchasing', 'pendingAllocation', 'satisfied'].includes(query?.bomBusinessView)
    ? query.bomBusinessView
    : bomBusinessView.value

  activeTab.value = nextActiveTab
  bomViewMode.value = nextBomViewMode
  bomBusinessView.value = nextBomBusinessView
  bomMaterialFilter.value = typeof query?.materialNo === 'string' ? query.materialNo : ''
}

function clearBomMaterialFilter() {
  bomMaterialFilter.value = ''
  const nextQuery = { ...route.query }
  delete nextQuery.materialNo
  router.replace({ path: route.path, query: nextQuery })
}

async function handleBomEdit(row) {
  await loadMaterialOptions()
  const detail = dataOf(await getBom(row.id))
  bomForm.value = {
    ...newBomForm(),
    ...detail,
    materialSourceMode: 'existing',
  }
  bomDialogTitle.value = '修改物料'
  bomDialogVisible.value = true
}

async function handleBomDelete(row) {
  ElMessageBox.confirm('是否确认删除该物料？', '系统提示', { type: 'warning' })
    .then(() => delBom(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getRelatedData()
    })
    .catch(() => {})
}

async function submitBomForm() {
  await bomFormRef.value?.validate()
  if (!validateBomPayload()) {
    return
  }
  bomSubmitting.value = true
  try {
    const payload = {
      ...bomForm.value,
      materialNo: bomForm.value.bomNo
    }
    if (bomForm.value.id) {
      await updateBom(payload)
      ElMessage.success('修改成功')
    } else {
      await addBom(payload)
      ElMessage.success('新增成功')
    }
    bomDialogVisible.value = false
    await getRelatedData()
  } finally {
    bomSubmitting.value = false
  }
}

function handleDesignChange() {
  router.push({
    path: '/designChange/apply',
    query: {
      moldId: mold.value?.id,
      moldNo: mold.value?.moldNo,
      moldName: mold.value?.moldName,
      changeType: 2,
    },
  })
}

function goBack() {
  router.back()
}

function moldStatusLabel(value) {
  return (
    {
      designing: '设计中',
      missing_program: '缺NC程序',
      machining: '加工中',
      assembling: '装配中',
      completed: '已完成',
    }[value] || value || '-'
  )
}

function moldStatusTag(value) {
  return (
    {
      designing: 'primary',
      missing_program: 'danger',
      machining: 'warning',
      assembling: 'info',
      completed: 'success',
    }[value] || 'info'
  )
}

function moldAssemblyStatusLabel(value) {
  return (
    {
      0: '未开始',
      1: '装配中',
      2: '装配完成',
      3: '装配异常',
    }[Number(value)] || '未设置'
  )
}

function moldAssemblyStatusTag(value) {
  return (
    {
      0: 'info',
      1: 'primary',
      2: 'success',
      3: 'danger',
    }[Number(value)] || 'info'
  )
}

function booleanStatusLabel(value) {
  return Number(value) === 1 ? '已完成' : '未完成'
}

function booleanStatusTag(value) {
  return Number(value) === 1 ? 'success' : 'info'
}

function amountTypeLabel(value) {
  return (
    {
      new_mold: '新模',
      modify_mold: '改模',
      repair_mold: '修模',
      other: '其他',
    }[value] || value || '-'
  )
}

function partStatusLabel(value) {
  return (
    {
      completed: '已完成',
      machining: '加工中',
      missing_program: '缺NC程序',
      pending: '待加工',
    }[value] || value || '-'
  )
}

function partStatusTag(value) {
  return (
    {
      completed: 'success',
      machining: 'warning',
      missing_program: 'danger',
      pending: 'info',
    }[value] || 'info'
  )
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

function formatDate(value) {
  if (!value) {
    return '-'
  }
  return parseTime(value, '{y}-{m}-{d}') || '-'
}

function formatDateTime(value) {
  if (!value) {
    return '-'
  }
  const formatted = parseTime(value)
  if (!formatted || formatted.includes('0-0-0')) {
    return '-'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime()) || date.getFullYear() <= 1970) {
    return '-'
  }
  return formatted
}

function formatCheckRecordTime(record) {
  return formatDateTime(
    record?.checkTime ??
      record?.check_time ??
      record?.createdAt ??
      record?.created_at
  )
}

onMounted(() => {
  applyRouteState(route.query)
  const restored = restoreDetailState(route.params.moldId)
  if (restored) {
    loading.value = false
  }
  getDetail({ background: restored })
})

onActivated(() => {
  applyRouteState(route.query)
})

onBeforeUnmount(() => {
  if (detailPersistTimer) {
    clearTimeout(detailPersistTimer)
    detailPersistTimer = null
  }
})

watch(
  () => route.params.moldId,
  async (moldId, previousMoldId) => {
    if (!moldId || moldId === previousMoldId) {
      return
    }
    applyRouteState(route.query)
    const restored = restoreDetailState(moldId)
    if (restored) {
      loading.value = false
    }
    await getDetail({ background: restored })
  }
)

watch(
  () => route.query,
  (query) => {
    applyRouteState(query)
    schedulePersistDetailState()
  },
  { immediate: true }
)

watch(
  materialTabValue,
  (value) => {
    schedulePersistDetailState()
    const targetMoldId = mold.value?.id || route.params.moldId
    if (!targetMoldId) {
      return
    }
    if (value === 'amount' && !amountLoading.value && !moldAmountList.value.length) {
      getAmountDetail(targetMoldId, detailRequestId)
      return
    }
    if (value === 'demand' && (!bomList.value.length || !sharedRequirementList.value.length)) {
      Promise.allSettled([
        !bomList.value.length ? loadBomListData(targetMoldId, detailRequestId) : Promise.resolve(),
        !sharedRequirementList.value.length ? loadSharedRequirementData(targetMoldId, detailRequestId) : Promise.resolve(),
      ])
    }
  }
)
</script>

<style scoped>
.app-container.mold-detail-page {
  --mold-detail-radius: 15px;
}

.page-header {
  margin-bottom: 20px;
}

.mold-detail-page :deep(.el-card),
.mold-detail-page :deep(.el-button),
.mold-detail-page :deep(.el-input__wrapper),
.mold-detail-page :deep(.el-textarea__inner),
.mold-detail-page :deep(.el-select__wrapper),
.mold-detail-page :deep(.el-input-number),
.mold-detail-page :deep(.el-input-number__decrease),
.mold-detail-page :deep(.el-input-number__increase) {
  border-radius: var(--mold-detail-radius);
}

:deep(.mold-detail-dialog .el-dialog) {
  border-radius: var(--mold-detail-radius, 15px);
}

:deep(.mold-detail-dialog .el-button),
:deep(.mold-detail-dialog .el-input__wrapper),
:deep(.mold-detail-dialog .el-textarea__inner),
:deep(.mold-detail-dialog .el-select__wrapper),
:deep(.mold-detail-dialog .el-input-number),
:deep(.mold-detail-dialog .el-input-number__decrease),
:deep(.mold-detail-dialog .el-input-number__increase) {
  border-radius: var(--mold-detail-radius, 15px);
}

.page-header :deep(.el-button) {
  border-radius: 0 !important;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.tabs-section {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.tabs-header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.tabs-header-bar__nav {
  display: flex;
  align-items: center;
  gap: 32px;
  min-width: 0;
}

.tabs-header-bar__tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  height: 40px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--el-text-color-primary);
  font-size: 14px;
  cursor: pointer;
}

.tabs-header-bar__tab::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: transparent;
  transition: background-color 0.2s ease;
}

.tabs-header-bar__tab.is-active {
  color: var(--el-color-primary);
}

.tabs-header-bar__tab.is-active::after {
  background: var(--el-color-primary);
}

.tabs-header-bar__actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 12px;
}

.tabs-add-amount,
.tabs-refresh,
.tabs-sync-requirement {
  height: 32px;
  margin: 0;
  padding: 0 4px;
}

.project-tabs {
  min-width: 0;
}

.project-tabs--content :deep(.el-tabs__header) {
  display: none;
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

@media (max-width: 768px) {
  .tabs-header-bar {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }

  .tabs-header-bar__nav {
    gap: 20px;
  }

  .tabs-header-bar__actions {
    justify-content: flex-start;
    width: 100%;
  }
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

.card-header-actions {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.shared-detail-panel {
  display: grid;
  gap: 14px;
  padding: 6px 8px;
}

.shared-detail-panel__block {
  display: grid;
  gap: 10px;
}

.shared-detail-panel__title {
  font-size: 14px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.readiness-group {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.readiness-item {
  padding: 14px;
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--mold-detail-radius);
  background: var(--el-fill-color-blank);
}

.readiness-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.readiness-title {
  font-size: 14px;
  font-weight: 600;
}

.readiness-meta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.readiness-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.mold-guide {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.mold-guide__headline {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.mold-guide__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.mold-guide__desc {
  line-height: 1.6;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.mold-guide__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 12px;
}

.mold-guide__item {
  padding: 10px 12px;
  border-radius: var(--mold-detail-radius);
  background: var(--el-fill-color-light);
}

.mold-guide__label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.mold-guide__value {
  display: block;
  color: var(--el-text-color-primary);
  font-weight: 500;
  line-height: 1.5;
}

.mold-guide__risk {
  padding: 12px 14px;
  border-radius: var(--mold-detail-radius);
  line-height: 1.6;
  font-size: 13px;
}

.mold-guide__risk.is-danger {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger-dark-2);
}

.mold-guide__risk.is-warning {
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning-dark-2);
}

.mold-guide__risk.is-success {
  background: var(--el-color-success-light-9);
  color: var(--el-color-success-dark-2);
}

.mold-guide__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.mb20 {
  margin-bottom: 20px;
}

.info-card {
  height: 100%;
}

.progress-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 240px;
  height: 100%;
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

.status-summary {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 20px;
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

.description-content {
  min-height: auto;
  padding: 0;
  white-space: pre-wrap;
  line-height: 1.7;
  background-color: transparent;
  color: var(--el-text-color-regular);
}

.inline-description {
  width: 100%;
  min-height: auto;
}

.el-descriptions :deep(.el-descriptions__label) {
  width: 120px !important;
}
</style>

