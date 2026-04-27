# 请协助提供当前完整接口文档

> 发送对象：订单管理 ERP 同事、排产 ERP 同事
> 拟发送时间：2026-04-25
> 发送人：排产智能体（小瑞排产）开发团队

---

## 一、背景说明

排产智能体当前已经和两套 ERP 系统完成了部分接口对接，基础流程已经可以运行。  
为了避免后续联调过程中因为接口新增、参数调整、返回结构变化而反复沟通，我们希望和两边系统先统一一份“当前可用接口基线”。

这次希望你们协助提供的，不只是单个接口说明，而是：

- 当前对外开放的 HTTP 接口清单
- 认证方式与调用约定
- 标准返回结构与错误返回格式
- 近期新增或已变更的接口

如果你们系统已经有 Swagger / OpenAPI / Postman 文档，直接提供现成文档即可，我们优先接收现成资料，不要求重复手工整理。

---

## 二、希望提供的内容

### 1. 最推荐的提供方式

如果已有以下任一资料，直接发给我们即可：

- Swagger 页面链接
- OpenAPI `json` / `yaml` 文件
- Postman 集合导出文件

如果暂时没有现成文档，再按下面的接口模板提供也可以。

### 2. 每个接口至少需要说明的信息

```text
接口名称：中文说明
所属模块：例如 工单 / 报工 / 设备 / 排产 / 异常 / 齐套 / 委外
请求方式：GET / POST / PUT / DELETE
请求路径：完整路径
是否仍在使用：是 / 否 / 即将废弃
```

#### 请求参数

| 参数名 | 类型 | 必填 | 说明 | 示例值 |
| --- | --- | --- | --- | --- |
| pageNum | int | 否 | 页码 | 1 |
| pageSize | int | 否 | 每页条数 | 20 |
| moldId | int | 是 | 模具 ID | 921069 |

#### 返回结构

请尽量提供真实示例 JSON，并说明数据主体放在哪个字段中，例如：

- `rows`
- `data`
- `items`
- `orders`

#### 补充说明

如有以下情况，也请注明：

- 某些参数组合会触发不同行为
- 某些字段只在特定状态下返回
- 某些接口虽然存在，但目前不建议外部调用
- 某些接口已经废弃，后续将下线

---

## 三、我们特别需要确认的公共规则

请两边系统都务必补充以下信息：

### 1. 认证与权限

- Token 如何获取
- 请求头需要携带哪些字段
- Token 有效期多久
- 是否存在刷新机制
- 不同角色是否会影响返回数据范围

### 2. 通用查询规则

- 分页参数命名：`pageNum/pageSize`、`page/page_size`、`offset/limit` 或其他
- 排序参数命名与写法
- 模糊查询、精确查询分别怎么传
- 日期时间字段格式：`yyyy-MM-dd` 还是 ISO 时间串

### 3. 通用返回规则

- 成功返回的外层结构
- 失败返回的外层结构
- 常见错误码及含义
- 分页接口中的总数、列表字段分别放在哪里

### 4. 字段与枚举说明

- `status`、`type`、`reportType`、`result` 等枚举值含义
- 写入接口中哪些字段必填
- 数量、工时、时间字段的数据类型要求

---

## 四、请特别标注近期变更

请两边系统单独标注以下两类内容：

### 1. 2026-04-01 至 2026-04-25 期间新增或变更的接口

请说明：

- 新增了哪些接口
- 哪些接口参数变了
- 哪些接口返回结构变了
- 哪些旧接口已废弃或不建议继续使用

### 2. 计划近期上线的接口

如果已经确定近期会新增接口，也请提前告诉我们，方便我们同步预留对接逻辑。

---

## 五、我们当前已知并在关注的接口范围

以下内容是我们当前已经接触到或正在联调的接口范围，供你们核对时参考。  
这份清单不一定完整，也请你们按系统当前实际情况补充遗漏项。

### 1. 订单管理 ERP（`http://192.168.3.52:80/dev-api`）

