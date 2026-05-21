# Purchase Split Boundary Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 收口采购拆单分组边界：拆单阶段保留收货点维护，只负责形成执行分组；供应商推荐、价格测算和价格/供应商异常全部由采购决策阶段承担。

**Architecture:** `purchase_request_split_group` 继续作为执行分组和收货点承载对象。`PurchaseWorkbenchService` 只生成分组、明细归属和 `receive_site_*` 快照；`PurchaseDecisionService` 继续基于分组和收货点重建候选供应商、排序并测算价格。旧的拆单阶段价格/候选供应商字段保留为兼容字段，但新拆单流程不再写入。

**Tech Stack:** FastAPI, SQLAlchemy async ORM, Pydantic, Vue 3, Element Plus, Python `unittest`, frontend Node assertion tests.

---

## File Structure

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
  - Remove split-stage pricing enrichment from split detail and split overview paths.
  - Stop creating split-stage candidate supplier snapshots.
  - Keep receive-site assignment and persistence.
  - Keep grouping abnormal states only for grouping/receive-site problems, not supplier or price.
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
  - Persist `receive_site_*`.
  - Stop writing decision-stage price snapshots on `replace_request_groups`.
  - Keep `create_group` compatible for reject-transfer flows that may carry already-decided data.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
  - Keep receive-site fields.
  - Make split-stage supplier/price fields intentionally empty/defaulted.
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
  - Keep receive-site UI.
  - Remove any remaining candidate supplier assumptions from normalization/display.
- Modify: `ruoyi-fastapi-frontend/tests/purchase-split-workbench-page.test.mjs`
  - Replace old expectation that split page renders candidate supplier summary.
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
  - Replace old split pricing tests with boundary tests.
  - Keep receive-site persistence tests.
- Verify existing: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
  - Decision-stage pricing and receive-site priority tests should remain the owner of supplier/price behavior.

---

### Task 1: Lock Split Preview Boundary in Backend Tests

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

- [ ] **Step 1: Replace split-stage price candidate test with grouping-only candidate test**

Remove the current `test_build_split_candidates_uses_weight_pricing_for_steel_rows` body and replace it with:

```python
    def test_build_split_candidates_keeps_receive_site_but_excludes_decision_fields(self):
        candidates = PurchaseWorkbenchService._build_split_candidates_from_workbench_rows(
            [
                {
                    'detail_id': 501,
                    'request_id': 9001,
                    'request_no': 'PR9001',
                    'quantity': 10,
                    'ordered_quantity': 6,
                    'remaining_quantity': 4,
                    'weight': 100,
                    'unit_price': Decimal('5.5'),
                    'supplier_id': None,
                    'supplier_name': None,
                    'candidate_suppliers': [{'supplier_id': 11, 'supplier_name': 'Supplier A'}],
                    'candidate_supplier_summary': 'Supplier A',
                    'mold_id': None,
                    'mold_no': 'M-9001',
                    'material_no': 'GL-9001',
                    'material_name': 'Steel Plate',
                    'material_mark': '45#',
                    'material_category': 'steel_plate',
                    'receive_mode': 'company_warehouse',
                    'receive_site_id': 88,
                    'receive_site_name': '昆山委外点',
                    'receive_site_type': 'outsource',
                    'receive_address_snapshot': '江苏省苏州市昆山市',
                }
            ]
        )

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]['receive_site_id'], 88)
        self.assertEqual(candidates[0]['receive_site_name'], '昆山委外点')
        self.assertIsNone(candidates[0]['supplier_id'])
        self.assertIsNone(candidates[0]['supplier_name'])
        self.assertEqual(candidates[0]['candidate_suppliers'], [])
        self.assertIsNone(candidates[0]['candidate_supplier_summary'])
        self.assertIsNone(candidates[0]['unit_price'])
        self.assertEqual(candidates[0]['total_price'], 0)
        self.assertEqual(candidates[0]['split_status'], 'grouped')
        self.assertFalse(candidates[0]['abnormal_flag'])
        self.assertIsNone(candidates[0]['abnormal_reason'])
```

