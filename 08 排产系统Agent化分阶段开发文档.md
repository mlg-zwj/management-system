# 排产系统接入排产人员 AI 对话分阶段开发文档

本文用于指导 Agent 项目组把局域网排产系统能力接入 `management-system` 的“排产人员AI对话”。

本方案明确一条原则：所有排产交互统一从 `management-system` 的排产人员常驻会话进入，不使用 `mold-scheduling` 自带 AI 助手，也不通过浏览器自动点击排产页面完成业务动作。

排产系统内置 AI 助手属于废弃方案，不纳入本次开发范围。后续即使 `mold-scheduling` 删除内置 AI 助手，也不影响本方案。

本方案不依赖以下能力：

1. `mold-scheduling` 的 `/scheduling/ai/assistant` 页面。
2. `mold-scheduling` 的 `/scheduling/api/chat/`、`/scheduling/api/chat/stream/`、`/scheduling/api/chat/action/`。
3. `mold-scheduling` 内部 `web_agent`。
4. 排产页面内置聊天窗口。

`mold-scheduling` 在本方案中只作为排产业务 API 服务，负责订单、工序、预排产、委外、正式排产等权威业务能力。自然语言理解、卡片交互、人工确认、审计和会话状态全部由 `management-system` 的 Agent 体系负责。

## 1. 当前已有基础

### 1.1 已有入口

`management-system` 前端已经有排产人员 AI 对话入口：

- 页面：`ruoyi-fastapi-frontend/src/views/ai/procurementConversation/index.vue`
- 角色参数：`production_planner`
- Agent iframe：打开 Agent 前端 `/chat`
- 凭证传递：ERP token / handoff 通过 `postMessage` 传给 Agent iframe

排产人员入口的职责是统一承接：

1. 上传模具 ZIP。
2. 查询导入进度。
3. 生成生产工单。
4. 后续接入预排产、委外建议、正式排产、排产查询。

### 1.2 已有 ZIP 到工单下达能力

Agent 后端已经提供生产侧接口：

| 能力 | Agent 后端接口 | 说明 |
| --- | --- | --- |
| 上传模具 ZIP | `POST /api/sessions/{sessionId}/production/mold-zip/import` | 调 ERP `import_mold_zip` |
| 查询 ZIP 导入任务 | `GET /api/sessions/{sessionId}/production/mold-zip/import-task/{taskId}` | 轮询导入进度 |
| 查询工单候选 | `GET /api/sessions/{sessionId}/production/work-orders/candidates` | 读取可下达零件 |
| 生成生产工单 | `POST /api/sessions/{sessionId}/production/work-orders/generate` | 下达生产工单 |

这些接口在 `ruoyi-fastapi-backend/agent/backend/app/routers/procurement.py` 中实现。

### 1.3 已有对话卡片能力

Agent 前端已经具备通用消息增强能力：

| 能力 | 前端类型 | 用途 |
| --- | --- | --- |
| 文本回复 | `content` | 普通自然语言说明 |
| 数据卡片 | `widgets` | 展示统计、表格、明细 |
| 交互卡片 | `interaction` | 选择、表单、确认、预览 |
| 操作提示 | `uiActions` | 显示可执行动作 |

通用卡片结构在 `agent/frontend/src/components/AiRichMessage.tsx` 中定义。当前已经能渲染统计卡、表格卡、交互卡。后续排产功能应优先复用这些结构，只有当通用卡片无法满足甘特、方案对比等复杂展示时，再新增专用组件。

### 1.4 当前缺口

当前 `production_planner` 角色已经存在，但还没有真正的排产技能。

已确认现状：

| 项 | 当前状态 |
| --- | --- |
| `production_planner` 角色 | 已有 |
| ZIP 上传 | 已有 |
| 生成生产工单 | 已有 |
| 调用 `mold-scheduling` 排产 API 的 Agent client | 缺少 |
| `scheduling_query` 技能 | 缺少 |
| `scheduling_action` 技能 | 缺少 |
| 排产交互提交 actionType | 缺少 |
| 预排产卡片 | 缺少 |
| 委外建议卡片 | 缺少 |
| 正式排产确认卡 | 缺少 |

## 2. 目标架构

目标链路如下：

