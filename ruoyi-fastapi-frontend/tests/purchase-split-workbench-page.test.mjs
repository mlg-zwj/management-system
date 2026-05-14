import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue"),
  "utf8",
);

assert.match(pageSource, /candidateSupplierSummary/, "split workbench should render candidate supplier summary from split rules");
assert.match(pageSource, /route\.query\.requestId/, "split workbench should read requestId from route query");
assert.match(pageSource, /openSplitDrawer\(matched\)/, "split workbench should auto-open matched request from deep link");
assert.match(pageSource, /router\.replace/, "split workbench should clear deep-link query after auto-open");
assert.match(pageSource, /delete nextQuery\.requestId/, "split workbench should remove requestId after auto-open");
assert.match(pageSource, /confirmPurchaseWorkbenchSplit/, "split workbench should persist split groups before decision");
assert.match(pageSource, /\/purchase\/decision\/index/, "split workbench should route to purchase decision after confirmation");
assert.match(pageSource, /groupId/, "split workbench should pass generated groupId to purchase decision");
assert.match(pageSource, /\/purchase\/order/, "split workbench should allow viewing generated orders by requestId");
assert.match(pageSource, /分组类型/, "split workbench should show category as group type");
assert.match(pageSource, /推荐供应商/, "split workbench should describe pre-decision supplier as recommendation");
assert.match(pageSource, /待采购决策确认/, "split workbench should make unconfirmed supplier state explicit");
assert.doesNotMatch(pageSource, /label="供应商"/, "split workbench should not label pre-decision fields as final supplier");
assert.doesNotMatch(pageSource, /<span>供应商<\/span>/, "split preview should not call pre-decision supplier final supplier");
assert.match(pageSource, /labelProcurementCategory/, "split workbench should map procurement category codes to labels");
assert.doesNotMatch(pageSource, /group\.categoryName \|\| group\.bizType/, "split workbench should not directly expose raw bizType codes");
assert.match(pageSource, /unitPrice/, "split preview details should normalize unit price");
assert.match(pageSource, /formatNumber\(detail\.weight\)/, "split preview details should render detail weight");
assert.match(pageSource, /formatMoney\(detail\.unitPrice\)/, "split preview details should render detail unit price");
