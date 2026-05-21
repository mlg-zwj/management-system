# 供应商拒单局部转单 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 供应商拒单后，只把拒单订单明细转入待转单池，采购确认后优先转给原候选池下一家供应商，并保留原订单、原分组和其它正常订单历史。

**Architecture:** 拒单动作仍发生在供应商门户订单接口，但拒单后由独立的 `PurchaseRejectTransferService` 创建待转单任务。采购端在订单/跟单入口处理拒单任务，选择备选供应商后生成新的补充拆单组和采购订单，原订单保持 `supplier_confirm_status = 2`，不删除、不覆盖。

**Tech Stack:** FastAPI, SQLAlchemy async, PostgreSQL, Vue 3, Element Plus, existing RuoYi permission and test patterns.

---

## 1. 业务口径

本方案固化以下口径：

1. 采购决策页负责定商和生成采购订单。
2. 供应商门户负责接单或拒单。
3. 供应商拒单后，系统不重算整模、不重算整组、不影响其它供应商已确认、已下单、已接单的物料。
4. 被拒订单的订单明细进入待转单池。
5. 待转单池优先读取原拆单组的组级候选供应商，排除已拒单供应商，取下一顺位供应商。
6. 采购确认转单后生成新的补充分组和新的采购订单；原订单保留为已拒单历史。

示例：

```text
订单 PO-A：供应商 A，零件 1、2、3，已接单
订单 PO-B：供应商 B，零件 4、5、6，供应商拒单
订单 PO-C：供应商 C，零件 7、8、9，待发货

处理结果：
PO-A 不动
PO-C 不动
PO-B 保留为已拒单
零件 4、5、6 进入待转单池
采购确认后生成 PO-D 给备选供应商 D
```

## 2. 文件结构

新增和修改文件如下：

- Create: `management-system/ruoyi-fastapi-backend/sql/2026-05-14_purchase_supplier_reject_transfer.sql`
  - 新增拒单转单任务表、任务明细表。
  - 给拆单组增加转单来源字段，用于补充分组追溯。
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py`
  - 增加转单来源字段 ORM 映射。
- Create: `management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_reject_transfer_do.py`
  - 定义拒单转单任务和任务明细 ORM。
- Create: `management-system/ruoyi-fastapi-backend/module_admin/entity/vo/purchase_reject_transfer_vo.py`
  - 定义列表查询、转单确认、结果返回模型。
- Create: `management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_reject_transfer_dao.py`
  - 封装任务、明细、候选供应商查询和状态更新。
- Create: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_reject_transfer_service.py`
  - 创建待转单任务、推荐下一候选、确认转单生成补充分组和采购订单。
- Create: `management-system/ruoyi-fastapi-backend/module_admin/controller/purchase_reject_transfer_controller.py`
  - 采购端查询和处理拒单转单。
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
  - 供应商拒单成功后调用拒单转单服务。
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
  - 增加按订单查原拆单组、创建补充分组的 DAO 方法。
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_status_registry.py`
  - 增加拒单待转单状态标签。
- Create: `management-system/ruoyi-fastapi-frontend/src/api/purchase/rejectTransfer.js`
  - 封装采购端拒单转单 API。
- Modify: `management-system/ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
  - 采购订单页显示已拒单订单的“处理拒单”入口。
- Modify: `management-system/ruoyi-fastapi-frontend/src/views/supplier/order/index.vue`
  - 供应商拒单弹窗要求填写原因。
- Create: `management-system/ruoyi-fastapi-backend/tests/test_purchase_reject_transfer_service.py`
  - 覆盖拒单建任务、只处理拒单明细、转备选生成新订单。
- Modify: `management-system/ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`
  - 覆盖供应商拒单触发转单任务。
- Create: `management-system/ruoyi-fastapi-frontend/tests/purchase-reject-transfer-page.test.mjs`
  - 覆盖采购订单页拒单处理入口和 API 调用。

## 3. 状态和数据设计

### 3.1 状态定义

拒单转单任务状态：

```text
pending_transfer   待转单
ordered            已转单下单
manual_required    无可用备选，待人工处理
closed             人工关闭
```

候选供应商状态沿用 `purchase_request_group_supplier_candidate.status`：

```text
selected    原最终供应商
rejected    拒单供应商或人工排除供应商
pending     可用候选
disabled    不可用候选
```

### 3.2 数据库迁移

