# /design/order 明细行修改设计

## 背景

当前 [ruoyi-fastapi-frontend/src/views/design/order/index.vue](D:\wzd\111\management-system\ruoyi-fastapi-frontend\src\views\design\order\index.vue) 的详情弹窗中，`物料明细` 只展示行数据，不支持按采购阶段对单行做受控修改。业务要求是在设计订单页详情里为每一项增加修改入口，并按采购阶段限制是否允许直接改：

- 待下单阶段可以直接修改
- 下单、跟单、催单阶段不能直接修改，先展示聊天图标作为“联系供应商沟通”的占位入口
- 发货及之后阶段禁止修改
- 每次修改都必须填写“为什么修改”

本次改造需要真实保存到数据库，不能只做前端展示。

## 目标

为 `/design/order` 的详情弹窗明细表增加单行修改能力，并确保：

- 只允许修改 `材质(materialMark)`、`规格(specification)`、`修改原因(modifyReason)`
- 修改权限由后端按当前采购阶段统一判断
- 前端渲染不自行猜测规则，直接消费后端返回的可编辑能力
- 修改结果落库到设计订单来源的 `purchase_request_detail`
- 修改原因可单独追踪，不与导入备注混用

## 非目标

- 不改 `编码`、`名称`、`数量`、`供应商`
- 不做供应商聊天能力，只放图标与提示
- 不扩展成批量修改
- 不改采购订单页 `/purchase/order`

## 现状

### 页面

- `/design/order` 页面通过 `GET /design/order/list` 拉取列表
- 点击“详情”后，通过 `GET /design/order/{requestId}` 拉取弹窗数据
- 详情弹窗的 `items` 仅返回只读字段，当前没有操作列、编辑态、保存接口

### 数据来源

- 详情明细来自 `purchase_request_detail`
- 当前详情行已返回 `material_mark`、`specification`、`quantity`、`supplier_name`
- 当前表已有 `design_change_impact_note`、`remark`，但都不适合直接承担本次“修改原因”的单一语义

### 阶段能力

- 设计订单详情头部已能得到 `current_stage_code`
- 当前状态和阶段标签已在 `DesignOrderService` 中统一计算
- 但单个明细项还没有“是否允许修改”“为什么不能改”的返回字段

## 方案概述

采用“详情弹窗内行内编辑 + 设计订单专用保存接口 + 明细专用修改原因字段”的方案。

核心思路：

1. 后端在详情接口中为每条明细返回可编辑能力
2. 前端只按后端能力渲染 `修改 / 聊天图标 / 禁止修改`
3. 可编辑时在当前表格行内切换到编辑态
4. 保存时调用新接口更新 `purchase_request_detail`
5. 后端再次按阶段做强校验，保证前端绕不过规则

## 交互设计

### 明细表新增操作列

在 `/design/order` 详情弹窗的 `物料明细` 表新增 `操作` 列。

#### 待下单链路

当明细可编辑时：

- 展示 `修改` 按钮
- 点击后当前行切换为编辑态
- `材质`、`规格` 改为可输入
- 额外出现 `修改原因` 输入框
- 操作区变为 `保存 / 取消`

#### 需沟通链路

当明细处于下单、跟单、催单阶段时：

- 不允许直接修改
- 展示聊天图标
- 点击后提示：`当前阶段请先联系供应商沟通修改`

#### 禁止修改链路

当明细处于发货、到货、入库等后续阶段时：

- 不展示修改入口
- 仅展示灰态禁改表现或空操作位

### 编辑字段

允许编辑字段仅包含：

- `materialMark`
- `specification`
- `modifyReason`

不允许编辑字段：

- `materialNo`
- `materialName`
- `quantity`
- `supplierName`

### 交互约束

- `modifyReason` 必填
- `materialMark`、`specification`、`modifyReason` 提交前都要 trim
- 如果材质和规格都未变化，提示 `未检测到变更`
- 保存成功后只刷新当前详情数据，不跳页
- 取消时恢复该行原值

