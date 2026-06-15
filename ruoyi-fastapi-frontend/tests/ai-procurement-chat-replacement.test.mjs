import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(".");

const dashboard = readFileSync(resolve(root, "src/views/dashboard/index.vue"), "utf8");
assert.match(dashboard, /采购 AI 会话/);
assert.match(dashboard, /ai:procurementConversation:list/);
assert.match(dashboard, /\/ai\/procurement-conversation/);
assert.doesNotMatch(dashboard, /ai:chat:list/);
assert.doesNotMatch(dashboard, /route:\s*\{\s*path:\s*['"]\/ai\/chat['"]/);

const legacyChatPage = readFileSync(resolve(root, "src/views/ai/chat/index.vue"), "utf8");
assert.match(legacyChatPage, /router\.replace\(\{\s*path:\s*["']\/ai\/procurement-conversation["']/);
assert.doesNotMatch(legacyChatPage, /@\/api\/ai\/model/);
assert.doesNotMatch(legacyChatPage, /@\/api\/ai\/chat/);
assert.doesNotMatch(legacyChatPage, /\/ai\/chat\/config/);
assert.doesNotMatch(legacyChatPage, /\/ai\/chat\/send/);
assert.doesNotMatch(legacyChatPage, /\/ai\/skill/);

const router = readFileSync(resolve(root, "src/router/index.js"), "utf8");
assert.match(router, /path:\s*['"]\/ai\/procurement-conversation['"]/);
assert.match(router, /AiProcurementConversationFallback/);
assert.match(router, /views\/ai\/procurementConversation\/index\.vue/);
assert.match(router, /path:\s*['"]\/ai\/procurementConversation['"]/);
assert.match(router, /path:\s*['"]\/ai\/procurement-conversation['"]/);

const permissionStore = readFileSync(resolve(root, "src/store/modules/permission.js"), "utf8");
assert.match(permissionStore, /dedupeAiConversationRoutes/);
assert.match(permissionStore, /getAiConversationRouteKey/);
assert.match(permissionStore, /getQueryRoleResident/);
assert.match(permissionStore, /ai-procurement-conversation:/);

const procurementConversationPage = readFileSync(
  resolve(root, "src/views/ai/procurementConversation/index.vue"),
  "utf8",
);
assert.match(procurementConversationPage, /<iframe/);
assert.match(procurementConversationPage, /VITE_AGENT_WEB_URL/);
assert.match(procurementConversationPage, /AGENT_DEFAULT_PORT = "19081"/);
assert.match(procurementConversationPage, /resolveAgentBaseUrl/);
assert.match(procurementConversationPage, /location\?\.\hostname/);
assert.match(procurementConversationPage, /isLoopbackHost/);
assert.match(procurementConversationPage, /currentHost && isLoopbackHost\(url\.hostname\)/);
assert.match(procurementConversationPage, /route\.params\.roleResident/);
assert.match(procurementConversationPage, /roleResidentQuery\.value\.roleResident \? "\/todo" : "\/chat"/);
assert.match(procurementConversationPage, /url\.searchParams\.set\("roleResident"/);
assert.match(procurementConversationPage, /roleProfile\?\.roleResident \|\| normalizeRoleResidentKey\(queryRoleResident\)/);
assert.match(procurementConversationPage, /return profile\?\.roleResident \|\| ""/);
assert.match(procurementConversationPage, /purchase_user/);
assert.match(procurementConversationPage, /purchase_manager/);
assert.match(procurementConversationPage, /outsource_manager/);
assert.match(procurementConversationPage, /production_planner/);
assert.match(procurementConversationPage, /design_user/);
assert.match(procurementConversationPage, /design_manager/);
assert.match(procurementConversationPage, /supplier/);
assert.match(procurementConversationPage, /processor/);
assert.match(procurementConversationPage, /quality_user/);
assert.match(procurementConversationPage, /listMessage, markMessageRead/);
assert.match(procurementConversationPage, /pausedRoleResidentKeys/);
assert.match(procurementConversationPage, /agent\.erpHandoff/);
assert.match(procurementConversationPage, /agent\.erpToken/);
assert.match(procurementConversationPage, /startHandoffTimer/);
assert.match(procurementConversationPage, /240000/);
assert.match(procurementConversationPage, /仓库到货提醒/);
assert.match(procurementConversationPage, /showWarehouseNoticePanel/);
assert.match(procurementConversationPage, /warehouse_user/);
assert.match(procurementConversationPage, /purchase_supplier_delivery/);
assert.match(procurementConversationPage, /\/purchase\/arrival-confirm\/index/);
assert.match(procurementConversationPage, /\/warehouse\/inbound/);
assert.doesNotMatch(procurementConversationPage, /roleActionProfiles/);
assert.doesNotMatch(procurementConversationPage, /roleActionList/);
assert.doesNotMatch(procurementConversationPage, /openRoleAction/);
assert.doesNotMatch(procurementConversationPage, /上传钢料清单/);
assert.doesNotMatch(procurementConversationPage, /上传五金清单/);
assert.doesNotMatch(procurementConversationPage, /\/design\/upload\/index/);
assert.doesNotMatch(procurementConversationPage, /\/warehouse\/inboundAllocation/);
assert.doesNotMatch(procurementConversationPage, /\/production\/outsourceOrder\/index/);
assert.doesNotMatch(procurementConversationPage, /\/production\/outsourceBatch\/index/);
assert.doesNotMatch(procurementConversationPage, /production_leader/);
assert.doesNotMatch(procurementConversationPage, /project_user/);
assert.doesNotMatch(procurementConversationPage, /general_manager/);
assert.doesNotMatch(procurementConversationPage, /ProcurementConversationDialog/);
assert.doesNotMatch(procurementConversationPage, /listProcurementConversation/);

console.log("ai procurement chat replacement static checks passed");
