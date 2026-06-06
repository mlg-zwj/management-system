# Agent 合并 ERP 原有数据库表复用清单

本文确认 Agent/CAI_GOU 采购协同能力合并进 ERP 时，优先复用 ERP 原有数据库表，避免改动原采购主表。新增表只承担 Agent 旁路状态和消息，不替代 ERP 主数据、采购申请、采购订单和权限体系。

## 合并口径

- ERP 继续作为主控系统，负责主数据、审批、正式采购申请、正式采购订单、入库和异常闭环。
- Agent 只承接供应商 AI 协同：订单派发到供应商名下、询价/报价、待接单/接单/拒单、超时、跟单提醒、会话消息。
- 订单一旦派发给供应商，就新增一条 `purchase_supplier_ai_dispatch` 记录；后续状态都在这条派发记录上流转。
- 第一版尽量不改 ERP 原表字段，通过 `source_type + source_id + supplier_id` 关联 ERP 原表。

## 需要新增的旁路表

| 表名 | 用途 | 与原表关系 |
| --- | --- | --- |
| `purchase_supplier_ai_dispatch` | 核心派发表。一条记录表示某个 ERP 订单/拆单组派发给某个供应商后的生命周期状态。 | 通过 `source_type/source_id/source_no` 关联 `purchase_order`、`purchase_request_split_group`、`purchase_request`；通过 `supplier_id` 关联 `partner`。 |
| `purchase_supplier_ai_message` | 派发任务下的会话消息和事件快照，保存供应商、采购员、AI、系统事件。 | 通过 `dispatch_id` 关联 `purchase_supplier_ai_dispatch`；不把消息堆进 ERP 原业务表。 |

## 完全借用的原有表

| 原表 | 原有功能 | Agent 使用方式 | 是否改表 |
| --- | --- | --- | --- |
| `partner` | 往来单位/供应商主数据，包含 `partner_code`、`partner_name`、类别、区域、联系人、电话、付款条件、优先级等。 | 作为供应商唯一主数据来源。Agent 不再迁入 CAI_GOU 的 `procurement_suppliers`；派发表记录 `supplier_id/supplier_code/supplier_name` 快照。 | 不改 |
| `sys_user` | ERP 用户账号表，已有 `partner_id`、`partner_name` 绑定供应商。 | 作为供应商登录账号来源。供应商登录后按 `sys_user.partner_id` 查询自己名下的 `purchase_supplier_ai_dispatch`。 | 不改 |
| `sys_role` | ERP 角色表，包含角色权限标识。 | 复用供应商角色，如 `supplier`、`entrust_supplier_user`；用于判断供应商端菜单和接口权限。 | 不改 |
| `sys_user_role` | 用户与角色绑定表。 | 复用供应商账号角色授权，不新建 CAI_GOU 的认证表。 | 不改 |
| `sys_menu` | 菜单和权限表。 | 新增 Agent 供应商协同菜单和权限点时继续写这里。 | 不改结构，只加菜单数据 |
| `sys_dict_type` / `sys_dict_data` | 字典类型和字典数据。 | 可登记派发阶段、状态、拒绝原因、超时原因等显示字典；前端状态文案从字典或固定枚举映射。 | 不改结构，只加字典数据 |
| `sys_job` / `sys_job_log` | 定时任务调度和执行日志。 | 复用做报价超时扫描、待接单超时扫描、跟单轮询，不第一版新建 Agent task 表。 | 不改 |
| `sys_notice` / `sys_notice_read` | 通知公告和已读记录。 | 复用 ERP 消息中心通知采购员、供应商或管理端；Agent 事件只产生业务通知，不自建通知系统。 | 不改 |
| `wf_todo_task` | 工作流待办任务表。 | 需要人工决策时生成待办，例如供应商拒单后采购员选择下一供应商、报价汇总后提交比价。 | 不改 |
| `sys_oper_log` | 普通操作日志。 | 记录接口操作、派发、状态变更等普通审计；高频 AI 消息不写这里。 | 不改 |
| `sys_logininfor` | 登录日志。 | 继续记录供应商账号登录，不迁入 CAI_GOU 的 auth 登录表。 | 不改 |

## 采购主流程原表复用

