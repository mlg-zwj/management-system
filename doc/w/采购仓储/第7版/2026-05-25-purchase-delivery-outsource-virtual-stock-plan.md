# Purchase Delivery Outsource Virtual Stock Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a phased purchasing execution flow where one purchase order detail can split into multiple delivery plans, suppliers ship by plan, outsource processors confirm receipt, company users review the receipt, and the system records virtual inbound and outbound cost flows with separate prices.

**Architecture:** Add `purchase_delivery_plan` as the execution split layer under `purchase_order_detail`, then attach supplier shipment, outsource receipt, company confirmation, and virtual stock flow records to that plan. Keep existing purchase order, supplier delivery, direct delivery, inbound, and outsource order modules intact while gradually routing new behavior through the delivery plan service.

**Tech Stack:** FastAPI, SQLAlchemy async, Pydantic models, PostgreSQL SQL migrations, Vue 3, Element Plus, existing Ruoyi-FastAPI service/DAO/controller patterns, Python `unittest`, frontend Node source tests.

---

## Source Spec

Business design document:

`doc/w/采购仓储/第7版/2026-05-25-purchase-delivery-outsource-virtual-stock-design.md`

## Scope

This plan intentionally implements the feature in seven independently testable stages:

1. Database baseline and model definitions.
2. Delivery plan service and split rules.
3. Purchase order execution integration.
4. Supplier portal shipment by delivery plan.
5. Outsource processor receipt and company confirmation.
6. Virtual inbound/outbound stock cost flow.
7. Frontend pages and final integration checks.

The first production-ready version records virtual inbound/outbound as a dedicated cost and traceability flow in `purchase_virtual_stock_flow`. It does not make direct-to-outsource virtual inbound visible as ordinary warehouse allocatable stock.

## File Map

### Backend SQL

- Create: `ruoyi-fastapi-backend/sql/2026-05-25_purchase_delivery_outsource_virtual_stock.sql`
  Defines `purchase_delivery_plan`, `outsource_delivery_receipt`, `outsource_delivery_company_confirm`, `purchase_virtual_stock_flow`, indexes, and comments.

### Backend DO Models

- Create: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_delivery_plan_do.py`
  SQLAlchemy models for delivery plan, outsource receipt, company confirmation, and virtual stock flow.

### Backend VO Models

- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_delivery_plan_vo.py`
  Pydantic request/response/query models for plan list, split, supplier shipment, outsource receipt, company confirmation, and virtual flow view.

### Backend DAO

- Create: `ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py`
  Persistence operations for delivery plans and related records.

### Backend Services

- Create: `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`
  Owns split quantity validation, plan status transitions, supplier shipping, processor receipt, company confirmation, and virtual flow creation.

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`
  Include delivery plan summary in order execution details.

- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
  Add supplier-facing delivery plan availability and shipment creation by plan.

### Backend Controllers

- Create: `ruoyi-fastapi-backend/module_admin/controller/purchase_delivery_plan_controller.py`
  Company-side delivery plan endpoints under `/purchase/delivery-plan`.

- Modify: `ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py`
  Add supplier endpoints for delivery plans and plan-based shipment.

### Frontend APIs

- Create: `ruoyi-fastapi-frontend/src/api/purchase/deliveryPlan.js`
  Company-side API wrapper.

- Modify: `ruoyi-fastapi-frontend/src/api/supplier/delivery.js`
  Supplier-side API wrapper additions.

### Frontend Views

- Modify: `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
  Add delivery plan drawer/action from purchase order detail.

- Create: `ruoyi-fastapi-frontend/src/views/purchase/deliveryPlan/index.vue`
  Delivery plan execution page for company users.

- Modify: `ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue`
  Let suppliers choose delivery plans rather than only raw order details.

### Tests

- Create: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_sql.py`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_virtual_flow_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_order_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`
- Create: `ruoyi-fastapi-frontend/tests/purchase-delivery-plan-page.test.mjs`
- Create: `ruoyi-fastapi-frontend/tests/supplier-delivery-plan-page.test.mjs`

## Status Vocabulary

Use these exact constants in backend service and frontend display mapping:

```python
PENDING_SHIP = 'pending_ship'
SUPPLIER_SHIPPED = 'supplier_shipped'
COMPANY_RECEIVED = 'company_received'
PROCESSOR_RECEIVED = 'processor_received'
COMPANY_PENDING_CONFIRM = 'company_pending_confirm'
COMPANY_CONFIRMED = 'company_confirmed'
VIRTUAL_INBOUND_CREATED = 'virtual_inbound_created'
VIRTUAL_OUTBOUND_CREATED = 'virtual_outbound_created'
CLOSED = 'closed'
CANCELLED = 'cancelled'
```

Use these receive modes:

```python
COMPANY_WAREHOUSE = 'company_warehouse'
DIRECT_TO_OUTSOURCE = 'direct_to_outsource'
```

Use these virtual flow types:

```python
VIRTUAL_PURCHASE_INBOUND = 'virtual_purchase_inbound'
VIRTUAL_OUTSOURCE_OUTBOUND = 'virtual_outsource_outbound'
```

---

### Task 1: SQL Baseline

**Files:**
- Create: `ruoyi-fastapi-backend/sql/2026-05-25_purchase_delivery_outsource_virtual_stock.sql`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_sql.py`

- [ ] **Step 1: Write the failing SQL baseline test**

Create `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_sql.py`:

```python
import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class PurchaseDeliveryPlanSqlTestCase(unittest.TestCase):
    def test_sql_contains_delivery_plan_and_virtual_flow_tables(self):
        sql_path = BACKEND_ROOT / 'sql' / '2026-05-25_purchase_delivery_outsource_virtual_stock.sql'
        content = sql_path.read_text(encoding='utf-8')

        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_delivery_plan', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS outsource_delivery_receipt', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS outsource_delivery_company_confirm', content)
        self.assertIn('CREATE TABLE IF NOT EXISTS purchase_virtual_stock_flow', content)
        self.assertIn('receive_mode', content)
        self.assertIn('address_snapshot', content)
        self.assertIn('purchase_in_price', content)
        self.assertIn('outsource_out_price', content)
        self.assertIn('virtual_purchase_inbound', content)
        self.assertIn('virtual_outsource_outbound', content)


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_sql -v
```

Expected: FAIL because the SQL file does not exist.

- [ ] **Step 3: Add SQL migration**

Create `ruoyi-fastapi-backend/sql/2026-05-25_purchase_delivery_outsource_virtual_stock.sql`:

```sql
BEGIN;

