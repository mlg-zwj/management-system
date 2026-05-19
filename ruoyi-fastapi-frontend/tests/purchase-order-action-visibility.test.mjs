import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const pageSource = readFileSync(
  resolve("src/views/purchase/order/index.vue"),
  "utf8",
);

assert.match(
  pageSource,
  /function canConfirmOrder\(row = \{\}\)\s*\{[\s\S]*status === 0[\s\S]*supplierConfirmStatus !== 2[\s\S]*\}/,
  "purchase order page should only allow confirm when status is pending and supplier has not rejected",
);

assert.match(
  pageSource,
  /function canHandleRejectTransfer\(row = \{\}\)\s*\{[\s\S]*supplierConfirmStatus[\s\S]*=== 2[\s\S]*\}/,
  "purchase order page should only allow reject transfer when supplier has rejected",
);

assert.match(
  pageSource,
  /function canTrackExecution\(row = \{\}\)\s*\{[\s\S]*status === 1 \|\| status === 2 \|\| status === 3[\s\S]*\}/,
  "purchase order page should only allow execution tracking for confirmed, partial inbound, or completed orders",
);

assert.match(
  pageSource,
  /function canEditOrder\(row = \{\}\)\s*\{[\s\S]*status === 0[\s\S]*supplierConfirmStatus === 0[\s\S]*\}/,
  "purchase order page should only allow editing pending orders that suppliers have not processed",
);

assert.match(
  pageSource,
  /function canDeleteOrder\(row = \{\}\)\s*\{[\s\S]*status === 0[\s\S]*supplierConfirmStatus === 0[\s\S]*\}/,
  "purchase order page should only allow deleting pending orders that suppliers have not processed",
);

assert.match(
  pageSource,
  /<el-tooltip v-if="canConfirmOrder\(scope\.row\)" content="确认" placement="top">/,
  "row-level confirm button should use the shared confirm guard",
);

assert.match(
  pageSource,
  /<el-tooltip v-if="canEditOrder\(scope\.row\)" content="修改" placement="top">/,
  "row-level edit button should use the shared edit guard",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi='\['purchase:order:add'\]'>新增<\/el-button>/,
  "purchase order toolbar should not show add button",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="success" plain icon="Edit" :disabled="editDisabled" @click="handleUpdate" v-hasPermi='\['purchase:order:edit'\]'>修改<\/el-button>/,
  "purchase order toolbar should not show edit button",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="warning" plain icon="Select" :disabled="confirmDisabled" @click="handleConfirm" v-hasPermi='\['purchase:order:edit'\]'>确认<\/el-button>/,
  "purchase order toolbar should not show confirm button",
);

assert.doesNotMatch(
  pageSource,
  /<el-button type="danger" plain icon="Delete" :disabled="deleteDisabled" @click="handleDelete" v-hasPermi='\['purchase:order:remove'\]'>删除<\/el-button>/,
  "purchase order toolbar should not show delete button",
);
