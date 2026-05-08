# 采购审批后端接入方案 v2

**日期**：2026-05-08

## 1. 文档目标

本文用于明确 `management-system` 中“采购审批”第一版的后端接入方案。

本方案建立在以下前提上：

- 采购主流程口径以 [2026-05-08-procurecrab-unified-procurement-process-design.md](D:\wzd\111\management-system\doc\w\采购仓储\第7版\2026-05-08-procurecrab-unified-procurement-process-design.md) 为准
- 第一版 `采购审批` 只覆盖 `采购申请`
- 第一版页面只服务“审批人待办处理”
- 审批人按“角色”分配
- 第一版只做“采购主管单级审批”

本文重点回答：

1. 采购审批和统一采购主流程如何不冲突
2. 应该复用现有 `workflow`，还是再迁入一套 `shenpi`
3. 采购申请应如何接入审批
4. 驳回如何处理，才不破坏第 7 版流程设计
5. 第一版具体需要改哪些表、服务、接口

---

## 2. 结论

本次 `采购审批` 第一版采用以下方案：

1. 复用 `management-system` 现有 `workflow` 作为审批底座
2. 不整体迁入 `total/shenpi` 的独立审批表和页面
3. `采购审批` 只作为采购域下的一个审批业务视图
4. 审批结果不进入采购主流程状态，只作为独立审批状态存在
5. `采购申请` 主单只表达“审批确认节点是否完成”，不表达“已驳回”等审批语义

一句话总结：

**采购审批是采购主流程中“审批确认”节点的实现机制，不是另一套主流程状态。**

---

## 3. 为什么不能直接把驳回写进主流程状态

在 [2026-05-08-procurecrab-unified-procurement-process-design.md](D:\wzd\111\management-system\doc\w\采购仓储\第7版\2026-05-08-procurecrab-unified-procurement-process-design.md) 中，核心原则已经明确：

- 采购主流程只有 9 个节点
- 每个节点只有两种状态：
  - 未完成
  - 已完成
- 驳回、异常、补资料、暂停等情况不能直接混进主流程状态
- 不建议继续并存多套主流程状态

因此，本次不能把 `purchase_request.status` 再扩成：

- 待审批
- 已通过
- 已驳回
- 执行中
- 已完成

这种扩法会带来两个问题：

1. 审批状态和采购主流程状态混在一起
2. 与第 7 版“节点状态与异常状态分离”的设计冲突

所以本次必须拆成两条线：

### 3.1 采购主流程线

用于表达“审批确认节点是否完成”。

### 3.2 审批业务线

用于表达“这一轮审批目前是待审批、已通过还是已驳回”。

---

## 4. 参考项目结论

### 4.1 `total/shenpi`

`shenpi` 是一个轻量审批中心，负责：

- 审批类型定义
- 审批工单流转
- 审批节点记录
- 审批通过/驳回
- 回调业务系统

它本身并不决定采购主流程状态，只负责输出：

- `pending`
- `approved`
- `rejected`

真正的业务状态由回调方决定。

### 4.2 `total/procurecrab`

`procurecrab` 中的审批接入方式说明了一件关键事情：

- 审批通过后，业务继续向后执行
- 审批驳回后，业务记录保留
- 采购员可修改后重新提交

这说明“驳回”应该理解为：

- 当前审批轮次未通过
- 业务单据未完成审批确认
- 业务可被修改并再次发起审批

而不是：

- 删除单据
- 终结主流程
- 写入另一条采购主流程状态

---

## 5. 采购审批第一版范围

### 5.1 业务范围

只覆盖：

- `采购申请`

不覆盖：

- 价格变更审批
- 交期确认审批
- 设计导入审批
- 仓储审批

### 5.2 页面范围

只做：

- 审批人待办处理页

暂不做：

- 发起人“我发起的审批”
- 审批类型管理页
- 多业务统一审批中心

### 5.3 流程范围

只做：

- 单级审批
- 采购主管角色审批

暂不做：

- 多级审批
- 条件审批
- 知会节点
- 超时自动通过
- AI 协作频道

---

## 6. 总体方案

### 6.1 采用现有 workflow 作为审批底座

继续复用现有表：

- `wf_process_definition`
- `wf_node_definition`
- `wf_process_instance`
- `wf_approval_record`
- `wf_todo_task`

原因：

1. 已经接了用户、角色、待办、审批记录
2. 已经和系统登录鉴权打通
3. 前端已有 `workflow` 查询和审批处理能力
4. 比直接迁入第二套 `shenpi` 风险更低

### 6.2 采购审批作为业务适配层

本次不再把 `采购审批` 做成独立审批系统，而是：

- 前台名称：`采购审批`
- 后台底层：复用 `workflow`
- 业务适配对象：`purchase_request`

可以理解成：

- `workflow` 是审批引擎
- `采购审批` 是采购业务场景下的审批入口

### 6.3 审批结果独立于采购主流程状态

这一条是本方案最重要的约束。

采购申请的审批结果独立保存为：

- `pending`
- `approved`
- `rejected`
- `cancelled`