CREATE TABLE IF NOT EXISTS purchase_delivery_plan (
    id BIGSERIAL PRIMARY KEY,
    plan_no VARCHAR(50) NOT NULL UNIQUE,
    purchase_order_id BIGINT NOT NULL,
    purchase_order_no VARCHAR(50),
    purchase_order_detail_id BIGINT NOT NULL,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit VARCHAR(20),
    mold_id BIGINT,
    mold_no VARCHAR(50),
    part_id BIGINT,
    part_no VARCHAR(50),
    part_name VARCHAR(200),
    planned_quantity NUMERIC(10, 3) DEFAULT 0,
    shipped_quantity NUMERIC(10, 3) DEFAULT 0,
    received_quantity NUMERIC(10, 3) DEFAULT 0,
    confirmed_quantity NUMERIC(10, 3) DEFAULT 0,
    receive_mode VARCHAR(30) NOT NULL DEFAULT 'company_warehouse',
    receive_site_id BIGINT,
    receive_site_name VARCHAR(200),
    receive_site_type VARCHAR(30),
    receiver_partner_id BIGINT,
    receiver_partner_name VARCHAR(200),
    address_snapshot VARCHAR(500),
    contact_snapshot VARCHAR(100),
    phone_snapshot VARCHAR(50),
    status VARCHAR(40) NOT NULL DEFAULT 'pending_ship',
    source_plan_id BIGINT,
    remark TEXT,
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_purchase_delivery_plan_order_detail
    ON purchase_delivery_plan (purchase_order_detail_id, is_deleted);

CREATE INDEX IF NOT EXISTS idx_purchase_delivery_plan_supplier
    ON purchase_delivery_plan (supplier_id, status, is_deleted);

CREATE INDEX IF NOT EXISTS idx_purchase_delivery_plan_receiver
    ON purchase_delivery_plan (receiver_partner_id, receive_mode, status, is_deleted);

COMMENT ON TABLE purchase_delivery_plan IS '采购送货计划/履约批次';
COMMENT ON COLUMN purchase_delivery_plan.receive_mode IS '收货方式：company_warehouse/direct_to_outsource';
COMMENT ON COLUMN purchase_delivery_plan.address_snapshot IS '送货地址快照';
COMMENT ON COLUMN purchase_delivery_plan.status IS 'pending_ship/supplier_shipped/company_received/processor_received/company_pending_confirm/company_confirmed/virtual_inbound_created/virtual_outbound_created/closed/cancelled';

CREATE TABLE IF NOT EXISTS outsource_delivery_receipt (
    id BIGSERIAL PRIMARY KEY,
    receipt_no VARCHAR(50) NOT NULL UNIQUE,
    delivery_plan_id BIGINT NOT NULL,
    purchase_order_id BIGINT NOT NULL,
    purchase_order_detail_id BIGINT NOT NULL,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    processor_id BIGINT NOT NULL,
    processor_name VARCHAR(200),
    received_quantity NUMERIC(10, 3) DEFAULT 0,
    qualified_quantity NUMERIC(10, 3) DEFAULT 0,
    exception_quantity NUMERIC(10, 3) DEFAULT 0,
    receipt_status VARCHAR(40) DEFAULT 'processor_received',
    receipt_voucher VARCHAR(500),
    exception_remark VARCHAR(500),
    received_by BIGINT,
    received_by_name VARCHAR(100),
    received_time TIMESTAMP,
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_outsource_delivery_receipt_plan
    ON outsource_delivery_receipt (delivery_plan_id, is_deleted);

COMMENT ON TABLE outsource_delivery_receipt IS '委外商直送收货确认';

CREATE TABLE IF NOT EXISTS outsource_delivery_company_confirm (
    id BIGSERIAL PRIMARY KEY,
    confirm_no VARCHAR(50) NOT NULL UNIQUE,
    delivery_plan_id BIGINT NOT NULL,
    receipt_id BIGINT NOT NULL,
    confirmed_quantity NUMERIC(10, 3) DEFAULT 0,
    qualified_quantity NUMERIC(10, 3) DEFAULT 0,
    purchase_in_price NUMERIC(14, 4) DEFAULT 0,
    purchase_in_amount NUMERIC(14, 2) DEFAULT 0,
    outsource_out_price NUMERIC(14, 4) DEFAULT 0,
    outsource_out_amount NUMERIC(14, 2) DEFAULT 0,
    price_diff_amount NUMERIC(14, 2) DEFAULT 0,
    price_diff_reason VARCHAR(500),
    confirm_status VARCHAR(40) DEFAULT 'company_confirmed',
    virtual_inbound_flow_id BIGINT,
    virtual_outbound_flow_id BIGINT,
    confirmed_by BIGINT,
    confirmed_by_name VARCHAR(100),
    confirmed_time TIMESTAMP,
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_outsource_company_confirm_plan
    ON outsource_delivery_company_confirm (delivery_plan_id, is_deleted);

COMMENT ON TABLE outsource_delivery_company_confirm IS '直送委外本公司复核确认';
COMMENT ON COLUMN outsource_delivery_company_confirm.purchase_in_price IS '采购虚拟入库单价';
COMMENT ON COLUMN outsource_delivery_company_confirm.outsource_out_price IS '委外虚拟出库单价';

CREATE TABLE IF NOT EXISTS purchase_virtual_stock_flow (
    id BIGSERIAL PRIMARY KEY,
    flow_no VARCHAR(50) NOT NULL UNIQUE,
    flow_type VARCHAR(40) NOT NULL,
    delivery_plan_id BIGINT NOT NULL,
    receipt_id BIGINT,
    company_confirm_id BIGINT,
    purchase_order_id BIGINT,
    purchase_order_detail_id BIGINT,
    outsource_order_id BIGINT,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    processor_id BIGINT,
    processor_name VARCHAR(200),
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit VARCHAR(20),
    quantity NUMERIC(10, 3) DEFAULT 0,
    unit_price NUMERIC(14, 4) DEFAULT 0,
    amount NUMERIC(14, 2) DEFAULT 0,
    source_flow_id BIGINT,
    status VARCHAR(40) DEFAULT 'created',
    remark TEXT,
    created_by BIGINT,
    created_by_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    cancelled_by BIGINT,
    cancelled_at TIMESTAMP,
    cancel_remark VARCHAR(500),
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_purchase_virtual_stock_flow_plan
    ON purchase_virtual_stock_flow (delivery_plan_id, flow_type, is_deleted);

COMMENT ON TABLE purchase_virtual_stock_flow IS '采购直送委外虚拟入库/出库库存成本流水';
COMMENT ON COLUMN purchase_virtual_stock_flow.flow_type IS 'virtual_purchase_inbound/virtual_outsource_outbound';

COMMIT;
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_sql -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/sql/2026-05-25_purchase_delivery_outsource_virtual_stock.sql ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_sql.py
git commit -m "feat: add purchase delivery plan SQL baseline"
```

---

### Task 2: Backend Models And Basic Service Rules

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_delivery_plan_do.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_delivery_plan_vo.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`

- [ ] **Step 1: Write failing tests for split validation and price math**

Create `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`:

```python
import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService


class PurchaseDeliveryPlanServiceRuleTestCase(unittest.TestCase):
    def test_validate_split_quantities_rejects_over_order_quantity(self):
        with self.assertRaisesRegex(ValueError, '送货计划数量合计不能超过采购订单明细数量'):
            PurchaseDeliveryPlanService.validate_split_quantities(
                order_quantity=Decimal('10'),
                existing_active_quantity=Decimal('3'),
                new_plan_quantities=[Decimal('8')],
            )

    def test_validate_split_quantities_accepts_exact_total(self):
        PurchaseDeliveryPlanService.validate_split_quantities(
            order_quantity=Decimal('10'),
            existing_active_quantity=Decimal('3'),
            new_plan_quantities=[Decimal('7')],
        )

    def test_calc_amounts_returns_purchase_outsource_and_diff(self):
        result = PurchaseDeliveryPlanService.calc_company_confirm_amounts(
            quantity=Decimal('7'),
            purchase_in_price=Decimal('12.50'),
            outsource_out_price=Decimal('13.20'),
        )

        self.assertEqual(result['purchase_in_amount'], Decimal('87.50'))
        self.assertEqual(result['outsource_out_amount'], Decimal('92.40'))
        self.assertEqual(result['price_diff_amount'], Decimal('4.90'))


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service -v
```

Expected: FAIL because `purchase_delivery_plan_service.py` does not exist.

- [ ] **Step 3: Add SQLAlchemy DO models**

Create `ruoyi-fastapi-backend/module_admin/entity/do/purchase_delivery_plan_do.py` with four classes matching the SQL names:

```python
from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseDeliveryPlan(Base):
    """Purchase order detail delivery execution split."""

    __tablename__ = 'purchase_delivery_plan'
    __table_args__ = {'comment': '采购送货计划/履约批次'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    plan_no = Column(String(50), nullable=False, unique=True)
    purchase_order_id = Column(BigInteger, nullable=False)
    purchase_order_no = Column(String(50), nullable=True)
    purchase_order_detail_id = Column(BigInteger, nullable=False)
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    material_id = Column(BigInteger, nullable=True)
    material_no = Column(String(50), nullable=True)
    material_name = Column(String(200), nullable=True)
    specification = Column(String(200), nullable=True)
    unit = Column(String(20), nullable=True)
    mold_id = Column(BigInteger, nullable=True)
    mold_no = Column(String(50), nullable=True)
    part_id = Column(BigInteger, nullable=True)
    part_no = Column(String(50), nullable=True)
    part_name = Column(String(200), nullable=True)
    planned_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    shipped_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    received_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    confirmed_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    receive_mode = Column(String(30), nullable=False, default='company_warehouse')
    receive_site_id = Column(BigInteger, nullable=True)
    receive_site_name = Column(String(200), nullable=True)
    receive_site_type = Column(String(30), nullable=True)
    receiver_partner_id = Column(BigInteger, nullable=True)
    receiver_partner_name = Column(String(200), nullable=True)
    address_snapshot = Column(String(500), nullable=True)
    contact_snapshot = Column(String(100), nullable=True)
    phone_snapshot = Column(String(50), nullable=True)
    status = Column(String(40), nullable=False, default='pending_ship')
    source_plan_id = Column(BigInteger, nullable=True)
    remark = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_by = Column(BigInteger, nullable=True)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class OutsourceDeliveryReceipt(Base):
    """Processor receipt for direct-to-outsource delivery."""

    __tablename__ = 'outsource_delivery_receipt'
    __table_args__ = {'comment': '委外商直送收货确认'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    receipt_no = Column(String(50), nullable=False, unique=True)
    delivery_plan_id = Column(BigInteger, nullable=False)
    purchase_order_id = Column(BigInteger, nullable=False)
    purchase_order_detail_id = Column(BigInteger, nullable=False)
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    processor_id = Column(BigInteger, nullable=False)
    processor_name = Column(String(200), nullable=True)
    received_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    exception_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    receipt_status = Column(String(40), nullable=True, default='processor_received')
    receipt_voucher = Column(String(500), nullable=True)
    exception_remark = Column(String(500), nullable=True)
    received_by = Column(BigInteger, nullable=True)
    received_by_name = Column(String(100), nullable=True)
    received_time = Column(DateTime, nullable=True)
    remark = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class OutsourceDeliveryCompanyConfirm(Base):
    """Company review for direct-to-outsource receipt."""

    __tablename__ = 'outsource_delivery_company_confirm'
    __table_args__ = {'comment': '直送委外本公司复核确认'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    confirm_no = Column(String(50), nullable=False, unique=True)
    delivery_plan_id = Column(BigInteger, nullable=False)
    receipt_id = Column(BigInteger, nullable=False)
    confirmed_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    qualified_quantity = Column(Numeric(10, 3), nullable=True, default=0)
    purchase_in_price = Column(Numeric(14, 4), nullable=True, default=0)
    purchase_in_amount = Column(Numeric(14, 2), nullable=True, default=0)
    outsource_out_price = Column(Numeric(14, 4), nullable=True, default=0)
    outsource_out_amount = Column(Numeric(14, 2), nullable=True, default=0)
    price_diff_amount = Column(Numeric(14, 2), nullable=True, default=0)
    price_diff_reason = Column(String(500), nullable=True)
    confirm_status = Column(String(40), nullable=True, default='company_confirmed')
    virtual_inbound_flow_id = Column(BigInteger, nullable=True)
    virtual_outbound_flow_id = Column(BigInteger, nullable=True)
    confirmed_by = Column(BigInteger, nullable=True)
    confirmed_by_name = Column(String(100), nullable=True)
    confirmed_time = Column(DateTime, nullable=True)
    remark = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class PurchaseVirtualStockFlow(Base):
    """Virtual inbound/outbound cost flow for direct-to-outsource purchases."""

    __tablename__ = 'purchase_virtual_stock_flow'
    __table_args__ = {'comment': '采购直送委外虚拟入库/出库库存成本流水'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    flow_no = Column(String(50), nullable=False, unique=True)
    flow_type = Column(String(40), nullable=False)
    delivery_plan_id = Column(BigInteger, nullable=False)
    receipt_id = Column(BigInteger, nullable=True)
    company_confirm_id = Column(BigInteger, nullable=True)
    purchase_order_id = Column(BigInteger, nullable=True)
    purchase_order_detail_id = Column(BigInteger, nullable=True)
    outsource_order_id = Column(BigInteger, nullable=True)
    supplier_id = Column(BigInteger, nullable=True)
    supplier_name = Column(String(200), nullable=True)
    processor_id = Column(BigInteger, nullable=True)
    processor_name = Column(String(200), nullable=True)
    material_id = Column(BigInteger, nullable=True)
    material_no = Column(String(50), nullable=True)
    material_name = Column(String(200), nullable=True)
    specification = Column(String(200), nullable=True)
    unit = Column(String(20), nullable=True)
    quantity = Column(Numeric(10, 3), nullable=True, default=0)
    unit_price = Column(Numeric(14, 4), nullable=True, default=0)
    amount = Column(Numeric(14, 2), nullable=True, default=0)
    source_flow_id = Column(BigInteger, nullable=True)
    status = Column(String(40), nullable=True, default='created')
    remark = Column(Text, nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_by_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    cancelled_by = Column(BigInteger, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancel_remark = Column(String(500), nullable=True)
    is_deleted = Column(SmallInteger, nullable=True, default=0)
```

- [ ] **Step 4: Add VO models**

Create `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_delivery_plan_vo.py`:

```python
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PurchaseDeliveryPlanModel(BaseModel):
    model_config = ConfigDict(alias_generator=None, populate_by_name=True, from_attributes=True)

    id: int | None = Field(default=None)
    plan_no: str | None = Field(default=None)
    purchase_order_id: int | None = Field(default=None)
    purchase_order_no: str | None = Field(default=None)
    purchase_order_detail_id: int | None = Field(default=None)
    supplier_id: int | None = Field(default=None)
    supplier_name: str | None = Field(default=None)
    material_id: int | None = Field(default=None)
    material_no: str | None = Field(default=None)
    material_name: str | None = Field(default=None)
    specification: str | None = Field(default=None)
    unit: str | None = Field(default=None)
    mold_id: int | None = Field(default=None)
    mold_no: str | None = Field(default=None)
    part_id: int | None = Field(default=None)
    part_no: str | None = Field(default=None)
    part_name: str | None = Field(default=None)
    planned_quantity: Decimal | None = Field(default=Decimal('0'))
    shipped_quantity: Decimal | None = Field(default=Decimal('0'))
    received_quantity: Decimal | None = Field(default=Decimal('0'))
    confirmed_quantity: Decimal | None = Field(default=Decimal('0'))
    receive_mode: str | None = Field(default='company_warehouse')
    receive_site_id: int | None = Field(default=None)
    receive_site_name: str | None = Field(default=None)
    receive_site_type: str | None = Field(default=None)
    receiver_partner_id: int | None = Field(default=None)
    receiver_partner_name: str | None = Field(default=None)
    address_snapshot: str | None = Field(default=None)
    contact_snapshot: str | None = Field(default=None)
    phone_snapshot: str | None = Field(default=None)
    status: str | None = Field(default='pending_ship')
    source_plan_id: int | None = Field(default=None)
    remark: str | None = Field(default=None)
    created_by: int | None = Field(default=None)
    created_at: datetime | None = Field(default=None)
    updated_by: int | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)


class PurchaseDeliveryPlanPageQueryModel(BaseModel):
    purchase_order_id: int | None = Field(default=None)
    purchase_order_detail_id: int | None = Field(default=None)
    supplier_id: int | None = Field(default=None)
    receiver_partner_id: int | None = Field(default=None)
    receive_mode: str | None = Field(default=None)
    status: str | None = Field(default=None)
    page_num: int = Field(default=1)
    page_size: int = Field(default=10)


class PurchaseDeliveryPlanSplitItemModel(BaseModel):
    planned_quantity: Decimal
    receive_mode: str
    receive_site_id: int | None = None
    receive_site_name: str | None = None
    receive_site_type: str | None = None
    receiver_partner_id: int | None = None
    receiver_partner_name: str | None = None
    address_snapshot: str | None = None
    contact_snapshot: str | None = None
    phone_snapshot: str | None = None
    remark: str | None = None


class PurchaseDeliveryPlanSplitModel(BaseModel):
    purchase_order_detail_id: int
    replace_existing_pending: bool = False
    plans: list[PurchaseDeliveryPlanSplitItemModel]


class PurchaseDeliveryPlanShipModel(BaseModel):
    shipped_quantity: Decimal
    logistics_no: str | None = None
    remark: str | None = None


class OutsourceDeliveryReceiptModel(BaseModel):
    delivery_plan_id: int
    received_quantity: Decimal
    qualified_quantity: Decimal | None = None
    exception_quantity: Decimal | None = None
    receipt_voucher: str | None = None
    exception_remark: str | None = None
    remark: str | None = None


class OutsourceDeliveryCompanyConfirmModel(BaseModel):
    delivery_plan_id: int
    receipt_id: int
    confirmed_quantity: Decimal
    qualified_quantity: Decimal | None = None
    purchase_in_price: Decimal
    outsource_out_price: Decimal
    price_diff_reason: str | None = None
    create_virtual_flows: bool = True
    remark: str | None = None
```

- [ ] **Step 5: Add minimal service rules**

Create `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`:

```python
from decimal import Decimal, ROUND_HALF_UP


class PurchaseDeliveryPlanService:
    """Service for purchase delivery execution split."""

    PENDING_SHIP = 'pending_ship'
    SUPPLIER_SHIPPED = 'supplier_shipped'
    COMPANY_RECEIVED = 'company_received'
    PROCESSOR_RECEIVED = 'processor_received'
    COMPANY_PENDING_CONFIRM = 'company_pending_confirm'
    COMPANY_CONFIRMED = 'company_confirmed'
    VIRTUAL_INBOUND_CREATED = 'virtual_inbound_created'
    VIRTUAL_OUTBOUND_CREATED = 'virtual_outbound_created'
    CLOSED = 'closed'
    CANCELLED = 'cancelled'

    COMPANY_WAREHOUSE = 'company_warehouse'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'

    VIRTUAL_PURCHASE_INBOUND = 'virtual_purchase_inbound'
    VIRTUAL_OUTSOURCE_OUTBOUND = 'virtual_outsource_outbound'

    @staticmethod
    def _to_decimal(value: Decimal | int | float | str | None) -> Decimal:
        if value is None:
            return Decimal('0')
        return Decimal(str(value))

    @classmethod
    def validate_split_quantities(
        cls,
        *,
        order_quantity: Decimal | int | float | str,
        existing_active_quantity: Decimal | int | float | str,
        new_plan_quantities: list[Decimal | int | float | str],
    ) -> None:
        order_qty = cls._to_decimal(order_quantity)
        existing_qty = cls._to_decimal(existing_active_quantity)
        new_qty = sum((cls._to_decimal(item) for item in new_plan_quantities), Decimal('0'))
        if new_qty <= 0:
            raise ValueError('送货计划数量必须大于0')
        if existing_qty + new_qty > order_qty:
            raise ValueError('送货计划数量合计不能超过采购订单明细数量')

    @classmethod
    def calc_company_confirm_amounts(
        cls,
        *,
        quantity: Decimal | int | float | str,
        purchase_in_price: Decimal | int | float | str,
        outsource_out_price: Decimal | int | float | str,
    ) -> dict[str, Decimal]:
        qty = cls._to_decimal(quantity)
        purchase_price = cls._to_decimal(purchase_in_price)
        outsource_price = cls._to_decimal(outsource_out_price)
        money = Decimal('0.01')
        purchase_amount = (qty * purchase_price).quantize(money, rounding=ROUND_HALF_UP)
        outsource_amount = (qty * outsource_price).quantize(money, rounding=ROUND_HALF_UP)
        return {
            'purchase_in_amount': purchase_amount,
            'outsource_out_amount': outsource_amount,
            'price_diff_amount': outsource_amount - purchase_amount,
        }
```

- [ ] **Step 6: Run tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/entity/do/purchase_delivery_plan_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_delivery_plan_vo.py ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py
git commit -m "feat: add purchase delivery plan models and rules"
```

---

### Task 3: Delivery Plan DAO And Split Creation

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`

- [ ] **Step 1: Add failing async service test for split creation**

Append to `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`:

```python
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from module_admin.entity.vo.purchase_delivery_plan_vo import (
    PurchaseDeliveryPlanSplitItemModel,
    PurchaseDeliveryPlanSplitModel,
)


class PurchaseDeliveryPlanServiceAsyncTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_split_order_detail_creates_two_plans_with_snapshots(self):
        order_detail = SimpleNamespace(
            id=101,
            order_id=55,
            order_no='PO-55',
            material_id=8,
            material_no='MAT-8',
            material_name='物料A',
            specification='10*20',
            unit='件',
            quantity=Decimal('10'),
            mold_id=1,
            mold_no='M-01',
            part_id=2,
            part_no='P-02',
            part_name='零件2',
        )
        purchase_order = {'id': 55, 'order_no': 'PO-55', 'partner_id': 88, 'partner_name': '供应商A'}
        payload = PurchaseDeliveryPlanSplitModel(
            purchase_order_detail_id=101,
            plans=[
                PurchaseDeliveryPlanSplitItemModel(
                    planned_quantity=Decimal('3'),
                    receive_mode='company_warehouse',
                    receive_site_id=1,
                    receive_site_name='本场仓库',
                    receive_site_type='company',
                    address_snapshot='青岛本场',
                ),
                PurchaseDeliveryPlanSplitItemModel(
                    planned_quantity=Decimal('7'),
                    receive_mode='direct_to_outsource',
                    receiver_partner_id=99,
                    receiver_partner_name='委外商A',
                    receive_site_type='outsource',
                    address_snapshot='委外地址',
                ),
            ],
        )

        with (
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseOrderDetailDao.get_purchase_order_detail_by_id', AsyncMock(return_value=order_detail)),
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseOrderDao.get_purchase_order_by_id', AsyncMock(return_value=purchase_order)),
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanDao.get_active_quantity_by_order_detail_id', AsyncMock(return_value=Decimal('0'))),
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanDao.add_plan', AsyncMock()) as add_plan,
        ):
            await PurchaseDeliveryPlanService.split_order_detail_services(
                db=SimpleNamespace(commit=AsyncMock()),
                payload=payload,
                operator_id=7,
            )

        self.assertEqual(add_plan.await_count, 2)
        first_plan = add_plan.await_args_list[0].args[1]
        second_plan = add_plan.await_args_list[1].args[1]
        self.assertEqual(first_plan.receive_mode, 'company_warehouse')
        self.assertEqual(first_plan.planned_quantity, Decimal('3'))
        self.assertEqual(second_plan.receive_mode, 'direct_to_outsource')
        self.assertEqual(second_plan.receiver_partner_id, 99)
        self.assertEqual(second_plan.address_snapshot, '委外地址')
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service.PurchaseDeliveryPlanServiceAsyncTestCase -v
```

Expected: FAIL because DAO and `split_order_detail_services` do not exist.

- [ ] **Step 3: Add DAO**

Create `ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py`:

```python
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_delivery_plan_do import (
    OutsourceDeliveryCompanyConfirm,
    OutsourceDeliveryReceipt,
    PurchaseDeliveryPlan,
    PurchaseVirtualStockFlow,
)


class PurchaseDeliveryPlanDao:
    @staticmethod
    async def get_by_id(db: AsyncSession, plan_id: int) -> PurchaseDeliveryPlan | None:
        return await db.scalar(
            select(PurchaseDeliveryPlan).where(PurchaseDeliveryPlan.id == plan_id, PurchaseDeliveryPlan.is_deleted != 1)
        )

    @staticmethod
    async def get_active_quantity_by_order_detail_id(db: AsyncSession, order_detail_id: int) -> Decimal:
        value = await db.scalar(
            select(func.coalesce(func.sum(PurchaseDeliveryPlan.planned_quantity), 0)).where(
                PurchaseDeliveryPlan.purchase_order_detail_id == order_detail_id,
                PurchaseDeliveryPlan.status != 'cancelled',
                PurchaseDeliveryPlan.is_deleted != 1,
            )
        )
        return Decimal(str(value or 0))

    @staticmethod
    async def add_plan(db: AsyncSession, plan: PurchaseDeliveryPlan) -> PurchaseDeliveryPlan:
        db.add(plan)
        await db.flush()
        return plan

    @staticmethod
    async def get_list(db: AsyncSession, query_object, is_page: bool = False):
        from common.vo import PageModel

        stmt = select(PurchaseDeliveryPlan).where(PurchaseDeliveryPlan.is_deleted != 1)
        if getattr(query_object, 'purchase_order_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.purchase_order_id == query_object.purchase_order_id)
        if getattr(query_object, 'purchase_order_detail_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.purchase_order_detail_id == query_object.purchase_order_detail_id)
        if getattr(query_object, 'supplier_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.supplier_id == query_object.supplier_id)
        if getattr(query_object, 'receiver_partner_id', None):
            stmt = stmt.where(PurchaseDeliveryPlan.receiver_partner_id == query_object.receiver_partner_id)
        if getattr(query_object, 'receive_mode', None):
            stmt = stmt.where(PurchaseDeliveryPlan.receive_mode == query_object.receive_mode)
        if getattr(query_object, 'status', None):
            stmt = stmt.where(PurchaseDeliveryPlan.status == query_object.status)
        stmt = stmt.order_by(PurchaseDeliveryPlan.id.desc())

        if not is_page:
            result = await db.execute(stmt)
            return result.scalars().all()

        total = await db.scalar(select(func.count()).select_from(stmt.subquery()))
        page_num = int(getattr(query_object, 'page_num', 1) or 1)
        page_size = int(getattr(query_object, 'page_size', 10) or 10)
        result = await db.execute(stmt.offset((page_num - 1) * page_size).limit(page_size))
        return PageModel(rows=list(result.scalars().all()), total=total or 0)

    @staticmethod
    async def edit_plan(db: AsyncSession, payload: dict) -> None:
        plan_id = payload.pop('id')
        await db.execute(update(PurchaseDeliveryPlan).where(PurchaseDeliveryPlan.id == plan_id).values(**payload))


class OutsourceDeliveryReceiptDao:
    @staticmethod
    async def add(db: AsyncSession, receipt: OutsourceDeliveryReceipt) -> OutsourceDeliveryReceipt:
        db.add(receipt)
        await db.flush()
        return receipt

    @staticmethod
    async def get_by_id(db: AsyncSession, receipt_id: int) -> OutsourceDeliveryReceipt | None:
        return await db.scalar(
            select(OutsourceDeliveryReceipt).where(
                OutsourceDeliveryReceipt.id == receipt_id,
                OutsourceDeliveryReceipt.is_deleted != 1,
            )
        )


class OutsourceDeliveryCompanyConfirmDao:
    @staticmethod
    async def add(db: AsyncSession, confirm: OutsourceDeliveryCompanyConfirm) -> OutsourceDeliveryCompanyConfirm:
        db.add(confirm)
        await db.flush()
        return confirm


class PurchaseVirtualStockFlowDao:
    @staticmethod
    async def add(db: AsyncSession, flow: PurchaseVirtualStockFlow) -> PurchaseVirtualStockFlow:
        db.add(flow)
        await db.flush()
        return flow
```

- [ ] **Step 4: Add split service**

Extend `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`:

```python
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_delivery_plan_dao import PurchaseDeliveryPlanDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.purchase_delivery_plan_do import PurchaseDeliveryPlan
from module_admin.entity.vo.purchase_delivery_plan_vo import PurchaseDeliveryPlanSplitModel
```

Add these methods inside `PurchaseDeliveryPlanService`:

```python
    @classmethod
    async def _generate_plan_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PDP{today}'
        max_no = await db.scalar(
            select(func.max(PurchaseDeliveryPlan.plan_no)).where(PurchaseDeliveryPlan.plan_no.like(f'{prefix}%'))
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def split_order_detail_services(
        cls,
        db: AsyncSession,
        payload: PurchaseDeliveryPlanSplitModel,
        operator_id: int | None,
    ) -> None:
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
            db, int(payload.purchase_order_detail_id)
        )
        if not order_detail:
            raise ValueError('采购订单明细不存在')
        if order_detail.order_id is None:
            raise ValueError('采购订单明细缺少订单ID')
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, int(order_detail.order_id))
        if not purchase_order:
            raise ValueError('采购订单不存在')

        existing_qty = Decimal('0') if payload.replace_existing_pending else await PurchaseDeliveryPlanDao.get_active_quantity_by_order_detail_id(
            db,
            int(order_detail.id),
        )
        cls.validate_split_quantities(
            order_quantity=order_detail.quantity or 0,
            existing_active_quantity=existing_qty,
            new_plan_quantities=[item.planned_quantity for item in payload.plans],
        )

        for item in payload.plans:
            plan = PurchaseDeliveryPlan(
                plan_no=await cls._generate_plan_no(db),
                purchase_order_id=int(order_detail.order_id),
                purchase_order_no=order_detail.order_no or purchase_order.get('order_no'),
                purchase_order_detail_id=int(order_detail.id),
                supplier_id=purchase_order.get('partner_id'),
                supplier_name=purchase_order.get('partner_name'),
                material_id=order_detail.material_id,
                material_no=order_detail.material_no,
                material_name=order_detail.material_name,
                specification=order_detail.specification,
                unit=order_detail.unit,
                mold_id=order_detail.mold_id,
                mold_no=order_detail.mold_no,
                part_id=order_detail.part_id,
                part_no=getattr(order_detail, 'part_no', None),
                part_name=order_detail.part_name,
                planned_quantity=item.planned_quantity,
                receive_mode=item.receive_mode,
                receive_site_id=item.receive_site_id,
                receive_site_name=item.receive_site_name,
                receive_site_type=item.receive_site_type,
                receiver_partner_id=item.receiver_partner_id,
                receiver_partner_name=item.receiver_partner_name,
                address_snapshot=item.address_snapshot,
                contact_snapshot=item.contact_snapshot,
                phone_snapshot=item.phone_snapshot,
                status=cls.PENDING_SHIP,
                remark=item.remark,
                created_by=operator_id,
                created_at=datetime.now(),
                is_deleted=0,
            )
            await PurchaseDeliveryPlanDao.add_plan(db, plan)
        await db.commit()
```

- [ ] **Step 5: Run targeted tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py
git commit -m "feat: add purchase delivery plan split service"
```

---

### Task 4: Company-Side Controller And Purchase Order Integration

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/controller/purchase_delivery_plan_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_order_service.py`

- [ ] **Step 1: Add failing test that purchase execution exposes delivery plan summary**

Append to `PurchaseOrderServiceTestCase` in `ruoyi-fastapi-backend/tests/test_purchase_order_service.py`:

```python
    def test_build_order_execution_fields_uses_delivery_plan_metrics_when_present(self):
        row = {'status': 2, 'supplier_confirm_status': 1, 'receive_mode': 'company_warehouse'}
        metrics = {
            'ordered_quantity': 10,
            'delivery_quantity': 0,
            'arrival_confirmed_quantity': 0,
            'inbound_quantity': 0,
            'delivery_plan_quantity': 10,
            'delivery_plan_shipped_quantity': 3,
            'delivery_plan_outsource_quantity': 7,
        }

        result = PurchaseOrderService._build_order_execution_fields(row, metrics)

        self.assertEqual(result['deliveryPlanQuantity'], 10)
        self.assertEqual(result['deliveryPlanShippedQuantity'], 3)
        self.assertEqual(result['deliveryPlanOutsourceQuantity'], 7)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_order_service.PurchaseOrderServiceTestCase.test_build_order_execution_fields_uses_delivery_plan_metrics_when_present -v
```

Expected: FAIL because `_build_order_execution_fields` does not return those keys.

- [ ] **Step 3: Modify purchase execution summary**

In `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`, locate `_build_order_execution_fields`. Add these values to the returned dict:

```python
'deliveryPlanQuantity': float(metrics.get('delivery_plan_quantity') or 0),
'deliveryPlanShippedQuantity': float(metrics.get('delivery_plan_shipped_quantity') or 0),
'deliveryPlanOutsourceQuantity': float(metrics.get('delivery_plan_outsource_quantity') or 0),
```

If the method builds the return dict in a local variable, add the three keys before returning.

- [ ] **Step 4: Add company-side controller**

Create `ruoyi-fastapi-backend/module_admin/controller/purchase_delivery_plan_controller.py`:

```python
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import ResponseBaseModel
from module_admin.entity.vo.purchase_delivery_plan_vo import (
    OutsourceDeliveryCompanyConfirmModel,
    OutsourceDeliveryReceiptModel,
    PurchaseDeliveryPlanPageQueryModel,
    PurchaseDeliveryPlanSplitModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService
from utils.response_util import ResponseUtil

purchase_delivery_plan_controller = APIRouterPro(
    prefix='/purchase/delivery-plan',
    order_num=23,
    tags=['Purchase Management - Delivery Plan'],
    dependencies=[PreAuthDependency()],
)


@purchase_delivery_plan_controller.get(
    '/list',
    summary='Get purchase delivery plan list',
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:list')],
)
async def get_purchase_delivery_plan_list(
    request: Request,
    query: Annotated[PurchaseDeliveryPlanPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseDeliveryPlanService.get_plan_list_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@purchase_delivery_plan_controller.post(
    '/split',
    summary='Split purchase order detail into delivery plans',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:edit')],
)
@Log(title='Purchase Delivery Plan', business_type=BusinessType.INSERT)
async def split_purchase_delivery_plan(
    request: Request,
    payload: PurchaseDeliveryPlanSplitModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDeliveryPlanService.split_order_detail_services(query_db, payload, current_user.user.user_id)
    return ResponseUtil.success(msg='送货计划已生成')


@purchase_delivery_plan_controller.post(
    '/processor-receipt',
    summary='Processor confirms direct-to-outsource receipt',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:processorReceipt')],
)
@Log(title='Outsource Delivery Receipt', business_type=BusinessType.INSERT)
async def processor_receipt_purchase_delivery_plan(
    request: Request,
    payload: OutsourceDeliveryReceiptModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDeliveryPlanService.processor_receipt_services(
        query_db,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(msg='委外商收货已确认')


@purchase_delivery_plan_controller.post(
    '/company-confirm',
    summary='Company confirms direct-to-outsource receipt',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:deliveryPlan:companyConfirm')],
)
@Log(title='Outsource Delivery Company Confirm', business_type=BusinessType.INSERT)
async def company_confirm_purchase_delivery_plan(
    request: Request,
    payload: OutsourceDeliveryCompanyConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseDeliveryPlanService.company_confirm_services(
        query_db,
        payload,
        current_user.user.user_id,
        current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(msg='本公司复核成功')
```

This controller auto-registers through `common.router.RouterRegister`; no manual router import is needed.

- [ ] **Step 5: Add the list service used by the controller**

Add to `PurchaseDeliveryPlanService`:

```python
    @classmethod
    async def get_plan_list_services(cls, db: AsyncSession, query_object, is_page: bool = False):
        return await PurchaseDeliveryPlanDao.get_list(db, query_object, is_page)
```

The route must import cleanly and return real plan rows.

- [ ] **Step 6: Run tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_order_service ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/controller/purchase_delivery_plan_controller.py ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py ruoyi-fastapi-backend/tests/test_purchase_order_service.py
git commit -m "feat: expose purchase delivery plan execution endpoints"
```

---

### Task 5: Supplier Portal Shipment By Delivery Plan

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`

- [ ] **Step 1: Write failing supplier service test**

Append to `PurchaseSupplierDeliveryServiceTestCase` in `ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`:

```python
    async def test_supplier_available_delivery_plans_filters_by_partner(self):
        with patch(
            'module_admin.service.purchase_supplier_delivery_service.PurchaseDeliveryPlanService.get_supplier_available_plan_list_services',
            AsyncMock(return_value=[{'id': 1, 'supplier_id': 88}]),
        ) as get_plans:
            rows = await PurchaseSupplierDeliveryService.get_supplier_available_delivery_plan_services(
                db=object(),
                partner_id=88,
                query=types.SimpleNamespace(),
            )

        self.assertEqual(rows, [{'id': 1, 'supplier_id': 88}])
        get_plans.assert_awaited_once()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_supplier_delivery_service.PurchaseSupplierDeliveryServiceTestCase.test_supplier_available_delivery_plans_filters_by_partner -v
```

Expected: FAIL because the service method does not exist.

- [ ] **Step 3: Add supplier service bridge**

In `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`, import:

```python
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService
```

Add method inside `PurchaseSupplierDeliveryService`:

```python
    @classmethod
    async def get_supplier_available_delivery_plan_services(cls, db, partner_id: int, query):
        return await PurchaseDeliveryPlanService.get_supplier_available_plan_list_services(db, partner_id, query)
```

- [ ] **Step 4: Add delivery plan supplier availability service**

Add to `PurchaseDeliveryPlanService`:

```python
    @classmethod
    async def get_supplier_available_plan_list_services(cls, db: AsyncSession, partner_id: int, query) -> list[dict]:
        from sqlalchemy import select

        result = await db.execute(
            select(PurchaseDeliveryPlan).where(
                PurchaseDeliveryPlan.supplier_id == partner_id,
                PurchaseDeliveryPlan.status == cls.PENDING_SHIP,
                PurchaseDeliveryPlan.is_deleted != 1,
            )
        )
        rows = result.scalars().all()
        return [
            {
                'id': row.id,
                'planNo': row.plan_no,
                'purchaseOrderId': row.purchase_order_id,
                'purchaseOrderNo': row.purchase_order_no,
                'purchaseOrderDetailId': row.purchase_order_detail_id,
                'materialNo': row.material_no,
                'materialName': row.material_name,
                'plannedQuantity': float(row.planned_quantity or 0),
                'receiveMode': row.receive_mode,
                'receiveSiteName': row.receive_site_name,
                'receiverPartnerName': row.receiver_partner_name,
                'addressSnapshot': row.address_snapshot,
                'status': row.status,
            }
            for row in rows
        ]
```

- [ ] **Step 5: Add supplier endpoint**

In `ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py`, add endpoint after `/delivery/available-details`:

```python
@supplier_portal_controller.get(
    '/delivery/available-plans',
    summary='Supplier available delivery plans',
    dependencies=[UserInterfaceAuthDependency('supplier:delivery:add')],
)
async def get_supplier_delivery_available_plans(
    request: Request,
    query: Annotated[PurchaseSupplierDeliveryPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    rows = await PurchaseSupplierDeliveryService.get_supplier_available_delivery_plan_services(
        query_db,
        _current_partner_id(current_user),
        query,
    )
    return ResponseUtil.success(rows=rows)
```

- [ ] **Step 6: Run tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_supplier_delivery_service -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py
git commit -m "feat: expose supplier delivery plans"
```

---

### Task 6: Outsource Receipt, Company Confirmation, And Virtual Flows

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_virtual_flow_service.py`

- [ ] **Step 1: Write failing virtual flow service test**

Create `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_virtual_flow_service.py`:

```python
import sys
import types
import unittest
from decimal import Decimal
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


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

from module_admin.entity.vo.purchase_delivery_plan_vo import OutsourceDeliveryCompanyConfirmModel
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService


class PurchaseDeliveryPlanVirtualFlowTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_company_confirm_creates_virtual_inbound_and_outbound_flows(self):
        plan = SimpleNamespace(
            id=10,
            purchase_order_id=20,
            purchase_order_detail_id=30,
            supplier_id=40,
            supplier_name='供应商',
            receiver_partner_id=50,
            receiver_partner_name='委外商',
            material_id=60,
            material_no='MAT-60',
            material_name='物料',
            specification='规格',
            unit='件',
            receive_mode='direct_to_outsource',
            status='company_pending_confirm',
        )
        receipt = SimpleNamespace(id=70, delivery_plan_id=10, received_quantity=Decimal('7'))
        payload = OutsourceDeliveryCompanyConfirmModel(
            delivery_plan_id=10,
            receipt_id=70,
            confirmed_quantity=Decimal('7'),
            qualified_quantity=Decimal('7'),
            purchase_in_price=Decimal('12.50'),
            outsource_out_price=Decimal('13.20'),
            price_diff_reason='核算价差',
            create_virtual_flows=True,
        )

        with (
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanDao.get_by_id', AsyncMock(return_value=plan)),
            patch('module_admin.service.purchase_delivery_plan_service.OutsourceDeliveryReceiptDao.get_by_id', AsyncMock(return_value=receipt)),
            patch('module_admin.service.purchase_delivery_plan_service.OutsourceDeliveryCompanyConfirmDao.add', AsyncMock(side_effect=lambda db, confirm: setattr(confirm, 'id', 80) or confirm)),
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseVirtualStockFlowDao.add', AsyncMock(side_effect=lambda db, flow: setattr(flow, 'id', 90 if flow.flow_type == 'virtual_purchase_inbound' else 91) or flow)) as add_flow,
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanDao.edit_plan', AsyncMock()) as edit_plan,
        ):
            await PurchaseDeliveryPlanService.company_confirm_services(
                db=SimpleNamespace(commit=AsyncMock()),
                payload=payload,
                operator_id=1,
                operator_name='admin',
            )

        self.assertEqual(add_flow.await_count, 2)
        inbound_flow = add_flow.await_args_list[0].args[1]
        outbound_flow = add_flow.await_args_list[1].args[1]
        self.assertEqual(inbound_flow.flow_type, 'virtual_purchase_inbound')
        self.assertEqual(inbound_flow.amount, Decimal('87.50'))
        self.assertEqual(outbound_flow.flow_type, 'virtual_outsource_outbound')
        self.assertEqual(outbound_flow.amount, Decimal('92.40'))
        edit_plan.assert_awaited()


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_virtual_flow_service -v
```

Expected: FAIL because `company_confirm_services` and virtual flow creation are incomplete.

- [ ] **Step 3: Implement receipt and company confirmation services**

In `purchase_delivery_plan_service.py`, import:

```python
from module_admin.dao.purchase_delivery_plan_dao import (
    OutsourceDeliveryCompanyConfirmDao,
    OutsourceDeliveryReceiptDao,
    PurchaseVirtualStockFlowDao,
)
from module_admin.entity.do.purchase_delivery_plan_do import (
    OutsourceDeliveryCompanyConfirm,
    OutsourceDeliveryReceipt,
    PurchaseVirtualStockFlow,
)
from module_admin.entity.vo.purchase_delivery_plan_vo import (
    OutsourceDeliveryCompanyConfirmModel,
    OutsourceDeliveryReceiptModel,
)
```

Add methods:

```python
    @classmethod
    async def _generate_no(cls, db: AsyncSession, model, column_name: str, prefix: str) -> str:
        today = datetime.now().strftime('%Y%m%d')
        full_prefix = f'{prefix}{today}'
        column = getattr(model, column_name)
        max_no = await db.scalar(select(func.max(column)).where(column.like(f'{full_prefix}%')))
        sequence = 1
        if max_no and len(max_no) >= len(full_prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{full_prefix}{sequence:04d}'

    @classmethod
    async def processor_receipt_services(
        cls,
        db: AsyncSession,
        payload: OutsourceDeliveryReceiptModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> None:
        plan = await PurchaseDeliveryPlanDao.get_by_id(db, int(payload.delivery_plan_id))
        if not plan:
            raise ValueError('送货计划不存在')
        if plan.receive_mode != cls.DIRECT_TO_OUTSOURCE:
            raise ValueError('只有直送委外计划允许委外商确认收货')
        if plan.status != cls.SUPPLIER_SHIPPED:
            raise ValueError('只有供应商已发货的送货计划允许收货')

        received_qty = cls._to_decimal(payload.received_quantity)
        shipped_qty = cls._to_decimal(plan.shipped_quantity)
        if received_qty <= 0:
            raise ValueError('收货数量必须大于0')
        if received_qty > shipped_qty:
            raise ValueError('收货数量不能超过发货数量')

        receipt = OutsourceDeliveryReceipt(
            receipt_no=await cls._generate_no(db, OutsourceDeliveryReceipt, 'receipt_no', 'ODR'),
            delivery_plan_id=plan.id,
            purchase_order_id=plan.purchase_order_id,
            purchase_order_detail_id=plan.purchase_order_detail_id,
            supplier_id=plan.supplier_id,
            supplier_name=plan.supplier_name,
            processor_id=plan.receiver_partner_id,
            processor_name=plan.receiver_partner_name,
            received_quantity=received_qty,
            qualified_quantity=payload.qualified_quantity if payload.qualified_quantity is not None else received_qty,
            exception_quantity=payload.exception_quantity or Decimal('0'),
            receipt_status=cls.PROCESSOR_RECEIVED,
            receipt_voucher=payload.receipt_voucher,
            exception_remark=payload.exception_remark,
            received_by=operator_id,
            received_by_name=operator_name,
            received_time=datetime.now(),
            remark=payload.remark,
        )
        await OutsourceDeliveryReceiptDao.add(db, receipt)
        await PurchaseDeliveryPlanDao.edit_plan(
            db,
            {
                'id': plan.id,
                'received_quantity': received_qty,
                'status': cls.COMPANY_PENDING_CONFIRM,
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def company_confirm_services(
        cls,
        db: AsyncSession,
        payload: OutsourceDeliveryCompanyConfirmModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> None:
        plan = await PurchaseDeliveryPlanDao.get_by_id(db, int(payload.delivery_plan_id))
        if not plan:
            raise ValueError('送货计划不存在')
        receipt = await OutsourceDeliveryReceiptDao.get_by_id(db, int(payload.receipt_id))
        if not receipt:
            raise ValueError('委外收货记录不存在')
        if int(receipt.delivery_plan_id) != int(plan.id):
            raise ValueError('委外收货记录与送货计划不匹配')
        if plan.status != cls.COMPANY_PENDING_CONFIRM:
            raise ValueError('只有待本公司复核的送货计划允许确认')

        confirmed_qty = cls._to_decimal(payload.confirmed_quantity)
        if confirmed_qty <= 0:
            raise ValueError('本公司确认数量必须大于0')
        if confirmed_qty > cls._to_decimal(receipt.received_quantity):
            raise ValueError('本公司确认数量不能超过委外商实收数量')

        amounts = cls.calc_company_confirm_amounts(
            quantity=confirmed_qty,
            purchase_in_price=payload.purchase_in_price,
            outsource_out_price=payload.outsource_out_price,
        )
        confirm = OutsourceDeliveryCompanyConfirm(
            confirm_no=await cls._generate_no(db, OutsourceDeliveryCompanyConfirm, 'confirm_no', 'ODC'),
            delivery_plan_id=plan.id,
            receipt_id=receipt.id,
            confirmed_quantity=confirmed_qty,
            qualified_quantity=payload.qualified_quantity or confirmed_qty,
            purchase_in_price=payload.purchase_in_price,
            purchase_in_amount=amounts['purchase_in_amount'],
            outsource_out_price=payload.outsource_out_price,
            outsource_out_amount=amounts['outsource_out_amount'],
            price_diff_amount=amounts['price_diff_amount'],
            price_diff_reason=payload.price_diff_reason,
            confirm_status=cls.COMPANY_CONFIRMED,
            confirmed_by=operator_id,
            confirmed_by_name=operator_name,
            confirmed_time=datetime.now(),
            remark=payload.remark,
        )
        await OutsourceDeliveryCompanyConfirmDao.add(db, confirm)

        if payload.create_virtual_flows:
            inbound_flow = await cls._create_virtual_flow(
                db,
                plan=plan,
                receipt_id=receipt.id,
                company_confirm_id=confirm.id,
                flow_type=cls.VIRTUAL_PURCHASE_INBOUND,
                quantity=confirmed_qty,
                unit_price=payload.purchase_in_price,
                amount=amounts['purchase_in_amount'],
                source_flow_id=None,
                operator_id=operator_id,
                operator_name=operator_name,
            )
            outbound_flow = await cls._create_virtual_flow(
                db,
                plan=plan,
                receipt_id=receipt.id,
                company_confirm_id=confirm.id,
                flow_type=cls.VIRTUAL_OUTSOURCE_OUTBOUND,
                quantity=confirmed_qty,
                unit_price=payload.outsource_out_price,
                amount=amounts['outsource_out_amount'],
                source_flow_id=inbound_flow.id,
                operator_id=operator_id,
                operator_name=operator_name,
            )
            confirm.virtual_inbound_flow_id = inbound_flow.id
            confirm.virtual_outbound_flow_id = outbound_flow.id
            next_status = cls.VIRTUAL_OUTBOUND_CREATED
        else:
            next_status = cls.COMPANY_CONFIRMED

        await PurchaseDeliveryPlanDao.edit_plan(
            db,
            {
                'id': plan.id,
                'confirmed_quantity': confirmed_qty,
                'status': next_status,
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def _create_virtual_flow(
        cls,
        db: AsyncSession,
        *,
        plan,
        receipt_id: int,
        company_confirm_id: int,
        flow_type: str,
        quantity: Decimal,
        unit_price: Decimal,
        amount: Decimal,
        source_flow_id: int | None,
        operator_id: int | None,
        operator_name: str | None,
    ):
        flow = PurchaseVirtualStockFlow(
            flow_no=await cls._generate_no(db, PurchaseVirtualStockFlow, 'flow_no', 'VSF'),
            flow_type=flow_type,
            delivery_plan_id=plan.id,
            receipt_id=receipt_id,
            company_confirm_id=company_confirm_id,
            purchase_order_id=plan.purchase_order_id,
            purchase_order_detail_id=plan.purchase_order_detail_id,
            supplier_id=plan.supplier_id,
            supplier_name=plan.supplier_name,
            processor_id=plan.receiver_partner_id,
            processor_name=plan.receiver_partner_name,
            material_id=plan.material_id,
            material_no=plan.material_no,
            material_name=plan.material_name,
            specification=plan.specification,
            unit=plan.unit,
            quantity=quantity,
            unit_price=unit_price,
            amount=amount,
            source_flow_id=source_flow_id,
            status='created',
            created_by=operator_id,
            created_by_name=operator_name,
            created_at=datetime.now(),
        )
        return await PurchaseVirtualStockFlowDao.add(db, flow)
```

- [ ] **Step 4: Run tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_virtual_flow_service ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_virtual_flow_service.py
git commit -m "feat: add outsource receipt company confirm virtual flows"
```

---

### Task 7: Frontend API And Page Integration

**Files:**
- Create: `ruoyi-fastapi-frontend/src/api/purchase/deliveryPlan.js`
- Modify: `ruoyi-fastapi-frontend/src/api/supplier/delivery.js`
- Create: `ruoyi-fastapi-frontend/tests/purchase-delivery-plan-page.test.mjs`
- Create: `ruoyi-fastapi-frontend/tests/supplier-delivery-plan-page.test.mjs`
- Create: `ruoyi-fastapi-frontend/src/views/purchase/deliveryPlan/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`

- [ ] **Step 1: Write frontend API/page source tests**

Create `ruoyi-fastapi-frontend/tests/purchase-delivery-plan-page.test.mjs`:

```javascript
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("purchase delivery plan api exposes split receipt and company confirm endpoints", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/api/purchase/deliveryPlan.js"),
    "utf8",
  );

  assert.match(source, /\/purchase\/delivery-plan\/list/);
  assert.match(source, /\/purchase\/delivery-plan\/split/);
  assert.match(source, /\/purchase\/delivery-plan\/processor-receipt/);
  assert.match(source, /\/purchase\/delivery-plan\/company-confirm/);
});

test("purchase delivery plan page contains virtual price fields", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/deliveryPlan/index.vue"),
    "utf8",
  );

  assert.match(source, /purchaseInPrice/);
  assert.match(source, /outsourceOutPrice/);
  assert.match(source, /priceDiffReason/);
  assert.match(source, /companyConfirm/);
});
```

Create `ruoyi-fastapi-frontend/tests/supplier-delivery-plan-page.test.mjs`:

```javascript
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("supplier delivery api exposes available delivery plans", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/api/supplier/delivery.js"),
    "utf8",
  );

  assert.match(source, /\/supplier\/delivery\/available-plans/);
  assert.match(source, /listSupplierDeliveryAvailablePlans/);
});

