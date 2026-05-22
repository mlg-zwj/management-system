# Purchase Decision Ranking and Long Fee V2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让采购决策页按“收货点优先级、供应商分组配置优先级、供应商价格”稳定排序，并在决策页清楚展示长条费拆分。

**Architecture:** 后端在重建组级候选供应商时只使用临时排序字段做内存排序，入库前过滤临时字段；钢料候选供应商按绑定钢价与长条费规则计算组级参考总价。前端只展示后端返回的候选参考价和明细价格拆分，不在浏览器端重复定价。

**Tech Stack:** FastAPI, SQLAlchemy async ORM, Pydantic, Vue 3, Element Plus, Python `unittest`, Node source assertion tests.

---

## File Structure

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
  - Build group candidate payloads.
  - Apply receive-site priority.
  - Apply supplier steel-price reference amount.
  - Apply supplier category config priority.
  - Strip temporary ranking fields before insert.
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
  - Load active steel prices with multi-supplier binding IDs.
  - Pick the lowest steel price scoped to a supplier when needed.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
  - Expose candidate `price` as the group-level reference amount.
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
  - Regression tests for temp-field filtering, supplier-price ranking, and long-fee breakdown.
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
  - Display candidate reference price.
  - Display detail base price and long fee.
- Modify: `ruoyi-fastapi-frontend/tests/purchase-decision-page.test.mjs`
  - Source assertions for long-fee field mapping and display.

---

### Task 1: Lock the Current 500 Regression

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

- [ ] **Step 1: Add assertions to the existing supplier category config priority test**

Find `test_get_group_detail_rebuild_applies_supplier_category_config_priority` and make the `add_group_candidate` patch accessible as `add_group_candidate`:

```python
patch(
    'module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate',
    AsyncMock(side_effect=lambda _db, payload: SimpleNamespace(**payload)),
) as add_group_candidate,
```

Then append these assertions after the existing candidate order assertions:

```python
first_payload = add_group_candidate.await_args_list[0].args[1]
self.assertNotIn('config_priority_no', first_payload)
self.assertNotIn('config_rank_order', first_payload)
```

- [ ] **Step 2: Run the test and verify it fails before the fix**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected before implementation: FAIL because `config_priority_no` is still present in the payload passed to `PurchaseRequestGroupSupplierCandidate`.

---

### Task 2: Strip Temporary Ranking Fields Before Insert

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`

- [ ] **Step 1: Add a group candidate insert sanitizer**

Add this helper inside `PurchaseDecisionService`:

```python
    @classmethod
    def _sanitize_group_candidate_payload(cls, payload: dict) -> dict:
        cleaned = dict(payload)
        cleaned.pop('config_priority_no', None)
        cleaned.pop('config_rank_order', None)
        cleaned.pop('geo_rank', None)
        return cleaned
```

- [ ] **Step 2: Use the sanitizer before adding group candidates**

In `_get_or_rebuild_group_candidates`, replace:

```python
rebuilt_candidates.append(await PurchaseRequestSupplierCandidateDao.add_group_candidate(db, payload))
```

with:

```python
rebuilt_candidates.append(
    await PurchaseRequestSupplierCandidateDao.add_group_candidate(
        db,
        cls._sanitize_group_candidate_payload(payload),
    )
)
```

- [ ] **Step 3: Re-run the regression test**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: PASS for the temp-field regression.

---

### Task 3: Make Supplier Steel Price a Ranking Reference

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

- [ ] **Step 1: Add a backend test for supplier-price ordering**

Add a test named:

```python
async def test_get_group_detail_rebuild_uses_supplier_steel_price_as_ranking_reference(self):
```

Use two candidates:

```python
expensive_price = SimpleNamespace(id=1, supplier_id=920216, unit_price=8.0)
cheap_price = SimpleNamespace(id=2, supplier_id=920209, unit_price=5.0)
```

Assert:

```python
self.assertEqual(result.candidates[0].partner_id, 920209)
self.assertEqual(result.candidates[0].price, 50.0)
self.assertEqual(result.candidates[1].partner_id, 920216)
self.assertEqual(result.candidates[1].price, 80.0)
```

The reference amount is group amount, not kg unit price: `weight 10 * unit price`.

- [ ] **Step 2: Expose candidate reference price in VO**

In `PurchaseDecisionGroupCandidateModel`, add:

```python
price: float | None = Field(default=None, description='Candidate reference price')
```

- [ ] **Step 3: Make steel price picker supplier-aware**

In `PurchaseWorkbenchService._pick_lowest_steel_price_row`, support:

```python
supplier_id: int | None = None
require_supplier_match: bool = False
```

Behavior:

```python
scoped_rows = [
    row
    for row in price_rows
    if cls._steel_price_applies_to_supplier(row, supplier_id)
]
if not scoped_rows and supplier_id is not None and not require_supplier_match:
    scoped_rows = price_rows
