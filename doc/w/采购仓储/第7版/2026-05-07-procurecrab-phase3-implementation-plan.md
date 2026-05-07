# ProcureCrab 迁移第三阶段开发实施计划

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

第二阶段完成后，主系统应已经具备稳定的采购需求入口。  
第三阶段就应该顺着进入下一段主链：

```text
拆单分组
-> 供应商候选/决策
```

这一段是整个采购执行链真正从“需求记录”进入“执行单元”的关键转折点。  
如果这里不按 `procurecrab` 的业务逻辑做实，后续下单、接单、发货、到货都只能继续围绕申请单做弱执行，而无法进入真正的采购执行系统形态。

## 2. 第三阶段目标

第三阶段的目标明确为：

```text
把采购需求转换成可执行分组，
并在分组上完成供应商候选收敛和采购决策确认。
```

拆成更具体的目标，就是：

1. 让 `purchase_request_detail` 成为唯一拆单输入源
2. 让拆单分组成为采购执行主对象
3. 让候选供应商从“明细推荐”走向“分组决策”
4. 让供应商、交期、区域、价格在分组层确认
5. 为第四阶段“下单”提供已决策的分组输出

## 3. 本阶段范围

## 3.1 本阶段要做

- 待拆单列表与拆单工作区收口
- 自动分组规则收口
- 手工调组能力收口
- 分组结果正式落库
- 候选供应商匹配与排序增强
- 分组级采购决策能力完善
- 分组状态机统一
- 第三阶段后端测试与联调

## 3.2 本阶段不做

- 不生成正式采购订单
- 不进入供应商接单/拒单
- 不进入发货、到货、入库
- 不进入跟单任务与异常流转

换句话说，本阶段做完之后，系统应该稳定停在：

```text
拆单分组
-> 供应商候选/决策
```

然后把“下单”交给下一阶段。

## 4. 当前现状与主要缺口

## 4.1 已有基础

当前主系统已经有这几块基础：

- `purchase_request_split_group`
- `purchase_request_split_group_detail`
- `purchase_request_supplier_candidate`
- `purchase_request_supplier_match_rule`
- `purchase_workbench_service`
- `purchase_decision_service`
- `purchase_request_supplier_match_service`

对应代码可参考：

- [purchase_request_split_group_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py)
- [purchase_request_supplier_candidate_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py)
- [purchase_workbench_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py)
- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)
- [purchase_request_supplier_match_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py)

## 4.2 当前最明显的问题

从现有实现看，第三阶段至少还有 6 个问题：

1. 拆单逻辑还更偏“工作台能力”，没有真正升级成采购执行主对象
2. 分组规则虽有雏形，但还没有明确对齐 `procurecrab`
3. 候选供应商目前更偏明细级推荐，分组级决策闭环还不够强
4. 分组状态与决策状态虽然已有字段，但还没有完全形成稳定状态机
5. 供应商、交期、区域、价格虽然能保存，但“只要调组就必须重决策”的约束还需要强化
6. 本阶段的输出结果还没有被明确定义为“下单阶段唯一输入”

## 5. 实施原则

## 5.1 拆单对象必须是采购明细

第三阶段的输入必须统一成：

```text
purchase_request_detail
```

而不是：

- 采购申请头
- 临时页面状态
- 订单预览缓存

## 5.2 分组是执行单元

本阶段必须固定一条业务原则：

**采购申请表达需求，拆单分组表达执行。**

后续供应商决策、下单、接单、发货、到货都应该围绕分组推进，而不是再退回申请头。

## 5.3 候选供应商可以来源于明细，但决策必须挂在分组

也就是说：

- 明细负责推荐候选供应商
- 分组负责确定最终执行供应商

## 6. 推荐实施方案

## 6.1 任务一：收口待拆单工作区

### 目标

把“待拆单列表 + 右侧拆单工作区”正式定义成第三阶段主入口。

### 建议做法

- 列表一行代表一个待拆单处理单元
- 抽屉内处理当前申请下的全部待拆明细
- 自动分组结果直接在工作区内展示
- 用户可以在工作区完成自动分组、调组、确认分组

### 重点涉及模块

- `ruoyi-fastapi-frontend/src/views/purchase/workbench/*`
- [purchase_workbench_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py)

### 本阶段输出要求

- 工作区输出的不是订单，而是“确认后的分组结果”
- 分组结果必须可持久化到数据库

## 6.2 任务二：统一自动分组规则

### 目标

把第三阶段的自动分组逻辑向 `procurecrab` 靠齐，并固定成可解释规则。

### 当前主系统基础

当前工作台分组的核心键已经接近：

```text
supplier_id + mold_id + receive_mode
```

### 建议做法

- 保留现有基础分组键
- 补充与 `procurecrab` 一致的业务解释
- 对钢料和五金分别沉淀规则来源
- 明确哪些场景允许自动合并，哪些场景必须独立分组

### 最低要求

- 同一申请下的多条明细，分组结果必须可解释
- 分组结果变化后，后续决策状态必须失效重算

## 6.3 任务三：补齐手工调组能力

### 目标

