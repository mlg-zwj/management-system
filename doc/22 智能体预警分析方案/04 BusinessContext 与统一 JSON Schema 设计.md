# BusinessContext 与统一 JSON Schema 设计

## 1. 设计目标

本文定义智能预警第一阶段开发必须统一的 JSON 契约。

核心对象包括：

```text
Target
BusinessContext
DomainFinding
RiskResult
Evidence
Relation
Confidence
```

目标是保证：

```text
不同入口可以统一解析。
不同业务域诊断器输出格式一致。
工单、零件、模具、项目、合同预警可以统一聚合。
LLM 只能基于结构化 JSON 生成报告。
缺数据、弱关联、低置信度都能明确表达。
```

## 2. 总体数据流

```text
Target
  -> resolveBusinessContext(target)
  -> BusinessContext
  -> diagnoseXxxStatus(context)
  -> DomainFinding[]
  -> analyzeObjectRisk(target)
  -> RiskResult
  -> LLM Report
```

其中：

```text
Target：用户或系统传入的入口对象。
BusinessContext：统一业务上下文。
DomainFinding：单个业务域诊断结果。
RiskResult：某个业务对象的综合预警结果。
```

## 3. Target Schema

### 3.1 作用

`Target` 表示本次分析的入口对象。

入口可以是：

```text
工单
零件
模具
项目
合同
物料需求
委外单
整修单
采购申请明细
入库分配
```

### 3.2 Schema

```json
{
  "type": "work_order",
  "id": 616,
  "no": "WO202605110003",
  "code": null,
  "name": null,
  "keys": {
    "contractNo": null,
    "projectNo": "M250238",
    "moldNo": "M250238-P4",
    "partNo": "B2-05",
    "workOrderNo": "WO202605110003",
    "materialNo": null,
    "outsourceOrderNo": null,
    "repairNo": null
  }
}
```

### 3.3 字段说明

```text
type：入口对象类型。
id：入口对象主键 ID。
no：入口对象单号或编号。
code：兼容字段，用于零件号、物料号等编码。
name：对象名称。
keys：补充业务键，用于弱关联或编号关联。
```

### 3.4 type 枚举

```text
contract
project
mold
part
work_order
material_requirement
purchase_request
purchase_request_detail
purchase_order
purchase_order_detail
material_inbound
material_inbound_detail
inbound_allocation
material_batch
material_outbound
material_outbound_detail
outsource_order
repair_order
production_exception
design_change
delivery_change
```

### 3.5 最小输入要求

至少满足以下任一条件：

```text
type + id
type + no
type + code
type + keys 中的业务键组合
```

常见组合：

```text
work_order：id 或 workOrderNo
part：partId 或 moldNo + partNo
mold：moldId 或 moldNo
project：projectId 或 projectNo
contract：contractId 或 contractNo
outsource_order：outsourceOrderId 或 outsourceOrderNo
repair_order：repairOrderId 或 repairNo
material_requirement：materialRequirementId 或 moldNo + partNo + materialNo
```

## 4. BusinessContext Schema

### 4.1 作用

`BusinessContext` 是所有业务域诊断器的统一输入。

不同业务域的入口不同，但诊断器不直接接收零散参数，而是统一接收 `BusinessContext`。

### 4.2 Schema

```json
{
  "target": {
    "type": "work_order",
    "id": 616,
    "no": "WO202605110003",
    "name": null
  },
  "contract": {
    "id": 920801,
    "no": "HT2025-0001",
    "name": null,
    "latestDeliveryDate": null
  },
  "project": {
    "id": 920901,
    "no": "M250238",
    "name": "冰箱门板模具项目-M250238",
    "status": 2
  },
  "mold": {
    "id": 921259,
    "no": "M250238-P4",
    "name": null,
    "status": "machining"
  },
  "part": {
    "id": 922899,
    "no": "B2-05",
    "name": "下垫脚",
    "status": null
  },
  "workOrder": {
    "id": 616,
    "no": "WO202605110003",
    "status": 2,
    "requiredEndTime": "2026-05-15T00:00:00"
  },
  "relatedIds": {
    "materialRequirementIds": [],
    "purchaseRequestDetailIds": [],
    "purchaseOrderDetailIds": [],
    "materialInboundDetailIds": [],
    "inboundAllocationIds": [],
    "materialBatchIds": [],
    "materialOutboundDetailIds": [],
    "outsourceOrderIds": [],
    "repairOrderIds": [],
    "productionExceptionIds": [],
    "designChangeIds": [],
    "deliveryChangeIds": []
  },
  "relations": [],
  "confidence": "high",
  "warnings": []
}
```

