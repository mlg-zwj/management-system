# contract-workflow-skill 当前项目映射

## 前端入口

- 合同管理页面：
  - `ruoyi-fastapi-frontend/src/views/system/contract/index.vue`

当前已能看到的流程入口按钮包括：

- `PDF导入`
- `导入`
- `导出`

## 后端流程接口

### 合同 PDF 流程

控制器：

- `ruoyi-fastapi-backend/module_admin/controller/pdf_import_controller.py`

已存在的代表性接口：

- `POST /system/contract/pdf/upload`
- `GET /system/contract/pdf/files`
- `POST /system/contract/pdf/extract`
- `POST /system/contract/pdf/analyze`
- `POST /system/contract/pdf/process`
- `POST /system/contract/pdf/excel/import`

说明：

- 当前项目里，PDF 导入链路本质是“上传 -> OCR/解析 -> 生成/导入 Excel -> 入库”。
- 它不是裸 PDF 直接写数据库。

### 合同导出流程

控制器：

- `ruoyi-fastapi-backend/module_admin/controller/contract_controller.py`

已存在的代表性接口：

- `POST /system/contract/export`

支持范围：

- `page`
- `selected`
- `all`

## 与 CRUD runtime 的边界

以下动作不应由 `contract-workflow-skill` 负责：

- 合同列表查询
- 合同详情查看
- 合同弹窗编辑
- 合同新增/修改/删除

这些动作应由合同实体的 CRUD runtime 负责，例如：

- `/system/contract/list`
- `/system/contract`
- `/data/contract`

## 建议的 skill 内 action

建议这个 skill 内先维护以下 action：

- `pdf_import`
- `parse_preview`
- `confirm_import`
- `excel_import`
- `export`
- `result_navigation`

这样一个合同模块的流程能力包，就能覆盖主要按钮型业务，而不必拆成多个零散 skill。
