# 订单管理 ERP — 智能体需要的接口清单

> 发给：订单管理 ERP 系统负责人
> 目的：小瑞排产智能体需要通过 HTTP API 读取和写入订单管理系统的数据
> 当前 Base URL：`http://192.168.3.52:80/dev-api`

---

## 一、已经在用的接口（请确认稳定性）

以下接口智能体已经在调用，请确认这些接口的稳定性和返回格式不会变：

| 接口 | 方法 | 路径 | 说明 |
|---|---|---|---|
| 待排产工单列表 | GET | `/production/workOrder/pending/list` | 参数：pageNum, pageSize |
| 工单列表 | GET | `/production/workOrder/list` | 参数：pageNum, pageSize, orderNo |
| 工单详情 | GET | `/production/workOrder/{id}` | 按工单ID查 |
| BOM缺料 | GET | `/system/bom/shortage/{moldId}` | 按模具ID查 |
| 工艺列表 | GET | `/system/process/list` | 参数：pageNum, pageSize |
| 工序列表 | GET | `/system/operation/list` | 参数：pageNum, pageSize |
| 齐套检查记录 | GET | `/material/check/record/list` | 参数：moldId |
| 齐套检查明细 | GET | `/material/check/detail/list` | 参数：moldId |
| 排产结果回写 | POST | `/production/workOrder/schedule/writeback` | 写入排产结果 |
| 排产失败回写 | POST | `/production/workOrder/schedule/fail` | 写入失败原因 |

---

## 二、还需要新增的接口（请评估是否可以提供）

以下接口是智能体要实现更强功能所需要的，请评估是否可以提供：

### 2.1 设备相关

| 需求 | 建议路径 | 说明 |
|---|---|---|
| 设备列表 | GET `/system/equipment/list` | 查看所有设备及其状态、类型、产能 |
| 设备详情 | GET `/system/equipment/{id}` | 查看单台设备的详细信息 |
| 设备工序关联 | GET `/system/equipmentOperation/list` | 查看设备能做哪些工序 |
| 设备可用时间窗 | GET `/system/equipmentTimeWindow/list` | 查看设备的可用时间段 |
| 设备不可用区间 | GET `/system/equipmentUnavailable/list` | 查看设备的停机/维护时间 |

**用途**：智能体需要知道"哪台设备能做这道工序"、"设备什么时候有空"才能给出排产建议。

### 2.2 模具/零件相关

| 需求 | 建议路径 | 说明 |
|---|---|---|
| 模具列表 | GET `/system/mold/list` | 查看所有模具信息 |
| 模具详情 | GET `/system/mold/{id}` | 查看模具的详细信息（含零件清单） |
| 零件列表 | GET `/system/part/list` | 查看零件信息 |
| 零件工序 | GET `/system/part/{id}/operations` | 查看零件需要经过哪些工序 |

**用途**：智能体需要知道"这个模具有哪些零件"、"每个零件要走哪些工序"才能做完整的排产分析。

### 2.3 物料/仓储相关

| 需求 | 建议路径 | 说明 |
|---|---|---|
| 物料列表 | GET `/system/material/list` | 查看物料主数据 |
| 物料入库记录 | GET `/material/inbound/list` | 查看入库情况 |
| 物料批次 | GET `/material/batch/list` | 查看物料批次信息 |

**用途**：智能体需要判断"物料到了没有"、"库存够不够"来决定工单是否可排。

### 2.4 工序报工

| 需求 | 建议路径 | 说明 |
|---|---|---|
| 工序报工列表 | GET `/production/procedureWorkReport/list` | 查看工序完成情况 |
| 工序报工详情 | GET `/production/procedureWorkReport/{id}` | 查看单条报工详情 |

**用途**：智能体需要知道"这道工序做完了没有"来跟踪生产进度。

### 2.5 委外管理

| 需求 | 建议路径 | 说明 |
|---|---|---|
| 委外订单列表 | GET `/system/outsourceOrder/list` | 查看委外加工情况 |
| 委外跟踪 | GET `/system/outsourceOrder/tracking/{id}` | 查看委外进度 |

**用途**：有些工序是委外加工的，智能体需要知道委外进度才能准确排产。

---

## 三、需要你提供的信息

对于上述每个接口，请提供：

1. **请求参数**：支持哪些查询参数（分页、过滤条件等）
2. **返回数据结构**：JSON 返回的字段名和含义（最好给一个示例返回）
3. **认证方式**：当前用的是 Bearer Token，Token 有效期多长？有没有刷新机制？
4. **接口稳定性**：这些接口的路径和返回格式后续会不会变？

---

## 四、Token 问题

当前 Token 有效期很短（几小时就过期），智能体需要长期稳定运行。请评估：
- 能否提供一个长期有效的服务账号 Token？
- 或者提供一个 Token 刷新接口（用旧 Token 换新 Token）？
