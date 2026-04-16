# 局域网数据接口接入方案

> 说明：本文档是旧系统（Django + `/scheduling/api` + `8010`）的参考方案，**不适用于当前 management-system**。  
> 当前项目请使用：`http://192.168.3.52:80/dev-api/...`（当前实测可用），详见 `management-system-api-access-solution.md`。  
> 备注：`/prod-api` 需网关单独配置后再启用。

## 1. 目标

本文档用于说明：

- 后端服务运行在一台局域网机器上
- 同事不需要拿到本仓库代码
- 同事只通过 HTTP 接口访问数据
- 同事可以用 Postman、Python、JavaScript、Java、C# 等任意客户端接入

当前方案优先满足 **局域网内只读取数**。  
如果后续要支持“别人的前端页面直接跨域调用你的接口”或“外部系统直接写回排产数据”，需要进入 V2 改造，见本文最后一节。

---

## 2. 结论先说

基于当前项目代码结构，最稳妥的接入方式是：

1. 你这边启动 Django 后端服务，监听局域网地址。
2. 同事通过 `http://你的局域网IP:8010` 访问接口。
3. 同事使用服务端程序、脚本、定时任务或 Postman 调用接口。
4. 对外先只开放一组 **只读 GET 接口**。
5. 鉴权优先使用 `Authorization: Bearer <token>` 或 `Basic Auth`。

不建议当前就让同事的浏览器前端直接跨域 `fetch` 你的接口，原因是：

- 当前项目没有配置 CORS 白名单
- 当前项目对大多数接口要求登录态
- `POST` 类接口还受 CSRF 保护约束

所以当前项目更适合作为一个 **局域网内的数据服务**，而不是一个“任何外部前端都能直接跨域调用的开放 API 服务”。

---

## 3. 当前系统现状

从现有代码可以确认以下事实：

- 后端启动脚本 `start_system.ps1` 默认以 `0.0.0.0:8010` 启动 Django。
- 调度类接口集中在 `/scheduling/api/...`。
- 大多数调度接口都要求用户已认证。
- 认证支持三种方式：
  - 浏览器登录态
  - `Basic Auth`
  - `Bearer Token / API Key`
- 当前没有配置 CORS 中间件，因此不适合让异域浏览器页面直接访问。
- 当前 `POST` 请求会受 CSRF 校验影响，因此外部系统写操作不建议作为 V1 范围。

因此，V1 的对外方案应定义为：

- 范围：局域网内只读数据访问
- 调用方：服务端程序、脚本、集成平台、Postman
- 鉴权：Bearer Token 优先

---

## 4. 推荐架构

### 4.1 推荐调用链路

```text
同事系统 / Postman / Python脚本
        |
        |  HTTP GET + Authorization
        v
http://你的局域网IP:8010/scheduling/api/...
        |
        v
本系统 Django + PostgreSQL
```

### 4.2 不推荐的调用链路

```text
同事自己的浏览器前端（另一个域名或端口）
        |
        |  直接 fetch 你的接口
        v
你的 Django 服务
```

不推荐原因：

- 浏览器会遇到跨域限制
- Cookie / Session / CSRF 处理复杂
- 安全边界不清晰

如果同事有自己的前端页面，建议改成：

```text
同事前端
   |
   v
同事自己的后端/BFF/代理服务
   |
   |  服务端调用你的局域网接口
   v
你的 Django 服务
```

---

## 5. 服务提供方准备步骤

### 5.1 启动服务

在你的服务机器上启动：

```powershell
powershell -ExecutionPolicy Bypass -File .\start_system.ps1
```

默认后端地址：

```text
http://127.0.0.1:8010
```

对外实际提供地址应改成你的局域网 IP，例如：

```text
http://192.168.3.25:8010
```

### 5.2 查看本机局域网 IP

```powershell
ipconfig
```

找到当前网卡的 IPv4 地址，例如：

```text
192.168.3.25
```

### 5.3 开放防火墙端口

如果同事无法访问你的 `8010` 端口，需要在服务机器开放入站规则。

Windows 示例：

```powershell
New-NetFirewallRule -DisplayName "frepple-8010" -Direction Inbound -Protocol TCP -LocalPort 8010 -Action Allow
```

### 5.4 `ALLOWED_HOSTS` 说明

当前用 `runserver` 启动时，项目处于调试模式，局域网访问通常不会被 `ALLOWED_HOSTS` 阻止。  
如果后续切到非调试部署，建议明确配置：

```text
FREPPLE_ALLOWED_HOSTS=192.168.3.25,hostname
```

---

## 6. 鉴权方案

## 6.1 推荐方案：Bearer Token

优点：

- 不依赖浏览器 Cookie
- 适合 Postman、Python、Java、C#、Node.js
- 比直接共享账号密码更合适

生成 token 示例：

```powershell
python .\frepplectl.py generatetoken admin --expiry 30
```

