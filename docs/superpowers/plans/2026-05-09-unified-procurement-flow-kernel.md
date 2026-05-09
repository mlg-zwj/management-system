# 统一采购流程内核实施计划

> **给执行型代理的要求：** 必须使用 `superpowers:subagent-driven-development`（推荐）或 `superpowers:executing-plans` 按任务逐项执行。本文步骤使用 `- [ ]` 复选框格式跟踪。

**目标：** 先完成 2026-05-08 第 7 版统一采购流程的第一阶段落地，让 `purchase_request` 和 `purchase_request_split_group` 真正承载同一套 9 节点采购主流程语义。

**架构：** 给采购主单和执行分组补齐统一流程字段，后端集中维护 9 节点快照与当前卡点，再让审批、拆单分组、供应商决策、采购申请列表、设计订单详情都优先读取这套持久化流程数据。旧的 `status`、`group_status` 暂时保留，只作为兼容输入，不再继续扩展成新的主流程状态来源。

**技术栈：** FastAPI、SQLAlchemy Async、PostgreSQL JSONB、现有 workflow 服务、现有采购申请 / 拆单分组 / 供应商决策服务、Python `unittest` + `AsyncMock`、前端 `.mjs` 源码断言测试

---

## 1. 范围

本计划只覆盖 **第一阶段：统一采购流程内核**。

### 包含内容

- `purchase_request` 的 9 节点流程字段持久化
- `purchase_request_split_group` 的 9 节点流程字段持久化
- 审批通过 / 驳回与“审批确认”节点对齐
- 拆单分组与“拆单分组”节点对齐
- 供应商决策与“供应商决策”节点对齐
- 采购申请列表、设计订单详情优先读取统一流程字段
- 对尚未回填历史数据的记录保留兼容推导逻辑

### 明确不在本阶段内

- 导入批次建模：`current_import_batch_id`、`source_batch_id`
- 完整异常闭环与异常编辑界面
- 发货、收货、完工入库的写侧迁移
- 全量历史数据迁移

## 2. 涉及文件

### 新增

- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\unified_procurement_flow_service.py`
  - 统一维护 9 节点定义、节点完成规则、流程快照、当前卡点计算
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\sql\2026-05-09_unified_procurement_flow_kernel.sql`
  - 为主单和分组补字段，并提供最小化回填 SQL

### 修改

- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\do\purchase_request_do.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\do\purchase_request_split_group_do.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\vo\purchase_request_vo.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\vo\purchase_decision_vo.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\dao\purchase_request_dao.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\dao\purchase_request_split_group_dao.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\purchase_request_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\purchase_approval_hook_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\purchase_decision_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\design_order_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-frontend\src\views\purchase\request\index.vue`
- `d:\wzd\111\management-system\ruoyi-fastapi-frontend\src\views\design\order\index.vue`

### 测试

- `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_unified_procurement_flow_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_unified_procurement_flow_sql.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_request_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_approval_hook_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_decision_service.py`
- `d:\wzd\111\management-system\ruoyi-fastapi-frontend\tests\purchase-request-page.test.mjs`
- `d:\wzd\111\management-system\ruoyi-fastapi-frontend\tests\design-order-page.test.mjs`

## 3. 执行任务

### 任务 1：补齐统一流程字段和 SQL

**目标：** 给采购主单和拆单分组加上统一流程持久化字段，为第一阶段读写切换建立存储基础。

**修改文件：**

- `ruoyi-fastapi-backend/sql/2026-05-09_unified_procurement_flow_kernel.sql`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_vo.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_request_dao.py`
- `ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py`

- [ ] 先写失败测试，校验 SQL 中必须包含：
  - `purchase_request.current_stage_code`
  - `purchase_request.stage_snapshot`
  - `purchase_request.abnormal_flag`
  - `purchase_request_split_group.current_stage_code`
  - `purchase_request_split_group.stage_snapshot`
  - `purchase_request_split_group.frozen_flag`
- [ ] 运行：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py -v
```

预期：失败，因为 SQL 文件和字段还不存在。

- [ ] 最小实现：
  - `purchase_request` 新增字段：
    - `current_stage_code`
    - `stage_snapshot`
    - `abnormal_flag`
    - `abnormal_reason`
    - `abnormal_note`
  - `purchase_request_split_group` 新增字段：
    - `current_stage_code`
    - `stage_snapshot`
    - `abnormal_flag`
    - `abnormal_reason`
    - `abnormal_note`
    - `frozen_flag`
  - VO 和 DAO 同步暴露这些字段
  - SQL 中先补字段，再做最小回填

- [ ] 重新运行同一测试，预期通过。

- [ ] 提交：

```powershell
git add ruoyi-fastapi-backend/sql/2026-05-09_unified_procurement_flow_kernel.sql ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_vo.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py ruoyi-fastapi-backend/module_admin/dao/purchase_request_dao.py ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py
git commit -m "feat: add unified procurement flow kernel fields"
```

### 任务 2：集中实现 9 节点流程计算服务

**目标：** 把统一流程的节点定义、节点完成条件、流程快照、当前卡点统一收敛到一个服务里，避免散落在 `purchase_request_service`、`design_order_service`、`purchase_decision_service` 中各算各的。

**修改文件：**

- `ruoyi-fastapi-backend/module_admin/service/unified_procurement_flow_service.py`
- `ruoyi-fastapi-backend/tests/test_unified_procurement_flow_service.py`

- [ ] 先写失败测试，至少覆盖两个场景：
  - 主单审批通过后，当前节点应进入 `split_group`
  - 分组完成供应商决策后，当前节点应进入 `place_order`

- [ ] 运行：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_unified_procurement_flow_service.py -v
```

