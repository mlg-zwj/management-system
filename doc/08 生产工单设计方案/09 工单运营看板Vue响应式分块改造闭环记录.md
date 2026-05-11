# 工单运营看板 Vue 响应式分块改造闭环记录

## 1. 改造原则

本次改造目标是将 `/visualScreen/index` 工单运营看板从“静态原型模板 + 脚本操作 DOM 覆盖数据”逐步迁移为 Vue 响应式模板。

改造必须按块推进：

1. 做一块
2. 截图对照一块
3. 记录一块
4. 确认闭环后再开始下一块

严禁整页替换、整页重写或一次性改多个区域。每次改造只允许触碰当前分块直接相关的模板、脚本和必要数据结构。

## 2. 基线要求

视觉基线以当前已确认的工单运营看板截图为准，尤其需要保持：

- 卡片边框、圆角、间距、阴影不变
- 顶部 KPI、漏斗、右侧 KPI 的尺寸与排列不变
- ECharts 图表的标题、legend、toolbox、tooltip、坐标轴、颜色、动画风格不变
- 风险分级矩阵必须保持原矩阵样式，不得改成其他热力图视觉
- 页面首屏不得出现静态 mock 数据再切换到真实数据的过程

数据基线以接口返回为准：

- `GET /production/visual-screen/overview`
- `GET /production/visual-screen/risk-list`

## 3. 分块顺序

### 3.1 第 1 块：数据入口与首屏门禁

范围：

- 接口请求流程
- `screenReady` 或等价首屏门禁
- 首次数据应用顺序
- 接口失败时的展示策略

不允许改：

- ECharts option
- 风险矩阵实现
- 页面布局和 CSS

验收：

- 首屏不露静态 mock 数据
- 时间正常显示并走秒
- 图表尺寸正常
- 风险矩阵样式与基线一致
- `npm run build:prod` 通过

### 3.2 第 2 块：顶部左侧总览区

范围：

- 今日开工
- 今日完工
- 待质检
- 整修中
- 延期新增
- 重点工单提醒
- 下达 / 领料 / 开工 / 报工 / 完工 / 质检 / 整修 / 归档漏斗

目标：

- 将该区域由静态 HTML + DOM 覆盖改为 Vue `ref/computed` 驱动
- 保持 DOM 层级、class 名、CSS 不变或最小调整

验收：

- 数值来自真实接口
- 无静态数据闪烁
- 布局、间距、字号、颜色与基线一致
- 重点工单为空时展示明确空态

### 3.3 第 3 块：右上角时间与侧栏 KPI

范围：

- 当前时间
- 当前日期
- 工单总数
- 执行中
- 已延期
- 工单完成率
- 异常挂起

目标：

- 时间由 Vue 生命周期统一管理
- 侧栏 KPI 由 Vue `computed` 驱动

验收：

- 时间正常每秒刷新
- KPI 与接口数据一致
- 展示模式 / 驾驶模式按钮样式不变
- 右侧卡片高度和间距不变

### 3.4 第 4 块：工单状态分布图

范围：

- `showStatusDistribution`
- 状态分布 option
- 状态分布真实数据映射

目标：

- 首个 ECharts option 就使用真实数据
- 不再出现从静态值动画切换到真实值

验收：

- 图表样式与基线一致
- tooltip、toolbox、legend 与基线一致
- 数据与接口 `statusDistribution` 一致
- 无首屏切换动画

### 3.5 第 5 块：开工与完工趋势图

范围：

- `showTrendExecution`
- 开工数量 / 完工数量趋势数据
- 图表刷新、下载、切换折线/柱状能力

目标：

- 图表 option 由 Vue 数据驱动
- 保留原交互能力

验收：

- 折线样式与基线一致
- tooltip、toolbox、坐标轴与基线一致
- 数据来源清晰，不混用静态数组和接口数据

### 3.6 第 6 块：风险分级矩阵与齐套阻塞环图

范围：

- `showRiskMatrixChart`
- `showBlockSourcePie`
- 风险矩阵数据源
- 齐套阻塞来源数据源

特别约束：

- 风险矩阵视觉必须保持基线样式
- 不得更换为不一致的 ECharts 坐标系或其他表现形式
- 如必须调整 ECharts option，先截图验证再进入下一步

验收：

- 风险矩阵单元格、边框、背景色、文字排布与基线一致
- 环图圆环尺寸、颜色、中心文字、legend 与基线一致
- 数据来自接口或明确的聚合计算

### 3.7 第 7 块：生产实时播报与驾驶模式风险表

范围：

- 生产实时播报
- 风险筛选按钮
- 风险工单列表
- 详情联动面板
- 双击跳转

目标：

