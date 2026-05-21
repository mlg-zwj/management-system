import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/order/index.vue"),
  "utf8",
);

assert.match(
  pageSource,
  /function canHandleRejectTransfer\(row = \{\}\)\s*\{[\s\S]*hasOpenRejectTransferTask[\s\S]*return Boolean\(hasOpenTask\)[\s\S]*supplierConfirmStatus[\s\S]*=== 2[\s\S]*\}/,
  "purchase order page should prioritize open reject transfer tasks when deciding whether to show reject transfer actions",
);

assert.match(
  pageSource,
  /function canTrackExecution\(row = \{\}\)\s*\{[\s\S]*supplierConfirmStatus[\s\S]*=== 1[\s\S]*status === 1 \|\| status === 2 \|\| status === 3[\s\S]*\}/,
  "purchase order page should only allow execution tracking after supplier acceptance and during execution statuses",
);

assert.match(
  pageSource,
  /<el-button link type="primary" icon="View" @click="openDetail\(scope\.row\)"/,
  "purchase order page should expose a row-level detail action",
);

assert.doesNotMatch(
  pageSource,
  /function canEditOrder\(row = \{\}\)/,
  "purchase order page should not keep edit guards once edit is removed",
);

assert.doesNotMatch(
  pageSource,
  /function canDeleteOrder\(row = \{\}\)/,
  "purchase order page should not keep delete guards once delete is removed",
);

assert.doesNotMatch(
  pageSource,
  /@click="handleUpdate\(scope\.row\)"/,
  "purchase order page should not render row-level edit actions",
);

assert.doesNotMatch(
  pageSource,
  /@click="handleDelete\(scope\.row\)"/,
  "purchase order page should not render row-level delete actions",
);

assert.doesNotMatch(
  pageSource,
  /修改采购订单/,
  "purchase order page should not contain the legacy edit dialog title",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi='\['purchase:order:add'\]'>鏂板<\/el-button>/,
  "purchase order toolbar should not show add button",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="success" plain icon="Edit" :disabled="editDisabled" @click="handleUpdate" v-hasPermi='\['purchase:order:edit'\]'>淇敼<\/el-button>/,
  "purchase order toolbar should not show edit button",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="warning" plain icon="Select" :disabled="confirmDisabled" @click="handleConfirm" v-hasPermi='\['purchase:order:edit'\]'>纭<\/el-button>/,
  "purchase order toolbar should not show confirm button",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="danger" plain icon="Delete" :disabled="deleteDisabled" @click="handleDelete" v-hasPermi='\['purchase:order:remove'\]'>鍒犻櫎<\/el-button>/,
  "purchase order toolbar should not show delete button",
);
