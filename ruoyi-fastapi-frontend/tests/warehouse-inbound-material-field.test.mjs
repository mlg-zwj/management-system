import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue"),
  "utf8",
);

assert.match(source, /label="材质"|label="鏉愯川"/, "warehouse inbound detail table should display a material mark column");
assert.match(source, /prop="materialMark"/, "warehouse inbound material mark column should use materialMark");
assert.match(source, /label="物料名称"|label="鐗╂枡鍚嶇О"/, "warehouse inbound detail table should call the selected material column 物料名称");
assert.doesNotMatch(source, /label="物料选择"|label="鐗╂枡閫夋嫨"/, "warehouse inbound detail table should not call the selected material column 物料选择");
assert.match(
  source,
  /:label="formatDetailMaterialName\(item\)"/,
  "warehouse inbound material options should display the material master part name",
);
assert.match(
  source,
  /function formatDetailMaterialName\(detail = \{\}\) \{\s*return detail\.boardPartName \|\| detail\.partName \|\| detail\.materialName \|\| detail\.materialNo \|\| "-";\s*\}/s,
  "warehouse inbound material name should prefer the material master part name",
);
assert.match(
  source,
  /function formatDetailMaterialNo\(detail = \{\}\) \{\s*return detail\.boardPartCode \|\| detail\.materialNo \|\| "-";\s*\}/s,
  "warehouse inbound material no should prefer the material master part code",
);
assert.match(
  source,
  /label="模具编号"|label="妯″叿缂栧彿"/,
  "warehouse inbound detail table should display mold no instead of mold/part",
);
assert.match(
  source,
  /function formatDetailMoldNo\(detail = \{\}\) \{\s*return detail\.moldNo \|\| "-";\s*\}/s,
  "warehouse inbound mold column should display mold no only",
);
assert.doesNotMatch(
  source,
  /label="模具\/零件"|label="妯″叿\/闆朵欢"/,
  "warehouse inbound detail table should not display the old mold/part column label",
);
assert.match(
  source,
  /materialName:\s*source\.materialName\s*\?\?\s*source\.material_name\s*\?\?\s*detail\.materialName\s*\?\?\s*material\?\.boardPartName\s*\?\?\s*material\?\.partName\s*\?\?\s*material\?\.materialName/s,
  "warehouse inbound material name should keep the source detail name before falling back to material master part fields",
);
assert.match(
  source,
  /materialMark:\s*source\.materialMark\s*\?\?\s*source\.material_mark\s*\?\?\s*detail\.materialMark\s*\?\?\s*material\?\.materialName/s,
  "warehouse inbound material mark should come from explicit material mark or material master materialName",
);
assert.match(
  source,
  /boardPartName:\s*source\.boardPartName\s*\?\?\s*source\.board_part_name\s*\?\?\s*detail\.boardPartName\s*\?\?\s*material\?\.boardPartName/s,
  "warehouse inbound details should fill part name from the material master",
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
