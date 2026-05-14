# 设计上传页面 V2 分阶段执行计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按 `2026-05-14-design-upload-v2-requirements-plan.md` 重构设计上传页，新增材质密度维护页，并把上传结果按新规则生成采购申请。

**Architecture:** 本次改造按“基础数据 -> 后端解析校验 -> 提交入库 -> 前端交互 -> 审批和供应商排序联动”的顺序推进。先补数据库和材质密度维护闭环，再重构上传解析和确认提交，最后调整页面、审批展示和加急供应商候选排序。

**Tech Stack:** FastAPI, SQLAlchemy Async, PostgreSQL, Vue 3, Element Plus, RuoYi FastAPI frontend request wrapper, Python unittest/pytest, Node test scripts.

---

## 0. 执行边界

### 本计划覆盖

- `设计管理 -> 材质密度` 页面和 CRUD 接口。
- `设计管理 -> 设计上传` 页面 V2 流程。
- 文件内编码重复处理。
- 整单历史重复查重。
- 钢料材料类型算法、密度强校验、工艺字段解析。
- 确认提交生成采购申请、默认交期、业务类型、加急状态。
- 审批页展示业务类型、加急状态、默认交期、总数量。
- 加急单供应商候选排序扩展。

### 本计划不覆盖

- 旧设计变更中心功能重构。
- 采购订单、发货、到货、入库的整体流程重写。
- 在上传页内弹窗维护材质密度。
- 工作日交期规则。默认交期按自然日计算。

## 1. 文件结构

### 后端新增文件

- `ruoyi-fastapi-backend/module_admin/controller/design_density_controller.py`  
  材质密度 CRUD 接口。
- `ruoyi-fastapi-backend/module_admin/dao/design_density_dao.py`  
  材质密度查询、新增、编辑、删除 DAO。
- `ruoyi-fastapi-backend/module_admin/service/design_density_service.py`  
  材质密度业务校验、规范化和唯一性判断。
- `ruoyi-fastapi-backend/module_admin/entity/vo/design_density_vo.py`  
  材质密度查询、保存、返回 VO。
- `ruoyi-fastapi-backend/sql/2026-05-14_design_upload_v2.sql`  
  字段、菜单、权限 SQL。
- `ruoyi-fastapi-backend/tests/test_design_density_service.py`  
  材质密度服务测试。

### 后端修改文件

- `ruoyi-fastapi-backend/module_admin/entity/do/material_density_do.py`  
  如决定支持软删除或状态，在此补字段；首版不强制。
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py`  
  增加 `design_order_type` ORM 字段。
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py`  
  增加钢料工艺字段 ORM 映射。
- `ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py`  
  增加 `design_order_type`、`urgency_level`、重复命中信息、总数量、默认交期字段。
- `ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`  
  删除上传页使用的变更提交路径，确认提交入参改为 V2。
- `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`  
  文件内编码处理、钢料工艺字段、密度强校验、整单查重。
- `ruoyi-fastapi-backend/module_admin/service/design_upload_validation_service.py`  
  保留基础行校验，避免与 parse 中硬校验重复冲突。
- `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`  
  确认提交兜底查重、密度校验、默认交期、字段入库。
- `ruoyi-fastapi-backend/module_admin/service/design_change_submit_service.py`  
  上传页不再使用；如保留，仅作为历史兼容服务。
- `ruoyi-fastapi-backend/module_admin/service/purchase_approval_service.py`  
  审批详情增加业务类型、加急、总数量展示数据。
- `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`  
  加急单候选供应商排序权重扩展。

### 后端测试修改或新增

- `ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`
- `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`
- `ruoyi-fastapi-backend/tests/test_design_upload_validation_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_approval_service.py`
- `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`

### 前端新增文件

- `ruoyi-fastapi-frontend/src/api/design/density.js`
- `ruoyi-fastapi-frontend/src/views/design/density/index.vue`

### 前端修改文件

- `ruoyi-fastapi-frontend/src/api/design/upload.js`
- `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadDropZone.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue`
- `ruoyi-fastapi-frontend/src/views/design/upload/components/ChangeReasonPanel.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/approval/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`

### 前端测试修改或新增

- `ruoyi-fastapi-frontend/tests/design-upload-page.test.mjs`
- `ruoyi-fastapi-frontend/tests/design-density-page.test.mjs`

---

## Phase 1: 数据库和主数据维护基础

**目标:** 先补齐上传 V2 需要的字段、菜单、权限，并提供材质密度维护闭环。

**验收:** 能通过接口新增、编辑、查询、删除材质密度；采购申请和明细 ORM 已包含 V2 字段；菜单 SQL 包含设计上传和材质密度权限。

### Task 1.1: 数据库迁移 SQL

**Files:**
- Create: `ruoyi-fastapi-backend/sql/2026-05-14_design_upload_v2.sql`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`

- [ ] **Step 1: 写失败测试，确认 ORM 字段存在**

在 `test_design_upload_import_service.py` 增加测试：

```python
def test_purchase_request_has_design_order_type_field(self):
    from module_admin.entity.do.purchase_request_do import PurchaseRequest

    columns = PurchaseRequest.__table__.columns.keys()
    self.assertIn("design_order_type", columns)