采购主流程状态只表达：

- 审批确认节点是否完成

---

## 7. 状态设计

### 7.1 采购主流程状态

`purchase_request.status` 第一版只承担“审批确认节点”的主流程表达。

建议口径：

- `0`：审批确认中
- `1`：审批确认已完成
- `4`：已取消

说明：

- `0` 不再简单理解为“待审批”，而是“审批确认节点尚未完成”
- `1` 表示审批已通过，可以进入后续采购执行流程
- `4` 为业务取消

第一版不建议新增：

- `已驳回`
- `执行中`
- `已完成`

这些状态后续应该由更高层采购主单/执行分组流程承接，而不是继续塞到旧申请单头状态中。

### 7.2 审批业务状态

新增独立审批状态字段：

- `approval_status`

建议值：

- `pending`
- `approved`
- `rejected`
- `cancelled`

这个字段只表达“当前审批轮次结果”，不表达采购主流程节点。

### 7.3 驳回语义

驳回后：

- `purchase_request.status` 仍保持 `0`
- `approval_status = 'rejected'`

这表示：

- 审批确认节点未完成
- 当前审批轮次已驳回
- 申请人可修改后重新提交

这和第 7 版主流程设计完全一致。

---

## 8. 数据结构改造

### 8.1 `purchase_request` 表新增字段

建议新增：

- `workflow_instance_id BIGINT`
  - 当前有效审批实例 ID

- `approval_status VARCHAR(32)`
  - 审批状态
  - `pending/approved/rejected/cancelled`

- `approval_comment TEXT`
  - 最近一次审批意见

- `last_approval_time TIMESTAMP`
  - 最近一次审批处理时间

### 8.2 现有字段保留方式

保留现有字段：

- `approval_id`
- `approval_name`
- `approval_time`

但语义调整为：

- 最近一次审批处理人 ID
- 最近一次审批处理人名称
- 最近一次审批处理时间

不再理解成固定的唯一审批人。

### 8.3 workflow 表暂不扩展

第一版原则上不改 `wf_*` 主表结构，只新增一条流程定义和节点定义。

这样可以降低接入风险。

---

## 9. 流程定义设计

### 9.1 流程编码

新增固定流程：

- `process_code = purchase_request_approval`
- `process_name = 采购申请审批`

### 9.2 节点定义

第一版固定 3 个节点：

1. `start`
2. `purchase_manager_approval`
3. `end`

### 9.3 审批人分配方式

审批人按角色分配。

配置方式：

- `approver_type = role`
- `role_ids = 采购主管角色ID`

说明：

- 不是按具体用户写死
- 如果某角色下有多个用户，第一版沿用现有 workflow 待办分发逻辑

---

## 10. 业务流程

### 10.1 创建采购申请

流程：

1. 用户创建采购申请
2. 保存 `purchase_request`
3. 默认写入：
   - `status = 0`
   - `approval_status = 'pending'`
4. 自动发起 `purchase_request_approval`
5. 保存：
   - `workflow_instance_id`
6. 根据采购主管角色生成待办

### 10.2 审批通过

流程：

1. 审批人处理待办
2. `workflow` 记录审批通过
3. 当前流程结束
4. 回写采购申请：
   - `status = 1`
   - `approval_status = 'approved'`
   - `approval_comment = 审批意见`
   - `approval_id / approval_name / approval_time`
   - `last_approval_time`

结果：

- 审批确认节点完成
- 采购申请可进入后续拆单分组或执行流程

### 10.3 审批驳回

流程：

1. 审批人处理待办
2. `workflow` 记录审批驳回
3. 当前流程结束
4. 回写采购申请：
   - `status = 0`
   - `approval_status = 'rejected'`
   - `approval_comment = 驳回意见`
   - `approval_id / approval_name / approval_time`
   - `last_approval_time`

结果：

- 审批确认节点仍未完成
- 采购申请保留
- 申请人可修改后重新提交

### 10.4 修改后重新提交

流程：

1. 申请人修改被驳回的采购申请
2. 调用重新提交审批
3. 新建一条新的 workflow 实例
4. 回写：
   - `approval_status = 'pending'`
   - `approval_comment = NULL 或清空`
   - `workflow_instance_id = 新实例`
   - `status = 0`

说明：

- 历史审批记录保留在旧实例中
- 当前主单只指向最新有效审批实例

### 10.5 取消采购申请

流程：

1. 业务取消采购申请
2. 若存在未完成审批实例，则同步取消 workflow
3. 回写：
   - `status = 4`
   - `approval_status = 'cancelled'`

---

## 11. 服务改造建议

### 11.1 `PurchaseRequestService`

需要改造的主要方法：

- `add_purchase_request_services`
  - 创建采购申请后自动发起审批流程

- 新增 `resubmit_purchase_request_approval_services`
  - 用于驳回后重提

- `cancel_purchase_request_services`
  - 若有运行中的 workflow，同步取消

### 11.2 新增采购审批业务钩子服务

建议新增：

- `PurchaseApprovalHookService`

