# Agent 项目流程架构说明书

最后更新：2026-06-12

本文是后续开发新功能时优先查看的长期说明。事件文档记录“某次为什么改”，本文记录“现在系统应该怎样工作”。每次涉及流程、角色、权限、事件、任务卡、状态机或 ERP 边界的改动，都应同步更新本文。

## 1. 项目定位

Agent 是深度内嵌在 ERP 系统内的采购 AI 对话协同系统，不是独立门户，也不是 ERP 主系统。

ERP 及 ERP 数据库是账号、组织、角色、供应商身份、采购主数据、业务单据和审批状态的权威来源。ERP 负责登录验证、账户管理、组织部门、权限角色、上传、请购、审批、拆单、比价、订单、到货、入库等主业务状态。Agent 负责把 ERP 的稳定触发点投射成对话任务、角色常驻会话、供应商询价/报价/接单任务卡、事件重放和回调 ERP。

Agent 的主要价值是把复杂的 ERP 操作流程放进对话框内，以更简洁、友好、按角色聚焦的形式让用户交互。AI 实际调用的是 ERP 现有接口，完成的是 ERP 现有流程；它可以识别意图、整理参数、解释结果和组织任务卡，但不应发明绕开 ERP 的新业务流程，也不应替代 ERP 对业务单据、权限和状态的权威判断。

Agent 本地数据库只保存 Agent 协同层需要的运行数据，例如会话、事件、任务卡快照、供应商协同任务投影、outbox 和本地开发兼容数据。正式架构中，Agent 本地数据库不负责登录验证、账户生命周期管理、组织架构管理或 ERP 主业务数据归属判断。

当前一句话架构口径：

```text
ERP 传入角色 key / token / handoff
  -> Agent 前端路由加载对应角色工作台、长期对话或待办入口
  -> Agent 后端按 ERP 身份解析 activeRole
  -> role_profiles 裁剪 prompt、skills、前端能力和 action 枚举
  -> 多套任务流投射任务卡、写会话事件、驱动供应商协同和 outbox
  -> ERP 继续作为业务权限、单据状态和最终写入的权威系统
```

这里的“以 ERP 传入角色 key 为准”指入口和角色上下文以 ERP 菜单或宿主页传入的 `roleResident / aiRole / roleKey` 为主要选择来源；它不能单独作为权限凭证。正式权限仍必须结合 ERP token 或 handoff，经 ERP `/getInfo` 得到的 `roleKeys / partnerId / permissions / dept / site` 校验，并由 ERP 服务端对写操作做最终鉴权。

当前主线是：

```text
ERP 权威流程
  -> Agent 入站任务
  -> 角色常驻会话/任务卡
  -> 供应商协同
  -> Agent outbox 回 ERP
```

不要恢复旧的“Agent 独立登录并主动编排 ERP 全流程上传、审批、拆单、订单生成”的临时 demo 方向。

## 2. 代码边界

| 区域 | 路径 | 职责 |
|---|---|---|
| 后端入口 | `backend/app/main.py` | FastAPI 应用、路由注册、后台 worker |
| ERP 身份和角色映射 | `backend/app/dependencies.py`、`backend/app/erp_identity.py` | 解析 ERP token/handoff、生成 `ErpUserContext`、映射可进入的角色工作台 |
| 角色画像和 skills | `backend/app/agent/role_profiles.py`、`backend/app/agent/skills/registry.py` | 每个角色独立的 prompt、allowed skills、前端能力、主动话题和 action 枚举 |
| 会话和事件 | `backend/app/services/session_state.py`、`backend/app/services/event_store.py` | 会话 state、常驻会话、SSE 事件日志 |
| 采购订单状态 | `backend/app/services/procurement_orders.py` | 询价、报价、ERP award、接单、超时、outbox |
| 采购员前置任务 | `backend/app/services/buyer_procurement_tasks.py` | 采购主管审批后的任务投射、固定拆单分组地区确认、发布询价 |
| 外部入站 | `backend/app/routers/external_procurement.py`、`backend/app/routers/buyer_procurement_tasks.py` | ERP 推 Agent 的系统接口 |
| 采购前端 | `frontend/src/components/SessionConversation.tsx`、`SupplierOrderSessionPanel.tsx` | 任务卡、报价卡、供应商订单卡 |
| 前端角色入口和路由 | `frontend/src/app/chat/page.tsx`、`frontend/src/app/session/[id]/page.tsx` | 根据 ERP 传入角色 key 加载工作台、长期对话、待办和事件重放 |
| 前端 API 和代理 | `frontend/src/lib/api.ts`、`frontend/src/app/api/procurement-agent/[...path]/route.ts` | 前端调用后端的类型方法、ERP token/handoff 透传和同域代理 |
| 文档 | `docs/reference`、`docs/events` | 长期参考和事件记录 |

