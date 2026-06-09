# ERP 系统 2026-06-05 改动总结

生成时间：2026-06-05  
最近更新：2026-06-06  
当前分支：`codex/agent-interfaces`  
统计依据：当前工作树 `git status --short -uall`、当前本地分支日志、`git branch -a --contains HEAD`。暂不统计远端人员提交和 `git log --all` 其他分支记录。

## 总览

按当前本地未提交工作树看，ERP 系统改动主要集中在五条线：

1. 采购 AI / CAI_GOU 能力并入 ERP：新增供应商 AI 派发状态表、消息表、回调接口、前端入口和菜单替换脚本。
2. 启动方式统一：从零散的 Redis/后端/前端 bat，调整为 `start_all` / `stop_all` 统一管理 ERP 与 CAI_GOU 联动服务。
3. 采购查询能力补充：新增 ERP 侧采购查询 Skill 的控制器、VO、服务和方案文档。
4. 前端采购 AI 入口替换：原 AI Chat 入口改为采购 AI 会话，并在首页和路由里对齐新入口。
5. 部署与打包准备：ERP 后端默认从 conda `ruoyi` 改为 uv 管理的 `.venv`，并完成 BAT 一键启动验证和打包前缓存清理。

## 当前工作树未提交改动

以下清单来自 `git status --short -uall`，只统计当前本地工作树未提交内容。

已修改：

| 文件 | 归类 |
| --- | --- |
| `.gitignore` | 忽略规则，保留统一启停脚本并忽略本地产物。 |
| `ruoyi-fastapi-backend/module_ai/service/procurement_ai_adapter.py` | ERP 调用采购 AI 的回调地址、令牌和健康检查。 |
| `ruoyi-fastapi-frontend/src/router/index.js` | 前端采购 AI 会话路由。 |
| `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue` | 旧 AI Chat 页面跳转到采购 AI 会话。 |
| `ruoyi-fastapi-frontend/src/views/ai/procurementConversation/index.vue` | 采购 AI iframe 嵌入页。 |
| `ruoyi-fastapi-frontend/src/views/dashboard/index.vue` | 首页快捷入口改为采购 AI 会话。 |

已删除旧启动入口：

| 文件 |
| --- |
| `0.redis_start.bat` |
| `1.backend_start.bat` |
| `2.frontend_start.bat` |
| `启动前端.bat` |
| `启动后端.bat` |

新增但尚未提交：

| 文件 | 归类 |
| --- | --- |
| `docs/agent_erp_existing_tables_reuse_plan.md` | Agent 合并 ERP 时复用既有表的说明。 |
| `docs/changes/2026-06-05_erp_changes_summary.md` | 本文档。 |
| `docs/deployment/erp_caigou_single_folder_deployment.md` | ERPsystem + CAI_GOU 单文件夹部署文档。 |
| `docs/procurement/purchase_supplier_ai_db_change.md` | 采购供应商 AI 派发表数据库改动说明。 |
| `docs/待执行.md` | 采购查询 Skill 待执行方案。 |
| `ruoyi-fastapi-backend/alembic/versions/20260605_01_purchase_supplier_ai_dispatch.py` | 采购供应商 AI 派发表 Alembic 迁移。 |
| `ruoyi-fastapi-backend/module_admin/controller/procurement_agent_callback_controller.py` | ERP 接收采购 AI 回调接口。 |
| `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_ai_dispatch_do.py` | 采购供应商 AI 派发和消息 DO。 |
| `ruoyi-fastapi-backend/module_admin/service/procurement_agent_callback_service.py` | 采购 AI 回调处理服务。 |
| `ruoyi-fastapi-backend/module_ai/controller/procurement_query_controller.py` | 采购查询 Skill API 控制器。 |
| `ruoyi-fastapi-backend/module_ai/entity/vo/procurement_query_vo.py` | 采购查询请求/响应 VO。 |
| `ruoyi-fastapi-backend/module_ai/service/procurement_query_service.py` | 采购查询服务。 |
| `ruoyi-fastapi-backend/sql/2026-06-05_ai_procurement_conversation_replaces_chat.sql` | 采购 AI 会话菜单替换 SQL。 |
| `ruoyi-fastapi-backend/sql/2026-06-05_purchase_supplier_ai_dispatch.sql` | 采购供应商 AI 派发表建表 SQL。 |
| `ruoyi-fastapi-backend/tests/test_procurement_agent_callback_static.py` | 采购 AI 回调静态校验。 |
| `ruoyi-fastapi-backend/tests/test_purchase_supplier_ai_dispatch_sql.py` | 派发表 SQL 结构校验。 |
| `ruoyi-fastapi-frontend/tests/ai-procurement-chat-replacement.test.mjs` | 前端采购 AI 入口替换校验。 |
| `start_all.bat` | Windows 一键启动入口。 |
| `start_all.ps1` | 统一启动 ERP + CAI_GOU 的 PowerShell 脚本。 |
| `stop_all.bat` | Windows 一键停止入口。 |
| `stop_all.ps1` | 统一停止 ERP + CAI_GOU 的 PowerShell 脚本。 |

