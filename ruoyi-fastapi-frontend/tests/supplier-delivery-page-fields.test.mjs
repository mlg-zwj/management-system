import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("supplier delivery page removes purchase-order display and uses materialNo fields", () => {
  const source = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue"),
    "utf8",
  );

  assert.doesNotMatch(source, /label="采购单号"/);
  assert.doesNotMatch(source, /placeholder="搜索采购单号/);
  assert.doesNotMatch(source, /prop="partNo"/);
  assert.match(source, /prop="materialNo"/);
});

test("supplier delivery page requires destination before detail selection", () => {
  const pageSource = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/views/supplier/delivery/index.vue"),
    "utf8",
  );
  const apiSource = readFileSync(
    resolve("ruoyi-fastapi-frontend/src/api/supplier/delivery.js"),
    "utf8",
  );

  assert.match(apiSource, /\/supplier\/delivery\/available-destinations/);
  assert.match(apiSource, /\/supplier\/delivery\/available-details/);
  assert.match(pageSource, /selectedDestinationKey/);
  assert.match(pageSource, /destinationKey:\s*selectedDestinationKey\.value/);
  assert.match(pageSource, /receiveMode:\s*destination\.receiveMode/);
  assert.match(pageSource, /receiveSiteId:\s*destination\.receiveSiteId/);
  assert.match(pageSource, /sourceDirectDeliveryId:\s*item\.sourceDirectDeliveryId/);
  assert.match(pageSource, /请先选择送货去向/);
});
