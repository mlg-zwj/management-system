# ProcureCrab 字段级映射表与新增表 SQL 草案

**日期**：2026-05-07

## 1. 文档目的

本文是 `procurecrab` 迁移方案的落地补充，主要提供两部分内容：

1. `procurecrab` 字段级映射到 `management-system` 的推荐口径
2. `management-system` 为承接 `procurecrab` 缺口能力建议新增的表结构 SQL 草案

本文默认前提：

- `procurecrab` 业务语义优先于主系统当前字段语义
- 主系统现有采购链骨架继续保留
- 已有表尽量复用，不重复建模
- 新增表优先承接“跟单、异常、执行态增强”这类当前缺失能力

## 2. 字段级映射表

字段映射时应遵循一个判断标准：

- 如果主系统已有字段能够准确承接 `procurecrab` 业务语义，则直接映射
- 如果主系统已有字段名相近但业务语义不足，则应补字段或补规则，不应为了迁移方便而弱化 `procurecrab` 语义

## 2.1 采购主单字段映射

### ProcureCrab -> management-system

| ProcureCrab 字段 | 含义 | 主系统字段 | 说明 |
| --- | --- | --- | --- |
| `pc_order_requisitions.no` | 采购单号 | `purchase_request.request_no` | 主业务号，建议保持唯一 |
| `pc_order_requisitions.order_code` | 模号/项目号 | `purchase_request.title` / `purchase_request.source_file_name` / 相关模具字段 | 视具体来源选择承载位 |
| `pc_order_requisitions.category` | 采购类别 | `purchase_request.request_type` / `purchase_request.source_type` | 钢料/五金/辅材建议统一字典 |
| `pc_order_requisitions.status` | 主单状态 | `purchase_request.status` | 需统一状态字典 |
| `pc_order_requisitions.shipping_address` | 收货地址 | `purchase_request` 或后续订单收货字段 | 若主表缺字段则补表 |
| `pc_order_requisitions.contact` | 联系人 | `purchase_request` 或订单收货字段 | 同上 |
| `pc_order_requisitions.phone` | 联系电话 | `purchase_request` 或订单收货字段 | 同上 |
| `pc_order_requisitions.purchase_reason*` | 请购原因 | `purchase_request.change_reason_*` / `remark` | 变更场景可直接复用 |
| `pc_order_requisitions.approval_*` | 审批信息 | 审批中心关联字段 | 按主系统审批口径承接 |
| `pc_order_requisitions.tech_requirements` | 技术要求 | `purchase_request_detail.remark` / 扩展字段 | 首版可先非结构化 |

### 对应主系统现状

- [purchase_request_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py)
- [purchase_request_vo.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_vo.py)

## 2.2 采购明细字段映射

### 钢料明细 / 五金明细 -> `purchase_request_detail`

| ProcureCrab 字段 | 含义 | 主系统字段 | 说明 |
| --- | --- | --- | --- |
| `no` | 所属采购单号 | `request_no` | 关联主单 |
| `item_code_full` | 物料/图号编码 | `material_no` | 优先承载主物料编码 |
| `item_name` | 物料名称 | `material_name` | 直接映射 |
| `spec_raw` | 规格 | `specification` | 直接映射或清洗后映射 |
| `material_mark` | 材质牌号 | `material_mark` | 已有字段 |
| `material_type` | 材料类型 | `material_type` | 已有字段 |
| `brand` | 品牌 | `brand` | 已有字段 |
| `post_treatment` | 后处理 | `post_treatment` | 已有字段 |
| `weight` | 重量 | `weight` | 钢料重点字段 |
| `qty` | 数量 | `quantity` | 直接映射 |
| `unit` | 单位 | `unit` | 直接映射 |
| `group_uid` | 分组编号 | `group_uid` / `purchase_request_split_group.group_no` | 建议以分组表承接 |
| `group_name` | 分组名称 | `group_name` / 分组快照字段 | 建议同步保存快照 |
| `supplier_code` | 当前供应商 | `supplier_id` / `supplier_name` | 建议转为主数据 ID + 名称 |
| `status` | 明细状态 | `status` | 统一状态字典 |
| `eta_date` | 预计到货 | `latest_expected_date` / 分组交期字段 | 分组层优先承载 |
| `remark` | 备注 | `remark` | 直接映射 |

### 对应主系统现状

- [purchase_request_detail_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py)
- [purchase_request_detail_vo.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_detail_vo.py)

## 2.3 拆单与分组字段映射

