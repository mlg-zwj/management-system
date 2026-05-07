# ProcureCrab 迁移第五阶段开发实施计划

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

第四阶段完成后，主系统应该已经具备稳定的订单、接单、发货、到货链。  
第五阶段就要顺着进入最后一段主链：

```text
跟单与异常
-> 入库/完工
```

这一段决定系统是不是“能下单、能收货”的采购系统，还是“能持续推进、能异常闭环、能真正完工”的采购执行系统。

## 2. 第五阶段目标

第五阶段的目标明确为：

```text
把到货后的执行过程继续推进，
形成跟单、异常、入库、完工的完整闭环。
```

拆成更具体的目标，就是：

1. 让采购分组或订单具备持续跟单能力
2. 让延期、拒单后遗留、部分到货、差异等异常有统一承接
3. 让入库只消费已到货结果
4. 让完工建立在“分组/订单全部完成”的前提上
5. 让采购主链在 `management-system` 内完整闭环

## 3. 本阶段范围

## 3.1 本阶段要做

- 跟单任务闭环
- 跟单记录闭环
- 执行异常中心闭环
- 到货后入库闭环
- 完工判定闭环
- 跟单/异常/入库联调
- 第五阶段自动化测试

## 3.2 本阶段不做

- 不回头重写设计上传
- 不回头重写拆单分组
- 不回头重写供应商门户
- 不扩展 AI 聊天、语音、图纸等能力

也就是说，本阶段是把前四阶段产出的节点真正串成一个可持续推进的执行闭环。

## 4. 当前现状与主要缺口

## 4.1 已有基础

当前主系统已有以下基础对象和能力：

- 到货确认 `purchase_supplier_arrival_confirm`
- 发货异常 `purchase_supplier_delivery_exception`
- 入库单 `material_inbound`
- 入库明细 `material_inbound_detail`
- 入库分配与归属
- 模具物料齐套回写

对应代码可参考：

- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [material_inbound_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py)

## 4.2 当前最明显的问题

从现有实现看，第五阶段至少还有 6 个问题：

1. 缺少独立的跟单任务对象和跟单记录对象
2. 异常虽然在发货和到货节点有记录，但还没有统一“采购执行异常中心”
3. 部分到货、缺货、破损之后，如何持续推进剩余部分，还没有独立闭环
4. 入库能力已经较强，但与采购执行链上的“已到货未完工”状态关系还需要再明确
5. “采购完成”或“分组完工”缺少明确判定口径
6. 采购主链还没有一个统一的最终完成信号，供后续看板、统计、生产侧读取

## 5. 实施原则

## 5.1 跟单对象应下沉到执行单元

第五阶段的跟单，不建议只挂在采购申请头上，也不建议只挂在整张采购订单头上。

更合理的做法是：

- 以分组为主执行单元
- 以订单/发货/到货结果为推进依据

## 5.2 异常必须独立承接

拒单、延期、缺货、破损、部分到货等异常，不应继续散落在多个备注字段里，必须进入统一异常对象。

## 5.3 入库只消费“已到货可入库”结果

这一点必须保持清晰：

```text
发货 != 到货
到货 != 入库
入库 != 自动完工
```

## 6. 推荐实施方案

## 6.1 任务一：新增跟单任务与跟单记录

### 目标

把 `procurecrab` 里非常核心的“持续跟单”能力正式迁入主系统。

### 建议对象

- `purchase_follow_up_task`
- `purchase_follow_up_record`

### 建议职责

#### 跟单任务

- 标识某个分组/订单当前是否需要持续催办
- 维护下次跟单时间
- 维护当前跟单状态
- 维护超时状态

#### 跟单记录

- 记录采购员催办
- 记录供应商反馈
- 记录进度百分比
- 记录异常触发

### 结果要求

跟单能力不再依附于聊天或人工备注，而是成为正式业务对象。

## 6.2 任务二：建立采购执行异常中心

### 目标

把采购链中的执行异常统一收口，形成可查、可处理、可关闭的异常中心。

### 建议对象

- `purchase_execution_exception`

### 首批异常类型建议

- `no_supplier`
- `supplier_reject`
- `delivery_delay`
- `partial_arrival`
- `arrival_missing`
- `arrival_damaged`
- `inbound_mismatch`
- `change_reopen`

### 说明

这张表不是替代已有发货异常表，而是作为采购执行层的统一异常视图。

## 6.3 任务三：打通“部分到货 -> 持续推进”逻辑

### 目标

让系统在“部分到货、未到齐、异常到货”场景下，不会错误结束采购流程。

### 建议做法