## 阶段规则

由后端统一根据 `purchase_request.current_stage_code` 判定。

### 允许直接修改

- `upload_import`
- `approval_confirm`
- `split_group`
- `supplier_decision`

### 禁止直接修改，显示聊天图标

- `place_order`
- `follow_up`

### 禁止修改

- `shipping_logistics`
- `receiving_inspection`
- `finish_inbound`
- `cancelled`

如果出现未知阶段，按禁止修改处理，并返回明确阻断原因。

## 数据模型设计

### 表

使用 `purchase_request_detail` 作为本次明细修改的持久化表。

### 字段更新

保存时直接更新：

- `material_mark`
- `specification`

### 新增字段

新增以下字段：

- `design_modify_reason varchar(500) null`
- `design_modify_at timestamp null`
- `design_modify_by bigint null`

设计原因：

- `design_modify_reason` 单独存“这次为什么改”，不污染导入备注
- `design_modify_at` 用于追踪最近一次修改时间
- `design_modify_by` 用于追踪最近一次修改人

本次不做历史版本表，仅保留最近一次修改信息。

## 接口设计

### 详情接口扩展

接口：`GET /design/order/{request_id}`

在 `items` 中增加返回字段：

- `editable: boolean`
- `editBlockedReason: string | null`
- `modifyReason: string | null`
- `requestStageCode: string | null`

字段语义：

- `editable`：当前行是否允许直接修改
- `editBlockedReason`：当前不能直接改时的原因
- `modifyReason`：最近一次修改原因
- `requestStageCode`：供前端需要时透出当前阶段编码

前端以 `editable + editBlockedReason` 作为唯一渲染依据。

### 明细修改接口

接口：`PUT /design/order/item/{detail_id}`

请求体：

```json
{
  "materialMark": "P20",
  "specification": "50*150*85.8",
  "modifyReason": "设计变更后材料与规格同步调整"
}
```

返回：

- 成功：返回更新后的行数据或成功消息
- 失败：返回明确错误信息

### 后端校验

保存前校验：

1. 明细存在，且属于 `source_system = design_upload` 的采购申请
2. 根据所属采购申请阶段判断是否允许直接修改
3. `modifyReason` 非空
4. `materialMark`、`specification` 至少有一个相对原值发生变化

错误信息约定：

- 沟通阶段：`当前阶段请先联系供应商沟通修改`
- 发货后禁改：`发货后禁止修改`
- 无变化：`未检测到变更`
- 明细不存在：`设计订单明细不存在`

## 后端实现设计

### 控制器

文件：

- [design_order_controller.py](D:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\controller\design_order_controller.py)

新增：

- 明细修改请求模型
- `PUT /design/order/item/{detail_id}` 路由

权限沿用设计订单页面编辑权限，建议新增或复用 `design:order:edit`。

### VO

文件：

- [design_order_vo.py](D:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\vo\design_order_vo.py)

新增或扩展：

- `DesignOrderItemDetailModel` 增加 `editable`、`edit_blocked_reason`、`modify_reason`、`request_stage_code`
- 新增 `DesignOrderItemUpdateModel`

### Service

文件：

- [design_order_service.py](D:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\design_order_service.py)

新增职责：

- 提取“设计订单明细是否可编辑”的统一判断函数
- 在详情序列化时为每条 item 填充编辑能力字段
- 新增明细保存服务
- 在保存服务中校验阶段、更新字段、写入修改人和修改时间

### 查询与更新

保存逻辑需要：

- 查 `purchase_request_detail`
- 关联其 `purchase_request`
- 读取 `current_stage_code`
- 更新 `material_mark`、`specification`、`design_modify_reason`、`design_modify_at`、`design_modify_by`

事务内完成并提交。

## 前端实现设计

### API

文件：