test("supplier delivery page uses delivery plan destination fields", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue"),
    "utf8",
  );

  assert.match(source, /availablePlanList/);
  assert.match(source, /addressSnapshot/);
  assert.match(source, /receiveMode/);
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
cd ruoyi-fastapi-frontend
node --test tests/purchase-delivery-plan-page.test.mjs tests/supplier-delivery-plan-page.test.mjs
```

Expected: FAIL because files/functions do not exist.

- [ ] **Step 3: Add company-side API**

Create `ruoyi-fastapi-frontend/src/api/purchase/deliveryPlan.js`:

```javascript
import request from '@/utils/request'

export function listPurchaseDeliveryPlan(query) {
  return request({
    url: '/purchase/delivery-plan/list',
    method: 'get',
    params: query
  })
}

export function splitPurchaseDeliveryPlan(data) {
  return request({
    url: '/purchase/delivery-plan/split',
    method: 'post',
    data
  })
}

export function processorReceiptPurchaseDeliveryPlan(data) {
  return request({
    url: '/purchase/delivery-plan/processor-receipt',
    method: 'post',
    data
  })
}

export function companyConfirmPurchaseDeliveryPlan(data) {
  return request({
    url: '/purchase/delivery-plan/company-confirm',
    method: 'post',
    data
  })
}
```

- [ ] **Step 4: Add supplier API**

Append to `ruoyi-fastapi-frontend/src/api/supplier/delivery.js`:

```javascript
export function listSupplierDeliveryAvailablePlans(query) {
  return request({
    url: '/supplier/delivery/available-plans',
    method: 'get',
    params: query
  })
}
```

- [ ] **Step 5: Create company delivery plan page**

Create `ruoyi-fastapi-frontend/src/views/purchase/deliveryPlan/index.vue`:

```vue
<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" label-width="88px">
      <el-form-item label="订单号">
        <el-input v-model="queryParams.purchaseOrderNo" clearable placeholder="采购订单号" @keyup.enter="getList" />
      </el-form-item>
      <el-form-item label="收货方式">
        <el-select v-model="queryParams.receiveMode" clearable placeholder="全部" style="width: 180px">
          <el-option label="本场收货" value="company_warehouse" />
          <el-option label="直送委外" value="direct_to_outsource" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="getList">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="planList">
      <el-table-column label="计划号" prop="planNo" min-width="150" />
      <el-table-column label="物料" prop="materialName" min-width="160" />
      <el-table-column label="数量" prop="plannedQuantity" width="100" />
      <el-table-column label="收货方式" prop="receiveMode" width="120">
        <template #default="{ row }">{{ receiveModeLabel(row.receiveMode) }}</template>
      </el-table-column>
      <el-table-column label="收货点/委外商" min-width="180">
        <template #default="{ row }">{{ row.receiveSiteName || row.receiverPartnerName || '-' }}</template>
      </el-table-column>
      <el-table-column label="地址" prop="addressSnapshot" min-width="220" />
      <el-table-column label="状态" prop="status" width="140" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'company_pending_confirm'" link type="primary" @click="openCompanyConfirm(row)">
            公司复核
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />

    <el-dialog title="本公司复核" v-model="companyConfirm.open" width="560px" append-to-body>
      <el-form :model="companyConfirm.form" label-width="130px">
        <el-form-item label="确认数量">
          <el-input-number v-model="companyConfirm.form.confirmedQuantity" :min="0" :precision="3" />
        </el-form-item>
        <el-form-item label="采购入库单价">
          <el-input-number v-model="companyConfirm.form.purchaseInPrice" :min="0" :precision="4" />
        </el-form-item>
        <el-form-item label="委外出库单价">
          <el-input-number v-model="companyConfirm.form.outsourceOutPrice" :min="0" :precision="4" />
        </el-form-item>
        <el-form-item label="价差原因">
          <el-input v-model="companyConfirm.form.priceDiffReason" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="companyConfirm.open = false">取消</el-button>
        <el-button type="primary" @click="submitCompanyConfirm">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { companyConfirmPurchaseDeliveryPlan, listPurchaseDeliveryPlan } from '@/api/purchase/deliveryPlan'

