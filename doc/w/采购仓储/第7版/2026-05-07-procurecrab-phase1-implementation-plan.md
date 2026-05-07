# ProcureCrab 迁移第一阶段开发实施计划

**日期**：2026-05-07

## 1. 背景

结合前面几份迁移文档，`procurecrab` 迁入 `management-system` 的第一阶段，不是立刻开发跟单、异常、转单这些增强能力，而是先把主系统采购域的基础口径收稳。

同时，这一轮改造顺序必须沿 `procurecrab` 主流程顺着推进：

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

第一阶段虽然主要做“状态口径和基线收口”，但本质上是在给这条顺序化改造路径铺底。

第一阶段的核心问题主要有 3 个：

1. 当前采购主链中同时存在整数状态和字符串状态，且状态解释分散在多个 service 内
2. 部分采购相关 schema 仍在 service 运行时通过 `ALTER TABLE` 动态补字段
3. 采购申请、拆单分组、发货、到货、入库的“阶段边界”已有雏形，但对团队和代码都还没有完全收口

如果这一步不先做，后面无论继续接设计上传增强、分组增强，还是跟单异常增强，都会继续叠在不稳定基线上。

## 2. 第一阶段目标

第一阶段目标明确为：

```text
统一采购域状态口径
-> 收敛运行时 schema patch
-> 固化主链阶段基线
```

换句话说，本阶段要完成的不是“多做几个页面”，而是：

- 让采购域后续开发有统一字典和统一阶段划分
- 让数据库字段来源从“服务启动自修补”回到“显式 SQL 迁移”
- 让申请、分组、订单、发货、到货、入库这些对象在主链上的位置变清晰

也就是说，本阶段不是脱离业务流程的整理工作，而是为了保证后续能按 `procurecrab` 主流程顺着改，而不是来回横跳。

## 3. 本阶段范围

## 3.1 本阶段要做

- 统一采购域核心状态字典与标签映射
- 明确主链阶段口径并在读侧服务中使用
- 把采购相关运行时 `ALTER TABLE` 收敛到 SQL 脚本
- 校对采购主链现有表字段与文档口径的一致性
- 增加一组基线测试，锁定第一阶段结果

## 3.2 本阶段不做

- 不新增跟单任务模块
- 不新增执行异常模块
- 不做拒单转单业务流
- 不重写设计上传页面
- 不推进 AI、语音、图纸类增强

这些属于后续阶段。

## 4. 现状问题清单

## 4.1 状态字典分散

当前代码中，采购域状态解释分散在多个位置：

- `purchase_request.status` 使用整数
- `purchase_order.status` 和 `supplier_confirm_status` 也是整数
- `purchase_request_split_group.group_status` 使用字符串
- `purchase_supplier_delivery.status` 和 `arrival_status` 使用字符串
- `material_inbound.status` 使用整数

这意味着：

- 同一条采购主链跨表时，读起来口径不一致
- 页面标签和后端判断容易各写一套
- 后续接入 `procurecrab` 的状态机时，会继续加剧混乱

## 4.2 运行时 schema patch 仍存在

当前最典型的采购域运行时补字段包括：

- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)

这类实现短期方便，但会带来几个问题：

1. 环境差异难追踪
2. SQL 变更边界不清晰
3. 测试环境和正式环境容易各自演化

## 4.3 读侧阶段口径还不够统一

当前这些对象已经存在主链关系，但读侧解释还不完全统一：

- `purchase_request`
- `purchase_request_split_group`
- `purchase_order`
- `purchase_supplier_delivery`
- `purchase_supplier_arrival_confirm`
- `material_inbound`

第一阶段需要把它们至少收口成统一阶段视图：

```text
采购申请
-> 拆单分组
-> 采购决策
-> 采购订单
-> 供应商发货
-> 到货确认
-> 入库
```

## 5. 实施原则

## 5.1 先统一解释，不急着重构所有业务

第一阶段以“统一口径”为核心，不追求一次性把采购域全部重写。

优先级应是：

1. 统一状态解释
2. 统一 schema 来源
3. 统一主链读法

## 5.2 尽量复用现有对象

本阶段不引入第二套采购模型，继续围绕现有表收口：

- `purchase_request`
- `purchase_request_detail`
- `purchase_request_split_group`
- `purchase_order`
- `purchase_order_detail`
- `purchase_supplier_delivery`
- `purchase_supplier_arrival_confirm`
- `material_inbound`

## 5.3 先从后端基线做起

本阶段以前端改造为次要，后端状态、SQL、服务口径统一为主要工作。

这样做的目的，是保证后续第二阶段从“设计上传 -> 识别校验 -> 导入采购需求”继续往后推进时，不会因为底层口径不统一而反复返工。

## 6. 推荐实施方案

## 6.1 任务一：建立采购状态注册表

### 目标

把采购域当前散落的状态字符串、状态整数和标签映射收敛到一个共享模块中。

### 建议新增文件

- `ruoyi-fastapi-backend/module_admin/service/purchase_status_registry.py`

### 建议内容

该模块统一维护这些状态：

- `purchase_request.status`
- `purchase_request_split_group.group_status`
- `purchase_order.status`
- `purchase_order.supplier_confirm_status`
- `purchase_supplier_delivery.status`
- `purchase_supplier_delivery.arrival_status`
- `material_inbound.status`

建议至少输出两类能力：

1. 状态常量
2. 状态标签映射

### 第一批接入文件

- [purchase_request_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py)
- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)
- [purchase_workbench_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py)
- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)

### 实施结果

完成后，采购读侧服务不再各自写一套状态标签，而是统一从注册表取值。

## 6.2 任务二：把运行时补字段迁回 SQL 脚本

