# 模块分工与 Ownership

日期：2026-06-18

## 1. 分工表

| 小组 | 负责范围 | 主要目录 | 不负责 |
| --- | --- | --- | --- |
| 平台底座组 | 统一任务、workflow、权限上下文、role queue、role attention、session card registry、session timeline renderer registry、sidebar visibility registry、conversation interaction registry、conversation input route registry、任务卡注册协议 | `agent/backend/app/platform/`、`agent/frontend/src/platform/`、`agent/frontend/src/modules/taskCards/`、`agent/frontend/src/modules/roleAttention/`、`agent/frontend/src/modules/sessionCards/`、`agent/frontend/src/modules/sessionTimelineRenderers/`、`agent/frontend/src/modules/sidebarVisibility/`、`agent/frontend/src/modules/conversationInteractions/`、`agent/frontend/src/modules/conversationInputRoutes/` | 具体采购、仓库、审批业务 UI。 |
| 采购核心组 | 采购/设计当前同一维护边界，负责采购订单主流程、设计导入协同、trace 投影、拆单、报价、下单、跟单、采购异常兼容 | `agent/backend/app/modules/procurement/`、`agent/backend/app/services/procurement_orders.py`、`agent/backend/app/services/buyer_procurement_tasks.py`、旧采购工作台兼容层 | 大规模前端平台重构、质量/委外任务卡。 |
| 供应商模块组 | 报价、接单、拒单、发货、异常反馈任务卡 | `agent/frontend/src/modules/supplier/`，后续 `agent/backend/app/modules/supplier/` | 修改采购主状态机。 |
| 仓库模块组 | 库存查询、备货、到货、入库确认、缺料提醒 | `agent/frontend/src/modules/warehouse/`，后续 `agent/backend/app/modules/warehouse/` | 修改供应商生命周期状态。 |
| 审批模块组 | 采购审批、异常审批、转交、驳回、超时提醒 | `agent/frontend/src/modules/approval/`，后续 `agent/backend/app/modules/approval/` | 直接改 ERP 权威审批表。 |
| 质量模块组 | 质检、验收、质量异常、责任方反馈任务卡 | `agent/frontend/src/modules/quality/`，后续 `agent/backend/app/modules/quality/` | 修改采购或仓库权威状态。 |
| 委外模块组 | 委外跟进、加工方协同、委外异常任务卡 | `agent/frontend/src/modules/outsource/`，后续 `agent/backend/app/modules/outsource/` | 修改采购主状态机或供应商报价状态。 |
| 前端平台组 | TaskCenter、通用 task card 模板、工作台 shell、空态/错误态 | `agent/frontend/src/components/TaskCenter.tsx`、`agent/frontend/src/platform/` | 写具体业务文案和业务表单。 |
| ERP 集成组 | ERP handoff、ERP 当前用户、ERP 回调、清理脚本、启动联调 | `ruoyi-fastapi-backend/`、`scripts/`、`docs/部署启动/` | Agent 内部 task card 视觉。 |
| 测试验收组 | 主流程回归、权限回归、人工验收手册 | `agent/tests/`、`ruoyi-fastapi-backend/tests/`、`docs/测试验收/` | 私自改业务实现绕过测试。 |

## 2. 采购核心受控区

采购是当前最复杂主流程，不做多人分散重构。默认只有采购核心组能修改：

```text
agent/backend/app/services/procurement_orders.py
agent/backend/app/services/buyer_procurement_tasks.py
agent/backend/app/modules/procurement/
agent/frontend/src/modules/procurement/
agent/frontend/src/components/SessionConversation.tsx 中采购主链路兼容逻辑
```

其他小组如需采购数据，只能通过：

- 统一任务 API。
- workflow API。
- 采购核心组提供的 adapter。
- ERP 权威 API。

## 3. 平台底座职责

平台底座只负责通用能力：

- 身份和角色上下文。
- 任务创建、查询、事件和权限过滤。
- workflow 实例、步骤和步骤流转。
- task card 注册和通用模板。
- role queue、role attention、session card registry、session timeline renderer registry、sidebar visibility registry、conversation interaction registry、conversation input route registry 和侧边栏可见性扩展点。
- 跨模块 contract tests。

平台底座不写：

- 采购拆单字段展示。
- 供应商报价表单。
- 仓库入库业务规则。
- 审批意见业务文案。
- 业务 trace 状态映射和业务未读来源。

## 4. 业务模块职责

业务模块只负责自己的领域：

```text
agent/frontend/src/modules/procurement/
agent/frontend/src/modules/supplier/
agent/frontend/src/modules/warehouse/
agent/frontend/src/modules/approval/
agent/frontend/src/modules/outsource/
agent/frontend/src/modules/quality/
```

模块之间需要协作时，通过统一 task payload、workflow step payload 或后端 API contract，不直接 import 彼此内部组件。

采购与设计在当前阶段默认属于同一个 `modules/procurement` 维护边界。设计导入、采购申请追踪和采购流程 trace 先由采购核心组维护；后续有独立设计 workflow owner 时，再按真实职责拆分。

## 5. 冲突处理

多人开发时按以下顺序处理冲突：

1. 先确认冲突是否落在受控文件。
2. 如果是采购核心文件，由采购核心组决定合并顺序。
3. 如果是平台 contract，平台底座组先评审接口是否稳定。
4. 如果是业务模块之间互相引用，优先改成平台契约，不保留直接引用。
5. 不通过回退他人改动来解决冲突。