```text
排产人员AI对话
  |
  | 用户自然语言 / 卡片操作
  v
Agent 前端 SessionConversation
  |
  | POST /api/sessions/{sessionId}/messages
  | 或 POST /api/sessions/{sessionId}/scheduling/actions
  v
Agent 后端 AgentService
  |
  | scheduling_query / scheduling_action
  v
SchedulingApiClient
  |
  | HTTP
  v
局域网 mold-scheduling 服务
  |
  | /scheduling/api/...
  v
返回排产结果
  |
  v
widgets / interaction / uiActions 渲染到排产人员AI对话
```

Agent 后端只做编排和权限边界，不重新实现排产算法。

排产算法、预排产求解、委外建议、正式排产落库仍以 `mold-scheduling` 为权威。

## 3. 配置要求

Agent 后端需要新增服务端配置，不复用前端的 `VITE_FREPPLE_API_URL`。

建议新增环境变量：

```env
SCHEDULING_BASE_URL=http://192.168.3.119:8010
SCHEDULING_API_TOKEN=
SCHEDULING_TIMEOUT_SECONDS=60
SCHEDULING_WRITE_TIMEOUT_SECONDS=180
```

建议新增到：

```text
ruoyi-fastapi-backend/agent/backend/app/config/settings.py
```

字段建议：

```python
scheduling_base_url: str
scheduling_api_token: str
scheduling_timeout_seconds: float
scheduling_write_timeout_seconds: float
```

鉴权建议：

1. Agent 调用 `management-system` 自身接口时继续使用 ERP token / handoff。
2. Agent 后端调用 `mold-scheduling` 时使用服务端配置的 `SCHEDULING_API_TOKEN` 或现场约定的服务鉴权。
3. 不建议依赖浏览器 Cookie 调用排产系统。

## 4. 排产系统 API 映射

以下 API 来自 `D:\mold-scheduling\freppledb\scheduling\urls_core.py` 和对应实现。

| 业务能力 | 方法 | 排产系统接口 | 读写类型 | 建议阶段 |
| --- | --- | --- | --- | --- |
| 查询待排产订单 | GET | `/scheduling/api/order-scheduling/orders/` | 只读 | 阶段一 |
| 查询订单零件 | GET | `/scheduling/api/order-scheduling/parts/` | 只读 | 阶段一 |
| 查询零件工序 | GET | `/scheduling/api/order-scheduling/operations/` | 只读 | 阶段一 |
| 查询预排产历史 | GET | `/scheduling/api/preplan/sessions/` | 只读 | 阶段一 |
| 查询预排产结果 | GET | `/scheduling/api/preplan/result/` | 只读 | 阶段二 |
| 生成预排产方案 | POST | `/scheduling/api/preplan/preview/` | 计算/写预排产会话 | 阶段二 |
| 查询机台排程 | GET | `/scheduling/api/machine-schedule/` | 只读 | 阶段二 |
| 查询机台排程明细 | GET | `/scheduling/api/machine-schedule/detail/` | 只读 | 阶段二 |
| 查询委外候选供应商 | GET | `/scheduling/api/machine-schedule/outsource-suppliers/` | 只读 | 阶段三 |
| 执行委外 | POST | `/scheduling/api/machine-schedule/outsource/` | 写入 | 阶段三/四 |
| 正式排产单零件 | POST | `/scheduling/api/order-scheduling/action/` | 写入 | 阶段四 |
| 批量正式排产 | POST | `/scheduling/api/order-scheduling/batch-action/` | 写入 | 阶段四 |
| 工艺调整预览 | POST | `/scheduling/api/route-adjustment/preview/` | 只读预览 | 阶段五 |
| 工艺调整应用 | POST | `/scheduling/api/route-adjustment/apply/` | 写入 | 阶段五 |
| 甘特移动 | POST | `/scheduling/api/gantt/move/` | 写入 | 阶段五 |

注意：

- `preplan/preview` 虽然是预排产，但会产生预排产会话，应按“低风险写入”处理。
- `order-scheduling/action`、`batch-action`、`machine-schedule/outsource`、`route-adjustment/apply`、`gantt/move` 必须人工确认。
- Agent 不自行拼装排产算法结果，只展示排产系统返回的结构化结果。

## 5. 后端开发拆分

### 5.1 新增 SchedulingApiClient

建议新增：

```text
ruoyi-fastapi-backend/agent/backend/app/workflow/scheduling/client.py
```

职责：

1. 封装 `mold-scheduling` HTTP 调用。
2. 统一超时、错误解析、鉴权头。
3. 统一返回 dict。
4. 对写接口支持 `Idempotency-Key`。

