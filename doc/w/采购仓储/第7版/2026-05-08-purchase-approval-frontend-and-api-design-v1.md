# 采购审批页面与接口设计 v1

**日期**：2026-05-08

## 1. 文档目标

本文用于定义 `management-system` 中“采购审批”第一版的前端页面结构、交互方式，以及后端接口出参结构。

本设计与以下文档配套：

- [2026-05-08-procurecrab-unified-procurement-process-design.md](D:\wzd\111\management-system\doc\w\采购仓储\第7版\2026-05-08-procurecrab-unified-procurement-process-design.md)
- [2026-05-08-purchase-approval-backend-integration-v2.md](D:\wzd\111\management-system\doc\w\采购仓储\第7版\2026-05-08-purchase-approval-backend-integration-v2.md)

本文重点回答：

1. `采购审批` 页面第一版长什么样
2. 审批人处理待办时需要看到哪些信息
3. 接口应该返回什么结构，前端最省心
4. 页面如何与现有采购申请页分工

---

## 2. 页面定位

### 2.1 页面名称

- `采购审批`

### 2.2 页面角色

第一版仅服务：

- 审批人

不服务：

- 发起人查看“我提交的审批”
- 审批流程设计人员
- 系统级统一审批管理员

### 2.3 页面目标

让采购主管可以在一个页面里完成以下动作：

1. 查看待自己审批的采购申请
2. 快速判断申请内容
3. 查看采购申请明细
4. 查看历史审批记录
5. 通过或驳回

---

## 3. 第一版范围

### 3.1 只覆盖采购申请

业务类型固定：

- `purchase_request`

### 3.2 只做单级审批

流程固定：

- 采购主管审批

### 3.3 只做待办处理

页面只处理：

- `待我审批`

不做：

- `我发起的审批`
- `历史全部审批`
- `审批类型配置`
- `多业务审批中心`

---

## 4. 页面结构设计

第一版建议使用单页双层结构：

1. 顶部筛选区
2. 中间待办列表
3. 右侧或弹窗详情区

为了贴合当前 `ruoyi-fastapi-frontend` 现有风格，建议先采用：

- 列表页 + 详情弹窗

而不是复杂的左右分栏工作台。

### 4.1 顶部筛选区

建议字段：

- 申请单号
- 申请人
- 部门
- 提交日期范围

第一版可以不放太多条件，避免复杂化。

建议第一版保留：

- 申请单号
- 申请人

### 4.2 待办列表区

列表每行代表一条待审批任务，而不是单纯一条采购申请表头。

但展示语义仍然以采购申请为主。

建议列：

- 申请单号
- 申请标题
- 申请人
- 申请部门
- 关联模具
- 物料种类摘要
- 预估金额
- 期望到货日期
- 当前审批节点
- 提交时间
- 操作

操作按钮建议：

- `查看`
- `通过`
- `驳回`

### 4.3 详情弹窗

点击 `查看` 或 `通过/驳回` 前，打开详情弹窗。

详情弹窗建议拆 4 个区块：

1. 申请摘要
2. 明细列表
3. 审批记录
4. 审批操作区

---

## 5. 页面详情设计

### 5.1 申请摘要区

建议展示：

- 申请单号
- 申请标题
- 申请人
- 申请部门
- 关联模具编号
- 模具名称
- 预估金额
- 期望到货日期
- 审批状态
- 审批节点
- 创建时间
- 备注

如果有：

- 来源系统
- 来源类型
- 变更原因类型
- 紧急程度

也建议展示，但放在次级信息位置。

### 5.2 明细列表区

审批人最关心的是申请的实际采购内容，所以明细必须比通用 workflow 页面更完整。

建议列：

- 序号
- 物料种类
- 零件编号
- 零件名称
- 物料/材质
- 规格/尺寸
- 数量
- 单位
- 库存
- 缺口
- 采购状态
- 候选供应商摘要

如果第一版字段拿不全，最少也要保证：

- 物料/材质
- 规格/尺寸
- 数量
- 单位

### 5.3 审批记录区

建议用时间线展示：

- 发起人提交
- 当前审批节点处理记录
- 历史驳回记录
- 重提记录

每条记录包含：

- 节点名称
- 操作人
- 操作类型
- 意见
- 时间

### 5.4 审批操作区

仅当任务仍为待审批时显示。

建议包含：

- 审批意见输入框
- `通过` 按钮
- `驳回` 按钮

交互规则：