### ProcureCrab -> `purchase_request_split_group`

| ProcureCrab 字段/概念 | 含义 | 主系统字段 | 说明 |
| --- | --- | --- | --- |
| `group_uid` | 分组 ID | `group_no` | 建议作为业务唯一号 |
| `group_name` | 分组名称 | `group_name` / 快照字段 | 作为展示名称 |
| `delivery_date` | 交期 | `delivery_date` | 已有基础 |
| `delivery_region` | 区域 | `delivery_region` | 已有基础 |
| `supplier_id` | 供应商 ID | `supplier_id` | 已有基础 |
| `supplier_name` | 供应商名称 | `supplier_name` | 已有基础 |
| `pricing_mode` | 定价模式 | `pricing_mode` | 已有基础 |
| `suggested_price` | 建议价 | `suggested_price` | 已有基础 |
| `final_confirmed_price` | 最终确认价 | `final_confirmed_price` | 已有基础 |
| `group_status` | 分组状态 | `group_status` | 需统一状态字典 |
| `decision_confirmed_by` | 决策人 | `decision_confirmed_by` | 已有基础 |
| `decision_confirmed_at` | 决策时间 | `decision_confirmed_at` | 已有基础 |
| `order_id` | 关联订单 | `order_id` | 已有基础 |
| `order_no` | 关联订单号 | `order_no` | 已有基础 |

### 对应主系统现状

- [purchase_request_split_group_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py)
- [purchase_request_split_group_dao.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py)

## 2.4 候选供应商字段映射

### ProcureCrab -> `purchase_request_supplier_candidate`

| ProcureCrab 字段/概念 | 含义 | 主系统字段 | 说明 |
| --- | --- | --- | --- |
| `supplier_code` | 供应商编码 | `partner_id` / `partner_name` | 以主数据 ID 为主 |
| `match_score` | 匹配分 | `match_score` | 已有字段 |
| `price_score` | 价格分 | `price_score` | 已有字段 |
| `delivery_score` | 交付分 | `delivery_score` | 已有字段 |
| `quality_score` | 质量分 | `quality_score` | 已有字段 |
| `cooperation_score` | 合作分 | `cooperation_score` | 已有字段 |
| `manual_adjust_score` | 人工调整分 | `manual_adjust_score` | 已有字段 |
| `rank_score` | 排序分 | `rank_score` | 已有字段 |
| `total_score` | 总分 | `total_score` | 已有字段 |
| `match_reason` | 命中原因 | `match_reason` | 已有字段 |
| `source_type` | 来源类型 | `source_type` | 已有字段 |
| `rank_no` | 排名 | `rank_no` | 已有字段 |
| `is_final` | 是否最终供应商 | `is_final` | 已有字段 |
| `rule_version` | 规则版本 | `rule_version` | 已有字段 |

### 对应主系统现状

- [purchase_request_supplier_candidate_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py)

## 2.5 发货与到货字段映射

### ProcureCrab -> 主系统发货体系

| ProcureCrab 概念 | 主系统字段 | 说明 |
| --- | --- | --- |
| 发货主单 | `purchase_supplier_delivery.delivery_no` | 直接承接 |
| 发货关联订单 | `purchase_supplier_delivery.purchase_order_id` / `purchase_order_no` | 直接承接 |
| 供应商 | `partner_id` / `partner_name` | 直接承接 |
| 发货数量 | `delivery_qty` | 直接承接 |
| 到货确认数量 | `arrival_confirmed_qty` | 直接承接 |
| 到货异常数量 | `arrival_exception_qty` | 直接承接 |
| 实收数量 | `received_qty` | 直接承接 |
| 退回数量 | `return_qty` | 直接承接 |
| 物流单号 | `logistics_no` | 直接承接 |
| 发货时间 | `delivery_time` | 直接承接 |
| 预计到货 | `expected_arrival_time` | 直接承接 |
| 发货状态 | `status` / `arrival_status` | 直接承接 |

### 对应主系统现状

- [purchase_supplier_delivery_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py)
- [purchase_supplier_arrival_confirm_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_arrival_confirm_do.py)

## 2.6 设计变更字段映射

### ProcureCrab -> 主系统设计变更

