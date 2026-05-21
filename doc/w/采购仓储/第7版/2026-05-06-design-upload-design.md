# 设计上传页面整合设计

**日期**: 2026-05-06

**目标**: 在 `management-system` 中新增 `设计管理 -> 设计上传` 页面，以 `total/procurecrab/static/design-upload.html` 的核心工作流为准，将设计部门上传采购清单并进入采购闭环的第一步迁入主系统。

## 1. 背景与范围

当前 `procurecrab` 已存在独立的设计上传页面，核心价值不在“上传文件”，而在“上传后立即识别、预览、修正并导入采购起点”。`management-system` 现有上传能力偏通用导入或附件上传，不适合直接承接该业务入口。

本次设计只覆盖第一步：

- 新增主菜单 `设计管理`
- 新增菜单页面 `设计管理 -> 设计上传`
- 保留 `procurecrab` 的核心交互方式
- 用 `management-system` 的前后端技术栈重写页面和接口
- 将导入结果统一落到 `purchase_request` 和 `purchase_request_detail`

本次设计明确不包含：

- `procurecrab` 的工作台、订单跟踪、价格查询、AI 聊天等其他页签
- 自动催单、聊天会话、语音识别
- CAD 拆图、图纸分发、供应商附图通知
- 采购后续拆单、决策、下单、发货、到货、入库页面改造

## 2. 总体方案

采用策略：**交互保留，技术重写**。

含义如下：

- 保留 `design-upload.html` 中最核心的业务交互
- 不直接复用原始静态 HTML
- 前端使用 `ruoyi-fastapi-frontend` 的 Vue + Element Plus 重写
- 后端在 `ruoyi-fastapi-backend` 中新增设计上传专用接口
- 识别成功后的业务落点接入主系统采购链路

这样既能保住设计部门已经适应的操作路径，也能让功能融入主系统的菜单、权限、接口和数据模型。

## 3. 菜单与页面定位

### 3.1 菜单结构

- 一级菜单：`设计管理`
- 二级菜单：`设计上传`

### 3.2 页面定位

该页面不是通用附件上传页，也不是普通 Excel 导入页，而是：

**设计部门把采购清单送入采购闭环的第一入口。**

它承担的职责是：

- 接收设计部门上传的钢料/五金采购清单
- 自动解析文件并生成可操作结果卡片
- 允许用户修正模具号和检查明细
- 直接发起“确认导入”或“变更提交”

## 4. 页面结构与交互

页面不设置顶部说明区，打开后直接进入工作区。页面结构保留 3 个区块。

### 4.1 上传区

页面顶部直接展示大上传框，保留以下交互：

- 拖拽上传
- 点击上传
- 文件类型选择按钮：
  - `钢料清单`
  - `五金清单`
  - `其他文件`
- 上传后立即触发解析，而不是只保存附件

支持文件类型首版限定为：

- `.xlsx`
- `.xls`
- `.csv`

如果后续需要支持压缩包、PDF 或 DWG，应作为独立增量设计，不并入本次范围。

### 4.2 结果卡片区

每上传一个文件，在当前页生成一张结果卡片。用户无需跳页、弹窗或进入复杂表单。

每张卡片至少展示：

- 文件名
- 识别出的清单类型
- 自动识别模具号
- 模具号是否识别成功
- 模具号手工修正输入框
- 错误提示
- 告警提示
- 解析预览明细
- 当前卡片处理状态

必须保留的交互：

- 模具号识别失败时允许人工修正
- 多个上传文件可以连续形成多张卡片
- 每张卡片独立处理，不互相阻塞

### 4.3 卡片动作区

每张卡片固定提供 3 类动作：

- `AI校验`
- `确认导入`
- `变更提交`

动作含义如下：

- `AI校验`: 对当前预览明细做规则校验，后续可扩展为 AI 校验
- `确认导入`: 按新导入路径创建采购请购数据
- `变更提交`: 在已有采购上下文场景下，按变更型请购提交

## 5. 前端实现设计

### 5.1 页面落点

建议新增页面文件：

- `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`

### 5.2 组件拆分

建议拆分为以下组件，避免将全部逻辑堆在单页中：

- `DesignUploadPage`
- `UploadDropZone`
- `UploadResultCard`
- `UploadPreviewTable`
- `ChangeReasonPanel`

### 5.3 状态管理

首版页面状态可先在页面内部维护，不强制上 Pinia。

页面至少维护：

- 当前选中的上传类型
- 当前卡片列表
- 卡片解析状态
- 卡片校验结果
- 卡片提交状态

### 5.4 保留与舍弃

本次仅保留 `design-upload.html` 中这条主链路：

- 上传
- 识别
- 模具号修正
- 明细预览
- 校验
- 导入/变更提交

本次不迁移：

- workspace
- orders
- prices
- chat

## 6. 后端接口设计

建议新增控制器：

- `ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`

建议接口前缀：

- `/design/upload`

首版实现 4 个接口。

### 6.1 `POST /design/upload/parse`

用途：上传文件并立即解析，返回结果卡片数据。

入参：

- `file`
- `sheetType`

返回建议包含：

- `cardId`
- `fileName`
- `sheetType`
- `moldCode`
- `moldCodeMatched`
- `warnings`
- `errors`
- `previewRows`
- `canImport`
- `hasExistingPurchaseContext`

### 6.2 `POST /design/upload/ai-check`

用途：对当前卡片明细进行规则校验，后续可扩展 AI 校验。

