import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/supplier/delivery/index.vue"),
  "utf8",
);

assert.match(pageSource, /historyModifyRequestList/, "supplier delivery detail should keep modify request rows");
assert.match(pageSource, /发货单修改详情/, "supplier delivery detail dialog should render modify detail section");
assert.match(pageSource, /modifyRequestList|modify_request_list/, "supplier delivery detail should read modify requests from detail API");
assert.match(pageSource, /buildModifyCompareRows\(item\)/, "supplier delivery detail should show before and after quantity rows");
assert.match(pageSource, /原发货数量/, "supplier delivery detail should show original delivery quantity");
assert.match(pageSource, /修改后数量/, "supplier delivery detail should show modified delivery quantity");
