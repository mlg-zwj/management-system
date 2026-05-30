import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));

test("warehouse inbound material mark never falls back to material name", () => {
  const source = readFileSync(
    resolve(__dirname, "../src/views/warehouse/inbound/index.vue"),
    "utf8",
  );

  assert.doesNotMatch(
    source,
    /materialMark:\s*[^\n]*(materialName|material_name)/,
    "materialMark should only use real material mark fields",
  );
  assert.doesNotMatch(
    source,
    /materialMark:\s*material\.materialMark\s*\|\|\s*material\.materialName/,
    "manual material selection should not display materialName as materialMark",
  );
});
