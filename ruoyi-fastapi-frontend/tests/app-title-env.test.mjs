import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));
const expectedTitle = "模具项目管理系统";
const envFiles = [".env.development", ".env.production", ".env.docker", ".env.staging"];

for (const envFile of envFiles) {
  test(`${envFile} uses the mold project management title`, () => {
    const source = readFileSync(resolve(testDir, `../${envFile}`), "utf8");

    assert.match(
      source,
      new RegExp(`^VITE_APP_TITLE\\s*=\\s*${expectedTitle}$`, "m"),
      `${envFile} should expose the shared app title`,
    );
    assert.doesNotMatch(source, /vfadmin管理系统/, `${envFile} should not keep the old title`);
  });
}