def test_purchase_request_detail_has_steel_process_fields(self):
    from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail

    columns = PurchaseRequestDetail.__table__.columns.keys()
    self.assertIn("milling_surface", columns)
    self.assertIn("grinding", columns)
    self.assertIn("chamfer_c", columns)
    self.assertIn("angle_degree", columns)
    self.assertIn("deep_cooling", columns)
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_purchase_request_has_design_order_type_field tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_purchase_request_detail_has_steel_process_fields
```

Expected: FAIL，提示字段不存在。

- [ ] **Step 3: 新增 SQL**

`2026-05-14_design_upload_v2.sql` 内容包含：

```sql
ALTER TABLE purchase_request
ADD COLUMN IF NOT EXISTS design_order_type VARCHAR(50);

COMMENT ON COLUMN purchase_request.design_order_type IS '设计上传业务类型：新模/客户设变/过程异常/制成改善';

ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS milling_surface VARCHAR(50),
ADD COLUMN IF NOT EXISTS grinding VARCHAR(50),
ADD COLUMN IF NOT EXISTS chamfer_c VARCHAR(50),
ADD COLUMN IF NOT EXISTS angle_degree VARCHAR(50),
ADD COLUMN IF NOT EXISTS deep_cooling VARCHAR(50);

COMMENT ON COLUMN purchase_request_detail.milling_surface IS '钢料铣面';
COMMENT ON COLUMN purchase_request_detail.grinding IS '钢料研磨';
COMMENT ON COLUMN purchase_request_detail.chamfer_c IS '钢料倒角C';
COMMENT ON COLUMN purchase_request_detail.angle_degree IS '钢料度数';
COMMENT ON COLUMN purchase_request_detail.deep_cooling IS '钢料深冷';
```

同一 SQL 文件追加菜单权限：

```sql
WITH design_parent AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计管理' AND parent_id = 0
    LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '材质密度',
    menu_id,
    2,
    'density',
    'design/density/index',
    '',
    'DesignDensity',
    1,
    0,
    'C',
    '0',
    '0',
    'design:density:list',
    'dict',
    'admin',
    NOW(),
    '设计管理材质密度维护'
