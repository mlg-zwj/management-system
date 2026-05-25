import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue"),
  "utf8",
);

assert.match(source, /label="材质"|label="鏉愯川"/, "warehouse inbound detail table should call materialName 材质");
assert.match(
  source,
  /materialName:\s*material\?\.materialName\s*\?\?\s*source\.materialName\s*\?\?\s*source\.material_name\s*\?\?\s*detail\.materialName/s,
  "warehouse inbound details should prefer the material master materialName for material name",
);
assert.match(
  source,
  /materialName:\s*source\.materialName\s*\?\?\s*source\.material_name/s,
  "warehouse inbound material options should use explicit materialName fields",
);
assert.doesNotMatch(
  source,
  /parseInventoryIdentityKey|parsedIdentity/,
  "warehouse inbound page should not derive material fields from inventory identity",
);
