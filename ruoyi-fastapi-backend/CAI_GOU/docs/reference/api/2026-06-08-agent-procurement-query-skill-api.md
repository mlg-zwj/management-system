# Agent 采购查询 skill 对接说明

## 目标

在对话中识别采购查询意图后，由 Agent 调用只读 skill 查询 ERP 当前用户关联的订单、订单明细和供应商协同任务。

该能力只查询，不改状态；询价/报价收集和正式接单确认仍然是两个阶段，不能在查询 skill 中合并处理。

## Agent 侧实现

- 入口：`backend/app/agent/service.py`
- skill：`backend/app/agent/skills/procurement_query.py`
- HTTP 客户端：`backend/app/workflow/procurement/client.py`
- 能力开关：`CAPABILITY_PROCUREMENT_QUERY`

触发方式：

- Agent 先把用户原话交给 LLM skill router，并提供 `procurement_query` tool schema。
- LLM 返回 `tool_calls[].function.name = "procurement_query"` 时，Agent 才调用查询 skill。
- 未配置 LLM 或 LLM 工具选择失败时，才启用后端 fallback 规则兜底，避免本地/测试环境完全不可用。
- 上传采购文件、新建采购单、提交报价、修改状态等写操作不会触发查询 skill。

skill 会把自然语言归一化为：

```json
{
  "intent": "list_orders | order_detail | list_dispatches | dispatch_detail",
  "scope": "current_user",
  "question": "用户原始问题",
  "filters": {
    "orderNo": "PO20260605-001",
    "sourceNo": "PO20260605-001",
    "keyword": "最近订单",
    "statusText": "待接单"
  },
  "pageNum": 1,
  "pageSize": 10,
  "readOnly": true
}
```

## ERP 侧接口要求

Agent 调用：

```http
POST /api/ai/procurement/query
Authorization: Bearer <ERP 登录 token>
Content-Type: application/json
```

ERP 必须用 token 解析当前用户，并在服务端按当前用户过滤：

- 采购员：只返回 `buyer_id` 或授权范围内的采购订单。
- 供应商：只返回当前 `partner_id` 关联订单，以及安全的物料发货状态。供应商可以问“还有多少订单待交付完成”，也可以查某个订单的物料是否发货；但不能返回内部排产、到货确认、入库、仓库、采购员、项目、价格等内部信息。
- 管理员：按 ERP 既有权限范围返回，不由 Agent 放宽。

不要让 Agent 传 CAI_GOU 本地用户 ID 作为 ERP 用户 ID。

采购员/管理员建议返回结构：

```json
{
  "orders": [
    {
      "orderNo": "PO20260605-001",
      "status": "待接单",
      "partnerName": "供应商A",
      "requestNo": "PR20260605-001",
      "details": [
        {
          "materialName": "钢板",
          "specification": "10mm",
          "quantity": 2,
          "unitPrice": 100,
          "totalPrice": 200
        }
      ]
    }
  ],
  "dispatches": [
    {
      "sourceNo": "PO20260605-001",
      "supplierName": "供应商A",
      "stage": "acceptance",
      "status": "pending"
    }
  ],
  "deliveryPlans": [],
  "arrivals": [],
  "inbounds": []
}
```

供应商返回结构应收敛为订单/物料发货视图：

```json
{
  "scope": {
    "type": "supplier",
    "partnerId": 920207
  },
  "total": 1,
  "orders": [
    {
      "orderNo": "PO20260605-001",
      "status": 1,
      "statusText": "已确认",
      "deliveryStatus": "部分发货",
      "totalQuantity": 10,
      "deliveredQuantity": 4,
      "remainingQuantity": 6,
      "unfinishedQuantity": 6,
      "expectedDate": "2026-06-09T00:00:00",
      "details": [
        {
          "materialNo": "MAT-001",
          "materialName": "钢板",
          "specification": "10mm",
          "unit": "件",
          "quantity": 2,
          "deliveredQuantity": 1,
          "remainingQuantity": 1,
          "unfinishedQuantity": 1,
          "deliveryStatus": "部分发货"
        }
      ]
    }
  ],
  "dispatches": [],
  "deliveryPlans": [],
  "arrivals": [],
  "inbounds": []
}
```

## 配置

- `PROCUREMENT_BASE_URL`：ERP 后端地址。
- `PROCUREMENT_TOKEN`：可选固定 ERP token；查询 skill 优先使用当前请求携带的 Bearer token，没有 Bearer 时才使用该固定 token。

