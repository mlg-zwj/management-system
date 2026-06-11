# ERP 数据库权威和 CAI_GOU 内嵌边界确认

日期：2026-06-09

## 背景

联调时再次确认：CAI_GOU 是深度内嵌进 ERP 系统的采购 AI 协同层，不是独立门户。正式使用中，用户账号、手机号、邮箱、部门、角色、供应商身份和业务权限都以 ERP 数据库为核心和权威来源。

## 决定的方法

在长期项目架构说明书中明确边界：

1. ERP 数据库负责登录验证、账户管理、组织部门、角色权限、供应商身份和采购主业务数据。
2. CAI_GOU 本地数据库只保存 Agent 协同运行数据，例如会话、事件、任务卡快照、任务投影和 outbox。
3. CAI_GOU 本地账号体系只保留为开发、调试、历史兼容和无 ERP 环境时的临时验收入口。
4. 正式身份判断必须优先使用 ERP token，通过 ERP `/getInfo` 获取 `roleKeys / partnerId / permissions / dept / site`。

## 改动范围

- `docs/reference/PROJECT_FLOW_ARCHITECTURE.md`
- `docs/README.md`
- `docs/events/README.md`

## 后续约束

- 回答“谁是超级管理员”“供应商是谁”“账号属于哪个部门”时，优先查 ERP 身份上下文，不再以 CAI_GOU 本地账号为准。
- 新增任务卡、角色路由或权限判断时，必须说明 ERP 字段来源和 CAI_GOU 本地缓存/投影边界。
- 本地测试账号可以继续用于 dev 环境，但不能写成正式业务验收账号。
