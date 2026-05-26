import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("supplier delivery api exposes available delivery plans", () => {
  const source = readFileSync(
    resolve("src/api/supplier/delivery.js"),
    "utf8",
  );

  assert.match(source, /\/supplier\/delivery\/available-plans/);
  assert.match(source, /listSupplierDeliveryAvailablePlans/);
});

test("supplier delivery page uses delivery plan destination fields", () => {
  const source = readFileSync(
    resolve("src/views/supplier/delivery/index.vue"),
    "utf8",
  );

  assert.match(source, /availablePlanList/);
  assert.match(source, /addressSnapshot/);
  assert.match(source, /receiveMode/);
});
