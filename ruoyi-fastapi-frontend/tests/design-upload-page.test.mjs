import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/design/upload/index.vue"),
  "utf8",
);

assert.match(source, /<upload-drop-zone/i, "page should render UploadDropZone");
assert.match(source, /<upload-result-card/i, "page should render UploadResultCard");
assert.match(source, /techRequirements/, "page should normalize ProcureCrab tech requirements");
assert.match(source, /existingOrders:\s*source\.existingOrders/, "page should normalize existing order summaries");
assert.doesNotMatch(source, /@validate=/, "page should no longer listen for validate events");
assert.doesNotMatch(source, /handleValidateCard/, "page should remove validate handler implementation");

const cardSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/design/upload/components/UploadResultCard.vue"),
  "utf8",
);
const previewTableSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/design/upload/components/UploadPreviewTable.vue"),
  "utf8",
);
const changePanelSource = readFileSync(
  resolve("ruoyi-fastapi-frontend/src/views/design/upload/components/ChangeReasonPanel.vue"),
  "utf8",
);

assert.match(cardSource, /riskItems/, "result card should render validation risk items");
assert.match(cardSource, /cardStatusType/, "result card should derive status type");
assert.match(cardSource, /techRequirements/, "result card should render ProcureCrab tech requirements");
assert.match(cardSource, /existingOrders/, "result card should render existing order summaries");
assert.match(cardSource, /技术要求/, "technical requirements title should be visible");
assert.match(cardSource, /tolerance_table|toleranceTable/, "technical requirements tolerance table should be visible");
assert.doesNotMatch(cardSource, /AI校验/, "result card should not render the AI validation button");
assert.doesNotMatch(cardSource, /\$emit\("validate"/, "result card should not emit validate events");
assert.doesNotMatch(cardSource, /el-segmented/, "result card should not expose import mode controls");
assert.match(cardSource, /v-if="!card\.hasExistingPurchaseContext"/, "first import should show confirm action only for new molds");
assert.match(cardSource, /v-else[\s\S]*变更提交/, "existing molds should show change submit entry");
assert.doesNotMatch(cardSource, /v-else[\s\S]*确认导入/, "existing molds should not show confirm import");
assert.match(cardSource, /:sheet-type="card\.sheetType"/, "result card should pass sheet type to preview table");

const actionsIndex = cardSource.indexOf('class="upload-result-card__actions"');
const technicalIndex = cardSource.indexOf('class="upload-result-card__technical"');

assert.notStrictEqual(actionsIndex, -1, "result card should render action area");
assert.notStrictEqual(technicalIndex, -1, "result card should render technical requirements area");
assert.ok(actionsIndex > technicalIndex, "action area should appear below technical requirements");

assert.match(previewTableSource, /sheetType === 'hardware'/, "preview table should render hardware-specific columns");
assert.match(previewTableSource, /label="图纸"/, "hardware preview should show drawing column");
assert.match(previewTableSource, /row\.drawing_match/, "hardware preview should render drawing match state");
assert.match(previewTableSource, /有图/, "hardware preview should show positive drawing marker");
assert.match(previewTableSource, /label="重量\(kg\)"/, "steel preview should preserve weight column");

assert.match(changePanelSource, /v-if="showSubType"/, "change panel should only show sub type conditionally");
assert.match(changePanelSource, /PROCESS_ABNORMAL/, "change panel should tie sub type visibility to process abnormal");
