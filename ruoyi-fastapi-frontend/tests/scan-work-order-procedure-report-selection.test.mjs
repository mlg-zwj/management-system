import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("scan procedure report defaults to current operation group and tolerates empty operator", () => {
  const source = readFileSync(
    resolve(testDir, "../src/views/scan/workOrder/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /function preferredProcedureRow\(\) \{[\s\S]*activeOperationGroup\.value\?\.name[\s\S]*activeRows\.find\(\(item\) => defaultProcedureAction\(item\)\)/,
    "procedure report dialog should prefer the currently selected operation group",
  );
  assert.match(
    source,
    /function preferredOperationGroup\(groups = operationGroups\.value\) \{[\s\S]*groups\.find\(\(group\) => group\.rows\.some\(\(row\) => !isOperationRowCompleted\(row\)\)\) \|\| groups\[groups\.length - 1\]/,
    "scan workbench should auto-focus the first operation group that is not fully completed",
  );
  assert.match(
    source,
    /@click="selectOperationGroup\(group\.key\)"/,
    "manual operation group clicks should go through a selection handler",
  );
  assert.match(
    source,
    /manualOperationGroupSelected\.value = false[\s\S]*preferredOperationGroup\(groups\)\?\.key/,
    "workbench refresh should be able to return to the preferred current operation group",
  );
  assert.match(
    source,
    /const firstActionable = preferredProcedureRow\(\) \|\| procedureRows\.value\[0\]/,
    "loading procedure rows should use the preferred current-group row before falling back",
  );
  assert.match(
    source,
    /if \(operator !== undefined && operator !== '' && item\.operator !== operator\) return false/,
    "empty operator selection should not prevent matching the selected procedure row",
  );
  assert.match(
    source,
    /const latestInternalReport = \['start', 'progress', 'complete', 'quality', 'pause'\]\.includes\(latestReportType\)[\s\S]*isOutsourced: latestInternalReport[\s\S]*\? false/,
    "latest internal reports should override stale outsourced flags in scan procedure rows",
  );
});
