import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/message/index.vue"),
  "utf8",
);

assert.match(pageSource, /path:\s*['"]\/purchase\/approval['"]/, "message center should route purchase approvals to purchase approval page");
assert.match(pageSource, /requestId:\s*String\(row\.businessId\)/, "message center should pass requestId when opening purchase approval page");
assert.match(pageSource, /requestNo:\s*row\.businessNo \|\| ['"]{2}/, "message center should pass requestNo when opening purchase approval page");
assert.doesNotMatch(pageSource, /approvePurchaseRequest/, "message center should not directly call legacy purchase request approve API");
