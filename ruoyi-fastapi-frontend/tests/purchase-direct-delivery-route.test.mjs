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

test("direct delivery EO import matches purchase detail by mold and part number", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/directDelivery/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /const partNo = getString\(item, \["part_no", "partNo", "materialNo", "material_no"\]\);/,
    "EO part_no should be parsed into a dedicated partNo field",
  );
  assert.match(
    source,
    /if \(row\.partNo && !sameText\(detail\.partNo, row\.partNo\)\) continue;/,
    "EO import should match purchase detail by partNo, not materialNo",
  );
  assert.doesNotMatch(
    source,
    /if \(row\.materialNo && detail\.materialNo !== row\.materialNo\) continue;/,
    "EO import should not require part_no to equal purchase materialNo",
  );
});

test("direct delivery EO import diagnoses unconfirmed purchase orders", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/purchase/directDelivery/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /listPurchaseOrder\(\{ pageNum: 1, pageSize: 1000 \}\)/,
    "EO import should load purchase orders broadly enough for diagnostics",
  );
  assert.match(
    source,
    /function isDirectToOutsourceOrder\(receiveMode\) \{\s*return receiveMode === "direct_to_outsource";/s,
    "EO import should keep direct-to-outsource as the importable receive mode",
  );
  assert.match(
    source,
    /采购订单收货方式不是直送委外，请先在 \/purchase\/order 调整收货方式/,
    "EO import should explain when the matching purchase order is not a direct-to-outsource order",
  );
  assert.match(
    source,
    /\.filter\(item => item\.status !== 4\)/,
    "EO import diagnostics should exclude only cancelled orders from the matching pool",
  );
  assert.match(
    source,
    /function isImportableOrderStatus\(status\) \{\s*return \[1, 2, 3\]\.includes\(Number\(status\)\);/s,
    "EO import should keep backend-compatible importable status rules",
  );
  assert.match(
    source,
    /采购订单未确认，请先在 \/purchase\/order 完成确认/,
    "EO import should explain when the matching purchase order is not confirmed",
  );
});
