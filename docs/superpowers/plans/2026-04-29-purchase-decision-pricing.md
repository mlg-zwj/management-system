# Purchase Decision Pricing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build phase 4 of the purchase flow by persisting split groups, adding a group-level purchase decision page, and generating purchase orders only from decision-confirmed groups.

**Architecture:** Reuse the existing split workbench grouping logic as the group source, but stop treating groups as one-shot preview data. Introduce persistent split-group tables plus a dedicated decision service/controller, then refactor the split workbench confirm action to save groups and hand off to a new `/purchase/decision` page where delivery region, delivery date, pricing, and final confirmation are completed before order creation.

**Tech Stack:** FastAPI, SQLAlchemy async session, Pydantic models, Vue 3, Element Plus, existing request wrapper, unittest/AsyncMock backend tests

---

### Task 1: Persist split groups instead of treating them as transient preview data

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py`
- Create: `ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`

- [ ] **Step 1: Write failing backend tests for saving split groups**

```python
async def test_confirm_split_workbench_persists_groups_for_decision_flow(self):
    db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    detail_rows = [
        {
            'detail_id': 11,
            'request_id': 100,
            'request_no': 'PR100',
            'quantity': 8,
            'supplier_id': 9,
            'supplier_name': '供应商A',
            'supplier_confirmed_flag': 1,
            'mold_id': 5,
            'mold_no': 'M-05',
            'receive_mode': 'company_warehouse',
        }
    ]

    with (
        patch.object(PurchaseWorkbenchService, '_load_request_detail_rows', AsyncMock(return_value=detail_rows)),
        patch.object(PurchaseWorkbenchService, '_load_ordered_quantity_map', AsyncMock(return_value={})),
        patch('module_admin.service.purchase_workbench_service.PurchaseRequestSplitGroupDao.replace_request_groups', AsyncMock(return_value=[SimpleNamespace(id=1, group_no='PG20260429001')])) as replace_groups,
    ):
        result = await PurchaseWorkbenchService.confirm_split_workbench_services(
            db,
            request_id=100,
            assignments=[],
            operator_id=1,
            operator_name='tester',
        )

    self.assertEqual(result.groupCount, 1)
    self.assertEqual(result.groups[0].groupNo, 'PG20260429001')
    replace_groups.assert_awaited_once()
```

- [ ] **Step 2: Run the failing test**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: FAIL because the split workbench confirm path still creates purchase orders directly and no split-group DAO/result models exist.

- [ ] **Step 3: Add minimal persistent group models and DAO**

```python
class PurchaseRequestSplitGroup(Base):
    __tablename__ = 'purchase_request_split_group'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    group_no = Column(String(40), nullable=False)
    request_id = Column(BigInteger, nullable=False)
    group_status = Column(String(30), nullable=False, default='pending_supplier_confirm')
    supplier_id = Column(BigInteger, nullable=False)
    supplier_name = Column(String(200))
    mold_id = Column(BigInteger, nullable=False)
    mold_no = Column(String(100))
    receive_mode = Column(String(50), default='company_warehouse')
    delivery_region = Column(String(100))
    delivery_date = Column(DateTime)
    pricing_mode = Column(String(50))
    final_confirmed_price = Column(Numeric(12, 2))
    pricing_remark = Column(String(500))
    decision_confirmed_by = Column(BigInteger)
    decision_confirmed_at = Column(DateTime)
```

- [ ] **Step 4: Change split-workbench confirm service to persist groups**

```python
result_groups = await PurchaseRequestSplitGroupDao.replace_request_groups(
    db,
    request_id=request_id,
    groups=final_groups,
    operator_id=operator_id,
)
return PurchaseDecisionSplitSubmitResultModel(
    requestId=request_id,
    groupCount=len(result_groups),
    groups=[PurchaseDecisionSubmitGroupModel(groupId=int(item.id), groupNo=item.group_no) for item in result_groups],
)
```

- [ ] **Step 5: Run the test again**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: PASS for the new split-group persistence behavior.

### Task 2: Add backend decision list/detail/confirm/order APIs

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/controller/purchase_decision_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`
- Create: `ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`

- [ ] **Step 1: Write failing decision-service tests**

```python
async def test_confirm_group_decision_marks_group_confirmed(self):
    db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    group = SimpleNamespace(
        id=1,
        group_no='PG20260429001',
        supplier_id=9,
        supplier_name='供应商A',
        group_status='pending_delivery_confirm',
    )

    with (
        patch('module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id', AsyncMock(return_value=group)),
        patch('module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group', AsyncMock()) as update_group,
    ):
        result = await PurchaseDecisionService.confirm_group_decision_services(
            db,
            group_id=1,
            payload=PurchaseDecisionConfirmModel(
                deliveryRegion='青岛',
                deliveryDate=datetime(2026, 5, 1),
                pricingMode='fixed_total',
                finalConfirmedPrice=1234.5,
                pricingRemark='按组总价',
            ),
            operator_id=1,
            operator_name='tester',
        )

    self.assertEqual(result.groupStatus, 'decision_confirmed')
    update_group.assert_awaited_once()
```

