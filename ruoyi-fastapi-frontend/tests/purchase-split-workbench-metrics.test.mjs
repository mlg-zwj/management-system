import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue"),
  "utf8",
);

assert.doesNotMatch(
  pageSource,
  /getPurchaseWorkbenchSummary/,
  "split workbench should not display global workbench summary metrics",
);
assert.doesNotMatch(
  pageSource,
  /splitMetrics/,
  "split workbench should not render derived metric cards",
);
assert.doesNotMatch(
  pageSource,
  /class="metric-strip"/,
  "split workbench should not render the metric card section",
);
