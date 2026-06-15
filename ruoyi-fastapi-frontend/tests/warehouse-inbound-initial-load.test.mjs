import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue"),
  "utf8",
);

assert.match(
  source,
  /const loading = ref\(false\)/,
  "warehouse inbound page should not start with a permanent loading mask before the list request starts",
);

assert.match(
  source,
  /async function loadInitialOptions\(\)[\s\S]*Promise\.allSettled\(/,
  "warehouse inbound option requests should be isolated so one permission failure does not abort page initialization",
);

assert.match(
  source,
  /const listPromise = getList\(\)\.catch[\s\S]*await loadInitialOptions\(\);[\s\S]*await listPromise;/,
  "warehouse inbound list request should run independently from optional selector initialization",
);

assert.doesNotMatch(
  source,
  /<el-option\s+label="已取消"\s+:value="2"\s*\/>/,
  "warehouse inbound status filter should not expose cancelled inbound records",
);
