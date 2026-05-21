# 设计上传实施计划

> **给执行代理的说明：** 实施本计划时，必须按任务逐项完成并打勾，优先使用子代理逐任务执行，或在当前会话中按批次执行。所有步骤都使用复选框语法跟踪。

**目标：** 在 `management-system` 中新增 `设计管理 -> 设计上传` 页面，保留 `total/procurecrab/static/design-upload.html` 的核心交互方式，并将设计上传结果统一导入 `purchase_request` / `purchase_request_detail`，作为采购闭环起点。

**架构：** 新建独立的设计上传子域，包括菜单、权限、Vue 页面、上传解析接口、临时会话表、导入服务和变更提交流程。页面保留“上传即识别、生成结果卡片、修正模具号、预览明细、确认导入/变更提交”的交互；后端则全部按 `management-system` 的 FastAPI + SQLAlchemy 模式实现。

**技术栈：** Vue 3、Element Plus、RuoYi 前端请求封装、FastAPI、SQLAlchemy Async、PostgreSQL、pytest。

---

## 一、文件落点

### 前端新增

- `ruoyi-fastapi-frontend/src/api/design/upload.js`
- `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadDropZone.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/ChangeReasonPanel.vue`

### 后端新增

- `ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`
- `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- `ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/design_upload_session_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py`
- `ruoyi-fastapi-backend/sql/2026-05-06_design_upload_menu.sql`
- `ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`
- `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`
- `ruoyi-fastapi-backend/tests/test_design_change_submit_service.py`

### 现有文件修改

- `ruoyi-fastapi-frontend/src/router/index.js`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py`

说明：

- 后端不需要单独修改 controller 注册入口，因为 `ruoyi-fastapi-backend/server.py` 会调用 `auto_register_routers(app)`，自动加载 `module_admin/controller/*.py`

## 二、实施顺序

### 任务 1：先搭好菜单、路由和页面空壳

**涉及文件：**

- 新增：`ruoyi-fastapi-backend/sql/2026-05-06_design_upload_menu.sql`
- 修改：`ruoyi-fastapi-frontend/src/router/index.js`
- 新增：`ruoyi-fastapi-frontend/src/views/design/upload/index.vue`

- [ ] **步骤 1：新增菜单 SQL**

```sql
WITH inserted_parent AS (
    INSERT INTO sys_menu (
        menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
    )
    SELECT
        nextval('public.sys_menu_menu_id_seq'),
        '设计管理',
        0,
        9,
        'design',
        NULL,
        '',
        'DesignDir',
        1,
        0,
        'M',
        '0',
        '0',
        '',
        'edit',
        'admin',
        NOW(),
        '设计管理目录'
    WHERE NOT EXISTS (
        SELECT 1 FROM sys_menu WHERE menu_name = '设计管理' AND parent_id = 0
    )
    RETURNING menu_id
),
design_parent AS (
    SELECT menu_id FROM inserted_parent
    UNION ALL
    SELECT menu_id FROM sys_menu WHERE menu_name = '设计管理' AND parent_id = 0
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '设计上传',
    menu_id,
    1,
    'upload',
    'design/upload/index',
    '',
    'DesignUpload',
    1,
    0,
    'C',
    '0',
    '0',
    'design:upload:list',
    'upload',
    'admin',
    NOW(),
    '设计上传菜单'
FROM design_parent
WHERE NOT EXISTS (
    SELECT 1 FROM sys_menu WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
);
```

- [ ] **步骤 2：补充按钮权限 SQL**

```sql
WITH upload_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '设计上传解析', menu_id, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:upload:parse', '#', 'admin', NOW(), ''
FROM upload_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:upload:parse');

WITH upload_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '设计上传导入', menu_id, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:upload:import', '#', 'admin', NOW(), ''
FROM upload_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:upload:import');

WITH upload_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '设计变更提交', menu_id, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:upload:change', '#', 'admin', NOW(), ''
FROM upload_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:upload:change');
```

- [ ] **步骤 3：新增前端动态路由**

