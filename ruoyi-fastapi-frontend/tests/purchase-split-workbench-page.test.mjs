import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/purchase/splitWorkbench/index.vue"),
  "utf8",
);

assert.match(pageSource, /route\.query\.requestId/, "split workbench should read requestId from route query");
assert.match(pageSource, /openSplitDrawer\(matched\)/, "split workbench should auto-open matched request from deep link");
assert.match(pageSource, /router\.replace/, "split workbench should clear deep-link query after auto-open");
assert.match(pageSource, /delete nextQuery\.requestId/, "split workbench should remove requestId after auto-open");
assert.match(pageSource, /confirmPurchaseWorkbenchSplit/, "split workbench should persist split groups before decision");
assert.match(pageSource, /\/purchase\/decision\/index/, "split workbench should route to purchase decision after confirmation");
assert.match(pageSource, /groupId/, "split workbench should pass generated groupId to purchase decision");
assert.match(pageSource, /\/purchase\/order/, "split workbench should allow viewing generated orders by requestId");
