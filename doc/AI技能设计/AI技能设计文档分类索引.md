# AI技能设计文档分类索引

## 1. 这份索引的作用

`doc/AI技能设计` 目录里的文档已经覆盖了总架构、业务型 skill、目录结构、开发顺序、运行时说明、Agent 交互设计和示例。

这份索引用来做两件事：

- 给现有文件按用途分组
- 帮后续查阅时快速判断“应该先看哪一份”

这里先做“分类索引”，不移动现有文件。

## 2. 推荐分类

### A. 总体架构类

用于回答“整体 AI 技能体系应该怎么设计”。

- [management-system AI技能总架构方案.md](/d:/management-system/doc/AI技能设计/management-system%20AI技能总架构方案.md)
  适合在做总设计、统一架构边界时阅读。

- [management-system AI技能业务型方案.md](/d:/management-system/doc/AI技能设计/management-system%20AI技能业务型方案.md)
  更聚焦业务型 skill 的设计思路，适合从业务视角看整体方案。

### B. 目录与工程组织类

用于回答“代码和文档目录应该怎么摆放”。

- [management-system AI最终目录结构建议.md](/d:/management-system/doc/AI技能设计/management-system%20AI最终目录结构建议.md)
  适合在准备重构目录、拆 runtime、规划 skill 包结构时阅读。

### C. 落地顺序与实施类

用于回答“第一阶段先做什么、后做什么”。

- [management-system AI第一阶段开发顺序清单.md](/d:/management-system/doc/AI技能设计/management-system%20AI第一阶段开发顺序清单.md)
  适合排期、拆任务、定第一阶段里程碑时阅读。

### D. 运行时与能力边界类

用于回答“CRUD runtime、workflow skill、text2sql、interaction 之间怎么分工”。

- [management-system CRUD runtime 与 workflow skill 说明.md](/d:/management-system/doc/AI技能设计/management-system%20CRUD%20runtime%20与%20workflow%20skill%20说明.md)
  适合在判断一个功能应该归到 runtime 还是 workflow 时阅读。

- [management-system Agent交互式请求设计与案例.md](/d:/management-system/doc/AI技能设计/management-system%20Agent交互式请求设计与案例.md)
  适合在设计 AI 聊天页、确认卡片、补参表单、授权申请和结构化交互协议时阅读。

- [management-system 合同模块实体runtime重写说明.md](/d:/management-system/doc/AI技能设计/management-system%20合同模块实体runtime重写说明.md)
  适合对照当前代码现状，理解合同模块实体 runtime 的已落地范围和限制。

### E. 业务域专题类

用于回答“某一个业务域应该怎么重构和落地”。

- [management-system 合同域助手重构方案.md](/d:/management-system/doc/AI技能设计/management-system%20合同域助手重构方案.md)
  适合在处理合同、项目、变更、付款、模具、零件等跨表关联问题时阅读。

- [management-system 合同管理模块交互改造方案.md](/d:/management-system/doc/AI技能设计/management-system%20合同管理模块交互改造方案.md)
  适合在梳理合同主页、详情页、导入 skill 现状，并规划合同模块与 AI 交互层如何改造时阅读。

### F. Skill 示例类

用于回答“一个 skill 包长什么样、文档怎么写、动作怎么组织”。

- [skill示例/contract-workflow-skill/SKILL.md](/d:/management-system/doc/AI技能设计/skill示例/contract-workflow-skill/SKILL.md)
- [skill示例/contract-workflow-skill/references/current-project-mapping.md](/d:/management-system/doc/AI技能设计/skill示例/contract-workflow-skill/references/current-project-mapping.md)

这组文档更适合当模板或写法参考，不是总设计主文档。

## 3. 推荐阅读顺序

如果是第一次整体看这套方案，推荐顺序如下：

1. [management-system AI技能总架构方案.md](/d:/management-system/doc/AI技能设计/management-system%20AI技能总架构方案.md)
2. [management-system CRUD runtime 与 workflow skill 说明.md](/d:/management-system/doc/AI技能设计/management-system%20CRUD%20runtime%20与%20workflow%20skill%20说明.md)
3. [management-system Agent交互式请求设计与案例.md](/d:/management-system/doc/AI技能设计/management-system%20Agent交互式请求设计与案例.md)
4. [management-system AI最终目录结构建议.md](/d:/management-system/doc/AI技能设计/management-system%20AI最终目录结构建议.md)
5. [management-system AI第一阶段开发顺序清单.md](/d:/management-system/doc/AI技能设计/management-system%20AI第一阶段开发顺序清单.md)

如果当前重点是聊天页与 Agent 交互层，推荐顺序如下：

1. [management-system Agent交互式请求设计与案例.md](/d:/management-system/doc/AI技能设计/management-system%20Agent交互式请求设计与案例.md)
2. [management-system CRUD runtime 与 workflow skill 说明.md](/d:/management-system/doc/AI技能设计/management-system%20CRUD%20runtime%20与%20workflow%20skill%20说明.md)
3. [management-system AI技能总架构方案.md](/d:/management-system/doc/AI技能设计/management-system%20AI技能总架构方案.md)

如果当前重点是合同模块，推荐顺序如下：

1. [management-system 合同模块实体runtime重写说明.md](/d:/management-system/doc/AI技能设计/management-system%20合同模块实体runtime重写说明.md)
2. [management-system 合同域助手重构方案.md](/d:/management-system/doc/AI技能设计/management-system%20合同域助手重构方案.md)
3. [management-system 合同管理模块交互改造方案.md](/d:/management-system/doc/AI技能设计/management-system%20合同管理模块交互改造方案.md)
4. [management-system CRUD runtime 与 workflow skill 说明.md](/d:/management-system/doc/AI技能设计/management-system%20CRUD%20runtime%20与%20workflow%20skill%20说明.md)

## 4. 当前目录的建议理解方式

当前目录可以先按下面的逻辑理解：

- “AI技能总架构方案 / 业务型方案” 是顶层设计
- “CRUD runtime 与 workflow skill 说明 / Agent交互式请求设计与案例” 是能力边界与交互层设计
- “目录结构建议 / 开发顺序清单” 是落地方法
- “合同模块实体runtime重写说明 / 合同域助手重构方案 / 合同管理模块交互改造方案” 是合同域专题补充
- “skill示例” 是模板和参考实现

## 5. 后续可继续补的专题

后续如果继续补专题文档，建议也放在这个目录下，并按“业务域专题类”统一命名，例如：

- `management-system 项目域助手方案.md`
- `management-system 生产域助手方案.md`
- `management-system 审批域助手方案.md`

如果继续补交互层专题，也建议保持同样命名风格，例如：

- `management-system AI聊天页消息协议方案.md`
- `management-system Agent审批交互设计方案.md`

这样整个目录会更稳定，也更容易长期维护。
