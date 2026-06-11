# 角色入口、待办工作台和长期对话边界调整

## 背景

角色入口此前带 `roleResident` 参数进入 CAI_GOU 时，前端会自动调用角色常驻会话接口并跳转到会话页。这个行为把三件事混在了一起：

1. ERP 角色进入 Agent 系统后的功能划分。
2. 用于处理当前任务的待办工作台。
3. 用户主动新建、需要长期保存历史的角色对话。

这样会导致用户只是点开角色入口，就自动创建或打开一个长期常驻会话，后续待办、欢迎语、聊天历史和任务卡混在同一条 session 中，容易产生冗余信息。

## 调整原则

- 角色入口只负责完成本系统内的角色功能划分，不自动进入或创建常驻会话。
- 待办工作台承接 ERP 推送、当前待办和任务卡，目标是短生命周期；任务完成后应从待办列表移除。
- 长期对话必须由用户主动新建，保存对话历史，并带上当前角色上下文，让 Agent 按该角色职责调用能力。
- `roleResidentKey` 继续表示共享角色待办/常驻入口；个人长期会话使用 `roleContextKey / roleContextLabel / roleContextTitle`，避免被后端当作共享常驻会话授权。
- 真正“不记忆历史”的待办体系后续应落到统一 `agent_tasks / agent_task_events`，不要继续把待办状态塞进聊天消息历史。

## 本次代码调整

- `/chat?roleResident=...` 不再自动 `ensureRoleResidentSession` 并跳转。
- 管理员进入 `/chat` 不再预加载全部角色常驻会话。
- 供应商工作台首页只读取订单列表，不再为首页展示自动确保供应商常驻会话。
- 侧边栏固定展示“待办对话”和“新对话”，待办入口位于新会话入口上方。
- 侧边栏“会话”历史只展示用户主动新建并长期保存的对话；角色常驻/待办工作台 session 不再混入历史列表。
- 角色入口页拆成“待办工作台”和“长期对话”两条路径。
- 新建长期会话时可提交 `roleContextKey / roleContextLabel / roleContextTitle`。
- Agent system prompt 同时识别 `roleContextKey`，但会话所有权仍按普通个人会话校验。
- 会话页不再因为 URL 带 `roleResident` 且 session 失效就自动恢复到常驻会话。

## 后续待办

1. 新增统一待办表和 API：`agent_tasks`、`agent_task_events`、`GET /api/tasks`、`POST /api/tasks/{id}/submit`。
2. 把供应商订单、采购员拆单任务、报价提醒、审批待办统一投影到任务表。
3. 待办工作台从任务 API 渲染，不依赖 session `messages` 做主状态。
4. 完成任务后写审计事件并从 pending 列表移除，只保留必要审计，不保留冗余聊天历史。
5. 长期会话继续走 `agent_sessions + session_events`，用于用户主动发起的角色对话和可追溯历史。
