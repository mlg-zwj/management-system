# Group Supplier Candidates Only Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make split-group supplier candidates the only supplier decision candidate layer and remove persisted detail-level supplier candidates from the purchase flow.

**Architecture:** Introduce a focused group candidate builder that computes `purchase_request_group_supplier_candidate` rows directly from split group context. Purchase decision and split workbench persistence call this builder instead of aggregating `purchase_request_supplier_candidate`. Detail-level supplier candidate APIs, models, DAO methods, and table are removed after the group path is covered.

**Tech Stack:** FastAPI, SQLAlchemy async ORM, PostgreSQL, unittest, Vue frontend source checks.

---

## File Structure

- Create: `ruoyi-fastapi-backend/module_admin/service/purchase_group_supplier_candidate_service.py`
  - Owns group-level candidate calculation.
  - Inputs: split group snapshot, group detail snapshots, current operator id.
  - Output: payloads ready for `purchase_request_group_supplier_candidate`.
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
  - Replaces `_build_group_candidate_payloads` and `_get_or_rebuild_group_candidates` internals with direct group candidate service calls.
  - Keeps pricing, receive-site, and category priority application.
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
  - Replaces `_load_detail_candidate_map` and detail-candidate aggregation during split persistence.
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py`
  - Keeps group candidate methods.
  - Removes detail candidate CRUD.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py`
  - Removes `PurchaseRequestSupplierCandidate`.
  - Keeps `PurchaseRequestGroupSupplierCandidate` and `PurchaseRequestSupplierMatchRule`.
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_supplier_candidate_vo.py`
  - Removes detail candidate request/response models.
  - Keeps group decision candidate models where they are still used.
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
  - Delete the detail-level candidate service after callers are removed.
- Modify: `ruoyi-fastapi-backend/module_admin/controller/purchase_request_detail_controller.py`
  - Remove detail candidate match/list/confirm endpoints.
- Modify: `ruoyi-fastapi-backend/module_admin/controller/purchase_request_controller.py`
  - Remove batch detail supplier match endpoint if still present.
- Create: `ruoyi-fastapi-backend/sql/2026-05-23_group_supplier_candidates_only.sql`
  - Drops `purchase_request_supplier_candidate`.
  - Removes runtime cleanup references to that table through a follow-up edit.
- Modify tests:
  - `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
  - `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
  - `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_candidate_dao.py`
  - `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`
  - `ruoyi-fastapi-backend/tests/test_purchase_runtime_cleanup_sql.py`

---

### Task 1: Add Group Candidate Builder Tests

**Files:**
- Create: `ruoyi-fastapi-backend/tests/test_purchase_group_supplier_candidate_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/purchase_group_supplier_candidate_service.py`

- [ ] **Step 1: Write failing tests for direct group candidate generation**

Create `ruoyi-fastapi-backend/tests/test_purchase_group_supplier_candidate_service.py`:

```python
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

common_util_stub = types.ModuleType("utils.common_util")
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules["utils.common_util"] = common_util_stub

from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService


class PurchaseGroupSupplierCandidateServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_build_payloads_uses_category_config_as_primary_source(self):
        group = {
            "id": 98,
            "request_id": 78,
            "group_uid": "MS-78-98",
            "biz_type": "steel_plate",
            "category_name": "mold-base",
        }
        details = [
            {"request_detail_id": 1044, "material_id": None, "material_name": "upper plate"},
            {"request_detail_id": 1045, "material_id": None, "material_name": "foot"},
        ]
        config_rows = [
            SimpleNamespace(supplier_id=920208, supplier_name="Kebo", enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=920209, supplier_name="Hongxingtai", enabled=1, priority_no=2),
        ]
        partners = [
            SimpleNamespace(id=920208, partner_name="Kebo", status="active", is_deleted=0, partner_type=2),
            SimpleNamespace(id=920209, partner_name="Hongxingtai", status="active", is_deleted=0, partner_type=2),
        ]

        with (
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.SupplierSplitCategoryConfigDao.list_by_category",
                AsyncMock(return_value=config_rows),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_partners_by_ids",
                AsyncMock(return_value=partners),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.MaterialSupplierDao.get_active_by_material_id",
                AsyncMock(return_value=[]),
            ),
        ):
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                SimpleNamespace(),
                group=group,
                details=details,
                operator_id=1,
            )

        self.assertEqual([item["partner_id"] for item in payloads], [920208, 920209])
        self.assertEqual(payloads[0]["source_type"], "category_config")
        self.assertEqual(payloads[0]["metadata"]["detailIds"], [1044, 1045])

    async def test_build_payloads_falls_back_to_active_category_suppliers(self):
        group = {"id": 99, "request_id": 78, "group_uid": "MS-78-99", "biz_type": "steel_plate", "category_name": "parts"}
        details = [{"request_detail_id": 1074, "material_id": None, "material_name": "die"}]
        partners = [
            SimpleNamespace(id=920207, partner_name="Hanyue", status="active", is_deleted=0, partner_type=2, category_name="钢料"),
            SimpleNamespace(id=920208, partner_name="Kebo", status="active", is_deleted=0, partner_type=2, category_name="钢料"),
        ]

        with (
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.SupplierSplitCategoryConfigDao.list_by_category",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.MaterialSupplierDao.get_active_by_material_id",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_procure_suppliers_by_category",
                AsyncMock(return_value=partners),
            ),
        ):
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                SimpleNamespace(),
                group=group,
                details=details,
                operator_id=2,
            )

        self.assertEqual([item["partner_id"] for item in payloads], [920207, 920208])
        self.assertEqual(payloads[0]["source_type"], "supplier_master")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_group_supplier_candidate_service
```

Expected: FAIL with `ModuleNotFoundError` for `purchase_group_supplier_candidate_service`.

- [ ] **Step 3: Add minimal service skeleton**

Create `ruoyi-fastapi-backend/module_admin/service/purchase_group_supplier_candidate_service.py`:

```python
from module_admin.dao.material_supplier_dao import MaterialSupplierDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao


class PurchaseGroupSupplierCandidateService:
    CATEGORY_LABELS = {
        "steel_plate": "钢料",
        "hardware_standard": "五金",
    }

    @staticmethod
    def _clean_text(value) -> str:
        return str(value or "").strip()

    @classmethod
    def _get_group_value(cls, group, key: str, default=None):
        return group.get(key, default) if isinstance(group, dict) else getattr(group, key, default)

    @classmethod
    def _get_detail_value(cls, detail, key: str, default=None):
        return detail.get(key, default) if isinstance(detail, dict) else getattr(detail, key, default)

    @classmethod
    def _category_label(cls, biz_type: str | None) -> str | None:
        normalized = cls._clean_text(biz_type)
        return cls.CATEGORY_LABELS.get(normalized) or normalized or None

    @classmethod
    def _base_payload(cls, *, group, supplier_id: int, supplier_name: str | None, source_type: str, rank_no: int, detail_ids: list[int], operator_id: int | None):
        return {
            "request_id": int(cls._get_group_value(group, "request_id")),
            "split_group_id": int(cls._get_group_value(group, "id")),
            "group_uid": cls._get_group_value(group, "group_uid"),
            "biz_type": cls._get_group_value(group, "biz_type"),
            "category_name": cls._get_group_value(group, "category_name"),
            "partner_id": int(supplier_id),
            "partner_name": supplier_name,
            "rank_no": rank_no,
            "match_score": 0,
            "price_score": 0,
            "delivery_score": 0,
            "quality_score": 0,
            "cooperation_score": 0,
            "total_score": 0,
            "price": None,
            "status": "pending",
            "source_type": source_type,
            "match_rule_id": None,
            "match_reason": source_type,
            "metadata": {"detailIds": detail_ids},
            "created_by": operator_id,
            "updated_by": operator_id,
        }

    @classmethod
    async def build_payloads(cls, db, *, group, details: list, operator_id: int | None = None) -> list[dict]:
        detail_ids = [
            int(cls._get_detail_value(detail, "request_detail_id"))
            for detail in details
            if cls._get_detail_value(detail, "request_detail_id") is not None
        ]
        biz_type = cls._clean_text(cls._get_group_value(group, "biz_type"))
        category_name = cls._clean_text(cls._get_group_value(group, "category_name"))

        config_rows = await SupplierSplitCategoryConfigDao.list_by_category(
            db,
            material_category=biz_type,
            category_name=category_name,
        )
        enabled_configs = [
            row for row in config_rows if int(getattr(row, "enabled", 0) or 0) == 1 and getattr(row, "supplier_id", None) is not None
        ]
        if enabled_configs:
            enabled_configs.sort(
                key=lambda item: (
                    getattr(item, "priority_no", None) is None,
                    int(getattr(item, "priority_no", 999999) or 999999),
                    int(getattr(item, "supplier_id")),
                )
            )
            supplier_ids = [int(getattr(item, "supplier_id")) for item in enabled_configs]
            partners = await PartnerDao.list_partners_by_ids(db, supplier_ids)
            partner_map = {int(item.id): item for item in partners if getattr(item, "id", None) is not None}
            payloads = []
            for index, config in enumerate(enabled_configs, start=1):
                supplier_id = int(getattr(config, "supplier_id"))
                partner = partner_map.get(supplier_id)
                supplier_name = getattr(partner, "partner_name", None) or getattr(config, "supplier_name", None)
                payloads.append(
                    cls._base_payload(
                        group=group,
                        supplier_id=supplier_id,
                        supplier_name=supplier_name,
                        source_type="category_config",
                        rank_no=index,
                        detail_ids=detail_ids,
                        operator_id=operator_id,
                    )
                )
            return payloads

        category_label = cls._category_label(biz_type)
        partners = await PartnerDao.list_procure_suppliers_by_category(db, category_label)
        payloads = []
        for index, partner in enumerate(partners, start=1):
            payloads.append(
                cls._base_payload(
                    group=group,
                    supplier_id=int(partner.id),
                    supplier_name=getattr(partner, "partner_name", None),
                    source_type="supplier_master",
                    rank_no=index,
                    detail_ids=detail_ids,
                    operator_id=operator_id,
                )
            )
        return payloads
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_group_supplier_candidate_service
```

Expected: OK.

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/tests/test_purchase_group_supplier_candidate_service.py ruoyi-fastapi-backend/module_admin/service/purchase_group_supplier_candidate_service.py
git commit -m "feat: add group supplier candidate builder"
```

