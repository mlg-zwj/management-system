# 单 Agent 多角色权限、Skills 和模板切换实现说明

分析日期：2026-06-08

本文解释一个采购 Agent 如何按 ERP 多角色控制权限、只使用属于当前角色的 skills、加载不同对话模板，以及它为什么不等同于“多 Agent 自治系统”。

## 1. 先给结论

一个 Agent 可以服务多个角色，但每一次请求都必须绑定一个明确的 ERP 当前用户上下文。

实现方式不是让一个模型“自己判断自己是谁”，而是用确定性的工程链路控制：

1. 前端从 ERP iframe、postMessage 或 URL 获取 ERP token。
2. 后端用 ERP token 调 `GET /getInfo` 获取当前用户上下文。
3. 将上下文规整为 `userId / roleKeys / partnerId / dept / site / permissions`。
4. 根据 `roleKeys` 和当前业务阶段选择角色模板、任务卡和 skill 白名单。
5. LLM 只负责意图识别和参数整理，不负责最终授权。
6. skill 执行前做本地软校验、schema 校验、真实业务 ID 校验。
7. 写操作调用 ERP API，由 ERP 服务端按 token、角色、供应商绑定、部门/站点和单据归属做最终鉴权。
8. 所有动作写入 `session_events` 和幂等事件，便于刷新、重放和审计。

所以这是“单 Agent 编排器 + 多角色配置 + 权限门控 + ERP 最终鉴权”，不是多个 Agent 互相自治协商。

## 2. 单 Agent 多角色和多 Agent 的区别

| 对比项 | 单 Agent 多角色 | 多 Agent 自治 |
|---|---|---|
| Agent 数量 | 一个对话编排器 | 多个独立 Agent，例如采购 Agent、供应商 Agent、仓库 Agent |
| 角色来源 | ERP token 的 `roleKeys/partnerId/permissions` | 每个 Agent 自带角色、目标、记忆或策略 |
| 模板方式 | 按当前用户角色动态拼接 prompt 片段 | 每个 Agent 有独立系统提示词和行为目标 |
| skill 权限 | 一个 skill registry，按角色过滤或执行前拦截 | 每个 Agent 通常有自己的工具集 |
| 状态控制 | 主 workflow 统一控制顺序、幂等、超时、两阶段边界 | Agent 之间需要消息路由、协商、冲突解决 |
| 权限安全 | ERP 服务端最终鉴权，Agent 只是协同层 | 容易出现 Agent 之间互相代办、权限边界变模糊 |
| 适合当前项目吗 | 适合，短期可控、可演示、可联 ERP | 暂不适合，复杂度高且不利于权限兜底 |

采购场景中，用户感觉像“采购员 Agent”“供应商 Agent”“仓库 Agent”，实际上可以是同一个 Agent 服务在不同 ERP 用户会话下。不同用户进来时，Agent 读取不同 token，加载不同角色模板和可用动作。

## 3. 请求级实现链路

```mermaid
flowchart TD
  A["ERP 用户打开采购 AI 会话"] --> B["CAI_GOU 接收 ERP token"]
  B --> C["后端调用 GET /getInfo"]
  C --> D["规整 erpContext: roleKeys, partnerId, dept, site"]
  D --> E["解析 activeRole 和业务阶段"]
  E --> F["选择角色模板和任务卡"]
  F --> G["过滤或声明当前角色可用 skills"]
  G --> H["LLM 做意图识别和参数整理"]
  H --> I["本地校验 roleKeys, schema, 真实业务 ID"]
  I --> J["调用 ERP 当前用户 action 或原生接口"]
  J --> K["ERP 服务端最终鉴权并写权威状态"]
  K --> L["CAI_GOU 记录事件、UI action 和结果"]
```

关键点：

- `roleKeys` 不是靠用户说“我是采购员”得到，而是 ERP token 换来的。
- LLM 不能直接决定“允许调用某个接口”，它只能提出工具调用意图。
- 真正的安全边界在本地 deterministic gate 和 ERP 服务端鉴权。

## 4. 角色上下文如何产生

当前 CAI_GOU 已有 `erp_context` 能力：

- 代码位置：`backend/app/agent/skills/erp_context.py`
- 调用接口：`GET /getInfo`
- 输出上下文：

```json
{
  "scopeType": "buyer",
  "userId": 1001,
  "userName": "zhangsan",
  "roleKeys": ["purchase_user"],
  "partnerId": null,
  "dept": {
    "deptId": 12,
    "deptName": "采购部"
  },
  "site": {
    "siteId": 1,
    "siteName": "本厂仓库"
  },
  "permissions": ["purchase:decision:confirm"]
}
```

后续所有采购写动作都会把这个 `erpContext` 放入请求 payload。注意它只用于 Agent 侧软校验和日志记录，ERP 不应该信任它放权，ERP 必须重新从当前 token 解析用户。

## 5. Skill 权限如何控制

当前 CAI_GOU 的采购 action skill 已经按角色声明权限：

- 代码位置：`backend/app/agent/skills/procurement_actions.py`
- 每个 skill 有：
  - `erp_path`
  - `allowed_role_keys`
  - `required_groups`
  - `idempotency_fields`
  - `failure_policy`