```

This keeps legacy fallback for old data while allowing decision candidate ranking to require an exact supplier match.

- [ ] **Step 4: Calculate candidate group reference price**

In `PurchaseDecisionService`, add `_calculate_supplier_group_reference_price`.

Rules:

```text
only steel / steel_plate groups
each detail must resolve material_mark
steel price must match candidate supplier when require_supplier_match=True
long fee uses supplier_id + material_mark + length
detail amount = remaining steel weight * (base unit price + long fee)
candidate price = sum(detail amount)
```

- [ ] **Step 5: Apply supplier price after receive-site priority and before category config priority**

In `_get_or_rebuild_group_candidates`, keep this order:

```python
payloads = await cls._apply_receive_site_priority(db, group, payloads)
payloads = await cls._apply_supplier_price_priority(db, group, details, payloads)
payloads = await cls._apply_supplier_category_config_priority(db, group, payloads)
```

This preserves business priority:

```text
收货点优先级 > 供应商分组配置优先级 > 供应商价格
```

Category config sorting should include price as a tie-breaker:

```python
key=lambda item: (
    int(item.get('config_rank_order') or 999999),
    int(item.get('site_priority_level') or 999999),
    item.get('price') is None,
    float(item.get('price') or 0),
    int(item.get('rank_no') or 999999),
    -float(item.get('total_score') or 0),
    str(item.get('partner_name') or ''),
)
```

- [ ] **Step 6: Run backend decision tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: all tests pass.

---

### Task 4: Show Long Fee Breakdown on Decision Page

**Files:**
- Modify: `ruoyi-fastapi-frontend/tests/purchase-decision-page.test.mjs`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`

- [ ] **Step 1: Add frontend source assertions**

Append:

```javascript
assert.match(pageSource, /steelBaseUnitPrice/, "purchase decision page should map steel base unit price");
assert.match(pageSource, /steelLongFeePrice/, "purchase decision page should map steel long fee price");
assert.match(pageSource, /steelLongFeeRuleId/, "purchase decision page should map steel long fee rule id");
assert.match(pageSource, /基础价/, "purchase decision page should display steel base unit price");
assert.match(pageSource, /长条费/, "purchase decision page should display steel long fee price");
```

- [ ] **Step 2: Run the frontend test and verify it fails before implementation**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/purchase-decision-page.test.mjs
```

Expected before implementation: FAIL because long-fee fields are not mapped or displayed.

- [ ] **Step 3: Map backend long-fee fields**

In `normalizeDetail`, add to each detail item:

```javascript
steelBaseUnitPrice: item.steelBaseUnitPrice ?? item.steel_base_unit_price,
steelLongFeeRuleId: item.steelLongFeeRuleId ?? item.steel_long_fee_rule_id,
steelLongFeePrice: item.steelLongFeePrice ?? item.steel_long_fee_price,
```

- [ ] **Step 4: Add display helper**

Add:

```javascript
function hasSteelPriceBreakdown(item = {}) {
  return item.steelBaseUnitPrice !== undefined
    || item.steelLongFeePrice !== undefined
    || item.steelLongFeeRuleId !== undefined;
}
```

- [ ] **Step 5: Display price breakdown in group details**

Add this line above final unit price display:

```vue
<div v-if="hasSteelPriceBreakdown(item)" class="detail-card__meta">
  基础价：{{ formatMoney(item.steelBaseUnitPrice) }} / 长条费：{{ formatMoney(item.steelLongFeePrice) }}
</div>
```

- [ ] **Step 6: Display candidate reference price**

In candidate table, add:

```vue
<el-table-column prop="price" label="参考价" width="110" align="right">
  <template #default="{ row }">{{ formatMoney(row.price) }}</template>
</el-table-column>
```

- [ ] **Step 7: Re-run frontend test**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/purchase-decision-page.test.mjs
```

Expected: PASS.

---

### Task 5: Full Regression Verification

**Files:**
- No production code changes unless verification fails.

- [ ] **Step 1: Run purchase decision backend tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: `OK`.

- [ ] **Step 2: Run price service regressions**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_steel_price_service.py"
python -m unittest discover -s tests -p "test_steel_long_fee_service.py"
```

Expected: both commands return `OK`.

- [ ] **Step 3: Run frontend page assertions**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/purchase-decision-page.test.mjs
node tests/master-steel-price-page.test.mjs
```

Expected: both commands exit `0`.

- [ ] **Step 4: Run production build**

Run:

```bash
cd ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: exit `0`. Vite large chunk warnings are acceptable if no build errors occur.

---

## Manual Acceptance Checklist

- [ ] Open `/purchase/decision/68`; it does not return 500.
- [ ] Candidate supplier list shows reference price.
- [ ] Candidate order respects configured receive-site priority first.
- [ ] Candidate order respects supplier split category config before price.
- [ ] When two candidates have the same higher-level priority, lower reference amount appears first.
- [ ] Steel detail shows base price and long fee.
- [ ] Final detail unit price equals base price plus long fee.
- [ ] Group measured amount equals sum of detail amounts.

---

## Self-Review

- Spec coverage: The plan covers the 500 fix, receive-site priority, supplier category config priority, supplier steel price ranking, long-fee calculation, front-end display, and verification.
- Placeholder scan: No TBD/TODO placeholders remain.
- Type consistency: `price`, `steelBaseUnitPrice`, `steelLongFeePrice`, `steelLongFeeRuleId`, `config_priority_no`, and `config_rank_order` are used consistently with backend and frontend naming.
