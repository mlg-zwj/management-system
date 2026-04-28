<template>
  <section class="structure-shell">
    <div class="structure-board">
      <div
        ref="viewportRef"
        class="structure-canvas"
        @wheel.prevent="handleCanvasWheel"
        @pointerdown="startPan"
      >
        <div class="structure-canvas__backdrop"></div>
        <div class="structure-canvas__grid"></div>
        <div class="canvas-overlay canvas-overlay--zoom">
          <div class="overlay-card overlay-card--toolbar">
            <div class="zoom-toolbar">
              <span class="zoom-toolbar__value">{{ scalePercent }}%</span>
              <div class="zoom-toolbar__actions">
                <button type="button" class="zoom-toolbar__button" @click.stop="zoomOut">-</button>
                <button type="button" class="zoom-toolbar__button" @click.stop="zoomIn">+</button>
                <button type="button" class="zoom-toolbar__button is-reset" @click.stop="resetViewport">重置</button>
              </div>
            </div>
          </div>
        </div>
        <div class="canvas-overlay canvas-overlay--guide" :class="{ 'is-collapsed': guideCollapsed }">
          <button
            v-if="guideCollapsed"
            type="button"
            class="guide-toggle"
            aria-label="展开操作指南"
            title="展开操作指南"
            @click.stop="guideCollapsed = false"
          >
            ?
          </button>
          <div v-else class="overlay-card">
            <div class="overlay-card__header">
              <span class="overlay-card__title">操作指南</span>
              <button
                type="button"
                class="overlay-card__hint overlay-card__hint--button"
                aria-label="隐藏操作指南"
                title="隐藏操作指南"
                @click.stop="guideCollapsed = true"
              >
                收起
              </button>
            </div>
            <div class="overlay-card__list">
              <div class="overlay-card__item">
                <span class="overlay-card__key">1</span>
                <span>点模具看整体状态、金额和检查动作</span>
              </div>
              <div class="overlay-card__item">
                <span class="overlay-card__key">2</span>
                <span>点零件看基础信息，并可直接新增物料</span>
              </div>
              <div class="overlay-card__item">
                <span class="overlay-card__key">3</span>
                <span>点物料直接推进采购、查看 BOM 或编辑</span>
              </div>
            </div>
          </div>
        </div>
        <div class="canvas-overlay canvas-overlay--legend">
          <div class="overlay-card overlay-card--compact">
            <div class="legend-list legend-list--compact">
              <div class="legend-item"><span class="legend-dot is-primary"></span><span>模具主节点</span></div>
              <div class="legend-item"><span class="legend-dot is-white"></span><span>零件</span></div>
              <div class="legend-item"><span class="legend-dot is-danger"></span><span>物料缺料 / 阻塞</span></div>
              <div class="legend-item"><span class="legend-dot is-success"></span><span>物料已满足</span></div>
              <div class="legend-item"><span class="legend-dot is-shared"></span><span>共料板</span></div>
            </div>
          </div>
          <div class="selection-pill selection-pill--overlay">
            <span class="selection-pill__label">当前选中</span>
            <strong>{{ selectedSummary.title }}</strong>
            <span>{{ selectedSummary.desc }}</span>
          </div>
        </div>
        <div class="structure-canvas__viewport" :style="canvasViewportStyle">
          <svg
            class="structure-canvas__edges"
            :width="sceneWidth"
            :height="sceneHeight"
            :viewBox="`0 0 ${sceneWidth} ${sceneHeight}`"
            preserveAspectRatio="none"
          >
            <path
              v-for="edge in canvasEdges"
              :key="edge.key"
              :d="edge.path"
              class="canvas-edge"
              :class="`is-${edge.kind}`"
            />
          </svg>

          <div
            v-for="node in canvasNodes"
              :key="node.key"
              class="scene-node"
              :class="[`is-${node.type}`, { 'is-selected': isNodeSelected(node) }]"
              :style="node.style"
            >
            <button
              type="button"
              class="node-card"
              :class="[node.cardClass, { 'is-collapsed': !isNodeExpanded(node), 'is-expanded': isNodeExpanded(node) }]"
              @click="handleNodeSelect(node)"
            >
              <span v-if="node.cornerLabel" class="node-card__corner" :class="`is-${node.cornerTone}`">
                {{ node.cornerLabel }}
              </span>
              <span
                v-if="node.cornerBottomLabel"
                class="node-card__corner-bottom"
                :class="`is-${node.cornerBottomTone}`"
              >
                {{ node.cornerBottomLabel }}
              </span>
              <div class="node-card__compact">
                <span class="node-card__compact-text">{{ node.compactLabel }}</span>
                <span v-if="node.statusPill" class="node-card__compact-pill" :class="`is-${node.statusPill.tone}`">
                  {{ node.statusPill.label }}
                </span>
              </div>
              <div class="node-card__detail">
                <div class="node-card__header">
                  <div class="node-card__mainline">
                    <div class="node-card__title">{{ node.title }}</div>
                    <div class="node-card__name">{{ node.name }}</div>
                  </div>
                  <div v-if="node.statusPill" class="node-card__status" :class="`is-${node.statusPill.tone}`">
                    {{ node.statusPill.label }}
                  </div>
                </div>
              </div>
            </button>
            <button
              type="button"
              class="node-drag-handle"
              aria-label="drag node"
              title="拖动节点"
              @pointerdown.stop.prevent="startNodeDrag($event, node)"
            />
          </div>
        </div>

        <div v-if="!canvasNodes.length" class="structure-canvas__empty">
          暂无结构数据，可先新增零件或 BOM。
        </div>
      </div>
    </div>

    <el-card class="structure-sidebar" shadow="hover">
      <template #header>
        <div class="structure-sidebar__header">
          <div class="structure-sidebar__header-main">
            <div class="structure-sidebar__header-top">
              <div class="structure-sidebar__title">{{ sidebarTitle }}</div>
              <div v-if="selectedNode.type === 'mold'" class="structure-sidebar__header-actions">
                <el-button link size="small" type="primary" @click="$emit('mold-edit')">
                  编辑
                </el-button>
                <el-button link size="small" @click="$emit('mold-view-purchase')">
                  采购跟踪
                </el-button>
                <el-button link size="small" @click="$emit('mold-view-allocation')">
                  入库分配
                </el-button>
              </div>
              <div v-else-if="selectedNode.type === 'part'" class="structure-sidebar__header-actions">
                <el-button link size="small" type="primary" :disabled="selectedPartVirtual" @click="$emit('part-detail', selectedPart)">
                  详情
                </el-button>
                <el-button link size="small" :disabled="selectedPartVirtual" @click="$emit('part-edit', selectedPart)">
                  编辑
                </el-button>
                <el-button link size="small" @click="emitAddBomFromPart">
                  新增物料
                </el-button>
              </div>
              <div v-else-if="selectedNode.type === 'bom'" class="structure-sidebar__header-actions">
                <el-button link size="small" @click="$emit('bom-detail', selectedBom)">
                  BOM管理
                </el-button>
                <el-button link size="small" @click="$emit('bom-edit', selectedBom)">
                  编辑
                </el-button>
                <el-button link size="small" type="success" @click="$emit('bom-generate-purchase')">
                  申请物料采购
                </el-button>
              </div>
              <div v-else-if="selectedNode.type === 'shared'" class="structure-sidebar__header-actions">
                <el-button link size="small" type="primary" @click="$emit('shared-detail', selectedSharedRequirement)">
                  共料视图
                </el-button>
                <el-button link size="small" type="warning" @click="$emit('mold-generate-plate-purchase')">
                  钢料采购
                </el-button>
                <el-tag type="primary" size="small">共料板</el-tag>
              </div>
            </div>
            <div class="structure-sidebar__subtitle">{{ sidebarSubtitle }}</div>
          </div>
          <el-tag :type="sidebarTagType">{{ sidebarTagLabel }}</el-tag>
        </div>
      </template>

      <el-scrollbar height="100%">
        <div v-if="selectedNode.type === 'mold'" class="sidebar-content">
          <section class="sidebar-section sidebar-section--plain">
            <div class="sidebar-section__title">检查动作</div>
            <div class="status-card status-card--check">
              <div class="status-card__row">
                <span>物料齐套</span>
                <el-tag :type="materialCompleteTag">{{ materialCompleteLabel }}</el-tag>
              </div>
              <div class="status-card__meta">最近检查：{{ latestMaterialCheckTime }}</div>
              <div class="status-card__meta">齐套率：{{ latestMaterialCheckRate }}%</div>
              <div class="status-card__actions status-card__actions--material">
                <el-button size="small" type="primary" @click="$emit('mold-material-check')">执行检查</el-button>
                <el-button size="small" type="success" @click="$emit('bom-generate-purchase')">生成BOM物料采购</el-button>
                <el-button size="small" type="warning" @click="$emit('mold-generate-plate-purchase')">进入钢料采购</el-button>
                <el-button size="small" @click="$emit('mold-material-history')">查看记录</el-button>
              </div>
            </div>
            <div class="status-card status-card--check">
              <div class="status-card__row">
                <span>零件齐套</span>
                <el-tag :type="partCompleteTag">{{ partCompleteLabel }}</el-tag>
              </div>
              <div class="status-card__meta">最近检查：{{ latestPartCheckTime }}</div>
              <div class="status-card__meta">齐套率：{{ latestPartCheckRate }}%</div>
              <div class="status-card__actions">
                <el-button size="small" type="primary" @click="$emit('mold-part-check')">执行检查</el-button>
                <el-button size="small" @click="$emit('mold-part-history')">查看记录</el-button>
              </div>
            </div>
          </section>

          <section class="sidebar-section sidebar-section--plain">
            <div class="sidebar-guide">
              <div class="sidebar-guide__header">
                <div class="sidebar-section__title sidebar-guide__title">推进建议</div>
                <el-tag :type="selectedMoldGuide.tagType">{{ selectedMoldGuide.tagLabel }}</el-tag>
              </div>
              <div class="sidebar-guide__text">{{ selectedMoldGuide.description }}</div>
            </div>
          </section>
        </div>

        <div v-else-if="selectedNode.type === 'part'" class="sidebar-content">
          <section class="sidebar-section">
            <div class="sidebar-section__title">零件信息</div>
            <el-descriptions :column="1" border size="small" class="sidebar-descriptions sidebar-descriptions--part">
              <el-descriptions-item label="零件编号">{{ selectedPart?.partNo || '-' }}</el-descriptions-item>
              <el-descriptions-item label="零件名称">{{ selectedPart?.partName || '-' }}</el-descriptions-item>
              <el-descriptions-item label="分类">{{ selectedPart?.category || '-' }}</el-descriptions-item>
              <el-descriptions-item label="材质">{{ selectedPart?.material || '-' }}</el-descriptions-item>
              <el-descriptions-item label="数量">{{ selectedPart?.quantity ?? '-' }}</el-descriptions-item>
              <el-descriptions-item label="完成数量">{{ selectedPart?.completedQuantity ?? '-' }}</el-descriptions-item>
              <el-descriptions-item label="图号">{{ selectedPart?.drawingNo || '-' }}</el-descriptions-item>
              <el-descriptions-item label="状态">{{ partStatusLabel(selectedPart?.status) }}</el-descriptions-item>
            </el-descriptions>
          </section>

          <section class="sidebar-section">
            <div class="sidebar-guide">
              <div class="sidebar-guide__header">
                <div class="sidebar-section__title sidebar-guide__title">推进建议</div>
                <el-tag :type="selectedPartGuide.tagType">{{ selectedPartGuide.tagLabel }}</el-tag>
              </div>
              <div class="sidebar-guide__text">{{ selectedPartGuide.description }}</div>
            </div>
          </section>

        </div>

        <div v-else-if="selectedNode.type === 'shared'" class="sidebar-content">
          <section class="sidebar-section">
            <div class="sidebar-section__title">共料板信息</div>
            <el-descriptions :column="1" border size="small" class="sidebar-descriptions sidebar-descriptions--bom">
              <el-descriptions-item label="共料组编码">{{ selectedSharedRequirement?.sharedGroupCode || '-' }}</el-descriptions-item>
              <el-descriptions-item label="拼料板编码">{{ selectedSharedRequirement?.boardPartCode || '-' }}</el-descriptions-item>
              <el-descriptions-item label="拼料板名称">{{ selectedSharedRequirement?.boardPartName || '-' }}</el-descriptions-item>
              <el-descriptions-item label="材质">{{ selectedSharedRequirement?.materialName || '-' }}</el-descriptions-item>
              <el-descriptions-item label="尺寸">{{ formatSharedDimension(selectedSharedRequirement) }}</el-descriptions-item>
              <el-descriptions-item label="重量">{{ selectedSharedRequirement?.weight ?? '-' }}</el-descriptions-item>
              <el-descriptions-item label="数量">{{ selectedSharedRequirement?.quantity ?? '-' }}</el-descriptions-item>
              <el-descriptions-item label="关联零件数">{{ selectedSharedParts.length }}</el-descriptions-item>
              <el-descriptions-item label="远端job">{{ selectedSharedRequirement?.sourceJobId || '-' }}</el-descriptions-item>
            </el-descriptions>
          </section>

          <section class="sidebar-section">
            <div class="sidebar-section__title">共用零件</div>
            <div v-if="selectedSharedParts.length" class="shared-part-list">
              <div
                v-for="item in selectedSharedParts"
                :key="item.id || item.partId || item.sourcePartCode"
                class="shared-part-item"
              >
                <div class="shared-part-item__title">{{ item.partNo || item.sourcePartCode || '-' }}</div>
                <div class="shared-part-item__desc">{{ item.partName || item.sourcePartName || '-' }}</div>
                <div class="shared-part-item__meta">
                  <span>分摊：{{ item.shareRatio ?? '-' }}</span>
                  <span>需求：{{ item.requiredQuantity ?? '-' }}</span>
                </div>
              </div>
            </div>
            <div v-else class="shared-part-empty">暂无共用零件数据</div>
          </section>
        </div>

        <div v-else class="sidebar-content">
          <section class="sidebar-section">
            <div class="sidebar-section__title">物料信息</div>
            <el-descriptions :column="1" border size="small" class="sidebar-descriptions sidebar-descriptions--bom">
              <el-descriptions-item label="物料编号">{{ selectedBom?.materialNo || '-' }}</el-descriptions-item>
              <el-descriptions-item label="物料名称">{{ selectedBom?.materialName || '-' }}</el-descriptions-item>
              <el-descriptions-item label="规格型号">{{ selectedBom?.specification || '-' }}</el-descriptions-item>
              <el-descriptions-item label="所属零件">{{ selectedBomSection?.part.partName || '模具公共物料' }}</el-descriptions-item>
              <el-descriptions-item label="需求数量">{{ selectedBom?.quantity ?? 0 }}</el-descriptions-item>
              <el-descriptions-item label="库存数量">{{ selectedBom?.stockQuantity ?? 0 }}</el-descriptions-item>
              <el-descriptions-item label="缺料数量">{{ selectedBom?.shortageQuantity ?? 0 }}</el-descriptions-item>
              <el-descriptions-item label="单位">{{ selectedBom?.unit || '-' }}</el-descriptions-item>
              <el-descriptions-item label="采购状态">{{ resolvePurchaseStatus(selectedBom) }}</el-descriptions-item>
              <el-descriptions-item label="预计到货">{{ formatDate(selectedBom?.expectedDate) }}</el-descriptions-item>
            </el-descriptions>
          </section>

          <section class="sidebar-section">
            <div class="sidebar-guide">
              <div class="sidebar-guide__header">
                <div class="sidebar-section__title sidebar-guide__title">推进建议</div>
                <el-tag :type="selectedBomGuide.tagType">{{ selectedBomGuide.tagLabel }}</el-tag>
              </div>
              <div class="sidebar-guide__text">{{ selectedBomGuide.description }}</div>
            </div>
          </section>
        </div>
      </el-scrollbar>
    </el-card>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { parseTime } from '@/utils/ruoyi'

