import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("scan work order requires login before protected report actions", () => {
  const source = readFileSync(
    resolve(testDir, "../src/views/scan/workOrder/index.vue"),
    "utf8",
  );

  assert.match(source, /import \{ getToken \} from '@\/utils\/auth'/, "scan page should read the current token");
  assert.match(source, /const router = useRouter\(\)/, "scan page should be able to navigate to login");
  assert.match(
    source,
    /function ensureScanActionAuthenticated\(\)[\s\S]*router\.push\(\{[\s\S]*path:\s*'\/login'[\s\S]*redirect:\s*route\.fullPath/,
    "protected scan actions should redirect to login and keep the current scan page as redirect",
  );

  const openProcedureBlock = source.match(/async function openProcedureWorkReport\(\) \{[\s\S]*?\n\}/)?.[0] || "";
  assert.match(
    openProcedureBlock,
    /if \(!ensureScanActionAuthenticated\(\)\) \{[\s\S]*return/,
    "opening procedure report should not call protected APIs before login",
  );

  const openWorkOrderBlock = source.match(/function openWorkOrderActionDialog\(\) \{[\s\S]*?\n\}/)?.[0] || "";
  assert.match(
    openWorkOrderBlock,
    /if \(!ensureScanActionAuthenticated\(\)\) \{[\s\S]*return/,
    "opening work order report should require login before showing a protected action form",
  );

  const openWorkReportBlock = source.match(/async function openWorkReportDialog\(reportType\) \{[\s\S]*?\n\}/)?.[0] || "";
  assert.match(
    openWorkReportBlock,
    /if \(!ensureScanActionAuthenticated\(\)\) \{[\s\S]*return/,
    "opening typed work report should require login before loading protected options",
  );

  const submitWorkReportBlock = source.match(/async function submitWorkReport\(\) \{[\s\S]*?\n\}/)?.[0] || "";
  assert.match(
    submitWorkReportBlock,
    /if \(!ensureScanActionAuthenticated\(\)\) \{[\s\S]*return/,
    "submitting work order report should require login before protected write APIs",
  );

  const submitProcedureBlock = source.match(/async function submitProcedureReport\(\) \{[\s\S]*?\n\}/)?.[0] || "";
  assert.match(
    submitProcedureBlock,
    /if \(!ensureScanActionAuthenticated\(\)\) \{[\s\S]*return/,
    "submitting procedure report should require login before protected write APIs",
  );
});