FROM design_parent
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:list');
```

追加按钮权限：

```sql
WITH density_menu AS (
    SELECT menu_id FROM sys_menu WHERE perms = 'design:density:list' LIMIT 1
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '材质密度新增', menu_id, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:density:add', '#', 'admin', NOW(), ''
FROM density_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:add');

WITH density_menu AS (
    SELECT menu_id FROM sys_menu WHERE perms = 'design:density:list' LIMIT 1
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '材质密度编辑', menu_id, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:density:edit', '#', 'admin', NOW(), ''
FROM density_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:edit');

WITH density_menu AS (
    SELECT menu_id FROM sys_menu WHERE perms = 'design:density:list' LIMIT 1
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '材质密度删除', menu_id, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:density:remove', '#', 'admin', NOW(), ''
FROM density_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:remove');
```

- [ ] **Step 4: 修改 ORM 字段**

在 `PurchaseRequest` 增加：

```python
design_order_type = Column(String(50), nullable=True, comment="Design upload business type")
```

在 `PurchaseRequestDetail` 增加：

```python
milling_surface = Column(String(50), nullable=True, comment="Steel milling surface")
grinding = Column(String(50), nullable=True, comment="Steel grinding")
chamfer_c = Column(String(50), nullable=True, comment="Steel chamfer C")
angle_degree = Column(String(50), nullable=True, comment="Steel angle degree")
deep_cooling = Column(String(50), nullable=True, comment="Steel deep cooling")
```

- [ ] **Step 5: 运行测试确认通过**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_purchase_request_has_design_order_type_field tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_purchase_request_detail_has_steel_process_fields
```

Expected: PASS。

- [ ] **Step 6: 提交**

```powershell
git add ruoyi-fastapi-backend/sql/2026-05-14_design_upload_v2.sql ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_detail_do.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py
git commit -m "feat: add design upload v2 schema fields"
```

### Task 1.2: 材质密度 CRUD 后端

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/design_density_vo.py`
- Create: `ruoyi-fastapi-backend/module_admin/dao/design_density_dao.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/design_density_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/controller/design_density_controller.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_density_service.py`

- [ ] **Step 1: 写失败测试**

创建 `test_design_density_service.py`，覆盖：

```python
class DesignDensityServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_normalize_material_mark_matches_case_and_spaces(self):
        self.assertEqual(DesignDensityService.normalize_material_mark(" skh-51 "), "SKH-51")
        self.assertEqual(DesignDensityService.normalize_material_mark("ＳＫＨ-５１"), "SKH-51")

    def test_validate_density_rejects_zero(self):
        with self.assertRaises(Exception) as context:
            DesignDensityService.validate_density_value(0)
        self.assertIn("密度必须大于 0", str(context.exception))

    async def test_add_rejects_normalized_duplicate(self):
        db = FakeDensityDb(existing=[("SKH-51", 8.25)])
        with self.assertRaises(Exception) as context:
            await DesignDensityService.add_density_services(
                db,
                DesignDensitySaveModel(material_mark=" skh-51 ", density=8.25),
                user_id=1,
            )
        self.assertIn("材质已存在", str(context.exception))
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_density_service
```

Expected: FAIL，提示服务或 VO 不存在。

- [ ] **Step 3: 实现 VO**

`design_density_vo.py` 定义：

```python
class DesignDensityQueryModel(BaseModel):
    material_mark: str | None = Field(default=None, description="Material mark")
    page_num: int = Field(default=1, description="Page number")
    page_size: int = Field(default=10, description="Page size")


class DesignDensitySaveModel(BaseModel):
    material_mark: str = Field(description="Material mark")
    density: Decimal = Field(description="Density")


class DesignDensityModel(BaseModel):
    id: int
    material_mark: str
    density: Decimal
    created_at: datetime | None = None
    updated_at: datetime | None = None
```

- [ ] **Step 4: 实现 DAO**

DAO 需要提供：

```python
async def list_density(db: AsyncSession, query: DesignDensityQueryModel) -> list[MaterialDensity]
async def get_by_id(db: AsyncSession, density_id: int) -> MaterialDensity | None
async def get_by_normalized_mark(db: AsyncSession, normalized_mark: str) -> MaterialDensity | None
async def add_density(db: AsyncSession, entity: MaterialDensity) -> MaterialDensity
async def update_density(db: AsyncSession, entity: MaterialDensity, payload: dict) -> None
async def delete_density(db: AsyncSession, density_id: int) -> None
```

`get_by_normalized_mark` 首版可拉取 `material_mark` 后在服务层规范化比较；如果数据量变大，再加规范化字段或函数索引。

- [ ] **Step 5: 实现 service**

`DesignDensityService` 必须包含：

```python
@classmethod
def normalize_material_mark(cls, value: str | None) -> str:
    text = DesignUploadParseService._normalize_text(str(value or ""))
    return text.upper().replace(" ", "")

@classmethod
def validate_density_value(cls, value) -> Decimal:
    density = Decimal(str(value))
    if density <= 0:
        raise ServiceException("密度必须大于 0")
    return density
```

新增、编辑时：

- 材质名不能为空。
- 密度必须大于 0。
- 规范化材质名不能重复。

- [ ] **Step 6: 实现 controller**

接口建议：

```text
GET    /design/density/list
GET    /design/density/{density_id}
POST   /design/density
PUT    /design/density/{density_id}
DELETE /design/density/{density_id}
```

权限：

- `design:density:list`
- `design:density:add`
- `design:density:edit`
- `design:density:remove`

- [ ] **Step 7: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_density_service
```

Expected: PASS。

- [ ] **Step 8: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/entity/vo/design_density_vo.py ruoyi-fastapi-backend/module_admin/dao/design_density_dao.py ruoyi-fastapi-backend/module_admin/service/design_density_service.py ruoyi-fastapi-backend/module_admin/controller/design_density_controller.py ruoyi-fastapi-backend/tests/test_design_density_service.py
git commit -m "feat: add design material density maintenance api"
```

---

## Phase 2: 上传解析和校验内核

**目标:** 后端 parse 阶段完成文件内编码处理、钢料字段解析、材料类型计算、密度强校验、整单重复判断。

**验收:** `/design/upload/parse` 返回符合 V2 的卡片数据；重复和缺密度时 `canImport=false`；编码相似但内容不同只警告。

### Task 2.1: 文件内编码重复处理

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: 写失败测试**

增加测试：

```python
def test_clean_hardware_rows_filters_same_normalized_code_with_same_content(self):
    rows = [
        {"rowIndex": 1, "item_code_full": "A0-123", "item_name": "Pin", "spec_raw": "10x20", "qty": 1},
        {"rowIndex": 2, "item_code_full": "AO123", "item_name": "Pin", "spec_raw": "10x20", "qty": 1.0},
    ]

    cleaned, report = DesignUploadParseService._dedupe_current_file_codes(rows)

    self.assertEqual(len(cleaned), 1)
    self.assertIn("文件内重复编码已过滤", report[0])


def test_clean_hardware_rows_warns_same_normalized_code_with_different_content(self):
    rows = [
        {"rowIndex": 1, "item_code_full": "A0-123", "item_name": "Pin", "spec_raw": "10x20", "qty": 1},
        {"rowIndex": 2, "item_code_full": "AO123", "item_name": "Pin", "spec_raw": "12x20", "qty": 1},
    ]

    cleaned, report = DesignUploadParseService._dedupe_current_file_codes(rows)

    self.assertEqual(len(cleaned), 2)
    self.assertTrue(any("疑似编码录入错误" in item for item in report))
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_parse_service.DesignUploadParseServiceTestCase.test_clean_hardware_rows_filters_same_normalized_code_with_same_content tests.test_design_upload_parse_service.DesignUploadParseServiceTestCase.test_clean_hardware_rows_warns_same_normalized_code_with_different_content
```

Expected: FAIL，提示 `_dedupe_current_file_codes` 不存在。

- [ ] **Step 3: 实现编码规范化和过滤**

在 `DesignUploadParseService` 增加：

```python
@classmethod
def _normalize_item_code_for_dedupe(cls, value: str | None) -> str:
    normalized = cls._normalize_text(str(value or "")).upper()
    normalized = normalized.replace("O", "0")
    return re.sub(r"[\s\-_]+", "", normalized)

@classmethod
def _row_content_key_for_code_dedupe(cls, row: dict) -> tuple:
    return (
        cls._normalize_text(str(row.get("item_name") or "")).upper(),
        cls._normalize_text(str(row.get("spec_raw") or row.get("specification") or "")).upper(),
        cls._normalize_text(str(row.get("material_mark") or "")).upper(),
        cls._normalize_text(str(row.get("material_type") or "")).upper(),
        cls._normalize_quantity(row.get("qty", row.get("quantity"))),
    )
```

并增加 `_dedupe_current_file_codes(rows)`，返回 `(cleaned_rows, warnings)`。

- [ ] **Step 4: 接入硬件和钢料清洗流程**

在 `_clean_hardware_rows` 和 `_clean_steel_rows` 之后调用统一去重逻辑，确保当前文件内重复编码在整单指纹前被处理。

- [ ] **Step 5: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_parse_service
```

Expected: PASS。

- [ ] **Step 6: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py
git commit -m "feat: dedupe design upload rows by normalized item code"
```

### Task 2.2: 钢料字段解析、材料类型和密度强校验

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: 写失败测试**

测试钢料新字段：

```python
async def test_build_parse_result_extracts_steel_process_columns(self):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["序号", "编码", "名称", "材质", "规格", "数量", "铣面", "研磨", "倒角C", "度数", "深冷", "备注"])
    worksheet.append([1, "U1-01", "Upper Plate", "45#", "100L*50W*10T", 1, "是", "否", "C1", "45", "是", "test remark"])
    buffer = io.BytesIO()
    workbook.save(buffer)

    with patch.object(DesignUploadParseService, "_load_steel_density_map", AsyncMock(return_value={"45#": 7.85})):
        result = await DesignUploadParseService.build_parse_result(
            db=object(),
            file=DummyUploadFile("M260013-P3-steel.xlsx", buffer.getvalue()),
            sheet_type="steel",
            user_id=1,
        )

    row = result.preview_rows[0]
    self.assertEqual(row["milling_surface"], "是")
    self.assertEqual(row["grinding"], "否")
    self.assertEqual(row["chamfer_c"], "C1")
    self.assertEqual(row["angle_degree"], "45")
    self.assertEqual(row["deep_cooling"], "是")
    self.assertEqual(row["remark"], "test remark")
```

测试缺密度：

```python
async def test_build_parse_result_blocks_steel_without_density(self):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["序号", "编码", "名称", "材质", "规格", "数量"])
    worksheet.append([1, "U1-01", "Upper Plate", "NEW-MARK", "100L*50W*10T", 1])
    buffer = io.BytesIO()
    workbook.save(buffer)

    with patch.object(DesignUploadParseService, "_load_steel_density_map", AsyncMock(return_value={})):
        result = await DesignUploadParseService.build_parse_result(
            db=object(),
            file=DummyUploadFile("M260013-P3-steel.xlsx", buffer.getvalue()),
            sheet_type="steel",
            user_id=1,
        )

    self.assertFalse(result.can_import)
    self.assertTrue(any("未维护密度材质" in item for item in result.errors))
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_parse_service.DesignUploadParseServiceTestCase.test_build_parse_result_extracts_steel_process_columns tests.test_design_upload_parse_service.DesignUploadParseServiceTestCase.test_build_parse_result_blocks_steel_without_density
```

Expected: FAIL。

- [ ] **Step 3: 扩展钢料表头识别**

在 `STEEL_HEADER_KEYWORDS` 增加：

```python
"milling_surface": ["铣面"],
"grinding": ["研磨"],
"chamfer_c": ["倒角C"],
"angle_degree": ["度数"],
"deep_cooling": ["深冷"],
```

在 `_parse_steel_rows_by_header` 写入同名字段。

- [ ] **Step 4: 改造密度匹配**

保留 `_match_density` 默认值给旧兼容场景使用，新增严格方法：

```python
@classmethod
def _match_required_density(cls, material_mark: str, density_map: dict[str, float]) -> float | None:
    normalized = cls._normalize_density_key(material_mark)
    normalized_map = {cls._normalize_density_key(key): value for key, value in (density_map or {}).items()}
    if normalized in normalized_map:
        return normalized_map[normalized]
    for name, density in normalized_map.items():
        if name and (name in normalized or normalized in name):
            return density
    return None
```

设计上传钢料重量计算调用严格密度；找不到密度时记录缺失材质并使 `can_import=false`。

- [ ] **Step 5: 材料类型算法收敛**

更新 `_detect_steel_material_type`：

```python
if has_diameter_symbol and len(parts) >= 3:
    return "圆环"
if has_diameter_symbol and len(parts) >= 2:
    return "圆料"
if len(parts) >= 3:
    return "方料"
return "方料"
```

无法可靠识别时追加 warning。

- [ ] **Step 6: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_parse_service
```

Expected: PASS。

- [ ] **Step 7: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py
git commit -m "feat: parse steel process fields and require material density"
```

### Task 2.3: 整单指纹查重

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: 写失败测试**

增加纯函数测试：

```python
def test_build_upload_fingerprint_ignores_row_order_and_numeric_format(self):
    rows_a = [
        {"item_code_full": "B-01", "item_name": "B", "spec_raw": "20", "qty": 1},
        {"item_code_full": "A-01", "item_name": "A", "spec_raw": "10", "qty": 1.0},
    ]
    rows_b = [
        {"item_code_full": "A-01", "item_name": "A", "spec_raw": "10", "qty": "1"},
        {"item_code_full": "B-01", "item_name": "B", "spec_raw": "20", "qty": "1.0"},
    ]

    self.assertEqual(
        DesignUploadParseService._build_upload_fingerprint("steel", "M260013-P3", rows_a),
        DesignUploadParseService._build_upload_fingerprint("steel", "M260013-P3", rows_b),
    )
```

增加命中历史测试，使用 fake db 返回历史 request/detail。

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_parse_service.DesignUploadParseServiceTestCase.test_build_upload_fingerprint_ignores_row_order_and_numeric_format
```

Expected: FAIL。

- [ ] **Step 3: 实现指纹函数**

增加：

```python
@classmethod
def _build_upload_fingerprint(cls, sheet_type: str, mold_code: str | None, rows: list[dict]) -> str:
    payload = {
        "sheetType": cls._normalize_text(sheet_type).lower(),
        "moldCode": cls._normalize_text(mold_code or "").upper(),
        "rows": sorted([cls._fingerprint_row(row) for row in rows], key=lambda item: json.dumps(item, sort_keys=True)),
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
```

`_fingerprint_row` 包含需求文档列出的字段。

- [ ] **Step 4: 实现历史查重**

新增 `_get_duplicate_upload_context(db, sheet_type, mold_code, preview_rows)`：

- 查询 `source_system='design_upload'`、`source_type` 同类型、未删除的 `purchase_request`。
- 拉取每个 request 的 `purchase_request_detail`。
- 用历史明细生成指纹并比较。
- 返回 `{"isDuplicate": True, "requestNo": "..."}` 或 `{"isDuplicate": False}`。

- [ ] **Step 5: 接入 build_parse_result**

在 preview rows 清洗完成、密度校验完成后调用整单查重。命中时：

- `errors.append("重复上传：该设计清单已存在，请勿重复导入")`
- `can_import = False`
- response 带重复 requestNo。

- [ ] **Step 6: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_parse_service
```

Expected: PASS。

- [ ] **Step 7: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py
git commit -m "feat: block duplicate design upload by full-order fingerprint"
```

---

## Phase 3: 确认提交和采购申请落库

**目标:** 确认提交接口按 V2 入参生成采购申请，兜底查重和密度校验，保存业务类型、加急、默认交期、钢料工艺字段。

**验收:** 确认提交后 `purchase_request` 和 `purchase_request_detail` 含全部 V2 字段；重复和缺密度不能绕过 parse 直接提交。

### Task 3.1: VO 和 controller 入参改造

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`

- [ ] **Step 1: 写失败测试**

在 import service 测试中直接调用服务，确保新参数必需：

```python
async def test_confirm_import_requires_design_order_type(self):
    db = FakeDb()
    session = SimpleNamespace(file_name="material.xlsx", status="parsed")

    with patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)):
        with self.assertRaises(Exception) as context:
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=1,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[],
                user_id=1,
                user_name="admin",
                design_order_type="",
                urgency_level="普通",
            )

    self.assertIn("业务类型不能为空", str(context.exception))
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_confirm_import_requires_design_order_type
```

Expected: FAIL。

- [ ] **Step 3: 修改 VO**

`DesignUploadConfirmImportRequestModel` 增加：

```python
design_order_type: str = Field(description="Design order type")
urgency_level: str = Field(default="普通", description="Urgency level")
```

删除上传页已不用的 `import_mode` 和 `has_existing_purchase_context` 分支入参，或保留但不在前端使用。

- [ ] **Step 4: 修改 controller 调用**

`confirm_design_upload_import` 调用服务时传入：

```python
body.design_order_type,
body.urgency_level,
```

- [ ] **Step 5: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service
```

