# ProcureCrab 拆单分组数据库迁移方案

## 1. 背景

第7版采购主流程要求按以下顺序推进：

1. 审批确认
2. 拆单分组
3. 供应商决策
4. 下单及后续履约

当前 `management-system` 的拆单工作台仍带有旧口径：拆单前要求明细已有 `supplier_id`，导致审批确认后的采购明细如果尚未定商，就不会进入拆单分组。

ProcureCrab 的实际口径相反：先按关键字和业务能力生成执行分组，形成稳定的 `group_uid/group_name`，再在分组层生成候选供应商、价格判断和最终定商。因此，本方案只迁移 ProcureCrab 的数据库语义和关键字段，不整套搬迁 `pc_*` 业务表。

## 2. 迁移目标

本次数据库迁移目标：

- 支持审批后的明细在没有供应商时进入拆单分组。
- 支持按关键字规则生成执行分组。
- 支持分组级候选供应商池。
- 支持后续供应商决策在分组层落地。
- 避免把 ProcureCrab 的主单、钢料明细、五金明细表整表搬入 `management-system`。

非目标：

- 不在本阶段实现完整询价报价闭环。
- 不在本阶段替换现有采购申请主表和明细表。
- 不在本阶段清理旧供应商候选逻辑。

补充说明：

- 钢料和五金共用拆单分组主对象与主流程节点。
- 但钢料定价、五金比价、五金缺价询价属于两套不同策略，数据结构应允许按 `biz_type` 扩展。

## 3. ProcureCrab 表语义映射

| ProcureCrab 表 | 作用 | management-system 承接方式 |
| --- | --- | --- |
| `pc_order_requisitions` | 采购主单 | 不迁移，继续使用 `purchase_request` |
| `pc_gangliao_items` | 钢料明细，保存 `group_uid/group_name/supplier_code/status` | 不迁移，字段语义映射到 `purchase_request_detail` 和拆单明细快照 |
| `pc_wujin_items` | 五金明细，保存 `group_uid/group_name/sub_group_uid/supplier_code/status` | 不迁移，字段语义映射到 `purchase_request_detail` 和拆单明细快照 |
| `pc_keyword_rules` | 关键字拆单规则和候选供应商规则 | 复用并补强 `purchase_request_supplier_match_rule` |
| `pc_suppliers` | 供应商主数据和能力评分 | 复用现有供应商主数据，新增能力扩展表或补字段 |
| `pc_supplier_candidates` | 分组级候选供应商池 | 新增 `purchase_request_group_supplier_candidate` |
| `pc_price_records` | 价格库和询价报价记录 | 二期新增或对接价格库表 |

## 4. 必须改造的现有表

### 4.1 `purchase_request_supplier_match_rule`

该表承接 `pc_keyword_rules`。当前已有 ProcureCrab 导入脚本 `scripts/import_procurecrab_supplier_rules.py`，已经导入部分字段：

- `keyword_text`
- `is_exact`
- `start_date`
- `end_date`
- `force_split`
- `legacy_category_name`
- `source_system`
- `source_rule_id`

建议补齐或统一以下字段：

```sql
ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS category_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_scope VARCHAR(50),
    ADD COLUMN IF NOT EXISTS group_prefix VARCHAR(50);

UPDATE public.purchase_request_supplier_match_rule
SET category_name = legacy_category_name
WHERE category_name IS NULL
  AND legacy_category_name IS NOT NULL;
```

字段说明：

| 字段 | 说明 |
| --- | --- |
| `category_name` | 正式分类名，例如 `模架`、`零件`、`腾弘达/万源` |
| `keyword_text` | 匹配关键字，支持逗号、顿号分隔 |
| `biz_type` 或现有品类字段 | 业务类型，例如 `steel_plate`、`hardware_standard` |
| `partner_id` / `partner_name` | 规则关联的候选供应商 |
| `priority` | 匹配优先级 |
| `is_exact` | 是否精确匹配 |
| `force_split` | 是否强制独立拆组 |
| `match_scope` | 匹配范围，例如 `item_code`、`item_name`、`specification`、`material_mark` |
| `group_prefix` | 分组前缀，例如 `钢料`、`五金`、`辅材` |

兼容策略：