### 1. 采购 AI 派发状态表与消息表

新增了 ERP 内部的采购供应商 AI 旁路表，不改原采购主表：

| 文件 | 作用 |
| --- | --- |
| `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_ai_dispatch_do.py` | 新增 `PurchaseSupplierAiDispatch`、`PurchaseSupplierAiMessage` SQLAlchemy 模型。 |
| `ruoyi-fastapi-backend/sql/2026-06-05_purchase_supplier_ai_dispatch.sql` | PostgreSQL 建表和索引脚本。 |
| `ruoyi-fastapi-backend/alembic/versions/20260605_01_purchase_supplier_ai_dispatch.py` | Alembic 迁移，包含 upgrade/downgrade。 |
| `ruoyi-fastapi-backend/tests/test_purchase_supplier_ai_dispatch_sql.py` | 校验 SQL 结构。 |
| `docs/procurement/purchase_supplier_ai_db_change.md` | 数据库改动说明和执行记录。 |
| `docs/agent_erp_existing_tables_reuse_plan.md` | Agent 合并 ERP 时复用原有表的边界说明。 |

核心口径：

- `purchase_supplier_ai_dispatch` 记录某个 ERP 来源单据派发给某个供应商后的生命周期。
- `purchase_supplier_ai_message` 记录派发任务下的消息、回调和事件快照。
- ERP 原有 `partner`、`sys_user`、`purchase_order`、`purchase_request_split_group`、`sys_notice` 等表继续作为主数据和主流程来源。

### 2. 采购 AI 回调进入 ERP

新增 ERP 接收 CAI_GOU/Agent 采购 AI 回调的接口和服务：

| 文件 | 作用 |
| --- | --- |
| `ruoyi-fastapi-backend/module_admin/controller/procurement_agent_callback_controller.py` | 新增 `/api/agent/procurement/*` 回调路由。 |
| `ruoyi-fastapi-backend/module_admin/service/procurement_agent_callback_service.py` | 处理报价、接单、拒单、超时、跟单异常等事件。 |
| `ruoyi-fastapi-backend/tests/test_procurement_agent_callback_static.py` | 静态校验回调路由、令牌、状态回写和启动脚本关键配置。 |

新增接口：

- `POST /api/agent/procurement/quote-results`
- `POST /api/agent/procurement/events`
- `POST /api/agent/procurement/order-acceptance`
- `POST /api/agent/procurement/exceptions`
- `POST /api/agent/procurement/followups`
- `GET /api/agent/procurement/health`

关键行为：

- 使用 `PROCUREMENT_AGENT_CALLBACK_TOKEN` 或 `PROCUREMENT_AI_ADMIN_TOKEN` 校验回调令牌。
- 通过 `external_message_id` / 幂等 key 防重复处理。
- 报价回调会更新拆单组候选供应商报价，并把拆单组推进到待价格确认。
- 接单回调会更新采购订单供应商确认状态。
- 拒单、超时、无供应商接单等事件会更新订单或拆单组异常状态。

