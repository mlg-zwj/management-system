# 供应商主数据与委外加工方合并执行方案

## 背景

当前系统存在两套供应商相关主数据：

- `/master/supplier`：后端使用 `partner` 表，服务采购、钢料、五金、供应商门户、入库、到货等流程。
- `/entrust/supplier`：后端使用 `entrust_suppliers` 表，服务委外加工方、询价、报价、委外工单、聊天、合同和加工方登录。

两套数据短期可以独立运行，但长期会造成供应商名称、联系人、电话、地址、账号绑定和启停状态重复维护。后续采购、委外、仓库要共享供应商信息时，也会因为 ID 体系不同产生转换成本。

本方案建议将 `partner` 作为唯一供应商/外协商主档，委外加工方专用信息迁移到扩展表，委外业务引用逐步从 `entrust_suppliers.id` 平滑迁移到 `partner.id`。

## 总体结论

建议合并主档，但不直接物理合并所有字段。

- `partner`：统一维护供应商、外协商、客户等往来单位主信息。
- `entrust_supplier_profile`：保存委外加工方专用资料。
- 委外能力、询价、工单、聊天、合同等业务表逐步增加 `partner_id`，最终以 `partner.id` 作为加工方身份。

核心原则：

- 不修改已有 `partner.id`，避免影响钢料、五金、采购和供应商门户。
- 不直接删除 `entrust_suppliers`，先建立映射、兼容读取，再逐步下线。
- 委外专用字段不塞进 `partner`，避免主数据表膨胀。

## 影响范围

### 钢料

钢料价格当前使用 `partner.id` 作为供应商 ID，并在价格表中保存 `supplier_id`、`supplier_code`、`supplier_name` 快照。

只要迁移过程中不改动已有 `partner.id`，钢料价格新增、编辑、查询、比价和审批基本不受影响。

### 五金

五金价格同样依赖 `partner` 供应商主档和价格表中的供应商快照字段。

迁移时需要保证五金供应商仍存在于 `partner`，并保持已有 ID 不变。

### 委外

委外影响最大。当前委外全链路使用 `entrust_suppliers.id`：

- 加工方管理
- 加工能力标签
- 询价邀请
- 加工方报价
- 委外工单
- 聊天会话
- 合同生成与发送
- 加工方登录识别

委外需要做兼容式迁移，不能直接替换字段或删除旧表。

## 目标数据结构

### partner

继续作为统一往来单位主表。

关键字段：

- `id`
- `partner_code`
- `partner_name`
- `partner_type`
- `category_name`
- `region_name`
- `province_code`
- `city_code`
- `district_code`
- `address`
- `contact_name`
- `contact_phone`
- `status`
- `remark`

建议 `partner_type` 口径：

- `1`：客户
- `2`：普通采购供应商
- `3`：外协/委外加工方

### entrust_supplier_profile

新增委外加工方扩展表。

建议字段：

```sql
CREATE TABLE IF NOT EXISTS entrust_supplier_profile (
    id bigserial PRIMARY KEY,
    partner_id bigint NOT NULL UNIQUE,
    legal_rep varchar(64),
    contact_email varchar(255),
    credit_code varchar(64),
    bank_name varchar(128),
    bank_account varchar(64),
    bank_account_name varchar(128),
    rating numeric(4, 2),
    base_price numeric(14, 2),
    contract_amount numeric(14, 2),
    contract_start date,
    contract_end date,
    signed_at date,
    user_id bigint,
    remark text,
    created_by bigint,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);
```

说明：

- `partner_id` 关联 `partner.id`。
- `user_id` 过渡期可保留，用于兼容现有加工方登录；后续建议统一使用 `sys_user.partner_id`。
- 委外合同、银行、信用、加工基准价等专用字段都放在本表。

### entrust_suppliers

过渡期保留旧表，并新增映射字段：

```sql
ALTER TABLE entrust_suppliers ADD COLUMN IF NOT EXISTS partner_id bigint;
```

迁移完成前，旧表用于兼容历史 `supplier_id`。

## 分阶段执行计划

### 阶段 1：确认统一主档规则

目标：确定后续只有 `partner` 是供应商和外协商主档。

执行内容：

1. `/master/supplier` 继续作为统一供应商维护入口。
2. `partner.partner_type = 3` 表示委外加工方。
3. 钢料、五金、采购继续使用现有 `partner.id`。
4. 委外页面暂不改前端交互，先保留现有 `/entrust/supplier`。

验收标准：

- 形成统一口径。
- 明确禁止新建第三套供应商主数据。

### 阶段 2：新增扩展表和映射字段

目标：为平滑迁移准备结构。

执行内容：

