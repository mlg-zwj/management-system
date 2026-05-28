import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("default layout matches the local white sidebar style", () => {
  const source = readFileSync(resolve(testDir, "../src/settings.js"), "utf8");

  assert.match(source, /sideTheme:\s*'theme-light'/, "default sidebar theme should be light");
  assert.match(source, /tagsView:\s*false/, "default tags view should be hidden");
  assert.match(source, /sidebarLogo:\s*false/, "default sidebar logo should be hidden");
});
