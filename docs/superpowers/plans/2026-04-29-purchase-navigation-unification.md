# Purchase Navigation Unification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build phase 6 of the purchase flow by aligning menus, page titles, route labels, workbench jumps, and a lightweight purchase overview page around the unified chain: workbench -> request -> split -> decision -> order -> delivery -> arrival -> inbound -> exception.

**Architecture:** Reuse the existing workbench, split, decision, arrival, inbound, and exception pages rather than introducing a new navigation framework. Add a stage-six SQL menu adjustment script, create a lightweight `/purchase/overview` page fed by existing APIs, and refactor page-level labels/help text so the visible language consistently matches the phase-five business flow.

**Tech Stack:** FastAPI backend services already in repo, PostgreSQL menu SQL scripts, Vue 3, Element Plus, existing request wrapper, production build verification, targeted unittest for backend wording/path regressions

---

### Task 1: Add the stage-six menu SQL and a failing backend navigation regression test

**Files:**
- Create: `ruoyi-fastapi-backend/sql/2026-04-29_purchase_phase6_navigation_menu.sql`
- Modify: `ruoyi-fastapi-backend/tests/test_purchase_workbench_service.py`

- [ ] **Step 1: Write a failing backend test that locks workbench arrival paths to the new page**

```python
async def test_workbench_arrival_items_point_to_arrival_confirm_page(self):
    db = SimpleNamespace()
    arrival_rows = [
        {
            'delivery_id': 300,
            'delivery_no': 'DL300',
            'purchase_order_no': 'PO200',
            'partner_name': '供应商A',
            'delivery_qty': 10,
            'received_qty': 0,
            'return_qty': 0,
            'expected_arrival_time': None,
            'status': 'shipping',
        }
    ]

    with patch.object(PurchaseWorkbenchService, '_load_arrival_rows', AsyncMock(return_value=arrival_rows)):
        summary = await PurchaseWorkbenchService.get_summary_services(db)

    self.assertEqual(summary.arrivalItems[0].path, '/purchase/arrival-confirm')
```

- [ ] **Step 2: Run the backend workbench test to verify the expected behavior is protected**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_workbench_service -q`
Expected: PASS if the workbench still points to `/purchase/arrival-confirm`; if it fails, fix before moving on.

- [ ] **Step 3: Add the stage-six menu SQL**

```sql
BEGIN;

-- Stage 6: purchase navigation unification
-- 1. Make workbench the first purchase entry
-- 2. Add explicit split/decision/arrival/overview pages
-- 3. Rename old labels to match the new business wording

COMMIT;
```

- [ ] **Step 4: Fill the SQL with concrete upserts**

```sql
UPDATE sys_menu
SET menu_name = '采购申请', order_num = 1
WHERE component = 'purchase/request/index';

UPDATE sys_menu
SET menu_name = '采购订单', order_num = 5
WHERE component = 'purchase/order/index';

UPDATE sys_menu
SET menu_name = '发货处理', order_num = 6
WHERE component = 'purchase/supplierDelivery/index';

UPDATE sys_menu
SET menu_name = '入库确认'
WHERE component = 'warehouse/inbound/index';
```

### Task 2: Add the lightweight purchase overview page and route

**Files:**
- Create: `ruoyi-fastapi-frontend/src/api/purchase/overview.js`
- Create: `ruoyi-fastapi-frontend/src/views/purchase/overview/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/router/index.js`

- [ ] **Step 1: Add the new purchase overview API wrappers**

```javascript
import { listPurchaseSupplierDelivery, listPurchaseSupplierDeliveryException } from "@/api/purchase/supplierDelivery";
import { getPurchaseWorkbenchSummary } from "@/api/purchase/workbench";
```

- [ ] **Step 2: Build a minimal `/purchase/overview` page**

```vue
<template>
  <div class="purchase-overview-lite-page">
    <section class="hero">
      <div class="hero__eyebrow">采购视图</div>
      <h1 class="hero__title">在途、到货、异常</h1>
      <p class="hero__desc">这里不做重操作，只看最关键的三个视图，并一键跳去对应业务页。</p>
    </section>
  </div>
</template>
```

- [ ] **Step 3: Add the hidden route entry**

```javascript
{
  path: '/purchase/overview',
  component: Layout,
  hidden: true,
  permissions: ['purchase:workbench:list'],
  children: [
    {
      path: 'index',
      component: () => import('@/views/purchase/overview/index.vue'),
      name: 'PurchaseOverview',
      meta: { title: '采购视图', activeMenu: '/purchase/workbench' }
    }
  ]
}
```

### Task 3: Refactor visible page titles and help text to the unified wording

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/workbench/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/supplierDelivery/index.vue`
- Modify: `ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue`

- [ ] **Step 1: Rename page hero titles**

```vue
<h1 class="overview-title">采购工作台</h1>
<h1 class="page-title">拆单分组</h1>
<h1 class="page-title">采购决策</h1>
<h1 class="page-title">到货确认</h1>
<h1 class="page-title">发货处理</h1>
<h1 class="page-title">入库确认</h1>
```

- [ ] **Step 2: Update helper copy to clarify boundaries**

```text
这里负责形成执行组，不负责最终价格确认。
这里确认货物是否到场，不等同于入库。
这里只处理已到货数量的入库或退回。
```

- [ ] **Step 3: Replace outdated wording in arrival-related pages**

```javascript
ElMessage.info("当前从采购工作台进入，请优先确认到货、再进入入库确认。");
```

### Task 4: Align backend workbench jumps and frontend route labels, then verify

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- Modify: `doc/w/采购仓储/第5版/2026-04-28-purchase-navigation-unification-design.md`

- [ ] **Step 1: Ensure summary jump paths match the new visible wording**

```python
path='/purchase/overview'
path='/purchase/arrival-confirm'
path='/warehouse/inbound'
```

- [ ] **Step 2: Record the stage-six implementation boundary**

```markdown
阶段六首版说明：
- 菜单和页面文案统一到第五版主线
- 新增轻量采购视图页
- 旧历史页面保留原路由，但入口口径以新主线为准
```

- [ ] **Step 3: Run targeted verification**

Run: `python -m unittest ruoyi-fastapi-backend.tests.test_purchase_workbench_service -q`
Expected: PASS

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
Expected: exit 0

Run: `cmd /c npm run build:prod`
Expected: exit 0
