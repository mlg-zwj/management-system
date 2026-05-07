# ProcureCrab 迁移第二阶段开发实施计划

**日期**：2026-05-07

## 1. 背景

按照已经确认的迁移原则：

- `procurecrab` 是采购业务逻辑基线
- 改造顺序必须沿主流程顺着推进

第二阶段不应直接跳到拆单分组或供应商协同，而应先把这三步真正做实：

```text
设计上传清单
-> 识别校验
-> 导入采购需求
```

这一段虽然看起来只是入口，但实际上决定了后续所有流程的输入质量。如果这一步没有按 `procurecrab` 的口径做稳，后面的拆单、决策、下单、发货都会建立在错误或不完整的数据上。

## 2. 第二阶段目标

第二阶段的目标明确为：

```text
让设计上传成为主系统采购链的正式入口，
并让识别、校验、导入行为向 ProcureCrab 对齐。
```

拆成更具体的目标，就是：

1. 上传入口行为对齐 `procurecrab`
2. 识别结果结构对齐 `procurecrab`
3. 校验规则对齐 `procurecrab`
4. 导入结果稳定落到 `purchase_request` / `purchase_request_detail`
5. 为第三阶段“拆单分组”提供干净一致的输入

## 3. 本阶段范围

## 3.1 本阶段要做

- 设计上传页面交互增强
- 上传解析结果结构统一
- 模具号识别与人工修正闭环
- 规则校验闭环
- 导入模式判断
- 采购需求导入落库
- 设计变更型提交入口梳理
- 后端测试与前端联调

## 3.2 本阶段不做

- 不进入拆单分组逻辑
- 不进入供应商候选与决策逻辑
- 不进入下单、接单、发货、到货逻辑
- 不做 AI 聊天、语音、图纸类增强

换句话说，本阶段做完之后，系统应该稳定停在：

```text
设计上传清单
-> 识别校验
-> 导入采购需求
```

然后把后续动作交给第三阶段。

## 4. 当前现状与主要缺口

## 4.1 页面和接口骨架已经存在

当前第7版文档和代码里已经有第一版设计上传实现基础：

- [2026-05-06-design-upload-design.md](/abs/path/d:/wzd/111/management-system/doc/w/采购仓储/第7版/2026-05-06-design-upload-design.md)
- [2026-05-06-design-upload.md](/abs/path/d:/wzd/111/management-system/doc/w/采购仓储/第7版/2026-05-06-design-upload.md)
- [design_upload_parse_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py)
- [design_upload_validation_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py)
- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)
- [design_upload_vo.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py)

## 4.2 当前最明显的问题

从现有实现看，这一段至少还有 5 个问题：

1. 解析结果字段口径和校验字段口径未完全统一
2. 钢料/五金解析规则还只是第一版，不足以完全代表 `procurecrab`
3. 模具号识别虽然有能力，但“识别失败 -> 人工修正 -> 继续校验/导入”的闭环还不够明确
4. 导入模式判断还不够清晰，新增、追加、变更的边界需要进一步收口
5. 当前导入虽然能生成采购申请，但还缺少明确的“这是给后续拆单分组准备的规范输入”这一层约束

## 5. 实施原则

## 5.1 页面行为以 ProcureCrab 为准

设计上传不是普通附件上传页，而是采购链的业务入口页。

因此页面必须保留 `procurecrab` 的关键行为：

- 上传即解析
- 一文件一卡片
- 识别后立即预览
- 允许人工修正模具号
- 可先校验再导入
- 可按变更提交

## 5.2 后端输出结构必须统一

第二阶段不允许出现：

- 解析服务输出一套字段
- 校验服务再读另一套字段
- 导入服务第三套字段

这一段必须形成统一 DTO。

## 5.3 导入结果要面向后续拆单

虽然第二阶段不做拆单，但导入的数据结构必须为第三阶段服务。

也就是说：

- 明细字段不能只够页面展示
- 必须同时满足后续分组、供应商匹配、采购决策的输入需要

## 6. 推荐实施方案

## 6.1 任务一：统一设计上传 DTO 与字段口径

### 目标

把“解析 -> 校验 -> 导入 -> 变更提交”这几段的数据结构统一起来。

### 重点问题

当前解析结果里常见字段是：

- `item_name`
- `item_code_full`
- `spec_raw`
- `qty`

而校验逻辑仍在读取：

- `materialName`
- `specification`
- `quantity`

这说明同一段主流程里已经存在字段口径漂移。

### 建议做法

- 明确设计上传统一中间模型
- 统一使用一套字段命名
- 校验服务和导入服务全部读取同一套字段
- 如果前端要展示 camelCase，则只在 VO 层做映射，不在 service 内混用

### 重点涉及文件

- [design_upload_vo.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py)
- [design_upload_parse_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py)
- [design_upload_validation_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py)
- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)

## 6.2 任务二：增强模具号识别与人工修正闭环

### 目标

把模具号识别从“尽量识别”提升为“识别失败也能可控继续”。

### 建议做法

- 优先从文件名识别
- 其次从表格头部、前几行文本识别
- 如果识别失败，卡片必须可手动修正
- 手工修正后的模具号必须重新参与校验和导入
- 校验和导入时不得继续使用旧识别结果覆盖人工修正值

