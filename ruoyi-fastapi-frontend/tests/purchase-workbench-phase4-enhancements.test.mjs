import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const workbenchSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/workbench/index.vue"),
  "utf8",
);

const apiSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/api/purchase/workbench.js"),
  "utf8",
);

assert.match(apiSource, /getPurchaseWorkbenchSummary/, "workbench API should expose summary for phase4 enhancements");
assert.match(workbenchSource, /getPurchaseWorkbenchSummary/, "purchase workbench should load summary data");
assert.match(workbenchSource, /enhancementItems/, "purchase workbench should render phase4 enhancement items");
assert.match(workbenchSource, /openWorkbenchTodo/, "purchase workbench should navigate from enhancement todo items");
assert.match(workbenchSource, /流程增强/, "purchase workbench should label phase4 enhancement items clearly");
assert.match(workbenchSource, /异常旁路/, "purchase workbench should describe exception bypass in phase4 enhancements");