建议方法：

```python
class SchedulingApiClient:
    def list_orders(self, **params) -> dict: ...
    def list_parts(self, **params) -> dict: ...
    def list_operations(self, **params) -> dict: ...
    def preview_preplan(self, payload: dict) -> dict: ...
    def get_preplan_result(self, session_id: str) -> dict: ...
    def list_machine_schedule(self, **params) -> dict: ...
    def list_outsource_suppliers(self, **params) -> dict: ...
    def run_order_action(self, payload: dict, idempotency_key: str | None = None) -> dict: ...
    def run_batch_action(self, payload: dict, idempotency_key: str | None = None) -> dict: ...
    def outsource_operation(self, payload: dict, idempotency_key: str | None = None) -> dict: ...
    def preview_route_adjustment(self, payload: dict) -> dict: ...
    def apply_route_adjustment(self, payload: dict, idempotency_key: str | None = None) -> dict: ...
```

### 5.2 新增 scheduling_query 技能

建议新增：

```text
ruoyi-fastapi-backend/agent/backend/app/agent/skills/scheduling_query.py
ruoyi-fastapi-backend/agent/backend/app/agent/skills/scheduling_query.md
```

用途：只读查询和低风险预览。

建议支持 intent：

| intent | 用户说法示例 | 调用 |
| --- | --- | --- |
| `list_orders` | 看看哪些工单待排产 | `list_orders` |
| `order_parts` | 查 WOxxx 有哪些零件 | `list_parts` |
| `part_operations` | 查 WOxxx / UP-02 的工序 | `list_operations` |
| `preplan_preview` | 给 WOxxx 做预排产 | `preview_preplan` |
| `preplan_result` | 查看刚才预排产结果 | `get_preplan_result` |
| `machine_schedule` | 看 UB-07 今天排了什么 | `list_machine_schedule` |
| `outsource_suggestions` | 看哪些工序建议委外 | 读取预排产返回的 `outsource_suggestions` 或 machine schedule |

### 5.3 新增 scheduling_action 技能

建议新增：

```text
ruoyi-fastapi-backend/agent/backend/app/agent/skills/scheduling_action.py
ruoyi-fastapi-backend/agent/backend/app/agent/skills/scheduling_action.md
```

用途：需要用户确认后才可执行的写入操作。

建议支持 action：

| action | 说明 | 必须确认 |
| --- | --- | --- |
| `formal_schedule_part` | 对单个订单零件正式排产 | 是 |
| `formal_schedule_batch` | 批量正式排产 | 是 |
| `reschedule_part` | 单零件重排 | 是 |
| `sendback_part` | 退回排产 | 是 |
| `cancel_schedule` | 取消排产 | 是 |
| `outsource_operation` | 工序委外 | 是 |
| `apply_route_adjustment` | 应用工艺调整 | 是 |
| `move_gantt_item` | 移动甘特排程 | 是 |

### 5.4 注册技能

需要修改：

```text
ruoyi-fastapi-backend/agent/backend/app/agent/role_profiles.py
ruoyi-fastapi-backend/agent/backend/app/agent/skills/registry.py
ruoyi-fastapi-backend/agent/backend/app/agent/service.py
```

要求：

1. `production_planner` 角色允许 `scheduling_query`。
2. `production_planner` 角色允许受控的 `scheduling_action.*`。
3. 其他角色默认不允许排产写操作。
4. `AgentService.handle_message` 能根据 skill routing 调用 `_query_scheduling` 或 `_run_scheduling_action`。
5. fallback 路由要能识别常见中文排产意图，例如“预排产”、“正式排产”、“待排产”、“委外建议”、“机台排程”、“甘特”等。

## 6. 前端开发拆分

### 6.1 新增排产交互 API

建议在 Agent 前端新增：

```text
agent/frontend/src/lib/api.ts
```

新增方法：

```ts
submitSchedulingInteraction(sessionId, payload)
runSchedulingPreplan(sessionId, payload)
confirmSchedulingAction(sessionId, payload)
```

后端建议新增统一交互接口：

```http
POST /api/sessions/{sessionId}/scheduling/actions
```

也可以按动作拆分：

```http
POST /api/sessions/{sessionId}/scheduling/preplan/preview
POST /api/sessions/{sessionId}/scheduling/formal-schedule/confirm
POST /api/sessions/{sessionId}/scheduling/outsource/confirm
POST /api/sessions/{sessionId}/scheduling/route-adjustment/apply
```

