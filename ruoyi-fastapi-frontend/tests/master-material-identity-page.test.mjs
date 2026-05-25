import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/master/material/index.vue"),
  "utf8",
);
const tableStart = pageSource.indexOf("<el-table");
const tableEnd = pageSource.indexOf("</el-table>", tableStart);
const tableMarkup = pageSource.slice(tableStart, tableEnd);

assert.match(pageSource, /boardPartCode/, "material page should show part code");
assert.match(pageSource, /inventoryIdentityKey/, "material page should keep inventory identity key available for submit payloads");
assert.match(pageSource, /stockQuantity/, "material page should show stock quantity");
assert.doesNotMatch(
  tableMarkup,
  /material-batch-context-column|label="批次依据"/,
  "material page table should hide batch basis column",
);
assert.doesNotMatch(
  tableMarkup,
  /material-identity-column|label="库存身份"/,
  "material page table should hide inventory identity column",
);
assert.doesNotMatch(
  pageSource,
  /parseInventoryIdentityKey|parsedIdentity|segment\.startsWith\("part:"\)/,
  "material page should not derive aligned fields from inventory identity",
);

assert.match(
  pageSource,
  /boardPartCode:\s*source\.boardPartCode\s*\?\?\s*source\.board_part_code\s*\?\?\s*""/s,
  "material page should use explicit backend part code fields",
);

assert.match(
  pageSource,
  /boardPartName:\s*source\.boardPartName\s*\?\?\s*source\.board_part_name\s*\?\?\s*source\.materialName\s*\?\?\s*source\.material_name/s,
  "material page should use explicit backend part name fields",
);

assert.match(
  pageSource,
  /label="材质"|label="鏉愯川"/,
  "material page should call the material column 材质",
);

assert.match(
  pageSource,
  /materialName:\s*source\.materialName\s*\?\?\s*source\.material_name/s,
  "material page should display explicit materialName as 材质",
);
