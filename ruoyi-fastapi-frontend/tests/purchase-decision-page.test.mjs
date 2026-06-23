import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/decision/index.vue"),
  "utf8",
);
const conversationDialogSource = readFileSync(
  resolve("src/components/ProcurementConversationDialog.vue"),
  "utf8",
);

assert.match(pageSource, /PURCHASE_GROUP_STATUS/, "purchase decision page should use shared group status constants");
assert.match(pageSource, /decisionGroupTagType/, "purchase decision page should use shared decision tag helper");
assert.match(pageSource, /isDecisionConfirmed/, "purchase decision page should use shared decision confirmation helper");
assert.match(pageSource, /isDecisionFinalized/, "purchase decision page should use shared decision finalized helper");
assert.match(pageSource, /route\.query\.groupId/, "purchase decision page should read groupId from route query");
assert.match(pageSource, /openDecisionDrawer\(matched\)/, "purchase decision page should auto-open matched decision group");
assert.match(pageSource, /router\.replace/, "purchase decision page should clear deep-link query after auto-open");
assert.match(pageSource, /delete nextQuery\.groupId/, "purchase decision page should remove groupId after auto-open");
assert.doesNotMatch(pageSource, /router\.push\(\{\s*path:\s*"\/purchase\/order"/, "purchase decision page should stay on the decision page after creating an order");
assert.match(pageSource, /v-model="form\.supplierId"/, "purchase decision page should allow confirming supplier");
assert.match(pageSource, /@change="handleSupplierChange"/, "purchase decision page should reload pricing when supplier changes");
assert.match(pageSource, /candidate\.partnerId/, "purchase decision page should use group candidate suppliers as options");
assert.match(pageSource, /const defaultForm = createDecisionFormDefaults\(initialDetail\)/, "purchase decision page should derive the default supplier before pricing preview");
assert.match(pageSource, /await refreshDecisionDetailPricing\(defaultForm\.supplierId,\s*defaultForm\)/, "purchase decision page should reprice initial detail with the default supplier");
assert.match(pageSource, /getPurchaseDecisionDetail\(detail\.value\.groupId,\s*\{ supplierId \}\)/, "purchase decision page should reload detail pricing with the newly selected supplier");
assert.match(pageSource, /preserveDecisionFormSelection/, "purchase decision page should preserve decision inputs while replacing repriced details");
assert.match(pageSource, /请先补齐供应商/, "purchase decision page should require supplier before confirming");
assert.match(pageSource, /decisionActionText/, "purchase decision page should use dynamic action text");
assert.match(pageSource, /isDecisionFinalized\(row\.groupStatus\) \?/, "finalized decision rows should be view-only actions");
assert.match(pageSource, /isSteelPricingGroup/, "purchase decision page should detect steel split groups");
assert.match(pageSource, /isHardwarePricingGroup/, "purchase decision page should detect hardware split groups");
assert.match(pageSource, /createDecisionFormDefaults/, "purchase decision page should centralize decision form defaults");
assert.match(pageSource, /if \(isHardwarePricingGroup\(detail\)\) \{\s*return detail\.candidates\?\.\[0\]\?\.partnerId \?\? detail\.supplierId;\s*\}/, "hardware decision form should default to the first ranked candidate supplier");
assert.match(pageSource, /detail\.candidates\?\.find\(item => hasCandidatePrice\(item\)\)\?\.partnerId/, "non-hardware decision form should default supplier to a priced candidate");
assert.match(pageSource, /detail\.candidates\?\.\[0\]\?\.partnerId \?\? detail\.supplierId/, "hardware decision form should fall back to an existing supplier when no candidate is ranked");
assert.match(pageSource, /return detail\.candidates\?\.find\(item => hasCandidatePrice\(item\)\)\?\.partnerId;/, "purchase decision page should default supplier to a priced candidate");
assert.match(pageSource, /deliveryDate: detail\.deliveryDate \|\| ""/, "purchase decision page should default delivery date from split group delivery date");
assert.match(pageSource, /function defaultPricingMode/, "decision form should centralize default pricing mode");
assert.match(pageSource, /if \(isHardwarePricingGroup\(detail\)\) \{\s*return "detail_sum";\s*\}/, "hardware decision form should default to detail-sum pricing");
assert.match(pageSource, /isSteelPricingGroup\(detail\) \? "weight_based" : ""/, "steel decision form should default to weight-based pricing");
assert.match(pageSource, /<el-input-number v-model="form\.suggestedPrice"[^>]*disabled/, "purchase decision page should make suggested price read-only");
assert.match(pageSource, /suggestedPrice: detail\.suggestedPrice \?\? defaultDecisionPrice/, "steel decision form should default suggested price from split total amount");
assert.match(pageSource, /finalConfirmedPrice: detail\.finalConfirmedPrice \?\? defaultDecisionPrice/, "steel decision form should default final price from split total amount");
assert.match(pageSource, /steelBaseUnitPrice/, "purchase decision page should map steel base unit price");
assert.match(pageSource, /steelBaseAmount/, "purchase decision page should map steel base amount");
assert.match(pageSource, /steelLongFeePrice/, "purchase decision page should map steel long fee price");
assert.match(pageSource, /steelLongFeeAmount/, "purchase decision page should map steel long fee amount");
assert.match(pageSource, /steelLongFeeRuleId/, "purchase decision page should map steel long fee rule id");
assert.match(pageSource, /PurchaseDrawingPreviewDialog/, "purchase decision page should use the shared drawing preview dialog");
assert.match(pageSource, /drawingPreviewOpen/, "purchase decision page should control drawing preview dialog state");
assert.match(pageSource, /openDrawingPreview\(item\)">预览<\/el-button>/, "purchase decision details should open drawings through a preview button");
assert.match(pageSource, /supplierPriorityNo/, "candidate table should map supplier category priority");
assert.match(pageSource, /pricePriorityNo/, "candidate table should map supplier price priority");
assert.match(pageSource, /label="供应商优先"/, "candidate table should show supplier category priority");
assert.match(pageSource, /label="价格优先"/, "candidate table should show supplier price priority");
assert.doesNotMatch(pageSource, /label="参考价"/, "candidate table should not show raw reference price column");
assert.doesNotMatch(pageSource, /label="排序原因"/, "candidate table should not show ranking reason column");
assert.doesNotMatch(pageSource, /label="匹配原因"/, "candidate table should not show match reason column");
assert.match(pageSource, /基础价/, "purchase decision page should display steel base unit price");
assert.match(pageSource, /长条费/, "purchase decision page should display steel long fee price");
assert.match(
  pageSource,
  /detail-card__meta[\s\S]*formatMoney\(item\.unitPrice\)[\s\S]*formatMoney\(item\.steelBaseAmount\)[\s\S]*formatMoney\(item\.steelLongFeeAmount\)[\s\S]*formatMoney\(item\.totalPrice\)/,
  "purchase decision detail should display unit price, base price, long fee, and total price together",
);
assert.match(pageSource, /分组总重/, "purchase decision detail should label weight as grouped total weight");
assert.match(
  pageSource,
  /formatMoney\(item\.steelBaseAmount\)[\s\S]*formatMoney\(item\.steelLongFeeAmount\)/,
  "purchase decision detail should display base amount and long fee amount",
);
assert.match(pageSource, /import \* as XLSX from "xlsx-js-style"/, "purchase decision page should use the existing xlsx-js-style dependency for detail export");
assert.match(pageSource, /<el-button[^>]*icon="Download"[^>]*@click="exportGroupDetailsExcel"/, "purchase decision detail section should expose an Excel export action");
assert.match(pageSource, /const detailExportColumns = \[/, "purchase decision page should define explicit group detail export columns");
["名称", "规格/型号", "零件", "材质", "分组总重", "分组数量", "单价", "基础价", "长条费", "价格"].forEach((label) => {
  assert.match(pageSource, new RegExp(`label: "${label}"`), `purchase decision export should include ${label}`);
});
assert.match(
  pageSource,
  /\{ label: "长条费", key: "steelLongFeeAmount"[\s\S]*\{ label: "价格", key: "totalPrice"[\s\S]*\];/,
  "purchase decision export should keep price as the last exported column",
);
assert.match(pageSource, /XLSX\.utils\.aoa_to_sheet/, "purchase decision page should build the Excel worksheet locally");
assert.match(pageSource, /XLSX\.writeFile\(workbook, buildGroupDetailsExportFilename\(detail\.value\)\)/, "purchase decision page should write the group detail workbook");
assert.doesNotMatch(
  pageSource,
  /金额：\{\{ formatMoney\(item\.totalPrice\) \}\}/,
  "purchase decision detail should label total price as total price instead of amount",
);
assert.doesNotMatch(pageSource, /<span>测算金额<\/span><strong>\{\{ formatMoney\(detail\.totalAmount\) \}\}<\/strong>/, "purchase decision summary should not show measured amount");
assert.doesNotMatch(pageSource, /<span>当前订单<\/span><strong>\{\{ detail\.orderNo \|\| "-" \}\}<\/strong>/, "purchase decision summary should not show current order");
assert.doesNotMatch(pageSource, /groupStatus !== 'decision_confirmed'/, "purchase decision page should not hardcode decision_confirmed checks");
assert.match(pageSource, /formatMoney\(row\.price\)/, "candidate price priority column should display candidate price");
assert.doesNotMatch(pageSource, /priorityDisplay\(row\.pricePriorityNo\)/, "candidate price priority column should not display price rank numbers");
assert.doesNotMatch(pageSource, /沿用拆单组供应商/, "purchase decision page should not say supplier is inherited only");
assert.match(pageSource, /submitHardwareQuoteApproval/, "purchase decision page should submit hardware quote approvals");
assert.match(pageSource, /listProcureSupplier/, "hardware quote dialog should use supplier master options");
assert.match(pageSource, /canSubmitHardwareQuote/, "purchase decision page should detect hardware groups that need quote approval");
assert.match(pageSource, /hasAvailableHardwarePrice/, "priced hardware groups should be allowed to confirm procurement decisions");
assert.match(pageSource, /!hasAvailableHardwarePrice\(row\)/, "hardware quote approval should only block confirmation when no usable price exists");
assert.doesNotMatch(pageSource, /openSelectedSupplierInquiry/, "purchase decision page should not show duplicated bottom inquiry action");
assert.match(pageSource, /ProcurementConversationDialog/, "candidate supplier inquiry should still open the conversation dialog");
assert.match(pageSource, /@supplier-order-confirmed="handleConversationOrderConfirmed"/, "purchase decision page should refresh after supplier confirms an AI order");
assert.match(pageSource, /const currentGroupId = detail\.value\?\.groupId;/, "AI order confirmation refresh should remember the open decision group");
assert.match(pageSource, /await loadRows\(\);[\s\S]*rows\.value\.find\(item => Number\(item\.groupId\) === Number\(currentGroupId\)\)/, "AI order confirmation refresh should reload rows and locate the updated group");
assert.match(pageSource, /await openDecisionDrawer\(refreshedRow \|\| normalizeRow/, "AI order confirmation refresh should reload the current drawer detail");
assert.match(pageSource, /if \(detail\.value\?\.orderNo\) \{[\s\S]*detail\.value\.orderNo[\s\S]*已生成/, "AI order confirmation refresh should show the generated order number");
assert.match(pageSource, /hasCandidatePrice\(row\) \? "聊天" : "询价"/, "unpriced candidate action should be labeled as inquiry");
assert.match(pageSource, /openCandidateConversation\(row\)/, "candidate supplier action should open the supplier conversation");
assert.match(pageSource, /询价测试/, "hardware candidate action should show inquiry test entry");
assert.match(pageSource, /下单测试/, "hardware and steel candidate action should show order test entry");
assert.match(pageSource, /v-if="isHardwarePricingGroup\(detail\)"/, "inquiry test entry should only show for hardware groups");
assert.match(pageSource, /v-if="isHardwarePricingGroup\(detail\) \|\| isSteelPricingGroup\(detail\)"/, "order test entry should show for hardware and steel groups");
assert.match(pageSource, /openCandidateInquiryTest\(row\)/, "inquiry test entry should send the inquiry form to supplier inquiry");
assert.match(pageSource, /sendPurchaseDecisionInquiry\(currentGroupId,\s*\{ supplierId: candidate\.partnerId \}\)/, "inquiry test should send the inquiry to the selected supplier through the backend");
assert.doesNotMatch(pageSource, /sessionStorage\.setItem/, "inquiry test should not store supplier inquiry drafts locally");
assert.doesNotMatch(pageSource, /path:\s*"\/purchase\/supplierInquiry"/, "inquiry test should not navigate procurement into the supplier inquiry page");
assert.doesNotMatch(pageSource, /buildSupplierInquiryDraft/, "inquiry test should not build a local supplier inquiry draft");
assert.match(pageSource, /openCandidateTestConversation\(row, 'direct_order'\)/, "order test entry should force direct order conversation");
assert.match(pageSource, /五金报价审批/, "purchase decision page should show hardware quote approval dialog");
assert.match(pageSource, /无有效价需要先发起询价/, "decision confirmation without effective price should guide the buyer to inquiry first");
assert.match(pageSource, /orderCreateBlockReason/, "purchase decision page should show ERP order-create block reasons");
assert.match(conversationDialogSource, /launchFormOpen\.value = true;/, "purchase conversation dialog should keep form mode open for launch flows");
assert.match(conversationDialogSource, /shouldReuseExistingLaunchConversation/, "purchase inquiry launch should check for an existing conversation before showing the inquiry form");
assert.match(
  conversationDialogSource,
  /const existingSession = await loadSessions\(\);[\s\S]*if \(existingSession\) \{[\s\S]*return;[\s\S]*\}/,
  "existing supplier inquiry conversations should open chat instead of forcing the inquiry form again",
);
assert.match(
  conversationDialogSource,
  /String\(props\.resolvePayload\?\.bizStage \|\| ""\) === "decision"/,
  "only decision inquiry launches should reuse existing conversations before the form",
);
