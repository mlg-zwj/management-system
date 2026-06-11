# 设计上传下单到采购闭环 API 对接文档

本文档面向外部 AI 工作流项目，用于通过本系统已有 API 自动执行“设计上传下单 -> 采购审批 -> 拆单 -> 决策 -> 订单 -> 到货 -> 入库”的采购闭环。

登录状态token：

eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiMSIsInVzZXJfbmFtZSI6ImFkbWluIiwiZGVwdF9uYW1lIjoiXHU5NzUyXHU1YzliXHU1MjA2XHU1MTZjXHU1M2Y4Iiwic2Vzc2lvbl9pZCI6IjAzMmRhZGMxLTEwZTctNGUxMi04MTc2LWE1ZDk0ZDBiNWQ3ZCIsImxvZ2luX2luZm8iOnsiaXBhZGRyIjpudWxsLCJsb2dpbkxvY2F0aW9uIjoiXHU2NzJhXHU3N2U1IiwiYnJvd3NlciI6IkVkZ2UgMTQ4Iiwib3MiOiJXaW5kb3dzIDEwIiwibG9naW5UaW1lIjoiMjAyNi0wNS0zMCAxNTowOTozMCJ9LCJleHAiOjI2NDQxMjQ5NzB9.fU5EDtVRPWIAJ-3cX5xqSKx9ExKSQ9fC3O_HQy33EtM

## 1. 通用约定

### 1.1 Base URL

前端项目使用 `VITE_APP_BASE_API` 作为请求前缀。外部 AI 工作流项目对接时，应使用部署环境中的后端网关地址作为 Base URL。

示例：

```txt
https://example.com/prod-api
```

### 1.2 登录

除登录、验证码外，本文档内接口均需要登录态。

```http
POST /login
Content-Type: application/x-www-form-urlencoded
```

请求体：

```txt
username=admin&password=123456&code=abcd&uuid=xxxxxxxx
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `username` | string | 是 | 登录账号 |
| `password` | string | 是 | 登录密码 |
| `code` | string | 视配置 | 验证码；如果系统启用验证码则必填 |
| `uuid` | string | 视配置 | 验证码会话编号，来自 `/captchaImage` |

如启用验证码，先调用：

```http
GET /captchaImage
```

登录成功后，普通接口返回体中会包含 `token`。后续请求统一携带：

```http
Authorization: Bearer <token>
```

### 1.3 通用请求头

JSON 接口：

```http
Authorization: Bearer <token>
Content-Type: application/json;charset=utf-8
```

文件上传接口：

```http
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

说明：

- 外部 AI 工作流项目建议显式传 `Authorization` 头，不要依赖浏览器 Cookie。
- JSON 字段名使用小驼峰，例如 `sessionId`、`requestId`、`previewRows`。
- 时间字段建议传 ISO 格式，例如 `2026-06-03T10:00:00`。
- 数量、价格、金额字段建议传数字，不要传字符串。

### 1.4 通用响应格式

普通响应：

```json
{
  "code": 200,
  "msg": "操作成功",
  "success": true,
  "time": "2026-05-30T15:10:42",
  "data": {}
}
```

分页响应通常包含：

```json
{
  "code": 200,
  "msg": "操作成功",
  "success": true,
  "rows": [],
  "pageNum": 1,
  "pageSize": 10,
  "total": 0,
  "hasNext": false
}
```

常见错误：

| code | 说明 | 处理方式 |
|---:|---|---|
| 401 | 用户未登录或 token 未传 | 重新登录，带 `Authorization: Bearer <token>` |
| 403 | 无接口权限 | 给调用账号配置对应菜单/按钮权限 |
| 500 | 业务校验失败或服务异常 | 查看 `msg`，按业务规则修正参数 |

## 2. 推荐调用顺序

标准无人化链路：

