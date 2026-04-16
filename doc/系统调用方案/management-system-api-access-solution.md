# management-system 系统调用方案（V1）

> 基于当前仓库代码扫描结果（2026-04-16）整理。

## 1. 目标

本文档用于定义当前 `management-system`（`RuoYi-Vue3-FastAPI`）的对外调用口径，重点覆盖：

- 外部系统如何调用本系统 HTTP / WebSocket 接口
- 哪些接口建议纳入 V1 白名单
- 当前项目内已存在的“非 HTTP 桥接调用”如何定位（临时方案）

---

## 2. 结论先说

当前项目最稳妥的接入方式是：

1. 外部系统优先通过前端网关地址 `http://192.168.3.52:80/dev-api` 调用（不建议外部浏览器前端直连）。
2. 鉴权统一使用 `Authorization: Bearer <token>`。
3. V1 先开放“生产查询 + 排产回写 + 入库实时通知”这三类能力。
4. `work_order_db_bridge.py`、`material_inbound_listener.py` 这类脚本属于**临时桥接**，不作为长期标准对外接口。

---

## 3. 当前项目调用现状（代码事实）

### 3.1 服务与入口

- 后端：FastAPI，默认端口 `9099`
- 前端开发代理：`/dev-api -> http://127.0.0.1:9099`
- 前端生产变量：`/prod-api`
- Docker 场景：`/docker-api -> backend:9099`
- 当前现场前端入口：`http://192.168.3.52:80`
- 现场实测（2026-04-16）：`/dev-api` 可用，`/prod-api` 当前未命中后端

因此外部对接应明确是：

- 当前优先走前端网关：`http://192.168.3.52:80/dev-api/<api>`
- 生产改造后可切换：`http://192.168.3.52:80/prod-api/<api>`
- 后端直连（内网备用）：`http://<后端IP>:9099/<api>`

不要混用前端页面路由地址去拼接口 URL。

### 3.2 鉴权机制

- 登录接口：`POST /login`
- 登录成功返回 token（响应体 `token`，Swagger 场景为 `access_token`）
- 业务接口通过 Bearer token 校验用户
- 用户权限还会经过接口权限码（`UserInterfaceAuthDependency`）二次校验

### 3.3 实时调用链（已内置）

- 后端提供 WebSocket：`/material/inbound/ws`
- 鉴权支持 query token 或 `Authorization` 头
- 后端后台任务轮询 `material_inbound` 表变化并推送 `material_inbound_changed` 事件

### 3.4 临时桥接调用链（已存在）

- `work_order` 新增触发 PostgreSQL `NOTIFY work_order_generated`
- `scripts/work_order_db_bridge.py listen` 监听通知并同步远端库
- 同步目标表：`work_order`、`order_operation`、`operationplan`

该链路是“数据库级桥接”，建议后续逐步收敛到标准 HTTP OpenAPI。

---

## 4. V1 推荐调用架构

### 4.1 推荐链路（服务端对服务端）

```text
外部系统后端 / 定时任务 / 集成平台
            |
            | HTTPS/HTTP + Bearer Token
            v
management-system API
            |
            v
PostgreSQL / Redis
```

### 4.2 不推荐链路（浏览器直连）

```text
外部系统前端浏览器
       |
       | 直接跨域调用 management-system
       v
management-system API
```

原因：

- 当前 CORS 默认仅本机开发域名（`localhost/127.0.0.1`）友好
- token 暴露风险高
- 权限和审计边界不清晰

---

## 5. V1 接口白名单建议

## 5.1 查询类（只读）

- `GET /production/dashboard/overview`
- `GET /production/dashboard/bom-overview`
- `GET /production/workOrder/list`
- `GET /production/workOrder/pending/list`
- `GET /production/workOrder/{work_order_id}`
- `GET /material/inbound/list`
- `GET /material/inbound/{material_inbound_id}`

## 5.2 回写类（有限开放）

- `POST /production/workOrder/schedule/writeback`
- `POST /production/workOrder/schedule/fail`

## 5.3 实时通知类

- `WS /material/inbound/ws?token=<token>`

## 5.4 数据管理模块（补充）

以下接口均以 `http://192.168.3.52:80/dev-api` 为前缀，且默认需要 Bearer token 与权限。

| 模块 | 读接口（示例） | 写接口（示例） |
| --- | --- | --- |
| 合同管理 | `GET /system/contract/list` `GET /system/contract/{contract_id}` `GET /system/contract/change/list/{contract_id}` | `POST /system/contract` `PUT /system/contract` `DELETE /system/contract/{contract_id}` |
| 项目管理 | `GET /system/project/list` `GET /system/project/{project_id}` `GET /system/project/{project_id}/designChanges` | `POST /system/project` `PUT /system/project` `DELETE /system/project/{project_id}` |
| 模具管理 | `GET /system/mold/list` `GET /system/mold/{mold_id}` `GET /system/mold/amount/list/{project_id}` | `POST /system/mold` `PUT /system/mold` `DELETE /system/mold/{mold_id}` |
| 零件管理 | `GET /system/part/list` `GET /system/part/{part_id}` `GET /system/part/{part_id}/operations` | `POST /system/part` `PUT /system/part` `DELETE /system/part/{part_id}` |
| BOM 管理 | `GET /system/bom/list` `GET /system/bom/{bom_id}` `GET /system/bom/report/mold-summary` | `POST /system/bom` `PUT /system/bom` `DELETE /system/bom/{bom_id}` |
| 委外管理 | `GET /system/outsourceOrder/list` `GET /system/outsourceOrder/{outsource_order_id}` `GET /system/outsourceOrder/tracking/{outsource_order_id}` | `POST /system/outsourceOrder` `PUT /system/outsourceOrder` `DELETE /system/outsourceOrder/{outsource_order_id}` |

