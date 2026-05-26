<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" class="query-form">
      <el-form-item label="模具编号" prop="moldId">
        <el-select v-model="queryParams.moldId" placeholder="请选择模具" clearable filterable style="width: 220px">
          <el-option v-for="item in moldOptions" :key="item.id" :label="item.moldName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="物料编号" prop="materialNo">
        <el-input v-model="queryParams.materialNo" placeholder="请输入物料编号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="物料名称" prop="materialName">
        <el-input v-model="queryParams.materialName" placeholder="请输入物料名称" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="采购状态" prop="purchaseStatus">
        <el-select v-model="queryParams.purchaseStatus" placeholder="全部状态" clearable style="width: 160px">
          <el-option v-for="item in purchaseStatusOptions" :key="item" :label="item" :value="item" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'demand'"
          type="primary"
          plain
          icon="Plus"
          @click="handleAdd"
          v-hasPermi="['system:bom:add']"
        >
          新增
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'demand'"
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate()"
          v-hasPermi="['system:bom:edit']"
        >
          修改
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'demand'"
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete()"
          v-hasPermi="['system:bom:remove']"
        >
          删除
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'demand'"
          type="warning"
          plain
          icon="Upload"
          @click="openBomImportDialog"
          v-hasPermi="['system:bom:add']"
        >
          按模具导入
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'demand'"
          type="info"
          plain
          icon="Download"
          @click="openBomExportDialog"
          v-hasPermi="['system:bom:list']"
        >
          按模具导出
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="loadActiveTab"></right-toolbar>
    </el-row>

    <el-row :gutter="16" class="summary-row">
      <el-col :xs="12" :sm="12" :md="6" v-for="card in summaryCards" :key="card.label">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-label">{{ card.label }}</div>
          <div class="summary-value" :class="card.type">{{ card.value }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <template #header>
        <div class="card-header">
          <span>业务视图</span>
          <div class="header-actions">
            <el-radio-group v-model="activeTab" @change="handleTabChange">
              <el-radio-button label="demand">物料需求</el-radio-button>
              <el-radio-button label="summary">汇总分析</el-radio-button>
              <el-radio-button label="purchase">采购跟踪</el-radio-button>
            </el-radio-group>
          </div>
        </div>
      </template>

      <el-tabs
        v-if="activeTab === 'demand'"
        v-model="demandViewMode"
        class="bom-view-tabs"
        @tab-change="handleDemandViewModeChange"
      >
        <el-tab-pane label="平铺列表" name="list" />
        <el-tab-pane label="按模具树" name="moldTree" />
      </el-tabs>

      <el-table
        v-if="activeTab === 'demand' && demandViewMode === 'list'"
        v-loading="loading"
        :data="filteredMaterialDemandRows"
        border
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" align="center" :selectable="isDemandRowSelectable" />
        <el-table-column key="bom-mold-column" label="模具编号" align="center" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ formatMoldDisplay(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column key="bom-part-code-column" label="零件编号" align="center" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="bom-demand-table__part-cell">
              <span>{{ formatPartNoDisplay(row) }}</span>
              <span v-if="isSharedFollowerRow(row)" class="bom-demand-table__shared-hint">
                共料于 {{ row.boardPartCode || '-' }}
              </span>
              <span v-else-if="isSharedBoardRow(row)" class="bom-demand-table__master-hint">
                主板
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column key="bom-part-name-column" label="零件名称" align="center" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="bom-demand-table__part-cell">
              <span>{{ formatPartNameDisplay(row) }}</span>
              <span v-if="isSharedFollowerRow(row)" class="bom-demand-table__shared-hint">
                使用共料板
              </span>
              <span v-else-if="isSharedBoardRow(row)" class="bom-demand-table__master-hint">
                共料主板
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column key="bom-category-column" label="物料种类" align="center" prop="materialCategoryLabel" width="110" />
        <el-table-column key="bom-demand-type-column" label="需求类型" align="center" width="110">
          <template #default="{ row }">
            <span :class="['demand-type-badge', demandTypeBadgeClass(row)]">
              {{ demandTypeBadgeLabel(row) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="物料/材质" align="center" prop="materialDisplay" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格/尺寸" align="center" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ row.sourceType === 'steel_requirement' ? row.dimensionText : row.specificationText }}</span>
          </template>
        </el-table-column>
        <el-table-column label="需求数量" align="center" width="90">
          <template #default="{ row }">
            <span>{{ row.quantityText }}</span>
          </template>
        </el-table-column>
        <el-table-column label="单位" align="center" prop="unit" width="80" />
        <el-table-column label="总库存" align="center" width="90">
          <template #default="{ row }">
            <span>{{ row.stockQuantity ?? '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="已归属/已分配" align="center" width="110">
          <template #default="{ row }">
            <span>{{ row.assignedQuantity ?? row.allocatedQuantity ?? '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="可用指定料" align="center" width="100">
          <template #default="{ row }">
            <span>{{ row.availableQuantity ?? '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="未分配" align="center" width="90">
          <template #default="{ row }">
            <span>{{ row.unassignedQuantity ?? '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="缺口" align="center" width="90">
          <template #default="{ row }">
            <span :class="Number(row.shortageQuantity || 0) > 0 ? 'text-danger' : 'text-success'">{{ row.shortageQuantity ?? '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag v-if="showDemandBusinessFields(row)" :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预计到货" align="center" prop="expectedDate" width="120">
          <template #default="{ row }">
            <span>{{ showDemandBusinessFields(row) ? (parseTime(row.expectedDate, '{y}-{m}-{d}') || '-') : '' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
          <template #default="{ row }">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['system:bom:edit']">修改</el-button>
            <el-button link type="danger" icon="Delete" @click="handleDelete(row)" v-hasPermi="['system:bom:remove']">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div v-else-if="activeTab === 'demand'" v-loading="loading" class="bom-tree-table-wrap">
        <el-empty v-if="!moldDemandTree.length" description="暂无可展示的物料需求" />
        <el-table
          v-else
          :data="moldDemandFlatRows"
          row-key="id"
          border
          :row-class-name="treeTableRowClassName"
          class="bom-tree-table"
        >
          <el-table-column label="模具编号" align="center" min-width="190" show-overflow-tooltip>
            <template #default="{ row }">
              <div class="bom-tree-table__mold-cell">
                <el-button
                  v-if="row.type === 'mold' && treeTableHasChildren(row)"
                  link
                  class="bom-tree-table__toggle"
                  @click.stop="toggleTreeTableRow(row)"
                >
                  <el-icon>
                    <ArrowDown v-if="treeTableIsExpanded(row)" />
                    <ArrowRight v-else />
                  </el-icon>
                </el-button>
                <span>{{ treeTableMoldDisplay(row) }}</span>
                <span v-if="row.countText" class="bom-tree-table__count">{{ row.countText }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="零件编号" align="center" min-width="110" show-overflow-tooltip>
            <template #default="{ row }">
              <div :class="['bom-tree-table__part-cell', `is-${row.type}`]">
                <el-button
                  v-if="row.type === 'shared-board' && treeTableHasChildren(row)"
                  link
                  class="bom-tree-table__toggle"
                  @click.stop="toggleTreeTableRow(row)"
                >
                  <el-icon>
                    <ArrowDown v-if="treeTableIsExpanded(row)" />
                    <ArrowRight v-else />
                  </el-icon>
                </el-button>
                <span v-else class="bom-tree-table__toggle-spacer"></span>
                <span :class="['bom-tree-table__part-code', `is-${row.type}`]">{{ treeTablePartNoDisplay(row) }}</span>
                <span class="bom-tree-table__toggle-spacer"></span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="零件名称" align="center" min-width="160" show-overflow-tooltip>
            <template #default="{ row }">
              <span :class="['bom-tree-table__part-name', `is-${row.type}`]">{{ treeTablePartNameDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="需求类型" align="center" width="110">
            <template #default="{ row }">
              <span v-if="treeTableDemandTypeDisplay(row)" :class="['demand-type-badge', treeTableDemandTypeClass(row)]">
                {{ treeTableDemandTypeDisplay(row) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="物料种类" align="center" width="100">
            <template #default="{ row }">
              <span>{{ treeTableMaterialCategoryDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="物料/材质" align="center" min-width="110" show-overflow-tooltip>
            <template #default="{ row }">
              <span>{{ treeTableMaterialDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="规格/尺寸" align="center" min-width="210" show-overflow-tooltip>
            <template #default="{ row }">
              <span>{{ treeTableDimensionDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="需求数量" align="center" width="100">
            <template #default="{ row }">
              <span>{{ treeTableQuantityDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="单位" align="center" width="80">
            <template #default="{ row }">
              <span>{{ treeTableUnitDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="总库存" align="center" width="90">
            <template #default="{ row }">
              <span>{{ treeTableStockDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="已归属/已分配" align="center" width="110">
            <template #default="{ row }">
              <span>{{ treeTableAssignedDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="可用指定料" align="center" width="100">
            <template #default="{ row }">
              <span>{{ treeTableAvailableDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="未分配" align="center" width="90">
            <template #default="{ row }">
              <span>{{ treeTableUnassignedDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="缺口" align="center" width="90">
            <template #default="{ row }">
              <span :class="treeTableShortageClass(row)">{{ treeTableShortageDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="采购状态" align="center" width="110">
            <template #default="{ row }">
              <el-tag v-if="treeTablePurchaseStatusDisplay(row) !== '-'" size="small" :type="purchaseStatusTag(treeTablePurchaseStatusDisplay(row))">
                {{ treeTablePurchaseStatusDisplay(row) }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="预计到货" align="center" width="120">
            <template #default="{ row }">
              <span>{{ treeTableExpectedDateDisplay(row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
            <template #default="{ row }">
              <template v-if="treeTableIsActionable(row)">
                <el-button link type="primary" icon="Edit" @click="handleUpdate(treeTableDemandRow(row))" v-hasPermi="['system:bom:edit']">修改</el-button>
                <el-button link type="danger" icon="Delete" @click="handleDelete(treeTableDemandRow(row))" v-hasPermi="['system:bom:remove']">删除</el-button>
              </template>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <el-table v-else-if="activeTab === 'summary'" v-loading="loading" :data="materialSummaryRows" border>
        <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" />
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="180" show-overflow-tooltip />
        <el-table-column label="规格型号" align="center" prop="specification" min-width="160" show-overflow-tooltip />
        <el-table-column label="关联模具数" align="center" prop="moldCount" width="110" />
        <el-table-column label="关联零件数" align="center" prop="bomCount" width="100" />
        <el-table-column label="总需求量" align="center" prop="totalQuantity" width="100" />
        <el-table-column label="总库存" align="center" prop="stockQuantity" width="90" />
        <el-table-column label="已归属/已分配" align="center" prop="assignedQuantity" width="110" />
        <el-table-column label="可用指定料" align="center" prop="availableQuantity" width="100" />
        <el-table-column label="未分配" align="center" prop="unassignedQuantity" width="90" />
        <el-table-column label="缺料" align="center" prop="shortageQuantity" width="90" />
        <el-table-column label="已分配" align="center" prop="allocatedQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <el-table v-else-if="activeTab === 'purchase'" v-loading="loading" :data="purchaseRows" border>
        <el-table-column label="模具编号" align="center" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ formatMoldDisplay(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="零件编号" align="center" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ formatPartNoDisplay(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="零件名称" align="center" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ formatPartNameDisplay(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" />
        <el-table-column label="物料" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="需求量" align="center" prop="requiredQuantity" width="90" />
        <el-table-column label="总库存" align="center" prop="stockQuantity" width="90" />
        <el-table-column label="可用指定料" align="center" prop="availableQuantity" width="100" />
        <el-table-column label="未分配" align="center" prop="unassignedQuantity" width="90" />
        <el-table-column label="缺料" align="center" prop="shortageQuantity" width="90" />
        <el-table-column label="待采购量" align="center" prop="pendingPurchaseQuantity" width="100" />
        <el-table-column label="请购量" align="center" prop="requestedQuantity" width="90" />
        <el-table-column label="下单量" align="center" prop="orderedQuantity" width="90" />
        <el-table-column label="到货量" align="center" prop="inboundQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-if="activeTab === 'demand' && demandViewMode === 'list'"
        v-show="total > 0"
        :total="total"
        v-model:page="queryParams.pageNum"
        v-model:limit="queryParams.pageSize"
        @pagination="getDetailList"
      />
    </el-card>

    <el-dialog :title="title" v-model="open" width="820px" append-to-body class="bom-edit-dialog">
      <el-form ref="bomRef" :model="form" :rules="rules" label-width="120px">
        <template v-if="isSteelRequirementForm">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="需求类型">
                <el-input :model-value="form.scopeTypeLabel" disabled />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="模具编号">
                <el-input :model-value="form.moldNo || form.moldName" disabled />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="零件编号">
                <el-input :model-value="form.boardPartCode || form.partNo" disabled />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="零件名称">
                <el-input :model-value="form.boardPartName || form.partName" disabled />
              </el-form-item>
            </el-col>
          </el-row>
        </template>
        <el-row v-else :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具编号" prop="moldId">
              <el-select v-model="form.moldId" placeholder="请选择模具" style="width: 100%" filterable @change="handleMoldChange">
                <el-option
                  v-for="item in moldOptions"
                  :key="item.id"
                  :label="item.moldNo || item.moldName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件" prop="partId">
              <el-select v-model="form.partId" placeholder="请选择零件，可为空" clearable style="width: 100%" filterable>
                <el-option
                  v-for="item in currentPartOptions"
                  :key="item.id"
                  :label="`${item.partNo || '-'} / ${item.partName || '-'}`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="物料来源" prop="materialSourceMode">
              <el-radio-group v-model="form.materialSourceMode" @change="handleMaterialSourceModeChange">
                <el-radio label="existing">选择已有物料</el-radio>
                <el-radio label="new">新建并同步仓储</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row v-if="form.moldId" :gutter="20">
          <el-col :span="24">
            <el-form-item label="模具下零件">
              <div class="bom-part-summary">
                <template v-if="currentPartOptions.length">
                  <span
                    v-for="item in currentPartOptions"
                    :key="item.id"
                    class="bom-part-summary__tag"
                  >
                    {{ formatPartOptionLabel(item) }}
                  </span>
                </template>
                <span v-else class="bom-part-summary__empty">当前模具下暂无零件</span>
              </div>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row v-if="form.materialSourceMode === 'existing'" :gutter="20">
          <el-col :span="24">
            <el-form-item label="物料" prop="materialId">
              <el-select
                v-model="form.materialId"
                placeholder="请选择物料"
                style="width: 100%"
                filterable
                clearable
                @change="handleMaterialChange"
              >
                <el-option
                  v-for="item in materialOptions"
                  :key="item.id"
                  :label="materialOptionLabel(item)"
                  :value="item.id"
                >
                  <div class="material-option-inline">
                    <span class="material-option-inline__main">{{ materialOptionLabel(item) }}</span>
                    <span class="material-option-inline__owner">{{ materialOptionOwner(item) }}</span>
                  </div>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row v-if="false" :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料" prop="materialId">
              <el-select
                v-model="form.materialId"
                placeholder="请选择物料"
                style="width: 100%"
                filterable
                clearable
                @change="handleMaterialChange"
              >
                <el-option
                  v-for="item in materialOptions"
                  :key="item.id"
                  :label="`${item.materialNo || '-'} / ${item.materialName}`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row v-if="!isSteelRequirementForm" :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料编号">
              <el-input v-model="form.bomNo" :disabled="form.materialSourceMode === 'existing'" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料名称">
              <el-input v-model="form.materialName" :disabled="form.materialSourceMode === 'existing'" />
            </el-form-item>
          </el-col>
        </el-row>
        <template v-if="isSteelRequirementForm">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="物料种类">
                <el-input :model-value="form.materialCategoryLabel" disabled />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="物料/材质" prop="materialName">
                <el-input v-model="form.materialName" placeholder="请输入物料/材质" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="8">
              <el-form-item label="长度(mm)" prop="length">
                <el-input-number v-model="form.length" :precision="3" :min="0" style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="宽度(mm)" prop="width">
                <el-input-number v-model="form.width" :precision="3" :min="0" style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="高度(mm)" prop="height">
                <el-input-number v-model="form.height" :precision="3" :min="0" style="width: 100%" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="重量(KG)" prop="weight">
                <el-input-number v-model="form.weight" :precision="3" :min="0" style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="单位" prop="unit">
                <el-select v-model="form.unit" placeholder="请选择单位" style="width: 100%">
                  <el-option label="KG" value="KG" />
                  <el-option label="PCS" value="PCS" />
                  <el-option label="SET" value="SET" />
                  <el-option label="M" value="M" />
                  <el-option label="L" value="L" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
        </template>
        <el-row v-else :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号">
              <el-input v-model="form.specification" :disabled="form.materialSourceMode === 'existing'" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位">
              <el-input v-model="form.unit" :disabled="form.materialSourceMode === 'existing'" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求数量" prop="quantity">
              <el-input-number v-model="form.quantity" :precision="3" :min="0.001" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col v-if="!isSteelRequirementForm" :span="12">
            <el-form-item label="库存数量">
              <el-input-number v-model="form.stockQuantity" :precision="3" :min="0" style="width: 100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row v-if="!isSteelRequirementForm" :gutter="20">
          <el-col :span="12">
            <el-form-item label="采购状态">
              <el-select v-model="form.isPurchased" style="width: 100%">
                <el-option label="未采购" :value="0" />
                <el-option label="已请购/已采购" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货">
              <el-date-picker
                v-model="form.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="按模具导出BOM工艺清单" v-model="bomExportOpen" width="560px" append-to-body>
      <el-form label-width="100px">
        <el-form-item label="合同编号" required>
          <el-select
            v-model="bomExportForm.contractNo"
            placeholder="请选择合同"
            clearable
            filterable
            :loading="bomExportContractLoading"
            style="width: 100%"
            @change="handleBomExportContractChange"
          >
            <el-option
              v-for="item in bomExportContractOptions"
              :key="item.id || item.contractNo"
              :label="formatContractOptionLabel(item)"
              :value="item.contractNo"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="项目编号" required>
          <el-select
            v-model="bomExportForm.projectId"
            :placeholder="bomExportForm.contractNo ? '请选择项目' : '请先选择合同'"
            clearable
            filterable
            :disabled="!bomExportForm.contractNo"
            :loading="bomExportProjectLoading"
            style="width: 100%"
            @change="handleBomExportProjectChange"
          >
            <el-option
              v-for="item in bomExportProjectOptions"
              :key="item.id"
              :label="formatProjectOptionLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="模具编号" required>
          <el-select
            v-model="bomExportForm.moldId"
            :placeholder="bomExportForm.projectId ? '请选择模具' : '请先选择项目'"
            clearable
            filterable
            :disabled="!bomExportForm.projectId"
            :loading="bomExportMoldLoading"
            style="width: 100%"
          >
            <el-option
              v-for="item in bomExportMoldOptions"
              :key="item.id"
              :label="formatMoldOptionLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="bomExportLoading" @click="submitBomExport">导 出</el-button>
          <el-button @click="cancelBomExport">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="按模具导入BOM工艺清单" v-model="bomImportOpen" width="560px" append-to-body>
      <el-form label-width="100px">
        <el-form-item label="模具编号" required>
          <el-select v-model="bomImportForm.moldId" placeholder="请选择模具" filterable style="width: 100%">
            <el-option
              v-for="item in moldOptions"
              :key="item.id"
              :label="item.moldNo || item.moldName"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="Excel文件" required>
          <el-upload
            ref="bomImportUploadRef"
            drag
            action="#"
            accept=".xlsx,.xls"
            :auto-upload="false"
            :limit="1"
            :on-change="handleBomImportFileChange"
            :on-remove="handleBomImportFileRemove"
          >
            <el-icon class="el-icon--upload"><upload-filled /></el-icon>
            <div class="el-upload__text">拖拽文件到这里，或点击选择</div>
            <template #tip>
              <div class="bom-import-tip">请使用 BOM工艺清单 模板，导入会按当前模具写入或更新BOM明细。</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="bomImportLoading" @click="submitBomImport">导 入</el-button>
          <el-button @click="cancelBomImport">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Bom">
import { computed, getCurrentInstance, reactive, ref, toRefs } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown, ArrowRight, UploadFilled } from '@element-plus/icons-vue'
import {
  addBom,
  delBom,
  exportBomByMold,
  getBom,
  importBomByMold,
  listBom,
  updateBom
} from '@/api/system/bom'
import { getMold, listMold } from '@/api/system/mold'
import { listContract } from '@/api/system/contract'
import { getProject, listProject } from '@/api/system/project'
import { listPart } from '@/api/system/part'
import { listMaterial } from '@/api/master/material'
import {
  delMaterialRequirement,
  getMaterialRequirement,
  listMaterialRequirement,
  updateMaterialRequirement
} from '@/api/system/materialRequirement'
import { parseTime } from '@/utils/ruoyi'
import { enrichProcurementCategory } from '@/utils/procurementMeta'
import { mergeMaterialDemandRows } from '@/utils/materialDemand'
import { loadViewState, saveViewState } from '@/utils/viewStateCache'

const VIEW_CACHE_KEY = 'system:bom:index'
const VIEW_CACHE_TTL = 2 * 60 * 1000
const REFERENCE_CACHE_KEY = 'system:bom:reference'
const REFERENCE_CACHE_TTL = 10 * 60 * 1000
const MAX_PERSIST_DETAIL_ROWS = 500

const { proxy } = getCurrentInstance()
const route = useRoute()

const showSearch = ref(true)
const loading = ref(false)
const open = ref(false)
const title = ref('')
const activeTab = ref('demand')
const demandViewMode = ref('list')
const queryRef = ref()
const bomRef = ref()
const ids = ref([])
const selectedRows = ref([])
const single = ref(true)
const multiple = ref(true)
const total = ref(0)

const detailRows = ref([])
const sharedRequirementRows = ref([])
const summarySnapshotRows = ref([])
const purchaseSnapshotRows = ref([])
const moldOptions = ref([])
const allPartOptions = ref([])
const currentPartOptions = ref([])
const materialOptions = ref([])
const bomExportOpen = ref(false)
const bomExportLoading = ref(false)
const bomExportContractLoading = ref(false)
const bomExportProjectLoading = ref(false)
const bomExportMoldLoading = ref(false)
const bomExportContractOptions = ref([])
const bomExportProjectOptions = ref([])
const bomExportMoldOptions = ref([])
const bomExportForm = reactive({
  contractNo: undefined,
  projectId: undefined,
  moldId: undefined
})
const bomImportOpen = ref(false)
const bomImportLoading = ref(false)
const bomImportUploadRef = ref()
const bomImportFile = ref(null)
const bomImportForm = reactive({
  moldId: undefined
})
function defaultQueryParams() {
  return {
    pageNum: 1,
    pageSize: 10,
    moldId: undefined,
    materialNo: undefined,
    materialName: undefined,
    purchaseStatus: undefined
  }
}

const purchaseStatusOptions = ['待采购', '已请购', '已下单', '部分到货', '已满足', '待分配', '库存充足']

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    moldId: undefined,
    materialNo: undefined,
    materialName: undefined,
    purchaseStatus: undefined
  },
  rules: {
    moldId: [{ required: true, message: '请选择模具', trigger: 'change' }],
    materialId: [{ required: true, message: '请选择物料', trigger: 'change' }],
    quantity: [{ required: true, message: '需求数量不能为空', trigger: 'blur' }]
  }
})

const { form, queryParams, rules } = toRefs(data)
const formSourceType = ref('bom')
const isSteelRequirementForm = computed(() => false)
const isSteelRequirementPayload = computed(() => formSourceType.value === 'steel_requirement' || form.value.sourceType === 'steel_requirement')

const moldOptionMap = computed(() =>
  Object.fromEntries((moldOptions.value || []).map((item) => [String(item.id), item]))
)

const partOptionMap = computed(() =>
  Object.fromEntries((allPartOptions.value || []).map((item) => [String(item.id), item]))
)

const materialDemandRows = computed(() => mergeMaterialDemandRows({
  bomRows: detailRows.value,
  requirementRows: activeTab.value === 'demand' ? sharedDisplayRows.value : sharedRequirementRows.value,
  options: {
    moldMap: moldOptionMap.value,
    partMap: partOptionMap.value,
  }
}))

const demandTableRows = computed(() => materialDemandRows.value.map((row) => normalizeDemandDisplayRow(row)))

const filteredMaterialDemandRows = computed(() => {
  const rows = activeTab.value === 'demand' ? demandTableRows.value : materialDemandRows.value
  return rows.filter((row) => matchesDemandQuery(row))
})
const materialSummaryRows = computed(() => {
  if (!detailRows.value.length && summarySnapshotRows.value.length) {
    return summarySnapshotRows.value
  }
  return buildMaterialSummaryRows(filteredMaterialDemandRows.value)
})
const purchaseRows = computed(() => {
  if (!detailRows.value.length && purchaseSnapshotRows.value.length) {
    return purchaseSnapshotRows.value
  }
  return buildPurchaseProgressRows(filteredMaterialDemandRows.value)
})

const moldDemandTree = computed(() => buildMoldDemandTree(filteredMaterialDemandRows.value))

const expandedMoldTreeKeys = ref([])
const expandedBoardTreeKeys = ref([])
const moldDemandFlatRows = computed(() => buildMoldDemandFlatRows(moldDemandTree.value))

const summaryCardRows = computed(() => {
  if (activeTab.value === 'summary') {
    return materialSummaryRows.value
  }
  if (activeTab.value === 'purchase') {
    return purchaseRows.value
  }
  return filteredMaterialDemandRows.value
})

const summaryCards = computed(() => {
  const rows = summaryCardRows.value
  if (activeTab.value === 'demand') {
    const totalItems = rows.length
    const steelCount = rows.filter((item) => item.materialCategory === 'steel_plate').length
    const hardwareCount = rows.filter((item) => item.materialCategory === 'hardware_standard').length
    const auxiliaryCount = rows.filter((item) => item.materialCategory === 'auxiliary').length
    const unboundCount = rows.filter((item) => item.sourceType === 'steel_requirement' && !item.materialId).length
    return [
      { label: '当前物料需求数', value: totalItems, type: '' },
      { label: '钢料 / 五金', value: `${steelCount} / ${hardwareCount}`, type: 'primary' },
      { label: '辅料需求数', value: auxiliaryCount, type: 'primary' },
      { label: '未绑定本地钢料', value: unboundCount, type: 'danger' }
    ]
  }
  const totalItems = rows.length
  const shortageItems = rows.filter(item => Number(item.shortageQuantity || item.pendingPurchaseQuantity || 0) > 0).length
  const totalShortage = rows.reduce((sum, item) => sum + Number(item.shortageQuantity || item.pendingPurchaseQuantity || 0), 0)
  const purchasedItems = rows.filter(item => ['已请购', '已下单', '部分到货', '已满足'].includes(item.purchaseStatus)).length
  return [
    { label: '当前条目数', value: totalItems, type: '' },
    { label: '缺料条目数', value: shortageItems, type: 'danger' },
    { label: '已进入采购闭环', value: purchasedItems, type: 'primary' },
    { label: '总缺料数量', value: totalShortage.toFixed(3), type: 'danger' }
  ]
})

const sharedDisplayRows = computed(() => {
  const normalRows = []
  const sharedGroups = new Map()

  sharedRequirementRows.value.forEach((row) => {
    if (row.scopeType !== 'shared_group') {
      normalRows.push({
        ...row,
        displayPartCode: row.boardPartCode || '-',
        displayPartName: row.boardPartName || '-',
        isBoardRow: true
      })
      return
    }

    const linkedParts = normalizeLinkedParts(row.linkedParts || [])
    const groupKey = [
      row.moldId || row.mold_id || '',
      row.sourceJobId || row.source_job_id || '',
      row.sharedGroupCode || row.shared_group_code || '',
      row.boardPartCode || row.board_part_code || '',
      row.materialName || row.material_name || ''
    ].join('|')

    const existing = sharedGroups.get(groupKey)
    if (!existing) {
      sharedGroups.set(groupKey, {
        ...row,
        linkedParts
      })
      return
    }

    const mergedLinkedParts = mergeLinkedParts(existing.linkedParts || [], linkedParts)
    const currentQuantity = Number(row.quantity ?? 0)
    const existingQuantity = Number(existing.quantity ?? 0)
    const chosen = currentQuantity > existingQuantity ? row : existing
    sharedGroups.set(groupKey, {
      ...chosen,
      linkedParts: mergedLinkedParts
    })
  })

  const sharedRows = []
  Array.from(sharedGroups.values()).forEach((row) => {
    sharedRows.push({
      ...row,
      displayPartCode: row.boardPartCode || '-',
      displayPartName: row.boardPartName || '-',
      isBoardRow: true
    })

    getSharedFollowerParts(row).forEach((item) => {
      sharedRows.push({
        ...row,
        displayPartCode: item.partNo || item.sourcePartCode || '-',
        displayPartName: item.partName || item.sourcePartName || '-',
        isBoardRow: false
      })
    })
  })

  return [...normalRows, ...sharedRows]
})

const displayRequirementRows = computed(() => {
  const rows = []
  sharedRequirementRows.value.forEach((row) => {
    if (row.scopeType === 'shared_group') {
      const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : []
      if (!linkedParts.length) {
        rows.push({
          ...row,
          displayTypeLabel: '共料板',
          displayPartCode: '-',
          displayPartName: '-',
          isBoardRow: false
        })
        return
      }
      linkedParts.forEach((item) => {
        rows.push({
          ...row,
          displayTypeLabel: '共料板',
          displayPartCode: item.partNo || item.sourcePartCode || '-',
          displayPartName: item.partName || item.sourcePartName || '-',
          isBoardRow: (item.partNo || item.sourcePartCode || '').toUpperCase() === String(row.boardPartCode || '').toUpperCase()
        })
      })
      return
    }

    rows.push({
      ...row,
      displayTypeLabel: '独占料',
      displayPartCode: row.boardPartCode || '-',
      displayPartName: row.boardPartName || '-',
      isBoardRow: true
    })
  })
  return rows
})

function purchaseStatusTag(status) {
  return (
    {
      待采购: 'danger',
      已请购: 'warning',
      已下单: 'warning',
      部分到货: 'primary',
      已满足: 'success',
      待分配: 'info',
      库存充足: 'success'
    }[status] || 'info'
  )
}

function newForm() {
  return {
    id: undefined,
    moldId: undefined,
    partId: undefined,
    bomNo: undefined,
    materialId: undefined,
    materialNo: undefined,
    materialName: undefined,
    specification: undefined,
    materialSourceMode: 'existing',
    quantity: 1,
    unit: undefined,
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    materialCategory: undefined,
    materialCategoryLabel: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    weight: undefined,
    scopeType: undefined,
    scopeTypeLabel: undefined,
    boardPartCode: undefined,
    boardPartName: undefined,
    remark: undefined
  }
}

function buildViewSnapshot() {
  return {
    activeTab: activeTab.value,
    demandViewMode: demandViewMode.value,
    queryParams: {
      ...defaultQueryParams(),
      ...queryParams.value,
    },
  }
}

function isSameViewSnapshot(left, right) {
  return JSON.stringify(left || {}) === JSON.stringify(right || {})
}

function normalizeCachedMoldOptions(rows = []) {
  return rows.map((item) => ({
    id: item.id,
    moldNo: item.moldNo ?? item.mold_no,
    moldName: item.moldName ?? item.mold_name,
    projectId: item.projectId ?? item.project_id,
    projectNo: item.projectNo ?? item.project_no,
  }))
}

function normalizeCachedPartOptions(rows = []) {
  return rows.map((item) => ({
    id: item.id,
    moldId: item.moldId ?? item.mold_id,
    partNo: item.partNo ?? item.part_no,
    partName: item.partName ?? item.part_name,
  }))
}

function normalizeCachedMaterialOptions(rows = []) {
  return rows.map((item) => ({
    id: item.id,
    materialNo: item.materialNo ?? item.material_no,
    materialName: item.materialName ?? item.material_name,
    specification: item.specification,
    unit: item.unit,
    stockQuantity: item.stockQuantity ?? item.stock_quantity ?? 0,
  }))
}

function restoreReferenceState() {
  const cached = loadViewState(REFERENCE_CACHE_KEY, { maxAge: REFERENCE_CACHE_TTL })
  if (!cached) {
    return false
  }
  moldOptions.value = Array.isArray(cached.moldOptions) ? cached.moldOptions : []
  allPartOptions.value = Array.isArray(cached.allPartOptions) ? cached.allPartOptions : []
  materialOptions.value = Array.isArray(cached.materialOptions) ? cached.materialOptions : []
  return moldOptions.value.length > 0 || allPartOptions.value.length > 0 || materialOptions.value.length > 0
}

function persistReferenceState() {
  saveViewState(REFERENCE_CACHE_KEY, {
    moldOptions: normalizeCachedMoldOptions(moldOptions.value),
    allPartOptions: normalizeCachedPartOptions(allPartOptions.value),
    materialOptions: normalizeCachedMaterialOptions(materialOptions.value),
  })
}

function restoreViewState() {
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
  if (!cached) {
    return null
  }
  queryParams.value = {
    ...defaultQueryParams(),
    ...(cached.queryParams || {}),
  }
  activeTab.value = cached.activeTab || 'demand'
  demandViewMode.value = cached.demandViewMode || 'list'
  detailRows.value = Array.isArray(cached.detailRows) ? cached.detailRows : []
  sharedRequirementRows.value = Array.isArray(cached.sharedRequirementRows) ? cached.sharedRequirementRows : []
  summarySnapshotRows.value = Array.isArray(cached.summaryRows) ? cached.summaryRows : []
  purchaseSnapshotRows.value = Array.isArray(cached.purchaseRows) ? cached.purchaseRows : []
  total.value = Number(cached.total ?? 0)
  return buildViewSnapshot()
}

function persistViewState() {
  saveViewState(VIEW_CACHE_KEY, {
    activeTab: activeTab.value,
    demandViewMode: demandViewMode.value,
    queryParams: {
      ...defaultQueryParams(),
      ...queryParams.value,
    },
    total: total.value,
    detailRows: detailRows.value.length <= MAX_PERSIST_DETAIL_ROWS ? detailRows.value : [],
    sharedRequirementRows: sharedRequirementRows.value.length <= MAX_PERSIST_DETAIL_ROWS ? sharedRequirementRows.value : [],
    summaryRows: activeTab.value === 'summary' ? materialSummaryRows.value : [],
    purchaseRows: activeTab.value === 'purchase' ? purchaseRows.value : [],
  })
}

function rowsOf(response) {
  return Array.isArray(response?.rows) ? response.rows : []
}

function dataOf(response) {
  if (Array.isArray(response?.data)) {
    return response.data
  }
  return []
}

function detailOf(response) {
  if (!response || typeof response !== 'object') {
    return {}
  }
  if (response.data && typeof response.data === 'object' && !Array.isArray(response.data)) {
    return response.data
  }
  const {
    code,
    msg,
    success,
    time,
    pageNum,
    pageSize,
    total: _total,
    rows,
    data,
    ...detail
  } = response
  return detail
}

function toNumber(value) {
  const number = Number(value)
  return Number.isFinite(number) ? number : 0
}

function roundQuantity(value) {
  const number = toNumber(value)
  return Number(number.toFixed(3))
}

function textIncludes(value, keyword) {
  if (!keyword) {
    return true
  }
  return String(value ?? '').toLowerCase().includes(String(keyword).trim().toLowerCase())
}

function matchesDemandQuery(row = {}) {
  const moldId = queryParams.value.moldId
  if (moldId !== undefined && moldId !== null && moldId !== '' && String(row.moldId ?? '') !== String(moldId)) {
    return false
  }

  const materialNoKeyword = String(queryParams.value.materialNo ?? '').trim()
  if (
    materialNoKeyword &&
    ![
      row.materialNo,
      row.material_no,
      row.sharedGroupCode,
      row.shared_group_code,
      row.partNo,
      row.part_no,
    ].some((value) => textIncludes(value, materialNoKeyword))
  ) {
    return false
  }

  const materialNameKeyword = String(queryParams.value.materialName ?? '').trim()
  if (
    materialNameKeyword &&
    ![
      row.materialName,
      row.material_name,
      row.materialDisplay,
      row.partName,
      row.part_name,
    ].some((value) => textIncludes(value, materialNameKeyword))
  ) {
    return false
  }

  const purchaseStatus = String(queryParams.value.purchaseStatus ?? '').trim()
  if (purchaseStatus && String(row.purchaseStatus ?? '') !== purchaseStatus) {
    return false
  }

  return true
}

function mergePurchaseStatus(rows = []) {
  if (rows.some((row) => toNumber(row.shortageQuantity) > 0 && toNumber(row.pendingPurchaseQuantity) > 0)) {
    return '待采购'
  }
  if (rows.some((row) => row.purchaseStatus === '部分到货')) {
    return '部分到货'
  }
  if (rows.some((row) => row.purchaseStatus === '已下单' || toNumber(row.orderedQuantity) > 0)) {
    return '已下单'
  }
  if (rows.some((row) => row.purchaseStatus === '已请购' || toNumber(row.requestedQuantity) > 0)) {
    return '已请购'
  }
  if (rows.every((row) => toNumber(row.shortageQuantity) <= 0)) {
    return '库存充足'
  }
  return rows[0]?.purchaseStatus || '-'
}

function buildMaterialSummaryRows(rows = []) {
  const grouped = new Map()
  rows.forEach((row) => {
    const materialNo = row.materialNo || row.material_no || row.sharedGroupCode || '-'
    const materialName = row.materialDisplay || row.materialName || row.material_name || '-'
    const specification = row.sourceType === 'steel_requirement' ? row.dimensionText : row.specificationText
    const unit = row.unit || '-'
    const key = [row.materialCategory || '', materialNo, materialName, specification || '', unit].join('|')
    if (!grouped.has(key)) {
      grouped.set(key, {
        materialNo,
        materialName,
        specification: specification || '-',
        unit,
        materialCategory: row.materialCategory,
        materialCategoryLabel: row.materialCategoryLabel,
        moldSet: new Set(),
        partSet: new Set(),
        rows: [],
        totalQuantity: 0,
        stockQuantity: 0,
        assignedQuantity: 0,
        availableQuantity: 0,
        unassignedQuantity: 0,
        shortageQuantity: 0,
        allocatedQuantity: 0,
      })
    }
    const item = grouped.get(key)
    const moldKey = row.moldId ?? row.moldNo ?? row.moldName
    const partKey = row.partId ?? row.partNo ?? row.partName ?? row.sourceId
    if (moldKey !== undefined && moldKey !== null && moldKey !== '') {
      item.moldSet.add(String(moldKey))
    }
    if (partKey !== undefined && partKey !== null && partKey !== '') {
      item.partSet.add(String(partKey))
    }
    item.rows.push(row)
    item.totalQuantity += toNumber(row.quantity)
    item.stockQuantity += toNumber(row.stockQuantity)
    item.assignedQuantity += toNumber(row.assignedQuantity)
    item.availableQuantity += toNumber(row.availableQuantity)
    item.unassignedQuantity += toNumber(row.unassignedQuantity)
    item.shortageQuantity += toNumber(row.shortageQuantity)
    item.allocatedQuantity += toNumber(row.allocatedQuantity)
  })

  return Array.from(grouped.values()).map((item) => ({
    ...item,
    moldCount: item.moldSet.size,
    bomCount: item.partSet.size,
    totalQuantity: roundQuantity(item.totalQuantity),
    stockQuantity: roundQuantity(item.stockQuantity),
    assignedQuantity: roundQuantity(item.assignedQuantity),
    availableQuantity: roundQuantity(item.availableQuantity),
    unassignedQuantity: roundQuantity(item.unassignedQuantity),
    shortageQuantity: roundQuantity(item.shortageQuantity),
    allocatedQuantity: roundQuantity(item.allocatedQuantity),
    purchaseStatus: mergePurchaseStatus(item.rows),
  }))
}

function buildPurchaseProgressRows(rows = []) {
  return rows.map((row) => {
    const requestedQuantity = toNumber(row.requestedQuantity)
    const orderedQuantity = toNumber(row.orderedQuantity)
    const inboundQuantity = toNumber(row.inboundQuantity)
    const shortageQuantity = toNumber(row.shortageQuantity)
    const pendingPurchaseQuantity =
      row.pendingPurchaseQuantity !== undefined && row.pendingPurchaseQuantity !== null
        ? toNumber(row.pendingPurchaseQuantity)
        : Math.max(shortageQuantity - Math.max(requestedQuantity, orderedQuantity, inboundQuantity), 0)

    return {
      ...row,
      materialName: row.materialDisplay || row.materialName,
      materialNo: row.materialNo || row.material_no || row.sharedGroupCode || '-',
      requiredQuantity: row.quantity,
      requestedQuantity,
      orderedQuantity,
      inboundQuantity,
      shortageQuantity,
      pendingPurchaseQuantity: roundQuantity(pendingPurchaseQuantity),
    }
  })
}

function formatTreePartLabel(row = {}) {
  const partNo = formatPartNoDisplay(row)
  const partName = formatPartNameDisplay(row)
  if (partNo === '-' && partName === '-') {
    return '未绑定零件'
  }
  if (partNo === '-') {
    return partName
  }
  if (partName === '-') {
    return partNo
  }
  return `${partNo} / ${partName}`
}

function sharedRequirementTreeKey(row = {}) {
  return [
    row.moldId ?? row.mold_id ?? '',
    row.sourceJobId ?? row.source_job_id ?? '',
    row.sharedGroupCode ?? row.shared_group_code ?? '',
    row.boardPartCode ?? row.board_part_code ?? '',
    row.materialName ?? row.material_name ?? '',
    row.sourceId ?? row.id ?? '',
  ].join('|')
}

function resolveTreeDemandType(row = {}) {
  if (row.sourceType === 'bom') {
    return {
      type: 'standard',
      tag: '标准需求',
      tagType: 'primary',
    }
  }
  if (row.scopeType === 'shared_group') {
    return {
      type: 'shared-board',
      tag: '共料主板',
      tagType: 'warning',
    }
  }
  return {
    type: 'exclusive',
    tag: '独料',
    tagType: 'success',
  }
}

function buildBoardTreeNode(row = {}, index = 0) {
  const demandType = resolveTreeDemandType(row)
  return {
    id: `board:${row.sourceType || 'unknown'}:${row.sourceId ?? row.id ?? index}:${row.moldId ?? ''}:${row.displayPartCode || row.partNo || row.boardPartCode || index}`,
    type: demandType.type,
    label: formatTreePartLabel(row),
    tag: demandType.tag,
    tagType: demandType.tagType,
    countText: '',
    row,
    children: [],
  }
}

function buildFollowerTreeNode(row = {}, index = 0) {
  return {
    id: `follower:${row.sourceType || 'unknown'}:${row.sourceId ?? row.id ?? index}:${row.moldId ?? ''}:${row.displayPartCode || row.partNo || index}`,
    type: 'follower',
    label: formatTreePartLabel(row),
    tag: '拼料板',
    tagType: 'info',
    countText: '',
    row,
    children: [],
  }
}

function buildMoldDemandTree(rows = []) {
  const moldMap = new Map()
  const sharedBoardMap = new Map()
  const pendingFollowers = []

  const getMoldNode = (row = {}) => {
    const moldKey = String(row.moldId ?? row.mold_no ?? row.moldNo ?? row.moldName ?? 'unknown')
    if (!moldMap.has(moldKey)) {
      moldMap.set(moldKey, {
        id: `mold:${moldKey}`,
        type: 'mold',
        label: formatMoldDisplay(row),
        tag: '',
        tagType: '',
        countText: '',
        row,
        children: [],
      })
    }
    return moldMap.get(moldKey)
  }

  rows.forEach((row, index) => {
    if (isSharedFollowerRow(row)) {
      pendingFollowers.push({ row, index })
      return
    }

    const moldNode = getMoldNode(row)
    const boardNode = buildBoardTreeNode(row, index)
    moldNode.children.push(boardNode)
    if (row.scopeType === 'shared_group') {
      sharedBoardMap.set(sharedRequirementTreeKey(row), boardNode)
    }
  })

  pendingFollowers.forEach(({ row, index }) => {
    const key = sharedRequirementTreeKey(row)
    let boardNode = sharedBoardMap.get(key)
    if (!boardNode) {
      const moldNode = getMoldNode(row)
      const fallbackBoardRow = {
        ...row,
        displayPartCode: row.boardPartCode || row.displayPartCode,
        displayPartName: row.boardPartName || row.displayPartName,
        isBoardRow: true,
      }
      boardNode = buildBoardTreeNode(fallbackBoardRow, `fallback-${index}`)
      moldNode.children.push(boardNode)
      sharedBoardMap.set(key, boardNode)
    }
    boardNode.children.push(buildFollowerTreeNode(row, index))
    boardNode.countText = `${boardNode.children.length} 个拼料板`
  })

  return Array.from(moldMap.values())
    .map((node) => ({
      ...node,
      countText: `${node.children.length} 个需求`
    }))
    .filter((node) => node.children.length > 0)
}

function buildMoldDemandFlatRows(treeRows = []) {
  const rows = []
  const expandedMolds = new Set(expandedMoldTreeKeys.value)
  const expandedBoards = new Set(expandedBoardTreeKeys.value)

  treeRows.forEach((moldNode) => {
    rows.push(toTreeTableFlatRow(moldNode, 0))
    if (!expandedMolds.has(moldNode.id)) {
      return
    }
    ;(moldNode.children || []).forEach((boardNode) => {
      rows.push(toTreeTableFlatRow(boardNode, 1))
      if (!expandedBoards.has(boardNode.id)) {
        return
      }
      ;(boardNode.children || []).forEach((followerNode) => {
        rows.push(toTreeTableFlatRow(followerNode, 2))
      })
    })
  })

  return rows
}

function toTreeTableFlatRow(node = {}, level = 0) {
  const { children, ...row } = node
  return {
    ...row,
    level,
    childCount: Array.isArray(children) ? children.length : 0
  }
}

function treeTableHasChildren(node = {}) {
  return Number(node.childCount || 0) > 0
}

function treeTableIsExpanded(node = {}) {
  if (node.type === 'mold') {
    return expandedMoldTreeKeys.value.includes(node.id)
  }
  if (node.type === 'shared-board') {
    return expandedBoardTreeKeys.value.includes(node.id)
  }
  return false
}

function toggleTreeTableRow(node = {}) {
  if (!treeTableHasChildren(node)) {
    return
  }
  if (node.type === 'mold') {
    const keys = new Set(expandedMoldTreeKeys.value)
    if (keys.has(node.id)) {
      keys.delete(node.id)
    } else {
      keys.add(node.id)
    }
    expandedMoldTreeKeys.value = Array.from(keys)
    return
  }
  if (node.type === 'shared-board') {
    const keys = new Set(expandedBoardTreeKeys.value)
    if (keys.has(node.id)) {
      keys.delete(node.id)
    } else {
      keys.add(node.id)
    }
    expandedBoardTreeKeys.value = Array.from(keys)
  }
}

function treeTableDemandRow(node = {}) {
  return node.row || {}
}

function treeTableIsBusinessNode(node = {}) {
  return ['standard', 'exclusive', 'shared-board'].includes(node.type)
}

function treeTableIsPartNode(node = {}) {
  return ['standard', 'exclusive', 'shared-board', 'follower'].includes(node.type)
}

function treeTableMoldDisplay(node = {}) {
  return node.type === 'mold' ? node.label : ''
}

function treeTablePartNoDisplay(node = {}) {
  if (!treeTableIsPartNode(node)) {
    return ''
  }
  return formatPartNoDisplay(treeTableDemandRow(node))
}

function treeTablePartNameDisplay(node = {}) {
  if (!treeTableIsPartNode(node)) {
    return ''
  }
  return formatPartNameDisplay(treeTableDemandRow(node))
}

function treeTableDemandTypeDisplay(node = {}) {
  return treeTableIsPartNode(node) ? (node.tag || '') : ''
}

function treeTableDemandTypeClass(node = {}) {
  if (node.type === 'standard') {
    return 'is-standard'
  }
  if (node.type === 'shared-board') {
    return 'is-master'
  }
  if (node.type === 'follower') {
    return 'is-shared'
  }
  return 'is-exclusive'
}

function treeTableMaterialCategoryDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  return row.materialCategoryLabel || row.material_category_label || '-'
}

function treeTableMaterialDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  return row.materialDisplay || row.materialName || row.material_name || '-'
}

function treeTableDimensionDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  return row.sourceType === 'steel_requirement' ? (row.dimensionText || '-') : (row.specificationText || '-')
}

function treeTableQuantityDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  const quantity = row.quantityText ?? row.quantity
  return quantity !== undefined && quantity !== null && quantity !== '' ? quantity : '-'
}

function treeTableUnitDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  return treeTableDemandRow(node).unit || '-'
}

function treeTableStockDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  return row.stockQuantity ?? row.totalStockQuantity ?? row.total_stock_quantity ?? '-'
}

function treeTableAssignedDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  return row.assignedQuantity ?? row.allocatedQuantity ?? '-'
}

function treeTableAvailableDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  return treeTableDemandRow(node).availableQuantity ?? '-'
}

function treeTableUnassignedDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  return treeTableDemandRow(node).unassignedQuantity ?? '-'
}

function treeTableShortageDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  const row = treeTableDemandRow(node)
  return row.shortageQuantity ?? '-'
}

function treeTableShortageClass(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return ''
  }
  return Number(treeTableDemandRow(node).shortageQuantity || 0) > 0 ? 'text-danger' : 'text-success'
}

function treeTablePurchaseStatusDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  return treeTableDemandRow(node).purchaseStatus || '-'
}

function treeTableExpectedDateDisplay(node = {}) {
  if (!treeTableIsBusinessNode(node)) {
    return '-'
  }
  return parseTime(treeTableDemandRow(node).expectedDate, '{y}-{m}-{d}') || '-'
}

function treeTableIsActionable(node = {}) {
  const row = treeTableDemandRow(node)
  return ['bom', 'steel_requirement'].includes(row.sourceType)
}

function treeTableRowClassName({ row } = {}) {
  if (row?.type === 'mold') {
    return 'bom-tree-table-row is-mold'
  }
  if (row?.type === 'shared-board') {
    return 'bom-tree-table-row is-shared-board'
  }
  if (row?.type === 'standard') {
    return 'bom-tree-table-row is-standard'
  }
  if (row?.type === 'follower') {
    return 'bom-tree-table-row is-follower'
  }
  return 'bom-tree-table-row'
}

function formatMoldDisplay(row = {}) {
  return row.moldNo || row.mold_no || row.moldName || row.mold_name || '-'
}

function formatPartNoDisplay(row = {}) {
  return row.displayPartCode || row.partNo || row.part_no || '-'
}

function formatPartNameDisplay(row = {}) {
  return row.displayPartName || row.partName || row.part_name || '-'
}

function findPartOption(row = {}, moldId) {
  const partId = row.partId ?? row.part_id
  if (partId !== undefined && partId !== null && partId !== '') {
    return partOptionMap.value[String(partId)] || {}
  }

  const partNo = String(row.partNo ?? row.part_no ?? '').trim()
  const partName = String(row.partName ?? row.part_name ?? '').trim()
  const normalizedMoldId = moldId !== undefined && moldId !== null && moldId !== '' ? String(moldId) : ''

  return (allPartOptions.value || []).find((item) => {
    const itemMoldId = String(item.moldId ?? item.mold_id ?? '')
    if (normalizedMoldId && itemMoldId && itemMoldId !== normalizedMoldId) {
      return false
    }
    if (partNo && String(item.partNo ?? item.part_no ?? '').trim() === partNo) {
      return true
    }
    if (partName && String(item.partName ?? item.part_name ?? '').trim() === partName) {
      return true
    }
    return false
  }) || {}
}

function normalizeBomDetailRow(row = {}) {
  const moldId = row.moldId ?? row.mold_id ?? queryParams.value.moldId
  const moldMeta = moldOptionMap.value[String(moldId ?? '')] || {}
  const partMeta = findPartOption(row, moldId)
  const partId = row.partId ?? row.part_id ?? partMeta.id

  return enrichProcurementCategory({
    ...row,
    moldId,
    moldNo: row.moldNo ?? row.mold_no ?? moldMeta.moldNo ?? moldMeta.mold_no,
    moldName: row.moldName ?? row.mold_name ?? moldMeta.moldName ?? moldMeta.mold_name,
    partId,
    partNo: row.partNo ?? row.part_no ?? partMeta.partNo ?? partMeta.part_no,
    partName: row.partName ?? row.part_name ?? partMeta.partName ?? partMeta.part_name
  }, 'hardware_standard')
}

function isBomRowMissingRelation(row = {}) {
  const moldText = row.moldNo ?? row.mold_no ?? row.moldName ?? row.mold_name
  const partNoText = row.partNo ?? row.part_no
  const partNameText = row.partName ?? row.part_name
  return !moldText || (!partNoText && !partNameText)
}

async function hydrateIncompleteBomRows(rows = []) {
  const fallbackRows = await Promise.all(
    rows.map(async (row) => {
      if (!row?.id || !isBomRowMissingRelation(row)) {
        return row
      }

      try {
        const response = await getBom(row.id)
        return {
          ...row,
          ...detailOf(response),
        }
      } catch (error) {
        return row
      }
    })
  )

  return fallbackRows
}

async function getMoldOptions() {
  const response = await listMold({ pageNum: 1, pageSize: 1000 })
  moldOptions.value = rowsOf(response)
}

async function getBomExportContractOptions() {
  if (bomExportContractOptions.value.length) {
    return
  }
  bomExportContractLoading.value = true
  try {
    const response = await listContract({ pageNum: 1, pageSize: 5000 })
    const seen = new Set()
    bomExportContractOptions.value = rowsOf(response).filter((item) => {
      const contractNo = normalizeText(item.contractNo ?? item.contract_no)
      if (!contractNo || seen.has(contractNo)) {
        return false
      }
      seen.add(contractNo)
      return true
    })
  } finally {
    bomExportContractLoading.value = false
  }
}

async function getBomExportProjectOptions(contractNo) {
  const normalizedContractNo = normalizeText(contractNo)
  if (!normalizedContractNo) {
    bomExportProjectOptions.value = []
    return
  }
  bomExportProjectLoading.value = true
  try {
    const response = await listProject({
      pageNum: 1,
      pageSize: 5000,
      contractNo: normalizedContractNo,
    })
    bomExportProjectOptions.value = rowsOf(response).filter(
      (item) => normalizeText(item.contractNo ?? item.contract_no) === normalizedContractNo
    )
  } finally {
    bomExportProjectLoading.value = false
  }
}

async function getBomExportMoldOptions(projectId) {
  const normalizedProjectId = normalizeId(projectId)
  if (!normalizedProjectId) {
    bomExportMoldOptions.value = []
    return
  }
  bomExportMoldLoading.value = true
  try {
    const response = await listMold({
      pageNum: 1,
      pageSize: 5000,
      projectId,
    })
    bomExportMoldOptions.value = rowsOf(response).filter(
      (item) => normalizeId(item.projectId ?? item.project_id) === normalizedProjectId
    )
  } finally {
    bomExportMoldLoading.value = false
  }
}

async function getPartOptions() {
  const response = await listPart({ pageNum: 1, pageSize: 5000 })
  allPartOptions.value = rowsOf(response)
}

async function getMaterialOptions(moldId) {
  const response = await listMaterial({
    pageNum: 1,
    pageSize: 2000,
    status: "active",
    ...(moldId ? { moldId } : {})
  })
  materialOptions.value = rowsOf(response)
}

async function getDetailList() {
  loading.value = true
  try {
    const response = await listBom(queryParams.value)
    const hydratedRows = await hydrateIncompleteBomRows(rowsOf(response))
    detailRows.value = hydratedRows.map((row) => normalizeBomDetailRow(row))
    summarySnapshotRows.value = []
    purchaseSnapshotRows.value = []
    total.value = Number(response?.total || 0)
  } finally {
    loading.value = false
  }
}

async function getAllDetailList() {
  loading.value = true
  try {
    const response = await listBom({
      ...queryParams.value,
      pageNum: 1,
      pageSize: 10000,
    })
    const hydratedRows = await hydrateIncompleteBomRows(rowsOf(response))
    detailRows.value = hydratedRows.map((row) => normalizeBomDetailRow(row))
    summarySnapshotRows.value = []
    purchaseSnapshotRows.value = []
  } finally {
    loading.value = false
  }
}

async function getSharedRequirementList() {
  loading.value = true
  try {
    const response = await listMaterialRequirement({
      moldId: queryParams.value.moldId,
      materialName: queryParams.value.materialName,
      sharedGroupCode: queryParams.value.materialNo
    })
    sharedRequirementRows.value = normalizeSharedRequirementRows(dataOf(response))
  } finally {
    loading.value = false
  }
}

async function loadActiveTab() {
  if (activeTab.value === 'demand') {
    const loadDetailRows = demandViewMode.value === 'moldTree' ? getAllDetailList : getDetailList
    await Promise.all([loadDetailRows(), getSharedRequirementList()])
    persistViewState()
    return
  }
  await Promise.all([getAllDetailList(), getSharedRequirementList()])
  persistViewState()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  ids.value = selection.map(item => item.sourceId ?? item.id)
  single.value = selection.length !== 1
  multiple.value = !selection.length
}

function isDemandRowSelectable(row = {}) {
  return ['bom', 'steel_requirement'].includes(row.sourceType)
}

function normalizeText(value) {
  return value === undefined || value === null ? '' : String(value).trim()
}

function normalizeId(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const next = Number(value)
  return Number.isNaN(next) ? value : next
}

function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => normalizeId(item.id) === normalizeId(materialId))
  if (!selected) {
    return
  }
  form.value.materialId = normalizeId(selected.id)
  form.value.bomNo = selected.materialNo ?? selected.material_no ?? form.value.bomNo
  form.value.materialNo = selected.materialNo ?? selected.material_no
  form.value.materialName = selected.materialName ?? selected.material_name
  form.value.specification = selected.specification
  form.value.unit = selected.unit
  form.value.stockQuantity = selected.stockQuantity || 0
}

function handleMaterialSourceModeChange(mode) {
  if (mode === 'new') {
    form.value.materialId = undefined
    form.value.materialNo = undefined
    form.value.stockQuantity = 0
    return
  }
  form.value.materialId = undefined
  form.value.stockQuantity = 0
}

function formatPartOptionLabel(item = {}) {
  return `${item.partNo || '-'} / ${item.partName || '-'}`
}

function materialOptionLabel(item = {}) {
  const materialNo = item.materialNo || item.material_no || '-'
  const materialName = item.materialName || item.material_name || '-'
  const specification = String(item.specification || '').trim()
  const unit = String(item.unit || '').trim()
  return [materialNo, materialName, specification, unit].filter(Boolean).join(' | ')
}

function materialOptionOwner(item = {}) {
  const partCode = String(item.boardPartCode || item.board_part_code || '').trim()
  const partName = String(item.boardPartName || item.board_part_name || '').trim()
  if (!partCode && !partName) {
    return '未绑定零件'
  }
  return [partCode, partName].filter(Boolean).join(' ')
}

async function handleMoldChange(moldId) {
  const normalizedMoldId = normalizeId(moldId)
  currentPartOptions.value = normalizedMoldId
    ? allPartOptions.value.filter(item => normalizeId(item.moldId) === normalizedMoldId)
    : []
  if (form.value.partId && !currentPartOptions.value.find(item => normalizeId(item.id) === normalizeId(form.value.partId))) {
    form.value.partId = undefined
  }
  await getMaterialOptions(normalizedMoldId)
}

function reset() {
  form.value = newForm()
  formSourceType.value = 'bom'
  currentPartOptions.value = []
  proxy?.resetForm('bomRef')
}

async function handleAdd() {
  reset()
  formSourceType.value = 'bom'
  if (queryParams.value.moldId) {
    form.value.moldId = queryParams.value.moldId
    await handleMoldChange(form.value.moldId)
  }
  open.value = true
  title.value = '新增物料需求'
}

function buildSteelRequirementForm(row = {}, detail = {}) {
  const source = { ...row, ...detail }
  return {
    ...newForm(),
    ...source,
    id: source.id ?? row.sourceId,
    sourceType: 'steel_requirement',
    moldId: normalizeId(source.moldId ?? source.mold_id),
    moldNo: source.moldNo ?? source.mold_no,
    moldName: source.moldName ?? source.mold_name,
    partId: normalizeId(source.partId ?? source.part_id),
    partNo: source.partNo ?? source.part_no,
    partName: source.partName ?? source.part_name,
    materialId: normalizeId(source.materialId ?? source.material_id),
    materialSourceMode: source.materialId ?? source.material_id ? 'existing' : 'new',
    bomNo: source.materialNo ?? source.material_no ?? source.boardPartCode ?? '',
    materialNo: source.materialNo ?? source.material_no,
    scopeType: source.scopeType ?? source.scope_type,
    scopeTypeLabel: source.scopeTypeLabel ?? demandTypeBadgeLabel({ sourceType: 'steel_requirement', scopeType: source.scopeType ?? source.scope_type }),
    boardPartCode: source.boardPartCode ?? source.board_part_code ?? source.partNo ?? source.part_no,
    boardPartName: source.boardPartName ?? source.board_part_name ?? source.partName ?? source.part_name,
    materialName: source.materialName ?? source.material_name ?? source.materialDisplay,
    materialCategory: source.materialCategory ?? source.material_category,
    materialCategoryLabel: source.materialCategoryLabel ?? source.categoryLabel ?? source.procurementCategoryLabel,
    unit: source.unit || 'KG',
    quantity: source.quantity ?? source.requiredQuantity ?? source.required_quantity ?? 1,
    stockQuantity: source.stockQuantity ?? source.stock_quantity ?? 0,
    expectedDate: source.expectedDate ?? source.expected_date,
    isPurchased: source.isPurchased ?? source.is_purchased ?? 0,
    length: source.length,
    width: source.width,
    height: source.height,
    weight: source.weight,
    remark: source.remark,
  }
}

function buildRequirementBomForm(row = {}, detail = {}) {
  const source = { ...row, ...detail }
  const materialId = normalizeId(source.materialId ?? source.material_id)
  return {
    ...newForm(),
    ...source,
    id: source.id ?? row.sourceId,
    sourceType: 'steel_requirement',
    moldId: normalizeId(source.moldId ?? source.mold_id),
    moldNo: source.moldNo ?? source.mold_no,
    moldName: source.moldName ?? source.mold_name,
    partId: normalizeId(source.partId ?? source.part_id),
    partNo: source.partNo ?? source.part_no,
    partName: source.partName ?? source.part_name,
    materialId,
    materialSourceMode: materialId ? 'existing' : 'new',
    bomNo: source.materialNo ?? source.material_no ?? source.boardPartCode ?? '',
    materialNo: source.materialNo ?? source.material_no,
    scopeType: source.scopeType ?? source.scope_type,
    boardPartCode: source.boardPartCode ?? source.board_part_code ?? source.partNo ?? source.part_no,
    boardPartName: source.boardPartName ?? source.board_part_name ?? source.partName ?? source.part_name,
    materialName: source.materialName ?? source.material_name ?? source.materialDisplay,
    specification: source.materialSpecification ?? source.material_specification ?? '',
    unit: source.unit || 'PCS',
    quantity: source.quantity ?? source.requiredQuantity ?? source.required_quantity ?? 1,
    stockQuantity: source.stockQuantity ?? source.stock_quantity ?? 0,
    expectedDate: source.expectedDate ?? source.expected_date,
    isPurchased: source.isPurchased ?? source.is_purchased ?? 0,
    length: source.length,
    width: source.width,
    height: source.height,
    weight: source.weight,
    remark: source.remark,
  }
}

function matchesRequirementSelection(selected = {}, detail = {}) {
  if (!detail || (!detail.id && !detail.boardPartCode && !detail.partId && !detail.moldId)) {
    return false
  }
  const selectedMoldId = normalizeId(selected.moldId ?? selected.mold_id)
  const detailMoldId = normalizeId(detail.moldId ?? detail.mold_id)
  if (selectedMoldId && detailMoldId && selectedMoldId !== detailMoldId) {
    return false
  }
  const selectedPartId = normalizeId(selected.partId ?? selected.part_id)
  const detailPartId = normalizeId(detail.partId ?? detail.part_id)
  if (selectedPartId && detailPartId && selectedPartId !== detailPartId) {
    return false
  }
  const selectedPartNo = String(selected.partNo ?? selected.part_no ?? selected.displayPartCode ?? '').trim().toUpperCase()
  const detailPartNo = String(detail.partNo ?? detail.part_no ?? detail.boardPartCode ?? '').trim().toUpperCase()
  if (selectedPartNo && detailPartNo && selectedPartNo !== detailPartNo) {
    return false
  }
  return true
}

async function handleUpdate(row) {
  const selected = row || selectedRows.value[0]
  let rowSourceType = selected?.sourceType
  if (!rowSourceType) {
    rowSourceType = selected?.scopeType || selected?.boardPartCode || selected?.boardPartName ? 'steel_requirement' : 'bom'
  }
  const rowId = selected?.sourceId ?? selected?.id ?? ids.value[0]
  if (!rowId) {
    return
  }
  reset()
  let requirementDetail = {}
  try {
    const requirementResponse = await getMaterialRequirement(rowId)
    requirementDetail = detailOf(requirementResponse)
  } catch (error) {
    requirementDetail = {}
  }
  if (matchesRequirementSelection(selected, requirementDetail)) {
    rowSourceType = 'steel_requirement'
    formSourceType.value = rowSourceType
    form.value = buildRequirementBomForm(selected, requirementDetail)
    await handleMoldChange(form.value.moldId)
    if (form.value.materialSourceMode === 'existing' && form.value.materialId) {
      handleMaterialChange(form.value.materialId)
    }
  } else {
    formSourceType.value = 'bom'
    const response = await getBom(rowId)
    const detail = detailOf(response)
    form.value = {
      ...newForm(),
      ...detail,
      moldId: normalizeId(detail.moldId ?? detail.mold_id),
      partId: normalizeId(detail.partId ?? detail.part_id),
      materialId: normalizeId(detail.materialId ?? detail.material_id),
      bomNo: detail.bomNo ?? detail.bom_no,
      materialNo: detail.materialNo ?? detail.material_no,
      materialSourceMode: detail.materialId ?? detail.material_id ? 'existing' : 'new',
    }
    await handleMoldChange(form.value.moldId)
    if (form.value.materialSourceMode === 'existing' && form.value.materialId) {
      handleMaterialChange(form.value.materialId)
    }
  }
  open.value = true
  title.value = rowSourceType === 'steel_requirement' ? '修改钢料需求' : '修改物料需求'
}

function validateBomPayload() {
  if ((form.value.materialSourceMode || 'existing') === 'existing') {
    if (!form.value.materialId) {
      ElMessage.warning('请选择已有物料')
      return false
    }
    return true
  }
  if (!String(form.value.materialName || '').trim()) {
    ElMessage.warning('请输入物料名称')
    return false
  }
  if (!String(form.value.unit || '').trim()) {
    ElMessage.warning('请输入单位')
    return false
  }
  return true
}

async function submitForm() {
  await bomRef.value?.validate()
  if (!validateBomPayload()) {
    return
  }
  if (isSteelRequirementPayload.value) {
    if (form.value.materialSourceMode === 'existing' && form.value.materialId) {
      await addBom({
        bomNo: form.value.bomNo,
        moldId: form.value.moldId,
        partId: form.value.partId,
        materialId: form.value.materialId,
        materialNo: form.value.bomNo,
        materialName: form.value.materialName,
        specification: form.value.specification,
        quantity: form.value.quantity,
        unit: form.value.unit,
        stockQuantity: form.value.stockQuantity,
        isPurchased: form.value.isPurchased,
        expectedDate: form.value.expectedDate,
        remark: form.value.remark,
      })
      await delMaterialRequirement(form.value.id)
    } else {
      await updateMaterialRequirement({
        id: form.value.id,
        moldId: form.value.moldId,
        partId: form.value.partId,
        scopeType: form.value.scopeType ?? 'part',
        materialId: form.value.materialId,
        materialNo: form.value.bomNo,
        materialName: form.value.materialName,
        materialCategory: 'steel_plate',
        length: form.value.length,
        width: form.value.width,
        height: form.value.height,
        quantity: form.value.quantity,
        unit: form.value.unit,
        remark: form.value.remark,
      })
    }
    ElMessage.success('修改成功')
    open.value = false
    await loadActiveTab()
    return
    await updateMaterialRequirement({
      id: form.value.id,
      materialName: form.value.materialName,
      materialCategory: form.value.materialCategory,
      length: form.value.length,
      width: form.value.width,
      height: form.value.height,
      weight: form.value.weight,
      quantity: form.value.quantity,
      unit: form.value.unit,
      remark: form.value.remark,
    })
    ElMessage.success('修改成功')
  } else if (form.value.id) {
    await updateBom({
      ...form.value,
      materialNo: form.value.bomNo,
    })
    ElMessage.success('修改成功')
  } else {
    await addBom({
      ...form.value,
      materialNo: form.value.bomNo,
    })
    ElMessage.success('新增成功')
  }
  open.value = false
  await loadActiveTab()
}

function cancel() {
  open.value = false
  reset()
}

function selectedMoldOption(moldId = queryParams.value.moldId) {
  const normalizedMoldId = normalizeId(moldId)
  return moldOptions.value.find(item => normalizeId(item.id) === normalizedMoldId)
}

function selectedExportMoldOption(moldId = bomExportForm.moldId) {
  const normalizedMoldId = normalizeId(moldId)
  return bomExportMoldOptions.value.find(item => normalizeId(item.id) === normalizedMoldId)
    || moldOptions.value.find(item => normalizeId(item.id) === normalizedMoldId)
}

function requireSelectedMold(moldId = queryParams.value.moldId) {
  const mold = selectedMoldOption(moldId)
  if (!mold) {
    ElMessage.warning('请先选择模具')
    return null
  }
  return mold
}

function formatContractOptionLabel(item = {}) {
  const contractNo = item.contractNo || item.contract_no || ''
  const contractName = item.contractName || item.contract_name || ''
  return contractName && contractName !== contractNo ? `${contractNo} - ${contractName}` : contractNo
}

function formatProjectOptionLabel(item = {}) {
  const projectNo = item.projectNo || item.project_no || ''
  const projectName = item.projectName || item.project_name || ''
  return projectName && projectName !== projectNo ? `${projectNo} - ${projectName}` : projectNo
}

function formatMoldOptionLabel(item = {}) {
  const moldNo = item.moldNo || item.mold_no || ''
  const moldName = item.moldName || item.mold_name || ''
  return moldName && moldName !== moldNo ? `${moldNo} - ${moldName}` : moldNo
}

async function handleBomExportContractChange(contractNo) {
  bomExportForm.projectId = undefined
  bomExportForm.moldId = undefined
  bomExportMoldOptions.value = []
  await getBomExportProjectOptions(contractNo)
}

async function handleBomExportProjectChange(projectId) {
  bomExportForm.moldId = undefined
  await getBomExportMoldOptions(projectId)
}

async function resolveBomExportMoldSelection(moldId) {
  const selected = selectedExportMoldOption(moldId)
  if (selected && (selected.projectId || selected.project_id)) {
    return selected
  }
  const normalizedMoldId = normalizeId(moldId)
  if (!normalizedMoldId) {
    return null
  }
  try {
    const response = await getMold(normalizedMoldId)
    return detailOf(response)
  } catch (error) {
    return selected || null
  }
}

async function openBomExportDialog() {
  bomExportForm.contractNo = undefined
  bomExportForm.projectId = undefined
  bomExportForm.moldId = undefined
  bomExportProjectOptions.value = []
  bomExportMoldOptions.value = []
  bomExportOpen.value = true
  await getBomExportContractOptions()
  const initialMoldId = normalizeId(queryParams.value.moldId)
  if (!initialMoldId) {
    return
  }
  const mold = await resolveBomExportMoldSelection(initialMoldId)
  const moldProjectId = normalizeId(mold?.projectId ?? mold?.project_id)
  if (!moldProjectId) {
    bomExportForm.moldId = initialMoldId
    return
  }
  let contractNo = normalizeText(mold?.contractNo ?? mold?.contract_no)
  if (!contractNo) {
    try {
      const projectResponse = await getProject(moldProjectId)
      const project = detailOf(projectResponse)
      contractNo = normalizeText(project?.contractNo ?? project?.contract_no)
    } catch (error) {
      contractNo = ''
    }
  }
  if (contractNo) {
    bomExportForm.contractNo = contractNo
    await getBomExportProjectOptions(contractNo)
  }
  bomExportForm.projectId = moldProjectId
  await getBomExportMoldOptions(moldProjectId)
  bomExportForm.moldId = normalizeId(mold?.id ?? initialMoldId)
}

function cancelBomExport() {
  bomExportOpen.value = false
}

async function submitBomExport() {
  const mold = selectedExportMoldOption(bomExportForm.moldId) || await resolveBomExportMoldSelection(bomExportForm.moldId)
  if (!mold) {
    ElMessage.warning('请先选择模具')
    return
  }
  const moldLabel = mold.moldNo || mold.mold_no || mold.moldName || mold.mold_name || mold.id
  bomExportLoading.value = true
  try {
    await exportBomByMold(
      { moldId: mold.id },
      `BOM工艺清单_${moldLabel}_${parseTime(new Date(), '{y}{m}{d}{h}{i}')}.xlsx`
    )
    bomExportOpen.value = false
  } finally {
    bomExportLoading.value = false
  }
}

function openBomImportDialog() {
  bomImportForm.moldId = queryParams.value.moldId
  bomImportFile.value = null
  bomImportUploadRef.value?.clearFiles()
  bomImportOpen.value = true
}

function handleBomImportFileChange(uploadFile) {
  bomImportFile.value = uploadFile?.raw || null
}

function handleBomImportFileRemove() {
  bomImportFile.value = null
}

function cancelBomImport() {
  bomImportOpen.value = false
  bomImportFile.value = null
  bomImportUploadRef.value?.clearFiles()
}

async function submitBomImport() {
  const mold = requireSelectedMold(bomImportForm.moldId)
  if (!mold) {
    return
  }
  if (!bomImportFile.value) {
    ElMessage.warning('请选择需要导入的Excel文件')
    return
  }
  const formData = new FormData()
  formData.append('moldId', mold.id)
  formData.append('file', bomImportFile.value)
  bomImportLoading.value = true
  try {
    const response = await importBomByMold(formData)
    const data = response?.data || {}
    ElMessage.success(response?.msg || `导入成功：新增${data.created || 0}条，更新${data.updated || 0}条`)
    queryParams.value.moldId = mold.id
    bomImportOpen.value = false
    bomImportFile.value = null
    bomImportUploadRef.value?.clearFiles()
    await loadActiveTab()
  } finally {
    bomImportLoading.value = false
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1
  loadActiveTab()
}

function resetQuery() {
  proxy.resetForm('queryRef')
  handleQuery()
}

function handleTabChange() {
  ids.value = []
  selectedRows.value = []
  single.value = true
  multiple.value = true
  loadActiveTab()
}

function handleDemandViewModeChange() {
  ids.value = []
  selectedRows.value = []
  single.value = true
  multiple.value = true
  loadActiveTab()
}

function formatRequirementDimension(row = {}) {
  const values = [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '')
  if (!values.length) {
    return '-'
  }
  return values.join(' × ')
}

function demandTypeBadgeLabel(row = {}) {
  if (row.sourceType === 'bom') {
    return '标准需求'
  }
  if (row.scopeType === 'shared_group') {
    return isSharedBoardRow(row) ? '主板' : '共料板'
  }
  return '独占料'
}

function demandTypeBadgeClass(row = {}) {
  if (row.sourceType === 'bom') {
    return 'is-standard'
  }
  if (row.scopeType === 'shared_group') {
    return isSharedBoardRow(row) ? 'is-master' : 'is-shared'
  }
  return 'is-exclusive'
}

function isSharedBoardRow(row = {}) {
  if (row.scopeType !== 'shared_group') {
    return false
  }
  const displayPartCode = String(row.displayPartCode || '').trim().toUpperCase()
  const boardPartCode = String(row.boardPartCode || '').trim().toUpperCase()
  return Boolean(displayPartCode) && Boolean(boardPartCode) && displayPartCode === boardPartCode
}

function isSharedFollowerRow(row = {}) {
  return row.scopeType === 'shared_group' && !isSharedBoardRow(row)
}

function getSharedFollowerParts(row = {}) {
  const boardPartCode = String(row.boardPartCode || '').trim().toUpperCase()
  return normalizeLinkedParts(row.linkedParts || row.linked_parts || []).filter((item) => {
    const partCode = String(item.partNo || item.sourcePartCode || '').trim().toUpperCase()
    const partName = String(item.partName || item.sourcePartName || '').trim()
    if (!partCode && !partName) {
      return false
    }
    return !boardPartCode || partCode !== boardPartCode
  })
}

function showDemandBusinessFields(row = {}) {
  return !isSharedFollowerRow(row)
}

function demandDisplayValue(row = {}, value, fallback = '') {
  return showDemandBusinessFields(row) ? (value ?? fallback) : fallback
}

function demandQuantityClass(row = {}, value) {
  if (!showDemandBusinessFields(row)) {
    return ''
  }
  return Number(value || 0) > 0 ? 'text-danger' : 'text-success'
}

function normalizeDemandDisplayRow(row = {}) {
  if (!isSharedFollowerRow(row)) {
    return row
  }
  return {
    ...row,
    materialDisplay: '',
    dimensionText: '',
    specificationText: '',
    quantityText: '',
    unit: '',
    stockQuantity: '',
    assignedQuantity: '',
    allocatedQuantity: '',
    availableQuantity: '',
    unassignedQuantity: '',
    shortageQuantity: '',
    purchaseStatus: '',
    expectedDate: '',
  }
}

function normalizeSharedRequirementRows(rows = []) {
  const partRows = rows
    .filter((row) => row.scopeType !== 'shared_group')
    .map((row) => enrichProcurementCategory({
      ...row,
      linkedParts: normalizeLinkedParts(row.linkedParts || [])
    }, 'steel_plate'))
  const grouped = new Map()

  rows
    .filter((row) => row.scopeType === 'shared_group')
    .forEach((row) => {
    const normalizedLinkedParts = normalizeLinkedParts(row.linkedParts || [])
    const firstLinkedPart = normalizedLinkedParts[0] || {}
    const key = [
      row.id || '',
      row.sourceJobId || '',
      row.sharedGroupCode || '',
      row.partId || firstLinkedPart.partId || firstLinkedPart.id || '',
      firstLinkedPart.partNo || firstLinkedPart.sourcePartCode || '',
      row.boardPartCode || row.sharedGroupCode || ''
    ].join('|')

    const existing = grouped.get(key)
    if (!existing) {
      grouped.set(key, {
        ...enrichProcurementCategory(row, 'steel_plate'),
        linkedParts: normalizedLinkedParts
      })
      return
    }

    const existingScore = scoreSharedRequirementRow(existing)
    const nextScore = scoreSharedRequirementRow(row)
    const mergedLinkedParts = mergeLinkedParts(existing.linkedParts || [], row.linkedParts || [])

    if (nextScore > existingScore) {
      grouped.set(key, {
        ...enrichProcurementCategory(row, 'steel_plate'),
        linkedParts: mergedLinkedParts
      })
      return
    }

    grouped.set(key, {
      ...existing,
      linkedParts: mergedLinkedParts
    })
    })

  return [...partRows, ...Array.from(grouped.values())]
}

function scoreSharedRequirementRow(row = {}) {
  let score = 0
  if (row.moldNo || row.moldName) score += 1
  if (row.boardPartName) score += 1
  if (row.materialName) score += 1
  if (row.length !== undefined && row.length !== null && row.length !== '') score += 1
  if (row.width !== undefined && row.width !== null && row.width !== '') score += 1
  if (row.height !== undefined && row.height !== null && row.height !== '') score += 1
  if (row.weight !== undefined && row.weight !== null && row.weight !== '') score += 1
  return score
}

function normalizeLinkedParts(rows = []) {
  return mergeLinkedParts([], rows)
}

function mergeLinkedParts(left = [], right = []) {
  const map = new Map()
  ;[...left, ...right].forEach((item) => {
    const key = [
      item.partId ?? item.id ?? '',
      item.partNo || item.sourcePartCode || '',
      item.partName || item.sourcePartName || ''
    ].join('|')
    if (!map.has(key)) {
      map.set(key, item)
    }
  })
  return Array.from(map.values())
}

function handleDelete(row) {
  const rows = row && row.sourceType ? [row] : selectedRows.value
  if (!rows.length) {
    ElMessage.warning('请先勾选需要删除的记录')
    return
  }
  const bomIds = rows
    .filter((item) => item.sourceType === 'bom')
    .map((item) => item.sourceId ?? item.id)
    .filter((item) => item !== undefined && item !== null && item !== '')
  const requirementIds = rows
    .filter((item) => item.sourceType === 'steel_requirement')
    .map((item) => item.sourceId ?? item.id)
    .filter((item) => item !== undefined && item !== null && item !== '')
  if (!bomIds.length && !requirementIds.length) {
    ElMessage.warning('当前勾选记录缺少可删除的来源ID')
    return
  }
  const label = row?.materialName || row?.materialDisplay || row?.bomNo || row?.id || `${rows.length} 条记录`
  ElMessageBox.confirm(`是否确认删除“${label}”？`, '系统提示', { type: 'warning' })
    .then(async () => {
      if (bomIds.length) {
        await delBom(bomIds.join(','))
      }
      if (requirementIds.length) {
        await delMaterialRequirement(requirementIds.join(','))
      }
    })
    .then(async () => {
      ElMessage.success('删除成功')
      await loadActiveTab()
    })
    .catch((error) => {
      if (error === 'cancel' || error === 'close') {
        return
      }
      ElMessage.error(error?.message || error?.msg || '删除失败')
    })
}

function applyRouteQuery() {
  const moldId = route.query?.moldId
  const activeTabQuery = route.query?.activeTab
  const purchaseStatus = route.query?.purchaseStatus

  if (moldId !== undefined && moldId !== null && moldId !== '') {
    queryParams.value.moldId = Number(moldId)
  }
  if (typeof purchaseStatus === 'string' && purchaseStatus) {
    queryParams.value.purchaseStatus = purchaseStatus
  }
  if (
    typeof activeTabQuery === 'string' &&
    ['demand', 'detail', 'sharedRequirement', 'moldSummary', 'materialSummary', 'purchaseProgress', 'pendingPurchase'].includes(activeTabQuery)
  ) {
    if (['detail', 'sharedRequirement', 'demand'].includes(activeTabQuery)) {
      activeTab.value = 'demand'
      return
    }
    if (['moldSummary', 'materialSummary'].includes(activeTabQuery)) {
      activeTab.value = 'summary'
      return
    }
    activeTab.value = 'purchase'
  }
}

async function init() {
  form.value = newForm()
  const restoredViewSnapshot = restoreViewState()
  applyRouteQuery()
  const routeAdjustedSnapshot = buildViewSnapshot()
  const needsReloadAfterRouteApply = restoredViewSnapshot && !isSameViewSnapshot(restoredViewSnapshot, routeAdjustedSnapshot)
  const hasReferenceCache = restoreReferenceState()
  if (!hasReferenceCache) {
    await Promise.all([getMoldOptions(), getPartOptions(), getMaterialOptions()])
    persistReferenceState()
  }
  if (!restoredViewSnapshot || needsReloadAfterRouteApply) {
    await loadActiveTab()
  }
}

init()
</script>

<style scoped>
.app-container {
  padding-left: 8px;
  padding-right: 8px;
}

.query-form {
  margin-bottom: 12px;
}

.summary-row {
  margin-bottom: 16px;
}

.summary-card {
  border-radius: 12px;
}

.summary-label {
  font-size: 13px;
  color: #606266;
}

.summary-value {
  margin-top: 8px;
  font-size: 26px;
  font-weight: 700;
  color: #1f2d3d;
}

.summary-value.primary {
  color: #409eff;
}

.summary-value.danger {
  color: #f56c6c;
}

.content-card {
  border-radius: 12px;
}

.content-card :deep(.el-card__header) {
  padding: 12px 14px;
}

.content-card :deep(.el-card__body) {
  padding: 8px 8px 12px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.bom-view-tabs {
  margin-bottom: 10px;
}

.bom-view-tabs :deep(.el-tabs__header) {
  margin-bottom: 8px;
}

.bom-tree-table-wrap {
  min-height: 260px;
}

.bom-tree-table :deep(.bom-tree-table-row .el-table__cell) {
  background: #fff;
}

.bom-tree-table :deep(.el-table__cell) {
  padding: 5px 0;
}

.bom-tree-table__mold-cell {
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

.bom-tree-table__toggle {
  width: 22px;
  height: 22px;
  padding: 0;
  color: var(--el-text-color-secondary);
  vertical-align: middle;
}

.bom-tree-table__toggle:focus,
.bom-tree-table__toggle:hover {
  color: var(--el-text-color-secondary);
}

.bom-tree-table__mold-cell .bom-tree-table__toggle {
  position: absolute;
  left: 4px;
}

.bom-tree-table__mold-cell span:first-child {
  color: var(--el-text-color-primary);
  font-weight: 600;
  line-height: 1.2;
  word-break: break-word;
}

.bom-tree-table__part-cell {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr) 14px;
  align-items: center;
  justify-items: center;
  column-gap: 0;
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
  padding-left: 0;
  padding-right: 0;
}

.bom-tree-table__part-cell.is-follower {
  padding-left: 0;
}

.bom-tree-table__toggle-spacer {
  display: inline-block;
  width: 14px;
  height: 22px;
}

.bom-tree-table__part-cell .bom-tree-table__toggle {
  width: 18px;
  margin-left: -4px;
}

.bom-tree-table__part-code,
.bom-tree-table__part-name {
  color: var(--el-text-color-primary);
  font-weight: 500;
}

.bom-tree-table__part-code.is-follower,
.bom-tree-table__part-name.is-follower {
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.bom-tree-table__count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.2;
}

.shared-group-detail {
  display: grid;
  gap: 12px;
  padding: 6px 8px;
}

.shared-group-detail__title {
  font-size: 14px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.bom-edit-dialog :deep(.el-dialog) {
  margin-top: 4vh !important;
  margin-bottom: 4vh;
  max-height: 92vh;
  display: flex;
  flex-direction: column;
}

.bom-edit-dialog :deep(.el-dialog__body) {
  overflow-y: auto;
  padding-top: 12px;
  padding-bottom: 12px;
}

.material-option-inline {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  width: 100%;
}

.material-option-inline__main {
  min-width: 0;
  color: var(--el-text-color-primary);
}

.material-option-inline__owner {
  flex: none;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}

.bom-part-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 144px;
  overflow-y: auto;
  padding-right: 4px;
  align-content: flex-start;
}

.bom-part-summary__tag {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 10px;
  border-radius: 999px;
  background: #f4f7ff;
  color: #3d63dd;
  font-size: 12px;
  line-height: 1;
}

.bom-part-summary__empty {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.bom-demand-table__part-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.bom-demand-table__shared-hint {
  font-size: 12px;
  color: #d9822b;
  line-height: 1.2;
}

.bom-demand-table__master-hint {
  font-size: 12px;
  color: #d9822b;
  line-height: 1.2;
}

.text-danger {
  color: #f56c6c;
  font-weight: 600;
}

.text-success {
  color: #67c23a;
  font-weight: 600;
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

.demand-type-badge.is-master {
  color: #c56a18;
  background: #fff7ed;
  border-color: #f6c99b;
}
</style>
