# management-system Agent交互式第一阶段开发说明

## 1. 文档目的

本文说明本次“Agent 交互式请求”第一阶段开发的实际落地内容，重点回答以下问题：

1. 这一阶段实现了哪些能力
2. 前后端分别改了什么
3. 当前能力边界是什么
4. 后续第二阶段应如何继续推进

本文对应的目标不是完整的“用户反馈回传 runtime 并继续推理执行”闭环，而是先把聊天页从纯文本 + `uiActions` 升级为真正可承载结构化交互卡片的工作台。

## 2. 本阶段目标

结合前期设计文档，本阶段聚焦“交互底座”建设，目标是：

1. 聊天消息支持标准化 `interaction` 结构
2. 前端支持 `approval / form / select / preview` 四类交互卡片渲染
3. 后端能把一部分现有合同/实体动作自动映射成交互卡片
4. 交互卡片按钮可以复用现有页面跳转、弹窗预览、直接提交能力
5. 保持对原有 `uiActions` 的兼容

## 3. 本次实现内容

### 3.1 后端

本次在 AI 聊天后端增加了 `interaction` 消息能力：

1. `ChatMessageModel` 新增 `interaction` 字段
2. `AiChatService` 在流式返回阶段新增 `interaction` 事件输出
3. `AiChatService` 在消息落库时把 `interaction` 一并持久化到消息 metrics 中
4. 会话详情接口在读取历史消息时，支持回填 `interaction`
5. 顺带修复了 `uiActions / ui_actions` 读写 key 不一致导致的新旧消息兼容问题

### 3.2 交互映射器

新增了后端交互映射器：

- `ruoyi-fastapi-backend/module_ai/service/interaction_runtime/interaction_builder.py`

它负责把现有 `uiActions` 自动转换为第一阶段可用的 `interaction`：

1. `entity_delete_preview` -> `approval`
2. `entity_create_preview` -> `form`
3. `entity_update_preview` -> `preview`
4. `workflow_contract_export` -> `select`
5. `workflow_contract_pdf_import / workflow_contract_excel_import` -> `approval`

这意味着现有合同模块和实体运行时不需要整体推倒重做，就可以先接入一层结构化交互。

### 3.3 前端聊天页

本次前端新增了：

1. `InteractionCard.vue`
2. `AiMessage.vue` 对 `interaction` 的渲染支持
3. 聊天流式响应对 `interaction` 事件的接收
4. 聊天页对交互按钮的统一处理逻辑

其中：

- `approval` 用于风险确认和导入入口确认
- `select` 用于合同导出范围选择
- `form` 用于新增草稿补参
- `preview` 用于修改预览和影响范围查看

### 3.4 与现有动作体系的关系

本次不是替换 `uiActions`，而是在其上加了一层交互抽象：

1. 后端仍然可以继续输出 `uiActions`
2. 新增的 `interaction` 是对现有动作的“用户可理解交互层”
3. 前端若收到 `interaction`，优先显示交互卡片
4. 若没有 `interaction`，仍然回退显示原有动作卡片

这样可以保证老流程不被破坏。

## 4. 当前已经打通的典型场景

### 4.1 合同导出

当 AI 识别到合同导出类动作时，前端会优先展示 `select` 卡片，让用户选择：

1. 导出全部合同
2. 导出当前页
3. 先打开管理页再手动选择

### 4.2 合同导入入口

当 AI 返回合同 PDF / Excel 导入类 workflow 动作时，前端会展示 `approval` 卡片，用户确认后再打开对应导入弹窗。

### 4.3 实体新增草稿

当实体运行时返回 `entity_create_preview` 时，前端会展示 `form` 卡片，允许用户直接在聊天卡片里补充字段并提交。

### 4.4 实体修改预览

当实体运行时返回 `entity_update_preview` 时，前端会展示 `preview` 卡片，展示影响记录和草稿信息，并允许：

1. 直接修改
2. 打开弹窗编辑
3. 打开管理页

### 4.5 实体删除预览

当实体运行时返回 `entity_delete_preview` 时，前端会展示 `approval` 卡片，突出风险等级、影响记录和预览列表，并允许：

1. 直接删除
2. 打开弹窗查看
3. 打开管理页

## 5. 本阶段未覆盖内容

本次第一阶段有意控制了范围，以下内容暂未在本次完成：

1. 用户点击交互卡片后的 `interactionResult` 回传 runtime 并继续推理
2. 多轮会话中的交互状态机
3. 通用 `diff_preview`
4. 导入中间态持久化
5. `resolve_match` 这类导入映射修正交互
6. 合同删除级联影响的领域级摘要

也就是说，本阶段已经实现了“AI 发起结构化请求”和“前端可执行交互卡片”，但“交互结果回流 runtime 持续推理执行”留待第二阶段。

## 6. 涉及文件

### 后端

- `ruoyi-fastapi-backend/module_ai/entity/vo/ai_chat_vo.py`
- `ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py`
- `ruoyi-fastapi-backend/module_ai/service/interaction_runtime/__init__.py`
- `ruoyi-fastapi-backend/module_ai/service/interaction_runtime/interaction_builder.py`

### 前端

- `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue`
- `ruoyi-fastapi-frontend/src/views/ai/chat/components/AiMessage.vue`
- `ruoyi-fastapi-frontend/src/views/ai/chat/components/InteractionCard.vue`

## 7. 第二阶段建议

在本阶段基础上，第二阶段建议继续做下面几件事：

1. 给聊天请求补 `interactionResult` 协议
2. 把用户点击结果作为结构化消息写回后端
3. runtime 根据 `interactionResult` 接续执行原 action
4. 给合同导入补 `preview -> match resolve -> diff confirm -> commit` 完整链路
5. 增加 `diff_preview` 和 `resolve_match`

## 8. 结论

本次第一阶段已经完成了“交互底座”落地：

1. 后端能输出 `interaction`
2. 前端能渲染四类交互卡片
3. 合同导出、合同导入入口、实体新增/修改/删除预览已经能接入卡片式交互
4. 老的 `uiActions` 仍然兼容

这意味着聊天页已经从“纯文本 + 零散动作按钮”升级为“可承载 Agent 结构化交互”的第一版工作台。
