# ProcureCrab 采购完整闭环分阶段落地方案

**日期**：2026-05-09

## 1. 文档定位

本文用于把第 7 版已确认的采购主流程收口为一条可执行的实施路线，直接指导 `management-system` 采购域从入口到入库完工的完整闭环落地。

本文不是新增一套业务设计，而是对现有设计、迁移、接口和页面方案做实施编排，重点回答三件事：

1. 先做什么
2. 每一阶段做到什么程度
3. 如何保证主流程不再分叉

## 2. 实施前提

本轮实施必须遵守以下前提：

- 统一主流程以第 7 版采购主链为准：
  `导入/申请 -> 审批确认 -> 拆单分组 -> 供应商决策 -> 下单 -> 跟单催交 -> 发货物流 -> 收货验收 -> 入库完工`
- 主流程只保留一套状态口径，不再并存第二套采购主状态机。
- `分组` 是采购执行最小单元，后续执行能力尽量下沉到分组层。
- 异常、驳回、补资料、追加采购、设计变更等不进入主流程状态，统一作为旁路事件或后续增强处理。
- 当前项目仍处于开发阶段，不做旧数据兼容，不保留旧字段包袱。
- 对于明显阻碍统一口径的旧字段、旧表、旧状态定义，可以直接删除、重建或替换，不额外设计兼容层。
- 本轮目标是打通完整闭环，不在本方案内展开 AI、多级审批中心、复杂异常中心、外部协同增强等非闭环必需能力。

## 3. 阶段划分与总顺序

建议整条实施路线拆成 4 个阶段，严格沿主流程顺着推进，不做脱离主链的横切开发。

### 3.1 阶段一：统一主流程基线

目标是把采购域的基础口径收稳，作为后续所有开发的统一底座。

主要工作：

- 统一主流程图和状态字典
- 统一主单、分组、订单、到货、入库的阶段解释
- 清理或替换旧字段、旧表、旧状态定义
- 建立后端统一口径的基础服务或注册表

交付结果：

- 同一张采购单在所有页面和接口中的阶段解释一致
- 后续开发不再依赖页面各自维护状态标签

### 3.2 阶段二：打通入口到执行前半段

目标是打通 `导入/申请 -> 审批确认 -> 拆单分组 -> 供应商决策 -> 下单`。

主要工作：

- 统一采购入口
- 接入审批
- 落地拆单分组
- 打通供应商决策与下单链路

交付结果：

- 系统能从入口一路推进到正式下单
- 不需要人工拼接状态

### 3.3 阶段三：打通执行后半段闭环

目标是打通 `跟单催交 -> 发货物流 -> 收货验收 -> 入库完工`。

主要工作：

- 跟单催交能力
- 发货物流接入
- 收货验收流程
- 入库完工回写

交付结果：

- 采购执行链形成完整闭环
- 订单、发货、到货、入库之间数量口径一致、状态推进一致、可回溯一致

### 3.4 阶段四：补强异常与流程增强

目标是在主闭环稳定后，再处理复杂旁路和增强能力。

主要工作：

- 异常旁路处理
- 追加采购和补传
- 设计变更回流
- 需要时再补工作台和列表增强

交付结果：

- 异常能力可用，但不污染主流程状态
- 主流程和增强能力边界清晰

## 4. 阶段交付物

### 4.1 阶段一交付物

- 统一采购主流程图和状态字典
- 统一主单、分组、订单、到货、入库的阶段解释
- 清理或替换旧字段、旧表、旧状态定义
- 建立后端统一口径的基础服务

### 4.2 阶段二交付物

- 采购入口统一
- 审批接入打通
- 拆单分组落地
- 供应商决策和下单链路打通

### 4.3 阶段三交付物

- 跟单催交能力
- 发货物流接入
- 收货验收流程
- 入库完工回写

### 4.4 阶段四交付物

- 异常旁路处理
- 追加采购和补传
- 设计变更回流
- 工作台和列表增强

## 5. 阶段改造范围

为了保证本方案可直接落到当前代码仓，建议各阶段的改造范围直接对应现有后端服务、控制器、前端页面和核心数据对象，不再重新发明新的模块分层。

### 5.1 阶段一改造范围

后端重点模块：

- `purchase_status_registry.py`
- `unified_procurement_flow_service.py`
- `purchase_request_service.py`
- `purchase_workbench_service.py`
- 相关读侧 controller 和 VO