- [ ] **Step 2: Remove direct tests for split-stage price enrichment**

Delete these tests from `test_purchase_workbench_service.py` because pricing is now owned by decision tests:

```python
test_enrich_split_pricing_uses_lowest_active_steel_price_without_changing_supplier
test_enrich_split_pricing_adds_matching_long_fee_to_base_steel_price
```

Do not delete decision-stage pricing tests in `test_purchase_decision_service.py`.

- [ ] **Step 3: Add a failing test that split detail does not call split pricing enrichment**

Add this test near the existing split detail tests:

```python
    async def test_get_split_workbench_detail_does_not_enrich_pricing_or_supplier_candidates(self):
        db = SimpleNamespace(execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 61,
                'request_id': 610,
                'request_no': 'PR610',
                'quantity': 3,
                'ordered_quantity': 0,
                'remaining_quantity': 3,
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
                'receive_mode': 'company_warehouse',
                'unit_price': None,
                'total_price': None,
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
            patch.object(PurchaseWorkbenchService, '_enrich_rows_with_split_pricing', AsyncMock()) as enrich_pricing,
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
        ):
            result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 610)

        enrich_pricing.assert_not_awaited()
        self.assertEqual(result.groups[0].categoryName, '模架')
        self.assertIsNone(result.groups[0].candidateSupplierSummary)
        self.assertEqual(result.groups[0].totalAmount, 0)
        self.assertIsNone(result.pendingDetails[0].candidateSupplierSummary)
        self.assertIsNone(result.pendingDetails[0].unitPrice)
        self.assertEqual(result.pendingDetails[0].totalAmount, 0)
```

- [ ] **Step 4: Run backend test to verify it fails**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: FAIL because `get_split_workbench_detail_services` still awaits `_enrich_rows_with_split_pricing`, and `_build_split_candidates_from_workbench_rows` still carries candidate/price fields.

- [ ] **Step 5: Commit tests**

```bash
git add ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git commit -m "test: lock split grouping boundary"
```

---

### Task 2: Remove Decision Data From Split Backend

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

- [ ] **Step 1: Stop decorating split rows with supplier candidates**

In `_decorate_rule_match_snapshots`, replace the matched-rule branch payload:

```python
                        'candidate_suppliers': candidate_suppliers,
                        'candidate_supplier_summary': candidate_supplier_summary,
```

with:

```python
                        'candidate_suppliers': [],
                        'candidate_supplier_summary': None,
```

Then remove the now-unused local assignment:

```python
                candidate_suppliers, candidate_supplier_summary = cls._build_rule_candidate_supplier_snapshot(
                    matched_rules
                )
```

Keep `_build_rule_candidate_supplier_snapshot` temporarily if other tests still reference it; remove it only if no references remain after `rg "_build_rule_candidate_supplier_snapshot"`.

- [ ] **Step 2: Stop pricing split-detail request rows**

In `get_split_workbench_detail_services`, remove:

```python
        request_rows = await cls._enrich_rows_with_split_pricing(db, request_rows)
```

Leave this flow:

```python
        request_rows = cls._decorate_request_rows(scoped_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        ready_rows = await cls._decorate_rule_match_snapshots(db, ready_rows)
```

- [ ] **Step 3: Stop pricing split overview rows**

Search the same service for the second call:

```python
        request_rows = await cls._enrich_rows_with_split_pricing(db, request_rows)
```

Remove it from the overview/history path as well. The overview should not depend on steel prices.

- [ ] **Step 4: Make split candidates grouping-only while preserving receive site**

In `_build_split_candidates_from_workbench_rows`, replace the current unit-price, total-price, and exception block:

```python
            unit_price = float(row.get('unit_price')) if row.get('unit_price') is not None else None
            total_price = cls._calculate_split_total_price(row, unit_price=unit_price, biz_type=biz_type)
            split_status, abnormal_flag, abnormal_reason, abnormal_note = cls._resolve_split_exception(
                row,
                biz_type=biz_type,
                has_supplier_candidates=bool(row.get('candidate_suppliers')),
                unit_price=unit_price,
            )
```

with:

```python
            unit_price = None
            total_price = 0.0
            split_status, abnormal_flag, abnormal_reason, abnormal_note = 'grouped', False, None, None
```

In the candidate payload, replace:

```python
                    'candidate_suppliers': row.get('candidate_suppliers') or [],
                    'candidate_supplier_summary': row.get('candidate_supplier_summary'),
```

with:

```python
                    'candidate_suppliers': [],
                    'candidate_supplier_summary': None,
```

Add receive-site pass-through if missing:

```python
                    'receive_site_id': row.get('receive_site_id'),
                    'receive_site_name': row.get('receive_site_name'),
                    'receive_site_type': row.get('receive_site_type'),
                    'receive_address_snapshot': row.get('receive_address_snapshot'),
```

- [ ] **Step 5: Simplify split group aggregation**

In `_build_workbench_split_groups`, keep `receive_site_*` aggregation, but stop collecting supplier candidate names. Replace:

```python
                    'candidate_suppliers': [],
                    'candidate_supplier_names': set(),
```

with:

```python
                    'candidate_suppliers': [],
                    'candidate_supplier_names': set(),
```

Then remove the loop that appends suppliers:

```python
            for supplier in item.get('candidate_suppliers') or []:
                ...
```

Keep the final fields explicitly empty:

```python
            group['candidate_supplier_names'] = []
            group['candidate_supplier_summary'] = None
            group['total_amount'] = 0.0
```

- [ ] **Step 6: Run backend test**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: PASS for the new boundary tests. If old tests still expect split-stage `steel_price_missing` or `supplier_candidate_missing`, update those tests in Task 3 instead of preserving old behavior.

- [ ] **Step 7: Commit implementation**

```bash
git add ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git commit -m "refactor: keep split workbench grouping only"
```

---

### Task 3: Stop Persisting Decision Price Snapshots During Split Confirm

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- Test: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

- [ ] **Step 1: Add failing test for split confirm persistence**

Add this test near `test_confirm_split_workbench_persists_receive_site_selection`:

```python
    async def test_confirm_split_workbench_persists_receive_site_without_decision_price_snapshots(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock(), execute=AsyncMock())
        detail_rows = [
            {
                'detail_id': 6201,
                'request_id': 620,
                'request_no': 'PR620',
                'quantity': 2,
                'ordered_quantity': 0,
                'remaining_quantity': 2,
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
                'unit_price': 5.8,
                'total_price': 23.2,
            }
        ]
        captured_groups = {}
        rule = SimpleNamespace(
            id=16,
            material_category='steel_plate',
            category_name='模架',
            legacy_category_name=None,
            keyword_text='托板,垫脚,模座',
            is_exact=0,
            force_split=0,
            supplier_id=18,
            supplier_name='Supplier A',
        )

        async def capture_replace_request_groups(_db, *, request_id, groups, operator_id=None):
            captured_groups['request_id'] = request_id
            captured_groups['groups'] = groups
            return [{'id': 1, 'group_no': 'PG20260521001'}]

        with (
            patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
            patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.list_rules',
                AsyncMock(return_value=[rule]),
            ),
            patch(
                'module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.replace_request_groups',
                AsyncMock(side_effect=capture_replace_request_groups),
            ),
            patch.object(PurchaseWorkbenchService, '_persist_group_supplier_candidates', AsyncMock()) as persist_candidates,
        ):
            await PurchaseWorkbenchService.confirm_split_workbench_services(
                db,
                request_id=620,
                assignments=[
                    {
                        'requestDetailId': 6201,
                        'targetGroupKey': 'pc:steel_plate:模架:M-620:company_warehouse',
                        'receiveSiteId': 88,
                        'receiveSiteName': '昆山委外点',
                        'receiveSiteType': 'outsource',
                        'receiveAddressSnapshot': '江苏省苏州市昆山市',
                    }
                ],
                operator_id=1,
                operator_name='tester',
            )

        persist_candidates.assert_not_awaited()
        group = captured_groups['groups'][0]
        self.assertEqual(group['receive_site_id'], 88)
        self.assertEqual(group['receive_site_name'], '昆山委外点')
        self.assertEqual(group['total_amount'], 0)
        self.assertEqual(group['split_status'], 'grouped')
        self.assertFalse(group['abnormal_flag'])
        self.assertIsNone(group['abnormal_reason'])
        self.assertIsNone(group['details'][0]['unit_price'])
        self.assertEqual(group['details'][0]['total_price'], 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: FAIL if `_persist_group_supplier_candidates` is still awaited or group/detail price fields still carry split-stage values.

- [ ] **Step 3: Stop persisting group candidates during split confirm**

In `PurchaseWorkbenchService.confirm_split_workbench_services`, remove:

```python
        await cls._persist_group_supplier_candidates(
            db,
            groups=final_groups,
            persisted_groups=persisted_groups,
            operator_id=operator_id,
        )