第一期建议先做统一接口，便于快速承接 `interaction.actionType`。

### 6.2 扩展 Interaction 分发

当前 `SessionConversation.tsx` 的 `handleInteractionSubmit` 只识别采购导入和审批动作。

需要新增识别：

| actionType | 说明 |
| --- | --- |
| `scheduling.preplan.preview` | 生成预排产 |
| `scheduling.preplan.select` | 选择预排产方案或模式 |
| `scheduling.formal_schedule.confirm` | 确认正式排产 |
| `scheduling.batch_schedule.confirm` | 确认批量排产 |
| `scheduling.outsource.confirm` | 确认委外 |
| `scheduling.route_adjustment.apply` | 确认应用工艺调整 |
| `scheduling.gantt.move.confirm` | 确认甘特移动 |

前端不要直接调用 `mold-scheduling`，只能调用 Agent 后端。

### 6.3 卡片优先使用通用 widgets

第一期不新增复杂前端组件，先用通用卡片展示。

推荐 widget 类型：

| widget type | 用途 |
| --- | --- |
| `scheduling.order.list` | 待排产工单列表 |
| `scheduling.order.parts` | 订单零件 |
| `scheduling.operation.list` | 工序工时 |
| `scheduling.preplan.preview` | 预排产方案 |
| `scheduling.outsource.suggestion` | 委外建议 |
| `scheduling.machine.schedule` | 机台排程 |
| `scheduling.formal.result` | 正式排产结果 |

通用 widget 示例：

```json
{
  "type": "scheduling.preplan.preview",
  "title": "WO202606110001 预排产方案",
  "subtitle": "订单 M250238 / 零件 UB-07",
  "badges": ["预排产", "推荐方案"],
  "stats": [
    { "label": "工序数", "value": 12 },
    { "label": "预计完成", "value": "2026-06-13 18:00" },
    { "label": "委外建议", "value": 2 }
  ],
  "sections": [
    {
      "title": "工序安排",
      "columns": [
        { "key": "sequence", "label": "序号" },
        { "key": "operation", "label": "工序" },
        { "key": "resource", "label": "设备" },
        { "key": "startdate", "label": "开始" },
        { "key": "enddate", "label": "结束" }
      ],
      "rows": []
    }
  ]
}
```

交互卡示例：

```json
{
  "type": "select",
  "title": "选择下一步排产动作",
  "message": "已生成预排产方案，请选择下一步。",
  "actionType": "scheduling.preplan.select",
  "riskLevel": "medium",
  "options": [
    { "label": "按推荐方案正式排产", "value": "formal_schedule" },
    { "label": "只查看委外建议", "value": "view_outsource" },
    { "label": "调整参数后重算", "value": "recalculate" }
  ],
  "values": {
    "order": "WO202606110001",
    "part": "UB-07",
    "preplanSessionId": "PP-20260611-001"
  }
}
```

正式排产确认卡示例：

```json
{
  "type": "approval",
  "title": "确认正式排产",
  "message": "确认后将把 WO202606110001 / UB-07 写入正式排产结果。",
  "actionType": "scheduling.formal_schedule.confirm",
  "riskLevel": "high",
  "submitLabel": "确认正式排产",
  "values": {
    "order": "WO202606110001",
    "part": "UB-07",
    "action": "run",
    "preplanSessionId": "PP-20260611-001",
    "idempotencyKey": "scheduling:formal:..."
  }
}
```

## 7. 分阶段实施计划

### 阶段一：只读查询接入

目标：排产人员能在 AI 对话里查询排产系统数据，且全部通过卡片展示。

范围：

1. 新增 `SchedulingApiClient`。
2. 新增配置 `SCHEDULING_BASE_URL`。
3. 新增 `scheduling_query` skill。
4. 注册到 `production_planner`。
5. 支持查询待排产订单、订单零件、工序工时、机台排程。
6. 返回通用 `widgets`。

示例对话：

```text
用户：看看现在有哪些工单待排产
AI：查询到 3 个待排产工单，已在下方卡片展示。
```

验收：

| 验收项 | 标准 |
| --- | --- |
| 入口 | 只能从排产人员AI对话进入 |
| 权限 | 非 `production_planner` 不能使用排产查询 skill |
| 查询 | 能查到订单、零件、工序 |
| 卡片 | 返回 widgets 并能刷新重放 |
| 错误 | 排产服务不可达时给出明确错误，不猜测原因 |

