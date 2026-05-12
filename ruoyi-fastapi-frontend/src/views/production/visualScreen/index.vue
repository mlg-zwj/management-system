<template>
  <main id="screen" class="screen show-mode" :style="{ visibility: screenReady ? 'visible' : 'hidden' }"><section class="hero">
      <article class="card hero-main">
        <div class="eyebrow">生产可视化大屏</div>
        <div class="hero-top">
          <div class="hero-title">
            <div class="hero-terms">
              <span class="hero-term">工单总览</span>
              <span class="hero-term">执行态势</span>
              <span class="hero-term">报工进度</span>
              <span class="hero-term">完工跟进</span>
              <span class="hero-term">质检处理</span>
              <span class="hero-term">整修闭环</span>
              <span class="hero-term">延期预警</span>
              <span class="hero-term">风险工单</span>
            </div>
            <h1>工单运营看板</h1>
            <p>视觉风格对齐业务后台，按第一阶段范围聚焦工单总览、执行态势、齐套与异常、重点风险工单与固定下钻入口，不做典型蓝屏指挥中心的强展示化风格。</p>
          </div>
          <div class="header-actions">
            <div class="period-switch" aria-label="工单运营看板时间范围">
              <button
                v-for="item in periodOptions"
                :key="item.value"
                :class="['period-btn', { active: selectedPeriodType === item.value }]"
                type="button"
                @click="handlePeriodChange(item.value)"
              >
                {{ item.label }}
              </button>
            </div>
            <button class="ghost-btn" type="button">查看阶段方案</button>
            <button class="ghost-btn" type="button">导出当前快照</button>
          </div>
        </div>
        <div class="hero-overview">
          <div class="hero-kpis">
            <div class="hero-kpi" v-for="item in heroKpiItems" :key="item.key">
              <div class="label">{{ item.label }}</div>
              <div :class="['value', item.valueClass]">{{ item.value }}</div>
              <div class="sub">{{ item.sub }}</div>
            </div>
          </div>
          <div class="hero-focus" v-if="heroFocusItems.length">
            <div class="hero-focus-head">
              <strong>重点工单提醒</strong>
              <span class="hero-focus-tag">{{ heroFocusTag }}</span>
            </div>
            <div class="hero-focus-list">
              <div class="hero-focus-item" v-for="(item, index) in heroFocusItems" :key="`${item.time}-${index}`">
                <span class="time">{{ item.time }}</span>
                <span class="text">{{ item.text }}</span>
              </div>
            </div>
          </div>
        </div>
        <div class="funnel-row">
          <div :class="['funnel-step', item.stepClass]" v-for="item in funnelSteps" :key="item.key">
            <div class="label">{{ item.label }}</div>
            <div :class="['value', item.valueClass]">{{ item.value }}</div>
            <div class="desc">{{ item.desc }}</div>
          </div>
        </div>
        <div class="phase-row">
          <div class="phase-card active">
            <strong>阶段 1</strong>
            <span>工单总览、执行态势、风险暴露</span>
          </div>
          <div class="phase-card">
            <strong>阶段 2</strong>
            <span>工序报工、延期预警、执行联动</span>
          </div>
          <div class="phase-card">
            <strong>阶段 3</strong>
            <span>排产、委外、试模、交付协同</span>
          </div>
          <div class="phase-card">
            <strong>阶段 4</strong>
            <span>全屏展示、轮播、实时刷新优化</span>
          </div>
        </div>
      </article>

      <aside class="card hero-side">
        <div class="time-box">
          <div>
            <strong id="clock">{{ currentTimeText }}</strong>
            <span id="dateText">{{ currentDateText }}</span>
          </div>
          <div class="mode-box">
            <button class="mode-btn active" type="button" data-mode="show">展示模式</button>
            <button class="mode-btn" type="button" data-mode="drive">驾驶模式</button>
          </div>
        </div>
        <div class="hero-side-grid">
          <div class="meta-card meta-card--stat" v-for="item in sideKpiItems" :key="item.key">
            <div class="label">{{ item.label }}</div>
            <div :class="['value', item.valueClass]">{{ item.value }}</div>
            <div :class="['sub', item.subClass]">{{ item.sub }}</div>
          </div>
          <div class="meta-card meta-card--alert">
            <div class="muted">{{ sideAlert.label }}</div>
            <strong>{{ sideAlert.value }}</strong>
          </div>
        </div>
      </aside>
    </section>

    <section class="toolbar drive-only">
      <article class="card toolbar-left">
        <div class="toolbar-head">
          <div>
            <div class="head-note">驾驶模式专属</div>
            <h3>风险筛选</h3>
          </div>
          <div class="section-tag">对应风险口径统一</div>
        </div>
        <div class="filter-row">
          <button class="filter-chip active" type="button" data-filter="all">全部风险</button>
          <button class="filter-chip" type="button" data-filter="异常挂起">异常挂起</button>
          <button class="filter-chip" type="button" data-filter="齐套阻塞">齐套阻塞</button>
          <button class="filter-chip" type="button" data-filter="待处理重排">待处理重排</button>
          <button class="filter-chip" type="button" data-filter="返工工单">返工工单</button>
          <button class="filter-chip" type="button" data-filter="受设变影响">受设变影响</button>
        </div>
      </article>

      <article class="card toolbar-right">
        <div class="toolbar-head">
          <div>
            <div class="head-note">固定下钻入口</div>
            <h3>业务跳转</h3>
          </div>
        </div>
        <div class="route-row">
          <button
            class="route-btn interactive"
            v-for="item in quickRouteItems"
            :key="item.key"
            type="button"
            :data-route-key="item.key"
          >
            <strong>{{ item.label }}</strong>
            <span>{{ item.desc }}</span>
          </button>
        </div>
      </article>
    </section>

    <section class="show-layout show-only">
      <section class="show-section show-mosaic-grid">
        <article class="card panel show-tile show-tile--trend show-tile--status tile-status">
          <div class="chart-shell">
            <div class="chart-canvas">
              <div id="showStatusDistribution" class="echart-box" aria-label="工单状态分布图"></div>
            </div>
          </div>
        </article>

        <article class="card panel show-tile show-tile--trend tile-trend">
          <div class="chart-shell">
            <div class="chart-canvas">
              <div id="showTrendExecution" class="echart-box" aria-label="执行态势趋势图"></div>
            </div>
          </div>
        </article>

        <article class="card panel show-tile show-tile--stream tile-stream">
          <div class="section-head">
            <div>
              <h2>生产实时播报</h2>
            </div>
          </div>
          <div class="stream-ticker-viewport" id="streamBroadcastViewport">
            <div
              class="broadcast-list stream-ticker"
              id="streamBroadcastList"
              :style="streamTickerStyle"
            >
              <div class="broadcast-item" v-for="item in streamBroadcastItems" :key="item.renderKey">
                <i class="broadcast-dot" :style="{ background: item.color }"></i>
                <span class="stream-time">{{ item.time }}</span>
                <div class="stream-line">
                  <strong>{{ item.operator }}</strong>
                  <span>{{ item.action }} {{ item.text }}</span>
                </div>
                <span>{{ item.meta }}</span>
              </div>
            </div>
          </div>
        </article>

        <article class="card panel show-tile tile-risk">
          <div class="risk-matrix-head">
            <div class="legend legend--matrix" aria-label="风险等级说明">
              <span><i style="background:#f56c6c"></i>高风险</span>
              <span><i style="background:#e6a23c"></i>中风险</span>
              <span><i style="background:#409eff"></i>低风险</span>
            </div>
            <h2>风险分级矩阵</h2>
            <div class="chart-tools" aria-label="矩阵工具">
              <button class="chart-tool" id="riskMatrixDataBtn" type="button" title="数据视图" aria-label="数据视图">
                <svg viewBox="0 0 64 64" aria-hidden="true">
                  <path d="M17.5,17.3H33 M17.5,17.3H33 M45.4,29.5h-28 M11.5,2v56H51V14.8L38.4,2H11.5z M38.4,2.2v12.7H51 M45.4,41.7h-28"></path>
                </svg>
              </button>
              <button class="chart-tool" id="riskMatrixRefreshBtn" type="button" title="刷新" aria-label="刷新">
                <svg viewBox="0 0 64 64" aria-hidden="true">
                  <path d="M3.8,33.4 M47,18.9h9.8V8.7 M56.3,20.1 C52.1,9,40.5,0.6,26.8,2.1C12.6,3.7,1.6,16.2,2.1,30.6 M13,41.1H3.1v10.2 M3.7,39.9c4.2,11.1,15.8,19.5,29.5,18 c14.2-1.6,25.2-14.1,24.7-28.5"></path>
                </svg>
              </button>
              <button class="chart-tool" id="riskMatrixSaveBtn" type="button" title="下载图片" aria-label="下载图片">
                <svg viewBox="0 0 64 64" aria-hidden="true">
                  <path d="M4.7,22.9L29.3,45.5L54.7,23.4M4.6,43.6L4.6,58L53.8,58L53.8,43.6M29.2,45.1L29.2,0"></path>
                </svg>
              </button>
            </div>
          </div>
          <div class="chart-canvas">
            <div id="showRiskMatrixChart" class="echart-box" aria-label="风险分级矩阵图"></div>
          </div>
          <div class="risk-matrix-popover" id="riskMatrixPopover" hidden></div>
        </article>

        <article class="card panel show-tile show-tile--donut tile-donut">
          <div class="donut-shell">
            <div class="chart-canvas">
              <div id="showBlockSourcePie" class="echart-box" aria-label="零件齐套检查图"></div>
            </div>
          </div>
        </article>

      </section>
    </section>

    <section class="drive-only">
      <section class="stats">
        <article class="card stat-card">
          <div class="label">工单总数</div>
          <div class="value blue">248</div>
          <div class="sub green">较昨日 +12</div>
        </article>
        <article class="card stat-card">
          <div class="label">待排产</div>
          <div class="value amber">36</div>
          <div class="sub amber">需优先处理 8 单</div>
        </article>
        <article class="card stat-card">
          <div class="label">执行中</div>
          <div class="value blue">100</div>
          <div class="sub green">主链路总体平稳</div>
        </article>
        <article class="card stat-card">
          <div class="label">工单完成率</div>
          <div class="value green">78%</div>
          <div class="sub green">较上周 +4.6%</div>
        </article>
      </section>

      <section class="signal-grid">
        <article class="card panel cascade-panel">
          <div class="section-head">
            <div>
              <div class="head-note">数据级联</div>
              <h2>合同 / 项目 / 模具展开</h2>
            </div>
            <div class="section-tag">按当前时间范围</div>
          </div>
          <div class="cascade-list" id="cascadeList">
            <div class="cascade-empty">暂无级联数据</div>
          </div>
        </article>

        <article class="card panel">
          <div class="section-head">
            <div>
              <div class="head-note">工单总览</div>
              <h2>工单状态分布</h2>
            </div>
            <div class="section-tag">聚焦执行口径</div>
          </div>
          <div class="dist-list">
            <div class="dist-item">
              <span>待排产</span>
              <div class="bar"><span style="width:32%"></span></div>
              <strong>36</strong>
            </div>
            <div class="dist-item">
              <span>已排产</span>
              <div class="bar"><span style="width:68%"></span></div>
              <strong>81</strong>
            </div>
            <div class="dist-item">
              <span>执行中</span>
              <div class="bar"><span style="width:84%"></span></div>
              <strong>100</strong>
            </div>
            <div class="dist-item">
              <span>暂停</span>
              <div class="bar"><span class="red" style="width:18%"></span></div>
              <strong>14</strong>
            </div>
            <div class="dist-item">
              <span>待质检</span>
              <div class="bar"><span class="amber" style="width:22%"></span></div>
              <strong>18</strong>
            </div>
            <div class="dist-item">
              <span>已完工</span>
              <div class="bar"><span class="green" style="width:58%"></span></div>
              <strong>72</strong>
            </div>
          </div>
          <div class="legend">
            <span><i style="background:#409eff"></i>计划与执行状态</span>
            <span><i style="background:#e6a23c"></i>待处理节点</span>
            <span><i style="background:#f56c6c"></i>异常阻塞</span>
          </div>
        </article>

        <article class="focus-grid">
          <div class="card focus-card">
            <div class="muted">今日开工 / 完工 / 工时</div>
            <strong>19 / 11 / 126h</strong>
          </div>
          <div class="two-col">
            <div class="signal-card">
              <div class="muted">即将延期</div>
              <strong class="amber">21</strong>
              <div class="hint">24 小时内重点跟踪</div>
            </div>
            <div class="signal-card">
              <div class="muted">已延期</div>
              <strong class="red">12</strong>
              <div class="hint">高优先级工单需立即下钻</div>
            </div>
            <div class="signal-card">
              <div class="muted">齐套阻塞</div>
              <strong class="amber">17</strong>
              <div class="hint">来料与 BOM 缺项并发</div>
            </div>
            <div class="signal-card">
              <div class="muted">返工工单</div>
              <strong class="red">7</strong>
              <div class="hint">集中在精加工与装配段</div>
            </div>
          </div>
        </article>
      </section>

      <section class="signal-grid">
        <article class="card panel">
          <div class="section-head">
            <div>
              <div class="head-note">齐套与异常</div>
              <h2>阻塞信号</h2>
            </div>
            <div class="section-tag">按工单口径</div>
          </div>
          <div class="two-col">
            <div class="signal-card">
              <div class="muted">齐套阻塞</div>
              <strong class="amber">17</strong>
              <div class="hint">其中 BOM 缺项 6 单，来料不足 8 单，替代件待确认 3 单。</div>
            </div>
            <div class="signal-card">
              <div class="muted">待处理重排</div>
              <strong class="blue">8</strong>
              <div class="hint">对执行计划影响最大，建议与排产联动处理。</div>
            </div>
            <div class="signal-card">
              <div class="muted">异常挂起</div>
              <strong class="red">14</strong>
              <div class="hint">设备异常 5 单，工艺异常 4 单，质量异常 3 单，其它 2 单。</div>
            </div>
            <div class="signal-card">
              <div class="muted">返工工单</div>
              <strong class="red">7</strong>
              <div class="hint">返工集中在精加工与装配段，需结合报工继续跟踪。</div>
            </div>
          </div>
        </article>

        <article class="card panel">
          <div class="section-head">
            <div>
              <div class="head-note">风险口径统一</div>
              <h2>风险摘要</h2>
            </div>
            <div class="section-tag">一期建议统一定义</div>
          </div>
          <div class="dist-list">
            <div class="dist-item">
              <span>待处理重排</span>
              <div class="bar"><span class="amber" style="width:48%"></span></div>
              <strong>8</strong>
            </div>
            <div class="dist-item">
              <span>受设变影响</span>
              <div class="bar"><span class="red" style="width:36%"></span></div>
              <strong>5</strong>
            </div>
            <div class="dist-item">
              <span>已延期</span>
              <div class="bar"><span class="red" style="width:72%"></span></div>
              <strong>12</strong>
            </div>
            <div class="dist-item">
              <span>即将延期</span>
              <div class="bar"><span class="amber" style="width:80%"></span></div>
              <strong>21</strong>
            </div>
            <div class="dist-item">
              <span>BOM 阻塞</span>
              <div class="bar"><span class="green" style="width:52%"></span></div>
              <strong>6</strong>
            </div>
          </div>
          <div class="footer-note">
            <span>建议由聚合接口统一输出风险口径，避免前端拼装。</span>
            <span>推荐接口: GET /production/visual-screen/overview</span>
          </div>
        </article>
      </section>

      <section class="card panel">
        <div class="section-head">
          <div>
            <div class="head-note">底部重点工单风险区</div>
            <h2>风险工单列表</h2>
          </div>
          <div class="section-tag">落点: workOrder / execution-detail</div>
        </div>
        <div class="table-area">
          <div class="table-shell">
            <table>
              <thead>
                <tr>
                  <th>工单编号</th>
                  <th>项目 / 产品</th>
                  <th>当前环节</th>
                  <th>风险类型</th>
                  <th>责任班组</th>
                  <th>预计延期</th>
                  <th>建议下钻</th>
                </tr>
              </thead>
              <tbody id="riskTableBody">
                <tr class="risk-row is-active" data-risk="异常挂起" data-code="WO-20260508-017" data-project="新能源电池盒模具 A12" data-step="精加工" data-team="二车间白班" data-delay="18 小时" data-route="工单执行详情" data-path="/production/workOrder-execution/index/1782" data-reason="设备主轴振动超阈值，当前工序挂起，已触发维修协同。">
                  <td>
                    WO-20260508-017
                    <div class="route-chip">/production/workOrder-execution/index/1782</div>
                  </td>
                  <td>新能源电池盒模具 A12</td>
                  <td>精加工</td>
                  <td><span class="badge red">异常挂起</span></td>
                  <td>二车间白班</td>
                  <td>18 小时</td>
                  <td class="route-text">工单执行详情</td>
                </tr>
                <tr class="risk-row" data-risk="齐套阻塞" data-code="WO-20260508-009" data-project="医疗外壳模具 C07" data-step="装配前齐套" data-team="装配组" data-delay="12 小时" data-route="零件齐套检查" data-path="/production/partCheck/index" data-reason="镶件缺料且替代件待确认，已影响装配开工窗口。">
                  <td>
                    WO-20260508-009
                    <div class="route-chip">/production/partCheck/index</div>
                  </td>
                  <td>医疗外壳模具 C07</td>
                  <td>装配前齐套</td>
                  <td><span class="badge amber">齐套阻塞</span></td>
                  <td>装配组</td>
                  <td>12 小时</td>
                  <td class="route-text">零件齐套检查</td>
                </tr>
                <tr class="risk-row" data-risk="待处理重排" data-code="WO-20260508-023" data-project="家电面板模具 B03" data-step="排产待确认" data-team="计划调度组" data-delay="6 小时" data-route="工单管理" data-path="/production/workOrder" data-reason="前序资源冲突，排产批次需要人工确认重排策略。">
                  <td>
                    WO-20260508-023
                    <div class="route-chip">/production/workOrder</div>
                  </td>
                  <td>家电面板模具 B03</td>
                  <td>排产待确认</td>
                  <td><span class="badge blue">待处理重排</span></td>
                  <td>计划调度组</td>
                  <td>6 小时</td>
                  <td class="route-text">工单管理</td>
                </tr>
                <tr class="risk-row" data-risk="返工工单" data-code="WO-20260508-031" data-project="连接器端子模具 D19" data-step="试切后修模" data-team="修模组" data-delay="9 小时" data-route="异常上报" data-path="/production/exception/index" data-reason="试切尺寸偏差超差，返工后需重新校模并复检。">
                  <td>
                    WO-20260508-031
                    <div class="route-chip">/production/exception/index</div>
                  </td>
                  <td>连接器端子模具 D19</td>
                  <td>试切后修模</td>
                  <td><span class="badge red">返工工单</span></td>
                  <td>修模组</td>
                  <td>9 小时</td>
                  <td class="route-text">异常上报</td>
                </tr>
                <tr class="risk-row" data-risk="受设变影响" data-code="WO-20260508-004" data-project="消费电子结构件模具 E02" data-step="BOM 校核" data-team="工程工艺组" data-delay="24 小时" data-route="工单工作台" data-path="/production/workOrder-workspace/index" data-reason="客户变更结构参数，BOM 与工艺卡需同步修订后才能放行。">
                  <td>
                    WO-20260508-004
                    <div class="route-chip">/production/workOrder-workspace/index</div>
                  </td>
                  <td>消费电子结构件模具 E02</td>
                  <td>BOM 校核</td>
                  <td><span class="badge amber">受设变影响</span></td>
                  <td>工程工艺组</td>
                  <td>24 小时</td>
                  <td class="route-text">工单工作台</td>
                </tr>
              </tbody>
            </table>
          </div>

          <aside class="detail-panel" id="detailPanel">
            <small>驾驶模式联动详情</small>
            <h3>风险工单聚焦</h3>
            <div class="detail-code" id="detailCode">WO-20260508-017</div>
            <div class="detail-list">
              <div class="detail-item">
                <span>项目 / 产品</span>
                <strong id="detailProject">新能源电池盒模具 A12</strong>
              </div>
              <div class="detail-item">
                <span>当前环节</span>
                <strong id="detailStep">精加工</strong>
              </div>
              <div class="detail-item">
                <span>风险类型</span>
                <strong id="detailRisk">异常挂起</strong>
              </div>
              <div class="detail-item">
                <span>责任班组 / 预计延期</span>
                <strong id="detailTeam">二车间白班 / 18 小时</strong>
              </div>
              <div class="detail-item">
                <span>风险说明</span>
                <strong id="detailReason">设备主轴振动超阈值，当前工序挂起，已触发维修协同。</strong>
              </div>
            </div>
            <div class="detail-actions">
              <div class="detail-action interactive">
                <div>
                  <strong id="detailRouteName">进入工单执行详情</strong>
                  <span>静态原型中的建议下钻入口</span>
                </div>
                <span id="detailPath">/production/workOrder-execution/index/1782</span>
              </div>
              <div class="detail-action interactive">
                <div>
                  <strong>查看同类风险</strong>
                  <span>可映射到带筛选条件的业务列表页</span>
                </div>
                <span id="detailFilterText">筛选: 异常挂起</span>
              </div>
            </div>
          </aside>
        </div>
        <div class="footer-note">
          <span>页面边界: 只展示、预警、跳转，不在大屏直接录入执行动作。</span>
          <span id="updateStamp">{{ updateStampText }}</span>
        </div>
      </section>
    </section>
  </main>
