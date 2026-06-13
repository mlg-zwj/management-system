# 已废弃：设计上传下单到采购闭环 API 对接文档

废弃日期：2026-06-08

这份文档原本用于临时 demo，描述“ERP 上传文件后由外部 AI 工作流继续串起审批、拆单、决策、订单、到货、入库”的一条龙接口路径。该方向已不再作为 CAI_GOU 当前主线，也不再作为测试或联调依据。

当前边界已调整为：

- ERP 负责主业务流程和权威数据，包括上传、请购、审批、拆单、供应商候选、比价、订单、到货和入库。
- CAI_GOU 负责供应商协同对话层，包括询价任务展示、供应商报价、报价结果回传 ERP、ERP award 后正式接单、拒单轮转、异常跟进和事件重放。
- ERP 到达稳定触发点后调用 CAI_GOU 入站接口推送任务包；CAI_GOU 不再依据这份旧文档主动编排 ERP 全流程。

当前有效文档见：

- `docs/reference/api/2026-06-08-agent-procurement-integration-api.md`
- `docs/reference/api/2026-06-08-agent-to-erp-callback-api.md`
- `docs/events/2026-06-08/2026-06-08-多角色职责识别待办路由落实方案.md`
- `docs/events/2026-06-08/2026-06-08-procurement-live-flow-test-result.md`