const loading = ref(false)
const total = ref(0)
const planList = ref([])
const queryParams = reactive({
  pageNum: 1,
  pageSize: 10,
  purchaseOrderNo: null,
  receiveMode: null
})

const companyConfirm = reactive({
  open: false,
  row: null,
  form: {
    deliveryPlanId: null,
    receiptId: null,
    confirmedQuantity: 0,
    qualifiedQuantity: 0,
    purchaseInPrice: 0,
    outsourceOutPrice: 0,
    priceDiffReason: '',
    createVirtualFlows: true
  }
})

function receiveModeLabel(value) {
  return value === 'direct_to_outsource' ? '直送委外' : '本场收货'
}

function getList() {
  loading.value = true
  listPurchaseDeliveryPlan(queryParams).then(response => {
    planList.value = response.rows || response.data?.rows || []
    total.value = response.total || response.data?.total || 0
  }).finally(() => {
    loading.value = false
  })
}

function resetQuery() {
  queryParams.pageNum = 1
  queryParams.purchaseOrderNo = null
  queryParams.receiveMode = null
  getList()
}

function openCompanyConfirm(row) {
  companyConfirm.row = row
  companyConfirm.form.deliveryPlanId = row.id
  companyConfirm.form.receiptId = row.receiptId
  companyConfirm.form.confirmedQuantity = row.receivedQuantity || row.plannedQuantity || 0
  companyConfirm.form.qualifiedQuantity = row.receivedQuantity || row.plannedQuantity || 0
  companyConfirm.form.purchaseInPrice = row.purchaseInPrice || 0
  companyConfirm.form.outsourceOutPrice = row.outsourceOutPrice || 0
  companyConfirm.form.priceDiffReason = ''
  companyConfirm.open = true
}

