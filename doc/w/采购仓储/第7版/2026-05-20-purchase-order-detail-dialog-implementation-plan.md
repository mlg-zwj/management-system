# Purchase Order Detail Dialog Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `/purchase/order` 收口为“可查看详情、可进入执行、可处理拒单”的读侧页面，移除旧采购订单修改/删除能力，并新增专用详情弹窗。

**Architecture:** 前端仅改造 `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue` 和相关静态测试，不改后端接口。列表页保留查询、拒单处理、执行跟进，新增只读详情弹窗；旧编辑表单、编辑/删除函数、可编辑状态和无关依赖一并清理。

**Tech Stack:** Vue 3 `script setup`、Element Plus、现有采购订单 API、Node `assert` 源码静态测试。

---

## File Map

- Modify: `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
  - 移除旧采购订单编辑弹窗、编辑/删除逻辑、旧表单状态
  - 新增专用详情弹窗、详情加载状态和只读明细展示
- Modify: `ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs`
  - 将“允许编辑/删除”的断言改为“必须存在详情、不得出现编辑/删除”
- Modify: `ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs`
  - 锁定详情弹窗、详情 API 使用和旧编辑逻辑移除

### Task 1: 先用测试锁定新页面边界

**Files:**
- Modify: `ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs`
- Modify: `ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs`

- [ ] **Step 1: 改写 `purchase-order-action-visibility.test.mjs` 为新行为的失败测试**

把现有“允许编辑/删除”的断言替换成下面这组断言：

```js
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/order/index.vue"),
  "utf8",
);

assert.match(
  pageSource,
  /function canHandleRejectTransfer\(row = \{\}\)\s*\{[\s\S]*hasOpenRejectTransferTask[\s\S]*return Boolean\(hasOpenTask\)[\s\S]*supplierConfirmStatus[\s\S]*=== 2[\s\S]*\}/,
  "purchase order page should prioritize open reject transfer tasks when deciding whether to show reject transfer actions",
);

assert.match(
  pageSource,
  /function canTrackExecution\(row = \{\}\)\s*\{[\s\S]*supplierConfirmStatus[\s\S]*=== 1[\s\S]*status === 1 \|\| status === 2 \|\| status === 3[\s\S]*\}/,
  "purchase order page should only allow execution tracking after supplier acceptance and during execution statuses",
);

assert.match(
  pageSource,
  /<el-button link type="primary" icon="View" @click="openDetail\(scope\.row\)"/,
  "purchase order page should expose a row-level detail action",
);

assert.doesNotMatch(
  pageSource,
  /function canEditOrder\(row = \{\}\)/,
  "purchase order page should not keep edit guards once edit is removed",
);

assert.doesNotMatch(
  pageSource,
  /function canDeleteOrder\(row = \{\}\)/,
  "purchase order page should not keep delete guards once delete is removed",
);

assert.doesNotMatch(
  pageSource,
  /@click="handleUpdate\(scope\.row\)"/,
  "purchase order page should not render row-level edit actions",
);

assert.doesNotMatch(
  pageSource,
  /@click="handleDelete\(scope\.row\)"/,
  "purchase order page should not render row-level delete actions",
);

assert.doesNotMatch(
  pageSource,
  /修改采购订单/,
  "purchase order page should not contain the legacy edit dialog title",
);
```

- [ ] **Step 2: 改写 `purchase-order-page.test.mjs` 为详情弹窗测试**

用下面内容替换现有与编辑逻辑耦合的检查：

```js
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/order/index.vue"),
  "utf8",
);