返回的是一个 Bearer Token。调用时带上：

```http
Authorization: Bearer <你的token>
```

适用场景：

- 局域网内只读集成
- 脚本拉数
- 定时同步
- 第三方后端服务访问

## 6.2 备选方案：Basic Auth

调用时使用：

```http
Authorization: Basic base64(username:password)
```

或直接用 curl：

```bash
curl -u admin:admin123 http://192.168.3.25:8010/scheduling/api/dashboard/overview/
```

缺点：

- 需要暴露用户名密码
- 不适合长期给外部系统使用

所以 Basic Auth 只建议内部临时联调。

## 6.3 不推荐方案：直接靠浏览器登录态

这种方式依赖：

- `sessionid`
- `csrftoken`
- 浏览器 Cookie

它适合你自己系统页面调用，不适合“同事没有你代码”的独立接入场景。

---

## 7. V1 对外接口白名单

建议先只开放以下只读接口，避免把整套内部排产写接口直接暴露出去。

## 7.1 控制台概览

### 接口

```text
GET /scheduling/api/dashboard/overview/
```

### 作用

获取首页概览卡片、KPI、最近播报信息。

### 返回关键字段

- `process_cards`
- `kpi`
- `feed_items`

### 示例

```bash
curl -H "Authorization: Bearer <token>" ^
  "http://192.168.3.25:8010/scheduling/api/dashboard/overview/"
```

---

## 7.2 控制台工单列表

### 接口

```text
GET /scheduling/api/dashboard/orders/
```

### 常用参数

- `filter`: `not_started` / `running` / `done` / `all`
- `page`
- `page_size`

### 示例

```bash
curl -H "Authorization: Bearer <token>" ^
  "http://192.168.3.25:8010/scheduling/api/dashboard/orders/?filter=running&page=1&page_size=10"
```

### 返回关键字段

- `rows`
- `total`
- `page`
- `page_size`

---

## 7.3 生产订单列表

### 接口

```text
GET /scheduling/api/manufacturing-orders/
```

### 常用参数

- `page`
- `page_size`
- `search`
- `status`
- `order`
- `project`
- `mold`
- `part`
- `resource`

### 示例

```bash
curl -H "Authorization: Bearer <token>" ^
  "http://192.168.3.25:8010/scheduling/api/manufacturing-orders/?page=1&page_size=20&status=confirmed"
```

### 返回关键字段

- `rows`
- `total`
- `page`
- `page_size`

`rows` 中常见字段：

- `reference`
- `gongdan_id`
- `project_id`
- `mold_id`
- `item_id`
- `operation_id`
- `resource_id`
- `business_status`
- `quantity`
- `quantity_completed`
- `startdate`
- `enddate`

---

## 7.4 机台排程

### 接口

```text
GET /scheduling/api/machine-schedule/
```

### 常用参数

- `from`: 开始日期，格式 `YYYY-MM-DD`
- `to`: 结束日期，格式 `YYYY-MM-DD`
- `page`
- `page_size`
- `machine`
- `search`

### 示例

```bash
curl -H "Authorization: Bearer <token>" ^
  "http://192.168.3.25:8010/scheduling/api/machine-schedule/?from=2026-04-15&to=2026-04-15&page=1&page_size=8"
```

### 返回关键字段

- `machines`
- `resources`
- `time_min`
- `time_max`
- `total`
- `page`
- `page_size`

`machines[].tasks[]` 中常见字段：

- `reference`
- `item`
- `mold_code`
- `project_code`
- `process_type`
- `quantity`
- `hours`
- `status`
- `startdate`
- `enddate`

---

## 7.5 生产监控大屏数据

### 接口

```text
GET /scheduling/api/monitor/data/
```

### 作用

获取大屏 KPI、最近报工、订单概览、产出趋势、不良趋势。

### 返回关键字段

- `kpi`
- `recentLogs`
- `orders`
- `outputTrend`
- `defectTrend`

### 示例

```bash
curl -H "Authorization: Bearer <token>" ^
  "http://192.168.3.25:8010/scheduling/api/monitor/data/"
```

---

## 7.6 紧急插单列表

### 接口

```text
GET /scheduling/api/urgent-orders/
```

### 作用

查询 `source='urgent'` 的需求及关联排产记录。

### 返回关键字段

- `orders`

`orders[]` 中常见字段：

- `id`
- `project_code`
- `mold_code`
- `item`
- `quantity`
- `due`
- `priority`
- `status`
- `created_at`
- `impact_orders`

### 示例

```bash
curl -H "Authorization: Bearer <token>" ^
  "http://192.168.3.25:8010/scheduling/api/urgent-orders/"
```

---

## 8. 调用示例

## 8.1 Postman

### 请求配置

- Method: `GET`
- URL: `http://192.168.3.25:8010/scheduling/api/dashboard/overview/`
- Header:
  - `Authorization: Bearer <token>`
  - `Accept: application/json`