#### 工单与排产相关

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/production/workOrder/list` | 工单列表 |
| GET | `/production/workOrder/{id}` | 工单详情 |
| GET | `/production/workOrder/pending/list` | 待排产工单 |
| GET | `/production/workOrder/candidates` | 工单候选 |
| POST | `/production/workOrder/generate` | 生成工单 |
| POST | `/production/workOrder/schedule/writeback` | 排产结果回写 |
| POST | `/production/workOrder/schedule/fail` | 排产失败回写 |
| POST | `/production/workOrder/reschedule/request` | 工单重排申请 |

#### 报工相关

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/production/procedureWorkReport/list` | 工序报工记录 |
| GET | `/production/procedureWorkReport/orders` | 可报工工序候选 |
| POST | `/production/procedureWorkReport` | 提交工序报工 |
| GET | `/production/workReport/list` | 工单报工记录 |
| POST | `/production/workReport` | 提交工单报工 |

#### 物料 / BOM / 齐套相关

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/system/bom/shortage/{moldId}` | BOM 缺料查询 |
| GET | `/system/bom/report/mold-summary` | BOM 模具汇总 |
| GET | `/system/materialRequirement/mold/{moldId}` | 模具物料需求 |
| GET | `/material/check/record/list` | 齐套检查记录 |
| GET | `/material/check/detail/list` | 齐套检查明细 |
| POST | `/material/check/execute/{moldId}` | 执行齐套检查 |
| GET | `/material/inbound/list` | 物料入库记录 |
| GET | `/system/material/list` | 物料列表 |

#### 基础资料 / 生产过程

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/system/process/list` | 工艺列表 |
| GET | `/system/operation/list` | 工序列表 |
| GET | `/system/equipment/list` | 设备列表 |
| GET | `/system/equipment/{id}` | 设备详情 |
| GET | `/system/equipmentOperation/list` | 设备工序关联 |
| GET | `/system/mold/list` | 模具列表 |
| GET | `/system/mold/{id}` | 模具详情 |
| GET | `/system/part/list` | 零件列表 |
| GET | `/system/part/{id}/operations` | 零件工序 |
| GET | `/production/exception/list` | 生产异常列表 |
| POST | `/production/exception` | 创建生产异常 |
| POST | `/production/exception/update` | 更新生产异常 |
| GET | `/production/dashboard/overview` | 生产驾驶舱 |
| GET | `/system/outsourceOrder/list` | 委外工单列表 |
| GET | `/system/outsourceOrder/tracking/{id}` | 委外跟踪 |
| GET | `/system/project/list` | 项目列表 |
| GET | `/system/projectNode/progress/{id}` | 项目进度 |

请你们重点帮忙确认：

- 上述接口中，哪些是当前仍然有效且建议继续调用的
- 是否还有我们未列出的新增接口
- 是否存在路径没变但参数或返回结构已变化的情况

### 2. 排产 ERP（`http://192.168.3.43:8010`）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/scheduling/api/order-scheduling/orders/` | 排产订单列表 |
| GET | `/scheduling/api/order-scheduling/parts/` | 排产零件列表 |
| GET | `/scheduling/api/order-scheduling/operations/` | 排产工序列表 |
| POST | `/scheduling/api/order-scheduling/action/` | 执行排程动作 |
| POST | `/scheduling/api/agent/run/` | 运行排产 Agent |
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

请你们重点帮忙确认：

- 当前是否还有未纳入以上清单的接口
- 哪些接口是最近新增的
- 哪些接口后续还会继续扩展字段

---

## 六、建议回复方式

为方便双方高效推进，建议优先按以下顺序回复：

1. 直接提供 Swagger / OpenAPI 文档链接或导出文件
2. 如果没有现成文档，至少先给一份“接口总表 + 认证说明 + 标准返回结构”
3. 对于最近新增或变化较大的接口，再补充详细参数和示例 JSON

如果一次性整理全部接口有难度，也可以先优先回复以下高优先级模块：

- 工单
- 报工
- BOM / 物料 / 齐套
- 设备
- 排产异常
- 委外

---

## 七、期望时间

希望能在本周内先收到第一版资料。  
如果短时间内没法整理完整文档，也请先回复“现有文档链接 + 最近变更接口清单”，我们可以先据此推进联调。

---

## 八、联系方式

如有疑问，随时沟通。  
接口资料确认后，我们会尽快同步更新排产智能体的对接代码并安排联调测试。
