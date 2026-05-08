import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/design/order/index.vue"),
  "utf8",
);

const apiSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/api/design/order.js"),
  "utf8",
);

assert.match(apiSource, /url:\s*["']\/design\/order\/list["']/i, "design order api should call the backend list endpoint");
assert.match(apiSource, /export function getDesignOrderDetail\s*\(/, "design order api should expose a detail endpoint");
assert.match(apiSource, /url:\s*`\/design\/order\/\$\{requestId\}`/i, "detail api should call the backend detail endpoint");
assert.match(pageSource, /listDesignOrder/, "page should load design orders from the dedicated api");
assert.match(pageSource, /getDesignOrderDetail/, "page should request dedicated design order detail data");
assert.match(pageSource, /label=".*订单号/, "page should render the order number column");
assert.match(pageSource, /label=".*模具号/, "page should render the mold number column");
assert.match(pageSource, /label=".*类型"/, "page should render the type column");
assert.match(pageSource, /label=".*物料数/, "page should render the item count column");
assert.match(pageSource, /label=".*来源"/, "page should render the source column");
assert.match(pageSource, /label=".*状态/, "page should render the status column");
assert.match(pageSource, /label=".*金额"/, "page should render the amount column");
assert.match(pageSource, /label=".*创建时间/, "page should render the created time column");
assert.match(pageSource, /详情/, "page should expose a detail action");
assert.doesNotMatch(pageSource, /router\.push\(\s*\{\s*path:\s*["']\/purchase\/request["']/s, "detail action should not jump to purchase request");
assert.match(pageSource, /el-dialog/, "page should render detail dialog");
assert.match(pageSource, /采购流程进度|供应商决策|完工入库/, "detail dialog should render unified procurement stages");