示例结构：

```python
ProcurementActionSkillSpec(
    name="supplier_reply",
    erp_path="/api/agent/procurement/actions/supplier-reply",
    allowed_role_keys=ROLE_SUPPLIER,
    idempotency_fields=("eventId", "dispatchId", "orderSupplierId"),
    required_groups=(
        ("dispatchId", "dispatch_id", "orderSupplierId", "order_supplier_id"),
        ("reply", "accepted", "replyType", "reply_type"),
    ),
)
```

执行时的门控顺序：

| 门控层 | 作用 | 失败结果 |
|---|---|---|
| ERP token 检查 | 没有 ERP token 不能写 ERP | `missing_token` |
| `/getInfo` 上下文读取 | 不知道当前 ERP 用户是谁就停止 | `erp_context_failed` |
| 业务字段校验 | 没有真实 `groupId/dispatchId/orderId` 不调用 | `invalid_payload` |
| 本地 roleKeys 软校验 | 当前角色不在 skill 允许范围内就拦截 | `role_mismatch` |
| ERP API 鉴权 | ERP 服务端最终判断是否允许写 | `401/403` 或业务错误 |
| 幂等键 | 防重复点击、重试、刷新造成重复写 | 重复事件返回已有结果或重复标记 |

这意味着即使 LLM 误判了工具，比如供应商说“帮我确认最优供应商”，模型尝试调用 `award_supplier_acceptance`，本地 `roleKeys` 校验也会拦住，ERP 端还会再次拒绝。

## 6. 模板如何按角色切换

模板不是多个 Agent，而是同一个 Agent 的 prompt 由多个片段组合：

```txt
最终 system prompt =
  基础安全边界模板
  + 采购主流程模板
  + 当前角色模板
  + 当前业务阶段模板
  + 可见任务卡说明
  + 当前允许 skills 摘要
```

建议的角色模板配置：

| 角色模板 | ERP 识别条件 | 主要任务卡 | 可用 skills |
|---|---|---|---|
| `design_user` | 申请人/设计人员 roleKey | 文件上传、解析确认、申请状态 | 查询、设计上传原生接口 |
| `design_approver` | 设计主管/审批 roleKey | 审批待办、审批意见 | 审批查询、审批通过/驳回 |
| `purchase_manager` | 采购主管 roleKey | 采购审批、拆单确认、供应商决策 | 审批、拆单、`dispatch_quote`、`award_supplier_acceptance` |
| `buyer` | 采购员 roleKey | 供应商范围确认、发布询价、报价汇总、提交比价、正式接单 | `dispatch_quote`、`submit_quote_results`、`award_supplier_acceptance`、`followup_status` |
| `supplier` | 供应商 roleKey 或 `partnerId` 存在 | 报价、接单、拒单、异常上报 | `supplier_reply`、`supplier_exception`、`followup_status` |
| `warehouse` | 仓库 roleKey | 到货确认、入库确认 | 到货/入库原生接口、`followup_status` |
| `quality` | 质检 roleKey | 质检反馈、异常说明 | 入库质检相关接口、`followup_status` |

模板切换建议用 deterministic resolver：

```python
def resolve_role_profile(erp_context, active_task=None):
    role_keys = set(erp_context["roleKeys"])
    if active_task and active_task.get("requiredRole"):
        return active_task["requiredRole"]
    if erp_context.get("partnerId"):
        return "supplier"
    if role_keys & ROLE_BUYER:
        return "buyer"
    if role_keys & ROLE_WAREHOUSE:
        return "warehouse"
    return "default_user"
```

如果一个 ERP 用户有多个角色，不建议让模型自动同时扮演多个角色。应该引入 `activeRole`：

- 用户从某张任务卡进入时，`activeRole` 由任务卡决定。
- 用户明确切换身份时，前端让用户选择“以采购员处理”或“以仓库处理”。
- 一次工具调用只使用一个 `activeRole`。
- ERP 服务端仍按 token 的完整权限和单据范围做最终判断。

## 7. Skill 暴露和执行可以分两层做

推荐两层都做：

### 7.1 路由前过滤

在给 LLM 的 `tools` 里只暴露当前角色可用的 tools 或 action 枚举。这样可以降低模型误触发概率。

示例：

```python
tools = available_skill_tools()
tools = filter_tools_by_role(tools, erp_context["roleKeys"], active_role)
```

### 7.2 执行前拦截

即使路由前过滤了，也必须保留执行前拦截。原因是：

- prompt 可能被用户诱导。
- 前端或历史消息可能带来旧 action。
- 模型可能构造错误参数。
- 多角色用户可能处在错误的 activeRole。

当前 CAI_GOU 已有执行前拦截雏形：`run_procurement_action_skill` 会读取 `erpContext.roleKeys`，并和 skill 的 `allowed_role_keys` 比对。

## 8. 为什么不是多 Agent

多角色模板不是多 Agent，原因有三点：

