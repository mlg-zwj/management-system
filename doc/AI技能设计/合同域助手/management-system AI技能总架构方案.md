# management-system AI技能总架构方案

## 文档定位

这份方案偏技术架构，核心关注的是 AI 能力在系统里的整体实现骨架。

本文重点回答的是：

- 统一入口如何设计
- `runtime` 如何分层
- `registry` 如何承载实体和流程定义
- `action` 协议如何统一前后端交互

也就是说，这份文档主要定义：

- 一个统一 AI 主入口
- 一套实体 CRUD runtime
- 一套流程 runtime
- 一套前端统一动作渲染层
- 一组按业务域拆分的 registry 与 action protocol

它适合用来指导整体实现、技术分层、接口协议和前后端协作边界。

关于“业务能力应该如何组织成 skill”，例如：

- 菜单树只是分类，不是 skill
- 模块级流程 skill 才是封装单位
- 一个 skill 内可以包含多个 action
- 普通 CRUD 不单独拆 skill，而走通用 runtime

这些内容以《management-system AI技能业务型方案》为主。

## 1. 背景

当前项目已经存在一套 AI 驱动的实体操作运行时，核心实现位于：

- `ruoyi-fastapi-backend/module_ai/service/ai_skill_runtime_service.py`

这套实现已经验证了以下能力可以跑通：

- 根据用户意图查询实体数据
- 返回统一的查询结果弹窗
- 返回统一的新增/修改预览弹窗
- 返回页面跳转路径和筛选参数
- 按实体差异适配表格列、表单字段、提交接口

现阶段已经适配了：

- 项目
- 合同
- 模具
- 零件

但如果继续用同一个大文件，为数据库 200 多张表逐一手写字段映射、弹窗列、表单 schema、路由和接口，会出现以下问题：

- 文件会持续膨胀，维护成本过高
- 不同业务模块耦合在一起，难以分工
- 新增实体时复制粘贴多，容易出错
- 不是所有表都值得开放给 AI 做完整增删改查
- 合同导入、工单回写这类按钮型流程，并不适合套用纯 CRUD 规则

因此需要将 AI 能力重新分层，形成一套可持续扩展的设计。

## 2. 目标

本方案希望解决以下问题：

- 统一 AI 入口，让用户可以直接说“查项目”“打开合同”“修改模具”“导入 PDF”
- 区分实体 CRUD 能力与业务流程能力，避免一套规则硬套所有场景
- 支持弹窗展示、弹窗编辑、页面跳转、直接提交
- 支持上传文件、解析、预览、确认导入、回写等流程动作
- 避免为 200 多张表逐表手写完整 skill
- 允许不同实体拥有不同字段、不同弹窗列、不同路由、不同接口

## 3. 总体结论

建议保留一个统一的“AI 业务助手”入口，不要拆成“一个 text2sql skill + 一个跳转弹窗 skill”两套割裂方案。

正确的结构应为：

1. AI业务助手 Skill
2. 实体动作运行时 Entity Action Runtime
3. 流程动作运行时 Workflow Action Runtime
4. 前端统一动作渲染层 Universal Action Renderer
5. 分域实体元数据注册表 Entity Meta Registry
6. 分域流程定义注册表 Workflow Registry

也就是说：

- Skill 负责理解用户意图和编排步骤
- Runtime 负责把意图转成标准动作
- Frontend 负责把动作渲染成弹窗、按钮、跳转、上传、确认页
- 元数据和流程定义负责做业务差异适配

## 4. 两类 AI 能力的边界

### 4.1 实体 CRUD 型能力

适用于单实体、单页面、结构化字段清晰的业务操作，例如：

- 给我查项目的前 10 条数据
- 打开这个合同
- 先弹窗看一下模具信息
- 修改这条零件数据
- 新增一条项目记录
- 删除一条合同记录

这类操作的特点：

- 面向单个业务实体
- 操作通常对应列表页、详情页、编辑页
- 字段相对固定
- 可抽象为查询、查看、新增、修改、删除、跳转

