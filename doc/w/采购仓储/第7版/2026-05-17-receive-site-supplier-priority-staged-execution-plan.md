# Receive Site Supplier Priority Staged Execution Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a receive-site-driven supplier ranking mechanism after split grouping so the same material can prioritize different suppliers when the destination changes between the factory and outsource sites.

**Architecture:** Keep `purchase_request_split_group` as the execution decision carrier, add a dedicated `receive_site` master table plus a `supplier_receive_site_priority` relation table, and move destination-aware ranking into the supplier decision stage. The business sequence becomes “split group first, determine receive site second, rank suppliers by receive site third, confirm supplier manually last”.

**Tech Stack:** PostgreSQL, FastAPI backend, SQLAlchemy async ORM, Vue 3 + Element Plus frontend, Python `unittest` test suite.

---

## 1. 背景与目标

当前 `management-system` 已经有拆单分组、候选供应商、供应商决策等基础能力，但还缺一层明确的“收货地点驱动排序”：

- 同一类物料，送到青岛本厂时，青岛本地供应商应优先
- 同一类物料，送到江苏委外点时，江苏本地供应商应优先
- 这个优先级不应该直接绑在物料或供应商主数据上，而应该绑在“收货地点”场景上

本方案目标不是上地图算法，也不是引入复杂区域矩阵，而是先用最小可行方式落地：

1. 统一维护固定收货点
2. 拆单分组上明确当前收货点
3. 在供应商决策阶段按收货点给出主选与备选

---

## 2. 方案边界

### 2.1 本次纳入范围

- 新增收货点主数据
- 新增收货点-供应商优先级关系
- 拆单分组挂接收货点
- 供应商决策改为“先看收货点，再排序”
- 前端补齐收货点配置和决策展示

### 2.2 本次不纳入范围

- 经纬度、地图、路线规划
- 行政区域主表
- 区域时效矩阵
- 自动下单
- 运费优化模型

### 2.3 适用前提

- 收货点数量有限，且相对固定
- 同一物料候选供应商通常为 `1-2` 家，少数场景 `3-5` 家
- 供应商排序仍以人工确认作为最终决策，不做全自动派单

---

## 3. 核心业务逻辑

统一执行顺序如下：

```text
purchase_request_detail
-> purchase_request_split_group
-> 确定 receive_site
-> 生成 group supplier candidates
-> 按 receive_site 排序
-> 人工确认 supplier
-> 生成 purchase_order
```

核心判断原则：

1. 拆单只负责形成执行分组，不负责决定最终供应商
2. 供应商决策先识别“这一组料送到哪里”
3. 如果该收货点存在显式优先级配置，则按配置排序
4. 如果没有配置，再按供应商地址做兜底排序
5. 最终结果保留“主供应商 + 备选供应商 + 人工确认”

---

## 4. 数据库改造方案

### 4.1 新增 `receive_site`

作用：统一管理固定收货点，既承接本厂，也承接委外点。

建议字段：

- `id`：主键
- `site_code`：收货点编码
- `site_name`：收货点名称
- `site_type`：`factory` / `outsource`
- `ref_id`：关联业务对象 ID，本厂组织或委外商 ID
- `province_code`：省编码
- `city_code`：市编码
- `district_code`：区县编码
- `address`：详细地址
- `contact_name`：联系人
- `contact_phone`：联系电话
- `status`：`active` / `inactive`
- `remark`：备注
- `created_by`
- `created_at`
- `updated_by`
- `updated_at`
- `is_deleted`

建议索引：

- 唯一索引：`site_code`
- 普通索引：`site_type`
- 普通索引：`ref_id`

### 4.2 扩展 `purchase_request_split_group`

现有文件参考：

- [purchase_request_split_group_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py)

建议新增字段：

- `receive_site_id`：收货点 ID
- `receive_site_name`：收货点名称快照
- `receive_site_type`：收货点类型快照
- `receive_address_snapshot`：收货地址快照

字段语义：

- `receive_site_id` 是正式关联字段
- 其余字段是历史快照，避免后续主数据改名导致历史单据不可追溯

和现有字段关系：

- `receive_mode` 继续保留，用于表达业务收货方式
- `delivery_region` 降级为展示/兼容字段，不再作为主决策字段

### 4.3 新增 `supplier_receive_site_priority`

作用：定义在某个收货点场景下，供应商怎么排序。

建议字段：

- `id`：主键
- `supplier_id`：供应商 ID，关联 `partner.id`
- `receive_site_id`：收货点 ID，关联 `receive_site.id`
- `priority_level`：数值优先级，越小越优先，建议 `1/2/3/9`
- `priority_type`：`preferred` / `backup` / `normal` / `disabled`
- `remark`：备注
- `created_by`
- `created_at`
- `updated_by`
- `updated_at`
- `is_deleted`

建议唯一约束：

