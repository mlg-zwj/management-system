# 采购供应商 AI 数据库改动说明

## 改动结论

本次合并 CAI_GOU/Agent 采购供应商协同能力时，数据库第一版采用兼容方案：

- 只新增旁路表。
- 不修改 ERP 原业务表字段。
- 原 ERP 表继续作为主数据和主流程来源。
- 供应商侧的询价、报价、接单、拒单、超时、关闭状态，统一落在新增派发表中。

已执行到当前项目 `.env.dev` 指向的 PostgreSQL：

- 地址：`192.168.3.178:5432/postgres`
- 用户：`postgres`
- 执行脚本：`ruoyi-fastapi-backend/sql/2026-06-05_purchase_supplier_ai_dispatch.sql`

## 新增表

### purchase_supplier_ai_dispatch

核心派发表。一条记录表示 ERP 的某个订单、拆单组或采购申请派发给某个供应商后的完整生命周期状态。

主要作用：

- 表示“订单已经派发到某个供应商名下”。
- 支撑供应商工作台查询待询价、未填写价格、已报价、待接单、已接单、拒单、超时等状态。
- 保存派发时的订单内容快照，避免频繁改动 ERP 原表。
- 通过 `source_type + source_id` 回链 ERP 原始单据。
- 通过 `supplier_id` 回链 ERP `partner` 供应商主数据。

关键字段：

| 字段 | 用途 |
| --- | --- |
| `source_type` | 来源类型，例如 `purchase_order`、`split_group`、`purchase_request`。 |
| `source_id` | ERP 原表 ID。 |
| `source_no` | ERP 原单号、申请号或拆单组号快照。 |
| `supplier_id` | ERP `partner.id`。 |
| `supplier_code` | 供应商编码快照。 |
| `supplier_name` | 供应商名称快照。 |
| `stage` | 阶段，例如 `quote`、`accept`、`followup`。 |
| `status` | 当前任务状态，例如 `quote_pending`、`quote_submitted`、`accept_pending`、`accepted`、`rejected`、`timeout`。 |
| `priority_index` | 多供应商派发顺序。 |
| `payload` | 派发给供应商的订单内容快照。 |
| `reply` | 供应商最新回复、报价或接单内容。 |
| `deadline_at` | 响应截止时间。 |
| `external_order_id` | 外部 Agent/采购 AI 订单 ID。 |
| `external_session_id` | 外部 Agent/采购 AI 会话 ID。 |

### purchase_supplier_ai_message

派发任务下的消息和事件快照表。

主要作用：

- 保存供应商、采购员、AI、系统事件的会话消息。
- 避免把大量消息记录塞进 `purchase_supplier_ai_dispatch` 主状态表。
- 支撑后续查看某个派发任务的沟通过程和状态变更轨迹。

关键字段：

| 字段 | 用途 |
| --- | --- |
| `dispatch_id` | 关联 `purchase_supplier_ai_dispatch.id`。 |
| `external_session_id` | 外部 Agent/采购 AI 会话 ID。 |
| `external_message_id` | 外部消息 ID。 |
| `event_type` | 事件类型，例如 `message`、`status_change`、`callback`、`snapshot`。 |
| `role` | 消息角色，例如 `supplier`、`procurement`、`ai`、`system`。 |
| `content` | 消息正文。 |
| `payload` | 原始事件载荷。 |
| `sequence_no` | 消息顺序号。 |
| `occurred_at` | 业务发生时间。 |

## 未修改的 ERP 原表

这些表本次不改结构，只通过新增表关联借用：

| 原表 | 原有功能 | 本次使用方式 |
| --- | --- | --- |
| `partner` | 供应商、客户、委外商等往来单位主数据。 | 用 `purchase_supplier_ai_dispatch.supplier_id` 关联供应商。 |
| `sys_user` | ERP 用户账号。已有 `partner_id` 绑定供应商。 | 供应商登录后按 `sys_user.partner_id` 查询自己名下派发任务。 |
| `purchase_request` | 采购申请主表。 | 可作为派发来源之一，`source_type = purchase_request`。 |
| `purchase_request_split_group` | 采购申请拆单组。 | 询价阶段优先按拆单组派发，`source_type = split_group`。 |
| `purchase_request_group_supplier_candidate` | 拆单组候选供应商池。 | 用于决定派发哪些供应商和派发顺序。 |
| `purchase_request_supplier_decision` | 供应商决策结果。 | 报价回 ERP 后，最终选择供应商仍写原决策流程。 |
| `purchase_order` | 采购订单主表。 | 正式接单阶段可作为派发来源，`source_type = purchase_order`。 |
| `purchase_order_detail` | 采购订单明细。 | 用于生成派发快照和后续跟单展示。 |
| `purchase_supplier_delivery` | 供应商发货主表。 | 接单后的发货、到货仍走 ERP 原流程。 |
| `purchase_supplier_delivery_detail` | 供应商发货明细。 | 用于跟单进度和到货状态展示。 |
| `sys_job` / `sys_job_log` | 定时任务和任务日志。 | 后续超时轮询、状态同步优先复用。 |
| `sys_notice` / `sys_notice_read` | 系统通知和已读记录。 | 后续站内通知优先复用。 |
| `sys_oper_log` | 操作日志。 | 后续供应商 AI 操作审计优先复用。 |

