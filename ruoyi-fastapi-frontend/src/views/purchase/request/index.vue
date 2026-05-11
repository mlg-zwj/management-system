<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="主单编号" prop="requestNo">
        <el-input
          v-model="queryParams.requestNo"
          placeholder="请输入主单编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待审批" :value="0" />
          <el-option label="已审批" :value="1" />
          <el-option label="采购中" :value="2" />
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:request:add']">新增主单</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['purchase:request:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="deleteDisabled" @click="handleDelete()" v-hasPermi="['purchase:request:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Check" :disabled="single" @click="handleApprove()" v-hasPermi="['purchase:request:approve']">去采购审批</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Close" :disabled="single" @click="handleCancel()" v-hasPermi="['purchase:request:cancel']">取消</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Connection" :disabled="single" @click="handleOpenSplitWorkbench()" v-hasPermi="['purchase:workbench:list']">进入拆单分组</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Connection" :disabled="single" @click="handleAdvanceRequest()" v-hasPermi="['purchase:request:edit']">下一步推进</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="requestList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="主单编号" align="center" prop="requestNo" width="160" />
      <el-table-column label="主单标题" align="center" prop="title" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="关联模具" align="center" prop="moldNo" width="130" />
      <el-table-column label="物料种类" align="center" prop="materialCategorySummary" width="100">
        <template #default="scope">
          <span>{{ scope.row.materialCategorySummary || "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="决策状态" align="center" prop="decisionStatus" width="90">
        <template #default="scope">
          <el-tag :type="getDecisionStatusTag(scope.row.decisionStatus)" size="small">
            {{ scope.row.decisionStatusLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="最终供应商" align="center" prop="finalSupplierSummary" min-width="150" show-overflow-tooltip />
      <el-table-column label="预估金额" align="center" prop="totalAmount" width="90" />
      <el-table-column label="申请人" align="center" prop="applicantName" width="96" />
      <el-table-column label="期望到货日期" align="center" prop="expectedDate" width="110">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="currentStatusLabel" width="110">
        <template #default="scope">
          <el-tag :type="requestStatusTagType(scope.row)">
            {{ scope.row.currentStatusLabel || scope.row.currentStageLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="180">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="220" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="修改" placement="top" v-if="scope.row.status === PURCHASE_REQUEST_STATUS.PENDING">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:request:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="canDeleteRequest(scope.row)">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:request:remove']"></el-button>
          </el-tooltip>
          <el-tooltip content="去采购审批" placement="top" v-if="scope.row.status === PURCHASE_REQUEST_STATUS.PENDING">
            <el-button link type="success" icon="Check" @click="handleApprove(scope.row)" v-hasPermi="['purchase:request:approve']"></el-button>
          </el-tooltip>
          <el-tooltip content="取消" placement="top" v-if="scope.row.status === PURCHASE_REQUEST_STATUS.PENDING || scope.row.status === PURCHASE_REQUEST_STATUS.APPROVED">
            <el-button link type="info" icon="Close" @click="handleCancel(scope.row)" v-hasPermi="['purchase:request:cancel']"></el-button>
          </el-tooltip>
          <el-tooltip content="进入拆单分组" placement="top" v-if="scope.row.status === PURCHASE_REQUEST_STATUS.APPROVED || scope.row.status === PURCHASE_REQUEST_STATUS.PURCHASING">
            <el-button link type="warning" icon="Connection" @click="handleOpenSplitWorkbench(scope.row)" v-hasPermi="['purchase:workbench:list']"></el-button>
          </el-tooltip>
          <el-tooltip :content="getRequestNextActionLabel(scope.row)" placement="top" v-if="scope.row.status === PURCHASE_REQUEST_STATUS.PENDING || scope.row.status === PURCHASE_REQUEST_STATUS.APPROVED || scope.row.status === PURCHASE_REQUEST_STATUS.PURCHASING">
            <el-button link type="info" icon="Connection" @click="handleAdvanceRequest(scope.row)" v-hasPermi="['purchase:request:edit']"></el-button>
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />

    <el-dialog :title="title" v-model="open" width="1380px" append-to-body>
      <el-steps :active="currentStep" finish-status="success" simple class="mb20">
        <el-step v-for="step in currentStepTitles" :key="step" :title="step" />
      </el-steps>

      <div v-show="currentStep === 0">
        <el-form :model="moldQueryParams" ref="moldQueryRef" :inline="true" class="mb10">
          <el-form-item label="模具编号" prop="moldNo">
              <el-input v-model="moldQueryParams.moldNo" placeholder="请输入模具编号" clearable style="width: 150px" @keyup.enter="getMoldList" />
            </el-form-item>
          <el-form-item label="模具名称" prop="moldName">
            <el-input v-model="moldQueryParams.moldName" placeholder="请输入模具名称" clearable style="width: 150px" @keyup.enter="getMoldList" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" icon="Search" @click="getMoldList">搜索</el-button>
          </el-form-item>
        </el-form>
        <el-table v-loading="moldLoading" :data="moldList" highlight-current-row @current-change="handleMoldSelect" height="350px">
          <el-table-column label="选择" width="60" align="center">
            <template #default="scope">
              <el-radio :label="scope.row.id" v-model="selectedMoldId" :disabled="isReadOnly">&nbsp;</el-radio>
            </template>
          </el-table-column>
          <el-table-column label="模具编号" align="center" prop="moldNo" min-width="150" show-overflow-tooltip />
          <el-table-column label="模具名称" align="center" prop="moldName" min-width="220" show-overflow-tooltip />
          <el-table-column label="所属项目" align="center" prop="projectName" min-width="220" show-overflow-tooltip />
          <el-table-column label="交期" align="center" prop="deliveryDate" min-width="120">
            <template #default="scope">
              <span>{{ parseTime(scope.row.deliveryDate, '{y}-{m}-{d}') }}</span>
            </template>
          </el-table-column>
          <el-table-column label="物料齐套" align="center" prop="materialComplete" min-width="110">
            <template #default="scope">
              <el-tag :type="scope.row.materialComplete === 1 || scope.row.materialComplete === true ? 'success' : 'danger'" size="small">
                {{ scope.row.materialComplete === 1 || scope.row.materialComplete === true ? '已齐套' : '未齐套' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <pagination
          v-show="moldTotal > 0"
          :total="moldTotal"
          v-model:page="moldQueryParams.pageNum"
          v-model:limit="moldQueryParams.pageSize"
          @pagination="getMoldList"
          :page-sizes="[10, 20, 50]"
        />
      </div>

      <div v-show="currentStep === 1">
        <el-alert
          v-if="selectedMold"
          :title="'模具: ' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-table ref="demandTableRef" v-loading="demandLoading" :data="materialDemandRows" height="420px" @selection-change="handleBomSelectionChange">
          <el-table-column type="selection" width="55" align="center" :selectable="checkDemandSelectable" />
          <el-table-column label="需求类型" align="center" width="110">
            <template #default="scope">
              <span :class="['demand-type-badge', demandTypeBadgeClass(scope.row.demandTypeLabel)]">
                {{ scope.row.demandTypeLabel }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="物料种类" align="center" width="110">
            <template #default="scope">
              <span>{{ scope.row.materialCategoryLabel || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="零件编号" align="center" prop="partNo" min-width="100" show-overflow-tooltip />
          <el-table-column label="零件名称" align="center" prop="partName" min-width="130" show-overflow-tooltip />
          <el-table-column label="物料/材质" align="center" min-width="120" show-overflow-tooltip>
            <template #default="scope">
              <span>{{ scope.row.materialDisplay || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="规格/尺寸" align="center" min-width="140" show-overflow-tooltip>
            <template #default="scope">
              <span>{{ scope.row.sourceType === 'steel_requirement' ? scope.row.dimensionText : scope.row.specificationText }}</span>
            </template>
          </el-table-column>
          <el-table-column label="数量" align="center" width="70">
            <template #default="scope">
              <span>{{ scope.row.quantityText }}</span>
            </template>
          </el-table-column>
          <el-table-column label="单位" align="center" prop="unit" width="60" />
          <el-table-column label="库存" align="center" width="70">
            <template #default="scope">
              <span>{{ scope.row.stockQuantity ?? '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="缺口" align="center" width="70">
            <template #default="scope">
              <span>{{ scope.row.shortageQuantity ?? '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="采购状态" align="center" width="90">
            <template #default="scope">
              <el-tag :type="scope.row.sourceType === 'bom' ? purchaseDemandStatusTag(scope.row) : 'info'" size="small">
                {{ scope.row.purchaseStatus || '-' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <div class="mt10">
          <el-tag type="info">共 {{ materialDemandRows.length }} 条物料需求，已选择 {{ selectedDemandList.length }} 条</el-tag>
        </div>
      </div>

      <div v-show="currentStep === 2">
        <el-alert
          v-if="selectedMold"
          :title="'模具: ' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-form ref="requestRef" :model="form" :rules="rules" label-width="120px">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="申请标题" prop="title">
                <el-input v-model="form.title" placeholder="请输入申请标题" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="申请部门" prop="department">
                <el-input v-model="form.department" placeholder="请输入申请部门" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="期望到货日期" prop="expectedDate">
                <el-date-picker clearable v-model="form.expectedDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择" style="width: 100%" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="预估金额" prop="totalAmount">
                <el-input-number v-model="form.totalAmount" :precision="2" :min="0" style="width: 100%" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="备注" prop="remark">
            <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" :disabled="isReadOnly" />
          </el-form-item>
          <el-form-item label="采购明细">
            <el-table :data="selectedDemandList" size="small" max-height="260px">
              <el-table-column label="需求类型" align="center" width="110">
                <template #default="scope">
                  <span :class="['demand-type-badge', demandTypeBadgeClass(scope.row.demandTypeLabel)]">
                    {{ scope.row.demandTypeLabel }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="物料种类" align="center" width="120">
                <template #default="scope">
                  <span>{{ scope.row.materialCategoryLabel || "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column label="零件编号" align="center" prop="partNo" min-width="140" show-overflow-tooltip />
              <el-table-column label="零件名称" align="center" prop="partName" min-width="160" show-overflow-tooltip />
              <el-table-column label="物料/材质" align="center" min-width="150" show-overflow-tooltip>
                <template #default="scope">
                  <span>{{ scope.row.materialDisplay || "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column label="供应商/待确认" align="center" min-width="180">
                <template #default="scope">
                  <div v-if="isReadOnly" class="supplier-readonly">
                    <span>{{ scope.row.supplierName || "待确认" }}</span>
                    <el-tag v-if="Number(scope.row.supplierConfirmedFlag || 0) === 1" type="success" size="small">已确认</el-tag>
                    <el-tag v-else type="info" size="small">待确认</el-tag>
                  </div>
                  <el-select
                    v-else
                    v-model="scope.row.supplierId"
                    placeholder="可留空，后续再确认"
                    filterable
                    clearable
                    size="small"
                    style="width: 100%"
                    @change="(value) => handleRequestDetailSupplierChange(scope.row, value)"
                  >
                    <el-option
                      v-for="item in getMaterialSupplierOptions(scope.row)"
                      :key="item.supplierId"
                      :label="item.supplierName"
                      :value="item.supplierId"
                    />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="确认状态" align="center" width="110">
                <template #default="scope">
                  <el-tag v-if="Number(scope.row.supplierConfirmedFlag || 0) === 1" type="success" size="small">已确认</el-tag>
                  <el-tag v-else type="warning" size="small">待确认</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="规格/尺寸" align="center" min-width="160">
                <template #default="scope">
                  <span>{{ scope.row.sourceType === 'steel_requirement' ? scope.row.dimensionText : scope.row.specificationText }}</span>
                </template>
              </el-table-column>
              <el-table-column label="设变影响" align="center" width="100">
                <template #default="scope">
                  <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger" size="small">待复核</el-tag>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="采购数量" align="center" prop="purchaseQuantity" width="100">
                <template #default="scope">
                  <el-input-number
                    v-model="scope.row.purchaseQuantity"
                    :min="0"
                    :max="getPurchaseQuantityMax(scope.row)"
                    :precision="2"
                    size="small"
                    style="width: 90px"
                    :disabled="isReadOnly"
                  />
                </template>
              </el-table-column>
              <el-table-column label="单位" align="center" prop="unit" width="60" />
              <el-table-column label="供应商候选" align="center" width="180">
                <template #default="scope">
                  <div class="candidate-actions">
                    <el-button
                      v-if="getRequestDetailId(scope.row)"
                      link
                      type="info"
                      size="small"
                      @click="handleMatchDetail(scope.row)"
                      :disabled="isReadOnly"
                    >
                      匹配
                    </el-button>
                    <el-button
                      v-if="getRequestDetailId(scope.row)"
                      link
                      type="primary"
                      size="small"
                      @click="openCandidateDialog(scope.row)"
                    >
                      候选/确认
                    </el-button>
                    <span v-if="!getRequestDetailId(scope.row)" class="candidate-tip-inline">保存后可匹配</span>
                  </div>
                </template>
              </el-table-column>
            </el-table>
            <div class="request-detail-tip">
              供应商在第一阶段允许留空。系统如果存在默认供应商会自动带出，也可以在后续采购决策阶段再确认。
            </div>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button v-if="!isReadOnly && currentStep > 0" @click="prevStep">上一步</el-button>
          <el-button v-if="!isReadOnly && currentStep < finalStepIndex" type="primary" @click="nextStep" :disabled="!canNextStep">下一步</el-button>
          <el-button v-if="!isReadOnly && currentStep === finalStepIndex" type="primary" @click="submitForm" :loading="submitting">提 交</el-button>
          <el-button @click="cancel">{{ isReadOnly ? '关 闭' : '取 消' }}</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="供应商决策" v-model="decisionOpen" width="1280px" append-to-body>
      <el-alert
        v-if="decisionRequestRow"
        class="mb10"
        type="info"
        :closable="false"
        :title="buildDecisionDialogTitle()"
      />
      <div class="decision-toolbar">
        <el-button
          type="primary"
          icon="Connection"
          @click="handleDecisionMatchAll"
          :disabled="!canManageDecisionRequest"
        >
          批量匹配候选供应商
        </el-button>
        <el-tag type="info">
          共 {{ decisionDetailList.length }} 条明细，已确认 {{ decisionConfirmedCount }} 条
        </el-tag>
      </div>
      <el-table v-loading="decisionDialogLoading" :data="decisionDetailList" max-height="520">
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="180" show-overflow-tooltip />
        <el-table-column label="物料种类" align="center" width="120">
          <template #default="scope">
            <span>{{ scope.row.materialCategoryLabel || "-" }}</span>
          </template>
        </el-table-column>
        <el-table-column label="模具" align="center" prop="moldNo" width="130" show-overflow-tooltip />
        <el-table-column label="零件" align="center" prop="partName" min-width="160" show-overflow-tooltip />
        <el-table-column label="数量" align="center" width="90">
          <template #default="scope">
            <span>{{ scope.row.quantity ?? "-" }}</span>
          </template>
        </el-table-column>
        <el-table-column label="决策状态" align="center" width="110">
          <template #default="scope">
            <el-tag :type="getDetailDecisionStatusTag(scope.row)" size="small">
              {{ Number(scope.row.supplierConfirmedFlag || 0) === 1 ? "已确认" : "待确认" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最终供应商" align="center" min-width="180" show-overflow-tooltip>
          <template #default="scope">
            <span>{{ scope.row.supplierName || "待确认" }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="160" fixed="right">
          <template #default="scope">
            <div class="candidate-actions">
              <el-button
                link
                type="info"
                size="small"
                @click="handleMatchDetail(scope.row)"
                :disabled="!canManageDecisionRequest"
              >
                匹配
              </el-button>
              <el-button link type="primary" size="small" @click="openCandidateDialog(scope.row)">
                候选/确认
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!decisionDialogLoading && !decisionDetailList.length" description="当前申请还没有采购明细" />
    </el-dialog>

    <el-dialog title="供应商候选列表" v-model="candidateOpen" width="1100px" append-to-body>
      <el-alert
        v-if="currentCandidateRow"
        class="mb10"
        type="info"
        :closable="false"
        :title="buildCandidateDialogTitle()"
      />
      <el-table v-loading="candidateLoading" :data="candidateList" height="420">
        <el-table-column label="排名" align="center" prop="rankNo" width="80" />
        <el-table-column label="供应商" align="center" prop="partnerName" min-width="220" show-overflow-tooltip />
        <el-table-column label="匹配分" align="center" prop="matchScore" width="100" />
        <el-table-column label="排序分" align="center" prop="rankScore" width="100" />
        <el-table-column label="总分" align="center" prop="totalScore" width="100" />
        <el-table-column label="评分拆解" align="center" min-width="220">
          <template #default="scope">
            <div class="candidate-score-lines">
              <span>价格 {{ scope.row.priceScore }}</span>
              <span>交期 {{ scope.row.deliveryScore }}</span>
              <span>质量 {{ scope.row.qualityScore }}</span>
              <span>合作 {{ scope.row.cooperationScore }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="来源" align="center" prop="sourceType" width="140" show-overflow-tooltip />
        <el-table-column label="匹配原因" align="center" prop="matchReason" min-width="260" show-overflow-tooltip />
        <el-table-column label="状态" align="center" width="100">
          <template #default="scope">
            <el-tag v-if="Number(scope.row.isFinal || 0) === 1" type="success" size="small">最终供应商</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column v-if="canConfirmSupplierDecision" label="操作" align="center" width="120" fixed="right">
          <template #default="scope">
            <el-button
              v-if="Number(scope.row.isFinal || 0) !== 1"
              link
              type="primary"
              size="small"
              @click="handleConfirmCandidate(scope.row)"
            >
              确认
            </el-button>
            <span v-else class="candidate-final-tip">当前最终</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!candidateLoading && !candidateList.length" description="当前还没有候选供应商" />
      <div class="candidate-history">
        <div class="candidate-history-title">确认记录</div>
        <el-table v-loading="decisionLoading" :data="decisionList" size="small" height="220">
          <el-table-column label="时间" align="center" width="160">
            <template #default="scope">
              <span>{{ parseTime(scope.row.confirmedAt) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="供应商" align="center" prop="partnerName" min-width="180" show-overflow-tooltip />
          <el-table-column label="决策类型" align="center" width="120">
            <template #default="scope">
              <el-tag :type="scope.row.decisionType === 'confirm_top' ? 'success' : 'warning'" size="small">
                {{ scope.row.decisionTypeLabel }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="来源" align="center" prop="supplierSourceLabel" width="120" />
          <el-table-column label="说明" align="center" prop="decisionRemark" min-width="260" show-overflow-tooltip />
        </el-table>
      </div>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseRequest">
import {
  listPurchaseRequest,
  getPurchaseRequest,
  delPurchaseRequest,
  addPurchaseRequest,
  updatePurchaseRequest,
  listPurchaseRequestDetail,
  addPurchaseRequestDetail,
  delPurchaseRequestDetail,
  listMoldForPurchase,
  getMoldBomShortage,
  cancelPurchaseRequest,
  matchPurchaseRequestSuppliers,
  matchPurchaseRequestDetailSuppliers,
  listPurchaseRequestDetailSupplierCandidates,
  listPurchaseRequestDetailSupplierDecisions,
  confirmPurchaseRequestDetailSupplier
} from "@/api/purchase/request";
import { getMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import { listMaterialSupplierOptions } from "@/api/master/material";
import { listMaterialRequirementByMold } from "@/api/system/materialRequirement";
import { PURCHASE_REQUEST_STATUS, requestStageTagType } from "@/utils/purchaseFlow";
import { parseTime } from "@/utils/ruoyi";
import { mergeMaterialDemandRows } from "@/utils/materialDemand";
import { ref, reactive, toRefs, computed, getCurrentInstance, nextTick, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useRoute, useRouter } from 'vue-router';

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();
const PUBLIC_PART_KEY = "__public_part__";

const requestList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const selectedRequestRows = ref([]);
const single = ref(true);
const multiple = ref(true);
const deleteDisabled = ref(true);
const total = ref(0);
const title = ref("");
const currentStep = ref(0);
const submitting = ref(false);
const isEdit = ref(false);
const dialogMode = ref("edit");

const moldList = ref([]);
const moldLoading = ref(false);
const moldTotal = ref(0);
const selectedMoldId = ref(null);
const selectedMold = ref(null);
const partList = ref([]);
const partLoading = ref(false);
const demandTableRef = ref(null);

const allBomList = ref([]);
const bomLoading = ref(false);
const requirementList = ref([]);
const requirementLoading = ref(false);
const selectedDemandList = ref([]);
const originalRequestDetailIds = ref([]);
const materialSupplierOptionsMap = ref({});
const decisionOpen = ref(false);
const decisionDialogLoading = ref(false);
const decisionRequestRow = ref(null);
const decisionDetailList = ref([]);
const candidateOpen = ref(false);
const candidateLoading = ref(false);
const candidateList = ref([]);
const currentCandidateRow = ref(null);
const decisionLoading = ref(false);
const decisionList = ref([]);
const currentRequestStatus = ref(-1);
const requestRef = ref();
const moldQueryRef = ref();

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    requestNo: undefined,
    status: undefined,
    requestTypeList: '1,2,3'
  },
  moldQueryParams: {
    pageNum: 1,
    pageSize: 10,
    moldNo: undefined,
    moldName: undefined
  },
  rules: {
    title: [{ required: true, message: "申请标题不能为空", trigger: "blur" }],
    expectedDate: [{ required: true, message: "期望到货日期不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules, moldQueryParams } = toRefs(data);

function ensureArray(value) {
  return Array.isArray(value) ? value : [];
}

const isReadOnly = computed(() => dialogMode.value === "view");
const currentStepTitles = ["选择模具", "物料需求", "申请信息"];
const finalStepIndex = 2;
const partMap = computed(() => Object.fromEntries(
  partList.value.map(item => [
    String(item.id),
    {
      partNo: item.partNo ?? item.part_no,
      partName: item.partName ?? item.part_name,
    },
  ])
));
const materialDemandRows = computed(() => {
  const bomRows = ensureArray(allBomList.value).filter(row => shouldDisplayBomDemandRow(row));
  const requirementRows = ensureArray(requirementList.value).filter(row => shouldDisplayRequirementDemandRow(row));
  return mergeMaterialDemandRows({
    bomRows,
    requirementRows,
    options: {
      moldId: selectedMold.value?.id,
      moldNo: selectedMold.value?.moldNo,
      moldName: selectedMold.value?.moldName,
      partMap: partMap.value,
    },
  });
});
const demandLoading = computed(() => bomLoading.value || requirementLoading.value || partLoading.value);
const canConfirmSupplierDecision = computed(() => !!getRequestDetailId(currentCandidateRow.value) && [0, 1, 2].includes(currentRequestStatus.value));
const canManageDecisionRequest = computed(() => [0, 1, 2].includes(getRequestRowStatus(decisionRequestRow.value)));
const decisionConfirmedCount = computed(() => {
  return decisionDetailList.value.filter(item => Number(item.supplierConfirmedFlag || 0) === 1).length;
});

const canNextStep = computed(() => {
  if (currentStep.value === 0) {
    return selectedMoldId.value !== null;
  }
  if (currentStep.value === 1) {
    return ensureArray(selectedDemandList.value).length > 0;
  }
  return true;
});

function getList() {
  loading.value = true;
  listPurchaseRequest(queryParams.value).then(response => {
    requestList.value = (response.rows || []).map(item => normalizeRequestRow(item));
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function normalizeRequestRow(row = {}) {
  return {
    ...row,
    currentStageCode: row.currentStageCode ?? row.current_stage_code ?? "",
    currentStageLabel: row.currentStageLabel ?? row.current_stage_label ?? "",
    currentStatusLabel: row.currentStatusLabel ?? row.current_status_label ?? "",
  };
}

function requestStatusTagType(row = {}) {
  return requestStageTagType(row);
}

function getRequestTypeLabel(requestType) {
  const typeMap = {
    1: 'BOM驱动',
    2: '手动申请',
    3: '钢料需求'
  };
  return typeMap[Number(requestType)] || '未知类型';
}

function getRequestTypeTag(requestType) {
  const tagMap = {
    1: 'primary',
    2: 'info',
    3: 'success'
  };
  return tagMap[Number(requestType)] || 'info';
}

function resetDemandState() {
  requirementList.value = [];
  requirementLoading.value = false;
  selectedDemandList.value = [];
}

function getDecisionStatusTag(status) {
  const tagMap = {
    pending: 'warning',
    partial_confirmed: 'info',
    confirmed: 'success',
    cancelled: 'danger',
  };
  return tagMap[status] || 'info';
}

function getDetailDecisionStatusTag(row = {}) {
  return Number(row.supplierConfirmedFlag || 0) === 1 ? 'success' : 'warning';
}

async function getMoldList() {
  moldLoading.value = true;
  try {
    const response = await listMoldForPurchase(moldQueryParams.value);
    moldList.value = response.rows;
    moldTotal.value = response.total;
  } finally {
    moldLoading.value = false;
  }
}

function resolvePartKey(row = {}) {
  const partId = row.partId ?? row.part_id ?? row.id;
  return partId === undefined || partId === null || partId === "" ? PUBLIC_PART_KEY : String(partId);
}

function getBomRowId(row = {}) {
  return row.bomId ?? row.bom_id ?? row.id;
}

function getRequestDetailId(row = {}) {
  const detailId = row.requestDetailId ?? row.request_detail_id;
  const normalized = Number(detailId);
  return Number.isInteger(normalized) && normalized > 0 ? normalized : undefined;
}

function resetPartAndBomState() {
  partList.value = [];
  partLoading.value = false;
  allBomList.value = [];
}

function handleMoldSelect(row) {
  if (row) {
    const changed = String(selectedMoldId.value ?? "") !== String(row.id);
    selectedMoldId.value = row.id;
    selectedMold.value = row;
    if (changed) {
      resetPartAndBomState();
      resetDemandState();
    }
  }
}

function normalizeExpectedDate(value) {
  if (!value) {
    return undefined;
  }
  if (typeof value === "string") {
    return value.slice(0, 10);
  }
  return parseTime(value, "{y}-{m}-{d}") || undefined;
}

function normalizeRequestFormPayload(source = {}) {
  return {
    ...source,
    expectedDate: normalizeExpectedDate(source.expectedDate ?? source.expected_date)
  };
}

const PROCUREMENT_META_LABELS = {
  project_custom: "项目非标",
  mold: "模具",
  hardware_standard: "五金",
  steel_plate: "钢料",
  trial_material: "试模料",
  fixed_asset: "固定资产",
  auxiliary: "辅料",
  office_supply: "办公用品",
  service: "服务",
  misc: "杂项",
  packaging_material: "包装物料",
  outsource_supply: "委外供料",
};

function normalizeMaterialCategory(value, fallbackRequestType = 1, materialId = undefined) {
  const normalized = String(value || "").trim().toLowerCase();
  if (PROCUREMENT_META_LABELS[normalized]) {
    return normalized;
  }
  if (normalized.includes("模具")) {
    return "mold";
  }
  if (normalized.includes("试模")) {
    return "trial_material";
  }
  if (normalized.includes("固定资产")) {
    return "fixed_asset";
  }
  if (normalized.includes("办公用品")) {
    return "office_supply";
  }
  if (normalized.includes("服务")) {
    return "service";
  }
  if (normalized.includes("杂项")) {
    return "misc";
  }
  if (normalized.includes("包装物料") || normalized.includes("包装")) {
    return "packaging_material";
  }
  if (normalized.includes("生产相关")) {
    return "auxiliary";
  }
  if (normalized.includes("五金件")) {
    return "hardware_standard";
  }
  if (fallbackRequestType === 3) {
    return "steel_plate";
  }
  if (!materialId) {
    return "project_custom";
  }
  if (normalized.includes("辅") || normalized.includes("aux")) {
    return "auxiliary";
  }
  if (
    normalized.includes("钢") ||
    normalized.includes("板") ||
    normalized.includes("steel") ||
    normalized.includes("plate") ||
    normalized.includes("模架")
  ) {
    return "steel_plate";
  }
  if (normalized.includes("委外") || normalized.includes("outsource") || normalized.includes("直送")) {
    return "outsource_supply";
  }
  if (normalized.includes("项目") || normalized.includes("非标") || normalized.includes("custom") || normalized.includes("project")) {
    return "project_custom";
  }
  return "hardware_standard";
}

function normalizeProcurementStrategy(value, materialCategory) {
  const normalized = String(value || "").trim().toLowerCase();
  if (PROCUREMENT_META_LABELS[normalized]) {
    return normalized;
  }
  return normalizeMaterialCategory(materialCategory);
}

function resolveProcurementMeta(source = {}, fallbackRequestType = 1) {
  const materialId = source.materialId ?? source.material_id;
  const materialCategory = normalizeMaterialCategory(
    source.materialCategory ?? source.material_category ?? source.category,
    fallbackRequestType,
    materialId
  );
  const procurementStrategy = normalizeProcurementStrategy(
    source.procurementStrategy ?? source.procurement_strategy,
    materialCategory
  );
  return {
    materialCategory,
    procurementStrategy,
    materialCategoryLabel: PROCUREMENT_META_LABELS[materialCategory] || materialCategory || "-",
    procurementStrategyLabel: PROCUREMENT_META_LABELS[procurementStrategy] || procurementStrategy || "-",
  };
}

function formatRequirementDimension(row = {}) {
  const values = [row.length, row.width, row.height].filter(item => item !== undefined && item !== null && item !== "");
  return values.length ? values.join(" × ") : "-";
}

function getRequirementScopeLabel(row = {}) {
  return row.scopeType === "shared_group" ? "共料板" : "独占料";
}

function demandTypeBadgeClass(label) {
  const text = String(label || "").trim();
  if (text === "共料板") {
    return "is-shared";
  }
  if (text === "独占料" || text === "独料板") {
    return "is-exclusive";
  }
  return "is-standard";
}

function getRequirementPartNo(row = {}) {
  const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : [];
  if (linkedParts.length) {
    return linkedParts
      .map(item => item.partNo || item.sourcePartCode)
      .filter(Boolean)
      .join("、") || row.boardPartCode || "-";
  }
  return row.partNo || row.part_no || row.boardPartCode || "-";
}

function getRequirementPartName(row = {}) {
  const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : [];
  if (linkedParts.length) {
    return linkedParts
      .map(item => item.partName || item.sourcePartName)
      .filter(Boolean)
      .join("、") || row.boardPartName || "-";
  }
  return row.partName || row.part_name || row.boardPartName || "-";
}

function getRequirementQuantity(row = {}) {
  const quantity = row.quantity ?? row.requiredQuantity ?? row.required_quantity;
  return quantity === undefined || quantity === null || quantity === "" ? 1 : quantity;
}

function normalizeRequirementRow(row = {}) {
  const procurementMeta = resolveProcurementMeta(row, 3);
  return {
    ...row,
    ...procurementMeta,
    displayTypeLabel: getRequirementScopeLabel(row),
    partNoText: getRequirementPartNo(row),
    partNameText: getRequirementPartName(row),
    displayQuantity: getRequirementQuantity(row),
    dimensionText: formatRequirementDimension(row),
  };
}

function resolveDemandDefaultPurchaseQuantity(row = {}) {
  if (row.sourceType === "bom") {
    return getPendingPurchaseQuantity(row);
  }
  return Number(row.quantity || 0);
}

function mergeDemandRowWithSelected(row = {}, selectedMap = new Map()) {
  const current = selectedMap.get(row.rowKey) || {};
  return {
    ...row,
    requestDetailId: current.requestDetailId ?? row.requestDetailId ?? row.request_detail_id,
    supplierId: current.supplierId ?? row.supplierId,
    supplierName: current.supplierName ?? row.supplierName,
    supplierSource: current.supplierSource ?? row.supplierSource,
    supplierConfirmedFlag: Number(current.supplierConfirmedFlag ?? row.supplierConfirmedFlag ?? 0),
    purchaseQuantity: current.purchaseQuantity ?? resolveDemandDefaultPurchaseQuantity(row),
  };
}

function normalizeDecisionDetail(source = {}, fallbackRequestType = 1) {
  const procurementMeta = resolveProcurementMeta(source, fallbackRequestType);
  return {
    ...source,
    ...procurementMeta,
    id: source.id,
    requestDetailId: source.requestDetailId ?? source.request_detail_id ?? source.id,
    requestId: source.requestId ?? source.request_id,
    materialName: source.materialName || source.material_name || "-",
    moldNo: source.moldNo ?? source.mold_no,
    partName: source.partName ?? source.part_name,
    quantity: source.quantity,
    supplierId: source.supplierId ?? source.supplier_id,
    supplierName: source.supplierName ?? source.supplier_name,
    supplierConfirmedFlag: Number(source.supplierConfirmedFlag ?? source.supplier_confirmed_flag ?? 0),
  };
}

function buildDecisionDialogTitle() {
  if (!decisionRequestRow.value) {
    return "供应商决策";
  }
  const requestNo = decisionRequestRow.value.requestNo || "-";
  const decisionLabel = decisionRequestRow.value.decisionStatusLabel || "待决策";
  const finalSupplier = decisionRequestRow.value.finalSupplierSummary || "待确认";
  return `申请单号：${requestNo}，当前决策：${decisionLabel}，最终供应商：${finalSupplier}`;
}

function refreshDecisionRequestSummary() {
  if (!decisionRequestRow.value) {
    return;
  }
  const confirmedRows = decisionDetailList.value.filter(item => Number(item.supplierConfirmedFlag || 0) === 1);
  let decisionStatus = "pending";
  if (getRequestRowStatus(decisionRequestRow.value) === 4) {
    decisionStatus = "cancelled";
  } else if (decisionDetailList.value.length && confirmedRows.length === decisionDetailList.value.length) {
    decisionStatus = "confirmed";
  } else if (confirmedRows.length > 0) {
    decisionStatus = "partial_confirmed";
  }
  const decisionLabelMap = {
    pending: "待决策",
    partial_confirmed: "部分确认",
    confirmed: "已确认",
    cancelled: "已取消",
  };
  const supplierNames = [...new Set(confirmedRows.map(item => item.supplierName).filter(Boolean))];
  decisionRequestRow.value.decisionStatus = decisionStatus;
  decisionRequestRow.value.decisionStatusLabel = decisionLabelMap[decisionStatus] || decisionStatus;
  decisionRequestRow.value.finalSupplierSummary = supplierNames.length ? supplierNames.join("、") : "待确认";
}

function mergeBomRowWithSelected(row, selectedMap) {
  const existing = selectedMap.get(getBomRowId(row)) || {};
  const pendingPurchaseQuantity = getPendingPurchaseQuantity(row);
  const procurementMeta = resolveProcurementMeta(
    {
      ...row,
      ...existing,
      materialCategory: existing.materialCategory ?? existing.material_category ?? row.materialCategory ?? row.material_category ?? row.category,
      procurementStrategy: existing.procurementStrategy ?? existing.procurement_strategy ?? row.procurementStrategy ?? row.procurement_strategy,
    },
    1
  );
  return {
    ...existing,
    ...row,
    bomId: getBomRowId(row) ?? existing.bomId,
    materialId: row.materialId ?? row.material_id ?? existing.materialId ?? existing.material_id,
    materialNo: row.materialNo ?? row.material_no ?? existing.materialNo ?? existing.material_no,
    materialName: row.materialName || row.material_name || existing.materialName || existing.material_name,
    material_name: row.material_name || row.materialName || existing.material_name || existing.materialName,
    specification: row.specification || existing.specification,
    unit: row.unit || existing.unit,
    partId: row.partId ?? row.part_id ?? existing.partId ?? existing.part_id,
    partName: row.partName || row.part_name || existing.partName || existing.part_name,
    materialCategory: procurementMeta.materialCategory,
    procurementStrategy: procurementMeta.procurementStrategy,
    materialCategoryLabel: procurementMeta.materialCategoryLabel,
    procurementStrategyLabel: procurementMeta.procurementStrategyLabel,
    supplierId: existing.supplierId ?? existing.supplier_id ?? row.supplierId ?? row.supplier_id,
    supplierName: existing.supplierName || existing.supplier_name || row.supplierName || row.supplier_name,
    supplierSource: existing.supplierSource ?? existing.supplier_source ?? row.supplierSource ?? row.supplier_source,
    supplierConfirmedFlag: Number(existing.supplierConfirmedFlag ?? existing.supplier_confirmed_flag ?? row.supplierConfirmedFlag ?? row.supplier_confirmed_flag ?? 0),
    pendingPurchaseQuantity: pendingPurchaseQuantity,
    purchaseQuantity: existing.purchaseQuantity ?? row.purchaseQuantity ?? pendingPurchaseQuantity
  };
}

function normalizeMaterialSupplierOption(source = {}) {
  return {
    supplierId: source.supplierId ?? source.supplier_id,
    supplierName: source.supplierName ?? source.supplier_name,
    isDefault: Number(source.isDefault ?? source.is_default ?? 0),
    priority: source.priority ?? 100,
    unitPrice: source.unitPrice ?? source.unit_price,
    leadDays: source.leadDays ?? source.lead_days,
    minOrderQty: source.minOrderQty ?? source.min_order_qty,
  };
}

function getMaterialId(row = {}) {
  return row.materialId ?? row.material_id;
}

function getMaterialSupplierOptions(row = {}) {
  const materialId = getMaterialId(row);
  if (!materialId) {
    return [];
  }
  return materialSupplierOptionsMap.value[String(materialId)] || [];
}

function pickAutoSupplier(options = []) {
  const activeOptions = options.filter(item => item.supplierId);
  const defaultOption = activeOptions.find(item => Number(item.isDefault || 0) === 1);
  if (defaultOption) {
    return defaultOption;
  }
  return activeOptions.length === 1 ? activeOptions[0] : undefined;
}

function fillRowSupplierIfNeeded(row) {
  if (row.supplierId) {
    const existing = getMaterialSupplierOptions(row).find(item => String(item.supplierId) === String(row.supplierId));
    if (existing && !row.supplierName) {
      row.supplierName = existing.supplierName;
    }
    return;
  }
  const picked = pickAutoSupplier(getMaterialSupplierOptions(row));
  if (picked) {
    row.supplierId = picked.supplierId;
    row.supplierName = picked.supplierName;
  }
}

async function loadSupplierOptionsForRows(rows) {
  const materialIds = [...new Set(rows.map(item => getMaterialId(item)).filter(Boolean).map(item => String(item)))];
  const missingIds = materialIds.filter(item => !materialSupplierOptionsMap.value[item]);
  if (missingIds.length) {
    const loadedPairs = await Promise.all(
      missingIds.map(async (materialId) => {
        const response = await listMaterialSupplierOptions(materialId);
        return [materialId, (response.data || []).map(item => normalizeMaterialSupplierOption(item))];
      })
    );
    materialSupplierOptionsMap.value = {
      ...materialSupplierOptionsMap.value,
      ...Object.fromEntries(loadedPairs),
    };
  }
  rows.forEach(fillRowSupplierIfNeeded);
}

function handleRequestDetailSupplierChange(row, value) {
  const picked = getMaterialSupplierOptions(row).find(item => String(item.supplierId) === String(value));
  row.supplierName = picked?.supplierName;
  row.supplierConfirmedFlag = 0;
  row.supplierSource = value ? "manual_assign" : undefined;
}

function buildPartOptions(partRows = [], bomRows = []) {
  const options = partRows.map(item => ({
    ...item,
    id: item.id,
    partNo: item.partNo ?? item.part_no,
    partName: item.partName ?? item.part_name,
    drawingNo: item.drawingNo ?? item.drawing_no,
  }));
  const hasPublicMaterial = bomRows.some(item => resolvePartKey(item) === PUBLIC_PART_KEY);
  if (hasPublicMaterial) {
    options.unshift({
      id: PUBLIC_PART_KEY,
      partNo: "公共物料",
      partName: "模具公共物料",
      category: "模具公共",
      isVirtual: true,
    });
  }
  return options;
}

async function restoreDemandSelection() {
  await nextTick();
  demandTableRef.value?.clearSelection?.();
  const selectedIds = new Set(ensureArray(selectedDemandList.value).map(item => item.rowKey));
  materialDemandRows.value.forEach(row => {
    if (selectedIds.has(row.rowKey)) {
      demandTableRef.value?.toggleRowSelection(row, true);
    }
  });
}

async function loadPartList() {
  if (!selectedMoldId.value) {
    partList.value = [];
    return;
  }
  partLoading.value = true;
  try {
    const response = await listPart({
      moldId: selectedMoldId.value,
      pageNum: 1,
      pageSize: 1000,
    });
    partList.value = buildPartOptions(response.rows || [], allBomList.value);
  } finally {
    partLoading.value = false;
  }
}

async function loadBomData() {
  if (!selectedMoldId.value) return;
  bomLoading.value = true;
  try {
    const response = await getMoldBomShortage(selectedMoldId.value);
    allBomList.value = response.data || [];
  } finally {
    bomLoading.value = false;
  }
}

async function loadRequirementList() {
  if (!selectedMoldId.value) {
    requirementList.value = [];
    return;
  }
  requirementLoading.value = true;
  try {
    const response = await listMaterialRequirementByMold(selectedMoldId.value);
    requirementList.value = (response?.data || []).map(item => normalizeRequirementRow(item));
  } finally {
    requirementLoading.value = false;
  }
}

function toQuantity(value) {
  const num = Number(value ?? 0);
  return Number.isFinite(num) ? num : 0;
}

function getPendingPurchaseQuantity(row = {}) {
  const backendValue = row.pendingPurchaseQuantity ?? row.pending_purchase_quantity;
  if (backendValue !== undefined && backendValue !== null) {
    return Math.max(0, toQuantity(backendValue));
  }
  const shortageQuantity = toQuantity(row.shortageQuantity ?? row.shortage_quantity);
  const requestedQuantity = toQuantity(row.requestedQuantity ?? row.requested_quantity);
  const orderedQuantity = toQuantity(row.orderedQuantity ?? row.ordered_quantity);
  const inboundQuantity = toQuantity(row.inboundQuantity ?? row.inbound_quantity);
  const openPurchaseQuantity = Math.max(0, Math.max(requestedQuantity, orderedQuantity) - inboundQuantity);
  return Math.max(0, shortageQuantity - openPurchaseQuantity);
}

function shouldDisplayBomDemandRow(row = {}) {
  if (isEdit.value || isReadOnly.value) {
    return true;
  }
  return getPendingPurchaseQuantity(row) > 0;
}

function shouldDisplayRequirementDemandRow(row = {}) {
  if (isEdit.value || isReadOnly.value) {
    return true;
  }
  const backendValue = row.pendingPurchaseQuantity ?? row.pending_purchase_quantity;
  if (backendValue !== undefined && backendValue !== null) {
    return toQuantity(backendValue) > 0;
  }
  const shortageValue = row.shortageQuantity ?? row.shortage_quantity;
  if (shortageValue !== undefined && shortageValue !== null) {
    return toQuantity(shortageValue) > 0;
  }
  return true;
}

function getPurchaseQuantityMax(row = {}) {
  if (isEdit.value || isReadOnly.value) {
    return undefined;
  }
  if (row.sourceType === "bom" || row.sourceType === "steel_requirement") {
    return getPendingPurchaseQuantity(row);
  }
  return undefined;
}

function resolvePurchaseDemandStatus(row = {}) {
  const shortageQuantity = Number(row.shortageQuantity ?? row.shortage_quantity ?? 0);
  if (shortageQuantity <= 0) {
    return "库存充足";
  }
  const purchaseStatus = row.purchaseStatus ?? row.purchase_status;
  if (purchaseStatus) {
    return purchaseStatus;
  }
  return Number(row.isPurchased ?? row.is_purchased ?? 0) === 1 ? "已请购" : "待采购";
}

function purchaseDemandStatusTag(row = {}) {
  const status = resolvePurchaseDemandStatus(row);
  const tagMap = {
    库存充足: "success",
    已满足: "success",
    部分到货: "warning",
    已下单: "primary",
    已请购: "warning",
    待采购: "danger"
  };
  return tagMap[status] || "info";
}

async function handleBomSelectionChange(selection) {
  const selectedMap = new Map(ensureArray(selectedDemandList.value).map((item) => [item.rowKey, item]));
  selectedDemandList.value = ensureArray(selection).map((item) => mergeDemandRowWithSelected(item, selectedMap));
  await loadSupplierOptionsForRows(selectedDemandList.value);
}

function checkDemandSelectable(row = {}) {
  if (isReadOnly.value) {
    return false;
  }
  if (isEdit.value) {
    return true;
  }
  if (row.sourceType === "bom" || row.sourceType === "steel_requirement") {
    return getPendingPurchaseQuantity(row) > 0;
  }
  return true;
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  queryParams.value.requestTypeList = "1,2,3";
  handleQuery();
}

function handleSelectionChange(selection) {
  selectedRequestRows.value = selection;
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
  deleteDisabled.value = !selection.length || selection.some(item => !canDeleteRequest(item));
}

function canDeleteRequest(row) {
  return [0, 4].includes(Number(row?.status ?? -1));
}

function findSelectedRequestRow(row, requestId) {
  if (row) {
    return row;
  }
  if (selectedRequestRows.value.length === 1) {
    return selectedRequestRows.value[0];
  }
  if (requestId === undefined || requestId === null) {
    return undefined;
  }
  return requestList.value.find(item => String(item.id) === String(requestId));
}

function getRequestRowStatus(row) {
  return Number(row?.status ?? -1);
}

function getSelectedRequestRows(row) {
  if (row) {
    return [row];
  }
  return selectedRequestRows.value.slice();
}

async function loadDecisionDetails(requestId, requestType = 1) {
  decisionDialogLoading.value = true;
  try {
    const detailResponse = await listPurchaseRequestDetail({
      requestId,
      pageNum: 1,
      pageSize: 1000
    });
    decisionDetailList.value = (detailResponse.rows || []).map(item => normalizeDecisionDetail(item, requestType));
    refreshDecisionRequestSummary();
  } finally {
    decisionDialogLoading.value = false;
  }
}

async function openDecisionDialog(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条采购申请");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到对应的采购申请");
    return;
  }
  decisionRequestRow.value = selectedRow;
  decisionOpen.value = true;
  currentRequestStatus.value = getRequestRowStatus(selectedRow);
  await loadDecisionDetails(requestId, Number(selectedRow.requestType || 1));
}

async function handleOpenDecision(row) {
  await openDecisionDialog(row);
}

async function handleAdvanceRequest(row) {
  const selectedRows = getSelectedRequestRows(row);
  if (!selectedRows.length) {
    ElMessage.warning("请至少选择一条物料采购");
    return;
  }
  if (selectedRows.length !== 1) {
    ElMessage.warning("一次只能推进一条采购申请，请只选择一条记录");
    return;
  }
  const currentRow = selectedRows[0];
  if (![0, 1, 2].includes(getRequestRowStatus(currentRow))) {
    ElMessage.warning("当前状态不支持继续推进");
    return;
  }
  if (canAdvanceRequestToSplit(currentRow)) {
    await handleOpenSplitWorkbench(currentRow);
    return;
  }
  await handleOpenDecision(currentRow);
}

async function handleDecisionMatchAll() {
  if (!decisionRequestRow.value?.id) {
    return;
  }
  await handleMatchRequest(decisionRequestRow.value);
  await loadDecisionDetails(decisionRequestRow.value.id, Number(decisionRequestRow.value.requestType || 1));
  getList();
}

function normalizeCandidate(source = {}) {
  const rawSourceType = source.sourceType ?? source.source_type;
  const sourceTypeLabelMap = {
    existing_detail: "明细已选",
    material_supplier: "物料供应商",
    match_rule: "匹配规则",
    manual_assign: "人工指定",
    supplier_master: "供应商主数据",
  };
  return {
    id: source.id,
    requestDetailId: source.requestDetailId ?? source.request_detail_id,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    matchScore: Number(source.matchScore ?? source.match_score ?? 0),
    priceScore: Number(source.priceScore ?? source.price_score ?? 0),
    deliveryScore: Number(source.deliveryScore ?? source.delivery_score ?? 0),
    qualityScore: Number(source.qualityScore ?? source.quality_score ?? 0),
    cooperationScore: Number(source.cooperationScore ?? source.cooperation_score ?? 0),
    manualAdjustScore: Number(source.manualAdjustScore ?? source.manual_adjust_score ?? 0),
    rankScore: Number(source.rankScore ?? source.rank_score ?? 0),
    totalScore: Number(source.totalScore ?? source.total_score ?? 0),
    matchReason: source.matchReason ?? source.match_reason,
    sourceType: sourceTypeLabelMap[rawSourceType] || rawSourceType,
    rankNo: source.rankNo ?? source.rank_no,
    isFinal: Number(source.isFinal ?? source.is_final ?? 0),
  };
}

function normalizeDecision(source = {}) {
  const decisionType = source.decisionType ?? source.decision_type;
  const supplierSource = source.supplierSource ?? source.supplier_source;
  const decisionTypeLabelMap = {
    confirm_top: "确认首选",
    manual_override: "人工改选",
  };
  const supplierSourceLabelMap = {
    default_material: "默认供应商",
    rule_match: "规则命中",
    ranking_first: "排名第一",
    manual_assign: "人工指定",
  };
  return {
    id: source.id,
    partnerName: source.partnerName ?? source.partner_name,
    decisionType,
    decisionTypeLabel: decisionTypeLabelMap[decisionType] || decisionType || "-",
    supplierSource,
    supplierSourceLabel: supplierSourceLabelMap[supplierSource] || supplierSource || "-",
    decisionRemark: source.decisionRemark ?? source.decision_remark,
    confirmedAt: source.confirmedAt ?? source.confirmed_at,
  };
}

function buildCandidateDialogTitle() {
  if (!currentCandidateRow.value) {
    return "供应商候选列表";
  }
  const supplierText = currentCandidateRow.value.supplierName || "待确认";
  const confirmText = Number(currentCandidateRow.value.supplierConfirmedFlag || 0) === 1 ? "已确认最终供应商" : "尚未确认最终供应商";
  return `${currentCandidateRow.value.materialName || currentCandidateRow.value.material_name || "当前明细"}，当前供应商：${supplierText}，${confirmText}`;
}

async function loadCandidateDialogData(row) {
  const detailId = getRequestDetailId(row);
  if (!detailId) {
    throw new Error("请先保存采购明细，再查看候选供应商");
  }
  currentCandidateRow.value = row;
  candidateLoading.value = true;
  decisionLoading.value = true;
  try {
    const [candidateResponse, decisionResponse] = await Promise.all([
      listPurchaseRequestDetailSupplierCandidates(detailId),
      listPurchaseRequestDetailSupplierDecisions(detailId),
    ]);
    candidateList.value = (candidateResponse.data || candidateResponse.rows || []).map(item => normalizeCandidate(item));
    decisionList.value = (decisionResponse.data || decisionResponse.rows || []).map(item => normalizeDecision(item));
  } finally {
    candidateLoading.value = false;
    decisionLoading.value = false;
  }
}

async function openCandidateDialog(row) {
  if (!getRequestDetailId(row)) {
    ElMessage.warning("请先保存采购明细，再查看候选供应商");
    return;
  }
  candidateOpen.value = true;
  await loadCandidateDialogData(row);
}

async function handleMatchDetail(row) {
  const detailId = getRequestDetailId(row);
  if (!detailId) {
    ElMessage.warning("请先保存采购明细，再匹配供应商");
    return;
  }
  await matchPurchaseRequestDetailSuppliers(detailId);
  ElMessage.success("该明细的供应商候选已更新");
  if (decisionOpen.value && decisionRequestRow.value?.id) {
    await loadDecisionDetails(decisionRequestRow.value.id, Number(decisionRequestRow.value.requestType || 1));
  }
  getList();
  await openCandidateDialog(row);
}

async function handleConfirmCandidate(candidate) {
  const detailId = getRequestDetailId(currentCandidateRow.value);
  if (!detailId) {
    return;
  }
  const needReason = Number(candidate.rankNo || 0) > 1;
  let decisionRemark = "";
  try {
    const promptResult = await ElMessageBox.prompt(
      needReason ? "当前不是排名第一的供应商，请填写改选原因" : "可填写确认说明，直接确定也可以留空",
      "确认最终供应商",
      {
        confirmButtonText: "确认",
        cancelButtonText: "取消",
        inputType: "textarea",
        inputPlaceholder: "请输入确认说明",
        inputValue: "",
        inputValidator: (value) => {
          if (needReason && !String(value || "").trim()) {
            return "改选非首选供应商时必须填写原因";
          }
          return true;
        },
      }
    );
    decisionRemark = String(promptResult.value || "").trim();
  } catch {
    return;
  }
  const response = await confirmPurchaseRequestDetailSupplier(detailId, {
    partnerId: candidate.partnerId,
    decisionRemark,
  });
  const result = response.data || {};
  currentCandidateRow.value.supplierId = candidate.partnerId;
  currentCandidateRow.value.supplierName = candidate.partnerName;
  currentCandidateRow.value.supplierConfirmedFlag = Number(result.supplierConfirmedFlag ?? result.supplier_confirmed_flag ?? 1);
  currentCandidateRow.value.supplierSource = result.supplierSource ?? result.supplier_source;
  ElMessage.success("最终供应商已确认");
  if (decisionOpen.value && decisionRequestRow.value?.id) {
    await loadDecisionDetails(decisionRequestRow.value.id, Number(decisionRequestRow.value.requestType || 1));
  }
  getList();
  await loadCandidateDialogData(currentCandidateRow.value);
}

async function handleMatchRequest(row) {
  const selectedRows = getSelectedRequestRows(row);
  if (!selectedRows.length) {
    ElMessage.warning("请至少选择一条采购申请");
    return;
  }
  const normalizedRows = selectedRows.filter(item => [0, 1, 2].includes(getRequestRowStatus(item)));
  if (!normalizedRows.length) {
    ElMessage.warning("只有待审批、已审批或采购中的申请可执行供应商匹配");
    return;
  }
  const requestIds = normalizedRows
    .map(item => Number(item.id))
    .filter(item => Number.isInteger(item) && item > 0);
  let totalCandidateCount = 0;
  for (const requestId of requestIds) {
    const response = await matchPurchaseRequestSuppliers(requestId);
    const payload = response.data || {};
    totalCandidateCount += Number(payload.totalCandidateCount ?? payload.total_candidate_count ?? 0);
  }
  ElMessage.success(`供应商匹配完成，共更新 ${totalCandidateCount} 条候选记录`);
  getList();
}

async function ensureSelectedMold(moldId) {
  if (!moldId) {
    return;
  }
  const matched = moldList.value.find(item => String(item.id) === String(moldId));
  if (matched) {
    handleMoldSelect(matched);
    return;
  }
  const response = await getMold(moldId);
  const mold = response?.data || response || {};
  handleMoldSelect(mold);
}

async function loadMoldDemandData() {
  if (!selectedMoldId.value) {
    return;
  }
  await Promise.all([loadBomData(), loadPartList(), loadRequirementList()]);
  await restoreDemandSelection();
}

async function openCreateDialog(options = {}) {
  reset();
  open.value = true;
  title.value = "新建物料采购";
  await getMoldList();
  if (options.moldId) {
    await ensureSelectedMold(options.moldId);
    await loadMoldDemandData();
    currentStep.value = 1;
  }
}

function handleAdd() {
  openCreateDialog();
}

async function loadRequestDetails(requestId) {
  const detailResponse = await listPurchaseRequestDetail({
    requestId,
    pageNum: 1,
    pageSize: 1000
  });
  const details = detailResponse.rows || [];
  originalRequestDetailIds.value = details.map(item => item.id).filter(item => item !== undefined && item !== null);
  selectedDemandList.value = ensureArray(details).map((item) => {
    const isSteelRequirement = item.materialRequirementId ?? item.material_requirement_id;
    const procurementMeta = resolveProcurementMeta(item, isSteelRequirement ? 3 : 1);
    return {
      ...item,
      requestDetailId: item.id,
      ...procurementMeta,
      sourceType: isSteelRequirement ? "steel_requirement" : "bom",
      sourceId: isSteelRequirement ? (item.materialRequirementId ?? item.material_requirement_id) : (item.bomId ?? item.bom_id ?? item.id),
      rowKey: `${isSteelRequirement ? "steel_requirement" : "bom"}:${isSteelRequirement ? (item.materialRequirementId ?? item.material_requirement_id) : (item.bomId ?? item.bom_id ?? item.id)}`,
      demandTypeLabel: isSteelRequirement
        ? ((item.scopeType ?? item.scope_type) === "shared_group" ? "共料板" : "独占料")
        : "标准需求",
      moldId: item.moldId ?? item.mold_id,
      moldNo: item.moldNo ?? item.mold_no,
      partId: item.partId ?? item.part_id,
      partNo: item.partNo ?? item.part_no,
      partName: item.partName ?? item.part_name,
      materialDisplay: item.materialName ?? item.material_name,
      specificationText: item.specification || "-",
      dimensionText: formatRequirementDimension(item),
      quantityText: item.quantity ?? "-",
      unit: item.unit || (isSteelRequirement ? "张" : "-"),
      stockQuantity: item.stockQuantity ?? item.stock_quantity,
      shortageQuantity: item.shortageQuantity ?? item.shortage_quantity,
      purchaseStatus: item.purchaseStatus ?? item.purchase_status ?? (Number(item.isPurchased ?? item.is_purchased ?? 0) === 1 ? "已请购" : "待采购"),
      supplierId: item.supplierId ?? item.supplier_id,
      supplierName: item.supplierName ?? item.supplier_name,
      supplierSource: item.supplierSource ?? item.supplier_source,
      supplierConfirmedFlag: Number(item.supplierConfirmedFlag ?? item.supplier_confirmed_flag ?? 0),
      purchaseQuantity: Number(item.quantity ?? 0),
      materialRequirementId: item.materialRequirementId ?? item.material_requirement_id,
      bomId: item.bomId ?? item.bom_id,
      scopeType: item.scopeType ?? item.scope_type,
      sharedGroupCode: item.sharedGroupCode ?? item.shared_group_code,
      boardPartCode: item.boardPartCode ?? item.board_part_code,
      boardPartName: item.boardPartName ?? item.board_part_name,
      length: item.length,
      width: item.width,
      height: item.height,
      weight: item.weight,
      linkedParts: item.linkedParts ?? item.linked_parts ?? [],
    };
  });
  await loadSupplierOptionsForRows(selectedDemandList.value);
  if (!details.length) {
    return;
  }
  const firstDetail = details[0];
  if (!firstDetail.moldId) {
    return;
  }
  selectedMoldId.value = firstDetail.moldId;
  try {
    const moldResponse = await getMold(firstDetail.moldId);
    selectedMold.value = moldResponse.data || {
      id: firstDetail.moldId,
      moldNo: firstDetail.moldNo,
      moldName: ''
    };
  } catch {
    selectedMold.value = {
      id: firstDetail.moldId,
      moldNo: firstDetail.moldNo,
      moldName: ''
    };
  }
  await loadMoldDemandData();
}

async function openRequestDialog(row, mode = "edit") {
  reset();
  const requestId = row?.id || ids.value[0];
  const selectedRow = findSelectedRequestRow(row, requestId);
  const currentStatus = getRequestRowStatus(selectedRow);
  currentRequestStatus.value = currentStatus;
  dialogMode.value = mode === "view" || currentStatus !== 0 ? "view" : "edit";
  isEdit.value = dialogMode.value === "edit";
  selectedMoldId.value = null;
  selectedMold.value = null;
  resetPartAndBomState();
  originalRequestDetailIds.value = [];
  try {
    await getMoldList();
    const response = await getPurchaseRequest(requestId);
    const payload = response.data || {};
    form.value = {
      ...form.value,
      ...normalizeRequestFormPayload(payload)
    };
    await loadRequestDetails(requestId);
    currentStep.value = finalStepIndex;
    open.value = true;
    title.value = dialogMode.value === "view" ? "查看物料采购" : "修改物料采购";
  } catch (error) {
    console.error('加载物料采购失败:', error);
  }
}

async function handleUpdate(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条物料采购");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  const currentStatus = getRequestRowStatus(selectedRow);
  if (currentStatus !== 0) {
    await openRequestDialog(selectedRow || { id: requestId }, "view");
    return;
  }
  await openRequestDialog(selectedRow || { id: requestId }, "edit");
}

async function handleRouteAutoOpen() {
  const focus = String(route.query.focus || '').trim();
  const autoOpen = route.query.autoOpen === '1';
  const autoOpenDecision = route.query.autoOpenDecision === '1';
  const supplementFocus = focus === 'supplement';
  if (!autoOpen && !autoOpenDecision && !supplementFocus) {
    return
  }
  const requestId = Number(route.query.requestId)
  const moldId = Number(route.query.moldId)
  if (!requestId && moldId) {
    await openCreateDialog({ moldId })
    const nextQuery = { ...route.query }
    delete nextQuery.requestId
    delete nextQuery.moldId
    delete nextQuery.sourceMode
    delete nextQuery.sourceType
    delete nextQuery.focus
    delete nextQuery.autoOpen
    delete nextQuery.autoOpenDecision
    await router.replace({
      path: route.path,
      query: nextQuery
    })
    return
  }
  if (!requestId) {
    return
  }
  try {
    const detailResponse = await getPurchaseRequest(requestId)
    const detail = detailResponse?.data || detailResponse || {}
    const requestRow = {
      ...detail,
      id: requestId,
      status: detail?.status,
      requestType: detail?.requestType ?? detail?.request_type ?? 1,
      requestNo: detail?.requestNo ?? detail?.request_no,
      decisionStatus: detail?.decisionStatus ?? detail?.decision_status,
      decisionStatusLabel: detail?.decisionStatusLabel ?? detail?.decision_status_label,
      finalSupplierSummary: detail?.finalSupplierSummary ?? detail?.final_supplier_summary,
    }
    if (autoOpenDecision) {
      await openDecisionDialog(requestRow)
    } else {
      const mode = Number(detail?.status ?? -1) === 0 ? "edit" : "view"
      await openRequestDialog(requestRow, mode)
    }
  } catch (error) {
    console.error('自动打开物料采购失败:', error)
  }
  const nextQuery = { ...route.query }
  delete nextQuery.requestId
  delete nextQuery.moldId
  delete nextQuery.sourceMode
  delete nextQuery.sourceType
  delete nextQuery.focus
  delete nextQuery.autoOpen
  delete nextQuery.autoOpenDecision
  await router.replace({
    path: route.path,
    query: nextQuery
  })
}

async function nextStep() {
  if (currentStep.value === 0) {
    if (!selectedMoldId.value) {
      ElMessage.warning("请选择模具");
      return;
    }
    await loadMoldDemandData();
    if (!materialDemandRows.value.length) {
      ElMessage.warning("当前模具下没有可选物料需求");
      return;
    }
  }
  if (currentStep.value === 1) {
    if (!ensureArray(selectedDemandList.value).length) {
      ElMessage.warning("请选择需要采购的物料需求");
      return;
    }
    currentStep.value++;
    return;
  }
  currentStep.value++;
}

function prevStep() {
  currentStep.value--;
}

async function createRequestDetails(requestId) {
  const detailRequests = ensureArray(selectedDemandList.value)
    .filter(item => item.sourceType === "bom")
    .map(item => addPurchaseRequestDetail({
    requestId,
    bomId: getBomRowId(item),
    materialId: item.materialId,
    materialNo: item.materialNo ?? item.material_no,
    materialName: item.materialName || item.material_name || item.materialDisplay,
    specification: item.specification || item.specificationText,
    unit: item.unit,
    quantity: item.purchaseQuantity,
    materialCategory: item.materialCategory,
    procurementStrategy: item.procurementStrategy,
    supplierId: item.supplierId,
    supplierName: item.supplierName,
    supplierSource: item.supplierSource,
    supplierConfirmedFlag: item.supplierConfirmedFlag,
    moldId: selectedMoldId.value,
    moldNo: selectedMold.value?.moldNo,
    partId: item.partId,
    partName: item.partName
  }));
  await Promise.all(detailRequests);
}

function resolveRequirementPartSnapshot(item = {}) {
  return {
    partId: item.partId ?? item.part_id,
    partName: item.partName || item.part_name || item.boardPartName || item.boardPartCode || "-",
  };
}

async function createRequirementRequestDetails(requestId) {
  const detailRequests = ensureArray(selectedDemandList.value)
    .filter(item => item.sourceType === "steel_requirement")
    .map(item => {
    const partSnapshot = resolveRequirementPartSnapshot(item);
    return addPurchaseRequestDetail({
      requestId,
      materialRequirementId: item.materialRequirementId ?? item.id ?? item.sourceId,
      scopeType: item.scopeType,
      sharedGroupCode: item.sharedGroupCode,
      boardPartCode: item.boardPartCode,
      boardPartName: item.boardPartName,
      length: item.length,
      width: item.width,
      height: item.height,
      weight: item.weight,
      materialId: item.materialId,
      materialName: item.materialName || item.materialDisplay,
      materialCategory: item.materialCategory,
      procurementStrategy: item.procurementStrategy,
      specification: item.materialSpecification || item.specificationText,
      unit: "张",
      quantity: Number(item.purchaseQuantity ?? item.quantity ?? item.displayQuantity ?? 1),
      moldId: selectedMoldId.value,
      moldNo: selectedMold.value?.moldNo,
      partId: partSnapshot.partId,
      partName: partSnapshot.partName,
    });
  });
  await Promise.all(detailRequests);
}

async function submitForm() {
  try {
    if (isReadOnly.value) {
      return;
    }
    const valid = await requestRef.value?.validate?.().catch(() => false);
    if (!valid) {
      ElMessage.warning("请先完善申请信息");
      return;
    }
    if (!ensureArray(selectedDemandList.value).length) {
      ElMessage.warning("请选择需要采购的物料需求");
      return;
    }
    const demandList = ensureArray(selectedDemandList.value);
    const bomDemandList = demandList.filter(item => item.sourceType === "bom");
    const steelDemandList = demandList.filter(item => item.sourceType === "steel_requirement");
    const invalidBomQuantityRows = bomDemandList.filter(item => {
      const purchaseQuantity = toQuantity(item.purchaseQuantity);
      const pendingPurchaseQuantity = getPendingPurchaseQuantity(item);
      return purchaseQuantity <= 0 || purchaseQuantity > pendingPurchaseQuantity;
    });
    const invalidSteelQuantityRows = steelDemandList.filter(item => {
      const purchaseQuantity = toQuantity(item.purchaseQuantity);
      if (purchaseQuantity <= 0) {
        return true;
      }
      if (isEdit.value || isReadOnly.value) {
        return false;
      }
      const pendingPurchaseQuantity = getPendingPurchaseQuantity(item);
      return purchaseQuantity > pendingPurchaseQuantity;
    });
    if (invalidBomQuantityRows.length > 0 || invalidSteelQuantityRows.length > 0) {
      ElMessage.warning("采购数量必须大于 0，且不能超过可补采量");
      return;
    }
    submitting.value = true;
    const data = {
      ...form.value,
      requestType: bomDemandList.length === 0 && steelDemandList.length > 0 ? 3 : 1
    };
    if (isEdit.value && form.value.id) {
      await updatePurchaseRequest(data);
      if (originalRequestDetailIds.value.length > 0) {
        await delPurchaseRequestDetail(originalRequestDetailIds.value.join(','));
      }
      if (steelDemandList.length > 0) {
        await createRequirementRequestDetails(form.value.id);
      }
      if (bomDemandList.length > 0) {
        await createRequestDetails(form.value.id);
      }
      ElMessage.success("修改成功");
    } else {
      const response = await addPurchaseRequest(data);
      const requestId = response.data?.id;
      if (requestId && steelDemandList.length > 0) {
        await createRequirementRequestDetails(requestId);
      }
      if (requestId && bomDemandList.length > 0) {
        await createRequestDetails(requestId);
      }
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  } catch (error) {
    console.error("提交物料采购失败:", error);
    ElMessage.error(error?.message || "提交失败，请查看控制台或后端日志");
  } finally {
    submitting.value = false;
  }
}

function reset() {
  isEdit.value = false;
  dialogMode.value = "edit";
  form.value = {
    id: undefined,
    requestType: 1,
    title: undefined,
    department: undefined,
    expectedDate: undefined,
    totalAmount: 0,
    remark: undefined
  };
  currentStep.value = 0;
  selectedMoldId.value = null;
  selectedMold.value = null;
  resetPartAndBomState();
  resetDemandState();
  originalRequestDetailIds.value = [];
  currentRequestStatus.value = -1;
  decisionRequestRow.value = null;
  decisionDetailList.value = [];
  currentCandidateRow.value = null;
  candidateList.value = [];
  decisionList.value = [];
  requestRef.value?.resetFields?.();
}

function handleDelete(row) {
  const requestIds = row?.id ?? ids.value;
  const normalizedIds = Array.isArray(requestIds) ? requestIds.filter(item => item !== undefined && item !== null) : [requestIds];
  if (!normalizedIds.length) {
    ElMessage.warning("请选择需要删除的物料采购");
    return;
  }
  const requestIdText = normalizedIds.join(",");
  ElMessageBox.confirm('是否确认删除物料采购编号为"' + requestIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delPurchaseRequest(requestIdText);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

async function handleApprove(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条物料采购");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到选中的物料采购");
    return;
  }
  if (getRequestRowStatus(selectedRow) !== 0) {
    ElMessage.warning("只有待审批状态的物料采购才能审批");
    return;
  }
  router.push({
    path: '/purchase/approval',
    query: {
      requestId: String(requestId),
      requestNo: selectedRow.requestNo || '',
    }
  });
}

async function handleCancel(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条物料采购");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到选中的物料采购");
    return;
  }
  const status = getRequestRowStatus(selectedRow);
  if (status !== 0 && status !== 1) {
    ElMessage.warning("只有待审批或已审批状态的物料采购才能取消");
    return;
  }
  try {
    await ElMessageBox.confirm('是否确认取消该物料采购？', '提示', {
      type: 'warning'
    });
    await cancelPurchaseRequest(requestId);
    ElMessage.success("取消成功");
    getList();
  } catch {
    // 用户取消
  }
}

async function handleOpenSplitWorkbench(row) {
  const selectedRows = getSelectedRequestRows(row);
  if (!selectedRows.length) {
    ElMessage.warning("请至少选择一条物料采购");
    return;
  }
  const invalidRow = selectedRows.find(item => ![1, 2].includes(getRequestRowStatus(item)));
  if (invalidRow) {
    ElMessage.warning("只有已审批或采购中的物料采购才能进入拆单分组");
    return;
  }
  if (selectedRows.length !== 1) {
    ElMessage.warning("拆单分组一次只能进入一条采购申请，请只选择一条记录");
    return;
  }
  const requestId = selectedRows[0]?.id;
  if (!requestId) {
    ElMessage.warning("未找到对应的采购申请");
    return;
  }
  router.push({
    path: '/purchase/split-workbench/index',
    query: {
      requestId: String(requestId),
    }
  });
}

function getRequestNextActionLabel(row = {}) {
  if (canAdvanceRequestToSplit(row)) {
    return "进入拆单分组";
  }
  return "供应商决策";
}

function canAdvanceRequestToSplit(row = {}) {
  const detailCount = Number(row?.detailCount || 0);
  const assignedDetailCount = Number(row?.assignedDetailCount || 0);
  return detailCount > 0 && assignedDetailCount >= detailCount;
}

function cancel() {
  open.value = false;
  reset();
}

function applyWorkbenchFocus() {
  const focus = String(route.query.focus || '').trim();
  if (!focus) {
    return;
  }
  if (focus === 'supplement') {
    queryParams.value.requestTypeList = '2';
    ElMessage.info('当前从采购工作台进入，请跟进旁路补采申请。');
    return;
  }
  if (queryParams.value.status === undefined) {
    queryParams.value.status = 1;
  }
  if (focus === 'split') {
    ElMessage.info('当前从采购工作台进入，请优先处理已确认供应商但尚未拆单下单的采购明细。');
    return;
  }
  if (focus === 'pricing') {
    ElMessage.info('当前从采购工作台进入，请优先核对已确认供应商但尚未完成定价确认的采购明细。');
  }
}

onMounted(async () => {
  applyWorkbenchFocus();
  getList();
  await handleRouteAutoOpen();
});
</script>

<style scoped>
.mb10 {
  margin-bottom: 10px;
}
.mb20 {
  margin-bottom: 20px;
}
.mt10 {
  margin-top: 10px;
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
.text-danger {
  color: #f56c6c;
  font-weight: bold;
}
.request-detail-tip {
  margin-top: 8px;
  color: #909399;
  font-size: 12px;
  line-height: 1.6;
}
.supplier-readonly {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.candidate-actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.candidate-score-lines {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px 8px;
  font-size: 12px;
  color: #606266;
}
.candidate-history {
  margin-top: 16px;
}
.decision-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}
.candidate-history-title {
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}
.candidate-final-tip {
  color: #67c23a;
  font-size: 12px;
}
.candidate-tip-inline {
  color: #909399;
  font-size: 12px;
}
</style>
