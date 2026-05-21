# Supplier Delivery Material No Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Update `/supplier/delivery` so the page removes purchase-order-number display and shows material numbers instead of part numbers.

**Architecture:** Keep the change narrowly scoped to the supplier delivery frontend page plus the backend supplier delivery display enrichment used by that page. Reuse existing API payloads and database columns, only changing the fields exposed to and consumed by the page.

**Tech Stack:** Vue 3, Element Plus, Node `node:test`, Python `unittest`, FastAPI service layer

---

### Task 1: Frontend Page Regression Guard

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue`
- Create: `ruoyi-fastapi-frontend/tests/supplier-delivery-page-fields.test.mjs`

- [ ] **Step 1: Write the failing test**

```js
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("supplier delivery page removes purchase-order display and uses materialNo fields", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue"),
    "utf8",
  );

  assert.doesNotMatch(source, /label="采购单号"/);
  assert.doesNotMatch(source, /placeholder="搜索采购单号/);
  assert.doesNotMatch(source, /prop="partNo"/);
  assert.match(source, /prop="materialNo"/);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test ruoyi-fastapi-frontend/tests/supplier-delivery-page-fields.test.mjs`
Expected: FAIL because the page still contains `采购单号` and `partNo`

- [ ] **Step 3: Write minimal implementation**

```vue
<el-table-column label="物料号" align="center" prop="materialNo" min-width="180" show-overflow-tooltip />
```

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test ruoyi-fastapi-frontend/tests/supplier-delivery-page-fields.test.mjs`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue ruoyi-fastapi-frontend/tests/supplier-delivery-page-fields.test.mjs
git commit -m "feat: update supplier delivery page material number display"
```

### Task 2: Backend Display Enrichment Regression Guard

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`

- [ ] **Step 1: Write the failing test**

```python
    async def test_get_delivery_list_services_sets_material_no_from_display_map(self):
        result = types.SimpleNamespace(rows=[{'id': 1}])

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_list',
                AsyncMock(return_value=result),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService.sync_delivery_tracking',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_tracking_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={1: {'mold_no': 'M-01', 'material_no': 'MAT-01'}}),
            ),
        ):
            await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db=object(),
                query_object=types.SimpleNamespace(),
                is_page=True,
            )

        self.assertEqual(result.rows[0]['materialNo'], 'MAT-01')
        self.assertNotIn('partNo', result.rows[0])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_supplier_delivery_service`
Expected: FAIL because the service does not yet populate `materialNo`

- [ ] **Step 3: Write minimal implementation**

```python
if display.get('material_no'):
    row['materialNo'] = display.get('material_no')
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_supplier_delivery_service`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py
git commit -m "feat: expose supplier delivery material numbers"
```
