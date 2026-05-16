import fs from "node:fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("src/views/purchase/order/index.vue", "utf8");
const api = fs.readFileSync("src/api/purchase/rejectTransfer.js", "utf8");
const supplierPage = fs.readFileSync("src/views/supplier/order/index.vue", "utf8");

assert.match(page, /处理拒单/);
assert.match(page, /canHandleRejectTransfer/);
assert.match(page, /confirmRejectTransfer/);
assert.match(api, /\/purchase\/reject-transfer\/list/);
assert.match(api, /\/purchase\/reject-transfer\/.*\/confirm/);
assert.match(supplierPage, /inputValidator/);
