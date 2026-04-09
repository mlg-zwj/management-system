# management-system AI第一阶段开发顺序清单

## 1. 这份清单解决什么问题

这份文档只回答一个问题：

第一阶段到底先做什么，先写通用能力，还是先写业务流程 skill。

结论先说：

- 不是先铺很多通用 skill
- 也不是先把全系统 CRUD 一次性做完
- 而是先补最小通用骨架，再优先落 1 个高价值业务流程 skill

对于当前项目，第一优先建议是：

- 先保留并收敛现有 AI 通用底座
- 第一个真正落地的 skill，优先做“合同导入 workflow skill”

## 2. 第一阶段总策略

第一阶段推荐顺序如下：

1. 固化统一 AI 入口
2. 固化统一动作协议
3. 保留现有 `CRUD runtime` 原型，不继续大规模扩实体
4. 新增最小 `workflow runtime`
5. 先落 1 个可闭环的业务流程 skill
6. 用这个 skill 反向校验前端动作执行器和后端分层是否合理

换句话说：

- 通用骨架先做到“够用”
- 业务流程 skill 先做到“跑通”
- 不要第一阶段就追求“全库 AI 化”

## 3. 为什么先做业务流程 skill

原因不是 CRUD 不重要，而是当前阶段最能体现 AI 价值的，不是普通查表单，而是流程编排。

当前项目里：

- 普通 CRUD 页面本来就已经能用
- AI 做 CRUD，更多是统一入口和交互优化
- 但流程型动作如果没有 AI 编排，用户仍然要自己找按钮、找页面、补上下文

所以第一阶段更适合优先验证：

- AI 能不能识别业务意图
- AI 能不能把一个动作拆成多步
- AI 能不能驱动上传、预览、确认、执行、回跳

而这几个问题，正是 `workflow skill` 最能验证的。

## 4. 为什么第一个 skill 选合同导入

当前项目里，合同导入是最适合作为第一阶段试点的业务流程 skill。

原因有四个：

1. 已有前端流程入口
   - `ruoyi-fastapi-frontend/src/views/system/contract/index.vue`
   - `ruoyi-fastapi-frontend/src/views/system/contract/components/PdfImportDialog.vue`
2. 已有后端流程接口
   - `ruoyi-fastapi-backend/module_admin/controller/pdf_import_controller.py`
   - `ruoyi-fastapi-backend/module_admin/controller/contract_controller.py`
3. 业务链路天然完整
   - 上传
   - 解析
   - 预览
   - 确认
   - 导入
   - 结果跳转
4. 文档和 skill 示例已存在
   - `doc/AI技能设计/skill示例/contract-workflow-skill/SKILL.md`
   - `doc/AI技能设计/skill示例/contract-workflow-skill/references/current-project-mapping.md`

这意味着它既能验证 AI 编排，又不需要第一阶段凭空新造一整套业务能力。

## 5. 第一阶段建议开发顺序

### 第 1 步：先固化 AI 主入口，不先拆一堆 skill

目标：

- 用户有明确入口进入 AI
- AI 入口具备选择 skill 和接受动作回传的能力

当前基础：

- 后端聊天入口已存在
  - `ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py`
  - `ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py`
- 前端 AI 对话页已存在
  - `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue`
- 工作台已有 AI 对话快捷入口
  - `ruoyi-fastapi-frontend/src/views/dashboard/index.vue`

第一阶段要做的事：

- 保持统一 AI 主入口仍然是 `/ai/chat`
- 不要求用户自己理解 runtime、registry、action
- skill 命中逻辑先尽量收口在聊天服务层

交付标准：

- 用户能从工作台进入 AI 对话
- 用户能用一句自然语言触发实体查询或流程动作

### 第 2 步：先固定动作协议，再谈更多实体和更多 skill

目标：

- 前后端先说同一种动作语言

当前基础：