### 4.3 顶层字段说明

```text
target：本次分析入口对象。
contract/project/mold/part/workOrder：标准业务对象上下文。
relatedIds：解析出的相关业务对象 ID。
relations：对象之间的关联说明。
confidence：上下文解析置信度。
warnings：上下文解析警告。
```

### 4.4 对象缺失规则

如果某一层无法解析，不应编造对象。

示例：

```json
{
  "mold": {
    "id": null,
    "no": "M250301.P5",
    "name": null,
    "status": null
  },
  "confidence": "medium",
  "warnings": [
    "仅获得 moldNo，未解析到 mold.id。"
  ]
}
```

## 5. Relation Schema

### 5.1 作用

`relations` 用于说明上下文中的对象是如何关联出来的。

这对弱关联、历史数据、跨域追溯非常重要。

### 5.2 Schema

```json
{
  "from": {
    "type": "work_order",
    "id": 616,
    "no": "WO202605110003"
  },
  "to": {
    "type": "part",
    "id": 922899,
    "no": "B2-05"
  },
  "relationType": "direct_id",
  "keys": {
    "fromField": "part_id",
    "toField": "id"
  },
  "confidence": "high",
  "message": "work_order.part_id 直接关联 part.id。"
}
```

### 5.3 relationType 枚举

```text
direct_id：ID 直接关联。
direct_no：编号直接关联。
composite_key：组合键关联，例如 moldNo + partNo。
snapshot：通过快照字段关联。
historical_weak：历史数据弱关联。
manual_input：用户输入或人工指定。
missing：未找到关联对象。
conflict：找到多个候选对象。
```

### 5.4 置信度建议

```text
direct_id -> high
direct_no -> high / medium
composite_key -> medium
snapshot -> medium
historical_weak -> low / medium
manual_input -> medium
missing -> low
conflict -> low
```

## 6. Confidence 规则

### 6.1 枚举

```text
high
medium
low
unknown
```

### 6.2 判定规则

```text
high：
  使用 ID 直接关联，且对象唯一。
  或编号唯一且与快照字段一致。

medium：
  使用编号或组合键关联，结果唯一。
  或部分对象缺失，但核心对象已确定。

low：
  只能通过历史快照、文本编号、模糊关系关联。
  或存在多个候选对象。

unknown：
  无法判断置信度。
```

### 6.3 降级场景

以下情况必须降低置信度：

```text
缺少主键 ID，只能通过编号关联。
编号格式不一致，例如 M250238-P4 与 M250238.P4。
同一 moldNo + partNo 命中多条记录。
委外单只有 moldNo / partNo，没有 workOrderId / partId / moldId。
整修单 source_id 找不到对应工单。
work_report.order_id 无法关联当前 work_order。
采购、入库、委外等跨域对象只有快照字段。
```

## 7. Evidence Schema

### 7.1 作用

`evidence` 用于保存诊断结论的证据。

所有风险结论都应尽量有证据。

### 7.2 Schema

```json
{
  "type": "work_order",
  "table": "work_order",
  "id": 616,
  "no": "WO202605110003",
  "field": "status",
  "value": 2,
  "compareTo": null,
  "operator": null,
  "conclusion": "工单处于暂停状态。",
  "confidence": "high"
}
```

### 7.3 字段说明

```text
type：证据对象类型。
table：来源表。
id：来源记录 ID。
no：来源单号或编号。
field：关键字段。
value：字段值。
compareTo：比较对象。
operator：比较方式，例如 >、<、=、is_null。
conclusion：证据结论。
confidence：证据置信度。
```

### 7.4 证据要求

第一阶段至少应做到：

```text
每个 blocking = true 的 DomainFinding 至少有 1 条 evidence。
每个 high 风险结论至少有 1 条 high 或 medium confidence evidence。
如果没有证据，只能输出 attention 或 unknown，不能输出 high。
```

## 8. DomainFinding Schema

### 8.1 作用

`DomainFinding` 是单个业务域诊断器的输出。

每个业务域诊断器只输出自己领域内的诊断结果，不负责跨域汇总。

### 8.2 Schema

```json
{
  "domain": "warehouse",
  "stage": "status",
  "level": "warning",
  "blocking": true,
  "blockingPoint": "not_issued",
  "summary": "工单需要 3 项物料，当前 2 项已分配但未领料，1 项未形成有效分配。",
  "affectedObjects": {
    "contractId": 920801,
    "projectId": 920901,
    "moldId": 921259,
    "partId": 922899,
    "workOrderId": 616
  },
  "metrics": {
    "requiredItemCount": 3,
    "allocatedItemCount": 2,
    "issuedItemCount": 0,
    "missingAllocationItemCount": 1
  },
  "evidence": [],
  "recoverTime": null,
  "predictedDelayDays": null,
  "confidence": "high",
  "warnings": []
}
```