### 3. ERP 调用采购 AI 的 callbackUrl 改为真实 ERP 地址

修改文件：

- `ruoyi-fastapi-backend/module_ai/service/procurement_ai_adapter.py`

改动点：

- 新增 `PROCUREMENT_AI_CALLBACK_BASE_URL`，默认 `http://127.0.0.1:9099`。
- 发给采购 AI 的 `callbackUrl` 从 `demo://management-system-procurement-callback` 改为 ERP 的 `/api/agent/procurement/events`。
- 调用采购 AI 时新增 `x-procurement-token`，管理员场景继续带 `x-admin-token`。
- 新增 `health_check()`，供 ERP 侧健康检查采购 AI 后端。

### 4. 前端 AI 入口替换为采购 AI 会话

修改和新增文件：

| 文件 | 作用 |
| --- | --- |
| `ruoyi-fastapi-frontend/src/views/ai/procurementConversation/index.vue` | 新增采购 AI 会话页面，通过 iframe 嵌入 CAI_GOU `/chat?embedded=erp`。 |
| `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue` | 原通用 AI Chat 页面改成自动跳转到采购 AI 会话。 |
| `ruoyi-fastapi-frontend/src/router/index.js` | 新增 `/ai/procurement-conversation` 路由和旧驼峰路径兼容跳转。 |
| `ruoyi-fastapi-frontend/src/views/dashboard/index.vue` | 首页快捷入口从“AI 对话”改为“采购 AI 会话”。 |
| `ruoyi-fastapi-frontend/tests/ai-procurement-chat-replacement.test.mjs` | 静态校验前端入口替换。 |
| `ruoyi-fastapi-backend/sql/2026-06-05_ai_procurement_conversation_replaces_chat.sql` | 新增采购 AI 会话菜单，并隐藏旧 AI Chat / Model / Skill 菜单。 |

前端默认嵌入地址：

```text
VITE_CAIGOU_WEB_URL 或 http://127.0.0.1:19081
```

### 5. 启停脚本统一

新增：

- `start_all.ps1`
- `start_all.bat`
- `stop_all.ps1`
- `stop_all.bat`

删除旧入口：

- `0.redis_start.bat`
- `1.backend_start.bat`
- `2.frontend_start.bat`
- `启动前端.bat`
- `启动后端.bat`

新脚本能力：

- 启动 CAI_GOU Docker 基础设施：`db`、`auth_db`、`redis`。
- 启动 CAI_GOU 后端：`127.0.0.1:19080`。
- 启动 CAI_GOU 前端：`127.0.0.1:19081`。
- 启动 ERP 后端，并用 `/api/agent/procurement/health` 做健康检查。
- 启动 ERP 前端。
- ERP Redis 默认复用 CAI_GOU Docker Redis：`127.0.0.1:19379`，ERP 使用 DB 2。
- 进程 PID 和日志写入 `.runtime`，`stop_all.ps1` 按 pid 文件递归停止进程树。

2026-06-06 补充：

- ERP 后端启动不再依赖 `conda activate ruoyi`。默认使用 `ruoyi-fastapi-backend\.venv`，缺失时由 uv 自动创建并按 `requirements.txt` 安装依赖。
- 如确实需要兼容旧环境，可以在 `.env` 里设置 `PYTHON_ENV` 指向已有 Python/conda 环境；未设置时走 uv。
- CAI_GOU 后端同样补齐清理后的自恢复：缺 `CAI_GOU\.venv` 时自动执行 `python -m uv sync --frozen`，避免 Alembic 迁移落到系统 Python 后报 `No module named alembic`。
- CAI_GOU 前端和 ERP 前端缺 `node_modules` 时，启动脚本会在启动 dev server 前自动执行 `npm install`。
- 启动脚本增加 `PATH/Path` 环境变量归一化，避免 Windows 下 `Start-Process` 因重复环境变量失败。
- ERP 后端启动环境增加 `APP_RELOAD=false`，避免 uvicorn reload 子进程遗留 9099 端口。