### 验收要求

- 模具号识别成功场景无回归
- 模具号识别失败时可以人工补录并继续导入
- 变更提交也复用同一模具号闭环

## 6.3 任务三：补齐识别校验规则

### 目标

让“识别校验”不只是检查几个空字段，而是逐步向 `procurecrab` 的真实导入规则靠齐。

### 首批校验建议

#### 通用校验

- 模具号不能为空
- 文件类型和选择的 `sheetType` 必须一致
- 明细不能为空
- 数量必须大于 0
- 名称不能为空
- 规格不能为空

#### 钢料重点校验

- 材质牌号是否为空
- 材料类型是否可识别
- 重量字段格式是否可解析
- 关键规格字段是否具备后续采购可读性

#### 五金重点校验

- 编码、名称、规格是否能支持后续匹配
- 单位与数量是否完整
- 品牌、备注字段是否需要进入告警而不是硬错误

### 输出建议

校验结果至少应分为：

- `errors`
- `warnings`
- `riskItems`
- `suggestions`

而不是只返回一组平铺字符串。

## 6.4 任务四：收口导入模式判断

### 目标

明确第二阶段主流程中“确认导入”到底导入成什么。

### 导入模式建议

本阶段至少明确三种分支：

1. 新增采购需求
2. 追加采购需求
3. 变更型提交

### 实施策略

- 新增采购：正常创建 `purchase_request` + `purchase_request_detail`
- 追加采购：仍创建新采购申请，但来源与原因字段要明确标记
- 变更提交：进入 `design_change_submit_service` 路径，不混进普通导入

### 注意事项

第二阶段不要在这里做太复杂的“自动差异合并”，但必须把三种分支边界收清楚。

## 6.5 任务五：让采购需求导入字段满足后续拆单

### 目标

导入结果不仅能保存，还要让第三阶段能直接基于这些字段拆单分组。

### 最低要求

导入到 `purchase_request_detail` 的字段要保证：

- 物料编码可用
- 物料名称可用
- 规格可用
- 材质/品牌/后处理等扩展字段能保留
- 模具号能保留
- 来源文件能追踪
- 备注信息不丢失

### 重点涉及对象

- [purchase_request_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py)
- [purchase_request_detail_do.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py)
- [design_upload_import_service.py](/abs/path/d:/wzd/111/management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py)

## 6.6 任务六：收口页面交互与状态展示

### 目标

让设计上传页真正成为“采购入口工作区”，而不是一个只会传文件的页面。

### 页面行为建议

- 上传完成后立即生成结果卡片
- 卡片状态至少区分：
  - 待解析
  - 已解析
  - 校验通过
  - 校验告警
  - 已导入
  - 已按变更提交
- 每张卡片独立处理
- 多文件互不阻塞

### 前端重点涉及文件

- `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue`

## 6.7 任务七：补齐自动化测试

### 建议测试范围

- 模具号识别测试
- 钢料解析测试
- 五金解析测试
- 统一字段 DTO 测试
- 校验逻辑测试
- 新增采购导入测试
- 变更型提交测试

### 建议测试文件

- `ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`
- `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`
- `ruoyi-fastapi-backend/tests/test_design_change_submit_service.py`
- 新增：`ruoyi-fastapi-backend/tests/test_design_upload_validation_service.py`

## 7. 文件落点建议

## 7.1 重点修改

- `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py`

## 7.2 前端重点修改

- `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue`

## 8. 开发顺序建议

建议按下面顺序推进：

1. 先统一 DTO 和字段口径
2. 再增强模具号识别与校验
3. 再收口导入模式判断
4. 再完善采购需求落库字段
5. 最后补页面交互和测试

这样推进的原因是：

- 没有统一 DTO，后面所有逻辑都会重复返工
- 没有正确识别和校验，导入只会把脏数据更稳定地写进库里
- 没有导入模式边界，后面拆单阶段会混乱

## 9. 验收标准

第二阶段完成后，应满足：

1. 设计上传页面能稳定承接钢料和五金清单。
2. 模具号可自动识别，也可人工修正后继续流程。
3. 解析、校验、导入使用统一字段口径。
4. 新增采购、追加采购、变更提交三类入口边界清晰。
5. 导入结果能稳定生成后续可用的 `purchase_request` / `purchase_request_detail`。
6. 第三阶段可以直接从这些导入结果进入拆单分组，不需要重新清洗核心字段。

## 10. 工期建议

如果第二阶段聚焦做入口主链，建议预估：

- DTO 与字段统一：0.5 到 1 天
- 识别与校验增强：1 到 1.5 天
- 导入模式与落库字段收口：1 天
- 页面交互与联调：1 天
- 自动化测试：0.5 到 1 天

整体建议工期：

```text
4 - 5.5 个工作日
```

## 11. 结论

第二阶段的任务，不是“把设计上传做成一个单独功能”，而是：

**把 `procurecrab` 主流程中的前三步，完整迁成 `management-system` 采购主链的正式入口。**

只要这一步做稳，第三阶段就可以顺着进入：

```text
拆单分组
-> 供应商候选/决策
```

整个改造路径也会真正符合你们已经确认的顺序化迁移策略。