在 `management-system/ruoyi-fastapi-backend/sql/2026-05-14_purchase_supplier_reject_transfer.sql` 写入：

```sql
ALTER TABLE public.purchase_request_split_group
  ADD COLUMN IF NOT EXISTS source_group_id int8,
  ADD COLUMN IF NOT EXISTS source_order_id int8,
  ADD COLUMN IF NOT EXISTS source_order_no varchar(100),
  ADD COLUMN IF NOT EXISTS transfer_from_supplier_id int8,
  ADD COLUMN IF NOT EXISTS transfer_from_supplier_name varchar(200),
  ADD COLUMN IF NOT EXISTS transfer_reason varchar(500);

COMMENT ON COLUMN public.purchase_request_split_group.source_group_id IS '转单来源拆单组ID';
COMMENT ON COLUMN public.purchase_request_split_group.source_order_id IS '转单来源采购订单ID';
COMMENT ON COLUMN public.purchase_request_split_group.source_order_no IS '转单来源采购订单号';
COMMENT ON COLUMN public.purchase_request_split_group.transfer_from_supplier_id IS '转单来源供应商ID';
COMMENT ON COLUMN public.purchase_request_split_group.transfer_from_supplier_name IS '转单来源供应商名称';
COMMENT ON COLUMN public.purchase_request_split_group.transfer_reason IS '转单原因';

CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task (
  id bigserial PRIMARY KEY,
  source_group_id int8,
  source_group_no varchar(100),
  source_order_id int8 NOT NULL,
  source_order_no varchar(100),
  request_id int8,
  request_no varchar(100),
  rejected_supplier_id int8,
  rejected_supplier_name varchar(200),
  reject_reason varchar(500),
  status varchar(50) NOT NULL DEFAULT 'pending_transfer',
  recommended_supplier_id int8,
  recommended_supplier_name varchar(200),
  target_group_id int8,
  target_group_no varchar(100),
  target_order_id int8,
  target_order_no varchar(100),
  handled_by int8,
  handled_by_name varchar(100),
  handled_at timestamp(6),
  remark varchar(500),
  created_by int8,
  created_at timestamp(6) DEFAULT now(),
  updated_by int8,
  updated_at timestamp(6),
  is_deleted int2 DEFAULT 0
);

CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task_detail (
  id bigserial PRIMARY KEY,
  task_id int8 NOT NULL,
  source_order_detail_id int8 NOT NULL,
  request_detail_id int8,
  source_group_detail_id int8,
  material_no varchar(100),
  material_name varchar(200),
  specification varchar(500),
  part_name varchar(200),
  transfer_quantity numeric(18, 3) DEFAULT 0,
  unit_price numeric(18, 4),
  total_price numeric(18, 2),
  target_group_detail_id int8,
  target_order_detail_id int8,
  created_at timestamp(6) DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_purchase_reject_transfer_source_order
  ON public.purchase_reject_transfer_task(source_order_id);

CREATE INDEX IF NOT EXISTS idx_purchase_reject_transfer_status
  ON public.purchase_reject_transfer_task(status);

CREATE INDEX IF NOT EXISTS idx_purchase_reject_transfer_detail_task
  ON public.purchase_reject_transfer_task_detail(task_id);

COMMENT ON TABLE public.purchase_reject_transfer_task IS '供应商拒单转单任务';
COMMENT ON TABLE public.purchase_reject_transfer_task_detail IS '供应商拒单转单任务明细';
```

## 4. Implementation Tasks

### Task 1: Add Database and ORM Foundation

**Files:**
- Create: `management-system/ruoyi-fastapi-backend/sql/2026-05-14_purchase_supplier_reject_transfer.sql`
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py`
- Create: `management-system/ruoyi-fastapi-backend/module_admin/entity/do/purchase_reject_transfer_do.py`
- Create: `management-system/ruoyi-fastapi-backend/tests/test_purchase_reject_transfer_sql.py`

- [ ] **Step 1: Write SQL regression test**

Create `tests/test_purchase_reject_transfer_sql.py`:

```python
from pathlib import Path


def test_purchase_reject_transfer_sql_creates_task_tables():
    content = Path("sql/2026-05-14_purchase_supplier_reject_transfer.sql").read_text(encoding="utf-8")

    assert "CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task" in content
    assert "CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task_detail" in content
    assert "ALTER TABLE public.purchase_request_split_group" in content
    assert "source_group_id" in content
    assert "transfer_from_supplier_id" in content
    assert "pending_transfer" in content
