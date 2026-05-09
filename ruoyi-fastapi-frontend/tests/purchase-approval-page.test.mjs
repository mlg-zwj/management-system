import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/approval/index.vue"),
  "utf8",
);

const apiSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/api/purchase/approval.js"),
  "utf8",
);

assert.match(pageSource, /采购审批详情/, "purchase approval page should include detail dialog");
assert.match(pageSource, /listPurchaseApprovalTodo/, "purchase approval page should load purchase approval todo list");
assert.match(pageSource, /approvePurchaseApprovalTask/, "purchase approval page should support approve action");
assert.match(pageSource, /rejectPurchaseApprovalTask/, "purchase approval page should support reject action");
assert.match(pageSource, /sourceMode/, "purchase approval page should distinguish workflow and legacy pending rows");
assert.match(pageSource, /requestId/, "purchase approval page should support request-based detail and actions");
assert.match(pageSource, /useRoute/, "purchase approval page should read route query for deep links");
assert.match(pageSource, /route\.query\.requestId/, "purchase approval page should support requestId deep link");
assert.match(pageSource, /getPurchaseApprovalRequestDetail/, "purchase approval page should fetch request detail for deep link opening");

assert.match(apiSource, /\/purchase\/approval\/todo\/list/, "purchase approval API should call todo list endpoint");
assert.match(apiSource, /\/purchase\/approval\/task\//, "purchase approval API should call task detail endpoint");
assert.match(apiSource, /\/purchase\/approval\/request\//, "purchase approval API should call legacy request detail endpoint");
assert.match(apiSource, /\/purchase\/approval\/approve/, "purchase approval API should call approve endpoint");
assert.match(apiSource, /\/purchase\/approval\/reject/, "purchase approval API should call reject endpoint");
