# External Supplier Delivery API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an open API endpoint that lets the external purchasing system push supplier delivery JSON into the existing supplier delivery flow using `supplierCode`, `externalOrderNo`, and `externalOrderDetailNo`.

**Architecture:** Keep one source of truth for deliveries by introducing a thin open-API service layer that validates headers, resolves external references to internal purchase-order details, applies idempotency by `externalDeliveryNo`, and then reuses `PurchaseSupplierDeliveryService.add_delivery_services`. Store external reference fields directly on `purchase_order`, `purchase_order_detail`, and `purchase_supplier_delivery` so lookup and tracing stay local to existing business tables.

**Tech Stack:** FastAPI, SQLAlchemy async ORM, Pydantic v2 models, unittest `IsolatedAsyncioTestCase`, PostgreSQL schema SQL, existing `ResponseUtil` and `ConfigService`.

---

## File Structure

**Create:**

- `ruoyi-fastapi-backend/module_admin/entity/vo/open_api_supplier_delivery_vo.py`
- `ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py`
- `ruoyi-fastapi-backend/module_admin/controller/open_api_supplier_delivery_controller.py`
- `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`
- `ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql`

**Modify:**

- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_detail_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_vo.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_detail_vo.py`
- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py`
- `ruoyi-fastapi-backend/module_admin/dao/partner_dao.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_order_dao.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_order_detail_dao.py`
- `ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_delivery_dao.py`
- `ruoyi-fastapi-backend/common/router.py` only if new controller is not auto-discovered in this repo’s dynamic router scan

**Responsibilities:**

- Existing DO/VO files gain external reference fields only.
- Existing DAO files gain exact lookup helpers for `partner_code`, external order number, external order detail number, and external delivery number.
- `open_api_supplier_delivery_service.py` owns schema ensure, header auth, config lookup, idempotency, external-to-internal mapping, and reuse of `PurchaseSupplierDeliveryService`.
- `open_api_supplier_delivery_controller.py` only parses request/headers and returns `ResponseUtil.success`.
- `test_open_api_supplier_delivery_service.py` covers schema, validation failures, idempotency, and success flow.
- SQL file mirrors the runtime schema helper and seeds required `sys_config` keys for environments that prefer SQL rollout before application boot.

### Task 1: Add External Reference Fields And Lookup Helpers

**Files:**
- Create: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_detail_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_detail_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/partner_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_order_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_order_detail_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_delivery_dao.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py`
- Create: `ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql`
- Test: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`

- [ ] **Step 1: Write the failing schema-and-lookup test**

```python
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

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

loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

from module_admin.service.open_api_supplier_delivery_service import OpenApiSupplierDeliveryService


class OpenApiSupplierDeliveryServiceSchemaTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_ensure_external_delivery_schema_adds_expected_columns(self):
        db = AsyncMock()

        await OpenApiSupplierDeliveryService.ensure_external_delivery_schema(db)

        executed_sql = "\n".join(str(call.args[0]) for call in db.execute.await_args_list)
        self.assertIn("purchase_order", executed_sql)
        self.assertIn("external_order_no", executed_sql)
        self.assertIn("purchase_order_detail", executed_sql)
        self.assertIn("external_order_detail_no", executed_sql)
        self.assertIn("purchase_supplier_delivery", executed_sql)
        self.assertIn("external_delivery_no", executed_sql)
        self.assertIn("source_system_code", executed_sql)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryServiceSchemaTestCase.test_ensure_external_delivery_schema_adds_expected_columns -v`

Expected: FAIL with `ModuleNotFoundError` for `module_admin.service.open_api_supplier_delivery_service` or missing `ensure_external_delivery_schema`.

- [ ] **Step 3: Write the minimal schema fields, VO fields, DAO lookups, and schema helper**

