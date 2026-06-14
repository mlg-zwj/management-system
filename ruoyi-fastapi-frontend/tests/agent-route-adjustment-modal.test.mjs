import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const conversationSource = readFileSync(
  resolve("src/views/ai/procurementConversation/index.vue"),
  "utf8",
);
const routerSource = readFileSync(resolve("src/router/index.js"), "utf8");

assert.match(conversationSource, /route_adjustment:\s*{[\s\S]*title:\s*"工艺路线调整"[\s\S]*path:\s*"\/scheduling-embed\/route-adjustment"/);
assert.match(conversationSource, /if \(view === "route_adjustment"\)[\s\S]*query\.modal = query\.modal \|\| "route-adjustment"/);
assert.match(conversationSource, /view === "route_adjustment"\s*\?\s*"1280px"/);
assert.match(conversationSource, /view === "route_adjustment"[\s\S]*modalOnly:/);
assert.match(routerSource, /path:\s*'\/scheduling-embed\/route-adjustment'[\s\S]*RouteAdjustment\.vue/);