- 短期继续读取 `legacy_category_name`，但写入新逻辑时优先使用 `category_name`。
- `category_name` 为空时回退到 `legacy_category_name`。
- `group_prefix` 为空时由 `biz_type` 推导。

### 4.2 `purchase_request_split_group`

该表承接 ProcureCrab 的执行分组。当前旧逻辑把 `supplier_id` 和 `mold_id` 作为必填字段，不符合第7版流程。

建议调整：

```sql
ALTER TABLE public.purchase_request_split_group
    ALTER COLUMN supplier_id DROP NOT NULL,
    ALTER COLUMN mold_id DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS group_uid VARCHAR(100),
    ADD COLUMN IF NOT EXISTS biz_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS category_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_rule_ids JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS split_status VARCHAR(50) DEFAULT 'grouped';

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_split_group_uid
    ON public.purchase_request_split_group (group_uid)
    WHERE group_uid IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_request_biz
    ON public.purchase_request_split_group (request_id, biz_type);
```

字段说明：

| 字段 | 说明 |
| --- | --- |
| `group_uid` | 稳定执行分组编号，类似 `GL-0002-7dfe33`、`WJ-0001-12ab34` |
| `group_name` | 分组名，例如 `钢料-模架`、`五金-琛达` |
| `biz_type` | 业务类型 |
| `category_name` | 规则分类名 |
| `match_rule_ids` | 命中的规则 ID 列表 |
| `split_status` | 分组状态，例如 `grouped`、`pending_supplier_decision`、`decided` |
| `supplier_id` | 供应商决策后再写入，允许为空 |
| `mold_id` | 明细只有 `mold_no` 时允许为空 |

### 4.3 `purchase_request_split_group_detail`

该表承接组内明细关系。建议增加拆单匹配快照，避免后续采购明细变化影响已确认分组。

```sql
ALTER TABLE public.purchase_request_split_group_detail
    ADD COLUMN IF NOT EXISTS material_no VARCHAR(100),
    ADD COLUMN IF NOT EXISTS material_name VARCHAR(255),
    ADD COLUMN IF NOT EXISTS specification VARCHAR(500),
    ADD COLUMN IF NOT EXISTS material_mark VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_keyword VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_rule_id BIGINT,
    ADD COLUMN IF NOT EXISTS match_reason TEXT,
    ALTER COLUMN supplier_id DROP NOT NULL;

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_detail_group
    ON public.purchase_request_split_group_detail (group_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_detail_request_detail
    ON public.purchase_request_split_group_detail (request_detail_id);
```

如果当前 `supplier_id` 字段不存在，则跳过 `ALTER COLUMN supplier_id DROP NOT NULL`，以后续实际表结构为准。

## 5. 建议新增表

### 5.1 `purchase_request_group_supplier_candidate`

该表承接 ProcureCrab 的 `pc_supplier_candidates`，但使用 `management-system` 的 `request_id`、`split_group_id`、`partner_id`。

```sql
CREATE TABLE IF NOT EXISTS public.purchase_request_group_supplier_candidate (
    id BIGSERIAL PRIMARY KEY,
    request_id BIGINT NOT NULL,
    split_group_id BIGINT NOT NULL,
    group_uid VARCHAR(100),
    biz_type VARCHAR(50),
    category_name VARCHAR(200),
    partner_id BIGINT NOT NULL,
    partner_name VARCHAR(255),
    rank_no INTEGER DEFAULT 0,
    match_score NUMERIC(12, 4) DEFAULT 0,
    price_score NUMERIC(12, 4) DEFAULT 0,
    delivery_score NUMERIC(12, 4) DEFAULT 0,
    quality_score NUMERIC(12, 4) DEFAULT 0,
    cooperation_score NUMERIC(12, 4) DEFAULT 0,
    total_score NUMERIC(12, 4) DEFAULT 0,
    price NUMERIC(18, 4),
    status VARCHAR(50) DEFAULT 'pending',
    source_type VARCHAR(50),
    match_rule_id BIGINT,
    match_reason TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_by BIGINT,
    updated_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_group_supplier_candidate_group_partner
    ON public.purchase_request_group_supplier_candidate (split_group_id, partner_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_group_supplier_candidate_request
    ON public.purchase_request_group_supplier_candidate (request_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_group_supplier_candidate_group_uid
    ON public.purchase_request_group_supplier_candidate (group_uid);
```

