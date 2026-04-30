# 采购链路状态口径统一实施方案

**日期**：2026-04-30

## 1. 背景

当前普通采购主链路已经基本收口为：

```text
采购订单 -> 到货确认 -> 入库确认
```

但页面与工作台上对状态的中文表达仍存在混用：

- 供应商发货页使用：`待处理 / 部分处理 / 全部处理`
- 工作台发货/到货节点使用：`未发货 / 部分发货 / 已发货`、`待到货 / 部分到货 / 已到货`
- 到货确认页使用：`待到货确认 / 部分到货确认 / 到货确认完成`
- 入库页使用：`待入库 / 已入库`

这会带来两个问题：

1. 同一个业务事实，在不同页面上像是不同阶段。
2. 用户很难分清“发货执行状态”和“到货确认状态”的边界。

## 2. 本轮目标

本轮只做“中文口径统一”，不改底层状态值，不改数据库字段定义。

也就是说：

- `status = shipping / partial_received / received / cancelled`
- `arrival_status = pending_arrival_confirm / partial_arrival_confirmed / arrival_confirmed / cancelled`
- `inbound.status = 0 / 1 / 2`

这些值都保持不变；

只统一它们在前后端页面中的中文展示。

## 3. 统一后的建议口径

## 3.1 发货执行状态

用于“供应商是否已把货发出”这一层。

- `shipping` -> `已发货`
- `partial_received` -> `部分收货`
- `received` -> `收货完成`
- `cancelled` -> `已取消`

说明：

- 这里不再使用“待处理 / 部分处理 / 全部处理”
- 也不直接使用“已到货”，避免和到货确认层混淆
- `partial_received / received` 这两个历史值，实际上表达的是“该发货单对应的收货处理进度”，所以更准确地落成 `部分收货 / 收货完成`

## 3.2 到货确认状态

用于“仓库已确认的到货事实”这一层。

- `pending_arrival_confirm` -> `待到货确认`
- `partial_arrival_confirmed` -> `部分到货确认`
- `arrival_confirmed` -> `到货确认完成`
- `cancelled` -> `已取消`

说明：

- 这一层保持现有口径，已经比较清晰

## 3.3 入库状态

用于“是否正式进入库存”这一层。

- `0` -> `待入库`
- `1` -> `已入库`
- `2` -> `已取消`

说明：

- 这一层暂不扩展“部分入库”头状态
- 如果后续要强化部分入库，可在工作台摘要层表达，不在本轮改表结构

## 4. 本轮实施范围

### 前端

- `ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/overview/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/workbench/index.vue`

### 后端

- `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`（如需补统一映射方法）

### 测试

- `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

## 5. 详细实施策略

## 5.1 不改状态值，只改显示文案

这样风险最低，避免影响：

- 既有数据
- SQL 条件过滤
- 页面筛选值
- 与入库联动逻辑

## 5.2 优先改最混乱的发货页

把：

- `待处理` 改成 `已发货`
- `部分处理` 改成 `部分收货`
- `全部处理` 改成 `收货完成`

同时把明细里的 `待处理` 数量改成 `待收货` 数量。

## 5.3 工作台保持分层语义

工作台继续区分：

- 发货执行节点：`未发货 / 部分发货 / 已发货`
- 到货确认节点：`待到货 / 部分到货 / 已到货`
- 入库节点：`未入库 / 待入库 / 已入库`

这样工作台适合做“节点摘要”，而明细页适合做“业务单据状态”。

## 6. 验收标准

完成后应满足：

1. 供应商发货页不再出现“待处理 / 部分处理 / 全部处理”。
2. 到货确认页继续只使用“到货确认”口径。
3. 入库页继续只使用“入库”口径。
4. 工作台节点的“发货 / 到货 / 入库”语义边界保持稳定。
5. 同一业务事实在不同页面上，不再出现明显冲突的中文描述。

## 7. 本轮不做

本轮明确不做：

- 状态字段值重命名
- 数据库枚举重构
- 采购订单头状态扩展
- 入库单头状态结构调整

本轮只做“展示口径统一”。