```python
# ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_do.py
external_order_no = Column(String(100), nullable=True, comment='external purchase order no')
source_system_code = Column(String(50), nullable=True, comment='source system code')

# ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_detail_do.py
external_order_detail_no = Column(String(100), nullable=True, comment='external purchase order detail no')

# ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py
external_delivery_no = Column(String(100), nullable=True, comment='external delivery no')
source_system_code = Column(String(50), nullable=True, comment='source system code')
push_payload = Column(Text, nullable=True, comment='raw push payload')
```

```python
# ruoyi-fastapi-backend/module_admin/dao/partner_dao.py
@classmethod
async def get_partner_by_code(cls, db: AsyncSession, partner_code: str) -> Partner | None:
    result = await db.execute(
        select(Partner).where(
            Partner.partner_code == partner_code,
            Partner.is_deleted == 0,
        )
    )
    return result.scalars().first()
```

```python
# ruoyi-fastapi-backend/module_admin/dao/purchase_order_detail_dao.py
@classmethod
async def get_purchase_order_detail_by_external_keys(
    cls,
    db: AsyncSession,
    *,
    source_system_code: str,
    external_order_no: str,
    external_order_detail_no: str,
) -> PurchaseOrderDetail | None:
    result = await db.execute(
        select(PurchaseOrderDetail)
        .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
        .where(
            PurchaseOrder.source_system_code == source_system_code,
            PurchaseOrder.external_order_no == external_order_no,
            PurchaseOrderDetail.external_order_detail_no == external_order_detail_no,
        )
    )
    return result.scalars().first()
```

```python
# ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_delivery_dao.py
@classmethod
async def get_by_external_delivery_no(
    cls,
    db: AsyncSession,
    *,
    source_system_code: str,
    external_delivery_no: str,
) -> PurchaseSupplierDelivery | None:
    result = await db.execute(
        select(PurchaseSupplierDelivery).where(
            PurchaseSupplierDelivery.source_system_code == source_system_code,
            PurchaseSupplierDelivery.external_delivery_no == external_delivery_no,
            PurchaseSupplierDelivery.is_deleted == 0,
        )
    )
    return result.scalars().first()
```

```python
# ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py
from sqlalchemy import text


class OpenApiSupplierDeliveryService:
    @classmethod
    async def ensure_external_delivery_schema(cls, db: AsyncSession) -> None:
        await db.execute(text("ALTER TABLE purchase_order ADD COLUMN IF NOT EXISTS external_order_no VARCHAR(100)"))
        await db.execute(text("ALTER TABLE purchase_order ADD COLUMN IF NOT EXISTS source_system_code VARCHAR(50)"))
        await db.execute(
            text("ALTER TABLE purchase_order_detail ADD COLUMN IF NOT EXISTS external_order_detail_no VARCHAR(100)")
        )
        await db.execute(
            text("ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS external_delivery_no VARCHAR(100)")
        )
        await db.execute(
            text("ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS source_system_code VARCHAR(50)")
        )
        await db.execute(text("ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS push_payload TEXT"))
        await db.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_order_external_ref "
                "ON purchase_order (source_system_code, external_order_no)"
            )
        )
        await db.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_order_detail_external_ref "
                "ON purchase_order_detail (order_id, external_order_detail_no)"
            )
        )
        await db.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_supplier_delivery_external_ref "
                "ON purchase_supplier_delivery (source_system_code, external_delivery_no)"
            )
        )
```

```sql
-- ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql
ALTER TABLE purchase_order ADD COLUMN IF NOT EXISTS external_order_no VARCHAR(100);
ALTER TABLE purchase_order ADD COLUMN IF NOT EXISTS source_system_code VARCHAR(50);
ALTER TABLE purchase_order_detail ADD COLUMN IF NOT EXISTS external_order_detail_no VARCHAR(100);
ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS external_delivery_no VARCHAR(100);
ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS source_system_code VARCHAR(50);
ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS push_payload TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_order_external_ref
ON purchase_order (source_system_code, external_order_no);

CREATE UNIQUE INDEX IF NOT EXISTS uq_purchase_order_detail_external_ref
ON purchase_order_detail (order_id, external_order_detail_no);

CREATE UNIQUE INDEX IF NOT EXISTS uq_supplier_delivery_external_ref
ON purchase_supplier_delivery (source_system_code, external_delivery_no);
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryServiceSchemaTestCase.test_ensure_external_delivery_schema_adds_expected_columns -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_do.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_order_detail_do.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_vo.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_order_detail_vo.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py ruoyi-fastapi-backend/module_admin/dao/partner_dao.py ruoyi-fastapi-backend/module_admin/dao/purchase_order_dao.py ruoyi-fastapi-backend/module_admin/dao/purchase_order_detail_dao.py ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_delivery_dao.py ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py
git commit -m "feat: add external delivery schema and lookup helpers"
```

