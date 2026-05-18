<template>
  <div class="app-container" v-loading="loading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="page-title">零件详情 - {{ part.partNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button @click="handleRecheckPart">重校验</el-button>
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
              <el-descriptions-item label="零件编号">
                <span>{{ part.partNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="零件名称">
                <span>{{ part.partName || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="关联模具">
                <span>{{ part.moldNo || part.moldId || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="材质">
                <span>{{ part.material || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="重量(KG)">
                <span>{{ part.weight ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图号">
                <span>{{ part.drawingNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图纸版本">
                <span>{{ part.drawingVersion || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="工艺路线">
                <span>{{ displayProcessName || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="数量">
                <span>{{ part.quantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="完成数量">
                <span>{{ part.completedQuantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="长度(mm)">
                <span>{{ part.length ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="宽度(mm)">
                <span>{{ part.width ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="高度(mm)">
                <span>{{ part.height ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="尺寸规格">
                <span>{{ part.dimension || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="硬度要求">
                <span>{{ part.hardness || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="表面处理">
                <span>{{ part.surfaceTreatment || '-' }}</span>
              </el-descriptions-item>
            </el-descriptions>
          </el-form>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="6">
        <el-card class="mb20 info-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>零件进度</span>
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
            </div>

            <div class="progress-stats">
              <div class="stat-item">
                <span class="stat-label">计划数</span>
                <span class="stat-value">{{ part.quantity ?? 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">完成数</span>
                <span class="stat-value">{{ part.completedQuantity ?? 0 }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div class="tabs-section">
      <el-tabs v-model="activeTab" class="project-tabs">
        <el-tab-pane label="关联工序" name="operation">
          <div class="operation-panel">
            <div class="operation-panel__header">
              <div>
                <div class="operation-panel__title">工艺路线</div>
                <div class="operation-panel__subtitle">
                  当前工艺：
                  <span>{{ displayProcessName || '未绑定工艺路线' }}</span>
                </div>
              </div>
              <el-tag v-if="displayProcessName" type="success" effect="light">
                已关联 {{ operationList.length }} 道工序
              </el-tag>
            </div>

            <el-alert
              v-if="!currentProcessId"
              title="当前零件还没有绑定工艺路线，绑定后这里会自动展示对应工序。"
              type="info"
              :closable="false"
              class="operation-panel__alert"
            />

            <el-table
              v-else
              ref="operationTableRef"
              v-loading="operationLoading"
              :data="operationList"
              border
              stripe
              row-key="operationId"
              :row-class-name="getOperationRowClassName"
              @expand-change="handleOperationExpandChange"
            >
              <el-table-column type="expand" width="48">
                <template #default="scope">
                  <div v-if="hasFaceDetails(scope.row)" class="operation-face-panel">
                    <el-table :data="getFaceRows(scope.row)" border stripe size="small">
                      <el-table-column align="center" label="顺序" width="68" prop="sequence" />
                      <el-table-column align="center" label="面别" width="80" prop="faceCode" />
                      <el-table-column align="center" label="面名称" width="84" prop="faceName" show-overflow-tooltip />
                      <el-table-column align="center" label="面工时(小时)" width="110">
                        <template #default="faceScope">
                          <el-tooltip v-if="getFaceHoursTooltip(faceScope.row)" placement="top" effect="dark">
                            <template #content>
                              <div class="hours-breakdown-tooltip">{{ getFaceHoursTooltip(faceScope.row) }}</div>
                            </template>
                            <span class="hours-tooltip-trigger">{{ formatHours(faceScope.row.planHours) }}</span>
                          </el-tooltip>
                          <span v-else>{{ formatHours(faceScope.row.planHours) }}</span>
                        </template>
                      </el-table-column>
                      <el-table-column align="center" label="面预留(小时)" width="118">
                        <template #default="faceScope">
                          <el-tooltip v-if="getFaceReserveTooltip(faceScope.row)" placement="top" effect="dark">
                            <template #content>
                              <div class="hours-breakdown-tooltip">{{ getFaceReserveTooltip(faceScope.row) }}</div>
                            </template>
                            <span class="hours-tooltip-trigger">{{ formatHours(faceScope.row.reserveHours) }}</span>
                          </el-tooltip>
                          <span v-else>{{ formatHours(faceScope.row.reserveHours) }}</span>
                        </template>
                      </el-table-column>
                      <el-table-column align="center" label="需求校验" min-width="260">
                        <template #default="faceScope">
                          <el-tooltip v-if="getFaceRequirementTooltip(faceScope.row, scope.row)" placement="top" effect="dark">
                            <template #content>
                              <div class="hours-breakdown-tooltip">{{ getFaceRequirementTooltip(faceScope.row, scope.row) }}</div>
                            </template>
                            <el-tag :type="getFaceRequirementTagType(faceScope.row, scope.row)" effect="light">
                              {{ getFaceRequirementLabel(faceScope.row, scope.row) }}
                            </el-tag>
                          </el-tooltip>
                          <el-tag v-else :type="getFaceRequirementTagType(faceScope.row, scope.row)" effect="light">
                            {{ getFaceRequirementLabel(faceScope.row, scope.row) }}
                          </el-tag>
                        </template>
                      </el-table-column>
                      <el-table-column align="center" label="备注" min-width="140" prop="remark" show-overflow-tooltip />
                    </el-table>
                  </div>
                  <el-empty v-else :description="getFaceEmptyDescription(scope.row)" :image-size="72" />
                </template>
              </el-table-column>
              <el-table-column align="center" label="顺序" width="68" prop="sequence" />
              <el-table-column
                align="center"
                label="工序编号"
                width="110"
                prop="operationNo"
                show-overflow-tooltip
                class-name="operation-code-column"
              />
              <el-table-column
                align="center"
                label="工序名称"
                width="96"
                prop="operationName"
                show-overflow-tooltip
                class-name="operation-name-column"
              />
              <el-table-column align="center" label="工时(小时)" width="100">
                <template #default="scope">
                  <el-tooltip v-if="getOperationHoursTooltip(scope.row)" placement="top" effect="dark">
                    <template #content>
                      <div class="hours-breakdown-tooltip">{{ getOperationHoursTooltip(scope.row) }}</div>
                    </template>
                    <span class="hours-tooltip-trigger">{{ formatHours(scope.row.hours) }}</span>
                  </el-tooltip>
                  <span v-else>{{ formatHours(scope.row.hours) }}</span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="预留时间(小时)" width="126" class-name="reserve-hours-column">
                <template #default="scope">
                  <el-tooltip v-if="getOperationReserveTooltip(scope.row)" placement="top" effect="dark">
                    <template #content>
                      <div class="hours-breakdown-tooltip">{{ getOperationReserveTooltip(scope.row) }}</div>
                    </template>
                    <span class="hours-tooltip-trigger">{{ formatHours(scope.row.reserveHours) }}</span>
                  </el-tooltip>
                  <span v-else>{{ formatHours(scope.row.reserveHours) }}</span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="面明细" width="180" class-name="face-summary-column">
                <template #default="scope">
                  <el-tag :type="getOperationFaceSummaryTagType(scope.row)" effect="light">
                    {{ formatOperationFaceSummary(scope.row) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="需求校验" width="220" class-name="requirement-check-column">
                <template #default="scope">
                  <el-tooltip :content="getProgramValidationTooltip(scope.row)" placement="top">
                    <el-tag :type="getProgramValidationTagType(scope.row)" effect="light">
                      {{ getProgramValidationLabel(scope.row) }}
                    </el-tag>
                  </el-tooltip>
                </template>
              </el-table-column>
              <el-table-column align="center" label="状态" width="112">
                <template #default="scope">
                  <el-tag :type="getOperationStatusTagType(scope.row)" effect="light">
                    {{ getOperationStatusLabel(scope.row) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="工作中心/工位" width="132" prop="workstation" show-overflow-tooltip />
              <el-table-column align="center" label="是否委外" width="90">
                <template #default="scope">
                  <el-tag :type="Number(scope.row.isOutsourceable) === 1 ? 'warning' : 'info'" effect="light">
                    {{ Number(scope.row.isOutsourceable) === 1 ? '是' : '否' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" fixed="right" label="操作" width="124">
                <template #default="scope">
                  <div class="operation-actions">
                    <el-button
                      v-if="!supportsFaceDetail(scope.row)"
                      link
                      type="primary"
                      @click="handleOpenOperationEditDialog(scope.$index)"
                    >
                      编辑
                    </el-button>
                    <el-button
                      v-if="supportsFaceDetail(scope.row)"
                      link
                      type="primary"
                      @click="handleOpenFaceDialog(scope.$index)"
                    >
                      {{ getFaceConfigActionLabel(scope.row) }}
                    </el-button>
                    <el-button link type="danger" @click="handleDeleteOperation(scope.$index, scope.row)">
                      删除
                    </el-button>
                  </div>
                </template>
              </el-table-column>
              <el-table-column align="center" label="说明" min-width="260" prop="description" class-name="operation-desc-column" />
            </el-table>
            <el-empty v-if="currentProcessId && !operationLoading && !operationList.length" description="当前工艺路线暂无关联工序" />
          </div>
        </el-tab-pane>
        <el-tab-pane label="物料需求" name="demand">
          <div class="shared-panel">
            <el-table :data="materialDemandRows" border stripe>
              <el-table-column type="expand" width="48">
                <template #default="scope">
                  <div class="shared-panel__detail" v-if="scope.row.sourceType === 'steel_requirement'">
                    <el-descriptions :column="4" border size="small">
                      <el-descriptions-item label="需求类型">{{ scope.row.demandTypeLabel }}</el-descriptions-item>
                      <el-descriptions-item label="共料组编码">{{ scope.row.sharedGroupCode || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="拼料板编码">{{ scope.row.boardPartCode || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="拼料板名称">{{ scope.row.boardPartName || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="材质">{{ scope.row.materialDisplay || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="尺寸">{{ scope.row.dimensionText || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="重量">{{ scope.row.weight ?? '-' }}</el-descriptions-item>
                      <el-descriptions-item label="关联零件数">{{ scope.row.linkedPartCount ?? '-' }}</el-descriptions-item>
                    </el-descriptions>
                    <div class="shared-panel__member-title">关联零件</div>
                    <el-table :data="scope.row.linkedParts || []" border size="small">
                      <el-table-column label="零件编号" prop="partNo" min-width="140" />
                      <el-table-column label="零件名称" prop="partName" min-width="160" />
                      <el-table-column label="分摊比例" prop="shareRatio" width="120" />
                      <el-table-column label="需求数量" prop="requiredQuantity" width="120" />
                    </el-table>
                  </div>
                  <div v-else class="shared-panel__detail-tip">五金/辅料需求直接按 BOM 维护，无额外展开信息。</div>
                </template>
              </el-table-column>
              <el-table-column align="center" label="需求类型" width="110">
                <template #default="scope">
                  <span :class="['demand-type-badge', demandTypeBadgeClass(scope.row.demandTypeLabel)]">
                    {{ scope.row.demandTypeLabel }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="物料种类" prop="materialCategoryLabel" width="110" />
              <el-table-column align="center" label="零件编号" prop="partNo" min-width="140" show-overflow-tooltip />
              <el-table-column align="center" label="零件名称" prop="partName" min-width="180" show-overflow-tooltip />
              <el-table-column align="center" label="物料/材质" prop="materialDisplay" min-width="140" show-overflow-tooltip />
              <el-table-column align="center" label="规格/尺寸" min-width="200" show-overflow-tooltip>
                <template #default="scope">
                  <span>{{ scope.row.sourceType === 'steel_requirement' ? scope.row.dimensionText : scope.row.specificationText }}</span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="数量" min-width="90">
                <template #default="scope">
                  <span>{{ scope.row.quantityText }}</span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="单位" prop="unit" width="80" />
              <el-table-column align="center" label="库存" width="100">
                <template #default="scope">
                  <span>{{ scope.row.stockQuantity ?? '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="缺口" width="100">
                <template #default="scope">
                  <span>{{ scope.row.shortageQuantity ?? '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column align="center" label="采购状态" min-width="110">
                <template #default="scope">
                  <el-tag :type="scope.row.sourceType === 'bom' ? (scope.row.purchaseStatus === '库存充足' ? 'success' : 'warning') : 'info'">
                    {{ scope.row.purchaseStatus || '-' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column align="center" label="操作" width="180" fixed="right">
                <template #default="scope">
                  <template v-if="scope.row.sourceType === 'bom'">
                    <el-tooltip content="详情" placement="top">
                      <el-button link type="primary" icon="View" @click.stop="handleBomDetail(scope.row)"></el-button>
                    </el-tooltip>
                    <el-tooltip content="编辑" placement="top">
                      <el-button link type="primary" icon="Edit" @click.stop="handleBomEdit(scope.row)"></el-button>
                    </el-tooltip>
                    <el-tooltip content="删除" placement="top">
                      <el-button link type="primary" icon="Delete" @click.stop="handleBomDelete(scope.row)"></el-button>
                    </el-tooltip>
                  </template>
                  <template v-else>
                    <el-button link type="primary" @click.stop.prevent="handleSharedRequirementDetail(scope.row)">钢料视图</el-button>
                    <el-button link type="primary" @click.stop.prevent="handleRequirementEdit(scope.row)">编辑</el-button>
                    <el-button link type="danger" @click.stop.prevent="handleRequirementDelete(scope.row)">删除</el-button>
                  </template>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="!materialDemandRows.length" description="当前零件暂无物料需求数据" />
          </div>
        </el-tab-pane>
      </el-tabs>
      <div class="tabs-actions">
        <el-button v-if="activeTab === 'demand'" class="tabs-action" link type="primary" :icon="Plus" @click="handleAddBom">
          新增物料
        </el-button>
        <el-button class="tabs-action" link type="primary" :icon="Paperclip" @click="openNcAttachmentDialog">
          NC附件
        </el-button>
        <el-button class="tabs-action" link type="primary" :icon="RefreshRight" @click="handleRefreshCurrentTab">
          刷新
        </el-button>
      </div>
    </div>

    <el-dialog v-model="ncAttachmentVisible" title="NC程序附件" width="960px" append-to-body>
      <el-table v-loading="ncAttachmentLoading" :data="ncAttachmentList" border>
        <el-table-column label="附件名称" prop="fileName" min-width="260" show-overflow-tooltip />
        <el-table-column label="覆盖面" min-width="140">
          <template #default="scope">{{ formatFaceCodes(scope.row.faceCodes) }}</template>
        </el-table-column>
        <el-table-column label="程序数" prop="programCount" width="90" align="center" />
        <el-table-column label="大小" width="110" align="center">
          <template #default="scope">{{ formatFileSize(scope.row.size) }}</template>
        </el-table-column>
        <el-table-column label="来源" width="110" align="center">
          <template #default="scope">
            <el-tag type="info">{{ scope.row.source === 'zip_import' ? 'ZIP导入' : scope.row.source || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" align="center" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="previewNcAttachment(scope.row)">预览</el-button>
            <el-button link type="primary" @click="downloadNcAttachment(scope.row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!ncAttachmentLoading && !ncAttachmentList.length" description="当前零件暂无NC程序附件" :image-size="72" />
    </el-dialog>

    <el-dialog
      v-model="ncPreviewVisible"
      :title="ncPreviewTitle"
      width="90vw"
      append-to-body
      destroy-on-close
      @closed="resetNcPreview"
    >
      <div v-loading="ncPreviewLoading" class="nc-excel-preview">
        <vue-office-excel
          v-if="ncPreviewSrc"
          :src="ncPreviewSrc"
          class="nc-excel-preview__viewer"
          @rendered="handleNcPreviewRendered"
          @error="handleNcPreviewError"
        />
        <div v-if="ncPreviewFallbackVisible" class="nc-preview-fallback">
          <el-tabs v-model="ncPreviewActiveSheet" class="nc-preview-fallback__tabs">
            <el-tab-pane v-for="sheet in ncPreviewSheets" :key="sheet.name" :name="sheet.name" :label="sheet.name">
              <div class="nc-preview-sheet">
                <div class="nc-preview-sheet__meta">
                  <span>{{ sheet.maxRow }} 行</span>
                  <span>{{ sheet.maxColumn }} 列</span>
                </div>
                <div class="nc-preview-grid-wrap">
                  <div class="nc-preview-grid" :style="getNcPreviewGridStyle(sheet)">
                    <div
                      v-for="cell in getNcPreviewRenderedCells(sheet)"
                      :key="cell.key"
                      class="nc-preview-grid__cell"
                      :class="cell.className"
                      :style="cell.style"
                    >
                      <template v-if="cell.type === 'index'">{{ cell.label }}</template>
                      <template v-else-if="cell.type === 'text'">{{ cell.text }}</template>
                      <img v-else-if="cell.type === 'image'" :src="cell.src" :alt="cell.alt" class="nc-preview-grid__image" />
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </el-dialog>

    <el-dialog v-model="partEditVisible" title="编辑零件" width="820px" append-to-body @closed="resetPartEditForm">
      <el-form ref="partEditRef" :model="partEditForm" :rules="partEditRules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="所属模具" prop="moldId">
              <el-select
                v-model="partEditForm.moldId"
                placeholder="请选择模具"
                style="width: 100%"
                filterable
                clearable
                @change="handlePartEditMoldChange"
              >
                <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具编号">
              <el-input :model-value="selectedEditMoldNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件编号" prop="partNo">
              <el-input v-model="partEditForm.partNo" placeholder="请输入零件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="partEditForm.partName" placeholder="请输入零件名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工艺路线" prop="processId">
              <el-select
                v-model="partEditForm.processId"
                placeholder="请选择工艺路线"
                style="width: 100%"
                filterable
                clearable
                @change="handlePartEditProcessChange"
              >
                <el-option
                  v-for="item in processOptions"
                  :key="item.id"
                  :label="item.processName"
                  :value="String(item.id)"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件状态" prop="status">
              <el-select v-model="partEditForm.status" placeholder="请选择零件状态" style="width: 100%">
                <el-option label="待加工" value="pending" />
                <el-option label="加工中" value="machining" />
                <el-option label="缺NC程序" value="missing_program" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="材料" prop="material">
              <el-input v-model="partEditForm.material" placeholder="请输入材料" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="partEditForm.weight" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="尺寸规格" prop="dimension">
              <el-input v-model="partEditForm.dimension" placeholder="请输入尺寸规格" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="partEditForm.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="partEditForm.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="partEditForm.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="硬度要求" prop="hardness">
              <el-input v-model="partEditForm.hardness" placeholder="请输入硬度要求" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="表面处理" prop="surfaceTreatment">
              <el-input v-model="partEditForm.surfaceTreatment" placeholder="请输入表面处理" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="长(mm)" prop="length">
              <el-input-number v-model="partEditForm.length" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="宽(mm)" prop="width">
              <el-input-number v-model="partEditForm.width" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="高(mm)" prop="height">
              <el-input-number v-model="partEditForm.height" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitPartEditForm">确 定</el-button>
          <el-button @click="partEditVisible = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="faceDialogVisible" :title="faceDialogTitle" width="1180px" append-to-body>
      <div class="face-dialog-tip">
        配置面明细后，会自动回写该工序的工时和预留时间汇总。
      </div>
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5">
          <el-button type="primary" plain icon="Plus" @click="handleAddFaceRow">添加面</el-button>
        </el-col>
      </el-row>
      <el-table :data="faceFormList" border max-height="360" style="width: 100%;">
        <el-table-column label="顺序" width="70" align="center">
          <template #default="scope">
            {{ scope.$index + 1 }}
          </template>
        </el-table-column>
        <el-table-column label="面别" width="120" align="center">
          <template #default="scope">
            <el-select
              v-model="scope.row.faceCode"
              placeholder="面别"
              style="width: 100%"
              @change="handleFaceCodeChange(scope.row)"
            >
              <el-option v-for="item in requirementCodeOptions" :key="item" :label="item" :value="item" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="面名称" min-width="120">
          <template #default="scope">
            <el-input v-model="scope.row.faceName" placeholder="例如 A面" />
          </template>
        </el-table-column>
        <el-table-column label="工时(小时)" width="150" align="center">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.planHours"
              :precision="2"
              :min="0"
              :step="0.5"
              size="small"
              style="width: 100%"
            />
          </template>
        </el-table-column>
        <el-table-column label="预留时间(小时)" width="170" align="center">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.reserveHours"
              :precision="2"
              :min="0"
              :step="0.5"
              size="small"
              style="width: 100%"
            />
          </template>
        </el-table-column>
        <el-table-column label="需求校验" width="90" align="center">
          <template #default="scope">
            <el-checkbox v-model="scope.row.requiresProgramSheet" :true-label="1" :false-label="0" />
          </template>
        </el-table-column>
        <el-table-column label="需求编码" width="140" align="center">
          <template #default="scope">
            <el-input v-model="scope.row.programRequirementCode" placeholder="A / B / C" />
          </template>
        </el-table-column>
        <el-table-column label="备注" min-width="140">
          <template #default="scope">
            <el-input v-model="scope.row.remark" placeholder="备注" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" align="center">
          <template #default="scope">
            <el-button link type="danger" icon="Delete" @click="handleRemoveFaceRow(scope.$index)" />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="faceDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="faceSubmitting" @click="submitFaceDialog">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="operationEditVisible" :title="operationEditTitle" width="560px" append-to-body>
      <el-form label-width="110px">
        <el-form-item label="工序名称">
          <el-input :model-value="operationEditForm.operationName" disabled />
        </el-form-item>
        <el-form-item label="工时(小时)">
          <el-input-number
            v-model="operationEditForm.hours"
            :precision="2"
            :min="0"
            :step="0.5"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="预留时间(小时)">
          <el-input-number
            v-model="operationEditForm.reserveHours"
            :precision="2"
            :min="0"
            :step="0.25"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="operationEditForm.description" type="textarea" :rows="3" placeholder="工序说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="operationEditVisible = false">取消</el-button>
        <el-button type="primary" :loading="operationEditSubmitting" @click="submitOperationEditDialog">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="bomDialogVisible" :title="bomDialogTitle" width="800px" append-to-body>
      <el-form ref="bomFormRef" :model="bomForm" :rules="bomRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料编号" prop="bomNo">
              <el-input v-model="bomForm.bomNo" placeholder="请输入物料编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关联模具" prop="moldId">
              <el-input :model-value="part.moldNo || part.mold_no || '无'" placeholder="模具编号" disabled />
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
              <el-input v-model="bomForm.unit" placeholder="单位" :disabled="bomForm.materialSourceMode === 'existing'" />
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
            <el-form-item label="预计到货" prop="expectedDate">
              <el-date-picker
                v-model="bomForm.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择预计到货日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="bomForm.remark" type="textarea" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="bomDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="bomSubmitting" @click="submitBomForm">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PartDetail">
import { Delete, Edit, Paperclip, Plus, RefreshRight, View } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'
import { parseTime } from '@/utils/ruoyi'
import { getPart, getPartNcProgramAttachments, getPartProcessOperations, listMaterialRequirementByPart, previewPartNcProgramAttachment, recheckPart, updatePart } from '@/api/system/part'
import { listBom, addBom, updateBom, delBom, getBom } from '@/api/system/bom'
import { getMaterialRequirement, updateMaterialRequirement, delMaterialRequirement } from '@/api/system/materialRequirement'
import { listProcess, updateProcessOperations } from '@/api/system/process'
import { listMold } from '@/api/system/mold'
import { listMaterial } from '@/api/master/material'
import { mergeMaterialDemandRows } from '@/utils/materialDemand'
import { downloadAttachmentWithAuth, fetchAttachmentObjectUrl, revokeAttachmentObjectUrl } from '@/utils/contractAttachment'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const part = ref({})
const activeTab = ref('operation')
const bomList = ref([])
const sharedRequirementList = ref([])
const operationList = ref([])
const operationTableRef = ref()
const materialOptions = ref([])
const operationLoading = ref(false)
const moldOptions = ref([])
const processOptions = ref([])
const partEditVisible = ref(false)
const partEditRef = ref()
const partEditForm = ref(newPartEditForm())
const requirementCodeOptions = ['A', 'B', 'C', 'D', 'E', 'F']
const faceDialogVisible = ref(false)
const faceDialogTitle = ref('')
const faceDialogOperationIndex = ref(-1)
const faceFormList = ref([])
const faceSubmitting = ref(false)
const operationEditVisible = ref(false)
const operationEditTitle = ref('')
const operationEditOperationIndex = ref(-1)
const operationEditSubmitting = ref(false)
const operationEditForm = ref(newOperationEditForm())
const ncAttachmentVisible = ref(false)
const ncAttachmentLoading = ref(false)
const ncAttachmentList = ref([])
const ncPreviewVisible = ref(false)
const ncPreviewLoading = ref(false)
const ncPreviewTitle = ref('')
const ncPreviewSrc = ref('')
const ncPreviewFallbackVisible = ref(false)
const ncPreviewSheets = ref([])
const ncPreviewActiveSheet = ref('')
const ncPreviewCurrentRow = ref(null)

const PART_STATUS_META = {
  pending: { label: '待加工', tagType: 'info' },
  machining: { label: '加工中', tagType: 'warning' },
  missing_program: { label: '缺NC程序', tagType: 'danger' },
  completed: { label: '已完成', tagType: 'success' },
}

const bomDialogVisible = ref(false)
const bomDialogTitle = ref('新增物料')
const bomSubmitting = ref(false)
const bomFormRef = ref()
const bomForm = ref(newBomForm())

const resolvedPartStatus = computed(() => {
  return part.value?.status || 'pending'
})

const statusLabel = computed(() => {
  return PART_STATUS_META[resolvedPartStatus.value]?.label || resolvedPartStatus.value || '-'
})

const statusTagType = computed(() => {
  return PART_STATUS_META[resolvedPartStatus.value]?.tagType || 'info'
})

const completionProgress = computed(() => {
  const quantity = Number(part.value?.quantity ?? 0)
  const completedQuantity = Number(part.value?.completedQuantity ?? 0)
  if (quantity > 0) {
    return Math.max(0, Math.min(100, Math.round((completedQuantity / quantity) * 100)))
  }
  return 0
})

const sharedGroupRequirementList = computed(() =>
  sharedRequirementList.value.filter((item) => item.scopeType === 'shared_group')
)

const materialDemandRows = computed(() => mergeMaterialDemandRows({
  bomRows: bomList.value,
  requirementRows: sharedRequirementList.value,
  options: {
    partId: part.value?.id,
    partNo: part.value?.partNo ?? part.value?.part_no,
    partName: part.value?.partName ?? part.value?.part_name,
    moldId: part.value?.moldId ?? part.value?.mold_id,
    moldNo: part.value?.moldNo ?? part.value?.mold_no,
  },
}))

const currentProcessId = computed(() => {
  return part.value?.processId ?? part.value?.process_id ?? undefined
})

const displayProcessName = computed(() => {
  return normalizeDisplayProcessName(part.value?.processRoute ?? part.value?.processName ?? part.value?.process_name)
})

const bomRules = {
  bomNo: [{ required: true, message: '物料编号不能为空', trigger: 'blur' }],
  quantity: [{ required: true, message: '数量不能为空', trigger: 'blur' }],
}

const partEditRules = {
  moldId: [{ required: true, message: '请选择模具', trigger: 'change' }],
  partNo: [{ required: true, message: '请输入零件编号', trigger: 'blur' }],
  partName: [{ required: true, message: '请输入零件名称', trigger: 'blur' }],
}

const selectedEditMoldNo = computed(() => {
  const selectedMold = moldOptions.value.find((item) => String(item.id) === String(partEditForm.value.moldId))
  return selectedMold?.moldNo ?? selectedMold?.mold_no ?? partEditForm.value.moldNo ?? ''
})

function dataOf(response) {
  return response?.data ?? response ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const next = Number(value)
  return Number.isNaN(next) ? undefined : next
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

function newPartEditForm() {
  return {
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
    partNo: undefined,
    partName: undefined,
    processId: undefined,
    processName: undefined,
    category: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    hardness: undefined,
    surfaceTreatment: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    quantity: 1,
    status: 'pending',
  }
}

function normalizePartForm(src = {}) {
  const rawProcessId = src.processId ?? src.process_id
  return {
    id: num(src.id),
    moldId: num(src.moldId ?? src.mold_id),
    moldNo: src.moldNo ?? src.mold_no,
    partNo: src.partNo ?? src.part_no,
    partName: src.partName ?? src.part_name,
    processId: rawProcessId !== undefined && rawProcessId !== null && rawProcessId !== '' ? String(rawProcessId) : undefined,
    processName: src.processName ?? src.process_name,
    category: src.category,
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    hardness: src.hardness,
    surfaceTreatment: src.surfaceTreatment ?? src.surface_treatment,
    length: num(src.length),
    width: num(src.width),
    height: num(src.height),
    quantity: num(src.quantity) ?? 1,
    status: src.status ?? 'pending',
  }
}

function moldOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no
  const moldNo = item?.moldNo ?? item?.mold_no
  const moldName = item?.moldName ?? item?.mold_name
  return [projectNo, moldNo, moldName].filter(Boolean).join(' / ') || `ID:${item?.id}`
}

async function loadMoldOptions() {
  const res = await listMold({ pageNum: 1, pageSize: 1000 })
  moldOptions.value = res?.rows ?? []
}

async function loadProcessOptions() {
  const res = await listProcess({ pageNum: 1, pageSize: 1000 })
  processOptions.value = res?.rows ?? []
}

function handlePartEditMoldChange(value) {
  partEditForm.value.moldId = num(value)
}

function handlePartEditProcessChange(value) {
  const selectedProcess = processOptions.value.find(item => String(item.id) === String(value))
  if (selectedProcess) {
    partEditForm.value.processId = String(selectedProcess.id)
    partEditForm.value.processName = selectedProcess.processName
  } else {
    partEditForm.value.processId = undefined
    partEditForm.value.processName = undefined
  }
}

function goBack() {
  router.back()
}

async function handleEdit() {
  if (!part.value?.id) return
  resetPartEditForm()
  await Promise.all([loadMoldOptions(), loadProcessOptions()])
  partEditForm.value = {
    ...newPartEditForm(),
    ...normalizePartForm(part.value),
  }
  partEditVisible.value = true
}

async function handleRecheckPart() {
  const partId = part.value?.id || route.params.partId
  if (!partId) {
    ElMessage.warning('当前零件不存在')
    return
  }
  await recheckPart(partId)
  ElMessage.success('零件重校验完成')
  await getDetail()
}

function resetPartEditForm() {
  partEditRef.value?.resetFields?.()
  partEditForm.value = newPartEditForm()
}

function submitPartEditForm() {
  partEditRef.value?.validate(async (valid) => {
    if (!valid) return
    await updatePart(partEditForm.value)
    ElMessage.success('修改成功')
    partEditVisible.value = false
    await getDetail()
  })
}

function formatDate(value) {
  if (!value) {
    return '-'
  }
  return parseTime(value, '{y}-{m}-{d}') || '-'
}

function formatSharedDimension(row = {}) {
  const values = [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '')
  if (!values.length) {
    return '-'
  }
  return values.join(' × ')
}

function formatHours(value) {
  if (value === undefined || value === null || value === '') {
    return '-'
  }
  const numericValue = Number(value)
  if (Number.isNaN(numericValue)) {
    return '-'
  }
  return numericValue.toFixed(2)
}

function normalizeFaceRow(face = {}, index = 0) {
  const faceCode = normalizeRequirementCode(face.faceCode ?? face.face_code)
  return {
    id: num(face.id),
    processOperationId: num(face.processOperationId ?? face.process_operation_id),
    faceCode,
    faceName: face.faceName ?? face.face_name ?? (faceCode ? `${faceCode}面` : '-'),
    sequence: num(face.sequence) ?? index + 1,
    planHours: num(face.planHours ?? face.plan_hours),
    basePlanHours: num(face.basePlanHours ?? face.base_plan_hours),
    hourFactor: num(face.hourFactor ?? face.hour_factor),
    planHoursFormula: face.planHoursFormula ?? face.plan_hours_formula,
    reserveHours: num(face.reserveHours ?? face.reserve_hours),
    reserveHoursFormula: face.reserveHoursFormula ?? face.reserve_hours_formula,
    requiresProgramSheet: num(face.requiresProgramSheet ?? face.requires_program_sheet) ?? 0,
    programRequirementCode: normalizeRequirementCode(face.programRequirementCode ?? face.program_requirement_code) ?? faceCode,
    remark: face.remark,
  }
}

function getFaceHoursTooltip(face = {}) {
  return face.planHoursFormula ?? face.plan_hours_formula ?? ''
}

function getFaceReserveTooltip(face = {}) {
  return face.reserveHoursFormula ?? face.reserve_hours_formula ?? ''
}

function getOperationHoursTooltip(row = {}) {
  const directFormula = row.hoursFormula ?? row.hours_formula
  if (directFormula) {
    return directFormula
  }
  const faceFormulas = getFaceRows(row)
    .map((item) => {
      const formula = getFaceHoursTooltip(item)
      if (!formula) return ''
      const label = item.faceName || item.faceCode || '面'
      return `${label}: ${formula}`
    })
    .filter(Boolean)
  return faceFormulas.join('\n')
}

function getOperationReserveTooltip(row = {}) {
  return row.reserveHoursFormula ?? row.reserve_hours_formula ?? ''
}

function getFaceRows(row = {}) {
  const faces = Array.isArray(row.faces) ? row.faces : []
  return faces.map((item, index) => normalizeFaceRow(item, index))
}

function hasFaceDetails(row = {}) {
  return getFaceRows(row).length > 0
}

function resolveFaceDetailMode(row = {}) {
  if (Number(row.requiresFaceDetail ?? row.requires_face_detail ?? 0) === 1) {
    return 'required'
  }
  if (Number(row.supportsFaceDetail ?? row.supports_face_detail ?? 0) === 1) {
    return 'optional'
  }
  return 'none'
}

function formatOperationFaceSummary(row = {}) {
  const faces = getFaceRows(row)
  if (faces.length) {
    const labels = faces
      .map((item) => item.faceName || item.faceCode)
      .filter(Boolean)
    return labels.join(' / ')
  }
  const mode = resolveFaceDetailMode(row)
  if (mode === 'required') {
    return '待配置'
  }
  if (mode === 'optional') {
    return '可拆面'
  }
  return '不拆面'
}

function formatOperationRoute(operations = []) {
  if (!Array.isArray(operations) || !operations.length) return ''
  return operations
    .map((item) => item.operationName || item.operation_name || '-')
    .filter(Boolean)
    .join(' -> ')
}

function getOperationFaceSummaryTagType(row = {}) {
  if (hasFaceDetails(row)) {
    return 'primary'
  }
  const mode = resolveFaceDetailMode(row)
  if (mode === 'required') {
    return 'danger'
  }
  if (mode === 'optional') {
    return 'warning'
  }
  return 'info'
}

function supportsFaceDetail(row = {}) {
  return resolveFaceDetailMode(row) !== 'none'
}

function getOperationRowClassName({ row }) {
  return supportsFaceDetail(row) ? '' : 'operation-row--no-expand'
}

function handleOperationExpandChange(row) {
  if (supportsFaceDetail(row)) {
    return
  }
  operationTableRef.value?.toggleRowExpansion?.(row, false)
}

function getFaceConfigActionLabel(row = {}) {
  if (!supportsFaceDetail(row)) {
    return '不拆面'
  }
  return hasFaceDetails(row) ? '编辑面' : '配置面'
}

function newFaceForm(faceCode = '') {
  return {
    id: undefined,
    processOperationId: undefined,
    faceCode,
    faceName: faceCode ? `${faceCode}面` : undefined,
    sequence: 0,
    planHours: 0,
    reserveHours: 0,
    requiresProgramSheet: 0,
    programRequirementCode: faceCode || undefined,
    remark: undefined,
  }
}

function newOperationEditForm() {
  return {
    operationName: '',
    hours: 0,
    reserveHours: 0,
    description: '',
  }
}

function normalizeEditableFaceRow(face = {}, index = 0) {
  const base = normalizeFaceRow(face, index)
  return {
    id: base.id,
    processOperationId: base.processOperationId,
    faceCode: base.faceCode || '',
    faceName: base.faceName === '-' ? '' : base.faceName,
    sequence: base.sequence,
    planHours: num(base.planHours) ?? 0,
    basePlanHours: num(base.basePlanHours),
    hourFactor: num(base.hourFactor),
    reserveHours: num(base.reserveHours) ?? 0,
    requiresProgramSheet: num(base.requiresProgramSheet) ?? 0,
    programRequirementCode: normalizeRequirementCode(base.programRequirementCode ?? base.faceCode) ?? undefined,
    remark: base.remark,
  }
}

function syncOperationFaceTotals(operation) {
  const faces = Array.isArray(operation?.faces) ? operation.faces : []
  operation.hours = Number(faces.reduce((sum, item) => sum + Number(item.planHours || 0), 0).toFixed(2))
  operation.reserveHours = Number(faces.reduce((sum, item) => sum + Number(item.reserveHours || 0), 0).toFixed(2))
}

function handleOpenOperationEditDialog(operationIndex) {
  const operation = operationList.value[operationIndex]
  if (!operation) return
  operationEditOperationIndex.value = operationIndex
  operationEditTitle.value = `${operation.operationName || '工序'}编辑`
  operationEditForm.value = {
    operationName: operation.operationName || '',
    hours: num(operation.hours) ?? 0,
    reserveHours: num(operation.reserveHours ?? operation.reserve_hours) ?? 0,
    description: operation.description ?? '',
  }
  operationEditVisible.value = true
}

function handleOpenFaceDialog(operationIndex) {
  const operation = operationList.value[operationIndex]
  if (!operation) return
  if (!supportsFaceDetail(operation)) {
    ElMessage.info('当前工序不按面执行，无需配置面明细')
    return
  }
  faceDialogOperationIndex.value = operationIndex
  faceDialogTitle.value = `${operation.operationName || '工序'}面明细`
  faceFormList.value = getFaceRows(operation).map((item, index) => normalizeEditableFaceRow(item, index))
  faceDialogVisible.value = true
}

function handleAddFaceRow() {
  faceFormList.value.push(newFaceForm())
}

function handleRemoveFaceRow(index) {
  faceFormList.value.splice(index, 1)
}

function handleFaceCodeChange(row) {
  const faceCode = (row.faceCode || '').toString().trim().toUpperCase()
  row.faceCode = faceCode
  if (!row.faceName) {
    row.faceName = faceCode ? `${faceCode}面` : undefined
  }
  if (!row.programRequirementCode) {
    row.programRequirementCode = faceCode || undefined
  }
}

function buildProcessOperationPayload(processId, operationSource = operationList.value) {
  return (operationSource || [])
    .map((operation, index) => ({
      processId,
      operationId: num(operation.operationId ?? operation.operation_id),
      sequence: index + 1,
      hours: num(operation.hours) ?? 0,
      baseHours: num(operation.baseHours ?? operation.base_hours),
      hourFactor: num(operation.hourFactor ?? operation.hour_factor),
      reserveHours: num(operation.reserveHours ?? operation.reserve_hours) ?? 0,
      isOutsourceable: num(operation.isOutsourceable ?? operation.is_outsourceable) ?? 0,
      workstation: operation.workstation,
      supportsFaceDetail: num(operation.supportsFaceDetail ?? operation.supports_face_detail) ?? 0,
      requiresFaceDetail: num(operation.requiresFaceDetail ?? operation.requires_face_detail) ?? 0,
      requiresProgramSheet: num(operation.requiresProgramSheet ?? operation.requires_program_sheet) ?? 0,
      programSheetType: operation.programSheetType ?? operation.program_sheet_type,
      programCheckMode: operation.programCheckMode ?? operation.program_check_mode,
      equipmentTypeId: num(operation.equipmentTypeId ?? operation.equipment_type_id),
      jigsTools: operation.jigsTools ?? operation.jigs_tools,
      qualityStd: operation.qualityStd ?? operation.quality_std,
      description: operation.description,
      faces: getFaceRows(operation).map((face, faceIndex) => ({
        faceCode: face.faceCode,
        faceName: face.faceName === '-' ? undefined : face.faceName,
        sequence: faceIndex + 1,
        planHours: num(face.planHours) ?? 0,
        basePlanHours: num(face.basePlanHours ?? face.base_plan_hours),
        hourFactor: num(face.hourFactor ?? face.hour_factor),
        reserveHours: num(face.reserveHours) ?? 0,
        requiresProgramSheet: num(face.requiresProgramSheet) ?? 0,
        programRequirementCode: normalizeRequirementCode(face.programRequirementCode ?? face.faceCode) ?? face.faceCode,
        remark: face.remark,
      })),
    }))
    .filter((operation) => operation.operationId !== undefined)
}

async function handleDeleteOperation(index, row = {}) {
  const processId = num(currentProcessId.value)
  if (processId === undefined) {
    ElMessage.warning('当前零件未绑定工艺路线，无法删除工序')
    return
  }

  const targetOperation = operationList.value[index]
  if (!targetOperation) {
    return
  }

  const operationName = row.operationName || targetOperation.operationName || '当前工序'

  try {
    await ElMessageBox.confirm(`是否确认删除“${operationName}”？`, '提示', {
      type: 'warning',
    })
  } catch {
    return
  }

  const nextOperationList = operationList.value.filter((_, currentIndex) => currentIndex !== index)

  operationLoading.value = true
  try {
    await updateProcessOperations(processId, buildProcessOperationPayload(processId, nextOperationList))
    ElMessage.success('删除成功')
    await getOperationList()
  } finally {
    operationLoading.value = false
  }
}

async function submitFaceDialog() {
  const normalizedRows = faceFormList.value.map((item, index) => {
    const row = normalizeEditableFaceRow(item, index)
    row.sequence = index + 1
    row.faceCode = row.faceCode?.toUpperCase?.() || ''
    row.programRequirementCode = row.programRequirementCode
      ? String(row.programRequirementCode).trim().toUpperCase()
      : row.faceCode || undefined
    return row
  })
  const faceCodes = normalizedRows.map((item) => item.faceCode).filter(Boolean)
  if (faceCodes.length !== normalizedRows.length) {
    ElMessage.warning('请先完整选择每一行的面别')
    return
  }
  if (new Set(faceCodes).size !== faceCodes.length) {
    ElMessage.warning('面别不能重复')
    return
  }
  const operation = operationList.value[faceDialogOperationIndex.value]
  if (!operation) {
    faceDialogVisible.value = false
    return
  }
  operation.faces = normalizedRows
  syncOperationFaceTotals(operation)

  const processId = num(currentProcessId.value)
  if (processId === undefined) {
    ElMessage.warning('当前零件未绑定工艺路线，无法保存面明细')
    return
  }
  faceSubmitting.value = true
  try {
    await updateProcessOperations(processId, buildProcessOperationPayload(processId))
    ElMessage.success('面明细已更新')
    faceDialogVisible.value = false
    await getOperationList()
  } finally {
    faceSubmitting.value = false
  }
}

async function submitOperationEditDialog() {
  const operation = operationList.value[operationEditOperationIndex.value]
  if (!operation) {
    operationEditVisible.value = false
    return
  }

  const processId = num(currentProcessId.value)
  if (processId === undefined) {
    ElMessage.warning('当前零件未绑定工艺路线，无法保存工序')
    return
  }

  operation.hours = Number(operationEditForm.value.hours || 0)
  operation.reserveHours = Number(operationEditForm.value.reserveHours || 0)
  operation.description = operationEditForm.value.description || ''

  operationEditSubmitting.value = true
  try {
    await updateProcessOperations(processId, buildProcessOperationPayload(processId))
    ElMessage.success('工序已更新')
    operationEditVisible.value = false
    await getOperationList()
  } finally {
    operationEditSubmitting.value = false
  }
}

function getFaceEmptyDescription(row = {}) {
  const mode = resolveFaceDetailMode(row)
  if (mode === 'required') {
    return '当前工序要求按面执行，但当前工艺尚未配置面明细'
  }
  if (mode === 'optional') {
    return '当前工序支持按面配置，当前工艺未拆面'
  }
  return '当前工序不按面执行'
}

function getProgramSheetType(row = {}) {
  return row.programSheetType || row.program_sheet_type || 'nc_program'
}

function getProgramSheetLabel(row = {}) {
  const mapping = {
    nc_program: 'NC程序单',
    edm_program: '放电程序单',
    wire_program: '线切程序单',
    operation_sheet: '工序单',
  }
  return mapping[getProgramSheetType(row)] || '程序单'
}

function formatProgramRequirement(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return '不需要'
  }
  const label = getProgramSheetLabel(row)
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return label
  }
  const codes = getConfiguredRequirementCodesForOperation(row)
  if (!codes.length) {
    return `${label}(待配置)`
  }
  return `${label}(${codes.join(',')})`
}

function getProgramRequirementTagType(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return 'info'
  }
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return 'danger'
  }
  const codes = getConfiguredRequirementCodesForOperation(row)
  if (!codes.length) {
    return 'warning'
  }
  return 'danger'
}

function normalizeRequirementCode(value) {
  if (value === undefined || value === null || value === '') {
    return undefined
  }
  const text = String(value).trim().toUpperCase()
  return text || undefined
}

function normalizeRequirementCodes(value) {
  const source = Array.isArray(value) ? value : [value]
  return Array.from(
    new Set(
      source
        .map((item) => normalizeRequirementCode(item))
        .filter((item) => requirementCodeOptions.includes(item))
    )
  )
}

function getConfiguredRequirementCodesForOperation(row = {}) {
  const faceCodes = getFaceRows(row)
    .filter((item) => Number(item.requiresProgramSheet || 0) === 1)
    .map((item) => item.programRequirementCode ?? item.faceCode)
  return normalizeRequirementCodes(faceCodes)
}

function getMatchedRequirementCodesForOperation(row = {}) {
  return normalizeRequirementCodes(row.matchedRequirementCodes ?? row.matched_requirement_codes)
}

function getMissingRequirementCodesForOperation(row = {}) {
  const explicitCodes = normalizeRequirementCodes(row.missingRequirementCodes ?? row.missing_requirement_codes)
  if (explicitCodes.length) {
    return explicitCodes
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(row)
  if (matchedCodes.length) {
    const requiredCodes = getConfiguredRequirementCodesForOperation(row)
    return requiredCodes.filter((code) => !matchedCodes.includes(code))
  }
  return getConfiguredRequirementCodesForOperation(row)
}

function normalizeProgramName(value) {
  if (value === undefined || value === null) {
    return undefined
  }
  const text = String(value).trim()
  return text || undefined
}

function normalizeProgramNameList(value) {
  const source = Array.isArray(value) ? value : [value]
  return Array.from(new Set(source.map((item) => normalizeProgramName(item)).filter(Boolean)))
}

function getMissingProgramNamesForOperation(row = {}) {
  return normalizeProgramNameList(row.missingProgramNames ?? row.missing_program_names)
}

function getMissingProgramNamesByCodeForOperation(row = {}) {
  const source = row.missingProgramNamesByCode ?? row.missing_program_names_by_code
  if (!source || typeof source !== 'object') {
    return {}
  }
  return Object.entries(source).reduce((result, [code, programNames]) => {
    const normalizedCode = normalizeRequirementCode(code)
    const normalizedNames = normalizeProgramNameList(programNames)
    if (normalizedCode && normalizedNames.length) {
      result[normalizedCode] = normalizedNames
    }
    return result
  }, {})
}

function getMatchedProgramNamesByCodeForOperation(row = {}) {
  const source = row.matchedProgramNamesByCode ?? row.matched_program_names_by_code
  if (!source || typeof source !== 'object') {
    return {}
  }
  return Object.entries(source).reduce((result, [code, programNames]) => {
    const normalizedCode = normalizeRequirementCode(code)
    const normalizedNames = normalizeProgramNameList(programNames)
    if (normalizedCode && normalizedNames.length) {
      result[normalizedCode] = normalizedNames
    }
    return result
  }, {})
}

function summarizeProgramNames(programNames = [], limit = 2) {
  if (!programNames.length) {
    return ''
  }
  const preview = programNames.slice(0, limit).join(',')
  return programNames.length > limit ? `${preview} 等${programNames.length}个` : preview
}

function formatRequirementFaceLabel(code) {
  const normalizedCode = normalizeRequirementCode(code)
  return normalizedCode ? `${normalizedCode}面` : ''
}

function buildProgramValidationSummary(row = {}) {
  const matchedProgramNamesByCode = getMatchedProgramNamesByCodeForOperation(row)
  const missingProgramNamesByCode = getMissingProgramNamesByCodeForOperation(row)
  const matchedEntries = Object.entries(matchedProgramNamesByCode)
    .filter(([, programNames]) => Array.isArray(programNames) && programNames.length)
    .map(([code, programNames]) => `${formatRequirementFaceLabel(code)}(${programNames.join('，')})`)
  const missingEntries = Object.entries(missingProgramNamesByCode)
    .filter(([, programNames]) => Array.isArray(programNames) && programNames.length)
    .map(([code, programNames]) => `${formatRequirementFaceLabel(code)}(${programNames.join('，')})`)

  const summaryParts = []
  if (matchedEntries.length) {
    summaryParts.push(`已匹配${matchedEntries.join('，')}`)
  }
  if (missingEntries.length) {
    summaryParts.push(`缺少${missingEntries.join('，')}`)
  }
  return summaryParts.join('；')
}

function getProgramValidationLabel(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return '不适用'
  }
  const label = getProgramSheetLabel(row)
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return `待上传${label}`
  }
  const missingProgramNames = getMissingProgramNamesForOperation(row)
  if (missingProgramNames.length) {
    return '缺NC程序'
  }
  const missingCodes = getMissingRequirementCodesForOperation(row)
  if (missingCodes.length) {
    return '缺NC程序'
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(row)
  if (matchedCodes.length) {
    return `已匹配${label}(${matchedCodes.join(',')})`
  }
  return '待配置需求'
}

function getProgramValidationTooltip(row = {}) {
  const validationSummary = buildProgramValidationSummary(row)
  if (validationSummary) {
    return validationSummary
  }
  const message = row.programSheetCheckMessage ?? row.program_sheet_check_message
  if (message) {
    return message
  }
  return getProgramValidationLabel(row)
}

function getProgramValidationTagType(row = {}) {
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return 'info'
  }
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') {
    return 'warning'
  }
  const missingCodes = getMissingRequirementCodesForOperation(row)
  if (missingCodes.length) {
    return 'danger'
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(row)
  if (!matchedCodes.length) {
    return 'warning'
  }
  return 'success'
}

function resolveOperationStatus(row = {}) {
  const explicitStatus = row.status ?? row.operationStatus ?? row.operation_status
  if (explicitStatus !== undefined && explicitStatus !== null && explicitStatus !== '') {
    return explicitStatus
  }
  if (Number(row.requiresProgramSheet || 0) !== 1) {
    return 'pending'
  }
  return getMissingProgramNamesForOperation(row).length || getMissingRequirementCodesForOperation(row).length
    ? 'missing_program'
    : 'pending'
}

function getOperationStatusLabel(row = {}) {
  const finalStatus = resolveOperationStatus(row)
  return PART_STATUS_META[finalStatus]?.label || finalStatus || '-'
}

function getOperationStatusTagType(row = {}) {
  const finalStatus = resolveOperationStatus(row)
  return PART_STATUS_META[finalStatus]?.tagType || 'info'
}

function formatFaceProgramRequirement(face = {}, operationRow = {}) {
  if (Number(face.requiresProgramSheet || 0) !== 1) {
    return '不需要'
  }
  const label = getProgramSheetLabel(operationRow)
  const code = normalizeRequirementCode(face.programRequirementCode ?? face.faceCode)
  return code ? `${label}(${code})` : label
}

function getFaceRequirementLabel(face = {}, operationRow = {}) {
  if (Number(face.requiresProgramSheet || 0) !== 1) {
    return '不适用'
  }
  const targetCode = normalizeRequirementCode(face.programRequirementCode ?? face.faceCode)
  if (!targetCode) {
    return '待配置需求'
  }
  const faceLabel = face.faceName || face.faceCode || '当前面'
  const matchedProgramNamesByCode = getMatchedProgramNamesByCodeForOperation(operationRow)
  const missingProgramNamesByCode = getMissingProgramNamesByCodeForOperation(operationRow)
  const matchedProgramNames = matchedProgramNamesByCode[targetCode] || []
  const missingProgramNames = missingProgramNamesByCode[targetCode] || []
  const summaryParts = []
  if (matchedProgramNames.length) {
    summaryParts.push(`已匹配${faceLabel}(${matchedProgramNames.join('，')})`)
  }
  if (missingProgramNames.length) {
    summaryParts.push(`缺少${faceLabel}(${missingProgramNames.join('，')})`)
  }
  if (summaryParts.length) {
    return summaryParts.join('；')
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(operationRow)
  return matchedCodes.includes(targetCode) ? `已匹配(${targetCode})` : `缺失(${targetCode})`
}

function getFaceRequirementTooltip(face = {}, operationRow = {}) {
  if (Number(face.requiresProgramSheet || 0) !== 1) {
    return '不需要程序单'
  }
  const detailedLabel = getFaceRequirementLabel(face, operationRow)
  if (detailedLabel && !['不适用', '待配置需求'].includes(detailedLabel)) {
    return detailedLabel
  }
  const faceLabel = face.faceName || face.faceCode || '当前面'
  const targetCode = normalizeRequirementCode(face.programRequirementCode ?? face.faceCode)
  if (!targetCode) {
    return `${faceLabel}待配置需求`
  }
  const missingProgramNamesByCode = getMissingProgramNamesByCodeForOperation(operationRow)
  const missingProgramNames = missingProgramNamesByCode[targetCode] || []
  if (missingProgramNames.length) {
    return `${faceLabel}缺NC(${missingProgramNames.join(',')})`
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(operationRow)
  if (matchedCodes.includes(targetCode)) {
    return `${faceLabel}已匹配(${targetCode})`
  }
  return `${faceLabel}缺失(${targetCode})`
}

function getFaceRequirementTagType(face = {}, operationRow = {}) {
  if (Number(face.requiresProgramSheet || 0) !== 1) {
    return 'info'
  }
  const targetCode = normalizeRequirementCode(face.programRequirementCode ?? face.faceCode)
  if (!targetCode) {
    return 'warning'
  }
  const missingProgramNamesByCode = getMissingProgramNamesByCodeForOperation(operationRow)
  if ((missingProgramNamesByCode[targetCode] || []).length) {
    return 'danger'
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(operationRow)
  return matchedCodes.includes(targetCode) ? 'success' : 'danger'
}

function normalizeDisplayProcessName(value) {
  if (!value) return ''
  const text = String(value).trim()
  if (text.startsWith('报价导入工艺-')) {
    return text.replace(/^报价导入工艺-/, '')
  }
  if (text.startsWith('报价导入工艺')) {
    return text.replace(/^报价导入工艺/, '').replace(/^-/, '')
  }
  return text
}

function newBomForm() {
  return {
    id: undefined,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    scopeType: undefined,
    materialSourceMode: 'existing',
    materialId: undefined,
    materialName: undefined,
    specification: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    quantity: 1,
    unit: 'PCS',
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    remark: undefined,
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
    bomForm.value.length = selected.length
    bomForm.value.width = selected.width
    bomForm.value.height = selected.height
    bomForm.value.unit = selected.unit
    bomForm.value.stockQuantity = selected.stockQuantity || 0
    return
  }
  bomForm.value.stockQuantity = 0
}

function materialOptionDimension(item = {}) {
  const values = [item.length, item.width, item.height]
    .map(value => {
      if (value === undefined || value === null || value === '') {
        return ''
      }
      return String(value).trim()
    })
    .filter(Boolean)
  return values.length ? values.join(' * ') : ''
}

function materialOptionTitle(item = {}) {
  const materialNo = item.materialNo || item.material_no || '-'
  const materialName = item.materialName || item.material_name || '-'
  return `${materialNo} | ${materialName}`
}

function materialOptionMeta(item = {}) {
  const segments = []
  const specification = String(item.specification || '').trim()
  const dimension = materialOptionDimension(item)
  if (specification) {
    segments.push(specification)
  }
  if (dimension && dimension !== specification) {
    segments.push(dimension)
  }
  const unit = String(item.unit || '').trim()
  if (unit) {
    segments.push(unit)
  }
  return segments.join(' | ')
}

function materialOptionLabel(item = {}) {
  return [materialOptionTitle(item), materialOptionMeta(item)].filter(Boolean).join(' | ')
}

function materialOptionOwner(item = {}) {
  const partCode = String(item.boardPartCode || item.board_part_code || '').trim()
  const partName = String(item.boardPartName || item.board_part_name || '').trim()
  if (!partCode && !partName) {
    return '未绑定零件'
  }
  if (partCode && partName) {
    return `${partCode} ${partName}`
  }
  return partCode || partName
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
  const res = await listMaterial({
    pageNum: 1,
    pageSize: 1000,
    status: "active",
    moldId: part.value?.moldId ?? part.value?.mold_id,
  })
  materialOptions.value = res?.rows ?? []
}

async function getDetail() {
  loading.value = true
  try {
    const response = await getPart(route.params.partId)
    part.value = dataOf(response)
    await Promise.all([getBomList(), getOperationList(), getSharedRequirementList()])
  } finally {
    loading.value = false
  }
}

async function getBomList() {
  try {
    const response = await listBom({ partId: route.params.partId })
    bomList.value = rowsOf(response)
  } catch (error) {
    console.error('获取BOM列表失败:', error)
    bomList.value = []
  }
}

async function getOperationList() {
  const partId = num(route.params.partId)
  if (partId === undefined || !currentProcessId.value) {
    operationList.value = []
    return
  }
  operationLoading.value = true
  try {
    const response = await getPartProcessOperations(partId)
    operationList.value = rowsOf(response)
    if (part.value) {
      part.value.processRoute = formatOperationRoute(operationList.value)
    }
  } catch (error) {
    console.error('获取工序列表失败:', error)
    operationList.value = []
  } finally {
    operationLoading.value = false
  }
}

async function getSharedRequirementList() {
  try {
    const response = await listMaterialRequirementByPart(route.params.partId)
    sharedRequirementList.value = response?.data ?? []
  } catch (error) {
    console.error('获取共料板列表失败:', error)
    sharedRequirementList.value = []
  }
}

function handleRefreshCurrentTab() {
  if (activeTab.value === 'demand') {
    getBomList()
    getSharedRequirementList()
    return
  }
  if (activeTab.value === 'operation') {
    getOperationList()
  }
}

async function openNcAttachmentDialog() {
  ncAttachmentVisible.value = true
  ncAttachmentLoading.value = true
  try {
    const response = await getPartNcProgramAttachments(route.params.partId)
    ncAttachmentList.value = response?.data ?? response ?? []
  } catch (error) {
    console.error('获取NC程序附件失败:', error)
    ncAttachmentList.value = []
  } finally {
    ncAttachmentLoading.value = false
  }
}

function ncAttachmentResource(row) {
  if (!row?.fileName) {
    return null
  }
  return {
    name: row.fileName,
    url: `/system/part/${route.params.partId}/nc-program-attachments/download?fileName=${encodeURIComponent(row.sourceFileName || row.fileName)}`
  }
}

async function previewNcAttachment(row) {
  const attachment = ncAttachmentResource(row)
  if (!attachment) {
    return
  }
  resetNcPreview()
  ncPreviewVisible.value = true
  ncPreviewLoading.value = true
  ncPreviewTitle.value = attachment.name || 'NC程序附件预览'
  ncPreviewCurrentRow.value = row
  try {
    ncPreviewSrc.value = await fetchAttachmentObjectUrl(attachment.url)
  } catch (error) {
    ncPreviewLoading.value = false
    console.error('NC程序附件预览失败:', error)
    await loadNcPreviewFallback(row)
  }
}

function resetNcPreview() {
  revokeAttachmentObjectUrl(ncPreviewSrc.value)
  ncPreviewSrc.value = ''
  ncPreviewTitle.value = ''
  ncPreviewLoading.value = false
  ncPreviewFallbackVisible.value = false
  ncPreviewSheets.value = []
  ncPreviewActiveSheet.value = ''
  ncPreviewCurrentRow.value = null
}

function handleNcPreviewRendered() {
  ncPreviewLoading.value = false
}

function handleNcPreviewError(error) {
  console.error('NC程序附件渲染失败:', error)
  loadNcPreviewFallbackByCurrent()
}

async function loadNcPreviewFallback(row) {
  try {
    const response = await previewPartNcProgramAttachment(route.params.partId, row.sourceFileName || row.fileName)
    const data = response?.data ?? response ?? {}
    ncPreviewFallbackVisible.value = true
    ncPreviewSheets.value = Array.isArray(data.sheets) ? data.sheets : []
    ncPreviewActiveSheet.value = ncPreviewSheets.value[0]?.name || ''
    revokeAttachmentObjectUrl(ncPreviewSrc.value)
    ncPreviewSrc.value = ''
  } catch (error) {
    console.error('NC程序附件后备预览失败:', error)
    ElMessage.warning(error?.message || 'Excel预览失败，请下载原文件查看')
  } finally {
    ncPreviewLoading.value = false
  }
}

function loadNcPreviewFallbackByCurrent() {
  if (!ncPreviewCurrentRow.value) {
    ElMessage.warning('Excel预览失败，请下载原文件查看')
    return
  }
  loadNcPreviewFallback(ncPreviewCurrentRow.value)
}

function getNcPreviewCellText(sheet, rowIndex, colIndex) {
  const cell = sheet?.cells?.find((item) => item.row === rowIndex && item.col === colIndex)
  return cell?.value || ''
}

function getNcPreviewGridStyle(sheet) {
  const columns = [`48px`]
  for (let i = 1; i <= (sheet?.maxColumn || 0); i += 1) {
    columns.push(`${getNcPreviewColumnWidth(sheet, i)}px`)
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

function getNcPreviewColumnWidth(sheet, colIndex) {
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
    const minTextWidth = getNcPreviewTextWidth(text)
    contentWidth = Math.max(contentWidth, minTextWidth)
  }
  return Math.min(360, Math.max(baseWidth, contentWidth))
}

function getNcPreviewTextWidth(text) {
  if (!text) {
    return 0
  }
  if (/^[序号刀号刀具转速时间进给备注客户路径日期模号]+$/.test(text)) {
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

function getNcPreviewRenderedCells(sheet) {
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
      className: 'nc-preview-grid__index',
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
      const rowspan = merge ? merge.maxRow - merge.minRow + 1 : 1
      const colspan = merge ? merge.maxCol - merge.minCol + 1 : 1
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
      const style = {
        gridRow: `${rowIndex} / span ${rowspan}`,
        gridColumn: `${colIndex + 1} / span ${colspan}`,
      }
      if (image) {
        const imageSpan = getNcPreviewImageSpan(sheet, image)
        cells.push({
          key: `img-${rowIndex}-${colIndex}`,
          type: 'image',
          src: image.src,
          alt: image.name,
          className: 'nc-preview-grid__image-cell',
          style: {
            gridRow: `${rowIndex} / span ${imageSpan.rowspan}`,
            gridColumn: `${colIndex + 1} / span ${imageSpan.colspan}`,
          },
        })
        continue
      }
      cells.push({
        key,
        type: 'text',
        text: cell?.value || '',
        className: cell?.value ? 'has-value' : '',
        style,
      })
    }
  }
  return cells
}

function getNcPreviewImageSpan(sheet, image) {
  const targetWidth = Number(image?.widthPx || 0)
  const targetHeight = Number(image?.heightPx || 0)
  let width = 0
  let colspan = 1
  for (let col = image.fromCol; col <= (sheet?.maxColumn || image.fromCol); col += 1) {
    const columnWidth = getNcPreviewColumnWidth(sheet, col)
    width += columnWidth
    colspan = col - image.fromCol + 1
    if (targetWidth && width >= targetWidth) {
      break
    }
  }
  let height = 0
  let rowspan = 1
  for (let row = image.fromRow; row <= (sheet?.maxRow || image.fromRow); row += 1) {
    const rowHeight = Math.max(24, Number(sheet?.rowHeights?.[row] || 15) * 1.35)
    height += rowHeight
    rowspan = row - image.fromRow + 1
    if (targetHeight && height >= targetHeight) {
      break
    }
  }
  return { colspan, rowspan }
}

async function downloadNcAttachment(row) {
  const attachment = ncAttachmentResource(row)
  if (!attachment) {
    return
  }
  await downloadAttachmentWithAuth(attachment)
}

function formatFaceCodes(value) {
  if (!Array.isArray(value) || !value.length) {
    return '-'
  }
  return value.join('、')
}

function formatFileSize(value) {
  const size = Number(value || 0)
  if (!size) {
    return '-'
  }
  if (size < 1024) {
    return `${size} B`
  }
  if (size < 1024 * 1024) {
    return `${(size / 1024).toFixed(1)} KB`
  }
  return `${(size / (1024 * 1024)).toFixed(1)} MB`
}

async function handleAddBom() {
  await loadMaterialOptions()
  bomForm.value = newBomForm()
  bomForm.value.moldId = part.value.moldId
  bomForm.value.partId = Number(route.params.partId)
  bomDialogTitle.value = '新增物料'
  bomDialogVisible.value = true
}

function handleBomDetail() {
  ElMessage.info('物料详情功能待完善')
}

async function handleBomEdit(row) {
  await loadMaterialOptions()
  const response = await getBom(row.id)
  bomForm.value = {
    ...newBomForm(),
    ...dataOf(response),
    materialSourceMode: 'existing',
    moldId: part.value.moldId,
    partId: Number(route.params.partId),
  }
  bomDialogTitle.value = '修改物料'
  bomDialogVisible.value = true
}

async function handleRequirementEdit(row) {
  const rowId = row?.sourceId ?? row?.id
  if (!rowId) {
    ElMessage.warning('当前钢料需求缺少ID，无法编辑')
    return
  }
  try {
    await loadMaterialOptions()
    const response = await getMaterialRequirement(rowId)
    const detail = response?.data ?? response ?? {}
    bomForm.value = {
      ...newBomForm(),
      id: detail.id,
      scopeType: detail.scopeType ?? detail.scope_type,
      materialSourceMode: detail.materialId ?? detail.material_id ? 'existing' : 'new',
      moldId: part.value.moldId,
      partId: Number(route.params.partId),
      bomNo: detail.materialNo ?? detail.material_no ?? detail.boardPartCode ?? '',
      materialName: detail.materialName ?? detail.material_name ?? '',
      specification: detail.materialSpecification ?? detail.material_specification ?? formatSharedDimension(detail),
      quantity: detail.quantity ?? 1,
      unit: detail.unit ?? 'PCS',
      remark: detail.remark ?? '',
      materialId: detail.materialId ?? detail.material_id,
      stockQuantity: detail.stockQuantity ?? detail.stock_quantity ?? 0,
      length: detail.length,
      width: detail.width,
      height: detail.height,
      sourceType: 'steel_requirement',
    }
    if (bomForm.value.materialSourceMode === 'existing' && bomForm.value.materialId) {
      handleMaterialChange(bomForm.value.materialId)
    }
    bomDialogTitle.value = '修改钢料需求'
    bomDialogVisible.value = true
  } catch (error) {
    console.error('打开钢料需求编辑失败:', error)
    ElMessage.error(error?.message || '打开钢料需求编辑失败')
  }
}

async function handleBomDelete(row) {
  ElMessageBox.confirm('是否确认删除该条物料信息？', '提示', { type: 'warning' })
    .then(() => delBom(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getBomList()
    })
    .catch(() => {})
}

async function handleRequirementDelete(row) {
  ElMessageBox.confirm('是否确认删除该条钢料需求信息？', '提示', { type: 'warning' })
    .then(() => delMaterialRequirement(row.sourceId ?? row.id))
    .then(async () => {
      ElMessage.success('删除成功')
      await Promise.all([getBomList(), getSharedRequirementList()])
    })
    .catch(() => {})
}

async function submitBomForm() {
  await bomFormRef.value?.validate(async valid => {
    if (!valid) return
    if (!validateBomPayload()) return
    bomSubmitting.value = true
    try {
      if (bomForm.value.sourceType === 'steel_requirement' && bomForm.value.id) {
        if (bomForm.value.materialSourceMode === 'existing' && bomForm.value.materialId) {
          await addBom({
            bomNo: bomForm.value.bomNo,
            moldId: part.value.moldId,
            partId: Number(route.params.partId),
            materialId: bomForm.value.materialId,
            materialNo: bomForm.value.bomNo,
            materialName: bomForm.value.materialName,
            specification: bomForm.value.specification,
            quantity: bomForm.value.quantity,
            unit: bomForm.value.unit,
            stockQuantity: bomForm.value.stockQuantity,
            isPurchased: bomForm.value.isPurchased,
            expectedDate: bomForm.value.expectedDate,
            remark: bomForm.value.remark,
          })
          await delMaterialRequirement(bomForm.value.id)
        } else {
          await updateMaterialRequirement({
            id: bomForm.value.id,
            moldId: part.value.moldId,
            partId: Number(route.params.partId),
            scopeType: bomForm.value.materialSourceMode === 'new' ? 'part' : (bomForm.value.scopeType ?? 'part'),
            materialId: bomForm.value.materialId,
            materialName: bomForm.value.materialName,
            materialCategory: 'steel_plate',
            length: bomForm.value.length,
            width: bomForm.value.width,
            height: bomForm.value.height,
            quantity: bomForm.value.quantity,
            unit: bomForm.value.unit,
            remark: bomForm.value.remark,
          })
        }
      } else {
        const payload = {
          ...bomForm.value,
          moldId: part.value.moldId,
          partId: Number(route.params.partId),
          materialNo: bomForm.value.bomNo,
        }
        const request = payload.id ? updateBom(payload) : addBom(payload)
        await request
      }
      ElMessage.success('提交成功')
      bomDialogVisible.value = false
      await Promise.all([getBomList(), getSharedRequirementList()])
    } finally {
      bomSubmitting.value = false
    }
  })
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
  padding-right: 300px;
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

.operation-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.operation-panel__header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.operation-panel__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.operation-panel__subtitle {
  margin-top: 6px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.operation-panel__subtitle span {
  color: var(--el-text-color-primary);
}

.operation-panel__alert {
  margin-bottom: 4px;
}

.operation-face-panel {
  padding: 4px 8px 0;
  background: var(--el-fill-color-extra-light);
  border-radius: 8px;
}

.operation-panel :deep(.el-table__expanded-cell) {
  padding: 6px 8px !important;
}

.nc-excel-preview {
  height: 70vh;
  min-height: 520px;
  overflow: hidden;
}

.nc-excel-preview__viewer {
  height: 100%;
}

.nc-excel-preview :deep(.vue-office-excel) {
  height: 100%;
}

.nc-preview-fallback {
  height: 100%;
  overflow: hidden;
}

.nc-preview-fallback__tabs {
  height: 100%;
}

.nc-preview-fallback__tabs :deep(.el-tabs__content) {
  height: calc(100% - 48px);
}

.nc-preview-fallback__tabs :deep(.el-tab-pane) {
  height: 100%;
}

.nc-preview-sheet {
  height: 100%;
  overflow: hidden;
  background: #fff;
}

.nc-preview-sheet__meta {
  display: flex;
  gap: 12px;
  padding: 6px 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.nc-preview-grid-wrap {
  height: calc(100% - 28px);
  overflow: auto;
}

.nc-preview-grid {
  position: relative;
  display: grid;
  min-width: 100%;
  background: #fff;
  font-size: 12px;
}

.nc-preview-grid__cell {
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

.nc-preview-grid__index {
  position: sticky;
  left: 0;
  z-index: 2;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  text-align: center;
  font-weight: 400;
}

.nc-preview-grid__image-cell {
  padding: 0;
  overflow: hidden;
}

.nc-preview-grid__image {
  display: block;
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
}

.operation-face-panel :deep(.el-table td),
.operation-face-panel :deep(.el-table th) {
  padding-top: 6px;
  padding-bottom: 6px;
}

.operation-panel :deep(.operation-code-column .cell),
.operation-panel :deep(.operation-name-column .cell) {
  padding-left: 6px;
  padding-right: 6px;
  font-size: 13px;
}

.operation-panel :deep(.reserve-hours-column .cell) {
  white-space: nowrap;
  padding-left: 8px;
  padding-right: 8px;
}

.hours-tooltip-trigger {
  cursor: help;
  border-bottom: 1px dashed var(--el-color-primary-light-3);
}

.hours-breakdown-tooltip {
  max-width: 420px;
  white-space: pre-line;
  line-height: 1.6;
  text-align: left;
}

.operation-panel :deep(.face-summary-column .cell),
.operation-panel :deep(.requirement-check-column .cell) {
  padding-left: 4px;
  padding-right: 4px;
}

.operation-panel :deep(.operation-desc-column .cell) {
  white-space: normal;
  line-height: 1.45;
  word-break: break-word;
}

.operation-panel :deep(.operation-row--no-expand .el-table__expand-icon) {
  visibility: hidden;
  pointer-events: none;
}

.operation-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
  width: 100%;
}

.face-dialog-tip {
  margin-bottom: 12px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.shared-panel {
  display: grid;
  gap: 12px;
}

.shared-panel__detail {
  display: grid;
  gap: 12px;
  padding: 6px 8px;
}

.shared-panel__member-title {
  font-size: 14px;
  font-weight: 700;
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

.el-descriptions :deep(.el-descriptions__label) {
  width: 120px !important;
}
</style>
