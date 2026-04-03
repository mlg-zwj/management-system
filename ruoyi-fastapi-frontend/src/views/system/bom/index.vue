<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" class="query-form">
      <el-form-item label="BOM编号" prop="bomNo">
        <el-input v-model="queryParams.bomNo" placeholder="请输入 BOM 编号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="模具" prop="moldId">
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
      <el-form-item label="缺料视角" prop="shortageScope">
        <el-select v-model="queryParams.shortageScope" placeholder="全部" clearable style="width: 160px">
          <el-option label="全部" value="all" />
          <el-option label="仅缺料" value="shortage" />
          <el-option label="已齐套" value="satisfied" />
        </el-select>
      </el-form-item>
      <el-form-item label="采购闭环" prop="purchaseClosedScope">
        <el-select v-model="queryParams.purchaseClosedScope" placeholder="全部" clearable style="width: 160px">
          <el-option label="全部" value="all" />
          <el-option label="未闭环" value="open" />
          <el-option label="已闭环" value="closed" />
        </el-select>
      </el-form-item>
      <el-form-item label="预计到货" prop="expectedDateRange">
        <el-date-picker
          v-model="queryParams.expectedDateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          unlink-panels
          style="width: 260px"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-card shadow="never" class="guide-card">
      <div class="guide-card__content">
        <div>
          <div class="guide-card__title">BOM 业务推进视图</div>
          <div class="guide-card__desc">
            不再只看数据清单，先看当前缺料、采购和分配卡在哪一步，再直接跳到下一步动作。
          </div>
        </div>
        <div class="guide-card__actions">
          <el-button :type="activeTab === 'pendingPurchase' ? 'primary' : 'default'" @click="applyBusinessFocus('pendingPurchase')">待采购</el-button>
          <el-button :type="activeTab === 'purchaseProgress' ? 'primary' : 'default'" @click="applyBusinessFocus('purchaseProgress')">采购进度</el-button>
          <el-button :type="activeTab === 'detail' ? 'primary' : 'default'" @click="applyBusinessFocus('detail')">BOM明细</el-button>
          <el-button :type="queryParams.shortageScope === 'shortage' ? 'primary' : 'default'" @click="applyQuickFilter({ shortageScope: 'shortage' })">仅看缺料</el-button>
          <el-button :type="queryParams.purchaseClosedScope === 'open' ? 'primary' : 'default'" @click="applyQuickFilter({ purchaseClosedScope: 'open' })">未闭环</el-button>
        </div>
      </div>
      <div class="guide-card__focus">{{ bomFocusText }}</div>
    </el-card>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'detail'"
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
          v-if="activeTab === 'detail'"
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate"
          v-hasPermi="['system:bom:edit']"
        >
          修改
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          v-if="activeTab === 'detail'"
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['system:bom:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="loadActiveTab"></right-toolbar>
    </el-row>

    <el-row :gutter="16" class="summary-row">
      <el-col :xs="12" :sm="12" :md="6" v-for="card in summaryCards" :key="card.label">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: card.active }" @click="card.onClick?.()">
          <div class="summary-label">{{ card.label }}</div>
          <div class="summary-value" :class="card.type">{{ card.value }}</div>
        </el-card>
      </el-col>
    </el-row>

    <section class="bom-console">
      <el-card shadow="never" class="bom-console__panel bom-console__panel--actions">
        <template #header>
          <div class="bom-console__header">
            <div>
              <div class="bom-console__title">业务推进台</div>
              <div class="bom-console__subtitle">按动作看待处理，不再先猜应该切哪张表。</div>
            </div>
            <el-tag type="primary" effect="plain">{{ spotlightModeLabel }}</el-tag>
          </div>
        </template>
        <div class="bom-console__grid">
          <button
            v-for="item in operationCards"
            :key="item.key"
            type="button"
            class="ops-card"
            :class="[item.tone, { active: spotlightMode === item.key }]"
            @click="applySpotlightMode(item.key, item.tab, item.patch)"
          >
            <div class="ops-card__label">{{ item.label }}</div>
            <div class="ops-card__value">{{ item.count }}</div>
            <div class="ops-card__desc">{{ item.description }}</div>
          </button>
        </div>
        <div class="bom-console__toolbar">
          <div class="bom-console__toolbar-label">当前组合</div>
          <div class="bom-console__chips">
            <el-tag effect="plain">{{ activeTabLabel }}</el-tag>
            <el-tag v-if="spotlightMode !== 'all'" type="danger" effect="plain">{{ spotlightModeLabel }}</el-tag>
            <el-tag v-if="queryParams.shortageScope === 'shortage'" type="warning" effect="plain">仅缺料</el-tag>
            <el-tag v-if="queryParams.purchaseClosedScope === 'open'" type="warning" effect="plain">未闭环</el-tag>
            <el-tag v-if="queryParams.purchaseClosedScope === 'closed'" type="success" effect="plain">已闭环</el-tag>
            <el-tag v-if="queryParams.expectedDateRange?.length === 2" type="info" effect="plain">
              到货 {{ queryParams.expectedDateRange[0] }} 至 {{ queryParams.expectedDateRange[1] }}
            </el-tag>
          </div>
          <div class="bom-console__toolbar-actions">
            <el-button text @click="applyExpectedDatePreset(7)">近7天到货</el-button>
            <el-button text @click="applyExpectedDatePreset(3)">近3天到货</el-button>
            <el-button text @click="clearConsoleFocus">清除聚焦</el-button>
          </div>
        </div>
      </el-card>

      <el-card shadow="never" class="bom-console__panel bom-console__panel--blockers">
        <template #header>
          <div class="bom-console__header">
            <div>
              <div class="bom-console__title">阻塞清单</div>
              <div class="bom-console__subtitle">优先把最影响齐套和入库闭环的条目往前推。</div>
            </div>
            <el-tag type="danger" effect="dark">TOP {{ blockerRows.length }}</el-tag>
          </div>
        </template>
        <el-empty v-if="!blockerRows.length" description="当前筛选下没有明显阻塞项" />
        <div v-else class="blocker-list">
          <div v-for="item in blockerRows" :key="item.blockerKey" class="blocker-item">
            <div class="blocker-item__head">
              <div>
                <div class="blocker-item__title">{{ item.materialName || item.materialNo || item.bomNo || '未命名条目' }}</div>
                <div class="blocker-item__meta">
                  <span>{{ item.moldName || item.moldNo || '未关联模具' }}</span>
                  <span>{{ item.partName || '未关联零件' }}</span>
                  <span>{{ item.purchaseStatus || '待采购' }}</span>
                </div>
              </div>
              <el-tag :type="item.riskType" effect="light">{{ item.riskLabel }}</el-tag>
            </div>
            <div class="blocker-item__hint">{{ item.blockerHint }}</div>
            <div class="blocker-item__foot">
              <div class="blocker-item__stats">
                <span>缺料 {{ item.shortageQuantity }}</span>
                <span>到货 {{ item.inboundQuantity }}</span>
                <span>已分配 {{ item.allocatedQuantity }}</span>
              </div>
              <div class="blocker-item__actions">
                <el-button text type="primary" @click="handleBlockerDrillDown(item)">聚焦条目</el-button>
                <el-button text :type="bomNextActionType(item)" @click="handleBomNextAction(item)">{{ bomNextActionLabel(item) }}</el-button>
              </div>
            </div>
          </div>
        </div>
      </el-card>
    </section>

    <el-card shadow="never" class="content-card">
      <template #header>
        <div class="card-header">
          <span>业务视图</span>
          <el-radio-group v-model="activeTab" @change="handleTabChange">
            <el-radio-button label="pendingPurchase">待采购</el-radio-button>
            <el-radio-button label="purchaseProgress">采购进度</el-radio-button>
            <el-radio-button label="detail">BOM明细</el-radio-button>
            <el-radio-button label="moldSummary">按模具汇总</el-radio-button>
            <el-radio-button label="materialSummary">按物料汇总</el-radio-button>
          </el-radio-group>
        </div>
      </template>

      <el-table
        v-if="activeTab === 'detail'"
        v-loading="loading"
        :data="filteredDetailRows"
        border
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column label="BOM编号" align="center" prop="bomNo" min-width="140" />
        <el-table-column label="模具" align="center" prop="moldName" min-width="140" show-overflow-tooltip />
        <el-table-column label="零件" align="center" prop="partName" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格型号" align="center" prop="specification" min-width="160" show-overflow-tooltip />
        <el-table-column label="需求量" align="center" prop="quantity" width="90" />
        <el-table-column label="库存" align="center" prop="stockQuantity" width="90" />
        <el-table-column label="缺料" align="center" prop="shortageQuantity" width="90">
          <template #default="{ row }">
            <span :class="row.shortageQuantity > 0 ? 'text-danger' : 'text-success'">{{ row.shortageQuantity }}</span>
          </template>
        </el-table-column>
        <el-table-column label="阻塞提示" align="center" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <span :class="bomBlockHintType(row)">{{ bomBlockHint(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="已分配" align="center" prop="allocatedQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预计到货" align="center" prop="expectedDate" width="120">
          <template #default="{ row }">
            <span>{{ parseTime(row.expectedDate, '{y}-{m}-{d}') || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="下一步动作" align="center" width="120">
          <template #default="{ row }">
            <el-tag :type="bomNextActionType(row)" effect="plain">{{ bomNextActionLabel(row) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="340" class-name="small-padding fixed-width">
          <template #default="{ row }">
            <el-button
              link
              :type="bomNextActionType(row)"
              icon="Position"
              @click="handleBomNextAction(row)"
            >
              {{ bomNextActionLabel(row) }}
            </el-button>
            <el-button link type="primary" icon="View" @click="handleViewMoldDetail(row)">模具</el-button>
            <el-button link type="primary" icon="Van" @click="handleViewInboundAllocation(row)">入库</el-button>
            <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['system:bom:edit']">修改</el-button>
            <el-button link type="danger" icon="Delete" @click="handleDelete(row)" v-hasPermi="['system:bom:remove']">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-table v-else-if="activeTab === 'moldSummary'" v-loading="loading" :data="filteredReportRows" border>
        <el-table-column label="模具" align="center" prop="moldName" min-width="150" show-overflow-tooltip />
        <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" />
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="180" show-overflow-tooltip />
        <el-table-column label="规格型号" align="center" prop="specification" min-width="160" show-overflow-tooltip />
        <el-table-column label="BOM条目数" align="center" prop="bomCount" width="100" />
        <el-table-column label="总需求量" align="center" prop="totalQuantity" width="100" />
        <el-table-column label="库存" align="center" prop="stockQuantity" width="90" />
        <el-table-column label="缺料" align="center" prop="shortageQuantity" width="90" />
        <el-table-column label="已分配" align="center" prop="allocatedQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="下一步动作" align="center" width="120">
          <template #default="{ row }">
            <el-tag :type="bomNextActionType(row)" effect="plain">{{ bomNextActionLabel(row) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="240">
          <template #default="{ row }">
            <el-button link :type="bomNextActionType(row)" icon="Position" @click="handleBomNextAction(row)">{{ bomNextActionLabel(row) }}</el-button>
            <el-button link type="primary" icon="View" @click="handleViewMoldDetail(row)">模具</el-button>
            <el-button link type="primary" icon="Tickets" @click="handleViewPurchaseProgress(row)">采购</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-table v-else-if="activeTab === 'materialSummary'" v-loading="loading" :data="filteredReportRows" border>
        <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" />
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="180" show-overflow-tooltip />
        <el-table-column label="规格型号" align="center" prop="specification" min-width="160" show-overflow-tooltip />
        <el-table-column label="关联模具数" align="center" prop="moldCount" width="110" />
        <el-table-column label="BOM条目数" align="center" prop="bomCount" width="100" />
        <el-table-column label="总需求量" align="center" prop="totalQuantity" width="100" />
        <el-table-column label="库存" align="center" prop="stockQuantity" width="90" />
        <el-table-column label="缺料" align="center" prop="shortageQuantity" width="90" />
        <el-table-column label="已分配" align="center" prop="allocatedQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="下一步动作" align="center" width="120">
          <template #default="{ row }">
            <el-tag :type="bomNextActionType(row)" effect="plain">{{ bomNextActionLabel(row) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="180">
          <template #default="{ row }">
            <el-button link :type="bomNextActionType(row)" icon="Position" @click="handleBomNextAction(row)">{{ bomNextActionLabel(row) }}</el-button>
            <el-button link type="primary" icon="Tickets" @click="handleViewPurchaseProgress(row)">采购</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-table v-else-if="activeTab === 'purchaseProgress'" v-loading="loading" :data="filteredReportRows" border>
        <el-table-column label="BOM编号" align="center" prop="bomNo" min-width="140" />
        <el-table-column label="模具" align="center" prop="moldName" min-width="140" show-overflow-tooltip />
        <el-table-column label="零件" align="center" prop="partName" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="需求量" align="center" prop="requiredQuantity" width="90" />
        <el-table-column label="库存" align="center" prop="stockQuantity" width="90" />
        <el-table-column label="缺料" align="center" prop="shortageQuantity" width="90" />
        <el-table-column label="请购量" align="center" prop="requestedQuantity" width="90" />
        <el-table-column label="下单量" align="center" prop="orderedQuantity" width="90" />
        <el-table-column label="到货量" align="center" prop="inboundQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="阻塞提示" align="center" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <span :class="bomBlockHintType(row)">{{ bomBlockHint(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="下一步动作" align="center" width="120">
          <template #default="{ row }">
            <el-tag :type="bomNextActionType(row)" effect="plain">{{ bomNextActionLabel(row) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="280">
          <template #default="{ row }">
            <el-button link :type="bomNextActionType(row)" icon="Position" @click="handleBomNextAction(row)">{{ bomNextActionLabel(row) }}</el-button>
            <el-button link type="primary" icon="View" @click="handleViewMoldDetail(row)">模具</el-button>
            <el-button link type="primary" icon="Van" @click="handleViewInboundAllocation(row)">入库</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-table v-else v-loading="loading" :data="filteredReportRows" border>
        <el-table-column label="BOM编号" align="center" prop="bomNo" min-width="140" />
        <el-table-column label="模具" align="center" prop="moldName" min-width="140" show-overflow-tooltip />
        <el-table-column label="零件" align="center" prop="partName" min-width="120" show-overflow-tooltip />
        <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" />
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="需求量" align="center" prop="requiredQuantity" width="90" />
        <el-table-column label="缺料量" align="center" prop="pendingPurchaseQuantity" width="100" />
        <el-table-column label="请购量" align="center" prop="requestedQuantity" width="90" />
        <el-table-column label="下单量" align="center" prop="orderedQuantity" width="90" />
        <el-table-column label="到货量" align="center" prop="inboundQuantity" width="90" />
        <el-table-column label="采购状态" align="center" min-width="110">
          <template #default="{ row }">
            <el-tag :type="purchaseStatusTag(row.purchaseStatus)">{{ row.purchaseStatus || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="阻塞提示" align="center" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <span :class="bomBlockHintType(row)">{{ bomBlockHint(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="下一步动作" align="center" width="120">
          <template #default="{ row }">
            <el-tag :type="bomNextActionType(row)" effect="plain">{{ bomNextActionLabel(row) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="280">
          <template #default="{ row }">
            <el-button link :type="bomNextActionType(row)" icon="Position" @click="handleBomNextAction(row)">{{ bomNextActionLabel(row) }}</el-button>
            <el-button link type="primary" icon="View" @click="handleViewMoldDetail(row)">模具</el-button>
            <el-button link type="primary" icon="Van" @click="handleViewInboundAllocation(row)">入库</el-button>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-if="activeTab === 'detail'"
        v-show="total > 0"
        :total="total"
        v-model:page="queryParams.pageNum"
        v-model:limit="queryParams.pageSize"
        @pagination="getDetailList"
      />
    </el-card>

    <el-dialog :title="title" v-model="open" width="820px" append-to-body>
      <el-form ref="bomRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="BOM编号" prop="bomNo">
              <el-input v-model="form.bomNo" placeholder="请输入 BOM 编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具" prop="moldId">
              <el-select v-model="form.moldId" placeholder="请选择模具" style="width: 100%" filterable @change="handleMoldChange">
                <el-option v-for="item in moldOptions" :key="item.id" :label="item.moldName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联零件" prop="partId">
              <el-select v-model="form.partId" placeholder="请选择零件，可为空" clearable style="width: 100%" filterable>
                <el-option v-for="item in currentPartOptions" :key="item.id" :label="item.partName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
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
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料编号">
              <el-input v-model="form.materialNo" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料名称">
              <el-input v-model="form.materialName" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号">
              <el-input v-model="form.specification" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位">
              <el-input v-model="form.unit" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求数量" prop="quantity">
              <el-input-number v-model="form.quantity" :precision="3" :min="0.001" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存数量">
              <el-input-number v-model="form.stockQuantity" :precision="3" :min="0" style="width: 100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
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
  </div>
</template>

<script setup name="Bom">
import { computed, getCurrentInstance, reactive, ref, toRefs } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  addBom,
  delBom,
  getBom,
  getBomMaterialSummaryReport,
  getBomMoldSummaryReport,
  getBomPendingPurchaseReport,
  getBomPurchaseProgressReport,
  listBom,
  updateBom
} from '@/api/system/bom'
import { addPurchaseRequest, addPurchaseRequestDetail } from '@/api/purchase/request'
import { listMold } from '@/api/system/mold'
import { listPart } from '@/api/system/part'
import { listMaterial } from '@/api/master/material'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()

const showSearch = ref(true)
const loading = ref(false)
const open = ref(false)
const title = ref('')
const activeTab = ref('pendingPurchase')
const spotlightMode = ref('all')
const queryRef = ref()
const bomRef = ref()
const ids = ref([])
const single = ref(true)
const multiple = ref(true)
const total = ref(0)

const detailRows = ref([])
const reportRows = ref([])
const moldOptions = ref([])
const allPartOptions = ref([])
const currentPartOptions = ref([])
const materialOptions = ref([])

const purchaseStatusOptions = ['待采购', '已请购', '已下单', '部分到货', '已满足', '库存充足']

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    materialNo: undefined,
    materialName: undefined,
    purchaseStatus: undefined,
    shortageScope: 'all',
    purchaseClosedScope: 'all',
    expectedDateRange: []
  },
  rules: {
    bomNo: [{ required: true, message: 'BOM 编号不能为空', trigger: 'blur' }],
    moldId: [{ required: true, message: '请选择模具', trigger: 'change' }],
    materialId: [{ required: true, message: '请选择物料', trigger: 'change' }],
    quantity: [{ required: true, message: '需求数量不能为空', trigger: 'blur' }]
  }
})

const { form, queryParams, rules } = toRefs(data)

const baseFilteredDetailRows = computed(() => filterBomRows(detailRows.value, { ignoreSpotlight: true }))
const baseFilteredReportRows = computed(() => filterBomRows(reportRows.value, { ignoreSpotlight: true }))
const filteredDetailRows = computed(() => filterBomRows(detailRows.value))
const filteredReportRows = computed(() => filterBomRows(reportRows.value))
const baseCurrentViewRows = computed(() => (activeTab.value === 'detail' ? baseFilteredDetailRows.value : baseFilteredReportRows.value))
const currentViewRows = computed(() => (activeTab.value === 'detail' ? filteredDetailRows.value : filteredReportRows.value))
const activeTabLabel = computed(() => ({
  pendingPurchase: '待采购视图',
  purchaseProgress: '采购进度视图',
  detail: 'BOM明细视图',
  moldSummary: '按模具汇总',
  materialSummary: '按物料汇总'
}[activeTab.value] || '业务视图'))
const spotlightModeLabel = computed(() => ({
  all: '全部焦点',
  createPurchase: '待生成请购',
  purchaseTracking: '采购跟踪中',
  allocationPending: '到货待分配',
  arrivalRisk: '到货风险'
}[spotlightMode.value] || '全部焦点'))

const summaryCards = computed(() => {
  const rows = currentViewRows.value
  const totalItems = rows.length
  const shortageItems = rows.filter(item => Number(item.shortageQuantity || item.pendingPurchaseQuantity || 0) > 0).length
  const totalShortage = rows.reduce((sum, item) => sum + Number(item.shortageQuantity || item.pendingPurchaseQuantity || 0), 0)
  const purchasedItems = rows.filter(item => ['已请购', '已下单', '部分到货', '已满足'].includes(item.purchaseStatus)).length
  return [
    {
      label: '当前条目数',
      value: totalItems,
      type: '',
      active: queryParams.value.shortageScope === 'all' && queryParams.value.purchaseClosedScope === 'all',
      onClick: () => applyQuickFilter({ shortageScope: 'all', purchaseClosedScope: 'all' })
    },
    {
      label: '缺料条目数',
      value: shortageItems,
      type: 'danger',
      active: queryParams.value.shortageScope === 'shortage',
      onClick: () => applyQuickFilter({ shortageScope: 'shortage' })
    },
    {
      label: '已进入采购闭环',
      value: purchasedItems,
      type: 'primary',
      active: queryParams.value.purchaseClosedScope === 'closed',
      onClick: () => applyQuickFilter({ purchaseClosedScope: 'closed' })
    },
    {
      label: '总缺料数量',
      value: totalShortage.toFixed(3),
      type: 'danger',
      active: activeTab.value === 'pendingPurchase',
      onClick: () => applyBusinessFocus('pendingPurchase')
    }
  ]
})

const operationCards = computed(() => {
  const rows = baseCurrentViewRows.value
  return [
    {
      key: 'createPurchase',
      label: '待生成请购',
      count: rows.filter(item => isCreatePurchaseRow(item)).length,
      description: '缺料但尚未进入采购闭环，适合直接发起请购。',
      tone: 'ops-card--danger',
      tab: 'pendingPurchase',
      patch: { shortageScope: 'shortage', purchaseClosedScope: 'open' }
    },
    {
      key: 'purchaseTracking',
      label: '采购跟踪中',
      count: rows.filter(item => hasPurchaseProgress(item) && Number(normalizeActionRow(item).shortageQuantity) > 0).length,
      description: '已请购、已下单或部分到货，优先确认后续推进。',
      tone: 'ops-card--warning',
      tab: 'purchaseProgress',
      patch: { purchaseClosedScope: 'open' }
    },
    {
      key: 'allocationPending',
      label: '到货待分配',
      count: rows.filter(item => isAllocationPendingRow(item)).length,
      description: '已经到货但尚未完成入库分配，会造成账实断层。',
      tone: 'ops-card--primary',
      tab: 'purchaseProgress',
      patch: { purchaseClosedScope: 'open' }
    },
    {
      key: 'arrivalRisk',
      label: '到货风险',
      count: rows.filter(item => isArrivalRiskRow(item)).length,
      description: '预计到货已逾期或逼近，适合先集中核查供应进度。',
      tone: 'ops-card--info',
      tab: 'purchaseProgress',
      patch: { purchaseClosedScope: 'open' }
    }
  ]
})

const blockerRows = computed(() => {
  return baseCurrentViewRows.value
    .map(item => buildBlockerItem(item))
    .filter(item => item.blockerLevel > 0)
    .sort((left, right) => {
      if (right.blockerLevel !== left.blockerLevel) {
        return right.blockerLevel - left.blockerLevel
      }
      if (right.shortageQuantity !== left.shortageQuantity) {
        return right.shortageQuantity - left.shortageQuantity
      }
      return String(left.materialNo || '').localeCompare(String(right.materialNo || ''))
    })
    .slice(0, 5)
})

const bomFocusText = computed(() => {
  const shortageScope = queryParams.value.shortageScope
  const purchaseClosedScope = queryParams.value.purchaseClosedScope
  const expectedDateRange = Array.isArray(queryParams.value.expectedDateRange) ? queryParams.value.expectedDateRange : []
  if (spotlightMode.value !== 'all') {
    return `当前按“${spotlightModeLabel.value}”聚焦，共 ${currentViewRows.value.length} 条，优先处理最接近业务动作的阻塞项。`
  }
  if (activeTab.value === 'pendingPurchase') {
    return `当前聚焦待采购视图，共 ${filteredReportRows.value.length} 条，优先处理缺料且尚未进入采购闭环的物料。`
  }
  if (activeTab.value === 'purchaseProgress') {
    return `当前聚焦采购进度视图，共 ${filteredReportRows.value.length} 条，优先看逾期未到货和已到货未分配物料。`
  }
  if (shortageScope === 'shortage') {
    return `当前只看缺料条目，共 ${currentViewRows.value.length} 条。`
  }
  if (purchaseClosedScope === 'open') {
    return `当前只看未闭环条目，共 ${currentViewRows.value.length} 条。`
  }
  if (purchaseClosedScope === 'closed') {
    return `当前只看已进入采购闭环条目，共 ${currentViewRows.value.length} 条。`
  }
  if (expectedDateRange.length === 2) {
    return `当前按预计到货时间 ${expectedDateRange[0]} 至 ${expectedDateRange[1]} 过滤，共 ${currentViewRows.value.length} 条。`
  }
  return `当前视图共 ${currentViewRows.value.length} 条，建议先处理“待采购”和“采购进度”中的阻塞项。`
})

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

function formatDateText(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function generatePurchaseRequestNo(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  const milliseconds = String(date.getMilliseconds()).padStart(3, '0')
  return `PR${year}${month}${day}${hours}${minutes}${seconds}${milliseconds}`
}

function normalizeActionRow(row = {}) {
  return {
    bomId: firstDefined(row.id, row.bomId),
    bomNo: firstDefined(row.bomNo, row.bom_no),
    moldId: firstDefined(row.moldId, row.mold_id),
    moldNo: firstDefined(row.moldNo, row.mold_no),
    moldName: firstDefined(row.moldName, row.mold_name),
    partId: firstDefined(row.partId, row.part_id),
    partName: firstDefined(row.partName, row.part_name),
    materialId: firstDefined(row.materialId, row.material_id),
    materialNo: firstDefined(row.materialNo, row.material_no),
    materialName: firstDefined(row.materialName, row.material_name),
    specification: firstDefined(row.specification),
    unit: firstDefined(row.unit),
    shortageQuantity: Number(firstDefined(row.pendingPurchaseQuantity, row.shortageQuantity, row.shortage_quantity, 0) || 0),
    requestedQuantity: Number(firstDefined(row.requestedQuantity, row.requested_quantity, 0) || 0),
    orderedQuantity: Number(firstDefined(row.orderedQuantity, row.ordered_quantity, 0) || 0),
    inboundQuantity: Number(firstDefined(row.inboundQuantity, row.inbound_quantity, 0) || 0),
    allocatedQuantity: Number(firstDefined(row.allocatedQuantity, row.allocated_quantity, 0) || 0),
    isPurchased: Number(firstDefined(row.isPurchased, row.is_purchased, 0) || 0),
    expectedDate: firstDefined(row.expectedDate, row.expected_date),
    purchaseStatus: firstDefined(row.purchaseStatus),
  }
}

function newForm() {
  return {
    id: undefined,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    materialId: undefined,
    materialNo: undefined,
    materialName: undefined,
    specification: undefined,
    quantity: 1,
    unit: undefined,
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    remark: undefined
  }
}

function rowsOf(response) {
  return Array.isArray(response?.rows) ? response.rows : []
}

function firstDefined(...values) {
  return values.find((value) => value !== undefined && value !== null && value !== '')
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

function dateOnlyTimestamp(value) {
  if (!value) {
    return null
  }
  const normalized = String(value).slice(0, 10)
  const timestamp = new Date(`${normalized}T00:00:00`).getTime()
  return Number.isNaN(timestamp) ? null : timestamp
}

function expectedDateDiffDays(value) {
  const expectedTimestamp = dateOnlyTimestamp(value)
  if (!expectedTimestamp) {
    return null
  }
  const todayTimestamp = dateOnlyTimestamp(formatDateText())
  return Math.round((expectedTimestamp - todayTimestamp) / 86400000)
}

function isClosedPurchaseStatus(status) {
  return ['已请购', '已下单', '部分到货', '已满足', '库存充足'].includes(status)
}

function hasPurchaseProgress(row) {
  const normalized = normalizeActionRow(row)
  return (
    ['已请购', '已下单', '部分到货', '已满足'].includes(normalized.purchaseStatus) ||
    normalized.requestedQuantity > 0 ||
    normalized.orderedQuantity > 0 ||
    normalized.inboundQuantity > 0
  )
}

function isCreatePurchaseRow(row) {
  const normalized = normalizeActionRow(row)
  return normalized.shortageQuantity > 0 && !hasPurchaseProgress(normalized)
}

function isAllocationPendingRow(row) {
  const normalized = normalizeActionRow(row)
  return normalized.inboundQuantity > 0 && normalized.allocatedQuantity <= 0
}

function isArrivalRiskRow(row) {
  const normalized = normalizeActionRow(row)
  const diffDays = expectedDateDiffDays(normalized.expectedDate)
  return normalized.shortageQuantity > 0 && diffDays !== null && diffDays <= 3
}

function matchesSpotlightMode(row) {
  const normalized = normalizeActionRow(row)
  switch (spotlightMode.value) {
    case 'createPurchase':
      return isCreatePurchaseRow(normalized)
    case 'purchaseTracking':
      return hasPurchaseProgress(normalized) && normalized.shortageQuantity > 0
    case 'allocationPending':
      return isAllocationPendingRow(normalized)
    case 'arrivalRisk':
      return isArrivalRiskRow(normalized)
    default:
      return true
  }
}

function filterBomRows(rows = [], options = {}) {
  return rows.filter((row) => {
    const normalized = normalizeActionRow(row)
    const hasShortage = normalized.shortageQuantity > 0
    const isClosed = isClosedPurchaseStatus(normalized.purchaseStatus)
    const expectedDateRange = Array.isArray(queryParams.value.expectedDateRange) ? queryParams.value.expectedDateRange : []
    const expectedDate = normalized.expectedDate ? String(normalized.expectedDate).slice(0, 10) : ''

    if (queryParams.value.shortageScope === 'shortage' && !hasShortage) {
      return false
    }
    if (queryParams.value.shortageScope === 'satisfied' && hasShortage) {
      return false
    }
    if (queryParams.value.purchaseClosedScope === 'open' && isClosed) {
      return false
    }
    if (queryParams.value.purchaseClosedScope === 'closed' && !isClosed) {
      return false
    }
    if (expectedDateRange.length === 2) {
      const [startDate, endDate] = expectedDateRange
      if (!expectedDate || expectedDate < startDate || expectedDate > endDate) {
        return false
      }
    }
    if (!options.ignoreSpotlight && !matchesSpotlightMode(normalized)) {
      return false
    }
    return true
  })
}

function buildBlockerItem(row) {
  const normalized = normalizeActionRow(row)
  const diffDays = expectedDateDiffDays(normalized.expectedDate)
  let blockerLevel = 0
  let riskLabel = '一般'
  let riskType = 'info'
  if (isAllocationPendingRow(normalized)) {
    blockerLevel = 4
    riskLabel = '待分配'
    riskType = 'primary'
  } else if (diffDays !== null && diffDays < 0 && normalized.shortageQuantity > 0) {
    blockerLevel = 3
    riskLabel = '已逾期'
    riskType = 'danger'
  } else if (isCreatePurchaseRow(normalized)) {
    blockerLevel = 3
    riskLabel = '待请购'
    riskType = 'danger'
  } else if (isArrivalRiskRow(normalized)) {
    blockerLevel = 2
    riskLabel = diffDays === 0 ? '今日到货' : `${diffDays}天内到货`
    riskType = 'warning'
  } else if (hasPurchaseProgress(normalized) && normalized.shortageQuantity > 0) {
    blockerLevel = 1
    riskLabel = '跟踪中'
    riskType = 'warning'
  }
  return {
    ...row,
    ...normalized,
    blockerKey: `${normalized.bomId || normalized.bomNo || normalized.materialNo || 'row'}-${normalized.materialNo || ''}`,
    blockerLevel,
    blockerHint: bomBlockHint(normalized),
    riskLabel,
    riskType,
  }
}

async function getMoldOptions() {
  const response = await listMold({ pageNum: 1, pageSize: 1000 })
  moldOptions.value = rowsOf(response)
}

async function getPartOptions() {
  const response = await listPart({ pageNum: 1, pageSize: 5000 })
  allPartOptions.value = rowsOf(response)
}

async function getMaterialOptions() {
  const response = await listMaterial({ pageNum: 1, pageSize: 2000 })
  materialOptions.value = rowsOf(response)
}

async function getDetailList() {
  loading.value = true
  try {
    const response = await listBom(queryParams.value)
    detailRows.value = rowsOf(response)
    total.value = Number(response?.total || 0)
  } finally {
    loading.value = false
  }
}

async function getReportList() {
  loading.value = true
  try {
    const reportQuery = {
      bomNo: queryParams.value.bomNo,
      moldId: queryParams.value.moldId,
      materialNo: queryParams.value.materialNo,
      materialName: queryParams.value.materialName,
      purchaseStatus: queryParams.value.purchaseStatus
    }
    const requestMap = {
      moldSummary: getBomMoldSummaryReport,
      materialSummary: getBomMaterialSummaryReport,
      purchaseProgress: getBomPurchaseProgressReport,
      pendingPurchase: getBomPendingPurchaseReport
    }
    const response = await requestMap[activeTab.value](reportQuery)
    reportRows.value = dataOf(response)
  } finally {
    loading.value = false
  }
}

async function loadActiveTab() {
  if (activeTab.value === 'detail') {
    await getDetailList()
    return
  }
  await getReportList()
}

function applyQuickFilter(patch = {}) {
  queryParams.value = {
    ...queryParams.value,
    ...patch,
    pageNum: 1
  }
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id)
  single.value = selection.length !== 1
  multiple.value = !selection.length
}

function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => item.id === materialId)
  if (!selected) {
    return
  }
  form.value.materialId = selected.id
  form.value.materialNo = selected.materialNo
  form.value.materialName = selected.materialName
  form.value.specification = selected.specification
  form.value.unit = selected.unit
  form.value.stockQuantity = selected.stockQuantity || 0
}

function handleMoldChange(moldId) {
  currentPartOptions.value = moldId ? allPartOptions.value.filter(item => item.moldId === moldId) : []
  if (form.value.partId && !currentPartOptions.value.find(item => item.id === form.value.partId)) {
    form.value.partId = undefined
  }
}

function reset() {
  form.value = newForm()
  currentPartOptions.value = []
  proxy?.resetForm('bomRef')
}

function generateBomNo() {
  const sourceRows = detailRows.value
  let maxNo = 0
  sourceRows.forEach(item => {
    if (item.bomNo && item.bomNo.startsWith('BOM')) {
      const value = Number.parseInt(item.bomNo.slice(3), 10)
      if (!Number.isNaN(value)) {
        maxNo = Math.max(maxNo, value)
      }
    }
  })
  form.value.bomNo = `BOM${String(maxNo + 1).padStart(3, '0')}`
}

async function handleAdd() {
  reset()
  generateBomNo()
  open.value = true
  title.value = '新增 BOM'
}

async function handleUpdate(row) {
  const bomId = row?.id || ids.value[0]
  if (!bomId) {
    return
  }
  reset()
  const response = await getBom(bomId)
  form.value = { ...newForm(), ...detailOf(response) }
  handleMoldChange(form.value.moldId)
  open.value = true
  title.value = '修改 BOM'
}

async function submitForm() {
  await bomRef.value?.validate()
  if (form.value.id) {
    await updateBom(form.value)
    ElMessage.success('修改成功')
  } else {
    await addBom(form.value)
    ElMessage.success('新增成功')
  }
  open.value = false
  await loadActiveTab()
}

function cancel() {
  open.value = false
  reset()
}

function handleQuery() {
  queryParams.value.pageNum = 1
  loadActiveTab()
}

function resetQuery() {
  proxy.resetForm('queryRef')
  queryParams.value.shortageScope = 'all'
  queryParams.value.purchaseClosedScope = 'all'
  queryParams.value.expectedDateRange = []
  spotlightMode.value = 'all'
  handleQuery()
}

function handleTabChange() {
  ids.value = []
  single.value = true
  multiple.value = true
  loadActiveTab()
}

function applyBusinessFocus(tab) {
  activeTab.value = tab
  spotlightMode.value = 'all'
  queryParams.value.pageNum = 1
  if (tab === 'pendingPurchase') {
    queryParams.value.shortageScope = 'shortage'
    queryParams.value.purchaseClosedScope = 'open'
  }
  if (tab === 'purchaseProgress') {
    queryParams.value.purchaseClosedScope = 'open'
  }
  loadActiveTab()
}

function applySpotlightMode(mode, tab = activeTab.value, patch = {}) {
  activeTab.value = tab
  spotlightMode.value = mode
  queryParams.value = {
    ...queryParams.value,
    ...patch,
    pageNum: 1
  }
  loadActiveTab()
}

function applyExpectedDatePreset(days) {
  const startDate = formatDateText()
  const endDate = formatDateText(new Date(Date.now() + days * 86400000))
  queryParams.value.expectedDateRange = [startDate, endDate]
  queryParams.value.pageNum = 1
  loadActiveTab()
}

function clearConsoleFocus() {
  spotlightMode.value = 'all'
  queryParams.value.shortageScope = 'all'
  queryParams.value.purchaseClosedScope = 'all'
  queryParams.value.expectedDateRange = []
  queryParams.value.pageNum = 1
  loadActiveTab()
}

function focusBusinessView(tab, row = {}) {
  const normalized = normalizeActionRow(row)
  activeTab.value = tab
  queryParams.value.pageNum = 1
  queryParams.value.bomNo = normalized.bomNo || undefined
  queryParams.value.moldId = normalized.moldId ? Number(normalized.moldId) : undefined
  queryParams.value.materialNo = normalized.materialNo || undefined
  queryParams.value.materialName = normalized.materialName || undefined
  loadActiveTab()
}

function handleViewMoldDetail(row) {
  const normalized = normalizeActionRow(row)
  const { moldId } = normalized
  if (!moldId) {
    ElMessage.warning('当前条目缺少模具信息')
    return
  }
  router.push({
    path: `/system/mold-detail/index/${moldId}`,
    query: {
      activeTab: 'bom',
      bomViewMode: activeTab.value === 'purchaseProgress' ? 'purchase' : 'detail',
      materialNo: normalized.materialNo || undefined,
      t: String(Date.now())
    }
  })
}

function handleViewInboundAllocation(row) {
  const normalized = normalizeActionRow(row)
  router.push({
    path: '/warehouse/inboundAllocation',
    query: {
      moldNo: normalized.moldNo || undefined,
      materialNo: normalized.materialNo || undefined,
      t: String(Date.now())
    }
  })
}

function handleViewPurchaseProgress(row) {
  focusBusinessView('purchaseProgress', row)
}

function handleBlockerDrillDown(row) {
  spotlightMode.value = 'all'
  focusBusinessView(isCreatePurchaseRow(row) ? 'pendingPurchase' : 'purchaseProgress', row)
}

function bomBlockHint(row) {
  const normalized = normalizeActionRow(row)
  if (normalized.shortageQuantity <= 0) {
    return '当前物料已满足，可转入模具明细继续跟踪'
  }
  if (normalized.inboundQuantity > 0 && normalized.allocatedQuantity <= 0) {
    return '已到货但尚未完成入库分配'
  }
  if (['已请购', '已下单', '部分到货'].includes(normalized.purchaseStatus)) {
    return `当前仍有 ${normalized.shortageQuantity} 数量待到货或待分配`
  }
  return `当前缺料 ${normalized.shortageQuantity}，尚未进入采购闭环`
}

function bomBlockHintType(row) {
  const normalized = normalizeActionRow(row)
  if (normalized.shortageQuantity <= 0) {
    return 'text-success'
  }
  if (normalized.inboundQuantity > 0 && normalized.allocatedQuantity <= 0) {
    return 'text-primary'
  }
  return 'text-danger'
}

function bomNextActionLabel(row) {
  const normalized = normalizeActionRow(row)
  if (normalized.shortageQuantity <= 0) {
    return '去模具详情'
  }
  if (normalized.inboundQuantity > 0 && normalized.allocatedQuantity <= 0) {
    return '看入库分配'
  }
  if (['已请购', '已下单', '部分到货'].includes(normalized.purchaseStatus) || normalized.requestedQuantity > 0 || normalized.orderedQuantity > 0) {
    return '看采购进度'
  }
  return '去生成请购'
}

function bomNextActionType(row) {
  const normalized = normalizeActionRow(row)
  if (normalized.shortageQuantity <= 0) {
    return 'success'
  }
  if (normalized.inboundQuantity > 0 && normalized.allocatedQuantity <= 0) {
    return 'primary'
  }
  if (['已请购', '已下单', '部分到货'].includes(normalized.purchaseStatus) || normalized.requestedQuantity > 0 || normalized.orderedQuantity > 0) {
    return 'warning'
  }
  return 'danger'
}

function handleBomNextAction(row) {
  const normalized = normalizeActionRow(row)
  if (normalized.shortageQuantity <= 0) {
    handleViewMoldDetail(row)
    return
  }
  if (normalized.inboundQuantity > 0 && normalized.allocatedQuantity <= 0) {
    handleViewInboundAllocation(row)
    return
  }
  if (['已请购', '已下单', '部分到货'].includes(normalized.purchaseStatus) || normalized.requestedQuantity > 0 || normalized.orderedQuantity > 0) {
    handleViewPurchaseProgress(row)
    return
  }
  handleCreatePurchaseRequest(row)
}

async function handleCreatePurchaseRequest(row) {
  const normalized = normalizeActionRow(row)
  if (!normalized.bomId || !normalized.materialId) {
    ElMessage.warning('当前条目缺少 BOM 或物料信息，无法生成请购')
    return
  }
  if (normalized.shortageQuantity <= 0) {
    ElMessage.info('当前条目无缺料，无需生成请购')
    return
  }
  if (
    normalized.isPurchased === 1 ||
    ['已请购', '已下单', '部分到货', '已满足'].includes(normalized.purchaseStatus) ||
    normalized.requestedQuantity > 0 ||
    normalized.orderedQuantity > 0 ||
    normalized.inboundQuantity > 0
  ) {
    ElMessage.info('当前条目已进入采购闭环，请到采购进度中继续跟踪')
    handleViewPurchaseProgress(row)
    return
  }

  const requestPayload = {
    requestNo: generatePurchaseRequestNo(),
    requestType: 1,
    title: `${normalized.moldNo || normalized.moldName || normalized.materialName || normalized.bomNo || 'BOM'}采购申请`,
    expectedDate: formatDateText(),
    remark: `由 BOM ${normalized.bomNo || '-'} 自动生成，物料：${normalized.materialName || normalized.materialNo || '-'}`
  }

  try {
    const requestResponse = await addPurchaseRequest(requestPayload)
    const requestId = requestResponse?.data?.id
    if (!requestId) {
      throw new Error('采购申请创建失败')
    }

    await addPurchaseRequestDetail({
      requestId,
      bomId: normalized.bomId,
      materialId: normalized.materialId,
      materialNo: normalized.materialNo,
      materialName: normalized.materialName,
      specification: normalized.specification,
      unit: normalized.unit,
      quantity: normalized.shortageQuantity,
      moldId: normalized.moldId,
      moldNo: normalized.moldNo,
      partId: normalized.partId,
      partName: normalized.partName
    })

    await loadActiveTab()

    try {
      await ElMessageBox.confirm('采购申请生成成功，是否立即打开申请单？', '系统提示', {
        confirmButtonText: '立即打开',
        cancelButtonText: '稍后查看',
        type: 'success',
        distinguishCancelAndClose: true,
        closeOnClickModal: false,
        closeOnPressEscape: false
      })
      await router.push({
        path: '/purchase/request',
        query: {
          requestId: String(requestId),
          autoOpen: '1',
          t: String(Date.now())
        }
      })
    } catch (confirmError) {
      if (confirmError !== 'cancel' && confirmError !== 'close') {
        throw confirmError
      }
      ElMessage.success('采购申请生成成功')
    }
  } catch (error) {
    console.error('生成采购申请失败:', error)
    ElMessage.error('生成采购申请失败，请重试')
  }
}

function handleDelete(row) {
  const bomIds = row?.id || ids.value.join(',')
  if (!bomIds) {
    return
  }
  ElMessageBox.confirm(`是否确认删除 BOM 记录“${bomIds}”？`, '系统提示', { type: 'warning' })
    .then(() => delBom(bomIds))
    .then(async () => {
      ElMessage.success('删除成功')
      await loadActiveTab()
    })
    .catch(() => {})
}

function applyRouteQuery() {
  const moldId = route.query?.moldId
  const partId = route.query?.partId
  const activeTabQuery = route.query?.activeTab
  const purchaseStatus = route.query?.purchaseStatus
  const materialNo = route.query?.materialNo
  const shortageScope = route.query?.shortageScope
  const purchaseClosedScope = route.query?.purchaseClosedScope
  const expectedDateFrom = route.query?.expectedDateFrom
  const expectedDateTo = route.query?.expectedDateTo
  const spotlightModeQuery = route.query?.spotlightMode

  if (moldId !== undefined && moldId !== null && moldId !== '') {
    queryParams.value.moldId = Number(moldId)
  }
  if (partId !== undefined && partId !== null && partId !== '') {
    queryParams.value.partId = Number(partId)
  }
  if (typeof materialNo === 'string' && materialNo) {
    queryParams.value.materialNo = materialNo
  }
  if (typeof purchaseStatus === 'string' && purchaseStatus) {
    queryParams.value.purchaseStatus = purchaseStatus
  }
  if (['all', 'shortage', 'satisfied'].includes(shortageScope)) {
    queryParams.value.shortageScope = shortageScope
  }
  if (['all', 'open', 'closed'].includes(purchaseClosedScope)) {
    queryParams.value.purchaseClosedScope = purchaseClosedScope
  }
  if (typeof expectedDateFrom === 'string' && typeof expectedDateTo === 'string' && expectedDateFrom && expectedDateTo) {
    queryParams.value.expectedDateRange = [expectedDateFrom, expectedDateTo]
  }
  if (['all', 'createPurchase', 'purchaseTracking', 'allocationPending', 'arrivalRisk'].includes(spotlightModeQuery)) {
    spotlightMode.value = spotlightModeQuery
  }
  if (
    typeof activeTabQuery === 'string' &&
    ['detail', 'moldSummary', 'materialSummary', 'purchaseProgress', 'pendingPurchase'].includes(activeTabQuery)
  ) {
    activeTab.value = activeTabQuery
  }
}

async function init() {
  form.value = newForm()
  applyRouteQuery()
  await Promise.all([getMoldOptions(), getPartOptions(), getMaterialOptions()])
  await loadActiveTab()
}

init()
</script>

<style scoped>
.query-form {
  margin-bottom: 12px;
}

.guide-card {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
}

.guide-card__content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.guide-card__title {
  font-size: 16px;
  font-weight: 600;
  color: #1f2d3d;
}

.guide-card__desc {
  margin-top: 4px;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

.guide-card__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.guide-card__focus {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary-dark-2);
  font-size: 13px;
  line-height: 1.6;
}

.summary-row {
  margin-bottom: 16px;
}

.bom-console {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(360px, 0.85fr);
  gap: 16px;
  margin-bottom: 16px;
}

.bom-console__panel {
  border-radius: 18px;
  border: 1px solid rgba(18, 52, 88, 0.08);
  background:
    radial-gradient(circle at top right, rgba(34, 113, 255, 0.08), transparent 28%),
    linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
}

.bom-console__panel--blockers {
  background:
    radial-gradient(circle at top right, rgba(245, 108, 108, 0.08), transparent 28%),
    linear-gradient(180deg, #ffffff 0%, #fffaf8 100%);
}

.bom-console__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.bom-console__title {
  color: #0f172a;
  font-size: 15px;
  font-weight: 700;
}

.bom-console__subtitle {
  margin-top: 4px;
  color: #667085;
  font-size: 12px;
  line-height: 1.6;
}

.bom-console__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.ops-card {
  padding: 16px;
  border: 1px solid #e5edf7;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.92);
  text-align: left;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.ops-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 28px rgba(28, 81, 154, 0.1);
}

.ops-card.active {
  border-color: rgba(22, 119, 255, 0.42);
  box-shadow: 0 0 0 2px rgba(22, 119, 255, 0.08);
}

.ops-card__label {
  color: #475467;
  font-size: 13px;
  font-weight: 600;
}

.ops-card__value {
  margin-top: 10px;
  color: #0f172a;
  font-size: 30px;
  font-weight: 700;
}

.ops-card__desc {
  margin-top: 8px;
  color: #667085;
  font-size: 12px;
  line-height: 1.6;
}

.ops-card--danger {
  background: linear-gradient(180deg, #fff8f7 0%, #ffffff 100%);
}

.ops-card--warning {
  background: linear-gradient(180deg, #fffaf0 0%, #ffffff 100%);
}

.ops-card--primary {
  background: linear-gradient(180deg, #f5f9ff 0%, #ffffff 100%);
}

.ops-card--info {
  background: linear-gradient(180deg, #f5fbfb 0%, #ffffff 100%);
}

.bom-console__toolbar {
  display: grid;
  gap: 10px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px dashed #d9e2ef;
}

.bom-console__toolbar-label {
  color: #475467;
  font-size: 12px;
  font-weight: 700;
}

.bom-console__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.bom-console__toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.blocker-list {
  display: grid;
  gap: 12px;
}

.blocker-item {
  padding: 14px 16px;
  border: 1px solid #f1d6d2;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 10px 24px rgba(111, 33, 18, 0.04);
}

.blocker-item__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.blocker-item__title {
  color: #101828;
  font-size: 14px;
  font-weight: 700;
  line-height: 1.5;
}

.blocker-item__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 6px;
  color: #667085;
  font-size: 12px;
}

.blocker-item__hint {
  margin-top: 10px;
  color: #7a271a;
  font-size: 12px;
  line-height: 1.7;
}

.blocker-item__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
}

.blocker-item__stats {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  color: #475467;
  font-size: 12px;
}

.blocker-item__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.summary-card {
  border-radius: 12px;
}

.summary-card.clickable {
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.summary-card.clickable:hover {
  transform: translateY(-2px);
}

.summary-card.active {
  border-color: var(--el-color-primary);
  box-shadow: 0 10px 24px rgba(64, 158, 255, 0.12);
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

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.text-danger {
  color: #f56c6c;
  font-weight: 600;
}

.text-primary {
  color: #409eff;
  font-weight: 600;
}

.text-success {
  color: #67c23a;
  font-weight: 600;
}

@media (max-width: 1200px) {
  .bom-console {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .bom-console__grid {
    grid-template-columns: 1fr;
  }

  .bom-console__header,
  .blocker-item__head,
  .blocker-item__foot {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
