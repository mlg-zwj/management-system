# Material Density Authority Switch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Switch steel weight density lookup in `management-system` from `material.density` to the new `material_density` authority table.

**Architecture:** Add a dedicated ORM model for `material_density`, update the design upload parse service to read densities only from that table, and preserve the existing fallback behavior of `7.85` when no material mark matches. Keep the change scoped to the steel weight parsing path.

**Tech Stack:** Python, SQLAlchemy async ORM, unittest, PostgreSQL

---

### Task 1: Add regression tests for authority-table lookup

**Files:**
- Modify: `management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`
- Test: `management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: Write the failing test for direct authority-table rows**

```python
    async def test_load_steel_density_map_reads_material_density_table(self):
        class _FakeResult:
            def all(self):
                return [
                    ("SKH-51", 8.25),
                    ("45#", 7.85),
                ]

        class _FakeDb:
            async def execute(self, _query):
                return _FakeResult()

        density_map = await DesignUploadParseService._load_steel_density_map(_FakeDb())

        self.assertEqual(density_map["SKH-51"], 8.25)
        self.assertEqual(density_map["45#"], 7.85)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py -k material_density_table -v`

Expected: FAIL because the service still queries `Material.material_name` and `Material.density`.

- [ ] **Step 3: Write the failing test for fallback behavior**

```python
    def test_match_density_falls_back_to_default_when_authority_table_has_no_match(self):
        density = DesignUploadParseService._match_density("UNKNOWN-MARK", {"SKH-51": 8.25})
        self.assertEqual(density, 7.85)
```

- [ ] **Step 4: Run test to verify it passes or stays green**

Run: `python -m pytest management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py -k "material_density_table or falls_back_to_default" -v`

Expected: first test FAIL, fallback test PASS.

### Task 2: Add material_density ORM model

**Files:**
- Create: `management-system/ruoyi-fastapi-backend/module_admin/entity/do/material_density_do.py`
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py`
- Test: `management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: Add the new ORM model**

```python
from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String

from config.database import Base


class MaterialDensity(Base):
    __tablename__ = 'material_density'
    __table_args__ = {'comment': 'Steel density authority table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    material_mark = Column(String(100), nullable=False, unique=True)
    density = Column(Numeric(10, 4), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
```

- [ ] **Step 2: Update the parse service import**

```python
from module_admin.entity.do.material_density_do import MaterialDensity
```

- [ ] **Step 3: Switch `_load_steel_density_map` to query `material_density`**

```python
    async def _load_steel_density_map(cls, db) -> dict[str, float]:
        if db is None or not hasattr(db, "execute"):
            return {}
        try:
            result = await db.execute(
                select(MaterialDensity.material_mark, MaterialDensity.density).where(
                    MaterialDensity.density.is_not(None),
                )
            )
            rows = result.all()
        except Exception:
            return {}

        density_map: dict[str, float] = {}
        for row in rows:
            material_mark = getattr(row, "material_mark", None)
            density = getattr(row, "density", None)
            if material_mark is None and isinstance(row, (tuple, list)) and len(row) >= 2:
                material_mark, density = row[0], row[1]
            key = cls._normalize_density_key(material_mark)
            if not key:
                continue
            try:
                density_map[key] = float(density)
            except (TypeError, ValueError):
                continue
        return density_map
```

- [ ] **Step 4: Run targeted tests**

Run: `python -m pytest management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py -k "material_density_table or falls_back_to_default or uses_density_master" -v`

Expected: PASS.

### Task 3: Verify weight calculation still matches procurecrab formulas

**Files:**
- Modify: `management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`
- Test: `management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: Keep the formula regression explicit**

```python
    def test_calculate_steel_weight_kg_matches_procurecrab_round_and_ring_formulas(self):
        round_weight = DesignUploadParseService._calculate_steel_weight_kg("45#", "Φ10*100", 2, density=7.85)
        ring_weight = DesignUploadParseService._calculate_steel_weight_kg("45#", "Φ20*10*100", 1, density=7.85)

        self.assertEqual(round_weight, 0.12)
        self.assertEqual(ring_weight, 0.18)
```

- [ ] **Step 2: Add one rectangular total-weight assertion**

```python
    def test_calculate_steel_weight_kg_keeps_quantity_in_total_weight(self):
        weight = DesignUploadParseService._calculate_steel_weight_kg("45#", "100L*50W*10T", 3, density=7.85)
        self.assertEqual(weight, 1.18)
```

- [ ] **Step 3: Run targeted tests**

Run: `python -m pytest management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py -k "procurecrab_round_and_ring_formulas or quantity_in_total_weight" -v`

Expected: PASS.

### Task 4: Run final verification for touched area

**Files:**
- Test: `management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

- [ ] **Step 1: Run the full touched test module**

Run: `python -m pytest management-system/ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py -v`

Expected: PASS with 0 failures.

- [ ] **Step 2: Review diff for scope**

Run: `git -C management-system diff -- ruoyi-fastapi-backend/module_admin/entity/do/material_density_do.py ruoyi-fastapi-backend/module_admin/service/design_upload_parse_service.py ruoyi-fastapi-backend/tests/test_design_upload_parse_service.py`

Expected: only authority-table lookup changes plus regression tests.