| ProcureCrab 概念 | 主系统字段 | 说明 |
| --- | --- | --- |
| 变更单号 | `design_change.change_no` | 已有 |
| 变更名称 | `change_name` | 已有 |
| 项目/模具/零件上下文 | `project_no` / `mold_no` / `part_no` | 已有 |
| 变更类型 | `change_type` | 已有 |
| 来源 | `change_source` | 已有 |
| 紧急程度 | `urgency` | 已有 |
| 原因 | `reason` | 已有 |
| 变更内容 | `change_content` | 已有 |
| 影响分析 | `impact_analysis` | 已有 |
| 状态 | `status` | 已有 |
| 申请/评审/确认信息 | `applicant_*` / `review_*` / `confirm_*` | 已有 |

### 对应主系统现状

- [design_change_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/design_change_do.py)
- [design_change_item_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/design_change_item_do.py)

## 3. 建议新增表 SQL 草案

## 3.1 设计原则

新增表优先承接 `procurecrab` 当前最缺的能力：

- 跟单任务
- 跟单记录
- 执行异常

这些对象不建议塞进订单表或发货表里，应该独立承载。

## 3.2 新增表一：采购跟单任务表

```sql
CREATE TABLE IF NOT EXISTS purchase_follow_up_task (
    id BIGSERIAL PRIMARY KEY,
    task_no VARCHAR(50) NOT NULL UNIQUE,
    request_id BIGINT NOT NULL,
    request_no VARCHAR(50),
    group_id BIGINT NOT NULL,
    group_no VARCHAR(50),
    order_id BIGINT,
    order_no VARCHAR(50),
    partner_id BIGINT,
    partner_name VARCHAR(200),
    task_type VARCHAR(50) NOT NULL DEFAULT 'normal',
    task_status VARCHAR(30) NOT NULL DEFAULT 'pending',
    follow_up_level SMALLINT NOT NULL DEFAULT 1,
    follow_up_reason VARCHAR(500),
    next_follow_up_time TIMESTAMP,
    last_follow_up_time TIMESTAMP,
    timeout_flag SMALLINT NOT NULL DEFAULT 0,
    timeout_at TIMESTAMP,
    owner_id BIGINT,
    owner_name VARCHAR(50),
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_by BIGINT,
    updated_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_task_request_id ON purchase_follow_up_task (request_id);
CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_task_group_id ON purchase_follow_up_task (group_id);
CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_task_order_id ON purchase_follow_up_task (order_id);
CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_task_status ON purchase_follow_up_task (task_status);

COMMENT ON TABLE purchase_follow_up_task IS '采购跟单任务表';
COMMENT ON COLUMN purchase_follow_up_task.task_no IS '跟单任务号';
COMMENT ON COLUMN purchase_follow_up_task.request_id IS '采购申请ID';
COMMENT ON COLUMN purchase_follow_up_task.request_no IS '采购申请号';
COMMENT ON COLUMN purchase_follow_up_task.group_id IS '采购分组ID';
COMMENT ON COLUMN purchase_follow_up_task.group_no IS '采购分组号';
COMMENT ON COLUMN purchase_follow_up_task.order_id IS '采购订单ID';
COMMENT ON COLUMN purchase_follow_up_task.order_no IS '采购订单号';
COMMENT ON COLUMN purchase_follow_up_task.partner_id IS '供应商ID';
COMMENT ON COLUMN purchase_follow_up_task.partner_name IS '供应商名称';
COMMENT ON COLUMN purchase_follow_up_task.task_type IS '任务类型：normal/urgent/exception';
COMMENT ON COLUMN purchase_follow_up_task.task_status IS '任务状态：pending/processing/done/timeout/cancelled';
COMMENT ON COLUMN purchase_follow_up_task.follow_up_level IS '跟单等级';
COMMENT ON COLUMN purchase_follow_up_task.follow_up_reason IS '跟单原因';
COMMENT ON COLUMN purchase_follow_up_task.next_follow_up_time IS '下次跟单时间';
COMMENT ON COLUMN purchase_follow_up_task.last_follow_up_time IS '最近跟单时间';
COMMENT ON COLUMN purchase_follow_up_task.timeout_flag IS '超时标记';
COMMENT ON COLUMN purchase_follow_up_task.timeout_at IS '超时时间';
COMMENT ON COLUMN purchase_follow_up_task.owner_id IS '负责人ID';
COMMENT ON COLUMN purchase_follow_up_task.owner_name IS '负责人姓名';
COMMENT ON COLUMN purchase_follow_up_task.remark IS '备注';
```

## 3.3 新增表二：采购跟单记录表