```

- [ ] **Step 2: Run SQL test and verify failure**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_reject_transfer_sql.py -q
```

Expected: fail because SQL file does not exist.

- [ ] **Step 3: Add SQL migration**

Create `sql/2026-05-14_purchase_supplier_reject_transfer.sql` with the SQL from section 3.2.

- [ ] **Step 4: Add ORM fields to split group**

In `purchase_request_split_group_do.py`, add columns to `PurchaseRequestSplitGroup`:

```python
source_group_id = Column(BigInteger, nullable=True, comment='Source split group ID for transfer')
source_order_id = Column(BigInteger, nullable=True, comment='Source purchase order ID for transfer')
source_order_no = Column(String(100), nullable=True, comment='Source purchase order no for transfer')
transfer_from_supplier_id = Column(BigInteger, nullable=True, comment='Rejected supplier ID')
transfer_from_supplier_name = Column(String(200), nullable=True, comment='Rejected supplier name')
transfer_reason = Column(String(500), nullable=True, comment='Transfer reason')
```

- [ ] **Step 5: Add reject transfer ORM**

Create `purchase_reject_transfer_do.py`:

```python
from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class PurchaseRejectTransferTask(Base):
    __tablename__ = 'purchase_reject_transfer_task'
    __table_args__ = {'comment': 'Supplier reject transfer task'}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source_group_id = Column(BigInteger, nullable=True)
    source_group_no = Column(String(100), nullable=True)
    source_order_id = Column(BigInteger, nullable=False)
    source_order_no = Column(String(100), nullable=True)
    request_id = Column(BigInteger, nullable=True)
    request_no = Column(String(100), nullable=True)
    rejected_supplier_id = Column(BigInteger, nullable=True)
    rejected_supplier_name = Column(String(200), nullable=True)
    reject_reason = Column(String(500), nullable=True)
    status = Column(String(50), nullable=False, default='pending_transfer')
    recommended_supplier_id = Column(BigInteger, nullable=True)
    recommended_supplier_name = Column(String(200), nullable=True)
    target_group_id = Column(BigInteger, nullable=True)
    target_group_no = Column(String(100), nullable=True)
    target_order_id = Column(BigInteger, nullable=True)
    target_order_no = Column(String(100), nullable=True)
    handled_by = Column(BigInteger, nullable=True)
    handled_by_name = Column(String(100), nullable=True)
    handled_at = Column(DateTime, nullable=True)
    remark = Column(String(500), nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_by = Column(BigInteger, nullable=True)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=True, default=0)


class PurchaseRejectTransferTaskDetail(Base):
    __tablename__ = 'purchase_reject_transfer_task_detail'
    __table_args__ = {'comment': 'Supplier reject transfer task detail'}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    task_id = Column(BigInteger, nullable=False)
    source_order_detail_id = Column(BigInteger, nullable=False)
    request_detail_id = Column(BigInteger, nullable=True)
    source_group_detail_id = Column(BigInteger, nullable=True)
    material_no = Column(String(100), nullable=True)
    material_name = Column(String(200), nullable=True)
    specification = Column(String(500), nullable=True)
    part_name = Column(String(200), nullable=True)
    transfer_quantity = Column(Numeric(18, 3), nullable=True, default=0)
    unit_price = Column(Numeric(18, 4), nullable=True)
    total_price = Column(Numeric(18, 2), nullable=True)
    target_group_detail_id = Column(BigInteger, nullable=True)
    target_order_detail_id = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
```

- [ ] **Step 6: Run SQL test**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_reject_transfer_sql.py -q
```

Expected: pass.

### Task 2: Add DAO and VO Layer

**Files:**
- Create: `management-system/ruoyi-fastapi-backend/module_admin/entity/vo/purchase_reject_transfer_vo.py`
- Create: `management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_reject_transfer_dao.py`
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- Create: `management-system/ruoyi-fastapi-backend/tests/test_purchase_reject_transfer_dao.py`

- [ ] **Step 1: Write DAO tests**

Create tests that assert:

```python
def test_transfer_query_model_allows_status_filter():
    model = PurchaseRejectTransferTaskPageQueryModel(status="pending_transfer")
    assert model.status == "pending_transfer"


def test_transfer_confirm_model_requires_supplier_or_manual_mode():
    model = PurchaseRejectTransferConfirmModel(task_id=1, supplier_id=22, remark="转备选")
    assert model.task_id == 1
    assert model.supplier_id == 22
