# ERP 角色常驻 AI 会话修复说明

日期：2026-06-09

## 问题

ERP「AI 管理」下的角色 AI 会话入口需要按业务角色展示。管理员不是单独业务会话角色，而是管理视角：可以查看和进入全部角色 AI 会话。

## 决定的方法

ERP 不拆多套对话实现，仍然复用同一个 `ai/procurementConversation/index.vue` iframe 页面。区别只放在菜单入口和 URL 参数上：

- ERP 菜单按 9 个业务角色生成子页面。
- 子页面自动把 `roleResident`、`roleTitle`、`roleLabel` 传给 CAI_GOU。
- iframe 内嵌页和“新窗口打开”使用同一套参数拼接逻辑，保证角色一致。
- 管理员默认绑定 8 个非供应商角色入口；普通角色只绑定自己的入口。
- 供应商常驻角色入口保留给供应商登录账号，避免供应商登录后没有对话界面。

当前 9 个业务角色：

- 设计人员：`design_user`
- 设计主管：`design_manager`
- 采购人员：`purchase_user`
- 采购主管：`purchase_manager`
- 仓库人员：`warehouse_user`
- 排产人员：`production_planner`
- 供应商：`supplier`
- 加工方：`processor`
- 品质人员：`quality_user`

## 改动范围

文件：`ruoyi-fastapi-frontend/src/router/index.js`

- 保留旧入口 `/ai/procurement-conversation`。
- 新增角色路径入口 `/ai/procurement-conversation/:roleResident`。

文件：`ruoyi-fastapi-frontend/src/views/ai/procurementConversation/index.vue`

- 支持图中 9 个业务角色 key。
- 从 route query、route params、path 最后一段识别角色。
- iframe 地址和新窗口地址统一追加角色参数。
- 保留必要旧别名兼容，例如 `buyer`、`design_approver`、`warehouse`。

文件：`ruoyi-fastapi-backend/sql/2026-06-09_ai_role_resident_conversation_menus.sql`

- 新增/更新 9 个业务角色 AI 子菜单。
- 对同一 `roleResident` 的历史重复菜单只保留一条，其余停用并在重新绑定角色时排除。
- 给 admin 绑定 8 个非供应商子菜单，避免管理端出现供应商常驻入口。
- 非 admin 角色只绑定自己的 AI 子菜单。
- 隐藏并解绑旧单一入口以及不在本版 9 角色范围内的旧入口。

文件：`ruoyi-fastapi-frontend/src/store/modules/permission.js`

- 在后端路由进入前端菜单前，按采购 AI 会话角色去重，作为旧库残留的显示兜底。

CAI_GOU 配套：

- 后端角色映射收敛为 9 个业务角色。
- 前端管理员角色入口收敛为 8 个非供应商角色，供应商角色入口保留给供应商账号。
- AI system prompt 增加 9 个角色职责上下文。
- 供应商也支持作为 ERP 菜单角色入口；供应商本人原有专属常驻会话逻辑保留。

## 本地执行结果

已在当前 ERP `.env.dev` 指向的 PostgreSQL 执行过旧版 9 角色菜单 SQL；重新执行本 SQL 后应确认：

- 可见启用的 ERP 角色 AI 子菜单数量：9。
- 超级管理员绑定 8 个非供应商 AI 子菜单。
- 9 个普通业务角色各绑定 1 个自己的 AI 子菜单。
- 供应商账号登录后能看到供应商 AI 对话入口。

验收时重新登录 ERP 或强刷菜单后，管理员应能在「AI 管理」下看到 8 个非供应商角色 AI 会话；供应商登录后应能看到供应商 AI 会话入口。任一入口的 iframe 和新窗口 URL 都应带对应 `roleResident`。