### 4.2 业务流程型能力

适用于按钮触发、上传文件、多步执行、影响多张表的业务流程，例如：

- 合同 PDF 导入
- PDF 解析并提取项目/模具/零件信息
- 工单回写
- 一键排产回填
- 状态流转提交
- 批量导入/批量生成
- 审批发起与确认

这类操作的特点：

- 经常由按钮触发，而不是标准 CRUD 表单
- 可能要上传文件
- 可能有多步确认
- 可能有解析预览
- 可能存在异步任务和进度查询
- 常常影响多张表，不适合直接当作单表增删改查

## 5. 推荐架构

## 5.1 分层结构

### 第 1 层：AI业务助手 Skill

职责：

- 识别用户意图
- 判断当前请求属于实体 CRUD 还是业务流程
- 提取实体名、过滤条件、目标动作、补充参数
- 编排调用哪个 runtime

示例：

- “查项目的前 10 条数据” -> 查询 `project`
- “把合同 C2026-001 打开” -> 导航到 `contract`
- “把这个模具状态改成已完成” -> 更新 `mold`
- “导入这份合同 PDF” -> 走合同导入流程
- “把这个工单回写到系统里” -> 走工单回写流程

Skill 不应该承担：

- 直接写 200 张表的字段定义
- 直接决定每个弹窗显示哪些列
- 直接拼所有 API 参数

### 第 2 层：实体动作运行时 Entity Action Runtime

职责：

- 面向实体提供标准 CRUD 动作
- 输出统一动作协议供前端渲染
- 处理字段映射、表格列、表单 schema、页面跳转参数、提交配置

典型动作：

- `entity_query_result`
- `entity_detail_preview`
- `entity_create_preview`
- `entity_update_preview`
- `entity_delete_preview`
- `entity_route_navigation`

当前的 `AiSkillRuntimeService` 可以视为这一层的雏形。

### 第 3 层：流程动作运行时 Workflow Action Runtime

职责：

- 面向流程型业务提供标准动作编排
- 支持上传、解析、预览、确认、执行、轮询进度、结果跳转
- 负责组织多步业务，而不是只盯着单条表记录

典型动作：

- `workflow_upload_dialog`
- `workflow_preview`
- `workflow_confirm`
- `workflow_execute`
- `workflow_progress`
- `workflow_result_summary`
- `workflow_result_navigation`

### 第 4 层：前端统一动作渲染层 Universal Action Renderer

职责：

- 根据动作协议统一渲染 UI
- 打开表格弹窗
- 打开表单弹窗
- 调用上传组件
- 执行确认框
- 页面跳转
- 调用提交接口

前端不再关心“这是项目还是合同还是模具”，只根据动作协议工作。

## 5.2 为什么不能按 GET/POST 来设计 Skill

接口方法只是技术细节，不是业务语义。

例如：

- 查询可能是 `GET`
- 上传可能是 `POST`
- 修改可能是 `PUT`
- 删除可能是 `DELETE`

如果按 HTTP 方法划分 skill，会导致设计层次错误。真正应该按“业务动作语义”划分：

- 查询
- 详情
- 新增
- 修改
- 删除
- 跳转
- 上传
- 解析
- 预览
- 确认
- 执行
- 回写
- 查看进度

## 6. 实体 CRUD 型设计

## 6.1 适用范围

只给“值得被 AI 直接操作”的核心业务实体开放，不建议把数据库所有表都接入。

建议分级接入：

- A级：只支持查询、弹窗预览、页面跳转
- B级：支持查询、预览、弹窗编辑
- C级：支持新增、修改、删除直接提交

建议优先接入的通常是：

- 项目
- 合同
- 模具
- 零件
- 工单
- 采购申请/采购单
- 入库单/出库单
- 异常单/设变单

不建议直接暴露给 AI 的通常是：