状态建议：

| 状态 | 说明 |
| --- | --- |
| `pending` | 候选待确认 |
| `selected` | 已选为最终供应商 |
| `rejected` | 供应商拒绝或人工排除 |
| `timeout` | 超时未响应 |
| `disabled` | 规则或供应商不可用 |

为什么不直接复用 `purchase_request_supplier_candidate`：

- 现有表以 `request_detail_id` 为中心。
- 第7版流程要求以执行分组为中心。
- ProcureCrab 的候选池也是按 `group_uid` 生成和排序。
- 继续把组级候选塞进明细候选表，会导致同一组多个明细重复生成候选，后续定商和拒单回退都难维护。

### 5.2 `purchase_supplier_capability`

如果现有供应商主表无法承接能力字段，则新增该表。它承接 `pc_suppliers` 中和决策排序相关的字段。

```sql
CREATE TABLE IF NOT EXISTS public.purchase_supplier_capability (
    id BIGSERIAL PRIMARY KEY,
    partner_id BIGINT NOT NULL,
    biz_type VARCHAR(50) NOT NULL,
    specialties TEXT,
    region VARCHAR(100),
    delivery_modes TEXT,
    work_calendar VARCHAR(50),
    lead_time_level VARCHAR(100),
    priority INTEGER DEFAULT 0,
    on_time_rate NUMERIC(8, 4),
    fill_rate NUMERIC(8, 4),
    quality_score NUMERIC(8, 4),
    price_index NUMERIC(8, 4),
    exception_count INTEGER DEFAULT 0,
    equipment_list TEXT,
    status VARCHAR(50) DEFAULT 'active',
    source_system VARCHAR(50),
    source_supplier_code VARCHAR(100),
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_supplier_capability_partner_biz
    ON public.purchase_supplier_capability (partner_id, biz_type);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_capability_biz_status
    ON public.purchase_supplier_capability (biz_type, status);
```

如果现有供应商主数据已经包含以上字段，则不新增该表，只做字段补齐和导入映射。

## 6. 二期可选表

### 6.1 `purchase_supplier_price_record`

用于承接 ProcureCrab 的 `pc_price_records`。有价格时可跳过询价，但仍需按品类定商规则完成供应商确认；无价格时进入询价或价格维护。

```sql
CREATE TABLE IF NOT EXISTS public.purchase_supplier_price_record (
    id BIGSERIAL PRIMARY KEY,
    biz_type VARCHAR(50) NOT NULL,
    material_no VARCHAR(100),
    material_name VARCHAR(255),
    specification VARCHAR(500),
    partner_id BIGINT,
    partner_name VARCHAR(255),
    price_final NUMERIC(18, 4),
    price_list VARCHAR(255),
    effective_date DATE,
    expiry_date DATE,
    status VARCHAR(50) DEFAULT 'active',
    source_type VARCHAR(50),
    remark TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_price_record_material
    ON public.purchase_supplier_price_record (biz_type, material_no, status);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_price_record_partner
    ON public.purchase_supplier_price_record (partner_id);
```

### 6.2 询价报价表

如果后续要承接 ProcureCrab 五金询价流程，可新增：

- `purchase_inquiry`
- `purchase_inquiry_detail`
- `purchase_inquiry_quote`

本阶段不展开。

### 6.3 钢料与五金价格策略口径

虽然价格库都可承接到统一采购域，但建议业务语义保持分流：

- 钢料价格表：以材质、规格和重量单价为核心，可保留供应商编码和供应商名称作为价格来源信息，但不作为当前钢料自动定商的主依据。
- 五金价格表：以零件名称、规格、品牌、单位、供应商和审批状态为核心。

拆单和定价时应按以下口径执行：

- 钢料：先按关键字拆分，再按规则候选供应商、区域、优先级和质量生成供应商顺位，最后按重量价格计算明细金额和分组金额。
- 钢料重量价格只负责定价，不负责默认供应商排序；不得因为某条钢料价格记录供应商编码为空或价格最低，绕过拆单规则候选供应商池。
- 五金：先按关键字拆分，再对每个零件独立比价，优先选择最低价供应商。
- 五金分组结果应建立在零件级比价结果之上，而不是先整组定一个统一价格。