function submitCompanyConfirm() {
  companyConfirmPurchaseDeliveryPlan(companyConfirm.form).then(() => {
    companyConfirm.open = false
    getList()
  })
}

getList()
</script>
```

- [ ] **Step 6: Update supplier delivery page**

Modify `ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue` so the delivery creation dialog loads plans:

```javascript
import { listSupplierDeliveryAvailablePlans } from '@/api/supplier/delivery'

const availablePlanList = ref([])

function loadAvailablePlanList() {
  return listSupplierDeliveryAvailablePlans({ pageNum: 1, pageSize: 200 }).then(response => {
    availablePlanList.value = response.rows || []
  })
}
```

In the dialog table or select, render these fields:

```vue
<el-table :data="availablePlanList">
  <el-table-column label="计划号" prop="planNo" />
  <el-table-column label="物料" prop="materialName" />
  <el-table-column label="收货方式" prop="receiveMode" />
  <el-table-column label="收货点/委外商" prop="receiverPartnerName" />
  <el-table-column label="地址" prop="addressSnapshot" />
</el-table>
```

Call `loadAvailablePlanList()` before opening the add delivery dialog.

- [ ] **Step 7: Add order page entry**

Modify `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue` to add a delivery plan action on order detail rows:

```vue
<el-button link type="primary" @click="openDeliveryPlan(row)">送货计划</el-button>
```

Add method:

```javascript
function openDeliveryPlan(row) {
  proxy.$router.push({
    path: '/purchase/deliveryPlan',
    query: {
      orderId: row.orderId || row.purchaseOrderId,
      orderDetailId: row.id
    }
  })
}
```

- [ ] **Step 8: Run frontend tests**

Run:

```powershell
cd ruoyi-fastapi-frontend
node --test tests/purchase-delivery-plan-page.test.mjs tests/supplier-delivery-plan-page.test.mjs
```

Expected: PASS.

- [ ] **Step 9: Commit**

```powershell
git add ruoyi-fastapi-frontend/src/api/purchase/deliveryPlan.js ruoyi-fastapi-frontend/src/api/supplier/delivery.js ruoyi-fastapi-frontend/src/views/purchase/deliveryPlan/index.vue ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue ruoyi-fastapi-frontend/src/views/purchase/order/index.vue ruoyi-fastapi-frontend/tests/purchase-delivery-plan-page.test.mjs ruoyi-fastapi-frontend/tests/supplier-delivery-plan-page.test.mjs
git commit -m "feat: add purchase delivery plan frontend"
```

---

### Task 8: Supplier Shipment Status Update

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`