## 3. 角色与会话

当前各角色能力以 [ROLE_CAPABILITY_MATRIX.md](ROLE_CAPABILITY_MATRIX.md) 为准。新增、暂停或删除角色能力时，必须同步更新该矩阵。

### 3.1 权限原则

- ERP token 和 ERP 数据库中的 `roleKeys / partnerId / permissions / dept / site` 是正式联动中的身份和角色来源。
- ERP 传入的 `roleResident / aiRole / roleKey` 是前端入口和 activeRole 选择依据，不能脱离 ERP token 或 handoff 单独作为权限凭证。
- Agent 不作为正式账号中心，不维护生产账户、手机号、邮箱、部门和角色的权威状态。
- Agent 本地角色只用于开发、调试和兼容历史页面；不能用来替代 ERP 登录态判断正式权限。
- LLM 不决定权限，只能整理意图和参数。
- 写操作必须由后端接口和 ERP 服务端再次鉴权。

### 3.2 登录和嵌入原则

- 正式使用时，用户从 ERP 登录，Agent 作为 ERP 内嵌页面或嵌入式工作台打开。
- Agent 通过 ERP token 调 ERP `/getInfo` 获取当前用户身份，不应要求用户在 Agent 内重新注册或维护账号。
- 供应商身份以 ERP `partnerId` 和 ERP 供应商主数据为权威；本地 `supplierAuthUserId` 只能作为开发兼容或事件推送辅助字段。
- 本地 `/login`、`/register`、用户角色修改和本地测试账号只用于开发环境、接口级调试、历史兼容和无 ERP 环境时的临时验收。
- 当 ERP 身份和 Agent 本地身份同时存在时，必须优先采用 ERP token 身份。

### 3.2.1 ERP 融合部署口径

Agent 不应整体搬进 `ruoyi-fastapi-backend` 作为普通后端模块。推荐融合形态是：

- ERP 总仓库保留 `ruoyi-fastapi-backend`、`ruoyi-fastapi-frontend` 和 Agent 子应用的清晰边界。
- ERP 前端负责菜单、角色入口和 iframe/子应用宿主页；ERP 后端负责登录、角色、权限、主业务接口和必要的反向代理/短期 handoff。
- Agent 作为采购 AI 协同子应用独立运行，正式部署时通过 ERP 同域路径挂载，例如 `/ai/agent/*` 和 `/api/procurement-agent/*`。
- URL 中的 `embedded / roleResident / roleTitle / roleLabel` 只用于入口展示和角色工作台选择，不能作为身份或权限凭证。
- ERP 嵌入态下，前端业务动作必须等待 ERP token 或服务端 handoff 验证成功；无凭据时最多展示角色入口，不允许创建会话、打开待办、上传料单或触发采购写操作。
- 新窗口打开应优先打开 ERP 宿主页，由宿主页向 Agent 投递身份，不要把 ERP token 拼进 Agent URL。

完整融合部署链路：

