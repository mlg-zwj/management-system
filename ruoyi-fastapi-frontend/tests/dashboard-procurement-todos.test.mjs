import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

function readProjectFile(path) {
  const candidates = [
    resolve(path),
    resolve("ruoyi-fastapi-frontend", path),
  ];
  const file = candidates.find(item => existsSync(item));
  assert.ok(file, `missing test fixture: ${path}`);
  return readFileSync(file, "utf8");
}

const dashboardSource = readProjectFile("src/views/dashboard/index.vue");
const conversationSource = readProjectFile("src/views/ai/procurementConversation/index.vue");
const purchaseUserActions = conversationSource.match(/purchase_user:\s*\[([\s\S]*?)\],\s*purchase_manager:/)?.[1] || "";

assert.match(dashboardSource, /getPurchaseWorkbenchSummary/, "dashboard should load purchase workbench summary todos");
assert.match(dashboardSource, /listPurchaseOrder/, "dashboard should load purchase orders for supplier confirmation todos");
assert.match(dashboardSource, /listPurchaseDeliveryPlan/, "dashboard should load delivery plan todos");
assert.match(dashboardSource, /purchaseWorkbenchTodoRows/, "dashboard should normalize purchase workbench todo rows");
assert.match(dashboardSource, /supplierConfirmStatus:\s*0/, "dashboard should query pending supplier confirmation orders");
assert.match(dashboardSource, /status:\s*['"]pending_ship['"]/, "dashboard should query pending shipment delivery plans");
assert.match(dashboardSource, /label:\s*['"]待接单['"]/, "dashboard should render supplier confirmation todo label");
assert.match(dashboardSource, /label:\s*['"]待发货['"]/, "dashboard should render delivery plan todo label");
assert.match(dashboardSource, /item\.route\?\.path/, "dashboard todo click should support business route navigation");

assert.equal(purchaseUserActions.trim(), "", "purchase user ERP shell should not expose top-level action buttons");
assert.doesNotMatch(purchaseUserActions, /path:\s*["']\/purchase\/workbench["']/, "purchase user workbench should not jump to ERP workbench page");
assert.doesNotMatch(purchaseUserActions, /label:\s*["']送货计划["']/, "purchase user conversation should not expose ERP delivery plan shortcut");
assert.doesNotMatch(purchaseUserActions, /label:\s*["']到货确认["']/, "purchase user conversation should not expose ERP arrival shortcut");

console.log("dashboard procurement todo static checks passed");