const props = defineProps({
  mold: { type: Object, default: () => ({}) },
  partList: { type: Array, default: () => [] },
  bomList: { type: Array, default: () => [] },
  sharedRequirementList: { type: Array, default: () => [] },
  amountList: { type: Array, default: () => [] },
  displayProjectLabel: { type: String, default: '' },
  displayProjectNo: { type: String, default: '' },
  statusLabel: { type: String, default: '-' },
  statusTagType: { type: String, default: 'info' },
  assemblyStatusLabel: { type: String, default: '-' },
  assemblyStatusTagType: { type: String, default: 'info' },
  outsourceLabel: { type: String, default: '-' },
  outsourceTagType: { type: String, default: 'info' },
  completionProgress: { type: Number, default: 0 },
  materialCompleteLabel: { type: String, default: '未完成' },
  materialCompleteTag: { type: String, default: 'info' },
  partCompleteLabel: { type: String, default: '未完成' },
  partCompleteTag: { type: String, default: 'info' },
  latestMaterialCheckTime: { type: String, default: '-' },
  latestMaterialCheckRate: { type: [String, Number], default: 0 },
  latestPartCheckTime: { type: String, default: '-' },
  latestPartCheckRate: { type: [String, Number], default: 0 },
  moldRiskSummary: { type: Object, default: () => ({}) },
  moldStageGuide: { type: Object, default: () => ({}) },
  moldAlertList: { type: Array, default: () => [] },
})

const emit = defineEmits([
  'mold-edit',
  'mold-design-change',
  'mold-material-check',
  'mold-part-check',
  'mold-material-history',
  'mold-part-history',
  'mold-view-purchase',
  'mold-view-allocation',
  'mold-generate-plate-purchase',
  'mold-amount-add',
  'mold-amount-detail',
  'mold-amount-edit',
  'mold-amount-delete',
  'part-add',
  'part-detail',
  'part-edit',
  'bom-add',
  'bom-detail',
  'bom-edit',
  'bom-generate-purchase',
  'shared-detail',
])

