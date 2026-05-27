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

test("arrival confirm detail table uses material fields as imported part fields", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    new RegExp('<el-table-column prop="materialNo" label="\\u96f6\\u4ef6\\u7f16\\u53f7"'),
    "arrival confirm detail table should label materialNo as the imported part code",
  );
  assert.match(
    source,
    new RegExp('<el-table-column prop="materialName" label="\\u96f6\\u4ef6\\u540d\\u79f0"'),
    "arrival confirm detail table should label materialName as the imported part name",
  );
  assert.doesNotMatch(
    source,
    new RegExp('<el-table-column prop="partNo" label="\\u96f6\\u4ef6\\u7f16\\u53f7"'),
    "arrival confirm detail table should not bind the imported part code column to partNo",
  );
});

test("arrival confirm detail table does not show source cumulative arrival or inbound columns", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );
  const detailTable = source.match(/<el-table :data="form\.confirmDetails"[\s\S]*?<\/el-table>/)?.[0] || "";

  assert.ok(detailTable, "arrival confirm detail table should be present");
  assert.doesNotMatch(
    detailTable,
    /prop="arrivalConfirmedQty"/,
    "detail table should not display source cumulative arrival quantity",
  );
  assert.doesNotMatch(
    detailTable,
    /prop="receivedQty"/,
    "detail table should not display source cumulative inbound quantity",
  );
});

test("arrival confirm action is disabled after arrival confirmation completes", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /:disabled="!canConfirmArrival\(row\)"/,
    "list action should be disabled when a delivery can no longer be arrival-confirmed",
  );
  assert.match(
    source,
    /row\.arrivalStatus\s*!==\s*"arrival_confirmed"\s*&&\s*Number\(row\.pendingArrivalQty\s*\|\|\s*0\)\s*>\s*0/,
    "arrival confirmation should only be allowed before completion while pending quantity remains",
  );
  assert.match(
    source,
    /if\s*\(!canConfirmArrival\(detail\.value\)\)/,
    "submitArrival should guard against repeated confirmation from an already-open drawer",
  );
});
