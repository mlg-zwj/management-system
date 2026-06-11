# CAI_GOU 系统测试经验和避坑记录

日期：2026-06-08

## 1. 先确认你测的是哪一层

CAI_GOU 和 ERP 联动测试至少有四层，不要混在一起下结论：

| 层级 | 目标 | 常用方式 | 能证明什么 |
|---|---|---|---|
| 单元测试 | 某个 service、skill、状态机分支正确 | `pytest` | 代码逻辑和边界条件正确 |
| 接口级闭环 | router、鉴权、service、数据库、outbox 能串起来 | `httpx.ASGITransport(app=app)` 或真实 HTTP | CAI_GOU 后端链路能跑通 |
| 浏览器验收 | 前端任务卡、按钮、刷新重放体验正确 | `19081` 页面实际操作 | 用户能顺畅使用 |
| ERP 权威验收 | ERP 主库状态、角色、站点、供应商绑定正确 | ERP token + ERP 查询接口或日志 | ERP 真实业务落库成功 |

结论要写清楚是哪一层。比如“CAI_GOU 接口级闭环通过”不等于“ERP 内部全部业务表已验收通过”。

## 2. 服务端口先验，不要凭感觉

验证真实页面和真实会话时使用固定端口：

- CAI_GOU 后端：`http://127.0.0.1:19080`
- CAI_GOU 前端：`http://localhost:19081`
- ERP 本地后端实测过直连：`http://127.0.0.1:9099`

常用检查：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:19080/health' -TimeoutSec 3
Invoke-RestMethod -Uri 'http://127.0.0.1:9099/api/agent/procurement/health' -Headers @{ 'x-admin-token'='change-me' } -TimeoutSec 3
```

注意：

- `19080` 没有进程时，不要误判业务失败。
- ERP health 可能会反查 CAI_GOU；如果返回“采购 AI 服务不可用 / All connection attempts failed”，通常说明 ERP 到 CAI_GOU 的回连不可用，不一定代表 ERP 自身完全没启动。
- ERP 直连本地 `9099` 时，路径可能不带 `/dev-api`；前端代理和部署环境再另行确认。

## 3. 后端进程不稳定时，用 ASGITransport 做接口级实测

当 `uvicorn` 后台进程没有驻留，或者 shell 结束导致后端退出，可以用 in-process FastAPI 测试：

```python
import httpx
from backend.app.main import app

transport = httpx.ASGITransport(app=app)
async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
    response = await client.get("/health")
```

这不是 mock。它会经过真实 router、依赖、鉴权、service、数据库和 outbox 逻辑。

适用：

- 后端接口闭环。
- 角色鉴权。
- 数据库状态和 outbox 验证。

不适用：

- 浏览器 UI。
- SSE 前端实时渲染。
- 跨服务真实网络连接。

## 4. 环境变量必须在 import app 前设置

采购闭环脚本里，涉及配置的环境变量要在 `from backend.app.main import app` 前设置，否则 `get_settings()` 可能已经缓存旧值。

常用配置：

```python
import os

os.environ["ADMIN_TOKEN"] = "change-me"
os.environ["PROCUREMENT_TOKEN"] = "change-me"
os.environ["PROCUREMENT_BASE_URL"] = "http://127.0.0.1:9099"
os.environ["PROCUREMENT_CALLBACK_QUOTE_PATH"] = "/api/agent/procurement/quote-results"
os.environ["PROCUREMENT_CALLBACK_ACCEPTANCE_PATH"] = "/api/agent/procurement/order-acceptance"
os.environ["PROCUREMENT_CALLBACK_EXCEPTION_PATH"] = "/api/agent/procurement/exceptions"
os.environ["PROCUREMENT_CALLBACK_FOLLOWUP_PATH"] = "/api/agent/procurement/followups"
os.environ["PROCUREMENT_WORKER_ENABLED"] = "false"

