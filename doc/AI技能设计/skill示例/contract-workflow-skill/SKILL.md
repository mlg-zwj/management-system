---
name: contract-workflow-skill
description: 处理 management-system 中合同管理模块的流程型动作。当用户要执行合同 PDF 导入、合同 Excel 导入、合同导出、解析结果预览、导入确认或导入完成后的结果跳转时使用。不要用于普通合同列表查询、详情查看、弹窗编辑或通用增删改查，这些交给实体 CRUD runtime。
---

# Contract Workflow Skill

## 适用范围

这个 skill 只负责合同管理里的流程型动作，不负责普通 CRUD。

适用请求示例：

- 上传合同 PDF
- 导入这份合同 PDF
- 先解析这份合同再给我预览
- 把解析结果确认导入系统
- 从合同管理导入 Excel
- 导出当前合同列表
- 导出我选中的合同

不适用请求示例：

- 查合同前 10 条
- 打开这个合同
- 弹窗编辑这条合同
- 修改合同状态

这些不适用请求应交给合同实体的 CRUD runtime。

## 处理原则

1. 先判断用户要的是哪类流程动作：
   - `pdf_import`
   - `excel_import`
   - `export`
   - `parse_preview`
   - `confirm_import`
   - `result_navigation`
2. 优先复用项目现有接口和页面能力，不重新发明流程。
3. 对上传、解析、导入这类高风险动作，默认走“预览 -> 确认 -> 执行”链路。
4. 如果用户表达不完整，优先补齐流程上下文，而不是直接猜测执行写库。
5. 如果用户实际只是想看合同数据，不要继续留在本 skill，转给实体 CRUD runtime。

## 动作分发

### `pdf_import`

适用意图：

- 上传合同 PDF
- 导入合同 PDF
- 从 PDF 识别合同

建议动作链：

1. 打开上传弹窗
2. 上传 PDF
3. 触发解析
4. 返回预览
5. 用户确认后执行导入
6. 导入完成后跳转到合同管理或项目管理

### `parse_preview`

适用意图：

- 先看解析结果
- 不要直接入库，先预览
- 看看识别出了哪些合同/项目/模具/零件

建议动作链：

1. 读取最近一次上传文件或指定文件
2. 调用解析接口
3. 返回结构化预览弹窗
4. 告知用户可继续确认导入

### `confirm_import`

适用意图：

- 确认导入
- 把刚才解析结果写入系统

建议动作链：

1. 校验是否已有解析结果
2. 调用导入接口
3. 返回导入结果摘要
4. 提供结果跳转

### `excel_import`

适用意图：

- 导入合同 Excel
- 批量导入合同

建议动作链：

1. 打开 Excel 上传弹窗
2. 上传 Excel
3. 返回校验结果
4. 确认后执行导入
5. 刷新合同列表

### `export`

适用意图：

- 导出合同
- 导出当前页合同
- 导出选中合同
- 导出全部合同

建议动作链：

1. 判断导出范围：
   - `page`
   - `selected`
   - `all`
2. 组织导出参数
3. 调用导出接口
4. 返回下载结果

### `result_navigation`

适用意图：

- 导入后打开合同页
- 打开新生成的项目
- 去合同管理看结果

建议动作链：

1. 根据导入结果识别主对象
2. 优先跳转合同管理页
3. 如果用户更关心项目/模具/零件，则返回对应页面跳转动作

## 输出约定

本 skill 不直接拼原始页面，而是返回统一动作，交给前端动作执行器处理。

优先输出的动作类型：

- `workflow_upload_dialog`
- `workflow_preview`
- `workflow_confirm`
- `workflow_execute`
- `workflow_result_summary`
- `workflow_result_navigation`

如果用户意图偏向普通列表、详情、编辑，则转交：

- `entity_query_result`
- `entity_update_preview`
- `entity_route_navigation`

## 风险控制

- 没有文件时，不允许直接执行 PDF 导入。
- 没有解析结果时，不允许直接执行确认导入。
- 导入前必须给出预览或至少给出导入摘要。
- 用户只说“处理一下合同”这类模糊请求时，不直接写库，先澄清是导入、导出还是查看。
- 所有写入动作必须通过后端业务接口，不允许直接生成写库 SQL。

## 当前项目落地映射

本项目已有合同流程相关入口，使用前先查看：

- `references/current-project-mapping.md`

如果要扩展新的合同流程动作，也优先在该映射基础上增加 action，而不是新建零散 skill。

## AI 是怎么使用这个 skill 的

这个 skill 不是给用户手工点击的，也不是让 AI 先像查文件目录一样逐级查找。

AI 使用它通常分三步：

### 第 1 步：先看 metadata 是否匹配

AI 会先看本文件顶部的：

- `name`
- `description`

这两项用于判断：

- 这个 skill 是干什么的
- 用户当前请求是不是它负责
- 哪些请求不应该进入这个 skill

例如，当用户说下面这些话时，更容易命中本 skill：

- 上传合同 PDF
- 导入合同 PDF
- 导出当前合同列表
- 导入一份合同 Excel

而下面这些请求，理论上不应命中本 skill：

- 查合同前 10 条
- 打开这条合同
- 修改合同状态

### 第 2 步：命中后再读正文判断 action

当 AI 判断本 skill 匹配后，会继续读取正文，重点识别：

- 当前请求对应哪个 action
- 这个 action 推荐走哪些步骤
- 哪些情况下不能直接执行
- 应该返回哪一类标准动作

例如：

- “上传合同 PDF” -> `pdf_import`
- “先看解析结果” -> `parse_preview`
- “确认导入” -> `confirm_import`
- “导出当前页合同” -> `export`

### 第 3 步：需要项目细节时再读 references

当 AI 已经知道要走哪个 action，但还需要当前项目里的实际接口、页面、落点时，再去读：

- `references/current-project-mapping.md`

这份引用资料负责告诉 AI：

- 前端页面在哪里
- 当前项目已有哪个按钮入口
- 后端有哪些真实接口
- 这个 skill 和 CRUD runtime 的边界在哪里

## 时序示意

下面用“帮我把这份合同 PDF 导入系统”举例：

```text
用户请求
  -> AI 先看 skill metadata
  -> 命中 contract-workflow-skill
  -> AI 读取 skill 正文
  -> 判断 action = pdf_import
  -> AI 读取 references/current-project-mapping.md
  -> 找到现有接口和流程入口
  -> 返回动作链：
     上传弹窗 -> 解析预览 -> 确认导入 -> 结果跳转
```

再看一个不该由本 skill 处理的例子：

```text
用户请求：查合同前 10 条
  -> AI 看 skill metadata
  -> 虽然“合同”相关，但正文明确写了不负责普通 CRUD
  -> 转交合同实体 CRUD runtime
  -> 返回查询结果弹窗或页面跳转
```

## 你可以如何理解这个 skill

可以把这个 skill 理解成三层：

1. 顶部 metadata
   用来帮助 AI 召回和匹配
2. 正文
   用来指导 AI 怎么处理这个模块下的流程动作
3. references
   用来告诉 AI 当前项目里真实的接口和页面在哪里

所以它更像：

- 一张任务说明卡
- 一份流程操作手册
- 一个项目落地映射入口

而不是一个让用户自己挑选的菜单按钮。
