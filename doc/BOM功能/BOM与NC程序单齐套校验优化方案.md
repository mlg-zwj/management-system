# BOM与NC程序单齐套校验优化方案

## 1. 背景

当前项目中的 BOM 管理，核心解决的是物料齐套问题：

- BOM 维护物料需求
- 系统根据库存计算缺料
- 模具 `material_complete=1` 后即可进入待排产范围
- 工单/排产候选判断也主要围绕 `BOM是否存在缺料`

这套逻辑能覆盖“有料才能生产”，但还没有覆盖“某些工序虽然有料，但还不能开工”的情况。

典型场景如下：

- 某零件工艺路线中存在 NC 类工序
- 该工序实际开工前，必须先有程序单
- 当前系统只检查物料，不检查程序单
- 结果是系统会把“物料齐套但程序未准备”的零件放入待排产、待生成工单范围

这会导致两个问题：

1. 排产准入条件不完整，计划可排但现场不能做
2. BOM 齐套的业务语义被用得过重，后续如果继续叠加刀具、夹具、电极、检具等前置条件，会越来越混乱


## 2. 现状分析

结合当前代码实现，可以确认现状如下：

### 2.1 BOM 齐套只看物料

当前模具的 `material_complete` 由 BOM 缺料情况直接计算：

- 只要该模具关联 BOM 都不缺料，则 `material_complete=1`
- 一旦有缺料，则 `material_complete=0`

这说明 `material_complete` 的语义是“物料齐套”，不是“可排产”或“可开工”。

### 2.2 工单候选/排产候选只校验五类阻塞项

当前候选逻辑主要拦截以下情况：

- 未配置 BOM
- BOM 存在缺料
- 未配置工艺
- 工艺未配置工序
- 已有未关闭工单

还没有“缺程序单”的阻塞码。

### 2.3 工艺工序模型里没有程序单要求

目前 `process_operation` 只维护：

- 工序顺序
- 工时
- 是否可委外
- 工位
- 设备类型
- 工装夹具
- 质量标准

没有以下能力：

- 标记某道工序是否必须有程序单
- 标记程序单类型
- 判断程序单是否齐备

### 2.4 前端页面口径偏向“物料已齐套”

例如排产页当前文案就是“待排产模具列表（物料已齐套）”，这与当前实现一致，但也说明页面没有体现更高层的“生产前置条件是否齐备”。

### 2.5 当前报价单导入尚未承载 NC 需求，但未来会成为重要来源

当前系统里的报价单导入，已经能把：

- 零件
- 工艺
- 工序

关联起来，但现阶段并没有把报价单中的 NC 面位信息纳入系统判定。

后续如果报价单开始稳定提供类似以下列：

- `NC主视图(h)`
- `NC背面(h)`
- `NC侧面正面(h)`
- `NC侧背(h)`
- `NC正面(h)`
- `NC正面的背面(h)`

那么这些列可以作为“该零件未来需要哪些 NC 程序单”的需求来源。

但要注意：

- 报价单只能回答“应不应该有”
- 不能单独回答“文件是否已经出齐”

也就是说，报价单未来适合参与“需求识别”，不适合直接替代“实际文件齐套校验”。

### 2.6 当前可先接入外部成本库 `subgraphs` 的 NC 时间字段

除了本系统报价单导入外，当前外部成本库里已经存在可用于识别 NC 需求的数据来源，例如：

- `subgraphs.nc_z_time`
- `subgraphs.nc_b_time`
- `subgraphs.nc_c_time`
- `subgraphs.nc_c_b_time`
- `subgraphs.nc_z_view_time`
- `subgraphs.nc_b_view_time`
- `subgraphs.nc_roughing_time`
- `subgraphs.nc_milling_time`
- `subgraphs.drilling_time`

这类字段本质上已经在回答：

- 这个零件是否存在对应 NC 加工面位
- 对应面位是否有实际加工时间

因此在系统演进上，建议把 `subgraphs` 视为“现阶段即可接入的 NC 需求来源”，而把未来报价单中的 6 个 NC 列视为“后续补充的另一种需求来源”。

这样系统就不必等报价单改造完成后才开始做程序单齐套，而是可以先接：

- 当前：`subgraphs` NC 时间字段
- 后续：报价单 NC 列
- 最终：统一归口到同一套零件级需求模型

### 2.7 业务收敛口径：3 个 NC 工序 + 6 个面位存在性 + 1 个总时间

结合现阶段业务，建议先不要把 NC 设计得过细，先统一成下面这套最小口径：

- `nc开粗时间`
- `nc精铣时间`
- `nc钻孔时间`

这 3 个字段用于判断：

- 该零件是否属于需要 NC 程序准备的零件
- 后续排产/工单时是否要拦程序单

同时，面位层仍保留 6 个来源字段，但口径只看：

- 有没有数据
- 是否存在对应程序单

不看也不维护：

- 6 个面位的具体时间值
- 6 个面位的精确工时差异

系统内部只维护一份：

- `NC总时间（计算值）`

也就是说：