- 中间关联表
- 纯日志表
- 统计快照表
- 系统内部控制表

## 6.2 实体元数据设计

每个实体不再在一个大文件里硬编码，而是拆成分域注册。

建议目录结构：

```text
ruoyi-fastapi-backend/
  module_ai/
    service/
      entity_runtime/
        entity_action_runtime_service.py
        entity_meta_loader.py
        registries/
          contract_domain.py
          production_domain.py
          warehouse_domain.py
          purchase_domain.py
```

每个实体元数据建议包含：

- 基础信息
  - `entity_name`
  - `entity_title`
  - `table_name`
  - `primary_key`
  - `identifier_columns`
- 页面信息
  - `route_title`
  - `route_path`
  - `route_query_mapping`
- 接口信息
  - `list_api_url`
  - `detail_api_url`
  - `submit_base_url`
- 查询展示信息
  - `table_columns`
  - `default_order_by`
  - `default_limit`
- 编辑信息
  - `form_schema`
  - `required_fields`
  - `summary_fields`
- 字段适配信息
  - `column_aliases`
  - `column_labels`
  - `value_mappings`
- 权限与风险控制
  - `capabilities`
  - `allow_direct_create`
  - `allow_direct_update`
  - `allow_direct_delete`

## 6.3 自动生成与人工覆写结合

不能每个实体都全手写，建议采用：

- 70% 自动生成
- 30% 人工覆写

自动生成部分：

- 根据数据库字段自动推断 label
- `snake_case` 转前端 `camelCase`
- 根据字段类型推断表单组件
  - `varchar/text` -> `input` 或 `textarea`
  - `date/datetime` -> `date` 或 `datetime`
  - `int/decimal` -> `inputNumber`
  - `status/type` -> 如果配置字典则转 `select`
- 自动排除系统字段
  - `id`
  - `created_at`
  - `updated_at`
  - `is_deleted`
  - `created_by`
  - `updated_by`

人工覆写部分：

- 枚举字典映射
- 重要字段排序
- 特殊控件
- 特殊页面路由
- 复杂字段联动
- 风险高的直接提交限制

## 6.4 实体动作协议建议

### 查询结果动作

```json
{
  "type": "entity_query_result",
  "tableName": "project",
  "title": "项目管理查询结果",
  "routePath": "/data/project",
  "routeQuery": {
    "pageNum": 1,
    "pageSize": 10,
    "projectNo": "P2026"
  },
  "tableColumns": [],
  "previewRows": [],
  "fetchConfig": {
    "url": "/system/project/list",
    "method": "get"
  }
}
```

### 修改预览动作

```json
{
  "type": "entity_update_preview",
  "tableName": "mold",
  "title": "模具修改预览",
  "routePath": "/data/mold",
  "routeQuery": {
    "pageNum": 1,
    "pageSize": 10,
    "moldCode": "M-001"
  },
  "formSchema": [],
  "draftData": {},
  "submitConfig": {
    "url": "/system/mold",
    "method": "put",
    "payloadMode": "body"
  }
}
```

## 7. 业务流程型设计

## 7.1 适用范围

流程型能力主要处理以下业务：

- 文件上传
- 文档解析
- 批量导入
- 批量回写
- 一键生成
- 发起审批
- 状态流转
- 跨实体联动

## 7.2 流程定义注册表

建议目录结构：

```text
ruoyi-fastapi-backend/
  module_ai/
    service/
      workflow_runtime/
        workflow_action_runtime_service.py
        workflow_registry.py
        workflows/
          contract_import_workflow.py
          workorder_writeback_workflow.py
          schedule_sync_workflow.py
```

每个流程定义建议包含：

- 基础信息
  - `workflow_code`
  - `workflow_title`
  - `domain`
  - `risk_level`
- 入口定义
  - `entry_intents`
  - `required_inputs`
  - `supported_file_types`
- 步骤定义
  - `steps`
  - `confirm_points`
  - `async_support`
