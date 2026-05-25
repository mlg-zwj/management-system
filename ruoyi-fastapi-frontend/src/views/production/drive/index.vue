<template>
  <div class="drive-page">
    <aside class="drive-tree">
      <div class="panel-title">
        <span>追溯结构</span>
        <strong>{{ driveTreeSummary }}</strong>
      </div>
      <div ref="treeScrollRef" class="tree-scroll" @scroll="handleTreeScroll">
        <div v-if="loadingTree" class="empty-state">正在加载级联树...</div>
        <div v-else-if="!treeNodes.length" class="empty-state">暂无合同级联数据</div>
        <div v-else class="tree-list">
          <DriveTreeNode
            v-for="node in treeNodes"
            :key="node.key"
            :node="node"
            :active-key="activeNodeKey"
            :expanded-keys="expandedTreeKeys"
            @toggle="handleTreeToggle"
            @select="handleNodeSelect"
          />
        </div>
      </div>
    </aside>

    <section class="drive-main">
      <section class="drive-head">
        <div class="drive-head-main">
          <div class="eyebrow">{{ nodeTypeText || '生产驾驶模式' }}</div>
          <div :class="['drive-title-row', { 'is-contract': isContractDetail }]">
            <h1>{{ headTitle }}</h1>
            <div v-if="isContractDetail" :class="['contract-date-tag', contractDeliveryDateTone]">{{ contractDeliveryDateText }}</div>
          </div>
          <div v-if="isPartDetail" class="part-head-route" :title="partDisplayProcessName || '未绑定工艺路线'">
            <span>工艺路线：</span>
            <strong>{{ partDisplayProcessName || '未绑定工艺路线' }}</strong>
          </div>
          <p :class="{ 'is-part-summary': isPartDetail }" :title="headSummaryText">{{ headSummaryText }}</p>
        </div>
        <div class="drive-head-side">
          <div v-if="headMetricItems.length" class="head-insights">
            <article
              v-for="item in headMetricItems"
              :key="item.key"
              :class="[
                'head-insight',
                item.tone,
                item.action ? 'is-clickable' : ''
              ]"
              @click="item.action ? item.action() : undefined"
            >
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
              <div v-if="item.subItems?.length" class="head-insight-subitems">
                <span v-for="subItem in item.subItems" :key="subItem.label">{{ subItem.label }} {{ subItem.value }}</span>
              </div>
            </article>
          </div>
          <div class="head-actions">
            <button v-if="isContractDetail && contractDetailAvailable" type="button" @click="goContractDetail">合同详情</button>
            <button v-if="isProjectDetail && projectDetailAvailable" type="button" @click="goProjectDetail">项目详情</button>
            <button v-if="isPartDetail && partDetailAvailable" type="button" @click="goPartDetail">零件详情</button>
            <button type="button" @click="reload">刷新</button>
            <button type="button" @click="goVisualScreen">返回看板</button>
          </div>
        </div>
      </section>

      <main :class="['drive-detail', { 'is-loading-detail': loadingDetail }]">
        <div v-if="!isPartDetail && !isMoldDetail && !isContractDetail && !isProjectDetail" class="drive-detail-head">
          <span>节点详情</span>
          <strong>当前：{{ nodeTypeText }}</strong>
        </div>
        <div v-if="loadingDetail" class="detail-loading">正在加载节点详情...</div>
        <template v-if="isContractDetail">
          <section class="contract-overview-panel">
            <div class="panel-title">
              <span>项目状态概览</span>
              <strong>{{ contractStageItems.length }} 类</strong>
            </div>
          <section class="contract-overview-strip">
            <div v-for="item in contractStageItems" :key="item.key" :class="['contract-stage-card', `is-${item.tone}`]">
              <span>{{ item.label }}</span>
              <strong>{{ item.count }}</strong>
              <em>{{ item.desc }}</em>
            </div>
          </section>
          </section>

          <section class="contract-risk-strip">
            <div class="panel-title">
              <span>项目风险汇总</span>
              <strong>{{ riskTotal }} 项</strong>
            </div>
            <div v-if="!riskSummaryItems.length" class="empty-state">当前合同暂无风险汇总数据</div>
            <div v-else class="contract-risk-chip-grid">
              <div v-for="item in riskSummaryItems" :key="item.riskType" class="contract-risk-chip">
                <span>{{ item.label }}</span>
                <strong>{{ item.count || 0 }}</strong>
                <div class="contract-risk-chip-track">
                  <i :style="{ width: `${riskPercent(item.count)}%` }"></i>
                </div>
              </div>
            </div>
          </section>

          <section class="contract-visual-panel">
            <div class="panel-title">
              <span>项目图表视图</span>
              <strong>{{ contractProjectItems.length }} 项</strong>
            </div>
          <section class="contract-visual-grid">
            <article class="contract-chart-panel">
              <div ref="contractStatusChartRef" class="contract-chart"></div>
            </article>
            <article class="contract-chart-panel">
              <div ref="contractProjectChartRef" class="contract-chart"></div>
            </article>
          </section>
          </section>

          <section class="contract-project-list-panel">
            <div class="panel-title">
              <span>项目清单</span>
              <strong>点击进入项目层</strong>
            </div>
            <div class="contract-project-compact-grid">
              <button
                v-for="item in contractProjectItems"
                :key="`table-${item.key}`"
                type="button"
                :class="['contract-project-compact-card', `is-${projectStatus(item)}`]"
                @click="handleContractProjectClick(item)"
              >
                <span class="contract-project-compact-main">
                  <strong>{{ item.label || item.no }}</strong>
                  <em>{{ item.name || '项目' }}</em>
                </span>
                <span class="contract-project-compact-status">{{ projectStatusText(item) }}</span>
                <span class="contract-project-compact-meta">
                  <em>{{ item.progress || 0 }}%</em>
                  <i>{{ item.workOrderCount || 0 }} 单</i>
                  <i :class="Number(item.abnormalCount || 0) > 0 ? 'red' : 'green'">
                    {{ Number(item.abnormalCount || 0) > 0 ? `${item.abnormalCount} 异常` : '可控' }}
                  </i>
                </span>
              </button>
              <div v-if="!contractProjectItems.length" class="empty-state">当前合同暂无项目数据</div>
            </div>
          </section>
        </template>

        <template v-else-if="isProjectDetail">
          <section class="project-hero-grid">
            <article class="project-node-flow-panel">
              <div class="panel-title">
                <span>项目节点流转</span>
                <strong>{{ projectNodeRows.length }} 个节点</strong>
              </div>
              <div v-if="projectViewLoading && !projectNodeRows.length" class="empty-state">正在加载项目节点...</div>
              <div v-else-if="!projectNodeRows.length" class="empty-state">当前项目暂未维护项目节点</div>
              <div v-else class="project-node-flow">
                <div
                  v-for="(item, index) in projectNodeRows"
                  :key="item.id || `${item.nodeName}-${index}`"
                  :class="['project-node-flow-item', `is-${projectNodeTone(item)}`]"
                >
                  <div class="project-node-flow-head">
                    <i>{{ index + 1 }}</i>
                    <strong>{{ item.nodeName || '未命名节点' }}</strong>
                    <em>{{ projectNodeStatusText(item) }}</em>
                  </div>
                  <div class="project-node-flow-meta">
                    <span>{{ item.nodeType || '--' }}</span>
                    <span>{{ dateText(item.planStartDate) || '--' }} / {{ dateText(item.planEndDate) || '--' }}</span>
                  </div>
                  <el-progress :percentage="Number(item.progress || 0)" :stroke-width="8" :show-text="false" />
                </div>
              </div>
            </article>
          </section>

          <section class="project-middle-grid">
            <article class="project-mold-panel">
              <div class="panel-title">
                <span>关联模具</span>
                <strong>{{ projectMoldItems.length }} 套</strong>
              </div>
              <div v-if="!projectMoldItems.length" class="empty-state">当前项目暂无模具级联数据</div>
              <div v-else class="project-mold-list">
                <button
                  v-for="item in projectMoldItems"
                  :key="`${item.type}-${item.id || item.no}`"
                  type="button"
                  class="project-mold-row"
                  @click="handleProjectMoldClick(item)"
                >
                  <div class="project-mold-main">
                    <strong>{{ item.label || item.no }}</strong>
                    <span>{{ item.name || '模具' }}</span>
                  </div>
                  <div class="project-mold-bar">
                    <i :class="`status-${projectStatus(item)}`" :style="{ width: `${item.progress || 0}%` }"></i>
                  </div>
                  <div class="project-mold-meta">
                    <em>{{ item.progress || 0 }}%</em>
                    <span>{{ item.workOrderCount || 0 }} 单</span>
                  </div>
                </button>
              </div>
            </article>
          </section>

          <section class="project-node-table-panel">
            <div class="panel-title">
              <span>关键节点明细</span>
              <strong>{{ projectNodeRows.length }} 条</strong>
            </div>
            <div v-if="projectViewLoading && !projectNodeRows.length" class="empty-state">正在加载节点明细...</div>
            <div v-else-if="!projectNodeRows.length" class="empty-state">当前项目暂未维护项目节点</div>
            <div v-else class="project-node-table-wrap">
              <table class="project-node-table">
                <thead>
                  <tr>
                    <th>节点名称</th>
                    <th>节点类型</th>
                    <th>责任部门</th>
                    <th>责任人</th>
                    <th>计划开始</th>
                    <th>计划完成</th>
                    <th>实际开始</th>
                    <th>实际完成</th>
                    <th>进度</th>
                    <th>状态</th>
                    <th>关注原因</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(item, index) in projectNodeRows" :key="item.id || `${item.nodeName}-${index}`">
                    <td>{{ item.nodeName || '--' }}</td>
                    <td>{{ item.nodeType || '--' }}</td>
                    <td>{{ projectNodeDeptText(item) }}</td>
                    <td>{{ projectNodeOwnerText(item) }}</td>
                    <td>{{ dateText(item.planStartDate) || '--' }}</td>
                    <td>{{ dateText(item.planEndDate) || '--' }}</td>
                    <td>{{ dateText(item.actualStartDate) || '--' }}</td>
                    <td>{{ dateText(item.actualEndDate) || '--' }}</td>
                    <td class="project-node-progress-cell">
                      <div class="project-node-progress-inline">
                        <el-progress :percentage="Number(item.progress || 0)" :stroke-width="8" :show-text="false" />
                        <span>{{ Number(item.progress || 0) }}%</span>
                      </div>
                    </td>
                    <td>
                      <span :class="['project-node-status-tag', `is-${projectNodeTone(item)}`]">
                        {{ projectNodeStatusText(item) }}
                      </span>
                    </td>
                    <td>{{ projectNodeAttentionReason(item) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>

          <section class="project-followup-grid">
            <article class="project-followup-panel">
              <div class="panel-title">
                <span>项目风险与延期</span>
                <strong>{{ projectDesignChanges.length + projectDelayAgreements.length }} 条</strong>
              </div>
              <div class="project-followup-summary">
                <div class="project-followup-stat">
                  <span>设变记录</span>
                  <strong>{{ projectDesignChanges.length }}</strong>
                  <em>待确认执行影响</em>
                </div>
                <div class="project-followup-stat">
                  <span>延期协议</span>
                  <strong :class="{ amber: projectDelayAgreements.length > 0 }">{{ projectDelayAgreements.length }}</strong>
                  <em>交付计划需同步</em>
                </div>
              </div>
              <div class="project-followup-risk">
                <div class="project-followup-subtitle">
                  <span>项目风险分类</span>
                  <strong>{{ riskTotal }} 项</strong>
                </div>
                <div class="risk-summary-list project-followup-risk-list">
                  <div v-for="item in riskSummaryItems" :key="item.riskType" class="risk-summary-row">
                    <span>{{ item.label }}</span>
                    <div class="risk-track">
                      <i :style="{ width: `${riskPercent(item.count)}%` }"></i>
                    </div>
                    <strong>{{ item.count || 0 }}</strong>
                  </div>
                </div>
              </div>
              <div v-if="projectRecentDesignChanges.length" class="project-followup-list">
                <button
                  v-for="item in projectRecentDesignChanges"
                  :key="item.id || item.changeNo"
                  type="button"
                  class="project-followup-row"
                  @click="goProjectDetailTab('designChanges')"
                >
                  <div>
                    <strong>{{ item.changeNo || '未编号设变' }}</strong>
                    <span>{{ item.changeName || item.reason || '设变事项' }}</span>
                  </div>
                  <em>{{ designChangeStatusLabel(item.status) }}</em>
                </button>
              </div>
            </article>

            <article class="project-followup-panel">
              <div class="panel-title">
                <span>后段协同</span>
                <strong>{{ projectRecentDelayAgreements.length || executionCardItems.length }} 项</strong>
              </div>
              <div v-if="projectRecentDelayAgreements.length" class="project-followup-list">
                <button
                  v-for="item in projectRecentDelayAgreements"
                  :key="item.id || item.agreementNo"
                  type="button"
                  class="project-followup-row"
                  @click="goProjectDetailTab('delayAgreements')"
                >
                  <div>
                    <strong>{{ item.agreementNo || '未编号延期协议' }}</strong>
                    <span>{{ dateText(item.originalDate) || '--' }} -> {{ dateText(item.newDate) || '--' }}</span>
                  </div>
                  <em>{{ delayAgreementSignLabel(item.signStatus) }}</em>
                </button>
              </div>
              <div v-else-if="executionCardItems.length" class="project-followup-list">
                <button
                  v-for="item in executionCardItems.slice(0, 3)"
                  :key="item.key"
                  type="button"
                  class="project-followup-row"
                  @click="item.action ? goAction(item.action) : undefined"
                >
                  <div>
                    <strong>{{ item.title }}</strong>
                    <span>{{ item.summary }}</span>
                  </div>
                  <em>{{ item.statusLabel }}</em>
                </button>
              </div>
              <div v-else class="empty-state">当前项目暂无后段协同事项</div>
            </article>
          </section>

          <section class="project-bottom-grid">
            <article class="execution-panel project-execution-panel">
              <div class="panel-title">
                <span>推进关注</span>
                <strong>{{ executionStage.label || '待启动' }}</strong>
              </div>
              <div v-if="executionCardItems.length" class="execution-card-grid">
                <button
                  v-for="item in executionCardItems"
                  :key="item.key"
                  type="button"
                  :class="['execution-card', `is-${item.statusType || 'info'}`, { 'is-clickable': !!item.action }]"
                  @click="item.action ? goAction(item.action) : undefined"
                >
                  <div class="execution-card-head">
                    <span>{{ item.title }}</span>
                    <strong>{{ item.statusLabel }}</strong>
                  </div>
                  <p class="execution-card-summary">{{ item.summary }}</p>
                  <div v-if="item.metrics?.length" class="execution-card-visual-list">
                    <div v-for="metric in item.metrics" :key="`${item.key}-${metric.label}`" class="execution-card-visual-row">
                      <span>{{ metric.label }}</span>
                      <div class="execution-card-visual-track">
                        <i :style="{ width: `${executionMetricPercent(metric, item.metrics)}%` }"></i>
                      </div>
                      <strong>{{ metric.value }}</strong>
                    </div>
                  </div>
                </button>
              </div>
              <div v-else class="empty-state">当前项目暂无执行联动数据</div>
            </article>
          </section>
        </template>

        <template v-else-if="isMoldDetail">
          <section class="mold-hero-grid">
            <article class="mold-readiness-panel">
              <div class="panel-title">
                <span>齐套状态节点</span>
                <strong>{{ moldGateConclusion.statusLabel }}</strong>
              </div>
              <div class="mold-readiness-summary">
                <p>{{ moldGateConclusion.summary }}</p>
                <div class="mold-conclusion-metrics">
                  <div v-for="item in moldConclusionMetrics" :key="item.key" :class="['mold-conclusion-metric', `is-${item.tone}`]">
                    <span>{{ item.label }}</span>
                    <strong>{{ item.value }}</strong>
                    <em>{{ item.desc }}</em>
                  </div>
                </div>
              </div>
              <div class="mold-readiness-flow">
                <button
                  v-for="item in moldReadinessFlow"
                  :key="item.key"
                  type="button"
                  :class="['mold-readiness-node', `is-${item.tone}`]"
                  @click="handleMoldReadinessNodeClick(item)"
                >
                  <i>{{ item.index }}</i>
                  <div>
                    <strong>{{ item.label }}</strong>
                    <span>{{ item.desc }}</span>
                  </div>
                </button>
              </div>
            </article>

          </section>

          <section class="mold-middle-grid">
            <div class="mold-part-lane-panel">
              <div class="panel-title">
                <span>零件状态分组</span>
                <strong>{{ moldPartItems.length }} 件</strong>
              </div>
              <div v-if="!moldPartItems.length" class="empty-state">当前模具暂无零件数据</div>
              <div v-else class="mold-part-lanes">
                <section
                  v-for="lane in moldPartLanes"
                  :key="lane.key"
                  :class="['mold-part-lane', `is-${lane.tone}`]"
                >
                  <div class="mold-part-lane-head">
                    <strong>{{ lane.label }}</strong>
                    <span>{{ lane.items.length }} 件</span>
                  </div>
                  <div v-if="lane.items.length" class="mold-part-chip-list">
                    <button
                      v-for="item in lane.items"
                      :key="`${item.type}-${item.id || item.no}`"
                      type="button"
                      :class="moldPartChipClass(item)"
                      :title="moldPartChipTitle(item)"
                      @click="handleNodeSelect(item)"
                    >
                      <strong>{{ item.label || item.no }}</strong>
                      <span v-if="moldBlockingReason(item)">{{ moldBlockingReason(item) }}</span>
                    </button>
                  </div>
                  <div v-else class="mold-part-lane-empty">暂无</div>
                </section>
              </div>
            </div>
          </section>

          <section class="mold-bottom-grid">
            <div class="mold-downstream-panel">
              <div class="panel-title">
                <span>后段协同</span>
                <strong>{{ moldDownstreamCards.length }} 项</strong>
              </div>
              <div v-if="!moldDownstreamCards.length" class="empty-state">当前模具暂无后段协同数据</div>
              <div v-else class="mold-downstream-grid">
                <button
                  v-for="item in moldDownstreamCards"
                  :key="item.key"
                  type="button"
                  :class="['mold-downstream-card', `is-${item.statusType || 'info'}`, { 'is-clickable': !!item.action }]"
                  @click="item.action ? goAction(item.action) : undefined"
                >
                  <div class="mold-downstream-head">
                    <span>{{ item.title }}</span>
                    <strong>{{ item.statusLabel }}</strong>
                  </div>
                  <p>{{ item.summary }}</p>
                  <div v-if="item.metrics?.length" class="mold-downstream-metrics">
                    <div v-for="metric in item.metrics" :key="`${item.key}-${metric.label}`" class="mold-downstream-metric-row">
                      <span>{{ metric.label }}</span>
                      <div class="mold-downstream-metric-track">
                        <i :style="{ width: `${executionMetricPercent(metric, item.metrics)}%` }"></i>
                      </div>
                      <strong>{{ metric.value }}</strong>
                    </div>
                  </div>
                </button>
              </div>
            </div>
          </section>
        </template>

        <template v-else-if="isPartDetail">
          <section class="part-work-order-strip">
            <div class="panel-title">
              <span>工单列表</span>
              <strong>{{ workOrders.length }} 条</strong>
            </div>
            <div class="part-work-order-table">
              <el-table class="part-work-order-el-table part-demand-table" :data="workOrders" border stripe size="small" @row-click="goWorkOrder">
                <el-table-column align="center" label="工单" prop="orderNo" min-width="130" show-overflow-tooltip />
                <el-table-column align="center" label="计划数量" min-width="82">
                  <template #default="scope">
                    <span>{{ workOrderQuantityText(scope.row.planQuantity) }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="完成数量" min-width="82">
                  <template #default="scope">
                    <span>{{ workOrderQuantityText(scope.row.completedQuantity) }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="合格数量" min-width="82">
                  <template #default="scope">
                    <span>{{ workOrderQuantityText(scope.row.qualifiedQuantity) }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="实际开始" min-width="104" show-overflow-tooltip>
                  <template #default="scope">
                    <span :title="formatRecordTime(scope.row.actualStartTime)">{{ workOrderDateText(scope.row.actualStartTime) }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="实际完成" min-width="104" show-overflow-tooltip>
                  <template #default="scope">
                    <span :title="formatRecordTime(scope.row.actualEndTime)">{{ workOrderDateText(scope.row.actualEndTime) }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="执行状态" min-width="86">
                  <template #default="scope">
                    <span :class="['work-order-status-tag', workOrderStatusClass(scope.row.status)]">{{ scope.row.statusLabel || '--' }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="异常状态" min-width="92">
                  <template #default="scope">
                    <span :class="['work-order-status-tag', workOrderAbnormalClass(scope.row)]">{{ scope.row.abnormalStatusLabel || workOrderAbnormalLabel(scope.row) }}</span>
                  </template>
                </el-table-column>
                <el-table-column align="center" label="进度" min-width="76">
                  <template #default="scope">
                    <span>{{ scope.row.progress || 0 }}%</span>
                  </template>
                </el-table-column>
              </el-table>
              <div v-if="!workOrders.length" class="empty-state">当前零件暂无工单</div>
            </div>
          </section>

          <section class="part-flow-band">
            <div class="panel-title">
              <span>工单执行流程</span>
              <strong>{{ partFlowNodes.length }} 步</strong>
            </div>
            <div class="part-flow-list">
              <button
                v-for="item in partFlowNodes"
                :key="item.key"
                type="button"
                :class="['part-flow-node', `is-${item.status}`]"
                :title="getPartFlowNodeTitle(item)"
                @click="handlePartFlowClick(item)"
              >
                <i>{{ item.index }}</i>
                <div>
                  <strong>{{ item.label }}</strong>
                  <span>{{ item.desc }}</span>
                </div>
              </button>
            </div>
          </section>

          <section class="part-detail-grid">
            <article ref="partDemandPanelRef" class="part-demand-panel">
              <div class="panel-title">
                <span>物料需求</span>
                <strong>{{ partMaterialDemandRows.length }} 条</strong>
              </div>
              <div v-if="partViewLoading && !partMaterialDemandRows.length" class="empty-state">正在加载物料需求...</div>
              <div v-else-if="!partMaterialDemandRows.length" class="empty-state">当前零件暂无物料需求数据</div>
              <div v-else class="part-demand-content">
                <el-table class="part-demand-table" :data="partMaterialDemandRows" border stripe size="small">
                  <el-table-column align="center" label="类型" width="76">
                    <template #default="scope">
                      <span :class="['part-demand-type', demandTypeClass(scope.row.demandTypeLabel)]">{{ scope.row.demandTypeLabel }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column align="center" label="物料/材质" width="86" show-overflow-tooltip>
                    <template #default="scope">
                      <strong class="part-demand-material">{{ scope.row.materialDisplay || '--' }}</strong>
                      <span class="part-demand-subtext">{{ scope.row.materialCategoryLabel || scope.row.partNo || '--' }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column align="center" label="规格/尺寸" min-width="116" show-overflow-tooltip>
                    <template #default="scope">
                      <span>{{ scope.row.sourceType === 'steel_requirement' ? scope.row.dimensionText : scope.row.specificationText }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column align="center" label="数量" width="76">
                    <template #default="scope">
                      <span>{{ scope.row.quantityText }} {{ scope.row.unit || '' }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column align="center" label="缺口" width="60">
                    <template #default="scope">
                      <span :class="{ 'is-shortage': Number(scope.row.shortageQuantity || 0) > 0 }">{{ scope.row.shortageQuantity ?? '-' }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column align="center" label="采购状态" width="82">
                    <template #default="scope">
                      <span>{{ scope.row.purchaseStatus || '-' }}</span>
                    </template>
                  </el-table-column>
                </el-table>

                <div class="part-demand-trace-block">
                  <div class="part-demand-trace-head">
                    <span>采购流转消息</span>
                    <strong>{{ partMaterialDemandTraceRows.length }} 条</strong>
                  </div>
                  <div class="part-demand-trace-list">
                    <article
                      v-for="item in partMaterialDemandTraceRows"
                      :key="item.rowKey"
                      class="part-demand-trace-card"
                    >
                      <div class="part-demand-trace-card-head">
                        <div class="part-demand-trace-card-summary">
                          <strong>{{ item.materialDisplay || '--' }}</strong>
                          <span>{{ partTraceBoardTypeLabel(item) }}</span>
                          <span>{{ item.sourceType === 'steel_requirement' ? item.dimensionText : item.specificationText }}</span>
                          <span>{{ item.quantityText || '--' }}</span>
                          <em>{{ item.unit || '--' }}</em>
                        </div>
                      </div>
                      <div class="part-demand-trace-timeline">
                        <div
                          v-for="trace in item.traceItems"
                          :key="trace.key"
                          class="part-demand-trace-item"
                        >
                          <i></i>
                          <div>
                            <strong>{{ trace.label }}</strong>
                            <span>{{ trace.time }}</span>
                            <p>{{ trace.message }}</p>
                          </div>
                        </div>
                      </div>
                    </article>
                  </div>
                </div>
              </div>
            </article>

            <article ref="partBroadcastPanelRef" class="part-broadcast-panel" :style="partBroadcastPanelStyle">
              <div class="panel-title">
                <span>生产实时播报</span>
                <strong>{{ partBroadcastSourceItems.length }} 条</strong>
              </div>
              <div
                ref="partBroadcastViewportRef"
                class="part-broadcast-viewport"
                @mouseenter="handlePartBroadcastMouseEnter"
                @mouseleave="handlePartBroadcastMouseLeave"
                @wheel="handlePartBroadcastWheel"
              >
                <div ref="partBroadcastListRef" class="part-broadcast-list" :style="partBroadcastStyle">
                  <button
                    v-for="item in partBroadcastItems"
                    :key="item.renderKey"
                    type="button"
                    :class="['part-broadcast-item', { 'is-clickable': !!item.actionRoute }]"
                    @click="handlePartBroadcastClick(item)"
                  >
                    <i class="part-broadcast-dot" :style="{ background: item.color }"></i>
                    <span class="part-broadcast-time">{{ item.time }}</span>
                    <div class="part-broadcast-line">
                      <strong>{{ item.operator }}</strong>
                      <span>{{ item.action }} {{ item.text }}</span>
                    </div>
                    <span class="part-broadcast-meta">{{ item.meta }}</span>
                  </button>
                </div>
              </div>
            </article>
          </section>

          <section class="part-execution-strip">
            <div class="panel-title">
              <span>报工 / 质检 / 异常</span>
              <strong>{{ executionRecordItems.length }} 条记录</strong>
            </div>
            <div v-if="executionCardItems.length" class="execution-card-grid part-execution-cards">
              <button
                v-for="item in partExecutionCards"
                :key="item.key"
                type="button"
                :class="['execution-card', `is-${item.statusType || 'info'}`, { 'is-clickable': !!item.action }]"
                @click="item.action ? goAction(item.action) : undefined"
              >
                <div class="execution-card-head">
                  <span>{{ item.title }}</span>
                  <strong>{{ item.statusLabel }}</strong>
                </div>
                <p class="execution-card-summary">{{ item.summary }}</p>
                <div v-if="getExecutionMiniChartItems(item).length" class="execution-card-visual-list part-execution-visual-list">
                  <div v-for="metric in getExecutionMiniChartItems(item)" :key="`${item.key}-${metric.label}`" class="execution-card-visual-row">
                    <span>{{ metric.label }}</span>
                    <div class="execution-card-visual-track">
                      <i :style="{ width: `${executionMetricPercent(metric, getExecutionMiniChartItems(item))}%` }"></i>
                    </div>
                    <strong>{{ metric.value }}</strong>
                  </div>
                </div>
                <div v-else-if="item.metrics?.length" class="execution-card-metrics">
                  <div v-for="metric in item.metrics" :key="`${item.key}-${metric.label}`">
                    <strong>{{ metric.value }}</strong>
                    <span>{{ metric.label }}</span>
                  </div>
                </div>
              </button>
            </div>
            <div v-else class="empty-state">当前零件暂无执行摘要</div>
          </section>
        </template>

        <template v-else>
        <section class="detail-summary">
          <div class="summary-info">
            <div class="eyebrow">{{ nodeTypeText }}</div>
            <h2>{{ detail.nodeInfo?.no || '请选择左侧节点' }}</h2>
            <p>{{ detail.nodeInfo?.name || detail.nodeInfo?.contractNo || '选择合同、项目、模具或零件后查看详情' }}</p>
            <div v-if="driveReadinessTags.length" class="summary-readiness">
              <span
                v-for="item in driveReadinessTags"
                :key="item.key"
                :class="['summary-readiness-tag', `is-${item.status || 'unknown'}`]"
              >
                {{ item.label }}：{{ item.value }}
              </span>
            </div>
          </div>
          <div class="summary-metrics">
            <article v-for="item in metricItems" :key="item.key" class="summary-metric-card">
              <span>{{ item.label }}</span>
              <strong :class="item.tone">{{ item.value }}</strong>
              <em>{{ item.desc }}</em>
            </article>
          </div>
          <div class="summary-progress">
            <el-progress :percentage="completionProgress" :width="150" type="dashboard" color="#409eff">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">总进度</span>
              </template>
            </el-progress>
            <div class="summary-progress-stats">
              <div>
                <strong>{{ summary.workOrderCount || 0 }}</strong>
                <span>工单数</span>
              </div>
              <div>
                <strong>{{ summary.completedCount || 0 }}</strong>
                <span>已完成</span>
              </div>
            </div>
          </div>
        </section>

        <section class="flow-panel">
          <div class="panel-title">
            <span>节点流转</span>
            <strong>当前范围</strong>
          </div>
          <div class="flow-line">
            <div v-for="item in flowNodes" :key="item.key" :class="['flow-node', item.status]">
              <i>{{ item.count }}</i>
              <span>{{ item.label }}</span>
            </div>
          </div>
        </section>

        <section class="visual-grid">
          <article class="progress-panel">
            <div class="panel-title">
              <span>{{ visualization.progressTitle || '节点进度' }}</span>
              <strong>{{ progressItems.length }} 项</strong>
            </div>
            <div v-if="!progressItems.length" class="empty-state">当前节点暂无进度分布</div>
            <div v-else class="progress-list">
              <button
                v-for="item in progressItems"
                :key="item.key"
                type="button"
                class="progress-row"
                @click="handleProgressItemClick(item)"
              >
                <div class="progress-main">
                  <strong>{{ item.label }}</strong>
                  <span>{{ item.name || typeName(item.type) }}</span>
                </div>
                <div class="progress-bar">
                  <i :class="`status-${item.status || 'pending'}`" :style="{ width: `${item.progress || 0}%` }"></i>
                </div>
                <div class="progress-meta">
                  <em>{{ item.progress || 0 }}%</em>
                  <span>{{ item.workOrderCount || 0 }} 单</span>
                </div>
              </button>
            </div>
          </article>

          <article class="status-panel">
            <div class="panel-title">
              <span>工单状态分布</span>
              <strong>{{ statusItems.length }} 类</strong>
            </div>
            <div v-if="!statusItems.length" class="empty-state">暂无状态数据</div>
            <div v-else class="status-list">
              <div v-for="item in statusItems" :key="item.status" class="status-row">
                <span>{{ item.label }}</span>
                <div class="status-track">
                  <i :style="{ width: `${item.percent || 0}%` }"></i>
                </div>
                <strong>{{ item.count }}</strong>
              </div>
            </div>
          </article>

          <article class="risk-summary-panel">
            <div class="panel-title">
              <span>风险分类统计</span>
              <strong>{{ riskTotal }} 项</strong>
            </div>
            <div class="risk-summary-list">
              <div v-for="item in riskSummaryItems" :key="item.riskType" class="risk-summary-row">
                <span>{{ item.label }}</span>
                <div class="risk-track">
                  <i :style="{ width: `${riskPercent(item.count)}%` }"></i>
                </div>
                <strong>{{ item.count || 0 }}</strong>
              </div>
            </div>
          </article>

          <article class="risk-list-panel">
            <div class="panel-title">
              <span>当前节点风险</span>
              <strong>{{ riskItems.length }} 条</strong>
            </div>
            <div v-if="!riskItems.length" class="empty-state">当前节点暂无风险工单</div>
            <template v-else>
              <button
                v-for="item in riskItems"
                :key="`${item.riskType}-${item.workOrderId}`"
                type="button"
                :class="['risk-item-row', item.level]"
                @click="goWorkOrder({ id: item.workOrderId })"
              >
                <div>
                  <strong>{{ item.orderNo }}</strong>
                  <span>{{ item.riskLabel }} / {{ item.reason }}</span>
                </div>
                <em>{{ item.moldNo || item.partNo || item.projectNo || '--' }}</em>
              </button>
            </template>
          </article>
        </section>

        <section class="content-grid">
          <article class="execution-panel">
            <div class="panel-title">
              <span>执行联动</span>
              <strong>{{ executionStage.label || '待启动' }}</strong>
            </div>
            <p class="execution-stage-text">{{ executionStage.description || '当前节点还没有进入执行联动阶段。' }}</p>
            <div v-if="executionCardItems.length" class="execution-card-grid">
              <button
                v-for="item in executionCardItems"
                :key="item.key"
                type="button"
                :class="['execution-card', `is-${item.statusType || 'info'}`, { 'is-clickable': !!item.action }]"
                @click="item.action ? goAction(item.action) : undefined"
              >
                <div class="execution-card-head">
                  <span>{{ item.title }}</span>
                  <strong>{{ item.statusLabel }}</strong>
                </div>
                <p class="execution-card-summary">{{ item.summary }}</p>
                <div v-if="item.metrics?.length" class="execution-card-metrics">
                  <div v-for="metric in item.metrics" :key="`${item.key}-${metric.label}`">
                    <strong>{{ metric.value }}</strong>
                    <span>{{ metric.label }}</span>
                  </div>
                </div>
              </button>
            </div>
            <div v-else class="empty-state">当前节点还没有执行联动数据</div>
          </article>
          <article class="children-panel">
            <div class="panel-title">
              <span>下级节点</span>
              <strong>{{ children.length }} 项</strong>
            </div>
            <div v-if="!children.length" class="empty-state">当前节点暂无下级数据</div>
            <template v-else>
              <button
                v-for="item in children"
                :key="`${item.type}-${item.id || item.no}`"
                type="button"
                class="child-row"
                @click="handleNodeSelect(item)"
              >
                <div>
                  <strong>{{ item.label || item.no }}</strong>
                  <span>{{ item.name || typeName(item.type) }}</span>
                </div>
                <div class="child-progress">
                  <em>{{ item.progress || 0 }}%</em>
                  <span>{{ item.workOrderCount || 0 }} 单</span>
                </div>
              </button>
            </template>
          </article>

          <article class="actions-panel">
            <div class="panel-title">
              <span>处理入口</span>
              <strong>按节点推荐</strong>
            </div>
            <button
              v-for="item in actions"
              :key="item.label"
              type="button"
              class="action-row"
              @click="goAction(item)"
            >
              {{ item.label }}
            </button>
          </article>
        </section>

        <section class="work-order-panel">
          <div class="panel-title">
            <span>相关工单</span>
            <strong>{{ workOrders.length }} 条</strong>
          </div>
          <div class="work-order-table">
            <div class="table-head">
              <span>工单</span>
              <span>模具 / 零件</span>
              <span>工序</span>
              <span>状态</span>
              <span>进度</span>
            </div>
            <button
              v-for="item in workOrders"
              :key="item.id"
              type="button"
              class="table-row"
              @click="goWorkOrder(item)"
            >
              <span>{{ item.orderNo }}</span>
              <span>{{ item.moldNo || '--' }} / {{ item.partNo || '--' }}</span>
              <span>{{ item.operationName || '--' }}</span>
              <span>{{ item.statusLabel }}</span>
              <span>{{ item.progress || 0 }}%</span>
            </button>
            <div v-if="!workOrders.length" class="empty-state">当前节点暂无工单</div>
          </div>
        </section>
        </template>
      </main>
    </section>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, nextTick, onActivated, onBeforeUnmount, onDeactivated, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { getProductionDriveCascadeTree, getProductionDriveNodeDetail } from '@/api/production/drive'
import { getProject, getProjectDesignChanges, getProjectDelayAgreements } from '@/api/system/project'
import { getNodesByProjectId, getProjectProgress } from '@/api/system/projectNode'
import { getPart, getPartProcessOperations, listMaterialRequirementByPart } from '@/api/system/part'
import { listBom } from '@/api/system/bom'
import { mergeMaterialDemandRows } from '@/utils/materialDemand'

const router = useRouter()
const loadingTree = ref(false)
const loadingDetail = ref(false)
const treeNodes = ref([])
const activeNode = ref(null)
const detail = ref({})
const treeScrollRef = ref()
const expandedTreeKeys = ref(new Set())
const partDemandPanelRef = ref()
const partBroadcastPanelRef = ref()
const partBroadcastViewportRef = ref()
const partBroadcastListRef = ref()
const contractStatusChartRef = ref()
const contractProjectChartRef = ref()
const detailCache = new Map()
const projectView = ref(createEmptyProjectView())
const projectViewLoading = ref(false)
const projectViewCache = new Map()
const partView = ref(createEmptyPartView())
const partViewLoading = ref(false)
const partViewCache = new Map()
let detailRequestSeq = 0
let projectRequestSeq = 0
let partRequestSeq = 0
let treeScrollSaveTimer = null
let partBroadcastTimer = null
let partBroadcastResetTimer = null
let partBroadcastResumeTimer = null
let partDemandPanelResizeObserver = null
let driveThemeObserver = null
const contractChartInstances = new Map()
const DRIVE_MEMORY_KEY = 'productionDrive:state:v1'
const DRIVE_STATUS_COLORS = {
  success: '#67c23a',
  done: '#67c23a',
  ready: '#67c23a',
  primary: '#409eff',
  running: '#409eff',
  info: '#909399',
  pending: '#909399',
  warning: '#e6a23c',
  amber: '#e6a23c',
  danger: '#f56c6c',
  red: '#f56c6c',
  shortage: '#e6a23c'
}
const PART_BROADCAST_STEPS = [
  { key: 'purchase_request', label: '发起采购申请', operator: '采购专员', tone: 'warning', offsetHours: 0 },
  { key: 'purchase_order', label: '转采购订单', operator: '采购跟单', tone: 'primary', offsetHours: 2 },
  { key: 'accepted', label: '被接单', operator: '供应商', tone: 'success', offsetHours: 6 },
  { key: 'delivery_notice', label: '收到发货单', operator: '采购跟单', tone: 'primary', offsetHours: 10 },
  { key: 'inbound', label: '入库', operator: '仓库专员', tone: 'success', offsetHours: 18 },
  { key: 'allocation', label: '分配', operator: '计划员', tone: 'primary', offsetHours: 24 },
  { key: 'work_order', label: '下工单', operator: '计划员', tone: 'primary', offsetHours: 30 },
  { key: 'issue', label: '领料', operator: '仓库专员', tone: 'success', offsetHours: 36 },
  { key: 'report', label: '报工', operator: '操作员', tone: 'primary', offsetHours: 44 },
  { key: 'complete', label: '完工', operator: '班组长', tone: 'success', offsetHours: 50 },
  { key: 'quality', label: '质检', operator: '质检员', tone: 'success', offsetHours: 56 },
  { key: 'return', label: '退料', operator: '仓库专员', tone: 'info', offsetHours: 60 },
  { key: 'supplement', label: '补料', operator: '仓库专员', tone: 'warning', offsetHours: 64 },
  { key: 'archive', label: '归档', operator: '系统', tone: 'info', offsetHours: 72 }
]

const DriveTreeNode = defineComponent({
  name: 'DriveTreeNode',
  props: {
    node: { type: Object, required: true },
    activeKey: { type: String, default: '' },
    expandedKeys: { type: Object, required: true }
  },
  emits: ['select', 'toggle'],
  setup(props, { emit }) {
    const renderNode = () => {
      const node = props.node
      const children = node.children || []
      const hasChildren = children.length > 0
      const active = props.activeKey === node.key
      const expanded = props.expandedKeys.has(node.key)
      const statusClass = getTreeNodeStatus(node)
      const toggleNode = (event) => {
        event.stopPropagation()
        if (hasChildren) {
          emit('toggle', node)
        }
      }
      const handleSelect = () => {
        if (hasChildren) {
          emit('toggle', node, true)
        }
        emit('select', node)
      }
      const button = h(
        'button',
        {
          class: ['tree-node-btn', active ? 'is-active' : '', `status-${statusClass}`],
          type: 'button',
          onClick: handleSelect
        },
        [
          h(
            'span',
            {
              class: ['node-toggle', hasChildren ? '' : 'is-placeholder', expanded ? 'is-open' : ''],
              onClick: toggleNode
            },
            hasChildren ? '›' : ''
          ),
          h('span', { class: ['node-main', node.type === 'part' ? 'is-part' : ''] }, [
            h('span', { class: 'node-label' }, node.label || node.no || '--'),
            node.type === 'part' && node.planQuantity
              ? h('span', { class: 'node-quantity' }, `${formatQuantity(node.planQuantity)}个`)
              : null,
            node.name ? h('span', { class: 'node-name' }, node.name) : null
          ]),
          h('span', { class: 'node-progress' }, `${treeNodeProgress(node)}%`),
          h('span', { class: 'node-count' }, `${node.workOrderCount || 0} 单`)
        ]
      )
      return h('div', { class: ['tree-item', hasChildren ? 'tree-branch' : 'tree-leaf'] }, [
        button,
        hasChildren && expanded
          ? h(
              'div',
              { class: 'tree-children' },
              children.map((child) =>
                h(DriveTreeNode, {
                  key: child.key,
                  node: child,
                  activeKey: props.activeKey,
                  expandedKeys: props.expandedKeys,
                  onToggle: (value, forceExpanded) => emit('toggle', value, forceExpanded),
                  onSelect: (value) => emit('select', value)
                })
              )
            )
          : null
      ])
    }
    return renderNode
  }
})

function getTreeNodeStatus(node = {}) {
  if (Number(node.abnormalCount || 0) > 0 || node.riskLevel === 'danger') return 'danger'
  if (hasReadinessShortage(node)) return 'shortage'
  if (Number(node.workOrderCount || 0) === 0) return 'pending'
  if (Number(node.progress || 0) >= 100 || node.partStatus === 'completed') return 'done'
  if (
    node.partStatus === 'machining' ||
    Number(node.inProgressCount || 0) > 0 ||
    Number(node.completedCount || 0) > 0 ||
    Number(node.progress || 0) > 0
  ) {
    return 'running'
  }
  return 'pending'
}

function treeNodeProgress(node = {}) {
  return Number(node.workOrderCount || 0) > 0 ? Number(node.progress || 0) : 0
}

function hasReadinessShortage(node = {}) {
  if (
    ['shortage', 'missing_bom', 'partial', 'blocked'].includes(node.materialStatus) ||
    node.ncProgramStatus === 'missing_program' ||
    node.partCompleteStatus === 'shortage'
  ) {
    return true
  }
  return (node.children || []).some((child) => hasReadinessShortage(child))
}

function ncBadgeStatus(status) {
  if (status === 'ready' || status === 'not_required') return 'ready'
  if (status === 'missing_program') return 'shortage'
  if (status === 'verifying') return 'running'
  return 'unknown'
}

function ncStatusLabel(status) {
  const map = {
    ready: 'NC齐',
    missing_program: '缺NC',
    not_required: '无NC',
    verifying: '校验中',
    unknown: '未校验'
  }
  return map[status] || ''
}

function materialStatusLabel(status) {
  return status === 'ready' ? '料齐' : status === 'shortage' ? '缺料' : ''
}

function ncReadinessText(info = {}) {
  const status = info.ncProgramStatus
  const label = info.ncProgramStatusLabel || ncStatusLabel(status)
  if (status === 'ready' || status === 'not_required') return '齐套'
  if (status === 'missing_program') {
    const missingNames = normalizeMissingNames(info.ncProgramMissingNames)
    return missingNames ? `缺 ${missingNames}` : label || '缺失'
  }
  return label || '--'
}

function materialReadinessText(info = {}, nodeType = '') {
  const status = info.materialStatus
  if (status === 'ready') return '齐套'
  if (status !== 'shortage') return info.materialStatusLabel || materialStatusLabel(status) || '--'
  if (nodeType === 'part') {
    const shortageCount = Number(info.shortageItemCount || 0)
    const shortageQuantity = formatQuantity(info.totalShortageQuantity || 0)
    return shortageCount > 0 ? `缺失 ${shortageCount} 项 / 缺口 ${shortageQuantity}` : '缺失'
  }
  return info.materialStatusLabel || '缺失'
}

function normalizeMissingNames(value) {
  if (!value) return ''
  if (Array.isArray(value)) return value.join('、')
  const text = String(value).trim()
  if (!text) return ''
  try {
    const parsed = JSON.parse(text)
    if (Array.isArray(parsed)) return parsed.join('、')
  } catch (error) {
    // Keep plain text from older snapshots.
  }
  return text.replace(/[\[\]"]/g, '').replace(/,\s*/g, '、')
}

function formatQuantity(value) {
  const numberValue = Number(value || 0)
  if (!Number.isFinite(numberValue)) return '0'
  return Number.isInteger(numberValue) ? String(numberValue) : String(Number(numberValue.toFixed(3)))
}

function formatHours(value) {
  if (value === undefined || value === null || value === '') return '-'
  const numberValue = Number(value)
  if (!Number.isFinite(numberValue)) return '-'
  return numberValue.toFixed(2)
}

function createEmptyProjectView() {
  return {
    project: {},
    nodes: [],
    progress: { totalNodes: 0, completedNodes: 0, progress: 0 },
    designChanges: [],
    delayAgreements: []
  }
}

function createEmptyPartView() {
  return {
    part: {},
    operations: [],
    bomRows: [],
    requirementRows: []
  }
}

function normalizeProjectViewProject(source = {}) {
  return {
    id: Number(source.id || 0) || '',
    projectNo: source.projectNo ?? source.project_no ?? '',
    projectName: source.projectName ?? source.project_name ?? '',
    contractNo: source.contractNo ?? source.contract_no ?? '',
    status: Number(source.status || 0) || 0,
    startDate: source.startDate ?? source.start_date ?? '',
    endDate: source.endDate ?? source.end_date ?? '',
    actualStartDate: source.actualStartDate ?? source.actual_start_date ?? '',
    actualEndDate: source.actualEndDate ?? source.actual_end_date ?? ''
  }
}

function normalizeProjectDesignChange(source = {}) {
  return {
    id: Number(source.id || 0) || '',
    changeNo: source.changeNo ?? source.change_no ?? '',
    changeName: source.changeName ?? source.change_name ?? '',
    changeType: Number(source.changeType ?? source.change_type ?? 0) || 0,
    reason: source.reason ?? '',
    estimatedDays: Number(source.estimatedDays ?? source.estimated_days ?? 0) || 0,
    status: Number(source.status ?? 0) || 0,
    applyDate: source.applyDate ?? source.apply_date ?? '',
    generatedContractChangeId: Number(source.generatedContractChangeId ?? source.generated_contract_change_id ?? 0) || ''
  }
}

function normalizeProjectDelayAgreement(source = {}) {
  return {
    id: Number(source.id || 0) || '',
    agreementNo: source.agreementNo ?? source.agreement_no ?? '',
    originalDate: source.originalDate ?? source.original_date ?? '',
    newDate: source.newDate ?? source.new_date ?? '',
    delayDays: Number(source.delayDays ?? source.delay_days ?? 0) || 0,
    delayReason: source.delayReason ?? source.delay_reason ?? '',
    status: Number(source.status ?? 0) || 0,
    signStatus: Number(source.signStatus ?? source.sign_status ?? 0) || 0
  }
}

function nodeStatusLabel(value) {
  return {
    0: '未开始',
    1: '进行中',
    2: '已完成',
    3: '已暂停',
    4: '已取消'
  }[Number(value)] || '未维护'
}

function designChangeStatusLabel(value) {
  return {
    1: '待提交',
    2: '待评审',
    3: '待确认',
    4: '执行中',
    5: '已完成',
    6: '已驳回'
  }[Number(value)] || '未维护'
}

function delayAgreementSignLabel(value) {
  return {
    1: '未签署',
    2: '已签署'
  }[Number(value)] || '未维护'
}

function pickProjectNodeTextValue(row, keys = []) {
  if (!row) return ''
  for (const key of keys) {
    const value = row[key]
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      return String(value).trim()
    }
  }
  return ''
}

function projectNodeDeptText(row) {
  const text = pickProjectNodeTextValue(row, [
    'responsibleDeptName',
    'responsibleDept',
    'departmentName',
    'department',
    'deptName',
    'dept_name'
  ])
  if (text) return text
  const deptId = pickProjectNodeTextValue(row, ['departmentId', 'department_id'])
  return deptId ? `部门ID:${deptId}` : '未分配'
}

function projectNodeOwnerText(row) {
  const text = pickProjectNodeTextValue(row, [
    'responsibleUserName',
    'responsibleUser',
    'assigneeName',
    'assignee',
    'userName',
    'user_name'
  ])
  if (text) return text
  const userId = pickProjectNodeTextValue(row, ['assigneeId', 'assignee_id'])
  return userId ? `人员ID:${userId}` : '未分配'
}

function isProjectNodeOverdue(row) {
  if (!row || [2, 4].includes(Number(row.status))) return false
  const planEndDate = parseDateValue(row.planEndDate)
  if (!planEndDate) return false
  return daysUntil(planEndDate) < 0
}

function projectNodeTone(row) {
  if (Number(row?.status) === 4) return 'danger'
  if (Number(row?.status) === 3) return 'warning'
  if (isProjectNodeOverdue(row)) return 'warning'
  return {
    0: 'pending',
    1: 'running',
    2: 'done',
    3: 'warning',
    4: 'danger'
  }[Number(row?.status)] || 'pending'
}

function projectNodeStatusText(row) {
  if (Number(row?.status) === 4) return '已取消'
  if (Number(row?.status) === 3) return '已暂停'
  if (isProjectNodeOverdue(row)) return '已延期'
  return nodeStatusLabel(row?.status)
}

function projectNodeAttentionReason(row) {
  if (Number(row?.status) === 4) return '节点已取消'
  if (Number(row?.status) === 3) return '节点暂停待处理'
  if (isProjectNodeOverdue(row)) return '计划已超期'
  if (Number(row?.status) === 1) return '当前推进节点'
  if (Number(row?.status) === 0) return '后续待启动节点'
  return '关键节点'
}

function readinessFlowNode(index, key, label, blockedCount, desc) {
  return {
    index,
    key,
    label,
    desc,
    tone: blockedCount > 0 ? (key === 'trial' || key === 'delivery' ? 'warning' : 'danger') : 'done'
  }
}

function moldPartPriority(item = {}) {
  const tone = moldPartTone(item)
  return { danger: 0, warning: 1, unissued: 2, pending: 3, running: 4, quality: 5, done: 6 }[tone] ?? 7
}

function moldPartTone(item = {}) {
  if (item.ncProgramStatus === 'missing_program') return 'danger'
  if (['shortage', 'missing_bom', 'partial', 'blocked'].includes(item.materialStatus)) return 'warning'
  const workOrderCount = Number(item.workOrderCount || 0)
  const completedCount = Number(item.completedCount || 0)
  const inProgressCount = Number(item.inProgressCount || 0)
  const pendingQualityCount = Number(item.pendingQualityCount || 0)
  const pendingScheduleCount = Number(item.pendingScheduleCount || 0)
  const progress = Number(item.progress || 0)
  if (workOrderCount <= 0) return 'unissued'
  if (pendingQualityCount > 0) return 'quality'
  if (inProgressCount > 0 || progress > 0 || item.partStatus === 'machining') {
    return 'running'
  }
  if (
    completedCount > 0 &&
    (progress >= 100 || item.partStatus === 'completed' || completedCount >= workOrderCount || pendingScheduleCount <= 0)
  ) {
    return 'done'
  }
  return 'pending'
}

function moldPartStatusText(item = {}) {
  const tone = moldPartTone(item)
  const workOrderCount = Number(item.workOrderCount || 0)
  if (tone === 'danger') return '缺 NC'
  if (tone === 'warning') return item.materialStatus === 'missing_bom' ? '缺 BOM' : '缺料'
  if (tone === 'unissued') return '未下单'
  if (tone === 'pending') return '待开工'
  if (tone === 'running') return '进行中'
  if (tone === 'quality') return '待质检'
  if (tone === 'done') return '已完成'
  return '待确认'
}

function moldBlockingReason(item = {}) {
  if (item.ncProgramStatus === 'missing_program') return formatNcReadinessText(item)
  if (['shortage', 'missing_bom', 'partial', 'blocked'].includes(item.materialStatus)) {
    return `物料阻塞：${formatMaterialReadinessText(item, 'part')}`
  }
  if (Number(item.abnormalCount || 0) > 0) return `工单异常 ${item.abnormalCount} 单`
  const workOrderCount = Number(item.workOrderCount || 0)
  const completedCount = Number(item.completedCount || 0)
  const inProgressCount = Number(item.inProgressCount || 0)
  const pendingQualityCount = Number(item.pendingQualityCount || 0)
  const pendingScheduleCount = Number(item.pendingScheduleCount || 0)
  const progress = Number(item.progress || 0)
  if (workOrderCount <= 0) return '未下单：暂无工单'
  if (pendingQualityCount > 0) {
    return `待质检 ${pendingQualityCount} 单`
  }
  if (inProgressCount > 0 || progress > 0 || item.partStatus === 'machining') {
    return `进行中 ${inProgressCount || 1} 单`
  }
  if (completedCount > 0) return `已完成 ${completedCount} 单`
  if (pendingScheduleCount > 0) return `待开工 ${pendingScheduleCount} 单`
  if (progress < 100) return '待开工'
  return ''
}

function moldPartChipTitle(item = {}) {
  return [item.label || item.no, item.name || '零件', moldPartStatusText(item), moldBlockingReason(item)]
    .filter(Boolean)
    .join(' / ')
}

function moldPartChipClass(item = {}) {
  return ['mold-part-chip', `is-${moldPartTone(item)}`, { 'has-abnormal': Number(item.abnormalCount || 0) > 0 }]
}

function partSummaryStatusLabel(item = {}) {
  return item.statusType === 'danger'
    ? '异常'
    : item.statusType === 'warning'
      ? '待关注'
      : item.statusType === 'primary'
        ? '进行中'
        : item.statusType === 'success'
          ? '正常'
          : '待确认'
}

const activeNodeKey = computed(() => activeNode.value?.key || '')
const summary = computed(() => detail.value.summary || {})
const nodeInfo = computed(() => detail.value.nodeInfo || {})
const completionProgress = computed(() => Math.max(0, Math.min(100, Number(summary.value.progress || 0))))
const flowNodes = computed(() => detail.value.flowNodes || [])
const children = computed(() => detail.value.children || [])
const actions = computed(() => detail.value.actions || [])
const workOrders = computed(() => detail.value.workOrders || [])
const visualization = computed(() => detail.value.visualization || {})
const progressItems = computed(() => visualization.value.progressItems || [])
const statusItems = computed(() => visualization.value.statusDistribution || [])
const riskSummaryItems = computed(() => detail.value.riskSummary || [])
const riskItems = computed(() => detail.value.riskItems || [])
const riskTotal = computed(() => riskSummaryItems.value.reduce((total, item) => total + Number(item.count || 0), 0))
const maxRiskCount = computed(() => Math.max(...riskSummaryItems.value.map((item) => Number(item.count || 0)), 1))
const isContractDetail = computed(() => detail.value.nodeType === 'contract')
const isProjectDetail = computed(() => detail.value.nodeType === 'project')
const isMoldDetail = computed(() => detail.value.nodeType === 'mold')
const isPartDetail = computed(() => detail.value.nodeType === 'part')
const contractProjectItems = computed(() =>
  children.value.filter((item) => item.type === 'project' || detail.value.nodeType === 'contract')
)
const projectNodeRows = computed(() => projectView.value.nodes || [])
const projectProgressSummary = computed(() => projectView.value.progress || { totalNodes: 0, completedNodes: 0, progress: 0 })
const projectBaseInfo = computed(() => projectView.value.project || {})
const projectDesignChanges = computed(() => projectView.value.designChanges || [])
const projectDelayAgreements = computed(() => projectView.value.delayAgreements || [])
const partDetailId = computed(() => {
  const rawId = nodeInfo.value.id || activeNode.value?.id
  const normalized = Number(rawId)
  return Number.isFinite(normalized) && normalized > 0 ? normalized : ''
})
const partDetailAvailable = computed(() => Boolean(partDetailId.value))
const partOperationRows = computed(() => partView.value.operations || [])
const partMaterialDemandRows = computed(() =>
  mergeMaterialDemandRows({
    bomRows: partView.value.bomRows || [],
    requirementRows: partView.value.requirementRows || [],
    options: {
      partId: partDetailId.value,
      partNo: nodeInfo.value.no,
      partName: nodeInfo.value.name,
      moldNo: nodeInfo.value.moldNo
    }
  })
)
const partMaterialDemandTraceRows = computed(() =>
  partMaterialDemandRows.value.map((row, index) => ({
    ...row,
    traceItems: createMockDemandTraceItems(row, index)
  }))
)
const partBroadcastSourceItems = ref([
  { key: 'empty', time: '--', operator: '系统', action: '暂无播报', text: '当前零件', meta: '--', color: '#409eff' }
])
const partBroadcastItems = ref([
  { key: 'empty', renderKey: 'empty-0', time: '--', operator: '系统', action: '暂无播报', text: '当前零件', meta: '--', color: '#409eff' }
])
const partBroadcastOffset = ref(0)
const partBroadcastTransition = ref(false)
const partBroadcastPanelHeight = ref('')
const partBroadcastPaused = ref(false)
const partBroadcastManualOffset = ref(0)
const partBroadcastStyle = computed(() => ({
  transform: `translateY(-${partBroadcastOffset.value}px)`,
  transition: partBroadcastTransition.value ? 'transform 420ms ease' : 'none'
}))
const partBroadcastPanelStyle = computed(() => (partBroadcastPanelHeight.value ? { height: partBroadcastPanelHeight.value } : {}))
const partBroadcastSeedKey = computed(() =>
  JSON.stringify({
    nodeType: detail.value.nodeType,
    nodeKey: activeNodeKey.value,
    demandRows: partMaterialDemandRows.value.map((row) => `${row.rowKey}|${row.materialDisplay}|${row.quantityText}|${row.unit}`),
    workOrders: workOrders.value.map((item) => `${item.id || ''}|${item.orderNo || ''}|${item.statusLabel || ''}`),
    records: executionRecordItems.value.map((item) => `${item.type || ''}|${item.time || ''}|${item.title || ''}`)
  })
)
const partDisplayProcessName = computed(() =>
  normalizeDisplayProcessName(
    partView.value.part?.processRoute ??
      partView.value.part?.processName ??
      partView.value.part?.process_name ??
      nodeInfo.value.processName ??
      nodeInfo.value.process_name ??
      nodeInfo.value.processRoute
  )
)
const partProcessSummary = computed(() =>
  partDisplayProcessName.value ? `已关联 ${partOperationRows.value.length} 道工序` : '未绑定'
)
const projectMoldItems = computed(() => children.value.filter((item) => item.type === 'mold'))
const overdueProjectNodeCount = computed(() => projectNodeRows.value.filter((item) => isProjectNodeOverdue(item)).length)
const currentProjectNode = computed(() => {
  const rows = projectNodeRows.value || []
  if (!rows.length) return null
  return (
    rows.find((item) => Number(item.status) === 1) ||
    rows.find((item) => Number(item.status) === 3) ||
    rows.find((item) => Number(item.status) === 0) ||
    [...rows].reverse().find((item) => Number(item.status) === 2) ||
    rows[0]
  )
})
const nextPendingProjectNode = computed(() => {
  const rows = projectNodeRows.value || []
  const currentIndex = currentProjectNode.value
    ? rows.findIndex((item) => (item.id || item.nodeName) === (currentProjectNode.value.id || currentProjectNode.value.nodeName))
    : -1
  if (currentIndex >= 0) {
    const nextPending = rows.slice(currentIndex + 1).find((item) => Number(item.status) === 0)
    if (nextPending) return nextPending
  }
  return rows.find((item) => Number(item.status) === 0) || null
})
const projectCurrentNodeText = computed(() => {
  const node = currentProjectNode.value
  if (!node) return '未维护'
  const status = projectNodeStatusText(node)
  return status && status !== '未维护' ? `${node.nodeName || '未命名节点'}（${status}）` : node.nodeName || '未命名节点'
})
const projectCurrentNodeTitle = computed(() => currentProjectNode.value?.nodeName || '未进入节点')
const projectDashboardProgress = computed(() =>
  Math.max(0, Math.min(100, Number(projectProgressSummary.value.progress || summary.value.progress || 0)))
)
const projectPlanDateText = computed(() => {
  const start = dateText(projectBaseInfo.value.startDate)
  const end = dateText(projectBaseInfo.value.endDate)
  if (start && end) return `${start} 至 ${end}`
  return end || start || '未维护'
})
const projectFocusNodeRows = computed(() => {
  const rows = projectNodeRows.value || []
  const picked = []
  const seen = new Set()
  const pushRow = (row) => {
    if (!row) return
    const key = String(row.id || row.nodeName || row.nodeType || '')
    if (!key || seen.has(key)) return
    seen.add(key)
    picked.push(row)
  }

  pushRow(currentProjectNode.value)
  pushRow(nextPendingProjectNode.value)
  rows.forEach((item) => {
    if (isProjectNodeOverdue(item) || [3, 4].includes(Number(item.status))) {
      pushRow(item)
    }
  })

  if (!picked.length) {
    rows.slice(0, 3).forEach((item) => pushRow(item))
  }

  return rows.filter((item) => seen.has(String(item.id || item.nodeName || item.nodeType || '')))
})
const projectRecentDesignChanges = computed(() => projectDesignChanges.value.slice(0, 3))
const projectRecentDelayAgreements = computed(() => projectDelayAgreements.value.slice(0, 3))
const moldPartItems = computed(() => children.value.filter((item) => item.type === 'part'))
const moldDownstreamCards = computed(() =>
  executionCardItems.value.filter((item) => ['outsource', 'trial', 'delivery', 'deliveryRisk', 'downstreamImpact'].includes(item.key))
)
const moldBlockingParts = computed(() =>
  moldPartItems.value
    .filter((item) => moldBlockingReason(item))
    .sort((a, b) => moldPartPriority(a) - moldPartPriority(b))
    .slice(0, 20)
)
const moldReadinessFlow = computed(() => {
  const ncBlockedCount = moldPartItems.value.filter((item) => item.ncProgramStatus === 'missing_program').length
  const materialBlockedCount = moldPartItems.value.filter((item) =>
    ['shortage', 'missing_bom', 'partial', 'blocked'].includes(item.materialStatus)
  ).length
  const abnormalCount = Number(summary.value.abnormalCount || 0)
  const pendingScheduleCount = Number(summary.value.pendingScheduleCount || 0)
  const pendingQualityCount = Number(summary.value.pendingQualityCount || 0)
  const downstreamBlockCount = moldDownstreamCards.value.filter((item) => ['danger', 'warning'].includes(item.statusType)).length
  return [
    readinessFlowNode(1, 'nc', 'NC', ncBlockedCount, ncBlockedCount ? `缺 NC ${ncBlockedCount} 件` : 'NC 已齐套'),
    readinessFlowNode(2, 'material', '物料', materialBlockedCount, materialBlockedCount ? `物料阻塞 ${materialBlockedCount} 件` : '物料已齐套'),
    readinessFlowNode(
      3,
      'part',
      '零件',
      moldPartNotDoneCount.value,
      moldPartNotDoneCount.value ? `未完工 ${moldPartNotDoneCount.value} 件` : '零件已闭环'
    ),
    readinessFlowNode(
      4,
      'workOrder',
      '工单',
      abnormalCount + pendingScheduleCount + pendingQualityCount,
      abnormalCount
        ? `异常 ${abnormalCount} 单`
        : pendingScheduleCount
          ? `待开工 ${pendingScheduleCount} 单`
          : pendingQualityCount
            ? `待质检 ${pendingQualityCount} 单`
            : '工单可控'
    ),
    readinessFlowNode(5, 'assembly', '组装', readinessHardBlockCount.value, readinessHardBlockCount.value ? '前置未齐套' : '可进入组装'),
    readinessFlowNode(6, 'trial', '试模', downstreamBlockCount, downstreamBlockCount ? '后段需关注' : '试模状态可控'),
    readinessFlowNode(7, 'delivery', '交付', downstreamBlockCount, downstreamBlockCount ? '交付风险需处理' : '交付状态可控')
  ]
})
const moldReadinessBlockedCount = computed(() => moldReadinessFlow.value.filter((item) => item.tone !== 'done').length)
const moldPartDoneCount = computed(() => moldPartItems.value.filter((item) => moldPartTone(item) === 'done').length)
const moldPartRunningCount = computed(() => moldPartItems.value.filter((item) => moldPartTone(item) === 'running').length)
const moldPartNotDoneCount = computed(() =>
  moldPartItems.value.filter((item) => !['done'].includes(moldPartTone(item))).length
)
const moldPartLanes = computed(() => {
  const laneDefs = [
    { key: 'danger', label: '缺 NC', tone: 'danger' },
    { key: 'warning', label: '缺料', tone: 'warning' },
    { key: 'unissued', label: '未下单', tone: 'unissued' },
    { key: 'pending', label: '待开工', tone: 'pending' },
    { key: 'running', label: '进行中', tone: 'running' },
    { key: 'quality', label: '待质检', tone: 'quality' },
    { key: 'done', label: '已完成', tone: 'done' }
  ]
  return laneDefs.map((lane) => ({
    ...lane,
    items: moldPartItems.value
      .filter((item) => moldPartTone(item) === lane.key)
      .sort((a, b) => String(a.label || a.no || '').localeCompare(String(b.label || b.no || ''), 'zh-Hans-CN'))
  }))
})
const readinessHardBlockCount = computed(() =>
  moldPartItems.value.filter((item) => ['danger', 'warning', 'unissued', 'pending', 'quality'].includes(moldPartTone(item))).length +
  Number(summary.value.abnormalCount || 0) +
  Number(summary.value.pendingScheduleCount || 0)
)
const moldGateConclusion = computed(() => {
  const downstreamWarnings = moldDownstreamCards.value.filter((item) => ['danger', 'warning'].includes(item.statusType))
  if (readinessHardBlockCount.value > 0) {
    const first = moldBlockingParts.value[0]
    const firstReason = first ? `，优先处理 ${first.label || first.no}：${moldBlockingReason(first)}` : ''
    return {
      statusLabel: '暂不能进入后段',
      statusType: 'warning',
      summary: `当前模具存在 ${readinessHardBlockCount.value} 个前置阻塞${firstReason}。`
    }
  }
  if (downstreamWarnings.length > 0) {
    return {
      statusLabel: '后段需关注',
      statusType: 'warning',
      summary: downstreamWarnings.map((item) => `${item.title}：${item.statusLabel}`).join('；')
    }
  }
  if (Number(summary.value.workOrderCount || 0) > 0 && Number(summary.value.progress || 0) >= 100) {
    return { statusLabel: '可进入试模/交付', statusType: 'success', summary: '当前模具齐套和工单闭环状态满足后段推进条件。' }
  }
  return { statusLabel: '推进中', statusType: 'primary', summary: '当前模具暂无硬阻塞，仍需关注零件和工单推进进度。' }
})
const moldConclusionMetrics = computed(() => [
  {
    key: 'readiness',
    label: '齐套结论',
    value: moldReadinessBlockedCount.value ? `${moldReadinessBlockedCount.value} 阻塞` : '已齐套',
    desc: driveReadinessTags.value.map((item) => `${item.label}${item.value}`).join(' / ') || '齐套状态待确认',
    tone: moldReadinessBlockedCount.value ? 'warning' : 'success'
  },
  {
    key: 'progress',
    label: '完成率',
    value: `${summary.value.progress || 0}%`,
    desc: `${summary.value.completedCount || 0}/${summary.value.workOrderCount || 0} 单闭环`,
    tone: Number(summary.value.progress || 0) >= 100 ? 'success' : 'primary'
  },
  {
    key: 'part',
    label: '零件',
    value: `${moldPartDoneCount.value}/${moldPartItems.value.length}`,
    desc: `${moldPartRunningCount.value} 件进行中`,
    tone: moldPartNotDoneCount.value ? 'warning' : 'success'
  },
  {
    key: 'downstream',
    label: '后段影响',
    value: moldDownstreamCards.value.find((item) => ['danger', 'warning'].includes(item.statusType))?.statusLabel || '可控',
    desc: moldDownstreamCards.value.map((item) => item.title).join(' / ') || '暂无后段数据',
    tone: moldDownstreamCards.value.some((item) => ['danger', 'warning'].includes(item.statusType)) ? 'warning' : 'success'
  }
])
const partConclusion = computed(() => {
  if (!isPartDetail.value) return { statusLabel: '未选择零件', statusType: 'info', summary: '' }
  const gate = partGatePass.value
  const blockText = partGateBlockReasons.value.join('、')
  const parts = []
  if (gate) {
    parts.push('当前零件具备下工单条件')
  } else {
    parts.push(`当前零件暂不具备下工单条件${blockText ? `，原因：${blockText}` : ''}`)
  }
  if (nodeInfo.value.ncProgramStatus) {
    parts.push(`NC：${formatNcReadinessText(nodeInfo.value) || '未确认'}`)
  }
  if (nodeInfo.value.materialStatus) {
    parts.push(`物料：${formatMaterialReadinessText(nodeInfo.value, 'part') || '未确认'}`)
  }
  parts.push(`工单 ${summary.value.workOrderCount || 0} 条，完成 ${summary.value.completedCount || 0} 条`)
  return {
    statusLabel: gate ? '可下工单' : partGateStatusLabel.value,
    statusType: gate ? 'success' : 'warning',
    summary: `${parts.join('，')}。`
  }
})
const partGateBlockReasons = computed(() => {
  const reasons = []
  if (Number(nodeInfo.value.bomCount || 0) <= 0) reasons.push('BOM未配置')
  if (!['ready', 'not_required'].includes(nodeInfo.value.ncProgramStatus)) reasons.push('NC待补齐')
  if (nodeInfo.value.materialStatus !== 'ready') reasons.push('物料待补齐')
  if (Number(nodeInfo.value.remainingQuantity || 0) <= 0) {
    reasons.push(Number(summary.value.workOrderCount || 0) > 0 ? '已无剩余可下数量' : '可下数量为0')
  }
  return reasons
})
const partGateStatusLabel = computed(() => {
  if (!partGateBlockReasons.value.length) return '待确认'
  return partGateBlockReasons.value[0]
})
const partGatePass = computed(() =>
  Number(nodeInfo.value.bomCount || 0) > 0 &&
  ['ready', 'not_required'].includes(nodeInfo.value.ncProgramStatus) &&
  nodeInfo.value.materialStatus === 'ready' &&
  Number(nodeInfo.value.remainingQuantity || 0) > 0
)
const partFlowNodes = computed(() => {
  const workOrderTotal = Number(summary.value.workOrderCount || 0)
  const inProgress = Number(summary.value.inProgressCount || 0)
  const completed = Number(summary.value.completedCount || 0)
  const pendingSchedule = Number(summary.value.pendingScheduleCount || 0)
  const pendingQuality = Number(summary.value.pendingQualityCount || 0)
  const abnormal = Number(summary.value.abnormalCount || 0)
  const scheduleDesc = workOrderTotal <= 0 ? '待生成工单' : pendingSchedule > 0 ? `待排产 ${pendingSchedule} 单` : '已排产'
  const scheduleStatus = workOrderTotal <= 0 ? 'pending' : pendingSchedule > 0 ? 'warning' : 'done'
  return [
    { index: 1, key: 'generate', label: '生成', desc: '生成工单', status: workOrderTotal > 0 ? 'done' : 'pending' },
    { index: 2, key: 'schedule', label: '排产', desc: scheduleDesc, status: scheduleStatus },
    { index: 3, key: 'pick', label: '领料', desc: executionDetail.value.materialIssue?.statusLabel || '领料状态', status: executionDetail.value.materialIssue?.statusType || 'info' },
    { index: 4, key: 'start', label: '开工', desc: inProgress > 0 ? `进行中 ${inProgress} 单` : '等待开工', status: inProgress > 0 ? 'running' : 'pending' },
    { index: 5, key: 'report', label: '报工', desc: executionDetail.value.reporting?.statusLabel || '报工状态', status: executionDetail.value.reporting?.statusType || 'info' },
    { index: 6, key: 'quality', label: '质检', desc: pendingQuality > 0 ? `待质检 ${pendingQuality} 单` : '质量放行中', status: pendingQuality > 0 ? 'warning' : completed > 0 ? 'done' : 'info' },
    { index: 7, key: 'complete', label: '完工', desc: abnormal > 0 ? `异常 ${abnormal} 单` : '已闭环', status: completed > 0 && abnormal === 0 ? 'done' : abnormal > 0 ? 'danger' : 'pending' }
  ]
})
const partConclusionTags = computed(() => [
  {
    key: 'nc',
    label: 'NC状态',
    value: formatNcReadinessText(nodeInfo.value) || '--',
    status: ncBadgeStatus(nodeInfo.value.ncProgramStatus || '')
  },
  {
    key: 'material',
    label: '物料状态',
    value: formatMaterialReadinessText(nodeInfo.value, 'part') || '--',
    status: materialBadgeStatus(nodeInfo.value, 'part')
  },
  {
    key: 'work',
    label: '工单状态',
    value: `${summary.value.workOrderCount || 0} 条`,
    status: summary.value.workOrderCount > 0 ? 'ready' : 'unknown'
  }
])
const partExecutionCards = computed(() =>
  executionCardItems.value.filter((item) => ['materialIssue', 'reporting', 'procedure', 'abnormal', 'outsource', 'deliveryRisk', 'downstreamImpact'].includes(item.key))
)
const contractRiskProjectCount = computed(() =>
  contractProjectItems.value.filter((item) => Number(item.abnormalCount || 0) > 0).length
)
const contractProjectChartItems = computed(() =>
  contractProjectItems.value.slice(0, 8).map((item) => ({
    name: item.label || item.no || item.name || '--',
    workOrderCount: Number(item.workOrderCount || 0),
    abnormalCount: Number(item.abnormalCount || 0),
    progress: Number(item.progress || 0),
    status: projectStatus(item)
  }))
)
const contractChartSeed = computed(() =>
  JSON.stringify({
    active: isContractDetail.value,
    stages: contractStageItems.value.map((item) => `${item.key}:${item.count}`),
    projects: contractProjectChartItems.value.map((item) => `${item.name}:${item.workOrderCount}:${item.abnormalCount}:${item.progress}:${item.status}`),
    riskTotal: riskTotal.value
  })
)
const contractDetailId = computed(() => {
  const rawId = nodeInfo.value.id || activeNode.value?.id
  const normalized = Number(rawId)
  return Number.isFinite(normalized) && normalized > 0 ? normalized : ''
})
const contractDetailAvailable = computed(() => Boolean(contractDetailId.value))
const projectDetailId = computed(() => {
  const rawId = nodeInfo.value.id || activeNode.value?.id || projectBaseInfo.value.id
  const normalized = Number(rawId)
  return Number.isFinite(normalized) && normalized > 0 ? normalized : ''
})
const projectDetailAvailable = computed(() => Boolean(projectDetailId.value))
const contractDeliveryRisk = computed(
  () => executionDetail.value.deliveryRisk || executionDetail.value.downstreamImpact || {}
)
const contractConclusionText = computed(() => {
  if (!isContractDetail.value) return ''
  const riskText =
    contractRiskProjectCount.value > 0 ? `${contractRiskProjectCount.value} 个项目存在风险` : '项目风险可控'
  const deliveryStatus = contractDeliveryRisk.value.statusLabel || ''
  const deliveryText = deliveryStatus === '风险可控' ? '交付暂无后段风险' : deliveryStatus || '交付风险待确认'
  return `当前合同包含 ${contractProjectItems.value.length} 个项目，${summary.value.workOrderCount || 0} 个工单，${riskText}，${deliveryText}。`
})
const projectConclusionText = computed(() => {
  if (!isProjectDetail.value) return ''
  const parts = [
    `当前项目关联 ${projectMoldItems.value.length} 套模具`,
    `项目节点完成 ${projectProgressSummary.value.completedNodes || 0}/${projectProgressSummary.value.totalNodes || 0}`
  ]
  if (currentProjectNode.value?.nodeName) {
    parts.push(`当前推进到${currentProjectNode.value.nodeName}`)
  }
  if (overdueProjectNodeCount.value > 0) {
    parts.push(`${overdueProjectNodeCount.value} 个节点已延期`)
  } else {
    parts.push('节点计划暂未发现延期')
  }
  if (projectDelayAgreements.value.length > 0) {
    parts.push(`延期协议 ${projectDelayAgreements.value.length} 条`)
  }
  if (projectDesignChanges.value.length > 0) {
    parts.push(`设变记录 ${projectDesignChanges.value.length} 条`)
  }
  if (Number(summary.value.abnormalCount || 0) > 0) {
    parts.push(`${summary.value.abnormalCount} 条异常工单需关注`)
  }
  return `${parts.join('，')}。`
})
const contractDeliveryDateText = computed(() => {
  if (!isContractDetail.value) return ''
  const earliest = dateText(nodeInfo.value.earliestDeliveryDate)
  const latest = dateText(nodeInfo.value.latestDeliveryDate)
  const dateRange = earliest && latest ? `${earliest} 至 ${latest}` : latest || earliest
  if (!dateRange) return '交付日期：未维护'
  const daysText = latest ? `  ${deliveryRemainingText(nodeInfo.value.latestDeliveryDate)}` : ''
  return `交付日期：${dateRange}${daysText}`
})
const contractDeliveryDateTone = computed(() => {
  const latest = parseDateValue(nodeInfo.value.latestDeliveryDate)
  if (!latest || !Number(summary.value.workOrderCount || 0)) return 'is-normal'
  if (Number(summary.value.progress || 0) >= 100) return 'is-done'
  const days = daysUntil(latest)
  if (days < 0) return 'is-danger'
  if (days <= 7) return 'is-warning'
  return 'is-normal'
})
const contractMetricItems = computed(() => [
  { key: 'project', label: '项目数', value: contractProjectItems.value.length, desc: '合同项目组合', tone: 'blue' },
  { key: 'progress', label: '完成率', value: `${summary.value.progress || 0}%`, desc: '项目工单闭环', tone: 'green' },
  {
    key: 'riskProject',
    label: '风险项目',
    value: contractRiskProjectCount.value,
    desc: '存在异常或阻塞',
    tone: contractRiskProjectCount.value > 0 ? 'red' : 'green'
  },
  {
    key: 'delivery',
    label: '交付风险',
    value: contractDeliveryRisk.value.statusLabel === '风险可控' ? '暂无交付风险' : contractDeliveryRisk.value.statusLabel || '待确认',
    desc: contractDeliveryRisk.value.title || '后段交付',
    tone: contractDeliveryRisk.value.statusType || 'blue'
  }
])
const contractStageItems = computed(() => {
  const projects = contractProjectItems.value
  const countByStatus = (status) => projects.filter((item) => projectStatus(item) === status).length
  return [
    {
      key: 'blocked',
      label: '异常阻塞',
      count: countByStatus('danger'),
      desc: '需优先处理',
      tone: 'danger'
    },
    {
      key: 'running',
      label: '推进中',
      count: countByStatus('running'),
      desc: '现场或计划执行',
      tone: 'running'
    },
    {
      key: 'pending',
      label: '未开始',
      count: countByStatus('pending'),
      desc: '待启动或待确认',
      tone: 'pending'
    },
    {
      key: 'done',
      label: '已完成',
      count: countByStatus('done'),
      desc: '项目工单闭环',
      tone: 'done'
    }
  ]
})
const nodeTypeText = computed(() => typeName(detail.value.nodeType || activeNode.value?.type))
const headTitle = computed(() => {
  const no = detail.value.nodeInfo?.no || activeNode.value?.no || activeNode.value?.label
  const name = detail.value.nodeInfo?.name || activeNode.value?.name || detail.value.nodeInfo?.contractNo
  if (!no && !name) return '请选择左侧追溯节点'
  return [no, name].filter(Boolean).join('  ')
})
const headSummaryText = computed(() => {
  if (!detail.value.nodeType && !activeNode.value) return '选择合同、项目、模具或零件后查看当前节点聚合状态。'
  if (isContractDetail.value) return contractConclusionText.value
  if (isProjectDetail.value) return projectConclusionText.value
  if (isMoldDetail.value) return moldGateConclusion.value.summary
  if (isPartDetail.value) return partConclusion.value.summary
  const parts = [`当前${nodeTypeText.value}`]
  parts.push(`${summary.value.workOrderCount || 0} 个工单`)
  parts.push(`已完成 ${summary.value.completedCount || 0} 个`)
  if (Number(summary.value.abnormalCount || 0) > 0) {
    parts.push(`${summary.value.abnormalCount} 个异常需处理`)
  } else {
    parts.push('暂无异常')
  }
  const riskCard = executionDetail.value.deliveryRisk || executionDetail.value.downstreamImpact
  if (riskCard?.statusLabel) {
    parts.push(riskCard.statusLabel)
  } else if (driveReadinessTags.value.length) {
    parts.push(driveReadinessTags.value.map((item) => `${item.label}${item.value}`).join('，'))
  }
  return `${parts.join('，')}。`
})
const headMetricItems = computed(() => {
  if (isContractDetail.value) return contractMetricItems.value
  if (isProjectDetail.value) {
    return [
      {
        key: 'projectProgress',
        label: '节点完成率',
        value: `${projectDashboardProgress.value}%`,
        tone: 'blue'
      },
      {
        key: 'currentNode',
        label: '当前节点',
        value: projectCurrentNodeTitle.value,
        tone: 'blue'
      },
      {
        key: 'molds',
        label: '关联模具',
        value: projectMoldItems.value.length,
        tone: 'green'
      },
      {
        key: 'changes',
        label: '设变/延期',
        value: `${projectDesignChanges.value.length} / ${projectDelayAgreements.value.length}`,
        tone: overdueProjectNodeCount.value > 0 || projectDelayAgreements.value.length > 0 ? 'amber' : 'blue'
      }
    ]
  }
  if (isMoldDetail.value) {
    return [
      {
        key: 'gate',
        label: '后段判断',
        value: moldGateConclusion.value.statusLabel,
        tone: moldGateConclusion.value.statusType === 'success' ? 'green' : moldGateConclusion.value.statusType === 'warning' ? 'amber' : 'blue'
      },
      {
        key: 'parts',
        label: '零件完成',
        value: `${moldPartDoneCount.value}/${moldPartItems.value.length}`,
        tone: moldPartNotDoneCount.value ? 'amber' : 'green'
      },
      {
        key: 'block',
        label: '阻塞零件',
        value: moldBlockingParts.value.length,
        tone: moldBlockingParts.value.length ? 'red' : 'green'
      },
      {
        key: 'progress',
        label: '工单完成率',
        value: `${summary.value.progress || 0}%`,
        tone: Number(summary.value.progress || 0) >= 100 ? 'green' : 'blue'
      },
      {
        key: 'workOrderStatus',
        label: '工单状态',
        value: statusItems.value.length ? `${statusItems.value.length} 类` : '暂无',
        tone: Number(summary.value.abnormalCount || 0) > 0 ? 'red' : 'blue',
        subItems: statusItems.value.map((item) => ({ label: item.label, value: item.count })).slice(0, 4)
      }
    ]
  }
  if (isPartDetail.value) {
    return [
      {
        key: 'gate',
        label: '下单判断',
        value: partConclusion.value.statusLabel,
        tone: partConclusion.value.statusType === 'success' ? 'green' : 'amber'
      },
      {
        key: 'nc',
        label: 'NC',
        value: formatNcReadinessText(nodeInfo.value) || '--',
        tone: ['ready', 'not_required'].includes(nodeInfo.value.ncProgramStatus) ? 'green' : 'amber'
      },
      {
        key: 'material',
        label: '物料',
        value: formatMaterialReadinessText(nodeInfo.value, 'part') || '--',
        tone: nodeInfo.value.materialStatus === 'ready' ? 'green' : 'amber'
      },
      {
        key: 'workOrder',
        label: '工单',
        value: summary.value.workOrderCount || 0,
        tone: summary.value.workOrderCount > 0 ? 'blue' : 'amber'
      }
    ]
  }
  const items = [
    { key: 'progress', label: '完成率', value: `${summary.value.progress || 0}%`, tone: 'green' },
    { key: 'orders', label: '工单', value: summary.value.workOrderCount || 0, tone: 'blue' },
    { key: 'risk', label: '异常', value: summary.value.abnormalCount || 0, tone: Number(summary.value.abnormalCount || 0) > 0 ? 'red' : 'blue' }
  ]
  const riskCard = executionDetail.value.deliveryRisk || executionDetail.value.downstreamImpact
  if (riskCard?.statusLabel) {
    items.push({
      key: 'deliveryRisk',
      label: riskCard.title || '风险',
      value: riskCard.statusLabel,
      tone: riskCard.statusType || 'blue'
    })
  } else if (driveReadinessTags.value[0]) {
    const readiness = driveReadinessTags.value[0]
    items.push({
      key: readiness.key,
      label: readiness.label,
      value: readiness.value,
      tone: readiness.status === 'shortage' ? 'amber' : readiness.status === 'ready' ? 'green' : 'blue'
    })
  }
  return items.slice(0, 4)
})
const treeSummary = computed(() => `${treeNodes.value.length} 个合同节点`)
const readinessTags = computed(() => {
  const tags = []
  if (detail.value.nodeType === 'part' && nodeInfo.value.ncProgramStatus) {
    tags.push({
      key: 'nc',
      label: 'NC齐套',
      value: ncReadinessText(nodeInfo.value),
      status: ncBadgeStatus(nodeInfo.value.ncProgramStatus)
    })
  }
  if (['part', 'mold'].includes(detail.value.nodeType) && nodeInfo.value.materialStatus) {
    const materialDesc =
      detail.value.nodeType === 'part' && Number(nodeInfo.value.bomCount || 0) > 0
        ? `${nodeInfo.value.materialStatusLabel || materialStatusLabel(nodeInfo.value.materialStatus)} / 缺料${nodeInfo.value.shortageItemCount || 0}项`
        : nodeInfo.value.materialStatusLabel || materialStatusLabel(nodeInfo.value.materialStatus)
    tags.push({
      key: 'material',
      label: '物料齐套',
      value: materialDesc,
      status: nodeInfo.value.materialStatus
    })
  }
  if (detail.value.nodeType === 'mold' && nodeInfo.value.partCompleteStatus) {
    tags.push({
      key: 'partComplete',
      label: '零件齐套',
      value: nodeInfo.value.partCompleteStatusLabel || '',
      status: nodeInfo.value.partCompleteStatus
    })
  }
  return tags
})
const readinessDisplayTags = computed(() => {
  const tags = []
  if (detail.value.nodeType === 'part' && nodeInfo.value.ncProgramStatus) {
    tags.push({
      key: 'nc',
      label: 'NC状态',
      value: ncReadinessText(nodeInfo.value),
      status: ncBadgeStatus(nodeInfo.value.ncProgramStatus)
    })
  }
  if (['part', 'mold'].includes(detail.value.nodeType) && nodeInfo.value.materialStatus) {
    tags.push({
      key: 'material',
      label: '物料状态',
      value: materialReadinessText(nodeInfo.value, detail.value.nodeType),
      status: nodeInfo.value.materialStatus
    })
  }
  if (detail.value.nodeType === 'mold' && nodeInfo.value.partCompleteStatus) {
    tags.push({
      key: 'partComplete',
      label: '零件状态',
      value: nodeInfo.value.partCompleteStatusLabel || '',
      status: nodeInfo.value.partCompleteStatus
    })
  }
  return tags
})
const metricItems = computed(() => [
  { key: 'total', label: '工单数', value: summary.value.workOrderCount || 0, desc: '当前节点范围', tone: 'blue' },
  { key: 'running', label: '执行中', value: summary.value.inProgressCount || 0, desc: '现场正在执行', tone: 'blue' },
  { key: 'risk', label: '异常', value: summary.value.abnormalCount || 0, desc: '需人工处理', tone: 'red' },
  { key: 'schedule', label: '待排产', value: summary.value.pendingScheduleCount || 0, desc: '计划未确认', tone: 'amber' },
  { key: 'quality', label: '待质检', value: summary.value.pendingQualityCount || 0, desc: '质量放行队列', tone: 'amber' }
])

function parseMissingNameList(value) {
  if (!value) return []
  if (Array.isArray(value)) return value.map((item) => String(item).trim()).filter(Boolean)
  const text = String(value).trim()
  if (!text) return []
  try {
    const parsed = JSON.parse(text)
    if (Array.isArray(parsed)) return parsed.map((item) => String(item).trim()).filter(Boolean)
  } catch (error) {
    // Keep plain text fallback.
  }
  return text
    .replace(/[\[\]"]/g, '')
    .split(/\s*,\s*/)
    .map((item) => item.trim())
    .filter(Boolean)
}

function rowsOf(response) {
  const data = responseData(response)
  if (Array.isArray(response?.rows)) return response.rows
  if (Array.isArray(data)) return data
  if (Array.isArray(data?.rows)) return data.rows
  return []
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const next = Number(value)
  return Number.isFinite(next) ? next : undefined
}

function cleanupReadinessText(value) {
  return String(value || '')
    .replace(/^缺少NC程序[:：]?/i, '')
    .replace(/^NC状态[:：]?/i, '')
    .trim()
}

function collectNcFaces(text = '', target, pattern) {
  let match = pattern.exec(text)
  while (match) {
    target.add(match[1])
    match = pattern.exec(text)
  }
}

function collectNcFacesFromGroup(text = '', target, pattern) {
  let match = pattern.exec(text)
  while (match) {
    String(match[1] || '')
      .split(/[,，、\s]+/)
      .map((item) => item.trim().replace(/面$/, ''))
      .filter((item) => /^[A-F]$/.test(item))
      .forEach((face) => target.add(face))
    match = pattern.exec(text)
  }
}

function buildNcFaceSummary(info = {}) {
  const missingNameText = parseMissingNameList(info.ncProgramMissingNames).join('、').toUpperCase()
  const messageText = String(info.ncProgramCheckMessage || '').toUpperCase()
  const missingFaces = new Set()
  const readyFaces = new Set()
  collectNcFaces(missingNameText, missingFaces, /(?:^|[^A-Z0-9])([A-F])(?=\d{3,4}(?:-|$))/g)
  collectNcFaces(messageText, missingFaces, /([A-F])(?=\s*面\s*(?:不齐套|缺失|缺少))/g)
  collectNcFaces(messageText, readyFaces, /([A-F])(?=\s*面\s*齐套)/g)
  collectNcFacesFromGroup(messageText, readyFaces, /已匹配[（(]([A-F,，、\s面]+)[）)]/g)
  collectNcFacesFromGroup(messageText, missingFaces, /缺(?:失|少)[（(]([A-F,，、\s面]+)[）)]/g)
  const faces = Array.from(new Set([...readyFaces, ...missingFaces])).sort()
  if (!faces.length) return info.ncProgramStatus === 'missing_program' ? 'NC不齐套' : ''
  return faces.map((face) => `${face}面${missingFaces.has(face) ? '不齐套' : '齐套'}`).join('，')
}

function formatNcReadinessText(info = {}) {
  const status = info.ncProgramStatus
  const label = info.ncProgramStatusLabel || ncStatusLabel(status)
  if (status === 'ready' || status === 'not_required') return '齐套'
  if (status === 'missing_program') {
    const faceSummary = buildNcFaceSummary(info)
    if (faceSummary) return faceSummary
    return cleanupReadinessText(info.ncProgramCheckMessage || label) || 'NC不齐套'
  }
  return cleanupReadinessText(label) || '--'
}

function formatMaterialReadinessText(info = {}, nodeType = '') {
  if (info.materialStatusLabel) return info.materialStatusLabel
  const status = info.materialStatus
  if (status === 'ready') return '齐套'
  if (status !== 'shortage') {
    if (nodeType === 'part' && Number(info.bomCount || 0) <= 0) return '未配置BOM'
    return info.materialStatusLabel || materialStatusLabel(status) || '未确认'
  }
  if (nodeType === 'part') {
    const shortageCount = Number(info.shortageItemCount || 0)
    const shortageQuantity = formatQuantity(info.totalShortageQuantity || 0)
    return shortageCount > 0 ? `缺失 ${shortageCount} 项 / 缺口 ${shortageQuantity}` : '缺料'
  }
  return info.materialStatusLabel || '缺料'
}

function materialBadgeStatus(info = {}, nodeType = '') {
  if (['shortage', 'partial', 'blocked'].includes(info.materialStatus)) return 'shortage'
  if (info.materialStatus === 'ready') return 'ready'
  if (info.materialStatus === 'missing_bom') return 'unknown'
  if (nodeType === 'part' && Number(info.bomCount || 0) <= 0) return 'unknown'
  return 'unknown'
}

function partReadinessStatusLabel(status) {
  return status === 'ready' ? '齐套' : status === 'shortage' ? '未齐套' : ''
}

const requirementCodeOptions = ['A', 'B', 'C', 'D', 'E', 'F']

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

function normalizeRequirementCode(value) {
  if (value === undefined || value === null || value === '') return undefined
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

function normalizeProgramName(value) {
  if (value === undefined || value === null) return undefined
  const text = String(value).trim()
  return text || undefined
}

function normalizeProgramNameList(value) {
  const source = Array.isArray(value) ? value : [value]
  return Array.from(new Set(source.map((item) => normalizeProgramName(item)).filter(Boolean)))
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
    reserveHours: num(face.reserveHours ?? face.reserve_hours),
    requiresProgramSheet: num(face.requiresProgramSheet ?? face.requires_program_sheet) ?? 0,
    programRequirementCode: normalizeRequirementCode(face.programRequirementCode ?? face.program_requirement_code) ?? faceCode,
    remark: face.remark
  }
}

function getFaceRows(row = {}) {
  const faces = Array.isArray(row.faces) ? row.faces : []
  return faces.map((item, index) => normalizeFaceRow(item, index))
}

function resolveFaceDetailMode(row = {}) {
  if (Number(row.requiresFaceDetail ?? row.requires_face_detail ?? 0) === 1) return 'required'
  if (Number(row.supportsFaceDetail ?? row.supports_face_detail ?? 0) === 1) return 'optional'
  return 'none'
}

function formatOperationFaceSummary(row = {}) {
  const faces = getFaceRows(row)
  if (faces.length) {
    return faces.map((item) => item.faceName || item.faceCode).filter(Boolean).join(' / ')
  }
  const mode = resolveFaceDetailMode(row)
  if (mode === 'required') return '待配置'
  if (mode === 'optional') return '可拆面'
  return '不拆面'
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
  if (explicitCodes.length) return explicitCodes
  const matchedCodes = getMatchedRequirementCodesForOperation(row)
  if (matchedCodes.length) {
    const requiredCodes = getConfiguredRequirementCodesForOperation(row)
    return requiredCodes.filter((code) => !matchedCodes.includes(code))
  }
  return getConfiguredRequirementCodesForOperation(row)
}

function getMissingProgramNamesForOperation(row = {}) {
  return normalizeProgramNameList(row.missingProgramNames ?? row.missing_program_names)
}

function getProgramSheetType(row = {}) {
  return row.programSheetType ?? row.program_sheet_type ?? 'nc_program'
}

function getProgramSheetLabel(row = {}) {
  const mapping = {
    nc_program: 'NC程序单',
    edm_program: '放电程序单',
    wire_program: '线切程序单',
    operation_sheet: '工序单'
  }
  return mapping[getProgramSheetType(row)] || '程序单'
}

function getProgramValidationLabel(row = {}) {
  if (Number(row.requiresProgramSheet || row.requires_program_sheet || 0) !== 1) return '不适用'
  const label = getProgramSheetLabel(row)
  const checkMode = row.programCheckMode ?? row.program_check_mode
  if (checkMode === 'by_operation_type') return `待上传${label}`
  if (getMissingProgramNamesForOperation(row).length || getMissingRequirementCodesForOperation(row).length) {
    return '缺NC程序'
  }
  const matchedCodes = getMatchedRequirementCodesForOperation(row)
  if (matchedCodes.length) return `已匹配${label}(${matchedCodes.join(',')})`
  return '待配置需求'
}

function getProgramValidationTone(row = {}) {
  if (Number(row.requiresProgramSheet || row.requires_program_sheet || 0) !== 1) return 'info'
  if ((row.programCheckMode ?? row.program_check_mode) === 'by_operation_type') return 'warning'
  if (getMissingRequirementCodesForOperation(row).length || getMissingProgramNamesForOperation(row).length) return 'danger'
  return getMatchedRequirementCodesForOperation(row).length ? 'success' : 'warning'
}

function partOperationKey(row = {}) {
  return row.processOperationId ?? row.process_operation_id ?? row.operationId ?? row.operation_id ?? row.sequence ?? row.operationNo
}

function createMockDemandTraceItems(row = {}, index = 0) {
  const day = String(8 + index).padStart(2, '0')
  const nextDay = String(9 + index).padStart(2, '0')
  const thirdDay = String(11 + index).padStart(2, '0')
  const fourthDay = String(12 + index).padStart(2, '0')
  const materialName = row.materialDisplay || row.materialName || '该物料'
  const quantityText = `${row.quantityText || '-'} ${row.unit || ''}`.trim()
  return [
    {
      key: 'purchase',
      label: '发起采购',
      time: `2026-05-${day} 09:20`,
      message: `已提交 ${materialName} 采购申请，申请数量 ${quantityText}`
    },
    {
      key: 'delivery',
      label: '安排发货',
      time: `2026-05-${nextDay} 14:35`,
      message: '供应商已确认交期，当前按计划发货'
    },
    {
      key: 'inbound',
      label: '到货入库',
      time: `2026-05-${thirdDay} 10:10`,
      message: '到货后完成收货检验并登记入库'
    },
    {
      key: 'allocation',
      label: '库存分配',
      time: `2026-05-${fourthDay} 16:40`,
      message: '已向当前零件分配可用库存，状态按假数据展示'
    }
  ]
}

function formatBroadcastTime(value) {
  if (!value) return '--'
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return '--'
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hour = String(date.getHours()).padStart(2, '0')
  const minute = String(date.getMinutes()).padStart(2, '0')
  return `${month}-${day} ${hour}:${minute}`
}

function resolvePartBroadcastBaseTime(row = {}, index = 0) {
  const target = parseDateValue(row.createdAt || row.expectedDate)
  if (target) return new Date(target.getTime() - 2 * 3600000)
  return new Date(Date.now() - (index + 2) * 86400000)
}

function buildPartBroadcastText(row = {}) {
  const partNo = nodeInfo.value.no || row.partNo || '--'
  const material = row.materialDisplay || row.materialName || row.materialCategoryLabel || '当前物料'
  return `${partNo} / ${material}`
}

function buildPartBroadcastMeta(step = {}, row = {}) {
  const orderNo = workOrders.value[0]?.orderNo || '--'
  if (['work_order', 'issue', 'report', 'complete', 'quality', 'return', 'supplement', 'archive'].includes(step.key)) {
    return orderNo
  }
  return `${row.quantityText || '-'} ${row.unit || ''}`.trim() || '--'
}

function statusColor(tone = 'info') {
  return DRIVE_STATUS_COLORS[tone] || DRIVE_STATUS_COLORS.info
}

function buildPartBroadcastActionRoute(step = {}, row = {}) {
  const firstWorkOrder = workOrders.value.find((item) => item?.id)
  const moldNo = nodeInfo.value.moldNo || row.moldNo || ''
  const partNo = nodeInfo.value.no || row.partNo || ''
  const baseQuery = {
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo } : {})
  }
  if (['purchase_request', 'purchase_order', 'accepted', 'delivery_notice'].includes(step.key)) {
    return { path: '/purchase/request', query: baseQuery }
  }
  if (['inbound', 'allocation'].includes(step.key)) {
    return { path: '/warehouse/inboundAllocation', query: baseQuery }
  }
  if (['issue', 'return', 'supplement'].includes(step.key)) {
    return { path: '/warehouse/materialCheck', query: baseQuery }
  }
  if (['report', 'complete'].includes(step.key)) {
    return firstWorkOrder?.id
      ? { path: `/production/workOrder-execution/index/${firstWorkOrder.id}`, query: {} }
      : { path: '/production/procedureWorkReport/index', query: baseQuery }
  }
  if (step.key === 'quality') {
    return { path: '/production/partCheck/index', query: baseQuery }
  }
  if (step.key === 'work_order') {
    return firstWorkOrder?.id
      ? { path: `/production/workOrder-execution/index/${firstWorkOrder.id}`, query: {} }
      : { path: '/production/workOrder-workspace/index', query: baseQuery }
  }
  return null
}

function buildPartBroadcastSourceItems() {
  const rows = partMaterialDemandRows.value.length ? partMaterialDemandRows.value.slice(0, 2) : [{}]
  const items = rows.flatMap((row, rowIndex) => {
    const baseTime = resolvePartBroadcastBaseTime(row, rowIndex)
    const text = buildPartBroadcastText(row)
    return PART_BROADCAST_STEPS.map((step, stepIndex) => {
      const time = new Date(baseTime.getTime() + (step.offsetHours + rowIndex * 6 + stepIndex * 0.2) * 3600000)
      return {
        key: `${row.rowKey || nodeInfo.value.no || 'part'}-${step.key}-${rowIndex}`,
        sortTime: time.getTime(),
        time: formatBroadcastTime(time),
        operator: step.operator,
        action: step.label,
        text,
        meta: buildPartBroadcastMeta(step, row),
        color: statusColor(step.tone),
        tone: step.tone,
        actionRoute: buildPartBroadcastActionRoute(step, row)
      }
    })
  })
  return items
    .sort((left, right) => right.sortTime - left.sortTime)
    .slice(0, 28)
}

function circularPartBroadcastItems() {
  const items = partBroadcastSourceItems.value
  return items.map((item, index) => ({
    ...item,
    renderKey: `${item.key}-${index}`
  }))
}

async function refreshPartBroadcast() {
  const sourceItems = buildPartBroadcastSourceItems()
  partBroadcastSourceItems.value = sourceItems.length
    ? sourceItems
    : [{ key: 'empty', time: '--', operator: '系统', action: '暂无播报', text: '当前零件', meta: '--', color: '#409eff' }]
  partBroadcastItems.value = circularPartBroadcastItems()
  partBroadcastTransition.value = false
  partBroadcastOffset.value = 0
  partBroadcastManualOffset.value = 0
  if (partBroadcastViewportRef.value) {
    partBroadcastViewportRef.value.scrollTop = 0
  }
  await nextTick()
  syncPartBroadcastPanelHeight()
  restartPartBroadcast()
}

function restartPartBroadcast() {
  stopPartBroadcast()
  if (partBroadcastSourceItems.value.length <= 1) return
  partBroadcastTimer = window.setInterval(rollPartBroadcastOnce, 2600)
}

function rollPartBroadcastOnce() {
  if (partBroadcastPaused.value || partBroadcastTransition.value || partBroadcastSourceItems.value.length <= 1) return
  const list = partBroadcastListRef.value
  const firstItem = list?.firstElementChild
  if (!list || !firstItem) return
  const styles = window.getComputedStyle(list)
  const gap = parseFloat(styles.rowGap || styles.gap || '0') || 0
  partBroadcastTransition.value = true
  partBroadcastOffset.value = firstItem.getBoundingClientRect().height + gap
  partBroadcastResetTimer = window.setTimeout(() => {
    const [first, ...rest] = partBroadcastSourceItems.value
    partBroadcastSourceItems.value = [...rest, first]
    partBroadcastItems.value = circularPartBroadcastItems()
    partBroadcastTransition.value = false
    partBroadcastOffset.value = 0
  }, 460)
}

function stopPartBroadcast() {
  if (partBroadcastTimer) {
    window.clearInterval(partBroadcastTimer)
    partBroadcastTimer = null
  }
  if (partBroadcastResetTimer) {
    window.clearTimeout(partBroadcastResetTimer)
    partBroadcastResetTimer = null
  }
  if (partBroadcastResumeTimer) {
    window.clearTimeout(partBroadcastResumeTimer)
    partBroadcastResumeTimer = null
  }
  partBroadcastTransition.value = false
  partBroadcastOffset.value = 0
}

function pausePartBroadcast() {
  partBroadcastPaused.value = true
  stopPartBroadcast()
}

function resumePartBroadcast(delay = 0) {
  if (partBroadcastResumeTimer) {
    window.clearTimeout(partBroadcastResumeTimer)
    partBroadcastResumeTimer = null
  }
  partBroadcastResumeTimer = window.setTimeout(() => {
    partBroadcastPaused.value = false
    partBroadcastResumeTimer = null
    restartPartBroadcast()
  }, Math.max(0, delay))
}

function handlePartBroadcastMouseEnter() {
  pausePartBroadcast()
}

function handlePartBroadcastMouseLeave() {
  resumePartBroadcast(200)
}

function handlePartBroadcastWheel(event) {
  const viewport = partBroadcastViewportRef.value
  if (!viewport) return
  event.preventDefault()
  pausePartBroadcast()
  const maxScroll = Math.max(0, viewport.scrollHeight - viewport.clientHeight)
  const nextOffset = Math.max(0, Math.min(maxScroll, partBroadcastManualOffset.value + event.deltaY))
  partBroadcastManualOffset.value = nextOffset
  viewport.scrollTop = nextOffset
  resumePartBroadcast(1200)
}

function syncPartBroadcastPanelHeight() {
  if (!isPartDetail.value) {
    partBroadcastPanelHeight.value = ''
    return
  }
  const demandHeight = partDemandPanelRef.value?.offsetHeight
  partBroadcastPanelHeight.value = demandHeight && demandHeight > 0 ? `${demandHeight}px` : ''
}

function mountPartDemandPanelResizeObserver() {
  if (typeof ResizeObserver === 'undefined' || partDemandPanelResizeObserver || !partDemandPanelRef.value) return
  partDemandPanelResizeObserver = new ResizeObserver(() => {
    syncPartBroadcastPanelHeight()
  })
  partDemandPanelResizeObserver.observe(partDemandPanelRef.value)
}

function unmountPartDemandPanelResizeObserver() {
  partDemandPanelResizeObserver?.disconnect()
  partDemandPanelResizeObserver = null
}

function demandTypeClass(label) {
  const text = String(label || '').trim()
  if (text === '共料板') return 'is-shared'
  if (text === '独占料' || text === '独料板') return 'is-exclusive'
  return 'is-standard'
}

function partTraceBoardTypeLabel(row = {}) {
  return String(row.demandTypeLabel || '').trim() === '共料板' ? '共料板' : '独料板'
}

function formatRecordTime(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '--'
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false
  })
}

function parseDateValue(value) {
  if (!value) return null
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

function dateText(value) {
  const date = parseDateValue(value)
  if (!date) return ''
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function workOrderDateText(value) {
  const date = parseDateValue(value)
  if (!date) return '--'
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hour = String(date.getHours()).padStart(2, '0')
  const minute = String(date.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day} ${hour}:${minute}`
}

function workOrderQuantityText(value) {
  const quantity = Number(value)
  if (!Number.isFinite(quantity)) return '--'
  return Number.isInteger(quantity) ? String(quantity) : String(Number(quantity.toFixed(3)))
}

function workOrderStatusClass(status) {
  return `is-${workOrderStatusTone(status)}`
}

function workOrderStatusTone(status) {
  const normalized = Number(status)
  if (normalized === 3) return 'success'
  if (normalized === 1) return 'running'
  if (normalized === 2) return 'warning'
  if (normalized === 5) return 'quality'
  if (normalized === 4) return 'danger'
  return 'info'
}

function workOrderAbnormalLabel(row = {}) {
  const rescheduleStatus = Number(row.rescheduleRequestStatus || row.reschedule_request_status || 0)
  if (rescheduleStatus === 1) return '申请重排'
  if (rescheduleStatus === 2) return '已重排'
  const abnormalStatus = Number(row.abnormalStatus || row.abnormal_status || 0)
  return ({ 1: '异常挂起', 2: '已整修', 3: '设变影响', 4: '申请重排' }[abnormalStatus] || '正常')
}

function workOrderAbnormalClass(row = {}) {
  const label = workOrderAbnormalLabel(row)
  if (label === '正常') return 'is-success'
  if (label === '申请重排') return 'is-warning'
  if (label === '已重排') return 'is-info'
  return 'is-danger'
}

function startOfDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate())
}

function daysUntil(value) {
  const target = value instanceof Date ? value : parseDateValue(value)
  if (!target) return 0
  return Math.ceil((startOfDay(target).getTime() - startOfDay(new Date()).getTime()) / 86400000)
}

function deliveryRemainingText(value) {
  const days = daysUntil(value)
  if (days > 0) return `距最晚交付 ${days} 天`
  if (days === 0) return '今日最晚交付'
  return `已超期 ${Math.abs(days)} 天`
}

function stageStatusLabel(status) {
  if (status === 'warning') return '待处理'
  if (status === 'primary') return '处理中'
  if (status === 'success') return '已齐套'
  return '待确认'
}

const executionDetail = computed(() => detail.value.execution || {})
const driveTreeSummary = computed(() => `${treeNodes.value.length} 个合同节点`)
const driveReadinessTags = computed(() => {
  const tags = []
  if (detail.value.nodeType === 'part' && nodeInfo.value.ncProgramStatus) {
    tags.push({
      key: 'nc',
      label: 'NC状态',
      value: formatNcReadinessText(nodeInfo.value),
      status: ncBadgeStatus(nodeInfo.value.ncProgramStatus)
    })
  }
  if (['part', 'mold'].includes(detail.value.nodeType)) {
    tags.push({
      key: 'material',
      label: '物料状态',
      value: formatMaterialReadinessText(nodeInfo.value, detail.value.nodeType),
      status: materialBadgeStatus(nodeInfo.value, detail.value.nodeType)
    })
  }
  if (detail.value.nodeType === 'mold' && nodeInfo.value.partCompleteStatus) {
    tags.push({
      key: 'partComplete',
      label: '零件状态',
      value: nodeInfo.value.partCompleteStatusLabel || partReadinessStatusLabel(nodeInfo.value.partCompleteStatus),
      status: nodeInfo.value.partCompleteStatus === 'ready' ? 'ready' : 'shortage'
    })
  }
  return tags
})
const executionStage = computed(() => executionDetail.value.currentStage || {})
const executionCardItems = computed(() => {
  const cards = []
  if (driveReadinessTags.value.length) {
    const status =
      driveReadinessTags.value.some((item) => item.status === 'shortage')
        ? 'warning'
        : driveReadinessTags.value.some((item) => item.status === 'running')
          ? 'primary'
          : 'success'
    cards.push({
      key: 'readiness',
      title: '齐套状态',
      statusLabel: stageStatusLabel(status),
      statusType: status,
      summary: driveReadinessTags.value.map((item) => `${item.label}：${item.value}`).join('；'),
      metrics: []
    })
  }
  ;['deliveryRisk', 'downstreamImpact', 'outsource', 'trial', 'delivery', 'materialIssue', 'reporting', 'procedure', 'abnormal'].forEach((key) => {
    const item = executionDetail.value[key]
    if (!item?.title) return
    cards.push({
      key,
      title: item.title,
      statusLabel: item.statusLabel || '--',
      statusType: item.statusType || 'info',
      summary: item.summary || '--',
      metrics: Array.isArray(item.metrics) ? item.metrics : [],
      action: item.action || null
    })
  })
  return cards
})
const executionRecordItems = computed(() => executionDetail.value.records || [])

function getExecutionMiniChartItems(item = {}) {
  if (!['deliveryRisk', 'materialIssue', 'reporting', 'procedure', 'abnormal'].includes(item.key)) return []
  return (item.metrics || [])
    .map((metric) => ({
      label: metric.label || '--',
      value: Number(metric.value || 0)
    }))
    .filter((metric) => Number.isFinite(metric.value))
}

function executionMetricPercent(metric = {}, metrics = []) {
  const value = Number(metric.value || 0)
  const max = Math.max(...metrics.map((item) => Number(item.value || 0)).filter((item) => Number.isFinite(item)), 0)
  if (!max || !Number.isFinite(value)) return 0
  return Math.max(4, Math.min(100, Math.round((value / max) * 100)))
}

function driveThemeColor(name, fallback) {
  const target = document.querySelector('.drive-page') || document.documentElement
  const value = window.getComputedStyle(target).getPropertyValue(name).trim()
  return value || fallback
}

function driveChartTheme() {
  return {
    card: driveThemeColor('--drive-card', '#ffffff'),
    text: driveThemeColor('--drive-text', '#163253'),
    muted: driveThemeColor('--drive-muted', '#6e86a3'),
    line: driveThemeColor('--drive-line', '#dbe5f2'),
    lineSoft: driveThemeColor('--drive-line-soft', '#eaf1f8'),
    chartTrack: driveThemeColor('--drive-chart-track', '#edf3f9'),
    chartTool: driveThemeColor('--drive-chart-tool', '#7f9fc9'),
    blue: driveThemeColor('--drive-blue', '#409eff')
  }
}

function startDriveThemeWatcher() {
  stopDriveThemeWatcher()
  driveThemeObserver = new MutationObserver(() => {
    window.requestAnimationFrame(renderContractCharts)
  })
  driveThemeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
}

function stopDriveThemeWatcher() {
  if (!driveThemeObserver) return
  driveThemeObserver.disconnect()
  driveThemeObserver = null
}

function contractStatusChartOption() {
  return statusBarOption(
    contractStageItems.value.map((item) => ({
      label: item.label,
      value: Number(item.count || 0),
      tone: item.tone === 'danger' ? 'danger' : item.tone
    })),
    '项目状态分布'
  )
}

function contractProjectChartOption() {
  const items = contractProjectChartItems.value
  return baseLineOption({
    title: '项目工单与异常',
    subtext: '',
    noSubtext: true,
    boundaryGap: true,
    labels: items.map((item) => item.name),
    legend: ['工单', '异常'],
    colors: ['#58b7ff', '#f56c6c'],
    series: [
      {
        name: '工单',
        type: 'bar',
        barMaxWidth: 28,
        data: items.map((item) => item.workOrderCount),
        itemStyle: { borderRadius: [5, 5, 0, 0] }
      },
      {
        name: '异常',
        type: 'bar',
        barMaxWidth: 28,
        data: items.map((item) => item.abnormalCount),
        itemStyle: { borderRadius: [5, 5, 0, 0] }
      }
    ]
  })
}

function baseLineOption({
  title,
  subtext,
  legend,
  colors,
  series,
  labels = [],
  yFormatter = '{value}',
  yMax = null,
  noSubtext = false,
  boundaryGap = false
}) {
  const theme = driveChartTheme()
  return {
    color: colors,
    animation: true,
    animationDuration: 700,
    animationDurationUpdate: 500,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    title: {
      text: title,
      subtext,
      left: 'center',
      top: 2,
      textStyle: { color: theme.text, fontSize: 16, fontWeight: 700 },
      subtextStyle: { color: theme.muted, fontSize: 10, lineHeight: noSubtext ? 0 : 14 }
    },
    tooltip: { trigger: 'axis' },
    toolbox: {
      show: true,
      top: 0,
      right: 6,
      itemSize: 14,
      itemGap: 10,
      iconStyle: { borderColor: theme.chartTool },
      emphasis: { iconStyle: { borderColor: theme.blue } },
      feature: {
        dataView: { readOnly: true },
        myRefresh: {
          show: true,
          title: '刷新',
          icon: 'path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6',
          onclick: () => refreshContractChartById('contractStatusChart')
        },
        saveAsImage: {}
      }
    },
    legend: {
      data: legend,
      top: 4,
      left: 8,
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: theme.text, fontSize: 11 }
    },
    grid: {
      containLabel: true,
      left: 2,
      right: 8,
      top: noSubtext ? 32 : 44,
      bottom: 4
    },
    xAxis: {
      type: 'category',
      boundaryGap,
      data: labels,
      axisLine: { lineStyle: { color: theme.line } },
      axisTick: { show: false },
      axisLabel: {
        color: theme.text,
        fontSize: 11,
        margin: 6,
        interval: 0,
        hideOverlap: false,
        showMinLabel: true,
        showMaxLabel: true
      }
    },
    yAxis: {
      type: 'value',
      max: yMax,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: theme.lineSoft } },
      axisLabel: { color: theme.text, fontSize: 11, margin: 8, formatter: yFormatter }
    },
    series
  }
}

function statusBarOption(rows = [], title = '工单状态分布') {
  const theme = driveChartTheme()
  const statusRows = rows.map((item) => ({
    label: item.label || '--',
    value: Number(item.value || 0),
    color: chartToneColor(item.tone)
  }))
  return {
    animation: true,
    animationDuration: 700,
    animationDurationUpdate: 500,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    title: {
      text: title,
      left: 'center',
      top: 0,
      textStyle: { color: theme.text, fontSize: 16, fontWeight: 700 }
    },
    graphic: [
      {
        type: 'group',
        left: 8,
        top: 10,
        children: [
          { type: 'circle', shape: { cx: 5, cy: 6, r: 4 }, style: { fill: '#4a98f0' } },
          { type: 'text', left: 14, top: 0, style: { text: '计划执行', fill: theme.text, fontSize: 11, textVerticalAlign: 'middle' } },
          { type: 'circle', left: 64, shape: { cx: 5, cy: 6, r: 4 }, style: { fill: '#eba73a' } },
          { type: 'text', left: 78, top: 0, style: { text: '待处理', fill: theme.text, fontSize: 11, textVerticalAlign: 'middle' } },
          { type: 'circle', left: 128, shape: { cx: 5, cy: 6, r: 4 }, style: { fill: '#f56c6c' } },
          { type: 'text', left: 142, top: 0, style: { text: '异常阻塞', fill: theme.text, fontSize: 11, textVerticalAlign: 'middle' } }
        ]
      }
    ],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    toolbox: {
      show: true,
      top: 4,
      right: 6,
      itemSize: 14,
      itemGap: 10,
      iconStyle: { borderColor: theme.chartTool },
      emphasis: { iconStyle: { borderColor: theme.blue } },
      feature: {
        dataView: { readOnly: true },
        myRefresh: {
          show: true,
          title: '刷新',
          icon: 'path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6',
          onclick: () => refreshContractChartById('contractProjectChart')
        },
        saveAsImage: {}
      }
    },
    grid: { containLabel: true, left: 2, right: 18, top: 30, bottom: 4 },
    xAxis: {
      type: 'value',
      max: 100,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { show: false },
      splitLine: { show: false }
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: statusRows.map((item) => item.label),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: theme.text, fontSize: 11, fontWeight: 500, margin: 10 }
    },
    series: [
      {
        name: '工单数量',
        type: 'bar',
        clip: false,
        data: statusRows.map((item) => ({ value: item.value, itemStyle: { color: item.color } })),
        barWidth: 12,
        showBackground: true,
        backgroundStyle: { color: theme.chartTrack, borderRadius: 999 },
        itemStyle: { borderRadius: 999 },
        label: {
          show: true,
          position: 'right',
          color: theme.text,
          fontSize: 11,
          fontWeight: 600,
          distance: 12
        }
      }
    ]
  }
}

function chartToneColor(tone) {
  const normalized = tone === 'running' ? 'primary' : tone === 'done' ? 'success' : tone === 'pending' ? 'info' : tone
  const map = { primary: '#4a98f0', success: '#2bb673', warning: '#eba73a', danger: '#f56c6c', info: '#909399' }
  return map[normalized] || '#4a98f0'
}

function renderContractCharts() {
  if (!isContractDetail.value) {
    disposeContractCharts()
    return
  }
  const chartConfigs = [
    { key: 'contractStatusChart', el: contractStatusChartRef.value, option: contractStatusChartOption },
    { key: 'contractProjectChart', el: contractProjectChartRef.value, option: contractProjectChartOption }
  ]
  chartConfigs.forEach((config) => {
    if (!config.el) return
    const chart = contractChartInstances.get(config.key) || echarts.init(config.el, null, { renderer: 'canvas' })
    contractChartInstances.set(config.key, chart)
    chart.setOption(config.option(), true)
    chart.resize()
  })
}

function resizeContractCharts() {
  contractChartInstances.forEach((chart) => chart.resize())
}

function refreshContractChartById(chartId) {
  const chart = contractChartInstances.get(chartId)
  if (!chart) return
  if (chartId === 'contractStatusChart') {
    chart.clear()
    chart.setOption(contractStatusChartOption(), true)
    return
  }
  if (chartId === 'contractProjectChart') {
    chart.clear()
    chart.setOption(contractProjectChartOption(), true)
  }
}

function disposeContractCharts() {
  contractChartInstances.forEach((chart) => chart.dispose())
  contractChartInstances.clear()
}

watch(
  partBroadcastSeedKey,
  () => {
    void refreshPartBroadcast()
  },
  { immediate: true }
)

watch(
  contractChartSeed,
  async () => {
    await nextTick()
    renderContractCharts()
  },
  { immediate: true }
)

watch(
  () => isPartDetail.value,
  async (value) => {
    if (!value) {
      partBroadcastPanelHeight.value = ''
      unmountPartDemandPanelResizeObserver()
      return
    }
    await nextTick()
    mountPartDemandPanelResizeObserver()
    syncPartBroadcastPanelHeight()
  },
  { immediate: true }
)

onMounted(() => {
  cleanupVisualScreenPageClass()
  startDriveThemeWatcher()
  restoreDriveMemory()
  window.addEventListener('resize', syncPartBroadcastPanelHeight)
  window.addEventListener('resize', resizeContractCharts)
  reload()
})

onActivated(() => {
  cleanupVisualScreenPageClass()
  void refreshPartBroadcast()
  void nextTick(() => {
    mountPartDemandPanelResizeObserver()
    syncPartBroadcastPanelHeight()
    renderContractCharts()
  })
})

onDeactivated(() => {
  rememberDriveState()
  stopPartBroadcast()
  unmountPartDemandPanelResizeObserver()
  disposeContractCharts()
  cleanupVisualScreenPageClass()
})

onBeforeUnmount(() => {
  rememberDriveState()
  if (treeScrollSaveTimer) {
    window.clearTimeout(treeScrollSaveTimer)
    treeScrollSaveTimer = null
  }
  stopPartBroadcast()
  stopDriveThemeWatcher()
  unmountPartDemandPanelResizeObserver()
  disposeContractCharts()
  window.removeEventListener('resize', syncPartBroadcastPanelHeight)
  window.removeEventListener('resize', resizeContractCharts)
  cleanupVisualScreenPageClass()
})

function cleanupVisualScreenPageClass() {
  document.documentElement.classList.remove('visual-screen-page', 'visual-screen-show-mode', 'visual-screen-drive-mode', 'production-visual-screen-page')
  document.body.classList.remove('visual-screen-page', 'visual-screen-show-mode', 'visual-screen-drive-mode', 'production-visual-screen-page')
  document.querySelector('.app-main')?.classList.remove(
    'visual-screen-app-main',
    'visual-screen-show-mode',
    'visual-screen-drive-mode',
    'production-visual-screen-app-main'
  )
}

async function reload() {
  detailCache.clear()
  projectViewCache.clear()
  partViewCache.clear()
  projectView.value = createEmptyProjectView()
  partView.value = createEmptyPartView()
  await loadTree()
}

async function loadTree() {
  loadingTree.value = true
  try {
    const response = await getProductionDriveCascadeTree()
    const data = responseData(response)
    treeNodes.value = data.contracts || []
    const restoredNode = activeNode.value?.key ? findTreeNodeByKey(treeNodes.value, activeNode.value.key) : null
    if (restoredNode) {
      activeNode.value = restoredNode
      expandTreePath(restoredNode.key)
      rememberDriveState()
      await loadDetail(restoredNode)
      restoreTreeScrollPosition()
    } else if (treeNodes.value.length) {
      await handleNodeSelect(treeNodes.value[0], { remember: false })
    }
  } finally {
    loadingTree.value = false
  }
}

async function handleNodeSelect(node, options = {}) {
  if (!node || (activeNode.value?.key === node.key && !loadingDetail.value)) return
  activeNode.value = node
  expandTreePath(node.key)
  if (options.remember !== false) {
    rememberDriveState()
  }
  await loadDetail(node)
}

function handleTreeToggle(node, forceExpanded) {
  if (!node?.key) return
  const nextKeys = new Set(expandedTreeKeys.value)
  const shouldExpand = forceExpanded === true || (forceExpanded !== false && !nextKeys.has(node.key))
  if (shouldExpand) {
    nextKeys.add(node.key)
  } else {
    nextKeys.delete(node.key)
  }
  expandedTreeKeys.value = nextKeys
  rememberDriveState()
}

function handleTreeScroll() {
  if (treeScrollSaveTimer) {
    window.clearTimeout(treeScrollSaveTimer)
  }
  treeScrollSaveTimer = window.setTimeout(() => {
    rememberDriveState()
  }, 120)
}

function restoreDriveMemory() {
  const memory = readDriveMemory()
  expandedTreeKeys.value = new Set(Array.isArray(memory.expandedKeys) ? memory.expandedKeys : [])
  if (memory.activeKey) {
    activeNode.value = { key: memory.activeKey }
  }
}

function rememberDriveState() {
  const scrollTop = treeScrollRef.value?.scrollTop ?? readDriveMemory().scrollTop ?? 0
  writeDriveMemory({
    activeKey: activeNode.value?.key || '',
    expandedKeys: Array.from(expandedTreeKeys.value),
    scrollTop
  })
}

function restoreTreeScrollPosition() {
  const memory = readDriveMemory()
  window.requestAnimationFrame(() => {
    if (treeScrollRef.value && Number.isFinite(Number(memory.scrollTop))) {
      treeScrollRef.value.scrollTop = Number(memory.scrollTop)
    }
  })
}

function readDriveMemory() {
  if (typeof sessionStorage === 'undefined') return {}
  try {
    return JSON.parse(sessionStorage.getItem(DRIVE_MEMORY_KEY) || '{}') || {}
  } catch (error) {
    return {}
  }
}

function writeDriveMemory(value = {}) {
  if (typeof sessionStorage === 'undefined') return
  sessionStorage.setItem(DRIVE_MEMORY_KEY, JSON.stringify(value))
}

function findTreeNodeByKey(nodes = [], key = '') {
  if (!key) return null
  for (const node of nodes) {
    if (node.key === key) return node
    const matched = findTreeNodeByKey(node.children || [], key)
    if (matched) return matched
  }
  return null
}

function findTreePathByKey(nodes = [], key = '', path = []) {
  if (!key) return []
  for (const node of nodes) {
    const nextPath = [...path, node]
    if (node.key === key) return nextPath
    const matched = findTreePathByKey(node.children || [], key, nextPath)
    if (matched.length) return matched
  }
  return []
}

function expandTreePath(key = '') {
  const path = findTreePathByKey(treeNodes.value, key)
  if (!path.length) return
  const nextKeys = new Set(expandedTreeKeys.value)
  path.slice(0, -1).forEach((node) => {
    if ((node.children || []).length) {
      nextKeys.add(node.key)
    }
  })
  expandedTreeKeys.value = nextKeys
}

async function loadDetail(node) {
  if (!node) return
  const cacheKey = nodeKey(node)
  const cachedDetail = detailCache.get(cacheKey)
  if (cachedDetail) {
    detailRequestSeq += 1
    loadingDetail.value = false
    detail.value = cachedDetail
    syncProjectView(cachedDetail)
    syncPartView(cachedDetail)
    return
  }
  const requestSeq = ++detailRequestSeq
  loadingDetail.value = true
  const pendingDetail = createPendingDetailFromNode(node)
  detail.value = pendingDetail
  syncProjectView(pendingDetail)
  syncPartView(pendingDetail)
  try {
    const response = await getProductionDriveNodeDetail({
      node_type: node.type,
      node_id: node.id || undefined,
      node_no: node.no || node.label || undefined
    })
    if (requestSeq !== detailRequestSeq || nodeKey(activeNode.value) !== cacheKey) return
    const nextDetail = responseData(response)
    detailCache.set(cacheKey, nextDetail)
    detail.value = nextDetail
    syncProjectView(nextDetail)
    syncPartView(nextDetail)
  } catch (error) {
    if (requestSeq === detailRequestSeq) {
      console.error('获取生产驾驶节点详情失败:', error)
    }
  } finally {
    if (requestSeq === detailRequestSeq) {
      loadingDetail.value = false
    }
  }
}

function createPendingDetailFromNode(node = {}) {
  return {
    nodeType: node.type || '',
    nodeInfo: {
      id: node.id,
      no: node.no || node.label || '',
      name: node.name || '',
      moldNo: node.moldNo || '',
      ncProgramStatus: node.ncProgramStatus || '',
      ncProgramStatusLabel: node.ncProgramStatusLabel || '',
      ncProgramCheckMessage: node.ncProgramCheckMessage || '',
      ncProgramMissingNames: node.ncProgramMissingNames || '',
      materialStatus: node.materialStatus || '',
      materialStatusLabel: node.materialStatusLabel || '',
      bomCount: Number(node.bomCount || 0),
      shortageItemCount: Number(node.shortageItemCount || 0),
      totalShortageQuantity: Number(node.totalShortageQuantity || 0),
      simulatedPlanQuantity: Number(node.simulatedPlanQuantity || 0),
      remainingQuantity: Number(node.remainingQuantity || 0),
      partCompleteStatus: node.partCompleteStatus || '',
      partCompleteStatusLabel: node.partCompleteStatusLabel || '',
      selectablePartCount: Number(node.selectablePartCount || 0),
      blockedPartCount: Number(node.blockedPartCount || 0)
    },
    summary: {
      workOrderCount: Number(node.workOrderCount || 0),
      completedCount: Number(node.completedCount || 0),
      inProgressCount: Number(node.inProgressCount || 0),
      pendingScheduleCount: Number(node.pendingScheduleCount || 0),
      pendingQualityCount: Number(node.pendingQualityCount || 0),
      abnormalCount: Number(node.abnormalCount || 0),
      progress: Number(node.progress || 0)
    },
    flowNodes: [],
    children: node.children || [],
    visualization: {},
    riskSummary: [],
    riskItems: [],
    workOrders: [],
    execution: {},
    actions: []
  }
}

function syncPartView(detailData = {}) {
  if (detailData.nodeType !== 'part') {
    partRequestSeq += 1
    partViewLoading.value = false
    partView.value = createEmptyPartView()
    return
  }
  const partId = Number(detailData.nodeInfo?.id || activeNode.value?.id || 0)
  if (!Number.isFinite(partId) || partId <= 0) {
    partRequestSeq += 1
    partViewLoading.value = false
    partView.value = createEmptyPartView()
    return
  }
  const cached = partViewCache.get(partId)
  if (cached) {
    partRequestSeq += 1
    partViewLoading.value = false
    partView.value = cached
    return
  }
  const requestSeq = ++partRequestSeq
  partViewLoading.value = true
  partView.value = createEmptyPartView()
  void fetchPartView(partId, requestSeq, detailData.nodeInfo || {})
}

async function fetchPartView(partId, requestSeq, partInfo = {}) {
  try {
    const [partRes, operationRes, bomRes, requirementRes] = await Promise.all([
      getPart(partId),
      getPartProcessOperations(partId),
      listBom({ partId }),
      listMaterialRequirementByPart(partId)
    ])
    if (requestSeq !== partRequestSeq || !isPartDetail.value || partDetailId.value !== partId) return
    const nextView = {
      part: { ...partInfo, ...responseData(partRes), id: partId },
      operations: rowsOf(operationRes),
      bomRows: rowsOf(bomRes),
      requirementRows: rowsOf(requirementRes)
    }
    partViewCache.set(partId, nextView)
    partView.value = nextView
  } catch (error) {
    if (requestSeq === partRequestSeq) {
      console.error('获取零件详情补充信息失败:', error)
      partView.value = createEmptyPartView()
    }
  } finally {
    if (requestSeq === partRequestSeq) {
      partViewLoading.value = false
    }
  }
}

function syncProjectView(detailData = {}) {
  if (detailData.nodeType !== 'project') {
    projectRequestSeq += 1
    projectViewLoading.value = false
    projectView.value = createEmptyProjectView()
    return
  }
  const projectId = Number(detailData.nodeInfo?.id || activeNode.value?.id || 0)
  if (!Number.isFinite(projectId) || projectId <= 0) {
    projectRequestSeq += 1
    projectViewLoading.value = false
    projectView.value = createEmptyProjectView()
    return
  }
  const cached = projectViewCache.get(projectId)
  if (cached) {
    projectRequestSeq += 1
    projectViewLoading.value = false
    projectView.value = cached
    return
  }
  const requestSeq = ++projectRequestSeq
  projectViewLoading.value = true
  projectView.value = createEmptyProjectView()
  void fetchProjectView(projectId, requestSeq)
}

async function fetchProjectView(projectId, requestSeq) {
  try {
    const [projectRes, nodesRes, progressRes, designChangeRes, delayAgreementRes] = await Promise.all([
      getProject(projectId),
      getNodesByProjectId(projectId),
      getProjectProgress(projectId),
      getProjectDesignChanges(projectId),
      getProjectDelayAgreements(projectId)
    ])
    if (requestSeq !== projectRequestSeq || !isProjectDetail.value || projectDetailId.value !== projectId) return
    const nextView = {
      project: normalizeProjectViewProject(responseData(projectRes)),
      nodes: nodesRes?.rows ?? [],
      progress: progressRes?.data || { totalNodes: 0, completedNodes: 0, progress: 0 },
      designChanges: (designChangeRes?.data ?? []).map((item) => normalizeProjectDesignChange(item)),
      delayAgreements: (delayAgreementRes?.data ?? []).map((item) => normalizeProjectDelayAgreement(item))
    }
    projectViewCache.set(projectId, nextView)
    projectView.value = nextView
  } finally {
    if (requestSeq === projectRequestSeq) {
      projectViewLoading.value = false
    }
  }
}

function nodeKey(node) {
  return node?.key || `${node?.type || 'node'}:${node?.id || node?.no || node?.label || ''}`
}

function responseData(response) {
  return response?.data ?? response?.result ?? response ?? {}
}

function riskPercent(count) {
  return Math.round((Number(count || 0) / maxRiskCount.value) * 100)
}

function projectStatus(item = {}) {
  if (Number(item.abnormalCount || 0) > 0) return 'danger'
  if (Number(item.progress || 0) >= 100) return 'done'
  if (Number(item.progress || 0) > 0 || Number(item.inProgressCount || 0) > 0) return 'running'
  return 'pending'
}

function projectStatusText(item = {}) {
  const status = projectStatus(item)
  const map = {
    danger: '异常',
    done: '已完成',
    running: '推进中',
    pending: '未开始'
  }
  return map[status] || '待确认'
}

function typeName(type) {
  const map = {
    contract: '合同',
    project: '项目',
    mold: '模具',
    part: '零件',
    work_order: '工单'
  }
  return map[type] || '节点'
}

function goVisualScreen() {
  if (router.hasRoute('ProductionVisualScreen')) {
    router.push({ name: 'ProductionVisualScreen' })
    return
  }
  router.push('/visualScreen/index')
}

function goAction(action) {
  router.push({ path: action.path || '/production/workOrder', query: action.query || {} })
}

function handlePartBroadcastClick(item = {}) {
  if (!item.actionRoute) return
  goAction(item.actionRoute)
}

function handleMoldReadinessNodeClick(item = {}) {
  const moldNo = nodeInfo.value.no || activeNode.value?.no || ''
  const query = moldNo ? { moldNo } : {}
  const firstBlockedPart = moldBlockingParts.value[0]
  const firstWorkOrder = workOrders.value.find((row) => row?.id)
  const downstreamAction = moldDownstreamCards.value.find((card) => card.action)?.action
  const routeMap = {
    nc: firstBlockedPart?.id
      ? { path: `/system/part-detail/index/${firstBlockedPart.id}`, query: {} }
      : { path: '/production/partCheck/index', query },
    material: { path: '/warehouse/materialCheck', query },
    part: firstBlockedPart?.id
      ? { path: `/system/part-detail/index/${firstBlockedPart.id}`, query: {} }
      : { path: '/production/partCheck/index', query },
    workOrder: firstWorkOrder?.id
      ? { path: `/production/workOrder-execution/index/${firstWorkOrder.id}`, query: {} }
      : { path: '/production/workOrder', query },
    assembly: downstreamAction || { path: '/production/workOrder', query },
    trial: downstreamAction || { path: '/production/trialMold', query },
    delivery: downstreamAction || { path: '/production/delivery', query }
  }
  const route = routeMap[item.key]
  if (route) {
    goAction(route)
  }
}

function handleProgressItemClick(item) {
  if (!item) return
  if (item.type === 'work_order') {
    goWorkOrder({ id: String(item.key || '').replace('work_order:', '') })
    return
  }
  handleNodeSelect(item)
}

function handleContractProjectClick(item) {
  if (!item) return
  if (item.id) {
    router.push(`/system/project-detail/index/${item.id}`)
    return
  }
  handleNodeSelect(item)
}

function handleProjectMoldClick(item) {
  const moldId = item?.id ?? item?.moldId ?? item?.mold_id
  if (!moldId) {
    ElMessage.warning('当前模具信息缺少ID，无法打开模具详情')
    return
  }
  router.push(`/system/mold-detail/index/${moldId}`)
}

function goContractDetail() {
  if (!contractDetailId.value) return
  router.push(`/system/contract-detail/index/${contractDetailId.value}`)
}

function goProjectDetail() {
  if (!projectDetailId.value) return
  router.push(`/system/project-detail/index/${projectDetailId.value}`)
}

function goProjectDetailTab(tab) {
  if (!projectDetailId.value) return
  router.push({
    path: `/system/project-detail/index/${projectDetailId.value}`,
    query: tab ? { tab } : {}
  })
}

function goPartDetail() {
  if (!partDetailId.value) return
  router.push(`/system/part-detail/index/${partDetailId.value}`)
}

function getPartFlowNodeTitle(item) {
  if (item?.key === 'generate') return '跳转到工单管理页面'
  if (item?.key === 'schedule') return '暂不跳转'
  return '查看工单执行状态'
}

function handlePartFlowClick(item) {
  if (!item?.key) return
  if (item.key === 'generate') {
    router.push('/production/workOrder')
    return
  }
  if (item.key === 'schedule') return
  const targetWorkOrder = workOrders.value.find((row) => row?.id)
  if (!targetWorkOrder) {
    ElMessage.warning('当前零件暂无工单，无法查看执行状态')
    return
  }
  goWorkOrder(targetWorkOrder)
}

function goWorkOrder(row) {
  if (row?.id) {
    router.push(`/production/workOrder-execution/index/${row.id}`)
  }
}
</script>

<style scoped>
.drive-page {
  --drive-bg: #ffffff;
  --drive-card: #ffffff;
  --drive-card-soft: #fbfdff;
  --drive-line: #dbe5f2;
  --drive-line-soft: #eaf1f8;
  --drive-line-strong: #cfdced;
  --drive-text: #163253;
  --drive-muted: #6e86a3;
  --drive-subtle: #476585;
  --drive-hover: #f7fbff;
  --drive-active: #edf5ff;
  --drive-track: #eef4fb;
  --drive-chart-track: #edf3f9;
  --drive-chart-tool: #7f9fc9;
  --drive-blue: #409eff;
  --drive-green: #2bb673;
  --drive-amber: #e6a23c;
  --drive-red: #f56c6c;
  --drive-primary-bg: #eef6ff;
  --drive-success-bg: #f0fbf5;
  --drive-warning-bg: #fff8ec;
  --drive-danger-bg: #fff7f7;
  --drive-shadow: 0px 0px 0px rgba(15, 44, 82, 0.03);
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 12px;
  align-items: stretch;
  height: 100%;
  min-height: 0;
  box-sizing: border-box;
  padding: 12px;
  padding-bottom: 10px;
  overflow: hidden;
  background: var(--drive-bg);
  color: var(--drive-text);
}

:global(html.dark .drive-page) {
  --drive-bg: #0f1117;
  --drive-card: #181d26;
  --drive-card-soft: #1c2430;
  --drive-line: #2f3a49;
  --drive-line-soft: #263140;
  --drive-line-strong: #3b485b;
  --drive-text: #eaf1f8;
  --drive-muted: #9aaabc;
  --drive-subtle: #c4d1e2;
  --drive-hover: #243044;
  --drive-active: #172940;
  --drive-track: #263140;
  --drive-chart-track: #263140;
  --drive-chart-tool: #8ca4c0;
  --drive-blue: #5aa9ff;
  --drive-green: #4fd08a;
  --drive-amber: #f0b75a;
  --drive-red: #ff7f7f;
  --drive-primary-bg: rgba(64, 158, 255, 0.15);
  --drive-success-bg: rgba(43, 182, 115, 0.14);
  --drive-warning-bg: rgba(230, 162, 60, 0.16);
  --drive-danger-bg: rgba(245, 108, 108, 0.16);
  --drive-shadow: 0 16px 36px rgba(0, 0, 0, 0.26);
  background: var(--drive-bg);
  color: var(--drive-text);
}

.drive-head,
.drive-tree,
.drive-detail,
.detail-summary,
.flow-panel,
.progress-panel,
.status-panel,
.risk-summary-panel,
.risk-list-panel,
.children-panel,
.actions-panel,
.work-order-panel {
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0px 0px 0px rgba(15, 44, 82, 0.03);
}

.drive-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  flex: 0 0 auto;
  min-height: 0;
  padding: 9px 12px;
}

.drive-head-main {
  flex: 1 1 auto;
  min-width: 0;
}

.drive-title-row {
  display: flex;
  gap: 12px;
  align-items: center;
  min-width: 0;
}

.drive-title-row h1 {
  flex: 1 1 auto;
  min-width: 0;
}

.drive-title-row.is-contract .contract-date-tag {
  flex: 0 0 auto;
  margin-top: 0;
}

.eyebrow {
  color: #4a7df0;
  font-size: 12px;
}

h1,
h2,
p {
  margin: 0;
}

h1 {
  margin-top: 2px;
  overflow: hidden;
  font-size: 20px;
  line-height: 1.25;
  text-overflow: ellipsis;
  white-space: nowrap;
}

h2 {
  margin-top: 4px;
  font-size: 22px;
}

p {
  margin-top: 5px;
  color: #6e86a3;
}

.drive-head-main p {
  display: -webkit-box;
  overflow: hidden;
  max-width: 760px;
  font-size: 13px;
  line-height: 1.35;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.drive-head-main p.is-part-summary {
  display: block;
  max-width: none;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.part-head-route {
  display: flex;
  gap: 4px;
  align-items: center;
  min-width: 0;
  margin-top: 3px;
  color: #6e86a3;
  font-size: 12px;
  line-height: 1.35;
}

.part-head-route span {
  flex: 0 0 auto;
}

.part-head-route strong {
  overflow: hidden;
  color: #476585;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.drive-head-side {
  display: flex;
  gap: 10px;
  align-items: center;
  flex: 0 0 auto;
}

.head-insights {
  display: flex;
  flex-wrap: nowrap;
  gap: 8px;
  align-items: stretch;
}

.head-insight {
  box-sizing: border-box;
  display: flex;
  justify-content: center;
  flex: 0 1 auto;
  flex-direction: column;
  min-width: 82px;
  max-width: 168px;
  min-height: 46px;
  padding: 6px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.head-insight span,
.head-insight strong {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.head-insight span {
  color: #6e86a3;
  font-size: 12px;
}

.head-insight strong {
  margin-top: 3px;
  color: #163253;
  font-size: 16px;
  line-height: 1.2;
}

.head-insight-subitems {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 2px 8px;
  margin-top: 5px;
}

.head-insight-subitems span {
  overflow: hidden;
  color: #476585;
  font-size: 11px;
  line-height: 1.2;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.head-insight.green strong {
  color: #2bb673;
}

.head-insight.blue strong,
.head-insight.primary strong {
  color: #409eff;
}

.head-insight.amber strong,
.head-insight.warning strong {
  color: #e6a23c;
}

.head-insight.red strong,
.head-insight.danger strong {
  color: #f56c6c;
}

.head-actions {
  display: flex;
  gap: 8px;
  flex: 0 0 auto;
  flex-wrap: wrap;
  justify-content: flex-end;
}

button {
  font: inherit;
}

.head-actions button,
.action-row {
  border: 1px solid #cfdced;
  border-radius: 10px;
  background: #fff;
  color: #163253;
  cursor: pointer;
}

.head-actions button {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  height: 38px;
  padding: 0 13px;
  font-size: 13px;
  font-weight: 400;
  line-height: 1;
  transition: 0.2s ease;
}

.head-actions button:hover {
  border-color: #b9d3f5;
  background: #f5faff;
}

.drive-main {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
  gap: 12px;
}

.drive-tree {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  height: 100%;
  min-width: 0;
  min-height: 0;
  padding: 14px;
  overflow: hidden;
  background: #fff;
}

.tree-scroll {
  flex: 1 1 auto;
  min-height: 0;
  margin-right: -8px;
  padding-right: 7px;
  overflow: auto;
  scrollbar-color: #9fc5f3 #eef5fd;
  scrollbar-gutter: stable;
  scrollbar-width: thin;
}

.tree-scroll:hover,
.drive-detail:hover {
  scrollbar-color: #9fc5f3 #eef5fd;
}

.tree-scroll::-webkit-scrollbar,
.drive-detail::-webkit-scrollbar {
  width: 8px;
}

.tree-scroll::-webkit-scrollbar-track,
.drive-detail::-webkit-scrollbar-track {
  border-radius: 999px;
  background: #eef5fd;
}

.tree-scroll::-webkit-scrollbar-thumb,
.drive-detail::-webkit-scrollbar-thumb {
  border: 2px solid #eef5fd;
  border-radius: 999px;
  background: #9fc5f3;
}

.tree-scroll::-webkit-scrollbar-thumb:hover,
.drive-detail::-webkit-scrollbar-thumb:hover {
  border-color: #eef5fd;
  background: #9fc5f3;
}

.tree-scroll::-webkit-scrollbar-thumb:active,
.drive-detail::-webkit-scrollbar-thumb:active {
  border-color: #eef5fd;
  background: #9fc5f3;
}

.panel-title {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.panel-title span {
  font-weight: 700;
}

.panel-title strong {
  color: #6e86a3;
  font-size: 12px;
  font-weight: 400;
}

.tree-list {
  display: grid;
  gap: 4px;
  padding: 0 0 16px;
}

.tree-list :deep(.tree-item) {
  min-width: 0;
}

.tree-list :deep(.tree-children) {
  display: grid;
  gap: 4px;
  margin: 4px 0 4px 13px;
  padding-left: 12px;
  border-left: 1px solid #d9e5f4;
}

.tree-list :deep(.tree-node-btn) {
  display: grid;
  grid-template-columns: 16px minmax(0, 1fr) auto auto;
  gap: 6px;
  align-items: center;
  width: 100%;
  height: 34px !important;
  min-height: 34px !important;
  max-height: 34px !important;
  padding: 0 9px !important;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: #163253;
  cursor: pointer;
  font-size: 13px !important;
  line-height: 1 !important;
  text-align: left;
  transition: border-color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease;
}

.tree-list :deep(.tree-node-btn:hover) {
  border-color: #cdddf0;
  background: #f7fbff;
}

.tree-list :deep(.tree-node-btn.is-active) {
  border-color: #9bc4fa;
  background: #edf5ff;
  box-shadow: inset 3px 0 0 #409eff;
}

.tree-list :deep(.tree-node-btn.status-pending) {
  border-color: #dbe5f2;
  background: #fff;
}

.tree-list :deep(.tree-node-btn.status-running) {
  border-color: #9bc4fa;
  background: #eef6ff;
}

.tree-list :deep(.tree-node-btn.status-running .node-count) {
  background: #dcecff;
  color: #2868b6;
}

.tree-list :deep(.tree-node-btn.status-shortage) {
  border-color: #f3c27a;
  background: #fff8ec;
}

.tree-list :deep(.tree-node-btn.status-shortage .node-count) {
  background: #ffe8bf;
  color: #b46a00;
}

.tree-list :deep(.tree-node-btn.status-danger) {
  border-color: #f3b4b4;
  background: #fff5f5;
}

.tree-list :deep(.tree-node-btn.status-danger .node-count) {
  background: #ffe3e3;
  color: #c94747;
}

.tree-list :deep(.tree-node-btn.status-done) {
  border-color: #a9e0c3;
  background: #ecfbf4;
}

.tree-list :deep(.tree-node-btn.status-done .node-count) {
  background: #d7f4e5;
  color: #178a52;
}

.tree-list :deep(.tree-node-btn.is-active.status-running) {
  border-color: #409eff;
  box-shadow: inset 3px 0 0 #409eff;
}

.tree-list :deep(.tree-node-btn.is-active.status-shortage) {
  border-color: #e6a23c;
  background: #fff4df;
  box-shadow: inset 3px 0 0 #e6a23c;
}

.tree-list :deep(.tree-node-btn.is-active.status-pending) {
  border-color: #cfdced;
  background: #fff;
  box-shadow: inset 3px 0 0 #dbe5f2;
}

.tree-list :deep(.tree-node-btn.is-active.status-danger) {
  border-color: #f56c6c;
  box-shadow: inset 3px 0 0 #f56c6c;
}

.tree-list :deep(.tree-node-btn.is-active.status-done) {
  border-color: #2bb673;
  box-shadow: inset 3px 0 0 #2bb673;
}

.tree-list :deep(.node-toggle) {
  display: grid;
  place-items: center;
  width: 16px;
  height: 18px;
  color: #6e86a3;
  font-size: 18px;
  line-height: 1;
  transform: rotate(0deg);
  transition: transform 0.15s ease;
}

.tree-list :deep(.node-toggle.is-open) {
  transform: rotate(90deg);
}

.tree-list :deep(.node-toggle.is-placeholder) {
  visibility: hidden;
}

.tree-list :deep(.node-main) {
  display: flex;
  gap: 8px;
  align-items: center;
  min-width: 0;
}

.tree-list :deep(.node-main.is-part) {
  display: grid;
  grid-template-columns: 46px 28px minmax(0, 1fr);
  gap: 6px;
}

.tree-list :deep(.node-label) {
  flex: 0 0 auto;
  max-width: 55%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 600;
  line-height: 1 !important;
}

.tree-list :deep(.node-main.is-part .node-label) {
  max-width: none;
}

.tree-list :deep(.node-name) {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  color: #476585;
  font-size: 12px;
  line-height: 1 !important;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tree-list :deep(.node-quantity) {
  flex: 0 0 auto;
  color: #163253;
  font-size: 12px;
  line-height: 1 !important;
  white-space: nowrap;
}

.tree-list :deep(.node-progress),
.tree-list :deep(.node-count) {
  color: #6e86a3;
  font-size: 12px;
  line-height: 1 !important;
  white-space: nowrap;
}

.tree-list :deep(.node-count) {
  padding: 2px 6px;
  border-radius: 999px;
  background: #eef4fb;
  line-height: 18px !important;
}

.drive-detail {
  position: relative;
  display: grid;
  gap: 14px;
  height: 100%;
  min-width: 0;
  min-height: 0;
  align-content: start;
  padding: 14px;
  overflow: auto;
  background: #fff;
  scrollbar-color: #9fc5f3 #eef5fd;
  scrollbar-gutter: auto;
  scrollbar-width: thin;
}

.drive-detail {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

.drive-detail::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.drive-detail-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  min-width: 0;
}

.drive-detail-head span {
  color: #163253;
  font-weight: 700;
}

.drive-detail-head strong {
  color: #6e86a3;
  font-size: 12px;
  font-weight: 400;
}

.drive-detail.is-loading-detail .detail-summary,
.drive-detail.is-loading-detail .flow-panel,
.drive-detail.is-loading-detail .visual-grid,
.drive-detail.is-loading-detail .content-grid,
.drive-detail.is-loading-detail .work-order-panel {
  opacity: 0.68;
  pointer-events: none;
}

.detail-loading {
  position: absolute;
  top: 10px;
  right: 12px;
  z-index: 2;
  padding: 7px 10px;
  border: 1px solid #c9def8;
  border-radius: 8px;
  background: #edf5ff;
  color: #2868b6;
  font-size: 12px;
  box-shadow: 0 4px 12px rgba(40, 104, 182, 0.08);
}

.detail-summary {
  display: grid;
  grid-template-columns: minmax(180px, 0.7fr) minmax(420px, 1.6fr) 176px;
  gap: 16px;
  align-items: center;
  padding: 16px 18px;
}

.contract-hero {
  display: grid;
  grid-template-columns: minmax(280px, 0.9fr) minmax(520px, 1.6fr);
  gap: 16px;
  align-items: start;
  padding: 16px 18px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
}

.contract-hero-main {
  min-width: 0;
  align-self: center;
}

.contract-hero-main h2 {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-date-tag {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  min-height: 28px;
  padding: 5px 10px;
  margin-top: 8px;
  border: 1px solid #bfd9fb;
  border-radius: 8px;
  background: #f6faff;
  color: #2868b6;
  font-size: 13px;
  line-height: 1.3;
}

.contract-date-tag.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
  color: #b46a00;
}

.contract-date-tag.is-danger {
  border-color: #f3b4b4;
  background: #fff5f5;
  color: #c94747;
}

.contract-date-tag.is-done {
  border-color: #a9e0c3;
  background: #f0fbf5;
  color: #178a52;
}

.contract-kpi-grid,
.contract-stage-grid {
  display: grid;
  gap: 10px;
}

.contract-kpi-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  align-self: start;
  align-items: start;
}

.contract-kpi-card,
.contract-stage-card {
  min-width: 0;
  padding: 8px 12px 7px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.contract-kpi-card span,
.contract-kpi-card em,
.contract-stage-card span,
.contract-stage-card em {
  display: block;
  overflow: hidden;
  color: #6e86a3;
  font-size: 12px;
  font-style: normal;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-kpi-card strong,
.contract-stage-card strong {
  display: block;
  overflow: hidden;
  margin: 3px 0;
  font-size: 22px;
  line-height: 1;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-kpi-card {
  min-height: 76px;
}

.contract-kpi-card em {
  margin-top: 2px;
}

.contract-overview-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.contract-risk-strip,
.contract-project-list-panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.contract-project-rank,
.contract-project-table {
  display: grid;
  gap: 8px;
}

.contract-visual-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.contract-chart-panel {
  min-width: 0;
  padding: 6px 8px 4px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.contract-chart-panel .panel-title {
  margin-bottom: 6px;
}

.contract-chart {
  height: 176px;
  min-width: 0;
}

.contract-project-row {
  display: grid;
  grid-template-columns: minmax(130px, 0.9fr) minmax(180px, 1.4fr) 76px;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding: 9px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.contract-project-row:hover,
.contract-project-table-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.contract-project-info,
.contract-project-meta {
  min-width: 0;
}

.contract-project-info strong,
.contract-project-info span,
.contract-project-meta em,
.contract-project-meta span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-project-info strong {
  color: #163253;
  font-size: 13px;
}

.contract-project-info span,
.contract-project-meta span {
  margin-top: 3px;
  color: #6e86a3;
  font-size: 11px;
}

.contract-project-track {
  height: 6px;
  overflow: hidden;
  border-radius: 999px;
  background: #edf3fb;
}

.contract-project-track i {
  display: block;
  height: 100%;
  min-width: 4px;
  border-radius: inherit;
  background: #409eff;
}

.contract-project-track .status-danger {
  background: #f56c6c;
}

.contract-project-track .status-running {
  background: #409eff;
}

.contract-project-track .status-done {
  background: #2bb673;
}

.contract-project-track .status-pending {
  background: #cfdced;
}

.contract-project-meta {
  text-align: right;
}

.contract-project-meta em {
  color: #163253;
  font-style: normal;
  font-weight: 700;
}

.contract-stage-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.contract-overview-strip .contract-stage-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 2px 10px;
  align-items: center;
  min-height: 58px;
  padding: 9px 12px;
  border-radius: 8px;
}

.contract-overview-strip .contract-stage-card span,
.contract-overview-strip .contract-stage-card em {
  margin: 0;
}

.contract-overview-strip .contract-stage-card strong {
  grid-row: 1 / span 2;
  grid-column: 2;
  margin: 0;
  font-size: 24px;
  text-align: right;
}

.contract-stage-card.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.contract-stage-card.is-running {
  border-color: #bfd9fb;
  background: #f6faff;
}

.contract-stage-card.is-pending {
  border-color: #dbe5f2;
  background: #fbfdff;
}

.contract-stage-card.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.contract-risk-chip-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
  gap: 8px;
}

.contract-risk-chip {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 7px 8px;
  align-items: center;
  min-width: 0;
  padding: 8px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 8px;
  background: #fbfdff;
}

.contract-risk-chip span,
.contract-risk-chip strong {
  overflow: hidden;
  color: #163253;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-risk-chip span {
  color: #476585;
  font-size: 12px;
}

.contract-risk-chip strong {
  font-size: 16px;
  line-height: 1;
  text-align: right;
}

.contract-risk-chip-track {
  grid-column: 1 / -1;
  height: 5px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef4fb;
}

.contract-risk-chip-track i {
  display: block;
  height: 100%;
  min-width: 4px;
  border-radius: inherit;
  background: #f56c6c;
}

.contract-project-table-head,
.contract-project-table-row {
  display: grid;
  grid-template-columns: minmax(220px, 1.8fr) 0.7fr 0.7fr 0.9fr;
  gap: 12px;
  align-items: center;
}

.contract-project-table-head {
  padding: 0 12px 4px;
  color: #6e86a3;
  font-size: 12px;
}

.contract-project-table-row {
  width: 100%;
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  color: #163253;
  cursor: pointer;
  text-align: left;
}

.contract-project-table-row strong,
.contract-project-table-row em {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-project-table-row em {
  margin-top: 4px;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.contract-project-compact-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.contract-project-compact-card {
  display: grid;
  grid-template-columns: minmax(120px, 1fr) auto;
  gap: 6px 10px;
  align-items: center;
  min-width: 0;
  min-height: 58px;
  padding: 8px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 8px;
  background: #fff;
  color: #163253;
  cursor: pointer;
  text-align: left;
}

.contract-project-compact-card:hover,
.contract-project-compact-card:focus-visible {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.contract-project-compact-card.is-danger {
  border-color: #f3b4b4;
  background: #fffafa;
}

.contract-project-compact-main,
.contract-project-compact-meta {
  min-width: 0;
}

.contract-project-compact-main strong,
.contract-project-compact-main em,
.contract-project-compact-status,
.contract-project-compact-meta i {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.contract-project-compact-main strong {
  display: block;
  color: #003467;
  font-size: 14px;
  line-height: 1.2;
}

.contract-project-compact-main em {
  display: block;
  margin-top: 3px;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.contract-project-compact-status {
  justify-self: end;
  color: #163253;
  font-size: 13px;
}

.contract-project-compact-meta {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: auto auto 1fr;
  gap: 8px;
  align-items: center;
  color: #476585;
  font-size: 12px;
}

.contract-project-compact-meta em,
.contract-project-compact-meta i {
  font-style: normal;
}

.contract-project-compact-meta em {
  color: #2868b6;
  font-weight: 700;
}

.contract-project-compact-meta i:last-child {
  justify-self: end;
}

.project-hero-grid,
.project-middle-grid,
.project-followup-grid,
.project-bottom-grid {
  display: grid;
  gap: 14px;
}

.project-hero-grid {
  grid-template-columns: minmax(0, 1fr);
}

.project-middle-grid {
  grid-template-columns: 1fr;
}

.project-followup-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.project-bottom-grid {
  grid-template-columns: minmax(0, 1fr);
  margin-top: -6px;
}

.project-bottom-grid .risk-summary-panel,
.project-bottom-grid .execution-panel {
  grid-column: 1 / -1;
}

.project-bottom-grid .project-execution-panel {
  padding: 0;
}

.project-node-flow-panel,
.project-mold-panel,
.project-node-table-panel {
  padding: 16px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.project-node-flow-panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.project-mold-panel,
.project-node-table-panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.project-followup-panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.project-progress-body {
  display: grid;
  grid-template-columns: 168px minmax(0, 1fr);
  gap: 18px;
  align-items: center;
}

.project-progress-body :deep(.percentage-value.dark) {
  color: #163253;
}

.project-progress-meta {
  display: grid;
  gap: 10px;
}

.project-progress-meta-row {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: center;
  min-width: 0;
  padding-bottom: 8px;
  border-bottom: 1px dashed #e3ebf5;
}

.project-progress-meta-row:last-child {
  padding-bottom: 0;
  border-bottom: 0;
}

.project-progress-meta-row span {
  flex: 0 0 auto;
  color: #6e86a3;
  font-size: 12px;
}

.project-progress-meta-row strong {
  overflow: hidden;
  color: #163253;
  font-size: 14px;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-node-flow {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
}

.project-node-flow-item {
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.project-node-flow-item.is-running {
  border-color: #bfd9fb;
  background: #f6faff;
}

.project-node-flow-item.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.project-node-flow-item.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.project-node-flow-item.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.project-node-flow-head,
.project-node-flow-meta,
.project-mold-row,
.project-node-progress-inline {
  display: flex;
  align-items: center;
}

.project-node-flow-head {
  gap: 8px;
}

.project-node-flow-head i {
  display: inline-flex;
  flex: 0 0 20px;
  justify-content: center;
  align-items: center;
  width: 20px;
  height: 20px;
  border-radius: 999px;
  background: #eaf3ff;
  color: #2868b6;
  font-style: normal;
  font-size: 12px;
  font-weight: 700;
}

.project-node-flow-head strong,
.project-node-flow-head em,
.project-node-flow-meta span,
.project-mold-main strong,
.project-mold-main span,
.project-mold-meta em,
.project-mold-meta span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-node-flow-head strong {
  flex: 1 1 auto;
  min-width: 0;
  color: #163253;
  font-size: 14px;
}

.project-node-flow-head em {
  flex: 0 0 auto;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.project-node-flow-meta {
  justify-content: space-between;
  gap: 8px;
  margin: 8px 0 10px;
  color: #6e86a3;
  font-size: 12px;
}

.project-followup-summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 10px;
}

.project-followup-stat {
  padding: 10px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.project-followup-stat span,
.project-followup-stat strong,
.project-followup-stat em {
  display: block;
}

.project-followup-stat span,
.project-followup-stat em {
  color: #6e86a3;
  font-size: 12px;
  font-style: normal;
}

.project-followup-stat strong {
  margin: 6px 0 4px;
  color: #163253;
  font-size: 22px;
  line-height: 1;
}

.project-followup-risk {
  display: grid;
  gap: 8px;
  margin-bottom: 12px;
  padding: 10px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.project-followup-subtitle {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  min-width: 0;
}

.project-followup-subtitle span {
  overflow: hidden;
  color: #163253;
  font-size: 13px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-followup-subtitle strong {
  flex: 0 0 auto;
  color: #f56c6c;
  font-size: 13px;
}

.project-followup-risk-list {
  gap: 8px;
}

.project-followup-list {
  display: grid;
  gap: 8px;
}

.project-followup-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.project-followup-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.project-followup-row strong,
.project-followup-row span,
.project-followup-row em {
  display: block;
}

.project-followup-row strong,
.project-followup-row span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-followup-row strong {
  color: #163253;
  font-size: 14px;
}

.project-followup-row span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.project-followup-row em {
  flex: 0 0 auto;
  color: #2868b6;
  font-style: normal;
  font-size: 12px;
}

.project-mold-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(168px, 1fr));
  gap: 8px;
}

.project-mold-row {
  display: grid;
  grid-template-areas:
    "main meta"
    "bar bar";
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px 10px;
  width: 100%;
  min-height: 72px;
  padding: 9px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.project-mold-row:hover,
.project-mold-row:focus-visible {
  border-color: #9bc4fa;
  background: #f7fbff;
  box-shadow: 0 6px 14px rgba(40, 104, 182, 0.1);
  transform: translateY(-1px);
  outline: none;
}

.project-mold-main,
.project-mold-meta {
  min-width: 0;
}

.project-mold-main {
  grid-area: main;
}

.project-mold-main strong {
  display: block;
  color: #163253;
  font-size: 13px;
}

.project-mold-main span,
.project-mold-meta span {
  display: block;
  margin-top: 3px;
  color: #6e86a3;
  font-size: 11px;
}

.project-mold-bar {
  grid-area: bar;
  align-self: center;
  height: 6px;
  overflow: hidden;
  border-radius: 999px;
  background: #edf3fb;
}

.project-mold-bar i {
  display: block;
  height: 100%;
  min-width: 4px;
  border-radius: inherit;
  background: #409eff;
}

.project-mold-bar .status-danger {
  background: #f56c6c;
}

.project-mold-bar .status-running {
  background: #409eff;
}

.project-mold-bar .status-done {
  background: #2bb673;
}

.project-mold-bar .status-pending {
  background: #cfdced;
}

.project-mold-meta {
  grid-area: meta;
  align-self: start;
  text-align: right;
}

.project-mold-meta em {
  display: block;
  color: #163253;
  font-style: normal;
  font-size: 13px;
  font-weight: 700;
}

.project-node-table-wrap {
  overflow: auto;
}

.project-node-table {
  width: 100%;
  min-width: 1100px;
  border-collapse: collapse;
  table-layout: fixed;
}

.project-node-table th,
.project-node-table td {
  padding: 10px 12px;
  border-bottom: 1px solid #edf2f8;
  color: #163253;
  font-size: 13px;
  text-align: left;
  vertical-align: middle;
}

.project-node-table th {
  color: #6e86a3;
  font-size: 12px;
  font-weight: 600;
  background: #fafcff;
}

.project-node-table tbody tr:hover {
  background: #f8fbff;
}

.project-node-progress-cell {
  min-width: 160px;
}

.project-node-progress-inline {
  gap: 10px;
}

.project-node-progress-inline :deep(.el-progress) {
  flex: 1 1 auto;
}

.project-node-progress-inline span {
  flex: 0 0 auto;
  color: #163253;
  font-size: 12px;
  font-weight: 600;
}

.project-node-status-tag {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 999px;
  background: #fbfdff;
  color: #6e86a3;
  font-size: 12px;
  line-height: 1.2;
}

.project-node-status-tag.is-running {
  border-color: #bfd9fb;
  background: #f6faff;
  color: #2868b6;
}

.project-node-status-tag.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
  color: #178a52;
}

.project-node-status-tag.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
  color: #c94747;
}

.project-node-status-tag.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
  color: #b46a00;
}

.mold-hero-grid,
.mold-middle-grid,
.mold-bottom-grid {
  display: grid;
  gap: 14px;
}

.mold-hero-grid {
  grid-template-columns: minmax(0, 1fr);
  align-items: start;
}

.mold-middle-grid,
.mold-bottom-grid {
  grid-template-columns: minmax(0, 1.08fr) minmax(320px, 0.92fr);
}

.mold-middle-grid {
  grid-template-columns: 1fr;
  align-items: start;
}

.mold-bottom-grid {
  grid-template-columns: 1fr;
}

.mold-status-panel {
  padding: 14px 16px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.mold-part-lane-panel,
.mold-downstream-panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.mold-readiness-panel {
  min-width: 0;
}

.mold-status-panel {
  align-self: start;
}

.mold-readiness-summary {
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #edf2f8;
}

.mold-readiness-summary p {
  margin: 0 0 10px;
  color: #476585;
  font-size: 13px;
  line-height: 1.7;
}

.mold-conclusion-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.mold-conclusion-metric {
  min-width: 0;
  padding: 8px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.mold-conclusion-metric span,
.mold-conclusion-metric strong,
.mold-conclusion-metric em {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mold-conclusion-metric span,
.mold-conclusion-metric em {
  color: #6e86a3;
  font-size: 12px;
  font-style: normal;
}

.mold-conclusion-metric strong {
  margin: 4px 0 3px;
  color: #163253;
  font-size: 18px;
  line-height: 1.1;
}

.mold-conclusion-metric.is-success {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.mold-conclusion-metric.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.mold-conclusion-metric.is-primary {
  border-color: #bfd9fb;
  background: #f6faff;
}

.mold-readiness-flow {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 7px;
}

.mold-readiness-node {
  position: relative;
  display: block;
  min-width: 0;
  width: 100%;
  padding: 8px 9px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
  color: inherit;
  cursor: pointer;
  text-align: left;
  appearance: none;
  -webkit-appearance: none;
  transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.mold-readiness-node:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 14px rgba(15, 44, 82, 0.08);
}

.mold-readiness-node:focus-visible {
  outline: 2px solid #409eff;
  outline-offset: 2px;
}

.mold-readiness-node i {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  width: 20px;
  height: 20px;
  margin-bottom: 6px;
  border-radius: 999px;
  background: #eaf3ff;
  color: #2868b6;
  font-style: normal;
  font-size: 12px;
  font-weight: 700;
}

.mold-readiness-node strong,
.mold-readiness-node span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mold-readiness-node strong {
  color: #163253;
  font-size: 12px;
}

.mold-readiness-node span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.mold-readiness-node.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.mold-readiness-node.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.mold-readiness-node.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.mold-part-lanes {
  display: grid;
  gap: 8px;
}

.mold-part-lane {
  display: grid;
  grid-template-columns: 76px minmax(0, 1fr);
  gap: 6px;
  align-items: start;
  min-width: 0;
  padding: 6px 8px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.mold-part-lane-head {
  min-width: 0;
}

.mold-part-lane-head strong,
.mold-part-lane-head span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mold-part-lane-head strong {
  color: #163253;
  font-size: 12px;
  line-height: 1.4;
}

.mold-part-lane-head span {
  margin-top: 1px;
  color: #6e86a3;
  font-size: 12px;
}

.mold-part-chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  min-width: 0;
}

.mold-part-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 210px;
  min-height: 24px;
  padding: 3px 7px;
  border: 1px solid #dbe5f2;
  border-radius: 6px;
  background: #f8fbff;
  color: inherit;
  cursor: pointer;
  text-align: left;
  appearance: none;
  -webkit-appearance: none;
  transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.mold-part-chip:hover,
.mold-downstream-card.is-clickable:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.mold-part-chip:focus-visible {
  outline: 2px solid #409eff;
  outline-offset: 2px;
}

.mold-part-chip strong,
.mold-part-chip span {
  display: inline-block;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mold-part-chip strong {
  flex: 0 0 auto;
  color: #163253;
  font-size: 12px;
  line-height: 1.2;
}

.mold-part-chip span {
  flex: 1 1 auto;
  color: #6e86a3;
  font-size: 12px;
  line-height: 1.2;
}

.mold-part-lane-empty {
  color: #9aabc0;
  font-size: 12px;
  line-height: 28px;
}

.mold-part-lane.is-done,
.mold-part-chip.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.mold-part-lane.is-running,
.mold-part-chip.is-running {
  border-color: #bfd9fb;
  background: #f6faff;
}

.mold-part-lane.is-quality,
.mold-part-chip.is-quality {
  border-color: #d4c3f4;
  background: #faf7ff;
}

.mold-part-lane.is-warning,
.mold-part-chip.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.mold-part-lane.is-danger,
.mold-part-chip.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.mold-part-chip.has-abnormal {
  border-color: #f56c6c;
  background: #fff2f2;
  box-shadow: inset 3px 0 0 #f56c6c;
}

.mold-part-chip.has-abnormal strong {
  color: #b42323;
}

.mold-part-lane.is-pending,
.mold-part-chip.is-pending {
  border-color: #dbe5f2;
  background: #fbfdff;
}

.mold-part-lane.is-unissued,
.mold-part-chip.is-unissued {
  border-color: #d7e0ea;
  background: #fafcff;
}

.mold-status-list,
.mold-downstream-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.mold-status-row,
.mold-downstream-head {
  display: flex;
  align-items: center;
}

.mold-status-row {
  gap: 10px;
}

.mold-status-row span {
  flex: 0 0 58px;
  color: #476585;
  font-size: 12px;
}

.mold-status-row strong {
  flex: 0 0 34px;
  color: #163253;
  font-size: 13px;
  text-align: right;
}

.mold-downstream-card {
  width: 100%;
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  text-align: left;
}

.mold-downstream-card.is-clickable {
  cursor: pointer;
}

.mold-downstream-card.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.mold-downstream-card.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.mold-downstream-card.is-success {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.mold-downstream-head {
  justify-content: space-between;
  gap: 12px;
}

.mold-downstream-head span,
.mold-downstream-head strong,
.mold-downstream-card p {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mold-downstream-head span {
  color: #476585;
  font-size: 13px;
}

.mold-downstream-head strong {
  color: #163253;
  font-size: 14px;
}

.mold-downstream-card p {
  margin: 8px 0 0;
  color: #6e86a3;
  font-size: 12px;
}

.part-hero-grid,
.part-flow-band,
.part-work-order-strip,
.part-detail-grid,
.part-content-grid {
  display: grid;
  gap: 14px;
}

.part-hero-grid {
  grid-template-columns: minmax(0, 1.05fr) minmax(320px, 0.95fr);
  align-items: start;
}

.part-detail-grid {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  align-items: start;
}

.part-content-grid {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  align-items: start;
}

.part-broadcast-panel,
.part-execution-panel {
  padding: 12px 14px;
  border: 1px solid #dbe5f2;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
}

.part-work-order-strip {
  gap: 8px;
}

.part-work-order-strip .panel-title {
  margin-bottom: 0;
}

.part-demand-panel {
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}

.part-flow-band {
  grid-template-columns: 1fr;
  gap: 6px;
  align-items: start;
}

.part-flow-band .panel-title {
  margin-bottom: 0;
}

.part-flow-list {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}

.part-flow-node {
  display: flex;
  width: 100%;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 9px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
  color: inherit;
  cursor: pointer;
  font: inherit;
  text-align: left;
  appearance: none;
  -webkit-appearance: none;
  transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.part-flow-node:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 14px rgba(15, 44, 82, 0.08);
}

.part-flow-node:focus-visible {
  outline: 2px solid #409eff;
  outline-offset: 2px;
}

.part-flow-node > div {
  min-width: 0;
}

.part-flow-node i {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  width: 20px;
  height: 20px;
  margin-bottom: 6px;
  border-radius: 999px;
  background: #eaf3ff;
  color: #2868b6;
  font-style: normal;
  font-size: 12px;
  font-weight: 700;
}

.part-flow-node strong,
.part-flow-node span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.part-flow-node strong {
  color: #163253;
  font-size: 11px;
}

.part-flow-node span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.part-flow-node.is-done {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.part-flow-node.is-success {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.part-flow-node.is-running,
.part-flow-node.is-primary {
  border-color: #bfd9fb;
  background: #f6faff;
}

.part-flow-node.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
}

.part-flow-node.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
}

.part-flow-node.is-info,
.part-flow-node.is-pending {
  border-color: #dbe5f2;
}

.part-work-order-table {
  display: grid;
  gap: 6px;
}

.part-work-order-el-table :deep(.el-table__row) {
  cursor: pointer;
}

.work-order-status-tag {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  min-width: 52px;
  height: 24px;
  padding: 0 8px;
  border: 1px solid #dbe5f2;
  border-radius: 5px;
  background: #f8fbff;
  color: #476585;
  font-size: 12px;
  line-height: 1;
  white-space: nowrap;
}

.work-order-status-tag.is-success {
  border-color: #cdecc4;
  background: #f0f9eb;
  color: #67c23a;
}

.work-order-status-tag.is-running {
  border-color: #c8ddff;
  background: #ecf5ff;
  color: #409eff;
}

.work-order-status-tag.is-warning,
.work-order-status-tag.is-quality {
  border-color: #f4ddae;
  background: #fdf6ec;
  color: #e6a23c;
}

.work-order-status-tag.is-danger {
  border-color: #f7c6c6;
  background: #fef0f0;
  color: #f56c6c;
}

.work-order-status-tag.is-info {
  border-color: #dcdfe6;
  background: #f4f4f5;
  color: #909399;
}

.part-content-grid .part-execution-panel {
  grid-column: 1 / -1;
}

.part-demand-content {
  display: grid;
  gap: 10px;
}

.part-demand-table {
  width: 100%;
  border-radius: 8px;
  overflow: hidden;
  background: #fff;
}

.part-demand-table :deep(.el-table__inner-wrapper),
.part-demand-table :deep(.el-table__body-wrapper),
.part-demand-table :deep(.el-scrollbar__view),
.part-demand-table :deep(.el-table__body),
.part-demand-table :deep(.el-table__row),
.part-demand-table :deep(.el-table__cell) {
  background: #fff;
}

.part-demand-table :deep(.el-scrollbar__bar) {
  display: none;
}

.part-demand-table :deep(.el-table__cell) {
  padding: 7px 0;
  color: #163253;
  font-size: 12px;
}

.part-demand-table :deep(th.el-table__cell) {
  background: #fff;
  color: #476585;
  font-weight: 700;
}

.part-demand-table :deep(.cell) {
  line-height: 1.35;
}

.part-demand-material {
  display: block;
  color: #163253;
  font-size: 13px;
}

.part-demand-subtext {
  display: block;
  margin-top: 2px;
  color: #6e86a3;
  font-size: 12px;
}

.part-check-pill {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  width: fit-content;
  max-width: 100%;
  min-height: 24px;
  padding: 2px 8px;
  border: 1px solid #dbe5f2;
  border-radius: 6px;
  background: #f8fbff;
  color: #476585;
}

.part-demand-type {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 56px;
  height: 26px;
  padding: 0 12px;
  border-radius: 6px;
  border: 1px solid #d9e7ff;
  background: #edf4ff;
  color: #4f87ff;
  font-size: 12px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
}

.part-check-pill.is-success {
  border-color: #a9d8bb;
  background: #f0fbf5;
  color: #178a52;
}

.part-check-pill.is-warning {
  border-color: #f3c27a;
  background: #fff8ec;
  color: #9b5a00;
}

.part-demand-type.is-exclusive {
  border-color: #daeecb;
  background: #eff8ea;
  color: #79b64a;
}

.part-check-pill.is-danger {
  border-color: #f3b4b4;
  background: #fff7f7;
  color: #c24747;
}

.part-demand-type.is-shared {
  border-color: #f3d2ad;
  background: #fff3e6;
  color: #d9822b;
}

.part-demand-table .is-shortage {
  color: #c24747;
  font-weight: 700;
}

.part-demand-trace-block {
  display: grid;
  gap: 8px;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
}

.part-demand-trace-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  color: #476585;
  font-size: 12px;
}

.part-demand-trace-head strong {
  color: #163253;
  font-size: 12px;
}

.part-demand-trace-list {
  display: grid;
  gap: 8px;
}

.part-demand-trace-card {
  display: grid;
  gap: 8px;
  padding: 10px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
}

.part-demand-trace-card-head {
  display: block;
}

.part-demand-trace-card-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
}

.part-demand-trace-card-summary strong,
.part-demand-trace-card-summary span,
.part-demand-trace-card-summary em {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  font-style: normal;
}

.part-demand-trace-card-summary strong {
  flex: 0 1 auto;
  color: #163253;
  font-size: 13px;
}

.part-demand-trace-card-summary span,
.part-demand-trace-card-summary em {
  flex: 0 1 auto;
  color: #6e86a3;
  font-size: 12px;
}

.part-demand-trace-timeline {
  display: grid;
  gap: 8px;
}

.part-demand-trace-item {
  display: grid;
  grid-template-columns: 10px minmax(0, 1fr);
  gap: 8px;
  align-items: start;
}

.part-demand-trace-item i {
  width: 10px;
  height: 10px;
  margin-top: 4px;
  border-radius: 999px;
  background: #4a7df0;
  box-shadow: 0 0 0 3px #eaf3ff;
}

.part-demand-trace-item strong,
.part-demand-trace-item span,
.part-demand-trace-item p {
  display: block;
  margin: 0;
}

.part-demand-trace-item strong {
  color: #163253;
  font-size: 12px;
}

.part-demand-trace-item span,
.part-demand-trace-item p {
  color: #6e86a3;
  font-size: 12px;
  line-height: 1.5;
}

.part-broadcast-panel {
  display: flex;
  box-sizing: border-box;
  flex-direction: column;
  min-height: 0;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease;
}

.part-broadcast-panel:hover {
  border-color: #9bc4fa;
  box-shadow: 0 8px 18px rgba(15, 44, 82, 0.08);
  background: #fbfdff;
}

.part-broadcast-panel .panel-title {
  margin-bottom: 10px;
}

.part-broadcast-viewport {
  flex: 1 1 auto;
  min-height: 0;
  max-height: 100%;
  overflow: auto;
  overscroll-behavior: contain;
  scrollbar-width: none;
}

.part-broadcast-viewport:hover {
  cursor: grabbing;
}

.part-broadcast-viewport::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.part-broadcast-list {
  display: grid;
  gap: 0;
  align-content: start;
  min-width: 0;
}

.part-broadcast-item {
  display: grid;
  grid-template-columns: auto 88px minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  width: 100%;
  padding: 8px 0;
  border-bottom: 1px solid #edf2f8;
  border-top: 0;
  border-right: 0;
  border-left: 0;
  background: transparent;
  color: inherit;
  cursor: default;
  text-align: left;
  appearance: none;
  -webkit-appearance: none;
  transition: background-color 0.18s ease, transform 0.18s ease;
}

.part-broadcast-item.is-clickable {
  cursor: pointer;
}

.part-broadcast-item.is-clickable:hover {
  background: #f7fbff;
}

.part-broadcast-item:focus-visible {
  outline: 2px solid #409eff;
  outline-offset: -2px;
}

.part-broadcast-item:last-child {
  border-bottom: 0;
}

.part-broadcast-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.part-broadcast-time {
  color: #6e86a3;
  font-size: 12px;
  white-space: nowrap;
}

.part-broadcast-line {
  display: inline-flex;
  min-width: 0;
  align-items: baseline;
  gap: 8px;
  overflow: hidden;
  white-space: nowrap;
}

.part-broadcast-line strong {
  flex: 0 0 auto;
  color: #163253;
  font-size: 14px;
  font-weight: 700;
  line-height: 1.5;
}

.part-broadcast-line span {
  min-width: 0;
  overflow: hidden;
  color: #163253;
  font-size: 12px;
  line-height: 1.5;
  text-overflow: ellipsis;
}

.part-broadcast-meta {
  color: #163253;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}

.part-execution-strip {
  display: grid;
  gap: 8px;
}

.part-execution-strip .panel-title {
  margin-bottom: 0;
}

.part-execution-cards {
  margin-bottom: 0;
}

.part-execution-strip .execution-card-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.part-execution-strip .execution-card {
  padding: 10px 12px;
  background: #fff;
}

.part-execution-strip .execution-card.is-success,
.part-execution-strip .execution-card.is-primary,
.part-execution-strip .execution-card.is-warning,
.part-execution-strip .execution-card.is-danger {
  background: #fff;
}

.part-execution-strip .execution-card.is-success {
  box-shadow: inset 3px 0 0 #b7e3c9;
}

.part-execution-strip .execution-card.is-primary {
  box-shadow: inset 3px 0 0 #bfd9fb;
}

.part-execution-strip .execution-card.is-warning {
  box-shadow: inset 3px 0 0 #f3d39d;
}

.part-execution-strip .execution-card.is-danger {
  box-shadow: inset 3px 0 0 #f1b7b7;
}

.part-execution-visual-list {
  gap: 7px;
  margin-top: 10px;
}

.part-execution-visual-list .execution-card-visual-row {
  grid-template-columns: 48px minmax(0, 1fr) 34px;
  min-height: 18px;
}

.part-execution-visual-list .execution-card-visual-track {
  height: 10px;
  background: rgba(219, 229, 242, 0.42);
}

.mold-downstream-metrics {
  display: grid;
  gap: 8px;
  margin-top: 10px;
}

.mold-downstream-metric-row {
  display: grid;
  grid-template-columns: 64px minmax(0, 1fr) 32px;
  gap: 10px;
  align-items: center;
  min-width: 0;
}

.mold-downstream-metric-row span {
  overflow: hidden;
  color: #476585;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mold-downstream-metric-row strong {
  color: #163253;
  font-size: 13px;
  text-align: right;
}

.mold-downstream-metric-track {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef4fb;
}

.mold-downstream-metric-track i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: #409eff;
}

.mold-downstream-card.is-success .mold-downstream-metric-track i {
  background: #2bb673;
}

.mold-downstream-card.is-warning .mold-downstream-metric-track i {
  background: #e6a23c;
}

.mold-downstream-card.is-danger .mold-downstream-metric-track i {
  background: #f56c6c;
}

.summary-info {
  min-width: 0;
}

.summary-readiness {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.summary-readiness-tag {
  max-width: 100%;
  padding: 5px 10px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #f8fbff;
  color: #476585;
  font-size: 12px;
  line-height: 1.6;
}

.summary-readiness-tag.is-ready {
  border-color: #a9d8bb;
  background: #f0fbf5;
  color: #178a52;
}

.summary-readiness-tag.is-shortage {
  border-color: #f3c27a;
  background: #fff8ec;
  color: #b46a00;
}

.summary-readiness-tag.is-running {
  border-color: #9bc4fa;
  background: #eef6ff;
  color: #2868b6;
}

.summary-progress {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 176px;
  min-height: 130px;
}

.summary-progress :deep(.percentage-value) {
  display: block;
  color: #163253;
  font-size: 24px;
  line-height: 1;
  font-weight: 700;
}

.summary-progress :deep(.percentage-label) {
  display: block;
  color: #6e86a3;
  font-size: 12px;
}

.summary-progress-stats {
  display: flex;
  justify-content: center;
  gap: 34px;
  margin-top: 2px;
}

.summary-progress-stats div {
  display: grid;
  justify-items: center;
}

.summary-progress-stats strong {
  color: #163253;
  font-size: 16px;
  line-height: 1.2;
}

.summary-progress-stats span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.summary-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.summary-metric-card {
  min-width: 0;
  padding: 10px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.summary-metric-card span,
.summary-metric-card em {
  display: block;
  color: #6e86a3;
  font-style: normal;
  font-size: 12px;
}

.summary-metric-card strong {
  display: block;
  margin: 5px 0;
  font-size: 22px;
  line-height: 1;
}

.blue {
  color: #409eff;
}

.green {
  color: #2bb673;
}

.amber {
  color: #e6a23c;
}

.red {
  color: #f56c6c;
}

.flow-panel,
.progress-panel,
.status-panel,
.risk-summary-panel,
.risk-list-panel,
.execution-panel,
.children-panel,
.actions-panel,
.work-order-panel {
  padding: 16px;
}

.flow-line {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}

.flow-node {
  position: relative;
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

.flow-node i {
  display: block;
  color: #409eff;
  font-style: normal;
  font-size: 22px;
  font-weight: 700;
}

.flow-node span {
  color: #6e86a3;
  font-size: 12px;
}

.flow-node.done {
  background: #ecfbf4;
}

.flow-node.active {
  background: #fff6e8;
}

.visual-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(280px, 0.7fr);
  gap: 14px;
}

.progress-panel,
.risk-list-panel,
.execution-panel {
  min-width: 0;
}

.status-panel,
.risk-summary-panel {
  min-width: 0;
}

.progress-list,
.status-list,
.risk-summary-list {
  display: grid;
  gap: 10px;
}

.progress-row {
  display: grid;
  grid-template-columns: minmax(140px, 0.8fr) minmax(120px, 1fr) 76px;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.progress-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.progress-main strong,
.progress-main span,
.progress-meta em,
.progress-meta span {
  display: block;
}

.progress-main strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.progress-main span,
.progress-meta span {
  color: #6e86a3;
  font-size: 12px;
}

.progress-bar,
.status-track,
.risk-track {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef4fb;
}

.progress-bar i,
.status-track i,
.risk-track i {
  display: block;
  height: 100%;
  border-radius: inherit;
}

.progress-bar .status-pending {
  background: #dbe5f2;
}

.progress-bar .status-running,
.status-track i {
  background: #409eff;
}

.progress-bar .status-danger,
.risk-track i {
  background: #f56c6c;
}

.progress-bar .status-done {
  background: #2bb673;
}

.progress-meta {
  text-align: right;
}

.progress-meta em {
  color: #2bb673;
  font-style: normal;
  font-weight: 700;
}

.status-row,
.risk-summary-row {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr) 36px;
  gap: 10px;
  align-items: center;
}

.status-row span,
.risk-summary-row span {
  overflow: hidden;
  color: #476585;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-row strong,
.risk-summary-row strong {
  text-align: right;
}

.risk-list-panel {
  grid-column: 1 / -1;
}

.risk-item-row {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: center;
  width: 100%;
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.risk-item-row + .risk-item-row {
  margin-top: 8px;
}

.risk-item-row:hover {
  border-color: #f3b4b4;
  background: #fff8f8;
}

.risk-item-row.high {
  border-color: #f3b4b4;
}

.risk-item-row.medium {
  border-color: #f3dfbf;
}

.risk-item-row strong,
.risk-item-row span {
  display: block;
}

.risk-item-row span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.risk-item-row em {
  flex: 0 0 auto;
  color: #f56c6c;
  font-style: normal;
  font-size: 12px;
}

.content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 240px;
  gap: 14px;
}

.execution-panel {
  grid-column: 1 / 2;
}

.actions-panel {
  grid-column: 2 / 3;
  grid-row: 1 / 2;
}

.children-panel {
  grid-column: 1 / -1;
}

.execution-stage-text {
  margin: 2px 0 14px;
  color: #476585;
  font-size: 13px;
  line-height: 1.6;
}

.execution-card-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.execution-card {
  display: block;
  width: 100%;
  padding: 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  text-align: left;
  appearance: none;
  -webkit-appearance: none;
}

.execution-card.is-clickable {
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.execution-card.is-clickable:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 18px rgba(22, 50, 83, 0.08);
}

.execution-card.is-success {
  border-color: #b7e3c9;
  background: #f4fcf7;
}

.execution-card.is-primary {
  border-color: #bfd9fb;
  background: #f6faff;
}

.execution-card.is-warning {
  border-color: #f3d39d;
  background: #fff9ef;
}

.execution-card.is-danger {
  border-color: #f1b7b7;
  background: #fff7f7;
}

.execution-card-head,
.execution-record-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.execution-card-head span,
.execution-record-head span,
.execution-record-head em {
  color: #6e86a3;
  font-size: 12px;
  font-style: normal;
}

.execution-card-head strong {
  color: #163253;
  font-size: 13px;
}

.execution-card-summary,
.execution-record-item p {
  margin: 8px 0 0;
  color: #476585;
  font-size: 13px;
  line-height: 1.6;
}

.execution-card-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}

.execution-card-visual-list {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.execution-card-visual-row {
  display: grid;
  grid-template-columns: 64px minmax(0, 1fr) 32px;
  gap: 10px;
  align-items: center;
  min-height: 24px;
}

.execution-card-visual-row span {
  overflow: hidden;
  color: #476585;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.execution-card-visual-row strong {
  color: #163253;
  font-size: 13px;
  text-align: right;
}

.execution-card-visual-track {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: rgba(219, 229, 242, 0.62);
}

.execution-card-visual-track i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: #409eff;
}

.execution-card.is-success .execution-card-visual-track i {
  background: #2bb673;
}

.execution-card.is-warning .execution-card-visual-track i {
  background: #e6a23c;
}

.execution-card.is-danger .execution-card-visual-track i {
  background: #f56c6c;
}

.execution-card-metrics div {
  padding: 8px 10px;
  border-radius: 8px;
  background: #f7fbff;
}

.execution-card-metrics strong,
.execution-card-metrics span,
.execution-record-item strong {
  display: block;
}

.execution-card-metrics strong,
.execution-record-item strong {
  color: #163253;
  font-size: 14px;
}

.execution-card-metrics span {
  margin-top: 4px;
  color: #6e86a3;
  font-size: 12px;
}

.execution-records-title {
  margin-top: 16px;
}

.execution-record-list {
  display: grid;
  gap: 8px;
}

.execution-panel .execution-records-title,
.execution-panel .execution-record-list,
.execution-panel > .empty-state:last-child,
.part-execution-panel .execution-records-title,
.part-execution-panel .execution-record-list,
.part-execution-panel > .empty-state:last-child {
  display: none;
}

.execution-record-item {
  padding: 11px 12px;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
}

.execution-record-item.is-primary {
  border-color: #bfd9fb;
}

.execution-record-item.is-warning {
  border-color: #f3d39d;
}

.execution-record-item.is-danger {
  border-color: #f1b7b7;
}

.child-row,
.action-row,
.table-row {
  width: 100%;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.child-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 12px;
  margin-bottom: 8px;
}

.child-row strong,
.child-row span,
.child-progress em,
.child-progress span {
  display: block;
}

.child-row span,
.child-progress span {
  color: #6e86a3;
  font-size: 12px;
}

.child-progress {
  text-align: right;
}

.child-progress em {
  color: #2bb673;
  font-style: normal;
  font-weight: 700;
}

.action-row {
  padding: 12px;
  margin-bottom: 8px;
}

.work-order-table {
  display: grid;
  gap: 8px;
}

.table-head,
.table-row {
  display: grid;
  grid-template-columns: 1.2fr 1.4fr 1fr 0.7fr 0.6fr;
  gap: 12px;
  align-items: center;
}

.table-head {
  color: #6e86a3;
  font-size: 12px;
  padding: 0 12px;
}

.table-row {
  padding: 10px 12px;
}

.table-row:hover,
.child-row:hover,
.action-row:hover {
  border-color: #9bc4fa;
  background: #f7fbff;
}

.empty-state {
  padding: 16px;
  color: #6e86a3;
  text-align: center;
  border: 1px dashed #dbe5f2;
  border-radius: 10px;
  background: #fbfdff;
}

:global(html.dark .drive-page) h1,
:global(html.dark .drive-page) h2,
:global(html.dark .drive-page) .panel-title span,
:global(html.dark .drive-page) .drive-detail-head span,
:global(html.dark .drive-page) strong,
:global(html.dark .drive-page) .tree-list .node-label,
:global(html.dark .drive-page) .tree-list .node-quantity,
:global(html.dark .drive-page) .tree-list .tree-node-btn,
:global(html.dark .drive-page) .part-broadcast-line strong,
:global(html.dark .drive-page) .part-broadcast-line span,
:global(html.dark .drive-page) .part-broadcast-meta,
:global(html.dark .drive-page) .summary-progress .percentage-value {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page) p,
:global(html.dark .drive-page) .panel-title strong,
:global(html.dark .drive-page) .drive-detail-head strong,
:global(html.dark .drive-page) .head-insight span,
:global(html.dark .drive-page) .head-insight-subitems span,
:global(html.dark .drive-page) .part-head-route,
:global(html.dark .drive-page) .part-head-route strong,
:global(html.dark .drive-page) .tree-list .node-name,
:global(html.dark .drive-page) .tree-list .node-progress,
:global(html.dark .drive-page) .summary-progress .percentage-label,
:global(html.dark .drive-page) .part-broadcast-time,
:global(html.dark .drive-page) .table-head,
:global(html.dark .drive-page) .empty-state,
:global(html.dark .drive-page) .execution-card-summary,
:global(html.dark .drive-page) .execution-card-visual-row span,
:global(html.dark .drive-page) .mold-downstream-metric-row span,
:global(html.dark .drive-page) .summary-readiness-tag,
:global(html.dark .drive-page) .part-demand-trace-head,
:global(html.dark .drive-page) .part-demand-trace-card-summary span,
:global(html.dark .drive-page) .part-demand-trace-card-summary em,
:global(html.dark .drive-page) .part-demand-trace-item span,
:global(html.dark .drive-page) .part-demand-trace-item p {
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page) .drive-head,
:global(html.dark .drive-page) .drive-tree,
:global(html.dark .drive-page) .drive-detail,
:global(html.dark .drive-page) .detail-summary,
:global(html.dark .drive-page) .flow-panel,
:global(html.dark .drive-page) .progress-panel,
:global(html.dark .drive-page) .status-panel,
:global(html.dark .drive-page) .risk-summary-panel,
:global(html.dark .drive-page) .risk-list-panel,
:global(html.dark .drive-page) .children-panel,
:global(html.dark .drive-page) .actions-panel,
:global(html.dark .drive-page) .work-order-panel,
:global(html.dark .drive-page) .contract-hero,
:global(html.dark .drive-page) .contract-chart-panel,
:global(html.dark .drive-page) .project-node-flow-panel,
:global(html.dark .drive-page) .project-mold-panel,
:global(html.dark .drive-page) .project-node-table-panel,
:global(html.dark .drive-page) .project-followup-panel,
:global(html.dark .drive-page) .execution-panel,
:global(html.dark .drive-page) .mold-readiness-panel,
:global(html.dark .drive-page) .mold-downstream-card,
:global(html.dark .drive-page) .part-broadcast-panel {
  border-color: var(--drive-line) !important;
  background: var(--drive-card) !important;
  box-shadow: var(--drive-shadow) !important;
}

:global(html.dark .drive-page) .head-insight,
:global(html.dark .drive-page) .contract-kpi-card,
:global(html.dark .drive-page) .contract-stage-card,
:global(html.dark .drive-page) .contract-project-row,
:global(html.dark .drive-page) .contract-project-compact-card,
:global(html.dark .drive-page) .project-mold-row,
:global(html.dark .drive-page) .project-node-flow-item,
:global(html.dark .drive-page) .project-followup-row,
:global(html.dark .drive-page) .execution-card,
:global(html.dark .drive-page) .execution-record-item,
:global(html.dark .drive-page) .child-row,
:global(html.dark .drive-page) .action-row,
:global(html.dark .drive-page) .table-row,
:global(html.dark .drive-page) .summary-metric-card,
:global(html.dark .drive-page) .flow-node,
:global(html.dark .drive-page) .progress-row,
:global(html.dark .drive-page) .risk-item-row,
:global(html.dark .drive-page) .part-demand-trace-card,
:global(html.dark .drive-page) .part-demand-chip,
:global(html.dark .drive-page) .part-status-chip,
:global(html.dark .drive-page) .mold-conclusion-metric,
:global(html.dark .drive-page) .mold-readiness-node,
:global(html.dark .drive-page) .mold-status-group,
:global(html.dark .drive-page) .summary-readiness-tag,
:global(html.dark .drive-page) .empty-state {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page) .head-actions button,
:global(html.dark .drive-page) .ghost-btn,
:global(html.dark .drive-page) .mode-btn,
:global(html.dark .drive-page) button.contract-project-row,
:global(html.dark .drive-page) button.project-mold-row,
:global(html.dark .drive-page) button.project-followup-row,
:global(html.dark .drive-page) button.progress-row,
:global(html.dark .drive-page) button.risk-item-row,
:global(html.dark .drive-page) button.execution-card,
:global(html.dark .drive-page) button.child-row,
:global(html.dark .drive-page) button.action-row,
:global(html.dark .drive-page) button.table-row {
  border-color: var(--drive-line-strong) !important;
  background: var(--drive-card-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page) .head-actions button:hover,
:global(html.dark .drive-page) button.contract-project-row:hover,
:global(html.dark .drive-page) button.project-mold-row:hover,
:global(html.dark .drive-page) button.project-followup-row:hover,
:global(html.dark .drive-page) button.progress-row:hover,
:global(html.dark .drive-page) button.risk-item-row:hover,
:global(html.dark .drive-page) button.execution-card:hover,
:global(html.dark .drive-page) button.child-row:hover,
:global(html.dark .drive-page) button.action-row:hover,
:global(html.dark .drive-page) button.table-row:hover {
  border-color: var(--drive-blue) !important;
  background: var(--drive-hover) !important;
}

:global(html.dark .drive-page) .tree-scroll {
  scrollbar-color: #536b88 #1a2230;
}

:global(html.dark .drive-page) .tree-scroll::-webkit-scrollbar-track,
:global(html.dark .drive-page) .drive-detail::-webkit-scrollbar-track {
  background: #1a2230;
}

:global(html.dark .drive-page) .tree-scroll::-webkit-scrollbar-thumb,
:global(html.dark .drive-page) .drive-detail::-webkit-scrollbar-thumb {
  border-color: #1a2230;
  background: #536b88;
}

:global(html.dark .drive-page) .tree-list .tree-children {
  border-left-color: var(--drive-line) !important;
}

:global(html.dark .drive-page) .tree-list .tree-node-btn:hover,
:global(html.dark .drive-page) .tree-list .tree-node-btn.is-active {
  border-color: var(--drive-blue) !important;
  background: var(--drive-active) !important;
}

:global(html.dark .drive-page) .tree-list .tree-node-btn.status-pending,
:global(html.dark .drive-page) .tree-list .tree-node-btn.is-active.status-pending {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
}

:global(html.dark .drive-page) .tree-list .tree-node-btn.status-running,
:global(html.dark .drive-page) .tree-list .tree-node-btn.is-active.status-running,
:global(html.dark .drive-page) .execution-card.is-primary,
:global(html.dark .drive-page) .contract-date-tag {
  border-color: rgba(90, 169, 255, 0.5) !important;
  background: var(--drive-primary-bg) !important;
}

:global(html.dark .drive-page) .tree-list .tree-node-btn.status-shortage,
:global(html.dark .drive-page) .tree-list .tree-node-btn.is-active.status-shortage,
:global(html.dark .drive-page) .execution-card.is-warning,
:global(html.dark .drive-page) .contract-date-tag.is-warning {
  border-color: rgba(240, 183, 90, 0.52) !important;
  background: var(--drive-warning-bg) !important;
}

:global(html.dark .drive-page) .tree-list .tree-node-btn.status-danger,
:global(html.dark .drive-page) .tree-list .tree-node-btn.is-active.status-danger,
:global(html.dark .drive-page) .execution-card.is-danger,
:global(html.dark .drive-page) .contract-date-tag.is-danger {
  border-color: rgba(255, 127, 127, 0.52) !important;
  background: var(--drive-danger-bg) !important;
}

:global(html.dark .drive-page) .tree-list .tree-node-btn.status-done,
:global(html.dark .drive-page) .tree-list .tree-node-btn.is-active.status-done,
:global(html.dark .drive-page) .execution-card.is-success,
:global(html.dark .drive-page) .contract-date-tag.is-done {
  border-color: rgba(79, 208, 138, 0.52) !important;
  background: var(--drive-success-bg) !important;
}

:global(html.dark .drive-page) .tree-list .node-count,
:global(html.dark .drive-page) .contract-project-track,
:global(html.dark .drive-page) .progress-bar,
:global(html.dark .drive-page) .status-track,
:global(html.dark .drive-page) .risk-track,
:global(html.dark .drive-page) .execution-card-visual-track,
:global(html.dark .drive-page) .mold-downstream-metric-track,
:global(html.dark .drive-page) .part-execution-visual-list .execution-card-visual-track {
  background: var(--drive-track) !important;
}

:global(html.dark .drive-page) .blue {
  color: var(--drive-blue) !important;
}

:global(html.dark .drive-page) .green {
  color: var(--drive-green) !important;
}

:global(html.dark .drive-page) .amber {
  color: var(--drive-amber) !important;
}

:global(html.dark .drive-page) .red,
:global(html.dark .drive-page) .is-shortage {
  color: var(--drive-red) !important;
}

:global(html.dark .drive-page) .project-node-table,
:global(html.dark .drive-page) .part-demand-table,
:global(html.dark .drive-page) .part-work-order-el-table {
  color: var(--drive-text);
}

:global(html.dark .drive-page) .project-node-table th,
:global(html.dark .drive-page) .project-node-table td {
  border-bottom-color: var(--drive-line-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page) .project-node-table thead,
:global(html.dark .drive-page) .project-node-table tbody tr:hover {
  background: var(--drive-hover) !important;
}

:global(html.dark .drive-page) :deep(.el-table) {
  --el-table-bg-color: var(--drive-card);
  --el-table-tr-bg-color: var(--drive-card);
  --el-table-header-bg-color: var(--drive-card-soft);
  --el-table-header-text-color: var(--drive-text);
  --el-table-text-color: var(--drive-text);
  --el-table-border-color: var(--drive-line);
  --el-table-row-hover-bg-color: var(--drive-hover);
}

:global(html.dark .drive-page) :deep(.el-table th.el-table__cell),
:global(html.dark .drive-page) :deep(.el-table td.el-table__cell) {
  background: var(--drive-card) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page) :deep(.el-table th.el-table__cell) {
  background: var(--drive-card-soft) !important;
}

:global(html.dark .drive-page) .part-broadcast-item,
:global(html.dark .drive-page) .project-progress-card-row,
:global(html.dark .drive-page) .mold-status-group,
:global(html.dark .drive-page) .project-node-table th,
:global(html.dark .drive-page) .project-node-table td {
  border-color: var(--drive-line-soft) !important;
}

:global(html.dark .drive-page) .part-broadcast-item.is-clickable:hover,
:global(html.dark .drive-page) .part-broadcast-panel:hover {
  background: var(--drive-hover) !important;
  border-color: var(--drive-blue) !important;
}

:global(html.dark .drive-page .drive-head),
:global(html.dark .drive-page .drive-tree),
:global(html.dark .drive-page .drive-detail),
:global(html.dark .drive-page .mold-readiness-panel),
:global(html.dark .drive-page .mold-status-panel),
:global(html.dark .drive-page .mold-part-lane-panel),
:global(html.dark .drive-page .mold-downstream-panel),
:global(html.dark .drive-page .contract-chart-panel),
:global(html.dark .drive-page .project-node-flow-panel),
:global(html.dark .drive-page .project-mold-panel),
:global(html.dark .drive-page .project-node-table-panel),
:global(html.dark .drive-page .project-followup-panel),
:global(html.dark .drive-page .execution-panel),
:global(html.dark .drive-page .part-broadcast-panel) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card) !important;
  box-shadow: var(--drive-shadow) !important;
}

:global(html.dark .drive-page .mold-readiness-summary) {
  border-bottom-color: var(--drive-line-soft) !important;
}

:global(html.dark .drive-page .head-insight),
:global(html.dark .drive-page .mold-conclusion-metric),
:global(html.dark .drive-page .mold-readiness-node),
:global(html.dark .drive-page .mold-part-lane),
:global(html.dark .drive-page .mold-part-chip),
:global(html.dark .drive-page .mold-downstream-card),
:global(html.dark .drive-page .mold-status-row),
:global(html.dark .drive-page .summary-metric-card),
:global(html.dark .drive-page .summary-readiness-tag),
:global(html.dark .drive-page .part-demand-chip),
:global(html.dark .drive-page .part-status-chip),
:global(html.dark .drive-page .part-demand-trace-card),
:global(html.dark .drive-page .execution-card),
:global(html.dark .drive-page .table-row),
:global(html.dark .drive-page .empty-state) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .mold-conclusion-metric.is-success),
:global(html.dark .drive-page .mold-readiness-node.is-done),
:global(html.dark .drive-page .mold-part-lane.is-done),
:global(html.dark .drive-page .mold-part-chip.is-done),
:global(html.dark .drive-page .summary-readiness-tag.is-ready),
:global(html.dark .drive-page .execution-card.is-success) {
  border-color: rgba(79, 208, 138, 0.52) !important;
  background: var(--drive-success-bg) !important;
}

:global(html.dark .drive-page .mold-conclusion-metric.is-warning),
:global(html.dark .drive-page .mold-readiness-node.is-warning),
:global(html.dark .drive-page .mold-part-lane.is-warning),
:global(html.dark .drive-page .mold-part-chip.is-warning),
:global(html.dark .drive-page .summary-readiness-tag.is-shortage),
:global(html.dark .drive-page .execution-card.is-warning) {
  border-color: rgba(240, 183, 90, 0.52) !important;
  background: var(--drive-warning-bg) !important;
}

:global(html.dark .drive-page .mold-readiness-node.is-danger),
:global(html.dark .drive-page .mold-part-lane.is-danger),
:global(html.dark .drive-page .mold-part-chip.is-danger),
:global(html.dark .drive-page .mold-part-chip.has-abnormal),
:global(html.dark .drive-page .execution-card.is-danger) {
  border-color: rgba(255, 127, 127, 0.52) !important;
  background: var(--drive-danger-bg) !important;
}

:global(html.dark .drive-page .mold-conclusion-metric.is-primary),
:global(html.dark .drive-page .mold-part-lane.is-running),
:global(html.dark .drive-page .mold-part-chip.is-running),
:global(html.dark .drive-page .mold-part-lane.is-quality),
:global(html.dark .drive-page .mold-part-chip.is-quality),
:global(html.dark .drive-page .summary-readiness-tag.is-running),
:global(html.dark .drive-page .execution-card.is-primary) {
  border-color: rgba(90, 169, 255, 0.5) !important;
  background: var(--drive-primary-bg) !important;
}

:global(html.dark .drive-page .mold-part-lane.is-unissued),
:global(html.dark .drive-page .mold-part-chip.is-unissued),
:global(html.dark .drive-page .mold-part-lane.is-pending),
:global(html.dark .drive-page .mold-part-chip.is-pending) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
}

:global(html.dark .drive-page .mold-readiness-node i),
:global(html.dark .drive-page .tree-list .node-count),
:global(html.dark .drive-page .part-demand-type),
:global(html.dark .drive-page .part-check-pill),
:global(html.dark .drive-page .project-node-status-tag) {
  border-color: var(--drive-line) !important;
  background: var(--drive-track) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page h1),
:global(html.dark .drive-page h2),
:global(html.dark .drive-page .panel-title span),
:global(html.dark .drive-page .mold-conclusion-metric strong),
:global(html.dark .drive-page .mold-readiness-node strong),
:global(html.dark .drive-page .mold-part-lane-head strong),
:global(html.dark .drive-page .mold-part-chip strong),
:global(html.dark .drive-page .mold-downstream-metric-row strong),
:global(html.dark .drive-page .part-demand-trace-card-summary strong),
:global(html.dark .drive-page .part-demand-trace-item strong),
:global(html.dark .drive-page .part-broadcast-line strong),
:global(html.dark .drive-page .part-broadcast-line span),
:global(html.dark .drive-page .part-broadcast-meta) {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page p),
:global(html.dark .drive-page .panel-title strong),
:global(html.dark .drive-page .mold-readiness-summary p),
:global(html.dark .drive-page .mold-conclusion-metric span),
:global(html.dark .drive-page .mold-conclusion-metric em),
:global(html.dark .drive-page .mold-readiness-node span),
:global(html.dark .drive-page .mold-part-lane-head span),
:global(html.dark .drive-page .mold-part-chip span),
:global(html.dark .drive-page .mold-part-lane-empty),
:global(html.dark .drive-page .mold-downstream-metric-row span),
:global(html.dark .drive-page .part-demand-trace-head),
:global(html.dark .drive-page .part-demand-trace-card-summary span),
:global(html.dark .drive-page .part-demand-trace-card-summary em),
:global(html.dark .drive-page .part-demand-trace-item span),
:global(html.dark .drive-page .part-demand-trace-item p),
:global(html.dark .drive-page .part-broadcast-time),
:global(html.dark .drive-page .empty-state) {
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page .mold-part-chip:hover),
:global(html.dark .drive-page .mold-downstream-card.is-clickable:hover),
:global(html.dark .drive-page .mold-readiness-node:hover),
:global(html.dark .drive-page .head-actions button:hover),
:global(html.dark .drive-page .part-broadcast-item.is-clickable:hover) {
  border-color: var(--drive-blue) !important;
  background: var(--drive-hover) !important;
}

:global(html.dark .drive-page .contract-overview-panel),
:global(html.dark .drive-page .contract-risk-strip),
:global(html.dark .drive-page .contract-visual-panel),
:global(html.dark .drive-page .contract-project-list-panel),
:global(html.dark .drive-page .contract-hero),
:global(html.dark .drive-page .detail-summary),
:global(html.dark .drive-page .flow-panel),
:global(html.dark .drive-page .progress-panel),
:global(html.dark .drive-page .status-panel),
:global(html.dark .drive-page .risk-summary-panel),
:global(html.dark .drive-page .risk-list-panel),
:global(html.dark .drive-page .children-panel),
:global(html.dark .drive-page .actions-panel),
:global(html.dark .drive-page .work-order-panel),
:global(html.dark .drive-page .part-work-order-strip),
:global(html.dark .drive-page .part-flow-band),
:global(html.dark .drive-page .part-demand-panel),
:global(html.dark .drive-page .part-execution-strip),
:global(html.dark .drive-page .part-execution-panel) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card) !important;
  box-shadow: var(--drive-shadow) !important;
}

:global(html.dark .drive-page .contract-kpi-card),
:global(html.dark .drive-page .contract-stage-card),
:global(html.dark .drive-page .contract-risk-chip),
:global(html.dark .drive-page .contract-project-row),
:global(html.dark .drive-page .contract-project-table-row),
:global(html.dark .drive-page .contract-project-compact-card),
:global(html.dark .drive-page .project-node-flow-item),
:global(html.dark .drive-page .project-followup-stat),
:global(html.dark .drive-page .project-followup-risk),
:global(html.dark .drive-page .project-followup-row),
:global(html.dark .drive-page .part-flow-node),
:global(html.dark .drive-page .part-broadcast-item),
:global(html.dark .drive-page .part-demand-trace-card),
:global(html.dark .drive-page .part-check-pill),
:global(html.dark .drive-page .part-demand-type),
:global(html.dark .drive-page .work-order-status-tag),
:global(html.dark .drive-page .status-row),
:global(html.dark .drive-page .risk-summary-row),
:global(html.dark .drive-page .progress-row),
:global(html.dark .drive-page .risk-item-row),
:global(html.dark .drive-page .flow-node),
:global(html.dark .drive-page .execution-record-item) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .contract-stage-card.is-done),
:global(html.dark .drive-page .part-flow-node.is-done),
:global(html.dark .drive-page .part-flow-node.is-success),
:global(html.dark .drive-page .work-order-status-tag.is-success),
:global(html.dark .drive-page .part-check-pill.is-success),
:global(html.dark .drive-page .part-demand-type.is-exclusive) {
  border-color: rgba(79, 208, 138, 0.52) !important;
  background: var(--drive-success-bg) !important;
}

:global(html.dark .drive-page .contract-stage-card.is-running),
:global(html.dark .drive-page .part-flow-node.is-running),
:global(html.dark .drive-page .part-flow-node.is-primary),
:global(html.dark .drive-page .work-order-status-tag.is-running) {
  border-color: rgba(90, 169, 255, 0.5) !important;
  background: var(--drive-primary-bg) !important;
}

:global(html.dark .drive-page .contract-stage-card.is-warning),
:global(html.dark .drive-page .part-flow-node.is-warning),
:global(html.dark .drive-page .work-order-status-tag.is-warning),
:global(html.dark .drive-page .work-order-status-tag.is-quality),
:global(html.dark .drive-page .part-check-pill.is-warning),
:global(html.dark .drive-page .part-demand-type.is-shared) {
  border-color: rgba(240, 183, 90, 0.52) !important;
  background: var(--drive-warning-bg) !important;
}

:global(html.dark .drive-page .contract-stage-card.is-danger),
:global(html.dark .drive-page .contract-project-compact-card.is-danger),
:global(html.dark .drive-page .part-flow-node.is-danger),
:global(html.dark .drive-page .work-order-status-tag.is-danger),
:global(html.dark .drive-page .part-check-pill.is-danger),
:global(html.dark .drive-page .risk-item-row.high) {
  border-color: rgba(255, 127, 127, 0.52) !important;
  background: var(--drive-danger-bg) !important;
}

:global(html.dark .drive-page .contract-project-table-head),
:global(html.dark .drive-page .contract-kpi-card span),
:global(html.dark .drive-page .contract-kpi-card em),
:global(html.dark .drive-page .contract-stage-card span),
:global(html.dark .drive-page .contract-stage-card em),
:global(html.dark .drive-page .contract-project-info span),
:global(html.dark .drive-page .contract-project-meta span),
:global(html.dark .drive-page .contract-project-table-row em),
:global(html.dark .drive-page .contract-project-compact-main em),
:global(html.dark .drive-page .contract-project-compact-meta i),
:global(html.dark .drive-page .project-node-flow-meta span),
:global(html.dark .drive-page .project-followup-stat span),
:global(html.dark .drive-page .project-followup-stat em),
:global(html.dark .drive-page .project-followup-subtitle span),
:global(html.dark .drive-page .project-followup-row span),
:global(html.dark .drive-page .project-followup-row em),
:global(html.dark .drive-page .part-flow-node span),
:global(html.dark .drive-page .part-demand-subtext),
:global(html.dark .drive-page .execution-record-item p),
:global(html.dark .drive-page .progress-main span),
:global(html.dark .drive-page .progress-meta span),
:global(html.dark .drive-page .status-row span),
:global(html.dark .drive-page .risk-summary-row span),
:global(html.dark .drive-page .risk-item-row span),
:global(html.dark .drive-page .risk-item-row em) {
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page .contract-kpi-card strong),
:global(html.dark .drive-page .contract-stage-card strong),
:global(html.dark .drive-page .contract-risk-chip span),
:global(html.dark .drive-page .contract-risk-chip strong),
:global(html.dark .drive-page .contract-project-info strong),
:global(html.dark .drive-page .contract-project-meta em),
:global(html.dark .drive-page .contract-project-table-row strong),
:global(html.dark .drive-page .contract-project-compact-main strong),
:global(html.dark .drive-page .contract-project-compact-status),
:global(html.dark .drive-page .contract-project-compact-meta em),
:global(html.dark .drive-page .project-node-flow-head strong),
:global(html.dark .drive-page .project-node-flow-head em),
:global(html.dark .drive-page .project-followup-stat strong),
:global(html.dark .drive-page .project-followup-subtitle strong),
:global(html.dark .drive-page .project-followup-row strong),
:global(html.dark .drive-page .part-flow-node strong),
:global(html.dark .drive-page .part-demand-material),
:global(html.dark .drive-page .progress-main strong),
:global(html.dark .drive-page .progress-meta em),
:global(html.dark .drive-page .status-row strong),
:global(html.dark .drive-page .risk-summary-row strong),
:global(html.dark .drive-page .risk-item-row strong),
:global(html.dark .drive-page .execution-record-item strong) {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .contract-project-track),
:global(html.dark .drive-page .contract-risk-chip-track),
:global(html.dark .drive-page .project-mold-bar),
:global(html.dark .drive-page .summary-progress),
:global(html.dark .drive-page .part-demand-trace-timeline),
:global(html.dark .drive-page .part-demand-table),
:global(html.dark .drive-page .part-demand-table .el-table__inner-wrapper),
:global(html.dark .drive-page .part-demand-table .el-table__body-wrapper),
:global(html.dark .drive-page .part-demand-table .el-scrollbar__view),
:global(html.dark .drive-page .part-demand-table .el-table__body),
:global(html.dark .drive-page .part-demand-table .el-table__row),
:global(html.dark .drive-page .part-demand-table .el-table__cell) {
  background: var(--drive-card) !important;
}

:global(html.dark .drive-page .part-demand-table .el-table),
:global(html.dark .drive-page .part-work-order-el-table.el-table) {
  --el-table-bg-color: var(--drive-card);
  --el-table-tr-bg-color: var(--drive-card);
  --el-table-header-bg-color: var(--drive-card-soft);
  --el-table-header-text-color: var(--drive-text);
  --el-table-text-color: var(--drive-text);
  --el-table-border-color: var(--drive-line);
  --el-table-row-hover-bg-color: var(--drive-hover);
  background: var(--drive-card) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .part-demand-table th.el-table__cell),
:global(html.dark .drive-page .part-demand-table td.el-table__cell),
:global(html.dark .drive-page .part-demand-table .cell) {
  border-color: var(--drive-line-soft) !important;
  background: var(--drive-card) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .part-demand-table th.el-table__cell) {
  background: var(--drive-card-soft) !important;
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page .contract-project-row:hover),
:global(html.dark .drive-page .contract-project-table-row:hover),
:global(html.dark .drive-page .contract-project-compact-card:hover),
:global(html.dark .drive-page .contract-project-compact-card:focus-visible),
:global(html.dark .drive-page .part-flow-node:hover),
:global(html.dark .drive-page .project-followup-row:hover),
:global(html.dark .drive-page .progress-row:hover),
:global(html.dark .drive-page .risk-item-row:hover) {
  border-color: var(--drive-blue) !important;
  background: var(--drive-hover) !important;
}

:global(html.dark .drive-page .head-actions button) {
  border-color: var(--drive-line-strong) !important;
  background: var(--drive-card-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .head-actions button:hover) {
  border-color: var(--drive-blue) !important;
  background: var(--drive-hover) !important;
}

:global(html.dark .drive-page .tree-list .tree-children) {
  border-left-color: var(--drive-line) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn:hover),
:global(html.dark .drive-page .tree-list .tree-node-btn.is-active) {
  border-color: var(--drive-blue) !important;
  background: var(--drive-active) !important;
  box-shadow: inset 3px 0 0 var(--drive-blue) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn.status-pending),
:global(html.dark .drive-page .tree-list .tree-node-btn.is-active.status-pending) {
  border-color: var(--drive-line) !important;
  background: var(--drive-card-soft) !important;
  box-shadow: inset 3px 0 0 var(--drive-line-strong) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn.status-running),
:global(html.dark .drive-page .tree-list .tree-node-btn.is-active.status-running) {
  border-color: rgba(90, 169, 255, 0.5) !important;
  background: var(--drive-primary-bg) !important;
  box-shadow: inset 3px 0 0 var(--drive-blue) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn.status-shortage),
:global(html.dark .drive-page .tree-list .tree-node-btn.is-active.status-shortage) {
  border-color: rgba(240, 183, 90, 0.52) !important;
  background: var(--drive-warning-bg) !important;
  box-shadow: inset 3px 0 0 var(--drive-amber) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn.status-danger),
:global(html.dark .drive-page .tree-list .tree-node-btn.is-active.status-danger) {
  border-color: rgba(255, 127, 127, 0.52) !important;
  background: var(--drive-danger-bg) !important;
  box-shadow: inset 3px 0 0 var(--drive-red) !important;
}

:global(html.dark .drive-page .tree-list .tree-node-btn.status-done),
:global(html.dark .drive-page .tree-list .tree-node-btn.is-active.status-done) {
  border-color: rgba(79, 208, 138, 0.52) !important;
  background: var(--drive-success-bg) !important;
  box-shadow: inset 3px 0 0 var(--drive-green) !important;
}

:global(html.dark .drive-page .tree-list .node-toggle),
:global(html.dark .drive-page .tree-list .node-name),
:global(html.dark .drive-page .tree-list .node-progress) {
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page .tree-list .node-label),
:global(html.dark .drive-page .tree-list .node-quantity) {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .tree-list .node-count),
:global(html.dark .drive-page .tree-list .tree-node-btn.status-running .node-count),
:global(html.dark .drive-page .tree-list .tree-node-btn.status-shortage .node-count),
:global(html.dark .drive-page .tree-list .tree-node-btn.status-danger .node-count),
:global(html.dark .drive-page .tree-list .tree-node-btn.status-done .node-count) {
  background: var(--drive-track) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .mold-downstream-head span),
:global(html.dark .drive-page .mold-downstream-card p),
:global(html.dark .drive-page .mold-downstream-metric-row span) {
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page .mold-downstream-head strong),
:global(html.dark .drive-page .mold-downstream-metric-row strong) {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .mold-downstream-card.is-danger .mold-downstream-head strong),
:global(html.dark .drive-page .mold-downstream-card.is-danger .mold-downstream-metric-row strong) {
  color: var(--drive-red) !important;
}

:global(html.dark .drive-page .mold-downstream-card.is-warning .mold-downstream-head strong),
:global(html.dark .drive-page .mold-downstream-card.is-warning .mold-downstream-metric-row strong) {
  color: var(--drive-amber) !important;
}

:global(html.dark .drive-page .mold-downstream-card.is-success .mold-downstream-head strong),
:global(html.dark .drive-page .mold-downstream-card.is-success .mold-downstream-metric-row strong) {
  color: var(--drive-green) !important;
}

:global(html.dark .drive-page .mold-downstream-metric-track) {
  background: rgba(234, 241, 248, 0.9) !important;
}

:global(html.dark .drive-page .project-mold-row:hover),
:global(html.dark .drive-page .project-mold-row:focus-visible) {
  border-color: var(--drive-blue) !important;
  background: var(--drive-hover) !important;
  box-shadow: 0 8px 18px rgba(0, 0, 0, 0.22) !important;
  transform: translateY(-1px);
}

:global(html.dark .drive-page .project-mold-row:hover .project-mold-main strong),
:global(html.dark .drive-page .project-mold-row:hover .project-mold-meta em),
:global(html.dark .drive-page .project-mold-row:focus-visible .project-mold-main strong),
:global(html.dark .drive-page .project-mold-row:focus-visible .project-mold-meta em) {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .project-mold-row:hover .project-mold-main span),
:global(html.dark .drive-page .project-mold-row:hover .project-mold-meta span),
:global(html.dark .drive-page .project-mold-row:focus-visible .project-mold-main span),
:global(html.dark .drive-page .project-mold-row:focus-visible .project-mold-meta span) {
  color: var(--drive-muted) !important;
}

:global(html.dark .drive-page .project-node-table tbody tr:hover),
:global(html.dark .drive-page .project-node-table tbody tr:hover td) {
  background: var(--drive-hover) !important;
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .project-node-table tbody tr:hover .project-node-progress-inline span) {
  color: var(--drive-text) !important;
}

:global(html.dark .drive-page .part-demand-table .el-table__body tr:hover > td.el-table__cell),
:global(html.dark .drive-page .part-demand-table .el-table__body tr.hover-row > td.el-table__cell),
:global(html.dark .drive-page .part-work-order-el-table .el-table__body tr:hover > td.el-table__cell),
:global(html.dark .drive-page .part-work-order-el-table .el-table__body tr.hover-row > td.el-table__cell) {
  background: var(--drive-hover) !important;
  color: var(--drive-text) !important;
}

@media (max-width: 1280px) {
  .drive-page {
    grid-template-columns: 320px minmax(760px, 1fr);
    overflow-x: auto;
  }

  .detail-summary {
    grid-template-columns: 1fr;
  }

  .drive-head {
    align-items: center;
  }

  .drive-head-side {
    flex-direction: row;
    align-items: flex-end;
    flex-wrap: wrap;
    justify-content: flex-end;
  }

  .head-insights {
    flex-wrap: wrap;
    justify-content: flex-end;
  }

  .summary-metrics {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .mold-conclusion-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .part-hero-grid,
  .part-detail-grid,
  .part-content-grid {
    grid-template-columns: 1fr;
  }

  .part-flow-list {
    grid-template-columns: repeat(7, minmax(0, 1fr));
  }

  .project-hero-grid,
  .project-middle-grid,
  .project-followup-grid,
  .project-bottom-grid,
  .mold-hero-grid,
  .mold-middle-grid,
  .mold-bottom-grid {
    grid-template-columns: 1fr;
  }

  .project-progress-body {
    grid-template-columns: 1fr;
    justify-items: center;
  }

  .project-progress-meta {
    width: 100%;
  }

  .mold-readiness-flow {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .mold-conclusion-metrics {
    grid-template-columns: 1fr;
  }

  .content-grid {
    grid-template-columns: 1fr;
  }

  .execution-panel,
  .actions-panel,
  .children-panel {
    grid-column: auto;
    grid-row: auto;
  }

  .visual-grid {
    grid-template-columns: 1fr;
  }

  .execution-card-grid {
    grid-template-columns: 1fr;
  }
}
</style>
