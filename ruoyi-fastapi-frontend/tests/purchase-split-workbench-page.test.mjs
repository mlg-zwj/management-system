import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const pageSource = readFileSync(
  resolve(__dirname, "../src/views/purchase/splitWorkbench/index.vue"),
  "utf8",
);

assert.match(pageSource, /candidateSupplierSummary/, "split workbench should render ERP-generated candidate supplier summary");
assert.match(pageSource, /candidateSuppliers/, "split workbench should render ERP-generated candidate supplier list");
assert.match(pageSource, /系统候选供应商/, "split workbench should label candidate suppliers as system generated");
assert.doesNotMatch(pageSource, /manualSupplier|supplierSelector|supplierOptions/, "split workbench should not expose manual supplier selection");
assert.doesNotMatch(pageSource, /supplierSummary/, "split workbench should not render legacy decision-stage supplier summary aliases");
assert.doesNotMatch(pageSource, /candidateSuppliers:\s*group\.candidateSuppliers/, "split confirmation payload should not submit candidate suppliers");
assert.doesNotMatch(pageSource, /unitPrice/, "split preview details should not normalize decision-stage unit price");
assert.doesNotMatch(pageSource, /formatMoney\(detail\.unitPrice\)/, "split preview details should not render decision-stage unit price");

assert.match(pageSource, /receiveSiteId/, "split workbench should keep receive site selection in split grouping");
assert.match(pageSource, /receiveSiteName/, "split workbench should submit receive site name with split grouping");
assert.match(pageSource, /receiveSiteType/, "split workbench should submit receive site type with split grouping");
assert.match(pageSource, /receiveAddressSnapshot/, "split workbench should submit receive address snapshot with split grouping");
assert.match(pageSource, /listReceiveSite/, "split workbench should load receive site options");
assert.match(pageSource, /applyReceiveSiteToActiveGroup/, "split workbench should maintain receive site on the selected group");
assert.match(pageSource, /findFirstGroupMissingReceiveSite/, "split workbench should check every group with details before confirmation");
assert.match(pageSource, /activeGroupKey\.value = missingGroup\.groupKey/, "split workbench should focus the first group missing receive site");
assert.match(pageSource, /请先为所有拆单分组选择收货点/, "split workbench should block confirmation until every group has a receive site");
assert.doesNotMatch(pageSource, /请至少选择一个收货点/, "split workbench should not allow partial groups to enter decision");

assert.match(pageSource, /route\.query\.requestId/, "split workbench should read requestId from route query");
assert.match(pageSource, /openSplitDrawer\(matched\)/, "split workbench should auto-open matched request from deep link");
assert.match(pageSource, /router\.replace/, "split workbench should clear deep-link query after auto-open");
assert.match(pageSource, /delete nextQuery\.requestId/, "split workbench should remove requestId after auto-open");

assert.match(pageSource, /confirmPurchaseWorkbenchSplit/, "split workbench should persist split groups before decision");
assert.doesNotMatch(pageSource, /\/purchase\/decision\/index/, "split workbench should no longer route to purchase decision after confirmation");
assert.doesNotMatch(pageSource, /groupId/, "split workbench should no longer pass generated groupId to purchase decision");
assert.match(pageSource, /\/purchase\/order/, "split workbench should allow viewing generated orders by requestId");

assert.match(pageSource, /labelProcurementCategory/, "split workbench should map procurement category codes to labels");
assert.doesNotMatch(pageSource, /group\.categoryName \|\| group\.bizType/, "split workbench should not directly expose raw bizType codes");
assert.match(pageSource, /formatNumber\(detail\.weight\)/, "split preview details should render detail weight");
assert.match(pageSource, /PurchaseDrawingPreviewDialog/, "split workbench should use the shared drawing preview dialog");
assert.match(pageSource, /drawingPreviewOpen/, "split workbench should control drawing preview dialog state");
assert.match(pageSource, /openDrawingPreview\(row\)">预览<\/el-button>/, "split pending details should open drawings through a preview button");
assert.match(pageSource, /openDrawingPreview\(detail\)">预览<\/el-button>/, "split group details should open drawings through a preview button");
