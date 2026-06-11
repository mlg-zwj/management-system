# AI 对话交互能力整合修改说明

## 背景

本次从 ERP 旧常驻 AI 对话模块中拆解的能力，已经在 CAI_GOU 中做了最小预览整合。当前用户反馈是：交互方式认可，但预览内容仍是演示性质，需要按采购业务重新设计。

结论：保留交互框架，不保留当前演示内容。

## 已验证的交互框架

当前预览已验证以下能力可以并入 CAI_GOU 主对话：

1. Markdown 消息渲染
2. 可折叠的 reasoning 执行轨迹
3. metrics 调用指标折叠展示
4. ui_actions 动作摘要
5. 通用 InteractionCard 交互卡
6. SSE 事件流增量合并到同一条 assistant 消息

涉及代码：

- `frontend/src/components/AiRichMessage.tsx`
- `frontend/src/components/SessionConversation.tsx`
- `frontend/src/app/globals.css`
- `backend/app/agent/service.py`

## 当前内容问题

当前预览内容只是证明组件可用，不适合作为正式采购对话内容：

1. 文案偏技术演示，例如“采购会话增强预览”“AI能力预览”。
2. reasoning 内容偏说明功能，不是采购执行轨迹。
3. 交互卡字段是示例字段，没有绑定真实业务上下文。
4. metrics 展示过早暴露给普通用户，正式场景应默认折叠或仅管理员可见。
5. ui_actions 只是动作摘要，没有和真实 actionType 后端处理闭环绑定。
6. Markdown 需要继续补齐表格、引用、编号列表等常用格式。

## 正式内容方向

正式对话内容应从“功能展示”改成“采购过程状态表达”。

### 普通回复

普通 assistant 消息应回答用户当前业务问题，不展示系统实现说明。

示例：

```text
已识别到这份采购单包含 12 条明细，其中 8 条需要询价，4 条已带价格可直接进入接单确认。
下一步需要确认供应商范围。
```

### Reasoning 执行轨迹

reasoning 不展示模型隐藏思维链，只展示可审计的执行轨迹。

推荐内容：

```text
1. 已读取上传文件：采购明细.xlsx
2. 已识别明细：12 条
3. 已匹配供应商：5 家
4. 已判断价格模式：8 条询价，4 条接单确认
5. 等待用户确认供应商范围
```

### InteractionCard 交互卡

交互卡应承载需要人工确认或补充的业务动作。

优先落地场景：

| 场景 | 卡片类型 | actionType |
|---|---|---|
| 确认供应商范围 | `select` / `form` | `procurement.supplier_scope.confirm` |
| 发布询价 | `approval` | `procurement.inquiry.publish_confirm` |
| 提交供应商报价 | `form` | `procurement.supplier_quote.submit` |
| 确认正式接单 | `approval` | `procurement.order.accept_confirm` |
| 拒单并询问下一家 | `approval` | `procurement.order.reject_and_continue` |
| 上报交付异常 | `form` | `procurement.followup_exception.submit` |

### Metrics 调用指标

metrics 不是业务内容，应作为调试信息处理。

建议：

1. 默认折叠。
2. 普通用户不主动展示。
3. 管理员或调试模式显示。
4. 内容只保留模型、耗时、token、错误类型。

### ui_actions 动作摘要

ui_actions 应作为“AI 计划执行的动作清单”，不是最终回复正文。

示例：

```json
[
  {
    "title": "确认供应商范围",
    "description": "本次采购将向前 5 家钢料供应商发起询价。",
    "actionType": "procurement.supplier_scope.confirm",
    "riskLevel": "medium"
  }
]
```

### 只读业务数据卡片

采购查询这类只读结果不应强行塞进 `InteractionCard`。当前已在 assistant message payload 中增加 `widgets` 字段，用于渲染采购订单、订单明细、送货、到货和入库等只读业务卡片。

展示规则：

1. 用户只问订单列表或订单状态时，只显示订单基础信息，例如订单号、状态、供应商、采购申请。
2. 多张订单必须合并成一张横向订单表展示，不按“每个订单一张独立表格”拆开。
3. 订单列表不超过 10 张时全部展示；超过 10 张时先展示前 10 张，并提示用户继续按状态筛选。
4. 用户明确询问明细、详情、物料、规格或数量时，必须在同一条消息中提供采购订单号，例如 `PO20260606002 订单明细`。
5. 用户没有提供订单号时，不查询明细，不复用上一轮上下文里的订单号，只提示用户补充订单号。
6. 送货、到货、入库分区只在用户明确询问对应进度时展示。

示例：

```json
{
  "widgets": [
    {
      "type": "procurement.order.detail",
      "title": "PO20260606002",
      "subtitle": "交付中 · 青岛科宝新材料科技有限公司",
      "stats": [
        { "label": "明细", "value": 37 },
        { "label": "送货", "value": 2 },
        { "label": "入库", "value": 1 }
      ],
      "sections": [
        {
          "title": "订单明细（37项）",
          "columns": [
            { "key": "name", "label": "名称" },
            { "key": "specification", "label": "规格" },
            { "key": "quantity", "label": "数量" }
          ],
          "rows": []
        }
      ]
    }
  ]
}
```