1. ERP 前端进入 `/ai/procurement-conversation/*` 包装页。
2. ERP 后端 `POST /ai/procurement-conversation/handoff` 基于当前登录用户签发短期 HMAC handoff。
3. ERP 包装页通过 iframe URL `handoff=` 和 `postMessage` 把 handoff 传给 Agent；ERP token 仅作为兼容旧调用的过渡凭据，不再写入 URL。
4. Agent 前端对 `/api/procurement-agent/*` 请求优先携带 `x-procurement-token`，没有 ERP token 时携带 `x-procurement-handoff`。
5. Agent 后端验证 `x-procurement-handoff` 后生成 `ErpUserContext`，后续会话归属、角色常驻入口和工作台权限仍按 ERP 身份字段判断。

同域合并部署推荐环境变量：

| 变量 | 所属 | 说明 |
|---|---|---|
| `PROCUREMENT_AI_HANDOFF_SECRET` | ERP + Agent | handoff HMAC 共享密钥，生产必须使用强随机值 |
| `PROCUREMENT_AI_BASE_URL` | ERP 后端 | Agent 后端上游地址，例如 `http://127.0.0.1:19080` |
| `PROCUREMENT_AI_WEB_URL` | ERP 后端 | Agent 前端上游地址，例如 `http://127.0.0.1:19081` |
| `PROCUREMENT_AI_WEB_BASE_PATH` | ERP 后端 + Agent 前端 | 正式同域挂载路径，例如 `/ai/agent` |
| `VITE_AGENT_WEB_URL` | ERP 前端 | 用户浏览器访问的 Agent 地址；同域时设为 `/ai/agent` |
| `NEXT_PUBLIC_BASE_PATH` | Agent 前端 | Next.js basePath；同域时与 `/ai/agent` 保持一致 |

### 3.3 角色入口、待办工作台和长期对话

| 角色 | 入口规则 |
|---|---|
| 超级管理员 | 通过 ERP AI 管理菜单进入指定角色工作台，但 Agent 不自动创建或打开该角色常驻会话 |
| 普通非供应商角色 | 进入自己的角色工作台，看到该角色可用待办入口和长期新建对话入口 |
| 采购员 `buyer` | 当前真实接入采购任务、报价提醒、截单比价，待办处理和长期聊天分开 |
| 供应商 `supplier` | 首页读取供应商当前订单；只有点击订单处理或进入待办工作台时才打开对应任务入口 |
| 仓库人员 `warehouse_user` | 作为仓库查库角色入口开放；只处理库存/模具/零件查询上下文，不处理设计上传、钢料料单上传或采购申请生成 |

当前非供应商角色入口通过 ERP query 表达，例如 `/chat?embedded=erp&roleResident=purchase_manager&roleTitle=采购主管AI对话`。Agent 只用该参数完成角色工作台划分，不因打开入口自动 `ensureRoleResidentSession`。用户需要处理当前任务时，显式点击待办工作台入口；用户需要长期对话时，从输入框新建普通 session，并写入 `roleContextKey / roleContextLabel / roleContextTitle` 作为个人长期会话的角色上下文。

`roleResidentKey` 只表示共享角色待办/常驻入口；个人长期会话不要复用它做权限语义，避免把长期聊天误判成共享角色会话。长期对话使用 `roleContextKey` 注入 Agent 职责上下文，所有权仍按创建用户校验。真正“不记忆历史、处理完就消失”的待办体系应落到统一 `agent_tasks / agent_task_events`，而不是继续依赖 `agent_sessions.state.messages`。

角色不拆成多套独立 Agent 页面。Agent 保持一个通用对话框和统一富消息渲染，角色差异体现在 ERP 边栏入口 query、待办工作台、长期会话角色上下文、任务卡、权限校验和 LLM system prompt 中。AI 回复必须按当前角色职责组织内容。

完整路由加载链路是：

1. ERP 菜单、宿主页或 iframe 传入 `embedded`、角色 key、角色标题，以及 token 或 handoff。
2. Agent 前端 `/chat` 根据角色 key 展示对应角色工作台，读取 `/api/auth/erp-context` 获取当前 ERP 身份和可用角色。
3. 用户进入待办时打开角色常驻会话；用户新建长期对话时创建个人 session，并写入 `roleContextKey`。
4. `/session/{id}` 水合会话 state 和 `session_events`，必要时用路由角色 key 更新 `activeRole`。
5. 后端 `AgentService` 按 activeRole 注入角色 prompt、裁剪 skills 和 action 枚举，再处理普通对话或任务流。