1. 没有多个独立目标。当前只有一个采购主 workflow，目标是推进同一条采购流程。
2. 没有多个自治记忆。不同角色看到的是同一套 ERP 权威状态和 CAI_GOU 会话事件副本。
3. 没有 Agent 之间互相发消息决策。真正的跨角色通信是 ERP/CAI_GOU 的事件和任务卡，不是多个模型互相协商。

更准确的叫法：

```txt
单 Agent 多角色运行时
Single Agent with role-gated skills and role-scoped templates
```

什么时候才算多 Agent：

- 采购 Agent 自动代表采购员发询价。
- 供应商 Agent 自动代表供应商谈价。
- 仓库 Agent 自动代表仓库确认到货。
- 它们有各自目标、记忆和工具，并通过消息协议互相沟通。

这个方案短期不建议。采购审批和下单是强权限业务，多 Agent 自治会增加越权、状态冲突和审计困难。

## 9. 当前 CAI_GOU 已有能力

已具备：

- `backend/app/agent/skills/erp_context.py`：读取 ERP `/getInfo`，规整角色上下文。
- `backend/app/agent/skills/procurement_actions.py`：为 action skill 声明角色、必填字段、幂等和失败策略。
- `backend/app/agent/service.py`：执行采购 action 前读取 ERP 上下文，并把 `erpContext` 放进 payload。
- `backend/app/agent/skills/registry.py`：统一 skill router prompt 和 tools。
- `/api/agent/procurement/actions/*`：当前用户 action 接口作为写 ERP 的统一边界。

未完全具备：

- 11 个 ERP 角色到 CAI_GOU 角色模板的完整映射。
- 按角色过滤 LLM tools 的路由前过滤。
- 前端按角色展示不同任务卡。
- 多角色用户的 `activeRole` 选择和审计。
- 仓库、质检、审批人的完整对话模板。

## 10. 建议的落地改造

### 10.1 新增角色配置

建议新增：

```txt
backend/app/agent/role_profiles.py
backend/app/agent/templates/base.md
backend/app/agent/templates/roles/buyer.md
backend/app/agent/templates/roles/supplier.md
backend/app/agent/templates/roles/warehouse.md
backend/app/agent/templates/roles/approver.md
```

`role_profiles.py` 负责：

- ERP `roleKeys` 到 `roleProfile` 的映射。
- 每个角色可见 task cards。
- 每个角色可用 skills。
- 多角色用户的 activeRole 决策。

### 10.2 新增模板拼接器

```python
def build_agent_system_prompt(erp_context, active_role, stage):
    return compose_prompt(
        base_template(),
        procurement_workflow_template(),
        role_template(active_role),
        stage_template(stage),
        skill_summary(active_role),
    )
```

模板里只写行为边界和业务话术，不写权限放行逻辑。权限必须在代码和 ERP 服务端做。

### 10.3 新增按角色过滤 tools

```python
def available_skill_tools_for_role(role_profile):
    tools = available_skill_tools()
    return filter_action_enum_and_tools(tools, role_profile.allowed_skills)
```

例如供应商只暴露：

- `procurement_query`
- `procurement_action.supplier_reply`
- `procurement_action.supplier_exception`
- `procurement_action.followup_status`

采购员暴露：

- `procurement_query`
- `procurement_action.dispatch_quote`
- `procurement_action.submit_quote_results`
- `procurement_action.award_supplier_acceptance`
- `procurement_action.followup_status`

### 10.4 前端任务卡按角色渲染

前端不要只靠自然语言输入触发关键动作。关键动作应该来自任务卡：

| 角色 | 任务卡 |
|---|---|
| 采购员 | 供应商范围确认、发布询价、报价汇总、提交 ERP、发起正式接单 |
| 供应商 | 报价提交、接单确认、拒单、异常上报 |
| 仓库 | 到货确认、入库确认 |
| 审批人 | 审批通过、审批驳回 |

任务卡里携带真实业务 ID，避免 LLM 从文本里猜 ID。

## 11. 权限混乱的防护规则

必须坚持这些规则：

- 一个请求只绑定一个 ERP token。
- 一个工具调用只使用一个 `activeRole`。
- LLM 不能生成或猜测关键业务 ID。
- 写操作必须来自真实任务卡、ERP 查询结果或 ERP 推送事件。
- 本地 `roleKeys` 只做软校验，ERP 服务端必须最终鉴权。
- 报价和正式接单永远分开。
- 采购员不能提交供应商报价，供应商不能确认采购决策。
- 管理员不等于业务角色，演示时应避免 admin 绕过业务链路。
- 所有 action 写入 `session_events`，包含 skillName、payload 摘要、ERP 返回、失败原因和幂等键。

## 12. 对当前项目的判断

当前项目不需要先做多 Agent。正确路线是：

```txt
ERP token 权威身份
  -> 单 Agent 读取角色上下文
  -> roleProfile 选择模板和任务卡
  -> role-gated skills 控制可用动作
  -> ERP 当前用户 API 最终鉴权
  -> workflow 管顺序、幂等、超时和重放
```

这样既能让不同角色看到不同对话体验，又不会把采购主流程交给多个自治 Agent 互相猜测。短期演示也更稳，因为核心链路仍由固定 workflow 兜底，角色灵活性由模板、任务卡和 skills 提供。
