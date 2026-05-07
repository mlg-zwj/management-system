# ProcureCrab 迁移第四阶段开发实施计划

**日期**：2026-05-07

## 1. 背景

按照已经确认的顺序化迁移路径：

```text
设计上传清单
-> 识别校验
-> 导入采购需求
-> 拆单分组
-> 供应商候选/决策
-> 下单
-> 供应商接单/拒单
-> 发货
-> 到货
-> 跟单与异常
-> 入库/完工
```

第三阶段完成后，主系统应该已经产出“已决策分组”。  
第四阶段就要顺着进入下一段主链：

```text
下单
-> 供应商接单/拒单
-> 发货
-> 到货
```

这一段是把“已确认的采购执行单元”真正变成外部可协同、可流转、可收货的订单执行链的关键阶段。

## 2. 第四阶段目标

第四阶段的目标明确为：

```text
把已决策分组转成正式采购订单，
并让供应商接单/拒单、发货、到货形成闭环。
```

拆成更具体的目标，就是：

1. 让第三阶段的分组结果稳定生成采购订单
2. 让供应商能以独立门户处理接单/拒单
3. 让供应商发货能够正确落到发货单和发货明细
4. 让到货确认在发货之后独立成立
5. 为第五阶段“跟单与异常”提供清晰的发货/到货节点数据

## 3. 本阶段范围

## 3.1 本阶段要做

- 采购订单生成收口
- 供应商接单/拒单闭环
- 供应商发货闭环
- 到货确认闭环
- 发货与到货状态统一
- 发货/到货页面与接口联调
- 第四阶段自动化测试

## 3.2 本阶段不做

- 不做跟单任务与催办
- 不做执行异常中心
- 不做入库完工后的深层闭环优化
- 不做设计上传和拆单逻辑的返工

换句话说，本阶段做完之后，系统应该稳定停在：

```text
下单
-> 供应商接单/拒单
-> 发货
-> 到货
```

然后把后续“跟单与异常”交给第五阶段。

## 4. 当前现状与主要缺口

## 4.1 已有基础

当前主系统已经有这些基础能力：

- `purchase_order`
- `purchase_order_detail`
- `supplier_portal_controller`
- `purchase_supplier_delivery`
- `purchase_supplier_delivery_detail`
- `purchase_supplier_delivery_exception`
- `purchase_supplier_arrival_confirm`
- `purchase_supplier_arrival_confirm_detail`

对应代码参考：

- [purchase_order_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py)
- [supplier_portal_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)

## 4.2 当前最明显的问题

从现有实现看，第四阶段至少还有 6 个问题：

1. 采购订单虽然已有，但它与第三阶段“已决策分组”的输入输出边界还要再明确
2. 供应商接单/拒单逻辑已经存在，但还需要更清楚地承接分组级决策结果
3. 发货与到货虽已分开，但“供应商发货 -> 本公司到货确认 -> 后续入库”的顺序化收口还要再强调
4. 部分到货、缺失、破损等异常需要被明确记录在到货节点，而不是继续散到别的表里
5. 供应商门户和内部采购员视角的状态解释还需要进一步统一
6. 第四阶段输出还没有被明确写死为第五阶段“跟单与异常”的前置输入

## 5. 实施原则

## 5.1 下单必须基于已决策分组

第四阶段的所有下单行为，输入必须来自第三阶段已完成决策的分组。

也就是说：

- 不允许从采购申请头绕过分组直接下单
- 不允许从临时页面状态绕过决策直接下单
- 不允许用未确认供应商的分组生成正式订单

## 5.2 供应商接单/拒单必须回到订单状态

供应商接单/拒单不是一个孤立按钮，而是对采购订单的状态推进。

## 5.3 发货与到货必须顺着来

顺序必须固定为：

```text
供应商接单/拒单
-> 供应商发货
-> 本公司到货确认
```

不能把到货确认和发货混成一层，也不能把入库提前混进来。

## 6. 推荐实施方案

## 6.1 任务一：收口采购订单生成

### 目标

把第三阶段的“已决策分组”正式转成采购订单，并把订单作为后续供应商协同的基础对象。

### 建议做法

- 采购订单只承接已完成决策的分组
- 订单头记录供应商、模具、收货方式、来源申请单
- 订单明细记录来自组内明细的具体采购执行行
- 订单生成后，分组状态进入 `ordered`

### 重点涉及模块

- [purchase_order_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py)
- [purchase_order_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_do.py)
- [purchase_order_detail_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_detail_do.py)

### 验收要求

- 分组已决策后才能生成订单
- 订单生成后能回写分组状态
- 订单明细能正确继承分组结果

## 6.2 任务二：收口供应商接单/拒单

### 目标

让供应商门户以订单为单位接单/拒单，形成正式的供应商协同节点。

### 现有基础

当前 `supplier_portal_controller` 已经提供了：

- 采购订单列表
- 采购订单详情
- 接单
- 拒单
- 进度反馈

### 本阶段建议增强

