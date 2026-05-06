# 外部采购系统直写供应商发货单接口设计

**日期**：2026-05-06

## 1. 目标

为外部采购系统提供一个专用接口，让对方可以直接以 JSON 方式向本系统写入供应商发货单。

本次设计目标：

- 外部系统不需要知道本系统内部 `purchaseOrderDetailId`
- 外部系统按自己的采购订单号、采购订单明细号推送发货数据
- 本系统将外部订单映射到内部采购订单明细后，复用现有供应商发货单主链路入库
- 同一外部发货单支持幂等重复推送，不重复创建
- 任意明细校验失败时整单失败，避免半成功状态

## 2. 接口定位

建议新增开放接口：

`POST /open-api/purchase/supplier-deliveries`

该接口只负责“外部采购系统推送供应商发货单”。

它不替代现有供应商门户接口，而是作为一条独立的系统对系统集成入口。

## 3. 接入前提

要让外部系统按 `externalOrderNo + externalOrderDetailNo` 推送发货单，本系统必须先能在采购订单头和采购订单明细上保存外部映射信息。

本次设计默认以下前提成立：

- 供应商主数据也来自外部采购系统，或至少由外部采购系统同步到本系统
- 外部采购系统中的 `supplierCode` 能稳定对应本系统供应商主数据
- 外部采购订单已经同步或写入到本系统采购订单表
- 本系统采购订单头已保存 `externalOrderNo`
- 本系统采购订单明细已保存 `externalOrderDetailNo`
- 采购订单供应商与推送发货单中的 `supplierCode` 能正确对应

如果采购订单尚未完成外部映射字段落地，则本接口不能正确匹配明细。

如果供应商主数据尚未同步，则接口也不能稳定校验供应商归属。

## 4. 鉴权与身份校验

接口采用“双层校验”：

1. 请求头鉴权
2. 请求体供应商业务校验

### 4.1 请求头

建议请求头如下：

- `Authorization: Bearer <token>`
- `X-App-Key: <appKey>`
- `X-Timestamp: <unix timestamp>`
- `X-Nonce: <random string>`
- `X-Signature: <signature>`

说明：

- `token` 用于识别调用方系统身份
- `appKey/appSecret` 用于开放接口级别鉴权
- `timestamp + nonce + signature` 用于防重放、防篡改

### 4.2 业务身份

请求 JSON 中仍需显式传：

- `supplierCode`

后台处理时必须校验：

- `token/appKey` 归属的外部系统是否有权限推送该供应商
- `supplierCode` 是否存在
- `supplierCode` 是否能映射到本系统 `partner`
- `supplierCode` 映射到的本系统供应商是否与采购订单供应商一致

只要任一校验不通过，整单失败。

如果该外部采购系统就是供应商主数据的主来源，推荐直接将外部 `supplierCode` 对齐到本系统 `partner.partner_code`，避免再维护一层额外的供应商编码转换。

## 5. 幂等规则

接口按 `externalDeliveryNo` 做幂等。

规则如下：

- 如果 `externalDeliveryNo` 在本系统不存在，则正常创建发货单
- 如果 `externalDeliveryNo` 已存在，则不重复创建
- 已存在时直接返回成功，并返回已存在的内部发货单信息

本次设计不支持同一个 `externalDeliveryNo` 覆盖更新已有发货单。

## 6. 处理原则

接口采用“整单校验通过后一次性创建”的模式。

规则如下：

- 任意一条明细找不到内部采购订单明细，整单失败
- 任意一条明细供应商不一致，整单失败
- 任意一条明细数量超出剩余可发数量，整单失败
- 任意一条明细采购订单状态不允许发货，整单失败
- 所有明细全部校验通过后，才真正创建发货单头和明细

本次设计不允许“部分成功、部分失败”。

## 7. 请求 JSON 结构

```json
{
  "supplierCode": "SUP-0001",
  "externalDeliveryNo": "OUT-DEL-20260506-0001",
  "deliveryTime": "2026-05-06 09:30:00",
  "expectedArrivalTime": "2026-05-08 18:00:00",
  "logisticsNo": "SF1234567890",
  "remark": "外部采购系统自动推送",
  "details": [
    {
      "externalOrderNo": "PO-EXT-20260501-001",
      "externalOrderDetailNo": "10",
      "deliveryQty": 30,
      "materialNo": "MAT-001",
      "materialName": "45#钢",
      "remark": "第一批"
    },
    {
      "externalOrderNo": "PO-EXT-20260501-001",
      "externalOrderDetailNo": "20",
      "deliveryQty": 15,
      "materialNo": "MAT-002",
      "materialName": "导柱",
      "remark": "第二批"
    }
  ]
}
```

