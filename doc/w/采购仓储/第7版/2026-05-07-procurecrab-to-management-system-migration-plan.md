# ProcureCrab 迁移到 management-system 方案

**日期**：2026-05-07

> 口径说明：本文是 ProcureCrab 迁移背景方案，用于说明业务能力来源和迁移方向。第7版后续开发、验收和状态推进，以 `2026-05-08-procurecrab-unified-procurement-process-design.md` 的 9 节点统一主流程，以及 `2026-05-11-procurecrab-split-group-database-migration-design.md` 的拆单分组口径为准。本文中的 ProcureCrab 原始链路仅作为迁移参考，不再作为最终状态机。

## 1. 文档目标

本文用于明确 `total/procurecrab` 迁移到 `management-system` 的总体方案。

本方案的重点不是把 `procurecrab` 作为独立系统整包搬入，而是：

- 明确以 `procurecrab` 作为采购业务逻辑基线和验收基线
- 复用 `management-system` 已有采购、到货、入库、设计变更基础
- 在现有主系统内补齐采购执行层、供应商协同层、跟单异常层
- 为后续分阶段开发、联调、验收提供统一口径

## 2. 结论先行

`procurecrab` 最有价值的部分不是它的单体代码结构，也不是它的 AI 入口，而是它已经跑通的这条业务能力链：

`设计上传清单 -> 识别校验 -> 导入采购需求 -> 拆单分组 -> 供应商候选/决策 -> 下单 -> 供应商接单/拒单 -> 发货 -> 到货 -> 跟单与异常 -> 入库/完工`

第7版落地时，上述链路应收敛到统一主流程的 9 个节点中，不再按 ProcureCrab 原始链路直接作为状态机。

因此本次迁移建议采用：

**业务逻辑迁移 + 主系统内重建**

这里的准确含义是：

- 业务规则和执行行为以 `procurecrab` 为重要参考，最终状态机以第7版统一主流程为准
- 数据模型、菜单、权限、前后端实现方式以 `management-system` 为承接平台
- 当两边业务口径冲突时，以 `procurecrab` 的成熟业务逻辑优先
- 改造顺序也应沿 `procurecrab` 主流程顺着推进，不建议脱离流程横切改造

不建议采用：

**代码整包照搬 + 双系统拼接**

原因如下：

- `management-system` 已经具备采购申请、采购订单、供应商发货、到货确认、入库等基础能力
- `procurecrab` 的价值主要集中在设计上传、拆单分组、供应商协同、跟单异常这些执行态逻辑
- 如果直接搬运 `procurecrab` 的单体结构、静态页面、工具层和 Agent 编排层，会在主系统里形成第二套采购内核
- 后续维护会变成两个采购体系并存，而不是一个采购体系增强

## 3. 当前两个系统的角色定位

## 3.1 ProcureCrab 的定位

从现有分析文档看，`procurecrab` 更接近一个采购执行系统，强项在于：

- 以设计上传清单作为采购入口
- 把采购执行单元下沉到“订单 + 分组 + 供应商”
- 强化供应商协同
- 强化自动跟单、异常、拒单转单、部分到货处理
- 支持变更、追加、审批回流采购链

它的短板主要在于：

- 单体结构较重
- 路由和工具层职责过大
- 数据迁移和 schema 管理工程化不足
- AI 和业务执行耦合偏深

## 3.2 management-system 的定位

当前 `management-system` 已经有一条主系统采购链，但仍更偏“单据流转”，还不够“执行闭环”。

现有基础主要包括：

- 采购申请 `purchase_request`
- 采购申请明细 `purchase_request_detail`
- 采购拆单分组 `purchase_request_split_group`
- 供应商候选规则与候选列表
- 采购决策
- 采购订单
- 供应商发货
- 到货确认
- 入库
- 设计上传起步能力
- 设计变更基础对象

对应代码基础可参考：