`.gitignore` 同步调整：

- 忽略 `.runtime/`。
- 继续忽略普通 `*.bat` / `*.cmd`，但显式保留 `start_all.bat`、`stop_all.bat`。

### 6. 待执行方案文档

新增：

- `docs/待执行.md`

内容是合并 CAI_GOU 后的通用采购查询 Skill 方案：

- 统一接口建议：`POST /api/ai/procurement/query`
- 第一版 intent：`list_orders`、`order_detail`、`list_dispatches`、`dispatch_detail`
- 角色范围：管理员、采购员、供应商、申请人、审批人、仓库/质检
- 关键边界：订单状态看 ERP 原订单表，供应商协同状态看 `purchase_supplier_ai_dispatch`

### 7. 采购查询 Skill 后端接口

新增：

| 文件 | 作用 |
| --- | --- |
| `ruoyi-fastapi-backend/module_ai/controller/procurement_query_controller.py` | 提供 ERP 侧采购查询统一接口。 |
| `ruoyi-fastapi-backend/module_ai/entity/vo/procurement_query_vo.py` | 定义采购查询请求、响应和明细结构。 |
| `ruoyi-fastapi-backend/module_ai/service/procurement_query_service.py` | 根据 intent 查询订单、派发任务和对应详情。 |

当前口径：

- 该能力用于让 Agent/AI 通过统一入口查 ERP 采购业务数据。
- 第一版覆盖列表和详情类查询，不直接修改采购业务状态。
- 采购订单状态仍看 ERP 原订单表，供应商协同状态看 `purchase_supplier_ai_dispatch`。

### 8. 部署文档、uv 启动验证与打包清理

本次补充了双项目单文件夹部署说明，并按新电脑部署口径验证 BAT 启动链路。

| 文件 | 作用 |
| --- | --- |
| `docs/deployment/erp_caigou_single_folder_deployment.md` | 覆盖 ERPsystem 与 CAI_GOU 放在同一父目录后的安装、配置、启动、验证、停止、清理和打包范围。 |
| `start_all.ps1` | ERP 后端默认改为 uv `.venv` 启动，同时保留 `PYTHON_ENV` 兼容入口。 |

实测启动链路：

- 已清理本机 conda 环境 `C:\Users\lutonglin\.conda\envs\ruoyi`。
- 已删除 ERP 后端本地 `.venv`，再通过 `start_all.bat` 重新拉起。
- 启动时 uv 成功重建 `ruoyi-fastapi-backend\.venv` 并安装依赖。
- 针对清理后 CAI_GOU Alembic 报 `No module named alembic` 的问题，已修复 `start_all.ps1`，让 CAI_GOU 缺 `.venv` 时自动走 uv sync。
- 两个前端缺 `node_modules` 时已验证会自动 `npm install` 后继续启动。
- CAI_GOU `/health` 返回 HTTP 200。
- ERP 采购桥接 `/api/agent/procurement/health` 返回 HTTP 200，业务响应 `code=200`、`success=true`。
- ERP 前端、CAI_GOU 前端均可访问。

打包前清理范围：

- ERPsystem 已清理 `.runtime`、ERP 后端 `.venv`、Python 缓存、ruff 缓存、ERP 前端 `node_modules`、`dist`、空 `vf_admin` 目录。
- CAI_GOU 已清理 `.venv`、`.runtime`、`logs`、本地工具目录、前端 `node_modules`、`.next`、诊断/复现输出、Python 缓存、空 `vf_admin` 目录。
- 清理完成后，80、9099、19080、19081、19379、19432、19433 等核心端口未再监听，CAI_GOU compose 容器未运行。

打包时仍需注意：