assert.match(pageSource, /route\.query\.requestId/, "purchase order page should read requestId from route query");
assert.match(pageSource, /queryParams\.value\.requestId\s*=\s*Number\(route\.query\.requestId\)/, "purchase order page should seed requestId filter from route query");
assert.match(pageSource, /listPurchaseOrder\(queryParams\.value\)/, "purchase order page should send queryParams to order list API");
assert.match(pageSource, /path:\s*"\/purchase\/arrival-confirm\/index"/, "purchase order page should route warehouse orders to arrival confirm");
assert.match(pageSource, /path:\s*"\/purchase\/directDelivery\/index"/, "purchase order page should route direct orders to direct delivery");
assert.match(pageSource, /const detailOpen = ref\(false\)/, "purchase order page should manage a dedicated detail dialog");
assert.match(pageSource, /title="采购订单详情"|title="閲囪喘璁㈠崟璇︽儏"/, "purchase order page should render a dedicated purchase order detail dialog");
assert.match(pageSource, /await getPurchaseOrder\(row\.id\)/, "purchase order page should load order head data from the purchase order detail API");
assert.match(pageSource, /getPurchaseOrderDetailList\(/, "purchase order page should be able to load order detail rows");
assert.match(pageSource, /currentStageLabel/, "purchase order page should show current stage label");
assert.match(pageSource, /deliveryQuantity/, "purchase order page should show delivery quantity");
assert.match(pageSource, /arrivalConfirmedQuantity/, "purchase order page should show arrival quantity");
assert.match(pageSource, /inboundQuantity/, "purchase order page should show inbound quantity");
assert.doesNotMatch(pageSource, /updatePurchaseOrder/, "purchase order page should not keep update API usage");
assert.doesNotMatch(pageSource, /delPurchaseOrder/, "purchase order page should not keep delete API usage");
assert.doesNotMatch(pageSource, /submitForm\(/, "purchase order page should not keep legacy edit submit logic");
```

- [ ] **Step 3: 运行测试，确认它们先红**

Run:

```powershell
node tests/purchase-order-action-visibility.test.mjs
```

Expected:

```text
AssertionError [ERR_ASSERTION]: purchase order page should expose a row-level detail action
```

Run:

```powershell
node tests/purchase-order-page.test.mjs
```

Expected:

```text
AssertionError [ERR_ASSERTION]: purchase order page should manage a dedicated detail dialog
```

- [ ] **Step 4: 提交测试基线**

```bash
git add ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs
git commit -m "test: define purchase order detail-only behavior"
```

### Task 2: 将采购订单页改成专用详情弹窗

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
- Test: `ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs`
- Test: `ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs`

- [ ] **Step 1: 精简 API import 和顶部响应式状态**

把页面顶部 import 收口为只保留当前读侧所需 API。把这一段：

```js
import { computed, getCurrentInstance, onMounted, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { getInfo } from "@/api/login";
import { listContract } from "@/api/system/contract";
import { getMold, listMold } from "@/api/system/mold";
import { listPartner } from "@/api/system/partner";
import { getProject, listProject } from "@/api/system/project";
import { deptTreeSelect, getUser, listUser } from "@/api/system/user";
import { listMaterial } from "@/api/master/material";
import { addPurchaseOrder, delPurchaseOrder, getPurchaseOrder, getPurchaseOrderDetailList, listPurchaseOrder, updatePurchaseOrder } from "@/api/purchase/order";
import { confirmRejectTransfer, getRejectTransferTask, listRejectTransferTask } from "@/api/purchase/rejectTransfer";
```

替换成：

```js
import { getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { listPartner } from "@/api/system/partner";
import { getPurchaseOrder, getPurchaseOrderDetailList, listPurchaseOrder } from "@/api/purchase/order";
import { confirmRejectTransfer, getRejectTransferTask, listRejectTransferTask } from "@/api/purchase/rejectTransfer";
```

然后把旧编辑状态：

```js
const contractOptions = ref([]);
const projectOptions = ref([]);
const moldOptions = ref([]);
const outsourcerOptions = ref([]);
const materialOptions = ref([]);
const buyerDeptOptions = ref([]);
const buyerOptions = ref([]);
const detailList = ref([]);
const open = ref(false);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const editDisabled = ref(true);
const deleteDisabled = ref(true);
const title = ref("");
const currentBuyer = ref({});
const data = reactive({
  form: {},
  queryParams: { pageNum: 1, pageSize: 10, orderNo: undefined, partnerId: undefined, requestId: undefined },
  rules: { ... }
});
const { queryParams, form, rules } = toRefs(data);
```

替换成：

```js
const orderList = ref([]);
const partnerOptions = ref([]);
const detailRows = ref([]);
const loading = ref(true);
const detailLoading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const detailOpen = ref(false);
const detailForm = ref({});
const rejectTransferOpen = ref(false);
const rejectTransferForm = ref({});
const rejectTransferSubmit = ref({ supplierId: undefined, remark: undefined });
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  orderNo: undefined,
  partnerId: undefined,
  requestId: undefined,
});
```

- [ ] **Step 2: 删除旧编辑模板，改成只读详情按钮 + 详情弹窗**

把操作列里的编辑/删除按钮：

```vue
<el-tooltip v-if="canEditOrder(scope.row)" content="修改" placement="top">
  <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:order:edit']" />
</el-tooltip>
<el-tooltip v-if="canDeleteOrder(scope.row)" content="删除" placement="top">
  <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:order:remove']" />
</el-tooltip>
```

替换成：

```vue
<el-tooltip content="详情" placement="top">
  <el-button link type="primary" icon="View" @click="openDetail(scope.row)" v-hasPermi="['purchase:order:list']" />
</el-tooltip>
```

删除整段旧编辑弹窗：

```vue
<el-dialog :title="title" v-model="open" width="1320px" top="5vh" class="purchase-order-dialog" append-to-body>
  ...
</el-dialog>
```

新增专用详情弹窗：

```vue
<el-dialog title="采购订单详情" v-model="detailOpen" width="1180px" top="6vh" class="purchase-order-detail-dialog" append-to-body>
  <el-skeleton :loading="detailLoading" animated>
    <template #default>
      <el-descriptions :column="3" border class="detail-summary">
        <el-descriptions-item label="订单号">{{ detailForm.orderNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="采购申请号">{{ detailForm.requestNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="合同号">{{ detailForm.contractNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="项目号">{{ detailForm.projectNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="模具号">{{ detailForm.moldNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detailForm.partnerName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="收货方式">{{ detailForm.receiveModeLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="收货方">{{ detailForm.receivePartyName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="供应商接单">{{ detailForm.supplierConfirmStatusLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="当前阶段">{{ detailForm.currentStageLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="采购员">{{ detailForm.buyerName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="联系方式">{{ detailForm.buyerPhone || "-" }}</el-descriptions-item>
        <el-descriptions-item label="下单日期">{{ parseTime(detailForm.orderDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
        <el-descriptions-item label="预计到货">{{ parseTime(detailForm.expectedDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
        <el-descriptions-item label="订单金额">{{ detailForm.totalAmount ?? "-" }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="3">{{ detailForm.remark || "-" }}</el-descriptions-item>
      </el-descriptions>

      <el-table :data="detailRows" border style="margin-top: 16px" max-height="420">
        <el-table-column type="index" label="序号" width="60" align="center" />
        <el-table-column label="物料编码" prop="materialNo" width="140" show-overflow-tooltip />
        <el-table-column label="物料名称" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="采购申请号" prop="requestNo" width="160" show-overflow-tooltip />
        <el-table-column label="规格型号" prop="specification" width="160" show-overflow-tooltip />
        <el-table-column label="单位" prop="unit" width="80" />
        <el-table-column label="数量" width="110">
          <template #default="scope">{{ formatQuantity(scope.row.quantity) }}</template>
        </el-table-column>
        <el-table-column label="单价" prop="unitPrice" width="120" />
        <el-table-column label="小计" prop="totalPrice" width="120" />
        <el-table-column label="供应商完成度" width="120">
          <template #default="scope">{{ Number(scope.row.supplierProgressPercent || 0) }}%</template>
        </el-table-column>
        <el-table-column label="供应商预计完成" width="150">
          <template #default="scope">{{ parseTime(scope.row.supplierEstFinishTime, "{y}-{m}-{d}") || "-" }}</template>
        </el-table-column>
        <el-table-column label="最新预计到货" width="150">
          <template #default="scope">{{ parseTime(scope.row.latestExpectedDate, "{y}-{m}-{d}") || "-" }}</template>
        </el-table-column>
        <el-table-column label="是否延期" width="100">
          <template #default="scope">
            <el-tag v-if="Number(scope.row.delayFlag || 0) === 1" type="danger">延期</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="延期原因" prop="delayReason" min-width="160" show-overflow-tooltip />
        <el-table-column label="备注" prop="remark" min-width="160" show-overflow-tooltip />
      </el-table>
    </template>
  </el-skeleton>
</el-dialog>
```

- [ ] **Step 3: 添加专用详情数据规范化和打开逻辑**

删掉旧编辑相关函数：

```js
function canEditOrder(row = {}) { ... }
function canDeleteOrder(row = {}) { ... }
async function handleAdd() { ... }
async function handleUpdate(row) { ... }
async function handleDelete(row) { ... }
function submitForm() { ... }
function reset() { ... }
function addDetail() { ... }
function removeDetail(index) { ... }
function handleMaterialChange(index, materialId) { ... }
function calculateRowTotal(index) { ... }
function calculateTotal() { ... }
```

新增下面 3 个函数：

```js
function supplierConfirmStatusLabel(value) {
  const status = Number(value ?? 0);
  if (status === 1) return "已接单";
  if (status === 2) return "已拒绝";
  return "待接单";
}

function receiveModeLabel(value) {
  return value === "direct_to_outsource" ? "直送委外" : "本公司仓库";
}

function normalizeDetailForm(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    requestNo: source.requestNo ?? source.request_no,
    contractNo: source.contractNo ?? source.contract_no,
    projectNo: source.projectNo ?? source.project_no,
    moldNo: source.moldNo ?? source.mold_no,
    partnerName: source.partnerName ?? source.partner_name,
    receiveMode: source.receiveMode ?? source.receive_mode,
    receiveModeLabel: receiveModeLabel(source.receiveMode ?? source.receive_mode),
    receivePartyName: source.receivePartyName ?? source.receive_party_name ?? "本公司",
    supplierConfirmStatus: source.supplierConfirmStatus ?? source.supplier_confirm_status,
    supplierConfirmStatusLabel: supplierConfirmStatusLabel(source.supplierConfirmStatus ?? source.supplier_confirm_status),
    currentStageLabel: source.currentStageLabel ?? source.current_stage_label,
    buyerName: source.buyerName ?? source.buyer_name,
    buyerPhone: source.buyerPhone ?? source.buyer_phone,
    orderDate: source.orderDate ?? source.order_date,
    expectedDate: source.expectedDate ?? source.expected_date,
    totalAmount: source.totalAmount ?? source.total_amount,
    remark: source.remark,
  };
}

async function openDetail(row = {}) {
  if (!row?.id) return;
  detailLoading.value = true;
  detailOpen.value = true;
  try {
    const response = await getPurchaseOrder(row.id);
    const orderData = response.data || response || {};
    detailForm.value = normalizeDetailForm(orderData);
    if (orderData.detailList || orderData.detail_list) {
      detailRows.value = (orderData.detailList || orderData.detail_list || []).map(item => normalizePurchaseOrderDetail(item));
      return;
    }
    const detailResponse = await getPurchaseOrderDetailList(row.id);
    detailRows.value = (detailResponse.data || []).map(item => normalizePurchaseOrderDetail(item));
  } finally {
    detailLoading.value = false;
  }
}
```

- [ ] **Step 4: 清理无用初始化和保留必要查询逻辑**

把 `onMounted`：

```js
onMounted(async () => {
  await Promise.all([getCurrentBuyerInfo(), getContractOptions(), getPartnerOptions(), getOutsourcerOptions(), getMaterialOptions(), loadBuyerDeptOptions()]);
  if (route.query.orderNo && !queryParams.value.orderNo) {
    queryParams.value.orderNo = String(route.query.orderNo);
  }
  if (route.query.requestId && !queryParams.value.requestId) {
    queryParams.value.requestId = Number(route.query.requestId);
  }
  getList();
  if (route.query.fromRequest === "1") {
    ElMessage.warning("采购申请已不再直接转采购订单，请先完成拆单分组与采购决策。");
    router.replace({ path: "/purchase/order", query: route.query.orderNo ? { orderNo: String(route.query.orderNo) } : {} });
  }
});
```

替换成：

```js
onMounted(async () => {
  await getPartnerOptions();
  if (route.query.orderNo && !queryParams.value.orderNo) {
    queryParams.value.orderNo = String(route.query.orderNo);
  }
  if (route.query.requestId && !queryParams.value.requestId) {
    queryParams.value.requestId = Number(route.query.requestId);
  }
  getList();
  if (route.query.fromRequest === "1") {
    ElMessage.warning("采购申请已不再直接转采购订单，请先完成拆单分组与采购决策。");
    router.replace({ path: "/purchase/order", query: route.query.orderNo ? { orderNo: String(route.query.orderNo) } : {} });
  }
});
```

同时删掉整个旧表单样式块：

```css
.purchase-order-form { ... }
.purchase-order-section { ... }
.purchase-order-section-header { ... }
.purchase-order-section-title { ... }
.purchase-order-section-desc { ... }
.purchase-order-grid :deep(.el-form-item) { ... }
.purchase-order-grid :deep(.el-input-number),
.purchase-order-grid :deep(.el-select),
.purchase-order-grid :deep(.el-date-editor.el-input),
.purchase-order-grid :deep(.el-date-editor.el-input__wrapper),
.purchase-order-grid :deep(.el-tree-select) { ... }
.purchase-order-remark-item { ... }
```

替换成只保留详情弹窗需要的样式：

```css
.purchase-order-detail-dialog :deep(.el-dialog) {
  max-width: calc(100vw - 32px);
}

.purchase-order-detail-dialog :deep(.el-dialog__body) {
  max-height: calc(100vh - 180px);
  overflow-y: auto;
}

.detail-summary {
  margin-bottom: 4px;
}
```

- [ ] **Step 5: 运行测试，确认页面已经转绿**

Run:

```powershell
node tests/purchase-order-action-visibility.test.mjs
```

Expected:

```text
(no output)
```

Run:

```powershell
node tests/purchase-order-page.test.mjs
```

Expected:

```text
(no output)
```

- [ ] **Step 6: 提交实现**

```bash
git add ruoyi-fastapi-frontend/src/views/purchase/order/index.vue ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs
git commit -m "refactor: replace purchase order edit dialog with detail dialog"
```

### Task 3: 做最后的回归核查

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue` if cleanup is needed
- Test: `ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs`
- Test: `ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs`

- [ ] **Step 1: 搜索遗留编辑/删除痕迹**

Run:

```powershell
rg -n "handleUpdate|handleDelete|canEditOrder|canDeleteOrder|submitForm|修改采购订单|addPurchaseOrder|updatePurchaseOrder|delPurchaseOrder" src/views/purchase/order/index.vue
```

Expected:

```text
(no matches)
```

- [ ] **Step 2: 搜索详情弹窗关键标识，确认代码结构稳定**

Run:

```powershell
rg -n "openDetail|detailOpen|采购订单详情|getPurchaseOrderDetailList|icon=\"View\"" src/views/purchase/order/index.vue
```

Expected:

```text
至少命中详情按钮、detailOpen、详情弹窗标题、明细接口调用
```

- [ ] **Step 3: 再跑一轮全部采购订单静态测试**

Run:

```powershell
node tests/purchase-order-action-visibility.test.mjs
node tests/purchase-order-page.test.mjs
node tests/purchase-reject-transfer-page.test.mjs
```

Expected:

```text
(all three commands exit 0 with no output)
```

- [ ] **Step 4: 提交最终清理**

```bash
git add ruoyi-fastapi-frontend/src/views/purchase/order/index.vue ruoyi-fastapi-frontend/tests/purchase-order-action-visibility.test.mjs ruoyi-fastapi-frontend/tests/purchase-order-page.test.mjs
git commit -m "test: lock purchase order detail-only workflow"
```