from backend.app.main import app
```

## 5. 注册测试账号要注意手机号格式

`POST /api/auth/register` 要求手机号匹配：

```text
^1[3-9]\d{9}$
```

踩过的坑：

- 用时间戳直接拼手机号容易生成 12 或 13 位，接口返回 `422`。
- 临时测试账号注册后默认是 `user`，不是采购员或供应商。

建议流程：

1. 注册采购员和供应商。
2. 用 `PATCH /api/auth/users/{id}` 设置角色。
3. 重新登录刷新 token 和 user role。

角色设置接口需要：

```http
x-admin-token: change-me
```

## 6. ERP 登录和 token 测试注意点

本地 ERP 登录曾遇到验证码开启。实测过的开发环境绕过方式：

- 请求 `/login` 时带 `Referer: http://127.0.0.1:9099/docs`。
- 表单体类似：`username=admin&password=admin123&grant_type=password`。

拿到 token 后先测：

```http
GET /getInfo
Authorization: Bearer <ERP token>
```

不要只看 CAI_GOU 本地 `admin/buyer/supplier/user`。真实联动里，ERP token 的 `roleKeys / partnerId / dept / site / permissions` 才是角色权威。

## 7. PowerShell 中文 JSON 乱码不要误判为数据坏了

PowerShell 直接输出中文 JSON 时，终端可能显示问号或乱码。判断数据是否损坏要优先看：

- 数据库原始 JSON。
- 浏览器页面。
- UTF-8 解码后的日志。
- 用英文测试 payload 排除显示层干扰。

这次闭环回归脚本为了避免干扰，测试物料和供应商名用了英文编码。

## 8. 采购闭环必须保持两阶段

采购链路中“报价”和“正式接单”必须分开：

1. 询价阶段：`businessStage=quote`，`requiresPrice=true`，供应商提交报价。
2. ERP award 后：`businessStage=purchase`，`requiresPrice=false`，供应商确认是否正式接单。

不要把供应商报价当成正式接单。

实测时发现过一个混淆风险：ERP award 后复用同一个 supplier assignment，但旧报价 `reply/repliedAt` 残留。已修正为 award 进入正式接单时清空旧回复。

以后看到正式接单任务时应确认：

```json
{
  "businessStage": "purchase",
  "requiresPrice": false,
  "reply": null,
  "repliedAt": null
}
```

供应商正式接单后才应该出现新的接单 reply。

## 9. 不要假设接口返回结构，先看真实 response

踩过的坑：

- `POST /api/external/procurement-orders` 返回不是顶层订单，而是：

```json
{
  "created": true,
  "order": {},
  "assignments": []
}
```

- `order_supplier_payload` 的 `businessStage / requiresPrice` 在 `payload` 内，不是顶层字段。

测试脚本筛选供应商任务时要兼容：

```python
def stage_of(item):
    payload = item.get("payload") if isinstance(item, dict) else {}
    return item.get("businessStage") or (payload or {}).get("businessStage")
```

## 10. outbox 要查三件事

只看到业务接口返回 200 不够。要查 `external_callback_outbox`：

| 字段 | 意义 |
|---|---|
| `event_type` | 是否生成了正确事件 |
| `callback_path` | 是否投到预期 ERP 接口 |
| `status/attempts/last_error` | 是否发送成功或进入重试 |

本次闭环预期至少有：

- `quote_results_submitted`
- `supplier_order_accepted`
- `supplier_followup_exception`

如果 `PROCUREMENT_BASE_URL` 或 callback path 未配置，outbox 不会丢，但会延期或失败重试。

## 11. 权限测试要做反向操作

正向跑通不等于角色没串。每次涉及角色边界，至少做两个反向测试：

| 反向操作 | 预期 |
|---|---|
| 采购员访问供应商任务接口 | `403` |
| 供应商提交报价结果给 ERP | `403` |

本次实测结果：

```text
GET /api/procurement/supplier-orders as buyer -> 403
POST /api/procurement/purchase-orders/{id}/submit-quotes as supplier -> 403
```

## 12. 富消息和任务卡测试要做三段验收

涉及前端对话、富文本、reasoning、metrics、ui_actions、interaction 时，不要只测实时显示：

1. 发送消息后实时显示正确。
2. 刷新浏览器后仍正确。
3. 重启后端和前端后，重新打开同一会话仍正确。

关键接口：

```text
GET /api/sessions/{session_id}/events/snapshot
GET /api/sessions/{session_id}
```

`session_events.payload` 是主日志；不能只依赖前端内存拼装。

## 13. 推荐测试顺序