- 接口定义
  - `upload_api`
  - `preview_api`
  - `execute_api`
  - `progress_api`
  - `result_api`
- 结果定义
  - `success_route`
  - `success_dialog`
  - `refresh_targets`

## 7.3 流程动作协议建议

### 上传动作

```json
{
  "type": "workflow_upload_dialog",
  "workflowCode": "contract_pdf_import",
  "title": "合同PDF导入",
  "accept": [".pdf"],
  "uploadConfig": {
    "url": "/system/pdf-import/upload",
    "method": "post"
  }
}
```

### 解析预览动作

```json
{
  "type": "workflow_preview",
  "workflowCode": "contract_pdf_import",
  "title": "合同解析预览",
  "summaryText": "已识别合同、项目、模具、零件信息，请确认后导入",
  "sections": [],
  "confirmLabel": "确认导入"
}
```

### 执行动作

```json
{
  "type": "workflow_execute",
  "workflowCode": "workorder_writeback",
  "title": "工单回写",
  "submitConfig": {
    "url": "/production/workorder/writeback",
    "method": "post"
  }
}
```

## 7.4 合同导入应如何建模

合同导入不是“直接把 PDF 丢给 text2sql 写库”，更适合建模为流程：

1. 打开上传弹窗
2. 上传 PDF
3. 触发 OCR/文本提取
4. 触发 AI 解析
5. 返回提取预览
6. 用户确认导入
7. 后端执行导入写库
8. 成功后跳转合同管理或项目管理

建议流程 code：

- `contract_pdf_import`

建议步骤：

- `upload_pdf`
- `extract_text`
- `analyze_contract`
- `preview_result`
- `confirm_import`
- `import_to_db`
- `navigate_result`

## 7.5 工单回写应如何建模

工单回写也应建模为流程，而不是普通单条编辑：

1. 定位工单
2. 打开回写弹窗
3. 填写回写参数
4. 调用回写接口
5. 返回结果摘要
6. 刷新工单列表或跳转详情页

建议流程 code：

- `workorder_writeback`

## 8. 为什么不能用通用 text2sql 负责写库

`text2sql` 可以作为查询辅助，但不建议直接作为写库主能力。

原因：

- 写操作风险高
- SQL 很难和前端交互动作统一
- 难以做字段级校验
- 难以做权限边界控制
- 难以做流程确认和预览
- 不利于审计和回溯

建议做法：

- 查询场景：可用受控 `text2sql` 或受控查询构造器
- 写入场景：必须走实体接口或流程接口

也就是：

- AI 可以“理解用户意图”
- 但真正写库应该走受控业务 API，而不是裸 SQL

## 8.1 text2sql 和 skill/runtime 的区别

这两类能力的核心差异，不在于“哪个更智能”，而在于它们面向的对象不同。

### text2sql

`text2sql` 的基本模式是：

```text
自然语言
  -> 生成 SQL
  -> 执行数据库查询或写入
```

它面对的是数据库。

例如用户说：

- 查合同前 10 条

可能生成：

```sql
select * from contract order by id desc limit 10;
```

如果进一步开放写入能力，它还可能生成 `insert`、`update`、`delete`。

### skill/runtime

`skill/runtime` 的基本模式是：

```text
自然语言
  -> 识别业务动作
  -> 调用后端业务接口或前端动作
```

它面对的是系统业务能力，而不是直接面对数据库。

例如用户说：

- 查合同前 10 条

更适合走：

```text
GET /system/contract/list?pageNum=1&pageSize=10
```

例如用户说：

- 导入这份合同 PDF

更适合走：

```text
POST /system/contract/pdf/upload
POST /system/contract/pdf/process
POST /system/contract/pdf/excel/import
```

### 一句话总结

- `text2sql`：自然语言 -> SQL -> 数据库
- `skill/runtime`：自然语言 -> 业务动作 -> 路由接口/页面动作

### 对当前项目的建议

在 management-system 中，建议这样使用：