- 列表和筛选由 Vue 响应式状态驱动
- 移除直接 `innerHTML` 拼接
- 保留原跳转逻辑

验收：

- 筛选结果正确
- 当前选中行与详情面板一致
- 空列表有明确空态
- 双击跳转路径正确
- 驾驶模式布局不变

## 4. 每块闭环记录模板

每完成一块，必须在本节追加记录。

### 块编号：

- 改造范围：
- 涉及文件：
- 改造前问题：
- 改造方式：
- 数据来源：
- 样式对照结论：
- 截图对照结论：
- 构建结果：
- 遗留问题：
- 是否允许进入下一块：

## 5. 当前记录

### 块编号：第 1 块 - 数据入口与首屏门禁

- 改造范围：接口请求顺序、首屏门禁、首次数据应用顺序、首屏状态图静态值切换处理
- 涉及文件：`ruoyi-fastapi-frontend/src/views/production/visualScreen/index.vue`
- 改造前问题：页面首屏会先显示静态原型数据，随后接口数据覆盖，用户可见数据切换
- 改造方式：
  - 增加 `screenReady` 首屏门禁，页面使用 `visibility:hidden` 隐藏静态原型但保留布局尺寸
  - `onMounted` 阶段先请求首屏接口数据，再执行原有 `initStaticVisualScreen()`
  - 初始化完成后立即用真实数据执行 `applyWorkOrderStage(...)`
  - 首次应用状态分布图真实数据时关闭更新动画，避免从静态值动画切换到真实值
  - 首次接口失败时不展示静态原型页面，只记录错误，避免误导为真实数据
- 数据来源：`/production/visual-screen/overview`、`/production/visual-screen/risk-list`
- 样式对照结论：已确认图表尺寸正常，风险分级矩阵样式保持基线，未出现之前矩阵样式变形问题
- 截图对照结论：用户截图确认工单状态分布已无静态数据切换，页面整体样式正常
- 构建结果：`npm run build:prod` 已通过
- 遗留问题：当前块仍保留原“静态模板 + DOM 覆盖”的实现形态，只解决首屏门禁和首次数据应用顺序；完整 Vue 响应式迁移从第 2 块开始
- 是否允许进入下一块：是

## 6. 停止条件

出现以下任一情况，必须停止继续改造，先回滚或修复当前块：

- UTF-8 文件被破坏或出现乱码
- 页面构建失败
- 当前块样式与基线截图明显不一致
- 图表尺寸、tooltip、toolbox、颜色或布局异常
- 数据来源不清晰，无法证明展示值来自真实接口
- 当前块未截图对照

## 7. 文件编码要求

- 所有文件必须保持 UTF-8
- 禁止用会导致编码不确定的命令写入中文内容
- 修改后必须检查无 Unicode 替换字符
- 不得通过整页字符串拼接方式重写 `.vue` 文件

## 8. 第二块闭环记录

### 块编号：第 2 块 - 顶部左侧总览区

- 改造范围：今日开工、今日完工、待质检、整修中、延期新增、重点工单提醒、下达/领料/开工/报工/完工/质检/整修/归档漏斗。
- 涉及文件：`ruoyi-fastapi-frontend/src/views/production/visualScreen/index.vue`
- 改造前问题：该区域仍是静态 HTML，再由 `applyWorkOrderStage()` 通过 DOM 选择器覆盖数值与重点工单列表。
- 改造方式：
  - 新增 `heroKpiItems`、`heroFocusTag`、`heroFocusItems`、`funnelSteps` 响应式状态。
  - 模板使用 `v-for` 与插值表达式渲染该区域。
  - `applyWorkOrderStage()` 改为调用 `updateHeroOverview(...)` 更新响应式状态，不再对该区域执行 `setValues('.hero-kpi .value', ...)`、`setText('.hero-focus-tag', ...)`、`renderHeroFocus(...)`。
  - 保留原 DOM 层级语义、class 名称和 CSS，不改图表、右侧侧栏、风险矩阵。
- 数据来源：`GET /production/visual-screen/overview` 的 `summary`、`execution`、`abnormal`，以及 `GET /production/visual-screen/risk-list` 的 `rows`。
- 样式对照结论：用户截图确认顶部左侧总览区样式未明显偏移，卡片尺寸、重点工单提醒区、漏斗排列保持基线。
- 截图对照结论：截图显示该区域已按真实接口数据展示；重点工单为空时显示“暂无重点工单提醒”，未出现静态样例工单。
- 构建结果：`npm run build:prod` 已通过。
- 遗留问题：漏斗中的“领料/报工/归档”当前接口没有直接业务节点字段，暂按现有 overview 字段映射，后续若要精确口径需补充后端字段或统一定义统计口径。
- 是否允许进入下一块：等待用户确认。

