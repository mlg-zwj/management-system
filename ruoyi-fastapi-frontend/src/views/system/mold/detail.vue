<template>
  <div class="app-container" v-loading="loading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="page-title">模具详情 - {{ mold.moldNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button type="warning" @click="handleDesignChange">申请设计变更</el-button>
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
              <el-descriptions-item label="实际完成">
                <span>{{ formatDate(mold.actualEndTime) }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="生产完成">
                <span>{{ formatDate(mold.productionEndTime) }}</span>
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
                <span class="stat-value">{{ mold.completedQuantity ?? 0 }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="tabs-section">
      <el-tabs v-model="activeTab" class="project-tabs">
        <el-tab-pane label="关联零件" name="parts">
          <el-table :data="partList" border stripe>
            <el-table-column align="center" label="零件编号" min-width="140" prop="partNo" />
            <el-table-column align="center" label="零件名称" min-width="180" prop="partName" show-overflow-tooltip />
            <el-table-column align="center" label="分类" min-width="120" prop="category" />
            <el-table-column align="center" label="材料" min-width="120" prop="material" />
            <el-table-column align="center" label="数量" min-width="90" prop="quantity" />
            <el-table-column align="center" label="完成数量" min-width="100" prop="completedQuantity" />
            <el-table-column align="center" label="图号" min-width="140" prop="drawingNo" />
            <el-table-column align="center" label="状态" min-width="110">
              <template #default="scope">
                <el-tag :type="partStatusTag(scope.row.status)">{{ partStatusLabel(scope.row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column align="center" fixed="right" label="操作" width="180">
              <template #default="scope">
                <el-tooltip content="详情" placement="top">
                  <el-button link type="primary" icon="View" @click.stop="handlePartDetail(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="修改" placement="top">
                  <el-button link type="primary" icon="Edit" @click.stop="handlePartEdit(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="删除" placement="top">
                  <el-button link type="primary" icon="Delete" @click.stop="handlePartDelete(scope.row)"></el-button>
                </el-tooltip>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!partList.length" description="暂无零件数据" />
        </el-tab-pane>

        <el-tab-pane label="BOM清单" name="bom">
          <el-table :data="bomList" border stripe>
            <el-table-column align="center" label="物料名称" min-width="180" prop="materialName" show-overflow-tooltip />
            <el-table-column align="center" label="规格型号" min-width="180" prop="specification" show-overflow-tooltip />
            <el-table-column align="center" label="需求数量" min-width="90" prop="quantity" />
            <el-table-column align="center" label="单位" min-width="80" prop="unit" />
            <el-table-column align="center" label="库存数量" min-width="100" prop="stockQuantity" />
            <el-table-column align="center" label="缺料数量" min-width="100">
              <template #default="scope">
                <span :style="{ color: scope.row.shortageQuantity > 0 ? 'red' : 'green' }">
                  {{ scope.row.shortageQuantity }}
                </span>
              </template>
            </el-table-column>
            <el-table-column align="center" label="采购状态" min-width="110">
              <template #default="scope">
                <el-tag :type="scope.row.isPurchased === 1 ? 'success' : 'danger'">
                  {{ scope.row.isPurchased === 1 ? '已采购' : '未采购' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column align="center" label="预计到货" min-width="120">
              <template #default="scope">{{ formatDate(scope.row.expectedDate) }}</template>
            </el-table-column>
            <el-table-column align="center" fixed="right" label="操作" width="180">
              <template #default="scope">
                <el-tooltip content="详情" placement="top">
                  <el-button link type="primary" icon="View" @click.stop="handleBomDetail(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="修改" placement="top">
                  <el-button link type="primary" icon="Edit" @click.stop="handleBomEdit(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="删除" placement="top">
                  <el-button link type="primary" icon="Delete" @click.stop="handleBomDelete(scope.row)"></el-button>
                </el-tooltip>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="金额信息" name="amount">
          <div v-loading="amountLoading">
            <el-table :data="amountTableData" border stripe>
              <el-table-column align="center" label="单价" min-width="120" prop="unitPrice" />
              <el-table-column align="center" label="数量" min-width="100" prop="quantity" />
              <el-table-column align="center" label="总金额" min-width="120" prop="totalAmount" />
              <el-table-column align="center" label="税率" min-width="100" prop="taxRateText" />
              <el-table-column align="center" label="税额" min-width="120" prop="taxAmount" />
              <el-table-column align="center" label="未税金额" min-width="120" prop="pretaxAmount" />
              <el-table-column align="center" label="金额类型" min-width="120" prop="amountTypeLabel" />
              <el-table-column align="center" label="备注" min-width="180" prop="remark" show-overflow-tooltip />
              <el-table-column align="center" fixed="right" label="操作" width="180">
                <template #default="scope">
                  <el-tooltip content="详情" placement="top">
                    <el-button link type="primary" icon="View" @click.stop="handleAmountDetail(scope.row)"></el-button>
                  </el-tooltip>
                  <el-tooltip content="修改" placement="top">
                    <el-button link type="primary" icon="Edit" @click.stop="handleAmountEdit(scope.row)"></el-button>
                  </el-tooltip>
                  <el-tooltip content="删除" placement="top">
                    <el-button link type="primary" icon="Delete" @click.stop="handleAmountDelete(scope.row)"></el-button>
                  </el-tooltip>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>
      </el-tabs>
      <div class="tabs-actions">
        <el-button v-if="activeTab === 'amount'" class="tabs-action" link type="primary" :icon="Plus" @click="handleAddAmount">
          新增信息
        </el-button>
        <el-button v-if="activeTab === 'parts'" class="tabs-action" link type="primary" :icon="Plus" @click="handleAddPart">
          新增零件
        </el-button>
        <div v-if="activeTab === 'bom'" class="bom-buttons">
          <el-button class="tabs-action" link type="primary" @click="handleGeneratePurchaseRequest">
            生成采购申请
          </el-button>
          <el-button class="tabs-action" link type="primary" :icon="Plus" @click="handleAddBom">
            新增物料
          </el-button>
        </div>
        <el-button class="tabs-action" link type="primary" :icon="RefreshRight" @click="handleRefreshCurrentTab">
          刷新
        </el-button>
      </div>
    </div>

    <PartDrawer
      ref="partDrawerRef"
      v-model="partDrawerVisible"
      :mold-id="Number(mold.id)"
      :mold-no="mold.moldNo || ''"
      @success="handlePartDrawerSuccess"
    />

    <el-dialog v-model="bomDialogVisible" :title="bomDialogTitle" width="800px" append-to-body>
      <el-form ref="bomFormRef" :model="bomForm" :rules="bomRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="BOM编号" prop="bomNo">
              <el-input v-model="bomForm.bomNo" placeholder="请输入BOM编号" />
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
            <el-form-item label="物料名称" prop="materialId">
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
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input v-model="bomForm.specification" placeholder="规格型号" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="bomForm.unit" placeholder="KG/PCS/SET" disabled />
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

    <el-dialog title="修改模具" v-model="editDialogVisible" width="820px" append-to-body>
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
              <el-input v-model="editForm.moldType" placeholder="请输入模具类型" />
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
            <el-form-item label="实际完成" prop="actualEndTime">
              <el-date-picker v-model="editForm.actualEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生产完成" prop="productionEndTime">
              <el-date-picker v-model="editForm.productionEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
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

    <el-dialog v-model="amountDialogVisible" :title="amountDialogTitle" width="800px" append-to-body>
      <el-form ref="amountFormRef" :model="amountForm" label-width="120px">
        <el-row :gutter="20">
          <el-col :xs="24" :md="8">
            <el-form-item label="单价">
              <el-input-number v-model="amountForm.unitPrice" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="数量">
              <el-input-number v-model="amountForm.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="总金额">
              <el-input-number v-model="amountForm.totalAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :xs="24" :md="8">
            <el-form-item label="税率">
              <el-input-number v-model="amountForm.taxRate" :min="0" :max="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="税额">
              <el-input-number v-model="amountForm.taxAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-form-item label="未税金额">
              <el-input-number v-model="amountForm.pretaxAmount" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="金额类型">
          <el-select v-model="amountForm.amountType" style="width: 100%">
            <el-option label="新模" value="new_mold" />
            <el-option label="改模" value="modify_mold" />
            <el-option label="修模" value="repair_mold" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="amountForm.remark" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="amountDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="amountSubmitting" @click="submitAmountForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.bom-buttons {
  display: inline-flex;
  gap: 10px;
  margin-right: 10px;
}
</style>

<script setup name="MoldDetail">
import { Plus, RefreshRight, View, Edit, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { listBom, addBom, updateBom, delBom, getBom } from '@/api/system/bom'
import { listMaterial } from '@/api/master/material'
import { getMold, updateMold, getMoldAmount, addMoldAmount, updateMoldAmount, delMoldAmount, listMoldAmountByMoldId } from '@/api/system/mold'
import { listPart, delPart } from '@/api/system/part'
import { listProject } from '@/api/system/project'
import { addPurchaseRequest, addPurchaseRequestDetail } from '@/api/purchase/request'
import { parseTime } from '@/utils/ruoyi'
import PartDrawer from './components/PartDrawer.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const amountLoading = ref(false)
const amountSaving = ref(false)
const activeTab = ref('parts')

const mold = ref({})
const moldAmountList = ref([])
const amountForm = ref(newAmountForm())
const partList = ref([])
const bomList = ref([])
const materialOptions = ref([])

const partDrawerVisible = ref(false)
const partDrawerRef = ref()
const bomDialogVisible = ref(false)
const bomDialogTitle = ref('新增BOM')
const bomSubmitting = ref(false)
const bomFormRef = ref()
const bomForm = ref(newBomForm())

const amountDialogVisible = ref(false)
const amountDialogTitle = ref('新增金额')
const amountSubmitting = ref(false)
const amountFormRef = ref()

const editDialogVisible = ref(false)
const editSaving = ref(false)
const editFormRef = ref()
const editForm = ref(newEditForm())
const projectOptions = ref([])

const bomRules = {
  bomNo: [{ required: true, message: 'BOM编号不能为空', trigger: 'blur' }],
  materialId: [{ required: true, message: '请选择物料', trigger: 'change' }],
  quantity: [{ required: true, message: '数量不能为空', trigger: 'blur' }],
}

const editRules = {
  projectId: [{ required: true, message: '请选择关联项目', trigger: 'change' }],
  moldNo: [{ required: true, message: '模具编号不能为空', trigger: 'blur' }],
  moldName: [{ required: true, message: '模具名称不能为空', trigger: 'blur' }],
  status: [{ required: true, message: '状态不能为空', trigger: 'change' }],
}

const statusLabel = computed(() => moldStatusLabel(mold.value?.status))
const statusTagType = computed(() => moldStatusTag(mold.value?.status))
const assemblyStatusLabel = computed(() => moldAssemblyStatusLabel(mold.value?.assemblyStatus))
const assemblyStatusTagType = computed(() => moldAssemblyStatusTag(mold.value?.assemblyStatus))
const outsourceLabel = computed(() => (Number(mold.value?.isOutsourced) === 1 ? '外协' : '自制'))
const outsourceTagType = computed(() => (Number(mold.value?.isOutsourced) === 1 ? 'danger' : 'success'))
const materialCompleteLabel = computed(() => booleanStatusLabel(mold.value?.materialComplete))
const materialCompleteTag = computed(() => booleanStatusTag(mold.value?.materialComplete))
const partCompleteLabel = computed(() => booleanStatusLabel(mold.value?.partComplete))
const partCompleteTag = computed(() => booleanStatusTag(mold.value?.partComplete))
const showOutsourceFields = computed(() => Number(mold.value?.isOutsourced) === 1)
const showAssemblyStatus = computed(() => {
  const status = mold.value?.status
  const assemblyStatus = Number(mold.value?.assemblyStatus)
  return status === 'assembling' || [0, 1, 2, 3].includes(assemblyStatus)
})

const completionProgress = computed(() => {
  const quantity = Number(mold.value?.quantity ?? 0)
  const completedQuantity = Number(mold.value?.completedQuantity ?? 0)

  if (quantity > 0) {
    return Math.max(0, Math.min(100, Math.round((completedQuantity / quantity) * 100)))
  }

  return (
    {
      designing: 20,
      machining: 55,
      assembling: 80,
      completed: 100,
    }[mold.value?.status] || 0
  )
})

const selectedEditProjectNo = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(editForm.value.projectId))
  return selectedProject?.projectNo ?? selectedProject?.project_no ?? editForm.value.projectNo ?? ''
})

const displayProjectLabel = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(mold.value.projectId))
  return projectOptionLabel(selectedProject || { id: mold.value.projectId })
})

const displayProjectNo = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(mold.value.projectId))
  return selectedProject?.projectNo ?? selectedProject?.project_no ?? mold.value.projectNo ?? '-'
})