```

- [ ] **Step 2: Add VO models**

Create `purchase_reject_transfer_vo.py`:

```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseRejectTransferTaskPageQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1)
    page_size: int = Field(default=10)
    status: str | None = Field(default=None)
    source_order_no: str | None = Field(default=None)
    rejected_supplier_id: int | None = Field(default=None)


class PurchaseRejectTransferCandidateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    supplier_id: int
    supplier_name: str | None = None
    rank_no: int | None = None
    price: float | None = None
    match_reason: str | None = None


class PurchaseRejectTransferDetailModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    source_order_detail_id: int
    request_detail_id: int | None = None
    material_no: str | None = None
    material_name: str | None = None
    specification: str | None = None
    part_name: str | None = None
    transfer_quantity: float = 0


class PurchaseRejectTransferTaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int
    source_group_id: int | None = None
    source_order_id: int
    source_order_no: str | None = None
    request_id: int | None = None
    request_no: str | None = None
    rejected_supplier_id: int | None = None
    rejected_supplier_name: str | None = None
    reject_reason: str | None = None
    status: str
    recommended_supplier_id: int | None = None
    recommended_supplier_name: str | None = None
    target_order_id: int | None = None
    target_order_no: str | None = None
    created_at: datetime | None = None
    details: list[PurchaseRejectTransferDetailModel] = Field(default_factory=list)
    candidates: list[PurchaseRejectTransferCandidateModel] = Field(default_factory=list)


class PurchaseRejectTransferConfirmModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int
    supplier_id: int
    delivery_date: datetime | None = None
    remark: str | None = None
```

- [ ] **Step 3: Add DAO methods**

Create `purchase_reject_transfer_dao.py` with methods:

```python
class PurchaseRejectTransferDao:
    async def add_task(db, payload: dict) -> PurchaseRejectTransferTask: ...
    async def add_task_detail(db, payload: dict) -> PurchaseRejectTransferTaskDetail: ...
    async def get_task_by_id(db, task_id: int) -> PurchaseRejectTransferTask | None: ...
    async def list_task_details(db, task_id: int) -> list[PurchaseRejectTransferTaskDetail]: ...
    async def update_task(db, task_id: int, payload: dict) -> None: ...
    async def get_open_task_by_source_order(db, order_id: int) -> PurchaseRejectTransferTask | None: ...
    async def list_next_candidates(db, split_group_id: int, rejected_supplier_id: int) -> list[PurchaseRequestGroupSupplierCandidate]: ...
```

Implementation rule for `list_next_candidates`:

```python
select(PurchaseRequestGroupSupplierCandidate)
.where(
    PurchaseRequestGroupSupplierCandidate.split_group_id == split_group_id,
    PurchaseRequestGroupSupplierCandidate.partner_id != rejected_supplier_id,
    PurchaseRequestGroupSupplierCandidate.status.in_(["pending", "selected"]),
)
.order_by(PurchaseRequestGroupSupplierCandidate.rank_no.asc(), PurchaseRequestGroupSupplierCandidate.total_score.desc())
```

- [ ] **Step 4: Add split group DAO helpers**

In `PurchaseRequestSplitGroupDao`, add:

```python
async def get_group_by_order_id(db: AsyncSession, order_id: int) -> PurchaseRequestSplitGroup | None:
    row = await db.execute(
        select(PurchaseRequestSplitGroup).where(
            PurchaseRequestSplitGroup.order_id == int(order_id),
            PurchaseRequestSplitGroup.is_deleted == 0,
        )
    )
    return row.scalars().first()
```

Also add a helper to create a transfer split group using an explicit payload, reusing the insert shape from `replace_request_groups`.

- [ ] **Step 5: Run DAO tests**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_reject_transfer_dao.py -q
```

Expected: pass.

### Task 3: Create Reject Transfer Service

**Files:**
- Create: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_reject_transfer_service.py`
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_status_registry.py`
- Create: `management-system/ruoyi-fastapi-backend/tests/test_purchase_reject_transfer_service.py`

- [ ] **Step 1: Write service tests**

Test cases:

```python
async def test_create_task_from_rejected_order_records_only_rejected_order_details():
    # Given original order B has details 4,5,6 and unrelated order A has details 1,2,3
    # When order B is rejected
    # Then transfer task details contain only details 4,5,6
    assert [item.source_order_detail_id for item in task_details] == [4, 5, 6]


async def test_create_task_recommends_next_candidate_and_excludes_rejected_supplier():
    # Given supplier B rejected and group candidates are B rank 1, D rank 2
    # Then recommended supplier is D
    assert task.recommended_supplier_id == 40


async def test_confirm_transfer_keeps_source_order_and_creates_target_order():
    # Given task from rejected order PO-B
    # When buyer confirms supplier D
    # Then source order remains rejected and target order is created
    assert source_order["supplier_confirm_status"] == 2
    assert result.orders[0].supplier_id == 40
```

- [ ] **Step 2: Implement `create_task_from_rejected_order`**

Core logic:

```python
class PurchaseRejectTransferService:
    @classmethod
    async def create_task_from_rejected_order(
        cls,
        db: AsyncSession,
        *,
        order_id: int,
        reject_reason: str | None,
        operator_id: int | None,
        operator_name: str | None,
    ) -> PurchaseRejectTransferTask:
        existing = await PurchaseRejectTransferDao.get_open_task_by_source_order(db, order_id)
        if existing:
            return existing

        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        if not purchase_order:
            raise ValueError("采购订单不存在")

        source_group = await PurchaseRequestSplitGroupDao.get_group_by_order_id(db, order_id)
        order_details = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
        rejected_supplier_id = int(purchase_order.get("partner_id")) if purchase_order.get("partner_id") is not None else None
        candidates = []
        if source_group and rejected_supplier_id is not None:
            candidates = await PurchaseRejectTransferDao.list_next_candidates(db, int(source_group.id), rejected_supplier_id)
        recommended = candidates[0] if candidates else None
        status = "pending_transfer" if recommended else "manual_required"

        task = await PurchaseRejectTransferDao.add_task(db, {
            "source_group_id": int(source_group.id) if source_group else None,
            "source_group_no": getattr(source_group, "group_no", None) if source_group else None,
            "source_order_id": int(order_id),
            "source_order_no": purchase_order.get("order_no"),
            "request_id": purchase_order.get("request_id"),
            "request_no": purchase_order.get("request_no"),
            "rejected_supplier_id": rejected_supplier_id,
            "rejected_supplier_name": purchase_order.get("partner_name"),
            "reject_reason": reject_reason,
            "status": status,
            "recommended_supplier_id": getattr(recommended, "partner_id", None),
            "recommended_supplier_name": getattr(recommended, "partner_name", None),
            "created_by": operator_id,
            "created_at": datetime.now(),
        })
        for detail in order_details:
            await PurchaseRejectTransferDao.add_task_detail(db, {
                "task_id": int(task.id),
                "source_order_detail_id": int(detail.id),
                "request_detail_id": getattr(detail, "request_detail_id", None),
                "material_no": getattr(detail, "material_no", None),
                "material_name": getattr(detail, "material_name", None),
                "specification": getattr(detail, "specification", None),
                "part_name": getattr(detail, "part_name", None),
                "transfer_quantity": float(getattr(detail, "quantity", 0) or 0),
                "unit_price": float(getattr(detail, "unit_price", 0) or 0),
                "total_price": float(getattr(detail, "total_price", 0) or 0),
            })
        return task
```

- [ ] **Step 3: Implement `confirm_transfer`**

Rules:

1. Task must be `pending_transfer` or `manual_required`.
2. Selected supplier cannot equal rejected supplier.
3. Selected supplier must exist in original group candidates unless operator has manual override permission.
4. Create a new split group containing only task details.
5. New group status is `decision_confirmed`.
6. Call `PurchaseDecisionService.create_purchase_order_from_group_services`.
7. Update task to `ordered`.
8. Mark rejected candidate status as `rejected`.

- [ ] **Step 4: Add status labels**

In `purchase_status_registry.py`, add labels for:

```python
GROUP_STATUS_SUPPLIER_REJECTED = "supplier_rejected"
GROUP_STATUS_PENDING_TRANSFER = "pending_transfer"
```

- [ ] **Step 5: Run service tests**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_reject_transfer_service.py -q
```

Expected: pass.

### Task 4: Wire Supplier Reject to Transfer Task Creation

**Files:**
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- Modify: `management-system/ruoyi-fastapi-backend/tests/test_purchase_supplier_delivery_service.py`

- [ ] **Step 1: Add failing test**

Add a test asserting reject calls transfer service:

```python
async def test_supplier_reject_creates_reject_transfer_task():
    with patch(
        "module_admin.service.purchase_supplier_delivery_service.PurchaseRejectTransferService.create_task_from_rejected_order",
        new_callable=AsyncMock,
    ) as create_task:
        await PurchaseSupplierDeliveryService.reject_supplier_order_services(
            db, 200, 88, SupplierOrderConfirmModel(remark="产能不足"), 9, "供应商用户"
        )
        create_task.assert_awaited_once()