### 6.4 五金缺价后的询价闭环口径

五金如果存在没有价格的零件，建议按以下顺序推进：

1. 先按关键字拆分出候选零件集合。
2. 识别缺少有效价格的五金零件。
3. 对该零件向所有符合条件的供应商发起询价。
4. 收集报价后，将报价结果写入五金价格表。
5. 报价写入后的价格记录进入审核流程。
6. 审核通过后，再对未定商、未下单的五金待决策集合重新执行一次五金拆单分组逻辑。
7. 重跑时重新进行零件级比价，并以最新有效价格为准形成分组和定商建议。

这里要特别避免两种错误实现：

- 询价回来后只改价格表，不重跑五金拆单分组。
- 已进入供应商确认、下单或接单的分组，因为价格变化被整体重算。

更合理的做法是把“询价审核通过”视为五金价格决策输入变化，只触发未冻结部分的五金分组重算。已定商、已下单、已接单的物料保持冻结。

### 6.5 供应商拒单后的转单口径

供应商拒单不是五金缺价重跑。拒单发生时，价格输入通常已经完成，问题是已选供应商无法继续履约。

建议按以下顺序处理：

1. 将拒单涉及的物料标记为待转单，进入剩余待决策池。
2. 保留原执行分组历史，记录拒单供应商、拒单物料、拒单原因和处理结果。
3. 已被其它供应商确认、已下单、已接单的同模具物料保持冻结。
4. 如果原候选池中存在可用备选供应商，优先按备选顺序转单。
5. 如果没有可用备选供应商，再对拒单剩余物料局部重新比价、询价或生成补充分组。

拒单后的默认动作是局部转单，不是整模重分，也不是整组重分。只有拒单剩余物料无法直接转给备选供应商时，才进入局部重算。

## 7. 数据迁移策略

### 7.1 规则迁移

已有脚本：

```text
ruoyi-fastapi-backend/scripts/import_procurecrab_supplier_rules.py
```

建议调整为：

- `pc_keyword_rules.category_name` 写入 `category_name`，同时兼容写入 `legacy_category_name`。
- `pc_keyword_rules.keywords` 写入 `keyword_text`。
- `pc_keyword_rules.biz_type='GANGLIAO'` 映射为 `steel_plate`。
- `pc_keyword_rules.biz_type='WUJIN'` 映射为 `hardware_standard`。
- `pc_keyword_rules.force_split` 写入 `force_split`。
- `pc_keyword_rules.priority` 写入 `priority`。
- `pc_keyword_rules.is_exact` 写入 `is_exact`。

### 7.2 供应商能力迁移

从 `pc_suppliers` 映射：

| ProcureCrab 字段 | 目标字段 |
| --- | --- |
| `supplier_code` | `source_supplier_code` 或供应商编码映射字段 |
| `name` | 现有供应商名称 |
| `biz_type` | `purchase_supplier_capability.biz_type` |
| `specialties` | `specialties` |
| `region` / `area` | `region` |
| `delivery_modes` | `delivery_modes` |
| `lead_time_level` | `lead_time_level` |
| `priority` | `priority` |
| `on_time_rate` | `on_time_rate` |
| `fill_rate` | `fill_rate` |
| `quality_score` | `quality_score` |
| `price_index` | `price_index` |
| `equipment_list` | `equipment_list` |
| `status` | `status` |

关键前提：

- 必须先建立 `pc_suppliers.supplier_code -> management-system partner_id` 的映射。
- 找不到 `partner_id` 的供应商能力不应直接丢弃，应进入导入异常清单。

### 7.3 历史数据兼容

对已存在的 `purchase_request_split_group`：

- 如果已有 `group_uid`，不覆盖。
- 如果没有 `group_uid`，按 `request_id/group_no/id` 生成稳定值，例如 `MS-<request_id>-<id>`。
- 已有 `supplier_id` 的组保持供应商快照。
- 没有 `category_name` 的组，可以从 `group_name` 中去掉 `钢料-`、`五金-` 推导。

## 8. 服务层落地顺序

数据库改造后，服务层按以下顺序接入：