const selectedNode = ref({ type: 'mold', id: null, sectionKey: null })
const materialFocus = ref('all')
const guideCollapsed = ref(false)
const viewportRef = ref(null)
const DEFAULT_CANVAS_SCALE = 1.12
const DEFAULT_ROOT_VIEWPORT_X_RATIO = 0.32
const DEFAULT_ROOT_VIEWPORT_Y_RATIO = 0.5
const DEFAULT_VIEWPORT_LEFT = 28
const DEFAULT_VIEWPORT_TOP = 60
const DEFAULT_VIEWPORT_RIGHT = 36
const SCENE_OVERFLOW_BUFFER = 48
const canvasTransform = reactive({ x: DEFAULT_VIEWPORT_LEFT, y: DEFAULT_VIEWPORT_TOP, scale: DEFAULT_CANVAS_SCALE })
const dragState = reactive({ mode: 'idle', startX: 0, startY: 0, originX: 0, originY: 0, nodeKey: '' })
const nodePositionOverrides = ref({})
const ROOT_SIZE = { width: 240, height: 72 }
const PART_SIZE = { width: 232, height: 64 }
const MATERIAL_SIZE = { width: 224, height: 60 }
const SHARED_SIZE = { width: 236, height: 68 }
const LANE_X = { mold: 72, part: 390, material: 690, shared: 680 }
const ROW_GAP = 54
const MATERIAL_GAP = 14

const partSections = computed(() => {
  const sections = props.partList.map((part) => ({
    key: `part-${part.id}`,
    virtual: false,
    part,
    materials: [],
  }))
  const sectionMap = new Map(sections.map((item) => [String(item.part.id), item]))
  const publicSection = {
    key: 'part-public',
    virtual: true,
    part: {
      id: null,
      partNo: 'PUBLIC',
      partName: '模具公共物料',
      status: 'pending',
      quantity: '-',
    },
    materials: [],
  }

  props.bomList.forEach((material) => {
    const partId = material.partId ?? material.part_id
    if (partId !== undefined && partId !== null && sectionMap.has(String(partId))) {
      sectionMap.get(String(partId)).materials.push(material)
      return
    }
    publicSection.materials.push(material)
  })

  const merged = [...sections]
  if (publicSection.materials.length) {
    merged.push(publicSection)
  }
  return merged
})

const selectedPart = computed(() => {
  if (selectedNode.value.type !== 'part') return null
  return partSections.value.find((section) => String(section.part.id ?? section.key) === String(selectedNode.value.id))?.part || null
})

const selectedPartSection = computed(() => {
  if (selectedNode.value.type !== 'part') return null
  return partSections.value.find((section) => String(section.part.id ?? section.key) === String(selectedNode.value.id)) || null
})

const selectedPartVirtual = computed(() => Boolean(selectedPartSection.value?.virtual))
const selectedPartMaterials = computed(() => selectedPartSection.value?.materials || [])
const selectedPartShortageCount = computed(() => {
  return selectedPartMaterials.value.filter((item) => Number(item.shortageQuantity || 0) > 0).length
})
const selectedPartGuide = computed(() => {
  if (selectedPartShortageCount.value > 0) {
    return {
      tagType: 'warning',
      tagLabel: '先补物料',
      description: `当前还有 ${selectedPartShortageCount.value} 项物料缺口，建议优先在画布中跟进对应物料的采购和分配进度。`,
    }
  }
  if (selectedPart.value?.status === 'machining') {
    return {
      tagType: 'primary',
      tagLabel: '跟进加工',
      description: '当前零件处于加工中，建议持续关注完成数量和后续装配节奏。',
    }
  }
  if (selectedPart.value?.status === 'completed') {
    return {
      tagType: 'success',
      tagLabel: '可继续推进',
      description: '当前零件已完成，可继续核对关联物料闭环，并准备进入后续装配或交付流程。',
    }
  }
  return {
    tagType: 'info',
    tagLabel: '待启动',
    description: '当前零件还未开始加工，建议先确认工艺路线、物料准备情况和计划安排。',
  }
})

const selectedBom = computed(() => {
  if (selectedNode.value.type !== 'bom') return null
  return props.bomList.find((item) => String(item.id) === String(selectedNode.value.id)) || null
})

const selectedSharedRequirement = computed(() => {
  if (selectedNode.value.type !== 'shared') return null
  return props.sharedRequirementList.find((item) => String(item.id) === String(selectedNode.value.id)) || null
})

const selectedSharedParts = computed(() => selectedSharedRequirement.value?.linkedParts || [])

const selectedBomSection = computed(() => {
  if (selectedNode.value.type !== 'bom') return null
  return partSections.value.find((section) => section.key === selectedNode.value.sectionKey) || null
})
const selectedBomGuide = computed(() => {
  const row = selectedBom.value || {}
  const shortageQuantity = Number(row.shortageQuantity || 0)
  const inboundQuantity = Number(row.inboundQuantity || 0)
  const allocatedQuantity = Number(row.allocatedQuantity || 0)
  const purchaseStatus = resolvePurchaseStatus(row)

  if (shortageQuantity <= 0) {
    return {
      tagType: 'success',
      tagLabel: '已满足',
      description: '当前五金/辅料需求已满足，建议核对库存、到货和分配数据是否一致。',
    }
  }
  if (inboundQuantity > 0 && allocatedQuantity <= 0) {
    return {
      tagType: 'primary',
      tagLabel: '待分配',
      description: '当前物料已有到货记录，但还没有完成分配，建议优先处理入库分配闭环。',
    }
  }
  if (['已请购', '已下单', '部分到货'].includes(purchaseStatus)) {
    return {
      tagType: 'warning',
      tagLabel: '跟进采购',
      description: `当前物料处于${purchaseStatus}状态，建议持续跟进到货时间和缺料补齐节奏。`,
    }
  }
  return {
    tagType: 'danger',
    tagLabel: '先发起请购',
    description: '当前物料仍有缺口且尚未进入采购流程，建议优先发起请购并确认交期。',
  }
})

const sharedRequirementRows = computed(() => {
  const partKeyToCenterY = new Map()
  visiblePartSections.value.forEach((section, index) => {
    const materials = section.materials || []
    const materialHeight = materials.length
      ? materials.length * MATERIAL_SIZE.height + Math.max(0, materials.length - 1) * MATERIAL_GAP
      : MATERIAL_SIZE.height
    const rowHeight = Math.max(PART_SIZE.height + 22, materialHeight + 12)
    const rowTop = 120 + visiblePartSections.value.slice(0, index).reduce((sum, currentSection) => {
      const currentMaterials = currentSection.materials || []
      const currentMaterialHeight = currentMaterials.length
        ? currentMaterials.length * MATERIAL_SIZE.height + Math.max(0, currentMaterials.length - 1) * MATERIAL_GAP
        : MATERIAL_SIZE.height
      return sum + Math.max(PART_SIZE.height + 22, currentMaterialHeight + 12) + ROW_GAP
    }, 0)
    partKeyToCenterY.set(String(section.part.id ?? section.key), rowTop + rowHeight / 2)
  })

  const rows = (props.sharedRequirementList || [])
    .filter((item) => item.scopeType === 'shared_group')
    .map((item) => {
      const linkedParts = item.linkedParts || []
      const centers = linkedParts
        .map((link) => partKeyToCenterY.get(String(link.partId ?? link.part_id ?? link.id)))
        .filter((value) => typeof value === 'number')
      const preferredCenterY = centers.length ? centers.reduce((sum, value) => sum + value, 0) / centers.length : 180
      return {
        key: `shared-${item.id}`,
        requirement: item,
        x: LANE_X.shared,
        y: preferredCenterY - SHARED_SIZE.height / 2,
        width: SHARED_SIZE.width,
        height: SHARED_SIZE.height,
      }
    })
    .sort((a, b) => a.y - b.y)

  let lastY = 120 - (SHARED_SIZE.height + MATERIAL_GAP)
  return rows.map((row) => {
    const nextY = Math.max(row.y, lastY + SHARED_SIZE.height + MATERIAL_GAP)
    lastY = nextY
    return { ...row, y: nextY }
  })
})

const visiblePartSections = computed(() => {
  const filterMaterial = (material) => {
    if (materialFocus.value === 'all') return true
    const status = resolvePurchaseStatus(material)
    const shortage = Number(material.shortageQuantity || 0)
    if (materialFocus.value === 'shortage') return shortage > 0
    if (materialFocus.value === 'purchasing') return ['已请购', '已下单', '部分到货'].includes(status)
    if (materialFocus.value === 'satisfied') return shortage <= 0 || ['已满足', '库存充足'].includes(status)
    return true
  }

  return partSections.value
    .map((section) => ({
      ...section,
      materials: section.materials.filter(filterMaterial),
    }))
    .filter((section) => section.materials.length || materialFocus.value === 'all')
})
const selectedMoldGuide = computed(() => {
  const guideTitle = props.moldStageGuide?.title || '继续推进'
  const guideDescription = props.moldStageGuide?.description || ''
  const nextStep = props.moldStageGuide?.nextStep || ''
  const riskText = props.moldRiskSummary?.shortText || props.moldRiskSummary?.description || ''
  const descriptionParts = [guideDescription, nextStep ? `下一步：${nextStep}` : '', riskText ? `风险提示：${riskText}` : ''].filter(Boolean)

  return {
    tagType: props.moldRiskSummary?.tagType || 'info',
    tagLabel: props.moldRiskSummary?.label || guideTitle,
    description: descriptionParts.join(' '),
  }
})

const sidebarTitle = computed(() => {
  if (selectedNode.value.type === 'part') return '零件侧栏'
  if (selectedNode.value.type === 'bom') return '物料侧栏'
  if (selectedNode.value.type === 'shared') return '共料侧栏'
  return '模具侧栏'
})