- 到货确认只推进已确认到货部分
- 未到货部分继续保留待推进数量
- 缺失/破损数量进入异常中心
- 跟单任务继续保留，直到剩余部分关闭或补齐

### 关键约束

- 部分到货不能直接等于订单完成
- 部分到货不能直接等于分组完成

## 6.4 任务四：收口入库闭环

### 目标

让入库成为采购主链的标准后置动作，并与前面到货结果一致。

### 当前主系统基础

[material_inbound_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py) 已经具备：

- 采购入库
- 批次生成
- 钢料自动归属
- 五金/辅料待分配
- 物料齐套回写

### 本阶段建议增强

- 明确“只有已到货数量才能进入入库”
- 明确“部分到货对应部分入库”
- 让采购执行侧能读到入库推进状态
- 让入库结果参与完工判定

## 6.5 任务五：建立完工判定

### 目标

为采购执行链增加清晰的“什么时候算完成”判定标准。

### 建议判定层级

#### 分组完成

满足以下条件时可判定分组完成：

- 分组对应订单已完成到货/入库处理
- 没有仍然打开的关键异常
- 剩余待推进数量为 0

#### 采购申请完成

满足以下条件时可判定申请完成：

- 申请下所有分组都已完成
- 或所有分组都进入关闭状态（完成/取消/终止）

### 结果要求

完成信号要能被：

- 工作台
- 采购列表
- 看板
- 模具/项目统计

稳定读取。

## 6.6 任务六：统一读侧状态展示

### 目标

让跟单、异常、入库、完工这些最后阶段，在页面与接口中形成统一解释。

### 建议统一输出

- 跟单状态标签
- 异常状态标签
- 入库状态标签
- 完工状态标签

### 涉及页面建议

- 采购工作台
- 发货列表
- 到货确认页
- 入库列表
- 异常列表

## 6.7 任务七：补齐第五阶段测试

### 建议测试范围

- 跟单任务生成测试
- 跟单记录写入测试
- 异常中心建单测试
- 部分到货持续推进测试
- 已到货数量入库测试
- 分组完工判定测试
- 采购申请完工判定测试

### 建议测试文件

- 新增：`ruoyi-fastapi-backend/tests/test_purchase_follow_up_service.py`
- 新增：`ruoyi-fastapi-backend/tests/test_purchase_execution_exception_service.py`
- 复用：`ruoyi-fastapi-backend/tests/test_purchase_arrival_confirm_service.py`
- 复用：`ruoyi-fastapi-backend/tests/test_material_inbound_service.py`

## 7. 文件落点建议

## 7.1 建议新增

- `ruoyi-fastapi-backend/module_admin/service/purchase_follow_up_service.py`
- `ruoyi-fastapi-backend/module_admin/controller/purchase_follow_up_controller.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_execution_exception_service.py`
- `ruoyi-fastapi-backend/module_admin/controller/purchase_execution_exception_controller.py`
- 对应 `DO/VO/DAO/SQL`

## 7.2 重点修改

- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [material_inbound_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py)
- `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`

## 8. 开发顺序建议

建议按下面顺序推进：

1. 先新增跟单任务与跟单记录
2. 再新增采购执行异常中心
3. 再收口部分到货持续推进逻辑
4. 再收口入库闭环
5. 最后补完工判定和测试

这样推进的原因是：

- 没有跟单对象，就无法承接后续持续推进
- 没有异常中心，部分到货和延期仍会散落
- 没有入库闭环，完工判定无从谈起
- 没有完工标准，整条采购链无法真正闭环

## 9. 验收标准

第五阶段完成后，应满足：

1. 分组或订单在到货后可以进入正式跟单任务链。
2. 拒单后遗留、延期、缺货、破损、部分到货等异常有统一承接对象。
3. 部分到货不会错误结束采购流程。
4. 入库只消费已到货结果，并能回写采购执行状态。
5. 分组完成、采购申请完成有清晰判定标准。
6. 主系统内整条 ProcureCrab 采购主流程可以闭环运行。

## 10. 工期建议

如果第五阶段聚焦做“跟单与异常 -> 入库/完工”主链，建议预估：

- 跟单任务与记录：1 到 1.5 天
- 异常中心：1 到 1.5 天
- 部分到货持续推进：1 天
- 入库闭环与完工判定：1 到 1.5 天
- 测试与联调：1 天

整体建议工期：

```text
5 - 6.5 个工作日
```

## 11. 结论

第五阶段的任务，不是“补一个异常页面”，而是：

**把 `procurecrab` 主流程中的 `跟单与异常 -> 入库/完工` 两段，正式迁成 `management-system` 采购执行链的最终闭环。**

这样做完之后，你前面确认的这条主流程就在主系统里完整闭合：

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