### 阶段二：预排产方案与方案卡片

目标：用户可以在对话中发起预排产，AI 调用排产系统生成预排产方案，并展示方案卡、风险卡、委外建议摘要。

范围：

1. 接入 `POST /scheduling/api/preplan/preview/`。
2. 接入 `GET /scheduling/api/preplan/result/`。
3. 保存 `preplanSessionId` 到会话 state。
4. 渲染预排产方案卡。
5. 渲染风险摘要和工时/设备安排。
6. 返回下一步选择交互卡。

示例对话：

```text
用户：给 WO202606110001 做预排产
AI：已生成预排产方案。预计完成时间为 2026-06-13 18:00，存在 2 条委外建议。请在下方选择下一步。
```

验收：

| 验收项 | 标准 |
| --- | --- |
| 预排产 | 能返回 `session_id` |
| 卡片 | 能展示工序安排和风险摘要 |
| 状态 | 刷新后仍能看到最近一次预排产方案 |
| 选择 | 能显示“正式排产 / 查看委外 / 重算”交互卡 |
| 安全 | 预排产不直接触发正式排产 |

### 阶段三：委外建议和人工选择

目标：把排产系统返回的委外建议转成可读卡片，并支持排产人员选择是否委外。

范围：

1. 渲染 `outsource_suggestions`。
2. 查询可选委外供应商。
3. 提供委外选择卡。
4. 用户选择委外范围、供应商、原因。
5. 先只做预览和确认，不自动写入。

示例对话：

```text
用户：看看这个方案里哪些工序建议委外
AI：有 2 个工序建议委外，主要原因是机台窗口不足。下方卡片列出了工序、影响和候选处理方式。
```

验收：

| 验收项 | 标准 |
| --- | --- |
| 委外建议 | 能从预排产结果中展示建议 |
| 候选 | 能展示候选供应商或处理方式 |
| 人工选择 | 用户能选择接受/忽略建议 |
| 不落库 | 阶段三默认不执行委外写入 |

### 阶段四：正式排产和委外写入

目标：排产人员确认后，Agent 才调用正式写接口。

范围：

1. 接入 `POST /scheduling/api/order-scheduling/action/`。
2. 接入 `POST /scheduling/api/order-scheduling/batch-action/`。
3. 接入 `POST /scheduling/api/machine-schedule/outsource/`。
4. 新增 `scheduling_action` skill。
5. 新增确认卡 actionType。
6. 写操作强制 idempotency key。
7. 写审计日志。
8. 写入后返回正式排产结果卡。

写入保护：

1. LLM 不能自己把 `confirmed=true` 当作用户确认。
2. 必须来自用户交互卡提交，或用户明确文本确认。
3. 服务端必须校验角色和权限。
4. 每次写入必须有业务范围：订单、零件、操作、预排产会话或 reference。
5. 每次写入必须有 idempotency key。

示例对话：

```text
AI：是否确认按推荐方案正式排产 WO202606110001 / UB-07？
用户：点击“确认正式排产”
AI：已正式排产，生成 12 道工序安排。下方是排产结果。
```

验收：

| 验收项 | 标准 |
| --- | --- |
| 确认 | 未确认不能调用正式写接口 |
| 幂等 | 重复点击不会重复排产 |
| 审计 | 能查到操作者、会话、动作、payload 摘要、结果 |
| 结果 | 成功/失败都回到对话卡片 |
| 权限 | 非排产角色不能写入 |

### 阶段五：高级排产调整

目标：在前四阶段稳定后，接入工艺调整、甘特移动、重排、退回等高风险能力。

范围：

1. 工艺调整预览。
2. 工艺调整应用。
3. 甘特移动预览和确认。
4. 重排、退回、取消排产。
5. 异常联动。

验收：

| 验收项 | 标准 |
| --- | --- |
| 预览 | 所有调整先预览影响 |
| 确认 | 所有应用动作必须确认 |
| 回滚 | 有失败提示和补偿说明 |
| 留痕 | 能追踪调整前后差异 |

### 阶段六：产品化和运维

目标：把能力稳定成可长期运行的排产 Agent。

范围：

1. 排产服务健康检查。
2. 调用耗时和失败率监控。
3. 会话状态恢复。
4. Agent 事件重放。
5. 端到端测试。
6. 操作审计查询。
7. 权限矩阵固化。

