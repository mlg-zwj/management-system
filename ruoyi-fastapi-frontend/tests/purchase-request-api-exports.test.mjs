import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("purchase request api exports supplier matching functions used by request page", () => {
  const source = readFileSync(resolve("src/api/purchase/request.js"), "utf8");

  assert.match(source, /export function matchPurchaseRequestSuppliers/);
  assert.match(source, /export function matchPurchaseRequestDetailSuppliers/);
  assert.match(source, /export function listPurchaseRequestDetailSupplierCandidates/);
  assert.match(source, /export function listPurchaseRequestDetailSupplierDecisions/);
  assert.match(source, /export function confirmPurchaseRequestDetailSupplier/);
});