## 8. 请求参数说明

### 8.1 单头字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `supplierCode` | string | 是 | 外部系统中的供应商编码，用于映射本系统供应商 |
| `externalDeliveryNo` | string | 是 | 外部发货单号，作为幂等键 |
| `deliveryTime` | datetime string | 否 | 发货时间，不传时后台可取当前时间 |
| `expectedArrivalTime` | datetime string | 否 | 预计到货时间 |
| `logisticsNo` | string | 否 | 物流单号 |
| `remark` | string | 否 | 发货单备注 |
| `details` | array | 是 | 发货单明细列表，至少 1 条 |

### 8.2 明细字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `externalOrderNo` | string | 是 | 外部采购订单号 |
| `externalOrderDetailNo` | string | 是 | 外部采购订单明细号 |
| `deliveryQty` | number | 是 | 本次发货数量，必须大于 0 |
| `materialNo` | string | 否 | 外部物料编码，可用于交叉校验与排错 |
| `materialName` | string | 否 | 外部物料名称，可用于交叉校验与排错 |
| `remark` | string | 否 | 明细备注 |

## 9. 后端映射规则

后台接收请求后，按以下顺序处理：

1. 解析请求头并校验签名、时间戳、token
2. 按 `supplierCode` 查询本系统供应商
3. 检查 `externalDeliveryNo` 是否已存在
4. 如果已存在，直接返回成功
5. 遍历 `details`
6. 对每一条明细按 `externalOrderNo + externalOrderDetailNo` 查找本系统采购订单明细
7. 校验采购订单明细所属供应商是否与 `supplierCode` 对应一致
8. 校验采购订单状态是否允许发货
9. 校验剩余可发数量是否足够
10. 全部通过后，组装为内部 `PurchaseSupplierDeliveryModel`
11. 调用现有 `PurchaseSupplierDeliveryService.add_delivery_services` 完成正式建单

## 10. 数据库字段变更建议

### 10.1 采购订单头 `purchase_order`

建议新增字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `external_order_no` | varchar(100) | 外部采购订单号 |
| `source_system_code` | varchar(50) | 来源系统编码 |

建议索引：

- 唯一索引：`(source_system_code, external_order_no)`

### 10.2 采购订单明细 `purchase_order_detail`

建议新增字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `external_order_detail_no` | varchar(100) | 外部采购订单明细号 |

建议索引：

- 唯一索引：`(order_id, external_order_detail_no)`

### 10.3 供应商发货单头 `purchase_supplier_delivery`

建议新增字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `external_delivery_no` | varchar(100) | 外部发货单号 |
| `source_system_code` | varchar(50) | 来源系统编码 |
| `push_payload` | text | 原始推送 JSON，可选，便于追溯 |

建议索引：

- 唯一索引：`(source_system_code, external_delivery_no)`

### 10.4 供应商表或接口配置表

为了支持 `supplierCode` 映射，建议二选一：

1. 直接复用本系统供应商主数据表 `partner.partner_code` 保存外部采购系统的 `supplierCode`
2. 新增开放接口供应商映射表

推荐优先级如下：

- 如果当前外部采购系统就是供应商主数据的主来源，并且本系统供应商编码可以直接采用对方编码，优先使用方案 1
- 如果未来会接多个外部系统，或同一供应商需要维护多个外部编码，使用方案 2

结合当前系统 `partner` 表已有唯一字段 `partner_code`，本次更推荐先采用方案 1，减少一层映射复杂度。

## 11. 返回结果设计

### 11.1 创建成功

```json
{
  "code": 200,
  "msg": "发货单创建成功",
  "data": {
    "deliveryId": 13,
    "deliveryNo": "PSD202605060001",
    "externalDeliveryNo": "OUT-DEL-20260506-0001",
    "created": true
  }
}
```

### 11.2 幂等命中