- 3 个 NC 工序决定“要不要管”
- 6 个面位决定“该检查哪些程序单”
- 总时间决定“计划工时怎么汇总”，但不要求落到零件主表


## 3. 核心问题

这个问题的本质不是“BOM 要不要多检查一个字段”，而是：

**当前系统把“物料齐套”和“具备排产条件”混成了一层判断。**

建议拆开两层语义：

### 3.1 第一层：物料齐套

只回答 BOM 和库存问题：

- 有没有 BOM
- 物料够不够
- 是否缺料

继续保留在现有 BOM 管理域内。

### 3.2 第二层：生产前置条件齐套

回答“这个零件/模具现在能不能进入排产”：

- 物料是否齐套
- 工艺是否完整
- 工序是否完整
- NC 工序是否已有程序单
- 未来可扩展刀具、夹具、电极、检具、首件确认等条件

这层更适合命名为：

- 生产准备就绪
- 排产准备完成
- 前置条件齐套
- manufacturing readiness


## 4. 优化目标

本次优化建议达到以下目标：

1. 保持 `material_complete` 只代表“物料齐套”，不混入程序单语义
2. 新增“程序单齐套”判断能力，覆盖 NC 类工序
3. 在工单候选和排产候选阶段统一拦截“缺程序单”
4. 页面上能明确区分“物料已齐套”和“具备排产条件”
5. 为后续扩展其他前置资源条件预留统一模型


## 5. 推荐设计原则

### 5.1 不修改 `material_complete` 原有定义

不建议把“程序单是否存在”直接塞进 `material_complete`。

原因：

- 现有字段语义清晰，已经是物料域概念
- 改语义会影响已有列表、报表、筛选、联动逻辑
- 后续再加更多非物料条件时，会导致字段越来越失真

### 5.2 程序单应建模为工序级前置资源

程序单不是 BOM 明细，不属于物料需求；
它更接近“某道工序开工前必须具备的生产准备资源”。

所以最合理的挂载位置是：

- 工艺-工序关系上定义“该工序是否要求程序单”
- 零件/工序维度上维护“程序单是否已具备”

### 5.3 排产准入判断应统一归口

不要在多个页面各自写一套判断。

建议把“可生成工单/可进入待排产”的所有阻塞条件统一收口到候选判断逻辑中，形成统一的：

- `selectable`
- `block_code`
- `block_reason`

这样前端展示和后续扩展都会简单很多。

### 5.4 报价单负责识别需求，工程文件负责证明齐套

如果未来报价单开始承载 NC 相关列，建议明确分层：

- 报价单：识别该零件需要哪些 NC 面位/程序单类型
- 工程程序单 Excel：识别程序单明细是否已经生成
- 工程目录或 MinIO 前缀：识别实际 NC 文件是否已经存在

不要把这三层混成一个字段，否则后面会出现：

- 报价单显示需要 NC，但文件尚未出
- 报价单未更新，但工程文件已经存在
- Excel 有模板页，但没有真实程序明细

最稳妥的做法是把它们拆成“需求来源”和“文件来源”两层，再在 readiness 层统一汇总。

### 5.5 需求来源允许多源并存，但统一汇总到同一口径

未来程序单需求不应只依赖单一来源，而应允许多源输入：

- 外部成本库 `subgraphs`
- 报价单 NC 列
- 人工补录
- 后续工程系统同步

但无论来源有多少种，进入 readiness 校验前都建议统一沉淀成同一种结构，例如：

- `part_nc_requirement`

这样可以避免后续候选判断层出现：

- 针对报价单写一套规则
- 针对 `subgraphs` 再写一套规则
- 针对人工补录再写一套规则

统一模型比统一来源更重要。

### 5.6 面位时间字段只作布尔识别，不作工时维护

无论需求来源是报价单还是 `subgraphs`，类似下面这类字段：

- `NC主视图(h)`
- `NC背面(h)`
- `NC侧面正面(h)`
- `NC侧背(h)`
- `NC正面(h)`
- `NC正面的背面(h)`

都建议只按“是否有值/是否大于 0”处理。

即：

- 有值：生成对应程序单需求
- 无值：不生成对应程序单需求

不要把这些字段继续带入系统做长期维护，否则后面会出现：

- 面位时间需要反复同步
- 工程文件更新后时间不一致
- 现场并不真正关心这些细分值

更符合现场使用的方式是：

- 面位字段只决定“检查哪些程序单”
- 工时层只维护总时间


## 6. 数据模型建议

## 6.1 在工艺工序关系表增加程序单要求标记

建议在 `process_operation` 增加以下字段：

| 字段名 | 类型 | 含义 |
| --- | --- | --- |
| `requires_program_sheet` | smallint/default 0 | 该工序是否必须有程序单 |
| `program_sheet_type` | varchar(30) | 程序单类型，如 `nc`、`edm`、`wire_cut` |
| `program_sheet_rule` | varchar(30) | 校验规则，如 `required`、`optional` |

说明：

- 最低配只加 `requires_program_sheet` 也能先落地
- 如果现场不仅有 NC，还会区分放电、线割、电极程序，建议一开始就加 `program_sheet_type`

