import fs from "node:fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("src/views/purchase/order/index.vue", "utf8");
const api = fs.readFileSync("src/api/purchase/rejectTransfer.js", "utf8");
const supplierPage = fs.readFileSync("src/views/supplier/order/index.vue", "utf8");

assert.match(page, /处理拒单|澶勭悊鎷掑崟/);
assert.match(page, /canHandleRejectTransfer/);
assert.match(page, /confirmRejectTransfer/);
assert.match(page, /rejectTransferTaskId|reject_transfer_task_id/);
assert.match(page, /getRejectTransferTask\(resolvedTaskId\)|getRejectTransferTask\(taskId\)/);
assert.match(api, /\/purchase\/reject-transfer\/list/);
assert.match(api, /\/purchase\/reject-transfer\/.*\/confirm/);
assert.match(supplierPage, /inputValidator/);