1. `GET /captchaImage`，如启用验证码
2. `POST /login`
3. `POST /design/upload/parse`
4. `POST /design/upload/ai-check`
5. `POST /design/upload/confirm-import`
6. `GET /design/order/{requestId}`
7. `GET /purchase/approval/request/{requestId}`
8. `POST /purchase/approval/approve`
9. `GET /purchase/workbench/split/{requestId}`
10. `POST /purchase/workbench/split/confirm`
11. `GET /purchase/decision/list`
12. `GET /purchase/decision/{groupId}`
13. `POST /purchase/decision/{groupId}/confirm`
14. `POST /purchase/decision/{groupId}/create-order`
15. `GET /purchase/order/list`
16. `GET /purchase/order/detail/list/{orderId}`
17. `GET /purchase/delivery-plan/list`
18. `POST /purchase/delivery-plan/split`，如需要拆送货计划
19. `GET /purchase/arrival-confirm/list`
20. `POST /purchase/arrival-confirm/{deliveryId}/confirm`
21. `GET /material/inbound/list` 或 `POST /material/inbound`
22. `PUT /material/inbound/{inboundId}/confirm`

关键说明：

- 设计上传确认导入后，会生成 `purchase_request` 和 `purchase_request_detail`。
- 设计上传生成的采购申请来源为 `source_system = design_upload`。
- 采购审批应走 `/purchase/approval/approve`，不要调用旧接口 `PUT /purchase/request/approve/{id}`。

## 3. 设计上传接口

### 3.1 解析设计文件

```http
POST /design/upload/parse
Content-Type: multipart/form-data
```

FormData：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `file` | file | 是 | 设计上传文件，通常为 Excel |
| `sheetType` | string | 是 | 模板类型，例如 `steel_plate` |

返回关键字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `sessionId` | number | 解析会话 ID，后续确认导入必须传 |
| `fileName` | string | 上传文件名 |
| `sheetType` | string | 解析模板类型 |
| `moldCode` | string | 解析到的模具编号 |
| `moldCodeMatched` | boolean | 模具编号是否匹配 |
| `warnings` | array | 警告信息 |
| `errors` | array | 错误信息 |
| `techRequirements` | object | 技术要求结构化信息 |
| `technicalRequirements` | array | 技术要求文本行 |
| `previewRows` | array | 解析预览明细 |
| `canImport` | boolean | 是否允许确认导入 |
| `duplicateUpload` | boolean | 是否重复上传 |
| `duplicateRequestNo` | string | 重复时对应的历史采购申请编号 |
| `totalQuantity` | number | 总数量 |
| `expectedDate` | string | 默认期望日期 |
| `hasExistingPurchaseContext` | boolean | 是否已有采购上下文 |
| `existingOrders` | object | 已有采购订单摘要 |

### 3.2 AI 校验预览数据

```http
POST /design/upload/ai-check
Content-Type: application/json
```

请求体：

