# Docker PostgreSQL ERP SQL 导入记录

日期：2026-06-17
文档状态：历史记录

## 背景

实施多运行时收敛方案第 2 阶段时，需要把新的 Docker PostgreSQL 作为本地开发数据库，并使用当前 ERP SQL 文件填充 `erp` 数据库。

## 决定

继续使用根目录 `docker-compose.dev.yml` 启动统一 PostgreSQL/Redis：

- PostgreSQL：`erpsystem-dev-postgres-1`，宿主端口 `15432`。
- Redis：`erpsystem-dev-redis-1`，宿主端口 `16379`。
- ERP 主库：`erp`。
- Agent 业务库：`agent`。
- Agent 认证库：`agent_auth`。

SQL 文件 `D:\lutonglin\Downloads\模具260617.sql` 只保留在本机，不复制进仓库。

## 改动范围

- 使用 `scripts/import_erp_postgres_dump.ps1` 作为 ERP SQL 导入入口。
- 更新 `docs/部署启动/2026-06-17_多运行时收敛计划.md` 的第 2 阶段执行状态。
- 更新 `docs/部署启动/2026-06-17_运行目录Git跟踪与本地保留策略.md` 的当前本机数据库填充结果。

## 验证

当前验证结果：

| 项目 | 结果 |
| --- | --- |
| SQL 文件 public 表定义数 | 271 |
| `erp` public 表数 | 271 |
| `sys_user` | 34 |
| `sys_menu` | 534 |
| `sys_role` | 13 |
| `purchase_order` | 15 |
| `purchase_order_detail` | 228 |
| `material_batch` | 16 |
| `agent` public 表数 | 13 |
| `agent_auth` public 表数 | 1 |

说明：本次验证时 `erp` 库已经有 271 张 public 表，因此没有执行覆盖式 `-Force` 重新导入，避免破坏当前本机运行数据。

## 后续

- 继续补充 ERP 主库、Agent 投影库和 Agent 认证库的表级权威说明。
- 继续收敛根级配置生成，减少服务内 `.env` 双写。
