# Agent 侧底座快速收敛执行计划

日期：2026-06-20

## 1. 目标修正

当前目标不是继续把所有旧大文件拆干净，也不是追 ERP 页面级采购闭环。

本阶段只做 Agent 侧底层架构和表层基础设施的收敛：

- trace 能回答“流程到哪了、谁在处理、卡在哪、下一步是什么”。
- task / workflow 能支撑不同角色的待办和动作流转。
- session 能承载常驻会话、关联会话和基础卡片。
- role queue / role attention / 小蓝点能在不点进会话的情况下预加载。
- 新 workflow 接入有清楚入口，不继续往 `SessionConversation.tsx`、`TaskCenter.tsx`、`AppSidebar.tsx` 里塞业务分支。
- 采购和设计暂时同属 `modules/procurement` 维护边界，不再为了组织结构提前细拆。

## 2. 新执行节奏

用户提出的加速策略是合理的：先规划结构，再连续写代码，最后集中测试和补遗留。

从本计划开始采用以下节奏：

1. 先写清楚结构和文件落点。
2. 编码阶段不每改一小处就跑完整测试。
3. 编码阶段只做当前态阅读、diff 范围控制和必要的人工复核。
4. 一批代码写完后，再集中跑测试。
5. 测试失败只补当前批次相关遗留，不顺手扩大重构范围。
6. 每个 checkpoint 必须能回退，提交信息要清楚表达该批次目的。

### 2.1 编码期间暂停的动作

以下动作先暂停，除非遇到明显语法风险或用户要求：

- 每个小改动后都跑 `pytest`。
- 每个小改动后都跑前端 `typecheck`。
- 每改一处就同步更新长篇迁移文档。
- 为了压行数继续拆非当前目标的大文件。
- 为兼容旧测试反复新增 wrapper 后再围绕 wrapper 补门禁。

### 2.2 编码期间仍然保留的动作

以下动作不能省：

- 修改前读当前文件和调用链。
- 不碰无关脏文件。
- 不把 ERP 主流程改成 Agent 主导。
- 不把新业务分支写回旧大组件。
- 每个批次结束前检查 `git diff --cached` 或等价 staged 范围。
- 最终集中验证失败时，只修与本批次相关的问题。

## 3. 当前已完成基线

截至本计划创建时，已有以下 Agent 底座 checkpoint：

- 后端模块注册失败隔离。
- 前端 task card、session card、timeline renderer、role attention、sidebar visibility、conversation interaction、input route 等默认注册器已经模块化。
- task / workflow 卡片动作统一通过 `platform/tasks` helper。
- task action 成功后的 `onRefresh` 和小蓝点广播已改为 best-effort 副作用。
- role attention 通知已有 safe helper。
- 小蓝点刷新事件已支持按 `sourceId` 只刷新对应 provider，并合并回当前 summary。

这些能力作为后续 workflow 开发入口，不再重复实现。

## 4. 代码批次规划

### 批次 A：规则和示例纠偏

目的：

- 清除文档里和现有规则冲突的示例。
- 让后续开发者看到的模板就是正确入口。

具体动作：

- 把 `docs/开发者/2026-06-18_任务与Workflow开发模板.md` 里审批卡示例从 `transitionWorkflowStep()` 改为 `transitionWorkflowStepFromCard()`。
- 明确业务 task card 不直接 import `@/lib/api` 的运行时 task/workflow 动作。
- 明确小蓝点刷新事件带 `sourceId` 时为局部刷新。
- 如果已有静态门禁覆盖，不新增重复门禁。

不做：

- 不改真实审批业务逻辑。
- 不新增 workflow API。
- 不跑完整测试，留到集中验证。

### 批次 B：SessionConversation 新增入口冻结

目的：

- 阻止后续 workflow 开发继续改会话大壳。
- 不急着把旧兼容逻辑全部拆掉。

具体动作：

- 复核 `SessionConversation.tsx` 当前业务直连 import。
- 把“允许保留的历史直连 import”登记成冻结清单。
- 新增静态规则：冻结清单之外，不允许新增业务模块直连 import。
- 对已经走 registry 的能力维持现状：session card、timeline renderer、conversation interaction、input route。

不做：