- `通过` 可不强制填写意见
- `驳回` 必须填写意见

---

## 6. 页面文案口径

为避免和主流程状态冲突，页面中要严格区分：

### 6.1 主流程节点口径

页面中的“当前节点”建议显示：

- `审批确认`

### 6.2 审批结果口径

页面中的“审批状态”建议显示：

- `待审批`
- `已通过`
- `已驳回`
- `已取消`

也就是说：

- 主流程是“审批确认节点”
- 审批状态是“当前审批轮次结果”

不要把页面文案写成：

- 流程状态：已驳回

建议写成：

- 当前节点：审批确认
- 审批状态：已驳回

---

## 7. 与现有采购申请页的分工

现有页面：

- [purchase/request/index.vue](D:\wzd\111\management-system\ruoyi-fastapi-frontend\src\views\purchase\request\index.vue)

当前已有：

- 新增采购申请
- 修改采购申请
- 删除采购申请
- 审批
- 取消
- 进入拆单分组

本次建议分工调整如下：

### 7.1 采购申请页负责

- 发起采购申请
- 修改采购申请
- 查看采购申请
- 取消采购申请
- 被驳回后修改并重新提交

### 7.2 采购审批页负责

- 审批人待办列表
- 采购申请审批详情
- 审批通过
- 审批驳回

### 7.3 采购申请页中建议弱化的按钮

现有 `审批` 按钮建议后续弱化或移除，避免申请页和采购审批页都能处理审批。

建议目标状态：

- 申请人在申请页不直接处理审批
- 审批人在采购审批页处理审批

---

## 8. 前端路由与目录建议

### 8.1 页面目录

建议新增：

- `src/views/purchase/approval/index.vue`

### 8.2 API 目录

建议新增：

- `src/api/purchase/approval.js`

### 8.3 菜单命名

采购菜单下新增：

- `采购审批`

---

## 9. API 设计原则

第一版不建议前端直接使用通用 workflow 接口，而是通过采购域专属接口访问。

原因：

1. 采购审批页需要采购语义字段
2. 通用 workflow 接口字段过于抽象
3. 采购审批详情需要联合采购主单与明细
4. 后续便于继续扩展价格变更、交期确认等采购审批

所以建议：

- 页面名称是采购审批
- 接口前缀也按采购域组织

例如：

- `/purchase/approval/*`

---

## 10. 接口清单

### 10.1 待办列表

- `GET /purchase/approval/todo/list`

用途：

- 查询当前用户待审批的采购申请任务

#### 请求参数

- `pageNum`
- `pageSize`
- `requestNo`
- `applicantName`

#### 返回结构建议

```json
{
  "code": 200,
  "msg": "success",
  "rows": [
    {
      "taskId": 1001,
      "instanceId": 2001,
      "businessType": "purchase_request",
      "businessId": 3001,
      "businessNo": "PR202605080001",
      "title": "模具 M260013 钢料采购申请",
      "applicantId": 12,
      "applicantName": "张三",
      "department": "采购部",
      "moldId": 88,
      "moldNo": "M260013",
      "moldName": "XXX模具",
      "materialCategorySummary": "钢料、五金",
      "totalAmount": 12800.00,
      "expectedDate": "2026-05-20",
      "nodeCode": "purchase_manager_approval",
      "nodeName": "采购主管审批",
      "approvalStatus": "pending",
      "createdAt": "2026-05-08 14:10:00"
    }
  ],
  "total": 18
}
```

### 10.2 详情

- `GET /purchase/approval/task/{taskId}`

#### 返回结构建议

```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "task": {
      "taskId": 1001,
      "instanceId": 2001,
      "nodeCode": "purchase_manager_approval",
      "nodeName": "采购主管审批",
      "approvalStatus": "pending"
    },
    "request": {
      "id": 3001,
      "requestNo": "PR202605080001",
      "title": "模具 M260013 钢料采购申请",
      "status": 0,
      "currentStageCode": "approval_confirm",
      "currentStageLabel": "审批确认",
      "approvalStatus": "pending",
      "applicantId": 12,
      "applicantName": "张三",
      "department": "采购部",
      "moldId": 88,
      "moldNo": "M260013",
      "moldName": "XXX模具",
      "totalAmount": 12800.00,
      "expectedDate": "2026-05-20",
      "remark": "请优先处理",
      "createdAt": "2026-05-08 14:10:00"
    },
    "details": [
      {
        "id": 1,
        "materialCategoryLabel": "钢料",
        "partNo": "P-001",
        "partName": "动模板",
        "materialDisplay": "S136",
        "specificationText": "300*200*50",
        "quantity": 2,
        "unit": "PCS",
        "stockQuantity": 0,
        "shortageQuantity": 2,
        "purchaseStatus": "待采购",
        "candidateSupplierSummary": "3家候选"
      }
    ],
    "records": [
      {
        "id": 1,
        "nodeName": "发起",
        "action": "submit",
        "actionLabel": "提交",
        "approverName": "张三",
        "comment": "提交审批",
        "actionTime": "2026-05-08 14:10:00"
      }
    ]
  }
}
```