</template>

<script setup name="ProductionVisualScreen">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getVisualScreenOverview, getVisualScreenRiskList } from '@/api/production/visualScreen'

const router = useRouter()
const screenReady = ref(false)
const periodOptions = [
  { label: '今日', value: 'today' },
  { label: '近7天', value: '7days' },
  { label: '本月', value: 'month' }
]
const selectedPeriodType = ref('month')
const quickRouteItems = [
  { key: 'workOrder', label: '工单管理', desc: '待排产 / 执行中' },
  { key: 'execution', label: '执行详情', desc: '当前选中风险单' },
  { key: 'workspace', label: '工单工作台', desc: '齐套 / BOM / 设变' },
  { key: 'procedureReport', label: '工序报工', desc: '报工与工时' },
  { key: 'partCheck', label: '齐套检查', desc: '缺料与齐套' },
  { key: 'exception', label: '异常上报', desc: '异常与返工' },
  { key: 'schedule', label: '排产调度', desc: '计划与重排' }
]
const heroKpiItems = ref([
  { key: 'todayStarted', label: '今日开工', value: '0', valueClass: 'blue', sub: '今日实际开工' },
  { key: 'todayCompleted', label: '今日完工', value: '0', valueClass: 'green', sub: '今日实际完工' },
  { key: 'pendingQuality', label: '待质检', value: '0', valueClass: 'amber', sub: '检验队列排队' },
  { key: 'rework', label: '整修中', value: '0', valueClass: 'red', sub: '返工工单待复判' },
  { key: 'overdue', label: '延期新增', value: '0', valueClass: 'red', sub: '重点工单需跟踪' }
])
const heroFocusTag = ref('0 条待跟进')
const heroFocusItems = ref([])
const streamBroadcastSourceItems = ref([])
const streamBroadcastItems = ref([
  { key: 'empty', time: '--', operator: '系统', action: '暂无播报', text: '工单 --', meta: '--', color: '#409eff' }
])
const streamTickerOffset = ref(0)
const streamTickerTransition = ref(false)
const streamTickerStyle = computed(() => ({
  transform: `translateY(-${streamTickerOffset.value}px)`,
  transition: streamTickerTransition.value ? 'transform 420ms ease' : 'none'
}))
const funnelSteps = ref([
  { key: 'issued', label: '下达', value: '0', desc: '业务起点', stepClass: 'is-blue', valueClass: 'blue' },
  { key: 'material', label: '领料', value: '0', desc: '进入备料', stepClass: 'is-blue', valueClass: 'blue' },
  { key: 'started', label: '开工', value: '0', desc: '现场开工', stepClass: 'is-green', valueClass: 'green' },
  { key: 'reported', label: '报工', value: '0', desc: '执行确认', stepClass: 'is-amber', valueClass: 'amber' },
  { key: 'completed', label: '完工', value: '0', desc: '完工闭环', stepClass: 'is-green', valueClass: 'green' },
  { key: 'quality', label: '质检', value: '0', desc: '质量放行', stepClass: 'is-amber', valueClass: 'amber' },
  { key: 'rework', label: '整修', value: '0', desc: '返工处理', stepClass: 'is-red', valueClass: 'red' },
  { key: 'archived', label: '归档', value: '0', desc: '流程闭环', stepClass: 'is-blue', valueClass: 'blue' }
])
const currentTimeText = ref('--:--:--')
const currentDateText = ref('--')
const updateStampText = ref('模拟数据更新时间: --')
const sideSummary = ref({})
const sideAbnormal = ref({})
const sideKpiItems = computed(() => {
  const summary = sideSummary.value || {}
  const total = Number(summary.totalWorkOrders || 0)
  const inProgress = Number(summary.inProgressWorkOrders || 0)
  const inProgressRate = total ? Math.round((inProgress / total) * 100) : 0
  return [
    { key: 'total', label: '工单总数', value: numberText(summary.totalWorkOrders), valueClass: 'blue', sub: `待排产 ${numberText(summary.pendingScheduleWorkOrders)}`, subClass: 'green' },
    { key: 'inProgress', label: '执行中', value: numberText(summary.inProgressWorkOrders), valueClass: 'blue', sub: `在制工单占比 ${inProgressRate}%`, subClass: 'green' },
    { key: 'overdue', label: '已延期', value: numberText(summary.overdueWorkOrders), valueClass: 'red', sub: '重点工单需跟踪', subClass: 'red' },
    { key: 'completionRate', label: '工单完成率', value: percentText(summary.completionRate), valueClass: 'green', sub: `已完工 ${numberText(summary.completedWorkOrders)}`, subClass: 'green' }
  ]
})
const sideAlert = computed(() => ({ label: '异常挂起', value: `${numberText(sideAbnormal.value?.abnormalWorkOrders)} 单` }))
let latestOverview = {}
let latestRisk = {}
let refreshTimer = 0
let clockTimer = 0
let streamTickerTimer = 0
let streamTickerResetTimer = 0
const ECHARTS_CDN = 'https://cdn.jsdelivr.net/npm/echarts@6/dist/echarts.min.js'

onMounted(async () => {
  await nextTick()
  setVisualScreenPageClass(true)
  resetVisualScreenScroll()
  startClock()
  await ensureEcharts()
  let initialDataLoaded = false
  try {
    await fetchStageOneData()
    initialDataLoaded = true
  } catch (error) {
    console.error('加载生产可视化大屏首屏数据失败', error)
  }
  initStaticVisualScreen()
  if (initialDataLoaded) {
    applyWorkOrderStage(latestOverview, latestRisk, { animation: false })
    screenReady.value = true
    resetVisualScreenScroll()
  }
  refreshTimer = window.setInterval(loadStageOneData, 60000)
})