职责：

- `on_approved`
- `on_rejected`
- `on_cancelled`

这个服务专门负责 workflow 审批结果回写 `purchase_request`。

这样可以避免把采购业务逻辑硬写进通用 `WorkflowService`。

### 11.3 `WorkflowService`

`WorkflowService` 建议只保留通用职责：

- 启动流程
- 推进流程
- 生成待办
- 记录审批

审批完成后通过业务钩子分发：

- `business_type='purchase_request'` 时调用 `PurchaseApprovalHookService`

---

## 12. 接口设计

### 12.1 采购审批待办列表

建议新增：

- `GET /purchase/approval/todo/list`

用途：

- 查询当前审批人的采购申请待办

底层：

- 查询 `wf_todo_task`
- 固定筛选 `business_type = 'purchase_request'`

返回内容建议包含：

- `task_id`
- `instance_id`
- `business_id`
- `business_no`
- `title`
- `applicant_name`
- `department`
- `total_amount`
- `expected_date`
- `created_at`
- `node_name`

### 12.2 采购审批详情

建议新增：

- `GET /purchase/approval/task/{task_id}`

返回：

- 采购申请主单
- 采购申请明细
- 当前审批实例
- 审批记录时间线

### 12.3 审批通过

建议新增：

- `POST /purchase/approval/approve`

入参：

- `taskId`
- `comment`

处理：

1. 调 workflow 通过
2. 若流程结束，回写采购申请状态

### 12.4 审批驳回

建议新增：

- `POST /purchase/approval/reject`

入参：

- `taskId`
- `comment`

处理：

1. 调 workflow 驳回
2. 回写采购申请审批状态为 `rejected`

### 12.5 重新提交审批

建议新增：

- `POST /purchase/request/{id}/resubmit-approval`

前置条件：

- `approval_status = 'rejected'`

处理：

1. 校验当前采购申请允许重提
2. 创建新审批实例
3. 更新当前主单审批状态

---

## 13. 页面与接口的边界

第一版前端页面叫：

- `采购审批`

但这个页面不直接操作 `wf_*` 通用接口，而是走采购域专属接口。

原因：

1. 页面展示字段是采购申请语义，不是通用审批语义
2. 后续可以补采购明细、金额、来源信息、变更摘要
3. 可以避免把 workflow 原始字段直接暴露给采购前端

也就是说：

- 底层是统一审批引擎
- 页面是采购业务视图

---

## 14. 为什么第一版不直接迁入 shenpi

虽然 `shenpi` 的业务审批能力更完整，但第一版不建议整体迁入，原因如下：

### 14.1 系统里已经有 workflow

当前 `management-system` 已存在：

- 审批流程定义
- 审批待办
- 审批记录
- 角色分配

如果再整体迁入 `shenpi`，就会出现两套审批底座。

### 14.2 第一版范围很小

本次只做：

- 采购申请
- 单级角色审批
- 审批人待办页

这类复杂度完全可以由现有 workflow 承接。

### 14.3 先统一，再增强

更合理的顺序是：

1. 先统一审批底座
2. 先打通采购申请审批
3. 后续如果需要，再把 `shenpi` 的增强能力迁入 workflow

后续可迁入的增强能力包括：

- 条件跳步
- `notify` 知会节点
- 审批回调
- AI 协作频道
- 外部系统推送
- 超时策略

---

## 15. 实施顺序建议

建议按以下顺序落地：

### 第 1 步：补字段

给 `purchase_request` 增加：

- `workflow_instance_id`
- `approval_status`
- `approval_comment`
- `last_approval_time`

### 第 2 步：初始化审批流程定义

创建：

- `purchase_request_approval`
- 采购主管审批节点

### 第 3 步：接入采购申请自动发起审批

在新增采购申请后自动调用 workflow 启动流程。

### 第 4 步：补采购审批专用接口

新增：

- 待办列表
- 详情
- 通过
- 驳回
- 重提

### 第 5 步：补审批结果回写服务

新增：

- `PurchaseApprovalHookService`

### 第 6 步：前端接采购审批页

采购菜单新增：

- `采购审批`

只接审批人待办处理能力。

### 第 7 步：补旧数据兼容

为已有采购申请补默认审批状态：

- 若历史是旧“待审批”，映射为：
  - `status = 0`
  - `approval_status = 'pending'`

- 若历史是旧“已审批”，映射为：
  - `status = 1`
  - `approval_status = 'approved'`

---

## 16. 最终口径

本次 `采购审批` 第一版的最终口径如下：

- `采购审批` 只是采购域下的审批入口，不是第二套审批系统
- 底层复用现有 `workflow`
- 第一版只覆盖 `采购申请`
- 审批人按角色分配
- 第一版只做采购主管单级审批
- 驳回不进入采购主流程状态
- `purchase_request.status` 只表达“审批确认节点是否完成”
- `approval_status` 单独表达审批轮次结果
- 驳回后采购申请保留，允许修改后重新提交

这套方案与第 7 版统一采购主流程设计兼容，适合作为第一阶段接入基线。