```javascript
{
  path: '/design/upload',
  component: Layout,
  hidden: false,
  permissions: ['design:upload:list'],
  children: [
    {
      path: 'index',
      component: () => import('@/views/design/upload/index'),
      name: 'DesignUpload',
      meta: { title: '设计上传', icon: 'upload' }
    }
  ]
}
```

- [ ] **步骤 4：创建页面空壳**

```vue
<template>
  <div class="design-upload-page">
    <div class="upload-zone-placeholder">设计上传页面开发中</div>
  </div>
</template>

<script setup name="DesignUpload">
</script>
```

- [ ] **步骤 5：验证路由构建**

运行：`npm run build:prod`

预期：前端构建通过，路由文件可正常解析。

- [ ] **步骤 6：提交**

```bash
git add ruoyi-fastapi-backend/sql/2026-05-06_design_upload_menu.sql ruoyi-fastapi-frontend/src/router/index.js ruoyi-fastapi-frontend/src/views/design/upload/index.vue
git commit -m "feat: add design upload menu and route shell"
```

### 任务 2：建立临时会话表和数据模型

**涉及文件：**

- 新增：`ruoyi-fastapi-backend/module_admin/entity/do/design_upload_session_do.py`
- 新增：`ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py`
- 新增：`ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **步骤 1：先写失败测试**

```python
from module_admin.entity.do.design_upload_session_do import DesignUploadSession


def test_design_upload_session_has_required_fields():
    columns = DesignUploadSession.__table__.columns.keys()
    assert "file_name" in columns
    assert "sheet_type" in columns
    assert "mold_code" in columns
    assert "parsed_payload_json" in columns
    assert "warnings_json" in columns
    assert "errors_json" in columns
    assert "status" in columns
```

- [ ] **步骤 2：运行测试确认失败**

运行：`pytest tests/test_design_upload_parse_service.py -k session -v`

预期：失败，提示模型或字段不存在。

- [ ] **步骤 3：新增临时会话表**

```python
class DesignUploadSession(Base):
    __tablename__ = "design_upload_session"

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    file_name = Column(String(255), nullable=False)
    sheet_type = Column(String(50), nullable=False)
    mold_code = Column(String(100), nullable=True)
    parsed_payload_json = Column(Text, nullable=False)
    warnings_json = Column(Text, nullable=True)
    errors_json = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="parsed")
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now)
```

- [ ] **步骤 4：新增 VO 模型**

```python
class DesignUploadParseResultModel(BaseModel):
    sessionId: int
    fileName: str
    sheetType: str
    moldCode: str | None = None
    moldCodeMatched: bool = False
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    previewRows: list[dict] = Field(default_factory=list)
    canImport: bool = False
    hasExistingPurchaseContext: bool = False
```

- [ ] **步骤 5：运行测试确认通过**

运行：`pytest tests/test_design_upload_parse_service.py -k session -v`

预期：通过。

- [ ] **步骤 6：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/do/design_upload_session_do.py ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py
git commit -m "feat: add design upload session models"
```

### 任务 3：实现上传解析接口 `/design/upload/parse`

**涉及文件：**

- 新增：`ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- 新增：`ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`
- 修改：`ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **步骤 1：先写失败测试**

```python
from module_admin.service.design_upload_parse_service import DesignUploadParseService


class DummyUploadFile:
    filename = "M250230-P1-五金清单.xlsx"


async def test_parse_service_returns_card_payload():
    result = await DesignUploadParseService.build_parse_result(
        db=None,
        file=DummyUploadFile(),
        sheet_type="hardware",
        user_id=1,
    )
    assert result.fileName == "M250230-P1-五金清单.xlsx"
    assert result.sheetType == "hardware"
    assert isinstance(result.previewRows, list)
```

- [ ] **步骤 2：运行测试确认失败**

运行：`pytest tests/test_design_upload_parse_service.py -k parse_result -v`

预期：失败，提示服务不存在。

- [ ] **步骤 3：实现解析服务骨架**

