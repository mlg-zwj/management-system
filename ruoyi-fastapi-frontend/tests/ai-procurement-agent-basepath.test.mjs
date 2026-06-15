import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const page = readFileSync(
  resolve(".", "src/views/ai/procurementConversation/index.vue"),
  "utf8",
);

assert.match(page, /url\.pathname = "\/ai\/agent"/);
assert.match(page, /return `http:\/\/127\.0\.0\.1:\$\{AGENT_DEFAULT_PORT\}\/ai\/agent`/);

console.log("ai procurement agent base path checks passed");