### 目标

将当前采购域运行时 `ALTER TABLE` 逻辑整理成正式 SQL 文件，运行时仅保留必要的兼容检查，不再作为主路径依赖。

### 建议新增文件

- `ruoyi-fastapi-backend/sql/2026-05-07_procurecrab_phase1_purchase_baseline.sql`

### 首批收敛内容

#### A. 设计上传相关字段

从 [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py) 收敛：

- `purchase_request.source_system`
- `purchase_request.source_type`
- `purchase_request.change_reason_type`
- `purchase_request.change_reason_sub_type`
- `purchase_request.change_reason_text`
- `purchase_request.urgency_level`
- `purchase_request.source_file_name`

#### B. 供应商发货与到货相关字段

从 [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py) 和 [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py) 收敛：

- `purchase_supplier_delivery.return_qty`
- `purchase_supplier_delivery_detail.return_qty`
- `purchase_supplier_delivery_exception` 表及其索引
- `purchase_supplier_arrival_confirm` 相关字段的显式建表与索引

### 运行时策略建议

第一阶段完成后，相关 service 的 schema 逻辑应改成：

- 优先依赖 SQL 已执行
- 运行时仅做轻量校验或兼容兜底
- 不再把 `ALTER TABLE` 作为默认主路径

## 6.3 任务三：统一采购主链读侧阶段口径

### 目标

将采购申请、分组、订单、发货、到货、入库的阶段解释收敛成同一条主链。

### 重点调整服务

- [purchase_request_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py)
- [purchase_workbench_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py)
- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)

### 收口要求

#### 采购申请

- `0` 待审批
- `1` 已审批/进入采购主链
- `4` 已取消

#### 拆单分组

- `pending_supplier_confirm`
- `pending_delivery_confirm`
- `pending_pricing_confirm`
- `decision_confirmed`
- `ordered`

#### 采购订单

- `0` 待确认
- `1` 已确认
- `2` 部分入库
- `3` 已完成
- `4` 已取消

#### 供应商接单

- `0` 待接单
- `1` 已接单
- `2` 已拒绝

#### 发货与到货

- 发货：`shipping/partial_received/received/cancelled`
- 到货：`pending_arrival_confirm/partial_arrival_confirmed/arrival_confirmed/cancelled`

#### 入库

- `0` 待入库
- `1` 已入库
- `2` 已取消

### 阶段结果

完成后，工作台、申请页、到货页对同一条采购链的读法一致，不再出现“每个页面都像一条单独流程”的情况。

## 6.4 任务四：补一组基线测试

### 目标

让第一阶段的成果有自动化保护，避免后面新阶段把状态和 schema 口径再次打散。

### 建议新增测试

- `ruoyi-fastapi-backend/tests/test_purchase_phase1_status_registry.py`
- `ruoyi-fastapi-backend/tests/test_purchase_phase1_schema_baseline.py`

### 建议覆盖点

#### 状态注册测试

- 采购申请状态标签是否稳定
- 分组状态标签是否稳定
- 发货/到货状态标签是否稳定
- 入库状态标签是否稳定

#### schema 基线测试

- 设计上传依赖字段已存在时，导入服务不再依赖运行时补字段
- 发货/到货相关表结构在脚本执行后能直接使用

#### 读侧一致性测试

- 工作台阶段标签与到货页阶段标签对同一状态解释一致

## 6.5 任务五：形成第一阶段交付清单

### 必交付内容

- 一份采购域状态字典文档
- 一份采购域基线 SQL
- 一份状态注册模块
- 一组后端基线测试
- 一轮联调记录

### 可选交付内容

- 管理后台状态字典展示页
- 采购域阶段说明图

## 7. 文件落点建议

## 7.1 建议新增

- `ruoyi-fastapi-backend/module_admin/service/purchase_status_registry.py`
- `ruoyi-fastapi-backend/sql/2026-05-07_procurecrab_phase1_purchase_baseline.sql`
- `ruoyi-fastapi-backend/tests/test_purchase_phase1_status_registry.py`
- `ruoyi-fastapi-backend/tests/test_purchase_phase1_schema_baseline.py`

## 7.2 建议修改

- `ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`

## 8. 开发顺序建议

建议按下面顺序推进：

1. 先完成状态字典和状态注册模块
2. 再输出 SQL 基线脚本
3. 再修改读侧 service
4. 再清理运行时 schema patch
5. 最后补测试与联调

这样做的好处是：

- 先统一解释，再统一代码
- 先有脚本，再删运行时补丁
- 测试可以直接验证前面 4 步的结果

## 9. 验收标准

第一阶段完成后，应至少满足：

1. 采购主链的状态字典有单一来源。
2. 采购相关运行时 `ALTER TABLE` 不再是默认主路径。
3. 采购申请、分组、订单、发货、到货、入库在读侧的阶段解释一致。
4. 设计上传导入、发货、到货确认在已执行 SQL 的环境中可直接运行。
5. 后续第二阶段和第三阶段可以在该基线上继续开发，而不需要反复回头统一口径。

## 10. 工期建议

如果按一个小阶段推进，建议预估：

- 状态字典与方案确认：0.5 天
- SQL 基线整理：0.5 到 1 天
- service 收口：1 到 1.5 天
- 测试与联调：0.5 到 1 天

整体建议工期：

```text
2.5 - 4 个工作日
```

## 11. 结论

第一阶段的真正目标不是“先写几个功能”，而是：

**把 `management-system` 采购域整理成一个可以承接 `procurecrab` 后续迁移的稳定底座。**

只要这一阶段做实，后面的设计上传增强、分组增强、供应商协同增强、跟单异常增强，都会明显顺很多。
