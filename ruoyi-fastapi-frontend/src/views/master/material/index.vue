<template>
  <div class="app-container">
    <el-tabs v-model="activeTab" class="material-tabs" @tab-change="handleTabChange">
      <el-tab-pane label="物料库存" name="stock" />
      <el-tab-pane label="物料流水" name="flow" />
    </el-tabs>

    <template v-if="activeTab === 'stock'">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" class="query-form">
      <el-form-item label="物料种类" prop="materialCategory">
        <el-select v-model="queryParams.materialCategory" placeholder="请选择物料种类" clearable style="width: 150px">
          <el-option
            v-for="item in materialCategoryFilterOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="需求类型" prop="demandType">
        <el-select v-model="queryParams.demandType" placeholder="请选择需求类型" clearable style="width: 160px">
          <el-option
            v-for="item in demandTypeOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="模具/零件" prop="objectKeyword">
        <el-input
          v-model="queryParams.objectKeyword"
          placeholder="请输入模具编号、零件编号或零件名称"
          clearable
          style="width: 280px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料" prop="materialKeyword">
        <el-input
          v-model="queryParams.materialKeyword"
          placeholder="请输入物料编号、名称或材质"
          clearable
          style="width: 300px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 140px">
          <el-option
            v-for="item in materialStatusOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:material:add']">
          新增标准物料
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Plus" @click="handleRequirementAdd" v-hasPermi="['system:material:add']">
          新增钢料
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete()"
          v-hasPermi="['system:material:remove']"
        >
          删除所选
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Warning" @click="openCleanupDialog" v-hasPermi="['system:material:remove']">
          脏数据清理
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table
      class="material-table"
      v-loading="loading"
      :data="materialTreeFlatRows"
      row-key="treeKey"
      :row-class-name="materialTreeRowClassName"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="42" align="center" :selectable="selectableRow" />
      <el-table-column key="material-mold-column" label="模具编号" align="center" min-width="165" show-overflow-tooltip>
        <template #default="scope">
          <div class="material-tree-table__mold-cell">
            <el-button
              v-if="scope.row.treeType === 'mold' && materialTreeHasChildren(scope.row)"
              link
              class="material-tree-table__toggle"
              @click.stop="toggleMaterialTreeRow(scope.row)"
            >
              <el-icon>
                <ArrowDown v-if="materialTreeIsExpanded(scope.row)" />
                <ArrowRight v-else />
              </el-icon>
            </el-button>
            <span class="material-tree-table__mold-no">{{ materialTreeMoldDisplay(scope.row) }}</span>
            <span v-if="scope.row.countText" class="material-tree-table__count">{{ scope.row.countText }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column key="material-no-column" label="物料编号" align="center" min-width="105" show-overflow-tooltip>
        <template #default="scope">
          <span>{{ materialTreeMaterialNoDisplay(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column key="material-part-code-column" label="零件编号" align="center" min-width="105" show-overflow-tooltip>
        <template #default="scope">
          <div :class="['material-tree-table__part-cell', `is-${scope.row.treeType || scope.row.rowType}`]">
            <el-button
              v-if="scope.row.treeType === 'shared-master' && materialTreeHasChildren(scope.row)"
              link
              class="material-tree-table__toggle"
              @click.stop="toggleMaterialTreeRow(scope.row)"
            >
              <el-icon>
                <ArrowDown v-if="materialTreeIsExpanded(scope.row)" />
                <ArrowRight v-else />
              </el-icon>
            </el-button>
            <span v-else class="material-tree-table__toggle-spacer"></span>
            <span>{{ materialTreePartCodeDisplay(scope.row) }}</span>
            <span class="material-tree-table__toggle-spacer"></span>
          </div>
        </template>
      </el-table-column>
      <el-table-column key="material-part-name-column" label="零件名称" align="center" min-width="150" show-overflow-tooltip>
        <template #default="scope">
          <span>{{ materialTreePartNameDisplay(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column key="material-category-column" label="物料种类" align="center" width="88">
        <template #default="scope">
          <span>{{ materialTreeBusinessDisplay(scope.row, "materialCategoryLabel") }}</span>
        </template>
      </el-table-column>
      <el-table-column key="material-demand-type-column" label="需求类型" align="center" width="96">
        <template #default="scope">
          <span v-if="materialTreeDemandTypeLabel(scope.row)" :class="['demand-type-badge', materialTreeDemandTypeClass(scope.row)]">
            {{ materialTreeDemandTypeLabel(scope.row) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="归属方式" align="center" width="96">
        <template #default="scope">
          <span>{{ materialTreeBusinessDisplay(scope.row, "ownershipModeLabel") }}</span>
        </template>
      </el-table-column>
      <el-table-column label="材质" align="center" min-width="112" show-overflow-tooltip>
        <template #default="scope">
          <div class="material-manage-table__material-cell">
            <span class="material-manage-table__material-name">{{ materialTreeMaterialDisplay(scope.row) }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="规格/尺寸" align="center" min-width="190" show-overflow-tooltip>
        <template #default="scope">
          <span>{{ materialTreeBusinessDisplay(scope.row, "specificationDisplay") }}</span>
        </template>
      </el-table-column>
      <el-table-column label="库存数量" align="center" width="90">
        <template #default="scope">
          <span>{{ materialTreeStockDisplay(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="单位" align="center" width="60">
        <template #default="scope">
          <span>{{ materialTreeBusinessDisplay(scope.row, "unit") }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" width="90">
        <template #default="scope">
          <el-tag v-if="scope.row.rowType === 'material'" :type="scope.row.status === 'disabled' ? 'info' : 'success'" effect="light">
            {{ scope.row.statusLabel || "-" }}
          </el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="150">
        <template #default="scope">
          {{ materialTreeDateDisplay(scope.row) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width material-table__action-column" width="110">
        <template #default="scope">
          <template v-if="scope.row.rowType === 'material'">
            <el-tooltip content="修改" placement="top">
              <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:material:edit']" />
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button link type="danger" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:material:remove']" />
            </el-tooltip>
          </template>
          <template v-else-if="scope.row.rowType === 'requirement'">
            <el-tooltip content="修改" placement="top">
              <el-button link type="primary" icon="Edit" @click.stop="handleRequirementUpdate(scope.row)" v-hasPermi="['system:material:edit']" />
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button link type="danger" icon="Delete" @click.stop="handleRequirementDelete(scope.row)" v-hasPermi="['system:material:remove']" />
            </el-tooltip>
          </template>
        </template>
      </el-table-column>
    </el-table>
    </template>

    <template v-else>
      <el-form :model="flowQueryParams" :inline="true" class="query-form">
        <el-form-item label="流水类型">
          <el-select v-model="flowQueryParams.flowType" placeholder="全部" clearable style="width: 130px">
            <el-option label="入库" value="inbound" />
            <el-option label="出库" value="outbound" />
          </el-select>
        </el-form-item>
        <el-form-item label="出库标志">
          <el-select v-model="flowQueryParams.outboundFlag" placeholder="全部" clearable style="width: 130px">
            <el-option label="委外" value="outsource" />
          </el-select>
        </el-form-item>
        <el-form-item label="物料/零件">
          <el-input
            v-model="flowQueryParams.materialKeyword"
            placeholder="编号、名称、规格"
            clearable
            style="width: 240px"
            @keyup.enter="handleQuery"
          />
        </el-form-item>
        <el-form-item label="单号">
          <el-input
            v-model="flowQueryParams.sourceNo"
            placeholder="发货单号"
            clearable
            style="width: 180px"
            @keyup.enter="handleQuery"
          />
        </el-form-item>
        <el-form-item label="模号">
          <el-input
            v-model="flowQueryParams.moldNo"
            placeholder="模具编号"
            clearable
            style="width: 160px"
            @keyup.enter="handleQuery"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
          <el-button icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table class="material-flow-table" v-loading="flowLoading" :data="flowList">
        <el-table-column label="流水号" prop="flowNo" width="170" show-overflow-tooltip />
        <el-table-column label="类型" prop="flowTypeLabel" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.flowType === 'inbound' ? 'success' : 'warning'" effect="light">
              {{ row.flowTypeLabel || row.flowType || '-' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="业务" prop="businessTypeLabel" width="120" align="center" />
        <el-table-column label="出库标志" prop="outboundFlagLabel" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.outboundFlag" type="primary" effect="light">
              {{ row.outboundFlagLabel || row.outboundFlag }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="物料/零件" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <div>{{ row.materialNo || row.partNo || '-' }} / {{ row.materialName || row.partName || '-' }}</div>
            <div class="text-muted">{{ row.specification || row.moldNo || '-' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="数量" prop="quantity" width="100" align="right" />
        <el-table-column label="单位" prop="unit" width="70" align="center" />
        <el-table-column label="供应商" prop="supplierName" min-width="140" show-overflow-tooltip />
        <el-table-column label="委外商" prop="outsourceName" min-width="140" show-overflow-tooltip />
        <el-table-column label="来源单号" prop="sourceNo" width="150" show-overflow-tooltip />
        <el-table-column label="委外单" prop="orderNo" width="150" show-overflow-tooltip />
        <el-table-column label="时间" prop="flowTime" width="160">
          <template #default="{ row }">{{ formatFlowTime(row.flowTime) }}</template>
        </el-table-column>
        <el-table-column label="备注" prop="remark" min-width="220" show-overflow-tooltip />
      </el-table>

      <pagination
        v-show="flowTotal > 0"
        :total="flowTotal"
        v-model:page="flowQueryParams.pageNum"
        v-model:limit="flowQueryParams.pageSize"
        @pagination="loadFlowList"
      />
    </template>

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料编号" prop="materialNo">
              <el-input v-model="form.materialNo" placeholder="请输入物料编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料名称" prop="materialName">
              <el-input v-model="form.materialName" placeholder="请输入物料名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料分类" prop="materialCategory">
              <el-select v-model="form.materialCategory" placeholder="请选择物料分类" style="width: 100%" @change="handleMaterialCategoryChange">
                <el-option
                  v-for="item in materialCategoryOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料类型" prop="materialType">
              <el-select v-model="form.materialType" placeholder="请选择物料类型" style="width: 100%">
                <el-option
                  v-for="item in materialTypeOptions"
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
            <el-form-item label="库存模式" prop="inventoryMode">
              <el-select v-model="form.inventoryMode" placeholder="请选择库存模式" style="width: 100%">
                <el-option
                  v-for="item in inventoryModeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="归属方式" prop="ownershipMode">
              <el-select v-model="form.ownershipMode" placeholder="请选择归属方式" style="width: 100%" @change="handleOwnershipModeChange">
                <el-option
                  v-for="item in ownershipModeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="尺寸管控" prop="dimensionControlMode">
              <el-select v-model="form.dimensionControlMode" placeholder="请选择尺寸管控模式" style="width: 100%">
                <el-option
                  v-for="item in dimensionControlModeOptions"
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
            <el-form-item label="绑定模具" prop="moldId">
              <el-select
                v-model="form.moldId"
                placeholder="请选择模具"
                clearable
                filterable
                style="width: 100%"
                @change="handleFormMoldChange"
              >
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
            <el-form-item label="绑定零件" prop="partId">
              <el-select
                v-model="form.partId"
                placeholder="请选择零件"
                clearable
                filterable
                :disabled="!form.moldId"
                style="width: 100%"
              >
                <el-option
                  v-for="item in currentPartOptions"
                  :key="item.id"
                  :label="item.partNo ? `${item.partNo}${item.partName ? ` / ${item.partName}` : ''}` : item.partName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否标准料" prop="isStandard">
              <el-switch v-model="form.isStandard" :active-value="1" :inactive-value="0" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="密度" prop="density">
              <el-input-number v-model="form.density" :precision="4" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input v-model="form.specification" placeholder="请输入规格型号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="基本单位" prop="unit">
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
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="单价" prop="unitPrice">
              <el-input-number v-model="form.unitPrice" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存数量" prop="stockQuantity">
              <el-input-number v-model="form.stockQuantity" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="安全库存" prop="safetyStock">
              <el-input-number v-model="form.safetyStock" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="默认供应商" prop="supplierId">
              <el-select
                v-model="form.supplierId"
                placeholder="请选择默认供应商"
                clearable
                filterable
                style="width: 100%"
                @change="handleDefaultSupplierChange"
              >
                <el-option
                  v-for="item in defaultSupplierOptions"
                  :key="item.id"
                  :label="item.partnerName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="requirementTitle" v-model="requirementOpen" width="760px" append-to-body>
      <el-form ref="requirementFormRef" :model="requirementForm" :rules="requirementRules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求类型">
              <el-input :model-value="requirementForm.scopeTypeLabel" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item v-if="requirementForm.id" label="模具编号">
              <el-input :model-value="requirementForm.moldNo" disabled />
            </el-form-item>
            <el-form-item v-else label="模具" prop="moldId">
              <el-select
                v-model="requirementForm.moldId"
                placeholder="请选择模具"
                clearable
                filterable
                style="width: 100%"
                @change="handleRequirementMoldChange"
              >
                <el-option
                  v-for="item in moldOptions"
                  :key="item.id"
                  :label="item.moldNo || item.moldName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item v-if="requirementForm.id" label="零件编号">
              <el-input :model-value="requirementForm.boardPartCode" disabled />
            </el-form-item>
            <el-form-item v-else label="零件" prop="partId">
              <el-select
                v-model="requirementForm.partId"
                placeholder="请选择零件"
                clearable
                filterable
                :disabled="!requirementForm.moldId"
                style="width: 100%"
                @change="handleRequirementPartChange"
              >
                <el-option
                  v-for="item in currentPartOptions"
                  :key="item.id"
                  :label="item.partNo ? `${item.partNo}${item.partName ? ` / ${item.partName}` : ''}` : item.partName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称">
              <el-input :model-value="requirementForm.boardPartName" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料种类">
              <el-input :model-value="requirementForm.materialCategoryLabel" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料/材质" prop="materialName">
              <el-input v-model="requirementForm.materialName" placeholder="请输入物料/材质" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="长度(mm)" prop="length">
              <el-input-number v-model="requirementForm.length" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="宽度(mm)" prop="width">
              <el-input-number v-model="requirementForm.width" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="高度(mm)" prop="height">
              <el-input-number v-model="requirementForm.height" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="requirementForm.quantity" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-select v-model="requirementForm.unit" placeholder="请选择单位" style="width: 100%">
                <el-option label="KG" value="KG" />
                <el-option label="PCS" value="PCS" />
                <el-option label="SET" value="SET" />
                <el-option label="M" value="M" />
                <el-option label="L" value="L" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="requirementForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitRequirementForm">确定</el-button>
          <el-button @click="cancelRequirementForm">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="物料供应商" v-model="supplierOpen" width="96vw" append-to-body class="material-supplier-dialog">
      <el-alert
        v-if="supplierMaterial.id"
        :title="formatSupplierOwnerTitle(supplierMaterial)"
        type="info"
        :closable="false"
        class="mb10"
      />
      <el-form ref="supplierFormRef" :model="supplierForm" :rules="supplierRules" label-width="82px" class="mb10 supplier-config-form">
        <el-row :gutter="16">
          <el-col :xs="24" :sm="12" :md="10">
            <el-form-item label="供应商" prop="supplierId">
              <el-select
                v-model="supplierForm.supplierId"
                placeholder="请选择供应商"
                filterable
                clearable
                style="width: 100%"
                @change="handleSupplierFormPartnerChange"
              >
                <el-option
                  v-for="item in supplierDialogPartnerOptions"
                  :key="item.id"
                  :label="item.partnerName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6" :md="4">
            <el-form-item label="默认">
              <el-switch v-model="supplierForm.isDefault" :active-value="1" :inactive-value="0" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6" :md="5">
            <el-form-item label="优先级">
              <el-input-number v-model="supplierForm.priority" :min="1" :max="999" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="5">
            <el-form-item label="单价">
              <el-input-number v-model="supplierForm.unitPrice" :precision="4" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :xs="12" :sm="6" :md="5">
            <el-form-item label="交期天数">
              <el-input-number v-model="supplierForm.leadDays" :min="0" :max="999" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6" :md="5">
            <el-form-item label="最小起订">
              <el-input-number v-model="supplierForm.minOrderQty" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="5">
            <el-form-item label="状态">
              <el-select v-model="supplierForm.status" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="9">
            <el-form-item label-width="0" class="supplier-form-actions">
              <el-button type="primary" @click="submitSupplierForm">{{ supplierForm.id ? '保存' : '添加' }}</el-button>
              <el-button @click="resetSupplierForm">重置</el-button>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="supplierForm.remark" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <el-table v-loading="supplierLoading" :data="materialSupplierList" max-height="360px" border class="material-supplier-table">
        <el-table-column label="供应商" prop="supplierName" min-width="240" show-overflow-tooltip />
        <el-table-column label="默认" align="center" width="70">
          <template #default="scope">
            <el-tag v-if="Number(scope.row.isDefault || 0) === 1" type="success" size="small">默认</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="优先级" prop="priority" align="center" width="80" />
        <el-table-column label="单价" prop="unitPrice" align="center" width="110" />
        <el-table-column label="交期" prop="leadDays" align="center" width="90" />
        <el-table-column label="最小起订" prop="minOrderQty" align="center" width="110" />
        <el-table-column label="状态" align="center" width="80">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'" size="small">
              {{ scope.row.status === 'active' ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="备注" prop="remark" min-width="220" show-overflow-tooltip />
        <el-table-column label="操作" align="center" width="130" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="handleEditSupplier(scope.row)">编辑</el-button>
            <el-button link type="danger" @click="handleDeleteSupplier(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog title="物料脏数据清理" v-model="cleanupOpen" width="1100px" append-to-body>
      <div class="cleanup-toolbar">
        <el-alert
          title="这里只处理管理员确认后的脏数据候选。仅推荐动作为“可硬删”的记录允许执行硬删除。"
          type="warning"
          :closable="false"
        />
        <div class="cleanup-toolbar__actions">
          <el-button :loading="cleanupLoading" @click="loadCleanupPreview">重新扫描</el-button>
          <el-button
            type="danger"
            :disabled="!cleanupSelectedRows.length"
            :loading="cleanupLoading"
            @click="handleHardDeleteDirtyMaterials"
          >
            硬删所选
          </el-button>
        </div>
      </div>

      <div class="cleanup-summary">
        <span>候选总数：{{ cleanupSummary.total }}</span>
        <span>可硬删：{{ cleanupSummary.hardDelete }}</span>
        <span>人工复核：{{ cleanupSummary.manualReview }}</span>
        <span>禁止处理：{{ cleanupSummary.blocked }}</span>
      </div>

      <el-table
        v-loading="cleanupLoading"
        :data="cleanupRows"
        @selection-change="handleCleanupSelectionChange"
      >
        <el-table-column type="selection" width="42" align="center" :selectable="selectableCleanupRow" />
        <el-table-column label="物料编号" prop="materialNo" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料名称" prop="materialName" min-width="140" show-overflow-tooltip />
        <el-table-column label="脏数据原因" prop="dirtyReason" min-width="140" show-overflow-tooltip />
        <el-table-column label="推荐动作" width="110" align="center">
          <template #default="scope">
            <el-tag :type="cleanupActionTagType(scope.row.recommendedAction)" effect="light">
              {{ cleanupActionLabel(scope.row.recommendedAction) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="事实引用" width="88" align="center">
          <template #default="scope">
            {{ scope.row.usageSummary?.totalUsageCount ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="软关系" width="88" align="center">
          <template #default="scope">
            {{ scope.row.softRelationCount ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="模具ID" prop="moldId" width="90" align="center" />
        <el-table-column label="零件ID" prop="partId" width="90" align="center" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="Material">
import { computed, onActivated, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { ArrowDown, ArrowRight } from "@element-plus/icons-vue";
import {
  addMaterial,
  addMaterialSupplier,
  disableMaterial,
  delMaterial,
  delMaterialSupplier,
  enableMaterial,
  getMaterial,
  hardDeleteDirtyMaterials,
  listMaterial,
  listMaterialSupplier,
  previewMaterialCleanup,
  scanOrphanMaterials,
  listSupplierPartnerOptions,
  updateMaterial,
  updateMaterialSupplier,
} from "@/api/master/material";
import { listMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import {
  addMaterialRequirement,
  delMaterialRequirement,
  getMaterialRequirement,
  listMaterialRequirement,
  updateMaterialRequirement,
} from "@/api/system/materialRequirement";
import { listMaterialStockFlow } from "@/api/warehouse/materialStockFlow";
import {
  DIMENSION_CONTROL_MODE_OPTIONS,
  INVENTORY_MODE_OPTIONS,
  MATERIAL_CATEGORY_OPTIONS,
  MATERIAL_TYPE_OPTIONS,
  OWNERSHIP_MODE_OPTIONS,
  REQUIREMENT_SCOPE_OPTIONS,
  labelDimensionControlMode,
  labelInventoryMode,
  labelMaterialCategory,
  labelMaterialType,
  labelOwnershipMode,
  labelRequirementScope,
  normalizeDimensionControlMode,
  normalizeInventoryMode,
  normalizeMaterialCategory,
  normalizeMaterialType,
  normalizeOwnershipMode,
} from "@/utils/materialMeta";

const queryRef = ref();
const formRef = ref();
const requirementFormRef = ref();
const supplierFormRef = ref();
const showSearch = ref(true);
const activeTab = ref("stock");

const materialList = ref([]);
const requirementList = ref([]);
const loading = ref(false);
const flowList = ref([]);
const flowLoading = ref(false);
const flowTotal = ref(0);

const ids = ref([]);
const rows = ref([]);
const multiple = ref(true);
const title = ref("");
const open = ref(false);
const requirementTitle = ref("");
const requirementOpen = ref(false);

const supplierOpen = ref(false);
const supplierLoading = ref(false);
const cleanupOpen = ref(false);
const cleanupLoading = ref(false);
const supplierPartnerOptions = ref([]);
const materialSupplierList = ref([]);
const cleanupRows = ref([]);
const cleanupSelectedRows = ref([]);
const supplierMaterial = ref(newSupplierOwner());
const moldOptions = ref([]);
const currentPartOptions = ref([]);

const materialTypeOptions = MATERIAL_TYPE_OPTIONS;
const materialCategoryOptions = MATERIAL_CATEGORY_OPTIONS;
const materialCategoryFilterOptions = MATERIAL_CATEGORY_OPTIONS.filter((item) =>
  ["steel_plate", "hardware_standard"].includes(item.value)
);
const inventoryModeOptions = INVENTORY_MODE_OPTIONS;
const ownershipModeOptions = OWNERSHIP_MODE_OPTIONS;
const dimensionControlModeOptions = DIMENSION_CONTROL_MODE_OPTIONS;
const requirementScopeOptions = REQUIREMENT_SCOPE_OPTIONS;
const demandTypeOptions = [
  { label: "标准需求", value: "standard" },
  { label: "独占料", value: "part" },
  { label: "主板", value: "shared_master" },
  { label: "共料板", value: "shared_group" },
];
const materialStatusOptions = [
  { label: "启用", value: "active" },
  { label: "停用", value: "disabled" },
];

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  materialCategory: undefined,
  demandType: undefined,
  objectKeyword: undefined,
  ownershipMode: undefined,
  materialKeyword: undefined,
  status: undefined,
});

const flowQueryParams = ref({
  pageNum: 1,
  pageSize: 10,
  flowType: undefined,
  businessType: undefined,
  outboundFlag: undefined,
  materialKeyword: undefined,
  sourceNo: undefined,
  orderNo: undefined,
  moldNo: undefined,
});

function newForm() {
  return {
    id: undefined,
    materialNo: undefined,
    materialName: undefined,
    category: undefined,
    materialCategory: "hardware_standard",
    materialType: "standard",
    inventoryMode: "by_material",
    ownershipMode: "allocate_after_inbound",
    isStandard: 1,
    moldId: undefined,
    partId: undefined,
    dimensionControlMode: "none",
    density: undefined,
    specification: undefined,
    unit: undefined,
    unitPrice: undefined,
    stockQuantity: 0,
    safetyStock: 0,
    supplierId: undefined,
    supplierName: undefined,
    remark: undefined,
  };
}

function newSupplierForm() {
  return {
    id: undefined,
    materialId: undefined,
    materialRequirementId: undefined,
    supplierId: undefined,
    supplierName: undefined,
    isDefault: 0,
    priority: 100,
    unitPrice: undefined,
    leadDays: undefined,
    minOrderQty: undefined,
    status: "active",
    remark: undefined,
  };
}

function newSupplierOwner() {
  return {
    id: undefined,
    rowType: undefined,
    materialId: undefined,
    materialRequirementId: undefined,
    materialNo: "",
    materialName: "",
    boardPartCode: "",
  };
}

function newRequirementForm() {
  return {
    id: undefined,
    moldId: undefined,
    partId: undefined,
    scopeType: undefined,
    scopeTypeLabel: "",
    moldName: "",
    moldNo: "",
    boardPartCode: "",
    boardPartName: "",
    materialCategory: "steel_plate",
    materialCategoryLabel: "钢料",
    materialName: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    quantity: undefined,
    unit: "PCS",
    remark: undefined,
  };
}

const form = ref(newForm());
const requirementForm = ref(newRequirementForm());
const supplierForm = ref(newSupplierForm());

const rules = {
  materialNo: [{ required: true, message: "物料编号不能为空", trigger: "blur" }],
  materialName: [{ required: true, message: "物料名称不能为空", trigger: "blur" }],
  materialCategory: [{ required: true, message: "请选择物料分类", trigger: "change" }],
  materialType: [{ required: true, message: "请选择物料类型", trigger: "change" }],
  inventoryMode: [{ required: true, message: "请选择库存模式", trigger: "change" }],
  ownershipMode: [{ required: true, message: "请选择归属方式", trigger: "change" }],
  unit: [{ required: true, message: "请选择单位", trigger: "change" }],
};

const supplierRules = {
  supplierId: [{ required: true, message: "请选择供应商", trigger: "change" }],
};

const requirementRules = {
  moldId: [{ required: true, message: "请选择模具", trigger: "change" }],
  partId: [{ required: true, message: "请选择零件", trigger: "change" }],
  materialName: [{ required: true, message: "物料/材质不能为空", trigger: "blur" }],
  quantity: [{ required: true, message: "数量不能为空", trigger: "blur" }],
  unit: [{ required: true, message: "请选择单位", trigger: "change" }],
};

function toNumber(value, fallback = undefined) {
  if (value === undefined || value === null || value === "") {
    return fallback;
  }
  const numericValue = Number(value);
  return Number.isFinite(numericValue) ? numericValue : fallback;
}

function formatDateTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  const hour = String(date.getHours()).padStart(2, "0");
  const minute = String(date.getMinutes()).padStart(2, "0");
  return `${year}-${month}-${day} ${hour}:${minute}`;
}

function formatSpecificationDisplay(source = {}) {
  if (source.specification) {
    return source.specification;
  }
  const parts = [source.length, source.width, source.height].filter((item) => item !== undefined && item !== null && item !== "");
  return parts.length ? parts.join(" x ") : "-";
}

function formatQuantityText(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  return value;
}

function normalizeCodeText(value) {
  return String(value || "").trim().toUpperCase();
}

function normalizeMaterial(source = {}) {
  const materialCategory = normalizeMaterialCategory(source.materialCategory ?? source.material_category ?? source.category);
  const materialType = normalizeMaterialType(source.materialType ?? source.material_type, materialCategory);
  const inventoryMode = normalizeInventoryMode(source.inventoryMode ?? source.inventory_mode, materialCategory);
  const ownershipMode = normalizeOwnershipMode(source.ownershipMode ?? source.ownership_mode, materialCategory);
  const dimensionControlMode = normalizeDimensionControlMode(
    source.dimensionControlMode ?? source.dimension_control_mode,
    materialCategory
  );
  const inventoryIdentityKey = source.inventoryIdentityKey ?? source.inventory_identity_key ?? "";
  return {
    rowType: "material",
    rowTypeLabel: "标准物料",
    id: toNumber(source.id, source.id),
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    category: source.category ?? labelMaterialCategory(materialCategory),
    materialCategory,
    materialCategoryLabel: labelMaterialCategory(materialCategory),
    materialType,
    materialTypeLabel: labelMaterialType(materialType),
    inventoryMode,
    inventoryModeLabel: labelInventoryMode(inventoryMode),
    ownershipMode,
    ownershipModeLabel: labelOwnershipMode(ownershipMode, materialCategory),
    isStandard: Number(source.isStandard ?? source.is_standard ?? (materialType === "custom" ? 0 : 1)),
    moldId: toNumber(source.moldId ?? source.mold_id),
    partId: toNumber(source.partId ?? source.part_id),
    dimensionControlMode,
    dimensionControlModeLabel: labelDimensionControlMode(dimensionControlMode),
    density: source.density,
    specification: source.specification,
    specificationDisplay: formatSpecificationDisplay(source),
    unit: source.unit,
    unitPrice: toNumber(source.unitPrice ?? source.unit_price),
    stockQuantity: toNumber(source.stockQuantity ?? source.stock_quantity, 0),
    stockOrWeightDisplay: source.stockQuantity ?? source.stock_quantity ?? 0,
    safetyStock: toNumber(source.safetyStock ?? source.safety_stock, 0),
    supplierId: toNumber(source.supplierId ?? source.supplier_id),
    supplierName: source.supplierName ?? source.supplier_name,
    status: source.status || "active",
    statusLabel: source.status === "disabled" ? "停用" : "启用",
    disabledReason: source.disabledReason ?? source.disabled_reason ?? "",
    disabledAt: source.disabledAt ?? source.disabled_at,
    disabledBy: toNumber(source.disabledBy ?? source.disabled_by),
    scopeType: source.scopeType ?? source.scope_type ?? undefined,
    scopeTypeLabel: "",
    sharedGroupCode: source.sharedGroupCode ?? source.shared_group_code ?? "",
    sharedBoardPartCode: "",
    moldNo: source.moldNo ?? source.mold_no ?? "",
    moldName: source.moldName ?? source.mold_name ?? "",
    boardPartCode: source.boardPartCode ?? source.board_part_code ?? "",
    boardPartName: source.boardPartName ?? source.board_part_name ?? source.materialName ?? source.material_name ?? "",
    quantityText: formatQuantityText(source.stockQuantity ?? source.stock_quantity),
    inventoryIdentityKey,
    createdAt: source.createdAt ?? source.created_at,
    remark: source.remark,
  };
}

function normalizeRequirement(source = {}) {
  const materialCategory = normalizeMaterialCategory(source.materialCategory ?? source.material_category, "steel_plate");
  const scopeType = source.scopeType ?? source.scope_type;
  const length = source.length;
  const width = source.width;
  const height = source.height;
  const linkedParts = Array.isArray(source.linkedParts) ? source.linkedParts : Array.isArray(source.linked_parts) ? source.linked_parts : [];
  return {
    rowType: "requirement",
    rowTypeLabel: "钢料需求",
    id: toNumber(source.id, source.id),
    partId: toNumber(source.partId ?? source.part_id),
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    materialCategory,
    materialCategoryLabel: labelMaterialCategory(materialCategory),
    materialType: "custom",
    materialTypeLabel: labelMaterialType("custom"),
    inventoryMode: "by_instance",
    inventoryModeLabel: labelInventoryMode("by_instance"),
    ownershipMode: "direct_assign",
    ownershipModeLabel: labelOwnershipMode("direct_assign", materialCategory),
    isStandard: 0,
    dimensionControlMode: "size_weight",
    dimensionControlModeLabel: labelDimensionControlMode("size_weight"),
    density: undefined,
    specification: undefined,
    specificationDisplay: formatSpecificationDisplay({ length, width, height }),
    length,
    width,
    height,
    weight: source.weight,
    unit: source.unit ?? "PCS",
    unitPrice: undefined,
    stockQuantity: undefined,
    stockOrWeightDisplay: source.weight ?? "-",
    safetyStock: undefined,
    supplierId: undefined,
    supplierName: "",
    scopeType,
    scopeTypeLabel: labelRequirementScope(scopeType),
    sharedGroupCode: source.sharedGroupCode ?? source.shared_group_code ?? "",
    moldNo: source.moldNo ?? source.mold_no ?? "",
    moldName: source.moldName ?? source.mold_name ?? "",
    boardPartCode: source.boardPartCode ?? source.board_part_code ?? "",
    boardPartName: source.boardPartName ?? source.board_part_name ?? "",
    quantityText: formatQuantityText(source.quantity ?? source.requiredQuantity ?? source.required_quantity),
    inventoryIdentityKey: source.inventoryIdentityKey ?? source.inventory_identity_key ?? "",
    linkedParts,
    createdAt: source.createdAt ?? source.created_at,
    remark: source.remark,
  };
}

function normalizeMaterialSupplier(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    materialId: toNumber(source.materialId ?? source.material_id),
    materialRequirementId: toNumber(source.materialRequirementId ?? source.material_requirement_id),
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    supplierId: toNumber(source.supplierId ?? source.supplier_id),
    supplierName: source.supplierName ?? source.supplier_name,
    isDefault: Number(source.isDefault ?? source.is_default ?? 0),
    priority: source.priority ?? 100,
    unitPrice: source.unitPrice ?? source.unit_price,
    leadDays: source.leadDays ?? source.lead_days,
    minOrderQty: source.minOrderQty ?? source.min_order_qty,
    status: source.status || "active",
    remark: source.remark,
  };
}

function normalizePartner(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    partnerName:
      source.partnerName ?? source.partner_name ?? source.unitName ?? source.unit_name ?? source.name ?? source.label,
  };
}

function normalizeMoldOption(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    moldNo: source.moldNo ?? source.mold_no ?? "",
    moldName: source.moldName ?? source.mold_name ?? "",
  };
}

function normalizePartOption(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    moldId: toNumber(source.moldId ?? source.mold_id),
    partNo: source.partNo ?? source.part_no ?? "",
    partName: source.partName ?? source.part_name ?? "",
  };
}

function normalizeCleanupRow(source = {}) {
  const usageSummary = source.usageSummary || source.usage_summary || {};
  const softRelationCount =
    Number(usageSummary.bomCount ?? usageSummary.bom_count ?? 0) +
    Number(usageSummary.materialRequirementCount ?? usageSummary.material_requirement_count ?? 0) +
    Number(usageSummary.materialSupplierCount ?? usageSummary.material_supplier_count ?? 0);
  return {
    materialId: toNumber(source.materialId ?? source.material_id),
    materialNo: source.materialNo ?? source.material_no ?? "",
    materialName: source.materialName ?? source.material_name ?? "",
    moldId: toNumber(source.moldId ?? source.mold_id),
    partId: toNumber(source.partId ?? source.part_id),
    dirtyReason: source.dirtyReason ?? source.dirty_reason ?? "",
    recommendedAction: source.recommendedAction ?? source.recommended_action ?? "",
    usageSummary: {
      totalUsageCount: Number(usageSummary.totalUsageCount ?? usageSummary.total_usage_count ?? 0),
      bomCount: Number(usageSummary.bomCount ?? usageSummary.bom_count ?? 0),
      materialRequirementCount: Number(usageSummary.materialRequirementCount ?? usageSummary.material_requirement_count ?? 0),
      materialSupplierCount: Number(usageSummary.materialSupplierCount ?? usageSummary.material_supplier_count ?? 0),
    },
    softRelationCount,
  };
}

function withSelectedSupplierFallback(options, supplierId, supplierName) {
  if (!supplierId || !supplierName) {
    return options;
  }
  const exists = options.some((item) => String(item.id) === String(supplierId));
  if (exists) {
    return options;
  }
  return [{ id: toNumber(supplierId, supplierId), partnerName: supplierName }, ...options];
}

const defaultSupplierOptions = computed(() =>
  withSelectedSupplierFallback(supplierPartnerOptions.value, form.value.supplierId, form.value.supplierName)
);

const supplierDialogPartnerOptions = computed(() =>
  withSelectedSupplierFallback(supplierPartnerOptions.value, supplierForm.value.supplierId, supplierForm.value.supplierName)
);

const cleanupSummary = computed(() => ({
  total: cleanupRows.value.length,
  hardDelete: cleanupRows.value.filter((item) => item.recommendedAction === "hard_delete").length,
  manualReview: cleanupRows.value.filter((item) => item.recommendedAction === "manual_review").length,
  blocked: cleanupRows.value.filter((item) => item.recommendedAction === "blocked").length,
}));

function containsKeyword(values, keyword) {
  if (!keyword) return true;
  const text = String(keyword).trim().toLowerCase();
  if (!text) return true;
  return values
    .filter(Boolean)
    .some((item) => String(item).toLowerCase().includes(text));
}

const requirementByPartKey = computed(() => {
  const map = new Map();
  requirementList.value.forEach((item) => {
    const partId = item.partId ?? item.part_id;
    const partCode = item.boardPartCode;
    const key = partId ? `id:${partId}` : partCode ? `code:${partCode}` : "";
    if (!key) return;
    if (item.scopeType === "shared_group" || !map.has(key)) {
      map.set(key, item);
    }
  });
  return map;
});

const sharedRequirementByLinkedPartKey = computed(() => {
  const map = new Map();
  requirementList.value
    .filter((item) => item.scopeType === "shared_group")
    .forEach((item) => {
      const linkedParts = Array.isArray(item.linkedParts) ? item.linkedParts : Array.isArray(item.linked_parts) ? item.linked_parts : [];
      linkedParts.forEach((linked) => {
        const linkedPartId = linked.partId ?? linked.part_id ?? linked.id;
        const linkedPartCode = linked.partNo ?? linked.part_no ?? linked.sourcePartCode ?? linked.source_part_code;
        if (linkedPartId) {
          map.set(`id:${linkedPartId}`, item);
        }
        if (linkedPartCode) {
          map.set(`code:${normalizeCodeText(linkedPartCode)}`, item);
        }
      });
    });
  return map;
});

function applyRequirementRelationToMaterial(row = {}) {
  const partId = row.partId ?? row.part_id;
  const partCode = row.boardPartCode;
  let requirement =
    sharedRequirementByLinkedPartKey.value.get(partId ? `id:${partId}` : "") ||
    sharedRequirementByLinkedPartKey.value.get(partCode ? `code:${normalizeCodeText(partCode)}` : "");
  if (!requirement) {
    requirement =
      requirementByPartKey.value.get(partId ? `id:${partId}` : "") ||
      requirementByPartKey.value.get(partCode ? `code:${partCode}` : "");
  }
  if (!requirement) {
    requirement = requirementList.value.find((item) => {
      const linkedParts = Array.isArray(item.linkedParts) ? item.linkedParts : Array.isArray(item.linked_parts) ? item.linked_parts : [];
      return linkedParts.some((linked) => {
        const linkedPartId = linked.partId ?? linked.part_id ?? linked.id;
        const linkedPartCode = linked.partNo ?? linked.part_no ?? linked.sourcePartCode ?? linked.source_part_code;
        if (partId && linkedPartId && String(linkedPartId) === String(partId)) {
          return true;
        }
        if (partCode && linkedPartCode && normalizeCodeText(linkedPartCode) === normalizeCodeText(partCode)) {
          return true;
        }
        return false;
      });
    });
  }
  if (!requirement) {
    return row;
  }
  return {
    ...row,
    scopeType: requirement.scopeType ?? requirement.scope_type ?? row.scopeType,
    sharedGroupCode: requirement.sharedGroupCode ?? requirement.shared_group_code ?? row.sharedGroupCode,
    sharedBoardPartCode: requirement.boardPartCode ?? requirement.board_part_code ?? row.sharedBoardPartCode,
  };
}

const unifiedRows = computed(() =>
  [...materialList.value].map((row) => applyRequirementRelationToMaterial(row)).sort((left, right) => {
    const leftTime = left.createdAt ? new Date(left.createdAt).getTime() : 0;
    const rightTime = right.createdAt ? new Date(right.createdAt).getTime() : 0;
    if (leftTime !== rightTime) {
      return rightTime - leftTime;
    }
    return Number(right.id || 0) - Number(left.id || 0);
  })
);

const filteredRows = computed(() =>
  unifiedRows.value.filter((row) => {
    if (queryParams.value.demandType) {
      const resolvedDemandType = resolveDemandTypeValue(row);
      if (queryParams.value.demandType === "standard" && resolvedDemandType !== "standard") {
        return false;
      }
      if (queryParams.value.demandType === "shared_group" && !["shared_group", "shared_master"].includes(resolvedDemandType)) {
        return false;
      }
      if (
        queryParams.value.demandType !== "standard" &&
        queryParams.value.demandType !== "shared_group" &&
        resolvedDemandType !== queryParams.value.demandType
      ) {
        return false;
      }
    }
    if (queryParams.value.materialCategory && row.materialCategory !== queryParams.value.materialCategory) {
      return false;
    }
    if (!containsKeyword([row.moldNo, row.moldName, row.boardPartCode, row.boardPartName], queryParams.value.objectKeyword)) {
      return false;
    }
    if (queryParams.value.ownershipMode && row.ownershipMode !== queryParams.value.ownershipMode) {
      return false;
    }
    if (!containsKeyword([row.materialNo, row.materialName, row.specification], queryParams.value.materialKeyword)) {
      return false;
    }
    return true;
  })
);

const expandedMaterialMoldKeys = ref([]);
const expandedMaterialBoardKeys = ref([]);
const materialTreeRows = computed(() => buildMaterialTreeRows(filteredRows.value));
const materialTreeFlatRows = computed(() => buildMaterialTreeFlatRows(materialTreeRows.value));

function materialTreeMoldKey(row = {}) {
  return String(row.moldId ?? row.moldNo ?? row.moldName ?? "unknown");
}

function materialTreeBoardKey(row = {}) {
  return [
    materialTreeMoldKey(row),
    getSharedBoardPartCode(row),
    row.sharedGroupCode || "",
  ].join("|");
}

function createMaterialMoldNode(row = {}) {
  const moldKey = materialTreeMoldKey(row);
  return {
    treeKey: `mold:${moldKey}`,
    treeType: "mold",
    rowType: "mold",
    moldId: row.moldId,
    moldNo: row.moldNo,
    moldName: row.moldName,
    children: [],
    countText: "",
  };
}

function createMaterialBusinessNode(row = {}) {
  const demandType = resolveDemandTypeValue(row);
  return {
    ...row,
    treeKey: `row:${row.rowType}:${row.id ?? row.materialNo ?? row.boardPartCode}`,
    treeType: demandType === "shared_master" ? "shared-master" : demandType,
    children: [],
    countText: "",
  };
}

function createMaterialFollowerNode(row = {}, parentNode = {}) {
  return {
    ...row,
    treeKey: `follower:${row.rowType}:${row.id ?? row.boardPartCode}:${parentNode.treeKey}`,
    treeType: "shared-follower",
    rowType: "shared_follower",
    materialNo: "",
    stockQuantity: undefined,
    status: undefined,
    statusLabel: "",
    createdAt: undefined,
    children: [],
  };
}

function buildMaterialTreeRows(sourceRows = []) {
  const moldMap = new Map();
  const boardMap = new Map();
  const pendingFollowers = [];

  const getMoldNode = (row) => {
    const key = materialTreeMoldKey(row);
    if (!moldMap.has(key)) {
      moldMap.set(key, createMaterialMoldNode(row));
    }
    return moldMap.get(key);
  };

  sourceRows.forEach((row) => {
    if (isSharedFollowerRow(row)) {
      pendingFollowers.push(row);
      return;
    }
    const moldNode = getMoldNode(row);
    const businessNode = createMaterialBusinessNode(row);
    moldNode.children.push(businessNode);
    if (businessNode.treeType === "shared-master") {
      boardMap.set(materialTreeBoardKey(row), businessNode);
    }
  });

  pendingFollowers.forEach((row) => {
    const key = materialTreeBoardKey(row);
    let boardNode = boardMap.get(key);
    if (!boardNode) {
      const moldNode = getMoldNode(row);
      boardNode = createMaterialBusinessNode({
        ...row,
        boardPartCode: getSharedBoardPartCode(row) || row.boardPartCode,
        boardPartName: row.boardPartName,
        materialNo: row.materialNo,
      });
      boardNode.treeType = "shared-master";
      boardNode.children = [];
      moldNode.children.push(boardNode);
      boardMap.set(key, boardNode);
    }
    boardNode.children.push(createMaterialFollowerNode(row, boardNode));
    boardNode.countText = `${boardNode.children.length} 个拼料板`;
  });

  return Array.from(moldMap.values())
    .map((node) => ({
      ...node,
      countText: `${node.children.length} 个物料`,
    }))
    .filter((node) => node.children.length);
}

function toMaterialTreeFlatRow(node = {}, level = 0) {
  const { children, ...row } = node;
  return {
    ...row,
    level,
    childCount: Array.isArray(children) ? children.length : 0,
  };
}

function buildMaterialTreeFlatRows(treeRows = []) {
  const rows = [];
  const expandedMolds = new Set(expandedMaterialMoldKeys.value);
  const expandedBoards = new Set(expandedMaterialBoardKeys.value);

  treeRows.forEach((moldNode) => {
    rows.push(toMaterialTreeFlatRow(moldNode, 0));
    if (!expandedMolds.has(moldNode.treeKey)) {
      return;
    }
    (moldNode.children || []).forEach((businessNode) => {
      rows.push(toMaterialTreeFlatRow(businessNode, 1));
      if (!expandedBoards.has(businessNode.treeKey)) {
        return;
      }
      (businessNode.children || []).forEach((followerNode) => {
        rows.push(toMaterialTreeFlatRow(followerNode, 2));
      });
    });
  });

  return rows;
}

function materialTreeHasChildren(row = {}) {
  return Number(row.childCount || 0) > 0;
}

function materialTreeIsExpanded(row = {}) {
  if (row.treeType === "mold") {
    return expandedMaterialMoldKeys.value.includes(row.treeKey);
  }
  if (row.treeType === "shared-master") {
    return expandedMaterialBoardKeys.value.includes(row.treeKey);
  }
  return false;
}

function toggleMaterialTreeRow(row = {}) {
  if (!materialTreeHasChildren(row)) {
    return;
  }
  if (row.treeType === "mold") {
    const keys = new Set(expandedMaterialMoldKeys.value);
    keys.has(row.treeKey) ? keys.delete(row.treeKey) : keys.add(row.treeKey);
    expandedMaterialMoldKeys.value = Array.from(keys);
    return;
  }
  if (row.treeType === "shared-master") {
    const keys = new Set(expandedMaterialBoardKeys.value);
    keys.has(row.treeKey) ? keys.delete(row.treeKey) : keys.add(row.treeKey);
    expandedMaterialBoardKeys.value = Array.from(keys);
  }
}

function materialTreeMoldDisplay(row = {}) {
  return row.treeType === "mold" ? (row.moldNo || row.moldName || "-") : "";
}

function materialTreeMaterialNoDisplay(row = {}) {
  if (row.treeType === "mold" || row.treeType === "shared-follower") {
    return "";
  }
  return row.materialNo || "-";
}

function materialTreePartCodeDisplay(row = {}) {
  return row.treeType === "mold" ? "" : (row.boardPartCode || "-");
}

function materialTreePartNameDisplay(row = {}) {
  return row.treeType === "mold" ? "" : (row.boardPartName || "-");
}

function materialTreeIsBusinessRow(row = {}) {
  return !["mold", "shared-follower"].includes(row.treeType);
}

function materialTreeBusinessDisplay(row = {}, field) {
  if (!materialTreeIsBusinessRow(row)) {
    return "-";
  }
  return row[field] ?? "-";
}

function materialTreeMaterialDisplay(row = {}) {
  if (!materialTreeIsBusinessRow(row)) {
    return "-";
  }
  return row.materialName || row.materialNo || "-";
}

function materialTreeStockDisplay(row = {}) {
  if (!materialTreeIsBusinessRow(row)) {
    return "-";
  }
  return row.stockQuantity ?? 0;
}

function materialTreeDateDisplay(row = {}) {
  if (!materialTreeIsBusinessRow(row)) {
    return "";
  }
  return formatDateTime(row.createdAt);
}

function materialTreeDemandTypeLabel(row = {}) {
  if (row.treeType === "mold") {
    return "";
  }
  if (row.treeType === "shared-follower") {
    return "拼料板";
  }
  if (row.treeType === "shared-master") {
    return "共料主板";
  }
  return demandTypeBadgeLabel(row);
}

function materialTreeDemandTypeClass(row = {}) {
  if (row.treeType === "shared-follower") {
    return "is-shared";
  }
  return demandTypeBadgeClass(row);
}

function materialTreeRowClassName({ row } = {}) {
  if (row?.treeType === "mold") {
    return "material-tree-table-row is-mold";
  }
  if (row?.treeType === "shared-follower") {
    return "material-tree-table-row is-follower";
  }
  return "material-tree-table-row";
}

function normalizeSupplierOwner(source = {}) {
  const normalizedRow = source?.rowType === "requirement" ? normalizeRequirement(source) : normalizeMaterial(source);
  return {
    ...newSupplierOwner(),
    id: normalizedRow.id,
    rowType: normalizedRow.rowType,
    materialId: normalizedRow.rowType === "material" ? normalizedRow.id : undefined,
    materialRequirementId: normalizedRow.rowType === "requirement" ? normalizedRow.id : undefined,
    materialNo: normalizedRow.materialNo ?? "",
    materialName: normalizedRow.materialName ?? "",
    boardPartCode: normalizedRow.boardPartCode ?? "",
  };
}

function formatSupplierOwnerTitle(owner = {}) {
  const prefix = resolveDemandTypeValue(owner) === "standard" ? "标准物料" : "钢料需求";
  const code = owner.materialNo || owner.boardPartCode;
  const name = owner.materialName;
  return [prefix, code, name].filter(Boolean).join(" / ");
}

function resolveDemandTypeValue(row = {}) {
  if (row.rowType === "requirement") {
    if (row.scopeType === "shared_group") {
      return isSharedFollowerByCode(row) ? "shared_group" : "shared_master";
    }
    return "part";
  }
  if (row.materialCategory === "steel_plate" && row.scopeType === "shared_group") {
    return isSharedFollowerByCode(row) ? "shared_group" : "shared_master";
  }
  if (row.materialCategory === "steel_plate") {
    return row.partId ? "part" : "shared_group";
  }
  return "standard";
}

function getSharedBoardPartCode(row = {}) {
  return row.sharedBoardPartCode || row.sharedGroupCode || "";
}

function isSharedFollowerByCode(row = {}) {
  const currentPartCode = normalizeCodeText(row.boardPartCode);
  const sharedBoardCode = normalizeCodeText(getSharedBoardPartCode(row));
  if (!currentPartCode || !sharedBoardCode) {
    return false;
  }
  return currentPartCode !== sharedBoardCode;
}

function isSharedFollowerRow(row = {}) {
  return row.scopeType === "shared_group" && isSharedFollowerByCode(row);
}

function isSharedMasterRow(row = {}) {
  return resolveDemandTypeValue(row) === "shared_master";
}

function demandTypeBadgeLabel(row = {}) {
  const demandType = resolveDemandTypeValue(row);
  if (demandType === "standard") {
    return "标准需求";
  }
  if (demandType === "shared_master") {
    return "主板";
  }
  if (demandType === "shared_group") {
    return "共料板";
  }
  return "独占料";
}

function demandTypeBadgeClass(row = {}) {
  const demandType = resolveDemandTypeValue(row);
  if (demandType === "standard") {
    return "is-standard";
  }
  if (demandType === "shared_master") {
    return "is-master";
  }
  if (demandType === "shared_group") {
    return "is-shared";
  }
  return "is-exclusive";
}

function cleanupActionLabel(action) {
  if (action === "hard_delete") return "可硬删";
  if (action === "manual_review") return "人工复核";
  if (action === "blocked") return "禁止处理";
  return "-";
}

function cleanupActionTagType(action) {
  if (action === "hard_delete") return "danger";
  if (action === "manual_review") return "warning";
  if (action === "blocked") return "info";
  return "";
}

function applyCategoryDefaults(target) {
  const materialCategory = normalizeMaterialCategory(target.materialCategory, "hardware_standard");
  target.materialCategory = materialCategory;
  target.category = labelMaterialCategory(materialCategory);
  target.materialType = normalizeMaterialType(target.materialType, materialCategory);
  target.inventoryMode = normalizeInventoryMode(target.inventoryMode, materialCategory);
  target.ownershipMode = normalizeOwnershipMode(target.ownershipMode, materialCategory);
  target.dimensionControlMode = normalizeDimensionControlMode(target.dimensionControlMode, materialCategory);
  if (target.isStandard === undefined || target.isStandard === null) {
    target.isStandard = materialCategory === "steel_plate" ? 0 : 1;
  }
  if (materialCategory === "steel_plate") {
    target.materialType = "custom";
    target.inventoryMode = "by_instance";
    target.ownershipMode = "direct_assign";
    target.dimensionControlMode = "size_weight";
    target.isStandard = 0;
    target.unit = target.unit || "PCS";
  }
}

async function loadMaterialList() {
  const response = await listMaterial({
    pageNum: 1,
    pageSize: 1000,
    materialCategory: queryParams.value.materialCategory,
    ownershipMode: queryParams.value.ownershipMode,
    status: queryParams.value.status,
  });
  materialList.value = (response?.rows ?? []).map((item) => normalizeMaterial(item));
}

async function loadRequirementList() {
  const response = await listMaterialRequirement({
    materialCategory: queryParams.value.materialCategory,
    scopeType: queryParams.value.demandType && queryParams.value.demandType !== "standard" ? queryParams.value.demandType : undefined,
  });
  requirementList.value = (response?.data ?? []).map((item) => normalizeRequirement(item));
}

async function getList() {
  loading.value = true;
  try {
    await Promise.all([loadMaterialList(), loadRequirementList()]);
  } finally {
    loading.value = false;
  }
}

async function loadFlowList() {
  flowLoading.value = true;
  try {
    const response = await listMaterialStockFlow(flowQueryParams.value);
    flowList.value = response?.rows || [];
    flowTotal.value = response?.total || 0;
  } finally {
    flowLoading.value = false;
  }
}

function handleTabChange(name) {
  if (name === "flow" && !flowList.value.length) {
    loadFlowList();
  }
}

function handleQuery() {
  if (activeTab.value === "flow") {
    flowQueryParams.value.pageNum = 1;
    loadFlowList();
    return;
  }
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  if (activeTab.value === "flow") {
    flowQueryParams.value = {
      pageNum: 1,
      pageSize: flowQueryParams.value.pageSize || 10,
      flowType: undefined,
      businessType: undefined,
      outboundFlag: undefined,
      materialKeyword: undefined,
      sourceNo: undefined,
      orderNo: undefined,
      moldNo: undefined,
    };
    loadFlowList();
    return;
  }
  queryRef.value?.resetFields();
  queryParams.value.pageNum = 1;
  queryParams.value.pageSize = 10;
  getList();
}

function formatFlowTime(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  const pad = (num) => String(num).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

function selectableRow(row) {
  return row.rowType === "material";
}

function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  multiple.value = selection.length === 0;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = newForm();
  currentPartOptions.value = [];
  applyCategoryDefaults(form.value);
}

function resetSupplierForm() {
  supplierFormRef.value?.resetFields();
  supplierForm.value = {
    ...newSupplierForm(),
    materialId: supplierMaterial.value.materialId,
    materialRequirementId: supplierMaterial.value.materialRequirementId,
  };
}

function resetRequirementForm() {
  requirementFormRef.value?.resetFields();
  requirementForm.value = newRequirementForm();
}

async function loadSupplierPartnerOptions() {
  if (supplierPartnerOptions.value.length) {
    return supplierPartnerOptions.value;
  }
  const response = await listSupplierPartnerOptions();
  supplierPartnerOptions.value = (response?.data || []).map((item) => normalizePartner(item));
  return supplierPartnerOptions.value;
}

async function loadMoldOptions() {
  if (moldOptions.value.length) {
    return moldOptions.value;
  }
  const response = await listMold({ pageNum: 1, pageSize: 1000 });
  moldOptions.value = (response?.rows || []).map((item) => normalizeMoldOption(item));
  return moldOptions.value;
}

async function loadPartOptionsByMoldId(moldId) {
  if (!moldId) {
    currentPartOptions.value = [];
    return [];
  }
  const response = await listPart({ pageNum: 1, pageSize: 1000, moldId });
  currentPartOptions.value = (response?.rows || []).map((item) => normalizePartOption(item));
  return currentPartOptions.value;
}

function findSupplierPartner(supplierId) {
  return supplierPartnerOptions.value.find((item) => String(item.id) === String(supplierId));
}

function handleDefaultSupplierChange(value) {
  const partner = findSupplierPartner(value);
  form.value.supplierName = value ? partner?.partnerName : undefined;
}

function handleSupplierFormPartnerChange(value) {
  const partner = findSupplierPartner(value);
  supplierForm.value.supplierName = value ? partner?.partnerName : undefined;
}

function syncSupplierNameById(target) {
  if (!target?.supplierId) {
    target.supplierName = undefined;
    return;
  }
  const partner = findSupplierPartner(target.supplierId);
  if (partner?.partnerName) {
    target.supplierName = partner.partnerName;
  }
}

function handleMaterialCategoryChange() {
  applyCategoryDefaults(form.value);
}

function handleOwnershipModeChange() {
  form.value.ownershipMode = normalizeOwnershipMode(form.value.ownershipMode, form.value.materialCategory);
}

async function handleFormMoldChange(value) {
  const nextMoldId = toNumber(value);
  form.value.moldId = nextMoldId;
  form.value.partId = undefined;
  await loadPartOptionsByMoldId(nextMoldId);
}

async function loadMaterialSupplierList(owner = supplierMaterial.value) {
  if (!owner?.materialId && !owner?.materialRequirementId) {
    materialSupplierList.value = [];
    return;
  }
  supplierLoading.value = true;
  try {
    const query = {
      pageNum: 1,
      pageSize: 1000,
    };
    if (owner.materialRequirementId) {
      query.materialRequirementId = owner.materialRequirementId;
    } else {
      query.materialId = owner.materialId;
    }
    const response = await listMaterialSupplier(query);
    materialSupplierList.value = (response?.rows || []).map((item) => normalizeMaterialSupplier(item));
  } finally {
    supplierLoading.value = false;
  }
}

async function handleSupplierConfig(row) {
  await loadSupplierPartnerOptions();
  supplierMaterial.value = normalizeSupplierOwner(row);
  resetSupplierForm();
  supplierOpen.value = true;
  await loadMaterialSupplierList();
}

function handleEditSupplier(row) {
  supplierForm.value = {
    ...newSupplierForm(),
    materialId: supplierMaterial.value.materialId,
    materialRequirementId: supplierMaterial.value.materialRequirementId,
    ...normalizeMaterialSupplier(row),
  };
}

async function submitSupplierForm() {
  const valid = await supplierFormRef.value?.validate().catch(() => false);
  if (!valid) {
    return;
  }
  const payload = {
    ...supplierForm.value,
    materialId: supplierMaterial.value.materialId,
    materialRequirementId: supplierMaterial.value.materialRequirementId,
  };
  if (payload.id) {
    await updateMaterialSupplier(payload);
    ElMessage.success("保存成功");
  } else {
    await addMaterialSupplier(payload);
    ElMessage.success("添加成功");
  }
  resetSupplierForm();
  await loadMaterialSupplierList();
  getList();
}

async function handleDeleteSupplier(row) {
  await ElMessageBox.confirm(`是否确认删除供应商“${row.supplierName}”？`, "提示", { type: "warning" });
  await delMaterialSupplier(row.id);
  ElMessage.success("删除成功");
  await loadMaterialSupplierList();
  getList();
}

async function handleAdd() {
  resetForm();
  await Promise.all([loadSupplierPartnerOptions(), loadMoldOptions()]);
  open.value = true;
  title.value = "新增标准物料";
}

async function handleRequirementAdd() {
  resetRequirementForm();
  requirementForm.value.scopeType = "part";
  requirementForm.value.scopeTypeLabel = labelRequirementScope("part");
  await loadMoldOptions();
  currentPartOptions.value = [];
  requirementTitle.value = "新增钢料需求";
  requirementOpen.value = true;
}

async function handleRequirementMoldChange(value) {
  const nextMoldId = toNumber(value);
  requirementForm.value.moldId = nextMoldId;
  requirementForm.value.partId = undefined;
  requirementForm.value.boardPartCode = "";
  requirementForm.value.boardPartName = "";
  const selectedMold = moldOptions.value.find((item) => Number(item.id) === Number(nextMoldId));
  requirementForm.value.moldNo = selectedMold?.moldNo || "";
  requirementForm.value.moldName = selectedMold?.moldName || "";
  await loadPartOptionsByMoldId(nextMoldId);
}

function handleRequirementPartChange(value) {
  const nextPartId = toNumber(value);
  requirementForm.value.partId = nextPartId;
  const selectedPart = currentPartOptions.value.find((item) => Number(item.id) === Number(nextPartId));
  requirementForm.value.boardPartCode = selectedPart?.partNo || "";
  requirementForm.value.boardPartName = selectedPart?.partName || "";
}

async function handleRequirementUpdate(row) {
  resetRequirementForm();
  const id = row?.id;
  if (!id) {
    ElMessage.warning("请选择一条需要修改的钢料需求");
    return;
  }
  const response = await getMaterialRequirement(id);
  const detail = normalizeRequirement(response?.data || response);
  requirementForm.value = {
    ...newRequirementForm(),
    ...normalizeRequirement(row || {}),
    ...detail,
  };
  requirementTitle.value = "修改钢料需求";
  requirementOpen.value = true;
}

async function handleUpdate(row) {
  resetForm();
  await Promise.all([loadSupplierPartnerOptions(), loadMoldOptions()]);
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的标准物料");
    return;
  }
  const pickedRow = row || materialList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalizeMaterial(pickedRow);
  const detailResponse = await getMaterial(id);
  const detailData = normalizeMaterial(detailResponse?.data || detailResponse);
  form.value = { ...newForm(), ...rowData, ...detailData };
  form.value.id = detailData.id ?? rowData.id ?? id;
  if (form.value.moldId) {
    await loadPartOptionsByMoldId(form.value.moldId);
  }
  applyCategoryDefaults(form.value);
  syncSupplierNameById(form.value);
  open.value = true;
  title.value = "修改标准物料";
}

async function handleDisable(row) {
  await ElMessageBox.confirm(
    `停用后物料“${row.materialNo || row.materialName || "-"}”将不能再用于新的业务单据，历史数据不受影响，是否继续？`,
    "提示",
    { type: "warning" }
  );
  await disableMaterial(row.id, { reason: "手工停用" });
  ElMessage.success("停用成功");
  getList();
}

async function handleEnable(row) {
  await ElMessageBox.confirm(
    `恢复后物料“${row.materialNo || row.materialName || "-"}”可再次用于新业务，是否继续？`,
    "提示",
    { type: "warning" }
  );
  await enableMaterial(row.id);
  ElMessage.success("恢复成功");
  getList();
}

function selectableCleanupRow(row) {
  return row.recommendedAction === "hard_delete";
}

function handleCleanupSelectionChange(selection) {
  cleanupSelectedRows.value = selection;
}

async function loadCleanupPreview() {
  cleanupLoading.value = true;
  try {
    await scanOrphanMaterials();
    const response = await previewMaterialCleanup();
    cleanupRows.value = (response?.data?.rows || response?.data || []).map((item) => normalizeCleanupRow(item));
    cleanupSelectedRows.value = [];
  } finally {
    cleanupLoading.value = false;
  }
}

async function openCleanupDialog() {
  cleanupOpen.value = true;
  await loadCleanupPreview();
}

async function handleHardDeleteDirtyMaterials() {
  const materialIds = cleanupSelectedRows.value.map((item) => item.materialId).filter(Boolean);
  if (!materialIds.length) {
    ElMessage.warning("请选择可硬删的脏数据物料");
    return;
  }
  await ElMessageBox.confirm(
    `是否确认硬删除 ${materialIds.length} 条脏数据物料？该操作不可恢复。`,
    "提示",
    { type: "warning" }
  );
  await hardDeleteDirtyMaterials({ materialIds });
  ElMessage.success("清理成功");
  await Promise.all([getList(), loadCleanupPreview()]);
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    applyCategoryDefaults(form.value);
    syncSupplierNameById(form.value);
    if (form.value.id) {
      await updateMaterial(form.value);
      ElMessage.success("修改成功");
    } else {
      await addMaterial(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}

function submitRequirementForm() {
  requirementFormRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (requirementForm.value.id) {
      await updateMaterialRequirement({
        id: requirementForm.value.id,
        materialName: requirementForm.value.materialName,
        materialCategory: requirementForm.value.materialCategory,
        length: requirementForm.value.length,
        width: requirementForm.value.width,
        height: requirementForm.value.height,
        quantity: requirementForm.value.quantity,
        unit: requirementForm.value.unit,
        remark: requirementForm.value.remark,
      });
      ElMessage.success("修改成功");
    } else {
      await addMaterialRequirement({
        moldId: requirementForm.value.moldId,
        partId: requirementForm.value.partId,
        scopeType: requirementForm.value.scopeType || "part",
        materialCategory: requirementForm.value.materialCategory,
        materialName: requirementForm.value.materialName,
        quantity: requirementForm.value.quantity,
        unit: requirementForm.value.unit,
        remark: requirementForm.value.remark,
      });
      ElMessage.success("新增成功");
    }
    requirementOpen.value = false;
    getList();
  });
}

function handleDelete(row) {
  const selectedRows = row ? [row] : rows.value;
  if (!selectedRows.length) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  const materialIds = selectedRows.filter((item) => item.rowType === "material").map((item) => item.id);
  const requirementIds = selectedRows.filter((item) => item.rowType === "requirement").map((item) => item.id);
  const label = row?.materialNo || row?.materialName || row?.boardPartCode || `${selectedRows.length} 条记录`;
  ElMessageBox.confirm(`是否确认删除“${label}”？`, "提示", { type: "warning" })
    .then(async () => {
      if (materialIds.length) {
        await delMaterial(materialIds.join(","));
      }
      if (requirementIds.length) {
        await delMaterialRequirement(requirementIds.join(","));
      }
    })
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

function cancel() {
  open.value = false;
  resetForm();
}

function cancelRequirementForm() {
  requirementOpen.value = false;
  resetRequirementForm();
}

function handleRequirementDelete(row) {
  const selectedRows = row ? [row] : rows.value.filter((item) => item.rowType === "requirement");
  const ids = selectedRows.map((item) => item.id).filter(Boolean);
  const label = row?.materialName || row?.boardPartCode || `${selectedRows.length} 条钢料需求`;
  if (!ids.length) {
    ElMessage.warning("请选择需要删除的钢料需求");
    return;
  }
  ElMessageBox.confirm(`是否确认删除钢料需求“${label}”？`, "提示", { type: "warning" })
    .then(() => delMaterialRequirement(ids.join(",")))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

onMounted(() => {
  applyCategoryDefaults(form.value);
  loadSupplierPartnerOptions();
  getList();
});

onActivated(() => {
  getList();
});
</script>

<style scoped>
.app-container {
  padding-left: 8px;
  padding-right: 8px;
}

.query-form {
  margin-bottom: 12px;
}

.text-muted {
  color: #909399;
}

:global(.material-supplier-dialog) {
  max-width: 1180px;
}

:global(.material-supplier-dialog .el-dialog__body) {
  overflow-x: auto;
}

.supplier-config-form,
.material-supplier-table {
  min-width: 920px;
}

.supplier-form-actions :deep(.el-form-item__content) {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  width: 100%;
}

.material-manage-table__material-cell {
  display: flex;
  align-items: center;
  justify-content: center;
}

.material-manage-table__material-name {
  color: #2f3b52;
  line-height: 1.3;
}

.material-manage-table__part-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  line-height: 1.25;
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

.cleanup-toolbar {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 12px;
}

.cleanup-toolbar__actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.cleanup-summary {
  display: flex;
  gap: 20px;
  margin-bottom: 12px;
  color: #5b6472;
  font-size: 13px;
}

.material-table :deep(.cell) {
  padding-top: 2px;
  padding-bottom: 2px;
  padding-left: 6px;
  padding-right: 6px;
}

.material-table :deep(.material-tree-table-row .el-table__cell) {
  background: #fff;
}

.material-tree-table__mold-cell {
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

.material-tree-table__mold-no,
.material-tree-table__count {
  flex-basis: 100%;
  text-align: center;
}

.material-tree-table__toggle {
  width: 22px;
  height: 22px;
  padding: 0;
  color: var(--el-text-color-secondary);
  vertical-align: middle;
}

.material-tree-table__toggle:focus,
.material-tree-table__toggle:hover {
  color: var(--el-text-color-secondary);
}

.material-tree-table__mold-cell .material-tree-table__toggle {
  position: absolute;
  left: 4px;
}

.material-tree-table__mold-no {
  color: var(--el-text-color-primary);
  font-weight: 600;
  line-height: 1.2;
  word-break: break-word;
}

.material-tree-table__part-cell {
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

.material-tree-table__toggle-spacer {
  display: inline-block;
  width: 14px;
  height: 22px;
}

.material-tree-table__part-cell .material-tree-table__toggle {
  width: 18px;
  margin-left: -4px;
}

.material-tree-table__count {
  font-size: 12px;
  color: #55729a;
  font-weight: 600;
  line-height: 1.2;
}

.material-table :deep(.material-table__action-column .cell) {
  display: flex;
  justify-content: center;
  gap: 2px;
}

.material-table :deep(.el-button + .el-button) {
  margin-left: 4px;
}
</style>
