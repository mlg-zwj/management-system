import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("purchase delivery plan api exposes split receipt and company confirm endpoints", () => {
  const source = readFileSync(
    resolve("src/api/purchase/deliveryPlan.js"),
    "utf8",
  );

  assert.match(source, /\/purchase\/delivery-plan\/list/);
  assert.match(source, /\/purchase\/delivery-plan\/split/);
  assert.match(source, /\/purchase\/delivery-plan\/processor-receipt/);
  assert.match(source, /\/purchase\/delivery-plan\/company-confirm/);
});

test("purchase delivery plan page contains virtual price fields", () => {
  const source = readFileSync(
    resolve("src/views/purchase/deliveryPlan/index.vue"),
    "utf8",
  );

  assert.match(source, /purchaseInPrice/);
  assert.match(source, /outsourceOutPrice/);
  assert.match(source, /priceDiffReason/);
  assert.match(source, /companyConfirm/);
});