const sidebarSubtitle = computed(() => {
  if (selectedNode.value.type === 'part') {
    return selectedPart.value?.partName || '查看当前零件的基础信息与动作'
  }
  if (selectedNode.value.type === 'bom') {
    return selectedBom.value?.materialName || '查看当前物料的采购与 BOM 信息'
  }
  if (selectedNode.value.type === 'shared') {
    return selectedSharedRequirement.value?.boardPartName || '查看共料板信息与共用零件'
  }
  return '查看模具的检查、金额、风险和快捷动作'
})

const sidebarTagLabel = computed(() => {
  if (selectedNode.value.type === 'part') return partStatusLabel(selectedPart.value?.status)
  if (selectedNode.value.type === 'bom') return resolvePurchaseStatus(selectedBom.value)
  if (selectedNode.value.type === 'shared') return `${selectedSharedParts.value.length}个零件`
  return props.statusLabel
})

const sidebarTagType = computed(() => {
  if (selectedNode.value.type === 'part') return partStatusTag(selectedPart.value?.status)
  if (selectedNode.value.type === 'bom') return purchaseStatusTag(resolvePurchaseStatus(selectedBom.value))
  if (selectedNode.value.type === 'shared') return 'shared'
  return props.statusTagType
})

const selectedSummary = computed(() => {
  if (selectedNode.value.type === 'part') {
    return {
      title: selectedPart.value?.partName || '零件节点',
      desc: `状态 ${partStatusLabel(selectedPart.value?.status)} / 数量 ${selectedPart.value?.quantity ?? 0}`,
    }
  }
  if (selectedNode.value.type === 'bom') {
    return {
      title: selectedBom.value?.materialName || '物料节点',
      desc: `采购状态 ${resolvePurchaseStatus(selectedBom.value)}`,
    }
  }
  if (selectedNode.value.type === 'shared') {
    return {
      title: selectedSharedRequirement.value?.boardPartName || selectedSharedRequirement.value?.sharedGroupCode || '共料板节点',
      desc: `共用零件 ${selectedSharedParts.value.length} 个`,
    }
  }
  return {
    title: props.mold?.moldName || props.mold?.moldNo || '模具节点',
    desc: `零件 ${props.partList.length} / BOM物料 ${props.bomList.length} / 钢料需求 ${props.sharedRequirementList.length}`,
  }
})

const canvasLayout = computed(() => {
  const sections = visiblePartSections.value
  let cursorY = 120
  const partRows = sections.map((section, sectionIndex) => {
    const materials = section.materials || []
    const materialHeight = materials.length
      ? materials.length * MATERIAL_SIZE.height + Math.max(0, materials.length - 1) * MATERIAL_GAP
      : MATERIAL_SIZE.height
    const rowHeight = Math.max(PART_SIZE.height + 22, materialHeight + 12)
    const rowTop = cursorY
    const partY = rowTop + rowHeight / 2 - PART_SIZE.height / 2
    const materialTop = rowTop + rowHeight / 2 - materialHeight / 2
    const materialNodes = materials.map((material, index) => ({
      material,
      key: `bom-${material.id}`,
      x: LANE_X.material,
      y: materialTop + index * (MATERIAL_SIZE.height + MATERIAL_GAP),
      width: MATERIAL_SIZE.width,
      height: MATERIAL_SIZE.height,
      sectionKey: section.key,
    }))
    const row = {
      section,
      key: section.key,
      x: LANE_X.part,
      y: partY,
      width: PART_SIZE.width,
      height: PART_SIZE.height,
      centerY: rowTop + rowHeight / 2,
      materialNodes,
      connectorTop: sectionIndex === 0 ? rowTop + rowHeight / 2 : rowTop - ROW_GAP / 2,
    }
    cursorY += rowHeight + ROW_GAP
    return row
  })

  const sharedBottom = sharedRequirementRows.value.length
    ? Math.max(...sharedRequirementRows.value.map((item) => item.y + item.height))
    : 0
  const totalHeight = Math.max(cursorY, sharedBottom + 80, 420)
  const rootY = totalHeight / 2 - ROOT_SIZE.height / 2
  return {
    root: {
      key: 'mold-root',
      x: LANE_X.mold,
      y: rootY,
      width: ROOT_SIZE.width,
      height: ROOT_SIZE.height,
    },
    partRows,
    sharedRows: sharedRequirementRows.value,
    width: 1180,
    height: totalHeight + 80,
  }
})

const canvasNodes = computed(() => {
  const nodes = []
  const root = canvasLayout.value.root
  nodes.push(buildCanvasNode('mold', root.key, root, props.mold, null))
  canvasLayout.value.partRows.forEach((row) => {
    nodes.push(buildCanvasNode('part', `part-${row.section.part.id ?? row.section.key}`, row, row.section.part, row.section))
    row.materialNodes.forEach((materialNode) => {
      nodes.push(buildCanvasNode('bom', materialNode.key, materialNode, materialNode.material, row.section))
    })
  })
  canvasLayout.value.sharedRows.forEach((row) => {
    nodes.push(buildCanvasNode('shared', row.key, row, row.requirement, null))
  })
  return nodes
})

const canvasEdges = computed(() => {
  const rootNode = canvasNodes.value.find((node) => node.type === 'mold')
  if (!rootNode) return []
  const edges = []
  canvasNodes.value
    .filter((node) => node.type === 'part')
    .forEach((partNode) => {
      edges.push({
        key: `${rootNode.key}-${partNode.key}`,
        kind: 'root',
        path: createConnectorPath(
          rootNode.actualX + rootNode.width,
          rootNode.actualY + rootNode.height / 2,
          partNode.actualX,
          partNode.actualY + partNode.height / 2
        ),
      })
    })

  canvasNodes.value
    .filter((node) => node.type === 'bom')
    .forEach((materialNode) => {
      const parentNode = canvasNodes.value.find((node) => node.key === `part-${materialNode.rawSection.part.id ?? materialNode.rawSection.key}`)
      if (!parentNode) return
      edges.push({
        key: `${parentNode.key}-${materialNode.key}`,
        kind: materialNode.shortage > 0 ? 'danger' : 'normal',
        path: createConnectorPath(
          parentNode.actualX + parentNode.width,
          parentNode.actualY + parentNode.height / 2,
          materialNode.actualX,
          materialNode.actualY + materialNode.height / 2
        ),
      })
    })
  canvasNodes.value
    .filter((node) => node.type === 'shared')
    .forEach((sharedNode) => {
      const linkedParts = sharedNode.raw?.linkedParts || []
      linkedParts.forEach((link) => {
        const parentNode = canvasNodes.value.find(
          (node) =>
            node.type === 'part' &&
            String(node.raw?.id ?? node.rawSection?.key) === String(link.partId ?? link.part_id ?? link.id)
        )
        if (!parentNode) return
        edges.push({
          key: `${parentNode.key}-${sharedNode.key}`,
          kind: 'shared',
          path: createConnectorPath(
            parentNode.actualX + parentNode.width,
            parentNode.actualY + parentNode.height / 2,
            sharedNode.actualX,
            sharedNode.actualY + sharedNode.height / 2
          ),
        })
      })
    })
  return edges
})

const sceneWidth = computed(() => canvasLayout.value.width)
const sceneHeight = computed(() => canvasLayout.value.height)
const scalePercent = computed(() => Math.round(canvasTransform.scale * 100))
const canvasViewportStyle = computed(() => ({
  width: `${sceneWidth.value}px`,
  height: `${sceneHeight.value}px`,
  left: `${Math.round(canvasTransform.x)}px`,
  top: `${Math.round(canvasTransform.y)}px`,
  zoom: `${canvasTransform.scale}`,
}))

