# ERP 内嵌与新窗口会话身份一致性修复

## 背景

ERP 系统内嵌 CAI_GOU 对话时，用户期望看到的是当前 ERP 角色对应的会话和角色入口。但从内嵌页面进入会话或新窗口打开后，页面可能显示为另一套会话视角。

现场排查后确认：前端原先主要把 ERP token 和 embedded 标记放在 `sessionStorage`。新窗口不会稳定继承当前窗口的 `sessionStorage`，导致新窗口请求后端时可能退回 CAI_GOU 本地登录态，进而出现角色、常驻会话和内部嵌入显示不一致。

## 改动目标

- ERP 内嵌页、刷新页、新窗口页使用同一个 ERP 当前角色身份。
- 会话页、首页默认跳转、侧边栏历史会话和二级导航跳转时保留 ERP 嵌入上下文。
- 不把 ERP token 放进 URL，避免凭据进入地址栏和浏览器历史。

## 实施方案

1. 在 `frontend/src/lib/auth.ts` 中增强 ERP 嵌入身份保存：
   - `ERP_TOKEN_KEY` 同步写入 `sessionStorage` 和同源 `localStorage`。
   - `EMBEDDED_HOST_KEY` 同步写入 `sessionStorage` 和同源 `localStorage`。
   - `readEmbeddedHost()` 能从 URL、sessionStorage、localStorage 和已存在 ERP token 判断当前是否处于 ERP 嵌入上下文。

2. 新增 `withEmbeddedErpParams(path)`：
   - 非 ERP 嵌入场景原样返回路径。
   - ERP 嵌入场景只追加 `embedded=erp`。
   - ERP token 仍通过同源存储跨窗口读取，不写入 URL。

3. 统一前端跳转：
   - `frontend/src/app/chat/page.tsx`：新建会话、供应商异常会话、供应商常驻会话、采购/角色常驻会话跳转保留嵌入上下文。
   - `frontend/src/app/page.tsx`：默认进入最近会话或新对话时保留嵌入上下文。
   - `frontend/src/components/AppSidebar.tsx`：侧边栏菜单、历史会话、删除后返回、设置入口保留嵌入上下文。
   - `frontend/src/components/SessionNav.tsx`：会话二级导航保留嵌入上下文。
   - `frontend/src/components/AppShell.tsx`：已登录重定向到首页时复用嵌入路径封装。

## 涉及范围

- `frontend/src/lib/auth.ts`
- `frontend/src/app/chat/page.tsx`
- `frontend/src/app/page.tsx`
- `frontend/src/components/AppSidebar.tsx`
- `frontend/src/components/SessionNav.tsx`
- `frontend/src/components/AppShell.tsx`

## 验证

已执行：

```powershell
cd D:\lutonglin\Desktop\CAI_GOU\frontend
npm run typecheck -- --incremental false
```

结果：通过。

## 结论

本次修复后，同源新窗口能够读取 ERP token，并通过 `embedded=erp` 标记维持 ERP 嵌入模式。后端请求继续优先携带 `x-procurement-token`，因此新窗口与 ERP 内嵌页会使用同一个 ERP 角色身份和对应会话视角。