### 3.4 Agent 角色画像、activeRole 和工具隔离

Agent 侧角色画像集中维护在 `backend/app/agent/role_profiles.py`。新增或扩展角色时，优先在这里声明：

- canonical role key 和历史别名。
- 角色职责、权限边界和 system prompt 片段。
- 前端 `capabilities` 与 `workbenchLayout`。
- 当前角色允许使用的 skills。
- 系统可主动投射到该角色会话的 `proactiveTopics`。

前端角色工作台映射维护在 `frontend/src/lib/roleProfiles.ts`。后端画像里的 `workbenchLayout` 不是展示文案，而是界面布局键：入口页用它决定角色工作台分栏、功能标签、按钮语义和输入框占位；会话页用它显示当前 activeRole 的上下文条，并控制设计上传、审批、采购任务、供应商订单等功能是否出现。新增角色画像时，必须同步检查这个前端映射是否已有布局定义和兜底能力。

运行时每轮消息只解析一个 `activeRole`。来源优先级是会话状态里的 `activeRole / roleResidentKey / roleContextKey / agent_profile`，其次才是当前 actor 的兼容角色。多角色用户不能让模型同时混合多个角色；从 ERP 入口、任务卡或长期会话状态显式决定当前角色。

LLM skill router 必须按 `activeRole` 裁剪 tools。采购 action 的单一工具也要按角色缩小 action 枚举，例如供应商只暴露 `supplier_reply / supplier_exception / followup_status`，采购人员只暴露询价、报价结果、award 和跟单相关 action。即使 LLM 或 fallback 误判跨角色 skill，AgentService 也必须在执行前按角色画像再次拦截。

`activeRole` 只负责模板、工具白名单、前端功能显示和审计，不负责最终业务授权。采购写操作仍必须读取 ERP `/getInfo`，用 `roleKeys` 做本地软校验，并由 ERP 服务端按 token、角色、供应商绑定、部门/站点和单据归属做最终鉴权。

因此当前不是“多套 Agent 实例”，而是一套前后端 Agent 运行时，按 ERP 入口和会话状态切换 activeRole。每个角色拥有独立的 prompt、skills 白名单、前端能力和任务卡入口；多套业务任务流共享同一套会话、事件、SSE、LLM、outbox 和 ERP 鉴权基础设施。

系统主动发起角色内部对话时，也必须先落到角色模板。后端统一通过 `role_proactive_messages` 写入角色常驻会话，状态里包含 `activeRole / roleProfile / roleCapabilities / allowedSkills / proactiveTopics`，事件同时发 `message.assistant.created` 和 `workflow.role.proactive_message_created`。ERP 或后台任务可调用：

```http
POST /api/external/role-messages
```

基础字段是 `roleKey / topic / content / payload`。非供应商角色投射到共享角色常驻会话；供应商角色必须指定 `targetAuthUserId`，只投射到该供应商自己的常驻会话。既有采购推送仍保留领域事件，例如 `workflow.supplier.order_received`，但新增统一 role proactive 事件供前端和后续回放使用。

## 4. 当前采购主流程

### 4.1 采购主管审批后投射给采购员

ERP 在采购主管审批通过后，可以调用：

```http
POST /api/external/procurement-intake-tasks
```

该入口是 `origin/lzm` 中“设计上传 -> 设计主管审批 -> 采购主管审批”之后接入 Agent 的标准落点。上传和审批仍由 ERP 做权威处理；Agent 只接收审批通过后的稳定任务包，并投射给采购员。

入站 payload 会做规范化：

- `requestKey` 优先作为幂等键；如果没有顶层字段，可从 `taskKey / approvalKey / businessKey / idempotencyKey / requestId / externalRequestId / externalOrderId / orderNo / requestNo` 推导。
- `approvalResult / purchaseApproval / purchaseRequest / designImport / payload` 等嵌套对象会展开补齐顶层字段。
- `details/items/materials/rows/previewRows/detailList` 会转成采购员任务明细。
- `suppliers/candidateSuppliers/supplierList` 会转成系统候选供应商，供 ERP 路由和询价任务使用，不由采购员在拆单卡手选。
- `splitGroups/groups/dispatchGroups` 会转成任务卡里的固定拆单分组。

