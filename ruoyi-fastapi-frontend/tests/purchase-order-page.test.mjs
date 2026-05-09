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