## 9. 第三块闭环记录

### 块编号：第 3 块 - 右上角时间与侧栏 KPI

- 改造范围：当前时间、当前日期、工单总数、执行中、已延期、工单完成率、异常挂起。
- 涉及文件：`ruoyi-fastapi-frontend/src/views/production/visualScreen/index.vue`
- 改造前问题：右侧时间虽然模板已有插值，但旧 `initStaticVisualScreen()` 仍保留 `tick()` 并直接写入 `#clock`、`#dateText`、`#updateStamp`；侧栏 KPI 仍由 `applyWorkOrderStage()` 通过 `.meta-card--stat`、`.meta-card--alert` DOM 选择器覆盖。
- 改造方式：
  - 引入 `computed`，新增 `sideSummary`、`sideAbnormal` 作为接口摘要状态。
  - `sideKpiItems`、`sideAlert` 改为 Vue `computed` 派生，模板继续使用原 `meta-card`、`meta-card--stat`、`meta-card--alert` class 渲染。
  - 新增 `startClock()`、`updateClockText()`、`formatClockDate()`，由 Vue 生命周期启动和清理每秒计时器。
  - 从 `initStaticVisualScreen()` 移除旧 `tick()`、`formatDate()` 和直接写时间 DOM 的逻辑。
  - `applyWorkOrderStage()` 改为调用 `updateSideOverview(...)` 更新响应式状态，不再对右侧 KPI 执行 `setValues('.meta-card--stat ...')` 和 `setText('.meta-card--alert ...')`。
- 数据来源：`GET /production/visual-screen/overview` 的 `summary` 与 `abnormal`。
- 样式对照结论：用户截图确认右侧时间区、展示模式/驾驶模式按钮、侧栏 KPI 卡片高度和间距未出现明显偏移，保持基线布局。
- 截图对照结论：截图显示当前时间、当前日期、工单总数、执行中、已延期、工单完成率、异常挂起均正常展示；未出现静态样例值闪烁或旧 DOM 覆盖残留。
- 构建结果：`npm run build:prod` 已通过。
- 遗留问题：当前块只迁移右上角时间与侧栏 KPI；驾驶模式下方统计卡仍保留原 DOM 覆盖，按分块计划不纳入本块。
- 是否允许进入下一块：是。

## 10. 第四块闭环记录

### 块编号：第 4 块 - 工单状态分布图

- 改造范围：`showStatusDistribution`、状态分布 option、状态分布真实数据映射。
- 涉及文件：`ruoyi-fastapi-frontend/src/views/production/visualScreen/index.vue`
- 改造前问题：`initShowCharts()` 初始化状态分布图时先执行 `statusChart.setOption(statusBarOption())`，`statusBarOption()` 内部带有静态样例状态和值；随后 `applyWorkOrderStage()` 再通过 `updateStatusChart(...)` 覆盖接口数据，存在首个 ECharts option 非真实数据的问题。
- 改造方式：
  - `statusBarOption(rows = [])` 改为接收状态分布数据，`yAxis.data` 和 `series.data` 均从 `rows` 映射。
  - `initShowCharts()` 初始化 `showStatusDistribution` 时直接使用 `statusBarOption(latestOverview.statusDistribution || [])`。
  - `rebuildStatusOption()` 刷新状态图时同样使用 `latestOverview.statusDistribution`，不再回退静态样例。
  - `updateStatusChart(...)` 允许空数组更新图表，避免接口返回空状态时保留旧数据。
  - 保留原状态图标题、图例 graphic、tooltip、toolbox、grid、坐标轴、柱条宽度、背景条、圆角和标签样式。
- 数据来源：`GET /production/visual-screen/overview` 的 `statusDistribution`。
- 样式对照结论：用户截图确认状态分布图卡片、标题、图例、工具按钮、坐标轴、柱条背景和标签样式未出现明显偏移，保持基线视觉。
- 截图对照结论：截图显示状态分布图按当前接口数据展示，待开工 6、其余状态为 0，与顶部/右侧工单总数 6、执行中 0 等口径一致；未出现旧静态样例状态值。
- 构建结果：`npm run build:prod` 已通过。
- 遗留问题：当前块只处理工单状态分布图；开工与完工趋势图仍按第 5 块处理。
- 是否允许进入下一块：是。

## 11. 第五块闭环记录

### 块编号：第 5 块 - 开工与完工趋势图

- 改造范围：`showTrendExecution`、开工数量/完工数量趋势数据、图表刷新、下载、折线/柱状切换能力。
- 涉及文件：
  - `ruoyi-fastapi-backend/module_admin/service/visual_screen_service.py`
  - `ruoyi-fastapi-frontend/src/views/production/visualScreen/index.vue`