```json
{
  "sessionId": 123,
  "sheetType": "steel_plate",
  "moldCode": "M250001",
  "previewRows": []
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `sessionId` | number | 否 | 解析会话 ID |
| `sheetType` | string | 是 | 模板类型 |
| `moldCode` | string | 否 | 模具编号 |
| `previewRows` | array | 是 | 解析预览明细，通常直接使用 `/parse` 返回的 `previewRows` |

`previewRows` 中常见字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `itemCode` / `materialNo` | string | 物料编码 |
| `itemName` / `materialName` | string | 物料名称 |
| `specRaw` / `specification` | string | 原始规格或规格 |
| `qty` / `quantity` | number | 数量 |
| `length` | number | 长度 |
| `width` | number | 宽度 |
| `height` | number | 厚度/高度 |
| `materialMark` / `material_mark` | string | 材质标记 |

外部 AI 工作流项目不建议自行构造 `previewRows`，应以 `/design/upload/parse` 返回为准，仅在确认业务需要时修改。

### 3.3 确认导入，生成采购申请

```http
POST /design/upload/confirm-import
Content-Type: application/json
```

请求体：

```json
{
  "sessionId": 123,
  "sheetType": "steel_plate",
  "moldCode": "M250001",
  "designOrderType": "new_model",
  "designOrderSubType": null,
  "urgencyLevel": "normal",
  "importMode": "new_request",
  "hasExistingPurchaseContext": false,
  "previewRows": []
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `sessionId` | number | 是 | 解析会话 ID，来自 `/design/upload/parse` |
| `sheetType` | string | 是 | 模板类型 |
| `moldCode` | string | 否 | 模具编号 |
| `designOrderType` | string | 否 | 设计订单类型，默认 `new_model` |
| `designOrderSubType` | string | 否 | 设计订单子类型，工艺异常等场景使用 |
| `urgencyLevel` | string | 否 | 紧急程度，默认 `normal` |
| `importMode` | string | 否 | 导入模式，默认 `new_request` |
| `hasExistingPurchaseContext` | boolean | 否 | 是否已有采购上下文 |
| `previewRows` | array | 是 | 确认导入的预览明细 |

常见枚举建议：

| 字段 | 值 | 说明 |
|---|---|---|
| `designOrderType` | `new_model` | 新开模/新单 |
| `designOrderType` | `process_abnormal` | 工艺异常补采 |
| `importMode` | `new_request` | 新建采购申请 |
| `importMode` | `append_request` | 追加请购 |
| `urgencyLevel` | `normal` | 普通 |
| `urgencyLevel` | `urgent` | 紧急 |

返回关键字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `requestId` | number | 采购申请 ID |
| `requestNo` | string | 采购申请编号 |
| `createdMode` | string | 创建模式 |
| `message` | string | 处理结果 |

## 4. 设计订单查询

### 4.1 查询设计订单列表

```http
GET /design/order/list?pageNum=1&pageSize=20&keyword=M250001
```

Query 字段：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `keyword` | string | 否 | 订单号、采购申请号、模具号关键字 |
| `status` | string | 否 | 状态筛选 |
| `pageNum` | number | 否 | 页码，默认 1 |
| `pageSize` | number | 否 | 每页条数，默认 20 |

### 4.2 查询设计订单详情

```http
GET /design/order/{requestId}
```

返回关键字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `requestId` | number | 采购申请 ID |
| `orderNo` | string | 展示订单号 |
| `moldNo` | string | 模具编号 |
| `currentStageCode` | string | 当前阶段编码 |
| `currentStageLabel` | string | 当前阶段名称 |
| `abnormalFlag` | boolean | 是否异常 |
| `nodes` | array | 阶段节点 |
| `summary` | object | 汇总统计 |
| `items` | array | 明细行 |

### 4.3 修改设计订单明细

```http
PUT /design/order/item/{detailId}
Content-Type: application/json
```

请求体：

```json
{
  "materialMark": "45#",
  "specification": "100L*50W*10T",
  "modifyReason": "设计修正"
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `materialMark` | string | 否 | 材质标记 |
| `specification` | string | 否 | 规格 |
| `modifyReason` | string | 是 | 修改原因 |

## 5. 采购审批接口

### 5.1 查询审批待办

```http
GET /purchase/approval/todo/list?pageNum=1&pageSize=10&requestNo=PR202605300001
```

Query 字段：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `pageNum` | number | 否 | 页码 |
| `pageSize` | number | 否 | 每页条数 |
| `requestNo` | string | 否 | 采购申请编号 |
| `applicantName` | string | 否 | 申请人名称 |

### 5.2 查询采购申请审批详情

```http
GET /purchase/approval/request/{requestId}
```

返回包含：

| 字段 | 类型 | 说明 |
|---|---|---|
| `task` | object | 当前待办任务 |
| `request` | object | 采购申请主信息 |
| `details` | array | 采购申请明细 |
| `records` | array | 审批记录 |
| `instance` | object | workflow 实例 |

### 5.3 审批通过

```http
POST /purchase/approval/approve
Content-Type: application/json
```

请求体：

```json
{
  "requestId": 18,
  "taskId": null,
  "sourceMode": "legacy_pending",
  "expectedDate": "2026-06-03",
  "comment": "同意"
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `requestId` | number | 条件必填 | 采购申请 ID；设计上传生成的单据建议传这个 |
| `taskId` | number | 条件必填 | 待办任务 ID；已有 workflow 待办时可传 |
| `sourceMode` | string | 否 | 来源模式，常见 `legacy_pending`、`workflow` |
| `expectedDate` | string | 否 | 期望到货日期 |
| `comment` | string | 否 | 审批意见 |

说明：

- `requestId` 和 `taskId` 至少传一个。
- 设计上传导入后若尚无 workflow 实例，传 `requestId` 即可，后端审批服务会兼容处理。

### 5.4 审批驳回

```http
POST /purchase/approval/reject
Content-Type: application/json
```

请求体：

```json
{
  "requestId": 18,
  "taskId": null,
  "sourceMode": "legacy_pending",
  "comment": "资料不完整"
}
```

字段说明同审批通过。

## 6. 拆单分组接口

### 6.1 查询待拆单列表

```http
GET /purchase/workbench/split/list
```

### 6.2 查询拆单详情

```http
GET /purchase/workbench/split/{requestId}
```

返回关键字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `requestId` | number | 采购申请 ID |
| `requestNo` | string | 采购申请编号 |
| `pendingDetails` | array | 待拆明细 |
| `groups` | array | 可用分组 |

### 6.3 提交拆单结果

```http
POST /purchase/workbench/split/confirm
Content-Type: application/json
```

请求体：

```json
{
  "requestId": 18,
  "assignments": [
    {
      "requestDetailId": 101,
      "targetGroupKey": "group-1",
      "receiveSiteId": 1,
      "receiveSiteName": "本厂仓库",
      "receiveSiteType": "factory",
      "receiveAddressSnapshot": "上海市..."
    }
  ]
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `requestId` | number | 是 | 采购申请 ID |
| `assignments` | array | 是 | 明细到分组的分配结果 |
| `requestDetailId` | number | 是 | 采购申请明细 ID |
| `targetGroupKey` | string | 是 | 目标分组 key，来自拆单详情返回 |
| `receiveSiteId` | number | 否 | 收货点 ID |
| `receiveSiteName` | string | 否 | 收货点名称 |
| `receiveSiteType` | string | 否 | 收货点类型 |
| `receiveAddressSnapshot` | string | 否 | 收货地址快照 |

返回关键字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `requestId` | number | 采购申请 ID |
| `groupCount` | number | 创建分组数量 |
| `groups` | array | 创建的采购决策分组 |

## 7. 采购决策接口

### 7.1 查询采购决策分组

```http
GET /purchase/decision/list
```

### 7.2 查询采购决策详情

```http
GET /purchase/decision/{groupId}
```

可选 query：

| 字段 | 类型 | 说明 |
|---|---|---|
| `supplierId` | number | 预览指定供应商 |

### 7.3 确认供应商、价格和交期

```http
POST /purchase/decision/{groupId}/confirm
Content-Type: application/json
```

请求体：

```json
{
  "supplierId": 2001,
  "deliveryDate": "2026-06-03T00:00:00",
  "pricingMode": "manual",
  "suggestedPrice": 12.5,
  "finalConfirmedPrice": 12.5,
  "pricingRemark": "AI自动比价确认"
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `supplierId` | number | 否 | 最终确认供应商 ID |
| `deliveryDate` | string | 是 | 确认交期 |
| `pricingMode` | string | 是 | 定价方式 |
| `suggestedPrice` | number | 否 | 建议价 |
| `finalConfirmedPrice` | number | 是 | 最终确认价格 |
| `pricingRemark` | string | 否 | 定价备注 |

### 7.4 生成采购订单

```http
POST /purchase/decision/{groupId}/create-order
```

返回中关注：

| 字段 | 类型 | 说明 |
|---|---|---|
| `orderId` | number | 采购订单 ID |
| `orderNo` | string | 采购订单编号 |
| `supplierId` | number | 供应商 ID |
| `supplierName` | string | 供应商名称 |

## 8. 采购订单接口

### 8.1 查询采购订单

```http
GET /purchase/order/list?pageNum=1&pageSize=10&requestId=18
```

常用 query：

| 字段 | 类型 | 说明 |
|---|---|---|
| `pageNum` | number | 页码 |
| `pageSize` | number | 每页条数 |
| `requestId` | number | 采购申请 ID |
| `requestNo` | string | 采购申请编号 |
| `orderNo` | string | 采购订单编号 |
| `partnerName` | string | 供应商名称 |
| `status` | number | 订单状态 |

### 8.2 查询采购订单详情

```http
GET /purchase/order/{orderId}
```

### 8.3 查询采购订单明细

```http
GET /purchase/order/detail/list/{orderId}
```

## 9. 送货计划接口

### 9.1 查询送货计划

```http
GET /purchase/delivery-plan/list?pageNum=1&pageSize=10&purchaseOrderDetailId=301
```

Query 字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `purchaseOrderId` | number | 采购订单 ID |
| `purchaseOrderDetailId` | number | 采购订单明细 ID |
| `supplierId` | number | 供应商 ID |
| `receiverPartnerId` | number | 收货方 ID |
| `receiveMode` | string | 收货模式 |
| `status` | string | 计划状态 |
| `pageNum` | number | 页码 |
| `pageSize` | number | 每页条数 |

### 9.2 拆分送货计划

```http
POST /purchase/delivery-plan/split
Content-Type: application/json
```

请求体：

```json
{
  "purchaseOrderDetailId": 301,
  "replaceExistingPending": false,
  "plans": [
    {
      "plannedQuantity": 2,
      "receiveMode": "company_warehouse",
      "receiveSiteId": 1,
      "receiveSiteName": "本厂仓库",
      "receiveSiteType": "factory",
      "receiverPartnerId": null,
      "receiverPartnerName": null,
      "addressSnapshot": null,
      "contactSnapshot": null,
      "phoneSnapshot": null,
      "remark": "自动拆分"
    }
  ]
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `purchaseOrderDetailId` | number | 是 | 采购订单明细 ID |
| `replaceExistingPending` | boolean | 否 | 是否替换已有待发货计划 |
| `plans` | array | 是 | 送货计划数组 |
| `plannedQuantity` | number | 是 | 计划送货数量 |
| `receiveMode` | string | 是 | 收货模式 |
| `receiveSiteId` | number | 否 | 收货点 ID |
| `receiveSiteName` | string | 否 | 收货点名称 |
| `receiveSiteType` | string | 否 | 收货点类型 |
| `receiverPartnerId` | number | 否 | 收货方伙伴 ID |
| `receiverPartnerName` | string | 否 | 收货方名称 |
| `addressSnapshot` | string | 否 | 地址快照 |
| `contactSnapshot` | string | 否 | 联系人快照 |
| `phoneSnapshot` | string | 否 | 电话快照 |
| `remark` | string | 否 | 备注 |

## 10. 到货确认接口

### 10.1 查询到货确认列表

```http
GET /purchase/arrival-confirm/list?pageNum=1&pageSize=10&purchaseOrderNo=PO202605300001
```

Query 字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `pageNum` | number | 页码 |
| `pageSize` | number | 每页条数 |
| `deliveryNo` | string | 发货单号 |
| `purchaseOrderId` | number | 采购订单 ID |
| `purchaseOrderNo` | string | 采购订单编号 |
| `partnerId` | number | 供应商 ID |
| `arrivalStatus` | string | 到货状态 |

### 10.2 查询到货详情

```http
GET /purchase/arrival-confirm/{deliveryId}
```

### 10.3 提交到货确认

```http
POST /purchase/arrival-confirm/{deliveryId}/confirm
Content-Type: application/json
```

请求体：

```json
{
  "remark": "AI自动到货确认",
  "confirmDetails": [
    {
      "deliveryDetailId": 501,
      "confirmedArrivalQty": 2,
      "missingQty": 0,
      "damagedQty": 0,
      "remark": "数量一致"
    }
  ]
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `remark` | string | 否 | 到货确认备注 |
| `confirmDetails` | array | 是 | 到货确认明细 |
| `deliveryDetailId` | number | 是 | 发货明细 ID |
| `confirmedArrivalQty` | number | 否 | 确认到货数量，默认 0 |
| `missingQty` | number | 否 | 缺件数量，默认 0 |
| `damagedQty` | number | 否 | 破损数量，默认 0 |
| `remark` | string | 否 | 明细备注 |

## 11. 入库接口

### 11.1 查询入库单

```http
GET /material/inbound/list?pageNum=1&pageSize=10&orderNo=PO202605300001
```

常用 query：

| 字段 | 类型 | 说明 |
|---|---|---|
| `pageNum` | number | 页码 |
| `pageSize` | number | 每页条数 |
| `inboundNo` | string | 入库单号 |
| `orderNo` | string | 采购订单编号 |
| `moldNo` | string | 模具编号 |
| `partnerName` | string | 供应商名称 |
| `status` | number | 入库状态 |
| `beginTime` | string | 开始时间 |
| `endTime` | string | 结束时间 |

### 11.2 新建入库单

```http
POST /material/inbound
Content-Type: application/json
```

请求体：

```json
{
  "orderId": 88,
  "orderNo": "PO202605300001",
  "moldNo": "M250001",
  "partNo": null,
  "partnerId": 2001,
  "partnerName": "供应商A",
  "inboundType": 1,
  "totalQuantity": 10,
  "totalAmount": 1250,
  "status": 0,
  "inboundDate": "2026-06-03T10:00:00",
  "warehouse": "本厂仓库",
  "inspectorId": null,
  "inspectorName": null,
  "inspectTime": null,
  "inspectResult": null,
  "remark": "AI自动入库",
  "detailList": []
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---:|---|
| `orderId` | number | 否 | 采购订单 ID |
| `orderNo` | string | 否 | 采购订单编号 |
| `moldNo` | string | 否 | 模具编号 |
| `partNo` | string | 否 | 零件编号 |
| `partnerId` | number | 否 | 供应商 ID |
| `partnerName` | string | 否 | 供应商名称 |
| `inboundType` | number | 否 | 入库类型 |
| `totalQuantity` | number | 否 | 入库总数量 |
| `totalAmount` | number | 否 | 入库总金额 |
| `status` | number | 否 | 入库单状态 |
| `inboundDate` | string | 否 | 入库日期 |
| `warehouse` | string | 否 | 仓库 |
| `inspectorId` | number | 否 | 检验人 ID |
| `inspectorName` | string | 否 | 检验人名称 |
| `inspectTime` | string | 否 | 检验时间 |
| `inspectResult` | number | 否 | 检验结果 |
| `remark` | string | 否 | 备注 |
| `detailList` | array | 否 | 入库明细数组 |

### 11.3 确认入库

```http
PUT /material/inbound/{inboundId}/confirm
```

无请求体。路径参数：

| 字段 | 类型 | 说明 |
|---|---|---|
| `inboundId` | number | 入库单 ID |

## 12. 注意事项

1. `POST /design/upload/confirm-import` 返回 401 时，说明没有带 token 或 token 已失效。
2. 外部 AI 工作流项目必须每个业务请求都带 `Authorization: Bearer <token>`。
3. 设计上传下单不是从 `POST /purchase/request` 开始，而是从 `/design/upload/parse` 开始。
4. 审批统一走 `/purchase/approval/approve` 和 `/purchase/approval/reject`。
5. 旧接口 `PUT /purchase/request/approve/{id}` 不建议使用。
6. `previewRows` 建议直接复用解析接口返回内容，AI 不要凭空拼明细。
7. 写操作建议先查询详情，再根据返回 ID 发起下一步动作。
