import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("direct delivery page seeds purchase order filter from route query", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/directDelivery/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /route\.query\.orderId/,
    "direct delivery page should read orderId from route query",
  );
  assert.match(
    source,
    /queryParams\.value\.purchaseOrderId\s*=\s*Number\(route\.query\.orderId\)/,
    "direct delivery page should seed purchaseOrderId from route query",
  );
});
