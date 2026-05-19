import assert from "node:assert/strict";
import fs from "node:fs";

const supplierOrderPage = fs.readFileSync("src/views/supplier/order/index.vue", "utf8");

assert.match(
  supplierOrderPage,
  /<el-button\s+v-if="scope\.row\.supplierConfirmStatus === 0"\s+link\s+type="success"\s+@click="handleAccept\(scope\.row\)">确认接单<\/el-button>/
);

assert.match(
  supplierOrderPage,
  /<el-button\s+v-if="scope\.row\.supplierConfirmStatus !== 2"\s+link\s+type="danger"\s+@click="handleReject\(scope\.row\)">拒绝<\/el-button>/
);
