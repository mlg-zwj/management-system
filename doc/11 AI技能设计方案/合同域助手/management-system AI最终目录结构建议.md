# management-system AI最终目录结构建议

## 1. 这份文档回答什么问题

这份文档用于回答下面这个问题：

当前项目里的 AI 能力，最终应该怎么组织目录。

尤其是要区分清楚两件事：

1. `skill` 本身的目录怎么组织
2. 后端 `runtime` 代码怎么组织

这两层不是互相替代，而是应该同时存在。

## 2. 先说结论

可以把整个项目的 AI 结构理解成三层：

1. `skill 包目录`
2. `backend runtime 目录`
3. `frontend action 目录`

其中：

- `skill 包目录` 负责描述能力
- `backend runtime 目录` 负责执行能力
- `frontend action 目录` 负责渲染和执行动作

所以：

- 你图里的 `SKILL.md / scripts / references / assets` 是对的
- 但它只适用于 `skill 包`
- 不适用于直接拿来拆 `ai_skill_runtime_service.py`

## 3. skill 包目录应该怎么放

这一层用于表达“一个业务 skill 是什么、何时命中、命中后有哪些 action”。

推荐结构：

```text
doc/
  AI技能设计/
    skills/
      contract-workflow-skill/
        SKILL.md
        references/
          current-project-mapping.md
        scripts/
        assets/
      approval-workflow-skill/
        SKILL.md
        references/
        scripts/
        assets/
      workorder-writeback-skill/
        SKILL.md
        references/
        scripts/
        assets/
```

说明：

- `SKILL.md` 必需，负责告诉 AI 这个 skill 干什么
- `references/` 放项目映射、接口落点、页面落点、边界说明
- `scripts/` 放可复用的辅助脚本
- `assets/` 放模板、示意图、固定资源

当前项目里已存在一个原型示例：

- `doc/AI技能设计/skill示例/contract-workflow-skill/SKILL.md`

后续如果进入正式结构，建议从 `skill示例/` 迁到统一的 `skills/` 目录下。

## 4. backend runtime 目录应该怎么放

这一层用于表达“系统怎么真正执行 skill 和 action”。

推荐结构：

```text
ruoyi-fastapi-backend/
  module_ai/
    service/
      skill_router/
        skill_router_service.py
        skill_match_service.py
      entity_runtime/
        entity_action_runtime_service.py
        entity_action_builder.py
        entity_meta_registry.py
        entity_meta_validator.py
        table_doc_loader.py
        sql_tool_service.py
        registries/
          project_domain.py
          contract_domain.py
          mold_domain.py
          part_domain.py
      workflow_runtime/
        workflow_action_runtime_service.py
        workflow_registry.py
        workflows/
          contract_import_workflow.py
          approval_workflow.py
          workorder_writeback_workflow.py
```

### 4.1 各目录分别负责什么

`skill_router/`

- 负责统一入口后的命中和分发
- 判断当前请求走实体 runtime 还是流程 runtime
- 不负责具体拼 SQL 或具体拼动作细节

`entity_runtime/`

- 负责通用实体 CRUD
- 负责实体元数据读取
- 负责实体 action 构建
- 负责受控查询和受控写入

`workflow_runtime/`

- 负责流程型动作
- 负责 workflow registry
- 负责多步骤动作编排
- 负责上传、预览、确认、执行、结果跳转

## 5. ai_skill_runtime_service.py 应该拆到哪里

当前这个文件：

- `ruoyi-fastapi-backend/module_ai/service/ai_skill_runtime_service.py`

本质上已经混合了多类职责，后续不建议继续作为“大一统文件”扩展。

更合理的去向如下：

### 5.1 实体元数据

当前文件里的 `_ENTITY_META`：

- 应拆到 `entity_meta_registry.py`
- 如果后续实体增多，再继续拆到 `registries/*.py`

例如：

```text
entity_runtime/
  entity_meta_registry.py
  registries/
    project_domain.py
    contract_domain.py
    mold_domain.py
    part_domain.py
```

### 5.2 元数据校验逻辑

当前文件里的这些能力：

- `_validate_entity_meta_registry`
- `_get_entity_meta`

建议拆到：

```text
entity_runtime/
  entity_meta_validator.py
  entity_meta_registry.py
```

### 5.3 markdown 文档读取逻辑

当前文件里的这些能力：

- `_get_markdown_table_doc_path`
- `_get_markdown_table_docs`
- `_parse_markdown_table_docs`
- `_get_markdown_table_doc`
- `_get_markdown_table_columns`
- `_get_markdown_column_comments`
- `_get_markdown_column_types`

建议拆到：

```text
entity_runtime/
  table_doc_loader.py
```

### 5.4 tool 与 SQL 处理逻辑

当前文件里的这些能力：