- `AiSkillRuntimeService` 已经能输出查询、新增、修改、删除动作
  - `ruoyi-fastapi-backend/module_ai/service/ai_skill_runtime_service.py`
- AI 对话页已经有一部分实体动作承接逻辑
  - `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue`

第一阶段要做的事：

- 固定实体动作字段结构
- 补一套流程动作字段结构
- 保证前端能根据 `actionKind` 或同级动作类型渲染

建议第一阶段最少统一这几类动作：

- `query`
- `create`
- `update`
- `delete`
- `workflow_upload`
- `workflow_preview`
- `workflow_confirm`
- `workflow_route`

交付标准：

- AI 返回的动作结构稳定
- 前端不需要为每个业务流程重新发明一套解析逻辑

### 第 3 步：保留现有 CRUD runtime 原型，但暂时不继续铺太宽

目标：

- 先把通用增删改查能力控制在少量核心实体上

当前基础：

- 现有 `AiSkillRuntimeService` 已接近 `CRUD runtime` 原型
- 当前更接近已适配实体：
  - `project`
  - `contract`
  - `mold`
  - `part`

第一阶段要做的事：

- 不继续把更多实体直接堆进当前大文件
- 把“它是 `CRUD runtime` 原型”这件事先定下来
- 保持已有查询、编辑、删除动作可继续工作
- 为后续拆分 `entity registry` 预留结构

第一阶段不要做的事：

- 不要一次性扩到 20+ 个实体
- 不要把每个菜单都建成一个独立 CRUD skill
- 不要把新增、修改、删除改成裸 `text2sql`

交付标准：

- 现有 4 个核心实体继续可用
- 代码层面不再把它误认为“全系统最终方案”

### 第 4 步：新增最小 workflow runtime，只服务第一个业务 skill

目标：

- 让流程型动作和通用 CRUD 分层

第一阶段建议先做最小能力，不求大而全，只要支持合同导入这条链路。

建议最小职责：

- 根据命中的流程 action 组织调用顺序
- 挂接真实业务接口
- 返回统一流程动作
- 保留流程上下文，例如当前文件、解析结果、待确认数据、结果跳转位置

推荐第一阶段先支持这些 action：

- `pdf_import`
- `parse_preview`
- `confirm_import`
- `excel_import`
- `export`
- `result_navigation`

建议新增的位置：

- `ruoyi-fastapi-backend/module_ai/service/workflow_action_runtime_service.py`
- `ruoyi-fastapi-backend/module_ai/service/workflow_registry.py`

如果第一阶段不想马上落完整目录，也至少要把流程逻辑从 `AiSkillRuntimeService` 的实体 CRUD 逻辑里分开。

交付标准：

- 合同导入流程动作不再和实体 CRUD 动作混在一起
- 流程返回值能被前端统一识别

### 第 5 步：第一个正式 skill，先做合同导入 workflow skill

目标：

- 跑通第一个真实业务流程闭环

建议做法：

- 以模块级 skill 定义合同导入能力
- 一个 skill 内维护多个 action
- 不把上传、解析、确认、导出拆成多个零散 skill

推荐直接复用和对齐：

- `doc/AI技能设计/skill示例/contract-workflow-skill/SKILL.md`
- `doc/AI技能设计/skill示例/contract-workflow-skill/references/current-project-mapping.md`

后端需要对接的真实能力：

- `POST /system/contract/pdf/upload`
- `POST /system/contract/pdf/process`
- `POST /system/contract/pdf/excel/import`
- `POST /system/contract/export`

涉及文件：

- `ruoyi-fastapi-backend/module_admin/controller/pdf_import_controller.py`
- `ruoyi-fastapi-backend/module_admin/controller/contract_controller.py`

交付标准：

- 用户说“上传合同 PDF”时，AI 能命中合同导入 skill
- AI 能驱动上传、解析、预览、确认、导入
- 导入后能跳到合同管理或相关结果页

### 第 6 步：前端先抽最小动作执行器，不急着做很重的组件体系

目标：

