import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/master/price/steel/index.vue"),
  "utf8",
);

assert.match(pageSource, /formatSpecification\(row\.specification\)/, "steel price page should format displayed specification");
assert.match(pageSource, /isProcurecrabCategoryCode/, "steel price page should hide ProcureCrab category codes");
assert.match(pageSource, /return "-"/, "steel price page should show blank specifications as dash");