Expected: PASS。

- [ ] **Step 6: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/entity/vo/design_upload_vo.py ruoyi-fastapi-backend/module_admin/controller/design_upload_controller.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py
git commit -m "feat: accept design upload v2 submit fields"
```

### Task 3.2: 默认交期和字段入库

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`

- [ ] **Step 1: 写失败测试**

```python
async def test_confirm_import_sets_design_type_urgency_and_two_day_default_delivery(self):
    db = FakeDb()
    session = SimpleNamespace(file_name="material.xlsx", status="parsed")

    with (
        patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
        patch("module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no", AsyncMock(return_value="PR202605140001")),
        patch("module_admin.service.design_upload_import_service.datetime") as mock_datetime,
    ):
        mock_datetime.now.return_value = datetime(2026, 5, 14, 9, 0, 0)
        result = await DesignUploadImportService.confirm_import_services(
            db=db,
            session_id=1,
            mold_code="M260013-P3",
            sheet_type="steel",
            preview_rows=[{"item_name": "A", "spec_raw": "100L*50W*10T", "qty": 10, "material_mark": "45#"}],
            user_id=1,
            user_name="admin",
            design_order_type="新模",
            urgency_level="普通",
        )

    purchase_request = db.added[0]
    self.assertEqual(purchase_request.design_order_type, "新模")
    self.assertEqual(purchase_request.urgency_level, "普通")
    self.assertEqual(purchase_request.expected_date.date().isoformat(), "2026-05-16")
```