onBeforeUnmount(() => {
  if (refreshTimer) {
    window.clearInterval(refreshTimer)
    refreshTimer = 0
  }
  if (clockTimer) {
    window.clearInterval(clockTimer)
    clockTimer = 0
  }
  stopStreamTicker()
  setVisualScreenPageClass(false)
  if ('scrollRestoration' in window.history) {
    window.history.scrollRestoration = 'auto'
  }
})

function startClock() {
  updateClockText()
  if (clockTimer) window.clearInterval(clockTimer)
  clockTimer = window.setInterval(updateClockText, 1000)
}

function resetVisualScreenScroll() {
  const scrollContainers = [
    document.querySelector('.fixed-header + .app-main'),
    document.querySelector('.app-main'),
    document.scrollingElement,
    document.documentElement,
    document.body
  ].filter(Boolean)
  window.requestAnimationFrame(() => {
    scrollContainers.forEach((node) => {
      node.scrollTop = 0
    })
    window.scrollTo(0, 0)
  })
}

function setVisualScreenPageClass(enabled) {
  document.documentElement.classList.toggle('visual-screen-page', enabled)
  document.body.classList.toggle('visual-screen-page', enabled)
  document.querySelector('.app-main')?.classList.toggle('visual-screen-app-main', enabled)
  if (!enabled) {
    setVisualScreenModeClass('')
  }
}

function setVisualScreenModeClass(mode) {
  const targets = [
    document.documentElement,
    document.body,
    document.querySelector('.app-main')
  ].filter(Boolean)
  targets.forEach((target) => {
    target.classList.remove('visual-screen-show-mode', 'visual-screen-drive-mode')
    if (mode === 'show') target.classList.add('visual-screen-show-mode')
    if (mode === 'drive') target.classList.add('visual-screen-drive-mode')
  })
}

if ('scrollRestoration' in window.history) {
  window.history.scrollRestoration = 'manual'
}

function updateClockText() {
  const formatted = formatClockDate(new Date())
  currentTimeText.value = formatted.time
  currentDateText.value = formatted.date
  updateStampText.value = `模拟数据更新时间: ${formatted.date} ${formatted.time}`
}

function formatClockDate(date) {
  const pad = (value) => String(value).padStart(2, '0')
  const week = ['日', '一', '二', '三', '四', '五', '六'][date.getDay()]
  return {
    time: [pad(date.getHours()), pad(date.getMinutes()), pad(date.getSeconds())].join(':'),
    date: `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} 星期${week}`
  }
}