### 8.3 domain 枚举

```text
production
schedule
purchase
warehouse
outsource
quality
exception
assembly
delivery
change
```

### 8.4 stage 枚举

```text
status
trace
prediction
```

第一阶段固定为：

```text
stage = status
```

### 8.5 level 枚举

```text
normal
attention
warning
high
unknown
```

建议含义：

```text
normal：未发现风险。
attention：需要关注，但未构成明确阻塞。
warning：存在风险或潜在阻塞。
high：明确阻塞，已经或很可能影响当前对象推进。
unknown：数据不足，无法判断。
```

### 8.6 blocking 规则

```text
blocking = true：
  当前业务域存在明确阻塞，可能影响目标对象推进。

blocking = false：
  当前业务域未发现阻塞，或只是提示性风险。
```

如果 `blocking = true`，必须提供：

```text
blockingPoint
summary
evidence
confidence
```

## 9. blockingPoint 设计规则

### 9.1 命名规则

```text
使用英文 snake_case。
表达状态点，不写长句。
每个业务域维护自己的枚举。
```

### 9.2 通用 blockingPoint

```text
missing_context
missing_relation
data_conflict
insufficient_data
not_started
in_progress
overdue
not_completed
pending_approval
pending_confirm
```

### 9.3 各业务域第一阶段建议枚举

生产执行域：

```text
not_started
in_progress_no_finish
pending_quality
closed_not_completed
overdue_not_completed
quantity_mismatch
```

排产域：

```text
pending_schedule
schedule_failed
schedule_conflict
schedule_not_written_back
plan_start_overdue
```

采购域：

```text
requirement_not_requested
request_pending_approval
request_not_ordered
order_not_found
inbound_quantity_insufficient
```

仓储域：

```text
not_allocated
partially_allocated
not_reserved
not_issued
issued_insufficient
material_action_abnormal
```

委外域：

```text
outsource_not_created
pending_send
not_returned
return_overdue
quality_failed
weak_relation
```

质检/返工域：

```text
pending_quality
quality_failed
quality_quantity_mismatch
rework_not_created
rework_not_completed
```

异常/整修域：

```text
exception_open
repair_open
repair_overdue
reschedule_pending
reschedule_not_closed
```

零件齐套/组装域：

```text
part_not_complete
missing_program
part_check_failed
assembly_not_started
assembly_not_completed
```

交付域：

```text
mold_not_complete
project_not_complete
contract_delivery_near
contract_delivery_overdue
trial_not_done
delivery_not_done
acceptance_not_done
```

变更域：

```text
change_open
impact_not_synced
plan_not_updated
affected_object_missing
```

## 10. RiskResult Schema

### 10.1 作用

`RiskResult` 是对象级预警 Skill 的输出。

例如：

```text
analyzeWorkOrderRisk
analyzePartRisk
analyzeMoldRisk
analyzeProjectRisk
analyzeContractRisk
```

### 10.2 Schema

```json
{
  "success": true,
  "skill": "analyzeWorkOrderRisk",
  "stage": "status",
  "target": {
    "type": "work_order",
    "id": 616,
    "no": "WO202605110003",
    "name": null
  },
  "context": {},
  "risk": {
    "level": "high",
    "blocking": true,
    "mainBlockingDomain": "exception",
    "mainBlockingPoint": "repair_open",
    "summary": "工单当前主要阻塞在异常/整修环节。",
    "canFinishOnTime": null,
    "recoverTime": null,
    "predictedFinishTime": null,
    "predictedDelayDays": null,
    "confidence": "high"
  },
  "domainFindings": [],
  "impactChain": [],
  "evidence": [],
  "warnings": []
}
```

### 10.3 risk 字段说明

```text
level：综合风险等级。
blocking：是否存在明确阻塞。
mainBlockingDomain：主阻塞业务域。
mainBlockingPoint：主阻塞状态点。
summary：结构化摘要，不应使用 LLM 编造。
canFinishOnTime：是否能按时完成，第一阶段可以为 null。
recoverTime：预计恢复时间，第一阶段可以为 null。
predictedFinishTime：预计完成时间，第一阶段可以为 null。
predictedDelayDays：预计延期天数，第一阶段可以为 null。
confidence：综合置信度。
```