- [ ] **Step 2: Run the new backend decision tests**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_decision_service.py -q`
Expected: FAIL because the decision service/controller and VO models do not exist yet.

- [ ] **Step 3: Implement minimal list/detail/confirm APIs**

```python
@purchase_decision_controller.get('/list')
async def list_purchase_decision_groups(...):
    return ResponseUtil.success(data=await PurchaseDecisionService.list_group_rows_services(query_db))


@purchase_decision_controller.get('/{group_id}')
async def get_purchase_decision_detail(...):
    return ResponseUtil.success(data=await PurchaseDecisionService.get_group_detail_services(query_db, group_id))


@purchase_decision_controller.post('/{group_id}/confirm')
async def confirm_purchase_decision_group(...):
    return ResponseUtil.success(data=await PurchaseDecisionService.confirm_group_decision_services(...), msg='采购决策已确认')
```

- [ ] **Step 4: Add order generation from confirmed groups**

```python
result = await PurchaseOrderService.create_purchase_orders_from_workbench_groups_services(
    db,
    [group_payload],
    expected_date=group.delivery_date,
    operator_id=operator_id,
    operator_name=operator_name,
    remark=group.pricing_remark,
)
await PurchaseRequestSplitGroupDao.mark_group_ordered(db, group_id=group_id, order_no=result.orders[0].order_no)
```

- [ ] **Step 5: Run backend decision tests**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_decision_service.py -q`
Expected: PASS

### Task 3: Replace split-workbench handoff and build the frontend decision page

**Files:**
- Create: `ruoyi-fastapi-frontend/src/api/purchase/decision.js`
- Create: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/router/index.js`

- [ ] **Step 1: Add decision-page API wrappers**

```javascript
export function listPurchaseDecisionGroups() {
  return request({ url: '/purchase/decision/list', method: 'get' })
}

export function getPurchaseDecisionDetail(groupId) {
  return request({ url: '/purchase/decision/' + groupId, method: 'get' })
}

export function confirmPurchaseDecision(groupId, data) {
  return request({ url: '/purchase/decision/' + groupId + '/confirm', method: 'post', data })
}

export function createPurchaseDecisionOrder(groupId) {
  return request({ url: '/purchase/decision/' + groupId + '/create-order', method: 'post' })
}
```

- [ ] **Step 2: Refactor split-workbench confirm button to save groups and jump to decision**

```javascript
const response = await confirmPurchaseWorkbenchSplit(payload)
const firstGroupId = Number(response?.data?.groups?.[0]?.groupId || 0)
ElMessage.success(response?.msg || '拆单已提交，进入采购决策')
splitDrawerOpen.value = false
await router.push({
  path: '/purchase/decision/index',
  query: firstGroupId ? { groupId: String(firstGroupId) } : {},
})
```

- [ ] **Step 3: Build the decision list + drawer page**

```vue
<el-table :data="rows" row-key="groupId">
  <el-table-column prop="groupNo" label="拆单组号" min-width="160" />
  <el-table-column prop="requestNo" label="来源申请单号" min-width="160" />
  <el-table-column prop="moldNo" label="模具号" min-width="120" />
  <el-table-column prop="supplierName" label="最终供应商" min-width="180" />
  <el-table-column prop="deliveryRegion" label="交付区域" min-width="120" />
  <el-table-column prop="deliveryDate" label="交付时间" min-width="160" />
  <el-table-column prop="decisionStatusLabel" label="决策状态" min-width="120" />
  <el-table-column label="操作" width="220">
    <template #default="{ row }">
      <el-button link type="primary" @click="openDecisionDrawer(row)">决策处理</el-button>
      <el-button link type="primary" :disabled="row.groupStatus !== 'decision_confirmed'" @click="createOrder(row)">生成采购订单</el-button>
    </template>
  </el-table-column>
</el-table>
```

- [ ] **Step 4: Run the frontend build**

Run: `npm run build:prod`
Expected: exit 0

### Task 4: Verify the vertical slice and record the first-cut limitations

**Files:**
- Modify: `doc/w/采购仓储/第5版/2026-04-28-purchase-decision-pricing-design.md`

- [ ] **Step 1: Run targeted backend tests**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py -q`
Expected: PASS

- [ ] **Step 2: Run backend syntax verification for touched modules**

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py ruoyi-fastapi-backend/module_admin/controller/purchase_decision_controller.py ruoyi-fastapi-backend/module_admin/dao/purchase_request_split_group_dao.py ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_split_group_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_decision_vo.py`
Expected: all files compiled successfully

- [ ] **Step 3: Re-run the frontend build**

Run: `npm run build:prod`
Expected: exit 0

- [ ] **Step 4: Record the first-cut scope boundary**

```markdown
阶段四首版说明：
- 拆单组供应商沿用阶段三分组结果
- 决策页首版不支持跨组改选供应商
- 首版先打通“拆单组持久化 -> 决策确认 -> 生成采购订单”主闭环
```