- `(supplier_id, receive_site_id)`

建议索引：

- `receive_site_id`
- `(receive_site_id, priority_level)`

### 4.4 可选扩展 `partner`

现有文件参考：

- [partner_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/partner_do.py)

建议补充字段：

- `province_code`
- `city_code`
- `district_code`
- `address`

用途：

- 当 `supplier_receive_site_priority` 未配置时，用于兜底排序：
  - 同市优先
  - 同省次之
  - 跨省再次之

---

## 5. 分阶段执行方案

### 阶段一：数据模型落地

**目标**

先把“收货点”和“收货点优先级”变成正式模型，避免后续逻辑仍然写死在前端或 service 临时判断里。

**涉及文件**

- Create: `ruoyi-fastapi-backend/sql/2026-05-17_receive_site_supplier_priority.sql`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/partner_do.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/do/receive_site_do.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/do/supplier_receive_site_priority_do.py`

**任务清单**

- [ ] 新增 `receive_site` 建表 SQL
- [ ] 新增 `supplier_receive_site_priority` 建表 SQL
- [ ] 给 `purchase_request_split_group` 增加 `receive_site_*` 字段
- [ ] 评估 `partner` 是否本阶段同步补地址字段
- [ ] 建立基础索引和唯一约束

**阶段交付物**

- 数据库迁移 SQL
- DO 模型定义
- 字段注释与约束口径

**验收标准**

- 数据库能创建新表并完成增量迁移
- 拆单分组表可以正式保存收货点信息
- 收货点与供应商优先级关系可以独立维护

---

### 阶段二：后端主数据与配置接口

**目标**

让收货点和优先级关系可配置、可查询，不依赖手工 SQL。

**涉及文件**

- Create: `ruoyi-fastapi-backend/module_admin/dao/receive_site_dao.py`
- Create: `ruoyi-fastapi-backend/module_admin/dao/supplier_receive_site_priority_dao.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/receive_site_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/supplier_receive_site_priority_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/controller/receive_site_controller.py`
- Create: `ruoyi-fastapi-backend/module_admin/controller/supplier_receive_site_priority_controller.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/receive_site_vo.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/supplier_receive_site_priority_vo.py`

**任务清单**

- [ ] 提供收货点新增、编辑、禁用、列表接口
- [ ] 提供收货点优先级配置接口
- [ ] 对同一 `(supplier_id, receive_site_id)` 做唯一性校验
- [ ] 对 `priority_type=disabled` 的配置做返回过滤口径定义

**阶段交付物**

- 收货点主数据接口
- 收货点优先级配置接口
- 基础增删改查测试

**验收标准**

- 业务人员可以维护本厂和委外点
- 业务人员可以维护“某地点下哪家供应商排第几”
- 重复配置、无效配置会被后端拦截

---

### 阶段三：拆单分组挂接收货点

**目标**

让 `purchase_request_split_group` 成为“送货去向”的正式承接对象。

**涉及文件**

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`

**任务清单**

- [ ] 在拆单结果中增加 `receive_site_id` 选择/保存能力
- [ ] 在分组详情中返回 `receive_site_name` 和地址快照
- [ ] 明确“拆单后可改收货点，生成订单后冻结”口径
- [ ] 梳理收货点与 `receive_mode` 的兼容逻辑

**阶段交付物**

- 分组持久化支持收货点
- 决策页可以看到分组的收货点信息
- 分组冻结前后规则说明

**验收标准**

- 每个分组都能明确知道“这组料送去哪里”
- 分组页面和决策页面收货点口径一致
- 历史分组缺失收货点时有兼容策略

---

### 阶段四：供应商推荐逻辑改造

**目标**

把“供应商排序”从仅按物料/规则匹配，升级成“物料匹配 + 收货点优先级”联合排序。

**涉及文件**

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_supplier_candidate_vo.py`

**任务清单**

- [ ] 查询物料候选供应商后，按 `receive_site_id` 读取优先级配置
- [ ] 显式配置存在时，优先使用 `priority_level`
- [ ] 显式配置缺失时，按供应商地址做兜底排序
- [ ] 在候选结果中补充排序原因
- [ ] 保留人工确认为最终口径

**建议排序规则**

1. 先过滤掉无效供应商
2. 收货点显式优先级存在时：
   - `preferred`
   - `backup`
   - `normal`
3. 没有显式配置时：
   - 同市
   - 同省
   - 跨省
4. 再结合现有 `price_score`、`delivery_score`、`quality_score` 做综合排序

**阶段交付物**

- 新版候选排序逻辑
- 候选排序解释字段
- 供应商推荐回归测试

**验收标准**

- 青岛本厂和江苏委外点对同一类物料能得到不同排序结果
- 未配置优先级的场景仍能出候选结果
- 决策页可看到主选、备选及排序原因

---

### 阶段五：前端配置页与决策页改造

**目标**

把规则维护和使用链路补齐，让业务可以独立配置和查看。

**涉及文件**

- Create: `ruoyi-fastapi-frontend/src/views/purchase/receiveSite/index.vue`
- Create: `ruoyi-fastapi-frontend/src/views/purchase/receiveSitePriority/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- Create: `ruoyi-fastapi-frontend/src/api/purchase/receiveSite.js`
- Create: `ruoyi-fastapi-frontend/src/api/purchase/receiveSitePriority.js`