再写 `qty=11` 期望 `2026-05-17`。

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_confirm_import_sets_design_type_urgency_and_two_day_default_delivery
```

Expected: FAIL。

- [ ] **Step 3: 实现默认交期**

新增：

```python
@classmethod
def _sum_preview_quantity(cls, preview_rows: list[dict]) -> float:
    total = 0.0
    for row in preview_rows:
        try:
            total += float(row.get("qty", row.get("quantity")) or 0)
        except (TypeError, ValueError):
            continue
    return total

@classmethod
def _build_default_expected_date(cls, preview_rows: list[dict], base_time: datetime | None = None) -> datetime:
    current = base_time or datetime.now()
    days = 3 if cls._sum_preview_quantity(preview_rows) > 10 else 2
    return current + timedelta(days=days)
```

- [ ] **Step 4: 写入采购申请头**

创建 `PurchaseRequest` 时设置：

```python
design_order_type=design_order_type,
urgency_level=urgency_level or "普通",
expected_date=cls._build_default_expected_date(preview_rows),
source_system="design_upload",
source_type=sheet_type,
```

- [ ] **Step 5: 写入钢料工艺字段**

`create_request_details` 中设置：

```python
milling_surface=str(row.get("milling_surface") or "").strip() or None,
grinding=str(row.get("grinding") or "").strip() or None,
chamfer_c=str(row.get("chamfer_c") or "").strip() or None,
angle_degree=str(row.get("angle_degree") or "").strip() or None,
deep_cooling=str(row.get("deep_cooling") or "").strip() or None,
```

- [ ] **Step 6: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service
```

