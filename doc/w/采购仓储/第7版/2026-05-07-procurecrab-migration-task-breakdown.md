# ProcureCrab 迁移任务拆解清单

**日期**：2026-05-07

> 口径说明：本文是早期迁移任务拆解，用于表达从 ProcureCrab 迁入主系统的工作范围和分阶段思路。第7版后续开发、验收和状态推进，以 `2026-05-08-procurecrab-unified-procurement-process-design.md` 的 9 节点统一主流程，以及 `2026-05-11-procurecrab-split-group-database-migration-design.md` 的拆单分组口径为准。本文中的 ProcureCrab 原始流程顺序仅作为迁移背景，不再作为最终状态机。

## 1. 文档目标

本文把 `procurecrab` 迁移到 `management-system` 的工作进一步拆成可排期、可分工、可验收的任务清单。

本文不再讨论“是否迁”，而是直接回答：

- 先做什么
- 后做什么
- 每阶段改哪些模块
- 每阶段交付什么结果

本文默认两条总前提：

- `procurecrab` 是采购业务能力和执行行为的重要参考
- 改造顺序必须沿第7版统一主流程顺着推进，不建议脱离流程做孤立模块横切

## 2. 总体实施顺序

建议先锁定主流程，再按阶段推进。以下是 ProcureCrab 原始能力链路，用于迁移拆解参考；第7版最终状态机以 9 节点统一主流程为准：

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

建议按 5 个阶段推进：

1. 统一口径与基线清理
2. 设计上传与采购需求入口收口
3. 拆单分组与采购决策增强
4. 供应商协同、跟单与异常补齐
5. 设计变更回流与采购主链闭环

不建议跳阶段并行大规模开工。  
原因是采购域目前最大的问题不是“完全没模块”，而是“模块已有但口径未统一”。先统一，再补强，投入产出会更稳。

这里的“先统一，再补强”也应沿上面这条主流程理解，而不是绕开入口和前后依赖关系单独做局部优化。

## 3. 阶段一：统一口径与基线清理

### 3.1 目标

为迁移建立统一业务基线，避免后续在旧口径上继续堆功能。

### 3.2 任务清单

- 梳理采购申请、分组、订单、发货、到货、入库的状态字典
- 明确“分组是执行单元”的统一口径
- 补充当前采购链的流程图和状态迁移图
- 审查现有采购相关表字段是否重复、冲突或语义不清
- 清理 service 内零散 schema 补丁，改成 SQL 迁移脚本管理

### 3.3 重点涉及模块

- [purchase_request_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py)
- [purchase_request_detail_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py)
- [purchase_request_split_group_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py)
- [purchase_order_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_do.py)
- [purchase_supplier_delivery_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py)
- [purchase_supplier_arrival_confirm_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_arrival_confirm_do.py)

### 3.4 阶段交付物

- 状态字典统一文档
- 采购执行阶段说明文档
- 一组数据库修订 SQL

### 3.5 阶段验收标准

- 团队对采购主链阶段划分达成统一口径
- 分组、订单、发货、到货、入库的状态不再互相冲突

## 4. 阶段二：设计上传与采购需求入口收口

### 4.1 目标

把 `procurecrab` 的设计上传入口，正式变成主系统采购链的统一起点。

### 4.2 任务清单

- 增强设计上传的钢料/五金解析精度
- 增强模号识别、模号修正、错误提示
- 补充导入模式判断
- 明确新导入、追加导入、变更导入的分支
- 统一导入结果落到 `purchase_request` / `purchase_request_detail`
- 完善设计上传页面与菜单、权限、接口联动

### 4.3 重点涉及模块

- [design_upload_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py)
- [design_upload_parse_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py)
- [design_upload_validation_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py)
- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)
- [design_change_submit_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py)

### 4.4 阶段交付物

- 设计上传增强版页面
- 设计上传解析规则增强
- 采购申请生成口径统一

### 4.5 阶段验收标准

- 钢料、五金上传都能稳定进入采购申请
- 模号识别失败场景可人工修正
- 新增、追加、变更三类入口行为清晰

## 5. 阶段三：拆单分组与采购决策增强

### 5.1 目标

把主系统的拆单分组，从“中间能力”升级成采购执行主对象，并与主流程前后节点顺向打通。

### 5.2 任务清单

- 统一拆单输入口径，以 `purchase_request_detail` 为唯一源
- 补充钢料与五金的分组规则
- 继续沉淀 `procurecrab` 的规则匹配思想
- 让候选供应商从明细级走向分组级决策
- 打通交期、区域、定价、供应商确认到分组状态
- 分组确认后稳定生成采购订单

