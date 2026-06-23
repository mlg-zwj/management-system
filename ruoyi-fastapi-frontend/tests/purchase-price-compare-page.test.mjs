import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/priceCompare/index.vue"),
  "utf8",
);
const apiSource = readFileSync(
  resolve("src/api/purchase/priceCompare.js"),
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
assert.match(pageSource, /label="谈价备注"/, "price compare detail should expose negotiated remark input");
assert.match(pageSource, /v-model="row\.negotiatedRemark"/, "price compare detail should edit negotiated remark per quote row");
assert.match(pageSource, /submitNegotiatedPriceApproval/, "price compare page should call negotiated price approval api");
assert.match(pageSource, /buildNegotiatedLines/, "price compare page should collect negotiated price lines");
assert.match(pageSource, /priceId: row\.priceId/, "negotiated price payload should include source price id");
assert.match(pageSource, /priceType: row\.sourceType/, "negotiated price payload should include source price type");
assert.match(pageSource, /remark: row\.negotiatedRemark/, "negotiated price payload should include buyer negotiation remark");
assert.match(pageSource, /提交谈后价审批/, "price compare detail should expose negotiated approval action");
assert.match(apiSource, /submitNegotiatedPriceApproval/, "price compare api should export negotiated price approval submitter");
assert.match(apiSource, /price-compare\/negotiated-approval/, "price compare api should post negotiated price approvals");