- [ ] **Step 1: Add failing test for supplier shipment status update**

Append to `PurchaseDeliveryPlanServiceAsyncTestCase` in `ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py`:

```python
    async def test_supplier_ship_plan_updates_quantity_and_status(self):
        plan = SimpleNamespace(
            id=12,
            supplier_id=88,
            planned_quantity=Decimal('7'),
            shipped_quantity=Decimal('0'),
            status='pending_ship',
        )

        with (
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanDao.get_by_id', AsyncMock(return_value=plan)),
            patch('module_admin.service.purchase_delivery_plan_service.PurchaseDeliveryPlanDao.edit_plan', AsyncMock()) as edit_plan,
        ):
            await PurchaseDeliveryPlanService.supplier_ship_plan_services(
                db=SimpleNamespace(commit=AsyncMock()),
                plan_id=12,
                supplier_id=88,
                shipped_quantity=Decimal('7'),
                operator_id=9,
                logistics_no='SF001',
                remark='发往委外商',
            )

        payload = edit_plan.await_args.args[1]
        self.assertEqual(payload['id'], 12)
        self.assertEqual(payload['shipped_quantity'], Decimal('7'))
        self.assertEqual(payload['status'], 'supplier_shipped')
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service.PurchaseDeliveryPlanServiceAsyncTestCase.test_supplier_ship_plan_updates_quantity_and_status -v
```

