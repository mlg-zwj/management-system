# 请提供你们系统的完整 API 接口文档

> 发送对象：订单管理ERP同事、排产ERP同事
> 发送时间：2026-04-25
> 发送人：排产智能体（小瑞排产）开发团队

---

## 背景

我们的排产智能体（小瑞排产）目前已经对接了你们系统的部分接口，基本功能已经跑通。但我们发现：

1. **你们的系统可能已经更新了**，新增了一些我们还不知道的接口
2. **有些功能我们可能遗漏了**，没有对接到
3. **有些接口的参数或返回值可能变了**，我们需要同步更新

为了让智能体能力更完整，也避免后续反复沟通，**请你们各自整理一份系统当前全部接口的文档发给我们**。

---

## 需要你们提供什么

请按以下格式，把你们系统**目前所有对外开放的 HTTP 接口**都列出来，不要遗漏。

### 每个接口需要包含以下信息：

```
接口名称：（中文，说明这个接口是干什么的）
请求方式：GET / POST / PUT / DELETE
请求路径：（完整路径，如 /production/workOrder/list）
```

#### 请求参数（全部列出，标注必填/选填）：

| 参数名 | 类型 | 必填 | 说明 | 示例值 |
|--------|------|------|------|--------|
| pageNum | int | 否 | 页码 | 1 |
| moldId | string | 是 | 模具ID | 921069 |

#### 返回数据结构（给一个真实的示例返回 JSON）：

```json
{
  "code": 200,
  "msg": "操作成功",
  "rows": [
    {
      "id": 123,
      "workOrderNo": "WO202604240002",
      "moldId": 921069,
      "status": "pending",
      "...": "..."
    }
  ],
  "total": 5
}
```

#### 补充说明：（如果有特殊逻辑，比如某个参数组合会触发不同行为，请说明）

---

## 为什么需要这么详细

我们的智能体需要：

1. **知道每个字段的含义** — 才能正确地把数据展示给排产员看，用人话解释
2. **知道所有参数** — 才能做精确查询，比如按工单号筛选、按状态过滤
3. **知道返回的 JSON 结构** — 才能正确解析数据（比如数据在 `rows` 里还是 `data` 里还是 `orders` 里）
4. **知道所有接口** — 才能覆盖你们系统的全部功能，不遗漏

## 特别关注的几个点

### 请务必包含以下信息：

1. **接口的认证方式** — Token 怎么获取？有效期多长？怎么刷新？
2. **分页参数** — 用的是 `pageNum/pageSize` 还是 `page/page_size` 还是 `offset/limit`？
3. **返回值的外层结构** — 数据列表放在哪个 key 里？（`rows`？`data`？`items`？`orders`？）
4. **错误返回格式** — 出错时返回什么？（比如 `{"code": 500, "msg": "xxx"}`）
5. **写入接口的必填字段** — POST/PUT 接口哪些字段必须传？传什么格式？
6. **枚举值说明** — 比如 `status` 字段有哪些可能的值？每个值代表什么意思？

### 如果有以下内容，也请一并提供：

- **Swagger / OpenAPI 文档链接**（如果有的话，直接给链接最方便）
- **Postman 集合导出文件**（如果你们用 Postman 测试的话）
- **最近新增的接口**（特别标注一下，我们好优先对接）
- **计划中即将上线的接口**（我们可以提前准备）

---

## 我们目前已经对接的接口（供参考）

以下是我们目前已经在调用的接口，你们可以对照看看有没有遗漏的：