```python
class DesignUploadParseService:
    @classmethod
    async def build_parse_result(cls, db, file, sheet_type: str, user_id: int | None):
        file_name = getattr(file, "filename", "") or "unknown"
        mold_code = cls._extract_mold_code(file_name)
        preview_rows = []
        warnings = []
        errors = []
        return DesignUploadParseResultModel(
            sessionId=0,
            fileName=file_name,
            sheetType=sheet_type,
            moldCode=mold_code,
            moldCodeMatched=bool(mold_code),
            warnings=warnings,
            errors=errors,
            previewRows=preview_rows,
            canImport=not errors,
            hasExistingPurchaseContext=False,
        )
```

- [ ] **步骤 4：新增控制器接口**

```python
@design_upload_controller.post(
    "/parse",
    summary="解析设计上传文件",
    dependencies=[UserInterfaceAuthDependency("design:upload:parse")],
)
async def parse_design_upload_file(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    sheet_type: Annotated[str, Form(alias="sheetType")],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignUploadParseService.parse_upload_services(
        query_db, file, sheet_type, current_user.user.user_id
    )
    return ResponseUtil.success(data=result)
```

- [ ] **步骤 5：解析后写入会话表**

```python
session = DesignUploadSession(
    file_name=file_name,
    sheet_type=sheet_type,
    mold_code=mold_code,
    parsed_payload_json=json.dumps(preview_rows, ensure_ascii=False),
    warnings_json=json.dumps(warnings, ensure_ascii=False),
    errors_json=json.dumps(errors, ensure_ascii=False),
    status="parsed",
    created_by=user_id,
)
db.add(session)
await db.flush()
```

- [ ] **步骤 6：运行测试**

运行：`pytest tests/test_design_upload_parse_service.py -v`

预期：通过。

- [ ] **步骤 7：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py
git commit -m "feat: add design upload parse endpoint"
```

### 任务 4：实现规则校验接口 `/design/upload/ai-check`

**涉及文件：**

- 新增：`ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py`
- 修改：`ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`
- 修改：`ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **步骤 1：先写失败测试**

```python
from module_admin.service.design_upload_validation_service import DesignUploadValidationService


def test_validation_flags_empty_specification():
    rows = [{"materialName": "导柱", "specification": "", "quantity": 1}]
    result = DesignUploadValidationService.validate_preview_rows(rows, "M250230-P1", "hardware")
    assert result["warnings"]
    assert "规格" in result["warnings"][0]
```

- [ ] **步骤 2：运行测试确认失败**

运行：`pytest tests/test_design_upload_parse_service.py -k validation -v`

预期：失败，提示校验服务不存在。

- [ ] **步骤 3：实现规则校验**

```python
class DesignUploadValidationService:
    @classmethod
    def validate_preview_rows(cls, rows: list[dict], mold_code: str | None, sheet_type: str):
        warnings = []
        risk_items = []
        for index, row in enumerate(rows, start=1):
            if not str(row.get("specification") or "").strip():
                warnings.append(f"第 {index} 行缺少规格")
                risk_items.append({"rowIndex": index, "field": "specification"})
            if float(row.get("quantity") or 0) <= 0:
                warnings.append(f"第 {index} 行数量无效")
                risk_items.append({"rowIndex": index, "field": "quantity"})
        return {"warnings": warnings, "riskItems": risk_items, "suggestions": []}
```

- [ ] **步骤 4：新增校验接口**

```python
@design_upload_controller.post("/ai-check", summary="校验设计上传明细")
async def validate_design_upload_card(
    request: Request,
    body: DesignUploadValidateRequestModel,
) -> Response:
    result = DesignUploadValidationService.validate_preview_rows(
        body.previewRows, body.moldCode, body.sheetType
    )
    return ResponseUtil.success(data=result)
```

- [ ] **步骤 5：运行测试**

运行：`pytest tests/test_design_upload_parse_service.py -k validation -v`

预期：通过。

- [ ] **步骤 6：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py
git commit -m "feat: add design upload validation service"
```

### 任务 5：实现确认导入 `/design/upload/confirm-import`

**涉及文件：**

- 新增：`ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- 修改：`ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`
- 修改：`ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py`
- 修改：`ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py`
- 新增：`ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`