function buildCanvasNode(type, key, layoutNode, raw, rawSection) {
  const offset = nodePositionOverrides.value[key] || { x: 0, y: 0 }
  const actualX = Math.round(layoutNode.x + offset.x)
  const actualY = Math.round(layoutNode.y + offset.y)

  if (type === 'mold') {
    return {
      key,
      type,
      raw,
      rawSection,
      width: layoutNode.width,
      height: layoutNode.height,
      actualX,
      actualY,
      style: buildNodeStyle(actualX, actualY, layoutNode.width, layoutNode.height),
      cardClass: ['node-card--mold', { 'is-active': selectedNode.value.type === 'mold' }],
      eyebrow: '模具主节点',
      tagType: props.statusTagType,
      tagLabel: props.statusLabel,
      statusPill: { label: props.statusLabel, tone: pillTone(props.statusTagType) },
      cornerLabel: null,
      cornerTone: null,
      compactLabel: `${raw?.moldNo || '-'} ${raw?.moldName || ''}`.trim(),
      title: raw?.moldNo || '-',
      name: raw?.moldName || '未命名模具',
      meta: [
        { label: '项目', value: props.displayProjectNo || '-' },
        { label: '进度', value: `${props.completionProgress}%` },
      ],
      tags: [
        { label: props.materialCompleteLabel, type: props.materialCompleteTag },
        { label: props.partCompleteLabel, type: props.partCompleteTag },
      ],
      shortage: 0,
    }
  }

  if (type === 'part') {
    return {
      key,
      type,
      raw,
      rawSection,
      width: layoutNode.width,
      height: layoutNode.height,
      actualX,
      actualY,
      style: buildNodeStyle(actualX, actualY, layoutNode.width, layoutNode.height),
      cardClass: ['node-card--part', partNodeStatusClass(raw?.status), { 'is-active': selectedNode.value.type === 'part' && String(selectedNode.value.id) === String(raw?.id ?? rawSection?.key) }],
      eyebrow: rawSection?.virtual ? '公共节点' : '零件节点',
      tagType: partStatusTag(raw?.status),
      tagLabel: partStatusLabel(raw?.status),
      statusPill: { label: partStatusLabel(raw?.status), tone: pillTone(partStatusTag(raw?.status)) },
      cornerLabel: null,
      cornerTone: null,
      cornerBottomLabel: raw?.quantity !== undefined && raw?.quantity !== null && raw?.quantity !== '' ? `${raw.quantity}件` : null,
      cornerBottomTone: 'muted',
      compactLabel: `${raw?.partNo || '-'} ${raw?.partName || ''}`.trim(),
      title: raw?.partNo || '未关联零件',
      name: raw?.partName || '模具公共物料',
      meta: [
        { label: '数量', value: raw?.quantity ?? '-' },
        { label: '物料', value: rawSection?.materials?.length ?? 0 },
      ],
      tags: [],
      shortage: 0,
    }
  }

  if (type === 'shared') {
    const linkedParts = raw?.linkedParts || []
    return {
      key,
      type,
      raw,
      rawSection,
      width: layoutNode.width,
      height: layoutNode.height,
      actualX,
      actualY,
      style: buildNodeStyle(actualX, actualY, layoutNode.width, layoutNode.height),
      cardClass: ['node-card--shared', { 'is-active': selectedNode.value.type === 'shared' && String(selectedNode.value.id) === String(raw?.id) }],
      eyebrow: '共料板节点',
      tagType: 'shared',
      tagLabel: `${linkedParts.length}个零件`,
      statusPill: null,
      cornerLabel: raw?.materialId ? '已绑定' : '缺料',
      cornerTone: raw?.materialId ? 'success' : 'danger',
      cornerBottomLabel: `${linkedParts.length}个零件`,
      cornerBottomTone: 'shared',
      compactLabel: `${raw?.boardPartCode || raw?.sharedGroupCode || '-'} ${raw?.boardPartName || ''}`.trim(),
      title: raw?.boardPartCode || raw?.sharedGroupCode || '-',
      name: [raw?.boardPartName || '共料板', raw?.materialName || ''].filter(Boolean).join(' / '),
      meta: [
        { label: '尺寸', value: formatSharedDimension(raw) },
        { label: '重量', value: raw?.weight ?? '-' },
      ],
      tags: [],
      shortage: 0,
    }
  }

  const shortage = Number(raw?.shortageQuantity || 0)
  return {
    key,
    type,
    raw,
    rawSection,
    width: layoutNode.width,
    height: layoutNode.height,
    actualX,
    actualY,
    style: buildNodeStyle(actualX, actualY, layoutNode.width, layoutNode.height),
    cardClass: ['node-card--material', materialNodeStatusClass(raw), { 'is-active': selectedNode.value.type === 'bom' && String(selectedNode.value.id) === String(raw?.id) }],
    eyebrow: '物料节点',
    tagType: purchaseStatusTag(resolvePurchaseStatus(raw)),
    tagLabel: resolvePurchaseStatus(raw),
    statusPill: null,
    cornerLabel: resolvePurchaseStatus(raw),
    cornerTone: pillTone(purchaseStatusTag(resolvePurchaseStatus(raw))),
    cornerBottomLabel: null,
    cornerBottomTone: null,
    compactLabel: `${raw?.materialNo || '-'} ${raw?.materialName || ''}`.trim(),
    title: raw?.materialNo || '-',
    name: raw?.materialName || '-',
    meta: [
      { label: '需求', value: raw?.quantity ?? 0 },
      { label: '缺料', value: shortage },
    ],
    tags: shortage > 0 ? [{ label: '需推进', type: 'danger' }] : [{ label: '已满足', type: 'success' }],
    shortage,
  }
}

function buildNodeStyle(x, y, width, height) {
  return {
    width: `${width}px`,
    minHeight: `${height}px`,
    left: `${Math.round(x)}px`,
    top: `${Math.round(y)}px`,
  }
}

function createConnectorPath(startX, startY, endX, endY) {
  const delta = Math.max(64, (endX - startX) * 0.42)
  return `M ${startX} ${startY} C ${startX + delta} ${startY}, ${endX - delta} ${endY}, ${endX} ${endY}`
}

function isNodeSelected(node) {
  if (node.type === 'mold') return selectedNode.value.type === 'mold'
  if (node.type === 'part') return selectedNode.value.type === 'part' && String(selectedNode.value.id) === String(node.raw?.id ?? node.rawSection?.key)
  if (node.type === 'shared') return selectedNode.value.type === 'shared' && String(selectedNode.value.id) === String(node.raw?.id)
  return selectedNode.value.type === 'bom' && String(selectedNode.value.id) === String(node.raw?.id)
}

function isNodeExpanded() {
  return true
}

function handleNodeSelect(node) {
  if (node.type === 'mold') {
    selectMold()
    return
  }
  if (node.type === 'part') {
    selectPart(node.rawSection)
    return
  }
  if (node.type === 'shared') {
    selectShared(node.raw)
    return
  }
  selectBom(node.raw, node.rawSection)
}

function emitAddBomFromMold() {
  emit('bom-add', {
    sourceType: 'mold',
    moldId: props.mold?.id,
    moldNo: props.mold?.moldNo,
    partId: undefined,
    partName: undefined,
    isPublic: true,
  })
}

function emitAddBomFromPart() {
  emit('bom-add', {
    sourceType: 'part',
    moldId: props.mold?.id,
    moldNo: props.mold?.moldNo,
    partId: selectedPartVirtual.value ? undefined : selectedPart.value?.id,
    partName: selectedPart.value?.partName,
    isPublic: Boolean(selectedPartVirtual.value),
    sectionKey: selectedPartSection.value?.key,
  })
}

function zoomIn() {
  applyZoom(0.12)
}

function zoomOut() {
  applyZoom(-0.12)
}

function resetViewport() {
  applyDefaultViewport()
}

function applyDefaultViewport() {
  canvasTransform.scale = DEFAULT_CANVAS_SCALE
  const rect = viewportRef.value?.getBoundingClientRect()
  const rootNode = canvasNodes.value.find((node) => node.type === 'mold')
  if (!rect || !rootNode) {
    canvasTransform.x = DEFAULT_VIEWPORT_LEFT
    canvasTransform.y = DEFAULT_VIEWPORT_TOP
    return
  }

  const targetRootCenterX = rect.width * DEFAULT_ROOT_VIEWPORT_X_RATIO
  const targetRootCenterY = rect.height * DEFAULT_ROOT_VIEWPORT_Y_RATIO
  const rootCenterX = rootNode.actualX + rootNode.width / 2
  const rootCenterY = rootNode.actualY + rootNode.height / 2

  canvasTransform.x = Math.round(targetRootCenterX - rootCenterX * canvasTransform.scale)
  canvasTransform.y = Math.round(targetRootCenterY - rootCenterY * canvasTransform.scale)
}

function applyZoom(delta, point = null) {
  const nextScale = Math.max(0.55, Math.min(1.8, Number((canvasTransform.scale + delta).toFixed(2))))
  if (nextScale === canvasTransform.scale) return
  const rect = viewportRef.value?.getBoundingClientRect()
  const pivotX = point?.x ?? rect?.width / 2 ?? 0
  const pivotY = point?.y ?? rect?.height / 2 ?? 0
  const ratio = nextScale / canvasTransform.scale
  canvasTransform.x = pivotX - (pivotX - canvasTransform.x) * ratio
  canvasTransform.y = pivotY - (pivotY - canvasTransform.y) * ratio
  canvasTransform.scale = nextScale
}

function handleCanvasWheel(event) {
  const rect = viewportRef.value?.getBoundingClientRect()
  const point = rect
    ? { x: event.clientX - rect.left, y: event.clientY - rect.top }
    : null
  applyZoom(event.deltaY < 0 ? 0.08 : -0.08, point)
}

function startPan(event) {
  if (event.button !== 0) return
  const target = event.target
  if (target.closest('.scene-node') || target.closest('.canvas-overlay--zoom')) return
  dragState.mode = 'pan'
  dragState.startX = event.clientX
  dragState.startY = event.clientY
  dragState.originX = canvasTransform.x
  dragState.originY = canvasTransform.y
  bindDragListeners()
}

function startNodeDrag(event, node) {
  if (event.button !== 0) return
  dragState.mode = 'node'
  dragState.nodeKey = node.key
  dragState.startX = event.clientX
  dragState.startY = event.clientY
  const currentOffset = nodePositionOverrides.value[node.key] || { x: 0, y: 0 }
  dragState.originX = currentOffset.x
  dragState.originY = currentOffset.y
  bindDragListeners()
}

function bindDragListeners() {
  window.addEventListener('pointermove', handlePointerMove)
  window.addEventListener('pointerup', stopDrag)
}

