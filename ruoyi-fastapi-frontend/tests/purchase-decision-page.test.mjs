import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/decision/index.vue"),
  "utf8",
);

assert.match(pageSource, /PURCHASE_GROUP_STATUS/, "purchase decision page should use shared group status constants");
assert.match(pageSource, /decisionGroupTagType/, "purchase decision page should use shared decision tag helper");
assert.match(pageSource, /isDecisionConfirmed/, "purchase decision page should use shared decision confirmation helper");
assert.match(pageSource, /route\.query\.groupId/, "purchase decision page should read groupId from route query");
assert.match(pageSource, /openDecisionDrawer\(matched\)/, "purchase decision page should auto-open matched decision group");
assert.match(pageSource, /router\.replace/, "purchase decision page should clear deep-link query after auto-open");
assert.match(pageSource, /delete nextQuery\.groupId/, "purchase decision page should remove groupId after auto-open");
assert.doesNotMatch(pageSource, /groupStatus !== 'decision_confirmed'/, "purchase decision page should not hardcode decision_confirmed checks");
