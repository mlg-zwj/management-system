import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue"),
  "utf8",
);

assert.match(pageSource, /function receiveModeDisplayLabel\(receiveMode\)/, "split workbench should define a readable receive mode label helper");
assert.match(pageSource, /return "直送委外加工商";/, "split workbench should show a readable outsource receive mode label");
assert.match(pageSource, /return "本公司仓库";/, "split workbench should show a readable company warehouse receive mode label");
assert.match(pageSource, /return "待确认";/, "split workbench should show a readable fallback receive mode label");
