# ProcureCrab 第一阶段验收清单

**日期**：2026-05-09

## 1. 文档目的

本文用于确认 `management-system` 采购仓储第 7 版第一阶段是否已经达到“统一主流程基线”的验收要求，并为第二阶段 `入口 -> 审批 -> 拆单分组 -> 供应商决策 -> 下单` 提供稳定起点。

第一阶段不追求完整业务闭环，而是确认以下三件事已经收口：

1. 采购域状态与阶段口径有单一来源
2. 采购主链读侧已经开始按统一口径输出和消费
3. 采购域主路径不再依赖运行时 schema patch

## 2. 验收结论

当前第一阶段可判定为：**已达到进入第二阶段的基线要求**。

结论依据：

- 采购域核心状态码、状态字符串、阶段码已经收口到统一常量与统一阶段服务
- 采购申请页、采购决策页等关键读侧已经开始按统一阶段码和统一状态常量消费
- 采购主链及采购入库链上的运行时 `ensure_schema` / `ALTER TABLE` 依赖已从主路径移除
- 针对上述变更的后端和前端最小回归测试均已通过

## 3. 已完成项

### 3.1 状态口径统一

已完成：

- 建立采购域统一状态常量与标签映射：
  `ruoyi-fastapi-backend/module_admin/service/purchase_status_registry.py`
- 统一采购主流程阶段计算：
  `ruoyi-fastapi-backend/module_admin/service/unified_procurement_flow_service.py`
- 将采购申请、采购决策、采购工作台等关键服务切到统一状态口径：
  - `purchase_request_service.py`
  - `purchase_decision_service.py`
  - `purchase_workbench_service.py`

验收判断：

- 后端核心采购服务不再依赖散落的裸数字和裸字符串解释主状态
- 请求状态、分组状态、订单状态、发货状态、到货状态、入库状态已有统一来源

### 3.2 读侧阶段口径统一

已完成：

- 采购申请页按统一 `currentStageCode` / `status` 渲染状态标签：
  `ruoyi-fastapi-frontend/src/views/purchase/request/index.vue`
- 采购决策页按统一分组状态常量渲染和判断：
  `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- 新增前端共享采购流转常量：
  `ruoyi-fastapi-frontend/src/utils/purchaseFlow.js`

验收判断：

- 关键前端页面不再依赖中文文案反推业务状态
- 关键前端页面开始共享采购状态常量，而不是各自维护一套字符串

### 3.3 schema 基线收口

已完成：

- 采购域正式 SQL 基线：
  - `ruoyi-fastapi-backend/sql/2026-05-07_procurecrab_phase1_purchase_baseline.sql`
  - `ruoyi-fastapi-backend/sql/2026-05-09_procurement_inbound_baseline.sql`
- 移除采购域运行时 schema 兜底：
  - `purchase_request_split_group_dao.py`
  - `purchase_request_supplier_candidate_dao.py`
  - `purchase_request_supplier_decision_dao.py`
  - `purchase_supplier_arrival_confirm_dao.py`
- 移除采购入库链运行时 schema 兜底：
  - `material_inbound_detail_dao.py`
  - `material_batch_dao.py`
  - `inbound_allocation_dao.py`
- 采购入库链主路径不再调用 schema patch：
  `material_inbound_service.py`

验收判断：

- 采购域主路径不再依赖“服务启动后自动补字段/建表”
- 采购入库链主路径不再依赖 runtime `ensure_schema`

## 4. 验证证据

已执行并通过的验证包括：

### 4.1 后端基线验证

命令：

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_phase1_status_registry `
  ruoyi-fastapi-backend.tests.test_purchase_phase1_inbound_sql_baseline `
  ruoyi-fastapi-backend.tests.test_purchase_request_split_group_dao `
  ruoyi-fastapi-backend.tests.test_purchase_request_supplier_candidate_dao `
  ruoyi-fastapi-backend.tests.test_purchase_request_supplier_decision_dao `
  ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service `
  ruoyi-fastapi-backend.tests.test_purchase_request_supplier_match_service `
  ruoyi-fastapi-backend.tests.test_purchase_request_service `
  ruoyi-fastapi-backend.tests.test_purchase_decision_service `
  ruoyi-fastapi-backend.tests.test_purchase_workbench_service `
  ruoyi-fastapi-backend.tests.test_material_inbound_opening_balance
```

结果：

- `42` 个测试通过
- `0` 个失败

### 4.2 前端基线验证

命令：

```powershell
node ruoyi-fastapi-frontend/tests/purchase-request-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-decision-page.test.mjs
```

结果：

- 两个采购页面源码测试均通过

## 5. 仍不属于第一阶段的内容

以下内容仍不属于第一阶段完成范围：

- 设计上传入口到采购申请的完整联动收口
- 采购审批正式业务联调
- 拆单分组执行流打通
- 供应商决策到下单的完整业务推进
- 发货、到货、入库业务闭环联调
- 异常中心、追加采购、补传、设计变更回流

这些内容应进入第二阶段及以后阶段处理。

## 6. 第二阶段入口条件

第二阶段可以开始的前提条件，当前均已满足：

1. 采购域核心状态和阶段有统一来源
2. 关键前端页面已经开始使用统一口径
3. 采购域主路径不再依赖 runtime schema patch
4. 第一阶段关键回归测试可稳定通过

## 7. 建议下一步

建议直接进入第二阶段，按以下顺序推进：

1. 收口采购入口
2. 打通采购审批确认节点
3. 落地拆单分组
4. 打通供应商决策
5. 打通采购下单

不建议在第二阶段开始前再回头扩充第一阶段范围。
