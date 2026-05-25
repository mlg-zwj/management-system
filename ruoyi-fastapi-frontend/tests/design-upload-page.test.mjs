import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const page = readFileSync(resolve("src/views/design/upload/index.vue"), "utf8");
const card = readFileSync(resolve("src/views/design/upload/components/UploadResultCard.vue"), "utf8");
const table = readFileSync(resolve("src/views/design/upload/components/UploadPreviewTable.vue"), "utf8");

assert.doesNotMatch(page, /submitDesignUploadChange/);
assert.doesNotMatch(page, /ElMessage\.error\(error\?\.message\s*\|\|\s*"导入失败"\)/);
assert.match(page, /catch\s*\{\s*\/\/ request interceptor shows the backend business error\./);
assert.doesNotMatch(card, /change-submit/);
assert.doesNotMatch(card, /ChangeReasonPanel/);
assert.match(card, /designOrderType/);
assert.match(card, /urgencyLevel/);
assert.match(card, /new_model|designOrderTypeOptions/);
assert.match(card, /normal|urgencyLevelOptions/);
assert.match(table, /milling_surface/);
assert.match(table, /grinding/);
assert.match(table, /chamfer_c/);
assert.match(table, /angle_degree/);
assert.match(table, /deep_cooling/);
assert.doesNotMatch(table, /v-model="row\.material_type"/);
assert.match(table, /el-select/);
assert.match(table, /国产/);
assert.match(table, /进口/);
assert.match(table, /是/);
assert.match(table, /否/);
