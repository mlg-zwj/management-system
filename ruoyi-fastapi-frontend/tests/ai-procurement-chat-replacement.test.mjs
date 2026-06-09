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

const procurementConversationPage = readFileSync(
  resolve(root, "src/views/ai/procurementConversation/index.vue"),
  "utf8",
);
assert.match(procurementConversationPage, /<iframe/);
assert.match(procurementConversationPage, /VITE_CAIGOU_WEB_URL/);
assert.match(procurementConversationPage, /http:\/\/127\.0\.0\.1:19081/);
assert.doesNotMatch(procurementConversationPage, /ProcurementConversationDialog/);
assert.doesNotMatch(procurementConversationPage, /listProcurementConversation/);

console.log("ai procurement chat replacement static checks passed");