### 10.3 审批通过

- `POST /purchase/approval/approve`

#### 请求体建议

```json
{
  "taskId": 1001,
  "comment": "同意采购"
}
```

#### 返回结构建议

```json
{
  "code": 200,
  "msg": "处理成功",
  "data": {
    "taskId": 1001,
    "instanceId": 2001,
    "businessId": 3001,
    "approvalStatus": "approved",
    "currentStageCode": "approval_confirm",
    "currentStageCompleted": true
  }
}
```

### 10.4 审批驳回

- `POST /purchase/approval/reject`

#### 请求体建议

```json
{
  "taskId": 1001,
  "comment": "数量依据不足，请补充说明"
}
```

#### 返回结构建议

```json
{
  "code": 200,
  "msg": "处理成功",
  "data": {
    "taskId": 1001,
    "instanceId": 2001,
    "businessId": 3001,
    "approvalStatus": "rejected",
    "currentStageCode": "approval_confirm",
    "currentStageCompleted": false
  }
}
```

---

## 11. 前端交互规则

### 11.1 列表刷新

在以下操作后自动刷新列表：

- 审批通过
- 审批驳回

### 11.2 弹窗打开方式

点击以下任一按钮时打开详情弹窗：

- `查看`
- `通过`
- `驳回`

若从 `通过/驳回` 进入，弹窗底部默认展示审批操作区。

### 11.3 驳回校验

驳回时前端必须校验：

- `comment` 非空

### 11.4 空状态文案

建议文案：

- `暂无待审批采购申请`

不要用通用文案：

- `暂无待办`

这样更贴合业务。

---

## 12. 页面样式建议

为了和现有系统一致，第一版建议遵循当前 `Element Plus + RuoYi` 页面风格，不做过度设计。

建议重点优化：

1. 列表中的金额、申请人、模具编号可快速扫读
2. 详情弹窗中的申请摘要与明细分区清晰
3. 审批时间线易读
4. 审批按钮固定在弹窗底部

第一版不建议做：

- 复杂看板
- 卡片瀑布流
- 多栏工作台
- AI 分析区块

---

## 13. 第一版字段优先级

### 13.1 列表必需字段

- 申请单号
- 标题
- 申请人
- 部门
- 预估金额
- 期望到货日期
- 当前审批节点
- 提交时间

### 13.2 详情必需字段

- 申请摘要
- 明细列表
- 审批记录
- 审批意见输入

### 13.3 可以后补字段

- 候选供应商摘要
- 技术要求快照
- 来源文件名
- 紧急程度
- 变更原因分类

---

## 14. 与后端方案的对应关系

本页面方案与后端方案一一对应：

- 页面只看采购申请审批待办
- 接口只走 `/purchase/approval/*`
- 主流程节点统一显示 `审批确认`
- 审批结果显示 `pending/approved/rejected/cancelled`

这样前端不会误把审批状态当成采购主流程状态。

---

## 15. 实施顺序建议

建议前端按以下顺序落地：

1. 先补 `src/api/purchase/approval.js`
2. 再建 `src/views/purchase/approval/index.vue`
3. 先完成待办列表
4. 再完成详情弹窗
5. 最后接通过/驳回动作

如果后端尚未全部完成，前端可以先按本文结构用 mock 数据占位开发。

---

## 16. 最终口径

第一版 `采购审批` 页面最终口径如下：

- 页面是采购域入口，不是系统级审批中心
- 只服务审批人待办处理
- 只覆盖采购申请
- 只做采购主管单级审批
- 页面展示采购业务语义，不直接暴露通用 workflow 语义
- 审批结果和采购主流程状态分离展示
- 审批驳回后，主流程仍停留在“审批确认”节点未完成状态

这份页面与接口设计可直接作为前端实现和接口联调基线。
