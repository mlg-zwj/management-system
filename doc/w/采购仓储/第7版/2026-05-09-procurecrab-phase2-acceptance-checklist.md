# ProcureCrab 阶段二验收清单

**日期**：2026-05-09

## 1. 验收口径

本清单对应 [2026-05-09-procurecrab-full-closed-loop-implementation-roadmap.md](2026-05-09-procurecrab-full-closed-loop-implementation-roadmap.md) 中的阶段二：

```text
导入/申请 -> 审批确认 -> 拆单分组 -> 供应商决策 -> 下单
```

阶段二完成的判定不是旧版 `2026-05-07-procurecrab-phase2-implementation-plan.md` 中的“设计上传入口完成”，而是入口到正式下单的前半段主链可以连续推进。

## 2. 交付物核对

### 2.1 采购入口统一

- 设计上传入口继续落到采购申请主链，后续以 `purchase_request` / `purchase_request_detail` 作为统一输入。
- 采购申请列表读取统一阶段字段：`currentStageCode`、`currentStageLabel`、`currentStatusLabel`。
- 采购申请页面不再直接完成旧式审批动作，待审批记录跳转到采购审批中心处理。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py`
- `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/request/index.vue`

### 2.2 审批接入打通

- 采购审批中心承接 `workflow` 待办和采购申请审批详情。
- 采购申请页通过 `requestId` / `requestNo` 深链进入审批中心。
- 审批中心支持从深链自动打开申请详情，并在打开后清理路由参数，避免刷新重复触发。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/purchase_approval_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_approval_hook_service.py`
- `ruoyi-fastapi-backend/module_admin/service/workflow_service.py`
- `ruoyi-fastapi-backend/module_admin/service/workflow_seed_service.py`
- `ruoyi-fastapi-frontend/src/views/purchase/approval/index.vue`
- `ruoyi-fastapi-frontend/src/api/purchase/approval.js`

### 2.3 拆单分组落地

- 采购申请明细在审批确认后进入拆单分组工作台，供应商未分配也允许进入。
- 拆单分组按申请维度列出待拆明细，并支持通过 `requestId` 深链自动打开拆单抽屉。
- 拆单确认后保存拆单组，并跳转到采购决策页。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
- `ruoyi-fastapi-frontend/src/api/purchase/workbench.js`

### 2.4 供应商决策和下单链路打通

- 采购决策页以拆单组为处理单元。
- 决策页支持 `groupId` 深链自动打开对应拆单组。
- 决策确认后可以由拆单组生成采购订单。
- 采购订单列表支持按 `requestId` 深链过滤，便于从拆单工作台查看已生成订单。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_order_dao.py`
- `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
- `ruoyi-fastapi-frontend/src/api/purchase/decision.js`
- `ruoyi-fastapi-frontend/src/api/purchase/order.js`

## 3. 验收命令

前端阶段二页面回归：

```powershell
node ruoyi-fastapi-frontend/tests/design-upload-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-request-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-approval-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-split-workbench-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-decision-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs
```

后端阶段二服务回归：

```powershell
python -m unittest ruoyi-fastapi-backend/tests/test_purchase_order_dao.py
python -m unittest ruoyi-fastapi-backend/tests/test_purchase_request_service.py
python -m unittest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
python ruoyi-fastapi-backend/tests/test_purchase_approval_service.py
python ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py
python -m unittest ruoyi-fastapi-backend/tests/test_workflow_service.py
python -m unittest ruoyi-fastapi-backend/tests/test_workflow_seed_service.py
python -m unittest ruoyi-fastapi-backend/tests/test_purchase_decision_service.py
```

如果环境安装了 `pytest`，可以使用下面的聚合命令：

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_validation_service.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py ruoyi-fastapi-backend/tests/test_purchase_request_service.py ruoyi-fastapi-backend/tests/test_purchase_approval_service.py ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py ruoyi-fastapi-backend/tests/test_workflow_service.py ruoyi-fastapi-backend/tests/test_workflow_seed_service.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py ruoyi-fastapi-backend/tests/test_purchase_order_dao.py ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
```

## 4. 完成判定

满足以下条件时，阶段二可以标记为完成：

- 采购入口数据可以稳定进入采购申请主链。
- 待审批采购申请只能通过采购审批中心推进审批确认。
- 已审批、未最终定商的采购明细可以进入拆单分组，并生成允许 `supplier_id` 为空的拆单组。
- 供应商决策以拆单组为单位确认交期、定价和最终下单条件。
- 钢料供应商候选按拆单规则、区域、优先级和质量排序生成；重量价只用于金额计算，不按最低重量价或价格表供应商自动定商。
- 决策确认后的拆单组可以生成采购订单。
- 阶段二页面深链不重复触发自动打开动作。
- 本清单第 3 节中当前环境可执行的验证命令通过。

## 5. 暂不进入范围

- 跟单催交、发货物流、收货验收、入库完工属于阶段三。
- 异常旁路、追加采购和设计变更回流增强属于阶段四。
- 旧数据兼容不在本轮验收范围内。
