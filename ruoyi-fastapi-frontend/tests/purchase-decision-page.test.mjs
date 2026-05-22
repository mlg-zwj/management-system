import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/decision/index.vue"),
  "utf8",
);

assert.match(pageSource, /PURCHASE_GROUP_STATUS/, "purchase decision page should use shared group status constants");
assert.match(pageSource, /decisionGroupTagType/, "purchase decision page should use shared decision tag helper");
assert.match(pageSource, /isDecisionConfirmed/, "purchase decision page should use shared decision confirmation helper");
assert.match(pageSource, /route\.query\.groupId/, "purchase decision page should read groupId from route query");
assert.match(pageSource, /openDecisionDrawer\(matched\)/, "purchase decision page should auto-open matched decision group");
assert.match(pageSource, /router\.replace/, "purchase decision page should clear deep-link query after auto-open");
assert.match(pageSource, /delete nextQuery\.groupId/, "purchase decision page should remove groupId after auto-open");
assert.match(pageSource, /v-model="form\.supplierId"/, "purchase decision page should allow confirming supplier");
assert.match(pageSource, /candidate\.partnerId/, "purchase decision page should use group candidate suppliers as options");
assert.match(pageSource, /请先补齐供应商/, "purchase decision page should require supplier before confirming");
assert.match(pageSource, /decisionActionText/, "purchase decision page should use dynamic action text");
assert.match(pageSource, /isDecisionConfirmed\(row\.groupStatus\) \?/, "confirmed decision rows should be view-only actions");
assert.match(pageSource, /isSteelPricingGroup/, "purchase decision page should detect steel split groups");
assert.match(pageSource, /createDecisionFormDefaults/, "purchase decision page should centralize decision form defaults");
assert.match(pageSource, /supplierId: detail\.supplierId \?\? detail\.candidates\?\.\[0\]\?\.partnerId/, "purchase decision page should default supplier to the first candidate");
assert.match(pageSource, /deliveryDate: detail\.deliveryDate \|\| ""/, "purchase decision page should default delivery date from split group delivery date");
assert.match(pageSource, /pricingMode: detail\.pricingMode \|\| \(isSteelPricingGroup\(detail\) \? "weight_based" : ""\)/, "steel decision form should default to weight-based pricing");
assert.match(pageSource, /<el-input-number v-model="form\.suggestedPrice"[^>]*disabled/, "purchase decision page should make suggested price read-only");
assert.match(pageSource, /suggestedPrice: detail\.suggestedPrice \?\? defaultDecisionPrice/, "steel decision form should default suggested price from split total amount");
assert.match(pageSource, /finalConfirmedPrice: detail\.finalConfirmedPrice \?\? defaultDecisionPrice/, "steel decision form should default final price from split total amount");
assert.match(pageSource, /steelBaseUnitPrice/, "purchase decision page should map steel base unit price");
assert.match(pageSource, /steelLongFeePrice/, "purchase decision page should map steel long fee price");
assert.match(pageSource, /steelLongFeeRuleId/, "purchase decision page should map steel long fee rule id");
assert.match(pageSource, /基础价/, "purchase decision page should display steel base unit price");
assert.match(pageSource, /长条费/, "purchase decision page should display steel long fee price");
assert.doesNotMatch(pageSource, /groupStatus !== 'decision_confirmed'/, "purchase decision page should not hardcode decision_confirmed checks");
assert.doesNotMatch(pageSource, /沿用拆单组供应商/, "purchase decision page should not say supplier is inherited only");