1. 新增 `entrust_supplier_profile`。
2. 给 `entrust_suppliers` 增加 `partner_id`。
3. 给 `partner.partner_type` 的外协商使用补充菜单和页面筛选能力。

验收标准：

- 结构变更可重复执行。
- 不影响现有委外、钢料、五金页面。

### 阶段 3：数据映射和回填

目标：每条委外加工方数据都有对应 `partner`。

映射规则：

1. 优先按 `entrust_suppliers.name = partner.partner_name` 匹配。
2. 如果匹配到已有 `partner`，写回 `entrust_suppliers.partner_id = partner.id`。
3. 如果没有匹配到，则新增 `partner`：
   - `partner_code` 自动生成，例如 `WX0001`
   - `partner_name = entrust_suppliers.name`
   - `partner_type = 3`
   - `category_name = entrust_suppliers.category`
   - `region_name` 可由省市区拼接
   - `address = entrust_suppliers.address`
   - `contact_name = entrust_suppliers.contact_name`
   - `contact_phone = entrust_suppliers.contact_phone`
   - `status` 映射为 `active` 或 `inactive`
4. 将委外专用字段写入 `entrust_supplier_profile`。

状态映射：

| entrust_suppliers.status | partner.status |
| --- | --- |
| active | active |
| disabled | inactive |
| 其他或空 | active |

验收标准：

- `entrust_suppliers.partner_id` 全部有值。
- `partner` 中不存在明显重复的加工方。
- `entrust_supplier_profile.partner_id` 与 `partner.id` 一一对应。

### 阶段 4：委外接口兼容读取

目标：委外接口开始使用统一主档，但前端返回结构保持兼容。

后端改造：

1. `/entrust/supplier/list` 从 `partner + entrust_supplier_profile` 组装数据。
2. 查询条件仍兼容 `name`、`category`、`status`。
3. 返回字段仍兼容旧字段：
   - `id`
   - `name`
   - `category`
   - `province`
   - `city`
   - `district`
   - `address`
   - `legal_rep`
   - `contact_name`
   - `contact_phone`
   - `contact_email`
   - `credit_code`
   - `status`
4. 旧 `id` 过渡期仍返回 `entrust_suppliers.id`，新增返回 `partner_id`。
5. 如果历史数据缺少 `partner_id`，回退读取 `entrust_suppliers`。

写入规则：

1. 新增加工方时写 `partner` 和 `entrust_supplier_profile`。
2. 同步写入或维护 `entrust_suppliers.partner_id`，保证旧业务表仍能运行。
3. 编辑加工方时同步更新 `partner` 的主档字段和扩展表字段。

验收标准：

- 委外加工方列表、新增、编辑、删除或停用正常。
- 前端委外页面无需大改即可运行。
- 新数据能够在 `/master/supplier` 中看到。

### 阶段 5：委外业务表增加 partner_id

目标：将委外业务引用逐步从旧 `supplier_id` 迁到 `partner_id`。

建议新增字段的表：

- `entrust_supplier_capabilities`
- `entrust_invitations`
- `entrust_outsource_orders`
- `entrust_chat_sessions`
- `entrust_contract_records`
- 其他包含 `supplier_id` 且引用加工方的委外表

执行步骤：

1. 每张表新增 `partner_id bigint`。
2. 根据 `entrust_suppliers.partner_id` 回填。
3. 增加必要索引。
4. 后端查询优先使用 `partner_id`。
5. 写入新数据时同时写旧 `supplier_id` 和新 `partner_id`。

示例回填逻辑：

```sql
UPDATE entrust_outsource_orders o
SET partner_id = s.partner_id
FROM entrust_suppliers s
WHERE o.supplier_id = s.id
  AND o.partner_id IS NULL;
```

验收标准：

- 所有委外业务表的历史数据都能回填 `partner_id`。
- 新增询价、报价、工单、聊天和合同记录同时带上 `partner_id`。
- 旧 `supplier_id` 仍能作为兼容字段工作。

### 阶段 6：委外登录统一

目标：加工方登录识别统一到 `sys_user.partner_id`。

现状：

- 委外加工方当前大量通过 `entrust_suppliers.user_id` 反查加工方。
- 采购供应商门户通过 `current_user.user.partner_id` 获取供应商身份。

改造建议：

1. 回填加工方用户的 `sys_user.partner_id = entrust_suppliers.partner_id`。
2. 委外登录判断优先使用 `sys_user.partner_id`。
3. 过渡期保留 `entrust_supplier_profile.user_id` 或 `entrust_suppliers.user_id` 兼容。
4. 后续停止依赖 `entrust_suppliers.user_id`。

验收标准：

- 加工方账号登录后能看到自己的询价、报价、工单和聊天。
- 采购供应商门户不受影响。
- 同一个外部单位账号体系可以统一绑定 `partner`。

