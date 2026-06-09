import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");

test("mold outsource launch has a hidden result route fallback", () => {
  const routerSource = readFileSync(
    resolve(rootDir, "src/router/index.js"),
    "utf8",
  );
  const moldSource = readFileSync(
    resolve(rootDir, "src/views/system/mold/index.vue"),
    "utf8",
  );

  assert.match(
    moldSource,
    /path:\s*"\/entrust\/project"/,
    "mold management should navigate to entrust project after launching mold outsource",
  );
  assert.match(
    routerSource,
    /path:\s*'\/entrust\/project'[\s\S]*?hidden:\s*true[\s\S]*?permissions:\s*\['system:mold:edit'\]/,
    "users who can launch mold outsource should have a hidden /entrust/project result route",
  );
  assert.match(
    routerSource,
    /component:\s*\(\)\s*=>\s*import\('@\/views\/entrust\/project\/index\.vue'\)/,
    "fallback route should render the entrust project page",
  );
});