推荐初版最少字段：

- `requires_program_sheet`
- `program_sheet_type`


## 6.2 新增程序单主表

建议新增表，例如：`program_sheet`

建议字段如下：

| 字段名 | 类型 | 含义 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `sheet_no` | varchar(64) | 程序单号 |
| `sheet_type` | varchar(30) | 程序单类型，`nc`/`edm`/`wire_cut` |
| `mold_id` | bigint | 模具ID |
| `part_id` | bigint | 零件ID |
| `process_id` | bigint | 工艺ID |
| `operation_id` | bigint | 工序ID |
| `version_no` | varchar(32) | 版本号 |
| `status` | varchar(20) | 状态，如 `draft`、`approved`、`released`、`obsolete` |
| `file_url` | varchar(500) | 程序文件/附件地址 |
| `remark` | text | 备注 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `created_by` | bigint | 创建人 |
| `updated_by` | bigint | 更新人 |
| `is_deleted` | smallint | 软删除标记 |

### 6.2.1 为什么建议关联到 `part_id + operation_id`

因为程序单是否存在，最终是针对“某个零件的某道工序”生效。

只关联模具不够细，原因如下：

- 一个模具下可能多个零件
- 多个零件都可能有 NC 工序
- 程序单粒度通常不是“模具级统一一个”

### 6.2.2 是否一定要加 `process_id`

建议加。

原因：

- 零件可能调整工艺路线
- 同一零件在不同工艺版本下，程序单可能不同
- 后续追溯和设变影响分析更方便

### 6.2.3 状态建议以“已发布/已审核”为可用口径

程序单不能只判断“有记录”。

建议以以下状态作为“程序单已就绪”：

- `approved`
- `released`

不建议把 `draft` 算作齐套，否则现场仍可能无法开工。

## 6.3 增加“NC需求来源”模型，兼容未来报价单接入

为了支持未来报价单中的 6 个 NC 列，建议不要把这些列直接写死进工序主数据，而是增加一层“零件级 NC 需求”模型。

可选设计有两种：

### 方案 A：在 `part` 上增加 6 个布尔/数值字段

例如：

- `nc_a_required`
- `nc_b_required`
- `nc_c_required`
- `nc_d_required`
- `nc_e_required`
- `nc_f_required`

优点：

- 改动少
- 查询简单

缺点：

- 只能覆盖固定 6 列
- 后续如果增加 EDM、线割、工序单、电极图等，会继续膨胀

### 方案 B：新增零件级需求表

例如：`part_nc_requirement`

建议字段：

| 字段名 | 类型 | 含义 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `part_id` | bigint | 零件ID |
| `process_id` | bigint | 工艺ID |
| `requirement_type` | varchar(30) | 需求类型，如 `nc_program` |
| `requirement_code` | varchar(30) | 需求编码，如 `A/B/C/D/E/F` |
| `required_flag` | smallint | 是否必需 |
| `source_type` | varchar(30) | 来源，如 `quote_sheet` / `manual` / `engineering_sync` |
| `source_value` | varchar(100) | 原始值，如报价单中的小时/金额 |
| `remark` | text | 备注 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `is_deleted` | smallint | 软删除标记 |

更推荐方案 B。

原因：

- 报价单的 6 个 NC 列只是第一种来源
- 后面还可能接 EDM、线割、工序单、电极、检具
- 统一成需求表后，扩展性更好

### 6.3.1 报价单 6 个 NC 列的推荐映射

建议先把报价单中的 6 列映射成统一编码：

| 报价单列 | 推荐 requirement_code |
| --- | --- |
| `NC主视图(h)` | `A` |
| `NC背面(h)` | `B` |
| `NC侧面正面(h)` | `C` |
| `NC侧背(h)` | `D` |
| `NC正面(h)` | `E` |
| `NC正面的背面(h)` | `F` |

映射规则建议：

- 某列值 `> 0`，则视为该零件存在对应 NC 需求
- 某列值为空或 `0`，则默认不产生该需求

注意这只是“需求识别规则”，不是“文件齐套规则”。

并且这里的值只用于判断“有没有需求”，不用于维护该面位的具体时间。

### 6.3.2 报价单导入与工艺工序的关系

未来报价单导入时，建议形成两层结果：

1. 继续像现在一样导入零件、工艺、工序
2. 额外把 6 个 NC 列同步成 `part_nc_requirement`

这样后续 readiness 校验就可以同时拿到：

- 该零件有哪些工序
- 该零件有哪些 NC 需求面位

再进一步和程序单文件做匹配。

### 6.3.3 `subgraphs` 与统一需求模型的关系

建议把 `subgraphs` 也按同样方式映射到 `part_nc_requirement`。

例如：

