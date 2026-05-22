import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/request/index.vue"),
  "utf8",
);
const templateSource = pageSource.match(/<template>[\s\S]*<\/template>/)?.[0] || "";

assert.match(pageSource, /currentStatusLabel/, "purchase request page should read unified current status label");
assert.match(pageSource, /currentStageLabel/, "purchase request page should read unified current stage label");
assert.match(pageSource, /currentStageCode/, "purchase request page should read unified current stage code");
assert.match(pageSource, /assignedDetailCount/, "purchase request page should read assigned detail count for split routing");
assert.match(pageSource, /requestStageTagType/, "purchase request page should use shared request stage tag helper");
assert.match(pageSource, /requestStatusTagType/, "purchase request page should derive tag type from unified request status");
assert.match(pageSource, /scope\.row\.currentStatusLabel \|\| scope\.row\.currentStageLabel/, "status column should prefer unified status fields");
assert.match(pageSource, /PURCHASE_REQUEST_STATUS/, "purchase request page should use shared request status constants");
assert.match(pageSource, /assignedDetailCount.*detailCount|detailCount.*assignedDetailCount/, "purchase request page should decide split routing from assigned detail coverage");
assert.doesNotMatch(pageSource, /<el-tag v-if="scope\.row\.status === 0"/, "status column should not hardcode legacy numeric tags");
assert.match(pageSource, /go采购审批|去采购审批|\/purchase\/approval/, "purchase request page should route approval handling to purchase approval page");
assert.doesNotMatch(templateSource, />新增主单</, "purchase request page should hide the add master button");
assert.doesNotMatch(templateSource, />去采购审批</, "purchase request page should hide visible approval buttons");
assert.doesNotMatch(templateSource, />进入拆单分组</, "purchase request page should hide the split group toolbar button");
assert.doesNotMatch(templateSource, />下一步推进</, "purchase request page should hide the next step toolbar button");
assert.doesNotMatch(templateSource, /content="进入拆单分组"/, "purchase request page should hide split group row actions");
assert.doesNotMatch(templateSource, /getRequestNextActionLabel\(scope\.row\)/, "purchase request page should hide next action row actions");
assert.doesNotMatch(templateSource, /handleUpdate\(\)/, "purchase request page should hide toolbar edit actions");
assert.doesNotMatch(templateSource, /handleUpdate\(scope\.row\)/, "purchase request page should hide row edit actions");