## 建议事件协议

保留 CAI_GOU 当前 SSE 体系，不切换到旧 ERP `/ai/chat/send` JSON-lines 协议。

新增或继续使用以下事件：

| 事件 | 用途 |
|---|---|
| `message.assistant.started` | 创建 assistant 消息占位 |
| `message.assistant.delta` | 追加正文 |
| `message.assistant.reasoning_delta` | 追加执行轨迹 |
| `message.assistant.metrics` | 写入调用指标 |
| `message.assistant.ui_actions` | 写入动作摘要 |
| `message.assistant.interaction_requested` | 请求前端渲染通用交互卡 |
| `message.assistant.completed` | 完成 assistant 消息 |
| `message.assistant.created` | 保存最终正文、`uiActions`、`interaction`、`widgets` 等 rich payload |

## 内容替换清单

下一步需要替换当前预览中的演示内容：

1. 删除“采购会话增强预览”“AI能力预览”等技术展示文案。
2. 将 preview demo 改成真实采购流程样例，或仅保留在开发调试入口。
3. 将 InteractionCard 示例改为“确认供应商范围”或“提交报价”。
4. 将 reasoning 改成文件读取、明细识别、供应商匹配、等待确认等业务轨迹。
5. 将 metrics 默认隐藏，仅调试模式显示。
6. 补充 Markdown 表格渲染，采购明细常需要表格展示。

## 推荐落地顺序

1. 保留 `AiRichMessage` 组件，继续修 Markdown 渲染完整性。
2. 把当前 preview demo 标记为开发预览，不作为正式入口内容。
3. 先用通用 InteractionCard 替换“供应商报价提交”场景。
4. 再替换“收货点选择”场景。
5. 增加统一交互提交接口：

```http
POST /api/sessions/{session_id}/interactions/{interaction_id}/complete
```

6. 后端按 `actionType` 分发到现有采购服务。

## 验收标准

正式合并前应满足：

1. 用户在主对话中看到的是采购业务语言，不是技术演示语言。
2. Markdown 标题、列表、代码块、表格正常渲染。
3. reasoning 展示为执行轨迹，不包含模型隐藏思维链。
4. 交互卡提交后能进入真实后端业务流程。
5. metrics 默认折叠，且不会干扰普通用户主流程。
6. 询价和正式接单保持两阶段边界，不把报价和接单混成一个动作。

## 刷新与重启重放要求

富文本和组件化对话不能只在当前浏览器内存中成立。正式合并必须保证刷新和服务重启后仍能完整恢复。

### 主日志

`session_events` 是富消息的主日志。以下事件必须持久化到数据库，并能按 `seq` 重放：

- `message.assistant.started`
- `message.assistant.delta`
- `message.assistant.reasoning_delta`
- `message.assistant.metrics`
- `message.assistant.ui_actions`
- `message.assistant.interaction_requested`
- `message.assistant.completed`
- `message.assistant.created`
- 后续交互完成事件，例如 `message.assistant.interaction_completed`

### 兜底快照

`agent_sessions.state.messages` 不能只保存普通正文。后续需要升级为兜底快照，至少支持以下字段：

```json
{
  "id": "assistant-message-id",
  "role": "assistant",
  "content": "最终正文",
  "reasoningContent": "可审计执行轨迹",
  "metrics": {},
  "uiActions": [],
  "interaction": {},
  "widgets": [],
  "created_at": "2026-06-05T00:00:00Z"
}
```

这样即使事件日志被归档、压缩或临时不可用，历史会话仍能显示最终结果。

### 前端合并规则

前端重放事件时必须使用增量合并：

1. `delta` 追加或用 `content` 覆盖正文。
2. `reasoning_delta` 追加或用 `content` 覆盖执行轨迹。
3. `metrics` 与已有 metrics 合并。
4. `ui_actions` 只在有值时覆盖。
5. `interaction` 只在有值时覆盖。
6. `widgets` 只在有值时覆盖。
7. 后到的 `message.assistant.created` 不允许用空字段覆盖前面已合并的 reasoning、metrics、ui_actions、interaction 或 widgets。

### 验收流程

每次调整富消息或交互卡后，至少执行：

1. 实时显示验收：发送消息后，正文、reasoning、metrics、交互卡即时显示。
2. 刷新验收：刷新当前会话页面后，所有内容仍在。
3. 重启验收：重启后端、前端，重新打开同一个 session，所有内容仍在。
4. 数据验收：`GET /api/sessions/{session_id}/events/snapshot` 能看到对应事件。
5. 兜底验收：`GET /api/sessions/{session_id}` 的 `state.messages` 保存最终 rich message 字段。