- `D:\lutonglin\Desktop\CAI_GOU\.pytest_cache` 因本机 ACL 拒绝删除，体积很小，打包时直接排除。
- `input`、`output`、`律师修订框架合同` 等属于已跟踪的样例/业务资料目录，本次未删除；如只做部署包，建议按实际交付需要决定是否排除，其中 `output` 目录体积较大。

## 当前本地分支提交状态

当前本地分支：`codex/agent-interfaces`。

结论：本地新开的当前分支已经有提交。当前 HEAD 是：

| 提交 | 时间 | 作者 | 主题 | 说明 |
| --- | --- | --- | --- | --- |
| `b7039d6` | 2026-06-05 11:04 | lutonglin | 本地化 | 当前 HEAD，只被本地 `codex/agent-interfaces` 引用；本地未配置 upstream。 |

当前分支日志里还能看到以下 lutonglin 提交，与本地 Redis/启动脚本调整有关：

| 提交 | 时间 | 作者 | 主题 |
| --- | --- | --- | --- |
| `b7c1407` | 2026-06-05 10:48 | lutonglin | redis |
| `e33bd8b` | 2026-06-05 08:45 | lutonglin | redis |

本节只回答当前本地分支是否已有提交；不再展开 `git log --all` 里其他远端人员或其他分支的提交。当前仍未提交的工作树改动，以本文“当前工作树未提交改动”清单为准。

## 验证状态

已有变更文档记录：

- `2026-06-05_purchase_supplier_ai_dispatch.sql` 已执行到 `.env.dev` 指向的 PostgreSQL。
- 已确认 `purchase_supplier_ai_dispatch`、`purchase_supplier_ai_message` 两张表和相关索引存在。
- `purchase_supplier_ai_dispatch_do.py` 与 Alembic 迁移通过 Python 语法编译。
- `tests/test_purchase_supplier_ai_dispatch_sql.py` 使用 `unittest` 跑通。

2026-06-06 追加验证：

- 已实际删除 conda `ruoyi` 环境和 ERP 后端 `.venv` 后，通过 `start_all.bat` 走 uv 重新拉起整套服务。
- 已验证 CAI_GOU 健康检查、ERP 采购桥接健康检查、ERP/CAI_GOU 前端访问。
- 打包清理后已确认核心业务端口不再监听，CAI_GOU compose 容器不在运行。
- 发现并修复清理后 CAI_GOU `.venv` 缺失导致的 `No module named alembic` 问题；修复后重新执行 `start_all.bat` 返回成功。
- 修复后再次验证：CAI_GOU `/health` HTTP 200，ERP 采购桥 HTTP 200 且 `success=true`，CAI_GOU 前端 `/chat` HTTP 200，ERP 前端 HTTP 200。

## 后续需要注意

1. 生产环境必须显式配置 `PROCUREMENT_AGENT_CALLBACK_TOKEN` / `PROCUREMENT_AI_ADMIN_TOKEN`，不能使用默认 `change-me`。
2. ERP 回调地址要按部署环境设置 `PROCUREMENT_AI_CALLBACK_BASE_URL`，否则采购 AI 仍会回调本机默认地址。
3. 前端嵌入 CAI_GOU 需要确认 `VITE_CAIGOU_WEB_URL` 指向真实可访问地址。
4. Alembic 迁移文件当前是新增分支迁移，正式并入主迁移链时需要确认 `down_revision`。
5. 旧 AI Chat / Model / Skill 菜单被 SQL 隐藏后，若仍有用户依赖通用 AI 对话，需要另行确认替代入口。
6. 新电脑部署不再要求创建 conda `ruoyi` 环境，但需要准备 Python、uv、Node/npm、Docker Desktop。
7. 打包压缩包时不要包含 `.venv`、`node_modules`、`.runtime`、日志、`.next`、`dist`、`.pytest_cache` 等本地产物。
8. 如果启动时 9099 端口仍显示旧 conda 或旧 Python 进程，先执行 `stop_all.ps1`，确认端口释放后再启动。
9. `input`、`output`、`律师修订框架合同` 等样例/业务资料是否随部署包交付，需要在正式压缩前确认。