预期：失败，因为服务文件还不存在。

- [ ] 最小实现：
  - 固定 9 个节点：
    - `upload_import`
    - `approval_confirm`
    - `split_group`
    - `supplier_decision`
    - `place_order`
    - `follow_up`
    - `shipping_logistics`
    - `receiving_inspection`
    - `finish_inbound`
  - 提供两个核心方法：
    - `build_request_flow_fields(...)`
    - `build_group_flow_fields(...)`
  - 输出统一结构：
    - `current_stage_code`
    - `stage_snapshot`
    - `abnormal_flag`
    - `abnormal_reason`
    - `abnormal_note`
    - 分组额外带 `frozen_flag`

- [ ] 重新运行测试，预期通过。

- [ ] 提交：

```powershell
git add ruoyi-fastapi-backend/module_admin/service/unified_procurement_flow_service.py ruoyi-fastapi-backend/tests/test_unified_procurement_flow_service.py
git commit -m "feat: centralize unified procurement flow calculation"
```

### 任务 3：主单写侧切到统一流程

**目标：** 让采购申请从“只改旧 `status`”变成“旧 `status` + 新统一流程字段同步更新”，先把审批确认节点做实。

**修改文件：**

- `ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_approval_hook_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_request_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py`

- [ ] 先写失败测试，覆盖：
  - 审批通过后，`current_stage_code` 应推进到 `split_group`
  - 审批驳回后，主流程仍停在 `approval_confirm`
  - 采购申请列表 enrichment 在已有持久化流程字段时优先读持久化值

- [ ] 运行：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py -v
python -m pytest ruoyi-fastapi-backend/tests/test_purchase_request_service.py -v
```

预期：失败，因为审批 hook 还没有更新统一流程字段。

- [ ] 最小实现：
  - `PurchaseApprovalHookService.on_approved`：
    - 保持 `status=1`
    - `approval_status='approved'`
    - 调用 `UnifiedProcurementFlowService.build_request_flow_fields(...)`
    - 同步写入 `current_stage_code`、`stage_snapshot`
  - `PurchaseApprovalHookService.on_rejected`：
    - 保持 `status=0`
    - `approval_status='rejected'`
    - 当前节点仍为 `approval_confirm`
  - `PurchaseRequestService._enrich_purchase_request_rows`：
    - 如果记录上已有 `current_stage_code + stage_snapshot`，优先读取
    - 否则再走兼容推导

- [ ] 重新运行测试，预期通过。

- [ ] 提交：

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py ruoyi-fastapi-backend/module_admin/service/purchase_approval_hook_service.py ruoyi-fastapi-backend/tests/test_purchase_request_service.py ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py
git commit -m "feat: persist unified flow on purchase request lifecycle"
```

### 任务 4：拆单分组和供应商决策写侧切到统一流程

**目标：** 让执行分组从创建开始就具备统一流程字段，供应商决策确认后推进到 `place_order`，生成采购订单后推进到 `follow_up` 并冻结。

**修改文件：**

- `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_request_split_group_dao.py`
- `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

- [ ] 先写失败测试，覆盖：
  - 新建分组时默认当前节点为 `supplier_decision`
  - 确认决策后当前节点变为 `place_order`
  - 生成订单后当前节点变为 `follow_up`
  - 生成订单后 `frozen_flag=true`

- [ ] 运行：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_purchase_request_split_group_dao.py -v
python -m pytest ruoyi-fastapi-backend/tests/test_purchase_decision_service.py -v
```

预期：失败，因为分组 DAO 和决策服务还没写统一流程字段。

- [ ] 最小实现：
  - `replace_request_groups(...)` 创建分组时写入：
    - `current_stage_code='supplier_decision'`
    - 初始 `stage_snapshot`
    - `abnormal_flag=false`
    - `frozen_flag=false`
  - `confirm_group_decision_services(...)`：
    - 维持旧 `group_status='decision_confirmed'`
    - 同步推进统一节点到 `place_order`
  - `mark_group_ordered(...)`：
    - 维持旧 `group_status='ordered'`
    - 统一节点推进到 `follow_up`
    - `frozen_flag=true`

- [ ] 重新运行测试，预期通过。

- [ ] 提交：

```powershell
git add ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py ruoyi-fastapi-backend/tests/test_purchase_request_split_group_dao.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py
git commit -m "feat: persist unified flow on split groups and decisions"
```

### 任务 5：读侧优先切到统一流程

**目标：** 让采购申请页和设计订单页优先展示统一流程字段，不再继续放大旧 `status` 的显示语义。

**修改文件：**

