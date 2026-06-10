# ERP 采购 Agent 跟单发货与路由预览改动说明

日期：2026-06-10

## 目的

本次改动把采购 Agent 的多角色协同进一步收回到 ERP 权威流程内：Agent 负责询问、提醒和协同，真实业务状态仍由 ERP 的设计单、采购决策、供应商发货、消息中心、到货入库等模块落库。

## 决定的方法

- 采购询价前先调用 ERP 拆单组路由预览，按价格完整度和业务状态决定直接定标、继续询价、人工复核或阻断。
- 设计订单删除或驳回、采购审批驳回、定标后未中标等动作统一关闭关联 AI dispatch，避免旧任务继续出现在 Agent 列表。
- 供应商在 AI 会话中回复发货时，不只写 AI 消息，而是复用 ERP 供应商发货服务生成发货单和明细。
- 发货单创建后写入 ERP 消息中心，仓库常驻 AI 会话从消息中心读取供应商发货提醒，并跳转到到货确认或入库登记。
- 交期前异常询问和到期发货询问使用 `sys_job` 调 ERP 扫描服务生成 followup dispatch，不新增独立任务表。
- 前端角色常驻会话继续共用采购 AI iframe，只通过 `roleResident` 和角色动作入口区分工作台能力。

## 改动范围

后端采购 Agent 与采购决策：

- 新增拆单组路由预览接口 `GET /purchase/decision/{group_id}/route-preview`。
- `dispatch_quote` 调用 ERP 路由预览；已有完整价格时可自动转入供应商接单确认，阻断已定标或已下单拆单组重复询价。
- 定标后自动关闭非中标供应商 dispatch，并保留关闭原因。
- 采购查询接口新增 ERP 供应商列表读取能力，AI 派发列表默认隐藏 `closed/cancelled`。

后端设计、审批、发货和消息：

- 设计订单新增驳回接口，删除或驳回时关闭关联 AI dispatch、取消待办并软删拆单组。
- 采购审批保留已存在工作流任务的审批能力，同时过滤设计主管未确认的设计上传单。
- 供应商 `supplier_reply` 支持 `ship_order`，按订单明细生成 ERP 发货单。
- 供应商异常反馈能在可定位发货单/明细时写入 `purchase_supplier_delivery_exception`。
- 发货单创建后推送消息中心，消息路由指向到货确认页。
- 新增交期前异常询问、到期发货询问扫描服务和 `sys_job` 初始化 SQL。

前端页面：

- 采购 AI 常驻会话根据角色展示快捷动作；仓库角色展示供应商发货提醒，并提供到货确认、入库登记入口。
- 设计上传支持通过 URL `sheetType` 进入钢料/五金上传模式，上传类型控件收敛为钢料和五金。
- 设计订单页支持驳回后的状态展示和操作保护。
- 供应商订单页支持按已接单订单明细发货。
- 供应商发货页补充可用送货计划提示，并按送货去向过滤明细。
- AI 交互卡片优先识别物料预览字段，保证材料编号、名称、材质、规格、数量列展示稳定。

文档和 SQL：

- 新增 `docs/procurement/agent_erp_multi_role_flow_task.md`，记录 ERP 权威多角色采购 Agent 流程。
- 新增 `ruoyi-fastapi-backend/sql/2026-06-10_procurement_agent_followup_jobs.sql`，初始化跟单提醒任务。
- 保留 `docs/changes/2026-06-09_erp_role_resident_conversation_fix.md` 和角色常驻菜单 SQL，用于记录角色 AI 会话菜单修复。

## 验证结果

后端通过：

```text
.\.venv\Scripts\python.exe tests\test_procurement_agent_action_service.py
.\.venv\Scripts\python.exe tests\test_procurement_agent_followup_reminder_service.py
.\.venv\Scripts\python.exe tests\test_purchase_supplier_ai_dispatch_lifecycle_service.py
.\.venv\Scripts\python.exe tests\test_purchase_decision_route_preview_service.py
.\.venv\Scripts\python.exe tests\test_design_order_service.py
.\.venv\Scripts\python.exe tests\test_message_center_service.py
.\.venv\Scripts\python.exe tests\test_purchase_approval_service.py
.\.venv\Scripts\python.exe tests\test_ai_role_resident_menu_sql.py
.\.venv\Scripts\python.exe tests\test_purchase_supplier_ai_dispatch_sql.py
```

前端通过：

```text
node tests/ai-procurement-chat-replacement.test.mjs
node tests/ai-chat-interaction-card-material-columns.test.mjs
node tests/design-order-page.test.mjs
node tests/design-upload-page.test.mjs
node tests/supplier-order-page.test.mjs
node ruoyi-fastapi-frontend\tests\supplier-delivery-page-fields.test.mjs
```

说明：当前后端虚拟环境未安装 `pytest`，本次后端测试按现有测试文件的 `unittest.main()` 方式直接运行。