- [purchase_request_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py)
- [purchase_request_detail_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py)
- [purchase_request_split_group_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py)
- [purchase_request_supplier_candidate_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py)
- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)
- [design_upload_parse_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py)
- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)

## 3.3 当前短板

结合 `procurecrab` 的业务方式，当前主系统主要还缺这几层能力：

1. 缺少完整的采购执行状态机
2. 缺少按分组和供应商维度的持续跟单机制
3. 缺少拒单转单、超时催办、部分到货继续跟进机制
4. 设计变更与采购执行链的重新贯通还不完整
5. 已有模块之间口径尚未完全统一，存在“有能力但未形成一条主链”的问题

## 4. 本次迁移原则

本次迁移建议遵循以下原则。

### 4.0 业务能力以 ProcureCrab 为重要参考，最终流程以第7版为准

这是本次迁移的总原则。

具体含义如下：

- 采购主流程、状态节点和验收口径以第7版统一主流程为准
- 拆单分组、供应商候选、供应商协同、跟单异常、部分到货、变更回流，参考 `procurecrab` 的成熟业务行为
- `management-system` 当前已有能力如果和第7版统一口径不一致，应优先向第7版统一口径靠齐
- 主系统现有模块可以复用，但复用的前提是行为对齐第7版统一主流程

### 4.1 迁业务，不迁单体

迁移重点应是：

- 状态机
- 规则来源
- 业务边界
- 协同流程
- 执行闭环

不应直接迁移：

- `gateway/main.py` 这类单体入口
- 静态 HTML 页面直接挂载方式
- `tools/db_tools.py` 式的大工具层
- Agent 驱动核心写库方式

### 4.2 以主系统现有表和服务为底座

迁入后技术承载仍然优先落在 `management-system` 当前采购域之内，而不是引入第二套采购域表名。

也就是说：

- 采购主对象继续使用 `purchase_request`
- 采购明细继续使用 `purchase_request_detail`
- 执行分组继续收敛到 `purchase_request_split_group`
- 供应商候选继续收敛到现有候选表
- 发货、到货、入库继续落到现有发货和入库体系

### 4.3 先补主链，再补增强，再补 AI

顺序建议固定为：

1. 先打通主业务闭环
2. 再补执行态增强能力
3. 最后接入 AI、语音、图纸、自动审批建议等增强项

这里的“主链”建议严格按下面顺序推进：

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

## 5. 目标架构

迁移后建议把采购域稳定成 6 个子域。

## 5.1 设计上传子域

职责：

- 接收钢料/五金清单
- 识别模号
- 解析预览
- 校验导入数据
- 创建采购申请与采购申请明细
- 识别是否属于变更型导入

落点：

- `design_upload_*` 服务
- `purchase_request`
- `purchase_request_detail`

说明：

这一块已经有初步实现，应继续增强，不必重开新入口。

## 5.2 采购执行子域

职责：

- 将采购申请明细组织成执行分组
- 统一“分组就是执行单元”的业务口径
- 承载交期、区域、定价、状态推进

落点：

- `purchase_request_split_group`
- `purchase_request_split_group_detail`
- `purchase_workbench_service`
- `purchase_decision_service`

## 5.3 供应商选择子域

职责：

- 基于规则和品类生成候选供应商
- 支持排序、人工调整、确认
- 支持拒单后备选供应商接替

落点：

- `purchase_request_supplier_match_rule`
- `purchase_request_supplier_candidate`

建议增强：

- 由“明细候选”进一步收口为“分组决策”
- 增加拒单后的候选切换口径

## 5.4 供应商协同子域

职责：

- 供应商接单
- 供应商拒单
- 进度反馈
- 发货登记
- 发货异常上报

落点：

- `supplier_portal_controller`
- `purchase_supplier_delivery_service`
- `purchase_supplier_arrival_confirm`

说明：

该子域已有基础，重点是补齐与分组、跟单、异常的闭环关系。

## 5.5 跟单与异常子域