让采购员在自动分组基础上做必要人工修正，但控制范围，不把第三阶段做成无限制编辑器。

### 建议首版范围

- 允许把明细移动到已有组
- 不允许自由新建任意组
- 不允许无限层级拆组
- 不允许直接在决策页临时改组

### 理由

这样最符合“先让流程顺起来”的原则，也和 `procurecrab` 的执行链更接近。

## 6.4 任务四：让分组结果正式落库

### 目标

第三阶段的分组结果不能只存在前端内存或一次性预览里，必须落成正式执行对象。

### 承接对象

- `purchase_request_split_group`
- `purchase_request_split_group_detail`

### 建议增强字段

- `group_no`
- `group_status`
- `request_id`
- `request_no`
- `supplier_id`
- `supplier_name`
- `mold_id`
- `mold_no`
- `receive_mode`
- `detail_count`
- `total_quantity`
- `total_amount`
- `delivery_region`
- `delivery_date`
- `pricing_mode`
- `suggested_price`
- `final_confirmed_price`
- `decision_confirmed_by`
- `decision_confirmed_at`
- `decision_version`

### 结果要求

分组一旦确认，就应成为后续采购决策和下单的唯一输入源。

## 6.5 任务五：增强候选供应商匹配逻辑

### 目标

把候选供应商从“有推荐结果”提升为“能支撑分组决策”。

### 当前主系统基础

[purchase_request_supplier_match_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py) 已有：

- 规则关键词命中
- 物料供应商关系
- 默认供应商关系
- 分数计算
- 排序结果

### 本阶段建议增强

- 让候选结果能被分组汇总查看
- 补充候选命中原因展示
- 补充规则版本展示
- 补充人工调整痕迹
- 为后续拒单转单预留顺位基础

## 6.6 任务六：完成分组级采购决策

### 目标

把供应商、区域、交期、价格的最终确认挂到分组上，而不是申请明细上。

### 重点涉及模块

- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)

### 本阶段决策内容

- 确认最终供应商
- 确认交付区域
- 确认交付日期
- 确认定价模式
- 确认最终价格
- 保存决策备注

### 关键约束

- 分组未完成决策，禁止进入下单
- 分组一旦调组、改量、改收货方式，必须回退待决策
- 已下单组不允许再次普通确认决策

## 6.7 任务七：统一分组状态机

### 目标

让拆单分组和采购决策在状态机上形成闭环。

### 建议状态

- `pending_supplier_confirm`
- `pending_delivery_confirm`
- `pending_pricing_confirm`
- `decision_confirmed`
- `ordered`
- `reconfirm_required`

### 说明

其中：

- `decision_confirmed` 是第三阶段最终目标状态
- `ordered` 由第四阶段下单后进入
- `reconfirm_required` 用于调组、改量、改收货方式后的回退场景

## 6.8 任务八：补齐第三阶段测试

### 建议测试范围

- 自动分组规则测试
- 手工调组测试
- 分组落库测试
- 候选供应商匹配排序测试
- 分组级决策确认测试
- 调组后决策失效测试

### 建议测试文件

- `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_request_split_group_dao.py`
- `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`

## 7. 文件落点建议

## 7.1 重点修改

- `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py`

## 7.2 前端重点修改

- `ruoyi-fastapi-frontend/src/views/purchase/workbench/*`
- `ruoyi-fastapi-frontend/src/views/purchase/decision/*`

## 8. 开发顺序建议

建议按下面顺序推进：

1. 先收口待拆单工作区
2. 再统一自动分组规则
3. 再补手工调组与正式落库
4. 再增强候选供应商匹配
5. 最后完成分组级采购决策与测试

这样推进的原因是：

- 没有稳定分组，就谈不上稳定决策
- 没有正式落库，决策结果无从承接
- 没有决策闭环，下一阶段下单只能重新走老路

## 9. 验收标准

第三阶段完成后，应满足：

1. 第二阶段导入的采购需求可以直接进入待拆单工作区。
2. 同一采购申请可拆成多个正式执行分组。
3. 分组结果可以人工修正并正式落库。
4. 候选供应商结果可支撑分组级决策，而不只是明细级推荐。
5. 每个分组都能独立确认供应商、区域、交期、价格。
6. 决策完成后的分组，可作为第四阶段下单的唯一输入。

## 10. 工期建议

如果第三阶段聚焦做“拆单分组 -> 候选/决策”主链，建议预估：

- 工作区收口与自动分组规则：1 到 1.5 天
- 手工调组与分组落库：1 到 1.5 天
- 候选供应商增强：1 天
- 分组级决策收口：1 到 1.5 天
- 测试与联调：1 天

整体建议工期：

```text
5 - 6.5 个工作日
```

## 11. 结论

第三阶段的任务，不是“把拆单和决策各做一个页面”，而是：

**把 `procurecrab` 主流程中的 `拆单分组 -> 供应商候选/决策` 两段，正式迁成 `management-system` 采购执行链的中枢。**

只要这一步做稳，第四阶段就可以顺着进入：

```text
下单
-> 供应商接单/拒单
```

整个改造路径也会继续保持和 `procurecrab` 一致的顺序化推进方式。