1. 拆单入口取消 `supplier_id` 前置条件。
2. 加入规则匹配器，读取 `purchase_request_supplier_match_rule`。
3. 按 `biz_type` 路由到钢料或五金拆单策略。
4. 钢料拆单确认后，先按 `category_name -> match_rule -> partner_id` 生成组级候选供应商，再按区域、优先级和质量排序写入 `purchase_request_group_supplier_candidate`。
5. 钢料命中有效重量价后，按重量和重量单价计算明细金额、分组金额，并写入 `purchase_request_split_group` 和 `purchase_request_split_group_detail`。价格来源中的供应商编码只做快照或扩展信息，不改变候选供应商顺位。
6. 五金拆单先生成零件级比价上下文，再汇总写入 `purchase_request_split_group` 和 `purchase_request_split_group_detail`。
7. 拆单完成后进入 `pending_supplier_decision`。
8. 供应商决策读取 `purchase_request_group_supplier_candidate`。
9. 候选生成器按 `category_name -> match_rule -> partner_id` 生成组级候选。
10. 能力排序器结合 `purchase_supplier_capability` 打分。
11. 最终定商写回 split group，并同步必要的明细供应商快照。
12. 二期接入五金缺价询价，报价回写五金价格表并进入审核。
13. 二期在五金价格审核通过后，只触发未定商、未下单集合的五金拆单重跑。
14. 二期接入供应商拒单转单，优先使用原候选池备选供应商，必要时再对剩余物料局部重算。

## 9. 最小可交付范围

第一阶段只做：

- `purchase_request_split_group` 支持无供应商分组。
- `purchase_request_supplier_match_rule` 作为拆单规则来源。
- `purchase_request_split_group_detail` 增加匹配快照。
- 新增 `purchase_request_group_supplier_candidate` 表。

暂不做：

- 价格库自动定商。
- 询价报价闭环。
- 供应商聊天和超时拒单。
- 历史订单完整回填。

如果后续进入二期，建议优先做：

- 五金缺价询价回写五金价格表。
- 价格审核通过后触发未定商、未下单集合的五金拆单重跑。
- 供应商拒单后的待转单池、备选供应商转单和局部重算。
- 钢料重量价和五金零件价的分策略决策服务。

## 10. 风险和约束

### 10.1 供应商字段不能再作为拆单前置条件

拆单阶段只能依赖审批状态、剩余数量、物料字段和关键字规则。供应商字段为空是正常状态。

### 10.2 `mold_id` 不能强制必填

当前数据中存在只有 `mold_no`、没有 `mold_id` 的审批明细。执行分组不能因 `mold_id` 为空被过滤。

### 10.3 分组键必须稳定

`group_uid` 后续会被供应商决策、下单、发货、收货引用。确认分组后不应随便重算。

五金缺价重跑只允许作用于尚未最终定商、尚未下单的待决策集合。供应商拒单后的处理也不重算已冻结分组，而是将拒单剩余物料转入待转单池，优先切换备选供应商，必要时生成补充分组。

### 10.4 不要把明细候选误当成组级候选

旧的 `purchase_request_supplier_candidate` 是明细级候选。ProcureCrab 的供应商决策是分组级候选。两者可以共存，但第7版主流程应优先使用组级候选。

### 10.5 规则命中失败要可见

未命中的明细应进入 `未匹配` 或 `待人工分组`，不能静默丢弃。

## 11. 验收标准

数据库层验收：

- 已审批、无供应商的采购明细可以形成 split group。
- split group 可以保存 `supplier_id IS NULL`。
- split group 可以保存 `mold_id IS NULL`。
- 每个 split group 有稳定 `group_uid`。
- 分组明细保存命中规则或未命中原因。
- 组级候选供应商可以按 `split_group_id` 查询。

流程层验收：

- 审批确认后，拆单工作台能看到待分组数据。
- 拆单确认后，主流程进入供应商决策。
- 供应商决策可以基于分组查看候选供应商。
- 未匹配物料不会消失，有明确人工处理入口。

## 12. 推荐执行顺序

1. 新增数据库迁移 SQL。
2. 更新 ORM/VO，允许 split group 无供应商、无 mold_id。
3. 编写拆单规则匹配单元测试。
4. 改造拆单工作台服务。
5. 新增组级候选供应商 DAO/Service。
6. 改造供应商决策页读取组级候选。
7. 补充规则导入脚本和数据校验脚本。
8. 再考虑价格库和询价报价二期。