function handlePointerMove(event) {
  if (dragState.mode === 'pan') {
    canvasTransform.x = dragState.originX + (event.clientX - dragState.startX)
    canvasTransform.y = dragState.originY + (event.clientY - dragState.startY)
    return
  }
  if (dragState.mode === 'node' && dragState.nodeKey) {
    const next = {
      x: dragState.originX + (event.clientX - dragState.startX) / canvasTransform.scale,
      y: dragState.originY + (event.clientY - dragState.startY) / canvasTransform.scale,
    }
    nodePositionOverrides.value = {
      ...nodePositionOverrides.value,
      [dragState.nodeKey]: next,
    }
  }
}

function stopDrag() {
  dragState.mode = 'idle'
  dragState.nodeKey = ''
  window.removeEventListener('pointermove', handlePointerMove)
  window.removeEventListener('pointerup', stopDrag)
}

watch(
  () => props.mold?.id,
  () => {
    selectedNode.value = { type: 'mold', id: props.mold?.id ?? null, sectionKey: null }
  },
  { immediate: true }
)

watch(
  () => [props.partList.length, props.bomList.length, props.sharedRequirementList.length],
  () => {
    if (selectedNode.value.type === 'part') {
      const exists = partSections.value.some((section) => String(section.part.id ?? section.key) === String(selectedNode.value.id))
      if (!exists) selectMold()
    }
    if (selectedNode.value.type === 'bom') {
      const exists = props.bomList.some((item) => String(item.id) === String(selectedNode.value.id))
      if (!exists) selectMold()
    }
    if (selectedNode.value.type === 'shared') {
      const exists = props.sharedRequirementList.some((item) => String(item.id) === String(selectedNode.value.id))
      if (!exists) selectMold()
    }
  }
)

watch(
  () => [props.mold?.id, props.partList.length, props.bomList.length, props.sharedRequirementList.length],
  async () => {
    await nextTick()
    applyDefaultViewport()
  },
  { immediate: true }
)

onMounted(async () => {
  await nextTick()
  applyDefaultViewport()
})

onBeforeUnmount(() => {
  stopDrag()
})

function selectMold() {
  selectedNode.value = { type: 'mold', id: props.mold?.id ?? null, sectionKey: null }
}

function selectPart(section) {
  selectedNode.value = { type: 'part', id: section.part.id ?? section.key, sectionKey: section.key }
}

function selectBom(material, section) {
  selectedNode.value = { type: 'bom', id: material.id, sectionKey: section.key }
}

function selectShared(requirement) {
  selectedNode.value = { type: 'shared', id: requirement.id, sectionKey: null }
}

function formatDate(value) {
  if (!value) return '-'
  return parseTime(value, '{y}-{m}-{d}') || '-'
}

function resolvePurchaseStatus(row = {}) {
  if (!row) return '-'
  return row.purchaseStatus || (Number(row.isPurchased) === 1 ? '已请购' : '待采购')
}

function partStatusLabel(value) {
  return (
    {
      completed: '已完成',
      machining: '加工中',
      missing_program: '缺程序单',
      pending: '待加工',
    }[value] || value || '未设置'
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

function purchaseStatusTag(status) {
  return (
    {
      待采购: 'danger',
      已请购: 'warning',
      已下单: 'warning',
      部分到货: 'primary',
      已满足: 'success',
      库存充足: 'success',
    }[status] || 'info'
  )
}

function pillTone(type) {
  return (
    {
      primary: 'primary',
      shared: 'shared',
      warning: 'warning',
      success: 'success',
      danger: 'danger',
      info: 'muted',
    }[type] || 'muted'
  )
}

function partNodeStatusClass(status) {
  return (
    {
      completed: 'is-success',
      machining: 'is-warning',
      pending: 'is-muted',
    }[status] || 'is-muted'
  )
}

function materialNodeStatusClass(row = {}) {
  if (Number(row.shortageQuantity || 0) > 0) return 'is-danger'
  if (['已满足', '库存充足'].includes(resolvePurchaseStatus(row))) return 'is-success'
  if (['已请购', '已下单', '部分到货'].includes(resolvePurchaseStatus(row))) return 'is-warning'
  return 'is-muted'
}

function formatSharedDimension(row = {}) {
  const values = [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '')
  if (!values.length) return '-'
  return values.join(' × ')
}

function nextStepLabel(row = {}) {
  const shortageQuantity = Number(row.shortageQuantity || 0)
  const allocatedQuantity = Number(row.allocatedQuantity || 0)
  const inboundQuantity = Number(row.inboundQuantity || 0)
  const purchaseStatus = resolvePurchaseStatus(row)
  if (shortageQuantity <= 0) return '物料已满足'
  if (inboundQuantity > 0 && allocatedQuantity <= 0) return '执行入库分配'
  if (['已请购', '已下单', '部分到货'].includes(purchaseStatus)) return '跟进采购进度'
  return '生成物料采购'
}

function nextStepTagType(row = {}) {
  return (
    {
      物料已满足: 'success',
      执行入库分配: 'primary',
      跟进采购进度: 'warning',
      生成物料采购: 'danger',
    }[nextStepLabel(row)] || 'info'
  )
}
</script>

<style scoped>
.structure-shell {
  display: grid;
  grid-template-columns: minmax(0, calc(75% - 5px)) minmax(0, calc(25% - 15px));
  gap: 20px;
  margin-top: 2px;
  align-items: stretch;
}

.structure-board {
  border: none;
  border-radius: 0;
  background: transparent;
  padding: 0;
  box-shadow: none;
  overflow: visible;
  font-family: 'Microsoft YaHei UI', 'Microsoft YaHei', 'PingFang SC', 'Heiti SC', 'Source Han Sans SC', sans-serif;
}

.legend-list {
  display: grid;
  gap: 10px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #60758c;
  font-size: 12px;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 999px;
}

.legend-dot.is-primary {
  background: linear-gradient(135deg, #204d8f, #3e7bd6);
}

.legend-dot.is-white {
  background: #ffffff;
  border: 1px solid rgba(148, 163, 184, 0.45);
}

.legend-dot.is-warning {
  background: #f59e0b;
}

.legend-dot.is-danger {
  background: #ef4444;
}

.legend-dot.is-success {
  background: #22c55e;
}

.legend-dot.is-shared {
  background: #0f766e;
}

.selection-pill {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  max-width: 100%;
  padding: 10px 14px;
  border-radius: 999px;
  background: rgba(16, 35, 59, 0.06);
  color: #60758c;
  font-size: 12px;
  flex-wrap: wrap;
}

.selection-pill--overlay {
  width: 100%;
  border-radius: var(--mold-detail-radius, 15px);
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid rgba(148, 163, 184, 0.18);
}

.selection-pill__label {
  color: #2f66da;
  font-weight: 700;
}

.structure-canvas {
  position: relative;
  height: 700px;
  overflow: hidden;
  border-radius: var(--mold-detail-radius, 15px);
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: linear-gradient(180deg, #fbfcfe, #f4f7fb);
  cursor: grab;
  backface-visibility: hidden;
}

.canvas-overlay {
  position: absolute;
  z-index: 6;
}

.canvas-overlay--guide {
  top: 14px;
  left: 14px;
  width: 320px;
}

.canvas-overlay--guide.is-collapsed {
  width: auto;
}

.canvas-overlay--zoom {
  top: 14px;
  right: 14px;
}

.canvas-overlay--legend {
  left: 14px;
  bottom: 14px;
  width: 230px;
  display: grid;
  gap: 10px;
}

.overlay-card {
  border: 1px solid rgba(148, 163, 184, 0.18);
  background: rgba(255, 255, 255, 0.96);
  border-radius: var(--mold-detail-radius, 15px);
  padding: 12px 14px;
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.06);
}

.overlay-card--compact {
  padding: 12px;
}

.overlay-card--toolbar {
  padding: 8px 10px;
}

.overlay-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.overlay-card__title {
  font-size: 14px;
  font-weight: 700;
  color: #10233b;
}

.overlay-card__hint {
  font-size: 11px;
  color: #7b8ea4;
}

.overlay-card__hint--button {
  border: none;
  background: transparent;
  cursor: pointer;
  padding: 0;
}

.guide-toggle {
  width: 36px;
  height: 36px;
  border-radius: 999px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: rgba(255, 255, 255, 0.96);
  color: #334155;
  font-size: 18px;
  font-weight: 700;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08);
  cursor: pointer;
}

.guide-toggle:hover {
  border-color: rgba(76, 132, 255, 0.35);
  color: #2563eb;
}

.overlay-card__list {
  display: grid;
  gap: 10px;
}

.overlay-card__item {
  display: grid;
  grid-template-columns: 24px minmax(0, 1fr);
  gap: 9px;
  align-items: flex-start;
  font-size: 12px;
  line-height: 1.6;
  color: #60758c;
}

.overlay-card__key {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 999px;
  background: rgba(76, 132, 255, 0.1);
  color: #2f66da;
  font-size: 12px;
  font-weight: 700;
}

.zoom-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
}

.zoom-toolbar__value {
  min-width: 42px;
  text-align: center;
  font-size: 12px;
  font-weight: 700;
  color: #1e3a5f;
}

.zoom-toolbar__actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.zoom-toolbar__button {
  border: 1px solid rgba(148, 163, 184, 0.24);
  background: #fff;
  color: #334155;
  border-radius: var(--mold-detail-radius, 15px);
  min-width: 10px;
  height: 28px;
  padding: 0 8px;
  font-size: 13px;
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
}

.zoom-toolbar__button.is-reset {
  min-width: 46px;
  font-size: 12px;
  font-weight: 600;
}

.zoom-toolbar__button:hover {
  border-color: rgba(76, 132, 255, 0.35);
  color: #2563eb;
}

.structure-canvas:active {
  cursor: grabbing;
}

.structure-canvas__backdrop,
.structure-canvas__grid {
  position: absolute;
  inset: 0;
}

.structure-canvas__backdrop {
  background:
    radial-gradient(circle at 20% 18%, rgba(76, 132, 255, 0.08), transparent 22%),
    radial-gradient(circle at 78% 12%, rgba(34, 197, 94, 0.06), transparent 16%),
    radial-gradient(circle at 84% 84%, rgba(245, 158, 11, 0.06), transparent 16%);
}

.structure-canvas__grid {
  background-image:
    linear-gradient(rgba(96, 117, 140, 0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(96, 117, 140, 0.06) 1px, transparent 1px);
  background-size: 22px 22px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.96), rgba(0, 0, 0, 0.5));
}