Expected: PASS。

- [ ] **Step 7: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py
git commit -m "feat: save design upload v2 request metadata"
```

### Task 3.3: 提交接口兜底查重和密度校验

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_upload_import_service.py`

- [ ] **Step 1: 写失败测试**

```python
async def test_confirm_import_rejects_duplicate_fingerprint(self):
    db = FakeDb()
    session = SimpleNamespace(file_name="material.xlsx", status="parsed")

    with (
        patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
        patch.object(DesignUploadParseService, "_get_duplicate_upload_context", AsyncMock(return_value={"isDuplicate": True, "requestNo": "PR-OLD"})),
    ):
        with self.assertRaises(Exception) as context:
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=1,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[{"item_name": "A", "spec_raw": "100L*50W*10T", "qty": 1, "material_mark": "45#"}],
                user_id=1,
                user_name="admin",
                design_order_type="新模",
                urgency_level="普通",
            )

    self.assertIn("重复上传", str(context.exception))
    self.assertEqual(db.added, [])
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service.DesignUploadImportServiceTestCase.test_confirm_import_rejects_duplicate_fingerprint
```

Expected: FAIL。

- [ ] **Step 3: 服务层兜底**

`confirm_import_services` 开头执行：

```python
duplicate_context = await DesignUploadParseService._get_duplicate_upload_context(db, sheet_type, mold_code, preview_rows)
if duplicate_context.get("isDuplicate"):
    raise ServiceException(f"重复上传：该设计清单已存在，请勿重复导入（{duplicate_context.get('requestNo')}）")
```

钢料时调用密度校验 helper，缺失时 raise `ServiceException`。

- [ ] **Step 4: 运行测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_upload_import_service
```

Expected: PASS。

- [ ] **Step 5: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py
git commit -m "feat: guard design upload submit against duplicates and missing density"
```

---

## Phase 4: 前端上传页和材质密度页

**目标:** 页面按新流程展示；删除变更提交入口；材质密度页可维护密度；上传预览字段符合只读/可选规则。

**验收:** 前端构建通过；上传页没有变更提交；业务类型和加急在解析后显示；材质密度页能走列表、新增、编辑、删除。

### Task 4.1: 材质密度前端页面

**Files:**
- Create: `ruoyi-fastapi-frontend/src/api/design/density.js`
- Create: `ruoyi-fastapi-frontend/src/views/design/density/index.vue`
- Test: `ruoyi-fastapi-frontend/tests/design-density-page.test.mjs`

- [ ] **Step 1: 写失败测试**

`design-density-page.test.mjs` 检查：

```javascript
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(resolve("ruoyi-fastapi-frontend/src/views/design/density/index.vue"), "utf8");

assert.match(source, /材质密度/);
assert.match(source, /materialMark/);
assert.match(source, /density/);
assert.match(source, /design:density:add/);
assert.match(source, /design:density:edit/);
assert.match(source, /design:density:remove/);
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
node tests/design-density-page.test.mjs
```

Expected: FAIL，文件不存在。

- [ ] **Step 3: 新增 API**

`density.js` 提供：

```javascript
export function listDesignDensity(query) { return request({ url: "/design/density/list", method: "get", params: query }); }
export function getDesignDensity(id) { return request({ url: `/design/density/${id}`, method: "get" }); }
export function addDesignDensity(data) { return request({ url: "/design/density", method: "post", data }); }
export function updateDesignDensity(id, data) { return request({ url: `/design/density/${id}`, method: "put", data }); }
export function delDesignDensity(id) { return request({ url: `/design/density/${id}`, method: "delete" }); }
```

- [ ] **Step 4: 新增页面**

页面包含：

- 查询表单：材质。
- 表格列：材质、密度、创建时间、更新时间、操作。
- 弹窗表单：材质、密度。
- 校验：材质必填、密度必填且大于 0。

- [ ] **Step 5: 运行测试和构建**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
node tests/design-density-page.test.mjs
cmd /c npm run build:prod
```

Expected: PASS，build 成功。

- [ ] **Step 6: 提交**

```powershell
git add ruoyi-fastapi-frontend/src/api/design/density.js ruoyi-fastapi-frontend/src/views/design/density/index.vue ruoyi-fastapi-frontend/tests/design-density-page.test.mjs
git commit -m "feat: add design material density page"
```

### Task 4.2: 上传页流程和卡片调整

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/api/design/upload.js`
- Modify: `ruoyi-fastapi-frontend/src/views/design/upload/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadDropZone.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue`
- Delete or orphan from page: `ruoyi-fastapi-frontend/src/views/design/upload/components/ChangeReasonPanel.vue`
- Test: `ruoyi-fastapi-frontend/tests/design-upload-page.test.mjs`

