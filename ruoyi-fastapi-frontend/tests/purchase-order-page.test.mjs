import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/order/index.vue"),
  "utf8",
);

assert.match(pageSource, /route\.query\.requestId/, "purchase order page should read requestId from route query");
assert.match(pageSource, /queryParams\.value\.requestId\s*=\s*Number\(route\.query\.requestId\)/, "purchase order page should seed requestId filter from route query");
assert.match(pageSource, /listPurchaseOrder\(queryParams\.value\)/, "purchase order page should send queryParams to order list API");
assert.match(pageSource, /path:\s*"\/purchase\/arrival-confirm\/index"/, "purchase order page should route warehouse orders to arrival confirm");
assert.match(pageSource, /path:\s*"\/purchase\/directDelivery\/index"/, "purchase order page should route direct orders to direct delivery");
assert.match(pageSource, /currentStageLabel/, "purchase order page should show current stage label");
assert.match(pageSource, /deliveryQuantity/, "purchase order page should show delivery quantity");
assert.match(pageSource, /arrivalConfirmedQuantity/, "purchase order page should show arrival quantity");
assert.match(pageSource, /inboundQuantity/, "purchase order page should show inbound quantity");