```json
{
  "code": 200,
  "msg": "发货单已存在，已按幂等规则返回成功",
  "data": {
    "deliveryId": 13,
    "deliveryNo": "PSD202605060001",
    "externalDeliveryNo": "OUT-DEL-20260506-0001",
    "created": false
  }
}
```

### 11.3 失败返回

```json
{
  "code": 500,
  "msg": "发货单创建失败",
  "data": {
    "externalDeliveryNo": "OUT-DEL-20260506-0001",
    "errorCode": "ORDER_DETAIL_NOT_FOUND",
    "errorDetails": [
      {
        "externalOrderNo": "PO-EXT-20260501-001",
        "externalOrderDetailNo": "20",
        "message": "未找到对应采购订单明细"
      }
    ]
  }
}
```

## 12. 失败场景清单

接口至少需要覆盖以下失败场景：

- token 无效
- 签名无效
- 请求时间戳超时
- `supplierCode` 不存在
- `supplierCode` 与调用方无权限关系
- `externalDeliveryNo` 为空
- `details` 为空
- 明细中 `deliveryQty <= 0`
- 同一请求内重复出现相同 `externalOrderNo + externalOrderDetailNo`
- 找不到采购订单头
- 找不到采购订单明细
- 采购订单明细所属供应商与 `supplierCode` 不一致
- 采购订单状态不允许发货
- 供应商未确认接单
- 发货数量超过剩余可发数量

## 13. 与现有代码的承接方式

本次不建议重写一套新的发货逻辑，而是分两层实现：

### 13.1 开放接口层

新增专用 controller / service，负责：

- 请求头鉴权
- 幂等判断
- 外部单号映射
- 参数校验
- 错误信息整理

### 13.2 现有发货服务层

继续复用现有：

- `PurchaseSupplierDeliveryService.add_delivery_services`

复用现有的原因：

- 已有供应商发货数量校验
- 已有采购订单状态校验
- 已有发货单头明细落库逻辑
- 已与到货确认、入库确认链路打通

这样可以保证“外部推送发货单”和“供应商门户手工发货单”最终落到同一业务模型中。

## 14. 建议的内部模型

建议新增一个开放接口入参模型，例如：

- `OpenApiSupplierDeliveryPushModel`
- `OpenApiSupplierDeliveryPushDetailModel`

它们与现有 `PurchaseSupplierDeliveryModel` 分离，避免把开放接口字段直接塞进现有供应商门户入参模型。

转换关系如下：

```text
外部 JSON
-> OpenApiSupplierDeliveryPushModel
-> 外部订单映射到内部采购订单明细
-> PurchaseSupplierDeliveryModel
-> add_delivery_services
```

## 15. 测试建议

至少覆盖以下测试：

- 正常创建发货单成功
- 同一个 `externalDeliveryNo` 重复推送命中幂等
- 单条明细映射失败时整单失败
- 多条明细中一条超发时整单失败
- `supplierCode` 与采购订单供应商不一致时整单失败
- 外部系统无权限推送该供应商时失败
- 发货成功后内部发货单头、明细、数量汇总正确

## 16. 本次设计边界

本次设计只覆盖：

- 外部系统推送供应商发货单
- 按外部采购订单号、外部采购订单明细号匹配内部采购订单
- 创建正式供应商发货单

本次不覆盖：

- 外部系统回写修改已有发货单
- 外部系统撤销发货单
- 外部系统推送到货确认
- 外部系统推送入库确认
- 异步消息队列版推送链路

## 17. 推荐结论

推荐按以下口径落地：

- 新增专用开放接口 `POST /open-api/purchase/supplier-deliveries`
- 采用 `token + appKey/signature + supplierCode` 双层校验
- 供应商编码优先直接复用本系统 `partner_code` 对齐外部采购系统 `supplierCode`
- 采用 `externalDeliveryNo` 幂等，重复请求直接成功返回
- 采用 `externalOrderNo + externalOrderDetailNo` 映射内部采购订单明细
- 任意一条明细校验失败时整单失败
- 复用现有供应商发货服务落正式表
- 补齐采购订单、采购订单明细、发货单的外部映射字段

这套方案对现有系统侵入最小，且足够支撑外部采购系统直接用 JSON 推送发货单。
