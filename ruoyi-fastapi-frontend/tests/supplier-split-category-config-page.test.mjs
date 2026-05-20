import fs from "fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("ruoyi-fastapi-frontend/src/views/master/supplierSplitCategoryConfig/index.vue", "utf8");

assert.match(page, /materialCategory/);
assert.match(page, /categoryName/);
assert.match(page, /enabled/);
assert.match(page, /priorityNo/);