| `subgraphs` 字段 | 映射方式 |
| --- | --- |
| `nc_z_time > 0` | 生成一条 `requirement_code=Z` 的 NC 需求 |
| `nc_b_time > 0` | 生成一条 `requirement_code=B` 的 NC 需求 |
| `nc_c_time > 0` | 生成一条 `requirement_code=C` 的 NC 需求 |
| `nc_c_b_time > 0` | 生成一条 `requirement_code=C_B` 的 NC 需求 |
| `nc_z_view_time > 0` | 生成一条 `requirement_code=Z_VIEW` 的 NC 需求 |
| `nc_b_view_time > 0` | 生成一条 `requirement_code=B_VIEW` 的 NC 需求 |

这里要特别注意：

- `subgraphs` 当前字段命名并不一定和报价单未来的 `A/B/C/D/E/F` 完全等价
- 两者之间是否一一对应，需要业务再确认

所以系统设计上不建议把 `subgraphs` 字段强行写死成报价单字母列，而应先保留“来源字段编码”，再通过映射表或配置做统一。

### 6.3.4 `subgraphs` 的推荐落地方式再收敛一层

结合当前业务，建议把 `subgraphs` 分成两层使用：

#### 第一层：3 个 NC 工序字段

用于识别是否存在 NC 加工，以及给出总时间来源：

- `nc_roughing_time`
- `nc_milling_time`
- `drilling_time`

建议规则：

- 任一字段 `> 0`，则该零件属于 NC 零件
- 三者合计可作为 `NC总时间` 来源

#### 第二层：6 个面位字段

用于识别需要检查哪些程序单：

- `nc_z_time`
- `nc_b_time`
- `nc_c_time`
- `nc_c_b_time`
- `nc_z_view_time`
- `nc_b_view_time`

建议规则：

- 只要某字段 `> 0`，就生成对应面位程序单需求
- 不维护该字段的具体工时值

这样系统会更清晰：

- 是否要 NC：看 3 个工序字段
- 检查哪些程序单：看 6 个面位字段
- 工时怎么算：只看总时间


## 7. 校验口径设计

## 7.1 新增“程序单齐套”判断口径

对每个零件候选项，按其工艺路线遍历工序：

1. 取该零件的 `process_id`
2. 获取 `process_operation` 列表
3. 找出 `requires_program_sheet=1` 的工序
4. 对这些工序逐一检查是否存在可用程序单
5. 若任一必需工序缺少程序单，则该零件不可排产

### 7.1.1 建议的程序单可用条件

程序单满足以下条件时，视为可用：

- `part_id` 匹配当前零件
- `operation_id` 匹配当前工序
- `sheet_type` 与工序要求匹配
- `status in ('approved', 'released')`
- 未删除

### 7.1.2 一条工序是否允许多个程序单

允许，但候选判断只需判断“是否存在至少一条可用程序单”。

如后续需要更严格规则，可扩展为：

- 必须唯一有效版本
- 必须是当前最新版本
- 必须与当前工艺版本匹配

### 7.1.3 程序单齐套应同时校验“需求”和“文件”

未来接入报价单后，程序单齐套不应只看文件，也不应只看报价单，而应按下面顺序判断：

1. 先识别需求来源
2. 再校验文件来源
3. 最后汇总为 readiness

建议规则如下：

#### 第一步：识别是否需要程序单

需求可来自：

- 工序类型配置：`operation.requires_program_sheet=1`
- 外部成本库同步的 NC 需求：如 `subgraphs`
- 零件级 NC 需求：`part_nc_requirement`
- 后续人工补录需求

其中建议优先按下面顺序落地：

1. 用 `nc_roughing_time / nc_milling_time / drilling_time` 判断该零件是否存在 NC 工序
2. 用 6 个面位字段判断具体需要检查哪些程序单
3. 用实际工程文件判断这些程序单是否齐套

#### 第二步：识别是否已具备实际文件

文件来源可来自：

- `program_sheet` 表中的结构化记录
- 工程程序单 Excel 中对应 sheet 是否存在有效程序明细
- 本地工程目录下是否存在匹配文件
- MinIO 对象前缀下是否存在匹配文件

#### 第三步：统一汇总口径

只有满足下面条件时，才算 `program_ready=true`：

- 存在明确需求
- 每一项必需需求都能找到对应文件或可用记录

如果需求存在但文件不存在，则应明确阻塞，而不是模糊地按“未配置工艺”或“缺工序”处理。

### 7.1.4 推荐的阻塞原因细分

在原有 `missing_program_sheet` 基础上，建议预留更细的阻塞原因：

| block_code | 含义 |
| --- | --- |
| `missing_program_requirement` | 尚未识别出程序单需求口径 |
| `missing_program_sheet` | 已识别出需求，但缺少程序单文件 |
| `program_sheet_empty` | 找到工程程序单模板，但没有有效程序明细 |
| `program_file_missing` | 程序单存在，但实际 NC 文件不存在 |

初版可以仍然只返回一个统一码：

- `missing_program_sheet`

但后端内部建议按更细粒度保留明细，方便后面前端展示。


## 7.2 新增统一候选判断结果

在当前 `selectable / block_code / block_reason` 基础上，新增以下阻塞码：

| block_code | 含义 |
| --- | --- |
| `missing_program_sheet` | 缺少程序单 |
| `program_sheet_unreleased` | 程序单存在但未发布 |

