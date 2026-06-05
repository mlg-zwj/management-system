import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(resolve("src/components/ProcurementConversationDialog.vue"), "utf8");
const supplierApiSource = readFileSync(resolve("src/api/supplier/aiConversation.js"), "utf8");

assert.match(source, /const procurementTextMap = \{/, "conversation dialog should define fixed procurement text localization");
assert.match(source, /"Buyer provided prices\. Please confirm delivery date and accept or reject the order\."/);
assert.match(source, /"Order confirmation": "接单确认"/);
assert.match(source, /function localizeProcurementText\(value\)/);
assert.match(source, /\{\{ localizedMessageContent\(message\) \}\}/, "message content should be localized before rendering");
assert.match(source, /return localizeProcurementText\(artifact\.title\);/, "artifact title should be localized before rendering");
assert.match(source, /return localizeProcurementText\(artifact\.message \|\| ""\);/, "artifact message should be localized before rendering");
assert.match(source, /localizeProcurementText\(item\.remark \|\| item\.riskFlag \|\| "-"\)/, "artifact row remarks should be localized before rendering");
assert.match(source, /function sessionDisplayNo\(session = \{\}\)/, "conversation dialog should centralize session display numbers");
assert.match(source, /return session\?\.groupNo \|\| session\?\.orderNo \|\| "-";/, "conversation sessions should prefer PG group numbers over PO order numbers");
assert.match(source, /\{\{ sessionDisplayNo\(session\) \}\}/, "session list should render the stable PG-first display number");
assert.match(source, /sessionDisplayNo\(currentSession\) \|\| "采购会话"/, "session title should render the stable PG-first display number");
assert.match(supplierApiSource, /timeout:\s*60000/, "supplier order confirmation should allow the backend sync to finish");