- 查询类场景：可受控使用 `text2sql` 或查询构造器
- 普通增删改查：优先走实体 CRUD runtime + 业务接口
- 导入、回写、审批、状态流转、批处理：必须走 workflow skill + 业务接口

这样做的好处是：

- 更容易做权限控制
- 更容易做字段校验
- 更容易做预览、确认、回退
- 更容易和前端弹窗、跳转、上传等动作联动
- 更利于日志审计和问题追踪

## 9. 面向 200+ 表的可扩展策略

## 9.1 不把所有表都做成 AI 实体

数据库有 200 多张表，不代表要做 200 个 AI 实体。

建议做三层筛选：

1. 是否是用户真正关心的业务对象
2. 是否已有稳定页面和接口
3. 是否适合 AI 直接操作

最终需要做 AI 适配的，通常只会是 20 到 40 个核心实体，以及少量关键流程。

## 9.2 Skill 数量控制原则

这个项目不建议做成“每个菜单、每个页面、每个操作一个 skill”。

不推荐的方式：

- 合同管理一个 skill
- 项目管理一个 skill
- 模具管理一个 skill
- 工单管理一个 skill
- 报工一个 skill
- PDF 导入一个 skill
- 每个按钮再拆一个 skill

如果这样设计，后面会出现这些问题：

- skill 数量越来越多，维护困难
- 用户意图识别后还要在 skill 目录里逐层查找
- skill 之间职责边界不清
- 相似能力重复建设
- 新增一个模块就要新增一组 skill

建议的原则是：

- skill 数量少
- registry 数量可以多
- action 数量可以细

更适合的结构是：

- 1 个总入口 skill
- 1 套实体 CRUD runtime
- 1 套流程 runtime
- 多个业务域 registry
- 多个实体/流程定义
- 多个原子 action

也就是说，用户不需要先“查 skill 再调用 skill”，而是由统一入口先理解意图，再在注册树里自动定位能力。

## 9.3 Skill 树和注册树的区别

你提到的思路更像这样一棵“技能树”：

```text
数据管理
  └─ 合同管理
      └─ PDF导入
生产管理
  └─ 工单报工
      └─ 报工提交
```

这个层级关系本身是有价值的，但不应该落实为一堆独立 skill，而应该落实为“注册树”。

推荐结构：

```text
AI业务助手 Skill
  └─ 能力路由器
      ├─ 实体能力树
      │   ├─ 数据域
      │   │   ├─ 合同实体
      │   │   ├─ 项目实体
      │   │   ├─ 模具实体
      │   │   └─ 零件实体
      │   └─ 生产域
      │       ├─ 工单实体
      │       └─ 报工实体
      └─ 流程能力树
          ├─ 数据域
          │   └─ 合同PDF导入流程
          └─ 生产域
              └─ 工单回写流程
```

这棵树的最底层，不是最小 skill，而是最小业务动作。

## 9.4 原子能力应该是什么

最底层建议定义为原子 action，而不是原子 skill。

例如：

- `query_list`
- `open_dialog`
- `open_route`
- `view_detail`
- `edit_form`
- `submit_create`
- `submit_update`
- `submit_delete`
- `upload_file`
- `parse_document`
- `preview_result`
- `confirm_execute`
- `poll_progress`
- `refresh_page`

这样做的好处是：

- 原子动作可复用
- 同一个动作可以服务多个模块
- skill 不会无限膨胀
- 业务模块差异主要通过 registry 配置表达

## 9.5 按业务域拆分，而不是按全库堆平

建议按业务域拆：

- 合同项目域
- 采购域
- 仓储域
- 生产域
- 异常与设变域
- 系统管理域

每个域单独维护：

- 可暴露实体列表
- 字段覆写规则
- 流程列表
- 风险控制规则

## 9.6 用户请求是如何自动命中的

### 示例 1：用户说“现在要报工”

系统内部建议按以下方式处理：