const amountTableData = computed(() => 
  moldAmountList.value.map(item => ({
    id: item.id,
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

function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => item.id === materialId)
  if (selected) {
    bomForm.value.materialName = selected.materialName
    bomForm.value.specification = selected.specification
    bomForm.value.unit = selected.unit
    bomForm.value.stockQuantity = selected.stockQuantity || 0
  }
}

async function loadMaterialOptions() {
  const res = await listMaterial({ pageNum: 1, pageSize: 1000 })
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
    actualEndTime: undefined,
    productionEndTime: undefined,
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
    actualEndTime: dateOf(src.actualEndTime ?? src.actual_end_time),
    productionEndTime: dateOf(src.productionEndTime ?? src.production_end_time),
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

async function getDetail() {
  loading.value = true
  try {
    const response = await getMold(route.params.moldId)
    mold.value = dataOf(response)
    await Promise.allSettled([getRelatedData(), getAmountDetail(), loadProjectOptions()])
  } finally {
    loading.value = false
  }
}

async function loadProjectOptions() {
  const res = await listProject({ pageNum: 1, pageSize: 1000 })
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

async function getRelatedData() {
  const moldId = mold.value?.id || route.params.moldId
  const [partResponse, bomResponse] = await Promise.allSettled([listPart({ moldId }), listBom({ moldId })])

  partList.value = partResponse.status === 'fulfilled' ? rowsOf(partResponse.value) : []
  bomList.value = bomResponse.status === 'fulfilled' ? rowsOf(bomResponse.value) : []
}

async function getAmountDetail() {
  amountLoading.value = true
  try {
    let amountList = []
    try {
      const response = await listMoldAmountByMoldId(route.params.moldId)
      amountList = response?.data ?? []
      if (!Array.isArray(amountList)) {
        amountList = []
      }
    } catch (error) {
      console.warn('listMoldAmountByMoldId failed, falling back to getMoldAmount:', error)
      const response = await getMoldAmount(route.params.moldId)
      const amountData = dataOf(response)
      amountList = amountData ? [amountData] : []
    }
    moldAmountList.value = amountList
  } finally {
    amountLoading.value = false
  }
}



function handleAddAmount() {
  amountForm.value = {
    ...newAmountForm(),
    moldId: mold.value?.id,
    moldNo: mold.value?.moldNo,
    projectId: mold.value?.projectId,
  }
  amountDialogTitle.value = '新增金额'
  amountDialogVisible.value = true
}

function handleAmountDetail(row) {
  ElMessage.info('金额详情功能待完善')
}

function handleAmountEdit(row) {
  const amountData = moldAmountList.value.find(item => item.id === row.id)
  amountForm.value = {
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
    // 生成采购申请单号
    const now = new Date()
    const year = now.getFullYear()
    const month = String(now.getMonth() + 1).padStart(2, '0')
    const day = String(now.getDate()).padStart(2, '0')
    const hours = String(now.getHours()).padStart(2, '0')
    const minutes = String(now.getMinutes()).padStart(2, '0')
    const seconds = String(now.getSeconds()).padStart(2, '0')
    const requestNo = `PR${year}${month}${day}${hours}${minutes}${seconds}`
    
    // 创建采购申请单
    const purchaseRequest = {
      requestNo: requestNo,
      requestType: 1, // 1-BOM驱动
      title: `模具${mold.value.moldNo}采购申请`,
      expectedDate: new Date().toISOString().split('T')[0],
      remark: `由模具${mold.value.moldNo}的BOM清单自动生成`
    }
    
    const requestResponse = await addPurchaseRequest(purchaseRequest)
    const requestId = requestResponse.data.id
    
    // 为每个需要采购的物料创建采购申请详情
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
      '采购申请生成成功，是否立即跳转到提交界面？',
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
      ElMessage.success('采购申请生成成功')
      return
    }
    console.error('生成采购申请失败:', error)
    ElMessage.error('生成采购申请失败，请重试')
  }
}

function handlePartEdit(row) {
  partDrawerRef.value?.openEdit(row)
}

async function handlePartDrawerSuccess() {
  await getRelatedData()
}

async function handleAddBom() {
  await loadMaterialOptions()
  bomForm.value = newBomForm()
  bomForm.value.moldId = mold.value?.id
  bomDialogTitle.value = '新增BOM'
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
  ElMessage.info('BOM详情功能待完善')
}

async function handleBomEdit(row) {
  await loadMaterialOptions()
  const detail = dataOf(await getBom(row.id))
  bomForm.value = {
    ...newBomForm(),
    ...detail
  }
  bomDialogTitle.value = '修改BOM'
  bomDialogVisible.value = true
}

async function handleBomDelete(row) {
  ElMessageBox.confirm('是否确认删除该BOM？', '系统提示', { type: 'warning' })
    .then(() => delBom(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getRelatedData()
    })
    .catch(() => {})
}

async function submitBomForm() {
  await bomFormRef.value?.validate()
  bomSubmitting.value = true
  try {
    if (bomForm.value.id) {
      await updateBom(bomForm.value)
      ElMessage.success('修改成功')
    } else {
      await addBom(bomForm.value)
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

async function handleRefreshCurrentTab() {
  if (activeTab.value === 'amount') {
    await getAmountDetail()
    return
  }

  if (activeTab.value === 'parts' || activeTab.value === 'bom') {
    await getRelatedData()
    return
  }

  await getDetail()
}

function goBack() {
  router.back()
}

function moldStatusLabel(value) {
  return (
    {
      designing: '设计中',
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
      pending: '待处理',
      designing: '设计中',
    }[value] || value || '-'
  )
}

function partStatusTag(value) {
  return (
    {
      completed: 'success',
      machining: 'warning',
      pending: 'info',
      designing: 'primary',
    }[value] || 'info'
  )
}

function formatDate(value) {
  if (!value) {
    return '-'
  }
  return parseTime(value, '{y}-{m}-{d}') || '-'
}

onMounted(() => {
  getDetail()
})
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.tabs-section {
  position: relative;
}

.tabs-actions {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 40px;
  padding: 0 4px;
}

.tabs-action {
  height: 40px;
  padding: 0 4px;
}

.project-tabs :deep(.el-tabs__header) {
  padding-right: 360px;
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