验收：

| 验收项 | 标准 |
| --- | --- |
| 可观测 | 每次调用有 trace id |
| 可恢复 | 刷新页面不丢卡片和确认状态 |
| 可排错 | 错误能定位到 Agent、ERP、排产服务哪一层 |
| 可回归 | 有自动化测试覆盖主要流程 |

## 8. 推荐任务拆分

### 后端任务

| 编号 | 任务 | 文件建议 |
| --- | --- | --- |
| BE-1 | 新增排产配置 | `config/settings.py` |
| BE-2 | 新增 `SchedulingApiClient` | `workflow/scheduling/client.py` |
| BE-3 | 新增 `scheduling_query` skill | `agent/skills/scheduling_query.py` |
| BE-4 | 新增 `scheduling_action` skill | `agent/skills/scheduling_action.py` |
| BE-5 | 注册工具和 skill 文档 | `agent/skills/registry.py` |
| BE-6 | 给 `production_planner` 开放排产 skill | `agent/role_profiles.py` |
| BE-7 | `AgentService` 分发排产查询和动作 | `agent/service.py` |
| BE-8 | 新增交互提交接口 | `routers/scheduling.py` |
| BE-9 | 审计和幂等 | `services/audit` / session event |

### 前端任务

| 编号 | 任务 | 文件建议 |
| --- | --- | --- |
| FE-1 | 新增排产交互 API | `agent/frontend/src/lib/api.ts` |
| FE-2 | 扩展 `handleInteractionSubmit` | `SessionConversation.tsx` |
| FE-3 | 复用通用 widgets 展示排产卡 | `AiRichMessage.tsx` |
| FE-4 | 如有需要新增排产专用卡片样式 | `globals.css` |
| FE-5 | 支持刷新后恢复预排产卡片 | session state / events |

### 测试任务

| 编号 | 任务 |
| --- | --- |
| TEST-1 | `SchedulingApiClient` 单元测试 |
| TEST-2 | `scheduling_query` skill 路由测试 |
| TEST-3 | `production_planner` 权限测试 |
| TEST-4 | 未确认写入拦截测试 |
| TEST-5 | 正式排产幂等测试 |
| TEST-6 | 前端 interaction actionType 分发测试 |
| TEST-7 | 端到端：工单下达 -> 预排产 -> 确认正式排产 |

## 9. 人工确认规则

### 9.1 可自动执行

以下动作可以由 Agent 自动执行：

1. 查询待排产订单。
2. 查询订单零件。
3. 查询工序工时。
4. 查询机台排程。
5. 查询预排产历史。
6. 读取预排产结果。
7. 展示委外建议。

### 9.2 需要普通确认

以下动作需要用户通过交互卡确认：

1. 生成预排产方案。
2. 调整预排产参数后重算。
3. 选择预排产方案作为正式排产候选。

### 9.3 需要高风险确认

以下动作必须高风险确认：

1. 正式排产。
2. 批量正式排产。
3. 重排。
4. 退回。
5. 取消排产。
6. 委外写入。
7. 工艺调整应用。
8. 甘特移动落库。

高风险确认必须满足：

1. 用户明确点击确认卡，或明确文本确认。
2. 后端重新校验 `production_planner` 身份。
3. 后端生成或校验 idempotency key。
4. 后端写审计。
5. 后端不能信任 LLM 自带的 `confirmed=true`。

## 10. 会话状态建议

建议在 `agent_sessions.state` 中维护以下结构：

```json
{
  "scheduling_context": {
    "lastOrder": "WO202606110001",
    "lastPart": "UB-07",
    "lastMold": "M250238-P4"
  },
  "scheduling_preplan": {
    "sessionId": "PP-20260611-001",
    "order": "WO202606110001",
    "part": "UB-07",
    "summary": {},
    "tasks": [],
    "outsourceSuggestions": [],
    "updatedAt": "2026-06-11T20:18:37+08:00"
  },
  "scheduling_pending_confirmation": {
    "actionType": "scheduling.formal_schedule.confirm",
    "idempotencyKey": "scheduling:formal:...",
    "payload": {},
    "expiresAt": "2026-06-11T20:28:37+08:00"
  }
}
```

原则：

1. 只保存必要摘要，不把超大甘特数据全量塞入 session state。
2. 大结果优先通过 `widgets` 和 event snapshot 展示。
3. 高风险确认卡要有过期时间。
4. 刷新页面后能恢复最近的预排产结果和待确认动作。

