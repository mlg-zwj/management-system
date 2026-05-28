import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("production visual screen resizes charts after sidebar layout changes", () => {
  const source = readFileSync(
    resolve(testDir, "../src/views/production/visualScreen/index.vue"),
    "utf8",
  );

  assert.match(source, /import\s+useAppStore\s+from\s+['"]@\/store\/modules\/app['"]/, "visual screen should read sidebar state");
  assert.match(source, /watch\(\s*\(\)\s*=>\s*\[appStore\.sidebar\.opened,\s*appStore\.sidebar\.hide\]/, "visual screen should react to sidebar collapse and hide changes");
  assert.match(source, /function\s+scheduleChartResizeAfterLayoutChange\(\)/, "visual screen should schedule chart resize after layout changes");
  assert.match(source, /LAYOUT_TRANSITION_MS\s*\+\s*40/, "chart resize should run after the sidebar transition finishes");
  assert.match(source, /new\s+ResizeObserver\(/, "visual screen should observe chart container size changes");
});