- [ ] **步骤 1：先写失败测试**

```python
async def test_confirm_import_creates_purchase_request_and_details():
    result = await DesignUploadImportService.confirm_import_services(
        db=mock_db,
        session_id=1,
        mold_code="M250230-P1",
        sheet_type="hardware",
        preview_rows=[{"materialName": "导柱", "specification": "20x120", "quantity": 2, "unit": "支"}],
        user_id=1,
        user_name="admin",
    )
    assert result["requestNo"]
    assert result["createdMode"] == "new_request"
```

- [ ] **步骤 2：运行测试确认失败**

运行：`pytest tests/test_design_upload_import_service.py -v`

预期：失败，提示导入服务不存在。

- [ ] **步骤 3：补充请购主单来源字段**

```python
source_system = Column(String(50), nullable=True, comment="来源系统")
source_type = Column(String(50), nullable=True, comment="来源类型")
change_reason_type = Column(String(50), nullable=True, comment="变更原因主类型")
change_reason_sub_type = Column(String(50), nullable=True, comment="变更原因子类型")
change_reason_text = Column(String(500), nullable=True, comment="变更原因说明")
urgency_level = Column(String(20), nullable=True, comment="紧急程度")
source_file_name = Column(String(255), nullable=True, comment="来源文件名")
```

- [ ] **步骤 4：实现导入服务**

```python
purchase_request = PurchaseRequest(
    request_no=await PurchaseRequestService.generate_request_no(db),
    request_type=1,
    title=f"{mold_code or '未识别模号'}设计上传请购",
    status=0,
    applicant_id=user_id,
    applicant_name=user_name,
    source_system="design_upload",
    source_type=sheet_type,
    source_file_name=session.file_name,
)
db.add(purchase_request)
await db.flush()
```

- [ ] **步骤 5：写入请购明细**

```python
for row in preview_rows:
    db.add(
        PurchaseRequestDetail(
            request_id=purchase_request.id,
            request_no=purchase_request.request_no,
            material_name=row.get("materialName"),
            specification=row.get("specification"),
            quantity=row.get("quantity"),
            unit=row.get("unit"),
            material_category="五金" if sheet_type == "hardware" else "钢料",
            mold_no=mold_code,
            remark=row.get("remark"),
        )
    )
```

- [ ] **步骤 6：更新会话状态**

```python
session.status = "imported"
await db.flush()
```

- [ ] **步骤 7：新增确认导入接口**

```python
@design_upload_controller.post("/confirm-import", summary="确认导入设计上传结果")
async def confirm_design_upload_import(
    request: Request,
    body: DesignUploadConfirmImportRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignUploadImportService.confirm_import_services(
        query_db,
        body.sessionId,
        body.moldCode,
        body.sheetType,
        body.previewRows,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(data=result)
```

- [ ] **步骤 8：运行测试**

运行：`pytest tests/test_design_upload_import_service.py -v`

预期：通过。

- [ ] **步骤 9：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py
git commit -m "feat: import design upload into purchase requests"
```

### 任务 6：实现变更提交 `/design/upload/change-submit`

**涉及文件：**

- 新增：`ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py`
- 修改：`ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`
- 新增：`ruoyi-fastapi-backend/tests/test_design_change_submit_service.py`

- [ ] **步骤 1：先写失败测试**

```python
async def test_change_submit_creates_change_type_purchase_request():
    result = await DesignChangeSubmitService.submit_change_services(
        db=mock_db,
        session_id=1,
        mold_code="M250230-P1",
        sheet_type="hardware",
        change_type="PROCESS_ABNORMAL",
        change_sub_type="machining",
        reason="加工过程中发现设计干涉，需要补采购",
        urgency="加急",
        preview_rows=[{"materialName": "导柱", "specification": "20x120", "quantity": 2}],
        user_id=1,
        user_name="admin",
    )
    assert result["status"] == "change_submitted"