1. 总入口 skill 判断为“生产域”
2. 能力路由器识别关键词“报工”
3. 在生产域 registry 中匹配到 `report_work` 实体或 `report_work_submit` 流程
4. 判断当前意图是查询、编辑、提交还是跳转
5. 生成对应动作给前端执行

可能返回的动作包括：

- 打开报工查询结果弹窗
- 打开报工编辑弹窗
- 跳转报工页面
- 执行报工提交流程

### 示例 2：用户说“上传合同 PDF”

系统内部建议按以下方式处理：

1. 总入口 skill 判断为“数据域”
2. 能力路由器识别关键词“合同 + PDF + 导入”
3. 在流程 registry 中匹配到 `contract_pdf_import`
4. 返回上传弹窗动作
5. 上传后继续走解析预览、确认导入、结果跳转

这时不是去查“合同 skill -> PDF skill -> 导入 skill”，而是去查：

- 业务域
- 流程定义
- 当前步骤动作

## 9.7 逐步落地路线

### 第一阶段

目标：

- 固化统一动作协议
- 保留现有 `AiSkillRuntimeService` 能力
- 将现有合同/项目/模具/零件从“大文件硬编码”向“分域注册”过渡

### 第二阶段

目标：

- 新增流程型 runtime
- 打通合同 PDF 导入
- 打通工单回写

### 第三阶段

目标：

- 抽出前端统一动作渲染器
- 统一弹窗查看、弹窗编辑、上传弹窗、确认弹窗、结果跳转

### 第四阶段

目标：

- 按业务域逐步纳入更多核心实体
- 对高风险实体只开放查询和跳转
- 对低风险且成熟实体开放修改和提交

## 10. 建议的目录结构

```text
doc/
  AI技能设计/
    management-system AI技能分层设计方案.md

ruoyi-fastapi-backend/
  module_ai/
    service/
      assistant/
        ai_business_assistant_service.py
      entity_runtime/
        entity_action_runtime_service.py
        entity_meta_loader.py
        registries/
          contract_domain.py
          production_domain.py
          warehouse_domain.py
          purchase_domain.py
      workflow_runtime/
        workflow_action_runtime_service.py
        workflow_registry.py
        workflows/
          contract_import_workflow.py
          workorder_writeback_workflow.py

ruoyi-fastapi-frontend/
  src/
    components/
      aiAction/
        EntityQueryDialog.vue
        EntityFormDialog.vue
        WorkflowUploadDialog.vue
        WorkflowPreviewDialog.vue
        AiActionExecutor.vue
```

## 11. 对当前项目的直接建议

基于当前代码现状，建议如下：

1. 不要继续把更多实体直接堆进当前 `AiSkillRuntimeService` 单文件
2. 保留它现有的动作协议思路，作为实体 CRUD runtime 的原型
3. 尽快把实体元数据拆成分域注册表
4. 新增一套流程 runtime，专门处理合同导入、工单回写、批量导入等按钮型业务
5. 前端抽一个统一动作执行器，不再为每种实体单独写一套 AI 弹窗逻辑
6. 查询可以受控使用 `text2sql` 或查询构造器，写入必须走业务 API

## 12. 最终结论

这个项目的 AI 能力，建议不是设计成一个“大而全的 CRUD skill”，也不是拆成“text2sql skill”和“跳转弹窗 skill”两套。

更适合的落地方式是：

- 一个统一的 AI 业务助手 Skill
- 一套实体 CRUD 运行时
- 一套业务流程运行时
- 一套前端统一动作渲染层
- 一组按业务域拆分的元数据和流程定义

其中：

- 弹窗展示、弹窗编辑、页面跳转，属于实体 CRUD 型能力
- 合同导入、工单回写、上传解析、批量执行，属于流程型能力
- 菜单和模块层级关系，建议体现在 registry 树上，而不是拆成大量 skill

这两类能力应该统一入口、分层实现、共用前端动作渲染协议，才能真正支撑 management-system 后续扩展。
