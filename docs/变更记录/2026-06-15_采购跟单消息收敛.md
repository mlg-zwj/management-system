# 采购跟单消息收敛修复说明

日期：2026-06-15

## 背景

采购工作台点击“跟单”后，系统会通过 `procurement_action.followup_status` 向供应商发送跟单询问。当前业务要求是：

- 有真实供应商任务 ID 时，优先直接执行采购跟单 action。
- 缺少真实供应商任务 ID 时，才允许先用采购查询 skill 补齐。
- 不能凭空编造业务 ID。
- 采购人员侧回复要说明是否已向供应商发送跟单询问；没有供应商回复时不能判断能否按期交付。

## 问题表现

点击采购工作台“跟单”后，聊天中会显示很长的用户消息，包括：

- 完整 action 指令。
- `采购跟单payload` JSON。
- 订单层级、申请号、分组号、供应商编码、供应商任务 ID、ERP 派发 ID 等重复字段。
- 早期版本还会附带物料明细快照和候选供应商列表。

虽然 ERP action 已正确执行，但聊天可读性差，采购人员会误以为每次跟单都把大量业务明细发给供应商。

## 根本原因

前端 `purchaseWorkbenchLaunchContent()` 把“给 Agent 路由和执行 action 的完整指令”直接作为用户消息发送。

后端 `AgentService.handle_message()` 只有一个 `content` 字段：

- 用它做 skill 路由和 action payload 提取。
- 也用它写入会话消息。

因此完整 payload 必须存在于 `content` 才能触发 `followup_status`，但也会原样展示在聊天里。

## 为什么会出现

最初为了避免 LLM 猜测业务 ID，前端把 payload 明确写进用户消息，后端通过 `采购跟单payload：` 标记解析真实字段。这保证了 action 执行安全，但没有区分：

- 机器执行需要的完整 payload。
- 用户聊天界面应该看到的短业务摘要。

所以修复不能简单删除 payload，否则会影响 action 路由和 ERP 回调归属。

## 解决方案

### 1. 后端支持显示内容和执行内容分离

文件：

- `ruoyi-fastapi-backend/agent/backend/app/routers/messages.py`
- `ruoyi-fastapi-backend/agent/backend/app/agent/service.py`

新增可选字段 `displayContent`：

- `content`：仍作为真实执行内容，用于路由、解析 `采购跟单payload`、调用 `procurement_action.followup_status`。
- `displayContent`：只用于写入用户消息，作为聊天中可见的短文本。

这样不会削弱真实业务 ID 约束，也不会把 JSON payload 铺在聊天里。

### 2. 前端跟单入口生成短显示文本

文件：

- `ruoyi-fastapi-backend/agent/frontend/src/components/SessionConversation.tsx`
- `ruoyi-fastapi-backend/agent/frontend/src/lib/api.ts`
- `ruoyi-fastapi-backend/agent/frontend/src/stores/session.ts`

采购工作台跟单按钮现在：

- 隐藏传递完整 action 指令和 payload。
- 聊天中只显示短句，例如：

```text
跟单 PG20260615001，供应商：青岛科达模具材料配件有限公司，交期：2026-06-18。
```

### 3. 跟单上下文进一步收敛

跟单启动内容不再附带：

- 明细快照。
- 候选供应商列表。
- 订单层级、申请号、ERP 分组号、供应商编码、供应商任务 ID、ERP 派发 ID 等重复字段。

仅保留必要的隐藏 payload，以及可选进度补充：

```text
补充进度：当前发货/入库：发货进度 0/12件。
```

### 4. 成功回复改为业务话术

文件：

- `ruoyi-fastapi-backend/agent/backend/app/agent/service.py`

`followup_status` 执行成功后，助手回复从技术回执改为采购人员可理解的结果：

- 已向供应商发送跟单询问。
- 如果幂等命中，则说明此前已发送过，本次未重复新增。
- 没有供应商回复时明确说明“当前暂未收到供应商回复”。
- 不在没有供应商回复时判断能否按期交付。

## 影响范围

影响：

- 采购工作台“跟单”按钮生成的会话消息。
- Agent 消息发送 API 的可选字段 `displayContent`。
- `procurement_action.followup_status` 成功后的助手回复。

不影响：

- ERP 权威采购 action 接口。
- `followup_status` 的业务 payload 和幂等键。
- 供应商实际收到的跟单询问内容。
- 物料分析、拆单、询价、下单等需要明细快照的场景。

## 验证结果

后端测试：

```text
cd ruoyi-fastapi-backend/agent
.\.venv\Scripts\python.exe -m pytest tests\test_procurement_action_skills.py -q
```

结果：

```text
14 passed
```

前端类型检查：

```text
cd ruoyi-fastapi-backend/agent/frontend
npm run lint
```

结果：

```text
tsc --noEmit passed
```

服务验证：

- Agent 后端 `19080` 已重启并返回 HTTP 200。
- Agent 前端 `19081` 已重启并返回 HTTP 200。

## 后续注意

- 旧会话中已经写入的长消息不会自动变短。
- 刷新 ERP 内嵌 Agent iframe 后，重新从采购工作台点击“跟单”，新消息才会使用短显示文本。
- 如果后续要完全避免“把 action 指令当自然语言发送”，可以继续把采购工作台 action 改成专用结构化 API，而不是复用通用 `/messages`。