```sql
CREATE TABLE IF NOT EXISTS purchase_follow_up_record (
    id BIGSERIAL PRIMARY KEY,
    task_id BIGINT NOT NULL,
    request_id BIGINT NOT NULL,
    request_no VARCHAR(50),
    group_id BIGINT NOT NULL,
    group_no VARCHAR(50),
    order_id BIGINT,
    order_no VARCHAR(50),
    partner_id BIGINT,
    partner_name VARCHAR(200),
    record_type VARCHAR(50) NOT NULL DEFAULT 'progress',
    progress_percent NUMERIC(5,2),
    progress_text TEXT,
    exception_flag SMALLINT NOT NULL DEFAULT 0,
    exception_type VARCHAR(50),
    feedback_by BIGINT,
    feedback_name VARCHAR(50),
    feedback_time TIMESTAMP,
    attachment_json TEXT,
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_by BIGINT,
    updated_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_record_task_id ON purchase_follow_up_record (task_id);
CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_record_request_id ON purchase_follow_up_record (request_id);
CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_record_group_id ON purchase_follow_up_record (group_id);
CREATE INDEX IF NOT EXISTS idx_purchase_follow_up_record_order_id ON purchase_follow_up_record (order_id);

COMMENT ON TABLE purchase_follow_up_record IS '采购跟单记录表';
COMMENT ON COLUMN purchase_follow_up_record.task_id IS '跟单任务ID';
COMMENT ON COLUMN purchase_follow_up_record.request_id IS '采购申请ID';
COMMENT ON COLUMN purchase_follow_up_record.request_no IS '采购申请号';
COMMENT ON COLUMN purchase_follow_up_record.group_id IS '采购分组ID';
COMMENT ON COLUMN purchase_follow_up_record.group_no IS '采购分组号';
COMMENT ON COLUMN purchase_follow_up_record.order_id IS '采购订单ID';
COMMENT ON COLUMN purchase_follow_up_record.order_no IS '采购订单号';
COMMENT ON COLUMN purchase_follow_up_record.partner_id IS '供应商ID';
COMMENT ON COLUMN purchase_follow_up_record.partner_name IS '供应商名称';
COMMENT ON COLUMN purchase_follow_up_record.record_type IS '记录类型：progress/notice/confirm/exception';
COMMENT ON COLUMN purchase_follow_up_record.progress_percent IS '进度百分比';
COMMENT ON COLUMN purchase_follow_up_record.progress_text IS '进度描述';
COMMENT ON COLUMN purchase_follow_up_record.exception_flag IS '异常标记';
COMMENT ON COLUMN purchase_follow_up_record.exception_type IS '异常类型';
COMMENT ON COLUMN purchase_follow_up_record.feedback_by IS '反馈人ID';
COMMENT ON COLUMN purchase_follow_up_record.feedback_name IS '反馈人姓名';
COMMENT ON COLUMN purchase_follow_up_record.feedback_time IS '反馈时间';
COMMENT ON COLUMN purchase_follow_up_record.attachment_json IS '附件JSON';
COMMENT ON COLUMN purchase_follow_up_record.remark IS '备注';
```

## 3.4 新增表三：采购执行异常表

