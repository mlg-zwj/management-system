# ProcureCrab 到 management-system 映射明细

**日期**：2026-05-07

> 口径说明：本文是 ProcureCrab 到 `management-system` 的对象和能力映射说明，用于识别承接对象和迁移范围。第7版后续开发、验收和状态推进，以 `2026-05-08-procurecrab-unified-procurement-process-design.md` 的 9 节点统一主流程，以及 `2026-05-11-procurecrab-split-group-database-migration-design.md` 的拆单分组口径为准。本文中的 ProcureCrab 原始流程节点仅作为能力映射参考，不再作为最终状态机。

## 1. 文档目的

本文用于把 `procurecrab` 中已经验证过的采购业务对象、流程节点、规则来源和模块职责，映射到 `management-system` 的现有对象与目标对象上。

本文主要解决 4 个问题：

1. `procurecrab` 的表和模块迁到主系统后应该落到哪里
2. 哪些能力主系统已经有了
3. 哪些能力需要增强
4. 哪些能力需要新增对象承接

## 2. 总体映射原则

本文默认前提是：

- `procurecrab` 是采购业务能力和执行行为的重要参考
- 字段和模块映射不是谁先有表就听谁的，而是主系统如何承接 `procurecrab` 的业务语义
- 最终流程节点、拆单前置条件、五金缺价重跑和拒单转单规则，以第7版统一主流程和拆单分组方案为准

### 2.1 主系统内重建，不照搬表名

除非当前主系统明显缺失承载对象，否则不建议把 `procurecrab` 的原表名原样迁入。

建议优先映射到主系统已有采购对象：

- `purchase_request`
- `purchase_request_detail`
- `purchase_request_split_group`
- `purchase_request_supplier_candidate`
- `purchase_order`
- `purchase_order_detail`
- `purchase_supplier_delivery`
- `purchase_supplier_arrival_confirm`
- `material_inbound`

### 2.2 分组是执行单元

映射时必须保留 `procurecrab` 最关键的业务思想：

**采购执行最小单元不是主单，而是“采购需求 + 分组 + 供应商”。**

因此凡是涉及：

- 交期
- 跟单
- 发货
- 到货
- 异常
- 转单

都不应只挂在采购申请头或采购订单头上，而应尽可能下沉到分组层。

同时，映射和改造顺序也建议沿主流程顺着推进：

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

## 3. 数据对象映射

## 3.1 主单与明细映射

| ProcureCrab 对象 | 含义 | management-system 落点 | 迁移方式 |
| --- | --- | --- | --- |
| `pc_order_requisitions` | 采购主单 | `purchase_request` | 直接映射并扩展字段 |
| `pc_gangliao_items` | 钢料明细 | `purchase_request_detail` | 直接映射 |
| `pc_wujin_items` | 五金明细 | `purchase_request_detail` | 直接映射 |
| `pc_mold_projects` / `pc_mold_orders` | 模具上下文 | 现有 `mold` / `project` 相关对象 | 关联引用，不单独迁表 |

建议字段映射重点如下：

| ProcureCrab 字段 | 主系统字段建议 | 说明 |
| --- | --- | --- |
| `no` | `request_no` | 采购申请业务号 |
| `order_code` | `mold_no` / `title` | 模号作为主业务识别号 |
| `category` | `source_type` / `material_category` | 区分钢料、五金、辅材 |
| `status` | `status` | 需要统一状态字典 |
| `shipping_address/contact/phone` | 采购申请或后续订单收货信息字段 | 若主系统缺字段则补充 |
| `purchase_reason*` | `request_type` / `remark` / `change_reason_*` | 已有部分基础 |
| `approval_*` | 审批中心关联字段 | 走主系统审批口径 |
| `tech_requirements` | 明细扩展字段或 remark | 首版可先不完全结构化 |

## 3.2 分组映射

| ProcureCrab 对象 | 含义 | management-system 落点 | 状态 |
| --- | --- | --- | --- |
| `group_uid` / `group_name` | 执行分组标识 | `purchase_request_split_group.group_no` | 已有基础，需统一口径 |
| 分组与物料关系 | 分组下挂明细 | `purchase_request_split_group_detail` | 已有基础，需扩展快照字段 |

