# Split Group Decision Boundary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move supplier recommendation and price/amount calculation out of split grouping and into the purchase decision stage, so split grouping only determines execution groups.

**Architecture:** Keep `PurchaseWorkbenchService` responsible only for `material_category -> keyword -> category_name` grouping and group snapshot persistence. Shift candidate supplier generation, receive-mode/region-dependent calculation, and pricing aggregation into `PurchaseDecisionService` and the decision page so the business sequence becomes “split first, decide later”.

**Tech Stack:** FastAPI backend, SQLAlchemy async ORM, Vue 3 + Element Plus frontend, Python `unittest` test suite.

---

## File Structure

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
  - Remove decision-stage data assembly from split preview and split confirmation.
  - Keep grouping, rule snapshot, and group persistence only.
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
  - Add or expand decision-stage recalculation for supplier candidates, receive mode, pricing, and group amount totals.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
  - Remove or relax split preview VO fields that imply supplier and price are finalized during grouping.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
  - Ensure decision detail/list models can carry recalculated supplier candidates, receive mode, unit price, and amount fields.
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
  - Add tests that split preview no longer depends on candidate suppliers or pricing.
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
  - Add tests that decision detail/list computes supplier candidates and amount totals from split groups.
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
  - Remove supplier/price/amount UI from split stage and rename preview copy to reflect grouping-only behavior.
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
  - Show supplier recommendation, receive mode/region, unit price, detail amount, and group total amount in decision stage.
- Modify: `ruoyi-fastapi-frontend/src/api/purchase/decision.js`
  - Extend request/response handling if new decision recalculation fields are added.
- Modify: `ruoyi-fastapi-frontend/src/api/purchase/request.js`
  - Adjust any split-stage request model assumptions if the split payload removes supplier/price fields.

---

### Task 1: Lock Split Stage Boundary in Backend Tests

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

- [ ] **Step 1: Write the failing test for split preview without decision data**

```python
    async def test_get_split_workbench_detail_does_not_require_supplier_or_price_summary(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 61,
                'request_id': 610,
                'request_no': 'PR610',
                'quantity': 3,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-610',
                'material_no': 'U1-01',
                'material_name': '上托板',
                'specification': '100*100*20',
                'material_mark': '45#',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=16,
            material_category='steel_plate',
            material_id=None,
            supplier_id=18,
            supplier_name='Mold Supplier',
            keyword_text='托板,垫脚,模座',
            is_exact=0,
            category_name='模架',
            legacy_category_name=None,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 610)

        self.assertEqual(result.groups[0].categoryName, '模架')
        self.assertIn(result.groups[0].candidateSupplierSummary, (None, '', '-'))
        self.assertIn(getattr(result.groups[0], 'totalAmount', None), (None, 0, 0.0))
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: FAIL because split preview still returns supplier summary and price-derived fields.

- [ ] **Step 3: Write the failing test for split confirmation without group supplier candidate persistence**

```python
    async def test_confirm_split_workbench_does_not_persist_group_supplier_candidates(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 62,
                'request_id': 620,
                'request_no': 'PR620',
                'quantity': 2,
                'supplier_id': None,
                'supplier_name': None,
                'supplier_confirmed_flag': 0,
                'mold_id': None,
                'mold_no': 'M-620',
                'material_no': 'U2-01',
                'material_name': '上垫脚',
                'specification': '80*80*20',
                'material_mark': '45#',
                'material_category': 'steel_plate',
                'expected_date': None,
            }
        ]
        rule = SimpleNamespace(
            id=16,
            material_category='steel_plate',
            category_name='模架',
            legacy_category_name=None,
            keyword_text='托板,垫脚,模座',
            is_exact=0,
            force_split=0,
        )

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.replace_request_groups',
                AsyncMock(return_value=[{'id': 1, 'group_no': 'PG20260517001'}]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseWorkbenchService._persist_group_supplier_candidates',
                AsyncMock(),
            ) as persist_candidates,
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=620,
                assignments=[],
                operator_id=1,
                operator_name='tester',
            )

        persist_candidates.assert_not_awaited()
