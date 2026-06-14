import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("src/views/ai/procurementConversation/index.vue"),
  "utf8",
);

function extractBlock(startText, endText) {
  const start = source.indexOf(startText);
  assert.notEqual(start, -1, `${startText} block should exist`);
  const end = source.indexOf(endText, start);
  assert.notEqual(end, -1, `${endText} marker should exist after ${startText}`);
  return source.slice(start, end);
}

const agentUrlBlock = extractBlock(
  "const agentUrl = computed(() => {",
  "function resolveAgentBaseUrl",
);
assert.match(agentUrlBlock, /url\.searchParams\.set\("embedded",\s*"erp"\)/);
assert.match(agentUrlBlock, /appendRoleResidentQuery\(url\)/);
assert.match(agentUrlBlock, /appendSchedulingContextQuery\(url\)/);
assert.doesNotMatch(agentUrlBlock, /handoffTicket\.value/);
assert.doesNotMatch(agentUrlBlock, /searchParams\.set\("handoff"/);
assert.doesNotMatch(agentUrlBlock, /_reload/);

const credentialPostBlock = extractBlock(
  "function sendErpCredentialsToFrame() {",
  "function queryTextValue",
);
assert.match(credentialPostBlock, /const handoff = handoffTicket\.value/);
assert.match(credentialPostBlock, /type:\s*"agent\.erpHandoff"/);

const handoffTimerBlock = extractBlock(
  "function startHandoffTimer() {",
  "function normalizeWarehouseNotice",
);
assert.match(handoffTimerBlock, /setInterval\([\s\S]*refreshHandoff[\s\S]*240000/);

assert.doesNotMatch(source, /const reloadNonce = ref/);

console.log("agent handoff refresh stability static checks passed");
