import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));

const pageSource = readFileSync(
  resolve(__dirname, "../src/views/design/order/index.vue"),
  "utf8",
);

const apiSource = readFileSync(
  resolve(__dirname, "../src/api/design/order.js"),
  "utf8",
);

assert.match(apiSource, /url:\s*["']\/design\/order\/list["']/i, "design order api should call the backend list endpoint");
assert.match(apiSource, /export function getDesignOrderDetail\s*\(/, "design order api should expose a detail endpoint");
assert.match(apiSource, /url:\s*`\/design\/order\/\$\{requestId\}`/i, "detail api should call the backend detail endpoint");
assert.match(apiSource, /export function updateDesignOrderItem\s*\(/, "design order api should expose an item update endpoint");
assert.match(apiSource, /url:\s*`\/design\/order\/item\/\$\{detailId\}`/i, "item update api should call the backend update endpoint");

assert.match(pageSource, /listDesignOrder/, "page should load design orders from the dedicated api");
assert.match(pageSource, /getDesignOrderDetail/, "page should request dedicated design order detail data");
assert.match(pageSource, /updateDesignOrderItem/, "page should submit item edits through the dedicated api");
assert.match(pageSource, /详情|璇︽儏/, "page should expose a detail action");
assert.match(pageSource, /el-dialog/, "page should render detail dialog");
assert.match(pageSource, /操作|鎿嶄綔/, "detail dialog should render an action column");
assert.match(pageSource, /修改|淇敼/, "detail dialog should expose an edit action");
assert.match(pageSource, /modifyReason|修改原因|淇敼鍘熷洜/, "detail dialog should collect a modify reason when editing");
assert.match(pageSource, /ChatDotRound|chat/i, "detail dialog should render a chat indicator for supplier communication stages");
assert.doesNotMatch(pageSource, /router\.push\(\s*\{\s*path:\s*["']\/purchase\/request["']/s, "detail action should not jump to purchase request");
