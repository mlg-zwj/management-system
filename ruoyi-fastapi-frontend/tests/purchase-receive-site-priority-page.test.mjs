import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/receiveSitePriority/index.vue"),
  "utf8",
);

assert.match(pageSource, /<el-pagination/, "receive site priority page should render pagination");
assert.match(pageSource, /pageNum/, "receive site priority page should track current page");
assert.match(pageSource, /pageSize/, "receive site priority page should track page size");
assert.match(pageSource, /totalRows|total/, "receive site priority page should track total rows");
assert.match(pageSource, /handleCurrentChange/, "receive site priority page should support page switching");
assert.match(pageSource, /handleSizeChange/, "receive site priority page should support page size changes");
