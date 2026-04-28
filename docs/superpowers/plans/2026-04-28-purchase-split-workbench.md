# Purchase Split Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build phase 3 of the purchase workbench as a simple order-centric split list plus a right-side split drawer that supports regrouping details into existing groups and directly creating purchase orders.

**Architecture:** Extend the existing purchase workbench backend instead of inventing a new persistence layer. Reuse purchase-order split candidate/grouping logic, add a dedicated workbench detail/confirm API pair, then refactor the frontend workbench page from dashboard cards into a lightweight list page with a split drawer and three-column inner layout.

**Tech Stack:** FastAPI, SQLAlchemy async session, Pydantic models, Vue 3, Element Plus, existing request wrapper, pytest/unittest.mock style backend tests

---

### Task 1: Add backend contract models and regression tests for split workbench data

**Files:**
- Create: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`

- [ ] **Step 1: Write the failing tests for workbench detail grouping**

```python
import pytest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService


@pytest.mark.asyncio
async def test_get_split_workbench_detail_groups_rows_by_request():
    db = SimpleNamespace()
    detail_rows = [
        {
            "detail_id": 11,
            "request_id": 100,
            "request_no": "PR100",
            "quantity": 8,
            "supplier_id": 9,
            "supplier_name": "供应商A",
            "supplier_confirmed_flag": 1,
            "mold_id": 5,
            "mold_no": "M-05",
            "receive_mode": "company_warehouse",
            "material_no": "MAT-1",
            "material_name": "材料1",
            "specification": "10x10",
            "part_name": "零件1",
            "expected_date": None,
        },
        {
            "detail_id": 12,
            "request_id": 100,
            "request_no": "PR100",
            "quantity": 6,
            "supplier_id": 10,
            "supplier_name": "供应商B",
            "supplier_confirmed_flag": 1,
            "mold_id": 5,
            "mold_no": "M-05",
            "receive_mode": "company_warehouse",
            "material_no": "MAT-2",
            "material_name": "材料2",
            "specification": "12x12",
            "part_name": "零件2",
            "expected_date": None,
        },
    ]

    with (
        patch.object(PurchaseWorkbenchService, "_load_request_detail_rows", AsyncMock(return_value=detail_rows)),
        patch.object(PurchaseWorkbenchService, "_load_ordered_quantity_map", AsyncMock(return_value={})),
    ):
        result = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, 100)

    assert result.requestId == 100
    assert len(result.pendingDetails) == 2
    assert len(result.groups) == 2
    assert result.groups[0].detailCount == 1
```

- [ ] **Step 2: Run the backend test to verify it fails**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: FAIL with missing `get_split_workbench_detail_services` or missing workbench detail models.

- [ ] **Step 3: Add minimal VO models for split workbench response**

```python
class PurchaseWorkbenchSplitDetailItemModel(BaseModel):
    requestDetailId: int = Field(description="Purchase request detail id")
    requestId: int = Field(description="Purchase request id")
    requestNo: str | None = Field(default=None, description="Purchase request no")
    materialNo: str | None = Field(default=None, description="Material no")
    materialName: str | None = Field(default=None, description="Material name")
    specification: str | None = Field(default=None, description="Specification")
    supplierId: int | None = Field(default=None, description="Final supplier id")
    supplierName: str | None = Field(default=None, description="Final supplier name")
    moldId: int | None = Field(default=None, description="Mold id")
    moldNo: str | None = Field(default=None, description="Mold no")
    receiveMode: str = Field(default="company_warehouse", description="Receive mode")
    quantity: float = Field(default=0, description="Requested quantity")
    orderedQuantity: float = Field(default=0, description="Ordered quantity")
    remainingQuantity: float = Field(default=0, description="Remaining quantity")


class PurchaseWorkbenchSplitGroupModel(BaseModel):
    groupKey: str = Field(description="Existing group key")
    supplierId: int = Field(description="Supplier id")
    supplierName: str | None = Field(default=None, description="Supplier name")
    moldId: int = Field(description="Mold id")
    moldNo: str | None = Field(default=None, description="Mold no")
    receiveMode: str = Field(default="company_warehouse", description="Receive mode")
    detailCount: int = Field(default=0, description="Detail count")
    totalQuantity: float = Field(default=0, description="Total quantity")
    totalAmount: float = Field(default=0, description="Total amount")
    detailIds: list[int] = Field(default_factory=list, description="Detail ids")


class PurchaseWorkbenchSplitDetailModel(BaseModel):
    requestId: int = Field(description="Purchase request id")
    requestNo: str | None = Field(default=None, description="Purchase request no")
    pendingDetails: list[PurchaseWorkbenchSplitDetailItemModel] = Field(default_factory=list)
    groups: list[PurchaseWorkbenchSplitGroupModel] = Field(default_factory=list)