function initStaticVisualScreen() {
  const echarts = window.echarts;
    const screen = document.getElementById("screen");
    const modeButtons = Array.from(document.querySelectorAll(".mode-btn"));
    const filterButtons = Array.from(document.querySelectorAll(".filter-chip"));
    const riskRows = Array.from(document.querySelectorAll(".risk-row"));
    const detailCode = document.getElementById("detailCode");
    const detailProject = document.getElementById("detailProject");
    const detailStep = document.getElementById("detailStep");
    const detailRisk = document.getElementById("detailRisk");
    const detailTeam = document.getElementById("detailTeam");
    const detailReason = document.getElementById("detailReason");
    const detailRouteName = document.getElementById("detailRouteName");
    const detailPath = document.getElementById("detailPath");
    const detailFilterText = document.getElementById("detailFilterText");
    const chartInstances = [];
    const chartRegistry = {};
    const chartTypeStorageKey = "production-visual-screen-chart-types";
    const fallbackRiskMatrixRows = [
      [
        { title: "受设变影响", count: 0, desc: "图纸/BOM 变更待同步", level: "is-mid" },
        { title: "齐套阻塞", count: 0, desc: "待排产/齐套前置阻塞", level: "is-warn" },
        { title: "异常挂起", count: 0, desc: "设备 / 工艺 / 质量异常", level: "is-high" }
      ],
      [
        { title: "返工工单", count: 0, desc: "整修闭环待完成", level: "is-low" },
        { title: "即将延期", count: 0, desc: "已超期或交期风险工单", level: "is-warn" },
        { title: "待处理重排", count: 0, desc: "计划调整待确认", level: "is-low" }
      ],
      [
        { title: "排产待确认", count: 0, desc: "资源窗口待锁定", level: "is-low" },
        { title: "质检排队", count: 0, desc: "待检工单排队中", level: "is-low" },
        { title: "外协待回厂", count: 0, desc: "外协件到厂节拍波动", level: "is-low" }
      ]
    ];

    function initStreamTicker() {
      const viewport = document.getElementById("streamBroadcastViewport");
      const list = document.getElementById("streamBroadcastList");
      if (!viewport || !list || list.children.length < 2) return;

      let timer = 0;
      let paused = false;
      let animating = false;
      const stayDuration = 2400;
      const slideDuration = 420;

      function getGap() {
        const styles = window.getComputedStyle(list);
        return parseFloat(styles.rowGap || styles.gap || "0") || 0;
      }

      function getStepMetrics() {
        const firstItem = list.firstElementChild;
        if (!firstItem) return { stepHeight: 0, visibleHeight: 0 };
        const gap = getGap();
        const itemHeight = firstItem.getBoundingClientRect().height;
        const visibleCount = Math.min(4, list.children.length);
        return {
          stepHeight: itemHeight + gap,
          visibleHeight: itemHeight * visibleCount + gap * Math.max(visibleCount - 1, 0)
        };
      }

      function applyViewportHeight() {
        const { visibleHeight } = getStepMetrics();
        if (visibleHeight) {
          viewport.style.height = `${visibleHeight}px`;
          viewport.style.maxHeight = `${visibleHeight}px`;
        }
      }

      function rotateOnce() {
        if (paused || animating) return;
        const firstItem = list.firstElementChild;
        if (!firstItem) return;
        const { stepHeight } = getStepMetrics();
        if (!stepHeight) return;

        animating = true;
        list.appendChild(firstItem.cloneNode(true));
        list.style.transition = `transform ${slideDuration}ms ease`;
        list.style.transform = `translateY(-${stepHeight}px)`;

        window.setTimeout(() => {
          firstItem.remove();
          list.style.transition = "none";
          list.style.transform = "translateY(0)";
          void list.offsetHeight;
          animating = false;
        }, slideDuration + 40);
      }

      function startTicker() {
        stopTicker();
        timer = window.setInterval(rotateOnce, stayDuration);
      }

      function stopTicker() {
        if (timer) {
          window.clearInterval(timer);
          timer = 0;
        }
      }

      applyViewportHeight();

      viewport.addEventListener("mouseenter", () => {
        paused = true;
      });
      viewport.addEventListener("mouseleave", () => {
        paused = false;
      });

      window.addEventListener("resize", () => {
        applyViewportHeight();
      });

      document.addEventListener("visibilitychange", () => {
        if (document.hidden) {
          paused = true;
        } else {
          paused = false;
        }
      });

      startTicker();
    }


    function setMode(mode) {
      if (mode === "drive") {
        screen.classList.remove("show-mode");
        screen.classList.add("drive-mode");
        setVisualScreenModeClass("drive");
      } else {
        screen.classList.add("show-mode");
        screen.classList.remove("drive-mode");
        setVisualScreenModeClass("show");
        resetVisualScreenScroll();
      }
    }

    function setActiveRow(row) {
      riskRows.forEach((item) => item.classList.remove("is-active"));
      row.classList.add("is-active");
      detailCode.textContent = row.dataset.code || "--";
      detailProject.textContent = row.dataset.project || "--";
      detailStep.textContent = row.dataset.step || "--";
      detailRisk.textContent = row.dataset.risk || "--";
      detailTeam.textContent = `${row.dataset.team || "--"} / ${row.dataset.delay || "--"}`;
      detailReason.textContent = row.dataset.reason || "--";
      detailRouteName.textContent = `进入${row.dataset.route || "目标页面"}`;
      detailPath.textContent = row.dataset.path || "--";
      detailFilterText.textContent = `筛选: ${row.dataset.risk || "--"}`;
    }

    function applyFilter(filter) {
      const visibleRows = [];
      riskRows.forEach((row) => {
        const matched = filter === "all" || row.dataset.risk === filter;
        row.style.display = matched ? "" : "none";
        if (matched) visibleRows.push(row);
      });
      const current = visibleRows.find((row) => row.classList.contains("is-active"));
      if (!current && visibleRows[0]) {
        setActiveRow(visibleRows[0]);
      }
    }

    function readChartTypeMemory() {
      try {
        return JSON.parse(localStorage.getItem(chartTypeStorageKey) || "{}");
      } catch (error) {
        return {};
      }
    }

    function saveChartTypeMemory(memory) {
      try {
        localStorage.setItem(chartTypeStorageKey, JSON.stringify(memory));
      } catch (error) {
      }
    }

    function getStoredChartType(id) {
      const memory = readChartTypeMemory();
      return memory[id] === "bar" ? "bar" : "line";
    }

    function setStoredChartType(id, type) {
      const memory = readChartTypeMemory();
      memory[id] = type === "bar" ? "bar" : "line";
      saveChartTypeMemory(memory);
    }

    function cloneOption(option) {
      if (Array.isArray(option)) {
        return option.map((item) => cloneOption(item));
      }
      if (option && typeof option === "object") {
        const next = {};
        Object.keys(option).forEach((key) => {
          next[key] = cloneOption(option[key]);
        });
        return next;
      }
      return option;
    }

    function applyStoredSeriesType(option, type) {
      const nextOption = cloneOption(option);
      const seriesType = type === "bar" ? "bar" : "line";
      nextOption.xAxis.boundaryGap = seriesType === "bar";
      nextOption.series = nextOption.series.map((item) => {
        const nextSeries = { ...item, type: seriesType };
        if (seriesType === "bar") {
          nextSeries.symbol = "none";
          nextSeries.barMaxWidth = 26;
          nextSeries.itemStyle = {
            ...(nextSeries.itemStyle || {}),
            borderRadius: [4, 4, 0, 0]
          };
          delete nextSeries.areaStyle;
        } else {
          nextSeries.symbol = item.symbol || "circle";
          delete nextSeries.barMaxWidth;
          delete nextSeries.itemStyle;
          if (item.areaStyle) {
            nextSeries.areaStyle = item.areaStyle;
          }
        }
        return nextSeries;
      });
      return nextOption;
    }

    function getChartSeriesType(chart) {
      const option = chart.getOption();
      const seriesType = option && option.series && option.series[0] && option.series[0].type;
      return seriesType === "bar" ? "bar" : "line";
    }

    function trendExecutionOption(trend = {}) {
      return baseLineOption({
        title: "开工与完工趋势",
        subtext: "",
        noSubtext: true,
        boundaryGap: false,
        labels: trend.labels || [],
        legend: ["开工数量", "完工数量"],
        colors: ["#58b7ff", "#2bb673"],
        series: [
          {
            name: "开工数量",
            type: "line",
            smooth: false,
            symbol: "circle",
            symbolSize: 7,
            data: (trend.started || []).map((value) => Number(value || 0)),
            areaStyle: { color: "rgba(88,183,255,0.10)" },
            lineStyle: { width: 3 }
          },
          {
            name: "完工数量",
            type: "line",
            smooth: false,
            symbol: "circle",
            symbolSize: 7,
            data: (trend.completed || []).map((value) => Number(value || 0)),
            lineStyle: { width: 3 }
          }
        ]
      });
    }

    function rebuildTrendOption(chartId) {
      return applyStoredSeriesType(trendExecutionOption(latestOverview.trend || {}), getStoredChartType(chartId));
    }

    function rebuildStatusOption() {
      return statusBarOption(latestOverview.statusDistribution || []);
    }

    function rebuildBlockSourcePieOption() {
      return blockSourcePieOption(latestRisk.blockSource || {});
    }

    function riskCellColor(level) {
      if (level === "is-high") return "#fbe3e3";
      if (level === "is-warn") return "#fff0cf";
      return "#e8f0ff";
    }

    function riskMatrixOption(rows = []) {
      const matrixRows = rows.length ? rows : fallbackRiskMatrixRows;
      const xData = ["低紧急", "中紧急", "高紧急"].map((value) => ({ value }));
      const yData = ["高影响", "中影响", "低影响"].map((value) => ({ value }));
      const cells = matrixRows.flatMap((row, rowIndex) =>
        row.map((item, colIndex) => ({
          value: [xData[colIndex].value, yData[rowIndex].value, item.count],
          title: item.title,
          count: item.count,
          desc: item.desc,
          level: item.level,
          animationDelay: (rowIndex * 3 + colIndex) * 60,
          itemStyle: {
            color: riskCellColor(item.level),
            borderColor: "#d9e3f1",
            borderWidth: 1
          }
        }))
      );

      return {
        animation: true,
        animationDuration: 700,
        animationDurationUpdate: 500,
        animationEasing: "cubicOut",
        animationEasingUpdate: "cubicInOut",
        tooltip: {
          trigger: "item",
          formatter: (params) => {
            const data = params.data || {};
            return `${data.title || "--"}<br/>${data.count || "--"} 单<br/>${data.desc || "--"}`;
          }
        },
        matrix: {
          x: {
            data: xData,
            levels: [
              {
                levelSize: 32
              }
            ]
          },
          y: {
            data: yData,
            levels: [
              {
                levelSize: 56
              }
            ]
          },
          left: 6,
          right: 6,
          top: 4,
          bottom: 4
        },
        series: {
          type: "heatmap",
          coordinateSystem: "matrix",
          data: cells,
          animationDelay: (idx) => idx * 60,
          animationDuration: 650,
          label: {
            show: true,
            align: "center",
            verticalAlign: "middle",
            formatter: (params) => {
              const data = params.data || {};
              return `{title|${data.title || "--"} ${data.count || "--"}}\n{desc|${data.desc || "--"}}`;
            },
            rich: {
              title: {
                color: "#163253",
                fontSize: 15,
                fontWeight: 700,
                lineHeight: 17,
                align: "center"
              },
              desc: {
                color: "#415a7c",
                fontSize: 12,
                lineHeight: 17,
                align: "center"
              }
            }
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: "rgba(22,50,83,0.12)"
            }
          }
        }
      };
    }

    function refreshChartById(chartId) {
      const chart = chartRegistry[chartId];
      if (!chart) return;

      if (chartId === "showRiskMatrixChart") {
        chart.clear();
        chart.setOption(riskMatrixOption(latestRisk.riskMatrix || []), true);
        return;
      }

      if (chartId === "showStatusDistribution") {
        chart.clear();
        chart.setOption(rebuildStatusOption(), true);
        return;
      }

      if (chartId === "showTrendExecution") {
        chart.clear();
        chart.setOption(rebuildTrendOption(chartId), true);
        return;
      }

      if (chartId === "showBlockSourcePie") {
        chart.clear();
        chart.setOption(rebuildBlockSourcePieOption(), true);
      }
    }

    function closeRiskMatrixPopover() {
      const popover = document.getElementById("riskMatrixPopover");
      if (!popover) return;
      popover.hidden = true;
      popover.classList.remove("is-open");
    }

    function toggleRiskMatrixPopover() {
      const popover = document.getElementById("riskMatrixPopover");
      if (!popover) return;
      const willOpen = popover.hidden;
      popover.textContent = willOpen ? JSON.stringify(latestRisk.riskMatrix || [], null, 2) : "";
      popover.hidden = !willOpen;
      popover.classList.toggle("is-open", willOpen);
    }

    function downloadRiskMatrixImage() {
      const chart = chartRegistry.showRiskMatrixChart;
      if (!chart) return;
      const link = document.createElement("a");
      link.href = chart.getDataURL({
        type: "png",
        pixelRatio: 2,
        backgroundColor: "#ffffff"
      });
      link.download = "risk-matrix.png";
      link.click();
    }

    function bindRiskMatrixTools() {
      const dataBtn = document.getElementById("riskMatrixDataBtn");
      const refreshBtn = document.getElementById("riskMatrixRefreshBtn");
      const saveBtn = document.getElementById("riskMatrixSaveBtn");

      if (dataBtn && !dataBtn.dataset.bound) {
        dataBtn.dataset.bound = "1";
        dataBtn.addEventListener("click", (event) => {
          event.stopPropagation();
          toggleRiskMatrixPopover();
        });
      }

      if (refreshBtn && !refreshBtn.dataset.bound) {
        refreshBtn.dataset.bound = "1";
        refreshBtn.addEventListener("click", () => refreshChartById("showRiskMatrixChart"));
      }

      if (saveBtn && !saveBtn.dataset.bound) {
        saveBtn.dataset.bound = "1";
        saveBtn.addEventListener("click", downloadRiskMatrixImage);
      }

      if (!document.body.dataset.riskMatrixToolsBound) {
        document.body.dataset.riskMatrixToolsBound = "1";
        document.addEventListener("click", closeRiskMatrixPopover);
      }
    }

    function baseLineOption({
      title,
      subtext,
      legend,
      colors,
      series,
      labels = [],
      yFormatter = "{value}",
      yMax = null,
      noSubtext = false,
      boundaryGap = false
    }) {
      return {
        color: colors,
        animation: true,
        animationDuration: 700,
        animationDurationUpdate: 500,
        animationEasing: "cubicOut",
        animationEasingUpdate: "cubicInOut",
        title: {
          text: title,
          subtext: subtext,
          left: "center",
          top: 0,
          textStyle: {
            color: "#163253",
            fontSize: 16,
            fontWeight: 700
          },
          subtextStyle: {
            color: "#6e86a3",
            fontSize: 10,
            lineHeight: noSubtext ? 0 : 14
          }
        },
        tooltip: {
          trigger: "axis"
        },
        toolbox: {
          show: true,
          top: -10,
          right: 6,
          itemSize: 14,
          itemGap: 10,
          iconStyle: {
            borderColor: "#7f9fc9"
          },
          emphasis: {
            iconStyle: {
              borderColor: "#409eff"
            }
          },
          feature: {
            magicType: {
              type: ["line", "bar"]
            },
            dataView: {
              readOnly: true
            },
            myRefresh: {
              show: true,
              title: "刷新",
              icon: "path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6",
              onclick: () => refreshChartById("showTrendExecution")
            },
            saveAsImage: {}
          }
        },
        legend: {
          data: legend,
          top: 2,
          left: 8,
          itemWidth: 10,
          itemHeight: 10,
          textStyle: {
            color: "#163253",
            fontSize: 11
          }
        },
        grid: {
          containLabel: true,
          left: 8,
          right: 16,
          top: noSubtext ? 38 : 52,
          bottom: 16
        },
        xAxis: {
          type: "category",
          boundaryGap: boundaryGap,
          data: labels,
          axisLine: {
            lineStyle: { color: "#d9e6f3" }
          },
          axisTick: { show: false },
          axisLabel: {
            color: "#163253",
            fontSize: 11,
            margin: 6,
            interval: 0,
            hideOverlap: false,
            showMinLabel: true,
            showMaxLabel: true
          }
        },
        yAxis: {
          type: "value",
          max: yMax,
          axisLine: { show: false },
          axisTick: { show: false },
          splitLine: {
            lineStyle: { color: "#eaf1f8" }
          },
          axisLabel: {
            color: "#163253",
            fontSize: 11,
            margin: 8,
            formatter: yFormatter
          }
        },
        series
      };
    }

    function statusBarOption(rows = []) {
      const statusRows = rows.map((item) => ({
        label: item.label || "--",
        value: Number(item.value || 0),
        color: toneColor(item.tone)
      }));
      return {
        animation: true,
        animationDuration: 700,
        animationDurationUpdate: 500,
        animationEasing: "cubicOut",
        animationEasingUpdate: "cubicInOut",
        title: {
          text: "工单状态分布",
          left: "center",
          top: 0,
          textStyle: {
            color: "#163253",
            fontSize: 16,
            fontWeight: 700
          }
        },
        graphic: [
          {
            type: "group",
            left: 8,
            top: 8,
            children: [
              {
                type: "circle",
                shape: { cx: 5, cy: 6, r: 4 },
                style: { fill: "#4a98f0" }
              },
              {
                type: "text",
                left: 14,
                top: 0,
                style: {
                  text: "计划执行",
                  fill: "#163253",
                  fontSize: 11,
                  textVerticalAlign: "middle"
                }
              },
              {
                type: "circle",
                left: 64,
                shape: { cx: 5, cy: 6, r: 4 },
                style: { fill: "#eba73a" }
              },
              {
                type: "text",
                left: 78,
                top: 0,
                style: {
                  text: "待处理",
                  fill: "#163253",
                  fontSize: 11,
                  textVerticalAlign: "middle"
                }
              },
              {
                type: "circle",
                left: 128,
                shape: { cx: 5, cy: 6, r: 4 },
                style: { fill: "#f56c6c" }
              },
              {
                type: "text",
                left: 142,
                top: 0,
                style: {
                  text: "异常阻塞",
                  fill: "#163253",
                  fontSize: 11,
                  textVerticalAlign: "middle"
                }
              }
            ]
          }
        ],
        tooltip: {
          trigger: "axis",
          axisPointer: {
            type: "shadow"
          }
        },
        toolbox: {
          show: true,
          top: -10,
          right: 6,
          itemSize: 14,
          itemGap: 10,
          iconStyle: {
            borderColor: "#7f9fc9"
          },
          emphasis: {
            iconStyle: {
              borderColor: "#409eff"
            }
          },
          feature: {
            dataView: {
              readOnly: true
            },
            myRefresh: {
              show: true,
              title: "刷新",
              icon: "path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6",
              onclick: () => refreshChartById("showStatusDistribution")
            },
            saveAsImage: {}
          }
        },
        grid: {
          containLabel: true,
          left: 8,
          right: 34,
          top: 30,
          bottom: 12
        },
        xAxis: {
          type: "value",
          max: 100,
          axisLine: {
            show: false
          },
          axisTick: {
            show: false
          },
          axisLabel: {
            show: false
          },
          splitLine: {
            show: false
          }
        },
        yAxis: {
          type: "category",
          inverse: true,
          data: statusRows.map((item) => item.label),
          axisLine: {
            show: false
          },
          axisTick: {
            show: false
          },
          axisLabel: {
            color: "#163253",
            fontSize: 11,
            fontWeight: 500,
            margin: 18
          }
        },
        series: [
          {
            name: "工单数量",
            type: "bar",
            clip: false,
            data: statusRows.map((item) => ({ value: item.value, itemStyle: { color: item.color } })),
            barWidth: 10,
            showBackground: true,
            backgroundStyle: {
              color: "#edf3f9",
              borderRadius: 999
            },
            itemStyle: {
              borderRadius: 999
            },
            label: {
              show: true,
              position: "right",
              color: "#163253",
              fontSize: 11,
              fontWeight: 600,
              distance: 12
            }
          }
        ]
      };
    }

    function blockSourcePieOption(source = {}) {
      const items = source.items || [
        { value: 0, name: "齐套零件" },
        { value: 0, name: "缺少物料" },
        { value: 0, name: "缺少NC程序" }
      ];
      const data = items.map((item) => ({ value: Number(item.value || 0), name: item.name || "--" }));
      const partTotal = source.partTotal ?? source.total ?? data.reduce((sum, item) => sum + Number(item.value || 0), 0);
      const blockedParts = Number(source.blockedParts || 0);
      return {
        color: ["#67c23a", "#eba73a", "#4a7df0"],
        tooltip: {
          trigger: "item",
          formatter: "{b}<br/>{c} 单 ({d}%)"
        },
        legend: {
          orient: "vertical",
          right: 8,
          top: "middle",
          itemWidth: 10,
          itemHeight: 10,
          itemGap: 10,
          icon: "circle",
          textStyle: {
            color: "#163253",
            fontSize: 13
          },
          data: data.map((item) => item.name)
        },
        title: {
          text: "零件齐套检查",
          left: "center",
          top: 4,
          textStyle: {
            color: "#163253",
            fontSize: 16,
            fontWeight: 700
          }
        },
        toolbox: {
          show: true,
          top: -10,
          right: 6,
          itemSize: 14,
          itemGap: 10,
          iconStyle: {
            borderColor: "#7f9fc9"
          },
          emphasis: {
            iconStyle: {
              borderColor: "#409eff"
            }
          },
          feature: {
            dataView: {
              readOnly: true
            },
            myRefresh: {
              show: true,
              title: "刷新",
              icon: "path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6",
              onclick: () => refreshChartById("showBlockSourcePie")
            },
            saveAsImage: {}
          }
        },
        series: [
          {
            name: "阻塞来源",
            type: "pie",
            radius: ["40%", "65%"],
            center: ["50%", "46%"],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 10,
              borderColor: "#ffffff",
              borderWidth: 2
            },
            label: {
              show: false,
              position: "center"
            },
            labelLine: {
              show: false
            },
            emphasis: {
              label: { show: false },
              itemStyle: {
                shadowBlur: 12,
                shadowOffsetX: 0,
                shadowColor: "rgba(22, 50, 83, 0.18)"
              }
            },
            data
          }
        ],
        graphic: [
          {
            type: "text",
            left: "center",
            top: "48%",
            style: {
              text: String(partTotal),
              fill: "#163253",
              fontSize: 22,
              fontWeight: 700,
              textAlign: "center"
            }
          },
          {
            type: "text",
            left: "center",
            top: "41%",
            style: {
              text: "零件总数",
              fill: "#6e86a3",
              fontSize: 13,
              textAlign: "center"
            }
          },
          {
            type: "text",
            left: "center",
            top: "86%",
            style: {
              text: `阻塞零件 ${blockedParts}`,
              fill: "#6e86a3",
              fontSize: 12,
              textAlign: "center"
            }
          }
        ]
      };
    }

    function initShowCharts() {
      if (!window.echarts) return;

      const riskMatrixEl = document.getElementById("showRiskMatrixChart");
      if (riskMatrixEl) {
        const riskMatrixChart = echarts.init(riskMatrixEl, null, { renderer: "canvas" });
        riskMatrixChart.setOption(riskMatrixOption(latestRisk.riskMatrix || []));
        chartRegistry.showRiskMatrixChart = riskMatrixChart;
        chartInstances.push(riskMatrixChart);
      }

      const statusEl = document.getElementById("showStatusDistribution");
      if (statusEl) {
        const statusChart = echarts.init(statusEl, null, { renderer: "canvas" });
        statusChart.setOption(statusBarOption(latestOverview.statusDistribution || []));
        chartRegistry.showStatusDistribution = statusChart;
        chartInstances.push(statusChart);
      }

      const blockSourceEl = document.getElementById("showBlockSourcePie");
      if (blockSourceEl) {
        const blockSourceChart = echarts.init(blockSourceEl, null, { renderer: "canvas" });
        blockSourceChart.setOption(blockSourcePieOption(latestRisk.blockSource || {}));
        chartRegistry.showBlockSourcePie = blockSourceChart;
        chartInstances.push(blockSourceChart);
      }

      const chartConfigs = [
        { id: "showTrendExecution", option: trendExecutionOption(latestOverview.trend || {}) }
      ];

      chartConfigs.forEach(({ id, option }) => {
        const el = document.getElementById(id);
        if (!el) return;
        const chart = echarts.init(el, null, { renderer: "canvas" });
        const initialType = getStoredChartType(id);
        chart.setOption(applyStoredSeriesType(option, initialType));
        chartRegistry[id] = chart;
        chart.on("magictypechanged", () => {
          window.setTimeout(() => {
            setStoredChartType(id, getChartSeriesType(chart));
          }, 0);
        });
        chartInstances.push(chart);
      });
    }

    modeButtons.forEach((button) => {
      button.addEventListener("click", () => {
        if (button.dataset.mode === "drive") {
          router.push("/production/drive/index");
          return;
        }
        modeButtons.forEach((item) => item.classList.remove("active"));
        button.classList.add("active");
        setMode(button.dataset.mode);
      });
    });

    filterButtons.forEach((button) => {
      button.addEventListener("click", () => {
        filterButtons.forEach((item) => item.classList.remove("active"));
        button.classList.add("active");
        applyFilter(button.dataset.filter);
      });
    });

    riskRows.forEach((row) => {
      row.addEventListener("click", () => setActiveRow(row));
    });

    window.addEventListener("resize", () => {
      chartInstances.forEach((chart) => chart.resize());
    });

    setMode("show");
    setActiveRow(riskRows[0]);
    applyFilter("all");
    initShowCharts();
    bindRiskMatrixTools();
}