```

- [ ] **Step 2: Import service**

In `purchase_supplier_delivery_service.py`:

```python
from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService
```

- [ ] **Step 3: Call service after order reject update**

Inside `reject_supplier_order_services`, after `PurchaseOrderDao.edit_purchase_order_dao(...)`:

```python
await PurchaseRejectTransferService.create_task_from_rejected_order(
    db,
    order_id=order_id,
    reject_reason=confirm_info.remark,
    operator_id=user_id,
    operator_name=user_name,
)
```

Keep a single `await db.commit()` after both operations so the order reject and transfer task commit atomically.

- [ ] **Step 4: Run supplier service tests**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_supplier_delivery_service.py tests/test_purchase_reject_transfer_service.py -q
```

Expected: pass.

### Task 5: Add Purchase-Side API

**Files:**
- Create: `management-system/ruoyi-fastapi-backend/module_admin/controller/purchase_reject_transfer_controller.py`
- Modify: router registration if this project requires explicit controller imports in app startup
- Create: `management-system/ruoyi-fastapi-backend/tests/test_purchase_reject_transfer_controller.py`

- [ ] **Step 1: Add controller tests**

Test the route metadata and service invocation for:

```text
GET /purchase/reject-transfer/list
GET /purchase/reject-transfer/{task_id}
POST /purchase/reject-transfer/{task_id}/confirm
```

- [ ] **Step 2: Create controller**

Create `purchase_reject_transfer_controller.py`:

```python
from typing import Annotated

from fastapi import Path, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.purchase_reject_transfer_vo import (
    PurchaseRejectTransferConfirmModel,
    PurchaseRejectTransferTaskModel,
    PurchaseRejectTransferTaskPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService
from utils.response_util import ResponseUtil

purchase_reject_transfer_controller = APIRouterPro(
    prefix="/purchase/reject-transfer",
    order_num=22,
    tags=["Purchase Management - Reject Transfer"],
    dependencies=[PreAuthDependency()],
)


@purchase_reject_transfer_controller.get(
    "/list",
    response_model=PageResponseModel[PurchaseRejectTransferTaskModel],
    dependencies=[UserInterfaceAuthDependency("purchase:order:list")],
)
async def list_reject_transfer_tasks(
    request: Request,
    query: Annotated[PurchaseRejectTransferTaskPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseRejectTransferService.list_tasks_services(query_db, query, is_page=True)
    return ResponseUtil.success(model_content=result)


@purchase_reject_transfer_controller.get(
    "/{task_id}",
    response_model=DataResponseModel[PurchaseRejectTransferTaskModel],
    dependencies=[UserInterfaceAuthDependency("purchase:order:list")],
)
async def get_reject_transfer_task(
    request: Request,
    task_id: Annotated[int, Path()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await PurchaseRejectTransferService.get_task_detail_services(query_db, task_id)
    return ResponseUtil.success(data=result)


@purchase_reject_transfer_controller.post(
    "/{task_id}/confirm",
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency("purchase:order:edit")],
)
async def confirm_reject_transfer(
    request: Request,
    task_id: Annotated[int, Path()],
    payload: PurchaseRejectTransferConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    payload.task_id = task_id
    await PurchaseRejectTransferService.confirm_transfer_services(
        query_db,
        payload,
        operator_id=current_user.user.user_id,
        operator_name=current_user.user.nick_name or current_user.user.user_name,
    )
    return ResponseUtil.success(msg="转单成功")
```

- [ ] **Step 3: Run controller tests**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_reject_transfer_controller.py -q
```

Expected: pass.

### Task 6: Add Frontend API and Purchase Order Entry

**Files:**
- Create: `management-system/ruoyi-fastapi-frontend/src/api/purchase/rejectTransfer.js`
- Modify: `management-system/ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
- Create: `management-system/ruoyi-fastapi-frontend/tests/purchase-reject-transfer-page.test.mjs`

- [ ] **Step 1: Add frontend API**

Create `rejectTransfer.js`:

```javascript
import request from "@/utils/request";

export function listRejectTransferTask(query) {
  return request({
    url: "/purchase/reject-transfer/list",
    method: "get",
    params: query,
  });
}

export function getRejectTransferTask(id) {
  return request({
    url: "/purchase/reject-transfer/" + id,
    method: "get",
  });
}

export function confirmRejectTransfer(id, data) {
  return request({
    url: "/purchase/reject-transfer/" + id + "/confirm",
    method: "post",
    data,
  });
}
```

- [ ] **Step 2: Add order page action**

In `purchase/order/index.vue`, add an operation button for rejected supplier orders:

```vue
<el-tooltip v-if="canHandleRejectTransfer(scope.row)" content="处理拒单" placement="top">
  <el-button link type="danger" icon="Switch" @click="openRejectTransfer(scope.row)" v-hasPermi="['purchase:order:edit']" />
</el-tooltip>
```

Add helper:

```javascript
function canHandleRejectTransfer(row = {}) {
  return Number(row?.supplierConfirmStatus ?? row?.supplier_confirm_status ?? 0) === 2;
}
```

- [ ] **Step 3: Add transfer dialog**

Dialog content:

```vue
<el-dialog title="处理供应商拒单" v-model="rejectTransferOpen" width="900px" append-to-body>
  <el-descriptions :column="2" border>
    <el-descriptions-item label="原订单">{{ rejectTransferForm.sourceOrderNo }}</el-descriptions-item>
    <el-descriptions-item label="拒单供应商">{{ rejectTransferForm.rejectedSupplierName }}</el-descriptions-item>
    <el-descriptions-item label="拒单原因">{{ rejectTransferForm.rejectReason || "-" }}</el-descriptions-item>
    <el-descriptions-item label="推荐供应商">{{ rejectTransferForm.recommendedSupplierName || "无可用备选" }}</el-descriptions-item>
  </el-descriptions>
  <el-table :data="rejectTransferForm.details || []" border style="margin-top: 16px">
    <el-table-column label="物料编码" prop="materialNo" width="140" />
    <el-table-column label="物料名称" prop="materialName" min-width="160" />
    <el-table-column label="规格" prop="specification" min-width="160" />
    <el-table-column label="数量" prop="transferQuantity" width="100" />
  </el-table>
  <el-form label-width="110px" style="margin-top: 16px">
    <el-form-item label="转单供应商">
      <el-select v-model="rejectTransferSubmit.supplierId" filterable style="width: 100%">
        <el-option
          v-for="item in rejectTransferForm.candidates || []"
          :key="item.supplierId"
          :label="`${item.rankNo || '-'} / ${item.supplierName}`"
          :value="item.supplierId"
        />
      </el-select>
    </el-form-item>
    <el-form-item label="备注">
      <el-input v-model="rejectTransferSubmit.remark" type="textarea" :rows="2" />
    </el-form-item>
  </el-form>
  <template #footer>
    <el-button type="primary" :disabled="!rejectTransferSubmit.supplierId" @click="submitRejectTransfer">确认转单</el-button>
    <el-button @click="rejectTransferOpen = false">取消</el-button>
  </template>
</el-dialog>
```

- [ ] **Step 4: Add frontend state and methods**

Add imports:

```javascript
import { confirmRejectTransfer, getRejectTransferTask, listRejectTransferTask } from "@/api/purchase/rejectTransfer";
```

Add methods:

```javascript
const rejectTransferOpen = ref(false);
const rejectTransferForm = ref({});
const rejectTransferSubmit = ref({ supplierId: undefined, remark: undefined });

async function openRejectTransfer(row) {
  const listResponse = await listRejectTransferTask({
    pageNum: 1,
    pageSize: 1,
    sourceOrderNo: row.orderNo,
    status: "pending_transfer",
  });
  const task = (listResponse.rows || [])[0];
  if (!task) {
    ElMessage.warning("未找到待转单任务，请刷新后重试");
    return;
  }
  const detailResponse = await getRejectTransferTask(task.id);
  rejectTransferForm.value = detailResponse.data || {};
  rejectTransferSubmit.value = {
    supplierId: rejectTransferForm.value.recommendedSupplierId,
    remark: undefined,
  };
  rejectTransferOpen.value = true;
}

async function submitRejectTransfer() {
  await confirmRejectTransfer(rejectTransferForm.value.id, rejectTransferSubmit.value);
  ElMessage.success("转单成功");
  rejectTransferOpen.value = false;
  getList();
}
```