其中初版可以先只做一个：

- `missing_program_sheet`

对应文案建议：

- `NC工序缺少程序单`
- `存在必须程序单的工序，但程序单未准备完成`


## 7.3 建议新增 readiness 汇总字段

为了让前后端展示更清晰，建议在候选数据中增加以下返回字段：

| 字段 | 含义 |
| --- | --- |
| `material_ready` | 物料是否齐套 |
| `program_ready` | 程序单是否齐套 |
| `process_ready` | 工艺和工序是否完整 |
| `production_ready` | 最终是否可排产 |

计算规则建议：

- `material_ready = bom_count > 0 and shortage_item_count = 0`
- `program_ready = 所有要求程序单的工序均已具备程序单`
- `process_ready = process_id存在 and operation_count > 0`
- `production_ready = material_ready and program_ready and process_ready and 无未关闭工单`

补充建议：

- `total_nc_time = nc_roughing_time + nc_milling_time + drilling_time`

这部分可以作为工时汇总来源，但不必拆成 6 个面位时间长期维护。

这样页面就不必只显示一个“齐套/不齐套”，而是能把阻塞拆开看。


## 8. 页面与交互优化建议

## 8.1 BOM 页面

当前 BOM 页面建议继续保留物料视角，但增加“生产前置条件”区域。

建议分成两个板块：

### 板块一：物料齐套

- BOM项数
- 缺料项数
- 总缺料数量
- 采购进度

### 板块二：工序前置条件

- 需程序单工序数
- 已具备程序单工序数
- 缺程序单工序数
- 程序单状态明细

这样用户在 BOM 检查阶段就能同时看到：

- 料够不够
- 程序准备好没有

但语义上仍然区分清楚。


## 8.2 待生成工单列表

建议在候选列表里新增字段：

- 物料齐套
- 程序单齐套
- 总体可生成
- 阻塞原因

示例：

| 零件 | 物料齐套 | 程序单齐套 | 总体可生成 | 阻塞原因 |
| --- | --- | --- | --- | --- |
| 前模仁A | 是 | 否 | 否 | NC工序缺少程序单 |
| 滑块B | 是 | 是 | 是 | - |


## 8.3 排产页面

当前页面标题是：

- 待排产模具列表（物料已齐套）

建议调整为以下任一方案：

### 方案A：更准确

- 待排产模具列表（前置条件已满足）

### 方案B：分层展示

- 待排产模具列表
- 并单独显示列：`物料齐套`、`程序单齐套`、`可排产`

更推荐方案 B。

原因：

- 信息更透明
- 不会因为标题变化造成口径歧义
- 现场人员可以一眼看出为什么不能排


## 8.4 程序单缺失时的交互建议

当用户尝试生成工单或加入排产时，如果缺程序单，建议提示：

### 提示文案示例

`零件[前模仁A]存在必须程序单的NC工序，但程序单未发布，暂不可排产。`

### 附带明细建议

- 缺失工序：CNC精铣
- 要求类型：NC程序单
- 当前状态：未找到已发布程序单


## 9. 后端实现建议

## 9.1 第一阶段：最小可落地版本

目标：

- 不重构现有 BOM 主链路
- 在现有候选判断上新增程序单校验

建议改动：

1. `process_operation` 增加 `requires_program_sheet`、`program_sheet_type`
2. 新增 `program_sheet` 表
3. 新增 DAO/Service：按 `part_id + operation_id + type` 查询可用程序单
4. 扩展候选查询返回结构，增加程序单检查结果
5. 扩展候选判断逻辑，增加 `missing_program_sheet`

这一阶段不必修改 `material_complete` 的计算逻辑。

### 9.1.1 第一阶段就预留报价单接入口

即使当前报价单还没有稳定提供 NC 数据，也建议在设计上先预留导入口径：

1. 在报价单导入服务中预留 NC 列映射能力
2. 当报价单 NC 列开始生效时，可直接同步到 `part_nc_requirement`
3. readiness 校验优先复用统一需求表，不需要重构候选逻辑

这样未来接入时只需要补：

- 报价单列映射
- 导入写库
- 前端展示

而不需要重写工单候选和排产候选。

### 9.1.2 文件读取方式建议从第一天就按“本地/MinIO统一抽象”

因为后续工程文件会迁移到 MinIO，建议程序单校验服务从一开始就抽象成统一接口：

- `list_program_files(part_code, requirement_code, storage_context)`
- `check_program_sheet_content(resource)`

本地目录时：

- 读取工程目录
- `glob` 匹配文件

MinIO 时：

- 按对象前缀列举文件
- 读取 Excel 对象内容检查 sheet

这样可以保证：

- 现在先跑本地文件
- 以后切 MinIO 不改业务口径


## 9.2 第二阶段：形成统一 readiness 模型

目标：

- 从“物料齐套”升级到“生产准备齐套”

建议改动：

1. 在候选返回中正式加入：
   - `materialReady`
   - `programReady`
   - `processReady`
   - `productionReady`