---

### Task 2: Switch Purchase Decision To Direct Group Candidate Builder

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`

- [ ] **Step 1: Write failing test that decision rebuild does not call detail candidates**

Add this test to `PurchaseDecisionServiceTestCase` in `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`:

```python
    async def test_rebuild_group_candidates_uses_group_builder_without_detail_candidates(self):
        group = SimpleNamespace(id=98, request_id=78, group_uid="MS-78-98", biz_type="steel_plate", category_name="mold-base")
        details = [SimpleNamespace(request_detail_id=1044), SimpleNamespace(request_detail_id=1045)]
        payloads = [
            {
                "request_id": 78,
                "split_group_id": 98,
                "group_uid": "MS-78-98",
                "biz_type": "steel_plate",
                "category_name": "mold-base",
                "partner_id": 920208,
                "partner_name": "Kebo",
                "rank_no": 1,
                "match_score": 0,
                "price_score": 0,
                "delivery_score": 0,
                "quality_score": 0,
                "cooperation_score": 0,
                "total_score": 0,
                "price": None,
                "status": "pending",
                "source_type": "category_config",
                "match_rule_id": None,
                "match_reason": "category_config",
                "metadata": {"detailIds": [1044, 1045]},
                "created_by": None,
                "updated_by": None,
            }
        ]
        created = SimpleNamespace(**payloads[0], id=501)

        with (
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.list_group_candidates_by_split_group_id",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.list_group_details",
                AsyncMock(return_value=details),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseGroupSupplierCandidateService.build_payloads",
                AsyncMock(return_value=payloads),
            ) as build_payloads,
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierMatchService.list_candidates_by_detail_services",
                AsyncMock(side_effect=AssertionError("detail candidates must not be used")),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.purchase_decision_service.PurchaseRequestSupplierCandidateDao.add_group_candidate",
                AsyncMock(return_value=created),
            ),
            patch.object(PurchaseDecisionService, "_apply_receive_site_priority", AsyncMock(side_effect=lambda db, group, rows: rows)),
            patch.object(PurchaseDecisionService, "_apply_supplier_price_priority", AsyncMock(side_effect=lambda db, group, details, rows: rows)),
            patch.object(PurchaseDecisionService, "_apply_supplier_category_config_priority", AsyncMock(side_effect=lambda db, group, rows: rows)),
        ):
            result = await PurchaseDecisionService._get_or_rebuild_group_candidates(SimpleNamespace(), 98, group)

        build_payloads.assert_awaited_once()
        self.assertEqual([item.partner_id for item in result], [920208])
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_decision_service.PurchaseDecisionServiceTestCase.test_rebuild_group_candidates_uses_group_builder_without_detail_candidates
```

Expected: FAIL because `PurchaseGroupSupplierCandidateService` is not imported and `_get_or_rebuild_group_candidates` still calls detail candidates.

- [ ] **Step 3: Modify service imports**

In `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`, add:

```python
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
```

- [ ] **Step 4: Replace detail candidate rebuild block**

In `_get_or_rebuild_group_candidates`, replace the block that builds `detail_candidate_map` and calls `_build_group_candidate_payloads` with:

```python
        payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
            db,
            group=group,
            details=details,
            operator_id=None,
        )
