# 长条费规则接入采购价设计
## 背景

当前 `management-system` 已经有钢料主价格库 `procure_steel_price`，以及采购链路中的 `purchase_request_detail`、`purchase_request_split_group`、`purchase_order_detail`。但长条费还没有独立规则层，导致不同供应商、不同材质、不同长度区间的附加费无法稳定计算。

本次需求的业务口径已明确：

- 长条费要计入采购价格
- 规则按 `供应商 + 材质(material_mark) + 长度区间` 配置
- 每个采购明细零件按自身长度单独命中
- 命中结果要参与明细单价、分组金额和采购单价的计算

## 目标

建立一套可维护的长条费规则能力，使系统能够：

- 在主数据层维护长条费规则
- 在采购明细层按零件长度自动命中
- 将长条费并入最终采购价格
- 保留可追溯的命中记录与计算来源

## 非目标

- 不改钢料基础单价的定义
- 不做“同组只取最长件一次计费”
- 不先做复杂的多级叠加税费/运费模型
- 不把长条费做成仅展示、不入价的备注项

## 现状

### 数据来源

- 钢料基础价格表：`procure_steel_price`
- 采购申请明细：`purchase_request_detail`
- 拆单分组：`purchase_request_split_group`
- 拆单分组明细：`purchase_request_split_group_detail`
- 采购订单明细：`purchase_order_detail`

### 现有字段

- `purchase_request_detail.material_mark` 已可承载钢料牌号
- `purchase_request_detail.length` 已可承载零件长度
- `purchase_request_detail.unit_price`、`total_price` 可承载最终价格
- `purchase_request_split_group.final_confirmed_price` 已可承载分组确认价
- `purchase_order_detail.unit_price`、`total_price` 可承载采购单价

### 现有界面入口

- 主数据页：`/master/price/steel`
- 采购价格页：`/purchase/price-compare`

## 方案

采用“独立规则表 + 计算服务 + 回写采购链路”的方案。

### 1. 新增长条费规则表

建议新增表 `procure_steel_long_fee_rule`，字段至少包括：

- `supplier_id`
- `supplier_code`
- `supplier_name`
- `material_mark`
- `length_start`
- `length_end`
- `fee_price`
- `unit`
- `effective_status`
- `approval_status`
- `effective_date`
- `expire_date`
- `remark`

规则含义：

- `length_start` 为区间起始值，包含或不包含需统一约定
- `length_end` 为区间结束值
- 区间命中时，按单条明细的 `length` 取对应 `fee_price`
- 同一供应商 + 材质 + 长度只能命中一条有效规则

### 2. 计算规则

对每个 `purchase_request_detail` 单独计算：

1. 读取明细长度 `length`
2. 按 `supplier_id + material_mark + length` 查找有效长条费规则
3. 命中后将长条费计入该明细采购单价
4. 重新计算 `total_price`
5. 汇总到分组与采购单

### 3. 回写位置

- 明细级：写回 `purchase_request_detail.unit_price`、`total_price`
- 分组级：汇总到 `purchase_request_split_group.total_amount`、`final_confirmed_price`
- 订单级：汇总到 `purchase_order_detail.unit_price`、`total_price`

### 4. 命中记录

建议在明细或分组快照中保留：

- 命中的规则 ID
- 命中的长度区间
- 长条费金额
- 计算版本

这样后续价格争议可以追溯。

## 前端

新增一个长条费管理页，放在采购主数据下，提供：

- 规则列表
- 新增/编辑/删除
- 启停
- 按供应商、材质、长度区间过滤

## 后端

需要补的能力：

- 新增长条费规则 DO/VO/DAO/Controller/Service
- 新增价格命中服务
- 在采购明细定价流程里接入长条费计算
- 在拆单与订单生成时同步价格结果

## 风险

- 长度区间边界必须统一，否则会出现重复命中
- 同一供应商同一材质的重叠区间必须禁止保存
- 历史单据重算要区分“按当时规则”还是“按最新规则”

## 验收

- 能维护供应商 + 材质 + 长度区间的长条费规则
- 每个采购明细按自身长度自动命中
- 采购明细、分组、订单金额都包含长条费
- 命中规则可追溯