```

Leave `persisted_groups = await PurchaseRequestSplitGroupDao.replace_request_groups(...)` intact.

- [ ] **Step 4: Stop writing split price snapshots in replace_request_groups**

In `PurchaseRequestSplitGroupDao.replace_request_groups`, replace:

```python
                total_amount=float(group.get('total_amount') or 0),
```

with:

```python
                total_amount=0,
```

In the detail insert inside `replace_request_groups`, replace:

```python
                        snapshot_supplier_id=int(detail['supplier_id']) if detail.get('supplier_id') is not None else None,
                        snapshot_supplier_name=detail.get('supplier_name'),
                        unit_price=float(detail.get('unit_price')) if detail.get('unit_price') is not None else None,
                        total_price=float(detail.get('total_price') or 0),
                        steel_base_unit_price=float(detail.get('steel_base_unit_price'))
                        if detail.get('steel_base_unit_price') is not None
                        else None,
                        steel_long_fee_rule_id=cls._optional_int(detail.get('steel_long_fee_rule_id')),
                        steel_long_fee_price=float(detail.get('steel_long_fee_price'))
                        if detail.get('steel_long_fee_price') is not None
                        else None,
```

with:

```python
                        snapshot_supplier_id=None,
                        snapshot_supplier_name=None,
                        unit_price=None,
                        total_price=0,
                        steel_base_unit_price=None,
                        steel_long_fee_rule_id=None,
                        steel_long_fee_price=None,
```

Do not change `create_group` in this task; reject-transfer paths can still create an already-decisioned transfer group.

- [ ] **Step 5: Run backend tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: both PASS. Decision tests confirm supplier/price behavior still works after split no longer writes snapshots.

- [ ] **Step 6: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git commit -m "refactor: stop split confirm persisting decision snapshots"
```

---

### Task 4: Align Split Workbench Frontend and Frontend Test

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
- Modify: `ruoyi-fastapi-frontend/tests/purchase-split-workbench-page.test.mjs`
- Test: `ruoyi-fastapi-frontend/tests/purchase-split-workbench-page.test.mjs`

- [ ] **Step 1: Update frontend page test**

Replace the old assertion:

```javascript
assert.match(pageSource, /candidateSupplierSummary/, "split workbench should render candidate supplier summary from split rules");
```

with:

```javascript
assert.doesNotMatch(pageSource, /candidateSupplierSummary/, "split workbench should not render decision-stage supplier summary");
assert.match(pageSource, /receiveSiteId/, "split workbench should keep receive site selection in split grouping");
assert.match(pageSource, /收货点选择|鏀惰揣鐐归€夋嫨/, "split workbench should expose receive site selection");
```

- [ ] **Step 2: Remove split candidate supplier normalization**

In `splitWorkbench/index.vue`, if `normalizeDetail` or `normalizeGroup` maps `candidateSupplierSummary`, delete that field. The normalized group should keep:

```javascript
return {
  groupKey: item.groupKey ?? item.group_key ?? "",
  moldId: item.moldId ?? item.mold_id,
  moldNo: item.moldNo ?? item.mold_no ?? "",
  bizType: item.bizType ?? item.biz_type ?? "",
  categoryName: item.categoryName ?? item.category_name ?? "",
  receiveMode: item.receiveMode ?? item.receive_mode ?? "company_warehouse",
  receiveSiteId: receiveSiteId === undefined || receiveSiteId === null || receiveSiteId === "" ? null : Number(receiveSiteId),
  receiveSiteName: item.receiveSiteName ?? item.receive_site_name ?? "",
  receiveSiteType: item.receiveSiteType ?? item.receive_site_type ?? "",
  receiveAddressSnapshot: item.receiveAddressSnapshot ?? item.receive_address_snapshot ?? "",
  totalQuantity: Number(item.totalQuantity ?? item.total_quantity ?? 0),
  detailIds: item.detailIds ?? item.detail_ids ?? [],
};
```

- [ ] **Step 3: Keep receive-site submit payload**

Verify `confirmSplitAndCreateOrders` still sends:

```javascript
{
  requestDetailId: detail.requestDetailId,
  targetGroupKey: group.groupKey,
  receiveSiteId: group.receiveSiteId,
  receiveSiteName: group.receiveSiteName,
  receiveSiteType: group.receiveSiteType,
  receiveAddressSnapshot: group.receiveAddressSnapshot,
}
```

Do not remove this payload; it is part of the intended boundary.

- [ ] **Step 4: Run frontend targeted test**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/purchase-split-workbench-page.test.mjs
```

Expected: PASS.

- [ ] **Step 5: Run frontend build**

Run:

```bash
cd ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: build succeeds.

- [ ] **Step 6: Commit**

```bash
git add ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue ruoyi-fastapi-frontend/tests/purchase-split-workbench-page.test.mjs
git commit -m "refactor: keep split page focused on grouping and receive site"
```

---

### Task 5: End-to-End Regression Verification

**Files:**
- Modify only if verification exposes regressions.
- Test: backend unit tests and frontend build.

- [ ] **Step 1: Run backend split tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_workbench_service.py"
```

Expected: PASS.

- [ ] **Step 2: Run backend decision tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_decision_service.py"
```

Expected: PASS, especially receive-site ranking and decision-stage pricing tests.

- [ ] **Step 3: Run purchase order tests**

Run:

```bash
cd ruoyi-fastapi-backend
python -m unittest discover -s tests -p "test_purchase_order_service.py"
```

Expected: PASS. This confirms decision-confirmed groups can still generate purchase orders.

- [ ] **Step 4: Run frontend split and decision page tests**

Run:

```bash
cd ruoyi-fastapi-frontend
node tests/purchase-split-workbench-page.test.mjs
node tests/purchase-decision-page.test.mjs
```

Expected: PASS.

- [ ] **Step 5: Run production frontend build**

Run:

```bash
cd ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: build succeeds.

- [ ] **Step 6: Manual business check**

Use one approved purchase request that has steel detail rows:

1. Open split workbench.
2. Choose receive site on each split group.
3. Confirm split.
4. Verify split group stores `receive_site_id`, `receive_site_name`, `receive_site_type`.
5. Verify split page does not show supplier recommendation or amount.
6. Open decision page for the group.
7. Verify supplier candidates appear and ranking reason uses receive-site priority when configured.
8. Verify measured amount and detail unit price appear in decision drawer.
9. Confirm supplier, delivery date, pricing mode, final price.
10. Generate purchase order.

Expected result: split decides "which group and where to receive"; decision decides "which supplier and what price".

- [ ] **Step 7: Commit verification fixes if any**

If verification required fixes:

```bash
git add ruoyi-fastapi-backend ruoyi-fastapi-frontend
git commit -m "fix: align purchase split boundary regressions"
```

If no fixes were needed, do not create an empty commit.

---

## Self-Review

- Spec coverage: The plan keeps receive-site selection in split workbench, removes supplier/price behavior from split, and preserves decision-stage supplier ranking and pricing.
- Placeholder scan: No TBD/TODO placeholders remain; each task has concrete files, snippets, and commands.
- Type consistency: The plan consistently uses backend snake_case fields (`receive_site_id`, `total_price`) and frontend camelCase fields (`receiveSiteId`, `totalAmount`) at the API boundary.