职责：

- 按分组生成跟单任务
- 定时催办
- 超时升级
- 拒单、延期、部分到货、缺货等异常落账
- 继续推进剩余数量

这一块是当前主系统最需要从 `procurecrab` 迁入的能力。

建议新增对象：

- `purchase_follow_up_task`
- `purchase_follow_up_record`
- `purchase_execution_exception`

## 5.6 设计变更桥接子域

职责：

- 设计变更、追加采购、替换采购重新进入采购执行链
- 审批结果回写采购域
- 对采购订单、工单、库存影响打标

现有基础：

- `design_change`
- `design_change_item`

需要增强：

- 将变更真正桥接回采购执行流程

## 6. 核心数据映射关系

建议按以下方式理解 `procurecrab` 与主系统的对象映射。

### 6.1 主单映射

- `pc_order_requisitions` -> `purchase_request`

映射重点：

- 模号
- 申请来源
- 申请类型
- 变更原因
- 来源文件
- 审批状态

### 6.2 明细映射

- `pc_gangliao_items`
- `pc_wujin_items`
- 映射到 `purchase_request_detail`

映射重点：

- 材料编码
- 材料名称
- 规格
- 数量
- 单位
- 材质
- 品牌
- 重量
- 模号
- 零件上下文

### 6.3 分组映射

- `group_uid/group_name` -> `purchase_request_split_group`

这是本次迁移最关键的一层。

迁移后必须统一认知：

**采购执行最小单元，不是采购申请，也不是采购订单，而是采购申请下的执行分组。**

### 6.4 候选供应商映射

- `pc_supplier_candidates` -> `purchase_request_supplier_candidate`

映射重点：

- 候选顺序
- 排序分数
- 候选来源
- 是否最终选中
- 是否可接替当前供应商

### 6.5 发货与到货映射

- `pc_shipment_records` -> `purchase_supplier_delivery`
- 收货记录 -> `purchase_supplier_arrival_confirm`
- 入库结果 -> `material_inbound`

### 6.6 跟单与异常映射

`procurecrab` 中这一层在主系统内尚未完全成型，建议新增承载表，而不是分散塞进已有订单或发货表。

## 7. 状态机统一建议

本次迁移前，建议先统一主系统采购域的状态口径，否则后面只会把流程继续做散。

## 7.1 采购申请状态建议

建议至少统一这些状态阶段：

- 待导入确认
- 已生成采购申请
- 待拆单
- 已拆单
- 待决策
- 已决策
- 已生成订单
- 执行中
- 部分到货
- 已到货
- 已入库
- 已完成
- 已取消

## 7.2 分组状态建议

建议 `purchase_request_split_group.group_status` 成为执行主状态：

- `pending_supplier_confirm`
- `pending_delivery_confirm`
- `pending_pricing_confirm`
- `decision_confirmed`
- `ordered`
- `accepted`
- `following_up`
- `partial_delivered`
- `delivered`
- `partial_arrived`
- `arrived`
- `completed`
- `rejected`
- `exception`

## 7.3 异常状态建议

建议异常至少覆盖：

- 无可用供应商
- 供应商拒单
- 供应商延期
- 发货差异
- 部分到货
- 到货异常
- 入库异常
- 变更影响重开

## 8. 分阶段迁移方案

## 8.1 第一阶段：打通主闭环

目标：

把 `procurecrab` 的主业务链在 `management-system` 中跑通，但先不接 AI。

范围：

- 设计上传正式进入采购申请
- 采购申请明细支持稳定拆单
- 候选供应商和分组决策可用
- 决策后生成采购订单
- 供应商接单/拒单/发货
- 到货确认
- 入库联动

阶段产出：

- 一条可演示、可联调、可验收的采购主链

## 8.2 第二阶段：补执行态增强能力

目标：

迁入 `procurecrab` 最核心的执行深度能力。

范围：