2. 前端列表与详情统一按 readiness 展示
3. 排产待选列表按 `productionReady=true` 过滤


## 9.3 第三阶段：扩展为更多前置资源校验

未来可继续纳入：

- 电极是否完成
- 刀具是否齐备
- 夹具是否齐备
- 检具是否齐备
- 首件确认是否完成
- 外协回件是否到位

到这一步时，可以把程序单校验抽象成“前置资源检查器”。


## 10. 推荐的技术落点

结合当前项目结构，建议重点落在以下位置：

### 10.1 数据层

- `process_operation` 表增加程序单要求字段
- 新增 `program_sheet` 表

### 10.2 DAO 层

新增程序单查询 DAO，例如：

- `program_sheet_dao.py`

提供方法：

- 按零件+工序查询有效程序单
- 按零件批量汇总程序单齐套情况

### 10.3 Service 层

新增程序单校验服务，例如：

- `program_sheet_service.py`
- 或 `production_readiness_service.py`

更推荐第二种命名，因为后续更容易扩展。

### 10.4 候选判断收口点

建议继续以当前候选判断为统一准入入口：

- 工单候选
- 待排产候选

都统一复用 readiness 判断函数。


## 11. 业务口径建议

为了避免部门间理解不一致，建议统一以下口径：

### 11.1 BOM齐套

只表示：

- BOM 已建立
- 所需物料不缺

### 11.2 程序单齐套

只表示：

- 工艺中要求程序单的工序，均已具备可用程序单

补充说明：

- 如果未来报价单定义了 NC 需求列，则还应满足“报价单识别出的必需 NC 需求已具备文件”
- 也就是说，程序单齐套 = 工序要求 + 零件需求 两层都满足

### 11.3 可排产

表示：

- 物料齐套
- 程序单齐套
- 工艺完整
- 工序完整
- 无其他阻塞

### 11.4 可开工

如后续需要更严谨，还可以比“可排产”再高一级，加入：

- 设备可用
- 人员已派工
- 刀具夹具到位


## 12. 风险与注意事项

## 12.1 不要把程序单直接当作 BOM 明细

否则会出现以下问题：

- 程序单不是消耗型物料
- 不适合走库存/缺料逻辑
- 后续报表会混淆“物料需求”和“工艺准备”

## 12.2 不要直接修改 `material_complete` 的业务定义

否则会影响：

- 现有页面筛选
- 现有报表口径
- 现有联动判断

更安全的方式是新增 readiness 维度。

## 12.3 程序单状态要有“可用”口径

不能只看是否存在记录。

建议至少区分：

- 草稿
- 已审核
- 已发布
- 已作废

否则容易出现“有程序单但不能用”的假齐套。


## 13. 推荐实施顺序

建议按下面顺序推进：

### 第一步：建立最小数据基础

- 增加工艺工序上的程序单要求标记
- 建立程序单主表

### 第二步：打通候选校验

- 工单候选增加程序单检查
- 排产候选增加程序单检查
- 增加新的阻塞码和阻塞原因

### 第三步：优化前端展示

- 候选列表显示程序单齐套状态
- 排产列表从“物料已齐套”升级为“前置条件透明展示”

### 第四步：扩展统一 readiness 模型

- 形成可持续扩展的“生产前置条件齐套”能力


## 14. 建议的数据库设计稿

为了让方案可以直接进入开发阶段，建议按下面结构落库。

### 14.1 `part` 表建议不新增 NC 判断字段

目标：

- 不在零件主表冗余维护 `nc_process_required`
- 不在零件主表冗余维护 `NC总时间`
- 让 NC 判定回到“工序类型 + 零件需求”两层

建议：

- `part` 表不新增 `nc_process_required`
- `part` 表不新增 `nc_total_time`
- 零件是否属于 NC 零件，运行时通过工艺路线和工序类型判断
- 零件缺哪些程序单，通过 `part_nc_requirement` 判断

说明：

- 如果某零件当前工艺路线里存在“要求程序单”的工序类型，则该零件天然属于需要做程序单齐套判断的零件
- 因为这个结论可以算出来，所以没必要再落到 `part` 表
- 页面如果要展示 NC 总时间，也建议从工艺工序总工时或同步源实时汇总

### 14.2 新增 `part_nc_requirement` 表

目标：

- 承接 6 个面位程序单需求
- 兼容 `subgraphs`、报价单、人工补录多来源

建议字段：

| 字段名 | 类型 | 含义 |
| --- | --- | --- |
| `id` | bigserial | 主键 |
| `part_id` | bigint not null | 零件ID |
| `process_id` | bigint | 工艺ID |
| `requirement_type` | varchar(30) not null | 需求类型，建议初版固定 `nc_program` |
| `requirement_code` | varchar(30) not null | 需求编码，如 `B`、`B_VIEW`、`C` |
| `required_flag` | smallint default 1 | 是否必需 |
| `source_type` | varchar(30) not null | 来源，如 `subgraphs` / `quote_sheet` / `manual` |
| `source_code` | varchar(50) | 来源字段编码，如 `nc_b_time` |
| `source_value` | varchar(100) | 原始值，保留追溯用 |
| `remark` | varchar(500) | 备注 |
| `created_by` | bigint | 创建人 |
| `created_at` | timestamp default current_timestamp | 创建时间 |
| `updated_by` | bigint | 更新人 |
| `updated_at` | timestamp | 更新时间 |
| `is_deleted` | smallint default 0 | 软删除 |