- [ ] **Step 5: Add frontend tests**

Create `purchase-reject-transfer-page.test.mjs`:

```javascript
import fs from "node:fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("src/views/purchase/order/index.vue", "utf8");
const api = fs.readFileSync("src/api/purchase/rejectTransfer.js", "utf8");

assert.match(page, /处理拒单/);
assert.match(page, /canHandleRejectTransfer/);
assert.match(page, /confirmRejectTransfer/);
assert.match(api, /\/purchase\/reject-transfer\/list/);
assert.match(api, /\/purchase\/reject-transfer\/.*\/confirm/);
```

- [ ] **Step 6: Run frontend tests**

Run:

```bash
cd management-system/ruoyi-fastapi-frontend
node tests/purchase-reject-transfer-page.test.mjs
```

Expected: pass.

### Task 7: Enforce Supplier Reject Reason

**Files:**
- Modify: `management-system/ruoyi-fastapi-frontend/src/views/supplier/order/index.vue`
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py`
- Modify: `management-system/ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`

- [ ] **Step 1: Frontend validation**

In supplier order page `handleReject`, reject empty reason:

```javascript
async function handleReject(row) {
  const { value } = await ElMessageBox.prompt(`请输入拒绝 "${row.orderNo}" 的原因`, "拒绝接单", {
    inputType: "textarea",
    inputValidator: (text) => Boolean(String(text || "").trim()) || "请填写拒单原因",
  });
  await rejectSupplierPurchaseOrder(row.id, { remark: String(value || "").trim() });
  ElMessage.success("已拒绝");
  getList();
}
```

- [ ] **Step 2: Backend validation**

In `reject_supplier_order_services`, before update:

```python
reject_reason = str(confirm_info.remark or "").strip()
if not reject_reason:
    raise ValueError("供应商拒单必须填写原因")
```

Use `reject_reason` for both `supplier_confirm_remark` and transfer task creation.

- [ ] **Step 3: Run relevant tests**

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_supplier_delivery_service.py tests/test_purchase_reject_transfer_service.py -q
cd ../ruoyi-fastapi-frontend
node tests/purchase-reject-transfer-page.test.mjs
```

Expected: pass.

## 5. End-to-End Acceptance

### 5.1 Backend command

Run:

```bash
cd management-system/ruoyi-fastapi-backend
pytest tests/test_purchase_reject_transfer_sql.py tests/test_purchase_reject_transfer_dao.py tests/test_purchase_reject_transfer_service.py tests/test_purchase_supplier_delivery_service.py tests/test_purchase_order_service.py tests/test_purchase_decision_service.py -q
```

Expected: all selected tests pass.

### 5.2 Frontend command

Run:

```bash
cd management-system/ruoyi-fastapi-frontend
node tests/purchase-reject-transfer-page.test.mjs
node tests/purchase-order-page.test.mjs
node tests/purchase-decision-page.test.mjs
```

Expected: all selected tests pass.

### 5.3 Manual acceptance path

Use one采购申请走完整前半段：

```text
拆单分组 -> 采购决策 -> 生成采购订单 -> 采购订单确认 -> 供应商门户拒单 -> 采购订单页处理拒单 -> 转给备选供应商 -> 新订单待接单
```

验收点：

1. 原订单显示已拒单，拒单原因可见。
2. 原订单没有被删除。
3. 原拆单组没有被覆盖。
4. 待转单任务明细只包含原拒单订单的明细。
5. 其它供应商订单状态不变。
6. 转给备选供应商后生成新采购订单。
7. 新采购订单明细数量等于拒单明细数量。
8. 没有可用备选供应商时，任务进入 `manual_required`，采购端不能误生成订单。

## 6. Implementation Notes

1. 默认不做全自动转单下单。供应商拒单后只自动生成待转单任务，采购确认后才生成新订单。
2. 第一期按“整张供应商订单拒单”处理，因为当前供应商门户拒单按钮是订单级。任务明细仍按订单明细落账，为后续支持部分明细拒单保留基础。
3. 不复用原订单号，不修改原订单供应商。新供应商必须生成新采购订单。
4. 原候选池没有备选时，不进入五金缺价重跑；任务状态为 `manual_required`，由采购维护候选或重新决策。
5. 已发货、已收货、已入库订单不允许供应商拒单。若当前代码未拦截，应在 `reject_supplier_order_services` 中增加 `status in (2, 3)` 拦截。