- 跟单任务
- 跟单记录
- 超时催办
- 拒单转单
- 部分到货继续推进
- 异常中心

阶段产出：

- 从“单据系统”提升为“执行系统”

## 8.3 第三阶段：补设计变更和追加采购链

目标：

把设计变更、补料、替换、差异导入重新接回采购主链。

范围：

- 变更提交
- 变更审批回流
- 追加采购
- 差异导入
- 影响标记回写采购和生产侧

阶段产出：

- 采购链与设计变更链贯通

## 8.4 第四阶段：补 AI 与扩展集成

目标：

让系统在主链稳定后再增加智能增强。

范围：

- AI 校验清单
- AI 辅助推荐供应商
- AI 审批建议
- AI FAQ
- 图纸/CAD/语音等扩展接入

说明：

AI 必须是增强层，不应作为采购核心业务的唯一入口。

## 9. 对现有代码改造的建议

## 9.1 建议直接复用和增强的模块

- `design_upload_*`
- `purchase_request_*`
- `purchase_workbench_*`
- `purchase_decision_*`
- `purchase_order_*`
- `purchase_supplier_delivery_*`
- `purchase_arrival_confirm_*`

## 9.2 建议新增的模块

- `purchase_follow_up_service.py`
- `purchase_follow_up_controller.py`
- `purchase_execution_exception_service.py`
- `purchase_execution_exception_controller.py`
- 对应 DO / VO / DAO / SQL

## 9.3 建议优先收口的薄弱点

1. 避免继续在 service 里动态补 schema
2. 统一采购状态字典
3. 统一“分组是执行单元”的口径
4. 统一到货、部分到货、入库之间的数量口径
5. 将候选供应商与分组决策逻辑真正打通

## 10. 主要风险

## 10.1 风险一：已有能力分散，口径不统一

当前主系统已有采购、设计上传、发货、到货、入库等能力，但如果没有统一状态机和阶段边界，后续新增能力会继续分散。

## 10.2 风险二：拆单分组只是“页面功能”，没有升级为“业务核心”

如果拆单分组仍然只是中间页面，而不是采购执行主对象，后续跟单、异常、发货、到货都会回退到总单口径。

## 10.3 风险三：拒单、部分到货、异常没有统一承载

这是 `procurecrab` 的强项，也是主系统最容易漏掉的闭环点。

## 10.4 风险四：过早接 AI

如果主链、状态机、数量口径还没稳定就先接 AI，只会把问题放大，不会让系统更稳定。

## 11. 验收标准建议

本次迁移建议按以下口径验收。

### 11.1 主链验收

- 设计上传可稳定生成采购申请和明细
- 采购申请可拆单分组
- 分组可完成供应商确认、交期确认、定价确认
- 决策后可生成采购订单
- 供应商可接单、拒单、发货
- 到货确认可驱动后续入库

### 11.2 执行态验收

- 同一采购申请的不同分组可分别推进
- 分组能记录自己的状态、供应商、交期、异常
- 部分到货不会错误结束采购流程
- 拒单后可进入转单或异常处理

### 11.3 变更验收

- 设计变更可重新进入采购链
- 追加、替换、差异导入有明确分支
- 审批结果能回写采购执行层

## 12. 最终建议

本次迁移的正确目标，不是把 `procurecrab` 搬成 `management-system` 里的第二个采购系统，而是：

**把 `procurecrab` 的成熟业务能力沉淀到 `management-system` 采购域，并统一收敛到第7版主流程和拆单分组口径。**

可以把这次工作理解成三步：

1. 用第7版统一主流程确定采购状态机和验收口径
2. 用 `management-system` 现有采购表和服务承接这套业务基线
3. 用 `procurecrab` 的成熟执行逻辑补齐执行层、协同层、异常层
4. 在主链稳定后，再接 AI、图纸、语音等增强能力

如果按这个方向推进，最终得到的不是“两个采购系统拼在一起”，而是“一个采购系统被真正做深”。