推荐约束：

- 唯一索引：`(part_id, requirement_type, requirement_code, source_type, is_deleted)`

### 14.3 新增 `program_sheet` 表

目标：

- 承接“实际程序单/工序单文件”
- 同时兼容本地路径与 MinIO 对象

建议字段：

| 字段名 | 类型 | 含义 |
| --- | --- | --- |
| `id` | bigserial | 主键 |
| `sheet_no` | varchar(64) | 程序单编号 |
| `sheet_type` | varchar(30) not null | 类型，如 `nc_program` / `operation_sheet` |
| `part_id` | bigint not null | 零件ID |
| `process_id` | bigint | 工艺ID |
| `requirement_code` | varchar(30) | 对应面位编码，如 `B` / `B_VIEW` |
| `storage_type` | varchar(20) not null | `local` / `minio` |
| `file_name` | varchar(255) | 文件名 |
| `file_url` | varchar(500) | 可访问地址或逻辑路径 |
| `object_key` | varchar(500) | MinIO 对象 key |
| `object_prefix` | varchar(500) | MinIO 前缀或本地目录前缀 |
| `sheet_name` | varchar(100) | Excel 中的 sheet 名 |
| `status` | varchar(20) default 'active' | 状态，如 `draft` / `approved` / `released` / `active` |
| `total_time` | numeric(10,2) | 程序单总时间，可选 |
| `remark` | varchar(500) | 备注 |
| `created_by` | bigint | 创建人 |
| `created_at` | timestamp default current_timestamp | 创建时间 |
| `updated_by` | bigint | 更新人 |
| `updated_at` | timestamp | 更新时间 |
| `is_deleted` | smallint default 0 | 软删除 |

说明：

- `program_sheet` 负责“文件存在与否”和“文件位置”
- 不负责维护 6 个面位时间

### 14.4 工序类型 / 工艺工序关系建议增加字段

目标：

- 标记哪些工序类型属于需要程序单校验的工序
- 让“是否需要程序单”由工序类型直接驱动

推荐做法：

#### 方案 A：维护在工序主数据 `operation`

先说明“校验模式”为什么存在：

- 第一种：`by_requirement`
  - 按零件需求编码校验
  - 适合 NC 程序单
  - 例如零件导入后识别出 `B / C / B_VIEW` 这些需求，就逐个检查这些需求对应的程序单是否存在

- 第二种：`by_operation_type`
  - 按工序类型本身校验
  - 不细分到具体面位编码
  - 只要该工序类型对应有一份程序单或工序单，就算通过
  - 更适合以后放电单、线割单、装配工序单这类不分 6 个面的文件

当前第一版建议：

- `CNC开粗`
- `CNC精铣`
- `CNC钻孔`

统一先用 `by_requirement`。

建议新增字段：

| 字段名 | 类型 | 含义 |
| --- | --- | --- |
| `requires_program_sheet` | smallint default 0 | 该工序类型是否要求程序单 |
| `program_sheet_type` | varchar(30) | 程序单类型，初版建议 `nc_program` |
| `program_check_mode` | varchar(30) | 校验模式，如 `by_requirement` |

适用场景：

- 当前工序是公共数据类型
- 同一种工序在绝大多数场景下规则一致

#### 方案 B：维护在 `process_operation`

如果后续发现同一工序类型在不同工艺里规则不一致，再把字段下沉到 `process_operation` 做覆盖。

当前更推荐方案 A。

推荐业务口径：

- `nc开粗`
- `nc精铣`
- `nc钻孔`

这 3 个工序类型如果出现在某零件工艺中，就视为该零件属于 NC 零件。

### 14.5 是否需要单独建 `part_readiness_snapshot`

初版建议：

- 不需要

原因：

- 当前 readiness 可以实时算
- 先把规则跑通更重要

后续如果性能或报表有要求，再新增快照/汇总表。


## 15. 同步规则设计

### 15.1 从 `subgraphs` 同步到业务库

建议同步逻辑：

#### 第一步：识别 NC 工序需求

取：

- `nc_roughing_time`
- `nc_milling_time`
- `drilling_time`

规则：

- 任一字段 `> 0`，则可判定该零件存在 NC 工序需求
- `NC总时间 = nc_roughing_time + nc_milling_time + drilling_time`

这里建议作为计算值或同步过程中的临时汇总值使用，不回写到 `part` 主表。

#### 第二步：识别 6 个面位程序单需求

取：

- `nc_z_time`
- `nc_b_time`
- `nc_c_time`
- `nc_c_b_time`
- `nc_z_view_time`
- `nc_b_view_time`

规则：