| 原表 | 原有功能 | Agent 使用方式 | 是否改表 |
| --- | --- | --- | --- |
| `purchase_request` | 采购申请主表，保存申请单、审批状态、当前阶段、阶段快照、来源信息。 | `source_type = purchase_request` 时作为派发来源；Agent 只读申请头信息和状态，不把供应商 AI 状态写入本表。 | 第一版不改 |
| `purchase_request_detail` | 采购申请明细，包含物料、规格、数量、单价、供应商选择字段、入库/下单数量。 | 生成派发 `payload` 的明细来源；报价确认后按 ERP 规则回写最终价格、供应商等正式字段。 | 第一版不改 |
| `purchase_request_split_group` | 采购申请拆单分组，包含分组号、品类、供应商、收货点、阶段快照、决策价格、生成订单号。 | `source_type = split_group` 时作为派发来源；批量询价按同一个 `group_id` 下多条 dispatch 聚合。 | 第一版不改 |
| `purchase_request_split_group_detail` | 拆单分组明细，保存分组数量、物料快照、匹配原因、价格快照。 | 生成供应商报价明细；供应商提交报价后先写 dispatch 的 `reply`，确认后再按 ERP 决策流程更新正式价格。 | 第一版不改 |
| `purchase_request_group_supplier_candidate` | 拆单组候选供应商池，保存候选供应商、排名、价格/交期/质量评分、匹配原因。 | Agent 派发供应商优先从此表读取；`priority_index` 可来自 `rank_no`。派发状态不写回候选表，写入 dispatch。 | 不改 |
| `purchase_request_supplier_decision` | 采购申请供应商决策记录，保存最终选择、候选来源、分数、确认人。 | Agent 报价完成后，ERP 侧人工或规则决策仍写此表；Agent 只提供报价和供应商回复证据。 | 不改 |
| `purchase_order` | 正式采购订单主表，保存订单号、供应商、收货方式、金额、供应商接单状态、预计到货日期等。 | `source_type = purchase_order` 时作为派发来源；正式接单结果可在 ERP 确认后回写 `supplier_confirm_status` 等原字段。 | 第一版不改 |
| `purchase_order_detail` | 正式采购订单明细，保存物料、数量、单价、供应商完成度、延期信息。 | 生成供应商接单/跟单 payload；供应商跟单结果确认后可回写进度、预计完成时间、延期标记等正式字段。 | 第一版不改 |

## 供应商选择和收货配置复用

| 原表 | 原有功能 | Agent 使用方式 | 是否改表 |
| --- | --- | --- | --- |
| `supplier_split_category_config` | 供应商与拆单品类配置，含启用状态和优先级。 | 补充 `purchase_request_group_supplier_candidate` 的来源；无候选供应商时可按品类查可派发供应商。 | 不改 |
| `supplier_receive_site_priority` | 供应商在不同收货点的优先级配置。 | 派发排序时结合收货点优先级，生成 `dispatch.priority_index` 或排序理由。 | 不改 |
| `material_supplier` | 物料和供应商关系表，含默认供应商。 | 如果拆单候选不足，可作为物料维度供应商兜底来源。 | 不改 |
| `material` | 物料主数据，含默认供应商字段。 | 生成派发 payload 的物料信息；可作为供应商兜底匹配依据。 | 不改 |

## 到货、异常和跟单复用

| 原表 | 原有功能 | Agent 使用方式 | 是否改表 |
| --- | --- | --- | --- |
| `purchase_supplier_delivery` | 供应商发货单主表，保存发货数量、到货数量、物流、收货点快照、到货状态。 | 供应商接单后的发货/到货仍走 ERP 原流程；Agent 跟单只推送提醒或读取状态。 | 不改 |
| `purchase_supplier_delivery_detail` | 供应商发货明细。 | 用于到货确认、入库联动和跟单进度展示。 | 不改 |
| `purchase_supplier_delivery_exception` | 供应商发货异常/退货数量记录。 | CAI_GOU 的订单异常不单独迁表；延期、缺件、破损等供应商异常映射到此表或相关业务处理。 | 不改 |
| `purchase_supplier_delivery_change_log` | 供应商发货单修改审计。 | 发货信息变更仍由 ERP 原服务写入；Agent 不重复记录。 | 不改 |
| `material_inbound` / `material_inbound_detail` | 物料入库单和入库明细。 | 跟单闭环时读取入库状态；供应商发货到货后由 ERP 入库流程更新。 | 不改 |

## Agent/AI 原有表复用或桥接