同一 `requestKey` 重复推送只更新同一张采购员任务卡，并写入 `workflow.buyer.procurement_task_updated`，避免采购主管审批结果重试或 ERP 补充字段时产生重复任务。

Agent 会把任务写入采购员常驻会话：

- `agent_sessions.state.buyer_procurement_tasks`
- `session_events.payload`
- 事件：`workflow.buyer.procurement_intake_received`

采购员在任务卡里确认：

- 固定拆单分组不允许在 Agent 侧合并或重拆
- 每个拆单分组选择收货地区
- 发布询价

发布接口：

```http
POST /api/procurement/buyer-tasks/{taskId}/publish-inquiry
```

发布后复用现有供应商询价链路，生成采购订单和供应商任务。

### 4.2 ERP 直接推送拆单后询价

如果 ERP 已经完成拆单和供应商候选范围，也可以直接调用：

```http
POST /api/external/procurement-orders
```

该接口会同步创建订单和供应商任务：

- 订单：`business_stage=quote`，`status=quote_collecting`
- 供应商任务：询价阶段候选供应商为 `published`
- 供应商常驻事件：`workflow.supplier.order_received`

### 4.3 报价、截单、ERP 比价

供应商提交报价后：

- 供应商任务变为 `quoted`
- 订单通常变为 `awaiting_backend_order`
- 采购员常驻会话收到报价提醒：`workflow.buyer.quote_received`

报价不会立即提交 ERP。提交 ERP 有两种方式：

1. 采购员主动截单：`POST /api/procurement/purchase-orders/{orderId}/submit-quotes`
2. 询价窗口到期，后台 worker 自动提交已有报价

提交后创建 outbox：`quote_results_submitted`，由 worker 投递到 ERP。

### 4.4 ERP award 后正式接单

ERP 比价选定供应商后调用：

```http
POST /api/external/procurement-orders/{agentOrderId}/award
```

Agent 将订单切换到正式接单阶段：

- 订单：`business_stage=purchase`，`status=awaiting_supplier_acceptance`
- 第一家供应商：`published`
- 其他供应商：`queued`

第一家拒单或超时后，后台状态逻辑自动发布下一家。供应商正式接单后：

- 订单变为 `accepted`
- 未使用的供应商任务关闭
- 创建跟单任务
- 创建 `supplier_order_accepted` outbox 回调 ERP

## 5. 状态机口径

当前不是独立状态机引擎，而是 `ProcurementOrderService` 中按事件触发的状态流转函数。

关键状态：

| 对象 | 状态 |
|---|---|
| 采购员任务 | `pending_split` -> `inquiry_published` |
| 询价订单 | `quote_collecting` -> `awaiting_backend_order` -> `quote_submitted_to_erp` |
| 无报价到期 | `quote_expired` |
| 供应商报价任务 | `published` -> `quoted` -> `submitted_to_erp` |
| 正式接单订单 | `awaiting_supplier_acceptance` -> `accepted` / `no_supplier_accepted` |
| 正式接单供应商任务 | `published` / `queued` -> `accepted` / `rejected` / `timeout_pending_backend_decision` / `closed` |

采购链路必须保持两阶段：

1. 询价/报价收集
2. ERP award 后正式接单确认

不要把“供应商报价”当成“供应商正式接单”。

## 6. 事件和重放

富消息和任务卡必须能从后端恢复，不能只依赖前端内存。

当前持久化来源：

- `session_events.payload`：富消息和 workflow 事件主日志
- `agent_sessions.state`：常驻会话兜底快照

新增任务卡时必须定义：

- 事件类型
- payload schema
- 前端渲染方式
- 后端完成/取消后的持久化事件
- 刷新、重启后的重放验收方式

