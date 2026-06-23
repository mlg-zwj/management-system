import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/priceCompare/index.vue"),
  "utf8",
);

assert.match(pageSource, /label="供应商交期"/, "price compare detail should show supplier delivery date");
assert.match(pageSource, /supplierDeliveryDate/, "price compare detail should map supplier delivery date");
assert.match(pageSource, /label="状态"/, "price compare detail should show quote status");
assert.match(pageSource, /quoteStatus/, "price compare detail should map quote status");
assert.match(pageSource, /label="备注"/, "price compare detail should show quote remark");
assert.match(pageSource, /quoteRemark/, "price compare detail should map quote remark");
assert.match(pageSource, /label="谈后价"/, "price compare detail should expose negotiated price input");
assert.match(pageSource, /v-model="row\.negotiatedPrice"/, "price compare detail should edit negotiated price per quote row");