- [ ] **Step 1: 写失败测试**

更新 `design-upload-page.test.mjs`：

```javascript
const page = readFileSync(resolve("ruoyi-fastapi-frontend/src/views/design/upload/index.vue"), "utf8");
const card = readFileSync(resolve("ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue"), "utf8");
const table = readFileSync(resolve("ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue"), "utf8");

assert.doesNotMatch(page, /submitDesignUploadChange/);
assert.doesNotMatch(card, /change-submit/);
assert.doesNotMatch(card, /ChangeReasonPanel/);
assert.match(card, /designOrderType/);
assert.match(card, /urgencyLevel/);
assert.match(card, /新模/);
assert.match(card, /普通/);
assert.match(table, /milling_surface/);
assert.match(table, /grinding/);
assert.match(table, /chamfer_c/);
assert.match(table, /angle_degree/);
assert.match(table, /deep_cooling/);
assert.doesNotMatch(table, /v-model="row.material_type"/);
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
node tests/design-upload-page.test.mjs
```

Expected: FAIL。

- [ ] **Step 3: 调整 API**

删除或停止导出 `submitDesignUploadChange`。`confirmDesignUploadImport` 入参改用：

```javascript
{
  sessionId,
  sheetType,
  moldCode,
  designOrderType,
  urgencyLevel,
  previewRows
}
```

- [ ] **Step 4: 调整主页面**

上传前只向 parse 发送：

```javascript
formData.append("file", file);
formData.append("sheetType", sheetType.value);
```

确认提交时从 card 读取：

```javascript
designOrderType: card.designOrderType || "新模",
urgencyLevel: card.urgencyLevel || "普通",
```

移除 `handleChangeSubmit`。

- [ ] **Step 5: 调整结果卡片**

结果卡片增加：

- 业务类型 select，默认新模，必填。
- 加急状态 radio/select，默认普通。
- 默认交期只读展示。
- 总数量只读展示。
- `确认提交` 按钮在 `canImport=false` 或 errors 存在时禁用。

移除：

- 变更提交按钮。
- ChangeReasonPanel 引用。
- hasExistingPurchaseContext 分支 UI。

- [ ] **Step 6: 调整预览表**

钢料表：

- `material_type` 改成普通文本。
- `post_treatment` 表头改为 `时效处理`，保留可选。
- 新增只读列 `milling_surface/grinding/chamfer_c/angle_degree/deep_cooling/remark`。

五金表：

- 不展示钢料工艺字段。

- [ ] **Step 7: 运行测试和构建**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
node tests/design-upload-page.test.mjs
cmd /c npm run build:prod
```

Expected: PASS，build 成功。

- [ ] **Step 8: 提交**

```powershell
git add ruoyi-fastapi-frontend/src/api/design/upload.js ruoyi-fastapi-frontend/src/views/design/upload ruoyi-fastapi-frontend/tests/design-upload-page.test.mjs
git commit -m "feat: update design upload page to v2 flow"
```

---

## Phase 5: 审批展示和供应商选择联动

**目标:** 审批页展示默认交期和上传业务信息；加急单进入供应商候选排序逻辑。

**验收:** 审批详情能看到业务类型、加急、默认交期、总数量；供应商候选排序能识别加急单并提高交付速度相关权重。

### Task 5.1: 审批展示字段

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_approval_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_approval_vo.py`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/approval/index.vue`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_approval_service.py`

- [ ] **Step 1: 写失败测试**

后端审批详情测试断言返回：

```python
self.assertEqual(result["designOrderType"], "新模")
self.assertEqual(result["urgencyLevel"], "加急")
self.assertEqual(result["expectedDate"], datetime(2026, 5, 17, 9, 0))
self.assertEqual(result["totalQuantity"], 12)
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_purchase_approval_service
```

Expected: FAIL。

- [ ] **Step 3: 后端返回字段**

在 approval service 构造详情时追加：

- `designOrderType`
- `urgencyLevel`
- `expectedDate`
- `totalQuantity`

`totalQuantity` 从采购明细 `quantity` 汇总。

- [ ] **Step 4: 前端展示**

审批页增加描述项或表格摘要：

- 业务类型
- 加急状态
- 默认交期
- 总数量

- [ ] **Step 5: 运行测试和构建**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_purchase_approval_service
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: PASS。

- [ ] **Step 6: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_approval_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_approval_vo.py ruoyi-fastapi-backend/tests/test_purchase_approval_service.py ruoyi-fastapi-frontend/src/views/purchase/approval/index.vue
git commit -m "feat: show design upload delivery fields in approval"
```

### Task 5.2: 加急供应商候选排序扩展

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`

- [ ] **Step 1: 写失败测试**

构造两个候选供应商，一个 `delivery_score` 高、一个价格更优。加急时 delivery 高的候选排前：

```python
def test_urgent_request_prioritizes_fast_delivery_candidate(self):
    candidates = [
        {"partnerId": 1, "partnerName": "Cheap", "priceScore": 95, "deliveryScore": 60},
        {"partnerId": 2, "partnerName": "Fast", "priceScore": 80, "deliveryScore": 95},
    ]

    sorted_rows = PurchaseRequestSupplierMatchService._sort_candidates_for_urgency(candidates, urgency_level="加急")

    self.assertEqual(sorted_rows[0]["partnerName"], "Fast")
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_purchase_request_supplier_match_service
```