- 不把所有旧面板强行迁入新 registry。
- 不拆供应商大面板、生产工单生成面板等旧兼容模块。
- 不为了减少行数修改用户可见交互。

### 批次 C：trace / role attention 接入模板补齐

目的：

- 让后续每个 workflow owner 可以照模板接 trace 和小蓝点。

具体动作：

- 在 Agent 文档中补一个最小接入模板：
  - 后端事件或状态变更写 trace。
  - 后端 role queue provider 返回当前角色待办摘要。
  - 前端 role attention provider 只读 summary，不拉完整列表。
  - 业务动作完成后调用 safe sourceId 刷新。
- 模板只写通用步骤，不替具体业务 owner 决策状态机。

不做：

- 不为每个未来 workflow 预生成空目录。
- 不提前拆采购/设计 owner。

### 批次 D：采购/设计 Agent 侧最小验收链路整理

目的：

- 不追 ERP 页面级闭环，但能让 Agent 侧解释采购流程状态。

具体动作：

- 梳理当前 trace 可用关联键：
  - `correlation_id`
  - `requestNo`
  - `orderNo`
  - `partNo`
  - `moldNo`
  - `designOrderId`
- 检查设计角色能看到的 trace 字段是否只包含状态、责任角色、阻塞点、下一步动作。
- 整理采购人员常用入口：
  - 待拆单
  - 询价中
  - 报价待确认
  - 已下单
  - 待供应商接单
  - 已接单 / 已拒单
  - 发货 / 异常 / 到货
  - ERP 回写失败 / 待重试

不做：

- 不暴露敏感比价细节给设计角色。
- 不把 ERP 权威状态迁入 Agent。
- 不强行验收 ERP 页面。

## 5. 集中验证计划

代码批次 A-D 写完后，再统一验证。

建议集中验证命令：

```powershell
.\agent\.venv\Scripts\python.exe -m pytest agent\tests\test_procurement_event_dispatcher.py agent\tests\test_procurement_trace_projection.py agent\tests\test_workflow_service.py agent\tests\test_agent_task_role_queue.py agent\tests\test_session_sidebar.py agent\tests\test_task_center_frontend_static.py agent\tests\test_architecture_project_boundaries.py agent\tests\test_architecture_size_budgets.py -q
```

```powershell
npm --prefix agent/frontend run typecheck
```

如果失败：

- 先按失败归属分类：代码错误、门禁过严、文档未同步、旧脏文件影响。
- 只修本批次引入的问题。
- 不顺手继续拆大文件。
- 修完后只重跑失败相关测试，再跑一次集中验证。

## 6. 提交策略

采用较少但更完整的 checkpoint：

- 一个批次可以包含多个文件，但必须围绕同一个目的。
- 每个 commit 都要能解释“为了什么改、改了哪里、如何回退”。
- 不把 `next-env.d.ts`、根 `docs/README.md`、数据库文档或用户未确认的无关改动带入提交。

推荐 commit 粒度：

- `docs(agent): align workflow task action template`
- `test(agent): freeze session conversation business imports`
- `docs(agent): add workflow trace attention integration guide`
- `feat(agent): complete procurement trace acceptance scaffolding`

## 7. 风险控制

### 7.1 跳过中途测试的风险

风险：

- 多处改动叠加后，最终失败定位成本上升。
- TypeScript 小错误可能堆积。
- 架构门禁可能一次爆多个点。

控制方式：

- 每批次范围要小于“一整条业务链路”。
- 不做跨 ERP/Agent 的同时修改。
- 不做 UI 大改和后端状态机大改同时提交。
- 每批次保留清楚的 diff 边界。

### 7.2 过度规划的风险

风险：

- 文档写太细，代码推进变慢。

控制方式：

- 本计划只约束接下来几个批次。
- 不再为尚未确定 owner 的 workflow 预设复杂目录。
- 后续文档只更新“开发者必须遵守的入口和禁区”，不记录每一小步过程。

## 8. 当前下一步

按本计划，下一步先执行批次 A：

1. 修正任务与 workflow 开发模板里的低层 API 示例。
2. 只做必要静态规则同步。
3. 暂不运行完整测试。
4. 批次 A 完成后继续批次 B，等 A-D 结束再集中验证。

