# ERP 采购 Agent action 接口实现状态

日期：2026-06-08

## 结论

ERP 当前用户 action 已经可以支撑 Agent 采购协同目标，并且本次已把关键 action 接口补到代码层：

- CAI_GOU 调 ERP：统一走 `/api/agent/procurement/actions/*`，使用 ERP 当前登录 token。
- ERP 系统回调：继续保留 `/api/agent/procurement/*`，使用系统回调 token。
- CAI_GOU 不直接写 ERP 表；ERP 是采购主数据、角色权限和状态流转权威。

由于 ERP 主数据库当前未启动，本次只能完成静态验证和 CAI_GOU 单元测试，不能宣称真实 ERP 数据已端到端跑通。

## 已实现范围

CAI_GOU：

- 新增 `erp_context` skill，读取 ERP `/getInfo` 并规整 `userId / roleKeys / partnerId / dept / site / permissions`。
- 新增 `procurement_action` skill，支持 `dispatch_quote`、`submit_quote_results`、`award_supplier_acceptance`、`supplier_reply`、`supplier_exception`、`followup_status`。
- 写操作执行前校验 ERP token、业务字段、ERP `roleKeys` 软权限。
- `supplier_reply` 明确区分 `quote_submit / accept_order / reject_order`，报价必须带总价或明细报价。
- 所有 action 调 ERP 时携带 `Idempotency-Key` 和请求体 `idempotencyKey`。

ERP：

- 新增 `procurement_agent_action_controller.py`，路径前缀 `/api/agent/procurement/actions`。
- 新增 `procurement_agent_action_service.py`，使用当前 ERP 用户、角色和供应商绑定做最终校验。
- 新增静态测试 `tests/test_procurement_agent_action_static.py`。
- action service 复用现有 ERP 主流程服务：
  - 报价结果复用 `ProcurementAgentCallbackService.handle_callback`
  - 采购决策/生成订单复用 `PurchaseDecisionService`
  - 供应商接单/拒单复用 `PurchaseSupplierDeliveryService`
  - 派发、报价回复、异常和跟单事件记录到 `purchase_supplier_ai_dispatch/message`

## 当前接口

| action | ERP 当前用户接口 | 状态 |
|---|---|---|
| 发布询价 | `POST /api/agent/procurement/actions/dispatch-quote` | 已补代码，待 DB 联调 |
| 提交报价结果 | `POST /api/agent/procurement/actions/quote-results` | 已补代码，待 DB 联调 |
| 发起正式接单 | `POST /api/agent/procurement/actions/award` | 已补代码，待 DB 联调 |
| 供应商报价/接单/拒单 | `POST /api/agent/procurement/actions/supplier-reply` | 已补代码，待 DB 联调 |
| 供应商异常 | `POST /api/agent/procurement/actions/exceptions` | 已补代码，待 DB 联调 |
| 跟单状态 | `POST /api/agent/procurement/actions/followups` | 已补代码，待 DB 联调 |

## 风险边界

- 11 个 ERP 角色模板还未全部做成 CAI_GOU 前端任务卡；当前主要靠 ERP `roleKeys` 和服务端权限兜底。
- 供应商自然语言动作必须来自任务卡或上下文中的真实 `dispatchId/orderId`，不能让模型编造 ID。
- 真实接单、拒单、异常、报价候选供应商落库仍需要 ERP 主数据库联调确认。
- 采购员体验还需要把报价汇总、发布询价、提交 ERP 从散落接口收敛到对话任务卡。

## 验证结果

- CAI_GOU：`49 passed`
  - `tests/test_procurement_orders_service.py`
  - `tests/test_procurement_query_skill.py`
  - `tests/test_procurement_action_skills.py`
- ERP：静态测试通过
  - `python tests/test_procurement_agent_action_static.py`
  - `python tests/test_procurement_agent_callback_static.py`
- ERP：源码语法通过无 pyc 写入检查
  - `compile(..., 'exec')` 检查新增 controller/service/test。

## 下一步

1. 启动 ERP 主数据库，用真实 ERP token 联调 `/api/agent/procurement/actions/*`。
2. 确认 ERP 11 个 `roleKey`、权限点、站点/部门/供应商绑定规则。
3. 在 CAI_GOU 对话窗口补采购员和供应商任务卡，保证所有写 action 都来自可审计的结构化任务。
4. 做端到端脚本：ERP 推询价任务 -> 供应商报价 -> 采购员截单或询价到期后回传 ERP 比价 -> ERP award -> 供应商接单/拒单 -> 异常/跟单。
