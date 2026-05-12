# Procurecrab 主数据与价格页面迁移设计

日期：2026-05-11

## 背景

`total/procurecrab` 中已有供应商、拆单规则、钢料价格、五金价格、物料比价、异常价格、价格审批等页面能力。`management-system` 当前采购流程已经包含采购申请、拆单分组、采购决策、采购订单、采购审批、供应商发货等业务页，但缺少给内部采购/管理员维护采购基础资料和价格库的清晰入口。

本设计确认这些页面不按 `procurecrab` 旧前端样式整页搬迁，而是将业务能力迁入 `management-system`，按现有若依风格、权限体系、接口规范和采购流程重新组织。

## 菜单结构

采用二级菜单，避免采购管理下出现过深层级。

```text
主数据
├─ 供应商管理
├─ 拆单规则
├─ 钢料价格
└─ 五金价格

采购管理
├─ 物料比价
├─ 异常价格
└─ 价格审批
```

## 页面定位

### 主数据

主数据下放长期维护型资料，作为采购流程的输入。

| 页面 | 职责 | 主要使用者 |
| --- | --- | --- |
| 供应商管理 | 维护供应商编码、名称、品类、区域、联系人、电话、优先级、启停状态 | 采购、管理员 |
| 拆单规则 | 维护关键词、分组/类别、品类、默认供应商、匹配方式、优先级、启停状态 | 采购、管理员 |
| 钢料价格 | 维护钢料材质、规格分类、重量单价、价格来源供应商、有效状态；供应商字段不参与当前钢料默认定商排序 | 采购、管理员 |
| 五金价格 | 维护五金物料、规格/品牌、价格、单位、供应商、审批状态 | 采购、管理员 |

### 采购管理

采购管理下放采购过程中的分析、风控和审批动作。

| 页面 | 职责 | 主要使用者 |
| --- | --- | --- |
| 物料比价 | 聚合同一物料多个供应商报价，展示最低价、次低价、均价、价差、推荐供应商和风险 | 采购 |
| 异常价格 | 展示重复有效价、价差过大、高于历史价、审批异常等风险项 | 采购、管理员 |
| 价格审批 | 处理价格新增、修改、停用的审批记录，保留审批轨迹 | 采购主管、管理员 |

## 推荐前端目录

```text
src/views/master/supplier/index.vue
src/views/master/splitRule/index.vue
src/views/master/price/steel/index.vue
src/views/master/price/hardware/index.vue

src/views/purchase/priceCompare/index.vue
src/views/purchase/priceException/index.vue
src/views/purchase/priceApproval/index.vue
```

说明：如果 `management-system` 现有主数据目录命名与 `master` 不一致，实施时优先跟随现有目录约定；本设计表达的是业务归属。

## 数据流

```text
主数据维护
  ├─ 供应商管理
  ├─ 拆单规则
  ├─ 钢料价格
  └─ 五金价格
        ↓
采购申请 / 拆单分组 / 采购决策
        ↓
物料比价 / 异常价格 / 价格审批
        ↓
采购订单
```

基础资料只负责维护和查询，不直接生成采购订单。采购订单仍由采购决策、采购订单模块生成。

## 与供应商端的边界

`management-system` 中的供应商端只面向供应商使用，保留订单查看、接单、报价、发货、异常反馈等能力。供应商列表、供应商档案、拆单规则、价格库维护属于内部管理能力，不放在供应商端。

供应商账号可以由“供应商管理”页提供绑定/开通入口，也可以复用系统用户模块。无论采用哪种方式，供应商只能看到自己的业务数据，不能访问供应商管理和价格库页面。

## 权限建议

权限码采用现有若依风格，实施时随菜单和按钮注册。

```text
master:supplier:list
master:supplier:add
master:supplier:edit
master:supplier:remove
master:supplier:toggle

master:splitRule:list
master:splitRule:add
master:splitRule:edit
master:splitRule:remove
master:splitRule:toggle

master:steelPrice:list
master:steelPrice:add
master:steelPrice:edit
master:steelPrice:remove
master:steelPrice:import
master:steelPrice:export

master:hardwarePrice:list
master:hardwarePrice:add
master:hardwarePrice:edit
master:hardwarePrice:remove
master:hardwarePrice:import
master:hardwarePrice:export

purchase:priceCompare:list
purchase:priceCompare:detail

purchase:priceException:list
purchase:priceException:detail
purchase:priceException:resolve

purchase:priceApproval:list
purchase:priceApproval:approve
purchase:priceApproval:reject
```

## 迁移原则

1. 迁移业务能力和数据结构，不迁移旧页面视觉风格。
2. 优先复用 `management-system` 已有供应商、用户、审批、采购流程模型。
3. 如果现有通用 `partner` 模型无法表达采购供应商字段，可以新增采购供应商扩展字段或扩展表，但不要建立与采购流程割裂的第二套供应商主档。
4. 价格新增、修改、停用需要保留审批能力；管理员是否可直接生效由现有权限策略决定。
5. 物料比价和异常价格从价格库、采购申请明细、供应商报价记录中聚合，不作为独立主数据维护。

## 迁移优先级

第一阶段：主数据基础页。

```text
供应商管理 → 拆单规则 → 钢料价格 → 五金价格
```

目标是先让采购流程具备可维护的基础数据来源。

第二阶段：采购价格分析页。

```text
物料比价 → 异常价格
```

目标是在采购决策前提供价格对比和风险提示。

第三阶段：价格审批。

```text
价格审批 → 与现有采购审批/工作流打通
```

目标是把价格变更纳入正式审批轨迹。

## 验收标准

1. 菜单按本设计分布在“主数据”和“采购管理”下。
2. 供应商管理、拆单规则、钢料价格、五金价格页面只面向内部角色，不暴露给供应商端。
3. 采购流程可以从迁移后的供应商、规则、价格库读取数据。
4. 物料比价能展示同一物料的多供应商价格对比和推荐信息。
5. 异常价格能展示至少重复有效价和价差过大两类风险。
6. 价格审批能记录申请、审批、驳回、生效状态。
7. 页面风格、权限控制、接口返回结构符合 `management-system` 现有约定。
