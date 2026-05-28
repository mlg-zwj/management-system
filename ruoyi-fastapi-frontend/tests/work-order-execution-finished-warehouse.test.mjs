import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import assert from "node:assert/strict";

const source = readFileSync(
  resolve("src/views/production/workOrder/execution.vue"),
  "utf8",
);

assert.match(
  source,
  /listScanFinishedWarehouses/,
  "work order execution quality dialog should load finished warehouse options from the dedicated finished warehouse endpoint",
);

assert.doesNotMatch(
  source,
  /listWarehouse\(\{\s*pageNum:\s*1,\s*pageSize:\s*200,\s*warehouseType:\s*5,\s*status:\s*1\s*\}\)/s,
  "work order execution quality dialog should not depend on the warehouse management list permission for finished warehouse options",
);
