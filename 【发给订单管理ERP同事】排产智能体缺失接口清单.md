# 排产智能体 — 需要订单管理ERP配合的接口清单

> 生成时间：2026-04-25
> 背景：排产智能体（小瑞排产）在对接订单管理ERP时，发现以下功能缺少对应接口，需要贵方配合提供。

---

## 1. 库存查询接口（新增）

**需求场景**：排产员在分析工单能不能排时，需要查看当前模具/零件的库存情况（仓库有多少料）。

**建议接口**：
- 路径：`GET /material/stock/list` 或 `GET /material/inventory/{moldId}`
- 参数：`moldId`（模具ID）、`materialCode`（物料编码，可选）
- 返回字段建议：
  - `materialCode` — 物料编码
  - `materialName` — 物料名称
  - `warehouseName` — 仓库名称
  - `currentStock` — 当前库存数量
  - `unit` — 单位
  - `lastInboundDate` — 最近入库时间
  - `reservedQty` — 已预留数量（被其他工单占用）
  - `availableQty` — 可用数量

**优先级**：高（排产前置条件检查必需）

---

## 2. 工序报工提交接口（确认）

**需求场景**：排产员/操作员在前端完成工序后，需要通过智能体提交报工。

**当前状态**：已有 `GET /production/procedureWorkReport/list` 查询接口，但缺少提交报工的写入接口。

**建议接口**：
- 路径：`POST /production/procedureWorkReport` 或 `POST /production/workReport/submit`
- 参数：
  - `workOrderId` — 工单ID（必填）
  - `operationId` — 工序ID（必填）
  - `equipmentId` — 设备ID
  - `quantity` — 报工数量
  - `qualifiedQty` — 合格数量
  - `defectQty` — 不良数量
  - `startTime` — 开始时间
  - `endTime` — 结束时间
  - `operatorId` — 操作员ID
  - `remark` — 备注

**优先级**：高（报工模块核心功能）

---

## 3. 工单报工记录查询接口（确认）

**需求场景**：查看某个工单的所有报工记录汇总。

**当前状态**：已有 `GET /production/procedureWorkReport/list`（工序级报工）和 `GET /production/workReport/list`（通用报工），需确认 `workReport/list` 是否支持按工单号筛选。

**确认事项**：
- `GET /production/workReport/list` 是否支持 `workOrderNo` 参数筛选？
- 返回数据是否包含工序名称、设备名称、操作员等关联信息？

---

## 4. 物料齐套检查接口返回值确认

**当前状态**：已对接 `POST /material/check/execute/{moldId}`，但返回值结构需确认。

**确认事项**：
- 执行齐套检查后，是否会自动生成齐套记录（`/material/check/record/list` 能查到）？
- 返回值是否包含每个物料的齐套状态明细？
- 如果某些物料不齐套，返回值中是否标注缺少的数量？

---

## 联系方式

如有疑问请联系排产智能体开发团队。接口对接完成后请通知我们进行联调测试。