建议 `purchase_request_split_group` 进一步承接：

- 分组状态
- 交期
- 区域
- 定价模式
- 最终确认价
- 当前供应商
- 关联订单号
- 跟单状态
- 异常状态

## 3.3 供应商与候选映射

| ProcureCrab 对象 | 含义 | management-system 落点 | 说明 |
| --- | --- | --- | --- |
| `pc_suppliers` | 供应商主数据 | 现有供应商/伙伴主数据 | 不重复建主表 |
| `pc_users` 中供应商账号 | 供应商登录账号 | 现有用户 + partner 绑定 | 延续主系统权限口径 |
| `pc_supplier_candidates` | 候选供应商 | `purchase_request_supplier_candidate` | 已有对象，需增强转单逻辑 |
| `pc_keyword_rules` | 规则表 | `purchase_request_supplier_match_rule` | 已有承接表 |

当前主系统对应代码基础：

- [purchase_request_supplier_candidate_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py)
- [purchase_request_supplier_match_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py)

建议增强点：

- 从“明细级候选”收口到“分组级候选决策”
- 增加拒单后候选切换顺位
- 增加候选命中原因、规则版本、人工干预痕迹

## 3.4 采购决策映射

| ProcureCrab 能力 | management-system 落点 | 当前情况 |
| --- | --- | --- |
| 设交期 | `purchase_decision_service` + `purchase_request_split_group` | 已有基础 |
| 定价确认 | `purchase_decision_service` | 已有基础 |
| 供应商确认 | `purchase_decision_service` | 已有基础 |
| 按分组生成采购订单 | `purchase_order_service` | 已有基础 |

对应代码：

- [purchase_decision_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py)
- [purchase_order_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py)

这里的迁移重点不是新增模块，而是把 `procurecrab` 的规则和状态要求补齐到当前决策流。

## 3.5 供应商协同映射

| ProcureCrab 能力 | management-system 落点 | 当前情况 |
| --- | --- | --- |
| 供应商接单 | `supplier_portal_controller` | 已有 |
| 供应商拒单 | `supplier_portal_controller` + `purchase_supplier_delivery_service` | 已有基础，需补转单联动 |
| 供应商进度反馈 | `purchase_supplier_delivery_service` | 已有基础 |
| 供应商发货 | `purchase_supplier_delivery_service` | 已有 |
| 发货异常 | `purchase_supplier_delivery_exception` | 已有基础 |

对应代码：

- [supplier_portal_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py)
- [purchase_supplier_delivery_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py)

建议补强的不是“再建一个供应商门户”，而是把接单、拒单、发货和分组、跟单、异常真正打通。

## 3.6 到货与入库映射

| ProcureCrab 对象/能力 | management-system 落点 | 当前情况 |
| --- | --- | --- |
| 发货记录 | `purchase_supplier_delivery` | 已有 |
| 到货确认 | `purchase_supplier_arrival_confirm` | 已有 |
| 收货后入库 | `material_inbound` / `material_inbound_detail` | 已有 |
| 部分到货继续推进 | 现有到货确认逻辑 + 跟单模块 | 主链有基础，跟单口径需补 |

对应代码：

- [purchase_arrival_confirm_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py)
- [material_inbound_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py)

## 3.7 设计上传映射

| ProcureCrab 对象/能力 | management-system 落点 | 当前情况 |
| --- | --- | --- |
| `design-upload.html` | `design_upload` 页面和接口 | 已有第一版 |
| `/api/sheet/upload` | `design_upload_parse_service` | 已有 |
| `/api/sheet/confirm-import` | `design_upload_import_service` | 已有 |
| 变更型导入 | `design_change_submit_service` | 已有起步能力 |

对应代码：

- [design_upload_controller.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py)
- [design_upload_parse_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py)
- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)
- [design_change_submit_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py)

说明：

这一层已经不需要重新设计入口，重点在于继续增强识别、校验、导入模式判断和变更分支。

## 3.8 设计变更映射