### 成功响应示例

```json
{
  "kpi": {
    "planCount": 128,
    "doneCount": 53,
    "planHours": 420,
    "doneRate": "41.41%",
    "avgDays": "0.0天",
    "utilization": 72.5
  }
}
```

## 8.2 Python

```python
import requests

BASE_URL = "http://192.168.3.25:8010"
TOKEN = "your_token"

resp = requests.get(
    f"{BASE_URL}/scheduling/api/manufacturing-orders/",
    params={"page": 1, "page_size": 20, "status": "confirmed"},
    headers={"Authorization": f"Bearer {TOKEN}"},
    timeout=30,
)

resp.raise_for_status()
data = resp.json()
print(data["total"])
print(data["rows"][:2])
```

## 8.3 JavaScript

```javascript
const baseUrl = "http://192.168.3.25:8010";
const token = "your_token";

async function loadDashboardOverview() {
  const resp = await fetch(
    `${baseUrl}/scheduling/api/dashboard/overview/`,
    {
      method: "GET",
      headers: {
        "Authorization": `Bearer ${token}`,
        "Accept": "application/json"
      }
    }
  );

  if (!resp.ok) {
    throw new Error(`HTTP ${resp.status}`);
  }

  return resp.json();
}
```

说明：

- 上面这段 JavaScript 更适合跑在 Node.js、Electron、服务端渲染层或同事自己的后端中。
- 如果直接放在另一个浏览器站点里运行，当前系统会遇到跨域限制。

---

## 9. 返回码约定

当前项目不是统一 API Gateway 风格，不同接口返回结构略有差异，但 HTTP 状态码可以按下面理解：

- `200`: 请求成功
- `400`: 参数错误
- `401`: 未认证
- `403`: 没有权限，或被 CSRF / Token 校验拦截
- `404`: 资源不存在
- `500`: 服务内部异常

对接方建议统一做以下处理：

1. 先判断 HTTP 状态码。
2. 再判断响应体中是否存在 `error` 字段。
3. 对 `rows`、`orders`、`machines` 之类集合字段做好空数组兼容。

---

## 10. 对接建议

## 10.1 对外只提供“读接口清单”

建议不要把所有 `/scheduling/api/...` 全量开放。  
应只给同事一份白名单：

- 控制台概览
- 控制台工单列表
- 生产订单列表
- 机台排程
- 生产监控大屏
- 紧急插单列表

## 10.2 不直接共享你的前端实现

同事只需要：

- `base_url`
- `token`
- 接口文档
- 字段说明

不需要你的 Vue 代码，也不需要和你共用仓库。

## 10.3 如果同事要做前端页面

推荐两种方式：

### 方式 A：同事自己的后端做代理

最推荐。

优点：

- 不碰浏览器跨域
- Token 不暴露到浏览器
- 可做缓存、限流、字段转换

### 方式 B：你这边后续增加专门的对外 API 层

适合后续平台化：

- `/lan-api/v1/...`
- 统一 JSON 结构
- Token-only 鉴权
- 明确 CORS 白名单
- 只暴露脱敏字段

---

## 11. V1 范围边界

本方案明确不包含以下内容：

- 外部系统直接写回排产结果
- 外部浏览器页面直接跨域调用全部接口
- 对全部内部接口做开放
- 对返回字段做彻底标准化重构
- OpenAPI / Swagger 自动文档

这些内容建议放到 V2。

---

## 12. V2 建议改造

如果后续要把这套能力做成稳定的“局域网开放接口平台”，建议增加一层专门的对外接口：

### 12.1 新增独立命名空间

例如：

```text
/lan-api/v1/dashboard/overview/
/lan-api/v1/orders/
/lan-api/v1/machines/
```

### 12.2 统一认证

只保留：

- `Authorization: Bearer <token>`

不要让外部系统依赖浏览器 Session。

### 12.3 统一返回结构

建议统一成：

```json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "trace_id": "..."
}
```

### 12.4 增加跨域白名单

如果一定要让同事的浏览器前端直接请求，才需要加：

- CORS 白名单
- 允许的方法和头
- 专用只读 Token

### 12.5 增加接口版本管理

避免以后字段变更影响接入方：

- `v1`
- `v2`

### 12.6 增加限流和审计

建议至少记录：

- 谁在调用
- 调了哪个接口
- 调用频率
- 调用结果

---

## 13. 最终建议

如果你的目标是“让同事先拿到数据”，当前最现实、投入最小的方案就是：

1. 你提供局域网地址，例如 `http://192.168.3.25:8010`
2. 你给对方一个 Bearer Token
3. 你只开放 5 到 6 个只读 GET 接口
4. 对方用 Postman、Python、Java 或自己的后端去调
5. 暂时不做浏览器跨域直连

这套方案能最快落地，而且和你当前代码结构是匹配的。
