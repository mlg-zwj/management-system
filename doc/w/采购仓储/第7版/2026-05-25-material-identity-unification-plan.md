# Material Identity Unification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task in the current branch. Steps use checkbox (`- [ ]`) syntax for tracking. Do not create a new worktree unless the user explicitly asks.

**Goal:** Make `模具号 + 零件号 + 材质/物料 + 规格尺寸` resolve to one stable `material` row, with later purchases and inbound records increasing batches and stock instead of creating duplicate material rows.

**Architecture:** Add one backend identity resolver used by design import, purchase requirement detail creation, and inbound fallback. The resolver builds a stable `inventory_identity_key`, finds or creates the matching `material`, and returns the `material_id` plus normalized identity fields. Inbound then only creates `material_batch` rows and refreshes `material.stock_quantity`.

**Tech Stack:** Python 3.11, FastAPI, SQLAlchemy async, Pydantic v2, PostgreSQL, Vue 3, Element Plus, existing Node static page tests.

---

## File Structure

- Modify: `ruoyi-fastapi-backend/module_admin/service/material_service.py`
  - Add shared identity builder and resolver.
  - Add `get_or_create_by_identity_services`.
- Modify: `ruoyi-fastapi-backend/module_admin/dao/material_dao.py`
  - Add lookup helpers for `inventory_identity_key`.
  - Keep DB writes filtered through existing allowed-column behavior.
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
  - During design order import, set `board_part_code`, `inventory_identity_key`, and `material_id` on `purchase_request_detail`.
- Modify: `ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py`
  - During inbound snapshot fill, resolve missing or inconsistent `material_id` by identity before creating batches.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/material_vo.py`
  - Add optional identity input model if needed by resolver tests.
- Create: `ruoyi-fastapi-backend/tests/test_material_identity_service.py`
  - Unit tests for identity key and material reuse.
- Create: `ruoyi-fastapi-backend/tests/test_design_import_material_identity.py`
  - Service-level regression for design import binding.
- Create: `ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py`
  - Service-level regression for inbound fallback reuse.
- Create: `ruoyi-fastapi-backend/sql/2026-05-25_material_identity_unique_index.sql`
  - Safe duplicate inspection and optional unique index DDL.
- Modify: `ruoyi-fastapi-frontend/src/views/master/material/index.vue`
  - Show identity-relevant fields clearly if missing today.
- Modify: `ruoyi-fastapi-frontend/tests/master-material-identity-page.test.mjs`
  - Static page test for material identity fields.

## Identity Rule

Canonical identity fields:

```text
mold_no + board_part_code + material_mark/material_no/material_name + length + width + height + specification + scope_type + shared_group_code
```

Canonical key format:

```text
mold:{mold_no}|part:{board_part_code}|material:{material_token}|scope:{scope_type}|group:{shared_group_code}|size:{length}x{width}x{height}|spec:{specification}
```

Rules:

- Trim whitespace.
- Uppercase `mold_no`, `board_part_code`, `material_token`, `scope_type`, `shared_group_code`.
- Normalize dimensions by stripping redundant decimal zeros.
- Use `-` for empty optional segments.
- Prefer `material_mark`; fallback to `material_no`; fallback to `material_name`.
- Do not use supplier, inbound number, order number, price, or batch number in identity.

---

## Task 1: Add Identity Resolver Tests

**Files:**
- Create: `ruoyi-fastapi-backend/tests/test_material_identity_service.py`
- Modify later: `ruoyi-fastapi-backend/module_admin/service/material_service.py`

- [ ] **Step 1: Write failing tests for stable identity keys**

Create `ruoyi-fastapi-backend/tests/test_material_identity_service.py`:

```python
from decimal import Decimal

from module_admin.service.material_service import MaterialService


def test_build_inventory_identity_key_normalizes_mold_part_material_and_size():
    key = MaterialService.build_inventory_identity_key(
        mold_no=" abc-001 ",
        board_part_code=" die-01 ",
        material_token=" cr12mov ",
        scope_type=" part ",
        shared_group_code="",
        length=Decimal("10.000"),
        width=Decimal("20.500"),
        height=Decimal("30.0"),
        specification=" 10*20.5*30 ",
    )

    assert key == "mold:ABC-001|part:DIE-01|material:CR12MOV|scope:PART|group:-|size:10x20.5x30|spec:10*20.5*30"