function ensureEcharts() {
  if (window.echarts?.init) {
    return Promise.resolve(window.echarts)
  }
  return new Promise((resolve, reject) => {
    const existing = document.querySelector('script[data-production-visual-screen-echarts]')
    if (existing) {
      existing.addEventListener('load', () => resolve(window.echarts), { once: true })
      existing.addEventListener('error', reject, { once: true })
      return
    }
    const script = document.createElement('script')
    script.src = ECHARTS_CDN
    script.async = true
    script.dataset.productionVisualScreenEcharts = '1'
    script.onload = () => resolve(window.echarts)
    script.onerror = reject
    document.head.appendChild(script)
  })
}

async function loadStageOneData() {
  try {
    await fetchStageOneData()
    applyWorkOrderStage(latestOverview, latestRisk)
    screenReady.value = true
  } catch (error) {
    console.error('加载生产可视化大屏第一阶段数据失败', error)
  }
}

async function fetchStageOneData() {
  const periodType = selectedPeriodType.value || 'month'
  const [overviewResponse, riskResponse] = await Promise.all([
    getVisualScreenOverview({ period_type: periodType }),
    getVisualScreenRiskList({ limit: 30, period_type: periodType })
  ])
  latestOverview = responseData(overviewResponse)
  latestRisk = responseData(riskResponse)
}

async function handlePeriodChange(periodType) {
  if (!periodType || selectedPeriodType.value === periodType) return
  selectedPeriodType.value = periodType
  await loadStageOneData()
}

function responseData(response) {
  return response?.data ?? response?.result ?? response ?? {}
}

function applyWorkOrderStage(overview, riskData, options = {}) {
  const summary = overview.summary || {}
  const execution = overview.execution || {}
  const abnormal = overview.abnormal || {}
  const statusDistribution = overview.statusDistribution || []
  const riskRows = riskData.rows || []
  const riskSummary = riskData.summary || []
  const cascade = overview.cascade || {}

  updateHeroOverview(summary, execution, abnormal, riskRows)
  updateSideOverview(summary, abnormal)
  setValues('.stats .stat-card .value', [
    numberText(summary.totalWorkOrders),
    numberText(summary.pendingScheduleWorkOrders),
    numberText(summary.inProgressWorkOrders),
    percentText(summary.completionRate)
  ])
  renderRiskTable(riskRows)
  renderRiskSummary(riskSummary)
  updateStatusChart(statusDistribution, options)
  updateTrendChart(overview.trend || {}, options)
  updateRiskMatrixChart(riskData.riskMatrix || [], options)
  updateBlockSourceChart(riskData.blockSource || {}, options)
  updateStreamBroadcast(overview.broadcast || {})
  renderCascade(cascade)
}

function updateSideOverview(summary, abnormal) {
  sideSummary.value = { ...summary }
  sideAbnormal.value = { ...abnormal }
}

function updateHeroOverview(summary, execution, abnormal, riskRows) {
  heroKpiItems.value = [
    { key: 'todayStarted', label: '今日开工', value: numberText(execution.todayStartedWorkOrders), valueClass: 'blue', sub: '今日实际开工' },
    { key: 'todayCompleted', label: '今日完工', value: numberText(execution.todayCompletedWorkOrders), valueClass: 'green', sub: '今日实际完工' },
    { key: 'pendingQuality', label: '待质检', value: numberText(summary.pendingQualityWorkOrders), valueClass: 'amber', sub: '检验队列排队' },
    { key: 'rework', label: '整修中', value: numberText(abnormal.reworkWorkOrders), valueClass: 'red', sub: '返工工单待复判' },
    { key: 'overdue', label: '延期新增', value: numberText(summary.overdueWorkOrders), valueClass: 'red', sub: '重点工单需跟踪' }
  ]
  heroFocusTag.value = `${numberText(riskRows.length)} 条待跟进`
  heroFocusItems.value = buildHeroFocusItems(riskRows)
  funnelSteps.value = [
    { key: 'issued', label: '下达', value: numberText(summary.totalWorkOrders), desc: '业务起点', stepClass: 'is-blue', valueClass: 'blue' },
    { key: 'material', label: '领料', value: numberText(summary.scheduledWorkOrders), desc: '进入备料', stepClass: 'is-blue', valueClass: 'blue' },
    { key: 'started', label: '开工', value: numberText(summary.inProgressWorkOrders), desc: '现场开工', stepClass: 'is-green', valueClass: 'green' },
    { key: 'reported', label: '报工', value: numberText(execution.reportHours), desc: '执行确认', stepClass: 'is-amber', valueClass: 'amber' },
    { key: 'completed', label: '完工', value: numberText(summary.completedWorkOrders), desc: '完工闭环', stepClass: 'is-green', valueClass: 'green' },
    { key: 'quality', label: '质检', value: numberText(summary.pendingQualityWorkOrders), desc: '质量放行', stepClass: 'is-amber', valueClass: 'amber' },
    { key: 'rework', label: '整修', value: numberText(abnormal.reworkWorkOrders), desc: '返工处理', stepClass: 'is-red', valueClass: 'red' },
    { key: 'archived', label: '归档', value: numberText(summary.closedWorkOrders), desc: '流程闭环', stepClass: 'is-blue', valueClass: 'blue' }
  ]
}

function buildHeroFocusItems(rows = []) {
  return rows.slice(0, 8).map((row) => ({ time: row.orderNo || '--', text: row.reason || row.riskLabel || '--' }))
}

function updateStreamBroadcast(broadcast = {}) {
  streamBroadcastSourceItems.value = buildStreamBroadcastItems(broadcast.latestActions || [])
  streamBroadcastItems.value = circularStreamBroadcastItems()
  streamTickerTransition.value = false
  streamTickerOffset.value = 0
  restartStreamTicker()
}

function buildStreamBroadcastItems(actions = []) {
  const items = actions.slice(0, 8).map((item, index) => {
    const action = item.action || resolveBroadcastAction(item)
    const orderNo = item.orderNo || resolveBroadcastOrderNo(item.title) || '--'
    const objectName = item.objectName && item.objectName !== '--' ? ` / ${item.objectName}` : ''
    return {
      key: item.id || `${item.type || 'broadcast'}-${item.time || index}`,
      time: formatTime(item.time),
      operator: item.operatorName || item.workerName || '系统',
      action,
      text: `工单 ${orderNo}${objectName}`,
      meta: item.metric || resolveBroadcastMetric(item) || '--',
      color: broadcastActionColor(action, item.type)
    }
  })
  return items.length
    ? items
    : [{ key: 'empty', time: '--', operator: '系统', action: '暂无播报', text: '工单 --', meta: '--', color: '#409eff' }]
}

function restartStreamTicker() {
  stopStreamTicker()
  if (streamBroadcastSourceItems.value.length <= 1) return
  streamTickerTimer = window.setInterval(rollStreamOnce, 2600)
}

function rollStreamOnce() {
  if (streamTickerTransition.value || streamBroadcastSourceItems.value.length <= 1) return
  const list = document.getElementById('streamBroadcastList')
  const firstItem = list?.firstElementChild
  if (!list || !firstItem) return
  const styles = window.getComputedStyle(list)
  const gap = parseFloat(styles.rowGap || styles.gap || '0') || 0
  streamTickerTransition.value = true
  streamTickerOffset.value = firstItem.getBoundingClientRect().height + gap
  streamTickerResetTimer = window.setTimeout(() => {
    const [first, ...rest] = streamBroadcastSourceItems.value
    streamBroadcastSourceItems.value = [...rest, first]
    streamBroadcastItems.value = circularStreamBroadcastItems()
    streamTickerTransition.value = false
    streamTickerOffset.value = 0
  }, 460)
}

function circularStreamBroadcastItems() {
  const items = streamBroadcastSourceItems.value
  return (items.length > 1 ? [...items, ...items] : [...items]).map((item, index) => ({
    ...item,
    renderKey: `${item.key}-${index}`
  }))
}

function stopStreamTicker() {
  if (streamTickerTimer) {
    window.clearInterval(streamTickerTimer)
    streamTickerTimer = 0
  }
  if (streamTickerResetTimer) {
    window.clearTimeout(streamTickerResetTimer)
    streamTickerResetTimer = 0
  }
  streamTickerTransition.value = false
  streamTickerOffset.value = 0
}

function resolveBroadcastAction(item = {}) {
  const reportTypeMap = { 1: '开工', 2: '报工', 3: '完工', 4: '关闭', 5: '质检' }
  const reportType = Number(item.meta?.reportType)
  if (reportTypeMap[reportType]) return reportTypeMap[reportType]
  if (item.type === 'work_order') return '状态更新'
  return '执行'
}

function resolveBroadcastOrderNo(title = '') {
  const match = String(title || '').match(/工单\s*([^\s]+)/)
  return match?.[1] || ''
}

function resolveBroadcastMetric(item = {}) {
  const meta = item.meta || {}
  if (meta.workHours) return `${meta.workHours}h`
  if (meta.reportQuantity) return `${meta.reportQuantity}件`
  return ''
}

function broadcastActionColor(action, type) {
  if (action === '完工' || action === '质检') return '#2bb673'
  if (action === '报工' || action === '开工') return '#409eff'
  if (action === '暂停' || action === '待质检') return '#e6a23c'
  if (type === 'work_order') return '#4a7df0'
  return '#409eff'
}

function renderRiskTable(rows) {
  const body = document.getElementById('riskTableBody')
  if (!body) return
  body.innerHTML = rows.map((row, index) => {
    const route = resolveRiskRoute(row)
    return `
      <tr class="risk-row${index === 0 ? ' is-active' : ''}" data-risk="${escapeAttr(row.riskLabel || '--')}" data-code="${escapeAttr(row.orderNo || '--')}" data-project="${escapeAttr(row.projectNo || row.moldNo || '--')}" data-step="${escapeAttr(row.currentStep || '--')}" data-team="${escapeAttr(row.partName || row.partNo || '--')}" data-delay="${escapeAttr(row.delayText || '--')}" data-route="${escapeAttr(route.label)}" data-path="${escapeAttr(route.path)}" data-reason="${escapeAttr(row.reason || '--')}">
        <td>${escapeHtml(row.orderNo || '--')}<div class="route-chip">${escapeHtml(route.path)}</div></td>
        <td>${escapeHtml(row.projectNo || row.moldNo || '--')}</td>
        <td>${escapeHtml(row.currentStep || '--')}</td>
        <td><span class="badge ${riskClass(row.level)}">${escapeHtml(row.riskLabel || '--')}</span></td>
        <td>${escapeHtml(row.partName || row.partNo || '--')}</td>
        <td>${escapeHtml(row.delayText || formatTime(row.deadline))}</td>
        <td class="route-text">${escapeHtml(route.label)}</td>
      </tr>
    `
  }).join('') || '<tr><td colspan="7">暂无风险工单</td></tr>'
  bindDynamicRiskRows()
  const first = body.querySelector('.risk-row')
  if (first) setDynamicActiveRow(first)
}

function resolveRiskRoute(row = {}) {
  const workOrderId = row.workOrderId || ''
  const executionPath = workOrderId ? `/production/workOrder-execution/index/${workOrderId}` : '/production/workOrder'
  const map = {
    abnormal: { label: '异常上报', path: '/production/exception/index' },
    rework: { label: '异常上报', path: '/production/exception/index' },
    reschedule: { label: '排产调度', path: '/production/schedule/index' },
    schedulePending: { label: '排产调度', path: '/production/schedule/index' },
    designImpact: { label: '工单工作台', path: '/production/workOrder-workspace/index' },
    paused: { label: '工单执行详情', path: executionPath },
    overdue: { label: '工单执行详情', path: executionPath }
  }
  return map[row.riskType] || { label: row.routeLabel || '工单执行详情', path: row.routePath || executionPath }
}

function renderRiskSummary(summary) {
  const map = Object.fromEntries(summary.map((item) => [item.label, Number(item.count || 0)]))
  document.querySelectorAll('.filter-chip').forEach((button) => {
    const filter = button.dataset.filter
    if (!filter || filter === 'all') return
    button.textContent = `${filter} ${numberText(map[filter] || 0)}`
  })
  document.querySelectorAll('.signal-grid .dist-list .dist-item').forEach((item) => {
    const label = item.querySelector('span')?.textContent?.replace(/\s+\d+$/, '').trim()
    const strong = item.querySelector('strong')
    const bar = item.querySelector('.bar span')
    const mapped = label === '已延期' ? '超期风险' : label
    if (!strong || !Object.prototype.hasOwnProperty.call(map, mapped)) return
    const value = map[mapped] || 0
    strong.textContent = numberText(value)
    if (bar) bar.style.width = `${Math.max(4, Math.min(100, value * 8))}%`
  })
}

