# 角色能力矩阵

最后更新：2026-06-12

本文是 Agent 各角色当前可用能力的长期维护清单。凡是新增、暂停、删除角色入口、任务卡、skill、接口权限或前端展示，都必须同步更新本文。

## 维护口径

- ERP token、ERP `/getInfo`、ERP 数据库角色和权限是正式身份来源。
- Agent 只维护对话协同层能力，不作为生产账号、部门或角色权威。
- LLM 可以识别意图、整理参数和润色提示，但不能决定权限、不能绕过后端或 ERP 鉴权。
- 表中“已开放”表示本项目内已有可用代码路径；“试运行”表示已有部分能力但仍依赖 ERP 接口和联调；“预留”表示只保留角色定义或规划；“暂停”表示当前产品不向用户展示或推荐使用。
- 采购链路必须保持两阶段：询价/报价收集，ERP award 后正式接单确认。
- Agent 运行时角色画像以 `backend/app/agent/role_profiles.py` 为代码入口；修改角色职责、前端能力、工作台布局、allowed skills 或主动提醒 topic 时，必须同步本文。
- 前端工作台布局以 `frontend/src/lib/roleProfiles.ts` 为代码入口；新增 `workbenchLayout` 时必须给出入口页分栏、功能标签和会话页上下文显示。

## 当前角色能力

| 角色 | role key | 状态 | 当前能力 | 暂停/未开放能力 | 权限来源 |
|---|---|---|---|---|---|
| 超级管理员 | `admin` | 已开放 | 从 ERP AI 管理菜单进入指定角色工作台；本地开发环境可查看调试数据；可代看非供应商角色入口 | 不应替代 ERP 做生产写操作授权；不能绕过 ERP 权限直接改业务单据 | ERP admin / 本地 dev admin |
| 采购人员 | `purchase_user` / `buyer` | 已开放 | 采购任务读取；采购主管审批后任务投射；固定拆单分组地区确认；发布询价；报价提醒；截单比价；提交报价结果给 ERP；采购订单、明细、供应商任务和跟单进度查询 | 不直接编排 ERP 上传、审批、拆单、比价和订单生成主流程；不在拆单任务卡手动选择供应商 | ERP 采购角色、`purchase:ai:*`、`procurement:buyer:*` |
| 供应商 | `supplier` | 已开放 | 查看当前供应商订单；询价阶段提交报价；ERP award 后正式接单确认；拒单；异常反馈；发货登记；查看任务卡历史 | 供应商不能查看其他供应商报价；不能替采购员截单或提交比价结果 | ERP `partnerId`、供应商主数据、供应商订单绑定 |
| 采购主管 | `purchase_manager` | 试运行 | 包含采购人员的采购任务读取、固定拆单分组地区确认、发布询价、报价提醒、截单比价、提交报价结果给 ERP、采购订单/明细/供应商任务/跟单进度查询；额外支持采购审批待办读取、审批详情查看、审批通过/驳回 action skill | 供应商报价、接单或拒单仍必须由供应商角色处理；不要把采购主管审批当成绕过 ERP 主流程的直接写入 | ERP 采购主管角色、`purchase:decision:*`、`procurement:manager:*`，采购执行类操作仍以 ERP 当前登录态和 ERP 鉴权结果为准 |
| 委外主管 | `outsource_manager` | 试运行 | 委外项目、委外工单、委外批次、待决策项目和加工商匹配结果只读查询；ERP 侧保留项目决策和批量询价确认接口 | 不替加工方接单、报价或上报进度；Agent 当前不自动执行委外写动作，写入必须由 ERP 当前登录态确认 | ERP 委外主管角色、`entrust:project:*`、`entrust:order:*`、`entrust:inquiry:*`、`system:outsourceOrder:*`、`system:outsourceBatch:*` |
| 设计人员 | `design_user` | 试运行 | 设计上传解析；设计导入确认入口；长期对话中按设计上传、明细识别和补充说明组织回复 | 不恢复 Agent 独立编排 ERP 全流程上传 demo | ERP 设计上传权限、`design:upload:*` |
| 设计主管 | `design_manager` | 试运行 | 设计审批待办读取；审批详情查看；审批通过/驳回 action skill；明细确认和采购需求放行语境 | 审批主状态仍以 ERP 为权威；Agent 不自行生成 ERP 审批结论 | ERP 设计主管角色、`design:order:approve*` |
| 仓库人员 | `warehouse_user` / `warehouse` | 试运行 | 仓库库存查询、模具/零件库存明细查询和仓库角色常驻会话；ERP 壳页面透传 `roleResident=warehouse_user` | 不承担设计上传、钢料/五金料单上传或采购申请生成；到货确认、入库登记等 ERP 写操作仍以 ERP 当前登录态和权限为准 | ERP 仓库角色、`warehouse:*` 权限、仓库查库接口 |
| 生产排产 | `production_planner` | 试运行 | 模具 ZIP 上传；生产工单生成；排产系统只读查询；预排产方案生成和结果卡片；预排产委外建议与候选供应商查询；单零件正式排产、批量正式排产、委外写入、工艺调整应用和甘特移动高风险确认链路 | 重排、退回、取消排产仍未开放；工艺调整和甘特移动仍需现场联调排产系统返回字段 | ERP 排产角色、`production:*` / `scheduling:*`，写操作必须二次确认、幂等键和服务端鉴权 |
| 品质人员 | `quality_user` | 预留 | 仅保留角色定义和长期规划语境 | 暂无质检、验收或质量异常任务卡 | 后续 ERP 品质角色和 `quality:*` / `qc:*` |
| 加工方 | `processor` | 预留 | 仅保留角色定义和长期规划语境 | 暂无加工任务、交付进度或异常反馈任务卡 | 后续 ERP 加工方角色和 `processor:*` / `outsource:*` |
| 普通用户 | `user` | 开发兼容 | 普通聊天、历史兼容页面调试 | 不能执行采购、供应商、审批或仓库业务能力 | 本地账号，仅开发兼容 |