Expected: FAIL because `supplier_ship_plan_services` does not exist.

- [ ] **Step 3: Implement supplier shipment status update**

Add to `PurchaseDeliveryPlanService`:

```python
    @classmethod
    async def supplier_ship_plan_services(
        cls,
        db: AsyncSession,
        *,
        plan_id: int,
        supplier_id: int,
        shipped_quantity: Decimal,
        operator_id: int | None,
        logistics_no: str | None = None,
        remark: str | None = None,
    ) -> None:
        plan = await PurchaseDeliveryPlanDao.get_by_id(db, int(plan_id))
        if not plan:
            raise ValueError('送货计划不存在')
        if int(plan.supplier_id or 0) != int(supplier_id):
            raise ValueError('供应商无权操作该送货计划')
        if plan.status != cls.PENDING_SHIP:
            raise ValueError('只有待发货送货计划允许供应商发货')
        ship_qty = cls._to_decimal(shipped_quantity)
        if ship_qty <= 0:
            raise ValueError('发货数量必须大于0')
        if ship_qty > cls._to_decimal(plan.planned_quantity):
            raise ValueError('发货数量不能超过计划数量')
        await PurchaseDeliveryPlanDao.edit_plan(
            db,
            {
                'id': plan.id,
                'shipped_quantity': ship_qty,
                'status': cls.SUPPLIER_SHIPPED,
                'remark': remark or getattr(plan, 'remark', None),
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()
```

