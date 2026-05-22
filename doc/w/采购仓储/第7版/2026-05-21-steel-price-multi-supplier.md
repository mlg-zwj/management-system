# Steel Price Multi-Supplier Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `master/steelPrice` 改成“一条钢价可绑定多个供应商”，并把同材质同价格收口成唯一价格行。

**Architecture:** `procure_steel_price` 继续承载钢价主记录，但新增供应商绑定表保存多对多关系。列表和详情接口返回聚合后的供应商集合，新增/编辑接口接收 `supplierIds` 多选值，删除时同步软删绑定记录。迁移脚本会先按 `material_mark + unit_price` 合并旧数据，再把历史供应商全部回填进绑定表。

**Tech Stack:** FastAPI, SQLAlchemy async ORM, Pydantic, Vue 3, Element Plus, PostgreSQL, Python `unittest`, frontend Node assertion tests.

---

## File Structure

- Create: `ruoyi-fastapi-backend/sql/2026-05-21_procure_steel_price_multi_supplier.sql`
  - Create the supplier binding table.
  - Backfill historical bindings from existing steel price rows.
  - Deduplicate existing steel price rows by `material_mark + unit_price`, keeping the newest row as the canonical row.
  - Add the unique constraint for active rows on `(material_mark, unit_price)`.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/procure_price_do.py`
  - Keep `ProcureSteelPrice` as the canonical price row.
  - Add a new ORM model for the steel price supplier binding table.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/procure_price_vo.py`
  - Add `supplier_ids` for write requests.
  - Add `supplier_list` for list/detail responses.
  - Add a binding row model for the new relation table.
- Modify: `ruoyi-fastapi-backend/module_admin/dao/procure_price_dao.py`
  - Load supplier bindings when listing or fetching steel prices.
  - Replace bindings on update.
  - Soft delete bindings with the main steel price row.
- Modify: `ruoyi-fastapi-backend/module_admin/service/procure_price_service.py`
  - Validate `supplierIds`.
  - Enforce unique `material_mark + unit_price`.
  - Prepare primary supplier snapshot from the first selected supplier.
  - Write and refresh binding rows inside the same transaction.
- Modify: `ruoyi-fastapi-backend/module_admin/controller/procure_price_controller.py`
  - Accept the expanded steel price payload without changing the route shape.
- Modify: `ruoyi-fastapi-frontend/src/views/master/price/steel/index.vue`
  - Switch supplier input to multi-select.
  - Render supplier tags or a compact supplier summary in the table.
  - Map list/detail responses into `supplierIds` and `supplierList`.
- Modify: `ruoyi-fastapi-frontend/tests/master-steel-price-page.test.mjs`
  - Assert the page now uses multi-supplier state and does not rely on a single `supplierId` field.
- Modify: `ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py`
  - Assert the new migration SQL exists and contains the unique constraint plus binding table.
- Create: `ruoyi-fastapi-backend/tests/test_steel_price_service.py`
  - Cover steel price create/update validation and binding persistence.

---

### Task 1: Lock the new contract with failing tests

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py`
- Create: `ruoyi-fastapi-backend/tests/test_steel_price_service.py`
- Modify: `ruoyi-fastapi-frontend/tests/master-steel-price-page.test.mjs`

- [ ] **Step 1: Write the failing backend migration assertions**

Add assertions for the new SQL file:

```python
def test_steel_price_migration_creates_binding_table_and_unique_index(self):
    sql_path = BACKEND_ROOT / 'sql' / '2026-05-21_procure_steel_price_multi_supplier.sql'
    content = sql_path.read_text(encoding='utf-8')

    self.assertIn('CREATE TABLE IF NOT EXISTS public.procure_steel_price_supplier', content)
    self.assertIn('CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_steel_price_active_material_price', content)
    self.assertIn('material_mark, unit_price', content)
    self.assertIn('ROW_NUMBER() OVER', content)
```

- [ ] **Step 2: Write the failing steel price service tests**

Create a new async unit test file with two cases:

```python
class ProcureSteelPriceServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_steel_price_rejects_duplicate_material_and_price(self):
        ...

    async def test_add_steel_price_persists_multiple_supplier_bindings(self):
        ...