```

- [ ] **Step 4: Run test to verify it fails**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: FAIL because split confirmation still persists group supplier candidates.

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git commit -m "test: lock split stage boundary"
```

### Task 2: Remove Decision Data Assembly from Split Backend

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

- [ ] **Step 1: Remove split preview dependency on pricing enrichment**

Update `get_split_workbench_detail_services` so the split path does not call decision-stage pricing enrichment before grouping:

```python
        request_rows = cls._decorate_request_rows(scoped_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        ready_rows = await cls._decorate_rule_match_snapshots(db, ready_rows)
```

- [ ] **Step 2: Remove split preview dependency on candidate supplier summary**

In `_decorate_rule_match_snapshots`, stop attaching split-stage `candidate_suppliers` and `candidate_supplier_summary` to the workbench response model:

```python
                        'match_reason': match_reason,
                        'candidate_suppliers': [],
                        'candidate_supplier_summary': None,
```

- [ ] **Step 3: Remove split-stage amount aggregation**

In `_build_split_candidates_from_workbench_rows` and `_build_workbench_split_groups`, drop split-stage `unit_price`, `total_price`, and `total_amount` from preview aggregation:

```python
                    'unit_price': None,
                    'total_price': None,
```

```python
                    'total_amount': 0.0,
```

- [ ] **Step 4: Remove split confirmation candidate persistence**

In `confirm_split_workbench_services`, remove the group candidate persistence call:

```python
        persisted_groups = await PurchaseRequestSplitGroupDao.replace_request_groups(
            db,
            request_id=request_id,
            groups=final_groups,
            operator_id=operator_id,
        )
```

Delete:

```python
        await cls._persist_group_supplier_candidates(
            db,
            groups=final_groups,
            persisted_groups=persisted_groups,
            operator_id=operator_id,
        )
```

- [ ] **Step 5: Align workbench VO defaults**

In `purchase_workbench_vo.py`, make split-stage summary fields nullable or omit them from split preview DTOs so the frontend can intentionally render “待决策计算”.

