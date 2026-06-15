# account_permission_query

读取当前 ERP 登录账号的角色、菜单和权限，用于诊断某个功能为什么可用或不可用。该 skill 也可以为管理员准备 ERP 权限变更预览，但工具路由阶段不能直接写入 ERP。

## 何时调用

- 用户询问当前账号、角色、菜单、权限或授权范围。
- 用户询问为什么不能使用仓库查询、零件状态查询、采购审批等 AI 功能。
- 用户要求给某个 ERP 用户分配已有角色。
- 用户要求修改某个已有 ERP 角色的菜单权限。

## 写入边界

- `intent=diagnose`：只读诊断，不写 ERP。
- `intent=assign_user_roles`：只生成“用户角色分配”确认卡片，不直接写 ERP。
- `intent=update_role_menus`：只生成“角色菜单权限”确认卡片，不直接写 ERP。
- 只有前端提交确认动作后，后端才允许调用 ERP 写接口。
- 写入必须使用当前 ERP 登录 token，并由 ERP 原有权限体系最终鉴权。
- 写入范围只包含：给用户分配已有角色、修改已有角色菜单权限；不创建或删除用户、角色、菜单。
- 修改前后都要读取 ERP 当前状态；如果确认时状态已变化，停止写入，要求重新确认。

## 工具示例

```json
{
  "name": "account_permission_query",
  "arguments": {
    "intent": "diagnose",
    "question": "为什么我不能查仓库库存"
  }
}
```

```json
{
  "name": "account_permission_query",
  "arguments": {
    "intent": "assign_user_roles",
    "targetUserId": 12,
    "roleIds": [2, 5],
    "question": "给用户 12 分配角色 2 和 5"
  }
}
```