The existing supplier delivery creation flow can call this method after it creates the shipment row for a selected delivery plan.

- [ ] **Step 4: Run tests**

Run:

```powershell
python -m unittest ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py
git commit -m "feat: update delivery plan status on supplier shipment"
```

---

### Task 9: Final Integration Verification

**Files:**
- Modify if needed based on failures from verification.

- [ ] **Step 1: Run backend focused tests**

Run:

```powershell
python -m unittest `
  ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_sql `
  ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_service `
  ruoyi-fastapi-backend.tests.test_purchase_delivery_plan_virtual_flow_service `
  ruoyi-fastapi-backend.tests.test_purchase_supplier_delivery_service `
  ruoyi-fastapi-backend.tests.test_purchase_order_service -v
```

Expected: PASS.

- [ ] **Step 2: Run frontend focused tests**

Run:

```powershell
cd ruoyi-fastapi-frontend
node --test tests/purchase-delivery-plan-page.test.mjs tests/supplier-delivery-plan-page.test.mjs
```

Expected: PASS.

- [ ] **Step 3: Run production frontend build**

Run:

```powershell
cd ruoyi-fastapi-frontend
cmd /c npm run build:prod
```

Expected: build completes without Vue compile errors.

- [ ] **Step 4: Manual database smoke path**

Apply SQL to a development database, then run this business path:

```text
1. Create or select a confirmed purchase order detail with quantity 10.
2. Split it into two delivery plans: 3 company_warehouse and 7 direct_to_outsource.
3. Log in as supplier and confirm available delivery plans include both rows.
4. Ship the direct_to_outsource plan.
5. Confirm outsource receipt quantity 7.
6. Company confirms quantity 7 with purchase price 12.50 and outsource price 13.20.
7. Verify two purchase_virtual_stock_flow rows:
   - virtual_purchase_inbound amount 87.50
   - virtual_outsource_outbound amount 92.40
8. Verify direct-to-outsource virtual flows are not visible as ordinary inbound allocation stock.
```

- [ ] **Step 5: Commit final fixes**

```powershell
git status --short
git add ruoyi-fastapi-backend/sql/2026-05-25_purchase_delivery_outsource_virtual_stock.sql ruoyi-fastapi-backend/module_admin/entity/do/purchase_delivery_plan_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_delivery_plan_vo.py ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py ruoyi-fastapi-backend/module_admin/service/purchase_delivery_plan_service.py ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py ruoyi-fastapi-backend/module_admin/controller/purchase_delivery_plan_controller.py ruoyi-fastapi-backend/module_admin/controller/supplier_portal_controller.py ruoyi-fastapi-frontend/src/api/purchase/deliveryPlan.js ruoyi-fastapi-frontend/src/api/supplier/delivery.js ruoyi-fastapi-frontend/src/views/purchase/deliveryPlan/index.vue ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue ruoyi-fastapi-frontend/src/views/purchase/order/index.vue ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_sql.py ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_service.py ruoyi-fastapi-backend/tests/test_purchase_delivery_plan_virtual_flow_service.py ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py ruoyi-fastapi-backend/tests/test_purchase_order_service.py ruoyi-fastapi-frontend/tests/purchase-delivery-plan-page.test.mjs ruoyi-fastapi-frontend/tests/supplier-delivery-plan-page.test.mjs
git commit -m "fix: stabilize purchase delivery plan integration"
```

Use the final commit only if verification required changes.

## Self-Review Checklist

- Spec coverage:
  - Delivery split: Task 3.
  - Address snapshots: Task 1 and Task 3.
  - Supplier plan visibility: Task 5 and Task 7.
  - Outsource receipt: Task 6.
  - Company confirmation: Task 6 and Task 7.
  - Separate inbound/outbound prices: Task 2, Task 6, Task 7.
  - Virtual inbound/outbound flows: Task 1 and Task 6.
  - Avoid ordinary stock allocation for direct-to-outsource virtual inbound: Task 8 manual smoke path.

- Placeholder scan:
  - No `TBD`, placeholder table names, or unresolved endpoint paths are intentionally left in this plan.

- Type consistency:
  - Receive modes use `company_warehouse` and `direct_to_outsource`.
  - Virtual flow types use `virtual_purchase_inbound` and `virtual_outsource_outbound`.
  - Price fields use `purchase_in_price`, `purchase_in_amount`, `outsource_out_price`, `outsource_out_amount`, `price_diff_amount`, and `price_diff_reason`.