- `ruoyi-fastapi-backend/module_admin/service/design_order_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py`
- `ruoyi-fastapi-frontend/src/views/purchase/request/index.vue`
- `ruoyi-fastapi-frontend/src/views/design/order/index.vue`
- `ruoyi-fastapi-frontend/tests/purchase-request-page.test.mjs`
- `ruoyi-fastapi-frontend/tests/design-order-page.test.mjs`

- [ ] 先写失败测试，覆盖：
  - 请求列表优先读取持久化 `current_stage_code`
  - 设计订单详情优先读取持久化 `stage_snapshot`
  - 前端状态列不再硬编码 `scope.row.status === 0/1/2/3`

- [ ] 运行：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_purchase_request_service.py -v
python -m pytest ruoyi-fastapi-backend/tests/test_design_order_service.py -v
node ruoyi-fastapi-frontend/tests/purchase-request-page.test.mjs
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

预期：失败，因为当前仍有旧数值状态显示逻辑。

- [ ] 最小实现：
  - `design_order_service.py`：
    - 先尝试从持久化 `stage_snapshot` 组装 `progress_payload`
    - 仅在没有持久化值时走兼容推导
  - `purchase/request/index.vue`：
    - 列表状态列改为显示 `currentStatusLabel || currentStageLabel`
    - tag 类型由统一阶段推导
    - 异常态优先显示 danger
  - `design/order/index.vue`：
    - 保持详情节点展示与后端快照一致

- [ ] 重新运行测试，预期通过。

- [ ] 提交：

```powershell
git add ruoyi-fastapi-backend/module_admin/service/design_order_service.py ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py ruoyi-fastapi-frontend/src/views/purchase/request/index.vue ruoyi-fastapi-frontend/src/views/design/order/index.vue ruoyi-fastapi-backend/tests/test_purchase_request_service.py ruoyi-fastapi-backend/tests/test_design_order_service.py ruoyi-fastapi-frontend/tests/purchase-request-page.test.mjs ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
git commit -m "feat: migrate procurement read paths to unified flow"
```

### 任务 6：补最小回填和阶段验收

**目标：** 给现有库中的主单和分组补最小统一流程字段，保证第一阶段改造不会只对新数据生效。

**修改文件：**

- `ruoyi-fastapi-backend/sql/2026-05-09_unified_procurement_flow_kernel.sql`
- `ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py`

- [ ] 先写失败测试，覆盖：
  - SQL 中存在 `purchase_request` 最小回填
  - SQL 中存在 `purchase_request_split_group` 最小回填
  - 已有 `status=0/1` 和 `group_status=decision_confirmed/ordered` 能被映射到统一节点

- [ ] 运行：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py -v
```

预期：失败，直到回填语句补完整。

- [ ] 最小实现：
  - 主单最小回填规则：
    - `status=0` -> `approval_confirm`
    - `status=1` -> `split_group`
  - 分组最小回填规则：
    - `pending_*` -> `supplier_decision`
    - `decision_confirmed` -> `place_order`
    - `ordered` -> `follow_up`
  - 对这些记录补一个最小 `stage_snapshot`

- [ ] 阶段总验证：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py ruoyi-fastapi-backend/tests/test_unified_procurement_flow_service.py ruoyi-fastapi-backend/tests/test_purchase_request_service.py ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py ruoyi-fastapi-backend/tests/test_design_order_service.py -v
node ruoyi-fastapi-frontend/tests/purchase-request-page.test.mjs
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

预期：全部通过。

- [ ] 提交：

```powershell
git add ruoyi-fastapi-backend/sql/2026-05-09_unified_procurement_flow_kernel.sql ruoyi-fastapi-backend/tests/test_unified_procurement_flow_sql.py
git commit -m "test: verify unified procurement flow kernel rollout"
```

## 4. 验收标准

第一阶段完成后，应满足以下结果：

- `purchase_request` 已能持久化统一当前节点和节点快照
- `purchase_request_split_group` 已能持久化统一当前节点和节点快照
- 审批通过后主单当前节点进入 `split_group`
- 审批驳回后主单仍停在 `approval_confirm`
- 新建分组后当前节点为 `supplier_decision`
- 决策确认后当前节点为 `place_order`
- 下单后分组当前节点进入 `follow_up`
- 采购申请页和设计订单页优先展示统一流程字段
- 历史数据在未全量迁移前，也能通过最小回填 + 兼容推导正常显示

## 5. 自检

- 覆盖范围：
  - 统一字段：任务 1
  - 统一计算服务：任务 2
  - 主单写侧切换：任务 3
  - 分组 / 决策写侧切换：任务 4
  - 读侧切换：任务 5
  - 最小回填与整体验证：任务 6
- 占位词检查：
  - 执行步骤中没有保留占位说明
  - 每个任务都包含明确文件、验证命令和提交节点
- 命名一致性：
  - 主单统一字段：`current_stage_code`、`stage_snapshot`、`abnormal_flag`、`abnormal_reason`、`abnormal_note`
  - 分组统一字段：在以上基础上增加 `frozen_flag`
  - 前后端快照统一使用 `currentStageCode` 和 `nodes`
