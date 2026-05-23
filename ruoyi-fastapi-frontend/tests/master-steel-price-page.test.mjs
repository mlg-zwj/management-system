import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/master/price/steel/index.vue"),
  "utf8",
);

assert.match(pageSource, /formatSpecification\(row\.specification\)/, "steel price page should format displayed specification");
assert.match(pageSource, /isProcurecrabCategoryCode/, "steel price page should hide ProcureCrab category codes");
assert.match(pageSource, /return "-"/, "steel price page should show blank specifications as dash");
assert.match(pageSource, /supplierIds/, "steel price page should carry supplier ids");
assert.match(pageSource, /supplierList/, "steel price page should render supplier list data");
assert.match(pageSource, /multiple/, "steel price page should allow multiple suppliers");
assert.match(pageSource, /clearable/, "steel price page should allow clearing all suppliers");
assert.match(pageSource, /categoryName:\s*"钢料"/, "steel price page should only load steel suppliers");
assert.match(pageSource, /listDesignDensity/, "steel price page should load material marks from design density");
assert.match(pageSource, /v-model="form\.materialMark"[\s\S]*materialMarkOptions/, "steel price material form field should be a density-backed select");
assert.doesNotMatch(pageSource, /prop="materialMark"><el-input v-model="form\.materialMark"/, "steel price material form field should not be a free text input");
assert.doesNotMatch(pageSource, /<el-table-column label="名称" prop="materialName"/, "steel price list should not display material name");
assert.doesNotMatch(pageSource, /supplierIds:\s*\[\{\s*required/, "steel price page should not require a supplier");
assert.doesNotMatch(pageSource, /v-model="form\.supplierId"/, "steel price page should not be single-supplier only");
assert.match(pageSource, /v-model="queryParams\.materialMark"[\s\S]*materialMarkOptions/, "steel price material query field should be a density-backed select");
assert.doesNotMatch(pageSource, /<el-input v-model="queryParams\.materialMark"/, "steel price material query field should not be a free text input");
assert.doesNotMatch(pageSource, /allow-create/, "steel price material select should not allow creating new material marks");