def test_build_inventory_identity_key_uses_dash_for_missing_optional_values():
    key = MaterialService.build_inventory_identity_key(
        mold_no="M001",
        board_part_code="P001",
        material_token="SKD11",
        scope_type=None,
        shared_group_code=None,
        length=None,
        width=None,
        height=None,
        specification=None,
    )

    assert key == "mold:M001|part:P001|material:SKD11|scope:-|group:-|size:-x-x-|spec:-"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_identity_service.py -q
```

Expected: fails because `MaterialService.build_inventory_identity_key` does not exist.

- [ ] **Step 3: Implement identity helper**

In `ruoyi-fastapi-backend/module_admin/service/material_service.py`, add methods inside `MaterialService`:

```python
    @classmethod
    def _normalize_identity_text(cls, value: object, *, uppercase: bool = True) -> str:
        text = str(value or '').strip()
        if not text:
            return '-'
        return text.upper() if uppercase else text

    @classmethod
    def _normalize_identity_dimension(cls, value: object) -> str:
        if value in (None, ''):
            return '-'
        decimal_value = Decimal(str(value))
        text = format(decimal_value, 'f')
        if '.' in text:
            text = text.rstrip('0').rstrip('.')
        return text or '0'

    @classmethod
    def build_inventory_identity_key(
        cls,
        *,
        mold_no: object,
        board_part_code: object,
        material_token: object,
        scope_type: object = None,
        shared_group_code: object = None,
        length: object = None,
        width: object = None,
        height: object = None,
        specification: object = None,
    ) -> str:
        return '|'.join(
            [
                f"mold:{cls._normalize_identity_text(mold_no)}",
                f"part:{cls._normalize_identity_text(board_part_code)}",
                f"material:{cls._normalize_identity_text(material_token)}",
                f"scope:{cls._normalize_identity_text(scope_type)}",
                f"group:{cls._normalize_identity_text(shared_group_code)}",
                (
                    "size:"
                    f"{cls._normalize_identity_dimension(length)}x"
                    f"{cls._normalize_identity_dimension(width)}x"
                    f"{cls._normalize_identity_dimension(height)}"
                ),
                f"spec:{cls._normalize_identity_text(specification, uppercase=False)}",
            ]
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_identity_service.py -q
```

Expected: 2 passed.

---

## Task 2: Add Material Reuse Resolver

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/material_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/material_dao.py`
- Modify: `ruoyi-fastapi-backend/tests/test_material_identity_service.py`

- [ ] **Step 1: Add failing resolver tests with a fake DAO**

Append to `test_material_identity_service.py`:

```python
import types


class FakeMaterial:
    def __init__(self, material_id):
        self.id = material_id
        self.material_no = f"GL{material_id:06d}"


class FakeDb:
    pass


async def test_resolve_material_by_identity_reuses_existing(monkeypatch):
    async def fake_get_by_inventory_identity_key(db, identity_key):
        assert identity_key == "identity-1"
        return FakeMaterial(88)

    monkeypatch.setattr(
        "module_admin.service.material_service.MaterialDao.get_by_inventory_identity_key",
        fake_get_by_inventory_identity_key,
    )

    result = await MaterialService.resolve_material_by_identity(
        FakeDb(),
        identity_key="identity-1",
        material_name="Cr12MoV",
        material_category="steel_plate",
        material_type="custom",
        ownership_mode="direct_assign",
        specification="10*20*30",
        unit="件",
        mold_id=1,
        part_id=2,
        created_by=100,
    )

    assert result.id == 88


async def test_resolve_material_by_identity_creates_when_missing(monkeypatch):
    created_payload = {}

    async def fake_get_by_inventory_identity_key(db, identity_key):
        return None

    async def fake_add(db, model):
        created_payload.update(model.model_dump())
        return FakeMaterial(99)

    async def fake_generate_material_no(db, material_category):
        return "GL000099"

    monkeypatch.setattr(
        "module_admin.service.material_service.MaterialDao.get_by_inventory_identity_key",
        fake_get_by_inventory_identity_key,
    )
    monkeypatch.setattr("module_admin.service.material_service.MaterialDao.add", fake_add)
    monkeypatch.setattr("module_admin.service.material_service.MaterialService.generate_material_no", fake_generate_material_no)

    result = await MaterialService.resolve_material_by_identity(
        FakeDb(),
        identity_key="identity-2",
        material_name="SKD11",
        material_category="steel_plate",
        material_type="custom",
        ownership_mode="direct_assign",
        specification="20*30*40",
        unit="件",
        mold_id=10,
        part_id=20,
        created_by=7,
    )

    assert result.id == 99
    assert created_payload["inventory_identity_key"] == "identity-2"
    assert created_payload["material_no"] == "GL000099"
    assert created_payload["mold_id"] == 10
    assert created_payload["part_id"] == 20
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_identity_service.py -q
```

Expected: fails because `resolve_material_by_identity` does not exist.

- [ ] **Step 3: Implement resolver**

In `material_service.py`, import `MaterialModel` is already available. Add method inside `MaterialService`:

```python
    @classmethod
    async def resolve_material_by_identity(
        cls,
        db: AsyncSession,
        *,
        identity_key: str,
        material_name: str | None,
        material_category: str | None,
        material_type: str | None,
        ownership_mode: str | None,
        specification: str | None,
        unit: str | None,
        mold_id: int | None,
        part_id: int | None,
        created_by: int | None = None,
    ) -> Material:
        existing = await MaterialDao.get_by_inventory_identity_key(db, identity_key)
        if existing:
            return existing

        model = MaterialModel(
            material_no=await cls.generate_material_no(db, material_category),
            material_name=material_name or identity_key,
            material_category=material_category,
            material_type=material_type,
            ownership_mode=ownership_mode,
            inventory_mode=cls.INVENTORY_MODE_BY_INSTANCE,
            is_standard=0,
            mold_id=mold_id,
            part_id=part_id,
            inventory_identity_key=identity_key,
            specification=specification,
            unit=unit,
            stock_quantity=0,
            status=cls.STATUS_ACTIVE,
            created_by=created_by,
        )
        normalized_model = cls.normalize_model(model)
        return await MaterialDao.add(db, normalized_model)
```

- [ ] **Step 4: Run resolver tests**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_identity_service.py -q
```

Expected: all tests pass.

---

## Task 3: Bind Design Import Details to Existing Material

**Files:**
- Modify: `ruoyi-fastapi-backend/service/design_upload_import_service.py`
- Actually path: `ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py`
- Create: `ruoyi-fastapi-backend/tests/test_design_import_material_identity.py`

- [ ] **Step 1: Write failing service test**

Create `ruoyi-fastapi-backend/tests/test_design_import_material_identity.py`:

```python
from module_admin.service.design_upload_import_service import DesignUploadImportService


def test_design_import_material_identity_uses_item_code_as_board_part_code():
    row = {
        "item_code_full": "DIE-01",
        "item_name": "下模板",
        "material_mark": "Cr12MoV",
        "spec_raw": "10L*20W*30T",
        "qty": 1,
        "unit": "件",
    }

    identity = DesignUploadImportService.build_import_material_identity(
        mold_code="MOLD-001",
        sheet_type="steel",
        row=row,
    )

    assert identity["board_part_code"] == "DIE-01"
    assert identity["material_token"] == "Cr12MoV"
    assert identity["inventory_identity_key"].startswith("mold:MOLD-001|part:DIE-01|material:CR12MOV")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_design_import_material_identity.py -q
```

Expected: fails because `build_import_material_identity` does not exist.

- [ ] **Step 3: Implement import identity builder**

In `design_upload_import_service.py`, add:

```python
    @classmethod
    def build_import_material_identity(cls, mold_code: str | None, sheet_type: str, row: dict) -> dict:
        material_token = str(row.get("material_mark") or row.get("materialNo") or row.get("item_name") or "").strip()
        board_part_code = str(row.get("item_code_full") or row.get("materialNo") or "").strip()
        specification = str(row.get("spec_raw") or row.get("specification") or "").strip()
        identity_key = MaterialService.build_inventory_identity_key(
            mold_no=mold_code,
            board_part_code=board_part_code,
            material_token=material_token,
            scope_type="part" if sheet_type == "steel" else sheet_type,
            shared_group_code=row.get("shared_group_code"),
            length=row.get("length"),
            width=row.get("width"),
            height=row.get("height"),
            specification=specification,
        )
        return {
            "board_part_code": board_part_code,
            "material_token": material_token,
            "specification": specification,
            "inventory_identity_key": identity_key,
        }
```

Also add import:

```python
from module_admin.service.material_service import MaterialService
```

- [ ] **Step 4: Run test to verify builder passes**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_design_import_material_identity.py -q
```

Expected: test passes.

- [ ] **Step 5: Modify `create_request_details` to resolve material**

In `create_request_details`, before `detail = PurchaseRequestDetail(...)`, add:

```python
            identity = cls.build_import_material_identity(mold_code, sheet_type, row)
            material = await MaterialService.resolve_material_by_identity(
                db,
                identity_key=identity["inventory_identity_key"],
                material_name=material_name or identity["material_token"],
                material_category=material_category,
                material_type="custom" if material_category == MaterialService.MATERIAL_CATEGORY_STEEL else "standard",
                ownership_mode=MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN
                if material_category == MaterialService.MATERIAL_CATEGORY_STEEL
                else MaterialService.OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND,
                specification=specification,
                unit=str(row.get("unit") or "").strip() or None,
                mold_id=None,
                part_id=None,
                created_by=user_id,
            )
```

Then set these fields in `PurchaseRequestDetail(...)`:

```python
                material_id=getattr(material, "id", None),
                material_no=getattr(material, "material_no", None) or material_no,
                board_part_code=identity["board_part_code"],
                inventory_identity_key=identity["inventory_identity_key"],
```

- [ ] **Step 6: Run related tests**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_design_import_material_identity.py ruoyi-fastapi-backend/tests/test_design_upload_import_service.py -q
```

Expected: all selected tests pass.

---

## Task 4: Add Inbound Fallback Material Resolution

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py`
- Create: `ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py`

- [ ] **Step 1: Write failing test for fallback helper**

Create `ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py`:

```python
from types import SimpleNamespace

from module_admin.service.material_inbound_service import MaterialInboundService


def test_build_detail_identity_payload_prefers_request_detail_fields():
    detail = SimpleNamespace(
        mold_no="M001",
        board_part_code="DIE-01",
        material_mark=None,
        material_no="Cr12MoV",
        material_name="下模板",
        scope_type="part",
        shared_group_code=None,
        length=10,
        width=20,
        height=30,
        specification="10*20*30",
    )

    payload = MaterialInboundService.build_detail_identity_payload(detail)

    assert payload["material_token"] == "Cr12MoV"
    assert payload["inventory_identity_key"].startswith("mold:M001|part:DIE-01|material:CR12MOV")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py -q
```

Expected: fails because `build_detail_identity_payload` does not exist.

- [ ] **Step 3: Implement inbound identity payload builder**

In `material_inbound_service.py`, add:

```python
    @classmethod
    def build_detail_identity_payload(cls, detail) -> dict:
        material_token = (
            getattr(detail, "material_mark", None)
            or getattr(detail, "material_no", None)
            or getattr(detail, "material_name", None)
        )
        identity_key = MaterialService.build_inventory_identity_key(
            mold_no=getattr(detail, "mold_no", None),
            board_part_code=getattr(detail, "board_part_code", None),
            material_token=material_token,
            scope_type=getattr(detail, "scope_type", None),
            shared_group_code=getattr(detail, "shared_group_code", None),
            length=getattr(detail, "length", None),
            width=getattr(detail, "width", None),
            height=getattr(detail, "height", None),
            specification=getattr(detail, "specification", None),
        )
        return {
            "material_token": str(material_token or "").strip(),
            "inventory_identity_key": identity_key,
        }
```

- [ ] **Step 4: Run fallback helper test**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py -q
```

Expected: test passes.

- [ ] **Step 5: Resolve `material_id` in `_fill_requirement_snapshot`**

In `_fill_requirement_snapshot`, after `detail.inventory_identity_key = inventory_identity_key`, add:

```python
        if not detail.material_id and detail.inventory_identity_key:
            identity_payload = cls.build_detail_identity_payload(detail)
            material = await MaterialService.resolve_material_by_identity(
                db,
                identity_key=identity_payload["inventory_identity_key"],
                material_name=detail.material_name or identity_payload["material_token"],
                material_category=detail.material_category,
                material_type=MaterialService.MATERIAL_TYPE_CUSTOM
                if detail.material_category == MaterialService.MATERIAL_CATEGORY_STEEL
                else MaterialService.MATERIAL_TYPE_STANDARD,
                ownership_mode=detail.ownership_mode_snapshot,
                specification=detail.specification,
                unit=detail.unit,
                mold_id=detail.mold_id,
                part_id=detail.part_id,
                created_by=getattr(detail, "created_by", None),
            )
            detail.material_id = getattr(material, "id", None)
            detail.material_no = getattr(material, "material_no", None) or detail.material_no
```

- [ ] **Step 6: Run inbound tests**

Run:

```powershell
pytest ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py ruoyi-fastapi-backend/tests/test_material_inbound_opening_balance.py -q
```

Expected: all selected tests pass.

---

## Task 5: Prevent Duplicate Material Rows in Database

**Files:**
- Create: `ruoyi-fastapi-backend/sql/2026-05-25_material_identity_unique_index.sql`

- [ ] **Step 1: Add duplicate inspection SQL**

Create SQL file:

```sql
-- 1. Inspect duplicates before adding the unique index.
SELECT
    inventory_identity_key,
    COUNT(*) AS row_count,
    STRING_AGG(id::text, ',' ORDER BY id) AS material_ids
FROM public.material
WHERE COALESCE(is_deleted, 0) = 0
  AND COALESCE(BTRIM(inventory_identity_key), '') <> ''
GROUP BY inventory_identity_key
HAVING COUNT(*) > 1
ORDER BY row_count DESC, inventory_identity_key;

-- 2. Add the unique partial index after duplicate rows are merged or soft-deleted.
CREATE UNIQUE INDEX IF NOT EXISTS ux_material_inventory_identity_key_active
ON public.material (inventory_identity_key)
WHERE COALESCE(is_deleted, 0) = 0
  AND COALESCE(BTRIM(inventory_identity_key), '') <> '';
```

- [ ] **Step 2: Run duplicate inspection against target DB**

Run with the project DB connection:

```powershell
$env:PGPASSWORD='123'
& 'D:\Program Files\PostgreSQL\18\bin\psql.exe' -h 192.168.3.178 -p 5432 -U postgres -d postgres -f ruoyi-fastapi-backend/sql/2026-05-25_material_identity_unique_index.sql
```

Expected before cleanup: duplicate inspection may return rows; index creation succeeds only if no duplicates exist.

- [ ] **Step 3: If duplicates exist, stop before index creation**

Use this merge policy:

```text
Keep the lowest material.id for each inventory_identity_key.
Move material_batch.material_id from duplicate ids to kept id.
Move material_supplier.material_id from duplicate ids to kept id where not already duplicated.
Soft-delete duplicate material rows.
Refresh kept material.stock_quantity from material_batch.
```

Implement cleanup only after exporting duplicate rows for review.

---

## Task 6: Adjust `/warehouse/material` Display

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/master/material/index.vue`
- Create: `ruoyi-fastapi-frontend/tests/master-material-identity-page.test.mjs`

- [ ] **Step 1: Add static page test**

Create `master-material-identity-page.test.mjs`:

```javascript
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/master/material/index.vue"),
  "utf8",
);

assert.match(pageSource, /boardPartCode/, "material page should show part code");
assert.match(pageSource, /inventoryIdentityKey/, "material page should keep inventory identity key available");
assert.match(pageSource, /stockQuantity/, "material page should show stock quantity");
assert.match(pageSource, /batch|批次/, "material page should expose batch context");
```

- [ ] **Step 2: Run test**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/master-material-identity-page.test.mjs
```

Expected: fails if identity/batch fields are not visible or not loaded.

- [ ] **Step 3: Update page display**

In `index.vue`, ensure the table shows:

```vue
<el-table-column key="material-mold-column" label="模具编号" align="center" min-width="104" show-overflow-tooltip>
  <template #default="scope">
    <span>{{ scope.row.moldNo || "-" }}</span>
  </template>
</el-table-column>
<el-table-column key="material-part-code-column" label="零件编号" align="center" min-width="118" show-overflow-tooltip>
  <template #default="scope">
    <span>{{ scope.row.boardPartCode || "-" }}</span>
  </template>
</el-table-column>
<el-table-column key="material-identity-column" label="库存身份" align="center" min-width="220" show-overflow-tooltip>
  <template #default="scope">
    <span>{{ scope.row.inventoryIdentityKey || "-" }}</span>
  </template>
</el-table-column>
```

If existing columns already cover these, keep existing UI and only add missing identity display.

- [ ] **Step 4: Run static page test**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/master-material-identity-page.test.mjs
```

Expected: passes.

---

## Task 7: Verify End-to-End Inbound Behavior

**Files:**
- No new files.
- Uses existing modified backend/frontend files.

- [ ] **Step 1: Backend compile**

Run:

```powershell
python -m py_compile `
  ruoyi-fastapi-backend/module_admin/service/material_service.py `
  ruoyi-fastapi-backend/module_admin/dao/material_dao.py `
  ruoyi-fastapi-backend/module_admin/service/design_upload_import_service.py `
  ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py `
  ruoyi-fastapi-backend/module_admin/service/inbound_allocation_service.py `
  ruoyi-fastapi-backend/module_admin/dao/inbound_allocation_dao.py
```

Expected: exit code 0.

- [ ] **Step 2: Run focused backend tests**

Run:

```powershell
pytest `
  ruoyi-fastapi-backend/tests/test_material_identity_service.py `
  ruoyi-fastapi-backend/tests/test_design_import_material_identity.py `
  ruoyi-fastapi-backend/tests/test_material_inbound_identity_fallback.py `
  ruoyi-fastapi-backend/tests/test_material_inbound_opening_balance.py `
  -q
```

Expected: all selected tests pass.

- [ ] **Step 3: Run focused frontend static tests**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/inbound-allocation-free-stock-page.test.mjs
node ruoyi-fastapi-frontend/tests/master-material-identity-page.test.mjs
```

Expected: both commands exit 0.

- [ ] **Step 4: Manual DB verification**

Use SQL for one sample identity:

```sql
SELECT id, material_no, material_name, mold_id, part_id, inventory_identity_key, stock_quantity
FROM public.material
WHERE inventory_identity_key = '<sample_identity_key>';

SELECT id, batch_no, material_id, inbound_detail_id, quantity, remaining_quantity, assignment_status
FROM public.material_batch
WHERE material_id = <material_id>
ORDER BY id DESC;
```

Expected:

- One active `material` row for the identity.
- Multiple inbound records create multiple `material_batch` rows.
- `material.stock_quantity` equals active batch remaining quantity sum.

---

## Task 8: Deployment Notes and Rollback

**Files:**
- Update release notes only if the team uses them.

- [ ] **Step 1: Deploy backend first**

Backend must be deployed before frontend because frontend will rely on identity-resolved material rows and existing allocation endpoint behavior.

- [ ] **Step 2: Run duplicate inspection before unique index**

Do not apply `ux_material_inventory_identity_key_active` until duplicate active identity rows are cleaned.

- [ ] **Step 3: Rollback plan**

If production issues appear:

```text
1. Disable unique index migration if it has not been applied.
2. Revert resolver usage in design import and inbound fallback.
3. Keep existing material_batch rows; do not delete stock records.
4. Re-run stock refresh for affected material_ids.
```

Rollback should not delete inbound records or batches.

---

## Self-Review

- Spec coverage: covers identity builder, material reuse, design import binding, inbound fallback, DB uniqueness, material page display, and verification.
- Placeholder scan: no `TBD`, `TODO`, or unspecified implementation steps.
- Type consistency: uses `inventory_identity_key`, `board_part_code`, `mold_no`, `material_id`, and `MaterialService.build_inventory_identity_key` consistently.