- 接单后订单状态与供应商确认状态统一推进
- 拒单后订单与分组状态要回退或升级为可重新分配状态
- 接单/拒单结果必须可回写给采购员侧列表

### 关键约束

- 供应商拒单后不能静默结束
- 供应商拒单后必须进入下一步处理路径
- 这一步要为第五阶段“跟单与异常”留下明确入口

## 6.3 任务三：收口供应商发货

### 目标

让供应商从“接单后的执行人”变成“发货动作的发起方”，并把发货记录正式落入内部发货单体系。

### 现有基础

[purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py) 已经具备：

- 发货单创建
- 发货明细创建
- 发货状态维护
- 退回数量
- 发货异常记录

### 本阶段建议增强

- 发货必须严格关联已接单订单
- 发货数量必须受订单剩余数量约束
- 发货记录必须可反向追踪到采购订单明细
- 发货状态与到货状态保持分离

### 关键约束

- 发货不等于到货
- 供应商发了什么、发了多少、何时发出，都应在发货单里明确记录

## 6.4 任务四：收口到货确认

### 目标

把供应商发货后的本公司物流确认独立成标准节点。

### 现有基础

[purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py) 已经支持：

- 发货单待到货确认列表
- 到货确认抽屉
- 部分到货确认
- 缺失/破损异常记录
- 到货确认后回写发货单和明细

### 本阶段建议增强

- 统一到货状态、异常状态、待入库状态的解释
- 让到货确认直接成为入库前的唯一入口
- 将缺失、破损等异常统一记录在到货节点

### 关键约束

- 到货确认不等于入库
- 到货确认必须先于入库
- 到货异常必须在此节点暴露

## 6.5 任务五：统一订单、发货、到货状态机

### 目标

让第四阶段的三个节点形成稳定状态链。

### 建议状态

#### 采购订单

- `待确认`
- `已确认`
- `部分入库`
- `已完成`
- `已取消`

#### 发货单

- `shipping`
- `partial_received`
- `received`
- `cancelled`

#### 到货确认

- `pending_arrival_confirm`
- `partial_arrival_confirmed`
- `arrival_confirmed`
- `cancelled`

### 结果要求

这三套状态必须在读侧解释上互相能对得上，不允许一个页面显示“已完成”，另一个页面却还显示“待确认”。

## 6.6 任务六：补齐第四阶段测试

### 建议测试范围

- 分组决策后生成订单测试
- 供应商接单测试
- 供应商拒单测试
- 发货单创建测试
- 到货确认测试
- 部分到货和异常测试
- 状态回写测试

### 建议测试文件

- `ruoyi-fastapi-backend/tests/test_purchase_order_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_arrival_confirm_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_controller.py`

## 7. 文件落点建议

## 7.1 重点修改

- [purchase_order_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py)
- [supplier_portal_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)
- [purchase_supplier_delivery_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py)
- [purchase_supplier_arrival_confirm_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_arrival_confirm_do.py)

## 7.2 前端重点修改

- `ruoyi-fastapi-frontend/src/views/purchase/order/*`
- `ruoyi-fastapi-frontend/src/views/supplier/*`
- `ruoyi-fastapi-frontend/src/views/purchase/arrival-confirm/*`

## 8. 开发顺序建议

建议按下面顺序推进：

1. 先收口订单生成
2. 再收口供应商接单/拒单
3. 再收口发货
4. 再收口到货确认
5. 最后统一状态机和测试

这样推进的原因是：

- 没有订单，就没有接单/拒单入口
- 没有接单/拒单，就没有稳定发货链路
- 没有发货，就没有到货确认对象
- 没有到货确认，第四阶段就无法把闭环交给第五阶段

## 9. 验收标准

第四阶段完成后，应满足：

1. 只有已决策分组才能生成采购订单。
2. 供应商可对采购订单执行接单/拒单。
3. 发货单必须关联到真实采购订单并可追溯到明细。
4. 到货确认在发货之后独立存在，并可记录缺失、破损等异常。
5. 订单、发货、到货三层状态可以互相对齐。
6. 第五阶段可以直接从到货结果接着做跟单与异常，不需要返工补节点。

## 10. 工期建议

如果第四阶段聚焦做“下单 -> 接单/拒单 -> 发货 -> 到货”主链，建议预估：

- 订单生成收口：1 到 1.5 天
- 接单/拒单收口：1 天
- 发货收口：1 到 1.5 天
- 到货确认收口：1 到 1.5 天
- 测试与联调：1 天

整体建议工期：

```text
5 - 6 个工作日
```

## 11. 结论

第四阶段的任务，不是“再做几个供应商页面”，而是：

**把 `procurecrab` 主流程中的 `下单 -> 供应商接单/拒单 -> 发货 -> 到货` 四段，正式迁成 `management-system` 可执行、可追踪、可收口的采购协同链。**

只要这一步做稳，下一阶段就可以顺着进入：

```text
跟单与异常
```

这样整条主流程就会继续保持和 `procurecrab` 一致的顺序化推进方式。
