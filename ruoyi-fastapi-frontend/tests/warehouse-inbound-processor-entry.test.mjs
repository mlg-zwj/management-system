import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue"),
  "utf8",
);

assert.match(source, /handleProcessorInboundAdd/, "warehouse inbound page should expose processor inbound entry");
assert.match(source, />加工商入库</, "processor inbound button should be visible in the toolbar");
assert.match(source, /partnerSelectLabel.*加工商/s, "processor inbound should relabel partner selector as 加工商");
assert.match(source, /请选择加工商发货单/, "processor inbound should ask for processor delivery order");
assert.match(source, /label="成品入库" value="finished"/, "processor inbound should support finished inbound");
assert.match(source, /label="半成品入库" value="semi_finished"/, "processor inbound should reserve semi-finished inbound");
assert.match(
  source,
  /加工商入库只能选择半成品库或成品库/,
  "processor inbound warehouse validation should be limited to semi-finished and finished warehouses",
);
assert.match(
  source,
  /listOutsourceBatchItems/,
  "processor delivery order details should be loaded from outsource batch items until a dedicated delivery source exists",
);
assert.match(
  source,
  /processorInboundTarget:\s*submittingAsProcessorInbound\s*\?\s*form\.value\.processorInboundTarget\s*:\s*undefined/,
  "non-processor inbound submissions should not carry processor inbound target",
);