```

- [ ] **步骤 2：运行测试确认失败**

运行：`pytest tests/test_design_change_submit_service.py -v`

预期：失败，提示变更服务不存在。

- [ ] **步骤 3：实现变更型请购服务**

```python
purchase_request = PurchaseRequest(
    request_no=await PurchaseRequestService.generate_request_no(db),
    request_type=2,
    title=f"{mold_code or '未识别模号'}设计变更请购",
    status=0,
    applicant_id=user_id,
    applicant_name=user_name,
    source_system="design_upload",
    source_type=sheet_type,
    change_reason_type=change_type,
    change_reason_sub_type=change_sub_type,
    change_reason_text=reason,
    urgency_level=urgency,
)
```

- [ ] **步骤 4：复用明细写入逻辑**

```python
await DesignUploadImportService.create_request_details(
    db,
    purchase_request.id,
    purchase_request.request_no,
    mold_code,
    sheet_type,
    preview_rows,
)
```

- [ ] **步骤 5：更新会话状态**

```python
session.status = "change_submitted"
await db.flush()
```

- [ ] **步骤 6：新增变更提交接口**

```python
@design_upload_controller.post("/change-submit", summary="提交设计变更请购")
async def submit_design_upload_change(
    request: Request,
    body: DesignUploadChangeSubmitRequestModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await DesignChangeSubmitService.submit_change_services(
        query_db,
        body.sessionId,
        body.moldCode,
        body.sheetType,
        body.changeType,
        body.changeSubType,
        body.reason,
        body.urgency,
        body.previewRows,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(data=result)
```

- [ ] **步骤 7：运行测试**

运行：`pytest tests/test_design_change_submit_service.py -v`

预期：通过。

- [ ] **步骤 8：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py ruoyi-fastapi-backend/tests/test_design_change_submit_service.py
git commit -m "feat: add design upload change submit flow"
```

### 任务 7：实现前端上传区和结果卡片

**涉及文件：**

- 新增：`ruoyi-fastapi-frontend/src/api/design/upload.js`
- 新增：`ruoyi-fastapi-frontend/src/views/design/upload/components/UploadDropZone.vue`
- 新增：`ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue`
- 新增：`ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue`
- 新增：`ruoyi-fastapi-frontend/src/views/design/upload/components/ChangeReasonPanel.vue`
- 修改：`ruoyi-fastapi-frontend/src/views/design/upload/index.vue`

- [ ] **步骤 1：先写前端接口文件**

```javascript
import request from "@/utils/request";

export function parseDesignUpload(formData) {
  return request({
    url: "/design/upload/parse",
    method: "post",
    data: formData,
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export function validateDesignUpload(data) {
  return request({
    url: "/design/upload/ai-check",
    method: "post",
    data,
  });
}

export function confirmDesignUploadImport(data) {
  return request({
    url: "/design/upload/confirm-import",
    method: "post",
    data,
  });
}

export function submitDesignUploadChange(data) {
  return request({
    url: "/design/upload/change-submit",
    method: "post",
    data,
  });
}
```

- [ ] **步骤 2：实现页面主结构**

```vue
<template>
  <div class="design-upload-page">
    <upload-drop-zone
      :sheet-type="sheetType"
      :uploading="uploading"
      @change-type="sheetType = $event"
      @files-selected="handleFilesSelected"
    />

    <div class="card-list">
      <upload-result-card
        v-for="card in cards"
        :key="card.sessionId"
        :card="card"
        @validate="handleValidateCard"
        @confirm-import="handleConfirmImport"
        @change-submit="handleChangeSubmit"
      />
    </div>
  </div>
</template>
```

- [ ] **步骤 3：实现上传即解析**

```javascript
async function handleFilesSelected(files) {
  for (const file of files) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("sheetType", sheetType.value);
    const response = await parseDesignUpload(formData);
    cards.value.unshift(normalizeCard(response.data || response));
  }
}
```

- [ ] **步骤 4：实现结果卡片**

```vue
<el-input
  v-model="localCard.moldCode"
  placeholder="请输入模具号"
  :class="{ 'is-invalid': !localCard.moldCodeMatched && !localCard.moldCode }"
/>
<upload-preview-table :rows="card.previewRows" />
<div class="card-actions">
  <el-button @click="$emit('validate', localCard)">AI校验</el-button>
  <el-button type="primary" @click="$emit('confirm-import', localCard)">确认导入</el-button>
  <el-button type="warning" @click="showChangePanel = true">变更提交</el-button>
</div>
```

- [ ] **步骤 5：实现变更提交流程面板**

```javascript
emit("change-submit", {
  sessionId: props.card.sessionId,
  moldCode: localCard.value.moldCode,
  sheetType: props.card.sheetType,
  changeType: form.value.changeType,
  changeSubType: form.value.changeSubType,
  reason: form.value.reason,
  urgency: form.value.urgency,
  previewRows: props.card.previewRows,
});
```

- [ ] **步骤 6：验证前端构建**

运行：`npm run build:prod`

预期：构建通过。

- [ ] **步骤 7：提交**

```bash
git add ruoyi-fastapi-frontend/src/api/design/upload.js ruoyi-fastapi-frontend/src/views/design/upload
git commit -m "feat: add design upload page interactions"
```

### 任务 8：联调与回归验证

**涉及文件：**

- 前后端全部相关文件

- [ ] **步骤 1：运行设计上传相关后端测试**

运行：

```bash
pytest tests/test_design_upload_parse_service.py tests/test_design_upload_import_service.py tests/test_design_change_submit_service.py -v
```

预期：全部通过。

- [ ] **步骤 2：运行采购主链回归测试**

运行：

```bash
pytest tests/test_purchase_request_service.py tests/test_purchase_workbench_service.py -v
```

预期：通过，确认设计上传接入请购后没有破坏采购主链。

- [ ] **步骤 3：运行前端构建**

运行：`npm run build:prod`

预期：通过。

- [ ] **步骤 4：人工冒烟**

```text
1. 打开 设计管理 -> 设计上传
2. 选择“五金清单”上传样例文件
3. 页面生成结果卡片
4. 可手工修正模具号
5. AI校验可返回规则提示
6. 点击确认导入后返回请购单号
7. 点击变更提交后返回变更型请购单号
8. 可从采购申请列表打开新建记录
```

- [ ] **步骤 5：最终提交**

```bash
git add ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py ruoyi-fastapi-backend/module_admin/entity/do/design_upload_session_do.py ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py ruoyi-fastapi-backend/sql/2026-05-06_design_upload_menu.sql ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py ruoyi-fastapi-backend/tests/test_design_change_submit_service.py ruoyi-fastapi-frontend/src/api/design/upload.js ruoyi-fastapi-frontend/src/views/design/upload ruoyi-fastapi-frontend/src/router/index.js
git commit -m "feat: complete design upload workflow"
```

## 三、自检

### 覆盖情况

- `设计管理 -> 设计上传`：任务 1
- 上传区保留原页面核心交互：任务 7
- 结果卡片、模具号修正、明细预览：任务 7
- `parse / ai-check / confirm-import / change-submit`：任务 3、4、5、6
- 临时会话表：任务 2
- 导入统一落点到 `purchase_request / purchase_request_detail`：任务 5、6
- 菜单 SQL 落点：已固定为 `ruoyi-fastapi-backend/sql/2026-05-06_design_upload_menu.sql`
- 后端 controller 自动注册：由 `server.py -> auto_register_routers(app)` 处理，无需人工挂载

### 命名一致性

- 前端统一使用：`sessionId`、`sheetType`、`moldCode`、`previewRows`
- 后端 VO 也使用同样的字段名，避免前后端适配层额外转换
- 会话状态统一使用：`parsed`、`validated`、`imported`、`change_submitted`、`failed`

### 方案边界

本计划只覆盖“设计上传”作为采购入口，不包含：

- AI 聊天迁移
- 价格页迁移
- 订单跟踪页迁移
- CAD 拆图和图纸下发