- 某字段 `> 0`，就在 `part_nc_requirement` 中生成一条需求
- 某字段 `= 0`，不生成该需求
- 原始值写入 `source_value`
- 来源写入 `source_type='subgraphs'`

#### 第三步：建立编码映射

建议先用独立映射配置，不直接写死在业务逻辑：

| 来源字段 | requirement_code |
| --- | --- |
| `nc_z_time` | `Z` |
| `nc_b_time` | `B` |
| `nc_c_time` | `C` |
| `nc_c_b_time` | `C_B` |
| `nc_z_view_time` | `Z_VIEW` |
| `nc_b_view_time` | `B_VIEW` |

如果后面确认要和报价单 `A/B/C/D/E/F` 统一，可以再在映射层改，不要直接改历史数据含义。

### 15.2 从报价单同步到业务库

当报价单开始提供 6 个 NC 列后，建议同步逻辑与 `subgraphs` 保持一致：

- 报价单列值 `> 0`：生成对应 `part_nc_requirement`
- 不同步面位时间到业务主表
- 不维护 6 个面位工时
- 如能推导总时间，则只作为展示/计算值使用，不要求写入 `part`

### 15.3 从工程文件同步到 `program_sheet`

文件来源有两类：

- 本地工程目录
- MinIO 对象存储

建议同步时只记录：

- 文件位置
- 文件类型
- 对应零件
- 对应需求编码

不强制要求把文件内容全部入库。


## 16. 接口与服务改造清单

### 16.1 DAO 层

建议新增：

- `part_nc_requirement_dao.py`
- `program_sheet_dao.py`
- `production_readiness_dao.py`（如有需要）

至少提供方法：

- 按 `part_id` 查询 NC 需求
- 按 `part_id + requirement_code` 查询程序单文件
- 批量汇总零件程序单齐套情况

### 16.2 Service 层

建议新增：

- `production_readiness_service.py`
- `program_sheet_service.py`
- `part_nc_requirement_service.py`

职责建议：

- `part_nc_requirement_service`：负责接收 `subgraphs` / 报价单需求并入库
- `program_sheet_service`：负责文件登记、文件匹配、Excel sheet 检查
- `production_readiness_service`：负责统一输出 `materialReady / programReady / productionReady`

### 16.3 现有服务改造点

需要改造的现有入口：

- `part_service.py`
  说明：预留报价单 NC 列导入映射
- `work_order_service.py`
  说明：生成工单前增加 readiness 校验
- `production_schedule_service.py`
  说明：待排产候选增加 readiness 校验
- `work_order_candidate_helper.py`
  说明：统一追加 `missing_program_sheet` 等阻塞码

### 16.4 接口建议

建议新增以下接口：

1. `POST /production/programSheet/import`
   用于登记程序单文件或同步文件元数据
2. `GET /production/programSheet/list`
   按零件/需求编码查看已有程序单
3. `POST /production/readiness/refresh/{part_id}`
   手动刷新零件 readiness
4. `GET /production/readiness/list`
   批量查询 readiness 状态
5. `POST /system/part/nc-requirement/sync`
   从 `subgraphs` 或报价单同步 NC 需求

### 16.5 候选列表返回字段建议

建议在工单候选、排产候选里新增：

| 字段 | 含义 |
| --- | --- |
| `ncProcessRequired` | 是否属于 NC 零件（运行时判断） |
| `ncTotalTime` | NC 总时间（计算值，可不落库） |
| `requiredProgramCount` | 应有程序单数 |
| `readyProgramCount` | 已有程序单数 |
| `missingProgramCount` | 缺少程序单数 |
| `missingProgramCodes` | 缺失需求编码列表 |
| `programReady` | 程序单是否齐套 |


## 17. 第一版推荐实现边界

为了避免第一版做得过大，建议先只做下面这些：

### 必做

- 新增 `part_nc_requirement`
- 新增 `program_sheet`
- 从 `subgraphs` 同步 NC 需求
- 工单候选/排产候选增加程序单校验
- 缺失时返回 `missing_program_sheet`

### 先不做

- 报价单 NC 列正式导入
- 面位时间长期维护
- 程序单状态工作流
- readiness 快照表
- 自动解析全部工程 Excel 内容并写回数据库

这样第一版最容易成功，也最符合你现在的口径：

- 只关心有没有 NC 数据
- 只关心有没有对应程序单
- 只维护总时间

补充说明：

- 这里的“只维护总时间”，建议维护在工艺/工序或同步计算口径中
- 不建议为了 NC 再额外把总时间冗余回写到零件主表


## 18. 最终建议结论

针对“NC 工序还需要检查程序单”的需求，推荐方案不是修改 BOM 语义，而是：

**保留 BOM 继续只负责物料齐套，在排产准入层新增‘程序单齐套’校验，并逐步升级为统一的生产 readiness 模型。**

这样做的优点是：

- 语义清晰
- 对现有系统冲击小
- 便于渐进式上线
- 未来可继续扩展更多前置条件

一句话总结：

**BOM 管物料，程序单管工序准备，排产准入统一看 readiness。**

