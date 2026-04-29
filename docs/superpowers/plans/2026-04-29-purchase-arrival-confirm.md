# Purchase Arrival Confirm Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build phase 5 of the purchase flow by separating arrival confirmation from inbound confirmation and making supplier-delivery inbound only consume arrival-confirmed quantities.

**Architecture:** Keep the existing supplier-delivery and material-inbound models, but add a dedicated arrival-confirm domain in between them. Persist arrival confirmations in new header/detail tables, extend supplier-delivery rows with arrival-tracking fields, expose a dedicated `/purchase/arrival-confirm` API/UI pair, and adjust supplier inbound loading so it works from `arrival_confirmed_qty` instead of raw `delivery_qty`.

**Tech Stack:** FastAPI, SQLAlchemy async session, Pydantic models, Vue 3, Element Plus, existing request wrapper, unittest/AsyncMock backend tests

---

### Task 1: Add arrival-confirm persistence and failing backend tests

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_arrival_confirm_do.py`
- Create: `ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_arrival_confirm_dao.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_arrival_confirm_vo.py`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_arrival_confirm_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_delivery_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_supplier_delivery_vo.py`

- [ ] **Step 1: Write failing backend tests for arrival confirmation accumulation**

```python
async def test_confirm_arrival_updates_delivery_arrival_fields(self):
    db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    delivery = SimpleNamespace(id=1, delivery_no='PSD202604290001', status='shipping', arrival_status='pending_arrival_confirm')
    delivery_detail = SimpleNamespace(id=101, delivery_id=1, delivery_qty=10, arrival_confirmed_qty=0, arrival_exception_qty=0)

    with (
        patch('module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDao.get_by_id', AsyncMock(return_value=delivery)),
        patch('module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id', AsyncMock(return_value=[delivery_detail])),
        patch('module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierArrivalConfirmDao.add_confirm', AsyncMock(return_value=SimpleNamespace(id=1, arrival_confirm_no="PAC202604290001"))),
        patch('module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierArrivalConfirmDao.add_confirm_detail', AsyncMock()),
        patch('module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDetailDao.edit', AsyncMock()) as edit_detail,
        patch('module_admin.service.purchase_arrival_confirm_service.PurchaseSupplierDeliveryDao.edit', AsyncMock()) as edit_delivery,
    ):
        result = await PurchaseArrivalConfirmService.confirm_arrival_services(
            db,
            delivery_id=1,
            payload=PurchaseArrivalConfirmSubmitModel(
                remark='到货首检',
                confirm_details=[PurchaseArrivalConfirmSubmitDetailModel(delivery_detail_id=101, confirmed_arrival_qty=8, missing_qty=2, damaged_qty=0, remark='缺2件')]
            ),
            operator_id=1,
            operator_name='tester',
        )

    self.assertEqual(result.arrival_status, 'arrival_confirmed')
    edit_detail.assert_awaited()
    edit_delivery.assert_awaited()
```

- [ ] **Step 2: Run the failing test**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service -q`
Expected: FAIL because the arrival-confirm service, DAO, and VO models do not exist yet.

- [ ] **Step 3: Add new DO/VO models and extend delivery fields**

```python
class PurchaseSupplierArrivalConfirm(Base):
    __tablename__ = 'purchase_supplier_arrival_confirm'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    arrival_confirm_no = Column(String(50), nullable=False)
    delivery_id = Column(BigInteger, nullable=False)
    delivery_no = Column(String(50))
    arrival_status = Column(String(30), default='pending_arrival_confirm')
    confirmed_by = Column(BigInteger)
    confirmed_at = Column(DateTime)
    remark = Column(String(500))


class PurchaseSupplierArrivalConfirmDetail(Base):
    __tablename__ = 'purchase_supplier_arrival_confirm_detail'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    arrival_confirm_id = Column(BigInteger, nullable=False)
    delivery_detail_id = Column(BigInteger, nullable=False)
    shipped_qty = Column(Numeric(10, 3), default=0)
    confirmed_arrival_qty = Column(Numeric(10, 3), default=0)
    missing_qty = Column(Numeric(10, 3), default=0)
    damaged_qty = Column(Numeric(10, 3), default=0)
```

- [ ] **Step 4: Add arrival fields to supplier-delivery models**

```python
arrival_confirmed_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='arrival confirmed quantity')
arrival_exception_qty = Column(Numeric(10, 3), nullable=True, default=0, comment='arrival exception quantity')
arrival_status = Column(String(30), nullable=True, default='pending_arrival_confirm', comment='arrival status')
```

- [ ] **Step 5: Run the test again**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service -q`
Expected: still FAIL, but now on missing service behavior instead of import errors.

### Task 2: Implement backend arrival-confirm service and APIs

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/controller/purchase_arrival_confirm_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`

- [ ] **Step 1: Implement minimal arrival-confirm list/detail/submit APIs**

```python
@purchase_arrival_confirm_controller.get('/list')
async def list_purchase_arrival_confirm_rows(...):
    return ResponseUtil.success(model_content=await PurchaseArrivalConfirmService.list_arrival_delivery_services(...))


@purchase_arrival_confirm_controller.get('/{delivery_id}')
async def get_purchase_arrival_confirm_detail(...):
    return ResponseUtil.success(data=await PurchaseArrivalConfirmService.get_arrival_delivery_detail_services(...))