| 原表 | 原有功能 | Agent 使用方式 | 是否改表 |
| --- | --- | --- | --- |
| `ai_models` | AI 模型配置表。 | Agent 可复用 ERP 模型配置，避免单独维护 LLM provider/model。 | 不改 |
| `ai_chat_config` | 用户 AI 对话配置。 | 可作为 ERP 内部 AI 助手配置来源；供应商派发状态不依赖它。 | 不改 |
| `ai_skills` | AI 技能定义。 | 合并后采购协同能力可登记为技能或工具入口，供 ERP AI 助手调用。 | 不改 |
| `ai_skill_tool` | AI 技能工具绑定。 | 需要让 ERP AI 助手调用派发、报价汇总、跟单查询时，可登记工具。 | 不改 |
| `ai_chat_session` | ERP 原 AI 对话会话表。 | 可用于 ERP 内部 AI 助手普通聊天；不作为供应商订单任务状态权威。 | 不改 |
| `ai_chat_message` | ERP 原 AI 对话消息表。 | 可用于内部聊天历史；供应商订单派发消息优先写新增 `purchase_supplier_ai_message`。 | 不改 |
| `purchase_supplier_ai_conversation` | 当前库内已有的采购供应商 AI 会话绑定表。 | 调整后纳入正式模型/迁移；用于绑定 dispatch 和外部/本地会话 ID。 | 调整后借用 |
| `purchase_supplier_ai_conversation_index` | 当前库内已有的采购供应商 AI 会话索引表。 | 调整后纳入正式模型/迁移；用于会话列表、未读数、最后消息预览。 | 调整后借用 |

## 不再迁入的 CAI_GOU 表

| CAI_GOU 表 | 不迁原因 | ERP 替代方案 |
| --- | --- | --- |
| `users` / `auth_users` | ERP 已有完整用户、角色、登录体系。 | 用 `sys_user`、`sys_role`、`sys_user_role`。 |
| `procurement_suppliers` | ERP 已有供应商主数据。 | 用 `partner`，按 `partner_code` 做唯一映射。 |
| `procurement_supplier_inquiries` | 询价不再单独做主表。 | 用 `purchase_supplier_ai_dispatch.stage = quote` 表达。 |
| `procurement_purchase_orders` | ERP 已有正式采购订单。 | 用 `purchase_order`，Agent 只建 dispatch 旁路状态。 |
| `procurement_order_suppliers` | 语义保留，但不原名迁入。 | 收敛为 `purchase_supplier_ai_dispatch`。 |
| `procurement_order_exceptions` | ERP 已有供应商发货异常和延期字段。 | 映射到 `purchase_supplier_delivery_exception` 或 `purchase_order_detail` 延期字段。 |
| `external_callback_outbox` | 第一版不做独立可靠投递队列。 | 先复用 `sys_job` 扫描 dispatch 状态；需要生产级重试时再新增专用 outbox。 |
| `procurement_followup_tasks` | 第一版不单独建任务表。 | 复用 `sys_job`，任务状态可从 dispatch 聚合。 |

## 关键关联方式

`purchase_supplier_ai_dispatch` 推荐保留这些关联字段，保证不改 ERP 原表也能查询：

```text
source_type     -- purchase_order / split_group / purchase_request
source_id       -- ERP 原表主键
source_no       -- 订单号/拆单组号/申请号
supplier_id     -- partner.id
supplier_code   -- partner.partner_code 快照
supplier_name   -- partner.partner_name 快照
stage           -- quote / accept / followup
status          -- quote_pending / quote_submitted / accept_pending / accepted / rejected / timeout / closed
payload         -- 派发给供应商的订单快照
reply           -- 供应商最新报价、拒绝原因、接单回复
priority_index  -- 派发顺序
deadline_at
published_at
replied_at
closed_at
closed_reason
external_order_id
external_session_id
```

供应商端查询方式：

```sql
SELECT *
FROM purchase_supplier_ai_dispatch
WHERE supplier_id = :current_partner_id
  AND is_deleted = 0
ORDER BY updated_at DESC;
```

采购端按订单查询方式：

```sql
SELECT *
FROM purchase_supplier_ai_dispatch
WHERE source_type = 'purchase_order'
  AND source_id = :purchase_order_id
  AND is_deleted = 0
ORDER BY priority_index, created_at;
```

## 执行顺序建议

1. 新建 `purchase_supplier_ai_dispatch` 和 `purchase_supplier_ai_message`。
2. 给 `purchase_supplier_ai_conversation`、`purchase_supplier_ai_conversation_index` 补 SQLAlchemy DO、DAO 和迁移管理。
3. 只读接入 `partner`、`sys_user`、`purchase_order`、`purchase_request_split_group`、`purchase_request_group_supplier_candidate`。
4. 供应商端页面先只查 dispatch，不直接查 ERP 订单表。
5. 报价/接单确认后，再由 ERP 服务按原业务规则回写正式采购表。

