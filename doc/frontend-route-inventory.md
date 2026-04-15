# 前端路由总览

- 项目：`ruoyi-fastapi-frontend`
- 路由入口：`src/router/index.js`
- 动态菜单入口：`src/store/modules/permission.js`
- 后端菜单接口：`GET /dev-api/getRouters`

## 路由来源

前端路由一共分 3 类：

1. `constantRoutes`
   说明：固定路由，应用启动时直接注册。
2. `dynamicRoutes`
   说明：前端本地定义的权限路由，通常用于详情页、授权页、编辑页等隐藏页面。
3. 后端下发菜单路由
   说明：登录后调用 `/getRouters` 获取菜单树，再由 `permission store` 转换成 Vue Router 路由并动态注入。

## 导航守卫

- 文件：`ruoyi-fastapi-frontend/src/permission.js`
- 白名单：`/login`、`/register`
- 未登录访问非白名单页面时：跳转到 `/login?redirect=目标地址`
- 已登录但尚未加载角色/菜单时：
  - 先调用 `useUserStore().getInfo()`
  - 再调用 `usePermissionStore().generateRoutes()`
  - 最后执行 `router.addRoute(route)` 动态注入可访问路由

## 固定路由 `constantRoutes`

来源文件：`ruoyi-fastapi-frontend/src/router/index.js`

| 类型 | 完整路径 | 组件 | Name | 隐藏 | 备注 |
| --- | --- | --- | --- | --- | --- |
| 常量 | `/redirect/:path(.*)` | `@/views/redirect/index.vue` | - | 是 | 重定向页，父级为 `Layout` |
| 常量 | `/login` | `@/views/login` | - | 是 | 登录页 |
| 常量 | `/register` | `@/views/register` | - | 是 | 注册页 |
| 常量 | `/:pathMatch(.*)*` | `@/views/error/404` | - | 是 | 404 页面 |
| 常量 | `/401` | `@/views/error/401` | - | 是 | 401 页面 |
| 常量 | `/index` | `@/views/dashboard/index` | `Index` | 否 | 首页，`title=首页`，`icon=dashboard`，`affix=true` |
| 常量 | `/user/profile/:activeTab?` | `@/views/system/user/profile/index` | `Profile` | 是 | 个人中心，父级为 `Layout` |

## 前端补充动态路由 `dynamicRoutes`

来源文件：`ruoyi-fastapi-frontend/src/router/index.js`

这些路由不是后端菜单直接下发的，而是前端本地预置后，再根据 `permissions` 过滤并注入。

| 类型 | 完整路径 | 组件 | Name | 权限 | 隐藏 | 备注 |
| --- | --- | --- | --- | --- | --- | --- |
| 本地动态 | `/system/user-auth/role/:userId(\d+)` | `@/views/system/user/authRole` | `AuthRole` | `system:user:edit` | 是 | 分配角色，`activeMenu=/system/user` |
| 本地动态 | `/system/role-auth/user/:roleId(\d+)` | `@/views/system/role/authUser` | `AuthUser` | `system:role:edit` | 是 | 分配用户，`activeMenu=/system/role` |
| 本地动态 | `/system/dict-data/index/:dictId(\d+)` | `@/views/system/dict/data` | `Data` | `system:dict:list` | 是 | 字典数据，`activeMenu=/system/dict` |
| 本地动态 | `/monitor/job-log/index/:jobId(\d+)` | `@/views/monitor/job/log` | `JobLog` | `monitor:job:list` | 是 | 调度日志，`activeMenu=/monitor/job` |
| 本地动态 | `/tool/gen-edit/index/:tableId(\d+)` | `@/views/tool/gen/editTable` | `GenEdit` | `tool:gen:edit` | 是 | 修改生成配置，`activeMenu=/tool/gen` |
| 本地动态 | `/system/mold-detail/index/:moldId(\d+)` | `@/views/system/mold/detail` | `MoldDetail` | `system:mold:query` | 是 | 模具详情，`activeMenu=/system/mold` |
| 本地动态 | `/system/part-detail/index/:partId(\d+)` | `@/views/system/part/detail` | `PartDetail` | `system:part:query` | 是 | 零件详情，`activeMenu=/system/part` |
| 本地动态 | `/system/bom/index` | `@/views/system/bom/index` | `Bom` | `system:bom:list` | 否 | BOM 管理页，`icon=tree` |
| 本地动态 | `/system/project-detail/index/:projectId(\d+)` | `@/views/system/project/detail` | `ProjectDetail` | `system:project:query` | 是 | 项目详情，`activeMenu=/data/project` |
| 本地动态 | `/system/contract-detail/index/:contractId(\d+)` | `@/views/system/contract/detail` | `ContractDetail` | `system:contract:query` | 是 | 合同详情，`activeMenu=/system/contract` |

## 后端下发菜单路由

### 路由接口

- 文件：`ruoyi-fastapi-frontend/src/api/menu.js`
- 接口：`GET /dev-api/getRouters`
- 作用：获取当前登录用户可见的菜单树和页面路由配置

### 转换流程

- 文件：`ruoyi-fastapi-frontend/src/store/modules/permission.js`
- `generateRoutes()` 会调用 `getRouters()`
- 后端返回的菜单树会被 `filterAsyncRouter()` 转成真正的 Vue Router 配置
- 转换时支持以下特殊组件名：
  - `Layout`
  - `ParentView`
  - `InnerLink`
- 其他页面组件通过 `loadView(view)` 从 `views/**/*.vue` 中动态匹配加载

### 注入结果

- `sidebarRouters`
  说明：左侧菜单使用，包含 `constantRoutes + sidebarRoutes`
- `topbarRouters`
  说明：顶部菜单使用
- `routes`
  说明：最终可访问路由

## 关键文件

- `ruoyi-fastapi-frontend/src/router/index.js`
- `ruoyi-fastapi-frontend/src/permission.js`
- `ruoyi-fastapi-frontend/src/store/modules/permission.js`
- `ruoyi-fastapi-frontend/src/api/menu.js`

## 备注

- 当前文档主要覆盖前端代码中“可直接看到”的静态路由和本地动态路由。
- 业务菜单页的大部分主路由并不硬编码在前端，而是由后端 `/getRouters` 按用户权限动态返回。
- 如果要继续补全“所有业务页面路由”，下一步应结合后端菜单数据或数据库 `sys_menu` 一起生成一份“前后端菜单路由映射表”。
