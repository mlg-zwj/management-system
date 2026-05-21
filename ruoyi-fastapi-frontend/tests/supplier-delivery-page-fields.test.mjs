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