本机 ERP 后端当前直接暴露在 `http://127.0.0.1:9099`，测试时不要在 `PROCUREMENT_BASE_URL` 里追加 `/dev-api`；skill 客户端会自行拼接 `/api/ai/procurement/query`。

如果缺少 ERP 地址、token 或 ERP 未实现 `/api/ai/procurement/query`，对话会返回明确错误，不会退回到未按当前用户过滤的旧列表接口。

## 前端测试前置

- CAI_GOU 前端：`http://localhost:19081`
- CAI_GOU 后端：`http://127.0.0.1:19080`
- ERP 查询接口：`http://127.0.0.1:9099/api/ai/procurement/query`
- ERP 前端登录 token 存储键：`Admin-Token`

查询 skill 会优先使用前端请求里的 `x-procurement-token`；如果没有该请求头，才使用 `PROCUREMENT_TOKEN`。不要把 CAI_GOU 自己的 `Authorization` 当 ERP token 传给查询接口。

正式用户入口是 ERP 的“采购 AI 会话”菜单。ERP 前端会读取当前登录用户的 `Admin-Token`，在 CAI_GOU iframe 加载后通过 `postMessage` 自动传给 CAI_GOU；CAI_GOU 收到后写入自己的 `platform1-erp-token`，后续对话请求自动带 `x-procurement-token`。用户不需要打开控制台，也不需要手工复制 token。

仅在新窗口打开 CAI_GOU 时，ERP 会把 token 临时放入 URL 参数 `erpToken` 作为兜底；CAI_GOU 读到后会写入 sessionStorage。

如果没有 ERP token，直接调用 ERP 查询接口会返回未登录；这表示路由存在，但当前请求没有 ERP 登录态。

## 角色可查询范围和测试问法

采购角色可查询：

- 采购订单列表：`查一下我的采购订单`、`最近有哪些采购订单`
- 指定订单明细：`查一下 PO20260605-001 的订单明细`、`查看PO20260605-001明细`、`PO20260605-001 有哪些物料`
- 按状态查询：`有哪些待接单订单`、`有哪些待入库订单`、`最近未完成的采购订单`
- 供应商协同状态：`我的供应商接单任务有哪些`、`PO20260605-001 的供应商协同状态`
- 送货/到货/入库进度：`PO20260605-001 送货到哪了`、`PO20260605-001 入库情况怎么样`

明细查询必须在同一条用户消息里带采购订单号。用户只说“看看明细”“查订单明细”时，Agent 只提示补充订单号，不复用上一轮上下文里的订单号，也不调用 ERP 查询明细。

Agent 会先让 LLM toolcall 判断采购查询意图并抽取 query；保护判断使用 LLM 抽出的 query 和用户原文共同判断。但订单号必须能从用户原文追溯出来，例如用户写 `PO 20260606015 订单明细`，LLM 可规范化为 `PO20260606015`；如果用户只写“看看明细”，LLM 不允许凭上下文或猜测补出订单号。

采购订单列表在前端只读 `widgets` 中渲染为一张横向订单表，列出订单号、状态、供应商、采购申请等基础信息；不要按“每个订单一张独立表格”拆开。10 张以内全部展示；超过 10 张先展示前 10 张，并提示用户按状态继续筛选。用户明确带订单号查询明细时，才展示该订单的明细表。

普通订单列表查询不复用上一轮上下文里的订单号；例如用户再次输入“查看一下采购订单”或“查看一下所有的采购订单”时，必须按当前用户范围查询列表。只有“这个订单送货到哪了”“这张订单入库情况”这类明确指代追问，才允许使用上一轮订单号上下文。

供应商角色可查询：

- 待交付订单数量：`还有多少订单待交付完成`、`还有多少没干完`
- 自己相关订单列表：`我的订单有哪些`、`最近有哪些待交付订单`
- 指定订单物料发货状态：`PO20260605-001 明细物料是否发货`、`PO20260605-001 哪些物料还没发货`
- 剩余交付数量：`PO20260605-001 还剩多少没交完`、`PO20260605-001 还差多少没发货`
- 发货完成情况：`PO20260605-001 是否已经发货完成`

供应商返回内容只展示自己关联订单、物料、数量、剩余数量、发货状态和预计交期；不展示内部排产、到货确认、入库、仓库、采购员、项目和价格信息。