### 阶段 7：前端入口合并

目标：减少两套供应商维护入口。

推荐方式：

1. `/master/supplier` 支持筛选和维护 `partnerType = 3` 的外协商。
2. 委外加工方页面保留，但数据源改为 `partner + entrust_supplier_profile`。
3. 委外页面继续维护委外专用内容：
   - 加工能力
   - 合同信息
   - 银行和信用信息
   - 关联登录账号
4. `/master/supplier` 维护通用主档字段。

不建议短期删除委外加工方页面，因为委外页面承载能力标签、合同字段和账号关联，直接并入 `/master/supplier` 会导致主数据页面过重。

验收标准：

- 同一个加工方在 `/master/supplier` 和委外页面看到的是同一条 `partner` 主档。
- 修改通用字段后两边一致。
- 委外扩展字段不影响钢料、五金供应商维护。

### 阶段 8：停写旧表并归档

目标：确认业务稳定后下线 `entrust_suppliers`。

下线条件：

1. 委外业务表都已有 `partner_id`。
2. 新增业务数据不再依赖 `entrust_suppliers.id`。
3. 委外查询、登录、聊天、合同全部使用 `partner_id`。
4. 历史数据完成核对。
5. 至少经过一轮完整业务回归。

建议先归档，不直接删除：

```sql
ALTER TABLE entrust_suppliers RENAME TO entrust_suppliers_legacy;
```

观察稳定后，再考虑清理旧字段和旧兼容代码。

## 回归清单

### 钢料价格

- 供应商下拉正常加载。
- 多供应商价格保存正常。
- 价格列表供应商名称显示正常。
- 编辑旧价格时供应商仍能回显。
- 比价、审批、价格快照正常。

### 五金价格

- 新增五金价格正常。
- 编辑五金价格正常。
- 供应商编码和名称快照正常。
- 查询筛选正常。

### 采购流程

- 请购供应商匹配正常。
- 拆单候选供应商正常。
- 采购订单生成正常。
- 供应商门户登录正常。
- 发货、到货确认、入库、异常处理正常。

### 委外流程

- 加工方列表、新增、编辑正常。
- 加工能力标签正常。
- 项目匹配加工方正常。
- 询价发送正常。
- 加工方报价正常。
- 中标/下单正常。
- 委外工单正常。
- 聊天会话正常。
- 合同生成和发送正常。
- 加工方账号登录后只看到自己的数据。

## 风险和控制

### 风险 1：同名供应商误合并

控制方式：

- 自动匹配只做候选结果。
- 对名称相同但电话、地址、信用代码不一致的数据输出核对清单。
- 高风险数据人工确认。

### 风险 2：ID 体系切换导致历史委外断链

控制方式：

- 过渡期保留 `supplier_id`。
- 业务表新增 `partner_id`，不直接改名。
- 查询兼容旧字段和新字段。

### 风险 3：影响钢料、五金价格

控制方式：

- 不修改已有 `partner.id`。
- 不重建钢料、五金供应商数据。
- 只新增外协类型 `partner` 和委外扩展表。

### 风险 4：加工方登录权限异常

控制方式：

- 登录识别先做双轨兼容：
  - 优先 `sys_user.partner_id`
  - 回退 `entrust_suppliers.user_id`
- 回归供应商门户和委外加工方门户。

## 推荐落地顺序

第一批：

1. 新增 `entrust_supplier_profile`。
2. 给 `entrust_suppliers` 增加 `partner_id`。
3. 编写可重复执行的数据映射脚本。
4. 回填加工方到 `partner`。
5. 回归钢料、五金。

第二批：

1. 委外供应商接口兼容 `partner + profile`。
2. 新增/编辑加工方开始写统一主档。
3. 回填加工方用户的 `sys_user.partner_id`。
4. 回归委外加工方维护和登录。

第三批：

1. 委外业务表新增 `partner_id`。
2. 询价、报价、工单、聊天、合同开始双写。
3. 查询逐步切到 `partner_id`。
4. 完整回归委外流程。

第四批：

1. 停止写 `entrust_suppliers` 普通字段。
2. 委外页面完全基于 `partner + entrust_supplier_profile`。
3. 稳定后归档 `entrust_suppliers`。

## 最终状态

最终系统只维护一套供应商/外协商主档：

- 钢料、五金、采购使用 `partner`。
- 委外加工方也使用 `partner`。
- 委外专用资料在 `entrust_supplier_profile`。
- 委外业务表统一使用 `partner_id`。
- 旧 `entrust_suppliers` 归档或删除。

这样可以保证钢料、五金不受冲击，同时把委外逐步纳入统一供应商主数据体系。