- 改造前问题：前端趋势图初始化和刷新均使用静态日期 `05/02` 至 `05/08`，以及静态开工/完工数组 `[7, 15, 12, 26, 28, 23, 34]`、`[4, 9, 12, 16, 18, 17, 23]`；后端虽已有 `_build_trend(...)` 聚合函数，但 overview 接口未返回趋势字段。
- 改造方式：
  - 后端 overview 返回新增 `trend: await cls._build_trend(db)`，字段结构为 `labels`、`started`、`completed`、`reportHours`。
  - 前端新增 `trendExecutionOption(trend)`，初始化 `showTrendExecution` 时直接使用 `latestOverview.trend`。
  - `baseLineOption(...)` 增加 `labels` 入参，x 轴日期不再写死。
  - `rebuildTrendOption(...)` 刷新图表时使用 `latestOverview.trend`，保留原折线/柱状切换记忆。
  - `applyWorkOrderStage(...)` 增加 `updateTrendChart(...)`，定时刷新 overview 后同步更新趋势图数据。
  - 保留原图表标题、legend、tooltip、toolbox、坐标轴、折线颜色、面积阴影、线宽、点样式、下载和 magicType 能力。
- 数据来源：`GET /production/visual-screen/overview` 的 `trend.labels`、`trend.started`、`trend.completed`。
- 样式对照结论：用户截图确认趋势图卡片、标题、legend、toolbox、坐标轴、折线颜色、面积阴影、点样式未出现明显偏移，保持基线视觉。
- 截图对照结论：截图显示趋势图按当前接口日期窗口展示到 05-11，开工 6、完工 3 与顶部今日开工/今日完工一致；旧静态 05/02-05/08 样例趋势已不再出现。
- 构建结果：`npm run build:prod` 已通过；`python -m py_compile ruoyi-fastapi-backend/module_admin/service/visual_screen_service.py` 已通过。
- 遗留问题：当前块只使用开工数量和完工数量；`trend.reportHours` 已由后端返回但本图不展示，后续如需工时趋势可另行设计。
- 是否允许进入下一块：是。

## 12. 第六块闭环记录

### 块编号：第 6 块 - 风险分级矩阵与齐套阻塞环图

- 改造范围：`showRiskMatrixChart`、`showBlockSourcePie`、风险矩阵数据源、齐套阻塞来源数据源。
- 涉及文件：
  - `ruoyi-fastapi-backend/module_admin/service/visual_screen_service.py`
  - `ruoyi-fastapi-frontend/src/views/production/visualScreen/index.vue`
- 改造前问题：风险矩阵使用前端固定 `matrixSeedRows`，齐套阻塞环图使用固定 `BOM 缺项 6 / 缺料 8 / 替代件待确认 3` 和中心值 `17`；刷新按钮也会回到静态样例数据，无法证明来自真实接口。
- 改造方式：
  - 后端 `risk-list` 返回新增 `riskMatrix`，基于现有风险摘要、待质检状态、外协工单统计生成 3x3 矩阵数据。
  - 后端 `risk-list` 返回新增 `blockSource`，基于生成工单候选件校验结果聚合为“齐套零件 / 缺少物料 / 缺少NC程序”，对齐“生成工单（零件BOM校验和NC程序校验）”页面口径。
  - 前端 `riskMatrixOption(rows)` 初始化和刷新均使用 `latestRisk.riskMatrix`。
  - 前端 `blockSourcePieOption(source)` 初始化和刷新均使用 `latestRisk.blockSource`，中心值使用接口 `total`。
  - `applyWorkOrderStage(...)` 增加 `updateRiskMatrixChart(...)`、`updateBlockSourceChart(...)`，接口轮询后同步刷新两个图。
  - 保留风险矩阵 matrix 坐标系、单元格背景、边框、文字 rich label、图例、工具按钮、下载和数据视图能力；保留环图圆环尺寸、颜色、中心文字、legend、tooltip、toolbox 样式。
- 数据来源：`GET /production/visual-screen/risk-list` 的 `riskMatrix`、`blockSource`。
- 样式对照结论：未修改风险矩阵和环图卡片 DOM、CSS、主要 ECharts 视觉参数，只替换数据来源。
- 截图对照结论：等待用户截图确认。
- 构建结果：`npm run build:prod` 已通过；`python -m py_compile ruoyi-fastapi-backend/module_admin/service/visual_screen_service.py` 已通过。
- 遗留问题：零件齐套检查当前按生成工单候选件口径聚合为“齐套零件 / 缺少物料 / 缺少NC程序”三类；若后续业务需要更细粒度来源，需要补充后端明细字段。
- 是否允许进入下一块：等待截图对照确认。
