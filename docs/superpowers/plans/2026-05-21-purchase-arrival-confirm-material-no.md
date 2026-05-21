# Purchase Arrival Confirm Material No Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Update `/purchase/arrivalConfirm` so the detail table keeps the `零件号` label but reads from `materialNo`.

**Architecture:** Keep the change frontend-only because the page already normalizes `materialNo` from the API payload. Add one small regression test against the page source, then make the minimal table-column binding change.

**Tech Stack:** Vue 3, Element Plus, Node `node:test`

---

### Task 1: Arrival Confirm Detail Column Binding

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue`
- Modify: `ruoyi-fastapi-frontend/tests/purchase-arrival-confirm-route.test.mjs`

- [ ] **Step 1: Write the failing test**

```js
test("arrival confirm detail table keeps 零件号 label but binds it to materialNo", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /<el-table-column prop="materialNo" label="零件号"/,
    "arrival confirm detail table should use materialNo for the 零件号 column",
  );
  assert.doesNotMatch(
    source,
    /<el-table-column prop="partNo" label="零件号"/,
    "arrival confirm detail table should stop binding the 零件号 column to partNo",
  );
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test ruoyi-fastapi-frontend/tests/purchase-arrival-confirm-route.test.mjs`
Expected: FAIL because the page still binds the `零件号` column to `partNo`

- [ ] **Step 3: Write minimal implementation**

```vue
<el-table-column prop="materialNo" label="零件号" min-width="120" show-overflow-tooltip />
```

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test ruoyi-fastapi-frontend/tests/purchase-arrival-confirm-route.test.mjs`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue ruoyi-fastapi-frontend/tests/purchase-arrival-confirm-route.test.mjs
git commit -m "fix: use material number on purchase arrival confirm"
```