```

- [ ] **Step 4: Implement minimal service method to build grouped workbench detail data**

```python
@classmethod
async def get_split_workbench_detail_services(cls, db: AsyncSession, request_id: int) -> PurchaseWorkbenchSplitDetailModel:
    detail_rows = await cls._load_request_detail_rows(db)
    scoped_rows = [row for row in detail_rows if int(row.get("request_id") or 0) == int(request_id)]
    ordered_quantity_map = await cls._load_ordered_quantity_map(
        db,
        [int(row.get("detail_id")) for row in scoped_rows if row.get("detail_id") is not None],
    )
    request_rows = cls._decorate_request_rows(scoped_rows, ordered_quantity_map)
    ready_rows = [
        row for row in request_rows
        if int(row.get("supplier_confirmed_flag") or 0) == 1 and float(row.get("remaining_quantity") or 0) > 0
    ]
    candidates = cls._build_split_candidates_from_workbench_rows(ready_rows)
    groups = cls._build_workbench_groups(candidates)
    return PurchaseWorkbenchSplitDetailModel(
        requestId=int(request_id),
        requestNo=ready_rows[0].get("request_no") if ready_rows else None,
        pendingDetails=[cls._build_workbench_pending_detail(item) for item in ready_rows],
        groups=[cls._build_workbench_group_model(group) for group in groups],
    )
```

- [ ] **Step 5: Run the backend detail test to verify it passes**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py
git commit -m "feat: add split workbench detail models"
```

### Task 2: Add backend confirm API that applies regrouping to existing groups and creates orders

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/controller/purchase_workbench_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`

- [ ] **Step 1: Write the failing confirm test**

```python
@pytest.mark.asyncio
async def test_confirm_split_workbench_moves_detail_to_existing_group_before_create():
    db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    detail_rows = [
        {
            "detail_id": 11,
            "request_id": 100,
            "request_no": "PR100",
            "quantity": 8,
            "supplier_id": 9,
            "supplier_name": "供应商A",
            "supplier_confirmed_flag": 1,
            "mold_id": 5,
            "mold_no": "M-05",
            "receive_mode": "company_warehouse",
        },
        {
            "detail_id": 12,
            "request_id": 100,
            "request_no": "PR100",
            "quantity": 6,
            "supplier_id": 10,
            "supplier_name": "供应商B",
            "supplier_confirmed_flag": 1,
            "mold_id": 5,
            "mold_no": "M-05",
            "receive_mode": "company_warehouse",
        },
    ]

    with (
        patch.object(PurchaseWorkbenchService, "_load_request_detail_rows", AsyncMock(return_value=detail_rows)),
        patch.object(PurchaseWorkbenchService, "_load_ordered_quantity_map", AsyncMock(return_value={})),
        patch("module_admin.service.purchase_workbench_service.PurchaseOrderService.create_purchase_orders_from_workbench_groups_services", AsyncMock(return_value=SimpleNamespace(orderCount=1))) as create_orders,
    ):
        await PurchaseWorkbenchService.confirm_split_workbench_services(
            db,
            request_id=100,
            assignments=[{"requestDetailId": 12, "targetGroupKey": "9:5:company_warehouse"}],
            operator_id=1,
            operator_name="tester",
        )

    create_groups = create_orders.await_args.args[1]
    assert len(create_groups) == 1
    assert {detail["request_detail_id"] for detail in create_groups[0]["details"]} == {11, 12}
```

- [ ] **Step 2: Run the confirm test to verify it fails**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: FAIL with missing confirm service or missing workbench create path.

- [ ] **Step 3: Add request/response models for confirm payload**

```python
class PurchaseWorkbenchGroupAssignmentModel(BaseModel):
    requestDetailId: int = Field(description="Moved purchase request detail id")
    targetGroupKey: str = Field(description="Existing target group key")


class PurchaseWorkbenchSplitConfirmModel(BaseModel):
    requestId: int = Field(description="Purchase request id")
    assignments: list[PurchaseWorkbenchGroupAssignmentModel] = Field(default_factory=list)
```

- [ ] **Step 4: Implement regroup-and-create service plus controller endpoints**

```python
@purchase_workbench_controller.get(
    "/split/{request_id}",
    response_model=DataResponseModel[PurchaseWorkbenchSplitDetailModel],
    dependencies=[UserInterfaceAuthDependency("purchase:workbench:list")],
)
async def get_purchase_workbench_split_detail(...):
    detail = await PurchaseWorkbenchService.get_split_workbench_detail_services(query_db, request_id)
    return ResponseUtil.success(data=detail)


@purchase_workbench_controller.post(
    "/split/confirm",
    response_model=DataResponseModel[PurchaseOrderBatchCreateResultModel],
    dependencies=[UserInterfaceAuthDependency("purchase:order:add")],
)
async def confirm_purchase_workbench_split(...):
    result = await PurchaseWorkbenchService.confirm_split_workbench_services(...)
    return ResponseUtil.success(data=result, msg="拆单并生成订单成功")
```

- [ ] **Step 5: Add minimal purchase-order helper that accepts prebuilt groups**

```python
@classmethod
async def create_purchase_orders_from_workbench_groups_services(
    cls,
    db: AsyncSession,
    groups: list[dict[str, Any]],
    *,
    expected_date: date | None = None,
    operator_id: int | None = None,
    operator_name: str | None = None,
    remark: str | None = None,
) -> PurchaseOrderBatchCreateResultModel:
    # Reuse the existing order creation loop from create_purchase_orders_from_split_services