.structure-canvas__viewport {
  position: absolute;
  transform: none;
  will-change: auto;
}

.structure-canvas__edges {
  position: absolute;
  left: 0;
  top: 0;
  overflow: visible;
  pointer-events: none;
}

.canvas-edge {
  fill: none;
  stroke-width: 2.5;
  stroke-linecap: round;
  opacity: 0.92;
}

.canvas-edge.is-root {
  stroke: rgba(62, 123, 214, 0.7);
}

.canvas-edge.is-normal {
  stroke: rgba(76, 132, 255, 0.46);
}

.canvas-edge.is-danger {
  stroke: rgba(239, 68, 68, 0.52);
}

.canvas-edge.is-shared {
  stroke: rgba(15, 118, 110, 0.62);
  stroke-dasharray: 6 6;
}

.scene-node {
  position: absolute;
  left: 0;
  top: 0;
  z-index: 2;
  backface-visibility: hidden;
}

.scene-node.is-selected {
  z-index: 5;
}

.scene-node .node-card {
  min-height: 100%;
}

.node-drag-handle {
  position: absolute;
  top: -10px;
  right: -8px;
  border: 1px solid rgba(148, 163, 184, 0.3);
  background: #ffffff;
  color: transparent;
  border-radius: 999px;
  font-size: 0;
  line-height: 1;
  width: 24px;
  height: 24px;
  box-shadow: 0 6px 14px rgba(15, 23, 42, 0.06);
  cursor: grab;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.node-drag-handle:active {
  cursor: grabbing;
}

.node-drag-handle::before {
  content: '';
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background-image:
    radial-gradient(circle, rgba(100, 116, 139, 0.85) 1px, transparent 1.5px),
    radial-gradient(circle, rgba(100, 116, 139, 0.85) 1px, transparent 1.5px),
    radial-gradient(circle, rgba(100, 116, 139, 0.85) 1px, transparent 1.5px),
    radial-gradient(circle, rgba(100, 116, 139, 0.85) 1px, transparent 1.5px);
  background-size: 4px 4px;
  background-position: 0 0, 6px 0, 0 6px, 6px 6px;
  background-repeat: no-repeat;
}

.structure-canvas__empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #6b7d92;
  font-size: 14px;
}

.structure-board__heads {
  display: grid;
  grid-template-columns: 220px 240px minmax(0, 1fr);
  gap: 20px;
  margin-bottom: 12px;
}

.board-head {
  padding: 10px 14px;
  border-radius: var(--mold-detail-radius, 15px);
  background: rgba(16, 35, 59, 0.04);
  color: #41556c;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.structure-board__body {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.structure-root {
  position: sticky;
  top: 16px;
}

.structure-branches {
  position: relative;
  min-height: 280px;
}

.structure-branches__list {
  position: relative;
  padding-left: 24px;
}

.structure-branches__list::before {
  content: '';
  position: absolute;
  left: 0;
  top: 24px;
  bottom: 24px;
  width: 2px;
  background: linear-gradient(180deg, rgba(120, 155, 198, 0.55), rgba(120, 155, 198, 0.1));
}

.branch-row {
  position: relative;
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  gap: 20px;
  margin-bottom: 18px;
}

.branch-row:last-child {
  margin-bottom: 0;
}

.branch-row::before {
  content: '';
  position: absolute;
  left: -24px;
  top: 42px;
  width: 24px;
  border-top: 2px solid rgba(120, 155, 198, 0.55);
}

.branch-row__materials {
  position: relative;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
  padding-left: 24px;
}

.branch-row__materials::before {
  content: '';
  position: absolute;
  left: 0;
  top: 20px;
  bottom: 20px;
  width: 2px;
  background: linear-gradient(180deg, rgba(120, 155, 198, 0.5), rgba(120, 155, 198, 0.12));
}

.branch-row__empty {
  min-height: 88px;
  border: 1px dashed rgba(120, 155, 198, 0.45);
  border-radius: var(--mold-detail-radius, 15px);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #7b8ea4;
  background: rgba(255, 255, 255, 0.85);
}

.node-card {
  width: 100%;
  border: 1px solid rgba(15, 23, 42, 0.72);
  background: #ffffff;
  border-radius: var(--mold-detail-radius, 15px);
  padding: 7px 10px;
  text-align: left;
  cursor: pointer;
  transition: none;
  box-shadow: 0 8px 18px rgba(15, 23, 42, 0.08);
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  font-synthesis-weight: none;
  position: relative;
}

.node-card:hover {
  transform: none;
  box-shadow: 0 8px 18px rgba(15, 23, 42, 0.08);
}

.node-card.is-active {
  border-color: #4c84ff;
  box-shadow: 0 0 0 2px rgba(76, 132, 255, 0.16), 0 8px 18px rgba(15, 23, 42, 0.08);
}

.node-card--mold {
  background: linear-gradient(180deg, rgba(232, 241, 255, 0.98), rgba(214, 230, 255, 0.96));
  color: #10233b;
  border-color: rgba(76, 132, 255, 0.45);
  box-shadow: 0 10px 24px rgba(76, 132, 255, 0.16);
}

.node-card--mold .node-card__title {
  color: #17345f;
}

.node-card--mold .node-card__meta,
.node-card--mold .node-card__name,
.node-card--mold .node-card__eyebrow,
.node-card--mold .node-card__compact-text {
  color: #41556c;
}

.node-card__compact {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 20px;
}

.node-card__compact-text {
  min-width: 0;
  flex: 1;
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  letter-spacing: 0;
}

.node-card__compact-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 6px;
  border-radius: 999px;
  font-size: 9px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  flex: none;
}

.node-card--part.is-warning {
  border-color: rgba(234, 179, 8, 0.55);
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(248, 250, 252, 0.95));
}

.node-card--part.is-success {
  border-color: rgba(34, 197, 94, 0.48);
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(248, 250, 252, 0.95));
}

.node-card--material.is-danger {
  border-color: rgba(239, 68, 68, 0.5);
  background: linear-gradient(180deg, rgba(254, 242, 242, 0.96), rgba(255, 255, 255, 0.94));
}

.node-card--material.is-warning {
  border-color: rgba(234, 179, 8, 0.5);
  background: linear-gradient(180deg, rgba(255, 251, 235, 0.96), rgba(255, 255, 255, 0.94));
}

.node-card--material.is-success {
  border-color: rgba(34, 197, 94, 0.48);
  background: linear-gradient(180deg, rgba(240, 253, 244, 0.96), rgba(255, 255, 255, 0.94));
}

.node-card--shared {
  border-color: rgba(15, 118, 110, 0.42);
  background: linear-gradient(180deg, rgba(240, 253, 250, 0.98), rgba(255, 255, 255, 0.95));
}

.node-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 2px;
}

.node-card__eyebrow {
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.02em;
  text-transform: uppercase;
  color: #5f728a;
  display: inline-block;
  margin-bottom: 2px;
}