```

Keep these existing lines after it:

```python
        payloads = await cls._apply_receive_site_priority(db, group, payloads)
        payloads = await cls._apply_supplier_price_priority(db, group, details, payloads)
        payloads = await cls._apply_supplier_category_config_priority(db, group, payloads)
```

- [ ] **Step 5: Remove unused decision helper**

Delete `_build_group_candidate_payloads` from `purchase_decision_service.py` after all tests in this task pass. Keep `_get_or_rebuild_group_candidates`.

- [ ] **Step 6: Run focused decision tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_decision_service
```

Expected: OK.

- [ ] **Step 7: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py
git commit -m "refactor: build decision candidates at group level"
```

---

### Task 3: Switch Split Workbench Persistence To Direct Group Candidate Builder

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`

- [ ] **Step 1: Write failing test that split persistence does not load detail candidates**

Add this test to `PurchaseWorkbenchServiceTestCase`:

```python
    async def test_persist_group_supplier_candidates_uses_group_builder_without_detail_candidates(self):
        groups = [
            {
                "request_ids": [78],
                "group_uid": "MS-78-98",
                "biz_type": "steel_plate",
                "category_name": "mold-base",
                "details": [{"request_detail_id": 1044}, {"request_detail_id": 1045}],
            }
        ]
        persisted_groups = [{"id": 98}]
        payloads = [
            {
                "request_id": 78,
                "split_group_id": 98,
                "group_uid": "MS-78-98",
                "biz_type": "steel_plate",
                "category_name": "mold-base",
                "partner_id": 920208,
                "partner_name": "Kebo",
                "rank_no": 1,
                "match_score": 0,
                "price_score": 0,
                "delivery_score": 0,
                "quality_score": 0,
                "cooperation_score": 0,
                "total_score": 0,
                "price": None,
                "status": "pending",
                "source_type": "category_config",
                "match_rule_id": None,
                "match_reason": "category_config",
                "metadata": {"detailIds": [1044, 1045]},
                "created_by": 1,
                "updated_by": 1,
            }
        ]

        with (
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseGroupSupplierCandidateService.build_payloads",
                AsyncMock(return_value=payloads),
            ) as build_payloads,
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseRequestSupplierMatchService.list_candidates_by_detail_services",
                AsyncMock(side_effect=AssertionError("detail candidates must not be used")),
            ),
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id",
                AsyncMock(),
            ),
            patch(
                "module_admin.service.purchase_workbench_service.PurchaseRequestSupplierCandidateDao.add_group_candidate",
                AsyncMock(),
            ) as add_group_candidate,
        ):
            await PurchaseWorkbenchService._persist_group_supplier_candidates(
                SimpleNamespace(execute=True),
                groups=groups,
                persisted_groups=persisted_groups,
                operator_id=1,
            )

        build_payloads.assert_awaited_once()
        add_group_candidate.assert_awaited_once()
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_workbench_service.PurchaseWorkbenchServiceTestCase.test_persist_group_supplier_candidates_uses_group_builder_without_detail_candidates
```

Expected: FAIL because workbench still calls detail candidate services.

- [ ] **Step 3: Modify service imports**

In `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`, add:

```python
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
```

- [ ] **Step 4: Replace `_persist_group_supplier_candidates` internals**

Replace the `detail_ids`, `detail_candidate_map`, and `_build_group_candidate_payloads` usage with:

```python
        for group, persisted_group in zip(groups, persisted_groups):
            group_id = int(persisted_group['id']) if isinstance(persisted_group, dict) else int(persisted_group.id)
            group_for_builder = {**group, "id": group_id}
            await PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id(db, group_id)
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                db,
                group=group_for_builder,
                details=group.get("details", []),
                operator_id=operator_id,
            )
            for payload in payloads:
                await PurchaseRequestSupplierCandidateDao.add_group_candidate(db, payload)
```

- [ ] **Step 5: Remove workbench detail aggregation helpers**

Delete these methods from `purchase_workbench_service.py` after focused tests pass:

```python
_load_detail_candidate_map
_build_group_candidate_payloads
```

- [ ] **Step 6: Run focused workbench tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_workbench_service
```

Expected: OK.

- [ ] **Step 7: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git commit -m "refactor: persist group candidates directly"
```

---

### Task 4: Remove Detail Candidate APIs And Service

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py`
- Modify: `ruoyi-fastapi-backend/module_admin/controller/purchase_request_detail_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/controller/purchase_request_controller.py`
- Delete or empty: `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_supplier_candidate_vo.py`

- [ ] **Step 1: Add source-level tests that detail candidate endpoints are gone**

Add to `ProcureCrabMasterPricePagesSqlTestCase` or a new test class in `test_procurecrab_master_price_pages.py`:

```python
    def test_detail_supplier_candidate_endpoints_are_removed(self):
        controller_path = BACKEND_ROOT / "module_admin" / "controller" / "purchase_request_detail_controller.py"
        content = controller_path.read_text(encoding="utf-8")

        self.assertNotIn("supplier-match", content)
        self.assertNotIn("supplier-candidate/list", content)
        self.assertNotIn("supplier-confirm", content)
        self.assertNotIn("PurchaseRequestSupplierMatchService", content)
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_procurecrab_master_price_pages.ProcureCrabMasterPricePagesSqlTestCase.test_detail_supplier_candidate_endpoints_are_removed
```

Expected: FAIL because the endpoints still exist.

- [ ] **Step 3: Remove imports and endpoint functions**

In `purchase_request_detail_controller.py`, remove imports for:

```python
PurchaseRequestSupplierCandidateModel
PurchaseRequestSupplierDecisionConfirmModel
PurchaseRequestSupplierDecisionModel
PurchaseRequestSupplierDecisionResultModel
PurchaseRequestSupplierMatchResultModel
PurchaseRequestSupplierMatchService
```

Delete endpoint functions:

```python
match_purchase_request_detail_suppliers
list_purchase_request_detail_supplier_candidates
list_purchase_request_detail_supplier_decisions
confirm_purchase_request_detail_supplier
```

- [ ] **Step 4: Remove batch detail match endpoint**

In `purchase_request_controller.py`, remove imports and endpoint code that returns `PurchaseRequestSupplierBatchMatchResultModel` or calls `PurchaseRequestSupplierMatchService.match_request_services`.

- [ ] **Step 5: Remove detail supplier service module**

Delete `ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py` if no references remain.

Run:

```powershell
rg -n "PurchaseRequestSupplierMatchService|purchase_request_supplier_match_service|supplier-candidate/list|supplier-match|supplier-confirm" ruoyi-fastapi-backend/module_admin ruoyi-fastapi-backend/tests ruoyi-fastapi-frontend/src -S
```

Expected: no production references. Test references should only be removed or updated in the next step.

- [ ] **Step 6: Remove obsolete tests**

Delete `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`.

Update any remaining tests that patch `PurchaseRequestSupplierMatchService.list_candidates_by_detail_services` to patch `PurchaseGroupSupplierCandidateService.build_payloads` instead.

- [ ] **Step 7: Run controller and service tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_procurecrab_master_price_pages ruoyi-fastapi-backend.tests.test_purchase_decision_service ruoyi-fastapi-backend.tests.test_purchase_workbench_service
```

Expected: OK.

- [ ] **Step 8: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/controller/purchase_request_detail_controller.py ruoyi-fastapi-backend/module_admin/controller/purchase_request_controller.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_supplier_candidate_vo.py ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py
git add -u ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py
git commit -m "refactor: remove detail supplier candidate APIs"
```

---

### Task 5: Remove Detail Candidate ORM And DAO Methods

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_request_supplier_candidate_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py`