## 11. 错误处理规范

Agent 不允许猜测错误原因。

| 场景 | AI 回复原则 |
| --- | --- |
| 排产服务不可达 | 明确说明排产服务连接失败，给出 URL/接口名，不猜测数据库或算法原因 |
| 401/403 | 明确说明鉴权失败或无权限 |
| 400 | 展示缺失字段或业务校验信息 |
| 404 | 说明订单、零件或预排产会话不存在 |
| 500 | 说明排产服务返回内部错误，保留 trace id |
| 超时 | 说明调用超时，可建议稍后重试或打开排产页面核对 |

错误回复示例：

```text
我调用排产服务生成预排产失败。

接口：POST /scheduling/api/preplan/preview/
状态：400
原因：order is required

请先指定要预排产的工单号，例如 WO202606110001。
```

## 12. 不做范围

第一阶段到第四阶段不做以下事项：

1. 不重写排产算法。
2. 不让 Agent 直接操作排产页面 DOM。
3. 不使用 `mold-scheduling` 自带 AI 助手。
4. 不调用 `mold-scheduling` 的 chat / stream / web_agent 相关接口。
5. 不把 `mold-scheduling` 的 `/scheduling/ai/assistant` 作为入口或兜底方案。
6. 不绕过排产系统 API 直接写数据库。
7. 不让 LLM 自行判断高风险动作已确认。
8. 不在前端直接调用 `mold-scheduling` 写接口。

## 13. 端到端主流程

```mermaid
flowchart TD
    A["排产人员上传 ZIP"] --> B["Agent 调用 ZIP 导入"]
    B --> C["Agent 查询导入任务"]
    C --> D["Agent 查询工单候选"]
    D --> E["Agent 生成生产工单"]
    E --> F["工单同步到排产系统"]
    F --> G["用户在排产人员AI对话要求预排产"]
    G --> H["Agent 调用 preplan/preview"]
    H --> I["返回预排产方案卡"]
    I --> J["返回委外建议卡"]
    J --> K["用户选择下一步"]
    K --> L{"是否高风险写入"}
    L -- "否" --> M["展示查询或重算结果"]
    L -- "是" --> N["显示确认卡"]
    N --> O["用户确认"]
    O --> P["Agent 调用正式排产/委外写接口"]
    P --> Q["展示执行结果卡"]
```

## 14. 阶段验收总表

| 阶段 | 目标 | 是否写入排产系统 | 主要交付 |
| --- | --- | --- | --- |
| 阶段一 | 只读查询 | 否 | `SchedulingApiClient`、`scheduling_query`、查询卡 |
| 阶段二 | 预排产方案 | 低风险写预排产会话 | 预排产卡、风险卡、下一步选择卡 |
| 阶段三 | 委外建议 | 默认否 | 委外建议卡、候选选择卡 |
| 阶段四 | 正式排产/委外写入 | 是 | 确认卡、写接口、幂等、审计 |
| 阶段五 | 高级调整 | 是 | 工艺调整、甘特移动、重排退回 |
| 阶段六 | 产品化 | 视功能而定 | 监控、测试、回放、权限矩阵 |

## 15. 待确认问题

以下问题需要在开发前和排产系统负责人确认：

1. `mold-scheduling` 服务端鉴权最终使用服务 token、ERP token 透传，还是局域网白名单。
2. 正式排产时 `order-scheduling/action` 的 `action` 枚举是否固定为 `run/reschedule/sendback/cancel`。
3. 预排产方案是否需要“保存为正式方案”的独立接口，还是直接调用 `order-scheduling/action`。
4. 委外建议落库时，是否统一走 `machine-schedule/outsource`。
5. 甘特移动是否要先做预览接口；如果没有预览，阶段五必须先补预览能力。
6. 批量排产失败时是否允许部分成功；如果允许，Agent 卡片要展示成功和失败明细。
7. 排产系统返回字段中哪些可以直接展示给业务人员，哪些需要做字段映射。

## 16. 开发顺序建议

建议严格按以下顺序推进：

1. 先做阶段一，只读查询闭环。
2. 再做阶段二，预排产方案卡。
3. 再做阶段三，委外建议卡。
4. 最后做阶段四，高风险写入确认。

不要一开始就接正式排产写接口。只有当只读查询、预排产结果展示、会话状态恢复、确认卡提交这几部分稳定后，再开放正式排产。