建议每次改任务卡做三段验收：

1. 发送或触发后实时显示正确。
2. 浏览器刷新后仍正确。
3. 重启后端和前端后，重新打开同一会话仍正确。

## 7. 后台 worker 和 outbox

后端启动时默认启用采购后台 worker：

- `PROCUREMENT_WORKER_ENABLED=true`
- `PROCUREMENT_WORKER_INTERVAL_SECONDS=30`

worker 负责：

- 到期询价处理
- 正式接单超时
- 跟单任务
- outbox 投递和重试

所有回 ERP 的事件先进入 `external_callback_outbox`，再由 worker 投递。只看接口 200 不够，联调时必须查 outbox 的 `event_type/callback_path/status/attempts/last_error`。

## 8. 前端任务卡

当前主要任务卡：

| 卡片 | 文件 | 用途 |
|---|---|---|
| 采购员拆单地区卡 | `SessionConversation.tsx` | 展示固定拆单分组、为每组选择收货地区、发布询价 |
| 采购员报价提醒卡 | `SessionConversation.tsx` | 查看供应商报价详情、截单比价 |
| 供应商订单卡 | `SupplierOrderSessionPanel.tsx` | 报价、正式接单、拒单、异常上报 |
| 通用交互卡 | `AiRichMessage.tsx` | 渲染 assistant interaction payload |

新增卡片时优先复用现有 workflow 样式和 API 类型，不要只在前端硬编码临时状态。

## 9. 新功能开发流程

新增一个业务能力时，按以下顺序做：

1. 明确 ERP 权威状态和 Agent 协同边界。
2. 明确角色：谁能看、谁能操作、超级管理员是否只读或代看。
3. 明确任务归属：角色常驻会话、供应商身份、具体订单或未来 `agent_tasks`。
4. 定义事件类型和 payload。
5. 定义后端 state 持久化和重放兜底。
6. 定义前端任务卡。
7. 定义完成/取消/失败后的状态流转。
8. 定义 outbox 或 ERP 回调契约。
9. 做正向测试和反向权限测试。
10. 更新本文、相关 API 文档和 `docs/events/YYYY-MM-DD-*.md`。

## 10. 文档维护规则

| 文档类型 | 目录 | 何时更新 |
|---|---|---|
| 总体流程架构 | `docs/reference/PROJECT_FLOW_ARCHITECTURE.md` | 流程、角色、状态机、事件、任务卡边界变化时 |
| 角色能力矩阵 | `docs/reference/ROLE_CAPABILITY_MATRIX.md` | 角色入口、权限、skill、任务卡、错误展示边界变化时 |
| API 长期参考 | `docs/reference/api` | 接口路径、字段、状态、回调契约变化时 |
| 事件记录 | `docs/events/YYYY-MM-DD` | 某次分析、决策、实施、验证完成后 |
| 历史归档 | `docs/archive` | 旧方向废弃但需要保留上下文时 |

每次改动后的说明至少包含：

- 为了什么改动
- 决定的方法是什么
- 改动涉及的范围
- 验证结果

## 11. 当前最新改动摘要

- 2026-06-12：同步 Agent 架构口径，明确以 ERP 传入角色 key 驱动前端路由和 activeRole，以角色画像隔离 prompt/skills，并由多套任务流协调 ERP。
- 2026-06-09：新增采购员拆单任务投影，ERP 可在采购主管审批后推送 `procurement-intake-tasks` 到采购员常驻会话。
- 2026-06-09：新增采购员任务卡，可合并/按当前分组、选择供应商并发布询价。
- 2026-06-09：ERP AI 管理菜单改为不同入口显式指定 `roleResident`，超级管理员可自由从 ERP 入口打开采购员、采购主管、设计主管等角色对话；Agent 不自动读取所有角色会话。
- 2026-06-09：非供应商角色默认常驻会话引入 `roleResidentKey`；ERP admin 可打开显式指定角色，普通角色不能互看；供应商除外。
- 2026-06-08：供应商询价、报价、ERP award、正式接单、跟单异常完成 Agent 接口级闭环。