- [order.js](D:\wzd\111\management-system\ruoyi-fastapi-frontend\src\api\design\order.js)

新增：

- `updateDesignOrderItem(detailId, data)`

### 页面

文件：

- [index.vue](D:\wzd\111\management-system\ruoyi-fastapi-frontend\src\views\design\order\index.vue)

新增能力：

- 明细表 `操作` 列
- 行内编辑状态管理
- `materialMark`、`specification` 输入态
- `modifyReason` 输入态
- `保存 / 取消`
- 聊天图标与提示
- 禁改状态渲染

### 前端状态管理

建议在详情弹窗内维护：

- 当前编辑中的 `detailId`
- 当前行草稿值
- 单行保存中状态

约束：

- 同时只允许一行处于编辑态
- 打开新行编辑前，如果已有未保存编辑，先提示用户处理

## 数据流

### 打开详情

1. 用户点击列表页“详情”
2. 前端请求 `GET /design/order/{request_id}`
3. 后端返回详情头部、明细、每行可编辑能力
4. 前端按返回字段渲染 `修改 / 聊天图标 / 禁改`

### 保存修改

1. 用户点击 `修改`
2. 行切为编辑态
3. 用户填写新材质、新规格、修改原因
4. 前端调用 `PUT /design/order/item/{detail_id}`
5. 后端校验阶段与字段合法性
6. 后端更新 `purchase_request_detail`
7. 前端提示成功并刷新当前详情

## 错误处理

### 前端

- 保存失败时保留用户已输入内容，不强制退出编辑态
- 聊天图标点击只提示，不调用后端
- 对后端错误消息直接展示，避免二次翻译失真

### 后端

- 阶段不允许时返回明确业务错误
- 明细不存在时返回 404 或明确业务异常
- 未发生变更时返回可读提示

## 测试设计

### 后端单测

扩展 [test_design_order_service.py](D:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_design_order_service.py)：

- 详情项在待下单阶段返回 `editable=true`
- `place_order` / `follow_up` 返回 `editable=false` 且阻断原因为联系供应商
- `shipping_logistics` 及以后返回 `editable=false` 且阻断原因为发货后禁止修改
- 修改接口在允许阶段更新成功
- 修改接口在沟通阶段拒绝保存
- 修改接口在发货后拒绝保存
- 空 `modifyReason` 拒绝
- 无变化拒绝

### 前端测试

扩展 [design-order-page.test.mjs](D:\wzd\111\management-system\ruoyi-fastapi-frontend\tests\design-order-page.test.mjs)：

- 详情表存在 `操作` 列
- 页面存在 `修改` 入口
- 页面存在聊天图标或相关提示逻辑
- 页面存在 `保存 / 取消`
- 页面存在 `modifyReason` 或中文“修改原因”输入逻辑

## 风险与约束

### 语义风险

若继续复用 `remark` 或 `design_change_impact_note` 存修改原因，会与历史导入说明或设计变更说明混淆。本方案通过新增专用字段规避该问题。

### 审计限制

本次仅保留最近一次修改信息，不保留逐次变更历史。如果后续需要完整审计，应追加修改日志表。

### 阶段口径风险

本方案以 `purchase_request.current_stage_code` 作为唯一判定来源。如果后续业务要求按单行采购状态判断，则需再次收敛规则，但不会影响本次接口结构。

## 实施范围

本次改动涉及：

- 前端 `design order` 页面与 API
- 后端 `design order` controller / vo / service
- `purchase_request_detail` 表结构迁移
- 前后端对应测试

## 验收标准

- `/design/order` 详情弹窗明细表出现 `操作` 列
- 待下单阶段明细可行内修改材质、规格，并要求填写修改原因
- 下单 / 跟单阶段只显示聊天图标，点击提示联系供应商
- 发货及后续阶段无法修改
- 保存后数据真实写入数据库，再次打开详情能看到新值和修改原因
- 前后端测试覆盖新规则并通过
