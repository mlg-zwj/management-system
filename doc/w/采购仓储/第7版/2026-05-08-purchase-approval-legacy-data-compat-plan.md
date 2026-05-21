# 采购审批兼容旧待审批数据方案

**日期**：2026-05-08

## 1. 文档目标

本文用于解决当前 `采购审批` 页面“没有数据”的问题，并给出一套**不违背第 7 版统一采购主流程设计**的兼容方案。

本文重点回答：

1. 为什么 `采购审批` 页面当前没有数据
2. 当前数据库里的真实状态是什么
3. 如何在不破坏统一主流程设计的前提下，让现有待审批数据先显示出来
4. 后续如何从“兼容模式”平滑过渡到正式 workflow 模式

---

## 2. 必须遵守的大前提

本方案必须严格服从：

- [2026-05-08-procurecrab-unified-procurement-process-design.md](D:\wzd\111\management-system\doc\w\采购仓储\第7版\2026-05-08-procurecrab-unified-procurement-process-design.md)

尤其是以下原则不能破坏：

1. 采购主流程统一采用 9 节点口径
2. 每个主节点只有：
   - 未完成
   - 已完成
3. 驳回、异常、补资料等，不进入主流程状态
4. 不再并存多套采购主流程状态

所以本次兼容方案只解决：

- `采购审批` 页面如何先看见待审批主单

不会把：

- 驳回
- 异常
- workflow 中间状态

重新塞回采购主流程状态。

---

## 3. 本次查库结论

已直接查询 PostgreSQL 数据库，得到以下结论：

### 3.1 当前数据库中的待审批采购主单是旧口径数据

`purchase_request` 表中存在：

- `status = 0` 的待审批数据，共 `4` 条

样例：

- `PR20260507143123`
- `PR20260507133315`
- `PR20260507131941`
- `PR20260506163955`

### 3.2 当前库还没有接入新审批字段

`purchase_request` 表中当前**不存在**以下字段：

- `workflow_instance_id`
- `approval_status`
- `approval_comment`
- `last_approval_time`

这说明采购审批新方案对应的 schema 迁移尚未落库。

### 3.3 当前库没有采购申请的 workflow 实例

数据库中：

- `wf_process_instance` 里 `business_type='purchase_request'` 的数量为 `0`
- `wf_todo_task` 里 `business_type='purchase_request' AND status='pending'` 的数量为 `0`

这说明现有旧待审批采购主单**没有进入 workflow 审批引擎**。

### 3.4 当前库里没有采购主管角色

现有 `sys_role` 中只有：

- `admin`
- `common`
- `repair_initiator`
- `repair_approver`
- `repair_handler`
- `repair_acceptor`
- `repair_admin`
- `material_supplier`

当前库里还没有：

- `采购主管`
- `purchase_manager`

这意味着即使创建了流程定义，也还没有正式审批角色可用于待办分配。

---

## 4. 根因分析

`采购审批` 页面当前没有数据，不是前端渲染问题，也不是统一主流程设计问题，而是**数据链路尚未完成切换**。

当前实际上存在两套“待审批”来源：

### 4.1 旧来源

来自：

- `purchase_request.status = 0`

这代表：

- 审批确认节点尚未完成

这是旧的待审批口径。

### 4.2 新来源

来自：

- `wf_todo_task.business_type='purchase_request'`
- `wf_todo_task.status='pending'`

这代表：

- 已进入 workflow，并已分配给审批人

这是新采购审批页当前查询的来源。

### 4.3 当前冲突点

现状是：

- 旧待审批主单存在
- 新 workflow 待办不存在

因此：

- `采购主单页` 能看到“待审批”
- `采购审批页` 查不到任何数据

这就是当前问题的根因。

---

## 5. 方案目标

本次目标不是直接做完整迁移，而是分阶段解决：

### 第一目标

让 `采购审批` 页面**先能显示当前数据库里的待审批采购主单**。

### 第二目标

后续逐步把旧待审批数据补建成 workflow 实例和待办任务。

### 第三目标

最终让 `采购审批` 页面完全切换到 workflow 作为唯一待办来源。

---

## 6. 推荐方案

推荐采用：

**“兼容显示旧待审批主单 + 后续补 workflow 底座”** 的两阶段方案。

即：

### 阶段 A：兼容模式

`采购审批` 页面同时支持两类数据来源：

1. workflow 正式待办
2. 旧 `purchase_request.status=0` 待审批主单

### 阶段 B：正式模式

待数据库字段、角色、流程定义和历史数据补偿都完成后：

- `采购审批` 页面只查 workflow

这是最稳妥也最符合当前实际情况的方式。

---

## 7. 阶段 A：兼容模式设计

### 7.1 列表查询口径

`采购审批` 列表建议改为：

#### 第一部分：正式 workflow 待办

来源：

- `wf_todo_task`

筛选条件：

- `business_type = 'purchase_request'`
- `status = 'pending'`