## 11. ImpactChain Schema

### 11.1 作用

`impactChain` 表示风险沿业务对象层级的传导路径。

### 11.2 Schema

```json
[
  {
    "type": "work_order",
    "id": 616,
    "no": "WO202605110003",
    "name": null,
    "riskLevel": "high"
  },
  {
    "type": "part",
    "id": 922899,
    "no": "B2-05",
    "name": "下垫脚",
    "riskLevel": "high"
  },
  {
    "type": "mold",
    "id": 921259,
    "no": "M250238-P4",
    "name": null,
    "riskLevel": "warning"
  },
  {
    "type": "project",
    "id": 920901,
    "no": "M250238",
    "name": "冰箱门板模具项目-M250238",
    "riskLevel": "warning"
  },
  {
    "type": "contract",
    "id": 920801,
    "no": "HT2025-0001",
    "name": null,
    "riskLevel": "attention"
  }
]
```

### 11.3 规则

```text
从当前目标对象开始。
向上补齐 part、mold、project、contract。
缺失对象不编造。
弱关联对象必须保留 confidence 或 warning。
```

## 12. 综合风险等级规则

### 12.1 DomainFinding 到 RiskResult

第一阶段建议规则：

```text
存在 high 且 blocking = true 的 DomainFinding：
  RiskResult.level = high

存在 warning 且 blocking = true 的 DomainFinding：
  RiskResult.level = warning

只有 attention：
  RiskResult.level = attention

全部 normal：
  RiskResult.level = normal

关键数据不足：
  RiskResult.level = unknown
```

### 12.2 mainBlockingDomain 选择规则

优先级建议：

```text
1. high + blocking = true
2. warning + blocking = true
3. confidence 高
4. 与当前 target 直接关联
5. 业务优先级：exception > production > warehouse > outsource > schedule > purchase > quality > assembly > delivery > change
```

如果多个业务域同级阻塞，应返回多个候选：

```json
{
  "mainBlockingDomain": "exception",
  "secondaryBlockingDomains": [
    "warehouse",
    "schedule"
  ]
}
```

## 13. 缺数据与错误返回规范

### 13.1 Target 无法解析

```json
{
  "success": false,
  "errorCode": "TARGET_NOT_FOUND",
  "message": "未找到目标对象。",
  "target": {
    "type": "work_order",
    "id": 999999
  }
}
```

### 13.2 上下文不足

```json
{
  "domain": "warehouse",
  "stage": "status",
  "level": "unknown",
  "blocking": false,
  "blockingPoint": "missing_context",
  "summary": "缺少模具或零件上下文，无法判断仓储状态。",
  "evidence": [],
  "confidence": "low",
  "warnings": [
    "BusinessContext 缺少 mold 和 part。"
  ]
}
```

### 13.3 多结果冲突

```json
{
  "confidence": "low",
  "warnings": [
    "moldNo + partNo 命中多个零件，无法唯一确定 partId。"
  ],
  "relations": [
    {
      "relationType": "conflict",
      "confidence": "low",
      "message": "找到多个候选对象。"
    }
  ]
}
```

## 14. 第一阶段明确不输出的字段

第一阶段状态诊断中，以下字段可以保留但通常为 `null`：

```text
recoverTime
predictedFinishTime
predictedDelayDays
canFinishOnTime
```

只有在已有明确数据库证据时才允许填充。

例如：

```text
work_order.required_end_time 已过，且 status != 已完成
```

可以判断：

```text
已经超期
```

但不应直接判断：

```text
预计延期 3 天
```

除非存在可计算的恢复时间、计划工时、排产计划或供应商承诺时间。

## 15. LLM 使用约束

LLM 只能接收：

```text
RiskResult JSON
```

LLM 不应直接接收：

```text
数据库连接
原始 SQL 查询权限
未结构化的整表数据
```

LLM 输出必须遵守：

```text
不得编造 evidence 中不存在的事实。
不得编造 recoverTime。
不得编造 predictedDelayDays。
如果 RiskResult.confidence = low，报告中必须说明数据关联可信度不足。
如果存在 warnings，报告中必须体现关键 warning。
```

## 16. 一句话总结

第一阶段开发前必须先统一 `Target -> BusinessContext -> DomainFinding -> RiskResult` 四类 JSON 契约。业务域诊断器只输出 `DomainFinding`，对象级 Skill 聚合为 `RiskResult`，LLM 只能基于 `RiskResult` 生成报告。所有弱关联、缺数据、低置信度都必须结构化表达，不能用自然语言或模型推测掩盖。