## 状态口径

询价阶段：

| stage | status | 含义 |
| --- | --- | --- |
| `quote` | `quote_pending` | 待询价/待供应商填写价格。 |
| `quote` | `quote_submitted` | 供应商已报价。 |
| `quote` | `quote_rejected` | 供应商拒绝报价。 |
| `quote` | `quote_expired` | 询价过期。 |
| `quote` | `quote_sent_to_erp` | 已提交 ERP 比价。 |
| `quote` | `quote_closed` | 询价关闭。 |

接单阶段：

| stage | status | 含义 |
| --- | --- | --- |
| `accept` | `accept_pending` | 待接单。 |
| `accept` | `accepted` | 已接单。 |
| `accept` | `rejected` | 已拒单。 |
| `accept` | `timeout` | 超时未响应。 |
| `accept` | `skipped` | 排队但未轮到。 |
| `accept` | `closed` | 已关闭。 |

## 查询方式

供应商查看自己名下任务：

```sql
SELECT *
FROM purchase_supplier_ai_dispatch
WHERE supplier_id = :current_partner_id
  AND is_deleted = 0
ORDER BY COALESCE(deadline_at, created_at) ASC;
```

采购侧查看某个 ERP 单据派发情况：

```sql
SELECT *
FROM purchase_supplier_ai_dispatch
WHERE source_type = :source_type
  AND source_id = :source_id
  AND is_deleted = 0
ORDER BY priority_index ASC, created_at ASC;
```

查看某个派发任务的消息：

```sql
SELECT *
FROM purchase_supplier_ai_message
WHERE dispatch_id = :dispatch_id
ORDER BY sequence_no ASC, created_at ASC;
```

## 已新增代码与脚本

| 文件 | 作用 |
| --- | --- |
| `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_ai_dispatch_do.py` | 新增两张表的 SQLAlchemy DO 模型。 |
| `ruoyi-fastapi-backend/sql/2026-06-05_purchase_supplier_ai_dispatch.sql` | 可直接执行的 PostgreSQL 建表脚本。 |
| `ruoyi-fastapi-backend/alembic/versions/20260605_01_purchase_supplier_ai_dispatch.py` | Alembic 迁移文件，使用幂等建表和建索引。 |
| `ruoyi-fastapi-backend/tests/test_purchase_supplier_ai_dispatch_sql.py` | 新增 SQL 脚本结构校验测试。 |

## 验证记录

已完成：

- 执行 `2026-06-05_purchase_supplier_ai_dispatch.sql` 到 `.env.dev` 目标库。
- 查询确认 `purchase_supplier_ai_dispatch`、`purchase_supplier_ai_message` 两张表存在。
- 查询确认新增索引存在：
  - `idx_ps_ai_dispatch_source`
  - `idx_ps_ai_dispatch_supplier_status`
  - `idx_ps_ai_dispatch_external_session`
  - `idx_ps_ai_dispatch_deadline`
  - `idx_ps_ai_message_dispatch_time`
  - `idx_ps_ai_message_external_session`
  - `idx_ps_ai_message_external_message`
- `purchase_supplier_ai_dispatch_do.py` 和 Alembic 迁移文件通过 Python 语法编译。
- `tests/test_purchase_supplier_ai_dispatch_sql.py` 使用 `unittest` 跑通。

未完成：

- 当前默认 Python 环境未安装 `pytest`，所以没有跑完整 pytest 测试套件。
- 本次未新增 DAO、Service、Controller，后续业务接口接入时再补。

## 回滚方式

如果需要回滚本次新增表，确认无业务数据依赖后执行：

```sql
DROP TABLE IF EXISTS public.purchase_supplier_ai_message;
DROP TABLE IF EXISTS public.purchase_supplier_ai_dispatch;
```

注意：回滚会删除供应商 AI 派发任务和消息数据，不能在已有真实业务数据后直接执行。