```sql
CREATE TABLE IF NOT EXISTS purchase_execution_exception (
    id BIGSERIAL PRIMARY KEY,
    exception_no VARCHAR(50) NOT NULL UNIQUE,
    request_id BIGINT NOT NULL,
    request_no VARCHAR(50),
    group_id BIGINT,
    group_no VARCHAR(50),
    order_id BIGINT,
    order_no VARCHAR(50),
    delivery_id BIGINT,
    delivery_no VARCHAR(50),
    partner_id BIGINT,
    partner_name VARCHAR(200),
    exception_type VARCHAR(50) NOT NULL,
    exception_status VARCHAR(30) NOT NULL DEFAULT 'open',
    source_type VARCHAR(50),
    source_id BIGINT,
    exception_qty NUMERIC(10,3) DEFAULT 0,
    exception_description TEXT,
    process_remark VARCHAR(500),
    owner_id BIGINT,
    owner_name VARCHAR(50),
    resolved_at TIMESTAMP,
    created_by BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_by BIGINT,
    updated_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_purchase_execution_exception_request_id ON purchase_execution_exception (request_id);
CREATE INDEX IF NOT EXISTS idx_purchase_execution_exception_group_id ON purchase_execution_exception (group_id);
CREATE INDEX IF NOT EXISTS idx_purchase_execution_exception_order_id ON purchase_execution_exception (order_id);
CREATE INDEX IF NOT EXISTS idx_purchase_execution_exception_delivery_id ON purchase_execution_exception (delivery_id);
CREATE INDEX IF NOT EXISTS idx_purchase_execution_exception_status ON purchase_execution_exception (exception_status);

COMMENT ON TABLE purchase_execution_exception IS '采购执行异常表';
COMMENT ON COLUMN purchase_execution_exception.exception_no IS '异常单号';
COMMENT ON COLUMN purchase_execution_exception.request_id IS '采购申请ID';
COMMENT ON COLUMN purchase_execution_exception.request_no IS '采购申请号';
COMMENT ON COLUMN purchase_execution_exception.group_id IS '采购分组ID';
COMMENT ON COLUMN purchase_execution_exception.group_no IS '采购分组号';
COMMENT ON COLUMN purchase_execution_exception.order_id IS '采购订单ID';
COMMENT ON COLUMN purchase_execution_exception.order_no IS '采购订单号';
COMMENT ON COLUMN purchase_execution_exception.delivery_id IS '发货单ID';
COMMENT ON COLUMN purchase_execution_exception.delivery_no IS '发货单号';
COMMENT ON COLUMN purchase_execution_exception.partner_id IS '供应商ID';
COMMENT ON COLUMN purchase_execution_exception.partner_name IS '供应商名称';
COMMENT ON COLUMN purchase_execution_exception.exception_type IS '异常类型：no_supplier/reject/delay/partial_arrival/arrival_mismatch/inbound_mismatch/change_reopen';
COMMENT ON COLUMN purchase_execution_exception.exception_status IS '异常状态：open/processing/closed';
COMMENT ON COLUMN purchase_execution_exception.source_type IS '来源类型';
COMMENT ON COLUMN purchase_execution_exception.source_id IS '来源ID';
COMMENT ON COLUMN purchase_execution_exception.exception_qty IS '异常数量';
COMMENT ON COLUMN purchase_execution_exception.exception_description IS '异常描述';
COMMENT ON COLUMN purchase_execution_exception.process_remark IS '处理说明';
COMMENT ON COLUMN purchase_execution_exception.owner_id IS '处理人ID';
COMMENT ON COLUMN purchase_execution_exception.owner_name IS '处理人姓名';
COMMENT ON COLUMN purchase_execution_exception.resolved_at IS '关闭时间';
```

## 3.5 可选补字段草案

如果后续需要更强的分组承接能力，建议对已有表做补字段，而不是再建新表。

### `purchase_request_split_group`

```sql
ALTER TABLE purchase_request_split_group
    ADD COLUMN IF NOT EXISTS group_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS follow_up_status VARCHAR(30) DEFAULT 'pending',
    ADD COLUMN IF NOT EXISTS exception_status VARCHAR(30) DEFAULT 'normal',
    ADD COLUMN IF NOT EXISTS delivery_region VARCHAR(100),
    ADD COLUMN IF NOT EXISTS pricing_remark VARCHAR(500);
```

### `purchase_request_detail`

```sql
ALTER TABLE purchase_request_detail
    ADD COLUMN IF NOT EXISTS group_no VARCHAR(50),
    ADD COLUMN IF NOT EXISTS group_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS supplier_code VARCHAR(100),
    ADD COLUMN IF NOT EXISTS eta_date TIMESTAMP,
    ADD COLUMN IF NOT EXISTS source_file_name VARCHAR(255);
```

### `purchase_order_detail`

```sql
ALTER TABLE purchase_order_detail
    ADD COLUMN IF NOT EXISTS group_no VARCHAR(50),
    ADD COLUMN IF NOT EXISTS follow_up_status VARCHAR(30),
    ADD COLUMN IF NOT EXISTS exception_status VARCHAR(30);
```

## 4. 推荐落地顺序

建议按下面顺序落地：

1. 先统一字段映射口径
2. 再补 `purchase_follow_up_task`
3. 再补 `purchase_follow_up_record`
4. 再补 `purchase_execution_exception`
5. 最后按需要补现有表字段

原因很简单：

- 先有承接对象，再谈状态推进
- 先把执行态独立出来，再回填主单和订单
- 这样迁移后不会把异常和跟单继续散落到订单表里

## 5. 一句话结论

这份草案的核心建议是：

**主系统复用现有采购申请、分组、订单、发货、到货、入库表，另新增“跟单任务、跟单记录、执行异常”三张表作为 ProcureCrab 执行深度能力的承接层。**