- 让 AI 返回的动作不只停留在文本说明，而是真能执行

当前基础：

- AI 对话页已有实体结果和表单承接逻辑
  - `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue`
- 合同 PDF 导入已有现成弹窗原型
  - `ruoyi-fastapi-frontend/src/views/system/contract/components/PdfImportDialog.vue`

第一阶段建议做法：

- 先把 AI 对话页里的动作执行逻辑抽成最小公共层
- 对流程动作先复用 `PdfImportDialog.vue` 的现有交互能力
- 不要求第一阶段就把所有组件完全抽象到位

建议第一阶段可以逐步形成这些组件：

- `AiActionExecutor.vue`
- `EntityQueryDialog.vue`
- `EntityFormDialog.vue`
- `WorkflowUploadDialog.vue`
- `WorkflowPreviewDialog.vue`

但真正执行顺序建议是：

1. 先抽一个最小 `AiActionExecutor`
2. 先接实体查询/编辑动作
3. 再接合同导入流程动作
4. 跑通后再把弹窗进一步拆小

交付标准：

- AI 对话页能直接弹出实体查询结果
- AI 对话页能直接拉起合同导入流程
- 用户不需要再手工回到菜单找按钮

### 第 7 步：最后再回头收敛 skill 管理和 registry 结构

目标：

- 把第一阶段跑通后的经验沉淀成可扩展结构

建议做法：

- 先让第一个流程 skill 跑通
- 再把 skill 注册信息、entity registry、workflow registry 收口
- 避免一开始就过度设计一大套目录，但最后没真实业务落地

交付标准：

- 第一阶段结束时，至少已有一条被真实业务验证的 skill 链路
- 第二阶段再扩审批动作 skill、工单回写 skill 时，不需要推翻第一阶段

## 6. 第一阶段文件级建议

第一阶段优先关注这些文件：

后端核心：

- `ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py`
- `ruoyi-fastapi-backend/module_ai/service/ai_skill_runtime_service.py`
- `ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py`
- `ruoyi-fastapi-backend/module_admin/controller/pdf_import_controller.py`
- `ruoyi-fastapi-backend/module_admin/controller/contract_controller.py`

前端核心：

- `ruoyi-fastapi-frontend/src/views/ai/chat/index.vue`
- `ruoyi-fastapi-frontend/src/views/dashboard/index.vue`
- `ruoyi-fastapi-frontend/src/views/system/contract/index.vue`
- `ruoyi-fastapi-frontend/src/views/system/contract/components/PdfImportDialog.vue`

第一阶段建议新增的文件：

- `ruoyi-fastapi-backend/module_ai/service/workflow_action_runtime_service.py`
- `ruoyi-fastapi-backend/module_ai/service/workflow_registry.py`
- `ruoyi-fastapi-frontend/src/components/aiAction/AiActionExecutor.vue`

## 7. 第一阶段完成标准

如果第一阶段完成，至少应满足下面这些结果：

1. 用户可以从工作台进入 AI 对话
2. AI 能处理已有的核心实体查询和编辑动作
3. AI 能命中“合同导入 workflow skill”
4. AI 能驱动上传、解析、预览、确认、导入
5. AI 返回的动作能被前端真正执行，而不是只输出文字说明
6. `CRUD runtime` 与 `workflow skill` 的边界已经在代码层初步分开

## 8. 最后结论

第一阶段不建议先铺“很多 AI 通用 skill”，也不建议先把整个系统 CRUD 全量 AI 化。

更合适的顺序是：

1. 先保留和收敛现有通用骨架
2. 先让 `CRUD runtime` 维持少量核心实体可用
3. 新增最小 `workflow runtime`
4. 第一个正式 skill 优先落“合同导入 workflow skill”
5. 用这条真实业务链路反向校验后续架构

可以把第一阶段目标再压缩成一句话：

先把 AI 的“通用入口”做稳，再把 AI 的“第一个真实业务流程 skill”做通。