- `build_tools`
- `query_table`
- `insert_table_row`
- `update_table_rows`
- `delete_table_rows`

建议拆到：

```text
entity_runtime/
  sql_tool_service.py
  entity_action_runtime_service.py
```

建议分工：

- `sql_tool_service.py` 负责 tool 定义与底层查询/写入执行
- `entity_action_runtime_service.py` 负责调用这些能力并组织 runtime 返回

### 5.5 action 构造逻辑

当前文件里的这些能力：

- `build_query_action`
- `build_create_action`
- `build_update_action`
- `build_delete_action`

建议拆到：

```text
entity_runtime/
  entity_action_builder.py
```

### 5.6 runtime 主类

当前文件剩余真正该保留的，应该是一个轻量运行时入口。

建议最终变成：

```text
entity_runtime/
  entity_action_runtime_service.py
```

它主要负责：

- 接收 skill router 的请求
- 读取 entity registry
- 调用 tool service
- 调用 action builder
- 返回统一 action

也就是说，未来的 `entity_action_runtime_service.py` 应该比现在轻很多。

## 6. frontend action 目录应该怎么放

后端把 action 返回出来之后，前端也应该有统一动作执行层。

推荐结构：

```text
ruoyi-fastapi-frontend/
  src/
    components/
      aiAction/
        AiActionExecutor.vue
        EntityQueryDialog.vue
        EntityFormDialog.vue
        WorkflowUploadDialog.vue
        WorkflowPreviewDialog.vue
        WorkflowConfirmDialog.vue
    views/
      ai/
        chat/
          index.vue
```

说明：

- `AiActionExecutor.vue` 负责统一接 action 并分发渲染
- `EntityQueryDialog.vue` 负责通用查询结果弹窗
- `EntityFormDialog.vue` 负责通用新增/编辑弹窗
- `Workflow*Dialog.vue` 负责流程型动作
- `views/ai/chat/index.vue` 仍然是用户主入口，不承担所有细节组件实现

## 7. 推荐的最终总目录树

把三层合起来后，更接近下面这套结构：

```text
doc/
  AI技能设计/
    management-system AI技能总架构方案.md
    management-system AI技能业务型方案.md
    management-system CRUD runtime 与 workflow skill 说明.md
    management-system AI第一阶段开发顺序清单.md
    management-system AI最终目录结构建议.md
    skills/
      contract-workflow-skill/
        SKILL.md
        references/
          current-project-mapping.md
        scripts/
        assets/
      approval-workflow-skill/
        SKILL.md
        references/
      workorder-writeback-skill/
        SKILL.md
        references/

ruoyi-fastapi-backend/
  module_ai/
    controller/
      ai_chat_controller.py
      ai_skill_controller.py
    service/
      skill_router/
        skill_router_service.py
        skill_match_service.py
      entity_runtime/
        entity_action_runtime_service.py
        entity_action_builder.py
        entity_meta_registry.py
        entity_meta_validator.py
        table_doc_loader.py
        sql_tool_service.py
        registries/
          project_domain.py
          contract_domain.py
          mold_domain.py
          part_domain.py
      workflow_runtime/
        workflow_action_runtime_service.py
        workflow_registry.py
        workflows/
          contract_import_workflow.py
          approval_workflow.py
          workorder_writeback_workflow.py
      ai_chat_service.py

ruoyi-fastapi-frontend/
  src/
    components/
      aiAction/
        AiActionExecutor.vue
        EntityQueryDialog.vue
        EntityFormDialog.vue
        WorkflowUploadDialog.vue
        WorkflowPreviewDialog.vue
        WorkflowConfirmDialog.vue
    views/
      ai/
        chat/
          index.vue
```

## 8. 第一阶段不必一次到位

虽然最终目录可以按上面设计，但第一阶段不用一次性把全部目录都建齐。

第一阶段更合适的做法是：

1. 先保留现有 `ai_chat_service.py`
2. 先把 `ai_skill_runtime_service.py` 拆成：
   - `entity_meta_registry.py`
   - `entity_action_builder.py`
   - `table_doc_loader.py`
   - `entity_action_runtime_service.py`
3. 先新增最小：
   - `workflow_action_runtime_service.py`
   - `workflow_registry.py`
4. 第一个 workflow 先只做合同导入

这样拆的好处是：

- 风险更低
- 对现有功能影响更小
- 更适合边拆边验证

## 9. 最后结论

你图里的四层目录结构是对的，但它对应的是 `skill 包`，不是整个项目的 runtime 代码结构。

更准确的理解应该是：

- `skill 包目录` 负责描述能力
- `backend runtime 目录` 负责执行能力
- `frontend action 目录` 负责渲染能力

所以最终推荐不是“只拆成四个文件夹”，而是“三层并存，各司其职”。