.node-card__mainline {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.node-card__corner {
  position: absolute;
  top: 6px;
  right: 8px;
  padding: 2px 6px;
  border-radius: 999px;
  font-size: 9px;
  font-weight: 500;
  line-height: 1;
  border: 1px solid transparent;
}

.node-card__corner-bottom {
  position: absolute;
  right: 8px;
  bottom: 6px;
  padding: 2px 6px;
  border-radius: 999px;
  font-size: 9px;
  font-weight: 500;
  line-height: 1;
  border: 1px solid transparent;
}

.node-card__title {
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.2;
  padding-right: 44px;
  letter-spacing: 0;
}

.node-card__name {
  margin-top: 1px;
  color: #475569;
  font-size: 11px;
  font-weight: 500;
  line-height: 1.2;
  padding-right: 44px;
  letter-spacing: 0;
}

.node-card--part .node-card__title,
.node-card--part .node-card__name {
  padding-right: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.node-card__status {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 6px;
  border-radius: 999px;
  font-size: 9px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
}

.node-card__detail {
  display: none;
}

.node-card.is-expanded {
  padding: 8px 10px;
}

.node-card.is-expanded .node-card__compact {
  display: none;
}

.node-card.is-expanded .node-card__detail {
  display: block;
}

.node-card.is-collapsed .node-card__detail {
  display: none;
}

.node-card__status.is-primary,
.node-card__corner.is-primary,
.node-card__corner-bottom.is-primary {
  background: #dbeafe;
  color: #1d4ed8;
  border-color: #93c5fd;
}

.node-card__status.is-shared,
.node-card__corner.is-shared,
.node-card__corner-bottom.is-shared {
  background: #ccfbf1;
  color: #0f766e;
  border-color: #5eead4;
}

.node-card--mold .node-card__compact-pill,
.node-card--mold .node-card__status {
  font-weight: 500;
}

.node-card__status.is-warning,
.node-card__corner.is-warning,
.node-card__corner-bottom.is-warning {
  background: #fef3c7;
  color: #b45309;
  border-color: #fbbf24;
}

.node-card__status.is-success,
.node-card__corner.is-success,
.node-card__corner-bottom.is-success {
  background: #dcfce7;
  color: #15803d;
  border-color: #86efac;
}

.node-card__status.is-danger,
.node-card__corner.is-danger,
.node-card__corner-bottom.is-danger {
  background: #fee2e2;
  color: #b91c1c;
  border-color: #fca5a5;
}

.node-card__status.is-muted,
.node-card__corner.is-muted,
.node-card__corner-bottom.is-muted {
  background: #e2e8f0;
  color: #334155;
  border-color: #94a3b8;
}

.structure-sidebar {
  border-radius: var(--mold-detail-radius, 15px);
  position: sticky;
  top: 0;
  height: 700px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.structure-sidebar :deep(.el-card__body) {
  flex: 1;
  min-height: 0;
  padding: 8px 0 10px;
}

.structure-sidebar :deep(.el-scrollbar__view) {
  padding: 0;
}

.structure-sidebar__header {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: flex-start;
}

.structure-sidebar__header-main {
  min-width: 0;
  flex: 1;
}

.structure-sidebar__header-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-width: 0;
}

.structure-sidebar__title {
  font-size: 18px;
  font-weight: 700;
  color: #10233b;
  flex: 0 0 auto;
  white-space: nowrap;
}

.structure-sidebar__subtitle {
  margin-top: 4px;
  font-size: 12px;
  color: #71839a;
  line-height: 1.6;
}

.structure-sidebar__header-actions {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  min-width: 0;
  flex: 0 0 auto;
  flex-wrap: nowrap;
  white-space: nowrap;
}

.structure-sidebar__header-actions :deep(.el-button) {
  margin: 0;
  min-height: auto;
  padding: 0 2px;
  border-radius: 0;
  font-size: 13px;
  line-height: 1.2;
  font-weight: 700;
}

.sidebar-content {
  display: grid;
  gap: 16px;
  padding: 0;
}

.sidebar-section {
  border: 1px solid rgba(148, 163, 184, 0.18);
  border-radius: var(--mold-detail-radius, 15px);
  padding: 14px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(248, 250, 252, 0.95));
}

.sidebar-section--plain {
  border: 0;
  border-radius: 0;
  padding: 0;
  background: transparent;
}

.sidebar-section--plain + .sidebar-section--plain {
  padding-top: 16px;
  border-top: 1px solid rgba(226, 232, 240, 0.9);
}

.sidebar-section__title {
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 700;
  color: #10233b;
}

.status-card + .status-card {
  margin-top: 14px;
}

.status-card {
  padding: 12px;
  border-radius: var(--mold-detail-radius, 15px);
  background: rgba(15, 23, 42, 0.03);
}

.status-card--check {
  padding: 0;
  border-radius: 0;
  background: transparent;
  border: 0;
}

.status-card--check + .status-card--check {
  padding-top: 14px;
  border-top: 1px solid rgba(226, 232, 240, 0.9);
}

.status-card__row,
.amount-card__row,
.guide-card__headline,
.guide-card__line {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.status-card__meta,
.amount-card__meta,
.guide-card__desc {
  margin-top: 8px;
  font-size: 12px;
  color: #6b7d92;
  line-height: 1.6;
}

.status-card__actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.status-card__actions--material {
  flex-wrap: nowrap;
  gap: 6px;
}

.status-card__actions--material :deep(.el-button) {
  margin-left: 0;
  padding-left: 10px;
  padding-right: 10px;
  flex: 0 1 auto;
  min-width: 0;
}

.guide-card {
  display: grid;
  gap: 10px;
}

.guide-card__headline strong,
.guide-card__line strong {
  color: #10233b;
}

.guide-card__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.guide-card__mini {
  padding: 10px 12px;
  border-radius: var(--mold-detail-radius, 15px);
  background: rgba(15, 23, 42, 0.03);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.guide-card__mini span {
  font-size: 11px;
  color: #71839a;
}

.guide-card__mini strong {
  font-size: 12px;
  line-height: 1.5;
}

.alert-stack {
  margin-top: 12px;
  display: grid;
  gap: 10px;
}

.alert-chip {
  padding: 12px;
  border-radius: var(--mold-detail-radius, 15px);
  border: 1px solid transparent;
}

.alert-chip.is-danger {
  background: rgba(254, 242, 242, 0.9);
  border-color: rgba(239, 68, 68, 0.24);
}

.alert-chip.is-warning {
  background: rgba(255, 251, 235, 0.92);
  border-color: rgba(234, 179, 8, 0.26);
}

.alert-chip.is-info {
  background: rgba(239, 246, 255, 0.92);
  border-color: rgba(59, 130, 246, 0.2);
}

.alert-chip__title {
  font-weight: 700;
  color: #10233b;
}

.alert-chip__desc {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.6;
  color: #6b7d92;
}

.amount-stack {
  display: grid;
  gap: 10px;
}

.amount-card {
  padding: 12px;
  border-radius: var(--mold-detail-radius, 15px);
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(148, 163, 184, 0.2);
}

.sidebar-action-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.sidebar-descriptions--part,
.sidebar-descriptions--bom {
  width: 100%;
}

.sidebar-descriptions--part :deep(.el-descriptions__body),
.sidebar-descriptions--bom :deep(.el-descriptions__body) {
  background: #fff;
}

.sidebar-descriptions--part :deep(.el-descriptions__table),
.sidebar-descriptions--bom :deep(.el-descriptions__table) {
  table-layout: fixed;
}

.sidebar-descriptions--part :deep(.el-descriptions__label.el-descriptions__cell.is-bordered-label),
.sidebar-descriptions--bom :deep(.el-descriptions__label.el-descriptions__cell.is-bordered-label) {
  width: 34%;
  padding: 12px 14px;
  font-size: 14px;
  font-weight: 700;
  color: #4b5563;
  vertical-align: middle;
}

.sidebar-descriptions--part :deep(.el-descriptions__content.el-descriptions__cell.is-bordered-content),
.sidebar-descriptions--bom :deep(.el-descriptions__content.el-descriptions__cell.is-bordered-content) {
  padding: 12px 14px;
  font-size: 14px;
  line-height: 1.4;
  color: #1f2937;
  vertical-align: middle;
  word-break: break-word;
}

.sidebar-guide {
  display: grid;
  gap: 10px;
}

.sidebar-guide__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.sidebar-guide__title {
  margin-bottom: 0;
}

.sidebar-guide__text {
  font-size: 14px;
  line-height: 1.8;
  color: #6b7d92;
}

.shared-part-list {
  display: grid;
  gap: 10px;
}

.shared-part-item {
  padding: 10px 12px;
  border: 1px solid rgba(37, 99, 235, 0.12);
  border-radius: var(--mold-detail-radius, 15px);
  background: rgba(239, 246, 255, 0.55);
}

.shared-part-item__title {
  font-size: 13px;
  font-weight: 700;
  color: #10233b;
}

.shared-part-item__desc {
  margin-top: 4px;
  font-size: 12px;
  color: #64748b;
}

.shared-part-item__meta {
  margin-top: 6px;
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 12px;
  color: #475569;
}

.shared-part-empty {
  color: #7b8ea4;
  font-size: 13px;
}

@media (max-width: 1380px) {
  .structure-shell {
    grid-template-columns: 1fr;
  }

  .structure-sidebar {
    position: static;
    height: auto;
  }
}

@media (max-width: 1080px) {
  .canvas-overlay--zoom {
    top: 12px;
    right: 12px;
  }

  .canvas-overlay--guide,
  .canvas-overlay--legend {
    left: 12px;
    width: calc(100% - 24px);
  }

  .canvas-overlay--guide {
    top: 12px;
  }

  .canvas-overlay--legend {
    bottom: 12px;
  }

  .structure-sidebar__header {
    flex-wrap: wrap;
  }

  .structure-sidebar__header-top {
    flex-wrap: wrap;
    align-items: flex-start;
  }

  .structure-sidebar__header-actions {
    flex-wrap: wrap;
    white-space: normal;
  }

  .structure-board__heads {
    display: none;
  }

  .structure-board__body {
    grid-template-columns: 1fr;
  }

  .structure-root {
    position: static;
  }

  .structure-branches__list {
    padding-left: 0;
  }

  .structure-branches__list::before,
  .branch-row::before,
  .branch-row__materials::before {
    display: none;
  }

  .branch-row {
    grid-template-columns: 1fr;
  }

  .branch-row__materials {
    padding-left: 0;
  }
}
</style>