#### 第二部分：旧待审批主单

来源：

- `purchase_request`

筛选条件：

- `status = 0`

并且：

- 当前尚未绑定 workflow
- 或数据库还未具备 workflow 相关字段

### 7.2 列表合并方式

页面上统一展示成“采购审批待办”。

但每条数据增加一个来源标记：

- `source_mode = workflow`
- `source_mode = legacy_pending`

这样后端和前端都能区分：

- 这条待办是正式 workflow
- 还是旧待审批兼容数据

### 7.3 兼容数据在页面上的展示文案

建议在兼容数据上显示：

- `待审批（兼容）`

或者：

- `待审批`

并在详情区标记：

- `审批来源：旧待审批主单`

避免用户误以为它已经正式进入 workflow。

---

## 8. 阶段 A 的操作策略

兼容模式下，旧待审批数据不建议直接做“原地审批通过/驳回”，而建议采用：

### 方案 A1：点击审批时自动补建 workflow

流程如下：

1. 用户在 `采购审批` 页看到旧待审批主单
2. 点击 `查看` 或 `通过/驳回`
3. 后端先检查这条主单是否已有 workflow 实例
4. 如果没有：
   - 自动补建 `wf_process_instance`
   - 自动创建 `wf_todo_task`
5. 然后继续走标准 workflow 审批处理

这是推荐方案。

优点：

- 用户体验一致
- 审批动作仍然统一走 workflow
- 不需要维护两套审批处理逻辑

### 方案 A2：兼容数据只可查看，不可审批

这个方案不推荐。

因为它只是让页面“看见数据”，但审批人仍然没法工作。

---

## 9. 阶段 A 的实现建议

### 9.1 后端服务改造

建议改造 `PurchaseApprovalService.get_todo_list_services`：

1. 先查 workflow 待办
2. 再查旧 `purchase_request.status=0`
3. 若 `purchase_request` 表不存在 workflow 字段，则按兼容模式查
4. 合并返回

### 9.2 详情接口改造

`GET /purchase/approval/task/{taskId}` 目前只适用于 workflow task。

建议新增兼容详情接口能力：

- 若是 workflow 待办，按 taskId 查
- 若是兼容旧待审批主单，则允许按 requestId 进入详情

推荐做法：

- 新增 `GET /purchase/approval/request/{requestId}`

这样兼容数据可直接按采购主单查看详情。

### 9.3 审批动作改造

对于兼容旧待审批数据：

- 点击通过/驳回时
- 先自动补建 workflow 实例和待办
- 再调用现有 workflow 审批服务

---

## 10. 阶段 B：正式模式设计

当以下条件全部满足后，可以退出兼容模式：

1. `purchase_request` 表已完成新字段迁移
2. 已创建 `采购主管` 角色
3. 已有 `purchase_request_approval` 流程定义
4. 历史 `status=0` 主单已补建 workflow 实例和待办

到那时：

- `采购审批` 页面只查 workflow
- 不再兼容 `purchase_request.status=0` 直查

---

## 11. 必须补的数据库项

要走正式模式，至少要补以下内容：

### 11.1 `purchase_request` 字段迁移

新增：

- `workflow_instance_id`
- `approval_status`
- `approval_comment`
- `last_approval_time`

### 11.2 角色数据

新增采购审批角色，例如：

- `purchase_manager`

### 11.3 流程定义数据

新增：

- `purchase_request_approval`

节点：

1. `start`
2. `purchase_manager_approval`
3. `end`

### 11.4 历史数据补偿

扫描：

- `purchase_request.status = 0`

为其补建：

- `wf_process_instance`
- `wf_todo_task`

---

## 12. 推荐实施顺序

建议按以下顺序推进：

### 第 1 步

先改 `采购审批` 列表查询，兼容显示旧待审批主单。

### 第 2 步

增加兼容详情能力：

- workflow 待办详情
- 旧待审批主单详情

### 第 3 步

增加“审批时自动补建 workflow”逻辑。

### 第 4 步

补 PostgreSQL migration SQL：

- `purchase_request` 审批字段

### 第 5 步

补角色初始化 SQL：

- `采购主管`

### 第 6 步

补历史待审批数据回填脚本。

### 第 7 步

切换 `采购审批` 页面到纯 workflow 查询。

---

## 13. 最终口径

本次兼容方案的最终口径如下：

1. `采购审批` 页面当前没数据，根因是历史待审批主单没有进入 workflow
2. 当前 PostgreSQL 库尚未落 `purchase_request` 新审批字段
3. 当前 PostgreSQL 库尚未创建采购审批角色
4. 现阶段最合理的做法是：
   - 先兼容显示旧 `purchase_request.status=0` 数据
   - 但审批动作尽量统一走 workflow
5. 这套兼容方案不破坏第 7 版统一采购主流程设计
6. 最终目标仍然是：
   - `采购审批` 页面只查 workflow 待办

这份方案应作为当前“采购审批无数据”问题的处理基线。
