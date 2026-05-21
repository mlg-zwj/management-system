import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const designChangeSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/designChange/apply/index.vue"),
  "utf8",
);
const deliveryChangeSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/system/deliveryChange/index.vue"),
  "utf8",
);
const purchaseRequestSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/request/index.vue"),
  "utf8",
);
const supplierDeliveryExceptionSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/supplierDeliveryException/index.vue"),
  "utf8",
);

assert.match(designChangeSource, /applyPhase4WorkbenchFocus/, "design change page should handle phase4 workbench focus");
assert.match(designChangeSource, /route\.query\.changeNo/, "design change page should read changeNo from route query");
assert.match(designChangeSource, /queryParams\.value\.changeNo\s*=\s*String\(route\.query\.changeNo\)/, "design change page should filter by routed changeNo");

assert.match(deliveryChangeSource, /applyPhase4WorkbenchFocus/, "delivery change page should handle phase4 workbench focus");
assert.match(deliveryChangeSource, /route\.query\.changeNo/, "delivery change page should read changeNo from route query");
assert.match(deliveryChangeSource, /queryParams\.value\.changeNo\s*=\s*String\(route\.query\.changeNo\)/, "delivery change page should filter by routed changeNo");

assert.match(purchaseRequestSource, /focus === 'supplement'/, "purchase request page should recognize supplement focus");
assert.match(purchaseRequestSource, /route\.query\.autoOpen === '1'[\s\S]*focus === 'supplement'|focus === 'supplement'[\s\S]*route\.query\.autoOpen === '1'/, "supplement focus should participate in auto-open routing");

assert.match(supplierDeliveryExceptionSource, /focus !== "exception"/, "supplier delivery exception page should recognize workbench exception focus");
assert.match(supplierDeliveryExceptionSource, /route\.query\.purchaseOrderNo/, "supplier delivery exception page should filter by routed purchase order");