### 订单管理ERP（`http://192.168.3.52:80/dev-api`）

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/production/workOrder/list` | 工单列表 |
| GET | `/production/workOrder/{id}` | 工单详情 |
| GET | `/production/workOrder/pending/list` | 待排产工单 |
| GET | `/production/workOrder/candidates` | 工单候选（下工单用） |
| POST | `/production/workOrder/generate` | 生成工单 |
| GET | `/system/bom/shortage/{moldId}` | BOM缺料查询 |
| GET | `/system/process/list` | 工艺列表 |
| GET | `/system/operation/list` | 工序列表 |
| GET | `/material/check/record/list` | 齐套检查记录 |
| GET | `/material/check/detail/list` | 齐套检查明细 |
| POST | `/material/check/execute/{moldId}` | 执行齐套检查 |
| GET | `/system/equipment/list` | 设备列表 |
| GET | `/system/equipment/{id}` | 设备详情 |
| GET | `/system/equipmentOperation/list` | 设备工序关联 |
| GET | `/system/mold/list` | 模具列表 |
| GET | `/system/mold/{id}` | 模具详情 |
| GET | `/system/part/list` | 零件列表 |
| GET | `/system/part/{id}/operations` | 零件工序 |
| GET | `/system/material/list` | 物料列表 |
| GET | `/material/inbound/list` | 物料入库记录 |
| GET | `/production/procedureWorkReport/list` | 工序报工记录 |
| GET | `/production/workReport/list` | 工单报工记录 |
| GET | `/production/exception/list` | 生产异常列表 |
| GET | `/production/dashboard/overview` | 生产驾驶舱 |
| GET | `/system/outsourceOrder/list` | 委外工单列表 |
| GET | `/system/outsourceOrder/tracking/{id}` | 委外跟踪 |
| GET | `/system/project/list` | 项目列表 |
| GET | `/system/projectNode/progress/{id}` | 项目进度 |
| GET | `/system/bom/report/mold-summary` | BOM模具汇总 |
| POST | `/production/workOrder/schedule/writeback` | 排产结果回写 |
| POST | `/production/workOrder/schedule/fail` | 排产失败回写 |
| POST | `/production/exception` | 上报生产异常 |
| POST | `/production/exception/update` | 处理生产异常 |
| POST | `/production/workOrder/reschedule/request` | 工单重排申请 |

**请检查：你们系统里是否还有其他接口是上面没列到的？特别是最近新加的功能。**

### 排产ERP（`http://192.168.3.43:8010`）

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/scheduling/api/order-scheduling/orders/` | 排产订单列表 |
| GET | `/scheduling/api/order-scheduling/parts/` | 排产零件列表 |
| GET | `/scheduling/api/order-scheduling/operations/` | 排产工序列表 |
| POST | `/scheduling/api/order-scheduling/action/` | 执行排程动作 |
| POST | `/scheduling/api/agent/run/` | 运行排产Agent |
| GET | `/scheduling/api/dashboard/overview/` | 控制台总览 |
| GET | `/scheduling/api/dashboard/orders/` | 控制台订单 |
| POST | `/scheduling/api/dashboard/order-action/` | 控制台订单操作 |
| GET | `/scheduling/api/gantt/plan/` | 甘特图计划 |
| GET | `/scheduling/api/gantt/bars/` | 甘特图条形数据 |
| POST | `/scheduling/api/gantt/move/` | 甘特图拖拽调排 |
| GET | `/scheduling/api/machine-schedule/` | 机台排程 |
| GET | `/scheduling/api/machine-schedule/detail/` | 机台排程详情 |
| POST | `/scheduling/api/machine-schedule/outsource/` | 机台委外 |
| POST | `/scheduling/api/machine-schedule/move/` | 机台移动 |
| GET | `/scheduling/api/route-adjustment/history/` | 工艺调整历史 |
| GET | `/scheduling/api/route-adjustment/detail/` | 工艺调整详情 |
| POST | `/scheduling/api/route-adjustment/preview/` | 工艺调整预览 |
| POST | `/scheduling/api/route-adjustment/apply/` | 应用工艺调整 |
| GET | `/scheduling/api/urgent-orders/` | 紧急插单列表 |
| POST | `/scheduling/api/urgent-order/schedule/` | 紧急插单排产 |
| POST | `/scheduling/api/insertion-impact/` | 插单影响评估 |
| GET | `/scheduling/api/exceptions/` | 排产异常列表 |
| POST | `/scheduling/api/exception-handle/` | 处理排产异常 |
| POST | `/scheduling/api/exceptions/` | 创建排产异常 |
| POST | `/scheduling/api/exceptions/update/` | 更新排产异常 |
| GET | `/scheduling/api/business/molds/` | 模具进度 |
| GET | `/scheduling/api/business/tasks/` | 任务进度 |
| GET | `/scheduling/api/business/parts/` | 零件进度 |
| GET | `/scheduling/api/work-reports/` | 报工记录 |
| POST | `/scheduling/api/work-reports/` | 提交报工 |
| GET | `/scheduling/api/work-report-orders/` | 可报工工单 |
| GET | `/scheduling/api/monitor/data/` | 生产监控数据 |
| GET | `/scheduling/api/equipment/` | 设备列表 |
| GET | `/scheduling/api/device-runtime-status/` | 设备运行状态 |
| GET | `/scheduling/api/tooling/overview/` | 刀具总览 |
| GET | `/scheduling/api/tooling/requirements/` | 刀具需求 |
| GET | `/scheduling/api/manufacturing-orders/` | 生产订单 |
| GET | `/scheduling/api/link-state/` | 系统连接状态 |

**请检查：你们系统里是否还有其他接口是上面没列到的？特别是最近新加的功能。**

---

## 回复格式

你们可以用以下任意一种方式回复：

1. **最推荐**：直接给 Swagger/OpenAPI 的 JSON 或 YAML 文件（如果有的话）
2. **次推荐**：按上面的格式，每个接口写清楚参数和返回值示例
3. **也可以**：给 Postman 集合导出文件
4. **最低要求**：至少把所有接口路径、方法、参数列一个表格，返回值给个示例

**请在本周内回复，我们会根据你们提供的文档更新智能体的对接代码。**

---

## 联系方式

有任何问题随时沟通。谢谢配合！