@purchase_arrival_confirm_controller.post('/{delivery_id}/confirm')
async def confirm_purchase_arrival(...):
    return ResponseUtil.success(data=await PurchaseArrivalConfirmService.confirm_arrival_services(...), msg='到货确认成功')
```

- [ ] **Step 2: Implement status computation around arrival-confirmed quantities**

```python
processed_qty = confirmed_arrival_qty + arrival_exception_qty
if processed_qty <= 0:
    arrival_status = 'pending_arrival_confirm'
elif processed_qty < delivery_qty:
    arrival_status = 'partial_arrival_confirmed'
else:
    arrival_status = 'arrival_confirmed'
```

- [ ] **Step 3: Reuse existing exception table for missing/damaged rows**

```python
if missing_qty > 0:
    await PurchaseSupplierDeliveryExceptionDao.add(db, PurchaseSupplierDeliveryExceptionModel(..., exception_type='arrival_missing'))
if damaged_qty > 0:
    await PurchaseSupplierDeliveryExceptionDao.add(db, PurchaseSupplierDeliveryExceptionModel(..., exception_type='arrival_damaged'))
```

- [ ] **Step 4: Point workbench arrival todo items to the new page**

```python
path='/purchase/arrival-confirm'
```

- [ ] **Step 5: Run the arrival-confirm backend test**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service -q`
Expected: PASS

### Task 3: Make supplier inbound load only arrival-confirmed quantities

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_supplier_delivery_service.py`
- Modify: `ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue`

- [ ] **Step 1: Write a failing backend test for supplier inbound pending quantity**

```python
async def test_delivery_detail_exposes_pending_inbound_from_arrival_confirmed_qty(self):
    detail = SimpleNamespace(
        id=101,
        delivery_qty=10,
        arrival_confirmed_qty=8,
        received_qty=3,
        return_qty=1,
    )
    model = PurchaseSupplierDeliveryService._build_delivery_pending_snapshot(detail)
    self.assertEqual(model['pending_inbound_qty'], 4)
```

- [ ] **Step 2: Run the updated backend arrival test suite**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service -q`
Expected: FAIL on missing pending-inbound helper.

- [ ] **Step 3: Add pending inbound calculation off arrival-confirmed quantities**

```python
pending_inbound_qty = max(arrival_confirmed_qty - received_qty - return_qty, 0)
pending_arrival_qty = max(delivery_qty - arrival_confirmed_qty - arrival_exception_qty, 0)
```

- [ ] **Step 4: Update the inbound page to use `pendingInboundQty` for supplier-delivery rows**

```javascript
pendingQty: Math.max(arrivalConfirmedQty - receivedQty - returnQty, 0),
pendingInboundQty: Math.max(arrivalConfirmedQty - receivedQty - returnQty, 0),
pendingArrivalQty: Math.max(deliveryQty - arrivalConfirmedQty - arrivalExceptionQty, 0),
```

- [ ] **Step 5: Run the backend arrival tests again**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service -q`
Expected: PASS

### Task 4: Build the frontend arrival-confirm page and verify the vertical slice

**Files:**
- Create: `ruoyi-fastapi-frontend/src/api/purchase/arrivalConfirm.js`
- Create: `ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/router/index.js`
- Modify: `doc/w/采购仓储/第5版/2026-04-28-purchase-arrival-confirm-design.md`

- [ ] **Step 1: Add the frontend API wrappers**

```javascript
export function listPurchaseArrivalConfirm(data) {
  return request({ url: '/purchase/arrival-confirm/list', method: 'get', params: data })
}

export function getPurchaseArrivalConfirmDetail(deliveryId) {
  return request({ url: '/purchase/arrival-confirm/' + deliveryId, method: 'get' })
}

export function confirmPurchaseArrival(deliveryId, data) {
  return request({ url: '/purchase/arrival-confirm/' + deliveryId + '/confirm', method: 'post', data })
}
```

- [ ] **Step 2: Build the arrival-confirm list + drawer page**

```vue
<el-table :data="rows" row-key="id">
  <el-table-column prop="deliveryNo" label="发货单号" min-width="170" />
  <el-table-column prop="partnerName" label="供应商" min-width="180" />
  <el-table-column prop="deliveryQty" label="发货总数量" min-width="110" />
  <el-table-column prop="arrivalConfirmedQty" label="已确认到货" min-width="120" />
  <el-table-column prop="pendingArrivalQty" label="待确认数量" min-width="120" />
  <el-table-column prop="arrivalStatusLabel" label="到货状态" min-width="120" />
  <el-table-column label="操作" width="180">
    <template #default="{ row }">
      <el-button link type="primary" @click="openArrivalDrawer(row)">到货确认</el-button>
    </template>
  </el-table-column>
</el-table>
```

- [ ] **Step 3: Run backend tests, compile checks, and frontend build**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_arrival_confirm_service -q`
Expected: PASS

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py ruoyi-fastapi-backend/module_admin/controller/purchase_arrival_confirm_controller.py ruoyi-fastapi-backend/module_admin/dao/purchase_supplier_arrival_confirm_dao.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_supplier_arrival_confirm_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_arrival_confirm_vo.py`
Expected: exit 0

Run: `cmd /c npm run build:prod`
Expected: exit 0

- [ ] **Step 4: Record the first-cut scope boundary**

```markdown
阶段五首版说明：
- 新增独立到货确认页
- 供应商入库只认已到货数量
- 旧“处理发货”页暂不删除，但新主链路以到货确认页为准
```
