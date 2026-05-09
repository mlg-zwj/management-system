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
assert.doesNotMatch(pageSource, /groupStatus !== 'decision_confirmed'/, "purchase decision page should not hardcode decision_confirmed checks");