**任务清单**

- [ ] 新增收货点配置页
- [ ] 新增收货点供应商优先级配置页
- [ ] 拆单页显示并允许设置收货点
- [ ] 决策页显示候选供应商排序理由
- [ ] 禁用无效配置项选择

**阶段交付物**

- 收货点管理页面
- 收货点优先级配置页面
- 分组/决策页面收货点联动展示

**验收标准**

- 采购员能在页面完成配置和使用闭环
- 分组到决策的 UI 信息连续一致
- 不需要靠数据库手工维护业务规则

---

### 阶段六：历史数据兼容与上线切换

**目标**

避免老数据和新口径冲突，确保平滑切换。

**涉及文件**

- Modify: `ruoyi-fastapi-backend/sql/2026-05-17_receive_site_supplier_priority.sql`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

**任务清单**

- [ ] 给历史分组提供默认 `receive_site` 回填策略
- [ ] 没有收货点的历史分组沿用旧逻辑
- [ ] 为首批本厂与委外点准备初始化数据
- [ ] 编写上线检查项与回滚说明

**建议兼容策略**

- 历史分组为空时，默认回填“本厂默认仓”
- 已存在委外标识的分组，按委外关联对象映射默认收货点
- 如果既无法识别本厂也无法识别委外，则仍按旧排序逻辑处理

**阶段交付物**

- 初始化 SQL
- 数据回填说明
- 上线检查清单

**验收标准**

- 新老数据都可正常进入决策页
- 老分组不会因为缺失收货点而无法选供应商
- 上线后业务可逐步从旧逻辑切换到新逻辑

---

## 6. 关键接口改造建议

### 6.1 收货点接口

- `GET /purchase/receiveSite/list`
- `POST /purchase/receiveSite`
- `PUT /purchase/receiveSite`
- `GET /purchase/receiveSite/{id}`
- `PUT /purchase/receiveSite/status`

### 6.2 收货点优先级接口

- `GET /purchase/receiveSitePriority/list`
- `POST /purchase/receiveSitePriority`
- `PUT /purchase/receiveSitePriority`
- `DELETE /purchase/receiveSitePriority/{id}`

### 6.3 分组与决策接口补充

- 分组详情返回：
  - `receiveSiteId`
  - `receiveSiteName`
  - `receiveSiteType`
  - `receiveAddressSnapshot`

- 候选供应商返回：
  - `sitePriorityLevel`
  - `sitePriorityType`
  - `sitePriorityRemark`
  - `rankingReason`

---

## 7. 测试与验收建议

### 7.1 后端测试重点

- 新表 CRUD
- 分组保存收货点
- 收货点优先级唯一性校验
- 有显式配置时的排序结果
- 无显式配置时的兜底排序
- 历史数据兼容

### 7.2 前端测试重点

- 收货点配置页联调
- 收货点优先级配置页联调
- 拆单页选择收货点
- 决策页供应商排序展示
- 禁用状态处理

### 7.3 业务验收场景

场景一：本厂收货

- 分组收货点 = 青岛本厂
- 候选供应商 = 青岛 A、江苏 B
- 预期 = 青岛 A 优先

场景二：委外点收货

- 分组收货点 = 江苏委外点
- 候选供应商 = 青岛 A、江苏 B
- 预期 = 江苏 B 优先

场景三：未配置显式优先级

- 分组收货点 = 新增地点
- 候选供应商没有地点优先级配置
- 预期 = 系统按同市/同省/跨省兜底排序

---

## 8. 风险与控制

### 8.1 风险点

- 收货点主数据维护不完整，导致排序失真
- 旧数据没有收货点，可能影响候选排序一致性
- 如果前端先改、后端未补齐，会出现字段不一致

### 8.2 控制措施

- 第一批只录入固定本厂和核心委外点
- 显式配置优先于地理兜底，减少误判
- 保留人工确认，不做自动派单
- 上线初期保留旧排序兜底逻辑

---

## 9. 推荐实施顺序

建议按以下顺序推进，不建议跳阶段并行大面积改动：

1. 先落数据库和 DO
2. 再补主数据配置接口
3. 再让拆单分组挂接收货点
4. 再改供应商排序服务
5. 最后补前端页面和历史数据切换

这样做的原因是：

- 先把核心模型建稳
- 再让业务规则接入模型
- 最后再做界面和上线切换

能最大限度减少返工。