| ProcureCrab 对象/能力 | management-system 落点 | 当前情况 |
| --- | --- | --- |
| `pc_change_records` | `design_change` | 已有基础对象 |
| `pc_change_items` | `design_change_item` | 已有基础对象 |
| 追加采购/差异导入 | `design_change_submit_service` + `purchase_request` | 有起步能力 |
| 审批回流采购执行 | 需补桥接服务 | 仍需增强 |

对应代码：

- [design_change_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/design_change_do.py)
- [design_change_item_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/design_change_item_do.py)

## 4. 规则来源映射

## 4.1 可直接承接的规则

| ProcureCrab 规则来源 | 主系统承接位置 | 说明 |
| --- | --- | --- |
| `pc_keyword_rules` | `purchase_request_supplier_match_rule` | 最重要的一张规则承接表 |
| 清单导入规则 | `design_upload_parse_service` | 先保留代码规则，后续再配置化 |
| 候选供应商排序 | `purchase_request_supplier_match_service` | 可逐步吸收现有规则 |
| 交期与决策规则 | `purchase_decision_service` | 统一放在决策层 |

## 4.2 建议新增的规则承接点

建议新增或补足以下规则承接能力：

- 分组级拒单转单规则
- 跟单催办间隔与超时规则
- 部分到货处理规则
- 变更重开采购规则
- 异常自动升级规则

## 5. 状态与流程映射

## 5.1 ProcureCrab 主链对应主系统节点

| ProcureCrab 节点 | 主系统节点 | 当前状态 |
| --- | --- | --- |
| 设计上传 | design upload | 已有第一版 |
| 导入采购主单/明细 | purchase request / detail | 已有 |
| 拆单分组 | split group | 已有基础 |
| 供应商候选 | supplier candidate | 已有基础 |
| 决策确认 | purchase decision | 已有 |
| 生成采购订单 | purchase order | 已有 |
| 供应商接单/拒单 | supplier portal | 已有基础 |
| 跟单 | follow up | 缺失 |
| 发货 | supplier delivery | 已有 |
| 到货确认 | arrival confirm | 已有 |
| 入库 | material inbound | 已有 |
| 异常管理 | execution exception | 缺失统一承接 |
| 变更回流 | design change bridge | 有基础，未贯通 |

## 5.2 当前最关键的缺口

从映射结果看，真正需要新增设计和开发资源的，不是上传、下单、发货、到货，而是下面两块：

1. 跟单任务与跟单记录
2. 执行异常统一中心

这两块正是 `procurecrab` 中最像“执行系统”的部分。

## 6. 建议新增对象清单

基于映射分析，建议新增以下对象作为主系统采购执行增强层。

### 6.1 跟单任务

建议对象：`purchase_follow_up_task`

建议字段：

- `task_no`
- `group_id`
- `group_no`
- `request_id`
- `request_no`
- `supplier_id`
- `supplier_name`
- `task_status`
- `next_follow_up_time`
- `last_follow_up_time`
- `timeout_flag`
- `timeout_level`
- `remark`

### 6.2 跟单记录

建议对象：`purchase_follow_up_record`

建议字段：

- `task_id`
- `group_id`
- `record_type`
- `progress_text`
- `feedback_by`
- `feedback_time`
- `exception_flag`
- `attachment_json`

### 6.3 执行异常

建议对象：`purchase_execution_exception`

建议字段：

- `exception_no`
- `group_id`
- `request_id`
- `order_id`
- `delivery_id`
- `exception_type`
- `exception_status`
- `source_type`
- `source_id`
- `description`
- `owner_id`
- `owner_name`
- `resolved_at`

## 7. 不建议迁入的内容

以下内容建议明确不迁，或者只迁思想不迁实现：

- `gateway/main.py` 单体启动结构
- `tools/db_tools.py` 大工具注册中心
- `agents/router.py` 作为采购主入口
- WebSocket 聊天式采购主交互
- 启动时动态执行 DDL 的模式
- 原静态页面直挂服务方式

## 8. 一句话结论

映射结果可以概括为：

**`management-system` 已经具备采购链骨架，`procurecrab` 迁移的重点应聚焦在“设计上传增强、分组执行增强、供应商协同增强、跟单异常增强、设计变更回流增强”这五块。**