前端重点页面：

- `src/views/purchase/overview`
- `src/views/purchase/request`
- `src/views/purchase/workbench`

核心对象范围：

- `purchase_request`
- `purchase_request_detail`
- `purchase_request_split_group`
- `purchase_order`
- `purchase_supplier_delivery`
- `purchase_supplier_arrival_confirm`
- `material_inbound`

本阶段要求：

- 统一这些对象的阶段解释
- 能删就删，能重建就重建，不为旧字段保留过渡层

### 5.2 阶段二改造范围

后端重点模块：

- `design_upload_parse_service.py`
- `design_upload_validation_service.py`
- `design_upload_import_service.py`
- `purchase_request_service.py`
- `purchase_approval_service.py`
- `purchase_approval_hook_service.py`
- `workflow_service.py`
- `workflow_seed_service.py`
- `purchase_decision_service.py`
- `purchase_order_service.py`

前端重点页面与接口：

- `src/views/design/upload`
- `src/views/purchase/request`
- `src/views/purchase/approval`
- `src/views/purchase/splitWorkbench`
- `src/views/purchase/decision`
- `src/views/purchase/order`
- `src/api/design/upload.js`
- `src/api/purchase/request.js`
- `src/api/purchase/approval.js`
- `src/api/purchase/decision.js`
- `src/api/purchase/order.js`

本阶段要求：

- 入口统一收口到采购申请主链
- 审批只承担“审批确认节点”的推进职责
- 拆单分组完成后，供应商决策和下单必须以分组为准

### 5.3 阶段三改造范围

后端重点模块：

- `purchase_order_service.py`
- `purchase_supplier_delivery_service.py`
- `purchase_arrival_confirm_service.py`
- `material_inbound_service.py`
- `material_inbound_detail_service.py`
- `purchase_direct_delivery_service.py`

前端重点页面与接口：

- `src/views/purchase/order`
- `src/views/purchase/supplierDelivery`
- `src/views/purchase/arrivalConfirm`
- `src/views/purchase/directDelivery`
- `src/api/purchase/supplierDelivery.js`
- `src/api/purchase/arrivalConfirm.js`
- `src/api/purchase/directDelivery.js`

本阶段要求：

- 订单、发货、到货、入库之间以同一条主链关联
- 数量口径统一到“订单数量、发货数量、到货数量、入库数量”四段关系
- 入库完工后能稳定回写采购执行完成态

### 5.4 阶段四改造范围

后端重点模块：

- `design_change_service.py`
- `design_change_submit_service.py`
- `delivery_change_service.py`
- 后续新增的异常旁路服务

前端重点页面：

- `src/views/purchase/supplierDeliveryException`
- `src/views/purchase/workbench`
- 需要补强的异常列表或详情页

本阶段要求：

- 所有增强能力都挂到既有主链对象上
- 不单独造第二套异常主流程

## 6. 实际落地顺序

建议按下面顺序执行：

1. 删旧口径，定唯一状态字典和阶段边界。
2. 定主单、分组、订单、到货、入库之间的核心对象关系。
3. 打通入口，统一采购申请生成方式。
4. 接入审批，只把“审批确认是否完成”挂到主流程。
5. 落地拆单分组，并明确分组是执行单元。
6. 完成供应商决策与下单。
7. 完成发货、到货、验收、入库闭环。
8. 最后再补异常旁路和流程增强。

## 7. 风险与约束

本方案落地时，最重要的约束不是功能多少，而是任何改造都不能偏离统一主流程。

必须避免以下情况：

- 重新保留旧采购主状态口径
- 为局部页面临时补一套流程解释
- 把驳回、延期、部分到货、补资料直接塞进主流程状态
- 在前 3 个阶段提前展开异常中心、AI、多级审批、复杂协同
- 先做前端壳子，再回头补状态和数据关系

主要风险：

- 边做边改口径，导致阶段定义再次分裂
- 入口数据不稳定，后续执行链反复返工
- 异常处理过早，主链被复杂分支拖住
- 分组层没有真正成为执行单元，导致后续对象模型再次分散

## 8. 验收标准

以下条件满足时，可认为完整闭环已经落地：

- 一条采购单可以从入口走到入库完工
- 任一阶段状态只存在一套口径
- 分组、订单、到货、入库的数量关系能对上
- 异常不污染主流程状态
- 页面与接口对同一张采购单的阶段解释一致