Expected: FAIL。

- [ ] **Step 3: 实现排序扩展点**

新增 `_sort_candidates_for_urgency(candidates, urgency_level)`：

- 普通：保持现有排序。
- 加急：提高 `deliveryScore` 或已有交付能力字段权重。
- 如果没有历史交付字段，先按候选记录已有的交付相关字段排序，并在返回结果加 `urgentHint`。

- [ ] **Step 4: 前端提示**

供应商决策页候选列表增加加急提示：

- 加急单显示 `加急：已优先展示交付能力更强的供应商`。
- 候选行展示后端返回的 `urgentHint`。

- [ ] **Step 5: 运行测试和构建**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_purchase_request_supplier_match_service
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: PASS。

- [ ] **Step 6: 提交**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue
git commit -m "feat: prioritize fast suppliers for urgent design uploads"
```

---

## Phase 6: 集成验证和清理

**目标:** 端到端确认 V2 流程完整，旧变更提交入口不会在上传页出现，采购主链不被破坏。

**验收:** 后端相关测试、前端构建、上传页结构测试、材质密度页测试全部通过。

### Task 6.1: 后端回归

**Files:**
- Test only.

- [ ] **Step 1: 运行设计上传相关测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_design_density_service tests.test_design_upload_parse_service tests.test_design_upload_validation_service tests.test_design_upload_import_service
```

Expected: PASS。

- [ ] **Step 2: 运行采购链路相关测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-backend
python -m unittest tests.test_purchase_approval_service tests.test_purchase_request_supplier_match_service
```

Expected: PASS。

- [ ] **Step 3: 记录结果**

在最终提交说明中记录通过的测试命令。

### Task 6.2: 前端回归

**Files:**
- Test only.

- [ ] **Step 1: 运行页面结构测试**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
node tests/design-upload-page.test.mjs
node tests/design-density-page.test.mjs
```

Expected: PASS。

- [ ] **Step 2: 运行构建**

Run:

```powershell
cd D:\wzd\111\management-system\ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: build 成功。

### Task 6.3: 人工冒烟清单

**Files:**
- Manual verification.

- [ ] **Step 1: 材质密度维护**

验证：

```text
1. 打开 设计管理 -> 材质密度
2. 新增材质 SKH-51，密度 8.25
3. 查询 SKH-51
4. 编辑密度
5. 删除或确认删除行为
```

Expected: CRUD 行为符合权限和校验。

- [ ] **Step 2: 钢料上传缺密度**

验证：

```text
1. 上传包含未维护材质的钢料清单
2. 解析结果展示未维护密度材质
3. 确认提交按钮禁用
```

Expected: 不生成采购申请。

- [ ] **Step 3: 钢料上传成功**

验证：

```text
1. 维护所需材质密度
2. 上传钢料清单
3. 检查材料类型只读
4. 检查时效处理可选
5. 检查铣面、研磨、倒角C、度数、深冷、备注只读展示
6. 选择业务类型和加急状态
7. 确认提交
8. 检查生成采购申请号
```

Expected: 采购申请头和明细保存 V2 字段。

- [ ] **Step 4: 整单重复**

验证：

```text
1. 再次上传同一张已成功提交的清单
2. 解析结果提示重复上传
3. 确认提交按钮禁用
```

Expected: 不重复生成采购申请。

- [ ] **Step 5: 同模具同编码但整单不同**

验证：

```text
1. 上传同模具、包含相同编码但整体明细不同的清单
2. 解析不按历史编号过滤
3. 允许提交
```

Expected: 能生成新的采购申请。

### Task 6.4: 最终提交

**Files:**
- All changed files.

- [ ] **Step 1: 检查工作区**

Run:

```powershell
cd D:\wzd\111\management-system
git status --short
```

Expected: 只包含本次设计上传 V2 相关文件。

- [ ] **Step 2: 最终提交**

```powershell
git add ruoyi-fastapi-backend ruoyi-fastapi-frontend doc/w/采购仓储/第7版/2026-05-14-design-upload-v2-phased-execution-plan.md
git commit -m "feat: complete design upload v2 workflow"
```

---

## 自检

### 需求覆盖

- 选择清单类型后上传，再解析预览，再选择业务类型/加急：Phase 4。
- 取消变更提交：Phase 4。
- 整单重复过滤：Phase 2、Phase 3。
- 文件内编码重复过滤和疑似错误警告：Phase 2。
- 材料类型只读算法计算：Phase 2、Phase 4。
- 时效处理可选：Phase 4。
- 新材质密度强校验：Phase 1、Phase 2、Phase 3。
- 材质密度维护页：Phase 1、Phase 4。
- 钢料工艺字段解析、展示、入库：Phase 2、Phase 3、Phase 4。
- 默认交期按 qty 合计计算：Phase 3。
- 审批展示交期、加急、业务类型、总数量：Phase 5。
- 加急供应商排序：Phase 5。

### 风险点

- 当前需求文档建议 `material_density` 首版不强制软删除；如果产品最终要求审计删除，需要在 Phase 1 增加 `is_deleted/status`。
- 默认交期按自然日计算；如果后续改为工作日，需要单独增加日历规则。
- 加急供应商排序依赖现有候选供应商数据质量；首版必须保证排序扩展点存在，即使历史交付能力字段不完整。
