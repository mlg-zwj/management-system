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
assert.match(source, /function getInboundTypeLabel/, "inbound list should resolve processor inbound labels");
assert.match(source, /row\.processorInboundTarget === "finished"[\s\S]*return "成品入库"/, "processor finished rows should be labeled 成品入库");
assert.match(source, /row\.processorInboundTarget === "semi_finished"[\s\S]*return "半成品入库"/, "processor semi-finished rows should be labeled 半成品入库");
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
assert.match(
  source,
  /delivery\?\.outsourceScope === "operation"[\s\S]*processorInboundTarget = "semi_finished"/,
  "operation outsource batches should switch processor inbound target to semi-finished",
);
assert.match(
  source,
  /return isLastOperation === 1 \? "finished" : "semi_finished"/,
  "operation outsource target should depend on the last-operation flag",
);
assert.match(
  source,
  /resolveProcessorTargetFromDetails\(mappedDetails\)/,
  "processor inbound target should be inferred from detail-level outsource context",
);
assert.match(
  source,
  /isLastOperation:\s*normalizeLastOperationFlag\(source\.isLastOperation \?\? source\.is_last_operation/,
  "processor inbound details should keep the last-operation flag",
);
assert.match(source, /operationId:\s*source\.operationId \?\? source\.operation_id/, "processor inbound details should keep operation id");
assert.match(source, /operationName:\s*source\.operationName \?\? source\.operation_name/, "processor inbound details should keep operation name");
assert.match(source, /isLastOperation:\s*normalizeLastOperationFlag\(item\.isLastOperation\)/, "processor inbound submit payload should include last-operation flag");
assert.match(source, /operationId:\s*item\.operationId/, "processor inbound submit payload should include operation id");
assert.match(source, /operationName:\s*item\.operationName/, "processor inbound submit payload should include operation name");
