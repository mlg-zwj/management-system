import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const card = readFileSync(resolve("src/views/ai/chat/components/InteractionCard.vue"), "utf8");

assert.match(card, /materialPreviewColumnDefs/);
assert.match(card, /label:\s*"编号"/);
assert.match(card, /label:\s*"材质"/);
assert.match(card, /materialNo/);
assert.match(card, /materialMark/);
assert.match(card, /itemCodeFull/);
assert.match(card, /specRaw/);
assert.match(card, /buildMaterialPreviewColumns\(previewRows\.value\[0\]/);
assert.match(card, /if\s*\(materialColumns\.length\s*>=\s*4\)/);
assert.match(card, /return materialColumns/);