### 5.3 重点涉及模块

- [purchase_workbench_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py)
- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)
- [purchase_request_supplier_match_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py)
- [purchase_request_split_group_dao.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py)
- [purchase_request_supplier_candidate_dao.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py)
- [purchase_order_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py)

### 5.4 建议新增或补齐的内容

- 分组规则版本字段
- 候选供应商排序痕迹
- 人工改派痕迹
- 分组级决策结果快照

### 5.5 阶段交付物

- 拆单分组增强版
- 采购决策增强版
- 从分组稳定生成采购订单

### 5.6 阶段验收标准

- 同一采购申请可拆成多个独立执行分组
- 每组都能独立确认供应商、交期、价格
- 每组都能独立转采购订单

## 6. 阶段四：供应商协同、跟单与异常补齐

### 6.1 目标

把 `procurecrab` 最强的执行态能力按原业务口径迁进主系统，并严格接在“供应商接单/拒单 -> 发货 -> 到货”之后往下做。

### 6.2 任务清单

- 打通供应商接单、拒单和分组状态联动
- 补充拒单后的转单逻辑
- 新增跟单任务表
- 新增跟单记录表
- 新增执行异常表
- 增加定时催办机制
- 增加超时升级机制
- 增加部分到货继续跟单机制
- 增加发货差异、延期、无供应商等异常处理流转

### 6.3 建议新增模块

- `purchase_follow_up_service.py`
- `purchase_follow_up_controller.py`
- `purchase_execution_exception_service.py`
- `purchase_execution_exception_controller.py`
- 对应 `DO/DAO/VO/SQL`

### 6.4 重点复用模块

- [supplier_portal_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)

### 6.5 阶段交付物

- 供应商协同增强版
- 跟单任务模块
- 采购执行异常模块

### 6.6 阶段验收标准

- 供应商拒单后能进入备选切换或异常升级
- 已发货但未到齐的分组不会提前结束
- 超时、延期、部分到货、差异都能落账并继续推进

## 7. 阶段五：设计变更回流与采购主链闭环

### 7.1 目标

把设计变更、追加采购、差异导入、审批结果重新接回采购执行主链。

### 7.2 任务清单

- 明确设计变更触发采购的场景清单
- 区分追加采购、替换采购、差异导入
- 让审批中心结果回写采购申请与分组状态
- 让变更影响打标回写采购订单、工单、库存侧
- 处理已下单、已发货、已到货情况下的变更分支

### 7.3 重点涉及模块

- [design_change_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/design_change_controller.py)
- [design_change_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_change_service.py)
- [design_change_item_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_change_item_service.py)
- [design_change_submit_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py)

### 7.4 阶段交付物

- 设计变更回流采购执行方案落地
- 追加采购与差异导入的统一处理口径

### 7.5 阶段验收标准

- 设变不会停留在记录层，而是能重新进入采购执行层
- 已执行采购链中的设变影响有明确处理分支

## 8. 测试与联调任务

无论按哪个阶段推进，都建议同步补齐测试与联调清单。

### 8.1 后端自动化测试优先级

- 设计上传解析测试
- 设计上传导入测试
- 分组生成测试
- 供应商候选匹配测试
- 决策确认测试
- 拒单转单测试
- 发货到货数量推进测试
- 部分到货继续跟单测试
- 设变回流采购测试

### 8.2 人工联调优先级

- 设计部门上传
- 采购员拆单和决策
- 供应商接单和发货
- 仓储到货和入库
- 设计变更插入执行中流程

## 9. 分工建议

如果要并行推进，建议按子域分工，而不要按前后端硬切。

建议分工方式：

- A 组：设计上传与采购申请入口
- B 组：拆单分组与采购决策
- C 组：供应商协同、发货、到货
- D 组：跟单任务与异常中心
- E 组：设计变更回流与审批桥接

这样更符合采购域自身边界，也更接近后续维护分工。

## 10. 推荐先后次序

如果资源有限，建议按下面顺序开工：

1. 设计上传增强
2. 拆单分组与决策增强
3. 供应商拒单转单
4. 跟单任务与异常中心
5. 部分到货继续推进
6. 设计变更回流

原因是这条顺序最接近真实业务痛点，而且每一步都能直接抬升采购闭环质量。

## 11. 一句话结论

迁移工作真正的主线，不是“把 ProcureCrab 的所有代码搬进来”，而是：

**以第7版统一主流程作为最终状态机，把 `procurecrab` 的成熟业务能力按阶段迁入 `management-system`，最终形成一个统一采购执行域。**
