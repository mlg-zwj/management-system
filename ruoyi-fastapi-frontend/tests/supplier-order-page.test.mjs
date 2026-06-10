import assert from "node:assert/strict";
import fs from "node:fs";

const supplierOrderPage = fs.readFileSync("src/views/supplier/order/index.vue", "utf8");
const mainTableTemplate = supplierOrderPage.slice(
  supplierOrderPage.indexOf('<el-table v-loading="loading" :data="orderList">'),
  supplierOrderPage.indexOf("<pagination")
);

assert.match(
  supplierOrderPage,
  /@click="handleAccept\(scope\.row\)">确认接单<\/el-button>/
);

assert.match(
  supplierOrderPage,
  /@click="handleReject\(scope\.row\)">拒绝<\/el-button>/
);

assert.match(
  supplierOrderPage,
  /partNo:\s*source\.materialNo\s*\?\?\s*source\.material_no\s*\?\?\s*source\.partNo\s*\?\?\s*source\.part_no,/
);

assert.doesNotMatch(
  mainTableTemplate,
  /<el-table-column label="零件号" align="center" prop="partNo" min-width="180" show-overflow-tooltip \/>/
);

assert.doesNotMatch(
  mainTableTemplate,
  /<el-table-column label="项目号" align="center" prop="projectNo" width="140" show-overflow-tooltip \/>/
);

assert.match(supplierOrderPage, /type="selection"/);
assert.match(supplierOrderPage, /发货所选明细/);
assert.match(supplierOrderPage, /openShipmentFromSelectedDetails/);
assert.match(supplierOrderPage, /listSupplierDeliveryAvailableDetails/);
assert.match(supplierOrderPage, /listSupplierDeliveryAvailableDestinations/);
assert.match(supplierOrderPage, /addSupplierDelivery/);
assert.match(supplierOrderPage, /purchaseOrderDetailId:\s*item\.id/);