```

- [ ] **Step 6: Run the backend workbench test file again**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/module_admin/controller/purchase_workbench_controller.py ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py
git commit -m "feat: add purchase split workbench confirm flow"
```

### Task 3: Refactor frontend workbench into list + split drawer

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/api/purchase/workbench.js`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/workbench/index.vue`

- [ ] **Step 1: Add frontend API tests by inspection target and write the failing UI slice mentally before implementation**

```javascript
export function getPurchaseWorkbenchSplitDetail(requestId) {
  return request({
    url: '/purchase/workbench/split/' + requestId,
    method: 'get'
  })
}

export function confirmPurchaseWorkbenchSplit(data) {
  return request({
    url: '/purchase/workbench/split/confirm',
    method: 'post',
    data
  })
}
```

- [ ] **Step 2: Run frontend lint/build-adjacent verification available in this repo**

Run: `npm run build:prod`
Expected: currently may fail before UI changes if baseline is broken; if so, capture the failure and proceed only if it is unrelated.

- [ ] **Step 3: Replace dashboard cards with lightweight list layout and split drawer**

```vue
<el-table :data="splitRows" v-loading="loading">
  <el-table-column prop="moldNo" label="模具号" min-width="120" />
  <el-table-column prop="requestNo" label="申请单号" min-width="160" />
  <el-table-column prop="expectedDate" label="交货送达日期" min-width="160" />
  <el-table-column prop="quantity" label="请购数量" min-width="100" />
  <el-table-column prop="splitStatusLabel" label="拆单状态" min-width="120" />
  <el-table-column prop="supplierSummary" label="待确认供应商" min-width="180" />
  <el-table-column label="操作" fixed="right" width="260">
    <template #default="{ row }">
      <el-button link type="primary" @click="openSplitDrawer(row)">拆单处理</el-button>
      <el-button link type="primary" @click="openRequestDetail(row)">查看详情</el-button>
      <el-button link type="primary" @click="openGeneratedOrders(row)">查看已生成订单</el-button>
    </template>
  </el-table-column>
</el-table>

<el-drawer v-model="splitDrawerOpen" size="72%" :title="drawerTitle">
  <!-- left pending details, middle groups, right preview -->
</el-drawer>
```

- [ ] **Step 4: Implement existing-group move interaction and confirm call**

```javascript
function moveSelectedDetailsToGroup(targetGroupKey) {
  const detailIds = Array.from(selectedDetailIds.value)
  stagedAssignments.value = stagedAssignments.value.filter(item => !detailIds.includes(item.requestDetailId))
  detailIds.forEach(requestDetailId => {
    stagedAssignments.value.push({ requestDetailId, targetGroupKey })
  })
  rebuildDrawerView()
}

async function confirmSplitAndCreateOrders() {
  const payload = {
    requestId: drawerData.value.requestId,
    assignments: stagedAssignments.value,
  }
  const response = await confirmPurchaseWorkbenchSplit(payload)
  ElMessage.success(response.msg || '拆单并生成订单成功')
}
```

- [ ] **Step 5: Run the frontend build verification**

Run: `npm run build:prod`
Expected: exit 0

- [ ] **Step 6: Commit**

```bash
git add ruoyi-fastapi-frontend/src/api/purchase/workbench.js ruoyi-fastapi-frontend/src/views/purchase/workbench/index.vue
git commit -m "feat: add purchase split workbench drawer"
```

### Task 4: Wire menu/sql/docs updates and run full verification

**Files:**
- Modify: `doc/w/第5版.md`
- Optional Modify: `ruoyi-fastapi-backend/sql/2026-04-24_purchase_phase5_workbench_menu.sql`

- [ ] **Step 1: Update phase 3 progress notes in the version document**

```markdown
阶段三已落地首版：
- 工作台改为单号级简洁列表
- 支持右侧拆单抽屉
- 支持移动明细到已有组
- 确认后直接生成采购订单
```

- [ ] **Step 2: Run backend targeted tests**

Run: `pytest ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py -q`
Expected: PASS

- [ ] **Step 3: Run backend syntax verification for touched modules**

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/controller/purchase_workbench_controller.py ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_workbench_vo.py`
Expected: all files compiled successfully

- [ ] **Step 4: Run frontend build again after doc/code changes**

Run: `npm run build:prod`
Expected: exit 0

- [ ] **Step 5: Review spec coverage before closing**

Check:
- main list uses single-row-per-request unit
- split action opens drawer
- drawer is three-column
- only existing-group moves are supported
- confirm action directly creates purchase orders

- [ ] **Step 6: Commit**

```bash
git add doc/w/第5版.md ruoyi-fastapi-backend/sql/2026-04-24_purchase_phase5_workbench_menu.sql
git commit -m "docs: record phase 3 split workbench progress"
```