- [ ] **Step 1: Add source-level DAO test**

Update `test_purchase_request_supplier_candidate_dao.py` to assert the DAO only exposes group candidate methods:

```python
    def test_detail_candidate_dao_methods_are_removed(self):
        dao_path = BACKEND_ROOT / "module_admin" / "dao" / "purchase_request_supplier_candidate_dao.py"
        content = dao_path.read_text(encoding="utf-8")

        self.assertNotIn("PurchaseRequestSupplierCandidate", content)
        self.assertNotIn("list_candidates_by_detail_id", content)
        self.assertNotIn("delete_candidates_by_detail_id", content)
        self.assertNotIn("add_candidate", content)
        self.assertIn("list_group_candidates_by_split_group_id", content)
        self.assertIn("add_group_candidate", content)
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_request_supplier_candidate_dao
```

Expected: FAIL because the DAO still imports and exposes detail candidate methods.

- [ ] **Step 3: Remove ORM class**

In `purchase_request_supplier_candidate_do.py`, delete:

```python
class PurchaseRequestSupplierCandidate(Base):
    __tablename__ = 'purchase_request_supplier_candidate'
    ...
```

Keep:

```python
PurchaseRequestGroupSupplierCandidate
PurchaseRequestSupplierMatchRule
```

- [ ] **Step 4: Remove DAO imports and methods**

In `purchase_request_supplier_candidate_dao.py`, remove `PurchaseRequestSupplierCandidate` from the import list.

Delete methods:

```python
list_candidates_by_detail_id
delete_candidates_by_detail_id
delete_candidates_by_detail_ids
add_candidate
get_candidate_by_detail_partner
clear_final_flags_by_detail_id
update_candidate
```

Keep methods:

```python
list_group_candidates_by_split_group_id
delete_group_candidates_by_split_group_id
add_group_candidate
mark_group_candidate_selected
list_rules
get_rule_by_source
add_rule
update_rule
```

- [ ] **Step 5: Run reference search**

Run:

```powershell
rg -n "PurchaseRequestSupplierCandidate|list_candidates_by_detail_id|delete_candidates_by_detail_id|add_candidate|get_candidate_by_detail_partner|clear_final_flags_by_detail_id" ruoyi-fastapi-backend/module_admin ruoyi-fastapi-backend/tests -S
```

Expected: no results.

- [ ] **Step 6: Run DAO tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_request_supplier_candidate_dao
```

Expected: OK.

- [ ] **Step 7: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_supplier_candidate_do.py ruoyi-fastapi-backend/module_admin/dao/purchase_request_supplier_candidate_dao.py ruoyi-fastapi-backend/tests/test_purchase_request_supplier_candidate_dao.py
git commit -m "refactor: remove detail supplier candidate dao"
```

---

### Task 6: Add Migration To Drop Detail Candidate Table

**Files:**
- Create: `ruoyi-fastapi-backend/sql/2026-05-23_group_supplier_candidates_only.sql`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_runtime_cleanup_sql.py`
- Modify: `ruoyi-fastapi-backend/sql/2026-05-12_purchase_runtime_cleanup.sql`

- [ ] **Step 1: Write failing migration test**

Add to `test_purchase_runtime_cleanup_sql.py`:

```python
    def test_group_supplier_candidate_migration_drops_detail_candidate_table(self):
        sql_path = BACKEND_ROOT / "sql" / "2026-05-23_group_supplier_candidates_only.sql"
        content = sql_path.read_text(encoding="utf-8")

        self.assertIn("DROP TABLE IF EXISTS public.purchase_request_supplier_candidate", content)
        self.assertNotIn("purchase_request_group_supplier_candidate", content.split("DROP TABLE IF EXISTS public.purchase_request_supplier_candidate")[0])
```

Update existing cleanup test to assert cleanup no longer deletes from the detail table:

```python
        self.assertNotIn("DELETE FROM public.purchase_request_supplier_candidate", content)
```

- [ ] **Step 2: Run test and verify failure**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_runtime_cleanup_sql
```

Expected: FAIL because the migration does not exist and cleanup still references the old table.

- [ ] **Step 3: Add migration SQL**

Create `ruoyi-fastapi-backend/sql/2026-05-23_group_supplier_candidates_only.sql`:

```sql
-- Supplier candidate decisions are now stored only at split-group level.
DROP TABLE IF EXISTS public.purchase_request_supplier_candidate;
```

- [ ] **Step 4: Update cleanup SQL**

In `ruoyi-fastapi-backend/sql/2026-05-12_purchase_runtime_cleanup.sql`, remove:

```sql
DELETE FROM public.purchase_request_supplier_candidate;
```

Keep:

```sql
DELETE FROM public.purchase_request_group_supplier_candidate;
```

- [ ] **Step 5: Run migration test**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_runtime_cleanup_sql
```

Expected: OK.

- [ ] **Step 6: Apply migration to current database after code passes**

Run:

```powershell
$env:PGPASSWORD='123'; & 'D:\Program Files\PostgreSQL\18\bin\psql.exe' -h 192.168.3.178 -p 5432 -U postgres -d postgres -v ON_ERROR_STOP=1 -f ruoyi-fastapi-backend/sql/2026-05-23_group_supplier_candidates_only.sql
```

Expected: `DROP TABLE`.

- [ ] **Step 7: Verify table is gone**

Run:

```powershell
$env:PGPASSWORD='123'; & 'D:\Program Files\PostgreSQL\18\bin\psql.exe' -h 192.168.3.178 -p 5432 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "SELECT COUNT(*) AS detail_candidate_tables FROM information_schema.tables WHERE table_schema='public' AND table_name='purchase_request_supplier_candidate';"
```

Expected: `detail_candidate_tables` is `0`.

- [ ] **Step 8: Commit**

```powershell
git add ruoyi-fastapi-backend/sql/2026-05-23_group_supplier_candidates_only.sql ruoyi-fastapi-backend/sql/2026-05-12_purchase_runtime_cleanup.sql ruoyi-fastapi-backend/tests/test_purchase_runtime_cleanup_sql.py
git commit -m "db: drop detail supplier candidate table"
```

---

### Task 7: Final Verification

**Files:**
- No production file edits.

- [ ] **Step 1: Run backend focused tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_group_supplier_candidate_service ruoyi-fastapi-backend.tests.test_purchase_decision_service ruoyi-fastapi-backend.tests.test_purchase_workbench_service ruoyi-fastapi-backend.tests.test_purchase_request_supplier_candidate_dao ruoyi-fastapi-backend.tests.test_purchase_runtime_cleanup_sql ruoyi-fastapi-backend.tests.test_procurecrab_master_price_pages
```

Expected: OK.

- [ ] **Step 2: Run production reference search**

Run:

```powershell
rg -n "purchase_request_supplier_candidate|PurchaseRequestSupplierCandidate|PurchaseRequestSupplierMatchService|supplier-candidate/list|supplier-match|supplier-confirm" ruoyi-fastapi-backend/module_admin ruoyi-fastapi-frontend/src -S
```

Expected: no results for detail-level candidate table, detail candidate ORM, detail match service, or detail supplier endpoints. Results for `purchase_request_group_supplier_candidate` are valid.

- [ ] **Step 3: Verify group candidate table remains**

Run:

```powershell
$env:PGPASSWORD='123'; & 'D:\Program Files\PostgreSQL\18\bin\psql.exe' -h 192.168.3.178 -p 5432 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "SELECT COUNT(*) AS group_candidate_tables FROM information_schema.tables WHERE table_schema='public' AND table_name='purchase_request_group_supplier_candidate';"
```

Expected: `group_candidate_tables` is `1`.

- [ ] **Step 4: Run frontend source tests affected by purchase decision**

Run:

```powershell
cd ruoyi-fastapi-frontend
node tests/purchase-decision-page.test.mjs
node tests/purchase-split-workbench-page.test.mjs
```

Expected: both tests pass.

- [ ] **Step 5: Commit verification-only updates if any tests were adjusted**

If no files changed in this task, do not create a commit.

---

## Self-Review

- Spec coverage: The plan replaces detail-level candidate generation in both decision and split workbench paths, removes old APIs, removes old ORM/DAO methods, and drops the old table.
- Placeholder scan: No placeholder steps remain. Each task has exact files, concrete code or deletion targets, commands, and expected results.
- Type consistency: New service method is consistently named `PurchaseGroupSupplierCandidateService.build_payloads`. Payload keys match `PurchaseRequestGroupSupplierCandidate` fields used by the existing DAO.
