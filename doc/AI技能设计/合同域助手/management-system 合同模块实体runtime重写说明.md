# management-system 合同模块实体runtime重写说明

## 1. 本次重写做了什么

本次重写只先处理“合同模块”的 AI 实体运行时，不继续保留原来的大文件：

- 已删除 `ruoyi-fastapi-backend/module_ai/service/ai_skill_runtime_service.py`

原文件里的职责已按下面方式重写：

- `_ENTITY_META` -> `entity_meta_registry.py`
- markdown 表结构解析 -> `table_doc_loader.py`
- entity action 构造 -> `entity_action_builder.py`
- SQL/tool 执行逻辑 -> `sql_tool_service.py`
- 主 runtime 收口 -> `entity_action_runtime_service.py`

## 2. 新目录

当前后端新目录如下：

```text
ruoyi-fastapi-backend/
  module_ai/
    service/
      entity_runtime/
        entity_meta_registry.py
        table_doc_loader.py
        entity_action_builder.py
        sql_tool_service.py
        entity_action_runtime_service.py
```

## 3. 当前接入范围

本次先只接入：

- `contract`

也就是说，当前这套新 runtime 只负责合同实体的通用 CRUD 动作：

- 查询合同
- 新增合同草稿
- 修改合同预览
- 删除合同预览

暂时没有把：

- project
- mold
- part

一起迁进来。

## 4. ai_chat_service 的调整

`ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py` 已切换为调用：

- `EntityActionRuntimeService`

当前 AI 对话链路已经不再依赖旧的 `AiSkillRuntimeService`。

## 5. 本次保留的兼容点

为了尽量少动前端，本次仍然保留了原有实体 action 协议风格，例如：

- `entity_query_result`
- `entity_create_preview`
- `entity_update_preview`
- `entity_delete_preview`

因此前端 AI 对话页原有的实体弹窗逻辑可以继续复用。

## 6. 当前限制

这次是“先把合同模块实体 runtime 切出来”，不是一次性完成整个 AI 架构重构。

当前限制包括：

1. 只迁了合同实体
2. skill 入口仍沿用 `db_assistant`
3. 还没有开始做合同导入 workflow runtime
4. 还没有把 project/mold/part 按新结构迁移

## 7. 下一步建议

下一步更合适的顺序是：

1. 先验证合同实体 CRUD 在 AI 对话中可正常工作
2. 再开始做合同导入 workflow runtime
3. workflow 跑通后，再决定是否迁移 project/mold/part

这样能先把“实体 runtime”和“流程 runtime”两条线分开，不会重新回到一个大文件里。
