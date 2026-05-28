import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("production visual screen header actions are wired", () => {
  const source = readFileSync(
    resolve(testDir, "../src/views/production/visualScreen/index.vue"),
    "utf8",
  );

  assert.match(source, /@click="showPhasePlanComingSoon"/, "phase plan button should show an explicit pending-development prompt");
  assert.match(source, /ElMessage\.info\('阶段方案功能暂未开发'\)/, "phase plan action should tell users the feature is not developed yet");
  assert.match(source, /@click="exportCurrentSnapshot"/, "snapshot button should export the current board");
  assert.match(source, /function\s+exportCurrentSnapshot\(\)/, "snapshot export handler should exist");
  assert.match(source, /document\.getElementById\('screen'\)/, "snapshot export should target the visual screen board");
  assert.match(source, /sourceCanvas\.toDataURL\('image\/png'\)/, "snapshot export should preserve ECharts canvases as images");
  assert.match(source, /link\.download\s*=\s*fileName/, "snapshot export should download a generated PNG file");
});
