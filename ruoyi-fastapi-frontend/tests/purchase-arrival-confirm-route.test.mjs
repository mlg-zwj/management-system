import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("arrival confirm inbound action routes to warehouse inbound page", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /path:\s*"\/warehouse\/inbound"/,
    "openInbound should navigate to /warehouse/inbound",
  );
});

test("arrival confirm page seeds order filters from route query", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /route\.query\.orderId/,
    "arrival confirm page should read orderId from route query",
  );
  assert.match(
    source,
    /queryParams\.value\.purchaseOrderId\s*=\s*Number\(route\.query\.orderId\)/,
    "arrival confirm page should seed purchaseOrderId from route query",
  );
  assert.match(
    source,
    /route\.query\.orderNo/,
    "arrival confirm page should read orderNo from route query",
  );
});

test("arrival confirm detail inbound action keeps delivery id", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /deliveryId:\s*Number\(source\.id\s*\|\|\s*0\)/,
    "arrival confirm details should carry the parent delivery id",
  );
  assert.match(
    source,
    /row\.deliveryId\s*\?\?\s*row\.id\s*\?\?\s*activeRow\.value\?\.id/,
    "openInbound should route by delivery id when called from a detail row",
  );
});
