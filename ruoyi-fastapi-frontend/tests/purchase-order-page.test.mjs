import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/order/index.vue"),
  "utf8",
);

assert.match(pageSource, /route\.query\.requestId/, "purchase order page should read requestId from route query");
assert.match(pageSource, /queryParams\.value\.requestId\s*=\s*Number\(route\.query\.requestId\)/, "purchase order page should seed requestId filter from route query");
assert.match(pageSource, /listPurchaseOrder\(proxy\.addDateRange\(queryParams\.value,\s*dateRange\.value\)\)/, "purchase order page should send query params and delivery date range to order list API");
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
assert.match(pageSource, /supplierConfirmTime/, "purchase order detail should map supplier confirm time");
assert.match(pageSource, /supplierConfirmUserName/, "purchase order detail should map supplier confirm user name");
assert.match(pageSource, /supplierConfirmRemark/, "purchase order detail should map supplier confirm remark");
assert.match(pageSource, /latestExpectedDate/, "purchase order detail should map latest expected date");
assert.match(pageSource, /deliveryRiskStatus/, "purchase order page should map delivery risk status");
assert.match(pageSource, /deliveryRiskLabel/, "purchase order page should map delivery risk label");
assert.match(pageSource, /const dateRange = ref\(\[\]\)/, "purchase order page should keep a delivery date range filter");
assert.match(pageSource, /proxy\.addDateRange\(queryParams\.value,\s*dateRange\.value\)/, "purchase order page should pass delivery date range to list API");
assert.match(pageSource, /prop="supplierConfirmStatus"/, "purchase order page should expose supplier acceptance status filter");
assert.match(pageSource, /prop="status"/, "purchase order page should expose order status filter");
assert.match(pageSource, /label="交期风险"/, "purchase order page should show delivery risk");
assert.match(pageSource, /function deliveryRiskTagType\(status\)/, "purchase order page should style delivery risk tags");
assert.match(pageSource, /label="接单时间"/, "purchase order detail should show supplier confirm time");
assert.match(pageSource, /label="供应商反馈"/, "purchase order detail should show supplier confirm remark");
assert.match(pageSource, /label="最新交期"/, "purchase order detail should show latest expected date");
assert.match(pageSource, /label="交期风险"/, "purchase order detail should show delivery risk");
assert.match(pageSource, /materialMark:\s*source\.materialMark\s*\?\?\s*source\.material_mark/, "purchase order detail rows should normalize material mark");
assert.match(pageSource, /label="材质"\s+prop="materialMark"/, "purchase order detail dialog should render a material mark column");
assert.match(pageSource, /PurchaseDrawingPreviewDialog/, "purchase order page should use the shared drawing preview dialog");
assert.match(pageSource, /drawingPreviewOpen/, "purchase order page should control drawing preview dialog state");
assert.match(pageSource, /openDrawingPreview\(scope\.row\)">预览<\/el-button>/, "purchase order detail rows should open drawings through a preview button");
assert.doesNotMatch(pageSource, /<el-table-column label="合同号"[^>]*prop="contractNo"/, "purchase order list should not show contract no column");
assert.doesNotMatch(pageSource, /<el-table-column label="项目号"[^>]*prop="projectNo"/, "purchase order list should not show project no column");
assert.doesNotMatch(pageSource, /updatePurchaseOrder/, "purchase order page should not keep update API usage");
assert.doesNotMatch(pageSource, /delPurchaseOrder/, "purchase order page should not keep delete API usage");
assert.doesNotMatch(pageSource, /submitForm\(/, "purchase order page should not keep legacy edit submit logic");