---

## 6. 调用示例

## 6.1 登录获取 token

```bash
curl -X POST "http://192.168.3.52:80/dev-api/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=<user>&password=<password>"
```

如果系统开启验证码，还需传 `code` 和 `uuid`。

开发联调用途下（仅当前环境实测），也可通过 Swagger Referer 发起登录请求：

```bash
curl -X POST "http://192.168.3.52:80/dev-api/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -H "Referer: http://192.168.3.52:80/dev-api/docs" \
  -d "username=<user>&password=<password>"
```

## 6.2 排产回写示例

```bash
curl -X POST "http://192.168.3.52:80/dev-api/production/workOrder/schedule/writeback" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {
        "orderId": 101,
        "scheduleBatchNo": "BATCH-20260416-01",
        "scheduleVersion": "v1",
        "equipmentId": 8,
        "planStartTime": "2026-04-16T08:00:00",
        "planEndTime": "2026-04-16T12:00:00",
        "priority": 1
      }
    ]
  }'
```

## 6.3 入库实时通知（WebSocket）

```javascript
const ws = new WebSocket("ws://192.168.3.52:80/dev-api/material/inbound/ws?token=<token>");
ws.onmessage = (event) => {
  const payload = JSON.parse(event.data);
  // event: connected / material_inbound_changed
  console.log(payload);
};
```

如果现场网关未配置 WebSocket 转发，或后续切换 `/prod-api` 前尚未配好代理，可临时改为直连后端：

```javascript
const ws = new WebSocket("ws://<后端IP>:9099/material/inbound/ws?token=<token>");
```

## 6.4 数据管理模块调用示例（读/写）

读取合同列表：

```bash
curl -X GET "http://192.168.3.52:80/dev-api/system/contract/list?pageNum=1&pageSize=10" \
  -H "Authorization: Bearer <token>"
```

新增项目：

```bash
curl -X POST "http://192.168.3.52:80/dev-api/system/project" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "projectNo": "XM-20260416-001",
    "projectName": "联调示例项目",
    "status": 0
  }'
```

## 6.5 联调实测记录（2026-04-16）

以下为本机实测结果，可作为联调验收基线：

1. 登录取 token（`/dev-api/login`）成功，返回 `access_token`。
2. 带 token 调用 `GET /dev-api/production/workOrder/list?pageNum=1&pageSize=1`：
   - 返回 `code=200`
   - 返回 `msg=操作成功`
   - `rows` 非空（样例：`orderNo=WO202604150001`）
3. 带 token 调用 `GET /dev-api/material/inbound/list?pageNum=1&pageSize=1`：
   - 返回 `code=200`
   - 返回 `msg=操作成功`
   - `rows` 非空（样例：`inboundNo=IN202604140001`）
4. 未带 token 调用受保护接口时返回 `code=401`，行为符合预期。
5. `ws://192.168.3.52:80/dev-api/material/inbound/ws` 可建立连接；
   未带 token 会被服务端以 `PolicyViolation: Unauthorized` 关闭，行为符合预期。

---

## 7. 返回码与对接约定

当前项目常见响应体形态：

```json
{
  "code": 200,
  "msg": "操作成功",
  "success": true,
  "time": "..."
}
```

对接方建议：

1. 先判断 HTTP 状态码；
2. 再判断业务 `code`（重点关注 `200/401/403/500/601`）；
3. 对 `rows`、`data` 字段做空值兼容。

---

## 8. 当前风险与边界说明

下列控制器当前未统一挂 `PreAuthDependency()`，存在被直接调用风险（需按实际业务确认是否有意开放）：

- `/system/equipment_type`
- `/system/process`
- `/system/productionSchedule`
- `/system/skill`
- `/workflow`（部分接口仅在方法级依赖中做登录校验）

建议将这些接口纳入一次统一鉴权梳理，避免“对外方案白名单”和“实际可访问面”不一致。

---

## 9. V2 改造建议（建议进入正式版本）

1. 增加独立命名空间：`/open-api/v1/...`
2. 对外统一 token 校验与权限模型，收敛到网关层
3. 统一响应结构（`code/message/data/traceId`）
4. 增加接口审计、限流、幂等键
5. 发布精简版 OpenAPI 文档（仅白名单接口）
6. 逐步替换数据库桥接脚本，改为标准 API 或消息总线

---

## 10. 最终建议

V1 阶段可按“**查询 + 回写 + 实时通知**”三条主线快速落地，对外只发白名单文档与 token，不暴露前端实现与数据库结构。  
并行启动 V2（统一对外 API 层），把当前临时桥接和鉴权分散问题收敛到一条长期可维护的对接路径。