采购闭环改动后建议按这个顺序测：

1. `pytest` 跑服务层、query skill、action skill。
2. 用 ASGITransport 跑接口级闭环，查订单、assignment、followup、exception、outbox。
3. 做角色反向 403 测试。
4. 启动 `19080/19081` 做浏览器任务卡测试。
5. 用 ERP token 测 `/getInfo` 和 `/api/agent/procurement/actions/*`。
6. 最后用 ERP 查询接口或日志确认 ERP 主库业务状态。

## 14. 命令执行易失效点

这几类问题不是业务失败，而是 AI 或人工在本地执行命令时容易把命令写成不适合当前环境的形式。

### 14.1 PowerShell 和 Bash 语法不要混用

当前本地 shell 是 PowerShell。不要直接照搬 Bash 写法，例如：

- `export FOO=bar`
- `source .venv/bin/activate`
- `python <<'PY'`
- `rm -rf ...`

PowerShell 推荐写法：

```powershell
$env:FOO = "bar"
.\.venv\Scripts\python.exe -m pytest tests\test_procurement_orders_service.py -q
```

需要执行多行 Python 时，用 PowerShell here-string 管道：

```powershell
@'
print("hello")
'@ | .\.venv\Scripts\python.exe -
```

如果必须使用 curl 的原生命令行语义，优先写 `curl.exe`；PowerShell 里的 `curl` 可能是 `Invoke-WebRequest` 别名，参数行为不完全一样。

### 14.2 前端命令要在 frontend 目录下跑

`package.json`、`tsconfig` 和 `node_modules` 都在 `frontend` 下。类型检查、Next dev、Playwright 前端命令优先指定工作目录或先进入目录：

```powershell
Set-Location frontend
npx tsc --noEmit --incremental false
npm run dev -- -H 0.0.0.0 -p 19081
```

不要在仓库根目录直接跑前端 `npx tsc` 后，把找不到配置或依赖误判成代码坏了。

### 14.3 后端命令优先用项目 .venv

本项目有时会遇到 `uv` 缓存或权限问题。后端迁移、测试、启动优先使用项目虚拟环境：

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m pytest tests\test_procurement_orders_service.py -q
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 19080
```

如果确实要用 `uv`，先确认缓存目录和权限正常；不要因为 `uv` 自身失败就判断业务测试失败。

### 14.4 Codex 工具调用不要额外加审批或沙箱参数

当前本地工作区是直接可读写的 Codex 环境。执行普通命令时不要额外传审批、提权或沙箱覆盖参数；这些参数可能被当前策略拒绝，导致命令还没执行就失败。

遇到命令失败时先区分：

- 命令没有执行：通常是 shell 语法、工作目录、权限/策略或工具参数问题。
- 命令执行后失败：再看测试报错、接口状态、日志和数据库。

### 14.5 用工作目录代替长串 cd

命令需要在子目录运行时，优先用调用工具的 `workdir` 或 PowerShell 的 `Set-Location`，少写长串目录切换和拼接命令。这样可以减少路径转义、空格、当前目录不一致导致的失败。

## 15. 常用测试命令

后端关键测试：

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_procurement_orders_service.py tests\test_procurement_query_skill.py tests\test_procurement_action_skills.py -q
```

健康检查：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:19080/health' -TimeoutSec 3
```

前端类型检查：

```powershell
Set-Location frontend
npx tsc --noEmit --incremental false
```

端到端实测记录参考：

- [采购 Agent 询价、下单、跟单闭环实测记录](2026-06-08-procurement-live-flow-test-result.md)

## 16. 写结论时的原则

测试结论要避免模糊表达：

- 不要说“应该能跑”，要给订单 ID、状态、outbox event。
- 不要说“ERP 已闭环”，除非 ERP 主库状态也查过。
- 不要把“接口级闭环”说成“浏览器体验已验收”。
- 不要把“CAI_GOU 本地角色”说成“ERP 11 角色已完成”。

推荐写法：

```text
CAI_GOU 接口级闭环已通过：订单 X 从 quote_collecting 推进到 accepted，outbox 事件 A/B/C 均 sent。
ERP 内部业务表状态仍需用 ERP 查询接口或日志复核。
```
