import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/master/material/index.vue"),
  "utf8",
);

const operationColumnStart = source.indexOf("material-table__action-column");
const operationColumnEnd = source.indexOf("<pagination", operationColumnStart);
const operationColumn = source.slice(operationColumnStart, operationColumnEnd);

assert.ok(operationColumnStart > -1, "material page should have an operation column");
assert.doesNotMatch(operationColumn, /icon="Connection"|handleSupplierConfig/, "operation column should not show supplier config buttons");
assert.doesNotMatch(operationColumn, /VideoPause|RefreshRight|handleDisable|handleEnable/, "operation column should not show disable or enable buttons");
