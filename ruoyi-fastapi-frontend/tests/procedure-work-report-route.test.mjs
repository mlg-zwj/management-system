import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("procedure work report route highlights its own sidebar menu", () => {
  const source = readFileSync(
    resolve(testDir, "../src/router/index.js"),
    "utf8",
  );
  const routeBlock = source.match(/name:\s*'ProcedureWorkReport'[\s\S]*?meta:\s*\{[^}]+\}/)?.[0] || "";

  assert.ok(routeBlock, "ProcedureWorkReport route should be present");
  assert.match(
    routeBlock,
    /activeMenu:\s*'\/production\/procedureWorkReport'/,
    "procedure work report should highlight 工序报工 in the sidebar",
  );
  assert.doesNotMatch(
    routeBlock,
    /activeMenu:\s*'\/production\/workOrder'/,
    "procedure work report should not keep 工单管理 highlighted",
  );
});