```

The first case should patch the DAO to return an existing active row for the same `material_mark + unit_price` and expect `ServiceException`.

The second case should submit:

```python
model = ProcureSteelPriceModel(
    material_mark='45#',
    material_name='45#',
    unit_price=Decimal('5.9000'),
    unit='kg',
    supplier_ids=[920216, 920202],
)
```

and assert the service writes one main row and two binding rows.

- [ ] **Step 3: Write the failing frontend source assertions**

Update the page source test to require multi-select behavior:

```javascript
assert.match(pageSource, /multiple/, "steel price page should allow multiple suppliers");
assert.match(pageSource, /supplierIds/, "steel price page should carry supplier ids");
assert.match(pageSource, /supplierList/, "steel price page should render supplier list data");
assert.doesNotMatch(pageSource, /v-model=\"form\.supplierId\"/, "steel price page should not be single-supplier only");
```

- [ ] **Step 4: Run the tests and confirm they fail**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_procurecrab_master_price_pages.py"
python -m unittest discover -s tests -p "test_steel_price_service.py"

cd ../ruoyi-fastapi-frontend
node tests/master-steel-price-page.test.mjs
```

Expected: fail because the binding table, unique index, service path, and multi-supplier UI do not exist yet.

---

### Task 2: Add the schema and data models

**Files:**
- Create: `ruoyi-fastapi-backend/sql/2026-05-21_procure_steel_price_multi_supplier.sql`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/procure_price_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/procure_price_vo.py`

- [ ] **Step 1: Add the binding table migration**

Create the table and backfill flow:

```sql
CREATE TABLE IF NOT EXISTS public.procure_steel_price_supplier (
    id BIGSERIAL PRIMARY KEY,
    steel_price_id BIGINT NOT NULL,
    supplier_id BIGINT NOT NULL,
    supplier_code VARCHAR(50),
    supplier_name VARCHAR(200),
    is_primary SMALLINT DEFAULT 0,
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_steel_price_active_material_price
    ON public.procure_steel_price (material_mark, unit_price)
    WHERE is_deleted = 0;
```

Backfill rule:

1. Partition existing rows by `material_mark + unit_price`.
2. Pick the newest row as canonical, ordered by `updated_at DESC, id DESC`.
3. Copy every historical supplier from the partition into the new binding table.
4. Soft delete the non-canonical duplicate rows.

- [ ] **Step 2: Add ORM and VO support**

Add a binding ORM class in `procure_price_do.py` and a matching Pydantic model in `procure_price_vo.py`.

The request model should gain:

```python
supplier_ids: list[int] = Field(default_factory=list, description='supplier ids')
```

The response model should gain:

```python
supplier_list: list[ProcureSteelPriceSupplierModel] = Field(default_factory=list, description='supplier list')
```

Keep the old single-supplier snapshot fields in the main model for compatibility, but stop treating them as the source of truth.

---

### Task 3: Rework DAO and service behavior

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/dao/procure_price_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/procure_price_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/controller/procure_price_controller.py`
- Modify: `ruoyi-fastapi-backend/tests/test_steel_price_service.py`

- [ ] **Step 1: Make list/get aggregate supplier bindings**

`list_steel_prices` should return one row per steel price and include a `supplier_list` or `supplier_ids` aggregation. `get_steel_price_by_id` should return the same shape for the edit dialog.

Use a join or a small follow-up query, but the API response must contain all bound suppliers for the row.

- [ ] **Step 2: Make add/update write binding rows**

On add:

1. Validate `supplier_ids` is not empty.
2. Validate the `(material_mark, unit_price)` pair does not already exist on an active row.
3. Insert the canonical steel price row.
4. Insert one binding row per supplier id.
5. Use the first supplier as the compatibility snapshot on the main row.

On update:

1. Recheck the uniqueness rule, excluding the current id.
2. Update the canonical row.
3. Soft delete existing bindings for that price id.
4. Recreate the binding rows from `supplier_ids`.

- [ ] **Step 3: Make delete soft-delete the relation rows**

When a steel price is deleted, mark the main row and its bindings as deleted in the same transaction.

- [ ] **Step 4: Run the service tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_steel_price_service.py"
```

Expected: PASS.

---

### Task 4: Update the steel price page

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/master/price/steel/index.vue`
- Modify: `ruoyi-fastapi-frontend/tests/master-steel-price-page.test.mjs`

- [ ] **Step 1: Switch the form to multi-supplier selection**

Replace the single supplier inputs with a multi-select:

```vue
<el-form-item label="供应商" prop="supplierIds">
  <el-select v-model="form.supplierIds" multiple filterable style="width: 100%">
    <el-option v-for="item in supplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
  </el-select>
</el-form-item>
```

Add a supplier list loader using the existing supplier API.

- [ ] **Step 2: Render supplier tags in the table**

Add a compact supplier column that displays the bound suppliers as tags or as a joined string. Do not keep a single `supplierName` as the only visible truth.

- [ ] **Step 3: Normalize edit data**

When opening the edit dialog, map the API response into:

```javascript
form.value.supplierIds = row.supplierIds || row.supplier_ids || []
form.value.supplierList = row.supplierList || row.supplier_list || []
```

Keep the existing material, price, status, and remark fields unchanged.

- [ ] **Step 4: Run the frontend test and build**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/master-steel-price-page.test.mjs
cmd /c npm run build:prod
```

Expected: both PASS.

---

### Task 5: End-to-end regression verification

**Files:**
- Modify only if verification exposes a regression.

- [ ] **Step 1: Run backend tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_procurecrab_master_price_pages.py"
python -m unittest discover -s tests -p "test_steel_price_service.py"
python -m unittest discover -s tests -p "test_steel_long_fee_service.py"
```

Expected: PASS.

- [ ] **Step 2: Run frontend tests**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/master-steel-price-page.test.mjs
```

Expected: PASS.

- [ ] **Step 3: Manual smoke check**

Open the steel price page and verify:

1. One row can bind multiple suppliers.
2. Editing a row loads all selected suppliers back into the form.
3. Saving the same `material_mark + unit_price` twice is blocked.
4. The table shows one row per unique material and price pair.

---

## Self-Review

- Spec coverage: The plan covers migration, ORM/VO changes, DAO/service/controller changes, frontend behavior, and tests.
- Placeholder scan: No TBD/TODO placeholders remain.
- Type consistency: The plan consistently uses `supplier_ids` on the write path and `supplier_list` on the read path, which matches the multi-supplier contract.