function renderCascade(cascade = {}) {
  const container = document.getElementById('cascadeList')
  if (!container) return
  const contracts = cascade.contracts || []
  if (!contracts.length) {
    container.innerHTML = '<div class="cascade-empty">暂无级联数据</div>'
    return
  }
  container.innerHTML = contracts.map((contract) => {
    const projects = contract.projects || []
    return `
      <details class="cascade-contract" ${projects.length === 1 ? 'open' : ''}>
        <summary>
          <strong>${escapeHtml(contract.label || '未关联合同')}</strong>
          <span>${numberText(contract.workOrderCount)} 张工单</span>
        </summary>
        <div class="cascade-projects">
          ${projects.map((project) => {
            const molds = project.molds || []
            return `
              <details class="cascade-project" ${molds.length === 1 ? 'open' : ''}>
                <summary>
                  <strong>${escapeHtml(project.label || '未关联项目')}</strong>
                  <span>${escapeHtml(project.name || '')}</span>
                  <em>${numberText(project.workOrderCount)} 张工单</em>
                </summary>
                <div class="cascade-molds">
                  ${molds.map((mold) => {
                    const parts = mold.parts || []
                    return `
                      <details class="cascade-mold">
                        <summary>
                          <strong>${escapeHtml(mold.label || '未关联模具')}</strong>
                          <span>${escapeHtml(mold.name || '')}</span>
                          <em>${numberText(mold.workOrderCount)} 张工单</em>
                        </summary>
                        <div class="cascade-parts">
                          ${parts.map((part) => `
                            <button class="cascade-part" type="button" data-cascade-part-id="${escapeAttr(part.id || '')}" data-cascade-part-no="${escapeAttr(part.label || '')}">
                              <strong>${escapeHtml(part.label || '未关联零件')}</strong>
                              <span>${escapeHtml(part.name || '')}</span>
                              <em>${numberText(part.workOrderCount)} 张工单</em>
                            </button>
                          `).join('')}
                        </div>
                      </details>
                    `
                  }).join('')}
                </div>
              </details>
            `
          }).join('')}
        </div>
      </details>
    `
  }).join('')
  bindCascadeActions()
}

function updateStatusChart(rows, options = {}) {
  const el = document.getElementById('showStatusDistribution')
  if (!el || !window.echarts) return
  const chart = window.echarts.getInstanceByDom(el)
  if (!chart) return
  chart.setOption({
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    yAxis: { data: rows.map((item) => item.label) },
    series: [{ data: rows.map((item) => ({ value: Number(item.value || 0), itemStyle: { color: toneColor(item.tone) } })) }]
  })
}

function updateTrendChart(trend, options = {}) {
  const el = document.getElementById('showTrendExecution')
  if (!el || !window.echarts) return
  const chart = window.echarts.getInstanceByDom(el)
  if (!chart) return
  const currentType = getTrendChartSeriesType(chart)
  const nextOption = buildTrendUpdateOption(trend, options)
  chart.setOption(currentType === 'bar' ? toBarTrendUpdateOption(nextOption) : nextOption)
}

function buildTrendUpdateOption(trend = {}, options = {}) {
  return {
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    xAxis: { data: trend.labels || [] },
    series: [
      { name: '开工数量', data: (trend.started || []).map((value) => Number(value || 0)) },
      { name: '完工数量', data: (trend.completed || []).map((value) => Number(value || 0)) }
    ]
  }
}

function getTrendChartSeriesType(chart) {
  const option = chart.getOption()
  return option?.series?.[0]?.type === 'bar' ? 'bar' : 'line'
}

function toBarTrendUpdateOption(option) {
  return {
    ...option,
    xAxis: { ...(option.xAxis || {}), boundaryGap: true },
    series: (option.series || []).map((item) => ({
      ...item,
      type: 'bar',
      symbol: 'none',
      barMaxWidth: 26,
      itemStyle: { borderRadius: [4, 4, 0, 0] },
      areaStyle: undefined
    }))
  }
}

function updateRiskMatrixChart(rows, options = {}) {
  const el = document.getElementById('showRiskMatrixChart')
  if (!el || !window.echarts) return
  const chart = window.echarts.getInstanceByDom(el)
  if (!chart) return
  chart.setOption(riskMatrixUpdateOption(rows, options))
}

function riskMatrixUpdateOption(rows = [], options = {}) {
  const xLabels = ['低紧急', '中紧急', '高紧急']
  const yLabels = ['高影响', '中影响', '低影响']
  const cells = rows.flatMap((row, rowIndex) =>
    row.map((item, colIndex) => ({
      value: [xLabels[colIndex], yLabels[rowIndex], Number(item.count || 0)],
      title: item.title || '--',
      count: Number(item.count || 0),
      desc: item.desc || '--',
      level: item.level || 'is-low',
      itemStyle: {
        color: riskCellColorValue(item.level),
        borderColor: '#d9e3f1',
        borderWidth: 1
      }
    }))
  )
  return {
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    series: { data: cells }
  }
}

function updateBlockSourceChart(source = {}, options = {}) {
  const el = document.getElementById('showBlockSourcePie')
  if (!el || !window.echarts) return
  const chart = window.echarts.getInstanceByDom(el)
  if (!chart) return
  const items = source.items || []
  const data = items.map((item) => ({ value: Number(item.value || 0), name: item.name || '--' }))
  const partTotal = source.partTotal ?? source.total ?? data.reduce((sum, item) => sum + Number(item.value || 0), 0)
  const blockedParts = Number(source.blockedParts || 0)
  chart.setOption({
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    legend: { data: data.map((item) => item.name) },
    series: [{ data }],
    graphic: [
      { style: { text: String(partTotal) } },
      { style: { text: '零件总数' } },
      { style: { text: `阻塞零件 ${blockedParts}` } }
    ]
  })
}

function riskCellColorValue(level) {
  if (level === 'is-high') return '#fbe3e3'
  if (level === 'is-warn') return '#fff0cf'
  return '#e8f0ff'
}

function bindDynamicRiskRows() {
  document.querySelectorAll('.risk-row').forEach((row) => {
    row.addEventListener('click', () => setDynamicActiveRow(row))
    row.addEventListener('dblclick', () => {
      const path = row.dataset.path
      if (path && path !== '--') router.push(path)
    })
  })
  bindDynamicRiskFilters()
  bindStageOneRoutes()
}

function bindDynamicRiskFilters() {
  document.querySelectorAll('.filter-chip').forEach((button) => {
    if (button.dataset.stageOneBound === '1') return
    button.dataset.stageOneBound = '1'
    button.addEventListener('click', () => {
      const filter = button.dataset.filter || 'all'
      window.setTimeout(() => {
        document.querySelectorAll('.risk-row').forEach((row) => {
          row.style.display = filter === 'all' || row.dataset.risk === filter ? '' : 'none'
        })
        const firstVisible = Array.from(document.querySelectorAll('.risk-row')).find((row) => row.style.display !== 'none')
        if (firstVisible) setDynamicActiveRow(firstVisible)
      }, 0)
    })
  })
}

function bindStageOneRoutes() {
  document.querySelectorAll('.route-btn').forEach((button) => {
    if (button.dataset.stageOneBound === '1') return
    button.dataset.stageOneBound = '1'
    button.addEventListener('click', () => {
      const routeKey = button.dataset.routeKey || ''
      const activePath = document.getElementById('detailPath')?.textContent?.trim()
      const routeMap = {
        workOrder: '/production/workOrder',
        execution: activePath && activePath !== '--' ? activePath : '/production/workOrder',
        workspace: '/production/workOrder-workspace/index',
        procedureReport: '/production/procedureWorkReport/index',
        partCheck: '/production/partCheck/index',
        exception: '/production/exception/index',
        schedule: '/production/schedule/index'
      }
      router.push(routeMap[routeKey] || '/production/workOrder')
    })
  })
}

function bindCascadeActions() {
  document.querySelectorAll('.cascade-part').forEach((button) => {
    if (button.dataset.bound === '1') return
    button.dataset.bound = '1'
    button.addEventListener('click', () => {
      const partId = button.dataset.cascadePartId || ''
      const partNo = button.dataset.cascadePartNo || ''
      const query = new URLSearchParams()
      if (partId) query.set('part_id', partId)
      if (partNo) query.set('part_no', partNo)
      router.push(`/production/workOrder?${query.toString()}`)
    })
  })
}

function setDynamicActiveRow(row) {
  document.querySelectorAll('.risk-row').forEach((item) => item.classList.remove('is-active'))
  row.classList.add('is-active')
  setText('#detailCode', row.dataset.code || '--')
  setText('#detailProject', row.dataset.project || '--')
  setText('#detailStep', row.dataset.step || '--')
  setText('#detailRisk', row.dataset.risk || '--')
  setText('#detailTeam', `${row.dataset.team || '--'} / ${row.dataset.delay || '--'}`)
  setText('#detailReason', row.dataset.reason || '--')
  setText('#detailRouteName', `进入${row.dataset.route || '目标页面'}`)
  setText('#detailPath', row.dataset.path || '--')
  setText('#detailFilterText', `筛选: ${row.dataset.risk || '--'}`)
}

function setText(selector, value) {
  const node = document.querySelector(selector)
  if (node) node.textContent = value
}

function setValues(selector, values) {
  document.querySelectorAll(selector).forEach((node, index) => {
    if (values[index] !== undefined) node.textContent = values[index]
  })
}

function numberText(value) {
  const number = Number(value || 0)
  return Number.isFinite(number) ? String(number) : '0'
}

function percentText(value) {
  const number = Number(value || 0)
  return `${Number.isFinite(number) ? number.toFixed(0) : '0'}%`
}

function formatTime(value) {
  if (!value) return '--'
  const date = new Date(String(value).replace(/-/g, '/').replace('T', ' '))
  if (Number.isNaN(date.getTime())) return '--'
  const pad = (item) => String(item).padStart(2, '0')
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function riskClass(level) {
  if (level === 'high') return 'red'
  if (level === 'medium') return 'amber'
  return 'blue'
}

function toneColor(tone) {
  const map = { primary: '#4a98f0', success: '#2bb673', warning: '#eba73a', danger: '#f56c6c', info: '#4a98f0' }
  return map[tone] || '#4a98f0'
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>'"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' })[char])
}

