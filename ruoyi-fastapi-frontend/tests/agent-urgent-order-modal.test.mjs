import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const hostSource = readFileSync(
  "ruoyi-fastapi-frontend/src/views/ai/procurementConversation/index.vue",
  "utf8",
);
const urgentOrderSource = readFileSync(
  "ruoyi-fastapi-frontend/src/views/scheduling/center/UrgentOrder.vue",
  "utf8",
);

const modalOnlyBlock = urgentOrderSource.slice(
  urgentOrderSource.indexOf('<div v-else class="modal-only-form-container"'),
  urgentOrderSource.indexOf("<a-modal v-model:open=\"impactVisible\""),
);

assert.match(
  hostSource,
  /agent-scheduling-view-dialog--urgent-order/,
  "urgent order opened from Agent should use its own standard dialog class",
);

assert.doesNotMatch(
  hostSource,
  /agent-scheduling-view-dialog--modal-only \.el-dialog__header\)\s*\{\s*display:\s*none;/,
  "generic modal-only styles must not hide the urgent-order dialog header",
);

assert.match(
  hostSource,
  /view === "urgent_order"\s*\?\s*"860px"/,
  "urgent-order Agent dialog should match the compact reference modal width",
);

assert.doesNotMatch(
  modalOnlyBlock,
  /<h2[\s\S]*?紧急插单[\s\S]*?<\/h2>/,
  "modal-only urgent-order form should not render a duplicate inner title",
);

assert.match(
  modalOnlyBlock,
  /提交紧急插单/,
  "modal-only urgent-order form should use the requested submit label",
);
