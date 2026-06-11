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

assert.match(dashboardSource, /getPurchaseWorkbenchSummary/, "dashboard should load purchase workbench summary todos");
assert.match(dashboardSource, /listPurchaseOrder/, "dashboard should load purchase orders for supplier confirmation todos");
assert.match(dashboardSource, /listPurchaseDeliveryPlan/, "dashboard should load delivery plan todos");
assert.match(dashboardSource, /purchaseWorkbenchTodoRows/, "dashboard should normalize purchase workbench todo rows");
assert.match(dashboardSource, /supplierConfirmStatus:\s*0/, "dashboard should query pending supplier confirmation orders");
assert.match(dashboardSource, /status:\s*['"]pending_ship['"]/, "dashboard should query pending shipment delivery plans");
assert.match(dashboardSource, /label:\s*['"]待接单['"]/, "dashboard should render supplier confirmation todo label");
assert.match(dashboardSource, /label:\s*['"]待发货['"]/, "dashboard should render delivery plan todo label");
assert.match(dashboardSource, /item\.route\?\.path/, "dashboard todo click should support business route navigation");

assert.match(conversationSource, /采购工作台/, "purchase user conversation should expose workbench shortcut");
assert.match(conversationSource, /送货计划/, "purchase user conversation should expose delivery plan shortcut");
assert.match(conversationSource, /到货确认/, "purchase user conversation should expose arrival confirmation shortcut");

console.log("dashboard procurement todo static checks passed");