## 角色入口规则

- 角色入口只负责工作台划分，不自动创建长期会话。
- 长期会话由用户主动新建，使用 `roleContextKey / roleContextLabel / roleContextTitle` 注入角色上下文。
- `roleResidentKey` 只用于共享角色待办/常驻入口，不作为个人长期会话的普通权限字段。
- 供应商角色以具体供应商订单任务为主，不与采购员、主管等内部角色共享任务视角。
- 系统主动消息必须通过角色画像投射：非供应商角色进入共享角色常驻会话；供应商角色必须绑定具体 `targetAuthUserId`。
- 仓库角色当前暂停：新功能和页面不要继续扩展仓库入口；已有仓库相关代码如需保留，应标注为未启用或参考实现。

## 报错展示和 AI 润色

返回报错可以交给 AI 润色，但只能润色“给用户看的文案”，不能让 AI 决定权限、状态码、错误码或下一步业务动作。

推荐错误结构：

```json
{
  "errorCode": "PROCUREMENT_QUOTE_SUBMIT_FAILED",
  "httpStatus": 502,
  "category": "erp_upstream_error",
  "safeMessage": "提交报价结果失败，ERP 暂时没有返回成功结果。",
  "technicalDetail": "ERP /api/... returned 502",
  "traceId": "trace_xxx",
  "retryable": true,
  "nextAction": "稍后重试，或联系采购管理员查看 traceId。",
  "fieldErrors": []
}
```

AI 润色规则：

- 后端先生成稳定的 `errorCode / httpStatus / category / retryable / nextAction`。
- 传给 AI 的内容必须经过脱敏，只允许包含 `errorCode / category / safeMessage / nextAction / fieldErrors`。
- 不要把 token、手机号、SQL、堆栈、内部 URL、数据库 ID、供应商敏感报价明细原样交给 AI。
- AI 只能输出 `friendlyMessage`，例如把“ERP 上游 502”润色成“ERP 暂时没有响应，当前操作还没有确认成功，请稍后重试。”
- 前端展示 `friendlyMessage`，并保留 `traceId` 方便排查；开发环境可以折叠展示 `technicalDetail`。
- LLM 不可用、超时或返回不合规时，直接使用后端 `safeMessage` 和固定模板兜底。
- 权限错误、参数校验错误、表单字段错误优先使用确定性模板；AI 润色可选，不应影响阻断逻辑。

## 更新要求

每次修改角色能力时，同步检查：

1. ERP 角色和权限来源是否明确。
2. 后端是否有确定性权限门控。
3. LLM tool 是否按角色过滤或在执行前二次校验。
4. 前端入口、任务卡和空状态是否与本表一致。
5. 错误返回是否有稳定 `errorCode` 和用户可读文案。
6. `docs/reference/PROJECT_FLOW_ARCHITECTURE.md` 和相关事件文档是否需要补充。