入参：

- `cardId`
  或
- `previewRows`
- `moldCode`
- `sheetType`

返回建议包含：

- `warnings`
- `riskItems`
- `suggestions`

首版建议先实现规则校验，不让首版依赖大模型服务。

### 6.3 `POST /design/upload/confirm-import`

用途：将当前卡片正式导入采购起点数据。

入参：

- `cardId`
- `moldCode`
- `sheetType`
- `previewRows`

返回建议包含：

- `requestId`
- `requestNo`
- `createdMode`
- `message`

### 6.4 `POST /design/upload/change-submit`

用途：将当前卡片按变更路径提交。

入参：

- `cardId`
- `moldCode`
- `sheetType`
- `changeType`
- `changeSubType`
- `reason`
- `urgency`
- `previewRows`

返回建议包含：

- `requestId`
- `requestNo`
- `status`
- `message`

## 7. 后端服务拆分

建议按职责拆分服务，而不是把所有逻辑堆入 controller。

建议新增服务文件：

- `design_upload_parse_service.py`
- `design_upload_validation_service.py`
- `design_upload_import_service.py`
- `design_change_submit_service.py`

职责如下：

- `parse_service`: 文件解析、类型识别、卡片生成
- `validation_service`: 模具号校验、明细校验、重复项检查
- `import_service`: 新导入路径，生成请购主从数据
- `change_submit_service`: 变更型请购路径

## 8. 临时会话数据

结果卡片不能只存在前端内存，否则刷新页面后数据丢失，也无法支持重试和追溯。

建议新增临时表：

- `design_upload_session`

建议字段至少包括：

- `id`
- `file_name`
- `sheet_type`
- `mold_code`
- `parsed_payload_json`
- `warnings_json`
- `errors_json`
- `status`
- `created_by`
- `created_at`
- `updated_at`

状态建议包括：

- `parsed`
- `validated`
- `imported`
- `change_submitted`
- `failed`

## 9. 导入落点设计

### 9.1 统一落点

无论是“确认导入”还是“变更提交”，都不直接生成采购订单，而是统一落到：

- `purchase_request`
- `purchase_request_detail`

这样可以保证设计上传能力真正接入主系统采购主链，而不是形成孤立的导入子系统。

主链保持为：

`设计上传 -> 请购 -> 拆单 -> 决策 -> 采购订单 -> 发货 -> 到货 -> 入库`

### 9.2 新导入路径

当用户点击 `确认导入`，且当前模具不存在必须走变更的历史上下文时：

1. 创建 `purchase_request`
2. 根据 `previewRows` 创建 `purchase_request_detail`
3. 更新 `design_upload_session.status = imported`
4. 返回 `requestNo`

建议为主单补充来源标识，例如：

- `source_system = design_upload`
- `source_type = steel_sheet / hardware_sheet / other_sheet`

### 9.3 变更提交路径

当用户点击 `变更提交`，或系统识别为必须走变更路径时：

首版不单独设计复杂变更中心，而是采用 **变更型请购** 模式。

即：

- 仍创建新的 `purchase_request`
- 但为主单追加变更语义

建议增加或扩展的语义字段：

- `request_type = design_change`
- `source_system = design_upload`
- `change_reason_type`
- `change_reason_sub_type`
- `change_reason_text`
- `urgency_level`
- `related_mold_id`
- `related_request_no`
- `related_order_no`

这样采购后续仍然只围绕请购主链运行，不会被迫维护两套入口。

### 9.4 不直接生成采购订单的原因

本设计明确不允许：

- 跳过请购直接生成采购订单

原因如下：

- 会破坏主系统采购控制点
- 后续审批、拆单、变更追溯难以统一
- 与既定采购闭环不一致

## 10. 首版字段策略

首版只要求完成最小可闭环字段映射，不追求一次性迁完 `procurecrab` 的所有细节。

首版必须稳定承接的字段：

- 模具号
- 清单类型
- 物料名称
- 规格
- 数量
- 单位
- 品牌
- 备注
- 来源文件
- 导入人
- 导入时间

可以后续扩展的能力：

- 图纸映射
- 品牌标准化
- 物料主数据自动匹配
- CAD 拆图联动

## 11. 权限与菜单

建议新增权限点：

- `design:upload:list`
- `design:upload:parse`
- `design:upload:validate`
- `design:upload:import`
- `design:upload:change`

首版只要保障设计部门用户和相关管理角色可访问即可。

## 12. 实施原则

本功能实现必须遵守以下原则：

- 保留 `procurecrab design-upload` 的核心业务体验
- 不做成通用附件上传
- 不直接生成采购订单
- 不把设计上传做成孤立导入模块
- 结果卡片必须可独立操作
- 新导入与变更导入都统一收口到采购请购主链

## 13. 后续实现顺序建议

建议按以下顺序落地：

1. 新增菜单与权限
2. 搭建 `设计上传` Vue 页面骨架
3. 实现上传区与结果卡片静态交互
4. 实现 `parse` 接口与临时会话表
5. 接入预览明细与模具号修正
6. 实现 `confirm-import`
7. 实现 `change-submit`
8. 接入 `AI校验`
9. 联通请购列表跳转

---

**结论**: `设计管理 -> 设计上传` 应作为主系统内一个新的采购入口子域来建设，交互以 `procurecrab` 的 `design-upload.html` 为准，技术实现则全面迁入 `management-system` 的前后端与采购数据模型中。
