# ProcureCrab 阶段三验收清单

**日期**：2026-05-11

## 1. 验收口径

本清单对应 [2026-05-09-procurecrab-full-closed-loop-implementation-roadmap.md](2026-05-09-procurecrab-full-closed-loop-implementation-roadmap.md) 中的阶段三：

```text
跟单催交 -> 发货物流 -> 收货验收 -> 入库完工
```

阶段三完成的判定不是新增一套发货或入库页面，而是采购订单下达后，普通仓库收货和直送委外两类执行路径都能沿同一条采购主链回写到订单和采购申请。

## 2. 交付物核对

### 2.1 跟单催交能力

- 采购订单列表增加执行阶段和执行数量快照。
- 执行阶段统一使用主流程阶段口径：下单、跟单催交、发货物流、收货验收、完工入库。
- 订单明细已有供应商进度、预计完成时间、最新预计到货、延期标识和延期原因，可支撑跟单催交读侧跟进。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_vo.py`
- `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`

### 2.2 发货物流接入

- 普通采购继续使用供应商发货单作为发货物流对象。
- 普通发货处理入口不再直接生成入库，旧入口统一引导到到货确认。
- 采购订单列表支持按收货方式跳转：普通仓库订单进入到货确认，直送委外订单进入直送发货确认。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_delivery_dao.py`
- `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/supplierDelivery/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/directDelivery/index.vue`

### 2.3 收货验收流程

- 到货确认列表支持按采购订单 ID 和采购订单号过滤，订单页深链进入后能聚焦对应订单。
- 到货确认详情展示发货物流、到货数量、异常数量、已入库数量、待入库数量。
- 到货确认完成后，待入库数量以已确认到货数量为准，不再以发货数量直接进入入库。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_arrival_confirm_vo.py`
- `ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue`
- `ruoyi-fastapi-frontend/tests/purchase-arrival-confirm-route.test.mjs`

### 2.4 入库完工回写

- 到货确认页进入入库时，列表行和详情明细行都传递同一张发货单 ID，避免把发货明细 ID 当作发货单 ID。
- 入库页已有 `supplierEntry=1&deliveryId=...` 自动打开能力，可以按发货单加载待入库明细。
- 普通仓库入库确认后同步采购订单明细入库数量、订单主单状态、采购申请明细跟踪数量。
- 直送委外在公司确认后同步同一套采购订单和采购申请明细跟踪链路。

涉及文件：

- `ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_direct_delivery_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_request_detail_service.py`
- `ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue`

## 3. 验收命令

后端阶段三服务回归：

```powershell
python -m unittest test_purchase_order_service.py test_purchase_arrival_confirm_service.py test_purchase_supplier_delivery_service.py test_purchase_phase3_execution_closure.py
```

运行目录：

```powershell
ruoyi-fastapi-backend/tests
```

前端阶段三页面回归：

```powershell
node ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-arrival-confirm-route.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-direct-delivery-route.test.mjs
```

运行目录：

```powershell
management-system
```

前端生产构建：

```powershell
cmd /c npm run build:prod
```

运行目录：

```powershell
ruoyi-fastapi-frontend
```

## 4. 完成判定

满足以下条件时，阶段三可以标记为完成：

- 已确认采购订单可以在订单列表看到当前执行阶段和订、发、到、入四段数量。
- 普通仓库订单可以从订单列表进入到货确认，并按订单过滤到货记录。
- 到货确认后只能从已确认到货数量进入入库，不再走旧的发货单直入库入口。
- 普通仓库入库确认后，订单明细和订单主单能推进到部分入库或已完成。
- 直送委外订单公司确认后，订单明细和订单主单能推进到部分入库或已完成。
- 入库和直送确认都会继续同步采购申请明细跟踪数量，保证入口到完工主链闭合。
- 本清单第 3 节中当前环境可执行的验证命令通过。

## 5. 暂不进入范围

- 异常旁路中心、追加采购、补传资料和设计变更回流属于阶段四。
- AI、多级审批中心和外部协同增强不属于阶段三闭环必需能力。
- 旧数据兼容不在本轮验收范围内。