### Task 2: Add Open-API Payload Models And Validation Failures

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/open_api_supplier_delivery_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`

- [ ] **Step 1: Write failing validation tests for missing external detail and supplier mismatch**

```python
from unittest.mock import patch

from module_admin.entity.vo.open_api_supplier_delivery_vo import (
    OpenApiSupplierDeliveryPushDetailModel,
    OpenApiSupplierDeliveryPushModel,
)


class OpenApiSupplierDeliveryServiceValidationTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_push_delivery_fails_when_external_detail_is_missing(self):
        payload = OpenApiSupplierDeliveryPushModel(
            supplierCode="SUP-0001",
            externalDeliveryNo="OUT-DEL-1",
            details=[
                OpenApiSupplierDeliveryPushDetailModel(
                    externalOrderNo="PO-EXT-1",
                    externalOrderDetailNo="10",
                    deliveryQty=3,
                )
            ],
        )

        with (
            patch("module_admin.service.open_api_supplier_delivery_service.ConfigService.query_config_list_from_cache_services", AsyncMock(side_effect=["purchase_hub", "token-1", "app-key", "app-secret"])),
            patch("module_admin.service.open_api_supplier_delivery_service.PartnerDao.get_partner_by_code", AsyncMock(return_value=types.SimpleNamespace(id=9, partner_code="SUP-0001", partner_name="供应商A"))),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_by_external_delivery_no", AsyncMock(return_value=None)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_external_keys", AsyncMock(return_value=None)),
            self.assertRaisesRegex(ValueError, "externalOrderDetailNo"),
        ):
            await OpenApiSupplierDeliveryService.push_supplier_delivery_services(
                request=types.SimpleNamespace(headers={"Authorization": "Bearer token-1", "X-App-Key": "app-key", "X-Timestamp": "1", "X-Nonce": "n1", "X-Signature": "sig"}, app=types.SimpleNamespace(state=types.SimpleNamespace(redis=AsyncMock()))),
                db=object(),
                payload=payload,
            )

    async def test_push_delivery_fails_when_supplier_code_mismatches_partner(self):
        payload = OpenApiSupplierDeliveryPushModel(
            supplierCode="SUP-0001",
            externalDeliveryNo="OUT-DEL-2",
            details=[
                OpenApiSupplierDeliveryPushDetailModel(
                    externalOrderNo="PO-EXT-2",
                    externalOrderDetailNo="20",
                    deliveryQty=5,
                )
            ],
        )
        order_detail = types.SimpleNamespace(id=21, order_id=31)
        purchase_order = {"id": 31, "partner_id": 77, "partner_name": "供应商B", "order_no": "PO202605060001", "status": 1, "supplier_confirm_status": 1}

        with (
            patch("module_admin.service.open_api_supplier_delivery_service.ConfigService.query_config_list_from_cache_services", AsyncMock(side_effect=["purchase_hub", "token-1", "app-key", "app-secret"])),
            patch("module_admin.service.open_api_supplier_delivery_service.PartnerDao.get_partner_by_code", AsyncMock(return_value=types.SimpleNamespace(id=9, partner_code="SUP-0001", partner_name="供应商A"))),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_by_external_delivery_no", AsyncMock(return_value=None)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_external_keys", AsyncMock(return_value=order_detail)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseOrderDao.get_purchase_order_by_id", AsyncMock(return_value=purchase_order)),
            self.assertRaisesRegex(ValueError, "supplierCode"),
        ):
            await OpenApiSupplierDeliveryService.push_supplier_delivery_services(
                request=types.SimpleNamespace(headers={"Authorization": "Bearer token-1", "X-App-Key": "app-key", "X-Timestamp": "1", "X-Nonce": "n2", "X-Signature": "sig"}, app=types.SimpleNamespace(state=types.SimpleNamespace(redis=AsyncMock()))),
                db=object(),
                payload=payload,
            )
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryServiceValidationTestCase -v`

Expected: FAIL because `OpenApiSupplierDeliveryPushModel` and `push_supplier_delivery_services` do not exist yet.

- [ ] **Step 3: Add request models and validation flow**

```python
# ruoyi-fastapi-backend/module_admin/entity/vo/open_api_supplier_delivery_vo.py
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class OpenApiSupplierDeliveryPushDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    external_order_no: str = Field(description="External purchase order no")
    external_order_detail_no: str = Field(description="External purchase order detail no")
    delivery_qty: float = Field(description="Delivery quantity")
    material_no: str | None = Field(default=None, description="Material no")
    material_name: str | None = Field(default=None, description="Material name")
    remark: str | None = Field(default=None, description="Detail remark")


class OpenApiSupplierDeliveryPushModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_code: str = Field(description="Supplier code")
    external_delivery_no: str = Field(description="External delivery no")
    delivery_time: datetime | None = Field(default=None, description="Delivery time")
    expected_arrival_time: datetime | None = Field(default=None, description="Expected arrival time")
    logistics_no: str | None = Field(default=None, description="Logistics no")
    remark: str | None = Field(default=None, description="Remark")
    details: list[OpenApiSupplierDeliveryPushDetailModel] = Field(default_factory=list, description="Details")
```

```python
# ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py
import hashlib
import hmac
import json
from datetime import datetime

from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_supplier_delivery_dao import PurchaseSupplierDeliveryDao
from module_admin.entity.vo.open_api_supplier_delivery_vo import OpenApiSupplierDeliveryPushModel
from module_admin.service.config_service import ConfigService


class OpenApiSupplierDeliveryService:
    CONFIG_SOURCE_SYSTEM = "openapi.supplier_delivery.source_system_code"
    CONFIG_TOKEN = "openapi.supplier_delivery.token"
    CONFIG_APP_KEY = "openapi.supplier_delivery.app_key"
    CONFIG_APP_SECRET = "openapi.supplier_delivery.app_secret"

    @classmethod
    async def _get_open_api_settings(cls, request) -> dict[str, str]:
        redis = request.app.state.redis
        source_system_code = await ConfigService.query_config_list_from_cache_services(redis, cls.CONFIG_SOURCE_SYSTEM)
        token = await ConfigService.query_config_list_from_cache_services(redis, cls.CONFIG_TOKEN)
        app_key = await ConfigService.query_config_list_from_cache_services(redis, cls.CONFIG_APP_KEY)
        app_secret = await ConfigService.query_config_list_from_cache_services(redis, cls.CONFIG_APP_SECRET)
        return {
            "source_system_code": str(source_system_code or "").strip(),
            "token": str(token or "").strip(),
            "app_key": str(app_key or "").strip(),
            "app_secret": str(app_secret or "").strip(),
        }

    @classmethod
    def _build_signature(cls, *, app_key: str, timestamp: str, nonce: str, body: str, app_secret: str) -> str:
        message = f"{app_key}|{timestamp}|{nonce}|{body}"
        return hmac.new(app_secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()

    @classmethod
    async def _validate_request(cls, request, payload: OpenApiSupplierDeliveryPushModel) -> dict[str, str]:
        settings = await cls._get_open_api_settings(request)
        auth_header = str(request.headers.get("Authorization") or "").strip()
        app_key = str(request.headers.get("X-App-Key") or "").strip()
        timestamp = str(request.headers.get("X-Timestamp") or "").strip()
        nonce = str(request.headers.get("X-Nonce") or "").strip()
        signature = str(request.headers.get("X-Signature") or "").strip()
        if auth_header != f"Bearer {settings['token']}":
            raise ValueError("token invalid")
        if app_key != settings["app_key"]:
            raise ValueError("appKey invalid")
        body = json.dumps(payload.model_dump(by_alias=True, exclude_none=True), ensure_ascii=False, sort_keys=True)
        if signature != cls._build_signature(app_key=app_key, timestamp=timestamp, nonce=nonce, body=body, app_secret=settings["app_secret"]):
            raise ValueError("signature invalid")
        return settings
```

```python
    @classmethod
    async def _resolve_partner_and_details(cls, db: AsyncSession, settings: dict[str, str], payload: OpenApiSupplierDeliveryPushModel):
        partner = await PartnerDao.get_partner_by_code(db, payload.supplier_code)
        if not partner:
            raise ValueError(f"supplierCode not found: {payload.supplier_code}")
        resolved_rows = []
        seen_keys: set[tuple[str, str]] = set()
        for detail in payload.details:
            composite_key = (detail.external_order_no, detail.external_order_detail_no)
            if composite_key in seen_keys:
                raise ValueError(f"duplicate external detail: {detail.external_order_no}/{detail.external_order_detail_no}")
            seen_keys.add(composite_key)
            order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_external_keys(
                db,
                source_system_code=settings["source_system_code"],
                external_order_no=detail.external_order_no,
                external_order_detail_no=detail.external_order_detail_no,
            )
            if not order_detail:
                raise ValueError(
                    f"externalOrderDetailNo not found: {detail.external_order_no}/{detail.external_order_detail_no}"
                )
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, int(order_detail.order_id))
            if int(purchase_order.get("partner_id") or 0) != int(partner.id):
                raise ValueError(
                    f"supplierCode does not match order partner: {detail.external_order_no}/{detail.external_order_detail_no}"
                )
            resolved_rows.append((detail, order_detail, purchase_order, partner))
        return resolved_rows
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryServiceValidationTestCase -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/vo/open_api_supplier_delivery_vo.py ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py
git commit -m "feat: add external delivery request validation"
```

### Task 3: Add Idempotency And Internal Delivery Creation

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py`
- Modify: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`

- [ ] **Step 1: Write failing idempotency and success-path tests**

```python
from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryModel


class OpenApiSupplierDeliveryServiceFlowTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_push_delivery_returns_existing_delivery_when_external_delivery_no_already_exists(self):
        payload = OpenApiSupplierDeliveryPushModel(
            supplierCode="SUP-0001",
            externalDeliveryNo="OUT-DEL-EXISTS",
            details=[OpenApiSupplierDeliveryPushDetailModel(externalOrderNo="PO-EXT-1", externalOrderDetailNo="10", deliveryQty=1)],
        )
        existing = types.SimpleNamespace(id=13, delivery_no="PSD202605060001", external_delivery_no="OUT-DEL-EXISTS")

        with (
            patch("module_admin.service.open_api_supplier_delivery_service.ConfigService.query_config_list_from_cache_services", AsyncMock(side_effect=["purchase_hub", "token-1", "app-key", "app-secret"])),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_by_external_delivery_no", AsyncMock(return_value=existing)),
        ):
            result = await OpenApiSupplierDeliveryService.push_supplier_delivery_services(
                request=types.SimpleNamespace(headers={"Authorization": "Bearer token-1", "X-App-Key": "app-key", "X-Timestamp": "1", "X-Nonce": "n3", "X-Signature": OpenApiSupplierDeliveryService._build_signature(app_key="app-key", timestamp="1", nonce="n3", body=json.dumps(payload.model_dump(by_alias=True, exclude_none=True), ensure_ascii=False, sort_keys=True), app_secret="app-secret")}, app=types.SimpleNamespace(state=types.SimpleNamespace(redis=AsyncMock()))),
                db=object(),
                payload=payload,
            )

        self.assertEqual(result["deliveryId"], 13)
        self.assertFalse(result["created"])

    async def test_push_delivery_creates_internal_delivery_from_external_payload(self):
        payload = OpenApiSupplierDeliveryPushModel(
            supplierCode="SUP-0001",
            externalDeliveryNo="OUT-DEL-NEW",
            logisticsNo="SF123",
            details=[OpenApiSupplierDeliveryPushDetailModel(externalOrderNo="PO-EXT-9", externalOrderDetailNo="10", deliveryQty=6)],
        )
        partner = types.SimpleNamespace(id=9, partner_code="SUP-0001", partner_name="供应商A")
        order_detail = types.SimpleNamespace(id=21, order_id=31)
        purchase_order = {"id": 31, "order_no": "PO202605060001", "partner_id": 9, "partner_name": "供应商A", "status": 1, "supplier_confirm_status": 1}
        created_delivery = types.SimpleNamespace(id=18, delivery_no="PSD202605060018", external_delivery_no="OUT-DEL-NEW")

        with (
            patch("module_admin.service.open_api_supplier_delivery_service.ConfigService.query_config_list_from_cache_services", AsyncMock(side_effect=["purchase_hub", "token-1", "app-key", "app-secret"])),
            patch("module_admin.service.open_api_supplier_delivery_service.PartnerDao.get_partner_by_code", AsyncMock(return_value=partner)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_by_external_delivery_no", AsyncMock(return_value=None)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_external_keys", AsyncMock(return_value=order_detail)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseOrderDao.get_purchase_order_by_id", AsyncMock(return_value=purchase_order)),
            patch("module_admin.service.open_api_supplier_delivery_service.PurchaseSupplierDeliveryService.add_delivery_services", AsyncMock(return_value=created_delivery)) as add_delivery,
        ):
            result = await OpenApiSupplierDeliveryService.push_supplier_delivery_services(
                request=types.SimpleNamespace(headers={"Authorization": "Bearer token-1", "X-App-Key": "app-key", "X-Timestamp": "1", "X-Nonce": "n4", "X-Signature": OpenApiSupplierDeliveryService._build_signature(app_key="app-key", timestamp="1", nonce="n4", body=json.dumps(payload.model_dump(by_alias=True, exclude_none=True), ensure_ascii=False, sort_keys=True), app_secret="app-secret")}, app=types.SimpleNamespace(state=types.SimpleNamespace(redis=AsyncMock()))),
                db=object(),
                payload=payload,
            )

        submitted_delivery = add_delivery.await_args.kwargs["delivery"]
        self.assertIsInstance(submitted_delivery, PurchaseSupplierDeliveryModel)
        self.assertEqual(submitted_delivery.external_delivery_no, "OUT-DEL-NEW")
        self.assertEqual(submitted_delivery.source_system_code, "purchase_hub")
        self.assertEqual(result["deliveryNo"], "PSD202605060018")
        self.assertTrue(result["created"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryServiceFlowTestCase -v`

Expected: FAIL because `push_supplier_delivery_services` does not yet return idempotent or success results.

- [ ] **Step 3: Implement the idempotent push flow**

```python
# ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py
external_delivery_no: str | None = Field(default=None, description='External delivery no')
source_system_code: str | None = Field(default=None, description='Source system code')
push_payload: str | None = Field(default=None, description='Raw push payload')
```

```python
# ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryModel,
)
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

    @classmethod
    async def push_supplier_delivery_services(cls, request, db: AsyncSession, payload: OpenApiSupplierDeliveryPushModel) -> dict[str, object]:
        await cls.ensure_external_delivery_schema(db)
        settings = await cls._validate_request(request, payload)
        existing = await PurchaseSupplierDeliveryDao.get_by_external_delivery_no(
            db,
            source_system_code=settings["source_system_code"],
            external_delivery_no=payload.external_delivery_no,
        )
        if existing:
            return {
                "deliveryId": int(existing.id),
                "deliveryNo": existing.delivery_no,
                "externalDeliveryNo": payload.external_delivery_no,
                "created": False,
            }

        resolved_rows = await cls._resolve_partner_and_details(db, settings, payload)
        detail_list: list[PurchaseSupplierDeliveryDetailModel] = []
        for external_detail, order_detail, _purchase_order, _partner in resolved_rows:
            detail_list.append(
                PurchaseSupplierDeliveryDetailModel(
                    purchaseOrderDetailId=int(order_detail.id),
                    deliveryQty=external_detail.delivery_qty,
                    remark=external_detail.remark,
                )
            )

        partner = resolved_rows[0][3]
        delivery = PurchaseSupplierDeliveryModel(
            partnerId=int(partner.id),
            partnerName=partner.partner_name,
            externalDeliveryNo=payload.external_delivery_no,
            sourceSystemCode=settings["source_system_code"],
            logisticsNo=payload.logistics_no,
            deliveryTime=payload.delivery_time or datetime.now(),
            expectedArrivalTime=payload.expected_arrival_time,
            remark=payload.remark,
            pushPayload=json.dumps(payload.model_dump(by_alias=True, exclude_none=True), ensure_ascii=False, sort_keys=True),
            detailList=detail_list,
        )
        created_delivery = await PurchaseSupplierDeliveryService.add_delivery_services(
            db=db,
            delivery=delivery,
            partner_id=int(partner.id),
            user_id=None,
        )
        return {
            "deliveryId": int(created_delivery.id),
            "deliveryNo": created_delivery.delivery_no,
            "externalDeliveryNo": payload.external_delivery_no,
            "created": True,
        }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryServiceFlowTestCase -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/service/open_api_supplier_delivery_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py
git commit -m "feat: add idempotent external delivery push flow"
```

### Task 4: Add Controller, Config Keys, And Final Verification

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/controller/open_api_supplier_delivery_controller.py`
- Modify: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql`
- Test: `ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py`

- [ ] **Step 1: Write a failing controller test**

```python
import json

from module_admin.controller.open_api_supplier_delivery_controller import push_external_supplier_delivery


class OpenApiSupplierDeliveryControllerTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_push_external_supplier_delivery_returns_success_response(self):
        payload = OpenApiSupplierDeliveryPushModel(
            supplierCode="SUP-0001",
            externalDeliveryNo="OUT-DEL-CONTROLLER",
            details=[OpenApiSupplierDeliveryPushDetailModel(externalOrderNo="PO-EXT-1", externalOrderDetailNo="10", deliveryQty=2)],
        )
        request = types.SimpleNamespace(app=types.SimpleNamespace(state=types.SimpleNamespace(redis=AsyncMock())), headers={})

        with patch(
            "module_admin.controller.open_api_supplier_delivery_controller.OpenApiSupplierDeliveryService.push_supplier_delivery_services",
            AsyncMock(
                return_value={
                    "deliveryId": 99,
                    "deliveryNo": "PSD202605060099",
                    "externalDeliveryNo": "OUT-DEL-CONTROLLER",
                    "created": True,
                }
            ),
        ):
            response = await push_external_supplier_delivery(request=request, payload=payload, query_db=object())

        body = json.loads(response.body.decode("utf-8"))
        self.assertEqual(body["code"], 200)
        self.assertEqual(body["data"]["externalDeliveryNo"], "OUT-DEL-CONTROLLER")
        self.assertTrue(body["data"]["created"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service.OpenApiSupplierDeliveryControllerTestCase -v`

Expected: FAIL with `ModuleNotFoundError` for `module_admin.controller.open_api_supplier_delivery_controller` or missing `push_external_supplier_delivery`.

- [ ] **Step 3: Add controller endpoint and config seed SQL**

```python
# ruoyi-fastapi-backend/module_admin/controller/open_api_supplier_delivery_controller.py
from typing import Annotated

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from module_admin.entity.vo.open_api_supplier_delivery_vo import OpenApiSupplierDeliveryPushModel
from module_admin.service.open_api_supplier_delivery_service import OpenApiSupplierDeliveryService
from utils.response_util import ResponseUtil


open_api_supplier_delivery_controller = APIRouterPro(
    prefix="/open-api/purchase",
    order_num=31,
    tags=["Open API - Supplier Delivery"],
)


@open_api_supplier_delivery_controller.post("/supplier-deliveries", summary="Push external supplier delivery")
async def push_external_supplier_delivery(
    request: Request,
    payload: OpenApiSupplierDeliveryPushModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
):
    result = await OpenApiSupplierDeliveryService.push_supplier_delivery_services(request=request, db=query_db, payload=payload)
    message = "发货单创建成功" if result.get("created") else "发货单已存在，已按幂等规则返回成功"
    return ResponseUtil.success(msg=message, data=result)
```

```sql
-- ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql
INSERT INTO sys_config (config_name, config_key, config_value, config_type, create_by, create_time, remark)
VALUES
('外部采购发货接口来源系统', 'openapi.supplier_delivery.source_system_code', 'purchase_hub', 'N', 'admin', now(), '外部采购发货接口配置'),
('外部采购发货接口访问令牌', 'openapi.supplier_delivery.token', 'replace-me-token', 'N', 'admin', now(), '外部采购发货接口配置'),
('外部采购发货接口 AppKey', 'openapi.supplier_delivery.app_key', 'replace-me-app-key', 'N', 'admin', now(), '外部采购发货接口配置'),
('外部采购发货接口 AppSecret', 'openapi.supplier_delivery.app_secret', 'replace-me-app-secret', 'N', 'admin', now(), '外部采购发货接口配置')
ON CONFLICT DO NOTHING;
```

- [ ] **Step 4: Run focused tests and one full regression sweep**

Run: `python -m unittest tests.test_open_api_supplier_delivery_service -v`
Expected: PASS

Run: `python -m unittest tests.test_purchase_supplier_delivery_service tests.test_purchase_arrival_confirm_service -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/controller/open_api_supplier_delivery_controller.py ruoyi-fastapi-backend/sql/2026-05-06_external_supplier_delivery_open_api.sql ruoyi-fastapi-backend/tests/test_open_api_supplier_delivery_service.py
git commit -m "feat: expose external supplier delivery push api"
```

## Self-Review

**Spec coverage check:**

- External JSON push endpoint: covered by Task 4 controller and Task 3 service flow.
- `supplierCode` via supplier master alignment: covered by Task 2 partner-code lookup and validation.
- `externalOrderNo + externalOrderDetailNo` mapping: covered by Task 1 DAO method and Task 2 validation flow.
- `externalDeliveryNo` idempotency: covered by Task 3.
- Whole-order failure on any bad detail: covered by Task 2 validation tests.
- Reuse of existing supplier delivery flow: covered by Task 3 call into `PurchaseSupplierDeliveryService.add_delivery_services`.
- DB field additions for external references: covered by Task 1 and SQL file.
- Config-driven token/appKey/appSecret/source-system: covered by Task 4 SQL config seed and Task 2 settings loader.

**Placeholder scan:**

- No `TODO`, `TBD`, or “appropriate handling” placeholders remain.
- Every task includes exact files, test names, commands, and commit commands.

**Type consistency check:**

- External payload model names are `OpenApiSupplierDeliveryPushModel` and `OpenApiSupplierDeliveryPushDetailModel` throughout.
- Main service entry is consistently `push_supplier_delivery_services`.
- Internal model conversion uses existing camel-alias Pydantic fields such as `partnerId`, `externalDeliveryNo`, and `detailList`.

## Handoff Notes

- If dynamic router discovery already auto-imports new controller modules from `module_admin/controller`, do not modify `common/router.py`.
- If it does not, add the minimal router registration in the same commit as Task 4 and keep the controller test unchanged.
- Keep bearer token, app key, app secret, and source-system code in `sys_config`; do not hardcode credentials in Python.