function escapeAttr(value) {
  return escapeHtml(value).replace(/`/g, '&#96;')
}
</script>

<style>:root {
      --bg: #f5f7fb;
      --bg-soft: #f9fbff;
      --card: #ffffff;
      --line: #dbe5f2;
      --line-strong: #cfdced;
      --text: #163253;
      --muted: #6e86a3;
      --blue: #409eff;
      --blue-soft: #edf5ff;
      --green: #2bb673;
      --green-soft: #ecfbf4;
      --amber: #e6a23c;
      --amber-soft: #fff6e8;
      --red: #f56c6c;
      --red-soft: #fff1f1;
      --shadow: 0 10px 28px rgba(18, 51, 92, 0.06);
    }

    * {
      box-sizing: border-box;
    }

    html,
    body {
      margin: 0;
      min-height: 100vh;
      background: linear-gradient(180deg, #f8fbff 0%, #f4f7fb 100%);
      color: var(--text);
      font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    }

    body {
      padding: 6px;
    }

    h1,
    h2,
    h3,
    p {
      margin: 0;
    }

    button {
      font: inherit;
    }

    .screen {
      width: 100%;
      height: calc(100% - 12px);
      min-height: 0;
      padding: 0px;
      border: 0;
      border-radius: 0;
      background: transparent;
      box-shadow: none;
      line-height: normal;
      transform: translateY(12px);
    }

    html.visual-screen-page.visual-screen-show-mode,
    body.visual-screen-page.visual-screen-show-mode {
      overflow: hidden !important;
    }

    .app-main.visual-screen-app-main.visual-screen-show-mode {
      padding-bottom: 0 !important;
      overflow-y: hidden !important;
    }

    .app-main.visual-screen-app-main.visual-screen-drive-mode {
      height: auto !important;
      min-height: calc(100vh - 84px) !important;
      padding-bottom: 0 !important;
      overflow: visible !important;
    }

    .app-main.visual-screen-app-main.visual-screen-show-mode::-webkit-scrollbar {
      width: 0;
      height: 0;
    }

    .visual-screen-drive-mode .screen.drive-mode {
      height: auto;
      min-height: calc(100vh - 12px);
      padding-bottom: 16px;
    }

    .card {
      border: 1px solid var(--line);
      border-radius: 16px;
      background: var(--card);
      box-shadow: 0 2px 10px rgba(15, 44, 82, 0.03);
    }

    .hero {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      align-items: stretch;
      margin-bottom: 14px;
    }

    .hero-main,
    .hero-side {
      padding: 16px 18px;
      height: 100%;
      display: flex;
      flex-direction: column;
    }

    .hero-main {
      grid-column: 1 / span 2;
    }

    .hero-side {
      grid-column: 3;
      padding-bottom: 8px;
    }

    .hero-main {
      background: linear-gradient(135deg, #ffffff 0%, #f6faff 100%);
      padding-bottom: 8px;
    }

    .eyebrow {
      display: none;
      align-items: center;
      padding: 6px 10px;
      border-radius: 999px;
      background: var(--blue-soft);
      color: var(--blue);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.08em;
    }

    .hero-top {
      display: flex;
      justify-content: space-between;
      gap: 14px;
      align-items: flex-start;
      margin-top: 0;
    }

    .hero-title h1 {
      font-size: 34px;
      line-height: 1.12;
      font-weight: 700;
      order: 1;
    }

    .hero-title p {
      display: none;
    }

    .hero-title {
      display: flex;
      flex-direction: column;
    }

    .hero-terms {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
      order: 2;
    }

    .hero-term {
      display: inline-flex;
      align-items: center;
      padding: 6px 10px;
      border: 1px solid #d7e4f5;
      border-radius: 999px;
      background: #f7fbff;
      color: #335b8c;
      font-size: 12px;
      line-height: 1;
      white-space: nowrap;
    }

    .hero-overview {
      display: grid;
      grid-template-columns: repeat(8, minmax(0, 1fr));
      grid-template-rows: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-top: 14px;
      align-items: stretch;
    }

    .hero-kpis {
      display: grid;
      grid-column: 1 / span 3;
      grid-row: 1 / span 2;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      grid-template-rows: repeat(2, minmax(0, 1fr));
      gap: 16px;
      align-content: stretch;
      height: 100%;
    }

    .hero-kpi {
      grid-column: span 2;
      padding: 12px 14px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fbfdff;
    }

    .hero-kpi:nth-child(4),
    .hero-kpi:nth-child(5) {
      grid-column: span 3;
    }

    .hero-kpi .label {
      color: var(--muted);
      font-size: 12px;
    }

    .hero-kpi .value {
      margin-top: 8px;
      font-size: 24px;
      line-height: 1;
      font-weight: 700;
    }

    .hero-kpi .sub {
      display: none;
    }

    .hero-focus {
      grid-column: 4 / span 5;
      grid-row: 1 / span 2;
      align-self: stretch;
      height: 100%;
      padding: 12px 14px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
    }

    .hero-focus-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 10px;
    }

    .hero-focus-head strong {
      font-size: 15px;
    }

    .hero-focus-tag {
      display: inline-flex;
      align-items: center;
      padding: 4px 8px;
      border-radius: 999px;
      background: #fff4e8;
      color: var(--amber);
      font-size: 11px;
      white-space: nowrap;
    }

    .hero-focus-list {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px 12px;
    }

    .hero-focus-item {
      display: grid;
      grid-template-columns: 132px minmax(0, 1fr);
      gap: 8px;
      align-items: start;
      font-size: 14px;
      line-height: 1.5;
    }

    .hero-focus-item .time {
      color: var(--muted);
      white-space: nowrap;
    }

    .hero-focus-item .text {
      min-width: 0;
      color: var(--text);
    }

    .ghost-btn,
    .mode-btn,
    .period-btn,
    .filter-chip,
    .route-btn,
    .action-btn {
      border: 1px solid var(--line-strong);
      border-radius: 10px;
      background: #fff;
      color: var(--text);
      cursor: pointer;
      transition: 0.2s ease;
      font-size: 13px;
    }

    .ghost-btn,
    .mode-btn,
    .period-btn {
      padding: 10px 14px;
    }

    .ghost-btn:hover,
    .mode-btn:hover,
    .period-btn:hover,
    .filter-chip:hover,
    .route-btn:hover,
    .action-btn:hover {
      border-color: #b9d3f5;
      background: #f5faff;
    }

    .phase-row {
      display: none;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
      margin-top: 12px;
    }

    .phase-card {
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fbfdff;
    }

    .phase-card strong {
      display: block;
      font-size: 14px;
    }

    .phase-card span {
      display: block;
      margin-top: 4px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.4;
    }

    .phase-card.active {
      border-color: #bfd8fb;
      background: linear-gradient(180deg, #f7fbff, #eef6ff);
    }

    .funnel-row {
      display: grid;
      grid-template-columns: repeat(8, minmax(0, 1fr));
      gap: 16px;
      margin-top: 10px;
      align-items: stretch;
    }

    .funnel-step {
      position: relative;
      padding: 9px 56px 9px 12px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: linear-gradient(180deg, #fbfdff 0%, #f5f9ff 100%);
      overflow: visible;
    }

    .funnel-step::after {
      content: "";
      position: absolute;
      right: -11px;
      top: 50%;
      width: 7px;
      height: 7px;
      border-top: 2px solid var(--text);
      border-right: 2px solid var(--text);
      transform: translateY(-50%) rotate(45deg);
      opacity: 0.9;
    }

    .funnel-step:last-child::after {
      display: none;
    }

    .funnel-step .label {
      color: var(--text);
      font-size: 13px;
      font-weight: 700;
    }

    .funnel-step .value {
      position: absolute;
      right: 8px;
      top: 50%;
      margin-top: 0;
      font-size: 14px;
      line-height: 1;
      font-weight: 700;
      text-align: right;
      color: var(--text);
      transform: translateY(-50%);
    }

    .funnel-step .desc {
      margin-top: 4px;
      font-size: 12px;
      color: var(--text);
      line-height: 1.25;
    }

    .funnel-step.is-blue {
      border-color: #cfe1fb;
      background: linear-gradient(180deg, #f8fbff 0%, #eef5ff 100%);
    }

    .funnel-step.is-green {
      border-color: #ccefdc;
      background: linear-gradient(180deg, #f7fdf9 0%, #effaf4 100%);
    }

    .funnel-step.is-amber {
      border-color: #f3dfbf;
      background: linear-gradient(180deg, #fffdf7 0%, #fff8eb 100%);
    }

    .funnel-step.is-red {
      border-color: #f4d0d0;
      background: linear-gradient(180deg, #fffafa 0%, #fff2f2 100%);
    }

    .time-box {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
    }

    .time-box strong {
      display: block;
      font-size: 28px;
      line-height: 1;
      font-weight: 700;
    }

    .time-box span,
    .head-note,
    .muted,
    .route-text,
    .small-note {
      color: var(--muted);
    }

    .time-box span {
      display: block;
      margin-top: 2px;
      line-height: 1.1;
    }

    .mode-box {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }

    .hero-side .mode-box {
      align-items: flex-start;
    }

    .hero-side .mode-btn {
      height: 38px;
      padding: 0 13px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      line-height: 1;
    }

    .mode-btn.active {
      border-color: #9bc4fa;
      background: var(--blue-soft);
      color: var(--blue);
    }

    .period-switch {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #f8fbff;
    }

    .period-btn {
      height: 32px;
      padding: 0 12px;
      border-radius: 9px;
      background: transparent;
      color: var(--muted);
    }

    .period-btn.active {
      border-color: #9bc4fa;
      background: #fff;
      color: var(--blue);
      box-shadow: 0 2px 8px rgba(64, 158, 255, 0.12);
    }

    .hero-side-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-top: 4px;
    }

    .meta-card {
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fbfdff;
    }

    .hero-side .meta-card--stat {
      height: 92px;
    }

    .meta-card strong {
      display: block;
      margin-top: 6px;
      font-size: 15px;
    }

    .meta-card--stat .label {
      color: var(--muted);
      font-size: 12px;
      line-height: normal;
    }

    .meta-card--stat .value {
      margin-top: 8px;
      font-size: 24px;
      line-height: 1;
      font-weight: 700;
    }

    .meta-card--stat .sub {
      margin-top: 8px;
      font-size: 11px;
      line-height: normal;
    }

    .meta-card--alert {
      grid-column: 1 / -1;
      height: 72px;
      padding-top: 10px;
      padding-bottom: 10px;
      background: linear-gradient(180deg, #fff8f8 0%, #fff3f3 100%);
      border-color: #f4c9c9;
    }

    .meta-card--alert .muted {
      line-height: 1;
    }

    .meta-card--alert strong {
      display: block;
      margin-top: 6px;
      font-size: 15px;
      line-height: 18px;
      color: var(--red);
    }

    .toolbar {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 14px;
      align-items: stretch;
      margin-bottom: 14px;
    }

    .toolbar-left,
    .toolbar-right {
      padding: 14px 16px;
    }

    .toolbar-head,
    .section-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: flex-start;
      margin-bottom: 12px;
    }

    .toolbar-head h3,
    .section-head h2 {
      font-size: 18px;
      line-height: 1.2;
    }

    .filter-row,
    .route-row,
    .header-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }

    .filter-chip {
      padding: 10px 14px;
    }

    .filter-chip.active {
      border-color: #9bc4fa;
      background: var(--blue-soft);
      color: var(--blue);
    }

    .route-btn,
    .action-btn {
      padding: 12px 14px;
      min-width: 150px;
      text-align: left;
    }

    .route-btn {
      display: grid;
      gap: 4px;
    }

    .route-btn strong {
      font-size: 13px;
      line-height: 1.2;
    }

    .route-btn span {
      color: var(--muted);
      font-size: 11px;
      line-height: 1.3;
    }

    .stats {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 14px;
    }

    .stat-card {
      padding: 16px 18px;
    }

    .stat-card .label {
      color: var(--muted);
      font-size: 13px;
    }

    .stat-card .value {
      margin-top: 12px;
      font-size: 28px;
      line-height: 1;
      font-weight: 700;
    }

    .stat-card .sub {
      margin-top: 10px;
      font-size: 12px;
    }

    .blue { color: var(--blue); }
    .green { color: var(--green); }
    .amber { color: var(--amber); }
    .red { color: var(--red); }

    .show-layout {
      display: block;
    }

    .show-section + .show-section {
      margin-top: 14px;
    }

    .main-grid,
    .show-chart-grid,
    .signal-grid,
    .table-area {
      display: grid;
      gap: 14px;
      align-items: stretch;
    }

    .main-grid {
      grid-template-columns: 1fr 1fr 1fr;
      margin-bottom: 14px;
    }

    .show-chart-grid {
      grid-template-columns: 1fr 1fr 1fr;
      margin-bottom: 0;
    }

    .show-chart-grid--duo {
      grid-template-columns: 1fr 1fr;
    }

    .show-mosaic-grid {
      display: grid;
      gap: 14px;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      grid-template-rows: 232px 232px;
      grid-template-areas:
        "status trend stream"
        "risk donut stream";
    }

    .show-mosaic-grid .tile-status {
      grid-area: status;
    }

    .show-mosaic-grid .tile-trend {
      grid-area: trend;
    }

    .show-mosaic-grid .tile-stream {
      grid-area: stream;
    }

    .show-mosaic-grid .tile-risk {
      grid-area: risk;
    }

    .show-mosaic-grid .tile-donut {
      grid-area: donut;
    }

    .panel {
      padding: 16px;
      height: 100%;
      display: flex;
      flex-direction: column;
    }

    .section-tag {
      display: inline-flex;
      align-items: center;
      padding: 4px 8px;
      border-radius: 999px;
      background: #f5f9ff;
      color: var(--muted);
      font-size: 11px;
      white-space: nowrap;
    }

    .dist-list,
    .warn-list,
    .broadcast-list,
    .show-rank-list {
      display: grid;
      gap: 10px;
    }

    .broadcast-list,
    .show-rank-list {
      flex: 1;
      align-content: start;
    }

    .dist-item,
    .warn-item {
      display: grid;
      grid-template-columns: 78px minmax(0, 1fr) 44px;
      gap: 10px;
      align-items: center;
      font-size: 12px;
    }

    .bar {
      height: 10px;
      border-radius: 999px;
      background: #eef3f8;
      overflow: hidden;
    }

    .bar span {
      display: block;
      height: 100%;
      border-radius: 999px;
      background: var(--blue);
    }

    .bar span.green { background: var(--green); }
    .bar span.amber { background: var(--amber); }
    .bar span.red { background: var(--red); }

    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 10px;
      color: var(--muted);
      font-size: 11px;
    }

    .legend i {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      margin-right: 6px;
      vertical-align: middle;
    }

    .risk-matrix {
      display: grid;
      grid-template-columns: 56px repeat(3, minmax(0, 1fr));
      grid-template-rows: 30px repeat(3, minmax(0, 1fr));
      gap: 1px;
      flex: 1;
      min-height: 0;
      padding: 0;
      border: 1px solid #d9e3f1;
      border-radius: 0;
      background: #d9e3f1;
      overflow: hidden;
    }

    .risk-matrix > * {
      opacity: 0;
      animation: matrix-cell-enter 0.56s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      will-change: transform, opacity;
    }

    .matrix-corner {
      background: #ffffff;
    }

    .matrix-axis-top,
    .matrix-axis-left {
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text);
      font-size: 12px;
      font-weight: 600;
      background: #ffffff;
      text-align: center;
      line-height: 1.2;
      padding: 0px;
    }

    .matrix-cell {
      background: #ffffff;
      padding: 0px 0px 0px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      text-align: center;
      min-height: 0;
    }

    .matrix-cell strong {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      font-size: 13px;
      color: var(--text);
      line-height: 1.2;
    }

    .matrix-cell span {
      margin-top: 2px;
      font-size: 11px;
      color: #415a7c;
      line-height: 1.25;
    }

    .matrix-cell b {
      margin-top: 0;
      font-size: 12px;
      line-height: 1;
      font-weight: 700;
      color: var(--text);
    }

    .matrix-cell.is-high {
      background: #fbe3e3;
    }

    .matrix-cell.is-warn {
      background: #fff0cf;
    }

    .matrix-cell.is-mid {
      background: #e8f0ff;
    }

    .matrix-cell.is-low {
      background: #e8f0ff;
    }

    .risk-matrix > :nth-child(1) { animation-delay: 0.02s; }
    .risk-matrix > :nth-child(2) { animation-delay: 0.07s; }
    .risk-matrix > :nth-child(3) { animation-delay: 0.12s; }
    .risk-matrix > :nth-child(4) { animation-delay: 0.17s; }
    .risk-matrix > :nth-child(5) { animation-delay: 0.22s; }
    .risk-matrix > :nth-child(6) { animation-delay: 0.27s; }
    .risk-matrix > :nth-child(7) { animation-delay: 0.32s; }
    .risk-matrix > :nth-child(8) { animation-delay: 0.37s; }
    .risk-matrix > :nth-child(9) { animation-delay: 0.42s; }
    .risk-matrix > :nth-child(10) { animation-delay: 0.47s; }
    .risk-matrix > :nth-child(11) { animation-delay: 0.52s; }
    .risk-matrix > :nth-child(12) { animation-delay: 0.57s; }
    .risk-matrix > :nth-child(13) { animation-delay: 0.62s; }
    .risk-matrix > :nth-child(14) { animation-delay: 0.67s; }
    .risk-matrix > :nth-child(15) { animation-delay: 0.72s; }
    .risk-matrix > :nth-child(16) { animation-delay: 0.77s; }

    @keyframes matrix-cell-enter {
      0% {
        opacity: 0;
        transform: translateY(10px) scale(0.96);
      }
      100% {
        opacity: 1;
        transform: translateY(0) scale(1);
      }
    }

    @media (prefers-reduced-motion: reduce) {
      .risk-matrix > * {
        opacity: 1;
        animation: none;
      }
    }

    .legend--matrix {
      margin-top: 8px;
      justify-content: flex-start;
      gap: 10px;
    }

    .legend--matrix span {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--text);
      text-align: center;
      white-space: nowrap;
    }

    .tile-risk .section-head {
      position: relative;
      justify-content: center;
      min-height: 24px;
    }

    .tile-risk .section-head > div:first-child {
      width: 100%;
      text-align: center;
    }

    .tile-risk .section-head > .legend--matrix {
      position: absolute;
      left: 0;
      top: 50%;
      transform: translateY(-50%);
      margin-top: 0;
    }

    .tile-risk.panel {
      padding: 8px;
      position: relative;
    }

    .tile-risk .chart-canvas {
      flex: 1;
      min-height: 0;
    }

    .tile-risk .echart-box {
      min-height: 0;
    }

    .risk-matrix-head {
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 12px;
      min-height: 24px;
      margin-bottom: 10px;
    }

    .risk-matrix-head > .legend--matrix {
      justify-self: start;
      margin-top: 0;
    }

    .risk-matrix-head > h2 {
      justify-self: center;
      margin: 0;
      font-size: 18px;
      line-height: 1.2;
      font-weight: 700;
      color: var(--text);
    }

    .risk-matrix-head > .chart-tools {
      justify-self: end;
      display: inline-flex;
      align-items: center;
      gap: 10px;
      color: #265094;
      transform: translateX(-26px);
    }

    .risk-matrix-head .chart-tool {
      width: 16px;
      height: 16px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: inherit;
      line-height: 1;
    }

    .risk-matrix-head button.chart-tool {
      padding: 0;
      border: 0;
      background: transparent;
      cursor: pointer;
    }

    .risk-matrix-head button.chart-tool:hover {
      color: #409eff;
    }

    .risk-matrix-head .chart-tool svg {
      width: 16px;
      height: 16px;
      stroke: currentColor;
      fill: none;
      stroke-width: 2.2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }

    .risk-matrix-popover {
      position: absolute;
      top: 50px;
      right: 14px;
      z-index: 8;
      display: none;
      width: min(360px, calc(100% - 28px));
      max-height: 220px;
      padding: 12px 14px;
      border: 1px solid #dbe5f2;
      border-radius: 12px;
      background: #fff;
      box-shadow: 0 14px 40px rgba(20, 43, 75, 0.12);
      color: #324a66;
      font-size: 12px;
      line-height: 1.6;
      overflow: auto;
      white-space: pre-wrap;
      pointer-events: auto;
    }

    .risk-matrix-popover.is-open {
      display: block;
    }

    .tile-donut.panel {
      padding-top: 10px;
    }

    .broadcast-item,
    .show-rank-item {
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 12px;
      align-items: center;
      padding: 12px 14px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #fbfdff;
    }

    .broadcast-dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
    }

    .broadcast-item strong,
    .show-rank-item strong {
      font-size: 14px;
      line-height: 1.4;
    }

    .broadcast-item span,
    .show-rank-item span {
      color: var(--muted);
      font-size: 12px;
    }

    .show-only .show-tile--stream {
      overflow: hidden;
      min-height: 0;
    }

    .show-only .show-tile--stream .stream-ticker-viewport {
      flex: 1;
      height: 100%;
      min-height: 0;
      max-height: 100%;
      overflow: hidden;
      position: relative;
    }

    .show-only .show-tile--stream .broadcast-list {
      gap: 8px;
      align-content: start;
      min-width: 0;
    }

    .show-only .show-tile--stream .broadcast-item {
      grid-template-columns: auto 88px minmax(0, 1fr) auto;
      gap: 10px;
      padding: 8px 0;
      border: 0;
      border-radius: 0;
      background: transparent;
      border-bottom: 1px solid #edf2f8;
    }

    .show-only .show-tile--stream .broadcast-item .stream-line {
      display: inline-flex;
      min-width: 0;
      align-items: baseline;
      gap: 8px;
      white-space: nowrap;
      overflow: hidden;
    }

    .show-only .show-tile--stream .broadcast-item:last-child {
      border-bottom: 0;
    }

    .show-only .show-tile--stream .broadcast-item .stream-time {
      color: var(--muted);
      font-size: 12px;
      white-space: nowrap;
    }

    .show-only .show-tile--stream .broadcast-item strong {
      flex: 0 0 auto;
      font-size: 14px;
      font-weight: 700;
      line-height: 1.5;
    }

    .show-only .show-tile--stream .broadcast-item span {
      font-size: 12px;
      line-height: 1.5;
    }

    .show-only .show-tile--stream .broadcast-item .stream-line span {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .show-only .show-tile--stream .broadcast-item > span:last-child {
      color: var(--text);
      font-weight: 700;
      white-space: nowrap;
    }

    .chart-shell {
      padding: 8px 8px 4px;
      border-radius: 14px;
      background: transparent;
      flex: 1;
      display: flex;
      min-height: 0;
    }

    .chart-canvas {
      width: 100%;
      flex: 1;
      min-height: 0;
    }

    .echart-box {
      width: 100%;
      height: 100%;
      min-height: 220px;
      display: block;
    }

    .donut-shell {
      display: flex;
      flex-direction: column;
      gap: 8px;
      flex: 1;
      min-height: 0;
    }

    .chart-meta {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 4px;
    }

    .show-tile--donut .chart-canvas {
      flex: 1;
      min-height: 0;
      overflow: hidden;
    }

    .focus-grid {
      display: grid;
      gap: 12px;
    }

    .focus-card {
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fbfdff;
    }

    .focus-card strong {
      display: block;
      margin-top: 8px;
      font-size: 30px;
      line-height: 1;
    }

    .signal-grid {
      grid-template-columns: 1.05fr 0.95fr;
      margin-bottom: 14px;
    }

    .cascade-panel {
      padding: 14px 16px;
    }

    .cascade-list {
      display: grid;
      gap: 10px;
    }

    .cascade-empty {
      padding: 14px;
      color: var(--muted);
      text-align: center;
      border: 1px dashed var(--line);
      border-radius: 12px;
      background: #fbfdff;
    }

    .cascade-contract,
    .cascade-project,
    .cascade-mold {
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #fff;
    }

    .cascade-contract > summary,
    .cascade-project > summary,
    .cascade-mold > summary {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto auto;
      gap: 10px;
      align-items: center;
      padding: 10px 12px;
      cursor: pointer;
      list-style: none;
    }

    .cascade-contract > summary::-webkit-details-marker,
    .cascade-project > summary::-webkit-details-marker,
    .cascade-mold > summary::-webkit-details-marker {
      display: none;
    }

    .cascade-contract > summary strong,
    .cascade-project > summary strong,
    .cascade-mold > summary strong {
      font-size: 13px;
    }

    .cascade-contract > summary span,
    .cascade-project > summary span,
    .cascade-mold > summary span {
      min-width: 0;
      color: var(--muted);
      font-size: 12px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .cascade-contract > summary em,
    .cascade-project > summary em,
    .cascade-mold > summary em {
      color: var(--blue);
      font-style: normal;
      font-size: 12px;
      white-space: nowrap;
    }

    .cascade-projects,
    .cascade-molds,
    .cascade-parts {
      display: grid;
      gap: 8px;
      padding: 0 10px 10px;
    }

    .cascade-project {
      background: #fbfdff;
    }

    .cascade-mold {
      background: #fffdf9;
    }

    .cascade-part {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto auto;
      gap: 10px;
      align-items: center;
      width: 100%;
      padding: 10px 12px;
      border: 1px solid #e7eef7;
      border-radius: 10px;
      background: #fff;
      cursor: pointer;
      text-align: left;
    }

    .cascade-part:hover {
      border-color: #b9d3f5;
      background: #f7fbff;
    }

    .cascade-part strong {
      font-size: 13px;
    }

    .cascade-part span {
      min-width: 0;
      color: var(--muted);
      font-size: 12px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .cascade-part em {
      color: var(--green);
      font-style: normal;
      font-size: 12px;
      white-space: nowrap;
    }

    .two-col {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }

    .signal-card {
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fbfdff;
    }

    .signal-card strong {
      display: block;
      margin-top: 10px;
      font-size: 28px;
      line-height: 1;
    }

    .signal-card .hint {
      margin-top: 8px;
      color: var(--muted);
      line-height: 1.65;
      font-size: 12px;
    }

    .table-area {
      grid-template-columns: minmax(0, 1.25fr) minmax(320px, 0.75fr);
    }

    .table-shell {
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fff;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }

    th,
    td {
      padding: 12px 14px;
      text-align: left;
      border-bottom: 1px solid #edf2f8;
      vertical-align: top;
    }

    th {
      background: #f8fbff;
      color: var(--muted);
      font-weight: 600;
      white-space: nowrap;
    }

    .route-chip {
      margin-top: 6px;
      color: var(--muted);
      font-size: 11px;
    }

    .badge {
      display: inline-flex;
      align-items: center;
      padding: 4px 8px;
      border-radius: 999px;
      font-size: 11px;
      white-space: nowrap;
    }

    .badge.red {
      color: var(--red);
      background: var(--red-soft);
    }

    .badge.amber {
      color: var(--amber);
      background: var(--amber-soft);
    }

    .badge.blue {
      color: var(--blue);
      background: var(--blue-soft);
    }

    .risk-row {
      cursor: pointer;
      transition: background 0.2s ease;
    }

    .risk-row:hover {
      background: #f9fbff;
    }

    .risk-row.is-active {
      background: #f5f9ff;
    }

    .detail-panel {
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: 16px;
      background: #fff;
    }

    .detail-panel small {
      color: var(--muted);
    }

    .detail-panel h3 {
      margin-top: 6px;
      font-size: 22px;
    }

    .detail-code {
      margin-top: 12px;
      color: var(--blue);
      font-size: 24px;
      font-weight: 700;
    }

    .detail-list {
      display: grid;
      gap: 12px;
      margin-top: 14px;
    }

    .detail-item span {
      display: block;
      color: var(--muted);
      font-size: 12px;
    }

    .detail-item strong {
      display: block;
      margin-top: 6px;
      font-size: 14px;
      line-height: 1.6;
    }

    .detail-actions {
      display: grid;
      gap: 10px;
      margin-top: 16px;
    }

    .detail-action {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #fbfdff;
    }

    .detail-action span:last-child {
      color: var(--muted);
      font-size: 11px;
      text-align: right;
      word-break: break-all;
    }

    .footer-note {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      margin-top: 12px;
      color: var(--muted);
      font-size: 12px;
    }

    .show-only {
      display: none;
    }

    .drive-only {
      display: none;
    }

    .show-mode .show-only {
      display: block;
    }

    .drive-mode .drive-only {
      display: block;
    }

    .show-mode .drive-only-inline,
    .drive-mode .show-only-inline {
      display: none;
    }

    .show-mode .show-only-inline,
    .drive-mode .drive-only-inline {
      display: inline;
    }

    .show-only .show-tile--trend {
      padding: 0;
      overflow: hidden;
    }

    .show-only .show-tile--trend .section-head {
      display: none;
    }

    .show-only .show-tile--trend .chart-shell {
      padding: 8px 8px 2px;
      height: 100%;
    }

    .show-only .show-tile--line,
    .show-only .show-tile--donut {
      min-height: 232px;
    }

    .show-only .show-tile--trend {
      min-height: 232px;
    }

    @media (max-width: 1440px) {
      .main-grid,
      .signal-grid,
      .table-area {
        grid-template-columns: 1fr;
      }

      .show-chart-grid {
        grid-template-columns: 1fr;
      }

      .show-mosaic-grid {
        grid-template-columns: 1fr;
        grid-template-rows: none;
        grid-template-areas:
          "status"
          "trend"
          "risk"
          "donut"
          "stream";
      }

      .stats {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }

    @media (max-width: 1100px) {
      .hero,
      .toolbar {
        grid-template-columns: 1fr;
      }

      .hero-main,
      .hero-side {
        grid-column: auto;
      }

      .hero-overview,
      .hero-focus-list {
        grid-template-columns: 1fr;
      }

      .hero-kpis,
      .hero-focus {
        grid-column: auto;
      }

      .hero-kpis,
      .hero-focus {
        grid-row: auto;
      }

      .hero-kpis {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }

      .hero-kpi,
      .hero-kpi:nth-child(4),
      .hero-kpi:nth-child(5) {
        grid-column: span 1;
      }

      .phase-row,
      .funnel-row,
      .hero-side-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }

      .donut-shell {
        grid-template-columns: 1fr;
      }

      .show-tile--donut svg {
        max-width: 220px;
        margin: 0 auto;
      }
    }

    @media (max-width: 768px) {
      body {
        padding: 0;
      }

      .screen {
        min-height: 100vh;
        border-radius: 0;
        padding: 12px;
      }

      .phase-row,
      .funnel-row,
      .hero-kpis,
      .hero-focus-list,
      .hero-side-grid,
      .stats {
        grid-template-columns: 1fr;
      }

      .footer-note,
      .chart-meta,
      .detail-action,
      .time-box,
      .hero-top,
      .section-head,
      .toolbar-head {
        flex-direction: column;
      }
    }
</style>