- [ ] **Step 6: Run split backend tests**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git commit -m "refactor: keep split stage grouping only"
```

### Task 3: Add Decision-Stage Recalculation Tests

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

- [ ] **Step 1: Write the failing test for decision detail supplier recalculation**

```python
async def test_get_purchase_decision_detail_builds_supplier_candidates_from_split_group():
    db = SimpleNamespace(execute=AsyncMock())
    group_row = {
        'group_id': 38,
        'request_id': 69,
        'group_name': '模架',
        'category_name': '模架',
        'biz_type': 'steel_plate',
        'mold_no': 'M260013-P3',
    }
    detail_rows = [
        {'request_detail_id': 776, 'material_name': '上托板', 'material_mark': '45#', 'remaining_quantity': 1, 'weight': 20.21},
    ]

    with (
        patch('module_admin.service.purchase_decision_service.PurchaseDecisionDao.get_group_detail', AsyncMock(return_value=group_row)),
        patch('module_admin.service.purchase_decision_service.PurchaseDecisionDao.list_group_items', AsyncMock(return_value=detail_rows)),
        patch('module_admin.service.purchase_decision_service.PurchaseRequestSupplierMatchService.list_candidates_by_detail_services', AsyncMock(return_value=[
            {'partner_id': 19, 'partner_name': '昆山楚汇特钢材有限公司', 'total_score': 88.0}
        ])),
    ):
        result = await PurchaseDecisionService.get_purchase_decision_detail_services(db, 38)

    self.assertEqual(result.groupId, 38)
    self.assertTrue(len(result.candidateList) > 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: FAIL because decision service does not yet fully own candidate recalculation.

- [ ] **Step 3: Write the failing test for decision detail amount recalculation**

```python
async def test_get_purchase_decision_detail_calculates_group_amount_from_split_items():
    db = SimpleNamespace(execute=AsyncMock())
    group_row = {
        'group_id': 39,
        'request_id': 69,
        'group_name': '零件',
        'category_name': '零件',
        'biz_type': 'steel_plate',
        'mold_no': 'M260013-P3',
    }
    detail_rows = [
        {'request_detail_id': 782, 'material_name': '上垫板', 'material_mark': '45#', 'remaining_quantity': 4, 'weight': 20.21},
    ]

    with (
        patch('module_admin.service.purchase_decision_service.PurchaseDecisionDao.get_group_detail', AsyncMock(return_value=group_row)),
        patch('module_admin.service.purchase_decision_service.PurchaseDecisionDao.list_group_items', AsyncMock(return_value=detail_rows)),
        patch('module_admin.service.purchase_decision_service.PurchaseDecisionService._resolve_group_pricing', AsyncMock(return_value={
            'detail_rows': [{'request_detail_id': 782, 'unit_price': 5.9, 'total_price': 119.24}],
            'group_total_amount': 119.24,
        })),
    ):
        result = await PurchaseDecisionService.get_purchase_decision_detail_services(db, 39)

    self.assertEqual(result.totalAmount, 119.24)
    self.assertEqual(result.detailList[0].unitPrice, 5.9)
```

- [ ] **Step 4: Run test to verify it fails**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: FAIL because pricing is not yet recalculated wholly in decision stage.

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/tests/test_purchase_decision_service.py
git commit -m "test: lock decision stage recalculation"
```

### Task 4: Move Supplier and Amount Logic into Decision Backend

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

- [ ] **Step 1: Add decision-stage candidate recalculation helper**

Implement a helper in `purchase_decision_service.py`:

```python
    @classmethod
    async def _build_group_candidates(cls, db: AsyncSession, group_row: dict, detail_rows: list[dict]) -> list[dict]:
        # Aggregate detail-level supplier matches into group-level decision candidates.
```

- [ ] **Step 2: Add decision-stage pricing recalculation helper**

Implement a helper:

```python
    @classmethod
    async def _resolve_group_pricing(cls, db: AsyncSession, group_row: dict, detail_rows: list[dict], receive_context: dict | None = None) -> dict:
        # Compute detail unit_price, total_price, and group_total_amount here.
```

- [ ] **Step 3: Bind receive mode and region to decision form instead of split group input**

Ensure decision detail/form output includes fields like:

```python
{
    'receiveMode': group_row.get('receive_mode') or '',
    'deliveryRegion': group_row.get('delivery_region') or '',
}
```

These values become calculation inputs here, not in split workbench.

- [ ] **Step 4: Update decision detail/list assembly**

In `get_purchase_decision_detail_services` and list methods, use recalculated candidates and pricing:

```python
        candidate_list = await cls._build_group_candidates(db, group_row, detail_rows)
        pricing_payload = await cls._resolve_group_pricing(db, group_row, detail_rows, receive_context=form_context)
```

- [ ] **Step 5: Extend decision VO models**

In `purchase_decision_vo.py`, ensure response models can express:
- `candidateList`
- `unitPrice`
- `totalAmount`
- `receiveMode`
- `deliveryRegion`

- [ ] **Step 6: Run decision backend tests**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py
git commit -m "feat: recalculate supplier and amount in decision stage"
```

### Task 5: Simplify Split Workbench Frontend

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
- Test: manual UI verification in browser

- [ ] **Step 1: Remove supplier summary column from pending detail list**

Delete or hide the pending detail supplier display in `splitWorkbench/index.vue`.

- [ ] **Step 2: Replace group preview supplier and amount blocks**

Change the right panel copy from decision-like fields to grouping-only fields:

```vue
<div class="preview-note">拆单阶段仅确认分组，推荐供应商、收货方式和金额将在采购决策环节计算。</div>
```

- [ ] **Step 3: Keep only grouping fields in split cards**

Retain:
- 分组类型
- 模具
- 明细数
- 总数量

Remove:
- 推荐供应商
- 收货方式
- 总金额
- 明细单价/金额

- [ ] **Step 4: Update action copy after split confirm**

Keep the “确认后进入采购决策”跳转文案, but update text to reflect补交期、区域、定价都在下一环节完成。

- [ ] **Step 5: Run frontend build or targeted lint/test if available**

Run:

```bash
cmd /c npm run build:prod
```

Expected: build succeeds.

- [ ] **Step 6: Commit**

```bash
git add ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue
git commit -m "refactor: simplify split workbench preview"
```

### Task 6: Expand Decision Frontend

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/api/purchase/decision.js`
- Test: manual UI verification in browser

- [ ] **Step 1: Bind new decision response fields**

Normalize backend response fields like:

```javascript
candidateList: source.candidateList ?? source.candidate_list ?? [],
receiveMode: source.receiveMode ?? source.receive_mode ?? "",
deliveryRegion: source.deliveryRegion ?? source.delivery_region ?? "",
totalAmount: Number(source.totalAmount ?? source.total_amount ?? 0),
```

- [ ] **Step 2: Add decision-stage supplier recommendation section**

Render the recalculated candidates in the decision drawer instead of relying on split-stage snapshots.

- [ ] **Step 3: Add receive mode / region controls**

Keep these controls in the decision form and make them part of the confirmation payload:

```javascript
const form = ref({
  supplierId: undefined,
  deliveryDate: "",
  receiveMode: "",
  deliveryRegion: "",
  remark: "",
})
```

- [ ] **Step 4: Add unit price and amount presentation**

Display:
- 组总金额
- 明细单价
- 明细金额

only in the decision drawer.

- [ ] **Step 5: Verify deep-link flow from split workbench**

Ensure `/purchase/decision/index?groupId=...` still auto-opens the group and now shows recalculated decision data.

- [ ] **Step 6: Run frontend build**

Run:

```bash
cmd /c npm run build:prod
```

Expected: build succeeds.

- [ ] **Step 7: Commit**

```bash
git add ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue ruoyi-fastapi-frontend/src/api/purchase/decision.js
git commit -m "feat: move supplier and amount display to decision page"
```

### Task 7: End-to-End Regression Verification

**Files:**
- Modify: none unless fixes are required during verification
- Test: backend unit tests + frontend build + targeted database/runtime verification

- [ ] **Step 1: Run split backend tests**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: PASS

- [ ] **Step 2: Run decision backend tests**

Run:

```bash
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: PASS

- [ ] **Step 3: Run frontend build**

Run:

```bash
cmd /c npm run build:prod
```

Expected: build succeeds.

- [ ] **Step 4: Verify target request behavior**

Use the real split preview / decision flow for `PR20260515082043`:
- Split page shows 2 groups
- Split page no longer shows supplier/amount
- Decision page shows supplier recommendation and amount

- [ ] **Step 5: Verify receive-mode sequencing**

Manual check:
- Split stage does not require receive mode selection
- Decision stage allows receive mode/region selection before final confirmation

- [ ] **Step 6: Commit final integration**

```bash
git add ruoyi-fastapi-backend ruoyi-fastapi-frontend
git commit -m "feat: move recommendation and pricing to decision stage"
```

---

## Self-Review

- Spec coverage: covered split-only grouping, decision-stage supplier/amount recalculation, frontend boundary update, and verification of the target request flow.
- Placeholder scan: no `TODO/TBD` placeholders remain; each task has concrete files and commands.
- Type consistency: plan consistently uses split-stage `category_name/match_rule_ids` and decision-stage `candidateList/receiveMode/totalAmount`.

