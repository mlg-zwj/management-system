import assert from "node:assert/strict";
import fs from "node:fs";

const partApi = fs.readFileSync("src/api/system/part.js", "utf8");
const partPage = fs.readFileSync("src/views/system/part/index.vue", "utf8");

assert.match(partApi, /export function batchLaunchPartOutsource\(data\)/);
assert.match(partApi, /url:\s*'\/system\/part\/batch-launch-part-outsource'/);

assert.match(partPage, />发送委外<\/el-button>/);
assert.match(partPage, /outsourcing:\s*\{\s*label:\s*"委外中"/);
assert.match(partPage, /:disabled="multiple" @click="handleBatchLaunchPartOutsource"/);
assert.match(partPage, /batchLaunchPartOutsource/);
assert.match(partPage, /partIds:\s*selectedIds/);
assert.match(partPage, /successCount/);
assert.match(partPage, /createdCount/);
assert.match(partPage, /existingCount/);
assert.match(partPage, /failedCount/);
